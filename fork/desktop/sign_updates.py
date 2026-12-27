"""Prepare, request Mac approval for, or verify a development release. No private key access."""
import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'engine'), str(ROOT / 'scripts'), str(ROOT / 'tools')]
import fork_channel as channel
import sign_release
import ui_compatibility
import updater as up


def inspect_package(archive, version, system, commit):
    size = archive.stat().st_size
    if archive.is_symlink() or not archive.is_file() or not 0 < size <= up.ASSET_LIMIT:
        raise ValueError('Missing or oversized package')
    digest = up.hash_file(archive)
    with tempfile.TemporaryDirectory(suffix='.noindex') as work:
        root = channel.extract(archive, Path(work), version, system)
        meta = root / ('Contents/Resources' if system.startswith('macos-') else '_internal') / 'fork-build.json'
        if json.loads(meta.read_bytes())['sourceCommit'] != commit:
            raise ValueError('Package built from a different commit')
        return dict(bytes=size, sha256=digest, tree=channel.tree_digest(root, system))


def manifest(version, packages, notes):
    body = dict(repository=channel.REPO, protocol=channel.PROTOCOL, version=version,
                packages=packages, notes=up.clean_text(notes, up.NOTES_LIMIT)[0])
    return (json.dumps(body, sort_keys=True, indent=2) + '\n').encode()


def request_approval(app, target, version, index):
    if sys.platform != 'darwin':
        raise ValueError('Release approval requires the owner’s Mac')
    executable = app / 'Contents/MacOS/SignUpdate'
    if app.is_symlink() or executable.is_symlink() or not executable.is_file():
        raise ValueError('Select the installed Sign Update app')
    subprocess.run(['/usr/bin/codesign', '--verify', '--deep', '--strict', app], check=True)
    subprocess.run([executable.resolve(), '--sign-reviewed', target.absolute(), version,
                    hashlib.sha256(index).hexdigest(), channel.PIN.hex()], check=True)


def process(folder, version, commit, notes, *, verify=False, owner_app=None, compatibility=None):
    if owner_app is not None and verify:
        raise ValueError('Verification never requests signing')
    target = folder / channel.INDEX
    signature_path = folder / channel.SIGNATURE
    if target.is_symlink() or signature_path.is_symlink():
        raise ValueError('Expected regular update files')
    if not verify and signature_path.exists():
        raise ValueError('Already signed. Use verify to check the existing release')
    if not channel.version_key(version) or not channel.PIN or channel.PIN == up.PUBLIC_KEY:
        raise ValueError('Expected an explicit development version and an independent fork pin')
    if not re.fullmatch('[0-9a-f]{40}', commit):
        raise ValueError('Use the full reviewed commit')
    if not verify:
        # Check both preparation routes, including retries, before writing the
        # update list or requesting approval. Older signatures stay verifiable.
        ui_compatibility.require_release(compatibility or folder / 'paired-editor', commit)
    info = json.loads((folder / 'BUILD-INFO.json').read_bytes())
    if (info['version'] != version or info['sourceCommit'] != commit or info['official'] is not False
            or info['source'] != 'https://github.com/' + channel.REPO):
        raise ValueError('Unexpected release identity')
    packages = {}
    for system in channel.TARGETS:
        name = channel.package(version, system)
        entry = inspect_package(folder / name, version, system, commit)
        if any(info['packages'][name][k] != entry[k] for k in ('sha256', 'bytes')):
            raise ValueError('Build record mismatch for ' + name)
        packages[name] = entry
    index = manifest(version, packages, notes)
    if len(index) > up.SUMS_LIMIT:
        raise ValueError('Update list exceeds the size limit')
    if not verify and (owner_app is None or not target.exists()):
        # A cancelled sign request may reuse the identical reviewed list on retry.
        with target.open('xb') as f:
            f.write(index)
        if owner_app is None:
            print('Prepared', version, commit, 'for approval in Update Setup')
            return
    if not target.is_file() or target.read_bytes() != index:
        raise ValueError('Update list does not match the reviewed release')
    if owner_app is not None:
        request_approval(owner_app, target, version, index)
        # Re-read the actual packages after the owner has finished authenticating.
        return process(folder, version, commit, notes, verify=True)
    signature = signature_path.read_bytes()
    for system in channel.TARGETS:
        channel.verify(index, signature, version, system)
    print('Verified', version, commit, sign_release.fingerprint(channel.PIN))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['prepare', 'sign', 'verify'])
    parser.add_argument('folder', type=Path)
    parser.add_argument('--version', required=True)
    parser.add_argument('--commit', required=True)
    parser.add_argument('--notes', type=Path, required=True)
    parser.add_argument('--owner-app', type=Path, help='Local Sign Update.app for the sign action only')
    parser.add_argument('--compatibility', type=Path, help='Directory with both UI reports (default: FOLDER/paired-editor)')
    args = parser.parse_args()
    if (args.action == 'sign') != (args.owner_app is not None):
        parser.error('Only sign requires --owner-app')
    try:
        process(args.folder, args.version, args.commit, args.notes.read_text(encoding='utf-8'),
                verify=args.action == 'verify', owner_app=args.owner_app, compatibility=args.compatibility)
    except subprocess.CalledProcessError as error:
        sys.exit(f'Release approval did not complete (exit {error.returncode}). Do not publish.')

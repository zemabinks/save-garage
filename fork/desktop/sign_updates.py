"""Prepare the owner’s update list or verify it after approval. No private key access."""
import argparse
import json
import re
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'engine'), str(ROOT / 'scripts')]
import fork_channel as channel
import sign_release
import updater as up


def inspect_package(archive, version, system, commit):
    size = archive.stat().st_size
    if archive.is_symlink() or not archive.is_file() or not 0 < size <= up.ASSET_LIMIT:
        raise ValueError('Missing or oversized package')
    digest = up.hash_file(archive)
    with tempfile.TemporaryDirectory() as work:
        root = channel.extract(archive, Path(work), version, system)
        meta = root / ('Contents/Resources' if system.startswith('macos-') else '_internal') / 'fork-build.json'
        if json.loads(meta.read_bytes())['sourceCommit'] != commit:
            raise ValueError('Package built from a different commit')
        return dict(bytes=size, sha256=digest, tree=channel.tree_digest(root, system))


def manifest(version, packages, notes):
    body = dict(repository=channel.REPO, protocol=channel.PROTOCOL, version=version,
                packages=packages, notes=up.clean_text(notes, up.NOTES_LIMIT)[0])
    return (json.dumps(body, sort_keys=True, indent=2) + '\n').encode()


def process(folder, version, commit, notes, *, verify=False):
    if not channel.version_key(version) or not channel.PIN or channel.PIN == up.PUBLIC_KEY:
        raise ValueError('Expected an explicit development version and an independent fork pin')
    if not re.fullmatch('[0-9a-f]{40}', commit):
        raise ValueError('Use the full reviewed commit')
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
    target = folder / channel.INDEX
    if not verify:
        if (folder / channel.SIGNATURE).exists() or len(index) > up.SUMS_LIMIT:
            raise ValueError('Expected an unsigned release folder and bounded notes')
        with target.open('xb') as f:
            f.write(index)
        print('Prepared', version, commit, 'for approval in Update Setup')
        return
    if target.read_bytes() != index:
        raise ValueError('Update list does not match the reviewed release')
    signature = (folder / channel.SIGNATURE).read_bytes()
    for system in channel.TARGETS:
        channel.verify(index, signature, version, system)
    print('Verified', version, commit, sign_release.fingerprint(channel.PIN))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['prepare', 'verify'])
    parser.add_argument('folder', type=Path)
    parser.add_argument('--version', required=True)
    parser.add_argument('--commit', required=True)
    parser.add_argument('--notes', type=Path, required=True)
    args = parser.parse_args()
    process(args.folder, args.version, args.commit, args.notes.read_text(encoding='utf-8'), verify=args.action == 'verify')

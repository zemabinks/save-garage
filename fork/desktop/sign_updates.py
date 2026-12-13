"""Offline release step. Never run on a CI worker or accept a key from the release directory."""
import argparse
import json
import os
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


def sign(folder, key, version, commit, notes):
    if not channel.version_key(version) or not channel.PIN or channel.PIN == up.PUBLIC_KEY:
        raise ValueError('Expected an explicit development version and an independent fork pin')
    if (os.name != 'posix' or key.is_symlink() or not key.is_file() or key.stat().st_nlink != 1
            or key.resolve().is_relative_to(ROOT) or key.resolve().is_relative_to(folder.resolve())
            or key.resolve() == sign_release.KEY.resolve()):
        raise ValueError('Use a dedicated private fork key outside source and output, on an offline Mac or Linux host')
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
    seed = sign_release.load_seed(key)
    if sign_release.ed25519.public_key(seed) != channel.PIN:
        raise ValueError('Signing identity does not match the compiled fork pin')
    signature = sign_release.raw_sign(seed, index)
    for system in channel.TARGETS:
        channel.verify(index, signature, version, system)
    for name in (channel.INDEX, channel.SIGNATURE):
        if os.path.lexists(folder / name):
            raise FileExistsError(name)
    for name, data in ((channel.INDEX, index), (channel.SIGNATURE, signature)):
        with (folder / name).open('xb') as f:
            f.write(data)
    print('Verified and signed', version, commit, sign_release.fingerprint(channel.PIN))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    parser.add_argument('--key', required=True, type=Path)
    parser.add_argument('--version', required=True)
    parser.add_argument('--commit', required=True)
    parser.add_argument('--notes', type=Path, required=True)
    args = parser.parse_args()
    sign(args.folder, args.key, args.version, args.commit, args.notes.read_text(encoding='utf-8'))

"""Offline release step. Never run on a CI worker or accept a key from the release directory."""
import argparse
import getpass
import json
import re
import os
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'engine'), str(ROOT / 'scripts')]
import fork_channel as channel
import sign_release
import updater as up
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey


def require_key_location(key):
    if (os.name != 'posix' or key.is_symlink() or key.resolve().is_relative_to(ROOT)
            or key.resolve() == sign_release.KEY.resolve()):
        raise ValueError('Use a dedicated private fork key outside source on an offline Mac or Linux host')


def password(prompt):
    if not sys.stdin.isatty() or not sys.stderr.isatty():
        raise ValueError('Run interactively on the offline signing machine')
    return getpass.getpass(prompt).encode('utf-8')


def generate(key):
    require_key_location(key)
    secret = password('New signing passphrase (use a long, unique one): ')
    if len(secret) < 20 or secret != password('Repeat signing passphrase: '):
        raise ValueError('Use at least 20 characters and enter the same passphrase twice')
    private = Ed25519PrivateKey.generate()
    data = private.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                 serialization.BestAvailableEncryption(secret))
    with os.fdopen(os.open(key, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), 'wb') as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    # Check that the exact file round-trips before showing the pin.
    public = serialization.load_pem_private_key(key.read_bytes(), secret).public_key().public_bytes_raw()
    if public != private.public_key().public_bytes_raw():
        raise ValueError('Private key readback did not match')
    print(sign_release.describe(public))


def unlock(key):
    require_key_location(key)
    st = key.stat()
    if (not key.is_file() or st.st_nlink != 1 or st.st_mode & 0o077 or st.st_uid != os.getuid()
            or st.st_size > 8192):
        raise ValueError('The private key must be a regular, owner-only file')
    data = key.read_bytes()
    if not data.startswith(b'-----BEGIN ENCRYPTED PRIVATE KEY-----'):
        raise ValueError('Only encrypted PKCS8 keys are accepted')
    private = serialization.load_pem_private_key(data, password('Signing passphrase: '))
    if not isinstance(private, Ed25519PrivateKey):
        raise ValueError('Expected an Ed25519 key')
    return private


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
    if key.resolve().is_relative_to(folder.resolve()) or not re.fullmatch('[0-9a-f]{40}', commit):
        raise ValueError('Use the full reviewed commit and store the private key separately')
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
    private = unlock(key)
    if private.public_key().public_bytes_raw() != channel.PIN:
        raise ValueError('Signing identity does not match the compiled fork pin')
    signature = private.sign(index)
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
    if len(sys.argv) == 3 and sys.argv[1] in ('keygen', 'identify'):
        key = Path(sys.argv[2]).expanduser()
        if sys.argv[1] == 'keygen':
            generate(key)
        else:
            print(sign_release.describe(unlock(key).public_key().public_bytes_raw()))
        sys.exit(0)
    parser.add_argument('folder', type=Path)
    parser.add_argument('--key', required=True, type=Path)
    parser.add_argument('--version', required=True)
    parser.add_argument('--commit', required=True)
    parser.add_argument('--notes', type=Path, required=True)
    args = parser.parse_args()
    sign(args.folder, args.key, args.version, args.commit, args.notes.read_text(encoding='utf-8'))

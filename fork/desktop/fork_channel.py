"""The development channel. Shared by the offline release signer and packaged updater."""
import hashlib
import json
import os
import platform
import re
import stat
import subprocess
import zipfile
from pathlib import Path

import updater as up

REPO = 'zemabinks/save-garage'
RELEASES = 'https://github.com/' + REPO + '/releases'
FEED = 'https://api.github.com/repos/' + REPO + '/releases?per_page=30'
INDEX = 'GarageDevBuild-updates.json'
SIGNATURE = INDEX + '.sig'
# Only the public half of the fork's independently provisioned Ed25519 key belongs here.
PIN = bytes.fromhex('74acbe0a07545e8b65378177368c7c0a834ef8ca20f0ae16b8a67d6a2c08b067')
PROTOCOL = 1
NUMBER = r'(0|[1-9][0-9]{0,7})'
VERSION = re.compile(r'\.'.join([NUMBER] * 3) + r'-dev\.' + NUMBER)
TARGETS = {
    'windows-x64': ('win32', 'AMD64', 'GarageEngine.exe'),
    'linux-x64': ('linux', 'x86_64', 'GarageDevBuild'),
    'macos-x64': ('darwin', 'x86_64', 'Contents/MacOS/GarageDevBuild'),
    'macos-arm64': ('darwin', 'arm64', 'Contents/MacOS/GarageDevBuild'),
}


def version_key(text):
    m = VERSION.fullmatch(text) if isinstance(text, str) else None
    return tuple(map(int, m.groups())) if m else ()


def target():
    return next((t for t, (system, arch, _) in TARGETS.items()
                 if (os.sys.platform, platform.machine()) == (system, arch)), None)


def package(version, system):
    suffix = '.tar.gz' if system == 'linux-x64' else '.zip'
    return 'GarageDevBuild-' + version + '-' + system + suffix


def bundle(system):
    return 'Garage Development Build.app' if system.startswith('macos-') else 'GarageDevBuild'


def release_candidates(raw, current, system, signed):
    if not isinstance(raw, list) or not version_key(current) or system not in TARGETS:
        return
    for row in raw:
        if not isinstance(row, dict) or row.get('draft') is not False or row.get('prerelease') is not True:
            continue
        tag = row.get('tag_name')
        if not isinstance(tag, str) or not tag.startswith('v') or version_key(tag[1:]) <= version_key(current):
            continue
        version = tag[1:]
        names = [package(version, system)] + ([INDEX, SIGNATURE] if signed else [])
        assets = row.get('assets')
        if not isinstance(assets, list):
            continue
        found = [a for a in assets if isinstance(a, dict) and a.get('name') in names]
        if len(found) != len(names) or {a['name'] for a in found} != set(names):
            continue
        if not all(a.get('state') == 'uploaded' and type(a.get('size')) is int
                   and 0 < a['size'] <= up.ASSET_LIMIT for a in found):
            continue
        yield version, {a['name']: a['size'] for a in found}


def verify(index, signature, version, system):
    if not PIN or len(PIN) != 32 or PIN == up.PUBLIC_KEY or len(signature) != 64 or len(index) > up.SUMS_LIMIT:
        raise up.UpdateError('bad_signature')
    if not up.ed25519.verify(PIN, index, signature):
        raise up.UpdateError('bad_signature')
    try:
        doc = json.loads(index)
        if not version_key(version) or doc['version'] != version or doc['repository'] != REPO:
            raise up.UpdateError('bad_version')
        if doc['protocol'] != PROTOCOL:
            raise up.UpdateError('runtime')
        entry = doc['packages'][package(version, system)]
        if (type(entry['bytes']) is not int or not 0 < entry['bytes'] <= up.ASSET_LIMIT or
                not all(re.fullmatch('[a-f0-9]{64}', entry[k]) for k in ('sha256', 'tree'))):
            raise up.UpdateError('bad_checksum')
        return entry
    except (ValueError, KeyError, TypeError) as e:
        raise up.UpdateError('bad_version') from e


def tree_digest(root, system):
    """Bind the installed paths, file bytes, execute flags and symlink targets to the signed release."""
    root = Path(root)
    if root.is_symlink() or not root.is_dir():
        raise up.UpdateError('bad_archive')
    h = hashlib.sha256()
    for path in sorted(root.rglob('*'), key=lambda p: p.relative_to(root).as_posix()):
        mode = path.lstat().st_mode
        if stat.S_ISLNK(mode):
            value = ['link', os.readlink(path)]
        elif stat.S_ISREG(mode):
            value = ['file', up.hash_file(path), system != 'windows-x64' and bool(mode & 0o111)]
        elif stat.S_ISDIR(mode):
            continue
        else:
            raise up.UpdateError('bad_archive')
        h.update(json.dumps([path.relative_to(root).as_posix(), *value], separators=(',', ':')).encode() + b'\n')
    return h.hexdigest()


def _mac_zip(archive, dest, top):
    # PyInstaller's signed .app needs framework links. Never follow one during extraction.
    unpacker = up._Unpacker(dest)
    links = {}
    with zipfile.ZipFile(archive) as z:
        if len(z.infolist()) > up.MAX_FILES:
            raise up.UpdateError('too_large')
        for member in z.infolist():
            parts = up.safe_parts(member.filename, top)
            if any(part.startswith('._') for part in parts):
                raise up.UpdateError('bad_archive', 'unexpected Mac resource sidecar')
            mode = member.external_attr >> 16
            kind = stat.S_IFMT(mode)
            if member.flag_bits & 1 or member.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED):
                raise up.UpdateError('bad_archive')
            if kind == stat.S_IFLNK:
                path = dest.joinpath(*parts)
                if member.file_size > 512 or path in links:
                    raise up.UpdateError('bad_archive')
                to = z.read(member).decode('utf-8')
                if not to or to.startswith('/') or '\\' in to or '\0' in to:
                    raise up.UpdateError('bad_archive')
                links[path] = to
            elif member.is_dir() and kind in (0, stat.S_IFDIR):
                unpacker.dir(parts)
            elif not member.is_dir() and kind in (0, stat.S_IFREG) and member.file_size <= up.MAX_FILE:
                with z.open(member) as f:
                    unpacker.file(parts, f, bool(mode & 0o111))
            else:
                raise up.UpdateError('bad_archive')
    root = (dest / top).resolve()
    for link in links:
        if link == dest / top or link.exists() or any(parent in links for parent in link.parents):
            raise up.UpdateError('bad_archive')
        link.parent.mkdir(parents=True, exist_ok=True)
    for link, to in links.items():
        if not (link.parent / to).resolve().is_relative_to(root):
            raise up.UpdateError('bad_archive')
        link.symlink_to(to)
    for link in links:
        if not link.resolve(strict=True).is_relative_to(root):
            raise up.UpdateError('bad_archive')


def check_bundle(root):
    try:
        subprocess.run(['/usr/bin/codesign', '--verify', '--deep', '--strict', root],
                       timeout=60, check=True, capture_output=True)
    except (OSError, subprocess.SubprocessError) as e:
        raise up.UpdateError('bad_archive', 'bundle integrity check failed') from e


def extract(archive, dest, version, system):
    top = bundle(system)
    root = dest / top
    try:
        if system.startswith('macos-'):
            _mac_zip(archive, dest, top)
            if os.sys.platform == 'darwin':
                check_bundle(root)
            meta = root / 'Contents/Resources/fork-build.json'
        else:
            up.unpack(archive, dest, 'tar' if system == 'linux-x64' else 'zip', top=top)
            meta = root / '_internal/fork-build.json'
        info = json.loads(meta.read_bytes())
        pf, arch, exe = TARGETS[system]
        if (info['version'] != version or info['source'] != 'https://github.com/' + REPO
                or info['official'] is not False or info['updates'] != 'signed-v1'
                or not PIN or info['updateKey'] != PIN.hex()
                or info['platform'] != pf or info['architecture'] != arch
                or not (root / exe).is_file() or (root / exe).is_symlink()):
            raise up.UpdateError('bad_version')
        return root
    except (OSError, KeyError, TypeError, ValueError, RuntimeError, EOFError, zipfile.BadZipFile) as e:
        raise up.UpdateError('bad_archive') from e

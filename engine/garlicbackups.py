# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Private GarlicSaves backups. GS1 is the format used by GarlicTransfer (earthonion, GPLv3).

The original encrypted images and their sidecars are the only save files sent.
The local download's database, pairing, notes and decrypted edits stay here.
"""
import hashlib
import json
import re
import struct
from urllib.parse import urlsplit

import garlic

MAX = 25_000_000_000
PART = 32 * 1024 * 1024
STORAGE = 'garlicsaves-backups-test.us-iad-18.linodeobjects.com'
ID = re.compile(r'[0-9a-f]{32}')
TITLE = re.compile(r'PPSA[0-9]{5}')
NAME = re.compile(r'(?:sdimg_[A-Za-z0-9_]+|sce_bu_[A-Za-z0-9_.-]+\.bin)')


class BackupError(Exception):
    """A message safe to show on the page. Never include an HTTP body or signed URL."""


def _check(stop):
    if stop.is_set():
        raise garlic.Cancelled()


def _copy(source, target, size, digest, stop):
    while size:
        _check(stop)
        block = source.read(min(size, 1024 * 1024))
        if not block:
            raise BackupError('The backup ended early.')
        target.write(block)
        digest.update(block)
        size -= len(block)


def pack(output, files, title, account, stop):
    """Pack a checked local download without including its console metadata."""
    if not TITLE.fullmatch(title) or not 0 < len(files) <= 2048:
        raise BackupError('Choose a complete PS5 download.')
    slots = [{'name': f.name, 'size': f.stat().st_size} for f in files]
    if any(not NAME.fullmatch(s['name']) or s['size'] <= 0 for s in slots):
        raise BackupError('The download contains an invalid save.')
    header = json.dumps({'title': title, 'owner': hashlib.sha256(account.lower().encode('ascii')).hexdigest(),
                         'files': slots}, separators=(',', ':')).encode('utf-8')
    prefix = b'GS1!' + struct.pack('>I', len(header)) + header
    if len(header) > 1024 * 1024 or len(prefix) + sum(s['size'] for s in slots) + 32 > MAX:
        raise BackupError('This backup exceeds the 25 GB limit.')
    digest = hashlib.sha256(prefix)
    with output.open('xb') as target:
        target.write(prefix)
        for path, slot in zip(files, slots):
            with path.open('rb') as source:
                _copy(source, target, slot['size'], digest, stop)
                if source.read(1):
                    raise BackupError('The original changed during backup.')
        target.write(digest.digest())


def unpack(bundle, folder, title, account, names, stop):
    """Only write the expected slots, into a disposable folder. Verify before publication."""
    with bundle.open('rb') as source:
        prefix = source.read(8)
        if len(prefix) != 8 or prefix[:4] != b'GS1!':
            raise BackupError('This is not a compatible backup.')
        length = int.from_bytes(prefix[4:], 'big')
        if not 0 < length <= 1024 * 1024:
            raise BackupError('The backup header is invalid.')
        header = source.read(length)
        try:
            data = json.loads(header)
        except (ValueError, UnicodeError, RecursionError):
            raise BackupError('The backup header is invalid.') from None
        owner = hashlib.sha256(account.lower().encode('ascii')).hexdigest()
        if not isinstance(data, dict) or data.get('owner') != owner or data.get('title') != title:
            raise BackupError('Choose a download from the same PS5 account and game.')
        slots = data.get('files')
        if not isinstance(slots, list) or not 0 < len(slots) <= 2048:
            raise BackupError('The backup has no usable saves.')
        seen = set()
        size = len(prefix) + length + 32
        for slot in slots:
            if not isinstance(slot, dict) or not isinstance(slot.get('name'), str) or not NAME.fullmatch(slot['name']):
                raise BackupError('The backup contains an invalid filename.')
            if slot['name'].lower() in seen or type(slot.get('size')) is not int or slot['size'] <= 0:
                raise BackupError('The backup contains an invalid save.')
            seen.add(slot['name'].lower())
            size += slot['size']
        if {s['name'] for s in slots} != set(names) or len(names) != len(slots):
            raise BackupError('Choose a download with the same save slots as this backup.')
        if size != bundle.stat().st_size or size > MAX:
            raise BackupError('The backup size does not match its contents.')
        digest = hashlib.sha256(prefix + header)
        for slot in slots:
            with (folder / slot['name']).open('xb') as target:
                _copy(source, target, slot['size'], digest, stop)
        if source.read(32) != digest.digest() or source.read(1):
            raise BackupError('The backup failed its integrity check.')


def _api(client, action, body=None, stop=None):
    if client.server not in (garlic.DEFAULT_SERVER, 'https://supporter.garlicsaves.com') or not client.install_id:
        raise BackupError('Sign in to GarlicSaves on this computer first.')
    args = ['--max-filesize', '2097152', '-H', 'Accept: application/json']
    if body is not None:
        args.extend(['-H', 'Content-Type: application/json', '-X', 'POST'])
    args.append(client.server + '/api/v1/cloud/' + action)
    status, _, raw = client._curl(args, data=json.dumps(body) if body is not None else None,
                                  timeout=45, stop=(stop,) if stop else None)
    if status == 404 and action == 'list':
        return None
    if status in (401, 403):
        raise BackupError('Check your GarlicSaves sign-in and cloud access.')
    if status == 409:
        raise BackupError('GarlicSaves could not complete the backup. Check your storage and try again.')
    if status != 200 or len(raw) > 2097152:
        raise BackupError('GarlicSaves backups are unavailable right now.')
    try:
        result = json.loads(raw)
    except (ValueError, UnicodeError, RecursionError):
        result = None
    if not isinstance(result, dict):
        raise BackupError('GarlicSaves sent an invalid backup response.')
    return result


def listing(client, stop=None):
    data = _api(client, 'list', stop=stop)
    if data is None:
        return {'available': False}
    if not isinstance(data.get('backups'), list) or not all(type(data.get(k)) is int and data[k] >= 0 for k in ('quota', 'used')):
        raise BackupError('GarlicSaves sent an invalid backup list.')
    entries = []
    for item in data['backups']:
        if not isinstance(item, dict) or item.get('state') != 'ready' or not str(item.get('name', '')).endswith('.gsbackup'):
            continue
        if (not ID.fullmatch(str(item.get('id'))) or not TITLE.fullmatch(str(item.get('title_id')))
                or type(item.get('size_bytes')) is not int or not 0 < item['size_bytes'] <= MAX):
            continue
        entries.append({'id': item['id'], 'title': item['title_id'], 'size': item['size_bytes'],
                        'created': str(item.get('created_at', ''))[:19]})
    return {'available': data.get('read') is True, 'write': data.get('write') is True,
            'used': data['used'], 'quota': data['quota'], 'backups': entries}


def _storage(client, url, uid, path, stop, size=None):
    # This request is for the object store alone. No GarlicSaves key, install ID or redirects.
    if not isinstance(url, str) or not url.startswith('https://' + STORAGE + '/pilot/' + uid + '?'):
        raise BackupError('GarlicSaves sent an unexpected storage address.')
    parts = urlsplit(url)
    if parts.fragment or not parts.query or parts.path != '/pilot/' + uid or parts.netloc != STORAGE:
        raise BackupError('GarlicSaves sent an unexpected storage address.')
    filename, cwd = garlic.curl_file(path)
    args = ['--upload-file', filename] if size is None else ['--max-filesize', str(size), '-o', filename]
    status, _, _ = client._curl(args, cwd=cwd, key=False, signed_url=url, timeout=3600, stall=90, stop=(stop,))
    if status != 200:
        raise BackupError('The storage transfer failed. Please try again.')


def upload(client, bundle, title, stop, progress):
    size = bundle.stat().st_size
    _check(stop)
    plan = _api(client, 'start', {'name': title + '.gsbackup', 'title_id': title, 'size': size}, stop)
    uid = plan.get('id')
    if not isinstance(uid, str) or not ID.fullmatch(uid):
        raise BackupError('GarlicSaves sent an invalid upload ID.')
    # Once finish has been sent, its reply can be lost after the object was committed.
    # Don't delete a possibly completed backup in that case.
    finishing = False
    try:
        urls = plan.get('urls')
        if not isinstance(urls, list) or plan.get('part_size') != PART or len(urls) != (size + PART - 1) // PART:
            raise BackupError('GarlicSaves sent an invalid upload plan.')
        part = bundle.with_suffix('.part')
        with bundle.open('rb') as stream:
            for url in urls:
                _check(stop)
                chunk = stream.read(PART)
                part.write_bytes(chunk)
                _storage(client, url, uid, part, stop)
                progress(stream.tell(), size)
        _check(stop)
        finishing = True
        try:
            if _api(client, 'finish', {'id': uid}).get('ok') is not True:
                raise BackupError('The backup could not be confirmed.')
        except (garlic.GarlicError, BackupError, OSError):
            if not any(item['id'] == uid for item in listing(client).get('backups', [])):
                raise BackupError('Check My Backups before retrying this upload.') from None
    finally:
        if not finishing:
            try:
                _api(client, 'delete', {'id': uid})
            except (BackupError, garlic.GarlicError, OSError):
                pass  # An interrupted upload also expires on the server.


def download(client, uid, title, dest, stop):
    data = listing(client, stop)
    item = next((b for b in data.get('backups', []) if b['id'] == uid and b['title'] == title), None)
    if not data['available'] or item is None:
        raise BackupError('This backup is unavailable for the chosen game.')
    answer = _api(client, 'download', {'id': uid}, stop)
    _storage(client, answer.get('url'), uid, dest, stop, size=item['size'])
    if dest.stat().st_size != item['size']:
        raise BackupError('The backup download is incomplete.')

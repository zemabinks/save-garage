"""Offline save preparation case shared by the source and packaged Windows tests."""
import hashlib
import json
import shutil
import sqlite3
import struct
import sys
import threading
import time
from contextlib import closing
from pathlib import Path

import app

OWNER, TITLE = '138c0dbf', 'PPSA01289'
EXTRA = "sdimg_SAVEDATASARC0011"
DIRECTORY = f'/user/home/{OWNER}/savedata_prospero/{TITLE}/'


def header(entry, path='', size=0):
    data = bytearray(1304)
    struct.pack_into('<II', data, 0, 0x35504647, entry)
    data[274] = int(not path)
    data[276:276+len(path)] = path.encode()
    for offset in (32, 240):
        struct.pack_into('<Q', data, offset, size)
    return data.hex()


def session(root, recovery):
    entry = 88 if recovery else 24
    name = 'sdimg_SAVEDATASARC0009' if recovery else 'sdimg_SAVEDATASARC0005'
    sess = root / 'sessions' / str(entry)
    if recovery:
        sess = sess / 'recoveries' / ('a' * 24)
    lib = sess / 'lib'
    live = lib / 'Saves' / OWNER / TITLE
    meta = lib / 'Transfer-Metadata'
    for folder in (meta / str(entry), live, sess / 'orig', sess / 'enc'):
        folder.mkdir(parents=True)
    rows = []
    for filename in (name, 'sdimg_sce_sdmemory', EXTRA):
        data = filename.encode() * 64
        (live / filename).write_bytes(data)
        (sess / 'orig' / filename).write_bytes(data)
        path = DIRECTORY + filename
        rows.append(dict(file=filename, path=path, header=header(entry, path, len(data)),
                         size=len(data), sha256=hashlib.sha256(data).hexdigest()))
    doc = {str(entry): dict(files=rows, final_header=header(entry))}
    (meta / 'manifest.json').write_text(json.dumps(doc))
    (meta / str(entry) / 'manifest.json').write_text(json.dumps(doc))
    db = meta / 'metadata.db'
    shutil.copyfile(app.VENDOR / 'poc/templates/single-save.db', db)
    with closing(sqlite3.connect(db)) as conn:
        conn.execute('UPDATE dir_entry_info_tbl SET id=?, path=? WHERE target_type=3', (entry, DIRECTORY))
        conn.commit()
    slot = dict(file=name, account='a' * 16, dir=str(sess / 'dec' / name), recovered=recovery, modified=True)
    app.STATE.update(session=str(sess), entryId=entry, slots=[slot], title=TITLE, localEdit=False,
                     user=dict(id=OWNER, name='Test'))
    app.JOB.update(log=[], stage=None, slotCount=None)
    app.mark_encrypt(sess, slot)
    return sess, slot, live, meta


def unexpected_child(*args, **kwargs):
    raise AssertionError('Local save preparation launched a second engine')


def exercise(root, recovery):
    sess, slot, live, meta = session(root, recovery)
    entry = app.STATE['entryId']
    name = slot['file']
    original = (sess / 'orig' / name).read_bytes()
    other = (live / 'sdimg_sce_sdmemory').read_bytes()
    image = sess / 'enc' / name
    data = b'changed image' * 512
    image.write_bytes(data)
    # Stand in for a completed encryption. Exercise the actual pending marker,
    # ordered import, original and working image checks, metadata and restore.
    mod = sess / 'mod' / name
    mod.mkdir()
    (mod / 'chives.dat').write_bytes(b'test')
    cache = sess / 'cache'
    app.encrypt_slot = lambda *a, **k: dict(path=image, reused=False, mod=mod, cache=cache)
    app.run_tool = unexpected_child
    app.job_send_prep()
    assert app.JOB['stage'] == 'send_ready' and not app.pending_encrypts(sess)
    assert (live / name).read_bytes() == data
    assert app.slotreuse.cached_image(cache, mod, slot['account']).read_bytes() == data
    assert (live / 'sdimg_sce_sdmemory').read_bytes() == other
    assert (sess / 'orig' / name).read_bytes() == original
    up = sess / 'upload'
    app.removedsaves.remove(sess, EXTRA, {name, EXTRA})
    assets = app.send_assets(sess, sess / 'lib', entry, up)
    app.prepare_transfer_metadata(sess / 'lib', up, app.STATE['user'], entry, assets)
    for manifest in (meta / 'manifest.json', meta / str(entry) / 'manifest.json',
                     up / 'generated-upload-manifest.json'):
        rows = json.loads(manifest.read_text())[str(entry)]['files']
        assert rows[0]['sha256'] == hashlib.sha256(data).hexdigest() and rows[0]['size'] == len(data)
        assert rows[1]['sha256'] == hashlib.sha256(other).hexdigest()
        assert (EXTRA in {r['file'] for r in rows}) == (manifest.parent != up)
    assert (live / EXTRA).read_bytes() == (sess / 'orig' / EXTRA).read_bytes()
    app.removedsaves.put_back(sess, EXTRA)
    assert (up / 'generated-metadata.db').is_file()
    app.job_restore(name)
    assert (live / name).read_bytes() == original and (live / 'sdimg_sce_sdmemory').read_bytes() == other
    assert app.backup_ready(sess, OWNER, TITLE, entry)


if __name__ == '__main__':
    assert app.FROZEN and sys.platform == 'win32'
    # Keep the native launcher's pipe open while the helper starts. No PS5 or
    # network is needed for the real metadata CLI to print its usage.
    threading.Thread(target=app.lifeline_watch, daemon=True).start()
    time.sleep(0.5)
    assert '--entry-id' in app.run_tool(['poc.dt_metadata', '--help'], timeout=15)
    for recovered in (False, True):
        exercise(Path(sys.argv[1]), recovered)
    (Path(sys.argv[1]) / 'passed').touch()
    print('Packaged Windows helper startup, import, recovery, metadata and restore passed')

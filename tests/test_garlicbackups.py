# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Synthetic bytes and an in-memory GarlicSaves. No real credentials, saves or network requests."""
import hashlib
import json
import secrets
import sqlite3
import struct
import sys
import threading
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'engine'), str(ROOT / 'vendor')]
import app
import curlshim
import garlic
import garlicbackups as cloud


class Store:
    server = garlic.DEFAULT_SERVER
    install_id = 'test-installation'

    def __init__(self):
        self.uid = secrets.token_hex(16)
        self.urls = []
        self.data = bytearray()
        self.ready = False
        self.requests = []

    def _curl(self, args, **kw):
        if kw.get('signed_url'):
            assert kw['key'] is False
            assert not any('https://' in x for x in args)
            # curl_file can give curl a relative name and a working directory on Windows.
            file = Path(kw['cwd'] or '.') / args[-1]
            if '--upload-file' in args:
                assert kw['signed_url'] == self.urls.pop(0)
                self.data.extend(file.read_bytes())
            else:
                file.write_bytes(self.data)
            return 200, {}, b''
        action = args[-1].split('/')[-1]
        self.requests.append(action)
        body = json.loads(kw['data']) if kw['data'] else {}
        url = 'https://' + cloud.STORAGE + '/pilot/' + self.uid + '?test='
        if action == 'start':
            self.info = body
            self.urls = [url + str(i) for i in range((body['size'] + cloud.PART - 1) // cloud.PART)]
            result = {'id': self.uid, 'part_size': cloud.PART, 'urls': self.urls.copy()}
        elif action == 'finish':
            assert len(self.data) == self.info['size']
            self.ready = True
            result = {'ok': True}
        elif action == 'list':
            entries = [dict(self.info, id=self.uid, state='ready', size_bytes=len(self.data))] if self.ready else []
            result = {'read': True, 'write': True, 'quota': cloud.MAX, 'used': len(self.data), 'backups': entries}
        elif action == 'download':
            result = {'url': url + 'download'}
        else:
            assert action == 'delete' and not self.ready
            result = {'ok': True}
        return 200, {}, json.dumps(result).encode()


class Backups(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.stop = threading.Event()
        self.store = Store()
        self.title = app.GTA_TITLES[0]
        self.account = secrets.token_hex(8)
        self.image = self.root / 'sdimg_SAVEDATASARC0001'
        self.image.write_bytes(b'original data')
        self.archive = self.root / 'test.gsbackup'
        cloud.pack(self.archive, [self.image], self.title, self.account, self.stop)

    def test_round_trip_and_separate_storage_requests(self):
        progress = []
        with patch.object(cloud, 'PART', 32):
            cloud.upload(self.store, self.archive, self.title, self.stop, lambda done, total: progress.append(done))
        self.assertGreater(len(progress), 1)
        self.assertEqual(progress[-1], self.archive.stat().st_size)
        self.assertEqual(self.store.requests, ['start', 'finish'])
        self.assertNotIn(self.account.encode(), self.store.data)
        received = self.root / 'download'
        cloud.download(self.store, self.store.uid, self.title, received, self.stop)
        folder = self.root / 'out'
        folder.mkdir()
        cloud.unpack(received, folder, self.title, self.account, [self.image.name], self.stop)
        self.assertEqual((folder / self.image.name).read_bytes(), self.image.read_bytes())

    def test_storage_url_is_only_in_stdin_and_no_account_headers_are_sent(self):
        client = garlic.Garlic(key='synthetic-worker', install_id='synthetic-install')
        url = 'https://' + cloud.STORAGE + '/pilot/' + self.store.uid + '?test=1'
        reply = garlic.subprocess.CompletedProcess([], 0, b'HTTP/1.1 200 OK\r\n\r\n', b'')
        with patch.object(client, '_run_stoppable', return_value=reply) as run:
            cloud._storage(client, url, self.store.uid, self.archive, self.stop)
        cmd, config = run.call_args.args[:2]
        self.assertFalse(any(url in arg for arg in cmd))
        options = curlshim.parse(cmd[1:], config)
        self.assertEqual(options['url'], url)
        self.assertEqual(Path(options['upload_file']).name, self.archive.name)
        self.assertNotIn('synthetic-', str(options['headers']))

    def test_bad_owner_title_slots_and_integrity(self):
        folder = self.root / 'out'
        folder.mkdir()
        for title, owner, files in [(self.title, secrets.token_hex(8), [self.image.name]),
                                    ('PPSA99999', self.account, [self.image.name]),
                                    (self.title, self.account, ['another'])]:
            with self.assertRaises(cloud.BackupError):
                cloud.unpack(self.archive, folder, title, owner, files, self.stop)
        self.assertFalse(list(folder.iterdir()))
        self.archive.write_bytes(self.archive.read_bytes()[:-1] + b'X')
        with self.assertRaises(cloud.BackupError):
            cloud.unpack(self.archive, folder, self.title, self.account, [self.image.name], self.stop)

    def test_cancel_before_finish_cleans_up_the_pending_upload(self):
        with self.assertRaises(garlic.Cancelled):
            cloud.upload(self.store, self.archive, self.title, self.stop, lambda *_: self.stop.set())
        self.assertEqual(self.store.requests, ['start', 'delete'])

    def test_untrusted_storage_addresses_never_get_a_request(self):
        for bad in ('http://', 'https://other.example/', 'https://' + cloud.STORAGE + '.example/'):
            with self.assertRaises(cloud.BackupError):
                cloud._storage(self.store, bad + 'pilot/' + self.store.uid + '?test=1', self.store.uid, self.image, self.stop)
        self.assertEqual(self.store.data, b'')

    def test_restore_builds_a_separate_download(self):
        user = secrets.token_hex(4)
        sess = self.root / 'sessions' / '20260101-000000'
        meta = sess / 'lib/Transfer-Metadata'
        meta.mkdir(parents=True)
        (meta / 'metadata.db').write_bytes(b'local only')
        path = '/user/home/%s/savedata_prospero/%s/%s' % (user, self.title, self.image.name)
        header = bytearray(1304)
        struct.pack_into('<II', header, 0, 0x35504647, 1)
        header[276:276 + len(path)] = path.encode()
        item = {'file': self.image.name, 'header': header.hex(), 'path': path, 'size': self.image.stat().st_size,
                'sha256': hashlib.sha256(self.image.read_bytes()).hexdigest()}
        (meta / 'manifest.json').write_text(json.dumps({'1': {'files': [item]}}))
        (sess / 'orig').mkdir()
        original = sess / 'orig' / self.image.name
        original.write_bytes(b'untouched')
        with TemporaryDirectory(dir=sess.parent) as work, patch.object(app, 'CANCEL', self.stop):
            app.restore_cloud_copy(sess, 1, user, self.title, self.account, [self.image], self.archive, Path(work))
        copies = [p for p in sess.parent.iterdir() if p != sess]
        self.assertEqual(len(copies), 1)
        self.assertTrue((copies[0] / 'cloud-restore').exists())
        self.assertEqual(original.read_bytes(), b'untouched')
        self.assertEqual((copies[0] / 'orig' / self.image.name).read_bytes(), self.image.read_bytes())
        self.assertEqual(app.backup_problem(copies[0], user, self.title, 1), '')

    def test_a_restored_copy_never_stands_in_for_the_last_download(self):
        """Its date is the day it was restored; its saves can be far older."""
        history = {}
        for name in ('20260101-000000', '20260201-000000'):
            history[name] = self.root / name
            history[name].mkdir()
        (history['20260201-000000'] / 'cloud-restore').touch()
        with patch.object(app, 'has_story_saves', return_value=True), patch.object(app, 'recovery_copies', return_value=[]), \
                patch.object(app, 'edited_copy', return_value=False):
            self.assertEqual(app._kept_send_of(history, None)['id'], '20260101-000000')
            del history['20260101-000000']
            self.assertIsNone(app._kept_send_of(history, None))
        with patch.object(app, 'has_story_saves', return_value=True), patch.object(app, 'recovery_copies', return_value=[]), \
                patch.object(app, 'edited_copy', return_value=True):
            self.assertEqual(app._kept_send_of(history, None)['id'], '20260201-000000')       # edited since: offered

    def test_no_room_stops_before_anything_is_written_or_sent(self):
        files = [self.image]
        found = (self.root, 1, 'a' * 8, self.title, self.account, files)
        before = sorted(self.root.iterdir())
        for backup, times in ((None, 1), ('b' * 32, 3)):
            need = app.DISK_MIN_FREE + self.image.stat().st_size * times
            with patch.object(app, 'cloud_download', return_value=found), patch.object(app, 'disk_free', return_value=need - 1), \
                    patch.object(cloud, 'upload') as up, patch.object(cloud, 'download') as down:
                with self.assertRaises(app.Fail) as caught:
                    app.cloud_job('x', backup)
            self.assertEqual(caught.exception.code, 'disk_full')
            up.assert_not_called()
            down.assert_not_called()
        self.assertEqual(sorted(self.root.iterdir()), before)

    def test_the_page_tags_restored_copies_and_translates_every_message(self):
        page = (ROOT / 'ui/app.js').read_text('utf-8')
        listing = page[page.index('  function recentList('):page.index('  // permanently delete a download')]
        self.assertIn('own(here) || own(downloads)', listing)
        self.assertIn("title: i || restored.has(id) ? '' : 'Latest download'", listing)
        self.assertIn('Restored from GarlicSaves', listing)
        self.assertNotIn('modified version of Save Garage', page)
        self.assertIn("const job = st.job?.kind === 'garlic-backup' ? {} : st.job || {};", page)       # never moves the steps
        for path in (ROOT / 'ui/i18n').glob('*.json'):
            words = json.loads(path.read_text('utf-8'))
            for text in ('Back up to GarlicSaves', 'Restore from GarlicSaves', 'Restored from GarlicSaves',
                         'GarlicSaves backups are unavailable right now.', 'Backup saved on GarlicSaves'):
                self.assertTrue(words.get(text), (path.stem, text))


if __name__ == '__main__':
    unittest.main()

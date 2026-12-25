"""Synthetic local checkpoints exercise the regular open and export paths."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from test_recovery import app, post
from test_platforms import money_jsav


class CheckpointTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        for ctx in (patch.object(app, 'DATA', Path(temp.name)),
                    patch.dict(app.STATE, console=None, session=None, slots=[], localEdit=False, xboxCloudSession=False),
                    patch.dict(app.JOB, status='idle', id=1), patch.dict(app.LOCAL_PREVIOUS, {}, clear=True)):
            ctx.start()
            self.addCleanup(ctx.stop)
        self.original = money_jsav()
        self.edited = money_jsav(cash=782)
        app.open_decrypted('SARC0003', self.original, platform={'info': {'source': 'pcport'}})
        self.st = app.STATE
        self.source = Path(self.st['session'])
        self.slot = self.st['slots'][0]
        self.request = dict(selectionId=self.st['selectionId'], slot=self.slot['file'], original=False)
        self.file = self.source / 'edited' / 'SARC0003'
        self.file.parent.mkdir()
        self.file.write_bytes(self.edited)
        self.slot.update(modified=True, changes=[dict(kind='cash', **{'from':500, 'to':782})])

    def checkpoint(self, **args):
        return post('/api/local-checkpoint', dict(self.request, **args))

    def test_export_specific_copy_while_another_save_is_open(self):
        for original in (False, True):
            code, saved = self.checkpoint(original=original)
            self.assertEqual(code, 200)
            row = next(e for e in app.local_edit_files() if e['id'] == saved['id'])
            body = dict(id=row['id'], name=row['name'], revision=row['checkpoint']['revision'])
            from http.client import HTTPConnection
            from http.server import ThreadingHTTPServer
            import json
            import threading
            with ThreadingHTTPServer(('127.0.0.1', 0), app.H) as server:
                thread = threading.Thread(target=server.handle_request, daemon=True)
                server.timeout = 5
                thread.start()
                client = HTTPConnection('127.0.0.1', server.server_port, timeout=10)
                try:
                    client.request('POST', '/api/local-checkpoint-export', json.dumps(body),
                                   {'Content-Type': 'application/json'})
                    response = client.getresponse()
                    self.assertEqual(response.status, 200)
                    self.assertEqual(response.getheader('Content-Type'), 'application/octet-stream')
                    self.assertEqual(response.getheader('Cache-Control'), 'no-store')
                    self.assertEqual(response.getheader('Content-Disposition'), 'attachment; filename="SARC0003"')
                    self.assertEqual(response.read(), self.original if original else self.edited)
                finally:
                    client.close()
                    thread.join(timeout=6)
            self.assertEqual(self.st['selectionId'], self.request['selectionId'])
            self.assertEqual(self.file.read_bytes(), self.edited)

    def test_checkpoint_download_rejects_stale_unverified_and_damaged_copies(self):
        code, saved = self.checkpoint()
        row = next(e for e in app.local_edit_files() if e['id'] == saved['id'])
        body = dict(id=row['id'], name=row['name'], revision=row['checkpoint']['revision'])
        def refused(**changes):
            code, result = post('/api/local-checkpoint-export', dict(body, **changes))
            self.assertEqual(code, 409, result)
        refused(id=self.source.name)
        refused(id='../' + row['id'])
        refused(name='memory.dat')
        refused(name='../SARC0003')
        refused(revision='changed')
        refused(extra=True)
        with patch.dict(app.JOB, status='running'):
            refused()
        target = self.source.parent / row['id'] / 'edited' / 'SARC0003'
        target.write_bytes(self.original)
        refused()
        target.unlink()
        refused()
        try:
            target.symlink_to(self.file)
        except OSError:
            return  # Windows accounts without symlink privileges
        refused()

    def test_create_deduplicate_reopen_export(self):
        code, edited = self.checkpoint()
        self.assertEqual(code, 200, edited)
        self.assertEqual(self.checkpoint()[1]['id'], edited['id'])
        code, original = self.checkpoint(original=True)
        self.assertEqual(code, 200, original)
        self.assertNotEqual(original['id'], edited['id'])
        self.assertEqual(len(app.local_edit_files()), 3)
        self.assertEqual(self.st['selectionId'], self.request['selectionId'])
        self.file.write_bytes(money_jsav(cash=900))
        for copy, data in [(original, self.original), (edited, self.edited)]:
            app.close_decrypted(self.st['selectionId'])
            code, state = post('/api/local-reopen', {'id': copy['id']})
            self.assertEqual(code, 200, state)
            self.assertEqual(state['platform']['source'], 'pcport')
            self.assertEqual(app.export_save({'selectionId':[state['selectionId']], 'slot':[self.slot['file']]}),
                             ('SARC0003', data))

    def test_reject_stale_busy_wrong_slot_and_incomplete(self):
        for args in [dict(selectionId='stale'), dict(slot='sdimg_SAVEDATASARC0002'), dict(original='false')]:
            self.assertEqual(self.checkpoint(**args)[0], 409)
        with patch.dict(app.JOB, status='running'):
            self.assertEqual(self.checkpoint()[0], 409)
        with patch.object(os, 'replace', side_effect=OSError('full')):
            self.assertEqual(self.checkpoint()[0], 409)
        self.assertEqual(list(self.source.parent.iterdir()), [self.source])
        self.assertEqual(self.file.read_bytes(), self.edited)

    def test_capacity_stops_new_checkpoints_without_deleting_copies(self):
        code, first = self.checkpoint()
        self.assertEqual(code, 200)
        storage = post('/api/local-checkpoint-limit', dict(limit=1, revision=''))
        self.assertEqual(storage[0], 200, storage)
        self.assertEqual(self.checkpoint()[1]['id'], first['id'])  # duplicate at capacity
        code, error = self.checkpoint(original=True)
        self.assertEqual(code, 409)
        self.assertEqual(error['error'], 'checkpoint_limit')
        self.assertEqual((self.source.parent / first['id'] / 'edited' / 'SARC0003').read_bytes(), self.edited)
        self.assertEqual(post('/api/local-checkpoint-limit', dict(limit=0, revision=''))[0], 409)
        revision = storage[1]['revision']
        for limit in [True, -1, 10001, '3', 1.5]:
            self.assertEqual(post('/api/local-checkpoint-limit', dict(limit=limit, revision=revision))[0], 409)
        self.assertEqual(post('/api/local-checkpoint-limit', dict(limit=0, revision=revision))[0], 200)
        self.assertEqual(self.checkpoint(original=True)[0], 200)
        self.assertEqual(self.file.read_bytes(), self.edited)

    def test_broken_settings_do_not_erase_protections_or_hide_copies(self):
        code, first = self.checkpoint()
        self.assertEqual(code, 200)
        (app.DATA / 'checkpoint-limit.json').write_text('broken')
        self.assertEqual(self.checkpoint(original=True)[0], 409)
        self.assertIn(first['id'], [x['id'] for x in app.local_edit_files()])
        self.assertEqual(post('/api/local-checkpoint-limit', dict(limit=0, revision=''))[0], 409)
        self.assertEqual((app.DATA / 'checkpoint-limit.json').read_text(), 'broken')

    def test_substituted_valid_save_rejected(self):
        code, copy = self.checkpoint()
        self.assertEqual(code, 200, copy)
        dest = self.source.parent / copy['id']
        (dest / 'edited' / 'SARC0003').write_bytes(self.original)
        app.close_decrypted(self.st['selectionId'])
        self.assertEqual(post('/api/local-reopen', {'id':copy['id']})[0], 409)
        self.assertFalse(self.st['localEdit'])

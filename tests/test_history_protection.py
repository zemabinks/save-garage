"""Private history labels are independent of slot notes, save contents and transfers."""
import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from test_recovery import app, CONSOLE, make_session, make_copy, post, stamp


class HistoryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        data = Path(temp.name)
        for ctx in (patch.object(app, 'DATA', data),
                    patch.dict(app.STATE, console=CONSOLE, session=None, slots=[], localEdit=False),
                    patch.dict(app.JOB, status='idle', id=1)):
            ctx.start()
            self.addCleanup(ctx.stop)
        self.base = data / 'consoles' / CONSOLE['hostId'] / 'sessions' / stamp(120)
        make_session(self.base)
        self.recovery = make_copy(self.base, 'a' * 24, time.time() - 30)
        self.edit = data / 'decrypted-edits' / ('f' * 24)
        (self.edit / 'edited').mkdir(parents=True)
        (self.edit / 'edited' / 'SARC0001').write_bytes(b'JSAV')
        self.key = CONSOLE['hostId'] + '/' + self.base.name

    def save(self, key, protect=True, version='', name='My  copy'):
        return post('/api/local-history-note', dict(id=key, protected=protect, name=name,
                                                    note='hello\nworld', version=version))

    def test_edit_protection_stale_form_and_existing_folder_action(self):
        code, result = self.save(self.edit.name)
        self.assertEqual(code, 200)
        self.assertEqual(result['name'], 'My copy')
        self.assertEqual(result['note'], 'hello world')
        self.assertEqual(app.kept_folder(self.edit.name), self.edit)
        self.assertEqual(self.save(self.edit.name, False)[0], 409)
        self.assertEqual(post('/api/local-delete', dict(kind='edited', id=self.edit.name))[0], 409)
        self.assertEqual((self.edit / 'edited' / 'SARC0001').read_bytes(), b'JSAV')
        self.assertEqual(self.save(self.edit.name, False, result['version'])[0], 200)
        self.assertEqual(post('/api/local-delete', dict(kind='edited', id=self.edit.name))[0], 200)

    def test_protected_recovery_blocks_parent_in_both_lists(self):
        key = self.key + '/' + self.recovery.name
        self.assertEqual(self.save(key)[0], 200)
        app.STATE['session'] = str(self.recovery)
        for kind, full in [('download', self.key), ('recovery', key)]:
            for item in (full, full.split('/', 1)[1]):
                code, result = post('/api/local-delete', dict(kind=kind, id=item))
                self.assertEqual((code, result['error']), (409, 'history_protected'))
                self.assertTrue(self.recovery.exists())
                self.assertEqual(app.STATE['session'], str(self.recovery))

    def test_invalid_inputs_and_interrupted_update(self):
        for key in ('data', 'open', '', '../data', self.base.name, '1' * 24):
            self.assertEqual(self.save(key)[0], 409)
        self.assertEqual(self.save(self.key, 1)[0], 409)
        self.assertEqual(self.save(self.key, name={})[0], 409)
        code, row = self.save(self.key)
        self.assertEqual(code, 200)
        with patch.object(os, 'replace', side_effect=OSError('full')):
            self.assertEqual(self.save(self.key, False, row['version'])[0], 409)
        self.assertEqual(app.history_notes()[self.key], row)
        self.assertEqual(post('/api/local-delete', dict(kind='download', id=self.key))[0], 409)

    def test_damaged_metadata_does_not_unlock_files(self):
        self.assertEqual(self.save(self.edit.name)[0], 200)
        (app.DATA / 'save-history.json').write_text('{"v":1,', 'utf-8')
        self.assertEqual(post('/api/local-delete', dict(kind='edited', id=self.edit.name))[0], 409)
        self.assertTrue(self.edit.exists())

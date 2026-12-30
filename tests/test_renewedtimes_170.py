# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Renewed save details go into the transfer too (engine/app.match_renewed_times, GitHub #777): the time in the header the
PS5 gets before each file, and the title's last_modified_time. A save without a new revision is sent as before."""
import json
import os
import shutil
import sqlite3
import struct
import sys
import tempfile
import unittest
from contextlib import ExitStack, closing
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'engine'))
import app  # noqa: E402
import encsave as E  # noqa: E402
import savetimes  # noqa: E402
from test_cloud_revision_158 import EDITED, SAVED, game_sfo  # noqa: E402
from test_overwrite_upload import make_gfp5  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
ONE, TWO = 'sdimg_SAVEDATASARC0003', 'sdimg_SAVEDATASARC0004'
FOLDER = '/user/home/138c0dbf/savedata_prospero/PPSA01289/'
at = lambda item, off: struct.unpack_from('<Q', bytes.fromhex(item['header']), off)[0]      # noqa: E731


class Times(unittest.TestCase):
    def setUp(self):
        self.sess = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.sess, ignore_errors=True)
        up = self.sess / 'upload'
        up.mkdir()
        self.db, self.manifest = up / 'generated-metadata.db', up / 'generated-upload-manifest.json'
        shutil.copyfile(ROOT / 'vendor' / 'poc' / 'templates' / 'single-save.db', self.db)
        with closing(sqlite3.connect(self.db)) as db:
            db.execute('UPDATE users_savedata_tbl SET last_modified_time = ?', (SAVED + 11,))
            db.commit()
        self.manifest.write_text(json.dumps({'137': {
            'files': [{'path': FOLDER + n, 'file': n, 'size': 4096, 'sha256': '',
                       'header': make_gfp5(137, FOLDER + n, 4096, SAVED, atime=SAVED, ctime=SAVED + 3)} for n in (ONE, TWO)],
            'final_header': make_gfp5(137, '', 0, 0, final=True)}}))

    def sfo(self, name, raw):
        d = self.sess / 'mod' / name / 'sce_sys'
        d.mkdir(parents=True)
        (d / 'param.sfo').write_bytes(raw)

    def title_time(self):
        raw = self.sess / 'raw.db'                 # the bytes as they are sent, without a -wal beside them
        raw.write_bytes(self.db.read_bytes())
        with closing(sqlite3.connect(raw)) as db:
            return db.execute('SELECT last_modified_time FROM users_savedata_tbl').fetchone()[0]

    def files(self):
        return json.loads(self.manifest.read_text())['137']['files']

    def test_a_renewed_save_carries_its_new_time(self):
        self.sfo(ONE, E.fresh_revision(game_sfo(), EDITED)[0])
        before = json.loads(self.manifest.read_text())
        self.assertEqual(app.match_renewed_times(self.sess, self.db, self.manifest, now=EDITED + 60), {ONE: EDITED})
        one, two = self.files()
        self.assertEqual([at(one, o) for o in (savetimes.HEADER_MTIME, 0xC0, 0xE0)], [EDITED] * 3)
        self.assertEqual(at(one, 0x20), 4096)
        self.assertEqual(two, before['137']['files'][1])                   # the save beside it is as it was
        self.assertEqual(json.loads(self.manifest.read_text())['137']['final_header'], before['137']['final_header'])
        self.assertEqual(self.title_time(), EDITED)

    def test_an_edit_without_the_switch_is_sent_as_before(self):
        self.sfo(ONE, game_sfo())                                          # its param.sfo keeps the game's time
        before = self.manifest.read_bytes(), self.db.read_bytes()
        self.assertEqual(app.match_renewed_times(self.sess, self.db, self.manifest, now=EDITED + 60), {})
        self.assertEqual((self.manifest.read_bytes(), self.db.read_bytes()), before)

    def test_never_a_time_in_the_future(self):
        self.sfo(ONE, E.fresh_revision(game_sfo(), EDITED)[0])
        before = self.manifest.read_bytes()
        self.assertEqual(app.match_renewed_times(self.sess, self.db, self.manifest, now=EDITED - 1), {})
        self.assertEqual(self.manifest.read_bytes(), before)

    def test_unreadable_things_are_left_alone(self):
        self.sfo(ONE, b'not a param.sfo')
        doc = json.loads(self.manifest.read_text())
        doc['137']['files'][1] = {'path': 'x', 'file': '../' + ONE, 'size': 1}
        self.manifest.write_text(json.dumps(doc))
        self.assertEqual(app.match_renewed_times(self.sess, self.db, self.manifest, now=EDITED + 60), {})

    def test_the_title_time_never_goes_back(self):
        with closing(sqlite3.connect(self.db)) as db:
            db.execute('UPDATE users_savedata_tbl SET last_modified_time = ?', (EDITED + 30,))
            db.commit()
        self.sfo(ONE, E.fresh_revision(game_sfo(), EDITED)[0])
        app.match_renewed_times(self.sess, self.db, self.manifest, now=EDITED + 60)
        self.assertEqual(self.title_time(), EDITED + 30)

    def test_the_send_back_does_it(self):
        self.sfo(ONE, E.fresh_revision(game_sfo(), EDITED)[0])
        state = {'session': str(self.sess), 'console': {'hostId': 'id', 'host': 'example', 'firmware': '0'}, 'title': 'game',
                 'slots': [], 'user': {'name': 'example', 'id': '1'}, 'entryId': 137}
        with ExitStack() as stack:
            stack.enter_context(patch.dict(app.STATE, state))
            stack.enter_context(patch.dict(app.JOB))
            for name in ('run_tool', 'backup_ready', 'prefix_path', 'relay', 'refused_key_request', 'log'):
                stack.enter_context(patch.object(app, name))
            stack.enter_context(patch.object(app.time, 'sleep'))
            stack.enter_context(patch.object(app, 'spawn', return_value=SimpleNamespace(stdout=[])))
            with self.assertRaises(app.Fail):
                app.job_upload()
        self.assertEqual(at(self.files()[0], savetimes.HEADER_MTIME), EDITED)


if __name__ == '__main__':
    unittest.main()

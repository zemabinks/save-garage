# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""An earlier download whose list of files (metadata.db) can't be opened (u2iq9, Discord, 27 Dec 2026, Windows, 1.69.1).

It ended as "Problem: internal" with OperationalError('unable to open database file'). It has its own card now, says that
the other downloads are fine and never tells anyone to delete the PS5's save, and what was open stays open.
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'engine'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import app
from test_internalopen_1601 import request
from test_recovery import CONSOLE, make_session

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / 'ui' / 'app.js').read_text('utf-8')
NAME = '20261226-120000'


class Unreadable(unittest.TestCase):
    def opened(self, spoil):
        with tempfile.TemporaryDirectory() as folder, patch.object(app, 'DATA', Path(folder)), patch.object(app, 'TOKEN', ''), \
                patch.dict(app.STATE, {'console': CONSOLE, 'session': 'before', 'localEdit': False}), \
                patch.dict(app.JOB, {'status': 'idle'}), patch.object(app, 'say_log'):
            sess = Path(folder) / 'consoles' / CONSOLE['hostId'] / 'sessions' / NAME
            make_session(sess)
            spoil(sess / 'lib' / 'Transfer-Metadata' / 'metadata.db')
            code, _, answer = request('POST', '/api/open-history', [('Content-Type', 'application/json'), ('X-Save-Garage', '1')]
                                      + [('Content-Length', str(len(BODY)))], BODY)
            return code, json.loads(answer), app.STATE['session']

    def test_a_missing_or_broken_list_has_its_own_card(self):
        for spoil in (lambda db: db.unlink(), lambda db: db.write_bytes(b'not a database' * 200)):
            code, answer, still = self.opened(spoil)
            self.assertEqual(answer.get('error'), 'kept_unreadable', (code, answer))
            self.assertIn(NAME, answer.get('detail', ''))
            self.assertEqual(still, 'before')

    def test_the_card_in_every_language(self):
        i = JS.index("    kept_unreadable: {tone: 'warn'")
        card = JS[i:JS.index('\n', i)]
        self.assertIn('why: ERR.kept_unreadable', card)
        self.assertIn('Don’t delete the save on your PS5 until a download opens.', card)
        for path in (ROOT / 'ui/i18n').glob('*.json'):
            words = json.loads(path.read_text('utf-8'))
            for text in ('This download can’t be opened', 'Don’t delete the save on your PS5 until a download opens.'):
                self.assertTrue(words.get(text), (path.stem, text))


BODY = json.dumps({'session': NAME}).encode()


if __name__ == '__main__':
    unittest.main()

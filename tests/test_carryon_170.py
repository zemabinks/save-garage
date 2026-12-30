# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""carryon-170 (sematary_graveman3: "it says I have nothing to send even though I have my edited files ready"). A restart
opens no download after a few hours. The Connect and Download steps now name the download to carry on with
(state.keptSend), say when its edits aren't on the PS5 yet, and open it to edit or to send. The empty Send back step says
why edits can be missing there. cheex90: the export section is called what it does, and Find a feature finds it."""
import json
import shutil
import unittest
from pathlib import Path

import nodescript

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / 'ui' / 'app.js').read_text('utf-8')


def cut(start, end):
    i = JS.index(start)
    return JS[i:JS.index(end, i)]


@unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
class Card(unittest.TestCase):
    def card(self, state, here=True):
        script = ("const nf = {format: String}, ic = () => '', esc = String, when = d => 'WHEN ' + d, running = () => false,"
                  "folderButton = () => 'FOLDER', returnFile = null, onThisComputer = () => %s;\n%s\nconsole.log(JSON.stringify(savesSafe(%s)));"
                  % (json.dumps(here), cut('  const carryOn = k =>', '\n\n  // open a save of an earlier download'), json.dumps(state)))
        return json.loads(nodescript.run(['node', '-e', script], capture_output=True, text=True, check=True).stdout)

    def test_edits_from_last_time(self):
        out = self.card({'savesHere': 3, 'keptSend': {'id': 'x1', 'date': 'd1', 'edited': True, 'sent': False}})
        self.assertIn('Your edits from last time are still here.', out)
        self.assertIn('data-act="open-kept" data-to="edit" data-id="x1"', out)
        self.assertIn('data-act="open-kept" data-id="x1"', out)
        self.assertIn('WHEN d1', out)

    def test_a_download_without_edits(self):
        out = self.card({'savesHere': 3, 'keptSend': {'id': 'x1', 'date': 'd1', 'edited': False, 'sent': False}})
        self.assertIn('Carry on with your last download?', out)
        self.assertNotIn('Open it to send', out)

    def test_no_console_found_yet_and_a_save_open(self):
        self.assertIn('Your downloads are safe on this computer.', self.card({'savesHere': 3, 'keptSend': None}))
        self.assertEqual(self.card({'savesHere': 3, 'hasSession': True, 'keptSend': {'id': 'x'}}), '')
        self.assertEqual(self.card({'savesHere': 3, 'keptSend': {'id': 'x'}}, here=False), '')


class Page(unittest.TestCase):
    def test_open_it_to_edit_goes_to_edit(self):
        self.assertIn("returnFile || b.dataset.to === 'edit' ? 'edit' : 'send'", cut("if (a === 'open-kept')", 'return;\n    }'))

    def test_nothing_to_send_says_why(self):
        self.assertIn('Did you edit already?', cut('if (!st.readyToUpload && !target) {', '\n    }\n'))

    def test_export_can_be_found(self):
        self.assertIn('Export this save', cut('const downloadOut = () =>', '</details>`;'))
        self.assertIn("['Export this save', [W_EDIT], 'export save file button", JS)


if __name__ == '__main__':
    unittest.main()

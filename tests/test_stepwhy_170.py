# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""1.70.0 (Discord, 27 December 2026: dingleberrymudslide): "wont let me pick the send back option, its grayed out". A step at
the top that can't be opened yet was a disabled button that said nothing. It now says why, in its tooltip and on a click."""
import json
import re
import shutil
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import nodescript                                                                   # noqa: E402

APP = (ROOT / 'ui' / 'app.js').read_text('utf-8')


def fn(name):
    at = APP.index(f'\n  function {name}(')
    return APP[at:APP.index('\n  }\n', at) + 4]


@unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
class StepWhy(unittest.TestCase):
    def why(self, step, state, running=False, preview=False):
        js = f"const S = {{editorPreview: {json.dumps(preview)}}}, T = s => s, running = () => {json.dumps(running)};\n{fn('available')}\n{fn('stepWhy')}\nconsole.log(stepWhy({json.dumps(step)}, {json.dumps(state)}));"
        r = nodescript.run(['node', '-e', js], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout.rstrip('\n')

    def test_preview_opens_the_editor_only(self):
        self.assertEqual(self.why('edit', {}, preview=True), '')
        self.assertTrue(self.why('send', {}, preview=True).startswith('No save downloaded yet.'))
        self.assertIn('Another task', self.why('edit', {}, preview=True, running=True))

    def test_each_reason(self):
        paired = {'garlic': {}, 'console': {'name': 'PS5'}, 'paired': True}
        self.assertEqual(self.why('pair', {'garlic': {}}), 'Choose your PS5 first')
        self.assertEqual(self.why('download', {'garlic': {}}), 'Choose your PS5 first')
        self.assertEqual(self.why('download', {'garlic': {}, 'console': {'name': 'PS5'}}), 'Pair your PS5 first')
        for step in ('edit', 'send'):
            self.assertTrue(self.why(step, paired).startswith('No save downloaded yet.'))
        filed = {**paired, 'localEdit': True, 'hasSession': True}          # his case: a backup opened from the computer
        self.assertIn('choose Send to PS5 in the box “A save file on this computer”', self.why('send', filed))
        self.assertIn('Close the file', self.why('download', filed))

    def test_an_open_step_has_no_reason(self):
        full = {'garlic': {}, 'console': {'name': 'PS5'}, 'paired': True, 'hasSession': True}
        for step in ('connect', 'signin', 'pair', 'download', 'edit', 'send'):
            self.assertEqual(self.why(step, full), '')
            self.assertEqual(self.why(step, full, running=True), 'Another task is running. Wait for it to finish.')


class Page(unittest.TestCase):
    def test_a_grey_step_can_be_clicked_and_goes_nowhere(self):
        route = fn('renderRoute')
        self.assertIn('aria-disabled="true"', route)
        self.assertNotRegex(route, r"'' : 'disabled'")
        go = APP[APP.index("if (a === 'go') {"):][:2200]
        self.assertRegex(go, r"\.step\[aria-disabled=\"true\"\]'\)\) \{[^\n]*")
        self.assertLess(go.index('return; }'), go.index('S.manualView'))
        self.assertLess(go.index('aria-disabled'), go.index('S.manualView'))

    def test_the_busy_card_says_how_to_stop_a_waiting_transfer(self):
        # Discord, 28 December 2026 (nickmarczy): "Keeps saying another task running", a send-back that still waited for the PS5
        card = APP[APP.index("    busy: {tone: 'warn', title: 'Save Garage is still busy'"):][:400]
        said = 'A transfer that is still waiting for your PS5 can be stopped: press Cancel under its progress.'
        self.assertIn(said, card)
        self.assertIn('data-act="cancel">Cancel</button>', APP)
        for f in (ROOT / 'ui' / 'i18n').glob('*.json'):
            words = json.loads(f.read_text('utf-8'))
            self.assertIn(words['Cancel'].lower(), words[said].lower(), f.name)      # the button by the name it has there

    def test_every_language_has_the_sentences(self):
        said = re.findall(r"T\('((?:[^'\\]|\\.)*)'\)", fn('stepWhy')) + ['Pair your PS5 first', 'Choose your PS5 first']
        for f in (ROOT / 'ui' / 'i18n').glob('*.json'):
            d = json.loads(f.read_text('utf-8'))
            for s in said:
                self.assertTrue(d.get(s), f'{f.name}: {s}')


if __name__ == '__main__':
    unittest.main()

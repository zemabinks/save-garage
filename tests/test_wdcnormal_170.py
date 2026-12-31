# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""The note that an earlier clothing edit is in another save now (1.70.0; arran592_26103 on Discord, 28 Dec 2026, "messed up
saves": he took it for saves that had changed places): it says when that is normal, and that Save Garage moved nothing."""
import json
import unittest
from pathlib import Path

UI = Path(__file__).resolve().parent.parent / 'ui'
JS = (UI / 'app.js').read_text('utf-8')
SAYS = 'That is normal if you saved the game into another slot after the edit. Save Garage didn’t move any save.'


class Note(unittest.TestCase):
    def test_only_when_another_save_has_the_clothes(self):
        i = JS.index('  function wdcDraw() {')
        body = JS[i:JS.index('\n  }\n', i)]
        self.assertRegex(body, r"\$\{missing \? `<p>Usually the send-back didn’t finish[\s\S]+?` : '<p>" + SAYS.replace('.', r'\.') + "</p>'\\}")

    def test_in_every_language(self):
        for f in (UI / 'i18n').glob('*.json'):
            self.assertIn(SAYS, json.loads(f.read_text('utf-8')), f.stem)


if __name__ == '__main__':
    unittest.main()

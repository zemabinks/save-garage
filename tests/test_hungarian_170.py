# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Hungarian (Magyar), the page's 17th language (1.70.0, GitHub #901, Fater42's translation): every text of the others,
the language picker and the page's startup fallback, and Save Garage's own clothing names."""
import json
from collections import Counter
from pathlib import Path
import re
import unittest

import synth  # noqa: F401  (puts engine/ on sys.path)
import garmentnames_i18n as N
import pagecheck

UI = Path(__file__).resolve().parents[1] / 'ui'


class Hungarian(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.hu = json.loads((UI / 'i18n' / 'hu.json').read_text('utf-8'))
        cls.de = json.loads((UI / 'i18n' / 'de.json').read_text('utf-8'))

    def test_every_text(self):
        self.assertEqual(self.hu.keys(), self.de.keys())
        holes = re.compile(r'\{\d+\}')
        for key, value in self.hu.items():
            self.assertTrue(value.strip(), key)
            self.assertEqual(Counter(holes.findall(value)), Counter(holes.findall(key)), key)
            self.assertNotRegex(value, r'—|\s–', key)

    def test_texts_belong_to_their_english(self):
        """Three texts of the contributed file held the translation of the text beside them."""
        self.assertEqual(self.hu['Import a shared car'], 'Megosztott autó importálása')
        for key, value in self.hu.items():
            for name in ('PowerShell', 'Xbox', 'BuckMe', 'GitHub'):
                if name in value:
                    self.assertIn(name, key, value)

    def test_picker_and_startup_fallback(self):
        self.assertIn("['hu', 'Magyar']", (UI / 'i18n.js').read_text('utf-8'))
        page = pagecheck.page(['app.js (missing)'], 'hu-HU,hu;q=0.9,en;q=0.8', UI)
        self.assertIn('<html lang="hu" dir="ltr">', page)
        self.assertIn('A Save Garage oldala nem töltődött be teljesen', page)

    def test_clothing_names(self):
        self.assertIsNone(N.LANGS['hu'])                      # the game ships no Hungarian: its names stay English
        self.assertEqual(sorted(N.DESC['hu']), sorted(N.DESC['de']))
        self.assertEqual(N.DESC['hu']['Tactical gloves'], 'Taktikai kesztyű')


if __name__ == '__main__':
    unittest.main()

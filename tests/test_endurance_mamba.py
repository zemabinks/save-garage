# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""The Endurance Mamba GT is added as Wyman's scrapyard gives it (a player's own car), not the modded research recipe."""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'engine'))

import garage as g  # noqa: E402
import standout  # noqa: E402

MODEL, PRESET = 0x63171d46, 0x9703cc21


class EnduranceMamba(unittest.TestCase):
    def test_recipe_is_the_clean_car(self):
        b = g._standout_build(MODEL, PRESET, standout.recipe(MODEL, PRESET))
        self.assertEqual(b['upgrades'], [])                                    # no nitrous, turbo or transmission
        self.assertIn(0x80e23d10, b['parts'])                                  # 36 Retro
        for w in (0x99519785, 0x2d588206, 0xe241f466, 0x4b04cc43):             # Chalk, engine 4, Forgbilt rims, purple flame
            self.assertNotIn(w, b['parts'])


if __name__ == '__main__':
    unittest.main()

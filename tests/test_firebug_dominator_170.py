# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""GitHub #831: the Firebug Dominator is added as a player's own, unchanged car (red, striped, the supercharger through the
hood), not as the grey car with a closed hood the research recipe gives."""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'engine'))

import garage as g  # noqa: E402
import standout  # noqa: E402
import standoutdata  # noqa: E402

KEY = (0x04ce68ac, 0x52d5b685)


class FirebugDominator(unittest.TestCase):
    def test_the_players_car(self):
        r = standout.recipe(*KEY)
        self.assertEqual(r['source'], "A player's own car (GitHub #831)")
        b = g._standout_build(*KEY, r)                          # every field, the slots and the checksum
        self.assertNotIn('transmission', b['upgrades'])         # the research car had been worked on
        self.assertEqual((len(r['parts']), len(r['children'])), (163, 31))
        self.assertNotIn((0x1b0f3a0e, 0x7c8b37cc, True), r['children'])

    def test_the_table_share_codes_count_on_stays(self):
        self.assertEqual(len(standoutdata.RECIPES[KEY]['parts']), 174)
        self.assertEqual(list(standout.RECIPES)[:len(standoutdata.RECIPES)], list(standoutdata.RECIPES))


if __name__ == '__main__':
    unittest.main()

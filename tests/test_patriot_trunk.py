# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""The '92 Patriot (patriot3) gets the game's own 6-slot trunk when it is added, plain or armed; until 1.69.1 it had no
trunk row, so a bag came straight back out. The other vehicles outside the car classes stay as they were."""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import synth  # noqa: E402,F401
import featurelib as fl  # noqa: E402
import garage as g  # noqa: E402
from test_garage_trunks_add_157 import added, base_save, guids  # noqa: E402

PATRIOT = g.J('patriot3')


def trunk(kids):
    return [(k['item'] & g.M32, k['eq']) for k in kids if (k['slot'] & g.M32) == g.S_TRUNK]


class PatriotTrunk(unittest.TestCase):
    def test_added_with_its_trunk(self):
        b = base_save()
        out, log = g.apply(b, {'add': [{'model': fl.hexid(PATRIOT)}], 'experimental': True})
        _, kids, _ = added(out, guids(b), PATRIOT)
        self.assertEqual([i for i, _ in trunk(kids)], [g.TRUNK_ITEM[6] & g.M32])
        self.assertEqual(log[0]['trunk'], 6)

    def test_only_the_patriot_changed(self):
        self.assertEqual(set(g.PATRIOT_TRUNK), {PATRIOT})
        for n in ('stockade', 'guardiantx2', 'bison4', 'rhino', 'brigade'):
            self.assertFalse(any(slot == g.S_TRUNK for _, slot, _ in g._vehicle_child_rows(g.J(n))), n)


if __name__ == '__main__':
    unittest.main()

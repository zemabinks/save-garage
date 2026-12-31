# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""1.70.0 (dxzq on Discord, 28 Dec 2026: the Purple Drank Emerus "have not the same print"): six Standout Vehicles are added
as the game's own cars. The recipes of the research collection came from cars players had changed."""
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'engine'))

import garage as g  # noqa: E402
import garagemods as gm  # noqa: E402
import standout  # noqa: E402
import standoutdata  # noqa: E402

JS = (ROOT / 'ui' / 'app.js').read_text('utf-8')
THRAX, DRANK, RUBY = (0x3e3d1f59, 0x9f91b4b6), (0x4ee74355, 0xc40c688d), (0x4ee74355, 0xa5871f08)
PHOENIX, WINDSOR, DUBSTA = (0x831a21d5, 0xdcad3f31), (0x8cf5cae1, 0xeb876476), (0x462fe277, 0xbea54383)
# parts words and child rows (with the registration), and the upgrades the game itself puts on the car
CARS = {THRAX: (168, 21, ['turbo']), DRANK: (150, 30, ['nitrous']), RUBY: (159, 37, []), PHOENIX: (167, 25, ['nitrous']),
        WINDSOR: (158, 29, []), DUBSTA: (172, 27, ['transmission'])}


class OwnStandouts(unittest.TestCase):
    def test_each_is_the_games_own_car(self):
        for k, (words, rows, upgrades) in CARS.items():
            r, old = standout.recipe(*k), standoutdata.RECIPES[k]
            b = g._standout_build(*k, r)                        # every field, the slots and the checksum
            self.assertEqual((len(r['parts']), len(r['children']), b['upgrades']), (words, rows, upgrades), r['name'])
            self.assertEqual((r['item'], r['spec'], r['name'], b['preset']), (old['item'], old['spec'], old['name'], k[1]))
            self.assertEqual(r['children'][0], (g.REGISTRATION_ITEM, g.S_REGISTRATION, True))
            if k not in (THRAX, PHOENIX):                       # the game gives these two stage 4 itself
                self.assertFalse([w for w in r['parts'] if gm.NAME.get(w) == 'Engine Upgrade Stage 4'], r['name'])

    def test_the_purple_drank_has_its_paint_and_no_livery(self):
        shared = set(gm.words(gm.LOOSE['livery'])) | set(gm.slots(DRANK[0])['livery']['options'])
        self.assertFalse(shared & set(standout.recipe(*DRANK)['parts']))
        self.assertTrue(shared & set(standoutdata.RECIPES[DRANK]['parts']))      # the camouflage somebody had put on
        self.assertIn(0x534c7f1b, standout.recipe(*DRANK)['parts'])              # the part the game links to this standout

    def test_a_photo_of_the_old_car_is_not_shown(self):
        for k in (THRAX, DRANK, PHOENIX, DUBSTA):
            self.assertIsNone(standout.picture(*k))
        for k in (RUBY, WINDSOR):                                # these look the same
            self.assertIsNotNone(standout.picture(*k))

    def test_the_card_says_so(self):
        self.assertEqual(standout.standoutplayers.OWN_170, frozenset(CARS))
        self.assertIn("${v.ownCar ? `<p class=\"note ga-card-note\">${esc(GA_OWN_CAR)}</p>`", JS)
        self.assertIn("${v.unshownPaint ? `<p class=\"note ga-card-note\">${esc(GA_UNSHOWN_PAINT)}</p>`", JS)

    def test_the_table_share_codes_count_on_stays(self):
        self.assertEqual(list(standout.RECIPES)[:len(standoutdata.RECIPES)], list(standoutdata.RECIPES))


if __name__ == '__main__':
    unittest.main()

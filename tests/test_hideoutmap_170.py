"""1.70.0 (#604, and players stuck on Kamar Devon Community Center): every gang hideout with a luxury watch is mapped to the
watch it gives, the Novak ones included, and the bulk adds leave the Novak watches out like the other luxury watches."""
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'engine'))
import collectibles2 as K
import featurelib as fl
import gangs as G
import garmentnames
import hideoutwatches as HW
import items

DEVON = 'compoundpttyabandonedcommunitycenter'
SARC2 = pathlib.Path('/home/helm/projects/gta-6-save/saves/SARC0002')
ARGONAUT = 0x6f88a32d
CODE = {'lucia': 'L', 'jason': 'J'}


class Mapped(unittest.TestCase):
    def test_every_hideout_with_a_watch_key_has_its_garment(self):
        self.assertEqual(set(HW.LOCATION_GARMENT), {o for o, _ in K.HIDEOUT_WATCHES})
        brand = dict(K.HIDEOUT_WATCHES)
        for o, (who, name) in HW.LOCATION_GARMENT.items():
            e = items.ITEMS[HW.J(name)]
            self.assertEqual((e['c'], e['l']), (CODE[who], 4), name)
            self.assertIn('watch', e['tg'])
            self.assertIn('garment_s01_watch' + brand[o].rstrip('0123456789') + '_', name)       # the key is of its brand
        self.assertEqual(len({n for _, n in HW.LOCATION_GARMENT.values()}), 8)                   # no watch twice

    def test_the_novak_watches(self):
        self.assertEqual(HW.J(HW.LOCATION_GARMENT[DEVON][1]), ARGONAUT)
        self.assertEqual(garmentnames.parts(ARGONAUT)[0], 'Novak Laurent Argonaut (Platinum & Sapphire)')
        for h, n in HW.NOVAK.items():
            self.assertTrue(garmentnames.parts(h)[0].startswith('Novak Laurent '))
            self.assertIn('watch', items.ITEMS[h]['tg'])
            if n:
                self.assertEqual(HW.J(n) & 0xffffffff, h)
        self.assertEqual({h for w in CODE for h in HW._watches(w, 'novak')}, set(HW.NOVAK))
        for w in CODE:                                        # what gave Jason the hideout's watch before the pickup
            self.assertFalse(set(HW.NOVAK) & {int(i, 16) for i in items.clothing_ids(w, watches=False)})


@unittest.skipUnless(SARC2.exists(), 'the save is not on this computer')
class Stuck(unittest.TestCase):
    """A save with Kamar Devon's Novak watch seen and not taken while Jason owns it from a bulk add."""
    @classmethod
    def setUpClass(cls):
        cls.b = SARC2.read_bytes()

    def one(self, r):
        return next(x for x in r['locations'] if x['owner'] == DEVON)

    def test_the_clear_takes_it(self):
        x = self.one(G.read(self.b))
        self.assertEqual((x['clearWhy'], x['watch116Basis']), (None, 'known'))
        out, _ = G.apply(self.b, {'clear_found': [x['id']], 'experimental': True})
        self.assertTrue(self.one(G.read(out))['cleared'])
        self.assertTrue(G._watch_keys(out)[DEVON])            # its collectible key found with it, as the pickup leaves it
        self.assertIn(ARGONAUT, HW._owned(out)[0]['jason'])
        self.assertNotIn(DEVON, [y['owner'] for y in HW.read(out)['locations']])

    def test_or_the_watch_goes_so_the_game_can_give_it(self):
        x = self.one(HW.read(self.b))
        self.assertEqual((x['basis'], x['canRepair'], [g['id'] for g in x['garments']]), ('known', True, ['6f88a32d']))
        out, _ = HW.apply(self.b, {'locations': [DEVON]})
        a, z = HW._owned(self.b)[0], HW._owned(out)[0]
        self.assertEqual((a['jason'] - z['jason'], a['lucia']), ({ARGONAUT}, z['lucia']))
        self.assertEqual(self.one(G.read(out))['watch116Basis'], 'give')          # still another way, picked on its own


if __name__ == '__main__':
    unittest.main()

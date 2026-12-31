"""1.70.0: Custom hash knows the game's own garments that have no name (ED014EA6, a zip hoodie of Jason's, asked for on
Discord): whose body they are for, and that they go in like a known piece, without "Write it anyway"."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'engine'))
import charlooks as L            # noqa: E402
import charlookshash as AH       # noqa: E402
import featurelib as fl          # noqa: E402
import kitbodies                 # noqa: E402

HOODIE = 'ed014ea6'
SLOT = '106d71ba'                # sweater or hoodie


class KitBodies(unittest.TestCase):
    def test_the_list(self):
        self.assertEqual(kitbodies.body(HOODIE), 'jason')
        self.assertIsNone(kitbodies.body('b6fd1d3c'))            # made up with another tool: not the game's
        for who in L.WHO:
            ks = [k for k, w in kitbodies._B.items() if w == who]
            self.assertGreater(len(ks), 7000)
            self.assertTrue(all(k in L.CUSTOM_CACHE for k in ks))

    def test_his_hoodie_is_a_known_piece(self):
        r = AH.check('jason', 'piece', 'ED014EA6', SLOT)
        self.assertEqual((r['verdict'], r['madeFor'], r['cache'], r['where']['slot']), ('ok', 'jason', True, SLOT))
        self.assertEqual(len(r['states']), 7)
        e = AH.entries('jason', [{'part': 'piece', 'hash': HOODIE, 'slot': SLOT}])
        self.assertEqual((e[0]['known'], e[0]['anyway']), (True, False))
        AH.entries('jason', [{'part': 'piece', 'hash': HOODIE, 'slot': SLOT, 'anyway': True}])   # a pick kept from before

    def test_the_other_body_and_another_part_still_ask(self):
        r = AH.check('lucia', 'piece', HOODIE, SLOT)
        self.assertEqual((r['verdict'], r['madeFor']), ('unknown', 'jason'))
        self.assertEqual(AH.check('jason', 'head', HOODIE)['verdict'], 'unknown')
        with self.assertRaises(fl.FeatureError):
            AH.entries('lucia', [{'part': 'piece', 'hash': HOODIE, 'slot': SLOT}])
        self.assertTrue(AH.entries('lucia', [{'part': 'piece', 'hash': HOODIE, 'slot': SLOT, 'anyway': True}])[0]['anyway'])

    def test_a_hash_nobody_knows_has_no_body(self):
        self.assertNotIn('madeFor', AH.check('jason', 'piece', '12345678'))


if __name__ == '__main__':
    unittest.main()

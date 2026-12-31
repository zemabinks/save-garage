"""1.70.0: the hairstyles and beards the game's own characters wear (0x213E5121, long wavy pigtails, from Discord) are
known by their code: named, taken without "Write it anyway" on the body they are made for, and counted as hair, so one
takes the place of the hairstyle worn instead of going in beside it."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'engine'))
import barber                    # noqa: E402
import charlooks as L            # noqa: E402
import charlookshash as AH       # noqa: E402
import featurelib as fl          # noqa: E402
import hairdata                  # noqa: E402
import hairkits as K             # noqa: E402

PIGTAILS = '213e5121'                                   # (since the tattoo artists' hairstyles one of a look too)
OTHER = '09a1cce0'                                      # Pigtails, braided (chin length), style 1 (NPC)


class HairKits(unittest.TestCase):
    def test_the_list(self):
        self.assertGreater(len(K.STYLES), 900)
        self.assertGreater(len(K.BEARDS), 300)
        self.assertFalse(K.STYLES & hairdata.STYLES)
        self.assertFalse(K.STYLES & K.BEARDS)
        self.assertTrue(all(k in L.CUSTOM_CACHE for k in K._NAME))
        self.assertIsNone(K.body('12345678'))

    def test_the_pigtails(self):
        r = AH.check('lucia', 'hair', PIGTAILS)
        self.assertEqual((r['verdict'], r['name'], r['cache']), ('ok', 'Pigtails, wavy (very long), style 2 (NPC)', True))
        self.assertNotIn('madeFor', r)
        self.assertTrue(AH.entries('lucia', [{'part': 'hair', 'hash': PIGTAILS}])[0]['known'])
        self.assertEqual(AH.check('lucia', 'head', PIGTAILS)['verdict'], 'wrong_part')

    def test_the_other_body_asks_and_is_not_refused(self):
        r = AH.check('jason', 'hair', OTHER)
        self.assertEqual((r['verdict'], r['madeFor']), ('unknown', 'lucia'))
        with self.assertRaises(fl.FeatureError) as e:
            AH.entries('jason', [{'part': 'hair', 'hash': OTHER}])
        self.assertEqual(e.exception.args[0], 'hash_unknown')
        self.assertTrue(AH.entries('jason', [{'part': 'hair', 'hash': OTHER, 'anyway': True}])[0]['anyway'])

    def test_they_count_as_hair_and_beards(self):
        self.assertEqual({barber._kind('lucia', h) for h in K.STYLES}, {'style'})
        self.assertEqual({barber._kind('jason', h) for h in K.BEARDS}, {'beard'})
        self.assertTrue(L.is_style_kit('lucia', PIGTAILS))


if __name__ == '__main__':
    unittest.main()

"""1.70.0: the Final Chapter's vests are named by the rank on their patch in Custom hash (texcalibur37)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'engine'))
import charlookshash as H  # noqa: E402

CODES = '42450fce 5b823180 b709688d 04c394c8 9dc146c5 accc5413 ddceb098 128b3057 51801d7c 4c172372 887a9c38 64bf54c2 b78c7a5b'


class Vests(unittest.TestCase):
    def test_every_vest_has_its_rank_and_both_versions(self):
        self.assertEqual(set(H.VESTS), set(CODES.split()))
        for k in H.VESTS:
            r = H.check('jason', 'piece', k)
            self.assertEqual((r['verdict'], r['cache'], r['states']), ('ok', True, ['44e21c90', '4733c770']), k)
            self.assertTrue(r['name'].startswith('Final Chapter vest, '), k)
        self.assertEqual(H.name_of('jason', '5b823180'), 'Final Chapter vest, Vice President')
        self.assertEqual(H.name_of('jason', 'b78c7a5b'), 'Final Chapter vest, Prospect')

    def test_a_pasted_line_keeps_its_version(self):
        r = H.check('jason', 'piece', '5b823180 / 4733c770')
        self.assertEqual((r['hash'], r['lineState']), ('5b823180', '4733c770'))

    def test_they_are_made_for_jason(self):
        for k in H.VESTS:
            self.assertNotEqual(H.check('lucia', 'piece', k)['verdict'], 'ok', k)


if __name__ == '__main__':
    unittest.main()

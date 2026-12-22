"""The inventory browser preserves weapon order and never infers a location from a weapon name."""
import copy
import unittest

import synth
import guns
import savedit
from test_guns_copy_recipes import build_inventory


class WeaponInventory(unittest.TestCase):
    def setUp(self):
        def gun(h,loc):
            return (h,guns.OWNED_SLOT,'container',loc,0,[])
        self.invs = [build_inventory('lucia',[gun(0xed6e6008,0),gun(0x1cdd313e,-1073741822)],[]),
                     build_inventory('jason',[gun(0xed6e6008,0xc0000003),gun(0x1cdd313e,0xc0000002)],[])]

    def rows(self):
        text = synth.code_section(guns.SEC, {guns.K_INVS:self.invs})
        return savedit.weapons(text)

    def test_signed_unsigned_unknown_and_storage(self):
        before = copy.deepcopy(self.invs)
        rows = self.rows()
        self.assertEqual([(r['inv'],r['location']) for r in rows],
                         [(0,'stored'),(0,'carried'),(1,'carried'),(1,'unknown')])
        self.assertEqual(self.invs, before)

    def test_duplicate_or_damaged_rows_fail_closed(self):
        w = self.invs[0][guns.K_WEAPONS]
        w[guns.I]['$data'][1] = w[guns.I]['$data'][0]
        self.assertEqual(self.rows()[0]['location'],'unknown')
        self.invs[1][guns.K_WEAPONS][guns.LOCATIONS]['$data'].pop()
        self.assertEqual([r['location'] for r in self.rows() if r['inv']==1],['unknown','unknown'])

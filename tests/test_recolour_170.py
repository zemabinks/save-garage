# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""recolour-170 (Discord, lutiboss: an outfit whose Chrome Hearts jeans hold the materials of a plum pair "reverts back to the
standard blue ones" once the outfit is edited in Save Garage). The save's own entry for such a garment stays, unless the edit
picks this very garment by its hash."""
import pathlib
import sys
import unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import synth  # noqa: F401  (puts engine on sys.path)
import charlooks as L
import featurelib as fl
import outfitdrawing as D
import savedit
import test_mandysave_157 as MS
from test_outfitdrawing_170 import edit, fam, slots, state

JEANS = 'c3eec7e4'                                             # the Chrome Hearts jeans, Jason's


def looks(**k):
    return {'charLooks': {'experimental': True, 'jason': k}}


def custom(*kits):
    return looks(custom=[{'part': 'piece', 'hash': k} for k in kits])


def entries(b):
    return [e for e in state(b, 'jason')['cache'][1] if L._kitid(e) == JEANS]


class Recolour(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plain = savedit.apply(MS.save(), custom(JEANS))[0]
        ours = L.CUSTOM_CACHE[JEANS]
        other = next(k for k in fam('jason', 'bottoms', 60) if L._kitid(L.CUSTOM_CACHE[k]) == k and D.model(k) != D.model(JEANS))
        cls.top = fam('jason', 'tops', 1)[0]
        cls.plum = L.CUSTOM_CACHE[other].replace(other.encode(), JEANS.encode())
        assert L._kitid(cls.plum) == JEANS and cls.plum != ours
        s = fl.Save(cls.plain)
        t = bytes(s.text(L.LOOKS))
        assert entries(cls.plain) == [ours]
        s.set_text(L.LOOKS, t.replace(ours, cls.plum))
        cls.b = s.build()

    def check(self, b, e):
        out = savedit.apply(b, e)[0]
        self.assertTrue(entries(out))
        self.assertTrue(all(x == self.plum for x in entries(out)))
        self.assertTrue(self.plum in state(out, 'jason')['cache'][1][:L.CACHE_N])               # where the game keeps it
        self.assertEqual(savedit.apply(out, e)[0], out)                                          # twice is once
        return out

    def test_another_piece_by_its_hash(self):
        self.check(self.b, custom(self.top))

    def test_another_characters_look(self):
        self.check(self.b, looks(preset='andres_deleon'))

    def test_the_outfit_editor(self):
        at = sorted(slots(self.b, 'jason'))[0]
        out = self.check(self.b, edit({at: [JEANS, self.top]}, 'jason'))
        self.check(out, custom(self.top))

    def test_picked_again_it_is_the_standard_one(self):
        out = savedit.apply(self.b, custom(JEANS))[0]
        self.assertEqual(entries(out), [L.CUSTOM_CACHE[JEANS]])

    def test_without_another_colour_nothing_is_different(self):
        for e in (custom(self.top), looks(preset='andres_deleon')):
            out = savedit.apply(self.plain, e)[0]
            self.assertTrue(entries(out))
            self.assertTrue(all(x == L.CUSTOM_CACHE[JEANS] for x in entries(out)))


if __name__ == '__main__':
    unittest.main()

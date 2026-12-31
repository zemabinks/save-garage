"""Another look's hair on a character whose look only the look records hold (1.70.0). A player on Discord: an NPC's
hairstyle on another NPC's face "removes the face model reverting back to lucia". Once the game has saved over a look,
the worn record can hold the clothes only. Synthetic save, no console data."""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import test_mandysave_157 as M
import charlooks as L
import featurelib as fl
import player as P

STAY = ('head', 'eyes', 'hands', 'feet', 'lashes')


def clothes_only(b, who='lucia'):
    """The save with the look's pieces taken out of the worn record, as the game leaves it."""
    s = fl.Save(b)
    t = s.text(P.LOOKS)
    (a, z), kits = L.worn_state(t, who)['kits']
    s.set_text(P.LOOKS, t[:a] + L._text([x for x in kits if not L.ROLES.get(x[0]) and x[0] not in L.C.OWN[who]]) + t[z:])
    return s.build()


def drawn(b, roles):
    return {k for k in M.cache_ids(b) if L.ROLES.get(k) in roles}


class HairKeepsTheFace(unittest.TestCase):
    def test_the_rest_of_the_look_stays_drawn(self):
        for look, other in (('vicki', 'monalisa'), ('mandy', 'vicki'), ('nicole', 'monalisa')):
            with self.subTest(look=look, hair=other):
                b = clothes_only(M.go(M.save(), preset=look)[0])
                before = drawn(b, STAY)
                self.assertTrue(drawn(b, ('head',)))
                self.assertEqual(L.read(b, lazy=True)['characters']['lucia']['now'], look)
                out, log = M.go(b, preset=other, parts=['hair'])
                self.assertTrue(log)
                self.assertEqual(drawn(out, STAY), before)
                # the new hair is drawn, the old one isn't
                new = {k for k, _ in L.PRESETS['lucia', other]['hair'] if L.ROLES.get(k) == 'hair'}
                self.assertEqual(drawn(out, ('hair',)), new)
                self.assertEqual(M.go(out, preset=other, parts=['hair']), (out, []))

    def test_a_new_face_takes_the_old_one_out(self):
        b = clothes_only(M.go(M.save(), preset='vicki')[0])
        out = M.go(b, preset='nicole', parts=['face'])[0]
        want = {k for k, _ in L.PRESETS['lucia', 'nicole']['face'] if L.ROLES.get(k) == 'head'}
        self.assertEqual(drawn(out, ('head',)), want)
        self.assertEqual(drawn(out, ('hands', 'feet')), drawn(b, ('hands', 'feet')))

    def test_a_whole_look_leaves_nothing_of_the_last_one(self):
        b = M.save()
        worn = clothes_only(M.go(b, preset='vicki')[0])
        out = M.go(worn, preset='nicole')[0]
        self.assertEqual(drawn(out, ('head', 'eyes', 'hair')),
                         drawn(M.go(b, preset='nicole')[0], ('head', 'eyes', 'hair')))


if __name__ == '__main__':
    unittest.main()

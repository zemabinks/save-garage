"""An outfit of NPC clothes made in several steps (1.70.0). The game keeps the drawing data of about 23 pieces when it
saves and builds none for clothes only NPCs wear. Since 1.69.0 a custom hash gave drawing data to that write's own hashes
only, so the clothes put on in an earlier step stayed on without showing. They get theirs back now; the wardrobe's own
clothes stay the game's."""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import synth  # noqa: F401  (puts engine/ on the path)
import charlooks as L
import featurelib as fl

SAVE = pathlib.Path('/home/helm/projects/gta-6-save/saves/SARC0000 (3)')
TOP, PANTS = '024125e2', '021504f5'                       # a shirt and jeans only NPCs wear


def put(b, *kits):
    return L.apply(b, {'experimental': True, 'lucia': {'custom': [{'part': 'piece', 'hash': k} for k in kits]}})[0]


def state(b):
    st = L.worn_state(fl.Save(b).text(L.LOOKS), 'lucia')
    return [k for k, _ in st['kits'][1]], [L._kitid(e) for e in st['cache'][1]]


def forget(b, kit):
    """The save as the game writes it when the entry of a piece had no room: the piece worn, its drawing data gone."""
    s = fl.Save(b)
    t = bytes(s.text(L.LOOKS))
    assert t.count(L.CUSTOM_CACHE[kit]) == 1
    s.set_text(L.LOOKS, t.replace(L.CUSTOM_CACHE[kit], L.EMPTY_ENTRY))
    return s.build()


@unittest.skipUnless(SAVE.exists(), 'needs a save')
class Steps(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = SAVE.read_bytes()

    def test_the_clothes_of_the_step_before_show_again(self):
        self.assertNotIn(TOP, L.ALL_CACHE)                                     # no look's piece: those always got theirs
        b = forget(put(self.b, TOP), TOP)
        worn, cache = state(b)
        self.assertIn(TOP, worn)
        self.assertNotIn(TOP, cache)
        out = put(b, PANTS)
        worn, cache = state(out)
        for k in (TOP, PANTS):
            self.assertIn(k, worn)
            self.assertLess(cache.index(k), 23)                                # where the game keeps it
        self.assertEqual(put(out, PANTS), out)                                 # the same edit again changes nothing

    def test_the_wardrobes_own_clothes_stay_the_games(self):
        before = state(self.b)
        after = state(put(self.b, PANTS))
        own = [k for k in after[0] if k in before[0] and k not in before[1]]
        self.assertTrue(own)
        self.assertFalse([k for k in own if k in after[1]])


if __name__ == '__main__':
    unittest.main()

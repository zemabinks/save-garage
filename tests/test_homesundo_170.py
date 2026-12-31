# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Taking the restored story homes out again (safehouse.py 'undo'; dundu98 and twingo____ on Discord, GitHub #624): a finished
save with Jason's house and the other homes back goes to what the game itself holds after the story."""
import pathlib
import sys
import unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import synth
import featurelib as fl
import safehouse
import test_safehouse_166 as T

sp = safehouse.sp
OTHER = (0x292a4d8a, 0x009dfbed)                       # tags this module never touches
PLACES = [p for _x, p in safehouse.ALL_HOMES]


def finished(estates=0, tags=OTHER + safehouse.STORY_LEAVES, places=(0x11111111,), records=T.END,
             active=(T.STEP - 5, T.STEP, 7), done=(-9, 12), blocked=(0xc30a2610, 0x56c6f22d, 0x071e37d1)):
    world = fl.Save(T.world_save(tags=tags, records=records, active=active, finished=done, blocked=blocked))
    return synth.container([(sec, world.text(sec)) for sec in (sp.SEC_TAGS, sp.SEC_COMPLETION, sp.SEC_FLOW, safehouse.SEC_BLOCK)] + [
        (safehouse.SEC_DISC, synth.code_section(safehouse.SEC_DISC, {
            safehouse.K_DISCOVERED: [{'$data': '0x%08x' % h} for h in places], '$0x713b0597': []})),
        (safehouse.SEC_ESTATE, T.estate_section([(0x22222222, 1, 2)] + [(p, estates, 1) for p in PLACES]))])


def restored(b):
    """What apply() writes besides the properties (a synthetic save has no inventory)."""
    b = safehouse._switch_estate_on(b)[0]
    b = safehouse._rebuild(b)[0]
    for home, h in safehouse.HOMES.items():
        b = safehouse._open_home(safehouse._switch_estate_on(b, h['place'])[0], home)[0]
    return b


def held(b):
    """Every section as text, the two lists the game keeps in no fixed order sorted."""
    s = fl.Save(b)
    out = {e[0]: s.text(e[0]) for e in s.ents}
    t = out[sp.SEC_TAGS]
    out[sp.SEC_TAGS] = sorted(t[x:y] for x, y in safehouse._tag_list(t)[1])
    t = out[safehouse.SEC_BLOCK]
    out[safehouse.SEC_BLOCK] = sorted(t[x:y] for x, y in safehouse._blocked_list(t)[1])
    return out


class Undo(unittest.TestCase):
    def test_the_save_is_as_the_game_wrote_it_again(self):
        b = finished()
        r = restored(b)
        self.assertNotEqual(held(r), held(b))
        out, log = safehouse.apply(r, {'experimental': True, 'undo': True})
        self.assertEqual(held(out), held(b))
        self.assertEqual(safehouse.house_state(out), 'burnt')
        self.assertEqual([x['step'] for x in log], ['undo'])
        again, log = safehouse.apply(out, {'experimental': True, 'undo': True})      # the same edit twice does nothing
        self.assertEqual((again, log), (out, []))

    def test_the_house_alone(self):
        b = finished()
        r = safehouse._rebuild(safehouse._switch_estate_on(b)[0])[0]
        self.assertEqual(held(safehouse.apply(r, {'experimental': True, 'undo': True})[0]), held(b))

    def test_offered_only_for_a_restored_home(self):
        b = finished()
        self.assertEqual(safehouse.undoable(b), {'offer': False, 'why': None, 'detail': None})
        self.assertEqual(safehouse.undoable(restored(b)), {'offer': True, 'why': None, 'detail': None})
        self.assertFalse(safehouse.undoable(finished(records=T.END[:2], estates=1))['offer'])     # the story under way owns its home
        self.assertFalse(safehouse.undoable(b'not a save')['offer'])
        self.assertTrue(safehouse.read(restored(b))['undo']['offer'])

    def test_refused(self):
        r = restored(finished())
        for bad, code in (({'undo': True}, 'experimental_only'), ({'experimental': True, 'undo': 1}, 'bad_request'),
                          ({'experimental': True, 'undo': True, 'homes': ['motel']}, 'bad_request')):
            with self.assertRaises(fl.FeatureError) as e:
                safehouse.apply(r, bad)
            self.assertEqual(str(e.exception), code)

    def test_a_car_in_a_home_stops_it_and_the_page_is_told(self):
        import garage
        r = restored(finished())
        err = fl.FeatureError('garage_has_cars', 'Y Hotel: a car')
        with mock.patch.object(safehouse, '_owns_property', lambda b, p=safehouse.PROPERTY: True), \
                mock.patch.object(garage, '_apply_unown', side_effect=err) as un:
            self.assertEqual(safehouse.undoable(r), {'offer': True, 'why': 'garage_has_cars', 'detail': 'Y Hotel: a car'})
            self.assertEqual(un.call_args[0][1]['recover'], [p for p, _e in safehouse.ALL_HOMES])     # the Y Hotel as well
            self.assertTrue(un.call_args[1]['recover'])                      # the count and the bank history aren't touched


class Page(unittest.TestCase):
    APP = (pathlib.Path(__file__).resolve().parents[1] / 'ui' / 'app.js').read_text(encoding='utf-8')

    def test_the_button(self):
        i = self.APP.index('  function gaUndoHTML(s) {')
        fn = self.APP[i:self.APP.index('\n  }\n', i)]
        self.assertIn("${exp && !u.why ? '' : 'disabled'}", fn)
        i = self.APP.index("if (a === 'ga-house-undo') {")
        self.assertIn('gaExpOn(S.slot) && gaUndoOffer(S.slot)', self.APP[i:i + 400])
        self.assertIn('r.undo ? {experimental: true, undo: true}', self.APP)


@unittest.skipUnless(pathlib.Path(T.POST).is_file(), 'no reference save on this machine')
class ReferenceSave(unittest.TestCase):
    def test_restore_and_undo_give_the_save_back(self):
        b = pathlib.Path(T.POST).read_bytes()
        if safehouse.house_state(b) != 'burnt':
            self.skipTest('the story is not finished in it')
        r, _ = safehouse.apply(b, {'experimental': True, 'homes': list(safehouse.HOMES)})
        out, _ = safehouse.apply(r, {'experimental': True, 'undo': True})
        self.assertEqual(held(out), held(b))


if __name__ == '__main__':
    unittest.main()

"""Stronger vest (player.py 'strongVest', 1.70.0, GitHub #818): the armour kept for a vest above the game's 150, and back.
On small synthetic saves shaped as the game writes them (test_vest_state's)."""
import pathlib
import sys
import unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import synth
import featurelib as fl
import player as P
import savebrowse
from test_vest_state import WORN, character, save, states, vest_row

APP = (pathlib.Path(__file__).resolve().parents[1] / 'ui/app.js').read_text(encoding='utf8')


def two(**jason):
    """Lucia wears a full vest; Jason's is as given (bare by default)."""
    return save(character('lucia', outfit=[P.VEST['lucia']], **WORN), character('jason', **jason),
                [vest_row('lucia', True)], [vest_row('jason')])


class StrongVest(unittest.TestCase):
    def test_a_worn_and_a_stored_vest(self):
        b = two(armour=60.0, top=150.0, cached=True)
        out, log = P.apply(b, {'lucia': {'strongVest': 10000}, 'jason': {'strongVest': 10000000}})
        self.assertEqual(log, [{'what': 'world', 'label': 'Stronger vest (Lucia)', 'from': 150.0, 'to': 10000.0},
                               {'what': 'world', 'label': 'Stronger vest (Jason)', 'from': 60.0, 'to': 10000000.0}])
        self.assertEqual(states(out), {'lucia': {'state': 'worn', 'armour': 10000.0, 'max': 10000.0, 'owned': True},
                                       'jason': {'state': 'stored', 'armour': 1e7, 'max': 1e7, 'owned': True}})
        before, after = synth.sections(b), synth.sections(out)
        self.assertEqual({k for k in before if before[k] != after[k]}, {P.LOOKS})
        self.assertIn(b'"$0x45b925e3":10000000.000000,"$0x9f8e2fa0":10000000.000000', after[P.LOOKS])
        old, new = (fl.payload(x[P.LOOKS], P.LOOKS)[P.K_OUTFITS] for x in (before, after))
        for i, v in enumerate((1e7, 10000.0)):                    # Jason's entry comes first
            old[i][P.K_PARTS][P.VEST_PART][P.K_ARMOUR] = old[i][P.K_PARTS][P.VEST_PART][P.K_MAX] = v
        self.assertEqual(new, old)                               # part 1 of each and nothing else
        self.assertEqual(P.apply(out, {'lucia': {'strongVest': 10000}, 'jason': {'strongVest': 10000000}}), (out, []))

    def test_a_bare_vest_gets_it_at_once_and_can_be_put_on(self):
        out, log = P.apply(two(), {'jason': {'strongVest': 10000}})
        self.assertEqual((states(out)['jason']['state'], states(out)['jason']['max'], log[0]['to']), ('stored', 10000.0, 10000.0))
        out, _ = P.apply(two(), {'jason': {'strongVest': 10000, 'wearVest': True}})
        self.assertEqual((states(out)['jason']['state'], states(out)['jason']['armour']), ('worn', 10000.0))

    def test_back_to_normal(self):
        b = two()
        strong, _ = P.apply(b, {'lucia': {'strongVest': 10000}})
        self.assertEqual(synth.sections(P.apply(strong, {'lucia': {'strongVest': 150}})[0]), synth.sections(b))

    def test_refusals(self):
        for v in (151, 0, -1, 1e9, True, '10000', float('nan')):
            with self.assertRaises(fl.FeatureError):
                P.apply(two(), {'lucia': {'strongVest': v}})
        with self.assertRaises(fl.FeatureError):
            P.apply(two(), {'lucia': {'strongVest': 10000, 'removeVest': True}})
        b = save(character('lucia'), character('jason'), [], [])
        with self.assertRaises(fl.FeatureError) as e:
            P.apply(b, {'lucia': {'strongVest': 10000}})
        self.assertEqual(str(e.exception), 'no_vest')

    def test_values_a_float32_holds_exactly(self):
        for v in P.STRONG_VESTS:
            self.assertEqual(fl.f32(float(v)), v)
        top = float(P.STRONG_VESTS[-1])
        self.assertEqual(top, 2 ** 40)
        self.assertEqual(fl.f32(top - 32767), top)               # a hit this small takes nothing off (GitHub #818)
        out, _ = P.apply(two(), {'lucia': {'strongVest': 2 ** 40}})
        self.assertIn(b'"$0x45b925e3":1099511627776.000000,"$0x9f8e2fa0":1099511627776.000000', synth.sections(out)[P.LOOKS])
        self.assertEqual(P.apply(out, {'lucia': {'strongVest': 2 ** 40}}), (out, []))


class SaveData(unittest.TestCase):
    """goofy-somebody (GitHub #818): fMaxArmour went above 150 in the Save data tab, fArmour beside it didn't."""
    def setUp(self):
        self.b = two(armour=60.0, top=150.0, cached=True)
        self.path = next(p for p in self.records([]) if self.rows(p)[P.K_ARMOUR]['raw'].startswith('60'))

    def rows(self, path):
        return {x['key']: x for x in savebrowse.node(self.b, P.LOOKS, path)['items']}

    def records(self, path):
        """The path of every armour part, as the page opens them one level at a time."""
        rows = self.rows(path)
        if P.K_ARMOUR in rows:
            yield path
        for k, x in rows.items():
            if x['kind'] in ('object', 'array'):
                yield from self.records(path + [k])

    def edit(self, *pairs):
        rows = self.rows(self.path)
        return savebrowse.apply(self.b, [{'section': '%08x' % P.LOOKS, 'path': self.path + [k], 'value': rows[k]['raw'],
                                          'newValue': v} for k, v in pairs])

    def test_the_armour_follows_the_maximum_of_the_same_edit(self):
        want = states(self.edit((P.K_MAX, 10000), (P.K_ARMOUR, 10000))[0])['jason']
        self.assertEqual((want['armour'], want['max']), (10000.0, 10000.0))
        out, log = self.edit((P.K_ARMOUR, 10000), (P.K_MAX, 10000))       # typed the other way round
        self.assertEqual((states(out)['jason'], len(log)), (want, 2))

    def test_the_armour_alone_keeps_to_the_maximum_in_the_save(self):
        for pairs in ([(P.K_ARMOUR, 151)], [(P.K_MAX, 100), (P.K_ARMOUR, 120)]):
            with self.assertRaises(savebrowse.BrowseError) as e:
                self.edit(*pairs)
            self.assertEqual(str(e.exception), 'out_of_range')

    def test_the_page_is_told_which_field_sets_it(self):
        rows = self.rows(self.path)
        self.assertEqual((rows[P.K_ARMOUR]['max'], rows[P.K_ARMOUR]['maxFrom']), (150.0, P.K_MAX))
        self.assertNotIn('maxFrom', rows[P.K_MAX])
        self.assertIn('rawLimits(path, d, k);', APP)


class Page(unittest.TestCase):
    def test_the_choice(self):
        self.assertIn('data-what="strongVest"', APP)
        self.assertIn("delete ch.strongVest; }", APP)            # Remove body armour takes the pick back
        self.assertIn("{tab: 'world', find: 'Stronger vest'}", APP)


if __name__ == '__main__':
    unittest.main()

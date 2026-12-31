# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""policeparts-170 (Discord, LEO Vehicles, 25 Dec 2026, 3xdarker: "This car's record doesn't look the way Save Garage
expects, so its mods are left alone" on a police Montagne, every part greyed out). A car on its police spec could have
nothing but the spec changed, so players took the spec off, sent the save, changed the parts and put it back on. Every edit
of a parked car takes it on its police spec now, and writes the same bytes as that way round."""
import pathlib
import sys
import unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import synth  # noqa: F401  (adds engine/ to sys.path)
import featurelib as fl
import garage as g
from money import joaat as J
from test_garage_policespec_157 import base_save

MODELS = sorted((m['name'], h) for h, m in g.MODELS.items() if h in g.POLICE_SPEC and h not in g.HELD_BACK)

FULL = ('bison1800', 'montagne', 'riot')            # every slot of these; all 24 were run once (25 Dec 2026, 7 minutes)


def file(b):
    """The save less the padding at its end, whose length depends on how often the file was written."""
    return b.rstrip(b'\x00')


def first_edits(car):
    """One edit of every kind this car offers."""
    k = car['key']
    out = {'plate': {'plates': [{'key': k, 'from': car['plate'], 'to': 'ABC123'}]}}
    for u in (car['upgrades'] or {}).get('canAdd', ()):
        out['upgrade ' + u] = {'upgrades': [{'key': k, 'add': [u]}]}
    return out


class PartsOfAPoliceCar(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = base_save()
        r = g.read(cls.base)
        kinds = {p['id']: p['kind'] for p in r['properties']}
        cls.spot = next(o['id'] for o in r['spots'] if o['free'] and not o['experimental'] and kinds[o['property']] == 'garage')

    def car(self, b):
        return next(v for v in g.read(b)['vehicles'] if v.get('spotId') == self.spot)

    def pair(self, h):
        """The save with this model parked, on its base spec and on its police spec."""
        plain = g.apply(self.base, {'experimental': True, 'add': [{'model': fl.hexid(h), 'spot': self.spot, 'record': 'donor'}]})[0]
        return plain, self.spec(plain, True)

    def spec(self, b, on):
        return g.apply(b, {'experimental': True, 'specs': [{'key': self.car(b)['key'], 'police': on}]})[0]

    def slots(self, h, car):
        """{slot: a part the car doesn't have there}, one of each slot the model has."""
        have, out = set(car['mods']['words']), {}
        for slot, d in g.gmods.slots(h).items():
            w = next((w for w in d['options'] if fl.hexid(w) not in have), None)
            if w is not None:
                out[slot] = fl.hexid(w)
        return out

    def test_shop_livery_replaces_the_fitted_pattern_on_police_spec(self):
        for name, old in (('bison1800', '32703d1c'), ('granger', 'c2eb1a2b'), ('sovereign107', '7fa17810')):
            with self.subTest(model=name):
                h = J(name)
                plain, police = self.pair(h)
                car = self.car(plain)
                chosen = self.slots(h, car)['livery']
                edit = {'experimental': True, 'mods': [{'key': car['key'], 'set': {'livery': chosen}}]}
                self.assertIn(old, self.car(police)['mods']['words'])
                expected = self.spec(g.apply(plain, edit)[0], True)
                out = g.apply(police, edit)[0]
                after = self.car(out)
                self.assertTrue(after['policeSpec'])
                self.assertNotIn(old, after['mods']['words'])
                self.assertEqual(after['mods']['words'].count(chosen), 1)
                self.assertEqual(after['mods']['slots']['livery']['part'], chosen)
                self.assertEqual(file(out), file(expected))
                self.assertEqual(file(g.apply(out, edit)[0]), file(out))

    def test_every_edit_is_the_same_as_the_long_way_round(self):
        n = parts = 0
        for name, h in MODELS:
            try:
                plain, police = self.pair(h)
            except fl.FeatureError as e:
                self.assertIn(str(e), ('no_donor', 'experimental_only', 'model_not_garageable'), name)
                continue
            car, on = self.car(plain), self.car(police)
            self.assertTrue(on['policeSpec'], name)
            # The fork adds empty base-only lens and purchase lists on four models.
            # No extra list can authorize police-spec writes. Compare every native
            # slot and every installed part, and check these exact additions separately.
            lenses = ('indicator_tint_front', 'indicator_tint_rear', 'light_tint_rear')
            extra = {'ambulance2': lenses + ('light_tint_front', 'respray_int_stitching'),
                     'patriot3': lenses, 'riot': lenses + ('light_tint_front',),
                     'stockade': lenses + ('light_tint_front',)}.get(name, ())
            if extra:
                self.assertFalse(on.get('lampLists'))
                self.assertFalse(on.get('extraShop'))
                self.assertTrue(set(extra).isdisjoint(on['mods']['slots']))
                self.assertTrue(set(extra).isdisjoint(g.gmods.slots(h)))
                expected = {**on['mods']['slots'],
                            **{slot: {'part': None, 'item': None, 'locked': False} for slot in extra}}
                self.assertEqual(car['mods'], {**on['mods'], 'slots': expected}, name)
            else:
                self.assertEqual(on['mods'], car['mods'], name)
            for k in ('plateEdit', 'plateWhy', 'upgradeEdit', 'upgradeWhy', 'upgrades', 'modEdit', 'modWhy', 'specEdit'):
                self.assertEqual(on[k], car[k], (name, k))
            n += 1
            if name not in FULL:
                continue
            edits = first_edits(car)
            for slot, w in self.slots(h, car).items() if car['modEdit'] else ():
                edits['mod ' + slot] = {'mods': [{'key': car['key'], 'set': {slot: w}}]}
            for what, e in edits.items():
                with self.subTest(car=name, edit=what):
                    e = dict(e, experimental=True)
                    try:
                        long_way = self.spec(g.apply(plain, e)[0], True)
                    except fl.FeatureError as x:
                        with self.assertRaises(fl.FeatureError) as y:
                            g.apply(police, e)
                        self.assertEqual(str(y.exception), str(x))
                        continue
                    out, log = g.apply(police, e)
                    self.assertTrue(log)
                    self.assertEqual(file(out), file(long_way))
                    self.assertTrue(self.car(out)['policeSpec'])
                    parts += what.startswith('mod ')
        self.assertGreater(n, 8)
        self.assertGreater(parts, 30)

    def test_the_siren_kit_of_a_police_look(self):
        out = g.apply(self.base, {'experimental': True, 'add': [{'model': fl.hexid(J('buffalo6')), 'spot': self.spot,
                                                                 'police': True}]})[0]
        police, car = self.spec(out, True), self.car(out)
        self.assertEqual({k: self.car(police)[k] for k in ('sirenEdit', 'sirenWhy', 'siren')},
                         {k: car[k] for k in ('sirenEdit', 'sirenWhy', 'siren')})
        self.assertTrue(car['sirenEdit'])
        k = car['key']
        n = 0
        for bar in g.gp.ROOF_BARS:
            e = {'experimental': True, 'sirens': [{'key': k, 'bar': fl.hexid(J(bar)) if isinstance(bar, str) else fl.hexid(bar[0])}]}
            try:
                want = self.spec(g.apply(out, e)[0], True)
            except fl.FeatureError:
                continue
            self.assertEqual(file(g.apply(police, e)[0]), file(want), bar)
            n += 1
        self.assertGreater(n, 1)

    def test_the_drive_still_needs_the_base_spec(self):
        car = self.car(self.pair(J('bison1800'))[1])
        self.assertEqual((car['driveEdit'], car['driveWhy']), (False, 'police_spec'))

    def test_another_spec_is_still_left_alone(self):
        """A record naming a spec that is neither of the model's two keeps its parts as they are."""
        _, police = self.pair(J('bison1800'))
        was = g.POLICE_SPEC[J('bison1800')]
        g.POLICE_SPEC[J('bison1800')] = J('another_spec')
        try:
            car = self.car(police)
        finally:
            g.POLICE_SPEC[J('bison1800')] = was
        self.assertEqual((car['modEdit'], car['modWhy'], car['plateWhy']), (False, 'layout', 'layout'))


if __name__ == '__main__':
    unittest.main()

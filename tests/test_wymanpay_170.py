# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""wymanPay (Story fixes, Experimental, GitHub #889, Lx152-G4): Wyman asked for his $1,500 and BuckMe won't take it. Only the
'paid' unlock of the cars he asked for changes, from 0 to 2."""
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'engine'), str(ROOT / 'tests')]

import featurelib as fl  # noqa: E402
import savedit  # noqa: E402
import storyfixes as F  # noqa: E402
import weaponunlocks as W  # noqa: E402
import wymanpay as K  # noqa: E402

SAVE = Path('/home/helm/projects/gta-6-save/saves/SARC0005')   # a game-written save


def put(b, states):
    """b with these unlock states ({id: state})."""
    s = fl.Save(b)
    found, lists = W._lists(s)
    for n in {found[u][0] for u in states}:
        span, toks = lists[n]
        toks = list(toks)
        for u, v in states.items():
            if found[u][0] == n:
                toks[found[u][1]] = b'%d' % v
        s.secs[n] = s.secs[n][:span[0]] + b','.join(toks) + s.secs[n][span[1]:]
    return s.build()


def fix(b):
    return next(x for x in F.read(b)['fixes'] if x['key'] == K.KEY)


class Ids(unittest.TestCase):
    def test_the_ids_from_the_report(self):
        self.assertEqual(len({*K.ASKED.values(), *K.PAID.values()}), 10)
        self.assertEqual((K.ASKED['transgressor'], K.PAID['transgressor'], K.PAID['kit_car']), (0x7e625942, 0x7317c23a, 0x40ef6512))


@unittest.skipUnless(SAVE.exists(), 'the game-written save is not on this machine')
class RealSave(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        none = {u: 0 for u in (*K.ASKED.values(), *K.PAID.values())}
        cls.none = put(SAVE.read_bytes(), none)
        cls.paid = put(cls.none, {K.ASKED['riata_classic']: 2, K.PAID['riata_classic']: 2})
        cls.stuck = put(cls.paid, {K.ASKED['transgressor']: 2, K.ASKED['kit_car']: 2})

    def test_states(self):
        for b, state, owed in ((self.none, 'not_reached', []), (self.paid, 'clear', []), (self.stuck, 'stuck', ['Transgressor', 'Kit Car'])):
            f = fix(b)
            with self.subTest(state=state):
                self.assertEqual((f['state'], f['canFix'], f['missing'], f['status']), (state, state == 'stuck', owed, 'reported'))

    def test_only_the_payments_change(self):
        new, log = F.apply(self.stuck, {K.KEY: True})
        self.assertEqual(new, put(self.stuck, {K.PAID['transgressor']: 2, K.PAID['kit_car']: 2}))    # byte for byte
        self.assertEqual((log[0]['fix'], log[0]['cars']), (K.KEY, ['Transgressor', 'Kit Car']))
        self.assertEqual(fix(new)['state'], 'clear')
        self.assertEqual(F.apply(new, {K.KEY: True}), (new, []))

    def test_refused(self):
        with self.assertRaises(fl.FeatureError) as e:
            F.apply(self.none, {K.KEY: True})
        self.assertEqual((str(e.exception), e.exception.detail), ('fix_not_applicable', 'not_reached'))

    def test_through_the_editor(self):
        out = savedit.apply(self.stuck, {'completion': {'storyFixes': {K.KEY: True}, 'experimental': True}})
        self.assertEqual(fix(out[0])['state'], 'clear')


class Page(unittest.TestCase):
    def test_experimental_and_in_every_language(self):
        ui = ROOT / 'ui'
        js = (ui / 'app.js').read_text(encoding='utf-8')
        self.assertIn('wymanPay: SF_WYMAN_PAY', js)
        a = js.index('const SF_WYMAN_PAY = ')
        texts = [K.NAME, 'Not paid:'] + re.findall(r"'([^']{30,})'", js[a:js.index("SF_EXP.push('wymanPay')")])
        self.assertEqual(len(texts), 9)
        for f in sorted((ui / 'i18n').glob('*.json')):
            d = json.loads(f.read_text(encoding='utf-8'))
            for t in texts:
                self.assertTrue(t in d, (f.name, t))


if __name__ == '__main__':
    unittest.main()

# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Two outfits trade places in the Outfit editor, 1.70.0 (Discord, smicko_, 26 December 2026: "swap outfit 1 with outfit 2
to change the order"): each record whole, one Undo for both, never the worn slot, an unknown one or one Saved outfits
changes. The engine takes such a pair as it is (outfiteditor.check: the save's own whole records)."""
import json
import pathlib
import shutil
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'engine'), str(ROOT / 'tests')]
import test_outfitflag_169 as F                                       # noqa: E402

APP = F.APP
A, B, C, D, E = '11111111', '22222222', '33333333', '44444444', '55555555'
FNS = F.FNS + [F.cut('  const oeSwapSlots = (file, who, c, sel) =>', ';\n'), F.cut('  function oeSwap(file, who, c, a, z) {'),
               F.cut('  function oeUndoStep(file) {')]


@unittest.skipUnless(shutil.which('node'), 'node is not on this computer')
class Swap(unittest.TestCase):
    def js(self, body):
        slots = [{'slot': A, 'label': 'aaaa0001', 'flag': 2, 'kits': [{'id': 'aa', 'state': 's'}, {'id': 'bb', 'state': 's'}]},
                 {'slot': B, 'label': 'bbbb0002', 'flag': 0, 'kits': [{'id': 'cc', 'state': 'q'}]},
                 {'slot': C, 'label': '00000000', 'flag': 0, 'kits': [], 'empty': True},
                 {'slot': D, 'label': 'dddd0004', 'flag': 0, 'kits': [{'id': 'dd', 'state': 's'}]},
                 {'slot': E, 'label': '00000000', 'flag': 0, 'kits': [{'id': 'ee', 'state': 's'}], 'unknown': True}]
        src = F.STUB + ''.join(FNS) + "OE.data.f = {characters: [{key: 'jason', current: {slot: '%s'}, slots: %s}]};\nconst c = oeChar('f', 'jason');\n" % (D, json.dumps(slots)) + \
            "const now = z => oeNow('f', 'jason', c, z), swap = (a, z) => oeSwap('f', 'jason', c, a, z);\n" + \
            'const out = (() => {%s})(); console.log(JSON.stringify(out ?? null));' % body
        r = subprocess.run(['node', '-e', src], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def test_two_outfits_trade_places_whole(self):
        ok, a, b = self.js("return [swap('%s', '%s'), now('%s'), now('%s')];" % (A, B, A, B))
        self.assertTrue(ok)
        self.assertEqual(a, {'kits': [['cc', 'q']], 'label': 'bbbb0002', 'flag': 0})
        self.assertEqual(b, {'kits': [['aa', 's'], ['bb', 's']], 'label': 'aaaa0001', 'flag': 2})

    def test_one_undo_and_a_second_swap_leaves_nothing_to_save(self):
        self.assertEqual(self.js("swap('%s', '%s'); const n = OE.hist.f.length; oeUndoStep('f'); return [n, OE.hist.f.length, now('%s').label];" % (A, B, A)),
                         [1, 0, 'aaaa0001'])
        self.assertEqual(self.js("swap('%s', '%s'); swap('%s', '%s'); return Object.keys(DRAFT.f.outfitEditor.jason.slots);" % (A, B, B, A)), [])

    def test_into_an_empty_slot(self):
        self.assertEqual(self.js("return [swap('%s', '%s'), now('%s'), now('%s').label];" % (B, C, B, C)), [True, None, 'bbbb0002'])

    def test_never_the_worn_or_an_unknown_slot(self):
        self.assertEqual(self.js("return [swap('%s', '%s'), swap('%s', '%s'), swap('%s', '%s'), DRAFT.f?.outfitEditor || null];" % (A, D, D, A, A, E)),
                         [False, False, False, None])
        self.assertEqual(self.js("return oeSwapSlots('f', 'jason', c, '%s').map(x => x.slot);" % A), [B, C])

    def test_the_page_offers_it(self):
        self.assertIn('<span>Swap places with</span><select data-oe="swap">', APP)
        self.assertIn("else if (k === 'swap' && el.value) { if (oeSwap(", APP)


class Engine(unittest.TestCase):
    def test_the_engine_writes_a_swap(self):
        import test_outfit_editor as X
        b = X.T.save(lucia=X.T.own_outfit(), lucia_owned=X.T.OWN, app=None)
        slots = X.chars(b)['lucia']['slots']
        x = next(z for z in slots if z['kits'])
        y = next(z for z in slots if z['empty'])
        two = {'kits': [[k['id'], k['state']] for k in x['kits'][:1]], 'label': x['label'], 'flag': 0}
        b, _ = X.X.apply(b, {'lucia': {'slots': {y['slot']: two}}})
        rec = lambda s, b: (lambda z: {'kits': [[k['id'], k['state']] for k in z['kits']], 'label': z['label'], 'flag': z['flag']})(X.slot_of(b, 'lucia', int(s, 16)))
        a, z = rec(x['slot'], b), rec(y['slot'], b)
        self.assertNotEqual(a, z)
        swap = {'lucia': {'slots': {x['slot']: z, y['slot']: a}}}
        self.assertEqual([p for v in X.X.check(b, swap)['lucia'].values() for p in v], [])
        out, _ = X.X.apply(b, swap)
        self.assertEqual((rec(x['slot'], out), rec(y['slot'], out)), (z, a))


if __name__ == '__main__':
    unittest.main()

"""GitHub #884 (mattia39casti, 1.69.1, PS5): a car that replaces a parked one couldn't be changed until the save had been
sent back and downloaded again; "Save edits first" didn't help, since every edit starts from the save as downloaded. The
engine's replace is byte for byte the old car's removal and an add in its spot, and an added car's parts and paint can be
changed at once, so the page turns the one into the other when the player asks for it (gaReplEdit)."""
import json
import shutil
import sys
import unittest

import test_policeswap_160 as ps
from test_policeswap_160 import APP, BISON, SPOT, UI, _base, _rep

import featurelib as fl
import garage as g
import nodescript

NODE = ps.NODE.replace('console.log(JSON.stringify(out));', r"""
eval(take('  function gaReplCan(', '  // the controls of a car parked in a garage spot'));
eval(take('  const gaPut =', '  // a garage edit (saved earlier') + take('  const gaKey =', '  const gaPut ='));
var gaCarAt = (f, spot) => ({v: vehicles.find(v => v.spotId === spot), label: 'Comet S2'});
const props = new Map(); gaIndex = () => ({byId, props, standouts: new Map(), police: [], models: cat});
const step = pspec => {
  swap(bison, pspec);
  const id = gaReplEdit('f', '72254fb4:0'), d = gaDraft('f');
  return {id, left: Object.keys(d.replace), edit: gaEdit(d)};
};
out.plainEdit = step(false); out.specEdit = step(true);
swap(bison, false);
const r0 = gaDraft('f').replace['72254fb4:0'];
out.can = {plain: gaReplCan('f', r0), standout: gaReplCan('f', {...r0, standout: '01020304'}), nowhere: gaReplCan('f', {...r0, spot: 'x:9'})};
props.set('72254fb4', {kind: 'impound'}); out.can.impound = gaReplCan('f', r0);
console.log(JSON.stringify(out));""")


class TheEngine(unittest.TestCase):
    def test_a_replace_is_the_remove_and_the_add_byte_for_byte(self):
        b = _base()
        one, _ = g.apply(b, _rep(BISON))
        two, _ = g.apply(b, {'remove': ['00001001'], 'add': [{'model': fl.hexid(BISON), 'spot': SPOT, 'record': 'donor'}]})
        self.assertEqual(one, two)
        self.assertNotEqual(one, b)


@unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
class ThePage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = _base()
        r = g.read(cls.b)
        data = {'cat': r['catalogue'], 'vehicles': r['vehicles'], 'spots': r['spots'],
                'bison': fl.hexid(BISON), 'patriot': fl.hexid(ps.PATRIOT)}
        p = nodescript.run(['node', '-e', NODE, str(UI)], input=json.dumps(data), capture_output=True, text=True, timeout=60)
        if p.returncode:
            raise AssertionError(p.stderr)
        cls.out = json.loads(p.stdout)

    def test_the_new_car_becomes_one_the_studio_can_open(self):
        for k, spec in (('plainEdit', False), ('specEdit', True)):
            o = self.out[k]
            self.assertEqual((o['id'], o['left']), ('a:s:' + SPOT, []), k)
            self.assertEqual(o['edit']['remove'], ['00001001'], k)
            add, = o['edit']['add']
            self.assertEqual((add['model'], add['spot'], add['record'], add.get('policeSpec', False)), (fl.hexid(BISON), SPOT, 'donor', spec), k)

    def test_what_the_page_sends_writes_what_the_replace_wrote(self):
        for k, x in (('plainEdit', {}), ('specEdit', {'policeSpec': True, 'record': 'donor'})):
            e = self.out[k]['edit']
            got, _ = g.apply(self.b, {'remove': e['remove'], 'add': e['add']})
            self.assertEqual(got, g.apply(self.b, _rep(BISON, **x))[0], k)

    def test_only_where_the_add_is_allowed(self):
        self.assertEqual(self.out['can'], {'plain': True, 'standout': False, 'nowhere': False, 'impound': False})

    def test_the_plan_puts_it_in_the_freed_spot_and_undo_keeps_the_old_car(self):
        i = APP.index('  function gaPlan(file) {')
        self.assertIn('out = o?.car?.v && g.remove[o.id] ? o.car.v : null', APP[i:APP.index('  function gaTidy(file)', i)])
        i = APP.index("if (a === 'ga-remove') {")
        self.assertIn('delete g.remove[g.add[b.dataset.key].spot]', APP[i:i + 700])


if __name__ == '__main__':
    unittest.main()

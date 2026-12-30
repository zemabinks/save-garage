"""1.70.0: the Garage says when one character has several cars out at once (Discord: ScooterBrothers stops sending cars)."""
import json
import shutil
import unittest
from pathlib import Path

import nodescript

UI = Path(__file__).resolve().parent.parent / 'ui' / 'app.js'
CODE = r"""
const src = require('fs').readFileSync(process.argv[1], 'utf8');
const cut = (a, b) => src.slice(src.indexOf(a), src.indexOf(b, src.indexOf(a)));
const esc = String, T = s => s, nf = {format: String}, ic = () => '', whoName = w => w === 'lucia' ? 'Lucia' : 'Jason';
const gaIndex = () => ({byId: new Map([['aa', {label: 'Comet S2'}]])}), D = {remove: {}}, gaDraft = () => D;
const gaLooseId = v => v.guid ? `guid:${v.guid}` : v.key;
const S = {garage: {f: {vehicles: []}}};
eval(cut('  const GA_OUT = {', '  // RECORD NUMBERS').replace('const GA_OUT', 'var GA_OUT'));
const car = (guid, owner, storage = 'personal', x = {}) => ({guid, owner, storage, model: 'aa', plate: null, ...x}), out = {};
S.garage.f.vehicles = [car('1', 'jason'), car('2', 'lucia'), car('3', null), car('4', null), car('5', 'jason', 'pool')];
out.normal = gaCarsOut({file: 'f'});
S.garage.f.vehicles.push(car('6', 'jason', 'personal', {tracked: true, plate: 'BN8  21X'}));
out.two = gaCarsOut({file: 'f'});
D.remove['guid:6'] = {};
out.staged = gaCarsOut({file: 'f'});
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
class CarsOut(unittest.TestCase):
    def test_card(self):
        r = nodescript.run(['node', '-e', CODE, str(UI)], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr[-2000:])
        o = json.loads(r.stdout)
        self.assertEqual(o['normal'], '')                        # one each, shared cars and the phone list: as the game has it
        self.assertIn('Jason has 2 cars out in the game at once.', o['two'])
        self.assertNotIn('Lucia has', o['two'])
        self.assertEqual(o['two'].count('data-act="ga-rmloose"'), 2)
        self.assertIn('Comet S2 (BN8  21X)', o['two'])
        self.assertEqual(o['staged'].count('Will be removed'), 1)
        self.assertIn('gaCarsOut(s) + gaGarages(s, plan)', UI.read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()

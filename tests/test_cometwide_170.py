# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""1.70.0, Discord 28 Dec (kyorokii): the '88 Comet Widebody crashed the game when called while a normal '88 Comet was in
the save, and worked without it. Its card says so, only while the save has a normal one."""
import pathlib
import re
import shutil
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'engine'))
import garagelooks  # noqa: E402
import nodescript  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]
UI = ROOT / 'ui' / 'app.js'
SCRIPT = r"""
const assert = require('assert'), src = require('fs').readFileSync(process.argv[1], 'utf8');
const a = src.indexOf('  const GA_TWIN = {'), b = src.indexOf('  // one card: a standout (its photo)', a);
assert.ok(a > 0 && b > a);
const S = {slot: 'f', garage: {f: {vehicles: []}}};
const twin = eval(src.slice(a, b) + '; gaTwin'), look = {look: true, model: 'c189e231'};
const car = (model, words) => ({model, mods: words && {words}});
assert.equal(twin(look), false);
S.garage.f.vehicles = [car('462fe277', ['a2d24518']), car('c189e231', ['A2D24518', '6840FEC1'])];
assert.equal(twin(look), false);                               // another model, and the widebody itself
S.garage.f.vehicles.push(car('c189e231', ['a2d24518']));
assert.equal(twin(look), true);
assert.equal(twin({look: true, model: '462fe277'}), false); assert.equal(twin({model: 'c189e231'}), false);
S.garage.f.vehicles = [car('c189e231', null)];                 // a stored one, its parts not read
assert.equal(twin(look), true);
S.garage = {}; assert.equal(twin(look), false);
console.log('ok');
"""


class CometWide(unittest.TestCase):
    @unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
    def test_in_node(self):
        r = nodescript.run(['node', '-e', SCRIPT, str(UI)], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr[-2000:])

    def test_kit_part_and_card(self):
        app = UI.read_text('utf-8')
        model, kit = re.search(r"const GA_TWIN = \{(\w+): '(\w+)'\}", app).groups()
        looks = [k for k in garagelooks.LOOKS if '%08x' % k[0] == model]
        self.assertEqual(len(looks), 3)
        for k in looks:
            self.assertIn(int(kit, 16), garagelooks.LOOKS[k]['parts'])
        self.assertIn(': gaTwin(v) ? `<p class="note warn ga-card-note">${esc(GA_TWIN_NOTE)}</p>`', app)


if __name__ == '__main__':
    unittest.main()

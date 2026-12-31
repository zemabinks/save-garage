# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""The Body sliders' 3D figure in an outfit without a modelled top or bottom (1.70.0; apparentbench27 on Discord, 28 Dec
2026: Jason gone on "Wearing now"). The figure needs both (body-preview.js, dress), so a plain piece stands in, and the
page says so."""
import json
import shutil
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))
import nodescript  # noqa: E402  node scripts from a file, not -e (GitHub #280)

JS = (ROOT / 'ui' / 'app.js').read_text('utf-8')
SAYS = 'Part of this outfit has no 3D model, so the figure wears a plain top or bottom there. Your save isn’t changed.'
SCRIPT = r'''
const js = require('node:fs').readFileSync(process.argv[1], 'utf8');
const i = js.indexOf('  function b3dPlain('), f = new Function(js.slice(i, js.indexOf('\n  }\n', i) + 4) + '; return b3dPlain;')();
const plain = [{slot: 'top', id: 'T'}, {slot: 'bottom', id: 'B'}], of = (...s) => f(s.map(slot => ({slot})), plain).map(g => g.id).join('');
console.log(JSON.stringify([of(), of('feet'), of('top'), of('outer'), of('bottom'), of('top', 'bottom'), of('full'), f([], [null, undefined]).length]));
'''


class Plain(unittest.TestCase):
    @unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
    def test_only_what_is_missing(self):
        r = nodescript.run(['node', '-e', SCRIPT, str(ROOT / 'ui' / 'app.js')], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout.strip().splitlines()[-1]), ['TB', 'TB', 'B', 'B', 'T', '', '', 0])

    def test_no_skin_through_shorts(self):
        # drawn front, side and back with Jason's sports shorts and joggers: .015 left patches of leg on them, .03 none
        self.assertIn("slots.has('outer') ? .044 : slots.has('full') ? .028 : .03;", (ROOT / 'ui' / 'body-preview.js').read_text('utf-8'))

    def test_said_in_every_language(self):
        self.assertIn("B3.key && B3.plain ? T('" + SAYS + "')", JS)
        for f in (ROOT / 'ui' / 'i18n').glob('*.json'):
            self.assertIn(SAYS, json.loads(f.read_text('utf-8')), f.stem)


if __name__ == '__main__':
    unittest.main()

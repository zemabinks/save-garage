# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Stats: the total of a stat that is Lucia plus Jason counts the edits whenever the tab is drawn (ofc_nor, Discord, 27 Dec
2026). After Save edits the tab is drawn again, and the total went back to the save's old number."""
import pathlib
import shutil
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))
import nodescript  # noqa: E402  node scripts from a file, not -e (GitHub #280)

SCRIPT = r"""
const assert = require('node:assert/strict');
const js = require('node:fs').readFileSync(process.argv[1], 'utf8');
const a = js.indexOf('    const pp3Total = ');
eval(js.slice(a, js.indexOf('.value; };\n', a) + 10).replace('const', 'var'));
const e = (owner, row, value) => ({owner, group: 'int32', row, value});
const f = {entries: [e(0, 4, 16), e(1, 5, 2), e(2, 6, 14)]};
assert.equal(pp3Total(f, {}), 16);
assert.equal(pp3Total(f, {'int32:5': {newValue: 55}, 'int32:6': {newValue: 66}}), 121);
assert.equal(pp3Total(f, {'int32:6': {newValue: 0}}), 2);
assert.equal(pp3Total(f, {'int32:99': {newValue: 5}}), 16);                     // an edit of another stat
assert.ok(js.includes('value="${esc(toDisplay(sum, unit))}" data-total='));     // what the tab shows
console.log('ok');
"""


class Total(unittest.TestCase):
    @unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
    def test_edits_count(self):
        r = nodescript.run(['node', '-e', SCRIPT, str(ROOT / 'ui' / 'app.js')], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        self.assertIn('ok', r.stdout)


if __name__ == '__main__':
    unittest.main()

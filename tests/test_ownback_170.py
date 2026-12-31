# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""1.70.0, Discord 28 Dec: Lucia was swapped to Sam, the game put her own look back, and the player looked for "Put
Lucia's own look back" in vain: with the own look on, the page showed nothing at all. It now says why there is no button,
only when a copy from before a swap is kept (else there was never a swap to undo)."""
import pathlib
import shutil
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import nodescript  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]
UI = ROOT / 'ui' / 'app.js'
SCRIPT = r"""
const assert = require('assert'), src = require('fs').readFileSync(process.argv[1], 'utf8');
const a = src.indexOf('  const CL_BACK_NOTE = {'), b = src.indexOf('  // 1.61.0 (lookback;', a);
assert.ok(a > 0 && b > a);
let KEPT = null, HASH = false;
const esc = x => x, ic = () => '', clKept = () => KEPT, ahOn = () => HASH, clKb = () => null, clLookbackHtml = () => 'LOOKBACK';
const html = eval(src.slice(a, b) + '; clBackHtml');
const s = {file: 'f'};
assert.equal(html(s, 'lucia', {now: 'own'}, null, 'ns'), '');                    // never swapped: nothing
KEPT = {at: 1};
assert.match(html(s, 'lucia', {now: 'own'}, null, 'ns'), /already has Lucia’s own look, so there is nothing to put back/);
assert.match(html(s, 'jason', {now: 'own'}, null, 'ns'), /already has Jason’s own look/);
assert.doesNotMatch(html(s, 'lucia', {now: 'own'}, null, 'ns'), /<button/);
assert.match(html(s, 'lucia', {now: 'sam'}, null, 'ns'), /data-act="ns-restore"/);   // swapped: the button, not the note
assert.doesNotMatch(html(s, 'lucia', {now: 'sam'}, null, 'ns'), /nothing to put back/);
HASH = true;                                                                      // custom hashes on: not the own look
assert.match(html(s, 'lucia', {now: 'own'}, null, 'ns'), /data-act="ns-restore"/);
console.log('ok');
"""


@unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
class OwnBack(unittest.TestCase):
    def test_in_node(self):
        r = nodescript.run(['node', '-e', SCRIPT, str(UI)], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr[-2000:])


if __name__ == '__main__':
    unittest.main()

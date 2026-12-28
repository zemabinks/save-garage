"""A refused unlock must remain retryable after the next engine poll."""
from pathlib import Path
import shutil
import subprocess
import unittest


@unittest.skipUnless(shutil.which('node'), 'requires Node')
class SlotRequest(unittest.TestCase):
    def test_waiting_snapshot_does_not_remove_retry_or_reuse_old_errors(self):
        js = (Path(__file__).resolve().parents[2] / 'ui/app.js').read_text(encoding='utf-8')
        # Exercise the actual request path at the boundaries of a state refresh.
        first = js.index('  const slotRequests = ')
        code = js[first:js.index('\n  }', js.index('  function decryptSlot(')) + 4]
        self.assertIn('keepSlotRequests(st);\n    S.state = st;', js)
        runner = r"""
const assert = require('node:assert/strict');
const S = {}, pending = [];
const state = (selectionId = 1, decrypt = 'waiting') => ({
  selectionId, slots: [{file: 'A', decrypt}, {file: 'B', decrypt: 'waiting'}]
});
const slotOf = file => S.state.slots.find(x => x.file === file);
const api = () => new Promise((ok, fail) => pending.push({ok, fail}));
const renderMain = () => {}, renderPending = () => {};
const flush = () => new Promise(resolve => setImmediate(resolve));
function onState(st) { keepSlotRequests(st); S.state = st; }
async function exercise() {
  S.state = state();
  decryptSlot('A');
  pending.shift().fail({code: 'request_failed', detail: 'Synthetic refusal'});
  await flush();
  assert.equal(slotOf('A').decrypt, 'failed');
  onState(state());
  onState(state());
  assert.equal(slotOf('A').decrypt, 'failed');
  assert.equal(slotOf('A').decryptError.detail, 'Synthetic refusal');
  assert.equal(slotOf('B').decrypt, 'waiting');
  decryptSlot('A');
  onState(state());
  decryptSlot('A');
  assert.equal(pending.length, 1);
  pending.shift().ok(state(1, null));
  await flush();
  assert.equal(slotOf('A').decrypt, null);
  onState(state());
  decryptSlot('A');
  onState(state(1, 'running'));
  pending.shift().fail({code: 'old'});
  await flush();
  assert.equal(slotOf('A').decrypt, 'running');
  onState(state());
  decryptSlot('A');
  onState(state(2));
  pending.shift().fail({code: 'other_selection'});
  await flush();
  assert.equal(slotOf('A').decrypt, 'waiting');
  assert.equal(slotOf('A').decryptError, undefined);
}
exercise().catch(e => { console.error(e); process.exitCode = 1; });
"""
        out = subprocess.run(['node', '-e', code + runner],
                             text=True, capture_output=True, timeout=15)
        self.assertEqual(out.returncode, 0, out.stderr)

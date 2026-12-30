"""The World card must stage the time shown in both inputs, or no time at all."""
import pathlib
import shutil
import unittest

import nodescript


@unittest.skipUnless(shutil.which('node'), 'requires Node')
class ClockInputs(unittest.TestCase):
    def test_invalid_pair_and_correction(self):
        src = (pathlib.Path(__file__).resolve().parents[1] / 'ui' / 'app.js').read_text('utf-8')
        start = src.index('  function onWorld(el) {')
        handler = src[start:src.index('\n  }', start) + len('\n  }')]
        back = next(x for x in src.splitlines() if x.startswith('  const worldBack = '))
        script = back + r"""
const assert = require('node:assert/strict');
const S = {slot:'sample', world:{sample:{clock:{hour:9, minute:35}}}};
const draft = {world:{health:80}}, draftOf = () => draft, slotOf = file => ({file});
const renderPending = () => {}, renderCounts = () => {};
const setHidden = (el, v) => { if (el) el.hidden = !!v; };
const input = (world, value) => ({dataset:{world}, value,
  get valueAsNumber() { return this.value === '' ? NaN : Number(this.value); },
  setAttribute(k,v) { this[k] = v; }, closest() { return null; }});
const hour = input('hour','9'), minute = input('minute','35'), days = input('days','0');
const warning = {hidden:true}, midnight = input('preset', '');
midnight.dataset.hour = '0';
const $ = id => ({'#w-hour':hour, '#w-min':minute, '#w-days':days, '[data-clock-rewind]':warning})[id];
const $$ = sel => sel.includes('world-time') ? [midnight] : [hour,minute,days];
function edit(field, value) { field.value = value; onWorld(field); }
edit(hour,'12');
assert.deepEqual(draft.world.time, {hour:12,minute:35});
edit(hour,'24');
assert.equal(draft.world.time, undefined);
edit(minute,'17');
assert.equal(draft.world.time, undefined);
assert.equal(hour['aria-invalid'], 'true');
edit(hour,'23');
assert.deepEqual(draft.world.time, {hour:23,minute:17});
assert.equal(hour['aria-invalid'], 'false');
for (const value of ['', '-1', '2.5']) {
  edit(hour,value);
  edit(minute,'59');
  assert.equal(draft.world.time, undefined);
  assert.equal(hour['aria-invalid'], 'true');
}
edit(hour,'23');
assert.deepEqual(draft.world.time, {hour:23,minute:59});
for (const value of ['', '60', '-1', '1.5']) {
  edit(minute,value);
  edit(hour,'0');
  assert.equal(draft.world.time, undefined);
  assert.equal(minute['aria-invalid'], 'true');
}
edit(minute,'00');
assert.equal(minute['aria-invalid'], 'false');
assert.deepEqual(draft.world.time, {hour:0,minute:0});
assert.equal(warning.hidden, false);
assert.equal(midnight['aria-pressed'], 'true');
edit(minute,'60');
assert.equal(warning.hidden, true);
assert.equal(midnight['aria-pressed'], 'false');
edit(minute,'00');
edit(hour,'9');
edit(minute,'35');
assert.deepEqual(draft.world, {health:80});
assert.equal(warning.hidden, true);
assert.equal(midnight['aria-pressed'], 'false');
// Days later (1.70.0): the same clock some days on counts, more than the limit does not
S.world.sample.daysMax = 30;
edit(days,'2');
assert.deepEqual(draft.world.time, {hour:9,minute:35,days:2});
edit(days,'31');
assert.equal(draft.world.time, undefined);
assert.equal(days['aria-invalid'], 'true');
edit(days,'0');
assert.deepEqual(draft.world, {health:80});
"""
        result = nodescript.run(['node', '-e', handler + '\n' + script], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

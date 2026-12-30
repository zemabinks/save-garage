# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE. See LICENSE.
"""Exercise the Studio handlers against synthetic, in-memory garage drafts."""
from pathlib import Path
import shutil
import unittest

import nodescript


APP = (Path(__file__).resolve().parents[1] / 'ui/app.js').read_text(encoding='utf-8')


def handler(name):
    start = APP.index('  function ' + name + '(')
    return APP[start:APP.index('\n  }', start) + 4]


@unittest.skipUnless(shutil.which('node'), 'requires Node.js')
class TestStudioPreviewHistory(unittest.TestCase):
    def exercise(self, operation, prepare=''):
        # Keep the actual reset, paint-finish and history handlers together.
        reset = APP[APP.index("    if (a === 'ge-reset') {"):APP.index("    if (a === 'ge-force') {")]
        finish = APP[APP.index("    if (a === 'ge-finish') {"):APP.index("    if (a === 'ge-siren-reset'")]
        history = APP[APP.index('  function stSnapHq('):APP.index('  function stActHq(')]
        code = """
const assert = require('node:assert/strict');
const main = {querySelector: () => null}, slotOf = file => ({file});
const stBpSnap = () => '', stBpRestore = () => {}, gaRender = () => {}, gaTidy = () => {};
const geRefresh = () => {}, setTimeout = () => {}, stChModel = () => ({cats: []});
const gaExpOn = () => true, geFinishConflict = () => false;
""" + APP[APP.index('  const stSame ='):APP.index('  function stRestore(x)')] + """
const peer = 'v:00005002';
for (const state of ['missing', 'empty', 'present']) {
  for (const kind of ['car', 'model', 'add']) {
    const id = kind === 'car' ? 'v:00005001' : kind === 'model' ? 'm:f4ad296a' : 'a:example';
    const car = {kind, id, v: {key: '00005001'}};
    const pm = {[peer]: {paint: 123}};
    if (state !== 'missing') pm[id] = state === 'empty' ? {} : {selected: 456};
    const E = {pm, look: {}}, S = {slot: 'test', ga: {ge: E, sub: 'merge'}};
    const ST = {hist: [], fut: [], on: true, hqWay: true};
    const g = {add: {}, mods: {'00005001': [1]}, mm: {}, swaps: {}, finish: {}};
    if (kind === 'model') E.look[id] = {paint: 99};
    if (kind === 'add') car.a = g.add.example = {mods: {exhaust: 1}, mm: {front: {part: 'a'}}};
    const s = slotOf(S.slot), gaDraft = () => g, geCar = () => car;
    const stChPick = (slot, owner, cat, value) => {
      assert.equal(owner, car);
      assert.equal(cat, 0x39d5e253);
      assert.equal(value, 0x07ebdfb6);
      g.mods[id] = value;
    };
    const fire = act => stActHq({dataset: {act, cat: String(0x39d5e253), w: String(0x07ebdfb6)}});
    const snapshot = () => JSON.parse(JSON.stringify({g, E, present: Object.hasOwn(E.pm, id)}));
    function dispatch(a, b) {
""" + reset + finish + "\n    }\n" + history + handler('stActHq') + handler('stChange') + prepare + """
    const before = snapshot();
""" + operation + """
    const after = snapshot();
    assert.notDeepEqual(after, before);
    // A later peer edit must survive Undo and Redo on the selected car.
    if (ST.hist.at(-1)?.reset && E.psLook) {
      for (const {g: draft, E: editor} of [{g, E}, before, after]) {
        draft.swaps['00005002'] = {peer: 10};
        editor.psLook[peer] = {other: 4};
      }
    }
    for (let i = 0; i < 3; i++) {
      assert.deepEqual([ST.hist.length, ST.fut.length], [1, 0]);
      fire('st-undo');
      assert.deepEqual(snapshot(), before, kind + ' undo ' + state);
      assert.deepEqual([ST.hist.length, ST.fut.length], [0, 1]);
      fire('st-redo');
      assert.deepEqual(snapshot(), after, kind + ' redo ' + state);
      assert.deepEqual(E.pm[peer], {paint: 123});
    }
  }
}
"""
        result = nodescript.run(['node', '-e', code], text=True, capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr[:2000])

    def test_paint_panel_includes_the_finish_picker_once(self):
        # Exercise the actual lazy panel dispatch in both layouts, including the fallback with no paint table.
        for marker in ('paint: () => (LM && stPt()', 'paint: () => geFinishUi(s.file, car, true)'):
            start = APP.rindex('      const extra = ({', 0, APP.index(marker))
            panel = APP[start:APP.index('}[k]?.() || ', start)]
            panel += APP[start + len(panel):APP.index(';', start + len(panel)) + 1]
            code = """
const assert = require('node:assert/strict');
const s = {file: 'f'}, car = {kind: 'car'}, k = 'paint', sw = [], hq = {}, X = {};
const T = String, esc = String, stPt = () => true;
const geFinishUi = () => '<finish>', stPaintUi = () => '<paint>', stDoorUi = () => '<door>', stLivUi = () => '<livery>';
for (const CH of [null, {}]) {
  const LM = CH;
""" + panel + """
  assert.equal(extra.split('<finish>').length, 2);
  assert.equal(extra.includes('<paint>'), !!CH);
  assert.equal(extra.includes('<door>'), !!CH && isHq);
  assert.equal(extra.includes('<livery>'), !!CH && isHq);
}
"""
            code = 'const isHq = ' + ('true' if 'geFinishUi' in marker else 'false') + ';' + code
            result = nodescript.run(['node', '-e', code], text=True, capture_output=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stderr[:2000])

    def test_choice_preserves_missing_and_empty_previews(self):
        self.exercise("    fire('st-chpick');")

    def test_preview_edit_and_deletion(self):
        self.exercise("    stChange(s, car, () => { E.pm[id] = {paint: 7}; });")
        self.exercise("    stChange(s, car, () => { delete E.pm[id]; g.mods[id] = 4; });")

    def test_merge_reset_and_undo(self):
        self.exercise("""
    dispatch('ge-reset');
    assert.equal(Object.hasOwn(E.pm, id), false);
""")

    def test_paint_finish_preserves_preview_entry(self):
        self.exercise("""
    dispatch('ge-finish', {dataset: {item: '204510ce'}});
    assert.equal(g.finish[car.v.key], '204510ce');
""", prepare="""
    if (kind !== 'car') continue;
    car.v.paintFinish = {edit: true, item: '6bf3ff46'};
    S.garage = {test: {paintFinishes: {layers: {'204510ce': {}}}}};
""")

    def test_reset_restores_only_the_unsaved_donor_choices(self):
        self.exercise("""
    dispatch('ge-reset');
    assert.equal(E.psLook[id], undefined);
    assert.deepEqual(E.psLook[peer], {other: 3});
    assert.equal(g.swaps[car.v.key], undefined);
    assert.deepEqual(g.swaps['00005002'], {peer: 9});
    if (kind === 'car') {
      assert.deepEqual(g.mm[car.v.key], {keep: {saved: true, part: 'a'}});
      assert.equal(g.finish[car.v.key], undefined);
    }
""", prepare="""
    E.psLook = {[peer]: {other: 3}, [id]: {panel: 7}};
    g.swaps['00005002'] = {peer: 9};
    if (kind === 'car') {
      g.swaps[car.v.key] = {bonnet: {part: 1}};
      g.mm[car.v.key] = {keep: {saved: true, part: 'a'}, pending: {part: 'b'}};
      g.finish[car.v.key] = '204510ce';
    }
""")

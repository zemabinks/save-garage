"""Exercise the imported studio's actual draft functions, including coexistence with bulk plates."""
import json
from pathlib import Path
import shutil
import subprocess
import unittest

APP = (Path(__file__).resolve().parents[1] / 'ui/app.js').read_text()
NODE = shutil.which('node')


def cut(start, end):
    a = APP.index(start)
    return APP[a:APP.index(end, a)]


@unittest.skipUnless(NODE, 'Node.js is not installed')
class StudioDraft(unittest.TestCase):
    def run_js(self, body):
        code = """
const S = {ga: {ge: {look: {}, pm: {}}}};
const g = {mods: {car: {old_slot: '00000009'}}, mm: {car: {}}, add: {}, plates: {car: 'original'}, upgrades: {car: ['turbo']}};
const store = g.mm.car;
const pmStore = () => store, gaDraft = () => g;
const calls = [];
const geSelect = x => calls.push(x), pmDropEmpty = () => {}, gaTidy = () => {}, gaRender = () => {}, geRefresh = () => {};
let M;
const hqStChModel = () => M;
const car = {kind: 'car', id: 'car', v: {key: 'car', mods: {words: ['00000001']}}};
""" + cut('  function hqStChPick(', '  function hqStEditor(') + cut('  function hqStSnap(', '  function hqStAct(')
        result = subprocess.run([NODE, '-e', code + '\n' + body], text=True, capture_output=True, timeout=15)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_fitment_word_replaces_saved_category_without_touching_other_edits(self):
        out = self.run_js("""
M = {cats: [{id: 42}], d: {optCat: new Map([[1, 42]])}};
hqStChPut({file:'save'}, car, M, 42, 2);
console.log(JSON.stringify({entry:store['ch:42'], plates:g.plates, upgrades:g.upgrades, calls}));
""")
        self.assertEqual(out['entry'], {'clean': True, 'from': '', 'ch': 42, 'put': ['00000002'], 'drop': ['00000001']})
        self.assertEqual(out['plates'], {'car': 'original'})
        self.assertEqual(out['upgrades'], {'car': ['turbo']})
        self.assertEqual(out['calls'], [])

    def test_own_known_part_uses_existing_mod_shop_selection(self):
        out = self.run_js("""
M = {cats: [{id: 42, slot: {slot:'rim', options:['00000002']}}]};
store['ch:42'] = {put:['00000003']};
hqStChPut({file:'save'}, car, M, 42, 2);
console.log(JSON.stringify({store,calls}));
""")
        self.assertEqual(out['store'], {})
        self.assertEqual(out['calls'], [{'dataset': {'geSlot': 'rim'}, 'value': '00000002'}])

    def test_undo_car_tune_preserves_later_plate_and_upgrade_edits(self):
        out = self.run_js("""
const before = hqStSnap('save');
g.mods.car.old_slot = '00000002'; g.mm.car.fit = {put:['00000002']};
g.plates.car = 'ZE MAN'; g.upgrades.car.push('nitrous');
hqStRestore(before);
console.log(JSON.stringify({mods:g.mods, mm:g.mm, plates:g.plates, upgrades:g.upgrades}));
""")
        self.assertEqual(out['mods'], {'car': {'old_slot': '00000009'}})
        self.assertEqual(out['mm'], {'car': {}})
        self.assertEqual(out['plates'], {'car': 'ZE MAN'})
        self.assertEqual(out['upgrades'], {'car': ['turbo', 'nitrous']})

    def test_picking_saved_fitment_removes_only_that_category_draft(self):
        out = self.run_js("""
M = {cats:[{id:42}], d:{optCat:new Map([[1,42]])}};
store['ch:42'] = {put:['00000002']}; store.other = {put:['00000009']};
hqStChPut({file:'save'}, car, M, 42, 1);
console.log(JSON.stringify(store));
""")
        self.assertEqual(out, {'other': {'put': ['00000009']}})


@unittest.skipUnless(NODE, 'Node.js is not installed')
class StudioMount(unittest.TestCase):
    def test_switching_inline_and_studio_reloads_without_hq_models(self):
        code = r"""
const ST = {on:true};
const MMHQ = {state:'wait'};
let setupPrompt = false;
const E = {want:true,sel:'car'};
const S = {slot:0,ga:{sub:'merge',ge:E},garage:{save:{}}};
const GE = {viewer:null,el:null,key:'',fail:'',busy:false};
const host = {}, car = {id:'car',kind:'model',model:'test'};
const main = {querySelector:s => s === '[data-ge3d-host]' ? host
  : (s === '.st' && ST.on || s === '[data-st-ask]' && setupPrompt) ? {} : null};
const document = {body:{classList:{toggle(){}}}};
const requestAnimationFrame = f => f();
const pmPin = () => {}, pmApply = () => {}, pmThumbs = () => {}, mmCarsKeep = () => {};
const G3D_MOD_SYNC = {}, gpAuto = () => false, slotOf = () => ({file:'save'});
const gaPlan = () => ({}), geCars = () => [car], mmHqSpec = () => null, pmStore = () => ({});
const geSource = () => ({gv:true,cfg:'base'}), geSlots = () => [], geView = () => ({}), geForeign = () => ({});
const pmList = () => [], m3dQuality = () => 'web', loads = [];
const geLoad = (car,src,view,key) => { loads.push({studio:ST.on,key}); GE.key=key; };
""" + cut('  async function geMount(', '  async function geLoad(') + r"""
(async () => {
 await geMount();
 MMHQ.state='none'; setupPrompt=true; await geMount();
 require('node:assert/strict').equal(loads.length, 0, 'Defer the viewer while setup is pending or covers Studio');
 setupPrompt=false;
 await geMount(); await geMount();
 ST.on=false; S.ga.sub='merge'; await geMount(); await geMount();
 ST.on=true; S.ga.sub='merge'; await geMount();
 console.log(JSON.stringify(loads));
})();
"""
        result = subprocess.run([NODE, '-e', code], text=True, capture_output=True, timeout=15)
        self.assertEqual(result.returncode, 0, result.stderr)
        loads = json.loads(result.stdout)
        self.assertEqual([x['studio'] for x in loads], [True, False, True])
        self.assertNotEqual(loads[0]['key'], loads[1]['key'])
        self.assertEqual(loads[0]['key'], loads[2]['key'])

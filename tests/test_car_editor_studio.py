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
const stChModel = () => M;
const car = {kind: 'car', id: 'car', v: {key: 'car', mods: {words: ['00000001']}}};
""" + cut('  function stChPick(', '  // ---- EXPCODES\' FORK: SEARCH EVERY VEHICLE.') + cut('  function stSnapHq(', '  function stActHq(')
        result = subprocess.run([NODE, '-e', code + '\n' + body], text=True, capture_output=True, timeout=15)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_fitment_word_replaces_saved_category_without_touching_other_edits(self):
        out = self.run_js("""
M = {cats: [{id: 42}], d: {optCat: new Map([[1, 42]])}};
stChPutHq({file:'save'}, car, M, 42, 2);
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
stChPutHq({file:'save'}, car, M, 42, 2);
console.log(JSON.stringify({store,calls}));
""")
        self.assertEqual(out['store'], {})
        self.assertEqual(out['calls'], [{'dataset': {'geSlot': 'rim'}, 'value': '00000002'}])

    def test_undo_car_tune_preserves_later_plate_and_upgrade_edits(self):
        out = self.run_js("""
const before = stSnapHq('save');
g.mods.car.old_slot = '00000002'; g.mm.car.fit = {put:['00000002']};
g.plates.car = 'ZE MAN'; g.upgrades.car.push('nitrous');
stRestoreHq(before);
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
stChPutHq({file:'save'}, car, M, 42, 1);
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
const rzMount = () => {}, pmPin = () => {}, pmApply = () => {}, pmThumbs = () => {}, mmCarsKeep = () => {};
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


@unittest.skipUnless(NODE, 'Node.js is not installed')
class StudioModelEffects(unittest.TestCase):
    def exercise(self, source, check):
        run = subprocess.run([NODE, '-e', "const assert = require('node:assert/strict');\n" + source + check],
                             text=True, capture_output=True, timeout=15)
        self.assertEqual(run.returncode, 0, run.stderr)

    def test_only_the_visible_panel_is_built_in_both_studio_layouts(self):
        # No paint, car, light or wheel data should be needed to draw Presets.
        for start in ('  function stEditor(', '  function stEditorHq('):
            with self.subTest(layout=start):
                begin = APP.index('      const extra = (', APP.index(start))
                panel = APP[begin:APP.index(';\n', begin) + 1]
                self.exercise("""
const k = 'presets', s = {}, car = {}, X = {}, hq = {}, CH = {}, live = true;
const stPreUiHq = () => 'saved', stPreUi = () => 'sav', stPresetUi = () => 'ed';
""" + panel, "assert.equal(extra, 'saved');")

    def test_fitment_combines_record_units_and_per_car_ride_height(self):
        self.exercise(cut('  function mmHqWheelFx(', '  // EXPCODES\' FORK: FITMENT OPTIONS BY'), """
const MMHQ = {game: {fit: {3: [['front','spacing',0.12,0], ['rear','rimRatio',0.1,1], ['rear','spacing2',5,0]]}}};
const d = {parts:{partGeometry:{7:{3:{effects:{wheels:[
  {axle:'front',property:'spacing',value:99}, {axle:'both',property:'rideHeight',value:-0.03}
]}}}}}};
assert.deepEqual(mmHqWheelFx(d,7,3), [
  {axle:'front',property:'spacing',value:0.12,abs:true},
  {axle:'rear',property:'rimRatioDelta',value:0.1},
  {axle:'both',property:'rideHeight',value:-0.03}
]);
MMHQ.game = null;
assert.deepEqual(mmHqWheelFx(d,7,3), d.parts.partGeometry[7][3].effects.wheels);
""")

    def test_prints_keep_uv_zones_and_report_missing_files(self):
        self.exercise(cut('  const mmPrTint =', '  // what to draw for a car:'), """
const MMHQ = {files:new Set(['tyremask_a.png','airprint_b.png','tyrezones.json'])};
const MMPR = {t:{state:'ok'},a:{state:'ok'}};
const tire = {img:'a.png',uv:2,sx:1,sy:2,ox:0.1,oy:0.2,rot:0,zones:[227],
  tint:{r:'#123456'},opacity:{r:0.5}};
const air = {img:'b.png',imgState:'decoded',ch:3,sx:2,sy:1,ox:0,oy:0,rot:0,zones:[2],
  tint:[0,0xff332211,0],imageKind:'color'};
const records = {t:{options:{7:{prints:[tire,{...tire,img:'missing.png'}]}}},a:{liveries:{8:{prints:[air]}}}};
const mmPrData = k => records[k];
let look={tyreDecal:[7],airLiv:[8]};
let result=mmHqPrints(look);
assert.deepEqual(result.get(7),{drawn:true,lack:true});
assert.deepEqual(result.get(8),{drawn:true,lack:false});
assert.deepEqual(look.prints.map(x=>[x.on,x.uv,x.z,x.img,x.t[0]]), [
  ['t',1,[227],'tyremask_a.png',['123456',0.5]],['b',2,[2],'airprint_b.png',['112233',1]]
]);
assert.equal(look.tyreZones,true);
MMHQ.files.clear();records.a=null;records.t=null;MMPR.a.state=MMPR.t.state='none';
result=mmHqPrints(look);
assert.deepEqual([...result.values()],[{drawn:false,lack:true},{drawn:false,lack:true}]);
assert.deepEqual(look.prints,[]);
""")

    def test_rear_blue_in_the_pack_with_two_yellows(self):
        source = cut("  function mmHqIndex()", "  const mmHqCar =")
        self.exercise(source, """
const MMHQ = {}, geRefresh = () => {};
let tint;
const fetch = async path => ({ok:true, json:async () => path.endsWith('game.json') ? {tint} :
    {cars:{}, studioIndex:2, files:['game.json']}});
async function load(blue) {
  tint = {[0x7cbe8f76]:['lf','8fc4ff','Blue'], [0xc92ebbd3]:['lr','ffff00','Yellow'], [0x33003d0a]:blue};
  MMHQ.state = 'idle';
  mmHqIndex();
  await new Promise(resolve => setImmediate(resolve));
  assert.equal(MMHQ.state,'ok');
  assert.deepEqual(MMHQ.game.tint[0xc92ebbd3],['lr','ffff00','Yellow']);
  return MMHQ.game.tint[0x33003d0a];
}
(async () => {
  assert.deepEqual(await load(['lr','ffff00','Yellow']),['lr','8fc4ff','Blue']);
  assert.deepEqual(await load(['lr','87cefa','Blue']),['lr','87cefa','Blue']);
})().catch(err => {console.error(err); process.exitCode = 1;});
""")

    def test_optional_paint_and_door_words_recover_after_a_library_change(self):
        source = cut('  function stPtMap(', '  function stPaintUi(') + cut('  function stDoorMap(', '  function stDoorUi(')
        self.exercise(source, """
let stPtMemo,stDoorMemo;
const ST_DOOR_LIST={da:'all',df:'front',dr:'rear'}, ST_DOOR_ROW=[];
const MMHQ={game:null};
assert.equal(stPaintKind(4),null);
assert.deepEqual(stDoorOpts('df'),[]);
MMHQ.game={paint:{w:{P:[[1],[4],[5]]},col:[['ff8844','Copper']]},
  door:{front:[[7,'Original',{stock:true}],[8,'Carbon',{}]],w:{A:[[9],[10]]},col:[['112233','Blue']]}};
assert.equal(stPaintKind(4),'pPc');
assert.deepEqual(stPaintOpts('pPc'),[[4,'Copper','ff8844']]);
assert.equal(stDoorKind(8),'df');
assert.deepEqual(stDoorOpts('df'),[[8,'Carbon',null]]);
assert.deepEqual(stDoorOpts('rAc'),[[10,'Blue','112233']]);
MMHQ.game={paint:{w:{P:[[],[20],[]]},col:[['334455','Grey']]}};
assert.equal(stPaintKind(4),null);
assert.equal(stPaintKind(20),'pPc');
assert.equal(stDoorKind(8),null);
""")

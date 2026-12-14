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
""" + cut('  function stChPick(', '  // ---- EXPCODES\' FORK: SEARCH EVERY VEHICLE.') + \
            cut('  const stBpSnap =', '  const stSame =') + cut('  function stSnapHq(', '  function stActHq(')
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
g.bulletproof = {car:true}; g.add.newCar = {bulletproof:false}; g.add.noOption = {};
const before = stSnapHq('save');
g.bulletproof.car = false; g.add.newCar.bulletproof = true; g.add.noOption.bulletproof = true;
g.mods.car.old_slot = '00000002'; g.mm.car.fit = {put:['00000002']};
g.plates.car = 'ZE MAN'; g.upgrades.car.push('nitrous');
stRestoreHq(before);
const assert = require('node:assert/strict');
assert.deepEqual(g.bulletproof, {car:true});
assert.deepEqual(g.add, {newCar:{bulletproof:false},noOption:{}});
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
const GE = {viewer:null,el:null,key:'',fail:'',busy:false,hdMiss:new Set()};
const host = {}, car = {id:'car',kind:'model',model:'test'};
const main = {querySelector:s => s === '[data-ge3d-host]' ? host
  : (s === '.st' && ST.on || s === '[data-st-ask]' && setupPrompt) ? {} : null};
const document = {body:{classList:{toggle(){}}}};
const requestAnimationFrame = f => f();
const rzMount = () => {}, pmPin = () => {}, pmApply = () => {}, pmThumbs = () => {}, mmCarsKeep = () => {};
const G3D_MOD_SYNC = {}, gpAuto = () => false, slotOf = () => ({file:'save'});
const gaPlan = () => ({}), geCars = () => [car], mmHqSpec = () => null, pmStore = () => ({});
const geSource = () => ({gv:true,cfg:'base'}), geSlots = () => [], geView = () => ({}), geForeign = () => ({});
const pmList = () => [], m3dQuality = () => 'web', stHdOn = () => false, loads = [];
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

    def test_a_replaced_library_cannot_publish_late_metadata(self):
        source = (cut('  const MMHQ = ', '  const mmHqCar =') +
                  cut('  const MM_TYRE_DECAL = ', '  const mmPrTint =') +
                  cut('  const STS = ', '  function stsMine(') +
                  cut('  function stImpLoaded()', '  globalThis.addEventListener'))
        self.exercise(source, """
const pending = [], fetch = () => new Promise(resolve => pending.push(resolve));
const geRefresh = () => {}, GE = {}, RZ = {}, rzDrop = () => {}, M3D_MOD = null;
const tick = () => new Promise(resolve => setImmediate(resolve));
function respond(i, json) { pending[i]({ok:true, json:async () => json}); }
function load() {
  mmHqIndex();
  MMHQ.files.add(MM_PR_TYRE);
  stsLoad();
  mmPrData('t');
}
(async () => {
  load();
  STS.byWord = new Map([[42, [0]]]);
  stImpLoaded();
  load();
  respond(3, {cars:{current:'car'},studioIndex:2,files:[MM_PR_TYRE]});
  respond(4, {cars:['current'],words:[],lists:[],cats:[],has:[]});
  await tick();
  mmPrData('t');
  respond(6, {newPack:true});
  await tick();
  respond(0, {cars:{old:'car'},studioIndex:2,files:[]});
  pending[1]({ok:false,status:404});
  respond(2, {oldPack:true});
  respond(5, {oldPack:true});
  await tick();
  assert.deepEqual(MMHQ.cars, {current:'car'});
  assert.equal(STS.state,'ok');
  assert.equal(STS.byWord?.has(42) || false,false);
  assert.deepEqual(mmPrData('t'), {newPack:true});
})().catch(err => {console.error(err); process.exitCode = 1;});
""")

    def test_cancelled_load_does_not_cancel_its_replacement_or_leave_late_parts(self):
        viewer = (Path(__file__).resolve().parents[1] / 'ui/viewer3d.js').read_text(encoding='utf-8')
        def method(name):
            start = viewer.index('  async ' + name + '(')
            return viewer[start:viewer.index('\n  }', start)+4]
        source = 'class View {\n' + '\n'.join(map(method, ('open', 'openKept', 'loadAssembly', 'loadHQ'))) + '\n}\n'
        self.exercise(source, """
const location = new URL('http://localhost/'), sceneCache = new Map(), pending = [];
const fetchModel = async () => 1, keepScene = (k,t) => sceneCache.set(k,t), copyScene = x => x;
const disposeTree = x => x && x.dispose();
(async () => {
  const view = new View(), a = new AbortController(), b = new AbortController(), body = {url:'car.glb'};
  view.parse = () => new Promise(resolve => pending.push(resolve));
  let dropped = 0;
  const old = view.openKept(body, {signal:a.signal});
  await Promise.resolve();
  a.abort();
  const current = view.openKept(body, {signal:b.signal});
  pending[0]({dispose() { dropped++; }});
  await assert.rejects(old, {name:'AbortError'});
  const other = view.openKept(body, {signal:b.signal});
  await Promise.resolve();
  assert.equal(pending.length,2);
  pending[1]('current');
  assert.deepEqual(await Promise.all([current,other]), ['current','current']);
  assert.equal(dropped,1);

  for (const load of ['loadAssembly','loadHQ']) {
    const files = Array.from({length:10}, (_,i) => ({src:i+1}));
    const waiting = [];
    let disposed = 0;
    view.openKept = async src => {
      if (src === 1) throw Error('missing body');
      await new Promise(resolve => waiting.push(resolve));
      return {dispose() { disposed++; }};
    };
    await assert.rejects(view[load]({files,body:1,pieces:files.slice(1)}), /missing body/);
    const started = waiting.length;
    waiting.forEach(done => done());
    await new Promise(setImmediate);
    assert.equal(waiting.length, started);
    assert.equal(disposed, started);
  }
})().catch(err => {console.error(err); process.exitCode = 1;});
""")

    def test_rim_zones_retry_after_a_failed_load(self):
        viewer = (Path(__file__).resolve().parents[1] / 'ui/viewer3d.js').read_text(encoding='utf-8')
        start = viewer.index('  async mmLoadRimZones(')
        self.exercise('class View {\n' + viewer[start:viewer.index('\n  }', start)+4] + '\n}\n', """
let calls = 0;
const mesh = {isMesh:true, name:'rim', userData:{}, geometry:{getAttribute:()=>({count:1})}};
const fetch = async () => ({ok: ++calls !== 1, json:async () => ({meshes:{rim:'Ag=='}})});
(async () => {
  const view = new View(), load = () => view.mmLoadRimZones({traverse:f=>{f(mesh); f(mesh);}}, {rimZones:{rim:'zones'}});
  await load();
  assert.equal(calls,1);
  assert(!mesh.userData.mmRimZ);
  await load();
  await load();
  assert.equal(calls,2);
  assert.deepEqual([...mesh.userData.mmRimZ],[2]);
})().catch(err => {console.error(err); process.exitCode = 1;});
""")

    def test_local_model_stream_and_cache_on_reimport(self):
        viewer = (Path(__file__).resolve().parents[1] / 'ui/viewer3d.js').read_text(encoding='utf-8')
        source = viewer[viewer.index('export const MAX_BYTES'):viewer.index('export function copyScene')].replace('export ', '')
        self.exercise(source, """
const location = new URL('http://localhost:7283/');
const car = {url:'mm-hq/car.glb'}, other = {url:'wardrobe.glb'};
let length = 3, first = 1, disposed = 0;
const fetch = async () => {
  const chunks = [Uint8Array.of(first, 2), Uint8Array.of(3)];
  return {ok:true, headers:{get:k => k === 'Content-Length' ? length : null},
    body:{getReader:() => ({read: async () => chunks.length ? {value:chunks.shift()} : {done:true},
                            cancel:async () => {}})}};
};
(async () => {
  const progress = [], opts = {onProgress:n => progress.push(n)};
  const read = async src => Array.from(new Uint8Array(await fetchModel(src,opts)));
  assert.deepEqual(await read(car),[1,2,3]);
  assert.deepEqual(progress,[2,3]);
  await read(other);
  const key = new URL(car.url,location).href;
  keepScene(key, {traverse:f => f({geometry:{userData:{},dispose:() => disposed++}})});
  first = 9;
  forgetStudio();
  assert.equal(disposed,1);
  assert.equal(sceneCache.has(key), false);
  assert.deepEqual(await read(other),[1,2,3]);
  assert.deepEqual(await read(car),[9,2,3]);
  forgetStudio();
  for (length of [2, 4, MAX_BYTES+1]) await assert.rejects(read(car), e => e.code === (length > MAX_BYTES ? 'large' : 'bad'));
  length = null;
  assert.deepEqual(await read(car),[9,2,3]);
})().catch(err => {console.error(err); process.exitCode = 1;});
""")

    def test_setup_shares_status_checks_and_ignores_a_stale_response_after_cancel(self):
        manager = (Path(__file__).resolve().parents[1] / 'ui/car-editor-models.js').read_text(encoding='utf-8')
        source = manager[manager.index('  let pending ='):manager.index('  async function open(')]
        self.exercise(source, """
let timer, current = {state:'running'}, failure, events = 0;
const requests = [], paint = () => {}, request = () => new Promise(resolve => requests.push(resolve));
globalThis.CustomEvent = class {};
globalThis.dispatchEvent = () => events++;
(async () => {
  const first = poll();
  assert.equal(poll(), first);
  assert.equal(requests.length, 1);
  const cancel = act('cancel');
  requests[1]({state:'cancelled'});
  await cancel;
  requests[0]({state:'done', ready:true});
  await first;
  assert.equal(current.state, 'cancelled');
  assert.equal(events, 0);
  const imported = act('import');
  requests[2]({state:'done', ready:true});
  await imported;
  assert.equal(events, 1);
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

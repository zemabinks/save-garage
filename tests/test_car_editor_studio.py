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
""" + cut('  const stBuildOf =', '  function gePicks(') + cut('  function stChPick(', '  // ---- EXPCODES\' FORK: SEARCH EVERY VEHICLE.') + \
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
    def test_cargo_inspection_requires_the_measured_surface_and_five_local_pieces(self):
        viewer = (Path(__file__).resolve().parents[1] / 'ui/viewer3d.js').read_text()
        start = viewer.index('  mmCargoSurface(model)')
        code = 'const view = {' + viewer[start:viewer.index('  mmInspectCargo(', start)] + '};\n' + r"""
const assert = require('node:assert/strict');
function node(parent, name, userData={}) {
  const x = {name,parent,userData,visible:true,children:[],traverseVisible(f){
    if (!this.visible) return;
    f(this); this.children.forEach(o=>o.traverseVisible(f));
  }};
  if(parent) parent.children.push(x);
  return x;
}
const root=node(null,'vehicle'), body=node(root,'body',{sgRole:'body',mmFile:'bison3800.glb'});
view.vehicle={root};
const part=(p,id)=>node(p,'model',{sgRole:'part',mmAsset:'part_'+id,mmFile:'part_'+id+'.glb'});
const bed=part(node(body,'mod_bed_attach'),'20962d8929221c11'), bone=node(bed,'body_storage');
const material={userData:{shader:'fc34f08b',key:'fdf6695f'}};
const surface=n=>Object.assign(node(bed,'bison3800_pickup_hi_ft_l0_m0_g'+n), {
  isMesh:true,material,geometry:{attributes:{position:{count:4}},index:{count:6}}
});
const other=surface(8),target=surface(7), match=()=>view.mmCargoSurface('50a8bee2');
assert.equal(match(), null);
const loads=['12310bae9694800b_7e7770d9cb0b','9939e5142547944a_a8a2b8a552e8',
             '174ca28e8ad1e572_a8a093216c75','ebcc372a48897914_fbaac3ab0bb4','22b94362c205b65e_fdfe5724bacd']
             .map(id=>part(bone,id));
assert.equal(match(),target);
assert.equal(view.mmCargoSurface('ab092c04'),null);
for(const [obj,k,v] of [
  [material.userData,'shader','changed'], [target.geometry.index,'count',12],
  [target,'visible',false], [other,'name',target.name], [bed.userData,'mmHq',{from:'other'}],
  [loads[1],'userData',loads[2].userData], [loads[3].userData,'mmFile','other.glb'],
  [bone,'name','other'], [body.userData,'mmFile','ganado.glb'], [view,'mmSoloOn',true]
]){
  const old=obj[k]; obj[k]=v;
  assert.equal(match(),null,k);
  obj[k]=old; assert.equal(match(),target);
}
assert(other.visible && target.visible);
"""
        subprocess.run([NODE, '-e', code], check=True)

    def test_cargo_cutaway_is_a_view_action_only_for_the_active_storage_word(self):
        code = r"""
const assert = require('node:assert/strict');
const S={slot:0}, slotOf=()=>({file:'fixture'}), geCar=()=>({id:'mine',model:'50a8bee2'});
const ST={ch:0xf225a922,hist:[],fut:[]}, T=String;
let cur=0x7ab50e20, calls=0;
const stChModel=()=>({cats:[{id:ST.ch,cur}]});
const viewer={mmInspectCargo(model,done) {
  assert.equal(model,'50a8bee2'); calls++;
  this.mmEndCargo=()=>{this.mmEndCargo=null;done()};
  return true;
}};
const GE={viewer,key:'mine|hq:body',hqNow:true};
const btn={dataset:{act:'st-cargo'},isConnected:true,closest:()=>({hidden:false}),
  setAttribute(k,v){assert.equal(k,'aria-pressed');this.pressed=v}};
""" + cut('  function stActHq(', "    if (a === 'st-chopen')") + "}\n" + r"""
const click=()=>stActHq(btn);
GE.busy=true; click(); GE.busy=false;
ST.pv={}; click(); ST.pv=null;
cur=null; click(); cur=0x7ab50e20;
btn.isConnected=false; click(); btn.isConnected=true;
GE.key='other|hq:body'; click(); GE.key='mine|hq:body';
assert.equal(calls,0);
click(); assert.equal(calls,1); assert.equal(btn.pressed,'true');
click(); assert.equal(calls,1); assert.equal(btn.pressed,'false');
assert.deepEqual(ST.hist,[]); assert.deepEqual(ST.fut,[]);
"""
        subprocess.run([NODE, '-e', code], check=True)

    def test_missing_model_cannot_keep_a_previous_vehicle_or_finish_its_load(self):
        code = r"""
const assert = require('node:assert/strict');
const ST = {on:true}, MMHQ = {state:'ready'};
const E = {want:true, sel:'tiptruck', cfg:{}};
const S = {slot:0,ga:{sub:'merge',ge:E},garage:{save:{}},models3d:{manifest:{}}};
const car = {id:E.sel, kind:'model', model:'02e19879'};
const GE = {hdMiss:new Set()}, host = {}, msg = {classList:{remove(){}}};
const main = {classList:{remove(name){require('node:assert/strict').equal(name,'is-entering');}},
              querySelector:s => s === '[data-ge3d-host]' ? host
  : s === '.st' && ST.on ? {} : s === '.ge-msg, .st-msg' ? msg : null};
const document = {body:{classList:{toggle(){}}}};
const requestAnimationFrame = f => f(), T=String;
const rzMount = () => {}, pmPin = () => {}, pmApply = () => {}, pmThumbs = () => {}, mmCarsKeep = () => {};
const G3D_MOD_SYNC = {}, slotOf = () => ({file:'save'}), gaPlan = () => ({}), geCars = () => [car];
const geSlots = () => [], geView = () => ({}), geForeign = () => ({}), pmList = () => [];
let hq = null, loads = 0;
const mmHqSpec = () => hq, m3dQuality = () => 'web', stHdOn = () => false;
const geLoad = (_,src) => {assert.equal(src.one, 'available'); loads++};
""" + cut('  function m3dFor(', '  // a garment') + cut('  function geSource(', '  // the Mod shop (1.51.0)') + \
            cut('  async function geMount(', '  async function geLoad(') + cut('  const geDrop = ', '  // the WebGL context lost') + r"""
(async () => {
 for (const [studio,state,loading,failed] of [[true,'none'],[false,'none'],[true,'manifest',true],
                                             [true,'hq'],[true,'failed',false,true]]) {
  const ctl = new AbortController();
  let disposed=0, detached=0;
  Object.assign(GE, {viewer:{dispose(){disposed++}},el:{parentNode:host,remove(){detached++}},
    key:'mesa|hq:previous',busy:true,ctl,fail:'old',msg:'Loading…',err:true});
  ST.on=studio; S.models3d={manifest:{},loading,failed}; hq=state==='hq'?'wait':null;
  await geMount(); await geMount();
  assert(ctl.signal.aborted,state);
  assert.deepEqual([disposed,detached,GE.viewer,GE.el,GE.key,GE.busy,GE.ctl,GE.fail,GE.err],
                   [1,1,null,null,'',false,null,'',false],state);
  assert.equal(msg.textContent,loading||hq?'Looking for a 3D model…':'No 3D model yet.');
  assert(E.want);
 }
 // A missing model must not turn a small inventory photo into the
 // showroom background. Default still presents the original artwork.
 car.label = 'Tipper';
 let picture, label;
 const thumb = {cloneNode:() => ({dataset:{},addEventListener(){}})};
 const lookup = main.querySelector;
 main.querySelector = s => s==='.st-car.is-on' ? {dataset:{car:car.id},querySelector:()=>thumb} : lookup(s);
 Object.assign(host,{querySelector:()=>picture,append:image=>{picture=image},setAttribute:(k,v)=>{if(k==='aria-label')label=v}});
 document.documentElement = {dataset:{design:'zema'}};
 await geMount();
 assert.equal(picture,undefined);
 assert.match(label,/Tipper/);
 assert.match(label,/No 3D model yet/);
 document.documentElement.dataset.design = 'default';
 await geMount();
 assert.equal(picture.dataset.geArt,'');
 assert.equal(label,'Vehicle artwork · Tipper');
 assert.equal(loads,0);
 S.models3d={manifest:{vehicles:{[car.model]:{src:'available'}}}};
 await geMount();
 assert.equal(loads,1);
})().catch(e=>{console.error(e);process.exitCode=1});
"""
        result = subprocess.run([NODE, '-e', code], text=True, capture_output=True, timeout=15)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_switching_inline_and_studio_reloads_without_hq_models(self):
        code = r"""
const ST = {on:true};
const MMHQ = {state:'wait'};
let setupPrompt = false;
const E = {want:true,sel:'car',tint:{},paint:{}};
const pmWrites = () => false;
const S = {slot:0,ga:{sub:'merge',ge:E},garage:{save:{}}};
const GE = {viewer:null,el:null,key:'',fail:'',busy:false,hdMiss:new Set()};
const host = {}, car = {id:'car',kind:'model',model:'test'};
const main = {classList:{remove(name){require('node:assert/strict').equal(name,'is-entering');}},
              querySelector:s => s === '[data-ge3d-host]' ? host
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

    def test_resumed_model_import_failure_leaves_folder_picker_ready(self):
        src = cut('  async function stImpPoll()', '  async function stImpRun()')
        self.exercise(src, """
const ST = {}, ST_IMP_ERR = {failed: 'Import failed'};
const geRefresh = () => {}, stImpPaint = () => {};
const replies = [{state:'running'}, {state:'error', error:'failed', detail:'Missing folder'}];
const fetch = async () => ({ok:true, json:async () => replies.shift()});
(async () => {
  await stImpOpen();
  assert.equal(ST.imp.view, 'pick');
  assert.equal(ST.imp.err, 'Import failed');
  assert.equal(ST.imp.detail, 'Missing folder');
  assert.equal(ST.imp.loading, false);
})().catch(err => { console.error(err); process.exitCode = 1; });
""")

    def test_roll_preview_rejects_stale_parts_and_retries_the_current_roll(self):
        src = cut('  const rzDrop =', '  let hqStudioPresets')
        self.exercise(src, """
const RZ = {key:'',fail:''}, S={slot:1}, ST={rz:{words:[1],car:'test'}};
const slotOf=()=>({file:1}), geCar=()=>({model:'test'}), stRzCar=()=>null;
let sig='first', release;
const mmHqSpec=()=>({sig}), loads=[], m3dQuality=()=>'web', requestAnimationFrame=f=>f();
const T=s=>s, M3D_ERR={none:'none',lost:'lost'}, status={},retry={},host={
  setAttribute(k,v){this[k]=v},append(n){n.parentNode=this},focus(){},dataset:{},
  parentNode:{querySelector:s=>s==='[data-rz-retry]'?retry:status}
};
const main={querySelector:()=>host},document={createElement:()=>({remove(){},addEventListener(){}})};
const m3dModule=async()=>({Showroom: class {
  async loadHQ(hq){
    loads.push(hq.sig);
    if(loads.length===1)await new Promise(r=>release=r);
    if(loads.length<=2)throw Error('offline');
  }
  dispose(){} resize(){}
}});
(async()=>{
  const load=rzMount();
  await new Promise(setImmediate);
  sig='new';ST.rz.words=[2];await rzMount();release();await load;await new Promise(setImmediate);
  assert.deepEqual(loads,['first','new']);
  assert.equal(host['aria-busy'],'false');
  assert.equal(retry.hidden,false);
  assert.equal(RZ.key,'');
  sig='new-after-prints';await rzMount();
  assert.equal(loads.length,2,'a redraw must not retry a refused file');
  RZ.fail='';await rzMount();
  assert.equal(retry.hidden,true);
  assert.equal(host['aria-busy'],'false');
  assert.deepEqual(loads,['first','new','new-after-prints']);
  assert(RZ.key.includes('new'));
})().catch(e=>{console.error(e);process.exitCode=1});
""")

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

    def test_v10_neon_colours_follow_the_saved_part_on_all_three_mounts(self):
        source = (cut("  function mmHqIndex()", "  const mmHqCar =") +
                  cut("  const ST_NEON =", "  const ST_LIGHT_CAT =") +
                  cut("  let stLightMemo =", "  const stBulbFits =") +
                  cut("  function mmHqTints(", "  // EXPCODES' FORK: BODY PAINT AS"))
        self.exercise(source, """
// Front, side, rear. The first four of these are the mixed labels reported
// in #8 and seen in fixed presets including the Pixel Elegy and Party Girl.
const rows = [
 [0x2a18a730,0x469fdd01,0x6ca7e944,'White','ffffff'],
 [0x43ab09b5,0x7de955b9,0x175266e7,'Blue','1846ff'],
 [0x785f13e4,0x7ea2cfd7,0x36ab438a,'Hot Pink','ff2d95'],
 [0xd5457b3f,0xe811a2df,0xe33799d5,'Green','22ff44'],
 [0xab153b59,0x7da1fd65,0xa1b65bc9,'Gold','ffc21a']
];
const zones=['front','side','back'], keys=['nf','ns','nb'];
const MMHQ = {}, geRefresh = () => {}, stDoorIs = () => false, stWindowZone = () => null;
let game;
const fetch = async path => ({ok:true, json:async () => path.endsWith('game.json') ? game :
    {cars:{}, studioIndex:2, files:['game.json']}});
async function load(data) {
  game = data; MMHQ.state = 'idle'; mmHqIndex(); await MMHQ.ready;
  assert.equal(MMHQ.state,'ok');
  return MMHQ.game;
}
const old={v:10,tint:{},neon:{}};
rows.forEach((row,i)=>zones.forEach((zone,j)=>{
  const idx = [[0,1,2,3,4],[0,3,1,2,4],[2,3,0,1,4]][j][i];
  old.neon[row[j]]=[zone,rows[idx][3],rows[idx][4]];
}));
(async () => {
  const prior=JSON.stringify(old);
  const known=await load(old);
  for(const [f,s,b,name,rgb] of rows){
    assert.deepEqual(mmHqTints([f,s,b]).neon,{front:rgb,side:rgb,back:rgb});
    keys.forEach((k,i)=>{
      const matches=stLightOpts(k).filter(o=>o[1]===name);
      assert.deepEqual(matches,[[[f,s,b][i],name,rgb]]);
    });
  }
  assert.equal(JSON.stringify(old),prior);
  // A deliberately mixed setup must not be forced to one colour.
  assert.deepEqual(mmHqTints([rows[1][0],rows[2][1],rows[3][2]]).neon,
      {front:'1846ff',side:'ff2d95',back:'22ff44'});
  const expected=JSON.stringify(known);
  assert.equal(JSON.stringify(await load(known)),expected);
  for (const other of [{}, {v:11,neon:old.neon}, {v:10,neon:{...old.neon,[rows[3][2]]:['back','Custom','012345']}}]) {
    const saved=JSON.stringify(other);
    assert.equal(JSON.stringify(await load(other)),saved);
  }
})().catch(err => {console.error(err); process.exitCode = 1;});
""")

    def test_bundled_preview_bytes_are_exact_and_optional(self):
        source = (cut('  const MMHQ = ', '  const mmHqLabel =') +
                  cut('  let stPreviewMap =', '  function stPreviewUi(') +
                  cut('  const stColourFiles =', '  let stColourRead ='))
        self.exercise(source, """
const tick = () => new Promise(resolve => setImmediate(resolve));
const esc = s => s, T = esc, mmFitRelabel = () => {};
let status = 200, length = '3', body = new Uint8Array(3), reads = 0, calls = 0;
const fetch = async (url, opts) => {
  calls++;
  if (url.endsWith('opts.json')) return {ok:true,json:async()=>({})};
  assert.equal(opts.redirect,'error');
  return {ok:status===200,headers:{get:()=>length},arrayBuffer:async()=>{reads++;return body.buffer}};
};
let refresh = () => {};
function geRefresh(){refresh()}
(async()=>{
  const read = () => stBundledBytes('sgpreview_map.json',n=>n===3);
  assert.equal((await read()).byteLength,3);
  for (const invalid of [null,'','0','4','-3','3.0','3e0']) {
    length=invalid;
    assert.equal(await read(),null);
  }
  assert.equal(reads,1);
  length='3'; status=404;
  assert.equal(await read(),null);
  assert.equal(reads,1);
  status=200;
  for (const size of [2,4]) {
    body=new Uint8Array(size);
    assert.equal(await read(),null);
  }
  const model=stColourFiles.keys().next().value;
  const name='sgpreview_'+model+'.json';
  MMHQ.cars={[model]:'fixture'};
  MMHQ.files=new Set([name]);
  const loaded=new Promise(done=>{refresh=done});
  assert.equal(mmHqData('fixture'),null);
  await loaded;
  assert(mmHqData('fixture').optCat instanceof Map);
  assert(!MMHQ.colourPack);
  if (globalThis.crypto?.subtle) {
    stRegisterColourPack({model});
    const card=stColourPackUi({model});
    assert(card.includes('data-local-art-clear'));
    assert(!card.includes('data-local-art-file'));
  }
  const n=calls;
  MMHQ.files=new Set();
  await stBundledColours('fixture', MMHQ.data);
  assert.equal(calls,n);
  await tick();
})().catch(err=>{console.error(err);process.exitCode=1;});
""")
    def test_a_replaced_library_cannot_publish_late_metadata(self):
        source = (cut('  const MMHQ = ', '  const mmHqCar =') +
                  cut('  const MM_TYRE_DECAL = ', '  const mmPrTint =') +
                  cut('  const STS = ', '  function stsMine(') +
                  cut('  function stImpLoaded()', '  globalThis.addEventListener'))
        self.exercise(source, """
let stPreviewMap = {old:true}, stPreviewRead = 0, stColourRead = 0;
let stEvidence = {}, stPlateSuggestions = {}, stEvidenceRead = 0;
MMHQ.inspection = "old";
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
  assert.equal(stPreviewMap,null);
  assert.equal(stPreviewRead,1);
  assert.equal(stColourRead,1);
  assert.equal(stEvidenceRead,1);
  assert.equal(stEvidence,null);
  assert.equal(stPlateSuggestions,null);
  assert.equal(MMHQ.inspection,null);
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
        source = cut('  let stPtBasic =', '  function stPt() {') + cut('  function stPt() {', '\n  }\n') + '\n  }\n'
        source += cut('  function stPtMap(', '  function stPaintUi(') + cut('  function stDoorMap(', '  function stDoorUi(')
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

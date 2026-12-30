"""Model-specific HQ gaps and the existing experimental save route. Synthetic data only."""
import shutil
import subprocess
import unittest
from pathlib import Path

from test_garage_upgrades import _make_garage_save
import garage
import featurelib as fl

APP = (Path(__file__).parents[1] / 'ui/app.js').read_text(encoding='utf-8')


def section(start, end):
    i = APP.index(start)
    return APP[i:APP.index(end, i)]


# These fixtures have no donor record. Use the actual 1.69 slot lookup and
# swatch validation helpers. test_addbuild_169 covers the donor API.
BUILD = ("const gaBuild = () => null;\n" +
         section('  const stBuildOf =', '  function gaBuild(') +
         section('  const stBuildCat =', '  function gePicks('))
HEX = next(line for line in APP.splitlines() if line.startswith('  const mmHex =')) + '\n'


FINISH_LAYERS = next(line for line in APP.splitlines() if line.startswith('  const GE_FINISH_LAY =')) + '\n'
GAME = next(line for line in APP.splitlines() if line.startswith('  const stGame =')) + '\n'


class ShopCoverage(unittest.TestCase):

    @unittest.skipUnless(shutil.which('node'), 'requires Node')
    def test_local_controls_require_exact_preview_geometry(self):
        code = section('  function stMappedView(', '  // Ganado Retro Build links')
        subprocess.run(['node', '-e', code + """
const assert=require('node:assert/strict'), T=x=>x, esc=x=>x, gePicks=()=>({steering:'ab123456'});
const model='01020304',car={kind:'model',model,id:'m:'+model};
const MMHQ={cars:{[model]:'host'}, files:new Set(['wheel.glb'])};
const item={label:'Alloy',geometry:{pieces:[{asset:'wheel'}]}};
const slots={steering:{id:'0000000a',options:['ab123456'],hide:[]}};
const stPreviewMap={files:MMHQ.files,data:{cars:{host:{model,slots}},parts:{ab123456:item}}};
const d={catGroup:new Map(),optCat:new Map(),opts:{model:'host'},parts:{asset:'host',partGeometry:{}}};
const ch={a:'host',d,cats:[]}, render=(c=car)=>stLocalPreviews({},c,ch);
assert.match(render(),/ab123456" selected>Alloy/);
assert.match(render(),/Shown only, not written/);
assert.equal(stMappedView('',car,d).parts.partGeometry[10][0xab123456].pieces[0].asset,'wheel');
assert.deepEqual(d.parts.partGeometry,{});
for (const other of [{kind:'car'},{kind:'add'},{model:'deadbeef'},{rz:true}]) assert.equal(render({...car,...other}),'');
d.catGroup.set(10,'native'); assert.equal(render(),''); d.catGroup.clear();
MMHQ.files.clear(); assert.equal(render(),''); MMHQ.files.add('wheel.glb');
MMHQ.files=new Set(MMHQ.files); assert.equal(render(),'');
MMHQ.colourPack={get:()=>({slot:2,words:[7,8],resolve:(_,cat,w,decals)=>decals?.[0]===w})};
ch.cats=[{id:2,label:'Wrap',opts:[7],name:String}];
assert.equal(render(),'');
d.parts.partGeometry[2]={7:{effects:{decals:[7]}},8:{effects:{decals:[8]}}};
assert.match(render(),/data-w="7"/); assert.doesNotMatch(render(),/data-w="8"/);
assert.equal(render({...car,kind:'car'}),'');
"""], check=True)

    @unittest.skipUnless(shutil.which('node'), 'requires Node')
    def test_carbon_rs_native_highlights_and_donor_refresh(self):
        highlights = section('    // Carbon RS has three independent factory highlights',
                             "    // EXPCODES' FORK: PRINTS: the tyre decals")
        signature = section("      lsig: words.join", "};").split("lsig: ", 1)[1]
        code = """
const assert = require('node:assert/strict');
function plan(change = () => {}) {
  const rim = 0x2c457512, black = ['617dbd98', '5d8c1f93', '7164e020'];
  const v = {key:'bike', where:'garage', modEdit:true, recordSpec:'c71540cc',
    mods:{slots:{rims:{part:'2c457512'}}, words:black.slice()},
    factoryOptions:{'4fdcec19':['19cfdf2a',black[0]], dd63a61f:[black[1],'b2b1171c'],
                    '37f76518':['04a1fd8d',black[2]]}};
  const car = {kind:'car', model:'00abb0c0', v}, a = 'carbonrs', file = 'f';
  const d = {optCat:new Map()}, words = black.map(w => parseInt(w,16));
  const pieces = ['lf','rf','lr','rr'].map(c => ({rim:c, mount:'wheel_'+c, rimWord:rim}));
  const look = {rim, specs:{P:'040404'}, colours:{1:'444444'}, prKey:'print'};
  const kept = {}, edits = {}, gaDraft = () => ({}), geSwaps = () => ({});
  const mmKept = () => ({bike:kept}), pmStore = () => edits;
  const merged = [{w:7, drawn:true}];
  change({car, words, pieces, d, look, edits, kept, merged});
  for (const w of words) merged.push({w, from:'8777ee43', drawn:false});
  const saved = structuredClone(v), ordered = words.slice();
  HIGHLIGHTS
  assert.deepEqual(v, saved);
  assert.deepEqual(words, ordered);
  assert.deepEqual(look.colours, {1:'444444'});
  return {specs:look.specs, borrowed:merged.map(m=>m.w), key:SIGNATURE};
}
const base = plan();
assert.deepEqual(base.specs, {P:'040404', 1:'0d0d0d', 2:'0d0d0d', 3:'0d0d0d'});
assert.deepEqual(base.borrowed, [7]);
const red = plan(x => x.words.splice(0,3,0x04a1fd8d,0x19cfdf2a,0xb2b1171c));
assert.deepEqual(red.specs, {P:'040404', 1:'690000', 2:'690000', 3:'690000'});
for (const edit of [x=>x.kept['7164e020']='8777ee43',
                    x=>x.edits.part={from:'8777ee43',put:['7164e020']},
                    x=>x.d.optCat.set(0x7164e020, 0x37f76518),
                    x=>x.car.v.mods.words.push('04a1fd8d'),
                    x=>delete x.car.v.factoryOptions['37f76518']]) {
  const next = plan(edit);
  assert.deepEqual(next.borrowed, [7,0x7164e020]);
  assert.deepEqual(next.specs, {P:'040404',1:'0d0d0d',2:'0d0d0d'});
  assert.notEqual(next.key, base.key);
}
for (const edit of [x=>x.look.rimR=42, x=>x.car.v.recordSpec='99999999', x=>x.car.rz=[],
                    x=>x.car.v.mods.slots.rims.part=null, x=>x.pieces[0].from='alt',
                    x=>x.pieces[1]=x.pieces[0], x=>x.pieces.pop()]) {
  const next = plan(edit);
  assert.deepEqual(next.specs, {P:'040404'});
  assert.equal(next.borrowed.length,4);
}
assert.deepEqual(plan(), base);
"""
        subprocess.run(['node', '-e', code.replace('HIGHLIGHTS', highlights).replace('SIGNATURE', signature)],
                       check=True, timeout=30)

    @unittest.skipUnless(shutil.which('node'), 'requires Node')
    def test_hq_placement_change_rebuilds_the_same_mesh(self):
        placement = section("      sig: pieces.map(", " + '|h:'").split("sig: ", 1)[1]
        mount = section("    GE.hqNow = !!(hq && !lookOn", "    const src = geSource(car);")
        code = """
const assert = require('node:assert/strict');
const signature = pieces => SIGNATURE;
const label = {}, main = {querySelector(q){assert.equal(q,'[data-st-paint-layers]');return label}};
const stPaintCoverage = car => 'mapped '+car.id;
function route(GE, car, hq, lookOn, m3dQuality, geLoad, cargo=null, stOn=true, ST={}) {
MOUNT
}
const base = [1,0,0,0, 0,1,0,0, 0,0,1,0, 0.427103,1.02347,-2.262245,1];
const piece = {asset:'part_4e00b09fd0f2f36f_fc4177fbede4', mount:'bodyshell', matrix:base};
const build = (matrix, lsig) => ({sig:signature([{...piece, matrix}]), lsig, look:{}});
const first = build(base, '1fb286ba');
const moved = base.slice();
moved[12] = -0.427103;
const next = build(moved, 'b92e39af');
function action(a,b) {
  const car = {id:'sample'}, calls = [];
  const GE = {key:car.id+'|hq:'+a.sig+'|web', lsig:a.lsig, busy:false,
              viewer:{mmRelook(){calls.push('relook')}}};
  route(GE, car, b, false, ()=>'web', (c, src)=>{assert.equal(src.hq,b); calls.push('load')});
  return calls;
}
for (const [hqFailure, look] of [[true,false],[false,true]]) {
  const GE={hqFailure}, cargo={hidden:true};
  route(GE,{id:'sample'},first,look,()=>'web',()=>assert.fail('unavailable assembly loaded'),cargo);
  assert.equal(GE.hqNow,false);
  assert.equal(cargo.hidden,true);
}
assert.deepEqual(action(first, next), ['load']);
assert.deepEqual(action(next, first), ['load']);
assert.deepEqual(action(first, build([...base], first.lsig)), []);
assert.deepEqual(action(first, build([...base], 'other-paint')), ['relook']);
assert.equal(label.textContent,'mapped sample');
// A cutaway is offered only for the already loaded, inspected assembly.
function offered(plan, {busy=false, hover=false, studio=true, covered=true}={}) {
  const cargo={hidden:true}, car={id:'sample',model:'50a8bee2'};
  const GE={key:car.id+'|hq:'+first.sig+'|web',lsig:first.lsig,busy,
            viewer:{mmCargoSurface(m){assert.equal(m,car.model);return covered}}};
  route(GE,car,plan,false,()=>'web',()=>{},cargo,studio,{pv:hover});
  return !cargo.hidden;
}
assert.equal(offered(first),true);
assert.equal(offered(next),false);
for (const opts of [{busy:true},{hover:true},{studio:false},{covered:false}])
  assert.equal(offered(first,opts),false);
const rotated = base.slice();
rotated[0] = rotated[10] = -1;
assert.deepEqual(action(first, build(rotated, first.lsig)), ['load']);
assert.deepEqual(action(first, build(null, first.lsig)), ['load']);
""".replace("SIGNATURE", placement).replace("MOUNT", mount)
        subprocess.run(['node', '-'], input=code, text=True, check=True)

    def test_quick_upgrades_respect_record_only_parts(self):
        for uid, other in [('transmission', 0x31ca7ef5), ('transmission', 0xfb581211),
                           ('turbo', 0x86f0059d), ('turbo', 0xa543027c), ('nitrous', 0x1b6f6504)]:
            target = garage.UPGRADES[uid]['word']
            for words in [(other,), (other, target), (target, other), (target, target)]:
                with self.subTest(uid=uid, words=words):
                    b = _make_garage_save([dict(model='dominator', spot=0, key=0x5001, words=words)])
                    car, = garage.read(b)['vehicles']
                    self.assertIn(uid, car['upgrades']['blocked'])
                    self.assertNotIn(uid, car['upgrades']['canAdd'])
                    self.assertNotIn(uid, car['upgrades']['installed'])
                    with self.assertRaisesRegex(fl.FeatureError, 'slot_in_use'):
                        garage.apply(b, {'upgrades': [{'key': '00005001', 'add': [uid]}]})

    def test_quick_upgrade_rechecks_transmission_after_studio_edit(self):
        b = _make_garage_save([dict(model='dominator', spot=0, key=0x5001, words=(0x11111111,))])
        upgrade = {'upgrades': [{'key': '00005001', 'add': ['transmission']}]}
        swap = {'experimental': True, 'mmSwaps': [{'key': '00005001', 'put': ['31ca7ef5'], 'drop': []}]}
        edited, _ = garage.apply(b, swap)
        self.assertIn('transmission', garage.read(edited)['vehicles'][0]['upgrades']['blocked'])
        with self.assertRaisesRegex(fl.FeatureError, 'slot_in_use'):
            garage.apply(b, {**swap, **upgrade})
        added, _ = garage.apply(b, upgrade)
        self.assertIn('transmission', garage.read(added)['vehicles'][0]['upgrades']['installed'])
        self.assertEqual(garage.apply(added, upgrade), (added, []))

    @unittest.skipUnless(shutil.which('node'), 'requires Node')
    def test_render_shop_rows_and_gates(self):
        vehicles = section('  function stVehicleIds()', '  function stAllCars(X)')
        strip = section('  function stStrip(html, refresh)', '  function stEmergencyCount(')
        strip += section('  function stToast()', '  function stSay(')
        code = vehicles + strip + section('  const GE_GROUPS =', '  // 1.57.0 PAINT FINISH') + section(
            '  const ST_GROUPS_HQ =', '  function stInfoHq(') + section(
            '  function stShopExtras(', '  // EXPCODES\' FORK: IMPORT 3D MODELS. A folder')
        code += section('  const ST_PLATE_DESIGN =', '  // EXPCODES\' FORK: TYRE WALL AND TREAD PICTURES')
        code += section('  function stPlateThumb(', '  // the car, the detail, the look, and each mod slot')
        code += section('  function stShopFacts(', '  // CONDITION (garage.py')
        subprocess.run(['node'], input=code + """
const assert = require('node:assert/strict');
const document={documentElement:{dataset:{}}};
const S={ga:{ge:{paint:{}}}}, GE={}, ST={cat:'plate',hist:[],fut:[],q:'',help:false};
const ST_CATS_HQ=[['plate','Plate','tag']], ST_HID='hidden', ST_GORDER=[], PM_BADGE='';
const empty=()=>'', T=String, esc=String, ic=empty, stViewTab=empty, stImpAsk=empty, riskTag=empty;
const nf=new Intl.NumberFormat('en'), dirty=()=>false, stCountHq=()=>0, pmGarage=()=>({}), geSource=()=>({});
const stLightSlotKind=k=>k==='light_tint_front', geSlotLabel=x=>x.label;
const gePlate=()=>({img:'art/plates/333e05a7.webp',name:'Oranges'}),mmHqSrc=()=>true;
const sl={hash:'12345678',slot:'plate_front_rear',label:'Design',options:['1234abcd'],nullable:true};
const slots=[sl], cat={id:0x12345678}, categories=[], model={cats:[],d:{opts:{categories}}};
const info={slots,changed:()=>false,cur:()=>null,name:()=> 'Factory',now:()=>null};
const stInfo=()=>info,stCarData=()=>null,stStandardLists=()=>[],stCatOf=stCatOfHq,stSlotGroup=stSlotGroupHq;
const ST_GROUPS=ST_GROUPS_HQ,stSlotText=geSlotLabel;
const stInfoHq=()=>info,stChModel=()=>model,pmWrites=()=>false,geOptions=()=>[{p:'1234abcd',name:'Blue'}];
const stNoWrite=()=> 'Read only',ERR={save_mod_slot_locked:'Locked'},gaExpOn=()=>experimental;
let experimental=false;
const car={id:'a',kind:'car',v:{modEdit:true,mods:{slots:{}}}};
const render=()=>stEditorHq({file:'synthetic'},[],{},car,{merged:[],pieces:[],missing:[]});
const gaStatsCtl=(file,vehicle)=>{
  assert.equal(file,'synthetic');
  assert.equal(vehicle,car.v);
  return 'Live vehicle stats';
};
assert.doesNotMatch(render(),/z-st-facts|Live vehicle stats/);
document.documentElement.dataset.design='zema';
const shop=render();
assert.match(shop,/class="z-st-facts"/);
assert.match(shop,/Live vehicle stats/);
assert.match(shop,/data-act="st-open" data-slot="plate_front_rear"/);
delete document.documentElement.dataset.design;
assert.match(render(),/data-act="st-open" data-slot="plate_front_rear"/);
categories.push(cat);assert.doesNotMatch(render(),/data-act="st-open"/);categories.pop();
assert.deepEqual(stShopExtras(null,slots),[]);
assert.deepEqual(stShopExtras(model,['light_tint_front','tyres_sidewall_sticker'].map(slot=>({...sl,slot}))),[]);
ST.slot=sl.slot;
assert.match(render(),/art\\/plates\\/333e05a7\\.webp/);
assert.match(render(),/No 3D yet/);
model.d.parts={partGeometry:{[ST_PLATE_DESIGN]:{[0x1234abcd]:{pieces:[{asset:'present'}]}}}};
assert.doesNotMatch(render(),/No 3D yet/);
const disabled=/data-p="1234abcd" disabled/;
assert.match(render(),disabled);experimental=true;assert.doesNotMatch(render(),disabled);
car.v.mods.slots[sl.slot]={locked:true};assert.match(render(),disabled);
car.model='11cbc051';assert.match(render(),/intersect the bumper/);
car.model='3a196cea';assert.doesNotMatch(render(),/intersect the bumper/);
ST.q='1234ab';assert.match(render(),/data-p="1234abcd"/);
ST.q='unknown';assert.doesNotMatch(render(),/data-p="1234abcd"/);
ST.q='blue';assert.match(render(),/data-p="1234abcd"/);
""", text=True, check=True)

    def test_plate_design_preserves_street_record(self):
        b = _make_garage_save([dict(model='feroci', spot=0, key=0x5001, street=True)])
        def record(data):
            cars = fl.payload(fl.Save(data).text(garage.SEC_VEH), garage.SEC_VEH)
            return bytes(cars[garage.K_RECORDS][0][garage.K_REC_BYTES]['$data'])
        before = record(b)
        for word in ('8b99f1d5', '00e620dc', '8b99f1d5', None):
            req = {'mods': [{'key': '00005001', 'set': {'plate_front_rear': word}}], 'experimental': True}
            b, _ = garage.apply(b, req)
            self.assertEqual(record(b), garage.record_add_words(before, [int(word, 16)])[0] if word else before)
            self.assertEqual(garage.apply(b, req)[0], b)
            self.assertEqual(garage.read(b)['vehicles'][0]['mods']['slots']['plate_front_rear']['part'], word)

    @unittest.skipUnless(shutil.which('node'), 'requires Node')
    def test_plate_art_preserves_design_words_and_missing_geometry(self):
        code = section('  function stPlateThumb(', '  // the car, the detail, the look, and each mod slot')
        code += section('  const ST_PLATE_DESIGN =', '  // EXPCODES\' FORK: TYRE WALL AND TREAD PICTURES')
        subprocess.run(['node'], input=code + r"""
const assert = require('node:assert/strict');
const esc = v => String(v).replaceAll('"','&quot;'), T = x => x;
const mmHqSrc = x => x === 'present', seen = [];
const gePlate = (f, id) => {
  seen.push(id);
  if (id === '6acced78') return null;
  if (id === 'ffeeaabb') return {img:'../sample.webp'};
  return {img:'art/plates/086a2bea.webp',name:'Protect "Waters"'};
};
const image = stPlateThumb('f', 0x1c4f25a0);
assert.match(image,/src="art\/plates\/086a2bea\.webp"/);
assert.match(image,/Protect &quot;Waters&quot;/);
assert.equal(stPlateThumb('f','4fc63242'), image);
assert.deepEqual(seen,['1c4f25a0','4fc63242']);
for (const w of [null, '', 'not-a-word', '6acced78', 'ffeeaabb']) assert.equal(stPlateThumb('f',w),'');
const plate=0xa239ac32, other=0x6132676b;
assert.equal(mmHqLack([],other),0);
assert.equal(mmHqLack([{asset:'present'}],other),0);
assert.equal(mmHqLack(undefined,plate),2);
assert.equal(mmHqLack([{asset:'absent'}],plate),2);
assert.equal(mmHqLack([{asset:'present'},{asset:'absent'}],plate),1);
assert.equal(mmHqLack([{asset:'present'}],plate),0);
assert.match(mmHqLackTag(mmHqLack([],plate)),/No 3D yet/);
""", text=True, check=True)

    @unittest.skipUnless(shutil.which('node'), 'requires Node')
    def test_local_livery_pack_is_optional_and_cannot_replace_stock_or_donor_art(self):
        reader = section('  // A local preview pack supplies pixels only.', '  // the studio reads the new files:')
        menu = section('  const ST_PLATE_DESIGN =', '  // EXPCODES\' FORK: TYRE WALL AND TREAD PICTURES')
        viewer = (Path(__file__).parents[1] / 'ui/viewer3d.js').read_text(encoding='utf-8')
        start = viewer.index('  mmApplyLook(')
        method = viewer[start:viewer.index('\n  }', start)+4]
        subprocess.run(['node'], input=r"""
const assert = require('node:assert/strict');
const events={}, document={addEventListener:(type,fn)=>{events[type]=fn}};
const T=String,esc=String,mmHqSrc=()=>null, model='8a7c7ac3',cat=0x46268fee;
const MMHQ={files:new Set(),cars:{[model]:'ragno'},data:{}};
const geCar=()=>({kind:'model',model});
let refresh=0; const geRefresh=()=>refresh++;
""" + reader + menu + '\nconst show={' + method + '};' + r"""
const group='livery.liveries.body_livery',asset='missing.webp',x={asset,layout:[3,1,1,0,0,0,[0]],group};
const status=(car,word)=>mmHqOptionLack({effects:{decals:[x]}},cat,group,car,word);
assert.equal(status(geCar(),1),2);
const url='data:image/png;base64,AAAA';
const pack={resolve:(car,slot,w)=>car?.model===model&&slot===cat&&w===1&&!MMHQ.files.has(asset)?{asset,url}:null};
pack.has=id=>id===model;
MMHQ.colourPack=pack;
assert.equal(status(geCar(),1),3);assert.equal(status(geCar(),2),2);
assert.equal(status(null,1),2);assert.equal(status({model:'other'},1),2);
MMHQ.files.add(asset);assert.equal(status(geCar(),1),0);
const dropped=[];
const THREE={TextureLoader:class{load(src){return {src,userData:{},dispose(){dropped.push(src)}}}}};
Object.assign(show,{vehicle:{root:{traverse(){}}},mmTints(){},mmSurf(){},mmPrints(){},render(){}});
function apply(item,localArt) {
  show.mmApplyLook({decals:item?[item]:[],localArt,colours:{}},false);
  return show.mmDecTex;
}
const local={asset,url};
const texture=apply(x,local);assert.equal(texture.src,url);assert.equal(texture,apply(x,local));
assert.equal(apply(x).src,'mm-hq/'+asset);assert.deepEqual(dropped,[url]);
assert.equal(apply({...x,from:'other'},local).src,'mm-hq/'+asset);
assert.equal(apply(x,{asset:'other.webp',url}).src,'mm-hq/'+asset);
assert.equal(apply(x,{asset,url:'https://invalid.invalid/'}).src,'mm-hq/'+asset);
assert.equal(apply(null,local),null);
const pattern={...x,group:'livery.liveries.patterns'};
const localPattern={asset,url,pattern:true};
assert.equal(apply(pattern,localPattern).src,url);
assert.equal(apply(x,localPattern).src,'mm-hq/'+asset);
assert.equal(apply(pattern,local).src,'mm-hq/'+asset);
assert.equal(apply({...pattern,from:'donor'},localPattern).src,'mm-hq/'+asset);
assert.equal(apply(null,localPattern),null);
(async()=>{
  assert.equal(await stReadColourPack(new Uint8Array([1,2,3])),null);
  assert(stColourPackUi({model:'78529595'}).includes('data-local-art-file'));
  for (const id of ['fefd644f','68a5d1ef']) assert(stColourPackUi({model:id}).includes('data-local-art-file'));
  assert.equal(stColourPackUi({model:'ba5334ac'}),'');
  let fileReads=0;
  const label={},input={matches:()=>true,files:[{size:1024*1024+1,arrayBuffer:()=>fileReads++}],closest:()=>({isConnected:true,querySelector:()=>label})};
  input.files[0].size=4654124;
  await events.change({target:input});
  assert.equal(fileReads,0);
  assert(label.textContent);
  label.textContent='';
  input.files[0].size=1024*1024+1;
  await events.change({target:input});
  assert(label.textContent);assert.equal(MMHQ.colourPack,pack);
  events.click({target:{closest:()=>true}});assert.equal(MMHQ.colourPack,null);assert.equal(refresh,1);
})().catch(err=>{console.error(err);process.exitCode=1});
""", text=True, check=True)

    @unittest.skipUnless(shutil.which('node'), 'requires Node')
    def test_body_livery_availability_tracks_the_selected_layers_and_pieces(self):
        code = section('  const ST_PLATE_DESIGN =', '  // EXPCODES\' FORK: TYRE WALL AND TREAD PICTURES')
        subprocess.run(['node'], input=code + r"""
const assert = require('node:assert/strict');
const MMHQ={files:new Set(['stripe.webp','base.glb'])};
const T=String,esc=String,mmHqSrc=a=>MMHQ.files.has(a+'.glb');
const group='livery.liveries.body_livery',id=0x46268fee;
const dec=asset=>({asset,layout:[3,1,1,0,0,0,[0,1]]});
const entry=(...names)=>({effects:{decals:names.map(dec)}});
const status=e=>mmHqOptionLack(e,id,group);
const present=entry('stripe.webp'), absent=entry('variant.webp');
assert.equal(status(present),0);
assert.equal(status(absent),2);
assert.match(mmHqLackTag(status(absent)),/No 3D yet/);
assert.equal(status(entry('stripe.webp','variant.webp')),1);
assert.equal(status(entry('absent.webp','variant.webp')),2);
assert.equal(status({...absent,pieces:[{asset:'base'}]}),1);
assert.equal(status({...present,pieces:[{asset:'missing'}]}),1);
assert.equal(status({effects:{decals:[{asset:'stripe.webp'}]}}),2);
assert.equal(status(undefined),0);
assert.equal(mmHqOptionLack(absent,id,'livery.liveries.patterns'),0);
MMHQ.files.add('variant.webp');
assert.equal(status(absent),0);
MMHQ.files.delete('stripe.webp');
assert.equal(status(present),2);
assert.equal(status(absent),0);
""", text=True, check=True)

    @unittest.skipUnless(shutil.which('node'), 'requires Node')
    def test_body_livery_excludes_lamp_materials_only(self):
        src = (Path(__file__).parents[1] / 'ui/viewer3d.js').read_text(encoding='utf-8')
        start = src.index('    const skipBodyArt =')
        rule = src[start:src.index(';', start)+1]
        subprocess.run(['node'], input=r"""
const assert=require('node:assert/strict'), matName=m=>m.name;
let dec={group:'livery.liveries.body_livery'};
""" + rule + r"""
for(const name of ['lamp_lens','light_head','light_indicator','light_tail']){
  assert.equal(skipBodyArt({name}),true,name);
}
for(const name of ['paint_P#paint','other','light_head_trim','grille']){
  assert.equal(skipBodyArt({name}),false,name);
}
dec={group:'livery.liveries.patterns'};
assert.equal(skipBodyArt({name:'light_tail'}),false);
dec=undefined;
assert.equal(skipBodyArt({name:'light_tail'}),false);
""", text=True, check=True)

    @unittest.skipUnless(shutil.which('node'), 'requires Node')
    def test_handling_preset_and_list_share_pending_removal_rule(self):
        code = section('  function stHmvList(', '  // BACK TO FACTORY:')
        code += section('  function stBuiltinUi(', '  // a snapshot of what the studio can change')
        subprocess.run(['node'], input=code + r"""
const assert=require('node:assert/strict');
const w='ae9699a7', p={hand:'steer',word:w,name:'Tight turning',what:'Steering'};
const stBuiltin=()=>[p],HD={d:{kinds:{steer:{cat:'12345678',words:[w]}},words:{[w]:['steer','1004eda4','Steering angle']}}};
const ST={hmv:'steer',q:''},ST_HMV={steer:'Steering'},ST_HMV_WHAT={},stEvidence=null;
const PM_BADGE='',MM_X_OFF='off',T=x=>x,esc=String,nf=new Intl.NumberFormat('en'),ic=()=>'',riskTag=()=>'',stCarName=()=>'Donor';
const s={file:'f'}, car={kind:'car'};
let writable,enabled,now;
const pmWrites=()=>writable,mmX=()=>enabled,stHmvNow=()=>now;
for(writable of [true,false])for(enabled of [true,false]){
  for(now of [null,{w,pending:true},{w,pending:false},{w:'01020304',pending:true}]){
    const same=now?.w===w, can=writable && (same ? now.pending : enabled);
    for(const html of [stHmvList(s,car,{}),stBuiltinUi(s,car,true,{})]){
      const matches=html.match(/<button[^>]*data-act="st-hmv-pick"[^>]*>/g);
      assert.equal(matches.length,1);
      const b=matches[0];
      assert.equal(b.includes(' disabled'),!can);
      assert.equal(b.includes(' is-on'),same);
      assert(b.includes('data-k="steer"') && b.includes('data-w="'+w+'"'));
    }
  }
}
""", text=True, check=True)

    def test_hidden_coats(self):
        catalog = garage._finish_catalogue()
        self.assertEqual(len(catalog['hidden']), 12)
        self.assertEqual(len(catalog['layers']), 39)
        self.assertEqual(catalog['aliases'], {'204510ce': '6bf3ff46'})
        initial = '6bf3ff46'
        words = (0x12345678, *[int(w, 16) for w in catalog['layers'][initial]], 0x87654321)
        source = _make_garage_save([dict(model='dominator', spot=0, key=0x5001, street=True, words=words)])

        def apply(data, item, experimental=True):
            return garage.apply(data, {'experimental': experimental, 'finishes': [
                {'key': '00005001', 'finish': item}]})[0]

        for row in catalog['hidden']:
            item = row['item']
            with self.subTest(item=item):
                with self.assertRaisesRegex(fl.FeatureError, 'experimental_only'):
                    apply(source, item, False)
                out = apply(source, item)
                self.assertEqual(garage.read(out)['vehicles'][0]['paintFinish']['item'], item)
                self.assertEqual(apply(out, item), out)
                restored = apply(out, initial)
                self.assertEqual(garage.read(restored)['vehicles'][0]['paintFinish']['item'], initial)

    @unittest.skipUnless(shutil.which('node'), 'requires Node')
    def test_coat_history_and_layer_conflicts(self):
        import json
        code = section('  const GE_FINISH_NOTE', '  // FORCE override (garage.py MODS FORCE')
        code += section('  const stBpSnap =', '  const stSame =')
        code += section('  function stSnapHq(', '  function stActHq(')
        code += section('  function geAct(b)', '  function geSelect(')
        code += 'const catalog = ' + json.dumps(garage._finish_catalogue()) + ';'
        subprocess.run(['node'], input=code + """
const assert=require('node:assert/strict'), ST={on:true,hqWay:true,hist:[],fut:[]};
const main={querySelector:()=>null};
const S={slot:'test',garage:{test:{paintFinishes:catalog}},ga:{ge:{look:{}}}}, GE={};
const g={add:{},mods:{},mm:{},finish:{},bulletproof:{}},s={file:'test'};
const slotOf=()=>s,gaDraft=()=>g,gaTidy=()=>{},gaRender=()=>{},esc=String,ic=()=>'',T=String;
let enabled=false;
const car={kind:'car',v:{key:'k',paintFinish:{item:'6bf3ff46',edit:true}}},geCar=()=>car,gaExpOn=()=>enabled;
const pick=item=>geAct({dataset:{act:'ge-finish',item}});
const hidden=catalog.hidden[0].item;
pick(hidden);assert.equal(ST.hist.length,0);enabled=true;
pick('204510ce');pick('ffffffff');assert.equal(ST.hist.length,0);
g.mm.k={'mg:lt:pPf':{part:'ab'}};pick(hidden);assert.equal(ST.hist.length,0);
delete g.mm.k;pick(hidden);pick(hidden);assert.equal(ST.hist.length,1);
assert.equal(g.finish.k,hidden);assert.match(geFinishUi('test',car,true),/Hidden finishes/);
const current=stSnapHq('test');stRestoreHq(ST.hist.pop());assert.deepEqual(g.finish,{});
stRestoreHq(current);assert.equal(g.finish.k,hidden);pick('6bf3ff46');assert.deepEqual(g.finish,{});
car.v.paintFinish.item=null;pick(hidden);assert.match(geFinishUi("test",car,true),/Restore saved layers/);
enabled=false;pick("reset");assert.deepEqual(g.finish,{});const n=ST.hist.length;pick("reset");assert.equal(ST.hist.length,n);
""", text=True, check=True)

    @unittest.skipUnless(shutil.which('node'), 'requires Node')
    def test_base_aero_words(self):
        import json
        b = _make_garage_save([dict(model='vigero3', spot=0, key=0x5001, street=True,
                                     words=(0x11111111, 0x22222222, 0x639948d7))])
        v = garage.read(b)['vehicles'][0]
        self.assertEqual(v['recordSpec'], '65c7ab7d')
        code = section('  function stAeroState(', '  function stShopExtras(')
        code += section('  function mmFlat(', '  // EXPCODES\' FORK: an added car')
        code += 'const v = ' + json.dumps(v) + ';'
        out = subprocess.check_output(['node'], input=code + """
const assert=require('node:assert/strict'), car={kind:'car',model:v.model,v};
const store={},pmStore=()=>store,pmDropEmpty=()=>{},gaTidy=()=>{},T=String,esc=String;
let enabled=false;
const gaExpOn=()=>enabled,pick=w=>stAeroPick('f',car,w);
assert(!pick('1c328111')); enabled=true;
assert(!pick('ffffffff'));assert(!pick('3f43d9b5'));
for (const other of [{...car,model:'33f2dea5'},{...car,v:{...v,recordSpec:'00000000'}}]) {
 assert.equal(stAeroState('f',other),null);
 assert.equal(stAeroPick('f',other,'7fb9c81e'),false);
 assert.deepEqual(store,{});
}
v.mods.words.push('dad3b74a');assert(!pick('1c328111'));v.mods.words.pop();
store.other={put:['2ea025ec']};assert(!pick('1c328111'));delete store.other;
assert.match(stAeroUi('f',car),/1c328111/);
const edits=[];
for(const w of ['1c328111','2ea025ec','7fb9c81e']){
 assert(pick(w));assert(!pick(w));const edit=mmFlat(store);
 assert.deepEqual(edit,{put:[w],drop:['639948d7']});edits.push({key:v.key,...edit});
}
enabled=false;assert(pick(''));assert.deepEqual(store,{});console.log(JSON.stringify(edits));
""", text=True)
        for edit in json.loads(out):
            request = {'mmSwaps': [edit], 'experimental': True}
            after = garage.apply(b, request)[0]
            self.assertEqual(garage.apply(after, request)[0], after)
            self.assertCountEqual(garage.read(after)['vehicles'][0]['mods']['words'],
                                  ['11111111', '22222222', *edit['put']])

    @unittest.skipUnless(shutil.which('node'), 'requires Node')
    def test_livery_loading_and_library_switch(self):
        code = section('  const STL =', '  function stMgMineHq(')
        subprocess.run(['node'], input=code + """
const assert=require('node:assert/strict'), car={model:'abc'},geCar=()=>car;
const MM_PR_AIR='aircraft_prints.json', MMHQ={files:new Set([MM_PR_AIR,'a','airprint_b'])};
const STS={cars:[],liv:[['a',0,0,[0,1,2,'A'],[]]],livz:[]},stsLoad=()=>true;
const PM_BADGE='',esc=String,T=String,stChTxt=String,geRefresh=()=>{},mmPrTint=()=>null;
const mmGlPresets=()=>[{id:'gl_11',slots:{livery:'11'},name:'air'}],MMPR={a:{state:'wait'}};
const mmPrData=()=>MMPR.a.state==='wait'?null:{liveries:{17:{prints:[{img:'b',imgState:'decoded',ch:1,tint:[],sx:1,sy:1}]}}};
const pending=[],GE={viewer:{vehicle:{root:{}},mmLiveryCover:items=>new Promise(resolve=>pending.push({items,resolve}))}};
const render=()=>stLivUi({},car,{},{});
(async()=>{
 render();assert.equal(pending.length,0);
 MMPR.a.state='ok';render();assert.equal(pending[0].items.length,2);
 MMHQ.files=new Set(MMHQ.files);render();assert.equal(pending.length,2);
 pending[0].resolve({stale:true});await new Promise(setImmediate);render();
 assert.equal(pending.length,2);assert.equal(STL.by.size,0);
 pending[1].resolve({current:true});await new Promise(setImmediate);
 assert.equal(STL.by.get(car.model).current,true);
})().catch(e=>{console.error(e);process.exitCode=1});
""", text=True, check=True)

    @unittest.skipUnless(shutil.which('node'), 'requires Node')
    def test_selected_kit_references_are_read_only(self):
        code = HEX + section('  function stKitLinksUi(', '  function stShopExtras(')
        subprocess.run(['node'], input=code + """
const assert=require('node:assert/strict'),T=String,esc=x=>String(x).replaceAll('<','&lt;');
let stEvidence=null;
const M={words:[123,44],cats:[{id:7,cur:123,name:()=>'<kit>'}],
 d:{parts:{labels:{44:'<unsafe>'},partGeometry:{7:{123:{parts:{8:44,9:55}}}}}}};
const before=JSON.stringify(M);
assert.equal(stKitLinksUi(null),'');
const html=stKitLinksUi(M);
assert(html.includes('1/2')&&html.includes('Reference only')&&html.includes('In selection'));
assert(!/data-act=|<unsafe>|<kit>/.test(html));
stEvidence={labels:{'0000000900000037':'Local label'}};
assert(stKitLinksUi(M).includes('Local label'));
const sample={...M,d:JSON.parse(JSON.stringify(M.d))};
sample.d.parts.partGeometry[9]={55:{effects:{lightOption:'neon_side'}}};
const game={neon:{55:['side','<name>','22ff44']}};
const note=stKitLinksUi(sample,game,{neon:{side:'ff7300'}});
assert.match(note,/Shared list/);
assert.match(note,/#22FF44/);
assert.match(note,/#FF7300/);
assert.doesNotMatch(note,/data-act=|<name>/);
assert.match(stKitLinksUi(sample,game),/No override/);
assert.doesNotMatch(stKitLinksUi(sample,{neon:{55:['side','x',';bad']}}),/;bad|Shared list/);
const rim=0x37f76518, kit=0x9bbfb64c;
const surface={specular:{3:{high_spec:'4e4c4a'}}};
const ref={words:[123],cats:[{id:kit,cur:123,name:()=>'Sample'}],
 d:{optCat:new Map(),parts:{partGeometry:{[kit]:{123:{parts:{[rim]:55}}},[rim]:{55:{effects:{wheelSurface:surface}}}}}}};
const panel=stKitLinksUi(ref,null,null,{3:'383532'});
assert(panel.includes('Kit rim highlight')&&panel.includes('#4E4C4A')&&panel.includes('Preview rim colour')&&panel.includes('#383532'));
assert(panel.includes('Reference only')&&!panel.includes('data-act='));
assert(!stKitLinksUi(ref,null,null,{3:'bad'}).includes('Preview rim colour'));
ref.words.push(55);assert(!stKitLinksUi(ref).includes('Kit rim highlight'));ref.words.pop();
surface.specular[3].high_spec=';bad';
assert(!stKitLinksUi(ref).includes(';bad'));
const axle={axle:'both',property:'radius',value:-0.025};
const wheelGame={fit:{55:[['both','radius',-0.025,1]]}};
const linked=ref.d.parts.partGeometry[rim][55].effects;
linked.wheels=[axle];
const renderWheel=()=>stKitLinksUi(ref,wheelGame,null,null,()=>'<Tyre radius> −2.5 cm');
assert(renderWheel().includes('&lt;Tyre radius> −2.5 cm'));
assert(!/data-act=|<Tyre radius>/.test(renderWheel()));
ref.words.push(55);assert(!renderWheel().includes('−2.5 cm'));ref.words.pop();
ref.d.optCat.set(55,rim);assert(!renderWheel().includes('−2.5 cm'));ref.d.optCat.clear();
wheelGame.fit[55][0][2]=-0.02;assert(!renderWheel().includes('−2.5 cm'));
wheelGame.fit[55]=[null];assert(!renderWheel().includes('−2.5 cm'));

assert.equal(JSON.stringify(M),before);
""", text=True, check=True)

    @unittest.skipUnless(shutil.which('node'), 'requires Node')
    def test_no_shop_inspection_preserves_write_gate(self):
        import json
        b = _make_garage_save([dict(model='marquis', spot=0, key=0x5001, street=True,
                                     words=(0x11111111, 0x7de3d86b))])
        v = garage.read(b)['vehicles'][0]
        self.assertFalse(v['modEdit'])
        self.assertIsNone(v['mods'])
        self.assertIn('7de3d86b', v['inspectionWords'])
        with self.assertRaises(fl.FeatureError):
            garage.apply(b, {'experimental': True, 'mmSwaps': [
                {'key': v['key'], 'put': ['d2f8d178'], 'drop': ['7de3d86b']}]})
        code = section('  function stInfo(', '  // how many slots of a car')
        subprocess.run(['node'], input=code + 'const v=' + json.dumps(v) + ';' + """
const assert=require('node:assert/strict'), car={kind:'car',v,model:v.model};
const sl={extra:true,slot:'1a98695d',options:['7de3d86b']};
const geSlots=()=>[],geSwaps=()=>({}),gePicks=()=>({}),stCh=()=>null,geOptions=()=>[];
const stName=()=>null,stCarData=()=>({o:{[sl.slot]:sl.options}});
const info=stInfo({file:'fixture'},car);
assert.equal(info.now(sl),'7de3d86b');assert(!info.changed(sl));
assert.equal(info.name(sl,info.cur(sl)),'#7de3d86b');
assert.equal(info.now({...sl,options:['11111112']}),null);
""", text=True, check=True)

    @unittest.skipUnless(shutil.which('node'), 'requires Node')
    def test_reference_scopes_are_separate(self):
        code = HEX + next(line for line in APP.splitlines() if line.startswith('  const esc =')) + section('  let stEvidence =', '  function stEvidenceUi(')
        subprocess.run(['node'], input=code + """
const assert=require('node:assert/strict'),T=String,nf=new Intl.NumberFormat('en');
const data={format:'sg-inspect-v1',build:null,labels:{'12345678deadbeef':'<label>'},slots:{},
 models:{'11111111':[['11112222','12345678','direct',1,'00000002']]}};
stEvidence=stReadEvidence(data);
assert.match(stEvidenceRows('11111111','',0),/00000002/);
const compact={...data,format:'sg-inspect-v2',wordLists:['00000002'],models:{'11111111':[['11112222','12345678','direct',1,0]]}};
assert.deepEqual(stReadEvidence(compact),data);
assert.equal(compact.models['11111111'][0][4],0);
const k='11111111111122221234567800000002', v3={...compact,format:'sg-inspect-v3',noteTexts:['A']};
for(const base of [data,compact])assert.throws(()=>stReadEvidence({...base,noteTexts:['A']}));
assert.deepEqual(stReadEvidence(v3),data);
assert.deepEqual(stReadEvidence({...v3,directNotes:{}}),{...data,directNotes:{}});
const numbered={...v3,directNotes:{[k]:0}};
assert.deepEqual(stReadEvidence(numbered),{...data,directNotes:{[k]:'A'}});
assert.equal(numbered.directNotes[k],0);
const variantRows=['indexed','linked','factory'].map(role=>['11112222','12345678',role,3,0]);
const numberedVariant={...numbered,models:{'11111111':variantRows},noteTexts:['Delta note']};
stEvidence=stReadEvidence(numberedVariant);
const onlyList=stEvidenceRows('11111111','Delta note',0,false,'11112222');
assert.match(onlyList,/List reference/);
assert.equal((onlyList.match(/class="st-card"/g)||[]).length,1);
assert.doesNotMatch(onlyList,/Kit effect|Configuration default|data-act=/);
assert.doesNotMatch(stEvidenceRows('11111111','Delta note',0,false,'77777777'),/00000002/);
assert.throws(()=>stReadEvidence({...numberedVariant,models:{'11111111':[['11112222','12345678','editable',3,0]]}}));
for(const value of [-1,1,1.5,null,false,'0',{},[]])
 assert.throws(()=>stReadEvidence({...v3,directNotes:{[k]:value}}));
for(const table of [undefined,null,{},[],[1],[''],['a'.repeat(161)],Array(32769).fill('a')])
 assert.throws(()=>stReadEvidence({...numbered,noteTexts:table}));
for(const bad of [false,null,[],{'bad':0}])assert.throws(()=>stReadEvidence({...v3,directNotes:bad}));
for(const value of [null,1,false,'#000000','ffffff;','FFFFFF',[]])
 assert.throws(()=>stReadEvidence({...v3,scopedSwatches:{[k]:value}}));
const scoped={...numbered,swatches:{[k.slice(16)]:'abcdef'},labels:{[k.slice(16)]:'Test · #ABCDEF'},
 configs:{'11111111':[['11112222','09876543','0000000200000003','unmatched']]},
 configSlots:{'00000002':'12345678'},wordNotes:{'00000003':'Palette #ABC123'},
 unassigned:[['11112222','12345678',3,'00000002']]};
for(const value of ['abc123','']){
 stEvidence=stReadEvidence({...scoped,scopedSwatches:{[k]:value}});
 const list=stEvidenceRows('11111111','#ABC123',0),cfg=stConfigRows('11111111','#ABC123',0);
 for(const view of [list,cfg]){
   if(value)assert(view.includes('--sw:#abc123"></span>Palette #ABC123 · <span aria-hidden="true" class="st-swd" style="--sw:#abcdef"></span>HQ #ABCDEF'));
   else assert(!view.includes('--sw:'));
 }
 assert.equal(list.includes('00000002'),!!value);
 assert(cfg.includes('00000002'));
 assert(!stEvidenceRows('11111111','#ABC123',0,true).includes('00000002'));
 assert(stEvidenceRows('11111111','#ABCDEF',0,true).includes('--sw:#abcdef'));
 assert(stEvidenceRows('11111111','#ABCDEF',0).includes('HQ #ABCDEF'));
}
for(const value of [-1, 1, 0.1, null, {}, '0'])
 assert.throws(()=>stReadEvidence({...compact,models:{'11111111':[['11112222','12345678','direct',1,value]]}}));
for(const table of [null, {}, [''], ['<script>'], ['12345678'].concat(Array(4096).fill('11111111'))])
 assert.throws(()=>stReadEvidence({...compact,wordLists:table}));
assert.throws(()=>stReadEvidence({...compact,format:'sg-inspect-v1'}));
data.unassigned=[['abababab','12345678',3,'deadbeef']];
stEvidence=stReadEvidence(data);
assert.doesNotMatch(stEvidenceRows('11111111','',0),/deadbeef/);
const html=stEvidenceRows('11111111','abababab',0,true);
assert.match(html,/No confirmed vehicle/);assert.match(html,/deadbeef/);
assert.doesNotMatch(html,/00000002|data-act=|<label>/);
data.otherDefinitions=[['12345678','set',1,'channel','aabbccdd']];
stEvidence=stReadEvidence(data);
assert.doesNotMatch(stEvidenceRows('11111111','',0),/aabbccdd/);
const extra=stEvidenceRows('11111111','aabbccdd',0,true);
assert.match(extra,/Set reference/);assert.match(extra,/Shared menu match/);
assert.doesNotMatch(extra,/data-act=|data-p=|data-slot=/);
data.featureNotes={'12345678aabbccdd':['<script> 12344321']};
stEvidence=stReadEvidence(data);
const nested=stEvidenceRows('11111111','12344321',0,true);
assert.match(nested,/&lt;script&gt; 12344321/);
assert.doesNotMatch(nested,/<script>|data-act=/);
assert.doesNotMatch(stEvidenceRows('11111111','12344321',0),/12344321/);
const rows={'1234567800000002':['<img> fBrakeForce mode 2'],'12345678aaaa1111':['unresolved']};
stEvidence=stReadEvidence({...data,partNotes:rows});
assert.match(stEvidenceRows('11111111','fbrakeforce',0),/&lt;img&gt; fBrakeForce/);
assert.doesNotMatch(stEvidenceRows('11111111','unresolved',0),/aaaa1111/);
const allControls=stEvidenceRows('11111111','',0,false,'',null,true);
assert.match(allControls,/aaaa1111/);
assert.doesNotMatch(allControls,/data-act=|<img>|data-w=|data-p=/);
for(const value of [null, [], {'constructor':['x']}, {'1234567800000002':['x'.repeat(161)]}, {'1234567800000002':Array(25).fill('x')}])
 assert.throws(()=>stReadEvidence({...data,partNotes:value}));
stEvidence=stReadEvidence(data);
for (const value of [null, [], {'constructor':['x']}, {'12345678aabbccdd':[{}]}, {'12345678aabbccdd':Array(257).fill('x')}])
 assert.throws(()=>stReadEvidence({...data,featureNotes:value}));
for(const value of ['constructor','bogus',null])
 assert.throws(()=>stReadEvidence({...data,otherDefinitions:[['12345678',value,1,'unknown','aabbccdd']]}));
assert.throws(()=>stReadEvidence({...data,otherDefinitions:[['12345678','set',1,'unknown','<script>']]}));
data.configs={'11111111':Array.from({length:13},(_,i)=>['12345678',i.toString(16).padStart(8,'0'),'cafebabe','unmatched'])};
stEvidence=stReadEvidence(data);
const configs=stConfigRows('11111111','cafebabe',0);
assert.match(configs,/data-evidence-page="1"/);
assert.doesNotMatch(configs,/data-act=|0000000c/);
assert.match(stConfigRows('11111111','',1),/0000000c/);
const truck={...data,models:{'22222222':[['12345678','573f2ff0','direct',3,'12341234']]},
 truckPrints:{'12341234':[['aaaabbbb','ccccdddd','12345678','abcd1234']]}};
stEvidence=stReadEvidence(truck);
assert(stEvidenceRows('22222222','abcd1234',0).includes('aaaabbbb / ccccdddd / 12345678 / abcd1234'));
assert.throws(()=>stReadEvidence({...truck,truckPrints:{'12341234':[['aaaabbbb','ccccdddd','12345678','<script>']]}}));
assert.throws(()=>stReadEvidence({...truck,truckPrints:{'12341234':[['aaaabbbb']]}}));
stEvidence=stReadEvidence(data);

assert.doesNotMatch(stConfigRows('22222222','',0),/cafebabe/);
data.finishNotes={'111111111234567800000000':'Mixed finishes <tag>'};
data.wordNotes={cafebabe:'Conflicting slot definitions'};
data.configSlots={};
stEvidence=stReadEvidence(data);
const note=stConfigRows('11111111','mixed conflicting',0);
assert.match(note,/Mixed finishes &lt;tag&gt;/);
assert.match(note,/Conflicting slot definitions/);
assert.doesNotMatch(note,/<tag>|data-act=/);
assert.throws(()=>stReadEvidence({...data,finishNotes:{bad:'invalid'}}));
assert.throws(()=>stReadEvidence({...data,wordNotes:{cafebabe:[]}}));
assert.throws(()=>stReadEvidence({...data,configNotes:{cafebabe:'x'}}));
assert.throws(()=>stReadEvidence({...data,configNotes:{'1111111112345678cafebabe':['x']}}));
data.configSlots={cafebabe:'12345678'};
data.swatches={'12345678cafebabe':'ef0102'};
assert.throws(()=>stReadEvidence({...data,swatches:{'12345678cafebabe':'red;'}}));
data.labels['12345678cafebabe']='<trim>';
stEvidence=stReadEvidence(data);
const byName=stConfigRows('11111111','trim',0);
assert.match(byName,/cafebabe/);
assert.match(byName,/--sw:#ef0102/);
assert.doesNotMatch(byName,/<trim>|data-act=/);
assert.throws(()=>stReadEvidence({...data,configSlots:{cafebabe:'<bad>'}}));
assert.throws(()=>stReadEvidence({...data,configs:{'11111111':[['12345678','12345678','<script>','ordered']]}}));
for(const row of [null, ['00000000','12345678',4,'deadbeef'],['12345678','12345678',1,'X']])
 assert.throws(()=>stReadEvidence({...data,unassigned:[row]}));
""",text=True,check=True)

    @unittest.skipUnless(shutil.which('node'), 'requires Node')
    def test_standard_list_route(self):
        code = section('  function stStandardLists(', '  function stShopExtras(')
        code += section('  function stHqWay(', "  // EXPCODES' FORK: the high-quality studio's buttons")
        subprocess.run(['node'],input=code + """
const assert=require('node:assert/strict'), ST={hqWay:true,hist:[1],fut:[]}, GE={};
const car={model:'12345678'}, sl={slot:'00112233',extra:true,options:['abcdef01','abcdef02']};
const S={slot:'f'},slotOf=()=>({file:'f'}),draft={mods:{}},stSnapHq=()=>({adds:'{}'}),stSnap=()=>({mods:JSON.stringify(draft.mods)}),ST_CATS_HQ=[['more']];
const stInfo=()=>({slots:[]}),stConfiguredOptions=()=>null,stLightSlotKind=()=>null;
const CH={cats:[{id:0x00112233,opts:[0xabcdef01]}],d:{opts:{categories:[{id:0x00112233,options:[0xabcdef01]}]}}};
const stCarData=()=>({o:{[sl.slot]:sl.options}}),geSlots=()=>[],stExtraSlots=()=>[sl],stChModel=()=>CH;
const stSlotGroup=()=> 'other',stCatOf=()=> 'more',mmHqCar=()=>true;
const stSlotText=x=>x.slot,esc=String,T=String,ic=()=>'',mmHqOn=()=>enabled;
let enabled=true;const localStorage={setItem:(k,v)=>{assert.equal(k,'mm-hq');enabled=v!=='0'}};
assert.deepEqual(stStandardLists('f',car,CH)[0].words,['abcdef02']);
assert(stStandardLists('f',car,CH)[0].combined);
assert(!stOpenStandardList('f',car,'invalid'));assert(enabled);
assert(stOpenStandardList('f',car,sl.slot));assert(enabled);assert(ST.hqWay);
assert.equal(ST.slot,sl.slot);assert.deepEqual(ST.hist,[1]);assert.equal(ST.cat,'more');
stHqWay(car,null);assert.deepEqual(ST.hk.hq[0],[1]);assert.deepEqual(ST.hist,[]);
stHqWay(car,{});assert.deepEqual(ST.hist,[1]);
stHqWay(car,null);ST.hist.push(2);draft.mods.k={engine:'01020304'};
stHqWay(car,{});assert.deepEqual(ST.hist,[]);assert.deepEqual(ST.fut,[]);
stHqWay(car,null);assert.deepEqual(ST.hist,[2]);
""",text=True,check=True)

    @unittest.skipUnless(shutil.which('node'), 'requires Node')
    def test_cross_view_draft_replacement(self):
        code = BUILD + section('  const stCh = (s, car, slot)', '  // borrowed fitment')
        code += section('  function stChPutHq(', "  // ---- EXPCODES' FORK: SEARCH EVERY VEHICLE")
        code += section('  function mmFlat(', "  // EXPCODES' FORK: an added car")
        subprocess.run(['node'], input=code + """
const assert=require('node:assert/strict'), draft={mods:{}},s={file:'f'};
const car={model:'16186345',kind:'car',v:{key:'k',mods:{words:['11111111','22222222','15cd0335']}}};
const slot={slot:'bumper_f',options:['3cda748b','67dde3d2']},cat=0xe7a4b1f5;
const joaat=k=>k==='bumper_f'?'e7a4b1f5':'00000001',stCarData=()=>({o:{bumper_f:['946de78b']}});
const store={'ch:doors':{ch:'doors',put:['aaaaaaaa'],drop:[]}};
const stRecWords=c=>c.v.mods.words,gaDraft=()=>draft,pmWrites=()=>true,pmStore=()=>store,pmDropEmpty=()=>{};
const M={cats:[{id:cat,slot}],d:{optCat:new Map([[0x15cd0335,cat],[0xacd34668,cat]])}};
stChPutHq(s,car,M,cat,0xacd34668);
stChPut(s,car,slot,'946de78b');
assert.deepEqual(mmFlat(store),{put:['aaaaaaaa','946de78b'],drop:['15cd0335']});
stChPutHq(s,car,M,cat,0xacd34668);
assert.deepEqual(mmFlat(store),{put:['aaaaaaaa','acd34668'],drop:['15cd0335']});
assert.equal(stCh(s,car,'bumper_f').put[0],'acd34668');
stChPutHq(s,car,M,cat,0x15cd0335);
assert.deepEqual(mmFlat(store),{put:['aaaaaaaa'],drop:[]});
""",text=True,check=True)

    @unittest.skipUnless(shutil.which('node'), 'requires Node')
    def test_ganado_retro_steering_is_preview_only_and_yields_to_direct_choices(self):
        mapping = section('  function stMappedView(', '  function stShellState(')
        plan = section('  function mmHqSpec(', "    // EXPCODES' FORK: a rear rim list")
        call = '\n'.join(line for line in plan.splitlines() if 'mmGanadoKitWheel(' in line)
        code = """
const assert = require('node:assert/strict');
function run(change = () => {}) {
  const file = 'fixture', a = 'ganado', body = 0x9bbfb64c, kit = 0x2b4797c0, slot = 0x74d5e091;
  const car = {kind:'model',model:'cb84df29'}, picks={}, swaps={};
  const own = {ch:body,from:'',put:['2b4797c0']}, store = {['ch:'+body]:own};
  const gePicks=()=>picks, geSwaps=()=>swaps, pmStore=()=>store;
  const parts={partial:true,parts:{}}, geo={[body]:{[kit]:parts}};
  const d={opts:{model:a},parts:{asset:a,partGeometry:geo},optCat:new Map([[kit,body]]),catGroup:new Map()};
  const words=[9,kit], pieces=[], hidden=[], look={partZones:{}};
  const asset='part_63cfbd53a11e7570', mount='steeringwheel', zones={e6ea8fbb:[192]};
  const MMHQ={files:new Set([asset+'.glb'])},mmHqSrc=k=>({src:{url:k+'.glb'}});
  const data={cars:{ganado:{model:car.model,slots:{steering:{id:'74d5e091',hide:['stock1','stock2']}}}},
    parts:{'69048356':{slot:'74d5e091',geometry:{pieces:[{asset,mount}],effects:{partZoneMaps:{[asset]:{slots:zones}}}}}}};
  let stPreviewMap={files:MMHQ.files,data};
  change({car,picks,swaps,own,store,words,pieces,hidden,look,MMHQ,parts,d,data,slot,geo,clear:()=>{stPreviewMap=null}});
  const inputs={car,picks,swaps,store,words,d,data}, before=structuredClone(inputs);
  const old=structuredClone({pieces,hidden,look});
  MAPPING
  APPLY
  assert.deepEqual(inputs,before);
  if (arguments.length) assert.deepEqual({pieces,hidden,look},old);
  else {
    assert.deepEqual(pieces,[{asset,mount,src:{url:asset+'.glb'},matrix:null,parentMount:null}]);
    assert.deepEqual(hidden,['stock1','stock2']);
    assert.deepEqual(look.partZones,{[asset]:zones});
  }
}
run();
for(const edit of [
  x=>x.car.kind='car', x=>x.car.kind='add', x=>x.car.model='ab092c04', x=>x.car.rz=[],
  x=>x.car.rzFrom={}, x=>x.clear(), x=>x.MMHQ.files=new Set(x.MMHQ.files), x=>x.MMHQ.files.clear(),
  x=>x.own.from='other', x=>x.own.hidden=true, x=>x.own.gone=true, x=>x.own.put=[],
  x=>x.words.pop(), x=>x.words.push(0x69048356), x=>x.picks.steering='02dd392f',
  x=>x.swaps.steering={from:'other'}, x=>x.store.extra={slot:'74d5e091'}, x=>x.store.extra={ch:x.slot},
  x=>x.d.catGroup.set(x.slot,'interior'), x=>x.geo[x.slot]={}, x=>x.parts.partial=false,
  x=>x.parts.parts[x.slot]=0x69048356, x=>x.d.optCat.set(0x69048356,x.slot),
  x=>x.pieces.push({mount:'steeringwheel'}), x=>x.look.hideAt=['steeringwheel'],
  x=>x.hidden.push('native@steeringwheel'), x=>x.data.cars.ganado.model='other',
  x=>{x.words.push(73);x.d.optCat.set(73,0x9bbfb64c)}
]) run(edit);
run();
"""
        subprocess.run(['node', '-e', code.replace('MAPPING', mapping).replace('APPLY', call)],
                       check=True, timeout=30)

    @unittest.skipUnless(shutil.which('node'), 'requires Node')
    def test_preview_mapping_is_scoped_and_reversible(self):
        code = section('  function stMappedView(', '  function stAeroState(')
        subprocess.run(['node'], input=code + """
const assert = require('node:assert/strict');
const MMHQ = {files:new Set(['wheel.glb'])};
const car = {kind:'model',model:'00000001'};
const original = {opts:{model:'test'},parts:{asset:'test'},optCat:new Map(),catGroup:new Map()};
const gePicks = () => ({steering:'00000002'});
const data = {cars:{test:{model:car.model,slots:{steering:{
    options:['00000002'],id:'00000003',hide:['old']}}}},
    parts:{'00000002':{geometry:{pieces:[{asset:'wheel'}]}}}};
let stPreviewMap = {data,files:MMHQ.files};
const view = stMappedView('',car,original);
assert.equal(view.optCat.get(2),3);
assert.deepEqual(view.parts.partGeometry[3][2].hide,['old']);
assert.equal(original.optCat.size,0);
assert.equal(original.parts.partGeometry,undefined);
for (const other of [{kind:'car'},{kind:'add'},{rz:true},{model:'00000004'}])
    assert.equal(stMappedView('',{...car,...other},original),original);
MMHQ.files = new Set(MMHQ.files);
assert.equal(stMappedView('',car,original),original);
stPreviewMap = null;
assert.equal(stMappedView('',car,original),original);
""", text=True, check=True)

    @unittest.skipUnless(shutil.which('node'), 'requires Node')
    def test_variant_spec_uses_catalogue_and_preserves_look(self):
        import json
        catalogue = garage.read(_make_garage_save([]))['catalogue']
        models = [{k: m[k] for k in ('model', 'policeSpec', 'policeVariants')}
                  for m in catalogue if m.get('policeVariants')]
        code = '\n'.join(line for line in APP.splitlines() if line.startswith((
            '  const gaVariant =', '  const gaPickKey =', '  const gaPspecWith =', '  const gaPspecSends =')))
        code += section('  function gaVariantSpecAllowed(', '  // the cars picked to add,')
        code += section('  function gaEdit(g)', '\n  }') + '\n  }'
        subprocess.run(['node'], input='const models=' + json.dumps(models) + ';\n' + code + """
const assert=require('node:assert/strict'), esc=String, T=String;
const gaCount=()=>1, gaOwnerOk=()=>false, gaSirenOk=()=>false;
let enabled=0, excluded=0;
for(const m of models) for(const v of m.policeVariants) {
  const a={model:m.model,variant:v.id,police:true,record:'donor'};
  const g={add:{pick:a},exp:true}, original=gaEdit(g), key=gaPickKey(a);
  assert.equal(gaVariantSpecControl('pick',a,m,false),'');
  gaSetVariantSpec(a,m,true,false);
  assert.deepEqual(gaEdit(g),original);
  gaSetVariantSpec(a,m,true,true);
  if(!v.specChoice) {
    assert.equal(gaVariantSpecControl('pick',a,m,true),'');
    assert.deepEqual(gaEdit(g),original); excluded++; continue;
  }
  assert(gaVariantSpecControl('pick',a,m,true).includes('checked'));
  assert.equal(gaPickKey(a),key);
  assert.deepEqual(gaEdit(g).add[0],{...original.add[0],policeSpec:true});
  for(const clash of [{edition:true},{slotModel:'00000001'},{standout:'00000001'},{record:'none'}])
    assert.equal(gaVariantSpecAllowed({...a,...clash},m),false);
  gaSetVariantSpec(a,m,false,false);
  assert.deepEqual(gaEdit(g),original); enabled++;
}
assert.deepEqual([enabled,excluded],[35,5]);
""", text=True, check=True)

    @unittest.skipUnless(shutil.which('node'), 'requires Node')
    def test_paint_highlight_follows_only_automatic_pairs(self):
        code = FINISH_LAYERS + section('  const ST_UNNAMED_HIGHLIGHTS =', '  // Use swatches only')
        subprocess.run(['node'], input=code + """
const assert=require('node:assert/strict');
let store={}, saved={};
const stLamp=()=>null,pmStore=()=>store,stLightSaved=(_,k)=>saved[k]||[],pmDropEmpty=()=>{},gaTidy=()=>{};
const stLightOpts=k=>k.endsWith('c')?[[1,'Gold'],[2,'Plain']]:[[3,'Gold'],[4,'Blue']];
const pick=(k,w)=>stLightPick({file:'fixture'},{kind:'model'},k,w);
for(const layer of 'PSTQV'){
  store={};
  const c='p'+layer+'c', h='p'+layer+'s', key='mg:lt:'+h;
  assert.equal(pick(c,4),false);
  assert.equal(pick(c,0xffffff),false);
  assert.deepEqual(store,{});
  pick(c,1);
  assert.deepEqual(store[key].put,['00000003']);
  pick(c,2);
  assert.equal(store[key],undefined);
  pick(c,1); pick(h,4); pick(c,1);
  assert.deepEqual(store[key].put,['00000004']);
  assert.equal(store['mg:lt:'+c],undefined);
  // A second matched colour must not replace a hand-picked highlight.
  pick(c,1);
  assert.deepEqual(store[key].put,['00000004']);
  pick(c,1);
  pick(h,4);
  assert.deepEqual(store,{});
  // A base-only selection must work even when a pair exists.
  stLightPick({file:'fixture'},{kind:'model'},c,1,false,true);
  assert.equal(store[key],undefined);
  assert.deepEqual(store['mg:lt:'+c].put,['00000001']);
  store={}; saved={[c]:[2],[h]:[4]};
  pick(c,1);
  assert.equal(store[key],undefined);
  assert.deepEqual(store['mg:lt:'+c].put,['00000001']);
  saved={};
}
""", text=True, check=True)

    @unittest.skipUnless(shutil.which('node'), 'requires Node')
    def test_explicit_panel_paint_overrides_default_material_but_keeps_zones(self):
        src = (Path(__file__).parents[1] / 'ui/viewer3d.js').read_text(encoding='utf-8')
        start = src.index('        if (shellKey &&')
        pick = src[start:src.index('        cols[i * 3]', start)]
        subprocess.run(['node'], input="""
const assert = require('node:assert/strict');
const LAYER={P:'primary',S:'secondary',T:'third'}, shellKey=null;
const look={regions:{alias:'secondary'},finishes:{},coats:{},specs:{}};
const colOf=k=>['primary','secondary','third'].includes(k)?k:null;
const layerOf=m=>m.layer;
function resolve(key,meshLayer,layer='primary'){
  const m={layer}, painted=new Set();
""" + pick + """
  return [key,c];
}
assert.deepEqual(resolve(null,'secondary'),['secondary','secondary']);
assert.deepEqual(resolve('third','secondary'),['third','third']);
assert.deepEqual(resolve('alias','primary'),['secondary','secondary']);
assert.deepEqual(resolve(null,null),['primary','primary']);
assert.deepEqual(resolve(null,'primary','third'),['third','third']);
""", text=True, check=True)

    def test_secondary_paint_and_highlight_roundtrip(self):
        old = [0x11111111, 0x22222222]
        original = _make_garage_save([
            dict(model='banshee', spot=0, key=0x5001, street=True, words=tuple(old)),
            dict(model='chavosxs', spot=2, key=0x5002)])
        def read(buf):
            return {v['key']: v for v in garage.read(buf)['vehicles'] if v.get('key')}
        def edit(buf, put, drop):
            return garage.apply(buf, dict(experimental=True, mmSwaps=[
                dict(key='00005001', put=put, drop=drop)]))[0]
        pair = ['b5ce070f', '4c19fab1']
        before = read(original)
        painted = edit(original, pair, [])
        after = read(painted)
        self.assertEqual(after['00005002'], before['00005002'])
        self.assertEqual(after['00005001']['mods']['words'], [fl.hexid(w) for w in old] + pair)
        self.assertEqual({k for k in before['00005001'] if before['00005001'][k] != after['00005001'][k]},
                         {'recordComparison', 'mods'})
        changed = edit(painted, ['2526ac80'], [pair[1]])
        self.assertEqual(read(changed)['00005001']['mods']['words'][-2:], [pair[0], '2526ac80'])
        self.assertEqual(read(edit(changed, [], [pair[0], '2526ac80'])), before)

    @unittest.skipUnless(shutil.which('node'), 'requires Node')
    def test_tint_override_can_reselect_saved_shade_after_kit(self):
        code = FINISH_LAYERS + section('  function stLightPick(', '  // Use swatches only') + section(
            '  function mmFlat(set)', '  // EXPCODES\' FORK: an added car\'s Mod-shop')
        subprocess.run(['node'], input=code + """
const assert=require('node:assert/strict');
const store={},stLamp=()=>null,pmStore=()=>store,pmDropEmpty=()=>{},gaTidy=()=>{};
const stLightSaved=(_,k)=>({gA:[1],gB:[2],gC:[3]}[k]||[]);
const click=(k,w)=>stLightPick({file:'fixture'},{kind:'car'},k,w);
click('gk',4);
const kit=mmFlat(store);
assert.deepEqual(kit.drop,['00000001','00000002','00000003']);
click('gB',2);
assert.deepEqual(mmFlat(store),{put:['00000004','00000002'],drop:['00000001','00000003']});
click('gB',2);
assert.deepEqual(mmFlat(store),kit);
click('gk',4);
assert.deepEqual(mmFlat(store),{put:[],drop:[]});
""", text=True, check=True)

    @unittest.skipUnless(shutil.which('node'), 'requires Node')
    def test_wear_names_use_their_own_categories(self):
        code = section('  const stCarbonNameHq =', '  function stChDraws(')
        subprocess.run(['node'], input=code + """
const assert=require('node:assert/strict');
for (const n of [1,2,3,4,5]) {
  const name='Interior wear state '+n;
  assert.equal(stChTxt(name,0x542b6530),name);
  assert.equal(stChTxt(name,0x2c29ea96),'Tire wear state '+n);
  assert.equal(stChTxt(name,0x369585aa),'Wheel wear state '+n);
  assert.equal(stChTxt(name),name);
}
assert.equal(stChTxt('Restore Tires',0x2c29ea96),'Restore Tires');
""", text=True, check=True)

    @unittest.skipUnless(shutil.which('node'), 'requires Node')
    def test_factory_options_need_saved_part_and_experimental(self):
        code = BUILD + section('  function stExtraSlots(', '  // a slot\'s name on the page') + section(
            '  const stRecWords =', '  // borrowed fitment')
        subprocess.run(['node'], input=code + """
const assert=require('node:assert/strict'), s={file:'test'}, store={}, draft={};
const stCarData=()=>({o:{wear:['00000001']}}),geSlots=()=>[],gaDraft=()=>draft;
const ST_SLOT_NAMES={}, GE_SLOT={},pmStore=()=>store,pmDropEmpty=()=>{},pmWrites=()=>true;
const joaat=()=> '75939b79';
let enabled=false;
const mmX=()=>enabled;
const car={model:'00000000',kind:'car',v:{where:'garage',key:'01',modEdit:true,
 factoryOptions:{wear:['00000001','00000002']},mods:{words:['00000001']}}};
const [sl]=stExtraSlots(s,car);
assert.deepEqual(sl.options,['00000001','00000002']);
const pick=w=>stChPut(s,car,sl,w);
pick('00000002'); assert.deepEqual(store,{});
enabled=true; pick('00000003'); assert.deepEqual(store,{});
car.v.mods.words.push('00000002');pick('00000002');assert.deepEqual(store,{});
car.v.mods.words.pop();pick('00000002');
assert.deepEqual(store['ch:wear'].drop,['00000001']);
assert.deepEqual(store['ch:wear'].put,['00000002']);
enabled=false;pick('00000001');assert.deepEqual(store,{});
draft.specs={'01':true};
assert.deepEqual(stExtraSlots(s,car)[0].options,['00000001']);
""", text=True, check=True)

    def test_factory_options_require_exact_saved_group_and_base_spec(self):
        import garagefactory
        for model, groups in garagefactory.OPTIONS.items():
            spec = garage.J(garage.MODELS[model]['name'] + '_base_spec')
            words = [options[0] for options in groups.values()]
            raw, _ = garage._stock_record_raw(dict(model=model, spec=spec, parts=words), key=0x5001)
            resolve = garage._factory_options
            state = dict(why=None)
            self.assertEqual(set(resolve(model, raw, words, state)), set(groups))
            self.assertFalse(resolve(model, raw, [], state))
            self.assertFalse(resolve(model, raw, words, dict(why='shared')))
            self.assertFalse(resolve(model, raw[:16] + bytes(4) + raw[20:], words, state))
            for slot, ids in groups.items():
                self.assertGreater(len(set(ids)), 1)
                self.assertEqual(len(set(ids)), len(ids))
                self.assertTrue(set(ids) <= garagefactory.GROUPS[slot])
                self.assertNotIn(slot, resolve(model, raw, words + [ids[1]], state))
                if garagefactory.ITEMS[slot]:
                    child = {'item': next(iter(garagefactory.ITEMS[slot]))}
                    self.assertNotIn(slot, resolve(model, raw, words, state, [child]))
                for other in garagefactory.GROUPS[slot] - set(ids):
                    self.assertNotIn(slot, resolve(model, raw, words + [other], state))
                    break

    def test_factory_options_round_trip_parked_dominator_and_bmx(self):
        import garagefactory
        for name in ('dominator', 'bmx'):
            model = garage.J(name)
            old, new = garagefactory.OPTIONS[model]['dirt'][:2]
            before = _make_garage_save([dict(model=name, key=0x5001, spot=0, street=True,
                                             words=(0x11111111, old, 0x22222222))])
            def change(data, a, b):
                edit = dict(key='00005001', put=[fl.hexid(b)], drop=[fl.hexid(a)])
                return garage.apply(data, dict(mmSwaps=[edit], experimental=True))[0]
            options = garage.read(before)['vehicles'][0]['factoryOptions']
            self.assertIn(fl.hexid(new), options['dirt'])
            edited = change(before, old, new)
            vehicle = garage.read(edited)['vehicles'][0]
            self.assertEqual(vehicle['factoryOptions'], options)
            self.assertEqual(vehicle['mods']['words'], ['11111111', fl.hexid(new), '22222222'])
            self.assertEqual(change(edited, old, new), edited)
            restored = change(edited, new, old)
            self.assertEqual(fl.Save(restored).text(garage.SEC_VEH), fl.Save(before).text(garage.SEC_VEH))

    def test_factory_colors_describe_only_eligible_layers(self):
        import garagefactory as gf
        model, layers = next((m, slots) for m, slots in gf.OPTIONS.items()
                             if 'fdb508cb' in slots and 'ace68306' in slots)
        color = layers['fdb508cb'][0]
        b = _make_garage_save([dict(model=garage.MODELS[model]['name'], key=0x5001, spot=0,
                                     street=True, words=(0x11111111, color, 0x22222222))])
        car = garage.read(b)['vehicles'][0]
        self.assertEqual(list(car['factoryOptions']), ['fdb508cb'])
        self.assertEqual(car['factoryColors'], {fl.hexid(w): gf.COLORS[fl.hexid(w)] for w in layers['fdb508cb']})
        for value in car['factoryColors'].values():
            self.assertRegex(value, r'^[0-9a-f]{6}$')

    def test_roof_list_swatches_and_inventory_exclusion(self):
        import garagefactory as gf
        slot = '1966440b'
        model, layers = next((m, slots) for m, slots in gf.OPTIONS.items() if slot in slots)
        options = layers[slot]
        self.assertEqual(len(options), 318)
        self.assertEqual(sum(fl.hexid(w) in gf.COLORS for w in options), 249)
        vehicle = dict(model=garage.MODELS[model]['name'], key=0x5001, spot=0, street=True,
                       words=(0x11111111, options[0], 0x22222222))
        read = lambda v: garage.read(_make_garage_save([v]))['vehicles'][0]
        self.assertEqual(read(vehicle)['factoryLists'][slot], 'Roof colour')
        child = (0x12345678, next(iter(gf.ITEMS[slot])))
        self.assertNotIn(slot, read(dict(vehicle, kids=[child])).get('factoryOptions', {}))

    def test_fifth_highlights_keep_the_base_and_reject_incomplete_layers(self):
        import garagefactory as gf
        import garagefifth as fifth
        base, high, finish = 0x883832a0, 0x017df1d2, 0x0428811b
        def make(words, kids=()):
            return _make_garage_save([dict(model='tiptruck', spot=0, key=0x5001, street=True,
                words=(0x11111111, *words, 0x22222222), kids=list(kids))])
        def read(b):
            return garage.read(b)['vehicles'][0]
        def edit(b, old, new):
            return garage.apply(b, dict(experimental=True, mmSwaps=[
                dict(key='00005001', drop=old, put=new)]))[0]
        self.assertEqual(garage.J('paint5_specular'), int(fifth.SLOT, 16))
        original = make((base, high, finish))
        car = read(original)
        self.assertEqual(len(car['factoryOptions'][fifth.SLOT]), 167)
        self.assertEqual(car['factoryOptions'][fifth.SLOT][0], '017df1d2')
        self.assertEqual(car['factoryColors']['02fc157b'], '7f00aa')
        self.assertNotIn('017df1d2', car['factoryColors'])
        self.assertNotIn('4804ca97', car['factoryOptions'][fifth.SLOT])
        after = edit(original, ['017df1d2'], ['02fc157b'])
        self.assertEqual(read(after)['factoryOptions'], car['factoryOptions'])
        self.assertEqual(edit(after, ['017df1d2'], ['02fc157b']), after)
        restored = edit(after, ['02fc157b'], ['017df1d2'])
        self.assertEqual(read(restored)['mods']['words'], car['mods']['words'])
        for values in ((base, high), (high, finish), (base, finish), (base, high, high, finish),
                       (base, 0x914665f9, finish), (base, high, finish, next(iter(fifth.PARENTS)))):
            self.assertNotIn(fifth.SLOT, read(make(values)).get('factoryOptions', {}))
        for item in (next(iter(fifth.PAIR_ITEMS)), next(iter(gf.ITEMS[fifth.SLOT]))):
            other = make((base, high, finish), [(0x12345678, item)])
            self.assertNotIn(fifth.SLOT, read(other).get('factoryOptions', {}))
        with self.assertRaises(fl.FeatureError):
            edit(original, ['017df1d2', '883832a0'], ['02fc157b'])
        with self.assertRaises(fl.FeatureError):
            edit(original, ['017df1d2'], ['02fc157b', '041fe3ed'])

    def test_factory_batch_keeps_interleaved_unknown_words_in_place(self):
        def record(b):
            rows = fl.payload(fl.Save(b).text(garage.SEC_VEH), garage.SEC_VEH)[garage.K_RECORDS]
            return garage._record_raw(rows[0])
        def pick(b, dropped, picked):
            return garage.apply(b, dict(experimental=True, mmSwaps=[
                dict(key='00005001', drop=dropped, put=picked)]))[0]
        words = (0x11111111, 0x0428811b, 0x12345678, 0x883832a0, 0x017df1d2, 0x22222222)
        b = _make_garage_save([dict(model='tiptruck', spot=0, key=0x5001, street=True, words=words)])
        wanted = (0x11111111, 0x2fd9ca46, 0x12345678, 0x883832a0, 0x02fc157b, 0x22222222)
        for drop in (['017df1d2', '0428811b'], ['0428811b', '017df1d2']):
            for put in (['02fc157b', '2fd9ca46'], ['2fd9ca46', '02fc157b']):
                edited = pick(b, drop, put)
                self.assertEqual(garage.record_words(record(edited)), wanted)
                self.assertEqual(pick(edited, drop, put), edited)
                self.assertEqual(record(pick(edited, put, drop)), record(b))
        state = {'model': garage.J('tiptruck'), 'fifthPair': 0x017df1d2}
        self.assertIsNone(garage._ordered_factory_swaps(state, list(words), {0x11111111, 0x017df1d2},
                                                       [0x02fc157b, 0x33333333]))
        self.assertIsNone(garage._ordered_factory_swaps(state, list(words), {0x017df1d2},
                                                       [0x02fc157b, 0x041fe3ed]))

    def test_fifth_finishes_require_the_models_complete_layer(self):
        import garagefifth as fifth
        def make(model, words):
            return _make_garage_save([dict(model=model, spot=0, key=0x5001, street=True,
                words=(0x11111111, *words, 0x22222222))])
        def read(b):
            return garage.read(b)['vehicles'][0]
        self.assertEqual(len(fifth.STANDARD), 11)
        self.assertEqual(len(fifth.EXTENDED), 16)
        original = make('tiptruck', (0x0428811b, 0x12345678, 0x883832a0, 0x017df1d2))
        first = read(original)
        self.assertIn('0aac493c', first['factoryOptions'][fifth.FINISH])
        self.assertNotIn('43383a63', first['factoryOptions'][fifth.FINISH])
        self.assertNotIn('9d82bbf2', first['factoryOptions'][fifth.FINISH])
        self.assertEqual(first['factoryNames']['0aac493c'], 'Pearl shift 2.5')
        train = read(make('train', (0xf7f8672e, 0xc3d1c875, 0x5ee1737a)))
        self.assertIn('9d82bbf2', train['factoryOptions'][fifth.FINISH])
        self.assertNotIn('da10cedf', train['factoryOptions'][fifth.FINISH])
        change = dict(key='00005001', drop=['017df1d2', '0428811b'], put=['02fc157b', '0aac493c'])
        after = garage.apply(original, dict(experimental=True, mmSwaps=[change]))[0]
        self.assertEqual(read(after)['factoryOptions'], first['factoryOptions'])
        reverse = dict(key='00005001', drop=change['put'], put=change['drop'])
        restored = garage.apply(after, dict(experimental=True, mmSwaps=[reverse]))[0]
        self.assertEqual(read(restored)['mods']['words'], first['mods']['words'])
        for name in ('traincar2', 'guardiantx2'):
            self.assertNotIn(fifth.FINISH, read(make(name, ())).get('factoryOptions', {}))

    def test_panel_finishes_require_the_models_saved_group(self):
        import garagefactory as gf
        import garagepanels as panels
        def read(model, words, kids=()):
            data = _make_garage_save([dict(model=model, spot=0, key=0x5001, street=True, kids=list(kids),
                words=(0x11111111, *words, 0x22222222))])
            return garage.read(data)['vehicles'][0]
        chassis, inlay = '58ebcb76', '41d16c7e'
        for slot, (suffix, label) in panels.SLOTS.items():
            self.assertEqual(garage.J(suffix), int(slot, 16))
        car = read('tiptruck', (0x77f205b7,))
        self.assertEqual(len(car['factoryOptions'][chassis]), 38)
        self.assertNotIn('eb0585ee', car['factoryOptions'][chassis])
        self.assertNotIn(inlay, car['factoryOptions'])
        boat = read('airgator', (0x3d27e542,))
        self.assertEqual(len(boat['factoryOptions'][chassis]), 5)
        self.assertNotIn('77f205b7', boat['factoryOptions'][chassis])
        bike = read('pulsebike', (0x505bfda6,))
        self.assertEqual(len(bike['factoryOptions'][inlay]), 23)
        self.assertEqual(bike['factoryLists'][inlay], 'Interior main inlay finish')
        for words in ((), (0x77f205b7, 0x565bd799), (0x3d27e542,)):
            self.assertNotIn(chassis, read('tiptruck', words).get('factoryOptions', {}))
        for kid in [(0x12345678, next(iter(gf.ITEMS[chassis]))),
                    (garage.J('slotid_vmod_tiptruck_base_respray_chs_frame'), 0x12345678)]:
            self.assertNotIn(chassis, read('tiptruck', (0x77f205b7,), [kid]).get('factoryOptions', {}))

    def test_parked_trim_keeps_separate_material_targets_and_inventory(self):
        def read(words, kids=()):
            data = _make_garage_save([dict(model='cretacean', spot=0, key=0x5001, street=True, kids=list(kids),
                words=(0x11111111, *words, 0x22222222))])
            return garage.read(data)['vehicles'][0].get('factoryOptions', {})
        outside, inside = '2d2757fb', 'f9391309'
        original = (0xdc603878, 0x5b42940b)
        options = read(original)
        self.assertEqual(len(options[outside]), 9)
        self.assertIn('a00caca8', options[outside])
        self.assertNotIn('d53dd531', options[outside])
        self.assertNotIn('85e71a93', options[outside])
        self.assertEqual(len(options[inside]), 5)
        self.assertIn('2f284a6a', options[inside])
        self.assertNotIn('bb2a264b', options[inside])
        for slot, item in [(outside, 0xcdd1a27b), (inside, 0xc3515011)]:
            self.assertNotIn(slot, read(original, [(0x76543210, item)]))
        self.assertNotIn(inside, read((0xdc603878, 0xbb2a264b)))
        self.assertNotIn(outside, read((0xd53dd531, 0x5b42940b)))

    def test_seat_textiles_require_their_channel_and_keep_surfaces_separate(self):
        def read(words, kids=()):
            data = _make_garage_save([dict(model='flatdeck', spot=0, key=0x5001, street=True, kids=list(kids),
                words=(0x11111111, *words, 0x22222222))])
            return garage.read(data)['vehicles'][0].get('factoryOptions', {})
        outer, center, inner = '3140aebb', '36cedde9', '59682587'
        self.assertEqual(garage.J('respray_int_seat_outter'), int(outer, 16))
        seat = (0xa68919ee, 0x12c6ed10, 0x45291cad)
        cloth = (0xaf1f7f10, 0xbeeaae72, 0x2e64f7b5)
        options = read(seat + cloth)
        self.assertEqual([len(options[k]) for k in (outer, center, inner)], [6, 6, 6])
        self.assertIn('d6fa8190', options[outer])
        self.assertNotIn('d6fa8190', options[inner])
        self.assertNotIn('d6fa8190', read(seat + cloth[:2])[outer])
        self.assertNotIn('d6fa8190', read(seat + cloth + cloth[-1:])[outer])
        self.assertNotIn(outer, read(seat))
        self.assertEqual(set(read(seat)[center]), {'12c6ed10', '16160ca0'})
        sh = garage.J('slotid_vmod_flatdeck_base_respray_int_seat_outter')
        locked = read(seat + cloth, [(sh, 0x76543210)])
        self.assertNotIn(outer, locked)
        self.assertEqual(locked[inner], options[inner])

    def test_material_finishes_only_require_textile_for_linked_choices(self):
        def read(words, kids=()):
            data = _make_garage_save([dict(model='caddy', spot=0, key=0x5001, street=True, kids=list(kids),
                words=(0x11111111, *words, 0x22222222))])
            return garage.read(data)['vehicles'][0].get('factoryOptions', {})
        pedals, speaker = '2a8f6816', 'cdac6fc5'
        saved = (0x0eac3be5, 0x0180c1fb)
        choices = read(saved)
        self.assertIn('c7070d48', choices[pedals])
        self.assertIn('cc0d6d7c', choices[speaker])
        self.assertNotIn('a415828d', choices[speaker])
        full = read(saved + (0x35af03f1,))
        self.assertIn('a415828d', full[speaker])
        self.assertNotIn('a415828d', full[pedals])
        self.assertNotIn(speaker, read(saved, [(0x76543210, 0x2e1b2523)]))
        self.assertNotIn(pedals, read(saved, [(0x76543210, 0x22d2285b)]))

    def test_axle_finish_requires_one_of_two_witnessed_factory_parts(self):
        def read(model, words, kids=()):
            data = _make_garage_save([dict(model=model, spot=0, key=0x5001, street=True, kids=list(kids),
                words=(0x11111111, *words, 0x22222222))])
            return garage.read(data)['vehicles'][0].get('factoryOptions', {}).get('f49f3c7d')
        for model in ('caddy', 'blazer4'):
            for word in (0x1511a446, 0xdc70043b):
                self.assertEqual(read(model, [word]), ['1511a446', 'dc70043b'])
            self.assertIsNone(read(model, [0x193a3d89]))
            self.assertIsNone(read(model, [0xdc70043b, 0x193a3d89]))
            self.assertIsNone(read(model, [0xdc70043b], [(0x12345678, 0x0bcbb6aa)]))
            self.assertIsNone(read(model, []))

    def test_optional_roofs_expose_only_distinct_verified_swatches(self):
        import garagefactory as gf
        import garageroof as roof
        def read(name, *words, kids=()):
            data = _make_garage_save([dict(model=name, spot=0, key=0x5001, street=True,
                words=(0x11111111, *words, 0x22222222), kids=list(kids))])
            return garage.read(data)['vehicles'][0]
        self.assertEqual(garage.J(roof.SUFFIX), int(roof.SLOT, 16))
        car = read('stanier55')
        self.assertEqual(car['optionalLists'], [roof.SLOT])
        self.assertEqual(len(car['factoryOptions'][roof.SLOT]), 318)
        self.assertEqual(sum(w in car['factoryColors'] for w in roof.CHOICES), 151)
        self.assertEqual(car['factoryColors']['0106ff1e'], 'b8a582')
        self.assertEqual(car['factoryColors']['37b10838'], 'b381a0')
        for w in ('b253016a', 'd4fdc6f6', '06350a2e'):
            self.assertNotIn(w, car['factoryColors'])
        self.assertIn('HQ #232323', car['factoryNames']['b253016a'])
        self.assertIn('#494949', car['factoryNames']['b253016a'])
        other = read('lurepredator', 0x40cfcf91)
        self.assertEqual(other['optionalLists'], [roof.SUFFIX])
        self.assertNotIn(roof.SLOT, other['factoryOptions'])
        for words in [(0x0a213cb3,), (0x0106ff1e, 0x37b10838)]:
            self.assertNotIn('optionalLists', read('stanier55', *words))
        child = (0x12345678, next(iter(gf.ITEMS[roof.SLOT])))
        self.assertNotIn('optionalLists', read('stanier55', kids=[child]))
        self.assertNotIn('optionalLists', read('dominator'))

    @unittest.skipUnless(shutil.which('node'), 'requires Node')
    def test_plate_suggestions_require_exact_spec_and_opt_in(self):
        code = section('  const GA_HALF =', '  const gaIsBlank =') + section(
            '  function gaPlateSources(', '  function gaPlateCtl(')
        subprocess.run(['node'], input="""
const assert = require('node:assert/strict');
let change, enabled = false, calls = 0;
const v = {model:'12345678', recordSpec:'abcdef12', key:'00005001', plateEdit:true};
const inp = {dataset:{gaPlate:v.key}}, document = {
  addEventListener:(name, fn)=>change=fn, getElementById:()=>inp};
const S={garage:{file:{vehicles:[v]}}}, slotOf=()=>({file:'file'});
const gaExpSaved=()=>enabled, T=String, esc=String, stEvidence=null;
const stPlateSuggestions={'12345678abcdef12':['ABC  123']};
const gaPlateExactInput=()=>calls++;
""" + code + """
const choose = value => change({target:{value,dataset:{plateSource:v.key}}});
assert.equal(gaPlateSources(v),'');
choose('ABC  123');
enabled=true;
assert.match(gaPlateSources(v),/ABC··123/);
assert.equal(gaPlateSources({...v,recordSpec:'other'}),'');
choose('OTHER123');
v.plateEdit=false;
choose('ABC  123');
assert.equal(calls,0);
v.plateEdit=true;
choose('ABC  123');
assert.equal(calls,1);
assert.equal(inp.value,'ABC  123');
assert.match(gaPlateSources({...v,plateWord:'11111111'}),/removes that word/);
""", text=True, check=True)

    def test_textile_choices_require_one_matching_word_and_no_inventory_part(self):
        import garagefactory as gf
        model, slot = 0x0273c534, '32a87bf6'
        options = gf.OPTIONS[model][slot]
        vehicle = dict(model=garage.MODELS[model]['name'], key=0x5001, spot=0, street=True,
                       words=(0x11111111, options[0], 0x22222222))

        def read(**changes):
            return garage.read(_make_garage_save([dict(vehicle, **changes)]))['vehicles'][0]

        car = read()
        self.assertIn('Textile', car['factoryLists'][slot])
        for option in options:
            word = fl.hexid(option)
            self.assertIn(word, car['factoryNames'][word])
        self.assertNotIn(slot, read(words=vehicle['words'] + (options[1],)).get('factoryOptions', {}))
        self.assertNotIn(slot, read(kids=[(0x12345678, next(iter(gf.ITEMS[slot])))]).get('factoryOptions', {}))

    def test_factory_glass_is_independent_of_rim_and_material(self):
        import garagefactory as gf
        model, slots = 0x44623884, ('a008b82c', '8ac08784', '4b9516fd')
        parts = [gf.OPTIONS[model][slot][0] for slot in slots]
        b = _make_garage_save([dict(model=garage.MODELS[model]['name'], key=0x5001,
                                    spot=0, street=True, words=(0x11111111, *parts, 0x22222222))])
        car = garage.read(b)['vehicles'][0]
        self.assertTrue(set(slots).issubset(car['factoryOptions']))
        old, new = car['factoryOptions'][slots[0]][:2]
        self.assertIn(new, car['factoryColors'])
        result = garage.apply(b, dict(experimental=True, mmSwaps=[
            dict(key='00005001', put=[new], drop=[old])]))[0]
        after = garage.read(result)['vehicles'][0]
        self.assertEqual(after['factoryOptions'], car['factoryOptions'])
        self.assertEqual(after['mods']['words'], [new if w == old else w for w in car['mods']['words']])

    def test_fourth_paint_channel_preserves_three_layer_finish(self):
        import garagefactory as gf
        import garagepaint as paint
        model = 0x44623884
        base, highlight = (gf.OPTIONS[model][fl.hexid(garage.J(s))]
                           for s in ('paint4_colour', 'paint4_specular'))
        coat = paint.OFFER[0]
        words = (0x11111111, *paint.FINISHES[coat]['parts'], base[0], highlight[0], 0x22222222)
        source = _make_garage_save([dict(model=garage.MODELS[model]['name'], key=0x5001,
                                         spot=0, street=True, words=words)])
        car = garage.read(source)['vehicles'][0]
        self.assertEqual(car['paintFinish']['item'], fl.hexid(coat))
        self.assertIn(fl.hexid(base[1]), car['factoryColors'])
        changed = garage.apply(source, dict(experimental=True, mmSwaps=[
            dict(key='00005001', put=[fl.hexid(base[1])], drop=[fl.hexid(base[0])])]))[0]
        after = garage.read(changed)['vehicles'][0]
        self.assertEqual(after['paintFinish'], car['paintFinish'])
        self.assertIn(fl.hexid(highlight[0]), after['mods']['words'])
        self.assertEqual(after['factoryOptions'], car['factoryOptions'])

    def test_factory_finish_keeps_its_layer_and_excludes_duplicate_words(self):
        import garagefactory as gf
        import garagepaint as paint
        model, slot = 0x45990315, fl.hexid(garage.J('paint4_type'))
        choices = gf.OPTIONS[model][slot]
        self.assertTrue(set(choices).isdisjoint(paint.PART_ITEM))
        vehicle = dict(model=garage.MODELS[model]['name'], key=0x5001, spot=0, street=True,
                       words=(0x11111111, choices[0], 0x22222222))
        car = garage.read(_make_garage_save([vehicle]))['vehicles'][0]
        self.assertEqual(car['factoryLists'][slot], 'Paint 4 · finish')
        self.assertEqual(car['factoryOptions'][slot], list(map(fl.hexid, choices)))
        self.assertTrue(all(fl.hexid(w) in car['factoryNames'] for w in choices))
        duplicate = dict(vehicle, words=vehicle['words'] + (choices[1],))
        self.assertNotIn(slot, garage.read(_make_garage_save([duplicate]))['vehicles'][0].get('factoryOptions', {}))

    def test_factory_livery_preserves_unknown_words_and_excludes_conflicts(self):
        import garagefactory as gf
        model, slot = 0x05071B2D, '805d8f10'
        choices = gf.OPTIONS[model][slot]
        conflict = 0x081698FC
        self.assertIn(conflict, gf.GROUPS[slot])
        self.assertNotIn(conflict, choices)
        vehicle = dict(model='duster2', key=0x5001, spot=0, street=True)
        for word in choices:
            source = _make_garage_save([dict(vehicle, words=(0x11111111, word, 0x22222222))])
            car = garage.read(source)['vehicles'][0]
            self.assertEqual(car['factoryOptions'][slot], list(map(fl.hexid, choices)))
            self.assertIn(fl.hexid(word), car['factoryNames'][fl.hexid(word)])
        for words in ((conflict,), (conflict, choices[0])):
            source = _make_garage_save([dict(vehicle, words=(0x11111111, *words, 0x22222222))])
            car = garage.read(source)['vehicles'][0]
            self.assertNotIn(slot, car.get('factoryOptions', {}))

    def test_exhaust_and_bodywork_are_separate_from_engine_wear(self):
        import garagefactory as gf
        model = 0x17420102
        exhaust, body = (fl.hexid(garage.J(s)) for s in ('wear_exhaust', 'wear_bodywork'))
        options = gf.OPTIONS[model]
        self.assertEqual(len(options[exhaust]), 6)
        self.assertFalse(set(options[body]) & {0x6E9491E1, 0xA3D6FC65, 0x6E7F91B3})
        engine = next(iter(gf.GROUPS['wear_engine']))
        old, new = options[exhaust][:2]
        vehicle = dict(model=garage.MODELS[model]['name'], key=0x5001, spot=0, street=True,
                       words=(0x11111111, old, engine, options[body][0], 0x22222222))
        b = _make_garage_save([vehicle])
        car = garage.read(b)['vehicles'][0]
        self.assertEqual(car['factoryLists'][exhaust], 'Exhaust wear')
        self.assertIn('code', car['factoryNames'][fl.hexid(options[body][0])])
        result = garage.apply(b, dict(experimental=True, mmSwaps=[
            dict(key='00005001', put=[fl.hexid(new)], drop=[fl.hexid(old)])]))[0]
        after = garage.read(result)['vehicles'][0]
        self.assertIn(fl.hexid(engine), after['mods']['words'])
        self.assertEqual(after['factoryOptions'][body], car['factoryOptions'][body])

    def test_badge_and_handle_conflicting_definitions_are_excluded(self):
        import garagefactory as gf
        model, badge, handle = 0x0A90ED5C, '341c88ca', '35c7e31d'
        rows = gf.OPTIONS[model]
        self.assertEqual(len(rows[badge]), 29)
        self.assertEqual(len(rows[handle]), 33)
        for slot in (badge, handle):
            excluded = gf.GROUPS[slot].difference(rows[slot])
            self.assertTrue(excluded)
            bad = next(iter(excluded))
            words = (0x11111111, rows[slot][0], bad, 0x22222222)
            vehicle = dict(model=garage.MODELS[model]['name'], key=0x5001, spot=0, street=True, words=words)
            car = garage.read(_make_garage_save([vehicle]))['vehicles'][0]
            self.assertNotIn(slot, car.get('factoryOptions', {}))

    def test_extra_induction_is_model_specific_and_blocks_duplicate_turbo(self):
        def read(model, words=(), kids=()):
            fixture = dict(model=model, key=0x5001, spot=0, kids=kids,
                           words=(0x11111111, *words, 0x22222222))
            source = _make_garage_save([fixture])
            return source, garage.read(source)['vehicles'][0]

        self.assertNotIn('extraInduction', read('dominator')[1])
        self.assertNotIn('extraInduction', read('patriot3', (0xD8008477, 0xE80A248A))[1])
        slot = garage.J('slotid_vmod_patriot3_base_induction')
        self.assertNotIn('extraInduction', read('patriot3', kids=[(slot, 0xD543D54B)])[1])
        for word in (0xD8008477, 0xE80A248A):
            source, car = read('patriot3', (word,))
            self.assertTrue(car['extraInduction'])
            self.assertIn('turbo', car['upgrades']['blocked'])
            with self.assertRaisesRegex(fl.FeatureError, 'slot_in_use'):
                garage.apply(source, dict(upgrades=[dict(key='00005001', add=['turbo'])]))

    def test_interior_respray_checks_only_its_own_inventory_group(self):
        import garagefactory as gf
        model, steering, pedals = 0x44623884, '578961cd', '2a8f6816'
        choices = gf.OPTIONS[model]
        saved = (0x11111111, choices[steering][0], choices[pedals][0], 0x22222222)
        vehicle = dict(model=garage.MODELS[model]['name'], key=0x5001, spot=0, street=True, words=saved)
        source = _make_garage_save([vehicle])
        car = garage.read(source)['vehicles'][0]
        self.assertEqual(car['factoryLists'][steering], 'Interior Steering Respray')
        self.assertTrue(all(w in car['factoryNames'] for w in car['factoryOptions'][steering]))
        occupied = dict(vehicle, kids=[(0x12345678, next(iter(gf.ITEMS[steering])))])
        after = garage.read(_make_garage_save([occupied]))['vehicles'][0]
        self.assertNotIn(steering, after['factoryOptions'])
        self.assertEqual(after['factoryOptions'][pedals], car['factoryOptions'][pedals])

    def test_surface_requires_one_recognised_word(self):
        model, slot = 0x2a54c47d, '49761481'
        def read(*words):
            vehicle = dict(model=garage.MODELS[model]['name'], key=0x5001, spot=0, street=True, words=words)
            return garage.read(_make_garage_save([vehicle]))['vehicles'][0]
        car = read(0xc2461d69)
        self.assertEqual(car['factoryLists'][slot], 'Surface da8fc088')
        self.assertEqual(len(car['factoryOptions'][slot]), 6)
        self.assertIn('Tertiary paint link', str(car['factoryNames']['4d2bb33a']))
        for words in [(0x11111111,), (0x4d2bb33a, 0xc2461d69)]:
            self.assertNotIn(slot, read(*words).get('factoryOptions', {}))

    @unittest.skipUnless(shutil.which('node'), 'requires Node')
    def test_factory_windscreen_replaced_by_tint_or_kit(self):
        code = FINISH_LAYERS + BUILD + section('  const stLightSaved =', '  // what is on now:') + section(
            '  function stLightPick(', '  // Use swatches only')
        subprocess.run(['node'], input=code + """
const assert=require('node:assert/strict');
const ST_LIGHT_SLOT={}, stLightKind=w=>w===2?'gB':null;
const store={},stLamp=()=>null,pmStore=()=>store,pmDropEmpty=()=>{},gaTidy=()=>{};
const car={kind:'car',v:{mods:{words:['d5cb132d','63372268','ae53da7b','11111111']}}};
stLightPick({file:'fixture'},car,'gA',0x19f49b7b);
assert.deepEqual(store['mg:lt:gA'].drop,['d5cb132d']);
stLightPick({file:'fixture'},car,'gB',0xfc5dd4bb);
stLightPick({file:'fixture'},car,'gC',0x6a8052c9);
assert.deepEqual(store['mg:lt:gB'].drop,['63372268']);
assert.deepEqual(store['mg:lt:gC'].drop,['ae53da7b']);
stLightPick({file:'fixture'},car,'gk',4);
assert.deepEqual(store['mg:lt:gk'].drop,['d5cb132d','63372268','ae53da7b']);
assert(!store['mg:lt:gA']);
""", text=True, check=True)

    def test_stock_windscreen_preserves_unrelated_words(self):
        vehicle = dict(model=garage.MODELS[0x5f677ec0]['name'], key=0x5001, spot=0, street=True,
                       words=(0x11111111, 0xd5cb132d, 0x22222222))
        source = _make_garage_save([vehicle])
        car = garage.read(source)['vehicles'][0]
        self.assertEqual(car['factoryOptions']['a008b82c'], ['408276de', 'd5cb132d'])
        self.assertNotIn('d5cb132d', car.get('factoryColors', {}))
        edit = dict(key='00005001', put=['408276de'], drop=['d5cb132d'])
        changed = garage.apply(source, dict(experimental=True, mmSwaps=[edit]))[0]
        self.assertEqual(garage.read(changed)['vehicles'][0]['mods']['words'],
                         ['11111111', '408276de', '22222222'])

    def test_factory_side_glass_keeps_rear_default(self):
        car = dict(model=garage.MODELS[0x0273c534]['name'], key=0x5001, spot=0, street=True,
                   words=(0x63372268, 0xae53da7b, 0x11111111))
        source = _make_garage_save([car])
        before = garage.read(source)['vehicles'][0]
        self.assertIn('63372268', before['factoryOptions']['8eca95b0'])
        edit = dict(key='00005001', put=['876f6d18'], drop=['63372268'])
        output = garage.apply(source, dict(experimental=True, mmSwaps=[edit]))[0]
        after = garage.read(output)['vehicles'][0]
        self.assertEqual(after['mods']['words'], ['876f6d18', 'ae53da7b', '11111111'])
        self.assertEqual(after['factoryOptions']['a6c3459d'], before['factoryOptions']['a6c3459d'])

    def test_reflected_highlight_with_packed_swatch(self):
        car = dict(model=garage.MODELS[0x0a90ed5c]['name'], key=0x5001, spot=0, street=True,
                   words=(0x11111111, 0x49766c84, 0x22222222))
        source = _make_garage_save([car])
        before = garage.read(source)['vehicles'][0]
        self.assertIn('#4B5056', before['factoryNames']['49766c84'])
        self.assertEqual(before['factoryColors']['49766c84'], '4b5056')
        self.assertIn('28e9af9e', before['factoryColors'])
        self.assertEqual(len(before['factoryOptions']['7f520968']), 9)

    @unittest.skipUnless(shutil.which('node'), 'requires Node')
    def test_packed_swatch_requires_matching_library_layer_and_id(self):
        code = section('  function stHighlight(', '  // a paint kind')
        subprocess.run(['node'], input=code + """
const assert=require('node:assert/strict'),MMHQ={game:{v:10}};
const pt={spec:[],w:{S:[[],[],[]]}};
pt.spec[199]=['',''];pt.w.S[2][199]=0x49766c84;
assert.deepEqual(stHighlight(pt,'S',199),['4b5056','']);
assert.deepEqual(pt.spec[199],['','']);
MMHQ.game.v=11;assert.equal(stHighlight(pt,'S',199),pt.spec[199]);
MMHQ.game.v=10;pt.w.S[2][199]=1;assert.equal(stHighlight(pt,'S',199),pt.spec[199]);
pt.w.S[2][199]=0x49766c84;pt.spec[199]=['abcdef','Custom'];
assert.equal(stHighlight(pt,'S',199),pt.spec[199]);
""", text=True, check=True)

    def test_factory_print_groups_have_distinct_ids_and_keep_other_words(self):
        car = dict(model=garage.MODELS[0x270b486f]['name'], key=0x5001, spot=0, street=True,
                   words=(0x11111111, 0x03020a48, 0x22222222))
        source = _make_garage_save([car])
        before = garage.read(source)['vehicles'][0]
        choices = before['factoryOptions']['39352203']
        self.assertEqual(len(choices), 7)
        for word in choices:
            self.assertIn(word, before['factoryNames'][word])
        edit = dict(key='00005001', put=['5d6ae39a'], drop=['03020a48'])
        changed = garage.apply(source, dict(experimental=True, mmSwaps=[edit]))[0]
        after = garage.read(changed)['vehicles'][0]
        self.assertEqual(after['mods']['words'], ['11111111', '5d6ae39a', '22222222'])
        self.assertEqual(after['factoryOptions']['39352203'], choices)

    def test_deck_material_requires_unambiguous_existing_word(self):
        def read(*words):
            car = dict(model=garage.MODELS[0x02e19879]['name'], key=0x5001, spot=0, street=True, words=words)
            return garage.read(_make_garage_save([car]))['vehicles'][0]
        before = read(0x088e5ee5)
        self.assertEqual(before['factoryOptions']['785eda9f'], ['088e5ee5', '88026f18'])
        self.assertNotEqual(before['factoryNames']['088e5ee5'], before['factoryNames']['88026f18'])
        for words in [(0x63e8bec5,), (0x63e8bec5, 0x088e5ee5)]:
            self.assertNotIn('785eda9f', read(*words).get('factoryOptions', {}))

    def test_cabin_materials_follow_their_own_textiles_and_slots(self):
        def read(model, words, kids=()):
            data = _make_garage_save([dict(model=model, key=0x5001, spot=0, street=True,
                                            words=words, kids=list(kids))])
            return garage.read(data)['vehicles'][0].get('factoryOptions', {})
        wheel, dash = '578961cd', '72c8fc3a'
        textile = (0xaf1f7f10, 0xbeeaae72, 0x2e64f7b5, 0xbbcb332c)
        saved = (0x67b361ec, 0x1812f664)
        options = read('cretacean', saved + textile)
        self.assertEqual(options[wheel][:6], ['34989169', '53ae062a', '67b361ec', '6b42d88c', 'bba5933d', 'f317660f'])
        self.assertEqual(options[wheel][6:], ['e96a9aab', 'ed882a15'])
        self.assertEqual(len(options[dash]), 10)
        self.assertIn('34989169', options[wheel])
        self.assertIn('45555cf5', options[dash])
        self.assertNotIn('45555cf5', options[wheel])
        missing = read('cretacean', saved + textile[1:])
        self.assertNotIn('34989169', missing[wheel])
        self.assertIn('53ae062a', missing[wheel])
        self.assertNotIn('45555cf5', missing[dash])
        occupied = read('cretacean', saved + textile, [(0x12345678, 0x4e7adeef)])
        self.assertNotIn(wheel, occupied)
        self.assertEqual(occupied[dash], options[dash])
        truck = read('tiptruck', (0xe07e9b46, 0x985e669d, 0xb72c8297, 0x97452b3f, 0x1aef47c7))
        self.assertEqual(truck['568c4dc1'], ['e07e9b46', 'ebf8b742', '53796e68'])
        roof = read('phantom3', (0x4ba5b062, 0xa4ee90aa, 0xbaddc54b, 0x3da2e72a, 0xf8c1628f))
        self.assertEqual(len(roof['10d5fcf9']), 13)
        self.assertEqual(roof['10d5fcf9'][:2], ['4ba5b062', '708876eb'])

    def test_pane_routing_follows_saved_transmission_and_original_inventory(self):
        def save(words, model='flatdeck', kids=()):
            return _make_garage_save([dict(model=model, key=0x5001, spot=0, street=True,
                                            words=words, kids=list(kids))])
        def options(data):
            return garage.read(data)['vehicles'][0].get('factoryOptions', {}).get('1466f110', [])
        channels = (0xd5cb132d, 0x63372268, 0xae53da7b)
        route = (0x951d9c0c,)
        full = channels + route
        self.assertEqual(options(save(full)), ['951d9c0c', '68db4388', 'b370d8b2'])
        self.assertEqual(options(save(full, 'towtruck')), ['951d9c0c', '68db4388'])
        self.assertEqual(options(save(channels[:2] + route)), ['951d9c0c', '68db4388'])
        self.assertEqual(options(save(full + (0x63372268,))), ['951d9c0c', 'b370d8b2'])
        for bad in (channels, channels[1:] + route, full + route, full + (0x085f7239,), channels + (0x085f7239,)):
            self.assertFalse(options(save(bad)))
        for kid in [(0x12345678, 0x085f7239),
                    (garage.J('slotid_vmod_flatdeck_base_window_tint_f_windscreen'), 0x12345678)]:
            self.assertFalse(options(save(full, kids=[kid])))
        original = save((0x11111111, *full, 0x2b1c3691, 0x22222222))
        edit = dict(key='00005001', put=['2fa4bf9e', '68db4388'], drop=['951d9c0c', '2b1c3691'])
        changed = garage.apply(original, dict(experimental=True, mmSwaps=[edit]))[0]
        self.assertEqual(garage.read(changed)['vehicles'][0]['mods']['words'],
                         ['11111111', 'd5cb132d', '63372268', 'ae53da7b', '68db4388', '2fa4bf9e', '22222222'])
        edit['put'], edit['drop'] = edit['drop'], edit['put']
        restored = garage.apply(changed, dict(experimental=True, mmSwaps=[edit]))[0]
        self.assertEqual(garage.read(restored)['vehicles'][0]['mods'], garage.read(original)['vehicles'][0]['mods'])

    def test_kit_engine_wear_has_one_source(self):
        import garagewear
        def make(*parts):
            return _make_garage_save([dict(model='muckspreader', key=0x5001, spot=0, street=True,
                                            words=(0x11111111, *parts, 0x00adcc14, 0x22222222))])
        def edit(save, put, drop):
            swap = dict(key='00005001', put=put, drop=drop)
            return garage.apply(save, dict(experimental=True, mmSwaps=[swap]))[0]
        def options(b):
            return garage.read(b)['vehicles'][0]
        parent, state, other = 'd1d0540c', '1a082a9e', '73070847'
        single, kit, mixed = make(0x1a082a9e), make(0xd1d0540c), make(0xd1d0540c, 0x1a082a9e)
        self.assertIn(other, options(single)['factoryOptions']['wear_engine'])
        self.assertIn(parent, options(single)['wearParents']['wear_engine'])
        for save in (kit, mixed):
            self.assertNotIn('wear_engine', options(save).get('factoryOptions', {}))
        for save, put, drop in [(mixed, [other], [state]), (single, [parent], []),
                                (single, [parent, other], [state]), (kit, [state], []),
                                (kit, ['fc8278d1'], []), (kit, ['4cc73b1c'], [])]:
            with self.assertRaisesRegex(fl.FeatureError, 'mod_slot_locked'):
                edit(save, put, drop)
        for w in garagewear.ENGINE_PARENTS:
            self.assertTrue(garagewear.engine_conflict([0x1a082a9e], [w, 0x1a082a9e]))
        self.assertEqual(options(edit(kit, [state], [parent]))['mods']['words'], options(single)['mods']['words'])
        self.assertEqual(options(edit(single, [parent], [state]))['mods']['words'], options(kit)['mods']['words'])
        untouched = options(edit(mixed, ['33333333'], ['11111111']))['mods']['words']
        self.assertEqual(untouched, ['33333333', parent, state, '00adcc14', '22222222'])

    def test_wear_parts_keep_inventory_and_do_not_repair_a_vehicle(self):
        import garagewear
        def make(model, words, kids=()):
            return _make_garage_save([dict(model=model, key=0x5001, spot=0, street=True,
                                            words=words, kids=list(kids))])
        def options(data):
            return garage.read(data)['vehicles'][0].get('factoryOptions', {})
        slot = 'wear_engine'
        first = make('deviant', (0x11111111, 0x73070847, 0x22222222))
        self.assertEqual(options(first)[slot], ['73070847', '4cc73b1c', '1a082a9e', '0e5202d6', '860437f9'])
        self.assertEqual(garage.read(first)['vehicles'][0]['factoryNames']['860437f9'], 'State 5 · 860437f9')
        self.assertNotIn(slot, options(make('deviant', (0x00adcc14,))))
        self.assertNotIn(slot, options(make('deviant', (0x73070847, 0x4cc73b1c))))
        for kid in [(0x12345678, 0xa51b8006), (garage.J('slotid_vmod_deviant_base_wear_engine'), 0x12345678)]:
            self.assertNotIn(slot, options(make('deviant', (0x73070847,), [kid])))
        edit = dict(key='00005001', put=['860437f9'], drop=['73070847'])
        after = garage.apply(first, dict(experimental=True, mmSwaps=[edit]))[0]
        self.assertEqual(garage.read(after)['vehicles'][0]['mods']['words'], ['11111111', '860437f9', '22222222'])
        edit['drop'], edit['put'] = edit['put'], edit['drop']
        restored = garage.apply(after, dict(experimental=True, mmSwaps=[edit]))[0]
        self.assertEqual(options(first), options(restored))
        duster = options(make('duster', (0x16f1ee64, 0xe04db9f2)))
        self.assertEqual(len(duster['wear_tires']), 6)
        self.assertEqual(len(duster['wear_wheels']), 5)
        self.assertFalse(set(duster['wear_tires']) & set(duster['wear_wheels']))
        self.assertEqual(options(make('wastelander', (0x577e1180,)))['wear_truckbed'],
                         ['577e1180', 'e92e5577', '6e964f51'])
        self.assertIn('853bb5c3', options(make('phantom3', (0x2b2c47f5,)))['wear_interior'])
        for group in garagewear.STATES.values():
            self.assertEqual(len(set(group)), 6)

    def test_tint_channel_assignment_preserves_glass_value(self):
        car = dict(model=garage.MODELS[0x0273c534]['name'], key=0x5001, spot=0, street=True,
                   words=(0x63372268, 0x2b1c3691, 0x11111111))
        source = _make_garage_save([car])
        before = garage.read(source)['vehicles'][0]
        self.assertIn('channel B', before['factoryLists']['8eca95b0'])
        self.assertIn('channel A', before['factoryNames']['2b1c3691'])
        self.assertIn('channel B', before['factoryNames']['3d6b5b2b'])
        edit = dict(key='00005001', put=['3d6b5b2b'], drop=['2b1c3691'])
        changed = garage.apply(source, dict(experimental=True, mmSwaps=[edit]))[0]
        self.assertEqual(garage.read(changed)['vehicles'][0]['mods']['words'],
                         ['63372268', '3d6b5b2b', '11111111'])
        car['kids'] = [(0x12345678, 0xb619146c)]
        locked = garage.read(_make_garage_save([car]))['vehicles'][0]
        self.assertNotIn('75139cd6', locked.get('factoryOptions', {}))

    @unittest.skipUnless(shutil.which('node'), 'requires Node')
    def test_pane_aliases_require_the_model_slot_and_keep_both_ids(self):
        code = GAME + section('  const ST_FACTORY_ZONE =', '  const stLightKind =')
        subprocess.run(['node'], input=code + """
const assert=require('node:assert/strict'),T=String,ST_ZT={B:'Front window tint'};
const MMHQ={game:{v:10,tint:{},zone:{[0xb619146c]:['fs','B']}}};
const stLightOpts=()=>[[0xb619146c,'shared',null,'B']];
const words=new Map([[0x3d6b5b2b,0x75139cd6]]),M={d:{optCat:words}};
assert.deepEqual(stPaneChoices(M,'zfs').map(o=>o[0]),[0xb619146c,0x3d6b5b2b]);
assert.equal(stPaneChoices(M,'zrs').length,1);
words.clear();assert.equal(stPaneChoices(M,'zfs').length,1);
MMHQ.game.v=11;assert.equal(stWindowZone(0x3d6b5b2b),undefined);
MMHQ.game.zone[0x3d6b5b2b]=['rw','C'];
assert.deepEqual(stWindowZone(0x3d6b5b2b),['rw','C']);
""", text=True, check=True)

    @unittest.skipUnless(shutil.which('node'), 'requires Node')
    def test_pane_transfer_drops_only_the_target_pane(self):
        code = FINISH_LAYERS + GAME + section('  const ST_FACTORY_ZONE =', '  const stLightKind =')
        code += section('  function stLightPick(', '  // Use swatches only')
        subprocess.run(['node'], input=code + """
const assert=require('node:assert/strict'),T=String,ST_ZT={B:'Front window tint'};
const MMHQ={data:{},game:{v:10,tint:{},zone:{[0xb619146c]:['fs','B'],[0x085f7239]:['ws','A']}}};
const stLightOpts=()=>[[0xb619146c,'shared',null,'B']],mmHqCar=()=>null;
const stLightKind=w=>stWindowZone(w)?'z'+stWindowZone(w)[0]:null;
const stLamp=()=>null,stLightSaved=()=>[],pmDropEmpty=()=>{},gaTidy=()=>{};
for(const kind of ['add','model']){
 const store={};globalThis.pmStore=()=>store;
 const pick=w=>stLightPick({file:'fixture'},{kind},'zfs',w);
 assert.equal(pick(0x085f7239),false);
 pick(0xb619146c);
 assert.deepEqual(store['mg:lt:zfs'].drop,['3d6b5b2b']);
 pick(0xb619146c);assert.deepEqual(store,{});
}
""", text=True, check=True)

    def test_surface_and_emblem_options_are_model_specific(self):
        def read(model, word):
            car = dict(model=garage.MODELS[model]['name'], key=0x5001, spot=0, street=True,
                       words=(0x11111111, word, 0x22222222))
            return garage.read(_make_garage_save([car]))['vehicles'][0]
        surface = read(0x0273c534, 0x9db38884)
        self.assertIn('08618852', surface['factoryOptions']['8a6e4ee1'])
        self.assertIn('63fbfa74', surface['factoryNames']['08618852'])
        emblem = read(0x0a90ed5c, 0x4ec0d3be)
        self.assertEqual(emblem['factoryOptions']['39cb466b'], ['4ec0d3be', '5cc4efc6'])
        self.assertIn('print command', emblem['factoryNames']['4ec0d3be'])
        self.assertNotIn('39cb466b', read(0x0273c534, 0x4ec0d3be).get('factoryOptions', {}))

    def test_expanded_truck_print_lists_reject_unresolved_feature(self):
        def read(word):
            car = dict(model=garage.MODELS[0x35ed670b]['name'], key=0x5001, spot=0, street=True,
                       words=(0x11111111, word, 0x22222222))
            return garage.read(_make_garage_save([car]))['vehicles'][0]
        import garagefactory as gf
        choices = gf.OPTIONS[0x35ed670b]['573f2ff0']
        self.assertEqual(len(choices), 120)
        self.assertNotIn(0xfacf1933, choices)
        before = read(choices[0])
        self.assertEqual(len(before['factoryOptions']['573f2ff0']), 120)
        self.assertNotIn('573f2ff0', read(0xfacf1933).get('factoryOptions', {}))

    @unittest.skipUnless(shutil.which('node'), 'requires Node')
    def test_unnamed_paint_pair_keeps_manual_highlight(self):
        code = FINISH_LAYERS + section('  const ST_UNNAMED_HIGHLIGHTS =', '  // Use swatches only')
        subprocess.run(['node'], input=code + """
const assert=require('node:assert/strict'), store={};
const stLamp=()=>null,pmStore=()=>store,stLightSaved=()=>[],pmDropEmpty=()=>{},gaTidy=()=>{};
const stLightOpts=k=>k==='pPc'?[[0x311c7357,'#25282E']]:[[0xc922f5e4,'#45474C'],[7,'Other']];
const pick=(k,w)=>stLightPick({file:'fixture'},{kind:'model'},k,w);
pick('pPc',0x311c7357);
assert.deepEqual(store['mg:lt:pPs'].put,['c922f5e4']);
pick('pPs',7);pick('pPc',0x311c7357);
assert.deepEqual(store['mg:lt:pPs'].put,['00000007']);
assert(!store['mg:lt:pPc']);
""", text=True, check=True)

    @unittest.skipUnless(shutil.which('node'), 'requires Node')
    def test_paint_search_matches_catalogue_ids_and_swatch_values_only(self):
        code = HEX + section('  const ST_FLAKES =', '  let stPtMemo') + section('  function stLightList(', '  // what the 3D view draws of them')
        subprocess.run(['node'], input=code + """
const assert=require('node:assert/strict'), ST={light:'pPc'}, T=x=>x==='Copper'?'Kupfer':x, ic=()=>'', nf=new Intl.NumberFormat('en');
const ST_RIM_GRP=['Rims','',[]], ST_LIGHT=[['Lamps','',[['lf','Front']]]],ST_PAINT_GRP=['Paint','',[['pPc','Primary']]],ST_DOOR_GRP=['Door','',[]];
const stLamp=()=>null,stLightNow=()=>null,stLightSaved=()=>[],stLightNone=()=>'',pmWrites=()=>true;
const esc=x=>String(x).replaceAll('<','&lt;').replaceAll('"','&quot;');
const palette=[[1,'Copper','ab6420'],[2,'Black','123456'],[3,'Black','ab6420'],[4,'Red','000004'],
               [5,'Blue','000005'],[6,'Green','000006']];
const stLightFor=()=>palette;
const html=q=>{ST.q=q;return stLightList({file:'fixture'},{kind:'model'},{});};
const ids=q=>[...html(q).matchAll(/data-w="([0-9]+)"/g)].map(m=>Number(m[1]));
for(const mode of [true,false]){
 ST.swList=mode;
 assert.deepEqual(ids('  #AB6420 '),[1,3]);
 assert.deepEqual(ids('0x00000003'),[3]);
 assert.deepEqual(ids('00000002'),[2]);
 assert.deepEqual(ids('Copper'),[1]);
 assert.deepEqual(ids('kupfer'),[1]);
 assert.deepEqual(ids('#002244'),[]);
 assert.deepEqual(ids(''),[1,2,3,4,5,6]);
 assert(!html('"><script>').includes('<script>'));
 assert(html('Black').includes('00000002')&&html('Black').includes('00000003'));
 ST.light='lf';assert(!html('Red').includes('data-st-q'));
 assert.deepEqual(ids('ignored'),[1,2,3,4,5,6]);ST.light='pPc';
}
""", text=True, check=True)

    def test_material_choices_keep_originals_and_require_a_single_matching_control(self):
        import garagefactory as gf
        def read(model, *words, kids=()):
            vehicle = dict(model=garage.MODELS[model]['name'], key=0x5001, spot=0, street=True,
                           words=(0x11111111, *words, 0x22222222), kids=list(kids))
            return garage.read(_make_garage_save([vehicle]))['vehicles'][0].get('factoryOptions', {})

        m, slot = 0x0273c534, '2d2757fb'
        choices = ['336fce27', 'dc603878', '44bf1dc8', '52890b94', 'b2cd5229', 'b79f63ea']
        extended = choices + ['33461995', 'a00caca8', 'a0a4f35b']
        self.assertEqual([f'{w:08x}' for w in gf.OPTIONS[m][slot]], choices)
        for word in extended:
            self.assertEqual(read(m, int(word, 16))[slot], extended)
        self.assertIn('04255101', read(m, 0xe044185c)['36b46b15'])
        self.assertNotIn(slot, read(m, 0xdc603878, 0x44bf1dc8))
        self.assertNotIn(slot, read(m, 0x44bf1dc8, kids=[(0x12345678, next(iter(gf.ITEMS[slot])))]))
        self.assertNotIn('578de5e6', read(0x69f61675, 0x578ab018))

    def test_surface_assignment_requires_its_base_spec_and_no_child(self):
        import garagefactory as gf
        model, slot = 0x0273c534, '3cd412b5'
        vehicle = dict(model=garage.MODELS[model]['name'], key=0x5001, spot=0, street=True,
                       words=(0x11111111, 0x4db985a8, 0x22222222))
        before = garage.read(_make_garage_save([vehicle]))['vehicles'][0]
        self.assertEqual(len(before['factoryOptions'][slot]), 11)
        self.assertIn('7786d3be', before['factoryNames']['1fc9b362'])
        vehicle['kids'] = [(0x12345678, next(iter(gf.ITEMS[slot])))]
        locked = garage.read(_make_garage_save([vehicle]))['vehicles'][0]
        self.assertNotIn(slot, locked.get('factoryOptions', {}))

    def test_surface_link_requires_its_base_spec_and_no_child(self):
        import garagefactory as gf
        model, slot = 0x0273c534, '138849d7'
        vehicle = dict(model=garage.MODELS[model]['name'], key=0x5001, spot=0, street=True,
                       words=(0x11111111, 0xe61c2f0f, 0x22222222))
        before = garage.read(_make_garage_save([vehicle]))['vehicles'][0]
        self.assertEqual(len(before['factoryOptions'][slot]), 9)
        self.assertIn('d10f6a14', before['factoryNames']['7fe90661'])
        vehicle['kids'] = [(0x12345678, next(iter(gf.ITEMS[slot])))]
        locked = garage.read(_make_garage_save([vehicle]))['vehicles'][0]
        self.assertNotIn(slot, locked.get('factoryOptions', {}))

    def test_expanded_tertiary_palette_preserves_original_and_stock(self):
        def read(*words):
            vehicle = dict(model=garage.MODELS[0x02e19879]['name'], key=0x5001, spot=0, street=True,
                           words=(0x11111111, *words, 0x22222222))
            return garage.read(_make_garage_save([vehicle]))['vehicles'][0]
        slot = '5a3d8325'
        for part in (0x24104e0c, 0x4984b450, 0x622b6545):
            car = read(part)
            self.assertTrue({'24104e0c', '4984b450', '622b6545'} <= set(car['factoryOptions'][slot]))
            self.assertEqual(car['factoryColors']['4984b450'], '4a4c4e')
        self.assertNotIn(slot, read(0x4984b450, 0x622b6545).get('factoryOptions', {}))

    def test_hq_finish_links_require_an_unambiguous_saved_rim_channel(self):
        import garagefactory as gf
        model, slot = 0x00abb0c0, '37f76518'
        vehicle = dict(model=garage.MODELS[model]['name'], key=0x5001, spot=0, street=True,
                       words=(0x11111111, 0x04a1fd8d, 0x22222222))
        def read():
            return garage.read(_make_garage_save([vehicle]))['vehicles'][0]
        car = read()
        self.assertEqual(car['factoryOptions'][slot], ['04a1fd8d', '7164e020'])
        self.assertEqual(car['factoryColors']['04a1fd8d'], '570900')
        self.assertNotIn('dd63a61f', car['factoryOptions'])
        vehicle['kids'] = [(0x12345678, next(iter(gf.ITEMS[slot])))]
        self.assertNotIn(slot, read().get('factoryOptions', {}))

    def test_watercraft_markings_keep_leading_zero_and_require_writable_model(self):
        def read(model, word):
            car = dict(model=garage.MODELS[model]['name'], key=0x5001, spot=0, street=True,
                       words=(0x11111111, word, 0x22222222))
            return garage.read(_make_garage_save([car]))['vehicles'][0]
        slot = '1a98695d'
        before = read(0x17df5ec2, 0x7de3d86b)
        self.assertIn('443fdf31', before['factoryOptions'][slot])
        self.assertIn('VD 0852 74', before['factoryNames']['443fdf31'])
        self.assertIn('7de3d86b', read(0x17df5ec2, 0x443fdf31)['factoryOptions'][slot])
        self.assertNotIn(slot, read(0xc1ce1183, 0x2cf1b095).get('factoryOptions', {}))

    def test_existing_truck_print_lists_retain_original_values(self):
        def read(model, word):
            car = dict(model=garage.MODELS[model]['name'], key=0x5001, spot=0, street=True,
                       words=(0x11111111, word, 0x22222222))
            return garage.read(_make_garage_save([car]))['vehicles'][0]
        slot = '573f2ff0'
        for model, original in [(0x2954a08a, 0xef9a3d15), (0xb12314e0, 0xd9625c10)]:
            car = read(model, original)
            choices = car['factoryOptions'][slot]
            self.assertEqual(len(choices), 120)
            self.assertIn(fl.hexid(original), choices)
            self.assertTrue(all('print command' in car['factoryNames'][w] for w in choices))
        for model, word in [(0x02e19879, 0xfacf1933), (0x7a61b330, 0x8aee22ee)]:
            self.assertNotIn(slot, read(model, word).get('factoryOptions', {}))

    def test_frame_finishes_share_the_original_slot_and_exclude_disagreements(self):
        import garagefactory as gf
        slot = 'respray_truckbed_frame'
        self.assertEqual(garage.J(slot), 0xde43a4a7)
        vehicle = dict(model='iota', key=0x5001, spot=0, street=True,
                       words=(0x11111111, 0x344dfa2a, 0x22222222))
        car = garage.read(_make_garage_save([vehicle]))['vehicles'][0]
        self.assertNotIn('de43a4a7', car['factoryOptions'])
        options = car['factoryOptions'][slot]
        self.assertIn('be0c4728', options)
        self.assertIn('Primary paint link', car['factoryNames']['be0c4728'])
        self.assertFalse({'0ffeb7e8', 'b155f96b'}.intersection(options))
        vehicle['kids'] = [(0x12345678, next(iter(gf.ITEMS[slot])))]
        locked = garage.read(_make_garage_save([vehicle]))['vehicles'][0]
        self.assertNotIn(slot, locked.get('factoryOptions', {}))

    def test_watercraft_livery_extends_the_named_list_only(self):
        def read(word):
            car = dict(model='squalo', key=0x5001, spot=0, street=True,
                       words=(0x11111111, word, 0x22222222))
            return garage.read(_make_garage_save([car]))['vehicles'][0]
        for word in (0x4488c076, 0x174b11a7):
            choices = read(word)['factoryOptions']
            self.assertNotIn('805d8f10', choices)
            self.assertTrue({'4488c076', '174b11a7'} <= set(choices['livery']))
            self.assertEqual(len(choices['livery']), 4)
        self.assertNotIn('livery', read(0x25cabb3e).get('factoryOptions', {}))

    def test_saved_pattern_without_a_shop_entry_is_replaced_once(self):
        def build(*words):
            return _make_garage_save([dict(model='cypher', key=0x5001, spot=0, street=True, kids=[],
                                           words=(0x11111111, *words, 0x22222222))])
        def view(data):
            return garage.read(data)['vehicles'][0]['mods']
        factory, replacement = 0x45b1b20f, 0x9e397d63
        before = build(factory)
        self.assertEqual(view(before)['slots']['livery']['part'], '45b1b20f')
        self.assertNotIn(factory, garage.gmods.slots(0x68a5d1ef)['livery']['options'])
        change = dict(mods=[dict(key='00005001', set={'livery': '9e397d63'})], experimental=True)
        after = garage.apply(before, change)[0]
        self.assertEqual(view(after)['words'], ['11111111', '9e397d63', '22222222'])
        self.assertEqual(view(after)['slots']['livery']['item'], 'd0e4f703')
        self.assertEqual(garage.apply(after, change)[0], after)
        for parts in ((factory, replacement), (replacement, factory), (factory, factory)):
            held = build(*parts)
            self.assertTrue(view(held)['slots']['livery']['locked'])
            with self.assertRaises(fl.FeatureError):
                garage.apply(held, change)

    def test_shop_livery_replaces_a_saved_factory_only_word(self):
        model = garage.MODELS[0x44623884]['name']
        def build(*words, kids=()):
            return _make_garage_save([dict(model=model, key=0x5001, spot=0, street=True, kids=list(kids),
                                           words=(0x11111111, *words, 0x22222222))])
        def read(b):
            return garage.read(b)['vehicles'][0]
        before = build(0x422dd990)
        self.assertIn('aa7ebf71', read(before)['factoryOptions']['livery'])
        self.assertEqual(read(before)['mods']['slots']['livery']['part'], '422dd990')
        change = dict(mods=[dict(key='00005001', set={'livery': '200f293c'})], experimental=True)
        after = garage.apply(before, change)[0]
        self.assertEqual(read(after)['mods']['words'], ['11111111', '200f293c', '22222222'])
        self.assertEqual(garage.apply(after, change)[0], after)
        self.assertNotIn('livery', read(after).get('factoryOptions', {}))
        duplicate = read(build(0x422dd990, 0x200f293c))
        self.assertTrue(duplicate['mods']['slots']['livery']['locked'])
        self.assertNotIn('livery', duplicate.get('factoryOptions', {}))
        slot = garage.J('slotid_vmod_%s_base_livery' % model)
        held = read(build(0x422dd990, kids=[(slot, 0x12345678)]))
        self.assertNotIn('livery', held.get('factoryOptions', {}))

    def test_shop_livery_replaces_a_studio_shuttle_pattern(self):
        from unittest.mock import patch
        import test_garage_upgrades as fixtures

        def build(*words, model='shuttle'):
            return _make_garage_save([dict(model=model, key=0x5001, spot=0, street=True, kids=[],
                                           words=(0x11111111, *words, 0x22222222))])

        def read(b):
            return garage.read(b)['vehicles'][0]['mods']

        pattern = 0x0cc910bc
        source = build(pattern)
        self.assertEqual(read(source)['slots']['livery'],
                         dict(part='0cc910bc', item=None, locked=False))
        self.assertNotIn(pattern, garage.gmods.slots(0x875550ce)['livery']['options'])
        for target in ('0642d656', '1603a838'):
            change = dict(mods=[dict(key='00005001', set={'livery': target})], experimental=True)
            after = garage.apply(source, change)[0]
            self.assertEqual(read(after)['words'], ['11111111', target, '22222222'])
            self.assertEqual(garage.apply(after, change)[0], after)
            duplicate = build(pattern, int(target, 16))
            self.assertTrue(read(duplicate)['slots']['livery']['locked'])
        self.assertTrue(read(build(pattern, pattern))['slots']['livery']['locked'])
        self.assertNotEqual(read(build(pattern, model='bison'))['slots']['livery']['part'], '0cc910bc')

        record = fixtures.gp.record
        def other_spec(**kwargs):
            raw = bytearray(record(**kwargs))
            raw[16:20] = bytes(4)
            return bytes(raw)

        with patch.object(fixtures.gp, 'record', other_spec):
            other = build(pattern)
        car = garage.read(other)['vehicles'][0]
        self.assertEqual(car['recordSpec'], '00000000')
        self.assertFalse(car['modEdit'])
        self.assertIsNone(car['mods'])

    def test_layered_mule_livery_is_model_specific(self):
        def read(model, word):
            car = dict(model=model, key=0x5001, spot=0, street=True,
                       words=(0x11111111, word, 0x22222222))
            return garage.read(_make_garage_save([car]))['vehicles'][0]
        car = read('mule', 0xf0f3db78)
        self.assertEqual(set(car['factoryOptions']['livery']), {'17944126', 'f0f3db78'})
        self.assertEqual(car['mods']['slots']['livery']['part'], 'f0f3db78')
        self.assertNotIn('livery', read('mb210', 0xf0f3db78).get('factoryOptions', {}))
        self.assertNotIn('livery', read('packer', 0xf2db0ed0).get('factoryOptions', {}))

    @unittest.skipUnless(shutil.which('node'), 'requires Node')
    def test_coquette4_wrap_colour_keeps_showroom_paint_and_livery_priority(self):
        ui = Path(__file__).parents[1] / 'ui'
        src = (ui / 'viewer3d.js').read_text(encoding='utf-8')
        start = src.index('  mmApplyLook(')
        method = src[start:src.index('\n  }', start)+4]
        start = APP.index('  function mmHqPattern(')
        select = APP[start:APP.index('\n  }', start)+4]
        subprocess.run(['node'], input=select + '\nconst show={' + method + '};' + """
const assert=require('node:assert/strict');
const cat=0x805d8f10, w=0x985ba98b, factory=0x51ec62af, model='98f65a5e';
const d={optCat:new Map([[w,cat],[factory,cat]]),opts:{factory:{[cat]:factory}}};
const car={kind:'model',model}, saved={kind:'car',model,v:{model,recordSpec:'c5d61e8b',mods:{words:['51ec62af']}}};
const layout=[2,1,1,0,0,0,[...Array.from({length:116},(_,i)=>i<63?i:i+1),207]];
const x={asset:'surface_9941c76d0b4fc4c7_20f389ab.webp',key:'2939909603',layout,order:0,
         colour:'a63283',finish:'Default',response:{values:[['000000','Default']]}};
const y={...x,asset:'surface_0fe09f762b49346f_935a96cf.webp',key:'3947886073',colour:'f27e11'};
const MMHQ={files:new Set([y.asset])};
const pick=(item=x,id=w,c=car,words=[id])=>mmHqPattern('coquette4',id,[item],words,c,d);
const uniform=pick();
assert.equal(uniform.solidRGB,x.colour);
assert.equal(pick(y,factory),null);
assert.equal(pick(y,factory,saved).asset,y.asset);
assert.equal(pick(x,w,{...saved,v:{...saved.v,recordSpec:'00000000'}}),null);
assert.equal(pick(x,w,car,[w,factory]),null);
for(const diff of [{asset:y.asset},{key:y.key},{colour:y.colour},{finish:'Metallic'},
                    {layout:[...layout.slice(0,6),[0,63]]},{response:null},{repeat:[2,2]}])
  assert.equal(pick({...x,...diff}),null);
MMHQ.files.add(x.asset);const installed=pick();assert.equal(installed.solidRGB,undefined);
let disposed=0;
const THREE={DataTexture:class {constructor(data,w,h){this.userData={};this.image={data,w,h}}dispose(){disposed++}},
  TextureLoader:class {load(url){return {url,dispose(){disposed++}}}}};
Object.assign(show,{vehicle:{root:{traverse(){}}},mmTints(){},mmSurf(){},mmPrints(){},render(){}});
const apply=(...decals)=>{show.mmApplyLook({decals,colours:{}},false);return show.mmDecTex};
const tex=apply(uniform);assert.deepEqual([...tex.image.data],[166,50,131,255]);
assert.equal(tex,apply(uniform));assert.equal(disposed,0);
assert.equal(apply(installed).url,'mm-hq/'+x.asset);assert.equal(disposed,1);
const body={group:'livery.liveries.body_livery',asset:'body.webp',layout};
assert.equal(apply(body,uniform).url,'mm-hq/body.webp');
assert.equal(apply(),null);assert.equal(disposed,3);
""", text=True, check=True)

    @unittest.skipUnless(shutil.which('node'), 'requires Node')
    def test_hq_native_pattern_asset_and_surface_scope(self):
        ui = Path(__file__).parents[1] / 'ui'
        app = (ui / 'app.js').read_text(encoding='utf-8')
        viewer = (ui / 'viewer3d.js').read_text(encoding='utf-8')
        start = app.index('  function mmHqPattern(')
        select = app[start:app.index('\n  }', start)+4]
        start = viewer.index('  mmPatternSurface(')
        method = viewer[start:viewer.index('\n  }', start)+4]
        subprocess.run(['node'], input=select + '\nconst show={' + method + '};' + """
const assert=require('node:assert/strict');
const asset='surface_f1b67751c6428d53_4f1f2330.webp', MMHQ={files:new Set([asset])};
const layout=[3,1,1,0,0,0,Array.from({length:116},(_,i)=>i<63?i:i+1)];
const x={asset,key:'838948299',layout,order:1};
const get=(rows,words=[0x6a8c1d07])=>mmHqPattern('sandkingxt',0x6505217b,rows,words);
const plain=get([x],[]), native=get([x]);
assert(native.stockBed && !plain.stockBed && native.asset===plain.asset);
assert.equal(mmHqPattern('marshall',0x6505217b,[x],[]),null);
assert.equal(mmHqPattern('sandkingxt',0x3d105037,[x],[]),null);
for(const changed of [{asset:'other.webp'},{response:[]},{repeat:[4,4]},{colour:'aaaaaa'},
                      {layout:[2,...layout.slice(1)]},{layout:[...layout.slice(0,6),[0]]}]){
 assert.equal(get([{...x,...changed}]),null);
}
assert.equal(get([x,x]),null);
MMHQ.files.clear();assert.equal(get([x]),null);
const matName=m=>m.name;
const part={userData:{sgRole:'part',mmAsset:'part_1b9ed2f74831c1d8'}};
const mesh={userData:{},parent:part,material:{name:'paint_P#paint'},geometry:{getAttribute:k=>k==='uv2'}};
const check=(m,d=native)=>show.mmPatternSurface(m,d);
assert(check(mesh));assert(!check(mesh,plain));assert(check(mesh));
assert(check({...mesh,parent:{userData:{sgRole:'body'}}},plain));
assert(!check(mesh,{...native,from:'other'}));
for(const changes of [{mmHq:{from:'other'}},{mmAsset:'other'},{sgForeign:true}]){
 assert(!check({...mesh,parent:{userData:{...part.userData,...changes}}}));
}
assert(!check({...mesh,userData:{sgRole:'part'}}));
assert(!check({...mesh,geometry:{getAttribute:()=>null}}));
for(const mat of [{name:'lamp_lens'},{name:'glass'},[mesh.material,{name:'glass'}]]){
 assert(!check({...mesh,material:mat}));
}
""", text=True, check=True)

    @unittest.skipUnless(shutil.which('node'), 'requires Node')
    def test_hq_paired_livery_is_scoped_to_one_design(self):
        src = (Path(__file__).parents[1] / 'ui/viewer3d.js').read_text(encoding='utf-8')
        start = src.index('  mmApplyLook(')
        method = src[start:src.index('\n  }', start)+4]
        subprocess.run(['node'], input='const show={' + method + '};' + """
const assert=require('node:assert/strict');
const disposed=[];
const THREE={TextureLoader:class {load(url){return {url,dispose(){disposed.push(url)}}}}};
const root={traverse(){}};
Object.assign(show,{vehicle:{root},mmTints(){},mmSurf(){},mmPrints(){},render(){}});
const group='livery.liveries.body_livery', layout=[3,1,1,0,0,0,[1,7]];
const a={asset:'a.webp',key:'17.lower',layout,group};
const b={asset:'b.webp',key:'17.upper',layout,group};
const apply=decals=>{
 show.mmApplyLook({decals,colours:{}},false);
 return [show.mmDecTex?.url,show.mmDecLowerTex?.url];
};
assert.deepEqual(apply([b,a]),['mm-hq/b.webp','mm-hq/a.webp']);
assert.deepEqual(apply([a,b]),['mm-hq/b.webp','mm-hq/a.webp']);
assert.deepEqual(apply([a,b,{...a,group:'livery.liveries.patterns',asset:'third.webp'}]),['mm-hq/b.webp','mm-hq/a.webp']);
assert.deepEqual(disposed,[]);
for(const changed of [{from:'other'},{group:'patterns'},{key:'17.upper'},{key:'18.lower'},{layout:[3,1,1,0,0,0,[7]]}]){
 assert.deepEqual(apply([b,{...a,...changed}]),['mm-hq/b.webp',undefined]);
}
assert.deepEqual(disposed,['mm-hq/a.webp']);
assert.deepEqual(apply([b,a,a]),['mm-hq/b.webp',undefined]);
assert.deepEqual(apply([a]),['mm-hq/a.webp',undefined]);
assert.deepEqual(apply([]),[undefined,undefined]);
assert.deepEqual(disposed,['mm-hq/a.webp','mm-hq/b.webp','mm-hq/a.webp']);
""", text=True, check=True)

    @unittest.skipUnless(shutil.which('node'), 'requires Node')
    def test_hq_carbon_keeps_livery_above_the_weave(self):
        src = (Path(__file__).parents[1] / 'ui/viewer3d.js').read_text(encoding='utf-8')
        start = src.index('          m.onBeforeCompile =', src.index('  mmApplyLook('))
        hook = src[start:src.index('          m.customProgramCacheKey', start)]
        chunks = ''
        for name in ('MM_CARBON', 'MM_COAT', 'MM_FLAKE'):
            start = src.index('const ' + name + ' = ')
            chunks += src[start:src.index(chr(96) + ';', start)+2]
        subprocess.run(['node'], input=chunks + """
const assert = require('node:assert/strict');
const m={}, U={}, prev=null;
""" + hook + """
const sh={uniforms:{},vertexShader:'#include <begin_vertex>',fragmentShader:'#include <color_fragment>'};
m.onBeforeCompile(sh);
const s=sh.fragmentShader, carbon=s.indexOf(MM_CARBON);
const sample=s.indexOf('texture2D(mmDecTex, vMmUv * mmDecXf.xy + mmDecXf.zw)');
const blend=s.indexOf('mix(diffuseColor.rgb, dl.rgb, dl.a)');
const lower=s.indexOf('texture2D(mmDecLower,');
assert(carbon>=0 && lower>carbon && sample>lower && blend>sample);
assert(s.slice(carbon,sample).includes('mmDecOn > 0.5 && vMmDec > 0.5'));
assert.equal(s.lastIndexOf('texture2D(mmDecTex'),sample);
""", text=True, check=True)

    @unittest.skipUnless(shutil.which('node'), 'requires Node')
    def test_window_preview_leaves_hq_lamps_and_interior_alone(self):
        src = (Path(__file__).parents[1] / 'ui/viewer3d.js').read_text(encoding='utf-8')
        start = src.index('  setWindowTint(')
        method = src[start:src.index('\n  }', start)+4]
        for name in ('mmRelook', 'mmApplyLook', 'mmTints'):
            start = src.index('  ' + name + '(')
            method += ',' + src[start:src.index('\n  }', start)+4]
        classify = src[src.index('const mmTintKind ='):src.index('const shaderOf =')]
        classify += next(x for x in src.splitlines() if x.startswith('const matName =')) + '\n'
        subprocess.run(['node'], input=classify + 'const show={' + method + '};' + """
const assert=require('node:assert/strict');
class Color {
 constructor(v){this.v=v}
 clone(){return new Color(this.v)}
 copy(x){this.v=x.v;return this}
 set(v){this.v=v;return this}
 setRGB(...rgb){this.v=rgb;return this}
 multiplyScalar(v){this.scale=v;return this}
}
const THREE={Color,Box3:class{setFromObject(o){this.min={y:o.low??0};this.max={y:o.high??2};return this}}};
const mesh=(mount,name)=>({name:'mesh@'+mount,isMesh:true,
 material:{name,opacity:.35,color:new Color(1),blendColor:new Color(0),
 userData:{sgGlass:{k:{value:0},to:{value:new Color(0x050608)}}}}});
const panes=['window_lf','window_rr','window_quarter_lr','windscreen','windscreen_r'].map(x=>mesh(x,'other'));
const kept=[mesh('headlight_l_glass','lamp_lens'),mesh('indicator_rf_glass','lamp_lens'),
 mesh('reversinglight_l_glass','lamp_lens'),mesh('doorcard_dside_f','other')];
const root={traverse(fn){[...panes,...kept].forEach(fn)}};
const glass=o=>o.material.userData.sgGlass;
const alpha=o=>o.material.opacity*(1-glass(o).k.value)+.97*glass(o).k.value;
const clean=o=>{assert.equal(o.material.opacity,.35);assert.equal(o.material.color.v,1);assert.equal(glass(o).k.value,0)};
let draws=0;
show.mmSurf=show.mmPrints=()=>{};
show.render=()=>draws++;
show.vehicle={root,hq:true};
show.setWindowTint(4,false);
for(const o of panes)assert(Math.abs(alpha(o)-.908)<1e-10);
kept.forEach(clean);
show.setWindowTint(0,false);
panes.forEach(clean);
show.mmRelook({});
show.setWindowTint(4,false);
show.mmRelook({});
for(const o of panes)assert(Math.abs(alpha(o)-.908)<1e-10);
// A saved film takes priority over the shader and must not mix in the
// showroom tint. Removing it must restore the previous preview level.
show.mmRelook({tints:{fs:'000000'}});
const m=panes[0].material;
assert.equal(m.opacity,1);
assert.deepEqual(m.blendColor.v,[0,0,0]);
assert.equal(glass(panes[0]).k.value,0);
assert.equal(m.userData.mmTinted,true);
assert(Math.abs(alpha(panes[1])-.908)<1e-10);
show.mmRelook({});
assert.equal(m.opacity,.35);
assert.equal(m.userData.mmTinted,false);
assert(Math.abs(alpha(panes[0])-.908)<1e-10);
assert.equal(draws,4);
show.setWindowTint('bb0011',false);
show.mmRelook({tints:{fs:'445566'}});
assert.equal(glass(panes[0]).k.value,0);
assert(Number.isFinite(m.opacity) && m.blendColor.v.every(Number.isFinite));
show.mmRelook({});
assert.equal(glass(panes[0]).k.value,.45);
assert.equal(glass(panes[0]).to.value.v,'#bb0011');
show.setWindowTint(0,false);
[...panes,...kept].forEach(clean);
const normal=mesh('legacy','glass'),lamp=mesh('legacy','lamp');
lamp.high=.8;
show.vehicle={root:{traverse(fn){fn(normal);fn(lamp)}}};
assert.equal(show.vehicle.windowTint,undefined);
show.setWindowTint(4,false);
assert(Math.abs(alpha(normal)-.908)<1e-10);
clean(lamp);
""", text=True, check=True)


    @unittest.skipUnless(shutil.which('node'), 'requires Node')
    def test_suspension_reset_restores_only_linked_tyres(self):
        code = BUILD + section('  function stChPick(', "  // ---- EXPCODES' FORK: SEARCH EVERY VEHICLE")
        code += section('  function mmFlat(', "  // EXPCODES' FORK: an added car's Mod-shop")
        subprocess.run(['node'], input=code + """
const assert=require('node:assert/strict');
const cat=0x8a4a3454,kit=0x0df90692,tyre=0x85be39be,wall=0x17937b6a,tread=0x892f1b11;
const links={[tyre]:0xe00aa295,[wall]:0xc0a52072,[tread]:0xd9d34d60,100:1};
const factory={[tyre]:0x56da48e9,[wall]:0x053fe8dd,[tread]:0x71031138};
const opts=new Map(Object.entries(factory).map(([k,v])=>[v,+k]));
const parts={partGeometry:{[cat]:{[kit]:{parts:links},[42]:{parts:{[wall]:123}}}}};
const M={d:{opts:{factory},optCat:opts,parts},cats:[
 {id:cat,group:'performance.suspension'},{id:tyre,group:'wheels.tyres'},
 {id:wall,group:'wheels.tyres.sidewall'},{id:tread,group:'wheels.tyres.tread'}]};
let store={};
const ST_FACTORY_ZONE={},stChModel=()=>M,pmStore=()=>store,pmDropEmpty=()=>{},gaTidy=()=>{},geRefresh=()=>{};
const car={kind:'model'},pick=(c,w)=>assert(stChPick({file:'x'},car,c,w));
pick(cat,kit);
assert.deepEqual(mmFlat(store).put.sort(),['0df90692','c0a52072','d9d34d60','e00aa295']);
assert.deepEqual(mmFlat(store).drop.sort(),['053fe8dd','56da48e9','71031138']);
pick(cat,null);assert.deepEqual(store,{});
pick(tyre,555);const prev=structuredClone(store);
pick(cat,kit);pick(cat,42);
assert.deepEqual(store['ch:'+tyre],prev['ch:'+tyre]);assert(!store['ch:'+tread]);
pick(cat,null);assert.deepEqual(store,prev);
pick(cat,kit);pick(tyre,777);pick(cat,null);
assert.deepEqual(mmFlat(store),{put:['00000309'],drop:['56da48e9']});
pick(cat,kit);pick(tyre,links[tyre]);pick(cat,null);
assert.deepEqual(mmFlat(store).put,['e00aa295']);
store={};pick(cat,kit);store['ch:'+wall].hidden=true;pick(cat,null);
assert(store['ch:'+wall].hidden);assert.equal(Object.keys(store).length,1);
""", text=True, check=True)

    @unittest.skipUnless(shutil.which('node'), 'requires Node')
    def test_ride_height_profiles_keep_model_axle_and_air_setting(self):
        code = section('  function stFitScale(', '  function stFitUiHq(')
        subprocess.run(['node'], input=code + """
const assert=require('node:assert/strict');
const hand={}, MMHQ={game:{v:10,hand}}, T=String, esc=String, mmX=()=>true;
const s={file:'test'}, gaDraft=()=>({});
const air=[0,0,0,0,0,1,2,3,4,5,5,5,5,6,7,8,9,10];
for(const [model,a,spec,id,axis] of [
  ['0b6cd7a4','bandito','461cbf3a',0x5dabd1fe,'front'],
  ['0b6cd7a4','bandito','461cbf3a',0xd2ba6a19,'rear'],
  ['08852855','baller2','4251cf75',0xe6de018f,'both'],
  ['1044926f','tempesta','c26db349',0xe6de018f,'both']
]){
  const both=axis==='both', tag=both?'a':axis[0];
  const car={model,kind:'car',v:{where:'garage',key:'test',mods:{words:[]},modEdit:true,recordSpec:spec}};
  const parts={}, M={a,words:[],d:{optCat:new Map(),parts:{partGeometry:{[id]:parts}}}};
  const x={id,opts:[],group:'performance.suspension.ride'+(both?'':'_'+tag)};
  for(let n=30;n>=-30;n--)if(n){
    const w=1000+n, value=n/100, rows=[[tag,'rh',1,value],[tag,'rh2',1,-value],[tag,'f1ca7f6c',1,0]];
    const k=[0,3,6,9,12][Math.min(4,-n)];
    if(n<0)rows.push([tag,'s1',2,k/100],[tag,'s2',2,2*k/100]);
    if(n<-4)rows.push([tag,'air',1,air[Math.min(both?17:9,-n)]/100]);
    x.opts.push(w);M.d.optCat.set(w,id);hand[w]=['',rows];
    parts[w]={effects:{wheels:[{property:'rideHeight',axle:axis,value,factory:0}]}};
  }
  const scale=()=>stFitScale(s,car,M,x), stops=scale();
  assert.equal(stops.length,61);assert.equal(stops[30].w,null);
  assert.deepEqual(stops.filter(p=>p.w!=null).map(p=>p.w),[...x.opts].reverse());
  assert(stops[18].raw.includes('Air +0.05'));
  assert(stops[17].raw.includes(both?'Air +0.06':'Air +0.05'));
  x.fac=970;assert.equal(scale(),null);x.fac=null;
  car.v.recordSpec='00000000';assert.equal(scale(),null);car.v.recordSpec=spec;
  const rows=hand[987][1];
  for(const [key,i,value] of [['rh2',3,0],['s1',2,1],['s2',0,'?'],['air',3,0.07],['f1ca7f6c',3,1]]){
    const row=rows.find(t=>t[1]===key), prior=row[i];row[i]=value;
    assert.equal(scale(),null);row[i]=prior;
  }
  assert.deepEqual(scale(),stops);
  rows.push([tag,'other',1,0]);assert.equal(scale(),null);
}
""", text=True, check=True, timeout=30)

    @unittest.skipUnless(shutil.which('node'), 'requires Node')
    def test_suspension_range_matches_axle_word_and_air_setting(self):
        code = section('  function stFitScale(', '  function stFitUiHq(')
        subprocess.run(['node'], input=code + """
const assert = require('node:assert/strict');
const hand={}, MMHQ={game:{v:10,hand}}, T=String, esc=String, mmX=()=>true;
const pending={}, gaDraft=()=>pending, s={file:'test'};
const car={model:'196f9418',kind:'car',v:{where:'garage',key:'test',mods:{words:[]},modEdit:true,recordSpec:'df7c237d'}};
const M={a:'dominator7',words:[],d:{optCat:new Map(),parts:{partGeometry:{}}}};
for(const [id,axis,tag] of [[0x5dabd1fe,'front','f'],[0xd2ba6a19,'rear','r'],[0xe6de018f,'both','a']]){
  const opts=[], x={id,opts,group:'performance.suspension.ride'+(tag==='a'?'':'_'+tag)};
  const parts=M.d.parts.partGeometry[id]={};
  for(let i=30;i>=-30;i--)if(i){
    const w=1000*tag.charCodeAt(0)+i, v=i/100;
    opts.push(w);M.d.optCat.set(w,id);
    hand[w]=['',[[tag,'rh',1,v],[tag,'rh2',1,-v]]];
    if(i===-30)hand[w][1].push([tag,'air',1,0.05]);
    parts[w]={effects:{wheels:[{property:'rideHeight',axle:axis,value:v,factory:0}]}};
  }
  const scale=()=>stFitScale(s,car,M,x), stops=scale();
  assert.equal(stops.length,61);assert.deepEqual(stops.map(o=>o.w).filter(Boolean),[...opts].reverse());
  assert.equal(stops[30].w,null);assert.equal(stops[30].raw,'Factory');
  assert.match(stops[0].raw,/^-0[.]30 · Air [+]0[.]05 · /);
  x.cur=opts[0];M.words=[x.cur];
  const html=stFitRange(s,car,M,x,'Height');
  assert(html.includes('value="60" data-st-scale="'+id+'"'));
  for(const stop of [0,30,60]) assert(html.includes('data-height-stop="'+stop+'"'));
  assert(html.includes('aria-pressed="true"'));
  assert(html.includes('Air +0.05'));
  assert(html.includes(({f:'Front axle',r:'Rear axle',a:'Both axles'})[tag]));
  M.words.push(x.cur);assert.equal(scale(),null);M.words.pop();
  pending.specs={test:'00000000'};assert.equal(scale(),null);delete pending.specs;
  hand[7]=['',[[tag==='a'?'r':'a','rh',1,0.01]]];M.words.push(7);assert.equal(scale(),null);M.words.pop();
  hand[x.cur][1][0][3]=0.22;assert.equal(scale(),null);hand[x.cur][1][0][3]=0.30;
  parts[x.cur].pieces=['extra'];assert.equal(scale(),null);delete parts[x.cur].pieces;
  opts.pop();assert.equal(scale(),null);M.words=[];
}
""", text=True, check=True)

    @unittest.skipUnless(shutil.which('node'), 'requires Node')
    def test_cypher_front_spacing_keeps_secondary_variants(self):
        code = section('  function stFitScale(', '  function stFitUiHq(')
        subprocess.run(['node'], input=code + """
const assert = require('node:assert/strict');
const cat=0x45331854, fit={}, MMHQ={game:{v:10,fit}}, T=String, esc=String, mmX=()=>true, gaDraft=()=>({});
const rows=[
 [0x72d4838b, -4, -4], [0xa133e049, -3, -4], [0x937144c4, -3, -3], [0xc5e0a9a2, -2, -3],
 [0x4ecb3b89, -2, -2], [0x1c2bd64b, -1, -2], [0x526ec2d0, -1, -1], [0x3fb69d60, null, -1],
 [null, null, null], [0x28204ed3, 1, null], [0x70895fa8, 1, 1], [0x7d32f8fb, 1, 2],
 [0x4b6c956f, 2, 2], [0x59753180, 3, 2], [0xa588c9a6, 3, 3], [0xb61c6acd, 4, 3],
 [0x84620759, 4, 4], [0x92b0a3f6, 5, 4], [0x0f7c9cb4, 5, 5], [0x20bf3f39, 6, 5],
 [0xeb01d3bf, 6, 6], [0xfc3b7632, 7, 6], [0x58502e5e, 7, 7], [0x21adc11a, 8, 7],
 [0x33eb6595, 8, 8], [0x1d243807, 9, 8], [0x99363029, 9, 9], [0x6b67548c, 10, 9],
 [0x71756201, 10, 10], [0x63c1c69a, 10, 11], [0xc8208f5a, 10, 12], [0xa9f052fa, 10, 13],
 [0x9aa2b45f, 10, 14], [0x8e719bfd, 10, 15], [0x00978047, 10, 16], [0xf29be450, 10, 17],
 [0xe549c9ac, 10, 18], [0xd71b2d4f, 10, 19], [0x2b065620, 10, 20],
];
const ids=rows.map(([w])=>w), opts=ids.filter(w=>w!=null);
for(const [w,p,q] of rows) if(w!=null) {
 fit[w]=[];
 if(p!=null)fit[w].push(['front','spacing',p/100,1]);
 if(q!=null)fit[w].push(['front','spacing2',q/100,1]);
}
const car={model:'68a5d1ef',kind:'car',v:{where:'garage',recordSpec:'8e053943',key:'test',modEdit:true,mods:{words:[]}}};
const M={a:'cypher',words:[],d:{optCat:new Map(opts.map(w=>[w,cat])),parts:{}}};
const x={group:'wheels.fitment.wheel_spacing_f',id:cat,opts:[...opts].reverse(),fac:null};
const scale=()=>stFitScale({file:'fixture'},car,M,x);
const stops=scale();
assert.deepEqual(stops.map(p=>p.w),ids);
assert.equal(stops.length,39);
assert.equal(stops[8].w,null);
assert.equal(stops[7].w,0x3fb69d60);
assert.equal(stops[7].delta,'0.00');
assert.equal(new Set(stops.map(s=>s.raw)).size,39);
for(const [i,w] of ids.entries()){
 x.cur=w; M.words=w==null?[]:[w];
 const html=stFitRange({file:'fixture'},car,M,x,'Front wheel spacing');
 assert(html.includes('value="'+i+'" data-st-scale="'+cat+'"') && html.includes('Front axle'));
 assert(html.includes(stops[i].raw) && !html.includes('Both axles'));
}
const saved=fit[0x3fb69d60];
fit[0x3fb69d60]=[['front','spacing',-.01,1]];assert.equal(scale(),null);
fit[0x3fb69d60]=saved;
fit[123]=[['both','spacing',.01,1]]; M.words=[123];assert.equal(scale(),null);
M.words=[];car.v.recordSpec='00000000';assert.equal(scale(),null);
// Coquette4 also has the independent rim-offset control. The front list must
// survive that choice, but stay hidden on a different spec or a bundled fit.
car.model='98f65a5e';car.v.recordSpec='c5d61e8b';M.a='coquette4';
fit[0xfe8a9f38]=[['both','rimOffset',.06,1]];M.words=[0xfe8a9f38];x.cur=null;
assert.deepEqual(scale()?.map(p=>p.w),ids, 'Coquette4 spacing list');
car.v.recordSpec='8e053943';assert.equal(scale(),null);
car.v.recordSpec='c5d61e8b';M.a='cypher';assert.equal(scale(),null);
M.a='coquette4';x.fac=opts[0];assert.equal(scale(),null);x.fac=null;
M.d.optCat.set(1234,4567);M.d.parts.partGeometry={4567:{1234:{parts:{[cat]:opts[0]}}}};
M.words=[1234];assert.equal(scale(),null);
M.words=[];car.model='00e83c17';car.v.recordSpec='3bfb9b65';M.a='hermes';assert.equal(scale(),null);
car.model='0bba2261';car.v.recordSpec='6e011784';M.a='elegy';assert.equal(scale(),null);
car.model='f38c4245';car.v.recordSpec='f5cc1166';M.a='jugular';assert.equal(scale(),null);
""", text=True, check=True)

    @unittest.skipUnless(shutil.which('node'), 'requires Node')
    def test_coquette_rim_offset_slider_is_exact_and_own_model_only(self):
        code = section('  function stFitScale(', '  function stFitUiHq(')
        subprocess.run(['node'], input=code + """
const assert = require('node:assert/strict');
const ids=[0xbc9a8c9d,0xc684a071,0x612f55c4,null,0xda67d6f3,0xe8b5738e,0xfe8a9f38];
const cat=0x6132676b, opts=ids.filter(w=>w!==null), T=String,esc=String,MM_X_OFF='Off';
const fit={},MMHQ={game:{v:10,fit}}, draft={},gaDraft=()=>draft;
const x={id:cat,opts:opts.slice().reverse(),fac:null,cur:null};
ids.forEach((w,i)=>{if(w!==null)fit[w]=[['both','rimOffset',[-.06,-.04,-.02,0,.02,.04,.06][i],0]]});
const M={a:'coquette4',d:{parts:{},optCat:new Map(opts.map(w=>[w,cat]))},words:[]};
const v={key:'a',where:'garage',modEdit:true,recordSpec:'c5d61e8b',mods:{words:[]}};
const car={model:'98f65a5e',kind:'car',v}, s={file:'test'};
let enabled=true;
const mmX=()=>enabled, render=()=>stFitRange(s,car,M,x,'Rim offset');
const stops=stFitScale(s,car,M,x);
assert.deepEqual(stops.map(p=>p.w),ids);
assert.deepEqual(stops.map(p=>p.delta),['-6 cm','-4 cm','-2 cm','0 cm','+2 cm','+4 cm','+6 cm']);
for(const [i,w] of ids.entries()){
 x.cur=w; M.words=w==null?[]:[w]; v.mods.words=M.words.map(w=>w.toString(16));
 const html=render();
 assert(html.includes('value="'+i+'"') && html.includes('Both axles'));
 assert(html.includes(w===null?'Factory':w.toString(16)));
 assert(html.includes(stops[i].delta));
}
enabled=false;assert(render().includes(' disabled'));enabled=true;
v.recordSpec='40aaa8f5';assert.equal(render(),'');v.recordSpec='c5d61e8b';
v.mods.words.push('bc9a8c9d');assert.equal(render(),'');v.mods.words.pop();
draft.specs={a:'40aaa8f5'};assert.equal(render(),'');delete draft.specs;
fit[123]=[['both','rimOffset',.02,0]];M.words.push(123);assert.equal(render(),'');M.words.pop();
x.slot='donor';assert.equal(render(),'');delete x.slot;
fit[ids[0]][0][0]='front';assert.equal(render(),'');fit[ids[0]][0][0]='both';
x.opts.pop();assert.equal(render(),'');x.opts.push(ids[0]);assert(render());
MMHQ.game=null;assert.equal(render(),'');
""", text=True, check=True)


    @unittest.skipUnless(shutil.which('node'), 'requires Node')
    def test_equal_fitment_labels_keep_distinct_ids_and_negative_units(self):
        code = section('  const ST_FIT_BASE =', '  // EXPCODES\' FORK: PRESETS.')
        subprocess.run(['node'], input=code + """
const assert = require('node:assert/strict');
const T=String, esc=String, stChTxt=String, nf=new Intl.NumberFormat('en'), ic=()=>'', PM_BADGE='';
const ST_FIT={tyre_width:'Width'},stMgMineHq=()=>[],stCarNameHq=()=>'Donor';
const MM_X_OFF='Off', MMHQ={}, car={kind:'car',model:'00000000'};
let enabled=false;
const mmX=()=>enabled,group='wheels.fitment.tyre_width',name=w=>w===9?'Tyre width +3 cm':'Tyre width −3 cm';
const entry={group,id:42,opts:[7,8,7,9],cur:8,fac:7,name};
const render=cats=>stFitUiHq({},car,{cats,words:[8]},{});
assert.equal(stFitVal('−3,25 cm'),'-3.25');
assert.equal(stFitVal('Rear camber −0.8°'),'-0.8');
assert.equal(stFitVal('+3 cm'),'+3');
let html=render([entry]);
assert.equal(html.split('data-w="7"').length,2);
assert(html.includes('data-w="7" data-fit-alt="1" disabled'));
assert(html.includes('data-w="8" aria-pressed="true"'));
assert(html.includes('-3 · 00000007 ·F') && html.includes('-3 · 00000008'));
assert(html.indexOf('data-w="8"') < html.indexOf('data-w="9"'));
assert(html.includes('Axle effects'));
enabled=true;
assert(!render([entry]).includes('data-fit-alt="1" disabled'));
MMHQ.fitment={tyre_width:{m:'00000011',cat:42}};
MMHQ.fitWords={7:['00000011',42,'tyre_width',name(7)],8:['00000011',42,'tyre_width',name(8)],
               10:['00000012',42,'tyre_width',name(10)]};
html=render([]);
assert(html.includes('data-w="8" aria-pressed="true"') && html.includes('data-w="7" data-fit-alt="1"'));
assert(!html.includes('data-w="10"'));
""", text=True, check=True)


    def test_base_model_fitment_keeps_original_parts_and_rejects_mixed_axles(self):
        import garagefit

        def build(*words, kids=()):
            return _make_garage_save([dict(model='guardiantx2', key=0x5001, spot=0, street=True,
                                           kids=list(kids), words=(0x11111111, *words, 0x22222222))])

        def fit(b):
            return garage.read(b)['vehicles'][0].get('factoryFit', {})

        data = build()
        options = fit(data)
        self.assertIn('0f7c9cb4', options['wheel_spacing_front']['names'])
        self.assertIn('2a16c4d4', options['wheel_size']['names'])
        self.assertNotIn('wheel_spacing_front', fit(build(0x3356e64f)))
        self.assertNotIn('wheel_size', fit(build(0x2a16c4d4, 0x2a16c4d4)))
        item = next(iter(garagefit.ITEMS['tyre_size']))
        self.assertNotIn('wheel_size', fit(build(kids=[(0x12345678, item)])))
        req = dict(mmSwaps=[dict(key='00005001', put=['2a16c4d4'], drop=[])])
        changed = garage.apply(data, req)[0]
        self.assertEqual(garage.apply(changed, req)[0], changed)
        self.assertIn('2a16c4d4', fit(changed)['wheel_size']['names'])
        reset = garage.apply(changed, dict(mmSwaps=[dict(key='00005001', put=[], drop=['2a16c4d4'])]))[0]
        self.assertEqual(garage.read(reset)['vehicles'][0]['mods']['words'], ['11111111', '22222222'])


    def test_cargo_and_interior_props_do_not_replace_each_other(self):
        def read(model, *words, kids=()):
            data = _make_garage_save([dict(model=model, key=0x5001, spot=0, street=True,
                                           words=(0x11111111, *words, 0x22222222), kids=list(kids))])
            return garage.read(data)['vehicles'][0].get('factoryOptions', {})
        cargo = 0x04acef8f
        interior = 0x20e2c083
        choices = read('mule', cargo, interior)
        self.assertIn('5c100d52', choices['cargo'])
        self.assertIn('b9058c5e', choices['ac89920d'])
        duplicate = read('mule', cargo, 0x5c100d52, interior)
        self.assertNotIn('cargo', duplicate)
        self.assertIn('ac89920d', duplicate)
        import garagefactory as gf
        installed = read('mule', cargo, interior, kids=[(0x12345678, next(iter(gf.ITEMS['cargo'])))])
        self.assertNotIn('cargo', installed)
        self.assertNotIn('cargo', read('seaenchantress', 0x686134d9, 0x6e8cd0da))
        self.assertNotIn('ac89920d', read('seaenchantress', 0x686134d9, 0x6e8cd0da))

    def test_cargo_sets_require_one_known_part_and_no_inventory_owner(self):
        def build(*words, kids=()):
            return _make_garage_save([dict(model='tiptruck', spot=0, key=0x5001, street=True,
                                           words=(0x11111111, *words, 0x22222222), kids=list(kids))])

        start, extra = 0x222b78dd, 0x0dbc1554
        data = build(start)
        offer = garage.read(data)['vehicles'][0]
        self.assertIn('0dbc1554', offer['factoryOptions']['cargo'])
        self.assertNotIn('383405bd', offer['factoryOptions']['cargo'])
        self.assertIn('9e91dc6b', offer['factoryNames']['0dbc1554'])
        slot = garage.J('slotid_vmod_tiptruck_base_cargo')
        req = dict(mmSwaps=[dict(key='00005001', put=['0dbc1554'], drop=['222b78dd'])], experimental=True)
        for blocked in (build(), build(start, start), build(start, extra),
                        build(start, kids=[(slot, 0x12345678)]),
                        build(start, kids=[(0x76543210, 0xa3764dea)]),
                        build(start, kids=[(0x76543210, extra)])):
            self.assertNotIn('cargo', garage.read(blocked)['vehicles'][0].get('factoryOptions', {}))
            with self.assertRaisesRegex(fl.FeatureError, 'mod_slot_locked'):
                garage.apply(blocked, req)
        with self.assertRaisesRegex(fl.FeatureError, 'experimental_only'):
            garage.apply(data, dict(req, experimental=False))
        with self.assertRaisesRegex(fl.FeatureError, 'mod_slot_locked'):
            garage.apply(data, dict(req, specs=[dict(key='00005001', police=True)]))
        after = garage.apply(data, req)[0]
        car = garage.read(after)['vehicles'][0]
        self.assertEqual(car['mods']['words'], ['11111111', '0dbc1554', '22222222'])
        self.assertEqual(car['factoryOptions']['cargo'], offer['factoryOptions']['cargo'])
        self.assertEqual(garage.apply(after, req)[0], after)
        reverse = dict(req, mmSwaps=[dict(key='00005001', put=['222b78dd'], drop=['0dbc1554'])])
        self.assertEqual(garage.apply(after, reverse)[0], data)

    def test_door_finish_checks_layers_parents_and_item_ownership(self):
        import garagedoors as doors
        base = 0x0d4b6f95
        layers = (0x4177f85d, 0xb9b93e06, 0xf2502da4)

        def make(*parts, kids=()):
            return _make_garage_save([dict(model='tiptruck', spot=0, key=0x5001, street=True,
                                           words=(0x11111111, *parts, 0x22222222), kids=list(kids))])

        def read(b):
            return garage.read(b)['vehicles'][0].get('factoryOptions', {}).get(doors.SLOT)

        data = make(base, *layers)
        self.assertEqual(len(read(data)), 6)
        self.assertEqual(len(read(make(base, layers[0]))), 4)
        self.assertNotIn('af1cb339', read(make(base, layers[0])))
        self.assertNotIn('9de210c4', read(make(base, layers[0])))
        self.assertEqual(read(make(base, 0x5087a284, 0xb5d9a2ac, 0xd68d0de8)), read(data))
        parent = 0x0d53d7d9
        self.assertIn(parent, doors.PARENTS)
        sh = garage.J('slotid_vmod_tiptruck_base_respray_ext_doors')
        request = dict(experimental=True, mmSwaps=[dict(key='00005001', put=['41060593'], drop=['0d4b6f95'])])
        for bad in (make(base), make(*layers), make(base, base, *layers), make(base, *layers, parent),
                    make(base, *layers, 0x58d49755), make(base, *layers, 0x5087a284),
                    make(base, *layers, kids=[(sh, 0x76543210)]),
                    make(base, *layers, kids=[(0x76543210, 0xeb0519bb)])):
            self.assertIsNone(read(bad))
            with self.assertRaisesRegex(fl.FeatureError, 'mod_slot_locked'):
                garage.apply(bad, request)
        with self.assertRaisesRegex(fl.FeatureError, 'experimental_only'):
            garage.apply(data, dict(request, experimental=False))
        with self.assertRaisesRegex(fl.FeatureError, 'mod_slot_locked'):
            edit = dict(request['mmSwaps'][0], put=['41060593', fl.hexid(parent)])
            garage.apply(data, dict(request, mmSwaps=[edit]))
        after = garage.apply(data, request)[0]
        self.assertEqual(read(data), read(after))
        self.assertEqual(garage.apply(after, request)[0], after)
        restore = dict(request, mmSwaps=[dict(key='00005001', put=['0d4b6f95'], drop=['41060593'])])
        original = fl.Save(data)
        reverted = fl.Save(garage.apply(after, restore)[0])
        self.assertEqual(reverted.secs, original.secs)
        self.assertEqual(reverted.gaps, original.gaps)

    def test_door_finish_does_not_assume_other_models_paint_channels(self):
        import garagedoors as doors
        model = garage.J('apc')
        spec = garage.J('apc_base_spec')
        words = [0x0d4b6f95, 0xe72ba734, 0xb9b93e06, 0xf2502da4]
        self.assertEqual(len(doors.available(model, spec, words, [], 0)), 4)
        self.assertFalse(doors.available(model, 0, words, [], 0))
        self.assertFalse(doors.available(garage.J('bmx'), spec, words, [], 0))
        self.assertFalse(doors.needs_check(garage.J('digger'), [0x9de210c4]))
        self.assertFalse(doors.needs_check(garage.J('bulldozer'), [0xaf1cb339]))

    def test_grille_finish_requires_one_compatible_record(self):
        import garagegrilles as grilles
        primary, secondary, tertiary = 0x4177f85d, 0xb9b93e06, 0xf2502da4
        layers = (primary, secondary, tertiary)
        base = 0x3bb5c845
        parent = 0x0d53d7d9
        self.assertIn(parent, grilles.PARENTS)

        def make(*parts, kids=()):
            return _make_garage_save([dict(model='tiptruck', spot=0, key=0x5001, street=True,
                                           words=(0x11111111, *parts, 0x22222222), kids=list(kids))])

        def read(b):
            return garage.read(b)['vehicles'][0].get('factoryOptions', {}).get(grilles.SLOT)

        data = make(base, *layers, 0x0d4b6f95)
        opts = read(data)
        self.assertEqual(len(opts), 30)
        self.assertIn('94d0c52d', opts)
        self.assertNotIn('37afdbc9', opts)
        self.assertNotIn('f24834d3', opts)
        self.assertEqual(len(read(make(base, primary))), 28)
        self.assertNotIn('66a8d96f', read(make(base, primary, secondary)))
        self.assertNotIn('94cc35b5', read(make(base, primary, tertiary)))
        self.assertEqual(read(make(base, 0x5087a284, 0xb5d9a2ac, 0xd68d0de8)), opts)
        request = dict(experimental=True, mmSwaps=[dict(key='00005001', put=['5df5c4b6'], drop=['3bb5c845'])])
        sh = garage.J('slotid_vmod_tiptruck_base_respray_ext_grill')
        for bad in (make(base), make(*layers), make(base, base, *layers), make(base, *layers, parent),
                    make(base, *layers, 0x1ac3e77f), make(base, *layers, 0x5087a284),
                    make(base, *layers, kids=[(sh, 0x76543210)]),
                    make(base, *layers, kids=[(0x76543210, 0x756805cf)])):
            self.assertIsNone(read(bad))
            with self.assertRaisesRegex(fl.FeatureError, 'mod_slot_locked'):
                garage.apply(bad, request)
        with self.assertRaisesRegex(fl.FeatureError, 'experimental_only'):
            garage.apply(data, dict(request, experimental=False))
        for put in (['5df5c4b6', fl.hexid(parent)], ['5df5c4b6', '1ac3e77f'], ['f24834d3'], ['d32333d1']):
            with self.assertRaisesRegex(fl.FeatureError, 'mod_slot_locked'):
                garage.apply(data, dict(request, mmSwaps=[dict(request['mmSwaps'][0], put=put)]))
        with self.assertRaisesRegex(fl.FeatureError, 'mod_slot_locked'):
            garage.apply(data, dict(request, mmSwaps=[dict(key='00005001', put=['66a8d96f'],
                                                          drop=['3bb5c845', fl.hexid(tertiary)])]))
        pair = dict(key='00005001', put=['66a8d96f', '41060593'], drop=['0d4b6f95', '3bb5c845'])
        after = garage.apply(data, dict(request, mmSwaps=[pair]))[0]
        self.assertEqual(read(after), opts)
        self.assertEqual(garage.apply(after, dict(request, mmSwaps=[pair]))[0], after)
        reverse = dict(pair, put=pair['drop'], drop=pair['put'])
        reverted = fl.Save(garage.apply(after, dict(request, mmSwaps=[reverse]))[0])
        self.assertEqual(reverted.secs, fl.Save(data).secs)
        self.assertEqual(reverted.gaps, fl.Save(data).gaps)

    def test_grille_finish_preserves_model_specific_controls(self):
        import garagegrilles as grilles
        for model, stock, expected in (('biff', 0x14d5ca7f, 29), ('stockade', 0xf24834d3, 30),
                                       ('mb210', 0x14d5ca7f, 31)):
            mh = garage.J(model)
            words = [stock, 0x4177f85d, 0xb9b93e06, 0xf2502da4]
            opts = grilles.available(mh, garage.J(model + '_base_spec'), words, [], 0)
            self.assertEqual(len(opts), expected)
            self.assertEqual(0xf24834d3 in opts, model == 'stockade')
            self.assertEqual(0xb03d60a7 in opts, model == 'mb210')
            self.assertFalse(grilles.available(mh, 0, words, [], 0))
            self.assertNotIn(0x94d0c52d, opts)
            self.assertFalse(grilles.needs_check(mh, [0x14d5ca7f]))

    def test_steering_finish_checks_channels_kits_and_item_ownership(self):
        import garagesteering as steering
        base = 0x6ea87d37
        primary, secondary = 0x07446f7b, 0x5efdceed
        textile = (0x985e669d, 0xb72c8297, 0x97452b3f, 0x1aef47c7)
        parent = 0x0002e946
        slot = steering.SLOT

        def make(*parts, kids=()):
            return _make_garage_save([dict(model='tiptruck', spot=0, key=0x5001, street=True,
                                           words=(0x11111111, *parts, 0x22222222), kids=list(kids))])

        def read(b):
            return garage.read(b)['vehicles'][0].get('factoryOptions', {}).get(slot, [])

        data = make(base, primary, secondary, *textile)
        out = garage.read(data)
        self.assertIn('0002e946', out['steeringParents'])
        self.assertIs(out['vehicles'][0]['steeringFinish'], True)
        opts = read(data)
        self.assertEqual(len(opts), 22)
        self.assertEqual(opts[:5], ['6ea87d37', 'b6f9540b', 'd24943b1', 'd3f3fba7', 'f7081bc2'])
        self.assertIn('af938a6e', opts)
        self.assertIn('2fc8ffb2', opts)
        self.assertNotIn('af938a6e', read(make(base, primary, secondary, *textile[:-1])))
        self.assertNotIn('2fc8ffb2', read(make(base, primary, primary, *textile)))
        self.assertNotIn('4477a86f', read(make(base, primary, *textile)))
        self.assertEqual(read(make(base, 0x5087a284, 0xb5d9a2ac, *textile)), opts)
        request = dict(experimental=True, mmSwaps=[dict(key='00005001', put=['af938a6e'], drop=['6ea87d37'])])
        sh = garage.J('slotid_vmod_tiptruck_base_respray_int_steering')
        for bad in (make(base), make(*textile), make(base, base, *textile), make(base, *textile, parent),
                    make(base, *textile, textile[-1]), make(base, *textile, kids=[(sh, 0x76543210)]),
                    make(base, *textile, kids=[(0x76543210, 0x0009e8ee)])):
            self.assertNotIn('af938a6e', read(bad))
            with self.assertRaisesRegex(fl.FeatureError, 'mod_slot_locked'):
                garage.apply(bad, request)
        with self.assertRaisesRegex(fl.FeatureError, 'experimental_only'):
            garage.apply(data, dict(request, experimental=False))
        with self.assertRaisesRegex(fl.FeatureError, 'mod_slot_locked'):
            edit = dict(request['mmSwaps'][0], put=['af938a6e', fl.hexid(parent)])
            garage.apply(data, dict(request, mmSwaps=[edit]))
        after = garage.apply(data, request)[0]
        self.assertEqual(read(after), opts)
        self.assertEqual(garage.apply(after, request)[0], after)
        reverse = dict(key='00005001', put=['6ea87d37'], drop=['af938a6e'])
        restored = fl.Save(garage.apply(after, dict(request, mmSwaps=[reverse]))[0])
        self.assertEqual(restored.secs, fl.Save(data).secs)
        self.assertEqual(restored.gaps, fl.Save(data).gaps)

    def test_steering_finish_never_borrows_a_conflicting_default(self):
        import garagesteering as steering
        for model, stock in (('ambulance', 0x6ea87d37), ('cretacean', 0x67b361ec)):
            options = steering.available(garage.J(model), garage.J(model + '_base_spec'), [stock], [], 0)
            self.assertIn(stock, options)
            self.assertEqual(0x6ea87d37 in options, model == 'ambulance')
            self.assertFalse(steering.available(garage.J(model), 0, [stock], [], 0))
            self.assertNotIn(0xd3f3fba7, options)

    def test_existing_cargo_precedes_the_extra_sets(self):
        import garagefactory as gf
        choices = gf.OPTIONS[garage.J('mule')]['cargo']
        self.assertEqual(choices[:3], (0x04acef8f, 0x2c4ce6da, 0x43184d36))
        self.assertIn(0x0dbc1554, choices)
        for model in ('bison4', 'biff', 'transgressor'):
            self.assertNotIn(0x0dbc1554, gf.CARGO_ADDITIONS[garage.J(model)])

    def test_cargo_sets_match_the_saved_prop_profile_in_each_archive(self):
        for model, original, choice, count, companions in (
                ('biff', 0xf9e88e66, '08c32c1b', 15, ()),
                ('transgressor', 0x119564d9, '41462083', 99, (0x92f05601,)),
                ('bison4', 0x7ab50e20, 'f05cdbe0', 27, (0xab1c1e23, 0xdd1d16a9))):
            def build(*words):
                return _make_garage_save([dict(model=model, key=0x5001, spot=0, street=True,
                                               words=(0x11111111, *words, *companions, 0x22222222))])
            with self.subTest(model=model):
                saved = build(original)
                vehicle = garage.read(saved)['vehicles'][0]
                self.assertEqual(len(vehicle['factoryOptions']['cargo']), count)
                self.assertIn(choice, vehicle['factoryOptions']['cargo'])
                self.assertNotIn('049f1660', vehicle['factoryOptions']['cargo'])
                self.assertNotIn('cargo', garage.read(build())['vehicles'][0].get('factoryOptions', {}))
                req = dict(experimental=True, mmSwaps=[dict(key='00005001', put=[choice], drop=[fl.hexid(original)])])
                edited = garage.apply(saved, req)[0]
                current = garage.read(edited)['vehicles'][0]
                self.assertEqual(current['mods']['words'], ['11111111', choice, *map(fl.hexid, companions), '22222222'])
                self.assertEqual(current['factoryOptions']['cargo'], vehicle['factoryOptions']['cargo'])
                with self.assertRaisesRegex(fl.FeatureError, 'mod_slot_locked'):
                    garage.apply(build(original, original), req)

    def test_trailer_picture_pool_is_one_part_only(self):
        import garagefactory as gf
        def read(model, *words, kids=()):
            data = _make_garage_save([dict(model=model, key=0x5001, spot=0, street=True,
                                           words=(0x11111111, *words, 0x22222222), kids=list(kids))])
            return garage.read(data)['vehicles'][0].get('factoryOptions', {}).get('sticker', [])
        parts = {0x4299b33e, 0x7c547af7, 0xf95b5d76, 0x65fb0c2f}
        for saved in parts:
            self.assertEqual(set(read('trailers', saved)), {f'{w:08x}' for w in parts})
        for ref in (0x77250e6e, 0xb4681ed9, 0x1f5b65e0):
            self.assertFalse(read('trailers', ref))
        self.assertFalse(read('trailers', 0x65fb0c2f, 0x7c547af7))
        self.assertFalse(read('mule', 0x65fb0c2f))
        item = next(iter(gf.ITEMS['sticker']))
        self.assertFalse(read('trailers', 0x4299b33e, kids=[(0x12345678, item)]))

    def test_print_lists_keep_sides_separate_and_require_a_matching_record(self):
        def read(model, *words, kids=()):
            data = _make_garage_save([dict(model=model, key=0x5001, spot=0, street=True, kids=list(kids),
                                           words=(0x11111111, *words, 0x22222222))])
            return garage.read(data)['vehicles'][0].get('factoryOptions', {})
        glass = 'ae6293fd'
        self.assertIn('b5fa667e', read('dominator', 0xfbd915be)[glass])
        self.assertNotIn(glass, read('dominator', 0xfbd915be, 0xb5fa667e))
        self.assertNotIn(glass, read('dominator', 0xfbd915be, kids=[(0x12345678, 0x7dafcd99)]))
        self.assertNotIn(glass, read('bmx', 0xb5fa667e))
        model = garage.MODELS[0x1044926f]['name']
        pair = read(model, 0x3aa9db85, 0xdf58a4d4)
        self.assertIn('bc1f13bf', pair['1ace9851'])
        self.assertIn('b73089e6', pair['b93c5532'])
        self.assertNotIn('b73089e6', pair['1ace9851'])
        self.assertNotIn('f4cdcf8e', read(model, 0x02ed6bcd)['6ae72f96'])

    @unittest.skipUnless(shutil.which('node'), 'requires Node')
    def test_headrest_replacement_across_merge_hq_and_standard(self):
        code = BUILD + section('  const stCh = (s, car, slot)', '  // borrowed fitment')
        code += section('  function stChPutHq(', "  // ---- EXPCODES' FORK: SEARCH EVERY VEHICLE")
        code += section('  function stMgPickHq(', "  // EXPCODES' FORK: FULL CARBON")
        code += section('  function mmFlat(', "  // EXPCODES' FORK: an added car")
        subprocess.run(['node'], input=code + """
const assert=require('node:assert/strict'), draft={mods:{}}, s={file:'f'},ST={mgFrom:'donor'};
const S={garage:{f:{mods:{}}}}; // No wear presets in this headrest-only catalogue.
const car={model:'1044926f',kind:'car',v:{key:'k',mods:{words:['3aa9db85','df58a4d4']}}};
const slot={slot:'1ace9851',factory:true,options:['3aa9db85','bc1f13bf','912ed24f']},cat=0x1ace9851;
const stCarData=()=>({o:{}}),store={right:{ch:'b93c5532',put:['b73089e6'],drop:['df58a4d4']}};
const stRecWords=c=>c.v.mods.words,gaDraft=()=>draft,pmWrites=()=>true,pmStore=()=>store,pmDropEmpty=()=>{};
const GE_REAR_NONE='ef849027', stLightKind=()=>null, MMHQ={data:{}};
const MM_TYRE_DECAL=505818837,stFitClashHq=()=>[],stMgKey=(from,c)=>'mg:'+c,gaTidy=()=>{},mmX=()=>true;
const M={cats:[{id:cat}],d:{optCat:new Map([[0x0f25dcf9,cat]])},words:[0x3aa9db85],
 prints:new Map([[cat,{saved:0x3aa9db85}]])},stChModel=()=>M;
const check=word=>assert.deepEqual(mmFlat(store),{put:['b73089e6',word],drop:['df58a4d4','3aa9db85']});
stMgPickHq(s,car,cat,0xbc1f13bf);check('bc1f13bf');
stChPut(s,car,slot,'912ed24f');check('912ed24f');
stMgPickHq(s,car,cat,0xbc1f13bf);check('bc1f13bf');
stChPutHq(s,car,M,cat,0x0f25dcf9);check('0f25dcf9');
stMgPickHq(s,car,cat,0x912ed24f);check('912ed24f');
stMgPickHq(s,car,cat,0x912ed24f);
assert.deepEqual(mmFlat(store),{put:['b73089e6'],drop:['df58a4d4']});
""", text=True, check=True)

    def test_stitching_replaces_the_shop_word_and_inventory_item(self):
        import garagestitch as gs
        slot, old, target = gs.SLOT, 0x00a559fa, 0x017876d7
        slot_id = garage.J('slotid_vmod_duster2_base_' + slot)
        def apply(b, word, enabled=True):
            req = dict(key='00005001', set={slot: f'{word:08x}'})
            return garage.apply(b, dict(mods=[req], experimental=enabled))[0]
        for street in (False, True):
            with self.subTest(street=street):
                b = _make_garage_save([dict(model='duster2', key=0x5001, spot=0, street=street,
                    words=(0x11111111, old, 0x22222222), kids=[(slot_id, garage.gmods.ITEM[old])])])
                choices = garage.read(b)['vehicles'][0]['extraShop'][slot]
                self.assertEqual(len(choices), 235)
                self.assertEqual(choices['017876d7'][1], '894b33')
                self.assertEqual(choices['00cba985'][1], '')
                self.assertNotIn('63d800c8', choices)
                with self.assertRaises(fl.FeatureError):
                    apply(b, target, False)
                with self.assertRaises(fl.FeatureError):
                    apply(b, 0x63d800c8)
                after = apply(b, target)
                self.assertEqual(apply(after, target), after)
                for data, part in ((after, target), (apply(after, old), old)):
                    save = fl.Save(data)
                    view = garage._view(save.text(garage.SEC_INV))
                    recs = fl.payload(save.text(garage.SEC_VEH), garage.SEC_VEH)[garage.K_RECORDS]
                    state, = garage._car_mods(view, recs).values()
                    self.assertEqual(state['words'], [0x11111111, part, 0x22222222])
                    row, = state['slots'][slot]['rows']
                    self.assertEqual((row['item'], row['slot']), (garage.gmods.ITEM[part], slot_id))

    def test_stitching_requires_a_matching_record_and_excludes_kit_parts(self):
        import garagestitch as gs
        mh, word = 0x05071b2d, 0x00a559fa
        sh = garage.J('slotid_vmod_duster2_base_' + gs.SLOT)
        own = garage.gmods.slots(mh)[gs.SLOT]['options']
        self.assertFalse(gs.extra(mh, 0xdeadbeef, own))
        self.assertFalse(gs.extra(0x43779c54, 0x945f421f, ()))
        self.assertNotIn(0x232af6c4, gs.extra(0x59b35f0c, 0x3bc85b48, ()))
        self.assertFalse(set(gs.extra(mh, 0x945f421f, own)).intersection(own))
        with self.assertRaises(fl.FeatureError):
            garage._check_mods(mh, [(gs.SLOT, 0x017876d7)])
        row = (sh, garage.gmods.ITEM[word])
        for words, kids in [((word, word), [row]), ((word,), [row, row]), ((word,), [(sh, 0x76543210)])]:
            data = _make_garage_save([dict(model='duster2', key=0x5001, spot=0, words=words, kids=kids)])
            self.assertNotIn(gs.SLOT, garage.read(data)['vehicles'][0].get('extraShop', {}))
            with self.assertRaises(fl.FeatureError):
                garage.apply(data, dict(experimental=True, mods=[
                    dict(key='00005001', set={gs.SLOT: '017876d7'})]))

    def test_stitching_on_an_empty_base_list_keeps_item_and_part_together(self):
        import garagestitch as gs
        slot = gs.SLOT
        sh = garage.J('slotid_vmod_caddy_base_' + slot)
        def change(data, word):
            return garage.apply(data, dict(experimental=True, mods=[
                dict(key='00005001', set={slot: word})]))[0]
        def make(words=(), kids=()):
            return _make_garage_save([dict(model='caddy', spot=0, key=0x5001, street=True,
                words=(0x11111111, *words, 0x22222222), kids=list(kids))])
        def read(b):
            return garage.read(b)['vehicles'][0]
        b = make()
        choices = read(b)['extraShop'][slot]
        self.assertEqual(len(choices), 251)
        self.assertEqual(choices['00a559fa'][1], 'd9a600')
        self.assertEqual(choices['416805ab'][1], '')
        self.assertNotIn('63d800c8', choices)
        with self.assertRaises(fl.FeatureError):
            change(b, '63d800c8')
        after = change(b, '00a559fa')
        self.assertEqual(read(after)['mods']['slots'][slot], dict(part='00a559fa', item='75821d6f', locked=False))
        self.assertEqual(change(after, '00a559fa'), after)
        cleared = change(change(after, '416805ab'), None)
        self.assertEqual(read(cleared)['mods'], read(b)['mods'])
        for words, kids in [([0x00a559fa], []), ([], [(sh, 0x75821d6f)]), ([0x78240f42], []),
                            ([], [(0x76543210, min(gs.OTHER_ITEMS))]),
                            ([0x00a559fa], [(sh, 0xdeadbeef)])]:
            partial = make(words, kids)
            self.assertNotIn(slot, read(partial).get('extraShop', {}))
            with self.assertRaises(fl.FeatureError):
                change(partial, '416805ab')

    def test_inventory_paint_links_remain_separate_from_stitching(self):
        old = {'respray_ext_bumper_f': '07df38dc', 'respray_ext_bumper_r': '0294ace6',
               'respray_ext_mirrors': '05831c4d', 'respray_int_stitching': '00a559fa'}
        choices = {'respray_ext_bumper_f': '0dacc1f7', 'respray_ext_bumper_r': '60b74bbd',
                   'respray_ext_mirrors': 'ce130ac0', 'respray_int_stitching': '00cba985'}
        words = [int(v, 16) for v in old.values()]
        kids = [(garage.J('slotid_vmod_phantom3_base_' + slot), garage.gmods.ITEM[int(v, 16)])
                for slot, v in old.items()]
        data = _make_garage_save([dict(model='phantom3', spot=0, key=0x5001, street=True,
                                        words=(0x11111111, *words, 0x22222222), kids=kids)])
        def write(b, pairs):
            return garage.apply(b, dict(experimental=True, mods=[dict(key='00005001', set=pairs)]))[0]
        extra = garage.read(data)['vehicles'][0]['extraShop']
        for slot, part in choices.items():
            self.assertIn(part, extra[slot])
        self.assertNotIn('184518a6', extra['respray_ext_mirrors'])
        for slot, part in [('respray_ext_mirrors', '184518a6'), ('respray_ext_bumper_f', '60b74bbd'),
                           ('respray_int_stitching', '0dacc1f7')]:
            with self.assertRaises(fl.FeatureError):
                write(data, {slot: part})
        changed = write(data, choices)
        self.assertEqual(changed, write(changed, choices))
        for blob, want in ((changed, choices), (write(changed, old), old)):
            slots = garage.read(blob)['vehicles'][0]['mods']['slots']
            self.assertEqual({k: slots[k]['part'] for k in want}, want)

    def test_both_axle_rim_scale_excludes_front_and_rear_overrides(self):
        slot = 'wheel_rim_size'
        def make(*parts):
            return _make_garage_save([dict(model='traileruld1', spot=0, key=0x5001,
                    words=(0x11111111, 0x07ebdfb6, *parts, 0x22222222))])
        req = dict(experimental=True, mods=[dict(key='00005001', set={slot: '263d836e'})])
        source = make()
        options = garage.read(source)['vehicles'][0]['extraShop'][slot]
        self.assertEqual(len(options), 9)
        self.assertIn('0.56×', options['263d836e'][0])
        after = garage.apply(source, req)[0]
        self.assertEqual(after, garage.apply(after, req)[0])
        self.assertEqual(garage.read(after)['vehicles'][0]['mods']['slots'][slot]['part'], '263d836e')
        import garageshop
        self.assertEqual(len(garageshop.SPLIT_RIMS), 72)
        for word in (0x06221560, 0x06973798):
            self.assertIn(word, garageshop.SPLIT_RIMS)
            blocked = make(word)
            self.assertNotIn(slot, garage.read(blocked)['vehicles'][0].get('extraShop', {}))
            with self.assertRaises(fl.FeatureError):
                garage.apply(blocked, req)

    @unittest.skipUnless(shutil.which('node'), 'requires Node')
    def test_extra_shop_is_per_parked_record_and_preserves_original_lists(self):
        code = section('  function geSlots(', '  // 1.55.0: an option')
        code += section('  function stSlotGroup(sl)', '  const stCatOf =')
        subprocess.run(['node'], input=code + """
const assert=require('node:assert/strict');
const GE_GROUPS=[['wheels','Wheels',['wheel_rim_size']],['finish','Finishes',['respray_ext_bumper_f']]];
assert.equal(stSlotGroup({slot:'wheel_rim_size',paint:{},shopExtra:{}}),'wheels');
assert.equal(stSlotGroup({slot:'respray_int_stitching',paint:{},shopExtra:{}}),'interior');
assert.equal(stSlotGroup({slot:'respray_ext_bumper_f',paint:{},shopExtra:{}}),'finish');
const slot='respray_ext_bumper_f', model='02e19879', draft={}, gaDraft=()=>draft;
const orig=[{slot,options:['07df38dc']},{slot:'bonnet',options:['12345678']}];
const S={garage:{f:{mods:{models:{[model]:orig}}}}};
const v={where:'garage',key:'k',modEdit:true,extraShop:{[slot]:{'0dacc1f7':['Tertiary','']}},
         mods:{slots:{[slot]:{part:'07df38dc'}}}};
const car={model,kind:'car',v},slots=()=>geSlots('f',model,car);
assert.deepEqual(slots()[0].options,['07df38dc','0dacc1f7']);
assert.equal(slots()[1],orig[1]);
assert.deepEqual(orig[0].options,['07df38dc']);
for(const kind of ['add','model'])assert.equal(geSlots('f',model,{kind,model,v}),orig);
for(const prop of [{where:'street'},{modEdit:false},{modded:true},{extraShop:null}])
 assert.equal(geSlots('f',model,{...car,v:{...v,...prop}}),orig);
v.mods.slots[slot].locked=true;assert.equal(slots()[0],orig[0]);
v.mods.slots[slot].locked=false;draft.specs={k:'police'};assert.equal(slots(),orig);
""", text=True, check=True)

    def test_body_shell_requires_a_saved_control_and_excludes_kit_conflicts(self):
        def sample(*words, kids=()):
            return _make_garage_save([dict(model='dominator', spot=0, key=0x5001, street=True,
                words=(0x11111111, *words, 0x22222222), kids=list(kids))])
        def read(b):
            return garage.read(b)['vehicles'][0].get('bodyFinish')
        def choose(b, put, drop):
            return garage.apply(b, dict(experimental=True, mmSwaps=[
                dict(key='00005001', put=put, drop=[drop])]))[0]
        base = 0x86dc1a2a
        before = sample(base)
        source = read(before)
        self.assertIn('Twill Weave Gloss Carbon', source['names']['218276aa'])
        self.assertNotIn('653efe01', source['names'])
        after = choose(before, ['218276aa'], '86dc1a2a')
        self.assertEqual(read(after), source)
        self.assertEqual(fl.Save(before).text(garage.SEC_INV), fl.Save(after).text(garage.SEC_INV))
        restored = choose(after, ['86dc1a2a'], '218276aa')
        self.assertEqual(fl.Save(before).text(garage.SEC_VEH), fl.Save(restored).text(garage.SEC_VEH))
        for words in [(), (base, base), (base, 0x33dcd1d4), (0x653efe01,), (0xf1366edd,)]:
            self.assertIsNone(read(sample(*words)))
        self.assertIsNone(read(sample(base, kids=[(0x76543210, 0xa5c5b401)])))
        for put in [['218276aa', '33dcd1d4'], ['218276aa', '97726f71']]:
            with self.assertRaises(fl.FeatureError):
                choose(before, put, '86dc1a2a')

    def test_headlight_bulbs_require_one_matching_layout_and_no_inventory(self):
        import garagebulbs
        import garagefactory as gf
        def read(model, *words, kids=()):
            data = _make_garage_save([dict(model=model, spot=0, key=0x5001, street=True,
                words=(0x11111111, *words, 0x22222222), kids=list(kids))])
            return garage.read(data)['vehicles'][0].get('bulbList')
        choices = read('caddy')
        self.assertEqual(len(choices['names']), 15)
        self.assertEqual(choices['names']['056465f6'], 'Warm Halogen bulbs')
        self.assertEqual(choices['colors']['056465f6'], 'ffc57a')
        self.assertEqual(read('caddy', 0x056465f6), choices)
        for words in [(0x056465f6, 0x056465f6), (0x19faac8c,), (0x1082b7df,)]:
            self.assertIsNone(read('caddy', *words))
        self.assertIsNone(read('caddy', kids=[(0x76543210, next(iter(gf.ITEMS[garagebulbs.SLOT])))]))
        self.assertIsNone(garagebulbs.available(garage.J('caddy'), 0, [], []))
        self.assertIsNone(read('pulsebike'))
        self.assertIsNone(read('dominator'))

    def test_headlight_purchase_and_factory_reset_are_different(self):
        slot = 'light_tint_front'
        def change(data, word):
            return garage.apply(data, dict(experimental=True, mods=[
                dict(key='00005001', set={slot: word})]))[0]
        def read(data):
            return garage.read(data)['vehicles'][0]['mods']['slots'][slot]
        b = _make_garage_save([dict(model='tiptruck', spot=0, key=0x5001, street=True,
            words=(0x11111111, 0x22222222), kids=[(0x76543210, 0x12345678)])])
        self.assertEqual(len(garage.read(b)['vehicles'][0]['extraShop'][slot]), 14)
        purchased = change(b, '23ec9125')
        self.assertEqual(read(purchased), dict(part='23ec9125', item='39f706b8', locked=False))
        self.assertEqual(change(purchased, '23ec9125'), purchased)
        blue = change(purchased, '7cbe8f76')
        self.assertEqual(read(blue), dict(part='7cbe8f76', item='a667291c', locked=False))
        self.assertEqual(read(change(blue, None)), read(b))

    def test_headlights_skip_incomplete_and_conflicting_rows(self):
        slot = 'light_tint_front'
        sh = garage.J('slotid_vmod_tiptruck_base_' + slot)
        for words, kids in [([0x23ec9125], []), ([], [(sh, 0x39f706b8)]),
                            ([0x23ec9125], [(sh, 0xa667291c)]),
                            ([0x23ec9125], [(0x76543210, 0x39f706b8)])]:
            b = _make_garage_save([dict(model='tiptruck', spot=0, key=0x5001, street=True,
                words=(0x11111111, *words, 0x22222222), kids=kids)])
            self.assertNotIn(slot, garage.read(b)['vehicles'][0].get('extraShop', {}))
            with self.assertRaises(fl.FeatureError):
                garage.apply(b, dict(experimental=True, mods=[dict(key='00005001', set={slot: '7cbe8f76'})]))

    def test_indicator_lenses_keep_their_own_slots_and_no_inventory_row(self):
        slots = {'indicator_tint_front': '8e58abd0', 'indicator_tint_rear': '5bac716a',
                 'light_tint_rear': '174ff8a9'}
        def change(data, edits):
            return garage.apply(data, dict(experimental=True, mods=[
                dict(key='00005001', set=edits)]))[0]
        def record(data):
            rec, = fl.payload(fl.Save(data).text(garage.SEC_VEH), garage.SEC_VEH)[garage.K_RECORDS]
            return bytes(rec[garage.K_REC_BYTES]['$data'])
        b = _make_garage_save([dict(model='tiptruck', spot=0, key=0x5001, street=True,
            words=(0x11111111, 0x22222222), kids=[(0x76543210, 0x12345678)])])
        choices = garage.read(b)['vehicles'][0]['lampLists']
        self.assertEqual({row['slot']: len(row['parts']) for row in choices},
                         {'indicator_tint_front': 13, 'indicator_tint_rear': 12, 'light_tint_rear': 12})
        self.assertEqual(garage.J('indicator_tint_front'), 0xd0fabda3)
        self.assertEqual(garage.J('indicator_tint_rear'), 0xd3e631b2)
        after = change(b, slots)
        self.assertEqual(change(after, {f'{garage.J(k):08x}': w for k, w in slots.items()}), after)
        self.assertEqual(fl.Save(b).text(garage.SEC_INV), fl.Save(after).text(garage.SEC_INV))
        swapped = change(after, {'indicator_tint_front': '6b67bfce', 'indicator_tint_rear': None})
        saved = garage.read(swapped)['vehicles'][0]['mods']['slots']
        self.assertEqual(saved['indicator_tint_front']['part'], '6b67bfce')
        self.assertIsNone(saved['indicator_tint_rear']['part'])
        self.assertEqual(saved['light_tint_rear']['part'], slots['light_tint_rear'])
        self.assertEqual(record(change(swapped, {k: None for k in slots})), record(b))
        with self.assertRaisesRegex(fl.FeatureError, 'experimental_only'):
            garage.apply(b, dict(mods=[dict(key='00005001', set=slots)]))

    def test_extra_tints_preserve_disputed_colours_duplicates_and_inventory(self):
        import garagelamps
        slot, part = 'indicator_tint_rear', 0x4d64a41c
        def make(*words, model='tiptruck', kids=()):
            return _make_garage_save([dict(model=model, spot=0, key=0x5001, street=True,
                words=(0x11111111, *words, 0x22222222), kids=list(kids))])
        def reject(data, value):
            with self.assertRaises(fl.FeatureError):
                garage.apply(data, dict(experimental=True, mods=[
                    dict(key='00005001', set={slot: value})]))
        b = make()
        for w in ('9eb4c60d', '6ddd22dd', '6b67bfce', 'ffffffff'):
            reject(b, w)
        sh = garage.J('slotid_vmod_tiptruck_base_indicator_tint_rear')
        for locked in (make(0x9eb4c60d), make(0x6ddd22dd), make(part, part),
                       make(kids=[(sh, 0x12345678)]), make(model='bmx')):
            car = garage.read(locked)['vehicles'][0]
            self.assertNotIn(slot, [x['slot'] for x in car.get('lampLists', [])])
            reject(locked, '4d64a41c')
        self.assertFalse(garagelamps.available(garage.J('tiptruck'), 0xdeadbeef, ()))
        self.assertFalse(garagelamps.available(garage.J('bmx'), garage.J('bmx_base_spec'), ()))
        with self.assertRaises(fl.FeatureError):
            garage._check_mods(garage.J('tiptruck'), [(slot, part)], force=True)

    @unittest.skipUnless(shutil.which('node'), 'requires Node')
    def test_extra_indicators_are_in_lights_for_the_current_record_only(self):
        code = section('  function geSlots(', '  // 1.55.0: an option')
        code += section('  function stSlotGroup(sl)', '  const stCatOf =')
        subprocess.run(['node'], input=code + """
const assert=require('node:assert/strict'), model='02e19879', slot='indicator_tint_front';
const orig=[{slot:'bumper_f'}],draft={},gaDraft=()=>draft,T=String;
const S={garage:{f:{mods:{models:{[model]:orig}}}}};
const v={key:'k',where:'garage',modEdit:true,mods:{slots:{[slot]:{part:null,locked:false}}},
 lampLists:[{slot,label:'Front indicator tint',parts:{'587d2bd8':'Green'}}]};
const car={model,kind:'car',v},slots=()=>geSlots('f',model,car);
const sl=slots()[1];
assert.equal(stSlotGroup(sl),'lights');assert.equal(sl.paint['587d2bd8'],'a6ff9c');
assert.match(geExtraNote(sl),/None removes the tint/);
assert.equal(sl.model3d,false);assert.equal(sl.nullable,true);
assert.equal(orig.length,1);assert.equal(geSlots('f',model),orig);
v.mods.slots[slot].locked=true;assert.deepEqual(slots(),orig);
v.mods.slots[slot].locked=false;draft.specs={k:'police'};assert.deepEqual(slots(),orig);
""", text=True, check=True)

    def test_factory_seed_exchanges_one_id_on_its_own_model(self):
        import garageseeds as seeds
        def make(words, kids=(), model='airtug'):
            return _make_garage_save([dict(model=model, key=0x5001, spot=0, street=True,
                                            words=(0x11111111, *words, 0x22222222), kids=list(kids))])
        def change(data, old, new, experimental=True):
            swap = dict(key='00005001', put=new, drop=old)
            return garage.apply(data, dict(experimental=experimental, mmSwaps=[swap]))[0]
        def record(data):
            rec, = fl.payload(fl.Save(data).text(garage.SEC_VEH), garage.SEC_VEH)[garage.K_RECORDS]
            return bytes(rec[garage.K_REC_BYTES]['$data'])
        old, new = ['eeb7f622'], ['c7252588']
        before = make((0xeeb7f622,), [(0x12345678, 0x76543210)])
        car = garage.read(before)['vehicles'][0]
        self.assertEqual(car['factoryLists'][seeds.SLOT], 'Factory seed')
        self.assertEqual(car['factoryNames'][new[0]], 'Seed 97 · c7252588')
        self.assertEqual(car['factoryNames'][old[0]], 'Seed 115 · eeb7f622')
        with self.assertRaisesRegex(fl.FeatureError, 'experimental_only'):
            change(before, old, new, False)
        with self.assertRaisesRegex(fl.FeatureError, 'mod_slot_locked'):
            garage.apply(before, dict(experimental=True, specs=[dict(key='00005001', police=True)],
                                       mmSwaps=[dict(key='00005001', put=new, drop=old)]))
        after = change(before, old, new)
        self.assertEqual(after, change(after, old, new))
        self.assertEqual(fl.Save(before).text(garage.SEC_INV), fl.Save(after).text(garage.SEC_INV))
        self.assertEqual(garage.read(after)['vehicles'][0]['mods']['words'], ['11111111', *new, '22222222'])
        self.assertEqual(record(before), record(change(after, new, old)))
        for data in [make(()), make((0xeeb7f622, 0xeeb7f622)), make((0xeeb7f622, 0x1e81c827)),
                     make((0xeeb7f622,), [(0x12345678, 0xc7252588)]), make((0xeeb7f622,), model='bmx')]:
            self.assertNotIn(seeds.SLOT, garage.read(data)['vehicles'][0].get('factoryOptions', {}))
            with self.assertRaises(fl.FeatureError):
                change(data, old, new)
        for args in [(old, []), ([], new), (old, ['1e81c827']), (old, ['795f940e'])]:
            with self.assertRaises(fl.FeatureError):
                change(before, *args)
        self.assertFalse(seeds.available(garage.J('airtug'), 0, (0xeeb7f622,), []))

    def test_seed_controls_keep_dominator_and_bmx_separate(self):
        import garageseeds as seeds
        for model, count in [('dominator', 5), ('bmx', 6)]:
            parts = seeds.available(garage.J(model), garage.J(model+'_base_spec'), [0x795f940e], [])
            self.assertEqual(len(parts), count)
            self.assertEqual(len(parts), len(set(parts)))
        for mh, (spec, values) in seeds.MODELS.items():
            self.assertEqual(spec, garage.J(garage.MODELS[mh]['name']+'_base_spec'))
            self.assertGreater(len(values), 1)
            self.assertFalse(set(values).intersection(garage.VARIANT_OMITTED))
            self.assertTrue(set(values).issubset(seeds.VALUES))

    def test_alternate_spec_comparison_keeps_part_edits_read_only(self):
        import struct
        from test_garage_vehstats_157 import street_record, save_with
        model, key = 'stanierg2', 0x5001
        raw = bytearray(street_record(spec=model, words=(0x11111111, 0x41c9fac3, 0x11111111, 0x22222222)))
        struct.pack_into('<I', raw, 16, garage.J('stanierg2_taxi_spec'))
        data = save_with([(key, bytes(raw))], [dict(model=model, key=key, spot=0)])
        car = garage.read(data)['vehicles'][0]
        self.assertEqual(car['recordSpec'], 'c9034744')
        self.assertEqual(car['recordComparison']['parts'], '111111111111111122222222')
        self.assertIn('41c9fac3', car['recordComparison']['ignored'])
        self.assertFalse(car['modEdit'])
        self.assertNotIn('factoryOptions', car)
        with self.assertRaisesRegex(fl.FeatureError, 'read_only'):
            garage.apply(data, dict(experimental=True, mmSwaps=[dict(key='00005001', put=['12345678'], drop=[])]))
        other = save_with([(key, bytes(raw))], [dict(model='bmx', key=key, spot=0)])
        self.assertNotIn('recordComparison', garage.read(other)['vehicles'][0])

    @unittest.skipUnless(shutil.which('node'), 'requires Node')
    def test_inspector_comparison_matches_order_counts_and_spec(self):
        code = HEX + next(line for line in APP.splitlines() if line.startswith('  const esc =')) + section('  let stEvidence =', '  function stEvidenceUi(')
        subprocess.run(['node'], input=code + """
const assert=require('node:assert/strict'),T=String,nf=new Intl.NumberFormat('en');
const a='11111111', b='22222222', c='33333333', m='aaaaaaaa', spec='12345678', other='12345679';
const rec={parts:[a,b,a],spec,ignored:new Set([c]),ids:new Set([a,b])};
assert.deepEqual(stRecordDiff([a,c,b,a],rec),{ordered:true,missing:[],extra:[]});
assert.deepEqual(stRecordDiff([a,b,b],rec),{ordered:false,missing:[b],extra:[a]});
assert.match(stComparisonUi([b,a,a],rec),/another order/);
stEvidence={models:{[m]:[[spec,a,'direct',3,b],[other,b,'direct',3,c]]},
 configs:{[m]:[[spec,a,a+b+a,'unmatched'],[other,b,a+b+a,'unmatched']]},
 slots:{},labels:{},specLabels:{[m+spec]:'<test>'}};
const txt=stEvidenceRows(m,'',0,false,spec,rec);
assert.match(txt,/In your save/);assert.match(txt,/&lt;test&gt;/);
assert(!txt.includes(other));assert(!txt.includes('data-act='));
assert.match(stConfigRows(m,'',0,spec,rec),/Same part IDs in the same order/);
assert.doesNotMatch(stConfigRows(m,'',0,other,rec),/Same part IDs/);
""", text=True, check=True)

    def test_hq_glass_restores_the_original_channel_with_one_word(self):
        import garagetints
        def make(words, kids=()):
            return _make_garage_save([dict(model='dominator', spot=0, key=0x5001, street=True,
                                            words=(0x11111111, *words, 0x22222222), kids=list(kids))])
        def edit(data, old, target, exp=True, **extra):
            swap = dict(key='00005001', put=target, drop=old)
            return garage.apply(data, dict(experimental=exp, mmSwaps=[swap], **extra))[0]
        old, original = ['19f49b7b'], ['d5cb132d']
        before = make((0x19f49b7b,))
        self.assertEqual(garage.read(before)['vehicles'][0]['factoryTints'], {'gA': original[0]})
        restored = edit(before, old, original)
        self.assertEqual(edit(restored, old, original), restored)
        self.assertEqual(garage.read(restored)['vehicles'][0]['mods']['words'], ['11111111', *original, '22222222'])
        self.assertEqual(fl.Save(before).text(garage.SEC_INV), fl.Save(restored).text(garage.SEC_INV))
        rev = edit(restored, original, old)
        self.assertEqual(garage.read(before)['vehicles'][0]['mods'], garage.read(rev)['vehicles'][0]['mods'])
        with self.assertRaisesRegex(fl.FeatureError, 'experimental_only'):
            edit(before, old, original, False)
        with self.assertRaisesRegex(fl.FeatureError, 'mod_slot_locked'):
            edit(before, old, original, specs=[dict(key='00005001', police=True)])
        for data in (make(()), make((0x19f49b7b, 0x19f49b7b)),
                     make((0x19f49b7b, next(iter(garagetints.PARENTS)))),
                     make((0x19f49b7b,), [(0x12345678, next(iter(garagetints.ITEMS)))])):
            self.assertNotIn('factoryTints', garage.read(data)['vehicles'][0])
            with self.assertRaises(fl.FeatureError):
                edit(data, old, original)
        for choice in (['63372268'], ['ae53da7b'], original + [fl.hexid(next(iter(garagetints.PARENTS)))]):
            with self.assertRaises(fl.FeatureError):
                edit(before, old, choice)

    @unittest.skipUnless(shutil.which('node'), 'requires Node')
    def test_factory_tint_requires_experimental_and_no_pending_set(self):
        code = FINISH_LAYERS + section('  function stLightPick(', '  // Use swatches only')
        subprocess.run(['node'], input=code + """
const assert=require('node:assert/strict'),MMHQ={game:{v:10}},draft={};
const store={},stLamp=()=>null,pmStore=()=>store,pmDropEmpty=()=>{},gaTidy=()=>{};
let exp=false;
const mmX=()=>exp,gaDraft=()=>draft,stLightSaved=()=>[0x19f49b7b];
const car={kind:'car',v:{where:'garage',key:'k',modEdit:true,factoryTints:{gA:'d5cb132d'}}};
const click=(k='gA')=>stLightPick({file:'fixture'},car,k,0xd5cb132d);
assert.equal(click(),false);exp=true;
assert.equal(click('gC'),false);
draft.specs={k:true};assert.equal(click(),false);delete draft.specs;
store['mg:lt:gk']={put:['11223344']};assert.equal(click(),false);delete store['mg:lt:gk'];
click();assert.deepEqual(store['mg:lt:gA'].drop,['19f49b7b']);assert.deepEqual(store['mg:lt:gA'].put,['d5cb132d']);
exp=false;click();assert.deepEqual(store,{});
""", text=True, check=True)

    def test_factory_wheel_sets_change_only_matching_parts(self):
        import garagewheelsets as wheels
        contexts = wheels.MODELS[garage.J('trailerbox')][1]
        fixed, choices = next((f, c) for f, c in contexts if '964ccf15' in c)
        before, target = '964ccf15', '76498f0f'
        def make(key, other=(), kids=()):
            side, tread, tyre = choices[key]
            return _make_garage_save([dict(model='trailerbox', spot=0, key=0x5001, street=True, kids=list(kids),
                                            words=(0x11111111, side, *fixed, tread, tyre, *other, 0x22222222))])
        def edit(data, key, exp=True, **extra):
            return garage.apply(data, dict(experimental=exp, mmSwaps=[dict(key='00005001', wheelSet=key, **extra)]))[0]
        data = make(before)
        saved = edit(data, target)
        def record(b):
            rows = fl.payload(fl.Save(b).text(garage.SEC_VEH), garage.SEC_VEH)[garage.K_RECORDS]
            return bytes(rows[0][garage.K_REC_BYTES]['$data'])
        self.assertEqual(record(saved), record(make(target)))
        self.assertEqual(edit(saved, target), saved)
        self.assertEqual(record(edit(saved, before)), record(data))
        self.assertEqual(fl.Save(data).text(garage.SEC_INV), fl.Save(saved).text(garage.SEC_INV))
        self.assertEqual(garage.read(saved)['vehicles'][0]['wheelSets']['current'], target)
        with self.assertRaisesRegex(fl.FeatureError, 'experimental_only'):
            edit(data, target, False)
        with self.assertRaisesRegex(fl.FeatureError, 'mod_slot_locked'):
            edit(data, target, drop=[fl.hexid(choices[before][0])])
        info = garage.read(data)['vehicles'][0]['wheelSets']
        self.assertEqual(info['tyres'], {before: '56da48e9', target: '56544852'})
        self.assertIn('56da48e9', info['locked'])
        for bad in (make(before, [choices[before][0]]), make(before, [0xe5bd33d5]),
                    make(before, [0x56544852]), make(before, [0x72064837]), make(before, [0x10554532]),
                    make(before, kids=[(garage.J('slotid_vmod_trailerbox_base_tyres'), 0x12345678)]),
                    make(before, kids=[(0x12345678, 0x56da48e9)]),
                    make(before, kids=[(garage.J('slotid_vmod_trailerbox_base_tyre_presets'), 0x12345678)])):
            self.assertNotIn('wheelSets', garage.read(bad)['vehicles'][0])
            with self.assertRaises(fl.FeatureError):
                edit(bad, target)
        for k in (None, False, [], 'ffffffff', '24d2cf26'):
            with self.assertRaises(fl.FeatureError):
                edit(data, k)

    @unittest.skipUnless(shutil.which('node'), 'requires Node')
    def test_factory_wheel_sets_serialize_a_choice_without_part_ids(self):
        code = (section('  function stChPut(', '  // borrowed fitment') +
                section('  function mmFlat(', "  // EXPCODES' FORK: an added car's Mod-shop") +
                section('  function gaEdit(g)', '  // a plate as read()'))
        subprocess.run(['node'], input=code + """
const assert=require('node:assert/strict'), store={}, key='00005001', gaCount=()=>1;
const sl={slot:'factory_wheels',wheelSets:{current:'964ccf15'},options:['964ccf15','76498f0f']};
let exp=false;
const pmStore=()=>store, pmDropEmpty=()=>{}, mmX=()=>exp;
const pick=w=>stChPut({file:'fixture'},{},sl,w);
pick('76498f0f');assert.deepEqual(store,{});
exp=true;pick('ffffffff');assert.deepEqual(store,{});
pick('76498f0f');
assert.deepEqual(gaEdit({mm:{[key]:store},exp:true}),{experimental:true,mmSwaps:[{key,put:[],drop:[],wheelSet:'76498f0f'}]});
exp=false;pick('964ccf15');assert.deepEqual(store,{});
""", text=True, check=True)

    def test_wheel_set_companion_positions(self):
        import garagewheelsets as wheels
        for model, before, target, companion in (
                ('biff', '7f7ece5c', 'c19d8df2', 0x61a6c996),
                ('mammatus', '1dc7bc5d', '0aea3db1', 0x549e9722),
                ('mammatus', '1dc7bc5d', 'e30dc6ea', 0xaa945173)):
            groups = wheels.MODELS[garage.J(model)][1]
            fixed, choices = next((f, c) for f, c in groups if before in c and target in c)
            anchor = (0xcc77e5bb, 0x6a05ab99) if model == 'biff' else ()

            def make(words):
                return _make_garage_save([dict(model=model, spot=0, key=0x5001, street=True, words=words)])

            def change(b, key):
                return garage.apply(b, dict(experimental=True, mmSwaps=[
                    dict(key='00005001', wheelSet=key)]))[0]

            def record(b):
                rows = fl.payload(fl.Save(b).text(garage.SEC_VEH), garage.SEC_VEH)[garage.K_RECORDS]
                return bytes(rows[0][garage.K_REC_BYTES]['$data'])

            start = (0x11111111, *fixed, choices[before][0], *anchor, 0x22222222)
            end = (0x11111111, *fixed, choices[target][0], companion, *anchor, 0x22222222)
            data = make(start)
            out = change(data, target)
            self.assertEqual(record(out), record(make(end)))
            self.assertEqual(change(out, target), out)
            self.assertEqual(record(change(out, before)), record(data))
            for invalid in ((companion, *start), (*end, companion),
                            (companion, *(x for x in end if x != companion))):
                bad = make(invalid)
                self.assertNotIn('wheelSets', garage.read(bad)['vehicles'][0])
                with self.assertRaises(fl.FeatureError):
                    change(bad, before)

    def test_wheel_set_preserves_rim_paint(self):
        import garagewheelsets as wheels
        for model, before, target, tone in (
                ('rentalbus', 'ae121f28', 'ef5d9fd0', 0xfd6d117c),
                ('duster', 'f24a74c1', '69948b5e', 0x0575cea5)):
            groups = wheels.MODELS[garage.J(model)][1]
            fixed, choices = next((f, c) for f, c in groups if tone in f and before in c and target in c)
            def make(key, paint=True):
                words = [0x11111111, *choices[key], *fixed, 0x22222222]
                if not paint:
                    words.remove(tone)
                return _make_garage_save([dict(model=model, spot=0, key=0x5001, street=True, words=words)])

            def change(b, key, **extra):
                return garage.apply(b, dict(experimental=True, mmSwaps=[
                    dict(key='00005001', wheelSet=key, **extra)]))[0]

            data = make(before)
            updated = change(data, target)
            current = garage.read(updated)['vehicles'][0]
            self.assertEqual(current['wheelSets']['current'], target)
            self.assertIn(fl.hexid(tone), current['wheelSets']['locked'])
            self.assertEqual(current['mods']['words'], garage.read(make(target))['vehicles'][0]['mods']['words'])
            self.assertEqual(change(updated, target), updated)
            self.assertEqual(garage.read(change(updated, before))['vehicles'][0]['mods']['words'],
                             garage.read(data)['vehicles'][0]['mods']['words'])
            self.assertNotIn('wheelSets', garage.read(make(before, False))['vehicles'][0])
            with self.assertRaises(fl.FeatureError):
                change(data, target, drop=[fl.hexid(tone)])

    def test_wheel_set_keeps_the_saved_tire_wear(self):
        def change(data, target, **extra):
            return garage.apply(data, dict(experimental=True, mmSwaps=[
                dict(key='00005001', wheelSet=target, **extra)]))[0]

        for wear in (0x16f1ee64, 0x312fcc96):
            original = (0x11111111, 0xaa14fedf, wear, 0xc3ae90cd, 0xd4fad341, 0x8cc24139, 0x22222222)
            b = _make_garage_save([dict(model='jet', spot=0, key=0x5001, street=True, words=original)])
            first = garage.read(b)['vehicles'][0]
            self.assertEqual(first['wheelSets']['current'], '2b9f8a97')
            out = change(b, 'a9be7ff5')
            loaded = garage.read(out)['vehicles'][0]
            self.assertEqual(loaded['wheelSets']['current'], 'a9be7ff5')
            self.assertEqual(loaded['mods']['words'], ['11111111', '7358419e', fl.hexid(wear),
                                                      'c3ae90cd', 'd4fad341', '8cc24139', '22222222'])
            self.assertEqual(change(out, 'a9be7ff5'), out)
            self.assertEqual(garage.read(change(out, '2b9f8a97'))['vehicles'][0]['mods'], first['mods'])
            with self.assertRaisesRegex(fl.FeatureError, 'mod_slot_locked'):
                change(b, 'a9be7ff5', drop=[fl.hexid(wear)])

    def test_front_door_optional_and_embedded_words(self):
        def make(words, kids=()):
            return _make_garage_save([dict(model='benson', key=0x5001, street=True, spot=0, words=words, kids=list(kids))])

        def pick(data, put, drop, experimental=True):
            return garage.apply(data, dict(experimental=experimental, mmSwaps=[
                dict(key='00005001', put=put, drop=drop)]))[0]

        def car(data):
            return garage.read(data)['vehicles'][0]

        slot = 'doors_front'
        saved = (0x11111111, 0x133dd64b, 0xa4d10587, 0x22222222)
        b = make(saved)
        first = car(b)
        self.assertIn(slot, first['optionalLists'])
        self.assertEqual(set(first['factoryOptions'][slot]), {'f458d117', '08b5e4d1', 'ed0d017c', '30719d6f'})
        for part in first['factoryOptions'][slot]:
            out = pick(b, [part], [])
            self.assertEqual(car(out)['mods']['words'], first['mods']['words'] + [part])
            self.assertEqual(pick(out, [part], []), out)
            self.assertEqual(car(pick(out, [], [part]))['mods'], first['mods'])
        embedded = make((*saved[:-1], 0x08b5e4d1, saved[-1]))
        self.assertNotIn(slot, car(embedded).get('optionalLists', []))
        changed = pick(embedded, ['30719d6f'], ['08b5e4d1'])
        self.assertEqual(car(changed)['mods']['words'][-2:], ['30719d6f', '22222222'])
        self.assertEqual(car(pick(changed, ['08b5e4d1'], ['30719d6f']))['mods'], car(embedded)['mods'])
        with self.assertRaisesRegex(fl.FeatureError, 'mod_slot_locked'):
            pick(embedded, [], ['08b5e4d1'])
        with self.assertRaisesRegex(fl.FeatureError, 'experimental_only'):
            pick(b, ['f458d117'], [], False)

    def test_front_door_requires_one_matching_source(self):
        m, part = 'benson', '08b5e4d1'
        def make(words, kids=()):
            return _make_garage_save([dict(model=m, key=0x5001, street=True, spot=0, words=words, kids=list(kids))])

        def blocked(b, put, drop=()):
            with self.assertRaisesRegex(fl.FeatureError, 'mod_slot_locked'):
                garage.apply(b, dict(experimental=True, mmSwaps=[dict(key='00005001', put=put, drop=list(drop))]))

        saved = (0x11111111, 0x133dd64b, 0x22222222)
        sh = garage.J('slotid_vmod_benson_base_doors_front')
        for data in (make(saved, [(sh, 0x12345678)]), make(saved, [(1, 0x08ad99c5)]),
                     make((0x11111111,)), make((*saved, 0x133dd64b)), make((*saved, 0x7731ed16)),
                     make((*saved, 0x32ecdfd5)), make((*saved, 0xf458d117, 0x08b5e4d1))):
            self.assertNotIn('doors_front', garage.read(data)['vehicles'][0].get('factoryOptions', {}))
            blocked(data, [part])
        for put in (['9b4b91fe'], ['7731ed16'], ['32ecdfd5'], [part, 'f458d117']):
            blocked(make(saved), put)
        blocked(make(saved), [part], ['133dd64b'])

    def test_front_and_rear_door_paint_order_and_reset(self):
        front, rear = 'f458d117', 'd3c30ff0'
        original = (0x11111111, 0xa4d10587, 0x22935640, 0x22222222)

        def make(words):
            return _make_garage_save([dict(model='mule', key=0x5001, street=True, spot=0, words=words)])

        def edit(data, put=(), drop=()):
            return garage.apply(data, dict(experimental=True, mmSwaps=[
                dict(key='00005001', put=list(put), drop=list(drop))]))[0]

        def saved(data):
            return garage.read(data)['vehicles'][0]

        data = make(original)
        before = saved(data)['mods']['words']
        first = edit(data, [rear, front])
        self.assertEqual(edit(data, [front, rear]), first)
        self.assertEqual(edit(first, [rear, front]), first)
        self.assertEqual(saved(first)['mods']['words'], before + [front, rear])
        for word, keep in [(front, rear), (rear, front)]:
            less = edit(first, drop=[word])
            self.assertEqual(saved(less)['mods']['words'], before + [keep])
            self.assertEqual(saved(edit(less, [word]))['mods'], saved(first)['mods'])
        self.assertEqual(saved(edit(first, drop=[front, rear]))['mods']['words'], before)
        changed = edit(first, ['c1015ded', '9b4b91fe'], [rear, front])
        self.assertEqual(saved(changed)['mods']['words'], before + ['9b4b91fe', 'c1015ded'])
        reversed_order = make((*original, int(rear, 16), int(front, 16)))
        for word in (front, rear):
            with self.assertRaisesRegex(fl.FeatureError, 'mod_slot_locked'):
                edit(reversed_order, drop=[word])

    def test_rear_door_protects_other_layouts_and_ambiguous_targets(self):
        def make(name='mule', extra=()):
            return _make_garage_save([dict(model=name, key=0x5001, street=True, spot=0,
                                           words=(0x11111111, 0xa4d10587, 0x22935640, *extra))])

        for word in ['c3017728', '8c2920bd', 'd36285c3', 'dfc2a671']:
            with self.assertRaisesRegex(fl.FeatureError, 'mod_slot_locked'):
                garage.apply(make(), dict(experimental=True, mmSwaps=[dict(key='00005001', put=[word], drop=[])]))
        for name, extra in [('stockade', [0xe477488a]), ('ambulance', []), ('mule', [0xd36285c3])]:
            self.assertNotIn('doors_rear', garage.read(make(name, extra))['vehicles'][0].get('factoryOptions', {}))

    def test_replacement_paint_preserves_wear_and_door_order(self):
        slots = ['4240f27e', '6333473d', 'd9e0e552', 'a23f3b0d']
        original = ['3d0d746b', '22935640', '133dd64b', '1934ebfc']
        change = ['00f29c66', '20d0e705', '0ea568a4', 'd8a80991']
        front, rear = 'f458d117', 'd3c30ff0'
        words = (0x11111111, *(int(x, 16) for x in original), 0x22222222)
        source = _make_garage_save([dict(model='mule', key=0x5001, street=True, spot=0, words=words)])

        def edit(data, put, drop):
            return garage.apply(data, dict(experimental=True, mmSwaps=[
                dict(key='00005001', put=put, drop=drop)]))[0]

        before = garage.read(source)['vehicles'][0]
        for slot, old, target in zip(slots, original, change):
            options = before['factoryOptions'][slot]
            self.assertIn(old, options)
            self.assertIn(target, options)
            self.assertNotIn(slot, before.get('optionalLists', []))
        self.assertIn('Wear 1', before['factoryNames']['133dd64b'])
        self.assertEqual(before['factoryColors']['22935640'], 'd7d7d7')
        self.assertIn('Palette', before['factoryNames']['22935640'])
        request = [rear, *reversed(change), front]
        applied = edit(source, request, original)
        updated = garage.read(applied)['vehicles'][0]
        self.assertEqual(updated['mods']['words'], ['11111111', *change, '22222222', front, rear])
        self.assertEqual(updated['factoryOptions'], before['factoryOptions'])
        self.assertEqual(edit(applied, request, original), applied)
        self.assertEqual(garage.read(edit(applied, original, request))['vehicles'][0]['mods'], before['mods'])

    def test_replacement_paint_requires_saved_channel(self):
        def make(words, kids=()):
            return _make_garage_save([dict(model='taco', spot=0, key=0x5001, street=True,
                                           words=(0x11111111, *words, 0x22222222), kids=list(kids))])

        saved = (0xb89521e7,)
        slot = garage.J('slotid_vmod_taco_base_replacement_part1_colour')
        data = make(saved)
        options = garage.read(data)['vehicles'][0]['factoryOptions']['4240f27e']
        self.assertEqual(len(options), 246)
        self.assertEqual(options[0], 'b89521e7')
        self.assertNotIn('6222d69c', options)
        self.assertNotIn('6333473d', garage.read(data)['vehicles'][0]['factoryOptions'])

        def edit(b, put, exp=True):
            return garage.apply(b, dict(experimental=exp, mmSwaps=[
                dict(key='00005001', put=put, drop=['b89521e7'])]))[0]

        for b in [make(()), make(saved * 2), make(saved, [(slot, 1)]), make(saved, [(1, 0xe128b035)])]:
            self.assertNotIn('4240f27e', garage.read(b)['vehicles'][0].get('factoryOptions', {}))
            with self.assertRaisesRegex(fl.FeatureError, 'mod_slot_locked'):
                edit(b, [options[1]])
        for new in ([], ['6222d69c'], ['20d0e705'], options[1:3]):
            with self.assertRaisesRegex(fl.FeatureError, 'mod_slot_locked'):
                edit(data, new)
        with self.assertRaisesRegex(fl.FeatureError, 'experimental_only'):
            edit(data, [options[1]], False)

    def test_ride_height_preserves_combined_and_rear(self):
        def edit(data, put, drop):
            return garage.apply(data, dict(experimental=True, mmSwaps=[
                dict(key='00005001', put=[put], drop=[drop])]))[0]

        words = (0x11111111, 0xf865130e, 0xe0bac66b, 0xfa1183d2, 0x22222222)
        source = _make_garage_save([dict(model='jugular', spot=0, key=0x5001, street=True, words=words)])
        v = garage.read(source)['vehicles'][0]
        self.assertEqual(v['factoryOptions']['suspension_front'], ['5a0338fa', 'e0bac66b'])
        out = edit(source, '5a0338fa', 'e0bac66b')
        saved = garage.read(out)['vehicles'][0]
        self.assertEqual(saved['mods']['words'], ['11111111', 'f865130e', '5a0338fa', 'fa1183d2', '22222222'])
        self.assertEqual(edit(out, '5a0338fa', 'e0bac66b'), out)
        self.assertEqual(garage.read(edit(out, 'e0bac66b', '5a0338fa'))['vehicles'][0]['mods'], v['mods'])

    def test_ride_height_rejects_stacked_and_inventory_edits(self):
        slot = garage.J('slotid_vmod_astron_base_suspension')
        for kids, words in [([], (0x37106dbd, 0x37106dbd)), ([(slot, 1)], (0x37106dbd,)),
                            ([(1, 0x40e29ac4)], (0x37106dbd,)), ([], (0x37106dbd,))]:
            data = _make_garage_save([dict(model='astron', spot=0, key=0x5001, street=True,
                                           kids=kids, words=(0x11111111, *words, 0x22222222))])
            locked = bool(kids) or len(words) > 1
            v = garage.read(data)['vehicles'][0]
            self.assertEqual(v.get('lockedRide') == 'suspension', locked)
            self.assertEqual('suspension' in v.get('factoryOptions', {}), not locked)
            req = dict(key='00005001', put=['1bf8da35'], drop=['37106dbd'] if locked else [])
            with self.assertRaisesRegex(fl.FeatureError, 'mod_slot_locked'):
                garage.apply(data, dict(experimental=True, mmSwaps=[req]))
            with self.assertRaisesRegex(fl.FeatureError, 'experimental_only'):
                garage.apply(data, dict(experimental=False, mmSwaps=[req]))

    @unittest.skipUnless(shutil.which('node'), 'requires Node')
    def test_ride_height_hq_replacement_keeps_other_saved_axles(self):
        code = BUILD + section('  const stRecWords =', '  const stCh =') + section('  function stFitClashHq(', "  // EXPCODES' FORK: SUSPENSION SETUP FROM ANOTHER CAR.")
        subprocess.run(['node'], input=code + """
const assert=require('node:assert/strict');
const store={'ch:suspension_front':{ch:'suspension_front',put:['e0bac66b']},
  'ch:suspension':{ch:'suspension',put:['f865130e']}};
const pmStore=()=>store, MMHQ={fitWords:{}};
for(const [w,id,kind] of [['5a0338fa','5dabd1fe','h_susp_f'],['e0bac66b','5dabd1fe','h_susp_f'],
  ['f865130e','e6de018f','h_susp'],['fa1183d2','d2ba6a19','h_susp_r']])
  MMHQ.fitWords[parseInt(w,16)]=['donor',parseInt(id,16),kind];
const car={kind:'car',v:{mods:{words:['f865130e','e0bac66b','fa1183d2']}}};
assert.deepEqual(stFitClashHq({},car,0x5a0338fa),['e0bac66b']);
assert.deepEqual(Object.keys(store),['ch:suspension']);
assert.deepEqual(stFitClashHq({},car,0xf865130e),['f865130e']);
assert.deepEqual(store,{});
""", text=True, check=True)

    def test_factory_power_replaces_in_place_and_preserves_inventory(self):
        def set_parts(b, engine, induction):
            return garage.apply(b, dict(experimental=True, mmSwaps=[
                dict(key='00005001', factoryPower=dict(engine=engine, induction=induction))]))[0]

        before = _make_garage_save([dict(model='chino', spot=0, key=0x5001, street=True,
                                          kids=[(0x87654321, 0x12345678)],
                                          words=(0x11111111, 0x13910c13, 0x22222222, 0x03b0dbd7))])
        original = garage.read(before)['vehicles'][0]
        self.assertIn('21d5a89c', original['factoryParts']['engine'])
        self.assertIn('003bb86c', original['factoryParts']['induction'])
        out = set_parts(before, '21d5a89c', '003bb86c')
        self.assertEqual(fl.Save(out).text(garage.SEC_INV), fl.Save(before).text(garage.SEC_INV))
        saved = garage.read(out)['vehicles'][0]
        self.assertEqual(saved['mods']['words'], ['11111111', '21d5a89c', '22222222', '003bb86c'])
        self.assertEqual(saved['perf']['engine'], 2)
        self.assertEqual(set_parts(out, '21d5a89c', '003bb86c'), out)
        restored = set_parts(out, '13910c13', '03b0dbd7')
        self.assertEqual(fl.Save(restored).text(garage.SEC_VEH), fl.Save(before).text(garage.SEC_VEH))

    def test_factory_power_guards_inventory_and_overlapping_edits(self):
        def make(words=(0x13910c13,), children=()):
            return _make_garage_save([dict(model='chino', spot=0, key=0x5001, street=True,
                                            words=(0x11111111, *words, 0x22222222), kids=children)])

        key = '00005001'
        power = dict(key=key, factoryPower=dict(engine='21d5a89c'))
        req = dict(experimental=True, mmSwaps=[power])
        sh = garage.J('slotid_vmod_chino_base_engine')
        for b in [make(children=[(sh, 0x5ba4a1b7)]), make(children=[(1, 0x5ba4a1b7)]),
                  make(children=[(sh, 1)]), make(()), make((0x13910c13, 0x13910c13))]:
            self.assertNotIn('engine', garage.read(b)['vehicles'][0].get('factoryParts', {}))
            with self.assertRaisesRegex(fl.FeatureError, 'mod_slot_locked'):
                garage.apply(b, req)
        b = make()
        for change, reason in [
                (dict(experimental=False), 'experimental_only'),
                (dict(specs=[dict(key=key, police=True)]), 'mod_slot_locked'),
                (dict(mods=[dict(key=key, set=dict(engine='55231e1c'))]), 'mod_slot_twice'),
                (dict(mmSwaps=[dict(power, drop=['13910c13'])]), 'mod_slot_locked'),
                (dict(mmSwaps=[dict(power, put=['eab2ba57'])]), 'mod_slot_locked'),
                (dict(mmSwaps=[dict(power, factoryPower=dict(engine='003bb86c'))]), 'mod_slot_locked'),
                (dict(mmSwaps=[dict(power, factoryPower=dict(engine='390a5705'))]), 'mod_slot_locked'),
                (dict(mmSwaps=[dict(power, factoryPower=dict(transmission='390a5705'))]), 'bad_request'),
                (dict(mmSwaps=[dict(power, factoryPower={})]), 'bad_request'),
                (dict(mmSwaps=[dict(power, factoryPower=dict(induction='003bb86c'))],
                      upgrades=[dict(key=key, add=['turbo'])]), 'mod_slot_twice')]:
            with self.assertRaisesRegex(fl.FeatureError, reason):
                garage.apply(b, {**req, **change})

    @unittest.skipUnless(shutil.which('node'), 'requires Node')
    def test_factory_power_preserves_slot_across_shop_and_hq(self):
        code = BUILD + section('  const stCh = (s, car, slot)', '  // borrowed fitment')
        code += section('  function stChPutHq(', "  // ---- EXPCODES' FORK: SEARCH EVERY VEHICLE")
        code += section('  function mmFlat(', "  // EXPCODES' FORK: an added car")
        subprocess.run(['node'], input=code + """
const assert=require('node:assert/strict'), draft={mods:{k:{engine:'11111111'}}}, store={}, s={file:'f'};
const car={model:'0bba2261',kind:'car',v:{key:'k',where:'garage',modEdit:true,
 factoryParts:{engine:{'eab2ba57':'stage 3','21d5a89c':'stage 2'}},
 mods:{slots:{engine:{part:'eab2ba57'}},words:['eab2ba57','0000beef']}}};
let exp=false;
const cat=0x1324c9da,joaat=()=>cat.toString(16),stCarData=()=>({o:{engine:['21d5a89c']}});
const stRecWords=c=>c.v.mods.words,gaDraft=()=>draft,pmWrites=()=>true,pmStore=()=>store,pmDropEmpty=()=>{};
const gaTidy=()=>{},mmX=()=>exp,gaExpOn=mmX,geSwaps=()=>({}),T=x=>x,stChange=(_,c,f)=>f();
const M={cats:[{id:cat}],d:{optCat:new Map([[0x21d5a89c,cat]])},configured:new Map([[cat,{saved:0xeab2ba57,slot:'engine'}]])};
stConfiguredPick(s,car,'engine','21d5a89c');assert.deepEqual(store,{});
exp=true;
stConfiguredPick(s,car,'engine','ffffffff');assert.deepEqual(store,{});
stConfiguredPick(s,car,'engine','21d5a89c');assert.equal(store['ch:engine'].configured,'21d5a89c');
assert.deepEqual(draft.mods,{});
stChPutHq(s,car,M,cat,0x21d5a89c);
assert(!store['ch:engine']);
assert.deepEqual(mmFlat(store),{put:['21d5a89c'],drop:['eab2ba57']});
stConfiguredPick(s,car,'engine','eab2ba57');assert.deepEqual(store,{});
stChPut(s,car,{slot:'engine',options:['11111111']},'21d5a89c');
assert.deepEqual(mmFlat(store),{put:['21d5a89c'],drop:['eab2ba57']});
""", text=True, check=True)

    @unittest.skipUnless(shutil.which('node'), 'requires Node')
    def test_factory_livery_choices_are_first_and_searchable_in_both_lists(self):
        code = HEX + section('  function stSlotPanel(', '  const ST_NO_WRITE =')
        subprocess.run(['node'], input=code + """
const assert=require('node:assert/strict');
const S={ga:{ge:{}}}, SD={d:{}}, ST={q:''}, s={file:'f'}, X={}, nf=new Intl.NumberFormat('en');
const saved='e509d6d6', shared='2175cfd5', car={kind:'car',model:'08852855',v:{key:'1',
  mods:{slots:{livery:{part:saved}}},liverySamples:{[shared]:'1f1f1f'}}};
const sl={slot:'livery',nullable:false,options:[shared],label:'Livery'};
const config={[saved]:'Cherry Pie',[shared]:'Licorice'};
const stCarData=()=>({o:{}}),stCanWrite=()=>true,pmWrites=()=>true,gaExpOn=()=>true,
  gaDraft=()=>({}),geOptions=()=>[{p:shared,name:'Pink Sunset Baller'}],stCarbonName=x=>x,
  stNumSort=x=>x,stCanOff=()=>false,T=x=>x,esc=String,ic=()=>'',stSlotText=()=>sl.label,
  stShopFitNote=()=>'',stCh=()=>null,stConfiguredOptions=()=>config,ST_NO3D='no preview';
let enabled=true;const mmX=()=>enabled;
const info={cur:()=>saved,now:()=>saved,name:()=>config[saved],changed:()=>false};
for(const hq of [null,{native:{},other:new Set(),name:()=>'',drawn:()=>false}]) {
  const panel=()=>stSlotPanel(s,car,X,info,sl,{},hq);
  ST.q=''; enabled=true;
  const page=panel(), factory=page.indexOf('Factory configurations'), shop=page.indexOf('Mod shop');
  assert(factory>=0 && factory<shop && shop<page.indexOf('data-act="st-pick"'));
  assert(page.includes('st-ph-n">3</span>'));
  assert.equal(page.match(/aria-selected="true"/g).length,1);
  assert(page.includes('style="--sw:#1f1f1f"'));
  for(const term of ['pink sunset','LICORICE',shared]) {
    ST.q=term;
    const match=panel();
    assert(match.includes('data-act="st-configured"') && match.includes('data-act="st-pick"'));
    assert.equal(match.match(/data-p="2175cfd5"/g).length,2);
    assert(!match.includes('data-p="e509d6d6"'));
  }
  ST.q='nothing matching';
  assert(!panel().includes('Factory configurations') && !panel().includes('Mod shop'));
  ST.q='licorice'; enabled=false;
  assert.match(panel(),/data-act="st-configured"[^>]+ disabled>/);
}
""", text=True, timeout=30, check=True)

    def test_identical_factory_and_standout_word_have_distinct_purchase_records(self):
        src = _make_garage_save([dict(model='baller2', spot=0, key=0x5001, street=True, kids=[],
                                       words=(0x11111111, 0xe509d6d6, 0x22222222))])
        part, key = '2175cfd5', '00005001'
        for change, expected in ((dict(mmSwaps=[dict(key=key, factoryLivery=part)]), None),
                                 (dict(mods=[dict(key=key, set=dict(livery=part))]), 'cdd0b214')):
            with self.subTest(purchase=expected):
                edited, _ = garage.apply(src, dict(experimental=True, **change))
                v = garage.read(edited)['vehicles'][0]
                self.assertEqual(v['mods']['words'], ['11111111', part, '22222222'])
                self.assertEqual(v['mods']['slots']['livery']['item'], expected)
                self.assertEqual('livery' in v.get('factoryParts', {}), expected is None)

    def test_factory_livery_preserves_non_livery_parts_and_limits_to_one_family(self):
        def change(data, name):
            return garage.apply(data, dict(experimental=True, mmSwaps=[
                dict(key='00005001', factoryLivery=name)]))[0]

        for group in [('7706a38f', '4aae3dd6', '25cabb3e'), ('b461449c', 'ce6fb3ec', 'aa898457')]:
            before = _make_garage_save([dict(model='dominator', spot=0, key=0x5001, street=True,
                                              kids=[(0x87654321, 0x12345678)],
                                              words=(0x11111111, int(group[0], 16), 0x22222222))])
            v = garage.read(before)['vehicles'][0]
            self.assertEqual(set(v['factoryParts']['livery']), set(group))
            if group[0] == 'b461449c':
                self.assertEqual(v['liverySamples']['b461449c'], 'b4b4b4')
            after = change(before, group[1])
            self.assertEqual(garage.read(after)['vehicles'][0]['mods']['words'], ['11111111', group[1], '22222222'])
            self.assertEqual(fl.Save(after).text(garage.SEC_INV), fl.Save(before).text(garage.SEC_INV))
            self.assertEqual(change(after, group[1]), after)
            self.assertEqual(fl.Save(change(after, group[0])).text(garage.SEC_VEH), fl.Save(before).text(garage.SEC_VEH))
            for bad in ['0e70b3e2', '7706a38f' if group[0] == 'b461449c' else 'b461449c']:
                with self.assertRaisesRegex(fl.FeatureError, 'mod_slot_locked'):
                    change(after, bad)

    def test_factory_livery_guards_inventory_kits_and_overlaps(self):
        key = '00005001'
        edit = dict(key=key, factoryLivery='4aae3dd6')
        req = dict(experimental=True, mmSwaps=[edit])
        sh = garage.J('slotid_vmod_dominator_base_livery')

        def make(extra=(), kids=()):
            return _make_garage_save([dict(model='dominator', spot=0, key=0x5001, street=True,
                                            words=(0x11111111, 0x7706a38f, *extra, 0x22222222), kids=kids)])

        for b in [make((0x231794f7,)), make((0x7706a38f,)), make((0xce6fb3ec,)),
                  make(kids=[(sh, 1)]), make(kids=[(1, 0x7706a38f)])]:
            self.assertNotIn('livery', garage.read(b)['vehicles'][0].get('factoryParts', {}))
            with self.assertRaisesRegex(fl.FeatureError, 'mod_slot_locked'):
                garage.apply(b, req)
        for override, reason in [
                (dict(experimental=False), 'experimental_only'),
                (dict(specs=[dict(key=key, police=True)]), 'mod_slot_locked'),
                (dict(mmSwaps=[dict(edit, drop=['7706a38f'])]), 'mod_slot_locked'),
                (dict(mmSwaps=[dict(edit, put=['231794f7'])]), 'mod_slot_locked'),
                (dict(mmSwaps=[dict(edit, put=['25cabb3e'])]), 'mod_slot_locked'),
                (dict(mods=[dict(key=key, set=dict(livery='25cabb3e'))]), 'mod_slot_twice')]:
            with self.assertRaisesRegex(fl.FeatureError, reason):
                garage.apply(make(), {**req, **override})

    def test_factory_livery_and_power_reverse_together(self):
        def change(b, engine, livery):
            return garage.apply(b, dict(experimental=True, mmSwaps=[
                dict(key='00005001', factoryPower=dict(engine=engine), factoryLivery=livery)]))[0]

        before = _make_garage_save([dict(model='elegy', spot=0, key=0x5001, street=True, kids=[],
                                          words=(0x11111111, 0xeab2ba57, 0x22222222, 0x66638ba5))])
        after = change(before, '21d5a89c', 'ccdd45a6')
        self.assertEqual(garage.read(after)['vehicles'][0]['mods']['words'],
                         ['11111111', '21d5a89c', '22222222', 'ccdd45a6'])
        self.assertEqual(change(after, '21d5a89c', 'ccdd45a6'), after)
        back = change(after, 'eab2ba57', '66638ba5')
        for section in (garage.SEC_INV, garage.SEC_VEH):
            self.assertEqual(fl.Save(back).text(section), fl.Save(before).text(section))

    def test_factory_livery_on_vehicle_without_livery_shop(self):
        def choose(b, w):
            return garage.apply(b, dict(experimental=True, mmSwaps=[
                dict(key='00005001', factoryLivery=w)]))[0]

        before = _make_garage_save([dict(model='shamal', spot=0, key=0x5001, street=True,
                                          kids=[(0x87654321, 0x12345678)],
                                          words=(0x11111111, 0x129d05af, 0x22222222))])
        v = garage.read(before)['vehicles'][0]
        self.assertIn('129d05af', v['factoryOptions']['805d8f10'])
        self.assertNotIn('livery', garage.gmods.slots(garage.J('shamal')))
        self.assertEqual(set(v['factoryParts']['livery']), {'129d05af', '0d191472'})
        with self.assertRaisesRegex(fl.FeatureError, 'mod_wrong_slot'):
            garage.apply(before, dict(experimental=True, mods=[
                dict(key='00005001', set=dict(livery='0d191472'))]))
        after = choose(before, '0d191472')
        self.assertEqual(garage.read(after)['vehicles'][0]['mods']['words'], ['11111111', '0d191472', '22222222'])
        self.assertEqual(choose(after, '0d191472'), after)
        back = choose(after, '129d05af')
        self.assertEqual(fl.Save(before).text(garage.SEC_VEH), fl.Save(back).text(garage.SEC_VEH))
        self.assertEqual(fl.Save(before).text(garage.SEC_INV), fl.Save(after).text(garage.SEC_INV))

    def test_factory_livery_separates_motorcycle_layouts(self):
        for start, target, blocked in [('860667ab', '5f18bac9', '7c65e924'),
                                       ('33b9c609', '7c65e924', '20debc97'),
                                       ('bb3e2212', '20debc97', '860667ab')]:
            b = _make_garage_save([dict(model='zombieb', spot=0, key=0x5001, street=True,
                                         kids=[], words=(0x11111111, int(start, 16), 0x22222222))])
            options = garage.read(b)['vehicles'][0]['factoryParts']['livery']
            self.assertIn(target, options)
            self.assertNotIn(blocked, options)
            with self.assertRaisesRegex(fl.FeatureError, 'mod_slot_locked'):
                garage.apply(b, dict(experimental=True, mmSwaps=[dict(key='00005001', factoryLivery=blocked)]))
            after = garage.apply(b, dict(experimental=True, mmSwaps=[
                dict(key='00005001', factoryLivery=target)]))[0]
            self.assertEqual(garage.read(after)['vehicles'][0]['mods']['words'], ['11111111', target, '22222222'])
            self.assertEqual(fl.Save(b).text(garage.SEC_INV), fl.Save(after).text(garage.SEC_INV))

    def test_bodywork_and_exhaust_wear_keep_positions_and_stock_inventory(self):
        def change(b, old, target):
            return garage.apply(b, dict(experimental=True, mmSwaps=[
                dict(key='00005001', put=target, drop=old)]))[0]

        item = (garage.J('slotid_vmod_vstr_base_wear_bodywork'), 0x7521f812)
        for kids in [[], [item, (0x12345678, 0x87654321)]]:
            b = _make_garage_save([dict(model='vstr', spot=0, key=0x5001, street=True, kids=kids,
                                         words=(0x11111111, 0x6f2fdc35, 0x22222222, 0x9aa0f688, 0x33333333))])
            v = garage.read(b)['vehicles'][0]
            self.assertEqual(v['factoryOptions']['fde34ad2'], ['0baf33d1', '6f2fdc35'])
            self.assertIn('78ac1836', v['factoryOptions']['082beb2b'])
            self.assertNotIn('3e25131a', v['factoryOptions']['082beb2b'])
            self.assertIn('code 1', v['factoryNames']['6f2fdc35'])
            old, target = ['9aa0f688', '6f2fdc35'], ['78ac1836', '0baf33d1']
            out = change(b, old, target)
            self.assertEqual(garage.read(out)['vehicles'][0]['mods']['words'],
                             ['11111111', '0baf33d1', '22222222', '78ac1836', '33333333'])
            self.assertEqual(fl.Save(out).text(garage.SEC_INV), fl.Save(b).text(garage.SEC_INV))
            self.assertEqual(change(out, old, target), out)
            back = change(out, target, old)
            self.assertEqual(fl.Save(back).text(garage.SEC_VEH), fl.Save(b).text(garage.SEC_VEH))

    def test_bodywork_wear_disallows_kits_stacks_and_misplaced_inventory(self):
        def make(extra=(), kids=()):
            return _make_garage_save([dict(model='vstr', spot=0, key=0x5001, street=True,
                                            words=(0x11111111, 0x6f2fdc35, *extra, 0x22222222), kids=kids)])
        sh = garage.J('slotid_vmod_vstr_base_wear_bodywork')
        stock = (sh, 0x7521f812)
        swap = dict(key='00005001', put=['0baf33d1'], drop=['6f2fdc35'])
        req = dict(experimental=True, mmSwaps=[swap])
        for b in [make((0x92562e3f,)), make((0xbcae4d03,)), make((0x6f2fdc35,)),
                  make(kids=[stock, stock]), make(kids=[(1, stock[1])]), make(kids=[(sh, 1)])]:
            self.assertNotIn('fde34ad2', garage.read(b)['vehicles'][0].get('factoryOptions', {}))
            with self.assertRaisesRegex(fl.FeatureError, 'mod_slot_locked'):
                garage.apply(b, req)
        b = make()
        for bad in [dict(swap, drop=[]), dict(swap, put=['0baf33d1', '92562e3f']),
                    dict(swap, rows=[dict(slot='engine', item='7521f812')])]:
            with self.assertRaisesRegex(fl.FeatureError, 'mod_slot_locked'):
                garage.apply(b, dict(req, mmSwaps=[bad]))
        with self.assertRaisesRegex(fl.FeatureError, 'experimental_only'):
            garage.apply(b, dict(req, experimental=False))
        with self.assertRaisesRegex(fl.FeatureError, 'mod_slot_locked'):
            garage.apply(b, dict(req, specs=[dict(key='00005001', police=True)]))

    def test_linked_wear_refuses_one_way_swaps_and_preserves_known_routes(self):
        def change(data, old, target):
            return garage.apply(data, dict(experimental=True, mmSwaps=[
                dict(key='00005001', drop=old, put=target)]))[0]

        def make(model, *words):
            return _make_garage_save([dict(model=model, spot=0, key=0x5001, street=True,
                                           words=(0x11111111, *words, 0x22222222), kids=[])])

        data = make('yougaxl', 0x9aa0f688, 0x8832c79b)
        before = garage.read(data)['vehicles'][0]['factoryOptions']
        self.assertIn('477493a9', before['082beb2b'])
        self.assertNotIn('3e25131a', before['082beb2b'])
        self.assertIn('6f2fdc35', before['fde34ad2'])
        for old, target in [
            (['9aa0f688'], ['3e25131a']),
            ([], ['3e25131a']),
            (['9aa0f688', '8832c79b'], ['3e25131a', '6f2fdc35']),
            (['8832c79b'], ['0baf33d1']),
        ]:
            with self.subTest(target=target, drop=old):
                with self.assertRaisesRegex(fl.FeatureError, 'mod_slot_locked'):
                    change(data, old, target)
        for initial, old, target in [
            (data, '9aa0f688', '477493a9'),
            (make('carbonrs', 0x9aa0f688), '9aa0f688', '3e25131a'),
            (make('yougaxl', 0x92562e3f), '92562e3f', 'fc8278d1'),
        ]:
            with self.subTest(target=target):
                out = change(initial, [old], [target])
                self.assertEqual(garage.read(out)['vehicles'][0]['mods']['words'],
                                 [target if w == old else w for w in garage.read(initial)['vehicles'][0]['mods']['words']])
                self.assertEqual(change(out, [old], [target]), out)
                back = change(out, [target], [old])
                for section in (garage.SEC_INV, garage.SEC_VEH):
                    self.assertEqual(fl.Save(back).text(section), fl.Save(initial).text(section))

    def test_exhaust_wear_needs_an_unlinked_saved_part(self):
        def options(*words):
            raw = _make_garage_save([dict(model='airbus', spot=0, key=0x5001, street=True,
                                           words=(0x11111111, *words, 0x22222222), kids=[])])
            return garage.read(raw)['vehicles'][0].get('factoryOptions', {}).get('082beb2b')
        self.assertEqual(options(0x9aa0f688), ['9aa0f688', '477493a9', 'c3598ea2', '78ac1836'])
        self.assertIsNone(options(0x9aa0f688, 0xd1d0540c))
        self.assertIsNone(options())
        self.assertIsNone(options(0x9aa0f688, 0x477493a9))

    def test_paired_fifth_colour_keeps_interleaved_fields_and_manual_reflection(self):
        def read(b):
            rows = fl.payload(fl.Save(b).text(garage.SEC_VEH), garage.SEC_VEH)[garage.K_RECORDS]
            return garage._record_raw(rows[0])
        def pick(b, **layer):
            return garage.apply(b, dict(experimental=True, mmSwaps=[
                dict(key='00005001', drop=[], put=[], fifthPaint=layer)]))[0]
        words = (0x11111111, 0x017df1d2, 0x12345678, 0x0428811b, 0x883832a0, 0x22222222)
        b = _make_garage_save([dict(model='tiptruck', spot=0, key=0x5001, street=True, words=words)])
        v = garage.read(b)['vehicles'][0]
        self.assertEqual(len(v['fifthPairs']), 249)
        self.assertEqual(v['fifthPairs']['005578be'], '19ce7936')
        self.assertEqual(v['factoryColors']['005578be'], 'f27e11')
        after = pick(b, base='005578be')
        expected = (0x11111111, 0x19ce7936, 0x12345678, 0x0428811b, 0x005578be, 0x22222222)
        self.assertEqual(garage.record_words(read(after)), expected)
        self.assertEqual(pick(after, base='005578be'), after)
        self.assertEqual(read(pick(after, base='883832a0')), read(b))
        custom = pick(b, highlight='02fc157b')
        moved = pick(custom, base='005578be')
        self.assertEqual(garage.record_words(read(moved))[1], 0x02fc157b)
        self.assertEqual(read(pick(moved, highlight='match')), read(after))
        self.assertEqual(read(pick(moved, base='883832a0', highlight='match')), read(b))
        self.assertEqual(garage.read(after)['vehicles'][0]['factoryOptions']['69d2023b'][0], '19ce7936')

    def test_paired_fifth_colour_cannot_create_a_layer_or_overwrite_a_kit(self):
        import garagefifth as fifth
        layer = (0x017df1d2, 0x0428811b, 0x883832a0)
        def record(ws, kids=()):
            return _make_garage_save([dict(model='tiptruck', spot=0, key=0x5001, street=True,
                words=(0x11111111, *ws, 0x22222222), kids=list(kids))])
        def pick(b, exp=True, layer_edit=None, **options):
            req = dict(key='00005001', fifthPaint=layer_edit if layer_edit is not None else {'base': '005578be'})
            return garage.apply(b, dict(experimental=exp, mmSwaps=[dict(req, **options)]))[0]
        b = record(layer)
        for invalid in [record(()), record(layer[1:]), record((*layer, layer[0])),
                        record((*layer, next(iter(fifth.PARENTS)))),
                        record(layer, [(0x12345678, next(iter(fifth.PAIR_ITEMS)))])]:
            self.assertNotIn('fifthPairs', garage.read(invalid)['vehicles'][0])
            self.assertRaises(fl.FeatureError, pick, invalid)
        self.assertRaises(fl.FeatureError, pick, b, False)
        for bad in [{}, {'base': 'ffffffff'}, {'base': True}, {'highlight': '19ce7936'}, {'unknown': 1}]:
            self.assertRaises(fl.FeatureError, pick, b, layer_edit=bad)
        self.assertRaises(fl.FeatureError, pick, b, put=['02fc157b'], drop=['017df1d2'])
        self.assertRaises(fl.FeatureError, pick, b, put=['005578be'], drop=['883832a0'])

    def test_fourth_layer_requires_complete_saved_context_and_free_inventory(self):
        import garagefourth as fourth
        words = (0x94c04466, 0x11111111, 0xfa315f54, 0x22222222, 0xa86b4966)
        def record(ws, kids=()):
            return _make_garage_save([dict(model='train', spot=0, key=0x5001, street=True,
                words=ws, kids=list(kids))])
        def pick(b, exp=True, new='010d7ced'):
            return garage.apply(b, dict(experimental=exp, mmSwaps=[
                dict(key='00005001', put=[new], drop=['94c04466'])]))[0]
        b = record(words)
        car = garage.read(b)['vehicles'][0]
        self.assertEqual(car['factoryOptions'][fourth.FINISH],
                         ['94c04466', '010d7ced', '5a0289ca', '9d82d9ba', 'd62841c3'])
        self.assertEqual(car['factoryNames']['010d7ced'], 'Stainless Steel')
        self.assertEqual(garage.read(pick(b))['vehicles'][0]['factoryOptions'], car['factoryOptions'])
        self.assertRaises(fl.FeatureError, pick, b, False)
        for invalid in [record(words[:-1]), record(words + (words[0],)),
                        record(words + (next(iter(fourth.PARENTS)),)),
                        record(words, [(0x12345678, next(iter(fourth.PAIR_ITEMS)))])]:
            self.assertNotIn('fourthPaint', garage.read(invalid)['vehicles'][0])
            self.assertRaises(fl.FeatureError, pick, invalid)

    def test_fourth_and_fifth_layers_keep_unknown_words_and_reverse_together(self):
        def read(b):
            rows = fl.payload(fl.Save(b).text(garage.SEC_VEH), garage.SEC_VEH)[garage.K_RECORDS]
            return garage._record_raw(rows[0])
        def change(b, old, target, base):
            return garage.apply(b, dict(experimental=True, mmSwaps=[dict(
                key='00005001', put=target, drop=old, fifthPaint={'base': base})]))[0]
        words = (0x94c04466, 0x11111111, 0x0428811b, 0xb6831b62, 0x883832a0,
                 0x22222222, 0xd8882d17, 0x017df1d2)
        b = _make_garage_save([dict(model='tiptruck', spot=0, key=0x5001, street=True, words=words)])
        original = ['d8882d17', 'b6831b62']
        target = ['3de3284b', 'a93ca54f']
        edited = change(b, original, target, '005578be')
        expected = (0x94c04466, 0x11111111, 0x0428811b, 0x3de3284b, 0x005578be,
                    0x22222222, 0xa93ca54f, 0x19ce7936)
        self.assertEqual(garage.record_words(read(edited)), expected)
        self.assertEqual(change(edited, original, target, '005578be'), edited)
        self.assertEqual(read(change(edited, target, original, '883832a0')), read(b))

    def test_interior_trim_uses_only_present_colours_and_textiles(self):
        import garagetrim as trim
        import garagefactory as gf
        def make(words, kids=()):
            return _make_garage_save([dict(model='tiptruck', spot=0, key=0x5001, street=True,
                words=(0x11111111, *words, 0x22222222), kids=list(kids))])
        def pick(b, old, target, exp=True):
            return garage.apply(b, dict(experimental=exp, mmSwaps=[
                dict(key='00005001', put=[target], drop=[old])]))[0]
        old = '43598a94'
        b = make((int(old, 16),))
        v = garage.read(b)['vehicles'][0]
        self.assertEqual(len(v['factoryOptions'][trim.SLOT]), 18)
        self.assertEqual(v['factoryNames']['003cb0c8'], '12K Gold')
        self.assertNotIn('33bf3dee', v['factoryOptions'][trim.SLOT])
        self.assertRaises(fl.FeatureError, pick, b, old, '003cb0c8', False)
        self.assertRaises(fl.FeatureError, pick, b, old, '33bf3dee')
        for w, slot in trim.REQUIRES.items():
            value = next(iter(gf.GROUPS[slot]))
            part = '%08x' % w
            self.assertRaises(fl.FeatureError, pick, b, old, part)
            a = make((int(old, 16), value))
            new = pick(a, old, part)
            self.assertIn(part, garage.read(new)['vehicles'][0]['factoryOptions'][trim.SLOT])
            self.assertEqual(pick(new, old, part), new)
            back = pick(new, part, old)
            self.assertEqual(garage.read(a)['vehicles'][0]['mods']['words'],
                             garage.read(back)['vehicles'][0]['mods']['words'])
            self.assertRaises(fl.FeatureError, pick, make((int(old, 16), value, value)), old, part)

    def test_interior_trim_rejects_inventory_parent_and_conflicting_material(self):
        import garagetrim as trim
        import garagefactory as gf
        def make(words, kids=()):
            return _make_garage_save([dict(model='tiptruck', spot=0, key=0x5001, street=True,
                words=(0x11111111, *words, 0x22222222), kids=list(kids))])
        word = 0x43598a94
        invalid = [make(()), make((0x33bf3dee,)), make((word, word)), make((word, next(iter(trim.PARENTS)))),
                   make((word,), [(0x12345678, next(iter(gf.ITEMS[trim.SLOT])))])]
        for b in invalid:
            self.assertNotIn('trimMaterial', garage.read(b)['vehicles'][0])
            self.assertRaises(fl.FeatureError, garage.apply, b, dict(experimental=True, mmSwaps=[
                dict(key='00005001', put=['003cb0c8'], drop=['43598a94'])]))

    def test_component_finishes_keep_positions_and_check_sources(self):
        import garagefactory as gf
        def make(words, kids=()):
            return _make_garage_save([dict(model='tiptruck', spot=0, key=0x5001, street=True,
                words=(0x11111111, *words, 0x22222222), kids=list(kids))])
        def pick(b, old, target, exp=True):
            return garage.apply(b, dict(experimental=exp, mmSwaps=[
                dict(key='00005001', put=target, drop=old)]))[0]
        def car(b):
            return garage.read(b)['vehicles'][0]
        b = make((0x19acf96a, 0x12345678, 0x39c92275))
        old = ['19acf96a', '39c92275']
        new = ['e6fc573a', '0bead82d']
        self.assertIn('924525b6', car(b)['componentFinishes'])
        self.assertEqual(car(b)['factoryNames'][new[0]], 'Chrome')
        self.assertRaises(fl.FeatureError, pick, b, old, new, False)
        result = pick(b, old[::-1], new[::-1])
        self.assertEqual(car(result)['mods']['words'], ['11111111', new[0], '12345678', new[1], '22222222'])
        self.assertEqual(pick(result, old, new), result)
        self.assertEqual(car(pick(result, new, old))['mods']['words'], car(b)['mods']['words'])
        source = min(gf.GROUPS['fdb508cb'])
        for extra in [(), (source, source)]:
            self.assertRaises(fl.FeatureError, pick, make((0x19acf96a, *extra)), old[:1], ['43b95aa9'])
        linked = pick(make((0x19acf96a, source)), old[:1], ['43b95aa9'])
        self.assertIn('43b95aa9', car(linked)['mods']['words'])
        owned = make((0x19acf96a,), [(0xc985b98a, 0x12345678)])
        self.assertRaises(fl.FeatureError, pick, owned, old[:1], new[:1])

    def test_airgator_exhaust_finish_requires_replacement(self):
        import garagefactory as gf
        def make(*colors):
            return _make_garage_save([dict(model='airgator', spot=0, key=0x5001, street=True,
                words=(0x11111111, 0x8748201f, *colors, 0x22222222))])
        self.assertNotIn('a4148d12', garage.read(make())['vehicles'][0].get('factoryOptions', {}))
        b = make(min(gf.GROUPS['96853611']))
        options = garage.read(b)['vehicles'][0]['factoryOptions']['a4148d12']
        self.assertEqual(options, ['0a34a5f6', '70075777', '9507552c', 'e439d5d5', 'fd49222d', '8748201f'])
        def apply(src, target, old):
            return garage.apply(src, dict(experimental=True, mmSwaps=[
                dict(key='00005001', put=[target], drop=old)]))[0]
        self.assertRaises(fl.FeatureError, apply, b, options[0], [])
        out = apply(b, options[0], [options[-1]])
        back = apply(out, options[-1], [options[0]])
        self.assertEqual(garage.read(back)['vehicles'][0]['mods']['words'],
                         garage.read(b)['vehicles'][0]['mods']['words'])

    @unittest.skipUnless(shutil.which('node'), 'requires Node')
    def test_shell_finish_is_scoped_to_the_saved_part_and_primary_paint(self):
        code = section('  function mmShellOptions(', '  // EXPCODES\' FORK: PLATES IN BOTH SIZES')
        code += section('  function mmHqFin(', '  // the paint regions of a car')
        viewer = (Path(__file__).parents[1] / 'ui/viewer3d.js').read_text(encoding='utf-8')
        start = viewer.index('      const shellKey = look.shellFinish')
        key = viewer[start:viewer.index(';', start)+1]
        start = viewer.index('        if (shellKey &&')
        override = viewer[start:viewer.index(';', start)+1]
        script = code + """
const assert = require('node:assert/strict');
const names = {'86dc1a2a':'Factory', '218276aa':'Twill Weave Gloss Carbon', '68ced083':'Large Plain Gloss Carbon',
               '97726f71':'Forged Dry Carbon', 'c26a6f42':'Plain Dry Carbon', 'e3a17071':'Large Forged Gloss Carbon'};
const stock = '86dc1a2a', pick = '218276aa', parent = '33dcd1d4';
const car = {kind:'car',model:'00e83c17',v:{where:'garage',recordSpec:'3bfb9b65',model:'00e83c17',
  modEdit:true,mods:{words:[stock]},bodyFinish:{names,parents:[parent]}}};
function view(ws,c=car,a='hermes'){
 const look = {colours:{},finishes:{}};
 mmShellLook(look,ws.map(x=>parseInt(x,16)),c,a);
 return look;
}
for(const [w,weave] of Object.entries({'218276aa':1,'68ced083':2.5,'97726f71':3,'c26a6f42':2,'e3a17071':3.5})){
 const look=view([w]);assert.equal(look.shellFinish,'shell:'+w);
 assert.equal(look.finishes[look.shellFinish][2],weave);
}
for (const words of [[],[stock],[pick,stock],[pick,pick],[pick,parent],['ffffffff']])
 assert.equal(view(words).shellFinish,undefined);
for (const x of [{recordSpec:'00000000'},{model:'04ce68ac'},{where:'street'},{modEdit:false},{modded:true},
                 {mods:{words:[]}},{mods:{words:[stock,parent]}},{mods:{words:[stock,pick]}},{bodyFinish:null}])
 assert.equal(view([pick],{...car,v:{...car.v,...x}}).shellFinish,undefined);
assert.equal(view([pick],car,'dominator').shellFinish,undefined);
const matte = '653efe01', withMatte = {...names,[matte]:'Twill Weave Matte Carbon'};
function fixture(model, recordSpec, labels=withMatte, words=[stock]) {
 return {...car,model,v:{...car.v,model,recordSpec,mods:{words},bodyFinish:{names:labels,parents:[parent]}}};
}
for (const [model,spec,asset] of [
 ['11598105','e76ba609','trotter'], ['3e5dc117','d89f9432','moocher'], ['63171d46','fa774d41','mambagt'],
 ['8e08ec82','0ac8da02','wastelander'], ['a9cd7aa5','38bddb8a','mobilityscooter']
]) {
 const c=fixture(model,spec), opts=mmShellOptions(c,asset);
 assert.deepEqual(opts.options,[stock,pick,matte,'68ced083','97726f71','c26a6f42','e3a17071']);
 assert.equal(opts.saved,stock);
 assert.equal(view([matte],c,asset).shellFinish,'shell:'+matte);
 assert.deepEqual(view([matte],c,asset).finishes['shell:'+matte],[0.5,0.2,1]);
 assert.deepEqual(view([pick],c,asset).finishes['shell:'+pick],[0.1,0.2,1]);
 const saved=fixture(model,spec,withMatte,[matte]);
 assert.equal(mmShellOptions(saved,asset).saved,matte);
 assert.equal(view([stock],saved,asset).shellFinish,undefined);
 assert.equal(view([matte,parent],c,asset).shellFinish,undefined);
 assert.equal(mmShellOptions(c,'hermes'),null);
 for(const bad of [fixture(model,'00000000'),fixture(model,spec,names),fixture(model,spec,withMatte,[matte,stock]),
                   fixture(model,spec,withMatte,[matte,parent]),{...c,rz:true},{...c,v:{...c.v,lockedRide:'07fd5385'}}])
  assert.equal(mmShellOptions(bad,asset),null);
}
for (const [model,spec,asset] of [['12516aec','43ce200c','swamp'],['f8d48e7a','f6cb23b8','journey']])
 assert.equal(mmShellOptions(fixture(model,spec),asset),null);
const standardShells = [
 ['00e83c17','3bfb9b65','hermes'], ['04ce68ac','db3d4815','dominator'],
 ['875550ce','68136a63','shuttle'], ['a4a4e453','ba843a49','riata'],
 ['c189e231','2f249bb7','cometretro'], ['4c3fff49','fc2b16e3','deviant'],
 ['56cdee7d','ab64413b','vstr'], ['a42fc3a5','c8b1a64a','vectre'],
 ['a4d99b7d','06796a51','raiden'], ['d7c7b446','c2a6cd9a','gresleyxt']
];
for (const [model,spec,asset] of standardShells) {
 const c = fixture(model,spec,names);
 assert.deepEqual(mmShellOptions(c,asset).options,Object.keys(names));
 assert.equal(mmShellOptions(fixture(model,spec),asset),null);
 assert.equal(view([matte],c,asset).shellFinish,undefined);
 for (const w of Object.keys(names)) {
  const saved = fixture(model,spec,names,[w]);
  assert.equal(mmShellOptions(saved,asset).saved,w);
  assert.equal(view([w],c,asset).shellFinish,w===stock ? undefined : 'shell:'+w);
  assert.equal(view([stock],saved,asset).shellFinish,undefined);
 }
 for (const [other,otherSpec,otherAsset] of standardShells) {
  if (other===model) continue;
  assert.equal(mmShellOptions(c,otherAsset),null);
  assert.equal(mmShellOptions(fixture(model,otherSpec,names),asset),null);
  assert.equal(mmShellOptions(fixture(other,spec,names),asset),null);
 }
 for (const words of [[stock,parent],[stock,pick],[pick,pick],[]])
  assert.equal(mmShellOptions(fixture(model,spec,names,words),asset),null);
}
const LAYER={P:'7ed76b9f'}, matName=m=>m.name;
function surface(name,materials,key=null,role='body',rz=false){
 const look=view([pick]),o={name},mats=materials.map(name=>({name}));
""" + key + override + """
 return key;
}
const n='part@bodyshell', paint=['paint_P#paint'];
assert.equal(surface(n,paint),'shell:'+pick);assert.equal(surface(n,['paint_P'],LAYER.P),'shell:'+pick);
assert.equal(surface(n,paint,'secondary'),'secondary');
for(const row of [[n,['lamp_lens']],[n,['paint_S']],[n,[...paint,'glass']],['part@bonnet',paint],
                  [n,paint,null,'part'],[n,paint,null,'body',true]])assert.equal(surface(...row),null);
"""
        subprocess.run(['node', '-e', script], check=True)

    @unittest.skipUnless(shutil.which('node'), 'requires Node')
    def test_rim_specular_preview_prefers_the_label(self):
        code = section('  function mmHqLook(', '  // EXPCODES\' FORK: PLATES IN BOTH SIZES')
        script = """
const assert = require('node:assert/strict');
const MMHQ = {game:{paint:{}}}, stPt = () => MMHQ.game.paint, MM_RIMR = 42, MM_TYRE_DECAL = 43;
const mmHqRegs = () => ({byCat:new Map([['9',['zone']]])});
const mmHqWheelFx = () => [], mmHqSurf = () => {}, mmHqFit = () => {};
const mmHqPaint = () => null, mmHqDoors = () => null, mmHqTints = () => null;
const mmHqFin = label => label.includes('#abcdef') ? {hex:'abcdef'} : null;
""" + code + """
function view(label, highlight, channel=3) {
  const effects = {wheelSurface:{specular:{[channel]:{high_spec:highlight}}}};
  const parts = {labels:{7:label},partGeometry:{9:{7:{effects}}}};
  const before = JSON.stringify(parts);
  const look = mmHqLook({parts,optCat:new Map([[7,9]])},[7],{},'sample');
  assert.equal(JSON.stringify(parts),before);
  return look;
}
for (const n of [1,2,3]) {
  const item = view('Dark Red · #570900','690000',n);
  assert.equal(item.colours[n],'570900');
  assert.equal(item.regions.zone,undefined);
  assert.equal(view('Test · #AABBCC','fff000',n).colours[n],'aabbcc');
  for (const text of ['Blue',null,'#12345','#1234567','#123456Z'])
    assert.equal(view(text,'1122DD',n).colours[n],'1122dd');
  assert.equal(view('Blue','unknown',n).colours[n],undefined);
  const missing = view('Colour #abcdef',undefined,n);
  assert.equal(missing.colours[n],'abcdef');
  assert.equal(missing.regions.zone,'w7');
  assert.equal(missing.colours.w7,'abcdef');
}
"""
        result = subprocess.run(['node', '-e', script], capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr[-1800:])

    def test_paired_wipers_and_rim_linked_engine_finish(self):
        import garagematerials as gm
        import garagefactory as gf

        def car(name, *words):
            return _make_garage_save([dict(model=name, spot=0, key=0x5001, street=True,
                words=(0x11111111, *words, 0x22222222))])

        def pick(b, source, target):
            return garage.apply(b, dict(experimental=True, mmSwaps=[
                dict(key='00005001', put=[target], drop=[source])]))[0]

        wiper = car('phantom3', 0x01a23786)
        edited = pick(wiper, '01a23786', '173a4fa7')
        visible = garage.read(edited)['vehicles'][0]['factoryOptions']
        self.assertIn('01a23786', visible['77eb1976'])
        self.assertEqual(pick(edited, '01a23786', '173a4fa7'), edited)
        rim = min(gf.GROUPS['8ac08784'] - gm.RIM_UNCONFIRMED)
        first = car('tiptruck', 0x19acf96a, rim)
        active = pick(first, '19acf96a', 'eca07829')
        back = pick(active, 'eca07829', '19acf96a')
        self.assertEqual(garage.read(first)['vehicles'][0]['mods']['words'],
                         garage.read(back)['vehicles'][0]['mods']['words'])
        for source in [(), (rim, rim), *((w,) for w in gm.RIM_UNCONFIRMED)]:
            b = car('tiptruck', 0x19acf96a, *source)
            self.assertNotIn('eca07829', garage.read(b)['vehicles'][0]['factoryOptions']['924525b6'])
            self.assertRaises(fl.FeatureError, pick, b, '19acf96a', 'eca07829')

    def test_rim_palette_needs_a_saved_independent_layer(self):
        import garagefactory as gf
        import garagematerials as materials

        def car(*words, kids=()):
            return _make_garage_save([dict(model='muckspreader', spot=0, key=0x5001, street=True,
                words=(0x11111111, *words, 0x22222222), kids=list(kids))])

        def pick(b, source, target):
            return garage.apply(b, dict(experimental=True, mmSwaps=[
                dict(key='00005001', put=target, drop=source)]))[0]

        slot, original, coat = '8ac08784', 0x1833ec48, 0x80dea2ce
        b = car(coat, original)
        v = garage.read(b)['vehicles'][0]
        self.assertEqual(len(v['factoryOptions'][slot]), 255)
        self.assertEqual(v['factoryColors']['15579864'], '800120')
        self.assertNotIn('8c93750a', v['factoryColors'])
        self.assertNotIn('1e9b03b0', v['factoryColors'])
        saved, red = ['1833ec48'], ['15579864']
        edited = pick(b, saved, red)
        self.assertEqual(garage.read(edited)['vehicles'][0]['mods']['words'],
                         ['11111111', '80dea2ce', '15579864', '22222222'])
        self.assertEqual(pick(edited, saved, red), edited)
        self.assertEqual(garage.read(pick(edited, red, saved))['vehicles'][0]['mods']['words'],
                         v['mods']['words'])
        for bad in (car(original), car(coat, coat, original), car(coat, original, original),
                    car(coat, original, min(materials.PARENTS[slot])),
                    car(coat, original, min(gf.GROUPS['4fdcec19'])),
                    car(coat, original, kids=[(0x9dce9440, 0x11112222)])):
            self.assertNotIn(slot, garage.read(bad)['vehicles'][0].get('factoryOptions', {}))
            self.assertRaises(fl.FeatureError, pick, bad, saved, red)
        self.assertRaises(fl.FeatureError, pick, b, saved + ['80dea2ce'], red + ['a31539f1'])
        self.assertRaises(fl.FeatureError, pick, b, saved, ['2079665e'])

    def test_rim_palette_keeps_other_layers_intact(self):
        words = (0xa31539f1, 0x8c93750a, 0x44c046e7, 0xe27a9e34, 0x3174597a, 0x4c8dbfe7)
        b = _make_garage_save([dict(model='muckspreader', spot=0, key=0x5001, street=True, words=words)])
        menus = garage.read(b)['vehicles'][0]['factoryOptions']
        new = [next(w for w in menus[s] if int(w, 16) != words[i * 2 + 1])
               for i, s in enumerate(('8ac08784', '5dea4cac', '838441f1'))]
        old = ['%08x' % w for w in words[1::2]]
        def swap(b, source, target):
            return garage.apply(b, dict(experimental=True, mmSwaps=[
                dict(key='00005001', put=target[::-1], drop=source[::-1])]))[0]
        result = swap(b, old, new)
        self.assertEqual(garage.read(result)['vehicles'][0]['mods']['words'][1::2], new)
        self.assertEqual(garage.read(swap(result, new, old))['vehicles'][0]['mods']['words'],
                         ['%08x' % w for w in words])

    def test_mammatus_bolts_preserve_both_rim_orders(self):
        import garagewheelsets as wheels

        def make(parts, model='mammatus', kids=()):
            return _make_garage_save([dict(model=model, key=0x5001, spot=0, street=True, kids=list(kids),
                                            words=(0x11111111, *parts, 0x22222222))])

        def pick(data, old, target):
            return garage.apply(data, dict(experimental=True, mmSwaps=[
                dict(key='00005001', put=[target], drop=[old])]))[0]

        def car(data):
            return garage.read(data)['vehicles'][0]

        rose = (
            0x546dea24, 0x549e9722, 0x7358419e, 0xd4fad341, 0xcb364a52, 0xac16fae8, 0x65d2bc40, 0x24a4d1d4,
            0x4a15fc1c, 0xb1620038, 0x0575cea5, 0xf805cc9d, 0x5f4312f0, 0x502b23b2, 0x05f50f71, 0xbc9e52e4,
            0x582ae550, 0x5e7b5550, 0x674d1aa8, 0xbcf151cd, 0x19e54102, 0x785d7af9, 0x80a306cf, 0x9dbf0777,
            0x0f6f331d, 0x2a99048e, 0xc37bfb6b, 0x78a686bb, 0xe58e750f, 0x13dfa405, 0xe4b53d8d, 0x89f88ab3,
        )
        steel = (
            0x7358419e, 0xd4fad341, 0xcb364a52, 0x549e9722, 0x546dea24, 0xac16fae8, 0x65d2bc40, 0x24a4d1d4,
            0x4a15fc1c, 0xb1620038, 0x0575cea5, 0xf805cc9d, 0x5f4312f0, 0x502b23b2, 0x05f50f71, 0xe4b53d8d,
            0xbc9e52e4, 0x582ae550, 0x13dfa405, 0x1771567a, 0x5e7b5550, 0x89f88ab3, 0x674d1aa8, 0xbcf151cd,
            0x2a99048e, 0x19e54102, 0xc37bfb6b, 0x785d7af9, 0x78a686bb, 0x80a306cf, 0x0f6f331d, 0x9dbf0777,
            0xe04db9f2, 0x16f1ee64,
        )
        slot = '4fd7ad01'
        model = garage.J('mammatus')
        for layout, old, new in [(rose, 'e58e750f', '1771567a'), (steel, '1771567a', 'e58e750f')]:
            before = make(layout)
            self.assertEqual(car(before)['factoryOptions'][slot], ['1771567a', 'e58e750f'])
            switched = pick(before, old, new)
            expected = [new if w == old else w for w in car(before)['mods']['words']]
            self.assertEqual(car(switched)['mods']['words'], expected)
            self.assertEqual(pick(switched, old, new), switched)
            self.assertEqual(car(pick(switched, new, old))['mods']['words'], car(before)['mods']['words'])
            self.assertEqual(wheels._position_ok(model, layout, (0x546dea24, 0x549e9722)), layout == rose)
        sh = garage.J('slotid_vmod_mammatus_base_respray_wheel_bolts1')
        for bad in (make(steel, kids=[(sh, 0x1234)]), make(steel, 'deviant'),
                    make((*steel, 0x1771567a)), make(steel[1:]),
                    make(tuple(0x4b52fc69 if w == 0x582ae550 else w for w in steel))):
            self.assertNotIn(slot, car(bad).get('factoryOptions', {}))
        for bad in (make(steel[1:]), make((*steel, 0x1771567a)), make(steel, kids=[(sh, 0x1234)])):
            with self.assertRaisesRegex(fl.FeatureError, 'mod_slot_locked'):
                pick(bad, '1771567a', 'e58e750f')
        with self.assertRaisesRegex(fl.FeatureError, 'mod_slot_locked'):
            pick(make(steel), '1771567a', '670d140a')

    def test_bulldozer_rim_components_require_complete_factory_wheels(self):
        import garagefactory as gf
        import garagerimparts as rp
        def make(words, model='bulldozer', kids=()):
            return _make_garage_save([dict(model=model, spot=0, key=0x5001, street=True,
                words=(0x11111111, *words, 0x22222222), kids=list(kids))])
        def pick(b, orig, dest):
            return garage.apply(b, dict(experimental=True, mmSwaps=[
                dict(key='00005001', put=dest, drop=orig)]))[0]
        anchor = (0x2a99048e, 0x19e54102, 0x1771567a, 0x80a306cf, 0x022dfb78, 0xc37bfb6b,
                  0xbcf151cd, 0x09ad1256, 0x6ea34e7b, 0x9dbf0777, 0x78a686bb, 0x0f6f331d,
                  0x5e7b5550, 0x582ae550)
        wheels = (*rp.FIXED, *anchor)
        b = make(wheels)
        v = garage.read(b)['vehicles'][0]
        self.assertEqual(len(v['componentFinishes']), 13)
        self.assertNotIn('f50312cd', v['factoryOptions'])
        self.assertNotIn('6c15b886', v['factoryOptions']['41504f3f'])
        before, after = ['19e54102'], ['58b6bea4']
        updated = pick(b, before, after)
        self.assertEqual(pick(updated, before, after), updated)
        view = garage.read(updated)['vehicles'][0]
        self.assertEqual([w for w in view['mods']['words'] if int(w, 16) in rp.GROUPS['41504f3f']], after)
        self.assertEqual(garage.read(pick(updated, after, before))['vehicles'][0]['mods']['words'],
                         v['mods']['words'])
        slots = ['88084838', '41504f3f', '4fd7ad01']
        sources = ['%08x' % w for w in anchor[:3]]
        targets = [next(x for x in v['factoryOptions'][s] if x != original)
                   for s, original in zip(slots, sources)]
        partial = pick(b, sources[1:2], targets[1:2])
        full = pick(partial, sources, targets[::-1])
        result = garage.read(full)['vehicles'][0]['mods']['words']
        expected = dict(zip(sources, targets))
        self.assertEqual(result, [expected.get(w, w) for w in v['mods']['words']])
        self.assertEqual(pick(full, sources, targets), full)
        self.assertRaises(fl.FeatureError, pick, pick(updated, after, ['7434759f']), before, after)
        # An absent unrecognized source still belongs to the generic merge path.
        state = {'model': rp.MODEL, 'componentFinishes': {k: row[1] for k, row in rp.LISTS.items()}}
        dropped = {anchor[0], anchor[2], 0x12345678}
        pending = [int(targets[i], 16) for i in (0, 2)]
        self.assertIsNone(garage._ordered_factory_swaps(
            state, list(wheels), dropped, pending, [*pending, anchor[1]]))
        other = min(rp.GROUPS['f50312cd'] - {0x5e7b5550})
        self.assertRaises(fl.FeatureError, pick, b, before + ['5e7b5550'], after + ['%08x' % other])
        self.assertRaises(fl.FeatureError, pick, b, [], after)
        self.assertRaises(fl.FeatureError, pick, b, before, ['6c15b886'])
        for bad in (make(wheels[:-1]), make(wheels[1:]), make((*wheels, 0x19e54102)),
                    make((*wheels, min(rp.PARENTS))), make(wheels, kids=[(rp.LISTS['41504f3f'][0], 0x1234)])):
            self.assertRaises(fl.FeatureError, pick, bad, before, after)
        self.assertNotIn('41504f3f', garage.read(make(wheels, 'muckspreader'))['vehicles'][0].get('factoryOptions', {}))
        for wear in gf.GROUPS['wear_tires']:
            self.assertTrue(rp.matches((*wheels, wear)))

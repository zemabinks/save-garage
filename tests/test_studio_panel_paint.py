"""Studio part-paint labels, search aliases and parked-car edits."""
import json
from pathlib import Path
import shutil
import subprocess
import unittest

from test_garage_upgrades import _make_garage_save
import garage


APP = (Path(__file__).parents[1] / 'ui/app.js').read_text(encoding='utf-8')


class PanelPaintLanguages(unittest.TestCase):
    def test_layer_menus_and_warnings_in_every_language(self):
        keys = {
            'Base colour', 'Paint highlight', 'Keep current highlight',
            'Mapped on this model', 'No paint layers mapped on this model.',
            'Experimental save edit', 'Only mapped surfaces change here. In-game appearance is unverified.',
            'Reported pairing. Sets both colours and keeps the finish. A gradient is not guaranteed.',
            'Reset the three-layer coat to edit individual finishes.',
            'Unset values use the model defaults. Keep a backup before saving.',
            'Base colours pair with matching highlights unless you choose your own. The finish controls reflections. '
            'Pearl can shift with the viewing angle. Some materials replace the paint.',
            'Simple background', 'Show a plain background instead of the game’s room',
        }
        for layer in ('Primary', 'Secondary', 'Tertiary', 'Fourth', 'Fifth'):
            keys.update(layer + ' ' + part for part in ('colour', 'finish', 'highlight colour'))
        for path in sorted((Path(__file__).parents[1] / 'ui/i18n').glob('*.json')):
            with self.subTest(language=path.stem):
                words = json.loads(path.read_text(encoding='utf-8'))
                self.assertFalse([key for key in sorted(keys) if not words.get(key, '').strip()])

    def test_paint_picker_and_surface_notes_in_every_language(self):
        names = ('Front lid', 'Rear panel', 'Front lid trim', 'Rear deck cover',
                 'Roof panel', 'Rear engine cover', 'Front fender', 'Side mirror', 'Side mirror detail')
        keys = set(names) | {name + ' finish' for name in names} | {
            'Hood material', 'Part colours', 'Choose a paint layer or material for each part.', 'Painted',
            'Two layers have the same base colour.', 'Colour changes apply to all parts on this layer.',
            'This part’s 3D colour is unverified on this model.', 'No mapped 3D surface on this model.',
            'Mapped in 3D', 'detail', 'Other surfaces', 'Wiper detail', 'Front fenders', 'Side mirrors',
            'Door', 'Door Handle', 'Exterior Side Skirt',
        }
        for layer in ('primary', 'secondary', 'tertiary'):
            keys.update(('Edit ' + layer + ' colour', layer.title() + ' body paint'))
        languages = sorted((Path(__file__).parents[1] / 'ui/i18n').glob('*.json'))
        self.assertGreaterEqual(len(languages), 15)
        for path in languages:
            words = json.loads(path.read_text(encoding='utf-8'))
            self.assertFalse([key for key in sorted(keys) if not words.get(key, '').strip()], path.name)


@unittest.skipUnless(shutil.which('node'), 'requires Node')
class PanelPaintMenu(unittest.TestCase):
    def test_existing_search_index_and_picker_keep_the_real_part_ids(self):
        labels = APP[APP.index('  const stCarbonNameHq ='):APP.index('  function stChDraws(')]
        search = APP[APP.index('  const STS ='):APP.index('  function stSearch(')]
        subprocess.run(['node'], input=labels + search + r"""
const assert = require('node:assert/strict');
const T=String, esc=String, pmNorm=x=>x.toLowerCase(), MMHQ={data:{},game:{paint:{w:{S:[[],[1]]}},tint:{}}}, MM_TYRE_DECAL=0;
const ST_CATS_HQ=[['paint']], stChSec=()=> 'paint', geRefresh=()=>{};
const hood=0xad04b881, boot=0x8de64860, bumper=0x0c11ae5a;
const ST={cat:'paint'}, colours={'7ed76b9f':'442299','4c440679':'442299',a16130b6:'fff000'};
const part={id:hood,cur:0xc1227d5b,opts:[0x8f6c99f0,0xc1227d5b]};
assert.match(stPanelEdit(part,colours),/data-act="st-light" data-k="pSc"/);
assert.match(stPanelEdit(part,colours),/same base colour/);
assert.match(stPanelEdit(part,colours,{}),/unverified on this model/);
const effects={cabinPaint:{regions:{hood:'4c440679'}}};
assert.doesNotMatch(stPanelEdit(part,colours,{parts:{partGeometry:{[hood]:{[part.cur]:{effects}}}}}),/unverified/);
colours['4c440679']='bc2266';
assert.equal(stPanelColour(colours,hood,part.cur),'bc2266');
assert.doesNotMatch(stPanelEdit(part,colours),/same base colour/);
assert.equal(stPanelEdit({...part,hid:true},colours),'');
assert.equal(stPanelEdit({...part,opts:[]},colours),'');
assert.equal(stPanelEdit({...part,id:boot},colours),'');
assert.equal(stPanelEdit({...part,cur:0x1234},colours),'');
assert.equal(stPanelColour(colours,bumper,0x0dacc1f7),'fff000');
MMHQ.game={};
assert.equal(stPanelEdit(part,colours),'');
const fenders=0x6de8311a, wingPaint=0x66310c27;
assert.equal(stChTxt('Wings Respray',fenders),'Front fender finish');
assert.equal(stChTxt('Rocket Slamvan',fenders,wingPaint),'Secondary body paint');
assert.equal(stChTxt('Rocket Slamvan',boot,wingPaint),'Rocket Slamvan');
assert.equal(stChTxt('Party Girl Penumbra',0x576a6977,0x0a512ace),'Secondary body paint');
assert.equal(stChTxt('Rocket Slamvan',0xe68e11f7,0xaf1cb339),'Secondary body paint');
assert.equal(stChTxt('Custom name',fenders,wingPaint),'Custom name');
assert.equal(stChTxt('Boot Respray',boot,null,'98f65a5e'),'Rear engine cover finish');
assert.equal(stChTxt('Bonnet Respray',hood,null,'98f65a5e'),'Front lid finish');
assert.equal(stChTxt('Boot Respray',boot,null,'3e3d1f59'),'Roof panel finish');
assert.equal(stChTxt('Boot Respray',boot,null,'440851d8'),'Rear deck cover finish');
assert.equal(stChTxt('Boot Respray',boot,null,'c1e908d2'),'Trunk finish');
assert.equal(stChTxt('Boot Respray',boot,null,'3944d5a0'),'Front lid trim finish');
assert.equal(stChTxt('Boot Respray',boot,null,'fefd644f'),'Rear panel finish');
assert.equal(stChTxt('Custom name',boot,null,'98f65a5e'),'Custom name');
const cats=[[hood,'Bonnet Respray'],[boot,'Boot Respray'],[bumper,'Front Bumper Respray'],
            [0xb19577af,'Bonnet Respray'],[fenders,'Wings Respray']].map(x=>[...x,'body.respray']);
const words=[[0xc1227d5b,0,'Apply Secondary body paint',1],[0x16b673b5,1,'Apply Secondary body paint',1],
  [0xc0f7c839,1,'DIY Chavos',1],[0xb0ce883c,2,'Painted',1],[0x2276eb8b,2,'Painted',1],
  [0x0dacc1f7,2,'Painted',1],[0x44c75324,3,'Twill Weave Matte Carbon',0],[wingPaint,4,'Rocket Slamvan',1]];
const fetch=async()=>({ok:true,json:async()=>({cats,words,cars:['98f65a5e'],lists:[words.map((_,i)=>i)],has:[[0]]})});
stsLoad();
setImmediate(()=>{
  assert.equal(STS.state,'ok');
  assert.equal(stsFind('rear engine cover secondary',false,'98f65a5e').groups.length,1);
  assert.equal(stsFind('rear engine cover secondary',false,'c1e908d2').groups.length,0);
  assert.equal(stsFind('front lid color',false,'98f65a5e').groups.length,1);
  assert.equal(stChTxt('Bonnet Respray',0xb19577af),'Hood material');
  assert.equal(stChTxt('Painted',0x41d16c7e,0xb4b56072),'Painted · b4b56072');
  const hits=q=>stsFind(q,false).groups.flatMap(g=>g.items.map(i=>STS.words[i].w));
  for(const q of ['hood color','hood colour','bonnet secondary']) assert.deepEqual(hits(q),[0xc1227d5b]);
  for(const q of ['trunk colour tertiary','boot respray diy chavos']) assert.deepEqual(hits(q),[0xc0f7c839]);
  for(const q of ['fender color secondary','wings rocket slamvan']) assert.deepEqual(hits(q),[wingPaint]);
  assert.deepEqual(hits('trunk secondary'),[0x16b673b5]);
  assert.equal(stsFind('front bumper painted',false).groups.length,3);
  assert.deepEqual(hits('bumper secondary'),[0x2276eb8b]);
  assert.notEqual(STS.cats[0].label,STS.cats[3].label);
  assert.equal(stChTxt('Painted',boot,0x2276eb8b),'Painted');
  assert.equal(stChTxt('Custom name',hood,0xc1227d5b),'Custom name');
});
""", text=True, check=True)

    def test_layer_summary_tracks_actual_model_regions_and_shared_surfaces(self):
        labels = APP[APP.index('  const stCarbonNameHq ='):APP.index('  function stChDraws(')]
        summary = APP[APP.index('  function stPaintTargets('):APP.index('  function stPaintUi(')]
        slots = APP[APP.index('  const stSlotText ='):APP.index('  // HANDLING IN PLAIN NAMES:')]
        subprocess.run(['node'], input=labels + summary + slots + r"""
const assert=require('node:assert/strict');
let T=String;
const car={id:'a',model:'98f65a5e'}, mmHqCar=()=> 'demo', MMHQ={data:{demo:{}}};
const mmHqRegs=()=>({label:new Map([[0xad04b881,'Bonnet Respray'],[0x8de64860,'Boot Respray'],
  [0x35c7e31d,'Door Handle Respray'],[0x6de8311a,'Wings Respray']]),
  byCat:new Map([[String(0xad04b881),['lid']],[String(0x8de64860),['rear']],
    [String(0x35c7e31d),['handle']],[String(0x6de8311a),['fenders']]])});
const view={mmPaintLayers:['S'],mmPaintTargets:{S:['lid|boot_mesh','rear|bonnet_mesh',
  'handle|door_dside_f','fenders|wing_lf','fenders|wing_rf'],T:[]}};
const GE={hqNow:true,key:'a|hq:1',viewer:view};
const note=l=>stPaintCoverage(car,l);
assert.equal(stSlotText({slot:'respray_ext_boot'},car.model),'Rear engine cover finish');
assert.equal(stSlotText({slot:'respray_ext_wings'},car.model),'Front fender finish');
assert.equal(note('S'),'Mapped in 3D · Front lid, Rear engine cover, Door Handle, Front fender');
assert.equal(note('T'),'No mapped 3D surface on this model.');
view.mmPaintTargets.P=['|boot_mesh'];
assert.equal(note('P'),'Mapped in 3D · Front lid (detail)');
// In translation the finish name need not contain the part name. A detail
// stays a detail even if the primary layer has no zone of its own.
const words={'Front lid finish':'Finition du capot avant','Front lid':'Capot avant',
  'Rear engine cover':'Capot moteur arrière',detail:'détail','Mapped in 3D':'Surfaces en 3D'};
T=key=>words[key] || key;
assert.equal(stChTxt('Bonnet Respray',0xad04b881,null,car.model),'Finition du capot avant');
assert.equal(note('P'),'Surfaces en 3D · Capot avant (détail)');
assert.equal(note('S'),'Surfaces en 3D · Capot avant, Capot moteur arrière, Door Handle, Front fender');
T=String;
view.mmPaintTargets.S=['lid|boot_mesh','lid|wiper_blade_lf'];
assert.equal(note('S'),'Mapped in 3D · Front lid, Wiper detail');
view.mmPaintTargets.S=['handle|door_dside_f','unknown|bonnet_mesh'];
assert.equal(note('S'),'Mapped in 3D · Door Handle, Other surfaces');
GE.busy=true; assert.equal(note('S'),'');
GE.busy=false; GE.key='b|hq:2'; assert.equal(note('S'),'');
GE.key='a|hq:3'; GE.hqNow=false; assert.equal(note('S'),'');
""", text=True, check=True)

    def test_standard_picker_keeps_the_cars_own_options_and_custom_names(self):
        labels = APP[APP.index('  const stCarbonNameHq ='):APP.index('  function stChDraws(')]
        hash_name = APP[APP.index('  const joaat ='):APP.index('  function geModsOk(')]
        options = APP[APP.index('  function geOptions('):APP.index('  // THE PARTS A CAR STARTS FROM')]
        subprocess.run(['node'], input=labels + hash_name + options + r"""
const assert = require('node:assert/strict');
const T=String, geNoneWord=()=>false, geGroup=()=>null, geWheelType=()=>null, geName=()=> 'Painted';
const front={slot:'respray_ext_bumper_f',options:['b0ce883c','2276eb8b']};
const names=slot=>geOptions('',slot).map(o=>[o.p,o.name]);
assert.deepEqual(names(front),[['b0ce883c','Primary body paint'],['2276eb8b','Secondary body paint']]);
assert.deepEqual(names({...front,options:['2276eb8b'],shopExtra:{'2276eb8b':['Special']}}),[['2276eb8b','Special']]);
assert.deepEqual(names({slot:'respray_ext_boot',options:['2276eb8b']}),[['2276eb8b','Painted']]);
assert.deepEqual(names({slot:'respray_ext_bonnet',options:['a2d740c5']}),[['a2d740c5','Tertiary body paint']]);
""", text=True, check=True)

    def test_paint_promotes_a_row_once_and_keeps_mixed_lists_on_their_own_route(self):
        start = APP.index("      const first = k === 'paint' && CH")
        groups = APP[start:APP.index('      const allSw =', start)]
        route = APP[APP.index('    const routed = x => {'):APP.index('    const chShort = x => {')]
        names = APP[APP.index('  const joaat ='):APP.index('  function geModsOk(')]
        subprocess.run(['node'], input=names + r"""
const assert = require('node:assert/strict');
const T=String, esc=String, nf=new Intl.NumberFormat('en'), ST_GROUPS={paint:[['finish','Finishes']]};
const ST_HID='hidden', ST_GORDER=['respray'], ST_LIGHT_SLOT={}, stChHead=String;
const stSlotGroup=()=> 'finish', stSlotText=sl=>sl.slot, stLightSlotKind=()=>null;
const hood={id:0xad04b881,label:'Hood',group:'body.respray',sec:'paint'};
const trunk={...hood,id:0x8de64860,label:'Trunk'}, other={...hood,id:10,label:'Other'};
const sl={slot:'respray_ext_boot'}, covered=new Map([[trunk.id,{sl,combined:true}]]);
const row=x=>'combined-'+x.slot, chRow=x=>'native-'+x.label, displayed=x=>x.sec;
function draw(cats,shop) {
  const CH={cats},k='paint',shopIn=()=>shop,car={model:'00000000'};
""" + route + groups + r"""
  return [partRows,groups];
}
const [top,rest]=draw([other,trunk,hood],[sl]);
assert.match(top,/Part colours.*native-Hoodcombined-respray_ext_boot/s);
assert.doesNotMatch(top,/native-Trunk|native-Other/);
assert.match(rest,/native-Other/);
assert.doesNotMatch(rest,/Hood|Trunk|respray_ext_boot/);
assert.equal(draw([other],[])[0],'');
assert.doesNotMatch(draw([hood],[])[0],/Trunk|respray_ext_boot/);
covered.set(hood.id,{sl:{slot:'respray_ext_bonnet'}});
assert.match(draw([hood],[])[0],/native-respray_ext_bonnet/);
""", text=True, check=True)

    def test_generic_painted_fallback_obeys_both_slot_and_word(self):
        labels = APP[APP.index('  const stCarbonNameHq ='):APP.index('  function stChDraws(')]
        view = APP[APP.index('  function mmHqLook('):APP.index("  // EXPCODES' FORK: PLATES IN BOTH SIZES")]
        subprocess.run(['node'], input=labels + view + r"""
const assert = require('node:assert/strict');
const MMHQ={game:{paint:{}}}, stPt=()=>MMHQ.game.paint, MM_RIMR=42, MM_TYRE_DECAL=43;
const mmHqWheelFx=()=>[], mmHqSurf=()=>{}, mmHqFit=()=>{}, mmHqFin=()=>null;
const mmHqDoors=()=>null, mmHqTints=()=>null, mmHqPaint=()=>null;
const strut=0x433cc704, secondary=0x4595b0dc;
function paint(cat,word,effects={},name='Painted') {
  const parts={labels:{[word]:name},partGeometry:{[cat]:{[word]:{effects}}}};
  return mmHqLook({parts,optCat:new Map([[word,cat]])},[word],{},'sample').regions;
}
const mmHqRegs=()=>({byCat:new Map([[String(strut),['a7fdbf3d']],['9',['unrelated']],[String(0xa4148d12),['exhaust']]])});
assert.deepEqual(paint(strut,secondary),{a7fdbf3d:'4c440679'});
assert.deepEqual(paint(strut,0x027d2ab0),{a7fdbf3d:'7ed76b9f'});
assert.deepEqual(paint(9,secondary),{unrelated:'7ed76b9f'});
assert.deepEqual(paint(0xa4148d12,0x1e0fbd6f,{},'Body Color'),{exhaust:'4c440679'});
assert.deepEqual(paint(0xa4148d12,0x36f0b5dc,{},'Body Color'),{});
assert.deepEqual(paint(strut,secondary,{cabinPaint:{regions:{own:'special'}}}),{own:'special'});
""", text=True, check=True)


class SavedPanelPaint(unittest.TestCase):
    def test_hood_trunk_bumper_fenders_and_doors_round_trip_independently(self):
        words = [0x11111111, 0x8f6c99f0, 0xa86b1720, 0xb0ce883c, 0x547568b0, 0x0d4b6f95, 0x22222222]
        original = _make_garage_save([
            dict(model='banshee', spot=0, key=0x5001, street=True, words=tuple(words)),
            dict(model='chavosxs', spot=2, key=0x5002)])

        def read(data):
            return {v['key']: v for v in garage.read(data)['vehicles'] if v.get('key')}

        def replace(data, old, new):
            return garage.apply(data, dict(experimental=True, mmSwaps=[
                dict(key='00005001', drop=[f'{old:08x}'], put=[f'{new:08x}'])]))[0]

        before = read(original)
        data = original
        for i, new in enumerate([0xc1227d5b, 0x16b673b5, 0x2276eb8b, 0x66310c27, 0xaf1cb339], 1):
            old = words[i]
            data = replace(data, old, new)
            words[i] = new
            vehicles = read(data)
            self.assertEqual(vehicles['00005001']['mods']['words'], [f'{w:08x}' for w in words])
            self.assertEqual(vehicles['00005002'], before['00005002'])
        for i, old in enumerate([0x8f6c99f0, 0xa86b1720, 0xb0ce883c, 0x547568b0, 0x0d4b6f95], 1):
            data = replace(data, words[i], old)
        self.assertEqual(read(data), before)

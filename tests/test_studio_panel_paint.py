"""Studio part-paint labels, search aliases and parked-car edits."""
from pathlib import Path
import shutil
import subprocess
import unittest

from test_garage_upgrades import _make_garage_save
import garage


APP = (Path(__file__).parents[1] / 'ui/app.js').read_text(encoding='utf-8')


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
const cats=[[hood,'Bonnet Respray'],[boot,'Boot Respray'],[bumper,'Front Bumper Respray'],
            [0xb19577af,'Bonnet Respray']].map(x=>[...x,'body.respray']);
const words=[[0xc1227d5b,0,'Apply Secondary body paint',1],[0x16b673b5,1,'Apply Secondary body paint',1],
  [0xc0f7c839,1,'DIY Chavos',1],[0xb0ce883c,2,'Painted',1],[0x2276eb8b,2,'Painted',1],
  [0x0dacc1f7,2,'Painted',1],[0x44c75324,3,'Twill Weave Matte Carbon',0]];
const fetch=async()=>({ok:true,json:async()=>({cats,words,cars:['test'],lists:[words.map((_,i)=>i)],has:[[0]]})});
stsLoad();
setImmediate(()=>{
  assert.equal(STS.state,'ok');
  const hits=q=>stsFind(q,false).groups.flatMap(g=>g.items.map(i=>STS.words[i].w));
  for(const q of ['hood color','hood colour','bonnet secondary']) assert.deepEqual(hits(q),[0xc1227d5b]);
  for(const q of ['trunk colour tertiary','boot respray diy chavos']) assert.deepEqual(hits(q),[0xc0f7c839]);
  assert.deepEqual(hits('trunk secondary'),[0x16b673b5]);
  assert.equal(stsFind('front bumper painted',false).groups.length,3);
  assert.deepEqual(hits('bumper secondary'),[0x2276eb8b]);
  assert.notEqual(STS.cats[0].label,STS.cats[3].label);
  assert.equal(stChTxt('Painted',boot,0x2276eb8b),'Painted');
  assert.equal(stChTxt('Custom name',hood,0xc1227d5b),'Custom name');
});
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
  const CH={cats},k='paint',shopIn=()=>shop;
""" + groups + r"""
  return [partRows,groups];
}
const [top,rest]=draw([other,trunk,hood],[sl]);
assert.match(top,/Part colours.*native-Hoodcombined-respray_ext_boot/s);
assert.doesNotMatch(top,/native-Trunk|native-Other/);
assert.match(rest,/native-Other/);
assert.doesNotMatch(rest,/Hood|Trunk|respray_ext_boot/);
assert.equal(draw([other],[])[0],'');
assert.doesNotMatch(draw([hood],[])[0],/Trunk|respray_ext_boot/);
""", text=True, check=True)

    def test_generic_painted_fallback_obeys_both_slot_and_word(self):
        labels = APP[APP.index('  const stCarbonNameHq ='):APP.index('  function stChDraws(')]
        view = APP[APP.index('  function mmHqLook('):APP.index("  // EXPCODES' FORK: PLATES IN BOTH SIZES")]
        subprocess.run(['node'], input=labels + view + r"""
const assert = require('node:assert/strict');
const MMHQ={game:{paint:{}}}, MM_RIMR=42, MM_TYRE_DECAL=43;
const mmHqWheelFx=()=>[], mmHqSurf=()=>{}, mmHqFit=()=>{}, mmHqFin=()=>null;
const mmHqDoors=()=>null, mmHqTints=()=>null, mmHqPaint=()=>null;
const strut=0x433cc704, secondary=0x4595b0dc;
function paint(cat,word,effects={}) {
  const parts={labels:{[word]:'Painted'},partGeometry:{[cat]:{[word]:{effects}}}};
  return mmHqLook({parts,optCat:new Map([[word,cat]])},[word],{},'sample').regions;
}
const mmHqRegs=()=>({byCat:new Map([[String(strut),['a7fdbf3d']],['9',['unrelated']]])});
assert.deepEqual(paint(strut,secondary),{a7fdbf3d:'4c440679'});
assert.deepEqual(paint(strut,0x027d2ab0),{a7fdbf3d:'7ed76b9f'});
assert.deepEqual(paint(9,secondary),{unrelated:'7ed76b9f'});
assert.deepEqual(paint(strut,secondary,{cabinPaint:{regions:{own:'special'}}}),{own:'special'});
""", text=True, check=True)


class SavedPanelPaint(unittest.TestCase):
    def test_hood_trunk_and_bumper_round_trip_independently(self):
        words = [0x11111111, 0x8f6c99f0, 0xa86b1720, 0xb0ce883c, 0x22222222]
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
        for i, new in enumerate([0xc1227d5b, 0x16b673b5, 0x2276eb8b], 1):
            old = words[i]
            data = replace(data, old, new)
            words[i] = new
            vehicles = read(data)
            self.assertEqual(vehicles['00005001']['mods']['words'], [f'{w:08x}' for w in words])
            self.assertEqual(vehicles['00005002'], before['00005002'])
        for i, old in enumerate([0x8f6c99f0, 0xa86b1720, 0xb0ce883c], 1):
            data = replace(data, words[i], old)
        self.assertEqual(read(data), before)

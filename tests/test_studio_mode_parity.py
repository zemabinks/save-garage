"""Cross-mode list identity, including incomplete and hidden HQ categories."""
from pathlib import Path
import shutil
import subprocess
import unittest

APP = (Path(__file__).parents[1] / 'ui/app.js').read_text(encoding='utf-8')


@unittest.skipUnless(shutil.which('node'), 'requires Node')
class StudioParityTests(unittest.TestCase):
    def test_keep_hq_and_merge_by_slot_not_by_name(self):
        start = APP.index('  function stStandardLists(')
        end = APP.index('  function stShopExtras(', start)
        code = APP[start:end]
        subprocess.run(['node'], input=code + """
const assert=require('node:assert/strict');
const ST={hqWay:true}, GE={}, s={file:'test'}, car={model:'fefd644f',kind:'model'};
const own={slot:'grille',label:'Grille',options:['aaaaaaaa','bbbbbbbb']};
const light={slot:'lights_rims',label:'Rim lights',extra:true,options:['0f4ecfa1']};
const rear={...light,slot:'lights_rims_rear',options:['29a25290']};
const core={grille:['aaaaaaaa','cccccccc'],lights_rims:light.options};
const stCarData=()=>({o:core}),stExtraSlots=()=>[light],geSlots=()=>[own];
const stInfo=()=>({slots:[own]}),stConfiguredOptions=()=>null;
const stSlotGroup=sl=>sl.extra?'wheels':'front',stCatOf=k=>k==='front'?'body':k;
const stSlotText=sl=>sl.label,stLightSlotKind=()=>null,stLampSwatches=()=>false;
const joaat=k=>({grille:'12345678',lights_rims:'439fddac',lights_rims_rear:'2ba6699f'})[k];
const ch={d:{opts:{categories:[]}},cats:[]},stChModel=()=>ch;
const mmHqOn=()=>true,localStorage={setItem(){assert.fail('preference changed')}};
const stHqWay=()=>assert.fail('editor changed');
assert.equal(stOpenStandardList('test',car,'lights_rims'),true);
assert.equal(ST.cat,'wheels');assert.equal(ST.slot,'lights_rims');assert(ST.hqWay);
assert(!stOpenStandardList('test',car,'lights_rims_rear'));
const a={id:0x12345678,opts:[0xaaaaaaaa,0xdddddddd],label:'Grill',sec:'more',group:'body.front'};
const b={id:0x439fddac,opts:[0x0f4ecfa1,0xb5f23245],label:'rim lights',sec:'more',hid:true,group:'hidden'};
ch.cats=[a,b];ch.d.opts.categories=ch.cats.map(x=>({id:x.id,options:x.opts}));
const lists=stStandardLists('test',car,ch);
assert.equal(lists.length,2);
assert.deepEqual(lists.find(r=>r.sl===own).words.sort(),['bbbbbbbb','cccccccc']);
assert.equal(lists.find(r=>r.sl===light).native,b);
assert.equal(lists.find(r=>r.sl===own).native,a);
assert.equal(b.sec,'more');assert.equal(a.opts.length,2);
assert(!stStandardLists('test',car,null).length);
""", text=True, check=True)


    def test_partial_lamp_and_library_without_shared_data(self):
        code = APP[APP.index('  function stStandardLists('):APP.index('  function stOpenStandardList(')]
        subprocess.run(['node'], input=code + """
const assert=require('node:assert/strict');
const slot='light_tint_front',sl={slot,options:['00000001','00000002']};
const car={model:'sample'},ch={cats:[]};
const stCarData=()=>({o:{[slot]:sl.options}}),stInfo=()=>({slots:[sl]}),stExtraSlots=()=>[];
const stSlotGroup=()=> 'lights',stCatOf=x=>x,joaat=()=> '43211234';
const stLightSlotKind=()=> 'lf',stLampSwatches=()=>!!palette.length;
const stConfiguredOptions=()=>null,stLightFor=()=>palette;
const palette=[],lists=()=>stStandardLists('f',car,ch);
assert.equal(lists()[0].sec,'lights');
palette.push([1,'A']);
assert.deepEqual(lists()[0].words,sl.options);
palette.push([2,'B']);
assert.deepEqual(lists(),[]);
sl.shopExtra={};
assert.equal(lists().length,1);
""", text=True, check=True)

    def test_lettering_overlap_disabled_state_and_replacement(self):
        def function(name):
            start = APP.index('  function ' + name + '(')
            return APP[start:APP.index('\n  }', start) + 4]
        code = function('stDecList') + '\n' + function('stDropDecalDraft')
        subprocess.run(['node'], input=code + """
const assert=require('node:assert/strict');
const slot='tyres_sidewall_sticker',s={file:'test'},car={kind:'model',id:'m'};
const S={ga:{ge:{look:{m:{[slot]:'00000001',rims:'00000009'}}}}};
const MM_TYRE_DECAL=0x1e262ed5,ST={q:''},nf=new Intl.NumberFormat('en');
const T=String,esc=String,ic=()=>'',stCarNameHq=()=> 'Donor';
const mmHqCar=()=>true,stFavStar=()=>String();
let options=null;
const stDecOpts=()=>options,stDecNow=()=>null,stDecFrom=()=> 'car';
const shared=new Set(['00000001']),render=blocked=>stDecList(s,car,{}, {},shared,blocked);
assert.equal(render(false),'');
options=[1,2].map(w=>({w,name:'Same name',label:'Same name'}));
assert.doesNotMatch(render(false),/data-w="1"/);
assert.match(render(false),/data-w="2"/);
assert.match(render(true),/data-shop-decal="1" disabled/);
assert.doesNotMatch(render(false),/ disabled/);
ST.q='00000002';assert.match(render(false),/data-w="2"/);
const store={pending:{mg:true,slot:'1e262ed5'},saved:{mg:true,saved:true,slot:'1e262ed5'},other:{mg:true,slot:'aaaaaaaa'}};
const pmStore=()=>store,pmDropEmpty=()=>{};
stDropDecalDraft(s,car,true);
assert.deepEqual(Object.keys(store),['saved','other']);
stDropDecalDraft(s,car,false);
assert.deepEqual(S.ga.ge.look.m,{rims:'00000009'});
const mods={test:{[slot]:'00000002',rims:'00000009'}},gaDraft=()=>({mods});
stDropDecalDraft(s,{kind:'car',v:{key:'test'}},false);
assert.deepEqual(mods.test,{rims:'00000009'});
""", text=True, check=True)


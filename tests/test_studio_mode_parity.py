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


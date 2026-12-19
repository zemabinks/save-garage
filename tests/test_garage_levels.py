"""Synthetic street records only. Check explicit levels independently of part swaps."""
import math
import shutil
import struct
import unittest
import zlib

from test_garage_vehstats_157 import street_record, save_with, garage, fl, gp, vs, UI, nodescript
import garagelevels


def fixture(record, model='dominator'):
    return save_with([(0x5001, record)], [{'model': model, 'key': 0x5001, 'spot': 0}], repair=[785])


def record(data):
    row, = fl.payload(fl.Save(data).text(garage.SEC_VEH), garage.SEC_VEH)[garage.K_RECORDS]
    body = bytes(row[garage.K_REC_BYTES]['$data'])
    assert zlib.crc32(body) == row[garage.K_REC_CRC] & 0xffffffff
    return body


def apply(data, **options):
    return garage.apply(data, {'experimental': True, 'condition': [dict(key='00005001', **options)]})[0]


class Levels(unittest.TestCase):
    def setUp(self):
        self.body = street_record(spec='dominator', words=(0x11111111, 0x22222222), fuel=.375, dirt=.125)
        self.data = fixture(self.body)

    def test_exact_floats_only(self):
        changed = apply(self.data, fuelLevel=.123456, dirtLevel=.7)
        expected = bytearray(self.body)
        tags = garage.record_tlvs(expected)
        struct.pack_into('<f', expected, tags[3][1], .123456)
        struct.pack_into('<f', expected, tags[4][1] + 8, .7)
        self.assertEqual(record(changed), expected)
        self.assertEqual(fl.Save(changed).text(garage.SEC_INV), fl.Save(self.data).text(garage.SEC_INV))
        self.assertEqual(apply(changed, fuelLevel=.123456, dirtLevel=.7), changed)
        self.assertEqual(record(apply(changed, fuelLevel=.375, dirtLevel=.125)), self.body)
        car, = garage.read(changed)['vehicles']
        self.assertEqual(car['condition'], {'fuel': .1235, 'dirt': .7, 'damaged': True})
        self.assertEqual(car['conditionLevels']['dirtLevel']['max'], .7)
        self.assertEqual(car['repairCost'], 785)

    def test_zero_and_shortcuts_and_repair(self):
        data = apply(self.data, fuelLevel=0, dirtLevel=0, repair=True)
        car, = garage.read(data)['vehicles']
        self.assertEqual(car['condition'], {'fuel': 0, 'dirt': 0, 'damaged': False})
        self.assertIsNone(car['repairCost'])
        again = apply(data, refuel=True, dirtLevel=.375)
        self.assertEqual(garage.read(again)['vehicles'][0]['condition']['dirt'], .375)
        self.assertEqual(record(apply(again, fuelLevel=0, clean=True)), record(data))

    def test_rejects_bad_requests_and_wrong_layout(self):
        for value in (True, False, '0', None, [], {}, -1e-8, 1.01, math.inf, -math.inf, math.nan):
            for field in ('fuelLevel', 'dirtLevel'):
                with self.assertRaisesRegex(fl.FeatureError, 'bad_request'):
                    apply(self.data, **{field: value})
        for request in [dict(dirtLevel=.7001), dict(refuel=True, fuelLevel=1), dict(clean=True, dirtLevel=0)]:
            with self.assertRaisesRegex(fl.FeatureError, 'bad_request'):
                apply(self.data, **request)
        with self.assertRaisesRegex(fl.FeatureError, 'experimental_only'):
            garage.apply(self.data, {'condition': [dict(key='00005001', fuelLevel=0)]})
        for bad in [gp.record(), street_record(spec='bmx'), street_record(spec='dominator', dirt_form=False)]:
            with self.assertRaisesRegex(fl.FeatureError, 'read_only'):
                apply(fixture(bad), dirtLevel=.25)
        for offset in (16, garage.record_tlvs(self.body)[3][1] - 4, garage.record_tlvs(self.body)[4][1] + 4):
            body = bytearray(self.body)
            struct.pack_into('<I', body, offset, 0xdeadbeef)
            with self.assertRaisesRegex(fl.FeatureError, 'read_only'):
                apply(fixture(bytes(body)), dirtLevel=.25)

    def test_all_model_bounds_and_positive_minimum(self):
        self.assertEqual(len(garagelevels.MODELS), 327)
        specs = set()
        for model, (low, high, *ids) in garagelevels.MODELS.items():
            name = garage.MODELS[model]['name']
            self.assertEqual(garage.J(name + '_base_spec'), ids[0])
            self.assertTrue(0 <= low <= high <= 100)
            body = bytearray(street_record(spec=name, dirt=0))
            tags = garage.record_tlvs(body)
            for spec in ids:
                self.assertNotIn(spec, specs)
                specs.add(spec)
                struct.pack_into('<I', body, 16, spec)
                controls = vs.level_controls(body, tags, model)
                self.assertIn('fuelLevel', controls)
                self.assertEqual('dirtLevel' in controls, low < high)
                if low < high:
                    self.assertEqual(controls['dirtLevel'], dict(value=0, min=low / 100, max=high / 100))
        self.assertEqual(len(specs), 367)
        clean = fixture(street_record(spec='allander', dirt=0), 'allander')
        with self.assertRaisesRegex(fl.FeatureError, 'bad_request'):
            apply(clean, dirtLevel=.69)
        self.assertEqual(record(apply(apply(clean, dirtLevel=.7), clean=True)), record(clean))

    @unittest.skipUnless(shutil.which('node'), 'requires Node')
    def test_numeric_controls(self):
        script = r"""
const assert = require('node:assert/strict');
const js = require('node:fs').readFileSync(process.argv[1], 'utf8');
const take = (a,b) => {const i=js.indexOf(a), j=js.indexOf(b,i);assert(i>=0&&j>i,a);return js.slice(i,j)};
const key='00005001',v={key,conditionEdit:true,condition:{fuel:.25,dirt:0,damaged:false},
  conditionLevels:{fuelLevel:{min:0,max:1,value:.25},dirtLevel:{min:.3,max:.85,value:0}}};
let exp=true, renders=0;
const g={condition:{}},s={file:'f'},S={garage:{f:{vehicles:[v]}},slot:'f'};
const ctx={gaDraft:()=>g,T:String,esc:String,nf:new Intl.NumberFormat('en'),riskTag:()=>'',gaExpOn:()=>exp,
  slotOf:()=>s,S,gaTidy:()=>{},gaRender:()=>{renders++}};
const source=take('  const GA_COND_WHY =','  // ---- EXPCODES\' FORK: STUDIO LISTS')+
  take('  const gaSig =','  // the save\'s data, indexed once')+
  take('  function onGarage(el)', '  // Add: the spot picked')+
  'function reset(b){const s=slotOf(S.slot),a="ga-level-reset";'+take("      if (a === 'ga-level-reset')","      if (a === 'ga-lmore')")+'}\n'+
  'function serialize(g){'+take('    const condition = Object.entries(g.condition','    // shared cars (vehicleshare')+'return {condition}}\n'+
  'function reload(g,e,sameSave=true){'+take('    for (const c of e.condition || [])','    if (e.experimental) g.exp')+'}\n';
const api=Function(...Object.keys(ctx),source+';return {gaSetCondition,gaCondCtl,gaSig,gaCondRequest,onGarage,reset,serialize,reload,gaLevelInput,gaLevelSummary}').apply(null,Object.values(ctx));
const pick=(field,pct,valid=true)=>api.onGarage({dataset:{gaCond:key,gaCondF:field},valueAsNumber:pct,validity:{valid},checked:pct===true,reportValidity(){}});
const reset=field=>api.reset({dataset:{field,key}});
const html=()=>api.gaCondCtl(s.file,v);
const changed=()=>g.condition[key];
assert(html().includes('type="range"')&&html().includes('type="number"')&&html().includes('30–85%'));
exp=false;pick('fuelLevel',32);assert(!changed());exp=true;
for(const n of [-1,0,29,85.01,Infinity,NaN]){pick('dirtLevel',n);assert(!changed())}
pick('dirtLevel',40,false);assert(!changed());
pick('fuelLevel',0);assert.equal(changed().fuelLevel,0);
pick('dirtLevel',39.125);assert.equal(changed().dirtLevel,.39125);
const request=api.serialize(g);
request.experimental=true;
const copied={condition:{}};api.reload(copied,request,false);
assert.deepEqual(copied.condition,{});
const saved={condition:{}};api.reload(saved,request);
assert.deepEqual(api.serialize(saved).condition,request.condition);
assert.notEqual(api.gaSig(request),api.gaSig({condition:[{key,dirtLevel:.39125}]}));
assert.equal(api.gaLevelSummary(changed(),'dirtLevel'),'Dirt 39.125%');
assert(html().includes('ga-level-reset'));
pick('refuel',true);assert(changed().refuel&&!('fuelLevel' in changed()));
pick('fuelLevel',48);assert(!changed().refuel&&changed().fuelLevel===.48);
pick('clean',true);assert(!('dirtLevel' in changed())&&!changed().clean);
pick('repair',true);reset('fuelLevel');assert.deepEqual(changed(),{repair:true});
pick('repair',false);assert(!changed());
pick('fuelLevel',25);assert(!changed());pick('dirtLevel',85);reset('dirtLevel');assert(!changed());
assert(renders>0);
for(const value of [.3,.4,.7,.85]) {
  const x = Math.fround(value);
  v.conditionLevels.fuelLevel.value=x;
  assert(html().includes('value="'+(value*100)+'"'));
  pick('fuelLevel',value*100);assert(!changed());
}
console.log('ok');
"""
        result = nodescript.run(['node', '-e', script, str(UI)], capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr[-1800:])
        self.assertIn('ok', result.stdout)

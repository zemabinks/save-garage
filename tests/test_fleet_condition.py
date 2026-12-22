"""Use the application's planner, staging and undo with synthetic vehicle records."""
import pathlib
import shutil
import unittest

import nodescript


@unittest.skipUnless(shutil.which('node'), 'requires Node')
class FleetCondition(unittest.TestCase):
    def test_preview_stage_and_undo(self):
        app = pathlib.Path(__file__).resolve().parents[1] / 'ui' / 'app.js'
        script = r"""
const assert = require('node:assert/strict');
const js = require('node:fs').readFileSync(process.argv[1], 'utf8');
const clip = (a,b) => {
  const i=js.indexOf(a), j=js.indexOf(b,i);
  assert(i>=0 && j>i, a);
  return js.slice(i,j);
};
const code = clip('  const GA_COND_WHY =', '  // ---- EXPCODES') +
  clip('  function gaFleetPlan(', '  function gaFleetDialog(');
const g={condition:{}}, file='one';
const car = (key, extra={}) => ({key, model:'abc', conditionEdit:true,
  condition:{damaged:true, fuel:.25, dirt:.5}, repairCost:400,
  conditionLevels:{fuelLevel:{min:0,max:1,value:.25},dirtLevel:{min:.3,max:.75,value:.5}}, ...extra});
const rows=[car('a'),car('b',{condition:null,conditionEdit:false,conditionWhy:'parked'}),
  car('c',{conditionLevels:{}}),car('d',{conditionEdit:false,conditionWhy:'shared'}),car('e'),car('f')];
const targets = rows.map(v=>({v,going:v.key==='e'}));
let exp=true;
const state={};
const api=Function('gaDraft','gaExpOn','T','gaBulkState','nf',code +
 ';return {gaFleetPlan,gaFleetStage,gaFleetUndo,gaSetCondition,gaCondRequest}')(
 () => g, () => exp, String, () => state, new Intl.NumberFormat('en'));
const plan = (f, pct, selected=targets) => api.gaFleetPlan(file,selected,f,pct);
const stage = p => api.gaFleetStage(file,p);
const undo = () => api.gaFleetUndo(file,targets);
g.condition.a={clean:true};
for (const pct of [null,NaN,Infinity,-1,101,29,76]) assert(!plan('dirtLevel',pct).some(x=>x.change));
assert(!plan('other',50).some(x=>x.change));
exp=false;
assert(!plan('repair').some(x=>x.change));
exp=true;
const test=plan('fuelLevel',37.5);
assert.deepEqual(test.filter(x=>x.change).map(x=>x.key),['a','f']);
assert.deepEqual(g.condition,{a:{clean:true}});
assert.equal(test[1].reason,'Parked in a garage: the save keeps only its parts and plate, so it holds no fuel, dirt or damage for it.');
assert.equal(test[4].reason,'Will be removed');
assert.equal(stage(test),2);
assert.deepEqual(g.condition.a,{clean:true,fuelLevel:.375});
assert.equal(stage(plan('repair')),3);
assert.deepEqual(g.condition.a,{clean:true,fuelLevel:.375,repair:true});
assert.equal(undo(),3);
assert.deepEqual(g.condition.a,{clean:true,fuelLevel:.375});
api.gaSetCondition(g,rows[0],'repair',{checked:true});
api.gaSetCondition(g,rows[5],'refuel',{checked:true});
assert.equal(undo(),1);
assert.deepEqual(g.condition,{a:{clean:true,repair:true},f:{refuel:true}});
assert.equal(stage(plan('dirtLevel',30)),2);
assert.equal(g.condition.a.dirtLevel,.3);
assert.equal(g.condition.a.clean,undefined);
assert.equal(stage(plan('clean')),3);
assert.equal(g.condition.a.dirtLevel,undefined);
assert.equal(undo(),3);
assert.equal(undo(),2);
assert.equal(stage(plan('refuel')),2);
assert.equal(stage(plan('refuel')),0);
const before=JSON.stringify(g);
exp=false;
assert.equal(undo(),0);
assert.equal(JSON.stringify(g),before);
exp=true;
assert.equal(undo(),2);
const stale=plan('fuelLevel',70);
g.condition.a.fuelLevel=.8;
assert.equal(stage(stale),0);
assert.equal(g.condition.a.fuelLevel,.8);
assert.equal(g.condition.f.fuelLevel,undefined);
assert.equal(plan('fuelLevel',25,[targets[0]])[0].change,true);
assert.equal(plan('fuelLevel',25,[targets[5]])[0].change,true);
assert.deepEqual(api.gaCondRequest({repair:true,dirtLevel:.4}),{repair:true,refuel:false,clean:false,dirtLevel:.4});
"""
        result = nodescript.run(['node', '-e', script, str(app)], text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_batch_round_trip(self):
        import json
        from test_garage_vehstats_157 import garage, gp, save_with, street_record

        source = save_with([(0x3001, street_record(spec='dominator', fuel=.25, dirt=.5)),
                            (0x3002, gp.record(words=(0x22222222,))),
                            (0x3003, street_record(spec='dominator', fuel=.5, dirt=.25))],
                           [{'model': name, 'spot': n, 'key': 0x3001+n}
                            for n, name in enumerate(('dominator', 'tulip', 'dominator'))],
                           repair=[785, 410, 360])
        vehicles = garage.read(source)['vehicles']
        app = pathlib.Path(__file__).resolve().parents[1] / 'ui' / 'app.js'
        script = r"""
const fs = require('node:fs'), js = fs.readFileSync(process.argv[1], 'utf8');
const clip = (a,b) => js.slice(js.indexOf(a), js.indexOf(b,js.indexOf(a)));
const rows = JSON.parse(fs.readFileSync(0,'utf8')).map(v=>({v}));
const g={condition:{}}, state={};
const run = Function('gaDraft','gaExpOn','T','gaBulkState','nf','rows','g',
  clip('  const GA_COND_WHY =','  // ---- EXPCODES') +
  clip('  function gaFleetPlan(', '  function gaFleetDialog(') +
  "for(const field of ['repair','fuelLevel','clean']) gaFleetStage('s',gaFleetPlan('s',rows,field,37.5));" +
  clip('    const condition = Object.entries(g.condition','    // shared cars (vehicleshare') +
  'return condition');
console.log(JSON.stringify(run(()=>g,()=>true,String,()=>state,new Intl.NumberFormat('en'),rows,g)));
"""
        result = nodescript.run(['node', '-e', script, str(app)], input=json.dumps(vehicles),
                                text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        request = json.loads(result.stdout)
        self.assertEqual({row['key'] for row in request}, {'00003001', '00003003'})
        output, _ = garage.apply(source, {'experimental': True, 'condition': request})
        changed = {v['key']: v for v in garage.read(output)['vehicles']}
        for key in ('00003001', '00003003'):
            self.assertEqual(changed[key]['condition'], {'damaged': False, 'fuel': .375, 'dirt': 0})
            self.assertIsNone(changed[key]['repairCost'])
        self.assertEqual(changed['00003002'], next(v for v in vehicles if v['key'] == '00003002'))

"""Bulk plates: real frontend draft logic under Node, engine eligibility and synthetic save round trips.

No personal saves, accounts or game files are used. Console verification remains pending.
"""
import json
from pathlib import Path
import shutil
import subprocess
import unittest

import synth  # noqa: F401 (adds engine/ to the import path)
import featurelib as fl
import garage
from test_garage_upgrades import _make_garage_save

UI = Path(__file__).resolve().parents[1] / 'ui' / 'app.js'
NODE = shutil.which('node')
SCRIPT = r"""
const assert = require('node:assert/strict');
const src = require('node:fs').readFileSync(process.argv[1], 'utf8');
const [G, body] = JSON.parse(require('node:fs').readFileSync(0, 'utf8'));
const take = (a, b) => { const i = src.indexOf(a), j = src.indexOf(b, i); assert(i >= 0 && j > i, a); return src.slice(i, j); };
const S = {slot: 'save', drafts: {save: {}}, garage: {save: G}, ga: {garageKey: '', mineQ: ''}};
const draftOf = file => S.drafts[file];
const plan = {spots: new Map(G.spots.map(sp => [sp.id, {id: sp.id, garage: {pid: sp.property}, car: {v: G.vehicles.find(v => v.spotId === sp.id)}}]))};
const gaPlan = () => plan;
const gaIndex = G => ({byId: new Map(G.catalogue.map(m => [m.model, m]))});
const T = s => s;
let experimental = false;
const gaExpOn = () => experimental;
const gaExpSaved = () => experimental;
const ERR = {save_bad_plate:'Invalid plate', save_plate_ends_blank:'Last space'};
const geSlots = (file, model) => G.mods.models[model];
const geName = (file, part) => G.mods.names[part];
const gaPropGroups = () => [];
const nf = new Intl.NumberFormat('en');
const esc = s => String(s);
const ic = () => '';
const riskTag = () => '';
eval(take('  const gaDraft =', '  // a plate as read()') +
     take('  const gaPlateNorm =', '  const gaSig =') +
     take('  const GA_HALF = 3', '  // a car whose record holds no plate') +
     take('  function gaNeedsExp(file)', '  const gaCap =') +
     take('  const GA_PLATE_WHY =', '  function gbRefocus(') + `
  const g = gaDraft('save'), b = GB();
  const set = (l, r, scope = '') => Object.assign(b, {l, r, scope, single:l.length === 3 && r.length > 3, row:l+r});
  const info = () => gbReview('save', b);
  const apply = () => gbApply('save');
  const undo = () => gbUndo('save');
  const depth = () => { let n = 0; for (let u = GB().undo; u; u = u.previous) n++; return n; };
  ${body}
`);
"""


@unittest.skipUnless(NODE, 'Node.js is required for the frontend tests')
class BulkPlates(unittest.TestCase):
    def setUp(self):
        self.data = _make_garage_save([
            {'model': 'chavosxs', 'spot': 0, 'key': 0x1001, 'plate': b'EN4  76T'},
            {'model': 'comet7', 'spot': 1, 'key': 0x1002, 'plate': b'AR2  28X'},
            {'model': 'tulip', 'spot': 2, 'key': 0x1003, 'plate': b'NEW  CAR'},
        ])

    def run_ui(self, body, data=None):
        view = garage.read(self.data if data is None else data)
        self.assertIsNone(view['problem'])
        # The real catalogue exceeds Linux's per-argument size limit. Stream it rather than put save data in argv.
        run = subprocess.run([NODE, '-e', SCRIPT, str(UI)], input=json.dumps([view, body]),
                             capture_output=True, text=True, timeout=30)
        self.assertEqual(run.returncode, 0, run.stderr)
        return json.loads(run.stdout) if run.stdout.strip() else None

    def test_all_garages_and_ze_man_round_trip_leave_other_save_data_unchanged(self):
        request = self.run_ui("""
          set('ZE', 'MAN');
          assert.equal(info().doing.length, 3);
          assert.equal(new Set([...plan.spots.values()].map(o => o.garage.pid)).size, 2);
          assert.equal(apply(), 3);
          assert.equal(gaCount(g), 3);
          assert.equal(depth(), 1);
          console.log(JSON.stringify(gaEdit(g)));
        """)
        self.assertEqual({p['to'] for p in request['plates']}, {'ZE   MAN'})
        out, log = garage.apply(self.data, request)
        self.assertEqual(len([s for s in log if s['step'] == 'plate']), 3)
        self.assertEqual({v['plate'] for v in garage.read(out)['vehicles']}, {'ZE   MAN'})
        for section in (garage.SEC_INV, fl.STATS):
            self.assertEqual(fl.Save(self.data).text(section), fl.Save(out).text(section))
        before = fl.payload(fl.Save(self.data).text(garage.SEC_VEH), garage.SEC_VEH)[garage.K_RECORDS]
        after = fl.payload(fl.Save(out).text(garage.SEC_VEH), garage.SEC_VEH)[garage.K_RECORDS]
        for old, new in zip(before, after):
            a, b = garage._record_raw(old), garage._record_raw(new)  # checks the CRC too
            offset = garage.record_plate(a)[1]
            self.assertEqual(b, a[:offset] + b'ZE   MAN' + a[offset + 8:])
            self.assertEqual({k: v for k, v in old.items() if k not in (garage.K_REC_BYTES, garage.K_REC_CRC)},
                             {k: v for k, v in new.items() if k not in (garage.K_REC_BYTES, garage.K_REC_CRC)})
        again, _ = garage.apply(out, request)
        self.assertEqual(again, out)

    def test_gallery_value_matches_raw_bytes_and_reloaded_save(self):
        layouts = {f'{l} {r}': l.ljust(3) + '  ' + r.rjust(3)
                   for l in ('A', 'AB', 'ABC') for r in ('1', '12', '123')}
        layouts.update({'A1': 'A      1', 'AB': 'A      B', '2F': '2      F', '2F 2F': '2F    2F',
                        '2F2F': '2    F2F', 'ABC DE': 'ABC   DE', 'AB   123': 'AB   123',
                        'ab123': 'AB   123', 'ABC123': 'ABC  123', 'PARTYGR': ' PARTYGR',
                        'PARTYGRL': 'PARTYGRL'})
        requests = self.run_ui("""
          const results = [];
          for (const raw of %s) {
            set('',''); assert(gbPaste(b,raw),raw);
            assert.equal(gaCount(g),0);
            const preview = info().value.text;
            assert.equal(apply(),3);
            results.push([preview,gaEdit(g)]);
            assert.equal(undo(),3);
          }
          console.log(JSON.stringify(results));
        """ % json.dumps(list(layouts)))
        self.assertEqual(len(requests), len(layouts))
        for (raw, expected), (preview, request) in zip(layouts.items(), requests):
            with self.subTest(raw=raw):
                self.assertEqual(preview, expected)
                self.assertEqual(set(request), {'plates'})
                out, _ = garage.apply(self.data, request)
                self.assertEqual([v['plate'] for v in garage.read(out)['vehicles']], [expected] * 3)
                for record in fl.payload(fl.Save(out).text(garage.SEC_VEH), garage.SEC_VEH)[garage.K_RECORDS]:
                    buf = garage._record_raw(record)
                    offset = garage.record_plate(buf)[1]
                    self.assertEqual(buf[offset:offset+8], expected.encode('ascii'))

    def test_short_typing_paste_correction_and_one_row(self):
        self.run_ui("""
          set('AB','');
          assert.equal(info().value.split,'AB');
          assert.equal(gbPaste(b,'12'),false);
          b.r='123'; assert.equal(info().value.text,'AB   123');
          assert(gbPaste(b,'2f2f')); assert.equal(info().value.split,'2F2F');
          assert(gbPaste(b,'2f 2f')); assert.equal(info().value.text,'2F    2F');
          gbMode(b,true); assert(info().value.error);
          gbMode(b,false); assert.equal(info().value.text,'2F    2F');
          assert(gbPaste(b,'partygrl')); assert(b.single);
          gbMode(b,false); assert(info().value.error);
          gbMode(b,true); assert.equal(info().value.text,'PARTYGRL');
          // Only the explicit BOB / RU is reserved. Compact BOBRU means BO / BRU.
          assert(gbPaste(b,'BOBRU')); assert.equal(info().value.text,'BO   BRU');
          assert(gbPaste(b,'bob ru')); assert.match(info().value.error,/reserved/);
          assert.equal(apply(),0);
          for (const raw of ['AB-CD', 'ABCD123 4','AB CDEF','ß1234','123456789']) {
            set('',''); assert.equal(gbPaste(b,raw),false,raw);
            b.l=gbUpper(raw); assert(info().value.error); assert.equal(apply(),0);
          }
        """)

    def test_exact_row_and_blank_plates_are_guarded_and_round_trip(self):
        for text in ('ABCD 123', ' A B  CD', '        '):
            request = self.run_ui("""
              const exact = %s;
              assert(gbPaste(b,exact)); assert(b.single);
              gbMode(b,false); assert(b.single);
              if (!exact.trim()) {
                assert(info().value.error); assert.equal(apply(),0);
                experimental = true;
              }
              assert.equal(info().value.text,exact);
              assert.equal(apply(),3);
              console.log(JSON.stringify(gaEdit(g)));
              assert.equal(undo(),3);
              for (const bad of ['ABC 123 ', '         ', 'BOB   RU']) {
                assert(gbPaste(b,bad)); assert(info().value.error); assert.equal(apply(),0);
              }
            """ % json.dumps(text))
            out, _ = garage.apply(self.data, request)
            self.assertEqual([v['plate'] for v in garage.read(out)['vehicles']], [text] * 3)

    def test_batch_includes_new_donors_and_undo_preserves_later_changes(self):
        self.run_ui("""
          const donor = g.add.x = {model:G.vehicles[0].model,record:'donor',uid:1};
          g.add.y = {model:G.vehicles[1].model,record:'stock',uid:2};
          plan.spots.set('new',{garage:{pid:'new'},car:{pick:donor}});
          set('ZE','MAN','new'); assert.equal(apply(),1);
          assert.equal(donor.plate,'ZE   MAN'); assert.equal(undo(),1);
          assert(!('plate' in donor)); assert(!('plate' in g.add.y));
          set('ZE','MAN'); assert.equal(apply(),4);
          donor.plate='MY   CAR'; assert.equal(undo(),3);
          assert.equal(donor.plate,'MY   CAR');
          set('AB','123'); assert.equal(apply(),4);
          g.add.x = {...donor}; assert.equal(undo(),3);
          assert.equal(g.add.x.plate,'AB   123');
        """)

    def test_design_and_frame_only_respect_selection_and_experimental(self):
        request = self.run_ui("""
          const [a,c,d] = G.vehicles;
          const options = slot => geSlots('save',a.model).find(o => o.slot===slot).options;
          const plate = options('plate_front_rear')[0];
          const frame = options('plate_base').find(w => geName('save',w));
          b.design=G.mods.plates[plate].design;
          b.frame=geName('save',frame);
          b.off[c.key]=true; d.modEdit=false;
          assert.equal(apply(),0);
          experimental=true;
          b.l='A'; assert.equal(apply(),0); // incomplete text blocks the whole batch
          b.l=''; assert.equal(info().skipped.length,1);
          assert.equal(apply(),1); assert.equal(apply(),0);
          assert.deepEqual(g.plates,{});
          assert.deepEqual(g.mods,{[a.key]:{plate_front_rear:plate,plate_base:frame}});
          g.exp=gaNeedsExp('save');  // as gaTidy does after Apply
          console.log(JSON.stringify(gaEdit(g)));
          gbTouch(a.key,'plate_base');
          assert.equal(undo(),1);
          assert.deepEqual(g.mods,{[a.key]:{plate_base:frame}});
        """)
        self.assertNotIn('plates', request)
        self.assertTrue(request['experimental'])
        out, _ = garage.apply(self.data, request)
        old, new = (garage.read(data)['vehicles'] for data in (self.data, out))
        self.assertEqual([v['plate'] for v in old], [v['plate'] for v in new])
        for slot, part in request['mods'][0]['set'].items():
            self.assertEqual(new[0]['mods']['slots'][slot]['part'], part)
            for before, after in zip(old[1:], new[1:]):
                self.assertEqual(before['mods']['slots'][slot], after['mods']['slots'][slot])

    def test_selected_garage_only_and_search_does_not_limit_all_garages(self):
        self.run_ui("""
          const pid = plan.spots.get(G.vehicles[0].spotId).garage.pid;
          set('ZE', 'MAN', pid);
          assert.equal(info().doing.length, 2);
          assert.equal(apply(), 2);
          assert.equal(g.plates[G.vehicles[2].key], undefined);
          undo();
          S.ga.garageKey = pid; S.ga.mineQ = 'no matching cars';
          set('ZE', 'MAN');
          assert.equal(apply(), 3);
        """)

    def test_a_reverting_saved_layout_is_rewritten_exactly_as_the_individual_editor(self):
        data = _make_garage_save([{'model':'chavosxs','spot':0,'key':0x1001,'plate':b'ZE  MAN '}])
        request = self.run_ui("""
          assert.equal(G.vehicles[0].plateReverts,true);
          set('ZE','MAN'); assert.equal(info().already,0); assert.equal(apply(),1);
          console.log(JSON.stringify(gaEdit(g)));
        """, data)
        self.assertEqual(request['plates'], [{'key':'00001001','from':'ZE  MAN','to':'ZE   MAN'}])
        out, _ = garage.apply(data, request)
        car = garage.read(out)['vehicles'][0]
        self.assertEqual(car['plate'], 'ZE   MAN')
        self.assertFalse(car['plateReverts'])

    def test_supported_layouts_and_rejected_inputs_reuse_upstream_validation(self):
        self.run_ui("""
          for (const [l, r, text] of [['ZE','MAN','ZE   MAN'],['ABC','123','ABC  123'],['AB','CD','AB    CD'],['PAR','TYGRL','PARTYGRL'],['PAR','TYGR',' PARTYGR']]) {
            set(l, r); assert.equal(info().value.error, undefined); assert.equal(info().value.text, text);
            assert.equal(apply(), 3); undo();
          }
          for (const [l, r] of [['',''],['','ABC'],['ABC',''],['A-','B'],['A B','CD'],['AB','C D'],['ABCD','EF'],['AB','CDEFGH'],['A','BCDE'],['BOB','RU']]) {
            set(l, r); assert(info().value.error || info().nothing, `${l}/${r}`); assert.equal(apply(), 0);
          }
          assert.deepEqual(g.plates, {}); assert.equal(depth(), 0);
        """)

    def test_call_only_vehicle_has_the_same_skip_reason_as_the_single_plate_editor(self):
        from test_garage_oceanbeach_162 import BANSHEE, LAZER, base_save
        base = base_save()
        spot = next(o['id'] for o in garage.read(base)['spots'] if o['free'] and not o['experimental'])
        data, _ = garage.apply(base, {'experimental': True, 'add': [
            {'model': fl.hexid(LAZER), 'slotModel': fl.hexid(BANSHEE), 'spot': spot}]})
        self.run_ui("""
          set('ZE','MAN');
          assert.equal(info().skipped.length, 1);
          assert.deepEqual(info().skipped[0].p.why, [GA_PLATE_WHY.called]);
          assert.equal(apply(), 0);
          assert.deepEqual(g.plates, {});
        """, data)

    def test_read_only_missing_and_shared_records_are_skipped(self):
        for specs, count in [
            ([{'model':'chavosxs','spot':0,'key':0x1001}, {'model':'comet7','spot':1,'key':0}], 1),
            ([{'model':'chavosxs','spot':0,'key':0x1001}, {'model':'comet7','spot':1,'key':0x1001}], 0),
        ]:
            with self.subTest(count=count):
                data = _make_garage_save(specs)
                self.run_ui(f"set('ZE','MAN'); assert.equal(info().doing.length,{count}); assert.equal(info().skipped.length,{len(specs)-count}); assert.equal(apply(),{count});", data)

    def test_placeholder_and_street_records_use_engine_eligibility_and_warn(self):
        data = _make_garage_save([
            {'model':'chavosxs','spot':0,'key':0x1001,'plate':b'BOB  RU\0'},
            {'model':'comet7','spot':2,'key':0x1002,'street':True},
        ])
        request = self.run_ui("""
          set('ZE','MAN'); assert.equal(info().doing.length,2); assert.equal(info().untested,2);
          assert(gbSummary(b,info()).includes('may not stay'));
          apply(); console.log(JSON.stringify(gaEdit(g)));
        """, data)
        self.assertEqual(request['plates'][0]['from'], '')
        out, _ = garage.apply(data, request)
        self.assertEqual([v['plate'] for v in garage.read(out)['vehicles']], ['ZE   MAN', 'ZE   MAN'])

    def test_removals_replacements_and_shared_replacements_are_excluded(self):
        self.run_ui("""
          const [a,c,d] = G.vehicles;
          g.remove[a.spotId] = {ident:a.key};
          g.replace[c.spotId] = {ident:c.spotId,model:'00000001'};
          g.shared.x = {replace:d.spotId};
          set('ZE','MAN'); assert.equal(info().doing.length,0); assert.equal(info().skipped.length,3);
          assert.equal(apply(),0); assert.deepEqual(g.plates,{});
        """)

    def test_existing_plate_edits_and_unrelated_pending_work_survive_undo(self):
        self.run_ui("""
          const k = G.vehicles[0].key;
          g.plates[k] = {key:k,from:G.vehicles[0].plate,to:'OLD  ONE'};
          g.upgrades[k] = ['turbo']; g.give['12345678'] = true;
          g.add.x = {model:'12345678',record:'donor',plate:'NEW  ONE',uid:1};
          S.drafts.save.stats = [{id:'unrelated',value:7}];
          const before = JSON.stringify(S.drafts.save);
          b.off['add:x'] = true;
          set('ZE','MAN'); assert.equal(apply(),3); assert.equal(g.add.x.plate,'NEW  ONE');
          assert.equal(undo(),3); assert.equal(JSON.stringify(S.drafts.save),before);
        """)

    def test_identical_repeated_bulk_actions_and_already_matching_cars(self):
        self.run_ui("""
          G.vehicles[0].plate = 'ZE   MAN';
          set('ZE','MAN'); assert.equal(info().already,1); assert.equal(apply(),2);
          assert.equal(info().already,3); assert.equal(apply(),0); assert.equal(depth(),1);
          set('AB','CD'); assert.equal(apply(),3); assert.equal(depth(),2);
          assert.equal(undo(),3); assert.equal(info().already,0);
          assert.equal(undo(),2); assert.deepEqual(g.plates,{});
          assert.equal(G.vehicles[0].plate,'ZE   MAN');
        """)

    def test_individual_customization_and_reset_are_kept_across_multiple_undos(self):
        self.run_ui("""
          set('ZE','MAN'); apply();
          const [a,c] = G.vehicles;
          gbTouch(a.key);
          const individual = {key:a.key,from:a.plate,to:'MY   CAR'};
          g.plates[a.key] = individual;
          gbTouch(c.key); delete g.plates[c.key];
          set('AB','CD'); apply(); assert.equal(undo(),3);
          assert.equal(g.plates[a.key],individual); assert.equal(g.plates[c.key],undefined);
          assert.equal(undo(),1); assert.equal(g.plates[a.key],individual);
          assert.equal(g.plates[c.key],undefined);
        """)

    def test_return_to_original_plate_and_later_removed_car_are_safe_to_undo(self):
        self.run_ui("""
          const a = G.vehicles[0];
          g.plates[a.key] = {key:a.key,from:a.plate,to:'OLD  ONE'};
          set('EN4','76T'); apply(); assert.equal(g.plates[a.key],undefined);
          gbTouch(a.key); delete g.plates[a.key];
          g.remove[G.vehicles[1].spotId] = {ident:G.vehicles[1].key};
          assert.equal(undo(),1); assert.equal(g.plates[a.key],undefined);
        """)

    def test_undo_history_is_not_serialized_or_reused_for_another_draft(self):
        self.run_ui("""
          set('ZE','MAN'); apply();
          assert.deepEqual(Object.keys(gaEdit(g)),['plates']);
          S.drafts.save = {};
          assert.equal(depth(),0);
          assert.equal(undo(),0);
        """)

    def test_changing_scope_does_not_narrow_the_operation_being_undone(self):
        self.run_ui("""
          const first = plan.spots.get(G.vehicles[0].spotId).garage.pid;
          const other = plan.spots.get(G.vehicles[2].spotId).garage.pid;
          set('ZE','MAN'); assert.equal(apply(),3);
          b.scope = first; assert.equal(undo(),3); assert.deepEqual(g.plates,{});
          set('ZE','MAN',first); assert.equal(apply(),2);
          b.scope = other; assert.equal(undo(),2); assert.deepEqual(g.plates,{});
        """)

    def test_saving_the_plate_edits_ends_pending_undo_history(self):
        self.run_ui("""
          set('ZE','MAN'); apply(); assert.equal(depth(),1);
          S.state = {slots:[{file:'save',applied:{garage:gaEdit(g)}}]};
          assert.equal(depth(),0);
          assert.equal(undo(),0); assert.equal(Object.keys(g.plates).length,3);
        """)


if __name__ == '__main__':
    unittest.main()

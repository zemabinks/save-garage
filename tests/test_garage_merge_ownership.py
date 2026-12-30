# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Merge Cars. Keep stacks, but never leave a replaced purchase pointing at its old part."""
import json
import shutil
import subprocess
import unittest
import zlib
from pathlib import Path

import synth  # noqa: F401 - set up the isolated engine import path
import featurelib as fl
import garage as g
import garagemods as shop
import garagewear
import mm_gmods154 as frozen
from test_garage_studio_329 import records
import test_garage_upgrades as tu
import test_garage_addcar_157 as ta

COAL, PINK, RED = 0x23546542, 0x1b921e98, 0x8c94ad51
FX = 'exhaust_vfx'
KEY = '00002003'
KEEP = (0x12344321, 0x12348765)


def mount(name, slot=FX):
    return g.J('slotid_vmod_%s_base_%s' % (name, slot))


def car(name, parts=(), purchases=()):
    return tu._make_garage_save([dict(model=name, spot=0, key=int(KEY, 16),
                                     words=(0x11111111, *parts, 0x22222222), kids=[KEEP, *purchases])])


def merge(b, put=(), drop=(), key=KEY):
    return g.apply(b, {'experimental': True, 'mmSwaps': [
        {'key': key, 'put': list(map(fl.hexid, put)), 'drop': list(map(fl.hexid, drop))}]})[0]


def read(b):
    recs = records(b)
    v = g._view(fl.Save(b).text(g.SEC_INV))
    guid = v['vehicles'][0]['guid']
    st = g._car_mods(v, recs)[guid]
    return st, [(k['slot'], k['item']) for k in v['kids'].get(guid, [])]


class MergeRows(unittest.TestCase):
    def assert_crc(self, b):
        for rec in records(b):
            self.assertEqual(zlib.crc32(g._record_raw(rec)), rec[g.K_REC_CRC] & g.M32)

    def test_native_effect_uses_target_purchase_and_never_donor_mount(self):
        for model in ('penumbraff', 'rebel', 'sandkingxt', 'mule'):
            with self.subTest(model=model):
                before = car(model)
                b = merge(before, [COAL])
                st, rows = read(b)
                self.assertEqual(st['words'], [0x11111111, 0x22222222, COAL])
                self.assertCountEqual(rows, [KEEP, (mount(model), shop.ITEM[COAL])])
                self.assertEqual(merge(b, [COAL]), b)
                self.assert_crc(b)
                self.assertEqual(read(merge(b, drop=[COAL]))[1], [KEEP])
                self.assertEqual(read(before)[1], [KEEP])

    def test_unlisted_models_keep_word_only_and_no_guessed_row(self):
        for model in ('chavosxs', 'penumbra', 'reblagts'):
            with self.subTest(model=model):
                self.assertNotIn(FX, shop.slots(g.J(model)))
                b = merge(car(model, [PINK]), [COAL], [PINK])
                st, rows = read(b)
                self.assertEqual(st['words'], [0x11111111, COAL, 0x22222222])
                self.assertEqual(rows, [KEEP])
                self.assertEqual(merge(b, [COAL], [PINK]), b)
                self.assert_crc(b)

    def test_existing_purchase_follows_explicit_replace_and_clear(self):
        for slot in (FX, 'transmission', 'respray_ext_bonnet', 'wheel_rim_size', 'plate_front_rear'):
            with self.subTest(slot=slot):
                model = 'comet7'
                self.assertNotIn(slot, frozen.MODS[g.J(model)])
                a, b = [w for w in shop.slots(g.J(model))[slot]['options'] if w in shop.ITEM][:2]
                source = car(model, [a], [(mount(model, slot), shop.ITEM[a])])
                changed = merge(source, [b], [a])
                st, rows = read(changed)
                self.assertEqual(st['words'], [0x11111111, b, 0x22222222])
                self.assertCountEqual(rows, [KEEP, (mount(model, slot), shop.ITEM[b])])
                self.assertEqual(merge(changed, [b], [a]), changed)
                self.assertEqual(read(merge(changed, drop=[b]))[1], [KEEP])
                self.assert_crc(changed)

    def test_extra_mapping_is_not_an_exclusivity_rule(self):
        name = 'penumbraff'
        for a, b in ((COAL, PINK), (PINK, COAL)):
            with self.subTest(first=a):
                added = merge(car(name), [a, b])
                self.assertEqual(read(added)[0]['words'], [0x11111111, 0x22222222, a, b])
                self.assertEqual(read(added)[1], [KEEP])
                source = car(name, [a], [(mount(name), shop.ITEM[a])])
                stacked = merge(source, [b])
                self.assertEqual(read(stacked)[1], read(source)[1])
                other = merge(stacked, [0x31415926])
                self.assertEqual(read(other)[0]['words'], read(stacked)[0]['words'] + [0x31415926])
                self.assertEqual(read(other)[1], read(source)[1])

    def test_selecting_the_same_effect_repairs_older_word_only_merges(self):
        for model in ('penumbraff', 'rebel'):
            for existing in ([], [(mount(model), shop.ITEM[PINK])]):
                with self.subTest(model=model, existing=existing):
                    before = car(model, [COAL], existing)
                    out = merge(before, [COAL])
                    self.assertEqual(read(out)[0]['words'], read(before)[0]['words'])
                    self.assertCountEqual(read(out)[1], [KEEP, (mount(model), shop.ITEM[COAL])])
                    self.assertEqual(merge(out, [COAL]), out)
                    self.assert_crc(out)

    def test_old_slot_does_not_consume_an_unrelated_purchase(self):
        model = 'chavosxs'
        own = mount(model, 'rims')
        part = next(w for w in frozen.slots(g.J(model))['rims']['options'] if w in shop.ITEM)
        for items in ([0x98765432], [shop.ITEM[part], shop.ITEM[part]]):
            b = car(model, [part], [(own, it) for it in items])
            with self.subTest(items=items), self.assertRaisesRegex(fl.FeatureError, '^mod_slot_locked$'):
                merge(b, drop=[part])

    def test_legacy_first_pick_wins_in_both_orders(self):
        model = 'chavosxs'
        a, b = [w for w in frozen.slots(g.J(model))['rims']['options'] if w in shop.ITEM][:2]
        for first, last in ((a, b), (b, a)):
            with self.subTest(first=first):
                source = car(model, [last], [(mount(model, 'rims'), shop.ITEM[last])])
                out = merge(source, [first, last])
                self.assertEqual(read(out)[0]['words'], [0x11111111, first, 0x22222222])
                self.assertEqual(read(out)[1], [KEEP])
                self.assertEqual(merge(out, [first, last]), out)

    def test_explicit_row_cannot_smuggle_a_protected_part(self):
        for part in g.PARTSWAP_NEVER:
            with self.subTest(part=fl.hexid(part)), self.assertRaises(fl.FeatureError):
                g._swap_spec({'rows': [{'item': fl.hexid(part), 'slot': 'engine'}]})

    def test_removing_one_word_from_a_stack_touches_only_its_purchase(self):
        for model, slot in [('rebel', FX), ('chavosxs', 'rims')]:
            words = frozen.slots(g.J(model)) if slot == 'rims' else shop.slots(g.J(model))
            a, b = [w for w in words[slot]['options'] if w in shop.ITEM][:2]
            purchase = mount(model, slot), shop.ITEM[a]
            both = car(model, [a, b], [purchase])
            for remove, remain in ((a, b), (b, a)):
                with self.subTest(model=model, removed=fl.hexid(remove)):
                    out = merge(both, drop=[remove])
                    st, rows = read(out)
                    self.assertEqual(st['words'], [0x11111111, remain, 0x22222222])
                    self.assertCountEqual(rows, [KEEP, purchase] if remain == a else [KEEP])
                    self.assertEqual(merge(out, drop=[remove]), out)
                    self.assert_crc(out)

    def test_shop_and_frozen_slot_identity(self):
        # A change in the meaning of an old option requires an explicit migration.
        def shared(db):
            return {slot: {word for word, kind in db.LOOSE_SLOT.items() if kind == slot} for slot in db.LABELS}

        legacy_shared, present_shared = shared(frozen), shared(shop)
        for mh in frozen.MODS:
            current = shop.slots(mh)
            for slot, old in frozen.slots(mh).items():
                self.assertIn(slot, current)
                self.assertEqual(set(old['options']) | legacy_shared[slot],
                                 set(current[slot]['options']) | present_shared[slot], (mh, slot))
        for word, slot in frozen.LOOSE_SLOT.items():
            self.assertEqual(shop.LOOSE_SLOT.get(word), slot, fl.hexid(word))
        effects = {w for w, slot in shop.LOOSE_SLOT.items() if slot == FX}
        self.assertIn(COAL, effects)
        self.assertEqual(set(g.mod_catalogue([])['exhaustEffects']), set(map(fl.hexid, effects)))
        for mh in shop.MODS:
            slots = shop.slots(mh)
            if FX in slots:
                self.assertLessEqual(set(slots[FX]['options']), effects)
                self.assertTrue(all(shop.ITEM.get(w) and w not in g.PARTSWAP_NEVER for w in slots[FX]['options']))

    def test_merge_wear_metadata_agrees_with_save_guard(self):
        wear = g.mod_catalogue([])['engineWear']
        self.assertEqual(set(wear['presets']), set(map(fl.hexid, garagewear.ENGINE_PARENTS)))
        self.assertEqual(set(wear['states']), set(map(fl.hexid, garagewear.STATES[garagewear.ENGINE])))
        for preset in garagewear.ENGINE_PARENTS:
            self.assertFalse(garagewear.engine_conflict([], [preset]))
            for state in garagewear.STATES[garagewear.ENGINE]:
                self.assertTrue(garagewear.engine_conflict([state], [state, preset]))
                self.assertFalse(garagewear.engine_conflict([state], [preset]))

    def test_duplicate_or_unrelated_rows_block_only_the_affected_slot(self):
        model = 'rebel'
        own = mount(model)
        for items in ([shop.ITEM[PINK], shop.ITEM[PINK]], [0x34563456]):
            with self.subTest(items=items):
                b = car(model, [PINK], [(own, i) for i in items])
                with self.assertRaises(fl.FeatureError) as raised:
                    merge(b, [COAL], [PINK])
                self.assertEqual(str(raised.exception), 'mod_slot_locked')
                self.assertEqual(read(merge(b, [0x31415926]))[1], read(b)[1])

    def test_new_car_replaces_staged_purchase_and_matches_parked(self):
        plain = ta.with_compendium(tu._make_garage_save([]))
        spot = next(k for k, free in ta.free(plain).items() if free)
        for model in ('penumbraff', 'chavosxs'):
            with self.subTest(model=model):
                native = model == 'penumbraff'
                add = {'model': fl.hexid(g.J(model)), 'spot': spot, 'record': 'donor'}
                if native:
                    add['mods'] = {FX: fl.hexid(PINK)}
                before = g.apply(plain, {'experimental': True, 'add': [add]})[0]
                swap = {'put': [fl.hexid(COAL)], 'drop': [fl.hexid(PINK)]}
                out = g.apply(plain, {'experimental': True, 'add': [dict(add, mmswap=swap)]})[0]
                st, rows = read(out)
                parked = merge(before, [COAL], [PINK], read(before)[0]['key'])
                self.assertCountEqual(rows, read(parked)[1])
                self.assertEqual(st['words'], read(parked)[0]['words'])
                self.assertEqual([i for k, i in rows if k == mount(model)], [shop.ITEM[COAL]] if native else [])
                self.assert_crc(out)

    def test_borrowing_cannot_write_or_clear_aircraft_and_military_trackers(self):
        for word in g.CALLED_TRACKER_WORDS:
            with self.subTest(word=word):
                with self.assertRaises(fl.FeatureError) as raised:
                    merge(car('chavosxs'), [word])
                self.assertEqual(str(raised.exception), 'mod_tracker')
                b = car('chavosxs', [word])
                self.assertEqual(merge(b, drop=[word]), b)


@unittest.skipUnless(shutil.which('node'), 'requires Node')
class MergeControls(unittest.TestCase):
    def test_merge_lists_and_staged_words_in_both_viewers(self):
        app = (Path(__file__).resolve().parents[1] / 'ui' / 'app.js').read_text('utf-8')

        def take(start, end):
            i = app.index('  ' + start)
            return app[i:app.index('  ' + end, i)]

        code = (take('const joaat =', '// a mods set')
                + take('function stClearCategory(', '// Check both directions.')
                + take('function stMgLists(', 'function stMergeHq(')
                + take('function stMgPick(', '// what is on this car from other cars')
                + take('function stMgPickHq(', "// EXPCODES' FORK: FULL CARBON")
                + take('function mmFlat(', "// EXPCODES' FORK: an added car"))
        code += 'const protectedParts = ' + json.dumps(sorted(map(fl.hexid, g.PARTSWAP_NEVER))) + ';\n'
        subprocess.run(['node'], input=code + """
const assert = require('node:assert/strict');
const S = {garage:{f:{mods:{exhaustEffects:['23546542','8c94ad51','1b921e98']}}}};
const s = {file:'f'}, from = '5255a737', ST = {mgFrom:from}, empty = {put:[],drop:[]};
const FX = 'exhaust_vfx', id = stMgId(FX), coal = '23546542', red = '8c94ad51', pink = '1b921e98';
const car = {kind:'car', model:'d3be5f0c', v:{mods:{words:[red],slots:{[FX]:{part:red}}}}};
const added = {kind:'add', model:car.model, build:{words:[red],slots:{[FX]:[red]}}};
let store = {}, picks = {};
const kit = '00718114', otherKit = '2ece664e', engine = '73070847', wearList = 'b4db8520';
S.garage.f.mods.engineWear = {presets:[kit,otherKit],states:[engine]};
const stSay = () => {}, ERR = {save_mod_slot_locked:'locked'}, T = text => text;
// A model used to draw a saved word is not proof of its donor.
const esc = s => s.replaceAll('&','&amp;');
const GE_REAR_NONE = 'ef849027', rear = '758f0146', rear2 = '24de9186', pmOwnWords = () => new Set();
const stLightKind = w => [rear,rear2].includes(w.toString(16).padStart(8,'0')) ? 'lr' : null;
let refuse = false;
const stLightPick = (s,c,k,w,keep) => {assert.deepEqual([k,w,keep],['lr',null,true]);return !refuse;};
const recorded = {[coal]:from}, renderOnly = '7b4a1f55';
const label = h => { assert.equal(h,from); return 'Sandking & XT'; };
assert.equal(stMgSavedFrom(undefined,coal,renderOnly,label),'');
assert.equal(stMgSavedFrom(recorded,red,renderOnly,label),'');
assert.equal(stMgSavedFrom(recorded,coal,renderOnly,label),'');
assert.equal(stMgSavedFrom(recorded,coal,from,label),'from <span data-no-i18n>Sandking &amp; XT</span> · ');
const pmStore = () => store, pmDropEmpty = () => {}, pmGarage = () => ({}), geSource = () => ({});
const gaBuild = c => c.build, gePicks = () => picks, pmWrites = () => true, gaTidy = () => {};
const stRecWords = c => c.v?.mods.words || c.build.words, stCarData = () => ({o:{}});
const stWordSlot = () => new Map([['754630e6',FX], ['31790edf','badges_sticker'],
                                  ['b1887520','badges_sticker'], ['5f178d8a','bb36e0ee']]);
const STS = {state:'idle'}, MMHQ = {data:{}};
const stFitKind = () => false, stFitClash = () => [], stFitClashHq = () => [];
const stMgKey = (m,k) => 'mg:' + k, stChModel = () => null;
const pick = (c,hq,k,w) => hq ? stMgPickHq(s,c,stMgId(k),parseInt(w,16)) : stMgPick(s,c,from,k,w);
assert.equal(id,ST_MG_EXHAUST);
assert.deepEqual([...PM_NEVER].sort(),protectedParts);
const native = [{c:{id,label:'Native'},id,opts:[7,8]},{c:{id,label:'Alias'},id,opts:[8,9]}];
const donor = {o:{[FX]:['00000008',coal],spoiler:['00000007']}};
const cats = stMgLists(native,donor);
assert.equal(cats.length,2);
assert.deepEqual(cats[0].opts,[7,8,9,0x23546542]);
assert.deepEqual([...cats[0].extra],[0x23546542]);
assert.deepEqual(cats[1].opts,[7]); // same word in a separate category
assert.deepEqual(native[0].opts,[7,8]);
assert.equal(stMgLists([],donor).length,2);
assert.equal(stMgLists(native,null).length,1);
for (const hq of [true,false]) {
  for (const c of [car,added]) {
    store = {}; picks = {[FX]:pink,unrelated:'10ffaacc'};
    pick(c,hq,FX,coal);
    assert.deepEqual(mmFlat(store),{put:[coal],drop:[red]});
    assert.deepEqual(picks,{unrelated:'10ffaacc'});
    pick(c,hq,FX,coal);
    assert.deepEqual(mmFlat(store),empty);
    pick(c,hq,FX,coal);
    pick(c,!hq,FX,pink);
    assert.deepEqual(mmFlat(store),{put:[pink],drop:[red]});
  }
  store = {};
  for (const c of [{kind:'car',v:{mods:{words:[engine],slots:{}}}},
                   {kind:'add',build:{words:[engine],slots:{}}}]) {
    store = {unrelated:{put:[pink]}};
    pick(c,hq,wearList,kit);
    assert.deepEqual(mmFlat(store),{put:[pink],drop:[]});
    store = {prior:{drop:[engine]}};
    pick(c,hq,wearList,kit);
    assert.deepEqual(mmFlat(store),{put:[kit],drop:[engine]});
    pick(c,hq,wearList,kit);
    assert.deepEqual(mmFlat(store),{put:[],drop:[engine]});
  }
  const fitted = {kind:'car',v:{mods:{words:[kit],slots:{}}}};
  store = {};
  pick(fitted,hq,wearList,otherKit);
  assert.deepEqual(mmFlat(store),empty);
  pick(fitted,hq,wearList,kit);
  assert.deepEqual(mmFlat(store),{put:[kit],drop:[]});
  const free = {kind:'car',v:{mods:{words:[],slots:{}}}};
  store = {};
  pick(free,hq,wearList,kit);
  pick(free,!hq,wearList,otherKit);
  assert.deepEqual(mmFlat(store),{put:[otherKit],drop:[]});
  store = {};
  // A click in the other viewer must toggle the same pending merge, even
  // if the recipient has no matching shop slot. Keep previous saved stacks.
  const sticker = 'badges_sticker', a = '31790edf', b = 'b1887520';
  for (const [slot,word] of [[FX,coal],[sticker,a],['794fffd3',b]]) {
    store = {};
    pick(free,hq,slot,word);
    assert.deepEqual(mmFlat(store),{put:[word],drop:[]});
    pick(free,!hq,slot,word);
    assert.deepEqual(mmFlat(store),empty);
  }
  store = {existing:{saved:true,mg:true,slot:sticker,part:red,put:[red,pink]}};
  pick(free,hq,sticker,a);
  pick(free,!hq,sticker,b);
  assert.deepEqual(mmFlat(store),{put:[red,pink,b],drop:[]});
  pick(free,hq,sticker,a);
  assert.deepEqual(mmFlat(store),{put:[red,pink,a],drop:[]});
  // A part can appear in more than one list. A different list isn't a second click.
  store = {};
  pick(free,hq,sticker,a);
  pick(free,!hq,'other_list',a);
  assert.equal(Object.keys(store).length,2);
  pick(free,hq,'other_list',a);
  assert.equal(Object.keys(store).length,1);
  assert.deepEqual(mmFlat(store),{put:[a],drop:[]});
  store = {};
  // gaMerge and gaMmIn restore just a clean put/drop payload, with no donor.
  // A new explicit selection must take precedence, without editing that original.
  const prior = (put,drop=[],rows=[]) => ({clean:true,saved:true,from:'',put,drop,rows});
  // A restored Merge draft has no donor. Tail light tint → None must
  // clear just its tint without writing the menu's placeholder as a part.
  const tail = 'light_tint_rear', previous = prior([rear,a],['02222222']);
  for (const c of [free,added]) {
    const saved = JSON.stringify(previous);
    store = {saved:previous};
    refuse = true; pick(c,hq,tail,GE_REAR_NONE); refuse = false;
    assert.deepEqual(mmFlat(store),{put:[rear,a],drop:['02222222']});
    pick(c,hq,tail,GE_REAR_NONE);
    assert.deepEqual(mmFlat(store),{put:[a],drop:['02222222']});
    assert.equal(JSON.stringify(previous),saved);
    // Removing the new override restores the original draft for Undo.
    delete store['mg:lt:lr'];
    assert.deepEqual(mmFlat(store),{put:[rear,a],drop:['02222222']});
    for (const base of [prior([rear,rear2]),prior([rear],[],[{slot:tail,item:'12345678'}])]) {
      store = {saved:base};const before = mmFlat(store);
      pick(c,hq,tail,GE_REAR_NONE);
      assert.deepEqual(mmFlat(store),before);
    }
  }
  for (const [c,sl,first,next] of [[free,FX,coal,red],[added,FX,red,coal],
                               [free,sticker,a,b],[car,FX,pink,coal]]) {
    const source = prior([first,'01111111'],['02222222'],[{slot:'engine',item:'e0111111'}]);
    const snapshot = JSON.stringify(source);
    store = {saved:source};
    const original = mmFlat(store);
    pick(c,hq,sl,next);
    const changed = mmFlat(store);
    assert.deepEqual(changed.put,['01111111',next]);
    assert(changed.drop.includes('02222222'));
    assert.deepEqual(changed.rows,source.rows);
    assert.equal(JSON.stringify(source),snapshot);
    const active = Object.values(store).find(x=>x.mg);
    active.hidden=true; assert.deepEqual(mmFlat(store),original); delete active.hidden;
    pick(c,!hq,sl,next);
    assert.deepEqual(mmFlat(store),original);
  }
  store = {saved:prior([red,pink])};
  pick(free,hq,FX,coal);
  assert.deepEqual(mmFlat(store),{put:[red,pink,coal],drop:[]});
  store = {saved:prior(['5f178d8a'])};
  pick(free,hq,'bb36e0ee','70000001');
  assert.deepEqual(mmFlat(store).put,['5f178d8a','70000001']);
  store = {saved:prior([a],[],[{slot:sticker,item:'12345678'}])};
  pick(free,hq,sticker,b);
  assert.deepEqual(mmFlat(store).put,[a,b]);
  store = {saved:prior(['11000011'])};
  pick(free,hq,sticker,b);
  assert.deepEqual(mmFlat(store).put,['11000011',b]);
  // Use only an agreed list for an HQ-only word. Don't use an old index
  // after the library has been removed, or choose between conflicting lists.
  const cargo = 'd450d996', first = '3105cf60', second = '233595d7';
  const restored = () => {
    store = {saved:prior([first])};
    pick(free,hq,cargo,second);
    return mmFlat(store).put;
  };
  Object.assign(STS,{state:'ok',cats:[{id:stMgId(cargo)}],words:[{w:parseInt(first,16),c:0}]});
  assert.deepEqual(restored(),[second]);
  STS.state='idle'; STS.byWord=null;
  assert.deepEqual(restored(),[first,second]);
  MMHQ.data.old={optCat:new Map([[parseInt(first,16),stMgId(cargo)]])};
  assert.deepEqual(restored(),[second]);
  MMHQ.data.other={optCat:new Map([[parseInt(first,16),stMgId(sticker)]])};
  assert.deepEqual(restored(),[first,second]);
  MMHQ.data={};
  store = {};
  const borrowed = {kind:'car',v:{mods:{words:[pink],slots:{}}}};
  pick(borrowed,hq,FX,coal);
  assert.deepEqual(mmFlat(store),{put:[coal],drop:[pink]});
  borrowed.v.mods.words.push(red);
  store = {}; pick(borrowed,hq,FX,coal);
  assert.deepEqual(mmFlat(store),{put:[coal],drop:[]});
  // Loaded donor metadata must not turn a saved stack into a single
  // foreign pick just because one of its members was clicked again.
  MMHQ.data.source={optCat:new Map([[parseInt(red,16),id],[parseInt(pink,16),id],
    [parseInt(a,16),stMgId(sticker)],[parseInt(b,16),stMgId(sticker)]])};
  for (const [sl,a1,b1] of [[FX,pink,red],[sticker,a,b]]) {
    for (const [first,second] of [[a1,b1],[b1,a1]]) {
      const both = {kind:'car',v:{mods:{words:[first,second],slots:{}}}};
      store = {}; pick(both,hq,sl,first);
      assert.deepEqual(mmFlat(store),{put:[first],drop:[]});
      pick(both,!hq,sl,first);
      assert.deepEqual(mmFlat(store),empty);
      const locked = {kind:'car',v:{mods:{words:[first],slots:{[sl]:{locked:true}}}}};
      store = {}; pick(locked,hq,sl,second);
      assert.deepEqual(mmFlat(store).drop,[]);
    }
  }
  MMHQ.data={};
  store = {}; pick({kind:'car',v:{mods:{words:[red],slots:{transmission:{part:red}}}}},hq,'transmission',pink);
  assert.deepEqual(mmFlat(store),{put:[pink],drop:[red]});
  store = {};
  for (const w of protectedParts) pick(car,hq,FX,w);
  assert.deepEqual(mmFlat(store),empty);
}
""", text=True, timeout=30, check=True)


if __name__ == '__main__':
    unittest.main()

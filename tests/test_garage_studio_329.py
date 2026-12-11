# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Synthetic save-write regression coverage for expcodes' Car Studio PR #329.

These check structural preservation and refusal boundaries, not in-game rendering.
No personal save or external model pack is used.
"""
import copy
import pathlib
import sys
import unittest
import zlib
from unittest import mock
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import synth
import featurelib as fl
import garage as g
import test_garage_addcar_157 as ta
import test_garage_remove as tr
import test_garage_upgrades as tu
from test_garage_mergecars_156 import donor_part

KEY = '00002003'
TULIP = fl.hexid(g.J('tulip'))


def vehicle(b, key=KEY):
    return next(c for c in g.read(b)['vehicles'] if c['key'] == key)


def records(b):
    return fl.payload(fl.Save(b).text(g.SEC_VEH), g.SEC_VEH)[g.K_RECORDS]


def personal(**extra):
    spec = dict(model='ganado', storage='personal', key=int(KEY, 16), serial=0x90003)
    spec.update(extra)
    return tr._make_phone_save([spec], tracked_serials=[0x90003])


def swap(b, key=KEY):
    part = donor_part(int(vehicle(b, key)['model'], 16))
    return {'mmSwaps': [{'key': key, 'put': [part], 'drop': ['11111111']}]}, part


def rewrite(b, section, transform):
    s = fl.Save(b)
    obj = fl.payload(s.text(section), section)
    transform(obj)
    s.set_text(section, synth.code_section(section, obj))
    return s.build()


class PersonalMods(unittest.TestCase):
    def test_only_selected_record_changes_and_reapply_is_noop(self):
        b = personal()
        before = vehicle(b)
        self.assertTrue(before['modEdit'])
        self.assertFalse(before['plateEdit'])
        self.assertFalse(before['moveEdit'])
        request, part = swap(b)
        out, log = g.apply(b, request)
        after = vehicle(out)
        self.assertIn(part, after['mods']['words'])
        self.assertNotIn('11111111', after['mods']['words'])
        self.assertEqual(after['plate'], before['plate'])
        self.assertFalse(after['plateEdit'])
        self.assertFalse(after['moveEdit'])
        self.assertTrue(log[0]['experimental'])
        self.assertFalse(log[0]['tested'])
        self.assertEqual(g.apply(out, request), (out, []))
        a, c = tr.sections(b), tr.sections(out)
        self.assertEqual({h for h in a if a[h] != c[h]}, {g.SEC_VEH})
        old = {r[g.K_REC_ID]: r for r in records(b)}
        for r in records(out):
            if r[g.K_REC_ID] != int(KEY, 16):
                self.assertEqual(r, old[r[g.K_REC_ID]])
        raw = g._record_raw(next(r for r in records(out) if r[g.K_REC_ID] == int(KEY, 16)))
        rec = next(r for r in records(out) if r[g.K_REC_ID] == int(KEY, 16))
        self.assertEqual(rec[g.K_REC_CRC] & g.M32, zlib.crc32(raw) & g.M32)

    def assert_guarded(self, b):
        self.assertFalse(vehicle(b)['modEdit'])
        part = donor_part(g.J('ganado'))
        with self.assertRaises(fl.FeatureError):
            g.apply(b, {'mmSwaps': [{'key': KEY, 'put': [part]}]})

    def test_nonpersonal_missing_and_mismatched_records_remain_guarded(self):
        for attrs in ({'storage': 'pool'}, {'missing_record': True}, {'rec_model': 'tulip'}):
            with self.subTest(attrs=attrs):
                self.assert_guarded(personal(**attrs))

    def test_impounded_personal_car_remains_guarded(self):
        self.assert_guarded(ta.set_cols(personal(), 1, impound=g.J('test_impound')))

    def test_duplicate_record_remains_guarded(self):
        b = rewrite(personal(), g.SEC_VEH, lambda p: p[g.K_RECORDS].append(copy.deepcopy(p[g.K_RECORDS][-1])))
        self.assert_guarded(b)

    def test_shared_vehicle_key_remains_guarded(self):
        b = tr._make_phone_save([
            dict(model='ganado', storage='personal', key=int(KEY, 16)),
            dict(model='ganado', storage='pool', key=int(KEY, 16), missing_record=True)])
        self.assert_guarded(b)


class AddWithStudio(unittest.TestCase):
    def setUp(self):
        self.base = ta.with_compendium(tu._make_garage_save([]))
        self.spot = next(k for k, free in ta.free(self.base).items() if free)
        self.part = donor_part(g.J('tulip'))

    def choice(self, **extra):
        add = dict(model=TULIP, spot=self.spot, mmswap={'put': [self.part]})
        add.update(extra)
        return {'add': [add], 'experimental': True}

    def test_added_car_carries_studio_words_and_valid_crc(self):
        choice = self.choice()
        out, log = g.apply(self.base, choice)
        self.assertTrue(log)
        added = g.read(out)['vehicles']
        self.assertEqual(len(added), 1)
        self.assertEqual(added[0]['model'], TULIP)
        self.assertIn(self.part, added[0]['mods']['words'])
        self.assertFalse(set(added[0]['mods']['words']) & {fl.hexid(w) for w in g.TRACKER_WORDS})
        self.assertEqual(g.apply(out, choice), (out, []))
        r = records(out)[0]
        raw = g._record_raw(r)
        self.assertEqual(r[g.K_REC_CRC] & g.M32, zlib.crc32(raw) & g.M32)
        a, c = tr.sections(self.base), tr.sections(out)
        # Normal add also updates compendium/statistics; Studio must add no further section writes.
        plain, _ = g.apply(self.base, {'add': [{'model': TULIP, 'spot': self.spot}]})
        normal = tr.sections(plain)
        self.assertEqual({h for h in a if a[h] != c[h]}, {h for h in a if a[h] != normal[h]})
        self.assertEqual({h for h in c if c[h] != normal[h]}, {g.SEC_VEH})

    def test_performance_rows_replace_each_slot_once(self):
        # Synthetic items exercise row replacement; they make no claim of game support.
        rows = [{'slot': 'engine', 'item': '11112222'}, {'slot': 'brakediscs', 'item': '33334444'}]
        factory = g._vehicle_child_rows
        def with_factory_rows(mh, police, variant=None):
            return factory(mh, police, variant) + [(0x55556666, g.J('slotid_vmod_tulip_base_engine'), True),
                                                   (0x77778888, g.J('slotid_vmod_tulip_base_brakediscs'), False)]
        with mock.patch.object(g, '_vehicle_child_rows', side_effect=with_factory_rows):
            out, _ = g.apply(self.base, self.choice(mmswap={'put': [self.part], 'rows': rows}))
        v = g._view(fl.Save(out).text(g.SEC_INV))
        car = v['vehicles'][0]
        children = v['kids'].get(car['guid'], [])
        for row in rows:
            slot = g.J('slotid_vmod_tulip_base_' + row['slot'])
            matching = [r for r in children if r['slot'] == slot]
            self.assertEqual([r['item'] for r in matching], [int(row['item'], 16)])
            self.assertEqual(matching[0]['eq'], row['slot'] == 'engine')
        # Unrelated factory rows are identical to the normal addition, independent of GUID allocation.
        plain, _ = g.apply(self.base, {'add': [{'model': TULIP, 'spot': self.spot}]})
        pv = g._view(fl.Save(plain).text(g.SEC_INV))
        slots = {g.J('slotid_vmod_tulip_base_' + r['slot']) for r in rows}
        norm = lambda kids: sorted((r['slot'], r['item'], r['eq']) for r in kids if r['slot'] not in slots)
        self.assertEqual(norm(children), norm(pv['kids'].get(pv['vehicles'][0]['guid'], [])))

    def test_swap_cap_is_larger_only_for_add(self):
        large = {'put': [self.part] * 401}
        g._choice(self.choice(mmswap=large))
        with self.assertRaisesRegex(fl.FeatureError, '^bad_request$'):
            g._choice({'mmSwaps': [{'key': KEY, **large}]})
        with self.assertRaisesRegex(fl.FeatureError, '^bad_request$'):
            g._choice(self.choice(mmswap={'put': [self.part] * 40001}))

    def test_recordless_and_standout_combinations_are_refused(self):
        for attrs in ({'record': 'none'}, {'standout': True}):
            with self.subTest(attrs=attrs), self.assertRaises(fl.FeatureError):
                g._choice(self.choice(**attrs))

    def test_tracker_words_and_items_are_refused_for_add(self):
        for guarded in (g.TRACKER_WORDS, g.TRACKER_ITEMS, g.OMITTED_PARTS):
            for word in list(guarded)[:1]:
                with self.subTest(word=fl.hexid(word)), self.assertRaisesRegex(fl.FeatureError, '^mod_tracker$'):
                    g._choice(self.choice(mmswap={'put': [fl.hexid(word)]}))
        item = fl.hexid(next(iter(g.TRACKER_ITEMS)))
        with self.assertRaisesRegex(fl.FeatureError, '^mod_unknown_part$'):
            g._choice(self.choice(mmswap={'rows': [{'slot': 'engine', 'item': item}]}))

    def test_invalid_performance_row_shapes_are_refused(self):
        for rows in ([{'slot': 'registration', 'item': '11112222'}],
                     [{'slot': 'engine', 'item': '11112222'}] * 2,
                     [{'slot': 'engine', 'item': '00000000'}],
                     [{'slot': 'engine', 'item': '11112222', 'extra': True}]):
            with self.subTest(rows=rows), self.assertRaises(fl.FeatureError):
                g._choice(self.choice(mmswap={'rows': rows}))


if __name__ == '__main__':
    unittest.main()

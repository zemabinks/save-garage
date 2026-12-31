"""Carbonizzare shared and per-axle rim order (zemabinks/save-garage #13).

lameche33 compared AXL 001–004 on PS5 Pro. These are synthetic records.
"""
import unittest
import zlib

import synth  # noqa: F401 - set up the engine import path
import garage
import garagefit
from test_garage_merge_ownership import KEEP, car, merge, read, records

SHARED = 0x30f7ca29
FRONT, REAR = 0x725a556f, 0x6c06efd4
OLD_FRONT, OLD_REAR, OLD_SHARED = 0x752c0dfc, 0xe611c63c, 0xe37716cd
MODEL = 0x7b8ab45f


class RimOrder(unittest.TestCase):
    def swap(self, parts, put, drop):
        return garage._swap_changes(dict(model=MODEL, words=parts, slots={}), dict(put=put, drop=drop))[0]

    def test_carbonizzare_axl_pairs_round_trip(self):
        for old, new in ((OLD_FRONT, FRONT), (OLD_REAR, REAR)):
            with self.subTest(axle=hex(new)):
                parts = [0x10000000 + i for i in range(160)]
                parts[41], parts[152] = old, SHARED  # fixture adds one leading word
                source = car('carbonizzare', parts)
                expected = read(source)[0]['words'][:]
                self.assertEqual((expected[42], expected[153]), (old, SHARED))
                expected[42], expected[153] = SHARED, new
                edited = merge(source, [new], [old])
                st, rows = read(edited)
                self.assertEqual(st['words'], expected)
                self.assertEqual(rows, [KEEP])
                self.assertEqual(merge(edited, [new]), edited)
                for record in records(edited):
                    self.assertEqual(zlib.crc32(garage._record_raw(record)), record[garage.K_REC_CRC] & garage.M32)

    def test_mod_shop_shared_edit_keeps_other_positions_and_purchase(self):
        state = dict(words=[REAR, 2, OLD_SHARED, 3, FRONT],
                     slots={'wheel_rim_size': dict(locked=False, word=OLD_SHARED, rows=[], slot=1)})
        result = garage._mod_changes(state, {'wheel_rim_size': (SHARED, 0)})
        self.assertEqual(result, ([SHARED, 2, REAR, 3, FRONT], [], [], [('wheel_rim_size', OLD_SHARED, SHARED)]))

    def test_new_build_preserves_front_rear_order(self):
        before = [1, FRONT, 2, OLD_REAR, 3, SHARED, 4]
        build = dict(kind='stock', parts=before, bytes=4 * len(before))
        out, rows = garage._swap_for_build(MODEL, build, dict(put=[REAR], drop=[OLD_REAR]))
        self.assertEqual(garage._build_words(out), [1, SHARED, 2, FRONT, 3, REAR, 4])
        self.assertEqual(out['bytes'], build['bytes'])
        self.assertEqual(rows, [])

    def test_unrelated_swap_and_shop_leave_order_alone(self):
        words = [FRONT, REAR, SHARED, 1]
        expect = [FRONT, REAR, SHARED, 2]
        self.assertEqual(self.swap(words, [2], [1]), expect)
        state = dict(words=words, slots={'spoiler': dict(locked=False, word=1, rows=[], slot=5)})
        self.assertEqual(garage._mod_changes(state, {'spoiler': (2, 0)})[0], expect)
        self.assertEqual(self.swap(words, [], [OLD_REAR]), words)

    def test_both_input_orders_and_repeated_values(self):
        for selected in ([SHARED, FRONT], [FRONT, SHARED]):
            self.assertEqual(self.swap([42], selected, []), [42, SHARED, FRONT])
        before = [REAR, 1, SHARED, FRONT, OLD_SHARED, FRONT, OLD_REAR]
        self.assertEqual(self.swap(before, [], [OLD_REAR]), [SHARED, 1, OLD_SHARED, REAR, FRONT, FRONT])

    def test_one_family_and_removing_final_override(self):
        self.assertEqual(self.swap([FRONT, OLD_REAR], [REAR], [OLD_REAR]), [FRONT, REAR])
        self.assertEqual(self.swap([FRONT, 1, SHARED], [], [FRONT]), [1, SHARED])

    def test_all_catalogued_rim_sizes(self):
        shared = garagefit.WORDS[0x39d5e253]
        axle = garagefit.WORDS[0xc603838c] | garagefit.WORDS[0x8cbb1281]
        self.assertTrue(shared.isdisjoint(axle))
        for word in shared:
            self.assertEqual(self.swap([REAR, 1], [word], []), [word, 1, REAR])
        for word in axle:
            self.assertEqual(self.swap([2, SHARED], [word], [2]), [SHARED, word])

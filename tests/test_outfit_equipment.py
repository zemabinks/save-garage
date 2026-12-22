"""Read-only ScriptOutfits observations. These rows do not establish trunk assignments."""
import json
import unittest

import synth
import featurelib as fl
import outfits


def row(owner, category, item):
    return {'$0x3e226822': owner, '$0x91e5dfe8': category, '$0x063fa3f2': item}


def section(rows, wrapper='$0x24d043f2'):
    return json.dumps({wrapper: {'$0xe20d2759': {'$0x45a134ec': {'$0x49c1a68a': rows}}}},
                      separators=(',', ':')).encode()


class EquipmentRead(unittest.TestCase):
    def read(self, section_bytes):
        blob = synth.container([(0xe20d2759, section_bytes)] if section_bytes is not None else [(1, b'{}')])
        save = fl.Save(blob)
        # JSAV rebuilding can add a padding block. Compare before and after the read on identical input.
        before = save.build()
        view = outfits.equipment_slots(save)
        self.assertEqual(save.orig, blob)
        self.assertEqual(save.build(), before)
        if section_bytes is not None:
            self.assertEqual(save.text(0xe20d2759), section_bytes)
        return view

    def test_inventory_owners_signed_fields_empty_rows_and_unknown_categories(self):
        rows = [row(0xc0000002, 0x851ebbd3 - 2**32, 0),
                row(0xc0000003, 0x04d4c7f4, -1),
                row(0xc0000002, 0x851ebbd3, 35),
                row(0xc0000003, 0x857a36bb, 9),
                row(0x072b3ff4, 0x851ebbd3, 1)]
        got = self.read(section(rows))
        self.assertEqual(got['lucia'], [{'group': 'hats', 'number': 1, 'item': None},
                                        {'group': 'hats', 'number': 2, 'item': '00000023'}])
        self.assertEqual(got['jason'], [{'group': 'masks', 'number': 1, 'item': 'ffffffff'}])
        self.assertEqual(got['unclassified'], 2)

    def test_absence_ambiguity_and_partial_rows_are_not_an_empty_wheel(self):
        valid = row(0xc0000002, 0x3d13303b, 45)
        for raw in (None, b'{}', section([]), section([valid], fl.CODE), section([valid, {}]),
                    section([valid]).replace(b'"$0x063fa3f2":', b'"$0x063fa3f2":1,"$0x063fa3f2":'),
                    section([valid] * 4), section([valid, row(0xc0000002, 0x3d13303b, True)]),
                    section([valid, row(0xc0000003, 0x3d13303b, 2**32)])):
            with self.subTest(raw=raw):
                self.assertIsNone(self.read(raw))

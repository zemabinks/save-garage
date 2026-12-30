# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""buckMeEarly (Money tab, Experimental, GitHub #774): BuckMe and RydeMe before the Buck Me mission. The save gets what
the mission gives and nothing else in it changes; any other save is refused. Made-up saves only."""
import json
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import synth  # noqa: E402
import buckmeearly as B  # noqa: E402
import featurelib as fl  # noqa: E402
import guns  # noqa: E402
import money as M  # noqa: E402
import savedit  # noqa: E402
import socialposts as SP  # noqa: E402
import storyfixes as F  # noqa: E402
import test_givetools as G  # noqa: E402
import test_storyfixes as base  # noqa: E402
import weaponunlocks as wu  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]
BANK_ROOT = 0x48c58e62                             # the inventory's top row, which the bank accounts hang on; not the character
STEPS = (B.STEP,) + B.STILL_OPEN
OTHER_BLOCK, OTHER_TAG = 0xbc48fc28, 0x874dbb42


def tags(ids):
    rows = ','.join('{"$0x964561c1":{"$data":"0x%08x"},"$0xc4a17a2d":0,"$0x75ccd129":0}' % t for t in ids)
    return ('{"$0x7a47cb05":{"$0x8496351d":{"$0x87fcfc4b":[%s]}}}' % rows).encode()


def script(sec, inner):
    return ('{"$0x24d043f2":{"$0x%08x":{"$0x45a134ec":%s}}}' % (sec, inner)).encode()


def blocks(ids):
    return script(B.SEC_BLOCK, '{"$0x8bd0696d":[%s],"$0x4ffaec8e":[]}' % ','.join('{"$0xe30a73b2":{"$data":"0x%08x"},"$0x7b3860a4":1}' % i for i in ids))


def phones(jason, lucia):
    return script(B.SEC_PHONE, '{"$0x30aa3b16":[%s]}' % ','.join('{"$0xdba48883":{"$data":"0x%08x"},"$0x13964c2c":%d,"$0x11b4931e":26}' % x
                                                               for x in ((B.PHONES[0], jason), (B.PHONES[1], lucia), (0x5b6951b4, 0))))


def stats():
    """The money stats, all at 0, as a save has them before there is a bank account."""
    ids = sorted(M.money_bases([]).values())
    col = lambda v: {'$type': 'int_array', '$data': v}  # noqa: E731
    group = {'$0x92f37a48': col(ids), '$0x46be9d78': col([1] * len(ids)), '$0x4d20ff5b': col([0] * len(ids)), '$0x450ce2f0': col([0] * len(ids))}
    return json.dumps({'$0x7a47cb05': {'$0x0635cbd9': {'$0x97232209': group}}}, separators=(',', ':')).encode()


def save(records=(), extra_tags=(), ch=1, steps=STEPS, blocked=B.BLOCKED + (OTHER_BLOCK,), apps=(512, 0), locked=0, off=B.TAGS_OFF):
    s = fl.Save(G.tool_save())
    t = s.text(M.SEC_INV)
    guid = next(r['guid'] for r in guns._view(guns._inventories(t)[1][0], 'lucia')['rows'] if r['item'] == BANK_ROOT)
    batch = M.RowBatch(t, 0)
    for a in (B.CHECKING, B.SAVINGS):
        batch.add_row(batch.parent_index(guid), a, M.BANKS_SLOT, 1)
    t = batch.flush()
    secs = []
    for e, old in zip(s.ents, s.secs):
        if e[0] == G.C:
            old = G.unlock_section(G.C, 2, [(x, 0) for x in B.UNLOCKS] + [(B.SILVER_UNLOCK[0], locked), (0x22222222, 3)])
        secs.append((e[0], t if e[0] == M.SEC_INV else old))
    have = {e[0] for e in s.ents}
    new = [(SP.SEC_TAGS, tags([base.FLOW_CH[ch], 0x12345678, *off, OTHER_TAG, *extra_tags])),
           (SP.SEC_COMPLETION, base.completion_section([0x0aabbf63, *records])),
           (F.SEC, base.flow_section(base.BASE_CMDS + [(x, 1, 0) for x in steps], base.BASE_NODES)),
           (M.SEC_STAT, stats()), (B.SEC_BLOCK, blocks(blocked)), (B.SEC_PHONE, phones(*apps)), (0x12345678, b'{"left":"alone"}')]
    return synth.container([(h, dict(new).get(h, x)) for h, x in secs] + [x for x in new if x[0] not in have])


def early(b, tier='black'):
    return savedit.apply(b, {'buckMeEarly': {'experimental': True, 'tier': tier}, 'money': [], 'ammo': [], 'stats': []})


def bank_rows(b):
    v = guns._view(guns._inventories(fl.Save(b).text(M.SEC_INV))[1][0], 'lucia')
    item = {r['guid']: r['item'] for r in v['rows']}
    return [(r['item'], item.get(r['parent_guid']), r['slot']) for r in v['rows'] if r['list'] == 1]


class Read(unittest.TestCase):
    def test_offered_as_in_the_tested_save(self):
        self.assertEqual(B.read(save()), {'state': 'open', 'tiers': [{'tier': 'standard', 'max': 15000}, {'tier': 'silver', 'max': 100000},
                                                                    {'tier': 'gold', 'max': 500000}, {'tier': 'black', 'max': 2000000}]})

    def test_other_states(self):
        for b, want in [(save(extra_tags=[B.CALL]), 'soon'), (save(records=[B.MISSION]), 'has'), (save(extra_tags=[B.DONE_TAG]), 'has'),
                        (save(extra_tags=[B.TAGS_ON[0]]), 'has'), (save(ch=2), 'other'), (save(steps=STEPS[1:]), 'other'),
                        (save(steps=STEPS[:2]), 'other'), (save(blocked=B.BLOCKED), 'other'), (save(blocked=B.BLOCKED[1:] + (OTHER_BLOCK,)), 'other'),
                        (save(apps=(513, 0)), 'other'), (save(locked=11), 'other'), (save(off=B.TAGS_OFF[:1]), 'other')]:
            with self.subTest(want=want):
                self.assertEqual(B.read(b), {'state': want, 'tiers': []})
                with self.assertRaises(fl.FeatureError) as e:
                    B.apply(b, {'experimental': True, 'tier': 'black'})
                self.assertEqual((str(e.exception), e.exception.detail), ('fix_not_applicable', want))

    def test_a_save_without_the_parts(self):
        self.assertIsNone(B.read(base.save()))


class Apply(unittest.TestCase):
    def test_what_the_mission_gives(self):
        b = save()
        out, log = early(b)
        self.assertEqual([x['to'] for x in log if x.get('step') == 'buckMeEarly'], ['$2,000,000 limit'])
        # the rows as every save after the mission has them: checking's boxes, the four accounts beside it, savings' box
        self.assertEqual(bank_rows(out)[len(bank_rows(b)):],
                         [(x, B.CHECKING, M.BOX_SLOT) for x in (0x26457c8e, 0x33894998, 0x00fc0216, 0xdb44180c)]
                         + [(x, BANK_ROOT, M.BANKS_SLOT) for x in (0x72151ac3, 0xb26ad4a1, 0xc69422b2)]
                         + [(0xcfefdcf1, B.SAVINGS, M.BOX_SLOT), (0xd16bd277, BANK_ROOT, M.BANKS_SLOT)])
        bank = [x for x in M.scan(out)['items'] if x['kind'] == 'bank']
        self.assertEqual([(x['tier'], x['max'], x['value']) for x in bank], [('black', 2000000, 0)])
        s = fl.Save(out)
        found, _ = wu._lists(s)
        self.assertEqual([found[x][2] for x in (0xac89b6e5, 0xeaf13728, 0x64b18256, 0x33894998, 0x22222222)], [6, 6, 6, 11, 3])
        for inv in guns._inventories(s.text(M.SEC_INV))[1][:2]:
            self.assertEqual(guns._award_ids(inv)[0], G.OTHER + [0x966fbee4])
        self.assertEqual(s.text(SP.SEC_TAGS), tags([base.FLOW_CH[1], 0x12345678, OTHER_TAG, 0xa33185e6, 0x4ff329d8]))
        self.assertEqual(s.text(B.SEC_BLOCK), blocks([OTHER_BLOCK]))
        self.assertEqual(s.text(B.SEC_PHONE), phones(2569, 2057))
        self.assertEqual(s.text(F.SEC), base.flow_section(base.BASE_CMDS + [(x, 1, 0) for x in B.STILL_OPEN], base.BASE_NODES + [B.STEP]))
        self.assertNotIn(B.MISSION, SP._records(s))                      # the game still plays the mission
        x = fl.Save(b)
        self.assertEqual({e[0] for e, p, q in zip(x.ents, x.secs, s.secs) if p != q},
                         {M.SEC_INV, SP.SEC_TAGS, B.SEC_BLOCK, B.SEC_PHONE, F.SEC, G.C})
        self.assertEqual(B.read(out)['state'], 'has')

    def test_the_lowest_limit_is_what_the_mission_gives(self):
        out, _ = early(save(), 'standard')
        bank = [x for x in M.scan(out)['items'] if x['kind'] == 'bank'][0]
        self.assertEqual((bank['tier'], bank['max'], [t['tier'] for t in bank['tiers']]), ('standard', 15000, ['silver', 'gold', 'black']))
        self.assertEqual(wu._lists(fl.Save(out))[0][0x33894998][2], 0)

    def test_the_choice(self):
        b = save()
        for bad in ({'tier': 'black'}, {'experimental': True}, {'experimental': True, 'tier': 'platinum'}, {'experimental': True, 'tier': 'gold', 'x': 1}, []):
            with self.subTest(bad=bad), self.assertRaises(fl.FeatureError):
                B.apply(b, bad)

    def test_the_page(self):
        import app
        want = {'experimental': True, 'tier': 'gold'}
        self.assertEqual(app.patch_edits({'buckMeEarly': want})['buckMeEarly'], want)
        with self.assertRaises(ValueError):
            app.patch_edits({'buckMeEarly': 'gold'})
        ui = (ROOT / 'ui' / 'app.js').read_text(encoding='utf-8')
        for part in ('d.buckMeEarly = a.buckMeEarly.tier', '{buckMeEarly: {experimental: true, tier: d.buckMeEarly}}', '(d.buckMeEarly ? 1 : 0)',
                     '!d.buckMeEarly &&', "'|bm' + e.buckMeEarly.tier", "buckMeEarly: 'Money'", 'data-act="buckme-early" data-tier='):
            self.assertIn(part, ui)


if __name__ == '__main__':
    unittest.main()

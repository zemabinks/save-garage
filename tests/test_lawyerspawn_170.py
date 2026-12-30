# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""1.70.0, GitHub #193 (jabi825, PS5): the reset alone didn't bring the Dumpster Lawyer back, because Cooldowns'
used spawn points (948aee30) still held his. Street encounters takes the three that are his out as well, only when the
save has records of him, and leaves the fourth one jabi825 removed (bcaa834b9feff546), which also shows up in saves
without him.

    PYTHONPATH=tests python3 -W ignore -m unittest tests/test_lawyerspawn_170.py
"""
import json
import pathlib
import sys
import unittest

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent), str(pathlib.Path(__file__).resolve().parents[1] / 'engine')]
import encounters as E  # noqa: E402
import featurelib as fl  # noqa: E402
import savedit  # noqa: E402
import test_encounters_193 as T  # noqa: E402

HIS = [0x03857c94ccabcd40, 0xf67392587b6511a8, 0x8786136c93fdf5c6]
SHARED = 0xbcaa834b9feff546
OTHERS = [16810947524643733538, 5, 0x7fffffffffffffff]
ALL = [OTHERS[0], HIS[1], SHARED, OTHERS[1], HIS[0], HIS[2], OTHERS[2]]
KEPT = [OTHERS[0], SHARED, OTHERS[1], OTHERS[2]]
LAWYER = [(T.CLERK, T.NEVER, 0, 1), (T.DUMP, T.NEVER, 0, 1), (T.DUMP, T.NEVER, 2, 2)]
FREE = [(T.CLERK, T.NEVER, 0, 1), (T.DUMP, 0, 0, 1), (T.DUMP, 95214, 2, 2)]
VR = [(0x8cb946ac, T.NEVER, 0, 1)]


def save(records=LAWYER, spawns=ALL):
    s = fl.Save(T.save(records))
    d = json.loads(s.text(E.SEC))
    body = d[fl.CODE][fl.key(E.SEC)]
    if spawns is None:
        del body['$0x948aee30']
    else:
        body['$0x948aee30'] = {'$content': 'int64_array', '$data': list(spawns)}
    s.set_text(E.SEC, json.dumps(d, separators=(',', ':')).encode())
    return s.build()


def body(b):
    return json.loads(fl.Save(b).text(E.SEC))[fl.CODE][fl.key(E.SEC)]


def lawyer(b):
    return next(f for f in E.read(b)['families'] if f['id'] == '3a4319f1')


class Engine(unittest.TestCase):
    def test_read_lists_his_and_only_his(self):
        f = lawyer(save())
        self.assertEqual((f['spawns'], f['canReset']), (['%016x' % x for x in HIS], True))
        self.assertEqual(next(x for x in E.read(save())['families'] if x['id'] == '8cb946ac')['spawns'], [])

    def test_the_reset_takes_his_out_and_nothing_else(self):
        b = save()
        out, log = E.apply(b, T.PICK)
        want = body(b)
        want[E.K_FC][E.K_EXPIRE]['$data'] = [T.NEVER, 0, 0]
        want['$0x948aee30']['$data'] = KEPT                               # the others in their order, the shared one too
        self.assertEqual(body(out), want)
        self.assertEqual([(x['label'], x['from'], x['to']) for x in log],
                         [('Street encounter reset: Dumpster Lawyer (experimental)', 2, 0),
                          ('Street encounter spawn points freed: Dumpster Lawyer (experimental)', 3, 0)])
        self.assertEqual(log[1]['spawns'], ['%016x' % x for x in HIS])
        s0, s1 = fl.Save(b), fl.Save(out)
        self.assertEqual([x for i, x in enumerate(s0.secs) if i != s0.index(E.SEC)],
                         [x for i, x in enumerate(s1.secs) if i != s1.index(E.SEC)])
        self.assertEqual((lawyer(out)['spawns'], lawyer(out)['canReset']), ([], False))
        self.assertEqual(E.apply(out, T.PICK), (out, []))

    def test_values_written_signed(self):
        signed = [x - (1 << 64) if x >> 63 else x for x in ALL]
        out, log = E.apply(save(spawns=signed), T.PICK)
        self.assertEqual(body(out)['$0x948aee30']['$data'], [x for x, u in zip(signed, ALL) if u not in HIS])
        self.assertEqual(len(log), 2)

    def test_a_save_reset_before_1_70(self):
        """No cooldown that never ends is left, only his places: still offered, and running cooldowns stay."""
        b = save(FREE)
        f = lawyer(b)
        self.assertEqual((f['never'], f['canReset'], len(f['spawns'])), (0, True, 3))
        out, log = E.apply(b, T.PICK)
        self.assertEqual(body(out)[E.K_FC], body(b)[E.K_FC])
        self.assertEqual(body(out)['$0x948aee30']['$data'], KEPT)
        self.assertEqual([x['label'] for x in log], ['Street encounter spawn points freed: Dumpster Lawyer (experimental)'])

    def test_left_alone(self):
        for b in (save([(T.CLERK, T.NEVER, 0, 1)]), save(VR)):             # he hasn't come up in this save
            self.assertEqual(lawyer(b)['spawns'], [])
            self.assertEqual(E.apply(b, T.PICK), (b, []))
        out, _ = E.apply(save(LAWYER + VR), {'experimental': True, 'families': ['8cb946ac']})
        self.assertEqual(body(out)['$0x948aee30']['$data'], ALL)          # only the VR guy picked

    def test_only_his_in_the_list_or_no_list(self):
        out, _ = E.apply(save(spawns=HIS), T.PICK)
        self.assertEqual(body(out)['$0x948aee30']['$data'], [])
        for sp in (None, [], KEPT):
            b = save(spawns=sp)
            out, log = E.apply(b, T.PICK)
            self.assertEqual(body(out).get('$0x948aee30'), body(b).get('$0x948aee30'))
            self.assertEqual(len(log), 1)

    def test_through_savedit(self):
        out, _ = savedit.apply(save(), {'completion': {'encounters': T.PICK}})
        self.assertEqual(body(out)['$0x948aee30']['$data'], KEPT)


class Page(unittest.TestCase):
    JS = (T.ROOT / 'ui' / 'app.js').read_text(encoding='utf-8')

    def test_wired(self):
        for s in ("f.never ? 'Reset the cooldowns that never end' : 'Free the places he appears at'",
                  'Places he appears at, marked as used: ${nf.format(held)}.', "'Street encounter spawn points freed: '",
                  'the player aimed at the dumpster by the old North Beach Bay hideout'):
            self.assertIn(s, self.JS)
        self.assertNotIn('Not known yet: whether his Dumpster K17 MCD comes again.', self.JS)


if __name__ == '__main__':
    unittest.main()

# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""1.70.0, GitHub #531: Vanessa's Growler under Missed events (experimental). A save past Chapter 3 that never solved
the laptop gets what the game writes when it is solved, in four sections, and nothing else in it changes. Any save whose
values aren't exactly those of the known state is left alone.

    PYTHONPATH=tests python3 -W ignore -m unittest tests/test_growlerkeypad_170.py
"""
import json
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import synth  # noqa: E402
import featurelib as fl  # noqa: E402
import savedit  # noqa: E402
import socialposts as S  # noqa: E402
import test_missables as M  # noqa: E402
import test_storyfixes as base  # noqa: E402

KEY = 'growlerKeypad'
OBJ, FLOW, KNOW, SCP, INV = 0x86572177, 0xd9851844, 0x3a4cbf5d, 0xc5c89169, 0xd3f59a5e
LAPTOP, STEP, KEYPAD, OTHER = 0x078b0066, 0x3a53e4f1, 0x4af76bca, 0x1ed7de6f
WAIT = (0xfaf4445a, 1, 0)
STEPS = [(0x936550b6, 1, 136), (0xa478223e, 1, 0), (0xfeff44d2, 1, 0), (0x6c2a84ce, 1, 0)]   # angelbanderasudg's list
BOOLS = ['0x6afe8e37', '0xb972dd43', '0xf005654d', '0x0322bdf1']
FACT = {'$key': '0xf2e585ac', '$0x2465df74': [{'$0xef3665c9': 1, '$0xb411fa7e': 3495461279}, {'$0xef3665c9': 1, '$0xb411fa7e': 120274932}]}
PICK = {KEY: True}
GARAGE = b'{"$0x7a47cb05":{"$0xd3f59a5e":{"x":%d}}}' % 0x03a8c82a


def dump(x):
    return json.dumps(x, separators=(',', ':')).encode()


def script(sec, payload):
    return dump({'$0x24d043f2': {fl.key(sec): {'$0x45a134ec': payload}}})


def ref(h):
    return {'$data': h if isinstance(h, str) else '0x%08x' % h}


def objectives(rows, active):
    return script(OBJ, {'$0xaf556d70': [{'$0xe30a73b2': ref(h), '$0xa7840733': t, '$0x4b621302': f, '$0x53261866': st} for h, t, f, st in rows],
                        '$0x94a3467d': [{'$0xe30a73b2': ref(h), '$0xbf79dde4': 0} for h in active]})


def know(keys):
    rows = [FACT if k == FACT['$key'] else {'$key': k, '$0x2465df74': [{'$0xef3665c9': 1, '$0xb411fa7e': 120274932}]} for k in keys]
    return synth.code_section(KNOW, {'$0x3521b964': 0, '$0x68a2234a': {'$0x11111111': 7, '$0x8f0ae8eb': rows}})


def scp(bools, ints):
    row = lambda k, v: {'$0x6098a50e': ref(k), '$0xf4e53011': v}  # noqa: E731
    return script(SCP, {'$0x0924889d': [row(*x) for x in ints], '$0x7e28a2a9': [row(*x) for x in bools], '$0x22222222': [1, 2]})


ROWS = [(OTHER, 500, 1024, 2), (STEP, 900, 0, 2), (LAPTOP, 900, 0, 2), (0x00000005, 77, 65, 3)]


def save(rows=ROWS, active=(LAPTOP, OTHER, STEP), cmds=(WAIT,), nodes=(), keys=('0x1129ba56', '0xdf228ef1', '0xf3ae99a9'),
         bools=(('0x6afe8e37', True), ('0x0c0c0c0c', False)), ints=(('0x556327a1', 4), ('0x49fc2352', 0x408)), ch=(5, 4),
         records=(0x0aabbf63,), inv=b'{"$0x7a47cb05":{"$0xd3f59a5e":{"x":12345}}}'):
    return synth.container([
        (S.SEC, M.social_with((M.COLLAB, 0), ())), (S.SEC_TAGS, base.tags_section(*ch)), (OBJ, objectives(rows, active)),
        (FLOW, base.flow_section(base.BASE_CMDS + list(cmds), base.BASE_NODES + list(nodes))), (KNOW, know(keys)),
        (SCP, scp(bools, ints)), (S.SEC_COMPLETION, base.completion_section(records)), (INV, inv)])


MISSED = save()
# the same save as the game leaves it right after the laptop is solved, with the row order the edit gives
SOLVED = save(rows=[ROWS[0], ROWS[1], (LAPTOP, 900, 65, 3), ROWS[3], (KEYPAD, 900, 0, 2)], active=(OTHER, STEP, KEYPAD), cmds=STEPS,
              keys=('0x1129ba56', '0xdf228ef1', '0xf2e585ac', '0xf3ae99a9'),
              bools=(('0x6afe8e37', True), ('0x0c0c0c0c', False)) + tuple((k, True) for k in BOOLS[1:]),
              ints=(('0x556327a1', 4), ('0x49fc2352', 0x02000408)))
HIDDEN = [(h, t, 0, 1) if h in (LAPTOP, STEP) else (h, t, f, st) for h, t, f, st in ROWS]


def event(b):
    return next(e for e in S.read(b)['events'] if e['key'] == KEY)


class Read(unittest.TestCase):
    def test_states(self):
        early = [r for r in ROWS if r[0] not in (LAPTOP, STEP)]
        done = [(KEYPAD, 950, 65, 3)] + ROWS[:1]
        for name, b, want in [
                ('missed', MISSED, ('missed', True)), ('never shown', save(rows=HIDDEN, active=(OTHER,)), ('missed', True)),
                ('chapter 3', save(ch=(3, 2)), ('open', False)), ('before it', save(rows=early, active=(OTHER,), ch=(2, 1)), ('not_reached', False)),
                ('no rows in chapter 5', save(rows=early, active=(OTHER,)), ('unknown', False)),
                ('solved', SOLVED, ('opened', False)), ('claimed', save(rows=done, active=()), ('done', False)),
                ('garage owned', save(inv=GARAGE), ('owned', False)),
                ('no chapter', save(ch=(None, 0)), ('unknown', False))]:
            with self.subTest(name):
                e = event(b)
                self.assertEqual((e['state'], e['canReoffer'], e['status']), want + ('experimental',))

    def test_half_changed_saves_are_left_alone(self):
        """Any one piece off the known state: the first try of the report (objectives and bools only) among them."""
        cases = {'step already there': save(cmds=(WAIT, STEPS[3])), 'step finished': save(nodes=(STEPS[3][0],)), 'no waiting step': save(cmds=()),
                 'waiting step used': save(cmds=((WAIT[0], 1, 8),)), 'knows it': save(keys=('0x1129ba56', '0xf2e585ac')),
                 'not sorted': save(keys=('0xdf228ef1', '0x1129ba56')), 'bit set': save(ints=(('0x49fc2352', 0x02000400),)),
                 'bool twice': save(bools=(('0x6afe8e37', True), ('0x6afe8e37', True))), 'laptop off the list': save(active=(OTHER, STEP)),
                 'laptop done': save(rows=[r if r[0] != LAPTOP else (LAPTOP, 900, 65, 3) for r in ROWS], active=(OTHER, STEP))}
        for name, b in cases.items():
            with self.subTest(name):
                e = event(b)
                self.assertEqual((e['state'], e['canReoffer'], e['reason']), ('missed', False, 'layout'))
                with self.assertRaises(fl.FeatureError) as x:
                    S.apply(b, PICK)
                self.assertEqual(str(x.exception), 'event_layout')
        first_try = save(rows=ROWS + [(KEYPAD, 900, 0, 2)], active=(OTHER, STEP, KEYPAD))
        self.assertEqual((event(first_try)['state'], event(first_try)['canReoffer']), ('unknown', False))


class Apply(unittest.TestCase):
    def test_the_save_the_game_has_after_the_laptop(self):
        out, log = S.apply(MISSED, PICK)
        self.assertEqual((log[0]['event'], log[0]['label'], log[0]['experimental']), (KEY, 'Re-offer: Vanessa’s Growler', True))
        self.assertEqual(fl.Save(out).secs, fl.Save(SOLVED).secs)         # byte for byte, every section
        x, y = fl.Save(MISSED), fl.Save(out)
        self.assertEqual({e[0] for e, p, q in zip(x.ents, x.secs, y.secs) if p != q}, {OBJ, FLOW, KNOW, SCP})
        self.assertEqual((event(out)['state'], event(out)['canReoffer']), ('opened', False))
        self.assertEqual(S.apply(out, PICK), (out, []))                   # a second run changes nothing

    def test_never_shown_and_no_flags_yet(self):
        b = save(rows=HIDDEN, active=(OTHER,), bools=(('0xf005654d', False), ('0x0c0c0c0c', False)), ints=(('0x556327a1', 4),))
        s = fl.Save(S.apply(b, PICK)[0])
        ao = json.loads(s.text(OBJ))['$0x24d043f2'][fl.key(OBJ)]['$0x45a134ec']
        rows = {e['$0xe30a73b2']['$data']: (e['$0xa7840733'], e['$0x4b621302'], e['$0x53261866']) for e in ao['$0xaf556d70']}
        self.assertEqual([rows[k] for k in ('0x078b0066', '0x3a53e4f1', '0x4af76bca')], [(900, 65, 3), (900, 0, 2), (900, 0, 2)])
        self.assertEqual([e['$0xe30a73b2']['$data'] for e in ao['$0x94a3467d']], ['0x1ed7de6f', '0x3a53e4f1', '0x4af76bca'])
        gp = json.loads(s.text(SCP))['$0x24d043f2'][fl.key(SCP)]['$0x45a134ec']
        self.assertEqual([(e['$0x6098a50e']['$data'], e['$0xf4e53011']) for e in gp['$0x7e28a2a9']],
                         [('0xf005654d', True), ('0x0c0c0c0c', False), ('0x6afe8e37', True), ('0xb972dd43', True), ('0x0322bdf1', True)])
        self.assertEqual([(e['$0x6098a50e']['$data'], e['$0xf4e53011']) for e in gp['$0x0924889d']], [('0x556327a1', 4), ('0x49fc2352', 0x02000000)])

    def test_refused(self):
        for b in (save(ch=(3, 2)), save(inv=GARAGE), save(ch=(None, 0))):
            with self.assertRaises(fl.FeatureError) as x:
                S.apply(b, PICK)
            self.assertEqual(str(x.exception), 'event_not_missed')
        with self.assertRaises(fl.FeatureError) as x:
            S.apply(MISSED, {KEY: 'read'})
        self.assertEqual(str(x.exception), 'bad_request')
        self.assertEqual(S.apply(MISSED, {KEY: False}), (MISSED, []))

    def test_through_savedit(self):
        out, log = savedit.apply(MISSED, {'completion': {'missedEvents': PICK}})
        self.assertEqual(event(out)['state'], 'opened')


class Page(unittest.TestCase):
    def test_wired(self):
        js = (pathlib.Path(S.__file__).resolve().parents[1] / 'ui' / 'app.js').read_text(encoding='utf-8')
        for s in ('ME_HELP.growlerKeypad = ', 'ME_EXP.growlerKeypad = [', "(ev.key === 'growlerKeypad' && ME_GROWLER[state])"):
            self.assertIn(s, js)


if __name__ == '__main__':
    unittest.main()

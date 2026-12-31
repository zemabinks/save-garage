"""Robbed places full again (engine/restock.py, GitHub #662) and the game's clock moved on by days (engine/world.py, #522)."""
import calendar
import json
import pathlib
import sys
import unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import synth
import featurelib as fl
import restock as R
import savedit
import world as W

ROOT = pathlib.Path(__file__).resolve().parent.parent
NOW = calendar.timegm((2019, 9, 28, 20, 30, 0))
DAY = 86400
PICK = {'experimental': True, 'all': True}


def save(times=(NOW - 90 * DAY, NOW - 3600, NOW - 13 * DAY, NOW + DAY, NOW - 15 * DAY)):
    clock = {W.K['hour']: 20, W.K['minute']: 30, W.K['second']: 0, W.K['day']: 28, W.K['month']: 8, W.K['year']: 2019}
    recs = [{'$key': 100 + i, '$0xa3ae1222': {'$content': 'int_array', '$data': [7, 8]}, R.K_TIME: t, '$0xd05327ee': [{'$0x53261866': 3}]}
            for i, t in enumerate(times)]
    return synth.container([
        (W.SIMPLE, synth.code_section(W.SIMPLE, clock)), (W.PERSIST, synth.code_section(W.PERSIST, clock)),
        (R.SEC, synth.code_section(R.SEC, {'$0x3521b964': 0, R.K_LOCS: {'$0x11111111': 1, R.K_LIST: recs}})),
        (W.SPAWN, json.dumps({W.SCRIPT: {'$0x%08x' % W.SPAWN: _nest(W._spawn()[2:] + [W.LAST_TIME], NOW)}}, separators=(',', ':')).encode()),
    ])


def _nest(keys, v):
    for k in reversed(keys):
        v = {k: v}
    return v


def times(b):
    return [r[R.K_TIME] for r in fl.payload(fl.Save(b).text(R.SEC), R.SEC)[R.K_LOCS][R.K_LIST]]


class Restock(unittest.TestCase):
    def test_recent_places_only(self):
        b = save()
        self.assertEqual({k: R.read(b)[k] for k in ('places', 'recent', 'days')}, {'places': 5, 'recent': 3, 'days': 14})
        out, log = savedit.apply(b, {'completion': {'restock': PICK}})
        old = NOW - 30 * DAY
        self.assertEqual(times(out), [NOW - 90 * DAY, old, old, old, NOW - 15 * DAY])
        self.assertEqual([(x['step'], x['from'], x['to']) for x in log if x.get('step') == 'restock'], [('restock', 3, 0)])
        before, after = (fl.payload(fl.Save(x).text(R.SEC), R.SEC) for x in (b, out))
        for x in before[R.K_LOCS][R.K_LIST] + after[R.K_LOCS][R.K_LIST]:
            x[R.K_TIME] = 0
        self.assertEqual(before, after)                                    # what was taken, and the rest, stays
        self.assertEqual(R.apply(out, PICK), (out, []))

    def test_refused(self):
        b = save()
        for choice, code in (({'all': True}, 'experimental_off'), ({'experimental': True}, 'bad_request'), (['all'], 'bad_request')):
            with self.assertRaises(fl.FeatureError) as e:
                R.apply(b, choice)
            self.assertEqual(str(e.exception), code)
        self.assertEqual(R.read(b'')['problem'], 'layout_changed')

    def test_page(self):
        js = (ROOT / 'ui' / 'app.js').read_text(encoding='utf-8')
        for s in ('data-act="restock-pick"', "if (a === 'restock-pick')", "k !== 'restock'", '(c?.restock ? 1 : 0)', "'completion.restock': "):
            self.assertIn(s, js)


class DaysLater(unittest.TestCase):
    def clock(self, b):
        spawn = json.loads(fl.Save(b).text(W.SPAWN))[W.SCRIPT]['$0x%08x' % W.SPAWN]
        for k in W._spawn()[2:] + [W.LAST_TIME]:
            spawn = spawn[k]
        c = [fl.payload(fl.Save(b).text(h), h) for h in (W.SIMPLE, W.PERSIST)]
        self.assertEqual(c[0], c[1])
        return tuple(c[0][W.K[k]] for k in ('year', 'month', 'day', 'hour', 'minute')), spawn

    def test_forward_over_the_end_of_a_month(self):
        out, log = _time(save(), {'hour': 6, 'minute': 5, 'days': 4})
        self.assertEqual(self.clock(out), ((2019, 9, 2, 6, 5), calendar.timegm((2019, 10, 2, 6, 5, 0))))    # months count from 0
        self.assertEqual([x['label'] for x in log], ['Time of day', 'Days later'])

    def test_no_days_keeps_the_date(self):
        out, log = _time(save(), {'hour': 6, 'minute': 5})
        self.assertEqual(self.clock(out), ((2019, 8, 28, 6, 5), calendar.timegm((2019, 9, 28, 6, 5, 0))))
        self.assertEqual(len(log), 1)

    def test_never_back(self):
        for days in (-1, W.DAYS_MAX + 1, 1.5, True, '2'):
            with self.assertRaises(W.WorldError):
                _time(save(), {'hour': 6, 'minute': 5, 'days': days})


def _time(b, t):
    return W.apply(b, {'time': t})


if __name__ == '__main__':
    unittest.main()

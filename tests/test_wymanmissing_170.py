# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""wymanMissing (Story fixes, Experimental, GitHub #298 and #827): the cars Wyman never finished go into his yard, once every
shell is scanned: a row like the other cars', a place on the active list and the tick on the Collections page."""
import json
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import synth  # noqa: E402
import collectibles2 as C  # noqa: E402
import featurelib as fl  # noqa: E402
import storyfixes as F  # noqa: E402
import test_collectibles2_kenton as base  # noqa: E402
import test_wymancars_169 as W9  # noqa: E402
import wymancars as W  # noqa: E402
import wymanmissing as M  # noqa: E402

TRANS, RIATA, MAMBA, KIT, DEVIANT = W.ORDER
YARD, GONE = W9.YARD, W9.GONE
SHELLS = {k: (1795833664, C.DONE) for k in C.WYMAN_SHELLS_ALL}


def save(cars, marks=SHELLS, **kw):
    s = fl.Save(base.save(unique=dict(marks)))
    return synth.container([(e[0], t) for e, t in zip(s.ents, s.secs)] + [(W.SEC, W9.section(cars, **kw))])


def fix(b):
    return M.read_fix(fl.Save(b))


def tick(b, car):
    tabs = C._tables(fl.Save(b).text(C.SEC))
    return C._entry(tabs, 'U', tabs['U']['pos'][C.WYMAN[M.TICK[car]] & C.M32][0])


class Read(unittest.TestCase):
    def test_states(self):
        for b, want in [(save({}), 'not_reached'), (save(W9.ALL), 'done'), (save({TRANS: (64, 3)}), 'unknown'),
                        (save({TRANS: YARD}, dict(list(SHELLS.items())[:-1])), 'shells'), (save({TRANS: YARD}), 'stuck'),
                        (save({TRANS: GONE, RIATA: YARD}), 'stuck')]:
            with self.subTest(want=want):
                f = fix(b)
                self.assertEqual((f['state'], f['canFix']), (want, want == 'stuck'))
        self.assertEqual(fix(save({TRANS: GONE, RIATA: YARD}))['missing'], ["'64 Mamba GT", 'Kit Car', "'72 Deviant"])


class Apply(unittest.TestCase):
    def test_the_missing_cars_stand_in_the_yard(self):
        for have in ({TRANS: YARD, RIATA: YARD}, {TRANS: GONE, RIATA: GONE}, {KIT: YARD}, {TRANS: GONE, RIATA: YARD, MAMBA: YARD, KIT: YARD}):
            with self.subTest(have=have):
                b = save(have)
                nb, log = M.apply(b)
                missing = [c for c in W.ORDER if c not in have]
                self.assertEqual(log[0]['cars'], [W.CARS[c] for c in missing])
                state, gone, yard, p = W._look(fl.Save(nb))
                self.assertEqual(sorted(gone), sorted(c for c in have if have[c] == GONE))      # a sold car stays sold
                self.assertEqual(set(yard), set(W.ORDER) - set(gone))
                active = [W._id(e[W.K_ID]) for e in p[W.K_ACTIVE]]
                self.assertEqual([c for c in active if c in W.CARS], [c for c in W.ORDER if c in yard])
                self.assertEqual({tick(nb, c) for c in missing}, {(1, 5)})
                self.assertEqual({tick(nb, c) for c in have}, {(0, 0)})
                self.assertEqual(M.apply(nb), (nb, []))
                a, z = fl.Save(b), fl.Save(nb)
                self.assertEqual({e[0] for e, x, y in zip(a.ents, a.secs, z.secs) if x != y}, {W.SEC, C.SEC})

    def test_a_tick_that_is_there_stays(self):
        b = save({TRANS: YARD}, {**SHELLS, C.WYMAN['mamba']: (1795833000, C.DONE)})
        self.assertEqual(tick(M.apply(b)[0], MAMBA), (1795833000, C.DONE))

    def test_refused_while_shells_are_left(self):
        with self.assertRaises(fl.FeatureError) as e:
            M.apply(save({TRANS: YARD}, {}))
        self.assertEqual((str(e.exception), e.exception.detail), ('fix_not_applicable', 'shells'))

    def test_part_of_the_story_fixes(self):
        self.assertIn('wymanmissing.read_fix(s)', pathlib.Path(F.__file__).read_text(encoding='utf-8'))
        nb, log = F.apply(save({TRANS: YARD}), {M.KEY: True})
        self.assertEqual((log[0]['fix'], W._look(fl.Save(nb))[0]), (M.KEY, 'done'))


class Page(unittest.TestCase):
    def test_experimental_and_in_every_language(self):
        ui = pathlib.Path(F.__file__).resolve().parents[1] / 'ui'
        js = (ui / 'app.js').read_text(encoding='utf-8')
        self.assertIn("SF_EXP.push('wymanMissing')", js)
        for f in sorted((ui / 'i18n').glob('*.json')):
            d = json.loads(f.read_text(encoding='utf-8'))
            for t in (M.NAME, 'Missing:', 'Experimental: zondazar got three missing cars this way on one PS5.'):
                self.assertTrue(t in d, (f.name, t))


if __name__ == '__main__':
    unittest.main()

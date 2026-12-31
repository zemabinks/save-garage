# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""kirkSkunk (Story fixes, Experimental, GitHub #864): Skunk Apeology 101 closed after three attempts. The save gets the
story steps the game has right after the mission is passed, and nothing else in it changes."""
import json
import pathlib
import re
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import synth  # noqa: E402
import featurelib as fl  # noqa: E402
import kirkskunk as K  # noqa: E402
import socialposts  # noqa: E402
import storyfixes as F  # noqa: E402
import test_storyfixes as base  # noqa: E402

OPEN = [(x, 1, 0) for x in K.OPEN]
NEXT = [(x, 1, 0) for x in K.NEXT]


def save(cmds=(), nodes=(), records=K.ATTEMPTS):
    return synth.container([(fl.STATS, synth.stats_section([('int32', 'numworkoutscompleted', 0, 'story000', 3)])),
                            (socialposts.SEC_TAGS, base.tags_section(5, 4)),
                            (F.SEC, base.flow_section(base.BASE_CMDS + list(cmds), base.BASE_NODES + list(nodes))),
                            (socialposts.SEC_COMPLETION, base.completion_section(list(records) + [0x0aabbf63]))])


STUCK = save(OPEN, [K.ENDED])


class Read(unittest.TestCase):
    def test_states(self):
        for b, want in [(STUCK, 'stuck'), (save(OPEN), 'clear'), (save(OPEN[:1], (), ()), 'clear'), (save(), 'clear'),
                        (save(NEXT, K.DONE), 'armed'), (save(NEXT, K.DONE + (K.ENDED,)), 'armed'), (save((), K.DONE + K.NEXT), 'done'),
                        (save(OPEN, [K.ENDED], K.ATTEMPTS[:2]), 'unknown'), (save(OPEN[:2], [K.ENDED]), 'unknown'),
                        (save(OPEN + NEXT[:1], [K.ENDED]), 'unknown'), (save(OPEN, [K.ENDED, K.NEXT[3]]), 'unknown')]:
            f = [x for x in F.read(b)['fixes'] if x['key'] == K.KEY][0]
            with self.subTest(want=want):
                self.assertEqual((f['state'], f['canFix']), (want, want == 'stuck'))


class Apply(unittest.TestCase):
    def test_the_steps_the_game_has_after_the_mission(self):
        new, log = F.apply(STUCK, {K.KEY: True})
        self.assertEqual(log[0]['fix'], K.KEY)
        # byte for byte the section of a save that got there by itself (with the closed attempt still in it)
        self.assertEqual(fl.Save(new).text(F.SEC), fl.Save(save(NEXT, K.DONE + (K.ENDED,))).text(F.SEC))
        x, y = fl.Save(STUCK), fl.Save(new)
        self.assertEqual([e[0] for e, p, q in zip(x.ents, x.secs, y.secs) if p != q], [F.SEC])
        self.assertEqual(F.apply(new, {K.KEY: True}), (new, []))

    def test_the_steps_from_the_report(self):
        cmds, nodes = base.lists(F.apply(STUCK, {K.KEY: True})[0])
        before = base.lists(STUCK)
        self.assertEqual({c[0] for c in before[0]} - {c[0] for c in cmds}, {0x5071d155, 0x5578a96a, 0x7f4f63bb})
        self.assertEqual(set(nodes) - set(before[1]), {0x514f6ae9, 0xc4e34013, 0x5578a96a, 0x7f4f63bb, 0xf326515e, 0xe58cdcef})
        self.assertEqual(set(cmds) - set(before[0]), {(x, 1, 0) for x in (
            0x9f49abfb, 0x572d8934, 0x72d5ef60, 0xbd0a420b, 0x5c799f59, 0xb8997e7b, 0x0bd0775a, 0x85b7ded5, 0x81774a5a, 0x89c5f99c)})

    def test_refused(self):
        for b, state in ((save(OPEN), 'clear'), (save((), K.DONE + K.NEXT), 'done'), (save(OPEN[:2], [K.ENDED]), 'unknown')):
            with self.assertRaises(fl.FeatureError) as e:
                F.apply(b, {K.KEY: True})
            self.assertEqual((str(e.exception), e.exception.detail), ('fix_not_applicable', state))


class Page(unittest.TestCase):
    def test_experimental_and_in_every_language(self):
        ui = pathlib.Path(F.__file__).resolve().parents[1] / 'ui'
        js = (ui / 'app.js').read_text(encoding='utf-8')
        self.assertIn('kirkSkunk: SF_KIRK', js)
        a = js.index('const SF_KIRK = ')
        texts = [K.NAME] + re.findall(r"'([^']{30,})'", js[a:js.index("SF_EXP.push('kirkSkunk')")])
        self.assertEqual(len(texts), 9)
        for f in sorted((ui / 'i18n').glob('*.json')):
            d = json.loads(f.read_text(encoding='utf-8'))
            for t in texts:
                self.assertTrue(t in d, (f.name, t))


if __name__ == '__main__':
    unittest.main()

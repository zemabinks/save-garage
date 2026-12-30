# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""cellericaFee (Story fixes, Experimental, GitHub #650): Andy never calls about the Cellerica fee. The deliveries' story
steps are finished and the one that waits for his call becomes active; nothing else in the save changes."""
import json
import pathlib
import re
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import synth  # noqa: E402
import featurelib as fl  # noqa: E402
import cellerica as K  # noqa: E402
import socialposts  # noqa: E402
import storyfixes as F  # noqa: E402
import test_storyfixes as base  # noqa: E402

WAIT = [(K.WAITING, 1, 0)]


def save(cmds=WAIT, nodes=(), records=(0x8b8f432d, K.PICKUP)):
    return synth.container([(fl.STATS, synth.stats_section([('int32', 'numworkoutscompleted', 0, 'story000', 3)])),
                            (socialposts.SEC_TAGS, base.tags_section(4, 3)),
                            (F.SEC, base.flow_section(base.BASE_CMDS + list(cmds), base.BASE_NODES + list(nodes))),
                            (socialposts.SEC_COMPLETION, base.completion_section(list(records) + [0x0aabbf63]))])


STUCK = save()
CALLING = save(WAIT + [(K.CALL, 1, 0)], K.DONE)


class Read(unittest.TestCase):
    def test_states(self):
        for b, want in [(STUCK, 'stuck'), (CALLING, 'armed'), (save((), K.DONE + (K.CALL, K.WAITING)), 'armed'), (save((), ()), 'unknown'),
                        (save(records=(0x8b8f432d,)), 'clear'), (save(records=(K.PICKUP, K.PEACH)), 'done'),
                        (save(nodes=K.DONE[:3]), 'unknown'), (save(WAIT + [(K.CALL, 1, 0)]), 'unknown'), (save(nodes=(K.CALL,)), 'unknown')]:
            f = [x for x in F.read(b)['fixes'] if x['key'] == K.KEY][0]
            with self.subTest(want=want):
                self.assertEqual((f['state'], f['canFix'], f['status']), (want, want == 'stuck', 'untested'))


class Apply(unittest.TestCase):
    def test_the_steps_between_the_delivery_and_the_call(self):
        new, log = F.apply(STUCK, {K.KEY: True})
        self.assertEqual(log[0]['fix'], K.KEY)
        self.assertEqual(new, CALLING)                  # byte for byte
        self.assertEqual(F.apply(new, {K.KEY: True}), (new, []))

    def test_the_steps_from_the_report(self):
        self.assertEqual(set(K.DONE), {0xec2fc1b5, 0x02a67ef8, 0x79e7fdc9, 0x953bb3da, 0xd3178d37, 0xd5682f0d, 0xf7eedf13})
        self.assertEqual((K.CALL, K.WAITING), (0xb08cf2a6, 0xcae24208))

    def test_refused(self):
        for b, state in ((save(records=()), 'clear'), (save(records=(K.PEACH,)), 'done'), (save(()), 'unknown')):
            with self.assertRaises(fl.FeatureError) as e:
                F.apply(b, {K.KEY: True})
            self.assertEqual((str(e.exception), e.exception.detail), ('fix_not_applicable', state))


class Page(unittest.TestCase):
    def test_experimental_and_in_every_language(self):
        ui = pathlib.Path(F.__file__).resolve().parents[1] / 'ui'
        js = (ui / 'app.js').read_text(encoding='utf-8')
        self.assertTrue('cellericaFee: SF_CELLERICA' in js)
        a = js.index('const SF_CELLERICA = ')
        texts = [K.NAME] + re.findall(r"'([^']{30,})'", js[a:js.index("SF_EXP.push('cellericaFee')")])
        self.assertEqual(len(texts), 9)
        for f in sorted((ui / 'i18n').glob('*.json')):
            d = json.loads(f.read_text(encoding='utf-8'))
            for t in texts:
                self.assertTrue(t in d, (f.name, t))


if __name__ == '__main__':
    unittest.main()

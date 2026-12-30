# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""kyleBuddy (Story fixes, Experimental, GitHub #289): Kyle's "Buddy...?" closed without being played goes back on offer,
exactly as the save had it before, and nothing else in the save changes."""
import json
import pathlib
import re
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import synth  # noqa: E402
import featurelib as fl  # noqa: E402
import kylebuddy as K  # noqa: E402
import socialposts  # noqa: E402
import storyfixes as F  # noqa: E402
import test_storyfixes as base  # noqa: E402

OTHER = (0x45376922, 0x5cb7db5c)
hid = lambda x: {'$data': '0x%08x' % x}


def offers(listed, flags):
    rows = [{K.K_NAME: hid(OTHER[0]), K.K_FLAGS: 64}] + ([{K.K_NAME: hid(K.MISSION), K.K_FLAGS: flags}] if flags else []) \
        + [{K.K_NAME: hid(OTHER[1]), K.K_FLAGS: 128}]
    d = {'$0x78807d00': [hid(1)], K.K_ROWS: rows, K.K_OFFERED: [hid(x) for x in listed], '$0x07d61ade': False}
    return synth.code_section(K.SEC_OFFERS, d)


def save(cmds, records=(), listed=OTHER[:1], flags=128, played=33806, nodes=()):
    return synth.container([(fl.STATS, synth.stats_section([('int32', 'numworkoutscompleted', 0, 'story000', 3), ('int32', K.PLAYTIME, 0, K.MISSION, played)])),
                            (socialposts.SEC_TAGS, base.tags_section(3, 2)),
                            (F.SEC, base.flow_section(base.BASE_CMDS + list(cmds), base.BASE_NODES + list(nodes))),
                            (socialposts.SEC_COMPLETION, base.completion_section(list(records) + [0x0aabbf63])),
                            (K.SEC_OFFERS, offers(listed, flags))])


ON = [(K.WAITING, 1, 0), (K.COUNTED, 3, 0)]
LEFT = [(K.AFTER, 1, 0), (K.COUNTED, 4, 0)]
BEFORE = save(ON, (), OTHER[:1] + (K.MISSION,), 64)
STUCK = save(LEFT, (K.MISSION,))


class Read(unittest.TestCase):
    def test_states(self):
        for b, want in [(STUCK, 'stuck'), (save(LEFT, (K.MISSION,), flags=192), 'stuck'), (BEFORE, 'armed'), (save((), flags=0), 'not_reached'),
                        (save(LEFT, (K.MISSION,), played=166320), 'done'),              # the shortest real play we have
                        (save(LEFT, (K.MISSION,), played=0), 'done'),                   # recorded by an editor
                        (save(LEFT, (K.MISSION,), flags=0), 'unknown'), (save(LEFT, (K.MISSION,), flags=64), 'unknown'),
                        (save(LEFT[1:], (K.MISSION,)), 'unknown'), (save(LEFT + ON[:1], (K.MISSION,)), 'unknown'),
                        (save(LEFT, (K.MISSION,), OTHER[:1] + (K.MISSION,)), 'unknown'), (save(LEFT, (K.MISSION,), nodes=[K.WAITING]), 'unknown')]:
            f = [x for x in F.read(b)['fixes'] if x['key'] == K.KEY][0]
            with self.subTest(want=want):
                self.assertEqual((f['state'], f['canFix'], f['status']), (want, want == 'stuck', 'untested'))


class Apply(unittest.TestCase):
    def test_back_to_the_save_from_before(self):
        new, log = F.apply(STUCK, {K.KEY: True})
        self.assertEqual(log[0]['fix'], K.KEY)
        x, y, z = fl.Save(STUCK), fl.Save(new), fl.Save(BEFORE)
        for h in (F.SEC, socialposts.SEC_COMPLETION, K.SEC_OFFERS):
            self.assertEqual(y.text(h), z.text(h), '%08x' % h)
        self.assertEqual({e[0] for e, p, q in zip(x.ents, x.secs, y.secs) if p != q}, {F.SEC, socialposts.SEC_COMPLETION, K.SEC_OFFERS})
        self.assertEqual(F.apply(new, {K.KEY: True}), (new, []))

    def test_another_count_stays(self):
        new, _ = F.apply(save([(K.AFTER, 1, 0), (K.COUNTED, 5, 0)], (K.MISSION,)), {K.KEY: True})
        self.assertIn((K.COUNTED, 5, 0), base.lists(new)[0])

    def test_refused(self):
        for b, state in ((save((), flags=0), 'not_reached'), (save(LEFT, (K.MISSION,), played=300000), 'done'), (save(LEFT[1:], (K.MISSION,)), 'unknown')):
            with self.assertRaises(fl.FeatureError) as e:
                F.apply(b, {K.KEY: True})
            self.assertEqual((str(e.exception), e.exception.detail), ('fix_not_applicable', state))


class Page(unittest.TestCase):
    def test_experimental_and_in_every_language(self):
        ui = pathlib.Path(F.__file__).resolve().parents[1] / 'ui'
        js = (ui / 'app.js').read_text(encoding='utf-8')
        self.assertTrue('kyleBuddy: SF_KYLE' in js)
        a = js.index('const SF_KYLE = ')
        texts = [K.NAME] + re.findall(r"'([^']{30,})'", js[a:js.index("SF_EXP.push('kyleBuddy')")])
        self.assertEqual(len(texts), 9)
        for f in sorted((ui / 'i18n').glob('*.json')):
            d = json.loads(f.read_text(encoding='utf-8'))
            for t in texts:
                self.assertTrue(t in d, (f.name, t))


if __name__ == '__main__':
    unittest.main()

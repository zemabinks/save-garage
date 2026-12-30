# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""heistRestart (Story fixes, Experimental, GitHub #853): after Restart Mission in VCIA Takedown the characters who die in it
stay on the save's list of dead characters. They leave it, and nothing else in the save changes."""
import json
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import synth  # noqa: E402
import featurelib as fl  # noqa: E402
import heistrestart as H  # noqa: E402
import socialposts  # noqa: E402
import storyfixes as F  # noqa: E402
import test_storyfixes as base  # noqa: E402

OTHERS = [0x48af935a, 0x95fb24e0, 0x2cb23b15]


def save(dead, ch=(4, 3), records=(), row='{"$0xd8469403":{"$data":"0x%08x"},"$0x1f9173b0":true}'):
    chars = '{"$0x7a47cb05":{"$0x56e4cf96":{"$0x11aa129d":[],"$0x24447d1b":[%s],"$0x5d1ec27e":false}}}' % ','.join(row % w for w in dead)
    return synth.container([(fl.STATS, synth.stats_section([('int32', 'numworkoutscompleted', 0, 'story000', 3)])),
                            (H.SEC, chars.encode()), (socialposts.SEC_TAGS, base.tags_section(*ch)),
                            (F.SEC, base.flow_section(base.BASE_CMDS, base.BASE_NODES)),
                            (socialposts.SEC_COMPLETION, base.completion_section(records))])


def names(b):
    return [w for w, _ in H._list(fl.Save(b).text(H.SEC))[1]]


class Read(unittest.TestCase):
    def test_states(self):
        for b, want in [(save(OTHERS + list(H.WHO)), 'stuck'), (save([H.WHO[0]]), 'stuck'), (save(OTHERS), 'clear'), (save([]), 'clear'),
                        (save(OTHERS + list(H.WHO), (5, 4), (H.MISSION,)), 'done'), (save(list(H.WHO), (4, 3), (H.MISSION,)), 'done'),
                        (save(OTHERS, (3, 2)), 'not_reached'), (save(list(H.WHO), (5, 4)), 'unknown'), (save(list(H.WHO), (None, 0)), 'unknown')]:
            with self.subTest(want=want, names=names(b)):
                f = H.read_fix(fl.Save(b))
                self.assertEqual((f['state'], f['canFix']), (want, want == 'stuck'))

    def test_another_layout_is_left_alone(self):
        b = save(OTHERS, row='{"$0xd8469403":{"$data":"0x%08x"}}')
        self.assertIsNone(H.read_fix(fl.Save(b)))
        with self.assertRaises(fl.FeatureError):
            H.apply(b)


class Apply(unittest.TestCase):
    def test_only_the_five_leave(self):
        a, b, c = OTHERS
        n = H.WHO
        for dead in ([a, *n, b, c], [*n, a, b, c], [a, b, c, *n], [n[3], a, n[0], b, n[4], c, n[1], n[2]], [a, n[2], b, c], list(n)):
            with self.subTest(dead=dead):
                old = save(dead)
                new, log = F.apply(old, {H.KEY: True})
                self.assertEqual(names(new), [w for w in dead if w not in n])
                self.assertEqual(log[0]['fix'], H.KEY)
                x, y = fl.Save(old), fl.Save(new)
                self.assertEqual([e[0] for e, p, q in zip(x.ents, x.secs, y.secs) if p != q], [H.SEC])
                # the same section as a save that never had them
                self.assertEqual(y.text(H.SEC), fl.Save(save([w for w in dead if w not in n])).text(H.SEC))
                self.assertEqual(H.apply(new), (new, []))

    def test_refused(self):
        for b, state in ((save(list(H.WHO), (5, 4), (H.MISSION,)), 'done'), (save(OTHERS, (3, 2)), 'not_reached')):
            with self.assertRaises(fl.FeatureError) as e:
                H.apply(b)
            self.assertEqual((str(e.exception), e.exception.detail), ('fix_not_applicable', state))


class Page(unittest.TestCase):
    def test_experimental_and_in_every_language(self):
        ui = pathlib.Path(F.__file__).resolve().parents[1] / 'ui'
        js = (ui / 'app.js').read_text(encoding='utf-8')
        self.assertIn("SF_EXP.push('heistRestart')", js)
        a = js.index('const SF_HEIST = ')
        texts = [H.NAME] + [t for t in __import__('re').findall(r"'([^']{30,})'", js[a:js.index("SF_EXP.push('heistRestart')")])]
        self.assertEqual(len(texts), 8)
        for f in sorted((ui / 'i18n').glob('*.json')):
            d = json.loads(f.read_text(encoding='utf-8'))
            for t in texts:
                self.assertTrue(t in d, (f.name, t))


if __name__ == '__main__':
    unittest.main()

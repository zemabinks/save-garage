"""Nicole without her scars on a synthetic save (1.70.0, omitScars). Players on Discord after the swap: "I replaced
Lucia with Nicole and she's full of bruises". The scars are the kit 0eddee95 of her look; Mandy's two marks come with
her face. No console data."""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import test_mandysave_157 as M
import charlooks as L
import featurelib as fl
import player as P
import savedit

OFF = {'0eddee95', 'a28df068', 'bdee046e'}
APP = (pathlib.Path(__file__).resolve().parents[1] / 'ui' / 'app.js').read_text(encoding='utf-8')


class NicoleScars(unittest.TestCase):
    def test_only_the_scars_and_marks_stay_out(self):
        b = M.save()
        for parts in (['body'], ['face', 'body'], ['face', 'hair', 'body'], list(L.PARTS)):
            with self.subTest(parts=parts):
                pick = dict(preset='nicole', parts=parts)
                normal, _ = M.go(b, **pick)
                clean, log = M.go(b, **pick, omitScars=True)
                self.assertTrue(log[0]['omitScars'])
                self.assertIn('0eddee95', M.kits(normal, M.WORN))
                for slot in (M.LOOK, M.LOOK2, M.WORN, M.SAVED):
                    self.assertEqual(M.kits(clean, slot), [k for k in M.kits(normal, slot) if k not in OFF])
                self.assertEqual([k for k in M.cache_ids(clean) if k in OFF], [])
                self.assertEqual(M.ent(normal, 'jason'), M.ent(clean, 'jason'))
                # a save that already has her scars loses them, and gets them back without the box
                again = M.go(normal, **pick, omitScars=True)[0]
                for slot in (M.LOOK, M.LOOK2, M.WORN):
                    self.assertEqual(M.kits(again, slot), M.kits(clean, slot))
                self.assertEqual(M.go(clean, **pick, omitScars=True), (clean, []))
                self.assertEqual(M.kits(M.go(clean, **pick)[0], M.WORN), M.kits(normal, M.WORN))
                self.assertEqual(M.go(b, **pick, omitScars=False)[0], normal)

    def test_read_as_nicole_and_put_back(self):
        b = M.save(ptr=M.SAVED)
        own = L.read(b)['characters']['lucia']['own']
        edit = lambda x, **p: savedit.apply(x, {'charLooks': {'experimental': True, 'lucia': p}})[0]   # noqa: E731
        out = edit(b, preset='nicole', omitScars=True)
        self.assertEqual(L.read(out, lazy=True)['characters']['lucia']['now'], 'nicole')
        # put back: the same save as after her look with the scars, the sections compared (the file keeps its size)
        full = edit(edit(b, preset='nicole'), restore=own)
        back = edit(out, restore=own)
        self.assertTrue(fl.Save(back).text(P.LOOKS) == fl.Save(full).text(P.LOOKS))
        self.assertEqual(M.kits(back, M.LOOK), M.kits(b, M.LOOK))

    def test_only_nicole_with_her_body(self):
        for who, pick in [('jason', {'preset': 'nicole'}), ('lucia', {'preset': 'vicki'}),
                          ('lucia', {'preset': 'nicole', 'parts': ['face']}), ('lucia', {'preset': 'own'}), ('lucia', {})]:
            with self.assertRaises(fl.FeatureError):
                L._choice(who, dict(pick, omitScars=True))
        with self.assertRaises(fl.FeatureError):
            L._choice('lucia', dict(preset='nicole', omitScars=1))

    def test_the_page_offers_it(self):
        self.assertIn("pick?.preset === 'nicole') return pick.omitScars === true && parts.includes('body')", APP)
        self.assertIn('data-cl-scars', APP)
        self.assertIn('Leave out Nicole’s scars and bruises (experimental)', APP)


if __name__ == '__main__':
    unittest.main()

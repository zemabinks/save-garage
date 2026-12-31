"""policelook-170 (silver.chariott on Discord, mattia39casti in GitHub #859, 27 Dec 2026): the 3D editor's police looks add
parts and say so, naming the switch that puts the car on its police spec, in all three places that offer them."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JS = (ROOT / 'ui' / 'app.js').read_text(encoding='utf-8')


def between(start, end):
    i = JS.index(start)
    return JS[i:JS.index(end, i)]


class PoliceLook(unittest.TestCase):
    def test_every_list_of_looks_says_it_adds_parts_only(self):
        for start, end in (('  function stPresetUi(s, car) {', '  // ---- VEHICLE STATS'),
                           ('  function stPreUiHq(s, car, hq, M, X) {', '  // ---- EXPCODES'),
                           ('  function pmPresets(s, car) {', '\n  }\n')):
            with self.subTest(start):
                self.assertIn('T(PM_POLICE_NOTE)', between(start, end))

    def test_the_note_names_the_switch_as_the_garage_does_and_is_translated(self):
        note = between("  const PM_POLICE_NOTE = '", "';\n").split("= '", 1)[1]
        self.assertIn('turn on Police spec for it in Customize', note)
        self.assertIn('aria-hidden="true"></span> Police spec</label>', JS)
        for f in sorted((ROOT / 'ui' / 'i18n').glob('*.json')):
            with self.subTest(f.stem):
                self.assertTrue(json.loads(f.read_text(encoding='utf-8')).get(note))

    def test_an_unmarked_police_car_says_a_livery_may_not_show(self):
        """GitHub #859: the '19 Buffalo slicktop (config 7, no livery of its own) with a police livery put on: black and
        without letters on his PS5, siren and lights working. Said only where the car has no livery."""
        ctl = between('  function gaSirenCtl(', '  // the police spec (garage.py POLICE SPEC')
        self.assertIn("${base.livery ? '' : `\n      <p class=\"ga-mod-note\" data-no-livery>", ctl)
        sys.path.insert(0, str(ROOT / 'engine'))
        import garage as g
        import garagepolicekit as gpk
        import garagepolicevariants as gpv
        liveries = {w for w, _ in gpk.MODELS[0x36f2d2cf]['liveries']}
        has = {v['config']: bool(liveries & set(g._build_words(g._police_build(v['model'], v['key']))))
               for v in gpv.VARIANTS if v['model'] == 0x36f2d2cf}
        self.assertEqual(has, {3: True, 7: False, 8: True})
        for f in sorted((ROOT / 'ui' / 'i18n').glob('*.json')):
            d = json.loads(f.read_text(encoding='utf-8'))
            for k in ('This police car has no livery of its own.',
                      'On one player’s PS5 a livery put on the unmarked ’19 Buffalo didn’t show.',
                      'For a livery, add the marked police look of the car.'):
                with self.subTest(f.stem, k=k):
                    self.assertTrue(d.get(k))


if __name__ == '__main__':
    unittest.main()

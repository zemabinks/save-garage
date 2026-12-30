# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""1.70.0 (GitHub #859, mattia39casti, PS5): the '19 Buffalo slicktop is marked "Tested on a PS5", which is true for the car but
not for a livery on it: his N.O.O.S.E. livery showed in Save Garage and not in the game. Its card and its row say so now."""
import json
import shutil
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'engine'), str(Path(__file__).resolve().parent)]
import garagepolicevariants                                                         # noqa: E402
import nodescript                                                                   # noqa: E402

APP = (ROOT / 'ui' / 'app.js').read_text('utf-8')
WHY = 'On one player’s PS5 a livery put on the unmarked ’19 Buffalo didn’t show.'


@unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
class LiveryTag(unittest.TestCase):
    def tag(self, model, slicktop):
        line = next(x for x in APP.splitlines() if x.startswith('  const gaLiveryTag = '))
        r = nodescript.run(['node', '-e', f'const T = s => s, esc = s => s;\n{line}\nconsole.log(gaLiveryTag({json.dumps(model)}, {json.dumps(slicktop)}));'],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout.strip()

    def test_only_the_buffalo_slicktop(self):
        self.assertIn('Livery may not show', self.tag('36f2d2cf', True))
        self.assertIn(WHY, self.tag('36f2d2cf', True))
        self.assertEqual(self.tag('36f2d2cf', False), '')            # the marked one has its own livery
        self.assertEqual(self.tag('1044926f', True), '')

    def test_the_model_is_the_buffalos(self):
        self.assertTrue(any(v['model'] == 0x36f2d2cf and v['slicktop'] for v in garagepolicevariants.VARIANTS))

    def test_card_and_row_have_it(self):
        card = APP[APP.index('  function gpCard('):][:4000]
        self.assertIn('gaLiveryTag(look.model, look.slicktop)', card)
        self.assertIn('gaLiveryTag(m.model, m.variantInfo?.slicktop)', APP)

    def test_the_3d_preview_leaves_the_guessed_livery_out(self):
        # implied parts are a guess from the part groups; this one is wrong for config 7, and right to show when it is picked
        car = {'body': [{'file': 'garage/36f2d2cf/body.glb', 'bytes': 10}], 'pieces': {}, 'mods': {},
               'decals': {'e8b3eed0': {'file': 'garage/36f2d2cf/e8b3eed0.glb', 'bytes': 10, 'slot': '805d8f10'}},
               'configurations': {n: {'parts': ['b1044309'], 'implied': ['e8b3eed0'], 'slots': {'805d8f10': 'e8b3eed0'}, 'pieces': [], 'emergency': True}
                                  for n in ('6', '7')}}
        js = f'''import * as G from {json.dumps((ROOT / 'ui' / 'garage3d.js').as_uri())};
const v = G.readGarage({{format: 'save-garage-web3d/1', vehicles: {{'36f2d2cf': {json.dumps(car)}}}}}, 'https://a.example/x/')['36f2d2cf'];
console.log(JSON.stringify(['6', '7'].map(n => [v.configs[n].implied, v.configs[n].slots])));'''
        r = nodescript.run(['node', '--input-type=module', '-e', js], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout), [[['e8b3eed0'], {'805d8f10': 'e8b3eed0'}], [[], {}]])

    def test_the_livery_menu_says_none(self):
        self.assertIn("""data-gp-sel="livery" ${GP.busy ? 'disabled' : ''}>${ownLiv ? '' : `<option value=""${liv ? '' : ' selected'}>${esc(T('None'))}</option>`}""", APP)

    def test_every_language(self):
        for f in (ROOT / 'ui' / 'i18n').glob('*.json'):
            d = json.loads(f.read_text('utf-8'))
            self.assertTrue(d.get('Livery may not show') and d.get(WHY), f.name)


if __name__ == '__main__':
    unittest.main()

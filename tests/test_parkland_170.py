"""1.70.0 (GitHub #887, mattia39casti): the '71 Parkland added with Save Garage is whole in the game, but stood in the 3D view
and on its card without a bonnet and bumpers, because most of its configurations name none and the body has none. ui/garage3d.js
puts the standard ones on (readGarage), "no part" still takes them off, a configuration with its own keeps them, other cars
are left alone, and the card's picture is the one of a configuration that has them (pictureConfig, gaCarKey)."""
import json
import pathlib
import shutil
import unittest
import nodescript

ROOT = pathlib.Path(__file__).resolve().parent.parent
APP = (ROOT / 'ui' / 'app.js').read_text(encoding='utf-8')
HOOD, BUMPER_F, BUMPER_R = 'e6dab381', '696afbcf', '011b5fdd'

TEST = r"""
const G = await import(%s);
const f = k => ({file: `garage/x/${k}.glb`, bytes: 10});
const piece = (k, part) => ({...f(k), role: 'part', part});
const cfg = (parts, pieces, hd) => ({colour_rgb: '#5b5a5c', parts, pieces, body_hidden: [], emergency: false, exact: true, ...(hd ? {hd: f(hd)} : {})});
const car = () => ({display_name: 'car', body: [f('body')],
  pieces: {hood: piece('hood', 'e6dab381'), own: piece('own', '5ad49b73'), bf: piece('bf', '696afbcf'), br: piece('br', '011b5fdd')},
  mods: {'e6dab381': {slot: '659da09b', pieces: ['hood'], hides: []}, '5ad49b73': {slot: '659da09b', pieces: ['own'], hides: []},
         '696afbcf': {slot: 'e7a4b1f5', pieces: ['bf'], hides: []}, '011b5fdd': {slot: '8d48fd33', pieces: ['br'], hides: []}},
  decals: {}, palettes: [],
  configurations: {'0': cfg(['5ad49b73', '696afbcf', '011b5fdd'], ['own', 'bf', 'br']), '5': cfg(['11111111'], [], 'whole5')}});
const V = G.readGarage({format: 'save-garage-web3d/1', mod_slots: {}, vehicles: {'615872f5': car(), '615872f6': car()}}, 'https://a.example/w/');
const files = (h, n, tier, o) => G.assemble(V[h], n, tier, o).files.map(f => f.src.url.split('/').pop().replace('.glb', '')).sort();
console.log(JSON.stringify({
  five: files('615872f5', '5', 'web'), fiveHd: files('615872f5', '5', 'hd'), zero: files('615872f5', '0', 'web'),
  off: files('615872f5', '5', 'web', {mods: {'659da09b': 'off'}}), other: files('615872f6', '5', 'web'),
  pic: ['0', '5', 6].map(n => G.pictureConfig('615872f5', n)), picOther: G.pictureConfig('615872f6', 5)}));
"""


@unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
class Parkland(unittest.TestCase):
    def test_whole_in_3d(self):
        src = (ROOT / 'ui' / 'garage3d.js').as_uri()
        r = nodescript.run(['node', '--input-type=module', '-e', TEST % json.dumps(src)], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        o = json.loads(r.stdout)
        self.assertEqual(o['five'], ['bf', 'body', 'br', 'hood'])
        self.assertEqual(o['fiveHd'], ['bf', 'body', 'br', 'hood'])          # not the whole-car file, which has none
        self.assertEqual(o['zero'], ['bf', 'body', 'br', 'own'])             # its own bonnet stays
        self.assertEqual(o['off'], ['bf', 'body', 'br'])                     # taken off in the editor
        self.assertEqual(o['other'], ['body'])                              # another car: as its files say
        self.assertEqual((o['pic'], o['picOther']), (['0', '6', '6'], '5'))

    def test_card_picture(self):
        i = APP.index('  function gaCarKey(')
        fn = APP[i:APP.index('\n  }\n', i) + 4]
        js = fn + """
let G3D_MOD_SYNC = {closestConfig: () => '5', pictureConfig: (h, n) => (h === '615872f5' && n === '5' ? '6' : n)};
const S = {models3d: {manifest: {garage: {'615872f5': {}}, carpics: {configs: {'615872f5': new Set(['5', '6'])}, models: {}, police: {},
  standouts: {'615872f5:69ac6a85': '615872f5/5'}}}}};
console.log(JSON.stringify([gaCarKey(null, null, {model: '615872f5', mods: {words: ['1']}}),
  gaCarKey(null, {model: '615872f5', preset: '69ac6a85'})]));"""
        r = nodescript.run(['node', '-e', js], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout), ['615872f5/6', '615872f5/5'])   # a Standout Vehicle keeps its own picture (its paint and rims)


if __name__ == '__main__':
    unittest.main()

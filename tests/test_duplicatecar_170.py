"""Duplicate on a car's Share menu (1.70.0; 99rpdt47 on Discord: "is there a way to duplicate cars in sg?"): the car's own
code, read in Import a shared car, without copying and pasting it by hand. And Find a feature knows the words for it."""
import json
import pathlib
import shutil
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import nodescript  # noqa: E402
import test_findwords_169 as fw  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]
NODE = r"""
const src = require('fs').readFileSync(process.argv[2], 'utf8');
const cut = (a, b) => { const i = src.indexOf(a); if (i < 0) throw new Error(a); return src.slice(i, src.indexOf(b, i) + b.length); };
const S = {slot: 'f', state:{selectionId:'first'}, ga: {sub: 'mine'}, garage: {f: {vehicles: []}}}, VSH = {file: 'f', text: 'old', cars: null}, log = [];
let answer = null;
const ic = () => '', esc = x => x, T = x => x, slotOf = () => ({file: 'f'}), gaIndex = () => ({}), gaDraft = () => ({}), gaCount = () => 1, gaEdit = () => ({mods: 1});
const vshReset = f => { VSH.file = f; VSH.text = ''; }, vshSays = c => 'no: ' + c, toast = (t, k) => log.push(['toast', t, k]), $ = () => null;
const api = async (u, body) => { log.push([u, body]); return answer; }, vshRead = async (f, kind, text) => { log.push(['read', f, kind, text, S.ga.sub, VSH.text]); };
eval(cut('  function creationButton(', '\n  }\n') + '\n' + cut('  const vshMenu = ', '</div></details>`;') + '\n' + cut('  async function onVsh(a, b) {', '\n  }\n') + '\nglobalThis.go = onVsh; globalThis.menu = vshMenu;');
(async () => {
  const b = {dataset: {key: '0000abcd'}, closest: () => null}, out = {menu: menu('0000abcd', 'Toros')};
  answer = {cars: [{code: 'SGV2-abc', label: 'Toros'}]};
  await go('vsh-dup', b); out.good = log.splice(0); out.sub = S.ga.sub;
  answer = {cars: [{code: 'SGV2-abc', editsLeftOut: true}], edits: 'x'};
  await go('vsh-dup', b); out.left = log.splice(0);
  S.ga.sub = 'mine'; answer = {refused: 'no_record'};
  await go('vsh-dup', b); out.bad = log.splice(0); out.badSub = S.ga.sub;
  answer = {cars: [{code: 'SGV2-stale', label: 'Toros'}]};
  const pending = go('vsh-dup', b);
  S.state.selectionId = 'new-save';
  await pending;
  out.stale = log.splice(0); out.staleSub = S.ga.sub;
  answer = {cars: [{code: 'SGV2-first', label: 'Toros'}]};
  const first = go('vsh-dup', b);
  answer = {cars: [{code: 'SGV2-last', label: 'Toros'}]};
  await Promise.all([first, go('vsh-dup', b)]);
  out.rapid = log.filter(x=>x[0]==='read').map(x=>x[3]);
  console.log(JSON.stringify(out));
})();
"""


class Duplicate(unittest.TestCase):
    @unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
    def test_the_button_reads_the_cars_code_in_the_share_tab(self):
        r = nodescript.run(['node', '-e', NODE, 'x', str(ROOT / 'ui' / 'app.js')], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        out = json.loads(r.stdout)
        self.assertIn('data-act="vsh-dup" data-key="0000abcd"', out['menu'])
        self.assertIn('<span>Duplicate</span>', out['menu'])
        self.assertEqual(out['good'], [['/api/garage/share', {'file': 'f', 'key': '0000abcd', 'garage': {'mods': 1}}],   # with the changes made here
                                       ['read', 'f', 'code', 'SGV2-abc', 'share', 'SGV2-abc']])
        self.assertEqual(out['sub'], 'share')
        self.assertEqual([x[0] for x in out['left']], ['/api/garage/share', 'read', 'toast'])   # and says when they couldn't be in it
        self.assertEqual(out['bad'][1:], [['toast', 'no: no_record', 'error']])
        self.assertEqual(out['badSub'], 'mine')
        self.assertEqual([x[0] for x in out['stale']], ['/api/garage/share'])
        self.assertEqual(out['staleSub'], 'mine')
        self.assertEqual(out['rapid'], ['SGV2-last'])

    def test_find_a_feature_knows_it(self):
        for q, r in fw.search(['duplicate car', 'copy car', 'clone vehicle', 'dupe']).items():
            self.assertIn('Duplicate a car', json.dumps(r[:3]), q)


if __name__ == '__main__':
    unittest.main()

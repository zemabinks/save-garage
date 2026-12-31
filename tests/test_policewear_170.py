"""The new Wardrobe's Police section and its studio look (1.70.0). ui/wardrobe/police-list.js is made by
tools/gen_policewear.py from data Save Garage ships; every uniform and every piece in it goes through the Outfit editor's
own check for its character (nothing refused, a way of wearing it the game knows), and is written, on the synthetic save.
The page: the four tabs, each view its own root, and in the 3D view tall boots stay on under long trousers."""
import json
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import synth  # noqa: F401,E402  (puts engine/ on the path)
import outfiteditor as X  # noqa: E402
import savedit  # noqa: E402
import test_outfits as T  # noqa: E402
from test_wardrobe3d_studio import Sandbox, node  # noqa: E402

NODE = shutil.which('node')
EMPTY = '563e915a'
src = lambda f: (ROOT / f).read_text('utf-8')  # noqa: E731


def lists():
    text = src('ui/wardrobe/police-list.js')
    rows = lambda name: json.loads('[' + re.search(r'export const %s = Object\.freeze\(\[\n(.*?)\n\]\);' % name, text, re.S)[1]  # noqa: E731
                                   .replace("\\'", '\u2019').replace('"', '\\"').replace("'", '"').rstrip(',') + ']')
    return rows('SETS'), rows('PIECES')


def edit(who, kits):
    return {who: {'allowUntested': True, 'slots': {EMPTY: {'kits': kits, 'label': 'cbe62f7c', 'allowUnwritten': True}}}}


class List(unittest.TestCase):
    def test_made_by_its_generator(self):
        r = subprocess.run([sys.executable, '-I', 'tools/gen_policewear.py', '--check'], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_uniforms_can_be_written(self):
        sets, _ = lists()
        self.assertGreaterEqual(len(sets), 43)
        self.assertEqual({s[1] for s in sets}, {'lucia', 'jason'})
        b = T.save()
        for sid, who, name, kits in sets:
            with self.subTest(sid):
                self.assertEqual(len({k for k, _ in kits}), len(kits), 'a piece twice')
                codes = X.check_pieces(b, edit(who, kits))[who][EMPTY]
                self.assertFalse({k: v for k, v in codes.items() if set(v) - {'unwritten_garment', 'untested_state'}})
                out, _log = savedit.apply(b, {'outfitEditor': edit(who, kits)})
                self.assertNotEqual(out, b)

    def test_pieces_can_be_written(self):
        _, pieces = lists()
        self.assertGreater(len(pieces), 350)
        self.assertEqual(len({(p[0], p[1]) for p in pieces}), len(pieces))
        b = T.save()
        for h, who, state, _group, name, _worn in pieces:
            with self.subTest(h):
                self.assertTrue(name)
                self.assertNotRegex(name, r'_|^[0-9a-f]{8}$')
                codes = X.check_pieces(b, edit(who, [[h, state]]))[who][EMPTY][h]
                self.assertFalse(set(codes) - {'unwritten_garment', 'untested_state'}, codes)

    def test_pieces_come_with_drawing_data(self):
        """Save places a piece's own drawing data (npcwear.py) for all but the few that are Lucia's and Jason's own clothes."""
        import npcwear
        _, pieces = lists()
        without = {p[0] for p in pieces if p[0] not in npcwear.PIECES and npcwear._entry(p[0]) is None}
        self.assertLessEqual(len(without), 13)
        self.assertEqual({h: npcwear.PIECES[h]['who'] for h, who, *_ in pieces if h in npcwear.PIECES},
                         {h: who for h, who, *_ in pieces if h in npcwear.PIECES})

    def test_groups_are_the_pages(self):
        _, pieces = lists()
        shown = re.search(r'POLICE_FILTERS = Object\.freeze\(\[(.*?)\]\);', src('ui/wardrobe/browse-other.js'), re.S)[1]
        self.assertFalse({p[3] for p in pieces} - set(re.findall(r"\['(\w+)',", shown)))


class Page(unittest.TestCase):
    def test_tabs(self):
        s = src('ui/wardrobe/index.js')
        self.assertIn("src('police', 'Police'", s)
        self.assertIn('ctx.sourceChanged', s)
        self.assertIn('data-wdx-src="police"', src('ui/wardrobe/browse.js'))          # a phone's own switch

    def test_each_view_has_its_own_root(self):
        # NPC clothes opened before Police: Police drew into the NPC tab's page
        s = src('ui/wardrobe/browse-other.js')
        self.assertIn('box = el.lastElementChild;', s)
        self.assertNotIn("box = el.querySelector('[data-wdx-oc-root]')", s)

    def test_a_uniform_goes_on_whole(self):
        self.assertIn('allowUnwritten: true, untested: true', src('ui/wardrobe/browse-other.js'))
        self.assertIn('x.untested === true ? {allowUntested: true}', src('ui/wardrobe/builder.js'))

    def test_translated(self):
        for f in sorted((ROOT / 'ui/i18n').glob('*.json')):
            d = json.loads(f.read_text('utf-8'))
            for k in ['Uniforms', 'Search police wear', 'Vests and armor'] + [s[2] for s in lists()[0] if s[2] != 'SWAT']:
                self.assertIn(k, d, f.name)


@unittest.skipUnless(NODE, 'Node.js is not installed')
class Boots(unittest.TestCase):
    def test_boots_stay_on_under_long_trousers(self):
        with Sandbox() as d:
            out = node('''
globalThis.window = globalThis; globalThis.location = {href: 'http://127.0.0.1/', origin: 'http://127.0.0.1'};
const THREE = await import('three');
const V = await import('./viewer3d.js');
// four triangles, three of them in region 1, which the trousers hide on that layer
const mesh = layer => { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(new Array(36).fill(0), 3));
  g.setAttribute('color_1', new THREE.BufferAttribute(Uint8Array.from([1, 1, 1, 1, 1, 1, 1, 1, 1, 2, 2, 2]), 1, true)); g.setIndex([...Array(12).keys()]);
  const m = new THREE.Mesh(g, new THREE.MeshBasicMaterial()); m.userData.sgLayer = layer; return m; };
const run = layer => {
  const base = new THREE.Group(), it = mesh(layer);
  const fake = Object.create(V.Viewer.prototype);
  Object.assign(fake, {root: new THREE.Group(), slots: new Map(), parts: new Map(), lit: null, render() {}, frame() {}, clear() {}});
  fake.useBase(base);
  fake.slots.set('it', {root: it, hides: []}); fake.slots.set('trousers', {root: mesh('64b4d967'), hides: [[layer, '0'.repeat(63) + '1']]});
  fake.cull(false);
  return {visible: it.visible, left: it.geometry.drawRange.count};
};
console.log(JSON.stringify({boots: run('bf1f8f5f'), shoes: run('6593dc29'), shirt: run('15793985')}));''', cwd=d)
        self.assertEqual(out['shirt']['left'], 3, 'the mask hides three of four triangles')
        self.assertEqual(out['boots'], {'visible': True, 'left': 3})
        self.assertEqual(out['shoes'], {'visible': True, 'left': 3})
        self.assertFalse(out['shirt']['visible'], 'a shirt covered mostly still goes whole')


if __name__ == '__main__':
    unittest.main()

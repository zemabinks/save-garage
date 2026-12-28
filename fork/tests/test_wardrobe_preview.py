"""Wardrobe regressions using synthetic Three.js meshes and disposable outfit slots."""
import sys
import unittest
from pathlib import Path

TESTS = Path(__file__).resolve().parents[2] / 'tests'
sys.path.insert(0, str(TESTS))
try:
    from test_wardrobe3d_viewer import NODE, WD, Sandbox, node
finally:
    sys.path.pop(0)


STAGE = r"""
import assert from 'node:assert/strict';
import * as T from 'three';
import {create} from './wardrobe/viewer.js';
globalThis.window = globalThis;
globalThis.location = new URL('http://127.0.0.1/');
globalThis.requestAnimationFrame = queueMicrotask;
const V = await import('./viewer3d.js');

function bone(parent, name, x, y, z) {
  const b = new T.Bone();
  b.name = name;
  b.position.set(x, y, z);
  parent.add(b);
  return b;
}
function model(name, sole = 0) {
  const group = new T.Group(), root = bone(group, 'SKEL_ROOT', 0, 0, 0);
  const ankle = bone(root, 'SKEL_L_Foot', 0, .1, 0), toe = bone(root, 'SKEL_L_Toe0', 0, .02, .18);
  const g = new T.BufferGeometry();
  g.setAttribute('position', new T.Float32BufferAttribute([0, sole, .18, -.03, 0, 0, .03, .25, 0], 3));
  g.setAttribute('skinIndex', new T.Uint16BufferAttribute([2,0,0,0, 1,0,0,0, 0,0,0,0], 4));
  g.setAttribute('skinWeight', new T.Float32BufferAttribute([1,0,0,0, 1,0,0,0, 1,0,0,0], 4));
  const mesh = new T.SkinnedMesh(g, new T.MeshStandardMaterial());
  mesh.name = name;
  group.add(mesh);
  group.updateMatrixWorld(true);
  mesh.bind(new T.Skeleton([root, ankle, toe]));
  return group;
}
const body = model('skin'), skin = body.getObjectByName('skin'), root = body.getObjectByName('SKEL_ROOT');
skin.material.userData.sg_skin = true;
bone(root, 'SKEL_Head', 0, 1.6, 0);
bone(root, 'SKEL_L_Hand', .55, 1.3, 0);
const arm = bone(root, 'SKEL_R_Forearm', -.3, 1.3, 0);
bone(arm, 'SKEL_R_Hand', -.25, 0, .08);
const files = new Map(), items = {}, errors = [];
const source = (url, obj) => { files.set(url, obj); return {url}; };
const manifest = {chars: {lucia: {base: {web: source('body.glb', body)}}}, items: {lucia: items}};

// Leave Viewer.useBase, putSlot, renameSlot, culling and setStance intact. No DOM, WebGL or downloads.
function Viewer(_, options) {
  return Object.assign(Object.create(V.Viewer.prototype), options, {
    root: new T.Group(), scene: new T.Scene(), camera: new T.PerspectiveCamera(), slots: new Map(), parts: new Map(),
    renderer: {getDrawingBufferSize: v => v.set(320, 480)},
    controls: {target: new T.Vector3(), update() {}, addEventListener() {}},
    parse: obj => obj, render() {}, frame() {}, wake() {}, dispose() { this.clear(); }
  });
}
const host = {models3d: () => ({manifest}), quality: () => 'hd',
  viewerModule: () => ({...V, Viewer, fetchModel: src => files.get(src.url)})};
const wardrobe = create({host, bus: {emit(n, data) { if (n === 'error') errors.push(data); }}});
wardrobe.mount({});
await wardrobe.setCharacter('lucia');
assert.deepEqual(errors, []);
const v = wardrobe.three().viewer;
const drain = () => new Promise(setImmediate);
async function finishFades() {
  v.onTick(performance.now() + 2000);
  await drain();
}
"""

LAYERS = r"""
v.setTier = q => { v.quality = q; };  // no WebGL swap chain in this fixture
function indexed(name) {
  const obj = model(name), g = obj.getObjectByName(name).geometry;
  g.setIndex([0, 1, 2]);
  g.computeVertexNormals();
  return source(name + '.glb', obj);
}
const top = {id: 'aaaaaaaa'}, jacket = {id: 'bbbbbbbb'};
items[top.id] = {slot: 'top', layer: 'top', src: {web: indexed('shirt')}};
items[jacket.id] = {slot: 'jacket', layer: 'jacket', hides: [['top', '01']], src: {web: indexed('coat')}};
const slot = id => v.slots.get(id)?.root;
const temp = top.id + '#hd';
async function startFade() {
  items[top.id].src.hd = indexed('detailed');
  await wardrobe.dress([top, jacket]);
  await drain();
  assert.ok(slot(temp).getObjectByName('detailed'));
}
// Stop at the real frame boundary between building the outer shell and
// reading the inner geometry. Releasing a copy clears its shared attributes.
async function pauseCover(mesh) {
  const inner = mesh.geometry;
  const outer = slot(jacket.id).getObjectByName('coat').geometry;
  const resume = await new Promise(resolve => { globalThis.requestAnimationFrame = resolve; });
  globalThis.requestAnimationFrame = queueMicrotask;
  assert.ok(outer.getAttribute('position').sgShell);
  assert.ok(inner.getAttribute('position'));
  return async () => {
    assert.equal(inner.getAttribute('position'), undefined);
    resume();
    await drain();
    assert.deepEqual(errors, []);
  };
}
"""


SHELF = r"""
import assert from 'node:assert/strict';
import {create} from './wardrobe/looks.js';
let who = 'lucia';
const memory = new Map(), id = 'save:current';
const ctx = {
  host: {who: () => who},
  local: {getItem: k => memory.get(k), setItem: (k, v) => memory.set(k, v)},
  data: {saveOutfits: w => [{id, who: w, source: 'save', name: 'Wearing now',
    outfit: {who: w, pieces: [{id: w === 'lucia' ? 'aaaaaaaa' : 'bbbbbbbb'}]}}]},
  viewer: {dress() {}, renderTo: () => who}
};
const looks = create(ctx);
const current = async () => (await looks.list('save'))[0];
"""


@unittest.skipUnless(NODE, 'Node.js is not installed')
class WardrobeShelf(unittest.TestCase):
    def test_open_garment_uses_new_quality_when_retried(self):
        app = (WD.parent / 'app.js').read_text(encoding='utf-8')
        tier = app[app.index('  const m3dTier ='):].splitlines()[0]
        lookup = app[app.index('  function m3dFor('):app.index('  function m3dGarmentText(')]
        result = node(tier + lookup + """
let quality = 'hd';
const m3dQuality = () => quality;
const shirt = {src: {web: 'small', hd: 'large'}};
const items = {lucia: {shirt}, jason: {}};
const S = {models3d: {manifest: {items}}, wd: {who: 'lucia'}};
const preview = m3dFor('garment', 'shirt'), sequence = [preview.src];
for (quality of ['web', 'simple', 'hd']) sequence.push(preview.src);
console.log(JSON.stringify(sequence));
""")
        self.assertEqual(result, ['large', 'small', 'small', 'large'])

    def check_shelf(self, script):
        with Sandbox() as d:
            (d / 'wardrobe').symlink_to(WD, target_is_directory=True)
            node(SHELF + script + '\nlooks.dispose(); console.log("true");', cwd=d)

    def test_pictures_stay_with_the_character_in_a_shared_save_slot(self):
        self.check_shelf("""
globalThis.createImageBitmap = person => ({width: 3, height: 4, person});
globalThis.document = {createElement: () => {
  let person;
  return {getContext: () => ({drawImage: bmp => { person = bmp.person; }}),
    toDataURL: () => 'data:image/webp;base64,' + Buffer.from(person).toString('base64')};
}};
const pictures = [];
for (who of ['lucia', 'jason']) {
  assert.equal((await current()).thumb, null);
  assert.equal(await looks.makePictures([await current()]), 1);
  pictures.push((await current()).thumb.url);
}
assert.notEqual(...pictures);
who = 'lucia';
assert.equal((await current()).thumb.url, pictures[0]);
assert.equal(await looks.makePictures([await current()]), 0);
assert.equal(memory.size, 0);
""")

    def test_make_pictures_waits_for_the_selected_character(self):
        self.check_shelf("""
let release;
const frames = [];
ctx.viewer.renderTo = () => { frames.push(onStage); return onStage; };
globalThis.createImageBitmap = () => ({width: 3, height: 4});
globalThis.document = {createElement: () => ({
  getContext: () => ({drawImage() {}}), toDataURL: () => 'data:image/webp;base64,AAAA'
})};
let onStage = 'lucia';
who = 'jason';
ctx.dressing = {ready: new Promise(resolve => { release = resolve; })};
const pending = looks.makePictures([await current()]);
await new Promise(setImmediate);
assert.deepEqual(frames, [], 'The old model must not be used for the new shelf');
onStage = 'jason';
release(true);
assert.equal(await pending, 1);
assert.deepEqual(frames, ['jason']);
who = 'lucia';
ctx.dressing = {ready: Promise.resolve(false)};
assert.equal(await looks.makePictures([await current()]), 0);
assert.deepEqual(frames, ['jason']);
""")

    def test_favouriting_the_same_slot_for_each_character(self):
        self.check_shelf("""
looks.favourite('look', await current());
who = 'jason';
assert.equal(looks.isFavourite('look', id), false);
looks.favourite('look', await current());
for (const w of ['lucia', 'jason']) assert.deepEqual(looks.favourites('look', w), [id]);
looks.favourite('look', id, false);
assert.equal(looks.isFavourite('look', id, 'lucia'), true);
assert.equal(looks.isFavourite('look', id, 'jason'), false);
""")

    def test_recent_looks_keep_both_characters_in_a_shared_slot(self):
        self.check_shelf("""
for (who of ['lucia', 'jason', 'lucia']) looks.wear(await current());
for (const w of ['lucia', 'jason']) {
  const recent = await looks.list('recent', w);
  assert.deepEqual(recent.map(l => [l.who, l.id]), [[w, id]]);
}
""")


@unittest.skipUnless(NODE, 'Node.js is not installed')
class WardrobePreview(unittest.TestCase):
    def check_stage(self, script):
        with Sandbox() as d:
            (d / 'wardrobe').symlink_to(WD, target_is_directory=True)
            errors = node(STAGE + script + '\nwardrobe.dispose(); console.log(JSON.stringify(errors));', cwd=d)
        self.assertEqual(errors, [])

    def test_close_beard_retains_fine_strands_and_motion_budget(self):
        self.check_stage("""
const H = await import('./wardrobe/viewer-hair.js');
const camera = new T.PerspectiveCamera(45, 1, .01, 50);
const g = new T.BufferGeometry(), material = H.hairMaterial(T, H.sharedUniforms(T), {spec: .8});
const mesh = new T.Mesh(g, material), u = material.uniforms;
g.boundingSphere = new T.Sphere(new T.Vector3(0, 0, -1), .05);
g.userData.sgLod = {on: true, w: .0001, strands: 10000, cap: .6, K: 1,
  cum: Uint32Array.from({length: 10001}, (_, i) => i * 3)};
u.sgRes.value.set(540, 640);
mesh.userData.sgHair = 'beard';
let fine = false;
const lod = H.hairLod(T, () => fine);
const draw = () => lod.call(mesh, null, null, camera, g, material);
const original = draw();
assert(original < .15 && u.sgLodWidth.value > 7);
fine = true;
assert.equal(draw(), .6);
assert.equal(g.instanceCount, 18000);
assert(u.sgSpec.value < .5);
u.sgStochastic.value = 1;
assert.equal(draw(), 1);
assert.equal(g.instanceCount, 30000);
assert.equal(u.sgLodWidth.value, 1);
fine = false;
assert.equal(draw(), original);
assert.equal(u.sgSpec.value, .8);
fine = true;
mesh.userData.sgHair = 'hair';
assert.equal(draw(), original);
""")

    def test_hd_garment_replaces_web_without_paint_hook(self):
        self.check_stage("""
const id = 'aaaaaaaa';
items[id] = {slot: 'top', src: {web: source('web.glb', model('web')), hd: source('hd.glb', model('hd'))}};
await wardrobe.dress([{id}]);
const web = v.slots.get(id).root;
assert.ok(web.getObjectByName('web'));
await new Promise(setImmediate);  // drain the model queue, then finish the fade in one frame
v.onTick(performance.now() + 2000);
await new Promise(setImmediate);
assert.deepEqual([...v.slots.keys()], [id]);
const hd = v.slots.get(id).root;
assert.equal(web.parent, null);
assert.equal(hd.parent, v.base.root);
assert.ok(hd.getObjectByName('hd')?.visible);
assert.equal(hd.getObjectByName('hd').skeleton.bones[0], v.base.bones.get('SKEL_ROOT'));
""")

    def test_switch_character_during_coverage(self):
        self.check_stage(LAYERS + """
manifest.chars.jason = {base: manifest.chars.lucia.base};
await wardrobe.dress([top, jacket]);
await drain();
const resume = await pauseCover(slot(top.id).getObjectByName('shirt'));
await wardrobe.setCharacter('jason');
assert.equal(wardrobe.three().viewer, v);
await resume();
assert.equal(v.slots.size, 0);
""")

    def test_remove_fading_hd_piece_during_coverage(self):
        self.check_stage(LAYERS + """
await startFade();
await wardrobe.dress([jacket]);
await drain();
const resume = await pauseCover(slot(temp).getObjectByName('detailed'));
await finishFades();
await resume();
assert.deepEqual([...v.slots.keys()], [jacket.id]);
""")

    def test_switch_base_to_web_during_coverage(self):
        self.check_stage(LAYERS + """
manifest.chars.lucia.base.hd = indexed('skinHD');
manifest.chars.lucia.layers = {skinHD: 'top'};
await wardrobe.dress([jacket]);
await drain();
await finishFades();
const old = v.base.root.getObjectByName('skinHD');
const done = wardrobe.setQuality('web');
await drain();
assert.ok(v.base.root.getObjectByName('skin'));
const resume = await pauseCover(old);
await finishFades();
await done;
await resume();
""")

    def test_rewear_during_fade_keeps_the_new_hd_piece(self):
        self.check_stage(LAYERS + """
await startFade();
const first = slot(temp);
await wardrobe.dress([jacket]);
await wardrobe.dress([top, jacket]);
await drain();
const fresh = slot(temp);
assert.ok(fresh && fresh !== first);
await finishFades();
assert.ok(slot(top.id) === fresh);
assert.ok(fresh.parent);
assert.equal(slot(temp), undefined);
""")

    def test_removal_during_web_fade_cannot_resurrect_a_piece(self):
        self.check_stage(LAYERS + """
await startFade();
await finishFades();
const done = wardrobe.setQuality('web');
await drain();
assert.ok(slot(temp).getObjectByName('shirt'));
await wardrobe.dress([jacket]);
await finishFades();
await done;
assert.deepEqual([...v.slots.keys()], [jacket.id]);
""")

    def test_reverse_quality_mid_fade(self):
        for quality in ('web', 'hd'):
            with self.subTest(quality=quality):
                self.check_stage(LAYERS + f"const quality = '{quality}';\n" + """
await startFade();
if (quality === 'hd') await finishFades();
const original = slot(top.id);
const prior = quality === 'hd' ? wardrobe.setQuality('web') : null;
await drain();
assert.ok(slot(temp));
await wardrobe.setQuality(quality);
await finishFades();
await prior;
assert.ok(slot(top.id) === original);
assert.equal(slot(temp), undefined);
assert.equal(original.userData.sgU.sgFade.value, 1);
assert.equal(original.userData.sgU.sgFadeSide.value, 0);
""")

    def test_web_return_recomputes_coverage_for_the_new_mesh(self):
        self.check_stage(LAYERS + """
await startFade();
await finishFades();
const hd = slot(top.id);
const done = wardrobe.setQuality('web');
await drain();
const web = slot(temp);
await finishFades();
await done;
assert.ok(slot(top.id) === web && web.parent === v.base.root);
assert.equal(hd.parent, null);
assert.equal(slot(temp), undefined);
const shirt = web.getObjectByName('shirt');
if (!shirt.userData.sgCover) await new Promise((resolve, reject) => {
  const cull = v.cull.bind(v);
  const timer = setTimeout(() => reject(new Error('No coverage for new shirt')), 3000);
  v.cull = draw => {
    cull(draw);
    if (shirt.userData.sgCover) { clearTimeout(timer); resolve(); }
  };
});
assert.equal(shirt.userData.sgCover.length, shirt.geometry.getAttribute('position').count);
""")

    def test_switch_character_before_old_hair_fade_finishes(self):
        self.check_stage("""
manifest.chars.jason = {base: manifest.chars.lucia.base, hair: {
  web: source('web.glb', model('hair-a')), hd: source('hd.glb', model('hair-detailed'))
}};
manifest.chars.lucia.hair = {web: source('hair.glb', model('hair-b'))};
await wardrobe.setCharacter('jason');
await drain();
assert.ok(v.slots.has('base-hair#n'));
await wardrobe.setCharacter('lucia');
const fresh = v.slots.get('base-hair').root;
assert.ok(fresh.getObjectByName('hair-b'));
await finishFades();
assert.ok(v.slots.get('base-hair')?.root === fresh);
assert.ok(fresh.parent);
""")

    def test_hd_head_keeps_the_animated_bones_only_when_bind_poses_match(self):
        self.check_stage("""
const head = v.base.bones.get('SKEL_Head');
head.rotation.z = .19;                                // breathing or the current stance
const face = (height) => {
  const piece = model('face');
  const base = piece.getObjectByName('SKEL_ROOT');
  const skull = bone(base, 'SKEL_Head', 0, height, 0);
  const mesh = piece.getObjectByName('face');
  piece.updateMatrixWorld(true);
  mesh.bind(new T.Skeleton([base, skull, piece.getObjectByName('SKEL_L_Toe0')]));
  assert.equal(v.bindToBase(piece), true);
  return mesh.skeleton.getBoneByName('SKEL_Head');
};
assert.equal(face(1.6), head);                        // name, parent and rest all match
assert.notEqual(face(1.64), head);                     // genuinely different rig remains independent
""")

    def test_heel_guid_after_slash_selects_heels_stance(self):
        self.check_stage("""
const {HEELS} = await import('./wardrobe/viewer-stances.js');
const id = 'bbbbbbbb';
items[id] = {slot: 'feet', src: {web: source(`shoes/${HEELS.high[0]}.glb`, model('heel', -.08))}};
await wardrobe.dress([{id}]);
assert.equal(wardrobe.stats().pose, 'heels');
wardrobe.setHidden(id, true);
assert.equal(wardrobe.stats().pose, 'idle');
""")

    def test_heel_fit_restores_skin_and_preserves_cached_buffers(self):
        self.check_stage("""
const id = 'bbbbbbbb', g = v.base.root.getObjectByName('skin').geometry;
const cached = skin.geometry.attributes.position, original = [...cached.array];
assert.equal(g.attributes.position, cached);
// A variant missing from the heel list still has a measurable sole.
items[id] = {slot: 'feet', src: {web: source('shoes/variant.glb', model('heel', -.08))}};
await wardrobe.dress([{id}]);
const fitted = [...g.attributes.position.array];
assert.ok(fitted[1] < -.04 && fitted[1] > -.08, 'toe sits inside the shoe above the sole');
assert.deepEqual(fitted.slice(6), original.slice(6), 'the shin stays put');
assert.deepEqual([...cached.array], original);
wardrobe.setHidden(id, true);
assert.deepEqual([...g.attributes.position.array], original);
wardrobe.setHidden(id, false);
assert.deepEqual([...g.attributes.position.array], fitted, 'no cumulative deformation');
await wardrobe.dress([]);
assert.deepEqual([...g.attributes.position.array], original);
// Three releases the attributes present at the geometry's dispose event.
await wardrobe.dress([{id}]);
const own = g.attributes.position;
assert.notEqual(own, cached);
let released;
g.addEventListener('dispose', () => { released = Object.values(g.attributes); });
v.clear();
assert.equal(released?.length, 1);
assert.equal(released[0], own);
assert.deepEqual([...cached.array], original);
""")

    def test_loose_bracelet_and_head_accessory_follow_their_bones(self):
        self.check_stage("""
function loose(id, slot, x, y, z) {
  const mesh = new T.Mesh(new T.BoxGeometry(.04, .04, .04));
  mesh.position.set(x, y, z);
  mesh.updateMatrix();
  items[id] = {slot, src: {web: source(id + '.glb', mesh)}};
}
loose('cccccccc', 'bracelet', -.55, 1.3, .08);
loose('dddddddd', 'accessory', 0, 1.6, .05);
await wardrobe.dress(Object.keys(items).map(id => ({id})));
function check() {
  for (const [id, name, dz] of [['cccccccc', 'SKEL_R_Hand', 0], ['dddddddd', 'SKEL_Head', .05]]) {
    const at = v.slots.get(id).root.getWorldPosition(new T.Vector3());
    const local = v.base.bones.get(name).worldToLocal(at);
    assert.ok(local.distanceTo(new T.Vector3(0, 0, dz)) < 1e-6, name);
  }
}
check();
const bracelet = v.slots.get('cccccccc').root, before = bracelet.getWorldPosition(new T.Vector3());
for (let t = 2000; t <= 4000; t += 100) v.onTick(t);
assert.ok(bracelet.getWorldPosition(new T.Vector3()).distanceTo(before) > 1e-5, 'the idle moved the wrist');
check();
""")


if __name__ == '__main__':
    unittest.main()

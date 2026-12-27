"""Wardrobe regressions using the real slot, pose and cache code with synthetic Three.js meshes."""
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
"""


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

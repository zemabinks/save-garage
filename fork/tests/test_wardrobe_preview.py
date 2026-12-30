"""Wardrobe regressions using synthetic Three.js meshes and disposable outfit slots."""
import json
import sys
import unittest
from pathlib import Path

TESTS = Path(__file__).resolve().parents[2] / 'tests'
sys.path.insert(0, str(TESTS))
try:
    import test_wardrobe3d_shell as shell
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
const stage = {host, bus: {emit(n, data) { if (n === 'error') errors.push(data); }}};
const wardrobe = create(stage);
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

VARIANTS = r"""
const id = '0000a0b0', a = '00000001', b = '00000002', c = '00000003', d = '00000004';
const low = source('low.glb', model('low')), high = source('high.glb', model('high', -.08));
const variants = {
  [a]: {web: low, tint: '#ff0000', layer: '11111111'},
  [b]: {web: high, tint: '#0000ff', layer: '22222222', hides: [['33333333', '01']]},
  [c]: {web: high, tint: '#00ff00', layer: '22222222', hides: [['33333333', '01']]},
  [d]: {web: high, tint: '#00ff00', layer: '22222222', hides: [['33333333', '01']]},
};
items[id] = {slot: 'feet', src: {web: low}, variants};
const dress = (state, hidden = false) => wardrobe.dress([{id, state, hidden}]);
const worn = () => v.slots.get(id);
const report = () => wardrobe.stats().variants.find(x => x.id === id);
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
    def test_character_picker_tracks_the_displayed_model_without_losing_focus(self):
        result = shell.Shell().run_shell("""
const preset = {id: 'sample', name: 'Sample'};
host.charLooks = () => ({experimental: true, who: {lucia: {presets: [preset]}}});
host.npcLook = () => ({id: preset.id, label: preset.name});
const stats = ctx.viewer.stats;
let model = '', modelNote = 'Showing Lucia.';
ctx.viewer.stats = () => ({...stats(), model, modelNote});
fire(root, 'click', q('.wdx-chars-b'));
const select = q('[data-wdx-model]');
select.focus();
out.first = q('[data-wdx-model-note]').textContent;
model = preset.id;
modelNote = '';
ctx.bus.emit('viewer:ready', {who: 'lucia'});
out.second = q('[data-wdx-model-note]').textContent;
out.focus = q('[data-wdx-model]') === select && globalThis.__focus === select;
out.hint = q('.wdx-ch-more').textContent;
out.staged = staged;
""")
        self.assertEqual((result['first'], result['second']), ('Showing Lucia.', ''))
        self.assertTrue(result['focus'])
        self.assertIn('3D model is available', result['hint'])
        self.assertIn('save your edits and load the save', result['hint'])
        self.assertNotIn('shows the character’s own look', result['hint'])
        self.assertEqual(result['staged'], [])

    def test_downplay_search_finds_the_existing_jason_look(self):
        sys.path.insert(0, str(TESTS.parent / 'engine'))
        try:
            import charlooks
        finally:
            sys.path.pop(0)
        preset = charlooks.PRESETS['jason', 'dwnply']
        self.assertEqual(preset['model'], 'cs_dwnply')
        row = {k: preset[k] for k in ('id', 'name', 'model')}
        row.update(charlooks.look_note(preset))
        self.assertNotIn('aka', charlooks.look_note(dict(preset, who='lucia')))
        sheet = (WD / 'index.js').read_text(encoding='utf-8')
        result = node(sheet[sheet.index('const CHARS_PAGE'):sheet.index('let charsTimer')] + """
const list = [%s, {id: 'other', name: 'Other', model: 'cs_other'}];
console.log(JSON.stringify(['Downplay', 'DWNPLY', 'cs_dwnply', 'downPLAY  cs_DWNPLY', 'Downplay other']
  .map(q => charsFind(list, q).map(p => p.id))));
""" % json.dumps(row))
        self.assertEqual(result, [['dwnply']] * 4 + [[]])

    def test_npc_outfit_rows_match_the_style_and_search_the_character_model(self):
        js = (WD.parent / 'app.js').read_text(encoding='utf-8')
        helpers = '\n'.join(line for line in js.splitlines() if line.startswith(
            ('  const AH_BASE =', '  const clFold =', '  const clModelKey =', '  const clModelHit =', '  const clAka =')))
        result = node(helpers + '\n' + js[js.index('  const NSW_KIND ='):js.index('  const nsBareOn =')] + """
const T = name => name;
const p = {id: 'actor', name: 'Actor', aka: 'Guest', model: 'cs_test_actor', wears: [
  'low|Café|||00000001.00000002:00000005 00000003',
  'high|Stage|||00000001.00000004:00000005 00000003',
  'plain|Standard|||00000001:00000005 00000003',
  'repeat|Repeated|||00000001.44e21c90:00000005 00000003'
]};
const matches = custom => nsWears(p).map(o => nsWearOn(o, {custom}));
const [low, high, plain, base] = nsWears(p).map(o => o.custom);
const find = q => nsWearList([p], null, '', q).map(o => o.id);
console.log(JSON.stringify({low: matches(low), high: matches([...high].reverse()), plain: matches(plain),
  base: matches(base), partial: matches([low[0]]), unrelated: matches([{...low[0], part: 'hair'}, low[1]]),
  queries: ['cs_TEST_actor guest', 'Actor cafe', 'guest stage', 'cs_test_actor absent'].map(find)}));
""")
        self.assertEqual(result['low'], [True, False, False, False])
        self.assertEqual(result['high'], [False, True, False, False])
        self.assertEqual(result['plain'], [False, False, True, True])
        self.assertEqual(result['base'], result['plain'])
        self.assertEqual(result['partial'], [False] * 4)
        self.assertEqual(result['unrelated'], [False] * 4)
        self.assertEqual(result['queries'], [['low', 'high', 'plain'], ['low'], ['high'], []])

    def test_explicit_wear_states_survive_full_and_split_catalogues(self):
        from tools import split_wardrobe_manifest as split

        # A wearable name, an item code and a row's position never identify a style.
        first = dict(character='lucia', item_id='0000a0b0', slot='feet', file='low.glb', wear_state='00000001')
        high = dict(first, file='high.glb', wear_state='00000002', hd={'file': 'hd/high.glb'},
                    drawable_hash='aabbccdd', layer='11111111', hides=[['22222222', '0f']],
                    colours_baked=False, preset_rgb='#224466')
        rows = [first, high, dict(high, character='jason', file='other.glb'),
                dict(first, wear_state='00000003', file='../escape.glb'),
                dict(first, wear_state='00000004'), dict(high, wear_state='00000004'),
                dict(first, wear_state='00000005', stand_in=True), dict(first, wear_state='bad'),
                dict(first, wear_state='00000006', slot='top'),
                dict(high, wear_state='00000007', preset_rgb=[240, 175, 199]),
                dict(first, wear_state='00000008', kind='body'), dict(first, wear_state='00000009')]
        # A stray row for another slot must not hide the full hairstyle behind its smaller stub.
        hair = dict(character='lucia', item_id='0000a0c0', slot='hair', file='stub.glb', bytes=10)
        hair_rows = [hair, dict(hair, file='whole.glb', bytes='80'), dict(hair, file='unknown.glb', bytes='?'),
                     dict(hair, slot='top', file='wrong.glb', bytes=200, wear_state='00000001')]
        manifest = dict(format='save-garage-web3d/1', garments=rows + hair_rows,
                        garments_by_item={'lucia:0000a0b0': list(range(len(rows) - 1)) + [str(len(rows) - 1)],
                                          'lucia:0000a0c0': list(range(len(rows), len(rows) + len(hair_rows))),
                                          'lucia:0000a0b0:extra': [len(rows) - 1]})
        docs, _ = split.build(manifest, split.engine_tables(), {}, 'test')
        app = (WD.parent / 'app.js').read_text(encoding='utf-8')
        start = app.index('  async function m3dManifest(base) {')
        reader = app[start:app.index('\n  }\n', start) + 4]
        checks = '\n'.join(line for line in app.splitlines() if line.startswith(('  const M3D_FILE =', '  const M3D_HEX =')))
        result = node(checks + reader + """
const raw = %s, split = %s, base = 'https://models.invalid/';
const m3dFetchJson = async url => url === base + 'manifest.json' ? raw : null;
const m3dErr = kind => Error(kind);
const full = await m3dManifest(base);
const {create} = await import(%s);
const results = [];
split.items['0000a0b0'].variants['000000ab'] = {w: ['../escape.glb', 10]};
split.items['0000a0b0'].variants['000000ac'] = {w: ['stand-in.glb', 10], sim: 1};
for (const mode of ['full', 'split', 'both']) {
  globalThis.fetch = async () => ({ok: mode !== 'full', status: 404, json: () => split});
  const host = {models3d: () => ({assets: {base}, manifest: mode === 'split' ? null : full})};
  const data = create({host});
  await data.load('lucia');
  const piece = data.item('0000a0b0', 'lucia');
  const hair = data.item('0000a0c0', 'lucia').m3d;
  results.push([piece.states, piece.m3d.web.url, piece.m3d.variants, hair.web.url, hair.variants]);
  data.dispose();
}
console.log(JSON.stringify(results));
""" % (json.dumps(manifest), json.dumps(docs['lucia']), json.dumps((WD / 'data.js').as_uri())))
        for states, url, variants, hair_url, hair_variants in result:
            self.assertEqual(hair_url, 'https://models.invalid/whole.glb')
            self.assertIsNone(hair_variants)
            self.assertEqual(states, [], 'preview files must not become wearable save choices')
            self.assertEqual(url, 'https://models.invalid/low.glb')
            self.assertEqual(set(variants), {'00000001', '00000002', '00000007'})
            self.assertEqual(variants['00000001']['web']['url'], url)
            detail = variants['00000002']
            self.assertEqual(detail['web']['url'], 'https://models.invalid/high.glb')
            self.assertEqual(detail['hd']['url'], 'https://models.invalid/hd/high.glb')
            self.assertEqual(detail['drawable'], 'aabbccdd')
            self.assertEqual(detail['layer'], '11111111')
            self.assertEqual(detail['hides'], [['22222222', '0f']])
            self.assertEqual(detail['tint'], '#224466')
            self.assertEqual(variants['00000007']['tint'], '#f0afc7')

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

    def test_changed_state_replaces_only_the_requested_item(self):
        self.check_stage(VARIANTS + """
const {dressPlan} = await import('./wardrobe/viewer.js');
const from = {id, state: a}, to = {id, state: b};
assert.deepEqual(dressPlan([from], [], [to]).add, [id]);
assert.deepEqual(dressPlan([], [from], [to]).stop, [id]);
assert.deepEqual(dressPlan([], [from], [to]).wait, []);
assert.deepEqual(dressPlan([], [to], [to]).wait, [id]);
await dress(a);
const original = worn().root;
assert.ok(original.getObjectByName('low'));
await dress(b);
assert.ok(worn().root.getObjectByName('high'));
assert.equal(original.parent, null);
assert.equal(worn().layer, '22222222');
assert.deepEqual(worn().hides, [['33333333', '01']]);
assert.equal(worn().root.getObjectByName('high').material.color.getHexString(), '0000ff');
const pos = worn().root.getObjectByName('high').geometry.getAttribute('position');
const beforeTint = worn().root;
await dress(c);
assert.equal(worn().root.getObjectByName('high').material.color.getHexString(), '00ff00');
assert.ok(worn().root === beforeTint, 'a colour change should keep the piece and its skeleton');
assert.equal(worn().root.getObjectByName('high').geometry.getAttribute('position'), pos);
const shared = worn().root;
await dress(d, true);
assert.equal(worn().root, shared);
assert.equal(worn().hidden, true);
assert.equal(report().shown, d);
assert.equal(report().requested, d);
await dress(a);
assert.ok(worn().root.getObjectByName('low'));
assert.deepEqual(worn().hides, []);
""")

    def test_unknown_state_keeps_last_valid_model_and_reports_the_difference(self):
        self.check_stage(VARIANTS + """
const missing = '00000005';
await dress(b);
const last = worn().root;
await dress(missing);
assert.equal(worn().root, last);
assert.equal(report().requested, missing);
assert.equal(report().shown, b);
assert.equal(report().status, 'unavailable');
await wardrobe.dress([]);
await dress(missing);
assert.equal(worn(), undefined);
assert.equal(report().shown, null);
await dress(a);
assert.equal(report().status, 'exact');
delete items[id].variants;
await dress(b);
assert.equal(report().shown, null);
assert.equal(report().status, 'unverified');
assert.ok(worn().root.getObjectByName('low'));
""")

    def test_default_style_tracks_the_builder_without_staging_a_write(self):
        self.check_stage(VARIANTS + """
let state = b;
stage.builder = {target(who) {
  assert.equal(who, 'lucia');
  return {kits: [[id, state]]};
}};
const pieces = [{id, state: null}];
await wardrobe.dress(pieces);
assert.ok(worn().root.getObjectByName('high'));
assert.equal(report().shown, b);
state = a;
await wardrobe.dress(pieces);
assert.ok(worn().root.getObjectByName('low'));
assert.equal(report().requested, a);
assert.deepEqual(pieces, [{id, state: null}]);
delete items[id].variants;
await wardrobe.dress(pieces);
assert.deepEqual(report(), {id, requested: a, shown: null, status: 'unverified'});
""")

    def test_failed_replacement_preserves_the_original_and_can_retry(self):
        self.check_stage(VARIANTS + """
await dress(a);
const original = worn().root;
let fail = true;
v.parse = obj => {
  if (fail && obj === files.get('high.glb')) throw Error('unreadable synthetic shoe');
  return obj;
};
await dress(b);
assert.equal(errors.length, 1);
assert.equal(errors.shift().garment, true);
assert.equal(worn().root, original);
assert.deepEqual(report(), {id, requested: b, shown: a, status: 'failed'});
fail = false;
await dress(b);
assert.deepEqual(report(), {id, requested: b, shown: b, status: 'exact'});
""")

    def test_empty_style_keeps_the_worn_mesh_and_can_recover(self):
        self.check_stage(VARIANTS + """
await dress(a);
const original = worn().root;
const empty = model('empty');
const geometry = empty.getObjectByName('empty').geometry;
geometry.setIndex([]);
let disposed = false;
geometry.addEventListener('dispose', () => { disposed = true; });
files.set(high.url, empty);
await dress(b);
assert.ok(worn().root === original, 'an empty index replaced the working shoe');
assert.deepEqual(report(), {id, requested: b, shown: a, status: 'failed'});
assert.equal(errors.length, 1);
assert.equal(errors.shift().garment, true);
assert.ok(disposed);
files.set(high.url, model('recovered'));
await dress(b);
assert.ok(worn().root.getObjectByName('recovered'));
assert.equal(report().status, 'exact');
""")

    def test_repaired_download_at_the_same_url_replaces_a_broken_style(self):
        self.check_stage(VARIANTS + """
await dress(a);
const original = worn().root, broken = new ArrayBuffer(12), repaired = new ArrayBuffer(32);
let reads = 0;
globalThis.fetch = async () => ({ok: true, headers: new Map(), arrayBuffer: () => reads++ ? repaired : broken});
v.parse = obj => obj === repaired ? model('replacement') : V.Viewer.prototype.parse.call(v, obj);
files.set(high.url, await V.fetchModel(high));
await dress(b);
assert.ok(worn().root === original);
assert.equal(report().status, 'failed');
assert.equal(errors.shift().code, 'bad');
files.set(high.url, await V.fetchModel(high));
await dress(b);
assert.equal(reads, 2, 'the rejected file was still in the byte cache');
assert.equal(report().status, 'exact');
assert.ok(worn().root.getObjectByName('replacement'));
assert.deepEqual(errors, []);
""")

    def test_only_visible_draw_ranges_can_replace_a_style(self):
        self.check_stage(VARIANTS + """
await dress(a);
const original = worn().root;
const hidden = model('hidden');
hidden.visible = false;
const partial = model('partial');
partial.getObjectByName('partial').geometry.setDrawRange(1, 2);
partial.add(hidden);
files.set(high.url, partial);
await dress(b);
assert.ok(worn().root === original);
assert.equal(errors.shift().code, 'bad');
const valid = model('nonindexed');
valid.getObjectByName('nonindexed').geometry.setIndex(null);
files.set(high.url, valid);
await dress(b);
assert.equal(report().status, 'exact');
assert.ok(worn().root.getObjectByName('nonindexed'));
assert.deepEqual(errors, []);
""")

    def test_empty_hd_model_keeps_the_web_garment(self):
        self.check_stage(VARIANTS + """
const rig = new T.Group();
bone(rig, 'SKEL_ROOT', 0, 0, 0);
variants[a].hd = source('rig-only.glb', rig);
await dress(a);
const web = worn().root;
await drain();
await finishFades();
assert.ok(worn().root === web && web.getObjectByName('low')?.visible);
assert.equal(v.slots.has(id + '#hd'), false);
assert.equal(report().status, 'exact');
assert.equal(errors.length, 1);
assert.equal(errors.shift().code, 'bad');
""")

    def test_new_colour_wins_during_the_shared_web_load_and_hd_fade(self):
        self.check_stage(VARIANTS + """
const hd = source('high-hd.glb', model('hd'));
variants[b].hd = variants[c].hd = hd;
let release;
files.set('high.glb', new Promise(resolve => { release = resolve; }));
const first = dress(b);
await drain();
const next = dress(c);
release(model('high'));
await Promise.all([first, next]);
await drain();
assert.equal(worn().root.getObjectByName('high').material.color.getHexString(), '00ff00');
const detailed = v.slots.get(id + '#hd').root;
assert.equal(detailed.getObjectByName('hd').material.color.getHexString(), '00ff00');
await dress(b);
assert.equal(detailed.getObjectByName('hd').material.color.getHexString(), '0000ff');
await finishFades();
assert.ok(worn().root === detailed);
assert.equal(report().shown, b);
assert.equal(wardrobe.stats().hd.done, wardrobe.stats().hd.total);
""")

    def test_switch_does_not_import_a_state_from_the_other_wearer(self):
        self.check_stage(VARIANTS + """
manifest.chars.jason = {base: {web: source('other.glb', model('second-body'))}};
manifest.items.jason = {[id]: {slot: 'feet', src: {web: high}, variants: {[a]: {web: high}}}};
await dress(a);
await wardrobe.setCharacter('jason');
assert.equal(wardrobe.stats().char, 'jason');
assert.deepEqual(wardrobe.stats().pieces, []);
assert.deepEqual(wardrobe.stats().variants, []);
await dress(a);
assert.ok(worn().root.getObjectByName('high'));
await wardrobe.setCharacter('lucia');
assert.deepEqual(wardrobe.stats().pieces, []);
""")

    def test_a_failed_or_unmapped_style_never_leaves_a_hover_model_on_stage(self):
        self.check_stage(VARIANTS + """
v.parse = obj => { if (obj === files.get('high.glb')) throw Error('unreadable synthetic shoe'); return obj; };
await wardrobe.preview(id);
assert.ok(v.slots.has('preview'));
await dress(b);
assert.equal(errors.shift().garment, true);
assert.equal(report().status, 'failed');
assert.equal(v.slots.has('preview'), false);
await wardrobe.dress([]);
await wardrobe.preview(id);
await dress('00000005');
assert.equal(report().status, 'unavailable');
assert.equal(v.slots.has('preview'), false);
await dress(a);
assert.ok(worn().root.getObjectByName('low'));
""")

    def test_cancelled_hover_settles_without_touching_the_new_style(self):
        self.check_stage(VARIANTS + """
const pending = wardrobe.preview(id, {delay: 1000});
wardrobe.endPreview();
await dress(b);
assert.equal(await Promise.race([pending.then(() => 'done'), drain().then(() => 'waiting')]), 'done');
assert.equal(report().shown, b);
assert.equal(v.slots.has('preview'), false);
""")

    def test_missing_player_base_clears_the_previous_character_and_recovers(self):
        self.check_stage(VARIANTS + """
await dress(a);
await wardrobe.setCharacter('jason');
assert.equal(wardrobe.stats().char, '');
assert.deepEqual(wardrobe.stats().variants, []);
assert.equal(wardrobe.readyFor('jason'), false);
manifest.chars.jason = {base: {web: source('other.glb', model('second-body'))}};
await wardrobe.setCharacter('jason');
assert.equal(wardrobe.readyFor('jason'), true);
assert.equal(wardrobe.stats().char, 'jason');
assert.deepEqual(wardrobe.stats().pieces, []);
await wardrobe.setCharacter('lucia');
assert.equal(wardrobe.readyFor('lucia'), true);
""")

    def test_slow_state_cannot_displace_a_newer_pick_or_undo(self):
        self.check_stage(VARIANTS + """
let release;
files.set('high.glb', new Promise(resolve => { release = resolve; }));
await dress(a);
const original = worn().root, old = dress(b);
await drain();
assert.deepEqual(wardrobe.stats().loading, [id]);
assert.equal(worn().root, original);
await dress(a);
release(model('stale'));
await old;
await drain();
assert.equal(worn().root, original);
assert.equal(report().shown, a);
assert.deepEqual(wardrobe.stats().loading, []);
""")

    def test_change_during_guard_never_overwrites_the_latest_load(self):
        self.check_stage(VARIANTS + """
let release;
host.guard = () => new Promise(resolve => { release = resolve; });
const first = dress(a);
await drain();
delete host.guard;
await dress(b);
release(() => {});
await first;
assert.ok(worn().root.getObjectByName('high'));
assert.equal(report().shown, b);
""")

    def test_web_only_replacement_does_not_leave_the_old_hd_mesh_over_it(self):
        self.check_stage(VARIANTS + """
variants[a].hd = source('old-detail.glb', model('old-detail'));
await dress(a);
await drain();
assert.ok(v.slots.has(id + '#hd'));
await dress(b);
assert.ok(worn().root.getObjectByName('high'));
assert.deepEqual([...v.slots.keys()], [id], 'no old style over the new one during the fade');
await finishFades();
assert.equal(report().shown, b);
assert.deepEqual(wardrobe.stats().hd, {done: 0, total: 0});
""")

    def test_hiding_a_style_also_hides_the_copy_fading_in(self):
        self.check_stage(VARIANTS + """
variants[a].hd = source('low-hd.glb', model('low-hd'));
await dress(a);
await drain();
const detail = v.slots.get(id + '#hd');
assert.ok(detail.root.visible);
wardrobe.setHidden(id, true);
assert.equal(worn().root.visible, false);
assert.equal(detail.root.visible, false);
wardrobe.setHidden(id, false);
assert.ok(detail.root.visible);
await dress(a, true);
assert.equal(detail.root.visible, false);
await finishFades();
assert.equal(worn().root.visible, false);
""")

    def test_old_hd_finish_cannot_replace_the_new_style(self):
        self.check_stage(VARIANTS + """
variants[a].hd = source('low-hd.glb', model('low-hd'));
variants[b].hd = source('high-hd.glb', model('high-hd'));
await dress(a);
await drain();
assert.ok(v.slots.get(id + '#hd')?.root.getObjectByName('low-hd'));
await dress(b);
await drain();
await finishFades();
await finishFades();
assert.deepEqual([...v.slots.keys()], [id]);
assert.ok(worn().root.getObjectByName('high-hd'));
assert.equal(report().shown, b);
""")

    def test_mix_keeps_the_players_body_and_allows_just_the_selected_hair(self):
        self.check_stage("""
const baseURL = 'https://models.invalid/';
host.models3d = () => ({manifest, assets: {base: baseURL}});
manifest.chars.lucia.hair = {web: source('hair.glb', model('player-hair'))};
source(baseURL + 'npc/other.glb', model('other-body'));
source(baseURL + 'npc/hair.glb', model('borrowed-hair'));
globalThis.fetch = async () => ({ok: true, json: () => ({format: 'save-garage-npc3d/1',
  looks: {lucia: {other: {base: {file: 'npc/other.glb'}, hair: {file: 'npc/hair.glb', pieces: [{slot: 'hair'}]}}}}})});
let choice = {mixed: true, hair: 'other'};
host.npcLook = () => choice;
const check = (hair, mixed) => {
  const snapshot = wardrobe.stats();
  assert.ok(v.base.root.getObjectByName('skin'), 'The body must stay with the player');
  assert.equal(snapshot.model, '');
  assert.equal(snapshot.requestedModel, mixed ? 'mixed' : '');
  assert.equal(snapshot.modelNote.includes('Mixed looks'), mixed);
  if (!mixed) assert.equal(snapshot.modelNote, '');
  assert.ok(v.slots.get('base-hair')?.root.getObjectByName(hair), 'Expected ' + hair);
};
await wardrobe.setCharacter('lucia');
check('borrowed-hair', true);
choice = {mixed: true};
await wardrobe.setCharacter('lucia');
check('player-hair', true);
assert.equal(await wardrobe.tryHair('lucia', 'other'), true);
check('borrowed-hair', true);
assert.equal(await wardrobe.tryHair('lucia', ''), true);
check('player-hair', true);
choice = {own: true, hair: 'other'};
await wardrobe.setCharacter('lucia');
check('borrowed-hair', false);
""")

    def test_missing_and_mixed_npc_use_the_player_and_recover(self):
        self.check_stage("""
const baseURL = 'https://models.invalid/';
host.models3d = () => ({manifest, assets: {base: baseURL}});
const npc = model('npc-body');
bone(npc.getObjectByName('SKEL_ROOT'), 'SKEL_Head', 0, 1.8, 0);
source(baseURL + 'npc/known.glb', npc);
globalThis.fetch = async url => {
  assert.equal(url, baseURL + 'npc/index.json');
  return {ok: true, json: () => ({format: 'save-garage-npc3d/1',
    looks: {lucia: {known: {base: {file: 'npc/known.glb'}, skin: ['upper']}}}})};
};
const select = async choice => { host.npcLook = () => choice; await wardrobe.setCharacter('lucia'); };
for (const choice of [{id: 'missing'}, {mixed: true}, {own: true}]) {
  await select(choice);
  assert.ok(v.base.root.getObjectByName('skin'));
  assert.equal(wardrobe.stats().model, '');
  assert.equal(wardrobe.stats().requestedModel, choice.id || (choice.mixed ? 'mixed' : ''));
}
await select({id: 'known'});
assert.ok(v.base.root.getObjectByName('npc-body'));
assert.equal(wardrobe.stats().model, 'known');
assert.equal(wardrobe.stats().requestedModel, 'known');
await select({mixed: true});
assert.ok(v.base.root.getObjectByName('skin'));
assert.equal(wardrobe.stats().model, '');
""")

    def test_unreadable_npc_model_uses_the_players_hair_and_skin_until_recovery(self):
        self.check_stage("""
const baseURL = 'https://models.invalid/', id = '0000b0b0';
host.models3d = () => ({manifest, assets: {base: baseURL}});
manifest.chars.lucia.hair = {web: source('hair.glb', model('player-hair'))};
items[id] = {slot: 'body upper', body: true, src: {web: source('layer.glb', model('upper'))}};
const npc = model('npc-body');
source(baseURL + 'npc/known.glb', npc);
source(baseURL + 'npc/hair.glb', model('npc-hair'));
let fail = true;
v.parse = obj => { if (fail && obj === npc) throw Error('unreadable synthetic body'); return obj; };
globalThis.fetch = async () => ({ok: true, json: () => ({format: 'save-garage-npc3d/1',
  looks: {lucia: {known: {base: {file: 'npc/known.glb'}, hair: {file: 'npc/hair.glb'}, skin: ['upper']}}}})});
host.npcLook = () => ({id: 'known'});
await wardrobe.setCharacter('lucia');
await wardrobe.dress([{id}]);
assert.equal(wardrobe.stats().model, '');
assert.match(wardrobe.stats().modelNote, /Showing Lucia/);
assert.ok(v.base.root.getObjectByName('skin'));
assert.ok(v.slots.has(id));
assert.ok(v.slots.get('base-hair').root.getObjectByName('player-hair'));
fail = false;
await wardrobe.setCharacter('lucia');
assert.equal(wardrobe.stats().model, 'known');
assert.equal(wardrobe.stats().modelNote, '');
assert.ok(v.slots.get('base-hair').root.getObjectByName('npc-hair'));
assert.equal(v.slots.has(id), false);
assert.equal(wardrobe.stats().variants[0].status, 'covered');
""")

    def test_npc_file_with_only_a_skeleton_restores_the_player(self):
        self.check_stage("""
const {GLTFLoader} = await import('three/addons/loaders/GLTFLoader.js');
const baseURL = 'https://models.invalid/';
host.models3d = () => ({manifest, assets: {base: baseURL}});
host.npcLook = () => ({id: 'missingmesh'});
const src = {url: baseURL + 'npc/empty.glb'}, other = {url: baseURL + 'kept.glb'};
let reads = 0;
const repaired = new ArrayBuffer(16), kept = new ArrayBuffer(8);
globalThis.fetch = async url => ({
  ok: true, headers: new Map(),
  json: () => ({format: 'save-garage-npc3d/1',
    looks: {lucia: {missingmesh: {base: {file: 'npc/empty.glb'}, skin: ['upper']}}}}),
  arrayBuffer: () => url === other.url ? kept.slice(0) : (reads++ ? repaired : buf),
});
// A valid GLB can parse successfully while its scene contains no surfaces.
const json = JSON.stringify({asset: {version: '2.0'}, scene: 0, scenes: [{nodes: [0]}], nodes: [{name: 'SKEL_ROOT'}]});
const data = new TextEncoder().encode(json.padEnd(Math.ceil(json.length / 4) * 4));
const buf = new ArrayBuffer(20 + data.length);
new Uint32Array(buf, 0, 5).set([0x46546c67, 2, buf.byteLength, data.length, 0x4e4f534a]);
new Uint8Array(buf, 20).set(data);
v.loader = new GLTFLoader();
v.parse = obj => obj === buf ? V.Viewer.prototype.parse.call(v, buf) : obj === repaired ? model('replacement') : obj;
const intact = await V.fetchModel(other);
source(src.url, await V.fetchModel(src));
await wardrobe.setCharacter('lucia');
assert.equal(wardrobe.stats().model, '');
assert.match(wardrobe.stats().modelNote, /Showing Lucia/);
assert.ok(v.base.root.getObjectByName('skin')?.visible);
assert.ok(await V.fetchModel(other) === intact, 'other models must stay cached');
source(src.url, await V.fetchModel(src));
await wardrobe.setCharacter('lucia');
assert.equal(reads, 2);
assert.equal(wardrobe.stats().model, 'missingmesh');
assert.ok(v.base.root.getObjectByName('replacement'));
""")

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

# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""The 3D garage editor (1.51.0): garage3d.js puts the player's mods and liveries on a car of the Save Garage 3D assets
(one part per slot: the configuration's part in that slot goes, the new part's pieces, hidden nodes and decals come),
matches a parked car's record to the closest game configuration, and the page sends the mods the engine takes
(garage.py MODS). Also the showroom fixes in viewer3d.js the owner's review of the Police '19 Buffalo asked for."""
import json
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
import nodescript  # noqa: E402  node scripts from a file, not -e (GitHub #280)

ROOT = Path(__file__).resolve().parents[1]
H = '36f2d2cf'
SAMPLE = {
    'format': 'save-garage-web3d/1',
    'mod_slots': {'e7a4b1f5': 'bumper_f', '805d8f10': 'livery', '8cb81681': 'spoiler'},
    'vehicles': {H: {
        'display_name': "'19 Buffalo", 'make': 'Bravado',
        'body': [{'file': 'garage/%s/body.glb' % H, 'bytes': 1000}],
        'pieces': {'p_bf0': {'file': 'garage/%s/p_bf0.glb' % H, 'bytes': 10, 'role': 'part', 'part': 'aaaa0000'},
                   'p_bf1': {'file': 'garage/%s/p_bf1.glb' % H, 'bytes': 20, 'role': 'part', 'part': 'aaaa0001',
                             'hd': {'file': 'hd/garage/%s/p_bf1.glb' % H, 'bytes': 200}},
                   'p_bar': {'file': 'garage/%s/p_bar.glb' % H, 'bytes': 30, 'role': 'switch', 'part': 'cccc0000'},
                   'w@lf_lr': {'file': 'garage/%s/w@lf_lr.glb' % H, 'bytes': 40, 'role': 'wheel'}},
        'mods': {'aaaa0000': {'slot': 'e7a4b1f5', 'pieces': ['p_bf0'], 'hides': []},
                 'aaaa0001': {'slot': 'e7a4b1f5', 'pieces': ['p_bf1'], 'hides': ['body/geom7']},
                 'aaaa0002': {'slot': 'e7a4b1f5', 'pieces': [], 'hides': []},
                 'bbbb0000': {'slot': '805d8f10', 'pieces': [], 'hides': []},
                 'bbbb0001': {'slot': '805d8f10', 'pieces': [], 'hides': []}},
        'decals': {'bbbb0001': {'file': 'garage/%s/decal_bbbb0001.glb' % H, 'bytes': 50, 'hd': {'file': 'hd/garage/%s/decal_bbbb0001.glb' % H, 'bytes': 500}},
                   'dddd0000': {'file': 'garage/%s/decal_dddd0000.glb' % H, 'bytes': 60, 'slot': '805d8f10'},
                   'evil': {'file': 'x.glb'}},
        'palettes': [['#5b5a5c']],
        'configurations': {
            '0': {'colour_rgb': '#5b5a5c', 'paint_linear': [0.3569, 0.3529, 0.3608], 'parts': ['aaaa0000', 'bbbb0000', '11111111', '22222222'],
                  'pieces': ['p_bf0', 'w@lf_lr'], 'body_hidden': [], 'emergency': False, 'exact': True,
                  'hd': {'file': 'hd/garage/%s/0.glb' % H, 'bytes': 3000}},
            '3': {'colour_rgb': '#5b5a5c', 'parts': ['aaaa0000', 'bbbb0001', 'cccc0000', '11111111', '33333333'],
                  'pieces': ['p_bf0', 'p_bar', 'w@lf_lr'], 'body_hidden': [], 'emergency': True, 'exact': True},
            # a police configuration whose livery comes through its part groups (the Police Tempesta's configuration 3)
            '5': {'colour_rgb': '#5b5a5c', 'parts': ['aaaa0000', '11111111', '44444444'], 'implied': ['dddd0000'],
                  'pieces': ['p_bf0', 'w@lf_lr'], 'body_hidden': [], 'emergency': True, 'exact': True,
                  'hd': {'file': 'hd/garage/%s/5.glb' % H, 'bytes': 3000}}}}}}

ASSETS = Path('/home/helm/srv/assets3d/manifest.json')


@unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
class Assemble(unittest.TestCase):
    def node(self, body):
        src = (ROOT / 'ui' / 'garage3d.js').as_uri()
        script = "const G = await import(%s);\nconst M = %s;\nconst base = 'https://a.example/w/';\nconst V = G.readGarage(M, base)['%s'];\n" \
                 "const urls = a => a.files.map(f => [f.src.url.replace(base, ''), f.role]);\n%s" % (json.dumps(src), json.dumps(SAMPLE), H, body)
        r = nodescript.run(['node', '--input-type=module', '-e', script], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def test_stock_slots_and_paint(self):
        out = self.node("console.log(JSON.stringify({slots: V.configs['0'].slots, s3: V.configs['3'].slots, paint: V.configs['0'].paint, decals: Object.keys(V.decals), names: V.slotNames}));")
        self.assertEqual(out['slots'], {'e7a4b1f5': 'aaaa0000', '805d8f10': 'bbbb0000'})
        self.assertEqual(out['s3'], {'e7a4b1f5': 'aaaa0000', '805d8f10': 'bbbb0001'})
        self.assertEqual(out['paint'], '#a1a0a2')                 # linear grey as sRGB: the silver GTA VI Explorer shows
        self.assertEqual(out['decals'], ['bbbb0001', 'dddd0000'])  # a file outside the assets is dropped
        self.assertEqual(out['names']['e7a4b1f5'], 'bumper_f')

    def test_a_mod_replaces_its_slot(self):
        out = self.node("""const a = G.assemble(V, 0, 'web', {mods: {e7a4b1f5: 'aaaa0001'}});
console.log(JSON.stringify({f: urls(a), hidden: a.hidden, changed: a.changed, stock: urls(G.assemble(V, 0, 'web')),
  wrong: urls(G.assemble(V, 0, 'web', {mods: {'805d8f10': 'aaaa0001'}})), none: G.assemble(V, 0, 'web', {mods: {e7a4b1f5: 'aaaa0002'}}).missing}));""")
        self.assertEqual(out['f'], [['garage/%s/body.glb' % H, 'body'], ['garage/%s/w@lf_lr.glb' % H, 'wheel'], ['garage/%s/p_bf1.glb' % H, 'part']])
        self.assertEqual(out['hidden'], ['body/geom7'])
        self.assertTrue(out['changed'])
        self.assertEqual(out['stock'][1:], [['garage/%s/p_bf0.glb' % H, 'part'], ['garage/%s/w@lf_lr.glb' % H, 'wheel']])
        self.assertEqual(out['wrong'], out['stock'])               # a part of another slot changes nothing
        self.assertEqual(out['none'], ['aaaa0002'])                # picked, but no 3D model: said, not drawn

    def test_roof_material_preview_requires_a_panel_on_the_loaded_body(self):
        app = (ROOT / 'ui/app.js').read_text('utf-8')
        start = app.index('  function stRoofPanel(')
        panel = app[start:app.index('  function stEditorHq(', start)]
        start = app.index('    let roofPanel;', start)
        shown = app[start:app.index('    const chRow =', start)]
        start = app.index('  function stChDraws(')
        draws = app[start:app.index('  function stChModel(', start)]
        three = (ROOT / 'ui/vendor/three/build/three.module.min.js').as_uri()
        script = 'import * as THREE from ' + json.dumps(three) + ';\n' + panel + draws + """
import assert from 'node:assert/strict';
const MM_RIMR = -1, MM_TYRE_DECAL = -2, MMHQ = {}, mmHqWheelFx = () => [];
const id = 0x138dff3f, c = {id, label:'Exterior Roof Material', group:'body.roof', options:[0xfa0719b3]};
const mmHqRegs = () => ({label:new Map([[id,c.label]]), byCat:new Map()});
const d = {opts:{categories:[c]}, parts:{}}, GE = {}, CH = {a:'deviant'};
const root = new THREE.Group(), body = new THREE.Group(), donor = new THREE.Group();
body.userData = {sgRole:'body', mmFile:'deviant.glb'};
donor.userData.sgRole = 'part';
root.add(body); body.add(donor);
const vw = {vehicle:{root}, mmLookRoot:root};
const mesh = new THREE.Mesh();
mesh.name = 'mesh@roof';
const x = {c,group:c.group,id,draws:stChDraws(d,id)};
function check(row = x, loaded = true) {
""" + shown + """
  return !!shown(row);
}
assert.equal(check(), false);
assert.equal(check({...x,draws:true}), true);  // an independent effect
body.add(mesh);
assert.equal(check(), false);  // no zone attribute
mesh.geometry.setAttribute('_color_24', new THREE.Uint8BufferAttribute([0,0,0,0],4,true));
assert.equal(check(), true);
assert.equal(check({...x,c:{label:'Exterior Vinyl Roof Material'}}), true);
assert.equal(check({...x,group:'other'}), false);
assert.equal(check(x,false), false);
donor.add(mesh);
assert.equal(check(), false);
body.add(mesh); body.visible = false;
assert.equal(check(), false);
body.visible = true; CH.a = 'stanier55';
assert.equal(check(), false);
CH.a = 'deviant'; vw.mmLookRoot = new THREE.Group();
assert.equal(check(), false);
vw.mmLookRoot = root;
assert.equal(check(), true);
"""
        result = nodescript.run(['node', '--input-type=module', '-e', script], capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_direct_rim_size_keeps_saved_position_for_non_shop_choices(self):
        app = (ROOT / 'ui/app.js').read_text('utf-8')
        start = app.index('  function mmHqWords(')
        words = app[start:app.index('\n  }', start) + 4]
        script = app[app.index('  const stBuildOf ='):app.index('  function gaBuild(')] + words + """
const assert = require('node:assert/strict');
const S = {garage:{}};
const cat = 0x39d5e253, old = 0x3459b82d, next = 0xe095674f;
const car = {kind: 'car', v: {mods: {words: ['00000001', '3459b82d', '00000002']}}};
const d = {opts: {}, catGroup: new Map([[cat, 'wheels.fitment.rim_size']]),
           optCat: new Map([[old, cat], [next, cat]])};
const edit = {clean: true, from: '', ch: cat, put: ['e095674f'], drop: ['3459b82d']};
const geSwaps = () => ({}), gePicks = () => ({}), pmStore = () => ({edit});
const read = () => mmHqWords('synthetic', car, d);
assert.deepEqual(read(), [1, next, 2]);
assert.deepEqual(read(), [1, next, 2]);
assert.equal(car.v.mods.words[1], '3459b82d');
edit.from = 'foreign';
assert.deepEqual(read(), [1, 2, next]);
edit.from = '';
d.optCat.delete(next);
assert.deepEqual(read(), [1, 2, next]);
d.optCat.set(next, cat);
edit.put = [];
assert.deepEqual(read(), [1, 2]);
edit.drop = [];
edit.put = ['e095674f'];
assert.deepEqual(read(), [1, old, 2, next]);
edit.put = [];
assert.deepEqual(read(), [1, old, 2]);
"""
        result = nodescript.run(['node', '-e', script], capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_rear_rim_reports_the_resolved_mesh_without_changing_the_selection(self):
        app = (ROOT / 'ui/app.js').read_text('utf-8')
        begin = app.index('  function mmHqHasRim(')
        helper = app[begin:app.index('\n  };', app.index('  const mmHqRimFile =', begin)) + 5]
        start = app.index('      const fac = d.opts.factory || {};', app.index('a rear rim list of its own'))
        block = app[start:app.index('\n    }', start)]
        script = """
const assert = require('node:assert/strict');
const MM_RIMR = 3443262952;
const selected = 0x16119131, mesh = 0x4f1a00a6;
const MMHQ = {game: {rimr: {[selected]: mesh}}, files: new Set()};
""" + helper + """
function check(rimR, factory = 0, rim = null, a = 'local') {
  const d = {opts: {factory: {[MM_RIMR]: factory}}};
  const look = {rim, rimR}, pieces = [], missing = [];
""" + block + """
  assert.equal(look.rimR, rimR);
  return [pieces.map(p => [p.mount, p.src.url]), missing];
}
const url = 'mm-hq/rim_' + mesh + '.glb';
const rear = [['wheel_lr', url], ['wheel_rr', url]];
const front = [['wheel_lf', url], ['wheel_rf', url]];
MMHQ.files.add('rim_' + selected + '.glb');
assert.equal(mmHqRimFile(selected), null);
assert.deepEqual(check(selected), [[], [url.slice(6)]]);
assert.deepEqual(check(selected, selected), [[], []]);
assert.deepEqual(check(1234), [[], ['rim_1234.glb']]);
MMHQ.files.add(url.slice(6));
assert.equal(mmHqRimFile(selected), mesh);
assert.deepEqual(check(selected), [rear, []]);
assert.deepEqual(check(mesh), [rear, []]);
assert.deepEqual(check(selected, selected, mesh), [front, []]);
assert.deepEqual(check(null, 0, mesh), [[...front, ...rear], []]);
MMHQ.rimHosts = {[mesh]: ['local']};
assert.deepEqual(check(selected), [rear, []]);
assert.equal(mmHqRimFile(selected, true, 'elsewhere'), null);
assert.deepEqual(check(selected, 0, null, 'elsewhere'), [[], [url.slice(6)]]);
assert.deepEqual(check(null, 0, mesh, 'elsewhere'), [[], [url.slice(6), url.slice(6)]]);
MMHQ.rimHosts = {[mesh]: 'local'};
assert.equal(mmHqRimFile(selected, true, 'local'), null);
MMHQ.rimHosts = {};
MMHQ.files.delete(url.slice(6));
assert.deepEqual(check(selected), [[], [url.slice(6)]]);
"""
        result = nodescript.run(['node', '-e', script], capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_borrowed_shifter_head_aliases_preserve_separate_mounts(self):
        viewer = (ROOT / 'ui/viewer3d.js').read_text('utf-8')
        start = viewer.index('    const car = new THREE.Group(), b = objs[0];', viewer.index('  async loadHQ('))
        placement = viewer[start:viewer.index('    // hidden: a mesh', start)]
        three = (ROOT / 'ui/vendor/three/build/three.module.min.js').as_uri()
        script = 'import * as THREE from ' + json.dumps(three) + ';\n' + """
import assert from 'node:assert/strict';
function place(pieces, objs) {
  const disposeTree = o => { assert.equal(o.parent, null); };
""" + placement + """
  return objs.slice(1).map(o => o && o.parent.name);
}
const primary = 'shifter_head', alias = 'mod_shifter_head_attach';
const make = name => Object.assign(new THREE.Group(), {name});
function check({child=false, offset=0, other={}, failed=false, reverse=false}={}) {
  const body = make('chassis'), head = make(primary);
  body.add(head);
  if (child) {
    const mount = make(alias);
    mount.position.x = offset;
    head.add(mount);
  }
  const part = mount => ({mount, from:'0bba2261', asset:'head', src:{url:'mm-hq/head.glb'},
                          donor:{url:'mm-hq/elegy.glb'}, grp:'0bba2261:68545336:' + mount});
  const pieces = [part(primary), {...part(alias), ...other}];
  const objects = [failed ? null : make('head'), make('head')];
  if (reverse) { pieces.reverse(); objects.reverse(); }
  return place(pieces, [body, ...objects]);
}
assert.deepEqual(check(), [primary, null]);
assert.deepEqual(check({child:true, reverse:true}), [null, primary]);
assert.deepEqual(check({child:true, offset:.02}), [primary, alias]);
assert.deepEqual(check({failed:true}), [null, 'chassis']);
for (const other of [{grp:'0bba2261:42:' + alias}, {from:'ffffffff'}, {asset:'second'},
                     {donor:{url:'mm-hq/second.glb'}}, {matrix:new THREE.Matrix4().makeTranslation(0,.01,0).elements}]) {
  assert.deepEqual(check({child:true, other}), [primary, alias]);
}
"""
        result = nodescript.run(['node', '--input-type=module', '-e', script], capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_tilted_rim_preserves_axial_width_and_tread(self):
        viewer = (ROOT / 'ui/viewer3d.js').read_text('utf-8')
        i = viewer.index('  mmFitWheels(car, look) {')
        method = viewer[i:viewer.index('\n  }', i) + 4]
        three = (ROOT / 'ui/vendor/three/build/three.module.min.js').as_uri()
        script = 'import * as THREE from ' + json.dumps(three) + ';\nconst viewer = {' + method + '};\n' + """
import assert from 'node:assert/strict';
const close=(a,b)=>assert(Math.abs(a-b)<1e-6, [a,b].join(' vs '));
function check(value) {
  const stage = new THREE.Group(), car = new THREE.Group(), body = new THREE.Group(), rows = [];
  stage.add(car); car.add(body);
  for (const c of ['lf', 'rf', 'lr', 'rr']) {
    const wheel = new THREE.Group(), sign = c[0] === 'l' ? -1 : 1;
    wheel.name = 'wheel_' + c;
    wheel.position.set(.82 * sign, .36, c[1] === 'f' ? 1.2 : -1.2);
    wheel.rotation.set(0, .014 * sign, .035 * sign);
    body.add(wheel);
    function ring(name, radius, width) {
      const geometry = new THREE.CylinderGeometry(radius, radius, width, 32, 1, true);
      geometry.rotateZ(Math.PI / 2);
      const mesh = new THREE.Mesh(geometry);
      mesh.name = name;
      wheel.add(mesh);
      rows.push({wheel, mesh, original: geometry.attributes.position.clone(), rear: c[1] === 'r'});
    }
    ring(wheel.name + '_stock_rim', .2, .14);
    ring('tyre_bead', .2, .16);
    ring('tyre_tread', .34, .18);
  }
  viewer.mmFitWheels(car, {fx: [{property:'rimRatio', axle:'rear', factory:.78, value}]});
  car.updateMatrixWorld(true);
  for (const {wheel, mesh, original, rear} of rows) {
    const local = wheel.matrixWorld.clone().invert().multiply(mesh.matrixWorld);
    const scale = rear && mesh.name !== 'tyre_tread' ? value / .78 : 1;
    for (let i = 0; i < original.count; i++) {
      const v = new THREE.Vector3().fromBufferAttribute(mesh.geometry.attributes.position, i).applyMatrix4(local);
      close(v.x, original.getX(i));
      close(v.y, original.getY(i) * scale);
      close(v.z, original.getZ(i) * scale);
    }
  }
  close(car.rotation.x, 0);
  close(car.position.y, 0);
}
check(.78); check(.89); check(.7);
"""
        r = nodescript.run(['node', '--input-type=module', '-e', script], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr[-1000:])

    def test_height_preserves_stock_tyre_contacts(self):
        viewer = (ROOT / 'ui/viewer3d.js').read_text('utf-8')
        i = viewer.index('  mmFitWheels(car, look) {')
        method = viewer[i:viewer.index('\n  }', i) + 4]
        three = (ROOT / 'ui/vendor/three/build/three.module.min.js').as_uri()
        script = 'import * as THREE from ' + json.dumps(three) + ';\nconst viewer = {' + method + '};\n' + """
import assert from 'node:assert/strict';
const close=(a,b)=>assert(Math.abs(a-b)<1e-6, [a,b].join(' vs '));
function check(front,rear,fitted=false,tread=false,rim=null) {
  const stage=new THREE.Group(),car=new THREE.Group(),body=new THREE.Group();
  stage.add(car);car.add(body);body.name='chassis';
  const base={},wheels={};
  for (const c of ['lf','rf','lr','rr']) {
    const wheel=new THREE.Group(),tyre=new THREE.Mesh(new THREE.CylinderGeometry(.32,.32,.20,128));
    tyre.name='tyre';tyre.rotation.z=Math.PI/2;
    if(tread){
      // A raised tread block shifts the contact point when the body pitches.
      const block=new THREE.Mesh(new THREE.BoxGeometry(.012,.14,.012));
      block.name='tyre';block.position.set(-.34,0,c[1]==='f'?.05:-.05);tyre.add(block);
    }
    wheel.name='wheel_'+c;wheel.position.set(c[0]==='l'?-.8:.8,c[1]==='f'?.027:0,c[1]==='f'?1.3:-1.2);
    body.add(wheel);wheel.add(tyre);wheels[c]=wheel;
    if(rim){
      const disk = new THREE.Mesh(new THREE.CylinderGeometry(.2,.2,.1,64));
      disk.rotation.z=Math.PI/2;
      disk.name='wheel_'+c+'_stock_rim';
      wheel.add(disk);
    }
    base[c]=new THREE.Box3().setFromObject(wheel,true).min.y;
  }
  const fx = fitted ? [{property:'camber',axle:'front',value:.06},{property:'camber',axle:'rear',value:.03},{property:'radius',axle:'both',value:.0125}] : [];
  if(tread){
    fx.pop();
    fx.push({property:'radius',axle:'front',value:.0125},{property:'radius',axle:'rear',value:.0625});
  }
  if(rim)fx.push(rim);
  viewer.mmFitWheels(car,{fx,fit:{f:{rideHeight:front},r:{rideHeight:rear}}});
  if(rim && !fitted && front===rear){
    for(const [c,w] of Object.entries(wheels)){
      const disk=w.getObjectByName('wheel_'+c+'_stock_rim');
      const diameter=new THREE.Box3().setFromObject(disk,true).getSize(new THREE.Vector3()).y;
      const scale=rim.axle==='front' && c[1]!=='f' ? 1 : rim.expected;
      close(diameter,.4*scale);
    }
  }
  if(!fitted && front===rear){close(car.rotation.x,0);close(car.position.y,front)}
  for(const [c,w] of Object.entries(wheels)){
    const f=c[1]==='f';
    close(w.position.y,(f?.027:0)-(f?front:rear));
    close(new THREE.Box3().setFromObject(w,true).min.y,fitted ? Math.min(...Object.values(base)) : base[c]);
  }
}
check(.01,.01);check(-.10,-.10);check(-.10,.30);check(0,.01);check(.01,0);
check(.30,-.04,true);check(-.02,.30,true);
check(.30,.05,true,true);check(-.05,-.30,true,true);
// Hermes has unequal stock contact heights. A neutral ID must not level it.
check(0,0,false,false,{property:'rimRatio',axle:'both',factory:.7,value:.7,expected:1});
check(0,0,false,false,{property:'rimScale',axle:'both',value:1,expected:1});
check(0,0,false,false,{property:'rimRatio',axle:'front',factory:.7,value:.89,expected:.89/.7});
check(.01,.01,false,false,{property:'rimScale',axle:'both',value:1.1,expected:1.1});
check(.01,-.02,false,false,{property:'rimRatioDelta',axle:'front',value:.05});
check(.01,-.02,true,false,{property:'rimScale',axle:'both',value:1.1});
"""
        r = nodescript.run(['node', '--input-type=module', '-e', script], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr[-1000:])

    def test_shared_body_piece_and_hide_survive_until_last_owner_leaves(self):
        cases = self.node("""const car = M.vehicles['36f2d2cf'], cfg = car.configurations[0], slot = '8cb81681';
car.mods.aaaa0000.hides = ['body/geom7', 'body/old'];
car.mods.aaaa0000.pieces.push('p_bar');
car.mods.cccc0000 = {slot, pieces: ['p_bar'], hides: ['body/geom7']};
car.mods.cccc0001 = {slot, pieces: [], hides: []};
cfg.parts.push('cccc0000');
cfg.pieces.push('p_bar');
cfg.body_hidden = ['body/geom7', 'body/old', 'body/fixed'];
const check = (args, tier='web') => {
  const v = G.readGarage(M, base)['36f2d2cf'], a = G.assemble(v, 0, tier, args);
  return [a.files.filter(f => f.src.url.endsWith('/p_bar.glb') && !f.ref).length, a.hidden.slice().sort(), a.changed];
};
const single = {mods: {e7a4b1f5: 'aaaa0002'}};
const both = {mods: {e7a4b1f5: 'aaaa0002', [slot]: 'cccc0001'}};
const replace = {mods: {e7a4b1f5: 'aaaa0001', [slot]: 'cccc0001'}};
const foreign = {clear: ['e7a4b1f5']};
const cases = [check(single), check(foreign), check(both), check(replace), check(single, 'hd'), check({})];
cfg.parts.reverse();
cases.push(check(replace), check(both), check(single));
console.log(JSON.stringify(cases));""")
        held = [1, ['body/fixed', 'body/geom7'], True]
        gone = [0, ['body/fixed'], True]
        replaced = [0, ['body/fixed', 'body/geom7'], True]
        stock = [1, ['body/fixed', 'body/geom7', 'body/old'], False]
        self.assertEqual(cases, [held, held, gone, replaced, held, stock, replaced, gone, held])

    def test_foreign_wheel_keeps_one_reference_only_after_the_last_owner_leaves(self):
        cases = self.node("""const car = M.vehicles['36f2d2cf'], cfg = car.configurations[0];
const a = 'e7a4b1f5', b = '8cb81681', key = 'w@lf_lr';
car.mods.aaaa0000.pieces.push(key);
car.mods.cccc0000 = {slot: b, pieces: [key], hides: []};
cfg.parts.push('cccc0000');
const run = clear => {
  const v = G.readGarage(M, base)['36f2d2cf'];
  const assembly = G.assemble(v, 0, 'web', {clear});
  const wheels = assembly.files.filter(f => f.role === 'wheel');
  return [wheels.filter(f => !f.ref).length, wheels.filter(f => f.ref).length];
};
const result = [run([]), run([a]), run([b]), run([a, b]), run([b, a]), run([])];
// Two distinct placement keys may use the same file.
car.pieces.other = {...car.pieces[key]};
car.mods.cccc0000.pieces = ['other'];
cfg.pieces.push('other');
result.push(run([]), run([a]), run([b]), run([a, b]), run([]));
console.log(JSON.stringify(result));""")
        self.assertEqual(cases[:6], [[1, 0], [1, 0], [1, 0], [0, 1], [0, 1], [1, 0]])
        self.assertEqual(cases[6:], [[2, 0], [1, 1], [1, 1], [0, 2], [2, 0]])

    def test_an_empty_slot_draws_nothing(self):
        # 1.70.0 (Discord: "why did it add a spoiler?"): 'off' takes the configuration's own part of that slot off
        out = self.node("""const on = p => urls(G.assemble(V, 3, 'web', {mods: p}));
console.log(JSON.stringify({own: on({}), nul: on({e7a4b1f5: null}), off: on({e7a4b1f5: 'off'}), liv: on({'805d8f10': 'off'}),
  whole: urls(G.assemble(V, 0, 'hd', {mods: {e7a4b1f5: 'off'}})), none: on({'11112222': 'off'})}));""")
        bumper, livery = ['garage/%s/p_bf0.glb' % H, 'part'], ['garage/%s/decal_bbbb0001.glb' % H, 'decal']
        self.assertIn(bumper, out['own'])
        self.assertEqual(out['nul'], out['own'])
        self.assertEqual(out['off'], [x for x in out['own'] if x != bumper])
        self.assertEqual(out['liv'], [x for x in out['own'] if x != livery])
        self.assertNotIn(['hd/garage/%s/0.glb' % H, 'body'], out['whole'])   # not the whole-car file, which has the part
        self.assertEqual(out['none'], out['own'])

    def test_a_livery_without_stickers_here_isnt_drawn_as_another(self):
        # 1.70.0 (al3ssandr0__o1's Charred Toros): picking a livery the 3D data has no stickers for showed the livery of the
        # configuration on the car. An unknown bumper leaves the car its own one, as a car without a bumper isn't whole
        out = self.node("""const at = p => G.assemble(V, 3, 'web', {mods: p}), a = at({'805d8f10': '23c81d59'}), b = at({e7a4b1f5: '23c81d59'});
console.log(JSON.stringify({own: urls(at({})), liv: urls(a), miss: a.missing, bump: urls(b)}));""")
        livery = ['garage/%s/decal_bbbb0001.glb' % H, 'decal']
        self.assertIn(livery, out['own'])
        self.assertEqual(out['liv'], [x for x in out['own'] if x != livery])
        self.assertEqual(out['miss'], ['23c81d59'])
        self.assertEqual(out['bump'], out['own'])

    def test_a_configuration_with_a_livery_of_its_own_gets_no_other(self):
        # the Toros' configurations 1 and 2 (OWN_LIVERY) name a shared shop livery and the export guessed one of the model's
        out = self.node("""const at = (h, n) => { const m = structuredClone(M); m.vehicles = {[h]: m.vehicles['%s']};
  const c = m.vehicles[h].configurations; c[n] = {...c[5], emergency: false, slots: {'805d8f10': 'dddd0000'}}; const v = G.readGarage(m, base)[h];
  return [v.configs[n].slots['805d8f10'] ?? null, urls(G.assemble(v, n, 'web')).filter(f => f[1] === 'decal').length]; };
console.log(JSON.stringify({charred: at('ba5334ac', 2), four: at('ba5334ac', 4), other: at('ba5334ad', 2)}));""" % H)
        self.assertEqual(out['charred'], [None, 0])
        self.assertEqual(out['four'], ['dddd0000', 1])
        self.assertEqual(out['other'], ['dddd0000', 1])

    @unittest.skipUnless(ASSETS.exists(), "the 3D assets aren't on this machine")
    def test_the_list_of_those_configurations_is_the_assets(self):
        sys.path.insert(0, str(ROOT / 'engine'))
        import garagemods as gm
        want = {}
        for h, v in json.loads(ASSETS.read_text())['vehicles'].items():
            for n, c in v['configurations'].items():
                s = (c.get('slots') or {}).get('805d8f10')
                if s and not c['emergency'] and s not in c['parts'] and s in (c.get('implied') or []) \
                        and any(gm.LOOSE_SLOT.get(int(p, 16)) == 'livery' for p in c['parts']):
                    want.setdefault(h, []).append(int(n))
        src = (ROOT / 'ui' / 'garage3d.js').read_text('utf-8')
        table = src[src.index('const OWN_LIVERY = {'):].split('};')[0]
        got = {h: [int(x) for x in ns.split()] for h, ns in re.findall(r"'([0-9a-f]{8})': '([0-9 ]+)'", table)}
        self.assertEqual(got, {h: sorted(ns) for h, ns in want.items()})

    def test_livery_decals(self):
        out = self.node("""console.log(JSON.stringify({police: urls(G.assemble(V, 3, 'web')), on0: urls(G.assemble(V, 0, 'web', {mods: {'805d8f10': 'bbbb0001'}})),
  off3: urls(G.assemble(V, 3, 'web', {mods: {'805d8f10': 'bbbb0000'}})), hd: urls(G.assemble(V, 3, 'hd'))}));""")
        self.assertIn(['garage/%s/decal_bbbb0001.glb' % H, 'decal'], out['police'])
        self.assertIn(['garage/%s/decal_bbbb0001.glb' % H, 'decal'], out['on0'])
        self.assertFalse(any(r == 'decal' for _, r in out['off3']))
        self.assertIn(['hd/garage/%s/decal_bbbb0001.glb' % H, 'decal'], out['hd'])

    def test_implied_livery(self):
        # a livery that is only stickers is a part of its slot; a configuration's implied parts are fitted with its own
        out = self.node("""const a = G.assemble(V, 5, 'web'), b = G.assemble(V, 5, 'web', {mods: {'805d8f10': 'bbbb0001'}});
console.log(JSON.stringify({slot: V.mods.dddd0000?.slot, s5: V.configs['5'].slots, a: urls(a), b: urls(b), changed: a.changed,
  hd: urls(G.assemble(V, 5, 'hd')), opts: G.slotOptions(V, '805d8f10', 5), on0: urls(G.assemble(V, 0, 'web', {mods: {'805d8f10': 'dddd0000'}}))}));""")
        self.assertEqual(out['slot'], '805d8f10')
        self.assertEqual(out['s5'], {'e7a4b1f5': 'aaaa0000', '805d8f10': 'dddd0000'})
        self.assertIn(['garage/%s/decal_dddd0000.glb' % H, 'decal'], out['a'])
        self.assertFalse(out['changed'])
        self.assertNotIn(['garage/%s/decal_dddd0000.glb' % H, 'decal'], out['b'])   # another livery replaces it
        self.assertIn(['garage/%s/decal_bbbb0001.glb' % H, 'decal'], out['b'])
        self.assertEqual(out['hd'][0], ['hd/garage/%s/5.glb' % H, 'body'])
        self.assertEqual(out['opts'][0], 'dddd0000')
        self.assertIn(['garage/%s/decal_dddd0000.glb' % H, 'decal'], out['on0'])

    def test_high_detail(self):
        out = self.node("""console.log(JSON.stringify({whole: urls(G.assemble(V, 0, 'hd')), modded: urls(G.assemble(V, 0, 'hd', {mods: {e7a4b1f5: 'aaaa0001'}}))}));""")
        # the configuration's whole high-detail file while nothing changes; pieces (high detail where made) once a mod is on
        self.assertEqual(out['whole'], [['hd/garage/%s/0.glb' % H, 'body']])
        self.assertIn(['hd/garage/%s/p_bf1.glb' % H, 'part'], out['modded'])
        self.assertIn(['garage/%s/body.glb' % H, 'body'], out['modded'])

    def test_record_to_configuration(self):
        out = self.node("""console.log(JSON.stringify({c: G.closestConfig(V, ['aaaa0001', 'bbbb0001', 'cccc0000', '11111111', '33333333', '3a402c7e']),
  c0: G.closestConfig(V, ['aaaa0000', 'bbbb0000', '11111111', '22222222']), mods: G.modsFromWords(V, 3, ['aaaa0001', 'bbbb0001', 'cccc0000']),
  opts: G.slotOptions(V, 'e7a4b1f5', 3), has: [G.hasModel(V, 'aaaa0001'), G.hasModel(V, 'bbbb0001'), G.hasModel(V, 'aaaa0002')]}));""")
        self.assertEqual(out['c'], '3')
        self.assertEqual(out['c0'], '0')
        self.assertEqual(out['mods'], {'e7a4b1f5': 'aaaa0001'})
        self.assertEqual(out['opts'], ['aaaa0000', 'aaaa0001', 'aaaa0002'])
        self.assertEqual(out['has'], [True, True, False])


class ThePage(unittest.TestCase):
    def test_editor_and_request(self):
        app = (ROOT / 'ui' / 'app.js').read_text('utf-8')
        # 1.57.0 (studiomerge): the Mod shop is the Car Editor Studio: one tab, and the Mod shop's way in opens the studio
        self.assertIn("['merge', 'Car Editor Studio', 'wrench'", app)
        self.assertNotIn("['studio', 'Mod shop', 'wrench'", app)
        self.assertIn("if (S.ga.sub === 'studio') { if (!ST.on) stOpen('mine'); else S.ga.sub = 'merge'; }", app)
        self.assertIn("if (main.querySelector('[data-ge3d-host]')) geMount(); else if (GE.viewer || S.ga.ge.want) geClose();", app)
        # the request garage.py MODS takes: parked cars by record id, an add's own mods, Experimental with them;
        # a parked car's mods carry the force flag (MODS FORCE) when the user turned it on for that car
        self.assertIn('({key, set: {...set}, ...(g.modsForce?.[key] ? {force: true} : {})})', app)
        self.assertIn("{mods: {...a.mods}}", app)
        self.assertIn("if (Object.keys(g.mods || {}).length || Object.keys(g.swaps || {}).length || Object.keys(g.mm || {}).length || Object.values(g.add).some(a => a.mods && Object.keys(a.mods).length)) return true;", app)
        self.assertIn('not tested on a PS5', app)
        # its buttons (Load, turn, zoom, paint) are handled before the ga- actions, which would swallow nothing of theirs
        # but must not be the only place they are looked for
        self.assertLess(app.index("if (a.startsWith('ge-')) { geAct(b); return; }"), app.index("    if (a.startsWith('ga-')) {                  // Garage"))

    def test_joaat_matches_the_engine(self):
        import sys
        sys.path.insert(0, str(ROOT / 'engine'))
        import money
        app = (ROOT / 'ui' / 'app.js').read_text('utf-8')
        fn = re.search(r'const joaat = (t => \{.*?\});', app, re.S).group(1)
        if not shutil.which('node'):
            self.skipTest('Node.js is not installed')
        names = ['bumper_f', 'livery', 'roof_attachments', 'spoiler']
        r = nodescript.run(['node', '-e', 'const j = %s; console.log(JSON.stringify(%s.map(j)))' % (fn, json.dumps(names))], capture_output=True, text=True, timeout=30)
        self.assertEqual(json.loads(r.stdout), ['%08x' % money.joaat(n) for n in names])


class TheShowroom(unittest.TestCase):
    def test_owner_review_fixes(self):
        js = (ROOT / 'ui' / 'viewer3d.js').read_text('utf-8')
        self.assertIn('c.side = cut ? THREE.DoubleSide : THREE.FrontSide;', js)     # the inner shells no longer show
        self.assertIn('function rgbOnly(geo)', js)                                     # COLOR_0's alpha mask is dropped
        self.assertIn('clearcoat: 1, clearcoatRoughness: 0.03', js)
        self.assertIn('THREE.ACESFilmicToneMapping', js)
        self.assertIn('RoomEnvironment', js)
        self.assertIn("role === 'decal'", js)
        self.assertIn('getMaxAnisotropy', js)
        self.assertNotIn('—', js)


if __name__ == '__main__':
    unittest.main()

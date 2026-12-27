"""Exercise the actual Studio camera and room helpers with synthetic meshes."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tests'))
try:
    from test_wardrobe3d_viewer import NODE, Sandbox, node
finally:
    sys.path.pop(0)


FIXTURE = r"""
import assert from 'node:assert/strict';
import * as T from 'three';
globalThis.window = globalThis;
globalThis.document = {createElement(name) {
  assert.equal(name, 'canvas');
  return {getContext() {return {
    fillRect(){}, save(){}, translate(){}, transform(){}, restore(){},
    createLinearGradient() { return {addColorStop(){}}; }
  }}};
}};
let mode = 'wide', direction = 'ltr';
globalThis.getComputedStyle = () => ({direction, getPropertyValue(key) {
  assert.equal(key, '--z-showroom');
  return mode;
}});
await import('./zema-studio.js');
const car = new T.Group(), room = new T.Group();
function add(name, x, y, z) {
  const o = new T.Object3D();
  o.name = name;
  o.position.set(x, y, z);
  car.add(o);
  return o;
}
const first = add('wheel_lf', -1, .34, -1.6);
add('wheel_rf', 1, .34, -1.6);
add('wheel_lr', -1, .34, 1.6);
add('wheel_rr', 1, .34, 1.6);
add('seat_dside_f', -.44, .4, .45);
const wheel = add('steeringwheel', -.42, .84, -.1);
const camera = new T.PerspectiveCamera(42, 16/9, .06, 200);
const initial = new T.Vector3(-3.45, 1.88, -5.72);
const target = new T.Vector3(.17, .72, .12);
camera.position.copy(initial);
const controls = {minDistance: 1.3, target: target.clone(), update(){}};
const view = {vehicle:{root:car}, bd:{root:room}, floor:new T.Group(), camera, controls,
  host:{isConnected:true}, home:{vehicleSize:new T.Vector3(2, 1.6, 4), target:new T.Vector3(0,.8,0)},
  spin:true, setSpin(enabled) {this.spin=enabled;}, mmShown(o) {return o.visible;},
  render(){}, bdPlace(){room.position.y=0; room.rotation.y=Math.PI; studio.room(room,this.home.vehicleSize);},
  stage(){}};
const studio = window.SGZemaStudio(T, view);
studio.resize(1600, 900);
"""


@unittest.skipUnless(NODE, 'Node.js is not installed')
class Studio(unittest.TestCase):
    def exercise(self, script):
        with Sandbox() as d:
            (d / 'zema-studio.js').write_bytes((ROOT / 'ui/zema-studio.js').read_bytes())
            self.assertTrue(node(FIXTURE + script + '\nconsole.log(true);', cwd=d))

    def test_resize_out_of_a_close_view_reports_resumed_turntable_once(self):
        self.exercise("""
const reports = [];
view.setSpin = function(on, report) {
  this.spin = on;
  if (report) reports.push(on);
};
studio.inspect('wheels');
assert(!view.spin && studio.category === 'wheels');
mode = 'compact';
studio.resize(780, 670);
studio.resize(790, 670);
assert(view.spin && !studio.category);
assert.deepEqual(reports, [true]);
mode = 'wide';
studio.resize(1440, 900);
studio.inspect('interior');
studio.manual();
mode = 'compact';
studio.resize(780, 670);
assert(!view.spin && !studio.category);
assert.deepEqual(reports, [true]);
""")

    def test_return_to_manual_view_and_preserve_resize(self):
        self.exercise("""
assert(camera.view.offsetX < 0);
const offset = camera.view.offsetX;
direction = 'rtl';
studio.resize(1600, 900);
assert.equal(camera.view.offsetX, -offset);
studio.inspect('wheels');
assert.equal(studio.category, 'wheels');
assert(!view.spin && camera.position.x < first.position.x);
assert.equal(camera.fov, 34);
assert.equal(studio.exteriorFov, 42);
studio.inspect('interior');
assert.equal(studio.category, 'interior');
assert.equal(camera.fov, 62);
assert(camera.position.z > wheel.position.z);
studio.inspect('body');
assert(view.spin);
assert(camera.position.equals(initial) && controls.target.equals(target));
assert.equal(controls.minDistance, 1.3);
assert.equal(camera.near, .06);
assert.equal(camera.fov, 42);
studio.inspect('interior');
studio.manual();
const eye = camera.position.clone();
assert(studio.refit(.75));
assert(camera.position.equals(eye));
mode = 'compact';
studio.resize(520, 420);
assert(!view.spin && !camera.view.enabled && !studio.category);
assert(camera.position.equals(initial.clone().sub(target).multiplyScalar(.75).add(target)));
assert.equal(controls.minDistance, 1.3 * .75);
assert.equal(camera.fov, 42);
assert.equal(camera.near, .06);
assert(!studio.refit(1.5));
""")

    def test_fallbacks_do_not_move_or_restart_camera(self):
        self.exercise("""
wheel.visible = false;
studio.inspect('interior');
first.position.y = -10;
studio.inspect('wheels');
car.remove(first);
studio.inspect('wheels');
wheel.visible = true;
view.photo = {};
studio.inspect('interior');
view.photo = null;
mode = '';
studio.resize(1600, 900);
studio.inspect('interior');
assert.equal(studio.active, false);
assert.equal(studio.category, undefined);
assert(view.spin && !camera.view.enabled);
assert.deepEqual(camera.position.toArray(), initial.toArray());
assert.equal(camera.near, .06);
assert.equal(camera.fov, 42);
""")

    def test_return_to_room_after_loading_behind_plain_and_changing_car(self):
        self.exercise("""
const {Showroom, setBackdrops, setGuard} = await import('./viewer3d.js');
const prefs = new Map([['sg.backdrop', '0']]);
globalThis.localStorage = {getItem: k => prefs.get(k), setItem: (k,v) => prefs.set(k,v)};
globalThis.location = new URL('https://fixture.invalid/');
globalThis.fetch = async () => ({ok:true, headers:{get:()=>null}, arrayBuffer: async()=>new ArrayBuffer(4)});
setBackdrops({garage:{url:'/room.glb'}});
let resolveRoom, started, guards = 0, finishes = 0;
const parsing = new Promise(r=>{started=r;});
setGuard(() => { guards++; return () => { finishes++; }; });
const v = Object.assign(Object.create(Showroom.prototype), {
  vehicle:view.vehicle, home:view.home, root:car, view:new T.Vector3(0,0,-1),
  bd:{kind:'garage',state:'loading',job:1,on:false}, renderer:{}, studio,
  parse: () => new Promise(resolve => { resolveRoom=resolve; started(); }),
  bdAdopt(o) { this.bd.root=o; o.visible=false; }, bdButton(){}, render(){}, bdLook(){}
});
car.add(new T.Mesh(new T.BoxGeometry(2,1.6,4), new T.MeshBasicMaterial()));
const loading = v.bdLoad(1);
await parsing;
v.setSimple(true, true);
resolveRoom(room);
await loading;
assert.equal(v.bd.state, 'ready');
assert.equal(room.visible, false);
assert.equal(prefs.get('sg.backdrop'), '1');
assert.equal(guards, 1);
assert.equal(finishes, 1, 'a successful hidden load must disarm crash recovery');
v.setSimple(false, true);
assert.equal(room.visible, true);
assert.equal(room.rotation.y, Math.PI/2);
const pad=room.getObjectByName('studio-service-pad');
assert(pad?.visible);
v.setSimple(true, true);
car.position.set(1,2,-3);
view.home.vehicleSize.z = 8;
v.bdSync();
assert.equal(room.visible, false);
v.setSimple(false, true);
assert.equal(room.position.x, 1);
assert.equal(room.position.z, -3);
assert(Math.abs(room.position.y - (2-.8-.065)) < 1e-6);
assert.equal(pad.scale.x, 9.4);
assert.equal(room.children.length, 1);
assert.equal(prefs.get('sg.backdrop'), '0');
assert.equal(guards, 1);
assert.equal(finishes, 1);
""")

    def test_room_recovery_marker_covers_visible_frames_and_clears_on_failure(self):
        self.exercise("""
const {Viewer, setBackdrops, setGuard} = await import('./viewer3d.js');
globalThis.location = new URL('https://fixture.invalid/');
const frames = [], events = [];
globalThis.requestAnimationFrame = fn => frames.push(fn);
globalThis.fetch = async () => ({ok:true,headers:{get:()=>null},arrayBuffer:async()=>new ArrayBuffer(4)});
setBackdrops({garage:{url:'/room.glb'}});
setGuard(() => { events.push('begin'); return () => events.push('finish'); });
const create = () => Object.assign(Object.create(Viewer.prototype), {
  bd:{kind:'garage',state:'loading',job:1,on:false}, renderer:{},
  parse:async()=>new T.Group(), bdAdopt(o){ this.bd.root=o; },
  bdButton(){}, bdPlace(){}, bdLook(){}, bdCheckSpeed(){}, render(){ events.push('draw'); }
});
const visible = create();
await visible.bdLoad(1);
assert(visible.bd.on && visible.bd.root.visible);
assert.deepEqual(events, ['begin','draw']);
frames.shift()();
assert.deepEqual(events, ['begin','draw']);
frames.shift()();
assert.deepEqual(events, ['begin','draw','finish']);
const missing = create();
missing.parse = async () => { throw Error('unavailable'); };
await missing.bdLoad(1);
assert.equal(missing.bd.state,'failed');
assert.equal(missing.bd.on,false);
assert.deepEqual(events.splice(3), ['begin','finish']);
const replaced = create();
replaced.parse = async () => { replaced.bd.job++; return new T.Group(); };
await replaced.bdLoad(1);
assert(!replaced.bd.root);
assert.deepEqual(events.slice(3), ['begin','finish']);
assert.equal(frames.length,0);
""")

    def test_3d_pad_shared_material_and_contact_with_real_transforms(self):
        self.exercise("""
const material = new T.MeshStandardMaterial({color:0xffffff});
material.color.multiplyScalar(.82 ** 12);
const before = material.color.clone();
studio.surfaces(room, new Map([[material, new T.Color(0xffffff)]]));
view.bdPlace();
view.bdPlace();
const pad = room.getObjectByName('studio-service-pad');
assert(pad.isMesh && pad.parent === room && pad.visible && pad.material.map.isCanvasTexture);
assert.equal(room.children.length, 1);
assert.equal(room.rotation.y, Math.PI / 2);
assert.equal(material.color.r, .26);
assert(pad.scale.x > view.home.vehicleSize.z);
assert(Math.abs(pad.position.y + room.position.y + pad.scale.y / 2) < .005);
const blob = new T.Mesh(new T.PlaneGeometry(), new T.MeshBasicMaterial({map:new T.Texture()}));
car.rotation.y = Math.PI;
car.position.x = 2;
studio.contact(car, 0, blob);
assert.equal(view.floor.children.length, 4);
const spot = view.floor.children[0], hub = first.getWorldPosition(new T.Vector3());
assert.equal(spot.material.map, blob.material.map);
assert.equal(spot.position.x, hub.x);
assert.equal(spot.position.z, hub.z);
mode = '';
studio.resize(1600, 900);
assert(!pad.visible && material.color.equals(before));
mode = 'wide';
studio.resize(1600, 900);
assert(pad.visible && room.children.length === 1);
assert.equal(material.color.r, .26);
""")

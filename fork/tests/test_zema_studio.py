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

# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE. See LICENSE.
"""Exercise live rim recolouring on disposable Three.js materials."""
from pathlib import Path
import shutil
import subprocess
import unittest


@unittest.skipUnless(shutil.which('node'), 'requires Node.js')
class TestRimPaintReset(unittest.TestCase):
    def test_removing_colour_restores_each_plain_rim_and_keeps_zoned_paint(self):
        ui = Path(__file__).resolve().parents[1] / 'ui'
        source = (ui / 'viewer3d.js').read_text(encoding='utf-8')
        mat_name = next(line for line in source.splitlines() if line.startswith('const matName ='))
        methods = []
        for name in ('mmRelook', 'mmApplyLook'):
            start = source.index('  ' + name + '(')
            methods.append(source[start:source.index('\n  }', start) + 4])
        script = mat_name + '\nconst show = {' + ','.join(methods) + '};\n' + """
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const three = readFileSync('vendor/three/build/three.module.min.js', 'base64');
const THREE = await import('data:text/javascript;base64,' + three);
const root = new THREE.Group();
Object.assign(show, {vehicle: {root}, mmTints(){}, mmSurf(){}, mmPrints(){}, render(){}});
const make = (name, color, metalness, roughness) => {
  const m = new THREE.MeshStandardMaterial({color, metalness, roughness});
  m.name = name;
  return m;
};
const front = make('rim', 0x607583, 0.14, 0.87);
const rear = make('rim_detail', 0xbfbfbf, 0.73, 0.19);
const tyre = make('rubber', 0x141414, 0, 0.99);
const zoned = new THREE.Mesh(new THREE.BoxGeometry(), make('rim', 0x445566, 0.5, 0.4));
zoned.userData.mmRimZ = new Uint8Array(zoned.geometry.attributes.position.count);
root.add(new THREE.Mesh(new THREE.BoxGeometry(), [front, tyre]),
         new THREE.Mesh(new THREE.BoxGeometry(), rear), zoned);
const state = m => [m.color.toArray(), m.metalness, m.roughness];
const paint = colour => show.mmRelook({colours: colour ? {1: colour} : {}, regions: {}});
const zone = () => Array.from(zoned.geometry.attributes.color.array);
const initial = [front, rear, tyre].map(state);
paint(null);
const original = zone();
for (const colour of ['d40000', '0080ff', 'd40000']) {
  paint(colour);
  const expected = [new THREE.Color('#' + colour).toArray(), 0.35, 0.28];
  assert.deepEqual(state(front), expected);
  assert.deepEqual(state(rear), expected);
  assert.deepEqual(state(tyre), initial[2]);
  assert.notDeepEqual(zone(), original);
}
paint(null);
assert.deepEqual([front, rear, tyre].map(state), initial);
assert.deepEqual(zone(), original);
// A later preview starts from the current material, even if the object is reused.
front.color.set(0x919599);
front.roughness = 0.21;
const updated = state(front);
paint('000000');
paint(null);
paint(null);
assert.deepEqual(state(front), updated);
assert.deepEqual(state(rear), initial[1]);
assert.deepEqual(state(tyre), initial[2]);
assert.deepEqual(zone(), original);
"""
        subprocess.run(['node', '--input-type=module'], cwd=ui, input=script, text=True, check=True)

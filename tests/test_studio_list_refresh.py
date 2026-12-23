"""Regression test for studio list during refresh using the actual Garage event handler."""
import pathlib
import shutil
import unittest

import nodescript


@unittest.skipUnless(shutil.which('node'), 'requires Node')
class GaragePage(unittest.TestCase):
    def test_studio_list_during_refresh(self):
        ui = pathlib.Path(__file__).resolve().parents[1] / 'ui' / 'app.js'
        script = r"""
const assert = require('node:assert/strict');
const src = require('node:fs').readFileSync(process.argv[1], 'utf8');
const start = src.indexOf('  function geRefresh(');
const refresh = src.slice(start, src.indexOf('  function geClose(', start));
const ST = {}, GE = {}, S = {slot: 'f', ga: {sub: 'merge'}};
const slotOf = file => ({file}), mmEditor = () => '', gaPlan = () => ({});
const list = {scrollTop: 724, scrollLeft: 415};
const strip = {querySelector: () => list, isEqualNode: () => false};
let replaced = false, mounted = false;
const old = {contains: () => false, querySelector: () => strip, childNodes: [strip],
             replaceWith() { replaced = true; }};
const next = {};
const view = {firstChild: next, lastChild: next, childNodes: [next], querySelector: q => q.includes('strip') ? next : null};
const main = {querySelector: () => old};
const document = {createElement: () => ({firstElementChild: view})};
function morph(current, incoming) {
  assert.equal(current, strip);
  assert.equal(incoming, next);
  list.scrollTop = list.scrollLeft = 0;
}
function geMount() { mounted = true; }
eval(refresh + ';geRefresh();');
assert.equal(replaced, false, 'keep the live car strip through loading');
assert.deepEqual(list, {scrollTop: 724, scrollLeft: 415});
assert(mounted);
"""
        result = nodescript.run(['node', '-e', script, str(ui)], text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_local_hq_vehicles_without_a_publisher_manifest(self):
        ui = pathlib.Path(__file__).resolve().parents[1] / 'ui' / 'app.js'
        script = r"""
const assert = require('node:assert/strict');
const src = require('node:fs').readFileSync(process.argv[1], 'utf8');
const clip = (a, b) => src.slice(src.indexOf(a), src.indexOf(b, src.indexOf(a)));
const local = clip('  function stVehicleIds()', '  function stAllCars(X)');
const list = clip('  const stCarNameHq =', "// EXPCODES' FORK: MERGE IN 3D.");
const GE = {};
const MMHQ = {cars: {aabbccdd: 'car1', '11223344': 'car2', bad: 'never', 'eeeeeeee': ''}};
let garage = {}, available = true, enabled = true;
const pmGarage = () => garage, mmHqIndex = () => available, mmHqOn = () => enabled;
const S = {ga:{ge:{sel:''}}}, X = {byId:new Map([['11223344',{label:'Second vehicle'}]])};
const esc = s => s, T = esc, ic = esc, nf = {format:esc};
const render = () => eval(local + list + ';stAllCarsHq(X)');
const ids = () => [...render().matchAll(/data-m="([a-f0-9]+)"/g)].map(m => m[1]).sort();
assert.deepEqual(ids(), ['11223344','aabbccdd']);
assert(render().includes('Second vehicle'));
assert.equal((render().match(/class="st-tag"/g) || []).length, 2);
assert(render().includes('id="st-model-query"'));
assert(render().includes('id="st-model-source"'));
garage = {aabbccdd:{name:'First'}, '33333333':{name:'Third'}};
assert.deepEqual(ids(), ['11223344','33333333','aabbccdd']);
const count = source => (render().match(new RegExp('data-source="'+source+'"', 'g'))||[]).length;
assert.equal(count('hq'), 2);
assert.equal(count('standard'), 1);
MMHQ.files = new Set(['car1.glb','car1.opts.json','car1_parts.opts.json','car2.glb']);
assert.equal(count('hq'), 1);
assert.equal(count('missing'), 1);
assert.deepEqual(ids(), ['11223344','33333333','aabbccdd'], 'an incomplete model must not hide a car');
MMHQ.data={};
GE.hqFailure={model:'aabbccdd',library:MMHQ.data};
assert.equal(count('missing'), 2);
MMHQ.data={};  // Replacing a library invalidates the old failure.
assert.equal(count('missing'), 1);
MMHQ.data={car1:{failed:true}};
assert.equal(count('missing'), 2);
assert.equal(count('hq'), 0);
available = false;
assert.deepEqual(ids(), ['33333333','aabbccdd']);
available = true;
enabled = false;
assert.deepEqual(ids(), ['33333333','aabbccdd']);
"""
        result = nodescript.run(['node', '-e', script, str(ui)], text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)

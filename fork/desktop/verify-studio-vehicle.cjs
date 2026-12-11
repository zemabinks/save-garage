'use strict';
const assert = require('node:assert/strict');

async function activate(control) {
  await control.waitFor({state:'visible'});
  assert(await control.isEnabled());
  await control.press('Enter');
}

async function verifyStudioVehicle(page, frame, read, bodies) {
  const idx = await read('/mm-hq/index.json');
  assert.equal(idx.files.filter(name => name.endsWith('.png')).length, 469);
  for (const name of ['game.json', 'tyredecals.json', 'aircraft_prints.json', 'tyrezones.json']) {
    assert(idx.files.includes(name), name);
    assert(Object.keys(await read('/mm-hq/' + name)).length > 0, name);
  }
  assert.equal(idx.colours.length, 213);
  assert.equal(Object.keys(idx.paint).length, 181);
  const donor = idx.fitment.rim_offset;
  for (const k of ['rim_offset', 'rim_offset_f', 'rim_offset_r']) assert.equal(idx.fitment[k].n, 6);
  // Studio replaces its controls as model loads finish. Keyboard activation remains
  // reliable when a software-rendered browser takes a long time between animation frames.
  // The setup entry and the actual pink download button above are both pointer clicks.
  const tips = frame.locator('[data-act="st-tips-ok"]');
  if (await tips.count()) await activate(tips);
  await activate(frame.locator('.st-strip [data-act="st-all"]'));
  const choice = frame.locator('[data-act="st-pickcar"][data-m="' + donor.m + '"]');
  assert.equal(await choice.getAttribute('data-m'), donor.m);
  await activate(choice);
  await frame.locator('.st-title .st-pill').filter({hasText:'High quality'}).waitFor();
  await frame.locator('.st-cams [data-do="left"]:enabled').waitFor({timeout:180000});
  const canvas = frame.locator('[data-ge3d-host] canvas').first();
  await canvas.waitFor();
  const asset = idx.cars[donor.m];
  assert(bodies.has('/mm-hq/' + asset + '.glb'), 'Studio did not load the chosen installed body');
  const box = await canvas.boundingBox();
  assert(box && box.width > 20 && box.height > 20);
  // Capture the browser's composited pixels without asking a live WebGL canvas
  // to stop animating or enabling preserveDrawingBuffer in the shipped viewer.
  const capture = () => page.screenshot({clip:box, timeout:120000});
  const before = await capture();
  await activate(frame.locator('.st-cams [data-do="left"]'));
  const after = await capture();
  assert(before.length > 2000 && !before.equals(after), 'Rotating the HQ vehicle did not change its rendered pixels');
  await activate(frame.locator('[data-act="st-cat"][data-cat="wheels"]'));
  const rows = frame.locator('.st-fit [data-act="st-chpick"][data-cat="' + donor.cat + '"][data-w]:not([data-w=""])');
  await rows.first().waitFor();
  assert((await rows.count()) >= 6, 'Expected six usable rim offsets in Studio');
  return {donor, asset, rows, before, after};
}

module.exports = {activate, verifyStudioVehicle};

// Save Garage fork. GPL v3 with the additional terms in NOTICE.
// Check the actual detail beside every choice before opening All controls.
'use strict';
const assert = require('node:assert/strict');
const reviewed = require('./paired-rails.json');

async function walk(page, tab, compact) {
  const expected = reviewed[tab];
  const steps = await page.locator('.z-pick').evaluateAll(nodes => nodes.map(n => n.dataset.zPick));
  assert.deepEqual(steps, Object.keys(expected), tab + ' section list needs review');
  const menu = page.locator('.z-compact');
  assert.deepEqual(await menu.locator('option').evaluateAll(nodes => nodes.map(n => n.value)), steps);
  const current = page.locator('.z-pick[aria-pressed=true]');
  const control = compact ? menu : current;
  await control.click({trial:true});
  await control.focus();
  const start = steps.indexOf(await current.getAttribute('data-z-pick'));
  assert(start >= 0);
  const visited = [];
  for (let i = 1; i <= steps.length; ++i) {
    const key = steps[(start + i) % steps.length];
    if (compact) await menu.selectOption(key);
    else await page.keyboard.press('ArrowDown');
    // Proxy actions can rebuild the entire editor. Inspect the new controls
    // together, without moving focus for the application between steps.
    const state = await page.evaluate(({target, compact}) => {
      const active = document.querySelectorAll('.z-pick[aria-pressed=true]');
      const menu = document.querySelector('.z-compact');
      const visible = el => el?.getClientRects().length > 0 &&
        el.checkVisibility({checkOpacity:true, checkVisibilityCSS:true}) &&
        !el.closest('[inert], [hidden], [aria-hidden=true]');
      const control = compact ? menu : active[0];
      const panel = document.querySelector('#panel');
      return {
        row:active.length === 1 && active[0].dataset.zPick, option:menu?.value,
        focus:document.activeElement === control && visible(control) && control.tabIndex === 0,
        detail:!!panel && [...panel.querySelectorAll(target)].some(visible)
      };
    }, {target:expected[key], compact});
    assert.deepEqual(state, {row:key, option:key, focus:true, detail:true},
      tab + '/' + key + ' via ' + (compact ? 'compact selector' : 'keyboard') + ': ' + JSON.stringify(state));
    visited.push(key);
  }
  return visited.sort();
}

module.exports = async function rails(page, tab) {
  if (!Object.hasOwn(reviewed, tab)) {
    assert.equal(await page.locator('.z-pick, .z-compact').count(), 0, 'Unreviewed section list in ' + tab);
    return null;
  }
  const size = page.viewportSize();
  const desktop = await walk(page, tab, false);
  await page.setViewportSize({width:520, height:640});
  try {
    return {desktop, compact:await walk(page, tab, true)};
  } finally {
    await page.setViewportSize(size);
    await page.waitForSelector('.z-rail', {state:'visible'});
  }
};

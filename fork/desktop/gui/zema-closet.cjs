// Save Garage fork. GPL v3 with the additional terms in NOTICE.
'use strict';
const assert = require('node:assert/strict');

module.exports = async function checkCloset(page) {
  await page.locator('#z-home-closet').press('Enter');
  const rail = page.locator('#z-pick-cat-tops');
  await rail.waitFor();
  const main = await page.locator('#wd-main').elementHandle();
  const firstItem = () => page.locator('#wd-items [data-wd-item]').first().getAttribute('data-wd-item');
  const first = await firstItem();
  await rail.press('ArrowDown');
  await page.waitForSelector('#z-pick-cat-bottoms[aria-pressed=true]:focus');
  assert.equal(await page.locator('.wd-cat[aria-pressed=true]').getAttribute('data-cat'), 'bottoms');
  assert.notEqual(await firstItem(), first);
  assert.ok(await main.evaluate(node => node === document.getElementById('wd-main')), 'Clothing rebuilt the entire page');
  await page.keyboard.press('ArrowUp');
  await page.waitForSelector('#z-pick-cat-tops[aria-pressed=true]:focus');
  assert.equal(await firstItem(), first);
  await main.dispose();
  await page.click('.z-back');
  await page.waitForSelector('.z-deck');
};

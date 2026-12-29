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
  await checkOutfits(page);
  await page.click('.z-back');
  await page.waitForSelector('.z-deck');
};

// Filtering must keep the actual field, not try to repair focus after replacing it.
async function checkOutfits(page) {
  const size = page.viewportSize();
  await page.setViewportSize({width: 390, height: 844});
  await page.locator('#z-wd-tab-outfits').press('Enter');
  const jump = page.locator('.z-outfit-search[aria-controls="of-q"]');
  await jump.waitFor();
  assert((await jump.boundingBox()).y < 844);
  await jump.press('Enter');
  const search = page.locator('#of-q');
  await page.waitForSelector('#of-q:focus');
  const field = await search.elementHandle();
  const cards = page.locator('#of-list-wrap .of-card');
  const ids = () => cards.evaluateAll(rows => rows.map(row => row.querySelector('[data-of]').dataset.id));
  const before = await ids();
  assert(before.length > 1);
  await search.fill('zzzz-no-such-outfit-99999');
  await page.waitForSelector('#of-list-wrap [role=status]:visible');
  assert.deepEqual(await ids(), []);
  await search.fill('');
  await cards.first().waitFor();
  assert.deepEqual(await ids(), before);
  assert(await field.evaluate(node => node === document.activeElement));
  await field.dispose();

  const preview = cards.first().locator('.of-pv-btn');
  await preview.press('Enter');
  await cards.first().locator('.of-card-preview').waitFor();
  await page.keyboard.press('Enter');
  await cards.first().locator('.of-card-preview').waitFor({state: 'detached'});
  assert(await preview.evaluate(node => node === document.activeElement &&
    node.getBoundingClientRect().bottom < document.querySelector('.z-foot').getBoundingClientRect().top));
  // The selection hint takes the user to Add. It must not stage the outfit.
  const choice = cards.locator('input[data-of]:enabled:not(:checked)').last();
  await choice.press('Space');
  await page.locator('.of-jump').press('Enter');
  await page.waitForSelector('[data-act=of-these]:focus');
  assert.equal(await page.locator('#of-ready [data-of]:checked:enabled').count(), 1);
  await page.locator('[data-act=of-none]').press('Enter');
  await page.waitForSelector('.of-jump', {state: 'detached'});

  // Changing the interface language preserves the slot, the original outfit name and the chosen action.
  await page.locator('[data-act=wd-ofview][data-v=slots]').press('Enter');
  const slot = page.locator('select[data-of-slot]').filter({has: page.locator('option[value^="replace:"]')}).first();
  await slot.waitFor();
  const labels = () => slot.evaluate(el => [el.value, ...Array.from(el.options, o => [o.value, o.label])]);
  const [selected, keep, ...choices] = await labels();
  const [value, title] = choices.find(([id]) => id.startsWith('replace:'));
  await page.evaluate(() => window.SGI18N.setLang('de', false));
  const [current, first, ...translated] = await labels();
  assert.equal(current, selected);
  assert.deepEqual(first, [keep[0], keep[1] === 'Keep it' ? 'Behalten' : 'Leer lassen']);
  const expected = title.startsWith('Put ') ? title.slice(4, -5) + ' einfügen' : 'Durch ' + title.slice(13) + ' ersetzen';
  assert.deepEqual(translated.find(([id]) => id === value), [value, expected]);
  await page.evaluate(() => window.SGI18N.setLang('en', false));
  assert.deepEqual(await labels(), [selected, keep, ...choices]);
  await page.locator('#z-wd-tab-clothing').press('Enter');
  await page.setViewportSize(size);
  await page.locator('#z-pick-cat-tops').waitFor();
}

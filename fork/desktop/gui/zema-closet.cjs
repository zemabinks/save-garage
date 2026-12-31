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
  await checkCostumeSearch(page);
  await checkOutfits(page);
  await checkClassic(page);
  await page.click('.z-back');
  await page.waitForSelector('.z-deck');
};

// The first visit has to wait for the outfits to load. Enter from a
// costume result must reveal the phone picker and carry the query over.
async function checkCostumeSearch(page) {
  const size = page.viewportSize();
  await page.setViewportSize({width: 390, height: 844});
  const source = page.locator('[data-wd-q]').first();
  await source.fill('costume');
  await page.locator('[data-act=gg3-editor]').first().press('Enter');
  const field = page.locator('[data-w3e=q]:focus');
  await field.waitFor();
  assert.equal(await field.inputValue(), 'costume');
  assert(await field.evaluate(node => {
    const r = node.getBoundingClientRect();
    return node.contains(document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2));
  }), 'Picker search is underneath another control');
  await field.press('Escape');
  assert.equal(await field.inputValue(), '');
  await page.locator('[data-act=w3e-sheet]').press('Enter');
  await page.locator('#z-wd-tab-clothing').press('Enter');
  await source.fill('');
  await page.setViewportSize(size);
  await page.locator('#z-pick-cat-tops').waitFor();
}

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
  const expected = title.startsWith('Put ') ? title.slice(4, -5) + ' hierher setzen' : 'Durch ' + title.slice(13) + ' ersetzen';
  assert.deepEqual(translated.find(([id]) => id === value), [value, expected]);
  await page.evaluate(() => window.SGI18N.setLang('en', false));
  assert.deepEqual(await labels(), [selected, keep, ...choices]);
  await page.locator('#z-wd-tab-clothing').press('Enter');
  await page.setViewportSize(size);
  await page.locator('#z-pick-cat-tops').waitFor();
}

async function checkClassic(page) {
  const size = page.viewportSize();
  await page.setViewportSize({width: 390, height: 844});
  await page.locator('#z-wd-tab-editor').press('Enter');
  const toggle = page.locator('input[data-wd-exp]');
  const enabled = await toggle.isChecked();
  if (!enabled) await toggle.press('Space');
  await page.waitForSelector('#wd-exp-help');
  const help = page.locator('.z-exp-links summary');
  await help.press('Enter');
  await page.waitForSelector('.wd-exp-list button:visible');
  assert.equal(await page.locator('.wd-exp-list button:visible').count(), 12);
  await help.press('Enter');
  const jump = page.locator('#z-outfit-slots');
  const slots = page.locator('.w3e-slots .w3e-slot');
  await jump.press('Enter');
  await page.waitForSelector('.w3e-slot[aria-pressed=true]:focus');
  const before = await page.locator('.w3e-slot[aria-pressed=true]').getAttribute('data-slot');
  const inView = button => button.evaluate(el => {
    const r = el.getBoundingClientRect();
    return el === document.activeElement && [r.left + 4, r.right - 4].every(
      x => el.contains(document.elementFromPoint(x, r.top + r.height / 2)));
  });
  await page.keyboard.press('End');
  assert(await inView(slots.last()));
  await page.keyboard.press('Home');
  await page.keyboard.press('ArrowRight');
  assert(await inView(slots.nth(1)));
  assert.equal(await page.locator('.w3e-slot[aria-pressed=true]').getAttribute('data-slot'), before);
  await page.keyboard.press('Enter');
  await page.waitForSelector('.w3e-slots li:nth-child(2) [aria-pressed=true]:focus');
  await jump.press('Enter');
  assert(await inView(slots.nth(1)));

  // Both ends of the import flow rebuild the sheet. Focus needs to survive
  // the rebuild and fit between the viewport edge and the Add clothes handle.
  const command = '.wd3-imp [data-act="osh-open"]';
  const visibleFocus = selector => page.waitForFunction(s => {
    const el = document.activeElement;
    if (!el.matches(s)) return false;
    const rect = el.getBoundingClientRect();
    return [rect.top + 3, rect.bottom - 3].every(y =>
      el.contains(document.elementFromPoint(rect.x + rect.width / 2, y)));
  }, selector);
  await page.locator(command).press('Enter');
  await visibleFocus('#osh-code');
  await page.locator('[data-act="osh-close"]').press('Enter');
  await visibleFocus('[data-act="osh-open"]');

  await page.locator('[data-act=w3e-sheet][aria-expanded=false]').press('Enter');
  const search = page.locator('[data-w3e=q]');
  const field = await search.elementHandle();
  const editor = await page.locator('.w3e-main').elementHandle();
  await search.fill('zzzz-missing-99999');
  await page.keyboard.press('Tab');
  await page.waitForSelector('.w3e-picker .w3e-empty:visible');
  assert(await field.evaluate(el => el.isConnected && document.activeElement !== el));
  await search.fill('');
  await page.waitForSelector('.w3e-picker .w3e-tile:visible');
  assert(await field.evaluate(el => el === document.activeElement));
  assert(await editor.evaluate(el => el.isConnected));
  await editor.dispose();
  await field.dispose();
  // An import error stays until closed. It must leave the backup controls,
  // empty filter and the closed sheet handle reachable in a short window.
  await page.setViewportSize({width: 520, height: 488});
  const hearts = page.locator('.w3e-fav');
  const favourites = page.locator('.w3e-favb');
  await hearts.first().press('Enter');
  await favourites.press('Enter');
  const backup = page.locator('.w3e-favbk summary');
  await backup.press('Enter');
  await page.locator('[data-w3e=favtext]').fill('invalid favourites');
  await page.locator('[data-act=w3e-fav-import]').press('Enter');
  const alert = page.locator('#toast.show[role=alert]');
  await alert.waitFor();
  await backup.press('Enter');
  assert(await inView(backup));
  await hearts.first().press('Enter');
  await page.waitForSelector('.w3e-picker .w3e-empty:visible');
  assert(await inView(favourites));
  await favourites.press('Enter');
  const sheet = page.locator('[data-act=w3e-sheet]');
  await sheet.press('Enter');
  assert.equal(await sheet.getAttribute('aria-expanded'), 'false');
  assert(await inView(sheet));
  await alert.locator('[data-act=pb-close]').click();
  if (!enabled) await toggle.press('Space');
  await page.locator('#z-wd-tab-clothing').press('Enter');
  await page.setViewportSize(size);
  await page.locator('#z-pick-cat-tops').waitFor();
}

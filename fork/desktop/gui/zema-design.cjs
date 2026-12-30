// Save Garage fork. GPL v3 with the additional terms in NOTICE.
// Offline exercise of both presentations over the built-in read-only example.
'use strict';
const assert = require('node:assert/strict');
const {chromium} = require('playwright-core');
const verifyCompatibility = require('./ui-compatibility.cjs');

// A wrapping shortcut row reduces the space available to a tall draft.
// Both bars are siblings. Changing the height of one during the other's
// ResizeObserver delivery loses a notification in WebKit and Chromium.
async function checkDraftLayout(page) {
  const previous = page.viewportSize();
  await page.setViewportSize({width: 520, height: 392});
  await page.waitForSelector('html[data-z-tiny]');
  // The earlier 200% phone checks can leave the pending edits folded.
  // Reopen them with the keyboard before measuring the expanded actions.
  const folded = page.locator('#pending > .pending-fold[aria-expanded="false"]');
  if (await folded.isVisible()) {
    await folded.press('Enter');
    await page.waitForSelector('#pending .pending-fold[aria-expanded="true"]:focus');
  }
  else await page.waitForSelector('#pending .pending-fold[aria-expanded="true"]');
  const result = await page.evaluate(async () => {
    const errors = [], heights = [];
    const onError = e => errors.push(e.message);
    const foot = document.querySelector('.z-foot'), pending = document.querySelector('#pending');
    const frame = () => new Promise(resolve => requestAnimationFrame(resolve));
    const settled = async () => {
      for (let i = 0; i < 5; i++) await frame();
      const bar = pending.getBoundingClientRect(), shortcuts = foot.getBoundingClientRect();
      heights.push([bar.height, shortcuts.height, Math.abs(bar.top - shortcuts.bottom)]);
    };
    addEventListener('error', onError);
    try {
      pending.style.height = '100vh';
      await settled();
      foot.style.minHeight = '8rem';
      await settled();
    } finally {
      foot.style.removeProperty('min-height');
      pending.style.removeProperty('height');
      await settled();
      removeEventListener('error', onError);
    }
    const buttons = [...pending.querySelectorAll(':scope > .row > button')].map(button => {
      const {top, left, right, bottom, height} = button.getBoundingClientRect();
      return {top, height, inside: left >= 0 && right <= innerWidth && bottom <= innerHeight};
    });
    return {heights, errors, buttons, limit: innerHeight / 3};
  });
  assert.deepEqual(result.errors, [], 'Draft and shortcut bars must settle without observer errors');
  const [normal, wrapped, restored] = result.heights;
  assert(wrapped[0] < normal[0] && wrapped[1] > normal[1] && Math.abs(restored[1] - normal[1]) <= 1);
  assert(result.heights.every(([bar, foot, gap]) => bar > 0 && foot > 0 && gap <= 1));
  // The example has a short English label and a single unsaved edit. Its
  // actions fit on one row here. Longer translations may wrap as needed.
  assert(restored[0] <= result.limit, 'Keep at least two thirds of the minimum window above the draft');
  assert(result.buttons.length >= 3 && result.buttons.every(b =>
    b.height >= 44 && b.inside && Math.abs(b.top - result.buttons[0].top) <= 1),
    'Check the expanded actions at 520px: ' + JSON.stringify(result));
  await page.setViewportSize(previous);
  await page.waitForSelector('html:not([data-z-tiny])');
}

async function checkCompactFind(page) {
  const previous = page.viewportSize();
  const size = await page.getAttribute('html', 'data-text-size');
  try {
    await page.setViewportSize({width: 390, height: 844});
    await page.waitForSelector('html[data-z-small] .z-find');
    assert(await page.locator('.z-find, .z-foot .z-menu').evaluateAll(nodes =>
      nodes.length === 2 && nodes.every(n => n.offsetWidth >= 44 && n.offsetHeight >= 44)));
    await page.setViewportSize({width: 320, height: 488});
    await page.evaluate(() => document.documentElement.dataset.textSize = '200');
    await page.locator('.z-find').press('Enter');
    await page.waitForSelector('#find-q:focus');
    const guide = page.locator('#find-dialog .find-guide');
    await guide.waitFor();
    await page.locator('#find-dialog').evaluate(dialog =>
      Promise.allSettled(dialog.getAnimations().map(anim => anim.finished)));
    assert(await page.evaluate(() => {
      const rect = q => document.querySelector(q).getBoundingClientRect();
      const input = rect('#find-q'), close = rect('.find-x'), list = rect('#find-list');
      return input.width >= innerWidth * .7 && close.top >= input.bottom && list.height >= 100 &&
        list.bottom <= innerHeight + 1;
    }), 'Large text leaves the search field and results visible');
    await guide.press('Enter');
    await page.waitForSelector('#find-hint');
    await page.keyboard.press('Tab');
    await page.waitForSelector('.find-x:focus');
    await page.keyboard.press('Tab');
    await page.waitForSelector('#find-hint:focus');
    await guide.press('Space');
    await page.locator('#find-hint').waitFor({state: 'hidden'});
    await page.keyboard.press('Escape');
    await page.waitForSelector('.z-find:focus');
  } finally {
    await page.evaluate(v => {
      if (v === null) document.documentElement.removeAttribute('data-text-size');
      else document.documentElement.dataset.textSize = v;
    }, size);
    await page.setViewportSize(previous);
  }
}

async function checkPlayAs(page) {
  await page.locator('#z-home-crew').press('Enter');
  assert.match(await page.locator('#z-tab-body').textContent(), /Body shape/i);
  await page.locator('#z-tab-body').press('Enter');
  const enabled = page.locator('.bs-view input[data-wd-exp]');
  const initiallyOn = await enabled.isChecked();
  if (!initiallyOn) await enabled.press('Space');
  const range = page.locator('.bs-view [data-cl-slider]:enabled').first();
  const id = await range.getAttribute('id');
  const saved = await range.inputValue();
  await range.press(saved === '0' ? 'ArrowRight' : 'ArrowLeft');
  const undo = page.locator('.bs-view .cl-sl.is-on .cl-sl-x:enabled').first();
  await undo.focus();
  assert(await undo.evaluate(n => {
    const row = n.closest('.cl-sl'), r = n.getBoundingClientRect();
    return getComputedStyle(n).color === getComputedStyle(row).color && r.width >= 44 && r.height >= 44;
  }), 'Body Undo needs dark ink on the highlighted row and a full touch target');
  await undo.press('Enter');
  assert.equal(await range.inputValue(), saved);
  await page.waitForFunction(id => {
    const el = document.activeElement;
    if (el.id !== id) return false;
    const r = el.getBoundingClientRect();
    return el.contains(document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2));
  }, id);
  if (!initiallyOn) await enabled.press('Space');
  await page.locator('#z-tab-npcswap').press('Enter');
  await page.waitForSelector('.ns-pick [data-ns-q]');
  const lucia = page.locator('.ns-who [data-who=lucia]');
  if (await lucia.getAttribute('aria-pressed') !== 'true') await lucia.press('Enter');
  const field = page.locator('.ns-pick [data-ns-q]');
  const input = await field.elementHandle();
  const selected = page.locator('.ns-grid [data-nsid=mandy]');
  await selected.waitFor();
  const first = await page.locator('.ns-card').count();
  const info = page.locator('.ns-grid .z-ns-note').first();
  const details = info.locator('summary');
  await details.press('Enter');
  await info.locator('.ns-card-note').waitFor();
  assert(await details.evaluate(n => n.querySelector('svg').clientHeight <= parseFloat(getComputedStyle(n).fontSize) * 2),
    'The character note icon stretched the whole row');
  assert(await info.locator('.ns-card-note').evaluate(n => n.clientWidth > 8 && n.clientHeight > 8));
  await details.press('Enter');
  const trigger = page.locator('.z-ns-parts summary');
  await trigger.press('Enter');
  await page.waitForSelector('.z-ns-parts .cl-parts');
  await trigger.press('Enter');
  await field.fill('zzzz-missing-character-9999');
  await page.waitForSelector('.z-ns-results .ns-card', {state:'detached'});
  assert(await input.evaluate(n => n === document.activeElement), 'Filtering replaced the search field');
  await field.fill('Mandy');
  await selected.waitFor();
  assert(await input.evaluate(n => n === document.activeElement));
  assert(await page.locator('.ns-card').count() < first);
  const proven = page.locator('.ns-filters [data-f=proven]');
  await proven.press('Enter');
  assert.equal(await proven.getAttribute('aria-pressed'), 'true');
  assert(await proven.evaluate(n => n === document.activeElement));
  assert(await selected.isVisible());
  await page.locator('.ns-filters [data-f=all]').press('Enter');
  await field.fill('');
  await page.waitForFunction(count => document.querySelectorAll('.ns-card').length === count, first);
  assert(await input.evaluate(n => n === document.activeElement));
  await input.dispose();
  await page.click('.z-back');
  await page.waitForSelector('.z-deck');
}

// The built-in example has both characters but no skill records. Keep
// its real empty state and supply scores only in an isolated test page.
async function checkCrewScores(context, local) {
  const page = await context.newPage();
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  try {
    await page.route(url => url.origin === local.origin && url.pathname === '/api/editor-example/world', async route => {
      if (route.request().method() !== 'GET') return route.fallback();
      const response = await route.fetch({maxRedirects: 0});
      const data = await response.json();
      const levels = data.levels;
      levels.problem = null;
      for (const person of levels.characters) {
        const [muscle, cardio, focus] = person.key === 'lucia' ? [4, 0, 1] : [2, 1, 3];
        for (const [skill, value] of Object.entries({muscle, cardio, focus})) {
          person.levels[skill] = {value, stat: value, max: levels.charMax[person.key][skill]};
        }
      }
      await route.fulfill({response, json: data});
    });
    await page.goto(new URL('?editor-example=1', local).href, {waitUntil: 'domcontentloaded'});
    const crew = page.locator('#z-home-crew');
    await crew.focus();
    await crew.locator('.z-levels').waitFor();
    assert.match(await crew.getAttribute('aria-label'),
      /Lucia .*Strength 5\/5, Cardio 1\/4, Focus 2\/4.*Jason .*Strength 3\/4, Cardio 2\/4, Focus 4\/4/);
    const cells = crew.locator('.z-levels > *');
    assert.deepEqual(await cells.allTextContents(), ['', 'Strength', 'Cardio', 'Focus',
      'Lucia', '5/5', '1/4', '2/4', 'Jason', '3/4', '2/4', '4/4']);
    assert(await cells.evaluateAll(ns => ns.every(n => n.scrollWidth <= n.clientWidth + 1)),
      'Skill names and both scores fit the tile');
    assert.deepEqual(errors, []);
  } finally { await page.close(); }
}

async function run(base) {
  const local = new URL(base);
  assert.equal(local.hostname, '127.0.0.1');
  assert.equal(local.protocol, 'http:');
  const progress = name => console.error('[' + Math.round(process.uptime()) + 's] ' + name);
  progress('Launch Chrome');
  const browser = await chromium.launch({
    ...(process.env.SG_CHROMIUM ? {executablePath: process.env.SG_CHROMIUM} : {channel: 'chrome'}),
    // The test profile is loopback-only. Permit software WebGL on headless CI.
    args:['--enable-unsafe-swiftshader', '--disable-background-networking']
  });
  try {
    const context = await browser.newContext({viewport: {width: 1320, height: 805},
      locale: 'en-US', reducedMotion: 'no-preference', colorScheme: 'dark', hasTouch: true});
    const page = await context.newPage(), errors = [], writes = [];
    page.setDefaultTimeout(20000);
    page.on('pageerror', e => errors.push(e.message));
    await context.route('**/*', route => {
      const request = route.request(), url = new URL(request.url());
      if (url.origin !== local.origin) return route.abort();
      if (request.method() !== 'GET') {
        writes.push(request.method() + ' ' + url.pathname);
        return route.abort();
      }
      return route.continue();
    });
    progress('First visit and upgrades');
    await require('./first-design.cjs')(browser, local);
    progress('Switch downloads');
    await require('./switch-downloads.cjs')(browser, local);
    progress('Plate previews');
    await require('./plate-previews.cjs')(context, local);
    const load = async () => {
      await page.goto(new URL('?editor-example=1', local).href, {waitUntil: 'domcontentloaded'});
      await page.locator('.hub').waitFor({state: 'attached'});
    };
    const mode = () => page.getAttribute('html', 'data-design');
    const on = () => page.getAttribute('html', 'data-z-view');
    const expected = async (selector, value) =>
      page.waitForFunction(([sel, v]) => document.querySelector(sel)?.value === v, [selector, value]);
    const toggle = async (enabled, button = '#cv-opt-zema') => {
      await page.click('#cv-pill');
      assert.deepEqual(await page.locator('#cv-dialog input[name=cv-set]').evaluateAll(ns => ns.map(n => n.value)),
        ['default', 'protanopia', 'deuteranopia', 'tritanopia', 'high-contrast']);
      assert.equal(await page.locator('.cv-opt').nth(1).getAttribute('for'), 'cv-opt-zema');
      await page.click(button);
      assert.equal(await mode(), enabled ? 'zema' : null);
      await page.click('#cv-close');
      await page.locator('#cv-dialog').waitFor({state: 'detached'});
    };
    progress('Menu and controls');
    await load();
    assert.equal(await mode(), 'zema');
    assert.equal(await page.locator('#z-welcome').count(), 0);
    await toggle(false);
    assert.equal(await mode(), null);
    assert.equal(await page.locator('.z-deck').count(), 0);
    await toggle(true);
    assert.equal(await on(), 'overview');
    await checkCompactFind(page);
    // Help and the connection pages keep the live mast. Its drawer must
    // also work outside the editor and release focus on a design switch.
    await page.click('.z-foot .z-menu');
    await page.click('#help-pill');
    await page.waitForSelector('.help-toc');
    assert.equal(await page.locator('#mast .z-menu').count(), 1);
    await page.waitForSelector('.help-toc a[aria-current="location"]');
    await page.setViewportSize({width: 390, height: 780});
    await page.waitForSelector('#mast #help-pill[aria-current="page"]');
    // The selected background switches instantly. Keep the text in sync,
    // including the first frame after opening a page from the menu.
    assert.equal(await page.locator('#help-pill').evaluate(el =>
      getComputedStyle(el).transitionProperty), 'none');
    await page.focus('#mast .z-menu');
    await page.keyboard.press('m');
    await page.waitForSelector('#find-pill:focus');
    await page.keyboard.press('Escape');
    await page.waitForSelector('#mast .z-menu[aria-expanded="false"]:focus');
    await toggle(false);
    assert.equal(await page.locator('#mast .z-menu, html[data-z-outer]').count(), 0);
    await toggle(true);
    await page.click('.side-back button');
    await page.waitForSelector('.z-deck');
    assert.equal(await page.locator('.z-menu').count(), 1);
    assert.equal(await page.locator('#mast .z-menu, html[data-z-outer]').count(), 0);
    await page.setViewportSize({width: 1320, height: 805});
    const picked = '.z-tile.is-picked';
    assert.deepEqual(await page.locator('.z-tile').evaluateAll(ns => ns.map(n => n.dataset.tab)),
      ['world', 'wardrobe', 'garage', 'ammo', 'money', 'completion', 'teleport', 'fix']);
    // Sample an actual visible picture. A wider DOM rect extends behind its
    // neighbour and cannot serve as a reliable pointer target.
    await require('./zema-closet.cjs')(page);
    await checkPlayAs(page);
    const crew = page.locator('#z-home-crew');
    await crew.focus();
    assert.equal(await crew.locator('.z-levels').count(), 0);
    assert.equal(await crew.locator('.z-brief').textContent(), 'Lucia and Jason');
    assert.equal(await crew.locator('.z-sub').textContent(), 'Body sliders');
    await checkCrewScores(context, local);
    const face = page.locator('#z-home-garage .z-face');
    assert(await face.evaluate(n => getComputedStyle(n).pointerEvents === 'none' &&
      parseFloat(getComputedStyle(n).transitionDuration) > 0));
    await page.emulateMedia({reducedMotion: 'reduce'});
    await page.locator('#z-home-garage').focus();
    assert(await face.evaluate(n => n.parentElement.matches('.is-picked:focus') &&
      !n.getAnimations({subtree: true}).length), 'Reduced motion switches the whole panel immediately');
    await page.emulateMedia({reducedMotion: 'no-preference'});
    for (const key of ['extras', 'crew', 'progress', 'garage']) {
      const point = await page.waitForFunction(key => {
        const y = Math.floor(document.querySelector('.z-deck').getBoundingClientRect().bottom / 2);
        const xs = [];
        for (let x = 4; x < innerWidth; x += 8)
          if (document.elementFromPoint(x, y)?.closest('.z-tile')?.dataset.zKey === key) xs.push(x);
        return xs.length && [xs[Math.floor(xs.length / 2)], y];
      }, key);
      const [x, y] = await point.jsonValue();
      await point.dispose();
      await page.mouse.move(x, y);
      assert.equal(await page.getAttribute(picked, 'data-z-key'), key);
      assert.equal(await page.locator('.z-tile').evaluateAll(tiles =>
        tiles.some(tile => tile.getAnimations().some(a => a.transitionProperty === 'transform'))),
        false, 'A menu hit target moves after the pointer lands');
      if (key === 'progress') {
        await page.mouse.click(x, y);
        const cards = '.z-progress[open] .z-category';
        await page.waitForSelector(cards);
        await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(() => resolve()))));
        const chosen = () => page.getAttribute(cards + ':focus', 'data-tab');
        assert.equal(await chosen(), 'completion', 'A stationary cursor changed the new menu selection');
        await page.hover(cards + '[data-tab=missions]');
        assert.equal(await chosen(), 'missions');
        await page.keyboard.press('ArrowRight');
        assert.equal(await chosen(), 'trophies');
        await page.keyboard.press('Escape');
        await page.waitForSelector(picked + '[data-z-key=progress]:focus');
        await page.keyboard.press('Enter');
        await page.click(cards + '[data-tab=missions]');
        const search = await page.waitForSelector('[data-ms-q]');
        await search.fill('no matching mission zz');
        await page.waitForSelector('.ms-empty');
        assert(await search.evaluate(el => el === document.activeElement),
          'Filtering a chapter should keep the original input and keyboard focus');
        await page.click('[data-ms-act=clear]');
        await page.waitForSelector('.ms-grid');
        const band = await page.locator('.ms-band').first().boundingBox();
        assert(band && band.height >= band.width * .55,
          'Mission artwork must have room before any optional pictures arrive');
        assert(await search.evaluate(el => el === document.activeElement && !el.value));
        await page.click('.z-back');
        await page.waitForSelector(picked + '[data-z-key=progress]');
      }
    }
    await page.click('.z-this');
    await page.waitForSelector('.save-head:focus');
    assert.equal(await page.locator('.z-files-home').count(), 1);
    await page.click('.z-files-home');
    await page.waitForSelector(picked + ':focus');
    assert.equal(await page.evaluate(() => scrollY), 0);
    await page.focus(picked);
    await page.keyboard.press('ArrowRight');
    await page.keyboard.press('ArrowRight');
    assert.equal(await page.getAttribute(picked, 'data-tab'), 'money');
    await page.keyboard.press('Enter');
    const bank = '.mx-primary input[data-edit="money"]';
    await page.waitForSelector(bank);
    assert.equal(await on(), 'money');
    const original = await page.locator(bank).elementHandle();
    const initial = await original.inputValue();
    const draft = String(Number(initial) + 723);
    await original.fill(draft);
    await expected(bank, draft);
    await page.waitForSelector('#pending:not([hidden])');
    const balance = await page.locator('.z-bank').textContent();
    assert.equal(balance.replace(/\D/g, ''), draft);
    const keep = await page.locator('.mx-primary .mg3-over').first().elementHandle();
    await page.locator('.mx-primary .mg3-over summary').first().click();
    for (let i = 0; i < 2; i++) {
      await toggle(false, i === 0 ? '#cv-opt-default' : '#cv-opt-zema');
      assert.equal(await on(), null);
      assert.equal(await page.locator('.z-head, .z-rail, .z-stage, [data-z-off], [data-z-unfold]').count(), 0);
      assert.equal(await keep.evaluate(d => d.open), true);
      assert.equal(await original.evaluate((el, q) => el === document.querySelector(q), bank), true);
      assert.equal(await original.inputValue(), draft);
      await toggle(true);
      assert.equal(await original.inputValue(), draft);
      assert.equal(await page.locator('.z-bank').textContent(), balance);
    }
    await original.fill('');
    await toggle(false);
    assert.equal(await original.inputValue(), '');
    await toggle(true);
    assert.equal(await original.inputValue(), '');
    await original.fill(draft);
    await page.locator('.z-pick').nth(1).click();
    assert.equal(await page.isVisible('.mx-more input[data-edit="money"]'), true);
    await page.keyboard.press('ArrowUp');
    assert.equal(await original.isVisible(), true);
    await page.click('.z-menu');
    for (const id of ['help-pill', 'discord-pill', 'support-pill', 'vip-pill', 'cv-pill', 'ap-pill', 'lang'])
      assert(await page.isVisible('#' + id), id + ' is accessible in the menu');
    await page.click('#ap-pill');
    await page.check('#ap-dialog [name=ap-theme][value=light]');
    await page.waitForSelector('html[data-theme=light]');
    await page.keyboard.press('Escape');
    await page.waitForSelector('#ap-dialog', {state: 'hidden'});
    await page.mouse.move(0, 0);
    const contrast = await page.evaluate(() => {
      const luminance = colour => colour.match(/[\d.]+/g).slice(0, 3).reduce((sum, c, i) => {
        const v = Number(c) / 255;
        return sum + [0.2126, 0.7152, 0.0722][i] * (v <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4);
      }, 0);
      const a = luminance(getComputedStyle(document.querySelector('#help-pill')).color);
      const b = luminance(getComputedStyle(document.querySelector('#mast')).backgroundColor);
      return (Math.max(a, b) + .05) / (Math.min(a, b) + .05);
    });
    assert(contrast >= 4.5, 'Light menu contrast after closing Display: ' + contrast);
    await page.click('#ap-pill');
    await page.locator('#ap-palette-ocean').press('Space');
    await page.waitForSelector('[data-zsg-active] #ap-palette-ocean:checked');
    await page.locator('#ap-reset').press('Enter');
    await page.waitForSelector('[data-zsg-active] #ap-palette-original:checked');
    assert(await page.locator('#ap-reset').evaluate(b => b === document.activeElement));
    await page.locator('#ap-palette-custom').press('Space');
    await page.waitForSelector('#ap-custom');
    await page.locator('#ap-reset').press('Enter');
    await page.waitForSelector('#ap-custom', {state:'hidden'});
    await page.waitForSelector('[data-zsg-active] #ap-palette-original:checked');
    await page.click('#ap-close');
    await page.keyboard.press('Escape');
    await page.click('.z-find');
    await page.waitForSelector('#find-q');
    await page.keyboard.press('Escape');
    await page.waitForSelector('#find-dialog', {state: 'hidden'});
    assert.equal(await on(), 'money');
    await page.locator('.z-pick').nth(1).click();
    assert(!await page.isVisible(bank));
    await page.click('.z-find');
    await page.fill('#find-q', 'Bank account');
    await page.keyboard.press('Enter');
    await page.waitForSelector('.mx-primary .mg3-name.is-found');
    assert.equal(await page.getAttribute('html', 'data-z-mode'), 'money', 'Find left the split Money page');
    assert(await page.isVisible(bank));
    assert.equal(await page.inputValue(bank), draft);
    await page.click('.z-back');
    await page.waitForSelector('.z-deck');
    await page.locator('.z-tile[data-tab="garage"]').focus();
    await page.keyboard.press('Space');
    await page.waitForSelector('.z-tab[data-z-sub="merge"]');
    const experimental = page.locator('#ga-exp');
    const optedIn = await experimental.isChecked();
    await page.click('.z-find');
    await page.fill('#find-q', 'Make Bulletproof');
    await page.keyboard.press('Enter');
    await page.waitForSelector('#ga-exp:focus');
    assert.equal(await experimental.isChecked(), optedIn, 'Find changed the experimental switch');
    assert.equal(await page.locator('.z-tab').count(), await page.locator('.ga-subtabs .ga-tab').count());
    assert.equal(await page.locator('#pending:not([hidden])').count(), 1);
    await require('./zema-vehicles.cjs')(page);
    progress('Compact draft layout');
    await checkDraftLayout(page);
    await page.click('.z-back');
    await page.setViewportSize({width: 520, height: 420});
    await page.emulateMedia({reducedMotion: 'reduce'});
    await page.waitForSelector('html[data-z-stack]');
    // A wrapping flex column can leave the entire second half of a short
    // screen's menu off the side of the viewport, even with visible nodes.
    await page.click('.z-menu');
    await page.waitForSelector('html[data-z-menu] #find-pill:focus');
    assert(await page.locator('#mast').evaluate(n => n.scrollWidth <= n.clientWidth + 1));
    await page.locator('#ap-pill').scrollIntoViewIfNeeded();
    assert(await page.locator('#ap-pill').evaluate(n => {
      const b = n.getBoundingClientRect();
      return n.contains(document.elementFromPoint(b.left + b.width / 2, b.top + b.height / 2));
    }));
    await page.keyboard.press('Escape');
    await page.waitForSelector('html:not([data-z-menu]) .z-deck');
    await page.tap('.z-tile[data-tab="money"]');
    assert.equal(await on(), 'overview');
    await page.tap('.z-tile[data-tab="money"]');
    await expected(bank, draft);
    await page.waitForSelector('.z-compact');
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);
    await page.selectOption('.z-compact', {index: 1});
    await page.waitForSelector('.mx-more input[data-edit="money"]');
    // At the minimum native frame the pending bar and shortcuts can occupy
    // over half the viewport. The focused label must stay above both.
    const focusedTitle = tab => page.waitForFunction(t => {
      const tile = document.activeElement;
      if (!tile.matches('.z-tile.is-picked') || tile.dataset.tab !== t) return false;
      const box = tile.querySelector('.z-word').getBoundingClientRect();
      return box.top >= 0 && box.bottom <= document.querySelector('.z-foot').getBoundingClientRect().top;
    }, tab, {timeout: 3000});
    await page.click('.z-back');
    await focusedTitle('money');
    await page.setViewportSize({width: 520, height: 392});
    await focusedTitle('money');
    for (const [key, tab] of [['End', 'fix'], ['Home', 'world'], ['ArrowLeft', 'fix']]) {
      await page.keyboard.press(key);
      await focusedTitle(tab);
    }
    await page.focus('.z-tile[data-tab="money"]');
    await page.keyboard.press('Enter');
    await page.waitForSelector('.mx-more input[data-edit="money"]');
    await page.setViewportSize({width: 1160, height: 800});
    await page.waitForSelector('.z-rail');
    assert.equal(await page.isVisible('.mx-more input[data-edit="money"]'), true);
    // Reopen a fresh page in the same profile. The example is deliberately
    // ephemeral. Only the design should persist, never the temporary edits.
    await load();
    await page.waitForSelector('.z-deck');
    await page.locator('.z-tile[data-tab=money]').focus();
    await page.keyboard.press('Enter');
    await expected(bank, initial);
    await toggle(false);
    await load();
    assert.equal(await mode(), null);
    progress('Outfit and hair');
    await require('./zema-looks.cjs')(page);
    assert.deepEqual(writes, []);
    assert.deepEqual(errors, []);
    const report = await verifyCompatibility(browser, local, progress);
    progress('Checks complete');
    console.log(JSON.stringify(report));
  } finally { await browser.close(); }
}

run(process.argv[2]).catch(e => { console.error(e); process.exitCode = 1; });

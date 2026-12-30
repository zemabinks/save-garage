// Save Garage fork. GPL v3 with the additional terms in NOTICE.
// Exercise the same synthetic save in independent profiles. No account, writes,
// downloads or Internet access. The update below exists only in intercepted JS.
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');

const screens = {
  world: '.pp3-world', body: '.bs-view', npcswap: '.ns-page', wardrobe: '.wd3-tabs',
  garage: '.ga-subtabs', ammo: '.mg3-guns', consumables: '.consumables',
  money: '.mg3-money', completion: '.cp3-hero', missions: '.ms-page',
  trophies: '.cp3-tr-hero', stats: '.pp3-stats', teleport: '.tp-page', builder: '.mb-page',
  fix: '.st3-fixes', all: '#allrows', data: '.pp3-data'
};

// Insert a real button alongside the original Garage tabs. Its handler adds
// a conditional action only on demand. A guard must be satisfied before use.
function upstreamChange(source) {
  const tabs = 'aria-label="Garage sections">';
  const dispatch = "if (a === 'reload') { const f = S.slot;";
  for (const needle of [tabs, dispatch]) assert.equal(source.split(needle).length, 2, 'Update fixture anchor ' + needle);
  return source.replace(tabs, tabs + '<button type="button" class="btn" data-act="example-open">Inspect space</button>')
    .replace(dispatch, `
    if (a === 'example-open') {
      b.setAttribute('aria-expanded', 'true');
      requestAnimationFrame(() => {
        if (!b.isConnected || b.parentElement.querySelector('[data-act=example-apply]')) return;
        const extra = document.createElement('span');
        extra.innerHTML = '<label><input type="checkbox"> Confirm</label> <button class="btn" type="button" data-act="example-apply" disabled>Mark space</button><output>0</output>';
        b.after(extra);
        const box = extra.querySelector('input'), commit = extra.querySelector('button');
        box.addEventListener('change', () => { commit.disabled = !box.checked; });
      });
      return;
    }
    if (a === 'example-apply') {
      const row = b.parentElement, result = row.querySelector('output');
      if (row.querySelector('input').checked) result.value = String(Number(result.value) + 1);
      return;
    }
    ` + dispatch);
}

// Compare controls in context, with multiplicity. Distinguish a closed
// disclosure from CSS removal. Treat only a real, visible counterpart in the
// header as a substitute for one of the original Garage or Closet tabs.
function inventory(checkedLinks = []) {
  const panel = document.querySelector('#panel');
  const controls = panel.querySelectorAll('button, input:not([type=hidden]), summary, select, textarea, a[href], ' +
    '[role=button], [role=switch], [role=tab], [role=option], [role=menuitem], [contenteditable=true]');
  const names = ['act','tab','sub','edit','action','map','weapon','ga','wd','gb','bp','op','field','who','ch','f',
    'cat','feature','spot','value','key','tier','kind','wd-item','wd-kind','keep','setting','tool','mode','profile','target'];
  // Only the text that actually wraps beyond the clamp threshold needs
  // More help. Check its target and effect below instead of comparing counts.
  // The wide map adds shortcuts to existing groups. mapGroups exercises
  // each shortcut separately. Keep every original filter in this inventory.
  return [...controls].filter(el => !checkedLinks.includes(el) && !el.hasAttribute('data-more-help') &&
    !el.matches('[data-tpm-host] .lm3-znav > button:is(.lm3-ztoggle,[data-z-group])')).map(el => {
    const ids = el.closest('.lm3') ? names.concat('group-on','cat-on','only','look','dim','dim2','level','tilt','found','size','names') : names;
    const data = ids.filter(k => el.hasAttribute('data-' + k)).map(k => k + '=' + el.getAttribute('data-' + k));
    // Compare each origin, skin tone and model, distinguishing hair-only
    // picks from the full look even when the cards have the same title.
    const extra = {'ns-p':['p'], 'ns-tone':['kit'], 'ns-use':['one','id']}[el.dataset.act];
    for (const k of extra || []) if (el.hasAttribute('data-' + k)) data.push(k + '=' + el.dataset[k]);
    // Some selection keys contain literal pipes. Keep their boundaries intact.
    const key = [el.localName, el.getAttribute('type'), el.getAttribute('role'), el.name, ...data];
    const mirror = el.hasAttribute('data-z-mirrored') && document.getElementById('z-' + el.id);
    const target = mirror || el;
    let label = (el.getAttribute('aria-label') || el.getAttribute('title') || el.getAttribute('placeholder') ||
      (el.matches('button, summary, a') ? el.textContent : el.labels?.[0]?.textContent) || '').replace(/\s+/g,' ').trim();
    if (el.matches('.ga-tab')) {
      label = (el.querySelector('.ga-tab-lbl') || el).textContent.trim();
      if (mirror) {
        const shown = target.querySelector(':scope > span')?.textContent.trim();
        if (shown !== label || target.dataset.zSub !== el.dataset.sub ||
            target.getAttribute('aria-pressed') !== el.getAttribute('aria-selected')) {
          throw new Error('Mislabelled or stale tab ' + el.id + ': ' + shown + ' / ' + label);
        }
      }
    }
    const cs = getComputedStyle(target);
    const rect = target.getBoundingClientRect();
    const shown = !!(rect.width && rect.height && cs.visibility === 'visible' && Number(cs.opacity) &&
      !target.closest('[inert], [hidden], [aria-hidden=true]'));
    return [key, label, shown, !!(target.matches(':disabled') || target.getAttribute('aria-disabled') === 'true')];
  }).sort((a,b) => JSON.stringify(a).localeCompare(JSON.stringify(b)));
}

async function checkHelp(page) {
  const missing = await page.locator('#panel .is-clamped').evaluateAll(nodes => nodes.filter(el => {
    const b = el.nextElementSibling;
    return !b?.hasAttribute('data-more-help') || b.getAttribute('aria-controls') !== el.id ||
      (el.getClientRects().length && !b.getClientRects().length);
  }).length);
  assert.equal(missing, 0, 'clipped help has no available disclosure');
  const buttons = page.locator('#panel [data-more-help]:visible');
  const n = await buttons.count();
  for (let i = 0; i < n; i++) {
    const b = buttons.nth(i), id = await b.getAttribute('aria-controls');
    const target = page.locator('#' + id);
    const open = await b.getAttribute('aria-expanded') === 'true';
    for (const expanded of [!open, open]) {
      await b.focus();
      await page.keyboard.press('Enter');
      assert.equal(await b.getAttribute('aria-expanded'), String(expanded));
      assert.equal(await target.evaluate(el => el.classList.contains('is-clamped')), !expanded);
    }
  }
  return n;
}

function compareControls(tab, original, candidate) {
  const count = list => {
    const found = new Map();
    for (const item of list) {
      const key = JSON.stringify(item);
      found.set(key, (found.get(key) || 0) + 1);
    }
    return found;
  };
  const expected = count(original), actual = count(candidate);
  const mismatch = [];
  for (const key of new Set([...expected.keys(), ...actual.keys()])) {
    if (expected.get(key) !== actual.get(key)) mismatch.push({key, Default: expected.get(key) || 0, Zema: actual.get(key) || 0});
  }
  assert.equal(mismatch.length, 0, tab + ' control mismatches ' + JSON.stringify(mismatch.slice(0, 6)).slice(0,1800));
  return {controls: original.length, visible: original.filter(r => r[2]).length,
    enabled: original.filter(r => r[2] && !r[3]).length};
}

async function start(browser, base, zema, update = false, beforeLoad) {
  const context = await browser.newContext({viewport:{width:1440,height:900}, locale:'en-US', reducedMotion:'reduce',
    serviceWorkers:'block', acceptDownloads:false});
  const page = await context.newPage(), errors = [];
  page.setDefaultTimeout(15000);
  page.on('pageerror', e => errors.push(e.message));
  await page.addInitScript(active => {
    localStorage.setItem('save-garage-design', active ? 'zema' : 'default');
    localStorage.setItem('sg-car-models-offered','1');
  }, zema);
  await context.route('**/*', async route => {
    const req = route.request(), url = new URL(req.url());
    // Both designs can try these optional, read-only resources. Exercise
    // their offline fallback without sending traffic to either service.
    if (req.method() === 'GET' && ((url.origin === 'https://savegarage.dev' && url.pathname.startsWith('/assets3d/')) ||
      (url.origin === 'https://discord.com' && url.pathname === '/api/v10/invites/savegarage'))) return route.abort();
    if (url.origin !== base.origin || req.method() !== 'GET') {
      errors.push(req.method() + ' blocked ' + url.pathname);
      return route.abort();
    }
    if (update && url.pathname === '/app.js') {
      const response = await route.fetch({maxRedirects:0});
      assert.equal(response.status(), 200);
      return route.fulfill({response,body: upstreamChange(await response.text())});
    }
    return route.continue();
  });
  if (beforeLoad) await beforeLoad(page);
  await page.goto(new URL('?editor-example=1',base).href, {waitUntil:'domcontentloaded'});
  await page.waitForSelector(zema ? '.z-deck' : '.hub');
  // Count attempted application writes before the read-only example wrapper
  // can refuse them. The context route independently denies actual requests.
  await page.evaluate(() => {
    const send = window.fetch;
    window.testWrites = [];
    window.fetch = function(input, init) {
      const method = String(init?.method || input?.method || 'GET').toUpperCase();
      if (method !== 'GET' && method !== 'HEAD') window.testWrites.push(method);
      return send.apply(this, arguments);
    };
  });
  async function enter(tab) {
    if (zema) {
      let button = page.locator('.z-tab[data-tab="' + tab + '"]');
      if (!await button.isVisible()) {
        if (await page.isVisible('.z-back')) await page.click('.z-back');
        button = page.locator('.z-tile[data-tab="' + tab + '"]');
      }
      const categories = tab === 'completion' && await button.evaluate(n => n.classList.contains('z-tile'));
      await button.focus();
      await page.keyboard.press('Enter');
      if (categories) {
        await page.waitForSelector('.z-progress[open] .z-category[data-tab=completion]:focus');
        await page.keyboard.press('Enter');
      }
    } else {
      const button = page.locator('#main [data-act="tab"][data-tab="' + tab + '"]:visible').first();
      if (!await button.isVisible() && await page.isVisible('[data-act=section-list]')) await page.click('[data-act=section-list]');
      await button.click();
    }
    await page.waitForSelector('#panel ' + screens[tab], {state:'attached'});
    assert.equal(await page.getAttribute('#panel','aria-labelledby'), 'tab-' + tab);
    assert.equal(await page.getAttribute('#tab-' + tab,'aria-selected'), 'true');
    if (zema) assert.equal(await page.getAttribute('html','data-z-view'), tab);
  }
  async function finish() {
    assert.deepEqual(errors, []);
    assert.deepEqual(await page.evaluate(() => window.testWrites), []);
    await context.close();
  }
  return {page, enter, finish};
}

// A version change can reload before the editor first draws. A late set of
// typefaces must not scroll the first saved slot behind the taller steps.
async function checkStartup(browser, base) {
  let release, requests = 0;
  const fonts = new Promise(resolve => { release = resolve; });
  let app;
  try {
    app = await start(browser, base, false, false, async pg => {
      await pg.setViewportSize({width:390, height:900});
      await pg.route(url => url.origin === base.origin && url.pathname.endsWith('.woff2'), async route => {
        requests++;
        await fonts;
        await route.fallback();
      });
      await pg.route(url => url.origin === base.origin && url.pathname === '/api/editor-example/state', async route => {
        assert.equal(route.request().method(), 'GET');
        const response = await route.fetch({maxRedirects:0});
        assert.equal(response.status(), 200);
        const data = await response.json();
        await pg.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
        // The packaged fork reads update.current ahead of the engine version.
        const version = '0.0.0-test';
        const update = data.update && {...data.update, current:version};
        await route.fulfill({json:{...data, version, update}});
      }, {times:1});
    });
    assert(requests > 0, 'No web fonts were held for the startup check');
  } finally {
    release();
  }
  const {page, finish} = app;
  assert.equal(await page.evaluate(() => performance.getEntriesByType('navigation')[0].type), 'reload');
  await page.evaluate(async () => {
    await document.fonts.ready;
    await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
  });
  assert.equal(await page.evaluate(() => scrollY), 0, 'First save scrolled behind the header on reload');
  await finish();
}

// On a phone the wrapped steps can cover the entire screen. Open Help from
// a scrolled editor and verify keyboard focus before a click can scroll it.
async function checkHelpReturn(browser, base) {
  for (const [size, height] of [['100', 900], ['175', 900], ['200', 900], ['175', 520]]) {
    const {page, finish} = await start(browser, base, false, false, async pg => {
      await pg.setViewportSize({width:390, height});
      await pg.addInitScript(s => localStorage.setItem('save-garage-text-size', s), size);
    });
    await page.evaluate(() => document.fonts.ready);
    assert.equal(await page.getAttribute('html', 'data-text-size') || '100', size);
    await page.mouse.move(368, 868);
    await page.mouse.wheel(0, 380);
    await page.waitForFunction(() => window.scrollY > 100);
    await page.click('#help-pill');
    await page.waitForSelector('.help-toc');
    const back = page.locator('.side-back button');
    const reachable = () => back.evaluate(button => {
      const {x, y, width, height} = button.getBoundingClientRect();
      return y >= 0 && y + height <= innerHeight &&
        button.contains(document.elementFromPoint(x + width / 2, y + height / 2));
    });
    assert(await reachable(), 'Help return is covered at ' + size + '% in a ' + height + 'px window');
    await page.keyboard.press('Tab');
    assert(await back.evaluate(button => button === document.activeElement));
    assert(await reachable(), 'Help return lost its visible focus at ' + size + '%');
    await back.click();
    await page.waitForSelector('.hub');
    await finish();
  }
}

// A permanent, separately reviewed list of control families. Regenerating
// source blob hashes cannot silently remove a feature from both profiles.
function contract(originals) {
  const list = {};
  for (const [tab, {items}] of Object.entries(originals)) {
    const counts = {};
    for (const [key] of items) {
      // Values, item IDs and spot IDs are compared exactly between designs.
      // Avoid pinning individual save records or translated strings here.
      const family = key.filter(part => part && !/^(?:spot|value|wd-item|key|cat-on|only|p|kit|id)=/.test(part)).join(' ');
      counts[family] = (counts[family] || 0) + 1;
    }
    list[tab] = Object.fromEntries(Object.entries(counts).sort(([a],[b]) => a < b ? -1 : a > b ? 1 : 0));
  }
  if (process.env.FORK_UI_INVENTORY) {
    fs.writeFileSync(process.env.FORK_UI_INVENTORY, JSON.stringify(list, null, 2) + '\n', {flag:'wx'});
  }
  assert.deepEqual(list, require('./paired-controls.json'), 'Reconcile the reviewed controls before approving this change');
}

// An individual edit updates both the parked card and the bulk plate editor.
// Check the common live path before expanding the alternate navigation.
async function plateEdit(page, releaseModels) {
  const action = page.locator('.ga3-car:visible [data-act="ga-customize"]').first();
  await reachable(action);
  const spot = await action.getAttribute('data-spot');
  const toggle = page.locator('[data-act="ga-customize"][data-spot="' + spot + '"]');
  await page.keyboard.press('Enter');
  await page.waitForSelector('.ga-mod-panel:visible');
  const target = await toggle.getAttribute('aria-controls');
  assert(target && await page.evaluate(id => document.getElementById(id)?.getAttribute('role') === 'region', target));
  const field = page.locator('.ga-mod-panel input[data-ga-plate][id$="-l"]').first();
  await field.waitFor({state:'visible'});
  const key = await field.getAttribute('data-ga-plate');
  const badge = page.locator('#ga-mp-' + key), reset = page.locator('#ga-plate-reset-' + key);
  const original = await badge.textContent();
  await field.fill('@');
  assert.equal(await field.getAttribute('aria-invalid'), 'true');
  assert.equal(await badge.textContent(), original);
  assert(!await reset.isVisible());
  await field.fill('Z9');
  assert.equal(await field.getAttribute('aria-invalid'), 'false');
  assert((await badge.textContent()).includes('Z9'), 'stale plate badge');
  await reachable(reset);
  if (releaseModels) {
    // Finish the background read between focus and activation. Pressing
    // Enter must still reset this plate rather than edit its text.
    const before = await reset.elementHandle();
    releaseModels();
    await page.waitForFunction(button => !button.isConnected, before);
    await before.dispose();
    assert(await reset.evaluate(el => el === document.activeElement), 'Late model list moved focus off Reset');
  }
  await page.keyboard.press('Enter');
  await reset.waitFor({state:'hidden'});
  assert.equal(await badge.textContent(), original);
  if (releaseModels) assert(await field.evaluate(el => el === document.activeElement), 'Reset lost the plate field');
  if (await toggle.getAttribute('aria-expanded') === 'true') await toggle.click();
  await page.locator('.ga-mod-panel').waitFor({state:'detached'});
  assert(!await toggle.getAttribute('aria-controls'), 'collapsed control references a missing panel');
  return {invalid:true, edited:true, reset:true};
}

// The tab shell and its static controls precede the imported map module.
// Wait for the loaded tree, then check every native group and wide shortcut.
async function unavailableMap(browser, base, zema) {
  const {page, enter, finish} = await start(browser, base, zema, false, async pg => {
    await pg.route(url => url.origin === base.origin && url.pathname === '/map3d/map3d.js', r => r.abort());
  });
  await enter('teleport');
  await page.waitForSelector('.tp3d .tpm-wait.danger');
  // The independent ground grid redraws the fallback even after the map
  // module has failed. Wait for the settled form before using its fields.
  await page.waitForSelector('#tp-read[aria-busy=false]');
  const spots = page.locator('#tp-q');
  await reachable(spots);
  await page.keyboard.type('zznotaspot');
  assert.equal(await page.locator('.tp-spot:visible').count(), 0);
  await spots.fill('');
  await page.waitForSelector('.tp-spot');
  await reachable(page.locator('.tp-custom summary').first());
  await page.keyboard.press('Enter');
  await reachable(page.locator('#tp-x'));
  if (zema) {
    // Even when the 3D panel fails, a typed coordinate should still
    // explain the accepted range and clear the hint after correction.
    for (const axis of ['x', 'y', 'z']) {
      const field = page.locator('#tp-' + axis);
      const [min, max] = await field.evaluate(el => [el.min, el.max]);
      await field.fill(String(Number(max) + 1));
      assert(await field.evaluate(el => {
        const msg = document.getElementById(el.getAttribute('aria-describedby'));
        return el.getAttribute('aria-invalid') === 'true' && msg?.getClientRects().length &&
          msg.textContent.includes(el.min) && msg.textContent.includes(el.max);
      }), 'Missing visible limits for ' + axis);
      await field.fill(min);
      assert.equal(await field.getAttribute('aria-invalid'), 'false');
      assert.equal(await field.getAttribute('aria-describedby'), null);
      await field.clear();
    }
  }
  await finish();
}

// The same space at the bottom of a small map holds the place card
// and the filters. Test actual pointer hits as well as keyboard return.
async function checkMapSheet(page) {
  const saved = page.viewportSize();
  const map = page.locator('#panel [data-tpm-host] .lm3');
  const card = map.locator('.lm3-card');
  const menu = map.locator('.lm3-menu');
  try {
    await page.setViewportSize({width:390, height:844});
    const search = map.locator('.lm3-q');
    await search.fill('#@467,219,640,0,0&p=6gui5p&d=2');
    await map.locator('.lm3-result[aria-selected=true]').waitFor();
    await search.press('Enter');
    const title = card.locator('.lm3-ctitle h3');
    await title.waitFor();
    const name = await title.textContent();
    await menu.click();
    assert(!await card.isVisible(), 'The current place blocked the filters');
    await map.locator('.lm3-handle').click();
    assert.equal(await map.getAttribute('data-sheet'), 'full');
    // The built-in example disables all file inputs. Read its own
    // progress to exercise the same live feedback and card refresh.
    assert(await map.locator('.lm3-file input').isDisabled());
    const read = map.locator('[data-act="read-found"]');
    await read.focus();
    await page.keyboard.press('Enter');
    const message = map.locator('.lm3-pfoot .lm3-pnote[aria-live]');
    await message.filter({hasText:/places ticked|none of the places/}).waitFor();
    assert(await message.evaluate(el => {
      const box = el.getBoundingClientRect(), list = el.closest('.lm3-pbody').getBoundingClientRect();
      return box.top >= list.top && box.bottom <= list.bottom;
    }), 'Progress feedback was clipped by the end of the list');
    assert(await read.evaluate(el => el === document.activeElement));
    await page.keyboard.press('Escape');
    assert(await menu.evaluate(el => el === document.activeElement));
    assert.equal(await menu.getAttribute('aria-expanded'), 'false');
    assert(await card.isVisible());
    assert.equal(await title.textContent(), name);
    await page.keyboard.press('Escape');
    assert(!await card.isVisible());
  } finally { await page.setViewportSize(saved); }
}

async function mapGroups(page, zema) {
  const map = page.locator('#panel [data-tpm-host] .lm3');
  await map.locator('.lm3-wait[hidden]').waitFor({state:'attached'});
  const groups = await map.locator('.lm3-group[data-group]').evaluateAll(nodes => nodes.map(n => n.dataset.group));
  assert(groups.length && new Set(groups).size === groups.length);
  const nav = map.locator('.lm3-znav'), toggle = nav.locator('.lm3-ztoggle');
  assert.equal(await nav.isVisible(), zema);
  assert.equal(await nav.locator('button').count(), groups.length + 1);
  assert.deepEqual(await nav.locator('[data-z-group]').evaluateAll(nodes => nodes.map(n => n.dataset.zGroup)), groups);
  const selection = () => map.locator('[data-cat-on]:checked').evaluateAll(nodes => nodes.map(n => n.dataset.catOn));
  const before = await selection();
  const help = map.locator('.lm3-top [data-act=help]');
  await reachable(help);
  await page.keyboard.press('Enter');
  const size = map.locator('.lm3-help [data-size=l]');
  await reachable(size);
  await page.keyboard.press('Enter');
  assert.equal(await size.getAttribute('aria-pressed'), 'true');
  assert(await size.evaluate(n => n === document.activeElement), 'Changing place size lost Map Help focus');
  const names = map.locator('.lm3-help [data-names]');
  const original = await names.isChecked();
  await reachable(names);
  for (const checked of [!original, original]) {
    await page.keyboard.press('Space');
    assert.equal(await names.isChecked(), checked, 'Space should toggle place names');
  }
  await page.keyboard.press('Escape');
  assert(!await map.locator('.lm3-help').isVisible());
  assert(await help.evaluate(n => n === document.activeElement), 'Closing Map Help should return to its trigger');
  if (zema) {
    // The map starts with only the category strip. Opening the list must
    // preserve the camera and the area available to the drawing.
    const stage = map.locator('.lm3-stage');
    const initial = await stage.boundingBox(), viewport = page.viewportSize();
    assert(initial && initial.width >= viewport.width * .97 && initial.height >= viewport.height * .64,
      'The wide map should fill the working area');
    assert.equal(await toggle.getAttribute('aria-expanded'), 'false');
    assert(!await map.locator('.lm3-q').isVisible());
    await reachable(toggle);
    await page.keyboard.press('Enter');
    assert.equal(await toggle.getAttribute('aria-expanded'), 'true');
    assert(await map.locator('.lm3-q').evaluate(n => n === document.activeElement));
    assert.deepEqual(await stage.boundingBox(), initial, 'Filters moved the map');
    const file = map.locator('.lm3-file');
    await file.evaluate(el => el.scrollIntoView({block:'center', behavior:'instant'}));
    assert.equal(await map.evaluate(el => el.scrollTop), 0, 'Reaching the import control displaced the map');
    await reachable(toggle);
    await page.keyboard.press('Enter');
    assert.equal(await toggle.getAttribute('aria-expanded'), 'false');
    assert(!await map.locator('.lm3-q').isVisible());
    await page.keyboard.press('Enter');
    assert.equal(await toggle.getAttribute('aria-expanded'), 'true');
    assert(await map.locator('.lm3-q').evaluate(n => n === document.activeElement));
  }
  for (const id of groups) {
    const group = map.locator('.lm3-group[data-group=' + JSON.stringify(id) + ']');
    const native = group.locator('button[data-act=group]');
    const trigger = zema ? nav.locator('button[data-z-group=' + JSON.stringify(id) + ']') : native;
    assert.equal(await native.getAttribute('aria-expanded'), 'false');
    if (zema) assert.equal(await trigger.getAttribute('aria-label'), (await native.textContent()).trim());
    await reachable(trigger);
    await page.keyboard.press('Enter');
    assert.equal(await native.getAttribute('aria-expanded'), 'true');
    if (zema) assert(await native.evaluate(n => n === document.activeElement), 'Wrong map group ' + id);
    assert(await group.locator('[data-cat-on]').first().isVisible(), 'Missing filter in ' + id);
    if (zema && id === groups[0]) {
      const box = group.locator('[data-cat-on]').first();
      const checked = await box.isChecked();
      await reachable(box);
      for (const target of [!checked, checked]) {
        await page.keyboard.press('Space');
        assert.equal(await box.isChecked(), target);
        assert(await box.evaluate(n => n === document.activeElement), 'Filter redraw lost focus');
      }
    }
    await reachable(native);
    await page.keyboard.press('Enter');
    assert.equal(await native.getAttribute('aria-expanded'), 'false');
  }
  assert.deepEqual(await selection(), before, 'Map navigation changed a filter');
  return groups.sort();
}

// The Completion index adds shortcuts inside the original panel. Verify
// each shortcut against its own section before comparing the underlying
// controls. Only these exact nodes can be omitted from the comparison.
async function completionIndex(page) {
  const fold = page.locator('#panel [data-keep=compMore]');
  const summary = fold.locator(':scope > summary');
  const open = await fold.evaluate(el => el.open);
  if (!open) await summary.press('Enter');
  const links = fold.locator('.z-completion-index > a[href]');
  const sections = fold.locator('.cp3-fold-body > .group:has(> .section-head > h3)');
  const count = await sections.count();
  assert(count > 1, 'Expected detailed Completion sections');
  assert.equal(await links.count(), count);
  const checked = [];
  for (let i = 0; i < count; ++i) {
    const link = links.nth(i), section = sections.nth(i);
    const heading = section.locator(':scope > .section-head > h3');
    const label = await heading.evaluate(el => {
      const copy = el.cloneNode(true);
      for (const extra of copy.querySelectorAll('.risk, .vh, svg, button, .badge')) extra.remove();
      return copy.textContent.trim();
    });
    assert(label);
    assert.equal(await link.textContent(), label);
    assert.equal(await link.getAttribute('href'), '#' + await section.getAttribute('id'));
    await reachable(link);
    checked.push(await link.elementHandle());
    await page.keyboard.press('Enter');
    assert(await section.evaluate(el => el === document.activeElement && el.tabIndex === -1 &&
      el.getBoundingClientRect().top < innerHeight && el.getBoundingClientRect().bottom > 0),
      'Completion link lost its destination: ' + label);
  }
  if (!open) await summary.press('Enter');
  assert.equal(await fold.evaluate(el => el.open), open);
  return checked;
}

// Play As moves the original notes and parts behind disclosures. Verify
// their contents and keyboard access before counting the original controls.
async function characterDisclosures(page) {
  const parts = page.locator('#panel .ns-pick details.z-ns-parts');
  const notes = page.locator('#panel .ns-card details.z-ns-note');
  assert.equal(await parts.count(), 1);
  const count = await notes.count();
  assert(count > 0, 'Expected example character notes');
  const checked = [];
  for (let i = -1; i < count; ++i) {
    const fold = i < 0 ? parts : notes.nth(i);
    const summary = fold.locator(':scope > summary');
    const detail = fold.locator(i < 0 ? ':scope > fieldset.cl-parts' : ':scope > .ns-card-note');
    assert.equal((await summary.textContent()).trim(), i < 0 ? 'What to change' : 'Details');
    await reachable(summary);
    const open = await fold.evaluate(el => el.open);
    if (open) await summary.press('Enter');
    assert(await detail.isHidden());
    await summary.press('Enter');
    assert(await detail.isVisible());
    assert((await detail.textContent()).trim().length > 0);
    if (!open) await summary.press('Enter');
    assert.equal(await fold.evaluate(el => el.open), open);
    assert(await summary.evaluate(el => document.activeElement === el));
    checked.push(await summary.elementHandle());
  }
  return checked;
}

// A Crew action can replace the whole panel. Keyboard focus belongs to
// the same character and the exact option, including the return from Undo.
async function checkCrewFocus(page) {
  const fill = page.locator('[data-act="world-fill"][data-what="meter"][data-who="lucia"]');
  const undo = page.locator('[data-act="world-undo"][data-what="meter"][data-who="lucia"]');
  await fill.press('Enter');
  assert(await undo.evaluate(el => el === document.activeElement), 'Meter action must focus its own Undo');
  await undo.press('Enter');
  assert(await fill.evaluate(el => el === document.activeElement), 'Undo must focus the same character’s meter');

  const skills = page.locator('input[data-world="skills"][data-who="lucia"]');
  const initial = await skills.inputValue();
  const high = page.locator('[data-act="world-fill"][data-what="skills"][data-who="lucia"][data-to="99"]');
  await high.press('Enter');
  assert.equal(await skills.inputValue(), '99');
  assert(await high.evaluate(el => el === document.activeElement), 'Keep focus on 99 instead of the first preset');
  await skills.fill(initial);
}

// A failed portrait list must not recreate the row while a reader is
// checking a warning. Keep the offline Retry control in the comparison.
async function holdPortraits(page, base) {
  const assets = new URL('/example-faces/', base), api = new URL('/api/models3d', base);
  const manifest = new URL('thumbs/manifest.json', assets);
  const key = await page.evaluate(() => SGNpcFaces.key('cs_andrea'));
  const picture = new URL('thumbs/npc/' + key + '.webp', assets);
  let release, requests = 0;
  const held = new Promise(resolve => { release = resolve; });
  page.once('close', release);
  const models = route => route.request().method() === 'GET'
    ? route.fulfill({json:{assets:{base:assets.href}}}) : route.fallback();
  const faces = async route => {
    if (route.request().method() !== 'GET') return route.fallback();
    if (++requests === 1) {
      await held;
      return route.fulfill({status:403, body:'offline'});
    }
    await route.fulfill({json:{format:'save-garage-thumbs/1', items:{npc:[key]}}});
  };
  const image = route => route.request().method() === 'GET'
    ? route.fulfill({contentType:'image/svg+xml', body:'<svg xmlns="http://www.w3.org/2000/svg" width="4" height="4"/>'})
    : route.fallback();
  await page.route(api.href, models);
  await page.route(manifest.href, faces);
  await page.route(picture.href, image);
  const retry = page.locator('#panel [data-act="npcf-retry"]');
  return {
    async offline(zema) {
      const field = page.locator(zema ? '.ns-card .z-ns-note > summary' : '.ns-pick [data-ns-q]').first();
      await reachable(field);
      const old = await field.elementHandle();
      if (zema) await field.press('Enter');
      release();
      await retry.waitFor({state:'attached'});
      assert.equal(requests, 1);
      assert(await old.evaluate(el => el.isConnected && document.activeElement === el),
        'A late portrait error replaced the focused control');
      if (zema) {
        assert(await old.evaluate(el => el.parentElement.open));
        await field.press('Enter');
      }
    },
    async recover() {
      const row = page.locator('.ns-card[data-nsid=andrea]');
      const before = await row.elementHandle();
      await retry.click();
      await row.locator('[data-npcf]').waitFor({state:'attached'});
      assert.equal(await retry.count(), 0);
      assert(await before.evaluate(el => el.isConnected), 'Retry replaced the character card');
      assert.equal(requests, 2);
    },
    async dispose() {
      page.off('close', release);
      release();
      await page.unroute(api.href, models);
      await page.unroute(manifest.href, faces);
      await page.unroute(picture.href, image);
    }
  };
}

// Map builder opens outside #panel. Exercise the real read-only example in
// each layout, including the return focus and a reversible placement.
async function builderPreview(page) {
  const button = page.locator('#panel [data-act="mb-open"]');
  await reachable(button);
  await page.keyboard.press('Enter');
  const studio = page.locator('.st.mbs[role="dialog"]');
  await studio.waitFor({state:'visible'});
  assert.equal(await studio.getAttribute('aria-modal'), 'true');
  const count = studio.locator('[data-mb-count] b').first();
  const undo = studio.locator('[data-mb="undo"]');
  assert.equal(await count.textContent(), '0');
  assert(await undo.isDisabled());
  await studio.locator('[data-mb-tab="objects"]').click();
  const piece = studio.locator('[data-mb="add"]').first();
  await reachable(piece);
  await page.keyboard.press('Enter');
  assert.equal(await count.textContent(), '1');
  await undo.click();
  assert.equal(await count.textContent(), '0');
  assert(await undo.isDisabled());
  await studio.locator('.st-done[data-mb="close"]').click();
  await studio.waitFor({state:'detached'});
  assert(await button.evaluate(el => el === document.activeElement), 'Return to the Map builder button');
  return {placed:1, undone:true, focused:true};
}

async function audit(browser, base, zema, originals, plate, rails, map, builder) {
  const {page, enter, finish} = await start(browser, base, zema), result = {};
  const frame = () => page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
  for (const tab of Object.keys(screens)) {
    const faces = tab === 'npcswap' ? await holdPortraits(page, base) : null;
    await enter(tab);
    if (zema) {
      const visited = await require('./ui-rails.cjs')(page, tab);
      if (visited) rails[tab] = visited;
    }
    if (tab === 'garage') plate[zema ? 'Zema' : 'Default'] = await plateEdit(page);
    if (zema && await page.isVisible('.z-full[aria-pressed=false]')) await page.click('.z-full');
    if (tab === 'teleport') map[zema ? 'Zema' : 'Default'] = await mapGroups(page, zema);
    await frame();
    // A changed definition (including one without an emitter we understand)
    // has to acquire a journey, not just a new hash in the review record.
    if (tab === 'world') {
      const expected = Object.keys(screens).sort();
      const names = await page.locator('#editor-sections [data-tab]').evaluateAll(nodes => nodes.map(n => n.dataset.tab).sort());
      assert.deepEqual(names, expected, 'Review the complete section map');
      if (zema) await checkCrewFocus(page);
    }
    const shortcuts = zema && tab === 'completion' ? await completionIndex(page) : [];
    if (tab === 'npcswap') {
      await faces.offline(zema);
      const notes = await page.locator('#panel .ns-card .ns-card-note').evaluateAll(nodes =>
        nodes.map(n => [n.closest('.ns-card').dataset.nsid, n.textContent.trim()]));
      if (zema) {
        assert.deepEqual(notes, originals[tab].notes, 'Preserve every character warning and its owner');
        shortcuts.push(...await characterDisclosures(page));
      } else originals[tab] = {notes};
    }
    const items = await page.evaluate(inventory, shortcuts), disclosures = await checkHelp(page);
    if (!zema) originals[tab] = {...originals[tab], items, disclosures};
    else result[tab] = {...compareControls(tab, originals[tab].items, items),
      helpTested: {Default:originals[tab].disclosures, Zema:disclosures}};
    if (zema && tab === 'teleport') await checkMapSheet(page);
    if (faces) {
      try { await faces.recover(); }
      finally { await faces.dispose(); }
    }
    if (tab === 'builder') builder[zema ? 'Zema' : 'Default'] = await builderPreview(page);
  }
  await finish();
  return result;
}

// Exercise the common dialog outside the editor subtree with real keyboard
// cancellation. Capturing #panel alone misses overlays mounted under body.
async function cancelDialog(page, zema) {
  const trigger = page.locator('#cv-pill');
  await reachable(trigger);
  await page.keyboard.press('Enter');
  const dialog = page.locator('#cv-dialog');
  await dialog.waitFor({state:'visible'});
  assert(await dialog.evaluate(el => el.contains(document.activeElement)));
  assert.equal(await dialog.locator('input[name=cv-set]').count(), 5);
  assert.equal(await dialog.locator('#cv-opt-zema').isChecked(), zema);
  await page.keyboard.press('Escape');
  await dialog.waitFor({state:'detached'});
  assert(await trigger.evaluate(el => document.activeElement === el));
}

async function primaryLayout(page, width) {
  const compact = page.locator('#z-section-picker');
  const active = page.locator('.z-pick[aria-pressed=true]');
  const previous = await active.getAttribute('data-z-pick');
  assert(previous && previous !== 'search');
  if (width === 1440) {
    const row = page.locator('.z-pick[data-z-pick=search]');
    await row.scrollIntoViewIfNeeded();
    await row.click();
  } else {
    await reachable(compact);
    await compact.selectOption('search');
  }
  const search = page.locator('#ga-mine-q');
  await reachable(search);
  await search.fill('definitely-no-garage-matches-038519');
  await page.locator('#ga-mine-body .empty').waitFor({state:'visible'});
  assert(await search.evaluate(el => el === document.activeElement), 'search lost focus on results');
  await search.fill('');
  await page.locator('#ga-mine-body .empty').waitFor({state:'detached'});
  if (width === 520) await compact.selectOption(previous);
  else {
    await page.locator('.z-pick[data-z-pick=search]').focus();
    await page.keyboard.press('Home');
  }
  await page.locator('.ga3-car:visible').first().waitFor();
}

async function dynamicTab(page) {
  const strip = page.locator('.ga-subtabs');
  await strip.evaluate(node => {
    const next = node.querySelector('.ga-tab').cloneNode(true);
    next.id = 'ga-tab-later';
    next.dataset.sub = 'later';
    next.tabIndex = -1;
    next.setAttribute('aria-selected', 'false');
    next.innerHTML = '<span class="ga-tab-lbl">Later</span>';
    next.addEventListener('click', e => { e.stopPropagation(); next.dataset.effect = 'invoked'; });
    node.append(next);
  });
  const original = strip.locator('#ga-tab-later'), mirror = page.locator('#z-ga-tab-later');
  await mirror.waitFor({state:'visible'});
  for (const attr of ['hidden', 'inert', 'aria-hidden', 'aria-disabled']) {
    // Click before mutation observers run too. A stale mirror must not
    // forward a click once its real parent has become unavailable.
    await strip.evaluate((node, attr) => {
      node.setAttribute(attr, 'true');
      document.getElementById('z-ga-tab-later').click();
    }, attr);
    if (attr === 'aria-disabled') assert(await mirror.isDisabled());
    else await mirror.waitFor({state:'hidden'});
    assert.equal(await original.getAttribute('data-effect'), null);
    await strip.evaluate((node, attr) => node.removeAttribute(attr), attr);
    await mirror.waitFor({state:'visible'});
    assert(await mirror.isEnabled());
  }
  const style = await page.addStyleTag({content:'.sg-probe-off {display:none!important}'});
  for (const target of [original, strip]) {
    await target.evaluate(node => {
      node.classList.add('sg-probe-off');
      document.getElementById('z-ga-tab-later').click();
    });
    await mirror.waitFor({state:'hidden'});
    assert.equal(await original.getAttribute('data-effect'), null);
    await target.evaluate(node => node.classList.remove('sg-probe-off'));
    await mirror.waitFor({state:'visible'});
    assert(await mirror.isEnabled());
  }
  await style.evaluate(node => node.remove());
  await page.locator('.z-tab').first().focus();
  await page.keyboard.press('End');
  assert(await mirror.evaluate(el => document.activeElement === el));
  await page.keyboard.press('Enter');
  assert.equal(await original.getAttribute('data-effect'), 'invoked');
  await original.evaluate(el => { el.disabled = true; el.firstElementChild.textContent = 'Renamed'; });
  await page.waitForFunction(() => {
    const b = document.querySelector('#z-ga-tab-later');
    return b?.disabled && b.textContent.trim() === 'Renamed';
  });
  await original.evaluate(el => el.remove());
  await mirror.waitFor({state:'detached'});
}

async function reachable(locator) {
  assert.equal(await locator.count(), 1, 'missing or duplicated action');
  assert(await locator.isVisible(), 'unreachable action');
  assert(await locator.isEnabled(), 'unexpected disabled action');
  await locator.scrollIntoViewIfNeeded();
  await locator.focus();
  assert(await locator.evaluate(el => el === document.activeElement && el.tabIndex >= 0), 'unreachable keyboard action');
  // Playwright checks stability and whether the control would receive input.
  await locator.click({trial:true});
}

function delayModels(page, base, models) {
  return page.route(url => url.origin === base.origin && url.pathname === '/api/models3d', async route => {
    if (route.request().method() !== 'GET') return route.fallback();
    await models;
    await route.fulfill({json:{assets:null}});
  });
}

// Exercise a late model list on a fresh page for each destination. It
// must not discard a keyboard action while it redraws the loading view.
async function delayedFocus(browser, base, tab) {
  let releaseModels, releaseOutfits;
  const models = new Promise(resolve => { releaseModels = resolve; });
  const outfits = new Promise(resolve => { releaseOutfits = resolve; });
  const {page, enter, finish} = await start(browser, base, true, false, async p => {
    await delayModels(p, base, models);
    if (tab === 'wardrobe') await p.route(url =>
      url.origin === base.origin && url.pathname === '/api/editor-example/outfit-editor', async route => {
      if (route.request().method() === 'GET') await outfits;
      await route.fallback();
    });
  });
  try {
    await enter(tab);
    if (tab === 'garage') return await plateEdit(page, releaseModels);
    await page.locator('[data-wd-q]').first().fill('costume');
    await page.locator('[data-act=gg3-editor]').first().press('Enter');
    const loading = page.locator('#z-wd-tab-editor:focus');
    const before = await loading.elementHandle();
    releaseModels();
    await page.waitForFunction(button => !button.isConnected, before);
    await before.dispose();
    assert(await loading.isVisible(), 'Loading tab lost focus during a refresh');
    releaseOutfits();
    const field = page.locator('[data-w3e=q]:focus');
    await field.waitFor();
    assert.equal(await field.inputValue(), 'costume');
  } finally {
    releaseModels();
    releaseOutfits();
    await finish();
  }
}

async function example(browser, base, zema) {
  // The parked preview reads the handling catalogue in the background. Make
  // it arrive *during* confirmation, when losing a DOM-only choice is visible.
  let releaseStats, releaseModels;
  const pending = new Promise(resolve => { releaseStats = resolve; });
  const models = new Promise(resolve => { releaseModels = resolve; });
  const {page, enter, finish} = await start(browser, base, zema, true, async p => {
    await delayModels(p, base, models);
    if (zema) await p.route(url => url.origin === base.origin && url.pathname === '/studio/studio-cars.json', async route => {
      if (route.request().method() !== 'GET') return route.fallback();
      await pending;
      await route.fallback();
    });
  });
  const open = page.locator('[data-act=example-open]'), apply = page.locator('[data-act=example-apply]');
  const check = page.getByLabel('Confirm', {exact:true}), count = page.locator('.ga-subtabs output');
  const effects = [], rejected = [];
  for (const [width,height] of [[1440,900],[520,420]]) {
    await page.setViewportSize({width,height});
    await enter('garage');
    if (zema) assert(await page.isVisible('.z-tab[data-z-sub=mine]'));
    if (width === 1440) await cancelDialog(page, zema);
    if (zema) {
      await primaryLayout(page, width);
      if (width === 1440) await dynamicTab(page);
    }
    assert.equal(await apply.count(), 0, 'conditional action appeared before opening');
    if (zema && width === 1440) {
      // Reproduce a dropped emitter, then put the original node back.
      await open.evaluate(el => { window.dropped = el; el.remove(); });
      await assert.rejects(reachable(open), /missing or duplicated action/);
      rejected.push('missing');
      await page.evaluate(() => { document.querySelector('.ga-subtabs').append(window.dropped); delete window.dropped; });
    }
    await reachable(open);
    if (width === 1440) await open.click();
    else await page.keyboard.press('Enter');
    await apply.waitFor({state:'attached'});
    assert.equal(await open.getAttribute('aria-expanded'), 'true');
    assert(await apply.isDisabled(), 'lost confirmation safeguard');
    assert.equal(await count.textContent(), '0');
    await check.focus();
    await page.keyboard.press('Space');
    assert(await check.isChecked());
    if (width === 1440) {
      const before = await check.elementHandle();
      const stage = await page.locator('#ga-stage').elementHandle();
      if (zema) assert.equal(await page.locator('.z-workshop .vs-card').count(), 0);
      releaseStats();
      if (zema) {
        await page.locator('.z-workshop .vs-card').waitFor({state:'visible'});
        assert(await stage.evaluate(el => el.isConnected), 'A parked estimate rebuilt the Garage');
      }
      assert(await before.evaluate(el => el.isConnected && el.checked && el === document.activeElement),
        'The handling catalogue interrupted a pending Garage action');
      releaseModels();
      await page.waitForFunction(el => !el.isConnected, stage);
      assert(await before.evaluate(el => el.isConnected && el.checked && el === document.activeElement),
        'The model list interrupted a pending Garage action');
    }
    if (zema && width === 1440) {
      // Same number of elements and handlers, but hidden by a stale style.
      const bad = await page.addStyleTag({content:'html[data-design=zema] .ga-subtabs {display:none!important}'});
      await assert.rejects(reachable(apply), /unreachable action/);
      rejected.push('unreachable');
      await bad.evaluate(el => el.remove());
    }
    await reachable(apply);
    if (width === 1440) await page.keyboard.press('Enter');
    else await apply.click();
    assert.equal(await count.textContent(), '1', 'handler did not run exactly once');
    await check.uncheck();
    assert(await apply.isDisabled());
    effects.push({width, opened:true, guarded:true, count:Number(await count.textContent())});
    if (zema && width === 1440) {
      // Set up the existing success notice without performing a save.
      // Form inputs keep Escape for native editing. Test outside the form.
      await page.locator('.z-tab[data-z-sub=mine]').focus();
      await page.locator('#passed').evaluate(el => { el.hidden = false; });
      await page.keyboard.press('Escape');
      assert(await page.locator('#passed').isHidden());
      assert.equal(await page.getAttribute('html','data-z-view'), 'garage');
      await page.keyboard.press('Escape');
      await page.locator('.z-deck').waitFor();
    } else await page.locator(zema ? '.z-back' : '.en-back').first().click();
    await page.waitForSelector('.hub');
  }
  await finish();
  return {effects,rejected};
}

module.exports = async function verifyCompatibility(browser, base, progress = () => {}) {
  progress('Startup, help and offline map');
  await checkStartup(browser, base);
  await checkHelpReturn(browser, base);
  for (const zema of [false, true]) await unavailableMap(browser, base, zema);
  const originals = {}, plate = {}, rails = {}, map = {}, builder = {};
  progress('Default controls');
  await audit(browser, base, false, originals, plate, rails, map, builder);
  contract(originals);
  progress('Zema controls');
  const sections = await audit(browser, base, true, originals, plate, rails, map, builder);
  assert.deepEqual(map.Zema, map.Default);
  progress('Keyboard focus during model loading');
  assert.deepEqual(await delayedFocus(browser, base, 'garage'), plate.Zema);
  await delayedFocus(browser, base, 'wardrobe');
  progress('Default editing');
  const original = await example(browser, base, false);
  progress('Zema editing');
  const alternate = await example(browser, base, true);
  assert.deepEqual(original.effects, alternate.effects);
  assert.deepEqual(alternate.rejected, ['missing','unreachable']);
  progress('Sub-tabs');
  const subtabs = await require('./ui-subtabs.cjs')(start, browser, base);
  progress('Showroom');
  const showroom = await require('./zema-showroom.cjs')(start, browser, base);
  return {status:'passed', sections, plate, rails, map, builder, subtabs, showroom, journeys:['rail','compact','search-empty','dialog-cancel','dynamic-tab','escape','plate-reset'],
    update:{Default:original.effects, Zema:alternate.effects, rejected:alternate.rejected}};
};

// Save Garage fork. GPL v3 with the additional terms in NOTICE.
// Exercise the ordinary tab strips before any "All controls" expansion.
'use strict';
const assert = require('node:assert/strict');

// Pin real destinations independently of either rendered strip. Visit the
// starting tabs from a sibling too, so a no-op on the initial tab cannot pass.
const parked = '.ga3-car:visible [data-act="ga-customize"]';
const routes = {
  garage: {
    prefix: 'ga', strip: '.ga-subtabs', initial: 'mine',
    steps: [
      ['End',        'share',   'textarea#vsh-code'],
      ['ArrowLeft',  'props',   '[data-act="ga-pfilter"][aria-pressed=true]'],
      ['ArrowLeft',  'special', 'input[data-ga-standout-query]'],
      ['ArrowLeft',  'police',  '[data-act="ga-pol-group"][aria-pressed=true]'],
      ['ArrowLeft',  'add',     'input#ga-q'],
      ['ArrowLeft',  'trunks',  '.gtr-veh.is-on[data-act="ga-tr-sel"]'],
      ['Home',       'mine',    parked],
      ['ArrowRight', 'merge',   '.st .st-icon[data-act="st-exit"]']
    ]
  },
  wardrobe: {
    prefix: 'wd', strip: '.wd3-tabs', initial: 'clothing',
    steps: [
      ['ArrowRight', 'weapons', '.wd-mode-bar [data-act="wd-gearcat"][data-cat=weapons]'],
      ['ArrowRight', 'outfits', 'input#of-q'],
      ['ArrowRight', 'editor',  '.w3e [data-act="oe-pick"][data-slot=current]'],
      ['ArrowRight', 'fursuit', '[data-fursuit-host] [data-fs-stage] [data-wdx-cam-menu]'],
      ['ArrowRight', 'barber',  '.wd-barber input[data-bb-q]'],
      ['ArrowRight', 'tools',   '.wd-tool-sec input[data-ic-code]'],
      ['Home',       'clothing', '.wd-layout #wd-main input[data-wd-q]']
    ]
  }
};

// Trial checks scrolling, stability, enabled state and pointer interception.
// Playwright treats opacity zero as visible. Also reject inaccessible parents.
async function actionable(control, roving = false) {
  // A late catalogue can replace the panel between resolving a locator
  // and inspecting its nodes, even with evaluateAll. Repeat both checks
  // once for a detached node. Missing, duplicate or hidden controls fail.
  for (let attempt = 0; attempt < 2; attempt++) {
    await control.click({trial: true});
    const accessible = await control.evaluateAll((nodes, roving) => {
      if (nodes.length !== 1) return false;
      const el = nodes[0];
      if (!el.isConnected) return null;
      return (roving || el.tabIndex >= 0) && !el.matches(':disabled') &&
        el.checkVisibility({checkOpacity: true, checkVisibilityCSS: true}) &&
        !el.closest('[hidden], [inert], [aria-hidden=true], [aria-disabled=true]');
    }, roving);
    if (accessible === null) continue;
    assert(accessible, 'Control is hidden or outside keyboard navigation: ' + control);
    return;
  }
  assert.fail('Control repeatedly detached during inspection: ' + control);
}

async function focused(control) {
  // The host may replace the tab strip between locator resolution and
  // evaluate(). Query the current tab and :focus together in the same turn.
  const page = control.page();
  if (await control.and(page.locator(':focus')).count() === 1) return;
  const active = await page.evaluate(() => document.activeElement?.id || document.activeElement?.localName);
  assert.fail('Expected focus on ' + control + ', found ' + active);
}

// A late model catalogue must keep the same vehicle in view, whether
// the list gains 3D controls or the fallback previews stay in place.
async function delayedCatalogue(stage, release, retained = false) {
  const page = stage.page();
  const images = stage.locator('.so-grid .ga-card [data-act="art-preview"]');
  assert(await images.count() > 1, 'Need repeated image actions for the focus check');
  const last = images.last();
  const prior = await last.elementHandle();
  const vehicle = () => last.evaluate(el =>
    el.closest('.ga-card').querySelector('[data-act=ga-standout-add]').dataset.id);
  const id = await vehicle();
  assert(id);
  await last.focus();
  await focused(last);
  const top = () => last.evaluate(el => new Promise(resolve =>
    requestAnimationFrame(() => requestAnimationFrame(() => resolve(el.getBoundingClientRect().top)))));
  const before = await top();
  const response = page.waitForResponse(r => new URL(r.url()).pathname === '/api/models3d');
  release();
  await (await response).finished();
  if (retained) {
    await top(); // let the reply and the following paint finish
    assert(await prior.evaluate(el => el.isConnected), 'A failed first catalogue keeps the Zema previews');
  } else await page.waitForFunction(el => !el.isConnected, prior);
  await focused(last);
  assert.equal(await vehicle(), id);
  assert(Math.abs(await top() - before) <= 2, 'The same Standout must stay under the pointer');
  await page.waitForFunction(() => {
    const el = document.activeElement, r = el.getBoundingClientRect();
    return el.matches('.so-grid [data-act=art-preview]') &&
      el.contains(document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2));
  });
  await page.keyboard.press('Tab');
  assert.equal(await page.evaluate(() => document.activeElement.closest('.ga-card')
    ?.querySelector('[data-act=ga-standout-add]')?.dataset.id), id);
  await page.keyboard.press('Shift+Tab');
  await focused(last);
}

async function walk(page, section, zema, release) {
  const {prefix, strip, initial, steps} = routes[section];
  const panel = page.locator('#panel[aria-labelledby="tab-' + section + '"]');
  const originals = panel.locator(strip + '[role=tablist] > [role=tab]');
  const mirrors = page.locator('.z-head[data-z-subtabs] .z-tabs > .z-tab');
  const ids = steps.map(([, sub]) => sub).sort();
  assert.deepEqual(await originals.evaluateAll(ns => ns.map(n => n.dataset.sub).sort()), ids, 'Original tabs');
  if (zema) assert.deepEqual(await mirrors.evaluateAll(ns => ns.map(n => n.dataset.zSub).sort()), ids, 'Header tabs');

  const tabId = sub => prefix + '-tab-' + sub;
  const tab = sub => zema
    ? mirrors.and(page.locator('#z-' + tabId(sub) + '[data-z-sub="' + sub + '"]'))
    : originals.and(page.locator('#' + tabId(sub) + '[data-act="' + prefix + '-sub"][data-sub="' + sub + '"]'));

  async function selected(sub) {
    const id = tabId(sub);
    const active = originals.and(page.locator('[aria-selected=true]'));
    const state = await active.evaluate(el => [
      el.id, el.dataset.act, el.dataset.sub, el.tabIndex, el.getAttribute('aria-controls')
    ]);
    assert.deepEqual(state, [id, prefix + '-sub', sub, 0, prefix + '-stage']);
    if (zema) {
      assert.equal(await page.getAttribute('html', 'data-z-view'), section);
      assert.equal(await page.getAttribute('#z-all-controls', 'aria-pressed'), 'false', 'Left normal mode');
      assert.equal(await mirrors.and(page.locator('[aria-pressed=true]')).getAttribute('id'), 'z-' + id);
      assert.equal(await tab(sub).getAttribute('aria-controls'), prefix + '-stage');
      if (sub === initial) assert.equal(await page.getAttribute('html', 'data-z-mode'), section);
    }
    const stage = panel.locator('#' + prefix + '-stage[role=tabpanel]');
    assert.equal(await stage.getAttribute('aria-labelledby'), id);
    return {stage, current: state[2]};
  }

  await selected(initial);
  await actionable(tab(initial));
  await tab(initial).focus();
  await focused(tab(initial));
  const visited = [];
  for (const [key, sub, marker] of steps) {
    try {
      // Only the active Default tab is a tab stop. Let the real keyboard
      // handler reach its siblings, never focus an inactive tab directly.
      await page.keyboard.press(key);
      const button = tab(sub);
      await focused(button);
      await actionable(button, !zema);
      await focused(button);
      assert.equal(await button.getAttribute(zema ? 'aria-pressed' : 'aria-selected'), 'false',
        'Focus alone must not activate the destination');
      await page.keyboard.press('Enter');
      const {stage, current} = await selected(sub);
      // A stage label alone can change while the body stays stale. The
      // example has multiple parked cars, with one shown at a time in Zema.
      const target = stage.locator(marker);
      const control = sub === 'mine' ? target.first() : target;
      await actionable(control);
      if (sub === 'merge') {
        await page.locator('body.st-open .st [data-act="st-car"][aria-pressed=true]').waitFor();
        // The Studio covers the tab that launched it. Its own entry handler
        // must move focus inside, even after the first vehicle refresh.
        await focused(control);
        await page.keyboard.press('Enter');
        await page.locator('body.st-open').waitFor({state:'detached'});
        assert.equal(await panel.locator('.st').count(), 0, 'Studio still mounted');
        const back = await selected(initial);
        await focused(tab(initial));
        await actionable(back.stage.locator(parked).first());
      } else {
        await focused(button);
        if (zema && sub === 'police') {
          await policeShortcuts(page);
          await button.focus();
          await focused(button);
        }
        if (zema && sub === 'barber') {
          await salonShortcuts(page);
          await button.focus();
          await focused(button);
        }
        if (zema && sub === 'tools') {
          await lookSearch(page);
          await button.focus();
          await focused(button);
        }
        if (sub === 'special') {
          await delayedCatalogue(stage, release, zema);
          await button.focus();
          await focused(button);
        }
      }
      visited.push(current);
    } catch (error) {
      throw new Error(section + '/' + sub + ' via ' + key + ' then Enter: ' + error.message, {cause: error});
    }
  }
  return visited;
}

async function policeShortcuts(page) {
  const guide = page.locator('.z-head .z-guide');
  const notes = page.locator('#ga-stage .gp > .section-head > p');
  assert.equal(await guide.getAttribute('aria-expanded'), 'false');
  const poster = page.locator('#gp-editor .gp-poster');
  if (await poster.isVisible() && await page.locator('html:not([data-z-medium])').count()) {
    assert(await poster.evaluate(el => {
      const box = el.getBoundingClientRect();
      const heading = el.closest('#gp-editor').querySelector('.gp-ed-head').getBoundingClientRect();
      return box.top < heading.bottom && box.bottom > heading.top && el.scrollWidth <= el.clientWidth + 1;
    }), 'An unloaded preview shares a row with the selected Police look');
  }
  assert.equal(await notes.first().isVisible(), false);
  assert(await page.locator('#ga-stage .gp > .section-head .risk').isVisible());
  await guide.press('Enter');
  assert(await notes.first().isVisible() && await notes.last().isVisible());
  // Reapplying the same filter refreshes the header without adding cars.
  await page.locator('.gp-groups [aria-pressed=true]').press('Enter');
  assert.equal(await guide.getAttribute('aria-expanded'), 'true');
  await guide.press('Enter');
  assert.equal(await guide.getAttribute('aria-expanded'), 'false');
  const group = page.locator('.gp-groups [aria-pressed=true]');
  const before = await group.getAttribute('data-group');
  for (const [key, dest] of [
    ['preview', '#gp-editor :is([data-act=ga-pol-load], .gp-poster .note, [data-gp3d-host])'],
    ['pick', '.gp-groups [aria-pressed=true]']
  ]) {
    const jump = page.locator('.z-head .z-police-' + key);
    await actionable(jump);
    await jump.press('Enter');
    await page.waitForFunction(selector => {
      const el = document.activeElement;
      if (!el.matches(selector)) return false;
      const r = el.getBoundingClientRect();
      return el.contains(document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2));
    }, dest);
  }
  assert.equal(await group.getAttribute('data-group'), before);
}

// The example has a local, read-only catalogue. Exercise an empty search
// and a typed custom piece independently of its contents.
async function lookSearch(page) {
  const exp = page.locator('#panel input[data-wd-exp]');
  assert(!await exp.isChecked());
  await exp.press('Space');
  const input = page.locator('#wd-stage [data-mc-q]');
  const typed = page.locator('#wd-stage [data-act=mc-hash]');
  await input.waitFor();
  const field = await input.elementHandle();
  await input.fill('does-not-exist-demo-204');
  await page.keyboard.press('Tab');
  await page.locator('[data-mc-results] > .note').waitFor();
  assert(await field.evaluate(e => e.isConnected), 'Filtering look pieces replaced the search field');
  await focused(typed);
  await input.fill('f0700001');
  await page.keyboard.press('Tab');
  await page.keyboard.press('Enter');
  const undo = page.locator('#wd-stage [data-act=mc-unadd][data-id=f0700001]');
  await undo.waitFor();
  // Let any search queued before Enter finish before checking focus.
  await page.waitForTimeout(300);
  await focused(typed);
  await undo.press('Enter');
  await undo.waitFor({state:'detached'});
  await input.fill('');
  await page.locator('#wd-stage [data-mc-results] > *').waitFor({state:'detached'});
  await exp.press('Space');
  assert(!await exp.isChecked());
}

// Offscreen collections can change the height above a shortcut. Exercise
// both directions in landscape and check the heading after layout settles.
async function salonShortcuts(page) {
  const size = page.viewportSize();
  try {
    // The last jump passes a long, deferred catalogue. After it lays out,
    // the space heading and its selected shortcut should both be reachable.
    await page.setViewportSize({width:1152, height:676});
    const rail = page.locator('.z-closet-index');
    const space = page.locator('#panel > .wd3-foot');
    const last = rail.locator('a').last();
    assert(await rail.evaluate(el => el.getBoundingClientRect().top < innerHeight - 80));
    await last.press('Enter');
    await focused(space);
    await page.waitForFunction(() => {
      const last = document.querySelector('.z-closet-index a:last-child[aria-current]');
      const heading = document.querySelector('#wd3-foot-h');
      return [last, heading].every(el => {
        if (!el) return false;
        const r = el.getBoundingClientRect();
        return el.contains(document.elementFromPoint(r.left + 5, r.top + r.height / 2));
      });
    });
    await last.focus();
    await page.setViewportSize({width:740, height:390});
    await page.waitForFunction(() => {
      const link = document.querySelector('.z-closet-index a:focus');
      const r = link?.getBoundingClientRect();
      return !!r && link.contains(document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2));
    });
    for (const kind of ['colour', 'style', 'colour']) {
      const section = page.locator('.bb-sec[aria-labelledby="bb-h-' + kind + '"]');
      const id = await section.getAttribute('id');
      assert(id);
      await page.locator('.z-closet-index a[href="#' + id + '"]').press('Enter');
      await focused(section);
      const visible = await section.evaluate(async el => {
        for (let i = 0; i < 4; i++) await new Promise(requestAnimationFrame);
        const heading = el.querySelector('h3'), r = heading.getBoundingClientRect();
        return document.activeElement === el && r.top >= 0 && r.bottom <= innerHeight &&
          heading.contains(document.elementFromPoint(r.left + 4, r.top + r.height / 2));
      });
      assert(visible, 'Offscreen salon heading after shortcut to ' + kind);
    }
    const options = page.locator('#panel input[data-wd-exp]');
    const colour = page.locator('.bb-sec[aria-labelledby=bb-h-colour]');
    const toggle = colour.locator('.z-salon-options');
    const keep = colour.locator('input[data-bb-id=""]');
    const pick = colour.locator('input[data-bb-id]').nth(1);
    assert(!await options.isChecked());
    assert(await pick.isDisabled());
    await toggle.press('Enter');
    await focused(options);
    assert(!await options.isChecked(), 'A shortcut cannot opt in for the user');
    await options.press('Space');
    await pick.waitFor({state:'visible'});
    assert(await pick.isEnabled());
    assert.equal(await toggle.count(), 0);
    const list = await colour.elementHandle();
    await keep.press('ArrowDown');
    await focused(pick);
    assert(await pick.isChecked());
    await page.locator('#z-wd-tab-barber .z-count').waitFor();
    assert(await pick.evaluate(el => el.closest('.bb-col').classList.contains('on')));
    await page.keyboard.press('ArrowUp');
    await focused(keep);
    assert(await keep.isChecked());
    await page.locator('#z-wd-tab-barber .z-count').waitFor({state:'detached'});
    assert(await list.evaluate(el => el.isConnected), 'Changing a swatch rebuilt the entire list');
    await options.press('Space');
    assert(await pick.isDisabled());
  } finally {
    await page.setViewportSize(size);
  }
}

// Selecting a subcategory should leave focus on the filter and the first
// matching name above the fixed footer, even with both pickers scrolling.
async function classicPicker(page) {
  const size = page.viewportSize();
  try {
    await page.setViewportSize({width:930, height:720});
    const experimental = page.locator('input[data-wd-exp]');
    if (!await experimental.isChecked()) {
      await experimental.focus();
      await page.keyboard.press('Space');
    }
    const tops = page.locator('[data-act=w3e-cat][data-k=tops]');
    await tops.focus();
    await page.keyboard.press('Enter');
    const filter = page.locator('[data-act=w3e-sub][data-k=base]');
    await filter.focus();
    await page.keyboard.press('Enter');
    await page.waitForFunction(() => {
      const match = document.querySelector('.w3e-tiles .w3e-tnm');
      const control = document.querySelector('[data-act=w3e-sub][data-k=base][aria-pressed=true]:focus');
      return [control, match].every(el => {
        if (!el) return false;
        const b = el.getBoundingClientRect();
        return b.height && el.contains(document.elementFromPoint(b.left + b.width / 2, b.bottom - 2));
      });
    }, null, {timeout:3000});
    // Enter on Show more should reveal the first new garment, not move
    // focus to a second Show more several screenfuls further down.
    await page.locator('[data-act=w3e-sub][data-k=all]').focus();
    await page.keyboard.press('Enter');
    const more = page.locator('[data-act=w3e-more]');
    if (await more.isVisible()) {
      const shown = await page.locator('.w3e-tiles .w3e-tile').count();
      await more.focus();
      await page.keyboard.press('Enter');
      await page.waitForFunction(count => {
        const first = document.querySelectorAll('.w3e-tiles .w3e-tile')[count];
        const name = first?.querySelector('.w3e-tnm');
        if (!name || !first.contains(document.activeElement)) return false;
        const b = name.getBoundingClientRect();
        return b.height && first.contains(document.elementFromPoint(b.left + b.width / 2, b.bottom - 2));
      }, shown, {timeout:3000});
    }
  } finally {
    await page.setViewportSize(size);
  }
}

// Resizing in the full-screen editor rechecks the original Wardrobe tabs.
// They must stay unavailable behind the scene and return on the first Back.
// The studio sits above the app, so the page footer must not offset these
// controls. In particular Quick mode loses its stage and both sides
// have to fit without pushing Copy or Share past the edge of the window.
async function studioControls(page) {
  const box = page.locator('.wds');
  const shell = box.locator('.wdx-shell');
  const more = shell.locator('[data-wdx-more]');
  const quick = shell.locator('.wdx-quick-on');
  const done = box.locator('.wds-done');
  const resize = async (size, width, height, layout) => {
    await page.setViewportSize({width, height});
    await page.evaluate(size => {
      if (size === 100) document.documentElement.removeAttribute('data-text-size');
      else document.documentElement.dataset.textSize = String(size);
    }, size);
    await box.locator('.wdx-shell[data-wdx-layout=' + layout + ']').waitFor({timeout:3000});
    await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
  };
  const check = async () => {
    await actionable(done);
    await actionable(more, true);
    for (const key of ['[data-wdx-keep=save]', '[data-wdx-keep=code]', '[data-wdx-keep=import]', '[data-wdx-share]', '[data-wdx-write]']) {
      const btn = shell.locator('.wdx-acts ' + key);
      // Preview deliberately disables some actions. Test the actual hit
      // targets and boundaries without enabling or firing them.
      const hit = await btn.evaluate(el => {
        el.scrollIntoView({block:'nearest', inline:'nearest', behavior:'instant'});
        const r = el.getBoundingClientRect();
        const dialog = el.closest('.wds');
        return r.width > 0 && r.height > 0 && r.left >= -1 && r.right <= innerWidth + 1 &&
          !dialog.scrollLeft && !el.closest('.wdx-shell').scrollLeft &&
          el.contains(document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2));
      });
      assert(hit, 'Studio action covered or pushed off screen: ' + key);
    }
    await actionable(done);
  };
  await check();
  await more.click();
  await shell.locator('.wdx-quick-b').click();
  await quick.waitFor();
  await resize(200, 1024, 768, 'tablet');
  await check();
  await quick.click();
  await quick.waitFor({state:'hidden'});
  await check();
  await resize(100, 1320, 805, 'desktop');
}

async function phoneEditor(page, zema) {
  const tab = page.locator(zema ? '#z-wd-tab-editor' : '#wd-tab-editor');
  await tab.click();
  if (zema) await classicPicker(page);
  const preview = page.locator('[data-act="nw-open"]');
  await preview.focus();
  // Simulate a slow first module load. Resize after the shell appears but
  // before the editor attaches its normal window resize handler.
  let release;
  const held = new Promise(resolve => { release = resolve; });
  const origin = new URL(page.url()).origin;
  const part = url => url.origin === origin && url.pathname === '/wardrobe/share.js';
  await page.route(part, async route => {
    assert.equal(route.request().method(), 'GET');
    await held;
    return route.continue();
  }, {times:1});
  try {
    await Promise.all([page.waitForRequest(request => part(new URL(request.url()))), page.keyboard.press('Space')]);
    await page.locator('.wds .wdx-shell[data-wdx-layout=desktop]').waitFor();
    await page.setViewportSize({width:390, height:780});
    await page.evaluate(() => new Promise(done => requestAnimationFrame(() => done())));
  } finally { release(); }
  const full = page.locator('.wdx-shell[data-wdx-full=true]');
  const back = full.locator('[data-wdx-full-off]');
  const reopen = preview;
  await actionable(back);
  await page.setViewportSize({width:408, height:780});
  await page.evaluate(() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(() => done()))));
  await actionable(back);
  assert(!await tab.isVisible(), 'A Wardrobe tab is visible behind the phone editor');
  assert(!await preview.isVisible(), 'The opener is visible behind the phone editor');
  assert.equal(await page.locator('[data-z-reading]').count(), 0, 'Phone editor left the background exposed');
  if (zema) {
    await phoneActions(page, full);
    await phoneBrowse(page, full);
    // Closing the standalone studio unloads the test catalogue.
    await browseFilters(page);
  }
  // 1.70 mounts a standalone studio. Back closes it and restores
  // the opener. Re-enter it from the keyboard, then exit with Done.
  await back.click();
  await full.waitFor({state:'detached'});
  await focused(reopen);
  await actionable(reopen);
  assert(await tab.isVisible(), 'The active Wardrobe tab did not return');
  await page.keyboard.press('Enter');
  await full.waitFor();
  await actionable(back);
  assert(await page.locator('.wds').evaluate(el => el.contains(document.activeElement)),
    'Reopening left keyboard focus outside the studio');
  await back.press('Enter');
  await full.waitFor({state:'detached'});
  await focused(reopen);
  // A phone has Back in the studio. The separate Done bar starts at 700px.
  await page.setViewportSize({width:1320, height:805});
  await reopen.press('Enter');
  await page.locator('.wds .wdx-shell[data-wdx-layout=desktop]').waitFor();
  const keep = page.locator('.wds .wdx-acts [data-wdx-keep]');
  await keep.first().waitFor();
  assert.deepEqual(await keep.evaluateAll(buttons => buttons.map(b => b.dataset.wdxKeep)),
    ['save', 'code', 'import'], 'The studio should have one set of outfit actions');
  const openImport = page.locator('.wds [data-wdx-keep=import]');
  await actionable(openImport);
  await openImport.press('Enter');
  const sheet = page.locator('.wds .wdx-share[open]');
  await sheet.locator('[data-wdx-share-in]').waitFor();
  await sheet.locator('[data-wdx-share-act=close]').press('Enter');
  await focused(openImport);
  const share = page.locator('.wds .wdx-acts [data-wdx-share]');
  await share.press('Enter');
  await sheet.locator('[data-wdx-share-tab=share][aria-selected=true]').waitFor({timeout:3000});
  await sheet.locator('[data-wdx-share-act=close]').press('Enter');
  await focused(share);
  await studioControls(page);
  const done = page.locator('.wds .wds-done[data-wds-done]');
  await actionable(done);
  await done.press('Enter');
  await page.locator('.wds').waitFor({state:'detached'});
  await focused(reopen);
  await actionable(tab);
  const classic = page.locator('[data-act="nw-classic"]');
  await classic.press('Enter');
  await page.locator('.wds-classic').waitFor();
  await focused(reopen);
}

// A centred icon can be clickable while the word below it is split into
// individual letters, or a later row of actions has fallen off the screen.
async function phoneActions(page, full) {
  const size = page.viewportSize(), root = page.locator('html');
  const scale = await root.getAttribute('data-text-size');
  const setSize = value => root.evaluate((el, size) => {
    if (size == null) el.removeAttribute('data-text-size');
    else el.setAttribute('data-text-size', size);
  }, value);
  try {
    await page.setViewportSize({width:320, height:640});
    for (const zoom of [null, '200']) {
      await setSize(zoom);
      const buttons = full.locator('.wdx-tab, .wdx-who-b');
      await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
      assert.equal(await buttons.count(), 7);
      const failures = await buttons.evaluateAll(items => items.filter(btn => {
        const r = btn.getBoundingClientRect(), label = btn.querySelector('span:not(.wdx-tube,.wdx-tab-n)');
        const text = document.createRange();
        text.selectNodeContents(label);
        const hit = document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2);
        return r.width < 44 || r.height < 44 || r.left < -1 || r.right > innerWidth + 1 ||
          r.bottom > innerHeight + 1 || !btn.contains(hit) || text.getClientRects().length > 1;
      }).map(btn => btn.textContent.trim()));
      assert.deepEqual(failures, [], 'Phone editor labels and actions at ' + (zoom || 100) + '%');
    }
    // Both popovers start on the current choice, which may be well down
    // the list after translated labels wrap. Check focus without auto-scroll.
    for (const [command, popup] of [['cam-menu','cam-pop'], ['lt-main','lt-pop']]) {
      const trigger = full.locator('[data-wdx-' + command + ']');
      await trigger.focus();
      await page.keyboard.press('Enter');
      await full.locator('[data-wdx-' + popup + ']').waitFor();
      if (command === 'cam-menu') await page.keyboard.press('End');
      await page.waitForFunction(key => {
        const el = document.activeElement;
        const menu = el.closest('[data-wdx-' + key + ']');
        if (!menu) return false;
        const bounds = menu.getBoundingClientRect();
        if (bounds.left < -1 || bounds.right > innerWidth + 1) return false;
        const b = el.getBoundingClientRect();
        return b.height && [b.y + 2, b.bottom - 2].every(y =>
          el.contains(document.elementFromPoint(b.x + b.width / 2, y)));
      }, popup, {timeout:3000});
      await page.keyboard.press('Escape');
      await focused(trigger);
    }
  } finally {
    await setSize(scale);
    await page.setViewportSize(size);
  }
}

// A cached failure must request the catalogue once on explicit retry.
// The busy button keeps its focus while a second press is ignored.
async function phoneModelRetry(page, full) {
  const retry = full.locator('[data-wdx-retry]');
  const request = url => url.origin === new URL(page.url()).origin && url.pathname === '/api/models3d';
  let release, attempts = 0;
  const pending = new Promise(resolve => { release = resolve; });
  const unavailable = async route => {
    assert.equal(route.request().method(), 'GET');
    attempts++;
    await pending;
    await route.fulfill({json:{assets:null}});
  };
  await page.route(request, unavailable);
  try {
    await actionable(retry);
    await retry.press('Enter');
    await full.locator('[data-wdx-retry][aria-busy=true]').waitFor({timeout:3000});
    await focused(retry);
    await page.keyboard.press('Enter');
    release();
    await full.locator('[data-wdx-retry]:not([aria-busy])').waitFor({timeout:5000});
    assert.equal(attempts, 1, 'Expected one request when retrying the unavailable 3D catalogue');
    await focused(retry);
  } finally {
    release();
    await page.unroute(request, unavailable);
  }
}

// The phone drawer should expose a garment, not just its controls. In a
// short sheet the controls collapse and Escape should return to the toggle.
async function phoneBrowse(page, full) {
  const size = page.viewportSize();
  await full.locator('[data-wdx-tab=browse]').press('Enter');
  // This example has no model service. A missing catalogue must be
  // distinguishable from a search with no matches. Supply only names
  // and slots on retry, through the same read-only split as the app.
  const retry = full.locator('[data-wdx-reload]');
  await retry.waitFor({state:'visible', timeout:5000});
  assert(!await full.locator('[data-wdx-empty] [data-wdx-reset]').isVisible());
  // Trial clicks can scroll a clipped retry into view, so test both
  // targets before interacting with either one at the shortest size.
  try {
    await page.setViewportSize({width:320,height:488});
    await page.waitForFunction(() => ['retry', 'reload'].every(key => {
      const el = document.querySelector('.wdx-shell[data-wdx-full=true] [data-wdx-' + key + ']');
      const r = el?.getBoundingClientRect();
      return r?.height >= 44 && [4, r.height - 4].every(y =>
        el.contains(document.elementFromPoint(r.left + r.width / 2, r.top + y)));
    }), null, {timeout:5000});
  } finally {
    await page.setViewportSize(size);
  }
  await phoneModelRetry(page, full);
  const split = url => url.origin === new URL(page.url()).origin &&
    /^\/assets3d\/wardrobe\/(lucia|jason)\.json$/.test(url.pathname);
  let release;
  const pending = new Promise(resolve => { release = resolve; });
  const provide = async route => {
    assert.equal(route.request().method(), 'GET');
    const who = new URL(route.request().url()).pathname.split('/').pop().split('.')[0];
    const items = {}, models = [];
    for (let m = 0; m < 32; m++) {
      const id = (m + 1).toString(16).padStart(8, '0');
      items[id] = {m, c:'tops', s:m % 2 ? 'shirt' : 'tshirt', fit:'own', n:'Top ' + m};
      models.push(['top-' + m, [id]]);
    }
    await pending;
    await route.fulfill({json:{format:'save-garage-wardrobe/1', who, items, models}});
  };
  await page.route(split, provide);
  try {
    await retry.press('Enter');
    await full.locator('[data-wdx-reload][aria-disabled=true]').waitFor({timeout:3000});
    release();
    await full.locator('[data-wdx-try]').first().waitFor({timeout:5000});
    const search = full.locator('[data-wdx-q]');
    await focused(search);
    await search.fill('zzzz-no-such-piece');
    await search.press('Escape');
    // Let the pending search debounce expire. A stale query would
    // replace the grid with "Nothing matches" on the next resize.
    await page.waitForTimeout(180);
    assert.equal(await search.inputValue(), '');
    assert(await full.locator('[data-wdx-try]').first().isVisible());
    for (const [width, height] of [[390,844],[320,488]]) {
      await page.setViewportSize({width,height});
      const fold = full.locator('[data-wdx-fold]');
      await actionable(full.locator('[data-wdx-retry]'));
      await page.waitForFunction(()=>[...document.querySelectorAll('.wdx-br .wdx-tile-pic')].some(pic=>{
        const r = pic.getBoundingClientRect();
        return r.height && pic.contains(document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2));
      }), null, {timeout:5000});
      if (height < 500) await fold.press('Enter');
      const cats = full.locator('[data-wdx-cat-select]');
      await cats.waitFor({state:'visible'});
      assert.deepEqual(await cats.locator('option').evaluateAll(options=>options.map(o=>o.value)),
        await full.locator('[data-wdx-cat]').evaluateAll(items=>items.map(b=>b.dataset.wdxCat)));
      await cats.selectOption('tops');
      assert.equal(await full.locator('[data-wdx-cat=tops]').getAttribute('aria-pressed'),'true');
      const kinds = full.locator('[data-wdx-sub-select]');
      await kinds.selectOption('shirt');
      assert.equal(await full.locator('[data-wdx-sub=shirt]').getAttribute('aria-pressed'),'true');
      await full.locator('[data-wdx-view=list]').press('Enter');
      if (height < 500) {
        await page.keyboard.press('Escape');
        await focused(fold);
      }
      const tile = full.locator('[data-wdx-try][tabindex="0"]');
      await tile.press('Control+End');
      await page.waitForFunction(()=>{
        const current = document.activeElement, r = current.getBoundingClientRect();
        return current.matches('[data-wdx-try]') && current.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2));
      },null,{timeout:3000});
      await tile.press('Control+Home');
      if (height < 500) await fold.press('Enter');
      await cats.selectOption('all');
      await full.locator('[data-wdx-view=grid]').press('Enter');
      if (height < 500) await page.keyboard.press('Escape');
    }
  } finally {
    release();
    await page.unroute(split, provide);
    await page.setViewportSize(size);
  }
}

// Browse has its own scrolling category list. Rebuilding the filter counts
// must preserve focus and keep the active choice clear of the Done row.
async function browseFilters(page) {
  const size = page.viewportSize();
  const press = async selector => {
    await page.locator(selector).focus();
    await page.keyboard.press('Enter');
  };
  const exposed = selector => page.waitForFunction(selector => {
    const item = document.querySelector(selector);
    if (!item) return false;
    const r = item.getBoundingClientRect();
    return r.height && [r.y + 2, r.bottom - 2].every(y =>
      item.contains(document.elementFromPoint(r.x + r.width / 2, y)));
  }, selector, {timeout:3000});
  try {
    await page.setViewportSize({width:800, height:600});
    await press('[data-wdx-drawer-toggle]');
    await exposed('[data-wdx-q]:focus');
    await press('[data-wdx-filters-b]');
    await press('[data-wdx-fam=black]');
    await exposed('[data-wdx-fam=black][aria-pressed=true]:focus');
    await press('[data-wdx-flag=owned]');
    await exposed('[data-wdx-flag=owned][aria-pressed=true]:focus');
    await press('[data-wdx-clear]');
    await exposed('[data-wdx-fdone]:focus');
    await page.keyboard.press('Enter');
    await exposed('[data-wdx-filters-b][aria-expanded=false]:focus');
    await page.keyboard.press('Escape');
    await exposed('[data-wdx-drawer-toggle][aria-expanded=false]:focus');
  } finally {
    await page.setViewportSize(size);
  }
}

async function withVehicleModel(start, browser, base) {
  let release, model, variant, failImage;
  const held = new Promise(resolve => { release = resolve; });
  const imageHeld = new Promise(resolve => { failImage = resolve; });
  const assets = new URL('/standout-test/', base);
  const {page, enter, finish} = await start(browser, base, true, false, async pg => {
    await pg.route(new URL('/api/models3d', base).href, async route => {
      await held;
      await route.fulfill({json:{assets:{base:assets.href}}});
    });
    await pg.route(new URL('manifest.json', assets).href, route =>
      route.fulfill({json:{format:'save-garage-web3d/1', vehicles:{[model]:{file:'preview.glb'}}}}));
    await pg.route(new URL('thumbs/manifest.json', assets).href, route => route.fulfill({json:{}}));
    await pg.route(new URL('carpics/manifest.json', assets).href, route =>
      route.fulfill({json:{format:'save-garage-carpics/1', set:'v1', standouts:{[variant]:model+'/s00000001'}}}));
    await pg.route(new URL('carpics/v1/', assets).href + '**', async route => {
      await imageHeld;
      await route.abort();
    });
  });
  try {
    await page.evaluate(() => sessionStorage.setItem('mm-hq-ask', '0'));
    await enter('garage');
    await page.locator('#z-ga-tab-special').press('Enter');
    const stage = page.locator('#ga-stage');
    variant = await stage.locator('#ga-standout-cards [data-ga-standout-card]:has(img[src^="art/vehicles/"])')
      .first().getAttribute('data-ga-standout-card');
    const card = stage.locator('[data-ga-standout-card="' + variant + '"]');
    const source = card.locator('[data-ga-photo]');
    assert.equal(await source.textContent(), 'Base model photo');
    model = variant.split(':')[0];
    assert.match(model, /^[0-9a-f]{8}$/);
    const preview = card.locator('[data-act=m3d]');
    assert.equal(await preview.count(), 0);
    await delayedCatalogue(stage, release);
    assert.equal(await preview.getAttribute('data-key'), model, 'A real catalogue update enables the 3D preview');
    assert.equal(await source.textContent(), '3D preview');
    const image = card.locator('[data-act=art-preview]');
    await image.focus();
    failImage();
    await card.locator('img[src^="art/vehicles/"]').waitFor();
    await focused(image);
    assert.equal(await source.textContent(), 'Base model photo', 'Caption follows the fallback image');
    await finish();
  } finally {
    release();
    failImage();
    if (!page.isClosed()) await page.context().close();
  }
}

module.exports = async function subtabs(start, browser, base) {
  const results = {};
  for (const design of ['Default', 'Zema']) {
    const zema = design === 'Zema';
    let release;
    const held = new Promise(resolve => { release = resolve; });
    const {page, enter, finish} = await start(browser, base, zema, false, async pg => {
      await pg.route(url => url.origin === base.origin && url.pathname === '/api/models3d', async route => {
        if (route.request().method() !== 'GET') return route.fallback();
        await held;
        await route.fulfill({json:{assets:null}});
      });
    });
    try {
      assert.equal(await page.getAttribute('html', 'data-design'), zema ? 'zema' : null);
      // The example supplies in-memory storage. Skip the optional model
      // import offer, never a confirmation related to editing or saving.
      await page.evaluate(() => sessionStorage.setItem('mm-hq-ask', '0'));
      const visited = results[design] = {};
      for (const section of Object.keys(routes)) {
        await enter(section);
        visited[section] = await walk(page, section, zema, release);
      }
      await phoneEditor(page, zema);
      await finish();
    } catch (error) {
      release();
      await page.context().close();
      throw new Error(design + ' subtabs: ' + error.message, {cause: error});
    }
  }
  assert.deepEqual(results.Zema, results.Default);
  await withVehicleModel(start, browser, base);
  return results;
};

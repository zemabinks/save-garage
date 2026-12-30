// Save Garage fork. GPL v3 with the additional terms in NOTICE.
// Exercise the same vehicle actions with and without local preview artwork.
'use strict';
const assert = require('node:assert/strict');

module.exports = async function checkVehicles(page) {
  const sub = key => page.locator('.z-tab[data-z-sub="' + key + '"]');
  const view = key => page.locator('#ga-stage [data-act="ga-view"][data-value="' + key + '"]');
  const previous = page.viewportSize();
  async function shortPhone(check) {
    const root = page.locator('html'), size = await root.getAttribute('data-text-size');
    const screen = page.viewportSize();
    try {
      await page.setViewportSize({width:320, height:488});
      await root.evaluate(el => el.dataset.textSize = '200');
      await check();
    } finally {
      await root.evaluate((el, old) => {
        if (old == null) el.removeAttribute('data-text-size');
        else el.dataset.textSize = old;
      }, size);
      await page.setViewportSize(screen);
    }
  }
  const reduced = await page.evaluate(() => matchMedia('(prefers-reduced-motion: reduce)').matches);
  assert.equal(await page.locator('.z-stage .z-vehicle').evaluate(el => getComputedStyle(el).mixBlendMode),
    'normal', 'The pink fallback must not tint the vehicle paint');
  const stagePhoto = page.locator('.z-stage .z-vehicle img');
  const selectedPhoto = page.locator('#panel[data-z-narrow] .ga3-car:not([data-z-off]) .ga-vcard-pic img').first();
  if (await stagePhoto.count()) {
    await shortPhone(async () => {
      await selectedPhoto.waitFor({state:'visible'});
      assert.equal(await stagePhoto.count(), 0, 'No duplicate vehicle underneath the phone controls');
      assert(await selectedPhoto.evaluate(el => el.clientWidth > el.closest('.ga-vcard-media').clientWidth * .9));
    });
    await stagePhoto.waitFor({state:'attached'});
    assert(!await selectedPhoto.isVisible(), 'The wide stage replaces the inline photo on resize');
  }
  // Sample the frame that handles the trusted key, independent of how fast
  // Playwright gets its next turn on a busy test worker.
  await page.evaluate(() => {
    window.zemaArrival = new Promise(resolve => {
      document.addEventListener('keydown', () => requestAnimationFrame(() => {
        const effects = document.querySelector('.z-heading').getAnimations().filter(a => a.id === 'z-arrive');
        resolve(effects.map(a => a.effect.getTiming().duration));
      }), {once: true, capture: true});
    });
  });
  await sub('add').press('Enter');
  await view('grid').waitFor();
  const durations = await page.evaluate(async () => {
    const result = await window.zemaArrival;
    delete window.zemaArrival;
    return result;
  });
  if (reduced) assert.deepEqual(durations, [], 'Reduce Motion must suppress the entrance');
  else assert(durations.length === 1 && durations[0] <= 200, 'A change of menu gets one short entrance');
  const list = await view('list').getAttribute('aria-pressed') === 'true';
  if (list) await view('grid').click();
  const tile = page.locator('#ga-models .ga-grid > .ga-card').first();
  await tile.waitFor();
  const search = page.locator('#ga-q');
  const jump = page.locator('.z-head .z-vehicle-search');
  for (const size of [{width: 1440, height: 900}, {width: 740, height: 550}, {width: 360, height: 600}]) {
    await page.setViewportSize(size);
    await page.mouse.move(1, 1);
    if (size.width === 1440) {
      const guide = page.locator('.z-head .z-guide');
      const steps = page.locator('#ga-stage > .ga3-lead');
      const help = page.locator('.ga-add > .section-head > p').first();
      await page.evaluate(() => window.scrollTo({top: 0, behavior: 'instant'}));
      assert(await jump.isVisible() && await guide.isVisible());
      assert(!await steps.isVisible() && !await help.isVisible());
      assert(await page.locator('.ga-add > .section-head .risk').isVisible());
      assert(await tile.evaluate(el => el.getBoundingClientRect().top <
        document.querySelector('.z-foot').getBoundingClientRect().top), 'First vehicles are in view on entry');
      await guide.press('Enter');
      assert(await steps.isVisible() && await help.isVisible());
      await view('list').press('Enter');
      assert.equal(await guide.getAttribute('aria-expanded'), 'true');
      await view('grid').press('Enter');
      await guide.press('Enter');
      assert(!await steps.isVisible() && !await help.isVisible());
      await jump.press('Enter');
      assert(await search.evaluate(el => document.activeElement === el));
    }
    if (size.width === 360) {
      await sub('add').focus();
      await page.evaluate(() => window.scrollTo({top: 0, behavior: 'instant'}));
      assert(await jump.isVisible(), 'Vehicle search is reachable above the compact introduction');
      const location = await jump.boundingBox();
      assert(location.y >= 0 && location.y + location.height < size.height, 'Shortcut starts in view');
      await jump.press('Enter');
      assert(await search.evaluate(el => document.activeElement === el && el.getBoundingClientRect().top >= 0
        && el.getBoundingClientRect().bottom < innerHeight / 2), 'Jump to the live vehicle filter with room for results');
    }
    await tile.scrollIntoViewIfNeeded();
    const visible = await sub('add').evaluate(async el => {
      await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
      const strip = el.parentElement.getBoundingClientRect(), selected = el.getBoundingClientRect();
      return selected.left >= strip.left - 1 && selected.right <= strip.right + 1;
    });
    assert(visible, 'The selected tab stays in its strip at ' + size.width + 'px');
    const result = await tile.evaluate(el => {
      const media = el.querySelector('.ga-card-media').getBoundingClientRect();
      const name = el.querySelector('.nm').getBoundingClientRect();
      const add = el.querySelector('.ga-card-foot .btn:last-child');
      const actions = [...el.querySelectorAll('.ga-card-foot button')].map(b => b.getBoundingClientRect()).filter(b => b.width);
      return {
        fullWidth: media.width >= el.clientWidth - 3,
        caption: name.top < media.bottom && name.bottom <= actions[0]?.top + 1,
        unboxed: getComputedStyle(add).backgroundColor === 'rgba(0, 0, 0, 0)',
        fits: el.scrollWidth <= el.clientWidth + 1 && document.documentElement.scrollWidth <= innerWidth + 1,
        operable: actions.length >= 2 && actions.every(b => b.width >= 32 && b.height >= 32)
      };
    });
    assert.deepEqual(result, {fullWidth:true, caption:true, unboxed:true, fits:true, operable:true}, 'Vehicle strip at ' + size.width + 'px');
  }
  // The navigation action and the back of a jacket use different words.
  // Switch in place so the existing footer and the live catalogue both update.
  const language = await page.locator('html').getAttribute('lang') || 'en';
  try {
    await page.evaluate(() => window.SGI18N.setLang('de', false));
    assert.equal(await page.locator('.z-foot .z-back span').textContent(), 'Zurück');
    const count = await page.locator('#ga-models .ga-count').textContent();
    assert.match(count, /Fahrzeug/);
    assert.doesNotMatch(count, /showing|vehicles/i);
  } finally {
    await page.evaluate(code => window.SGI18N.setLang(code, false), language);
  }
  await page.setViewportSize(previous);
  const preview = page.locator('#ga-models .ga-card .pic-btn').first();
  if (await preview.count()) {
    await shortPhone(async () => {
      await preview.press('Enter');
      const dialog = page.locator('dialog.lightbox[open]');
      await dialog.waitFor();
      const visible = await dialog.evaluate(async el => {
        const img = el.querySelector('img');
        await img.decode();
        await Promise.all(el.getAnimations().map(anim => anim.finished));
        const box = el.getBoundingClientRect(), art = img.getBoundingClientRect();
        const close = el.querySelector('[data-act="lightbox-close"]'), b = close.getBoundingClientRect();
        return document.activeElement === close && b.top >= box.top - 1 && b.bottom <= box.bottom + 1 &&
          art.height >= 96 && art.top >= box.top - 1 && art.bottom <= box.bottom + 1 &&
          el.scrollWidth <= el.clientWidth + 1;
      });
      assert(visible, 'Show the photo and focused Close button together on a short phone at 200% text');
      await page.keyboard.press('Escape');
      await page.waitForSelector('#ga-models .pic-btn:focus');
    });
  }
  await view('list').press('Enter');
  await page.waitForSelector('#ga-models .ga-list .ga-mrow');
  if (!list) await view('grid').press('Enter');
  await sub('special').press('Enter');
  assert.equal(await jump.getAttribute('aria-controls'), 'ga-standout-query',
    'Vehicle search must follow the active catalogue');
  const sections = page.locator('#ga-stage > :is(.ga-eds, .ga-standouts, .ga-specials)');
  const links = page.locator('.z-garage-index a');
  const count = await sections.count();
  assert(count >= 2, 'The example has multiple kinds of special vehicle');
  assert.equal(await links.count(), count, 'One shortcut per available section');
  await page.setViewportSize({width: 390, height: 744});
  for (const index of [count - 1, 0]) {
    await links.nth(index).press('Enter');
    await page.waitForFunction(i =>
      document.querySelectorAll('.z-garage-index a')[i]?.getAttribute('aria-current') === 'location', index);
    const reached = await sections.nth(index).evaluate(async el => {
      await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
      const heading = el.querySelector('h3').getBoundingClientRect();
      const nav = document.querySelector('.z-garage-index').getBoundingClientRect();
      return document.activeElement === el && heading.top >= nav.bottom - 1 &&
        heading.bottom < innerHeight && document.documentElement.scrollWidth <= innerWidth + 1;
    });
    assert(reached, 'Jump to the visible heading and move keyboard focus with it');
  }
  const delivered = page.locator('.ga-eds [data-act="ga-ed"][data-value="donor"]:enabled').first();
  if (await delivered.count() && !await page.locator('#pending').isVisible()) {
    await page.setViewportSize({width:1440, height:900});
    await delivered.press('Enter');
    const fold = page.locator('#pending .pending-fold');
    if (await fold.count()) {
      assert.equal(await fold.getAttribute('aria-expanded'), 'true');
      await shortPhone(async () => {
        await page.locator('#pending > .pending-fold[aria-expanded="false"]').waitFor();
        assert(await page.locator('.z-foot').evaluate(el => el.getBoundingClientRect().top >= innerHeight / 2),
          'A resized draft leaves space to edit');
        await fold.press('Enter');
        await page.keyboard.press('Tab');
        await page.setViewportSize({width:326, height:440});
        await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
        assert.equal(await fold.getAttribute('aria-expanded'), 'true');
        assert(await page.locator('#pending [data-act="review"]:focus').count(), 'Keep focus inside an expanded draft');
      });
    }
    await page.locator('.ga-eds [data-act="ga-ed-undo"]').press('Enter');
    await page.locator('#pending').waitFor({state:'hidden'});
    await page.setViewportSize({width:390, height:744});
  }
  await shortPhone(async () => {
    if (!await delivered.count()) return;
    const model = await delivered.getAttribute('data-id');
    await delivered.press('Enter');
    const undo = page.locator('.ga-eds [data-act="ga-ed-undo"]:focus');
    await undo.waitFor();
    const visible = await undo.evaluate(async el => {
      await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(() => requestAnimationFrame(resolve))));
      const b = el.getBoundingClientRect();
      return document.documentElement.scrollWidth <= innerWidth + 1 &&
        [b.top + 3, b.bottom - 3].every(y => el.contains(document.elementFromPoint(b.x + b.width / 2, y)));
    });
    const folded = page.locator('#pending > .pending-fold');
    if (await folded.count()) {
      await folded.focus();
      assert(await folded.evaluate(el => el.offsetHeight <= 100 && parseFloat(getComputedStyle(el).outlineOffset) < 0),
        'The folded draft should leave room for editing with its focus ring inside the window');
    }
    const plate = page.locator('.ga-eds .is-new input[data-exact]').first();
    await plate.fill('ABC 123 ');
    await page.waitForFunction(() => {
      const el = document.activeElement;
      const error = document.getElementById(el.getAttribute('aria-describedby')?.split(' ').pop());
      const edge = document.querySelector('.z-foot').getBoundingClientRect().top;
      return el.getAttribute('aria-invalid') === 'true' && error && !error.hidden &&
        error.getBoundingClientRect().top + 24 <= edge && el.getBoundingClientRect().top >= 0;
    });
    await plate.fill('AB 12C3D');
    assert.equal(await plate.getAttribute('aria-invalid'), 'false');
    await page.locator('.ga-eds [data-act="ga-ed-undo"]').press('Enter');
    assert.equal(await page.locator('.ga-eds [data-act="ga-ed"]:focus').getAttribute('data-id'), model);
    assert(visible, 'Keep the focused Undo above the pending bar and fit the plate fields');
  });
  // A search covers all five lists. Clearing it should reveal the same
  // previews, including their disabled state and any picked configurations.
  const standoutQuery = page.locator('#ga-standout-query');
  await jump.press('Enter');
  assert(await standoutQuery.evaluate(el => document.activeElement === el));
  const choices = page.locator('.z-standout-nav .z-standout-go:not([hidden])');
  const groups = await page.locator('#ga-standouts .ga-looks:not([hidden])').count();
  assert.equal(await choices.count(), groups);
  if (groups) {
    await page.locator('.z-standout-nav summary').press('Enter');
    const last = choices.last(), id = await last.getAttribute('aria-controls');
    await last.press('Enter');
    await page.waitForFunction(id => {
      const el = document.getElementById(id).querySelector('h3');
      const box = el.getBoundingClientRect();
      return el === document.activeElement && box.top >= document.querySelector('.z-garage-index').getBoundingClientRect().bottom &&
        box.bottom <= document.querySelector('.z-foot').getBoundingClientRect().top;
    }, id);
    await jump.press('Enter');
  }
  const cards = page.locator('#ga-standouts [data-ga-standout-card]');
  const original = await page.evaluateHandle(() => [...document.querySelectorAll('#ga-standouts [data-ga-standout-card]')]);
  const total = await cards.count();
  assert(total > 0);
  const name = await cards.first().locator('.nm').innerText();
  await standoutQuery.fill('zzzz-no-such-standout-123');
  await page.waitForFunction(() => !document.querySelector('.z-standout-go:not([hidden])'));
  assert.equal(await page.locator('#ga-standout-cards .empty').isVisible(), true);
  assert.equal(await page.locator('#ga-standouts [data-ga-standout-card]:visible').count(), 0);
  await standoutQuery.fill(name);
  assert.equal(await cards.first().isVisible(), true);
  // Visit a large group, then narrow the results from the search above it.
  // The offscreen list must release the space used by the unfiltered cars.
  const largest = await page.evaluateHandle(() => [...document.querySelectorAll('#ga-standouts .so-grid')]
    .sort((a, b) => b.childElementCount - a.childElementCount)[0]);
  await standoutQuery.fill('');
  const sample = await largest.evaluate(async grid => {
    grid.scrollIntoView({block:'start'});
    await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
    return grid.querySelector('.nm').textContent.trim();
  });
  await jump.press('Enter');
  await standoutQuery.fill(sample);
  await page.waitForFunction(grid => {
    const n = grid.querySelectorAll(':scope > :not([hidden])').length;
    return n > 0 && n < grid.childElementCount && grid.offsetHeight < n * 54 * parseFloat(getComputedStyle(document.documentElement).fontSize);
  }, largest);
  await largest.dispose();
  await standoutQuery.fill('');
  await page.waitForFunction(n => document.querySelectorAll('.z-standout-go:not([hidden])').length === n, groups);
  assert.equal(await page.locator('#ga-standouts [data-ga-standout-card]:visible').count(), total);
  assert(await original.evaluate(nodes => nodes.every(node => node.isConnected)),
    'Filtering retains the vehicle previews');
  await original.dispose();
  assert(await standoutQuery.evaluate(el => document.activeElement === el));
  await sub('props').press('Enter');
  const filters = page.locator('.ga-props [data-act="ga-pfilter"]');
  for (const filter of ['available', 'owned', 'all']) {
    const option = filters.and(page.locator('[data-filter="' + filter + '"]'));
    await option.press('Enter');
    assert(await option.evaluate(el => el.getAttribute('aria-pressed') === 'true' && document.activeElement === el),
      'Preserve the chosen property filter and keyboard focus after redrawing its list');
  }
  const notesFit = await page.locator('.ga-prop-card > .note').evaluateAll(notes => notes.every(note => {
    const card = note.parentElement, label = card.querySelector('label');
    const b = note.getBoundingClientRect();
    return !b.height || (label.getBoundingClientRect().bottom <= b.top + 1 &&
      b.bottom <= card.getBoundingClientRect().bottom + 1);
  }));
  assert(notesFit, 'Keep a property’s removal explanation below its checkbox and inside its own row');
  await sub('trunks').press('Enter');
  const vehicles = page.locator('.gtr-veh');
  assert(await vehicles.count() > 1, 'Exercise a vehicle other than the first in the rail');
  const second = vehicles.nth(1);
  await second.press('Enter');
  assert(await second.evaluate(el => document.activeElement === el && el.getAttribute('aria-pressed') === 'true'),
    'Keep focus on the chosen vehicle when rebuilding its trunk');
  // The example can start with no trunk. Give it space for the slot checks below.
  const size = page.locator('.gtr-sz[data-size="4"]');
  await size.press('Enter');
  assert(await size.evaluate(el => document.activeElement === el && el.getAttribute('aria-pressed') === 'true'),
    'Keep the selected size focused instead of returning to None');
  assert.equal(await page.locator('.gtr-slot').count(), 4);
  assert(await page.locator('.gtr-slot.is-empty').count(), 'Expected room for a preset in the example trunk');
  const preset = page.locator('.gtr-slot.is-empty').last().locator('.gtr-pre').first();
  const slot = await preset.getAttribute('data-slot');
  await preset.press('Enter');
  const row = page.locator('.gtr-slot').nth(Number(slot));
  assert(await row.locator('.gtr-slot-n:focus').count(), 'Keep the updated slot in focus');
  await shortPhone(async () => {
    const value = row.locator('[data-ga-tr-cval]').first();
    assert(await value.evaluate(el => el.scrollWidth <= el.clientWidth + 1),
      'Display the full amount at twice the normal text size');
    await row.locator('[data-act="ga-tr-addc"]').press('Enter');
    const remove = row.locator('[data-act="ga-tr-rmc"]');
    assert.equal(await remove.count(), 2);
    await remove.first().press('Enter');
    await page.keyboard.press('Enter');
    assert.equal(await remove.count(), 1, 'A repeated Enter must not delete the next item');
    assert(await row.locator('.gtr-slot-n:focus').count());
    assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1));
  });
  await row.locator('[data-act="ga-tr-rmslot"]').press('Enter');
  assert(await row.locator('.gtr-slot-n:focus').count(), 'Keep the cleared slot in focus');
  const reset = page.locator('[data-act="ga-tr-reset"]');
  if (await reset.isVisible()) await reset.press('Enter');
  await page.setViewportSize(previous);
  await sub('mine').press('Enter');
  await page.waitForSelector('#ga-stage[aria-labelledby="ga-tab-mine"]', {state:'attached'});
  assert.equal(await links.count(), 0, 'Shortcuts leave with the catalogue');
  assert.equal(await page.locator('.z-standout-nav').count(), 0);
  const customize = page.locator('#ga-mine-body .ga3-car:visible [data-act="ga-customize"]').first();
  if (await customize.isVisible()) {
    await customize.press('Enter');
    const plate = page.locator('.ga-mod-panel:visible input[data-ga-plate][data-half=l]').first();
    if (await plate.isVisible() && await plate.isEnabled()) {
      const key = await plate.getAttribute('data-ga-plate');
      await plate.fill('X7');
      await page.locator('#ga-plate-reset-' + key).press('Enter');
      assert(await plate.evaluate(el => el === document.activeElement), 'Reset keeps this plate focused');
      await shortPhone(async () => {
        const editor = page.locator('#ga-mine-body .ga-mod-panel:visible').first();
        await editor.locator('input[data-exact]').first().waitFor({state:'visible'});
        assert(await editor.evaluate(el => {
          const fits = node => node.scrollWidth <= node.clientWidth + 3;
          return fits(el) && [...el.querySelectorAll('.ga-plate-x, .vs-r')].every(fits) &&
            [...el.querySelectorAll('.vs-bar')].every(bar => bar.offsetWidth > 100);
        }), 'The performance bars and eight-position plate fit at 200% text');
      });
    }
    if (await customize.getAttribute('aria-expanded') === 'true') await customize.press('Enter');
  }
  await shortPhone(async () => {
    const free = page.locator('#ga-mine-body .ga3-free-btn:enabled').first();
    if (!await free.count()) return;
    const group = await free.evaluate(el => el.closest('.ga3-frees').firstElementChild.id);
    const picker = page.locator('.z-compact');
    await picker.selectOption('free-' + group);
    await free.focus();
    assert(await free.locator('.ga3-free-t').evaluate(el =>
      el.offsetWidth >= 82 && el.offsetHeight < 130), 'Free spot label fits at 200% text');
    const spot = await free.evaluate(el => el.closest('li').id);
    await free.press('Enter');
    await page.waitForSelector('#ga-target');
    await page.locator('#ga-models [data-act="ga-add"]:enabled:not([data-police])').first().press('Enter');
    await sub('mine').press('Enter');
    await picker.selectOption(spot);
    await page.locator('#' + spot + ' [data-act="ga-remove"]').press('Enter');
    const restored = page.locator('#' + spot + ' .ga3-free-btn:focus');
    assert(await restored.isVisible(), 'Undo returns to the freed parking spot');
    assert.match(await picker.inputValue(), /^free-/);
  });
};

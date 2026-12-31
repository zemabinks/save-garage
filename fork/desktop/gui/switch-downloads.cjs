// Save Garage fork. GPL v3 with the additional terms in NOTICE.
// Use the real editor with disposable example data. Never send a transfer or write a save.
'use strict';
const assert = require('node:assert/strict');

module.exports = async function switchDownloads(browser, local) {
  const page = await browser.newPage({viewport: {width: 1320, height: 805}, reducedMotion: 'reduce'});
  page.setDefaultTimeout(20000);
  const recent = '20261227-120000', previous = '20261226-120000';
  let session = recent, localFile = false, xbox = false, transfers = 0, allow = false, fixture;
  const errors = [], warnings = [], opened = [];
  page.on('pageerror', e => errors.push(e.message));
  page.on('dialog', async d => {
    warnings.push(d.message());
    if (allow || d.type() === 'beforeunload') await d.accept();
    else await d.dismiss();
  });
  const state = () => ({...fixture, editorExample: false, localEdit: localFile, session, selectionId: session,
    snapshot: localFile || xbox ? null : {date: session, older: session === previous},
    xboxCloud: xbox ? {supported: true, connected: true, editorActive: true, keys: true, batch: 'Example',
      identity: {gamertag: 'Example'}, saves: []} : fixture.xboxCloud,
    xboxCloudSession: xbox,
    job: transfers && !xbox ? {...fixture.job, id: transfers, kind: 'download', status: 'done'} : fixture.job,
    draftSession: session, console: {name: 'Example', host: '127.0.0.1'}, paired: true,
    platform: localFile ? {source: 'ps5', kind: 'download'} : null});
  await page.addInitScript(() => {
    localStorage.setItem('save-garage-design', 'zema');
    localStorage.setItem('sg-car-models-offered', '1');
  });
  await page.route('**/*', async route => {
    const req = route.request(), url = new URL(req.url()), path = url.pathname;
    if (url.origin !== local.origin) return route.abort();
    if (!path.startsWith('/api/')) return req.method() === 'GET' ? route.continue() : route.abort();
    if (path === '/api/state' && req.method() === 'GET') {
      const response = await route.fetch({url: local.origin + '/api/editor-example/state'});
      fixture = await response.json();
      if (!fixture.editorExample || fixture.privatePreview) return route.abort();
      return route.fulfill({response, json: state()});
    }
    if (path === '/api/local-history') return route.fulfill({json: {sessions: [recent, previous]}});
    if (path === '/api/local-library') return route.fulfill({json: {files: [], history: {}}});
    if (path === '/api/open-history') {
      session = req.postDataJSON().session;
      opened.push(session);
      return route.fulfill({json: state()});
    }
    if (path === '/api/xbox-cloud/backups') return route.fulfill({json: {list: []}});
    if (path === '/api/xbox-cloud/download') errors.push('Unexpected Xbox transfer');
    if (path === '/api/download') { transfers++; session = recent; }
    if (path === '/api/local-file') return route.fulfill({body: 'synthetic'});
    if (path === '/api/local-close') {
      localFile = false;
      return route.fulfill({json: state()});
    }
    if (req.method() === 'GET' && /^\/api\/(drafts|slot|stats|items|garage|world|completion|outfit-editor)$/.test(path))
      return route.continue({url: local.origin + '/api/editor-example/' + path.slice(5) + url.search});
    if (req.method() === 'GET' && path.includes('catalog')) return route.continue();
    return route.fulfill({json: {}});
  });
  const download = page.locator('.z-foot .z-download');
  const history = page.locator('.z-foot .z-other-save');
  const money = page.locator('.mx-primary input[data-edit="money"]');
  const home = () => page.locator('.z-deck').waitFor();
  const editMoney = async () => {
    await page.locator('#z-home-garage').focus();
    await page.keyboard.press('ArrowRight');
    await page.keyboard.press('ArrowRight');
    await page.keyboard.press('Enter');
    await money.waitFor();
    const draft = String(Number(await money.inputValue()) + 723);
    await money.fill(draft);
    await page.waitForSelector('#pending:not([hidden])');
    return draft;
  };
  try {
    await page.goto(local.href, {waitUntil: 'domcontentloaded'});
    await home();
    assert(await download.isVisible(), 'Download must be visible without opening Menu');
    assert(await history.isVisible(), 'Existing downloads must be visible without scrolling');
    for (const width of [1320, 390, 320]) {
      await page.setViewportSize({width, height: 805});
      await page.waitForFunction(() => [...document.querySelectorAll('.z-foot button')].every(b => {
        const r = b.getBoundingClientRect();
        return !r.width || (r.left >= -1 && r.right <= innerWidth + 1 && r.bottom <= innerHeight + 1 &&
          b.contains(document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2)));
      }));
    }
    // At 200% text a third shortcut row covered nearly half of a short
    // phone. Keep the full action name for speech and screen readers.
    await page.setViewportSize({width: 320, height: 488});
    const scale = await page.evaluate(() => {
      const old = document.documentElement.dataset.textSize;
      document.documentElement.dataset.textSize = '200';
      return old;
    });
    await page.waitForFunction(() => document.documentElement.hasAttribute('data-z-narrow'));
    assert.equal(await history.getAttribute('aria-label'), 'Open another save');
    assert.equal((await history.innerText()).toLowerCase(), 'open');
    assert(await page.locator('.z-foot').evaluate(el => el.offsetHeight <= innerHeight / 4));
    await page.evaluate(old => {
      if (old == null) delete document.documentElement.dataset.textSize;
      else document.documentElement.dataset.textSize = old;
    }, scale);
    await page.setViewportSize({width: 1320, height: 805});
    await page.waitForFunction(() => !document.documentElement.hasAttribute('data-z-narrow'));
    assert.equal((await history.innerText()).toLowerCase(), 'open another save');
    await history.press('Enter');
    await page.locator('[data-keep="dlEarlier"] > summary').click();
    const older = page.locator('[data-act="choose-backup"][data-id="' + previous + '"]');
    await older.click();
    assert.deepEqual(opened, []);
    assert.match(warnings.at(-1), /Sending it replaces/);
    allow = true;
    await older.click();
    await page.waitForFunction(() => scrollY < 10);
    assert.deepEqual(opened, [previous]);
    assert.equal(transfers, 0);
    await download.click();
    const start = page.locator('[data-act="download"]');
    await start.waitFor();
    assert.equal(transfers, 0, 'Navigation must never start a transfer');
    await start.click();
    await home();
    assert.equal(transfers, 1);
    const draft = await editMoney();
    allow = false;
    await download.press('Enter');
    await start.click();
    assert.match(warnings.at(-1), /haven’t saved/);
    assert.equal(transfers, 1);
    await page.locator('#route [data-view="edit"]').click();
    assert.equal(await money.inputValue(), draft);
    await page.locator('.z-back').click();
    await history.click();
    assert(await page.locator('[data-act="choose-backup"][data-id="' + recent + '"]').isDisabled());
    await older.click();
    assert.match(warnings.at(-1), /Sending it replaces/);
    assert.equal(opened.length, 1);
    assert.equal(transfers, 1);
    // Standalone saves must use the original close flow before the PS5 can switch sessions.
    localFile = true;
    await page.reload({waitUntil: 'domcontentloaded'});
    await home();
    const blocked = page.locator('#route .step[data-view="download"]');
    assert.equal(await blocked.getAttribute('aria-disabled'), 'true');
    assert(await blocked.getAttribute('title'), 'A blocked PS5 step still explains why in Menu');
    assert(!await download.isVisible());
    assert(!await history.isVisible());
    const close = page.locator('.z-foot .z-close-file');
    await close.waitFor();
    await close.click();
    await download.waitFor();
    assert(!localFile);
    await download.click();
    await start.waitFor();
    assert.equal(transfers, 1);

    // Xbox navigates to its own Download step and keeps its backup actions.
    xbox = true;
    await page.evaluate(() => localStorage.setItem('save-garage-platform', 'xbox'));
    await page.reload({waitUntil: 'domcontentloaded'});
    await page.locator('#route [data-xbox-go="edit"]').click();
    await home();
    const xboxDraft = await editMoney();
    await download.click();
    const xboxStart = page.locator('[data-sgxb-screen="download"] [data-xbox-action="download"]');
    await xboxStart.click();
    assert.match(warnings.at(-1), /haven’t saved/);
    await page.locator('#route [data-xbox-go="edit"]').click();
    assert.equal(await money.inputValue(), xboxDraft);
    assert.equal(transfers, 1);
    assert.deepEqual(errors, []);
  } finally {
    // A final state poll can still be reading the example when the checks
    // complete. Let its route finish before closing the response's context.
    await page.unrouteAll({behavior:'wait'});
    await page.close();
  }
};

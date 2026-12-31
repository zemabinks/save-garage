// Save Garage fork. GPL v3 with the additional terms in NOTICE.
// Exercise the ordinary start page in disposable profiles, including the first
// return from Preview. Do not write a save, start a transfer or install models.
'use strict';
const assert = require('node:assert/strict');

module.exports = async function firstDesign(browser, base) {
  const cases = ['preview', 'new', 'returning', 'dismiss'];
  for (const profile of cases) {
    const page = await browser.newPage({viewport: {width: 1280, height: 760}, reducedMotion: 'reduce', locale: 'en-US'});
    const errors = [], writes = [];
    page.setDefaultTimeout(25000);
    page.on('pageerror', e => errors.push(e.message));
    page.on('console', e => {
      if (e.type() === 'error' && /^(State|Drawing) /.test(e.text())) errors.push(e.text());
    });
    const mode = () => page.getAttribute('html', 'data-design');
    const saved = () => page.evaluate(() => localStorage.getItem('save-garage-design'));
    const welcome = page.locator('#z-welcome');
    const enter = page.locator('[data-editor-preview]');
    await page.addInitScript(previous => {
      if (previous && !localStorage.getItem('save-garage-support')) {
        localStorage.setItem('save-garage-support', JSON.stringify({since: 1234}));
        localStorage.setItem('save-garage-colour-vision', 'tritanopia');
      }
      localStorage.setItem('sg-car-models-offered', '1');
    }, profile === 'returning');
    await page.route('**/*', async route => {
      const req = route.request(), url = new URL(req.url());
      if (url.origin !== base.origin) return route.abort();
      if (url.pathname === '/api/network') return route.fulfill({json: {}});
      if (req.method() !== 'GET') { writes.push(url.pathname); return route.abort(); }
      return route.continue();
    });
    try {
      await page.goto(base.href, {waitUntil:'domcontentloaded'});
      await welcome.waitFor();
      const original = profile === 'returning';
      assert.equal(await mode(), original ? null : 'zema');
      assert.equal(await saved(), original ? 'default' : 'zema');
      assert.equal(await page.locator('dialog[open]').count(), 0);
      assert.equal(await enter.count(), 1);
      if (profile === 'new') {
        // Reach both choices from the real start screen without a mouse.
        const tabTo = async id => {
          for (let n = 0; n < 32; n++) {
            if (await page.evaluate(() => document.activeElement.id) === id) return;
            await page.keyboard.press('Tab');
          }
          assert.fail('Cannot tab to ' + id);
        };
        await tabTo('cv-pill');
        await page.keyboard.press('Enter');
        await page.waitForSelector('#cv-dialog[open]');
        assert(await page.isChecked('#cv-opt-zema'));
        await page.keyboard.press('Escape');
        await page.waitForSelector('#cv-pill:focus');
        await page.locator('#mast .z-menu').press('Enter');
        await tabTo('ap-pill');
        await page.keyboard.press('Enter');
        await page.waitForSelector('#ap-dialog[open]');
        await page.keyboard.press('Escape');
        await page.waitForSelector('#ap-pill:focus');
        await page.keyboard.press('Escape');
        await page.waitForSelector('#mast .z-menu[aria-expanded="false"]');
      }
      const change = welcome.locator('.z-layout');
      assert.equal(await change.textContent(), original ? 'Use zema design' : 'Use original layout');
      // Both controls and the close button must receive clicks independently.
      for (const width of [1280, 390]) {
        await page.setViewportSize({width, height: 760});
        for (const button of await welcome.locator('button').all()) await button.click({trial:true});
        assert(await welcome.evaluate(el => el.scrollWidth <= el.clientWidth + 1));
      }
      if (profile === 'preview') {
        // WebKit can activate a button without first moving focus to it.
        await page.locator('#cv-pill').focus();
        await enter.evaluate(button => button.click());
        await page.frameLocator('.ep-frame iframe').locator('.z-deck').waitFor();
        await page.click('[data-example-close]');
        await page.locator('.ep-frame').waitFor({state:'detached'});
        assert(await enter.evaluate(button => button === document.activeElement), 'Return to the Preview button');
      } else if (profile === 'dismiss') {
        await welcome.locator('.z-dismiss').press('Enter');
      } else {
        await change.press('Enter');
      }
      await welcome.waitFor({state:'detached'});
      await page.waitForSelector('[data-editor-preview]:focus');
      const design = profile === 'new' ? null : 'zema';
      assert.equal(await mode(), design);
      if (original) assert.equal(await page.getAttribute('html','data-cv'), 'tritanopia');
      await page.reload({waitUntil:'domcontentloaded'});
      await enter.waitFor();
      assert.equal(await mode(), design);
      assert.equal(await saved(), design || 'default');
      assert.equal(await welcome.count(), 0);
      if (original) {
        await page.setViewportSize({width:1280, height:760});
        await enter.click();
        const sample = page.frameLocator('.ep-frame iframe');
        await sample.locator('.z-deck').waitFor();
        assert.equal(await sample.locator('#z-welcome').count(), 0);
        await page.click('[data-example-close]');
        await enter.waitFor();
        assert.equal(await welcome.count(), 0);
      }
      assert.deepEqual(errors, []);
      assert.deepEqual(writes, []);
    } finally { await page.close(); }
  }
};

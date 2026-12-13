// Real packaged client, using only the two localhost builds created by check-upgrade.py.
const {chromium} = require('playwright-core');
const assert = require('node:assert/strict');
const path = require('node:path');
const [url, oldVersion, newVersion, output] = process.argv.slice(2);
assert.match(url, /^http:\/\/127\.0\.0\.1:\d+$/);

(async () => {
  const options = process.env.SG_CHROMIUM ? {executablePath: process.env.SG_CHROMIUM} : {channel: 'chrome'};
  const browser = await chromium.launch({headless: true, ...options});
  try {
    const page = await browser.newPage({viewport: {width: 720, height: 760}, reducedMotion: 'reduce'});
    page.setDefaultTimeout(75000);
    const errors = [];
    page.on('pageerror', e => errors.push(e.message));
    await page.goto(url);
    const scope = page.locator('dialog[open]').filter({has: page.locator('[data-act="update-go"]')});
    const install = scope.getByRole('button', {name: 'Download and install'});
    const models = page.locator('dialog[open] [data-cm-close]');
    await install.or(models).first().waitFor();
    if (await models.isVisible()) await models.click();
    await install.waitFor();
    assert((await scope.innerText()).includes(newVersion));
    assert((await scope.innerText()).includes(oldVersion));
    assert(await scope.evaluate(el => el.scrollWidth <= el.clientWidth + 1));
    await page.screenshot({path: path.join(output, 'offer.png')});
    await scope.getByRole('button', {name: 'Later', exact: true}).click();
    await page.setViewportSize({width: 390, height: 760});
    await page.locator('#update-pill').click();
    await install.waitFor();
    assert(await scope.evaluate(el => el.scrollWidth <= el.clientWidth + 1));
    await install.focus();
    await page.keyboard.press('Enter');
    const restart = scope.getByRole('button', {name: 'Restart', exact: true});
    try {
      await restart.waitFor({timeout: 140000});
    } catch (error) {
      console.error('Download status', await scope.innerText().catch(() => 'closed'));
      await page.screenshot({path: path.join(output, 'failure.png')});
      throw error;
    }
    await page.screenshot({path: path.join(output, 'ready.png')});
    await restart.click();
    await page.waitForFunction(v => document.querySelector('#update-pill')?.textContent.includes(v), newVersion);
    await page.waitForFunction(v => [...document.scripts].some(s => s.src.includes('app.js?v=' + v)), newVersion);
    assert.deepEqual(errors, []);
    await page.screenshot({path: path.join(output, 'updated.png')});
    console.log('Keyboard install, restart and updated page verified', newVersion);
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });

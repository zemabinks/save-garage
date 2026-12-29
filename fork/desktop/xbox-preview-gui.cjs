'use strict';
// Run against the actual Connect UI with a simulated linked Xbox account. Never contact Xbox.
const {chromium} = require(require.resolve('playwright-core', {paths: [__dirname + '/gui', __dirname]}));
const assert = require('node:assert/strict');
const url = process.argv[2];
(async () => {
  const b = await chromium.launch({channel:'chrome', headless:true});
  const p = await b.newPage({viewport:{width:1366, height:800}});
  const errors = [];
  p.setDefaultTimeout(12000);
  p.on('pageerror', e => errors.push(e.message));
  p.on('console', m => { if(m.type()==='error' && m.text().startsWith('State')) errors.push(m.text()); });
  let polls = 0;
  await p.addInitScript(() => localStorage.setItem('sg-car-models-offered','1'));
  await p.route('**/*', async r => {
    const req=r.request(), u=new URL(req.url());
    if (u.origin!==url) return r.abort();
    if (u.pathname==='/api/state') {
      const response=await r.fetch(), data=await response.json();
      data.xboxCloud={supported:true,connected:true,identity:{gamertag:'Example'}};
      polls++;
      return r.fulfill({response,json:data});
    }
    if (u.pathname==='/api/network') return r.fulfill({json:{}});
    if (u.pathname.startsWith('/api/xbox-cloud/')) {
      if (u.pathname.endsWith('/backups')) return r.fulfill({json:{list:[]}});
      errors.push(u.pathname);
      return r.abort();
    }
    return r.continue();
  });
  const page = name => p.locator('[data-sgxb-screen="'+name+'"]');
  const preview=p.locator('.ep-entry');
  async function stable(step) {
    await page(step).waitFor();
    const before = polls;
    const count = await p.evaluate(() => {
      for(let i=0;i<30;i++) window.SGXboxFlow.go(window.SGXboxFlow.getStep());
      return document.querySelectorAll('.ep-entry').length;
    });
    console.log(step, 'cards after 30 refreshes', count);
    assert.equal(count,1);
    await p.waitForTimeout(2250);
    assert.ok(polls>before);
    assert.equal(await preview.count(),1);
  }
  try {
    await p.goto(url);
    await p.locator('[data-sgpm-choice="xbox"]').click();
    await stable('connect');
    await preview.locator('[data-editor-preview]').click();
    await p.locator('dialog[open] [data-example-close]').click();
    // 1.68 presents the backup warning directly above Continue.
    assert.equal(await p.locator('[data-xbox-ack]').count(), 0);
    assert.match(await page('connect').innerText(), /Keep a copy of your save before you send it back\./);
    assert(await p.locator('[data-xbox-action="next"]').isEnabled());
    await p.locator('[data-xbox-action="next"]').click();
    await stable('signin');
    await p.locator('[data-xbox-go="download"]:enabled').first().click();
    await stable('download');
    await p.locator('[data-xbox-go="operations"]:enabled').first().click();
    await page('operations').waitFor();
    assert.equal(await preview.count(),0);
    await p.locator('[data-xbox-go="connect"]').first().click();
    await page('connect').waitFor();
    assert.equal(await preview.count(),1);
    await p.locator('[data-xbox-go="platform"]').first().click();
    await p.locator('[data-sgpm-choice="playstation"]').click();
    await p.locator('[data-act="discover"]').waitFor();
    assert.equal(await preview.count(),1);
    // On an upgrade the remembered platform can bypass the console chooser.
    await p.evaluate(() => {
      localStorage.setItem('save-garage-platform','xbox');
      localStorage.removeItem('save-garage-design');
    });
    await p.reload();
    await page('connect').waitFor();
    await p.locator('#z-welcome .z-layout').click();
    assert.equal(await p.getAttribute('html','data-design'),'zema');
    assert.equal(await p.locator('#z-welcome').count(),0);
    await p.reload();
    await page('connect').waitFor();
    assert.equal(await p.getAttribute('html','data-design'),'zema');
    assert.equal(await p.locator('#z-welcome').count(),0);
    assert.deepEqual(errors,[]);
    console.log('Xbox preview regression passed. Continue, preview, navigation and PS5 switch work.');
  } finally { await b.close(); }
})().catch(e=>{ console.error(e); process.exitCode=1; });

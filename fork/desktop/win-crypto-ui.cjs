// Compare the native WebView2 session and an independent Chrome session.
const {chromium} = require(require.resolve('playwright-core', {paths: [__dirname + '/gui']}));
const fs = require('node:fs');
const [mode, port, debug, source, digest] = process.argv.slice(2);
const sleep = n => new Promise(resolve => setTimeout(resolve, n));
const origin = 'http://127.0.0.1:' + port;
async function until(get) {
  const end = Date.now()+60000;
  while (Date.now() < end) {
    try {const value = await get(); if (value) return value;} catch {}
    await sleep(250);
  }
  throw Error('Timed out waiting for '+mode+' page');
}
(async () => {
  let browser, page;
  if (mode === 'native') {
    const ep = 'http://127.0.0.1:'+debug;
    await until(async () => (await fetch(ep+'/json/version')).ok);
    browser = await chromium.connectOverCDP(ep);
    page = await until(() => browser.contexts().flatMap(c => c.pages()).find(p => p.url().startsWith(origin+'/')));
  } else {
    await until(async () => (await fetch(origin+'/api/state')).ok);
    browser = await chromium.launch({channel:'chrome'});
    page = await browser.newPage();
    await page.goto(origin);
  }
  await page.waitForFunction(() => window.SGEditorPreview && !!document.querySelector('#quit'));
  page.setDefaultTimeout(45000);
  // A fresh profile offers optional 3D models. Dismiss it just as a tester would.
  await page.addLocatorHandler(page.locator('dialog.cm-dialog[open] [data-cm-close]'), async btn => await btn.click());
  const state = () => page.evaluate(async () => (await fetch('/api/state')).json());
  const before = await state();
  if ((mode==='native') !== (before.shell==='windows/1.0')) throw Error('Unexpected shell');
  const actions=[];
  page.on('response', r => {
    const path = new URL(r.url()).pathname;
    if(path.startsWith('/api/local-enc/')) actions.push([path,r.status()]);
  });
  try {
    await page.locator('[data-sgpm-choice="playstation"]').click();
    await page.locator('[data-act="open-local-pick"]').first().click();
    const input=page.locator('input[data-enc-open]').first();
    await input.setInputFiles(source);
    const button=page.locator('[data-act="enc-export"]').first();
    await button.waitFor({state:'visible'});
    const opened=await state();
    if (opened.encrypted?.inner!=='SARC0003') throw Error('Wrong decrypted slot');
    await button.click();
    const download=page.locator('a[href^="/api/local-enc/download?"]').first();
    await download.waitFor({state:'visible'});
    const sent=await state();
    if (!sent.encrypted?.export?.upToDate) throw Error('Export stale');
    const result = await download.evaluate(async link => {
      const out = await fetch(link.href);
      if (!out.ok) throw Error('Download status '+out.status);
      const sum = await crypto.subtle.digest('SHA-256',await out.arrayBuffer());
      return Array.from(new Uint8Array(sum), b => b.toString(16).padStart(2,'0')).join('');
    });
    if (result !== digest) throw Error('Unexpected synthetic image');
    console.log('WINDOWS '+mode+' UI PASS: choose PS5 and file, decrypt, click encrypt and verify download bytes');
  } catch(e) {
    const current=await state();
    console.log('UI check',mode,actions,current.job?.stage,current.job?.status,current.job?.error?.code);
    throw e;
  }
  if(mode==='browser') await browser.close();
  process.exit(0);
})().catch(err => {console.error(String(err.message).split('\n').slice(0,12).join('\n'));process.exit(1);});

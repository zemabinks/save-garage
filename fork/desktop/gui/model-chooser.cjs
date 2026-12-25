'use strict';
// Run with the existing Playwright dependency, a local Chromium and no network or private saves.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {chromium} = require('playwright-core');
const root = path.resolve(__dirname, '../../..');
const index = fs.readFileSync(path.join(root,'ui/index.html'),'utf8');
assert(index.includes('>zema’s Save Garage fork · unofficial</span>'));
assert.match(index, /href="https:\/\/github\.com\/zemabinks\/save-garage"[^>]*>zema’s fork on GitHub<\/a>/);
const icons = index.match(/<symbol id="i-(?:copy|download)"[\s\S]*?<\/symbol>/g).join('');
const header = index.match(/<header\b[^>]*id="mast"[^>]*>[\s\S]*?<\/header>/)[0];
const base = 'http://127.0.0.1:7018';
const alias = String.raw`C:\Users\Test Å\Downloads`;
const drive = String.raw`E:\Model library`;
const zip = alias + '\\mm-hq.ZIP';
const pack = {bytes:3600454858, expanded:6399659933, requiredBytes:10268550247, cars:184,
  url:'https://example.invalid:8443/mm-hq-ad5e2df63033/mm-hq.zip?sha256=fixture', manualUrl:'https://mega.nz/file/example#fake'};
const fresh = {pack, installerProtocol:4, state:'idle', nativePicker:true, have:{cars:0,files:0}, packState:'missing'};
const installed = {...fresh, ready:true, packState:'current', have:{cars:184,files:13553}, cachedArchive:true};

async function run() {
  const browser = await chromium.launch({executablePath:process.env.SG_CHROMIUM || undefined,
    channel:process.env.SG_CHROMIUM ? undefined : 'chrome', headless:true, args:['--use-mock-keychain','--disable-background-networking']});
  const errors = [], requests = [];
  try {
    const page = await browser.newPage({viewport:{width:980,height:735}, reducedMotion:'reduce'});
    page.setDefaultTimeout(5800);
    page.on('pageerror', e => { errors.push(e.message); console.error(e.message); });
    let job = installed, selected = null, pickerError = false, delayPicker = false, delayListing = false;
    const shots = process.env.MODEL_SHOTS;
    const snap = async name => {
      if (shots) {
        await page.evaluate(() => document.fonts.ready);
        await page.locator('.cm-models[open], .cm-dialog[open]:only-of-type').first().screenshot({path:path.join(shots,name+'.png')});
      }
    };
    await page.route('**/*',async r => {
      const req = r.request(), url = new URL(req.url());
      if (url.origin !== base) return r.abort();
      if (url.pathname === '/') {
        const version = url.searchParams.has('before') ? 'old' : 'ui';
        return r.fulfill({contentType:'text/html',body:`<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
          <link href="/ui/tokens.css" rel="stylesheet"><link href="/ui/styles.css" rel="stylesheet">
          <link href="/ui/appearance.css" rel="stylesheet"><link href="/${version}/car-editor-models.css" rel="stylesheet">
          <svg width="0" height="0" aria-hidden="true">${icons}</svg>
          ${version === 'old' ? '<div class="mast-side"></div>' : header}<script src="/${version}/car-editor-models.js"></script></html>`});
      }
      if (!url.pathname.startsWith('/api/mymods/hq')) {
        const file = path.join(root,url.pathname);
        return file.startsWith(root+path.sep) && fs.existsSync(file) && fs.statSync(file).isFile() ? r.fulfill({path:file}) : r.fulfill({status:404, body:''});
      }
      const action = url.pathname.split('/').pop();
      const data = req.postDataJSON() || {};
      requests.push({action,data});
      if (action === 'pick-folder') {
        if (delayPicker) await new Promise(resolve=>setTimeout(resolve,240));
        if (pickerError) return r.fulfill({status:400,json:{error:'picker_failed'}});
        return r.fulfill({json:{path:selected}});
      }
      if (action === 'locations') return r.fulfill({json:{mode:data.mode, path:data.path || alias, folders:[], parent:'', target:data.path || alias, archivePath:(data.path || alias)+'/cache/mm-hq.zip',
        freeBytes:data.path===drive ? 20 * 1024 ** 3 : 1, nativePicker:true, requiredBytes:job.ready ? 0 : pack.requiredBytes}});
      if (action === 'ls') {
        if (delayListing && !data.path) await new Promise(resolve=>setTimeout(resolve,350));
        const found=data.path ? {cars:184,files:13553}:null;
        return r.fulfill({json:{path:data.path,found,zip:data.path===zip,parent:data.path?'':null,folders:data.path?[]:[{path:alias,name:'Downloads'}],zips:[]}});
      }
      if (action === 'import') job = installed;
      if (action === 'download') job = {...fresh,state:'running',stage:'download',done:100,total:pack.bytes};
      if (action === 'cancel') job = {...fresh,state:'cancelled',error:'paused',resumeBytes:100};
      return r.fulfill({json:job});
    });
    const load = async (value, version='')=>{
      job=value;
      await page.goto(base+'/?model-setup=1'+version);
      await page.locator('.cm-dialog[open]').first().waitFor();
    };
    const q=s=>page.locator(s);
    const click=s=>q(s).click();
    const count=a=>requests.filter(x=>x.action===a).length;
    const noOverflow=async()=>assert(await q('.cm-models').evaluate(d=>d.scrollWidth<=d.clientWidth+1));
    if (shots && fs.existsSync(path.join(root,'old/car-editor-models.js'))) {
      await load(installed,'&before');await snap('before');await click('[data-cm-import]');
      await q('.cm-picker input').click();assert.equal(count('pick-folder'),0);
      assert.equal(await q('.cm-picker [data-cm-file]').count(),0);
    }
    const checkLinks = async () => {
      assert.equal(await q('[data-cm-link]').count(),2);
      await page.evaluate(()=>Object.defineProperty(navigator,'clipboard',{configurable:true,
        value:{writeText:async text=>{window.copied=text;}}}));
      for (const [source, url] of [['MEGA.nz',pack.manualUrl],['Ra1nbox',pack.url]]) {
        await page.getByRole('button',{name:'Copy '+source+' link'}).click();
        assert.equal(await page.evaluate(()=>window.copied),url);
        assert.equal(await q('.cm-link-status').innerText(),source+' link copied.');
      }
      await page.evaluate(()=>{navigator.clipboard.writeText=async()=>{throw new Error('denied');};});
      await click('[data-cm-link="manualUrl"]');
      const field = q('.cm-link-status input');
      assert.equal(await field.inputValue(),pack.manualUrl);
      assert(await field.evaluate(e=>e.readOnly && document.activeElement===e &&
        e.selectionStart===0 && e.selectionEnd===e.value.length));
      await noOverflow();
      assert.equal(count('download'),0);
      assert.equal(count('import'),0);
    };
    // An installed library skips the first-run offer. The real navigation must still open setup.
    await page.goto(base);
    const opener = q('#mast [data-cm-open]');
    assert.equal(await opener.count(), 1, '3D models must be available in the editor header');
    await opener.press('Enter');
    await q('.cm-models[open]').waitFor();
    assert.equal(await q('[data-cm-link]:visible').count(),0);
    await click('.cm-details summary');
    const maintainer = q('.cm-details a[href="https://github.com/zemabinks"]');
    assert(await maintainer.isVisible());
    assert.equal(await maintainer.innerText(),'zema');
    assert(await q('.cm-details a[href="https://github.com/expcodes/save-garage"]').isVisible());
    await page.keyboard.press('Escape');
    await load({...fresh, pack:{...pack, manualUrl:null}});
    await click('[data-cm-download]');
    assert(await q('[data-cm-link="manualUrl"]').isHidden());
    assert(await q('[data-cm-link="url"]').isVisible());
    await page.setViewportSize({width:360,height:650});
    await load(fresh); await click('[data-cm-download]'); await snap('links-small'); await checkLinks();
    await page.setViewportSize({width:980,height:735});
    await load(installed); await snap('installed');await noOverflow();
    assert.match(await q('.cm-progress').innerText(),/184 vehicles ready/);
    await click('[data-cm-zip]');await snap('download'); await checkLinks();
    for (const selector of ['[data-cm-auto]', '[data-cm-alternative]']) {
      assert.equal(await q(selector).evaluate(el=>el.tagName),'BUTTON');
      assert.equal(await q(selector).innerText(),'Download');
      assert.match(await q(selector).getAttribute('aria-label'),/^Download (from MEGA.nz|from Ra1nbox)$/);
      assert.equal(await q(selector).getAttribute('href'),null);
    }
    await page.keyboard.press('Escape');
    assert.equal(await q('[data-cm-link]:visible').count(),0);
    assert(await q('[data-cm-zip]').evaluate(b=>b===document.activeElement));
    await click('[data-cm-download]');await q('.cm-destination [data-cm-confirm]:enabled').waitFor();
    await click('.cm-destination [data-back]');assert.equal(count('download'),0);
    await load(fresh); await snap('fresh');await click('[data-cm-download]');await snap('sources');
    assert(await q('[data-cm-auto]').isVisible());assert.equal(count('download'),0);
    selected=drive;
    const confirmDrive = async mode => {
      await q('.cm-destination [role=status]').filter({hasText:'20.00 GiB available'}).waitFor();
      assert.equal(await q('.cm-destination input').inputValue(),drive);
      assert.equal(requests.filter(r=>r.action==='locations').at(-1).data.mode,mode);
      await click('.cm-destination [data-cm-confirm]');
    };
    await click('[data-cm-auto]');await confirmDrive('install');
    await click('[data-cm-cancel]');await q('[data-cm-download]:visible').waitFor();
    assert.equal(count('download'),1);assert.equal(count('cancel'),1);
    assert.match(await q('[data-cm-download]').innerText(),/Resume/);
    assert.equal(requests.filter(r=>r.action==='download').at(-1).data.source,'rainbox');
    await click('[data-cm-download]');await click('[data-cm-alternative]');
    await confirmDrive('install');
    await click('[data-cm-cancel]');
    assert.equal(requests.filter(r=>r.action==='download').at(-1).data.source,'mega');
    assert.equal(page.context().pages().length,1);
    for (const [selector,source] of [['[data-cm-auto]','rainbox'],['[data-cm-alternative]','mega']]) {
      await load(installed); await click('[data-cm-zip]'); await click(selector);
      await confirmDrive('archive');
      await click('[data-cm-cancel]');
      assert.deepEqual(requests.filter(r=>r.action==='download').at(-1).data,{source,archiveOnly:true,destination:drive});
    }
    assert(requests.filter(r=>r.action==='download').every(r=>r.data.destination===drive));
    selected=null;
    await load({...fresh,state:'error',error:'download_timeout'});
    assert(await q('[data-cm-diagnostics]').isVisible());await click('[data-cm-zip]');await click('[data-cm-browse]');
    await q('.cm-folder-list button').first().waitFor();
    await click('[data-cm-file]');await q('.cm-picker [role=status]').filter({hasText:/cancelled/i}).waitFor();
    assert.equal(count('import'),0);
    pickerError=true;await click('[data-cm-folder]');await q('.cm-picker [role=status]').filter({hasText:/system picker/}).waitFor();
    pickerError=false;
    const field=q('.cm-picker input'), take=q('.cm-picker [data-cm-results] .primary');
    await field.fill(alias);await field.press('Enter');await take.waitFor();
    await field.fill(zip);assert.equal(await take.count(),0);
    await field.press('Enter');await take.filter({hasText:/ZIP/}).waitFor();
    await click('[data-cm-back]');delayListing=true;await click('[data-cm-import]');
    selected=zip;await click('[data-cm-file]');await take.waitFor();
    await page.waitForTimeout(425);delayListing=false;
    assert.equal(await field.inputValue(),zip);
    assert.equal(requests.filter(x=>x.action==='pick-folder').at(-1).data.kind,'zip');
    await snap('import');assert.equal(count('import'),0);
    selected=null;await click('[data-cm-file]');
    await q('.cm-picker [role=status]').filter({hasText:/cancelled/i}).waitFor();
    assert.equal(await field.inputValue(),zip);
    selected=drive;
    await take.click(); await click('.cm-destination [data-back]');
    assert.equal(count('import'),0);
    await take.click(); await confirmDrive('import'); await q('.cm-ready').waitFor();
    assert.deepEqual(requests.find(x=>x.action==='import').data,{path:zip,destination:drive});
    await click('[data-cm-import]');selected=alias;await click('[data-cm-folder]');await take.waitFor();
    assert.equal(await field.inputValue(),alias);assert.equal(await take.innerText(),'Import this folder');
    delayPicker=true;await click('[data-cm-file]');await click('[data-cm-back]');await page.waitForTimeout(320);
    assert.equal(await field.count(),0);assert.equal(count('import'),1);delayPicker=false;
    await load({...fresh,nativePicker:false});await click('[data-cm-import]');
    assert(await q('[data-cm-file]').isHidden());await q('.cm-folder-list button').first().click();await take.waitFor();
    assert.equal(await field.inputValue(),alias);
    await load(installed);
    await page.evaluate(p=>{window.webkit={messageHandlers:{modelFolder:{postMessage:async arg=>({path:arg.kind==='zip'?p:null})}}}},zip);
    await click('[data-cm-import]');await click('[data-cm-file]');await take.waitFor();assert.equal(await field.inputValue(),zip);
    await click('[data-cm-back]');await page.setViewportSize({width:390,height:720});await noOverflow();await snap('mobile');
    await page.evaluate(()=>{document.documentElement.dir='rtl';document.documentElement.style.fontSize='200%'});
    await noOverflow();await click('[data-cm-zip]');await noOverflow();await click('[data-cm-browse]');await noOverflow();
    assert.deepEqual(errors,[]);
    console.log('Passed source selection, repair, resume, import previews, cancellation, failure, stale results, fallback, Mac bridge, mobile and RTL.');
  } finally {await browser.close();}
}
run().catch(e=>{console.error(e);process.exitCode=1;});

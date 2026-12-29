// Exercise the shipped application with the runner's installed browser and an empty disposable profile.
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const {chromium} = require(require.resolve('playwright-core', {paths: [__dirname + '/gui', __dirname]}));
const [base, entry, report, destination, source = 'rainbox'] = process.argv.slice(2);
assert(['rainbox', 'mega'].includes(source));
assert.equal(new URL(base).hostname, '127.0.0.1');
assert(['main', 'preview'].includes(entry));
const result = {entry, source, stages: [], status: 'started'};

async function checkErrorFeedback(browser) {
  const context = await browser.newContext({permissions:['clipboard-read', 'clipboard-write']});
  try {
    const page = await context.newPage();
    const report = {installerProtocol:4, stage:'download', network:'curl_60', error:'download_tls'};
    await page.route(base + '/api/mymods/hq', route => route.fulfill({json:{
      state:'error', error:'download_tls', installerProtocol:4, have:{cars:0,files:0}, ready:false
    }}));
    await page.route(base + '/api/mymods/hq/diagnostics', route => route.fulfill({json:report}));
    await page.goto(base);
    const dialog = page.locator('.cm-dialog[open]');
    await dialog.getByText('Error code: download_tls', {exact:true}).waitFor();
    await dialog.getByRole('button', {name:'Copy diagnostic information'}).click();
    await dialog.getByText(/Diagnostic information copied/).waitFor();
    const copied = await page.evaluate(() => navigator.clipboard.readText());
    assert.deepEqual(JSON.parse(copied), report);
    result.controlledTlsErrorAndClipboard = 'passed';
  } finally { await context.close(); }
}

async function checkInterruptedEditorLoad(browser) {
  const context = await browser.newContext();
  // Use the original toolbar and editor tab rail in this scenario.
  await context.addInitScript(() => localStorage.setItem('save-garage-design','default'));
  try {
    let interrupted = 0;
    await context.route('**/platform-choice.js*', route => {
      if (route.request().frame().parentFrame() && interrupted < 2) {
        interrupted++;
        return route.abort('failed');
      }
      return route.continue();
    });
    const page = await context.newPage();
    await page.goto(base);
    await page.locator('[data-view="edit"]').first().click();
    const frame = page.frameLocator('.ep-frame iframe');
    await frame.locator('[data-act="tab"][data-tab="garage"]').first().waitFor({timeout:60000});
    assert.equal(interrupted, 2);
    assert(await frame.locator('body').evaluate(() => window.SG_EDITOR_EXAMPLE === true &&
      !new URL(location.href).searchParams.has('editor-retry')));
    result.recoveredInterruptedPreviewScripts = true;
  } finally { await context.close(); }
}

async function checkLargeDownloadProgress(browser, pack) {
  const context = await browser.newContext();
  try {
    const page = await context.newPage();
    const done = 2 ** 31 + 32 * 1024 ** 2;
    assert(pack.bytes > done);
    await page.route(base + '/api/mymods/hq', route => route.fulfill({json:{
      installerProtocol:4, state:'running', stage:'download', total:pack.bytes, done,
      have:{cars:0,files:0}, ready:false, packState:'missing', pack
    }}));
    await page.goto(base);
    const progress = page.locator('.cm-dialog[open] progress');
    await progress.waitFor();
    assert.deepEqual(await progress.evaluate(el => [el.value, el.max]), [done, pack.bytes]);
    const shown = await page.locator('.cm-dialog[open] .cm-progress').innerText();
    assert(shown.includes(`${(done / 2 ** 30).toFixed(2)} GiB / ${(pack.bytes / 2 ** 30).toFixed(2)} GiB`));
    result.largeResumedProgress = {done, total:pack.bytes};
  } finally { await context.close(); }
}

async function run() {
  const browser = await chromium.launch({channel: 'chrome', headless: true,
    args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader']});
  try {
    const context = await browser.newContext({viewport: {width: 1360, height: 900}, reducedMotion:'reduce'});
    // Use the original toolbar and editor tab rail in this scenario.
    await context.addInitScript(() => localStorage.setItem('save-garage-design','default'));
    let pickerCalls = 0;
    await context.route(base + '/api/mymods/hq/pick-folder', route => {
      pickerCalls++;
      return route.fulfill({json:{path:pickerCalls === 1 ? null : destination}});
    });
    const page = await context.newPage();
    page.setDefaultTimeout(120000);
    const writes = [], errors = [], bodies = new Set();
    page.on('pageerror', error => errors.push(error.message));
    page.on('request', req => {
      if (req.method() !== 'GET' && req.frame() !== page.mainFrame()) writes.push(new URL(req.url()).pathname);
    });
    page.on('response', r => {
      const path = new URL(r.url()).pathname;
      if (r.ok() && path.startsWith('/mm-hq/') && path.endsWith('.glb')) bodies.add(path);
    });
    const read = async path => {
      const res = await context.request.get(base + path);
      assert.equal(res.status(), 200);
      return res.json();
    };
    const openStudio = async () => {
      await page.locator('[data-view="edit"]').first().click();
      const iframe = page.locator('.ep-frame[open] iframe');
      const studio = iframe.contentFrame();
      try {
        await studio.locator('[data-act="tab"][data-tab="garage"]').first().click();
        await studio.locator('#ga-tab-merge').click();
        await studio.locator('[data-st]').waitFor();
      } catch (error) {
        console.error('Editor preview failed to open', {errors, frames: page.frames().map(f => f.url()),
          visible: await studio.locator('body').innerText({timeout:5000}).catch(() => '(frame unavailable)')});
        throw error;
      }
      return (await iframe.elementHandle()).contentFrame();
    };
    let frame;
    const initial = await read('/api/mymods/hq');
    assert.equal(initial.have.cars, 0);
    assert.equal(initial.resumeBytes, 0);
    assert.equal(initial.ready, false);
    await page.goto(base);
    const dialog = page.locator('.cm-dialog[open]');
    await dialog.waitFor();
    if (entry === 'preview') {
      await dialog.locator('[data-cm-close]').click();
      await page.locator('[data-view="credits"]').first().click();
      frame = await openStudio();
      const ask = await frame.locator('[data-st-ask]').isVisible() ? frame.locator('[data-st-ask] [data-act="st-hq-open"]') : frame.locator('.st-top [data-act="st-model-setup"]');
      await ask.click({timeout:120000});
      await dialog.waitFor();
      assert(await page.locator('.ep-frame[open]').isVisible());
    }
    const pink = dialog.getByRole('button', {name:'Download models', exact:true});
    const choose = page.getByRole('dialog', {name:'Choose model storage'});
    async function openChooser(button, repair = false) {
      const native=process.platform==='darwin' || process.platform==='win32';
      const picked=native ? page.waitForResponse(base+'/api/mymods/hq/pick-folder') : Promise.resolve();
      await button.click();
      if (!repair) {
        const option = dialog.locator(source === 'mega' ? '[data-cm-alternative]' : '[data-cm-auto]');
        assert.equal(await option.evaluate(el => el.tagName), 'BUTTON');
        await option.click();
        assert.equal(context.pages().length, 1);
      }
      await picked;
      await page.waitForFunction(() => {
        const modal=document.querySelector('.cm-destination[open]');
        return modal && !modal.querySelector('[data-native]').disabled &&
          !modal.querySelector('[data-cm-confirm]').disabled;
      });
    }
    await openChooser(pink);
    assert((await choose.locator('input').inputValue()).endsWith('car-editor'));
    await choose.getByRole('button', {name:'Cancel'}).click();
    await choose.waitFor({state:'hidden'});
    assert.equal((await read('/api/mymods/hq')).state, 'idle');
    console.log('Storage chooser cancelled; no download started.');
    await openChooser(pink);
    await choose.locator('input').fill(destination);
    await choose.getByRole('button', {name:'Go',exact:true}).click();
    await choose.getByRole('status').filter({hasText:'Garage Studio Models'}).waitFor();
    const [post] = await Promise.all([
      page.waitForRequest(r => r.method() === 'POST' && new URL(r.url()).pathname === '/api/mymods/hq/download'),
      choose.getByRole('button', {name:'Install here'}).click(),
    ]);
    assert.equal(post.frame(), page.mainFrame());
    assert.deepEqual(post.postDataJSON(), {destination, source});
    if (process.platform === 'win32' || process.platform === 'darwin') {
      assert(pickerCalls >= 2, 'The system folder picker was not requested');
      result.nativePickerPathAndCancel = true;
    }
    let last = '', sawProgress = false, reopened = false, lastPrint = 0;
    const deadline = Date.now() + 75 * 60 * 1000;
    while (Date.now() < deadline) {
      const j = await read('/api/mymods/hq');
      const progress = await dialog.locator('.cm-progress').innerText();
      if (j.stage !== last || Date.now() - lastPrint >= 20000) {
        console.log(JSON.stringify({stage:j.stage, done:j.done, total:j.total, state:j.state, error:j.error}));
        last = j.stage; lastPrint = Date.now();
      }
      if (j.stage && !result.stages.includes(j.stage)) result.stages.push(j.stage);
      if (j.state === 'error' || j.state === 'cancelled') throw new Error(JSON.stringify(await read('/api/mymods/hq/diagnostics')));
      if (j.state === 'done' && j.ready) break;
      if (/Downloading Car Editor Studio models/.test(progress) && j.stage === 'download' && j.done > 0) {
        sawProgress = true;
        if (!reopened) {
          await dialog.locator('[data-cm-close]').click();
          if (frame) await frame.locator('.st-top [data-act="st-model-setup"]').click();
          else await page.locator('[data-cm-open]').click();
          await dialog.waitFor();
          reopened = true;
          if (entry === 'main') {
            await dialog.locator('[data-cm-cancel]').click();
            const resume = dialog.getByRole('button', {name:'Resume download'});
            await resume.waitFor();
            await page.waitForFunction(() => !document.querySelector('[data-cm-download]').disabled);
            const paused = await read('/api/mymods/hq');
            assert.equal(paused.state, 'cancelled');
            assert(paused.resumeBytes > 0 && paused.resumeBytes < paused.pack.bytes);
            result.pausedAt = paused.resumeBytes;
            await openChooser(resume);
            await choose.getByRole('button', {name:'Install here'}).click();
          }
        }
      }
      await new Promise(resolve => setTimeout(resolve, 600));
    }
    const final = await read('/api/mymods/hq');
    assert.equal(final.state, 'done');
    assert.equal(final.ready, true);
    assert.equal(sawProgress && reopened, true);
    assert.equal(final.packState, 'current');
    assert.equal(final.pack.sha256, 'ad5e2df630333317a8cc7a93b8e42709aba1eb371f0cce2b2e9c46029c9e23e7');
    assert.deepEqual(final.have, {cars:184, files:13553});
    assert.deepEqual(final.have, {cars:initial.pack.cars, files:initial.pack.files});
    await dialog.getByText(/Installed.*184 vehicles ready/).waitFor();
    await openChooser(dialog.getByRole('button', {name:'Check and repair'}), true);
    await choose.getByRole('status').filter({hasText:'Checking the installed pack needs no extra model storage'}).waitFor();
    assert(await choose.getByRole('button', {name:'Check and use this library'}).isEnabled());
    await choose.getByRole('button', {name:'Cancel'}).click();
    await dialog.locator('[data-cm-close]').click();
    frame ||= await openStudio();
    const idx = await read('/mm-hq/index.json');
    assert.equal(idx.files.filter(name => name.endsWith('.png')).length, 469);
    assert(idx.files.includes('sgpreview_inspect.json'));
    for (const name of ['game.json', 'tyredecals.json', 'aircraft_prints.json', 'tyrezones.json']) {
      assert(idx.files.includes(name), name);
      assert(Object.keys(await read('/mm-hq/' + name)).length > 0, name);
    }
    assert.equal(idx.colours.length, 213);
    assert.equal(Object.keys(idx.paint).length, 181);
    const donor = idx.fitment.rim_offset;
    for (const k of ['rim_offset', 'rim_offset_f', 'rim_offset_r']) assert.equal(idx.fitment[k].n, 6);
    // Studio replaces its controls as model loads finish. Keyboard activation remains
    // reliable when a software-rendered browser takes a long time between animation frames.
    // The setup entry and the actual pink download button above are both pointer clicks.
    const activate = async control => {
      await control.waitFor({state:'visible'});
      assert(await control.isEnabled());
      await control.press('Enter');
    };
    const tips = frame.locator('[data-act="st-tips-ok"]');
    if (await tips.count()) await activate(tips);
    await activate(frame.locator('.st-strip [data-act="st-all"]'));
    await frame.locator('.st-list [data-act="st-pickcar"] .st-tag').first().waitFor();
    const listed = new Set(await frame.locator('.st-list [data-act="st-pickcar"]').evaluateAll(
      buttons => buttons.map(button => button.dataset.m)));
    for (const model of Object.keys(idx.cars)) assert(listed.has(model), 'Missing installed vehicle ' + model);
    const choice = frame.locator('[data-act="st-pickcar"][data-m="' + donor.m + '"]');
    assert.equal(await choice.getAttribute('data-m'), donor.m);
    await activate(choice);
    await frame.locator('.st-title .st-pill').filter({hasText:'High quality'}).waitFor();
    await frame.locator('.st-cams [data-do="left"]:enabled').waitFor({timeout:180000});
    const canvas = frame.locator('[data-ge3d-host] canvas').first();
    await canvas.waitFor();
    const asset = idx.cars[donor.m];
    assert(bodies.has('/mm-hq/' + asset + '.glb'), 'Studio did not load the chosen installed body');
    const box = await canvas.boundingBox();
    assert(box && box.width > 20 && box.height > 20);
    // Capture the browser's composited pixels without asking a live WebGL canvas
    // to stop animating or enabling preserveDrawingBuffer in the shipped viewer.
    const capture = () => page.screenshot({clip:box, timeout:120000});
    const before = await capture();
    await activate(frame.locator('.st-cams [data-do="left"]'));
    const after = await capture();
    assert(before.length > 2000 && !before.equals(after), 'Rotating the HQ vehicle did not change its rendered pixels');
    await activate(frame.locator('[data-act="st-cat"][data-cat="wheels"]'));
    const rows = frame.locator('.st-fit [data-act="st-chpick"][data-cat="' + donor.cat + '"][data-w]:not([data-w=""])');
    await rows.first().waitFor();
    assert((await rows.count()) >= 6, 'Expected six usable rim offsets in Studio');
    for (const path of ['patch', 'local/export', 'upload', 'slot-note', 'signout', 'studio-presets', 'mymods/hq/import', 'mymods/hq/download']) {
      const code = await frame.evaluate(async p => (await fetch('/api/'+p, {method:'POST'})).status, path);
      assert.equal(code, 403);
    }
    const rimOffsetRows = await rows.count();
    const legacy = {id:'browser-preset', name:'Migrated fitment', model:donor.m, items:[[null, 42, donor.m]]};
    const standardLegacy = {id:'standard-browser-preset', name:'Migrated standard preset', model:donor.m,
      items:[['12345678', '87654321']]};
    const standardRecord = {...standardLegacy, format:'standard'};
    await page.evaluate(([hq, standard]) => {
      localStorage.setItem('sg-st-presets', JSON.stringify([hq]));
      localStorage.setItem('sg-studio-presets', JSON.stringify([standard]));
    }, [legacy, standardLegacy]);
    await activate(frame.locator('[data-act="st-cat"][data-cat="presets"]'));
    await frame.locator('[data-act="st-pre-del"][data-id="browser-preset"]').waitFor();
    assert.deepEqual((await read('/api/studio-presets')).presets, [legacy, standardRecord]);
    const fresh = await browser.newContext();
    try {
      const library = await fresh.request.get(base + '/api/studio-presets');
      assert.deepEqual((await library.json()).presets, [legacy, standardRecord]);
    } finally { await fresh.close(); }
    assert.deepEqual(await page.evaluate(() => [localStorage.getItem('sg-st-presets'),
      localStorage.getItem('sg-studio-presets')]), [null, null]);
    await activate(frame.locator('[data-act="st-cat"][data-cat="car"]'));
    await frame.locator('[data-st-hq]:checked').first().press('Space');
    await frame.locator('[data-st-hq]:not(:checked)').first().waitFor();
    await activate(frame.locator('[data-act="st-cat"][data-cat="presets"]'));
    await frame.locator('[data-act="st-pre-del"][data-id="standard-browser-preset"]').waitFor();
    await activate(frame.locator('[data-act="st-pre-del"][data-id="standard-browser-preset"]'));
    await page.waitForFunction(async () => {
      const p = (await (await fetch('/api/studio-presets')).json()).presets;
      return p.length === 1 && p[0].id === 'browser-preset';
    });
    await frame.locator('[data-st-hq]:not(:checked)').first().press('Space');
    await frame.locator('[data-act="st-pre-del"][data-id="browser-preset"]').waitFor();
    assert.equal(await frame.locator('[data-id="standard-browser-preset"]').count(), 0);
    await activate(frame.locator('[data-act="st-cat"][data-cat="presets"]'));
    await activate(frame.locator('[data-act="st-pre-del"][data-id="browser-preset"]'));
    await page.waitForFunction(async () => !(await (await fetch('/api/studio-presets')).json()).presets.length);
    result.standardAndHqPresetIsolation = true;
    result.standardAndHqRoundTrip = true;
    result.presetMigrationAndDeletion = true;
    assert.deepEqual(writes, []);
    const real = await read('/api/state');
    assert(!real.hasSession && !real.localEdit && !real.slots.length);
    assert.deepEqual(errors, []);
    const diagnostics = await read('/api/mymods/hq/diagnostics');
    assert.equal(diagnostics.modelSource, source === 'mega' ? 'mega' : 'primary');
    assert.equal(diagnostics.checksumPassed, true);
    assert.equal(diagnostics.installationVerified, true);
    assert.equal(diagnostics.downloadedBytes, initial.pack.bytes);
    if (result.pausedAt) assert.equal(diagnostics.resumeOffset, result.pausedAt);
    await checkInterruptedEditorLoad(browser);
    await checkLargeDownloadProgress(browser, final.pack);
    if (process.platform === 'linux') await checkErrorFeedback(browser);
    Object.assign(result, {status:'passed', cars:final.have.cars, files:final.have.files, renderedAsset:asset,
      changedPixelsAfterRotation:true, rimOffsetRows, visibleProgress:sawProgress,
      dialogReopened:reopened, previewWrites:writes, diagnostics});
  } finally {
    await browser.close();
    await fs.writeFile(report, JSON.stringify(result, null, 2));
  }
}
run().catch(error => { console.error(error); process.exitCode = 1; });

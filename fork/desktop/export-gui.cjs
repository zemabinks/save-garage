'use strict';
const {chromium} = require(require.resolve('playwright-core', {paths: [__dirname + '/gui', __dirname]}));
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const [url, folder] = process.argv.slice(2);
const manual = 'sdimg_SAVEDATASARC0013', auto = 'sdimg_sce_sdmemory';
const original = fs.readFileSync(path.join(folder, 'dec', manual, 'SARC0013'));
const modified = () => fs.readFileSync(path.join(folder, 'mod', manual, 'SARC0013'));
const action = '[data-act="local-export"]';
const sectionExport = '[data-edit-nav] .en-actions ' + action;
(async () => {
  const b = await chromium.launch({channel: 'chrome', headless: true});
  const p = await b.newPage({acceptDownloads: true, viewport: {width: 1330, height: 900}});
  const actionTimeout = 30000;
  p.setDefaultTimeout(actionTimeout);
  const errors = [], downloads = [], posts = [];
  p.on('pageerror', e => errors.push(e.message));
  p.on('response', r => { if(r.status()>=400) console.log(r.status(), new URL(r.url()).pathname); });
  p.on('console', m => { if (m.type() === 'error') console.log('console', m.text().slice(0,200)); });
  p.on('download', d => downloads.push(d.suggestedFilename()));
  await p.route('**/*', r => {
    const req = r.request(), u = new URL(req.url());
    if (u.origin !== url) return r.abort();
    // The test fixture has only inventory, stats and ledger sections.
    if (u.pathname === '/api/world') return r.fulfill({json: {}});
    if (u.pathname === '/api/network') return r.fulfill({json: {}});
    if (req.method() === 'POST') posts.push(u.pathname);
    if (/^\/api\/(upload|download|recover-slot|xbox-cloud\/send)/.test(u.pathname)) return r.abort();
    return r.continue();
  });
  const click = sel => p.locator(sel).first().click();
  async function get(sel, name) {
    const [download] = await Promise.all([p.waitForEvent('download'), click(sel)]);
    assert.equal(download.suggestedFilename(), name);
    // The download event signals the start. Playwright's action timeout doesn't cover path().
    let timer;
    try {
      const file = await Promise.race([
        download.path(),
        new Promise((_, reject) => {
          timer = setTimeout(() => reject(new Error(`Export ${downloads.length} (${name}) did not finish in ${actionTimeout} ms`)), actionTimeout);
        }),
      ]);
      return fs.readFileSync(file);
    } finally {
      clearTimeout(timer);
    }
  }
  try {
    // Exercise the original tab rail and overview shortcuts explicitly.
    await p.addInitScript(() => {
      localStorage.setItem('save-garage-design','default');
      localStorage.setItem('sg-car-models-offered','1');
    });
    await p.goto(url);
    await click('[data-act="slot"][data-file="'+manual+'"]');
    assert.deepEqual(await get('.save-export '+action, 'SARC0013'), original);
    await click('[data-act="slot"][data-file="'+auto+'"]');
    // The compact export now lives in the section header, including for Autosave.
    await click('[data-tab="money"]');
    assert.deepEqual(await get(sectionExport, 'memory.dat'), fs.readFileSync(path.join(folder,'dec',auto,'memory.dat')));
    await click('.en-back[data-tab="overview"]');
    await click('[data-act="slot"][data-file="'+manual+'"]');
    await click('[data-tab="money"]');
    const input = p.locator('input[data-edit="money"]:visible').first();
    await input.fill('735');
    await input.blur();
    await click(sectionExport);
    await click('dialog [value="cancel"]');
    await click(sectionExport);
    assert.deepEqual(await get('dialog [value="last"]','SARC0013'), original);
    assert.equal(await input.inputValue(), '735');
    assert.equal(posts.includes('/api/patch'), false);
    await click(sectionExport);
    const edited = await get('dialog [value="save"]','SARC0013');
    assert.deepEqual(edited, modified());
    assert.notDeepEqual(edited, original);
    assert.deepEqual(await get(sectionExport,'SARC0013'), edited);
    await input.fill('736');
    await input.blur();
    await p.route('**/api/patch', r => r.fulfill({status: 409, json: {error:'busy'}}), {times: 1});
    await click(sectionExport);
    const failed = p.waitForResponse(r => r.url().endsWith('/api/patch'));
    await click('dialog [value="save"]');
    assert.equal((await failed).status(),409);
    await p.waitForTimeout(500);
    assert.equal(downloads.length, 5);
    assert.deepEqual(modified(), edited);
    await click(sectionExport);
    const latest = await get('dialog [value="save"]','SARC0013');
    assert.deepEqual(latest, modified());
    assert.notDeepEqual(latest, edited);
    await click('.pending [data-view="send"]');
    assert.deepEqual(await get('.save-export '+action,'SARC0013'), latest);
    assert.deepEqual(fs.readFileSync(path.join(folder,'dec',manual,'SARC0013')), original);
    assert.equal(posts.filter(v => v === '/api/patch').length, 2);
    assert.equal(posts.some(v => /^\/api\/(upload|download|recover-slot|xbox-cloud\/send)/.test(v)), false);
    assert.equal(downloads.length, 7);
    const response = await p.request.post(url + '/api/local-open?name=SARC0013', {data: latest, headers: {'Content-Type': 'application/octet-stream'}});
    assert.equal(response.status(), 200);
    await p.reload();
    assert.deepEqual(await get('.save-export '+action, 'SARC0013'), latest);
    await p.setViewportSize({width:390,height:844});
    await click('[data-tab="money"]');
    await p.locator(sectionExport).waitFor({state:'visible'});
    const box = await p.locator(sectionExport).boundingBox();
    assert(box && box.x >= 0 && box.x + box.width <= 391);
    if (await p.evaluate(() => !!window.SGEditorPreview)) {
      await p.goto(url + '/?editor-example=1');
      await p.locator('.hub-grid').first().waitFor({state:'attached'});
      assert.equal(await p.locator(action).count(), 0);
      // Exercise the real menus against the built-in slot, including their async catalogues.
      await p.locator('#task-cars').click();
      // One bulk panel. Pasting a whole plate previews the saved eight cells even with Experimental off.
      const panel = p.locator('[data-gb-d]');
      assert.equal(await p.locator('.ga-bulk-plates').count(), 0);
      await panel.locator('summary').first().click();
      const left = panel.locator('[data-gb-text=l]'), right = panel.locator('[data-gb-text=r]');
      const paste = (field, text) => field.evaluate((el, value) => {
        const data = new DataTransfer();
        data.setData('text/plain', value);
        el.dispatchEvent(new ClipboardEvent('paste', {clipboardData: data, bubbles: true, cancelable: true}));
      }, text);
      const gallery = panel.locator('.ge-pl-grid [data-gb-art]');
      const clear = panel.locator('[data-gb=clear]'), apply = panel.locator('[data-gb=apply]');
      assert.equal(await gallery.count(), 94);
      assert(await apply.isDisabled());
      assert(await panel.locator('[data-gb=design]').first().isDisabled());
      await paste(right, 'A1');
      assert.deepEqual([await left.inputValue(), await right.inputValue()], ['A', '1']);
      await clear.click();
      await left.pressSequentially('ab');
      assert.equal(await left.inputValue(), 'AB');
      assert(await apply.isDisabled());
      await right.pressSequentially('123');
      assert(await right.evaluate(el => el === document.activeElement));
      const live = panel.locator('.ge-pl-grid [data-gb-art][data-text]');
      assert.equal(await live.count(), 87);
      assert(await live.evaluateAll(tiles => tiles.every(el => el.dataset.text === 'AB   123')));
      await panel.locator('[data-gb-q]').fill('Leonida');
      const filtered = await panel.locator('[data-gb=design]:visible').count();
      assert(filtered > 0 && filtered < 94);
      await clear.click();
      assert.equal(await live.count(), 0);
      await paste(left, 'ab123');
      assert.equal(await panel.locator('[data-gb-q]').inputValue(), 'Leonida');
      await panel.locator('[data-gb-car]').last().uncheck();
      const prompts = [];
      p.once('dialog', d => { prompts.push(d.message()); return d.dismiss(); });
      await apply.click();
      assert.equal(await panel.locator('.ga-mini-plate.is-edited').count(), 0);
      p.once('dialog', d => { prompts.push(d.message()); return d.accept(); });
      await apply.click();
      assert.equal(prompts.length, 2);
      assert.match(prompts[0], /Change the plate on 1 car/);
      assert.equal(prompts[0], prompts[1]);
      assert.equal(await panel.locator('.ga-mini-plate.is-edited').count(), 1);
      await panel.locator('[data-gb=undo]').click();
      assert.equal(await panel.locator('.ga-mini-plate.is-edited').count(), 0);
      await p.locator('#ga-tab-special').click();
      await p.locator('.ga-specials').waitFor();
      assert.deepEqual(await p.locator('.ga-subtabs .ga-tab-lbl').allTextContents(),
        ['Your garages', 'Car Editor Studio', 'Trunks', 'Add a car', 'Police & emergency', 'Edition & Special', 'Garages and properties', 'Share & import']);
      await p.locator('[data-act="section-list"]').click();
      await p.locator('#tab-wardrobe').click();
      await p.locator('#wd-tab-tools').waitFor();
      assert.deepEqual(await p.locator('.wd-tab').evaluateAll(tabs => tabs.map(b => b.id.slice(7))),
        ['clothing', 'weapons', 'outfits', 'editor', 'fursuit', 'barber', 'tools']);
      const categories = await p.evaluate(async () => {
        const {items} = await (await fetch('/api/items/catalog')).json();
        return [...new Set(items.map(item => item.cat))];
      });
      for (const cat of ['phone', 'hair', 'cosmetics', 'tattoos']) assert(categories.includes(cat), cat);
    }
    assert.deepEqual(errors, []);
    console.log('GUI PASS', downloads, posts);
  } catch (e) {
    console.error(errors, posts, downloads, (await p.locator('body').innerText()).slice(0,1200));
    throw e;
  } finally { await b.close(); }
})().catch(e => {console.error(e); process.exitCode = 1;});

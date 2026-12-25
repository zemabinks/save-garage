// Run with node fork/desktop/gui/studio-share.cjs after npm ci in that directory.
// Use the real Garage markup and event handlers without a profile, model pack or system clipboard.
const {chromium} = require('playwright-core');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const ui = path.resolve(__dirname, '../../../ui');
const source = fs.readFileSync(path.join(ui, 'app.js'), 'utf8');
const boot = source.lastIndexOf('  takeCarry();');
assert(boot > 0, 'Expected application startup after the event handlers');

function fixture() {
  const s = {file: 'synthetic'};
  S.state = {slots: [s]};
  S.slot = s.file;
  S.ga.sub = 'merge';
  S.tab = 'garage';
  S.ga.exp = true;
  const cars = Array.from({length: 32}, (_, i) => ({
    key: (4097 + i).toString(16).padStart(8, '0'), spotId: 'S' + i, where: 'garage',
    model: '440851d8', modEdit: true, shareable: true, mods: {words: [], slots: {}}
  }));
  cars[0].owner = 'lucia';
  cars[1].owner = 'jason';
  const stored = {...cars[0], where: 'storage', storage: 'personal', tracked: true, key: '00002001', spotId: null};
  S.garage[s.file] = {
    properties: [], catalogue: [{model: cars[0].model, label: 'Comet', name: 'comet7', class: 'Sports'}],
    vehicles: [stored, ...cars], spots: cars.map((c, index) => ({id: c.spotId, index, property: 'home'})), mods: {}
  };
  Object.assign(ST, {on: true, cat: 'lights', tips: false});
  S.ga.ge.sel = 'v:' + cars[0].key;
  Object.assign(MMHQ, {state: 'none'});
  G3D_MOD_SYNC = {};
  M3D_MOD = Promise.resolve({Showroom: class {
    setQuality() {} setWindowTint() {} resize() {} dispose() {}
    loadVehicle(src, {signal}) { return new Promise((ok, fail) => window.pending = {ok, fail, signal}); }
  }});
  geSource = () => ({one: {}});
  window.studio = () => {
    main.innerHTML = stEditor(s, gaPlan(s.file));
    geMount();
  };
  window.libraryBuild = async stale => {
    S.state.selectionId='share-test';
    const g=gaDraft(s.file);
    g.owners={[cars[0].key]:'jason'};
    const b=main.querySelector('[data-library="vehicle"][data-ref="00001001"]');
    b.dataset.key=b.dataset.ref;
    const task=onVsh('vsh-library',b);
    if (stale) delete g.owners;
    await task;
    delete g.owners;
    return !!document.querySelector('dialog.creations');
  };
  window.seedFinder = (replace=false) => {
    if (replace) MMHQ.data = {};
    const draft = gaDraft(s.file);
    draft.owners = {[cars[0].key]: 'jason'};
    ST.hist.push({file: 'other-save', car: 'v:' + cars[3].key}, {file: s.file, car: 'v:' + cars[4].key});
    Object.assign(MMHQ, {state: 'ok', cars: {[cars[0].model]: 'fixture'}});
    return stVehicleRows(s).map(r => [r.who, r.recent, r.hq]);
  };
  window.breakHQ = () => {
    window.inspectFallback = () => [GE.loading,GE.hqFailure,GE.msg,GE.key.slice(0,20),ST.on, S.slot];
    geClose(); S.ga.ge.want = true;
    window.loads = [];
    // Isolate renderer fallback from the imported menu catalogue.
    mmHqSpec = (...args) => args.length === 3 ? {sig:'test',body:{url:'broken.glb'}} : null;
    M3D_MOD = Promise.resolve({Showroom: class {
      setQuality() {} setWindowTint() {} resize() {} dispose() {}
      async loadHQ() { loads.push('hq'); throw new Error('test missing HQ body'); }
      async loadVehicle() { loads.push('standard'); }
    }});
    geMount();
  };
  window.modelBrowser = (data, enabled) => {
    const {standard, cars, files} = data;
    S.models3d = {manifest:{garage:Object.fromEntries(Object.entries(standard).map(([id,m])=>[id,{...m,name:m.name||m.label}]))}};
    // Isolate browsing from automatic geometry fetches for the previously
    // selected model. This test supplies index data only.
    for (const car of S.garage[s.file].vehicles) car.model='00000000';
    S.garage[s.file].catalogue[0].model='00000000';
    window.failMetadata = id => { MMHQ.data[cars[id]]={failed:true}; geRefresh(); };
    Object.assign(MMHQ, {state:'ok', cars, files:new Set(files), data:{}});
    localStorage.setItem('mm-hq', enabled ? '1' : '0');
    // No geometry downloads. The selected garage car has a different model.
    ST.all = false;
    studio();
  };
  window.snapshot = () => JSON.stringify([S.drafts, S.ga.ge.sel, ST.cat, ST.hist, ST.fut]);
  window.look = look => stLookCss(look);
  window.busy = () => GE.busy;
  window.refreshStudio = geRefresh;
  main.innerHTML = vshTab(s, gaPlan(s.file));
}
const app = source.slice(0, boot) + '(' + fixture.toString() + ')();})();';

(async () => {
  const options = process.env.SG_CHROMIUM ? {executablePath: process.env.SG_CHROMIUM} : {channel: 'chrome'};
  const browser = await chromium.launch({headless: true, ...options});
  try {
    const page = await browser.newPage({viewport: {width: 1250, height: 730}, reducedMotion: 'reduce'});
    const errors = [];
    page.on('pageerror', e => errors.push(e.message));
    const requests = [];
    await page.route('**/*', async route => {
      const url = new URL(route.request().url());
      if (url.origin !== 'http://127.0.0.1:8123') return route.abort();
      if (url.pathname === '/app.js') return route.fulfill({contentType: 'text/javascript', body: app});
      if (url.pathname === '/api/garage/share') {
        const {key} = route.request().postDataJSON();
        requests.push(key);
        // Return after the user gesture, as on a slow save.
        await new Promise(resolve => setTimeout(resolve, 100));
        return route.fulfill({json: {cars: [{code: 'SGV2-' + key}]}});
      }
      if (url.pathname.startsWith('/api/')) return route.fulfill({json: {}});
      const file = path.join(ui, url.pathname === '/' ? 'index.html' : url.pathname);
      if (!file.startsWith(ui + path.sep) || !fs.statSync(file, {throwIfNoEntry: false})?.isFile())
        return route.fulfill({status: 404, body: ''});
      return route.fulfill({path: file});
    });
    await page.addInitScript(() => {
      localStorage.setItem('sg-car-models-offered', '1');
      localStorage.setItem('sg-garage-experimental', '1');
      let gesture = false;
      addEventListener('click', () => {
        gesture = true;
        setTimeout(() => gesture = false, 0);
      }, true);
      window.copied = [];
      Object.defineProperty(navigator, 'clipboard', {value: {
        async write(items) {
          if (!gesture || window.blocked) throw new Error('denied');
          copied.push(await (await items[0].getType('text/plain')).text());
        },
        async writeText(text) {
          if (!gesture || window.blocked) throw new Error('denied');
          copied.push(text);
        }
      }});
      document.execCommand = () => false;
    });
    await page.goto('http://127.0.0.1:8123/');
    if (process.env.SG_TEST_MODELS) {
      const inventory = process.env.SG_TEST_MODELS === 'fixture' ? {
        standard:{'11223344':{name:'Standard one'}, '11223345':{name:'Other'}},
        cars:{'11223345':'local_car','11223346':'more'},
        files:['local_car.glb','local_car.opts.json','local_car_parts.opts.json','more.glb']
      } : JSON.parse(fs.readFileSync(process.env.SG_TEST_MODELS,'utf8'));
      const expected = new Set([...Object.keys(inventory.standard),...Object.keys(inventory.cars)]);
      const ready = Object.entries(inventory.cars).filter(([,v])=>['.glb','.opts.json','_parts.opts.json'].every(x=>inventory.files.includes(v+x))).map(([k])=>k);
      const only = Object.keys(inventory.standard).filter(k=>!inventory.cars[k]);
      const search = page.locator('#st-model-query'), filter = page.locator('#st-model-source');
      const visible = async()=>page.locator('.st-model-list [data-m]:visible').evaluateAll(rows=>rows.map(r=>r.dataset.m).sort());
      const open = async on=>{
        await page.evaluate(([data,on])=>modelBrowser(data,on),[inventory,on]);
        await page.locator('.st-strip [data-act="st-all"]').click();
        await search.waitFor({timeout:4000});
      };
      for (const style of ['sg','mymods']) {
        await page.evaluate(style=>look(style),style);
        await open(true);
        assert.deepEqual(await visible(),[...expected].sort());
        const before = await page.evaluate(()=>snapshot());
        await filter.selectOption('hq');
        assert.deepEqual(await visible(),ready.sort());
        await filter.selectOption('standard');
        assert.deepEqual(await visible(),only.sort());
        const key = only.includes('a5be6c3c')?'a5be6c3c':only[0];
        await search.fill(key.toUpperCase());
        assert.deepEqual(await visible(),[key]);
        await page.evaluate(()=>refreshStudio());
        assert.deepEqual(await visible(),[key]);
        assert.equal(await filter.inputValue(),'standard');
        assert.equal(await search.evaluate(x=>document.activeElement===x),true);
        await search.fill('definitely not a vehicle');
        assert.equal(await page.locator('[data-model-empty]:visible').count(),1);
        await search.fill('');
        await filter.selectOption('hq');
        const sample = ready.includes('59e0fbf3')?'59e0fbf3':ready[0];
        await search.fill(inventory.cars[sample]);
        assert((await visible()).includes(sample));
        await search.fill('');
        if (process.env.SG_SHOTS) await page.screenshot({path:path.join(process.env.SG_SHOTS,style+'.png')});
        assert.equal(await page.evaluate(()=>snapshot()),before);
        await page.evaluate(id=>failMetadata(id),sample);
        await filter.selectOption('missing');
        assert((await visible()).includes(sample));
        await page.evaluate(()=>{localStorage.setItem('mm-hq','0');});
        await open(false);
        assert.deepEqual(await visible(),Object.keys(inventory.standard).sort());
        assert.equal(await filter.count(),0);
        console.log(style, 'all',expected.size,'HQ',ready.length,'standard only',only.length,'HQ off',Object.keys(inventory.standard).length);
      }
      assert.deepEqual(errors,[]);
      return;
    }
    const copy = async key => {
      const button = page.locator('[data-act="vsh-copy"][data-key="' + key + '"]');
      await page.locator('.vsh-menu').filter({has: button}).locator('summary').click();
      await button.click();
    };
    await copy('00002001');
    await page.waitForFunction(() => copied.length || document.querySelector('dialog[open]'));
    assert.deepEqual(await page.evaluate(() => copied), ['SGV2-00002001']);
    await page.evaluate(() => window.blocked = true);
    await page.locator('#vsh-code').fill('keep this import');
    await copy('00001001');
    const modal = page.locator('dialog[open]');
    const selected = await modal.locator('textarea').evaluate(e =>
      [e.readOnly, document.activeElement === e, e.value.slice(e.selectionStart, e.selectionEnd)]);
    assert.deepEqual(selected, [true, true, 'SGV2-00001001']);
    await page.evaluate(() => window.blocked = false);
    await modal.locator('button.primary').click();
    await modal.waitFor({state: 'detached'});
    assert.deepEqual(requests, ['00002001', '00001001']);
    assert.deepEqual(await page.evaluate(() => copied), ['SGV2-00002001', 'SGV2-00001001']);
    assert.equal(await page.locator('#vsh-code').inputValue(), 'keep this import');

    let shared;
    await page.route('**/api/garage/share',async route=>{
      shared=route.request().postDataJSON();
      await route.fulfill({json:{cars:[{code:'SGV2-test',label:'Comet',withEdits:true}]}});
    });
    await page.route('**/api/creations',route=>route.fulfill({json:{item:{
      kind:'vehicle',target:'440851d8',count:1,value:'SGV2-test',version:1
    }}}));
    assert.equal(await page.evaluate(()=>libraryBuild(true)),false,'stale share must not open');
    assert.equal(await page.evaluate(()=>libraryBuild(false)),true);
    assert(shared.garage && JSON.stringify(shared.garage).includes('jason'));
    await page.locator('[data-field=name]').waitFor();
    await page.locator('[data-lib=close]').click();
    await page.locator('dialog.creations').waitFor({state:'detached'});
    await page.unroute('**/api/garage/share');
    await page.unroute('**/api/creations');
    // A transform on the entering page changes the containing block of fixed Studio.
    // Probe the first layout before the animation can finish or a resize can mask it.
    await page.emulateMedia({reducedMotion: 'no-preference'});
    const opening = await page.evaluate(() => {
      const main = document.querySelector('main');
      main.classList.add('is-entering');
      void main.offsetWidth;
      studio();
      const bounds = main.querySelector('.st').getBoundingClientRect();
      return [bounds.left, bounds.top, bounds.width - innerWidth, bounds.height - innerHeight];
    });
    assert.deepEqual(opening, [0, 0, 0, 0], 'Studio must fill the viewport immediately');
    await page.emulateMedia({reducedMotion: 'reduce'});
    await page.waitForFunction(() => !!window.pending);
    const list = page.locator('.st-cars');
    const car = page.locator('.st-car').nth(19);
    await car.focus();
    await list.evaluate(el => { window.liveList = el; el.scrollTop = 805; });
    const position = () => list.evaluate(el => [el === window.liveList, el.scrollTop, el.scrollLeft, document.activeElement.dataset.car]);
    const start = await position();
    assert.equal(start[1], 805);
    assert(start[3]);
    await page.evaluate(() => { pending.ok(); window.pending = null; });
    await page.waitForFunction(() => !busy());
    assert.deepEqual(await position(), start);
    await page.locator('.st-car').nth(15).click();
    await page.waitForFunction(() => !!window.pending);
    await list.evaluate(el => el.scrollTop = 992);
    const picked = await position();
    assert.equal(picked[1], 992);
    await page.evaluate(() => { pending.fail(new Error('simulated unavailable model')); window.pending = null; });
    await page.waitForFunction(() => !busy());
    assert.deepEqual(await position(), picked);
    assert.equal(await page.locator('.st-stage img[data-ge-art]').count(),1);
    assert.equal(await page.locator('.st-stage canvas').count(),0);
    if (process.env.SG_SHOTS) await page.screenshot({path:path.join(process.env.SG_SHOTS,'artwork.png')});
    await page.setViewportSize({width: 540, height: 740});
    await list.evaluate(el => el.scrollLeft = 630);
    const narrow = await position();
    assert.equal(narrow[2], 630);
    await page.evaluate(() => refreshStudio());
    assert.deepEqual(await position(), narrow);
    // A repeat refresh should not construct discarded copies of the live vehicle cards.
    const parsedCards = await page.evaluate(() => {
      const proto=Element.prototype, desc=Object.getOwnPropertyDescriptor(proto,'innerHTML');
      let cards=0;
      Object.defineProperty(proto,'innerHTML',{...desc,set(text) {
        if (typeof text==='string' && text.includes('class="st-cars"')) cards++;
        desc.set.call(this,text);
      }});
      try { refreshStudio(); } finally { Object.defineProperty(proto,'innerHTML',desc); }
      return cards;
    });
    assert.equal(parsedCards,0);
    assert.deepEqual(await position(),narrow);
    assert.equal(await page.locator('.st-car[aria-pressed=true]').getAttribute('data-car'),picked[3]);
    if (await page.evaluate(() => busy())) {
      await page.waitForFunction(() => !!window.pending);
      await page.evaluate(() => { pending.ok(); window.pending = null; });
      await page.waitForFunction(() => !busy());
    }
    // Keep an old request pending while the picker switches cars.
    await page.locator('.st-car').nth(8).click();
    await page.waitForFunction(() => !!window.pending);
    await page.evaluate(() => { window.previousLoad = pending; });
    const finder = page.locator('[data-act="st-find-car"]');
    const picker = page.locator('dialog.st-finder');
    const entry = picker.locator('[data-pick-car]:visible');
    const search = picker.locator('input[type="search"]');
    const saved = await page.evaluate(() => snapshot());
    await finder.click({timeout: 2000});
    assert.equal(await entry.count(), 33);
    if (process.env.SG_SHOTS) await page.screenshot({path: path.join(process.env.SG_SHOTS, 'vehicles.png')});
    await picker.locator('[name=edited]').check();
    assert.equal(await entry.count(), 0);
    await picker.locator('[name=edited]').uncheck();
    await picker.locator('[name=scope]').selectOption('car');
    assert.equal(await entry.count(), 1);
    await picker.locator('[name=scope]').selectOption('g:home');
    assert.equal(await entry.count(), 32);
    await picker.locator('[name=cls]').selectOption('Sports');
    assert.equal(await entry.count(), 32);
    await picker.locator('[data-clear]').click();
    assert(await search.evaluate(el => el === document.activeElement));
    await search.fill('comet7 SPORTS');
    assert.equal(await entry.count(), 33);
    await picker.locator('[name=owner]').selectOption('jason');
    assert.equal(await entry.count(), 1);
    await search.fill('unknown');
    assert.equal(await entry.count(), 0);
    await picker.locator('[data-clear]').click();
    assert.equal(await entry.count(), 33);
    await picker.locator('[data-star]').nth(2).click();
    await picker.locator('[name=favourites]').check();
    assert.equal(await entry.count(), 1);
    await page.keyboard.press('Escape');
    await picker.waitFor({state: 'detached'});
    assert.equal(await page.evaluate(() => snapshot()), saved);
    assert(await finder.evaluate(el => el === document.activeElement));
    await finder.click();
    await picker.locator('[name=favourites]').check();
    assert.equal(await entry.count(), 1);
    await entry.click();
    assert.equal(await page.locator('.st-car[aria-pressed=true]').getAttribute('data-car'), 'v:00001003');
    assert(await page.evaluate(() => previousLoad.signal.aborted), 'previous vehicle load still active');
    await page.waitForFunction(() => window.pending && pending !== previousLoad, null, {timeout: 3000});
    await page.evaluate(() => previousLoad.ok());
    assert(await page.evaluate(() => busy() && !pending.signal.aborted));
    await page.evaluate(() => pending.fail(new Error('synthetic unavailable model')));
    await page.waitForFunction(() => !busy(), null, {timeout: 3000});
    // A mesh can finish between pointer down and up, especially on first open.
    await page.setViewportSize({width:1680, height:940});
    for (const cat of ['car','lights','body']) {
      const button = page.locator('.st-rail [data-cat="'+cat+'"]');
      await button.hover();
      await page.mouse.down();
      await page.evaluate(() => refreshStudio());
      await page.mouse.up();
      assert.equal(await button.getAttribute('aria-pressed'),'true','lost '+cat+' click during refresh');
    }
    // A model finishing must not bounce a scrolled category rail back to the top.
    await page.setViewportSize({width: 1024, height: 768});
    const rail = page.locator('.st-rail');
    const constrained = await page.addStyleTag({content: '.st .st-rail { max-height: 78px; }'});
    const railY = await rail.evaluate(el => {
      el.scrollTop = 42;
      return el.scrollTop;
    });
    assert.equal(railY, 42);
    await page.evaluate(() => refreshStudio());
    assert.equal(await rail.evaluate(el => el.scrollTop), railY);
    await constrained.evaluate(el => el.remove());
    for (const skin of ['sg', 'mymods']) {
      await page.evaluate(skin => look(skin), skin);
      await page.waitForFunction(skin => Array.from(document.styleSheets).some(sheet =>
        sheet.href?.endsWith(skin === 'sg' ? '/mm-studio.css' : '/mm-studio-mymods.css') && !sheet.disabled), skin);
      for (const [width, height, size] of [[320, 660, 100], [1280, 720, 100], [1024, 768, 200]]) {
        await page.setViewportSize({width, height});
        const issues = await page.evaluate(async size => {
          document.documentElement.style.fontSize = size + '%';
          const name = 'Pfister Comet Retro Cabriolet Limited Competition Edition';
          document.querySelectorAll('.st-title b, .st-car-n').forEach(el => { el.textContent = name; });
          await document.fonts.ready;
          const problems = [];
          for (const el of document.querySelectorAll('.st-top, .st-title b, .st-top button, .st-car-n')) {
            const rect = el.getBoundingClientRect();
            if (!rect.width && el.matches('.st-car-n')) continue;
            if (el.matches('.st-car-n')) {
              const card = el.closest('.st-car').getBoundingClientRect();
              if (el.parentElement.getBoundingClientRect().bottom > card.bottom + 1) problems.push('overlap');
            }
            if (!rect.width || rect.left < -1 || rect.right > innerWidth + 1 ||
                el.scrollWidth > el.clientWidth + 2) problems.push(el.className || el.tagName);
          }
          return [...new Set(problems)];
        }, size);
        assert.deepEqual(issues, [], skin + ' ' + width + ' ' + size + '% ' + issues);
      }
    }
    const prior = await page.evaluate(()=>snapshot());
    await page.evaluate(()=>breakHQ());
    await page.waitForFunction(()=>!busy(),null,{timeout:3500}).catch(async e=>{
      console.log(await page.evaluate(()=>[window.loads,window.inspectFallback?.()]),errors);
      throw e;
    });
    await page.evaluate(()=>refreshStudio());
    assert.deepEqual(await page.evaluate(()=>loads),['hq','standard']);
    assert.match(await page.locator('.st-msg').innerText(),/standard model/i);
    assert.equal(await page.evaluate(()=>snapshot()),prior);
    if (process.env.SG_SHOTS) await page.screenshot({path:path.join(process.env.SG_SHOTS,'fallback.png')});
    await page.locator('[data-act=ge-retry]').click({timeout:3000});
    await page.waitForFunction(()=>!busy(),null,{timeout:3500}).catch(async e=>{
      console.log(await page.evaluate(()=>[window.loads,window.inspectFallback?.()]),errors);
      throw e;
    });
    assert.deepEqual(await page.evaluate(()=>loads),['hq','standard','hq','standard']);
    assert.equal(await page.evaluate(()=>seedFinder()[0][2]),false,'Failed HQ body must not count as available');
    const rows = await page.evaluate(() => seedFinder(true));
    assert.deepEqual(rows[0], ['jason', false, true]);
    assert.deepEqual(rows.map((r, i) => r[1] ? i : -1).filter(i => i >= 0), [4]);
    assert.deepEqual(errors, []);
    console.log('Stored vehicle, delayed copy, permission fallback, retry and Studio list checks passed.');
  } finally { await browser.close(); }
})().catch(err => { console.error(err); process.exitCode = 1; });

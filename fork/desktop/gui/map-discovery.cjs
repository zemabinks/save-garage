// Browse the packaged 3D map without a save, network or teleport action.
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const {chromium}=require('playwright-core');
const ui=path.resolve(__dirname,'../../../ui');
const base='http://127.0.0.1:8123';
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.SG_CHROMIUM,args:['--enable-unsafe-swiftshader']});
  try {
    const page=await browser.newPage({viewport:{width:1250,height:800},reducedMotion:'reduce'});
    page.setDefaultTimeout(7500);
    const errors=[];
    page.on('pageerror',e=>{errors.push(e.message); console.error(e.message);});
    await page.route('**/*',route=>{
      const u=new URL(route.request().url());
      if (u.origin!==base) return route.abort();
      if (u.pathname==='/') return route.fulfill({contentType:'text/html',body:`<!doctype html><meta charset="utf-8">
        <link rel="stylesheet" href="map3d/map3d.css"><div id="h" style="position:absolute;inset:0"></div>
        <script type="module">
        import {createMap3d} from './map3d/map3d.js';
        window.actions=[];
        const action=(...args)=>window.actions.push(args);
        window.ctl=await createMap3d(document.querySelector('#h'),{mode:'app',dataBase:'map/',on:new Set(['cards']),
          onTeleport:action,onPick:action,onSpot:action});
        </script>`});
      const file=path.resolve(ui,'.'+u.pathname);
      return file.startsWith(ui+path.sep) && fs.statSync(file,{throwIfNoEntry:false})?.isFile()
        ? route.fulfill({path:file}) : route.fulfill({status:404,body:''});
    });
    await page.goto(base);
    await page.waitForFunction(()=>window.ctl!=null,null,{timeout:30000});
    const capture=async name=>{ if(process.env.SG_SHOTS) await page.screenshot({path:path.join(process.env.SG_SHOTS,name+'.png')}); };
    await capture('map');
    const section=page.locator('.lm3-interiors');
    assert.equal(await section.count(),1);
    await section.locator('summary').click();
    const select=section.locator('select'), rows=section.locator('[data-building]');
    assert.equal(await rows.count(),6);
    await select.selectOption('apt');
    const ids=async()=>rows.evaluateAll(nodes=>nodes.map(n=>n.dataset.interiorId));
    const first=await ids();
    await section.locator('[data-act="building-next"]').click();
    const second=await ids();
    assert.equal(new Set([...first,...second]).size,12);
    await section.locator('[data-act="building-prev"]').click();
    assert.deepEqual(await ids(),first);
    await select.selectOption('club');
    assert.equal(await rows.count(),5);
    assert(await section.locator('[data-act="building-next"]').isDisabled());
    await capture('interiors');
    await rows.first().click();
    assert.deepEqual(await page.evaluate(()=>window.actions),[]);
    assert(await page.locator('[data-cat-on="cards"]').isChecked());
    await page.setViewportSize({width:375,height:720});
    await page.locator('.lm3-menu').click();
    await section.locator('select').selectOption('garage');
    assert.equal(await rows.count(),6);
    assert(await section.evaluate(e=>e.scrollWidth<=e.clientWidth+1));
    await rows.first().click();
    assert.equal(await page.locator('.lm3-panel').getAttribute('data-stop'),'peek');
    assert.deepEqual(await page.evaluate(()=>window.actions),[]);
    assert.deepEqual(errors,[]);
    console.log('Map building filters, paging and camera-only selection passed at desktop and mobile widths.');
  } finally {await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});

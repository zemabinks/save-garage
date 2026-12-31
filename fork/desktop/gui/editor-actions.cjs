// Offline interaction test. Load the real editor with synthetic slots instead of starting polling.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {chromium} = require('playwright-core');
const ui = path.resolve(__dirname, '../../../ui');
const src = fs.readFileSync(path.join(ui, 'app.js'), 'utf8');
const boot = src.lastIndexOf('  takeCarry();');
assert(boot > 0);
function fixture() {
  const slot = {file:'sdimg_SAVEDATASARC0003', inner:'SARC0003', subtitle:'A Day at the Beach', savedAt:1697040000, items:[]};
  S.state = {version:'1.67.0', hasSession:true, selectionId:'session-a', job:{status:'idle'}, console:{}, paired:true,
    garlic:{signedIn:true}, slots:[slot], platform:{source:'ps5'}};
  S.slot = slot.file;
  S.tab = 'money';
  S.manualView = S.shownView = 'edit';
  window.editor = {S,slot,m3dModule,ofEquipment,library:()=>creations(slot),
    emergency(garage,key,on) {
      S.tab='garage'; S.ga.sub='merge'; S.ga.exp=on;
      S.garage[slot.file]=garage;
      Object.assign(ST,{on:true,cat:'lights',tips:false});
      S.ga.ge.sel='v:'+key;
      editor.paint();
    },
    garageChanges:()=>gaEdit(gaDraft(slot.file)),
    weapons(){
      const weapons=[{inv:0,label:'Machete',name:'weaponspec_melee_machete_default',id:'ed6e6008',location:'stored'},
        {inv:1,label:'Machete',name:'weaponspec_melee_machete_default',id:'ed6e6008',location:'carried'},
        {inv:1,label:'Hillinger Heathen',name:'weaponspec_pistol_1',id:'1cdd313e',location:'stored'},
        {inv:0,id:'1234abcd'}];
      main.innerHTML=weaponInventory(slot,weapons);
      filterInventory(main.querySelector('.mg3-carried'));
    },
    regions(){
      S.world[slot.file]={fog:{regions:12,missing:4,known:16,mapTotal:16,visited:1,visitedMissing:2,
        namedRegions:[{key:'capri',name:'Capri',revealed:false,visited:false},
          {key:'ambrosia',name:'Ambrosia',revealed:true,visited:false},
          {key:'grayson',name:'Grayson',revealed:true,visited:true},
          {key:'belpoint',name:'Bel Point',revealed:false,visited:null},
          {key:'bonanza',name:'Bonanza',revealed:false,visited:false}],leaveDefault:'capri'}};
      main.innerHTML='<div class="pp3">'+mapGroup(slot)+'</div>';
    },
    clock(){
      S.world[slot.file]={clock:{year:2026,month:7,day:19,hour:9,minute:37}};
      main.innerHTML=worldClock(S.world[slot.file].clock,this.draft.world);
    },characterPresets,renderPending,viewEdit,sectionNav,dirty, draft:draftOf(slot.file),
    paint(){ main.innerHTML = viewEdit(); renderPending(); },
    stage(){ this.draft.money.bank = {label:'Bank',inv:1,idx:1,value:20,newValue:40}; renderPending(); }};
  renderRoute();
  editor.paint();
  window.historyDemo = () => {
    main.innerHTML='<section><div data-local-recent class="local-recent"></div></section>';
    return showRecent(main.querySelector('[data-local-recent]'));
  };
  window.privacyDemo = () => {
    S.consoles=[{name:'Secret PS5',host:'192.168.3.92',firmware:'12.00'}];
    S.ipTyped='192.168.3.92';
    main.innerHTML=viewPSConnect() + accountPicker([{id:'fake',name:'PrivatePSN'}]) +
      savesWhere({savesFolder:'/Users/Secret/Downloads'}) +
      pbWhere({account:'PrivateXbox',folder:'/Users/Secret/Home',live:['Private queue']}) +
      logBlock({log:[{m:'Private diagnostics'}]}) + '<div data-w3d-host><canvas></canvas></div>';
    main.querySelector('.log').open=true;
  };
  window.fleet = () => {
    S.tab = 'garage'; S.ga.sub = 'mine'; S.ga.exp = true;
    const live = {key:'00001000',guid:'0000000000001000',radioEdit:true,radio:'00000000', where:'storage', storage:'personal', owner:'lucia', model:'440851d8',
      conditionEdit:true, condition:{damaged:true, fuel:.25, dirt:.5}, repairCost:400,
      conditionLevels:{fuelLevel:{min:0,max:1,value:.25},dirtLevel:{min:.3,max:.75,value:.5}}};
    const parked = {...live, key:'00001002',guid:'0000000000001002',radioEdit:false, where:'garage', spotId:'bay', condition:null,
      conditionEdit:false, conditionWhy:'parked', conditionLevels:undefined};
    S.garage[slot.file] = {vehicles:[live, {...live,key:'00001001',guid:'0000000000001001',owner:'jason'},parked],
      radioStations:[{id:'00000000',label:'Radio off'},{id:'c93a6878',label:'V-Rock'},{id:'6c585bec',label:'Emotion 98.3'}],
      properties:[], spots:[{id:'bay',property:'home',index:0}], mods:{},
      catalogue:[{model:live.model, name:'comet7', class:'Sports', label:'Comet'}]};
    window.stationEdit = () => gaEdit(gaDraft(slot.file));
    window.stationCopy = same => { const d={}; gaMerge(d,stationEdit(),same); return gaEdit(d.garage); };
    window.singleStation = () => main.insertAdjacentHTML('beforeend',gaRadioCtl(slot.file,live));
    window.fleetReview = () => gaReview(slot.file);
    window.disableExperimental = () => gaExpOff(slot.file);
    window.conditions = () => gaDraft(slot.file).condition;
    editor.paint();
  };
}
const app = src.slice(0,boot) + '(' + fixture.toString() + ')();})();';
(async () => {
  const browser = await chromium.launch(process.env.SG_CHROMIUM ? {executablePath:process.env.SG_CHROMIUM,args:process.env.SG_CREATION_VIEW?['--enable-unsafe-swiftshader']:[]} : {channel:'chrome'});
  try {
    const page = await browser.newPage({viewport:{width:1280,height:720},reducedMotion:'reduce'});
    page.setDefaultTimeout(4500);
    const errors = [], downloads = [];
    page.on('pageerror', e => { errors.push(e.message); console.error(e.stack); });
    // Exercise the original tab rail and overview shortcuts explicitly.
    await page.addInitScript(() => {
      localStorage.setItem('save-garage-design','default');
      localStorage.setItem('sg-car-models-offered','1');
    });
    const base = 'http://127.0.0.1:8123';
    await page.route('**/*', async route=>{
      const u = new URL(route.request().url());
      if (u.origin !== base) return route.abort();
      if (u.pathname === '/app.js') return route.fulfill({contentType:'text/javascript',body:app});
      if (u.pathname === '/api/local-file') {
        downloads.push(Object.fromEntries(u.searchParams));
        return route.fulfill({contentType:'application/octet-stream',body:'synthetic'});
      }
      if (u.pathname.startsWith('/api/')) return route.fulfill({json:{}});
      const file = path.resolve(ui,'.'+(u.pathname === '/' ? '/index.html' : u.pathname));
      return file.startsWith(ui+path.sep) && fs.statSync(file,{throwIfNoEntry:false})?.isFile()
        ? route.fulfill({path:file}) : route.fulfill({status:404,body:''});
    });
    await page.goto(base);
    await page.evaluate(()=>document.fonts.ready);
    if (process.env.SG_CREATION_VIEW) {
      await require('./creation-showroom.cjs')(page); assert.deepEqual(errors,[]); return;
    }
    if (process.env.SG_EMERGENCY_ONLY) {
      await require('./emergency.cjs')(page); assert.deepEqual(errors,[]); return;
    }
    if (process.env.SG_LIBRARY_ONLY) {
      await require('./creations.cjs')(page); assert.deepEqual(errors,[]); return;
    }
    if (process.env.SG_BALANCES_ONLY) {
      await page.evaluate(()=>{
        editor.slot.items=[
          {kind:'bank',inv:0,idx:1,value:150,max:10000,spendable:150},
          {kind:'cash',inv:1,idx:1,value:20,max:500},
          {kind:'pending',inv:0,idx:2,value:1234,max:5000,entries:3,noSender:1}
        ];
        editor.paint();
      });
      const summary=page.locator('.mx-balances summary');
      await summary.click();
      assert.equal(await summary.locator('.fig').textContent(),'$170');
      assert.match(await page.locator('.mx-balances').textContent(),/1 \/ 3/);
      if (process.env.SG_SHOTS) await page.screenshot({path:path.join(process.env.SG_SHOTS,'balances.png')});
      await page.setViewportSize({width:375,height:720});
      await page.evaluate(async()=>{ SGAppearance.chooseSize('150'); await SGI18N.setLang('de',false); editor.paint(); });
      await summary.waitFor();
      if (!await summary.evaluate(el=>el.parentElement.open)) await summary.click();
      await summary.evaluate(el=>el.scrollIntoView({block:'start',behavior:'instant'}));
      await page.evaluate(()=>document.fonts.ready);
      assert(await page.locator('.mx-balances').evaluate(el=>el.scrollWidth<=el.clientWidth+1));
      assert(await summary.evaluate(el=>el.scrollWidth<=el.clientWidth+1));
      if (process.env.SG_SHOTS) await page.screenshot({path:path.join(process.env.SG_SHOTS,'balances-de.png')});
      assert.deepEqual(errors,[]); return;
    }
    await require('./character-presets.cjs')(page);
    if (process.env.SG_PRESETS_ONLY) { assert.deepEqual(errors,[]); return; }
    await page.evaluate(()=>editor.clock());
    const setTime=h=>page.locator('[data-act="world-time"][data-hour="'+h+'"]').click();
    const world=()=>page.evaluate(()=>editor.draft.world);
    const rewind=page.locator('[data-clock-rewind]');
    assert.equal(await rewind.count(),1);
    assert(await rewind.isHidden());
    await page.fill('#w-min','36');
    assert(await rewind.isVisible());
    await page.fill('#w-min','60');
    assert(await rewind.isHidden());
    await setTime('0');
    assert(await rewind.isVisible());
    if (process.env.SG_SHOTS) await page.screenshot({path:path.join(process.env.SG_SHOTS,'earlier.png')});
    assert.deepEqual(await world(),{time:{hour:0,minute:0}});
    await setTime('18');
    assert(await rewind.isHidden());
    assert.equal(await page.inputValue('#w-hour'),'18');
    assert.equal(await page.inputValue('#w-min'),'00');
    await page.fill('#w-min','24');
    assert.deepEqual(await world(),{time:{hour:18,minute:24}});
    await page.fill('#w-hour','25');
    assert.deepEqual(await world(),{});
    await page.fill('#w-min','13');
    assert.deepEqual(await world(),{});
    await setTime('6');
    assert.deepEqual(await world(),{time:{hour:6,minute:0}});
    assert.equal(await page.locator('#w-hour').getAttribute('aria-invalid'),'false');
    await setTime('reset');
    assert(await rewind.isHidden());
    assert.deepEqual(await world(),{});
    assert.equal(await page.inputValue('#w-min'),'37');
    assert.deepEqual(await page.evaluate(()=>editor.S.world[editor.slot.file].clock),{year:2026,month:7,day:19,hour:9,minute:37});
    await page.reload();
    await page.evaluate(()=>editor.regions());
    const regions=page.locator('.world-regions');
    assert.equal(await regions.count(),1);
    await regions.locator('summary').click();
    assert.equal(await regions.locator('[data-region-pick]').count(),2);
    await regions.locator('select').selectOption('unvisited');
    assert.equal(await regions.locator('li:visible').count(),3);
    await regions.locator('input').fill('Bon');
    assert.equal(await regions.locator('li:visible').count(),1);
    await regions.locator('li:visible button').click();
    assert.equal(await page.inputValue('#w-fog-leave'),'bonanza');
    assert.deepEqual(await world(),{});
    await page.reload();
    await page.evaluate(()=>editor.weapons());
    const inv=page.locator('.mg3-carried');
    await inv.locator('summary').click();
    const invRows=inv.locator('[data-weapon-id]:visible');
    assert.equal(await invRows.count(),4);
    await inv.locator('[data-weapon="location"]').selectOption('stored');
    assert.equal(await invRows.count(),2);
    await inv.locator('[data-weapon="inv"]').selectOption('0');
    assert.equal(await invRows.count(),1);
    assert.match(await invRows.innerText(),/Lucia.*In storage/);
    await inv.locator('[data-weapon="category"]').selectOption('0');
    assert.equal(await invRows.count(),0);
    await inv.locator('[data-weapon="category"]').selectOption('');
    await inv.locator('[data-weapon="location"]').selectOption('');
    await inv.locator('[data-weapon="q"]').fill('0X1234ABCD');
    assert.match(await invRows.innerText(),/Location unknown/);
    await page.evaluate(()=>editor.weapons());
    assert.equal(await inv.locator('[data-weapon="inv"]').inputValue(),'0');
    assert.equal(await inv.locator('[data-weapon="q"]').inputValue(),'0X1234ABCD');
    assert.deepEqual(await world(),{});
    await page.reload();
    const wheel = await page.evaluate(() => {
      const area = document.createElement('section');
      const view = {lucia:[{group:'hats',number:1,item:'00000023'},{group:'hats',number:2,item:null}],
        jason:[{group:'masks',number:1,item:'ffffffff'}]};
      area.innerHTML = editor.ofEquipment(view,'lucia');
      return {text:area.textContent, writes:area.querySelectorAll('button,input,[data-action]').length,
        missing:editor.ofEquipment(null,'lucia'), other:editor.ofEquipment(view,'jason')};
    });
    assert.match(wheel.text,/00000023/);
    assert.match(wheel.text,/Empty/);
    assert.doesNotMatch(wheel.text,/ffffffff/);
    assert.match(wheel.other,/ffffffff/);
    assert.equal(wheel.missing,'');
    assert.equal(wheel.writes,0);
    assert.deepEqual(errors,[]);
    const q=s=>page.locator(s);
    const shot=async n=>{if(process.env.SG_SHOTS) await page.screenshot({path:path.join(process.env.SG_SHOTS,n+'.png')});};
    const addr='123456ABCDEF', session='20260710-120000', recovery=session+'/'+'b'.repeat(24);
    const entries = {console:addr, sessions:[session], sent:[session], recoveries:[{id:recovery,date:session,created:1783771200}]};
    const library = {capacity:{limit:0,revision:''},history:{},files:[{id:'a'.repeat(24),name:'SARC0001',platform:'xbox',size:8192,modified:1783857600,checkpoint:{original:false,changes:['cash'],revision:'c'.repeat(24)}}]};
    await page.route('**/api/local-history', route=>route.fulfill({json:entries}));
    await page.route('**/api/local-library', route=>route.fulfill({json:library}));
    await page.route('**/api/local-history-note', route=>{
      const {id,...fields}=route.request().postDataJSON();
      library.history[id]={...fields,version:'1'.repeat(24)};
      return route.fulfill({json:library.history[id]});
    });
    await page.evaluate(()=>historyDemo());
    await page.route('**/api/local-checkpoint-limit',route=>{
      assert.deepEqual(route.request().postDataJSON(),{limit:10,revision:''});
      return route.fulfill({json:{limit:10,revision:'a'.repeat(24)}});
    });
    const quota=q('.history-storage');
    await quota.locator('summary').click();
    await quota.locator('input').fill('10');
    await quota.locator('button').click();
    await quota.locator('summary',{hasText:'1 / 10'}).waitFor();
    await shot('checkpoint-storage');
    await quota.locator('summary').click();
    const results=q('.local-recent > .dl-list').first(), selects=q('.history-controls select');
    const search=q('.history-controls input');
    await selects.last().selectOption('old');
    assert.deepEqual(await results.locator('[data-act=local-delete]').evaluateAll(list=>list.map(b=>b.dataset.kind)),
      ['download','recovery','edited']);
    await selects.last().selectOption('new');
    assert.match(await results.locator(':scope > li').first().innerText(),/SARC0001/);
    await selects.first().selectOption('checkpoint');
    assert.equal(await results.locator(':scope > li:visible').count(),1);
    const copyRequests=[];
    await page.route('**/api/local-checkpoint-export',route=>{
      copyRequests.push(route.request().postDataJSON());
      if(copyRequests.length===1)return route.fulfill({status:409,json:{error:'selection_changed'}});
      if(copyRequests.length===3)return route.fulfill({contentType:'application/octet-stream',body:Buffer.alloc(8192)});
      return route.fulfill({contentType:'application/octet-stream',body:'synthetic'});
    });
    const copyButtonInHistory=results.locator('.history-export');
    assert.equal(await copyButtonInHistory.count(),1);
    await copyButtonInHistory.click();
    const confirmCopy=q('dialog.history-export-dialog');
    await confirmCopy.waitFor();
    assert.match(await confirmCopy.innerText(),/decrypted/i);
    await page.keyboard.press('Escape');
    assert.equal(copyRequests.length,0);
    await copyButtonInHistory.click();
    await shot('export-checkpoint');
    await confirmCopy.locator('[type=submit]').click();
    await confirmCopy.locator('[role=alert]:visible').waitFor();
    await confirmCopy.locator('[type=submit]').click();
    await confirmCopy.locator('[role=alert]:visible').waitFor();
    assert.equal(copyRequests.length,2,'A truncated file must not start a download');
    const exportedCopy=page.waitForEvent('download');
    await confirmCopy.locator('[type=submit]').click();
    const received=await exportedCopy;
    assert.equal(received.suggestedFilename(),'SARC0001');
    await received.delete();
    await confirmCopy.waitFor({state:'detached'});
    assert.deepEqual(copyRequests,[0,1,2].map(()=>({id:'a'.repeat(24),name:'SARC0001',revision:'c'.repeat(24)})));
    assert.equal(await page.evaluate(()=>editor.S.state.selectionId),'session-a');
    assert.equal(await selects.first().inputValue(),'checkpoint');
    await results.locator('details > summary').click();
    assert.match(await results.innerText(),/cash/);
    await results.locator('details > summary').click();
    await selects.first().selectOption('');
    await search.fill('xbox');
    assert.equal(await results.locator(':scope > li:visible').count(),1);
    await search.fill('');
    await results.locator(':scope > li').nth(1).locator('.history-note').click();
    await q('.history-dialog input[name=label]').fill('My recovery <em>copy</em>');
    await q('.history-dialog textarea').fill('Review again');
    await q('.history-dialog input[type=checkbox]').check();
    await q('.history-dialog [type=submit]').click();
    await q('.history-dialog').waitFor({state:'detached'});
    assert(library.history[addr+'/'+recovery].protected);
    assert.equal(await results.locator('[data-act=local-delete]:disabled').count(),2);
    assert.equal(await results.locator('em').count(),0);
    assert.equal(await results.locator('.dl-tag.sent').count(),1);
    assert.equal(await results.locator('.dl-card[data-sent=true]').count(),2);
    await shot('history');
    await selects.first().selectOption('protected');
    assert.equal(await results.locator(':scope > li:visible').count(),1);
    await selects.first().selectOption('');
    await search.fill('review again');
    assert.equal(await results.locator(':scope > li:visible').count(),1);
    await search.fill('');
    await page.setViewportSize({width:360,height:800});
    await shot('history-narrow');
    assert(await page.evaluate(()=>document.documentElement.scrollWidth <= innerWidth));
    await page.setViewportSize({width:1280,height:720});
    await selects.last().selectOption('');
    assert.equal(await q('.dl-more .dl-list .history-note').count(),2);
    await page.evaluate(()=>historyDemo());
    await q('.history-note').first().waitFor();
    assert.equal(await q('[data-act=local-delete]:disabled').count(),2);
    await page.reload();
    const privacy = id => q('[name=ap-privacy][value="'+id+'"]');
    await q('#ap-pill').click();
    await privacy('enabled').check();
    await privacy('titles').check();
    await privacy('characters').check();
    await shot('privacy');
    await q('#ap-close').click();
    assert(!/A Day at the Beach/.test(await q('body').innerText()));
    await page.reload();
    assert(!/A Day at the Beach/.test(await q('body').innerText()));
    await page.evaluate(()=>privacyDemo());
    const sensitive = /Secret PS5|192\.168\.3\.92|PrivatePSN|PrivateXbox|Users\/Secret|Private queue|Private diagnostics/;
    assert.doesNotMatch(await q('body').innerText(),sensitive);
    assert.equal(await q('[data-act=pick]').getAttribute('data-host'),'192.168.3.92');
    assert.equal(await q('#ip').inputValue(),'192.168.3.92');
    assert.equal(await q('canvas').first().isVisible(),false);
    const payload = await page.evaluate(async () => {
      const field = document.querySelector('#ip');
      field.closest('details').open = true;
      field.focus(); field.select();
      const clip = new DataTransfer();
      field.dispatchEvent(new ClipboardEvent('copy',{bubbles:true,cancelable:true,clipboardData:clip}));
      const report = SGForkFeedback.prepare({version:'1.67.0',view:'connect',platform:'MacIntel',
        code:'pair_failed',stage:'connecting',log:field.value},{pair_failed:{}});
      let copied;
      Object.defineProperty(navigator,'clipboard',{value:{writeText:async text=>{copied=text;}}});
      await SGForkFeedback.copy(report,document.createElement('button'),()=> '');
      return {mask:getComputedStyle(field).webkitTextSecurity,field:clip.getData('text/plain'),report,copied};
    });
    assert.equal(payload.mask,'disc');
    assert.equal(payload.field,'•••');
    assert.equal(payload.copied,payload.report.text);
    assert.doesNotMatch(JSON.stringify(payload),/pair_failed|connecting|macOS|192\.168/);
    await q('#ap-pill').click();
    await privacy('accounts').uncheck();
    await q('#ap-close').click();
    assert.match(await q('body').innerText(),/PrivatePSN/);
    assert.doesNotMatch(await q('body').innerText(),/Secret PS5/);
    await q('#ap-pill').click();
    await privacy('enabled').uncheck();
    await q('#ap-close').click();
    assert.match(await q('body').innerText(),/Secret PS5/);
    assert.match(await q('body').innerText(),/Private diagnostics/);
    assert.match(await q('body').innerText(),/Private queue/);
    assert.match(await q('body').innerText(),/Secret\/Downloads/);
    await page.reload();
    assert.match(await q('body').innerText(),/A Day at the Beach/);
    const metrics=()=>page.evaluate(()=>{
      const bar=document.querySelector('#pending'), nav=document.querySelector('.edit-nav'), mast=document.querySelector('#mast');
      return {bar:bar.offsetHeight,header:nav.offsetHeight,mast:mast.offsetHeight, width:document.documentElement.scrollWidth,
        reserved:getComputedStyle(document.documentElement).getPropertyValue('--bar-h'), exports:document.querySelectorAll('[data-act="local-export"]').length};
    });
    console.log('clean',await metrics());
    await shot('clean');
    await page.evaluate(()=>editor.stage());
    console.log('edited',await metrics());
    await shot('edited');
    await page.evaluate(()=>{delete editor.draft.money.bank;editor.renderPending();});
    assert.equal(await q('.edit-nav [data-act="local-export"]').count(),1);
    assert.equal(await q('#pending').isVisible(),false);
    for (const width of [320,390]) {
      await page.setViewportSize({width,height:760});
      await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));
      assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'step progress must stay within the page');
      const sections=q('[data-act=section-list]');
      const tabs=q('.edit-nav [role=tab]');
      assert.equal(await q('.edit-nav [role=tab]:visible').count(),1,'compact rail keeps the active section visible');
      await sections.press('Enter');
      assert.equal(await q('.edit-nav [role=tab]:visible').count(),await tabs.count());
      await sections.press('Space');
      await q('.edit-nav [aria-selected=true]').press('End');
      assert(await tabs.last().evaluate(b=>b===document.activeElement));
      assert.equal(await sections.getAttribute('aria-expanded'),'true');
      await page.keyboard.press('Home');
      assert(await tabs.first().evaluate(b=>b===document.activeElement));
      await sections.click();
      assert.equal(await sections.getAttribute('aria-expanded'),'false');
    }
    // A tall pending bar must leave the form usable on a short screen. A deliberate
    // expansion persists and a question always wins over a folded summary.
    await page.setViewportSize({width:320,height:560});
    await page.evaluate(()=>editor.stage());
    const smallToggle=q('#pending .pending-fold');
    assert.equal(await smallToggle.getAttribute('aria-expanded'),'false');
    assert((await metrics()).bar<105);
    await smallToggle.press('Enter');
    await page.evaluate(()=>editor.renderPending());
    assert.equal(await smallToggle.getAttribute('aria-expanded'),'true');
    assert(await q('#pending [data-act=save]').isVisible());
    await smallToggle.click();
    await page.evaluate(()=>{editor.S.saveAsk={file:editor.slot.file,kind:'risky'};editor.renderPending();});
    assert(await q('#pending [data-act="sv3-ask-no"]').isVisible());
    await q('[data-act="sv3-ask-no"]').click();
    await page.evaluate(()=>{delete editor.draft.money.bank;editor.renderPending();});
    await page.setViewportSize({width:1280,height:720});
    const exp = q('.edit-nav [data-act="local-export"]');
    const find = q('.edit-nav [data-act="find-open"]');
    await find.press('Enter');
    await q('#find-q').fill('Money');
    assert(await q('#find-list [data-find-i]').count());
    await page.keyboard.press('Escape');
    if (await q("#find-dialog").isVisible()) await page.keyboard.press("Escape");
    await q('#find-dialog').waitFor({state:'hidden'});
    assert(await find.evaluate(b=>b===document.activeElement));
    await page.keyboard.press('Control+k');
    await q('#find-dialog').waitFor();
    await q('[data-find-close]').click();
    const download = async button=>{
      const file = page.waitForEvent('download');
      await button.click();
      assert.equal((await file).suggestedFilename(),'SARC0003');
      assert.deepEqual(downloads.at(-1),{selectionId:'session-a',slot:'sdimg_SAVEDATASARC0003'});
    };
    await download(exp);
    await page.evaluate(()=>editor.stage());
    await exp.click();
    assert.equal(await q('#export-question + p + .dialog-actions button').count(),3);
    const answer=value=>q('dialog[open] [value="'+value+'"]').click();
    await answer('cancel');
    await exp.click();
    await download(q('dialog[open] [value="last"]'));
    assert(await page.evaluate(()=>editor.dirty(editor.slot)));
    for(const field of ['selectionId','slot']) {
      await exp.click();
      await page.evaluate(field=>{(field==='slot'?editor.S:editor.S.state)[field]='changed';},field);
      await answer('last');
      await q('#export-question').waitFor({state:'detached'});
      await page.evaluate(()=>{editor.S.slot=editor.slot.file;editor.S.state.selectionId='session-a';});
    }
    assert.equal(downloads.length,2);
    await page.evaluate(()=>{const e=editor;e.slot.decrypt='waiting';});
    assert(!(await page.evaluate(()=>editor.sectionNav('money'))).includes('local-export'));
    await page.evaluate(()=>{delete editor.slot.decrypt;editor.S.editorPreview=true;});
    assert(!(await page.evaluate(()=>editor.sectionNav('money'))).includes('local-export'));
    await page.evaluate(()=>{editor.S.editorPreview=false; editor.S.state.localEdit=true;editor.S.tab='overview';editor.paint();});
    assert.equal(await q('[data-act="local-export"]').count(),1);
    const copies=[];
    await page.route('**/api/local-checkpoint',route=>{
      copies.push(route.request().postDataJSON());
      return route.fulfill({json:{duplicate:false}});
    });
    const copyButton=q('[data-act=local-checkpoint]');
    await copyButton.click();
    assert.equal(await q('dialog[open] [value=last]').count(),0);
    await q('dialog[open] [value=original]').click();
    await page.evaluate(()=>{editor.slot.modified=true;editor.paint();});
    await copyButton.click();
    await shot('checkpoint');
    await q('dialog[open] [value=last]').click();
    await page.evaluate(()=>{editor.slot.modified=false;editor.S.state.encrypted=true;editor.paint();});
    assert.equal(await copyButton.count(),0);
    assert.deepEqual(copies.map(c=>c.original),[true,false]);
    assert(copies.every(c=>c.slot==='sdimg_SAVEDATASARC0003' && c.selectionId==='session-a'));
    assert(await page.evaluate(()=>editor.dirty(editor.slot)));
    await page.evaluate(()=>{editor.S.state.encrypted=false;editor.S.tab='money';editor.paint();});
    assert.equal(await q('.edit-nav [data-act="local-return"]').count(),1);
    await page.evaluate(()=>{editor.S.state.localEdit=false;editor.paint();});
    const toggle=q('#pending [data-act="pending-fold"]');
    assert.equal(await toggle.count(),1);
    const expanded=await metrics();
    await toggle.press('Enter');
    const compact=await metrics();
    console.log('collapsed',compact);
    assert(compact.bar > 0 && compact.bar < expanded.bar);
    assert.equal(compact.reserved,compact.bar+'px');
    assert.equal(await toggle.getAttribute('aria-expanded'),'false');
    assert(await toggle.evaluate(b=>b===document.activeElement));
    await shot('collapsed');
    await page.evaluate(()=>editor.renderPending());
    assert(await page.evaluate(()=>editor.dirty(editor.slot)));
    assert.equal(await toggle.getAttribute('aria-expanded'),'false');
    await toggle.press('Space');
    assert.equal(await toggle.getAttribute('aria-expanded'),'true');
    await toggle.click();
    await page.evaluate(()=>{editor.S.saveAsk={file:editor.slot.file,kind:'risky'};editor.renderPending();});
    assert(await q('#pending [data-act="sv3-ask-no"]').isVisible());
    await q('[data-act="sv3-ask-no"]').click();
    assert.equal(await toggle.getAttribute('aria-expanded'),'true');
    await toggle.click();
    await page.evaluate(()=>{editor.S.localError={code:'request_failed',at:10};editor.renderPending();});
    assert(await q('#pending .pb-card').isVisible());
    await page.evaluate(()=>{editor.S.localError=null;editor.renderPending();});
    assert.equal(await toggle.getAttribute('aria-expanded'),'true');
    await toggle.click();
    await page.evaluate(()=>{editor.S.state.selectionId='session-b';editor.renderPending();});
    assert.equal(await toggle.getAttribute('aria-expanded'),'true');
    await page.evaluate(()=>{editor.S.state.selectionId='session-a';editor.renderPending();});
    // A successful single-slot patch must precede the download of the edited file.
    await page.route(base+'/api/patch', async route=>{
      const body=route.request().postDataJSON();
      assert.equal(body.selectionId,'session-a');
      assert.equal(body.slot,'sdimg_SAVEDATASARC0003');
      assert.equal(body.money[0].newValue,40);
      await route.fulfill({json:{job:7}});
    });
    await page.route(base+'/api/state',async route=>{
      const state=await page.evaluate(()=>editor.S.state);
      state.slots[0].modified=true;
      state.job={id:7,kind:'patch',status:'done',slotFiles:[state.slots[0].file]};
      await route.fulfill({json:state});
    });
    await exp.click();
    const file=page.waitForEvent('download');
    await answer('save');
    assert.equal((await file).suggestedFilename(),'SARC0003');
    assert.equal(downloads.length,3);
    await page.reload();
    await page.evaluate(()=>fleet());
    const cmd = name=>q('[data-fleet="'+name+'"]');
    const fld = name=>q('.ga-fleet [name="'+name+'"]');
    const radio = q('[data-act="ga-radio"]:not([data-guid])');
    await radio.click();
    await cmd('all').click();
    await fld('action').selectOption('c93a6878');
    assert.match(await q('.ga-fleet [role=status]').innerText(),/2 of 3/);
    await shot('radio');
    await cmd('apply').click();
    const stations = await page.evaluate(()=>stationEdit());
    assert(stations.experimental);
    assert.deepEqual(stations.radios.map(x=>x.station),['c93a6878','c93a6878']);
    assert.deepEqual(await page.evaluate(()=>stationCopy(true).radios),stations.radios);
    assert.equal(await page.evaluate(()=>stationCopy(false)),null);
    await cmd('close').click();
    await page.evaluate(()=>singleStation());
    await q('[data-act="ga-radio"][data-guid]').last().click();
    assert.equal(await q('.ga-fleet li').count(),1);
    await fld('action').selectOption('6c585bec');
    await cmd('apply').click();
    assert.deepEqual(await page.evaluate(()=>stationEdit().radios.map(r=>r.station)),['6c585bec','c93a6878']);
    await cmd('close').click();
    await radio.click();
    await cmd('undo').click();
    assert.deepEqual(await page.evaluate(()=>stationEdit().radios.map(r=>r.station)),['6c585bec']);
    await cmd('all').click();
    await fld('action').selectOption('reset');
    await cmd('apply').click();
    assert.equal(await page.evaluate(()=>stationEdit()),null);
    await cmd('close').click();
    await q('[data-act="ga-fleet"]').click();
    assert(await cmd('apply').isDisabled());
    await cmd('all').click();
    assert.match(await q('.ga-fleet [role=status]').innerText(),/2 of 3/);
    await fld('action').selectOption('dirtLevel');
    await fld('level').fill('26');
    assert(await cmd('apply').isDisabled());
    await fld('level').fill('37.5');
    assert.match(await q('.ga-fleet ul').innerText(), /50% → 37.5%/);
    await shot('fleet');
    await fld('owner').selectOption('lucia');
    await cmd('apply').click();
    assert.deepEqual(await page.evaluate(()=>conditions()),{'00001000':{dirtLevel:.375}});
    assert.match(JSON.stringify(await page.evaluate(()=>fleetReview())), /Dirt 37.5%/);
    await fld('owner').selectOption('');
    await fld('action').selectOption('repair');
    await cmd('apply').click();
    assert.deepEqual(await page.evaluate(()=>conditions()),{'00001000':{dirtLevel:.375,repair:true},'00001001':{repair:true}});
    await cmd('undo').click();
    assert.deepEqual(await page.evaluate(()=>conditions()),{'00001000':{dirtLevel:.375}});
    await cmd('close').click();
    await q('[data-act="ga-fleet"]').click();
    await cmd('undo').click();
    assert.deepEqual(await page.evaluate(()=>conditions()),{});
    await page.setViewportSize({width:390,height:844});
    await shot('fleet-narrow');
    assert(await q('.ga-fleet').evaluate(d=>d.scrollWidth <= d.clientWidth+1));
    await cmd('all').click();
    await cmd('apply').click();
    await cmd('close').click();
    await page.evaluate(()=>disableExperimental());
    assert.deepEqual(await page.evaluate(()=>conditions()),{});
    await page.evaluate(()=>editor.S.ga.exp=true);
    await q('[data-act="ga-fleet"]').click();
    assert(await cmd('undo').isDisabled());
    await cmd('all').click();
    await page.evaluate(()=>editor.S.slot='stale');
    await cmd('apply').click();
    assert.deepEqual(await page.evaluate(()=>conditions()),{});
    assert.deepEqual(errors,[]);
  } finally {await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});

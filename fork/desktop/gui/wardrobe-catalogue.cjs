// Offline browser regression using synthetic metadata, garments and a two-cell thumbnail sheet.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {chromium} = require('playwright-core');
const ui = path.resolve(__dirname, '../../../ui');
const base = 'http://127.0.0.1:8123';
(async () => {
  const browser = await chromium.launch(process.env.SG_CHROMIUM ? {executablePath:process.env.SG_CHROMIUM} : {channel:'chrome'});
  try {
    const page = await browser.newPage({viewport:{width:520,height:810}});
    page.setDefaultTimeout(4500);
    const errors = [];
    page.on('pageerror', e => errors.push(e.message));
    await page.route('**/*', route => {
      const url = new URL(route.request().url());
      if (url.origin !== base) return route.abort();
      if (url.pathname === '/') return route.fulfill({contentType:'text/html', body:`<!doctype html>
        <meta charset="utf-8"><link rel="stylesheet" href="tokens.css"><link rel="stylesheet" href="styles.css">
        <link rel="stylesheet" href="wardrobe/browse-other.css"><script src="garmentsearch.js"></script>
        <div class="wdx" style="box-sizing:border-box;height:96vh;padding:8px"></div>`});
      if (url.pathname === '/wardrobe/npc-names.json') return route.fulfill({json:{}});
      const file = path.resolve(ui, '.' + url.pathname);
      return file.startsWith(ui+path.sep) && fs.statSync(file,{throwIfNoEntry:false})?.isFile()
        ? route.fulfill({path:file}) : route.fulfill({status:404,body:''});
    });
    await page.goto(base);
    await page.evaluate(async () => {
      const other = await import('/wardrobe/browse-other.js');
      await other.loadNames();
      const canvas = document.createElement('canvas');
      canvas.width = 128; canvas.height = 64;
      const paint = canvas.getContext('2d');
      for (const [i,c] of ['#ff5533','#3366ff'].entries()) {
        paint.fillStyle = c; paint.fillRect(i*64,0,64,64);
      }
      const sheet = canvas.toDataURL();
      const lucia = {'00000001':{n:'A jacket',slot:'top',src:{web:{}}},'00000002':{n:'Blue shirt',slot:'top',src:{web:{}}}};
      lucia['00000004'] = {slot:'top',src:{web:{}}};
      lucia['00000005'] = {n:'Another jacket',slot:'top',src:{web:{}}};
      for (let i=100;i<10100;i++) lucia[i.toString(16).padStart(8,'0')] = {n:'Other '+i,slot:'hat'};
      const manifest = {items:{lucia,jason:{'00009999':{n:'Jason hat',slot:'hat'}}}};
      let who = 'lucia';
      window.tries = [];
      const view = other.create({
        bus:{on(){return ()=>{};},emit:(k,v)=>{ if(k==='item:try') tries.push(v); }},
        host:{who:()=> 'lucia',models3d:()=>({manifest}),garmentSearch:async()=>({'00000002':['Casey','shirt_019']})},
        store:{get:()=>({who})},setWho:w=>{who=window.wearer=w;},
        data:{thumb:id=>id==='00000004'?{url:'/missing.jpg'}:{
          sheet:id==='00000005'?'/absent.webp':sheet,x:id==='00000002'?64:0,y:0,w:64,h:64,sw:128,sh:64}}
      });
      view.mount(document.querySelector('.wdx')); await view.activate();
    });
    await page.evaluate(()=>document.fonts.ready);
    const tiles = page.locator('[data-wdx-oc-try]');
    const count = await tiles.count();
    console.log(await page.evaluate(()=>[...document.querySelectorAll('.wdx,.wdx-oc,.wdx-oc-scroll')].map(e=>[e.className,e.clientHeight,getComputedStyle(e).display,getComputedStyle(e).overflowY])));
    assert(count >= 2 && count <= 60, count);
    const capture = async name => {
      if (process.env.SG_SHOTS) await page.screenshot({path:path.join(process.env.SG_SHOTS,name+'.png')});
    };
    await capture('npc');
    await page.locator('[data-wdx-id="00000005"] .wdx-is-ph svg').waitFor();
    for (const dir of ['ltr','rtl']) {
      await page.evaluate(dir=>{document.documentElement.dir=dir;},dir);
      const boxes = await page.locator('.wdx-oc-cell').evaluateAll(nodes=>nodes.map(el=>{
        const img=el.firstElementChild, cell=el.getBoundingClientRect(), sheet=img.getBoundingClientRect();
        return {width:cell.width,height:cell.height,x:cell.left-sheet.left,y:cell.top-sheet.top,
          w:sheet.width,h:sheet.height,clip:getComputedStyle(el).overflow};
      }));
      assert.equal(boxes.length,2);
      for (const [index,b] of boxes.entries()) {
        assert(b.width>50 && Math.abs(b.width-b.height)<=1 && b.clip==='hidden');
        assert(Math.abs(b.w-b.width*2)<1 && Math.abs(b.h-b.height)<1);
        assert(Math.abs(b.x-b.width*index)<1 && Math.abs(b.y)<1);
      }
    }
    await page.evaluate(()=>{document.documentElement.dir='ltr';});
    const failed = page.locator('[data-wdx-id="00000004"]');
    await failed.locator('.wdx-is-ph svg').waitFor();
    assert.equal(await failed.locator('.wdx-oc-name').textContent(),'Tops');
    const search = page.locator('[data-wdx-oc-q]');
    await search.press('ArrowDown');
    const first = await tiles.first().elementHandle();
    assert(await first.evaluate(el=>document.activeElement===el));
    await page.locator('.wdx-oc').evaluate(el=>el.scrollTop+=28);
    await page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));
    assert(await first.evaluate(el=>document.activeElement===el),'A short scroll discarded the focused garment');
    await page.keyboard.press('End');
    // The catalogue sorts by displayed name. “Other 9999” follows “Other 10099”.
    assert.equal(await page.evaluate(()=>document.activeElement.dataset.wdxId),(9999).toString(16).padStart(8,'0'));
    await page.keyboard.press('Home');
    assert(await tiles.first().evaluate(el=>document.activeElement===el));
    await first.dispose();
    for (const query of ['Casey','shirt_019','0X00000002']) {
      await page.fill('[data-wdx-oc-q]',query);
      assert.deepEqual(await tiles.evaluateAll(nodes => nodes.map(n=>n.dataset.wdxId)),['00000002'],query);
    }
    await page.fill('[data-wdx-oc-q]','0x00000003');
    assert.equal(await tiles.count(),0);
    await page.fill('[data-wdx-oc-q]','Casey');
    await capture('npc-search');
    assert.deepEqual(await page.evaluate(()=>tries),[]);
    await tiles.first().click();
    assert.deepEqual(await page.evaluate(()=>tries),[{id:'00000002',who:'lucia',force:true,skin:false}]);
    await page.fill('[data-wdx-oc-q]','');
    await page.evaluate(()=>{ document.documentElement.dataset.design = 'zema'; });
    await search.fill('Casey');
    await page.locator('[data-wdx-oc-category]').press('Enter');
    await page.locator('[data-wdx-oc-filter=hats]').press('Enter');
    assert.equal(await page.locator('[data-wdx-oc-matches]').textContent(),'No matches');
    assert(await page.locator('[data-wdx-oc-category]').evaluate(el=>document.activeElement===el));
    await search.fill('');
    assert.equal(await page.locator('[data-wdx-oc-matches]').textContent(),'10000 matches');
    assert.equal(await tiles.first().locator('.wdx-oc-name').textContent(),'Other 100');
    assert.equal(await page.evaluate(()=>tries.length),1,'Filtering tried on an item');
    await page.evaluate(()=>{ delete document.documentElement.dataset.design; });
    await search.fill('Casey');
    await search.fill('');
    assert(!(await page.locator('[data-wdx-oc-category]').isVisible()));
    await page.locator('[data-wdx-oc-filter=all]').press('Enter');
    for (const [person,total] of [['jason',1],['both',10005],['lucia',10004]]) {
      await page.locator('[data-wdx-oc-char='+person+']').press('Enter');
      await page.locator('[data-wdx-oc-char='+person+'][aria-pressed=true]').waitFor();
      assert.equal(Number(await page.locator('[data-wdx-oc-filter=all] .wdx-oc-n').textContent()),total);
      assert.equal(await page.evaluate(()=>window.wearer),person==='both'?'jason':person);
    }
    await page.locator('.wdx-oc-addfold summary').click();
    await page.locator('[data-wdx-oc-add]').fill('00000002');
    await page.locator('[data-wdx-oc-addinfo] .wdx-oc-cell').waitFor();
    await page.locator('.wdx-oc-addfold summary').click();
    for (const [width,scale] of [[520,1],[375,1.5],[320,2]]) {
      await page.setViewportSize({width,height:840});
      await page.evaluate(scale=>{
        document.documentElement.style.fontSize = (16*scale)+'px';
        document.querySelector('.wdx').style.fontSize = (16*scale)+'px';
      },scale);
      await page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>requestAnimationFrame(r)))));
      const layout = await page.evaluate(()=>{
        const rows = [...document.querySelectorAll('.wdx-oc-row')];
        return {tiles:document.querySelectorAll('.wdx-oc-tile').length,
          overlap:rows.slice(1).some((row,i)=>row.getBoundingClientRect().top < rows[i].firstChild.getBoundingClientRect().bottom),
          overflow:[...document.querySelectorAll('.wdx-oc-tile')].some(t=>t.scrollWidth>t.clientWidth+1 || t.scrollHeight>t.clientHeight+1)};
      });
      console.log(width,scale,layout);
      assert(layout.tiles>0 && layout.tiles<=60 && !layout.overlap && !layout.overflow);
    }
    // A long warning in a nested grid used to make the entire wardrobe twice
    // as wide as the window, even while the disclosure was closed.
    await page.evaluate(()=>{
      document.body.innerHTML=`<div class="wd-stage"><div class="wd3-intro">
        <div class="wd3-intro-act"><button class="btn primary">Unlock all clothing</button></div>
        <div class="wd3-intro-more"><div class="wd3-bulk"><details class="note-fold">
          <summary><span>Not finished in this save, with a step that has you change clothes in the wardrobe</span></summary>
          <p>Check your progress.</p>
        </details></div></div></div></div>`;
    });
    for (const [width,scale] of [[390,1],[1024,1.5],[320,2]]) {
      await page.setViewportSize({width,height:800});
      for (const open of [false,true]) {
        const fits=await page.evaluate(({open,scale})=>{
          document.documentElement.style.fontSize=16*scale+'px';
          document.querySelector('details').open=open;
          const text=document.querySelector('summary span');
          return document.documentElement.scrollWidth<=innerWidth &&
            text.scrollWidth<=text.clientWidth+1 && text.scrollHeight<=text.clientHeight+1;
        },{open,scale});
        assert(fits,'Wardrobe warning must wrap at '+width+'px');
      }
    }
    // A docked character preview can leave the sliders very little space,
    // even on desktop. Exercise a populated row and its keyboard path.
    await page.evaluate(()=>{
      document.body.innerHTML=`<div class="bs-view"><div class="cl-sl-list"><div class="cl-sl">
        <label for="slider">Largeur en haut</label><input id="slider" type="range" min="0" max="10" value="4">
        <output class="cl-sl-v">+0.4</output><span class="cl-sl-n">Dans la sauvegarde</span>
        <button class="btn small quiet cl-sl-x" type="button">×</button></div></div></div>`;
    });
    for (const [width,scale] of [[218,1.25],[236,2],[520,1.5],[940,2]]) {
      await page.setViewportSize({width:1024,height:768});
      const result=await page.evaluate(({width,scale})=>{
        document.documentElement.style.fontSize=16*scale+'px';
        document.querySelector('.cl-sl-list').style.width=width+'px';
        const row=document.querySelector('.cl-sl'), box=row.getBoundingClientRect();
        const elements=[...row.children];
        const rects=elements.map(e=>e.getBoundingClientRect());
        const fits=rects.every(r=>r.left>=box.left-1 && r.right<=box.right+1);
        const overlap=rects.some((a,i)=>rects.slice(i+1).some(b=>
          a.left<b.right && a.right>b.left && a.top<b.bottom && a.bottom>b.top));
        const clipped=elements.some(e=>!e.matches('button') && e.scrollWidth>e.clientWidth+1);
        return {fits,overlap,clipped,track:rects[1].width};
      },{width,scale});
      console.log('Body slider',width,scale,result);
      assert(result.fits && !result.overlap && !result.clipped && result.track>=96);
    }
    await page.locator('#slider').press('ArrowRight');
    assert.equal(await page.inputValue('#slider'),'5');
    await page.keyboard.press('Tab');
    assert(await page.locator('.cl-sl-x:focus').count());
    // Both halves of a sheet must be cropped identically in an RTL menu.
    // Broken sheets and standalone pictures keep the controls usable.
    await page.addStyleTag({url:'/wardrobe/browse.css'});
    await page.evaluate(async () => {
      const {pieceImage, watchPieceImages} = await import('/wardrobe/browse.js');
      const canvas = document.createElement('canvas');
      canvas.width = 128; canvas.height = 64;
      const sheet = canvas.toDataURL(), known = {sheet,w:64,h:64,x:64,y:0,sw:128,sh:64};
      const root = document.createElement('div');
      root.className = 'wdx';
      document.body.replaceChildren(root);
      window.unwatch = watchPieceImages(root);
      const tile = th => '<button class="wdx-tile-pic" style="width:76px">' + pieceImage(th,'hanger',true) + '</button>';
      root.innerHTML = tile(known) + tile({sheet,x:0,y:0,w:64,h:64}) +
        tile({url:'/missing.jpg'}) + tile({...known,sheet:'/absent.webp'}) +
        tile({...known,sw:192,x:128}) +
        '<span class="wdx-lk-ipic">' + pieceImage({url:'/missing.jpg'},'hanger') + '</span>';
      if (pieceImage({...known,x:-1},'hanger')) throw Error('Invalid cell was accepted');
    });
    await page.waitForFunction(()=>document.querySelectorAll('.wdx-is-icon > svg').length === 4 &&
      Array.from(document.querySelectorAll('[data-wdx-cell]')).every(img=>img.naturalWidth && getComputedStyle(img).visibility==='visible'));
    for (const dir of ['ltr','rtl']) {
      const boxes = await page.evaluate(dir=>{
        document.documentElement.dir = dir;
        return [...document.querySelectorAll('[data-wdx-cell]')].map(img=>{
          const sheet = img.getBoundingClientRect(), cell = img.parentNode.getBoundingClientRect();
          return [sheet.width/cell.width, (cell.left-sheet.left)/cell.width, getComputedStyle(img.parentNode).overflow];
        });
      },dir);
      assert.equal(boxes.length,2);
      boxes.forEach(([scale,x,overflow],i)=>{
        assert(Math.abs(scale-2)<.01 && Math.abs(x-(1-i))<.01 && overflow==='hidden');
      });
    }
    await page.evaluate(()=>window.unwatch());
    // The heart has a larger touch area than its icon. It must not swallow
    // a tap on the picture or name in the list layout.
    for (const dir of ['ltr','rtl']) {
      await page.evaluate(dir=>{
        document.documentElement.dir = dir;
        const row = document.querySelector('.wdx');
        row.innerHTML = '<div data-wdx-layout="list" style="width:312px;height:64px">' +
          '<div class="wdx-tile"><button class="wdx-tile-b">Try on</button>' +
          '<button class="wdx-tile-fav">Like</button></div></div>';
        row.onclick = e => row.dataset.hit = e.target.className;
      },dir);
      for (const key of ['wdx-tile-b','wdx-tile-fav']) {
        const b = await page.locator('.'+key).boundingBox();
        await page.mouse.click(b.x+b.width/2,b.y+b.height/2);
        assert.equal(await page.locator('.wdx').getAttribute('data-hit'),key,dir+' garment row');
      }
    }
    // A real builder with one synthetic colour family. Opening or moving
    // around its palette must leave the outfit unchanged until a choice.
    await page.setViewportSize({width:390,height:844});
    for (const href of ['wardrobe/builder.css','zema-design.css','zema-outfit.css']) {
      await page.addStyleTag({url:'/'+href});
    }
    await page.evaluate(async () => {
      const [Store, Builder] = await Promise.all([import('/wardrobe/store.js'), import('/wardrobe/builder.js')]);
      const root = document.documentElement;
      root.style.fontSize = '16px';
      root.dataset.zOutfit = 'studio';
      root.setAttribute('data-z-medium','');
      document.body.innerHTML = '<div class="wdx wdx-root"><div class="wdx-shell" data-wdx-full="true">' +
        '<div class="wdx-wearing"></div></div></div>';
      const events = new EventTarget();
      const bus = {
        emit: (name, detail) => events.dispatchEvent(new CustomEvent(name, {detail})),
        on(name, fn) {
          const cb = e => fn(e.detail);
          events.addEventListener(name, cb);
          return () => events.removeEventListener(name, cb);
        }
      };
      const store = Store.create({bus,session:null});
      const ids = Array.from({length:19},(_,i)=>String(i+1).padStart(8,'0'));
      const data = {item: id => ({id, model:'tee',slot:'top',name:'Shirt',
        colour:{name:'Colour '+id,rgb:'#685884'},colours:ids})};
      store.seed('lucia',{pieces:[Store.piece(ids[0])]});
      data.thumb = () => ({url:'/missing.jpg'});
      const builder = Builder.create({bus,store,data,exports:{browse:await import('/wardrobe/browse.js')},
        host:{demo:true,previewShapes:()=>[['fit','Fit']]}});
      builder.mount(document.querySelector('.wdx-wearing'));
      window.chosenColour = () => store.outfit('lucia').pieces[0]?.id;
      window.undoChoice = () => builder.undo('lucia');
      window.redraw = () => builder.refresh();
      window.disposeBuilder = () => builder.dispose();
    });
    await page.locator('.wdx-chip-pic.wdx-is-icon > svg').waitFor();
    const colours = page.locator('[data-wdx-b=colours]');
    const swatch = page.locator('[data-wdx-b=colour]:focus');
    assert(await page.locator('[data-wdx-b=shape][data-i18n-options]').count());
    assert.match(await colours.getAttribute('aria-label'), /Colours/);
    for (const dir of ['ltr','rtl']) {
      await page.evaluate(dir=>document.documentElement.dir=dir,dir);
      await colours.press('Enter');
      assert.equal(await colours.getAttribute('aria-expanded'), 'true');
      await page.keyboard.press('Home');
      const first = await swatch.getAttribute('data-wdx-state');
      const top = (await swatch.boundingBox()).y;
      await page.keyboard.press('ArrowDown');
      assert((await swatch.boundingBox()).y>top);
      await page.keyboard.press('ArrowUp');
      assert.equal(await swatch.getAttribute('data-wdx-state'),first);
      await page.keyboard.press(dir==='ltr'?'ArrowRight':'ArrowLeft');
      assert.notEqual(await swatch.getAttribute('data-wdx-state'),first);
      assert(await swatch.evaluate(button=>{
        const head = document.querySelector('.wdx-wear-head');
        const menu = document.querySelector('[data-wdx-b=shape]');
        window.redraw();
        return button.isConnected && document.activeElement===button && head.isConnected && menu.isConnected;
      }), 'A delayed check replaced the active Wearing controls');
      assert.equal(await colours.getAttribute('aria-expanded'), 'true', 'A delayed check closed the palette');
      assert.equal(await swatch.count(),1);
      await page.keyboard.press('Escape');
      assert.equal(await colours.getAttribute('aria-expanded'),'false');
      assert(await colours.evaluate(el=>el===document.activeElement));
      assert.equal(await page.evaluate(()=>window.chosenColour()),'00000001');
    }
    await colours.press('Enter');
    await page.keyboard.press('End');
    const chosen = await swatch.getAttribute('data-wdx-state');
    await page.keyboard.press('Enter');
    assert.equal(await page.evaluate(()=>window.chosenColour()),chosen);
    assert.equal(await swatch.getAttribute('aria-pressed'),'true');
    assert(await page.evaluate(()=>window.undoChoice()));
    assert.equal(await page.evaluate(()=>window.chosenColour()),'00000001');
    await page.evaluate(()=>window.disposeBuilder());

    // Both an intermediate and the final page must land on the first new
    // look. Merely moving through the library must never wear a piece.
    await page.setViewportSize({width:1366,height:768});
    await page.addStyleTag({url:'/wardrobe/looks.css'});
    await page.evaluate(async () => {
      const {create, PAGE} = await import('/wardrobe/looks.js');
      document.documentElement.removeAttribute('data-z-medium');
      document.body.innerHTML = '<div class="wdx wdx-root"><div class="wdx-looks" style="overflow:auto;height:410px"></div></div>';
      const rows = Array.from({length:PAGE*2+1},(_,i)=>({
        id:'look-'+i, name:'Story '+i, pieces:[{id:'00000001'}]
      }));
      const looks = create({data:{storyLooks:()=>rows},local:null});
      looks.mount(document.querySelector('.wdx-looks'));
      window.disposeLooks = () => looks.dispose();
    });
    const moreLooks = page.locator('[data-wdx-lk-act=more]');
    for (const index of [40,80]) {
      await moreLooks.press('Enter');
      const card = page.locator('[data-wdx-lk-id="look-'+index+'"] [data-wdx-lk-act=wear]');
      await card.waitFor();
      assert(await card.evaluate(el=>{
        const r = el.getBoundingClientRect();
        return document.activeElement===el && el.contains(document.elementFromPoint(r.left+r.width/2,r.top+r.height/2));
      }), 'Focus must reach the first new look at '+index);
    }
    assert.equal(await moreLooks.count(),0);
    await page.evaluate(()=>window.disposeLooks());
    // At tablet width the closed catalogue sits beside the stage. It must not extend the page, including in RTL.
    await page.setViewportSize({width:960,height:820});
    await page.emulateMedia({reducedMotion:'reduce'});
    await page.addStyleTag({url:base+'/wardrobe/shell.css'});
    await page.addStyleTag({url:base+'/wardrobe/viewer.css'});
    await page.evaluate(()=>{
      const root=document.documentElement;
      delete root.dataset.design;
      delete root.dataset.zOutfit;
      root.style.removeProperty('font-size');
      document.body.innerHTML='<div class="wdx"><div class="wdx-shell" data-wdx-layout="tablet">'+
        '<div class="wdx-stage"><div class="wdx-view"><p class="wdx-partial" role="status">'+
        '<span>No 3D preview for this style. Showing the previous style.</span> <span>Test shoe</span></p></div></div>'+
        '<div class="wdx-side"><button type="button">Browse</button></div></div></div>';
    });
    for (const dir of ['ltr','rtl']) {
      await page.evaluate(dir=>{document.documentElement.dir=dir;},dir);
      for (const open of [false,true,false]) {
        await page.evaluate(open=>{document.querySelector('.wdx-shell').dataset.wdxDrawer=String(open);},open);
        const side=page.locator('.wdx-side');
        await side.waitFor({state:open?'visible':'hidden'});
        const box=await page.locator('.wdx-view').boundingBox();
        const status=await page.locator('.wdx-partial').boundingBox();
        const mid=box.x+box.width/2;
        assert(dir==='ltr'?status.x+status.width<mid:status.x>mid, 'The message covers the shoes');
        assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),960,'Catalogue scrolls beyond the stage');
      }
    }
    // Two warnings can be taller than a phone's stage. Use the actual viewer controls without loading a model.
    await page.setViewportSize({width:320,height:640});
    await page.evaluate(async()=>{
      const {create}=await import('/wardrobe/viewer.js');
      document.body.innerHTML='<div class="wdx"><div class="wdx-stage" style="width:304px;height:153px"></div></div>';
      const viewer=create();
      viewer.mount(document.querySelector('.wdx-stage'));
      window.disposeStage=()=>viewer.dispose();
      const note=document.querySelector('[data-wdx-partial]');
      note.firstElementChild.textContent='This look isn’t available in 3D. Showing Jason. No 3D preview for this style. Showing the previous style.';
      note.lastElementChild.textContent='Test shoe';
      note.hidden=false;
    });
    const details=page.locator('.wdx-limit-open');
    assert(await details.isVisible(),'The full message does not fit on the short stage');
    for (const dir of ['ltr','rtl']) {
      await page.evaluate(dir=>{document.documentElement.dir=dir;},dir);
      const view=await page.locator('.wdx-view').boundingBox(), key=await details.boundingBox();
      assert(key.width>=44 && key.height>=44 && key.y>=view.y && key.y+key.height<=view.y+view.height);
      assert(key.x+key.width<view.x+view.width/2 || key.x>view.x+view.width/2);
      await details.press('Enter');
      const sheet=page.locator('.wdx-limit-dlg[open]');
      assert.equal(await sheet.locator('p').textContent(),await page.locator('[data-wdx-partial]').textContent());
      await page.keyboard.press('Escape');
      await sheet.waitFor({state:'hidden'});
      assert(await details.evaluate(el=>el===document.activeElement));
    }
    await page.evaluate(()=>window.disposeStage());
    assert.deepEqual(errors,[]);
  } finally { await browser.close(); }
})().catch(err=>{ console.error(err); process.exitCode = 1; });

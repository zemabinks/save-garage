// Fork regression. One synthetic triangle in memory, no model library or saves.
// Both paths must assemble the same parked record using the real Showroom.
'use strict';
const assert = require('node:assert/strict');

function triangle() {
  const positions = new Float32Array([-1,0,-1, 1,0,-1, 0,1,1]);
  const body = Buffer.from(positions.buffer);
  const json = JSON.stringify({
    asset:{version:'2.0'},scene:0,scenes:[{nodes:[0,1]}],
    nodes:[{mesh:0},{name:'wheel_lf',translation:[-.75,.31,-.6]}],
    meshes:[{primitives:[{attributes:{POSITION:0},material:0}]}],materials:[{name:'paint_P'}],
    buffers:[{byteLength:body.length}],bufferViews:[{buffer:0,byteLength:body.length}],
    accessors:[{bufferView:0,componentType:5126,count:3,type:'VEC3',min:[-1,0,-1],max:[1,1,1]}]
  });
  const description = Buffer.from(json.padEnd(Math.ceil(json.length/4)*4));
  const header = (...numbers) => {
    const b = Buffer.alloc(numbers.length*4);
    numbers.forEach((value,i) => b.writeUInt32LE(value,4*i));
    return b;
  };
  return Buffer.concat([header(0x46546c67,2,28+description.length+body.length,description.length,0x4e4f534a),
    description,header(body.length,0x004e4942),body]);
}

// The same catalogue in both designs. It has two real choices on the
// synthetic second car and enough donors to go well beyond Show all.
function sampleParts() {
  // Sort this car's options deep into the expanded list.
  const count = 3946;
  const words = Array.from({length:count}, (_, i) =>
    [i < 2 ? 1201 + i : 5000 + i, 0, 'Sample rim ' + (1 + (i + 2000) % count), true]);
  // Distinct factory options can share a name.
  words[0][2] = words[1][2];
  return {cars:['16186345','440851d8'], cats:[[1234,'Long sample description for a donor vehicle', 'body.exhaust']],
    words, lists:[words.map((_, i) => i).slice(2), [0,1]], has:[[0],[1]]};
}

async function partSearch(page, zema) {
  const query = page.locator('.st [data-st-gq]');
  const rows = page.locator('.st .st-list .st-g-main');
  const more = page.locator('.st [data-act=st-gall]');
  const undo = page.locator('.st .st-ur [data-act=st-undo]');
  const at = async index => {
    const row = rows.nth(index);
    assert(await row.evaluate((button, z) => {
      const r = button.getBoundingClientRect(), list = button.closest('.st-list').getBoundingClientRect();
      const small = button.querySelector('small');
      return button === document.activeElement && r.top >= list.top - 1 && r.bottom <= list.bottom + 1 &&
        button.contains(document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2)) &&
        small && small.clientWidth > 0 && small.scrollWidth <= small.clientWidth + 1 &&
        (!z || getComputedStyle(small).color === getComputedStyle(button).color);
    }, zema), 'Unreachable part or unreadable description at ' + index);
    return row.getAttribute('data-w');
  };
  await page.mouse.move(2, 2);
  await query.fill('sample rim');
  await more.waitFor();
  assert.equal(await rows.count(), 150);
  const guide = page.locator('.st .st-g-guide');
  assert.equal(await guide.count(), zema ? 1 : 0);
  assert(await page.locator('.st .st-g-note3d').isVisible());
  if (zema) {
    const help = guide.locator('summary');
    await help.press('Enter');
    assert(await guide.locator('.st-note').isVisible());
    await help.press('Space');
    assert(await guide.locator('.st-note').isHidden());
  }
  await query.press('Home');
  assert.equal(await query.evaluate(el => el.selectionStart), 0);
  await query.press('ArrowDown');
  await at(0);
  await page.keyboard.press('ArrowUp');
  assert(await query.evaluate(el => el === document.activeElement));
  await page.keyboard.press('ArrowDown');
  await page.keyboard.press('End');
  assert(await more.evaluate(async el => {
    await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
    const r = el.getBoundingClientRect();
    return el === document.activeElement && el.contains(document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2));
  }), 'End must keep Show all in view after layout');
  await page.keyboard.press('ArrowUp');
  await at(149);
  await page.keyboard.press('ArrowDown');
  await page.keyboard.press('Enter');
  assert.equal(await rows.count(), 3946);
  await at(150);
  await page.keyboard.press('ArrowDown');
  await at(151);
  await page.keyboard.press('End');
  const last = await at(3945);
  await page.keyboard.press('Tab');
  const star = page.locator('.st .st-list .st-fav:focus');
  assert.equal(await star.getAttribute('data-w'), last);
  const original = await star.elementHandle();
  for (const [key, pressed] of [['Enter','true'], ['Space','false']]) {
    await page.keyboard.press(key);
    assert(await original.evaluate(el => el.isConnected && el === document.activeElement),
      'A bookmark must keep the original list and keyboard position');
    assert.equal(await star.getAttribute('aria-pressed'), pressed);
    assert.equal(await page.locator('.st .st-toast [data-act=st-undo]').count(), 0);
    assert(await undo.isDisabled());
  }
  await original.dispose();
  await page.keyboard.press('Tab');
  assert.equal(await page.locator('.st .st-g-go:focus').getAttribute('data-w'), last);
  // Applying a choice also changes the tab count. An unrelated area
  // must stay mounted, and the focus must land inside the viewport.
  const untouched = await rows.first().elementHandle();
  const deep = rows.and(page.locator('[data-act=st-chpick][aria-pressed=false]')).first();
  const index = await deep.evaluate(el => [...el.closest('.st-list').querySelectorAll('.st-g-main')].indexOf(el));
  assert(index > 1000);
  const deepWord = await deep.getAttribute('data-w');
  await deep.press('Enter');
  assert.equal(await at(index), deepWord);
  assert.equal(await rows.nth(index).getAttribute('aria-pressed'), 'true');
  assert(await untouched.evaluate(el => el.isConnected), 'Rebuilt the entire catalogue on a single edit');
  await untouched.dispose();
  await undo.press('Enter');
  assert.equal(await rows.nth(index).getAttribute('aria-pressed'), 'false');
  assert(await undo.isDisabled());
  const own = page.locator('.st [data-act=st-gown][data-v="1"]');
  await own.press('Enter');
  assert(await own.evaluate(el => el.matches(':focus[aria-pressed=true]')));
  assert.equal(await rows.count(), 2);
  assert.equal(await page.locator('.st .st-ph-n').innerText(), '2');
  assert.equal(await page.locator('.st .st-g-results .st-gh .st-only').innerText(), '2');
  assert.notEqual(await rows.first().innerText(), await rows.last().innerText());
  const choice = rows.and(page.locator('[aria-pressed=false]')).first();
  const word = await choice.getAttribute('data-w');
  await choice.press('Enter');
  const picked = page.locator(`.st .st-g-main[data-w="${word}"]`);
  assert(await picked.evaluate(el => el.matches(':focus[aria-pressed=true]')));
  await undo.press('Enter');
  assert.equal(await picked.getAttribute('aria-pressed'), 'false');
  assert(await undo.isDisabled());
  await page.locator('.st [data-act=st-gown][data-v=""]').press('Enter');
  await query.fill('');
  return {last, word};
}

module.exports = async function check(start, browser, base) {
  const requests = [];
  const fixture = async page => {
    await page.route(url => url.origin === base.origin &&
      ['/api/models3d','/viewer3d.js','/mm-hq/'].some(p => url.pathname.startsWith(p)), async route => {
      const req = route.request(), path = new URL(req.url()).pathname;
      if (req.method() !== 'GET') return route.fallback();
      if (path === '/api/models3d') return route.fulfill({json:{assets:null}});
      if (path === '/viewer3d.js') {
        const response = await route.fetch({maxRedirects:0});
        // Observe inputs and resource ownership without replacing any rendering.
        return route.fulfill({response,body:await response.text() + `
          window.renderChecks = {builds:[],freed:0,wrong:0};
          const loadForTest = Showroom.prototype.loadHQ;
          Showroom.prototype.loadHQ = async function(spec, options) {
            const input = JSON.stringify(spec);
            const where = this.host.closest('.z-turntable') ? 'garage' : 'studio';
            const car = await loadForTest.call(this, spec, options);
            if (where === 'studio') renderChecks.camera = () => {
              const {camera, controls, home} = this;
              const off = camera.position.clone().sub(controls.target);
              const distance = home.position.distanceTo(home.target);
              const {width, height} = this.renderer.domElement.getBoundingClientRect();
              return {width, height, aspect: camera.aspect, distance, zoom: off.length()/distance,
                preset: this.studio?.category || '', spinning: this.spin, rotating: controls.autoRotate,
                lens: camera.view?.enabled ? camera.view.offsetX : 0, direction: off.normalize().toArray()};
            };
            let painted = 0;
            car.traverse(o => {
              if (!o.userData.mmOwnGeo) return;
              painted++;
              if (o.geometry.userData.sgCached) renderChecks.wrong++;
              o.geometry.addEventListener('dispose', () => renderChecks.freed++);
            });
            renderChecks.builds.push({where, input, painted, asset:spec.asset});
            return car;
          };`});
      }
      requests.push(path);
      if (path === '/mm-hq/index.json') return route.fulfill({json:{studioIndex:2,
        cars:{'16186345':'first', '440851d8':'second'}, files:['first.glb', 'second.glb', 'game.json']}});
      if (path === '/mm-hq/game.json') {
        const words = Array.from({length: 93}, (_, i) => 3000 + i);
        const col = words.map((w, i) => [(w * 251).toString(16).padStart(6, '0'), 'Sample ' + i]);
        return route.fulfill({json:{tint:{}, paint:{col, w:{P:[[], words, []]}}}});
      }
      if (path.endsWith('.glb')) return route.fulfill({body:triangle(),contentType:'model/gltf-binary'});
      if (path.endsWith('_parts.opts.json')) return route.fulfill({json:{
        labels:{1302:'Interior panel insert with multiple material layers and a secondary textile colour'},
        partGeometry:{}}});
      if (path.endsWith('.opts.json')) return route.fulfill({json:{factory:{1235:1302},
        categories:[{id:1234, group:'body.exhaust', label:'Sample exhaust', options:[1201,1202]},
          {id:1235, group:'interior.trim', label:'Interior door panel insert respray', options:[1301,1302,1303]}]}});
      if (path.endsWith('search.json')) return route.fulfill({json:sampleParts()});
      return route.fulfill({status:404,json:{error:'not_found'}});
    });
  };
  const {page,enter,finish} = await start(browser, base, true, false, fixture);
  page.setDefaultTimeout(30000);
  await page.evaluate(() => {
    sessionStorage.setItem('mm-hq-ask','0');
    localStorage.setItem('save-garage-studio-tips','1');
  });
  await enter('garage');
  const ready = async (count,asset) => page.waitForFunction(([count,asset]) =>
    window.renderChecks?.builds.length >= count && renderChecks.builds.at(-1).asset === asset &&
    document.querySelectorAll('.z-stage[data-z-model] .z-turntable canvas').length === 1, [count,asset]);
  await ready(1,'first');
  assert.equal(await page.locator('.z-spin').isVisible(), false, 'Reduced motion must start still');
  await page.emulateMedia({reducedMotion:'no-preference'});
  await page.locator('.z-spin[aria-pressed=true]').click();
  await page.locator('.z-spin[aria-pressed=false]').waitFor();
  await page.locator('.z-pick').nth(1).click();
  await ready(2,'second');
  // An import at exactly the same location must invalidate both viewers.
  await page.evaluate(() => dispatchEvent(new Event('sg-car-models-installed')));
  await ready(3,'second');
  assert.equal(requests.filter(s => s === '/mm-hq/second.glb').length,2);
  await page.locator('.z-tab[data-z-sub=merge]').click();
  const record = page.locator('.st .st-car[data-car="v:00001002"]');
  await record.waitFor();
  if (await record.getAttribute('aria-pressed') !== 'true') await record.click();
  await page.waitForFunction(() => renderChecks.builds.some(b => b.where === 'studio' && b.asset === 'second'));
  const {builds,freed,wrong} = await page.evaluate(() => window.renderChecks);
  assert.equal(builds.findLast(b => b.where === 'studio' && b.asset === 'second').input, builds[2].input);
  assert(builds[0].painted > 0 && freed >= 3 && !wrong, 'paint copies must be released independently');
  assert.equal(await page.locator('.z-turntable canvas').count(),0);
  assert.equal(await page.locator('.st [data-ge3d-host] canvas').count(),1);
  const original = page.viewportSize();
  const camera = async (width,height) => {
    await page.setViewportSize({width,height});
    return page.evaluate(async () => {
      for (let i=0; i<4; i++) await new Promise(resolve => requestAnimationFrame(resolve));
      return renderChecks.camera();
    });
  };
  const stage = await camera(1440,900);
  assert.equal(stage.width,1440, 'Studio should use the entire viewport for the live car');
  assert.equal(stage.height,900);
  assert(stage.lens < 0, 'Keep the vehicle clear of the parts list');
  await page.waitForFunction(() => {
    const rail = document.querySelector('.st .st-rail'), list = document.querySelector('.st .st-list');
    return rail && list && rail.getBoundingClientRect().bottom <= list.getBoundingClientRect().top + 1
      && document.querySelectorAll('.st .z-st-facts').length === 1;
  });
  assert.equal((await camera(1440,900)).lens,stage.lens, 'A settled frame keeps its lens shift');
  // The offline fixture has no room asset. Use the same optional switch
  // as the live viewer to check the space reserved beside the shortcuts.
  assert(await page.evaluate(() => {
    const host = document.querySelector('.st .st-stage .m3d-canvas');
    const toggle = host.querySelector('.bd3-toggle:not([hidden])') || document.createElement('button');
    const temporary = !toggle.isConnected;
    if (temporary) {
      toggle.className = 'bd3-toggle';
      toggle.textContent = 'Simple background';
      host.append(toggle);
    }
    try {
      const a = toggle.getBoundingClientRect();
      const b = document.querySelector('.st .z-st-keys').getBoundingClientRect();
      toggle.focus();
      // Refresh twice without moving pointer focus to Help.
      const help = () => document.querySelector('.st [data-act=st-help]');
      const before = help().getAttribute('aria-pressed');
      help().click();
      const kept = document.activeElement === toggle && help().getAttribute('aria-pressed') !== before;
      help().click();
      return kept && document.activeElement === toggle && a.width > 0 && b.width > 0 &&
        (a.right < b.left || b.right < a.left);
    } finally {
      if (temporary) toggle.remove();
    }
  }), 'Keep keyboard focus on the background switch and its label clear of workshop hints');
  // Browse and search the live parts catalogue without changing the model.
  const activeCategory = page.locator('.st .st-rail-b.is-on');
  const originalCategory = await activeCategory.getAttribute('data-cat');
  await page.locator('.st .st-rail-b[data-cat=body]').press('Enter');
  assert.equal(await page.locator('.st .z-st-heading').innerText().then(s => s.toLowerCase()), 'body');
  assert(await activeCategory.evaluate(tab => {
    const rail = tab.closest('.st-rail').getBoundingClientRect();
    const tools = document.querySelector('.st .st-cams').getBoundingClientRect();
    return rail.right <= tools.left && tools.top < rail.bottom;
  }), 'Keep the workshop camera beside the category strip');
  await activeCategory.press('ArrowDown');
  assert(await page.locator('.st-list .st-row:focus').count(), 'Down should focus a part');
  await page.keyboard.press('ArrowUp');
  assert(await activeCategory.evaluate(b => b === document.activeElement));
  await page.keyboard.press('e');
  assert.equal(await activeCategory.getAttribute('data-cat'), 'lights');
  await page.keyboard.press('q');
  assert.equal(await activeCategory.getAttribute('data-cat'), 'body');
  const step = by => page.locator(`.st .st-rail [data-z-st-step="${by}"]`);
  await step(1).click();
  assert.equal(await activeCategory.getAttribute('data-cat'), 'lights');
  await step(-1).click();
  assert.equal(await activeCategory.getAttribute('data-cat'), 'body');
  assert(await activeCategory.evaluate(tab => tab === document.activeElement));
  await page.keyboard.press('f');
  assert.equal(await page.evaluate(() => document.activeElement.id), 'st-gq');
  await page.keyboard.press('q');
  assert.equal(await page.locator('#st-gq').inputValue(), 'q', 'Typing must never switch tabs');
  await page.locator('#st-gq').fill('');
  await page.locator('.st .st-rail-b[data-cat=paint]').press('Enter');
  await page.locator('.st [data-act=st-light][data-k=pPc]').press('Enter');
  const swatches = page.locator('.st .st-swg .st-swo');
  const clearPaint = page.locator('.st .st-list .st-opt[data-act=st-light-pick]');
  const columns = await swatches.evaluateAll(cells => cells.filter(b => b.offsetTop === cells[0].offsetTop).length);
  assert(columns > 1 && columns < 92);
  await clearPaint.focus();
  for (const [key,index] of [['ArrowDown',0],['ArrowRight',1],['ArrowDown',columns+1],['End',92],['Home',0]]) {
    await page.keyboard.press(key);
    assert(await swatches.nth(index).evaluate(b => {
      const r = b.getBoundingClientRect();
      return b === document.activeElement && b.title === document.querySelector('.st [data-st-pvn]').textContent &&
        b.contains(document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2));
    }), key + ' should reveal the focused swatch and its name');
  }
  await page.keyboard.press('ArrowUp');
  assert(await clearPaint.evaluate(b => b === document.activeElement));
  assert(await page.locator('.st .st-ur [data-act=st-undo]').isDisabled(), 'Browsing paint must not apply it');
  await page.locator(`.st .st-rail-b[data-cat="${originalCategory}"]`).click();
  await camera(1040,940);
  await page.click('.st-cams [data-do=left]');
  await page.click('.st-cams [data-do=in]');
  const tall = await camera(1040,940);
  const wide = await camera(520,420);
  assert.equal(wide.lens,0, 'The separate compact stage has no lens shift');
  assert(tall.zoom < .99, 'Zoom button must change the camera');
  assert(wide.aspect > 1.5*tall.aspect && wide.distance < tall.distance*.89,
    'Resizing must refit the car to the new stage');
  assert(Math.abs(tall.zoom-wide.zoom)<.001, 'Keep the manual zoom');
  assert(tall.direction.every((v,i)=>Math.abs(wide.direction[i]-v)<.001), 'Keep the manual turn');
  const again = await camera(1040,940);
  assert(Math.abs(tall.distance-again.distance)<.001, 'Resizing back must not accumulate drift');
  await page.click('.st-cams [data-do=reset]');
  assert(Math.abs((await camera(original.width,original.height)).zoom-1)<.001);
  // A close view pauses the turntable. Leaving the wide layout can
  // resume it without a click or a redraw of the category controls.
  const spin = page.locator('.st-cams [data-act="ge-spin"]');
  await camera(1440,900);
  if (await spin.getAttribute('aria-pressed') === 'false') await spin.click();
  await page.click('.st [data-act="st-cat"][data-cat=wheels]');
  const close = await camera(1440,900);
  assert.equal(close.preset,'wheels');
  assert(!close.spinning && !close.rotating);
  assert.equal(await spin.getAttribute('aria-pressed'),'false');
  const resumed = await camera(780,670);
  assert.equal(resumed.preset,'');
  assert(resumed.spinning && resumed.rotating);
  assert.equal(await spin.getAttribute('aria-pressed'),'true','Report turntable restart after resize');
  await camera(original.width,original.height);
  await spin.click();
  assert.equal(await spin.getAttribute('aria-pressed'),'false');
  // The last category must stay readable when the parts list takes
  // focus and the window narrows. Keep all camera actions reachable.
  const more = page.locator('.st [data-act=st-cat][data-cat=more]');
  await more.focus();
  await page.keyboard.press('Enter');
  await page.locator('.st #st-gq').focus();
  const minimum = await camera(800,600);
  assert.equal(minimum.width,800);
  assert.equal(minimum.height,600);
  assert(await more.evaluate(tab => {
    const rail = tab.closest('.st-rail').getBoundingClientRect(), box = tab.getBoundingClientRect();
    const cams = document.querySelector('.st .st-cams');
    return tab.getAttribute('aria-pressed') === 'true' && box.width > 0 &&
      box.left >= rail.left - 1 && box.right <= rail.right + 1 &&
      cams.scrollWidth <= cams.clientWidth + 1 && document.activeElement.id === 'st-gq';
  }), 'Resizing clipped the active Studio category or the camera controls');
  await camera(original.width,original.height);
  // A long section title and its selected finish must fit together even
  // with the Studio controls stacked above the car.
  await page.click('.st [data-act=st-cat][data-cat=interior]');
  await camera(390,744);
  const finishRow = page.locator('.st [data-act=st-chopen][data-cat="1235"]');
  const onScreen = (el, focused) => {
    const box = el.getBoundingClientRect();
    return (!focused || document.activeElement === el) && [box.top + 2, box.bottom - 2].every(y =>
      el.contains(document.elementFromPoint(box.left + box.width / 2, y)));
  };
  await finishRow.press('Enter');
  const back = page.locator('.st [data-act=st-chclose]');
  await page.locator('.st [data-act=st-chpick][data-w="1302"]').press('Enter');
  const receipt = page.locator('.st .st-toast');
  assert(await receipt.locator('span').evaluate(t => t.scrollWidth <= t.clientWidth + 1),
    'Keep the changed part name readable beside the mobile camera controls');
  assert(await receipt.evaluate(t => {
    const box = t.getBoundingClientRect();
    const view = t.parentElement.querySelector('.st-stage').getBoundingClientRect();
    const controls = t.parentElement.querySelector('.st-cams').getBoundingClientRect();
    return box.top >= view.bottom - 1 && controls.width >= 44 &&
      (box.left >= controls.right || box.right <= controls.left);
  }), 'Keep the mobile preview and camera controls clear of the notification');
  assert(await receipt.locator('[data-act=st-undo]').evaluate(onScreen, false), 'Keep Undo clear of the mobile toolbar');
  await back.press('Enter');
  await finishRow.press('Enter');
  const selected = page.locator('.st [data-act=st-chpick][aria-pressed=true]');
  await selected.waitFor();
  assert(await page.locator('.st-ph h3').evaluate(h => h.scrollWidth <= h.clientWidth + 1),
    'Wrap the entire Interior title on narrow screens');
  assert(await selected.evaluate(onScreen, true), 'Keep the focused finish inside the visible part of the list');
  assert(await selected.evaluate(b => {
    const factory = b.querySelector('.st-tag');
    return factory && getComputedStyle(factory).color === getComputedStyle(b).color;
  }), 'Keep the Factory label legible on a selected finish');
  const bookmark = page.locator('.st [data-act=st-fav][data-w="1302"]');
  await page.keyboard.press('Tab');
  for (const pressed of ['true', 'false']) {
    await page.keyboard.press('Enter');
    assert.equal(await bookmark.getAttribute('aria-pressed'), pressed);
    assert(await bookmark.evaluate(onScreen, true), 'Redrawing the compact list must keep its focused star in view');
  }
  await back.press('Enter');
  assert(await finishRow.evaluate(onScreen, true), 'Restore focus to the visible Interior row');
  await camera(original.width,original.height);
  await page.locator('.st .st-ur [data-act=st-undo]').click();
  // Keep the second option in Favourites without changing the car, even
  // when the panel redraws between a keyboard press and the next action.
  await page.click('.st [data-act="st-cat"][data-cat=body]');
  const row = page.locator('.st [data-act=st-chopen][data-cat="1234"]');
  await row.hover();
  await page.waitForFunction(() => {
    const b = document.querySelector('.st [data-act=st-chopen][data-cat="1234"]');
    return b?.matches(':hover') && !b.getAnimations({subtree:true}).some(a => a.playState === 'running');
  });
  assert.equal(await row.evaluate(b => {
    const note = b.querySelector('.st-no3d');
    return note && note.getClientRects().length > 0 && getComputedStyle(note).color === getComputedStyle(b).color;
  }), true, 'Keep the preview limitation legible on a highlighted row');
  await page.click('.st [data-act=st-chopen][data-cat="1234"]');
  const localSearch = page.locator('.st [data-st-q]');
  assert.equal(await localSearch.getAttribute('placeholder'), 'Search this category');
  assert.notEqual(await localSearch.getAttribute('placeholder'), await page.locator('#st-gq').getAttribute('placeholder'));
  const stars = page.locator('.st [data-act=st-fav]');
  await stars.nth(1).waitFor();
  const star = stars.nth(1);
  assert.equal(await star.evaluate(b => b.tagName === 'BUTTON' && !b.parentElement.closest('button')), true,
    'Favourites must be independent keyboard controls');
  const w = await star.getAttribute('data-w');
  const choice = page.locator(`.st [data-act=st-chpick][data-w="${w}"]`);
  const current = await choice.getAttribute('aria-pressed');
  assert.equal(current, 'false');
  // A favourite changes a local bookmark, never the undo stack for vehicle
  // edits. Its notification must not undo the preceding change to the car.
  const notice = page.locator('.st .st-toast[role=status]');
  const checkNotice = async editable => {
    await notice.waitFor();
    assert.equal(await notice.locator('button[data-act=st-undo]').count(), Number(editable),
      'Undo in a Studio notification must belong to that change');
    assert(await notice.evaluate(el => {
      const t = el.getBoundingClientRect();
      return t.width > 0 && t.height > 0 && t.left >= 0 && t.right <= innerWidth &&
        ['.st-rail', '.st-list', '.st-gbar', '.z-st-facts'].every(sel => {
          const b = document.querySelector('.st ' + sel)?.getBoundingClientRect();
          return !b?.width || !b.height || t.bottom <= b.top || t.top >= b.bottom || t.right <= b.left || t.left >= b.right;
        });
    }), 'Studio notification covers a part, category or stats');
  };
  await choice.focus();
  await page.keyboard.press('Tab');
  for (const [key, pressed] of [['Enter','true'],['Space','false']]) {
    assert.equal(await star.and(page.locator(':focus')).count(), 1);
    await page.keyboard.press(key);
    assert.equal(await star.getAttribute('aria-pressed'), pressed);
    await checkNotice(false);
    assert.equal(await choice.getAttribute('aria-pressed'), current);
    assert.equal(await page.locator('.st .st-ur [data-act=st-undo]').isDisabled(), true);
  }
  // At the smallest width for the wide layout, a genuine change to
  // the synthetic part must still have its own unobstructed Undo.
  await camera(800,600);
  await choice.click();
  await checkNotice(true);
  await notice.locator('button[data-act=st-undo]').click();
  await notice.waitFor({state:'detached'});
  assert.equal(await page.locator('.st .st-ur [data-act=st-undo]').isDisabled(), true);
  assert.equal(await choice.getAttribute('aria-pressed'), current);
  await page.click('.st [data-act=st-chclose]');
  await more.press('Enter');
  for (const action of ['st-redo','st-undo']) {
    await page.locator(`.st .st-ur [data-act=${action}]`).click();
    await page.waitForFunction(() => {
      const tab = document.querySelector('.st .st-rail-b.is-on[data-cat=more]');
      if (!tab) return false;
      const r = tab.getBoundingClientRect(), rail = tab.parentElement.getBoundingClientRect();
      return r.left >= rail.left - 1 && r.right <= rail.right + 1 &&
        tab.contains(document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2));
    });
  }
  assert(await page.locator('.st .st-ur [data-act=st-undo]').isDisabled());
  await page.locator('.st .st-rail-b[data-cat=body]').press('Enter');
  await camera(original.width,original.height);
  const zemaSearch = await partSearch(page, true);
  // Reopening a search must leave the browser editing the same input.
  // Detaching on focus can insert the next query before the old one.
  const search = page.locator('.st [data-st-gq]');
  await search.fill('rim');
  await page.click('.st [data-act=st-gclose]');
  assert.equal(await search.inputValue(), 'rim');
  const field = await search.elementHandle();
  await search.fill('bumper');
  assert.equal(await search.inputValue(), 'bumper');
  assert(await field.evaluate(el => el.isConnected && el === document.activeElement),
    'Reopening a part search should retain the original input and selection');
  await field.dispose();
  assert.equal(await search.evaluate(el => el === document.activeElement), true);
  await search.fill('');
  await page.click('.st [data-act=st-chopen][data-cat="1234"]');
  await stars.nth(1).click();
  await page.click('.st [data-act=st-cat][data-cat=merge]');
  const remove = page.locator('.st .st-fav-box [data-act=st-fav]');
  await remove.focus();
  await page.keyboard.press('Enter');
  assert.equal(await remove.count(), 0);
  assert.equal(await page.locator('.st [data-act=st-cat][data-cat=merge]').evaluate(b => b === document.activeElement), true,
    'Removing the final favourite must return focus to the current section');
  // In a short window the camera receipt scrolls away. Keep malformed
  // codes and the reason for rejection at the field where they can be fixed.
  await camera(520,420);
  await page.locator('.st [data-act=st-cat][data-cat=presets]').press('Enter');
  const code = page.locator('.st [data-st-pre-in]');
  const importCode = page.locator('.st [data-act=st-pre-import]');
  await code.fill('bad-preset');
  await importCode.press('Enter');
  await page.locator('.st .st-pre-f [role=alert], .st .st-toast').filter({hasText: /preset code/i}).first().waitFor();
  assert.equal(await code.inputValue(), 'bad-preset', 'Keep the rejected preset for correction');
  const problem = page.locator('.st .st-pre-f [role=alert]');
  assert(await problem.evaluate(onScreen, false), 'Show the reason in the current panel');
  assert(await importCode.evaluate(onScreen, true), 'Stay on the visible preset import action');
  assert.equal(await code.getAttribute('aria-invalid'), 'true');
  await code.fill('correcting');
  assert.equal(await problem.count(), 0);
  assert.equal(await code.getAttribute('aria-invalid'), null);
  await finish();

  const standard = await start(browser, base, false, false, fixture);
  await standard.page.evaluate(() => {
    sessionStorage.setItem('mm-hq-ask','0');
    localStorage.setItem('save-garage-studio-tips','1');
  });
  await standard.enter('garage');
  await standard.page.click('#ga-tab-merge');
  const second = standard.page.locator('.st .st-car[data-car="v:00001002"]');
  if (await second.getAttribute('aria-pressed') !== 'true') await second.click();
  await standard.page.waitForFunction(() => renderChecks.builds.some(b => b.where === 'studio' && b.asset === 'second'));
  await standard.page.locator('.st .st-rail-b[data-cat=body]').press('Enter');
  assert.deepEqual(await partSearch(standard.page, false), zemaSearch);
  await standard.finish();
  return {sameRecord:true, installedAgain:true, privateBuffersFreed:true, reducedMotion:true};
};

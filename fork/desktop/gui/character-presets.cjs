const assert = require('node:assert/strict');
const path = require('node:path');
module.exports = async function characterPresets(page) {
  const calls = [];
  await page.route('**/api/character-preview', route=>{
    calls.push(route.request().postDataJSON());
    return route.fulfill({json:{ok:true,changed:true}});
  });
  const button = k=>page.locator('[data-cp="'+k+'"]');
  const open = async () => {
    await page.evaluate(()=>editor.characterPresets(editor.slot));
    await button('close').waitFor();
  };
  const draft = () => page.evaluate(()=>JSON.stringify(editor.draft));
  await page.evaluate(()=>{
    const {S,slot}=editor;
    S.wd.exp=true; S.wd.who='lucia';
    S.items[slot.file]={
      barber:{characters:[{key:'lucia',current:{style:{id:'aaaaaaaa'}}}],
        offer:{lucia:{style:[{id:'aaaaaaaa',name:'Short cut'},{id:'bbbbbbbb',name:'Long cut'}]}}},
      eyeColour:{lucia:{on:true,current:'33333333',offer:[{hash:'33333333',label:'Blue'}]}}
    };
  });
  const initial=await draft();
  await open();
  await page.fill('[data-cp-name]','Holiday');
  await button('save').click();
  assert.equal(await page.inputValue('[data-cp-shelf]'),'0');
  await button('duplicate').click();
  await page.fill('[data-cp-name]','Holiday 2');
  await button('save').click();
  assert.equal(await page.inputValue('[data-cp-name]'),'Holiday 2');
  await button('close').click();
  await page.reload();
  await page.evaluate(()=>{
    const {S,slot}=editor;
    S.wd.exp=true; S.wd.who='lucia';
    S.items[slot.file]={barber:{characters:[{key:'lucia',current:{style:{id:'bbbbbbbb'}}}],
        offer:{lucia:{style:[{id:'aaaaaaaa',name:'Short cut'},{id:'bbbbbbbb',name:'Long cut'}]}}},
      eyeColour:{lucia:{on:true,current:'55555555',offer:[{hash:'33333333',label:'Blue'},{hash:'55555555',label:'Green'}]}}};
  });
  await open();
  await page.selectOption('[data-cp-shelf]','0');
  assert.equal(await page.inputValue('[data-cp-name]'),'Holiday');
  const event=page.waitForEvent('download');
  await button('export').click();
  const link=await event;
  assert.equal(link.suggestedFilename(),'lucia.sgcharacter.json');
  const chunks=[];
  for await (const chunk of await link.createReadStream()) chunks.push(chunk);
  const buffer=Buffer.concat(chunks);
  assert(!buffer.toString().includes('SARC'));
  const load=async content=>{
    const choose=page.waitForEvent('filechooser');
    await button('import').click();
    await (await choose).setFiles({name:'sample.json',mimeType:'application/json',buffer:content});
  };
  await load(Buffer.from('{"name":"untrusted","raw":[]}'));
  await page.waitForFunction(()=>document.querySelector('.character-presets [role=status]').textContent==='Invalid character preset');
  assert(await button('apply').isDisabled());
  await load(buffer);
  await page.waitForFunction(()=>document.querySelector('[data-cp-shelf]').value==='-2');
  await page.setViewportSize({width:320,height:600});
  assert(await page.locator('.character-presets').evaluate(d=>d.scrollWidth<=d.clientWidth+1));
  await page.setViewportSize({width:1280,height:720});
  await page.uncheck('[data-part="eyes"]');
  assert(await button('apply').isDisabled());
  await button('check').click();
  await page.waitForSelector('[data-cp="apply"]:enabled');
  assert.equal(await draft(),initial);
  assert.deepEqual(calls[0].edits,{barber:{lucia:{style:'aaaaaaaa'}}});
  if (process.env.SG_SHOTS) await page.screenshot({path:path.join(process.env.SG_SHOTS,'preset.png')});
  await button('apply').click();
  const staged=JSON.parse(await draft());
  assert.equal(staged.barber.lucia.style,'aaaaaaaa');
  assert.equal(staged.eyeColour,undefined);
  await open();
  await button('undo').click();
  assert.equal(await draft(),initial);
  await open();
  await page.selectOption('[data-cp-shelf]','1');
  page.once('dialog',d=>d.accept());
  await button('delete').click();
  assert.equal(await page.locator('[data-cp-shelf] option').count(),2);
  await page.selectOption('[data-cp-shelf]','0');
  await button('check').click();
  await page.waitForSelector('[data-cp="apply"]:enabled');
  await page.evaluate(()=>{editor.S.wd.exp=false;});
  await button('apply').click();
  assert.equal(await draft(),initial);
  await button('close').click();
  await page.reload();
  console.log('Character preset, selection, persistence, stale gate and undo passed');
};

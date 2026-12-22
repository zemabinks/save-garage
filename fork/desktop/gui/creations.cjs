// The browser uses the real local storage implementation with a fresh temporary database.
const assert=require('node:assert/strict');
const fs=require('node:fs');
const os=require('node:os');
const path=require('node:path');
const {spawn}=require('node:child_process');
const readline=require('node:readline');

module.exports=async function library(page) {
  const root=path.resolve(__dirname,'../../..');
  const folder=fs.mkdtempSync(path.join(os.tmpdir(),'sg-library-'));
  const child=spawn(process.env.SG_TEST_PYTHON||'python3',['-IB','-u','-c',`
import sys,json
sys.path.insert(0,'engine')
import creations, vehicleshare
print(json.dumps(vehicleshare.encode(dict(model='440851d8',preset='00000000',name=['00000000']*2,
                                         plate='ABC12345', words=['12345678'],rows=[]))))
for line in sys.stdin:
    try: print(json.dumps(creations.request(sys.argv[1],json.loads(line))))
    except ValueError as exc: print(json.dumps({'error':str(exc)}))
`,folder],{cwd:root,stdio:['pipe','pipe','inherit']});
  const lines=readline.createInterface({input:child.stdout})[Symbol.asyncIterator]();
  const next=async()=>JSON.parse((await lines.next()).value);
  const api=async route=>{
    child.stdin.write(route.request().postData()+'\n');
    const json=await next();
    return route.fulfill({status:json.error?400:200,json});
  };
  const b=k=>page.locator('[data-lib="'+k+'"]'), field=k=>page.locator('[data-field='+k+']');
  const count=async n=>page.waitForFunction(n=>document.querySelectorAll('.lib-row').length===n,n);
  try {
    const vehicle=await next();
    await page.route('**/api/creations',api);
    await page.evaluate(()=>{
      editor.S.tab='wardrobe'; editor.S.wd.who='lucia'; editor.S.wd.exp=true;
      editor.S.items[editor.slot.file]={eyeColour:{lucia:{on:true,current:'55555555',offer:[{hash:'55555555',label:'Green'}]}}};
      editor.characterPresets(editor.slot);
    });
    await page.fill('[data-cp-name]','Summer');
    await page.click('[data-cp=library]');
    await field('name').waitFor();
    assert.equal(await field('name').inputValue(),'Summer');
    await field('description').fill('<img src=x onerror=alert(1)>');
    await field('collection').fill('OFFLINE');
    await field('tags').fill('day');
    await b('save').click();
    await b('open').waitFor();
    assert.equal(await page.locator('.creations img').count(),0);
    await b('favorite').click();
    await page.locator('[data-lib=favorite]',{hasText:'★'}).waitFor();
    const event=page.waitForEvent('download'); await b('export').click();
    const link=await event;
    const chunks=[];
    for await(const chunk of await link.createReadStream()) chunks.push(chunk);
    const portable=Buffer.concat(chunks);
    assert(!/OFFLINE|SARC|session-a|favorite|revision/.test(portable.toString()));
    await b('duplicate').click();
    await field('name').fill('Winter');
    await b('save').click(); await b('edit').click();
    await field('name').fill('Snow');
    await b('save').click(); await b('copy').waitFor();
    await b('back').click(); await count(2);
    await page.reload();
    await page.evaluate(()=>{fleet(); editor.library();});
    await count(2);
    const draft=()=>page.evaluate(()=>JSON.stringify(editor.draft));
    const before=await draft();
    await page.fill('[data-search]','snow'); await count(1);
    await page.click('.lib-row');
    page.once('dialog',d=>d.accept());
    await b('delete').click(); await count(0);
    await page.fill('[data-search]',''); await count(1);
    await b('import').click();
    await page.setInputFiles('[data-file]',{name:'import.json',mimeType:'application/json',buffer:portable});
    await b('save').click(); await b('edit').waitFor(); await b('back').click(); await count(2);
    const codes=await page.evaluate(()=>[
      SGOutfitShare.encode('lucia',[['12345678','00000001']],'00000001',0),
      SGShareCode.presetEncode({name:'Sport',model:'440851d8',items:[['','11223344']]},null)
    ]);
    for (const code of [...codes,vehicle]) {
      await b('import').click();
      await page.fill('[data-input]',code);
      await b('read').click();
      await b('save').click();
      await b('edit').waitFor(); await b('back').click();
    }
    await count(5);
    await page.setViewportSize({width:320,height:680});
    assert(await page.locator('.creations').evaluate(e=>e.scrollWidth<=e.clientWidth));
    if (process.env.SG_SHOTS) await page.screenshot({path:path.join(process.env.SG_SHOTS,'library.png')});
    await page.check('[data-star]'); await count(1);
    await page.uncheck('[data-star]'); await count(5);
    await page.selectOption('[data-type]','vehicle'); await count(1);
    await page.click('.lib-row');
    await b('open').waitFor();
    await page.route('**/api/garage/import',route=>route.fulfill({json:{refused:'share_bad_code'}}));
    await b('open').click();
    await page.locator('#vsh-code').waitFor();
    assert.equal(await page.inputValue('#vsh-code'),vehicle);
    assert.equal(await draft(),before);
    console.log('Library passed storage, reload, rename, duplicate, delete, export, reimport, filters, four types and draft safety.');
  } catch(e) {
    console.error((await page.locator('.creations').allTextContents()).join().slice(-440));
    throw e;
  } finally {
    child.stdin.end();
    if (child.exitCode===null) await new Promise(resolve=>child.once('exit',resolve));
    fs.rmSync(folder,{recursive:true,force:true});
  }
};

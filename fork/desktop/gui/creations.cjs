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
import sys,json,os,threading
sys.path.insert(0,'engine')
import creations, vehicleshare, community_client
sys.path.insert(0,'fork')
from community import server
service=server.make_server(os.path.join(sys.argv[1],'separate.sqlite3'),0)
os.environ.update(SAVEGARAGE_COMMUNITY_PORT=str(service.server_port),SAVEGARAGE_COMMUNITY_OWNER='t'*48)
threading.Thread(target=service.serve_forever,daemon=True,kwargs={'poll_interval':.02}).start()
print(json.dumps(vehicleshare.encode(dict(model='440851d8',preset='00000000',name=['00000000']*2,
                                         plate='ABC12345', words=['12345678'],rows=[]))))
for line in sys.stdin:
    try:
        path,body=json.loads(line)
        if path=='/api/garage/import':
            car=vehicleshare.decode(body['code'])
            assert car['plate'] in vehicleshare.PLACEHOLDERS
            result=dict(cars=[vehicleshare.preview(b'',car)])
        elif path=='/api/local-community':
            result=community_client.request(body)
        else:
            result=dict(creations.request(sys.argv[1],body),community=True,publisher=True)
        print(json.dumps(result))
    except ValueError as exc: print(json.dumps({'error':str(exc)}))
`,folder],{cwd:root,stdio:['pipe','pipe','inherit']});
  const lines=readline.createInterface({input:child.stdout})[Symbol.asyncIterator]();
  const next=async()=>JSON.parse((await lines.next()).value);
  const api=async route=>{
    child.stdin.write(JSON.stringify([new URL(route.request().url()).pathname,route.request().postDataJSON()])+'\n');
    const json=await next();
    return route.fulfill({status:json.error?400:200,json});
  };
  const b=k=>page.locator('[data-lib="'+k+'"]'), field=k=>page.locator('[data-field='+k+']');
  const count=async n=>page.waitForFunction(n=>document.querySelectorAll('.lib-row').length===n,n);
  try {
    const vehicle=await next();
    await page.route('**/api/creations',api);
    await page.route('**/api/local-community',api);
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
    await b('review').click();
    await b('publish').waitFor();
    assert.match(await page.innerText('[data-vehicle-review]'),/Comet S2/);
    assert(!(await page.locator('.creations textarea[readonly]').inputValue()).includes('ABC12345'));
    await b('cancel-review').click();
    await b('review').click(); await b('publish').click();
    await b('withdraw').waitFor();
    await b('try').waitFor();
    assert.match(await page.innerText('[data-vehicle-review]'),/Comet S2/);
    if (process.env.SG_SHOTS) await page.screenshot({path:path.join(process.env.SG_SHOTS,'published-local.png')});
    await page.locator('[data-content] [data-lib=discover]').click();
    await page.fill('[data-query]','Comet');
    if (process.env.SG_SHOTS) await page.screenshot({path:path.join(process.env.SG_SHOTS,'discover.png')});
    await page.locator('[data-query]').press('Enter');
    await page.locator('[data-remote]').first().click();
    await page.route('**/api/garage/import',api);
    await b('try').click();
    await page.locator('[data-vsh=target]').waitFor();
    assert.equal(await page.inputValue('[data-vsh=target]'),'');
    assert.notEqual(await page.inputValue('#vsh-code'),vehicle);
    assert.equal(await draft(),before);
    await page.evaluate(()=>editor.library());
    await count(5);
    await page.selectOption('[data-type]','vehicle'); await count(1);
    await b('discover').click();
    await page.locator('[data-remote]').first().click();
    await b('receive').click(); await field('name').waitFor();
    assert(!(await page.isChecked('[data-favorite]')));
    assert.equal(await draft(),before);
    await b('back').click();
    await page.locator('[data-favorite]').waitFor({state:'detached'});
    await count(1);
    await b('discover').click();
    await page.locator('[data-remote]').first().click();
    await b('receive').waitFor();
    assert.equal(await b('star-copy').count(),1);
    await b('star-copy').click(); await field('name').waitFor();
    assert(await page.isChecked('[data-favorite]'));
    await field('name').fill('Offline test build');
    await field('collection').fill('Weekend');
    if (process.env.SG_SHOTS) await page.screenshot({path:path.join(process.env.SG_SHOTS,'favorite-copy.png')});
    await b('save').click();
    await b('edit').waitFor();
    assert.equal(await b('favorite').getAttribute('aria-pressed'),'true');
    assert.equal(await draft(),before);
    await b('back').click();
    await count(2);
    await page.route('**/api/local-community',r=>r.abort());
    await b('discover').click();
    await page.locator('.creations [role=status]',{hasText:'Community unavailable'}).waitFor();
    await page.check('[data-star]'); await count(1);
    assert.match(await page.locator('.lib-row').innerText(),/Offline test build/);
    await page.click('.lib-row');
    await b('favorite').waitFor();
    await b('favorite').click();
    await page.locator('[data-lib=favorite][aria-pressed=false]').waitFor();
    await b('back').click(); await count(0);
    await page.uncheck('[data-star]'); await count(2);
    // Keep the new copy separate. The original still includes the local fields.
    await page.locator('.lib-row').filter({hasNotText:'Offline test build'}).click();
    await page.route('**/api/garage/import',route=>route.fulfill({json:{refused:'share_bad_code'}}));
    await b('open').click();
    await page.locator('#vsh-code').waitFor();
    assert.equal(await page.inputValue('#vsh-code'),vehicle);
    assert.equal(await draft(),before);
    // Exercise the full shelf limit without writing hundreds of duplicate records.
    await page.reload();
    await page.route('**/api/creations',async route=>{
      if(route.request().postDataJSON().op!=='list') return route.fallback();
      child.stdin.write(JSON.stringify(['/api/creations',{op:'list'}])+'\n');
      const data=await next();
      const fillers=Array.from({length:500-data.items.length},(_,i)=>({
        ...data.items[0],name:'Build '+i,id:i.toString(16).padStart(32,'0'),favorite:false
      }));
      return route.fulfill({json:{...data,items:fillers.concat(data.items)}});
    });
    const start=Date.now();
    await page.evaluate(()=>{fleet(); editor.library();});
    await page.locator('.lib-row').first().waitFor();
    console.log('500 entries, first view ms',Date.now()-start,'rows',await page.locator('.lib-row').count());
    assert.equal(await page.locator('.lib-row').count(),24);
    await b('forward').click();
    assert.match(await page.locator('.lib-row').first().innerText(),/Build 24/);
    await b('previous').click();
    await page.fill('[data-search]','build 493'); await count(1);
    await page.fill('[data-search]',''); await count(24);
    await page.check('[data-star]'); await count(1);
    await page.uncheck('[data-star]'); await count(24);
    await b('last').click(); await count(20);
    const last=page.locator('.lib-row').last();
    const id=await last.getAttribute('data-id');
    await last.click(); await b('back').click(); await last.waitFor(); await count(20);
    assert.equal(await page.evaluate(()=>document.activeElement.dataset.id),id);
    assert(await page.locator('.creations').evaluate(e=>e.scrollWidth<=e.clientWidth));
    await b('first').click(); await count(24);
    if(process.env.SG_SHOTS) await page.screenshot({path:path.join(process.env.SG_SHOTS,'full.png')});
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

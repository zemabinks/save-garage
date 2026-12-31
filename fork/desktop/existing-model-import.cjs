'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const net = require('node:net');
const os = require('node:os');
const path = require('node:path');
const {spawn} = require('node:child_process');
const {once} = require('node:events');
const {setTimeout: delay} = require('node:timers/promises');
const [repo, exe, archive, cars, files, evidence] = process.argv.slice(2);
const {chromium} = require(require.resolve('playwright-core', {paths:[path.join(repo,'fork/desktop/gui'),__dirname]}));

async function run() {
  const temp = await fs.mkdtemp(path.join(os.tmpdir(), 'garage-existing-'));
  const server = net.createServer();
  server.listen(0, '127.0.0.1');
  await once(server, 'listening');
  const port = server.address().port;
  await new Promise(resolve => server.close(resolve));
  // A local CONNECT proxy creates a deterministic network failure without contacting the model publisher.
  const proxyRequests = [];
  const proxySockets = new Set();
  const proxy = net.createServer(socket => {
    proxySockets.add(socket);
    socket.on('close', () => proxySockets.delete(socket));
    socket.on('error', () => {});
    socket.once('data', data => {
      proxyRequests.push(data.toString('ascii').split('\r\n')[0]);
      socket.end('HTTP/1.1 407 Proxy Authentication Required\r\nContent-Length: 0\r\nConnection: close\r\n\r\n');
    });
  });
  proxy.listen(0, '127.0.0.1');
  await once(proxy, 'listening');
  const proxyURL = 'http://127.0.0.1:' + proxy.address().port;
  const base = 'http://127.0.0.1:' + port;
  const profile = path.join(temp,'disposable-profile');
  let folder = path.join(temp,'Chosen storage Å');
  await fs.mkdir(folder);
  folder = await fs.realpath(folder);
  const service = spawn(exe, ['--port',String(port),'--no-browser'], {env:{
    ...process.env, GARAGEDEV_DATA_DIR:profile, SAVEGARAGE_DATA:profile, SAVEGARAGE_DESKTOP:'1', SAVEGARAGE_NO_BROWSER:'1',
    https_proxy:proxyURL, HTTPS_PROXY:proxyURL, all_proxy:proxyURL, ALL_PROXY:proxyURL,
    no_proxy:'127.0.0.1,localhost,::1', NO_PROXY:'127.0.0.1,localhost,::1'
  },stdio:'ignore'});
  const stopped = once(service,'exit');
  let browser;
  try {
    let ready = false;
    for (let i=0; i<720 && service.exitCode===null; i++) {
      if (await fetch(base+'/api/state').then(r=>r.ok,()=>false)) { ready=true; break; }
      await delay(500);
    }
    assert(ready,'Packaged service must start, exit='+service.exitCode);
    browser = await chromium.launch({channel:'chrome',headless:true});
    const page = await browser.newPage();
    let nativeRequests=0;
    await page.route(base+'/api/mymods/hq/pick-folder',route=>{
      nativeRequests++;
      return route.fulfill({json:{path:nativeRequests===1 ? null : folder}});
    });
    page.setDefaultTimeout(40000);
    page.on('pageerror', e=>console.log('Page error',e.message));
    page.on('request', r=>{const u=new URL(r.url());if(r.method()==='POST' && u.pathname.includes('mymods/hq')) console.log('Model action',u.pathname);});
    await page.goto(base);
    const dialog = page.locator('.cm-dialog[open]').first();
    const pink = dialog.getByRole('button',{name:'Download models',exact:true});
    const chooser = page.getByRole('dialog',{name:'Choose model storage'});
    const native = process.platform==='darwin' || process.platform==='win32';
    async function chooseStorage(open) {
      const picked = native ? page.waitForResponse(base+'/api/mymods/hq/pick-folder') : Promise.resolve();
      await open();
      await picked;
      await page.waitForFunction(() => {
        const modal=document.querySelector('.cm-destination[open]');
        return modal && !modal.querySelector('[data-native]').disabled &&
          !modal.querySelector('[data-cm-confirm]').disabled;
      });
    }
    async function openChooser() {
      await pink.click();
      await chooseStorage(() => dialog.locator('[data-cm-auto]').click());
    }
    await openChooser();
    assert((await chooser.locator('input').inputValue()).endsWith('car-editor'));
    const viewport = page.viewportSize();
    await page.setViewportSize({width:390, height:844});
    await page.evaluate(() => SGAppearance.chooseSize('200'));
    assert(await chooser.locator('input').evaluate(input => input.clientWidth > 150),
      'The folder path should remain readable with large text');
    await page.evaluate(() => SGAppearance.chooseSize('100'));
    await page.setViewportSize(viewport);
    await chooser.getByRole('button',{name:'Cancel'}).click();
    assert.equal((await (await fetch(base+'/api/mymods/hq')).json()).state,'idle');
    await openChooser();
    if (native) assert.equal(await chooser.locator('input').inputValue(),folder);
    await chooser.locator('input').fill(folder);
    await chooser.getByRole('button',{name:'Go',exact:true}).click();
    const target=path.join(folder,'Garage Studio Models');
    try {
      await page.waitForFunction(({target,mac}) => {
        const text=document.querySelector('.cm-destination[open] [role=status]')?.textContent || '';
        return mac ? text.normalize('NFC').includes(target.normalize('NFC')) : text.includes(target);
      },{target,mac:process.platform==='darwin'});
    } catch (error) {
      console.log('Selected folder status:',await chooser.getByRole('status').textContent());
      throw error;
    }
    await chooser.getByRole('button',{name:'Install here'}).click();
    try {
      await dialog.getByText('Error code: download_proxy',{exact:true}).waitFor();
    } catch (error) {
      const status = await (await fetch(base+'/api/mymods/hq')).json();
      const diag = await (await fetch(base+'/api/mymods/hq/diagnostics')).json();
      console.log('Controlled outage diagnostics', {state:status.state,error:status.error,done:status.done,http:diag.http,proxyRequests});
      throw error;
    }
    const diagnostic = await (await fetch(base+'/api/mymods/hq/diagnostics')).json();
    assert.equal(diagnostic.http,407);
    assert(proxyRequests.length > 0 && proxyRequests.every(line => line.startsWith('CONNECT ')));
    assert.equal(diagnostic.partialBytes,0);
    assert.equal((await (await fetch(base+'/api/mymods/hq')).json()).done,0);
    const record = JSON.parse(await fs.readFile(path.join(profile,'model-location.json'),'utf8'));
    const installed=await fs.realpath(target);
    assert.equal(process.platform==='darwin' ? record.folder.normalize('NFC') : record.folder,
                 process.platform==='darwin' ? installed.normalize('NFC') : installed);
    if (process.platform==='darwin' || process.platform==='win32') assert(nativeRequests>=2);
    await dialog.getByRole('button',{name:'Import models'}).click();
    const source = dialog.getByRole('textbox',{name:'Folder or ZIP file on this computer'});
    await dialog.locator('.cm-picker .cm-folder-list').waitFor();
    if (native) {
      assert(await dialog.getByRole('button', {name:'Choose ZIP'}).isVisible());
      assert(await dialog.getByRole('button', {name:'Choose folder'}).isVisible());
    }
    await source.fill(archive);
    const [listed] = await Promise.all([
      page.waitForResponse(r=>new URL(r.url()).pathname==='/api/mymods/hq/ls' && r.request().postDataJSON().path===archive),
      dialog.getByRole('button',{name:'Open',exact:true}).click()
    ]);
    const result = await listed.json();
    console.log('Selected archive',result.found?.cars,result.found?.files,'dialogs',await page.locator('dialog[open]').evaluateAll(nodes=>nodes.map(el=>[el.className,el.innerText.slice(-340)])));
    assert.equal(result.found.cars,Number(cars));
    const importButton=dialog.getByRole('button',{name:'Import this ZIP'});
    await importButton.waitFor();
    await source.fill(folder);
    assert.equal(await importButton.count(),0,'An edited path must invalidate the old archive');
    await source.fill(archive);
    await source.press('Enter');
    await importButton.waitFor();
    console.log('Preview of selected ZIP:',await dialog.locator('.cm-picker p').innerText());
    console.log('Import button enabled:',await importButton.isEnabled());
    await chooseStorage(() => importButton.press('Enter'));
    const destination = await chooser.locator('input').inputValue();
    const normalize = value => process.platform==='darwin' ? value.normalize('NFC') : value;
    // The native picker returns the parent. Linux opens the remembered model directory.
    assert.equal(normalize(destination),normalize(native ? folder : record.folder));
    assert(normalize(await chooser.getByRole('status').innerText()).includes(normalize(target)));
    const [post] = await Promise.all([
      page.waitForRequest(r => r.method()==='POST' && new URL(r.url()).pathname==='/api/mymods/hq/import'),
      chooser.getByRole('button',{name:'Import here',exact:true}).click(),
    ]);
    assert.equal(post.postDataJSON().path,archive);
    assert.equal(post.postDataJSON().destination,destination);
    let status, previous;
    const deadline=Date.now()+(Number(cars)===184 ? 75 : 15)*60*1000;
    do {
      status=await (await fetch(base+'/api/mymods/hq')).json();
      if (previous!==status.state+status.stage) {
        console.log('Import',status.state,status.stage,status.have,status.error);
        previous=status.state+status.stage;
      }
      if (status.state==='done' && status.ready) break;
      if (status.state==='error' && status.error!=='download_proxy') throw new Error(JSON.stringify(status));
      await delay(800);
    } while (Date.now()<deadline);
    assert(status.ready);
    assert.deepEqual(status.have,{cars:Number(cars),files:Number(files)});
    const index = await (await fetch(base+'/mm-hq/index.json')).json();
    assert.equal(Object.keys(index.cars).length,Number(cars));
    const diskIndex = JSON.parse(await fs.readFile(path.join(record.folder,'mm-hq/index.json'),'utf8'));
    assert.deepEqual(index,diskIndex);
    const body = Object.values(index.cars)[0];
    const glb = Buffer.from(await (await fetch(base+'/mm-hq/'+body+'.glb')).arrayBuffer());
    assert.equal(glb.subarray(0,4).toString(),'glTF');
    if (Number(cars)===184) {
      for (const key of ['rim_offset','rim_offset_f','rim_offset_r']) assert.equal(index.fitment[key].n,6);
    }
    // A packaged version mismatch can reload the example forever even if its API returns 200.
    const preview = await browser.newPage();
    let previewLoads = 0;
    preview.on('request', request => {
      if (request.isNavigationRequest() && new URL(request.url()).searchParams.get('editor-example')==='1') previewLoads++;
    });
    // Exercise the original tab rail and overview shortcuts explicitly.
    await preview.addInitScript(() => {
      localStorage.setItem('save-garage-design','default');
      localStorage.setItem('sg-wardrobe-experimental','1');
    });
    await preview.goto(base);
    for (const opener of ['.step[data-view="edit"]','[data-editor-preview]']) {
      await preview.locator(opener).click();
      const dialog = preview.locator('.ep-frame');
      const editor = dialog.frameLocator('iframe');
      await editor.locator('#task-cars').click();
      await editor.locator('[data-gb-d]').first().waitFor();
      await editor.locator('#tab-missions').click();
      await editor.locator('#ms-ch .ms-card').first().waitFor();
      if (opener === '[data-editor-preview]') {
        await editor.locator('#tab-body').click();
        await editor.locator('.bs-view input[data-cl-slider]').first().waitFor();
        await editor.locator('#tab-npcswap').click();
        // A fresh example starts with the custom hash controls folded.
        const panel = editor.locator('details#ns-hash');
        await panel.locator(':scope > summary').click();
        const hash = panel.locator('[data-ah-hash]');
        await hash.waitFor({state:'visible'});
        await hash.fill('0xabcdef12');
        await editor.locator('[data-ah-form] button[type="submit"]').click();
        await editor.locator('.ah-res-h code').filter({hasText:'0xABCDEF12'}).waitFor();
        await hash.fill('0xabcdef13');
        await hash.press('Enter');
        await editor.locator('.ah-res-h code').filter({hasText:'0xABCDEF13'}).waitFor();
      }
      await dialog.locator('[data-example-close]').click();
      await dialog.waitFor({state:'detached'});
    }
    assert.equal(previewLoads,2,'Each entry to the example editor should load it once');
    const report = {status:'passed',previewLoads,modelTest:'local fixture import',controlledProxyHttp:407,outboundModelBytes:0,nativePickerRepliesSimulated:native,chooserCancelled:true,customLocationRemembered:true,
      graphicalImport:true,nativePickerRequests:nativeRequests,importedCars:status.have.cars,importedFiles:status.have.files,servedFromSelectedFolder:true};
    await fs.writeFile(evidence,JSON.stringify(report,null,2)+'\n');
    console.log(report);
  } finally {
    if (browser) await browser.close();
    if (service.exitCode===null) {
      await fetch(base+'/api/quit',{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'}).catch(()=>{});
      await Promise.race([stopped,delay(8000)]);
      if (service.exitCode===null) { service.kill('SIGTERM'); await stopped; }
    }
    for (const socket of proxySockets) socket.destroy();
    await new Promise(resolve => proxy.close(resolve));
    await fs.rm(temp,{recursive:true,force:true});
  }
}
run().catch(error=>{console.error(error);process.exitCode=1;});

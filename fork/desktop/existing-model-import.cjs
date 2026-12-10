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
const {chromium} = require(require.resolve('playwright-core', {paths:[path.join(repo,'fork/desktop/gui')]}));

async function run() {
  const temp = await fs.mkdtemp(path.join(os.tmpdir(), 'garage-existing-'));
  const server = net.createServer();
  server.listen(0, '127.0.0.1');
  await once(server, 'listening');
  const port = server.address().port;
  await new Promise(resolve => server.close(resolve));
  const base = 'http://127.0.0.1:' + port;
  const profile = path.join(temp,'disposable-profile');
  const folder = path.join(temp,'Chosen storage Å');
  await fs.mkdir(folder);
  const service = spawn(exe, ['--port',String(port),'--no-browser'], {env:{
    ...process.env, GARAGEDEV_DATA_DIR:profile, SAVEGARAGE_DESKTOP:'1', SAVEGARAGE_NO_BROWSER:'1'
  },stdio:'ignore'});
  const stopped = once(service,'exit');
  let browser;
  try {
    let ready = false;
    for (let i=0; i<180 && service.exitCode===null; i++) {
      if (await fetch(base+'/api/state').then(r=>r.ok,()=>false)) { ready=true; break; }
      await delay(500);
    }
    assert(ready,'Packaged service must start');
    browser = await chromium.launch({channel:'chrome',headless:true});
    const page = await browser.newPage();
    page.setDefaultTimeout(90000);
    await page.goto(base);
    const dialog = page.locator('.cm-dialog[open]').first();
    const pink = dialog.getByRole('button',{name:'Download and install models',exact:true});
    const chooser = page.getByRole('dialog',{name:'Choose model storage'});
    await pink.click();
    await chooser.getByRole('status').filter({hasText:'Install location:'}).waitFor();
    assert((await chooser.locator('input').inputValue()).endsWith('car-editor'));
    await chooser.getByRole('button',{name:'Cancel'}).click();
    assert.equal((await (await fetch(base+'/api/mymods/hq')).json()).state,'idle');
    await pink.click();
    await chooser.getByRole('status').filter({hasText:'Install location:'}).waitFor();
    await chooser.locator('input').fill(folder);
    await chooser.getByRole('button',{name:'Go',exact:true}).click();
    await chooser.getByRole('status').filter({hasText:path.join(folder,'Garage Studio Models')}).waitFor();
    await chooser.getByRole('button',{name:'Install here'}).click();
    await dialog.getByText('Error code: download_http',{exact:true}).waitFor();
    const diagnostic = await (await fetch(base+'/api/mymods/hq/diagnostics')).json();
    assert.equal(diagnostic.http,404);
    const record = JSON.parse(await fs.readFile(path.join(profile,'model-location.json'),'utf8'));
    assert.equal(record.folder,await fs.realpath(path.join(folder,'Garage Studio Models')));
    await dialog.getByRole('button',{name:'Import an existing zip or folder'}).click();
    const source = dialog.getByRole('textbox',{name:'Folder or zip file on this computer'});
    await source.fill(archive);
    await dialog.getByRole('button',{name:'Open',exact:true}).click();
    await dialog.getByRole('button',{name:'Import this zip'}).click();
    await page.waitForFunction(async ()=>(await (await fetch('/api/mymods/hq')).json()).state==='done',null,{timeout:900000});
    const status = await (await fetch(base+'/api/mymods/hq')).json();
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
    const report = {status:'passed',publisherHttp:404,chooserCancelled:true,customLocationRemembered:true,
      graphicalImport:true,importedCars:status.have.cars,importedFiles:status.have.files,servedFromSelectedFolder:true};
    await fs.writeFile(evidence,JSON.stringify(report,null,2)+'\n');
    console.log(report);
  } finally {
    if (browser) await browser.close();
    if (service.exitCode===null) {
      await fetch(base+'/api/quit',{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'}).catch(()=>{});
      await Promise.race([stopped,delay(8000)]);
      if (service.exitCode===null) { service.kill('SIGTERM'); await stopped; }
    }
    await fs.rm(temp,{recursive:true,force:true});
  }
}
run().catch(error=>{console.error(error);process.exitCode=1;});

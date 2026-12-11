'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const path = require('node:path');
const {execFile} = require('node:child_process');
const {promisify} = require('node:util');
const {chromium} = require(require.resolve('playwright-core', {paths:[path.join(__dirname,'gui')]}));
const {verifyStudioVehicle} = require('./verify-studio-vehicle.cjs');
const run = promisify(execFile);
const nap = ms => new Promise(resolve => setTimeout(resolve, ms));
const [port, debug, pid, destination, evidence] = process.argv.slice(2);
const base = 'http://127.0.0.1:' + Number(port);
const pin = 'f892a1634a506e3b2e257eae5819a790651b080f59f1f53773795ae45f2a1ee3';
const size = 3555211367;
const api = '/api/mymods/hq';
const report = {nativeDialogs:[], progress:[], installerStarts:0, pageErrors:0};
const save = () => fs.writeFile(path.join(evidence,'native-model-journey.json'), JSON.stringify(report,null,2));
async function nativeAction(action) {
  const {stdout} = await run('powershell.exe',['-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',
    path.join(__dirname,'native-model-dialog.ps1'),'-LauncherPid',pid,'-Action',action],{timeout:55000});
  return JSON.parse(stdout.trim());
}
async function livePage() {
  const limit = Date.now()+120000;
  let browser;
  while (Date.now()<limit) {
    if (!browser) {
      try { browser=await chromium.connectOverCDP('http://127.0.0.1:'+Number(debug),{timeout:4000}); }
      catch { await nap(500);continue; }
    }
    for (const context of browser.contexts()) {
      for (const page of context.pages()) if (new URL(page.url()).origin===base) return page;
    }
    await nap(500);
  }
  throw Error('Native WebView2 did not publish the owned editor page');
}
async function journey() {
  const page=await livePage();
  page.setDefaultTimeout(75000);
  const bodies=new Set();
  page.on('pageerror',()=>{report.pageErrors++;});
  page.on('request',req=>{
    if (req.method()==='POST' && new URL(req.url()).pathname===api+'/download') report.installerStarts++;
  });
  page.on('response',r=>{
    const uri=new URL(r.url());
    if (r.ok() && uri.origin===base && uri.pathname.startsWith('/mm-hq/') && uri.pathname.endsWith('.glb')) bodies.add(uri.pathname);
  });
  const read=endpoint=>page.evaluate(async url=>{
    const res=await fetch(url,{cache:'no-store'}); if(!res.ok) throw Error('Editor read returned '+res.status);
    return res.json();
  },endpoint);
  const state=await read('/api/state'); assert.equal(state.shell,'windows/1.0');
  assert(!state.hasSession && !state.slots.length && !state.localEdit);
  report.window=await nativeAction('window'); report.shell=state.shell;
  const initial=await read(api);
  assert(!initial.ready && !initial.cachedArchive && initial.resumeBytes===0 && initial.have.cars===0);
  assert.equal(initial.pack.bytes,size); assert.equal(initial.pack.sha256,pin);
  const dialog=page.locator('.cm-dialog[open]').first();
  const chooser=page.getByRole('dialog',{name:'Choose model storage'});
  const pink=dialog.getByRole('button',{name:'Download and install models',exact:true});
  await pink.waitFor();
  await page.screenshot({path:path.join(evidence,'01-native-install-button.png')});
  async function pick(button,action) {
    const result=page.waitForResponse(r=>new URL(r.url()).pathname===api+'/pick-folder' && r.request().method()==='POST',{timeout:110000});
    const control=async()=>{
      try { return await nativeAction(action); }
      catch { return {...await nativeAction('dismiss'),requested:action,automated:false}; }
    };
    const [response,proof]=await Promise.all([result,control(),button.click()]);
    if(proof.automated===false) {
      report.nativeDialogs.push(proof);
      return {automated:false};
    }
    assert(response.ok(),'Real Windows folder picker did not return success');
    const value=(await response.json()).path;
    report.nativeDialogs.push({...proof,returnedSelection:value!=null});
    return {automated:true,value};
  }
  const first=await pick(pink,'cancel');
  if(first.automated) assert.equal(first.value,null);
  await page.waitForFunction(()=>{
    const picker=document.querySelector('.cm-destination[open]');
    return picker && !picker.querySelector('[data-native]').disabled && !picker.querySelector('[data-cm-confirm]').disabled;
  });
  const input=chooser.getByRole('textbox');
  await input.fill(destination); await chooser.getByRole('button',{name:'Go',exact:true}).click();
  await chooser.getByRole('status').filter({hasText:'Garage Studio Models'}).waitFor();
  let selected=destination;
  report.destinationControl='manual-path field after inaccessible native picker';
  if(first.automated) {
    const second=await pick(chooser.getByRole('button',{name:'Browse…'}),'accept');
    if(second.automated) {
      assert.equal(path.resolve(second.value).toLowerCase(),path.resolve(destination).toLowerCase());
      selected=second.value;
      report.destinationControl='owned native FolderBrowserDialog cancel and confirm';
    }
  }
  await chooser.getByRole('button',{name:'Install here'}).waitFor();
  assert.equal(path.resolve(await input.inputValue()).toLowerCase(),path.resolve(destination).toLowerCase());
  const install=chooser.getByRole('button',{name:'Install here'});
  await page.screenshot({path:path.join(evidence,'02-confirmed-storage.png')});
  const [started]=await Promise.all([page.waitForResponse(r=>new URL(r.url()).pathname===api+'/download' && r.request().method()==='POST'),install.click()]);
  assert(started.ok());
  const posted=started.request().postDataJSON(); assert.deepEqual(Object.keys(posted),['destination']);
  assert.equal(path.resolve(posted.destination).toLowerCase(),path.resolve(selected).toLowerCase());
  await save();
  const deadline=Date.now()+140*60*1000;
  let lastStage, lastAt=0, screenshot=false, final;
  while(Date.now()<deadline) {
    const s=await read(api);
    const progress={stage:s.stage,state:s.state,done:s.done,total:s.total,error:s.error||null};
    if(s.stage!==lastStage || Date.now()-lastAt>=30000) {
      report.progress.push(progress); await save(); console.log(JSON.stringify(progress));
      lastStage=s.stage; lastAt=Date.now();
    }
    if(s.state==='error' || s.state==='cancelled') throw Error('Installer ended at '+s.stage+' with '+s.error);
    if(!screenshot && s.stage==='download' && s.done>0) {
      assert.match(await dialog.locator('.cm-progress').innerText(),/Downloading Car Editor Studio models/);
      await page.screenshot({path:path.join(evidence,'03-live-download-progress.png')});screenshot=true;
    }
    if(s.state==='done' && s.ready){final=s;break;}
    await nap(2500);
  }
  assert(final,'Full install did not finish in the allotted time'); assert(screenshot,'No live byte progress observed');
  assert.equal(report.installerStarts,1); assert.equal(final.packState,'current');assert(final.cachedArchive);
  assert.deepEqual(final.have,{cars:184,files:13521});report.installed=final.have;
  await dialog.getByText(/Installation complete.*184 cars ready/).waitFor();
  await dialog.locator('[data-cm-close]').click();
  await page.evaluate(()=>localStorage.setItem('sg-3d-quality','simple'));
  await page.locator('[data-view="edit"]').first().click();
  const frame=page.frameLocator('.ep-frame[open] iframe');
  await frame.locator('[data-act="tab"][data-tab="garage"]').first().press('Enter');
  await frame.locator('#ga-tab-merge').press('Enter');await frame.locator('[data-st]').waitFor();
  const rendered=await verifyStudioVehicle(page,frame,read,bodies);
  assert.equal(await rendered.rows.count(),6);
  await fs.writeFile(path.join(evidence,'04-vehicle.png'),rendered.before);
  await fs.writeFile(path.join(evidence,'05-rotated.png'),rendered.after);
  const selectedOffset=await rendered.rows.last().getAttribute('data-w');
  assert.match(selectedOffset,/^[0-9]+$/);
  await rendered.rows.last().press('Enter');
  await frame.locator('.st-fit [data-act="st-chpick"].is-on[data-cat="'+rendered.donor.cat+'"][data-w="'+selectedOffset+'"]').waitFor();
  report.vehicle={asset:rendered.asset,offsets:6,selectedOffset,rotatedPixelBytes:[rendered.before.length,rendered.after.length]};
  const real=await read('/api/state');assert(!real.hasSession && !real.slots.length && !real.localEdit);
  assert.equal(report.pageErrors,0);report.complete=true;await save();
}
// Exiting the automation client disconnects its CDP transport. The owning Windows launcher handles guarded WM_CLOSE.
journey().then(()=>process.exit(0), async error=>{
  report.error=String(error.message).replace(/(?:sg_token=|X-SaveGarage-Token[^=]*=)[^&\s"'<>]+/gi,'[redacted]').replace(/[a-f0-9]{64}/ig,'[digest]');
  await save();console.error(report.error);process.exit(1);
});

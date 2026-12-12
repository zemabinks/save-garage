// Compare the native WebView2 session and an independent Chrome session.
const {chromium} = require(require.resolve('playwright-core', {paths: [__dirname + '/gui']}));
const fs = require('node:fs');
const [mode, port, debug, source, digest] = process.argv.slice(2);
const sleep = n => new Promise(resolve => setTimeout(resolve, n));
const origin = 'http://127.0.0.1:' + port;
async function until(get) {
  const end = Date.now()+60000;
  while (Date.now() < end) {
    try {const value = await get(); if (value) return value;} catch {}
    await sleep(250);
  }
  throw Error('Timed out waiting for '+mode+' page');
}
(async () => {
  let browser, page;
  if (mode === 'native') {
    const ep = 'http://127.0.0.1:'+debug;
    await until(async () => (await fetch(ep+'/json/version')).ok);
    browser = await chromium.connectOverCDP(ep);
    page = await until(() => browser.contexts().flatMap(c => c.pages()).find(p => p.url().startsWith(origin+'/')));
  } else {
    await until(async () => (await fetch(origin+'/api/state')).ok);
    browser = await chromium.launch({channel:'chrome'});
    page = await browser.newPage();
    await page.goto(origin);
  }
  await page.waitForFunction(() => window.SGEditorPreview && !!document.querySelector('#quit'));
  const result = await page.evaluate(async ({bytes, mode}) => {
    async function request(path, body) {
      const binary = body instanceof Uint8Array;
      const response = await fetch('/api/'+path, !body ? {} : {method:'POST',
        headers:{'Content-Type':binary?'application/octet-stream':'application/json'},
        body:binary?body:JSON.stringify(body)});
      if (!response.ok) throw Error(path.split('?')[0]+' HTTP '+response.status+' '+(await response.json()).error);
      return path.startsWith('local-enc/download') ? response.arrayBuffer() : response.json();
    }
    const before = await request('state');
    if ((mode==='native') !== (before.shell==='windows/1.0')) throw Error('Unexpected shell');
    const data = Uint8Array.from(atob(bytes), c => c.charCodeAt(0));
    const name = 'sdimg_SAVEDATASARC0003';
    const up = await request('local-enc/inspect?name=PPSA38500%2F'+name, data);
    async function job(path, body, stage) {
      await request('local-enc/'+path, body);
      for (let i=0; i<300; i++) {
        const st = await request('state');
        if (st.job.status === 'done' && st.job.stage === stage) return st;
        if (st.job.status !== 'running') throw Error(path+' '+st.job.stage+' '+st.job.status+' '+st.job.error?.code);
        await new Promise(resolve => setTimeout(resolve,200));
      }
      throw Error('Timeout '+path);
    }
    const opened = await job('open',{id:up.id,name},'enc_opened');
    if (!opened.encrypted || opened.encrypted.inner !== 'SARC0003') throw Error('Unexpected slot');
    const sent = await job('export',{selectionId:opened.selectionId},'enc_exported');
    if (!sent.encrypted.export.upToDate) throw Error('Export stale');
    const out = await request('local-enc/download?selectionId='+encodeURIComponent(opened.selectionId));
    const sum = await crypto.subtle.digest('SHA-256',out);
    return Array.from(new Uint8Array(sum), b => b.toString(16).padStart(2,'0')).join('');
  }, {bytes:fs.readFileSync(source).toString('base64'), mode});
  if (result !== digest) throw Error('Result did not match synthetic image');
  console.log('WINDOWS '+mode+' PASS: inspect, decrypt, open, encrypt, download and verify image');
  if (mode==='browser') await browser.close();
  process.exit(0);
})().catch(err => {console.error(String(err.message).split('\n').slice(0,3).join('\n'));process.exit(1);});

// Run after npm ci in fork/desktop/gui. No external traffic or real saves.
const {chromium} = require('playwright-core');
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');

(async () => {
  const ui = path.resolve(process.env.FEEDBACK_UI || 'ui');
  const read = file => fs.readFileSync(path.join(ui,file),'utf8');
  const base = 'http://127.0.0.1:8123';
  const browser = await chromium.launch(process.env.SG_CHROMIUM ? {executablePath:process.env.SG_CHROMIUM} : {channel:'chrome'});
  try {
    const page = await browser.newPage({viewport:{width:1140,height:840},reducedMotion:'reduce'});
    page.setDefaultTimeout(15000);
    const errors = [];
    page.on('pageerror', e => errors.push(e.message));
    const app = read('app.js'), at = app.lastIndexOf('  takeCarry();');
    assert(at > 0);
    const fixture = app.slice(0,at) + `
      S.state = {version:'1.64.0-dev.1',job:{id:5,status:'error',stage:'console_connected'}};
      S.shownView = 'connect';
      main.innerHTML = '<div class="pb-job" data-pb-key="job|5|pair_failed">' + problemCard({code:'pair_failed', detail:'Private 10.1.1.2 /Users/private 12345678'}) + '</div>';
      window.testTransfer = () => {
        S.shownView = 'send';
        S.state.job = {id:6,kind:'upload',status:'error',stage:'waiting_receipts',lastConfirmed:'all_receipts',
          progress:{files:3,total:3},error:{code:'upload_unconfirmed',detail:'Private 10.1.1.2 /Users/private 12345678'}};
        main.innerHTML = '<div data-job="upload"></div>';
        renderJob();
      };
      Object.defineProperty(navigator, 'clipboard', {value:{writeText: async t => {window.copied=t;}}});
    })();`;
    await page.context().route('**/*', route => {
      const url = new URL(route.request().url());
      if (url.origin !== base) return route.abort();
      if (url.pathname === '/app.js') return route.fulfill({contentType:'text/javascript',body:fixture});
      const file = path.resolve(ui, '.' + url.pathname);
      return file.startsWith(ui+path.sep) && fs.existsSync(file) && fs.statSync(file).isFile()
        ? route.fulfill({path:file}) : route.abort();
    });
    await page.goto(base+'/index.html');
    await page.evaluate(() => document.fonts.ready);
    const shot = async name => {
      if (process.env.FEEDBACK_SHOTS) await page.screenshot({path:path.join(process.env.FEEDBACK_SHOTS,name+'.png')});
    };
    console.log(errors);
    if (process.env.FEEDBACK_BEFORE) { await shot('before'); return; }
    const report = page.locator('.pb-card [data-act="fork-feedback"]'), d = page.locator('#fork-feedback');
    await report.focus();
    await shot('error-card');
    await page.keyboard.press('Enter');
    await d.waitFor();
    await shot('report');
    const href = await d.locator('.feedback-links a').first().getAttribute('href');
    const u = new URL(href);
    assert.equal(u.origin+u.pathname,'https://github.com/zemabinks/save-garage/issues/new');
    assert.equal(u.searchParams.get('template'),'bug_report.yml');
    assert.equal(u.searchParams.get('build'),'1.64.0-dev.1');
    assert(['macOS','Windows','Linux'].includes(u.searchParams.get('system')));
    assert.match(u.searchParams.get('diagnostics'), /PS5 pairing.*pair_failed.*console_connected/);
    const details = await d.locator('textarea').inputValue();
    assert.doesNotMatch(decodeURIComponent(href)+details,/private|10\.1\.1|12345678/i);
    await d.locator('.feedback-details button').click();
    assert.equal(await page.evaluate(()=>window.copied),details);
    await d.locator('a').first().evaluate(a => a.addEventListener('click',e=>e.preventDefault()));
    await d.locator('a').first().click();
    assert.equal(await d.locator('input').inputValue(),href);
    await page.keyboard.press('Escape');
    await d.waitFor({state:'detached'});
    assert(await report.evaluate(b=>b===document.activeElement));
    await page.locator('.pb-card summary').click();
    await page.locator('[data-act="pb-copy"]').click();
    assert.equal(await page.evaluate(()=>window.copied),details);
    await page.locator('.pb-card summary').click();
    await page.evaluate(()=>window.testTransfer());
    const summary=page.locator('.transfer-summary');
    assert.match(await summary.innerText(),/Transfer completion is unconfirmed/);
    assert.match(await summary.innerText(),/Transfer confirmation/);
    await page.evaluate(()=>window.scrollTo(0,0));
    await shot('transfer');
    await report.click();
    const diagnostic = await d.locator('textarea').inputValue();
    assert.match(diagnostic,/waiting_receipts.*all_receipts/);
    assert.doesNotMatch(diagnostic,/private|10\.1\.1|12345678/i);
    await page.keyboard.press('Escape');
    await page.evaluate(()=>{document.querySelector('.pb-job').dataset.pbKey='local|5';});
    await report.click();
    assert.doesNotMatch(await d.locator('textarea').inputValue(),/waiting_receipts|all_receipts/);
    await page.keyboard.press('Escape');
    await page.locator('footer [data-act="fork-feedback"]').click();
    await d.waitFor();
    await shot('feedback');
    assert.equal(await d.locator('.feedback-links a').count(),4);
    for (const width of [320, 375, 1140]) {
      await page.setViewportSize({width, height:840});
      for (const size of [100, 150, 200]) {
        await page.evaluate(n => {
          document.documentElement.dataset.theme = 'light';
          document.documentElement.dataset.textSize = String(n);
        }, size);
        assert(await d.evaluate(x=>x.scrollWidth<=x.clientWidth+1), 'Overflow at ' + width + 'px, ' + size + '%');
      }
    }
    await page.evaluate(() => {
      delete document.documentElement.dataset.theme;
      delete document.documentElement.dataset.textSize;
    });
    await page.setViewportSize({width:360,height:760});
    await shot('mobile');
    for (const dir of ['ltr','rtl']) {
      await page.evaluate(v=>document.documentElement.dir=v,dir);
      assert(await d.evaluate(x=>x.scrollWidth<=x.clientWidth+1));
    }
    await page.evaluate(()=>{navigator.clipboard.writeText=async()=>{throw new Error('denied')}});
    await d.locator('.feedback-details button').click();
    await page.waitForFunction(()=>document.activeElement instanceof HTMLTextAreaElement && document.activeElement.selectionEnd>0);
    assert.deepEqual(errors,[]);
    console.log('Passed feedback, error, keyboard, copy, fallback, narrow and RTL checks');
  } finally { await browser.close(); }
})().catch(err=>{console.error(err); process.exitCode=1;});

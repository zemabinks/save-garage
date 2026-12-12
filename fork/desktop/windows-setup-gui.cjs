'use strict';
const {chromium} = require(require.resolve('playwright-core', {paths: [__dirname + '/gui', __dirname]}));
const assert = require('node:assert/strict');
const url = process.argv[2];
(async () => {
  const b = await chromium.launch({channel: 'chrome', headless: true});
  const p = await b.newPage({viewport: {width: 1024, height: 768}});
  p.setDefaultTimeout(9000);
  const errors = [], changes = [];
  let result = 'cancelled', state, checks = 0;
  p.on('pageerror', e => errors.push(e.message));
  await p.addInitScript(() => {
    localStorage.setItem('sg-car-models-offered', '1');
    Object.defineProperty(navigator, 'userAgentData', {value: {platform: 'Windows'}});
  });
  await p.route('**/*', async r => {
    const req = r.request(), u = new URL(req.url());
    if (u.origin !== url) return r.abort();
    if (u.pathname === '/api/state') {
      const response = await r.fetch(), data = await response.json();
      data.xboxCloud = {supported:true};
      return r.fulfill({response, json:data});
    }
    if (u.pathname === '/api/firewall') {
      checks++;
      if (state) return r.fulfill({json:state});
    }
    if (u.pathname === '/api/firewall/allow' || u.pathname === '/api/firewall/disable') {
      changes.push([u.pathname, req.postDataJSON()]);
      const missing = result !== 'added';
      return r.fulfill({json:{result, status:{supported:true, checked:true, privateActive:true,
        needsRules:missing, missing:missing ? ['TCP 1004'] : []}}});
    }
    if (u.pathname === '/api/discover') return r.fulfill({json:{consoles:[]}});
    if (u.pathname === '/api/network') return r.fulfill({json:{}});
    return r.continue();
  });
  const button = name => p.locator('[data-act="'+name+'"]').first();
  const box = p.locator('[data-fw-setup]');
  const check = async text => { await box.getByText(text, {exact:false}).first().waitFor(); };
  try {
    await p.goto(url);
    const ps5 = p.locator('[data-sgpm-choice="playstation"]');
    await ps5.waitFor();
    assert.equal(checks, 0);
    await ps5.click();
    await button('fw-setup-allow').waitFor();
    assert.deepEqual(changes, []);
    assert.ok(await button('discover').isEnabled());
    await Promise.all([p.waitForResponse(url + '/api/firewall/skip'), button('fw-skip').click()]);
    await button('fw-setup-open').waitFor();
    await p.reload();
    await button('fw-setup-open').waitFor();
    await button('fw-setup-open').click();
    await button('fw-setup-allow').click();
    await check('Permission declined');
    assert.ok(await button('discover').isEnabled());
    result = 'added';
    await button('fw-setup-allow').click();
    await check('Private network access is ready');
    await button('discover').click();
    await p.getByText('No PS5 answered', {exact:false}).first().waitFor();
    state = {supported:true, checked:true, needsRules:true, missing:['TCP 1004'],
             privateActive:false, public:['Wi-Fi'], publicMissing:['TCP 1004']};
    await p.reload();
    await check('Public');
    await button('fw-network-settings').waitFor();
    assert.equal(await button('fw-setup-allow').count(), 0);
    state = {...state, privateActive:true, localRulesOff:true};
    await button('fw-recheck').click();
    await check('administrator manages');
    state = {supported:true, checked:true, needsRules:false, missing:[], privateActive:true};
    await button('fw-recheck').click();
    await box.waitFor({state:'hidden'});
    assert.deepEqual(changes, [['/api/firewall/allow', {}], ['/api/firewall/allow', {}]]);
    assert.deepEqual(errors, []);
    console.log('PS5 setup passed. Skip, restart, retry, cancellation, private approval, search, Public, policy, already allowed.');
  } catch(e) {
    console.error(errors, (await p.locator('body').innerText()).slice(0,1200));
    throw e;
  } finally { await b.close(); }
})().catch(e => { console.error(e); process.exitCode = 1; });

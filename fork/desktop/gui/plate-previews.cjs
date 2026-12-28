// Save Garage fork. GPL v3 with the additional terms in NOTICE.
'use strict';
const assert = require('node:assert/strict');

// A canvas inherits document fonts. Painting it between gallery mutations can
// force style/layout on the entire Garage for every design. Count style flushes,
// not elapsed wall time, so slower CI machines have the same pass criterion.
module.exports = async function platePreviews(context, base) {
  const page = await context.newPage();
  const client = await context.newCDPSession(page);
  try {
    const url = new URL('plate-example', base).href;
    await page.route(url, route => route.fulfill({contentType:'text/html',
      body:'<!doctype html><link rel="stylesheet" href="styles.css"><script defer src="plate-preview.js"></script><body></body>'}));
    await page.goto(url);
    await page.evaluate(async () => {
      const sample = document.createElement('canvas');
      sample.width = 192;
      sample.height = 96;
      const ctx = sample.getContext('2d');
      ctx.fillStyle = '#698198';
      ctx.fillRect(0, 0, 192, 96);
      const src = sample.toDataURL();
      const ids = ['658e643c', '8ea35a86', 'c10861d4', '1679e42c', '8dac57bb', 'd3f8aa0a', '9d38127b', 'ffffffff'];
      for (let i = 0; i < 48; i++) {
        const box = document.createElement('span'), img = new Image();
        box.className = 'gb-art';
        box.dataset.gbArt = ids[i % ids.length];
        img.src = src;
        box.append(img);
        document.body.append(box);
      }
      await Promise.all([...document.images].map(img => img.decode()));
      await document.fonts.ready;
      document.body.getBoundingClientRect();
    });
    await client.send('Performance.enable');
    const flushes = async () => (await client.send('Performance.getMetrics')).metrics
      .find(m => m.name === 'RecalcStyleCount').value;
    for (const text of ['AB   123', '  CAR  2', '', '  CAR  2']) {
      const before = await flushes();
      const result = await page.evaluate(value => {
        window.PlateGallery.render(document.body, value, null);
        const first = document.querySelector('.gb-art canvas');
        return {
          count: document.querySelectorAll('.gb-art canvas').length,
          labelled: [...document.querySelectorAll('.gb-art[data-text]')].filter(el => el.dataset.text === value).length,
          visible: getComputedStyle(first).visibility,
          untouched: !document.querySelector('[data-gb-art="ffffffff"] canvas')
        };
      }, text);
      const recalcs = await flushes() - before;
      assert.deepEqual(result, {count:42, labelled:text ? 42 : 0, visible:text ? 'visible' : 'hidden', untouched:true});
      assert.ok(recalcs < 8, `Plate gallery forced ${recalcs} style recalculations for 42 previews`);
    }
  } finally {
    await client.detach();
    await page.close();
  }
};

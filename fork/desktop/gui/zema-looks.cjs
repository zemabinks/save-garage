// Save Garage fork. GPL v3 with the additional terms in NOTICE.
// The real Looks rail and store, with two local records and a controllably
// slow character switch. No preview assets or writable saves are needed.
'use strict';
const assert = require('node:assert/strict');

module.exports = async function verifyLooks(page) {
  const result = await page.evaluate(async () => {
    const [Looks, Store] = await Promise.all([import('/wardrobe/looks.js'), import('/wardrobe/store.js')]);
    const app = document.documentElement, root = document.createElement('div');
    const controller = new AbortController(), events = new EventTarget();
    const bus = {
      emit: (name, detail) => events.dispatchEvent(new CustomEvent(name, {detail})),
      on(name, fn) {
        const cb = e => fn(e.detail);
        events.addEventListener(name, cb, {signal: controller.signal});
        return () => events.removeEventListener(name, cb);
      }
    };
    const store = Store.create({bus, session: null});
    const looks = ['lucia', 'jason'].map((who, i) => ({
      id: 'mine:' + who, who, source: 'mine', name: who,
      outfit: {who, pieces: [Store.piece(i ? '12345678' : 'abcdef01')]}
    }));
    const memory = new Map([[Looks.KEYS.looks, JSON.stringify({v: 1, looks})]]);
    const loads = [];
    bus.on('look:wear', ({look}) => {
      loads.push([store.get().who, look.who]);
      store.commit(look.outfit, {label: 'Loaded a look', who: look.who});
    });
    let resume;
    const rail = Looks.create({
      store, bus, signal: controller.signal,
      local: {getItem: k => memory.get(k), setItem: (k, v) => memory.set(k, v)},
      prefs: {get: (k, fallback) => k === 'looks.open' ? 'mine' : fallback},
      async setWho(who) {
        store.set({who});
        bus.emit('char:change', {who});
        await new Promise(resolve => { resume = resolve; });
        return true;
      }
    });
    const rendered = () => new Promise(resolve => requestAnimationFrame(() => resolve()));
    const cards = () => [...root.querySelectorAll('[data-wdx-lk-id]')].map(e => e.dataset.wdxLkId);
    const wear = person => root.querySelector(`[data-wdx-lk-id="mine:${person}"] [data-wdx-lk-act="wear"]`)?.click();
    document.body.append(root);
    try {
      rail.mount(root);
      await rendered();
      const before = cards();
      app.dataset.zOutfit = 'studio';
      await rendered();
      const combined = cards();
      wear('jason');
      await rendered();
      const early = loads.length;
      resume?.();
      await rendered();
      const worn = root.querySelector('[data-wdx-z-worn]')?.dataset.wdxLkId;
      const undo = store.undo('jason');
      wear('lucia');
      await rendered();
      // Edit the target during the delayed switch. Late work must never
      // replace this newer draft or create an extra undo entry.
      store.commit({who: 'lucia', pieces: [Store.piece('00000042')]}, {who: 'lucia'});
      resume?.();
      await rendered();
      const retained = store.outfit('lucia').pieces[0]?.id;
      root.querySelector('[data-wdx-lk-act="save-open"]').click();
      await rendered();
      const name = root.querySelector('[data-wdx-lk-name]');
      name.focus();
      name.value = 'Draft name';
      name.setSelectionRange(1, 4);
      delete app.dataset.zOutfit;
      await rendered();
      const restored = root.querySelector('[data-wdx-lk-name]');
      const form = [restored.value, restored.selectionStart, restored.selectionEnd, document.activeElement === restored];
      return {before, combined, early, worn, loads, undo: !!undo, retained, after: cards(), form};
    } finally {
      delete app.dataset.zOutfit;
      controller.abort();
      rail.dispose();
      store.dispose();
      root.remove();
    }
  });
  assert.deepEqual(result, {
    before: ['mine:lucia'], combined: ['mine:lucia', 'mine:jason'], early: 0,
    worn: 'mine:jason', loads: [['jason', 'jason']], undo: true,
    retained: '00000042', after: ['mine:lucia'], form: ['Draft name', 1, 4, true]
  });
};

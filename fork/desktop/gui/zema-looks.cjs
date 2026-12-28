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
    const loads = [], prefs = new Map([['looks.open', 'mine']]);
    bus.on('look:wear', ({look}) => {
      loads.push([store.get().who, look.who]);
      store.commit(look.outfit, {label: 'Loaded a look', who: look.who});
    });
    let resume;
    const rail = Looks.create({
      store, bus, signal: controller.signal,
      local: {getItem: k => memory.get(k), setItem: (k, v) => memory.set(k, v)},
      prefs: {get: (k, fallback) => prefs.get(k) ?? fallback, set: (k, v) => prefs.set(k, v)},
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
      // Use the second card so a return to the first cannot pass.
      const focus = [];
      for (const action of ['more-tools', 'rename', 'rename-cancel', 'more-tools', 'delete', 'undo-delete', 'save-open', 'panel-close']) {
        const card = ['undo-delete', 'save-open', 'panel-close'].includes(action) ? root
          : root.querySelector('[data-wdx-lk-id="mine:jason"]');
        const button = card.querySelector('[data-wdx-lk-act="' + action + '"]');
        button.focus();
        button.click();
        await rendered();
        const active = document.activeElement;
        focus.push([active.closest('[data-wdx-lk-id]')?.dataset.wdxLkId || '',
          active.dataset.wdxLkAct || (active.hasAttribute('data-wdx-lk-newname') ? 'rename field'
            : active.hasAttribute('data-wdx-lk-name') ? 'save field' : active.tagName)]);
      }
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
      const after = cards();
      app.dataset.zOutfit = 'studio';
      await rendered();
      const submit = root.querySelector('[data-wdx-lk-form] [type="submit"]');
      submit.focus();
      submit.click();
      await rendered();
      const saved = JSON.parse(memory.get(Looks.KEYS.looks)).looks[0];
      const active = document.activeElement;
      const savedFocus = [saved.name, active.closest('[data-wdx-lk-id]')?.dataset.wdxLkId === saved.id,
        active.dataset.wdxLkAct];
      root.querySelector('[data-wdx-lk-sec="favs"] [data-wdx-lk-act="open"]').click();
      await rendered();
      root.querySelector('[data-wdx-lk-act="backup"]').click();
      const paste = () => root.querySelector('[data-wdx-lk-favtext]');
      const importResults = [];
      for (const text of ['incomplete', JSON.stringify({format: 'save-garage-favourites', v: 1,
        pieces: [{id: '12345678', who: 'jason'}], looks: []})]) {
        paste().value = text;
        const button = root.querySelector('[data-wdx-lk-act="fav-import"]');
        button.focus();
        button.click();
        await rendered();
        importResults.push([paste().value, document.activeElement.dataset.wdxLkAct]);
      }
      return {before, combined, early, worn, loads, undo: !!undo, retained, after, form, focus, savedFocus, importResults};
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
    retained: '00000042', after: ['mine:lucia'], form: ['Draft name', 1, 4, true],
    savedFocus: ['Draft name', true, 'wear'],
    importResults: [['incomplete', 'fav-import'], ['', 'fav-import']],
    focus: [
      ['mine:jason', 'more-tools'], ['mine:jason', 'rename field'], ['mine:jason', 'more-tools'],
      ['mine:jason', 'more-tools'], ['', 'undo-delete'], ['mine:jason', 'more-tools'],
      ['', 'save field'], ['', 'save-open']
    ]
  });
};

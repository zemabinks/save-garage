/* Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE. */
// Transport/storage isolation only. app.js renders the unmodified Edit pages and their actual cards/pictures.
(() => {
  'use strict';
  if (new URLSearchParams(location.search).get('editor-example') !== '1') return;
  window.SG_EDITOR_EXAMPLE = true;
  const viewPreferences = new Map();
  try {
    for (const key of ['save-garage-language', 'save-garage-open', 'sg-garage-experimental', 'sg-wardrobe-experimental', 'sg-guns-experimental', 'sg-3d-quality',
      'save-garage-theme', 'save-garage-text-size', 'save-garage-colour-vision', 'save-garage-design',
      'save-garage-palette', 'save-garage-custom-colours', 'mm-hq', 'sg.studio.hd', 'sg.studio.look', 'sg.backdrop', 'sg.backdrop.kind']) {
      const value = window.localStorage?.getItem?.(key);
      if (value != null) viewPreferences.set(key, value);
    }
  } catch { /* viewing preferences are optional */ }
  const memoryStorage = (seed = []) => {
    const values = new Map(seed);
    return {getItem: k => values.get(String(k)) ?? null, setItem: (k, v) => values.set(String(k), String(v)),
      removeItem: k => values.delete(String(k)), clear: () => values.clear(), key: n => [...values.keys()][n] ?? null,
      get length() { return values.size; }};
  };
  for (const name of ['localStorage', 'sessionStorage']) Object.defineProperty(window, name, {value: memoryStorage(name === 'localStorage' ? viewPreferences : [])});
  const reads = new Set(['state', 'slot', 'stats', 'items', 'garage', 'world', 'completion', 'completion/reapply',
    'trophies', 'missions', 'savedata', 'outfit-editor', 'mymods/char', 'story-hair', 'tattoos', 'outfit-art', 'drafts']);
  const shared = new Set(['items/catalog', 'garage/catalog', 'garage/mods', 'garage/partswap', 'garments', 'garment-names', 'garment-search',
    'models3d', 'modded-looks', 'charlooks/presets', 'charlooks/hash', 'barber/catalog', 'mymods/hq']);
  const originalFetch = window.fetch.bind(window);
  const refused = () => new Response(JSON.stringify({error: 'preview_read_only', detail: 'Editor preview. Nothing can be saved or sent.'}), {status: 403, headers: {'Content-Type': 'application/json'}});
  window.fetch = (input, options) => {
    const url = new URL(input instanceof Request ? input.url : input, location.href);
    const method = String(options?.method || (input instanceof Request ? input.method : 'GET')).toUpperCase();
    if (method !== 'GET') return Promise.resolve(refused());
    if (url.origin !== location.origin || !url.pathname.startsWith('/api/')) return originalFetch(input, options);
    const path = url.pathname.slice(5);
    if (reads.has(path)) {
      url.pathname = '/api/editor-example/' + path;
      return originalFetch(input instanceof Request ? new Request(url, input) : url, options);
    }
    if (shared.has(path)) return originalFetch(input, options);
    return Promise.resolve(refused());
  };
  // The actual controls remain in the page; the actions that leave the example are visibly unavailable.
  const blocked = '[data-act="save"], [data-act="save-all"], [data-act="save-rest"], [data-act="local-export"], [data-act="local-close"], [data-act="download"], [data-act="upload"], [data-act="restore"], input[type="file"]';
  const protect = () => {
    for (const el of document.querySelectorAll(blocked)) { el.disabled = true; el.title = 'Editor preview: saving and sending are unavailable.'; }
    for (const el of document.querySelectorAll('[data-editor-preview]')) el.hidden = true;
  };
  document.addEventListener('click', e => {
    // Sandboxed frames block native form submissions before the editor sees them.
    // Forward only the local catalogue check to its existing handler, without navigating.
    const check = e.target.closest('[data-ah-form] button[type="submit"]');
    if (check && !check.disabled) {
      e.preventDefault();
      check.form.dispatchEvent(new Event('submit', {bubbles: true, cancelable: true}));
      return;
    }
    const link = e.target.closest('a[href]');
    if (link && new URL(link.href, location.href).pathname.startsWith('/api/')) { e.preventDefault(); e.stopImmediatePropagation(); }
  }, true);
  document.addEventListener('submit', e => e.preventDefault(), true);
  document.addEventListener('DOMContentLoaded', () => {
    new MutationObserver(protect).observe(document.body, {subtree: true, childList: true});
    protect();
  });
})();

/* Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE. */
// The preview opens the actual app and Edit renderer. No duplicate pages, menus, cards or image rules live here.
(() => {
  'use strict';
  window.SGEditorPreview = {create({close, presetLibrary, updateChecks}) {
    let dialog = null, lastChecks = '';
    function syncChecks(state) {
      if (!dialog?.open) return;
      const key = JSON.stringify(state);
      if (key === lastChecks) return;
      lastChecks = key;
      dialog.querySelector('iframe').contentWindow?.postMessage({type: 'sg-update-checks'}, location.origin);
    }
    const entry = () => `<aside class="ep-entry"><div><svg class="icon" aria-hidden="true"><use href="#i-eye"></use></svg><div><strong>Explore before you connect</strong><p class="note">Browse the full editor. No save or sign-in required.</p></div></div><button type="button" class="btn primary" data-editor-preview>Preview the editor</button></aside>`;
    function revealTabs(host) {
      for (const nav of host.querySelectorAll('[role="tablist"]')) {
        const selected = nav.querySelector('[aria-selected="true"]');
        if (!selected) continue;
        const box = nav.getBoundingClientRect(), item = selected.getBoundingClientRect();
        nav.scrollLeft += item.left < box.left ? item.left - box.left : item.right > box.right ? item.right - box.right : 0;
      }
    }
    function draw() {
      const opener = document.activeElement, overflow = document.body.style.overflow;
      const d = dialog = document.createElement('dialog');
      d.className = 'ep-frame';
      d.setAttribute('aria-label', 'Full editor preview');
      d.innerHTML = `<div class="ep-frame-bar"><p><strong>Editor preview</strong><span>Built-in example · changes cannot be saved or sent</span></p><button class="btn small" type="button" data-example-close>Leave preview</button></div><iframe title="Full Edit page preview" src="/?editor-example=1" sandbox="allow-scripts allow-same-origin"></iframe>`;
      d.querySelector('[data-example-close]').onclick = () => d.close();
      const frame = d.querySelector('iframe');
      // Same-origin embedded editor only. Never hand it a general request function.
      frame.sgUpdateChecks = updateChecks;
      const openModels = event => {
        if (!d.open || event.origin !== location.origin || event.source !== frame.contentWindow) return;
        if (event.data?.type === 'sg-private-preview') {
          d.querySelector('.ep-frame-bar span').textContent = 'Dev Test Save · SARC0002 · changes cannot be saved or sent';
          return;
        }
        if (event.data?.type === 'sg-model-installer-open') window.SG_CAR_MODELS?.open();
        if (event.data?.type !== 'sg-studio-presets' || !event.ports[0]) return;
        const {change} = event.data, port = event.ports[0];
        if (change !== undefined && !(Array.isArray(change?.add) || Array.isArray(change?.replaceStandard) || typeof change?.remove === 'string')) {
          port.postMessage({error: 'invalid_preset'}); port.close(); return;
        }
        presetLibrary(change).then(data => port.postMessage(data), () => port.postMessage({error: 'preset_storage'}))
          .finally(() => port.close());
      };
      const modelsInstalled = () => frame.contentWindow?.postMessage({type: 'sg-models-installed'}, location.origin);
      window.addEventListener('message', openModels);
      window.addEventListener('sg-car-models-installed', modelsInstalled);
      d.addEventListener('close', () => {
        window.removeEventListener('message', openModels);
        window.removeEventListener('sg-car-models-installed', modelsInstalled);
        dialog = null; d.remove(); document.body.style.overflow = overflow;
        close();
        // Both the step and the preview button can be replaced when the original page is drawn again.
        const target = opener?.matches('[data-editor-preview]') ? '[data-editor-preview]' : '[data-act="go"][data-view="edit"]';
        document.querySelector(target)?.focus({preventScroll: true});
      }, {once: true});
      document.body.append(d); document.body.style.overflow = 'hidden'; d.showModal();
      revealTabs(document);
    }
    const mount = () => { if (!dialog?.isConnected) draw(); };
    return {entry, mount, syncChecks};
  }};
})();

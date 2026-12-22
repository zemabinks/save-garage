// Display privacy preferences. The values in the save, connection state and
// request payloads are never replaced with the text shown on screen.
(() => {
  'use strict';
  const key = 'save-garage-privacy-v1';
  const groups = [
    ['console', 'Console names and addresses', true],
    ['accounts', 'Accounts and gamertags', true],
    ['paths', 'Folder paths', true],
    ['diagnostics', 'Diagnostic details', true],
    ['titles', 'Save titles and notes', false],
    ['characters', 'Character previews', false]
  ];
  const root = document.documentElement;
  let preferences;
  function load() {
    let saved;
    try { saved = JSON.parse(localStorage.getItem(key)); } catch { /* use the defaults */ }
    preferences = {enabled: saved?.enabled === true};
    for (const [id,, initial] of groups) preferences[id] = typeof saved?.[id] === 'boolean' ? saved[id] : initial;
    apply();
  }
  function on(id) { return preferences.enabled && preferences[id] === true; }
  function apply() {
    const active = groups.filter(([id]) => on(id)).map(([id]) => id);
    if (active.length) root.setAttribute('data-privacy', active.join(' '));
    else root.removeAttribute('data-privacy');
    const panel = document.querySelector('[data-privacy-panel]');
    if (!panel) return;
    panel.querySelector('[data-privacy-options]').hidden = !preferences.enabled;
    for (const input of panel.querySelectorAll('input')) input.checked = preferences[input.value];
  }
  function controls() {
    const control = (id, label) => '<label><input type="checkbox" id="ap-privacy-' + id + '" name="ap-privacy" value="' + id + '"' +
      (preferences[id] ? ' checked' : '') + '> <span>' + label + '</span></label>';
    return '<div class="ap-privacy" data-privacy-panel>' + control('enabled', 'Privacy Mode') +
      '<div data-privacy-options' + (preferences.enabled ? '' : ' hidden') + '>' +
      groups.map(([id, label]) => control(id, label)).join('') + '</div></div>';
  }
  function change(input) {
    if (!Object.hasOwn(preferences, input.value)) return;
    preferences[input.value] = input.checked;
    apply();
    try { localStorage.setItem(key, JSON.stringify(preferences)); } catch { /* session only */ }
  }
  // Manual selection on a protected field or diagnostic must not leak its
  // underlying value. Other clipboard operations (e.g. share codes) stay local
  // to their existing handlers. Issue templates use the structured allowlist.
  function protect(event) {
    if (!preferences.enabled) return;
    const target = event.target?.closest?.('input, textarea') || document.activeElement;
    if (!target?.matches('input, textarea') || !getComputedStyle(target).getPropertyValue('--sg-private-input')) {
      const selection = document.getSelection();
      if (!selection || selection.isCollapsed) return;
      const hidden = [...document.querySelectorAll('[data-private], .log pre, .pb-raw, .sn-name, .sn-note')];
      if (!hidden.some(el => selection.containsNode(el, true) &&
          (el.hasAttribute('data-private') ? on(el.dataset.private) :
            el.matches('.sn-name,.sn-note') ? on('titles') : on('diagnostics')))) return;
    }
    event.preventDefault();
    event.clipboardData?.setData('text/plain', '•••');
  }
  load();
  window.addEventListener('storage', e => { if (e.key === key || e.key === null) load(); });
  document.addEventListener('copy', protect, true);
  document.addEventListener('cut', protect, true);
  window.SGPrivacy = {on, controls, change};
})();

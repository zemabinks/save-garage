// Save Garage fork · Zema Design. GPL v3 with the additional terms in NOTICE.
// Call once per Colours or Display dialog, just before appending it to the body.
// The original inputs enter the document once and never move during a design switch.
(() => {
  'use strict';
  const root = document.documentElement;
  const make = (tag, cls, text) => {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text) node.textContent = text;
    return node;
  };
  window.SGZemaSettings = d => {
    if (!d.matches('#cv-dialog, #ap-dialog') || d.querySelector('.zsg-list')) return;
    const box = d.querySelector('.dialog-box'), title = box.querySelector('h2');
    const lead = box.querySelector('.cv-lead'), list = make('div', 'zsg-list');
    const head = make('div', 'zsg-head'), prefix = make('span', 'zsg-prefix', 'Settings');
    const help = make('div', 'zsg-help'), mirror = make('div', 'zsg-mirror');
    const name = make('h3'), detail = make('p'), jumps = make('nav', 'zsg-jumps');
    prefix.setAttribute('aria-hidden', 'true');
    mirror.setAttribute('aria-hidden', 'true');
    mirror.setAttribute('data-no-i18n', '');
    jumps.setAttribute('aria-label', 'Settings');
    title.before(head);
    head.append(prefix, title);
    lead.before(help, list);
    mirror.append(name, detail);
    help.append(mirror, lead);
    list.append(...box.querySelectorAll(':scope > :is(fieldset, .cv-system, .cv-note, [data-privacy-panel])'));

    // Buttons jump to a real control. A radio group always lands on its current choice.
    // Both dialogs already include enabled buttons in their Tab cycles.
    const sections = '.cv-opts, .z-choice, [data-privacy-panel]';
    const links = new Map();
    for (const section of list.querySelectorAll(sections)) {
      const source = section.querySelector('legend, .cv-opt-name, :scope > label > span');
      if (!source) continue;
      const button = make('button', '', source.textContent);
      button.type = 'button';
      if (source.hasAttribute('data-no-i18n')) button.setAttribute('data-no-i18n', '');
      button.addEventListener('click', () => {
        const field = section.querySelector('input[type="radio"]:checked') || section.querySelector('input');
        if (!field) return;
        field.focus({preventScroll: true});
        show(field);
        // A shortcut opens a whole group. Keep the title and neighbouring
        // choices in view, even when the previous group is still on screen.
        list.toggleAttribute('data-zsg-end', section === list.lastElementChild);
        section.scrollIntoView({block: 'start', inline: 'nearest', behavior: 'instant'});
        field.closest('label')?.scrollIntoView({block: 'nearest', inline: 'nearest', behavior: 'instant'});
        window.SGZema?.arrive(mirror, 9);
      });
      links.set(section, button);
      jumps.append(button);
    }

    let active;
    function show(target) {
      const row = target?.closest('label');
      if (!jumps.parentNode || !row || !list.contains(row)) return;
      const group = row.closest(sections) || list.querySelector('.ap-palettes');
      if (row !== active) {
        active?.removeAttribute('data-zsg-active');
        active = row;
        row.setAttribute('data-zsg-active', '');
        for (const [section, button] of links) {
          if (group === section) button.setAttribute('aria-current', 'location');
          else button.removeAttribute('aria-current');
        }
      }
      const description = row.querySelector('.cv-opt-desc') ||
        (row.matches('.ap-size') && list.querySelector('#ap-size-note')) ||
        (row.matches('.ap-colour') && list.querySelector('#ap-palette-custom-desc'));
      const label = row.querySelector('.cv-opt-name, .ap-size-name, span');
      name.textContent = (label || title).textContent;
      detail.textContent = description ? description.textContent : '';
      // Mirror the current privacy selection without copying any private data.
      if (group?.hasAttribute('data-privacy-panel')) {
        const enabled = group.querySelector('#ap-privacy-enabled').checked;
        const hidden = Array.from(group.querySelectorAll('[data-privacy-options] input:checked + span'),
          n => n.textContent);
        const tr = word => window.SGI18N?.tr(word) || word;
        detail.textContent = enabled && hidden.length
          ? tr('Hide') + ' · ' + hidden.join(', ')
          : tr('Privacy Mode') + ' · ' + tr(enabled ? 'On' : 'Off');
      }
    }
    const focused = () => list.contains(document.activeElement) ? document.activeElement : list.querySelector('input:checked');
    for (const event of ['focusin', 'change']) list.addEventListener(event, e => show(e.target));
    list.addEventListener('pointerover', e => {
      if (e.pointerType === 'mouse' && !e.buttons && !active?.contains(e.target)) show(e.target);
    });
    list.addEventListener('pointerleave', e => { if (e.pointerType === 'mouse') show(focused()); });

    function sync() {
      const on = root.dataset.design === 'zema';
      if (!on && !d.classList.contains('zsg')) return;
      // Another window can turn the design off while a shortcut has focus.
      if (!on && jumps.contains(document.activeElement)) focused()?.focus({preventScroll: true});
      d.classList.toggle('zsg', on);
      // Last in the cycle, immediately before the first input. Remove completely
      // when off because the existing traps count even visually hidden buttons.
      if (on && !jumps.parentNode) box.append(jumps);
      if (!on) jumps.remove();
      // Read the translated source after SGI18N has walked the added dialog.
      requestAnimationFrame(() => {
        if (!d.isConnected || !d.open) return;
        if (on && jumps.parentNode) show(focused());
        if (d.contains(document.activeElement)) document.activeElement.scrollIntoView({block: 'nearest', inline: 'nearest'});
      });
    }
    const observer = new MutationObserver(sync);
    observer.observe(root, {attributes: true, attributeFilter: ['data-design', 'lang', 'data-text-size']});
    d.addEventListener('close', () => observer.disconnect(), {once: true});
    sync();
  };
})();

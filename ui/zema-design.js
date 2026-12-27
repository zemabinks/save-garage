// Save Garage fork · Zema Design. GPL v3 with the additional terms in NOTICE.
// Presentation only. The editor owns the save, draft, readers, original controls and actions.
(() => {
  'use strict';
  const root = document.documentElement, body = document.body;
  const $ = (selector, parent = document) => parent?.querySelector(selector);
  const all = (selector, parent = document) => Array.from(parent?.querySelectorAll(selector) || []);
  const main = $('#main'), mast = $('#mast');
  const enabled = () => root.dataset.design === 'zema';
  // Keep the loaded sheets in memory. An inactive design should not add
  // selector invalidation work when the original editor redraws its lists.
  const layoutSheets = ['menu', 'panels', 'sections', 'studio'].map(
    name => document.querySelector(`link[href^="zema-${name}.css"]`)?.sheet).filter(Boolean);
  function layoutStyles() {
    for (const sheet of layoutSheets) sheet.disabled = !enabled();
  }
  layoutStyles();
  const text = (node, value) => {
    const next = String(value ?? '');
    if (node && node.textContent !== next) node.textContent = next;
  };
  function make(tag, cls, label) {
    const el = document.createElement(tag);
    if (cls) el.className = cls;
    if (tag === 'button') el.type = 'button';
    if (label != null) text(el, label);
    return el;
  }
  const groups = [
    ['crew', 'Crew', ['world', 'body', 'npcswap'], 'Lucia and Jason', 'Body sliders'],
    ['closet', 'Closet', ['wardrobe'], 'Clothing & style', 'Saved outfits'],
    ['garage', 'Garage', ['garage'], 'Your garages', 'Car Editor Studio'],
    ['guns', 'Guns', ['ammo', 'consumables'], 'Guns and ammo', 'Consumables'],
    ['money', 'Money', ['money'], 'Bank account', 'Family Savings'],
    ['progress', 'Progress', ['completion', 'missions', 'trophies', 'stats'], 'Completion', 'Missions'],
    ['map', 'Map', ['teleport'], 'Teleport', 'Map'],
    ['extras', 'Extras', ['fix', 'all', 'data'], 'Fix a problem', 'Save data']
  ];
  // Keep the eight picture panels stable. A new editor section still has its
  // original route under This save and a labelled tab in Extras until grouped.
  const grouped = new Set(['overview', ...groups.flatMap(g => g[2])]);
  function groupOf({tab, sections}) {
    const group = groups.find(g => g[2].includes(tab));
    if (group && group[0] !== 'extras') return group;
    const [key, label, tabs] = groups.at(-1);
    const other = sections.map(([id]) => id).filter(id => !grouped.has(id));
    return group || other.includes(tab) ? [key, label, [...tabs, ...other]] : null;
  }
  const amounts = new Intl.NumberFormat('en-US', {maximumFractionDigits: 2});
  const cash = n => Number.isFinite(n) ? '$' + amounts.format(n) : '—';
  let api, active, outerMenu, drawer, foot, stage, header, deck, context, board, restoreFocus, turntable, categories;
  let chosen = 'garage', touchStart = '', pendingSize, fullTab = '', oldAnchor;
  let lastGarage, lastPage = '', lastFile, lastSection, switching = false;
  const tr = s => api?.translate(s) ?? s;
  const foldState = new WeakMap(), positions = new WeakMap();
  const isTyping = e => e.target?.matches?.('input, textarea, select, [role="textbox"], [contenteditable]:not([contenteditable=false])');
  const controls = 'button:not(:disabled), input:not(:disabled), a[href], select:not(:disabled), summary, textarea';
  // WebKit can scroll a transformed button behind the fixed pending bar.
  // Read the final position after the selection has expanded. Never pull the
  // user back from the save picker or follow a mouse hovering over the deck.
  let visibilityFrame = 0, footerFrame = 0;
  function showSelection(tapped) {
    if (!deck || (!root.hasAttribute('data-z-stack') && !root.hasAttribute('data-z-tiny'))) return;
    if (visibilityFrame) cancelAnimationFrame(visibilityFrame);
    visibilityFrame = requestAnimationFrame(() => {
      visibilityFrame = 0;
      const tile = deck && $('.z-tile.is-picked', deck);
      if (!tile || (tile !== document.activeElement && tile !== tapped)) return;
      const available = foot.getBoundingClientRect().top - 6;
      let box = $('.z-expanded', tile).getBoundingClientRect();
      if (box.height > available - 6) box = $('.z-word', tile).getBoundingClientRect();
      const by = box.top < 6 ? box.top - 6 : Math.max(0, box.bottom - available);
      if (Math.abs(by) >= 1) window.scrollBy(0, by);
    });
  }
  // Include Display's text scale in breakpoints. Browser zoom already reduces
  // the CSS viewport, whereas the application's own scale changes the root em.
  function adapt() {
    if (!active && !stage) return;
    const em = .16 * (Number(root.dataset.textSize) || 100);
    const w = innerWidth / em, h = innerHeight / em;
    root.toggleAttribute('data-z-medium', w < 67);
    root.toggleAttribute('data-z-small', w < 50);
    root.toggleAttribute('data-z-tiny', w < 32 || h < 28);
    root.toggleAttribute('data-z-narrow', w < 20);
    root.toggleAttribute('data-z-stack', w < 50 || h < 28 || innerHeight > innerWidth * .97);
    turntable?.adapt();
    showSelection();
  }
  function action(label, cls, key) {
    const b = make('button', cls);
    b.append(make('span', '', label));
    if (key) {
      const k = make('kbd', '', key);
      k.setAttribute('aria-hidden', 'true');
      k.setAttribute('data-no-i18n', '');
      b.append(k);
    }
    return b;
  }
  function changePage(b, tab, sub) {
    b.dataset.act = 'tab';
    b.dataset.tab = tab;
    if (sub) b.dataset.sub = sub;
    return b;
  }
  function switchPanel(which) {
    if (!deck) return;
    const current = $('.z-tile.is-picked', deck), tile = $('.z-tile[data-z-key="' + which + '"]', deck);
    if (!tile || current === tile) return;
    chosen = which;
    for (const child of deck.tiles) {
      const on = child === tile;
      child.classList.toggle('is-picked', on);
      child.classList.toggle('is-after', child.index > tile.index);
      child.tabIndex = on ? 0 : -1;
      child.setAttribute('aria-current', on ? 'true' : 'false');
    }
    // The roving tab stop and the picture under the pointer must agree. Keep
    // focus inside the menu only if the previous tile already had focus.
    if (current && current === document.activeElement) tile.focus({preventScroll: true});
  }
  function describe(id, first, second) {
    const tile = deck?.tiles.find(t => t.dataset.zKey === id);
    if (!tile) return;
    text($('.z-brief', tile), first);
    text($('.z-sub', tile), second);
  }
  function garageSummary(data) {
    if (data) describe('garage', tr(data.count === 1 ? '1 vehicle' : `${data.count} vehicles`) + ', ' +
      tr(data.free === 1 ? '1 free spot' : `${data.free} free spots`), data.names.join(', ') || tr('Add a car'));
  }
  function populateHome(c) {
    if (!deck) return;
    if (Number.isFinite(c.bank) || Number.isFinite(c.savings))
      describe('money', tr('Bank') + ' ' + cash(c.bank), tr('Family Savings') + ' ' + cash(c.savings));
    if (c.progress != null) describe('progress', tr(`${amounts.format(c.progress)}% complete`), [tr('Missions'), tr('Trophies'), tr('Stats')].join(' · '));
    if (c.ammo != null) describe('guns', tr('Ammo') + ' · ' + c.ammo, c.weapons == null ? tr('Add guns') : tr('Weapons carried') + ' · ' + c.weapons);
    const levels = c.levels?.map(x => {
      const parts = ['muscle', 'cardio', 'focus'].map(k => {
        const saved = x.levels?.[k], value = c.changedLevels?.[x.key]?.[k] ?? saved?.value;
        return Number.isFinite(value) && Number.isFinite(saved?.max) ? (value + 1) + '/' + (Math.max(saved.value, saved.max) + 1) : '';
      });
      return parts.every(Boolean) ? (x.key === 'lucia' ? 'Lucia' : 'Jason') + '  ' + parts.join(' · ') : '';
    }).filter(Boolean);
    if (levels?.length) describe('crew', levels[0], levels[1] || tr('Strength, cardio and focus'));
    if (c.items?.lucia?.items != null) describe('closet', 'Lucia · ' + amounts.format(c.items.lucia.items),
      c.items.jason?.items == null ? tr('Saved outfits') : 'Jason · ' + amounts.format(c.items.jason.items));
    if (lastGarage?.revision === c.revision && lastGarage.file === c.file && lastGarage.summary === c.garageEdits) {
      garageSummary(lastGarage.value);
      return;
    }
    const request = lastGarage = {revision: c.revision, file: c.file, summary: c.garageEdits};
    api.garage().then(data => {
      if (request !== lastGarage) return;
      request.value = data;
      if (active && deck && context.file === c.file) garageSummary(data);
    }).catch(() => { /* Keep the descriptive fallback. The garage itself offers Retry. */ });
  }
  // The Progress card opens a visual index. Direct section links and Find
  // still go straight to their destination without an extra interaction.
  function showProgress(tile) {
    if (categories?.open || !deck || !main.contains(tile)) return;
    const ids = groupOf({...context, tab: 'completion'})[2];
    // On the overview the original actions live in the task list and More
    // tools. The editor's tab strip only exists after a destination opens.
    const sourceFor = id => {
      const source = $('.hub [data-act="tab"][data-tab="' + id + '"]', main);
      if (!source) return null;
      const [state] = tabAccess(null, [source]);
      return state.hidden || state.disabled ? null : source;
    };
    const available = ids.flatMap(id => {
      const source = sourceFor(id);
      const entry = context.sections.find(s => s[0] === id);
      if (!entry || !source) return [];
      return [entry];
    });
    if (!available.length) return;
    const dialog = categories = make('dialog', 'z-progress');
    const heading = make('h2', '', tr('Progress'));
    heading.id = 'z-progress-label';
    dialog.setAttribute('aria-labelledby', heading.id);
    const top = make('div', 'z-progress-top'), row = make('nav', 'z-categories');
    top.append(heading);
    row.setAttribute('aria-labelledby', heading.id);
    const count = make('span', 'z-page-count'), close = action(tr('Back'), 'z-cancel', 'Esc');
    count.setAttribute('aria-live', 'polite');
    count.setAttribute('data-no-i18n', '');
    const cards = available.map(([id, name]) => {
      const card = make('button', 'z-category');
      card.dataset.tab = id;
      card.append(make('span', '', tr(name)));
      row.append(card);
      return card;
    });
    let current = -1;
    function select(i, focus) {
      if (current !== i) {
        current = i;
        cards.forEach((card, j) => {
          card.tabIndex = i === j ? 0 : -1;
          card.classList.toggle('is-picked', i === j);
        });
        text(count, (i + 1) + '  /  ' + cards.length);
      }
      if (!focus) return;
      cards[i].focus({preventScroll: true});
      cards[i].scrollIntoView({block: 'nearest', inline: 'nearest'});
    }
    row.addEventListener('keydown', e => {
      if (e.altKey || e.ctrlKey || e.metaKey || e.isComposing) return;
      const dir = root.dir === 'rtl' ? -1 : 1;
      const by = {ArrowLeft: -dir, ArrowRight: dir, ArrowUp: -1, ArrowDown: 1}[e.key];
      if (!by && e.key !== 'Home' && e.key !== 'End') return;
      e.preventDefault();
      const n = cards.length;
      select(e.key === 'Home' ? 0 : e.key === 'End' ? n - 1 : (current + n + by) % n, true);
    });
    // Opening the dialog or scrolling its rail puts a different card under a
    // stationary pointer. Only intentional movement should replace key focus.
    row.addEventListener('pointermove', e => {
      if (e.pointerType !== 'mouse' || e.buttons) return;
      const i = cards.indexOf(e.target.closest('button'));
      if (i >= 0 && current !== i) {
        select(i, false);
        if (row.contains(document.activeElement)) cards[i].focus({preventScroll: true});
      }
    });
    row.addEventListener('focusin', e => {
      const i = cards.indexOf(e.target);
      if (i >= 0) select(i, false);
    });
    row.addEventListener('wheel', e => {
      if (e.ctrlKey || e.shiftKey || Math.abs(e.deltaX) >= Math.abs(e.deltaY) || row.scrollWidth <= row.clientWidth) return;
      const past = row.scrollLeft;
      row.scrollLeft += (root.dir === 'rtl' ? -1 : 1) * e.deltaY * (e.deltaMode === 1 ? 18 : 1);
      if (past !== row.scrollLeft) e.preventDefault();
    }, {passive: false});
    row.addEventListener('click', e => {
      const card = e.target.closest('button');
      if (!card || !dialog.open) return;
      const source = sourceFor(card.dataset.tab);
      dialog.close();
      if (source) source.click();
    });
    close.addEventListener('click', () => dialog.close());
    dialog.addEventListener('close', () => {
      dialog.remove();
      if (categories === dialog) categories = null;
    }, {once: true});
    dialog.append(top, row, count, close);
    select(0, false);
    body.append(dialog);
    dialog.showModal();
    select(0, true);
  }
  function backToDeck() {
    window.scrollTo(0, 0);
    $('.z-tile.is-picked', deck)?.focus({preventScroll: true});
  }
  function removeDeck() {
    if (!deck) return;
    deck.observer?.disconnect();
    deck.files?.remove();
    deck.remove();
    deck = null;
  }
  function saveHeading() {
    if (!$('.save-head', main)) return;
    const files = deck.files = make('div', 'z-files');
    const home = action('Home', 'z-files-home');
    home.addEventListener('click', backToDeck);
    files.append(home, make('h2', '', tr('This save')));
    const slots = all('.saves > [data-act="slot"]', main);
    const selected = slots.findIndex(b => b.getAttribute('aria-pressed') === 'true');
    if (selected >= 0 && slots.length > 1) {
      const count = make('span', 'z-files-count');
      count.append(make('bdi', '', (selected + 1) + ' / ' + slots.length));
      files.append(count);
    }
    deck.after(files);
    if (!window.IntersectionObserver) return;
    const shell = deck;
    deck.observer = new IntersectionObserver(([entry]) => {
      if (shell !== deck) return;
      const away = entry.boundingClientRect.bottom < Math.min(entry.boundingClientRect.height, innerHeight) / 2;
      text($('.z-this span', foot), tr(away ? 'Back' : 'This save'));
      text($('.z-this kbd', foot), away ? 'Esc' : '↓');
    }, {threshold: [0, .5]});
    deck.observer.observe(deck);
  }
  function buildDeck(c) {
    deck = make('nav', 'z-deck');
    deck.setAttribute('aria-label', tr('What do you want to change?'));
    const brand = make('div', 'z-brand');
    brand.setAttribute('data-no-i18n', '');
    brand.append(make('strong', '', 'Save Garage'), make('span', '', tr('zema’s fork · unofficial')));
    const track = make('div', 'z-track');
    deck.tiles = groups.map(([id, name, tabs, line, sub], index) => {
      const tile = changePage(make('button', 'z-tile'), tabs[0], id === 'closet' ? 'clothing' : id === 'garage' ? 'mine' : '');
      tile.id = 'z-home-' + id;
      if (id === 'progress' && window.HTMLDialogElement?.prototype.showModal) {
        delete tile.dataset.act;
        tile.setAttribute('aria-haspopup', 'dialog');
        tile.addEventListener('click', () => showProgress(tile));
      }
      tile.dataset.zKey = id;
      tile.index = index;
      tile.style.setProperty('--z-index', index);
      const artwork = make('span', 'z-cover');
      artwork.setAttribute('aria-hidden', 'true');
      const label = make('span', 'z-spine', tr(name));
      label.setAttribute('aria-hidden', 'true');
      const expanded = make('span', 'z-expanded');
      const headline = tr(name);
      const units = Array.from(headline).reduce((n, ch) =>
        n + (/[\u3000-\u9fff\uac00-\ud7ff]/.test(ch) ? 1.88 : /[^\u0000-\u024f]/.test(ch) ? 1.65 : 1), 0);
      if (units > 6) tile.style.setProperty('--z-word-scale', (index === 0 ? 5.55 : 5.72) / units);
      expanded.append(make('strong', 'z-word', headline), make('span', 'z-brief', tr(line)), make('span', 'z-sub', tr(sub)));
      tile.append(artwork, label, expanded);
      track.append(tile);
      return tile;
    });
    deck.append(brand, track);
    main.prepend(deck);
    saveHeading();
    switchPanel(chosen);
    populateHome(c);
  }

  function buildFrame() {
    stage = make('div', 'z-stage');
    stage.setAttribute('aria-hidden', 'true');
    stage.innerHTML = '<div class="z-backdrop"></div><div class="z-vehicle"></div><div class="z-call"><strong></strong><span></span></div>';
    foot = make('nav', 'z-foot');
    foot.setAttribute('aria-label', tr('Shortcuts'));
    const info = make('div', 'z-info');
    info.append(make('b', 'z-position'), make('span', 'z-caption'));
    const back = changePage(action('Back', 'z-back', 'Esc'), 'overview');
    const find = action('Find', 'z-find', '/');
    find.dataset.act = 'find-open';
    const menu = action('Menu', 'z-menu', 'M');
    menu.setAttribute('aria-controls', 'mast');
    menu.setAttribute('aria-expanded', 'false');
    foot.append(info, action('This save', 'z-this', '↓'), back, find, menu);
    body.append(stage, foot);
    adapt();
    const close = action('Close', 'z-close', 'Esc');
    mast.prepend(close);
    if (window.ResizeObserver) {
      pendingSize = new ResizeObserver(entries => {
        // The app already measures the draft in --bar-h. Adjusting its
        // maximum height during this delivery can resize an observed sibling
        // before WebKit has delivered that sibling's notification.
        if (entries.some(entry => entry.target === foot) && !footerFrame) {
          footerFrame = requestAnimationFrame(() => {
            footerFrame = 0;
            const value = foot.offsetHeight + 'px';
            if (root.style.getPropertyValue('--z-footer') !== value) root.style.setProperty('--z-footer', value);
          });
        }
        showSelection();
      });
      pendingSize.observe($('#pending'));
      pendingSize.observe(foot);
    }
  }
  // Transfers, help and the platform chooser keep the same mast as the
  // editor. Leave the live step, connection and update status in the bar.
  let stepSize, currentStep;
  function showCurrentStep() {
    if (!outerMenu || drawer) return;
    const steps = $('#route .steps', mast);
    const step = currentStep = $('.step.current', steps);
    if (!step || steps.scrollWidth <= steps.clientWidth) return;
    const rail = steps.getBoundingClientRect(), item = step.getBoundingClientRect();
    if (item.left < rail.left || item.right > rail.right)
      steps.scrollLeft += (item.left + item.right - rail.left - rail.right) / 2;
  }
  function outsideEditor(show) {
    if (!!outerMenu === show) return;
    if (show) {
      outerMenu = action('Menu', 'z-menu', 'M');
      outerMenu.setAttribute('aria-controls', 'mast');
      outerMenu.setAttribute('aria-expanded', 'false');
      mast.append(outerMenu);
      mast.prepend(action('Close', 'z-close', 'Esc'));
      const steps = $('#route .steps', mast);
      if (steps) {
        stepSize = new ResizeObserver(showCurrentStep);
        stepSize.observe(steps);
      }
    } else {
      stepSize?.disconnect();
      stepSize = currentStep = null;
      showMenu(false, false);
      outerMenu.remove();
      outerMenu = null;
      $('.z-close', mast)?.remove();
    }
    root.toggleAttribute('data-z-outer', show);
  }
  function showMenu(open, focus = true) {
    if ((!active && !outerMenu) || open === !!drawer) return;
    if (outerMenu) {
      if (open) root.style.setProperty('--z-mast-height', mast.offsetHeight + 'px');
      else root.style.removeProperty('--z-mast-height');
    }
    const button = outerMenu || $('.z-menu', foot);
    root.toggleAttribute('data-z-menu', open);
    button.setAttribute('aria-expanded', String(open));
    if (open) {
      drawer = document.activeElement;
      mast.scrollTop = 0;
      if (focus) ($('#find-pill:not([hidden]):enabled', mast) || $('.z-close', mast)).focus({preventScroll: true});
    } else {
      if (drawer && focus) (drawer.isConnected && drawer.offsetWidth ? drawer : button).focus({preventScroll: true});
      drawer = null;
    }
  }
  function showSave() {
    if (deck) {
      const target = $('.save-head') || $('.hub');
      if (!target) return;
      const atTop = scrollY < deck.offsetHeight / 2;
      if (atTop) {
        target.tabIndex = -1;
        target.focus({preventScroll: true});
        (deck.files || target).scrollIntoView({block: 'start'});
      } else {
        backToDeck();
      }
      return;
    }
    const open = root.toggleAttribute('data-z-save');
    $('.z-save', header)?.setAttribute('aria-expanded', String(open));
    if (open) {
      const nav = $('[data-edit-nav]');
      nav?.scrollIntoView({block: 'nearest'});
      $(controls, nav)?.focus({preventScroll: true});
    }
  }
  // Read the original strip with only our own presentation rule suspended.
  // Batch reads before writing any badges so an added CSS restriction (or a
  // changed breakpoint) can never grant access through a stale mirror.
  function tabAccess(strip, items) {
    const cache = new Map();
    function concealed(node) {
      if (!node || node === main) return false;
      if (cache.has(node)) return cache.get(node);
      const style = getComputedStyle(node);
      const hidden = !node.isConnected || node.hidden || node.inert || node.getAttribute('aria-hidden') === 'true' ||
        style.display === 'none' || style.visibility !== 'visible' || style.contentVisibility === 'hidden' ||
        concealed(node.parentElement);
      cache.set(node, hidden);
      return hidden;
    }
    const probe = strip?.isConnected && (strip.querySelector('[data-z-mirrored]') ||
      main.querySelector('.wdx-shell[data-wdx-full="true"]'));
    if (probe) strip.setAttribute('data-z-reading', '');
    try {
      return items.map(item => ({hidden: concealed(item),
        disabled: item.matches(':disabled') || !!item.closest('[aria-disabled="true"]')}));
    } finally {
      if (probe) strip.removeAttribute('data-z-reading');
    }
  }
  function headerFor(c, panel, group) {
    const head = make('header', 'z-head');
    const prev = changePage(action(group[2].length === 1 && group[0] === 'money' ? 'Home' : group[1], 'z-parent'), 'overview');
    prev.prepend(make('span', 'z-chevron', '‹'));
    const pageTitle = make('div', 'z-heading'), h = make('h2', 'z-title');
    h.id = 'z-section-title';
    h.tabIndex = -1;
    const tabs = make('nav', 'z-tabs');
    tabs.setAttribute('aria-label', group[1]);
    let sub = $('.ga-subtabs, .wd3-tabs', panel);
    const section = id => c.sections.find(s => s[0] === id)?.[1];
    let title = $('.mx-title, .wd3-head > h2, .section-head > h2', panel)?.textContent || section(c.tab);
    if (sub) {
      head.setAttribute('data-z-subtabs', '');
      // One observer for the strip, including conditional tabs inserted after
      // first paint. Keep existing nodes and focus when only a badge changes.
      const mirrors = new Map();
      const sync = () => {
        // The Wardrobe replaces the whole tab strip when counts change.
        // Resolve its successor before using any of the mirrored controls.
        if (!panel.contains(sub)) {
          const next = $('.ga-subtabs, .wd3-tabs', panel);
          if (next) { sub = next; observe(); }
        }
        const items = !panel.contains(sub) ? [] :
          all(':scope > button.ga-tab[data-sub]:is([data-act="ga-sub"], [data-act="wd-sub"])', sub);
        const eligibility = tabAccess(sub, items);
        let restore = false;
        for (const [item, b] of mirrors) {
          if (items.includes(item)) continue;
          item.removeAttribute('data-z-mirrored');
          mirrors.delete(item);
          const replacement = items.find(n => n.id && n.id === item.id && n.dataset.sub === item.dataset.sub);
          if (replacement && !mirrors.has(replacement)) {
            replacement.setAttribute('data-z-mirrored', '');
            mirrors.set(replacement, b);
            b.zSource = replacement;
            continue;
          }
          if (b === document.activeElement) restore = true;
          b.remove();
        }
        for (const [index, item] of items.entries()) {
          const name = $('.ga-tab-lbl', item)?.textContent || item.textContent.trim();
          const on = item.getAttribute('aria-selected') === 'true';
          if (on) title = name;
          let b = mirrors.get(item);
          if (!b) {
            b = action(name, 'z-tab');
            b.zSource = item;
            mirrors.set(item, b);
            item.setAttribute('data-z-mirrored', '');
          }
          b.id = 'z-' + (item.id || 'sub-' + item.dataset.sub);
          b.dataset.zSub = item.dataset.sub;
          const access = eligibility[index];
          if (b === document.activeElement && (access.hidden || access.disabled)) restore = true;
          b.disabled = access.disabled;
          b.hidden = access.hidden;
          b.setAttribute('aria-pressed', String(on));
          if (item.hasAttribute('aria-controls')) b.setAttribute('aria-controls', item.getAttribute('aria-controls'));
          else b.removeAttribute('aria-controls');
          b.title = [name, $('.wd3-tab-sub', item)?.textContent, $('.ga-tab-n', item)?.textContent].filter(Boolean).join(' · ');
          const count = $('.ga-tab-dot', item)?.textContent;
          text(b.firstElementChild, name);
          const badge = $('.z-count', b);
          if (!count) badge?.remove();
          else if (badge) text(badge, count);
          else b.append(make('b', 'z-count', count));
          if (tabs.children[index] !== b) tabs.insertBefore(b, tabs.children[index] || null);
        }
        text(h, title);
        if (restore) ($('.z-tab[aria-pressed=true]:not([hidden]):enabled', tabs) ||
          $('.z-tab:not([hidden]):enabled', tabs) || $('.z-back', head))?.focus({preventScroll: true});
      };
      const watch = new MutationObserver(sync);
      const state = {attributes: true, attributeFilter: ['aria-controls', 'aria-selected', 'aria-disabled', 'aria-hidden',
        'inert', 'disabled', 'hidden', 'id', 'class', 'data-act', 'data-sub', 'style']};
      function observe() {
        watch.disconnect();
        watch.observe(sub, {...state, subtree: true, childList: true, characterData: true});
        for (let node = sub.parentElement; node && node !== main; node = node.parentElement)
          watch.observe(node, {...state, childList: true});
      }
      // Let the new section take its final layout before reading tab styles.
      // Its title also labels the panel rail built just before that read.
      const current = $('button.ga-tab[aria-selected=true]', sub);
      if (current) title = $('.ga-tab-lbl', current)?.textContent || current.textContent.trim();
      head.mountTabs = () => { sync(); observe(); };
      let recheck = 0;
      const resize = () => {
        if (!recheck) recheck = requestAnimationFrame(() => { recheck = 0; sync(); });
      };
      window.addEventListener('resize', resize, {passive: true});
      head.clearTabs = () => {
        window.removeEventListener('resize', resize);
        cancelAnimationFrame(recheck);
        watch.disconnect();
        for (const item of mirrors.keys()) item.removeAttribute('data-z-mirrored');
      };
    } else if (group[2].length > 1) {
      for (const tab of group[2]) {
        const source = document.getElementById('tab-' + tab);
        if (!section(tab) || !source || source.hidden) continue;
        const name = {world: 'Lucia and Jason', body: 'Body', npcswap: 'Play as', completion: '100%', ammo: 'Weapons and ammo'}[tab] || section(tab);
        const b = changePage(action(name, 'z-tab'), tab);
        b.disabled = source.disabled || source.getAttribute('aria-disabled') === 'true';
        b.id = 'z-tab-' + tab;
        b.setAttribute('aria-pressed', String(tab === c.tab));
        const count = make('b', 'z-count', $('[data-count]', source)?.textContent);
        count.dataset.count = tab;
        b.append(count);
        tabs.append(b);
      }
    }
    text(h, c.tab === 'ammo' ? 'Weapons and ammo' : title);
    pageTitle.append(h);
    const badge = $('.mx-head .risk, :scope > .section-head > .risk, :scope > :is(.mg3, .ns-page, .bs-view, .wd3-page, .ga3-page) > .section-head > .risk', panel);
    if (badge && !badge.querySelector('button, a')) {
      const copy = badge.cloneNode(true);
      copy.removeAttribute('id');
      pageTitle.append(copy);
      head.setAttribute('data-z-badge', '');
    }
    const tools = make('div', 'z-options');
    const save = action('This save', 'z-save');
    save.id = 'z-save-options';
    save.setAttribute('aria-expanded', String(root.hasAttribute('data-z-save')));
    const more = action('All controls', 'z-full');
    more.id = 'z-all-controls';
    more.setAttribute('aria-pressed', String(fullTab === c.tab));
    tools.append(save, more);
    const balances = make('div', 'z-balances');
    for (const [k, label] of [['bank', 'Bank'], ['savings', 'Savings']]) {
      const line = make('div'), value = make('b', 'z-' + k, cash(c[k]));
      value.setAttribute('data-no-i18n', '');
      line.append(make('span', '', label), value);
      balances.append(line);
    }
    head.append(prev, pageTitle, balances, tools, tabs);
    return head;
  }

  // A salon or tool catalogue can span over a dozen screens. Link to the
  // live sections so disabled states, search and drafts stay with the editor.
  function closetIndex(panel) {
    const stage = $('#wd-stage', panel);
    const part = stage?.getAttribute('aria-labelledby');
    let groups;
    if (part === 'wd-tab-barber') {
      groups = all('.cl-promo, .wd-barber > .bb-sec, .nl-stage > .bb-sec, .wd-eyes, .cl-stage', stage);
    } else if (part === 'wd-tab-tools') {
      groups = all('.wd-tools-grid > .wd-tool-sec, .wd-fixes-wrap > .wd-foot', stage);
    } else return;
    sectionIndex(groups, main, panel, 'closet', $('#z-section-title')?.textContent || tr('Wardrobe and gear'));
  }

  function sectionIndex(groups, parent, before, key, title) {
    const nav = make('nav', 'z-' + key + '-index');
    nav.setAttribute('aria-label', title);
    const targets = [];
    for (const group of groups) {
      const heading = $('h3, h4', group) || $('.row > button[data-act]', group);
      const copy = heading?.cloneNode(true);
      if (copy) for (const extra of all('.risk, .vh, svg, button, .badge', copy)) extra.remove();
      const label = copy?.textContent.trim();
      if (!label || group.hidden) continue;
      const link = make('a', '', label);
      link.href = '#' + (group.id || ('z-' + key + '-section-' + targets.length));
      targets.push({group, link, generated: !group.id, addFocus: !group.hasAttribute('tabindex')});
      nav.append(link);
    }
    if (targets.length < 2) return;
    for (const {group, link, generated, addFocus} of targets) {
      if (generated) group.id = link.hash.slice(1);
      // The late catalogue redraw restores focus by ID. Its replacement
      // section must already accept focus without adding a Tab stop.
      if (addFocus) group.tabIndex = -1;
      link.addEventListener('click', event => {
        event.preventDefault();
        group.scrollIntoView({block: 'start'});
        group.focus({preventScroll: true});
      });
    }
    parent.insertBefore(nav, before);
    watchSections(targets.map(item => item.link));
    header.clearIndex = () => {
      nav.remove();
      for (const {group, generated, addFocus} of targets) {
        if (generated) group.removeAttribute('id');
        if (addFocus) group.removeAttribute('tabindex');
      }
    };
  }

  // Keep the existing jump links, edit controls and search results in one
  // document. Track the first section in view, including filtered results.
  let stopJumps;
  function watchSections(links) {
    if (!links.length || !window.IntersectionObserver) return;
    const groups = links.map(a => document.getElementById(a.hash.slice(1)));
    // Let native fragment navigation put the keyboard at the section it
    // reveals. Leave existing Tab stops and the other design untouched.
    const marked = groups.filter(el => el && !el.hasAttribute('tabindex'));
    for (const el of marked) el.tabIndex = -1;
    const seen = new Set();
    let activeLink;
    const observer = new IntersectionObserver(entries => {
      if (stopJumps !== stop) return;
      for (const entry of entries) {
        if (entry.isIntersecting) seen.add(entry.target);
        else seen.delete(entry.target);
      }
      const next = links[groups.findIndex(group => seen.has(group))];
      if (next === activeLink) return;
      activeLink?.removeAttribute('aria-current');
      activeLink = next;
      next?.setAttribute('aria-current', 'location');
    }, {rootMargin: '-8% 0px -14% 0px'});
    for (const el of groups) if (el) observer.observe(el);
    function stop() {
      observer.disconnect();
      for (const el of marked) el.removeAttribute('tabindex');
      activeLink?.removeAttribute('aria-current');
      stopJumps = null;
    }
    stopJumps = stop;
  }
  function removeHeader() {
    stopJumps?.();
    header?.clearIndex?.();
    header?.clearTabs?.();
    header?.remove();
    header = null;
  }
  // Preserve the actual nodes. In particular switching must never call renderMain, initiate
  // a transfer, reset a viewer, dispatch a form action or synthesise an input event.
  function detach(anchor) {
    if (categories?.open) categories.close();
    outsideEditor(false);
    if (active) showMenu(false, false);
    turntable?.close();
    turntable = null;
    board?.destroy(anchor);
    board = null;
    removeHeader();
    removeDeck();
    header = deck = null;
    for (const attr of ['data-z-view', 'data-z-mode', 'data-z-save', 'data-z-menu', 'data-z-outfit', 'data-z-closet-page',
      'data-z-medium', 'data-z-small', 'data-z-tiny', 'data-z-narrow', 'data-z-stack']) root.removeAttribute(attr);
    if (stage) {
      stage.remove();
      foot.remove();
      $('.z-close', mast)?.remove();
      stage = foot = null;
      pendingSize?.disconnect();
      if (footerFrame) cancelAnimationFrame(footerFrame);
      footerFrame = 0;
      root.style.removeProperty('--z-footer');
    }
    context = null;
    active = false;
  }
  function draw() {
    if (!api || !enabled()) return;
    if (categories?.open) categories.close();
    const c = api.context(), panel = $('#panel', main), group = c && groupOf(c);
    if (!c || !panel || (c.tab !== 'overview' && !group)) {
      if (active) {
        detach();
        // A scrolled editor or save picker should not land midway through
        // Help, the connection steps or another full-page destination.
        if (!c) window.scrollTo(0, 0);
      }
      outsideEditor(true);
      if (!drawer && currentStep !== $('#route .step.current', mast)) requestAnimationFrame(showCurrentStep);
      stopJumps?.();
      if (!c) watchSections(all('.help-toc a[href^="#help-"]', main));
      lastGarage = lastFile = lastSection = null;
      return;
    }
    outsideEditor(false);
    const home = c.tab === 'overview';
    const same = lastFile === c.file && lastSection === c.revision;
    if (!same) {
      chosen = 'garage';
      lastGarage = null;
      window.SGZemaPanels?.clear();
    }
    if (lastPage && lastPage !== c.tab) root.removeAttribute('data-z-save');
    if (fullTab !== c.tab) fullTab = '';
    lastPage = c.tab;
    lastFile = c.file;
    lastSection = c.revision;
    context = c;
    if (!active) buildFrame();
    else if (drawer) showMenu(false, false);
    active = true;
    board?.destroy();
    board = null;
    removeHeader();
    removeDeck();
    deck = header = null;
    root.dataset.zView = c.tab;
    root.removeAttribute('data-z-mode');
    root.toggleAttribute('data-z-closet-page', c.tab === 'wardrobe' && !!$(
      '#panel > #wd-stage:is([aria-labelledby=wd-tab-weapons], [aria-labelledby=wd-tab-outfits], ' +
      '[aria-labelledby=wd-tab-fursuit], [aria-labelledby=wd-tab-barber], [aria-labelledby=wd-tab-tools]), ' +
      '#panel > #wd-stage[aria-labelledby=wd-tab-editor] > .wd-stage-card > .oe-head', panel));
    const outfit = c.tab === 'wardrobe' && !!$('[data-wdx-host]', panel);
    if (outfit) root.dataset.zOutfit = fullTab === c.tab ? 'full' : 'studio';
    else root.removeAttribute('data-z-outfit');
    if (c.tab !== 'garage' && turntable) { turntable.close(); turntable = null; }
    if (home) {
      buildDeck(c);
      text($('.z-position', foot), c.slot);
      text($('.z-caption', foot), c.auto ? tr('This is the Autosave.') : '');
    } else {
      lastGarage = null;
      chosen = group[0];
      header = headerFor(c, panel, group);
      main.prepend(header);
      if (c.tab === 'stats') watchSections(all('.pp3-jump [data-pp3-jump]', panel));
      if (c.tab === 'completion') {
        const more = $('[data-keep="compMore"]', panel);
        const fields = more && $('.cp3-fold-body', more);
        if (fields) {
          const groups = all(':scope > .group:has(> .section-head > h3)', fields);
          sectionIndex(groups, fields, fields.firstElementChild, 'completion', $('.cp3-sum-t', more)?.textContent || tr('Progress'));
        }
      }
      const lead = $('.mx-lead, .wd3-lead, .mg3-lead', panel)?.textContent || c.task || '';
      const caption = $('.z-caption', foot);
      text(caption, lead);
      caption.title = lead;
      text($('.z-position', foot), c.slot);
      if (fullTab !== c.tab && !c.studio && window.SGZemaPanels) {
        if (c.tab === 'garage' && !turntable) turntable = window.SGZemaVehicle?.create(stage, tr);
        board = window.SGZemaPanels.build({panel, c, main, header, stage, foot, $, all, make, text, tr, cash, foldState,
          anchor: switching ? oldAnchor : null, redraw: draw, workshop: api.workshop, turntable});
      }
      if (!board) {
        if (c.tab === 'wardrobe' && !outfit) closetIndex(panel);
        if (turntable) { turntable.close(); turntable = null; }
        const more = $('.z-full', header);
        more.hidden = !outfit && fullTab !== c.tab;
        const scene = {all: 'motel', data: 'city', stats: 'hills', teleport: 'keys', body: c.wardrobe || 'lucia',
          garage: 'motel', wardrobe: c.wardrobe || 'lucia', npcswap: 'jason', fix: 'motel', completion: 'hills',
          missions: 'city', trophies: 'keys', world: 'lucia', ammo: 'jason', consumables: 'motel', money: 'palms'}[c.tab];
        if (scene && !c.studio) stage.dataset.art = scene;
        else stage.removeAttribute('data-art');
        stage.setAttribute('data-wide', '');
        $('.z-vehicle', stage).replaceChildren();
        $('.z-call', stage).hidden = true;
      }
    }
    if (body.classList.contains('st-open')) root.removeAttribute('data-z-save');
    header?.mountTabs?.();
  }
  function refresh() {
    if (!active || !enabled()) return;
    const c = api.context();
    if (!c || c.tab !== context.tab || c.file !== context.file) return;
    context = c;
    if (deck) populateHome(c);
    if (header) {
      text($('.z-bank', header), cash(c.bank));
      text($('.z-savings', header), cash(c.savings));
      board?.refresh(c);
    }
  }
  function navigated(was, trigger) {
    if (!active) return false;
    if (trigger.dataset.who && board?.who) board.who(trigger.dataset.who);
    if (was !== context.tab) window.scrollTo(0, 0);
    if (deck) {
      $('.z-tile.is-picked', deck)?.focus({preventScroll: true});
    } else {
      const current = trigger.classList.contains('z-tab') && $('.z-tab[aria-pressed=true]', header);
      (current || $('.z-title', header))?.focus({preventScroll: true});
      if (current) current.scrollIntoView({block: 'nearest', inline: 'nearest'});
    }
    return true;
  }
  function reveal(target) {
    if (!enabled()) return;
    if (target.lang || (target.foot && mast.contains($(target.foot)))) showMenu(true, false);
    // A pasted code needs the original import controls. A named destination
    // can open its own row without forcing the whole section into All controls.
    if (target.tab && target.paste) fullTab = target.tab;
  }
  function locate(node) {
    if (!active || !node || !main.contains(node)) return node;
    if (node.matches('.ga-tab, .wd-tab')) {
      return all('.z-tab', header).find(b => b.zSource === node && !b.hidden) || node;
    }
    if (!board) return node;
    const target = board.locate(node);
    if (target?.getClientRects().length) return target;
    // Future controls can land outside the current index. Keep the actual
    // destination available without guessing which editor action to run.
    if (node.closest('[data-z-off]')) {
      fullTab = context.tab;
      draw();
    }
    return node;
  }
  function beforeSwitch() {
    const panel = $('#panel');
    const storage = panel || main;
    const last = positions.get(storage) || {};
    const leaving = enabled() ? 'zema' : 'original', to = leaving === 'original' ? 'zema' : 'original';
    const el = main.contains(document.activeElement) ? document.activeElement : restoreFocus;
    const target = el?.isConnected && !el.closest('.z-head, .z-rail, .z-deck') ? el : null;
    const top = target?.getBoundingClientRect().top;
    const selection = target?.selectionStart == null ? null :
      [target.selectionStart, target.selectionEnd, target.selectionDirection];
    board?.rememberScroll();
    const inner = all('[data-scroll], .st-cars, .st-opts, .wd-main, .wd-cats, .w3e-picker, .ga-tabs, .saves, .sections', main)
      .filter(x => x.scrollTop || x.scrollLeft).map(x => [x, x.scrollLeft, x.scrollTop]);
    last[leaving] = {x: scrollX, y: scrollY, inner, tabs: $('.z-tabs', header)?.scrollLeft};
    positions.set(storage, last);
    oldAnchor = target;
    switching = true;
    return () => {
      layoutStyles();
      if (enabled()) draw();
      else detach(target);
      switching = false;
      oldAnchor = null;
      const pos = last[to];
      if (pos?.tabs) $('.z-tabs', header)?.scrollTo(pos.tabs, 0);
      for (const [node, x, y] of pos?.inner || inner) if (node.isConnected) node.scrollTo(x, y);
      if (pos) window.scrollTo(pos.x, pos.y);
      else if (target?.isConnected && target.getClientRects().length && top != null) {
        const offset = target.getBoundingClientRect().top - top;
        if (Math.abs(offset) > 1) window.scrollBy(0, offset);
      } else if (deck) window.scrollTo(0, 0);
      if (target && target.getClientRects().length) {
        const focus = () => {
          if (!target.isConnected || $('dialog[open]')) return;
          target.focus({preventScroll: true});
          if (selection && target.selectionStart != null) target.setSelectionRange(...selection);
          const rect = target.getBoundingClientRect();
          if (rect.bottom < 0 || rect.top > innerHeight - 40) target.scrollIntoView({block: 'center'});
        };
        const dialog = $('#cv-dialog');
        if (dialog) dialog.addEventListener('close', focus, {once: true});
        else focus();
      }
    };
  }
  function click(event) {
    if ((!active && !outerMenu) || event.defaultPrevented) return;
    const t = event.target, b = t.closest?.('button');
    if (t.closest?.('dialog')) return;
    if (b?.matches('.z-menu, .z-close')) { showMenu(!drawer); return; }
    if (drawer && (!mast.contains(t) || b?.matches('[data-act="go"]'))) showMenu(false, false);
    const summary = active && !b && t.closest?.('#panel details.cp3-fold:not([open]) > summary');
    if (summary) requestAnimationFrame(() => {
      if (!active || !summary.isConnected || !summary.parentElement.open) return;
      const top = summary.getBoundingClientRect().top;
      const bottom = foot.getBoundingClientRect().top - 16;
      const height = Math.min(summary.parentElement.offsetHeight, bottom * .6);
      if (top + height > bottom) window.scrollBy({top: top + height - bottom, behavior: 'instant'});
    });
    if (!b || !active) return;
    if (b.matches('.z-save, .z-this')) { showSave(); return; }
    if (b.matches('.z-full')) {
      fullTab = fullTab ? '' : context.tab;
      draw();
      $('.z-full', header)?.focus({preventScroll: true});
      window.scrollTo(0, 0);
      return;
    }
    if (b.matches('[data-z-sub]')) {
      const button = b.zSource;
      if (button && main.contains(button) && button.dataset.sub === b.dataset.zSub) {
        const [access] = tabAccess(button.parentElement, [button]);
        if (access.disabled || access.hidden) return;
        button.click();
        const current = $('.z-tab[aria-pressed=true]', header);
        if (body.classList.contains('st-open')) {
          $('.st .st-icon[data-act="st-exit"], .st [data-act="st-exit"]', main)?.focus({preventScroll: true});
        } else {
          window.scrollTo(0, 0);
          current?.focus({preventScroll: true});
          current?.scrollIntoView({block: 'nearest', inline: 'nearest'});
        }
      }
    }
  }
  function keys(e) {
    if ((!active && !outerMenu) || e.defaultPrevented || e.isComposing || e.ctrlKey || e.metaKey || e.altKey ||
        isTyping(e) || $('dialog[open]') || document.fullscreenElement || body.classList.contains('st-open')) return;
    if (drawer && mast.contains(e.target) && ['ArrowDown', 'ArrowUp', 'Home', 'End'].includes(e.key)) {
      const entries = all(controls, mast).filter(el => el.tabIndex >= 0 && el.getClientRects().length && !el.closest('[inert]'));
      if (!entries.length) return;
      const i = entries.indexOf(e.target), n = entries.length;
      e.preventDefault();
      const at = e.key === 'Home' ? 0 : e.key === 'End' ? n - 1 : (i + (e.key === 'ArrowDown' ? 1 : -1) + n) % n;
      entries[at].focus({preventScroll: true});
      entries[at].scrollIntoView({block: 'nearest'});
      return;
    }
    const slot = e.target.closest?.('.saves > .save[data-act="slot"]');
    if (slot && ['ArrowDown', 'ArrowUp', 'Home', 'End'].includes(e.key)) {
      const choices = all('.save[data-act="slot"]:enabled', slot.parentElement)
        .filter(el => el.getClientRects().length && !el.closest('[inert], [aria-disabled=true]'));
      const i = choices.indexOf(slot), last = choices.length - 1;
      if (i < 0) return;
      e.preventDefault();
      const next = e.key === 'Home' ? 0 : e.key === 'End' ? last : Math.max(0, Math.min(last, i + (e.key === 'ArrowUp' ? -1 : 1)));
      choices[next].focus({preventScroll: true});
      choices[next].scrollIntoView({block: 'nearest', inline: 'nearest'});
      return;
    }
    const tile = e.target.closest?.('.z-tile'), tab = e.target.closest?.('.z-tab');
    if (tile || tab) {
      const list = tile ? deck.tiles : all('.z-tab:not([hidden]):not(:disabled)', header);
      const dir = root.dir === 'rtl' ? -1 : 1;
      if (tile && e.key === 'ArrowDown' && !e.shiftKey && !drawer) {
        e.preventDefault();
        if (!e.repeat) showSave();
        return;
      }
      const by = {ArrowLeft: -dir, ArrowRight: dir, ArrowUp: -1, ArrowDown: 1}[e.key];
      if (by || e.key === 'Home' || e.key === 'End') {
        e.preventDefault();
        const i = list.indexOf(tile || tab), n = list.length;
        const next = e.key === 'Home' ? 0 : e.key === 'End' ? n - 1 : (i + n + by) % n;
        list[next].focus({preventScroll: true});
        if (tab) list[next].scrollIntoView({block: 'nearest', inline: 'nearest'});
        return;
      }
    }
    if (e.shiftKey || e.repeat || e.target.closest?.('.wdx-shell[data-wdx-full=true], .w3e, .nw, .st, .lm3, [data-tpm-host], [data-ge3d-host], [data-gp3d-host], [data-w3d-host], [role="combobox"], [role="listbox"]')) return;
    if (e.key.toLowerCase() === 'm') { e.preventDefault(); showMenu(!drawer); }
    else if (e.key === 'Escape') {
      if (drawer) showMenu(false);
      else if (root.hasAttribute('data-z-save')) { showSave(); $('.z-save', header)?.focus(); }
      else if (header && $('#passed')?.hidden) $('.z-back', foot)?.click();
      else if (deck && scrollY > 0) backToDeck();
      else return;
      e.preventDefault();
    } else if (deck && !drawer && e.key === 'ArrowDown' && !scrollY && (e.target === body || foot.contains(e.target))) {
      e.preventDefault(); showSave();
    }
  }
  function connect(app) {
    api = app;
    document.addEventListener('pointerdown', e => {
      if (e.target.closest?.('#cv-pill')) restoreFocus = main.contains(document.activeElement) ? document.activeElement : null;
      if (!active) return;
      const tile = e.target.closest?.('.z-tile');
      touchStart = tile && e.pointerType === 'touch' ? tile.dataset.zKey : '';
    }, true);
    document.addEventListener('close', e => {
      if (e.target.id === 'cv-dialog') restoreFocus = null;
    }, true);
    document.addEventListener('click', e => {
      if (!active || !touchStart) return;
      const tile = e.target.closest?.('.z-tile'), key = touchStart;
      touchStart = '';
      if (tile && tile.dataset.zKey === key && e.detail) {
        if (key !== chosen) {
          e.preventDefault(); e.stopImmediatePropagation();
          switchPanel(key);
          showSelection(tile);
        }
      }
    }, true);
    main.addEventListener('pointermove', e => {
      if (!deck || e.pointerType === 'touch' || e.buttons || root.hasAttribute('data-z-stack')) return;
      const tile = e.target.closest?.('.z-tile');
      if (tile && tile.dataset.zKey !== chosen) switchPanel(tile.dataset.zKey);
    }, {passive: true});
    document.addEventListener('focusout', e => {
      // The phone's character switch disappears when both columns fit.
      const tab = e.target;
      if (!active || e.relatedTarget || tab.dataset?.act !== 'pp3-who' || !tab.isConnected || tab.getClientRects().length) return;
      const heading = document.getElementById(tab.getAttribute('aria-controls') + '-h');
      if (!heading?.getClientRects().length) return;
      heading.tabIndex = -1;
      heading.addEventListener('blur', () => heading.removeAttribute('tabindex'), {once: true});
      heading.focus({preventScroll: true});
      heading.scrollIntoView({block: 'nearest'});
    });
    document.addEventListener('focusin', e => {
      if (!active && !outerMenu) return;
      // Adding the first outfit mounts the unsaved-changes bar below the
      // list. Check the replacement button after the bar has been laid out.
      const target = e.target;
      if (target.matches('.of-srow [data-act="of-unpick"], .of-srow [data-act="of-sadd"]')) {
        requestAnimationFrame(() => {
          if (document.activeElement !== target) return;
          const box = target.getBoundingClientRect();
          if (!target.contains(document.elementFromPoint(box.left + box.width / 2, box.bottom - 2))) {
            target.scrollIntoView({block: 'center', inline: 'nearest'});
          }
        });
      }
      const tile = e.target.closest?.('.z-tile');
      if (tile && !touchStart) {
        switchPanel(tile.dataset.zKey);
        showSelection();
      }
      if (drawer && !mast.contains(e.target) && !e.target.closest?.('dialog, .z-menu')) showMenu(false, false);
    });
    document.addEventListener('click', click);
    window.addEventListener('keydown', keys);
    window.addEventListener('resize', adapt, {passive: true});
    new MutationObserver(adapt).observe(root, {attributes: true, attributeFilter: ['data-text-size']});
    new MutationObserver(() => {
      if (!enabled()) return;
      if (active && !deck?.isConnected && !header?.isConnected) draw();
    }).observe(main, {childList: true});
    new MutationObserver(() => {
      if (active) draw();
    }).observe(root, {attributes: true, attributeFilter: ['lang']});
  }
  // When staging a change replaces the original action with its inverse,
  // follow the *same* item. Never dispatch a click or focus another record.
  function focusReplacement(previous) {
    if (!enabled() || document.activeElement !== body) return;
    const {act, feature, value, cat, id, gun, group, nl, line} = previous.dataset;
    const attr = (name, v) => v == null ? '' : `[data-${name}="${CSS.escape(v)}"]`;
    const pair = {
      'ic-add': 'ic-unpick', 'ic-unpick': 'ic-add',
      'ga-up-all': 'ga-up-clear', 'ga-up-clear': 'ga-up-all',
      'ga-up-car-all': 'ga-up-car-clear', 'ga-up-car-clear': 'ga-up-car-all',
      'act-line': 'act-line-undo', 'act-line-undo': 'act-line',
      'comp-line': 'comp-line-undo', 'comp-line-undo': 'comp-line',
      'coll-add': 'coll-undo', 'coll-undo': 'coll-add',
      'coll-repair': 'coll-repair-undo', 'coll-repair-undo': 'coll-repair',
      'coll-sets': 'coll-sets-undo', 'coll-sets-undo': 'coll-sets',
      'stats-max': 'stats-max-undo', 'stats-max-undo': 'stats-max',
      'awards-add': 'awards-undo', 'awards-undo': 'awards-add',
      'stunts': 'stunts-undo', 'stunts-undo': 'stunts',
      'line-again': 'line-pick', 'line-pick': 'line-again',
      'pick-none': 'pick-all', 'ot-none': 'ot-all', 'gc-none': 'gc-all',
      'mc-drop': 'mc-undrop', 'mc-undrop': 'mc-drop'
    }[act];
    let selector;
    if (pair) {
      selector = attr('act', pair) + attr('feature', feature) + attr('value', value) +
        attr('group', group) + attr('line', line) + attr('id', id);
      if (act.startsWith('ga-up-car-')) selector += attr('key', previous.dataset.key);
    } else if (act === 'ga-remove') {
      const spot = previous.closest('[id^="ga-s-"]');
      const free = spot && document.getElementById(spot.id)?.querySelector('[data-act="ga-here"]');
      selector = free?.getClientRects().length ? free : '[data-ga-q], #z-ga-tab-mine';
    } else if (act === 'comp-add') {
      selector = '[data-act="comp-undo"]' + attr('feature', value && value !== 'all' ? feature + ':' + value : feature);
    } else if (act === 'comp-undo') {
      const [kind, part] = feature.split(':');
      selector = '[data-act="comp-add"]' + attr('feature', kind) + attr('value', part);
    } else if (act === 'cp3-cat') selector = '[data-act="cp3-cat"]' + attr('cat', cat);
    else if (act === 'gg-more') {
      // A page can end midway through a kit. Land on the first new row
      // itself so another Enter cannot reset the gun or remove a part.
      const rows = '.gg-kit > .gg-row, .gg-part';
      const count = all(rows, previous.closest('.gg-gun')).length;
      const reset = $('[data-act="gg-reset"]' + attr('gun', gun) + attr('who', previous.dataset.who), main);
      selector = all(rows, reset?.closest('.gg-gun') || null)[count];
      if (selector) {
        selector.tabIndex = -1;
        selector.addEventListener('blur', () => selector.removeAttribute('tabindex'), {once: true});
      }
    } else if (act === 'nl-more') {
      const list = previous.closest('.nl-sec')?.querySelector('.nl-cols');
      selector = $(`.nl-cols input[data-nl="${CSS.escape(nl)}"]`, main)?.closest('.nl-cols')
        ?.children[list?.childElementCount]?.querySelector('input:enabled');
    } else if (act === 'mc-add' && previous.closest('.mc-ntats')) {
      const fold = $('.mc-ntats', main);
      if (fold) fold.open = true;
      selector = '.mc-ntats [data-act="mc-add"]' + attr('id', id);
    } else selector = {
      'st-undo': '.st-ur [data-act="st-redo"]:enabled',
      'st-redo': '.st-ur [data-act="st-undo"]:enabled',
      'ic-editor': '#z-wd-tab-editor',
      'ga-owner-reset': attr('ga-owner', previous.dataset.key),
      'ga-drive-reset': attr('ga-drive', previous.dataset.key),
      'ga-standout-add': '#ga-standout-query',
      'wd-none': '.wd-tools [data-act="wd-all"]:enabled, [data-wd-q]',
      'wd-tt-all': '[data-act="wd-tt-off"]',
      'gg3-who': '[data-wd-q]',
      'gg3-editor': '[data-w3e="q"], [data-act="w3e-sheet"], #z-wd-tab-editor',
      'oe-from-current': '.w3e-slot.is-on',
      'oe-goto': '.w3e-slot.is-on',
      'oe-allow-goto': '.w3e-slot.is-on',
      'oe-allow-on': '.w3e-slot.is-on',
      'oe-undo': '.w3e-adv > summary',
      'oe-clear': '[data-act="oe-restore"]',
      'oe-restore': '.w3e-adv > summary',
      'oe-complete': '.w3e-adv > summary',
      'mc-unadd': '[data-mc-q]', 'mc-clear': '.mc-npc > summary',
      'stunt-tick-again': '[data-act="stunt-tick"]' + attr('group', group),
      'trophy-set-all': '[data-act="trophy-set"]'
    }[act];
    if (!selector) return;
    const target = typeof selector === 'string' ? all(selector, main).find(el =>
      !el.matches(':disabled') && el.getClientRects().length) : selector;
    target?.focus({preventScroll: true});
    // The first wardrobe pick mounts the draft bar after the list redraw.
    // Wait for its scroll padding before bringing Undo into view.
    if (act === 'ic-add' && target) {
      queueMicrotask(() => {
        if (document.activeElement === target) target.scrollIntoView({block: 'nearest', inline: 'nearest'});
      });
    } else target?.scrollIntoView({block: 'nearest', inline: 'nearest'});
  }
  window.SGZema = {connect, draw, refresh, navigated, beforeSwitch, reveal, locate, focusReplacement, show: node => board?.reveal(node),
    modelsChanged: () => board?.modelsChanged(), presentationFold: e => foldState.has(e)};
})();

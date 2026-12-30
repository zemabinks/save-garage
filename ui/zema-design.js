// Save Garage fork · Zema Design. GPL v3 with the additional terms in NOTICE.
// Presentation only. The editor owns the save, draft, readers, original controls and actions.
(() => {
  'use strict';
  const root = document.documentElement, body = document.body;
  const $ = (selector, parent = document) => parent?.querySelector(selector);
  const all = (selector, parent = document) => Array.from(parent?.querySelectorAll(selector) || []);
  const main = $('#main'), mast = $('#mast');
  const enabled = () => root.dataset.design === 'zema';
  // The classic editor rebuilds its controls after each change. A replacement
  // can receive focus while the save bar and Add clothes drawer are moving.
  const classicField = field => field.matches('#panel :is([data-act="oe-undo"], [data-act="oe-takeoff"], [data-act="oe-keepon"], [data-act="osh-open"], #osh-code, .w3e-save-txt, [data-wdx-preview])')
    && !field.closest('.w3e-picker.is-open');
  function showClassicField(field) {
    if (document.activeElement !== field || !foot?.isConnected || !enabled()) return;
    const handle = $('.w3e-picker:not(.is-open) .w3e-sheetb', main);
    const edge = Math.min(innerHeight, foot.getBoundingClientRect().top,
      handle?.offsetHeight ? handle.getBoundingClientRect().top : innerHeight) - 8;
    const box = field.getBoundingClientRect();
    if (box.height && edge > 8 && (box.top < 8 || box.bottom > edge)) {
      window.scrollBy({top: box.top - Math.max(8, (edge - box.height) / 2), behavior: 'instant'});
    }
  }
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
    ['map', 'Map', ['teleport', 'builder'], 'Teleport', 'Map builder'],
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
  // Animate a change of destination, never a redraw of the same draft,
  // a filter result or the arrival of model data. The real controls are
  // present and operable before the first frame. No navigation waits.
  const reduceMotion = matchMedia('(prefers-reduced-motion: reduce)');
  const arrivals = new Map();
  let destination;
  function stopMotion() {
    for (const effect of arrivals.values()) effect.cancel();
    arrivals.clear();
  }
  reduceMotion.addEventListener('change', stopMotion);
  function arrive(node, x, y = 0, duration = 165) {
    if (!node?.animate || reduceMotion.matches || switching || document.hidden) return;
    arrivals.get(node)?.cancel();
    const dx = root.dir === 'rtl' ? -x : x;
    const effect = node.animate([{translate: dx + 'px ' + y + 'px', opacity: .58}, {translate: '0px 0px', opacity: 1}],
      {duration, easing: 'cubic-bezier(.16,.76,.26,1)', id: 'z-arrive'});
    arrivals.set(node, effect);
    effect.oncancel = effect.onfinish = () => {
      if (arrivals.get(node) === effect) arrivals.delete(node);
    };
  }
  function entered(c, panel) {
    const tab = $('.z-tab[aria-pressed=true]', header);
    const index = tab ? Array.prototype.indexOf.call(tab.parentElement.children, tab) : -1;
    const key = [c.tab, tab?.dataset.zSub, fullTab, !!c.studio].join('/');
    const prior = destination;
    destination = {key, index, section: c.tab};
    if (key === prior?.key) return;
    stopMotion();
    if (deck) { arrive(deck, -10); return; }
    const step = (index >= 0 && prior?.index > index) ? -1 : 1;
    arrive($('.z-heading', header), 13 * step);
    if (prior?.section !== c.tab) arrive($('.z-rail', main), -10);
    // A translated ancestor would reposition fixed overlays and sticky
    // tools. Move only the incoming section's heading or selected label.
    const catalogue = $('#ga-stage > :is(.ga-add, .gp, .ga-eds) > .section-head > h3', panel);
    arrive(catalogue || $('.ga3-lead-t, .wd3-lead, .pp3-jump, .cp3-hero, .section-head > h3', panel), 0, 7);
  }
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
  function setMedium(em = .16 * (Number(root.dataset.textSize) || 100)) {
    // At 1024px the outfit editor swaps its drawer for a permanent sidebar.
    // Its two rails and centre preview need 62rem, including gutters.
    const studio = root.dataset.zOutfit === 'studio' && innerWidth >= 1024;
    const medium = innerWidth / em < (studio ? 62 : 67);
    if (medium !== root.hasAttribute('data-z-medium')) {
      root.toggleAttribute('data-z-medium', medium);
      board?.resizePhoto();
      // The sticky list becomes an inline strip when the window narrows.
      // Keep the focused link on screen through the change of layout.
      const link = document.activeElement;
      if (link?.matches('.z-closet-index a')) requestAnimationFrame(() => {
        if (link === document.activeElement) link.scrollIntoView({block: 'nearest', behavior: 'instant'});
      });
    }
    header?.placeStandouts?.();
  }
  function adapt() {
    if (!active && !stage) return;
    const em = .16 * (Number(root.dataset.textSize) || 100);
    const w = innerWidth / em, h = innerHeight / em;
    setMedium(em);
    root.toggleAttribute('data-z-small', w < 50);
    root.toggleAttribute('data-z-tiny', w < 32 || h < 28);
    root.toggleAttribute('data-z-narrow', w < 20);
    root.toggleAttribute('data-z-stack', w < 50 || h < 28 || innerHeight > innerWidth * .97);
    turntable?.adapt();
    showSelection();
    if (header) requestAnimationFrame(() => {
      if (!active) return;
      api.fitPending();
      revealPageTab();
    });
    if (body.classList.contains('st-open')) revealStudioTab();
  }
  // Reveal the selected tab horizontally without disturbing the editor.
  // At large text sizes a late warning can also push the focused tab
  // beneath the footer. Only move down while focus is still on that tab.
  function revealPageTab() {
    if (!header?.isConnected) return;
    const rail = $('.z-tabs', header);
    if (!rail) return;
    const focused = $('.z-tab:focus', rail);
    if (rail.scrollWidth > rail.clientWidth) {
      const tab = focused || $('.z-tab[aria-pressed=true]:not([hidden])', rail);
      if (tab) revealInRail(rail, tab);
    }
    if (!focused || !foot?.offsetHeight) return;
    const box = focused.getBoundingClientRect();
    // Leave room for the first option too, even when the heading alone
    // takes up an entire screen at 200% text.
    const edge = Math.min(innerHeight, foot.getBoundingClientRect().top);
    const need = box.bottom + Math.min(box.height * 2.5, edge * .45) - edge;
    if (need > 0 && box.top > 6) window.scrollBy({top: Math.min(need, box.top - 6), behavior: 'instant'});
  }
  // A parts search can change the selected category without focusing its tab.
  function refreshStudio() {
    // Give the category filter its own name below the global search.
    // Paint and glass already describe the accepted formats.
    const local = $('.st-panel input[data-st-q]', main);
    if (local && local.placeholder === tr('Search parts…')) {
      local.placeholder = tr('Search this category');
      local.setAttribute('aria-label', local.placeholder);
    }
    revealStudioTab();
  }
  // Keep the label visible after a resize or redraw without moving focus.
  function revealStudioTab() {
    const rail = $('.st .st-rail', main);
    if (!rail || !rail.clientWidth) return;
    const track = $('.z-st-track', rail);
    if (track) {
      // Measure against the whole strip, including the space the arrows
      // will give back. Resizing must not make the arrows flicker.
      const style = getComputedStyle(rail);
      const full = rail.clientWidth - parseFloat(style.paddingLeft) - parseFloat(style.paddingRight);
      const row = style.display === 'flex' && style.flexDirection === 'row' && style.flexWrap === 'nowrap';
      const over = track.clientWidth ? track.scrollWidth > Math.ceil(full) : rail.scrollWidth > rail.clientWidth + 1;
      // The editor compares the rail to fresh markup before retaining a
      // focused search field. Keep measured layout on its parent.
      rail.parentElement.toggleAttribute('data-z-paged', row && over);
    }
    const scroller = track?.clientWidth ? track : rail;
    const tab = $('.st-rail-b:focus', rail) || $('.st-rail-b.is-on', rail);
    if (tab && scroller.scrollWidth > scroller.clientWidth) revealInRail(scroller, tab);
  }
  // Capture the route before the shop replaces the menu. A model arriving,
  // pressing the active tab again or picking a part must not replay it.
  // Only type moves. The model, focus ring and hit targets stay anchored.
  let shopFrame = 0;
  function shopTransition(button) {
    const bench = button.matches('.mm-tab');
    const tabs = button.closest('.st-rail, .mm-tabs');
    const back = button.matches('.st-back');
    let direction = back ? -1 : 1;
    if (tabs) {
      const current = $('.is-on', tabs);
      if (button === current) return;
      if (current && (button.compareDocumentPosition(current) & Node.DOCUMENT_POSITION_FOLLOWING)) direction = -1;
    }
    if (shopFrame) cancelAnimationFrame(shopFrame);
    shopFrame = requestAnimationFrame(() => {
      shopFrame = 0;
      if (!enabled() || reduceMotion.matches) return;
      const panel = $(bench ? '.mm-shop' : '.st-panel', main);
      if (!panel) return;
      if (tabs) {
        const selected = $(bench ? '.mm-tab.is-on' : '.st-rail-b.is-on', panel);
        const key = bench ? 'tab' : 'cat';
        if (!selected || selected.dataset[key] !== button.dataset[key]) return;
        arrive($(bench ? 'span:not([aria-hidden])' : '.st-rail-t', selected), 6 * direction, 0, 115);
        if (bench) {
          arrive($('.mm-pane h5, .mm-pane .ge-fine', panel), 10 * direction, 0, 145);
          return;
        }
      } else if (button.isConnected || (!back && !$('.st-ph .st-back', panel))) return;
      const heading = tabs && $('.z-st-heading', panel);
      const target = (heading?.offsetWidth && heading) ||
        $('.st-ph h3, .st-row:focus .st-row-n', panel) ||
        $('.st-list .st-gh, .st-row-n, .st-list .st-note', panel);
      arrive(target, 12 * direction, 0, 150);
    });
  }
  function revealInRail(rail, tab) {
    const box = rail.getBoundingClientRect(), item = tab.getBoundingClientRect();
    if (item.left < box.left) rail.scrollLeft += Math.floor(item.left - box.left) - 3;
    else if (item.right > box.right) rail.scrollLeft += Math.ceil(item.right - box.right) + 3;
  }
  // A parts refresh may arrive while a preset is being typed or checked.
  // Reuse just the fields for this vehicle. Leaving Presets drops the draft.
  function keepPresetFields(old, next) {
    if (!enabled()) return;
    for (const row of all('[data-st-preset-car]', next)) {
      const field = $('input', row);
      const current = $(field.hasAttribute('data-st-pre-in') ? '[data-st-pre-in]' : '[data-st-pre-name]', old);
      if (current?.parentElement.dataset.stPresetCar !== row.dataset.stPresetCar) continue;
      const result = $('.z-preset-result', current.parentElement);
      if (result) row.append(result);
      field.replaceWith(current);
    }
  }
  function clearPresetFeedback({target}) {
    $('.z-preset-result', target.parentElement)?.remove();
    target.removeAttribute('aria-invalid');
    target.removeAttribute('aria-describedby');
  }
  function presetFeedback(button) {
    if (!enabled()) return;
    const row = button.closest('[data-st-preset-car]');
    if (!row) return;
    const field = $('input', row), value = field.value;
    clearPresetFeedback({target: field});
    const result = make('p', 'z-preset-result', tr('Loading…'));
    result.id = 'z-' + button.dataset.act;
    result.setAttribute('role', 'status');
    field.setAttribute('aria-describedby', result.id);
    row.append(result);
    field.addEventListener('input', clearPresetFeedback, {once: true});
    const reveal = () => {
      const form = field.parentElement;
      if (result.isConnected && form.contains(document.activeElement)) {
        form.scrollIntoView({block: 'nearest', inline: 'nearest'});
      }
    };
    // A redraw restores the old list offset. Reveal the message after
    // that, but never scroll back once the user has left this field.
    requestAnimationFrame(reveal);
    return (message, kind) => {
      if (!result.isConnected || !enabled() || field.value !== value) return false;
      if (kind === 'success') field.value = '';
      else {
        if (kind === 'invalid') field.setAttribute('aria-invalid', 'true');
        result.setAttribute('role', 'alert');
      }
      text(result, message);
      requestAnimationFrame(reveal);
      return true;
    };
  }
  // Keep the native modal open while Studio replaces a folder listing or
  // polls an import. The existing controls and all their actions stay in main.
  function studioImport(container, markup) {
    if (!enabled()) return false;
    const box = $('.st-imp-box', container);
    if (!box || (box.open && !markup)) return false;
    const modal = box.open ? box : make('dialog', box.className);
    const previous = $('[data-st-imp-path]', box);
    const keepPath = previous && previous === document.activeElement && previous.value !== previous.defaultValue && !previous.submitted;
    let content = box;
    if (markup) {
      const template = document.createElement('template');
      template.innerHTML = markup;
      content = template.content.firstElementChild;
    }
    modal.setAttribute('aria-label', content.getAttribute('aria-label'));
    modal.replaceChildren(...content.childNodes);
    const path = $('[data-st-imp-path]', modal);
    if (path) {
      path.setAttribute('aria-label', path.placeholder);
      if (keepPath) {
        path.value = previous.value;
        path.setSelectionRange(previous.selectionStart, previous.selectionEnd);
      }
    }
    const target = path || $('.st-done, .st-imp-f button', modal) || modal;
    if (!modal.open) {
      // Escape is handled by Studio. An import already in progress stays open.
      modal.addEventListener('cancel', e => e.preventDefault());
      modal.addEventListener('keydown', e => {
        if (e.key === 'Enter' && e.target.matches('[data-st-imp-path]')) e.target.submitted = true;
        if (e.key !== 'Tab') return;
        const stops = all('button:enabled, input:enabled', modal).filter(el => el.getClientRects().length);
        const first = stops[0], last = stops.at(-1);
        if (!first || e.target === modal || e.target === (e.shiftKey ? first : last)) {
          e.preventDefault();
          (e.shiftKey ? last : first)?.focus();
        }
      });
      box.replaceWith(modal);
      target.autofocus = true;
      modal.showModal();
    } else target.focus();
    return true;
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
  // The file shortcuts share a fixed row with navigation. At large text
  // sizes keep their full accessible names alongside the shorter captions.
  function fileShortcut(label, short, cls) {
    const b = action(tr(label), cls);
    b.setAttribute('aria-label', tr(label));
    b.title = tr(label);
    b.append(make('span', 'z-short-label', tr(short)));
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
  function crewSummary(c) {
    const tile = $('#z-home-crew', deck);
    if (!tile) return;
    const skills = [['muscle', tr('Strength')], ['cardio', tr('Cardio')], ['focus', tr('Focus')]];
    const people = [];
    for (const x of c.levels || []) {
      const scores = skills.map(([key]) => {
        const saved = x.levels?.[key], value = c.changedLevels?.[x.key]?.[key] ?? saved?.value;
        return Number.isFinite(value) && Number.isFinite(saved?.max) ? (value + 1) + '/' + (Math.max(saved.value, saved.max) + 1) : '';
      });
      if (scores.every(Boolean)) people.push({name: x.key === 'lucia' ? 'Lucia' : 'Jason', scores});
    }
    let grid = $('.z-levels', tile);
    if (!people.length) {
      if (grid) {
        grid.remove();
        tile.removeAttribute('aria-label');
        describe('crew', tr('Lucia and Jason'), tr('Body sliders'));
      }
      return;
    }
    // Keep the compact summary on a stacked menu. A spoken score always
    // includes the character and skill, independent of the visual layout.
    const label = [tr('Crew'), ...people.map(p => p.name + ' · ' +
      skills.map(([, skill], i) => skill + ' ' + p.scores[i]).join(', '))].join('. ');
    if (tile.getAttribute('aria-label') === label) return;
    tile.setAttribute('aria-label', label);
    const lines = people.map(p => p.name + '  ' + p.scores.join(' · '));
    describe('crew', lines[0], lines[1] || tr('Strength, cardio and focus'));
    if (!grid) {
      grid = make('span', 'z-levels');
      grid.setAttribute('aria-hidden', 'true');
      $('.z-expanded', tile).append(grid);
    }
    grid.replaceChildren(make('span'), ...skills.map(([, skill]) => make('span', '', skill)));
    for (const p of people) grid.append(make('b', '', p.name), ...p.scores.map(score => make('bdi', '', score)));
  }
  function populateHome(c) {
    if (!deck) return;
    if (Number.isFinite(c.bank) || Number.isFinite(c.savings))
      describe('money', tr('Bank') + ' ' + cash(c.bank), tr('Family Savings') + ' ' + cash(c.savings));
    if (c.progress != null) describe('progress', tr(`${amounts.format(c.progress)}% complete`), [tr('Missions'), tr('Trophies'), tr('Stats')].join(' · '));
    if (c.ammo != null) describe('guns', tr('Ammo') + ' · ' + c.ammo, c.weapons == null ? tr('Add guns') : tr('Weapons carried') + ' · ' + c.weapons);
    crewSummary(c);
    const pieces = n => tr(n === 1 ? '1 piece' : `${amounts.format(n)} pieces`);
    if (c.items?.lucia?.items != null) describe('closet', 'Lucia · ' + pieces(c.items.lucia.items),
      c.items.jason?.items == null ? tr('Saved outfits') : 'Jason · ' + pieces(c.items.jason.items));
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
    const count = make('span', 'z-page-count'), close = action(tr('Go back'), 'z-cancel', 'Esc');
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
      text($('.z-this span', foot), tr(away ? 'Go back' : 'This save'));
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
      const face = make('span', 'z-face');
      face.append(artwork, label, expanded);
      tile.append(face);
      track.append(tile);
      return tile;
    });
    deck.append(brand, track);
    main.prepend(deck);
    saveHeading();
    switchPanel(chosen);
    populateHome(c);
  }

  // Only surface routes that exist for the current console. The Download
  // shortcut navigates to the step, never to its transfer button.
  // PS5 uses aria-disabled so a blocked step can explain why. Xbox uses disabled.
  const downloadStep = () => $('#route .step:is([data-view="download"],[data-xbox-go="download"]):not(:disabled):not([aria-disabled="true"])', mast);
  function saveShortcuts() {
    const route = downloadStep();
    const picker = $('details[data-keep="otherSave"]', main);
    const close = $('.edit-local [data-act="local-close"]', main);
    const download = $('.z-download', foot);
    download.hidden = !route;
    $('.z-other-save', foot).hidden = !picker;
    $('.z-close-file', foot).hidden = !close || close.disabled || !!window.SG_EDITOR_EXAMPLE;
  }

  function buildFrame() {
    stage = make('div', 'z-stage');
    stage.setAttribute('aria-hidden', 'true');
    stage.innerHTML = '<div class="z-backdrop"></div><div class="z-vehicle"></div><div class="z-call"><strong></strong><span></span></div>';
    foot = make('nav', 'z-foot');
    foot.setAttribute('aria-label', tr('Shortcuts'));
    const info = make('div', 'z-info');
    info.append(make('b', 'z-position'), make('span', 'z-caption'));
    const back = changePage(action('Go back', 'z-back', 'Esc'), 'overview');
    const find = action('Find', 'z-find', '/');
    find.dataset.act = 'find-open';
    const menu = action('Menu', 'z-menu', 'M');
    menu.setAttribute('aria-controls', 'mast');
    menu.setAttribute('aria-expanded', 'false');
    foot.append(info, action('This save', 'z-this', '↓'), back,
      action(tr('Download'), 'z-download'), fileShortcut('Open another save', 'Open', 'z-other-save'),
      fileShortcut('Close the file', 'Close', 'z-close-file'), find, menu);
    body.append(stage, foot);
    adapt();
    const close = action('Close', 'z-close', 'Esc');
    mast.prepend(close);
    if (window.ResizeObserver) {
      pendingSize = new ResizeObserver(() => {
        // The app already measures the draft in --bar-h. Adjusting its
        // maximum height during this delivery can resize an observed sibling
        // before WebKit has delivered that sibling's notification.
        if (!footerFrame) {
          footerFrame = requestAnimationFrame(() => {
            footerFrame = 0;
            const value = foot.offsetHeight + 'px';
            if (root.style.getPropertyValue('--z-footer') !== value) root.style.setProperty('--z-footer', value);
            // The first edit can raise the pending bar across its new Undo button
            // or a field. Reapply the page's scroll padding once the bar has a size.
            const field = document.activeElement;
            if (field && classicField(field)) {
              showClassicField(field);
            } else if (field?.matches('#panel :is(input, select, textarea, [role="textbox"], button)')) {
              const box = field.getBoundingClientRect();
              // Keep the first newly picked piece visible beside Random glitch.
              const pick = field.closest('.mc > .mm-oncar')?.querySelector('.mm-chip');
              const edge = foot.getBoundingClientRect().top - 6;
              if (pick && box.top > 6 && box.bottom <= edge && pick.getBoundingClientRect().bottom > edge) {
                window.scrollBy({top: Math.min(box.top - 6, pick.getBoundingClientRect().bottom - edge), behavior: 'instant'});
              } else if (box.height && box.top >= 0 && box.bottom > edge) {
                field.scrollIntoView({block: 'nearest', inline: 'nearest', behavior: 'instant'});
              }
            }
            // The category list shrinks independently. Keep its active row in view
            // without moving the editor, keyboard focus or the user's page scroll.
            const active = $('#main > .z-rail .z-pick[aria-pressed=true]');
            if (active?.offsetHeight) {
              const rail = active.closest('.z-rail');
              const bounds = rail.getBoundingClientRect(), row = active.getBoundingClientRect();
              if (row.top < bounds.top) rail.scrollTop += Math.floor(row.top - bounds.top);
              else if (row.bottom > bounds.bottom) rail.scrollTop += Math.ceil(row.bottom - bounds.bottom);
            }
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
    // Keep the two-column layout local. A live #main:has(...) > * rule
    // invalidated every descendant on unrelated menu and preview updates.
    main.toggleAttribute('data-z-columns', show && !!main.querySelector(
      ':scope > .st3-head + .st3-body, :scope > .dc-head + .dc-body, :scope > .title-card + .credits'));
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
    // Only the full-screen wardrobe conceals the underlying page. Do not
    // make every descendant of main depend on a change to the tab strip.
    const full = strip?.isConnected && main.querySelector('.wdx-shell[data-wdx-full="true"]');
    const probe = full || (strip?.isConnected && strip.querySelector('[data-z-mirrored]'));
    if (full) main.setAttribute('data-z-reading', '');
    if (probe) strip.setAttribute('data-z-reading', '');
    try {
      return items.map(item => ({hidden: concealed(item),
        disabled: item.matches(':disabled') || !!item.closest('[aria-disabled="true"]')}));
    } finally {
      if (probe) strip.removeAttribute('data-z-reading');
      if (full) main.removeAttribute('data-z-reading');
    }
  }
  function headerFor(c, panel, group, openGuide) {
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
        const name = {world: 'Lucia and Jason', body: 'Body shape', npcswap: 'Play as', completion: '100%', ammo: 'Weapons and ammo'}[tab] || section(tab);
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
    text(h, c.tab === 'ammo' ? 'Weapons and ammo' : c.tab === 'npcswap' ? 'Play as' : title);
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
    // Jump to the live search, keeping the instructions and safety notes available above it.
    const search = !c.studio && (c.tab === 'garage' ? $('#ga-stage :is(#ga-q, #ga-standout-query)', panel)
      : c.tab === 'wardrobe' ? $('#wd-stage :is(#of-q, #of-sq)', panel) : null);
    if (search) {
      const vehicle = c.tab === 'garage', id = search.id;
      const label = vehicle ? (id === 'ga-q' ? 'Search vehicles' : 'Search standout vehicles')
        : id === 'of-sq' ? 'Search story outfits' : 'Search outfits';
      const jump = action(tr(label),
        vehicle ? 'z-vehicle-search' : 'z-outfit-search');
      jump.setAttribute('aria-controls', id);
      jump.addEventListener('click', () => {
        const field = $('#' + id, panel);
        if (!field) return;
        field.focus({preventScroll: true});
        const nav = id === 'ga-standout-query' && $('.ga-standouts > .z-standout-nav:has(.z-standout-go:not([hidden])):not([open])', panel);
        (nav || field.closest('.finder, .of-tools') || field).scrollIntoView({block: 'start', behavior: 'instant'});
      });
      tools.append(jump);
    }
    // Keep the preview switch and risk notices available, with a direct route to the live slot strip.
    if (c.tab === 'wardrobe' && $('#wd-stage .w3e-slots', panel)) {
      const jump = action(tr('Pick an outfit slot'), 'z-outfit-slots');
      jump.id = 'z-outfit-slots';
      jump.addEventListener('click', () => {
        const current = $('#wd-stage .w3e-slot[aria-pressed=true]', panel);
        if (!current) return;
        current.focus({preventScroll: true});
        current.closest('.w3e-head')?.scrollIntoView({block: 'start', behavior: 'instant'});
        current.scrollIntoView({block: 'nearest', inline: 'nearest', behavior: 'instant'});
      });
      tools.append(jump);
    }
    // The emergency catalogue follows a full viewer and a long compatibility
    // guide. Jump to the live controls without starting a download or changing
    // the selected car. The viewer can be replaced while its model loads.
    if (c.tab === 'garage' && !c.studio && $('#ga-stage .gp .gp-groups', panel)) {
      head.dataset.zPolice = '';
      const pick = action(tr('Pick a look'), 'z-police-pick');
      pick.addEventListener('click', () => {
        const group = $('.gp-groups [aria-pressed=true]', panel);
        group?.focus({preventScroll: true});
        group?.scrollIntoView({block: 'start', behavior: 'instant'});
      });
      tools.append(pick);
      if ($('#gp-editor', panel)) {
        const preview = action(tr('3D preview'), 'z-police-preview');
        preview.setAttribute('aria-controls', 'gp-editor');
        preview.addEventListener('click', () => {
          const editor = $('#gp-editor', panel);
          const control = $('[data-act="ga-pol-load"]:enabled', editor) ||
            $('.gp-poster .note', editor) || $('[data-gp3d-host]', editor);
          if (control?.matches('.note')) control.tabIndex = -1;
          control?.focus({preventScroll: true});
          editor?.scrollIntoView({block: 'start', behavior: 'instant'});
          control?.scrollIntoView({block: 'nearest', behavior: 'instant'});
        });
        tools.append(preview);
      }
    }
    // Keep limits, the Experimental warning and the destination controls
    // outside the guide, including on narrow screens.
    if (c.tab === 'garage' && !c.studio && $('#ga-stage > .ga3-lead .ga3-steps', panel)) {
      const guide = action(tr('How it works'), 'z-guide');
      const owner = $('#ga-stage', panel).getAttribute('aria-labelledby');
      const expanded = !!owner && openGuide === owner;
      if (owner) head.dataset.zGuideFor = owner;
      guide.setAttribute('aria-expanded', String(expanded));
      head.dataset.zGuide = expanded ? 'open' : 'closed';
      guide.addEventListener('click', () => {
        const open = head.dataset.zGuide !== 'open';
        head.dataset.zGuide = open ? 'open' : 'closed';
        guide.setAttribute('aria-expanded', String(open));
        if (open) arrive($('#ga-stage > .ga3-lead', panel), 0, -5, 135);
      });
      tools.append(guide);
    }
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
    const space = $(':scope > .wd3-foot', panel);
    if (space) groups.push(space);
    sectionIndex(groups, panel, panel.firstChild, 'closet', $('#z-section-title')?.textContent || tr('Wardrobe and gear'));
    // A section link can land well below the safety switch. Take the
    // reader to the setting and its warning without changing the setting.
    const experimental = $('input[data-wd-exp]:not(:checked)', panel);
    if (part !== 'wd-tab-barber' || !experimental) return;
    const links = [];
    for (const section of all('.bb-sec', stage)) {
      const heading = $('.section-head', section);
      if (!heading || !$('input.sg-radio:disabled', section) || $('input.sg-radio:enabled', section)) continue;
      const link = action(tr('Experimental options'), 'link z-salon-options');
      link.setAttribute('aria-describedby', 'wd-exp-help');
      link.addEventListener('click', () => {
        experimental.focus({preventScroll: true});
        experimental.closest('.wd-exp-top')?.scrollIntoView({block: 'center', behavior: 'instant'});
      });
      heading.append(link);
      links.push(link);
    }
    const removeIndex = header.clearIndex;
    header.clearIndex = () => {
      removeIndex?.();
      for (const link of links) link.remove();
    };
  }

  // Rows above a distant destination can receive their final height only
  // after scrolling. Hold the heading in place during this first layout.
  function anchorJump(target, above) {
    if (!above || !window.ResizeObserver) return;
    const anchor = new ResizeObserver(() => {
      if (document.activeElement === target) target.scrollIntoView({block:'start', behavior:'instant'});
    });
    anchor.observe(above);
    setTimeout(() => anchor.disconnect(), 200);
  }

  // One set of shortcuts for a catalogue that can span hundreds of screens.
  // Keep the search, parking choices and explanations in their native order.
  function standoutNav(stage) {
    const section = $('#ga-standouts', stage), search = $('#ga-standout-query', section);
    const tools = $('.so-tools', section);
    if (!search || !tools) return;
    // Keep the full accessible name and next to it a prompt that also
    // fits between the magnifier and Clear at large text sizes.
    const placeholder = search.placeholder;
    search.placeholder = tr('Search');
    const list = $('#so-why-note .ga3-problem-why', section);
    const why = make('details', 'z-parking-reasons');
    if (list?.childElementCount > 2) {
      list.before(why);
      why.append(make('summary', '', tr('Show details') + ' (' + amounts.format(list.childElementCount) + ')'), list);
    }
    // A native disabled picker truncates even its only value on narrow
    // screens. Leave it labelled and expose the same value as wrapped text.
    const notes = [];
    for (const select of all('select:disabled', tools)) {
      if (select.value || select.options.length !== 1) continue;
      const note = make('span', 'z-unavailable', select.options[0].textContent);
      note.setAttribute('aria-hidden', 'true');
      select.after(note);
      notes.push(note);
    }
    const nav = make('details', 'z-standout-nav');
    const summary = make('summary', '', tr('Go to'));
    const find = action(tr('Search standout vehicles'), 'z-standout-find');
    find.setAttribute('aria-controls', search.id);
    nav.append(summary, find);
    function go(target) {
      if (root.hasAttribute('data-z-medium')) nav.open = false;
      if (target !== search) {
        target.tabIndex = -1;
        target.addEventListener('blur', () => target.removeAttribute('tabindex'), {once:true});
      }
      target.focus({preventScroll:true});
      (target === search ? tools : target).scrollIntoView({block:'start', behavior:'instant'});
      if (target !== search) {
        anchorJump(target, section);
        arrive(target, 6, 0, 130);
      }
    }
    find.addEventListener('click', () => go(search));
    // A filtered server render can replace a whole group. Always resolve
    // the current heading and only offer destinations with results.
    function choices() {
      for (const group of all('.ga-looks', section)) {
        const id = group.id;
        let button = $('[aria-controls="' + id + '"]', nav);
        const title = $('.section-head h3', group);
        if (!button) {
          button = action('', 'z-standout-go');
          button.setAttribute('aria-controls', id);
          button.addEventListener('click', () => {
            const current = $('#' + id + ' .section-head h3', section);
            if (current) go(current);
          });
          nav.append(button);
        }
        if (title && !button.textContent) text(button.firstElementChild, tr(title.textContent.trim()));
        if (button.hidden !== group.hidden) button.hidden = group.hidden;
      }
    }
    choices();
    let update;
    const onSearch = () => {
      cancelAnimationFrame(update);
      update = requestAnimationFrame(choices);
    };
    search.addEventListener('input', onSearch);
    header.placeStandouts = () => {
      const small = root.hasAttribute('data-z-medium');
      const next = small ? tools : stage;
      if (nav.nextElementSibling === next) return;
      const focused = nav.contains(document.activeElement);
      next.before(nav);
      nav.open = !small;
      if (focused) (small ? summary : find).focus({preventScroll:true});
    };
    header.placeStandouts();
    header.clearStandouts = () => {
      cancelAnimationFrame(update);
      search.placeholder = placeholder;
      search.removeEventListener('input', onSearch);
      nav.remove();
      for (const note of notes) note.remove();
      if (why.contains(list)) why.replaceWith(list);
    };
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
        group.scrollIntoView({block: 'start', behavior: 'instant'});
        group.focus({preventScroll: true});
        const above = group.previousElementSibling;
        if (above?.matches('.ga-standouts, #wd-stage')) anchorJump(group, above);
        arrive($('h3, h4', group), 6, 0, 130);
      });
    }
    parent.insertBefore(nav, before);
    watchSections(targets.map(item => item.link), key === 'garage' ? '-96px' : undefined);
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
  function watchSections(links, top = '-8%') {
    if (!links.length || !window.IntersectionObserver) return;
    const groups = links.map(a => document.getElementById(a.hash.slice(1)));
    const tail = groups.at(-1);
    const space = tail?.matches('.wd3-foot') ? tail : null;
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
      // The space summary ends the page. It can never scroll past the
      // section above, even when reached directly from the shortcuts.
      const next = space && seen.has(space) ? links.at(-1) : links[groups.findIndex(group => seen.has(group))];
      if (next === activeLink) return;
      activeLink?.removeAttribute('aria-current');
      activeLink = next;
      next?.setAttribute('aria-current', 'location');
      const nav = next?.parentElement;
      if (nav?.matches('.z-closet-index') && !nav.contains(document.activeElement) && nav.scrollHeight > nav.clientHeight) {
        const y = next.getBoundingClientRect().top - nav.getBoundingClientRect().top;
        if (y < 0 || y + next.offsetHeight > nav.clientHeight) nav.scrollTop += y - (nav.clientHeight - next.offsetHeight) / 2;
      }
    }, {rootMargin: top + ' 0px -14% 0px'});
    for (const el of groups) if (el) observer.observe(el);
    function stop() {
      observer.disconnect();
      for (const el of marked) el.removeAttribute('tabindex');
      activeLink?.removeAttribute('aria-current');
      stopJumps = null;
    }
    stopJumps = stop;
  }
  // The original status may follow Undo and a long help paragraph. Move
  // that same live region next to the field being edited, then put it back
  // on a theme change. The app still owns validation and the message text.
  function plateFeedback(panel) {
    const homes = new Map();
    let frame;
    function show(e) {
      const field = e.target;
      if (!field.matches('.ga-plate input') || e.isComposing) return;
      const status = document.getElementById(field.getAttribute('aria-describedby')?.split(' ').pop());
      const row = field.closest('.ga-plate-row, .ga-plate-x');
      if (!row || !status?.matches('.ga-plate-err')) return;
      if (!homes.has(status)) {
        const home = document.createComment('plate status');
        status.before(home);
        homes.set(status, home);
      }
      if (row.nextElementSibling !== status) row.after(status);
      cancelAnimationFrame(frame);
      frame = requestAnimationFrame(() => {
        if (status.hidden || document.activeElement !== field || !status.isConnected) return;
        const rect = status.getBoundingClientRect();
        const gap = rect.top + Math.min(rect.height, 72) - foot.getBoundingClientRect().top + 8;
        const top = field.getBoundingClientRect().top - 8;
        if (gap > 0 && top > 0) window.scrollBy({top: Math.min(top, gap), behavior: 'instant'});
      });
    }
    panel.addEventListener('focusin', show);
    panel.addEventListener('input', show);
    panel.addEventListener('compositionend', show);
    header.clearPlates = () => {
      cancelAnimationFrame(frame);
      panel.removeEventListener('focusin', show);
      panel.removeEventListener('input', show);
      panel.removeEventListener('compositionend', show);
      for (const [status, home] of homes) if (home.isConnected) home.replaceWith(status);
    };
  }
  function removeHeader() {
    stopJumps?.();
    header?.clearPlates?.();
    header?.clearStandouts?.();
    header?.clearIllustrations?.();
    header?.clearIndex?.();
    header?.clearTabs?.();
    header?.remove();
    header = null;
  }
  // Preserve the actual nodes. In particular switching must never call renderMain, initiate
  // a transfer, reset a viewer, dispatch a form action or synthesise an input event.
  function detach(anchor) {
    stopMotion();
    destination = null;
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
    saveShortcuts();
    active = true;
    // A view change or late model response can rebuild the header. Keep the
    // guide open for this file and subtab only.
    const openGuide = same && header?.dataset.zGuide === 'open' && header.dataset.zGuideFor;
    // Removing a focused header can synchronously measure the layout.
    // Do it while the old rail still hides its inactive sections.
    removeHeader();
    board?.destroy();
    board = null;
    removeDeck();
    deck = header = null;
    root.dataset.zView = c.tab;
    root.removeAttribute('data-z-mode');
    const closet = c.tab === 'wardrobe' && $('#panel > #wd-stage', panel);
    const part = closet && closet.getAttribute('aria-labelledby')?.replace(/^wd-tab-/, '');
    if (['weapons', 'outfits', 'fursuit', 'barber', 'tools'].includes(part) ||
        (part === 'editor' && $(':scope > .wd-stage-card > .oe-head', closet))) {
      root.dataset.zClosetPage = part;
    } else root.removeAttribute('data-z-closet-page');
    const outfit = c.tab === 'wardrobe' && !!$('[data-wdx-host]', panel);
    if (outfit) root.dataset.zOutfit = fullTab === c.tab ? 'full' : 'studio';
    else root.removeAttribute('data-z-outfit');
    setMedium();
    if (c.tab !== 'garage' && turntable) { turntable.close(); turntable = null; }
    if (home) {
      buildDeck(c);
      text($('.z-position', foot), c.slot);
      text($('.z-caption', foot), c.auto ? tr('This is the Autosave.') : '');
    } else {
      lastGarage = null;
      chosen = group[0];
      // Size distant collections before reading the native tabs. Reading
      // their visibility can already trigger layout of the new page.
      const catalogue = c.tab === 'garage' && $('#ga-stage[aria-labelledby="ga-tab-special"]', panel);
      if (catalogue) {
        for (const grid of all('.so-grid', catalogue)) {
          grid.style.setProperty('--z-vehicles', grid.childElementCount);
        }
      }
      header = headerFor(c, panel, group, openGuide);
      main.prepend(header);
      if (c.tab === 'garage' && !c.studio) plateFeedback(panel);
      if (catalogue) {
        const groups = all(':scope > :is(.ga-eds, .ga-standouts, .ga-specials)', catalogue);
        sectionIndex(groups, catalogue, groups[0], 'garage', $('#z-section-title')?.textContent || tr('Garage'));
        standoutNav(catalogue);
      }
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
          anchor: switching ? oldAnchor : null, redraw: draw, workshop: api.workshop, turntable, arrive});
      }
      // Both navigation modes use the same clothing grid, including when
      // the optional thumbnail library is unavailable.
      const clothing = c.tab === 'wardrobe' && $('.wd-main', panel);
      if (clothing) header.clearIllustrations = window.SGZemaPanels?.illustrate(clothing, tr);
      if (!board) {
        if (c.tab === 'wardrobe' && !outfit) closetIndex(panel);
        if (turntable) { turntable.close(); turntable = null; }
        const more = $('.z-full', header);
        more.hidden = !outfit && fullTab !== c.tab;
        const scene = {all: 'motel', data: 'city', stats: 'hills', teleport: 'keys', builder: 'keys', body: c.wardrobe || 'lucia',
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
    if (header && root.hasAttribute('data-z-medium')) requestAnimationFrame(revealPageTab);
    entered(c, panel);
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
  // The classic picker keeps focus on its filter across a redraw. Leave it
  // below the sticky search field, with the first garment and its name in view.
  function revealOutfitMatches(picker, list) {
    if (!enabled()) return;
    requestAnimationFrame(() => {
      const field = document.activeElement;
      if (!enabled() || !list.isConnected || !picker.contains(field) ||
          !field.matches('.w3e-catb, .w3e-chip, [data-w3e="q"]')) return;
      const first = $('.w3e-tnm', list) || $('.w3e-tpic', list) || list;
      const shelf = $('#pending');
      const edge = Math.min(innerHeight, foot.getBoundingClientRect().top,
        shelf?.offsetHeight ? shelf.getBoundingClientRect().top : innerHeight);
      const sample = () => first.getBoundingClientRect().bottom + 6;
      if (sample() > edge && picker.getBoundingClientRect().bottom > edge) {
        picker.scrollIntoView({block: 'nearest', inline: 'nearest', behavior: 'instant'});
      }
      const top = picker.getBoundingClientRect().top;
      const safe = Math.max(0, top) + ($('.w3e-search', picker)?.offsetHeight || 0) + 6;
      const room = field.matches('[data-w3e="q"]') ? Infinity : field.getBoundingClientRect().top - safe;
      picker.scrollTop += Math.min(Math.max(0, sample() - Math.min(edge, top + picker.clientHeight)), room);
    });
  }

  // Keep the garment name and focused colour together below the sticky
  // search field. In a short sheet the swatch itself takes priority.
  function revealOutfitColour(field) {
    requestAnimationFrame(() => {
      if (!enabled() || document.activeElement !== field) return;
      const picker = field.closest('.w3e-picker-body');
      const caption = $('.w3e-tnm', field.closest('.w3e-tile'));
      if (!picker || !caption) return;
      const bounds = picker.getBoundingClientRect();
      const top = Math.max(bounds.top, $('.w3e-search', picker)?.getBoundingClientRect().bottom || 0) + 6;
      const bottom = Math.min(bounds.bottom, innerHeight) - 6;
      const box = field.getBoundingClientRect();
      const start = Math.max(caption.getBoundingClientRect().top, box.bottom - (bottom - top));
      picker.scrollTop += Math.min(0, start - top) || Math.max(0, box.bottom - bottom);
    });
  }

  // Show more replaces the list, sometimes removing its own button. Follow
  // the first new choice without activating it or jumping to the next page.
  function beforeListPage(button) {
    if (!enabled()) return;
    const action = button.dataset.act;
    const list = {
      'sd-more': '.pp3-data .pp3-raws',
      'ns-more': '.ns-cards .ns-grid',
      'rc-more': '.wd-rmclothes .rc-list:not([data-no-i18n])',
      'w3e-more': '.w3e-picker .w3e-tiles',
      'wd-more': '#wd-items > :is(.gg3-wlist, .wd-list, .wd-wgrid)',
      'wd-tt-more': '#tt-items > .tt-list',
      'bb-more': '.bb-grid[aria-labelledby="bb-h-style"]',
      'cl-more': '.cl-list',
      'nl-more': '.nl-sec[aria-labelledby$="-' + CSS.escape(button.dataset.nl || '') + '"] .nl-cols'
    }[action];
    if (!list) return;
    const rows = () => all(list + ' > li:not([role="presentation"])', main);
    const count = rows().length;
    return () => {
      if (!enabled()) return;
      const added = rows().slice(count);
      if (!added.length) return;
      // Let the user read a new character, removal candidate or save field
      // before Tab reaches any action. Another Enter should be harmless.
      const readFirst = ['sd-more', 'rc-more', 'ns-more'].includes(action);
      let target;
      if (!readFirst) for (const row of added) {
        target = $('input:enabled, button:enabled, [tabindex="0"]', row);
        if (target) break;
      }
      // A search page can consist entirely of unavailable or owned clothes.
      if (!target) {
        target = added[0];
        target.tabIndex = -1;
        target.addEventListener('blur', () => target.removeAttribute('tabindex'), {once: true});
      }
      target.focus({preventScroll: true});
      const card = target.closest('.w3e-tile, .gg3-wtile, .tt-row, .bb-card, .cl-row') || target.closest('li');
      (card || target).scrollIntoView({block: 'center', inline: 'nearest', behavior: 'instant'});
    };
  }

  // Use the short confirmation sheet for a mismatched recovery copy. The
  // same warning and explicit choice apply from Barber and Play As.
  function confirmLook(who, warning, action) {
    if (!enabled()) return null;
    const source = $(`.cl-lookback [data-act$="-anyway"][data-who="${CSS.escape(who)}"]`, main);
    if (!source || $('dialog[open]')) return Promise.resolve(false);
    const dialog = make('dialog', 'dialog z-look-confirm');
    const box = make('div', 'dialog-box');
    const title = make('h2', '', tr('Character looks'));
    const message = make('p', '', warning);
    const actions = make('div', 'dialog-actions');
    const accept = make('button', 'btn primary', action);
    const cancel = make('button', 'btn quiet', tr('Cancel'));
    title.id = 'z-look-title';
    message.id = 'z-look-warning';
    dialog.setAttribute('aria-labelledby', title.id);
    dialog.setAttribute('aria-describedby', message.id);
    cancel.autofocus = true;
    actions.append(accept, cancel);
    box.append(title, message, actions);
    dialog.append(box);
    body.append(dialog);
    return new Promise(resolve => {
      accept.addEventListener('click', () => dialog.close('restore'));
      cancel.addEventListener('click', () => dialog.close());
      dialog.addEventListener('close', () => {
        dialog.remove();
        if (source.isConnected) source.focus({preventScroll: true});
        resolve(dialog.returnValue === 'restore' && source.isConnected && !source.disabled && enabled());
      }, {once: true});
      dialog.showModal();
    });
  }

  function returnToLook(button) {
    if (!enabled()) return false;
    // Removing a draft disables its Undo. Return to this precise control,
    // even if an earlier row still has an enabled button.
    if (button.dataset.act === 'cl-sl-x') {
      const {who, layer} = button.dataset;
      const slider = document.getElementById(`cl-sl-${who}-${layer}`);
      if (slider?.matches('.bs-view [data-cl-slider]:enabled')) {
        slider.focus({preventScroll: true});
        return true;
      }
    }
    if (!button.closest?.('.cl-back, .cl-lookback')) return false;
    const panel = $(button.dataset.act.startsWith('ns-') ? '.ns-pick' : '.cl-sec', main);
    const next = $('.cl-back button:enabled, .cl-lookback button:enabled', panel);
    if (!next) return false;
    const reveal = () => {
      if (!next.isConnected) return;
      const fold = next.closest('details.note-fold');
      const target = fold && !fold.open ? $('summary', fold) : next;
      target.focus({preventScroll: true});
      target.scrollIntoView({block: 'nearest', inline: 'nearest', behavior: 'instant'});
    };
    reveal();
    // Warning disclosures are wrapped on the next layout frame.
    requestAnimationFrame(() => {
      if (document.activeElement === next || document.activeElement === body) reveal();
    });
    return true;
  }

  // A stale toast used to cover the next validation result. Keep one
  // announcement in this section and leave other open pages alone.
  function characterFeedback(source) {
    if (!enabled() || !source?.closest('#ns-addc')) return null;
    const who = source.dataset.who;
    return (phase, message) => {
      const field = $(`#ns-addc [data-addc-text][data-who="${CSS.escape(who)}"]`, main);
      const form = field?.form;
      if (!enabled() || !form?.getClientRects().length) return;
      const busy = phase === 'busy';
      form.setAttribute('aria-busy', String(busy));
      let status = $('.addc-res', form.parentElement);
      if (message) {
        status?.remove();
        status = make('p', 'addc-res note' + (busy ? '' : ' warn'));
        status.setAttribute('role', busy ? 'status' : 'alert');
        if (phase === 'empty') {
          status.id = 'z-addc-empty';
          form.before(status);
          field.setAttribute('aria-invalid', 'true');
          field.setAttribute('aria-describedby', status.id);
          field.addEventListener('input', () => {
            status.remove();
            field.removeAttribute('aria-invalid');
            field.removeAttribute('aria-describedby');
          }, {once: true});
        } else form.after(status);
        status.textContent = message;
      }
      if (!status) return;
      status.tabIndex = -1;
      if (phase === 'result' && document.activeElement !== body && !form.contains(document.activeElement)) return;
      const target = phase === 'empty' ? field : status;
      target.focus({preventScroll: true});
      target.scrollIntoView({block: 'center', inline: 'nearest', behavior: 'instant'});
    };
  }

  function beforeCharacterRemoval() {
    const source = document.activeElement;
    if (!enabled() || !source.matches('#ns-addc [data-act="cl-addc-x"], #ns-addc [data-act="cl-addc-clear"]')) return;
    const index = all('#ns-addc [data-act="cl-addc-x"]').indexOf(source);
    return () => {
      const section = $('#ns-addc', main);
      if (!section) return;
      const rows = all('[data-act="cl-addc-x"]:enabled', section);
      const row = index < 0 ? $('[data-act="cl-addc-clear"]:enabled', section) : rows[Math.min(index, rows.length - 1)];
      const target = section.open && (row || $('[data-addc-text]:enabled', section)) || $('summary', section);
      target?.focus({preventScroll: true});
      target?.scrollIntoView({block: 'center', inline: 'nearest', behavior: 'instant'});
    };
  }

  // Keep the result with its outfit. A floating Undo can hide the entire
  // action row between the compact navigation and the pending strip.
  function placeOutfitNotice(note) {
    const {source, item} = note.dataset;
    if (source === 'oe-allow-on') {
      const slot = $('.w3e-slot.is-on', main);
      if (!slot) return null;
      slot.closest('.w3e-slots').after(note);
      return slot;
    }
    if (source === 'oe-remove') {
      const head = $('.w3e-wearing .w3e-sec-h', main);
      if (!head) return null;
      head.after(note);
      return $('button', note);
    }
    if (source === 'oe-bare') {
      const row = $('#wd-stage [data-act="oe-bare"]', main)?.closest('.w3e-adv-row');
      if (!row) return null;
      row.after(note);
      return $('button', note);
    }
    const attr = source === 'of-mdadd' ? 'mdid' : 'clid';
    const row = $(`#wd-stage .of-srow[data-${attr}="${CSS.escape(item)}"]`, main);
    const actions = $('.of-slot-acts', row);
    if (!actions) return null;
    actions.after(note);
    const open = $('[data-act="wd-sub"][data-sub="editor"]', actions);
    if (open) open.id = 'z-outfit-open';
    return open || $('[data-act="cl-outfit"]:enabled', actions) || $('button', note);
  }

  function outfitAdded(button, message, render) {
    if (!enabled() || !button.closest('#wd-stage')) return false;
    const removing = button.dataset.act === 'oe-remove';
    if ((removing || button.dataset.act === 'oe-allow-on') && !root.hasAttribute('data-z-small')) return false;
    render();
    const note = make('div', 'z-wardrobe-notice z-outfit-added');
    note.dataset.source = button.dataset.act;
    if (button.dataset.id) note.dataset.item = button.dataset.id;
    const status = make('span');
    status.setAttribute('role', 'status');
    const undo = make('button', 'btn small quiet', tr('Undo'));
    undo.id = 'z-outfit-undo';
    undo.dataset.act = 'oe-undo';
    note.append(status, undo);
    const target = placeOutfitNotice(note);
    if (!target) return false;
    status.textContent = message;
    if (removing) return true; // Keep the next worn piece as the keyboard target.
    target.focus({preventScroll: true});
    target.scrollIntoView({block: 'center', inline: 'nearest', behavior: 'instant'});
    if (button.dataset.act !== 'oe-allow-on') note.scrollIntoView({block: 'nearest', inline: 'nearest', behavior: 'instant'});
    return true;
  }

  // The pending slot check redraws the same list. Reattach before the
  // editor restores focus, without pulling focus back from another row.
  function keepOutfitNotice() {
    const note = enabled() && $('#wd-stage .z-outfit-added', main);
    if (!note) return null;
    const active = document.activeElement;
    const hadFocus = note.contains(active);
    // The classic editor patches children by position. Keep the inserted
    // status out of that pass so it cannot become the next garment row.
    note.remove();
    return () => {
      if (!placeOutfitNotice(note) || !hadFocus) return;
      // The old Undo disappeared during the check. The fallback target
      // (Advanced options) can be several screens above this slot.
      active.focus({preventScroll: true});
      active.scrollIntoView({block: 'center', inline: 'nearest', behavior: 'instant'});
      note.scrollIntoView({block: 'nearest', inline: 'nearest', behavior: 'instant'});
    };
  }

  function returnToOutfit(button) {
    if (!enabled()) return false;
    const from = button.closest('.z-outfit-added')?.dataset;
    // At the end of the Undo stack both editor buttons are disabled. Focus
    // the result in the same panel instead of the dismissed toast's action.
    if (!from && button.closest('.w3e-save') && button.dataset.act === 'oe-undo'
      && !$('.w3e-save [data-act="oe-undo"]:enabled', main)) {
      const status = $('.w3e-save-txt', main);
      if (status) {
        status.tabIndex = -1;
        status.focus({preventScroll: true});
        return true;
      }
    }
    const target = from?.source === 'oe-remove' ? $(`.w3e-wearing [data-w3d-row="${CSS.escape(from.item)}"] .w3e-wpic`, main)
      : from?.source === 'oe-allow-on' ? $('.w3e-slot.is-on', main)
      : from?.source === 'oe-bare' ? $('#wd-stage [data-act="oe-bare"]', main)
      : from ? $(`#wd-stage [data-act="${from.source}"][data-id="${CSS.escape(from.item)}"]`, main)
      : button.dataset.act === 'of-none' && $('#wd-stage [data-act="of-all"]:enabled', main);
    if (!target || target.matches(':disabled, [aria-disabled=true]')) return false;
    target.focus({preventScroll: true});
    target.scrollIntoView({block: 'nearest', inline: 'nearest', behavior: 'instant'});
    return true;
  }

  // Story and capacity notices can be several paragraphs long. Leave them
  // with the active choice until the next render, outside the fixed footer.
  function wardrobeNotice(action, message) {
    if (!enabled()) return false;
    const row = $(`#wd-stage [data-act="${action}"]`)?.closest('.row, .wd3-intro-act');
    if (!row) return false;
    const note = make('p', 'z-wardrobe-notice');
    note.setAttribute('role', 'status');
    row.after(note);
    note.textContent = tr(message);
    row.scrollIntoView({block: 'start', inline: 'nearest'});
    return true;
  }

  function standoutNotice(garage, message) {
    const tools = garage?.closest('.so-tools');
    if (!enabled() || !tools) return false;
    const note = make('p', 'z-standout-notice');
    note.setAttribute('role', 'status');
    tools.before(note);
    note.textContent = message;
    garage.scrollIntoView({block: 'nearest', inline: 'nearest'});
    return true;
  }
  // Undo on a parked vehicle should never arm Undo on a different one.
  function restoreGarageSpot(id) {
    if (!enabled()) return false;
    const slot = document.getElementById(id);
    // The parking spot moved from a vehicle row to its garage's Free spots
    // group. Reveal that group before focusing the original spot.
    if (slot) board?.reveal(slot);
    const target = $('.ga3-free-btn:enabled', slot) || slot;
    if (!target?.getClientRects().length) return false;
    target.focus({preventScroll: true});
    target.scrollIntoView({block: 'center', inline: 'nearest', behavior: 'instant'});
    return document.activeElement === target;
  }
  // Return to the group just left, including nested read-only arrays.
  function revealSaveField(section, path) {
    if (!enabled() || !section) return;
    const button = $('.pp3-data .pp3-item [data-act="sd-open"][data-section="' + CSS.escape(section) +
      '"][data-path="' + CSS.escape(JSON.stringify(path)) + '"]', main);
    if (!button?.getClientRects().length) return;
    button.focus({preventScroll: true});
    button.scrollIntoView({block: 'center', inline: 'nearest', behavior: 'instant'});
  }

  // Closing a file replaces the page. Land on the next step, never a button
  // that could attach or send a save on the next key press.
  function focusFileStep() {
    if (!enabled() || document.activeElement !== body) return;
    const target = $('#rf-h, .return-note .rn-text > p, [data-file-waits]', main) ||
      $('#z-section-title, .z-tile.is-picked, .title-card h1, .sgpm h1', main) || main;
    if (!target.hasAttribute('tabindex')) target.tabIndex = -1;
    target.focus({preventScroll: true});
    // Include the choices below the heading, even in a short window.
    const card = target.closest('.return-file, .return-note, .title-card');
    (card || target).scrollIntoView({block: card ? 'start' : 'nearest', inline: 'nearest', behavior: 'instant'});
  }

  // Xbox redraws its entire page after a backup is ticked and when a
  // transfer advances. A long backup history can leave the result offscreen.
  function beforeXbox() {
    if (!enabled()) return;
    const old = $('[data-sgxb-screen]', main), field = document.activeElement;
    if (!old || (field !== body && !old.contains(field))) return;
    return () => {
      if (old.isConnected || document.activeElement !== body) return;
      if (field.id === 'xbox-place-save' || field.id === 'xbox-place-slot') {
        const page = $('[data-sgxb-screen]', main);
        if (page?.dataset.sgxbScreen !== old.dataset.sgxbScreen) return;
        const choice = $('#' + field.id, page);
        if (choice && !choice.disabled && choice.value === field.value) {
          choice.focus({preventScroll: true});
          choice.scrollIntoView({block: 'nearest', inline: 'nearest', behavior: 'instant'});
        }
        return;
      }
      const kept = field.dataset.xboxKept;
      if (kept) {
        const input = all('[data-xbox-kept]', main).find(b => b.dataset.xboxKept === kept && b.value === field.value);
        input?.focus({preventScroll: true});
        return;
      }
      const panel = $('.sgxb-send', main);
      if (!panel) return;
      const stop = $('[data-xbox-action="stop-wait"]', panel);
      if (stop && field.matches('[data-xbox-action="stop-wait"]')) {
        stop.focus({preventScroll: true});
        return;
      }
      const status = $('.sgxb-status:not(.sgxb-hint), .pb-card', panel);
      if (!status) return;
      const fromTransfer = field.closest('.sgxb-status, .pb-card, [data-xbox-action]');
      const newResult = field === body && !$('.sgxb-send .sgxb-status--done', old) &&
        status.matches('.sgxb-status--done, .pb-card');
      if (!fromTransfer && !newResult) return;
      status.tabIndex = -1;
      status.focus({preventScroll: true});
      status.scrollIntoView({block: 'nearest', inline: 'nearest', behavior: 'instant'});
    };
  }
  // Use the existing preview card, including its real button and focus return.
  // Never compete with model setup or other startup dialogs for focus.
  let introduction, welcomeStep;
  function endWelcome(focus = false) {
    if (!introduction) return;
    const entry = introduction;
    introduction = null;
    entry.removeAttribute('id');
    entry.removeAttribute('aria-labelledby');
    const preview = $('[data-editor-preview]', entry);
    preview.removeEventListener('click', endOnPreview);
    for (const piece of all('.z-intro, .z-layout, .z-dismiss', entry)) piece.remove();
    if (focus) preview.focus({preventScroll: true});
  }
  function endOnPreview() { endWelcome(); }
  function welcome(view) {
    if (!view || (welcomeStep && welcomeStep !== view)) { endWelcome(); return; }
    if (welcomeStep && !introduction) return;
    const entry = $('.ep-entry', main);
    if (!entry || entry === introduction || document.hidden) return;
    // Live connection details may redraw the same step. Keep the introduction
    // on that step, but do not claim a second view or reopen it after leaving.
    if (!welcomeStep) {
      welcomeStep = view;
      if (!window.SGColourVision?.claimDesignWelcome()) return;
    }
    const on = enabled();
    const preview = $('[data-editor-preview]', entry);
    const heading = make('strong', '', on ? 'Welcome to zema design' : 'Meet zema design');
    heading.id = 'z-welcome-title';
    const art = make('span', 'z-intro-art');
    art.setAttribute('aria-hidden', 'true');
    const intro = make('div', 'z-intro'), copy = make('div');
    copy.append(heading, make('p', 'note', 'Pick a picture to open Garage, Closet or Map.'),
      make('p', 'note', 'Preview without a save. Switch layouts in Colours.'));
    intro.append(art, copy);
    const layout = make('button', 'btn z-layout', on ? 'Use original layout' : 'Use zema design');
    const close = make('button', 'btn icon-only z-dismiss', '×');
    close.setAttribute('aria-label', tr('Close'));
    close.title = tr('Close');
    introduction = entry;
    entry.id = 'z-welcome';
    entry.setAttribute('aria-labelledby', heading.id);
    preview.before(intro);
    preview.after(layout, close);
    preview.addEventListener('click', endOnPreview);
    close.addEventListener('click', () => endWelcome(true));
    layout.addEventListener('click', () => {
      endWelcome(true);
      window.SGColourVision.chooseDesign(!on);
    });
  }

  function beforeSwitch() {
    endWelcome();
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
    const disclosure = !b && t.closest?.('details:not([open]) > summary');
    if (disclosure && !reduceMotion.matches) requestAnimationFrame(() => {
      if (enabled() && disclosure.isConnected && disclosure.parentElement.open)
        arrive(disclosure.nextElementSibling, 0, -5, 135);
    });
    // At the end of transfer history a disclosure can open entirely below
    // the viewport. Keep its header and first lines in view without taking focus.
    const log = t.closest?.('details.log:not([open]) > summary')?.parentElement;
    if (log) requestAnimationFrame(() => {
      if (!enabled() || !log.isConnected || !log.open) return;
      const block = log.offsetHeight < innerHeight ? 'nearest' : 'start';
      log.scrollIntoView({block, inline: 'nearest', behavior: 'instant'});
    });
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
    if (b.matches('.z-download')) {
      downloadStep()?.click();
      return;
    }
    if (b.matches('.z-other-save')) {
      const picker = $('details[data-keep="otherSave"]', main);
      if (picker) {
        picker.open = true;
        const list = $('[data-local-recent]', picker) || picker;
        list.tabIndex = -1;
        list.focus({preventScroll: true});
        list.scrollIntoView({block: 'start', behavior: 'instant'});
      }
      return;
    }
    if (b.matches('.z-close-file')) {
      $('.edit-local [data-act="local-close"]', main)?.click();
      return;
    }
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
  function stepStudioTab(studio, step) {
    const tabs = all('.st-rail .st-rail-b:enabled', studio).filter(el => el.getClientRects().length);
    const at = tabs.findIndex(el => el.classList.contains('is-on'));
    if (at < 0 || tabs.length < 2) return;
    const next = tabs[(at + tabs.length + step) % tabs.length];
    next.click();
    const selected = $('.st .st-rail-b.is-on', main);
    if (selected?.dataset.cat === next.dataset.cat) {
      selected.focus({preventScroll: true});
      revealStudioTab();
    }
  }
  // Keep the 3D stage, input fields, import windows and the original editor's
  // own controls in charge of their keys. Navigation never selects a part.
  function shopKeys(e) {
    const studio = e.target?.closest?.('.st[data-st]');
    if (!studio || e.shiftKey || e.target.closest('[data-st-imp], [data-st-ask]') ||
        studio.querySelector('[data-st-imp], [data-st-ask]')) return;
    const key = e.key?.toLowerCase();
    if (key === 'f') {
      const field = $('#st-gq:enabled', studio);
      if (!field?.getClientRects().length) return;
      e.preventDefault();
      field.focus({preventScroll: true});
      field.scrollIntoView({block: 'nearest', inline: 'nearest', behavior: 'instant'});
      field.select();
      return;
    }
    if (key === 'q' || key === 'e') {
      if (e.repeat) return;
      e.preventDefault();
      stepStudioTab(studio, key === 'e' ? 1 : -1);
      return;
    }
    const vertical = e.key === 'ArrowUp' || e.key === 'ArrowDown';
    const cell = e.target.matches('.st-swg > .st-swo');
    if (!vertical && !(cell && ['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(e.key))) return;
    const panel = e.target.closest('.st-panel');
    if (!panel) return;
    const row = '.st-list > .st-row, .st-list > .st-opt, .st-list > .st-choice > .st-opt';
    const onTab = e.target.matches('.st-rail-b');
    if (!cell && !onTab && !e.target.matches(row)) return;
    const up = e.key === 'ArrowUp';
    let target;
    if (cell) {
      // The grid reflows as the window, font or scrollbar changes.
      const grid = e.target.parentElement, cells = grid.children;
      const style = getComputedStyle(grid);
      const columns = style.gridTemplateColumns.split(' ').length;
      const i = Array.prototype.indexOf.call(cells, e.target);
      const forward = style.direction === 'rtl' ? -1 : 1;
      const index = {
        ArrowLeft: i - forward, ArrowRight: i + forward,
        ArrowUp: i - columns, ArrowDown: i + columns,
        Home: 0, End: cells.length - 1,
      }[e.key];
      target = cells[index];
      if (!target && e.key === 'ArrowDown' && Math.floor(i / columns) < Math.floor((cells.length - 1) / columns))
        target = grid.lastElementChild;
    }
    if (!target && vertical) {
      // Paint puts the factory option above the colours. Part pickers
      // put uncoloured options below them. Enter either grid at its edge.
      const rows = all(row + ', .st-list > .st-swg:not(:empty)', panel)
        .filter(el => !el.disabled && el.getClientRects().length);
      if (!rows.length) return;
      const i = rows.indexOf(cell ? e.target.parentElement : e.target);
      target = onTab ? (up ? rows.at(-1) : rows[0]) :
        up && i === 0 ? $('.st-rail-b.is-on', panel) : rows[i + (up ? -1 : 1)];
      if (target?.matches('.st-swg')) target = up ? target.lastElementChild : target.firstElementChild;
    }
    e.preventDefault();
    target?.focus({preventScroll: true});
    target?.scrollIntoView({block: 'nearest', inline: 'nearest', behavior: 'instant'});
  }
  function keys(e) {
    if ((!active && !outerMenu) || e.defaultPrevented || e.isComposing || e.ctrlKey || e.metaKey || e.altKey ||
        isTyping(e) || $('dialog[open]') || document.fullscreenElement) return;
    if (body.classList.contains('st-open')) return shopKeys(e);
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
    const outfit = e.target.closest?.('.w3e-slots .w3e-slot');
    if (outfit && ['Home', 'End', 'ArrowLeft', 'ArrowRight'].includes(e.key)) {
      const items = all('.w3e-slot:enabled', outfit.closest('.w3e-slots'));
      const i = items.indexOf(outfit), last = items.length - 1;
      if (i < 0) return;
      e.preventDefault();
      const by = (e.key === 'ArrowLeft' ? -1 : 1) * (root.dir === 'rtl' ? -1 : 1);
      const at = e.key === 'Home' ? 0 : e.key === 'End' ? last : Math.max(0, Math.min(last, i + by));
      items[at].focus({preventScroll: true});
      items[at].scrollIntoView({block: 'nearest', inline: 'nearest', behavior: 'instant'});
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
    // Try again disables itself until the catalogue returns. Keep that
    // wait keyboard-visible in place. A Tab away cancels focus restoration.
    main.addEventListener('click', e => {
      if (!enabled()) return;
      const step = e.target.closest?.('[data-z-st-step]');
      if (step) {
        stepStudioTab(step.closest('.st'), Number(step.dataset.zStStep));
        return;
      }
      if (!reduceMotion.matches && root.dataset.zView === 'garage') {
        const jump = e.target.closest?.('.st-rail-b, .st-row[data-act], .st-back, .mm-tab');
        if (jump) shopTransition(jump);
      }
      const retry = e.target.closest?.('[data-act="m3d-retry"]:enabled');
      if (!retry) return;
      const wait = make('span', 'z-model-wait', tr('Loading…'));
      wait.id = 'z-model-wait';
      wait.tabIndex = -1;
      wait.setAttribute('role', 'status');
      retry.after(wait);
      wait.focus({preventScroll: true});
      wait.scrollIntoView({block: 'nearest', inline: 'nearest'});
    }, true);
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
      // A new draft bar or a shorter replacement page can leave the
      // restored control behind the header or footer after layout.
      const target = e.target;
      if (target.matches('.st-panel .st-swo')) {
        const caption = $('[data-st-pvn]', target.closest('.st-list'));
        if (caption) {
          caption.textContent = target.title;
          target.addEventListener('blur', () => {
            caption.textContent = caption.dataset.now || '';
          }, {once: true});
        }
      }
      if (target.matches('.w3e-sw, .w3e-swmore')) revealOutfitColour(target);
      if (target.matches('.ns-pick [data-ns-q], .ns-pick [data-act="ns-f"]')) {
        requestAnimationFrame(() => {
          if (target !== document.activeElement) return;
          const first = target.closest('.ns-pick')?.querySelector('.z-ns-results .ns-card, .z-ns-results > .note:not(.ns-count)');
          if (!first) return;
          const bottom = Math.min(innerHeight, foot.getBoundingClientRect().top);
          const need = first.getBoundingClientRect().top + 92 - bottom;
          const space = target.getBoundingClientRect().top - 12;
          if (space > 0 && need > 0) window.scrollBy({top: Math.min(need, space), behavior: 'instant'});
        });
      }
      // The preview menus open on the current preset. Translated labels
      // can reflow after focus. Scroll only the menu, keeping the model still.
      const menu = target.closest('.wdx-cam-pop, .wdx-lt-pop');
      if (menu) requestAnimationFrame(() => {
        if (document.activeElement !== target || !menu.isConnected || menu.hidden) return;
        const view = menu.getBoundingClientRect(), item = target.getBoundingClientRect();
        if (item.top < view.top + 3 || item.bottom > view.bottom - 3) {
          menu.scrollTop += item.top - view.top + (item.height - view.height) / 2;
        }
      });
      if (target.matches('[data-act="wd-partkind"][aria-pressed="true"], [data-act="wd-offilter"][aria-pressed="true"]')) {
        // The parts list follows the search controls and fitting notes. Keep
        // the selected filter in view, with room for its first matching item.
        requestAnimationFrame(() => {
          if (document.activeElement !== target) return;
          const items = target.closest('#wd-main, .of-ready')?.querySelector('#wd-items, .of-list');
          if (!items) return;
          const edge = Math.min(innerHeight, foot.getBoundingClientRect().top);
          const strip = target.parentElement.getBoundingClientRect();
          const box = target.getBoundingClientRect();
          const start = box.bottom - strip.top < edge - 20 ? strip.top : box.top;
          const delta = items.getBoundingClientRect().top + 96 - edge;
          if (delta > 0 && start > 10) window.scrollBy({top: Math.min(start - 10, delta), behavior: 'instant'});
        });
      }
      // The photo button's hit area includes its caption. Keyboard focus
      // must expose both, even when a pending bar sits over the list.
      const picture = target.matches('.vehicles li > .pic-btn:focus-visible, .weapons:not(.guns) li > .pic-btn:focus-visible');
      const vehicle = target.matches('.ga-eds [data-act="ga-ed"], .ga-eds [data-act="ga-ed-undo"], .ga-vcard-pic:focus-visible, .ga3-gcard:focus-visible, .ga-loose-filters .ga-pill:focus-visible');
      const carEdit = target.closest('#ga-mine-body :is(.ga-mod-panel, .ga-up-bar, .ga-lmore), .ga-bulk-d, .gtr-wrap');
      const saveChoice = target.matches('.saves > [data-act="return-pick"], .saves > [data-act="slot"]');
      if (classicField(target) || target.matches('.w3e-wearing .w3e-wpic, .w3e-save [data-wd3-problem] button, .w3e-slot.is-on')) {
        requestAnimationFrame(() => showClassicField(target));
      }
      const bodyControl = target.closest('.bs-view :is(.cl-sl-list, .cl-sl-share)');
      if (picture || vehicle || carEdit || saveChoice || bodyControl || target.matches('.of-srow [data-act="of-unpick"], .of-srow [data-act="of-sadd"], input[data-act="rc-pick"], .pp3-data [data-act="sd-open"]')) {
        requestAnimationFrame(() => {
          if (document.activeElement !== target) return;
          // A preset radio is only the first line of a labelled choice.
          const item = picture ? target.parentElement : target.closest('.ga-bulk-cars label') || target;
          const box = item.getBoundingClientRect();
          const x = box.left + box.width / 2;
          if (![box.top + 2, box.bottom - 2].every(y => item.contains(document.elementFromPoint(x, y)))) {
            item.scrollIntoView({block: target.closest('.pp3-crumbs') ? 'start' : 'center', inline: 'nearest', behavior: 'instant'});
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
    const {act, feature, value, cat, id, gun, group, line} = previous.dataset;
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
    if (previous.id === 'z-model-wait') {
      selector = $('[data-act="m3d-retry"]:enabled', main);
      if (!selector && previous.closest('.wd-storyhair')) {
        selector = $('.wd-storyhair h3', main);
        if (selector) selector.tabIndex = -1;
      }
    } else if (pair) {
      selector = attr('act', pair) + attr('feature', feature) + attr('value', value) +
        attr('group', group) + attr('line', line) + attr('id', id);
      if (act.startsWith('ga-up-car-')) selector += attr('key', previous.dataset.key);
    } else if (act === 'stunt-pick-none' && group) {
      selector = attr('sp-group', group) + ' input[data-sp-q]';
    } else if (act === 'world-fill' || act === 'world-undo') {
      const {what, who, q, mode, to} = previous.dataset;
      if (what === 'levelsFix' || what === 'levels') {
        selector = '.lvl.changed input[data-world]' + attr('who', who);
      } else {
        // The two map reveals share an Undo. Radio choices, capacity bars
        // and body levels also need their original option on the way back.
        const undo = act === 'world-undo';
        const part = what === 'fogLeave' ? 'fog' : what === 'fog' && mode === 'leave' ? 'fogLeave' : what;
        selector = attr('act', undo ? 'world-fill' : 'world-undo') + attr('what', part) +
          attr('who', who) + attr('q', q);
        if (undo) selector += attr('to', to) + (what === 'radio' ? attr('mode', mode) : '');
      }
    } else if (act === 'eq-none') {
      selector = '#eq-hash';
    } else if (act === 'ga-tr-reset') {
      selector = $('.gtr-sz.is-on' + attr('guid', previous.dataset.guid), main) ||
        $('.gtr-veh.is-on' + attr('guid', previous.dataset.guid), main);
    } else if (act?.startsWith('ga-tr-') && previous.dataset.slot != null) {
      selector = document.getElementById('tr-slot-' + previous.dataset.guid + '-' + previous.dataset.slot);
    } else if (act === 'ga-standout-add') {
      // Filling the last spot disables Add. Keep the keyboard in this
      // exact configuration even when another car shares its model.
      const card = $(attr('ga-standout-card', id), main);
      const name = $('.ga-card-body > .nm', card), picked = $('.ga-tag--picked', card);
      if (name && picked) {
        picked.id = 'z-picked-status';
        name.tabIndex = -1;
        name.setAttribute('aria-describedby', picked.id);
        name.addEventListener('blur', () => {
          name.removeAttribute('tabindex');
          name.removeAttribute('aria-describedby');
          picked.removeAttribute('id');
        }, {once: true});
        selector = name;
      } else selector = '#ga-standout-query';
    } else if (act === 'ga-remove') {
      if (previous.closest('[id^="ga-s-"]')) return; // restoreGarageSpot after the draft bar updates
      selector = '[data-ga-q], #z-ga-tab-mine';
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
    } else if (act === 'gg3-editor') {
      // The header precedes the picker in DOM order. Prefer the actual
      // search; a preview still loading will take focus once mounted.
      selector = ['[data-w3e="q"]', '[data-wdx-q]', '[data-act="w3e-sheet"]', '#z-wd-tab-editor']
        .map(q => $(q, main)).find(el => el?.getClientRects().length && !el.closest('[inert]'));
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
      'wd-all': '.wd-tools [data-act="wd-none"]:enabled',
      'wd-none': $('.wd-tools [data-act="wd-all"]:enabled') || '[data-wd-q]',
      'wd-clear-all': '[data-act="wd-everything"]',
      'wd-tt-all': '[data-act="wd-tt-off"]',
      'gg3-who': '[data-wd-q]',
      'oe-from-current': '.w3e-slot.is-on',
      'oe-goto': '.w3e-slot.is-on',
      'oe-allow-goto': '.w3e-slot.is-on',
      'oe-allow-on': '.w3e-slot.is-on',
      'oe-undo': '.w3e-adv > summary',
      'oe-clear': '[data-act="oe-restore"]',
      'oe-restore': $('.w3e-adv [data-act="oe-clear"]:enabled') || '.w3e-adv > summary',
      'oe-complete': '.w3e-adv > summary',
      'mc-unadd': '[data-mc-q]', 'mc-clear': '.mc-npc > summary',
      'stunt-tick-again': '[data-act="stunt-tick"]' + attr('group', group),
      'trophy-set-all': '[data-act="trophy-set"]'
    }[act];
    if (!selector) return;
    const target = typeof selector === 'string' ? all(selector, main).find(el =>
      !el.matches(':disabled') && el.getClientRects().length) : selector;
    target?.focus({preventScroll: true});
    // Let the first pick mount the draft bar and update scroll padding
    // before bringing the new action into view.
    if ((act === 'ic-add' || act === 'ga-standout-add' || act === 'world-fill' || act === 'world-undo') && target) {
      queueMicrotask(() => {
        if (document.activeElement === target) target.scrollIntoView({block: 'nearest', inline: 'nearest'});
      });
    } else target?.scrollIntoView({block: 'nearest', inline: 'nearest'});
  }
  window.SGZema = {connect, draw, refresh, refreshStudio, welcome, revealStudioTab, keepPresetFields, presetFeedback, studioImport, navigated, revealOutfitMatches, beforeListPage, wardrobeNotice, outfitAdded, keepOutfitNotice, returnToOutfit, confirmLook, returnToLook, beforeCharacterRemoval, characterFeedback, revealSaveField, beforeXbox, beforeSwitch, reveal, locate, focusReplacement, show: node => board?.reveal(node),
    arrive, standoutNotice, restoreGarageSpot, focusFileStep, modelsChanged: () => board?.modelsChanged(), presentationFold: e => foldState.has(e)};
})();

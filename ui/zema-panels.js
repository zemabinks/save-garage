// Save Garage fork · Zema Design. GPL v3 with the additional terms in NOTICE.
// A rail is an index into the editor it sits beside. Controls keep their parents,
// handlers, ids, validation and live state. Disposing an index restores its folds.
(() => {
  'use strict';
  const pages = new Map(), root = document.documentElement;
  // The optional model library owns its thumbnails. When it has no picture for
  // an item, use a generic cut in the current swatch colour and identify it as
  // an illustration. Never put a filter on the swatch or a real thumbnail.
  function illustrate(grid, tr) {
    const ns = 'http://www.w3.org/2000/svg';
    const cuts = [
      [/^pants(?:cargo|tactical)/, 'cargo'], [/^pantstrack/, 'jogger'],
      [/^pantsleggings/, 'legging'], [/^(?:shortssports|basebottomssports)/, 'sport'],
      [/^short/, 'short'], [/^skirtpencil/, 'pencil'], [/^skirt/, 'tube'],
      [/^dress/, 'dress'], [/^(?:jacket|coat|blazer|outer)/, 'coat']
    ];
    const kinds = new Set(['pants', 'shirt', 'hat', 'shoe', 'bag']);
    const hint = tr('Illustration');
    let items;
    function tint(tile, swatch) {
      const pic = tile.querySelector('.z-illustration');
      if (!pic) return;
      const colour = swatch?.querySelector('.gg3-chip')?.style.getPropertyValue('--sw');
      pic.style.color = colour || 'var(--sg-text-3)';
    }
    function ink(box) {
      const tile = box.closest('.gg3-wtile');
      if (!tile) return;
      const current = Array.from(tile.querySelectorAll('[data-gg3-pic]')).find(s =>
        (s.dataset.gg3Id || s.querySelector('[data-wd-item]')?.dataset.wdItem) === tile.dataset.gg3Preview);
      if (box.querySelector('.z-illustration')) return tint(tile, current);
      const icon = box.querySelector('use')?.getAttribute('href')?.slice(3);
      const model = tile.dataset.gg3?.split(':')[1] || '';
      const kind = cuts.find(([pattern]) => pattern.test(model))?.[1] || (kinds.has(icon) ? icon : null);
      if (!kind) return;
      const svg = document.createElementNS(ns, 'svg'), use = document.createElementNS(ns, 'use');
      svg.classList.add('z-illustration');
      svg.setAttribute('viewBox', '0 0 160 160');
      svg.setAttribute('aria-hidden', 'true');
      use.setAttribute('href', 'zema-silhouettes.svg#' + kind);
      svg.append(use);
      box.title = hint;
      box.append(svg);
      tint(tile, current || tile.querySelector('.gg3-sw.is-cur') || tile.querySelector('.gg3-sw'));
    }
    const watch = new MutationObserver(paint);
    function paint() {
      const fresh = grid.querySelector('#wd-items');
      if (fresh !== items) {
        watch.disconnect();
        watch.observe(grid, {childList: true});
        items = fresh;
        if (items) watch.observe(items, {childList: true});
      }
      for (const box of items?.querySelectorAll('.gg3-pic > .gg3-img.is-ic:not(:has(.z-illustration))') || []) ink(box);
    }
    function preview(e) {
      const box = e.target.querySelector('.gg3-img.is-ic');
      if (box) ink(box);
    }
    grid.addEventListener('sg-wardrobe-preview', preview);
    paint();
    return () => {
      watch.disconnect();
      grid.removeEventListener('sg-wardrobe-preview', preview);
      for (const svg of grid.querySelectorAll('.z-illustration')) {
        svg.parentNode.removeAttribute('title');
        svg.remove();
      }
    };
  }
  function build({panel, c, main, header, stage, foot, $, all, make, text, tr, cash, foldState, anchor, redraw, workshop, turntable, arrive}) {
    const find = (q, base = panel) => $(q, base);
    const list = (q, base = panel) => all(q, base);
    const label = (q, base = panel) => find(q, base)?.textContent.trim() || '';
    const title = el => label(':scope > summary :is(h3, .cp3-sum-t, .pm-title, .wd3-fold-t), :scope > .section-head > :is(h2,h3), :scope > h3', el) ||
      label(':scope > summary', el);
    const rows = [], gates = new Set(), muted = new Set(), folds = new Set();
    const sub = find('.ga-tab[aria-selected="true"]')?.dataset.sub || '';
    const id = c.tab + '/' + sub;
    const state = pages.get(id) || {scroll: 0};
    const rail = make('nav', 'z-rail');
    rail.setAttribute('aria-label', label('.z-title', header) || tr('Edit'));
    const gate = node => { if (node) gates.add(node); };
    const mute = q => list(q).forEach(n => muted.add(n));
    const nodes = items => (Array.isArray(items) ? items : [items]).filter(Boolean);
    let initial, current, previousGroup, observer, extra, carryFilter, disposed = false;
    function add(key, name, items, options = {}) {
      const parts = nodes(items);
      if (!parts.length || !name) return;
      const row = {key, name, parts, ...options};
      parts.forEach(gate);
      row.path = new Set();
      for (const part of parts) {
        for (let n = part; n && n !== panel; n = n.parentElement) row.path.add(n);
      }
      if (row.on) initial = row;
      rows.push(row);
      return row;
    }
    const about = (head, other, art, group = 'About') =>
      add('about', 'About this page', [head, ...nodes(other)], {art, group});
    const heads = find('.mx-head, .wd3-head, .mg3-guns > .section-head');
    const who = n => n ? 'jason' : 'lucia';

    function money() {
      const balances = find('.mx-balances'), more = find('.mx-more'), why = find('.mx-learn');
      const cards = list('.mg3-card, .mg3-nocash:not(.mg3-card)');
      if (!cards.length) return;
      gate(find('.mx-primary'));
      gate(more);
      for (const card of cards) {
        const input = find('input[data-edit="money"]', card);
        const name = label('.mg3-name, h3, .name', card);
        const saved = label('.mg3-now .fig', card);
        add('money-' + (input?.dataset.key || rows.length), name || 'Money', card, {
          art: 'palms', narrow: true, show: saved, input,
          value: () => input && input.value && input.validity.valid ? cash(input.valueAsNumber) : saved
        });
      }
      add('why', label('summary > span', why) || title(why), why, {group: 'About', art: 'palms', narrow: true});
      about(heads, balances, 'palms');
    }

    function world() {
      const people = list('.pp3-char');
      if (!people.length) return;
      mute('.pp3-switch');
      gate(find('.pp3-duo'));
      for (const person of people) {
        const k = person.dataset.who, name = label('.pp3-char-head h3', person);
        gate(person);
        const fields = list('.pp3-cards > .pp3-field', person);
        for (const [i, field] of fields.entries()) {
          const inputs = list('.lvl input', field);
          add(k + i, label('.pp3-field-head .name', field) || name, field, {
            group: name, person: k, art: k, narrow: true, show: label('.pp3-field-head .name', field), sub: name,
            value: inputs.length ? () => inputs.map(x => x.value + '/' + x.max).join(' · ') : null
          });
        }
        if (!fields.length) add(k, name, person, {person: k, art: k, narrow: true});
      }
      for (const [i, section] of list('.pp3-world > .pp3-group').entries()) {
        const name = title(section);
        const fields = list(':scope > .pp3-cards > .pp3-field', section);
        if (!fields.length) { add('world' + i, name, section, {art: 'city', group: 'World'}); continue; }
        gate(section);
        for (const [j, field] of fields.entries()) {
          const narrow = !find('canvas, table, .map, [data-tpm-host], .pp3-map, .pp3-region-grid', field);
          const title = label('.pp3-field-head .name', field);
          add('world' + i + '-' + j, title || name, field, {group: name, art: 'city', narrow, show: title, sub: name});
        }
      }
      about(heads, null, 'city');
    }

    function ammo() {
      const base = find('.mg3-guns');
      if (!base) return;
      const hero = find('.mg3-hero', base), carried = find('.mg3-carried', base);
      const filter = find('[data-weapon="inv"]', carried);
      const sections = list(':scope > .mg3-who', base);
      add('fill', 'Fill everything', hero, {art: 'city', narrow: true});
      const chooseCharacter = value => {
        if (filter.value === value) return;
        filter.value = value;
        filter.dispatchEvent(new Event('change', {bubbles: true}));
      };
      for (const section of sections) {
        const n = Number(find('h3', section)?.id.split('-').pop());
        const person = who(n), group = label('h3 .who', section);
        const row = add('ammo' + n, 'Ammo', section, {group, person, art: person, show: 'Ammo', sub: group,
          narrow: true, value: () => list('.mg3-ammo', section).length});
        if (!initial) initial = row;
        if (filter && Array.from(filter.options).some(o => o.value === String(n))) {
          add('weapons' + n, 'Weapons carried', carried, {group, person, art: person, value: () => c.weaponCounts[n],
            enter: () => chooseCharacter(String(n))});
        }
      }
      if (carried) {
        // Respect the original open-inventory preference and its character
        // filter. A design change must never reset either of them.
        add('weapons', 'Weapon inventory', carried, {group: 'More', art: 'city', value: () => c.weapons,
          enter: () => { if (filter) chooseCharacter(''); }});
        if (carried.open) initial = rows.find(row => row.key === 'weapons' + (filter?.value || '')) || initial;
        carryFilter = filter;
      }
      add('missing', 'Missing ammo', find('[data-keep="mammo"]', base), {group: 'More', art: 'city'});
      add('add', 'Add guns', find('.group.guns', base), {group: 'More', art: 'city'});
      about(heads, list(':scope > .empty, :scope > .note', base), 'city');
      if (!sections.length && !hero && !carried?.open) initial = rows.find(row => row.key === 'about');
    }

    function consumables() {
      const base = find('.mg3-cons'), sections = list('.mg3-cons-list > .mg3-who', base);
      if (!sections.length) return;
      add('fill', label('[data-act="cons-all"]', base), find('.mg3-hero', base), {art: 'city', narrow: true});
      for (const section of sections) {
        const k = find('h3 [id]', section)?.id.replace('cons-who-', '');
        const name = label('h3 .who', section);
        const items = list('.cons > li', section).length;
        const row = add(k, name, section, {person: k, art: k, show: 'Consumables', sub: name, narrow: true,
          value: items ? () => items : null});
        if (!initial) initial = row;
      }
      about(find(':scope > .section-head', base), find('.mg3-about', base), 'city');
    }

    function missions() {
      const chapters = list('.ms-stop[data-ch]'), body = find('.ms-ch');
      if (!body || !chapters.length) return;
      const hero = find('.ms-hero'), how = find('.ms-how');
      mute('.ms-road');
      add('next', 'Up next', hero, {art: 'city'});
      for (const tab of chapters) {
        add('chapter' + tab.dataset.ch, label('.ms-stop-t', tab), body, {group: 'Story', art: 'city',
          on: tab.getAttribute('aria-selected') === 'true', proxy: tab,
          value: () => label('.ms-stop-c', tab).replace('/', ' / ')});
      }
      add('how', title(how), how, {group: 'About', art: 'city'});
      about(heads, null, 'city');
      // Credit remains visible below the original story cards in every view.
    }

    function wardrobe() {
      const layout = find('.wd-layout');
      if (!layout || !find('.wd-cat', layout)) return;
      mute('.wd-layout > nav');
      const art = c.wardrobe || 'lucia';
      let group;
      for (const item of list('.wd-group, .wd-cat', layout)) {
        if (item.classList.contains('wd-group')) { group = item.textContent; continue; }
        add('cat-' + item.dataset.cat, label('.nm', item), layout, {group, art, proxy: item,
          on: item.getAttribute('aria-pressed') === 'true', value: () => label('.n', item)});
      }
      add('bulk', 'Add or clear', find('.wd3-intro'), {group: 'More', art});
      const promo = find('.cl-promo');
      add('promo', label('.cl-promo-head', promo) || 'Play as', promo, {group: 'More', art});
      for (const fold of list('.wd-stage > .wd3-fold')) {
        add(fold.dataset.keep, title(fold), fold, {group: 'More', art});
      }
      add('space', 'Space in this save', find('.wd3-foot'), {group: 'More', art});
      about(heads, null, art);
    }


    function garage() {
      const own = find('.ga-own'), cars = find('#ga-mine-body', own);
      if (!cars) return;
      const tools = list(':scope > :not(#ga-mine-body, .section-head, .note, .ga3-h, .ga-mine-bar)', own);
      const extras = list('.ga-stage > :not(.ga-own, .ga3-lead, .callout, .ga-numclash, .note)');
      gate(own);
      gate(cars);
      for (const section of list('.ga3-gsec', cars)) {
        const group = label('.ga-gsec-title .nm', section) || label('.ga-gsec-title', section);
        gate(section);
        for (const grid of list('.ga3-cars, .ga3-frees', section)) gate(grid);
        for (const card of list('.ga3-car', section)) {
          const name = label('.ga-vcard-title .nm', card) || label('.ga-vcard-title', card) || group;
          const plate = label('.ga-mini-plate, .ga-no-plate', card);
          const btn = find('.ga-cust-btn', card), pic = find('.ga-vcard-pic img', card);
          const open = btn?.getAttribute('aria-expanded') === 'true';
          add(card.id, name, card, {group, narrow: !open, art: pic ? 'car' : 'motel', image: pic,
            show: name, sub: plate, literal: true, value: () => label('.ga-mini-plate, .ga-no-plate', card),
            upgrade: btn && !open ? btn.dataset.spot : ''});
        }
      }
      const loose = find('.ga-loose-sec', cars);
      add('loose', 'Not in a garage', loose, {group: 'More', art: 'motel'});
      for (const section of list('.ga3-gsec', cars)) {
        const spots = list('.ga3-free', section);
        if (!spots.length) continue;
        const group = label('.ga-gsec-title .nm', section) || label('.ga-gsec-title', section);
        add('free-' + spots[0].id, group, spots, {group: 'Free spots', value: () => spots.length, art: 'motel'});
      }
      // The parent also holds the no-results message, garage capacity warning
      // and the Add a garage action on an empty save. Individual groups and
      // upgrades have their own rows and stay gated independently.
      // Show capacity on Search and on the two fleet actions. gaSummary replaces its
      // children on a draft change, including live warnings and repair links.
      add('search', 'Search', [find('.ga-mine-bar', own), cars], {group: 'Your garages', art: 'motel'});
      const up = find('.ga-up-bar', cars);
      add('upgrades', 'Performance upgrades', up, {group: 'Your garages', art: 'motel'});
      for (const [i, node] of tools.concat(extras).entries()) {
        const name = title(node) || (node.matches('button') && node.firstChild.textContent.trim()) || 'More options';
        add('tool-' + i, name, node, {group: 'More', art: 'motel', capacity: node.matches('[aria-haspopup="dialog"]')});
      }
      about(heads, list('.ga3-lead, .ga-own > .section-head, .ga-own > .note, .ga-own > .ga3-h'), 'motel');
      if (!rows.some(r => r.key?.startsWith('ga-s-'))) initial = rows.find(row => row.key === 'search');
    }

    // Index larger secondary pages by their existing sections. Destructive actions,
    // explanatory warnings and the editor's live results stay together in the panel.
    function secondary() {
      const configs = {
        npcswap: ['.ns-page > :is(.ns-pick, .ns-fold, .wd3-fold)', 'jason'],
        fix: ['.st3-fix-group, .st3-fixes > .st3-other', 'motel'],
        trophies: ['#panel > :is(.cp3-trset, .cp3-awards, .cp3-fold)', 'keys'],
        completion: ['#panel > .cp3-cards > .cp3-card, #panel > .cp3-exp, #panel > .cp3-rest', 'hills']
      };
      if (!configs[c.tab]) return;
      const [selector, art] = configs[c.tab], blocks = list(selector);
      if (blocks.length < 2) return;
      if (c.tab === 'completion') gate(find('.cp3-cards'));
      // Start with the choice the player came here to make. Keep the
      // original instructions, code tools and save warnings reachable.
      if (c.tab === 'npcswap') {
        const picker = find('.ns-pick');
        if (picker) {
          add('ns-pick-h', 'Pick a character', picker, {art, on: true});
          const instructions = blocks.filter(block => block.matches('.wd3-fold'));
          const tools = blocks.filter(block => !block.matches('.wd3-fold'));
          for (const block of [...tools, ...instructions]) {
            if (block === picker) continue;
            const name = title(block) || label('h2, h3, h4', block);
            add(block.dataset.keep || block.id || 'section' + rows.length, name, block,
              {art, group: block.matches('.wd3-fold') ? 'About' : 'More'});
          }
          about(find('.ns-head'), [], art);
          return;
        }
      }
      for (const [i, block] of blocks.entries()) {
        const name = label(':scope > .cp3-card-head > h3, :scope > .cp3-exp-head > h2, :scope > .section-head > h2', block)
          || title(block) || label('h2, h3, .mg3-name, h4, .st3-other-h', block);
        const key = block.getAttribute('aria-labelledby') || block.dataset.keep || 'section' + i;
        const meter = find('.cp3-of', block);
        add(key, name, block, {art, on: c.tab === 'npcswap' && block.matches('.ns-pick'), value: meter ? () => meter.textContent.trim() : null});
      }
    }

    const layout = {garage, world, wardrobe, ammo, money, missions, consumables}[c.tab] || secondary;
    layout();
    if (rows.length < 2) return null;
    root.dataset.zMode = c.tab;
    pages.set(id, state);
    for (const el of muted) el.setAttribute('data-z-off', '');
    const compact = make('select', 'z-compact');
    compact.id = 'z-section-picker';
    compact.setAttribute('aria-label', rail.getAttribute('aria-label'));
    compact.setAttribute('aria-controls', 'panel');
    let options = compact;
    for (const row of rows) {
      if (row.group && previousGroup !== row.group) {
        const heading = make('h3', 'z-rail-title', row.literal ? row.group : tr(row.group));
        if (row.literal) heading.setAttribute('data-no-i18n', '');
        rail.append(heading);
        options = make('optgroup');
        options.label = heading.textContent;
        compact.append(options);
      }
      if (!row.group) options = compact;
      previousGroup = row.group;
      const button = row.button = make('button', 'z-pick');
      button.id = 'z-pick-' + row.key;
      button.dataset.zPick = row.key;
      button.tabIndex = -1;
      button.setAttribute('aria-pressed', 'false');
      button.setAttribute('aria-controls', 'panel');
      const name = make('span', '', row.literal ? row.name : tr(row.name));
      if (row.literal) name.setAttribute('data-no-i18n', '');
      button.append(name);
      if (row.group) button.prepend(make('span', 'vh', tr(row.group) + ' · '));
      row.option = make('option');
      row.option.value = row.key;
      options.append(row.option);
      row.update = () => {
        const val = row.value?.();
        text(row.count, val);
        text(row.option, [name.textContent, val].filter(v => v != null && v !== '').join(' · '));
      };
      if (row.value) {
        row.count = make('small');
        row.count.setAttribute('data-no-i18n', '');
        button.append(row.count);
      }
      row.update();
      rail.append(button);
    }
    const position = $('.z-position', foot);
    // renderMain can replace the whole panel before this index is disposed.
    // Remember the live scroll position while the list still has dimensions.
    rail.addEventListener('scroll', () => {
      if (!disposed && !root.hasAttribute('data-z-small')) state.scroll = rail.scrollTop;
    }, {passive: true});
    const call = $('.z-call', stage), vehicle = $('.z-vehicle', stage);
    let photoButton;
    const backdrop = $('.z-backdrop', stage), big = $('strong', call), small = $('span', call);
    function artwork(row) {
      if (row.art !== stage.dataset.art) {
        stage.dataset.art = row.art;
        backdrop.classList.remove('z-swap');
        requestAnimationFrame(() => { if (!disposed) backdrop.classList.add('z-swap'); });
      }
      stage.toggleAttribute('data-wide', !row.narrow);
      const scene = row.key === 'about' ? 'about' : c.tab === 'ammo' ? row.key : '';
      if (stage.dataset.zScene !== scene) stage.dataset.zScene = scene;
      panel.toggleAttribute('data-z-narrow', !!row.narrow);
      panel.toggleAttribute('data-z-capacity', c.tab === 'garage' && (row.key === 'search' || !!row.capacity));
      const title = row.input ? row.value() : row.show;
      call.hidden = !row.narrow || !title;
      text(big, row.literal || row.input ? title : tr(title || ''));
      text(small, row.input ? tr(row.name) : row.sub || '');
      call.toggleAttribute('data-no-i18n', !!(row.input || row.literal));
      big.className = big.textContent.length > 32 ? 'z-longer' : big.textContent.length > 14 ? 'z-long' : '';
      // The decorative callout can be mixed-script or contain a single long
      // model name. Fit whole words before allowing an emergency line break.
      const longest = Math.max(1, ...big.textContent.split(/\s+/).map(w =>
        Array.from(w).reduce((n, ch) => n + (/[^\u0000-\u024f]/.test(ch) ? 1.8 : 1), 0)));
      big.style.setProperty('--z-fit', Math.max(1.7, 53 / longest) + 'vw');
      vehiclePhoto(row);
    }

    // At compact widths the real photo button is inline. Avoid fetching
    // and painting a second copy underneath the controls.
    function vehiclePhoto(row) {
      const src = row.narrow && !root.hasAttribute('data-z-medium') && row.image?.getAttribute('src');
      const preview = src && row.image.closest('[data-kind=vehicle][data-src]');
      // The stage already shows the selected car. Keep the original photo
      // button, keyboard target and accessible name without a second tile.
      if (photoButton !== preview) {
        photoButton?.removeAttribute('data-z-photo');
        photoButton = preview || null;
        if (photoButton) photoButton.dataset.zPhoto = tr('Preview');
      }
      const large = preview?.dataset?.src || src;
      if (large && vehicle.firstElementChild?.dataset.preview === large) return;
      vehicle.replaceChildren();
      if (!src) return;
      const car = make('img');
      car.decoding = 'async';
      car.alt = '';
      car.dataset.preview = large;
      car.classList.toggle('z-render', !!preview?.classList?.contains('is-render'));
      car.onerror = () => {
        if (car.parentNode !== vehicle) return;
        if (car.getAttribute('src') !== src) { car.src = src; return; }
        car.onerror = null;
        car.remove();
        if (!stage.hasAttribute('data-z-model')) stage.dataset.art = 'motel';
      };
      car.src = large;
      vehicle.append(car);
    }
    function unfold(node) {
      if (folds.has(node)) return;
      folds.add(node);
      foldState.set(node, node.open);
      node.setAttribute('data-z-unfold', '');
      node.open = true;
    }
    function select(row, focus = false) {
      if (disposed || !row) return;
      const previous = current;
      if (current !== row) {
        const first = !current;
        if (current) current.button.setAttribute('aria-pressed', 'false');
        current = row;
        state.key = row.key;
        compact.value = row.key;
        row.button.tabIndex = 0;
        row.button.setAttribute('aria-pressed', 'true');
        extra?.remove();
        extra = null;
        // Most entries share their section and the same ancestor gates.
        // After the initial pass only the two paths can change.
        const changed = first ? gates : new Set([...previous.path, ...row.path]);
        for (const el of changed) {
          if (!first && (!gates.has(el) || previous.path.has(el) === row.path.has(el))) continue;
          const visible = row.path.has(el);
          el.toggleAttribute('data-z-off', !visible);
          if (visible && el.matches('details')) unfold(el);
        }
        const preview = row.upgrade && workshop(row.upgrade, row.key);
        if (preview?.html || preview?.vehicle || preview?.addStats) {
          extra = make('div', 'z-workshop');
          // Trusted editor fragment generated by gaUpgradeCtl / gaStatsCtl.
          extra.innerHTML = preview.html;
          row.parts[0].append(extra);
          preview.addStats?.(extra);
        }
        artwork(row);
        turntable?.show(preview?.vehicle, row.parts[0]);
        text(position, (rows.indexOf(row) + 1) + ' / ' + rows.length);
        if (!first) {
          row.enter?.();
          arrive(row.button.firstElementChild, -5, 0, 115);
          if (!call.hidden) arrive(big, 8, 0, 140);
        }
      }
      if (focus) {
        const narrow = root.hasAttribute('data-z-small');
        const control = narrow ? compact : row.button;
        control.focus({preventScroll: true});
        control.scrollIntoView({block: 'nearest', inline: 'nearest'});
        // The global picks and warnings can fill a short window. Keep them
        // above the chosen section and reveal its first options on selection.
        if (c.tab === 'completion' || c.tab === 'trophies') {
          const part = row.parts[0].getBoundingClientRect();
          const offset = (narrow ? compact.offsetHeight : 0) + 24;
          const bottom = foot.getBoundingClientRect().top - 16;
          const visible = Math.min(part.height, (bottom - offset) * .74);
          if (part.top < offset || part.top + visible > bottom) {
            const edge = part.top < offset ? offset : bottom - visible;
            window.scrollBy({top: part.top - edge, behavior: 'instant'});
          }
        } else if (panel.getBoundingClientRect().top < 0) panel.scrollIntoView({block: 'start'});
      }
      // Changing tabindex on the focused element forces a synchronous
      // style read in Chromium. Move focus first, then retire the old tabstop.
      if (previous && previous !== row) previous.button.tabIndex = -1;
    }
    function activate(row) {
      if (!row || row.proxy?.disabled) return;
      if (row.proxy && row.proxy.getAttribute('aria-selected') !== 'true' && row.proxy.getAttribute('aria-pressed') !== 'true') {
        state.key = row.key;
        state.focus = true;
        row.proxy.click();
        // Clothing can refresh just the shared picker. In that case the
        // navigation survives and must reflect the accepted choice here.
        if (!disposed && row.proxy.getAttribute('aria-pressed') === 'true') {
          for (const entry of rows) if (entry.proxy) entry.on = entry === row;
          state.focus = false;
          select(row, true);
        }
        return;
      }
      select(row, true);
    }
    const buttonRow = e => {
      const b = e.target.closest('.z-pick');
      return b && rows.find(row => row.button === b);
    };
    rail.addEventListener('click', e => activate(buttonRow(e)));
    compact.addEventListener('change', () => activate(rows[compact.selectedIndex]));
    rail.addEventListener('keydown', e => {
      if (e.isComposing || e.defaultPrevented || e.altKey || e.ctrlKey || e.metaKey || e.shiftKey) return;
      const row = buttonRow(e);
      if (!row) return;
      const i = rows.indexOf(row), by = {ArrowUp: -1, ArrowDown: 1}[e.key];
      if (!by && e.key !== 'Home' && e.key !== 'End') return;
      e.preventDefault();
      const next = e.key === 'Home' ? 0 : e.key === 'End' ? rows.length - 1 : (i + rows.length + by) % rows.length;
      activate(rows[next]);
    });
    function syncInventory() {
      select(rows.find(r => r.key === 'weapons' + carryFilter.value));
    }
    carryFilter?.addEventListener('change', syncInventory);
    const target = anchor && (carryFilter?.closest('.mg3-carried')?.contains(anchor)
      ? initial : rows.find(row => row.parts.some(part => part.contains(anchor))));
    const prior = rows.find(row => row.key === state.key);
    const chosen = target || (prior?.proxy && !prior.on ? initial : prior) || initial || rows[0];
    main.insertBefore(compact, panel);
    main.insertBefore(rail, panel);
    select(chosen, state.focus);
    if (!state.focus && state.scroll) rail.scrollTop = state.scroll;
    state.focus = false;
    if (c.tab === 'missions' || c.tab === 'garage') {
      observer = new MutationObserver(() => {
        if (disposed || !panel.isConnected) return;
        redraw();
      });
      const target = c.tab === 'garage' ? find('#ga-mine-body') : panel;
      if (target) observer.observe(target, {childList: true});
    }
    function rememberScroll() {
      if (rail.isConnected && !root.hasAttribute('data-z-small')) state.scroll = rail.scrollTop;
    }
    return {
      rememberScroll,
      resizePhoto() { if (current?.image) vehiclePhoto(current); },
      who(k) { select(rows.find(r => r.person === k)); },
      locate(node) {
        const owns = row => row.parts.some(part => part.contains(node));
        // Several rows can share an inventory or category grid. Respect
        // the current filter and never activate a proxy while locating it.
        const group = node.closest('.pp3-char, .pp3-group');
        const row = current && owns(current) ? current :
          rows.find(r => owns(r) && (!r.proxy || r.on) && !r.enter) ||
          rows.find(r => owns(r) && r.key === 'weapons') ||
          (group && rows.find(r => r.path.has(group)));
        if (row && row !== current) select(row, true);
        if (!row || node.getClientRects().length) return node;
        // An unfolded disclosure no longer has a separate summary. Its
        // selected row (or the compact selector) is the visible heading.
        return root.hasAttribute('data-z-small') ? compact : row.button;
      },
      reveal(node) {
        if (!node?.closest('[data-z-off]')) return;
        const row = rows.find(r => r.parts.some(part => part.contains(node)));
        if (row) select(row, true);
      },
      modelsChanged() {
        if (disposed || !current?.upgrade) return;
        turntable?.show(workshop(current.upgrade, current.key)?.vehicle, current.parts[0]);
      },
      refresh() {
        for (const row of rows) if (row.count) row.update();
        if (current?.input) text(big, current.value());
      },
      destroy(anchor) {
        disposed = true;
        photoButton?.removeAttribute('data-z-photo');
        stage.removeAttribute('data-z-scene');
        carryFilter?.removeEventListener('change', syncInventory);
        observer?.disconnect();
        // The layout attribute is removed before detach. At that point this
        // list has already expanded and its scrollTop would read as zero.
        if (root.dataset.design === 'zema') rememberScroll();
        rail.remove();
        compact.remove();
        extra?.remove();
        for (const el of gates) el.removeAttribute('data-z-off');
        for (const el of muted) el.removeAttribute('data-z-off');
        for (const el of folds) {
          const open = foldState.get(el) || !!(anchor && el.contains(anchor));
          el.removeAttribute('data-z-unfold');
          if (open !== el.open) {
            el.addEventListener('toggle', () => {
              if (!el.hasAttribute('data-z-unfold')) foldState.delete(el);
            }, {once: true});
            el.open = open;
          } else foldState.delete(el);
        }
        panel.removeAttribute('data-z-narrow');
        panel.removeAttribute('data-z-capacity');
      }
    };
  }
  window.SGZemaPanels = {build, illustrate, clear() { pages.clear(); }};
})();

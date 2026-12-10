/* Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE. */
// A catalogue browser, deliberately independent of slots, ownership and edit drafts.
(() => {
  'use strict';
  const OPTIONS = {
    money: ['Bank and Family Savings', 'Lucia and Jason’s cash', 'Bed stash', 'BuckMe deposits'],
    ammo: ['Fill ammunition', 'Add guns', 'Standout weapons', 'Weapon finishes, attachments and parts'],
    consumables: ['Fill Lucia and Jason’s pocket consumables', 'Adrenaline, Zombix, Cigarettes and Macizo Cigars', 'Driip Vape, Joint and Manifesticks'],
    garage: ['Add and remove vehicles', 'Vehicle modifications and paint', 'Licence plates', 'Police vehicles and game variants', 'Garages, parking and impounds', 'Tracker removal'],
    wardrobe: ['Clothing and accessories', 'Saved and story outfits', 'Outfit editor', 'Hair and tattoos', 'Weapon gear', 'Remove clothing and repair inventories'],
    stats: ['Browse character statistics', 'Change supported values'],
    completion: ['100% checklist', 'Collectibles', 'Mission medals', 'Missed events'],
    world: ['Lucia and Jason’s skills', 'Health and armour', 'Criminal profile', 'Relationship', 'Map discoveries'],
    teleport: ['Choose a destination', 'Change the saved character position'],
    all: ['Search all saved statistics', 'Inspect values and supported changes'],
    data: ['Inspect the loaded save’s data', 'Search records and values'],
    trophies: ['Review trophy progress', 'Inspect supported trophy changes'],
    fix: ['Stuck shops', 'Wardrobe and inventory repairs', 'Hideout progress', 'Money you cannot spend']
  };
  window.SGEditorPreview = {create({api, esc, ic, sections, tasks, art, close, gear, clothes, view3d, menus, wardrobeCategories, wardrobeGroups, wardrobeIcons, policeGroups}) {
    const P = {tab: 'overview', kind: 'clothing', garage: 'mine', q: '', who: '', cat: '', group: '', limit: 48};
    const cache = new Map(), pending = new Map();
    let root = null, version = 0, dialog = null;
    const entry = () => `<aside class="ep-entry"><div>${ic('eye')}<div><strong>Explore before you connect</strong><p class="note">Browse cars, clothes and editing tools. No save or sign-in needed.</p></div></div><button type="button" class="btn primary" data-editor-preview>Preview the editor ${ic('arrow-right')}</button></aside>`;
    function mount(host) {
      if (host.querySelector('[data-ep-root]')) return;
      root = host;
      draw();
    }
    function active() { return root?.querySelector('[data-ep-root]'); }
    async function load(key, path) {
      if (cache.has(key) || pending.has(key)) return;
      pending.set(key, true);
      try { cache.set(key, await (typeof path === 'function' ? path() : api(path))); }
      catch { cache.set(key, {error: true}); }
      finally { pending.delete(key); if (active()) draw(); }
    }
    const source = () => P.tab === 'garage' ? 'cars' : P.tab === 'ammo' ? 'gear' : P.tab === 'wardrobe' ? (P.kind === 'weapons' ? 'gear' : ['barber', 'tools'].includes(P.kind) ? 'barber' : 'clothes') : null;
    const paths = {cars: '/api/garage/catalog', clothes, barber: '/api/barber/catalog', gear};
    const options = (values, chosen, label) => `<option value="">${esc(label)}</option>` + values.map(v => `<option value="${esc(v)}"${v === chosen ? ' selected' : ''}>${esc(v)}</option>`).join('');
    function records() {
      const data = cache.get(source());
      if (!data || data.error) return [];
      if (P.tab === 'garage') {
        const byId = new Map(data.catalogue.map(m => [m.model, m]));
        const vehicle = (m, id = m.model, group = '') => ({id, model: m.model, name: m.label || m.name || m.model,
          cat: m.class, who: [], group, text: `${m.name || ''} ${m.model} ${m.reason || ''} ${m.edition || ''}`, raw: m, type: 'vehicle'});
        if (P.garage === 'special') return [
          ...data.editionCars.map(e => vehicle({...byId.get(e.model), ...e}, 'edition:' + e.model, 'Edition cars')),
          ...data.standouts.map(e => vehicle({...byId.get(e.model), ...e, label: e.name, imagePath: e.image ? 'art/standouts/' + e.image : ''}, 'standout:' + e.model + ':' + e.preset, 'Standout vehicles')),
          ...data.special.map(e => vehicle({...byId.get(e.model), ...e}, 'special:' + e.model, 'Special vehicles'))];
        if (P.garage === 'police') return data.policeLooks.map(e => vehicle({...byId.get(e.model), ...e}, 'police:' + e.id, policeGroups.find(g => g[0] === e.group)?.[1] || e.group));
        if (P.garage === 'props') return data.properties.map(e => ({id: e.id, name: e.label, cat: e.kind, who: [], text: `${e.name} ${e.id}`, raw: e, type: 'property'}));
        return data.catalogue.map(m => vehicle(m));
      }
      if (P.tab === 'wardrobe' && ['barber', 'tools'].includes(P.kind)) return Object.entries(data).flatMap(([who, kinds]) => Object.entries(kinds).flatMap(([kind, entries]) => entries.filter(e => P.kind !== 'tools' || e.source === 'story').map(e => ({
        id: `${who}:${kind}:${e.id}`, model: e.model, name: e.name, cat: kind, who: [who], text: `${e.id} ${e.source}`, raw: e, type: e.model ? 'garment' : 'reference'}))));
      if (P.tab === 'wardrobe' && P.kind !== 'weapons') {
        const garments = P.kind === 'outfits' ? data.outfits : data.garments;
        return garments.map(g => ({id: g.id, name: g.readable || g.name || g.label, cat: g.cat || 'Outfits', npc: !!(g.wb || g.wm), who: Array.isArray(g.who) ? g.who : [g.who], text: `${g.id} ${g.label || ''} ${(g.tags || []).join(' ')}`, raw: g, type: P.kind === 'outfits' ? 'outfit' : 'garment'}));
      }
      return data.map(g => ({id: g.id, name: g.name, cat: g.cat || g.k, who: [...(g.c || '')].map(c => c === 'L' ? 'lucia' : c === 'J' ? 'jason' : ''), text: g.text, raw: g, type: 'gear'}));
    }
    function card(r) {
      const picture = r.type === 'vehicle' ? art.vehicles[r.raw.name || r.raw.modelName] || art.vehicles[r.model] : null;
      const imagePath = r.raw.imagePath || (picture ? 'art/vehicles/' + picture[1] : '');
      const image = imagePath ? `<img loading="lazy" src="${esc(imagePath)}" alt="">` : ic(r.type === 'vehicle' ? 'car' : r.type === 'gear' ? 'gun' : r.type === 'property' ? 'grid' : wardrobeIcons[r.cat] || (r.cat === 'colour' || r.cat === 'beardColour' ? 'palette' : r.type === 'reference' ? 'scissors' : 'shirt'));
      return `<button type="button" class="ep-card" data-ep-item="${esc(r.id)}"><span class="ep-picture${imagePath ? ' has-art' : ''}">${image}</span><span class="ep-card-copy"><strong data-no-i18n>${esc(r.name)}</strong><span class="note">${esc(categoryLabel(r.cat) || 'Catalogue item')}${r.who.length ? ' · ' + esc(r.who.join(' / ')) : ''}</span><span class="ep-card-link">Inspect ${ic('arrow-right')}</span></span></button>`;
    }
    const categoryLabel = id => wardrobeCategories.find(c => c[0] === id)?.[1] || ({style: 'Hairstyle', colour: 'Hair colour', brows: 'Eyebrows', lashes: 'Eyelashes', beard: 'Beard', beardColour: 'Beard colour'}[id]) || id;
    function gallery() {
      const key = source(), data = cache.get(key);
      if (!data) { queueMicrotask(() => load(key, paths[key])); return '<p class="ep-message" role="status">Loading catalogue…</p>'; }
      if (data.error) return `<div class="ep-message" role="alert"><p>The catalogue could not be loaded.</p><button class="btn" data-ep-retry>Try again</button></div>`;
      const all = records(), categories = [...new Set(all.map(r => r.cat).filter(Boolean))].sort();
      const groups = [...new Set(all.map(r => r.group).filter(Boolean))];
      const words = P.q.toLowerCase().trim().split(/\s+/).filter(Boolean);
      const filtered = all.filter(r => (!P.who || r.who.includes(P.who)) && (!P.cat || (P.cat === 'npc' ? r.npc : r.cat === P.cat)) && (!P.group || r.group === P.group) && words.every(w => `${r.name} ${r.text}`.toLowerCase().includes(w)));
      const grouped = groups.length ? groups.filter(g => !P.group || P.group === g).map(g => [g, filtered.filter(r => r.group === g)]) : [['', filtered]];
      const shown = grouped.reduce((n, [, rows]) => n + Math.min(P.limit, rows.length), 0);
      const list = `<div class="ep-filters"><label>Search catalogue<input type="search" data-ep-search value="${esc(P.q)}" placeholder="Name, item or model ID…"></label><label>Category<select data-ep-filter="cat">${options(categories, P.cat, 'All categories')}</select></label>${P.tab !== 'garage' ? `<label>Character<select data-ep-filter="who">${options(['lucia', 'jason'], P.who, 'Both characters')}</select></label>` : ''}</div>
        ${groups.length ? `<div class="ep-groups" aria-label="Catalogue groups"><button class="btn small ${!P.group ? 'primary' : 'quiet'}" data-ep-group="" aria-pressed="${!P.group}">All groups</button>${groups.map(g => `<button class="btn small ${P.group === g ? 'primary' : 'quiet'}" data-ep-group="${esc(g)}" aria-pressed="${P.group === g}">${esc(g)} · ${all.filter(r => r.group === g).length}</button>`).join('')}</div>` : ''}
        <p class="note" role="status" aria-live="polite">${filtered.length.toLocaleString()} of ${all.length.toLocaleString()} catalogue entries · showing ${shown.toLocaleString()}. Ownership and save compatibility need a save.</p>
        ${grouped.map(([group, rows]) => !rows.length ? '' : `<section class="ep-catalogue-group">${group ? `<h3>${esc(group)} <span class="note">${rows.length}</span></h3>` : ''}<div class="ep-grid">${rows.slice(0, P.limit).map(card).join('')}</div></section>`).join('')}
        ${!filtered.length ? '<p class="ep-message">No matches. Try another name or clear the filters.</p>' : ''}
        ${grouped.some(([, rows]) => rows.length > P.limit) ? '<button class="btn ep-more" data-ep-more>Show more</button>' : ''}`;
      // The same category labels and layout as Clothing & style; selection is only a browsing filter.
      if (P.tab !== 'wardrobe' || !['clothing', 'weapons'].includes(P.kind)) return list;
      const groupsToShow = P.kind === 'weapons' ? [['Weapons & gear', ['weapons', 'gear']]] : wardrobeGroups;
      const sidebar = groupsToShow.map(([name, ids, salon]) => `<li class="wd-group${salon ? ' is-salon' : ''}" aria-hidden="true">${esc(name)}</li>${ids.map(id => `<li><button data-ep-category="${id}" class="wd-cat${salon ? ' is-salon' : ''}" aria-pressed="${P.cat === id}"><span class="wd-cat-l">${ic(wardrobeIcons[id] || 'shirt')}<span class="nm">${esc(categoryLabel(id))}</span></span><span class="n fig">${all.filter(r => id === 'npc' ? r.npc : r.cat === id).length}</span></button></li>`).join('')}`).join('');
      return `<div class="wd-layout ep-wardrobe-layout"><nav aria-label="Categories"><ul class="wd-cats"><li><button data-ep-category="" class="wd-cat" aria-pressed="${!P.cat}"><span class="wd-cat-l">All categories</span></button></li>${sidebar}</ul></nav><div class="ep-content">${list}</div></div>`;
    }

    function saveNeeded(text, options = []) {
      return `<div class="ep-message"><p>${esc(text)}</p><p class="note">Load a save to use these controls. You can browse all other menus without connecting.</p>${options.length ? `<ul>${options.map(t => `<li>${esc(t)}</li>`).join('')}</ul>` : ''}</div>`;
    }
    function garageContent() {
      const data = cache.get('cars');
      if (!data || data.error) return gallery();
      const nav = menus.garage(data, P.garage);
      const labels = {mine: 'Your garages', studio: 'Mod shop', merge: 'Merge Cars', add: 'Add a car', police: 'Police & emergency', special: 'Edition & Special', props: 'Garages and properties', share: 'Share & import'};
      const body = P.garage === 'mine' ? saveNeeded('Your parked cars and free garage spots come from your save.', ['Remove or move cars', 'Licence plates', 'Vehicle upgrades', 'Remove trackers', 'Unlock tracker removal'])
        : P.garage === 'share' ? saveNeeded('Share a car from a loaded save, or import a shared car into one.', ['Export a car', 'Import a car', 'Choose a destination garage'])
        : `${P.garage === 'studio' || P.garage === 'merge' ? saveNeeded('Inspect any model below to browse its modification options. Applying a build requires a car in a loaded save.', P.garage === 'merge' ? ['Parts from other cars', 'Choose a donor car', 'Custom builds and presets'] : ['Mods and liveries', 'Paint, trim and wheel options', 'Police lights and sirens']) : ''}${gallery()}`;
      return `${nav}<div class="ga-stage" id="ga-stage" role="tabpanel" aria-labelledby="ga-tab-${P.garage}"><h3>${labels[P.garage]}</h3>${body}</div>`;
    }
    function wardrobeContent() {
      const body = P.kind === 'tools' ? `${saveNeeded('Hair and wardrobe tools use the inventory and looks in your save.', ['Story hairstyles', 'Equip item by hash', 'Remove shop items', 'Remove clothing', 'Fix weapon variants', 'Repair inventory'])}${gallery()}`
        : P.kind === 'editor' ? `${saveNeeded('The Outfit editor makes a look for a character in a loaded save.', ['Choose Lucia or Jason', 'Choose an outfit slot', 'Build a look in 3D', 'Wear, remove and recolour pieces', 'Save the outfit name and flags'])}${gallery()}` : gallery();
      return `${menus.wardrobe(P.kind)}<div class="wd-stage" id="wd-stage" role="tabpanel" aria-labelledby="wd-tab-${P.kind}">${body}</div>`;
    }
    function content() {
      if (P.tab === 'overview') return `<section class="title-card"><h1>Explore the editor</h1><p>The same editing menus, without a save. Browse catalogues here; save-dependent controls become available after you load a save.</p></section>${menus.home()}`;
      const label = sections.find(s => s[0] === P.tab)?.[1] || P.tab;
      return `<header class="section-head"><h2>${esc(label)}</h2><p class="note">Preview · no save selected. Browsing does not change saves.</p></header>
        ${P.tab === 'garage' ? garageContent() : P.tab === 'wardrobe' ? wardrobeContent() : source() ? gallery() : saveNeeded('These editing options use values from your save.', OPTIONS[P.tab] || [])}`;
    }
    function revealTabs(host) {
      for (const nav of host.querySelectorAll('[role="tablist"]')) {
        const selected = nav.querySelector('[aria-selected="true"]');
        if (!selected) continue;
        const box = nav.getBoundingClientRect(), item = selected.getBoundingClientRect();
        nav.scrollLeft += item.left < box.left ? item.left - box.left : item.right > box.right ? item.right - box.right : 0;
      }
    }
    function draw() {
      if (!root) return;
      const focus = root.querySelector('[data-ep-search]') === document.activeElement;
      const pos = focus ? document.activeElement.selectionStart : null;
      root.innerHTML = `<section data-ep-root class="ep"><header class="ep-heading"><div><span class="pill">${ic('eye')} Editor preview · read-only</span><p class="note">No save, sign-in or console connection required.</p></div><button class="btn quiet" data-ep-close>${ic('arrow-left')} Leave preview</button></header>
        ${P.tab !== 'overview' ? menus.sections(P.tab) : ''}<section class="ep-content" id="panel" ${P.tab === 'overview' ? '' : `role="tabpanel" aria-labelledby="tab-${P.tab}"`}>${content()}</section></section>`;
      revealTabs(root);
      const panel = active();
      panel.addEventListener('click', click);
      panel.addEventListener('keydown', tabKeys);
      panel.addEventListener('input', e => { if (!e.target.matches('[data-ep-search]')) return; P.q = e.target.value; P.limit = 48; draw(); });
      panel.addEventListener('change', e => { if (!e.target.dataset.epFilter) return; P[e.target.dataset.epFilter] = e.target.value; P.limit = 48; draw(); });
      if (focus) { const field = root.querySelector('[data-ep-search]'); field?.focus({preventScroll: true}); if (field && pos !== null) field.setSelectionRange(pos, pos); }
    }
    function reset() { P.q = ''; P.cat = ''; P.who = ''; P.group = ''; P.limit = 48; version++; dialog?.close(); }
    function navigate(action, data) {
      if (action === 'tab') {
        P.tab = data.tab;
        if (P.tab === 'wardrobe' && data.sub) P.kind = data.sub;
      } else if (action === 'ga-sub') P.garage = data.sub;
      else if (action === 'wd-sub') P.kind = data.sub;
      reset(); draw();
      const button = root.querySelector(`[data-act="${action}"][data-${action === 'tab' ? 'tab' : 'sub'}="${CSS.escape(action === 'tab' ? P.tab : action === 'ga-sub' ? P.garage : P.kind)}"]`);
      button?.focus({preventScroll: true});
    }
    function tabKeys(e) {
      const tab = e.target.closest('[role="tab"]'), nav = tab?.closest('[role="tablist"]');
      if (!tab || !nav || !['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(e.key)) return;
      e.preventDefault(); e.stopPropagation();
      const tabs = [...nav.querySelectorAll('[role="tab"]')], i = tabs.indexOf(tab);
      const rtl = getComputedStyle(nav).direction === 'rtl';
      const delta = (e.key === 'ArrowRight' ? 1 : -1) * (rtl ? -1 : 1);
      const next = e.key === 'Home' ? tabs[0] : e.key === 'End' ? tabs.at(-1) : tabs[(i + delta + tabs.length) % tabs.length];
      next?.click();
    }
    function click(e) {
      const b = e.target.closest('button'); if (!b) return;
      if (b.hasAttribute('data-ep-close')) { dialog?.close(); close(); return; }
      if (b.dataset.epTab) { P.tab = b.dataset.epTab; reset(); draw(); root.querySelector('.ep-section h2, .ep-intro h2')?.scrollIntoView({block: 'nearest'}); return; }
      if (b.hasAttribute('data-ep-group')) { P.group = b.dataset.epGroup; P.limit = 48; draw(); return; }
      if (b.hasAttribute('data-ep-category')) { P.cat = b.dataset.epCategory; P.limit = 48; draw(); return; }
      if (b.dataset.epKind) { P.kind = b.dataset.epKind; reset(); draw(); return; }
      if (b.hasAttribute('data-ep-more')) { const oldLimit = P.limit; P.limit += 48; draw(); root.querySelectorAll('[data-ep-item]')[oldLimit]?.focus({preventScroll: true}); return; }
      if (b.hasAttribute('data-ep-retry')) { cache.delete(source()); draw(); return; }
      if (b.dataset.epItem) inspect(records().find(r => r.id === b.dataset.epItem), b);
    }
    async function inspect(r, from) {
      if (!r) return;
      dialog?.close();
      const d = dialog = document.createElement('dialog'), token = ++version;
      d.className = 'dialog ep-dialog';
      d.setAttribute('aria-labelledby', 'ep-detail-title');
      const tags = r.raw.tags || r.raw.tg || [];
      d.innerHTML = `<div class="dialog-box stack"><div class="row"><span class="pill">Catalogue reference</span><button class="btn small quiet" data-ep-dismiss>Close</button></div><h2 id="ep-detail-title" data-no-i18n>${esc(r.name)}</h2><p class="note">${esc(r.cat || '')} · <code>${esc(r.id)}</code></p>
        ${r.raw.edition ? `<p>${esc(r.raw.edition)}${r.raw.garageLabel ? ' · ' + esc(r.raw.garageLabel) : ''}</p>` : ''}
        ${r.raw.note ? `<p class="note">${esc(r.raw.note)}</p>` : ''}
        ${r.raw.reason ? `<p>${esc(r.raw.reason)}</p>` : ''}${tags.length ? `<p class="note">Catalogue tags: ${esc(tags.join(', '))}. These describe source evidence, not ownership or compatibility.</p>` : ''}
        ${r.type === 'garment' && r.raw.inCatalogue === false ? '<p class="note">Reference garment; it is not offered as a standalone wardrobe item.</p>' : ''}
        ${r.type === 'vehicle' && (r.raw.crashWarn || r.raw.crashWarnSpec || r.raw.callable) ? `<p class="note">${esc(cache.get('cars').crashWarnText)}</p>` : ''}
        <p class="note">Whether this entry can be added, and any limits or edition requirements, depend on the loaded save. Previewing does not unlock or add it.</p>
        ${['vehicle', 'garment'].includes(r.type) ? '<button class="btn" data-ep-3d>View in 3D</button><p class="note">Loads a model on request, if one is available.</p>' : ''}
        ${r.type === 'property' ? `<h3>Property details</h3><p>${esc(r.raw.kind)}${r.raw.experimental ? ' · Experimental' : ''}${r.raw.storyGiven ? ' · Story property' : ''}</p><ul>${(r.raw.garages || []).map(g => `<li>${esc(g.garage)}${g.ambient ? ' · Parking' : ''}</li>`).join('')}</ul><p class="note">Ownership and unlocks need a save.</p>` : ''}
        ${r.type === 'outfit' ? `<h3>Outfit components</h3><ul>${(r.raw.kits || []).map(k => `<li data-no-i18n>${esc(cache.get('clothes')?.garments.find(g => g.id === k[0])?.readable || k[0])}</li>`).join('')}</ul>` : ''}
        ${r.type === 'vehicle' && cache.get('cars').standouts.some(s => s.model === r.model) ? `<h3>Standout and game variants</h3><ul>${cache.get('cars').standouts.filter(s => s.model === r.model).map(s => `<li>${esc(s.name)}${s.note ? ` — ${esc(s.note)}` : ''}</li>`).join('')}</ul>` : ''}
        ${r.type === 'vehicle' ? `<div data-ep-mods role="status">Loading modification reference…</div>${(r.raw.policeVariants || []).length ? `<h3>Police variants</h3><ul>${r.raw.policeVariants.map(v => `<li>${esc(v.label)}</li>`).join('')}</ul>` : ''}` : ''}</div>`;
      document.body.append(d);
      d.querySelector('[data-ep-dismiss]').onclick = () => d.close();
      d.addEventListener('close', () => { d.remove(); if (dialog === d) dialog = null; if (from.isConnected) from.focus({preventScroll: true}); }, {once: true});
      d.querySelector('[data-ep-3d]')?.addEventListener('click', async e => {
        const b = e.currentTarget; b.disabled = true;
        try { await view3d({kind: r.type, key: r.raw.mission || r.model || r.id, title: r.name, sub: r.cat || '', ...(Number.isInteger(r.raw.config) ? {config: String(r.raw.config)} : {})}, b); }
        catch { b.textContent = '3D preview unavailable. Try again'; }
        finally { b.disabled = false; }
      });
      d.showModal();
      if (r.type === 'vehicle') {
        const el = d.querySelector('[data-ep-mods]');
        try {
          const mods = await api('/api/garage/mods?model=' + encodeURIComponent(r.model));
          if (!d.isConnected || token !== version) return;
          const slots = mods.models?.[r.model] || [];
          el.innerHTML = `<h3>Modification reference</h3>${slots.length ? `<ul>${slots.map(s => `<li><details><summary>${esc(s.label || s.slot)} · ${(s.options || []).length} options</summary><ul>${(s.options || []).map(id => `<li data-no-i18n>${esc(mods.names?.[id] || '0x' + id.toUpperCase())}</li>`).join('')}</ul></details></li>`).join('')}</ul>` : '<p class="note">No modification options are listed for this model.</p>'}`;
        } catch { if (d.isConnected) el.textContent = 'Modification reference unavailable. Close and reopen to retry.'; }
      }
    }
    window.addEventListener('resize', () => { if (active()) revealTabs(root); });
    return {entry, mount, navigate};
  }};
})();

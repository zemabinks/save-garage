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
  window.SGEditorPreview = {create({api, esc, ic, sections, tasks, art, close, gear, view3d}) {
    const P = {tab: 'overview', kind: 'clothing', q: '', who: '', cat: '', limit: 48};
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
    const source = () => P.tab === 'garage' ? 'cars' : P.tab === 'ammo' ? 'gear' : P.tab === 'wardrobe' ? (P.kind === 'gear' ? 'gear' : 'clothes') : null;
    const paths = {cars: '/api/garage/catalog', clothes: '/api/garments', gear};
    const options = (values, chosen, label) => `<option value="">${esc(label)}</option>` + values.map(v => `<option value="${esc(v)}"${v === chosen ? ' selected' : ''}>${esc(v)}</option>`).join('');
    function records() {
      const data = cache.get(source());
      if (!data || data.error) return [];
      if (P.tab === 'garage') return data.catalogue.map(m => ({id: m.model, name: m.label || m.name || m.model, cat: m.class, who: [], text: `${m.name} ${m.model} ${m.reason || ''}`, raw: m, type: 'vehicle'}));
      if (P.tab === 'wardrobe' && P.kind !== 'gear') {
        return (P.kind === 'outfits' ? data.outfits : data.garments).map(g => ({id: g.id, name: g.readable || g.name || g.label, cat: g.cat || 'Outfits', who: Array.isArray(g.who) ? g.who : [g.who], text: `${g.id} ${g.label || ''} ${(g.tags || []).join(' ')}`, raw: g, type: P.kind === 'outfits' ? 'outfit' : 'garment'}));
      }
      return data.map(g => ({id: g.id, name: g.name, cat: g.cat || g.k, who: [...(g.c || '')].map(c => c === 'L' ? 'lucia' : c === 'J' ? 'jason' : ''), text: g.text, raw: g, type: 'gear'}));
    }
    function card(r) {
      const picture = r.type === 'vehicle' ? art.vehicles[r.raw.name] || art.vehicles[r.id] : null;
      const image = picture ? `<img loading="lazy" src="art/vehicles/${esc(picture[1])}" alt="">` : ic(r.type === 'vehicle' ? 'car' : r.type === 'gear' ? 'gun' : 'shirt');
      return `<button type="button" class="ep-card" data-ep-item="${esc(r.id)}"><span class="ep-picture${picture ? ' has-art' : ''}">${image}</span><span class="ep-card-copy"><strong data-no-i18n>${esc(r.name)}</strong><span class="note">${esc(r.cat || 'Catalogue item')}${r.who.length ? ' · ' + esc(r.who.join(' / ')) : ''}</span><span class="ep-card-link">Inspect ${ic('arrow-right')}</span></span></button>`;
    }
    function gallery() {
      const key = source(), data = cache.get(key);
      if (!data) { queueMicrotask(() => load(key, paths[key])); return '<p class="ep-message" role="status">Loading catalogue…</p>'; }
      if (data.error) return `<div class="ep-message" role="alert"><p>The catalogue could not be loaded.</p><button class="btn" data-ep-retry>Try again</button></div>`;
      const all = records(), categories = [...new Set(all.map(r => r.cat).filter(Boolean))].sort();
      const words = P.q.toLowerCase().trim().split(/\s+/).filter(Boolean);
      const filtered = all.filter(r => (!P.who || r.who.includes(P.who)) && (!P.cat || r.cat === P.cat) && words.every(w => `${r.name} ${r.text}`.toLowerCase().includes(w)));
      return `<div class="ep-filters"><label>Search catalogue<input type="search" data-ep-search value="${esc(P.q)}" placeholder="Name, item or model ID…"></label><label>Category<select data-ep-filter="cat">${options(categories, P.cat, 'All categories')}</select></label>${P.tab !== 'garage' ? `<label>Character<select data-ep-filter="who">${options(['lucia', 'jason'], P.who, 'Both characters')}</select></label>` : ''}</div>
        <p class="note" role="status" aria-live="polite">${filtered.length.toLocaleString()} of ${all.length.toLocaleString()} catalogue entries${filtered.length > P.limit ? ` · showing ${P.limit}` : ''}. Ownership and save compatibility need a save.</p>
        <div class="ep-grid">${filtered.slice(0, P.limit).map(card).join('')}</div>${!filtered.length ? '<p class="ep-message">No matches. Try another name or clear the filters.</p>' : ''}
        ${filtered.length > P.limit ? '<button class="btn ep-more" data-ep-more>Show more</button>' : ''}`;
    }
    function content() {
      if (P.tab === 'overview') return `<div class="ep-intro"><span class="eyebrow">A look around the workshop</span><h2>Find your next upgrade.</h2><p>Explore the catalogues and see what each editing section offers. Load a save when you’re ready to make changes.</p></div><div class="ep-tasks">${tasks.map(t => `<button class="ep-task" data-ep-tab="${t[4]}">${ic(t[3])}<span><strong>${esc(t[1])}</strong><span class="note">${esc(t[2])}</span></span>${ic('arrow-right')}</button>`).join('')}</div><p class="note">All editing sections are available in the navigation. Your balances, progress, owned items and raw save data appear only after you load a save.</p>`;
      const label = sections.find(s => s[0] === P.tab)?.[1] || P.tab;
      const tools = OPTIONS[P.tab] || [];
      return `<header class="ep-section"><h2>${esc(label)}</h2><p class="note">${source() ? 'Explore the catalogue below. ' : ''}Load a save to see its current values and which changes it supports.</p></header>
        <details class="ep-options"${source() ? '' : ' open'}><summary>Editing options in this section</summary><ul>${tools.map(t => `<li>${esc(t)}</li>`).join('')}</ul></details>
        ${P.tab === 'wardrobe' ? `<div class="ep-kinds" aria-label="Wardrobe catalogue">${[['clothing','Clothing, hair and tattoos'],['outfits','Outfits'],['gear','Weapons and gear']].map(([k,l]) => `<button class="btn small ${P.kind === k ? 'primary' : 'quiet'}" data-ep-kind="${k}" aria-pressed="${P.kind === k}">${l}</button>`).join('')}</div>` : ''}
        ${source() ? gallery() : '<div class="ep-message"><p>These tools work with values from your save.</p><p class="note">The preview lists their purpose; it does not invent character data or progress. You can keep exploring the catalogues without connecting.</p><button class="btn" data-ep-tab="garage">Browse vehicles</button><button class="btn quiet" data-ep-tab="wardrobe">Browse clothing</button></div>'}`;
    }
    function draw() {
      if (!root) return;
      const focus = root.querySelector('[data-ep-search]') === document.activeElement;
      const pos = focus ? document.activeElement.selectionStart : null;
      root.innerHTML = `<section data-ep-root class="ep"><header class="ep-heading"><div><span class="pill">${ic('eye')} Editor preview · read-only</span><h1>Explore the editor</h1><p class="note">No save, sign-in or console connection required. Previewing does not change saves.</p></div><button class="btn quiet" data-ep-close>${ic('arrow-left')} Leave preview</button></header>
        <nav class="ep-nav" aria-label="Preview sections">${sections.map(([id,label,icon]) => `<button data-ep-tab="${id}" aria-current="${P.tab === id ? 'page' : 'false'}">${ic(icon)}${esc(label)}</button>`).join('')}</nav><div class="ep-content">${content()}</div></section>`;
      const panel = active();
      panel.addEventListener('click', click);
      panel.addEventListener('input', e => { if (!e.target.matches('[data-ep-search]')) return; P.q = e.target.value; P.limit = 48; draw(); });
      panel.addEventListener('change', e => { if (!e.target.dataset.epFilter) return; P[e.target.dataset.epFilter] = e.target.value; P.limit = 48; draw(); });
      if (focus) { const field = root.querySelector('[data-ep-search]'); field?.focus({preventScroll: true}); if (field && pos !== null) field.setSelectionRange(pos, pos); }
    }
    function reset() { P.q = ''; P.cat = ''; P.who = ''; P.limit = 48; version++; dialog?.close(); }
    function click(e) {
      const b = e.target.closest('button'); if (!b) return;
      if (b.hasAttribute('data-ep-close')) { dialog?.close(); close(); return; }
      if (b.dataset.epTab) { P.tab = b.dataset.epTab; reset(); draw(); root.querySelector('.ep-section h2, .ep-intro h2')?.scrollIntoView({block: 'nearest'}); return; }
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
        ${r.raw.reason ? `<p>${esc(r.raw.reason)}</p>` : ''}${tags.length ? `<p class="note">Catalogue tags: ${esc(tags.join(', '))}. These describe source evidence, not ownership or compatibility.</p>` : ''}
        ${r.type === 'garment' && !r.raw.inCatalogue ? '<p class="note">Reference garment; it is not offered as a standalone wardrobe item.</p>' : ''}
        ${r.type === 'vehicle' && (r.raw.crashWarn || r.raw.crashWarnSpec || r.raw.callable) ? `<p class="note">${esc(cache.get('cars').crashWarnText)}</p>` : ''}
        <p class="note">Whether this entry can be added, and any limits or edition requirements, depend on the loaded save. Previewing does not unlock or add it.</p>
        ${['vehicle', 'garment'].includes(r.type) ? '<button class="btn" data-ep-3d>View in 3D</button><p class="note">Loads a model on request, if one is available.</p>' : ''}
        ${r.type === 'outfit' ? `<h3>Outfit components</h3><ul>${(r.raw.kits || []).map(k => `<li data-no-i18n>${esc(cache.get('clothes')?.garments.find(g => g.id === k[0])?.readable || k[0])}</li>`).join('')}</ul>` : ''}
        ${r.type === 'vehicle' && cache.get('cars').standouts.some(s => s.model === r.id) ? `<h3>Standout and game variants</h3><ul>${cache.get('cars').standouts.filter(s => s.model === r.id).map(s => `<li>${esc(s.name)}${s.note ? ` — ${esc(s.note)}` : ''}</li>`).join('')}</ul>` : ''}
        ${r.type === 'vehicle' ? `<div data-ep-mods role="status">Loading modification reference…</div>${(r.raw.policeVariants || []).length ? `<h3>Police variants</h3><ul>${r.raw.policeVariants.map(v => `<li>${esc(v.label)}</li>`).join('')}</ul>` : ''}` : ''}</div>`;
      document.body.append(d);
      d.querySelector('[data-ep-dismiss]').onclick = () => d.close();
      d.addEventListener('close', () => { d.remove(); if (dialog === d) dialog = null; if (from.isConnected) from.focus({preventScroll: true}); }, {once: true});
      d.querySelector('[data-ep-3d]')?.addEventListener('click', async e => {
        const b = e.currentTarget; b.disabled = true;
        try { await view3d({kind: r.type, key: r.id, title: r.name, sub: r.cat || ''}, b); }
        catch { b.textContent = '3D preview unavailable. Try again'; }
        finally { b.disabled = false; }
      });
      d.showModal();
      if (r.type === 'vehicle') {
        const el = d.querySelector('[data-ep-mods]');
        try {
          const mods = await api('/api/garage/mods?model=' + encodeURIComponent(r.id));
          if (!d.isConnected || token !== version) return;
          const slots = mods.models?.[r.id] || [];
          el.innerHTML = `<h3>Modification reference</h3>${slots.length ? `<ul>${slots.map(s => `<li><details><summary>${esc(s.label || s.slot)} · ${(s.options || []).length} options</summary><ul>${(s.options || []).map(id => `<li data-no-i18n>${esc(mods.names?.[id] || '0x' + id.toUpperCase())}</li>`).join('')}</ul></details></li>`).join('')}</ul>` : '<p class="note">No modification options are listed for this model.</p>'}`;
        } catch { if (d.isConnected) el.textContent = 'Modification reference unavailable. Close and reopen to retry.'; }
      }
    }
    return {entry, mount};
  }};
})();

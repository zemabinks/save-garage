// Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
// NPC clothes (1.65.0, npcclothesui; renamed from "Other Clothing Items" in 1.66.0 npcclothesname): a view inside Browse (lane D's private file, mounted and shown by
// browse.js) that lists EVERY garment in the 3D export's manifest, not just the per-character wardrobe split: the
// pieces other characters wear are here too. The catalogue is the page's own parsed manifest
// (host.models3d().manifest.items[who], built from the export's garments_by_item), so nothing new is fetched and the
// same 3D the wardrobe draws is reused: hovering or picking a tile previews that garment on the model through the
// shared viewer (item:preview), and a tile whose manifest file is missing shows a clean placeholder instead of a
// broken view. A friendly filter per manifest slot, a Lucia / Jason / Both character filter and the text search
// (ui/garmentsearch.js) narrow 6000+ pieces, drawn through a windowed grid so the list stays smooth.
//
// Trying one on, or pasting any item code with "Add any item", reuses the builder's item:try flow: it writes through
// the Outfit editor's existing allowUnwritten override (outfiteditor.py), as an 'unwritten_garment', honouring the
// engine's own gates (bad_state, not_compatible, not_shown on Xbox, hides_outfit). It works for a hash the catalogue
// does not even hold: the preview is then a placeholder, but the apply still goes through the same gated path. This
// file never writes to a save itself.
//
// 1.70.0: the same view is the Police section, over police-list.js (create's opts.police): whole uniforms on top, then
// the police pieces of the character that is dressed, by group. What it puts on goes the same way.
export const NAME = 'browse-other';
export const LANE = 'D';
// a manifest slot -> the friendly filter it falls under. Anything not named (head, lashes, eyes, teeth, brows, the
// body and body-hair slots, and any new slot) falls under 'other', so the mapping covers every slot value.
const SLOT_OF = Object.freeze({top: 'tops', bottom: 'bottoms', feet: 'shoes', outer: 'outerwear', hat: 'hats',
  full: 'full', neck: 'neck', gloves: 'gloves', mask: 'masks', watch: 'watches', bracelet: 'bracelets',
  accessory: 'accessories', hair: 'hair', beard: 'beards'});
export function filterOf(slot) { return SLOT_OF[String(slot || '')] || 'other'; }
// forcelocalscope-166: a garment that carries its own body skin or dresses the whole ped. These are a body/skin
// piece (the manifest's kind==='body', so item.body), body hair, legs-that-are-skin, or a "Full outfits" one-piece
// (slot 'full'). Forcing one resets the character's own face and torso (a full-ped garment overrides the rendered
// ped, and a body-skin drawable mismatches the custom body), so it stays behind the outfit's Experimental "allow
// pieces the game hasn't given" switch instead of forcing by default like ordinary clothing. Classified from the 3D
// manifest item (its body/kind flag and raw slot word, 'body upper'/'body_lower'/'body_hair' in any delimiter form).
export function skinOrFull(item) {
  if (!item) return false;
  const slot = String(item.slot || '');
  return item.body === true || slot === 'full' || /^body/i.test(slot);
}
// the filter chips, in order: [key, English label, sprite icon]
export const SLOT_FILTERS = Object.freeze([
  ['all', 'All', 'grid'], ['tops', 'Tops', 'shirt'], ['bottoms', 'Bottoms', 'pants'], ['shoes', 'Shoes', 'shoe'],
  ['outerwear', 'Outerwear', 'hanger'], ['hats', 'Hats', 'hat'], ['full', 'Full outfits', 'hanger'],
  ['neck', 'Neck', 'tag'], ['gloves', 'Gloves', 'tag'], ['masks', 'Masks', 'tag'], ['watches', 'Watches', 'gem'],
  ['bracelets', 'Bracelets', 'gem'], ['accessories', 'Accessories', 'gem'], ['hair', 'Hair', 'scissors'],
  ['beards', 'Beards', 'scissors'], ['other', 'Other', 'bag']]);
// the Police section's groups (police-list.js PIECES)
export const POLICE_FILTERS = Object.freeze([
  ['all', 'All', 'grid'], ['hats', 'Hats', 'hat'], ['masks', 'Masks', 'tag'], ['vests', 'Vests and armor', 'armour'], ['belts', 'Belts and badges', 'tag'],
  ['tops', 'Shirts', 'shirt'], ['bottoms', 'Pants', 'pants'], ['boots', 'Boots', 'shoe'], ['gloves', 'Gloves', 'tag'], ['glasses', 'Glasses', 'glasses'],
  ['watches', 'Watches', 'gem']]);
const CHARS = Object.freeze([['lucia', 'Lucia'], ['jason', 'Jason'], ['both', 'Both characters']]);
export const LIMIT_MSG = Object.freeze({
  bad_state: 'The game has no wearable state for this on your character.',
  not_compatible: 'Made for another character. A PS5 may drop it from a saved outfit.',
  not_shown: 'Your Xbox save never shows this one.',
  hides_outfit: 'This one can’t be written to your save.',
  garment_dropped: 'This one can’t be written to your save.',
  unverified_garment: 'Turn on Experimental options to write this one.',
  unowned_garment: 'Turn on Experimental options to write this one.',
  unwritten_garment: 'Turn on Experimental options to write this one.'});
export const HEX8 = /^[0-9a-f]{8}$/;
// npcpanelredesign-168: the same generous metric as the "Your wardrobe" grid (browse.js GRID), so the two tabs size
// their tiles the same: ~2-3 across depending on width, a square studio thumbnail over two lines of text.
const TILE_MIN = 112, TILE_GAP = 12, BUFFER = 2;     // grid metrics (a tile is square plus its text)
const escHtml = s => String(s ?? '').replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
const icon = (name, cls = '') => `<svg class="icon${cls ? ' ' + cls : ''}" aria-hidden="true"><use href="#i-${name}"/></svg>`;

// pure: build the catalogue for one character from a parsed manifest (host.models3d().manifest). Every garment the
// manifest holds for that character, body and face pieces included, each with its raw slot and whether a 3D file is
// there. Exported for the tests (they mock a tiny manifest).
// names is the optional shipped names index (npcNames(), item_id hex -> {name, cat}). npcnameflip-168: the curated
// human name from that index wins (nm), because a garment's own g.n is the raw model code (garment_s01_... ) for
// thousands of NPC pieces and reads worse than the shipped name; g.n is the fallback when the index has no entry, and
// the hash (id) is the last resort. The hash still shows as the small secondary line. Without an index (as the tests
// call it) the name falls back to g.n, then the hash, exactly as before.
export function catalogFrom(manifest, who, names) {
  const items = manifest && manifest.items && manifest.items[who] ? manifest.items[who] : {};
  const idx = names && typeof names === 'object' ? names : null;
  const out = [];
  for (const id of Object.keys(items)) {
    if (!HEX8.test(id)) continue;
    const g = items[id] || {};
    const gn = typeof g.n === 'string' && g.n ? g.n : '';
    const nm = idx && idx[id] && typeof idx[id].name === 'string' && idx[id].name ? idx[id].name : '';
    out.push({id, who, slot: String(g.slot || ''), filter: filterOf(g.slot), body: g.body === true,
      name: nm || gn || id, hasModel: !!(g.src && g.src.web)});
  }
  out.sort((a, b) => (a.name < b.name ? -1 : a.name > b.name ? 1 : a.id < b.id ? -1 : 1));
  return out;
}

// npcclothesnames-166: the shipped names index (ui/wardrobe/npc-names.json, item_id hex -> {name, cat}), so a tile
// shows a real item name instead of its 8-hex hash. Lazy-loaded once the first time an NPC-clothes view opens, parsed
// once and cached at module scope (both mounts, the new Wardrobe panel and the classic Outfit editor, share it) for
// O(1) lookup by id. Fetched relative to this module (the bundled offline asset the app and the demo both serve from
// ui/), never from the network. A failure just leaves the hashes showing.
let NAMES = null, namesPending = null;
export function npcNames() { return NAMES; }
export function loadNames() {
  if (NAMES) return Promise.resolve(NAMES);
  if (namesPending) return namesPending;
  if (typeof fetch === 'undefined' || typeof import.meta === 'undefined') { NAMES = {}; return Promise.resolve(NAMES); }
  let url;
  try { const base = new URL(import.meta.url); url = new URL('./npc-names.json' + base.search, base).href; }
  catch { NAMES = {}; return Promise.resolve(NAMES); }
  namesPending = fetch(url, {credentials: 'omit', referrerPolicy: 'no-referrer', cache: 'force-cache'})
    .then(r => (r && r.ok ? r.json() : {}))
    .then(j => { NAMES = j && typeof j === 'object' ? j : {}; namesPending = null; return NAMES; })
    .catch(() => { NAMES = {}; namesPending = null; return NAMES; });
  return namesPending;
}

// pure: the Police section's catalogue for one character: [piece, who, state, group, name, worn by] rows as catalogFrom's
export function policeFrom(pieces, manifest, who) {
  const items = manifest && manifest.items && manifest.items[who] ? manifest.items[who] : {};
  return pieces.filter(p => p[1] === who && HEX8.test(p[0])).map(([id, w, state, group, name, worn]) => {
    const g = items[id] || {};
    return {id, who: w, state, slot: String(g.slot || ''), filter: group, body: false, name, worn, hasModel: !!(g.src && g.src.web)};
  }).sort((a, b) => b.hasModel - a.hasModel);     // the ones with a picture first, else in the list's order
}

export function create(ctx = {}, opts = {}) {
  const POLICE = opts.police || null, FILTERS = POLICE ? POLICE_FILTERS : SLOT_FILTERS;
  const SLOT_INFO = new Map(FILTERS.map(([key, label, glyph]) => [key, {label, glyph}]));
  const bus = ctx.bus, host = ctx.host || {};
  const esc = typeof ctx.esc === 'function' ? ctx.esc : escHtml;
  const tr = (s, ...a) => (typeof ctx.t === 'function' ? ctx.t(s, ...a) : String(s).replace(/\{(\d+)\}/g, (m, i) => a[i] ?? m));
  const emit = (n, d) => { try { return bus?.emit(n, d); } catch { return 0; } };
  const search = () => (typeof window !== 'undefined' ? window.SGSearch : globalThis.SGSearch) || null;
  // onescroll-168: scroller is the panel root (.wdx-oc) itself, so the chrome and the tile grid scroll as ONE region
  // with no nested scroll strip; gridBox wraps the windowed rows and carries the full-list height.
  let el = null, box = null, scroller = null, gridBox = null, spaceEl = null, offs = [], active = false;
  let cat = {lucia: null, jason: null}, filter = 'all', charFilter = null, q = '', list = [], lay = null, raf = 0, previewId = null;
  let addHash = '', aliases = null;
  // npcwearmerge-168: the NPC pieces the user has tapped on here, per character (a growing set). Reconciled against what
  // the builder actually has on, so a piece knocked off by a same-slot pick drops out of the set too.
  // One set for the NPC clothes and the Police section, so neither forgets what the other put on.
  const picked = ctx.npcPicked || (ctx.npcPicked = {lucia: new Set(), jason: new Set()});

  const curWho = () => { try { const w = ctx.store?.get().who; if (w) return w; } catch { /* the page's then */ } return typeof host.who === 'function' ? host.who() : 'lucia'; };
  function models() { try { return host.models3d?.() || {}; } catch { return {}; } }
  const manifest = () => models().manifest || null;
  function catalogue(who) {
    if (cat[who]) return cat[who];
    const m = manifest();
    cat[who] = POLICE ? policeFrom(POLICE.PIECES, m, who) : m ? catalogFrom(m, who, NAMES) : [];
    return cat[who];
  }
  function drawable(id, who) {
    try { const m = manifest(); if (m && m.items && m.items[who] && m.items[who][id] && m.items[who][id].src && m.items[who][id].src.web) return true; } catch { /* none */ }
    try { if (ctx.data && ctx.data.item && ctx.data.item(id, who)) return true; } catch { /* none */ }
    return false;
  }
  function thumb(id, who) { try { return (ctx.data && ctx.data.thumb && ctx.data.thumb(id, who)) || null; } catch { return null; } }

  // the pieces on view now: the character filter, the slot filter and the search, over the full catalogue
  function recompute() {
    const want = charFilter || curWho();
    let src = want === 'both' ? [...catalogue('lucia'), ...catalogue('jason')] : catalogue(want).slice();
    if (filter !== 'all') src = src.filter(e => e.filter === filter);
    const S = search(), compiled = q && S ? S.compile(q, {partial: true}) : null;
    const code = /^(?:0x)?([a-f0-9]{8})$/i.exec(q.trim());
    if (code) src = src.filter(e => e.id === code[1].toLowerCase());
    else if (/^[a-z0-9]+_[a-z0-9_]+$/i.test(q.trim())) {
      const key = q.trim().toLowerCase();
      src = src.filter(e => [e.name, e.slot, ...(Array.isArray(aliases?.[e.id]) ? aliases[e.id] : [])]
        .some(word => String(word).toLowerCase().includes(key)));
    } else if (compiled) {
      src = src.filter(e => {
        if (!e.search) {
          const extra = aliases?.[e.id], label = SLOT_INFO.get(e.filter).label;
          const words = [e.name, e.id, e.worn || '', e.slot, e.who, label, tr(label)];
          if (Array.isArray(extra)) words.push(...extra);
          e.search = S.prep(words);
        }
        return compiled.test(e.search);
      });
    }
    list = src;
  }
  function counts() {
    const want = charFilter || curWho();
    const src = want === 'both' ? [...catalogue('lucia'), ...catalogue('jason')] : catalogue(want);
    const by = {all: src.length};
    for (const e of src) by[e.filter] = (by[e.filter] || 0) + 1;
    return by;
  }

  // ---- the windowed grid: only the rows in view are in the DOM, so thousands of tiles stay smooth ----
  // onescroll-168: the grid's own width drives the column count (the scroller is now the whole panel, chrome included).
  function metrics() {
    const w = (gridBox && gridBox.clientWidth) || (scroller && scroller.clientWidth) || 320;
    const font = parseFloat(getComputedStyle(scroller).fontSize) || 16;
    const min = Math.max(TILE_MIN, 6.75 * font);
    const cols = Math.max(1, Math.floor((w + TILE_GAP) / (min + TILE_GAP)));
    const tileW = Math.floor((w - (cols - 1) * TILE_GAP) / cols);
    const caption = Math.ceil(5.5 * font);
    // The phone drawer can be shorter than a square thumbnail plus text.
    // Keep the picture square and reserve room for the name and code.
    const pic = document.documentElement.dataset.design === 'zema' && scroller.clientHeight
      ? Math.min(tileW, Math.max(Math.ceil(4 * font), scroller.clientHeight - caption - 8)) : tileW;
    const rowH = pic + caption + TILE_GAP;
    const rows = Math.ceil(list.length / cols);
    return {cols, tileW, pic, rowH, rows, height: rows * rowH};
  }
  // Clip a single cell, measured in sheet pixels. A real image reports load
  // failures for the same fallback as a standalone thumbnail. The sheet's
  // coordinates always run left to right, including in an RTL layout.
  function spriteStyle(th) {
    const {x, y, w, h, sw, sh} = th;
    if (![x, y, w, h, sw, sh].every(Number.isFinite) || w <= 0 || h <= 0 ||
        x < 0 || y < 0 || x + w > sw || y + h > sh) return '';

    return `position:absolute; max-inline-size:none; max-block-size:none; object-fit:fill;
      inline-size:${sw / w * 100}%; block-size:${sh / h * 100}%;
      inset-inline-start:${-x / w * 100}%; inset-block-start:${-y / h * 100}%;`;
  }
  function picture(e) {
    const th = e.hasModel ? thumb(e.id, e.who) : null;
    const sprite = th && th.sheet ? spriteStyle(th) : '';
    const glyph = e.hasModel ? SLOT_INFO.get(e.filter)?.glyph || 'cube' : 'eyeoff';
    const url = sprite ? th.sheet : th?.url;
    if (!url) return `<span class="wdx-oc-pic wdx-is-ph">${icon(glyph, 'wdx-oc-ic')}</span>`;
    const img = `<img src="${esc(url)}" alt="" loading="lazy" decoding="async" draggable="false" width="256" height="256" data-fallback="${glyph}" style="${sprite}">`;
    return `<span class="wdx-oc-pic">${sprite ? `<span class="wdx-oc-cell" dir="ltr" style="overflow:hidden">${img}</span>` : img}</span>`;
  }
  function tileHtml(e) {
    const label = e.name === e.id ? tr(SLOT_INFO.get(e.filter).label) : e.name;
    const no3d = e.hasModel ? '' : `<span class="wdx-oc-pill">${icon('eyeoff')}<span>${esc(tr('No 3D'))}</span></span>`;
    return `<button type="button" class="wdx-oc-tile${previewId === e.id ? ' wdx-is-preview' : ''}" role="gridcell" data-wdx-oc-try data-wdx-id="${esc(e.id)}" data-wdx-who="${esc(e.who)}" title="${esc(tr('Try on'))}: ${esc(e.name)}" data-no-i18n>
      <span class="wdx-oc-picwrap">${picture(e)}<span class="wdx-oc-badges">${no3d}</span><span class="wdx-oc-on">${icon('check')}</span></span>
      <span class="wdx-oc-txt"><span class="wdx-oc-name" data-no-i18n>${esc(label)}</span><span class="wdx-oc-hash" dir="ltr" data-no-i18n>${esc(POLICE ? e.worn || tr('Police outfit') : e.id)}</span></span>
      <span class="wdx-oc-limit" data-wdx-oc-limit hidden></span>
    </button>`;
  }
  // onescroll-168: the grid is virtualised against the OUTER panel scroller (.wdx-oc), not a dedicated scroll box. The
  // window of visible rows is worked out from how far the grid's own top has passed the top of the panel's viewport
  // (live rects, so the chrome's height above the grid is accounted for automatically), and the panel's visible height.
  // So only the rows on screen are ever in the DOM even though the chrome and the grid share one smooth scroll.
  function paint(renew = false) {
    if (!spaceEl || !scroller || typeof document === 'undefined') return;
    const previous = lay;
    lay = metrics();
    const reset = renew || previous?.cols !== lay.cols || previous?.rowH !== lay.rowH;
    if (reset) {
      spaceEl.style.blockSize = lay.height + 'px';
      spaceEl.style.setProperty('--wdx-oc-picture', lay.pic + 'px');
      spaceEl.setAttribute('aria-rowcount', lay.rows);
      spaceEl.setAttribute('aria-colcount', lay.cols);
    }
    const sTop = scroller.getBoundingClientRect().top, gTop = spaceEl.getBoundingClientRect().top;
    const above = Math.max(0, sTop - gTop), h = scroller.clientHeight || 600;
    const first = Math.max(0, Math.floor(above / lay.rowH) - BUFFER);
    const last = Math.min(lay.rows - 1, Math.ceil((above + h) / lay.rowH) + BUFFER);
    // Keep overlapping rows (and a focused row) attached. Replacing the whole
    // grid on every wheel tick dropped keyboard focus and restarted image loads.
    const focused = spaceEl.contains(document.activeElement) ? document.activeElement : null;
    let changed = false;
    for (const row of Array.from(spaceEl.children)) {
      const r = Number(row.dataset.ocRow);
      if (reset || ((r < first || r > last) && !row.contains(focused))) {
        row.remove();
        changed = true;
      }
    }
    let next = spaceEl.firstElementChild;
    if (next && Number(next.dataset.ocRow) < first) next = next.nextElementSibling;
    for (let r = first; r <= last; r++) {
      if (next && Number(next.dataset.ocRow) === r) { next = next.nextElementSibling; continue; }
      const row = document.createElement('div');
      row.className = 'wdx-oc-row';
      row.setAttribute('role', 'row');
      row.setAttribute('aria-rowindex', r + 1);
      row.dataset.ocRow = r;
      row.style.cssText = `transform: translateY(${r * lay.rowH}px); block-size: ${lay.rowH - TILE_GAP}px; --wdx-oc-cols: ${lay.cols};`;
      let html = '';
      for (let c = 0; c < lay.cols; c++) { const i = r * lay.cols + c; if (i < list.length) html += tileHtml(list[i]); }
      row.innerHTML = html;
      spaceEl.insertBefore(row, next);
      changed = true;
    }
    if (changed) markWorn();
    if (reset && focused) {
      const {wdxId, wdxWho} = focused.dataset;
      const replacement = Array.from(spaceEl.querySelectorAll('[data-wdx-oc-try]')).find(t =>
        t.dataset.wdxId === wdxId && t.dataset.wdxWho === wdxWho);
      replacement?.focus({preventScroll: true});
    }
  }
  function schedule() { if (raf || typeof requestAnimationFrame === 'undefined') return; raf = requestAnimationFrame(() => { raf = 0; paint(); }); }
  // onescroll-168: on a category/character/search change, scroll the panel so the first results sit at the top of the
  // view (the category cards stay just above), instead of leaving the user stranded deep in the old, longer list.
  function toResults() {
    if (!scroller || !spaceEl) return;
    const gTopContent = spaceEl.getBoundingClientRect().top - scroller.getBoundingClientRect().top + scroller.scrollTop;
    scroller.scrollTop = Math.max(0, gTopContent - 8);
  }
  function draw() {
    if (!box) return;
    drawFilters();
    recompute();
    drawSets();
    const empty = box.querySelector('[data-wdx-oc-empty]'), loading = box.querySelector('[data-wdx-oc-loading]');
    const m = models(), ready = !!POLICE || !!m.manifest, failed = !ready && !!(m.failed || m.error);
    if (loading) loading.hidden = ready || failed;
    const error = box.querySelector('[data-wdx-oc-error]');
    if (error) error.hidden = !failed;
    if (empty) empty.hidden = !(ready && !list.length);
    const matches = box.querySelector('[data-wdx-oc-matches]');
    matches.parentElement.hidden = document.documentElement.dataset.design !== 'zema' || !ready;
    matches.hidden = !ready;
    const text = list.length === 0 ? tr('No matches') : list.length === 1 ? tr('1 match') : tr('{0} matches').replace('{0}', String(list.length));
    if (matches.textContent !== text) matches.textContent = text;
    syncWear();
    paint(true);
  }
  function drawFilters() {
    const by = counts(), fbar = box.querySelector('[data-wdx-oc-filters]');
    // The character catalogues have different categories. Never keep a hidden
    // filter selected after switching to a character without that category.
    if (by.all && !by[filter]) filter = 'all';
    const group = box.querySelector('[data-wdx-oc-category]');
    group.hidden = document.documentElement.dataset.design !== 'zema' || !by.all;
    fbar.hidden = group.hidden ? !by.all : group.getAttribute('aria-expanded') !== 'true';
    group.querySelector('[data-wdx-oc-label]').textContent = tr(SLOT_INFO.get(filter).label);
    const html = FILTERS.filter(([k]) => k === 'all' || by[k]).map(([k, label, ic]) =>
      `<button type="button" class="wdx-oc-chip${filter === k ? ' wdx-is-on' : ''}" data-wdx-oc-filter="${k}" aria-pressed="${filter === k}">${icon(ic)}<span>${esc(tr(label))}</span><span class="wdx-oc-n" data-no-i18n>${by[k] || 0}</span></button>`).join('');
    if (fbarMarkup !== html) {
      const current = fbar.contains(document.activeElement) && document.activeElement.dataset.wdxOcFilter;
      fbar.innerHTML = fbarMarkup = html;
      if (current && !fbar.hidden) (fbar.querySelector(`[data-wdx-oc-filter="${current}"]`) || fbar.firstElementChild)?.focus({preventScroll: true});
    }
    const cbar = box.querySelector('[data-wdx-oc-chars]'), want = charFilter || curWho();
    if (cbar) for (const b of cbar.querySelectorAll('[data-wdx-oc-char]')) {
      const on = b.dataset.wdxOcChar === want; b.setAttribute('aria-pressed', String(on)); b.classList.toggle('wdx-is-on', on);
    }
  }
  let fbarMarkup = '';
  function showCategories(open) {
    const group = box.querySelector('[data-wdx-oc-category]');
    group.setAttribute('aria-expanded', String(open));
    box.querySelector('[data-wdx-oc-filters]').hidden = !open;
    if (!open) group.focus({preventScroll: true});
    group.scrollIntoView({block: 'nearest'});
    schedule();
  }

  // ---- the Police section's uniforms: a card each, four of its pieces as its picture; one press dresses the character ----
  const setsNow = () => (POLICE ? POLICE.SETS.filter(s => s[1] === curWho()) : []);
  function cellHtml(id, who) {
    const th = thumb(id, who), sprite = th && th.sheet ? spriteStyle(th) : '';
    return th && th.url ? `<span class="wdx-oc-mini"><img src="${esc(th.url)}" alt="" loading="lazy" decoding="async" draggable="false" width="128" height="128"></span>`
      : sprite ? `<span class="wdx-oc-mini"><span class="wdx-oc-cell" style="background-image: url(&quot;${esc(th.sheet)}&quot;); ${sprite}"></span></span>` : '';
  }
  // the pieces that say most about a uniform, first
  const LEAD = ['vests', 'tops', 'hats', 'bottoms', 'boots', 'belts'];
  function leadOf(kits, who) {
    const g = Object.fromEntries(POLICE.PIECES.filter(p => p[1] === who).map(p => [p[0], p[3]]));
    return LEAD.map(k => (kits.find(([id]) => g[id] === k) || [])[0]).filter(Boolean);
  }
  function drawSets() {
    const wrap = box.querySelector('[data-wdx-oc-sets]');
    if (!wrap) return;
    const S = search(), compiled = q && S ? S.compile(q, {partial: true}) : null;
    const sets = filter === 'all' ? setsNow().filter(([, , name]) => !compiled || compiled.test([name, tr(name)])) : [];
    wrap.hidden = !sets.length;
    // a piece without a 3D model can't be drawn: the card says how many, so the 3D view never looks like it lost them
    const no3d = noModels();
    wrap.querySelector('[data-wdx-oc-setlist]').innerHTML = sets.map(([id, who, name, kits]) => {
      const lost = no3d ? kits.filter(([k]) => no3d.has(k)).length : 0;
      const pics = leadOf(kits, who).map(k => cellHtml(k, who)).filter(Boolean).slice(0, 4).join('');
      return `<li><button type="button" class="wdx-oc-set" data-wdx-oc-set="${esc(id)}" aria-pressed="false"><span class="wdx-oc-setpic" aria-hidden="true">${pics || icon('armour', 'wdx-oc-ic')}</span>
        <span class="wdx-oc-settxt"><span class="wdx-oc-name">${esc(tr(name))}</span><span class="wdx-oc-hash">${esc(tr('{0} pieces', kits.length))}</span>${lost ? `<span class="wdx-oc-hash">${esc(tr('{0} not shown in 3D', lost))}</span>` : ''}</span><span class="wdx-oc-on">${icon('check')}</span></button></li>`;
    }).join('');
    markSets();
  }
  // the dressed character's police pieces without a 3D model; null while the list of models isn't there
  function noModels() {
    if (!manifest()) return null;
    return new Set((cat[curWho()] || []).filter(p => !p.hasModel).map(p => p.id));
  }
  function markSets() {
    if (!POLICE || !box) return;
    const on = new Set(wornKits(curWho()).map(k => k[0]));
    // the one worn whole; of two (the plain SWAT outfit is part of the full gear) the fuller one
    const best = POLICE.SETS.filter(s => s[1] === curWho() && s[3].every(([id]) => on.has(id))).sort((a, b) => b[3].length - a[3].length)[0];
    for (const b of box.querySelectorAll('[data-wdx-oc-set]')) {
      const all = !!best && best[0] === b.dataset.wdxOcSet;
      b.setAttribute('aria-pressed', String(all)); b.classList.toggle('wdx-is-worn', all);
    }
  }
  function wearUniform(id) {
    const s = POLICE.SETS.find(x => x[0] === id);
    if (!s || !ctx.looks || typeof ctx.looks.wear !== 'function') return;
    const [, who, name, kits] = s;
    previewOff();
    picked[who] = new Set([...(picked[who] || []), ...kits.map(k => k[0])]);
    ctx.looks.wear({id: `police:${id}`, who, source: 'story', name: tr(name), outfit: {who, kits, allowUnwritten: true, untested: true}});
  }

  // reflect the builder's outcome for pieces on view: a refused or experimental tried-on piece shows its honest line
  function markWorn() {
    if (!box || !ctx.builder || typeof ctx.builder.status !== 'function') return;
    const codes = {}, on = {lucia: new Set(wornKits('lucia').map(k => k[0])), jason: new Set(wornKits('jason').map(k => k[0]))};
    try { for (const w of ['lucia', 'jason']) for (const b of (ctx.builder.blockers ? ctx.builder.blockers(w) : []) || []) for (const id of (b.ids || [])) codes[id] = b.code; } catch { /* none */ }
    for (const t of box.querySelectorAll('[data-wdx-oc-try]')) {
      const id = t.dataset.wdxId, w = t.dataset.wdxWho, limit = t.querySelector('[data-wdx-oc-limit]');
      const worn = !!on[w] && on[w].has(id);
      t.classList.toggle('wdx-is-worn', worn);
      t.setAttribute('aria-selected', String(worn));
      let st = 'unknown';
      try { st = ctx.builder.status(id, w) || 'unknown'; } catch { st = 'unknown'; }
      const code = codes[id], msg = code && LIMIT_MSG[code] ? tr(LIMIT_MSG[code]) : (worn && st === 'refused' ? tr('This one can’t be written to your save.') : '');
      if (limit) { if (msg) { limit.textContent = msg; limit.hidden = false; limit.dataset.wdxState = st; } else { limit.textContent = ''; limit.hidden = true; } }
    }
  }

  // ---- npcwearmerge-168: wear MULTIPLE NPC pieces for real, merged (engine npcwear.py, savedit 'npcWear') ----
  // Tapping a tile tries the piece on through the builder, so it joins the growing "What you're wearing" set and shows on
  // the model with the others (the builder already merges). Every worn piece that is an NPC-only garment with a buildable
  // render-cache entry (the engine's `offer`) is mirrored into a per-character 'npcWear' save edit, so Save places each
  // into its own empty second-zone render-cache slot and the game can DRAW it, not just hold the worn record. The engine
  // keeps every guard: holes-only placement, read-back and round-trip verify, and 'no_cache_room' at the per-character
  // slot budget (CACHE_B). Experimental, and whether the game draws a placed piece is NOT tested on a console yet.
  const NAME_OF = {lucia: 'Lucia', jason: 'Jason'};
  function npcInfo() { try { return typeof host.npcWearInfo === 'function' ? host.npcWearInfo() : null; } catch { return null; } }
  function expOn() { try { return typeof host.experimental === 'function' ? !!host.experimental() : false; } catch { return false; } }
  function wornKits(who) { try { return (ctx.builder && typeof ctx.builder.target === 'function' ? ctx.builder.target(who)?.kits : null) || []; } catch { return []; } }
  const kitKey = kits => (kits || []).map(k => k[0] + ':' + k[1]).sort().join(',');
  // a worn piece's friendly name (the catalogue's, so a dropped piece is named, not a bare hash), falling back to the hash
  function nameOf(id, who) {
    try { const hit = catalogue(who).find(e => e.id === id); if (hit && hit.name) return hit.name; } catch { /* hash then */ }
    return id;
  }
  // Keep the first three catalogue names intact. Indicate the remainder with a count.
  function nameList(ids, who) {
    const shown = ids.slice(0, 3).map(h => nameOf(h, who));
    return esc(shown.join(', ')) + (ids.length > 3 ? ' (+' + (ids.length - 3) + ')' : '');
  }
  // Classify each piece the user has picked here into: PLACED (written with render data, within the slot budget), over
  // the slot budget (has render data but no free slot left), and NO render data (can never draw on a retail console).
  // Stage only the placed set (so the engine never has to refuse the whole write), and report every class to the tray.
  function syncWear() {
    const info = npcInfo();
    if (!info || typeof host.npcWearStage !== 'function') { drawWear(null); return; }
    const exp = expOn(), view = {};
    for (const who of ['lucia', 'jason']) {
      const w = info[who] || {};
      const offer = new Set((w.offer || []).map(x => x.hash));
      const already = new Set(w.worn || []);                 // pieces already on in the save keep their own cache entry
      const stateOf = {}; for (const k of wornKits(who)) if (HEX8.test(k[0] || '')) stateOf[k[0]] = k[1];
      const set = picked[who] || (picked[who] = new Set());
      for (const h of [...set]) if (!(h in stateOf)) set.delete(h);   // reconcile: drop any the builder no longer has on
      const requested = [...set].filter(h => !already.has(h));        // the NPC pieces this picker is asking to wear
      const withData = requested.filter(h => offer.has(h));           // has a render-cache entry
      const own = h => { try { return !!ctx.data?.item?.(h, who); } catch { return false; } };
      const noData = requested.filter(h => !offer.has(h) && !own(h));  // no entry, not one of the character's own: can never draw on a retail console
      const cap = Number.isInteger(w.cap) ? w.cap : 0;
      const free = Number.isInteger(w.free) ? Math.max(0, w.free) : cap;
      const canWrite = exp && w.on === true;
      const placed = canWrite ? withData.slice(0, free) : [];
      const overBudget = canWrite ? withData.slice(free) : (canWrite ? [] : withData);   // has data, no free slot left
      const kits = placed.map(h => [h, stateOf[h]]).filter(k => HEX8.test(k[1] || ''));
      try { if (kitKey(host.npcWearGet ? host.npcWearGet(who) : []) !== kitKey(kits)) host.npcWearStage(who, kits.length ? kits : null); } catch { /* stays */ }
      view[who] = {on: w.on === true, exp, free, cap, placed, overBudget, noData};
    }
    drawWear(view);
  }
  // the tray: exactly what will be written with render data, and for every piece that won't, the reason: no drawing data
  // (can never draw on a console) vs the per-character render-cache slot budget being full. Never a silent drop.
  function drawWear(view) {
    const tray = box && box.querySelector('[data-wdx-oc-wear]');
    if (!tray) return;
    const who = charFilter === 'both' ? curWho() : (charFilter || curWho()), some = x => (x || []).length > 0;
    // the Police section speaks up only once a piece is on that needs it
    if (!view || POLICE && !some(view[who]?.placed) && !some(view[who]?.overBudget) && !some(view[who]?.noData)) { tray.hidden = true; tray.innerHTML = ''; return; }
    const v = view[who] || {}, name = NAME_OF[who] || tr('Character');
    const other = who === 'lucia' ? 'jason' : 'lucia', ov = view[other] || {};
    const placed = v.placed || [], over = v.overBudget || [], noData = v.noData || [];
    let head, body = '', tone = 'info';
    if (!v.exp) {
      head = tr('NPC clothes in your save');
      body = `<p class="wdx-oc-wear-line">${esc(tr('Turn on Experimental options to save the data the game needs to show these clothes.'))}</p>`;
    } else if (!v.on) {
      head = tr('NPC clothes in your save');
      body = `<p class="wdx-oc-wear-line">${esc(tr('Only the active outfit for {0} can store NPC display data. Saved outfits cannot.', name))}</p>`;
    } else {
      const freeAfter = Math.max(0, v.free - placed.length);
      head = placed.length ? tr('NPC items to save with display data ({0})', placed.length)
        : tr('Choose NPC clothes for {0}', name);
      if (placed.length) body += `<p class="wdx-oc-wear-list" data-no-i18n>${nameList(placed, who)}</p>`;
      body += `<p class="wdx-oc-wear-budget" data-no-i18n>${esc(tr('Room for about {1} more on {0}.', name, freeAfter))}</p>`;
      // Class B: has render data but the per-character render-cache budget is full
      if (over.length) { tone = 'warn';
        body += `<p class="wdx-oc-wear-warn">${icon('sign-caution')}<span>${esc(tr('No room to save the following. Remove other pieces to make space.'))} <span data-no-i18n>${nameList(over, who)}</span></span></p>`; }
      // Class A: no render-cache data at all, so it can never draw on a retail console
      if (noData.length) { if (tone !== 'warn') tone = 'warn';
        body += `<p class="wdx-oc-wear-warn">${icon('eyeoff')}<span>${esc(tr('Preview only. The console has no display data for the following.'))} <span data-no-i18n>${nameList(noData, who)}</span></span></p>`; }
      body += `<p class="wdx-oc-wear-note">${esc(tr('Experimental. Untested on console. Clothes may be missing in the game.'))}</p>`;
      if (ov.placed && ov.placed.length) body += `<p class="wdx-oc-wear-other" data-no-i18n>${esc(tr('Also selected for {0} ({1})', NAME_OF[other], ov.placed.length))}</p>`;
    }
    tray.hidden = false;
    tray.dataset.wdxTone = tone;
    tray.innerHTML = `<p class="wdx-oc-wear-h">${icon('user')}<span>${esc(head)}</span></p>${body}`;
  }

  async function ensureWho(w) {
    if (w === 'both' || w === curWho()) return;
    if (typeof ctx.setWho === 'function') { try { await ctx.setWho(w); } catch { /* stays */ } }
  }
  // whether a garment carries its own body skin or dresses the whole ped (skinOrFull), from the live manifest item
  function skinFull(id, who) { try { const m = manifest(); return skinOrFull(m && m.items && m.items[who] ? m.items[who][id] : null); } catch { return false; } }
  async function tryOn(id, who) {
    if (!HEX8.test(id || '')) return;
    if (who && who !== 'both') await ensureWho(who);
    const w = who && who !== 'both' ? who : curWho();
    // forceunlock-165: every tile here is an arbitrary garment, other characters' pieces included, so forcing a piece
    // the game hasn't given no longer needs the Experimental switch. force:true tells the builder to write it as an
    // 'unwritten_garment' by default; the engine's own gates (bad_state, not_compatible, not_shown on Xbox,
    // hides_outfit, garment_dropped) still refuse an impossible write, and the red warning carries the risk.
    // forcelocalscope-166: skin tells the builder (and the classic editor's oeAddHash, which re-checks) that this is a
    // body/skin or full-outfit piece, which keeps needing the outfit's Experimental switch (it would reset the face/body).
    // npcwearmerge-168: tapping toggles this piece in the per-character picked set, so the render-cache merge grows and
    // shrinks with the taps; syncWear (on the builder's outfit:change) then stages and reports it.
    const onNow = wornKits(w).some(k => k[0] === id);
    if (!picked[w]) picked[w] = new Set();
    if (onNow) picked[w].delete(id); else picked[w].add(id);
    // a piece that is on comes off (as in Your wardrobe); a police piece goes on in the state its officer wears it in
    const row = POLICE && POLICE.PIECES.find(p => p[0] === id && p[1] === w);
    if (onNow) emit('item:try', {id, who: w, off: true});
    else emit('item:try', {id, who: w, force: true, skin: skinFull(id, w), ...(row ? {state: row[2]} : {})});
    setTimeout(markWorn, 0);
  }
  function previewOn(id, who) {
    if (!HEX8.test(id || '') || (who && who !== 'both' && who !== curWho())) return;    // the viewer shows one character
    previewId = id;
    emit('item:preview', {id, who: curWho()});
  }
  function previewOff(id) { if (previewId) { emit('item:preview-end', {id: id || previewId}); previewId = null; } }

  // ---- "Add any item": any HEX8, previewed if the manifest has it, applied through the same gated path ----
  // A short drawer may end halfway through the focused field. Reveal its
  // feedback inside this scroller, without moving the page or the caret.
  function showFeedback(input, feedback) {
    if (feedback.hidden || document.activeElement !== input) return;
    const pane = scroller.getBoundingClientRect(), field = input.getBoundingClientRect();
    const distance = feedback.getBoundingClientRect().bottom + 5 - pane.bottom;
    if (distance > 0) scroller.scrollTop += Math.max(0, Math.min(distance, field.top - pane.top - 5));
  }
  function setAdd(v) {
    addHash = String(v || '').trim().toLowerCase().replace(/^0x/, '');
    const ok = HEX8.test(addHash), info = box.querySelector('[data-wdx-oc-addinfo]'), btn = box.querySelector('[data-wdx-oc-addtry]');
    const has = ok && drawable(addHash, curWho());
    const input = box.querySelector('[data-wdx-oc-add]');
    const invalid = !!v.trim() && !ok;
    input.setAttribute('aria-invalid', String(invalid));
    if (btn) btn.disabled = !ok;
    if (info) {
      info.hidden = !ok && !invalid;
      if (invalid) info.innerHTML = `<span>${esc(tr('Type or paste an item code (8 hex)'))} <bdi dir="ltr">0-9 / A-F</bdi></span>`;
      if (ok) {
        const pic = picture({id: addHash, who: curWho(), hasModel: has});
        info.innerHTML = `${pic}<span class="wdx-oc-addtxt"><span data-no-i18n dir="ltr">${esc(addHash)}</span><span class="wdx-oc-sub">${esc(has ? tr('3D model listed') : tr('No 3D model'))}</span></span>`;
      }
      showFeedback(input, info);
    }
    if (ok && has) previewOn(addHash, curWho()); else previewOff();
  }

  function onClick(e) {
    const group = box.querySelector('[data-wdx-oc-category]');
    if (group.contains(e.target)) { showCategories(group.getAttribute('aria-expanded') !== 'true'); return; }
    const f = e.target.closest && e.target.closest('[data-wdx-oc-filter]');
    if (f) {
      filter = f.dataset.wdxOcFilter;
      if (!group.hidden) showCategories(false);
      draw();
      if (group.hidden && e.detail) toResults();
      return;
    }
    const c = e.target.closest && e.target.closest('[data-wdx-oc-char]');
    if (c) {
      const w = charFilter = c.dataset.wdxOcChar;
      ensureWho(w).then(() => {
        if (!active || charFilter !== w) return;
        draw();
        if (group.hidden && e.detail) toResults();
      });
      return;
    }
    if (e.target.closest && e.target.closest('[data-wdx-oc-qx]')) {
      q = '';
      const i = box.querySelector('[data-wdx-oc-q]');
      if (i) i.value = '';
      box.querySelector('[data-wdx-oc-qx]').hidden = true;
      draw();
      focusSearch();
      return;
    }
    if (e.target.closest && e.target.closest('[data-wdx-oc-addtry]')) { if (HEX8.test(addHash)) tryOn(addHash, curWho()); return; }
    const u = e.target.closest && e.target.closest('[data-wdx-oc-set]');
    if (u) { wearUniform(u.dataset.wdxOcSet); return; }
    const t = e.target.closest && e.target.closest('[data-wdx-oc-try]');
    if (t) { tryOn(t.dataset.wdxId, t.dataset.wdxWho); }
  }
  function onInput(e) {
    if (e.target.matches && e.target.matches('[data-wdx-oc-q]')) {
      q = e.target.value || '';
      box.querySelector('[data-wdx-oc-qx]').hidden = !q;
      draw();
      showFeedback(e.target, box.querySelector('.wdx-oc-filterbar'));
      return;
    }
    if (e.target.matches && e.target.matches('[data-wdx-oc-add]')) { setAdd(e.target.value); }
  }
  function onKey(e) {
    if (e.isComposing || e.ctrlKey || e.metaKey || e.altKey || e.shiftKey) return;
    const trigger = box.querySelector('[data-wdx-oc-category]');
    if (e.key === 'Escape' && !trigger.hidden && trigger.getAttribute('aria-expanded') === 'true'
        && (trigger.contains(e.target) || e.target.closest('[data-wdx-oc-filters]'))) {
      e.preventDefault(); e.stopPropagation();
      showCategories(false);
    } else if ((e.key === 'Enter' || e.key === 'ArrowDown') && e.target.matches('[data-wdx-oc-q]') && list.length) {
      e.preventDefault(); e.stopPropagation();
      toResults();
      paint();
      spaceEl.querySelector('[data-wdx-oc-try]')?.focus();
    } else if (e.target.matches('[data-wdx-oc-try]') && lay) {
      // Use the logical catalogue index, including rows not mounted yet.
      const {cols, rowH} = lay, row = e.target.parentElement;
      const i = Number(row.dataset.ocRow) * cols + Array.prototype.indexOf.call(row.children, e.target);
      const forward = getComputedStyle(spaceEl).direction === 'rtl' ? -1 : 1;
      const page = Math.max(1, Math.floor(scroller.clientHeight / rowH)) * cols;
      const where = {Home: 0, End: list.length - 1, ArrowLeft: i - forward, ArrowRight: i + forward,
        ArrowUp: i - cols, ArrowDown: i + cols, PageUp: i - page, PageDown: i + page}[e.key];
      if (typeof where !== 'number') return;
      e.preventDefault(); e.stopPropagation();
      const j = Math.max(0, Math.min(list.length - 1, where)), r = Math.floor(j / cols);
      const top = spaceEl.getBoundingClientRect().top + r * rowH - scroller.getBoundingClientRect().top;
      if (top < 0 || top + rowH > scroller.clientHeight) {
        scroller.scrollTop += top < 0 ? top - 4 : top + rowH - scroller.clientHeight;
        paint();
      }
      const tile = spaceEl.querySelector(`[data-oc-row="${r}"]`)?.children[j % cols];
      tile?.focus({preventScroll: true});
      tile?.scrollIntoView({block: 'nearest'});
    }
  }
  function onOver(e) { const t = e.target.closest && e.target.closest('[data-wdx-oc-try]'); if (t && !t.contains(e.relatedTarget)) previewOn(t.dataset.wdxId, t.dataset.wdxWho); }
  function onOut(e) { const t = e.target.closest && e.target.closest('[data-wdx-oc-try]'); if (t && !t.contains(e.relatedTarget) && previewId === t.dataset.wdxId) previewOff(t.dataset.wdxId); }

  function mount(hostEl) {
    el = hostEl;
    if (!el || typeof document === 'undefined') return;
    if (ctx.css) ctx.css('browse-other.css');
    // npcpanelredesign-168: match the clean "Your wardrobe" tab. The non-scroll chrome (one short line, the two long
    // intros and the red warning tucked into the app's own "How it works" folds, the character toggle, the search, the
    // category cards and the add-by-code fold) stays on top; the windowed tile grid gets the rest of the panel as one
    // smooth scroll, so there are no nested scroll strips and the clothes are the hero.
    const searchHtml = label => `<div class="wdx-oc-search">${icon('search', 'wdx-oc-sicon')}
          <input type="search" class="wdx-oc-q" data-wdx-oc-q placeholder="${label}" aria-label="${label}" autocomplete="off" spellcheck="false" enterkeyhint="search">
          <button type="button" class="wdx-oc-qx" data-wdx-oc-qx aria-label="Clear the search" hidden>${icon('x')}</button>
        </div>`;
    if (POLICE) el.insertAdjacentHTML('beforeend', `<div class="wdx-oc wdx-oc-police" data-wdx-oc-root hidden>
      <div class="wdx-oc-top">
        ${searchHtml('Search police wear')}
        <div class="wdx-oc-filterbar" hidden>
          <button type="button" class="wdx-oc-category" data-wdx-oc-category aria-expanded="false" hidden>
            ${icon('grid')}<span>Category</span><strong data-wdx-oc-label></strong>${icon('chevron-down')}
          </button>
          <span data-wdx-oc-matches role="status" data-no-i18n hidden></span>
        </div>
        <div class="wdx-oc-cats" data-wdx-oc-filters role="group" aria-label="Category"></div>
        <div class="wdx-oc-wear" data-wdx-oc-wear role="status" hidden></div>
        <section class="wdx-oc-sets" data-wdx-oc-sets aria-labelledby="wdx-oc-sets-h" hidden>
          <h4 id="wdx-oc-sets-h">Uniforms</h4>
          <ul data-wdx-oc-setlist></ul>
          <button type="button" class="wdx-oc-play" data-wdx-chars data-wdx-chars-find="police">${icon('user')}<span class="wdx-oc-settxt"><span class="wdx-oc-name">Play as a police officer</span><span class="wdx-oc-hash">Pick one of the game’s own officers as your character’s look</span></span>${icon('chevron-right')}</button>
        </section>
        <h4 class="wdx-oc-ph">Pieces</h4>
      </div>
      <div class="wdx-oc-grid" data-wdx-oc-scroll>
        <div class="wdx-oc-space" data-wdx-oc-space role="grid" aria-label="Police wear"></div>
        <p class="wdx-oc-empty" data-wdx-oc-empty hidden>Nothing matches. Try fewer words, another category or fewer filters.</p>
      </div>
      <details class="wd3-fold wdx-oc-fold wdx-oc-more"><summary>${icon('chevron-down')}<span>How it works</span></summary>
        <div class="wd3-fold-body">
          <p>A uniform replaces the whole outfit, a piece goes on over what is worn. Undo brings the old outfit back.</p>
          <p>Some officers in the game wear a shirt that is part of their body. That one can’t be taken over, so the uniforms here use the closest real shirt.</p>
          <p>Many of these pieces belong to other characters. They are experimental and not tested on a console yet, so keep a backup of your save.</p>
        </div>
      </details>
    </div>`);
    // what the tab is and its warning: over the clothes, in the studio under them (there the tab's name says it)
    const intro = `<p class="wdx-oc-lead">Every clothing item in the game, other characters’ pieces included. Try one on, or add a code.</p>
    <div class="wdx-oc-meta">
      <details class="wd3-fold wdx-oc-fold"><summary>${icon('chevron-down')}<span>How it works</span></summary>
        <div class="wd3-fold-body">
          <p>Every clothing item in the game, other characters’ pieces included. Try one on, or paste any item code below. Some have no 3D model yet. You can force a piece the game did not give you, so please read the warning below.</p>
          <p>These are NPC-only and other non-shop garments, so a piece can be experimental and may not show in the game yet. A forced NPC piece only applies when you turn on Try NPC-only clothes in Wear it now.</p>
        </div>
      </details>
      <details class="wd3-fold wdx-oc-fold wdx-oc-cautionfold"><summary>${icon('sign-caution')}<span>Warning: forcing a piece the game did not give you</span></summary>
        <div class="wd3-fold-body" role="alert">
          <p>This can make the outfit not show in the game, load a default look or a wrong skin, not carry to a console, or in rare cases stop a save loading. It is best effort from community data, it changes the bytes in your save, and it is not tested on a console. Keep a backup first.</p>
        </div>
      </details>
    </div>`;
    if (!POLICE) el.insertAdjacentHTML('beforeend', `<div class="wdx-oc" data-wdx-oc-root hidden>
      <div class="wdx-oc-top">
        ${host.studio ? '' : intro}
        <div class="wdx-oc-chars" data-wdx-oc-chars role="group" aria-label="Character">${CHARS.map(([k, l]) => `<button type="button" class="wdx-oc-charb" data-wdx-oc-char="${k}" aria-pressed="false">${esc(l)}</button>`).join('')}</div>
        ${searchHtml('Search every piece')}
        <div class="wdx-oc-filterbar" hidden>
          <button type="button" class="wdx-oc-category" data-wdx-oc-category aria-expanded="false" hidden>
            ${icon('grid')}<span>Category</span><strong data-wdx-oc-label></strong>${icon('chevron-down')}
          </button>
          <span data-wdx-oc-matches role="status" data-no-i18n hidden></span>
        </div>
        <div class="wdx-oc-cats" data-wdx-oc-filters role="group" aria-label="Category"></div>
        <details class="wd3-fold wdx-oc-fold wdx-oc-addfold"><summary>${icon('chevron-down')}<span>Add any item</span></summary>
          <div class="wd3-fold-body">
            <div class="wdx-oc-addrow">
              <input type="text" id="wdx-oc-add" class="wdx-oc-addinput" data-wdx-oc-add placeholder="Type or paste an item code (8 hex)" aria-label="Add any item" aria-describedby="wdx-oc-addinfo" autocomplete="off" spellcheck="false" maxlength="10" dir="ltr">
              <button type="button" class="btn small primary wdx-oc-addb" data-wdx-oc-addtry disabled>Try on</button>
            </div>
            <div class="wdx-oc-addinfo" id="wdx-oc-addinfo" data-wdx-oc-addinfo role="status" hidden></div>
          </div>
        </details>
        <div class="wdx-oc-wear" data-wdx-oc-wear role="status" hidden></div>
      </div>
      <div class="wdx-oc-grid" data-wdx-oc-scroll>
        <div class="wdx-oc-space" data-wdx-oc-space role="grid" aria-label="NPC clothes"></div>
        <p class="wdx-oc-empty" data-wdx-oc-empty hidden>Nothing matches. Try fewer words, another category or fewer filters.</p>
        <p class="wdx-oc-loading" data-wdx-oc-loading>Loading the wardrobe…</p>
        <div class="wdx-oc-error" data-wdx-oc-error role="status" hidden>
          <p>The 3D models list from savegarage.dev didn’t load.</p>
          <button type="button" class="btn small" data-act="m3d-retry">${icon('refresh')}<span>Try again</span></button>
        </div>
      </div>
      ${host.studio ? intro : ''}
    </div>`);
    box = el.lastElementChild;                             // this view's own (NPC clothes and Police share the panel)
    fbarMarkup = '';
    scroller = box;                                        // onescroll-168: the panel root is the single scroll region
    gridBox = box.querySelector('[data-wdx-oc-scroll]');
    spaceEl = box.querySelector('[data-wdx-oc-space]');
    const sig = ctx.signal ? {signal: ctx.signal} : {};
    const on = (t, n, f, o) => { t.addEventListener(n, f, {...sig, ...(o || {})}); offs.push(() => t.removeEventListener(n, f, o)); };
    on(box, 'click', onClick);
    on(box, 'input', onInput);
    on(box, 'keydown', onKey);
    on(scroller, 'scroll', schedule, {passive: true});
    on(box, 'error', e => {
      const img = e.target;
      if (!img.matches?.('.wdx-oc-pic img[data-fallback]')) return;
      const pic = img.closest('.wdx-oc-pic');
      pic.classList.add('wdx-is-ph');
      pic.innerHTML = icon(img.dataset.fallback, 'wdx-oc-ic');
    }, {capture: true});
    on(spaceEl, 'pointerover', onOver);
    on(spaceEl, 'pointerout', onOut);
    if (typeof ResizeObserver !== 'undefined') { const ro = new ResizeObserver(() => schedule()); ro.observe(scroller); offs.push(() => ro.disconnect()); }
    if (bus) {
      offs.push(bus.on('char:change', ({who} = {}) => {
        if (charFilter !== 'both') {
          if (!POLICE && (who === 'lucia' || who === 'jason')) charFilter = who;
          previewOff(); q = '';
          const i = box && box.querySelector('[data-wdx-oc-q]');
          if (i) { i.value = ''; box.querySelector('[data-wdx-oc-qx]').hidden = true; }
        }
        if (active) draw();
      }));
      offs.push(bus.on('host:update', () => { cat = {lucia: null, jason: null}; if (active) draw(); }));
      offs.push(bus.on('check:result', () => { if (active) markWorn(); }));
      offs.push(bus.on('outfit:change', () => { if (active) { markWorn(); markSets(); syncWear(); } }));
    }
  }
  async function activate() {
    active = true;
    if (box) box.hidden = false;
    if (ctx.store && charFilter !== 'both') charFilter = curWho();
    if (!POLICE) charFilter = charFilter || curWho();
    if (!manifest() && typeof host.loadModels3d === 'function') { try { host.loadModels3d(); } catch { /* the page says why */ } }
    if (!aliases && host.garmentSearch) {
      Promise.resolve().then(() => host.garmentSearch()).then(words => {
        aliases = words || {};
        cat = {lucia: null, jason: null};
        if (active && q) draw();
      }).catch(() => {});
    }
    // real item names: load the shipped index once, then rebuild the catalogue and redraw so hashes turn into names
    if (!NAMES && !POLICE) { try { loadNames().then(() => { cat = {lucia: null, jason: null}; if (active) draw(); }).catch(() => {}); } catch { /* hashes then */ } }
    try { if (ctx.data && ctx.data.load && !(ctx.data.ready && ctx.data.ready(curWho()))) await ctx.data.load(curWho()); } catch { /* icons then */ }
    draw();
  }
  function deactivate() { active = false; previewOff(); if (box) box.hidden = true; }
  function focusSearch() { try { box && box.querySelector('[data-wdx-oc-q]') && box.querySelector('[data-wdx-oc-q]').focus(); } catch { /* gone */ } }
  function refresh() { if (active) draw(); }
  function dispose() {
    if (raf && typeof cancelAnimationFrame !== 'undefined') cancelAnimationFrame(raf);
    raf = 0;
    for (const f of offs.splice(0)) { try { f(); } catch { /* gone */ } }
    if (box && box.remove) box.remove();
    el = box = scroller = gridBox = spaceEl = null;
    active = false;
  }
  return {NAME, mount, activate, deactivate, refresh, focusSearch, dispose};
}

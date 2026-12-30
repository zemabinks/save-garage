// Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
// The new Wardrobe's 3D stage (lane A; ui/wardrobe/CONTRACT.md, "viewer.js"): Lucia or Jason in 3D wearing the draft.
// It drives ui/viewer3d.js's Viewer, which it gets from host.viewerModule() (the page's one copy, with its guard and
// game rooms set), never by importing it itself, plus its own private parts, each imported on first use:
//   avatar-stream.js  tiers, the HD order, the fetch queue, the byte-bounded cache, the frame slicer
//   viewer-hair.js    strand hair as shaded, width-true ribbons with coverage and a strand highlight
//   viewer-look.js    normal map convention, skin light, seam normals, cross-fades and rim glow, texture uploads
//   viewer-camera.js  presets from the body's bones, eased orbit moves
//   viewer-npc.js     the NPC a character is dressed as (host.npcLook): that look's own body, head and hair (1.61.0)
//   viewer-idle.js    the idle animation: breathing, a weight shift, the head and arms moving a little (1.62.0)
//
// LOADING. Every piece shows its web file first. With quality 'hd' (High) each worn piece then fetches its HD file
// (HD+ where the assets have it, else hd) two at a time in the order base, garments by size, face hair, scalp hair, and
// fades into place over its web copy (a screen-space dissolve, no pop, the camera untouched). A piece taken off stops
// its fetches. Files are parsed in slices across frames (the page's CSP allows no workers and no WASM), their
// pictures go to the graphics card a few a frame, and the parsed models are kept in a cache bounded by bytes for the
// next time a piece goes back on. The view draws only when something changed (0 frames a second when idle).
// CAMERA. Presets (CAMERAS, keys 1 to 7) from the body's bones, eased along the orbit (instant with reduced motion),
// damped drag, wheel and pinch, keyboard turning; a click on a garment picks it (viewer:pick), a double click frames it.
// IDLE (1.62.0, wardroberedo). Over the standing pose the character breathes and sways a little (viewer-idle.js), drawn
// at a gentle frame rate (IDLE.fps) and only while the view is on the screen and the tab is shown. The motion stops
// while the camera moves (it carries on a moment after), goes back to the still pose for a photo, a picture
// (renderTo, holdPose) and Arms out, and is off with prefers-reduced-motion or the camera bar's "Idle animation" switch
// (ctx.prefs 'idle', on by default). While it plays the still picture waits; once it stops the still picture is drawn.
// LOST CONTEXT. The page's rule: Simple from then on, the view made again, never a page reload.
export const NAME = 'viewer';
export const LANE = 'A';
// camera presets, in the order of the keys 1 to 7
export const CAMERAS = Object.freeze(['full', 'upper', 'face', 'hands', 'feet', 'back', 'three-quarter']);
// the browse category whose pieces each preset frames (auto-framing; the rest keep the camera where it is)
export const AUTO_FRAME = Object.freeze({shoes: 'feet', hats: 'face', glasses: 'face', jewellery: 'upper', tops: 'upper', bottoms: 'full', full: 'full', hair: 'face'});

const CAM_LABEL = {full: 'Full body', upper: 'Upper body', face: 'Face', hands: 'Hands', feet: 'Feet', back: 'Back', 'three-quarter': 'Three-quarter'};
const HEX8 = /^[0-9a-f]{8}$/;
const FADE_MS = 380;
const ACCENT = [0.22, 0.42, 1];                 // the selected piece's rim (the page's accent, as viewer3d.js HIGHLIGHT)
const PREVIEW_RIM = [0.55, 0.5, 0.25];          // a previewed piece's rim, warmer, so it never reads as worn
// the big pieces first, so the outfit's shape is there before the small things
const PART_ORDER = ['full', 'outer', 'top', 'bottom', 'feet', 'hair', 'hat', 'mask', 'glasses', 'neck', 'gloves', 'watch', 'bracelet', 'accessory'];
const abortErr = () => { try { return new DOMException('aborted', 'AbortError'); } catch { return Object.assign(new Error('aborted'), {name: 'AbortError'}); } };
const isAbort = e => e?.name === 'AbortError';
const reduced = () => typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches;
// how long pieces may load before the stage shows its small spinner (a quick change never flashes one)
export const BUSY_DELAY = 300;
// pieces fetched ahead (bytes only, into viewer3d.js's byte cache) for the tiles Browse shows, at most this many at once
export const PREFETCH_MAX = 8;

// 1.60.0 (wdxnext): what a dress() does, worked out from what is drawn, what is loading and what is wanted (pure, so
// tests/test_wardrobe3d_viewer.py checks it): the hidden flags to change, the loads to stop, the pieces to take off when
// the new ones are drawn, the pieces to load and the loads to wait for. A changed state can need a new model under
// the same slot. A resolved binding lets equivalent states share a load. An old caller may give just the loading ids.
export function dressPlan(drawn, loading, want, m3d = () => true) {
  const index = pieces => new Map(pieces.map(p => [p.id, p]));
  const next = index(want), current = index(drawn), pending = index(loading.map(p => typeof p === 'string' ? {id: p} : p));
  const same = (a, b) => !!a && !!b && (a.binding ?? a.state ?? null) === (b.binding ?? b.state ?? null);
  return {
    hide: drawn.filter(d => next.has(d.id) && !!next.get(d.id).hidden !== !!d.hidden).map(d => [d.id, !!next.get(d.id).hidden]),
    stop: [...pending.keys()].filter(id => !same(pending.get(id), next.get(id))),
    gone: drawn.filter(d => !next.has(d.id)).map(d => d.id),
    add: want.filter(p => !same(current.get(p.id), p) && !same(pending.get(p.id), p) && m3d(p.id)).map(p => p.id),
    wait: want.filter(p => same(pending.get(p.id), p)).map(p => p.id),
  };
}
// the pieces a take-off may still remove: an older dress() takes off only what nobody wants now (a fast undo, or a
// piece put back on while another loaded, stays on: the stale take-off bug of 1.59)
export function stillGone(gone, want) {
  const w = new Set(want.map(p => p.id));
  return gone.filter(id => !w.has(id));
}

export function create(ctx = {}) {
  const bus = ctx.bus, store = ctx.store, host = ctx.host || {};
  const t = (s, ...a) => (ctx.t ? ctx.t(s, ...a) : String(s).replace(/\{(\d+)\}/g, (m, i) => a[i] ?? m));
  const emit = (n, d) => bus?.emit(n, d);
  const offs = [];
  const q = () => { try { return new URL(import.meta.url).search; } catch { return ''; } };
  // private parts and the page's viewer module, loaded once
  let M = null;                                  // {V, THREE, S, H, L, C}
  let el = null, dom = {};                       // the stage region and its elements
  let faceU = null;                               // 1.70.0: the make-up over the face (viewer-look.js faceUniforms)
  const mk = {id: '', job: 0, tex: null};         // the make-up asked for, and its picture
  let view = null, hairShared = null, hairLod = null, cache = null, queue = null, slicer = null;
  let who = '', shape = '', quality = 'web', framed = false, built = 0, stage = null, disposed = false;
  let C = null;                                  // the character's manifest entry
  const slots = new Map();                       // slot key -> {id, key (cache), tier, uniforms, hidden, item, part, src}
  let base = null, baseHair = [];                // {key, tier, uniforms, meshes}; [{slot, key, tier, uniforms}]
  let want = [];                                 // the builder's last request, independent of the model on screen
  let selected = new Map();                      // id -> resolved piece for this wearer and manifest
  const veiled = new Set();                      // ids veil() keeps hidden
  let dressJob = 0, dressCtl = null;
  // (1.61.0) a character's model being made (setCharacter's own count): a dress() meanwhile only keeps the list, so it
  // neither aborts the new model nor dresses the old one (switching to Jason kept Lucia's body when the builder dressed
  // him while his model loaded)
  let charJob = 0, charBusy = 0;
  const hd = {done: 0, total: 0};
  let lit = null, pv = null;                     // highlighted id; the preview: {id, timer, ctl, key, hidden: [ids]}
  const cam = {preset: 'three-quarter', tween: null, side: 'R', turntable: false, active: false, keys: new Set()};
  const fades = new Set();
  const perf = {draws: [], bytes: 0, bytesDirty: true};
  let waitModels = null, lostNote = '', progress = {loaded: 0, total: 0};
  let paused = false;                            // Quick mode (1.60.0): no 3D view; dress() only keeps what is wanted
  let busyTimer = 0, prefetchCtl = null;
  // the pose: the game's own idle (STANCES, heels when a heeled shoe is worn) or, picked, the bind pose (arms out, to
  // see sleeves and sides); the feet stand on the floor after every change of pose or shoes
  let armsOut = ctx.prefs?.get?.('armsOut', false) === true;
  const stance = {key: null, feet: '', floor: null};
  // the idle animation (viewer-idle.js): rig over the body, its clock (seconds, stopped while the camera moves), how much
  // of the motion shows (amp, 0..1), the last idle frame drawn, holds (a photo, a picture: the still pose meanwhile),
  // whether the stage is on the screen and the tab shown, and the standing pose (stance.ver) the rig was bound on
  // pick: the switch as this browser left it (ctx.prefs 'idle'), null when never set: then on, except with a software
  // graphics driver (as the still picture). cost: the idle frames' drawing time (ms, averaged), which slows the frame
  // rate where drawing is slow (at most a quarter of the time goes to idle frames). 'idleFps' (a number, for tests and
  // slow machines) fixes the frame rate instead
  const idle = {pick: typeof ctx.prefs?.get?.('idle', null) === 'boolean' ? ctx.prefs.get('idle', null) : null, rig: null, clock: 0, amp: 0, prev: 0, drawn: 0, quietAt: 0, holds: 0,
    seen: true, shown: true, ver: -1, rebind: true, roots: [], active: false, fps: 30, change: -1, cost: 0, at: 0,
    fixed: Number(ctx.prefs?.get?.('idleFps', 0)) || 0, get on() { return this.pick ?? !view?.software; }};
  // prefers-reduced-motion, read once (the idle animation asks every frame)
  const rmq = typeof matchMedia === 'function' ? matchMedia('(prefers-reduced-motion: reduce)') : null;
  // Use a separate query for frame reads. Sampling .matches during a
  // preference change can consume the pending change on the observed list.
  const liveMotion = typeof matchMedia === 'function' ? matchMedia('(prefers-reduced-motion: reduce)') : null;
  const calm = () => !!liveMotion?.matches;

  // ---- the parts
  async function parts() {
    if (M) return M;
    const v = q();
    const [V, S, H, L, Cm, St, Sl, N, I] = await Promise.all([host.viewerModule(), import(`./avatar-stream.js${v}`), import(`./viewer-hair.js${v}`),
      import(`./viewer-look.js${v}`), import(`./viewer-camera.js${v}`), import(`./viewer-stances.js${v}`), import(`./viewer-still.js${v}`),
      import(`./viewer-npc.js${v}`), import(`./viewer-idle.js${v}`)]);
    const THREE = await import('three');
    M = {V, THREE, S, H, L, C: Cm, St, Sl, N, I};
    return M;
  }
  const chars = () => host.models3d?.()?.manifest || null;
  const charOf = w => (chars()?.web3d !== false && chars()?.chars?.[w]) || null;
  // HD+ is High with the shell's 'hdplus' choice (CONTRACT.md 15), read only when the manifest's tier format is known
  let hdPlus = ctx.prefs?.get?.('hdplus', false) === true;
  const hdplus = () => !!(hdPlus && M?.S.hdplusOk(chars()));
  // an Item's 3D entry (data.js), else the page's parsed manifest entry
  function itemOf(id) {
    const it = ctx.data?.item?.(id, who), g = chars()?.items?.[who]?.[id];
    if (it?.m3d) return {id, part: it.part || g?.slot || '', slot: it.slot || null, m3d: {...it.m3d, hdp: it.m3d.hdp || g?.src?.hdp || null,
      variants: g ? g.variants : it.m3d.variants}, name: it.name};
    return g ? {id, part: g.slot || '', slot: null, m3d: {web: g.src?.web || null, hd: g.src?.hd || null, hdp: g.src?.hdp || null, tint: g.tint ?? null,
      layer: g.layer || '', hides: g.hides || [], hair: !!g.hair, variants: g.variants}, name: null} : null;
  }
  // A state from the save or the outfit is a selection, not evidence that a particular 3D export represents it.
  // Keep old, unlabelled models usable, but never silently pick a sibling from a state-specific library.
  function resolvePieces(list) {
    let defaults;
    return new Map(list.map(p => {
      const original = itemOf(p.id), variants = original?.m3d?.variants;
      let state = p.state;
      if (!state) {
        defaults ||= new Map(ctx.builder?.target?.(who)?.kits || []);
        state = defaults.get(p.id) || null;
      }
      const specific = !!(state && variants), match = specific && variants[state];
      const item = !specific ? original : match?.web ? {...original, m3d: match} : null;
      const m = item?.m3d;
      // Include the other tiers: a web model shared by two styles can have different high-detail replacements.
      // Tint belongs to the instance. It can change on a loaded or pending mesh without rebinding its bones.
      const binding = m?.web ? JSON.stringify([m.web.url, m.hd?.url, m.hdp?.url, m.layer, m.hides, m.hair, m.drawable]) : '';
      return [p.id, {...p, state, item, binding, name: original?.name, shown: specific && item ? state : null, unavailable: specific && !item}];
    }));
  }
  function variantReport() {
    return [...selected.values()].map(p => {
      const s = slots.get(p.id);
      const status = p.unavailable ? 'unavailable' : underSkin(p.id) ? 'covered' : !p.binding ? 'missing'
        : loading.has(p.id) ? 'loading' : s?.binding !== p.binding ? 'failed' : s.shown ? 'exact' : 'unverified';
      return {id: p.id, requested: p.state, shown: s?.shown || null, status};
    });
  }
  const srcOf = m3d => (m3d ? {web: m3d.web, hd: m3d.hd, hdp: m3d.hdp} : null);
  // 1.61.0 (wdx3d): the NPC a character is dressed as (host.npcLook, NPC swap's look picked or in the save) is drawn
  // with that look's own body, head and hair when the assets have it (viewer-npc.js, <assets>/npc/index.json, read
  // once). npcWant: the look asked for at the last setCharacter (drawn or not); C.npc: the one drawn
  let npcIdx = null, npcWant = '';
  const MIXED = '#mixed';                          // distinct from both a real look id and the player's own model
  // 1.70.0: and whose hair alone is on ('<look>|<look of the hair>'): the hair picked in NPC swap (Only the hair), or the
  // one the Hairstyles panel shows (hairTry: a look id, '' for none, null when the panel shows nothing)
  const hairTry = {lucia: null, jason: null};
  const npcNow = w => {
    let x = null;
    try { x = host.npcLook?.(w) || null; } catch { x = null; }
    const id = x?.mixed ? MIXED : M?.N ? M.N.lookId(x) : (x?.id || ''), hair = hairTry[w] ?? x?.hair ?? '';
    return hair ? `${id}|${hair}` : id;
  };
  // the hair of an NPC look on the character as they are; answers false when the assets have no strands for it
  async function tryHair(w, id) {
    if (w !== 'lucia' && w !== 'jason') return false;
    const x = id ? (await npcIndex())?.[w]?.[id] : null, ok = !id || !!(x?.hair && x.strands);
    hairTry[w] = id && !ok ? '' : id || null;
    if (who === w && base && !paused && npcNow(w) !== npcWant) await setCharacter(w, {shape});
    return ok;
  }
  function npcIndex() {
    const a = host.models3d?.()?.assets, b = typeof a?.base === 'string' ? a.base : '';
    if (!b || !M?.N) return Promise.resolve(null);
    const path = typeof a.npc === 'string' && /^(?!.*\.\.)[A-Za-z0-9_][A-Za-z0-9_./-]{0,200}\.json$/.test(a.npc) ? a.npc : M.N.INDEX;
    if (npcIdx?.base === b && npcIdx.path === path && npcIdx.manifest === chars()) return npcIdx.p;
    const p = (async () => {
      try {
        const r = await fetch(new URL(path, b).href, {credentials: 'omit', referrerPolicy: 'no-referrer', mode: 'cors', cache: 'no-cache', signal: AbortSignal.timeout?.(20000)});
        return r.ok ? M.N.readIndex(await r.json(), b) : null;                 // no index (an older copy of the assets): the player's model
      } catch { return null; }
    })();
    npcIdx = {base: b, path, manifest: chars(), p};
    p.then(index => { if (!index && npcIdx?.p === p) npcIdx = null; });
    return p;
  }
  // a piece the NPC's own body skin stands for (the player's skin of that part of the body): not drawn
  const underSkin = id => !!(C?.skin?.length && M?.N?.underSkin(C, chars()?.items?.[who]?.[id]));

  // ---- the stage
  function mount(region) {
    el = region;
    if (!el || typeof document === 'undefined') return;
    ctx.css?.('viewer.css');
    // 1.62.0 (wardroberedo): the camera bar is one quiet row: the camera presets behind one button (the preset in use on
    // it; the presets, turn and zoom in its panel), then Turntable, Idle animation, Arms out and Reset view
    const camBtn = (k, i) => `<button type="button" class="wdx-cam-b" data-wdx-cam="${k}" aria-pressed="${k === cam.preset}" aria-keyshortcuts="${i + 1}"><span>${CAM_LABEL[k]}</span><kbd aria-hidden="true" data-no-i18n>${i + 1}</kbd></button>`;
    const ico = (id, label, attr) => `<button type="button" class="btn small quiet wdx-cam-i" ${attr} aria-label="${label}" title="${label}"><svg class="icon" aria-hidden="true"><use href="#i-${id}"/></svg></button>`;
    const svg = id => `<svg class="icon" aria-hidden="true"><use href="#i-${id}"/></svg>`;
    el.insertAdjacentHTML('beforeend', `<div class="wdx-view" data-wdx-view>
      <div class="wdx-canvas" data-wdx-canvas tabindex="0" role="group" aria-roledescription="3D view" aria-label="3D view. Drag or use the arrow keys to turn, plus and minus to zoom, 1 to 7 for camera presets, R to reset."></div>
      <div class="wdx-ghost" data-wdx-ghost aria-hidden="true"></div>
      <p class="wdx-pill" data-wdx-pill hidden>Preview</p>
      <p class="wdx-partial" data-wdx-partial id="wdx-limit-note" role="status" hidden><span></span>
        <span></span></p>
      <button type="button" class="wdx-limit-open" aria-haspopup="dialog" aria-labelledby="wdx-limit-title wdx-limit-label" aria-describedby="wdx-limit-note" title="3D preview">${svg('info')}<span id="wdx-limit-label" data-no-i18n></span></button>
      <dialog class="wdx-dlg wdx-limit-dlg" aria-labelledby="wdx-limit-title">
        <div class="wdx-dlg-box"><h2 id="wdx-limit-title">3D preview</h2><p data-no-i18n></p>
          <div class="wdx-dlg-acts"><button type="button" class="btn" data-wdx-dlg-close>Close</button></div></div>
      </dialog>
      <p class="wdx-busy" data-wdx-busy hidden><span class="wdx-busy-s" aria-hidden="true"></span><span class="vh">Loading</span></p>
      <p class="wdx-hd" data-wdx-hd hidden><span class="wdx-hd-dot" aria-hidden="true"></span><span data-wdx-hd-text></span></p>
      <div class="wdx-msg" data-wdx-msg hidden><p data-wdx-msg-text></p><button type="button" class="btn small" data-wdx-retry hidden>Show in 3D</button></div>
      <pre class="wdx-perf" data-wdx-perf data-no-i18n hidden></pre>
      <div class="wdx-cams" role="toolbar" aria-label="3D view controls">
        <div class="wdx-cams-row wdx-cams-tools" data-wdx-rove="cam-tools">
          <button type="button" class="btn small quiet wdx-cam-m" data-wdx-cam-menu aria-expanded="false" aria-controls="wdx-cam-pop" aria-labelledby="wdx-cam-l wdx-cam-now" title="Camera presets">${svg('camera')}<span class="vh" id="wdx-cam-l">Camera presets</span><span id="wdx-cam-now" data-wdx-cam-now>${CAM_LABEL[cam.preset]}</span>${svg('chevron-down')}</button>
          <span class="wdx-cams-sep" aria-hidden="true"></span>
          ${ico('refresh', 'Turntable', 'data-wdx-spin aria-pressed="false"')}${ico('wind', 'Idle animation', `data-wdx-idle aria-pressed="${idle.on && !reduced()}"${reduced() ? ' disabled' : ''}`)}${ico('user', 'Arms out, to check the fit', `data-wdx-arms aria-pressed="${armsOut}"`)}${ico('restore', 'Reset view', 'data-wdx-reset')}
        </div>
        <div class="wdx-cam-pop" id="wdx-cam-pop" data-wdx-cam-pop role="group" aria-label="Camera presets" hidden>
          <div class="wdx-cams-row wdx-cams-presets" data-wdx-rove="cams">${CAMERAS.map(camBtn).join('')}</div>
          <div class="wdx-cams-row wdx-cams-turn" data-wdx-rove="cam-turn">${ico('dpad-left', 'Turn left', 'data-wdx-turn="-1"')}${ico('dpad-right', 'Turn right', 'data-wdx-turn="1"')}${ico('minus', 'Zoom out', 'data-wdx-zoom="1"')}${ico('plus', 'Zoom in', 'data-wdx-zoom="-1"')}</div>
        </div>
      </div>
    </div>`);
    const $ = s => el.querySelector(s);
    dom = {view: $('[data-wdx-view]'), canvas: $('[data-wdx-canvas]'), ghost: $('[data-wdx-ghost]'), pill: $('[data-wdx-pill]'), hd: $('[data-wdx-hd]'), busy: $('[data-wdx-busy]'),
      partial: $('[data-wdx-partial]'), hdText: $('[data-wdx-hd-text]'), msg: $('[data-wdx-msg]'), msgText: $('[data-wdx-msg-text]'), retry: $('[data-wdx-retry]'), perf: $('[data-wdx-perf]'),
      limitOpen: $('.wdx-limit-open'), limitDlg: $('.wdx-limit-dlg'), limitCopy: $('.wdx-limit-dlg p'),
      camMenu: $('[data-wdx-cam-menu]'), camPop: $('[data-wdx-cam-pop]'), camNow: $('[data-wdx-cam-now]')};
    if (zemaStage()) {
      dom.msgText.setAttribute('role', 'status');
      dom.retry.innerHTML = svg('refresh') + '<span>Show in 3D</span>';
    }
    const s0 = store?.get?.().camera;
    if (s0?.preset && CAMERAS.includes(s0.preset)) cam.preset = s0.preset;
    cam.turntable = !!s0?.turntable && !reduced();
    syncBar();
    const on = (node, ev, f, o) => { node.addEventListener(ev, f, o); offs.push(() => node.removeEventListener(ev, f, o)); };
    on(dom.view, 'click', e => {
      const b = e.target.closest?.('button');
      if (!b || !dom.view.contains(b)) return;
      if (b.dataset.wdxCam) {
        const fromMenu = dom.camPop?.contains(b);
        camera(b.dataset.wdxCam); camPop(false);
        if (fromMenu) dom.camMenu?.focus({preventScroll: true});
      }
      else if ('wdxCamMenu' in b.dataset) camPop(dom.camPop?.hidden);
      else if ('wdxIdle' in b.dataset) setIdle(!idle.on);
      else if (b.dataset.wdxTurn) turn(Number(b.dataset.wdxTurn) * 0.4);
      else if (b.dataset.wdxZoom) zoomBy(Number(b.dataset.wdxZoom) > 0 ? 1 / 0.82 : 0.82);
      else if ('wdxSpin' in b.dataset) setTurntable(!cam.turntable);
      else if ('wdxArms' in b.dataset) setArmsOut(!armsOut);
      else if ('wdxReset' in b.dataset) camera('reset');
      else if ('wdxRetry' in b.dataset) retryView();
      else if (b === dom.limitOpen) {
        dom.limitCopy.textContent = dom.partial.textContent;
        dom.limitDlg.showModal();
      }
    });
    on(dom.canvas, 'keydown', onKey);
    on(dom.canvas, 'sg-3d-lost', onLost);
    // the camera presets' panel: Esc closes it (focus back on its button), a press elsewhere too
    on(dom.view, 'keydown', e => { if (e.key === 'Escape' && dom.camPop && !dom.camPop.hidden) { e.preventDefault(); e.stopPropagation(); camPop(false); dom.camMenu?.focus(); } });
    on(document, 'pointerdown', e => { if (dom.camPop && !dom.camPop.hidden && !e.target.closest?.('[data-wdx-cam-pop], [data-wdx-cam-menu]')) camPop(false); }, true);
    // the idle animation only while the tab is shown and the stage is on the screen; never with reduced motion
    on(document, 'visibilitychange', () => { idle.shown = document.visibilityState !== 'hidden'; if (idle.shown) view?.wake?.(); });
    if (typeof IntersectionObserver === 'function') {
      const io = new IntersectionObserver(es => { for (const x of es) idle.seen = x.isIntersecting; if (idle.seen) view?.wake?.(); });
      io.observe(dom.canvas);
      offs.push(() => io.disconnect());
    }
    if (rmq?.addEventListener) on(rmq, 'change', e => {
      // Suspend a running turntable without overwriting the user's preference.
      setTurntable(!e.matches && !!store?.get?.().camera?.turntable, false);
    });
    // Re-level the idle pose in place on a design switch. The camera, pose
    // clock and the user's active drag belong to this mounted viewer.
    if (typeof MutationObserver === 'function' && typeof document !== 'undefined' && document.documentElement) {
      const root = document.documentElement;
      let level = root.hasAttribute('data-z-outfit');
      const design = new MutationObserver(() => {
        const next = root.hasAttribute('data-z-outfit');
        if (next === level) return;
        level = next;
        if (!disposed && view?.base) { pose(true); view.render(); }
      });
      design.observe(root, {attributes: true, attributeFilter: ['data-z-outfit']});
      offs.push(() => design.disconnect());
    }
    // pointer: a click without a drag picks, a double click frames the piece
    let down = null;
    on(dom.canvas, 'pointerdown', e => { down = {x: e.clientX, y: e.clientY, at: performance.now()}; });
    on(dom.canvas, 'pointerup', e => {
      if (!down) return;
      const moved = Math.hypot(e.clientX - down.x, e.clientY - down.y), quick = performance.now() - down.at < 600;
      down = null;
      if (moved < 6 && quick) pickAt(e.clientX, e.clientY, false);
    });
    on(dom.canvas, 'dblclick', e => pickAt(e.clientX, e.clientY, true));
    if (bus) {
      offs.push(bus.on('outfit:change', d => { if (d?.who === who) dress(d.outfit?.pieces || []); }));
      offs.push(bus.on('item:preview', d => { if (!d?.who || d.who === who) preview(d.id); }));
      // the end of a preview waits a moment: a try-on of the same piece (item:try right after) hands the preview over
      // to the piece instead, so the old piece never shows for a frame in between
      offs.push(bus.on('item:preview-end', () => { const p = pv; if (!p) return; clearTimeout(p.endTimer); p.endTimer = setTimeout(() => { if (pv === p && !p.handoff) endPreview(); }, 0); }));
      offs.push(bus.on('item:select', d => highlight(d?.id || null)));
      offs.push(bus.on('quality:change', d => setQuality(d?.quality, {hdplus: d?.hdplus})));
      offs.push(bus.on('light:change', () => view?.render()));
      offs.push(bus.on('host:update', onHostUpdate));
      // Photo mode frames and shoots the still pose
      offs.push(bus.on('photo:open', () => holdPose(true)));
      offs.push(bus.on('photo:close', () => holdPose(false)));
    }
    if (store?.subscribe) offs.push(store.subscribe(s => { const tt = !!s.camera?.turntable && !reduced(); if (tt !== cam.turntable) setTurntable(tt, false); }, ['camera']));
    // Frame the first Looks visit like a fitting mirror. A drag, zoom or
    // explicit camera choice always wins. Design switches never set a pose.
    if (store?.subscribe) {
      let panel = store.get().ui?.panel;
      offs.push(store.subscribe(s => {
        const next = s.ui?.panel;
        if (next === panel) return;
        panel = next;
        if (next === 'looks' && !cam.moved && !cam.active && !cam.chosen && s.camera?.auto !== false &&
            cam.preset === 'three-quarter' && dom.view?.closest?.(':root[data-z-outfit]:not([data-z-medium])')) camera('upper');
      }, ['ui']));
    }
    if (ctx.prefs?.get?.('viewerPerf', false)) dom.perf.hidden = false;
    // the stage resized (the phone's sheet, a rotation, the rail): the preset framed again unless the camera was moved
    if (typeof ResizeObserver === 'function') {
      let last = '';
      const ro = new ResizeObserver(() => {
        const k = `${dom.canvas.clientWidth}x${dom.canvas.clientHeight}`;
        if (k === last) return;
        last = k;
        if (view?.renderer && base && !cam.moved && !cam.active) requestAnimationFrame(() => camera(cam.preset, {instant: true}));
      });
      ro.observe(dom.canvas);
      offs.push(() => ro.disconnect());
    }
  }
  function syncBar() {
    if (!dom.view) return;
    for (const b of dom.view.querySelectorAll('[data-wdx-cam]')) b.setAttribute('aria-pressed', String(b.dataset.wdxCam === cam.preset));
    if (dom.camNow && dom.camNow.textContent !== t(CAM_LABEL[cam.preset])) dom.camNow.textContent = CAM_LABEL[cam.preset];
    dom.view.querySelector('[data-wdx-spin]')?.setAttribute('aria-pressed', String(cam.turntable));
    dom.view.querySelector('[data-wdx-arms]')?.setAttribute('aria-pressed', String(armsOut));
    const ib = dom.view.querySelector('[data-wdx-idle]');
    if (ib) {
      const rm = calm();
      ib.setAttribute('aria-pressed', String(idle.on && !rm));
      ib.disabled = rm;
      const label = rm ? 'Idle animation is off while your system asks for less motion.' : 'Idle animation';
      if (ib.getAttribute('title') !== label) { ib.setAttribute('title', label); ib.setAttribute('aria-label', label); }
    }
  }
  // the camera presets' panel (the bar's Camera presets button)
  function camPop(open) {
    if (!dom.camPop || !dom.camMenu) return;
    dom.camPop.hidden = !open;
    dom.camMenu.setAttribute('aria-expanded', String(!!open));
    if (open) (dom.camPop.querySelector('[data-wdx-cam][aria-pressed="true"]') || dom.camPop.querySelector('button'))?.focus();
  }
  function note(text, retry = false) {
    if (!dom.msg) return;
    dom.msg.hidden = !text;
    dom.msgText.textContent = text || '';
    dom.retry.hidden = !retry;
    if (dom.retry.title) dom.retry.removeAttribute('title');
  }
  // A failed catalogue is cached by the page. Rebuilding the canvas
  // against the same missing character would just repeat the error.
  const zemaStage = () => dom.view?.ownerDocument?.documentElement?.hasAttribute('data-z-outfit');
  function modelMissing() {
    const text = t('Couldn’t get the model. Check your internet connection and try again.');
    note(text, true);
    if (!zemaStage()) return;
    const detail = document.createElement('span'), brief = document.createElement('span');
    detail.textContent = text;
    brief.className = 'wdx-msg-brief';
    brief.textContent = t('The 3D preview is unavailable.');
    brief.title = text;
    dom.msgText.replaceChildren(detail, brief);
    dom.retry.title = text;
  }
  async function retryView() {
    const button = dom.retry;
    if (button.getAttribute('aria-disabled') === 'true') return;
    lostNote = '';
    if (zemaStage() && !charOf(who) && host.retryModels3d) {
      const doc = button.ownerDocument;
      const restore = doc.activeElement === button;
      button.setAttribute('aria-disabled', 'true');
      button.setAttribute('aria-busy', 'true');
      note(t('Loading the 3D model…'), true);
      waitModels = null;
      try { await host.retryModels3d(); }
      catch { /* the page retains the reason when the request fails */ }
      finally {
        button.removeAttribute('aria-disabled');
        button.removeAttribute('aria-busy');
      }
      if (disposed || paused) return;
      if (!charOf(who)) {
        modelMissing();
        if (restore && doc.activeElement === doc.body) button.focus({preventScroll: true});
        return;
      }
      if (restore && (doc.activeElement === doc.body || doc.activeElement === button)) dom.canvas.focus({preventScroll: true});
    }
    note('');
    await rebuild();
  }
  function ghost(on) {
    if (dom.ghost) dom.ghost.hidden = !on;
    if (on) hideLimits();
    if (!on) covered3d(false);
  }
  // 1.70.0: a character just made stays behind the silhouette until the clothes are on (never stood there undressed),
  // DRESS_WAIT at the latest, when the pieces that made it are shown
  const DRESS_WAIT = 20000;
  let coverT = 0;
  function covered3d(on) {
    clearTimeout(coverT); coverT = 0;
    dom.view?.classList.toggle('wdx-is-dressing', !!on);
    if (on) coverT = setTimeout(() => ghost(false), DRESS_WAIT);
  }
  function hideLimits() {
    if (dom.partial) dom.partial.hidden = true;
    if (dom.limitDlg?.open) dom.limitDlg.close();
  }
  // A borrowed hairstyle after the separator does not change the body on display.
  const requestedBody = () => npcWant.split('|', 1)[0];
  function modelNote() {
    if (!base || base.model || !requestedBody() || lk || paused) return '';
    return t(requestedBody() === MIXED ? 'Mixed looks use {0} in 3D.' :
      'This look isn’t available in 3D. Showing {0}.', base.who === 'jason' ? 'Jason' : 'Lucia');
  }
  // The chosen look and outfit stay editable even if the stage can only show part of them.
  function previewLimits() {
    const el = dom.partial;
    if (!el) return;
    if (!base || lk || paused) { hideLimits(); return; }
    const model = modelNote(), notes = [model].filter(Boolean);
    const visible = variantReport().filter(p => !selected.get(p.id).hidden);
    const missing = visible.filter(p => p.status === 'unavailable' || p.status === 'missing' || p.status === 'failed');
    const names = missing.map(p => selected.get(p.id).name).filter(Boolean);
    if (base.hairMissing) names.unshift(t('Hair'));
    if (missing.some(p => p.status === 'unavailable')) notes.push(t('No 3D preview for this style.'));
    if (missing.some(p => p.status === 'missing')) notes.push(t('No 3D preview for this one'));
    if (base.hairMissing || missing.some(p => p.status === 'failed')) notes.push(t('Some 3D models couldn’t load.'));
    if (missing.some(p => slots.has(p.id))) notes.push(t('Showing the previous style.'));
    if (!notes.length) { hideLimits(); return; }
    el.hidden = false;
    ctx.clearModelNote?.();
    const main = notes.join('\n'), detail = names.length ? names.join(' · ') : notes.length === 1 && !npcWant ? t('You can still edit the outfit.') : '';
    if (el.firstElementChild.textContent !== main) el.firstElementChild.textContent = main;
    if (el.lastElementChild.textContent !== detail) el.lastElementChild.textContent = detail;
    el.lastElementChild.toggleAttribute('data-no-i18n', !!names.length);
    // On a short stage the complete explanation opens from a compact, keyboard-accessible control.
    const label = model ? (base.who === 'jason' ? 'Jason' : 'Lucia') : names[0] || '3D';
    const text = dom.limitOpen.lastElementChild;
    if (text.textContent !== label) text.textContent = label;
    if (dom.limitDlg.open && dom.limitCopy.textContent !== el.textContent) dom.limitCopy.textContent = el.textContent;
  }

  // ---- the view
  async function ensureView() {
    if (view?.renderer) return view;
    if (!el || disposed) return null;
    const P = await parts();
    if (view?.renderer || disposed) return view;
    quality = normQ(host.quality?.() || quality);
    let v;
    try {
      v = new P.V.Viewer(dom.canvas, {view: [0.62, 0.1, 1], quality: quality === 'hdp' ? 'hd' : quality, floor: true, backdrop: 'wardrobe', backdropButton: false, backdropAuto: false, onDemand: true,
        hair: () => false, onTick: tick, onChange: drawn});
    } catch (e) {
      note(e?.code === 'webgl' ? t('This browser can’t show 3D models (WebGL is off or not supported). If it worked before, close Save Garage completely and start it again. If that doesn’t help, update the driver of your graphics card.')
        : t('The 3D viewer couldn’t start in this browser.'));
      emit('error', {module: NAME, code: 'webgl', detail: String(e?.message || e)});
      return null;
    }
    view = v;
    if (quality !== 'simple' && view.quality === 'simple') quality = 'simple';      // a software driver: Simple unless picked
    syncBar();                                                                   // (the idle switch's default knows the driver now)
    built++;
    const {THREE, S, H} = P;
    hairShared = H.sharedUniforms(THREE);
    faceU = P.L.faceUniforms(THREE);
    if (mk.id) makeup(mk.id, {url: mk.url});
    slicer = S.createSlicer({budget: 8});
    cache ||= new S.ByteLRU(S.CACHE_BYTES[quality === 'hdp' ? 'hd' : quality] || S.CACHE_BYTES.web, {onEvict: e => freeTemplate(e)});
    queue ||= S.createQueue({fetch: (src, o) => P.V.fetchModel(src, o)});
    // the viewer's meshopt decoder, in slices: each buffer view waits for the frame's budget first
    const dec = view.loader?.meshoptDecoder;
    if (dec?.decodeGltfBuffer) view.loader.setMeshoptDecoder({supported: true, ready: dec.ready || Promise.resolve(), decodeGltfBuffer: dec.decodeGltfBuffer,
      decodeGltfBufferAsync: async (count, size, source, mode, filter) => { await slicer.yield(); const out = new Uint8Array(count * size); dec.decodeGltfBuffer(out, count, size, source, mode, filter); return out; }});
    const c = view.controls;
    c.enableDamping = true; c.dampingFactor = 0.14; c.rotateSpeed = 0.8; c.zoomSpeed = 0.9;
    c.addEventListener('start', () => { cam.active = true; cam.moved = true; cam.tween = null; view.wake?.(); });
    c.addEventListener('end', () => { cam.active = false; view.wake?.(); });
    view.scene.background = null;
    view.drawHook = stillDraw;
    makeContact();
    try { stage?.apply?.(three()); } catch (e) { emit('error', {module: NAME, code: 'stage', detail: String(e?.message || e)}); }
    return view;
  }
  // ---- the still picture (viewer-still.js): once nothing has moved for a moment, the view is drawn again PASSES
  // times, jittered and averaged (smooth edges, soft shadows, soft hair, ambient occlusion), then stops (0 frames a
  // second). Not on Simple (a software driver) unless the 'still' preference asks for it
  const still = {obj: null, go: false, since: 0};
  function stillWanted() {
    if (!view?.renderer || !base) return false;
    const pref = ctx.prefs?.get?.('still', null);
    if (pref === false) return false;
    return pref === true || (view.quality !== 'simple' && !view.software);
  }
  function stillPasses() { return phone() ? 12 : M.Sl.PASSES[view.quality === 'hd' ? 'hd' : 'web']; }
  function stillDraw(r, sc, c) {
    if (!still.go) { still.obj?.reset(); return null; }
    still.go = false;
    if (!still.obj) still.obj = M.Sl.createStill(M.THREE, r, {passes: stillPasses(), ao: !phone()});
    still.obj.max = stillPasses();
    return still.obj.step(sc, c, {key: stage?.key || null, exposure: r.toneMappingExposure, mode: M.Sl.toneMode(M.THREE, r)});
  }
  function stillTick(now, moving) {
    if (!stillWanted()) return false;
    if (moving) { still.obj?.reset(); return false; }
    const quiet = now - Math.max(view.changedAt || 0, still.since);
    if (quiet < M.Sl.DELAY_MS) return true;                 // keep ticking until the view has been still long enough
    if (still.obj?.done) return false;
    still.go = true; view.dirty = true;
    return true;
  }
  // ---- soft contact shadows under the feet and the body (the floor's own shadow is the key light's)
  let contact = null;
  function makeContact() {
    const {THREE} = M;
    if (typeof document === 'undefined' || !view?.ground) return;
    const c = document.createElement('canvas');
    c.width = c.height = 64;
    const g = c.getContext('2d'), grad = g.createRadialGradient(32, 32, 0, 32, 32, 32);
    grad.addColorStop(0, 'rgba(0,0,0,1)'); grad.addColorStop(0.45, 'rgba(0,0,0,0.55)'); grad.addColorStop(1, 'rgba(0,0,0,0)');
    g.fillStyle = grad; g.fillRect(0, 0, 64, 64);
    const tex = new THREE.CanvasTexture(c);
    const mk = o => { const m = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({map: tex, color: 0x000000, transparent: true, depthWrite: false, opacity: o, toneMapped: false}));
      m.rotation.x = -Math.PI / 2; m.renderOrder = -1; m.userData.sgBase = o; return m; };
    contact = {group: new THREE.Group(), feet: [mk(0.5), mk(0.5)], body: mk(0.22), tex};
    contact.group.name = 'wdx-contact';
    contact.group.add(contact.body, ...contact.feet);
    contact.group.visible = false;
    view.scene.add(contact.group);
  }
  function placeContact() {
    if (!contact || !view?.base) return;
    const {THREE} = M, b = n => view.base.bones.get(n), y = (view.ground?.position.y ?? 0) + 0.0015;
    const at = o => o.getWorldPosition(new THREE.Vector3());
    let ok = false;
    ['L', 'R'].forEach((side, i) => {
      const foot = b(`SKEL_${side}_Foot`), toe = b(`SKEL_${side}_Toe0`), m = contact.feet[i];
      if (!foot || !toe) { m.visible = false; return; }
      const f = at(foot), t = at(toe), d = t.clone().sub(f); d.y = 0;
      const len = Math.max(0.12, d.length() * 1.9);
      m.position.set((f.x + t.x) / 2 + d.x * 0.15, y, (f.z + t.z) / 2 + d.z * 0.15);
      m.rotation.set(-Math.PI / 2, 0, Math.atan2(d.x, d.z) + Math.PI / 2);
      m.scale.set(len, 0.11, 1);
      m.visible = true; ok = true;
    });
    const pel = b('SKEL_Pelvis') || b('SKEL_ROOT');
    if (pel) { const p = at(pel); contact.body.position.set(p.x, y - 0.0005, p.z); contact.body.scale.set(0.62, 0.42, 1); }
    contact.group.visible = ok && !!view.ground?.visible;
  }
  function syncContact() {
    if (!contact || !view?.ground) return;
    const k = Math.min(1.6, (view.ground.material?.opacity ?? 0.32) / 0.32);
    for (const m of [contact.body, ...contact.feet]) m.material.opacity = m.userData.sgBase * k;
    contact.group.visible = contact.group.visible && !!view.ground.visible;
  }
  const normQ = x => (['simple', 'web', 'hd', 'hdp'].includes(x) ? x : 'web');
  // the frame hook: eased camera, damping, turntable, fades; true while anything still moves
  function tick(now) {
    if (!view) return false;
    let more = false;
    const tween = !!cam.tween;
    if (cam.tween) {
      const k = Math.min(1, (now - cam.tween.t0) / cam.tween.ms), e = M.C.easeInOut(k), p = cam.tween.path(e);
      view.controls.target.copy(p.target); view.camera.position.copy(p.position);
      if (k >= 1) cam.tween = null; else more = true;
      view.dirty = true;
    }
    // A media-query change can arrive after this frame. Stop before
    // applying another rotation, without changing the saved camera.
    if (cam.turntable && calm()) setTurntable(false, false);
    if (cam.turntable) { orbit(0.0045, 0); more = true; view.dirty = true; }
    const damped = view.controls.update();
    if (damped) { view.dirty = true; more = true; }
    if (cam.active) more = true;
    for (const f of fades) {                       // (a Set may lose its entry while it is walked)
      const k = Math.min(1, (now - f.t0) / f.ms);
      for (const U of f.ins) { U.sgFade.value = k; U.sgFadeSide.value = 0; }
      for (const U of f.outs) { U.sgFade.value = k; U.sgFadeSide.value = 1; }
      view.dirty = true;
      if (k >= 1) { fades.delete(f); f.done(); } else more = true;
    }
    keepAboveFloor();
    syncShared();
    syncContact();
    // the idle animation: held while the camera is moved by hand or eased (not by the turntable)
    if (idleTick(now, cam.active || tween || (damped && !cam.turntable))) more = true;
    const moving = more || inflight.size > 0 || loading.size > 0 || coverBusy || idle.active;
    if (stillTick(now, moving)) more = true;
    return more;
  }
  // ---- the idle animation (viewer-idle.js)
  function idleWanted() {
    return idle.on && !calm() && !armsOut && !paused && idle.holds === 0 && !lk && !!base && !!view?.base && !store?.get?.().ui?.photo;
  }
  function idleFps() {
    const F = M.I.IDLE.fps;
    if (idle.fixed > 0) return Math.min(60, idle.fixed);
    return view.software ? F.slow : (phone() || view.quality === 'simple') ? F.phone : F.desktop;
  }
  // the time between idle frames: the frame rate's, or longer where a frame costs much (a quarter of the time at most)
  function idleGap() {
    const base = 1000 / idle.fps;
    return idle.fixed > 0 ? base : Math.max(base, idle.cost * M.I.IDLE.duty);
  }
  // the rig on the body as it stands now: bound again after a change of pose, of pieces or of the body
  function idleBind() {
    const v = view, I = M.I;
    if (!v?.base) return false;
    // the pieces are looked at again only after the view changed (render() marks it; the idle frames themselves don't)
    if (idle.rig?.base === v.base && idle.ver === stance.ver && !idle.rebind) {
      if (v.changedAt === idle.change) return true;
      idle.change = v.changedAt;
      const roots = [...v.slots.values()].map(x => x.root);
      if (roots.length === idle.roots.length && roots.every((r, i) => r === idle.roots[i])) return true;
    }
    const roots = [...v.slots.values()].map(x => x.root);
    idle.rig ||= I.createIdle(M.THREE);
    // the standing pose back first, unless Viewer.setStance posed every bone afresh (a new stance.ver)
    if (idle.rig.base === v.base && idle.ver === stance.ver) idle.rig.neutral(); else idle.rig.forget();
    const grafted = [], loose = [];
    for (const sl of v.slots.values()) {
      for (const b of sl.root.userData.sgGrafted || []) grafted.push(b);
      if (sl.bound) continue;
      // what isn't skinned follows the bone it sits on: strand hair the bone most of its strands hang from, the rest the head
      let name = sl.root.userData.sgFollowBone || 'SKEL_Head';
      sl.root.traverse(o => { const U = o.geometry?.userData; if (U?.sgSegBone && U.sgBoneNames?.length) name = mainBone(U) || name; });
      const bone = v.base.bones.get(name) || v.base.bones.get('SKEL_Head');
      if (bone) loose.push({root: sl.root, bone});
    }
    idle.rig.bind(v.base, {grafted, loose});
    idle.ver = stance.ver; idle.roots = roots; idle.rebind = false; idle.change = v.changedAt; idle.fps = idleFps();
    return true;
  }
  function mainBone(U) {
    const n = new Uint32Array(U.sgBoneNames.length);
    for (let i = 0; i < U.sgSegBone.length; i++) n[U.sgSegBone[i]]++;
    let best = 0;
    for (let i = 1; i < n.length; i++) if (n[i] > n[best]) best = i;
    return U.sgBoneNames[best];
  }
  // one frame's worth: answers whether it wants the next frame. held: the camera is being moved
  function idleTick(now, held) {
    const I = M?.I;
    if (!I || !view) return false;
    const dt = idle.prev ? Math.min(I.IDLE.maxStepMs, Math.max(0, now - idle.prev)) : 0;
    idle.prev = now;
    if (held) idle.quietAt = now;
    if (idle.holds > 0 || !idleWanted()) {
      // a photo or a picture wants the still pose at once; turned off, it eases back to it
      if (idle.holds > 0 || calm() || armsOut || paused || lk || !view.base) idle.amp = 0;
      else idle.amp = Math.max(0, idle.amp - dt / I.IDLE.outMs);
      if (idle.amp > 0 && idleBind()) { idle.rig.apply(idle.clock, I.ease(idle.amp)); view.dirty = true; idle.active = true; return true; }
      if (idle.rig?.posed) { idle.rig.neutral(); view.render(); }
      idle.active = false;
      return false;
    }
    if (!idle.shown || !idle.seen) { idle.active = false; return false; }      // frozen as it is until it is seen again
    idle.active = true;
    if (now - idle.quietAt < I.IDLE.resumeMs) return true;                      // the camera moved a moment ago: wait
    if (!idleBind()) { idle.active = false; return false; }
    idle.clock += dt / 1000;
    idle.amp = Math.min(1, idle.amp + dt / I.IDLE.inMs);
    // what the last idle frame cost to draw (the view's own frame time), averaged
    if (idle.at && view.frameInfo?.at >= idle.at) { const ms = view.frameInfo.ms || 0; idle.cost = idle.cost ? idle.cost * 0.75 + ms * 0.25 : ms; idle.at = 0; }
    if (now - idle.drawn < idleGap() - 2) return true;                           // a gentle frame rate: not every frame
    idle.drawn = now; idle.at = now;
    idle.rig.apply(idle.clock, I.ease(idle.amp));
    view.dirty = true;
    return true;
  }
  function setIdle(on) {
    idle.pick = !!on;
    ctx.prefs?.set?.('idle', idle.pick);
    syncBar();
    view?.wake?.();
  }
  // the still pose while a photo or a picture is drawn (Photo mode, lighting.capture, renderTo): holdPose(true) puts it
  // on at once, holdPose(false) lets the idle animation carry on; holds count, so they can overlap
  function holdPose(on) {
    idle.holds = Math.max(0, idle.holds + (on ? 1 : -1));
    if (idle.holds > 0) { idle.amp = 0; if (idle.rig?.posed) { idle.rig.neutral(); view?.base?.root.updateMatrixWorld(true); view?.render(); } idle.active = false; }
    else view?.wake?.();
    return idle.holds;
  }
  function syncShared() {
    if (!hairShared || !view?.renderer) return;
    const s = view.renderer.getDrawingBufferSize(new M.THREE.Vector2());
    hairShared.sgRes.value.copy(s);
    const e = view.scene.environment ? (view.scene.environmentIntensity ?? 1) : 0;
    hairShared.sgAmbient.value.setScalar(0.05 + 0.3 * e);
  }
  function keepAboveFloor() {
    const floor = view?.ground?.visible ? view.ground.position.y + 0.04 : null;
    if (floor != null && view.camera.position.y < floor) view.camera.position.y = floor;
  }
  // after each frame: the counters
  function drawn() {
    const now = performance.now();
    perf.draws.push(now);
    while (perf.draws.length && now - perf.draws[0] > 1000) perf.draws.shift();
    if (dom.perf && !dom.perf.hidden) {
      const s = stats();
      dom.perf.textContent = `${s.fps} fps  ${s.frameMs.toFixed(1)} ms\n${s.drawCalls} calls  ${(s.triangles / 1000).toFixed(0)}k tris\n${(s.gpuBytes / 1048576).toFixed(0)} MB  ${s.tier}  HD ${s.hd.done}/${s.hd.total}`;
    }
  }

  // ---- reading models: fetch (queue), parse (sliced), strand hair, normals, seams, pictures, then kept (cache)
  const inflight = new Map();
  function hasSurface(root) {
    let found = false;
    root.traverseVisible(o => {
      if (found || !o.isMesh || o.count === 0) return;
      const g = o.geometry, n = g.getAttribute('position')?.count || 0;
      if (n < 3 || g.instanceCount === 0) return;
      const {start, count} = g.drawRange;
      found = Math.min(count, (g.index?.count ?? n) - start) >= 3;
    });
    return found;
  }
  function template(src, tier, {signal, priority = 0, kind = 'garment'} = {}) {
    const key = `${src.url}|${quality === 'simple' ? 's' : 'f'}`;
    const hit = cache.get(key);
    if (hit) return Promise.resolve({...hit, key});
    let job = inflight.get(key);
    if (!job || job.ctl.signal.aborted) {                       // a job everyone left is finishing: start afresh
      const ctl = new AbortController();
      job = {ctl, askers: 0};
      job.promise = (async () => {
        const buf = await queue.get(src, {tier, priority, signal: ctl.signal});
        await slicer.yield();
        if (!view?.renderer) throw abortErr();
        const v = view, {THREE, S, H, L, V} = M;
        let obj;
        try { obj = await v.parse(buf, {meshopt: !!src.meshopt}); }
        catch (e) {
          if (e?.code === 'bad') v.discardModel(src, buf);
          throw e;
        }
        L.fixNormals(obj, S.greenUp(src.url));
        const segs = H.countSegments(obj);
        if (segs) await H.buildAll(THREE, obj, {shared: hairShared, msaa: v.quality !== 'simple', tier, phone: phone(), yieldFn: () => slicer.yield()});
        // A skeleton can parse successfully. Check after strand conversion, before replacing a working model.
        if (!hasSurface(obj)) {
          freeTemplate({root: obj});
          v.discardModel(src, buf);
          throw new V.ModelError('bad', 'No drawable mesh');
        }
        if (kind === 'base') { await slicer.yield(); L.weldSeams(THREE, obj); await slicer.yield(); L.markInset(THREE, obj); }
        V.shareTree(obj);
        await L.uploadTextures(v.renderer, obj, slicer);
        try { if (v.renderer && v === view) await Promise.race([v.renderer.compileAsync(obj, v.camera, v.scene), new Promise(r => setTimeout(r, 1500))]); } catch { /* compiled when drawn */ }
        const bytes = S.estimateBytes(obj);
        const entry = {root: obj, bytes, tier, segs, url: src.url};
        if (v !== view) { freeTemplate(entry); throw abortErr(); }
        cache.set(key, entry, bytes);
        return entry;
      })().finally(() => { if (inflight.get(key) === job) inflight.delete(key); });
      job.promise.catch(() => {});
      inflight.set(key, job);
    }
    job.askers++;
    return new Promise((res, rej) => {
      let left = false;
      const leave = () => { if (left) return; left = true; if (--job.askers <= 0) job.ctl.abort(); };
      if (signal) {
        if (signal.aborted) { leave(); rej(abortErr()); return; }
        signal.addEventListener('abort', () => { leave(); rej(abortErr()); }, {once: true});
      }
      job.promise.then(e => { left = true; res({...e, key}); }, e => { left = true; rej(e); });
    });
  }
  function freeTemplate(e) {
    e?.root?.traverse(o => {
      if (o.geometry) { delete o.geometry.userData.sgCached; o.geometry.userData.sgLine?.dispose?.(); o.geometry.dispose(); }
      for (const m of [].concat(o.material || [])) { for (const x of Object.values(m || {})) if (x?.isTexture) { delete x.userData.sgCached; x.dispose(); } m?.dispose?.(); }
    });
    perf.bytesDirty = true;
  }
  // a copy of a kept model for one place on the body: own materials (tint, fades, glow), own index (culling), the
  // kept model's buffers and pictures
  function instance(entry, U, {base: isBase = false} = {}) {
    const {V, L, THREE, H} = M, c = V.copyScene(entry.root);
    V.shareGeometry(c);
    c.traverse(o => {
      if (!o.isMesh) return;
      o.userData.sgOwn = true;
      for (const m of [].concat(o.material)) if (m.color) m.userData.sgBase = m.color.clone();
    });
    hairLod ||= H.hairLod(THREE, () => !!dom.view?.ownerDocument?.documentElement?.hasAttribute('data-z-outfit'));
    L.patchTree(THREE, c, U, {base: isBase, face: faceU, shared: hairShared, raycast: H.hairRaycast(THREE), lod: hairLod});
    c.userData.sgU = U;
    cache.pin(entry.key);
    perf.bytesDirty = true;
    return c;
  }
  const unpin = key => { if (key) cache?.unpin(key); perf.bytesDirty = true; };

  // ---- the character
  async function setCharacter(w, opts = {}) {
    const cj = ++charJob;
    try { return await makeCharacter(w, opts, cj); } finally { if (charBusy === cj) charBusy = 0; }
  }
  async function makeCharacter(w, {shape: sh = '', deferDress = false} = {}, cj = charJob) {
    if (w !== 'lucia' && w !== 'jason') return;
    const same = w === who && sh === shape && base?.who === w && base.player === charOf(w) && base.src === C?.base
      && !charBusy && view?.renderer && npcNow(w) === npcWant && !base.retryNpc && !base.hairMissing;
    // A code can exist on both wearers. The shell supplies the new wearer's own outfit after the switch.
    if (who && who !== w) want = [];
    who = w; shape = sh;
    if (same) { emit('viewer:ready', {who}); return; }
    if (!el || paused) return;
    C = charOf(w);
    if (!C) {
      // The new wearer has no base. Don't leave the other person's body or pending clothes behind.
      if (view) teardown();
      npcWant = npcNow(w);
      waitModels = null;
      ghost(false);
      if (!host.models3d?.() && host.loadModels3d) { waitModels = w; note(t('Loading the 3D model…')); try { host.loadModels3d(); } catch { /* the page says why */ } }
      else if (host.models3d?.()?.failed || (zemaStage() && host.models3d?.()?.error)) modelMissing();
      else if (zemaStage() && host.models3d?.()?.loading) { waitModels = w; note(t('Loading the 3D model…')); }
      else if (chars()) modelMissing();
      return;
    }
    waitModels = null;
    charBusy = cj;
    if (!(await ensureView()) || cj !== charJob || paused || disposed) return;
    // the NPC's own model in place of the player's, when the assets have it
    npcWant = npcNow(w);
    const player = C;
    let retryNpc = false;
    if (npcWant && npcWant !== MIXED) {
      const [nid, hid] = npcWant.split('|'), index = await npcIndex(), idx = index?.[w];
      if (w !== who || cj !== charJob || paused || disposed) return;
      const n = nid && nid !== MIXED ? idx?.[nid] : null, hair = hid ? idx?.[hid] : null;
      C = M.N.charFor(C, n) || C;
      if (hair?.hair && hair.strands) C = {...C, hair: hair.hair};
      retryNpc = !index;
    }
    const v = view;
    ++dressJob;
    dressCtl?.abort(); cancelHd();
    for (const l of loading.values()) l.ctl.abort();
    loading.clear();
    dressCtl = new AbortController();
    const signal = dressCtl.signal;
    ghost(true); note('');
    let done = () => {};
    try { done = (await host.guard?.('wardrobe')) || done; } catch { /* never in the way */ }
    try {
      const {THREE, S, L} = M;
      if (cj !== charJob || v !== view) throw abortErr();
      const load = character => {
        const tiers = S.tiersFor(character.base, 'web'), hair = S.tiersFor(character.hair, 'web')[0];
        return Promise.all([template(tiers[0].src, 'web', {signal, priority: -10, kind: 'base'}),
          hair ? template(hair.src, 'web', {signal, priority: -5}).catch(e => { if (isAbort(e)) throw e; return null; }) : null]);
      };
      // The index can name a file that failed to load. Revert the whole base, including its skin masks and hair.
      const [eb, eh] = await load(C).catch(error => {
        if (isAbort(error) || !C?.npc || cj !== charJob || v !== view) throw error;
        C = player;
        retryNpc = true;
        return load(player);
      });
      if (cj !== charJob || v !== view) throw abortErr();
      clearAll();
      const U = L.pieceUniforms(THREE);
      const obj = instance(eb, U, {base: true});
      v.useBase(obj, {meshLayers: C.layers || {}});
      base = {key: eb.key, tier: 'web', uniforms: U, src: C.base, model: C?.npc || '', who: w, player, retryNpc, hairMissing: !!C.hair && !eh};
      if (dom.view?.dataset) dom.view.dataset.wdxModel = w;
      syncFace();
      if (eh) putBaseHair([{slot: 'base-hair', entry: eh, tier: 'web'}], {fade: false});
      if (sh) await applyShape(sh);
      if (cj !== charJob || v !== view) throw abortErr();
      stance.key = null; stance.feet = ''; stance.floor = v.ground ? v.ground.position.y : null; stance.y0 = v.base.root.position.y;
      pose(true);
      v.cull(false);
      framed = true;
      camera(cam.preset, {instant: true});
      if (want.length) covered3d(true); else ghost(false);
      previewLimits();
      emit('viewer:ready', {who});
      charBusy = 0;
      if (!deferDress && want.length) await dressNow(want, ++dressJob);
      if (cj === charJob) ghost(false);
      requestAnimationFrame(() => requestAnimationFrame(() => done()));
      if (cj === charJob && v === view) startHd();
    } catch (e) {
      done();
      if (isAbort(e) || cj !== charJob || v !== view) return;
      if (base && (base.who !== w || base.src !== C?.base)) { clearAll(); v.render(); }
      ghost(false);
      note(t(e?.code === 'offline' || e?.code === 'none' ? 'Couldn’t get the model. Check your internet connection and try again.' : 'The 3D viewer couldn’t start in this browser.'), true);
      emit('error', {module: NAME, code: e?.code || 'base', detail: String(e?.message || e)});
    }
  }
  function clearAll() {
    endPreview(true);
    cancelCover();
    for (const s of slots.values()) unpin(s.key);
    for (const h of baseHair) unpin(h.key);
    if (base) unpin(base.key);
    lookCtl?.abort(); lk = null;
    slots.clear(); selected.clear(); baseHair = []; base = null; lit = null;
    view?.clear();
    perf.bytesDirty = true;
  }
  // Preview an existing named pose on the mounted rig. Never write a
  // body edit or replace the active outfit, viewer, camera or undo history.
  let shapeJob = 0;
  async function previewShape(name, character) {
    const v = view, cj = charJob;
    if (who !== character || charBusy || !v?.base || !base || lk || C?.npc || (name && !C?.poses?.[name])) return false;
    const n = ++shapeJob;
    const spec = name ? await readShape(name) : null;
    if (n !== shapeJob || v !== view || !v?.base || cj !== charJob || lk || disposed || (name && !spec)) return false;
    shape = name;
    v.setPose(spec, false);
    pose(true);
    v.render();
    return true;
  }
  async function readShape(name) {
    const url = name && C?.poses?.[name];
    let pose = null;
    if (url) {
      try {
        const r = await fetch(url, {credentials: 'omit', referrerPolicy: 'no-referrer', mode: 'cors', signal: AbortSignal.timeout?.(15000)});
        if (r.ok) pose = await r.json();
      } catch { /* the story's shape stays */ }
    }
    return pose && typeof pose.bones === 'object' && pose.bones ? pose : null;
  }
  async function applyShape(name) {
    const cj = charJob, n = ++shapeJob, spec = await readShape(name);
    if (cj === charJob && n === shapeJob && !disposed) view?.setPose(spec, false);
  }
  // the default hair: one file (web, hd) or scalp and face files (HD+); nodes a worn hair piece covers stay hidden
  // Slot names are reused when changing character. Only finish our own fade.
  const ownsHair = h => view?.slots.get(h.slotKey)?.root.userData.sgU === h.uniforms;
  function putBaseHair(list, {fade = true} = {}) {
    const {THREE, L} = M, olds = baseHair, ins = [];
    const next = list.map(({slot, entry, tier}) => {
      const U = L.pieceUniforms(THREE), key = fade ? `${slot}#n` : slot;
      if (fade) U.sgFade.value = 0;
      view.putSlot(key, instance(entry, U), {defer: true});
      ins.push(U);
      return {slot, key: entry.key, slotKey: key, tier, uniforms: U};
    });
    baseHair = next;
    if (base?.hairMissing && next.length) { base.hairMissing = false; previewLimits(); }
    hairCover();
    if (!fade) { for (const h of olds) { if (!next.some(n => n.slotKey === h.slotKey)) view.removeSlot(h.slotKey, false); unpin(h.key); } view.render(); return Promise.resolve(); }
    return crossFade(ins, olds.map(h => h.uniforms)).then(() => {
      for (const h of olds) { if (ownsHair(h)) view.removeSlot(h.slotKey, false); unpin(h.key); }
      for (const h of next) if (ownsHair(h)) { view.renameSlot(h.slotKey, h.slot); h.slotKey = h.slot; }
      view?.render();
    });
  }
  // the default hair's strands under a worn piece's (a hairstyle replaces the scalp hair, keeps brows and lashes)
  function hairCover() {
    if (!view) return;
    const covered = new Set();
    for (const [k, s] of slots) {
      if (!s.item?.m3d?.hair || s.hidden || k.endsWith('#hd')) continue;
      view.slots.get(k)?.root.traverse(o => { if (o.userData?.sgHair) covered.add(o.userData.sgHair); });
    }
    if (pv?.key && view.slots.get(pv.key)) view.slots.get(pv.key).root.traverse(o => { if (o.userData?.sgHair) covered.add(o.userData.sgHair); });
    const scalp = baseHair.some(h => h.scalp && !h.fading);
    // sgHidden as well as visible: the layer culling sets every mesh's visible from sgHidden
    for (const h of baseHair) view.slots.get(h.slotKey)?.root.traverse(o => {
      if (!o.userData?.sgHair) return;
      const show = !covered.has(o.userData.sgHair) && !(scalp && !h.scalp && o.userData.sgHair === 'hair');
      o.visible = show; o.userData.sgHidden = !show;
    });
    attachLoose();
  }

  // ---- dressing
  // exactly these pieces ([{id, state, hidden}]): web tier first, what is no longer worn comes off when what replaces it
  // is drawn (so nothing flashes bare), HD after. Answers when the web tier is on screen
  async function dress(pieces = [], {reframe = false} = {}) {
    const seen = new Set();
    want = (Array.isArray(pieces) ? pieces : []).filter(p => p && HEX8.test(p.id || '') && !seen.has(p.id) && seen.add(p.id))
      .map(p => ({id: p.id, state: HEX8.test(p.state || '') ? p.state : null, hidden: !!p.hidden || veiled.has(p.id)}));
    if (!base || base.who !== who || !view?.renderer || charBusy) return; // a model being made dresses itself when drawn
    lookCtl?.abort(); hideLook();
    const job = ++dressJob;
    await dressNow(want, job);
    // Footwear can raise the head after the new character was first framed.
    // Refit once on character change. Leave manual or in-progress views alone.
    if (reframe && job === dressJob && base && !cam.moved && !cam.tween &&
        dom.view?.closest?.(':root[data-z-outfit]')) moveTo(viewOf(cam.preset), true);
  }
  const TAKE_OFF_WAIT = 9000, TAKE_OFF_LAST = 45000;
  const loading = new Map();                     // id -> {id, binding, ctl, promise}: pending web pieces
  async function dressNow(list, job) {
    const v = view;
    const prior = selected;
    selected = resolvePieces(list);
    const plan = dressPlan([...slots.values()], [...loading.values()], [...selected.values()], id => !!selected.get(id).binding && !underSkin(id));
    let changed = false, tinted = false, reconcileHd = false;
    for (const [id, s] of slots) {
      const p = selected.get(id);
      if (p?.binding !== s.binding) continue;
      if (prior.get(id)?.binding !== p.binding) reconcileHd = true;
      const tint = p.item.m3d.tint ?? null;
      if (String(s.item.m3d.tint ?? null) !== String(tint)) {
        for (const k of [id, id + '#hd']) {
          if (v.setTint(k, tint, false)) ctx.paint?.(id, v.slots.get(k).root, M.THREE);
        }
        tinted = true;
      }
      s.item = p.item;
      s.shown = p.shown;
    }
    if (tinted) v.render();
    // An earlier style may already be queued for a high-detail swap under this same id.
    for (const [key, j] of hdJobs) if (j.piece && selected.get(j.id)?.binding !== slots.get(j.id)?.binding) {
      j.ctl.abort();
      hdJobs.delete(key);
      reconcileHd = true;
    }
    for (const [id, hidden] of plan.hide) { const sl = slots.get(id); if (sl) { sl.hidden = hidden; hidePiece(id, hidden); changed = true; } }
    // a piece taken off before it arrived: its load stops (the fetch too, when nothing else wants the file)
    for (const id of plan.stop) { loading.get(id)?.ctl.abort(); loading.delete(id); changed = true; }
    const gone = plan.gone.map(id => [id, slots.get(id)]);
    const adds = plan.add.map(id => selected.get(id));
    const waits = plan.wait.map(id => loading.get(id).promise);
    // a previewed piece being put on: the preview stays until the piece itself is drawn (no frame of the old piece)
    if (pv && !pv.worn && selected.has(pv.id)) { pv.handoff = true; clearTimeout(pv.endTimer); }
    if (!gone.length && !adds.length && !waits.length) {
      if (changed) afterChange();
      handoffDone(); previewLimits(); busy();
      if (progress.loaded < progress.total) { progress = {loaded: 0, total: 0}; emitProgress(); }
      if (reconcileHd || plan.hide.length) startHd();
      return;
    }
    adds.sort((a, b) => partRank(a.item.part) - partRank(b.item.part));
    const prog = progress = {loaded: 0, total: adds.length + waits.length};
    emitProgress();
    busy();
    const takeOff = (which = null) => {
      // only what nobody wants now: a newer dress() may want a piece this one was replacing (stillGone)
      const off = new Set(stillGone(gone.map(([id]) => id), want));
      const now = which ? gone.filter(([id]) => which(id)) : gone.slice();
      if (which && !now.length) return;
      for (const [k, sl] of now) { if (!off.has(k) || slots.get(k) !== sl) continue; v.removeSlot(k, false); slots.delete(k); unpin(sl.key); if (lit === sl.id) lit = null; }
      for (const x of now) gone.splice(gone.indexOf(x), 1);
      // skin hidden under what went comes back at once (coverAll() then hides what the new clothes cover)
      if (now.length) v.base?.root.traverse(o => { if (o.isMesh && o.userData.sgCover && !v.isSlotMesh(o)) o.userData.sgCover = null; });
      handoffDone();
      afterChange();
    };
    if (!adds.length && !waits.length) { takeOff(); previewLimits(); if (job === dressJob) startHd(); busy(); return; }
    // what comes off goes when the new pieces are drawn; on a slow line after a while at the latest (1.70.0: 1.2 s before,
    // which left the character undressed when a whole outfit was changed)
    // and only what has its replacement drawn, the rest TAKE_OFF_LAST at the latest: old clothes are better than none
    const since = Date.now(), partOf = id => itemOf(id)?.part || '';
    const instead = id => adds.some(a => slots.has(a.id) && a.item.part === partOf(id));
    let late = 0;
    const lateOff = () => { const last = Date.now() - since >= TAKE_OFF_LAST; takeOff(last ? null : instead); if (!last && gone.length) late = setTimeout(lateOff, 2000); };
    late = setTimeout(lateOff, TAKE_OFF_WAIT);
    let done = () => {};
    try { done = (await host.guard?.('wardrobe')) || done; } catch { /* never in the way */ }
    if (job !== dressJob || v !== view) { clearTimeout(late); done(); return; }
    const fresh = adds.map((p, i) => {
      const ctl = new AbortController();
      const promise = putOn(p, i, ctl.signal).finally(() => { if (loading.get(p.id)?.ctl === ctl) loading.delete(p.id); });
      loading.set(p.id, {id: p.id, binding: p.binding, ctl, promise});
      return promise;
    });
    // this dress()'s own count: a newer one starts its own, and an older one's loads never move it
    for (const pr of [...fresh, ...waits]) pr.catch(() => {}).finally(() => { if (progress === prog) { prog.loaded++; emitProgress(); } busy(); });
    await Promise.all([...fresh, ...waits].map(x => x.catch(() => {})));
    clearTimeout(late);
    if (v !== view) { done(); return; }
    if (job === dressJob) {
      takeOff();
      previewLimits();
    }
    requestAnimationFrame(() => requestAnimationFrame(() => done()));
    if (job === dressJob) startHd();
    busy();
  }
  // A hover model must also go when the chosen style fails or has no file.
  function handoffDone() { if (pv?.handoff && !loading.has(pv.id)) endPreview(true); }
  // the stage's small spinner while pieces load (after BUSY_DELAY, so a quick change never flashes it); the view keeps
  // the outfit as it was until the new pieces are drawn
  function busy() {
    const on = loading.size > 0 && !paused;
    if (!on) {
      clearTimeout(busyTimer); busyTimer = 0; if (dom.busy) dom.busy.hidden = true;
      if (prefetchIds && base) { const ids = prefetchIds; prefetchIds = null; queueMicrotask(() => prefetch(ids)); }
      return;
    }
    if (prefetchCtl) { prefetchCtl.abort(); prefetchCtl = null; prefetchIds = prefetchLast; }   // a piece is wanted now: the rest after it
    if (busyTimer || (dom.busy && !dom.busy.hidden)) return;
    busyTimer = setTimeout(() => { busyTimer = 0; if (dom.busy) dom.busy.hidden = !(loading.size > 0 && !paused); }, BUSY_DELAY);
  }
  // the bytes of the pieces Browse shows, fetched ahead one at a time at the lowest priority, and only while nothing is
  // loading (a new list stops the last one's), so putting one on only parses it and the outfit's own loads never wait
  // behind them. Not on Simple quality, in Quick mode or with the data saver on
  let prefetchIds = null, prefetchLast = null;
  function prefetch(ids = []) {
    prefetchCtl?.abort(); prefetchCtl = null; prefetchIds = null; prefetchLast = ids;
    if (paused || !queue || !M || quality === 'simple' || (typeof navigator !== 'undefined' && navigator.connection?.saveData)) return 0;
    const srcs = [];
    for (const id of ids) {
      if (srcs.length >= PREFETCH_MAX) break;
      if (!HEX8.test(id || '') || slots.has(id) || loading.has(id)) continue;
      const it = itemOf(id), src = it?.m3d?.web ? M.S.tiersFor(srcOf(it.m3d), 'web')[0]?.src : null;
      if (src?.url) srcs.push(src);
    }
    if (!srcs.length) return 0;
    if (loading.size || !base) { prefetchIds = ids; return srcs.length; }   // after the outfit's own loads (busy() starts it)
    const ctl = prefetchCtl = new AbortController();
    (async () => {
      for (const src of srcs) {
        if (ctl.signal.aborted || loading.size) return;
        try { await queue.get(src, {tier: 'web', priority: 1000, signal: ctl.signal}); } catch { /* stopped or missing: never in the way */ }
      }
    })();
    return srcs.length;
  }
  // Quick mode (1.60.0): the 3D view goes (its memory, its loads) and dress() keeps only the list; off again, the view
  // is made again wearing what is wanted
  async function pause(on) {
    on = !!on;
    if (on === paused) return;
    paused = on;
    if (on) { prefetchCtl?.abort(); teardown(); ghost(false); note(''); pill(false); busy(); return; }
    if (who) { const w = who; who = ''; await setCharacter(w, {shape}); }
  }
  // one piece's web file onto the body
  async function putOn(p, i, signal) {
    const v = view, {THREE, S, L} = M;
    try {
      const e = await template(S.tiersFor(srcOf(p.item.m3d), 'web')[0].src, 'web', {signal, priority: i});
      const current = selected.get(p.id), old = slots.get(p.id);
      if (signal.aborted || v !== view || !want.some(x => x.id === p.id) || current?.binding !== p.binding || old?.binding === p.binding) return;
      p = current;                                          // a newer colour may share this load
      const U = L.pieceUniforms(THREE), obj = instance(e, U);
      // Bind the incoming model before retiring the previous one. A failed replacement leaves the old slot intact.
      const key = old ? p.id + '#next' : p.id;
      try {
        v.putSlot(key, obj, {tint: p.item.m3d.tint ?? null, layer: p.item.m3d.layer || '', hides: p.item.m3d.hides || [], defer: true});
        ctx.paint?.(p.id, obj, THREE);                       // the Fursuit part's own colours (ui/fursuit.js)
        if (old) {
          if (!v.renameSlot(key, p.id)) { unpin(e.key); return; }
          v.removeSlot(p.id + '#hd', false);            // fadePiece releases the superseded copy's cache pin
          unpin(old.key);
        }
      } catch (error) {
        v.removeSlot(key, false);
        unpin(e.key);
        throw error;
      }
      const hidden = !!want.find(x => x.id === p.id)?.hidden;
      slots.set(p.id, {id: p.id, key: e.key, tier: 'web', uniforms: U, hidden, item: p.item, part: p.item.part, binding: p.binding, shown: current.shown});
      if (hidden) v.setHidden(p.id, true, false);
      if (lit === p.id) setRim(U, ACCENT);
      afterChange();
    } catch (e) {
      if (!isAbort(e)) emit('error', {module: NAME, code: e?.code || 'piece', garment: true, detail: `${p.id}: ${String(e?.message || e)}`});
    }
  }
  const partRank = p => { const i = PART_ORDER.indexOf(p); return i < 0 ? PART_ORDER.length : i; };
  // after pieces came or went: the game's layer masks, the default hair under a hairstyle, one frame
  let culling = false;
  function afterChange() {
    // A replacement may release the old slot's private geometry while
    // the coverage test is yielding. Invalidate its snapshot immediately.
    cancelCover();
    hairCover();
    pose();
    perf.bytesDirty = true;
    if (culling || !view) return;
    culling = true;
    queueMicrotask(() => { culling = false; if (view?.base) { view.cull(false); layering(); coverSoon(); } view?.render(); });
  }
  // ---- clothes over clothes where the masks stop: the vertices of a piece (or of the body, not its hands and face)
  // that lie under the surface of a piece covering it (as the layer masks say who covers whom) are found in the files'
  // shared bind space: the nearest vertex of the outer piece within 3 cm, the inner one at most 2 cm under its surface
  // or anywhere above it, both surfaces facing the same way (not a lining facing the body), and not at the outer
  // piece's edge (a hem, a cuff, an open front). A triangle with all three
  // covered isn't drawn (Viewer.cull, sgCover). Once per pair of files, in slices; see-through outer pieces never hide.
  const COVER = Object.freeze({cell: 0.02, near: 0.03, side: 0.012, under: 0.02, facing: 0.5});
  const coverCache = new Map();
  let coverRun = 0, coverBusy = false, coverTimer = 0;
  function cancelCover() { coverRun++; coverBusy = false; clearTimeout(coverTimer); }
  function coverSoon() { coverTimer = setTimeout(() => { coverAll().catch(e => { coverBusy = false; if (!isAbort(e)) emit('error', {module: NAME, code: 'cover', detail: String(e?.message || e)}); }); }, 30); }
  const attrIds = new WeakMap();
  let attrNext = 0;
  const aid = a => { let x = attrIds.get(a); if (!x) attrIds.set(a, x = ++attrNext); return x; };
  const hk = (x, y, z) => (Math.imul(x, 73856093) ^ Math.imul(y, 19349663) ^ Math.imul(z, 83492791)) | 0;
  const seeThrough = m => [].concat(m.material || []).some(x => x && (x.transparent || x.alphaTest > 0 || x.opacity < 1));
  function meshesUnder(root, skip) {
    const out = [];
    const walk = o => { if (o !== root && skip.has(o)) return; if (o.isMesh && o.geometry?.index && o.geometry.getAttribute('position') && !o.userData.sgHair && !o.geometry.isInstancedBufferGeometry) out.push(o); for (const c of o.children) walk(c); };
    walk(root);
    return out;
  }
  // an outer mesh's vertices in model space, with their normals and whether they lie on an open edge, in cells
  function shellOf(m, Rinv) {
    const {THREE} = M, g = m.geometry, mm = new THREE.Matrix4().multiplyMatrices(Rinv, m.matrixWorld), key = mm.elements.map(x => x.toFixed(5)).join(',');
    const pa = g.getAttribute('position');
    if (pa.sgShell?.key === key) return pa.sgShell;
    const pos = g.getAttribute('position'), nor = g.getAttribute('normal'), n = pos.count, P = new Float32Array(n * 3), N = new Float32Array(n * 3);
    const p = new THREE.Vector3(), q = new THREE.Vector3(), nm = new THREE.Matrix3().getNormalMatrix(mm);
    const weld = new Map(), id = new Int32Array(n);
    for (let i = 0; i < n; i++) {
      p.fromBufferAttribute(pos, i).applyMatrix4(mm); P.set([p.x, p.y, p.z], i * 3);
      if (nor) { q.fromBufferAttribute(nor, i).applyMatrix3(nm).normalize(); N.set([q.x, q.y, q.z], i * 3); }
      const k = `${Math.round(p.x * 1e4)},${Math.round(p.y * 1e4)},${Math.round(p.z * 1e4)}`;
      let w = weld.get(k); if (w == null) weld.set(k, w = weld.size); id[i] = w;
    }
    const all = g.userData.sgAll || g.index.array, edges = new Map();
    for (let t = 0; t < all.length; t += 3) for (let e = 0; e < 3; e++) {
      const a = id[all[t + e]], b = id[all[t + (e + 1) % 3]], k = a < b ? a * 4194304 + b : b * 4194304 + a;
      edges.set(k, (edges.get(k) || 0) + 1);
    }
    const open = new Uint8Array(weld.size);
    for (const [k, c] of edges) if (c === 1) { open[Math.floor(k / 4194304)] = 1; open[k % 4194304] = 1; }
    // a wide triangle (a plain sleeve) has no vertex near its middle: points inside it stand in, so skin under it is found
    const eP = [], eN = [], eO = [];
    for (let t = 0; t < all.length; t += 3) {
      const a = all[t] * 3, b = all[t + 1] * 3, c = all[t + 2] * 3, len = (i, j) => Math.hypot(P[i] - P[j], P[i + 1] - P[j + 1], P[i + 2] - P[j + 2]);
      const k = Math.min(6, Math.ceil(Math.max(len(a, b), len(b, c), len(c, a)) / COVER.side));
      if (k < 2) continue;
      const rim = open[id[all[t]]] || open[id[all[t + 1]]] || open[id[all[t + 2]]] ? 1 : 0;       // beside a hem or an open front
      for (let i = 0; i < k; i++) for (let j = 0; i + j < k; j++) {
        const u = (i + 1 / 3) / k, v = (j + 1 / 3) / k, w = 1 - u - v, mix = (A, x) => A[a + x] * u + A[b + x] * v + A[c + x] * w;
        const q0 = mix(N, 0), q1 = mix(N, 1), q2 = mix(N, 2), l = Math.hypot(q0, q1, q2) || 1;
        eP.push(mix(P, 0), mix(P, 1), mix(P, 2)); eN.push(q0 / l, q1 / l, q2 / l); eO.push(rim);
      }
    }
    const nAll = n + eP.length / 3, PA = new Float32Array(nAll * 3), NA = new Float32Array(nAll * 3);
    PA.set(P); PA.set(eP, n * 3); NA.set(N); NA.set(eN, n * 3);
    const cells = new Map(), C = COVER.cell;
    for (let i = 0; i < nAll; i++) {
      const h = hk(Math.floor(PA[i * 3] / C), Math.floor(PA[i * 3 + 1] / C), Math.floor(PA[i * 3 + 2] / C));
      let l = cells.get(h); if (!l) cells.set(h, l = []); l.push(i);
    }
    const edge = new Uint8Array(nAll);
    for (let i = 0; i < n; i++) edge[i] = open[id[i]];
    edge.set(eO, n);
    return (pa.sgShell = {key, P: PA, N: NA, edge, cells, normals: !!nor});
  }
  // 0: nothing of that garment over this point; 1: under it; 2: poking out of it
  function covered(S, x, y, z, nx, ny, nz) {
    const C = COVER.cell, cx = Math.floor(x / C), cy = Math.floor(y / C), cz = Math.floor(z / C);
    let best = -1, d2 = COVER.near * COVER.near;
    for (let i = -1; i <= 1; i++) for (let j = -1; j <= 1; j++) for (let k = -1; k <= 1; k++) {
      const l = S.cells.get(hk(cx + i, cy + j, cz + k));
      // the nearest that faces the same way: a folded hem or a lining in between doesn't count (it let skin through)
      if (l) for (const v of l) { const e = (S.P[v * 3] - x) ** 2 + (S.P[v * 3 + 1] - y) ** 2 + (S.P[v * 3 + 2] - z) ** 2; if (e < d2 && nx * S.N[v * 3] + ny * S.N[v * 3 + 1] + nz * S.N[v * 3 + 2] >= COVER.facing) { d2 = e; best = v; } }
    }
    if (best < 0 || S.edge[best] || !S.normals) return 0;
    const dx = x - S.P[best * 3], dy = y - S.P[best * 3 + 1], dz = z - S.P[best * 3 + 2];
    const d = dx * S.N[best * 3] + dy * S.N[best * 3 + 1] + dz * S.N[best * 3 + 2];
    return d > -COVER.under && d2 - d * d < COVER.side * COVER.side ? d > 0 ? 2 : 1 : 0;
  }
  // what the game's masks never hide (no regions of its own: badges, some gear). Lying mostly outside the clothes, it is
  // worn on them, not poking through (1.70.0, police badges gone on a shirt)
  function noRegions(g) {
    const a = g.getAttribute('color_1');
    if (a) for (let i = 0; i < a.count; i++) if (a.getX(i) > 0.002) return false;
    return true;
  }
  async function coverAll() {
    const v = view, run = ++coverRun;
    if (!v?.base || !M) return;
    coverBusy = true;
    const {THREE} = M, roots = new Set([...v.slots.values()].map(x => x.root));
    v.base.root.updateMatrixWorld(true);
    const Rinv = v.base.root.matrixWorld.clone().invert();
    const pieces = [...v.slots.values()].filter(x => !x.hidden && x.layer).map(x => ({layer: x.layer, hides: (x.hides || []).filter(h => Array.isArray(h) && /[1-9a-f]/i.test(h[1] || '')).map(h => h[0]), root: x.root, meshes: meshesUnder(x.root, roots)}));
    const inner = [...pieces.flatMap(pc => pc.meshes.map(m => ({m, layer: pc.layer, self: pc}))), ...meshesUnder(v.base.root, roots).map(m => ({m, layer: m.userData.sgLayer, self: null, body: true}))];
    const p = new THREE.Vector3(), mm = new THREE.Matrix4();
    let changed = false;
    const onTop = new Set();
    const put = (m, c) => { if (m.userData.sgCover !== c) { m.userData.sgCover = c; changed = true; } };
    const there = m => !!m.geometry.getAttribute('position');      // a piece taken off while this ran has no geometry left
    for (const it of inner) {
      if (!there(it.m)) continue;
      const outers = it.layer ? pieces.filter(pc => pc !== it.self && pc.hides.includes(it.layer)).flatMap(pc => pc.meshes).filter(m => m.visible !== false && there(m) && !seeThrough(m)) : [];
      if (!outers.length) { put(it.m, null); continue; }
      const g = it.m.geometry, key = `${aid(g.getAttribute('position'))}|${it.body ? 'b' : ''}|${outers.map(m => aid(m.geometry.getAttribute('position'))).sort().join(',')}`;
      let cov = coverCache.get(key);
      if (!cov) {
        const shells = [];
        for (const m of outers) { if (there(m)) shells.push(shellOf(m, Rinv)); await slicer.yield(); if (run !== coverRun || v !== view) return; }
        if (!there(it.m)) continue;
        const pos = g.getAttribute('position'), nor = g.getAttribute('normal'), ins = it.body ? g.getAttribute('sginset') : null;
        cov = new Uint8Array(pos.count);
        if (!nor) { put(it.m, null); continue; }
        mm.multiplyMatrices(Rinv, it.m.matrixWorld);
        const nm = new THREE.Matrix3().getNormalMatrix(mm), nv = new THREE.Vector3();
        let under = 0, out = 0;
        for (let i = 0; i < pos.count; i++) {
          if (ins && ins.getX(i) < 0.5) continue;
          p.fromBufferAttribute(pos, i).applyMatrix4(mm);
          nv.fromBufferAttribute(nor, i).applyMatrix3(nm).normalize();
          for (const S of shells) { const c = covered(S, p.x, p.y, p.z, nv.x, nv.y, nv.z); if (c) { cov[i] = 1; if (c === 2) out++; else under++; break; } }
          if ((i & 2047) === 2047) { await slicer.yield(); if (run !== coverRun || v !== view) return; }
        }
        if (!it.body && out > under && noRegions(g)) { cov.fill(0); cov.onTop = true; }
        if (coverCache.size > 64) coverCache.delete(coverCache.keys().next().value);
        coverCache.set(key, cov);
      }
      put(it.m, cov);
      if (cov.onTop) onTop.add(it.self.root);
    }
    if (run !== coverRun || v !== view) return;
    coverBusy = false;
    let moved = false;
    for (const pc of pieces) if ((pc.root.userData.sgOnTop === true) !== onTop.has(pc.root)) { pc.root.userData.sgOnTop = onTop.has(pc.root); moved = true; }
    if (moved) { layering(); changed = true; }
    // drawn again only when what is covered changed (nothing moves otherwise)
    if (changed) { v.cull(false); v.render(); }
  }
  // clothes over clothes: each piece drawn shown is inset (drawn a little further from the camera, its depth only) by
  // INSET for every layer of clothing over it, as the game's layer masks say (a piece covers another when it gives a
  // mask for that one's layer); the body by one more step where a piece covers its layer (not its hands and face)
  const INSET = 0.006, INSET_MAX = 0.015;
  function layering() {
    const v = view;
    if (!v?.base) return;
    const list = [];
    for (const s of v.slots.values()) if (!s.hidden && s.layer && s.root.userData.sgU) list.push({layer: s.layer, hides: (s.hides || []).filter(h => Array.isArray(h) && /[1-9a-f]/i.test(h[1] || '')).map(h => h[0]), U: s.root.userData.sgU, top: s.root.userData.sgOnTop === true, up: 0});
    const covers = (a, layer) => a.hides.includes(layer);
    for (let n = 0; n < list.length; n++) {
      let moved = false;
      for (const a of list) for (const b of list) if (a !== b && !b.top && covers(a, b.layer) && b.up < a.up + 1) { b.up = Math.min(a.up + 1, 3); moved = true; }
      if (!moved) break;
    }
    for (const x of list) x.U.sgInset.value = Math.min(INSET_MAX, x.up * INSET);
    // the body: per mesh, one step under the deepest piece that covers its layer
    v.base.root.traverse(o => {
      if (!o.isMesh || !o.material) return;
      const layer = o.userData.sgLayer;
      let up = -1;
      if (layer) for (const x of list) if (covers(x, layer)) up = Math.max(up, x.up);
      for (const m of [].concat(o.material)) { const u = m.userData?.sgInset; if (u && !v.isSlotMesh(o)) u.value = up < 0 ? 0 : Math.min(INSET_MAX, (up + 1) * INSET); }
    });
  }
  // ---- the pose. The game's idle for the character (its heels idle while a mid or high heeled shoe is on, which the
  // flat idle would push the foot through), or the bind pose when "Arms out" is picked. Then the lowest point of the
  // feet (the body's or the shoes') goes onto the floor, and what isn't skinned (strand hair, brows and lashes, a few
  // accessories) follows the head
  const guidOf = url => (/(?:^|[_/])([0-9a-f]{8,16})\.[a-z0-9.]*glb(?:$|\?)/i.exec(url || '') || [])[1]?.toLowerCase() || '';
  function feetWorn(shoes) {
    const out = [];
    for (const [k, s] of view?.slots || []) {
      if (s.hidden) continue;
      const it = k === 'preview' ? (pv?.id ? itemOf(pv.id) : null) : slots.get(k.replace(/#hd$/, ''))?.item;
      if (it?.part === 'feet') {
        const m = it.m3d, g = chars()?.items?.[who]?.[it.id];
        const drawable = String(m?.drawable ?? g?.drawable ?? '').toLowerCase();
        out.push(/^[0-9a-f]{8,16}$/.test(drawable) ? drawable : guidOf(m?.web?.url || m?.hd?.url || m?.hdp?.url));
        if (s.bound) shoes.push(s.root);
      }
    }
    return out.sort();
  }
  function stanceFor(feet) {
    if (armsOut || !M?.St) return null;
    const H = M.St.HEELS || {}, all = new Set([...(H.mid || []), ...(H.high || [])]), mine = M.St.STANCES?.[who] || {};
    return feet.some(g => all.has(g)) && mine.heels ? 'heels' : mine.idle ? 'idle' : null;
  }
  function pose(force = false) {
    const v = view;
    if (!v?.base || !M) return;
    const shoes = [], feet = feetWorn(shoes), key = stanceFor(feet);
    const sig = [base?.key, ...feet, ...shoes.map(r => r.id)].join(',');
    if (force || key !== stance.key || sig !== stance.feet) {
      const {THREE} = M, r = v.base.root, head = v.base.bones.get('SKEL_Head');
      stance.key = key; stance.feet = sig;
      v.setStance(null, false);
      r.position.y = stance.y0 ?? r.position.y;
      r.updateMatrixWorld(true);
      const bind = head ? head.matrixWorld.clone() : null, R0 = r.matrixWorld.clone().invert();
      if (stance.fitted) M.L.restoreFeet(r);
      stance.fitted = !armsOut && !!shoes.length && M.L.fitFeet(THREE, r, shoes, o => !v.isSlotMesh(o));
      stance.rel = new Map();
      for (const [n, b] of v.base.bones) stance.rel.set(n, R0.clone().multiply(b.matrixWorld));
      v.setStance(key ? M.St.STANCES[who][key] : null, false);
      if (bind && key && !lk && !C?.npc && dom.view?.closest?.(':root[data-z-outfit]')) {
        // Ease the static idle frame's sideways tilt without changing the
        // authored yaw or overwriting the rig's original rest transforms.
        r.updateMatrixWorld(true);
        const up = new THREE.Vector3(0, 1, 0).transformDirection(head.matrixWorld.clone().multiply(bind.clone().invert()));
        const roll = THREE.MathUtils.clamp(Math.atan2(up.x, up.y) * .78, -.21, .21);
        for (const [bone, weight] of [[v.base.bones.get('SKEL_Neck1'), .4], [head, .6]]) {
          if (!bone?.parent) continue;
          const axis = new THREE.Vector3(0, 0, 1).applyQuaternion(bone.parent.getWorldQuaternion(new THREE.Quaternion()).invert());
          bone.quaternion.premultiply(new THREE.Quaternion().setFromAxisAngle(axis, roll * weight));
          bone.updateMatrixWorld(true);
        }
      }
      standOnFloor();
      r.updateMatrixWorld(true);
      stance.follow = bind ? head.matrixWorld.clone().multiply(bind.invert()) : new THREE.Matrix4();
      stance.wrists = [];
      for (const name of ['RB_L_Wrist01', 'RB_R_Wrist01', 'SKEL_L_Hand', 'SKEL_R_Hand']) {
        const b = v.base.bones.get(name), rest = stance.rel.get(name);
        if (!b || !rest) continue;
        const world = R0.clone().invert().multiply(rest);
        stance.wrists.push({name, at: new THREE.Vector3().setFromMatrixPosition(world), move: b.matrixWorld.clone().multiply(world.invert())});
      }
      stance.ver = (stance.ver || 0) + 1;
      placeContact();
      if (lk || framed) v.render();
    }
    attachLoose();
    // the idle rig again over the new pose (the same moment of its motion, so nothing jumps)
    idle.rebind = true;
    if (idle.active && idle.amp > 0 && idle.holds === 0 && idleBind()) idle.rig.apply(idle.clock, M.I.ease(idle.amp));
  }
  // what isn't skinned. Strand hair (scalp hair, brows, lashes, beards, body hair) is posed strand by strand with the
  // body bone under its root, found once per file from the body's nearest vertex: a ponytail moves with the head, chest
  // hair with the chest, arm hair with the arm. Any other loose piece follows the head
  function attachLoose() {
    const v = view;
    if (!v?.base || !stance.rel || !M) return;
    for (const [k, s] of v.slots) {
      if (s.bound) continue;
      const r = s.root, home = r.userData.sgHome || (r.userData.sgHome = r.matrix.clone());
      let strands = false;
      r.traverse(o => { if (o.userData?.sgHair && o.geometry?.getAttribute?.('iA')) strands = true; });
      r.matrix.copy(home);
      if (!strands && stance.follow) {
        const it = k === 'preview' ? pv?.id && itemOf(pv.id) : slots.get(k.replace(/#hd$/, ''))?.item;
        let wrist;
        if (stance.wrists?.length && ['bracelet', 'watch', 'accessory'].includes(it?.part)) {
          const {THREE} = M;
          if (!r.userData.sgFollowBone) {
            home.decompose(r.position, r.quaternion, r.scale);
            r.updateMatrixWorld(true);
            const box = new THREE.Box3().setFromObject(r);
            if (!box.isEmpty()) {
              const center = box.getCenter(new THREE.Vector3());
              const near = stance.wrists.reduce((a, b) => a.at.distanceToSquared(center) <= b.at.distanceToSquared(center) ? a : b);
              if (near.at.distanceTo(center) < .20) r.userData.sgFollowBone = near.name;
            }
          }
          wrist = stance.wrists.find(b => b.name === r.userData.sgFollowBone);
        }
        r.matrix.premultiply(wrist?.move || stance.follow);
      }
      r.matrix.decompose(r.position, r.quaternion, r.scale);
      r.updateMatrixWorld(true);
      if (strands) r.traverse(o => { if (o.userData?.sgHair && o.geometry?.getAttribute?.('iA')) { try { poseStrands(o); } catch (e) { emit('error', {module: NAME, code: 'hair-pose', detail: String(e?.message || e)}); } } });
    }
  }
  // the body's vertices in the base's own space with their main bone, in 3 cm cells (made once per body)
  function bodyGrid() {
    const v = view, {THREE} = M;
    if (stance.grid?.base === v.base) return stance.grid;
    const roots = new Set([...v.slots.values()].map(x => x.root)), Rinv = v.base.root.matrixWorld.clone().invert();
    const names = [], ix = new Map(), cells = new Map(), C = 0.03, p = new THREE.Vector3(), m = new THREE.Matrix4();
    const walk = o => {
      if (roots.has(o)) return;
      if (o.isSkinnedMesh && o.geometry?.getAttribute('skinIndex')) {
        const g = o.geometry, pos = g.getAttribute('position'), si = g.getAttribute('skinIndex'), sw = g.getAttribute('skinWeight');
        m.multiplyMatrices(Rinv, o.matrixWorld);
        for (let i = 0; i < pos.count; i += 2) {
          let best = 0, w = -1;
          for (let k = 0; k < 4; k++) { const x = sw.getComponent(i, k); if (x > w) { w = x; best = si.getComponent(i, k); } }
          const name = o.skeleton.bones[best]?.name;
          if (!name) continue;
          let id = ix.get(name);
          if (id == null) { id = names.length; names.push(name); ix.set(name, id); }
          p.fromBufferAttribute(pos, i).applyMatrix4(m);
          const key = `${Math.floor(p.x / C)},${Math.floor(p.y / C)},${Math.floor(p.z / C)}`;
          let list = cells.get(key);
          if (!list) cells.set(key, list = []);
          list.push(p.x, p.y, p.z, id);
        }
      }
      for (const c of o.children) walk(c);
    };
    walk(v.base.root);
    stance.grid = {base: v.base, names, cells, C};
    return stance.grid;
  }
  function nearestBone(G, x, y, z) {
    const cx = Math.floor(x / G.C), cy = Math.floor(y / G.C), cz = Math.floor(z / G.C);
    for (let r = 1; r <= 3; r++) {
      let best = -1, d = Infinity;
      for (let i = -r; i <= r; i++) for (let j = -r; j <= r; j++) for (let k = -r; k <= r; k++) {
        const list = G.cells.get(`${cx + i},${cy + j},${cz + k}`);
        if (!list) continue;
        for (let n = 0; n < list.length; n += 4) { const e = (list[n] - x) ** 2 + (list[n + 1] - y) ** 2 + (list[n + 2] - z) ** 2; if (e < d) { d = e; best = list[n + 3]; } }
      }
      if (best >= 0) return G.names[best];
    }
    return 'SKEL_Head';
  }
  function poseStrands(o) {
    const g = o.geometry, U = g.userData, {THREE} = M, v = view;
    if (U.sgPosed === stance.ver && U.sgPosedBase === v.base) return;
    const ia = g.getAttribute('iA'), buf = ia.data, P = buf.array, W = g.getAttribute('iW')?.array;
    if (!W) return;
    const segs = Math.floor(P.length / 6);
    if (!U.sgBindP) U.sgBindP = P.slice();
    const B = U.sgBindP;
    // the mesh in its slot root's space (the slot root sits at the model's origin, as the files are made)
    const roots = new Set([...v.slots.values()].map(x => x.root));
    const rel = new THREE.Matrix4();
    let top = o;
    for (let x = o; x && !roots.has(x); x = x.parent) { rel.premultiply(x.matrix); top = x.parent; }
    const relInv = rel.clone().invert();
    if (!U.sgSegBone || U.sgSegBase !== v.base) {
      const G = bodyGrid(), names = [], ix = new Map(), seg = new Uint16Array(segs), q = new THREE.Vector3();
      let cur = 0;
      for (let s = 0; s < segs; s++) {
        if (s === 0 || W[s * 4 + 2] === 0) {
          q.set(B[s * 6], B[s * 6 + 1], B[s * 6 + 2]).applyMatrix4(rel);
          const n = nearestBone(G, q.x, q.y, q.z);
          let id = ix.get(n);
          if (id == null) { id = names.length; names.push(n); ix.set(n, id); }
          cur = id;
        }
        seg[s] = cur;
      }
      U.sgSegBone = seg; U.sgBoneNames = names; U.sgSegBase = v.base;
    }
    // per bone: mesh space -> model space -> the bone's own space at bind -> the world as posed now -> back into the
    // mesh's space under its slot root: rel^-1 x S^-1 x bone now x bone at bind^-1 x rel
    const Sinv = (top?.matrixWorld || new THREE.Matrix4()).clone().invert();
    const T = U.sgBoneNames.map(n => {
      const b = v.base.bones.get(n), b0 = stance.rel.get(n);
      if (!b || !b0) return new THREE.Matrix4();
      return relInv.clone().multiply(Sinv).multiply(b.matrixWorld).multiply(b0.clone().invert()).multiply(rel);
    });
    for (let s = 0; s < segs; s++) {
      const e = T[U.sgSegBone[s]].elements, k = s * 6;
      for (let h = 0; h < 6; h += 3) {
        const x = B[k + h], y = B[k + h + 1], z = B[k + h + 2];
        P[k + h] = e[0] * x + e[4] * y + e[8] * z + e[12];
        P[k + h + 1] = e[1] * x + e[5] * y + e[9] * z + e[13];
        P[k + h + 2] = e[2] * x + e[6] * y + e[10] * z + e[14];
      }
    }
    buf.needsUpdate = true;
    o.frustumCulled = false;
    U.sgPosed = stance.ver; U.sgPosedBase = v.base;
  }
  // the lowest point of the body and the worn shoes on the floor (only the feet's height changes)
  function standOnFloor() {
    const v = view, r = v.base.root, {THREE} = M;
    if (stance.floor == null) return;
    r.updateMatrixWorld(true);
    const feetRoots = [], other = new Set();
    for (const [k, s] of v.slots) {
      const it = k === 'preview' ? (pv?.id ? itemOf(pv.id) : null) : slots.get(k.replace(/#hd$/, ''))?.item;
      if (it?.part === 'feet' && !s.hidden && s.bound) feetRoots.push(s.root); else other.add(s.root);
    }
    const p = new THREE.Vector3();
    let low = Infinity;
    const scan = o => {
      if (!o.isMesh || o.visible === false || o.userData.sgHidden || !o.geometry?.getAttribute?.('position') || o.geometry.isInstancedBufferGeometry) return;
      // only the lowest 25 cm of each mesh as modelled (its feet) can touch the floor in a standing pose
      const g = o.geometry, pos = g.getAttribute('position');
      let idx = g.userData.sgLow;
      if (!idx || idx.n !== pos.count) {
        let m = Infinity;
        for (let i = 0; i < pos.count; i++) m = Math.min(m, pos.getY(i));
        const list = [];
        for (let i = 0; i < pos.count; i++) if (pos.getY(i) < m + 0.25) list.push(i);
        idx = g.userData.sgLow = {n: pos.count, list: Uint32Array.from(list)};
      }
      for (const i of idx.list) { o.getVertexPosition(i, p); p.applyMatrix4(o.matrixWorld); if (p.y < low) low = p.y; }
    };
    const walk = o => { if (other.has(o)) return; scan(o); for (const c of o.children) walk(c); };
    walk(r);
    for (const f of feetRoots) f.traverse(scan);
    if (Number.isFinite(low)) { r.position.y += stance.floor + 0.002 - low; r.updateMatrixWorld(true); }
  }
  function setArmsOut(on) {
    armsOut = !!on;
    ctx.prefs?.set?.('armsOut', armsOut);
    syncBar();
    pose(true);
    afterChange();
    if (!cam.moved && base) camera(cam.preset, {instant: true});
    emit('announce', {text: armsOut ? 'Arms out, to check the fit' : 'Standing pose'});
  }
  function emitProgress() { emit('viewer:progress', {loaded: progress.loaded, total: progress.total, hd: {...hd}}); hdBadge(); }

  // ---- HD in place
  const hdWanted = () => (quality === 'hd' || quality === 'hdp') && view?.quality !== 'simple';
  // the HD jobs of what is worn now: kept across dress() calls, so a piece still worn never restarts its download;
  // a piece taken off stops its own. Two run at a time, in hdOrder
  const hdJobs = new Map();                      // key ('base', 'hair', a garment id) -> {kind, tier, src, ctl, state}
  function cancelHd() {
    for (const j of hdJobs.values()) j.ctl.abort();
    hdJobs.clear();
    hd.done = hd.total = 0;
  }
  // the default hair's tier: the HD+ scalp's when it is added over the web hair, else the hair file's
  const hairTier = () => (baseHair.find(h => h.scalp) || baseHair[0])?.tier || 'web';
  const phone = () => typeof matchMedia === 'function' && matchMedia('(max-width: 720px), (pointer: coarse)').matches;
  function startHd() {
    if (!view?.renderer || !base) return;
    if (!hdWanted()) { cancelHd(); emitProgress(); return; }
    const {S} = M, plus = hdplus();
    const best = (src, o = {}) => { const t = S.tiersFor(src, quality, {hdplus: plus, ...o}); return t[t.length - 1] || null; };
    const plan = new Map(), target = new Map();     // jobs to run (where a piece isn't at its best tier yet); key -> tier
    const ask = (k, now, job) => { if (!job) return; target.set(k, job.tier); if (job.tier !== now) plan.set(`${k}@${job.tier}`, {...job, of: k}); };
    const bt = best(C.base);
    ask('base', base.tier, bt && {kind: 'base', tier: bt.tier, src: bt.src, size: bt.src.size});
    // a garment's HD+ file at High as well, where it is no bigger than its hd file (25 % more at most) and not on a
    // phone: the HD+ tier's bakes have the stitch repair (no orange bands along jeans' seams, no ticks across leather)
    const fmt = M.S.hdplusOk(chars()), repaired = m => !plus && fmt && !phone() && !m.hair && m.hdp?.size > 0 && m.hd?.size > 0 && m.hdp.size <= m.hd.size * 1.25;
    for (const [k, s] of slots) {
      if (s.hidden || selected.get(k)?.binding !== s.binding) continue;
      const tt = best(srcOf(s.item.m3d), repaired(s.item.m3d) ? {hdplus: true} : {});
      // worn strand hair comes with the default hair, after the garments (brows and lashes before a hairstyle)
      const kind = s.item.m3d.hair ? (s.part === 'hair' ? 'hair' : 'face') : 'garment';
      ask(k, s.tier, tt && {kind, id: s.id, piece: true, tier: tt.tier, src: tt.src, size: tt.src.size, area: kind === 'garment' ? areaOf(k) : 0});
    }
    // the default hair: HD+ as scalp and face files (scalp alone over the web hair's brows and lashes when the page
    // has no face file), hd as one file. Never HD+ strand hair on a phone: the heaviest part of the tier
    if (C.hair) {
      const ht = best(C.hair, phone() ? {hdplus: false} : {});
      const face = C.hair.hdpFace || C.hair.hdp?.face || null;
      ask('hair', hairTier(), ht && {kind: ht.tier === 'hdp' ? 'face' : 'hair', hair: true, tier: ht.tier, src: ht.src, face: ht.tier === 'hdp' && face?.url ? face : null, size: ht.src.size});
    }
    for (const [k, j] of [...hdJobs]) {
      const still = j.of === 'base' || j.of === 'hair' || slots.has(j.of);
      const keep = j.state === 'done' ? still && !plan.has(k) && target.get(j.of) === j.tier : plan.has(k);
      if (!keep) { j.ctl.abort(); hdJobs.delete(k); }
    }
    for (const [k, j] of plan) if (!hdJobs.has(k)) hdJobs.set(k, {...j, key: k, ctl: new AbortController(), state: 'queued'});
    pumpHd();
  }
  function pumpHd() {
    const count = () => { hd.total = hdJobs.size; hd.done = [...hdJobs.values()].filter(j => j.state === 'done').length; emitProgress(); };
    // A picture batch or a fast outfit change can cancel just one garment.
    // Its stale completion must neither reserve a worker nor finish its successor.
    const jobs = [...hdJobs.values()];
    let hdRunning = jobs.filter(j => j.state === 'running').length;
    const order = M.S.hdOrder(jobs.filter(j => j.state === 'queued'));
    while (hdRunning < M.S.PARALLEL.hd && order.length) {
      const j = order.shift();
      if (overBudget()) { hdJobs.delete(j.key); continue; }
      j.state = 'running'; hdRunning++;
      hdOne(j, j.ctl.signal)
        .catch(e => { if (!isAbort(e)) emit('error', {module: NAME, code: e?.code || 'hd', detail: String(e?.message || e)}); })
        .finally(() => {
          if (hdJobs.get(j.key) !== j) return;
          j.state = 'done';
          pumpHd();
        });
    }
    count();
  }
  function areaOf(k) {
    const r = view.slots.get(k)?.root;
    if (!r) return 0;
    const b = new M.THREE.Box3().setFromObject(r, true);
    return b.isEmpty() ? 0 : b.getSize(new M.THREE.Vector3()).length();
  }
  function overBudget() {
    const cap = M.S.GPU_BUDGET.hd;
    return stats().gpuBytes > cap;
  }
  async function hdOne(j, signal) {
    const {THREE, L} = M, v = view;
    if (j.kind === 'base') {
      const e = await template(j.src, 'hd', {signal, priority: 0, kind: 'base'});
      if (signal.aborted || v !== view || !base) throw abortErr();
      const U = L.pieceUniforms(THREE);
      U.sgFade.value = 0;
      const obj = instance(e, U, {base: true});
      const r = v.replaceBase(obj, {meshLayers: C.layers || {}});
      if (!r) { unpin(e.key); return; }
      const old = base;
      base = {...old, key: e.key, tier: j.tier, uniforms: U};
      afterChange();
      await crossFade([U], [old.uniforms]);
      v.dropMeshes(r.old);
      if (v === view) afterChange();
      unpin(old.key);
      return;
    }
    if (j.piece) {
      const s = [...slots.values()].find(x => x.id === j.id);
      if (!s) return;
      const e = await template(j.src, 'hd', {signal, priority: 1});
      const now = slots.get(j.id);
      if (signal.aborted || v !== view || now !== s) { if (!signal.aborted && now !== s) return; throw abortErr(); }
      return fadePiece(s, e, j.tier, signal);
    }
    // the default hair: past the strand guard the hair shown stays (04-hdplus-contract.md 2.7)
    const e = await template(j.src, 'hd', {signal, priority: 3});
    if (e.segs > M.S.HAIR_MAX_SEGMENTS) return;
    let f = null;
    if (j.face) { f = await template(j.face, 'hd', {signal, priority: 2}); if (f.segs > M.S.HAIR_MAX_SEGMENTS) f = null; }
    if (signal.aborted || v !== view) throw abortErr();
    if (j.tier === 'hdp' && !f) { await addScalp(e, j.tier); return; }
    await putBaseHair([{slot: 'base-hair', entry: e, tier: j.tier}, ...(f ? [{slot: 'base-face', entry: f, tier: j.tier}] : [])]);
  }
  // The wearer can remove a piece, put it back or reverse quality during a
  // fade. Both directions must check the actual mesh before retiring a slot.
  async function fadePiece(s, e, tier, signal) {
    const {THREE, L} = M, v = view, tmp = `${s.id}#hd`, m3d = s.item.m3d;
    const U = L.pieceUniforms(THREE);
    U.sgFade.value = 0;
    const piece = v.putSlot(tmp, instance(e, U), {tint: m3d.tint ?? null, layer: m3d.layer || '', hides: m3d.hides || [], defer: true});
    if (v.slots.get(s.id)?.hidden) v.setHidden(tmp, true, false);
    ctx.paint?.(s.id, piece, THREE);
    if (lit === s.id) setRim(U, ACCENT);
    afterChange();
    await crossFade([U], [s.uniforms]);
    if (v !== view) return;
    if (v.slots.get(tmp)?.root !== piece) { unpin(e.key); return; }
    const worn = slots.get(s.id) === s;
    const cancelled = signal ? signal.aborted : hdWanted();
    if (worn && !cancelled && v.renameSlot(tmp, s.id)) {
      unpin(s.key);
      Object.assign(s, {key: e.key, tier, uniforms: U});
      if (s.hidden) v.setHidden(s.id, true, false);
    } else {
      v.removeSlot(tmp, false);
      unpin(e.key);
      if (worn) { s.uniforms.sgFade.value = 1; s.uniforms.sgFadeSide.value = 0; }
    }
    afterChange();
  }
  // an HD+ scalp over the hair shown, whose own scalp strands are then hidden (its brows, lashes and beard stay)
  async function addScalp(entry, tier) {
    const {THREE, L} = M, U = L.pieceUniforms(THREE);
    const old = baseHair.find(h => h.scalp);
    U.sgFade.value = 0;
    const slotKey = old ? 'base-scalp#n' : 'base-scalp';
    view.putSlot(slotKey, instance(entry, U), {defer: true});
    const h = {slot: 'base-scalp', key: entry.key, slotKey, tier, uniforms: U, scalp: true, fading: true};
    baseHair.push(h);
    hairCover();
    await crossFade([U], old ? [old.uniforms] : []);
    if (old) {
      if (ownsHair(old)) view.removeSlot(old.slotKey, false);
      unpin(old.key);
      baseHair = baseHair.filter(x => x !== old);
      if (ownsHair(h)) { view.renameSlot(slotKey, 'base-scalp'); h.slotKey = 'base-scalp'; }
    }
    h.fading = false;
    hairCover();
    view?.render();
  }
  // one set of uniforms dissolving in while the other dissolves out, over FADE_MS
  function crossFade(ins, outs) {
    if (!view) return Promise.resolve();
    return new Promise(res => {
      const f = {ins, outs, t0: performance.now(), ms: FADE_MS, done: () => { for (const U of ins) { U.sgFade.value = 1; U.sgFadeSide.value = 0; } res(); }};
      fades.add(f);
      view.render();
    });
  }
  function hdBadge() {
    if (!dom.hd) return;
    const show = hdWanted() && hd.total > 0;
    dom.hd.hidden = !show;
    if (!show) return;
    const all = hd.done >= hd.total;
    dom.hd.classList.toggle('is-done', all);
    dom.hdText.textContent = all ? 'HD' : t('HD {0} of {1}', hd.done, hd.total);
    dom.hd.title = t('High detail: {0} of {1} pieces loaded', hd.done, hd.total);
  }

  // ---- a whole story look (lane F's request, CONTRACT.md 6): the manifest's file of the game's outfit, body and
  // clothes in one (HD only on this explicit call), in place of the pieces until showLook(null) or the next dress()
  let lk = null, lookCtl = null;                 // {slots: [keys], base: [[mesh, sgHidden]]}
  function lookOf(look) {
    const all = chars()?.looks?.[look?.who || who] || {};
    const id = look?.gameOutfit;                 // the Look's game outfit id (CONTRACT.md "Data shapes")
    return HEX8.test(id || '') && all[id]?.src ? all[id] : null;
  }
  async function showLook(look, {hd: wantHd = true} = {}) {
    lookCtl?.abort(); lookCtl = null;
    if (!look) { hideLook(); return true; }
    if ((look.who && look.who !== who) || !view?.renderer || !base) return false;
    const L = lookOf(look);
    if (!L) return false;
    const pick = x => (x ? (wantHd && x.hd) || x.web || x.hd : null);
    const src = pick(L.src), hairSrc = pick(L.hair);
    if (!src) return false;
    const ctl = lookCtl = new AbortController(), v = view;
    let done = () => {};
    try { done = (await host.guard?.('wardrobe')) || done; } catch { /* never in the way */ }
    try {
      const [e, h] = await Promise.all([template(src, wantHd ? 'hd' : 'web', {signal: ctl.signal, kind: 'base'}),
        hairSrc ? template(hairSrc, wantHd ? 'hd' : 'web', {signal: ctl.signal}).catch(x => { if (isAbort(x)) throw x; return null; }) : null]);
      if (ctl.signal.aborted || v !== view || !base) return false;
      hideLook();
      const {THREE, L: Lk} = M, U = Lk.pieceUniforms(THREE);
      U.sgFade.value = 0;
      const keys = ['look'];
      v.putSlot('look', instance(e, U), {defer: true});
      if (h) { v.putSlot('look-hair', instance(h, U), {defer: true}); keys.push('look-hair'); }
      const hiddenBase = [];
      v.base.root.traverse(o => { if (o.isMesh && !v.isSlotMesh(o)) { hiddenBase.push([o, o.userData.sgHidden]); o.userData.sgHidden = true; } });
      endPreview(true);
      for (const k of slots.keys()) hidePiece(k, true);
      for (const h of baseHair) v.setHidden(h.slotKey, true, false);
      lk = {slots: keys, base: hiddenBase, cacheKeys: [e.key, h?.key].filter(Boolean)};
      previewLimits();
      afterChange();
      await crossFade([U], []);
      return true;
    } catch (x) {
      if (!isAbort(x)) emit('error', {module: NAME, code: x?.code || 'look', detail: String(x?.message || x)});
      return false;
    } finally { done(); if (lookCtl === ctl) lookCtl = null; }
  }
  function hideLook() {
    const l = lk;
    if (!l) return;
    lk = null;
    if (!view) return;
    for (const k of l.slots) view.removeSlot(k, false);
    for (const k of l.cacheKeys) unpin(k);
    for (const [o, was] of l.base) o.userData.sgHidden = was;
    for (const [k, s] of slots) hidePiece(k, !!s.hidden);
    for (const x of baseHair) view.setHidden(x.slotKey, false, false);
    previewLimits();
    afterChange();
  }

  // ---- previews (web tier only): what the piece would replace is hidden from view meanwhile
  async function previewNow(id, ctl) {
    const it = itemOf(id), v = view;
    if (!it?.m3d?.web || !v?.renderer || !base) return;
    if ([...slots.values()].some(s => s.id === id)) { pv = {id, key: id, hidden: [], ctl, worn: true}; setRim(slots.get(id).uniforms, PREVIEW_RIM); pill(true); v.render(); return; }
    const e = await template(M.S.tiersFor(srcOf(it.m3d), 'web')[0].src, 'web', {signal: ctl.signal, priority: -1});
    if (ctl.signal.aborted || v !== view || pv?.ctl !== ctl) return;
    const U = M.L.pieceUniforms(M.THREE);
    U.sgFade.value = 0;
    setRim(U, PREVIEW_RIM);
    v.putSlot('preview', instance(e, U), {tint: it.m3d.tint ?? null, layer: it.m3d.layer || '', hides: it.m3d.hides || [], defer: true});
    const parts = M.S.covers(it.part);
    const hide = [...slots.entries()].filter(([, s]) => !s.hidden && parts.includes(s.part)).map(([k]) => k);
    for (const k of hide) hidePiece(k, true);
    Object.assign(pv, {key: 'preview', cacheKey: e.key, hidden: hide});
    pill(true);
    afterChange();
    crossFade([U], []);
  }
  // Browse has waited its hover or long-press delay already (CONTRACT.md 6): the preview starts at once
  function preview(id, {delay = 0} = {}) {
    if (!HEX8.test(id || '') || paused) return Promise.resolve();
    if (pv?.id === id) return Promise.resolve();
    endPreview(true);
    const ctl = new AbortController();
    pv = {id, ctl, hidden: []};
    return new Promise(res => {
      ctl.signal.addEventListener('abort', () => res(), {once: true});
      pv.timer = setTimeout(() => { previewNow(id, ctl).catch(e => { if (!isAbort(e)) emit('error', {module: NAME, code: 'preview', detail: String(e?.message || e)}); }).finally(res); }, Math.max(0, delay));
    });
  }
  function endPreview(quiet = false) {
    const p = pv;
    if (!p) return;
    pv = null;
    clearTimeout(p.timer); clearTimeout(p.endTimer);
    p.ctl?.abort();
    if (view) {
      if (p.worn) { const s = slots.get(p.id); if (s) setRim(s.uniforms, lit === p.id ? ACCENT : null); }
      if (p.key === 'preview') { view.removeSlot('preview', false); unpin(p.cacheKey); }
      for (const k of p.hidden || []) { const s = slots.get(k); if (s) hidePiece(k, !!s.hidden); }
      afterChange();
    }
    pill(false);
    if (!quiet) view?.render();
  }
  function pill(on) { if (dom.pill) dom.pill.hidden = !on; }

  // ---- selection and visibility
  function setRim(U, rgb) { if (U) U.sgRim.value.setRGB(...(rgb || [0, 0, 0])); }
  function highlight(id) {
    const next = id && [...slots.values()].some(s => s.id === id) ? id : null;
    for (const s of slots.values()) setRim(s.uniforms, s.id === next ? ACCENT : null);
    lit = next;
    view?.render();
    return !!next;
  }
  // 1.70.0: out of the picture while the Make-up or Hairstyles panel is open, also when the outfit is dressed again meanwhile
  // (opened while the clothes still loaded, a bandana came back over the face)
  function veil(id, on) {
    if (on) veiled.add(id); else veiled.delete(id);
    setHidden(id, on);
  }
  // Both tiers can be visible during the dissolve. They are still one piece.
  function hidePiece(id, hidden) {
    view?.setHidden(id, hidden, false);
    view?.setHidden(id + '#hd', hidden, false);
  }
  function setHidden(id, hidden) {
    const s = slots.get(id);
    if (s) { s.hidden = !!hidden; if (!lk) hidePiece(id, s.hidden); afterChange(); }
    const p = want.find(x => x.id === id);
    if (p) p.hidden = !!hidden;
    if (selected.has(id)) selected.get(id).hidden = !!hidden;
    previewLimits();
  }

  // ---- camera
  function bodyBox() {
    const {THREE} = M, r = view.base?.root;
    view.root.updateMatrixWorld(true);
    const box = new THREE.Box3(), one = new THREE.Box3();
    r?.traverseVisible(o => { if (o.isMesh && o.geometry && !o.geometry.isInstancedBufferGeometry) { one.makeEmpty(); one.expandByObject(o, true); box.union(one); } });
    if (box.isEmpty()) box.setFromCenterAndSize(new THREE.Vector3(0, 0, 0), new THREE.Vector3(1.6, 1.75, 0.4));
    return box;
  }
  // the share of the view the camera bar and the top marks cover
  function insets() {
    const H = dom.canvas?.clientHeight || 0;
    if (!H) return {bottom: 0, top: 0};
    const controls = dom.view?.querySelector('.wdx-cams');
    if (controls && getComputedStyle(controls).getPropertyValue('--z-camera-rail').trim() === '1') {
      return {bottom: .045, top: .035};
    }
    const bar = controls?.offsetHeight || 0;
    return {bottom: Math.min(0.3, bar / H), top: Math.min(ctx.host?.studio && dom.canvas.clientWidth >= 1024 ? 0.14 : 0.08, (H < 440 ? 24 : ctx.host?.studio ? 76 : 40) / H)};
  }
  function viewOf(name) {
    const {THREE, C: Cm} = M;
    const at = n => { const b = view.base?.bones.get(n); return b ? b.getWorldPosition(new THREE.Vector3()) : null; };
    const inset = insets();
    const frame = Cm.presetView(THREE, name, {at, box: bodyBox(), fov: view.camera.fov, aspect: view.camera.aspect, side: cam.side, inset});
    if (name === 'upper' && dom.view?.closest?.(':root[data-z-outfit]:not([data-z-medium])')) {
      // Bring the lens closer to eye height for a neutral fitting view.
      const offset = frame.position.sub(frame.target);
      offset.applyAxisAngle(new THREE.Vector3(1, 0, 0), -.13);
      offset.applyAxisAngle(new THREE.Vector3(0, 1, 0), .025);
      offset.multiplyScalar(1.075);
      frame.target.y -= .018;
      frame.position.add(frame.target);
    }
    const to = frame;
    // 1.70.0: beside a panel over the stage (makeRoom): the picture moves by that many pixels, the camera the other way
    const H = dom.canvas?.clientHeight || 0;
    if (H && (cam.room?.x || cam.room?.y)) {
      to.position.sub(to.target).multiplyScalar(cam.room.far || 1).add(to.target);
      const dir = to.target.clone().sub(to.position), px = 2 * dir.length() * Math.tan(view.camera.fov * Math.PI / 360) / H;
      const right = dir.normalize().clone().cross(view.camera.up).normalize(), up = right.clone().cross(dir);
      const by = right.multiplyScalar(-cam.room.x * px).add(up.multiplyScalar(cam.room.y * px));
      to.target.add(by); to.position.add(by);
    }
    return to;
  }
  // x, y: how far right and down the character stands from the stage's middle, in CSS pixels (0, 0: in the middle); far:
  // how many times further the camera is
  function makeRoom(x = 0, y = 0, far = 1) {
    if (Math.abs((cam.room?.x || 0) - x) < 2 && Math.abs((cam.room?.y || 0) - y) < 2) return;
    cam.room = {x, y, far};
    if (!cam.moved) camera(cam.preset);
  }
  function camera(name, {instant = false} = {}) {
    if (name === 'reset') name = 'three-quarter';
    if (!CAMERAS.includes(name)) return;
    if (!instant) cam.chosen = true;
    cam.moved = false;
    if (name === 'hands' && cam.preset === 'hands' && !instant) cam.side = cam.side === 'R' ? 'L' : 'R';
    else if (name !== 'hands') cam.side = 'R';
    const prev = cam.preset;
    cam.preset = name;
    syncBar();
    if (store?.get && store.get().camera?.preset !== name) store.set({camera: {...store.get().camera, preset: name}});
    if (prev !== name || !instant) emit('camera:change', {preset: name});
    if (!view?.renderer || !base) return;
    const to = viewOf(name), c = view.controls;
    c.minDistance = 0.18; c.maxDistance = Math.max(4, viewOf('full').dist * 2.2);
    c.maxPolarAngle = Math.PI * 0.6;
    view.camera.near = 0.02; view.camera.far = 60; view.camera.updateProjectionMatrix();
    moveTo(to, instant);
  }
  function moveTo(to, instant) {
    const from = {target: view.controls.target.clone(), position: view.camera.position.clone()};
    if (instant || reduced() || !framed) {
      view.controls.target.copy(to.target); view.camera.position.copy(to.position); view.controls.update(); cam.tween = null; view.render();
      return;
    }
    cam.tween = {path: M.C.orbitPath(M.THREE, from, to), t0: performance.now(), ms: M.C.EASE_MS};
    view.render();
  }
  function orbit(dTheta, dPhi) {
    const {THREE} = M, c = view.controls, off = view.camera.position.clone().sub(c.target);
    const s = new THREE.Spherical().setFromVector3(off);
    s.theta += dTheta;
    s.phi = Math.max(0.15, Math.min(c.maxPolarAngle || Math.PI * 0.6, s.phi + dPhi));
    view.camera.position.copy(c.target).add(off.setFromSpherical(s));
  }
  function turn(rad) {
    if (!view || !base) return;
    cam.moved = true;
    const {THREE} = M, c = view.controls, off = view.camera.position.clone().sub(c.target), s = new THREE.Spherical().setFromVector3(off);
    s.theta += rad;
    moveTo({target: c.target.clone(), position: c.target.clone().add(new THREE.Vector3().setFromSpherical(s))}, false);
  }
  function zoomBy(f) {
    if (!view || !base) return;
    cam.moved = true;
    const c = view.controls, off = view.camera.position.clone().sub(c.target);
    const d = Math.max(c.minDistance, Math.min(c.maxDistance, off.length() * f));
    moveTo({target: c.target.clone(), position: c.target.clone().add(off.setLength(d))}, false);
  }
  function setTurntable(on, save = true) {
    cam.turntable = !!on && !reduced();
    syncBar();
    if (save && store?.get) store.set({camera: {...store.get().camera, turntable: cam.turntable}});
    view?.wake?.();
  }
  function onKey(e) {
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    const k = e.key;
    let used = true;
    if (k === 'ArrowLeft') turn(-0.26);
    else if (k === 'ArrowRight') turn(0.26);
    else if (k === 'ArrowUp') { if (view && base) { orbit(0, -0.12); view.controls.update(); view.render(); } }
    else if (k === 'ArrowDown') { if (view && base) { orbit(0, 0.12); view.controls.update(); view.render(); } }
    else if (k === '+' || k === '=') zoomBy(0.85);
    else if (k === '-' || k === '_') zoomBy(1 / 0.85);
    else if (/^[1-7]$/.test(k)) camera(CAMERAS[Number(k) - 1]);
    else if (k === 'r' || k === 'R') camera('reset');
    else used = false;
    if (used) e.preventDefault();
  }
  // a click on the model: the garment under the pointer (viewer:pick), the body or nothing ({id: null}); double: frame it
  function pickAt(x, y, frame) {
    if (!view?.renderer || !base) return;
    const {THREE} = M, r = view.renderer.domElement.getBoundingClientRect();
    const ndc = new THREE.Vector2(((x - r.left) / r.width) * 2 - 1, -((y - r.top) / r.height) * 2 + 1);
    const ray = new THREE.Raycaster();
    ray.setFromCamera(ndc, view.camera);
    const owner = new Map();
    for (const [k, s] of view.slots) owner.set(s.root, k);
    const shown = o => { for (let p = o; p; p = p.parent) if (!p.visible) return false; return true; };
    const list = [];
    view.root.traverse(o => { if ((o.isMesh) && shown(o)) list.push(o); });
    const hit = ray.intersectObjects(list, false)[0];
    let key = null;
    for (let p = hit?.object; p && key == null; p = p.parent) if (owner.has(p)) key = owner.get(p);
    const id = key && key !== 'preview' && !key.startsWith('base-') ? key.replace(/#hd$/, '') : null;
    const s = id ? slots.get(id) : null;
    if (frame && s) { frameSlot(id); return; }
    emit('viewer:pick', {id: s ? id : null, slot: s ? (s.item?.slot || s.part || null) : null});
  }
  function frameSlot(id) {
    cam.moved = true;
    const {THREE} = M, r = view.slots.get(id)?.root;
    if (!r) return;
    const box = new THREE.Box3().setFromObject(r, true);
    if (box.isEmpty()) return;
    const size = box.getSize(new THREE.Vector3()), centre = box.getCenter(new THREE.Vector3());
    const tt = Math.tan(THREE.MathUtils.degToRad(view.camera.fov) / 2);
    const d = Math.max(0.35, Math.max(size.y * 1.25 / 2 / tt, size.x * 1.25 / 2 / (tt * view.camera.aspect)));
    const dir = view.camera.position.clone().sub(view.controls.target).normalize();
    moveTo({target: centre, position: centre.clone().addScaledVector(dir, d)}, false);
  }

  // ---- quality
  async function setQuality(qq, {hdplus: plus} = {}) {
    let next = normQ(qq || host.quality?.());
    if (next === 'hdp') { next = 'hd'; plus = true; }
    const plusChanged = typeof plus === 'boolean' && plus !== hdPlus;
    if (typeof plus === 'boolean') hdPlus = plus;
    if (next === quality) { if (plusChanged && hdWanted()) startHd(); return; }
    const before = quality;
    quality = next;
    cancelHd();
    queue?.cancel(tier => tier !== 'web');
    if (!view?.renderer) return;
    // Simple is set when a view is made (no smoothing), so going in or out of it makes the view again
    if ((before === 'simple') !== (next === 'simple')) { await rebuild(); return; }
    view.setTier(next === 'hdp' ? 'hd' : next);
    cache.max = M.S.CACHE_BYTES[next === 'hdp' ? 'hd' : next] || cache.max;
    if (hdWanted()) startHd();
    else await downToWeb();
    hdBadge();
  }
  // back to the web files of every piece shown in HD (from the cache when they're kept)
  async function downToWeb() {
    const {THREE, L, S} = M, v = view, rig = v.base;
    const current = () => v === view && v.base === rig && !hdWanted();
    hd.done = hd.total = 0;
    if (base && base.tier !== 'web') {
      const e = await template(S.tiersFor(C.base, 'web')[0].src, 'web', {kind: 'base'}).catch(() => null);
      if (e && current()) {
        const U = L.pieceUniforms(THREE); U.sgFade.value = 0;
        const r = v.replaceBase(instance(e, U, {base: true}), {meshLayers: C.layers || {}});
        const old = base; base = {...old, key: e.key, tier: 'web', uniforms: U};
        afterChange();
        await crossFade([U], [old.uniforms]);
        v.dropMeshes(r?.old || []);
        if (v === view) afterChange();
        unpin(old.key);
      }
    }
    for (const s of [...slots.values()]) {
      if (!current()) return;
      if (s.tier === 'web') continue;
      const e = await template(S.tiersFor(srcOf(s.item.m3d), 'web')[0].src, 'web').catch(() => null);
      if (e && current() && slots.get(s.id) === s) await fadePiece(s, e, 'web');
    }
    if (current() && hairTier() !== 'web' && C.hair) {
      const e = await template(S.tiersFor(C.hair, 'web')[0].src, 'web').catch(() => null);
      if (e && current()) await putBaseHair([{slot: 'base-hair', entry: e, tier: 'web'}]);
    }
  }
  // the view made again (quality in or out of Simple, after a lost context): every piece loads on the new one
  async function rebuild() {
    if (paused) return;
    teardown();
    if (who) await setCharacter(who, {shape});
  }
  function teardown() {
    dressCtl?.abort(); cancelHd();
    for (const l of loading.values()) l.ctl.abort();
    loading.clear();
    clearTimeout(busyTimer); busyTimer = 0; if (dom.busy) dom.busy.hidden = true;
    endPreview(true);
    queue?.cancel();
    fades.clear(); cam.tween = null;
    still.obj?.dispose(); still.obj = null; still.go = false;
    idle.rig?.forget(); idle.rig = null; idle.roots = []; idle.active = false; idle.amp = 0; idle.rebind = true;
    cancelCover(); coverCache.clear();
    if (contact) { for (const m of [contact.body, ...contact.feet]) { m.geometry.dispose(); m.material.dispose(); } contact.tex.dispose(); contact = null; }
    if (view) { try { view.dispose(); } catch { /* gone already */ } }
    lookCtl?.abort(); lk = null;
    view = null; base = null; baseHair = []; slots.clear(); selected.clear(); lit = null;
    hideLimits();
    cache?.clear(); cache = null;
    perf.bytesDirty = true;
  }
  // the WebGL context lost (the graphics memory ran out): the page's rule, Simple from now on and the view made again;
  // on Simple already it says so and waits for Show in 3D
  function onLost(e) {
    e.stopPropagation?.();
    const lostQ = e.detail?.quality || view?.quality || quality;
    // the page's rule through the host (CONTRACT.md 3, host.lost); without one, again unless it was Simple already
    let again = lostQ !== 'simple';
    try { if (typeof host.lost === 'function') again = !!host.lost(lostQ); } catch { /* the page's rule failed: keep ours */ }
    emit('viewer:lost', {quality: lostQ});
    teardown();
    if (again) { quality = 'simple'; lostNote = t('The 3D view ran out of memory, so it’s on Simple quality now.'); note(lostNote); setTimeout(() => { if (!disposed) setCharacter(who, {shape}).then(() => setTimeout(() => { if (lostNote) { lostNote = ''; note(''); } }, 6000)); }, 0); }
    else note(t('The 3D view ran out of memory. Close other programs or browser tabs, then load it again.'), true);
  }
  function onHostUpdate() {
    if (waitModels) {
      const current = host.models3d?.();
      if (current?.manifest || (zemaStage() && (current?.failed || current?.error))) {
        const w = waitModels; waitModels = null; setCharacter(w, {shape}); return;
      }
    }
    const hq = normQ(host.quality?.() || quality);
    if (hq !== quality && !(quality === 'hdp' && hq === 'hd')) setQuality(hq);
    // another model picked (NPC swap's look, or the own look back): the stage draws it (1.61.0)
    else if (who && (base || charBusy) && !paused && npcNow(who) !== npcWant) setCharacter(who, {shape});
  }

  // ---- stage (lane B), pictures, counters
  function setStage(s) {
    if (stage && stage !== s) { try { stage.dispose?.(); } catch { /* lane B's */ } }
    stage = s || null;
    if (view?.renderer && stage) { try { stage.apply?.(three()); } catch (e) { emit('error', {module: NAME, code: 'stage', detail: String(e?.message || e)}); } view.render(); }
  }
  function three() { return view?.renderer && M ? {THREE: M.THREE, scene: view.scene, camera: view.camera, renderer: view.renderer, viewer: view} : null; }
  // a still picture drawn off the screen: the view's drawing buffer is resized for one frame (so tone mapping and
  // smoothing are the view's own), read into a canvas, scaled down when supersampled, and the view drawn again
  async function renderTo(w, h, opts = {}) {
    holdPose(true);
    try {
      if (opts.outfit && view) {
        // A batch picture can start as soon as the web tier is ready. Let
        // in-flight replacements settle without waiting on a slow download.
        const v = view, person = who, start = performance.now();
        while (fades.size || [...hdJobs.values()].some(j => j.state !== 'done')) {
          if (performance.now() - start > 540) break;
          await new Promise(resolve => setTimeout(resolve, 20));
          if (disposed || v !== view || person !== who) return null;
        }
      }
      return await renderNow(w, h, opts);
    } finally { holdPose(false); }
  }
  async function renderNow(w, h, {transparent = false, scale = 1, outfit = false} = {}) {
    const v = view;
    if (!v?.renderer || !base || typeof document === 'undefined') return null;
    w = Math.max(1, Math.round(w)); h = Math.max(1, Math.round(h));
    const r = v.renderer, gl = r.getContext(), dims = gl.getParameter(gl.MAX_VIEWPORT_DIMS) || [4096, 4096];
    const max = Math.min(8192, r.capabilities.maxTextureSize || 4096, dims[0], dims[1]);
    let s = Math.max(1, Math.min(4, Number(scale) || 1));
    while (s > 1 && (w * s > max || h * s > max)) s = Math.max(1, s - 0.5);
    if (w * s > max || h * s > max) { const k = max / Math.max(w * s, h * s); w = Math.floor(w * k); h = Math.floor(h * k); }
    const W = Math.round(w * s), H = Math.round(h * s);
    const cam0 = v.camera, aspect0 = cam0.aspect, fov0 = cam0.fov, pr0 = r.getPixelRatio(), size0 = r.getSize(new M.THREE.Vector2());
    const bg0 = v.scene.background, clear0 = r.getClearAlpha(), res0 = hairShared.sgRes.value.clone();
    // A Looks card should show the entire outfit even after a face close-up.
    // The detached camera leaves OrbitControls and the user's framing alone.
    const capture = outfit ? cam0.clone() : cam0;
    const floor = outfit && v.ground?.material, shadow = floor?.opacity;
    try {
      // the same subject: the vertical field of view kept, widened when the picture is narrower than the view
      const a = W / H;
      if (outfit) {
        const {target, position} = M.C.presetView(M.THREE, 'three-quarter', {box: bodyBox(), aspect: a, fov: fov0});
        position.x = 2 * target.x - position.x;
        // Leave headroom and space below the nearest shoe. The live
        // stage's floor would draw a sharp dark patch on a portrait card.
        position.lerp(target, -.09);
        if (floor && Number.isFinite(shadow)) floor.opacity = shadow * .36;
        capture.position.copy(position); capture.lookAt(target);
      } else if (a < aspect0) capture.fov = M.THREE.MathUtils.radToDeg(2 * Math.atan(Math.tan(M.THREE.MathUtils.degToRad(fov0) / 2) * aspect0 / a));
      capture.aspect = a; capture.updateProjectionMatrix();
      r.setPixelRatio(1); r.setSize(W, H, false);
      if (gl.drawingBufferWidth < W || gl.drawingBufferHeight < H) throw new Error('picture too large');
      if (transparent) { v.scene.background = null; r.setClearAlpha(0); }
      hairShared.sgRes.value.set(W, H);
      r.render(v.scene, capture);
      const out = document.createElement('canvas');
      out.width = w; out.height = h;
      const g = out.getContext('2d');
      g.imageSmoothingEnabled = true; g.imageSmoothingQuality = 'high';
      // not transparent: the backdrop's colour under the picture (a plain backdrop is drawn behind the canvas, not in it)
      if (!transparent) {
        const c = v.scene.background?.isColor ? '#' + v.scene.background.getHexString() : store?.get?.().lighting?.colour;
        g.fillStyle = /^#[0-9a-f]{6}$/i.test(c || '') ? c : '#16152b';
        g.fillRect(0, 0, w, h);
      }
      g.drawImage(r.domElement, 0, 0, W, H, 0, 0, w, h);
      // Restore the live drawing buffer in finally before encoding yields.
      return new Promise(res => out.toBlob(b => res(b), 'image/png'));
    } catch (e) {
      emit('error', {module: NAME, code: 'picture', detail: String(e?.message || e)});
      return null;
    } finally {
      cam0.fov = fov0; cam0.aspect = aspect0; cam0.updateProjectionMatrix();
      if (floor) floor.opacity = shadow;
      v.scene.background = bg0; r.setClearAlpha(clear0);
      r.setPixelRatio(pr0); r.setSize(size0.x, size0.y, false);
      hairShared.sgRes.value.copy(res0);
      v.render?.();
    }
  }
  function stats() {
    const f = view?.stats?.() || {ms: 0, calls: 0, triangles: 0};
    if (perf.bytesDirty && view && M) { perf.bytes = M.S.estimateBytes(view.scene); perf.bytesDirty = false; }
    const tiers = new Set([base?.tier, ...[...slots.values()].map(s => s.tier)].filter(Boolean));
    return {fps: perf.draws.filter(x => performance.now() - x < 1000).length, frameMs: f.ms || 0, drawCalls: f.calls || 0, triangles: f.triangles || 0,
      gpuBytes: view ? perf.bytes : 0, hd: {...hd}, tier: tiers.size > 1 ? 'mixed' : [...tiers][0] || 'web', quality, cache: cache ? {bytes: cache.bytes, entries: cache.size} : null,
      queue: queue?.stats() || null, slicer: slicer?.stats() || null, hdJobs: [...hdJobs.values()].map(j => `${j.key}:${j.tier}:${j.state}`),
      still: still.obj ? {passes: still.obj.count, of: still.obj.max} : null, pose: armsOut ? 'bind' : stance.key || 'bind',
      // 1.62.0: the idle animation (on: the switch; active: moving now; fps: its frame rate; holds: photos and pictures)
      idle: {on: idle.on && !calm(), active: idle.active, amp: Math.round(idle.amp * 100) / 100, fps: idle.fps, gap: M ? Math.round(view ? idleGap() : 0) : 0, cost: Math.round(idle.cost * 10) / 10, holds: idle.holds,
        wanted: !!M && idleWanted(), seen: idle.seen, shown: idle.shown, clock: Math.round(idle.clock * 10) / 10,
        rig: idle.rig?.stats?.() || null},
      // 1.61.0: the NPC look drawn ('' for the player's own model)
      model: base?.model || '', requestedModel: requestedBody() === MIXED ? 'mixed' : requestedBody(), modelNote: modelNote(), char: base?.who || '', making: !!charBusy,
      // 1.60.0: what is drawn and loading, and the camera (the QA probe checks a piece change never moves it)
      pieces: [...slots.values()].map(x => ({id: x.id, hidden: !!x.hidden})), loading: [...loading.keys()], paused, variants: variantReport(),
      camera: view?.camera ? {preset: cam.preset, moved: !!cam.moved, at: view.camera.position.toArray().map(x => Math.round(x * 1000) / 1000)} : null};
  }

  // ---- a make-up on the face (1.70.0): id a kit ('' none), url its picture. View only, the outfit untouched. The
  // game's women share one face layout, so it fits another character's face on Lucia too. Answers whether it shows
  const faceOk = () => who === 'lucia' && !!base;
  function syncFace() { if (faceU) faceU.sgMakeupOn.value = mk.tex && mk.id && faceOk() ? 1 : 0; }
  async function makeup(id, {url = ''} = {}) {
    const job = ++mk.job;
    mk.id = id || ''; mk.url = url;
    let tex = null;
    if (id && url && M && faceU) {
      const {THREE} = M;
      try {
        const res = await fetch(url);
        if (!res.ok) throw new Error(`makeup ${res.status}`);
        const bmp = await createImageBitmap(await res.blob(), {premultiplyAlpha: 'none', colorSpaceConversion: 'none'});
        if (job !== mk.job || disposed) { bmp.close?.(); return false; }
        tex = new THREE.Texture(bmp);
        tex.flipY = false; tex.colorSpace = THREE.NoColorSpace; tex.generateMipmaps = true; tex.minFilter = THREE.LinearMipmapLinearFilter; tex.anisotropy = 4;
        tex.needsUpdate = true;
      } catch (e) {
        if (job !== mk.job) return false;
        mk.id = '';
        emit('error', {module: 'viewer', code: 'makeup', detail: String(e?.message || e)});
      }
    }
    if (id && !tex && mk.id) return false;                       // no view yet: ensureView asks again
    const old = mk.tex;
    mk.tex = tex;
    if (faceU) faceU.sgMakeup.value = tex || faceU.none;
    if (old) { old.dispose(); old.image?.close?.(); }
    syncFace();
    redraw();
    return !!tex && faceOk();
  }

  // ---- extras around the contract: view events by name, and one piece shown (view only, the outfit untouched)
  function on(name, fn) { const n = name.includes(':') ? name : `viewer:${name}`; return bus ? bus.on(n, fn) : () => {}; }
  function wear(id) { if (!HEX8.test(id || '') || want.some(p => p.id === id)) return Promise.resolve(); return dress([...want, {id, hidden: false}]); }

  // a drawn piece painted again (ctx.paint), and one frame for what it changed
  function repaint(wanted) { for (const id of slots.keys()) { const r = view?.slots.get(id)?.root; if (r && wanted(id)) ctx.paint?.(id, r, M.THREE); } }
  function redraw() { still.go = false; view?.render(); }

  function dispose() {
    disposed = true;
    for (const f of offs.splice(0)) { try { f(); } catch { /* gone */ } }
    teardown();
    queue?.dispose(); queue = null;
    el?.querySelector?.('[data-wdx-view]')?.remove?.();
    el = null; dom = {}; stage = null;
  }
  const readyFor = person => !!base && !charBusy && who === person && base.who === person && base.src === C?.base;
  return {mount, setCharacter, dress, readyFor, preview, endPreview, camera, highlight, setHidden, veil, setQuality, setStage, renderTo, stats, three, showLook, on, wear, prefetch, pause, holdPose, idle: setIdle, repaint, redraw, makeup, tryHair, makeRoom, dispose,
    previewShape, shape: w => who === w ? shape : ''};
}

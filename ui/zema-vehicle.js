// Save Garage fork · Zema Design. GPL v3 with the additional terms in NOTICE.
// A single non-interactive Studio showroom behind the current parked record.
// The workshop's real 3D, edit and paint controls remain on the card.
(() => {
  'use strict';
  let paused = false;
  function create(stage, tr) {
    const root = document.documentElement;
    const reduced = matchMedia('(prefers-reduced-motion: reduce)');
    const forced = matchMedia('(forced-colors: active)');
    const host = document.createElement('div'), toggle = document.createElement('button');
    const note = document.createElement('span');
    note.className = 'z-model-note';
    note.setAttribute('role', 'status');
    host.className = 'z-turntable';
    toggle.type = 'button';
    toggle.className = 'z-spin';
    let selected, viewer, job, decoding, frame, settle, automatic, loaded, explicit, lost, closed;
    const small = () => root.hasAttribute('data-z-medium') || root.dataset.cv === 'high-contrast' || forced.matches;
    const visible = () => !document.hidden && !root.hasAttribute('data-z-menu') && !document.querySelector('dialog[open]');
    function cancel() {
      clearTimeout(settle);
      settle = 0;
      cancelAnimationFrame(frame);
      frame = 0;
      job?.abort();
      job = null;
      loaded = false;
      note.textContent = '';
      stage.removeAttribute('data-z-model');
      if (viewer?.spin) viewer.setSpin(false);
    }
    function stop() {
      cancel();
      decoding = null;
      if (viewer) viewer.dispose();
      viewer = null;
      host.remove();
      host.replaceChildren();
    }
    function motion() {
      if (!selected || closed) return;
      const motionAllowed = loaded && !reduced.matches && selected.motionOK();
      const spin = loaded && !paused && motionAllowed;
      const on = !!spin && visible() && !small();
      if (viewer && !job && viewer.spin !== on) viewer.setSpin(on);
      toggle.hidden = small() || (loaded && !motionAllowed);
      toggle.setAttribute('aria-pressed', String(!!spin));
      toggle.setAttribute('aria-busy', String(!!job));
      const name = tr(job ? 'Cancel' : lost ? 'Try again' : 'Turntable');
      const label = (job ? '×  ' : spin ? 'Ⅱ  ' : '▷  ') + name;
      if (toggle.textContent !== label) toggle.textContent = label;
      toggle.setAttribute('aria-label', job ? name + ' · ' + tr('Loading the 3D model…') : name);
      toggle.title = tr(job ? 'Loading the 3D model…' : loaded ? 'Turntable' : 'View in 3D');
    }
    function fail() {
      lost = true;
      explicit = false;
      stop();
      motion();
    }
    async function start() {
      frame = 0;
      if (!selected || closed || small() || !visible() || job || loaded) return;
      const ctl = job = new AbortController(), {signal} = ctl;
      const current = () => !signal.aborted && job === ctl && stage.isConnected && selected?.valid();
      motion();
      let done;
      try {
        // Start fetching as soon as the selection settles. A cache hit must
        // also yield the main thread for the selected row and photo to paint
        // before parsing meshes and compiling material shaders.
        const [model] = await Promise.all([selected.prepare(signal), new Promise(resolve => {
          const ch = new MessageChannel();
          ch.port1.onmessage = () => { ch.port1.close(); ch.port2.close(); resolve(); };
          ch.port2.postMessage(null);
        })]);
        if (!current()) return;
        if (!model) {
          // An uninstalled model is a normal still-image fallback.
          show(null);
          return;
        }
        // A superseded parse can outlive its fetch. Let Studio discard the
        // aborted geometry before reusing this scene and its WebGL context.
        if (decoding) await decoding.catch(() => {});
        if (!current()) return;
        if (small() || !visible()) return stop();
        done = selected.guard();
        if (!viewer) {
          stage.append(host);
          viewer = new model.Showroom(host, {quality: selected.quality, backdrop: null, onDemand: true,
            backdropAuto: false, backdropButton: false, view: [-.9, .285, -1]});
          viewer.setSpin(false);
          viewer.controls.enabled = false;
          viewer.controls.autoRotateSpeed = .83;
          // Light the assembly. Do not recolour its paint or edit materials.
          viewer.scene.environmentIntensity = .48;
          viewer.rim.color.set(0xff4076);
          viewer.rim.intensity = 2.65;
          viewer.fill.color.set(0xff5688);
          viewer.fill.intensity = 1.55;
          viewer.key.color.set(0xff9ab3);
          viewer.key.intensity = 1.8;
        }
        // Studio's assembly loaders swap the previous root after the new
        // scene is ready. This keeps the compiled materials reusable.
        const pending = decoding = model.load(viewer);
        let result;
        try { result = await pending; }
        finally { if (decoding === pending) decoding = null; }
        if (!current()) return;
        viewer.scene.background = null;
        viewer.renderer.setClearColor(0, 0);
        viewer.render();
        // Keep the selected photo visible through fetch, decode and first draw.
        const finish = done;
        done = null;
        requestAnimationFrame(() => {
          if (current()) {
            job = null;
            loaded = true;
            if (result?.fallback) note.textContent = tr('Showing the standard model. Some HQ parts are not visible.');
            stage.dataset.art = 'car';
            stage.setAttribute('data-z-model', '');
            motion();
          }
          requestAnimationFrame(() => finish?.());
        });
      } catch {
        if (current()) fail();
      } finally { done?.(); }
    }
    function adapt() {
      if (!selected || closed) return;
      if (small() || ((job || frame || settle) && !visible())) stop();
      else if (!settle && !frame && !job && !loaded && visible() && (explicit || (automatic && !lost))) {
        // Keep the photo and editor immediate. Only build a scene for a
        // resting selection, never each row in a held-key or stick sweep.
        if (explicit) frame = requestAnimationFrame(start);
        else settle = setTimeout(() => {
          settle = 0;
          frame = requestAnimationFrame(start);
        }, 130);
      }
      motion();
    }
    function show(source, card) {
      if (!source || closed) {
        toggle.remove();
        note.remove();
        if (selected) stop();
        selected = null;
        return;
      }
      if (!selected || source.garage !== selected.garage || source.library !== selected.library ||
          source.manifest !== selected.manifest || source.key !== selected.key) {
        if (selected?.quality !== source.quality || source.garage !== selected?.garage || source.library !== selected?.library) stop();
        else cancel();
        explicit = lost = false;
        selected = source;
        automatic = source.auto;
      }
      const media = card.querySelector('.ga-vcard-media') || card;
      if (toggle.parentElement !== media) media.append(toggle, note);
      adapt();
    }
    toggle.addEventListener('click', () => {
      if (loaded) paused = !paused;
      else if (job) { automatic = explicit = false; stop(); }
      else { cancel(); explicit = true; lost = paused = false; }
      adapt();
    });
    host.addEventListener('sg-3d-lost', fail);
    const overlay = new MutationObserver(adapt);
    overlay.observe(document.body, {subtree: true, attributes: true, attributeFilter: ['open']});
    overlay.observe(root, {attributes: true, attributeFilter: ['data-z-menu', 'data-cv']});
    document.addEventListener('visibilitychange', adapt);
    reduced.addEventListener('change', motion);
    forced.addEventListener('change', adapt);
    return {show, adapt, close() {
      closed = true;
      overlay.disconnect();
      reduced.removeEventListener('change', motion);
      forced.removeEventListener('change', adapt);
      document.removeEventListener('visibilitychange', adapt);
      toggle.remove();
      note.remove();
      stop();
    }};
  }
  window.SGZemaVehicle = {create};
})();

// Save Garage fork · Zema Design. GPL v3 with the additional terms in NOTICE.
// This is an optional presentation layer for the existing Three.js Showroom.
// It never loads an asset, edits a model or updates the user's background choice.
(() => {
  'use strict';

  // A low rubber platform over the inspection pit. Its tread repeats at
  // a fixed scale. The backdrop owns the mesh and texture for disposal.
  function servicePad(T, aniso) {
    const tile = document.createElement('canvas');
    tile.width = tile.height = 256;
    const g = tile.getContext('2d');
    if (!g) return null;
    g.fillStyle = '#222228';
    g.fillRect(0, 0, 256, 256);
    for (let x = 0; x < 256; x += 64) {
      const up = x % 128 === 0;
      g.save();
      g.translate(x, up ? 64 : 0);
      g.transform(1, up ? -1 : 1, 0, 1, 0, 0);
      for (let y = -64; y < 320; y += 16) {
        const ridge = g.createLinearGradient(0, y, 0, y + 15);
        ridge.addColorStop(0, '#151519');
        ridge.addColorStop(.24, '#39393d');
        ridge.addColorStop(1, '#26262a');
        g.fillStyle = ridge;
        g.fillRect(1, y, 62, 14);
      }
      g.restore();
    }
    const map = new T.CanvasTexture(tile);
    map.wrapS = map.wrapT = T.RepeatWrapping;
    map.colorSpace = T.SRGBColorSpace;
    map.anisotropy = Math.min(8, aniso || 1);
    const geo = new T.BoxGeometry(1, 1, 1), p = geo.attributes.position;
    for (let i = 0; i < p.count; i++) {
      if (p.getY(i) > 0) p.setXYZ(i, p.getX(i) * .955, .5, p.getZ(i) * .975);
    }
    geo.computeVertexNormals();
    const pad = new T.Mesh(geo, new T.MeshStandardMaterial({map, roughness: .88, metalness: .09}));
    pad.position.y = .029;
    pad.receiveShadow = true;
    pad.name = 'studio-service-pad';
    return pad;
  }

  window.SGZemaStudio = (T, view) => {
    const cam = view.camera, orbit = view.controls;
    let active = false, wide = false, saved = null;
    const finishes = new WeakMap();
    const clamp = T.MathUtils.clamp;
    const scaleDistance = (p, t, ratio) => p.sub(t).multiplyScalar(ratio).add(t);

    function restore(resume = true) {
      if (!saved) return;
      const s = saved;
      saved = null;
      cam.fov = s.fov;
      cam.near = s.near;
      orbit.minDistance = s.min;
      orbit.target.copy(s.target);
      cam.position.copy(s.position);
      cam.updateProjectionMatrix();
      orbit.update();
      // Leaving a close view can happen on resize or after a toolbar refresh.
      if (resume && s.spin) view.setSpin(true, true);
    }

    // Only on a deliberate category change. Save the exact free camera
    // including the zoom, so a return to the exterior is reversible.
    function inspect(category) {
      if (saved?.category === category) return;
      restore();
      const size = view.home?.vehicleSize, car = view.vehicle?.root;
      if (!wide || !car || !size || view.photo || !(size.z > 0)) return;
      const anchor = name => {
        const node = car.getObjectByName(name);
        return node && view.mmShown(node, car) ? node.getWorldPosition(new T.Vector3()) : null;
      };
      let eye, target, fov;
      if (category === 'wheels') {
        const wheel = anchor('wheel_lf');
        if (!wheel) return;
        const radius = wheel.y - (view.home.target.y - size.y / 2);
        if (!(radius > .08 && radius < 1.6)) return;
        const length = clamp(size.z, 7 * radius, 14 * radius);
        eye = wheel.clone().add(new T.Vector3(-.77, .086, -.42).multiplyScalar(length));
        target = wheel.clone().add(new T.Vector3(.08, .036, .24).multiplyScalar(length));
        fov = 34;
      } else if (category === 'interior') {
        const steering = anchor('steeringwheel'), seat = anchor('seat_dside_f');
        if (!steering || !seat) return;
        const d = steering.distanceTo(seat);
        if (!(d > .26 && d < .98 && steering.z < seat.z)) return;
        const side = steering.x < seat.x - .3 || seat.x < 0 ? 1 : -1;
        eye = steering.clone().add(new T.Vector3(.69 * side, .32, 1.64).multiplyScalar(d));
        target = steering.clone().add(new T.Vector3(.53 * side, -.39, -.19).multiplyScalar(d));
        fov = 62;
      } else return;
      saved = {category, spin: view.spin, fov: cam.fov, near: cam.near, min: orbit.minDistance,
        target: orbit.target.clone(), position: cam.position.clone()};
      if (view.spin) view.setSpin(false);
      cam.near = Math.min(.012, cam.near);
      cam.fov = fov;
      orbit.minDistance = Math.min(.08, orbit.minDistance);
      orbit.target.copy(target);
      cam.position.copy(eye);
      cam.updateProjectionMatrix();
      orbit.update();
      view.render();
    }

    function resize(w, h) {
      const layout = view.host.isConnected && getComputedStyle(view.host).getPropertyValue('--z-showroom').trim();
      const changed = active !== !!layout;
      active = !!layout;
      const next = layout === 'wide';
      if (wide && !next) {
        restore();
        cam.clearViewOffset();
      }
      wide = next;
      if (wide) {
        // The vehicle strip can wrap as names, translations and badges
        // change. Keep the existing background switch beside the cameras.
        const area = view.host.closest?.('.st-view');
        if (area) {
          const inset = Math.ceil(h - area.getBoundingClientRect().bottom + 2);
          view.host.style.setProperty('--shop-bottom', inset + 'px');
        }
        // Shift the lens, leaving the orbit pivot on the real vehicle.
        const side = getComputedStyle(view.host).direction === 'rtl' ? -1 : 1;
        cam.setViewOffset(w, h, -w * side * clamp(.255 - .119 * w / h, .028, .092), -h * .032, w, h);
      }
      if (changed && view.vehicle?.root) {
        if (view.bd?.root) view.bdPlace();
        view.stage();
      }
    }

    // A material can be shared by dozens of wall panels. Apply our tint
    // once to its original colour. Keep the normal room look for a switch
    // to Default, even when the asset stays loaded in the same viewer.
    function surfaces(root, original) {
      const colours = [];
      for (const [mat, colour] of original) {
        colours.push([mat, mat.color.clone(), colour.multiplyScalar(.26)]);
      }
      finishes.set(root, {colours, tinted:false});
    }

    function room(root, size) {
      const state = finishes.get(root);
      if (state && state.tinted !== active) {
        for (const [mat, normal, tinted] of state.colours) mat.color.copy(active ? tinted : normal);
        state.tinted = active;
      }
      let pad = root.children.find(child => child.name === 'studio-service-pad');
      if (pad) pad.visible = false;
      if (!active || !size) return;
      // The garage's inspection pit runs along X. Vehicles face -Z.
      root.rotation.y = Math.PI / 2;
      if (size.z < 10 && size.x < 4) {
        pad ||= servicePad(T, view.anisotropy);
        if (pad) {
          if (!pad.parent) root.add(pad);
          pad.visible = true;
          root.position.y -= .065;
          pad.scale.set(Math.max(size.z + 1.4, 6.7), .067, Math.max(size.x + 1.5, 3.2));
          pad.material.map.repeat.set(pad.scale.x / .42, pad.scale.z / .42);
        }
      }
      root.updateMatrixWorld(true);
    }

    // Small contact shadows at the real hubs, sharing the viewer's
    // gradient texture. The normal stage cleanup owns every new mesh.
    function contact(car, bottom, blob) {
      if (!active) return;
      blob.position.y = bottom + .012;
      blob.material.opacity = 1.45;
      blob.scale.set(1.11, 1.08, 1);
      const p = new T.Vector3();
      for (const name of ['wheel_lf', 'wheel_rf', 'wheel_lr', 'wheel_rr']) {
        const hub = car.getObjectByName(name);
        if (!hub || !view.mmShown(hub, car)) continue;
        hub.getWorldPosition(p);
        const r = p.y - bottom;
        if (!(r > .08 && r < 1.6)) continue;
        const spot = new T.Mesh(new T.PlaneGeometry(2.4 * r, 2.45 * r), blob.material.clone());
        spot.rotation.x = -Math.PI / 2;
        spot.position.set(p.x, bottom + .009, p.z);
        spot.renderOrder = 2;
        view.floor.add(spot);
      }
    }

    return {
      get active() { return active; },
      get wide() { return wide; },
      get category() { return saved?.category; },
      get exteriorFov() { return saved?.fov || cam.fov; },
      resize, inspect, restore, contact, room, surfaces,
      manual() { if (saved) saved.spin = false; },
      refit(ratio) {
        if (!saved) return false;
        scaleDistance(saved.position, saved.target, ratio);
        saved.min *= ratio;
        return true;
      }
    };
  };
})();

// Save Garage development fork · GPL-3.0 with the additional terms in NOTICE.
// The catalogue thumbnails have sample numbers baked in. Always replace the whole number area
// before drawing a registration. Unknown pictures and the seven dealer slogans stay artwork only.
window.PlateGallery = (() => {
  'use strict';
  // Plate definition IDs, shared by cars and bikes. The masks use the 192 × 96 catalogue coordinates.
  const light = new Set('658e643c 5eacf9c4 6de7c5cd f4ac0f32 c0bc63ad dc48cc2b a00df464 8ea35a86 4f8b4b6a dfe9315f 0c5c5f5a f68e33be 723fb6e5 5019d2b6 2c46da55 9dffb91b 392dadf9 9938d714 bcfc2885 3cb0301a c8cf2512 b0030285 7bfe2d65 b5b47242 d916d0dd 33e06c9c ac3d667a 0e100a67 2296ea7d'.split(' '));
  const teal = new Set('c10861d4 f62cb498 2104a921 49cb2f57 81201e08 5d776b2f'.split(' '));
  const purple = new Set('d3f8aa0a'.split(' '));
  const blue = new Set('8dac57bb eed51a0b 0f1064c2'.split(' '));
  const full = new Set('9d38127b 3d2d4635 6b4367f1 50158b27 28abd926 562ee75d 1aa6858e 7ed91886 ea6fa7ae'.split(' '));
  const classic = new Set('e3190364 8ea35a86 f3e6a4ff 0c5c5f5a f68e33be 0f1064c2'.split(' '));
  const outline = new Set('1679e42c'.split(' '));
  const dark = new Set('9d38127b b6660a8a 28125021 28abd926 562ee75d 2b568019 7b304e73 cc9ee455 9e22fd41 10989b24 72fb1d94 2115fe8c d4c265e6 9b86f370 a84a0cf6 e3190364 f3e6a4ff 56b2c587 2379df1a 67f1e805 f5ab075a d87bcca7 9a634e57 213f6ee0 914141a8 8313a54d 333e05a7 cae93bad 1548d06b 1aa6858e 3c9d03d4 4d066586 3d2d4635 6b4367f1 c0a43b9e 086a2bea 876a058f 50158b27 7ed91886 09d139d5 940e94be eed78b45 ea6fa7ae 6d1917c7 9b65d293 c3383638 d507ef20'.split(' '));
  const supports = id => dark.has(id) || light.has(id) || blue.has(id) || teal.has(id) || purple.has(id) || outline.has(id);
  const libraryCache = new WeakMap();
  function surface(scale = 1.5) {
    const canvas = document.createElement('canvas');
    canvas.width = 192 * scale; canvas.height = 96 * scale;
    const ctx = canvas.getContext('2d');
    ctx.scale(scale, scale);
    return ctx;
  }
  function blank(img, id) {
    const ctx = surface(1);
    ctx.drawImage(img, 0, 0, 192, 96);
    // Extend the unprinted margin through each sample. Keep the seal and both borders.
    const band = (x, w, edge, y = 27, h = 43) => ctx.drawImage(img, edge, y, 1, h, x, y, w, h);
    if (full.has(id)) band(10, 172, 9);
    else if (id === '8ea35a86') band(35, 122, 34, 36, 46); // low lettering below the year
    else if (classic.has(id)) band(29, 134, 26);
    else { band(10, 66, 9); band(116, 66, 182); }
    return ctx.canvas;
  }
  // The optional local model library contains the actual unlettered plate in its colour texture.
  // Read only that image. No external files, scene parsing, WebGL or remote requests.
  async function artwork(file) {
    const response = await fetch('mm-hq/' + file);
    const length = Number(response.headers.get('content-length'));
    if (!response.ok || !(length > 28 && length < 1048576)) return null;
    const data = await response.arrayBuffer(), view = new DataView(data);
    const word = i => view.getUint32(i, true), size = word(12), bin = 28 + size;
    if (data.byteLength !== length || word(0) !== 0x46546c67 || word(4) !== 2 || word(8) !== data.byteLength ||
        word(16) !== 0x4e4f534a || bin > length || word(bin - 4) !== 0x004e4942) return null;
    const meta = JSON.parse(new TextDecoder().decode(new Uint8Array(data, 20, size)));
    const pic = meta.images?.find(x => x.mimeType === 'image/png' && x.name?.startsWith('plate_colour_'));
    const part = pic && meta.bufferViews[pic.bufferView];
    if (!part || part.buffer !== 0) return null;
    const start = bin + (part.byteOffset ?? 0), end = start + part.byteLength;
    if (!Number.isInteger(start) || !Number.isInteger(end) || start < bin || end > length || end - start < 24 ||
        view.getUint32(start) !== 0x89504e47 || view.getUint32(start + 4) !== 0x0d0a1a0a ||
        view.getUint32(start + 12) !== 0x49484452 || ![256, 512].includes(view.getUint32(start + 16)) ||
        view.getUint32(start + 20) * 2 !== view.getUint32(start + 16)) return null;
    const bitmap = await createImageBitmap(new Blob([data.slice(start, end)], {type: 'image/png'}));
    const ctx = surface(2);
    ctx.drawImage(bitmap, 0, 0, 192, 96);
    bitmap.close();
    return ctx.canvas;
  }
  function library(mm) {
    if (!mm || (!mm.files.size && !document.documentElement.hasAttribute('data-mm-installed'))) return null;
    if (!libraryCache.has(mm.data)) {
      const files = mm.files.size ? Promise.resolve(mm.files) : fetch('mm-hq/index.json?installed=1', {cache: 'no-store'})
        .then(r => r.ok ? r.json() : null).then(j => j?.files || []).catch(() => []);
      const index = files.then(names => {
        const byId = new Map();
        if (!(names instanceof Set || Array.isArray(names))) return byId;
        for (const name of names) {
          const m = /^plate_([0-9a-f]{8})[0-9a-f]{8}\.glb$/.exec(name);
          if (m) byId.set(m[1], m[0]);
        }
        return byId;
      });
      libraryCache.set(mm.data, {index, tiles: new Map(), queue: [index, index, index]});
    }
    return libraryCache.get(mm.data);
  }
  function paint(box) {
    const {gbArt: id, text} = box.dataset;
    if (!text || !box.bg || !box.isConnected) return;
    const ctx = box.ctx;
    ctx.clearRect(0, 0, 192, 96);
    ctx.drawImage(box.bg, 0, 0, 192, 96);
    const pale = light.has(id) || purple.has(id) || teal.has(id);
    ctx.fillStyle = teal.has(id) ? '#2de6ee' : purple.has(id) ? '#dfc6ff' : blue.has(id) ? '#292bba'
      : light.has(id) ? '#fffaf0' : '#101414';
    ctx.strokeStyle = pale ? '#111c' : '#ffffffe6';
    ctx.lineWidth = outline.has(id) ? 2.8 : 1.6;
    ctx.lineJoin = 'round';
    ctx.textAlign = 'center';
    ctx.font = (classic.has(id) ? 'bold ' : '') + '48px Menlo, Consolas, monospace';
    ctx.direction = 'ltr';
    // Monospace and the full eight saved cells include the emblem gap and any leading space.
    const baseline = id === '8ea35a86' ? 77 : 65;
    ctx.strokeText(text, 96, baseline, 168);
    ctx.fillText(text, 96, baseline, 168);
  }
  function prepare(box, id, lib) {
    const img = box.querySelector('img');
    box.lib = lib;
    if (!box.ctx) {
      box.ctx = surface();
      box.append(box.ctx.canvas);
    }
    box.bg = null;
    const mask = () => {
      if (!box.bg && box.isConnected && box.lib === lib) {
        box.bg = blank(img, id);
        paint(box);
      }
    };
    if (img.naturalWidth) mask();
    else { img.onload = mask; img.loading = 'eager'; }
    if (!lib) return;
    if (!lib.tiles.has(id)) {
      // Limit parallel decodes so the editor can keep serving other requests.
      const tile = lib.queue.shift().then(m => m.has(id) ? artwork(m.get(id)) : null).catch(() => null);
      lib.tiles.set(id, tile);
      lib.queue.push(tile.then(() => lib.index));
    }
    lib.tiles.get(id).then(bg => {
      if (bg && box.lib === lib && box.isConnected) { box.bg = bg; paint(box); }
    });
  }
  function render(root, text, mm) {
    // Canvas text inherits document styles. Finish all visibility changes
    // first so drawing doesn't flush the whole Garage once per design.
    const lib = library(mm), dirty = [];
    for (const box of root.querySelectorAll('[data-gb-art]')) {
      const id = box.dataset.gbArt;
      if (!supports(id)) continue;
      if (box.lib !== lib) prepare(box, id, lib);
      if (!text) { delete box.dataset.text; continue; }
      if (box.dataset.text === text) continue;
      box.dataset.text = text;
      dirty.push(box);
    }
    for (const box of dirty) paint(box);
  }
  return {supports, render};
})();

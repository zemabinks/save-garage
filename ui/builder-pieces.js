// Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
// The Map builder's shapes (an ES module without three.js, so node can run it): the rotation the game uses, and the
// ready pieces made of containers and barriers. builder.js offers them, builder-maps.js builds its maps from them.

export const RAD = Math.PI / 180;
export const r2 = v => Math.round(v * 100) / 100 + 0, r3 = v => Math.round(v * 1000) / 1000 + 0;
export const wrap = a => { const v = ((a + 180) % 360 + 360) % 360 - 180; return Math.abs(v) < 1e-9 ? 0 : v; };

// the game's rotation (round y, then x, then z), as rows
export function matrix([x, y, z]) {
  const cx = Math.cos(x * RAD), sx = Math.sin(x * RAD), cy = Math.cos(y * RAD), sy = Math.sin(y * RAD), cz = Math.cos(z * RAD), sz = Math.sin(z * RAD);
  return [[cz * cy - sz * sx * sy, -sz * cx, cz * sy + sz * sx * cy], [sz * cy + cz * sx * sy, cz * cx, sz * sy - cz * sx * cy], [-cx * sy, sx, cx * cy]];
}
export const moved = (p, r, v) => matrix(r).map((m, i) => p[i] + m[0] * v[0] + m[1] * v[1] + m[2] * v[2]);

// ------------------------------------------------------------------------------------------------- the ready pieces
// Each gives items round 0, 0 with the ground at 0, heading north. Container sizes in metres.
export const LONG = {k: 'container_long', w: 2.64, l: 12.2, h: 2.82}, SHORT = {k: 'container_short', w: 2.64, l: 6.86, h: 2.82};
// a container whose top's middle is at p, turned by r
export const topAt = (c, p, r) => ({k: c.k, p: moved(p, r, [0, 0, -c.h]), r, f: true});
// short containers lying across the track, their tops the inside of a circle of radius R, from angle a0 to a1
export function curve(R, a0, a1, y, z, shift) {
  const n = Math.max(1, Math.round((a1 - a0) * RAD * R / SHORT.w)), out = [];
  for (let i = 0; i < n; i++) {
    const a = a0 + (a1 - a0) * (i + 0.5) / n, s = Math.sin(a * RAD), c = Math.cos(a * RAD);
    out.push(topAt(SHORT, [shift * (n > 1 ? i / (n - 1) : 0), y + R * s, z + R - R * c], [0, wrap(-a), 90]));
  }
  return out;
}
export const PIECES = {
  ramp: {name: 'Ramp', note: 'Containers end to end, sloping up. It starts level with the ground.', fields: [['long', 'Containers long', 1, 4, 2], ['wide', 'Containers wide', 1, 4, 2], ['angle', 'Slope in degrees', 3, 45, 15]],
    make({long, wide, angle}) {
      const out = [], c = Math.cos(angle * RAD), s = Math.sin(angle * RAD);
      for (let i = 0; i < long; i++) for (let j = 0; j < wide; j++) {
        const d = (i + 0.5) * LONG.l;
        out.push(topAt(LONG, [(j - (wide - 1) / 2) * LONG.w, d * c, d * s + 0.03], [angle, 0, 0]));
      }
      return out;
    }},
  deck: {name: 'Deck', note: 'A flat platform of long containers. Raise it as high as you like.', fields: [['across', 'Containers across', 1, 10, 6], ['along', 'Containers along', 1, 5, 2], ['height', 'Height in metres', 3, 600, 20]],
    make({across, along, height}) {
      const out = [];
      for (let i = 0; i < along; i++) for (let j = 0; j < across; j++) out.push(topAt(LONG, [(j - (across - 1) / 2) * LONG.w, (i - (along - 1) / 2) * LONG.l, height], [0, 0, 0]));
      return out;
    }},
  loop: {name: 'Loop', note: 'Drive in on the left side at speed and keep slightly right. A radius of 8 m needs about 75 km/h, 12 m about 90 km/h.', fields: [['radius', 'Radius in metres', 6, 14, 8]],
    make: ({radius}) => curve(radius, -360 / (2 * Math.PI * radius / SHORT.w) / 2, 360 - 360 / (2 * Math.PI * radius / SHORT.w) / 2, 0, 0.04, 9)},
  quarter: {name: 'Quarter pipe', note: 'Curves up from the ground to a wall. Good for wall rides.', fields: [['radius', 'Radius in metres', 6, 20, 10], ['wide', 'Containers wide', 1, 3, 1]],
    make({radius, wide}) {
      const out = [];
      for (let j = 0; j < wide; j++) for (const it of curve(radius, 0, 85, 0, 0.04, 0)) out.push({...it, p: [it.p[0] + (j - (wide - 1) / 2) * SHORT.l, it.p[1], it.p[2]]});
      return out;
    }},
  wall: {name: 'Container wall', note: 'Containers side by side and stacked.', fields: [['along', 'Containers along', 1, 8, 3], ['high', 'Containers high', 1, 6, 2]],
    make({along, high}) {
      const out = [], ks = ['container_long', 'container_long_c', 'container_long_d'];
      for (let i = 0; i < high; i++) for (let j = 0; j < along; j++) out.push({k: ks[(i + j) % 3], p: [(j - (along - 1) / 2) * LONG.l, 0, i * LONG.h], r: [0, 0, 90], f: true});
      return out;
    }},
  gate: {name: 'Start line', note: 'An inflatable arch with a row of barriers on each side.', fields: [['barriers', 'Barriers on each side', 0, 10, 4]],
    make({barriers}) {
      const out = [{k: 'race_arch', p: [0, 0, 0], r: [0, 0, 0], f: true}];
      for (let i = 0; i < barriers; i++) for (const x of [-9.5, 9.5]) out.push({k: 'barrier', p: [x, 3 + i * 4.2, 0], r: [0, 0, 90], f: true});
      return out;
    }},
};

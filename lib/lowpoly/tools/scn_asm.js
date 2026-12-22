/* The scenery assembler in JavaScript: the contract in the docstring of lowpoly/scenery.py (the section numbers below are its), for a page
   and for node: tests/test_scn_view.py holds it to the Python. Random numbers and vector maths are fx_sim.js's. No drawing in here, and
   nothing builds a shape: it reads a PIECE, the sidecar of lp scn export plus .meshes {node name: {P, N, UV, T}}. A change of meaning goes
   into scenery.py first.

     const inst = ScnAsm.assemble(piece, seed, {lod: 0})      .base .placements .sockets .pose .tint .light
     ScnAsm.merge(piece, inst, hidden)       {P, N, UV, C, T} unposed; hidden: a Set of part ids and 'base', left out AFTER every draw, with what hangs on them
     ScnAsm.matrix(inst, turn, at)           column-major 4 x 4 (contract 5)
     ScnAsm.spots(n, gap, seed)              where scn_render.grove puts its copies: [{at, seed, variant}] */
(function (root) {
'use strict';
const F = root.FxSim || require('./fx_sim.js'), { add, sub, mul, dot, cross, norm, lerp, qrot, qmul, hash32, rnd, curve, TAU } = F;
const CH = { BASE: 0, SCALE: 1, WIDTH: 2, YAW: 3, LEAN_IF: 4, LEAN: 5, LEAN_AZ: 6, TINT_V: 7, TINT_H: 8, LIGHT: 9, PHASE: 10,
  FILL: 20, RANK: 21, PICK: 22, SIZE: 23, PITCH: 24, SWING: 25, ROLL: 26, MIRROR: 27, SHIFT_X: 28, SHIFT_Z: 29, CHILD: 30 };
const BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], UP = [0, 1, 0], RAD = Math.PI / 180;
const range = (r, x) => Array.isArray(r) ? r[0] + (r[1] - r[0]) * x : r;
const axisQ = (a, deg) => { const h = deg * RAD / 2, s = Math.sin(h); return [a[0] * s, a[1] * s, a[2] * s, Math.cos(h)]; };

// level and flat: q turned the shortest way until its axis has gone that share of the way to straight up
function raised(q, axis, share) {
  if (!share) return q;
  const d = qrot(q, axis), l = Math.hypot(d[0], d[2]); return qmul(axisQ(l > 1e-6 ? [-d[2] / l, 0, d[0] / l] : [1, 0, 0], share * Math.acos(Math.max(-1, Math.min(1, d[1]))) / RAD), q);
}

function stream(name) { let h = 2166136261; for (const b of new TextEncoder().encode(name)) h = Math.imul(h ^ b, 16777619); return h >>> 0; }
function weighted(x, W) {
  x *= W.reduce((a, b) => a + b, 0); let run = 0;
  for (let j = 0; j < W.length; j++) { run += W[j]; if (x < run) return j; }
  return W.length - 1;
}

// ---- 2 and 3: what the seed chooses and where it goes
function assemble(piece, seed, o) {
  seed >>>= 0; const lod = o && o.lod || 0, r = ch => rnd(seed, 0, 0, ch), I = piece.instance, base = piece.bases[weighted(r(CH.BASE), piece.bases.map(b => b.weight))];
  const k = 1 - I.tint_value * r(CH.TINT_V), w = I.tint_warm * (2 * r(CH.TINT_H) - 1), light = 360 * r(CH.LIGHT);
  const pose = { scale: range(I.scale, r(CH.SCALE)), width: range(I.width, r(CH.WIDTH)), yaw_deg: I.yaw === 'free' ? 360 * r(CH.YAW) : I.yaw,
    lean_deg: r(CH.LEAN_IF) < I.lean_share ? range(I.lean_deg, r(CH.LEAN)) : 0, lean_az_deg: 360 * r(CH.LEAN_AZ), phase: r(CH.PHASE) };
  const inst = { seed, lod, base, light, pose, tint: [k * (1 + w), k, k * (1 - w)].map(x => x / (1 + Math.abs(w))), placements: [], sockets: [] }, used = new Map();

  function group(G, S, setno, parent) {
    if (!S.length) return [];
    const lay = G.stream, d = (ch, i) => rnd(seed, lay, i, ch), N = S.length, ids = S.map((_, n) => parent ? hash32(parent.i, parent.stream, n, CH.CHILD) : n), out = [];
    const n = Math.min(N, Math.max(G.min, Math.floor(range(G.fill, d(CH.FILL, setno)) * N + 0.5))), rank = ids.map(i => d(CH.RANK, i));
    for (const j of ids.map((_, x) => x).sort((a, b) => rank[a] - rank[b] || a - b).slice(0, n).sort((a, b) => a - b)) {
      const { pos, q, scale, s, mark } = S[j], i = ids[j], pool = [];
      G.pool.forEach((e, x) => { if ((e.max == null || (used.get(lay + ':' + x) || 0) < e.max) && (!e.t || (e.t[0] <= s.t && s.t <= e.t[1]))) pool.push(x); });
      if (!pool.length) continue;
      const x = pool[weighted(d(CH.PICK, i), pool.map(y => G.pool[y].weight))]; used.set(lay + ':' + x, (used.get(lay + ':' + x) || 0) + 1);
      const g = qrot(q, UP), side = Math.abs(g[0]) < 0.05 && Math.abs(g[2]) < 0.05 ? 1 : 1 + G.light_bias * Math.cos(Math.atan2(g[2], g[0]) - light * RAD);
      const size = range(G.size, d(CH.SIZE, i)) * curve(G.by_height, s.t) * scale * side, shift = s.ground ? [range(G.shift_m, d(CH.SHIFT_X, i)), 0, range(G.shift_m, d(CH.SHIFT_Z, i))] : [0, 0, 0];
      const q0 = raised(raised(q, UP, G.level || 0), [0, 0, 1], G.flat || 0), Q = qmul(qmul(qmul(q0, axisQ([0, 0, 1], range(G.swing_deg, d(CH.SWING, i)))), axisQ([1, 0, 0], range(G.pitch_deg, d(CH.PITCH, i)))), axisQ(UP, range(G.roll_deg, d(CH.ROLL, i)) + G.roll_step_deg * j));
      mark.filled = true;
      out.push({ group: G.name, stream: lay, i, k: j, part: G.pool[x].part, pos: add(pos, qrot(q, shift)), q: Q, scale: size, mirror: d(CH.MIRROR, i) < G.mirror, parent, socket: s.name, drop: G.lod_drop });
    }
    inst.placements.push(...out); return out;
  }
  const held = (o, g, p) => o.sockets.filter(s => s.group === g).map(s => {      // a socket where its parent stands
    let pos = s.pos, q = s.q, scale = s.scale;
    if (p) { if (p.mirror) { pos = [-pos[0], pos[1], pos[2]]; q = [q[0], -q[1], -q[2], q[3]]; } pos = add(p.pos, qrot(p.q, mul(pos, p.scale))); q = qmul(p.q, q); scale *= p.scale; }
    const mark = { name: s.name, group: g, t: s.t, pos, q, parent: p, filled: false }; inst.sockets.push(mark); return { pos, q, scale, s, mark };
  });
  const parts = new Map(piece.parts.map(p => [p.id, p])); let todo = [];
  for (const G of piece.groups) todo.push(...group(G, held(base, G.name, null), 0, null));
  while (todo.length) {
    const next = []; for (const p of todo) for (const G of piece.groups) { const S = held(parts.get(p.part), G.name, p); if (S.length) next.push(...group(G, S, hash32(p.i, p.stream, 65535, CH.CHILD), p)); }
    todo = next;
  }
  if (lod && lod < 3) inst.placements = inst.placements.filter(p => { for (let a = p; a; a = a.parent) if (a.drop >= 3 - lod) return false; return true; });
  return inst;
}

// ---- 4: one mesh
function merge(piece, inst, hidden) {
  const P = [], N = [], UV = [], T = [], hide = hidden || new Set(), none = { P: [], N: [], UV: [], T: [] }, mesh = o => piece.meshes[o.node] || none, parts = new Map(piece.parts.map(p => [p.id, p]));
  const face = (a, b, c) => dot(cross(sub(P[b], P[a]), sub(P[c], P[a])), add(add(N[a], N[b]), N[c]));
  if (!hide.has('base')) { const m = mesh(inst.base); P.push(...m.P); N.push(...m.N); UV.push(...m.UV); T.push(...m.T); }
  for (const p of inst.placements) {
    let off = false; for (let a = p; a; a = a.parent) off = off || hide.has(a.part); if (off) continue;
    const b = parts.get(p.part), m = mesh(b), f = p.mirror ? -1 : 1, o = P.length;
    m.P.forEach((v, n) => {
      P.push(add(p.pos, qrot(p.q, [v[0] * p.scale * f, v[1] * p.scale, v[2] * p.scale]))); const q = qrot(p.q, [m.N[n][0] * f, m.N[n][1], m.N[n][2]]);
      N.push(b.up && n >= b.cut_v ? norm(lerp(q, UP, b.up), UP) : q); UV.push(m.UV[n]);
    });
    m.T.forEach((t, n) => { let [x, y, z] = t.map(i => i + o); if (p.mirror) [y, z] = [z, y]; if (n >= b.cut_t && face(x, y, z) < 0) [y, z] = [z, y]; T.push([x, y, z]); });
  }
  const gs = piece.ground_shade, C = gs || inst.tint.some(x => Math.abs(x - 1) > 1e-9) ? P.map(v => mul(inst.tint, gs ? 1 - gs[0] * (1 - Math.min(1, Math.max(0, v[1]) / gs[1])) : 1)) : null;
  return { P, N, UV, C, T };
}

// ---- 5: the pose
function matrix(inst, turn, at) {
  const o = inst.pose, a = o.lean_az_deg * RAD, q = qmul(axisQ([Math.sin(a), 0, -Math.cos(a)], o.lean_deg), axisQ(UP, o.yaw_deg + (turn || 0))), w = o.scale * o.width, p = at || [0, 0, 0];
  return [...qrot(q, [w, 0, 0]), 0, ...qrot(q, [0, o.scale, 0]), 0, ...qrot(q, [0, 0, w]), 0, p[0], p[1] - inst.base.foot_m * w * Math.sin(o.lean_deg * RAD), p[2], 1];
}

// ---- scn_render.spots and grove's draws: darts, each the farthest of six throws; every copy one of the baked variants under a pose of its own
function spots(n, gap, seed, variants) {
  const pts = [], R = gap * Math.sqrt(n) * 0.62; let i = 0;
  while (pts.length < n) {
    let best = null, far = 0;
    for (let k = 0; k < 6; k++) {
      const a = TAU * rnd(seed, 77, i, 0), r = R * Math.sqrt(rnd(seed, 77, i, 1)); i++;
      const p = [r * Math.cos(a), 0, r * Math.sin(a)], d = Math.min(gap, ...pts.map(q => Math.hypot(p[0] - q[0], p[2] - q[2]))); if (!best || d > far) { best = p; far = d; }
    }
    pts.push(best);
  }
  return pts.map((at, k) => ({ at, seed: hash32(seed, 78, k, 2), variant: Math.floor(rnd(seed, 78, k, 1) * Math.max(1, variants || 1)) }));
}

root.ScnAsm = { CH, BAYER, stream, weighted, assemble, merge, matrix, spots };
if (typeof module !== 'undefined' && module.exports) module.exports = root.ScnAsm;
})(typeof globalThis !== 'undefined' ? globalThis : this);

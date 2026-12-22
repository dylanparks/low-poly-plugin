/* The effects simulation in JavaScript: a line-by-line port of lowpoly/fx.py, whose docstring is the contract (the section numbers
   below are its). It reads RESOLVED descriptors (lp fx export, or what lp fx view embeds) and has no drawing in it, so a page and node
   run the same file: tests/test_fx_view.py holds it to the Python. Keep the two in step: a change of meaning goes into fx.py first.

     const sim = new FxSim.Sim(effect, {seed: 0, sockets: (name, t) => [pos, quat], detail: 1, stop: Infinity, meshes})
     sim.state(t) -> draw items in draw order    sim.live(t) -> {layer id: count}    sim.end()    sim.cues() */
(function (root) {
'use strict';
const TAU = 2 * Math.PI, INF = Infinity, QID = [0, 0, 0, 1];
const CH = { BIRTH: 0, LIFE: 1, SIZE: 2, ALPHA: 3, ANGLE: 4, SPIN: 5, A: 6, B: 7, C: 8, D: 9, E: 10, F: 11, G: 12, H: 13, I: 14, OUT: 15, ALONG: 16, SWIRL: 17,
  RANDOM: 18, ORBIT: 19, GRAVITY: 20, DRAG: 21, FRAME: 22, TINT: 23, SPIN_A: 24, SPIN_B: 25, WANDER: 26, FORCE: 32, REPEAT: 40, DELAY: 41, FLICKER: 42, HUE: 43, TEX: 44, PARENT: 45, LEAN: 46, JIT: 47 };

// ---- 1 random numbers
function mix(h) {
  h ^= h >>> 16; h = Math.imul(h, 0x85EBCA6B); h ^= h >>> 13; h = Math.imul(h, 0xC2B2AE35);
  return (h ^ (h >>> 16)) >>> 0;
}
function hash32(seed, layer, i, channel) {
  let h = mix((seed ^ 0x9E3779B9) >>> 0);
  h = mix(h ^ Math.imul(layer + 1, 0x9E3779B1)); h = mix(h ^ Math.imul(i + 1, 0x9E3779B1));
  return mix(h ^ Math.imul(channel + 1, 0x9E3779B1));
}
const rnd = (seed, layer, i, channel) => (hash32(seed, layer, i, channel) >>> 8) / 16777216;

// ---- maths
const add = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]], sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], mul = (a, s) => [a[0] * s, a[1] * s, a[2] * s];
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], len = a => Math.sqrt(dot(a, a));
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const lerp = (a, b, s) => [a[0] + (b[0] - a[0]) * s, a[1] + (b[1] - a[1]) * s, a[2] + (b[2] - a[2]) * s];
function norm(a, other) { const l = len(a); return l > 1e-9 ? [a[0] / l, a[1] / l, a[2] / l] : other || [0, 1, 0]; }
function qrot(q, v) { const t = mul(cross(q, v), 2); return add(add(v, mul(t, q[3])), cross(q, t)); }
const qmul = (a, b) => [a[3] * b[0] + a[0] * b[3] + a[1] * b[2] - a[2] * b[1], a[3] * b[1] - a[0] * b[2] + a[1] * b[3] + a[2] * b[0],
  a[3] * b[2] + a[0] * b[1] - a[1] * b[0] + a[2] * b[3], a[3] * b[3] - a[0] * b[0] - a[1] * b[1] - a[2] * b[2]];
const qconj = q => [-q[0], -q[1], -q[2], q[3]];
function turn(v, axis, a) { const c = Math.cos(a), s = Math.sin(a); return add(add(mul(v, c), mul(cross(axis, v), s)), mul(axis, dot(axis, v) * (1 - c))); }
function basis(d) { const r = Math.abs(d[1]) > 0.999 ? [0, 0, 1] : [0, 1, 0], e1 = norm(cross(d, r)); return [e1, d, cross(e1, d)]; }
function lookQ(d) {
  d = norm(d, [0, 0, 1]); const yaw = Math.atan2(d[0], d[2]), pitch = -Math.asin(Math.max(-1, Math.min(1, d[1])));
  return qmul([0, Math.sin(yaw / 2), 0, Math.cos(yaw / 2)], [Math.sin(pitch / 2), 0, 0, Math.cos(pitch / 2)]);
}
function ball(p, q) { const y = 2 * p - 1, r = Math.sqrt(Math.max(0, 1 - y * y)), f = TAU * q; return [r * Math.cos(f), y, r * Math.sin(f)]; }

// ---- 2 ranges and curves
function curve(c, u) {
  if (!Array.isArray(c) || !Array.isArray(c[0])) return c;
  if (u < c[0][0]) return c[0][1];
  for (let i = c.length - 1; i >= 0; i--) if (u >= c[i][0]) {
    if (i === c.length - 1) return c[i][1];
    const u0 = c[i][0], a = c[i][1], b = c[i + 1][1], s = (u - u0) / (c[i + 1][0] - u0);
    return Array.isArray(a) ? a.map((x, k) => x + (b[k] - x) * s) : a + (b - a) * s;
  }
}
const span = r => Array.isArray(r) ? r : [r, r], pick = (r, x) => Array.isArray(r) ? r[0] + (r[1] - r[0]) * x : r;
const num = (x, d) => x === null || x === undefined ? d : x;

// ---- the stand-in figure (fx.StandRig): sockets of a person 1.8 m tall at the origin, facing +Z
class StandRig {
  constructor(o) {
    o = o || {}; this.target = o.target || [0, 1.1, 5]; const [x, y, z] = this.target; this.more = { target_2: o.target_2 || [x + 2.4, y, z + 0.8], target_3: o.target_3 || [x - 0.4, y, z + 2.8] };
    this.swing = o.swing || null; this.move = o.move || [0, 0, 0]; this.at = o.at; this.reach = o.reach;
  }
  get(name, t) {
    t = Math.max(0, t);
    if (name === 'target') return [this.target, QID];
    if (name === 'target_ground') return [[this.target[0], 0, this.target[2]], QID];
    if (this.more[name]) return [this.more[name], QID];
    if (this.more[name.slice(0, 8)]) { const p = this.more[name.slice(0, 8)]; return [[p[0], 0, p[2]], QID]; }
    const off = mul(this.move, t);
    if (name.startsWith('weapon') || (name === 'hand_r' && this.swing)) {
      let d, hand;
      if (this.swing) {
        const [a, b] = this.swing; let s = Math.max(0, Math.min(1, (t - a) / Math.max(1e-6, b - a))); s = s * s * (3 - 2 * s);
        const yaw = (-120 + 190 * s) * Math.PI / 180, pit = (45 - 65 * s) * Math.PI / 180;
        d = [Math.sin(yaw) * Math.cos(pit), Math.sin(pit), Math.cos(yaw) * Math.cos(pit)]; hand = add([-0.12, 1.3, 0], mul(d, 0.5));
      } else { hand = this.at.hand_r; d = norm([-0.15, 0.55, 0.8]); }
      const k = name === 'weapon_base' ? 0.08 : name === 'weapon_tip' ? 1 : name === 'hand_r' ? 0 : 0.08 + 0.92 * (parseInt(name.slice(9), 10) - 1) / 7;
      return [add(off, add(hand, mul(d, k * this.reach))), lookQ(d)];
    }
    if (!this.at[name]) throw new Error('the stand-in figure has no socket "' + name + '"');
    return [add(off, this.at[name]), QID];
  }
}

// ---- 9 one span of flight under a constant push and drag
function step(p, v, A, k, s) {
  if (k <= 1e-9) return [[p[0] + v[0] * s + A[0] * s * s / 2, p[1] + v[1] * s + A[1] * s * s / 2, p[2] + v[2] * s + A[2] * s * s / 2], [v[0] + A[0] * s, v[1] + A[1] * s, v[2] + A[2] * s]];
  const e = Math.exp(-k * s), g = (1 - e) / k, w = [A[0] / k, A[1] / k, A[2] / k];
  return [[0, 1, 2].map(i => p[i] + w[i] * s + (v[i] - w[i]) * g), [0, 1, 2].map(i => w[i] + (v[i] - w[i]) * e)];
}

// ---- 3, 6, 7, 8 one layer
const em0 = d => d.emit.from;
class Layer {
  constructor(sim, i, d) {
    this.sim = sim; this.i = i; this.d = d; this.cache = new Map(); this.kin = new Map(); this.up = em0(d) ? sim.layers.find(l => l.d.id === em0(d)) : null;
    const st = sim.stages[d.stage], em = d.emit;
    this.stageEnd = st[1]; this.start = st[0] + d.start_s; this.on = isFinite(st[0]) && sim.detail >= d.detail_min;
    if (sim.loop && d.desync && sim.e.desync.first_delay) this.start += pick(sim.e.desync.first_delay, rnd(sim.seed, i, 0, CH.DELAY));
    this.hold = d.life_s === 'hold'; this.lmax = this.hold ? INF : span(d.life_s)[1]; this.cut = INF;
    if (em.burst !== null) { this.N = em.burst; this.gap = em.stagger_s; }
    else {
      let T = em.for_s;
      if (T === null) { T = Math.max(0, this.stageEnd - this.start); this.cut = this.stageEnd; }
      this.N = T === INF ? INF : Math.ceil(em.rate * T - 1e-6); this.gap = 1 / em.rate;
    }
    this.jit = em.jitter; this.P = this.W = 0; this.count = 1;
    if (d.repeat) { const [a, b] = span(d.repeat.every); this.P = (a + b) / 2; this.W = (b - a) / 2; this.count = d.repeat.count || INF; this.cut = Math.min(this.cut, this.stageEnd); }
    if (st[2] !== 'stop' && sim.stop < INF) this.cut = Math.min(this.cut, sim.stop);
    this.tail = d.primitive === 'ribbon' ? d.ribbon.trail_s : 0;
    const cuts = [0];
    for (const w of d.forces.map(f => f.window).concat([d.drag && d.drag.window])) if (w) cuts.push(...w.map(x => Math.max(0, x)));
    this.cuts = [...new Set(cuts)].sort((a, b) => a - b);
  }
  r(n, ch) { return rnd(this.sim.seed, this.i, n, ch); }
  window(c) { return this.start + c * this.P + (c && this.W ? (this.r(c, CH.REPEAT) - 0.5) * this.W : 0); }
  born(c, j) {
    const n = this.N === INF ? j : c * this.N + j;
    return [n, this.window(c) + (j + (this.jit && this.gap ? this.jit * this.r(n, CH.BIRTH) : 0)) * this.gap];
  }
  life(n) { return pick(this.d.life_s, this.r(n, CH.LIFE)); }
  death(n, b) { return this.hold ? this.stageEnd + this.d.fade_s[1] : b + this.life(n); }
  alive(t) {
    if (!this.on || t < this.start || this.N === 0) return [];
    const L = this.lmax + this.tail, out = [], width = this.N === INF ? 0 : this.N * this.gap;
    const c1 = this.P === 0 ? 0 : Math.min(this.count - 1, Math.floor((t - this.start + this.W) / this.P) + 1);
    const c0 = this.P === 0 || L === INF ? 0 : Math.max(0, Math.floor((t - this.start - L - width - this.W) / this.P));
    for (let c = c0; c <= c1; c++) {
      const w = this.window(c);
      if (w > t || (this.P && w >= Math.min(this.stageEnd, this.cut))) continue;
      let j0 = 0, j1 = this.N - 1;
      if (this.gap > 0) {
        if (L < INF) j0 = Math.max(0, Math.floor((t - w - L) / this.gap) - 1);
        j1 = Math.min(j1, Math.floor((t - w) / this.gap) + 1);
      }
      for (let j = j0; j <= j1; j++) {
        const [n, b] = this.born(c, j);
        if (b <= t && b < this.cut && t < this.death(n, b) + this.tail && (!this.up || this.parent(n, b))) out.push([n, j, b]);
      }
    }
    return out;
  }
  parent(n, b) {                                 // 3, emit.from: [position, velocity] of the instance it is born on, or null
    if (this.kin.has(n)) return this.kin.get(n);
    if (this.kin.size > 20000) this.kin.clear();
    const P = this.up, near = P.alive(b).filter(([m, , pb]) => b < P.death(m, pb)); let got = null;
    if (near.length) { const [m, j, pb] = near[Math.trunc(near.length * this.r(n, CH.PARENT))], [pos, vel, , dead] = P.place(P.record(m, j, pb), pb, b); if (!dead) got = [pos, vel]; }
    this.kin.set(n, got);
    return got;
  }
  last() {
    if (!this.on || this.start >= this.cut) return 0;
    if (this.hold) return this.stageEnd + this.d.fade_s[1] + this.tail;
    let end = this.start;
    if (this.P) {
      end = Math.min(this.stageEnd, this.cut, this.start + (this.count - 1) * this.P + this.W / 2);
      if (this.count === INF && end === INF) return INF;
    }
    return Math.min(this.cut, end + (this.N === 0 ? 0 : this.N === INF ? INF : (this.N - 1 + this.jit) * this.gap)) + this.lmax + this.tail;
  }

  record(n, j, b) {                              // an instance's fixed draws
    let r = this.cache.get(n);
    if (r) return r;
    if (this.cache.size > 20000) this.cache.clear();
    const d = this.d, S = this.sim, R = ch => rnd(S.seed, this.i, n, ch), [sock, q] = this.up ? [this.parent(n, b)[0], QID] : S.socket(d.socket, b), rot = d.follow.rot ? q : QID;
    const axis = d.aim ? norm(sub(S.socket(d.aim, b)[0], sock)) : norm(qrot(rot, d.axis)), E = basis(axis);
    const W = p => add(add(mul(E[0], p[0]), mul(E[1], p[1])), mul(E[2], p[2]));
    const sh = d.shape, k = sh.kind, [r0, r1] = span(sh.r), [h0, h1] = span(sh.h), K = sh.steps || (this.N !== INF ? this.N : 1);
    let sLine = 0, world = null, o, p = [0, 0, 0];
    if (k === 'ring' || k === 'disc' || k === 'cylinder') {
      const f = sh.phase + TAU * (sh.even ? j / K : R(CH.A)); o = [Math.cos(f), 0, Math.sin(f)];
      const rad = Math.sqrt(r0 * r0 + (r1 * r1 - r0 * r0) * R(CH.B)); p = [o[0] * rad, h0 + (h1 - h0) * R(CH.C), o[2] * rad];
    } else if (k === 'spiral') {
      const s = (j / K) % 1, f = sh.phase + TAU * (sh.turns * s + (j % sh.arms) / sh.arms); o = [Math.cos(f), 0, Math.sin(f)];
      const rad = r0 + (r1 - r0) * s; p = [o[0] * rad, h0 + (h1 - h0) * s, o[2] * rad];
    } else if (k === 'sphere') {
      o = ball(R(CH.A), R(CH.B)); if (sh.upper) o = [o[0], Math.abs(o[1]), o[2]];
      p = mul(o, Math.pow(r0 ** 3 + (r1 ** 3 - r0 ** 3) * R(CH.C), 1 / 3));
    } else if (k === 'line') {
      sLine = sh.even ? (j + 0.5) / K % 1 : R(CH.A); o = ball(R(CH.B), R(CH.C)); p = mul(o, r1 * Math.pow(R(CH.D), 1 / 3));
    } else if (k === 'box') {
      o = ball(R(CH.D), R(CH.E)); world = [(R(CH.A) - 0.5) * sh.size[0], (R(CH.B) - 0.5) * sh.size[1], (R(CH.C) - 0.5) * sh.size[2]];
    } else o = ball(R(CH.A), R(CH.B));
    if (sh.jitter_m) p = add(p, mul(ball(R(CH.JIT), R(CH.JIT + 1)), sh.jitter_m * Math.pow(R(CH.JIT + 2), 1 / 3)));
    const v = d.velocity, g = v.cone_deg * Math.PI / 180; let cone = [0, 1, 0];
    if (g > 0) { const cq = 1 - R(CH.H) * (1 - Math.cos(g)), sq = Math.sqrt(Math.max(0, 1 - cq * cq)), f = TAU * R(CH.I); cone = [sq * Math.cos(f), cq, sq * Math.sin(f)]; }
    const hl = Math.hypot(o[0], o[2]), tan = hl > 1e-9 ? [-o[2] / hl, 0, o[0] / hl] : [0, 0, 0];
    let v0 = add(mul(o, pick(v.out, R(CH.OUT))), add(mul(cone, pick(v.along, R(CH.ALONG))), mul(tan, pick(v.swirl, R(CH.SWIRL)))));
    if (v.random !== 0) v0 = add(v0, mul(ball(R(CH.F), R(CH.G)), pick(v.random, R(CH.RANDOM))));
    v0 = W(v0);
    if (d.inherit && this.up) v0 = add(v0, mul(this.parent(n, b)[1], d.inherit));
    else if (d.inherit) v0 = add(v0, mul(sub(sock, S.socket(d.socket, b - 1 / 120)[0]), 120 * d.inherit));
    const out = W(o), p0 = add(qrot(rot, d.offset_m), world || W(p)), acc = [[0, INF, [0, pick(d.gravity_ms2, R(CH.GRAVITY)), 0]]];
    d.forces.forEach((f, fi) => { const m = f.vary ? 2 * R(CH.FORCE + fi) - 1 : 1, w = f.window || [0, INF]; acc.push([w[0], w[1], f.acc ? mul(f.acc, m) : mul(out, f.out * m)]); });
    const w = (d.drag && d.drag.window) || [0, INF];
    r = { p0, v0, acc, drag: [w[0], w[1], d.drag ? pick(d.drag.k, R(CH.DRAG)) : 0], axis, anchor: k === 'line' ? lerp(sock, S.socket(sh.to, b)[0], sLine) : sock, q, s: sLine,
      life: this.hold ? INF : this.life(n), size: pick(d.size_m, R(CH.SIZE)), alpha: pick(d.alpha, R(CH.ALPHA)), angle: pick(d.angle, R(CH.ANGLE)), spin: pick(d.spin_rads, R(CH.SPIN)),
      orbit: pick(d.orbit_rads, R(CH.ORBIT)), tint: d.intensity * (1 - d.colour_jitter * R(CH.TINT)), wander: d.wander ? [0, 1, 2].map(a => this.r(d.wander.shared ? 0 : n, CH.WANDER + a)) : null,
      hue: d.colour_2 ? R(CH.HUE) : 0, tex: d.textures.length ? d.textures[Math.trunc(d.textures.length * R(CH.TEX))] : d.texture };
    if (d.primitive === 'mesh' && d.lean_deg !== 0) {
      const side = sub(out, mul(axis, dot(out, axis))), a = pick(d.lean_deg, R(CH.LEAN)) * Math.PI / 180;
      r.lean = norm(add(mul(axis, Math.cos(a)), mul(norm(side, [0, 0, 0]), Math.sin(a))));
    }
    if (d.primitive === 'mesh') r.spinAxis = ball(R(CH.SPIN_A), R(CH.SPIN_B));
    if (d.flipbook) r.frame = d.flipbook.random_start ? Math.trunc(d.flipbook.frames * R(CH.FRAME)) : 0;
    this.cache.set(n, r);
    return r;
  }

  fly(r, age) {                                  // 9: [offset from the anchor, velocity, age at rest or null, dead]
    let p = r.p0, v = r.v0, hits = 0; const [k0, k1, k] = r.drag, fl = this.d.floor, y0 = fl ? fl.y - r.anchor[1] : 0;
    if (fl && p[1] < y0) p = [p[0], y0, p[2]];
    for (let ci = 0; ci < this.cuts.length; ci++) {
      const a = this.cuts[ci];
      if (a >= age) break;
      const b = ci + 1 < this.cuts.length ? Math.min(age, this.cuts[ci + 1]) : age; let A = [0, 0, 0];
      for (const [w0, w1, f] of r.acc) if (w0 <= a && a < w1) A = add(A, f);
      const kk = k0 <= a && a < k1 ? k : 0; let left = b - a;
      for (;;) {
        let [q, u] = step(p, v, A, kk, left);
        if (!fl || q[1] >= y0) { p = q; v = u; break; }
        let lo = 0, hi = left;
        if (v[1] > 0 && A[1] < 0) lo = Math.min(left, kk <= 1e-9 ? -v[1] / A[1] : Math.log(1 - v[1] * kk / A[1]) / kk);
        for (let i = 0; i < 24; i++) { const m = 0.5 * (lo + hi); if (step(p, v, A, kk, m)[0][1] < y0) hi = m; else lo = m; }
        [q, u] = step(p, v, A, kk, hi); q = [q[0], y0, q[2]]; hits++;
        if (fl.die) return [q, u, null, true];
        p = q; v = [u[0] * (1 - fl.friction), -u[1] * fl.bounce, u[2] * (1 - fl.friction)]; left -= hi;
        if (v[1] < 0.25 || hits >= 8) return [p, [0, 0, 0], b - left, false];
      }
    }
    return [p, v, null, false];
  }

  place(r, b, t) {                               // 10: [position, velocity, rest age, dead, axis now]
    const d = this.d, S = this.sim, age = Math.max(0, t - b), u = this.hold ? 0.5 : Math.min(1, age / r.life);
    let [p, v, rest, dead] = this.fly(r, age), axis = r.axis, anchor = r.anchor; const rc = curve(d.radius_curve, u);
    if (rc !== 1) p = mul(p, rc);
    if (r.orbit) { const a = r.orbit * age; p = turn(p, axis, a); v = add(turn(v, axis, a), mul(cross(axis, p), r.orbit)); }
    if (r.wander && d.wander.shared) { const w = d.wander; p = add(p, r.wander.map((g, a) => a === 1 ? 0 : w.amp_m * u * Math.sin(TAU * (w.hz * t + g)))); }
    else if (r.wander) { const w = d.wander; p = add(p, r.wander.map(g => w.amp_m * (Math.sin(TAU * (w.hz * age + g)) - Math.sin(TAU * g)))); }
    if (d.follow.pos) {
      const s = S.socket(d.socket, t); anchor = s[0];
      if (d.shape.kind === 'line') anchor = lerp(anchor, S.socket(d.shape.to, t)[0], r.s);
      if (d.follow.rot) {
        if (d.aim) axis = norm(sub(S.socket(d.aim, t)[0], anchor));
        else { const dq = qmul(s[1], qconj(r.q)); p = qrot(dq, p); v = qrot(dq, v); axis = qrot(dq, axis); }
      }
    }
    let pos = add(anchor, p);
    if (d.home) pos = lerp(pos, S.socket(d.home.to, t)[0], Math.pow(u, d.home.power));
    return [pos, v, rest, dead, axis];
  }

  item(n, j, b, t) {                             // 11: one draw item, or null
    const d = this.d, S = this.sim, r = this.record(n, j, b), prim = d.primitive, age = t - b, end = this.death(n, b), th = Math.min(t, end), head = th - b;
    const [pos, vel, rest, dead, axis] = this.place(r, b, th);
    if (dead) return null;
    const u = this.hold ? 0.5 : Math.min(1, head / r.life), [fi, fo] = d.fade_s; let al = r.alpha * curve(d.alpha_curve, u), size = r.size * curve(d.size_curve, u), col = curve(d.colour, u); const [gi, go] = d.scale_s;
    if (gi) size *= Math.min(1, head / gi);
    if (go) size *= Math.max(0, Math.min(1, (end - th) / go));
    if (d.colour_2) { const c2 = curve(d.colour_2, u); col = col.map((a, k) => a + (c2[k] - a) * r.hue); }
    if (fi) al *= Math.min(1, head / fi);
    if (fo) al *= Math.max(0, Math.min(1, (end - th) / fo));
    if (d.pulse) { const m = 1 - d.pulse.amount * (0.5 - 0.5 * Math.cos(TAU * head / d.pulse.period_s)); if (d.pulse.of !== 'size') al *= m; if (d.pulse.of !== 'alpha') size *= m; }
    if (d.flicker) { const x = Math.max(0, t) * d.flicker.hz, k = Math.trunc(x), f = x - k; al *= 1 - d.flicker.amount * (this.r(k, CH.FLICKER) * (1 - f) + this.r(k + 1, CH.FLICKER) * f); }
    const it = { layer: this.i, id: d.id, primitive: prim, n, age, u, pos, size, angle: r.angle + r.spin * (rest === null ? head : Math.min(head, rest)),
      colour: col.map(c => c * r.tint), alpha: Math.max(0, Math.min(1, al)), blend: d.blend, texture: r.tex, order: d.order, axis, velocity: vel };
    if (d.rim) it.rim = curve(d.rim, u).map(c => c * r.tint);
    if (d.uv_scroll[0] || d.uv_scroll[1]) it.uv_offset = [d.uv_scroll[0] * age, d.uv_scroll[1] * age];
    if (d.flipbook) { const fb = d.flipbook; it.frame = (fb.fps ? Math.trunc(age * fb.fps) + r.frame : Math.trunc(u * fb.frames)) % fb.frames; it.sheet = [fb.cols, fb.rows]; }
    if (prim === 'sprite') { it.height = size * d.aspect + (d.align === 'velocity' ? len(vel) * d.stretch_s : 0); it.align = d.align; }
    else if (prim === 'ring') { it.r_out = size / 2; it.r_in = size / 2 * curve(d.ring.inner, u); it.segments = d.ring.segments; }
    else if (prim === 'tube') { for (const k of ['r_bottom', 'r_top', 'bottom', 'top']) it[k] = curve(d.tube[k], u); it.segments = d.tube.segments; }
    else if (prim === 'mesh') { it.shape = d.mesh.shape; it.file = d.mesh.file; const s = d.spin_rads; it.spin_axis = Array.isArray(s) || s !== 0 ? r.spinAxis : [0, 1, 0]; if (r.lean && !d.follow.rot) it.axis = r.lean; }
    else if (prim === 'beam') { it.points = this.bolt(n, pos, b, t, age); it.repeat_m = d.beam.repeat_m; }
    else if (prim === 'ribbon') Object.assign(it, this.trail(r, b, t, th));
    if (prim === 'ring' || prim === 'tube' || prim === 'sphere') { it.uv_repeat = d.uv_repeat; it.uv_flip = d.uv_flip; }
    return it;
  }

  bolt(n, p, b, t, age) {                        // 14
    const d = this.d.beam, S = this.sim, q = S.socket(d.to, this.d.follow.pos ? t : b)[0], m = Math.max(2, 1 + Math.floor(len(sub(q, p)) * d.points_per_m + 0.5));
    const sd = (S.seed ^ mix(Math.trunc(age / d.rejitter_s) + 1)) >>> 0, out = [];
    for (let k = 0; k < m; k++) {
      let x = lerp(p, q, k / (m - 1));
      if (k > 0 && k < m - 1 && d.jitter_m) { const R = ch => rnd(sd, this.i, n * 256 + k, ch); x = add(x, mul(ball(R(CH.A), R(CH.B)), d.jitter_m * R(CH.C))); }
      out.push(x);
    }
    return out;
  }

  trail(r, b, t, th) {                           // 13
    const d = this.d.ribbon, S = this.sim, t0 = Math.max(b, t - d.trail_s), m = d.points, points = [], edge = [], shares = [];
    for (let k = 0; k < m; k++) {
      const x = th + (t0 - th) * k / (m - 1); points.push(this.place(r, b, x)[0]); shares.push(Math.min(1, (t - x) / d.trail_s));
      if (d.to) edge.push(S.socket(d.to, x)[0]);
    }
    const out = { points, widths: shares.map(s => curve(d.width_curve, s)), alphas: shares.map(s => curve(d.trail_alpha, s)), shares };
    if (edge.length) out.edge = edge;
    return out;
  }
}

// ---- 3, 4, 5 the effect
class Sim {
  constructor(e, o) {
    o = o || {}; this.e = e; this.seed = (o.seed || 0) >>> 0; this.detail = num(o.detail, 1); this.loop = e.loop === 'until_stopped';
    this.stop = this.loop ? num(o.stop, INF) : INF; this.rig = o.sockets; this.memo = new Map(); this.mstart = {}; this.travel = {}; this.stages = {};
    const T0 = -e.prewarm_s;
    for (const m in e.movers) this.mstart[m] = T0 + e.movers[m].start_s;
    for (const s of e.stages) {
      const aft = s.after, release = aft === 'stop' || (aft in this.stages && this.stages[aft][2] === 'stop');
      let a = (!aft ? T0 : aft === 'stop' ? this.stop : this.stages[aft][1]) + s.start_s, z;
      if (s.mover) { this.mstart[s.mover] = a < INF ? a : 0; this.memo.clear(); delete this.travel[s.mover]; z = a + this.travelS(s.mover); }
      else if (s.duration_s !== null) z = a + s.duration_s;
      else z = release ? a : this.loop ? INF : Math.max(a, T0 + e.duration_s);
      if (!release && this.stop < INF) { if (a >= this.stop) a = z = INF; else z = Math.min(z, this.stop); }
      this.stages[s.name] = [a, z, release ? 'stop' : ''];
    }
    this.layers = [];
    e.layers.forEach((d, i) => this.layers.push(new Layer(this, i, d)));      // a child layer finds its parent among the earlier ones
    this.sorted = this.layers.slice().sort((a, b) => a.d.order - b.d.order || a.i - b.i);
  }
  travelS(name) {
    if (!(name in this.travel)) {
      const m = this.e.movers[name], t0 = this.mstart[name];
      this.travel[name] = m.travel_s || Math.max(1e-3, len(sub(this.socket(m.to, t0)[0], this.socket(m.from, t0)[0])) / m.speed_ms);
    }
    return this.travel[name];
  }
  socket(name, t) {
    const m = this.e.movers[name];
    if (!m) return this.rig(name, t);
    const key = name + '@' + t; let got = this.memo.get(key);
    if (got) return got;
    if (m.orbit) {
      const dt = Math.max(0, t - this.mstart[name]), a = m.phase + m.rads * dt, c = this.socket(m.orbit, t)[0];
      got = [add(c, [m.r_m * Math.cos(a), m.h_m + m.rise_ms * dt, m.r_m * Math.sin(a)]), QID];
    } else {
      const t0 = this.mstart[name], s = Math.max(0, Math.min(1, (t - t0) / this.travelS(name))), A = this.socket(m.from, Math.min(t, t0))[0], B = this.socket(m.to, t)[0], D = sub(B, A);
      let p = add(lerp(A, B, Math.pow(s, m.ease)), [0, m.arc_m * 4 * s * (1 - s), 0]);
      if (m.wobble) { const E = basis(norm(D)), w = TAU * m.wobble.turns * s, r = m.wobble.r_m * Math.sin(Math.PI * s); p = add(p, add(mul(E[0], r * Math.cos(w)), mul(E[2], r * Math.sin(w)))); }
      got = [p, lookQ(D)];
    }
    if (this.memo.size > 20000) this.memo.clear();
    this.memo.set(key, got);
    return got;
  }
  /** every live instance at t, in draw order; skip: a Set of layer indexes left out (a layer born along one of them still finds it) */
  state(t, skip) {
    const out = [];
    for (const l of this.sorted) if (!skip || !skip.has(l.i)) for (const [n, j, b] of l.alive(t)) { const it = l.item(n, j, b, t); if (it) out.push(it); }
    return out;
  }
  live(t) { const out = {}; for (const l of this.layers) out[l.d.id] = l.alive(t).length; return out; }
  end() { return Math.max(0, ...this.layers.map(l => l.last())); }
  cues() {
    const at = (s, k) => this.stages[s.stage || this.e.stages[0].name][0] + (s[k] || 0);
    return this.e.shake.map(s => Object.assign({}, s, { type: 'shake', t: at(s, 'start_s') })).concat(this.e.events.map(s => Object.assign({}, s, { type: 'event', t: at(s, 'at_s') }))).sort((a, b) => a.t - b.t);
  }
}

root.FxSim = { Sim, StandRig, CH, mix, hash32, rnd, curve, basis, turn, qrot, qmul, add, sub, mul, dot, cross, len, lerp, norm, TAU };
if (typeof module !== 'undefined' && module.exports) module.exports = root.FxSim;
})(typeof globalThis !== 'undefined' ? globalThis : this);

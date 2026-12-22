"""The assembly contract written a second time, from its text alone (sections 1 to 5 of lowpoly/scenery.py's docstring), as an engine would: it reads only an
export folder (sidecar, trunk and parts files) and shares no code with the assembler. test_scenery.py holds it to golden.json."""
import json, math, os

M = 0xffffffff
CH = dict(BASE=0, SCALE=1, WIDTH=2, YAW=3, LEAN_IF=4, LEAN=5, LEAN_AZ=6, TINT_V=7, TINT_H=8, LIGHT=9, PHASE=10, FILL=20, RANK=21, PICK=22, SIZE=23, PITCH=24, SWING=25, ROLL=26, MIRROR=27, SHIFT_X=28, SHIFT_Z=29, CHILD=30)


def rng(v, x): return v if isinstance(v, (int, float)) else v[0] + (v[1] - v[0]) * x
def mul(a, b): return (a[3] * b[0] + a[0] * b[3] + a[1] * b[2] - a[2] * b[1], a[3] * b[1] - a[0] * b[2] + a[1] * b[3] + a[2] * b[0], a[3] * b[2] + a[0] * b[1] - a[1] * b[0] + a[2] * b[3], a[3] * b[3] - a[0] * b[0] - a[1] * b[1] - a[2] * b[2])
def rot(q, v): r = mul(mul(q, (v[0], v[1], v[2], 0)), (-q[0], -q[1], -q[2], q[3])); return r[:3]
def ax(x, y, z, deg): h = math.radians(deg) / 2; return (x * math.sin(h), y * math.sin(h), z * math.sin(h), math.cos(h))
def unit(v): l = math.sqrt(sum(c * c for c in v)); return tuple(c / l for c in v)


def curve(c, u):
    if isinstance(c, (int, float)): return c
    if u <= c[0][0]: return c[0][1]
    for (a, x), (b, y) in zip(c, c[1:]):
        if u <= b: return x + (y - x) * (u - a) / (b - a) if b > a else y
    return c[-1][1]


def raised(q, axis, share):
    if not share: return q
    d = rot(q, axis); l = math.hypot(d[0], d[2]); a = (-d[2] / l, 0, d[0] / l) if l > 1e-6 else (1, 0, 0); return mul(ax(*a, share * math.degrees(math.acos(max(-1, min(1, d[1]))))), q)


class Port:
    def __init__(self, folder, hash32, read_scene):
        self.h = hash32; self.s = json.load(open(next(os.path.join(folder, f) for f in os.listdir(folder) if f.endswith('.scn.json')), encoding='utf-8')); self.mesh = {}
        for f in ('trunk', 'parts'):
            if self.s['files'][f]:
                S = read_scene(os.path.join(folder, self.s['files'][f]))
                for n in S['nodes']:
                    if not n['name'].startswith('socket.'): self.mesh[n['name']] = S['meshes'][n['mesh']]['prims'][0] if n['mesh'] is not None else {'P': [], 'N': [], 'T': []}

    def r(self, layer, i, ch): return (self.h(self.seed, layer, i, CH[ch]) >> 8) / 16777216.0

    def pick(self, x, W):
        x *= sum(W); run = 0
        for j, w in enumerate(W):
            run += w
            if x < run: return j
        return len(W) - 1

    def grow(self, seed):
        self.seed = seed; s = self.s; I = s['instance']; r = lambda c: self.r(0, 0, c); self.base = s['bases'][self.pick(r('BASE'), [b['weight'] for b in s['bases']])]; self.light = 360 * r('LIGHT'); self.out = []; self.used = {}
        self.pose = dict(scale=rng(I['scale'], r('SCALE')), width=rng(I['width'], r('WIDTH')), yaw_deg=360 * r('YAW') if I['yaw'] == 'free' else I['yaw'], lean_deg=rng(I['lean_deg'], r('LEAN')) if r('LEAN_IF') < I['lean_share'] else 0, lean_az_deg=360 * r('LEAN_AZ'), phase=r('PHASE'))
        k, w = 1 - I['tint_value'] * r('TINT_V'), I['tint_warm'] * (2 * r('TINT_H') - 1); self.tint = [c / (1 + abs(w)) for c in (k * (1 + w), k, k * (1 - w))]; level = [None]
        while level:
            nxt = []
            for p in level:
                for g in s['groups']:
                    S = [x for x in (self.base if p is None else p['part'])['sockets'] if x['group'] == g['name']]
                    if S: nxt += self.fill(g, S, p)
            level = nxt
        return self.out

    def fill(self, g, S, p):
        L = g['stream']; N = len(S); kid = lambda k: self.h(p['i'], p['g']['stream'], k, CH['CHILD']); ids = [k if p is None else kid(k) for k in range(N)]; n = min(N, max(g['min'], math.floor(rng(g['fill'], self.r(L, 0 if p is None else kid(65535), 'FILL')) * N + .5))); new = []
        for k in sorted(sorted(range(N), key=lambda k: (self.r(L, ids[k], 'RANK'), k))[:n]):
            i, so = ids[k], S[k]; pos, q, sc = so['pos'], so['q'], so['scale']; r = lambda c: self.r(L, i, c)
            if p is not None:
                if p['mirror']: pos, q = (-pos[0], pos[1], pos[2]), (q[0], -q[1], -q[2], q[3])
                pos = [a + b * p['s'] for a, b in zip(p['pos'], rot(p['q'], pos))]; q = mul(p['q'], q); sc *= p['s']
            J = [j for j, e in enumerate(g['pool']) if self.used.get((L, j), 0) < e.get('max', 1e9) and ('t' not in e or e['t'][0] <= so['t'] <= e['t'][1])]
            if not J: continue
            j = J[self.pick(r('PICK'), [g['pool'][x]['weight'] for x in J])]; self.used[L, j] = self.used.get((L, j), 0) + 1; d = rot(q, (0, 1, 0)); size = rng(g['size'], r('SIZE')) * curve(g['by_height'], so['t']) * sc
            if max(abs(d[0]), abs(d[2])) >= .05: size *= 1 + g['light_bias'] * math.cos(math.atan2(d[2], d[0]) - math.radians(self.light))
            if so['ground']: pos = [a + b for a, b in zip(pos, rot(q, (rng(g['shift_m'], r('SHIFT_X')), 0, rng(g['shift_m'], r('SHIFT_Z')))))]
            q = raised(raised(q, (0, 1, 0), g['level']), (0, 0, 1), g['flat'])
            q = mul(mul(mul(q, ax(0, 0, 1, rng(g['swing_deg'], r('SWING')))), ax(1, 0, 0, rng(g['pitch_deg'], r('PITCH')))), ax(0, 1, 0, rng(g['roll_deg'], r('ROLL')) + g['roll_step_deg'] * k))
            new.append(dict(g=g, i=i, k=k, part=next(x for x in self.s['parts'] if x['id'] == g['pool'][j]['part']), pos=pos, q=q, s=size, mirror=r('MIRROR') < g['mirror'], parent=None if p is None else self.out.index(p)))
        self.out += new; return new

    def merged(self):
        m = self.mesh[self.base['node']]; P, N, T = [tuple(v) for v in m['P']], [tuple(v) for v in m['N']], [tuple(t) for t in m['T']]
        for p in self.out:
            m = self.mesh[p['part']['node']]; f = -1 if p['mirror'] else 1; o = len(P); up = p['part']['up']
            for v, (a, b) in enumerate(zip(m['P'], m['N'])):
                P.append(tuple(c + d for c, d in zip(p['pos'], rot(p['q'], (a[0] * f * p['s'], a[1] * p['s'], a[2] * p['s']))))); n = rot(p['q'], (b[0] * f, b[1], b[2])); N.append(unit([c + (d - c) * up for c, d in zip(n, (0, 1, 0))]) if v >= p['part']['cut_v'] else n)
            for k, (a, b, c) in enumerate(m['T']):
                a, b, c = a + o, b + o, c + o
                if p['mirror']: b, c = c, b
                if k >= p['part']['cut_t']:
                    u, w = [y - x for x, y in zip(P[a], P[b])], [y - x for x, y in zip(P[a], P[c])]; face = (u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0])
                    if sum(face[x] * (N[a][x] + N[b][x] + N[c][x]) for x in range(3)) < 0: b, c = c, b
                T.append((a, b, c))
        return P, N, T

    def posed(self, P):
        o = self.pose; a = math.radians(o['lean_az_deg']); q = mul(ax(math.sin(a), 0, -math.cos(a), o['lean_deg']), ax(0, 1, 0, o['yaw_deg'])); w = o['scale'] * o['width']; drop = self.base['foot_m'] * w * math.sin(math.radians(o['lean_deg']))
        return [(x, y - drop, z) for x, y, z in (rot(q, (p[0] * w, p[1] * o['scale'], p[2] * w)) for p in P)]

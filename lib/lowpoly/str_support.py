"""Does it stand? Every piece of an assembled species is a solid with a weight; what rests on what is found from the solids; then spans, posts, walls, arches, roofs, balance.
Standard library only. For the LOOK of a game piece: limits a viewer would not believe to be passed. It is not engineering and must never be used for a real building.

  judge(instance, kind=None) -> Report      .verdict 'plausible' | 'strained' | 'impossible'; .findings [Finding], worst first; .parts {piece: what it is, weighs and rests on}; .mass_kg
                                            .refused: the impossible findings that count (severity 1 and 2, not excused). .text(): lines for a person
  Finding                                   .name 'test:piece' .test .piece .value .limits (p, s, x) .grade .severity (1 seen at once .. 3 loss of style) .text (part, number, limit, ONE repair) .because
  Site(solids, kind, options).judge()       the same from solids of another source (a trial layout of kit pieces). solid(...) makes one
Numbers: profiles/structure/rules.json (limits by class) and support.json (what a painted material stands for, what may carry, repairs). What the shapes cannot say: the field "support" (support_fields.py).

HOW. Each piece is cut into upright columns on one grid (Solid.cut): spans of matter, whatever its shape. An open foot is closed first; a skin without an inside gets its thickness. From the columns:
  contact   A rests on B where A's underside is in B or within GAP of its top; sideways where columns side by side share a height. Neighbours of one role make one Body (a wall of kit pieces,
            two slopes of a roof), as a viewer sees them. Furniture and things touch within CLOSE, and what thin pieces have in common is measured on their true faces (_near): a
            shelf a finger short of its side is not held
  path      from the ground up, best way first: resting on what can carry, joined sideways (timber, metal, light things, bonded walls), and last by way of what cannot carry (roof, panel, trim).
            So two pieces that only hold each other are not held
  spans     rows both ways through a body: between two carriers a span, past the last one an overhang; of the two ways the shorter counts
  walls     height is counted between floors, from the ground, and through courses laid on each other; up to PARAPET over the last floor needs no cross walls
  weight    outline x density x share that is solid (a roof: area x its covering); handed down to the carriers by the area they touch
Sag and lean of a finished look are drawn in the mesh: GAP and "rests_on" allow for a sagged roof; a lean is a finding of its own.
KNOWN LIMITS. A joint is taken as good when it is drawn as touching. Hidden trusses, joists and footings are believed (roof: a truss; a plank floor: joists, strained at most). Nothing here knows wind."""
import fnmatch, json, math, os

from lowpoly import anchor, fx, scenery, str_geom
from lowpoly.fx import _add, _cross, _dot, _len, _lerp, _mul, _norm, _sub, qrot

HERE = os.path.dirname(os.path.abspath(__file__))
def _read(n):
    with open(os.path.join(HERE, 'profiles', 'structure', n + '.json'), encoding='utf-8') as f: return json.load(f)
RULES, OURS, HUMAN = _read('rules'), _read('support'), _read('human')
GAP, ROOF_GAP, FOOT, G = .05, .08, .03, 9.81                 # how far apart still touches (under a roof lie plates and rafter feet that nobody draws); how high still on the ground
CLOSE = .01                                                  # the same for furniture and things, which are seen from nearer and have no hidden plates
PARAPET = 1.3                                                # a wall no higher than a man's chest needs no cross walls, however long
GRADES = ('plausible', 'strained', 'impossible')
SIDES = ((1, 0), (0, 1), (-1, 0), (0, -1))


def _group(mat): return RULES['materials'][mat]['group']
def _family(mat): g = _group(mat); return next((n for n, x in OURS['groups'].items() if g in x), 'cover')
def _n(x): return ('%.2f' % x).rstrip('0').rstrip('.') if abs(x) < 10 else '%.0f' % x


# ------------------------------------------------------------------ plan figures
def hull(P):
    P = [q for _, q in sorted({(round(x, 7), round(z, 7)): (x, z) for x, z in P}.items())]          # a wall that was turned has corners 1e-16 m apart, and sorted by those a corner is lost
    if len(P) < 3: return P
    def half(Q):
        o = []
        for p in Q:
            while len(o) > 1 and (o[-1][0] - o[-2][0]) * (p[1] - o[-2][1]) - (o[-1][1] - o[-2][1]) * (p[0] - o[-2][0]) <= 1e-12: o.pop()
            o.append(p)
        return o[:-1]
    return half(P) + half(P[::-1])


def tight(P):
    """the smallest rectangle round them: (middle, long way, its length, breadth)"""
    H = hull(P); best = None
    for i in range(len(H)):
        a, b = H[i - 1], H[i]; l = math.dist(a, b)
        if l < 1e-6: continue
        d = (b[0] - a[0]) / l, (b[1] - a[1]) / l; U = [p[0] * d[0] + p[1] * d[1] for p in H]; V = [p[1] * d[0] - p[0] * d[1] for p in H]; u, v = max(U) - min(U), max(V) - min(V)
        if best is None or u * v < best[0] - 1e-9: best = (u * v, d, u, v, (max(U) + min(U)) / 2, (max(V) + min(V)) / 2)
    if not best: return (H[0] if H else (0.0, 0.0)), (1.0, 0.0), 0.0, 0.0
    _, d, u, v, a, b = best; m = a * d[0] - b * d[1], a * d[1] + b * d[0]
    return (m, d, u, v) if u >= v else (m, (-d[1], d[0]), v, u)


def inside(H, p):
    """how deep p is in the hull; under 0: outside, the distance"""
    if len(H) < 3: return -math.dist(H[0], p) if len(H) == 1 else -_seg(H[0], H[1], p) if H else -1e9
    d = min(((b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])) / max(1e-9, math.dist(a, b)) for a, b in zip(H, H[1:] + H[:1]))
    return d if d >= 0 else -min(_seg(a, b, p) for a, b in zip(H, H[1:] + H[:1]))


def _seg(a, b, p):
    l = (b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2; t = max(0.0, min(1.0, ((p[0] - a[0]) * (b[0] - a[0]) + (p[1] - a[1]) * (b[1] - a[1])) / l)) if l else 0.0
    return math.dist(p, (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])))


def off_centre(H, p):
    """0 in the middle of the hull, 1 on its edge, more outside"""
    if not H: return 9.0
    c = tight(H)[0]; d = p[0] - c[0], p[1] - c[1]; l = math.hypot(*d)
    if l < 1e-6: return 0.0
    if len(H) < 3: return 0.0 if inside(H, p) > -.02 else 9.0
    out = 1e9
    for a, b in zip(H, H[1:] + H[:1]):
        n = b[1] - a[1], a[0] - b[0]; k = n[0] * d[0] + n[1] * d[1]
        if k > 1e-12: out = min(out, (n[0] * (a[0] - c[0]) + n[1] * (a[1] - c[1])) / k)
    return 1 / max(1e-6, out)


# ------------------------------------------------------------------ one piece
class Solid:
    """name, role, P, T (the closed surface), mat (a key of rules.json materials), thick, data, group (the walls class), cover (the roof_pitch class); cut() gives its columns"""
    def __init__(self, name, role, P, T, mat='oak', thick=None, data=None, shape='', rests=None, wall=None, cover=None, place=None, given=None):
        self.over = None; self.name, self.role, self.mat, self.thick, self.data, self.shape, self.rests, self.wall, self.cover, self.place, self.given = name, role, mat, thick, data or {}, shape, rests, wall, cover, place, given or {}
        self.lo, self.hi = [min(p[j] for p in P) for j in range(3)], [max(p[j] for p in P) for j in range(3)]; self.size = [b - a for a, b in zip(self.lo, self.hi)]; self.own_T = len(T); self.mid, self.way, self.long, self.wide = tight([(p[0], p[2]) for p in P]); self.plan = self.long * self.wide; self._close(P, T)
        self.role = role or self._guess(); self.sheet = self.thick or (.1 if self.role == 'roof' else .03)
        self.tris = []
        for a, b, c in self.T:
            a, b, c = self.P[a], self.P[b], self.P[c]; n = _cross(_sub(b, a), _sub(c, a))
            if abs(n[1]) > 1e-7: self.tris.append((a, b, c, n, min(a[0], b[0], c[0]), max(a[0], b[0], c[0]), min(a[2], b[2], c[2]), max(a[2], b[2], c[2])))

    def _guess(self):
        h, l, w = self.size[1], max(1e-6, self.long), max(1e-6, self.wide)
        return 'post' if h > 2.2 * l else 'beam' if l > 2.5 * w and h < .6 * l else 'floor' if h < .25 * w else 'body'

    def _close(self, P, T):
        """corners joined by place, and flat holes shut (a box is drawn without its foot). A roof without its underside stays a skin"""
        key, self.P, own = {}, [], []
        for p in P:
            k = tuple(int(round(c * 5000)) for c in p)
            if k not in key: key[k] = len(self.P); self.P.append(p)
            own.append(key[k])
        self.T = [t for t in (tuple(own[i] for i in t) for t in T) if len(set(t)) == 3]; E = {}
        for t in self.T:
            for a, b in zip(t, t[1:] + t[:1]):
                if E.get((b, a)): E[b, a] -= 1
                else: E[a, b] = E.get((a, b), 0) + 1
        nxt = {}
        for (a, b), n in E.items():
            if n: nxt.setdefault(a, []).append(b)
        self.open = 0; tall = max(p[1] for p in self.P) - min(p[1] for p in self.P)
        if tall < .002: self.open = 1; return                    # a sheet: not to be shut with its own back
        while nxt:
            a = next(iter(nxt)); loop = [a]
            while loop[-1] in nxt:
                b = nxt[loop[-1]].pop()
                if not nxt[loop[-1]]: del nxt[loop[-1]]
                if b == loop[0]: break
                loop.append(b)
            if len(loop) < 3: continue
            Q = [self.P[i] for i in loop]; c = _mul(tuple(map(sum, zip(*Q))), 1.0 / len(Q)); n = (0.0, 0.0, 0.0)
            for p, q in zip(Q, Q[1:] + Q[:1]): n = _add(n, _cross(_sub(p, c), _sub(q, c)))
            if _len(n) < 1e-6: continue
            n = _norm(n); up = max(p[1] for p in self.P) - max(p[1] for p in Q)
            if max(abs(_dot(_sub(p, c), n)) for p in Q) > .02 or 'top' in (self.data.get('open') or ()) and abs(n[1]) > .9 or self.role in ('roof', 'arch') and abs(n[1]) > .9 and up > .6 and (lambda r: r[2] * r[3])(tight([(p[0], p[2]) for p in Q])) > .5 * self.plan: self.open += 1; continue
            fan = [_dot(_cross(_sub(p, c), _sub(q, c)), n) for p, q in zip(Q, Q[1:] + Q[:1])]
            if min(fan) < -1e-6:                                 # a corner of walls: its middle lies outside it, a fan from there would shut the yard as well
                u = _norm(_cross(n, (0.0, 0.0, 1.0) if abs(n[2]) < .9 else (1.0, 0.0, 0.0))); v = _cross(n, u)
                try: self.T += [(loop[a], loop[d], loop[b]) for a, b, d in str_geom.triangulate([(_dot(p, u), _dot(p, v)) for p in Q], list(range(len(Q))), [])]; continue
                except ValueError: pass
            self.P.append(c); k = len(self.P) - 1; self.T += [(k, b, a) for a, b in zip(loop, loop[1:] + loop[:1])]

    def ray(self, x, z):
        """the spans of matter over one point, low to high"""
        C = []
        for a, b, c, n, x0, x1, z0, z1 in self.tris:
            if x < x0 or x > x1 or z < z0 or z > z1: continue
            hit = 0
            for p, q in ((a, b), (b, c), (c, a)):
                if (p[2], p[0]) > (q[2], q[0]): p, q = q, p
                if p[2] <= z < q[2] and x < p[0] + (z - p[2]) * (q[0] - p[0]) / (q[2] - p[2]): hit ^= 1
            if hit: C.append((a[1] - (n[0] * (x - a[0]) + n[2] * (z - a[2])) / n[1], n[1] > 0, min(4.0, _len(n) / abs(n[1]))))
        return self._pair(C)

    def _pair(self, C):
        C.sort(key=lambda c: (round(c[0], 4), c[1], c[2]), reverse=True); out, deep, top, y, steep = [], 0, 0.0, 0.0, 1.0          # rounded: the two lids of a ring cancel out, whichever is a hair higher
        for y, up, steep in C:
            if up: top = top if deep else y; deep += 1
            elif deep:
                deep -= 1
                if not deep: out.append((y, top))
            else: out.append((y, y + self.sheet * steep))
        if deep: y -= self.sheet * steep; out.append((max(y, min(self.lo[1], top)) if self.role == 'wall' else y, top))          # a wall with a hole in its foot reaches no lower than its foot
        out.sort(); r = []
        for a, b in out:
            if b - a < 1e-3: continue                            # the foot of a ring, shut twice
            if r and a <= r[-1][1] + 1e-3: r[-1] = (r[-1][0], max(b, r[-1][1]))
            else: r.append((a, b))
        return r

    def cut(self, c, o):
        """{(i, j): spans of matter} on the grid of cells c from the corner o"""
        D = {}
        for a, b, d, n, x0, x1, z0, z1 in self.tris:
            E = [(p, q) if (p[2], p[0]) <= (q[2], q[0]) else (q, p) for p, q in ((a, b), (b, d), (d, a))]; gx, gz = n[0] / n[1], n[2] / n[1]
            for j in range(int(math.ceil((z0 - o[1]) / c - .5)), int(math.floor((z1 - o[1]) / c - .5)) + 1):
                z = o[1] + (j + .5) * c; X = sorted(p[0] + (z - p[2]) * (q[0] - p[0]) / (q[2] - p[2]) for p, q in E if p[2] <= z < q[2])
                if len(X) < 2: continue
                y0 = a[1] - gz * (z - a[2]) + gx * a[0]; up = min(4.0, math.sqrt(1 + gx * gx + gz * gz))
                for i in range(int(math.ceil((X[0] - o[0]) / c - .5)), int(math.ceil((X[1] - o[0]) / c - .5))): D.setdefault((i, j), []).append((y0 - gx * (o[0] + (i + .5) * c), n[1] > 0, up))
        self.cells = {k: v for k, v in ((k, self._pair(C)) for k, C in D.items()) if v}
        if self.open: self._sides(c, o)
        self._fill(); return self.cells

    def _sides(self, c, o):
        """a skin's upright faces, which no column from above meets: a drum, a gable"""
        for t in self.T:
            q = [self.P[i] for i in t]; n = _cross(_sub(q[1], q[0]), _sub(q[2], q[0])); l = _len(n)
            if l < 1e-6 or abs(n[1]) > .05 * l: continue
            d = -n[2] / l, n[0] / l; S = [p[0] * d[0] + p[2] * d[1] for p in q]; a, z = min(S), max(S); w = q[0][0] * n[0] / l + q[0][2] * n[2] / l; k = max(1, int((z - a) / (.5 * c)))
            for i in range(k):
                x = a + (z - a) * (i + .5) / k; Y = [q[j][1] + (x - S[j]) * (q[j - 2][1] - q[j][1]) / (S[j - 2] - S[j]) for j in range(3) if min(S[j], S[j - 2]) <= x <= max(S[j], S[j - 2]) and abs(S[j - 2] - S[j]) > 1e-9]
                if len(Y) < 2: continue
                e = int(math.floor((x * d[0] + w * n[0] / l - o[0]) / c)), int(math.floor((x * d[1] + w * n[2] / l - o[1]) / c)); V = sorted(self.cells.get(e, []) + [(min(Y), max(Y))]); r = []
                for u, v in V:
                    if r and u <= r[-1][1] + .02: r[-1] = (r[-1][0], max(v, r[-1][1]))
                    else: r.append((u, v))
                self.cells[e] = r

    def thin(self, c, o):
        """narrower than a cell, so that no column meets it (a finial, a rail, a ladder's side): the columns its edges run through, each part of it by itself"""
        for part in anchor.tri_components(self.P, self.T, range(len(self.T))):
            D = {}
            for a, b in {(min(p, q), max(p, q)) for t in (self.T[i] for i in part) for p, q in zip(t, t[1:] + t[:1])}:
                a, b = self.P[a], self.P[b]; n = max(1, int(math.hypot(b[0] - a[0], b[2] - a[2]) / (.5 * c)))
                for i in range(n):
                    p, q = _lerp(a, b, i / n), _lerp(a, b, (i + 1) / n); m = _lerp(p, q, .5); k = int(math.floor((m[0] - o[0]) / c)), int(math.floor((m[2] - o[1]) / c)); u, v = D.get(k, (9e9, -9e9)); D[k] = min(u, p[1], q[1]), max(v, p[1], q[1])
            for k, x in D.items(): self.cells[k] = sorted(self.cells.get(k, []) + [x])

    def _fill(self):
        """a floor or a flight drawn as its top alone: matter goes down to where its builder said it ends, or to the ground where it lies low"""
        said = set(self.data.get('open') or ())
        if self.role not in ('floor', 'foot', 'stair') or not said & {'under', 'foot', 'underside'}: return
        low = self.data.get('foot_m'); low = 0.0 if self.lo[1] < .6 else self.lo[1] if low is None else min(low, self.lo[1])
        self.cells = {k: [(min(low, v[0][0]), v[0][1])] + v[1:] if v[0][0] - low < .7 or self.role == 'stair' else v for k, v in self.cells.items()}

    def steep(self):
        """rise a metre of its larger faces"""
        a = sum(abs(n[1]) for *_, n, x0, x1, z0, z1 in self.tris); return min(1.6, sum(math.hypot(n[0], n[2]) for *_, n, x0, x1, z0, z1 in self.tris) / a) if a else 0.0

    def weigh(self, c):
        """volume (m3) and middle from the closed surface, else from the columns; then kilograms"""
        v, m = 0.0, (0.0, 0.0, 0.0); o = _mul(_add(self.lo, self.hi), .5)
        for t in self.T:
            a, b, d = (_sub(self.P[i], o) for i in t); k = _dot(a, _cross(b, d)) / 6; v += k; m = _add(m, _mul(_add(_add(a, b), d), k / 4))
        whole = self.size[0] * self.size[1] * self.size[2]
        if self.open or not 1e-9 < v <= whole * 1.001:
            v = 0.0; m = (0.0, 0.0, 0.0)
            for (i, j), S in self.cells.items():
                for a, b in S: k = (b - a) * c * c; v += k; m = _add(m, _mul((self._x(i, c, 0), (a + b) / 2, self._x(j, c, 1)), k))
            self.com = _mul(m, 1 / v) if v > 1e-12 else o
        else: self.com = _add(o, _mul(m, 1 / v))
        self.volume = v; M = RULES['materials'][self.mat]; g = self.given; cover = OURS['cover_kg_m2']; solid = _family(self.mat) != 'masonry'
        if g.get('mass_kg') is not None: self.kg = float(g['mass_kg']); return
        if self.role == 'roof' and self.mat in cover and solid:
            up = sum(_len(n) / 2 for a, b, d, n, *_ in self.tris[:] if n[1] > .15 * _len(n)); self.kg = up * (cover[self.mat] + (cover['timbers'] if _family(self.mat) != 'cover' or cover[self.mat] > 4 else 0)); return
        if _group(self.mat) == 'membrane' and self.role != 'cushion' and not self.thick: self.kg = sum(_len(_cross(_sub(self.P[b], self.P[a]), _sub(self.P[d], self.P[a]))) / 2 for a, b, d in self.T[:self.own_T]) * cover[self.mat]; return
        self.kg = v * M['density_use'] * g.get('fill', OURS['fill'].get(self.role, 1.0) if solid or self.role != 'body' else 1.0)

    def _x(self, i, c, j): return self.o[j] + (i + .5) * c

    def segments(self):
        """a wall's straight runs in plan: [((x, z), (x, z), thickness)]"""
        path = self.data.get('path')
        if path and self.place and len(path) > 1:
            W = [self.place((p[0], 0.0, p[1])) for p in path]; W = [(w[0], w[2]) for w in W]; shut = self.data.get('closed', len(path) > 2 and self.shape == 'wall' and not self.data.get('open')); t = self.thick or min(self.wide, .3)
            return [(a, b, t) for a, b in zip(W, W[1:] + (W[:1] if shut else [])) if math.dist(a, b) > 1e-3]
        d, h = self.way, self.long / 2; return [((self.mid[0] - d[0] * h, self.mid[1] - d[1] * h), (self.mid[0] + d[0] * h, self.mid[1] + d[1] * h), self.thick or self.wide)]


def stands_for(ref, motif, role, thick, given=None):
    """(structural material, class of roof_pitch, class of walls) of a painted one"""
    rows = OURS['stands_for']; hit = given and next((r for r in rows if r[1] == given), [None, given, None, None])
    for word in (motif or '', ref or ''):
        hit = hit or next((r for r in rows if r[0] in word.lower().replace('plain_weave', 'weave')), None)
    if hit and hit[1] == 'surface' and not given: p = OURS['plaster']; m, w = p['thin'] if thick and thick < p['frame_under_m'] else p['thick'] if role in ('wall', 'arch', 'post', 'foot') or not role else ('daub', 'infill'); return m, None, w
    if not hit: m = OURS['unknown'].get(role, OURS['unknown']['']); hit = next((r for r in rows if r[1] == m), [None, m, None, None])
    return hit[1], hit[2], hit[3]


# ------------------------------------------------------------------ what a viewer takes for one thing
class Body:
    def __init__(self, S):
        self.solids = S; z = max(S, key=lambda s: s.kg); self.role, self.mat, self.name, self.main = z.role, z.mat, z.name, z; self.kg = sum(s.kg for s in S); self.com = _mul(tuple(sum(s.com[j] * s.kg for s in S) for j in range(3)), 1 / self.kg) if self.kg > 1e-9 else z.com
        self.lo, self.hi = [min(s.lo[j] for s in S) for j in range(3)], [max(s.hi[j] for s in S) for j in range(3)]; self.cells = {}
        for s in S:
            for k, v in s.cells.items(): self.cells[k] = sorted(self.cells[k] + v) if k in self.cells else v
        if len(S) > 1: self.mid, self.way, self.long, self.wide = tight([(p[0], p[2]) for s in S for p in s.P])
        else: self.mid, self.way, self.long, self.wide = z.mid, z.way, z.long, z.wide
        self.family, self.group = _family(self.mat), _group(self.mat); self.under, self.beside, self.ground = {}, {}, set(); self.rank, self.how, self.by = None, None, {}; self.load, self.pull = 0.0, (0.0, 0.0); w = OURS['weak']; self.weak = self.role in w['roles'] or self.group in w['groups']
        self.low = min((v[0][0] for v in self.cells.values()), default=self.lo[1])

    def label(self): return self.name if len(self.solids) == 1 else '%s and %d more' % (self.name, len(self.solids) - 1)


class Finding:
    def __init__(self, test, piece, value, limits, text, severity, grade): self.test, self.piece, self.value, self.limits, self.text, self.severity, self.grade, self.because = test, piece, value, limits, text, severity, grade, None
    @property
    def name(self): return '%s:%s' % (self.test, self.piece)
    def row(self): return {k: v for k, v in (('name', self.name), ('grade', self.grade), ('severity', self.severity), ('value', round(self.value, 3) if self.value is not None else None), ('limits', self.limits), ('text', self.text), ('because', self.because)) if v is not None}


class Report:
    def __init__(self, findings, parts, kg, ruin=False):
        self.findings = sorted(findings, key=lambda f: (bool(f.because), -GRADES.index(f.grade), f.severity, f.name)); self.parts, self.mass_kg = parts, kg; self.refused = [f for f in self.findings if f.grade == 'impossible' and f.severity < 3 and not f.because]
        self.doubts = [f for f in self.findings if not f.because and f not in self.refused and not (ruin and f.grade == 'strained')]; self.verdict = 'impossible' if self.refused else 'strained' if self.doubts else 'plausible'; self.notes = []

    def text(self, most=8):
        out, seen = [], {}
        for f in self.findings:
            k = (f.test, f.grade, f.because); seen[k] = seen.get(k, 0) + 1
            if seen[k] <= 3: out.append(f)
        L = ['%s: %s%s' % (f.name, f.text, ' [%s]' % f.because if f.because else '') + (' (and %d more like it)' % (seen[f.test, f.grade, f.because] - 3) if seen[f.test, f.grade, f.because] > 3 and [g for g in out if (g.test, g.grade, g.because) == (f.test, f.grade, f.because)][-1] is f else '') for f in out]
        return L[:most] + (['... %d more findings' % (len(L) - most)] if len(L) > most else []) + self.notes


# ------------------------------------------------------------------ the whole
class Site:
    def __init__(self, solids, kind='building', opts=None, cls=None, ruin=False, cell=None):
        """cell: metres of its grid (default: by the thinnest solid)"""
        self.kind, self.o, self.cls, self.ruin = kind, opts or {}, cls, ruin; self.S = [s for s in solids if s.role != 'growth']; self.F = []; self.built = kind in ('building', 'kit'); self.on = self.o.get('on') or ('neighbours' if kind == 'kit' else 'ground')
        self.system = RULES['systems'].get(self.o.get('system') or '', {'spans': []})
        self.least = cell or 0
        if self.S: self._cut(); self._touch(); self._merge(); self._path(); self._weigh_down()

    # -------------------------------------------------------------- solids into columns
    def _cut(self):
        S = self.S; self.lo, self.hi = [min(s.lo[j] for s in S) for j in range(3)], [max(s.hi[j] for s in S) for j in range(3)]; wide = max(self.hi[0] - self.lo[0], self.hi[2] - self.lo[2], .05)
        thin = min([max(.02, s.wide) for s in S if s.role not in ('trim', 'loose')] or [wide]); c = max(wide / 320, min(.1 if self.built else .03, thin / 2.3)); area = sum(s.size[0] * s.size[2] for s in S); self.c = c = min(.12, max(c, self.least, math.sqrt(area / 3e5))); self.origin = o = (self.lo[0] - .3719 * c, self.lo[2] - .4127 * c)
        for s in S: s.o = o; s.cut(c, o); s.weigh(c)
        for s in S:
            s.slight = self.built and not s.cells
            if s.slight: s.thin(c, o)
            if not s.cells: s.cells[int(math.floor((s.mid[0] - o[0]) / c)), int(math.floor((s.mid[1] - o[1]) / c))] = [(s.lo[1], s.hi[1])]                  # a wire or a handle between two columns

    def xz(self, k): return self.origin[0] + (k[0] + .5) * self.c, self.origin[1] + (k[1] + .5) * self.c
    def cell(self, x, z): return int(math.floor((x - self.origin[0]) / self.c)), int(math.floor((z - self.origin[1]) / self.c))

    def _touch(self):
        """for each pair of solids the columns where one lies on the other, and where they meet side by side"""
        A = {}; self.gap = [ROOF_GAP + self.c * s.steep() if s.role == 'roof' else GAP if self.built else CLOSE + self.c * min(1.0, s.steep()) for s in self.S]; self.under, self.beside = {}, {}; U, B = self.under, self.beside
        for i, s in enumerate(self.S):
            for k, v in s.cells.items(): A.setdefault(k, []).extend((a, b, i) for a, b in v)
        self.all = A
        def meet(k, a, b, i, L, q):
            for c, d, j in L:
                if j != i and min(b, d) - max(a, c) > min(.03, .5 * min(b - a, d - c)): B.setdefault((i, j), set()).add(k); B.setdefault((j, i), set()).add(q)
        for k, L in A.items():
            if len(L) > 1:
                for a, b, i in L:
                    gap = a - self.gap[i] - 1e-6
                    for c, d, j in L:
                        if j != i and c < a - 1e-4 and d >= gap: U.setdefault((i, j), set()).add(k)
                    meet(k, a, b, i, L, k)
            for q in ((k[0] + 1, k[1]), (k[0], k[1] + 1)):
                N = A.get(q)
                if N and not (len(N) == 1 == len(L) and N[0][2] == L[0][2]):
                    for a, b, i in L: meet(k, a, b, i, N, q)
        ids = {s.name: i for i, s in enumerate(self.S)}
        for i, s in enumerate(self.S):                       # said, and near enough to be true though not drawn as touching: a sagged roof over its wall
            for n in s.rests or ():
                j = ids.get(n)
                if j is None or (i, j) in U: continue
                t = self.S[j]; near = {k for k in s.cells if s.cells[k][0][0] - .35 <= t.hi[1] and all(t.lo[a] - .1 <= x <= t.hi[a] + .1 for a, x in zip((0, 2), self.xz(k)))}
                if near and s.lo[1] >= t.lo[1] - 1e-3: U[i, j] = near
        self._apart_after_all()
        if not self.built and self.on == 'ground': self._feel()

    def _near(self, i, j, e):
        """do two solids really come within e of each other? The columns only say it to the width of a cell or two"""
        s, t = self.S[i], self.S[j]
        for x, y in ((s, t), (t, s)):                        # one sunk in the other: a peg, a post let into a wall
            if any(all(y.lo[a] <= p[a] <= y.hi[a] for a in range(3)) and any(u <= p[1] <= v for u, v in y.ray(p[0], p[2])) for p in x.P[::max(1, len(x.P) // 40)]): return True
        n = len(s.P); own = list(range(len(s.T))); T = [tuple(x) for x in s.T] + [tuple(x + n for x in y) for y in t.T]; P = list(s.P) + list(t.P)
        return len(anchor.find_floating(P, T, [('s', own)], list(range(len(own), len(T))), e)) < len(anchor.tri_components(P, T, own))

    def _apart_after_all(self):
        """what the columns only take for touching: thin pieces of a building (a finial, a rail, a ladder), and all of a piece of furniture"""
        S = self.S; said = {(i, j) for i, s in enumerate(S) for j, t in enumerate(S) if s.rests and t.name in s.rests}; e = GAP if self.built else CLOSE
        for i, j in sorted({(min(p), max(p)) for p in list(self.under) + list(self.beside)}):
            if self.built and not (S[i].slight or S[j].slight) or (i, j) in said or (j, i) in said: continue
            if 'roof' in (S[i].role, S[j].role) or self._near(i, j, e): continue
            for D in (self.under, self.beside): D.pop((i, j), None); D.pop((j, i), None)

    def _feel(self):
        """furniture is thinner than any grid of columns: pieces whose surfaces meet, though no column shows it (a band nailed on a rail, a bail in its rim, a lid on its box)"""
        S = self.S; seen = {(min(p), max(p)) for p in list(self.under) + list(self.beside)}; e = .004
        for i, s in enumerate(S):
            for j in range(i + 1, len(S)):
                t = S[j]
                if (i, j) in seen or any(s.lo[a] > t.hi[a] + e or t.lo[a] > s.hi[a] + e for a in range(3)): continue
                if not self._near(i, j, e): continue
                m = [(max(s.lo[a], t.lo[a]) + min(s.hi[a], t.hi[a])) / 2 for a in (0, 2)]
                for a, b, x in ((i, j, s), (j, i, t)): self.beside[a, b] = {min(x.cells, key=lambda k: math.dist(self.xz(k), m))}
        for i, j in sorted(self.beside):                     # a lid on the thin rim of its box: it lies on it, one column further
            if (i, j) in self.under or (j, i) in self.under: continue
            s, t = S[i], S[j]; K = {k for k, v in s.cells.items() if any(abs(q - v[0][0]) <= CLOSE for a in (-1, 0, 1) for b in (-1, 0, 1) for _, q in t.cells.get((k[0] + a, k[1] + b), ()))}
            if K and s.hi[1] > t.hi[1]: self.under[i, j] = K

    def _merge(self):
        S = self.S; up = list(range(len(S)))
        def find(a):
            while up[a] != a: up[a] = up[up[a]]; a = up[a]
            return a
        held = {i for i, j in self.under if S[j].role != S[i].role} | {i for i, s in enumerate(S) if s.lo[1] <= FOOT}
        for i, j in set(self.beside) | set(self.under):
            a, b = S[i], S[j]
            if a.role != b.role or a.role not in ('wall', 'roof', 'floor', 'arch', 'stair') or _family(a.mat) != _family(b.mat): continue
            if a.role == 'wall' and abs(a.lo[1] - b.lo[1]) > .3 or a.role == 'floor' and abs(a.hi[1] - b.hi[1]) > .06 or a.role == 'arch' and i in held and j in held: continue
            up[find(i)] = find(j)
        G = {}
        for i in range(len(S)): G.setdefault(find(i), []).append(i)
        self.B = [Body([S[i] for i in g]) for g in G.values()]; own = {i: b for b, g in zip(self.B, G.values()) for i in g}; self.body = {S[i].name: b for i, b in own.items()}
        for T, key in ((self.under, 'under'), (self.beside, 'beside')):
            for (i, j), K in T.items():
                if own[i] is not own[j]: D = getattr(own[i], key); D.setdefault(own[j], set()).update(K)
        for b in self.B:                                     # a thing in a wall is beside it, not also on it, where all that meets is the wall's face
            b.ground = {k for k, v in b.cells.items() if v[0][0] <= FOOT}
            if not self.built and b.role in ('trim', 'panel') and b.family != 'cover': b.weak = b.group in OURS['weak']['groups']            # a cabinet is made of panels, and a moulding under a top is part of its thickness
        if self.on != 'ground':                              # a kit piece: what lies at its rim is held by its neighbours; a shelf: at its back
            lo, hi, e = self.lo, self.hi, 1.5 * self.c + .02
            for b in self.B:
                if self.on == 'neighbours': b.ground |= {k for k, v in b.cells.items() if v[0][0] <= lo[1] + FOOT or any(x <= lo[a] + e or x >= hi[a] - e for a, x in zip((0, 2), self.xz(k)))}
                elif self.on == 'ceiling' and b.hi[1] >= hi[1] - FOOT: b.ground = set(b.cells)
                elif self.on == 'wall': b.ground |= {k for k in b.cells if self.xz(k)[1] <= lo[2] + e}

    # -------------------------------------------------------------- the way down
    def _joins(self, b, o):
        """may it hang on o by its side? pegged, nailed, bonded"""
        if b.family == 'masonry': return b.role in ('wall', 'floor', 'stair', 'roof') and o.family == 'masonry' and o.role in ('wall', 'arch', 'post', 'foot', 'body', 'stair') or b.kg < OURS['light_kg']
        return not o.weak or b.kg < max(OURS['light_kg'], .5 * o.kg)

    def _path(self):
        B = self.B; n = 0
        for b in B:
            if b.ground: b.rank, b.how = 0, 'ground'
        while True:
            for good in ('on', 'by', 'hangs', 'weak'):
                new = {}
                for b in B:
                    if b.rank is not None: continue
                    on = [o for o in b.under if o.rank is not None]; by = [o for o in b.beside if o.rank is not None]; top = [o for o in B if o.rank is not None and b in o.under]
                    if good == 'on': C = {o: b.under[o] for o in on if not o.weak or b.weak and b.kg < .5 * o.kg}
                    elif good == 'by': C = {o: b.beside[o] for o in by if self._joins(b, o)}
                    elif good == 'hangs': C = {o: o.under[b] for o in top if b.family != 'masonry' or b.kg < OURS['light_kg']}
                    else: C = {o: b.under[o] for o in on}
                    if C: new[b] = C
                if new: break
            if not new: break
            n += 1
            for b, C in new.items(): b.rank, b.how, b.by = n, good, C
        def leads(o, b):
            seen, todo = {o}, [o]
            while todo:
                for x in todo.pop().by:
                    if x is b: return True
                    if x not in seen: seen.add(x); todo.append(x)
            return False
        def frees(o, b):
            """a floor that a stair also touches does not hang on the stair, nor a post on the landing over it: what carries next to nothing of o, or only touches its side, is no reason against it"""
            dep = [x for x in o.by if x is b or leads(x, b)]; low = lambda yes: sum(len(K) for x, K in o.by.items() if (x in dep) == yes and x in o.under)
            if o.how == 'ground' or any(x.role != 'stair' for x in dep) or not low(False) or low(False) < 8 * low(True): return False
            for x in dep: del o.by[x]
            return True
        order = sorted((b for b in B if b.rank), key=lambda b: b.rank)
        for D, ok in (('under', lambda b, o: not o.weak or b.weak or o.how == 'ground' and o.role == 'floor'), ('beside', self._joins)):                    # what else holds it, found on the way: never what itself hangs on it
            for b in order:
                for o, K in getattr(b, D).items():
                    if o.rank is not None and o not in b.by and ok(b, o) and (not leads(o, b) or frees(o, b)): b.by[o] = K
        deep = {}
        def rank(b):
            if b not in deep: deep[b] = 0 if b.how == 'ground' else 1 + max(rank(o) for o in b.by)
            return deep[b]
        for b in B:
            if b.rank is not None: b.rank = rank(b)

    def held(self, b):
        """the columns of b under which something carries it"""
        K = set(b.ground)
        for o, k in b.by.items(): K |= k
        for o, k in b.beside.items():                        # two rafters that lean on each other: each has a foot of its own
            if o.rank and o.role == b.role == 'beam' and b.family != 'masonry' and any(x is not b and x in o.under for x in o.by): K |= k
            elif o not in b.by and b.family == 'timber' == o.family and o.rank is not None and o.hi[1] - o.lo[1] > 3 * (b.hi[1] - b.lo[1]) and self._apart(o, b): K |= k         # a shelf housed in its sides, which were found by way of another shelf
        return K

    def _apart(self, o, b):
        """would o still stand without b? A railing on the end of a balcony would not, so it carries nothing"""
        seen, todo = {o, b}, [o]
        while todo:
            x = todo.pop()
            if x.rank == 0: return True
            for y in list(x.by) + [z for z in x.beside if z.rank is not None and self._joins(x, z)]:
                if y not in seen: seen.add(y); todo.append(y)
        return False

    def _weigh_down(self):
        self.on_top = {b: [] for b in self.B}
        for b in sorted((b for b in self.B if b.rank), key=lambda b: -b.rank):
            low = {o: K for o, K in b.by.items() if o in b.under and not o.weak} or {o: K for o, K in b.by.items() if o in b.under} or b.by; all_ = sum(len(K) for K in low.values()); W = b.kg + b.load
            for o, K in low.items():
                w = W * len(K) / all_; o.load += w; x = [self.xz(k) for k in K]; o.pull = o.pull[0] + w * sum(p[0] for p in x) / len(x), o.pull[1] + w * sum(p[1] for p in x) / len(x); self.on_top[o].append((b, w))

    # -------------------------------------------------------------- findings
    def say(self, test, b, value, lim, what, fix=None, unit='', most=2, name=None, less=False):
        """value against {p, s, x}; less: smaller is worse. what: '... %s ...' takes the number"""
        T = OURS['tests'][test]; p, s, x = (lim[k] for k in 'psx'); w = lambda a, b_: a < b_ - 1e-6 if less else a > b_ + 1e-6; g = 0 if not w(value, p) else 1 if not w(value, x) else 2; g = min(g, most)
        if not g: return None
        n = name or b.name; r = 'plausible %s %s%s%s' % ('from' if less else 'to', _n(p), unit, ', %s %s%s only as a landmark' % ('under' if less else 'over', _n(s), unit) if g == 1 and w(value, s) else ', impossible %s %s%s' % ('under' if less else 'over', _n(x), unit))
        f = Finding(test, n, value, [p, s, x], '%s (%s): %s; %s. %s' % (n, RULES['materials'][b.mat]['name'].split(' (')[0].lower(), what % _n(value), r, (fix or T['fix'])[0].upper() + (fix or T['fix'])[1:]), T['severity'], GRADES[g]); self.F.append(f); return f

    def flat(self, test, b, what, grade=2, fix=None): T = OURS['tests'][test]; f = Finding(test, b.name, None, None, '%s (%s): %s. %s' % (b.name, RULES['materials'][b.mat]['name'].split(' (')[0].lower(), what, (fix or T['fix'])[0].upper() + (fix or T['fix'])[1:]), T['severity'], GRADES[grade]); self.F.append(f); return f

    def judge(self):
        B = getattr(self, 'B', [])
        for b in B: self._ground(b)
        for b in B:
            if b.rank is None or b.kg < OURS['light_kg'] and all(getattr(s, 'hung', False) for s in b.solids): continue
            if b.role == 'arch' or (b.main.data.get('kind') or b.main.data.get('part')) in ('arch', 'vault', 'dome'): self._arch(b)
            elif b.rank and b.role in ('beam', 'floor', 'top', 'stair', 'roof', 'wall', 'body'): self._spans(b)
            if b.role in ('post', 'leg'): self._post(b)
            if b.role == 'wall': self._wall(b)
            if b.role == 'roof' and self.built: self._roof(b)
            if self.on == 'ground' and self.built: self._balance(b); self._lean(b)
        if B and self.on == 'ground': self._whole()
        if self.built and self.on == 'ground': self._bracing()
        self._excuse(); parts = {}
        for b in B:
            for s in b.solids: parts[s.name] = {'role': s.role, 'material': s.mat, 'kg': round(s.kg, 1), 'm3': round(s.volume, 4), 'carries_kg': round(b.load, 1), 'held': b.how or 'nothing', 'by': sorted(o.name for o in b.by)}
        r = Report(self.F, parts, round(sum(b.kg for b in B), 1), self.ruin); r.notes = self.said; return r

    def _ground(self, b):
        if b.rank is None and b.kg < OURS['light_kg'] and all(getattr(s, 'hung', False) for s in b.solids): return              # an awning or a sign on its socket
        if b.rank is None:
            near = min(((max(b.low - o.hi[1], 0.0), o) for o in self.B if o is not b and o.rank is not None and all(o.lo[j] <= b.hi[j] + .1 and o.hi[j] >= b.lo[j] - .1 for j in (0, 2)) and o.lo[1] < b.low), key=lambda x: x[0], default=None); hangs = [o.name for o in b.under]
            self.flat('ground', b, 'nothing carries it down to the ground' + (': %s only touches %s, which is not held either' % (b.name, hangs[0]) if hangs else ': it floats %s m over %s' % (_n(near[0]), near[1].name) if near and near[0] > GAP else ': its lowest point is %s m up' % _n(b.low)))
        elif b.how == 'weak' or b.how == 'on' and all(o.weak for o in b.by if o in b.under):
            o = max(b.by, key=lambda o: len(b.by[o])); w = next((w for x, w in self.on_top[o] if x is b), b.kg); r = w / max(1e-6, o.kg)
            if w > OURS['light_kg'] / 6.0 and not (o.weak and b.weak and r < .5): self.say('heavy_on_light', b, r, OURS['on_weak'], 'its %s kg stand on %s, a %s that carries nothing: %%s times its weight' % (_n(w), o.name, o.role or 'piece'))
        if b.role == 'wall' and b.rank and not self.kind == 'kit':
            own = min(s.thick or s.wide for s in b.solids) * RULES['materials'][b.mat]['density_use']
            own_on = {s.over for s in b.solids if s.over}; own_on = [o for o in b.by if own_on & {s.name for s in o.solids}]; foot = set().union(*b.by.values()) if own_on else ()
            if own_on and len(set().union(*(b.by[o] for o in own_on))) < .67 * len(foot): own_on = []                # a whole storey that only begins on it
            for o in b.by:
                if own_on and o not in own_on: continue                                               # drawn "over" another and only passing this one: a chimney through a wall
                if o.role == 'wall' and o in b.under: t = min(s.thick or s.wide for s in o.solids) * RULES['materials'][o.mat]['density_use']; self.say('heavy_on_light', b, own / t, OURS['inline']['heavy_on_light'], 'a square metre of it weighs %%s times one of %s below it' % o.name)

    # -------------------------------------------------------------- rows through a body
    def rows(self, b, K=None):
        """(ways, [[2 carried, 1 free, 0 not there]] rows along the long way, step). K: the carried columns"""
        K = self.held(b) if K is None else K; c = self.c; d = b.way; e = -d[1], d[0]; n, m = max(1, int(round(b.long / c))), max(1, int(round(b.wide / c))); at = lambda i, j: (b.mid[0] + d[0] * (i + .5 - n / 2.0) * c + e[0] * (j + .5 - m / 2.0) * c, b.mid[1] + d[1] * (i + .5 - n / 2.0) * c + e[1] * (j + .5 - m / 2.0) * c)
        cells = b.cells; return [[(lambda k: 0 if k not in cells else 2 if k in K else 1)(self.cell(*at(i, j))) for i in range(n)] for j in range(m)], at

    def spread(self, b):
        """(clear span, overhang, what stands behind the overhang, share of it that is free), metres"""
        R, at = self.rows(b); n, m, c = len(R[0]), len(R), self.c; W = [[None] * n for _ in range(m)]
        def runs(row, put):
            i = 0
            while i < len(row):
                if not row[i]: i += 1; continue
                j = i
                while j < len(row) and row[j]: j += 1
                S = [k for k in range(i, j) if row[k] == 2]; a = i
                for s in S + [None]:
                    z = j if s is None else s
                    if z > a: put(a, z, (z - a) * c, bool(a > i and s is not None), len(S), (j - i) * c)
                    a = z + 1
                i = j
        free = 0
        def mark(row, cellset):
            def put(a, z, l, both, held, whole):
                for k in range(a, z): cellset(k, ('s', l, whole) if both else ('o', l, whole) if held else None)
            runs(row, put)
        U = [[None] * n for _ in range(m)]; V = [[None] * n for _ in range(m)]
        for j in range(m): mark(R[j], lambda k, x, j=j: U[j].__setitem__(k, x))
        for i in range(n): mark([R[j][i] for j in range(m)], lambda k, x, i=i: V[k].__setitem__(i, x))
        far = 1e9; D = [[0.0 if x == 2 else far for x in r] for r in R]; q = math.sqrt(2)         # how far the nearest carried column is
        for J, I, w in ((range(m), range(n), -1), (range(m - 1, -1, -1), range(n - 1, -1, -1), 1)):
            for j in J:
                for i in I:
                    d = D[j][i]
                    if d:
                        if 0 <= i + w < n: d = min(d, D[j][i + w] + 1)
                        if 0 <= j + w < m:
                            E = D[j + w]; d = min(d, E[i] + 1)
                            if i: d = min(d, E[i - 1] + q)
                            if i < n - 1: d = min(d, E[i + 1] + q)
                        D[j][i] = d
        span, over, back = 0.0, 0.0, 0.0; H = hull([self.xz(k) for k in self.held(b) if k in b.cells])
        for j in range(m):
            for i in range(n):
                if R[j][i] != 1: continue
                free += 1; X = [x for x in (U[j][i], V[j][i]) if x]; s = [x for x in X if x[0] == 's']; d = D[j][i] * c
                if s: span = max(span, min(min(x[1] for x in s), 2.83 * d + c))
                elif d < far * c:
                    out = -inside(H, at(i, j))
                    if out < .5 * c: span = max(span, 1.41 * d)                                    # carried in neither way: a floor on four posts
                    elif min(d, out) > over: over = min(d, out); back = max(c, (max(X, key=lambda x: x[2])[2] if X else b.long) - over, self._behind(b, H, at(i, j)))
        return span, over, back, free / float(max(1, sum(1 for r in R for x in r if x)))

    def _behind(self, b, H, p):
        """how far b goes on behind the support, straight in from the side of it that p lies off: the corner of a plank is held down by the plank's length, not by its breadth"""
        if len(H) < 3: return 0.0
        E = [((q[1] - a[1]) / l, (a[0] - q[0]) / l, a) for a, q in zip(H, H[1:] + H[:1]) for l in (max(1e-9, math.dist(a, q)),)]; x, z, a = max(E, key=lambda e: e[0] * (p[0] - e[2][0]) + e[1] * (p[1] - e[2][1]))
        w = b.way; reach = abs(x * w[0] + z * w[1]) * b.long / 2 + abs(z * w[0] - x * w[1]) * b.wide / 2; return x * a[0] + z * a[1] - (x * b.mid[0] + z * b.mid[1] - reach)

    def _exact(self, b, step=.01):
        """a beam's middle line, to a centimetre: (clear spans, bearing of each end or None where it is joined, overhangs)"""
        rests = [o for o in b.by if o in b.under]; R, _ = self.rows(b); row = R[len(R) // 2]; d, l = b.way, b.long; up = [s for o in rests for s in o.solids]
        def on(u):
            x, z = b.mid[0] + d[0] * u, b.mid[1] + d[1] * u; own = [q for s in b.solids for q in s.ray(x, z)]
            if not own: return None
            y = min(q[0] for q in own); return y <= FOOT and self.on == 'ground' or any(p < y - 1e-4 and q >= y - GAP for s in up for p, q in s.ray(x, z))
        n = max(2, int(l / step)) if l < 4 else max(2, int(l / .02)); step = l / n; Q = [on(-l / 2 + (k + .5) * step) for k in range(n)]
        while Q and Q[0] is None: Q.pop(0)
        while Q and Q[-1] is None: Q.pop()
        def end(q, r):
            k = next((i for i, x in enumerate(q) if x), None); a = next((i for i, x in enumerate(r) if x == 2), None)
            if k is None or k * step > 2 * self.c + .02: return None, (a if a is not None else 0) * self.c
            z = k
            while z < len(q) and q[z]: z += 1
            return (z - k) * step, k * step
        r = [x for x in row if x]; return end(Q, r), end(Q[::-1], r[::-1])

    def depth(self, b):
        """how deep a beam or a floor is between its supports, square to its slope; and the slope in degrees"""
        if not self.built and all(s.shape == 'panel_box' for s in b.solids): return b.hi[1] - b.lo[1], 0.0                       # a cabinet's back and fronts carry it as one deep girder, not its floor board alone
        K = self.held(b); L = [v for k, v in b.cells.items() if k not in K] or list(b.cells.values()); T = sorted(v[0][1] - v[0][0] for v in L)
        if not T: return max(.01, b.hi[1] - b.lo[1]), 0.0
        c = lambda s: next((v for v in (b.cells.get(self.cell(b.mid[0] + b.way[0] * s * b.long * .4, b.mid[1] + b.way[1] * s * b.long * .4)),) if v), None); a, z = c(-1), c(1); a = math.atan2(abs(z[0][0] - a[0][0]), .8 * b.long) if a and z and b.long > 1e-3 else 0.0
        round_ = b.main.data.get('width_m') or 0 if not self.built and len(b.solids) == 1 and b.main.shape == 'bent_rod' else 0              # columns through a round pole are shorter at its sides: it is never less deep than thick
        return max(1e-3, round_, T[len(T) // 2] * math.cos(a)), math.degrees(a)

    def _limit(self, b, table, cls): over = next((s.given[table.rstrip('s')] for s in b.solids if s.given.get(table.rstrip('s'))), None); return RULES[table][over or cls]

    def _spans(self, b):
        fam, grp, role = b.family, b.group, b.role; span, over, back, free = self.spread(b); deep, slope = self.depth(b); up = 1 / max(.2, math.cos(math.radians(slope))); stone = fam == 'masonry'; bar = role in ('beam', 'stair') or role in ('body',) and b.long > 3 * b.wide
        if role == 'body' and not bar: return
        if role == 'beam' and slope > 20: span *= up
        tilted = role == 'beam' and slope > 20 and len(set(b.under) | set(b.beside) | {o for o in self.B if b in o.under}) > 1               # a brace, or a rafter against its ridge
        if tilted: over = 0.0
        if role == 'beam' and b.how in ('on', 'by') and slope <= 20 and self.built:      # a chair's rails are glued into their posts
            ends = self._exact(b); real = [e for e in ends if e[0] is not None]; L = RULES['bearing']['stone' if stone else 'timber']
            for e in real:
                if e[0] < L['p'] - .006 and free > .3: self.say('bearing', b, e[0], L, 'its end lies %s m on what carries it', unit=' m', less=True, most=1 if any(o in b.beside and self._joins(b, o) for o in b.by) else 2); break
            if len(real) == 2: over = min(over, max(e[1] for e in real)) if max(e[1] for e in real) < .03 else over
        load = [(o, w) for o, w in self.on_top[b]]; wall_on = any(o.role == 'wall' and len(o.under.get(b, ())) * self.c ** 2 > .4 * b.long * b.wide for o, _ in load); bridge = self.cls == 'bridge' and role in ('floor', 'beam')
        if role == 'roof':
            cls = max([OURS['roof_span']['masonry' if stone else 'membrane' if grp == 'membrane' else '']] + [c for c in self.system['spans'] if _kin(c) != 'masonry' and not stone], key=lambda c: RULES['spans'][c]['p'])
            if bridge: cls = 'timber_beam'
        elif role == 'wall': cls = 'stone_arch_bridge' if stone and any(isinstance(o, dict) and (o.get('head') or 'flat') != 'flat' and (o.get('width_m') or 0) > .7 * span for s in b.solids for o in s.data.get('openings') or []) else None
        elif role in ('floor', 'top', 'stair'): cls = (OURS['deck'].get(grp) or OURS['beam'].get(grp) or OURS['deck']['timber'])[0]
        else: cls = (OURS['beam'].get(grp) or OURS['beam']['timber'])[0]; cls = 'timber_lintel' if cls == 'timber_beam' and wall_on and not self.system['spans'] else max([cls] + [c for c in self.system['spans'] if _kin(c) == fam], key=lambda c: RULES['spans'][c]['p'])
        what = {'roof': 'it spans %s m with nothing under it', 'floor': 'it spans %s m', 'top': 'it spans %s m', 'wall': 'it goes %s m over an opening with nothing under it'}.get(role, 'its clear span is %s m'); fix = None
        if span > .3:
            if bridge and OURS['deck_bridge'].get(grp): lim = RULES['bridges'][OURS['deck_bridge'][grp]]
            else: lim = self._limit(b, 'spans', cls) if cls else OURS['wall_over_gap'] if stone else RULES['spans']['log_wall']
            hit = self.say('span', b, span, lim, what, fix, ' m')
            if role != 'roof' and role != 'wall' and self.kind not in ('item',):
                r = (OURS['deck'].get(grp) if role in ('floor', 'top') else None) or OURS['beam'].get(grp) or OURS['beam']['timber']; key = r[1]
                if key == 'stone': key = 'stone_loaded' if sum(w for _, w in load) > b.kg else 'stone_unloaded'
                lim = RULES['span_to_depth'][key]
                if role == 'beam' and not self.built and not stone and sum(w for _, w in load) < .2 * b.kg: lim = dict(lim, **{x: 2 * lim[x] for x in 'psx'})  # a tie or a brace of a table bears itself alone: a rod of oak 3.5 cm deep and 1.7 m long sags under 1 mm by its own weight. A top, a seat or a shelf is empty only until it is used
                bad = not hit or hit.grade != 'impossible'
                if bad and role != 'stair': self.say('depth', b, span / deep, lim, 'its span of %s m is %%s times its depth of %s m' % (_n(span), _n(deep)), 'make it %s m deep, add a post%s' % (_n(max(.01, math.ceil(100 * span / lim['p']) / 100.0)), ', or use an arch' if stone else ', or show the joists under it' if role == 'floor' else ''), most=1 if role == 'floor' and fam == 'timber' and self.built else 2)
                M = RULES['materials'][b.mat].get('bend_stress')
                if M and bar and role == 'beam' and bad:
                    q = b.kg * span / max(span, b.long); D = RULES['materials']
                    for o, w in load:
                        if o.role == 'wall' and len(o.by) > 1: t = min(s.thick or s.wide for s in o.solids); w = min(w, D[o.mat]['density_use'] * t * span * span / 4)
                        q += w * min(1.0, span / max(span, b.long - 2 * over))
                    s = .75 * q * G * span / (max(.01, b.wide) * deep ** 2) / 1e6; self.say('bending', b, s, M, 'it bends under %s kg: %%s MPa over %s m' % (_n(q), _n(span)), unit=' MPa')
        if role in ('floor', 'top') and not self.built and b.rank and over > .12 and not any(o in b.under for o in b.by): self.say('overhang', b, over, RULES['overhangs'][OURS['overhang']['furniture']], 'it is held by its side alone and reaches %s m from there', 'let its other end meet something too, or put a bracket or a leg under it', ' m')
        if over > .12 and self.on != 'neighbours' and self.built:
            o = OURS['overhang']; k = o['roof'] if role == 'roof' else None; brace = any(x.role == 'beam' and 20 < self.depth(x)[1] < 75 and x in b.by for x in self.B); cls = k or (o['stone'] if stone and role in ('floor', 'beam') else o['wall'] if role in ('floor', 'wall') else o['beam'])
            if brace and role in ('floor', 'roof', 'wall'): cls = 'strut'
            hit = self.say('overhang', b, over, self._limit(b, 'overhangs', cls), 'it reaches %s m past what holds it', unit=' m')
            if (role in ('beam', 'floor', 'top', 'stair')) and not (hit and hit.grade == 'impossible'):
                r = over / max(back, 1e-3); lim = RULES['overhang_ratio']['back_span']
                if role != 'floor' or r > lim['s']:
                    held = any(x.role == 'wall' for x, _ in load) or b.how == 'by' and over < .5
                    self.say('overhang', b, r, lim, 'its free end of %s m is %%s times what lies behind its support' % _n(over), most=1 if held and r < 2 else 2)

    # -------------------------------------------------------------- arches, vaults, domes
    def _arch(self, b):
        D = b.main.data; c = self.c; K = self.held(b); R, at = self.rows(b, set()); n, m = len(R[0]), len(R); low = lambda i, j: (lambda k: b.cells[k][0] + (k in K,) if k in b.cells else None)(self.cell(*at(i, j)))
        def measure(P):
            """one line of (lowest, top) through it: (span, rise, crown thickness, springing, first and last free step)"""
            Y = [(k, v) for k, v in enumerate(P) if v]
            if len(Y) < 4: return None
            foot = min(v[0] for _, v in Y); crown = max(range(len(Y)), key=lambda q: (Y[q][1][0], -abs(q - len(Y) / 2.0))); a = z = crown
            while a > 0 and Y[a - 1][1][0] > foot + .06 and not Y[a - 1][1][2]: a -= 1
            while z < len(Y) - 1 and Y[z + 1][1][0] > foot + .06 and not Y[z + 1][1][2]: z += 1
            if a == 0 and z == len(Y) - 1: a, z = 0, len(Y) - 1
            top = Y[crown][1]; spring = min(Y[a][1][0], Y[z][1][0]); lowest = foot if spring - foot < .35 * max(.1, (z - a + 1) * c) or spring - foot < .45 else spring
            return (z - a + 1) * c, top[0] - lowest, min(v[1] - v[0] for _, v in Y[a:z + 1]), lowest, Y[a][0], Y[z][0]
        u, v = measure([low(i, m // 2) for i in range(n)]), measure([low(n // 2, j) for j in range(m)]); arched = lambda x: x and x[1] > .08 * x[0] and x[0] > max(.3, .35 * (n if x is u else m) * c); kind = (D.get('kind') or {'dome': 'dome', 'vault': 'vault'}.get(D.get('part'))) or ('dome' if arched(u) and arched(v) and b.wide > .6 * b.long else 'arch'); ways = [x for x in (('u', u), ('v', v)) if arched(x[1])]
        if not ways:                                         # drawn flat: a lintel
            if b.rank: b.role = 'beam'; self._spans(b); b.role = 'arch'
            return
        way, (span, rise, ring, spring, i0, i1) = max(ways, key=lambda x: x[1][1]) if kind != 'dome' else ways[0]; span, rise, ring = float(D.get('span_m') or span), float(D.get('rise_m') or rise), float(D.get('ring_m') or ring); deep = b.wide if way == 'u' else b.long
        cls = 'brick_or_stone_dome' if kind == 'dome' else 'barrel_vault' if kind == 'vault' or deep > max(2.5, .8 * span) and self.cls != 'bridge' else 'stone_arch_bridge'
        if b.family == 'timber': cls = 'bent_pole_arch'
        self.say('span', b, span, self._limit(b, 'spans', cls), 'it spans %s m', unit=' m')
        if b.family not in ('masonry', 'timber'): return        # lead or cloth over ribs that nobody draws
        if kind == 'dome': self.say('arch_ring', b, span / ring, RULES['arches']['dome_shell'], 'its %s m are %%s times its shell of %s m' % (_n(span), _n(ring)))
        else:
            half = [low(i, m // 2) for i in range(i0, i1 + 1)] if way == 'u' else [low(n // 2, j) for j in range(i0, i1 + 1)]; q = half[len(half) // 6]; self.say('arch_ring', b, span / ring, RULES['arches']['ring_filled' if q and q[1] - q[0] > 1.6 * ring else 'ring_bare'], 'its span of %s m is %%s times its ring of %s m' % (_n(span), _n(ring))); self.say('arch_rise', b, span / rise, RULES['arches']['span_to_rise'], 'its span is %s times its rise')
        if spring <= .3 or b.family != 'masonry' or self.kind == 'kit': return
        tie = any(o.role in ('beam', 'floor') and abs((o.lo[1] + o.hi[1]) / 2 - spring) < .3 * rise + .4 and o.long > .9 * span and (o in b.beside or b in o.under or any(x in o.by for x in b.by)) and abs((o.way[0] * b.way[0] + o.way[1] * b.way[1]) if way == 'u' else (o.way[1] * b.way[0] - o.way[0] * b.way[1])) > .9 for o in self.B)
        if tie or D.get('tie'): return
        worst = None
        for w, x in ((way, (i0, i1)),) if kind != 'dome' else [(k, q[4:6]) for k, q in ways]:
            for e, s in ((x[0], -1), (x[1], 1)):
                k, gap, share = e, 0, False; y = spring - .08; mass = 0.0
                while mass < span:
                    k += s; p = at(k, m // 2) if w == 'u' else at(n // 2, k); hit = [i for lo, hi, i in self.all.get(self.cell(*p), ()) if lo <= y <= hi or self.S[i] in b.solids and lo <= y + .3]
                    if not hit: break
                    mass += c; share = share or any(o is not b and o.role == 'arch' and self.S[i] in o.solids for i in hit for o in self.B)
                below = [o for o in b.by if any(self.S[i] in o.solids for i in hit)] if hit else []; share = share or mass < span and any(o is not b and o.role == 'arch' and abs(o.low - b.low) < .5 and set(o.by) & set(b.by) and _beyond(o, at(e, m // 2) if w == 'u' else at(n // 2, e), b.mid) for o in self.B)
                cl = 'dome_wall' if kind == 'dome' else 'side_mass_between' if share else 'side_mass_end'; lim = RULES['arches'][cl]; r = mass / span
                if worst is None or r / lim['p'] < worst[0]: worst = (r / lim['p'], r, lim, mass)
        self.say('thrust', b, worst[1], worst[2], 'it pushes outward, and beside it stand %s m: %%s of its span' % _n(worst[3]), less=True)

    # -------------------------------------------------------------- posts, walls, roofs
    def _post(self, b):
        z = b.main; h = b.hi[1] - max(0.0, b.low); y = max(0.0, b.low) + .5 * h; K = [self.xz(k) for k, v in b.cells.items() if any(p <= y <= q for p, q in v)]; w = z.data.get('width_m') or (tight(K)[3] + self.c * .9 if len(K) > 3 else 0) ; w = min(z.wide, w) if w and h > 1.5 * z.wide and self.depth(b)[1] < 1 else z.thick or w or z.wide; lean = math.hypot(z.size[0] - w, z.size[2] - w) > .4 * h
        if h < .02 or lean and b.role == 'post' and not self.on_top[b]: return
        Y = [max(0.0, b.low)] + sorted(o.hi[1] for o in b.beside if o.role in ('beam', 'wall', 'floor') and o.rank is not None and b not in o.by and b.low + .2 < o.hi[1] < b.hi[1]) + [b.hi[1]]; free = max(q - p for p, q in zip(Y, Y[1:]))
        cls = OURS['column'].get(b.group, 'timber'); lim = RULES['columns'][cls]
        if self.on_top[b] or b.family == 'masonry': self.say('column', b, free / max(w, 1e-3), lim, 'it is %s m high, %%s times its width of %s m' % (_n(free), _n(w)), 'make it %s m wide, or shorter' % _n(math.ceil(100 * free / lim['p']) / 100.0))
        c = OURS['crush'].get(b.group)
        if c and self.built and b.load > .2 * b.kg: a = b.kg / RULES['materials'][b.mat]['density_use'] / h; self.say('crush', b, (b.kg + b.load) * G / max(1e-4, a) / 1e6, c, '%s kg stand on it: %%s MPa' % _n(b.load), unit=' MPa')

    def _wall(self, b):
        if b.main.data.get('closed') and b.long < 2: return     # a chimney: tower() judges it
        if b.main.wall is None and b.family not in ('masonry', 'timber'): return
        high = max([s.hi[1] for s in b.solids if not (s.data.get('closed') and s.long < 2)] or [b.hi[1]])          # a chimney in the wall is no wall
        cross = [o for o in self.B if o is not b and (o in b.beside or b in o.beside)]; runs = [(s, a, z, t) for s in b.solids for a, z, t in s.segments()]; props = [o for o in cross if o.role in ('wall', 'post', 'foot', 'arch', 'body') and o.rank is not None and o.hi[1] > b.low + .4 * (high - b.low)]; worst = None
        G = self._courses(b); low, high = max(G[0].low, 0.0) if self.on == 'ground' else G[0].low, max(high, G[-1].hi[1] if G[-1] is not b else high)
        L = sorted({(round(y, 2), round(o.hi[1] if o.hi[1] - y < .6 else y, 2)) for g in G for o in self.B if o.role in ('floor', 'roof', 'beam', 'arch') and (o.role != 'beam' or o.long > .7 * g.wide and (g.wide > 3 * (g.main.thick or g.wide) or abs(o.way[0] * g.way[0] + o.way[1] * g.way[1]) < .7)) and (o in g.beside or g in o.by or g in o.under) for y in (o.low if g in o.under else (o.lo[1] + o.hi[1]) / 2,) if low + .5 < y}); last = max([t for _, t in L] or [low]); L = sorted({y for y, _ in L}); held = bool(self.on != 'ground' or L and last > high - max([s.hi[1] for s in G[-1].solids], default=high) + max([self._level(s) for s in G[-1].solids], default=high) - PARAPET - .1 or any(G[-1] in o.under for o in self.B if o.role in ('roof', 'floor', 'wall')))
        Y = [low] + [y for y in L if y < high - .3] + [high]; tall = max([q - p for p, q in zip(Y, Y[1:]) if min(q, b.hi[1]) - max(p, b.low) > .05] or [high - low]); rail = bool(L) and last < b.low + .3 and held          # rail: all of it is parapet, over the last floor
        for s, a, z, t in runs:
            d = math.dist(a, z)
            if d < 1.2 * t or t < .005: continue
            w = (z[0] - a[0]) / d, (z[1] - a[1]) / d; line = [(min(q), max(q)) for q in [[(p[0] - a[0]) * w[0] + (p[1] - a[1]) * w[1] for p in r[1:3]] for r in runs if abs((r[2][0] - r[1][0]) * w[1] - (r[2][1] - r[1][1]) * w[0]) < .1 * math.dist(r[1], r[2]) and max(abs((p[0] - a[0]) * w[1] - (p[1] - a[1]) * w[0]) for p in r[1:3]) < max(t, .3)]]; lo, hi = 0.0, d
            for _ in line:
                for p, q in line:
                    if p <= hi + .2 and q >= lo - .2: lo, hi = min(lo, p), max(hi, q)
            stop = []                                        # where something square to it, or a post, holds it upright
            for r in runs:
                if abs((r[2][0] - r[1][0]) * w[0] + (r[2][1] - r[1][1]) * w[1]) < .7 * math.dist(r[1], r[2]) and math.dist(r[1], r[2]) > 1.5 * t:
                    e = min((_seg(a, z, p) for p in r[1:3])); g = min(r[1:3], key=lambda p: _seg((a[0] + w[0] * lo, a[1] + w[1] * lo), (a[0] + w[0] * hi, a[1] + w[1] * hi), p)); f = _seg((a[0] + w[0] * lo, a[1] + w[1] * lo), (a[0] + w[0] * hi, a[1] + w[1] * hi), g)
                    if f < t + r[3] + .1: stop.append((g[0] - a[0]) * w[0] + (g[1] - a[1]) * w[1])
            for o in props:
                out = max((abs((x - a[0]) * w[1] - (y - a[1]) * w[0]) for x, y in ((p[0], p[2]) for s_ in o.solids for p in s_.P)), default=0)
                if out > 1.2 * t:
                    g = [(x - a[0]) * w[0] + (y - a[1]) * w[1] for x, y in (self.xz(k) for k in o.beside.get(b, ()))]
                    if g: stop.append(sum(g) / len(g))
            stop = sorted(max(lo, min(hi, q)) for q in stop)
            if self.kind == 'kit': stop = [lo] + stop + [hi]
            ends = [lo] + stop + [hi]; gap = max([(q - p) * (1 if p in stop and q in stop else 2) for p, q in zip(ends, ends[1:]) if q - p > .05] or [hi - lo]); cl = s.wall or ('timber_frame' if b.family == 'timber' else 'dressed_stone'); lim = RULES['walls'][cl]; free = not stop and not held; k = .5 if free else 1.0; mine = tall
            if len(b.solids) > 1 and G[-1] is b: top = self._level(s); mine = max([min(q, top) - p for p, q in zip(Y, Y[1:]) if p < top - .05] or [0.0])          # walls that touch are one body: each is as high as itself, not as its tallest neighbour
            e = min(mine, 1.25 * gap) if stop else mine; r = e / t / k
            if worst is None or r / lim['p'] > worst[0]: worst = (r / lim['p'], r, lim, s, t, e, free)
            if self.built and self.on == 'ground' and not rail and (high - low if len(G) > 1 else self._level(s) - max(low, s.lo[1])) > PARAPET: self.say('wall_length', b, (hi - lo if not stop else min(gap, hi - lo)) / t, dict(OURS['inline']['wall_length'], **({'p': OURS['inline']['wall_length']['s']} if held else {})), 'it runs %s m without a cross wall, %%s times its thickness of %s m' % (_n(min(gap, hi - lo) if stop else hi - lo), _n(t)), name=s.name) if not any(f.test == 'wall_length' and f.piece in {x.name for x in b.solids} for f in self.F) and b.family == 'masonry' else None
        if worst: _, r, lim, s, t, e, free = worst; self.say('wall', b, r, lim, 'it is %s m high between what holds it%s, %%s times its thickness of %s m' % (_n(e), ' and stands alone, which counts double' if free else '', _n(t)), 'make it %s m thick, or add %s' % (_n(math.ceil(20 * e / lim['p'] / (.5 if free else 1)) / 20.0), 'a cross wall or a buttress'), name=s.name)
        for s in b.solids: self._openings(b, s)

    @staticmethod
    def _level(s):
        """how high a wall is on the whole: merlons stand apart, each on its own foot, and make no taller wall of the breast they stand on. Never more than .6 m under its tips"""
        T = [v[-1][1] for v in s.cells.values()] if getattr(s, 'cells', None) else []; return max(sum(T) / len(T), s.hi[1] - .6) if T else s.hi[1]

    def _courses(self, b):
        """the walls of one thickness, or nearly, that lie on each other with no floor between: as tall as all of them, however many pieces it was drawn in. Lowest first"""
        def joint(u, o):                                     # u on o
            if o.role != 'wall' or o.family != b.family or len(u.under.get(o, ())) < .6 * max(len(u.cells), len(o.cells)): return False
            y = u.low; return not any(f.role in ('floor', 'roof') and f.lo[1] - .4 < y < f.hi[1] + .4 and (f in u.beside or f in o.beside or u in f.under or o in f.under or f in u.under) for f in self.B)
        G = [b]
        for _ in range(20):
            o = next((o for o in G[0].under if o not in G and joint(G[0], o)), None)
            if o: G.insert(0, o)
            u = next((u for u in self.B if u not in G and u.role == 'wall' and G[-1] in u.under and joint(u, G[-1])), None)
            if u: G.append(u)
            if not o and not u: break
        return G

    def _openings(self, b, s):
        O = s.data.get('openings') or []; segs = s.segments(); by = {}
        for o in O:
            if not isinstance(o, dict): continue
            if o.get('at') and o.get('width_m') and int(o.get('side', 0)) < len(segs):                       # a wall of str_shapes.py: its foot's middle, in the piece's space
                p, q, _ = segs[int(o.get('side', 0))]; e = s.place(o['at']) if s.place else o['at']; l = math.dist(p, q) or 1; o = dict(o, size_m=[o['width_m'], o['height_m']], at_m=((e[0] - p[0]) * (q[0] - p[0]) + (e[2] - p[1]) * (q[1] - p[1])) / l - o['width_m'] / 2)
            if o.get('size_m') and o.get('at_m') is not None: by.setdefault(int(o.get('side', 0)), []).append((float(o['at_m']), float(o['size_m'][0]), o))
        def rows(L):
            """[(width that openings take, those openings)]: the ones side by side, and those with so little wall between that no load gets round (under half a width, as it spreads at 45 degrees).
            What stands over one another takes the same piece of wall, once"""
            S = [(x, w, float(o['sill_m'] if o.get('sill_m') is not None else (o.get('at') or (0, 0, 0))[1]), float(o['size_m'][1]), (x, w, o)) for x, w, o in L]; out = []
            for x, w, y, h, me in S:
                R = [q for q in S if max(y, q[2]) - min(y + h, q[2] + q[3]) < (0.0 if x < q[0] + q[1] and q[0] < x + w else .5 * min(w, q[1]))]; use, end = 0.0, -9e9
                for a, z in sorted((q[0], q[0] + q[1]) for q in R): use += max(0.0, z - max(a, end)); end = max(end, z)
                out.append((use, [q[4] for q in R]))
            return out
        arched = lambda L: str(max(L, key=lambda x: x[1])[2].get('head') or max(L, key=lambda x: x[1])[2].get('top') or max(L, key=lambda x: x[1])[2].get('shape') or 'flat') not in ('flat', 'rect', 'square')
        if s.data.get('closed') and len(segs) > 8:              # a round wall: its facets are no sides
            L = [(x + sum(math.dist(p, q) for p, q, _ in segs[:i]), w, o) for i, v in by.items() for x, w, o in v]
            if L and b.family == 'masonry': self.say('openings', b, max(u for u, _ in rows(L)) / sum(math.dist(p, q) for p, q, _ in segs) * (3 if len(L) == 1 else 1.5), RULES['openings']['share_rubble_or_earth' if s.wall in ('rubble', 'earth', 'dry_stone') else 'share_brick_or_ashlar'], 'openings take %s of the half they are in', name=s.name, most=1)
            by = {}
        for side, L in by.items():
            if side >= len(segs) or b.family != 'masonry': continue
            l = math.dist(*segs[side][:2]); L.sort(key=lambda x: x[:2]); T = RULES['openings']; wide = max(L, key=lambda x: x[1]); arch = arched(L); n = '%s side %d' % (s.name, side)
            use, lim = max(((u, OURS['inline']['arcade'] if arched(r) else T['share_rubble_or_earth' if s.wall in ('rubble', 'earth', 'dry_stone') else 'share_brick_or_ashlar']) for u, r in rows(L)), key=lambda x: x[0] / x[1]['p'])
            self.say('openings', b, use / l, lim, 'openings take %%s of its side %d' % side, name=n, most=1)
            if (self.kind != 'kit' or len(segs) > 1) and not any(o.role == 'post' for o in b.by): self.say('openings', b, min([L[0][0] if L[0][0] >= 0 else 9] + [l - x - w for x, w, _ in L]), T['corner_distance'], 'an opening is %%s m from the corner of side %d' % side, unit=' m', less=True, name=n)
            if not arch: self.say('span', b, wide[1], OURS['wall_over_gap'] if wide[1] > 1.6 else {'p': 1.6, 's': 3, 'x': 5}, 'it goes %%s m flat over an opening in side %d' % side, 'arch it, or show a deep lintel', ' m', most=1 if wide[1] < 5 else 2, name=n)

    def _roof(self, b):
        A = {}; tot = 0.0; T = [t for s in b.solids for t in s.tris]
        for a, _, _, n, *_ in T:
            l = _len(n)
            if n[1] > .05 * l: k = math.degrees(math.acos(min(1.0, n[1] / l))); A[round(k / 3)] = A.get(round(k / 3), 0) + l; tot += l
        if not A or tot < 2: return
        big = max(A, key=A.get); w = [(k, A[k]) for k in (big - 1, big, big + 1) if k in A]; pitch = 3 * sum(k * a for k, a in w) / sum(a for _, a in w); cov = b.main.cover
        if cov == 'tile': cov = 'barrel_tile' if pitch < OURS['tile_low_deg'] else 'plain_tile'
        R = RULES['roof_pitch'].get(cov or '')
        if R and not (pitch < 4 and (cov == 'boards' or b.family == 'masonry' or b.main.data.get('type') == 'flat')):
            p, s = R['p'], R['s']
            if not p[0] - 1.6 <= pitch <= p[1] + 1.6: out = not s[0] - 1.6 <= pitch <= s[1] + 1.6; self.F.append(Finding('pitch', b.name, pitch, [p, s], '%s (%s): its pitch is %.0f degrees; usual %s to %s, seen from %s to %s. %s' % (b.name, RULES['materials'][b.mat]['name'].lower(), pitch, *p, *s, OURS['tests']['pitch']['fix'].capitalize()), 3, GRADES[2 if out else 1]))
        if pitch < 12 or self.kind == 'kit' or self.system['spans'] and self.o.get('system') not in ('stone_wall', 'brick_wall', 'earth_wall', 'ashlar_box'): return
        span = self.spread(b)[0]; walls = [o for o in b.by if o.role in ('wall', 'post')]
        if span < 2 or b.family == 'masonry' or b.group == 'membrane': return
        tie = any(o.role in ('beam', 'floor') and o.long > .8 * span and o.rank is not None and b.low - 1.0 < (o.lo[1] + o.hi[1]) / 2 < b.low + .6 * (b.hi[1] - b.low) and (len(o.by) > 1 or any(x.long > span * .8 for x in o.by)) for o in self.B); ridge = any(o.role == 'post' and o.hi[1] > b.low + .7 * (b.hi[1] - b.low) for o in self.B)
        gable = any(o.role == 'wall' and o.hi[1] > b.low + .6 * (b.hi[1] - b.low) for o in walls); lone = len({round(math.degrees(math.atan2(n[0], n[2])) / 40) for _, _, _, n, *_ in T if n[1] > .2 * _len(n)}) < 2
        if not (tie or ridge or gable or lone or pitch >= 45 and span <= 5): self.flat('roof_push', b, 'its slopes of %.0f degrees push the walls apart over %s m, and no tie is seen' % (pitch, _n(span)), 1)

    # -------------------------------------------------------------- does it fall over
    def _balance(self, b):
        alone = [o for o in b.by if o in b.beside and o not in b.under and self._joins(b, o)] if b.rank else []
        if alone or b.rank and b.how in ('hangs', 'by') or any(len(o.by) > 1 or o.how == 'by' for o, _ in self.on_top[b]) or b.weak and b.kg < OURS['light_kg'] or b.role == 'beam' and self.depth(b)[1] > 20: return
        if b.role == 'stair' and any(o.hi[1] > b.hi[1] - .6 for o in b.by) and any(o.hi[1] < b.lo[1] + .6 for o in b.by): return      # nailed at its head and standing on its foot: a turning flight does not tip
        K = set(b.ground)
        for o in b.by: K |= b.under.get(o, set())
        W = b.kg + b.load
        if not K or W < 1e-6: return
        P = [q for k in K for x, z in (self.xz(k),) for q in ((x - self.c / 2, z - self.c / 2), (x + self.c / 2, z + self.c / 2), (x - self.c / 2, z + self.c / 2), (x + self.c / 2, z - self.c / 2))]; c = ((b.com[0] * b.kg + b.pull[0]) / W, (b.com[2] * b.kg + b.pull[1]) / W); r = off_centre(hull(P), c)
        if any(f.test == 'overhang' and f.piece == b.name and f.grade == 'impossible' for f in self.F): return
        self.say('balance', b, r, OURS['inline']['balance'], 'the weight on its foot stands %s of the way from the middle to the edge', most=1 if r <= 1 else 2)

    def _whole(self):
        """each group of things that touch, as one: over its feet, and not too slim"""
        up = {b: b for b in self.B}
        def find(a):
            while up[a] is not a: a = up[a]
            return a
        for b in self.B:
            for o in list(b.by): up[find(b)] = find(o)
            for o in b.beside if self.built else list(b.beside) + list(b.under):                   # a lamp's stem ends in its foot, a hand over the ground: both count as standing on it
                if b.rank == 0 == o.rank: up[find(b)] = find(o)
        G = {}
        for b in self.B:
            if b.rank is not None: G.setdefault(find(b), []).append(b)
        self.tip = None
        for L in G.values():
            kg = sum(b.kg for b in L)
            if kg < 1e-6 or not any(b.ground for b in L): continue
            c = [sum(b.com[j] * b.kg for b in L) / kg for j in range(3)]; h = self.c / 2; P = [q for b in L for k in b.ground for x, z in (self.xz(k),) for q in ((x - h, z - h), (x + h, z + h), (x - h, z + h), (x + h, z - h))]; H = hull(P); r = off_centre(H, (c[0], c[2])); b = max(L, key=lambda b: b.kg); d = math.degrees(math.atan2(inside(H, (c[0], c[2])), max(.01, c[1])))
            if kg > .3 * sum(b.kg for b in self.B): self.tip = min(d, self.tip if self.tip is not None else 90)
            if not any(f.test == 'balance' and f.piece in {x.name for x in L} for f in self.F): self.say('balance', b, r, OURS['inline']['balance'], 'all that stands with it is %s of the way from the middle of its feet to their edge', most=1 if r <= 1 else 2)
            if self.built and self.cls != 'bridge':
                W = [x for x in L if x.role in ('wall', 'post', 'body', 'arch', 'foot') and x.family in ('masonry', 'timber') and x.kg > .02 * kg]
                if W:
                    top = max(x.hi[1] for x in W); m = max(W, key=lambda x: x.kg); wide = tight(hull(P))[3]; alone = len(W) == 1 and m.role == 'wall' and len(m.main.segments()) == 1 and len(m.solids) == 1
                    if not alone and m.role != 'post' and top > 3: self.say('tower', m, top / max(.05, wide), RULES['towers']['timber_tower' if m.family == 'timber' else 'bell_or_watch' if self.cls == 'tower' else 'house_or_keep'], 'it is %s m high on a foot %s m wide, %%s times' % (_n(top), _n(wide)))

    def _lean(self, b):
        """how far its middle moves on the way up, of what stands on the ground or on another wall. Walls that make one body are asked one by one: a house with one side falling out keeps its other sides"""
        if b.role not in ('wall', 'post', 'body') or not self.built or b.beside and b.role == 'post': return
        for x in b.solids if len(b.solids) > 1 else [b]: self._leans(x, b)

    def _leans(self, b, whole):
        lo, hi = min(v[0][0] for v in b.cells.values()), b.hi[1]; h = hi - lo; main = b if b is not whole else b.main
        if h < 1.5: return
        def mid(y): K = [self.xz(k) for k, v in b.cells.items() if any(p <= y <= q for p, q in v)]; return tight(K) + (K,) if len(K) > 2 else None
        def both(w):                                         # what leans moves with both its faces; a wing that ends lower, a taper or a broken end moves one, or both apart
            e = [f(p[0] * w[0] + p[1] * w[1] for p in z[4]) - f(p[0] * w[0] + p[1] * w[1] for p in a[4]) for f in (min, max)]; return 0.0 if e[0] * e[1] <= 0 else 2.5 * min(map(abs, e))
        a, z = mid(lo + .1 * h), mid(lo + .5 * h)
        if not a or not z or abs(a[2] - z[2]) > .35 * a[2]: return                     # another outline higher up: a gable, a broken top
        o = (z[0][0] - a[0][0]) * 2.5, (z[0][1] - a[0][1]) * 2.5; l = math.hypot(*o)
        if l < 1.5 * self.c: return
        l = both((o[0] / l, o[1] / l))
        line = b.role == 'wall' and len(main.segments()) == 1 and a[2] > 3 * a[3]
        if line:
            t = main.thick or a[3]; out = both((a[1][1], -a[1][0])) / t
            if out > .1: self.say('lean', b, out, RULES['lean']['wall'], 'its top is out by %s of its thickness')
            return
        d = math.degrees(math.atan2(l, h)); lim = dict(RULES['lean']['timber_frame_degrees' if whole.family == 'timber' else 'masonry_tower_degrees']); slim = h / max(.05, a[3])
        if whole.family == 'masonry' and slim > 4: k = 21 / slim; lim.update(x=k, s=min(lim['s'], k), p=min(lim['p'], k * .4))
        self.say('lean', b, d, lim, 'it leans %s degrees', unit=' degrees')

    def _bracing(self):
        """a frame of posts folds unless something stops it, in both directions of the plan"""
        for b in getattr(self, 'B', []):
            if b.role not in ('roof', 'floor') or b.rank is None or b.low < 1.5: continue
            feet, todo = [], [b]; seen = {b}
            while todo:
                for o in todo.pop().by:
                    if o not in seen: seen.add(o); feet.append(o); todo.append(o)
            posts = [o for o in feet if o.role == 'post' and o.rank == 0]
            if not posts or any(o.rank == 0 and o.role in ('body', 'arch', 'foot') and o.hi[1] > .6 * b.low for o in feet): continue
            near = seen | {o for x in seen for o in x.beside}; e = -b.way[1], b.way[0]; got = [False, False]; stout = min((o.hi[1] - max(0.0, o.low)) / max(.02, o.wide) for o in posts); lim = OURS['inline']['stout_post']
            for o in near:
                if o.role == 'wall' and o.rank is not None:
                    for s in o.solids:
                        for p, q, t in s.segments():
                            l = math.dist(p, q)
                            if l < .6: continue
                            for i, d in enumerate((b.way, e)): got[i] = got[i] or abs((q[0] - p[0]) * d[0] + (q[1] - p[1]) * d[1]) > .6 * l
                elif o.role == 'beam' and 20 < self.depth(o)[1] < 78 and o.rank is not None:
                    for i, d in enumerate((b.way, e)): got[i] = got[i] or abs(o.way[0] * d[0] + o.way[1] * d[1]) > .6
            n = sum(got)
            if n < 2 and stout <= lim['p'] or self.system['spans']: n = 2
            elif n < 2 and stout <= lim['s']: n += 1
            if n < 2: self.say('bracing', b, 2 - n, OURS['inline']['bracing'], 'it stands on %d posts, %.0f times as high as wide, and %%s of the 2 directions have nothing against folding' % (len(posts), stout)); break

    # -------------------------------------------------------------- forgiven
    def _excuse(self):
        self.said = []; B = self.o.get('because') or {}; used, laws = set(), set()
        for f in self.F:
            for key, why in B.items():
                t, _, n = key.partition(':')
                if t != f.test or not (n == f.piece or fnmatch.fnmatchcase(f.piece, n)): continue
                used.add(key); why = why if isinstance(why, dict) else {'why': why}; r = why.get('reason'); R = OURS['reasons'].get(r) if r else None; words = why.get('why') or (RULES['reasons'][r]['show'] if r else '')
                if R and R.get('times') and f.value is not None and isinstance(f.limits[2], (int, float)):
                    less = f.limits[2] < f.limits[0]
                    if (f.value * R['times'] < f.limits[2]) if less else (f.value > f.limits[2] * R['times']): f.text += ' Even %s takes it only %s times as far.' % (r.replace('_', ' '), _n(R['times'])); continue
                f.because = 'because: %s%s' % (r.replace('_', ' ') + ', ' if r else '', words); laws.add(r or words); break
        self.said += ['support.because %r excuses nothing: no such finding%s' % (k, _hint(k, self.F)) for k, w in B.items() if k not in used and not (isinstance(w, dict) and w.get('maybe'))]          # maybe: said by a generator that cannot know the numbers
        if len(laws) > 1: self.said.append('support.because breaks %d laws at once: one broken law a building is believed, more look like carelessness' % len(laws))


def _hint(k, F): n = scenery._near(k, [f.name for f in F]); return n if n else ''
def _kin(c): return 'masonry' if c.startswith('stone') else 'metal' if 'iron' in c or 'steel' in c else 'timber'
def _beyond(o, e, mid): d = e[0] - mid[0], e[1] - mid[1]; return (o.mid[0] - e[0]) * d[0] + (o.mid[1] - e[1]) * d[1] > 0


# ------------------------------------------------------------------ from a species
def solid(name, role, P, T, material='', motif='', thick=None, data=None, shape='', rests=None, place=None, opts=None):
    """a Solid from a mesh and what it is painted with. opts: the species' "support" """
    o = opts or {}; g = {}
    for k, v in (o.get('parts') or {}).items():
        if fnmatch.fnmatchcase(name, k) or fnmatch.fnmatchcase(name.rsplit('/', 1)[-1], k): g.update(v)
    role = g.get('role') or role; m, cover, wall = stands_for(material, motif, role, thick, g.get('material') or (o.get('materials') or {}).get(material)); return Solid(name, role, P, T, m, thick, data, shape, rests, wall, cover, place, g)


def solids(inst, skip=()):
    """what stands there from the start, closed: pieces of nodes that wait to be shown are left out, and of the nodes numbered in skip"""
    d = inst.sp.d; o = d.get('support') or {}; off = {i for i, x in enumerate(inst.nodes) if not x.shown} | set(skip)
    while True:
        more = {i for i, x in enumerate(inst.nodes) if x.parent in off} - off
        if not more: break
        off |= more
    out = []
    for z in inst.pieces:
        T = [t for t, c, (_, n) in zip(z.mesh.T, z.mesh.cut, z.mesh.ink) if not c and (z.node if n is None else n if isinstance(n, int) else inst.node_index(n)) not in off]
        if not T: continue
        use = {}; T = [tuple(use.setdefault(i, len(use)) for i in t) for t in T]; k = z.k; place = None
        if k.get('at') is not None and not k.get('on'):
            def place(p, w=z.place): return _add(w[0], qrot(w[1], (p[0] * w[2] * (-1 if w[3] else 1), p[1] * w[2], p[2] * w[2])))                        # what a builder leaves in data is in the base's space already
        host = k.get('of') or k.get('under') if z.role in ('trim', 'panel') else None
        if host and any(x.id == host for x in inst.pieces): continue                                       # frames, panes and leaves are nailed to what they belong to
        m = d['materials'].get(z.material) or {}; out.append(solid(z.name, z.role, [z.mesh.P[i] for i in use], T, z.material or k.get('region') or '', m.get('motif') or '', z.thick_m, z.data if isinstance(z.data, dict) else {}, z.shape, [n for n in inst.rests_on(z) if n != 'ground'] if z.rests is not None else None, place, o)); out[-1].hung = z.owner != 'base'; out[-1].over = k.get('over')
    return out


def ruined(d, cls): return cls in ('ruin', 'broken') or any(k in ('ruin', 'collapse') for k in d['after'])


def judge(inst, kind=None):
    d = inst.sp.d; c = d['bases'][inst.base]['class'] or d['class']; return Site(solids(inst), kind or d['kind'], d.get('support'), c, ruined(d, c)).judge()


def faults(sp, v):
    """what is wrong with a species' "support" (support_fields.py)"""
    out = []; M = RULES['materials']; bad = lambda where, x, have: x is None or x in have or out.append('%s: no %r%s' % (where, x, scenery._near(x, have)))
    bad('system', v.get('system'), RULES['systems'])
    for k, x in (v.get('materials') or {}).items():
        if not isinstance(x, str): out.append('materials.%s: a name' % k); continue
        bad('materials.%s' % k, x, M)
        if sp.get('materials') is not None and k not in sp['materials'] and not sp.get('library'): out.append('materials: the species has no material %r%s' % (k, scenery._near(k, sp['materials'])))
    for k, x in (v.get('parts') or {}).items():
        if not isinstance(x, dict): out.append('parts.%s: {"material", "role", "span", "overhang", "mass_kg", "fill"}' % k); continue
        for a, y in x.items():
            if a in ('mass_kg', 'fill'):
                if isinstance(y, bool) or not isinstance(y, (int, float)) or y < 0: out.append('parts.%s.%s: a number from 0' % (k, a))
            elif a in ('material', 'role', 'span', 'overhang'): bad('parts.%s.%s' % (k, a), y, {'material': M, 'role': scenery.registry.ROLES, 'span': RULES['spans'], 'overhang': RULES['overhangs']}[a])
            else: out.append('parts.%s: no %r' % (k, a))
    for k, x in (v.get('because') or {}).items():
        t, dot, n = k.partition(':')
        if not n or t not in OURS['tests']: out.append('because: %r is not "test:piece" with one of %s' % (k, ', '.join(OURS['tests'])))
        w = x if isinstance(x, dict) else {'why': x}; r = w.get('reason')
        if set(w) - {'reason', 'why', 'maybe'} or not isinstance(w.get('why', ''), str) or not (r or len((w.get('why') or '').strip()) > 9): out.append('because.%s: say why, in words, or {"reason": one of %s}' % (k, ', '.join(RULES['reasons']))); continue
        bad('because.%s.reason' % k, r, RULES['reasons'])
        if r in OURS['reasons'] and t in OURS['tests'] and t not in OURS['reasons'][r]['tests']: out.append('because.%s: %s does not excuse %s, only %s' % (k, r, t, ', '.join(OURS['reasons'][r]['tests'])))
    return out

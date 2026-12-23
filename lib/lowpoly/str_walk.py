"""Walks on what an engine gets of a building or a site: its colliders and walk surfaces alone, as the export writes them, never the picture. Standard library only.

  marks(inst) -> [mark]                      the marks of an instance as lp scn export writes them: the base's, and those of the parts on it
  W = Walk([(marks, at, yaw_deg)] | marks)   a figure 0.6 m wide and 1.75 m high that steps up 0.45 m, from the open ground round it to wherever it can go
  W.at(x, z, low=-1, high=1e9) -> [heights]  where it stands over a place, in reach        W.reached [(x, z, y)]
  W.near(x, z, y0, y1, r=.35) -> bool        does it come within r of a place, between these heights
  shut(inst) -> [(n, door id, what is not reached)]                                    doors that the colliders close

MARKS, all in the building's space unless their "node" says otherwise (metres, +Y up):
  collide.box        "size", turned by "q", its middle at "at"                    collide.cylinder    "size" [2 r, height, 2 r], upright
  collide.mesh       extras "points" [[x, y, z], ...] from "at", "triangles" [[a, b, c], ...], counter-clockwise from outside: rubble, a floor with holes, what no box can say. "walk": true, where one is meant to stand on it
  walk               a floor or a ramp: "polygon" [[x, z], ...] and "holes" at the height of "at", or "size" (width, -, length) turned by "q" """
import math

from lowpoly import fx, scenery, str_geom as G

BODY, TALL, STEP = .3, 1.75, .45                              # half the width, height, the highest step


def marks(inst):
    out = list(inst.marks())
    for p in inst.placements:
        for k in inst.sp.parts[p.part].marks: f = -1.0 if p.mirror else 1.0; a = k['q']; out.append(dict(k, at=fx._add(p.pos, fx.qrot(p.q, (k['at'][0] * p.s * f, k['at'][1] * p.s, k['at'][2] * p.s))), q=fx.qmul(p.q, (a[0], -a[1], -a[2], a[3]) if p.mirror else a), size=[v * p.s for v in k['size']]))
    return out


class Walk:
    def __init__(self, things, cell=.12, body=BODY, tall=TALL, step=STEP, edge=1.5, flood=True):
        if things and isinstance(things[0], dict): things = [(things, (0.0, 0.0), 0.0)]
        self.c = c = cell; self.col = col = {}                   # {cell: [(bottom, top)]}
        for M, at, yaw in things:
            q = scenery.axis_q((0.0, 1.0, 0.0), yaw)
            for m in M: self._take(m, lambda p: fx._add((at[0], 0.0, at[1]), fx.qrot(q, p)), lambda r: fx.qmul(q, r))
        I = [k[0] for k in col] or [0]; J = [k[1] for k in col] or [0]; e = int(edge / c); i0, i1, j0, j1 = min(I) - e, max(I) + e, min(J) - e, max(J) + e; n = int(body / c); disc = [(i, j) for i in range(-n, n + 1) for j in range(-n, n + 1) if math.hypot(i, j) * c <= body]
        for k in col: col[k].sort()
        self.lim = i0, i1, j0, j1; self.by, self.reached = {}, []
        if not flood: return
        def free(k, y): return not any(b > y + step + 1e-6 and a < y + tall - 1e-6 for d in disc for a, b in col.get((k[0] + d[0], k[1] + d[1]), ()))
        known = {}
        def levels(k):
            if k not in known: known[k] = [y for y in sorted({0.0} | {round(b, 3) for d in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)) for _, b in col.get((k[0] + d[0], k[1] + d[1]), ()) if b > -.3}) if free(k, y)]          # its feet span a crack
            return known[k]
        todo = [((i, j), 0.0) for i in range(i0, i1 + 1) for j in range(j0, j1 + 1) if i in (i0, i1) or j in (j0, j1)]; self.seen = seen = set(todo)
        while todo:
            (i, j), y = todo.pop()
            for k in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
                if not (i0 <= k[0] <= i1 and j0 <= k[1] <= j1): continue
                for h in levels(k):
                    if (k, h) not in seen and h - y <= step + 1e-6 and y - h <= 3 * step: seen.add((k, h)); todo.append((k, h))          # it may jump down a little
        for k, y in seen: self.by.setdefault(k, []).append(y)
        self.reached = [((k[0] + .5) * c, (k[1] + .5) * c, y) for k, y in seen]

    def cell(self, x, z): return math.floor(x / self.c), math.floor(z / self.c)

    def _put(self, x0, x1, z0, z1, f):
        """f(x, z) -> (bottom, top) or None, over a box of places"""
        c = self.c
        for i in range(math.floor(x0 / c), math.floor(x1 / c) + 1):
            for j in range(math.floor(z0 / c), math.floor(z1 / c) + 1):
                r = f((i + .5) * c, (j + .5) * c)
                if r and r[1] > r[0]: self.col.setdefault((i, j), []).append(r)

    def _take(self, m, put, turn):
        n, at, q, s, e = m['name'], put(m['at']), turn(m['q']), m['size'], m.get('extras') or {}; inv = (-q[0], -q[1], -q[2], q[3])
        if n == 'collide.box':
            A = [fx.qrot(q, a) for a in ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))]; r = [sum(abs(A[j][i]) * s[j] / 2 for j in range(3)) for i in range(3)]
            def f(x, z):                                     # where the upright line through a place is in the box
                lo, hi = -1e9, 1e9; o = (x - at[0], 0.0, z - at[2])
                for j in range(3):
                    p, d = fx._dot(o, A[j]), A[j][1]
                    if abs(d) < 1e-6:
                        if abs(p) > s[j] / 2: return None
                    else: a, b = sorted(((-s[j] / 2 - p) / d, (s[j] / 2 - p) / d)); lo, hi = max(lo, a), min(hi, b)
                return (at[1] + lo, at[1] + hi) if hi > lo else None
            self._put(at[0] - r[0], at[0] + r[0], at[2] - r[2], at[2] + r[2], f)
        elif n == 'collide.cylinder': r = s[0] / 2; self._put(at[0] - r, at[0] + r, at[2] - r, at[2] + r, lambda x, z: (at[1] - s[1] / 2, at[1] + s[1] / 2) if math.hypot(x - at[0], z - at[2]) <= r else None)
        elif n == 'collide.mesh':
            P = [fx._add(at, fx.qrot(q, p)) for p in e['points']]
            for t in e['triangles']: self._tri([P[i] for i in t])
        elif n == 'walk' and e.get('polygon'):
            P = [put((x, m['at'][1], z)) for x, z in e['polygon']]; Q = [p[::2] for p in P]; H = [[put((x, 0.0, z))[::2] for x, z in h] for h in e.get('holes') or []]; y = at[1]; X, Z = [p[0] for p in Q], [p[1] for p in Q]
            self._put(min(X), max(X), min(Z), max(Z), lambda x, z: (y - .1, y) if G.in_poly(Q, (x, z)) and not any(G.in_poly(h, (x, z)) for h in H) else None)
        elif n == 'walk': C = [fx._add(at, fx.qrot(q, (a * s[0] / 2, 0.0, b * s[2] / 2))) for a, b in ((-1, -1), (-1, 1), (1, 1), (1, -1))]; self._tri(C[:3]); self._tri([C[0], C[2], C[3]])

    def _tri(self, T, thick=.1):
        a, b, c = T; d = (b[2] - c[2]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[2] - c[2])
        if abs(d) < 1e-9: return
        def f(x, z):
            u = ((b[2] - c[2]) * (x - c[0]) + (c[0] - b[0]) * (z - c[2])) / d; v = ((c[2] - a[2]) * (x - c[0]) + (a[0] - c[0]) * (z - c[2])) / d
            if u < -1e-6 or v < -1e-6 or u + v > 1 + 1e-6: return None
            y = u * a[1] + v * b[1] + (1 - u - v) * c[1]; return y - thick, y
        X, Z = [p[0] for p in T], [p[2] for p in T]; self._put(min(X), max(X), min(Z), max(Z), f)

    def at(self, x, z, low=-1.0, high=1e9): return [y for y in self.by.get(self.cell(x, z), ()) if low <= y <= high]
    def near(self, x, z, y0=-1.0, y1=1e9, r=.35): n = int(r / self.c) + 1; a, b = self.cell(x, z); return any(y0 <= y <= y1 for i in range(-n, n + 1) for j in range(-n, n + 1) if math.hypot(i, j) * self.c <= r + self.c for y in self.by.get((a + i, b + j), ()))


def through(W, o):
    """a door as ruin.doors tells it: '' when the figure comes to stand before it, in it and behind it, or what it does not reach"""
    f = lambda d, r=.35: W.near(o['at'][0] + o['out'][0] * d, o['at'][2] + o['out'][2] * d, o['at'][1] - .6, o['at'][1] + 1.3, r)
    return ', '.join(t for t, ok in (('outside', f(.9)), ('in the door', f(-o['thick'] / 2, .2)), ('inside', f(-o['thick'] - .6))) if not ok)


def shut(inst):
    """[(which of ruin.doors, its id, what is not reached)] by the colliders alone. A door closed for good by a fixed pane is left out"""
    from lowpoly import ruin
    D = ruin.doors(inst); out = []
    if not D: return out
    M = marks(inst); W = Walk(M); panes = {z.id for z in inst.pieces if z.role == 'panel'}
    for n, o in enumerate(D):
        t = through(W, o)
        if t and not any(m['piece'] in panes and math.dist(m['at'][::2], o['at'][::2]) < o['width_m'] / 2 + o['thick'] and m['size'][1] > 1.2 for m in M): out.append((n, o['id'], t))
    return out

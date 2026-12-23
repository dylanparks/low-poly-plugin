"""Flat geometry under the structure shapes: outlines, arch heads, paths, cutting a face with holes into triangles, creased normals, and an audit of a mesh.
Standard library only. A 2D point is (x, y) or, on the ground, (x, z). Used by str_shapes.py; anything that cuts a polygon may use it.

WHY EAR CLIPPING. A wall cut into strips round its windows is easy and leaves points in the middle of other triangles' edges (T-junctions), which sparkle when the camera moves.
Cutting the whole outline at once uses exactly the corners it was given, so faces that share an outline always meet corner to corner.

  triangulate(P, outer, holes=()) -> [(i, j, k)]     outer counter-clockwise, holes clockwise, all lists of indices into P; points along a straight edge are kept
  head(kind, w, rise, n, foils) -> [(x, y)]          the top of an opening w wide, from its right springing to its left, x from the middle, y from the springing line
  crease(mesh, deg)                                  normals averaged over neighbours that turn by less than deg; corners that then agree are merged
  mend(mesh)                                         where a corner lies inside another triangle's edge, that triangle is cut there: for the few places where parts meet unevenly
  eave_hides(eave, pitch)                            metres of wall under its top that an eave hides from the game camera; eave_for(...) the other way round
  audit(mesh) -> {'open', 'tee', 'thin', 'turned', 'area', 'volume'}      edges with one face, points inside another edge, triangles without area, edges whose two faces look opposite ways"""
import math

from lowpoly.fx import _cross, _dot, _len, _norm, _sub

HEADS = ('flat', 'round', 'pointed', 'horseshoe', 'multifoil', 'ogee', 'four_centred', 'triangle', 'corbelled', 'circle')
RISE = {'flat': 0.0, 'round': .5, 'pointed': .866, 'multifoil': .5, 'ogee': .72, 'four_centred': .42, 'triangle': .5, 'corbelled': .9}           # shares of the width


def eave_hides(eave, pitch, camera=40.0, turn=35.0):
    """how far down from the wall's top the eave hides it, for a camera that looks down by `camera` degrees and stands `turn` degrees off square to that wall: the eave hangs below the top, and the
    line of sight over its edge falls further on the way to the wall. 0.5 m at 48 degrees hides 1.07 m; 0.06 m hides 0.13"""
    return eave * (math.tan(math.radians(pitch)) + math.tan(math.radians(camera)) / math.cos(math.radians(turn)))


def eave_for(room, pitch, camera=40.0, turn=35.0):
    """the widest eave that leaves a door's head in sight, room: metres between that head and the wall's top"""
    return max(0.0, room) / eave_hides(1.0, pitch, camera, turn)


def area(Q): return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(Q, Q[1:] + Q[:1])) / 2


def turn2(a, b, c): return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def _sharp(a, b, c):
    """the smallest angle of a triangle as a share: 1 for an even one, 0 for a sliver"""
    l = [math.dist(a, b), math.dist(b, c), math.dist(c, a)]; m = max(l); return 0.0 if m < 1e-12 else 2 * abs(turn2(a, b, c)) / (m * m * 1.7320508)


def _cuts(a, b, c, d):
    """do the segments a-b and c-d meet, their shared corners apart?"""
    if a in (c, d) or b in (c, d):
        e, f = (b, a) if b in (c, d) else (a, b); g = d if e == c else c                       # both start at e: they overlap only when they run the same way
        return abs(turn2(e, f, g)) < 1e-12 and (f[0] - e[0]) * (g[0] - e[0]) + (f[1] - e[1]) * (g[1] - e[1]) > 0
    s, t, u, v = turn2(a, b, c), turn2(a, b, d), turn2(c, d, a), turn2(c, d, b); e = 1e-12
    if ((s > e and t < -e) or (s < -e and t > e)) and ((u > e and v < -e) or (u < -e and v > e)): return True
    on = lambda p, q, r: min(p[0], q[0]) - 1e-9 <= r[0] <= max(p[0], q[0]) + 1e-9 and min(p[1], q[1]) - 1e-9 <= r[1] <= max(p[1], q[1]) + 1e-9
    return (abs(s) <= e and on(a, b, c)) or (abs(t) <= e and on(a, b, d)) or (abs(u) <= e and on(c, d, a)) or (abs(v) <= e and on(c, d, b))


def _inside(poly, P, i, q):
    """does the way from corner i of the polygon to q start inside it?"""
    n = len(poly); a, b, c = P[poly[i - 1]], P[poly[i]], P[poly[(i + 1) % n]]
    if turn2(a, b, c) > 0: return turn2(a, b, q) > 0 and turn2(b, c, q) > 0
    return turn2(a, b, q) > 0 or turn2(b, c, q) > 0


def triangulate(P, outer, holes=()):
    """triangles over an outline with holes, by index. An outline may run up a line and back down it (a wall's inner face where a break steps in its corner): such a spike has no area and is left out"""
    try: return _triangulate(P, outer, holes)
    except ValueError:
        poly = list(outer); Q = [(round(p[0], 6), round(p[1], 6)) for p in P]; i = 0
        while len(poly) > 3 and i < len(poly):
            a, b, c = Q[poly[i - 1]], Q[poly[i]], Q[poly[(i + 1) % len(poly)]]; back = (a[0] - b[0]) * (c[0] - b[0]) + (a[1] - b[1]) * (c[1] - b[1])
            if a == b or b == c or abs(turn2(a, b, c)) <= 2e-6 * max(1e-3, math.dist(a, c)) and back > 0: del poly[i]; i = max(0, i - 2)
            else: i += 1
        if len(poly) == len(outer): raise
        return _triangulate(Q, poly, holes)


def _triangulate(P, outer, holes=()):
    P = [tuple(p[:2]) for p in P]; poly = list(outer); left = [list(h) for h in holes]
    while left:                                                  # a bridge to each hole, the shortest that crosses nothing: it ends at two real corners, so nothing is split
        E = [(r[k - 1], r[k]) for r in [poly] + left for k in range(len(r))]; best = None
        for hi, h in enumerate(left):
            for a in range(len(h)):
                for b in range(len(poly)):
                    p, q = P[h[a]], P[poly[b]]; d = math.dist(p, q)
                    if (best is None or d < best[0]) and d > 1e-9 and _inside(poly, P, b, p) and not any(_cuts(p, q, P[e], P[f]) for e, f in E): best = (d, hi, a, b)
        if best is None: raise ValueError('a hole that touches the outline or another hole')
        _, hi, a, b = best; h = left.pop(hi); poly = poly[:b + 1] + h[a:] + h[:a + 1] + poly[b:]
    T = []; bar, good = {}, {}                                   # corners only go: what stands in a corner's way does so until it is gone itself, and a free corner stays free
    def barred(k, a, b, c):
        j = bar.get(k)
        if j is not None and j in poly: return True
        (ax, ay), (bx, by), (cx, cy) = a, b, c; ux, uy, vx, vy, wx, wy = bx - ax, by - ay, cx - bx, cy - by, ax - cx, ay - cy
        for j in poly:
            x, y = q = P[j]
            if ux * (y - ay) - uy * (x - ax) >= -1e-10 and vx * (y - by) - vy * (x - bx) >= -1e-10 and wx * (y - cy) - wy * (x - cx) >= -1e-10 and q not in (a, b, c): bar[k] = j; return True
        return False
    while len(poly) > 3:
        n = len(poly); best = None
        for flat in (False, True):                               # a corner without area only when nothing else is left; the swaps below take it out again
            for i in range(n):
                k = poly[i - 1], poly[i], poly[(i + 1) % n]; s = good.get(k)
                if s is None or flat:
                    a, b, c = P[k[0]], P[k[1]], P[k[2]]; t = turn2(a, b, c)
                    if t <= 1e-10 and not (flat and abs(t) <= 1e-10): continue
                    if not flat and barred(k, a, b, c): continue
                    s = _sharp(a, b, c)
                    if not flat: good[k] = s
                if best is None or s > best[0] + 1e-9: best = (s, i)
            if best: break
        if best is None: raise ValueError('an outline that crosses itself')
        i = best[1]; T.append((poly[i - 1], poly[i], poly[(i + 1) % n])); del poly[i]
    T.append(tuple(poly)); return _swapped(P, [t for t in T if len(set(t)) == 3])


def _swapped(P, T):
    """the other diagonal wherever the smaller of two triangles gets less thin by it"""
    T = [list(t) for t in T]
    for _ in range(12):
        E = {}; moved = False
        for k, t in enumerate(T):
            for j in range(3): E.setdefault(frozenset((t[j], t[(j + 1) % 3])), []).append(k)
        dirty = set()
        for e, ks in E.items():
            if len(ks) != 2 or dirty & set(ks): continue
            t = T[ks[0]]; j = next(j for j in range(3) if frozenset((t[j], t[(j + 1) % 3])) == e); a, c, b = t[j], t[(j + 1) % 3], t[(j + 2) % 3]; d = next(x for x in T[ks[1]] if x not in e)
            if d == b or turn2(P[a], P[d], P[b]) <= 1e-10 or turn2(P[d], P[c], P[b]) <= 1e-10: continue
            if min(_sharp(P[a], P[d], P[b]), _sharp(P[d], P[c], P[b])) > min(_sharp(P[a], P[c], P[b]), _sharp(P[a], P[d], P[c])) + 1e-6: T[ks[0]], T[ks[1]] = [a, d, b], [d, c, b]; dirty |= set(ks); moved = True
        if not moved: break
    return [tuple(t) for t in T]


# ------------------------------------------------------------------ outlines
def rise_of(kind, w, rise=None):
    """how high the head stands over its springing line"""
    if kind in ('horseshoe', 'circle'): r = w / 2 * (1.14 if kind == 'horseshoe' else 1.0); return r + math.sqrt(max(0.0, r * r - w * w / 4)) if kind == 'horseshoe' else w
    return RISE[kind] * w if rise is None else 0.0 if kind == 'flat' else rise


def head(kind, w, rise=None, n=6, foils=5):
    h = w / 2; r = rise_of(kind, w, rise)
    if kind == 'flat': return [(h, 0.0), (-h, 0.0)]
    if kind == 'circle': return [(h * math.cos(a), h + h * math.sin(a)) for a in (-math.pi / 2 + math.tau * k / (2 * n) for k in range(2 * n))]                          # the whole ring, from its lowest point
    if kind == 'round':
        if r < h - 1e-6: R = (h * h + r * r) / (2 * r); a0 = math.asin(min(1.0, h / R)); Q = [(R * math.sin(a), R * math.cos(a) - (R - r)) for a in (a0 - 2 * a0 * k / n for k in range(n + 1))]
        else: Q = [(h * math.cos(math.pi * k / n), r * math.sin(math.pi * k / n)) for k in range(n + 1)]
        Q[0], Q[-1] = (h, 0.0), (-h, 0.0); return Q
    if kind == 'horseshoe': R = h * 1.14; c = math.sqrt(R * R - h * h); a0 = math.asin(c / R); Q = [(R * math.cos(a), c + R * math.sin(a)) for a in (-a0 + (math.pi + 2 * a0) * k / n for k in range(n + 1))]; Q[0], Q[-1] = (h, 0.0), (-h, 0.0); return Q
    if kind == 'multifoil':                                      # small half rounds strung along one big one
        Q = []; m = max(2, int(round(n / 2.0)))
        for f in range(foils):
            p, q = ((h * math.cos(math.pi * x / foils), r * math.sin(math.pi * x / foils)) for x in (f, f + 1)); d = (q[0] - p[0], q[1] - p[1])
            for k in range(m): t = k / float(m); b = .42 * math.sin(math.pi * t); Q.append((p[0] + d[0] * t + d[1] * b, p[1] + d[1] * t - d[0] * b))
        return [(h, 0.0)] + [(max(-h, min(h, x)), max(0.0, y)) for x, y in Q[1:]] + [(-h, 0.0)]
    m = max(1, (n + 1) // 2)
    if kind == 'pointed':
        R = (r * r + h * h) / w; a1 = math.atan2(r, R - h)
        half = [(h - R + R * math.cos(a), R * math.sin(a)) for a in (a1 * k / m for k in range(m + 1))]
    elif kind == 'triangle': half = [(h, 0.0), (0.0, r)]
    elif kind == 'corbelled': half = [(h * (1 - j / (m + .6)), r * i / m) for i, j in ((x, y) for y in range(m + 1) for x in ((y, y + 1) if y < m else (y,)))]
    else:
        b = ((h, 0.0), (h, .72 * r), (.45 * h, .86 * r), (0.0, r)) if kind == 'four_centred' else ((h, 0.0), (h, .75 * r), (.14 * h, .55 * r), (0.0, r))
        half = [tuple(sum(c * p[j] for c, p in zip(((1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3), b)) for j in (0, 1)) for t in (k / float(m) for k in range(m + 1))]
    if half[-1][0] > 1e-6: return half + [(-x, y) for x, y in reversed(half)]
    half[-1] = (0.0, r); return half + [(-x, y) for x, y in reversed(half[:-1])]


def grown(Q, w):
    """a closed counter-clockwise outline moved outward by w (inward when under 0), its corners mitred, at most three times as far"""
    n, out = len(Q), []
    for i in range(n):
        a, b, c = Q[i - 1], Q[i], Q[(i + 1) % n]; u, v = _dir(a, b), _dir(b, c); p, q = (u[1], -u[0]), (v[1], -v[0]); k = 1 + p[0] * q[0] + p[1] * q[1]; k = max(k, .22); out.append((b[0] + (p[0] + q[0]) * w / k, b[1] + (p[1] + q[1]) * w / k))
    return out


def _dir(a, b): d = math.dist(a, b) or 1.0; return (b[0] - a[0]) / d, (b[1] - a[1]) / d


def in_poly(Q, p):
    c = False
    for a, b in zip(Q, Q[1:] + Q[:1]):
        if (a[1] > p[1]) != (b[1] > p[1]) and p[0] < (b[0] - a[0]) * (p[1] - a[1]) / (b[1] - a[1]) + a[0]: c = not c
    return c


def crossed(Q):
    """does a closed outline cross itself?"""
    n = len(Q); E = [(Q[i], Q[(i + 1) % n]) for i in range(n)]
    return any(_cuts(*E[i], *E[j]) for i in range(n) for j in range(i + 1, n) if (j - i) % n not in (1, n - 1))


# ------------------------------------------------------------------ meshes
def _key(p): return round(p[0] * 1e4), round(p[1] * 1e4), round(p[2] * 1e4)


def crease(m, deg=35.0):
    """in place. Cut-out faces keep what they have"""
    from lowpoly.scenery import Mesh
    lim, N, at = math.cos(math.radians(deg)) - 1e-6, [], {}
    for t in m.T: N.append(_cross(_sub(m.P[t[1]], m.P[t[0]]), _sub(m.P[t[2]], m.P[t[0]])))
    U = [_norm(n) if _len(n) > 1e-14 else None for n in N]
    for k, t in enumerate(m.T):
        if U[k] and not m.cut[k]:
            for i in t: at.setdefault(_key(m.P[i]), []).append(k)
    o, use = Mesh(), {}
    for k, t in enumerate(m.T):
        if not U[k]: continue                                    # no area: a tip that ran together
        I = []
        for i in t:
            if m.cut[k]: n = m.N[i]
            else:
                n = (0.0, 0.0, 0.0)
                for j in at[_key(m.P[i])]:
                    if _dot(U[j], U[k]) >= lim: n = tuple(a + b for a, b in zip(n, N[j]))
                n = _norm(n)
            q = (_key(m.P[i]), tuple(round(x, 3) for x in n), round(m.UV[i][0], 5), round(m.UV[i][1], 5), m.ink[k])
            if q not in use: use[q] = o.v(m.P[i], n, m.UV[i])
            I.append(use[q])
        o._pen = m.ink[k]; o.tri(*I, m.cut[k])
    m.P, m.N, m.UV, m.T, m.cut, m.ink = o.P, o.N, o.UV, o.T, o.cut, o.ink; m._pen = (None, None); return m


def audit(P, T=None):
    """{'open': [(p, q)], 'tee': [(p, q, point)], 'thin': [triangle], 'area'} of a mesh, or of points and triangles; corners at one place count as one"""
    if T is None: P, T = P.P, P.T
    ids, I = {}, []; W = []
    for p in P:
        k = _key(p)
        if k not in ids: ids[k] = len(W); W.append(p)
        I.append(ids[k])
    E, way, thin, total, vol = {}, {}, [], 0.0, 0.0
    for k, t in enumerate(T):
        a = _len(_cross(_sub(P[t[1]], P[t[0]]), _sub(P[t[2]], P[t[0]]))) / 2; total += a
        if a < 1e-8: thin.append(k)
        vol += _dot(P[t[0]], _cross(P[t[1]], P[t[2]])) / 6
        for j in range(3): d = (I[t[j]], I[t[(j + 1) % 3]]); e = tuple(sorted(d)); E[e] = E.get(e, 0) + 1; way[d] = way.get(d, 0) + 1
    single = [e for e, n in E.items() if n % 2 and e[0] != e[1]]; tee = []; ends = sorted({i for e in single for i in e}, key=lambda i: W[i][0]); xs = [W[i][0] for i in ends]
    import bisect
    for a, b in single:
        p, q = W[a], W[b]; d = _sub(q, p); l = _dot(d, d)
        for i in ends[bisect.bisect_left(xs, min(p[0], q[0]) - 1e-3):bisect.bisect_right(xs, max(p[0], q[0]) + 1e-3)]:
            if i in (a, b): continue
            r = _sub(W[i], p); t = _dot(r, d) / l
            if 1e-4 < t < 1 - 1e-4 and _len(_sub(r, tuple(x * t for x in d))) < 5e-4: tee.append((p, q, W[i]))
    return {'open': [(W[a], W[b]) for a, b in single], 'tee': tee, 'thin': thin, 'area': total, 'volume': vol,
            'turned': [(W[a], W[b]) for a, b in E if E[a, b] % 2 == 0 and way.get((a, b), 0) != way.get((b, a), 0)]}


def mend(m, passes=8):
    """in place"""
    for _ in range(passes):
        cuts = {}
        for p, q, r in audit(m)['tee']: cuts.setdefault(frozenset((_key(p), _key(q))), r)
        if not cuts: break
        T, C, I = [], [], []
        for t, c, ink in zip(m.T, m.cut, m.ink):
            j = next((j for j in range(3) if frozenset((_key(m.P[t[j]]), _key(m.P[t[(j + 1) % 3]]))) in cuts), None); new = [t]
            if j is not None:
                a, b, o = t[j], t[(j + 1) % 3], t[(j + 2) % 3]; r = cuts[frozenset((_key(m.P[a]), _key(m.P[b])))]; f = math.dist(m.P[a], r) / math.dist(m.P[a], m.P[b])
                x = m.v(r, m.N[a], tuple(u + (v - u) * f for u, v in zip(m.UV[a], m.UV[b]))); new = [(a, x, o), (x, b, o)]
            for n in new: T.append(n); C.append(c); I.append(ink)
        m.T, m.cut, m.ink = T, C, I
    return m

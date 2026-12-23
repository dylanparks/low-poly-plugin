"""What eyes, feet and hands find wrong with a building, a piece of furniture or a prop: holes, flicker, seams, doors too low, floors nobody can reach, seats nobody can sit on.
Plain functions over an assembled scenery.Instance; str_checks.py turns them into rows of `lp scn check`. What carries what is str_support.py. Standard library and Pillow.

  see_through(inst, view=None) -> [(share, "where")]      the backs of faces, from 8 cameras, in every state of the nodes that hide, open or show
  tjunctions(inst) -> [(piece, (x, y, z))]                a corner in the middle of another face's edge, where the light comes through
  zfights(inst) -> [(piece, piece, cm2, (x, y, z), mm)]   two materials in one plane
  Ground(inst)   what a person can walk on: .inside_m2 .reached_m2 .doorway .stairs [(piece, reached, top)]
  sizes(inst, ground=None) -> [(factor, text)]            doors, storeys, steps against profiles/structure/human.json; 1: as it should be, above: by how much not
  sit(inst, what) -> {measure: value}, fit(what, measures) -> [(grade, text)]       furniture against the same file
"""
import json, math, os

from lowpoly import settings, str_support
from lowpoly.fx import _cross, _dot, _len, _mul, _sub

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'profiles', 'structure', 'human.json'), encoding='utf-8') as _f: HUMAN = json.load(_f)
VIEWS = [(y, p) for p in (16, 50) for y in (35, 125, 215, 305)]                # low, where walls show their inner side over a cut; and the game camera
FAR = 1e9


# ------------------------------------------------------------------ seeing through
def _double(inst): return {n for n, m in (inst.sp.d.get('materials') or {}).items() if m.get('two_sided') or m.get('two_sided') is None and m.get('alpha', 'opaque') not in ('opaque', None)}


def _states(inst, most=14):
    """[(name, hide, state)]: as it stands, each thing hidden, all of it, everything open; and what is only shown later, with what it stands in for"""
    N = inst.nodes; H = sorted({n.name for n in N if n.hide and n.shown}); M = {n.name: 'open' for n in N if n.move}; S = [('', (), {})]
    if len(H) <= 3: S += [(' without ' + ' and '.join(h for i, h in enumerate(H) if k >> i & 1), tuple(h for i, h in enumerate(H) if k >> i & 1), {}) for k in range(1, 1 << len(H))]
    else: S += [(' without ' + h, (h,), {}) for h in H] + [(' without the first %d of %s' % (k, ', '.join(H)), tuple(H[:k]), {}) for k in range(2, len(H) + 1)]
    if M: S.append((' with %s open' % ', '.join(sorted(M)), (), M))
    return S[:most]


def _layer(V, T, w, h, light=None):
    """nearest front and nearest back a pixel, of triangles of (x, y, depth, front?)"""
    A, B = [FAR] * (w * h), [FAR] * (w * h)
    for a, b, c, both in T:
        p, q, r = V[a], V[b], V[c]; s = (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
        if abs(s) < 1e-9: continue
        D = A if s < 0 or both else B; zx = ((q[2] - p[2]) * (r[1] - p[1]) - (r[2] - p[2]) * (q[1] - p[1])) / s; zy = ((r[2] - p[2]) * (q[0] - p[0]) - (q[2] - p[2]) * (r[0] - p[0])) / s
        E = [(m, n) if m[1] <= n[1] else (n, m) for m, n in ((p, q), (q, r), (r, p))]; lo, hi = min(p[1], q[1], r[1]), max(p[1], q[1], r[1])
        for j in range(max(0, int(math.ceil(lo - .5))), min(h - 1, int(math.floor(hi - .5))) + 1):
            y = j + .5; X = [m[0] + (y - m[1]) * (n[0] - m[0]) / (n[1] - m[1]) for m, n in E if m[1] <= y < n[1]]
            if len(X) < 2: continue
            x0, x1 = min(X), max(X); i0, i1 = max(0, int(math.ceil(x0 - .5))), min(w - 1, int(math.ceil(x1 - .5)) - 1)
            if i1 < i0: continue
            z = p[2] + zx * (i0 + .5 - p[0]) + zy * (y - p[1]); k = j * w + i0
            for k in range(k, k + i1 - i0 + 1):
                if z < D[k]: D[k] = z
                z += zx
    return A, B


def see_through(inst, view=None, size=220, views=VIEWS):
    """[(share of what is seen that is a back, where)], the worst first. view: a folder that gets a picture of the worst one"""
    from PIL import Image, ImageFilter
    two = _double(inst); mats = inst.sp.mats; out, worst = [], None
    states = _states(inst)
    def split(m):
        L = {}
        for t, c, mat, n in zip(m['T'], m['cut'], m['M'], m['node']): L.setdefault(n, []).append(t + (bool(c) or mats[mat] in two,))
        return L
    base = inst.mesh(); parts = {'': (base, split(base))}
    for name, hide, st in states:
        if st: o = inst.mesh(state=st); parts['open'] = (o, split(o))
    P = [p for m, _ in parts.values() for p in m['P']]
    if not P: return []
    mid = [(min(p[j] for p in P) + max(p[j] for p in P)) / 2 for j in range(3)]; r = max(math.dist(p, mid) for p in P); f = size / (2.04 * r); eps = .004 + .6 / f * .1
    gone = {name: inst.hidden(hide) for name, hide, _ in states}
    for yaw, pitch in views:
        a, b = math.radians(yaw), math.radians(pitch); R = (math.cos(a), 0.0, -math.sin(a)); D = (-math.sin(a) * math.cos(b), -math.sin(b), -math.cos(a) * math.cos(b)); U = _cross(R, D); L = {}
        for key, (m, tris) in parts.items():
            V = [(size / 2 + f * _dot(_sub(p, mid), R), size / 2 - f * _dot(_sub(p, mid), U), _dot(_sub(p, mid), D)) for p in m['P']]
            for n, T in tris.items(): L[key, n] = _layer(V, T, size, size)
        for name, hide, st in states:
            X = [v for (key, n), v in L.items() if key == ('open' if st else '') and n not in gone[name]]
            if not X: continue
            A, B = X[0]
            for p, q in X[1:]: A, B = list(map(min, A, p)), list(map(min, B, q))
            seen = sum(1 for x, y in zip(A, B) if x < FAR or y < FAR); bad = bytes(255 if y < x - eps else 0 for x, y in zip(A, B)); im = Image.frombytes('L', (size, size), bad).filter(ImageFilter.MinFilter(3)); n = im.histogram()[255]
            if n:
                s = n / float(max(1, seen)); out.append((s, 'from %d degrees round, %d up%s' % (yaw, pitch, name)))
                if worst is None or s > worst[0]: worst = (s, bytes(120 if x < FAR else 30 for x in A), bad)
    if view and worst: Image.merge('RGB', [Image.frombytes('L', (size, size), x) for x in (bytes(map(max, worst[1], worst[2])), worst[1], worst[1])]).resize((size * 3, size * 3)).save(view)
    return sorted(out, key=lambda x: -x[0])


# ------------------------------------------------------------------ seams and flicker
def _tris(inst, z):
    return [(t, mat or z.material, z.node if n is None else inst.node_index(n)) for t, c, (mat, n) in zip(z.mesh.T, z.mesh.cut, z.mesh.ink) if not c]


def tjunctions(inst, tol=5e-4, most=200):
    out = []; done = {}
    for z in inst.pieces:
        same = done.get((z.owner.split(':')[-1], z.id)) if z.owner != 'base' else None
        if same is not None: continue
        done[z.owner.split(':')[-1], z.id] = 1; W, P, V = {}, z.mesh.P, []
        def weld(i): return W.setdefault(tuple(int(round(x / 2e-4)) for x in P[i]), i)
        E = {}
        for t, mat, n in _tris(inst, z):
            a = [weld(i) for i in t]
            for i in range(3):
                if a[i] != a[i - 2]: E[a[i], a[i - 2]] = E.get((a[i], a[i - 2]), 0) + 1
        L = [e for e, k in E.items() if k > E.get(e[::-1], 0)]
        if not L or len(L) > 4000: continue
        at = {}
        for a, b in L: at.setdefault(a, []).append((b, 1)); at.setdefault(b, []).append((a, -1))
        lo = {e: [min(P[e[0]][j], P[e[1]][j]) - tol for j in range(3)] + [max(P[e[0]][j], P[e[1]][j]) + tol for j in range(3)] for e in L}
        for v, ends in at.items():
            p = P[v]
            for a, b in L:
                if v == a or v == b: continue
                x = lo[a, b]
                if not (x[0] <= p[0] <= x[3] and x[1] <= p[1] <= x[4] and x[2] <= p[2] <= x[5]): continue
                d = _sub(P[b], P[a]); l = _len(d); t = _dot(_sub(p, P[a]), d) / l
                if not .002 < t < l - .002 or _len(_sub(_sub(p, P[a]), _mul(d, t / l))) > tol: continue
                if any(_dot(_sub(P[o], p), d) * -s > .9995 * l * math.dist(P[o], p) for o, s in ends) or any(_dot(_sub(P[o], p), d) * s > .9995 * l * math.dist(P[o], p) and s * (E.get((a, b), 0)) < 0 for o, s in ends):
                    out.append((z.name, tuple(round(q, 3) for q in p))); break
            if len(out) >= most: return out
    return out


def _clip(P, Q):
    """the common part of two convex outlines, both counter-clockwise"""
    for a, b in zip(Q, Q[1:] + Q[:1]):
        side = lambda p: (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]); R = []
        for p, q in zip(P, P[1:] + P[:1]):
            s, t = side(p), side(q)
            if s >= 0: R.append(p)
            if s * t < 0: k = s / (s - t); R.append((p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k))
        P = R
        if len(P) < 3: return []
    return P


def _area(P): return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(P, P[1:] + P[:1])) / 2


def zfights(inst, gap=None, least=2e-4, most=60):
    gap = gap or (.004 if inst.sp.d['kind'] in ('building', 'kit') else .0012); L = []; N = inst.nodes
    for z in inst.pieces:
        for t, mat, n in _tris(inst, z):
            if not N[n].shown: continue
            p = [z.mesh.P[i] for i in t]; m = _cross(_sub(p[1], p[0]), _sub(p[2], p[0])); l = _len(m)
            if l < least: continue
            m = _mul(m, 1 / l)
            if m[1] < -.9 and max(q[1] for q in p) < .02: continue
            L.append((p, m, _dot(m, p[0]), mat, z.name, n))
    B = {}
    for i, x in enumerate(L):
        for k in {tuple(int(math.floor((c * 12 + o) / 1.0)) for c, o in zip(x[1], s)) + (int(math.floor((x[2] + d) / .25)),) for s in ((.5, .5, .5),) for d in (0, gap)}: B.setdefault(k, []).append(i)
    pairs, out = set(), {}
    for K in B.values():
        for a in range(len(K)):
            p, m, d, mat, name, n = L[K[a]]
            for b in range(a + 1, len(K)):
                q, m2, d2, mat2, name2, n2 = L[K[b]]
                if mat == mat2 or abs(d - d2) > gap + .01 or _dot(m, m2) < .9995 or (K[a], K[b]) in pairs: continue
                pairs.add((K[a], K[b])); u = _sub(p[1], p[0]); u = _mul(u, 1 / _len(u)); v = _cross(m, u); X, Y = ([(_dot(_sub(c, p[0]), u), _dot(_sub(c, p[0]), v)) for c in s] for s in (p, q)); C = _clip(X, Y)
                if len(C) < 3 or _area(C) < least: continue
                c = [sum(w[j] for w in C) / len(C) for j in range(2)]; o = tuple(p[0][j] + u[j] * c[0] + v[j] * c[1] for j in range(3)); off = abs(_dot(m2, _sub(o, q[0])))
                if off > gap or _buried(L, o, m, gap): continue
                k = tuple(sorted((name, name2))); w = out.get(k); a_ = _area(C) * 1e4 + (w[2] if w else 0); out[k] = (k[0], k[1], a_, w[3] if w else tuple(round(x, 2) for x in o), round(off * 1000, 1))
                if len(out) >= most: return list(out.values())
    return sorted(out.values(), key=lambda x: -x[2])


def _buried(L, o, d, gap):
    """does the first thing out from here show its back: then this spot is inside something"""
    best = None; o = tuple(a + b * (gap + .001) for a, b in zip(o, d)); d = tuple(x + e for x, e in zip(d, (.0131, .0173, -.0117)))
    for p, m, h, *_ in L:
        k = _dot(m, d)
        if abs(k) < 1e-6: continue
        t = (h - _dot(m, o)) / k
        if t <= 0 or best and t >= best[0]: continue
        x = tuple(a + b * t for a, b in zip(o, d))
        if all(_dot(_cross(_sub(p[(i + 1) % 3], p[i]), _sub(x, p[i])), m) >= -1e-9 for i in range(3)): best = (t, k)
    return bool(best and best[1] > 0)


# ------------------------------------------------------------------ walking
class Ground:
    """where a person 0.35 m in radius and 1.8 m high can stand and go, doors open, from outside in"""
    def __init__(self, inst, site=None):
        HUMAN = settings.of(inst.sp.d).human(); w = HUMAN['walker']; skip = {i for i, n in enumerate(inst.nodes) if n.move}; S = [s for s in str_support.solids(inst, skip) if s.role not in ('growth', 'loose', 'trim')]
        self.site = s = site or (str_support.Site(S, inst.sp.d['kind'], {}, cell=.085) if S else None); self.inside_m2 = self.reached_m2 = 0.0; self.doorway = None; self.stairs, self.heads = [], []
        if not S: return
        c = s.c; A = s.all; n = int(math.ceil(w['radius'] / c - .5)); disc = [(i, j) for i in range(-n, n + 1) for j in range(-n, n + 1) if math.hypot(i, j) * c <= w['radius'] and (abs(i) == n or abs(j) == n or (i + j) % 2 == 0)]
        i0, i1, j0, j1 = min(k[0] for k in A) - 2 * n - 4, max(k[0] for k in A) + 2 * n + 4, min(k[1] for k in A) - 2 * n - 4, max(k[1] for k in A) + 2 * n + 4
        def spans(k):
            out = []
            for a, b, x in sorted(A.get(k, ())):
                if out and a < out[-1][1] + .02: out[-1][1] = max(out[-1][1], b); out[-1][2].add(s.S[x].role)
                else: out.append([a, b, {s.S[x].role}])
            return out
        self.col = col = {k: spans(k) for k in A}; roofs = {k: max((v[1] for v in A[k] if s.S[v[2]].role in ('roof', 'floor', 'arch')), default=-1) for k in A}
        def tops(k):
            v = [x for x in col.get(k, []) if x[1] > .001]; out = [] if v and v[0][0] < .3 else [(0.0, v[0][0] if v else FAR)]
            return out + [(b, v[i + 1][0] if i + 1 < len(v) else FAR) for i, (a, b, r) in enumerate(v) if b >= 0]
        self.top = {}
        def free(k, y):
            for d in disc:
                for a, b, r in col.get((k[0] + d[0], k[1] + d[1]), ()):
                    if b > y + w['stairs'] and a < y + w['height'] - .05: return False
            return True
        levels = {}
        for i in range(i0, i1 + 1):
            for j in range(j0, j1 + 1):
                L = [y for y, h in tops((i, j)) if h - y >= w['height'] and free((i, j), y)]
                if L: levels[i, j] = L
        self.levels = levels; todo = [(k, y) for k, L in levels.items() for y in L if y == 0 and (k[0] in (i0, i1) or k[1] in (j0, j1))]; seen = set(todo)
        while todo:
            (i, j), y = todo.pop()
            for k in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
                for h in levels.get(k, ()):
                    if abs(h - y) <= w['step'] + .001 and (k, h) not in seen: seen.add((k, h)); todo.append((k, h))
        self.seen = seen; far = int(12 / c)
        def shut(k, y):
            hit = 0
            for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                for q in range(1, far):
                    x = k[0] + d[0] * q, k[1] + d[1] * q
                    if not i0 <= x[0] <= i1 or not j0 <= x[1] <= j1: break
                    if any(a < y + 1.2 < b and r & {'wall', 'panel', 'body', 'arch', 'foot'} for a, b, r in col.get(x, ())): hit += 1; break
            return hit >= 3
        low = min([L[0] for k, L in levels.items() if roofs.get(k, -1) > L[0] + 1.8] or [0]); E = {(k, y) for k, L in levels.items() if (k[0] + k[1]) % 2 == 0 for y in L[:1] if y < low + 1.0 and roofs.get(k, -1) > y + 1.8 and shut(k, y)}
        self.inside_m2 = 2 * len(E) * c * c; self.reached_m2 = 2 * len(E & seen) * c * c
        self.heads = sorted(h - y for k, _ in E for y, h in tops(k)[:1] if h < FAR)
        best = 0.0
        for k, v in col.items():                             # a gap with something over it, between two sides, that opens on both others: a doorway, the best of them
            if (k[0] + k[1]) % 2: continue
            over = [a for a, b, r in v if a > 1.2 and r & {'wall', 'beam', 'arch', 'body'}]
            if not over or v[0][0] < 1.2 and v[0][1] > .7: continue
            tall = over[0] - (v[0][1] if v[0][0] < .3 else 0)
            if min(3.0, tall) / HUMAN['door']['height'] <= best: continue
            for d in ((1, 0), (0, 1)):
                g = []
                for s_ in (1, -1):
                    for q in range(1, int(4.5 / c)):
                        if any(a < 1 < b for a, b, r in col.get((k[0] + d[0] * q * s_, k[1] + d[1] * q * s_), ())): g.append(q); break
                if len(g) == 2:
                    wide = (sum(g) - 1) * c; f = min(tall / HUMAN['door']['height'], wide / HUMAN['door']['width'], 1.4)
                    if f > best: best = f; self.doorway = wide, tall, s.xz(k)
        said = [(w_, h, (0, 0)) for z in inst.pieces if isinstance(z.data, dict) for w_, h, sill, _ in _openings(z) if sill < .6 and h > 1.2]
        if said: self.doorway = max(said, key=lambda x: min(x[0] / HUMAN['door']['width'], x[1] / HUMAN['door']['height']))
        for b in s.B:
            if b.role == 'stair' and b.hi[1] > .5:
                L = [y for k in b.cells for y in levels.get(k, ()) if (k, y) in seen and y <= b.hi[1] + .01]; self.stairs.append((b.name, max(L) if L else 0.0, b.hi[1]))


def ways_up(inst, g, low=1.5, area=2.0):
    """floors somebody could stand on, over `low` m up and of `area` m2 and more, that nothing leads to: ([faults], [what the species itself says needs none]), or None where there is no such floor. By floors, not by height: a nave or
    a barn open to its roof has none. A floor counts as reached when the walker gets there, or when the species tells of a way up ("stairs") whose head is on it and whose foot is on a floor that is reached; how steep it is doesn't matter"""
    s = g.site
    if not s: return None
    names = [x.name for x in s.S]; roles = [x.role for x in s.S]; owner = lambda k, y: next((x for a, b, x in s.all.get(k, ()) if abs(b - y) < .03 and roles[x] == 'floor'), None); step = settings.of(inst.sp.d).human()['walker']['step'] + .001
    region, R = {}, []
    for k, L in g.levels.items():
        for y in L:
            if (k, y) in region or owner(k, y) is None or y < low: continue
            n = len(R); region[k, y] = n; todo = [(k, y)]; own = {}; m = 0; ys = []
            while todo:
                (i, j), h = todo.pop(); x = owner((i, j), h)
                if x is not None and h >= low: m += 1; own[names[x]] = own.get(names[x], 0) + 1; ys.append(h)
                for q in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
                    for v in g.levels.get(q, ()):
                        if abs(v - h) <= step and (q, v) not in region: region[q, v] = n; todo.append((q, v))
            R.append({'m2': m * s.c * s.c, 'own': own, 'y': sorted(ys)[len(ys) // 2], 'ok': False})
    for p in g.seen:
        if p in region: R[region[p]]['ok'] = True
    big = [r for r in R if r['m2'] >= area]
    if not big: return None
    def at(p):
        """the regions within 0.7 m of a point; None: the ground, or a floor on it"""
        if p[1] < low: return None
        c = s.cell(p[0], p[2]); n = int(.7 / s.c); return {region[(c[0] + i, c[1] + j), y] for i in range(-n, n + 1) for j in range(-n, n + 1) for y in g.levels.get((c[0] + i, c[1] + j), ()) if abs(y - p[1]) < .4 and ((c[0] + i, c[1] + j), y) in region}
    W = [(at(w['foot']), at(w['head']) or set()) for w in (inst.sp.d.get('stairs') or {}).values()]; more = True
    while more:
        more = False
        for foot, head in W:
            if foot is None or any(R[r]['ok'] for r in foot):
                for r in head:
                    if not R[r]['ok']: R[r]['ok'] = more = True
    none = inst.sp.d.get('no_way_up') or {}; bad, said = [], []
    for r in big:
        if r['ok']: continue
        n = max(r['own'], key=r['own'].get); why = next((none[k] for k in sorted(r['own'], key=lambda k: -r['own'][k]) if none.get(k)), None)
        if why: said.append('%s, %.0f m2 at %.1f m: no way up, and it says why: %s' % (n, r['m2'], r['y'], why))
        else: bad.append('%s: %.0f m2 to stand on at %.1f m, and nothing leads up there. A stair, a ladder through a hatch, or a door from the next room ("stairs"); a floor that needs none says so in "no_way_up"' % (n, r['m2'], r['y']))
    return bad, said


def _openings(z):
    """[(width, height, sill)] of a piece that says so"""
    out = []
    for o in (z.data or {}).get('openings') or [] if isinstance(z.data, dict) else []:
        w, h = (o.get('width_m'), o.get('height_m')) if o.get('width_m') else (o.get('size_m') or [None, None])
        if w and (not o.get('at') or o['at'][1] < 1): out.append((w, h, o.get('sill_m') or 0, o.get('id')))
    return out


def sizes(inst, ground=None):
    H = settings.of(inst.sp.d).human(); d = inst.sp.d; out = []; cls = d['bases'][inst.base]['class'] or d.get('class') or ''; doors = [(w, h, '%s.%s' % (z.name, i or 'opening')) for z in inst.pieces for w, h, s, i in _openings(z) if s < .3 and h > 1.2]
    if not doors and ground and ground.doorway and ground.inside_m2 >= 2: doors = [(ground.doorway[0], ground.doorway[1], 'the doorway')]
    if doors:                                                # the widest is the way in; a cupboard door may be small
        w, h, n = max(doors, key=lambda x: min(x[0] / H['door']['width'], x[1] / H['door']['height'])); f = max(H['door']['width'] / w, H['door']['height'] / h); out.append((f, '%s is %.2f wide and %.2f m high; the widest way in wants %.1f x %.1f: the camera sees a small door as a slit' % (n, w, h, H['door']['width'], H['door']['height'])))
    F = sorted({round(p.box()[1][1], 2) for p in inst.pieces if p.role == 'floor' and _wide(p)}); F = [y for i, y in enumerate(F) if i == 0 or y - F[i - 1] > .5]
    for a, b in zip([0.0] + F if F and F[0] > 1 else F, F if F and F[0] > 1 else F[1:]):
        if a or b > 1.5: out.append((H['storey'] / (b - a), 'a storey from %.2f to %.2f m is %.2f high; %.1f and more, or heads are in the ceiling' % (a, b, b - a, H['storey'])))
    most = H['step']['grand'] if cls in H['step']['grand_classes'] else H['step']['max']
    for z in inst.pieces:
        if z.role != 'stair': continue
        Y = {}
        for t, *_ in _tris(inst, z):
            p = [z.mesh.P[i] for i in t]; n = _cross(_sub(p[1], p[0]), _sub(p[2], p[0])); l = _len(n)
            if l > 1e-6 and n[1] > .98 * l: y = round(p[0][1], 2); Y[y] = Y.get(y, 0) + l / 2
        Y = [y for y in sorted(Y) if Y[y] > .02]; base = 0.0 if Y and Y[0] < .6 else Y[0] if Y else 0
        if len(Y) > 1: s = max(b - a for a, b in zip([base] + Y, Y)); out.append((s / most, '%s: a step of %.2f m; %.2f at most' % (z.name, s, most)))
    return sorted(out, reverse=True)


def _wide(p): a, b = p.box(); return (b[0] - a[0]) * (b[2] - a[2]) > 4


# ------------------------------------------------------------------ furniture
def sit(inst, what):
    """measures in metres: what is asked of this class (human.json), read from the shape itself"""
    S = [s for s in str_support.solids(inst) if s.role not in ('growth', 'loose', 'trim')]; wide = max([s.hi[0] for s in S]) - min([s.lo[0] for s in S]), max([s.hi[2] for s in S]) - min([s.lo[2] for s in S]); c = max(.012, min(.025, max(wide) / 40)) if max(wide) < 2.5 else max(wide) / 100
    o = min(s.lo[0] for s in S) - .37 * c, min(s.lo[2] for s in S) - .41 * c; A = {}
    for s in S:
        s.o = o
        for k, v in s.cut(c, o).items(): A.setdefault(k, []).extend(v)
    top, seats = {}, {}; need = .5 if what != 'table' else .2
    for k, v in A.items():
        v.sort(); u = []
        for a, b in v:
            if u and a <= u[-1][1] + .01: u[-1][1] = max(u[-1][1], b)
            else: u.append([a, b])
        A[k] = u; top[k] = u[-1][1]
        for i, (a, b) in enumerate(u):
            if .15 < b < (2.0 if what == 'table' else 1.25) and (i + 1 == len(u) or u[i + 1][0] - b > need): seats.setdefault(int(b / .05), []).append((k, b))
    if not seats: return {}
    score = lambda q: sum(len(seats.get(q + d, ())) for d in (0, 1)) * (1.0 if q * .05 < .85 or what == 'table' else .2); q = max(seats, key=lambda q: (score(q), q)); L = [x for d in (0, 1) for x in seats.get(q + d, ())]; Y = sorted(y for _, y in L); height = Y[int(len(Y) * .6)]; K = {k for k, _ in L}
    X, Z = sorted(k[0] for k in K), sorted(k[1] for k in K); ex = lambda V, n: (V[-1 - len(V) // 60] - V[len(V) // 60] + 1) * c; out = {'height': height, 'width': ex(X, 0), 'depth': ex(Z, 1), 'area': len(K) * c * c}
    mid = sum(X) / len(X), sum(Z) / len(Z)
    for over in (.26, .13):                                    # a low back that wraps shows only its two ends at the first height: then the lower one says where the front is
        back = [(k, t) for k, t in top.items() if t > height + over]; side = {'x': [0, 0], 'z': [0, 0]}
        for (i, j), t in back:
            a, b = (i - mid[0]) * c / max(out['width'], .05), (j - mid[1]) * c / max(out['depth'], .05); side['x' if abs(a) > abs(b) else 'z'][int((a if abs(a) > abs(b) else b) > 0)] += 1
        if not back or any(v[0] != v[1] for v in side.values()): break
    if back and what not in ('table', 'bed', 'stool'):
        ax, n = max(((a, v) for a, v in side.items()), key=lambda x: (abs(x[1][0] - x[1][1]), max(x[1]))); s = 1 if n[1] > n[0] else -1       # a back that wraps has as much on its left as on its right: the front is where it is missing
        if ax == 'x': out['width'], out['depth'] = out['depth'], out['width']
        i = 0 if ax == 'x' else 1; P = []                          # the front of the back over its middle (its ends may come forward), from the seat up: its lean
        for y in [height + .1 + .05 * n for n in range(9)]:
            R = {}
            for k, u in A.items():
                if k[i] * s > mid[i] * s and abs(k[1 - i] - mid[1 - i]) * c < .3 * max(out['width'], .1) and any(a <= y <= b for a, b in u): R[k[1 - i]] = min(R.get(k[1 - i], FAR), k[i] * s)
            R = sorted(R.values())
            if len(R) > 3: P.append((y, R[len(R) // 2] * c))
        if len(P) > 3: ym, xm = sum(p[0] for p in P) / len(P), sum(p[1] for p in P) / len(P); out['lean'] = math.degrees(math.atan(sum((p[0] - ym) * (p[1] - xm) for p in P) / sum((p[0] - ym) ** 2 for p in P)))
        E = ([k[1 - i] for k in K]); arms = [t - height for k, t in top.items() if height + .06 < t < height + .45 and (k[i] - mid[i]) * s < out['depth'] / c * .3 and (k[1 - i] <= min(E) + 1 or k[1 - i] >= max(E) - 1)]
        if len(arms) * c * c > .008: arms.sort(); out['arm'] = arms[int(.8 * (len(arms) - 1))]
    if what == 'bed': out['length'] = max(out['width'], out['depth'])
    if what == 'table':                                      # the lowest thing over the knees, a hand in from the rim
        U = sorted(a for k in K for a, b in A[k] if abs(b - height) < .06 and k[0] in (min(X) + int(.12 / c), max(X) - int(.12 / c)) or k[1] in (min(Z) + int(.12 / c), max(Z) - int(.12 / c)) for a in (a,)); U = [a for a in U if a > .1]
        if U: out['knees'] = U[len(U) // 5]
    out['thick'] = min([s.thick or min(max(1e-3, s.wide), max(1e-3, s.size[1])) for s in S if s.role != 'cushion'] or [1]); return out


def _rank(v, R, near=.012):
    """0 right, 1 usable, 2 not; ranges may be several. near: half a cell of the grid it is measured on"""
    many = lambda r: r if isinstance(r[0], list) else [r]; return 0 if any(a - near <= v <= b + near for a, b in many(R['p'])) else 1 if any(a - near <= v <= b + near for a, b in many(R['s'])) else 2


def fit(what, M):
    """[(0 to 2, text)]"""
    G = dict(HUMAN['seat'].get(what) or HUMAN['top'].get(what) or {}); out = []; say = lambda r: ' or '.join('%g to %g' % tuple(x) for x in (r if isinstance(r[0], list) else [r]))
    if not G: return out
    if not M: return [(2, 'nothing flat and free to %s was found' % ('sit on' if what in HUMAN['seat'] else 'use'))]
    for k in ('height', 'depth', 'width', 'arm', 'lean'):
        if isinstance(G.get(k), dict) and k in M: r = _rank(M[k], G[k]); out.append((r, '%s %.*f%s; right is %s, usable %s' % ({'arm': 'arms over the seat', 'lean': 'the back leans'}.get(k, 'the %s\'s %s' % ('seat' if what in HUMAN['seat'] else 'top', k)), *((0, M[k], ' degrees') if k == 'lean' else (2, M[k], ' m')), say(G[k]['p']), say(G[k]['s']))))
    if 'length' in G and 'length' in M: r = 0 if M['length'] >= G['length']['p'] else 1 if M['length'] >= G['length']['s'] else 2; out.append((r, 'it is %.2f m long; a sleeper wants %.1f' % (M['length'], G['length']['p'])))
    if 'knees' in G and 'knees' in M and M['height'] >= G['knees']['from']: out.append((0 if M['knees'] >= G['knees']['min'] else 1, 'knees have %.2f m under the top; %.2f and more' % (M['knees'], G['knees']['min'])))
    t = settings.active().human()['thick']; out.append((0 if M['thick'] >= t['p'] - 5e-4 else 1 if M['thick'] >= t['s'] else 2, 'its thinnest part is %.3f m; %.3f and more, or it vanishes from the game camera' % (M['thick'], t['p']))); return sorted(out, reverse=True)

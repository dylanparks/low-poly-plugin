"""The ruin control: one number from 0 to 1 that makes a whole building an old one, and a new chair a worn one. Standard library only.

  dress(species, amount=0.4, preset=None, **settings) -> species      a new descriptor, ready to view, check and export: worn pictures, a core and rubble material, the plants, and "after": {"ruin": {...}}.
                                                                       With nothing to do it comes back as it was, byte for byte. Dress the sound species each time, never a dressed one
  parts(settings) -> {'collapse', 'wear', 'growth', 'soot', 'kept', 'angle_deg'}      what the numbers and the preset come to
  instance.ruin -> what happened: 'parts', 'lost_m3', 'heap_m3', 'fallen' {piece: why}, 'support' (the verdict on what is left), 'left' (what it could not mend), 'boxes' (where walls still stand)
  measure(instance) -> {'walls', 'tallest', 'rubble', 'triangles'}      shares of what stands and of the ground under heaps; profiles/ruin/presets.json, "steps", has what they come to at each amount
  ways(instance) -> [{'id', 'open', 'text'}]      can one still go in at each door? It walks, so assembly does not do it; the check ruin.way does
  scene(path, out, **settings) -> (scene, {file: species})     a whole site: its buildings fall, each place by a seed of its own, its furniture and things wear, its plants are left alone, and so is what is a ruin already: things put into a ruin can be aged after it
  lp ruin <species.json> <out.json> | <site/scene.json> <new folder>  [--amount 0.4] [--preset old] [--collapse x] [--wear x] [--growth x] [--soot x] [--kept x] [--seed n] [--biome jungle] [--weak_deg 90] ...
  lp ruin presets

THREE PARTS, each from the one number, each to be set alone (null: from the preset, else from the number; profiles/ruin/presets.json has the curves and the mixes):
  collapse   0.2 a hole in the roof, a few battlements; 0.4 a first breach, part of the roof gone; 0.5 to 0.6 broken runs with stepped ends, one side of a tower open, heaps at the foot of what fell and clear
             ground between; 0.8 to 0.9 stumps, corners, a gate or a tower shell that still tell the plan; 1 footings. "steps" in presets.json has the numbers, tests/test_ruin.py holds them
  wear       pictures: the same stones and boards, their own "worn", "bare", "moss" numbers turned up and their colours greyed; vertex colours: splash at the foot, streaks under sills, soot over openings
  growth     in patches with bare stone between: moss on ledges, in joints and on the damp shaded side, ivy up from the ground, grass and ferns at the foot, on ledges and heaps, a young tree and its roots.
             Never in front of a door or on the way to it. A ruin costs about 1.3 times the sound building: plants take what is left of that, the best places first

HOW IT FALLS. Every place has a threshold of its own, fixed by the seed; it goes when collapse passes it. So 0.5 is 0.4 with more gone, never another ruin.
  walls      a wall and all that stands on its path (storeys, battlements, gable) is one Stack, cut in cells; an opening and its jambs are one cell. A breach opens at one place on the weak side (a long wall has
             several, one after the other) and widens from there; corners, gates and gables hold longer, a turret goes with its corner, an upper storey with the wall below it. A height goes down in courses. An
             opening whose head is gone becomes a notch, and its frame, bars, door, chain and sign go too. The cut is drawn as a rough core face as wide as the wall
  roofs      cells of covering go first and show rafters and ties; then the rafters go, pair by pair; a gable stands on as a wall. A cell never outlives its rafter, a rafter never its wall
  floors     droop, open in the middle, hang on at the walls, go
  heaps      a height field at the foot of what fell: on both sides, gathered in clumps, h = sqrt(1.4 kept H t tan a), its spread h / tan a, made up to the volume that is due; stones on it, the biggest at its edge, timbers in it
  at last    str_support.Site judges what is left, every loose part by itself. What is not held is taken away, what is held badly is cut down, until nothing is refused
  a site     "spread": each building gets more or less than the number by its seed; scene() gives the seeds so that one corner of the site fell first and a gatehouse is neither the first nor the last
A piece that has only a mesh is cut level and closed. Pieces named in "spare" are left alone. Things that are no building do not collapse: they take wear and a little growth."""
import copy, functools, json, math, os, sys

if __name__ == '__main__' or 'lowpoly' not in sys.modules: sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lowpoly import fx, scenery, scn_materials, scn_registry, str_geom as G, str_shapes as A  # noqa: E402
from lowpoly.fx import _add, _cross, _dot, _len, _lerp, _mul, _norm, _sub, qrot  # noqa: E402

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'profiles', 'ruin')
UP, NONE = (0.0, 1.0, 0.0), 1e9
SHADE = _norm((-0.45, 0.0, -0.35))                              # the side away from the renderer's sun
GROUPS = ('ruin_moss', 'ruin_ivy', 'ruin_tuft', 'ruin_tree', 'ruin_root')
COST = {'ruin_moss': 4, 'ruin_ivy': 2, 'ruin_tuft': 9, 'ruin_tree': 42, 'ruin_root': 24}       # triangles of one
JAMB = .35                                                       # wall beside an opening that stands or falls with it
CORE, TIMBER = 'ruin_core', 'ruin_timber'
HUNG = ('panel', 'trim', 'beam', 'post', 'loose', 'prop', '')              # what is fixed to walls and does not carry them
KEYS = {
    'amount': ('num', 0, '0 as built .. 1 footings in rubble: drives the three parts'), 'preset': ('str', None, 'a mix instead: kept, siege, abandoned, old, overgrown, robbed'),
    'collapse': ('num', None, 'this part alone, 0 to 1'), 'wear': ('num', None, 'this part alone'), 'growth': ('num', None, 'this part alone'), 'soot': ('num', None, 'burnt: over openings and under roofs, 0 to 1'),
    'kept': ('num', None, 'share of the fallen stone that still lies there (fresh 0.9, old 0.6, robbed 0.3, cleared 0)'), 'angle_deg': ('num', None, 'slope of the heaps: 35 to 40 fresh, 15 to 25 old'),
    'seed': ('int', 0, 'another ruin of the same building; the instance\'s own seed counts too'), 'weak_deg': ('num', None, 'the side that goes first: 0 = +X, 90 = +Z (default: by the seed, never the side of the door)'),
    'spread': ('num', 0, 'how unevenly age falls on the buildings of a site, 0 to 0.4: each instance by its seed gets more or less than the number (lp ruin on a scene: 0.28, the most at one corner)'),
    'sides': (('both', 'out', 'in'), 'both', 'where the stones fell'), 'course_m': ('num', None, 'height of a step of the broken edge (default 0.3, more on thick walls)'), 'spare': ('strs', [], 'ids of pieces that stay whole'),
    'biome': ('str', 'temperate', 'how thickly it grows, and its colours: temperate, swamp, jungle, autumn, desert, snow, cave'), 'plants': ('str', None, 'dress: a species file with the groups ruin_moss, ruin_ivy, ruin_tuft, ruin_tree, ruin_root in place of the built-in plants'),
}


@functools.lru_cache(None)
def table():
    with open(os.path.join(HERE, 'presets.json'), encoding='utf-8') as f: return json.load(f)


def parts(s):
    """explicit parts over the preset's over the number's"""
    P = table(); pre = s.get('preset')
    if pre is not None and pre not in P['presets']: raise scenery.ScnError('ruin.preset: no %r (have: %s)' % (pre, ', '.join(P['presets'])))
    for k, hi in (('amount', 1), ('spread', .4)):
        if s.get(k) is not None and not (scenery._isnum(s[k]) and 0 <= s[k] <= hi): raise scenery.ScnError('ruin.%s: 0 to %g, got %s' % (k, hi, s[k]))
    a = s.get('amount') or 0.0; own = P['presets'].get(pre) or {}; out = {}
    for k in ('collapse', 'wear', 'growth'): out[k] = float(s[k] if s.get(k) is not None else own[k] if own else fx.curve(P['curves'][k], a))
    for k, d in (('soot', 0.0), ('kept', 0.62 - .5 * a), ('angle_deg', 36 - 6 * a)): out[k] = float(s[k] if s.get(k) is not None else own.get(k, d))
    for k, v in out.items():
        if k != 'angle_deg' and not 0 <= v <= 1 or not 5 <= out['angle_deg'] <= 45: raise scenery.ScnError('ruin.%s: 0 to 1 (angle_deg 5 to 45), got %g' % (k, v))
    return out


def _smooth(t): t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)


class Dice:
    """numbers by name and place: the same whatever else is drawn"""
    def __init__(self, seed): self.seed = seed & scenery.M32
    def __call__(self, name, i=0, lo=0.0, hi=1.0): return lo + (hi - lo) * fx.rnd(self.seed, scenery.stream(name), i & scenery.M32, scenery.CH.SHAPE)
    def wave(self, name, x): i = math.floor(x); t = _smooth(x - i); return self(name, i) * (1 - t) + self(name, i + 1) * t
    def field(self, name, x, z):
        i, j = math.floor(x), math.floor(z); u, v = _smooth(x - i), _smooth(z - j); at = lambda a, b: self(name, (a * 73856093) ^ (b * 19349663)); return (at(i, j) * (1 - u) + at(i + 1, j) * u) * (1 - v) + (at(i, j + 1) * (1 - u) + at(i + 1, j + 1) * u) * v


# ------------------------------------------------------------------ cutting meshes
def _k(p): return round(p[0] * 2e3), round(p[1] * 2e3), round(p[2] * 2e3)


def _split(P, d):
    """a polygon of (point, normal, uv) on both sides of the line where d(point) is 0: (under 0, over 0)"""
    lo, hi = [], []; D = [d(p[0]) for p in P]; D = [0.0 if abs(x) < 1e-6 else x for x in D]
    for i, p in enumerate(P):
        q, a, b = P[(i + 1) % len(P)], D[i], D[(i + 1) % len(P)]
        if a <= 0: lo.append(p)
        if a >= 0: hi.append(p)
        if a * b < 0:
            if b < a: q, p, a, b = p, q, b, a                    # always cut from the same end, so that both neighbours get the very same corner
            t = a / (a - b); c = (_lerp(p[0], q[0], t), _norm(_lerp(p[1], q[1], t), UP), tuple(u + (v - u) * t for u, v in zip(p[2], q[2]))); lo.append(c); hi.append(c)
    big = lambda Q: len(Q) > 2 and max(_len(_cross(_sub(Q[i][0], Q[0][0]), _sub(Q[i + 1][0], Q[0][0]))) for i in range(1, len(Q) - 1)) > 1e-7
    return lo if big(lo) else [], hi if big(hi) else []


def _corner(m, i): return m.P[i], m.N[i], m.UV[i]


class Sink:
    """a mesh made of polygons whose equal corners are one"""
    def __init__(self): self.m, self.at = scenery.Mesh(), {}
    def put(self, Q, ink, cut=False):
        I = []
        for p, n, uv in Q:
            k = (_k(p), tuple(round(x, 2) for x in n), round(uv[0], 4), round(uv[1], 4), ink)
            if k not in self.at: self.at[k] = self.m.v(p, n, uv)
            I.append(self.at[k])
        self.m._pen = ink
        for a in range(1, len(I) - 1):
            if len({I[0], I[a], I[a + 1]}) == 3: self.m.tri(I[0], I[a], I[a + 1], cut)
    def face(self, P, skin, node=None): n = _norm(_cross(_sub(P[1], P[0]), _sub(P[2], P[0])), UP); self.put([(p, n, skin.plane(p, n)) for p in P], (skin.name, node))


def _caps(out, seg, n, skin, node):
    nxt = {a: (b, p) for (a, b), p in seg.items() if (b, a) not in seg}; r = _norm(_cross(UP, n)) if abs(n[1]) < .99 else (1.0, 0.0, 0.0); u = _cross(n, r)
    while nxt:
        heads = set(nxt) - {b for b, _ in nxt.values()}; k = min(heads) if heads else min(nxt); L = []
        while k in nxt: k, (p, q) = nxt.pop(k); L.append(p)
        if heads: L.append(q)
        L = [p for i, p in enumerate(L) if _k(p) != _k(L[i - 1])][::-1]
        if len(L) < 3: continue
        Q = [(_dot(p, r), _dot(p, u)) for p in L]
        if abs(G.area(Q)) < 1e-4: continue
        if G.area(Q) < 0: L, Q = L[::-1], Q[::-1]
        try: T = G.triangulate(Q, list(range(len(Q))))
        except ValueError: continue
        for t in T: out.put([(L[i], n, skin.plane(L[i], n)) for i in t], (skin.name, node))


def _back(out, E, n, S, skin):
    """closes a cut through something that leans on a wall with an open back: from each edge of the cut straight to the face of the wall"""
    F = S.F
    for (k, l), (p, q) in E.items():
        if (l, k) in E: continue
        s = S.W['sides'][S.find((p[0] + q[0]) / 2, (p[2] + q[2]) / 2)[1]]; a, d = F.on(s, 0.0), F.way(s['d'])
        def to(v): b = F.on(s, max(0.0, min(s['L'], _dot(_sub(v, a), d) / F.s))); return (b[0], v[1], b[2])
        P = [p, q, to(q), to(p)]; P = [v for i, v in enumerate(P) if _k(v) != _k(P[i - 1])]
        if len(P) < 3: continue
        c = _cross(_sub(P[1], P[0]), _sub(P[2], P[0]))
        if math.hypot(*c) < 1e-5: continue
        out.put([(v, n, skin.plane(v, n)) for v in (P if _dot(c, n) > 0 else P[::-1])], (skin.name, None))


def pieces_of(mesh):
    """[[triangle, ...]]: what hangs together by shared places"""
    up = {}
    def find(a):
        while up.setdefault(a, a) != a: up[a] = up[up[a]]; a = up[a]
        return a
    K = [tuple(_k(mesh.P[i]) for i in t) for t in mesh.T]
    for a, b, c in K: up[find(a)] = find(b); up[find(b)] = find(c)
    G_ = {}
    for i, t in enumerate(K): G_.setdefault(find(t[0]), []).append(i)
    return list(G_.values())


def some(mesh, ks):
    """a mesh of these triangles alone"""
    m = scenery.Mesh(); use = {}
    for k in ks:
        for i in mesh.T[k]:
            if i not in use: use[i] = m.v(*_corner(mesh, i))
        m._pen = mesh.ink[k]; m.tri(*(use[i] for i in mesh.T[k]), mesh.cut[k])
    m._pen = (None, None); return m


def _mid(m, t): return _mul(_add(_add(m.P[t[0]], m.P[t[1]]), m.P[t[2]]), 1 / 3.0)
def _face_n(m, t): return _cross(_sub(m.P[t[1]], m.P[t[0]]), _sub(m.P[t[2]], m.P[t[0]]))


# ------------------------------------------------------------------ walls: the stack on one path, in cells
class Frame:
    """a wall piece's plan in the instance's space"""
    def __init__(self, z):
        self.z, self.W = z, z.data['W']; self.at, self.q = z.data['at'], z.data['q']; self.pos, self.pq, self.s, self.mirror = z.place
    def out(self, p): p = _add(self.at, qrot(self.q, p)); return _add(self.pos, qrot(self.pq, (-p[0] * self.s if self.mirror else p[0] * self.s, p[1] * self.s, p[2] * self.s)))
    def into(self, p): v = _mul(qrot(_inv(self.pq), _sub(p, self.pos)), 1 / self.s); v = (-v[0], v[1], v[2]) if self.mirror else v; return qrot(_inv(self.q), _sub(v, self.at))
    def on(self, s, x, y=None, deep=0.0): return self.out((s['a'][0] + s['d'][0] * x - s['n'][0] * deep, self.W['y'] + (y or 0.0), s['a'][1] + s['d'][1] * x - s['n'][1] * deep))
    def way(self, v): p = qrot(self.pq, qrot(self.q, (v[0], 0.0, v[1]))); return (-p[0], p[1], p[2]) if self.mirror else p


def _inv(q): return (-q[0], -q[1], -q[2], q[3])


class Cell:
    """s0 to s1 on a side; hard: 0 to 1; top: what stood there, foot: the ground, both metres in the instance's space; y: how high it still stands (NONE: untouched)"""
    def __init__(self, side, s0, s1): self.side, self.s0, self.s1 = side, s0, s1; self.hard = .5; self.top = self.foot = 0.0; self.y = NONE; self.tilt = (0.0, 0.0); self.lost = 0.0; self.stub = .4; self.cut = 1.0


class Stack:
    """a wall that stands on the ground, and everything on its path"""
    def __init__(self, z, over, R):
        self.z, self.over, self.R = z, over, R; self.F = Frame(z); self.W = W = self.F.W; self.T = W['T']; self.top = self.F.out((0, W['y'] + W['H'], 0))[1]; self.foot = self.F.out((0, W['y'], 0))[1]
        P = [self.F.on(s, 0) for s in W['sides']]; wide = max(math.dist(p, q) for p in P for q in P); self.small = W['closed'] and wide < 1.9; self.turret = W['closed'] and not self.small and wide < 3.4; self.fat = W['closed'] and len(P) == 4 and min(s['L'] for s in W['sides']) - 2 * self.T < .7; self.gables = {}; self.later = 0.0; self.below = []; self.sill = False; self.more = 0; self.ring = [(p[0], p[2]) for p in P]
        self.mid = _mul(tuple(map(sum, zip(*P))), 1.0 / len(P)); self.cells = [[] for _ in W['sides']]; self.rings = []

    def find(self, x, z):
        """(distance to the outer face, side, metres along)"""
        best = (1e9, 0, 0.0); p = self.F.into((x, 0.0, z))
        for j, s in enumerate(self.W['sides']):
            e = (p[0] - s['a'][0], p[2] - s['a'][1]); t = max(0.0, min(s['L'], e[0] * s['d'][0] + e[1] * s['d'][1])); d = math.hypot(e[0] - s['d'][0] * t, e[1] - s['d'][1] * t)
            if d < best[0] - 1e-6: best = (d, j, t)
        return best

    def lay(self, weak, course):
        """cuts the sides into cells and says how hard each is"""
        W, R, name = self.W, self.R, self.z.name; wide = max(.7, min(1.5, .45 * self.T + .5)); n = 0; whole = sum(s['L'] for s in W['sides']); self.course = course or max(.28, min(.5, .16 * self.T + .24))
        O = [self._holes(z) for z in [self.z] + self.over]
        lone = not any(abs(t['ka']) > .3 and t['na'] is not None for t in W['sides'])
        for j, s in enumerate(W['sides']):
            a = 0.0 if s['na'] is None else max(0.0, s['ka'] * self.T) + .12; b = s['L'] - (0.0 if s['nb'] is None else max(0.0, s['kb'] * self.T) + .12); cuts = [0.0, s['L']]
            slit = sorted({x for o in O for (k, x0, x1, _, _, h) in o if k == j and x1 - x0 < .6 for x in (x0 - max(.08, h['splay'] + .035), x1 + max(.08, h['splay'] + .035))})
            if b - a < .8 * wide and len(slit) == 2 and slit[0] >= a - .1 and slit[1] <= b + .1: cuts = [0.0] + slit + [s['L']]        # a slit in a short side goes without the corners
            elif b - a < .8 * wide: cuts = [0.0, s['L']] if s['L'] < 1.6 * wide else [0.0, s['L'] / 2, s['L']]
            else:
                marks = []                                       # an opening and a hand of wall on either side of it fall or stand as one
                for x in sorted({x for o in O for (k, x0, x1, _, _, h) in o if k == j for x in (x0 - max(JAMB, h['splay'] + .05), x1 + max(JAMB, h['splay'] + .05)) if a + .05 < x < b - .05}): marks += [x] if not marks or x > marks[-1] + .2 else []
                cuts = [0.0] + ([a] if a > .2 else []) + marks + ([b] if b < s['L'] - .2 else []) + [s['L']]; more = [cuts[0]]
                for p, q in zip(cuts, cuts[1:]):
                    m = max(1, int(round((q - p) / wide)))
                    if any(k == j and p >= x0 - JAMB - .2 and q <= x1 + JAMB + .2 for o in O for (k, x0, x1, *_) in o): m = min(m, 2)
                    for i in range(1, m): more.append(p + (q - p) * (i + (R(name + '/cut', n * 97 + len(more)) - .5) * .5) / m)
                    more.append(q)
                cuts = more
            for p, q in zip(cuts, cuts[1:]):
                c = Cell(j, p, q); x = (p + q) / 2; c.at = at = self.F.on(s, x, deep=self.T / 2); c.foot = self.foot; c.top = max(self._height(z, self.F.on(s, x)) for z in [self.z] + self.over + list(self.gables.values())); c.firm = c.door = c.gate = 0.0
                for e, k, near in ((0.0, s['ka'], s['na']), (s['L'], s['kb'], s['nb'])):
                    if near is not None and abs(k) > .3: c.firm = max(c.firm, 1.0 - max(0.0, abs(x - e) - .3 * self.T - .3) / max(1.2, .16 * s['L'] + .5))
                for (k, x0, x1, lo, hi, _) in (h for o in O for h in o):
                    if k == j and lo < self.foot + 1.2 and hi - lo > 1.5: near = max(0.0, 1 - max(0.0, x0 - x, x - x1) / 1.4); c.door = max(c.door, near); c.gate = max(c.gate, near * (x1 - x0 > 2.0))
                c.gable = c.top > self.top + .3 and any(self._height(z, self.F.on(s, x)) > self.top + .3 for z in self.gables.values())
                c.stub = R(name + '/stub', n, .3, .95) * min(1.0, .35 + .13 * max(1.0, c.top - c.foot)); c.tilt = tuple(R(name + t, n, -.07, .07) for t in ('/l', '/r')); self.cells[j].append(c); n += 1
        flat = [c for L in self.cells for c in L]; xs, zs = [c.at[0] for c in flat], [c.at[2] for c in flat]; far = max(math.dist(a.at, b.at) for a in flat for b in flat); long = not W['closed'] or self.fat or far > 13 and min(max(xs) - min(xs), max(zs) - min(zs)) < .45 * far
        def score(i):                                            # where it gives way first: on the weak side or, along a wall, anywhere but at an end or a door
            c = flat[i]; v = _norm(_sub((c.at[0], 0.0, c.at[2]), (self.mid[0], 0.0, self.mid[2])), (1.0, 0.0, 0.0)); w = v[0] * weak[0] + v[2] * weak[2]; end = math.dist((c.at[0], c.at[2]), (self.mid[0], self.mid[2])) / max(1e-6, far / 2)
            return (.9 * R(name + '/first', i) + .25 * w - 1.6 * max(0.0, end - .5) if long else w + .3 * R(name + '/first', i)) - .9 * c.door - .8 * c.gable - .3 * c.firm
        size = max(3.0, min(7.5, .42 * far)) if long else max(2.0, min(12.0, .95 * far)); many = max(1, int(round(far / 14.0))) if long else 1 + (far > 17); self.starts = X = []
        for k in range(many):                                    # breaches: each opens from its own place, one after the other
            L = [i for i in range(len(flat)) if all(math.dist(flat[i].at, p) > .34 * far for p, _ in X)]
            if L: X.append((flat[max(L, key=score)].at, 0.0 if not k else R(name + '/later', k, .12, .36)))
        for i, c in enumerate(flat):
            d = min(q + math.dist(c.at, p) / size for p, q in X); u = R.wave(name + '/hard', (W['sides'][c.side]['S'] + (c.s0 + c.s1) / 2) / 2.2) - .5
            c.hard = .92 * d + .20 * _smooth(c.firm) * min(1.0, 2.2 * d) + .22 * c.gate + min(1.0, 3 * d) * (.24 * u + .16 * (R(name + '/own', i) - .5))
            if c.gable: c.hard = max(c.hard, .34 + .2 * R(name + '/gable', c.side))
            if self.small: c.hard = .74 + .16 * R(name + '/stack', c.side)
        low = 0.0 if self.small else min(c.hard for c in flat)
        for c in flat: c.hard = max(0.0, min(1.0, c.hard - low)) + self.later

    def carried(self, c):
        """the cell of the wall below that this one stands over, or None"""
        best = min(((b.find(c.at[0], c.at[2]), k, b) for k, b in enumerate(self.below)), key=lambda x: (x[0][0], x[1]), default=None)
        if not best or best[0][0] > best[2].T + 1.2: return None
        (_, j, t), _, b = best; return next((x for x in b.cells[j] if x.s0 - 1e-6 <= t <= x.s1 + 1e-6), b.cells[j][-1])

    def follow(self):
        """an upper storey is weak where the one below is, and gives way a little before it"""
        for L in self.cells:
            for c in L: c.on = self.carried(c); c.sill = self.sill; c.hard = max(0.0, c.on.hard - .05) if c.on and not c.on.sill else 1.05 if self.sill else c.hard

    def lean_on(self, big):
        """a turret on the corner of something bigger goes with that corner, a little after it"""
        flat = [c for L in self.cells for c in L]; near = min((c for L in big.cells for c in L), key=lambda c: math.dist(c.at, self.mid))
        for i, c in enumerate(flat): c.hard = max(0.0, min(1.1, .08 + .85 * near.hard + .30 * (c.hard - .5) + .10 * (self.R(self.z.name + '/own', i) - .5)))

    def brace(self, near, reach=.6, by=.14):
        """what leans on a wall or crosses it makes it harder there: near [(x, z)]"""
        for q in near:
            d, j, t = self.find(q[0], q[1])
            if d < self.T + reach:
                for c in self.cells[j]: c.hard = min(1.0, c.hard + by * max(0.0, 1 - max(0.0, c.s0 - t, t - c.s1) / 1.2))

    def _holes(self, z):
        """[(my side, from, to, lowest, highest, opening)] of a wall of this stack"""
        F = Frame(z); out = []
        for s in F.W['sides']:
            for o in s['openings']:
                X = []
                for x in (o['x'], o['x'] + o['w']): p = F.on(s, x); X.append(self.find(p[0], p[2])[1:])
                if X[0][0] == X[1][0]: a, b = sorted(x[1] for x in X); out.append((X[0][0], a, b, F.out((0, F.W['y'] + o['sill'], 0))[1], F.out((0, F.W['y'] + max(q[1] for q in o['Q']), 0))[1], o))
        return out

    def _height(self, z, at):
        F = Frame(z); p = F.into(at); best = -NONE
        for s in F.W['sides']:
            e = (p[0] - s['a'][0], p[2] - s['a'][1]); t = e[0] * s['d'][0] + e[1] * s['d'][1]; d = abs(e[0] * s['d'][1] - e[1] * s['d'][0])
            if -.05 <= t <= s['L'] + .05 and d < self.T + .5: t = max(0.0, min(s['L'], t)); best = max(best, F.out((0, F.W['y'] + A._cutline(s['top'], 0.0, t)[-1][1] if t > 1e-6 else F.W['y'] + s['top'][0][1], 0))[1])
        return best if best > -NONE else -1e8

    def fall(self, c):
        """sets every cell's height for this collapse"""
        flat = [x for L in self.cells for x in L]; n = len(flat); Y = []
        for x in flat:
            u = max(0.0, min(1.0, (c - .18 - .76 * x.hard) / .26)); L = .5 * u + .5 * _smooth(u); L += (1 - L) * max(0.0, (c - .87) / .13); low = min(x.top, x.foot + x.stub); Y.append(low + (x.top - low) * (1 - L) * x.cut)
        around = lambda i: [k % n if self.W['closed'] else k for k in (i - 1, i + 1) if self.W['closed'] or 0 <= k < n]
        for _ in range(3): Y = [min([Y[i]] + [Y[k] + 1.5 * (abs(flat[i].s1 - flat[i].s0) + abs(flat[k].s1 - flat[k].s0)) / 2 + self.course * .6 for k in around(i) if Y[k] < flat[k].top - 1e-6]) for i in range(n)]
        for x, y in zip(flat, Y):
            x.y = NONE
            if y < x.top - .35 * self.course: k = math.floor((y - x.foot) / self.course + 1e-6); x.y = min(x.foot + max(.12, (k + (self.R(self.z.name + '/bed', k, -.22, .22) if k > 0 else .4)) * self.course), x.top - .3 * self.course)
        for x in flat:
            if self.below and x.on and min(x.on.y, x.on.top) < x.foot - .75: x.y = x.foot
        for _ in range(self.more if self.below else 0):          # and as much beside that as could not hang on
            down = [i for i, x in enumerate(flat) if x.y <= x.foot + 1e-6]
            for i in {k for i in down for k in around(i)}: flat[i].y = flat[i].foot
        self.even()
        self.gone = set()
        for turn in range(6):                                    # an opening that goes lowers the corner beside it, which may reach the next one
            before = len(self.gone)
            for z in [self.z] + self.over:
                for j, a, b, lo, hi, o in self._holes(z):
                    if (z.name, id(o)) in self.gone: continue
                    g = min(.12, o['splay'] + .03) if o['w'] < .6 else .12; g = max(g, o['splay'] + .02); mine = [x for x in self.cells[j] if x.s1 > a - g and x.s0 < b + g]
                    if not mine or min(x.y for x in mine) >= hi + .24: continue
                    self.gone.add((z.name, id(o)))
                    for x in mine:                               # the pier beside it stands on: so one bay of an arcade can go without the next
                        if min(x.s1, b) - max(x.s0, a) > .05: x.y = min(x.y, max(lo, x.foot + .02)); x.tilt = (0.0, 0.0)
                    if turn or hi - lo < 1.5: continue
                    for i, x in enumerate(self.cells[j]):        # the arch takes a corner of the wall beside it along
                        d = max(a - x.s1, x.s0 - b); y = lo + (.55 + .3 * self.R(self.z.name + '/jamb', j * 64 + i)) * (hi - lo) + 2.4 * max(0.0, d) + .5
                        if d > -.02 and x.s1 - x.s0 > .6 and y < min(x.y, x.top) - .4 * self.course and x.hard < .8: x.y = y
            self.even()
            if turn and len(self.gone) == before: break
        for x in flat: x.lost = max(0.0, x.top - x.y)

    def even(self):
        """both sides of a corner end at one height, level, or the mitre would be a crooked cut"""
        for j, s in enumerate(self.W['sides']):
            if s['nb'] is None or abs(s['kb']) < .02: continue
            a, b = self.cells[j][-1], self.cells[s['nb']][0]; y = min(a.y, b.y); a.tilt = b.tilt = (0.0, 0.0)
            for x in (a, b): x.y = y if y < x.top - .05 else NONE

    def at(self, x, z):
        """how high the wall nearest to a place still stands, and how high it stood"""
        d, j, t = self.find(x, z); c = next((c for c in self.cells[j] if c.s0 - 1e-6 <= t <= c.s1 + 1e-6), self.cells[j][-1]); return min(c.y, c.top), c.top, d


def _lined(P, s0, s1, a, b):
    """a height line between s0 and s1, never over the line from a to b"""
    f = lambda x: a + (b - a) * (x - s0) / max(1e-9, s1 - s0); out = []
    for (x0, y0), (x1, y1) in zip(P, P[1:]):
        d0, d1 = y0 - f(x0), y1 - f(x1); out.append((x0, min(y0, f(x0))))
        if d0 * d1 < -1e-12: t = d0 / (d0 - d1); x = x0 + (x1 - x0) * t; out.append((x, f(x)))
    out.append((P[-1][0], min(P[-1][1], f(P[-1][0])))); return out


def _tidy(L):
    out = []
    for p in L:
        if out and abs(out[-1][0] - p[0]) < 1e-6 and abs(out[-1][1] - p[1]) < 1e-6: continue
        while len(out) > 1 and abs((out[-1][0] - out[-2][0]) * (p[1] - out[-2][1]) - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0])) < 1e-9 and (p[0] - out[-1][0]) * (out[-1][0] - out[-2][0]) + (p[1] - out[-1][1]) * (out[-1][1] - out[-2][1]) >= 0: out.pop()
        out.append([float(p[0]), float(p[1])])
    return out


def _new_top(z, S, c, wear, R):
    """per side of a wall piece, its broken top line; None where nothing changed"""
    F = Frame(z); W = F.W; out = []; crest = z.k.get('crest'); own = z is S.z
    for j, s in enumerate(W['sides']):
        top = [tuple(p) for p in s['top']]
        if crest and any(p[1] > W['H'] + .05 for p in top): top = _merlons(top, W['H'], z.name, j, c, wear, R)
        if own: spans = [(x.s0, x.s1, x) for x in S.cells[j]]; d = 1
        else:
            m = F.on(s, s['L'] / 2); _, i, t = S.find(m[0], m[2]); r = S.W['sides'][i]; a = S.F.into(F.on(s, 0.0)); b = S.F.into(F.on(s, s['L'])); u = [(p[0] - r['a'][0]) * r['d'][0] + (p[2] - r['a'][1]) * r['d'][1] for p in (a, b)]; d = 1 if u[1] >= u[0] else -1; spans = []
            for x in S.cells[i][::d]:
                p, q = sorted(((e - u[0]) * d / F.s for e in (x.s0, x.s1))); p, q = max(0.0, p), min(s['L'], q)
                if q - p > .02: spans.append((p, q, x))
            if not spans: out.append(None if top == [tuple(p) for p in s['top']] else _tidy(top)); continue
            spans[0] = (0.0,) + spans[0][1:]; spans[-1] = (spans[-1][0], s['L'], spans[-1][2])
        base = F.out((0, W['y'], 0))[1]; L = []
        for p, q, x in spans:
            line = A._cutline(top, p, q)
            if x.y < NONE: h = (x.y - base) / F.s; l, r_ = x.tilt[::d]; line = _lined(line, p, q, h + l, h + r_)
            L += line
        L = _tidy(L); out.append(None if len(L) == len(s['top']) and all(math.dist(a, b) < 1e-6 for a, b in zip(L, s['top'])) else L)
    return out


def _merlons(top, H, name, j, c, wear, R):
    """whole merlons gone, corners knocked off others"""
    out, i, n = [], 0, 0
    while i < len(top):
        if top[i][1] <= H + .05: out.append(top[i]); i += 1; continue
        k = i
        while k < len(top) and top[k][1] > H + .05: k += 1
        M = top[i:k]; t = R(name + '/merlon', j * 64 + n, .03, 1) if R(name + '/lone', j * 64 + n) < .5 else .15 + .85 * R.wave(name + '/row%d' % j, n / 2.5); lone = i > 0 and k < len(top)
        if c > t: h = H + R(name + '/left', j * 64 + n, -.05, .22) * (1 if c < t + .15 else .3); M = [(M[0][0], h), (M[-1][0], h + R(name + '/slope', j * 64 + n, -.06, .06))]
        elif lone and len(M) == 2:
            a, b = M; w = b[0] - a[0]
            for e in (0, 1):
                d = R(name + '/chip%d' % e, j * 64 + n)
                if d < .75 * wear: d = (.12 + .22 * R(name + '/deep%d' % e, j * 64 + n)) * min(1.0, wear + .2); M = ([(a[0], a[1] - d), (a[0] + min(.4 * w, d * .9), a[1])] + M[1:]) if e == 0 else M[:-1] + [(b[0] - min(.4 * w, d * 1.1), b[1]), (b[0], b[1] - d)]
        out += M; i = k; n += 1
    return out


def _runs(W, tops, low=.1):
    """the plan with its new tops, in as many runs as are left: where a top comes down to the foot the wall ends"""
    S = []
    for s, t in zip(W['sides'], tops):
        t = t or s['top']; keep = []; x0 = None
        for a, b in zip(t, t[1:]):
            if b[0] - a[0] < 1e-6: continue
            hi = min(a[1], b[1]) - max(A._cutline(s['low'], 0.0, a[0])[-1][1] if a[0] > 1e-6 else s['low'][0][1], A._cutline(s['low'], 0.0, b[0])[-1][1])
            if hi > low: keep = keep[:-1] + [(keep[-1][0], b[0])] if keep and abs(keep[-1][1] - a[0]) < 1e-6 else keep + [(a[0], b[0])]
        S.append((s, t, [k for k in keep if k[1] - k[0] > .12]))
    if all(len(k) == 1 and k[0][0] < 1e-6 and k[0][1] > s['L'] - 1e-6 for s, _, k in S): return [dict(W, sides=[dict(s, top=[list(p) for p in t]) for s, t, _ in S])]
    items = [(i, a, b) for i, (_, _, k) in enumerate(S) for a, b in k]; runs = []; n = len(S)
    joined = lambda p, q: S[p[0]][0]['nb'] == q[0] and p[2] > S[p[0]][0]['L'] - 1e-6 and q[1] < 1e-6
    for it in items:
        if runs and joined(runs[-1][-1], it): runs[-1].append(it)
        else: runs.append([it])
    if len(runs) > 1 and joined(runs[-1][-1], runs[0][0]): runs[0] = runs.pop() + runs[0]
    out = []
    for r in runs:
        sides = []
        for x, (i, a, b) in enumerate(r):
            s, t, _ = S[i]; o = lambda p: (s['a'][0] + s['d'][0] * p, s['a'][1] + s['d'][1] * p); part = lambda L: [[p - a, y] for p, y in A._cutline(L, a, b)]; first, last = x == 0, x == len(r) - 1
            sides.append(dict(s, a=o(a), b=o(b), L=b - a, S=s['S'] + a, top=_tidy(part(t)), low=part(s['low']), ka=0.0 if first else s['ka'], kb=0.0 if last else s['kb'], na=None if first else x - 1, nb=None if last else x + 1,
                              openings=[dict(q, x=q['x'] - a, Q=[(u - a, v) for u, v in q['Q']]) for q in s['openings'] if q['x'] >= a - 1e-6 and q['x'] + q['w'] <= b + 1e-6]))
        out.append(dict(W, closed=False, sides=sides))
    return out


class _Marked(scn_materials.Skin):
    """a skin whose faces can be told again"""
    def __init__(self, s): self.__dict__.update(s.__dict__); self.name = '\0' + s.name


def _on_line(L, x, y):
    for (a, b), (c, d) in zip(L, L[1:]):
        l = (c - a) ** 2 + (d - b) ** 2; t = max(0.0, min(1.0, ((x - a) * (c - a) + (y - b) * (d - b)) / l)) if l > 1e-12 else 0.0
        if math.hypot(a + (c - a) * t - x, b + (d - b) * t - y) < .012: return True
    return False


def carve(inst, z, tops, core, R, gone=()):
    """builds a wall piece again with new tops: whole faces as before, cuts as rough core. What is left of it in one run keeps its name, further runs are pieces of their own, which are returned"""
    F = Frame(z); W0 = F.W; mats = inst.sp.d['materials']; D = z.data
    class J:
        @staticmethod
        def skin(key): r = z.k.get(key); return scn_materials.Skin(r, mats[scn_materials.split(r)[0]], D['at'], D['q']) if r else None
    own = A._skins(J, z.k); c = scn_materials.Skin(core, mats[scn_materials.split(core)[0]], D['at'], D['q']); mark = _Marked(c); skins = lambda what: mark if what in ('top', 'end') else own(what); W1 = dict(W0, sides=[dict(s, openings=[o for o in s['openings'] if (z.name, id(o)) not in gone]) for s in W0['sides']])
    roll = scenery.Rolls(1, z.name + '#ruin'); plans = _runs(W1, tops); f = W0['out'] < 0; top, end = own('top'), own('end'); T = W0['T']; many = 1 if T < 1.0 else 2; names = {n.key: i for i, n in reversed(list(enumerate(inst.nodes)))}; pos, turn, scale, mirror = z.place; out = []
    def bump(p, how): h = lambda a: 2 * fx.rnd(R.seed, hash_(p), a, 7) - 1; return _add(p, (h(0) * .10 * how, h(1) * .13 * how, h(2) * .10 * how))
    def hash_(p): a = _k(p); return ((a[0] * 73856093) ^ (a[1] * 19349663) ^ (a[2] * 83492791)) & scenery.M32
    def build(plan):
        raw = scenery.Mesh().add(A.wall_mesh(plan, skins, roll, D.get('bottom', False))); m = scenery.Mesh(); k = 0; cuts = []; n = {}
        for t in raw.T:
            for i in range(3): e = frozenset((_k(raw.P[t[i]]), _k(raw.P[t[i - 2]]))); n[e] = n.get(e, 0) + 1
        still = {e for e, i in n.items() if i == 1}               # the open foot stays flat, and so does what meets a whole top
        while k < len(raw.T):
            ink = raw.ink[k]
            if not (ink[0] or '').startswith('\0'):
                m._pen = ink; use = [m.v(*_corner(raw, i)) for i in raw.T[k]]; m.tri(*use, raw.cut[k]); k += 1; continue
            I = [raw.T[k][0], raw.T[k][1], raw.T[k][2], raw.T[k + 1][2]]; k += 2; Q = [raw.P[i] for i in I]; n = raw.N[I[0]]; m._pen = (None, ink[1])
            o = [Q[0], Q[1]] if f else [Q[0], Q[3]]; e = _mul(_add(*o), .5); j = min(range(len(W0['sides'])), key=lambda j: _off(W0['sides'][j], e)); s = W0['sides'][j]; x = (e[0] - s['a'][0]) * s['d'][0] + (e[2] - s['a'][1]) * s['d'][1]; y = e[1] - W0['y']
            if tops[j] is None and abs(n[1]) > .1 or _on_line(s['top'], x, y) and abs(n[1]) > .1 or abs(n[1]) < .1 and (_on_line(s['top'], x, y) or s['na'] is None and x < .012 or s['nb'] is None and x > s['L'] - .012):
                sk = top if abs(n[1]) > .1 else end; u, v = ((s['d'][0], 0.0, s['d'][1]) if abs(n[1]) > .1 else UP), (s['n'][0], 0.0, s['n'][1]); w = [_dot(q, v) for q in Q]; sk = c if sk.band and max(w) - min(w) > sk.height else sk; m.face(Q, sk) if not (sk.band or sk.grain) else A._strip(m, sk, Q, u, v, roll); still |= {frozenset((_k(p), _k(q))) for p, q in zip(Q, Q[1:] + Q[:1])}; continue
            cuts.append((Q, n, ink[1]))
        for Q, n, node in cuts:
            m._pen = (None, node)
            (a, b), (d, g) = ((Q[0], Q[3]), (Q[1], Q[2])) if f else ((Q[0], Q[1]), (Q[3], Q[2]))                       # both from the outer face to the inner one
            A_, B_ = [[p, q] if frozenset((_k(p), _k(q))) in still else [p if t == 0 else q if t == many else bump(_lerp(p, q, t / float(many)), min(1.0, .12 + .45 * T)) for t in range(many + 1)] for p, q in ((a, b), (d, g))]
            i = j = 0
            while i < len(A_) - 1 or j < len(B_) - 1:            # a strip between two rows that need not have as many corners
                if j == len(B_) - 1 or i < len(A_) - 1 and (i + 1) * (len(B_) - 1) <= (j + 1) * (len(A_) - 1): q = [A_[i], A_[i + 1], B_[j]]; i += 1
                else: q = [A_[i], B_[j + 1], B_[j]]; j += 1
                q = q[::-1] if f else q; nn = _cross(_sub(q[1], q[0]), _sub(q[2], q[0]))
                if _len(nn) >= 1e-7: m.face(q, c, [c.plane(p, n) for p in q])
        m._pen = (None, None); G.crease(m, D.get('smooth', 35.0)); w = scenery.Mesh().add(m, D['at'], D['q'])
        if mirror: w.P = [(-x, y, z_) for x, y, z_ in w.P]; w.N = [(-x, y, z_) for x, y, z_ in w.N]; w.T = [(a, c_, b) for a, b, c_ in w.T]
        got = scenery.Mesh().add(w, pos, turn, scale); got.ink = [(a, names.get(b) if b else None) for a, b in got.ink]; return got
    for i, plan in enumerate(plans):
        m = build(plan); P = [s['a'] for s in plan['sides']] + ([] if plan['closed'] else [plan['sides'][-1]['b']]); y = z if not i else copy.copy(z); path = [list(_add(D['at'], qrot(D['q'], (a, 0.0, b))))[::2] for a, b in P]; holes = []
        for o in D.get('openings') or []:                        # those it still has, each with the number its side has now
            e = min((_seg(o['at'][0], o['at'][2], path[j], path[(j + 1) % len(path)])[0], j) for j, s in enumerate(plan['sides']) if any(x['id'] == o['id'] for x in s['openings'])) if any(x['id'] == o['id'] for s in plan['sides'] for x in s['openings']) else (1e9, 0)
            if e[0] < T: holes.append(dict(o, side=e[1]))
        if i: y.src = _src(z); y.id = '%s_%d' % (z.id, i + 1); y.k = dict(z.k, id=y.id); inst.pieces.insert(inst.pieces.index(z) + i, y); out.append(y)
        y.mesh = m; y.C = None; y.data = dict(D, W=plan, closed=plan['closed'], path=path, openings=holes, length_m=sum(s['L'] for s in plan['sides']), high_m=max(p[1] for p in m.P), broken=True)
    if not plans: z.mesh = scenery.Mesh()
    return out


def _seg(x, z, a, b):
    """(how far a place is from the line a-b in plan, how far along)"""
    d = b[0] - a[0], b[1] - a[1]; L = math.hypot(*d) or 1.0; t = max(0.0, min(L, ((x - a[0]) * d[0] + (z - a[1]) * d[1]) / L)); return math.hypot(x - a[0] - d[0] * t / L, z - a[1] - d[1] * t / L), t


def _off(s, p):
    e = (p[0] - s['a'][0], p[2] - s['a'][1]); t = max(0.0, min(s['L'], e[0] * s['d'][0] + e[1] * s['d'][1])); return round(math.hypot(e[0] - s['d'][0] * t, e[1] - s['d'][1] * t), 4)


# ------------------------------------------------------------------ sheets with holes: roofs and floors
def grid(Q, lines):
    """polygons cut along the lines [(direction in plan, [offsets])]"""
    for (dx, dz), at in lines:
        for o in at: Q = [p for q in Q for p in _split(q, lambda p: p[0] * dx + p[2] * dz - o) if p]
    return Q


def shell(Q, keep, low, skins, R, ragged=.12):
    """what is kept of a sheet of polygons, as a closed body: its face, its back (low(point, normal)), and a rim all round, ragged where it broke. skins: back, rim. The face keeps its picture; ink: its (material, node)"""
    m = Sink(); back, rim, ink = skins; E = set(); all_ = set(); N = {}; mv = {}
    for q, k in zip(Q, keep):
        K = [_k(p[0]) for p in q]
        for i, a in enumerate(K):
            all_.add((a, K[(i + 1) % len(K)]))
            if k: E.add((a, K[(i + 1) % len(K)])); N[a] = _add(N.get(a, (0.0, 0.0, 0.0)), q[i][1])
    live = [q for q, k in zip(Q, keep) if k]
    def torn(q, i): a, b = _k(q[i][0]), _k(q[(i + 1) % len(q)][0]); return (b, a) not in E and (b, a) in all_
    for q in live:
        for i in range(len(q)):
            if torn(q, i):
                for j in (i, (i + 1) % len(q)):
                    p, n = q[j][0], q[j][1]; k = _k(p); s = _norm(_cross(_sub(q[1][0], q[0][0]), _sub(q[2][0], q[0][0])), UP); e = _norm(_cross(s, (0.0, 0.0, 1.0) if abs(s[2]) < .9 else (1.0, 0.0, 0.0))); f = _cross(s, e); h = (k[0] * 73856093 ^ k[1] * 19349663 ^ k[2] * 83492791) & scenery.M32
                    mv.setdefault(k, _add(_mul(e, ragged * R('/rag', h, -1, 1)), _mul(f, ragged * R('/rag2', h, -1, 1))))
    for turn in range(5):                                        # a sliver whose corner was torn past its other side would lie on its face
        bad = set()
        for q in live:
            P = [_add(p[0], mv.get(_k(p[0]), (0.0, 0.0, 0.0))) for p in q]
            for i in range(len(q)):
                if len(q) > 2 and _dot(_cross(_sub(P[i - 1], P[i - 2]), _sub(P[i], P[i - 1])), q[0][1]) < -1e-4: bad |= {_k(q[j][0]) for j in (i - 2, i - 1, i)} & set(mv)
        if not bad: break
        for k in bad: mv[k] = _mul(mv[k], .5 if turn < 3 else 0.0)
    for q in live:
        P = [_add(p[0], mv.get(_k(p[0]), (0.0, 0.0, 0.0))) for p in q]; L = [low(a, _norm(N[_k(p[0])], UP)) for a, p in zip(P, q)]; m.put([(a, p[1], p[2]) for a, p in zip(P, q)], ink); n = _mul(_norm(_cross(_sub(P[1], P[0]), _sub(P[2], P[0])), UP), -1.0); m.put([(b, n, back.plane(b, n)) for b in L[::-1]], (back.name, None))
        for i in range(len(q)):
            j = (i + 1) % len(q)
            if (_k(q[j][0]), _k(q[i][0])) not in E: m.face([L[i], L[j], P[j], P[i]], rim)
    return m.m


def polys(mesh, ok): return [[_corner(mesh, i) for i in t] for t, c in zip(mesh.T, mesh.cut) if not c and ok(_norm(_face_n(mesh, t), (0.0, 0.0, 0.0)), t)]


def over(Q, x, z):
    """the height of a sheet of polygons over a place, or None"""
    best = None
    for q in Q:
        for i in range(1, len(q) - 1):
            a, b, c = q[0][0], q[i][0], q[i + 1][0]; d = (b[2] - c[2]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[2] - c[2])
            if abs(d) < 1e-9: continue
            u = ((b[2] - c[2]) * (x - c[0]) + (c[0] - b[0]) * (z - c[2])) / d; v = ((c[2] - a[2]) * (x - c[0]) + (a[0] - c[0]) * (z - c[2])) / d
            if u > -1e-4 and v > -1e-4 and u + v < 1 + 1e-4: y = u * a[1] + v * b[1] + (1 - u - v) * c[1]; best = y if best is None else max(best, y)
    return best


# ------------------------------------------------------------------ the whole of it
class Ruin:
    def __init__(self, inst, s, P):
        self.inst, self.s, self.P = inst, s, P; self.R = _dice(inst.seed, s['seed']); d = inst.sp.d; self.mats = d['materials']; self.built = d['kind'] in ('building', 'kit'); self.fined = False; self.wider = {}
        have = lambda x: x if x and scn_materials.split(x)[0] in self.mats else None; self.timber = have(s.get('timber')); self.core = have(s.get('core')); self.cuts, self.out, self.S, self.fields = {}, set(), [], None; self.info = {'parts': P, 'lost_m3': 0.0, 'heap_m3': 0.0, 'heap_m2': 0.0, 'fallen': {}, 'support': None, 'boxes': [], 'notes': []}; inst.ruin = self.info
        self.spare = set(s['spare']); self.own = {}; self.far = 3.2; self.doors = []; self.flats = []

    def go(self):
        c, w = self.P['collapse'], self.P['wear']; self.sound = sum(len(z.mesh.T) for z in self.inst.pieces if z.owner == 'base')
        if self.built and (c or w > .2 or self.P['growth']): self.collapse(c, w)
        elif c: self.info['notes'].append('collapse left out: only buildings fall down; this takes wear and growth')
        self.boxes()
        if w or self.P['growth'] or self.P['soot']: self.paint()
        if self.built and c and self.fined: self.again()
        if self.P['growth'] and self.s.get('green') and any(z.mesh.T for z in self.inst.pieces): self.grow()

    # -------------------------------------------------------------- collapse
    def collapse(self, c, w):
        inst = self.inst; keep = list(inst.pieces); self._was = was = [(z, z.mesh, z.data, z.C) for z in keep]
        self.trust = {}; self.redone = set()
        if c: self._loose_parts(True)
        for turn in range(5):
            inst.pieces[:] = keep
            for z, m, d, C in was: z.mesh, z.data, z.C = m, d, C
            self.info.update(lost_m3=0.0, heap_m3=0.0, heap_m2=0.0, fallen={}); self.bits = []; self.own = {}; self.redone = set(); self.c = c; self.fall(c, w)
            if not c: return
            self.loose()
            if self.settle(turn == 4): break

    def _root(self, z, I):
        seen = set()
        while z is not None and z.k.get('over') and z.id not in seen: seen.add(z.id); z = I.get(z.k['over'])
        return z

    def fall(self, c, w):
        inst, R = self.inst, self.R; I = {z.id: z for z in inst.pieces if z.owner == 'base'}; mine = [z for z in inst.pieces if z.owner == 'base' and z.id not in self.spare]; self.S = S = []
        if self.core is None: self.core = next((z.k['material'] for z in mine if z.role == 'wall' and z.k.get('material')), None)
        wall = lambda z: z.role == 'wall' and isinstance(z.data, dict) and z.data.get('W')
        if self.core is None: return
        self.doors = []
        for z in mine:
            if wall(z): self.doors += [dict(o, piece=z.name, thick=z.data['W']['T'], room=z.data['closed']) for o in z.data['openings'] if o['height_m'] >= 1.5 and o['width_m'] >= .6 and o['at'][1] < .8]
        turns = [math.tau * (i + R('weak', 1)) / 16 for i in range(16)]; ok = [a for a in turns if all(math.cos(a) * o['out'][0] + math.sin(a) * o['out'][2] < .35 for o in self.doors)] or turns; a = math.radians(self.s['weak_deg']) if self.s['weak_deg'] is not None else ok[int(R('weak', 2) * len(ok))]; self.weak = (math.cos(a), 0.0, math.sin(a))
        self.mass = self.masses(mine)
        roofs = [z for z in mine if z.role == 'roof' and isinstance(z.data, dict) and z.data.get('part') in ('roof', 'dome')]; plans = {}
        for z in mine:
            if wall(z) and not z.k.get('over'): S.append(Stack(z, [y for y in mine if y is not z and wall(y) and y.k.get('over') and self._root(y, I) is z], R))
        for z in roofs:
            r = self._root(z, I); s = next((s for s in S if s.z is r), None); plans[z.name] = plan = self.plan_roof(z, s) if c else None
            if plan and s: s.over += plan['gables']; s.gables.update({g.name: g for g in plan['gables']})
        S.sort(key=lambda s: s.foot)                             # an upper storey after the one it stands on
        for s in S: s.below = [t for t in S if t is not s and s.foot > .2 and t.foot < s.foot - .3 and s.foot - 1.2 < t.top < s.foot + .6]
        for t in S: t.sill = t.top < 1.0 and any(t in s.below for s in S)      # a plinth goes last
        main = sorted((s for s in S if not s.small and not s.turret and not s.below and not s.sill), key=lambda s: -(s.mid[0] * self.weak[0] + s.mid[2] * self.weak[2]))
        for i, s in enumerate(main): s.later = 0.0 if not i else R('later', i, .10, .30)       # one part of a house gives way first
        for s in S: s.lay(self.weak, self.s['course_m']); s.follow()
        for s in S:
            near = [z for z in mine if z.shape == 'buttress' and z.mesh.P] + [t.z for t in S if t is not s and t.small]
            s.brace([((a[0] + b[0]) / 2, (a[2] + b[2]) / 2) for a, b in (z.box() for z in near)])
        for s in S:
            if s.turret:
                for t in S:                                      # a corner with a turret on it holds longer
                    if t is not s and not t.small and not t.turret: t.brace([(s.mid[0], s.mid[2])], 1.7, .16)
                b = min((t for t in S if t is not s and not t.small and not t.turret), key=lambda t: t.find(s.mid[0], s.mid[2])[0], default=None)
                if b and b.find(s.mid[0], s.mid[2])[0] < b.T + 1.7: s.lean_on(b)
        for s in S:
            for j, L in enumerate(s.cells):
                for i, x in enumerate(L): x.cut = self.cuts.get((s.z.name, j, i), 1.0)
            s.more = self.wider.get(s.z.name, 0)
            s.fall(0 if s.z.name in self.mass else c)
            low = max((z.box()[1][1] for z in mine if z.role == 'foot' and z.shape in ('foundation', 'profile') and z.k.get('over') == s.z.id and z.mesh.P), default=0.0)
            for j, L in enumerate(s.cells):                      # a stump stands as high as the plinth round it, whose inner side nobody drew
                for x in L:
                    if x.y < low + .02 < x.top and x.on is None and not any(min(x.s1, o['x'] + o['w']) - max(x.s0, o['x']) > .02 and o['sill'] < low for o in s.W['sides'][j]['openings']): x.y = low + .02
            for z in [s.z] + s.over:
                if z.name not in self.mass: self.wall(z, s, c, w)
        if not c: return
        keep_ = [z for z in mine if z in inst.pieces]
        for z in mine:
            if z not in inst.pieces: continue
            D = z.data if isinstance(z.data, dict) else {}; s = next((s for s in S if s.z is self._root(z, I)), None) if z.k.get('over') else None
            if z.id in self.out: self.lose(z, 'nothing held it'); continue
            if z.shape == 'buttress': self.pier(z); continue
            if c and z.role in ('stair', 'body') and not wall(z) and z.k.get('below') != 'open' and z.box()[0][1] < .3 and z.box()[1][1] > 1.2 and (z.shape == 'stairs' or 'ground' in (z.k.get('rests_on') or ())) and pieces_of(z.mesh)[1:] == []: self.steps(z); continue
            if not wall(z) and not z.k.get('of') and self.unhung(z): self.lose(z, 'what held it fell'); continue
            if z.name in plans: self.roof(z, plans[z.name], c)
            elif D.get('part') == 'slab' or z.role == 'roof' and D.get('path'): self.floor(z, c)
            elif z.k.get('of'): self.fitting(z, I.get(z.k['of']), c)
            elif s and not wall(z) and (z.role != 'foot' or z.shape == 'profile' and z.box()[1][1] - max(0.0, z.box()[0][1]) > 1.2): self.clip(z, s)
            elif D.get('part') in ('beam', 'post') and D.get('from') or z.role == 'post': self.bars(z, c)
        moved = {z.node for z in keep_ if (z not in inst.pieces or z.name in self.info['fallen']) and z.role in HUNG and isinstance(z.node, int) and inst.nodes[z.node].move}
        for z in list(inst.pieces):                              # one thing that moves goes as one: the bars of a grate, a door and its iron
            if z.owner == 'base' and z.node in moved and z.role in HUNG: self.lose(z, 'fell with the rest of it')
        for s in S:
            T = s.T
            for L in s.cells:
                for x in L:
                    if x.lost > 0: v = x.lost * (x.s1 - x.s0) * T * .92; self.info['lost_m3'] += v
        self.heaps(c)

    def masses(self, L):
        """names of what is solid down to the ground: the steps of a temple, a stepped tower, a terrace on them. It has nothing to fall into, so it stays; what stands on it falls"""
        out = {}
        for z in sorted((z for z in L if z.mesh.T and (z.role in ('floor', 'foot') and isinstance(z.data, dict) and z.data.get('part') == 'slab' or z.role == 'wall' and isinstance(z.data, dict) and z.data.get('W'))), key=lambda z: z.box()[1][1]):
            lo, hi = z.box(); W = z.data.get('W')
            if W:
                short = min(hi[0] - lo[0], hi[2] - lo[2]); full = 2 * W['T'] > .8 * short and hi[1] - lo[1] < short; plinth = hi[1] < 1.8 and not z.data.get('openings') and any(y.mesh.T and isinstance(y.data, dict) and y.data.get('part') == 'slab' and abs(y.box()[0][1] - hi[1]) < .15 and all(abs(p - q) < .4 for a, b in zip(y.box(), (lo, hi)) for p, q in ((a[0], b[0]), (a[2], b[2]))) for y in L)      # a ring of stone, filled, with a pavement on it
                if not W['closed'] or not (full or plinth): continue
            X = [(lo[0] + (hi[0] - lo[0]) * a, lo[2] + (hi[2] - lo[2]) * b) for a, b in ((.5, .5), (.2, .2), (.8, .2), (.2, .8), (.8, .8), (.5, .1), (.5, .9), (.1, .5), (.9, .5))]
            if lo[1] < .15 or all(any(a[0] <= x <= b[0] and a[2] <= w <= b[2] and lo[1] - .15 < b[1] < hi[1] + .15 for a, b in out.values()) for x, w in X): out[z.name] = (lo, hi)
        return out

    def apart(self, z):
        """what hangs together no longer is no longer one piece: each part is judged by itself"""
        L = sorted(pieces_of(z.mesh), key=lambda K: (-len(K), K[0]))
        for i, K in enumerate(L[1:], 2): y = copy.copy(z); y.src = _src(z); y.id = '%s_%d' % (z.id, i); y.k = dict(z.k, id=y.id); y.mesh = some(z.mesh, K); y.C = None; self.inst.pieces.insert(self.inst.pieces.index(z) + 1, y)
        if len(L) > 1: z.mesh = some(z.mesh, L[0]); z.C = None

    def on(self, s, z):
        """[(side, number, cell)] of a wall that this piece of it is made of"""
        lo, hi = z.box(); out = []
        for j, w in enumerate(s.W['sides']):
            for i, x in enumerate(s.cells[j]):
                p = s.F.on(w, (x.s0 + x.s1) / 2, deep=s.T / 2)
                if all(a - .1 <= v <= b + .1 for a, v, b in ((lo[0], p[0], hi[0]), (lo[2], p[2], hi[2]))): out.append((j, i, x))
        return out

    def lose(self, z, why):
        s = self.own.get(z.name)
        if s and z.mesh.P and not z.k.get('over'):               # nothing grows on it or bumps into it any more
            for _, _, x in self.on(s, z): x.y = x.foot; x.lost = x.top - x.foot
        if s and z.mesh.P:                                       # its frames and panes go along
            lo, hi = z.box(); root = next((y.id for y in [s.z] + s.over if z.id == y.id or z.id.startswith(y.id + '_')), z.id)
            for y in [y for y in self.inst.pieces if y.k.get('of') == root and y.mesh.P]:
                stay = [k for k, t in enumerate(y.mesh.T) if not all(a - .25 < v < b + .25 for a, v, b in zip(lo, _mid(y.mesh, t), hi))]
                if not stay: self.inst.drop(y); self.info['fallen'][y.name] = 'fell with its wall'
                elif len(stay) < len(y.mesh.T): y.mesh = some(y.mesh, stay); y.C = None
            if not z.k.get('over'):                              # and the courses and cornices on its face
                for y in [y for y in self.inst.pieces if y.shape == 'profile' and y.role != 'wall' and y.k.get('over') == root and y.mesh.T]: self.clip(y, s)
        if z in self.inst.pieces: self.inst.drop(z)
        self.info['fallen'][z.name] = why

    def wall(self, z, s, c, w):
        tops = _new_top(z, s, c, w, self.R); self.own[z.name] = s
        if all(t is None for t in tops): return
        old = z.mesh, z.data; near = lambda j, a, b: [x for x in s.cells[j] if x.s1 > a - .4 and x.s0 < b + .4]
        while True:                                              # an opening the cut runs into goes too, down to its sill: never walled up, or a door would be shut for good
            try: more = carve(self.inst, z, tops, self.core, self.R, s.gone); break
            except (ValueError, scenery.ScnError):
                z.mesh, z.data = old
                O = sorted((h for h in s._holes(z) if (z.name, id(h[5])) not in s.gone and any(x.y < x.top for x in near(*h[:3]))), key=lambda h: min(x.y for x in near(*h[:3])) - h[4])
                if not O: raise
                j, a, b, lo, hi, o = O.pop(0); s.gone.add((z.name, id(o)))
                for x in s.cells[j]:
                    if min(x.s1, b) - max(x.s0, a) > .05: x.y = min(x.y, max(lo, x.foot + .02)); x.tilt = (0.0, 0.0); x.lost = max(0.0, x.top - x.y)
                s.even(); tops = _new_top(z, s, c, w, self.R)
        for y in more: self.own[y.name] = s
        if not z.mesh.T: self.lose(z, 'came down whole')

    def fitting(self, z, host, c):
        """frames, panes, doors: go with their opening, and before it"""
        S = next((s for s in self.S if host is s.z or host in s.over), None)
        if not S or host is None: return
        F = Frame(host); W0 = next((d for y, m, d, C in self._was if y is host), host.data)['W']; O = []
        for j, s in enumerate(W0['sides']):
            for o in s['openings']: p = F.on(s, o['x'] + o['w'] / 2, o['sill'] + o['h'] / 2); O.append((p, (host.name, id(o)) in S.gone))
        if not O: return
        glass = z.role == 'panel' and not z.k.get('node'); part = 'pane' if glass else 'leaf' if z.role == 'panel' else 'frame'; lo = {'pane': .2, 'leaf': .5, 'frame': .56}[part]; stay = []
        for k, t in enumerate(z.mesh.T): p = _mid(z.mesh, t); i = min(range(len(O)), key=lambda i: math.dist(O[i][0], p)); (stay.append(k) if not O[i][1] and c < lo + .3 * self.R(z.name + '/fit', i) else None)
        if len(stay) == len(z.mesh.T): return
        if not stay: self.lose(z, 'fell with its opening'); return
        z.mesh = some(z.mesh, stay)

    def clip(self, z, S):
        """a string course, a cornice, a parapet: gone where the wall behind it is, for its back is open. A tall one, the batter of a mound, goes down with the wall"""
        lo, hi = z.box(); tall = hi[1] - lo[1] > 1.0; need = lo[1] + .4 if tall else max(lo[1] + .6 * (hi[1] - lo[1]), hi[1] - .1); F = S.F; low = lambda x: round(x.y - .04, 4) if tall and x.y < hi[1] - .02 else NONE
        if any(x.y < x.top for L in S.cells for x in L) and any(abs(F.out((0.0, F.W['y'] + p[1], 0.0))[1] - hi[1]) < .008 for s in F.W['sides'] for p in s['top']): z.mesh = scenery.Mesh().add(z.mesh, (0.0, -.012, 0.0)); z.C = None        # the wall's bared top lies in the plane of its own
        if all(x.y >= need and low(x) == NONE for L in S.cells for x in L): return
        out = Sink(); m = z.mesh; runs = []
        for L in S.cells:
            Q = []
            for x in L: Q = (Q[:-1] if Q and Q[-1][1:] == (x.y >= need, low(x)) else Q) + [(x.s1, x.y >= need, low(x))]
            runs.append(Q)
        for t, cut, ink in zip(m.T, m.cut, m.ink):
            c = _mid(m, t); j = S.find(c[0], c[2])[1]; s = S.W['sides'][j]; a = F.on(s, 0.0); d = F.way(s['d']); left = [_corner(m, i) for i in t]
            for end, stays, y in runs[j]:
                if not left: break
                f = lambda p: _dot(_sub(p, a), d) / F.s - end; q, left = (left, []) if end is runs[j][-1][0] else _split(left, f)
                if q and stays and y < NONE: q = _split(q, lambda p: p[1] - y)[0]
                if q and stays: out.put(q, ink, cut)
        if not out.m.T: self.lose(z, 'fell with the wall'); return
        E = {}
        for t in out.m.T:
            for a, b in zip(t, t[1:] + t[:1]): E[_k(out.m.P[a]), _k(out.m.P[b])] = (out.m.P[a], out.m.P[b])
        for y in sorted({y for Q in runs for _, stays, y in Q if stays and y < NONE}):
            on = {k: v for k, v in E.items() if (k[1], k[0]) not in E and all(abs(p[1] - y) < 2e-3 for p in v)}
            if on: _back(out, on, UP, S, self.inst.skin(self.core))
        for L, s in zip(S.cells, S.W['sides']):
            for x in L:
                if x.y >= need:
                    for e, sign in ((x.s0, -1), (x.s1, 1)):
                        if sign < 0 and e < 1e-6 and s['na'] is None or sign > 0 and e > s['L'] - 1e-6 and s['nb'] is None: continue
                        n = _mul(F.way(s['d']), sign); at = F.on(s, e); on = {k: v for k, v in E.items() if (k[1], k[0]) not in E and all(abs(_dot(_sub(p, at), n)) < 2e-3 and abs(_dot(_sub(p, at), F.way(s['n']))) < S.T + .6 for p in v)}
                        if on and tall: _back(out, on, n, S, self.inst.skin(self.core))
                        elif on: _caps(out, on, n, self.inst.skin(self.core), None)
        out.m._pen = (None, None); z.mesh = out.m; z.C = None; self.apart(z)

    def unhung(self, z):
        """a grate in a gateway, a chain, a sign, a lamp on its arm: did the wall it was in, or was fixed to by its top, go?"""
        if z.role not in HUNG or not z.mesh.P: return False
        lo, hi = z.box(); x, w = (lo[0] + hi[0]) / 2, (lo[2] + hi[2]) / 2
        for s in self.S:
            d, j, t = s.find(x, w)
            if d > s.T + .9: continue
            for y in [s.z] + s.over:
                for k, a, b, l, h, o in s._holes(y):
                    if k == j and a - .1 < t < b + .1 and lo[1] < h - .2 and l + .3 < hi[1] < h + .8 and max(hi[0] - lo[0], hi[2] - lo[2]) < b - a + .5: return (y.name, id(o)) in s.gone or any(c.s1 > a + .02 and c.s0 < b - .02 and min(c.y, c.top) < h + .1 for c in s.cells[j])
        if hi[1] - lo[1] < .9 and lo[1] < .6 or z.role in ('beam', 'post'): return False
        held = lost = 0
        for p in z.mesh.P:
            if p[1] < hi[1] - .25 * (hi[1] - lo[1]): continue
            for s in self.S:
                if s.find(p[0], p[2])[0] > s.T + .3: continue
                y, top, _ = s.at(p[0], p[2])
                if top > p[1] - .1: held += 1; lost += y < p[1] - .1
        return held > 0 and lost > .5 * held

    def pier(self, z):
        """a buttress stands no higher than the wall it holds"""
        lo, hi = z.box(); x, w = (lo[0] + hi[0]) / 2, (lo[2] + hi[2]) / 2; s = min(self.S, key=lambda s: s.find(x, w)[0], default=None)
        if not s or s.find(x, w)[0] > s.T + 1.6: return
        y, top, _ = s.at(x, w); y -= .1 + .3 * self.R(z.name + '/pier')
        if y >= min(hi[1], top - .45): return
        if y < s.foot + .55: self.lose(z, 'fell with the wall'); return
        self.crop(z, y)

    def steps(self, z):
        """a solid stair up to a wall, and its landing, goes down with that wall: what led to the walk ends where the wall does now, and the lowest steps stay"""
        lo, hi = z.box(); m = z.mesh; up = [p for p in m.P if p[1] > lo[1] + .6 * (hi[1] - lo[1])]; x, w = (sum(p[i] for p in up) / len(up) for i in (0, 2)); s = min(self.S, key=lambda s: s.find(x, w)[0], default=None)
        if not s or s.find(x, w)[0] > s.T + 1.6: return
        a, b = min(up, key=lambda p: (p[0], p[2])), max(up, key=lambda p: (p[0], p[2])); H = [s.at(a[0] + (b[0] - a[0]) * k / 4, a[2] + (b[2] - a[2]) * k / 4)[:2] for k in range(5)]
        if all(y > t - .5 for y, t in H): return
        y = max(sum(y for y, _ in H) / 5 - .5 + .6 * self.R(z.name + '/steps'), .7 + .6 * self.R(z.name + '/low'))
        if y < hi[1] - .3: self.crop(z, y); self.info['fallen'].setdefault(z.name, 'down to %.1f m with its wall' % y)

    def crop(self, z, y):
        """cut level and closed"""
        out = Sink(); m = z.mesh
        for t, cut, ink in zip(m.T, m.cut, m.ink):
            q = _split([_corner(m, i) for i in t], lambda p: p[1] - y)[0]
            if q: out.put(q, ink, cut)
        if not out.m.T: self.lose(z, 'fell with the wall'); return
        E = {}
        for t in out.m.T:
            for a, b in zip(t, t[1:] + t[:1]): E[_k(out.m.P[a]), _k(out.m.P[b])] = (out.m.P[a], out.m.P[b])
        _caps(out, {k: v for k, v in E.items() if (k[1], k[0]) not in E and all(abs(p[1] - y) < 2e-3 for p in v)}, UP, self.inst.skin(self.core), None); out.m._pen = (None, None); z.mesh = out.m; z.C = None; self.info['fallen'][z.name] = 'broken off'

    def bars(self, z, c):
        """beams and posts one by one: a beam needs both its walls"""
        m = z.mesh; stay = []; n = 0; all_ = pieces_of(m); free = not self.S and z.role == 'post'; last = max(range(len(all_)), key=lambda i: self.R(z.name + '/post', i)) if free and not any(y.role == 'post' and y.owner == 'base' for y in self.inst.pieces[:self.inst.pieces.index(z)]) else -1        # a fence: one post at least stays to show the line
        for i, K in enumerate(all_):
            P = [m.P[v] for k in K for v in m.T[k]]; lo, hi = min(p[1] for p in P), max(p[1] for p in P); far = max(P, key=lambda p: math.dist(p, P[0])); near = max(P, key=lambda p: math.dist(p, far)); ok = True
            if lo > .6 or hi - lo > 1.5:
                for e in (near, far):
                    T = [s for s in self.S if s.foot - .3 < max(e[1], lo + .2) < s.top + .6 and s.find(e[0], e[2])[0] < s.T + .35]
                    if T and max(s.at(e[0], e[2])[0] for s in T) < lo - .1: ok = False
                if hi - lo < .7 * math.dist(near, far) or lo > .6: ok = ok and c < .52 + .34 * self.R(z.name + '/bar', i)
                else: ok = ok and (i == last or c < .50 + (.7 if free else .3) * self.R(z.name + '/post', i))
            if ok: stay += K
            else: n += 1; self.bits.append(((near[0] + far[0]) / 2, (near[2] + far[2]) / 2, .05))
        if not stay: self.lose(z, 'its ends lost their walls')
        elif n: z.mesh = some(m, sorted(stay)); self.info['fallen'][z.name] = '%d of %d fell' % (n, len(all_))

    def stands(self, x, z, y, far=.5):
        """is there a wall under this place that still reaches so high? Where none ever did, posts carry it, and they stand longer"""
        never = True
        for s in self.S:
            if s.find(x, z)[0] < s.T + far:
                now, was, _ = s.at(x, z)
                if now > y: return True
                never = never and was <= y
        return never and self.c < .46 + .2 * self.R('posts', round(x * 3) * 911 + round(z * 3))

    def plan_roof(self, z, S):
        """the covering without its gables and ridge caps, its bays, and the gables as walls"""
        B = self.inst.sp.bases[self.inst.base]; k = dict(z.k); D = z.data; box = D.get('part') == 'roof' and D.get('span_m') and k.get('type') not in A.ROUND + ('flat',) and len(D.get('path') or ()) == 4 and z.shape == 'roof'
        if not box: return {'box': False, 'gables': [], 'Q': polys(z.mesh, lambda n, t: n[1] > .08), 'tv': z.thick_m or .2}
        q = scenery.QID
        for ax, d in (((1.0, 0.0, 0.0), k['rot_deg'][0]), (UP, k['rot_deg'][1]), ((0.0, 0.0, 1.0), k['rot_deg'][2])): q = scenery.qmul(scenery.axis_q(ax, d), q)
        ends = list(D['ends']); at = tuple(k['at']); names = {n.key: i for i, n in reversed(list(enumerate(self.inst.nodes)))}
        def build(**more):
            p = dict(k, ends=['open' if e == 'gable' else e for e in ends], gable_openings=[], gable_pane=None, **more); m = scenery.BUILD['roof'](p, scenery.Rolls(self.inst.sp.d['seed'] * 7919 + p['seed'], '%s/%s' % (self.inst.base, p['id'])), scenery.Job(B, self.inst.sp.d, p, at, q)); m = scenery.Mesh().add(m[0] if isinstance(m, tuple) else m, at, q); m.ink = [(a, names.get(b) if b else None) for a, b in m.ink]; return m
        whole = build(); Q = polys(build(ridge_m=0), lambda n, t: n[1] > .15); p = [(a, b) for a, b in D['path']]; mid = tuple(sum(x) / 4 for x in zip(*p)); ax = G._dir(p[0], p[1]); bz = G._dir(p[0], p[3]); hl, hw = D['length_m'] / 2, D['span_m'] / 2; tv = z.thick_m / math.cos(math.radians(min(70.0, D['pitch_deg']))); y0 = D['foot_m']; gables = []; cs = max(.4, math.cos(math.radians(k['pitch_deg']))); D_ = max(.19, min(.34, hw / cs / 26)); low = tv - .03 + D_ / 2 - D_ / 2 / cs; low = .5 * tv if abs(low - .5 * tv) > .03 else max(.005, low - .03)          # its top stays clear of the end rafters' (a thin roof brings both to one plane)
        where = lambda u, v: (mid[0] + ax[0] * u + bz[0] * v, mid[1] + ax[1] * u + bz[1] * v)
        host = S.z if S else None
        if S and S.over: host = next((y for y in S.over if y.id == k.get('over')), host)
        for i, e in enumerate(ends):
            if e != 'gable' or host is None: continue
            s = 1 if i else -1; n = (ax[0] * s, ax[1] * s); d = (n[1], -n[0]); c0 = where(s * hl, 0); T = min(host.data['W']['T'], .5); a, b = ((c0[0] + d[0] * hw * f, c0[1] + d[1] * hw * f) for f in (-1, 1)); line = []
            for f in range(9): x = 2 * hw * f / 8; o = (a[0] + d[0] * x - n[0] * .03, a[1] + d[1] * x - n[1] * .03); h = over(Q, *o); line.append([x, max(.02, (h if h is not None else y0 + tv) - low - y0)])
            W = A._walls([a, b], False, T, max(h for _, h in line), y=y0); W['sides'][0]['top'] = [list(p) for p in _tidy(line)]
            try: A._put_openings(W, [dict({x: v for x, v in o.items() if x != 'side'}) for o in k['gable_openings'] if (o.get('side') or 0) == i])
            except scenery.ScnError: W['sides'][0]['openings'] = []
            ref = k.get('gable') or host.k['material']; g = scenery.Piece('%s_gable%d' % (z.id, i), {'id': '%s_gable%d' % (z.id, i), 'material': ref, 'inside': None, 'top_material': self.core, 'over': host.id, 'shape': 'wall'}, None, scn_materials.split(ref)[0], z.node, 'wall', T, [host.id], shape='wall'); g.place = ((0.0, 0.0, 0.0), scenery.QID, 1.0, False)
            g.data = dict(part='wall', path=[list(a), list(b)], closed=False, foot_m=y0, level_m=y0, top_m=y0 + W['H'], high_m=y0 + W['H'], openings=[], W=W, at=(0.0, 0.0, 0.0), q=scenery.QID, smooth=35.0, open=['foot']); sk = self.inst.skin(ref); ck = self.inst.skin(self.core); g.mesh = G.crease(A.wall_mesh(W, lambda what: ck if what == 'top' else sk, scenery.Rolls(1, g.id)), 35.0); self.inst.pieces.append(g); gables.append(g)
        n = max(2, int(round(2 * hl / 1.5))); lean = k['type'] == 'lean_to'; far = 2 * hw if lean else hw; m = max(2, int(round(far / 1.5)))
        return {'box': True, 'gables': gables, 'whole': whole, 'Q': Q, 'tv': tv, 'U': [-hl + .16 + (2 * hl - .32) * i / n for i in range(n + 1)], 'V': [hw - far * j / m for j in range(1, m)] + ([] if lean else [0.0] + [-hw + far * j / m for j in range(1, m)]), 'where': where, 'ax': ax, 'bz': bz, 'mid': mid, 'hl': hl, 'hw': hw, 'y0': y0, 'lean': lean, 'ends': ends}

    def roof(self, z, p, c):
        R, inst = self.R, self.inst; k = z.k; cover = inst.skin(k['material']) if k.get('material') else inst.skin(self.core); tim = inst.skin(self.timber or self.core); name = z.name
        if not p['box']:
            hi, lo = max([q[0][1] for f in p['Q'] for q in f] or [0]), min([q[0][1] for f in p['Q'] for q in f] or [0]); g = [i * 1.8 + .4 for i in range(-16, 16)]; wide = max((math.dist(q[i][0], q[i - 1][0]) for q in p['Q'] for i in range(len(q))), default=0); Q = grid(p['Q'], [((1, 0), g), ((0, 1), g)]) if wide > 2.6 else p['Q']; keep = []      # the faces of a dome are small enough as they are
            for f in Q:
                m = _mul(tuple(map(sum, zip(*(v[0] for v in f)))), 1.0 / len(f)); a, b = math.floor((m[0] - .4) / 1.8), math.floor((m[2] - .4) / 1.8); t = .24 + .3 * R(name + '/c', a * 911 + b) + .25 * R.field(name + '/f', m[0] / 2, m[2] / 2) - .12 * (m[1] - lo) / max(.1, hi - lo); wall = min((s.at(m[0], m[2]) for s in self.S), key=lambda x: x[2], default=(9e9, 0, 0)); keep.append(c < t and (wall[2] > 2.2 or wall[0] > min(lo - .4, wall[1] - .1)))
            if all(keep): return
            for f, y in zip(Q, keep):
                if not y: m = _mul(tuple(map(sum, zip(*(v[0] for v in f)))), 1.0 / len(f)); self.bits.append((m[0], m[2], abs(_plan(f)) * p['tv'] * .5))
            if not any(keep): self.lose(z, 'fell in'); return
            self.redone.add(name); z.mesh = G.crease(shell(Q, keep, lambda q, n: _sub(q, _mul(n, p['tv'])), tuple(next(x for x in (y, cover, tim, self.inst.skin(self.core)) if x.band is None) for y in (tim, cover)) + ((None, None),), R), 40.0); self.apart(z); return
        U, V, hw, tv = p['U'], p['V'], p['hw'], p['tv']; at = p['where']; uv = lambda q: ((q[0] - p['mid'][0]) * p['ax'][0] + (q[2] - p['mid'][1]) * p['ax'][1], (q[0] - p['mid'][0]) * p['bz'][0] + (q[2] - p['mid'][1]) * p['bz'][1]); n = len(U)
        foot = [[any(self.stands(*at(max(-p['hl'], min(p['hl'], u + e)), v), p['y0'] - .35) for e in (0.0, -1.3, 1.3)) for v in (-hw + .1, hw - .1)] for u in U]       # the plate on the wall bridges a small gap
        pair = [all(foot[i]) and c < .50 + .32 * R(name + '/pair', i) + .06 * (i in (0, n - 1)) and '%s/%d' % (z.id, i) not in self.out for i in range(n)]
        lim = [.50 + .32 * R(name + '/pair', i) + .06 * (i in (0, n - 1)) for i in range(n)]; W = sorted(V); gone = {}
        M = len(W) + 1; cells = [(i, j) for i in range(n - 1) for j in range(M)]
        def weak(x):
            i, j = x; v = (([-hw] + W + [hw])[j] + ([-hw] + W + [hw])[j + 1]) / 2; side = (p['bz'][0] * self.weak[0] + p['bz'][1] * self.weak[2]) * (1 if v > 0 else -1); return .22 * R(name + '/cell', i * 64 + j) + .7 * R.field(name + '/patch', i / 1.9, j / 1.6) - .05 * side + .05 * abs(v) / hw, x
        turn = {x: .14 + .50 * (k / max(1.0, len(cells) - 1.0)) ** .85 for k, (_, x) in enumerate(sorted(map(weak, cells)))}      # one bay after the other, so that a little more is a little more
        def fate(i, j):
            if (i, j) not in gone: gone[i, j] = c >= min(turn[i, j], lim[i], lim[i + 1]) or not (pair[i] and pair[i + 1])
            return gone[i, j]
        lost = [x for x in cells if fate(*x)]
        if not lost: z.mesh = p['whole']; z.data = dict(z.data, ends=['open' if e == 'gable' else e for e in p['ends']]); z.C = None; return
        ax3, bz3 = p['ax'], p['bz']; o1 = p['mid'][0] * ax3[0] + p['mid'][1] * ax3[1]; o2 = p['mid'][0] * bz3[0] + p['mid'][1] * bz3[1]
        def need(a, b): return a != b
        us = [u + o1 for i, u in enumerate(U[1:-1], 1) if any(need(fate(i - 1, j), fate(i, j)) for j in range(M))]; vs = [v + o2 for j, v in enumerate(W, 1) if any(need(fate(i, j - 1), fate(i, j)) for i in range(n - 1))]
        Q = grid(p['Q'], [(ax3, us), (bz3, vs)]); keep = []
        for f in Q:
            m = _mul(tuple(map(sum, zip(*(v[0] for v in f)))), 1.0 / len(f)); a, b = uv(m); i = min(n - 2, max(0, sum(a > u for u in U) - 1)); j = sum(b > v for v in W); keep.append(not fate(i, j))
        for i, j in lost: q = at((U[i] + U[i + 1]) / 2, ([-hw] + W + [hw])[j] / 2 + ([-hw] + W + [hw])[j + 1] / 2); self.bits.append((q[0], q[1], (U[1] - U[0]) * 2 * hw / M / max(.4, math.cos(math.radians(k['pitch_deg']))) * z.thick_m * .4))
        S = p['Q']; h = lambda u, v: over(S, *at(u, v)); bars = scenery.Mesh(); roll = scenery.Rolls(1, name + '#bars'); D = max(.19, min(.34, hw / max(.4, math.cos(math.radians(k['pitch_deg']))) / 26)); tops = {}
        low = lambda u, v: (lambda y: None if y is None else y - tv - D / 2 + .03)(h(u, v)); P3 = lambda u, v, y: (at(u, v)[0], y, at(u, v)[1])
        bar = lambda a, b, w=.15, d=D: A._bar(bars, tim, tim, a, b, w, d, UP, roll)
        for i, u in enumerate(U):
            if not pair[i]: continue
            bare = {1 if p['lean'] or j >= M / 2 else -1 for j in range(M) for b in (i - 1, i) if 0 <= b < n - 1 and fate(b, j)}
            for s in ((1,) if p['lean'] else (1, -1)):           # those nobody sees are not drawn
                if s not in bare: continue
                a, b = low(u, s * (hw - .12)), low(u, -hw + .12 if p['lean'] else s * .02)
                if a is not None and b is not None: bar(P3(u, s * (hw - .12), a), P3(u, -hw + .12 if p['lean'] else s * .02, b)); tops[i] = b
            if bare and i % 2 == 0 and 0 < i < n - 1: bar(P3(u, -hw + .06, p['y0'] - .03), P3(u, hw - .06, p['y0'] - .03), .17, .2)
        i = 0
        while i < n:
            j = i
            while j + 1 < n and j in tops and j + 1 in tops: j += 1
            if j > i and not p['lean']: [bar(P3(U[x] + .04, 0.0, tops[x] - .1), P3(U[y] - .04, 0.0, tops[y] - .1), .13, .2) for x, y in zip(range(i, j), range(i + 1, j + 1))]
            i = j + 1
        if bars.T: y = inst.add(z.id + '_rafters', G.crease(bars, 30.0), 'beam', self.timber or self.core, z.node, .15, {'part': 'rafters'}); y.rests = [z.k['over']] if z.k.get('over') else None; y.k = {'id': y.id}; self.apart(y)      # each rafter is judged by its own span
        if any(keep):
            rim = inst.skin(k['edge']) if k.get('edge') and not scn_materials.split(k['edge'])[1] else cover; m = shell(Q, keep, lambda q, n_: (q[0], q[1] - tv, q[2]), (tim if tim.band is None else cover, rim if rim.band is None else cover, (None, None)), R, .13)
            if k.get('ridge_m') and not p['lean'] and k.get('cut_m') is None and 0.0 in W:
                rs = inst.skin(k.get('ridge_material') or k['material']); mid = W.index(0.0)
                for i in range(n - 1):
                    if not fate(i, mid) and not fate(i, mid + 1):
                        a, b = [-p['hl'] - k['verge_m'] + .02 if i == 0 else U[i], p['hl'] + k['verge_m'] - .02 if i == n - 2 else U[i + 1]]; X = [(u, h(u, 0.0)) for u in (a, b)]
                        if all(y is not None for _, y in X): A._cap(m, rs, [P3(u, 0.0, y) for u, y in X], k['ridge_m'], roll)
            z.mesh = G.crease(m, 35.0); z.C = None; z.rests = ([z.k['over']] if z.k.get('over') else []) + ([z.id + '_rafters'] if bars.T else []); z.data = dict(z.data, ends=['open'] * 2, open=[]); self.info['fallen'][z.name] = '%d of %d bays open' % (len(lost), len(cells)); self.apart(z)
        else: self.lose(z, 'fell in')

    def floor(self, z, c):
        """an upper floor: droops, opens in the middle, hangs on at the walls"""
        D = z.data; y0 = D['top_m']; R = self.R; name = z.name
        if y0 < .9 or name in self.mass: return
        th = z.thick_m or .2; Q = polys(z.mesh, lambda n, t: n[1] > .9 and _mid(z.mesh, t)[1] > y0 - .03); lo, hi = z.box(); wide = min(hi[0] - lo[0], hi[2] - lo[2]); g = max(1.1, min(1.7, wide / 5))
        X, Z = [[a[i] + (b - a[i]) * f / max(2, round((b - a[i]) / g)) for f in range(1, int(max(2, round((b - a[i]) / g))))] for i, a, b in ((0, lo, hi[0]), (2, lo, hi[2]))]; cell = lambda p: (sum(p[0] > x for x in X), sum(p[2] > x for x in Z)); mid = lambda i, L, a, b: (([a] + L + [b])[i] + ([a] + L + [b])[i + 1]) / 2; keep = {}; under = any(y.role == 'beam' and y.mesh.P and y.box()[1][1] > y0 - th - .15 and y.box()[1][1] < y0 for y in self.inst.pieces)
        rim = max(.75, .25 + .5 * max((b - a) / (len(L) + 1) for L, a, b in ((X, lo[0], hi[0]), (Z, lo[2], hi[2])))); lies = max(.1, th / 2)          # the cells along the walls, however wide a cell is; a deck laid on a wall's top is held by it too
        def near(x, w):
            best = (1e9, 1e9, 0)
            for s in [s for s in self.S if s.foot < y0 - .3 and s.top > y0 - .7] or self.S: h, t, d = s.at(x, w); best = min(best, (max(0.0, d - s.T), h, t))
            return best
        for i in range(len(X) + 1):
            for j in range(len(Z) + 1):
                x, w = mid(i, X, lo[0], hi[0]), mid(j, Z, lo[2], hi[2]); d, h, was = near(x, w); y1 = min(y0, was); e = min(1.0, d / max(.6, wide / 2 - .3)); t = (.32 if z.role == 'roof' else .38) + .22 * R(name + '/fl', i * 64 + j) + .20 * R.field(name + '/ff', i / 1.7, j / 1.7) + .16 * (1 - e); firm = d < 1.0 and h > y0 - .6 and any(abs(s.foot - y0) < .5 and (s.below or s.foot > .5) for s in self.S); keep[i, j] = [firm or c < t and (d > rim + .05 or h > y1 - lies) and (c < .66 or d < rim), firm or d < rim and h > y1 - lies, d]      # a storey that stands on it keeps its edge there
               
        todo = [k for k, v in keep.items() if v[0] and v[1]]; held = set(todo)
        while todo:
            i, j = todo.pop()
            for q in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
                if q in keep and keep[q][0] and q not in held: held.add(q); todo.append(q)
        if len(held) == len(keep): return
        nx, nz = len(X) + 1, len(Z) + 1; XC = [x for i, x in enumerate(X) if len(held) == nx * nz and i % 2 == 0 or any(((i, j) in held) != ((i + 1, j) in held) for j in range(nz))]; ZC = [x for j, x in enumerate(Z) if len(held) == nx * nz and j % 2 == 0 or any(((i, j) in held) != ((i, j + 1) in held) for i in range(nx))]
        Q = grid(Q, [((1, 0), XC), ((0, 1), ZC)]); K = [cell(_mul(tuple(map(sum, zip(*(v[0] for v in f)))), 1.0 / len(f))) in held for f in Q]; sag = 0.0 if under else .3 * min(1.0, max(0.0, c - .2) / .35)
        for f, k in zip(Q, K):
            if not k: m = _mul(tuple(map(sum, zip(*(v[0] for v in f)))), 1.0 / len(f)); self.bits.append((m[0], m[2], abs(_plan(f)) * th * .2))
        if not any(K): self.lose(z, 'fell through'); return
        self.redone.add(name)
        if sag: Q = [[((p[0], p[1] - sag * _smooth(near(p[0], p[2])[0] / max(.8, wide / 2)), p[2]), n, uv) for p, n, uv in f] for f in Q]
        k = z.k; top = self.inst.skin(k['material']) if k.get('material') else self.inst.skin(self.core); b = self.inst.skin(k['under']) if k.get('under') not in (None, 'soffit', 'full', 'none') else top; z.mesh = G.crease(shell(Q, K, lambda p, n: (p[0], p[1] - th, p[2]), (b if b.band is None else top, top if top.band is None else self.inst.skin(self.core), (None, None)), R, .16), 25.0); z.C = None; z.data = dict(z.data, open=[]); self.info['fallen'][name] = '%d of %d parts left' % (len(held), len(keep)); self.apart(z)

    # -------------------------------------------------------------- what lies there
    def ground_at(self, x, z):
        best = 0.0
        for f in self.flats:
            if f[1] < .9 and G.in_poly(f[0], (x, z)): best = max(best, f[1])
        return best

    def lane(self, x, z, more=0.0):
        """on the way to a door?"""
        for o in self.doors:
            r = x - o['at'][0], z - o['at'][2]; a = r[0] * o['out'][0] + r[1] * o['out'][2]; b = abs(-r[0] * o['out'][2] + r[1] * o['out'][0])
            if -o['thick'] - (2.0 if o['room'] else self.far) < a < self.far and b < o['width_m'] / 2 + .3 + more: return True
        return False

    def clear(self, x, z, e):
        """0 on the way to a door, 1 well beside it: heaps end there in a slope"""
        return next((q / 5.0 for q in range(5) if self.lane(x, z, e + .35 * q)), 1.0)

    def heaps(self, c):
        inst, R, P = self.inst, self.R, self.P; self.flats = [([tuple(p) for p in z.data['path']], z.data['top_m']) for z in inst.pieces if isinstance(z.data, dict) and z.data.get('part') == 'slab' and z.data['top_m'] < .9]
        tan = math.tan(math.radians(P['angle_deg'])); kept = P['kept']; X = []; due = 0.0
        for s in self.S:
            for L, w in zip(s.cells, s.W['sides']):
                for x in L:
                    if x.lost < .25: continue
                    v = x.lost * (x.s1 - x.s0) * s.T; due += 1.4 * kept * v; n = max(1, int(round((x.s1 - x.s0) / .6))); both = self.s['sides'] == 'both'; h = math.sqrt((1.4 if both else 2.8) * kept * x.lost * s.T * tan) * min(1.0, .5 + .5 * x.lost) * (.4 + .6 * x.lost / max(.1, x.top - x.foot))
                    for i in range(n):
                        p = s.F.on(w, x.s0 + (x.s1 - x.s0) * (i + .5) / n, deep=s.T / 2); o = s.F.way(w['n']); y = h * R(s.z.name + '/heap', len(X), .82, 1.12) * (.12 + 1.38 * _smooth((R.field('clump', p[0] / 3.1, p[2] / 3.1) - .28) / .44))      # it lies in heaps, with ground between
                        if y > .3: X.append((p[0], p[2], y, s.T / 2, o[0], o[2]))
        bits = [(x, z, v * kept * 1.2) for x, z, v in self.bits if v * kept > .01]; due += sum(b[2] for b in bits); side = self.s['sides']
        if not X and not bits or kept <= 0: return
        big = max([x[2] for x in X] or [.3]); self.far = max(3.2, big / tan + 1.5); g = max(1.0, min(1.7, big / tan / 2.0)); reach = big / tan + 1.2; pts = [(x[0], x[1]) for x in X] + [(b[0], b[1]) for b in bits]; x0, x1 = min(p[0] for p in pts) - reach, max(p[0] for p in pts) + reach; z0, z1 = min(p[1] for p in pts) - reach, max(p[1] for p in pts) + reach; nx, nz = int((x1 - x0) / g) + 2, int((z1 - z0) / g) + 2
        while nx * nz > 900: g *= 1.15; nx, nz = int((x1 - x0) / g) + 2, int((z1 - z0) / g) + 2
        def field(x, z, k=1.0):
            h = 0.0
            for a, b, y, t, ox, oz in X:
                r = x - a, z - b; d = math.hypot(*r)
                if side != 'both' and (r[0] * ox + r[1] * oz) * (1 if side == 'out' else -1) < -t: continue
                h = max(h, y * k - max(0.0, d - t) * tan)
            for a, b, v in bits:
                d = math.hypot(x - a, z - b)
                if d < 1.5: h += v * k * .42 * (1 - d / 1.5)
            return h * self.clear(x, z, .55 * g) * (.86 + .28 * R.field('heap', x / 1.1, z / 1.1))
        N = {}; k = 1.0
        for i in range(nx):
            for j in range(nz): N[i, j] = (x0 + (i + .3 * R('gx', i * 997 + j, -1, 1)) * g, z0 + (j + .3 * R('gz', i * 997 + j, -1, 1)) * g)
        for _ in range(3):
            H = {q: field(x, z, k) for q, (x, z) in N.items()}; vol = sum(H.values()) * g * g
            if vol > 1e-6: k = max(.6, min(1.6, k * (due / vol) ** .4))
        H = {q: field(x, z, k) for q, (x, z) in N.items()}; under = {q for q, (x, z) in N.items() if H[q] > .06 and self.buried(x, z, H[q])}; self.info['heap_m3'] = round(sum(H.values()) * g * g, 2); body = {q for q, (x, z) in N.items() if any(d < s.T + .1 and s.W['closed'] and G.in_poly(s.ring, (x, z)) for s in self.S for d in [s.find(x, z)[0]])}; cover = 0.0; self.field = lambda x, z: field(x, z, k); self.g = g; m = scenery.Mesh(); V = {}; sk = inst.skin(self.core)
        def v(q):
            if q not in V: (x, z), h = N[q], H[q]; b = self.ground_at(x, z); V[q] = (x, b + (h if h > .06 else -.07), z)
            return V[q]
        for i in range(nx - 1):
            for j in range(nz - 1):
                a, b, d, e = (i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)
                for t in ((a, e, d), (a, d, b)) if R('diag', i * 997 + j) < .5 else ((a, e, b), (b, e, d)):
                    if max(H[q] for q in t) <= .06 or all(q in under for q in t): continue
                    f = [v(q) for q in t]; cover += g * g / 2 * (max(H[q] for q in t) > .15 and sum(q in body for q in t) < 2); n = _norm(_cross(_sub(f[1], f[0]), _sub(f[2], f[0])), UP); m.face(f, sk, [sk.uv(p[0], -p[2]) for p in f], n)
        self.info['heap_m2'] = round(cover, 1)
        if m.T: G.crease(m, 65.0); y = inst.add('ruin_heap', m, 'body', self.core, 'body', .2, {'part': 'heap'}); y.k = {'id': 'ruin_heap'}; y.rests = ['ground']
        self.rocks(X, bits, big, tan)

    def buried(self, x, z, h):
        """in the body of a wall that still stands higher"""
        return any((d < s.T - .05 or s.fat) and d > .12 and s.W['closed'] and G.in_poly(s.ring, (x, z)) and y > s.foot + h + .3 for s in self.S if s.foot < 1 for y, _, d in [s.at(x, z)])

    def rocks(self, X, bits, big, tan):
        inst, R = self.inst, self.R; T = max([s.T for s in self.S] or [.4]); V = self.info['lost_m3']; m = scenery.Mesh(); n = int(min(13, 2 + 2.0 * math.sqrt(V)) * (.5 + .5 * self.P['kept'])) if X else 0; n = min(n, max(3, int(.009 * self.sound))); made = 0; mat = self.S[0].z.k['material'] if self.S else self.core
        sk = inst.skin(mat if not scn_materials.split(mat)[1] else self.core)
        for i in range(4 * n):
            if made >= n: break
            a, b, h, t, ox, oz = X[int(R('rk', i) * len(X))]
            if h < .6 * big * R('rb', i): continue
            far = R('rf', i); s = 1 if self.s['sides'] == 'out' or self.s['sides'] == 'both' and R('rs', i) < .6 else -1; d = t + h / tan * (.35 + .95 * far); w = R('ra', i, -.6, .6); x, z = a + s * ox * d - oz * w * d, b + s * oz * d + ox * w * d
            size = (.38 + .22 * T) * (.55 + .8 * far) * R('rz', i, .8, 1.2)
            if self.lane(x, z, size) or any(q.find(x, z)[0] < q.T + size * .8 for q in self.S): continue
            made += 1; y = self.ground_at(x, z) + self.field(x, z) + size * .2; q = scenery.qmul(scenery.axis_q(UP, 360 * R('ry', i)), scenery.qmul(scenery.axis_q((1.0, 0.0, 0.0), R('rx', i, -24, 24)), scenery.axis_q((0.0, 0.0, 1.0), R('rw', i, -24, 24)))); L = (1.25, .72, .9); C = {}
            for e in range(8): f = [1 if e >> j & 1 else -1 for j in range(3)]; C[e] = _add((x, y, z), qrot(q, tuple(size * L[j] * .55 * f[j] * R('rc%d' % j, i * 8 + e, .72, 1.05) for j in range(3))))
            for F in ((2, 6, 7, 3), (4, 5, 7, 6), (1, 0, 2, 3), (0, 4, 6, 2), (5, 1, 3, 7)): m.face([C[e] for e in F], sk)
        if m.T: y = inst.add('ruin_blocks', m, 'loose', sk.ref, 'body', .3, {'part': 'blocks'}); y.k = {'id': 'ruin_blocks'}; y.rests = ['ground']
        lost = [b for b in bits]; m = scenery.Mesh(); roll = scenery.Rolls(1, 'ruin#timber'); n = min(4, int(len(lost) ** .75), 1 + int(self.sound / 400)) if self.timber else 0; made = 0
        for i in range(5 * n):
            if made >= n: break
            a, b, _ = lost[int(R('tk', i) * len(lost))]; w = R('ta', i) * math.tau; l = R('tl', i, 1.3, 2.7); p, q = (a, b), (a + math.cos(w) * l, b + math.sin(w) * l)
            if any(self.lane(*x, .15) or any(s.find(*x)[0] < s.T + .15 for s in self.S) for x in (p, q)) or not any(s.W['closed'] and all(G.in_poly([s.F.on(e, 0)[::2] for e in s.W['sides']], x) for x in (p, q)) for s in self.S): continue
            f = lambda x: self.ground_at(*x) + self.field(*x); y0, y1 = f(p) + .02, f(q) + .05 + .5 * R('tu', i) * (R('tv', i) < .5); mid = f(((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)); y1 = max(y1, 2 * mid - y0); made += 1; t = inst.skin(self.timber); A._bar(m, t, t, (p[0], y0, p[1]), (q[0], y1, q[1]), .15, .18, UP, roll)
        if m.T: y = inst.add('ruin_timbers', G.crease(m, 30.0), 'loose', self.timber, 'body', .15, {'part': 'timbers'}); y.k = {'id': 'ruin_timbers'}; y.rests = ['ground']

    # -------------------------------------------------------------- does it stand
    def _loose_parts(self, learn=False):
        """[(piece, its triangles)] that nothing holds. A piece may lie a hand's width from what it rests on in the sound building already (a terrace with "rests_on", a tie before its wall, a hat over a lantern):
        learn finds how far, once, before anything falls, and it is held for as long as something is as near as that"""
        from lowpoly import anchor
        P, T, comp = [], [], []; wide = 60.0; trust = self.trust
        for z in self.inst.pieces:
            if z.role == 'growth' or not z.mesh.T: continue
            o = len(P); P += z.mesh.P
            for K in pieces_of(z.mesh): a = len(T); T += [tuple(v + o for v in z.mesh.T[k]) for k in K]; comp.append((z, K, list(range(a, len(T)))))
        o = len(P); P += [(-wide, 0.0, -wide), (wide, 0.0, -wide), (wide, 0.0, wide), (-wide, 0.0, wide)]; g = [len(T), len(T) + 1]; T += [(o, o + 1, o + 2), (o, o + 2, o + 3)]; fine = min(.02, .8 * anchor.size_gap(P)); held = list(g)
        def look(L): got = {int(n.split(':')[0]) for n, _, _ in anchor.find_floating(P, T, [('%d:' % i, comp[i][2]) for i in L], held, fine)}; held.extend(t for i in L if i not in got for t in comp[i][2]); return [i for i in L if i in got]
        left = look(range(len(comp))); bx = anchor._boxes(P, T, range(len(T))) if left and (learn or trust or self.redone) else None
        own = lambda z: z.name if z.name in trust or z.name in self.redone else z.name.rsplit('_', 1)[0]          # hat_2 is what is left of hat
        def slack(z): n = own(z); r = trust.get(n, 0); return r if r is None or n not in self.redone or self.c > .5 else r + (z.thick_m or .2)      # drawn anew with a ragged rim: it lies a little off, while most of it is there
        for far in (.05, .1, .2, .35, .6, 1.0, None) if learn else (0,):
            while left:
                reach = {i: far if learn else slack(comp[i][0]) for i in left if learn or own(comp[i][0]) in trust or own(comp[i][0]) in self.redone}; near = [i for i, r in reach.items() if r is None or anchor._held(P, T, comp[i][2], held, bx, bx, r + .01)]
                if not near: break
                if learn:
                    for i in near: n = comp[i][0].name; trust[n] = None if far is None or n in trust and trust[n] is None else max(far, trust.get(n, 0))
                for i in near: held.extend(comp[i][2])
                left = look([i for i in left if i not in near])
        return [comp[i][:2] for i in left]

    def loose(self):
        """takes away every loose part that touches nothing that is held"""
        bad = {}
        for z, K in self._loose_parts(): bad.setdefault(id(z), (z, set()))[1].update(K)
        for z, K in bad.values():
            if z.k.get('of') and z.role in ('trim', 'panel') and len(K) < len(z.mesh.T) or z.shape == 'leaf': continue
            stay = [k for k in range(len(z.mesh.T)) if k not in K]
            if stay: z.mesh = some(z.mesh, stay); z.C = None
            else: self.lose(z, 'nothing held it')

    def again(self):
        """walls with more corners measure a hair differently: a timber that was only just held goes now"""
        from lowpoly import str_support as U
        I = {z.name: z for z in self.inst.pieces}; bad = [I[f.piece] for f in U.judge(self.inst).findings if f.grade == U.GRADES[2] and f.piece in I and I[f.piece].role in ('beam', 'post', 'floor', 'roof') and f.piece not in self.own]
        for z in bad: self.lose(z, 'its ends lost their walls')
        if bad: self.loose()

    def settle(self, last):
        """True when what is left may stand"""
        from lowpoly import str_support as U
        bad = []
        for _ in range(6):
            if not any(z.owner == 'base' and z.mesh.T for z in self.inst.pieces): bad = []; break
            r = U.judge(self.inst); I = {z.name: z for z in self.inst.pieces}; cut = lambda n: n in I and isinstance(I[n].data, dict) and I[n].data.get('broken')
            F = [f for f in r.findings if not (f.test in ('lean', 'openings') and cut(f.piece.split(' side ')[0]))]; F = [f for f in F if not (f.test == 'wall' and self.low(I.get(f.piece), f))]; bad = [f for f in F if f.grade == U.GRADES[2]]; self.info['support'] = U.GRADES[max([U.GRADES.index(f.grade) for f in F] or [0])]                    # a round wall with one side down has its middle elsewhere: it has not leaned
            redo = False; hit = False; seen = set()
            for f in bad:
                z = I.get(f.piece); s = self.own.get(z and z.name)
                if z is None or z not in self.inst.pieces: continue
                if s and z.box()[1][1] < 1.3 and z.box()[1][1] < s.top - 1: self.lose(z, 'a stump that nothing steadied'); hit = True; continue
                if s and s.below and f.test == 'overhang' and not last and self.wider.get(s.z.name, 0) < 2:
                    if not redo or s.z.name not in seen: self.wider[s.z.name] = self.wider.get(s.z.name, 0) + 1; seen.add(s.z.name)
                    redo = True; continue
                if s and s.below and (last or f.test in ('ground', 'overhang')): self.lose(z, 'nothing under it'); hit = True; continue
                if s and last and f.test == 'balance': self.lose(z, 'it leaned too far'); hit = True; continue
                if s and not last:                               # lower where it stands badly, not all of the wall
                    redo = True; k = min(.8, .92 * f.limits[2] / f.value) if f.test == 'wall' and f.limits and f.limits[2] and f.value else .8
                    for j, i, x in self.on(s, z): self.cuts[s.z.name, j, i] = self.cuts.get((s.z.name, j, i), 1.0) * k
                elif z.role != 'foot' and z.id != 'ruin_heap' and not (s and not z.k.get('over')): self.lose(z, f.text.split(': ', 1)[-1].split('.')[0]); hit = True
            if redo: return False
            if not hit: break
            self.loose()
        self.info['left'] = [f.text for f in bad]; return True

    def low(self, z, f):
        """walls that touch are judged as one, with the height of the tallest and the thickness of the thinnest: does this one, broken lower, stand by its own height?"""
        s = self.own.get(z and z.name)
        if not s or not z.mesh.P or 'alone' in f.text: return False
        lo, hi = z.box(); h = hi[1] - max(0.0, lo[1]); return 1.25 * h < f.value * s.T and h / s.T < f.limits[2]

    def boxes(self):
        """how high each cell of the walls still stands, for measure(); and the walls as boxes, for colliders"""
        for s in self.S:
            for L in s.cells:
                for x in L: self.info.setdefault('cells', []).append((round(x.s1 - x.s0, 3), round(max(0.0, min(x.y, x.top) - x.foot), 3), round(x.top - x.foot, 3)))
        self.info['boxes'] = [dict(b, piece=z.id) for z in self.inst.pieces if _wall(z) for b in wall_boxes(z)]

    # -------------------------------------------------------------- wear, in the vertex colours
    def paint(self):
        inst, R = self.inst, self.R; w, g, soot = self.P['wear'], self.P['growth'], self.P['soot']; O = []; lo = min([p[1] for z in inst.pieces for p in z.mesh.P] or [0]); hi = max([p[1] for z in inst.pieces for p in z.mesh.P] or [1]); tall = max(.1, hi - max(0.0, lo)); splash = min(.7, .3 * tall); fire = {}
        for z in inst.pieces:
            if z.role == 'wall' and isinstance(z.data, dict):
                for o in z.data.get('openings') or []: O.append((o['at'], o['out'], o['width_m'], o['height_m'], o['at'][1] > .8 or o['height_m'] < 1.4))
        def by(p):
            for a, out, wide, high, sill in O:
                r = _sub(p, a); d = r[0] * out[0] + r[2] * out[2]; b = abs(r[2] * out[0] - r[0] * out[2])
                if -.1 < d < .35 and b < wide / 2 + .45: yield max(0.0, 1 - max(0.0, b - wide / 2) / .45), r[1], high, sill
        self.spare_t = 1.16 * self.sound - sum(len(z.mesh.T) for z in inst.pieces)
        for z in inst.pieces:
            if z.role == 'growth' or not z.mesh.T: continue
            if z.role == 'wall' and self.built and O and (w > .1 or soot): self._fine(z, O)
            stone = z.role in ('wall', 'foot', 'arch', 'floor', 'body', 'post', 'stair', 'roof', 'loose', 'trim'); inner = z.role in ('beam', 'floor')
            def f(p, n, stone=stone, inner=inner):
                q = 1 - w * (.04 + .16 * R.field('grime', p[0] * .7 + p[1] * .5, p[2] * .7 - p[1] * .4)); q *= 1 - .34 * w * max(0.0, 1 - max(0.0, p[1]) / splash); green = 0.0
                for b, y, high, sill in by(p) if stone else ():
                    if sill and -1.6 < y < .05: q *= 1 - .36 * w * b * (1 + y / 1.6)
                    if soot and high - .3 < y < high + 1.7: q *= 1 - .72 * soot * b * (1 - max(0.0, y - high) / 1.7)
                if soot: q *= 1 - soot * ((.45 if inner else .12) + .25 * R.field('soot', p[0] * .6, p[2] * .6 + p[1] * .5))
                if stone and g: green = .52 * min(1.0, g / .3) * self.damp(p, n, g)
                return q * (1 - .34 * green), q * (1 - .12 * green), q * (1 - .52 * green)
            inst.shade(z, f)

    def _fine(self, z, O):
        """corners where a stain needs them: near the ground, under sills, over heads"""
        if len(z.mesh.T) > 700 or z.C or (z.data.get('foot_m') or 0) > .3: return       # what stands on another storey was judged as it is
        near = lambda p: p[1] < .8 or any(abs(p[1] - a[1]) < 1.7 + h * (p[1] > a[1]) and math.hypot(p[0] - a[0], p[2] - a[2]) < wide + .8 for a, _, wide, h, _ in O); old = z.mesh
        for lim in (2.1, 3.2):                                   # as fine as the building can afford
            m = scenery.Mesh().add(old); refine_where(m, lim, near); more = len(m.T) - len(old.T)
            if more <= self.spare_t: self.spare_t -= more; z.mesh = m; self.fined = True; break
        if self.P['soot'] < .2: return
        head = lambda p: any(h - .8 < p[1] - a[1] < h + 3.6 and math.hypot(p[0] - a[0], p[2] - a[2]) < wide / 2 + 2.4 for a, _, wide, h, _ in O); old = z.mesh
        for lim in (.9, 1.3, 1.8, 2.4):                               # soot over a head is a small mark with a soft edge
            m = scenery.Mesh().add(old); refine_where(refine_where(m, lim, head), lim, head); more = len(m.T) - len(old.T)
            if more <= self.spare_t: self.spare_t -= more; z.mesh = m; return

    # -------------------------------------------------------------- what grows
    def damp(self, p, n, g):
        """0 bare .. 1 green: growth lies in patches with bare stone between, more of them on what is level, on the side away from the sun and near the ground"""
        R = self.R; f = .62 * R.field('damp', p[0] / 2.4, p[2] / 2.4 + .5 * p[1]) + .38 * R.field('damp2', p[0] / .9 + p[1], p[2] / .9); cover = min(.8, g * (.42 + .26 * max(0.0, n[1]) + .34 * max(-.3, n[0] * SHADE[0] + n[2] * SHADE[2]) + .16 * max(0.0, 1 - max(0.0, p[1]) / 1.2)))
        return _smooth((f - .84 + .68 * cover) / .16 + .5)

    def touches(self):
        """f(place): is there a face of the building close enough to cling to"""
        from lowpoly import anchor
        B = [z for z in self.inst.pieces if z.owner == 'base' and z.role == 'wall' and z.mesh.T]; gap = min(.1, .8 * anchor.size_gap([p for z in B for p in z.mesh.P])); C = {}
        for z in B:
            for t in z.mesh.T:
                q = [z.mesh.P[v] for v in t]; lo, hi = [[f(p[j] for p in q) for j in range(3)] for f in (min, max)]
                for i in range(math.floor(lo[0] - gap), math.floor(hi[0] + gap) + 1):
                    for k in range(math.floor(lo[2] - gap), math.floor(hi[2] + gap) + 1): C.setdefault((i, k), []).append((lo, hi, q))
        def near(p): return any(all(a - gap <= v <= b + gap for a, v, b in zip(lo, p, hi)) and math.dist(p, anchor.closest_on_tri(p, *q)[0]) <= gap for lo, hi, q in C.get((math.floor(p[0]), math.floor(p[2])), ()))
        return near, gap

    def grow(self):
        inst, R, g = self.inst, self.R, self.P['growth']; B = table()['growth']; dense = (B.get(self.s['biome']) or B['temperate'])['dense']; G_ = g * dense; S = {k: [] for k in GROUPS}; have = set(dict(inst.sp.groups)); lo = [min(p[j] for z in inst.pieces for p in z.mesh.P) for j in range(3)]; hi = [max(p[j] for z in inst.pieces for p in z.mesh.P) for j in range(3)]
        small = 1.0 if self.built else max(.12, min(1.0, max(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]) / 3.5)); solid = [z for z in inst.pieces if z.role != 'growth' and z.mesh.T]
        if not self.flats: self.flats = [([tuple(p) for p in z.data['path']], z.data['top_m']) for z in inst.pieces if isinstance(z.data, dict) and z.data.get('part') == 'slab' and z.data['top_m'] < .9]
        Q = [[_corner(z.mesh, i) for i in t] for z in inst.pieces if z.id == 'ruin_heap' for t in z.mesh.T if _face_n(z.mesh, t)[1] > 0]
        def lies(x, z): y, f = over(Q, x, z), self.ground_at(x, z); return f if y is None else max(f, y)      # what is drawn there, not what was meant
        def put(group, p, growth, up, scale=1.0, node=0, ground=False, rank=None): s = scenery.Socket(group, len(S[group]), p, growth, up, .5, scale, 0.0, ground); s.node = node; s.rank = R('rank' + group, len(S[group])) if rank is None else rank; S[group].append(s)
        def ways(n): return _norm(_cross(n, (0.0, 0.0, 1.0) if abs(n[2]) < .9 else (1.0, 0.0, 0.0)))
        for zi, z in enumerate(solid):                           # moss: on what lies level, more of it on the shaded side
            if z.shape == 'leaf' or z.role in ('panel', 'beam', 'trim') or z.id == 'ruin_timbers': continue
            m = z.mesh; rank = 0
            for k, t in enumerate(m.T):
                n = _face_n(m, t); area = _len(n) / 2; n = _norm(n, UP)
                if n[1] < .55 or m.cut[k]: continue
                c = _mid(m, t); shade = n[0] * SHADE[0] + n[2] * SHADE[2]; indoors = z.role == 'floor' and c[1] < .9
                if z.role == 'roof' and shade < -.05 and R('rm', zi * 4099 + k) > .25: continue
                want = area / (small * small) * (.42 if z.role == 'roof' else .5 if z.role == 'wall' else .16 if indoors else .30) * G_ * (1 + .8 * shade) * (0 if self.damp(c, n, G_) < .35 else 1.7); i = 0
                e = max(math.dist(m.P[t[0]], m.P[t[1]]), math.dist(m.P[t[1]], m.P[t[2]]), math.dist(m.P[t[2]], m.P[t[0]])); thin = 2 * area / max(1e-6, e); lim = min(1.1, 1.5 * (min(thin, z.thick_m or thin) if z.role == 'wall' else thin))
                if lim < .42: continue
                while want > 0 and i < 8:
                    if R('mo', zi * 65537 + k * 16 + i) < want:
                        a, b = R('ma', zi * 65537 + k * 16 + i) ** .5, R('mb', zi * 65537 + k * 16 + i); p = _add(_add(_mul(m.P[t[0]], 1 - a), _mul(m.P[t[1]], a * (1 - b))), _mul(m.P[t[2]], a * b)); p = _lerp(p, c, .35)
                        if not self.lane(p[0], p[2], .1) or p[1] > 2.4: put('ruin_moss', _add(p, _mul(n, .018 * small)), n, ways(n), lim * small * (.75 + .4 * R('ms', k * 16 + i)), m.ink[k][1] if m.ink[k][1] is not None else z.node)
                    want -= 1; i += 1
        near, reach = self.touches() if self.S else (None, 0.0)
        for si, s in enumerate(s for s in self.S if s.foot < 1): # ivy: climbs from the ground, higher the older; keeps off openings
            Z = [(z.box()[0][1], z.box()[1][1], z.node) for z in inst.pieces if self.own.get(z.name) is s and z.mesh.P]; H = [(o, F) for z in inst.pieces if self.own.get(z.name) is s for F in [Frame(z)] for x in F.W['sides'] for o in [(q, x) for q in x['openings']]]; closed = s.W['closed']
            for j, w in enumerate(s.W['sides']):
                n = s.F.way(w['n']); d = s.F.way(w['d']); U_ = max(1.0, min(1.8, (s.top - max(0.0, s.foot)) / 3.6)); num = max(1, int(round(w['L'] / (.95 * U_))))
                for i in range(num):
                    x = w['L'] * (i + .5) / num; key = si * 100003 + j * 257 + i; shade = n[0] * SHADE[0] + n[2] * SHADE[2]; at = s.F.on(w, x); patch = R.field('ivy', at[0] / 2.6, at[2] / 2.6); p = G_ * (.80 + .22 * shade) + 1.1 * (patch - .5)
                    if p < .60 or self.lane(at[0], at[2], .45): continue
                    top = min(s.at(at[0], at[2])[0], s.at(at[0], at[2])[1]); climb = min(top + .05, s.foot + (top - s.foot) * min(1.0, (.08 + .95 * G_) * (.45 + 1.0 * patch) * (.75 + .5 * R('iv', key)))); y = max(0.0, s.foot, lies(at[0] + n[0] * .3, at[2] + n[2] * .3)) - .12; u = 0
                    if top - y < .8: continue                    # a footing is no place to climb
                    while y < climb - .25 and u < 14:
                        sc = min(U_ * R('is', key * 16 + u, .85, 1.15), max(.5, .7 * w['L'])); h = min(sc, (top + .25 - y) / 1.25); q = s.F.on(w, max(.3, min(w['L'] - .3, x + R('ix', key * 16 + u, -.22, .22))) if w['L'] > 2.1 * sc else max(.5 * w['L'] - .1, min(.5 * w['L'] + .1, x)) if w['L'] < 1.6 * sc else x); wide = .5 * h; clear = min(s.at(q[0] + e * d[0] * .3 * h, q[2] + e * d[2] * .3 * h)[0] for e in (-1, 1)) > y + .45 * h
                        for (o, side), F in H:
                            a, b = F.on(side, o['x'], o['sill']), F.on(side, o['x'] + o['w'], o['sill'] + o['h']); m_ = ((a[0] + b[0]) / 2, (a[2] + b[2]) / 2); off = (q[0] - m_[0]) * d[0] + (q[2] - m_[1]) * d[2]; deep = abs((q[0] - m_[0]) * n[0] + (q[2] - m_[1]) * n[2])
                            if deep < .6 and abs(off) < o['w'] / 2 + wide + .06 and a[1] - .1 < y + h and b[1] + .1 > y: clear = False
                        if clear and h > .35:
                            lean = s.W['lean'] * y; up = _norm(_add(UP, _mul(n, -s.W['lean']))); foot = _add((q[0], max(y - .2 * h, -.2), q[2]), _mul(n, (.035 + .012 * ((i + u) % 3)) * min(1.0, reach / .065) - lean))
                            if near(_add(foot, _mul(up, .45 * h))): put('ruin_ivy', foot, up, n, h, node=next((e for a, b, e in Z if a <= foot[1] + .45 * h <= b), 0), rank=p - .03 * u)          # an upper wall that is hidden takes its ivy along
                        y += .92 * sc; u += 1
        n = 0
        ring = []                                                # at the foot of things
        for s in self.S:
            for j, w in enumerate(s.W['sides'] if s.foot < 1 else ()):
                o = s.F.way(w['n']); c = max(1, int(round(w['L'] / .75)))
                for i in range(c): p = s.F.on(w, w['L'] * (i + .2 + .6 * R('tx', n * 31 + i)) / c); out = .28 + .75 * R('to', len(ring)) ** 2; ring.append((p[0] + o[0] * out, p[2] + o[2] * out))
        if not self.S and not self.built:
            r = max(.15, math.hypot(hi[0] - lo[0], hi[2] - lo[2]) / 2 * .8); mid = (lo[0] + hi[0]) / 2, (lo[2] + hi[2]) / 2; c = 7; ring = [(mid[0] + math.cos(math.tau * (i + R('tf', i) * .6) / c) * r, mid[1] + math.sin(math.tau * (i + R('tf', i) * .6) / c) * r) for i in range(c)]
        for i, (x, z) in enumerate(ring):
            if R('tu', i) > G_ * (.55 + .5 * R.field('tuft', x / 2, z / 2)) or self.lane(x, z, .25): continue
            put('ruin_tuft', (x, lies(x, z) - .04, z), UP, (1.0, 0.0, 0.0), small * R('ts', i, .7, 1.1), 0, True)
        X = []                                                   # on heaps and ledges
        for z in solid:
            if z.id == 'ruin_heap' or z.role == 'wall' and z.data.get('broken') or z.role == 'floor' and z.data.get('top_m', 0) > .9 or z.role == 'floor' and self.P['collapse'] > .55:
                for k, t in enumerate(z.mesh.T):
                    f = _face_n(z.mesh, t); a = _len(f) / 2; f = _norm(f, UP)
                    if f[1] > .72 and a > .05: X.append((z, k, _mid(z.mesh, t), a, f))
        for i, (z, k, p, a, f) in enumerate(X):
            if R('tl', i) < a * G_ * (.30 if z.id == 'ruin_heap' else .10 if z.data.get('top_m', 9) < .9 else .55) and not self.lane(p[0], p[2], .2): put('ruin_tuft', _add(p, (0.0, -.04, 0.0)), _norm(_lerp(f, UP, .7)), (1.0, 0.0, 0.0), R('tz', i, .55, .95), z.node if z.role != 'wall' else 0)
        if self.built and g > .5:                                # a tree or two: in the heap, on a wide ledge
            spots = sorted((R('tr', i), i) for i, (z, k, p, a, f) in enumerate(X) if (z.id == 'ruin_heap' or z.role == 'wall' and z.thick_m and z.thick_m > .55) and not self.lane(p[0], p[2], .8) and z.node == 0)[:1 + int(g > .68) + int(g > .85)]
            for _, i in spots:
                z, k, p, a, f = X[i]; put('ruin_tree', _add(p, (0.0, -.08, 0.0)), UP, (1.0, 0.0, 0.0), .75 if z.role == 'wall' else 1.0)
                if z.role == 'wall':
                    s = self.own.get(z.name)
                    if s and p[1] - self.ground_at(p[0], p[2]) > 2.0: d, j, x = s.find(p[0], p[2]); w = s.W['sides'][j]; q = s.F.on(w, x); o = s.F.way(w['n']); e = s.F.way(w['d']); all(s.at(q[0] + a * e[0] - .05 * o[0], q[2] + a * e[2] - .05 * o[2])[0] > p[1] - .35 for a in (-.45, 0, .45)) and put('ruin_root', _add((q[0], p[1] - .05, q[2]), _mul(o, .02 - s.W['lean'] * p[1])), UP, o, 1.0)
        if self.built:                                           # a ruin may cost little more than the whole house: the best places first, as many as that leaves
            now = sum(len(z.mesh.T) for z in inst.pieces); room = max(.13 * self.sound, 130 * g, 1.3 * self.sound - now); share = {'ruin_tree': .4, 'ruin_root': 1.0, 'ruin_ivy': .62, 'ruin_moss': .55, 'ruin_tuft': 1.0}
            for k in ('ruin_tree', 'ruin_root', 'ruin_ivy', 'ruin_moss', 'ruin_tuft'):
                n = int(share[k] * room / COST[k]); S[k] = [x for i, x in sorted(sorted(enumerate(S[k]), key=lambda x: -x[1].rank)[:max(0, n)], key=lambda x: x[0])]; room -= COST[k] * len(S[k])
        for k in GROUPS:
            if S[k] and k in have and not (inst.lod and dict(inst.sp.groups)[k]['lod_drop'] >= 3 - inst.lod): inst.plant(k, S[k])
        self.info['plants'] = {k: len(v) for k, v in S.items() if v}


def refine_where(m, lim, near):
    """edges longer than lim whose middle is near something are halved, twice at most; neighbours agree, since an edge judges for itself"""
    for _ in range(2):
        T, C, I, new = [], [], [], {}; hit = False
        def long(i, j): a, b = m.P[i], m.P[j]; return math.dist(a, b) > lim and near(_mul(_add(a, b), .5))
        def mid(i, j):
            k = (min(i, j), max(i, j))
            if k not in new: new[k] = m.v(_mul(_add(m.P[i], m.P[j]), .5), _norm(_add(m.N[i], m.N[j]), m.N[i]), tuple((a + b) / 2 for a, b in zip(m.UV[i], m.UV[j])))
            return new[k]
        for t, c, ink in zip(m.T, m.cut, m.ink):
            L = [long(t[j], t[(j + 1) % 3]) for j in range(3)]; n = sum(L)
            if not n: R = [t]
            else:
                hit = True; j = L.index(True) if n == 1 else (L.index(False) + 1) % 3 if n == 2 else 0; a, b, d = t[j], t[(j + 1) % 3], t[(j + 2) % 3]; x = mid(a, b)
                if n == 1: R = [(a, x, d), (x, b, d)]
                elif n == 2: y = mid(b, d); R = [(x, b, y), (a, x, y), (a, y, d)]
                else: y, z = mid(b, d), mid(d, a); R = [(a, x, z), (x, b, y), (z, y, d), (x, y, z)]
            T += R; C += [c] * len(R); I += [ink] * len(R)
        m.T, m.cut, m.ink = T, C, I
        if not hit: break
    return m


def _plan(f): return sum(a[0][0] * b[0][2] - b[0][0] * a[0][2] for a, b in zip(f, f[1:] + f[:1])) / 2


def _dice(seed, own): return Dice(scenery.hash32(seed, scenery.stream('ruin'), int(own) & scenery.M32, 0))
def luck(seed, own=0):
    """how much of the "spread" an instance of this seed gets: 0 least .. 1 most"""
    return _dice(seed, own)('luck')


# ------------------------------------------------------------------ what an engine bumps into
def _src(z): return getattr(z, 'src', z.id)                      # the piece of the sound building that this is what is left of
def _wall(z): return z.owner == 'base' and z.role == 'wall' and isinstance(z.data, dict) and bool(z.data.get('W')) and bool(z.mesh.T)


def wall_boxes(z, step=.35):
    """a wall as it is now, as boxes [{'at', 'yaw_deg', 'size'}]: as high as its broken top in steps, as thick as this wall is, and open where one walks through. Windows are closed, as in the sound building; what stands over the
    line of a parapet (its merlons) is left out, as there"""
    F = Frame(z); W = F.W; out = []; most = W['H'] if z.k.get('crest') else NONE; foot = F.out((0.0, W['y'], 0.0))[1]
    for s in W['sides']:
        gaps = [(o['x'], o['x'] + o['w'], o['sill'], max(q[1] for q in o['Q'])) for o in s['openings'] if A.walk_in(o, W['foot'])]; cut = sorted({0.0, s['L']} | {min(max(x, 0.0), s['L']) for L in (s['top'], s['low']) for x, _ in L} | {x for g in gaps for x in g[:2]}); C = []
        for p, q in zip(cut, cut[1:]):
            if q - p < .01: continue
            T, B = A._cutline(s['top'], p, q), A._cutline(s['low'], p, q); y0, y1 = (min(most, T[k][1]) for k in (0, -1)); n = max(1, int(math.ceil(abs(y1 - y0) / step)))
            for i in range(n):
                hi, lo = y0 + (y1 - y0) * (i + .5) / n, min(y for _, y in B); G_ = [(lo, hi)]
                for a, b, sill, head in gaps:
                    if a < p + (q - p) * (i + .5) / n < b: G_ = [h for u, v in G_ for h in ((u, min(v, sill)), (max(u, head), v))]
                C.append([p + (q - p) * i / n, p + (q - p) * (i + 1) / n, [g for g in G_ if g[1] - g[0] > .1]])
        R_ = []
        for c in C:                                              # neighbours of nearly one height are one box
            if R_ and abs(R_[-1][1] - c[0]) < 1e-6 and len(R_[-1][2]) == len(c[2]) and all(abs(u - v) < .16 for g, h in zip(R_[-1][2], c[2]) for u, v in zip(g, h)): w, v = R_[-1][1] - R_[-1][0], c[1] - c[0]; R_[-1][2] = [tuple((x * w + y * v) / (w + v) for x, y in zip(g, h)) for g, h in zip(R_[-1][2], c[2])]; R_[-1][1] = c[1]
            else: R_.append(list(c))
        d = F.way(s['d'])
        for a, b, L in R_:
            for lo, hi in L if b - a > .05 else (): p = F.on(s, (a + b) / 2, (lo + hi) / 2, W['T'] / 2); out.append({'at': [round(v, 3) for v in p], 'yaw_deg': round(math.degrees(math.atan2(-d[2], d[0])), 2), 'size': [round((b - a) * F.s, 3), round((hi - lo) * F.s, 3), round(W['T'] * F.s, 3)]})
    return out


def _mesh_mark(L, id, node, up=False, **more):
    """a collider that is a mesh, of what is left of some pieces"""
    P, T, at = [], [], {}
    for z in L:
        for t in z.mesh.T:
            q = [z.mesh.P[i] for i in t]
            if max(p[1] for p in q) < .02 or up and _face_n(z.mesh, t)[1] <= 0: continue
            I = []
            for p in q:
                k = _k(p)
                if k not in at: at[k] = len(P); P.append(p)
                I.append(at[k])
            if len(set(I)) == 3: T.append(I)
    if not T: return []
    lo, hi = [[f(p[j] for p in P) for j in range(3)] for f in (min, max)]; c = tuple((a + b) / 2 for a, b in zip(lo, hi)); return [{'name': 'collide.mesh', 'piece': id, 'at': c, 'q': scenery.QID, 'size': tuple(b - a for a, b in zip(lo, hi)), 'node': node, 'extras': dict(more, points=[[round(v - w, 3) for v, w in zip(p, c)] for p in P], triangles=T)}]


def marks(inst):
    """the marks of the sound building as this ruin needs them: walls as they stand now, floors with their holes, stairs as far as they go, nothing where a piece is gone; and the heaps (scenery.Instance.marks asks here)"""
    B = inst.sp.bases[inst.base]; now = {}; node = lambda z: None if not z.node or not isinstance(z.node, int) else inst.nodes[z.node].key; out = []; done = set()
    for z in inst.pieces:
        if z.owner == 'base' and z.mesh.T: now.setdefault(_src(z), []).append(z)
    def whole(id):
        L = now[id]; a = B.pieces.get(id); return len(L) == 1 and a is not None and not (isinstance(L[0].data, dict) and L[0].data.get('broken')) and (_wall(L[0]) or len(a.mesh.T) == len(L[0].mesh.T) and all(abs(u - v) < .03 for x, y in zip(a.box(), L[0].box()) for u, v in zip(x, y)))
    for m in B.marks:
        id = m['piece']; L = now.get(id)
        if not L: continue
        if whole(id): out.append(m); continue
        if any(_wall(z) for z in L): continue
        if m['name'] == 'walk' and not m['extras'].get('polygon'):                       # a ramp: up to where the steps end
            h = max(z.box()[1][1] for z in L); d = qrot(m['q'], (0.0, 0.0, 1.0)); l = m['size'][2]; a, b = sorted((_add(m['at'], _mul(d, e * l / 2)) for e in (-1, 1)), key=lambda p: p[1])
            if a[1] > h - .05: continue
            f = 1.0 if b[1] <= h + .02 else (h - a[1]) / (b[1] - a[1]); out.append(dict(m, at=tuple(_lerp(a, b, f / 2)), size=(m['size'][0], m['size'][1], l * f)))
        elif any(x['name'] == 'walk' and x['extras'].get('polygon') for x in B.marks if x['piece'] == id):
            if id not in done: done.add(id); out += [x for z in L for x in _mesh_mark([z], id, node(z), walk=True)]
        else:                                                    # a box or a drum: as high as what is left in it
            q = _inv(m['q']); r = [v / 2 + .06 for v in m['size']]; V = [p for z in L for v in z.mesh.P for p in [qrot(q, _sub(v, m['at']))] if all(abs(x) <= w for x, w in zip(p, r))]
            if not V: continue
            hi, lo = min(m['size'][1] / 2, max(p[1] for p in V)), -m['size'][1] / 2
            if hi - lo > .1: out.append(m if hi > m['size'][1] / 2 - .1 else dict(m, at=tuple(_add(m['at'], qrot(m['q'], (0.0, (hi + lo) / 2, 0.0)))), size=(m['size'][0], hi - lo, m['size'][2])))
    known = {m['piece'] for m in B.marks}
    for id, L in now.items():
        for z in L if any(_wall(z) for z in L) and not (id in known and whole(id)) else ():
            if _wall(z) and (z.data.get('part') == 'wall'): out += [{'name': 'collide.box', 'piece': z.id, 'at': tuple(b['at']), 'q': scenery.axis_q(UP, b['yaw_deg']), 'size': tuple(b['size']), 'node': node(z), 'extras': {}} for b in wall_boxes(z)]
    return out + _mesh_mark([z for id in ('ruin_heap', 'ruin_blocks', 'ruin_timbers') for z in now.get(id, ())], 'ruin_heap', None, walk=True)


def broken_ways(inst):
    """the ways up ("stairs", arch_fields.py) nobody climbs any more in this instance: the flight has lost steps, or something fell on it, or there is no floor left at its head or its foot"""
    from lowpoly import scn_faults, str_walk
    S = inst.sp.d.get('stairs') or {}; R = getattr(inst, 'ruin', None); out = []
    if not S or not R or not R['parts']['collapse']: return out
    B = inst.sp.bases[inst.base].pieces; now = {}; W = str_walk.Walk(marks(inst), flood=False)
    for z in inst.pieces: now[_src(z)] = now.get(_src(z), 0) + len(z.mesh.T)
    def floor(at, turn, way): a = math.radians(turn); return any(abs(t - at[1]) < .3 for d in (.2, .45) for _, t in W.col.get(W.cell(at[0] + math.sin(a) * d * way, at[2] + math.cos(a) * d * way), ()))
    shut = {n for n, y, top in scn_faults.Ground(inst).stairs if y < top - .4}
    for n, w in S.items():
        if w['piece'] in shut or w['piece'] in B and now.get(w['piece'], 0) < len(B[w['piece']].mesh.T) or not floor(w['head'], w['head_turn'], 1) or w['from'] is not None and w['foot'][1] > .5 and not floor(w['foot'], w['foot_turn'], -1): out.append(n)
    return out


def _lame(d, seeds):
    """a dressed species whose "stairs" say climbable false where one of these instances has lost the way"""
    if not d.get('stairs') or 'ruin' not in (d.get('after') or {}): return d
    sp = scenery.Species(d); gone = {n for k in seeds for n in broken_ways(scenery.assemble(sp, k))}
    if gone: d['stairs'] = {n: dict(w, climbable=w['climbable'] and n not in gone) for n, w in d['stairs'].items()}
    return d


def measure(inst):
    """what one sees of a building's fall: 'walls' share of the wall faces that still stands, 'tallest' the highest part of a wall against what it was, 'rubble' share of the ground (the building's box and 4 m round it) under heaps, 'triangles'"""
    R = getattr(inst, 'ruin', None) or {}; B = [z.box() for z in inst.sp.bases[inst.base].pieces.values() if z.mesh.P]; w, d = (max(b[j] for _, b in B) - min(a[j] for a, _ in B) + 8 for j in (0, 2)); X = R.get('cells') or [(1.0, 1.0, 1.0)]
    return {'walls': round(sum(l * y for l, y, _ in X) / sum(l * t for l, _, t in X), 3), 'tallest': round(max(y for _, y, _ in X) / max(t for _, _, t in X), 3), 'rubble': round(R.get('heap_m2', 0.0) / (w * d), 3), 'triangles': len(inst.whole()['T'])}


def run(inst, s):
    P = parts(s); inst.ruin = {'parts': P}
    if s['spread'] and P['collapse']: c = P['collapse']; P['collapse'] = max(0.0, min(c + .6 * (1 - c), c + 8 * s['spread'] * (luck(inst.seed, s['seed']) - .5) * c * (1 - c) * _smooth((c - .15) / .25)))
    if any(P[k] for k in ('collapse', 'wear', 'growth', 'soot')): Ruin(inst, s, P).go()


def _site(inst, cell=.085):
    """what one walks on and into, doors open: the heaps too"""
    from lowpoly import str_support as U
    S = U.solids(inst, {i for i, n in enumerate(inst.nodes) if n.move})
    for s in S: s.role = 'body' if s.name in ('ruin_heap', 'ruin_blocks', 'ruin_timbers') else s.role
    return U.Site([s for s in S if s.role not in ('growth', 'loose', 'trim')], inst.sp.d['kind'], {}, cell=cell)


def doors(inst):
    """the doors of the sound building one could walk through from the ground: its openings, with 'thick' and a whole 'id'"""
    return [dict(o, id='%s/%s' % (z.id, o['id']), thick=z.data['W']['T']) for z in inst.sp.bases[inst.base].pieces.values() if z.role == 'wall' and isinstance(z.data, dict) and z.data.get('W') for o in z.data.get('openings') or [] if o['height_m'] >= 1.5 and o['width_m'] >= .6 and o['at'][1] <= .8]


def ways(inst):
    """can one still go in at each of them? [{'id', 'open', 'text'}]. Slow (it walks): not part of assembly. A joint as fine as a hair can fall on a whole row of the walker's grid: what is blocked on one grid must be blocked on a second one too"""
    out = _ways(inst, .085)
    return out if all(w['open'] for w in out) else [a if a['open'] else b for a, b in zip(out, _ways(inst, .073))]


def _ways(inst, cell):
    from lowpoly import scn_faults
    D = doors(inst); g = scn_faults.Ground(inst, _site(inst, cell)) if D else None; out = []
    for o in D:
        def there(d):
            k = g.site.cell(o['at'][0] + o['out'][0] * d, o['at'][2] + o['out'][2] * d); return any((((k[0] + i, k[1] + j), y) in g.seen) for i in range(-3, 4) for j in range(-3, 4) for y in g.levels.get((k[0] + i, k[1] + j), ()) if y < o['at'][1] + 1.3)
        a, b = there(.9), there(-o['thick'] - .6); out.append({'id': o['id'], 'open': a and b, 'text': 'open' if a and b else 'blocked ' + ('outside' if not a else 'inside')})
    return out


# ------------------------------------------------------------------ dressing a species
WOOD = ('trim_timber', 'boards', 'logs', 'wood_oak', 'wood_dark', 'wood_pine', 'wood_ash', 'wood_walnut', 'plank')
STONE = ('rubble_wall', 'ashlar', 'sandstone', 'brick', 'mud_brick', 'rock_face')


def _hex(c): return '#%02x%02x%02x' % tuple(max(0, min(255, int(round(x)))) for x in c)
def _rgb(h): return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def aged(m, P, palette=None):
    """a material as the years leave it: its motif's own numbers turned up, its colours greyed, sooted"""
    M = scn_materials.motif_of(m.get('motif')) if m.get('motif') else None
    if not M: return m
    W = table()['wear']; w, g, soot = P['wear'], P['growth'], P['soot']; have = M['params']; p = dict(m.get('params') or {}); out = copy.deepcopy(m)
    for k in ('worn', 'bare', 'cracks', 'stain', 'straw'):
        if k in have and k in W and w: a = p.get(k, have[k]); p[k] = round(a + (max(a, W[k]) - a) * w, 4)
    if 'moss' in have and g: a = p.get('moss', have['moss']); p['moss'] = round(a + (max(a, W['moss']) - a) * g, 4)
    if p: out['params'] = p
    if M['colours'] and (w or soot):
        C = dict(M['colours'], **{k: v for k, v in (palette or {}).items() if k in M['colours']}); C.update({k: v for k, v in (m.get('palette') or {}).items() if k in C}); new = {}
        for k, v in C.items():
            if k in ('moss', 'leaf', 'leaf_alt') or not (isinstance(v, str) and len(v) == 7): continue
            c = _rgb(v); l = .299 * c[0] + .587 * c[1] + .114 * c[2]; to = (.5 * l + .5 * 118 + 5, .5 * l + .5 * 118 + 1, .5 * l + .5 * 118 - 9) if '_dark' not in k and '_light' not in k else (l + 4, l, l - 7); f = W['fade'] * w
            if 'tarnish' in C and k != 'tarnish': to = _rgb(C['tarnish']); f *= .85 if k.startswith('metal') else 1       # metal does not fade, it rusts
            new[k] = _hex([(a + (b - a) * f) * (1 - W['soot'] * soot * .6) for a, b in zip(c, to)])
        out['palette'] = dict(m.get('palette') or {}, **new)
    if m.get('tint') and (w or soot):                            # cloth that stood in the sun
        def faded(v): c = _rgb(v); l = .299 * c[0] + .587 * c[1] + .114 * c[2]; return _hex([(a + (b - a) * 1.4 * W['fade'] * w) * (1 - W['soot'] * soot * .6) for a, b in zip(c, (.6 * l + 58, .6 * l + 52, .6 * l + 42))])
        out['tint'] = {k: faded(v) if isinstance(v, str) and len(v) == 7 and v[0] == '#' else v for k, v in m['tint'].items()}
    return out


@functools.lru_cache(None)
def _most(kind): return fx.load(os.path.join(HERE, '..', '..', 'targets.json'))['scn_materials']['limits'].get(kind)


KIN = {k: f for f, L in (('wood', WOOD + ('flush_boards', 'lap_boards')), ('stone', STONE + ('trim_stone', 'flagstone', 'cobble')), ('plaster', ('plaster', 'smooth_plaster', 'concrete')), ('roof', ('clay_tile', 'shingle', 'slate', 'thatch', 'sheet_metal')), ('pane', ('glass', 'window_glass', 'paper_screen', 'lattice')),
       ('metal', ('iron', 'gold', 'steel', 'brass')), ('earth', ('soil', 'turf', 'gravel')), ('cloth', ('linen', 'leather', 'cloth'))) for k in L}
NEAR = {('plaster', 'stone'): 1.5, ('stone', 'plaster'): 1.8, ('earth', 'stone'): 2.0, ('earth', 'plaster'): 2.0, ('cloth', 'wood'): 3.0, ('metal', 'wood'): 2.5, ('pane', 'wood'): 1.8, ('metal', 'stone'): 3.0}          # what may be drawn as what: glass as boards nailed over it, never a door as glass


def thin(d, own, most, atlas):
    """a ruin brings a broken stone and a picture of plants of its own; so that it keeps to as many materials as any building may have, the least seen are drawn as their nearest relation: two woods as one, two plasters, the core as the wall's stone. [what was joined]"""
    M = d['materials']; B = [p for g in ('bases', 'parts') for x in (d.get(g) or {}).values() for p in (x.get('pieces') or [])]; keys = lambda p: [k for k, v in dict(scenery.ANY, **scenery.SHAPES.get(p.get('shape'), ('', {}))[1]).items() if v[0] == 'material' and isinstance(p.get(k), str)]
    use = {}
    for p in B:
        for k in keys(p): n, b = scn_materials.split(p[k]); u = use.setdefault(n, [0, set()]); u[0] += 20 if k == 'material' and p['shape'] in ('wall', 'roof') and p.get('id') not in ('stack', 'chimney') else 3 if k == 'inside' or p['shape'] in ('wall', 'roof', 'slab', 'frame', 'arch') else 1; u[1] |= {b} if b else set()
    for k in ('core', 'timber'):
        if own.get(k): n, b = scn_materials.split(own[k]); u = use.setdefault(n, [0, set()]); u[0] += 5 if k == 'core' else 1; u[1] |= {b} if b else set()
    for n in list(M):
        if n not in use and not any(isinstance(v, str) and scn_materials.split(v)[0] == n for p in B for v in p.values()): del M[n]
    def look(n): m = M[n]; C = dict(scn_materials.motif_of(m['motif'])['colours'], **(m.get('palette') or {})) if m.get('motif') else {}; C = [_rgb(v) for k, v in C.items() if k not in ('moss', 'leaf', 'leaf_alt', 'tarnish') and isinstance(v, str) and len(v) == 7 and v[0] == '#'][:3]; return [sum(c[i] for c in C) / len(C) for i in range(3)] if C else (110, 105, 95)
    out = []
    while len(M) + atlas > most:
        best = None
        for a in M:
            for b in M:
                fa, fb = (KIN.get(M[x].get('motif')) for x in (a, b)); ba, bb = (M[x].get('bands') or {} for x in (a, b)); lost = use.get(a, [0, set()])[1] - set(bb)
                if a == b or None in (fa, fb) or (M[a].get('alpha') or 'opaque') != (M[b].get('alpha') or 'opaque') or M[a].get('tint') or bb and (not ba or lost): continue          # a trim sheet is no wall
                if fa != fb and (fa, fb) not in NEAR: continue
                c = (0 if M[a]['motif'] == M[b]['motif'] else .4 if fa == fb else NEAR[fa, fb]) + (1.2 if ba and not bb else 0) + math.dist(look(a), look(b)) / 90 + use.get(a, [0])[0] / 12
                if best is None or c < best[0]: best = (c, a, b)
        if not best: break
        _, a, b = best; bb = M[b].get('bands') or {}; to = lambda v: b + ('/' + scn_materials.split(v)[1] if scn_materials.split(v)[1] in bb else ''); out.append('%s as %s' % (a, b)); u = use.setdefault(b, [0, set()]); u[0] += use.get(a, [0])[0]; u[1] |= use.get(a, [0, set()])[1] & set(bb)
        for p in B:
            for k in keys(p):
                if scn_materials.split(p[k])[0] == a: p[k] = to(p[k])
        for k in ('core', 'timber'):
            if own.get(k) and scn_materials.split(own[k])[0] == a: own[k] = to(own[k])
        del M[a]
        for t in [(d.get('support') or {}).get('materials')] + [x.get('materials') for x in ((d.get('textures') or {}).get('sets') or {}).values() if isinstance(x, dict)]:
            if isinstance(t, dict): t.pop(a, None)
    return out


def _asked(s):
    """settings that say how much; with nothing but a seed, a side or a spread it is half a ruin"""
    if s.get('amount') and s.get('preset') is not None:
        p = table()['presets'].get(s['preset'])
        if p: raise scenery.ScnError('an amount and a preset are two answers to one question: give one. For %r with less or more of it, add collapse, wear or growth to the preset (it has %s)' % (s['preset'], ', '.join('%s %.2f' % (k, p[k]) for k in ('collapse', 'wear', 'growth'))))
    return s if any(s.get(k) is not None for k in ('amount', 'preset', 'collapse', 'wear', 'growth', 'soot')) else dict(s, amount=.4)


def dress(species, amount=None, preset=None, **s):
    """see the top of the file. species: a descriptor as written (a dict), not a built Species"""
    s = dict({k: v for k, v in s.items() if v is not None}, **{k: v for k, v in (('amount', amount), ('preset', preset)) if v is not None}); bad = [k for k in s if k not in KEYS]; s = _asked(s)
    if bad: raise scenery.ScnError('ruin: no setting %r%s' % (bad[0], scenery._near(bad[0], KEYS)))
    B = table()['growth']; b = s.get('biome') or species.get('biome') or 'temperate'
    if s.get('biome') and (b not in B or b == 'about'): raise scenery.ScnError('ruin.biome: no %r (have: %s)' % (b, ', '.join(k for k in B if k != 'about')))
    b = b if b in B and b != 'about' else 'temperate'; P = parts(s)
    if not any(P[k] for k in ('collapse', 'wear', 'growth', 'soot')): return species
    if P['collapse'] and (species.get('built') or {}).get('detail') == 'far': raise scenery.ScnError('this is the far level ("detail": "far"), and a ruin of it costs more than twice the building: dress the full one')
    if 'ruin' in (species.get('after') or {}): raise scenery.ScnError('it is dressed as a ruin already: dress the sound species')
    d = copy.deepcopy(species); plants = s.pop('plants', None); d['materials'] = M = {k: aged(m, P, species.get('palette')) for k, m in (d.get('materials') or {}).items()}; own = dict(s, biome=b); built = d.get('kind') in ('building', 'kit'); raw = species.get('materials') or {}
    pieces = [p for x in (d.get('bases') or {}).values() for p in x.get('pieces') or []]; used = [scn_materials.split(p['material'])[0] for p in pieces if p.get('material')]
    if built and (P['collapse'] or P['wear'] > .2):
        stone = next((raw[p['material'].split('/')[0]] for p in pieces if p.get('shape') in ('wall', 'arch') and p.get('material') and raw.get(p['material'].split('/')[0], {}).get('motif') in STONE), {'motif': 'rubble_wall'}); own_ = dict(scn_materials.motif_of(stone['motif'])['colours'], **{k: v for k, v in (species.get('palette') or {}).items() if isinstance(v, str)}); own_.update({k: v for k, v in (stone.get('palette') or {}).items() if k != 'from'}); n = {'sandstone': 'sand_stone', 'brick': 'brick', 'mud_brick': 'mud', 'rock_face': 'rock'}.get(stone['motif'], 'stone')
        C = {'rock' + e: _hex([min(235, x * k) for x in _rgb(own_[n + e])]) for e, k in (('', 1.12), ('_dark', 1.25), ('_light', 1.08))}; mix = lambda c, k: _hex([x + (y - x) * k for x, y in zip(_rgb(own_[c]), _rgb(own_[n]))]); C.update(warm=mix('warm', .45), cool=mix('cool', .45), stone=C['rock'], stone_dark=C['rock_dark'], stone_light=C['rock_light'])          # the wall's own stone, broken
        M[CORE] = aged({'motif': 'rock_face', 'tile_m': 3.0, 'params': {'beds': 0}, 'palette': C, 'about': 'what a broken wall shows inside, and what lies at its foot'}, P); own['core'] = CORE
        for n, m in raw.items():                                 # where plaster falls off one sees that stone, not the motif's brick
            if m.get('motif') == 'plaster' and stone.get('motif') in STONE and stone['motif'] != 'brick' and 'brick' not in (m.get('palette') or {}): M[n]['palette'] = dict(M[n].get('palette') or {}, brick=C['rock'], mortar=C['rock_dark'])
        wood = next((n for n in used if raw.get(n, {}).get('motif') in WOOD), None) or next((n for n in raw if raw[n].get('motif') in WOOD), None); band = next(iter((raw.get(wood) or {}).get('bands') or {}), None)
        if wood: own['timber'] = wood + ('/' + band if band else '')
        elif any(p.get('shape') in ('roof', 'slab') for p in pieces) and P['collapse']: M[TIMBER] = aged({'motif': 'boards', 'tile_m': 4.0}, P); own['timber'] = TIMBER
    if P['growth'] >= .04:
        if (d.get('textures') or {}).get('regions') or (d.get('textures') or {}).get('file') or not built and len(M) > 2: own['green'] = False       # its own atlas stays; a small thing keeps to three pictures
        else:
            if plants: L = fx.load(plants)
            else:
                with open(os.path.join(HERE, B[b]['plants']), encoding='utf-8') as f: L = json.load(f)
            miss = [g for g in GROUPS if g not in (L.get('groups') or {})]
            if miss: raise scenery.ScnError('plants: it needs the groups %s; missing: %s' % (', '.join(GROUPS), ', '.join(miss)))
            pal = dict(B[b].get('palette') or {}); T = copy.deepcopy(L['textures']); T.setdefault('palette', {}); T['palette'] = pal or T['palette']; d['textures'] = dict(d.get('textures') or {}, **T); d['parts'] = dict(d.get('parts') or {}, **copy.deepcopy(L['parts'])); d['groups'] = dict(d.get('groups') or {}, **{g: copy.deepcopy(L['groups'][g]) for g in L['groups']}); own['green'] = True
    if 'core' in own: d['support'] = dict(d.get('support') or {}, parts=dict(((d.get('support') or {}).get('parts') or {}), **{n: {'role': 'growth'} for n in ('ruin_heap', 'ruin_blocks', 'ruin_timbers', '*:ruin_*')}))       # what lies there is no part of what stands
    most = _most(d.get('kind'))
    if built and most and len(M) + bool((d.get('textures') or {}).get('regions')) > most: d['support'] = copy.deepcopy(d.get('support') or {}); thin(d, own, most, bool((d.get('textures') or {}).get('regions')))
    d['after'] = dict(d.get('after') or {}, ruin=own); return d


def _fallen(yard, things, new, over=.35, cell=.5):
    """the heaps that lie in a yard, as solids for lp compose: runs of cells where rubble is higher than one steps over"""
    x0, z0, w, d = yard['rect']; H = {}
    for t in things:
        q = new[t['species']]
        if 'ruin' not in (q.get('after') or {}) or q['kind'] != 'building': continue
        i = scenery.assemble(scenery.Species(q), t.get('seed', 0), base=t.get('base')); r = scenery.axis_q(UP, t.get('yaw_deg', 0)); k = t.get('scale', 1)
        for z in i.pieces:
            if z.id != 'ruin_heap': continue
            P = [_add(_mul(qrot(r, p), k), (t['at'][0] - x0, 0, t['at'][1] - z0)) for p in z.mesh.P]
            for a, b, c in z.mesh.T:
                n = max(1, int(max(math.dist(P[a], P[b]), math.dist(P[a], P[c]), math.dist(P[b], P[c])) / (.5 * cell)))
                for u in range(n + 1):
                    for v in range(n + 1 - u): p = _add(P[a], _add(_mul(_sub(P[b], P[a]), u / n), _mul(_sub(P[c], P[a]), v / n))); e = int(p[0] // cell), int(p[2] // cell); H[e] = max(H.get(e, 0), p[1])
    out = []; rows = {}
    for (i, j), h in H.items():
        if h > over and 0 <= i * cell < w and 0 <= j * cell < d: rows.setdefault(j, []).append(i)
    runs = {}
    for j in sorted(rows):                                   # runs of a row, joined with the same run of the row before
        L = sorted(rows[j]); a = b = L[0]; got = []
        for i in L[1:] + [None]:
            if i is not None and i == b + 1: b = i; continue
            got.append((a, b)); a = b = i
        now = {}
        for a, b in got:
            r = runs.get((a, b))
            if r is None: r = [a, j, b - a + 1, 0]; out.append(r)
            r[3] += 1; now[a, b] = r
        runs = now
    return [{'id': 'heap_%d' % (n + 1), 'rect': [round(a * cell, 2), round(j * cell, 2), round(min(w - a * cell, e * cell), 2), round(min(d - j * cell, f * cell), 2)], 'turn': 0, 'height_m': .8} for n, (a, j, e, f) in enumerate(out)]


def _order(things, home, far):
    """{number: luck} of a site's buildings: age comes from one side, so one corner lies in ruins while the other still shows what it was. Gatehouses stay in the middle, to be read"""
    a = math.tau * _dice(far, 0)('side'); at = {}; gates = set()
    for i, t in enumerate(things):
        q = scenery.load(os.path.join(home, t['species']))
        if q.get('kind') != 'building' or 'ruin' in (q.get('after') or {}): continue
        at[i] = t['at'][0] * math.cos(a) + t['at'][1] * math.sin(a)
        if any((o.get('size_m') or [0])[0] > 2.2 and not o.get('sill_m') for b in q['bases'].values() for p in b['pieces'] for o in p.get('openings') or []): gates.add(i)
    L = sorted(at, key=lambda i: (at[i], i)); return {i: min(max((k + .5) / len(L), .3), .55) if i in gates else (k + .5) / len(L) for k, i in enumerate(L)}


def _from(path, folder):
    """a path as seen from a folder; on another drive, whole"""
    try: return os.path.relpath(path, folder).replace('\\', '/')
    except ValueError: return os.path.abspath(path).replace('\\', '/')


def scene(path, out, **s):
    """a scene (lp build's sites, lp compose scene) dressed into a new folder: scene.json and every species it uses, beside it"""
    from lowpoly import scn_scene
    d = scn_scene.load(path); e = scn_scene.faults(d)
    if e: raise scenery.ScnError(e)
    home = os.path.dirname(os.path.abspath(path)); d = copy.deepcopy(d); new, name = {}, {}; s = _asked(s); parts(s)
    if os.path.realpath(out) == os.path.realpath(home): raise scenery.ScnError('%s is the folder of the scene itself: the sound buildings would be lost. Name another one' % out)
    if os.path.exists(out) and not os.path.isdir(out): raise scenery.ScnError('%s is a file; a scene needs a folder' % out)
    far = s.get('seed') or 0
    falls = _order(d['things'], home, far); s = dict(s, spread=s['spread'] if s.get('spread') is not None else .28 if len(falls) > 2 else 0)
    for i, t in enumerate(d['things']):
        f = t['species']
        if f not in name:
            n = b = os.path.basename(f); k = 2
            while n in new: n = '%s_%d.json' % (b[:-5], k); k += 1
            sp = scenery.load(os.path.join(home, f)); kind = sp.get('kind')
            if sp.get('library') and not os.path.isabs(sp['library']): sp = dict(sp, library=_from(os.path.join(home, os.path.dirname(f), sp['library']), out))
            name[f] = n; new[n] = dress(sp, **s) if kind in ('building', 'kit', 'furniture', 'prop', 'item', 'statue') and 'ruin' not in (sp.get('after') or {}) else sp
        t['species'] = n = name[f]; q = new[n]
        if q['kind'] == 'building' and 'ruin' in (q.get('after') or {}) and len(q['bases']) == 1 and 'seed' not in t: t['seed'] = min((scenery.hash32(int(far) & scenery.M32, i, k, 0) % 10000 for k in range(60)), key=lambda q: abs(luck(q, far) - falls.get(i, .5)))      # the same wall twice does not fall the same way
    for n in new: new[n] = _lame(new[n], sorted({t.get('seed', 0) for t in d['things'] if t['species'] == n}))
    if d.get('yard'): d['yard']['solid'] = [x for x in d['yard']['solid'] if not x['id'].startswith('heap_')] + _fallen(d['yard'], d['things'], new)
    g = parts(s)['growth']; m = d.get('ground')
    if m and m.get('motif') in ('soil', 'gravel', 'mud_wet') and g > .3 and (s.get('biome') or 'temperate') not in ('desert', 'snow', 'cave'): d['ground'] = {'motif': 'turf', 'params': {'worn': round(min(1.0, max(.1, 1.05 - g)), 2)}, 'palette': {'turf': '#66673f', 'turf_dark': '#41442a', 'turf_light': '#87855a'}}      # nobody walks here now: it greens over
    d['about'] = (d.get('about') or '') + ' Aged by lp ruin: %s.' % ', '.join('%s %s' % x for x in sorted(s.items())); os.makedirs(out, exist_ok=True)
    for n, x in list(new.items()) + [('scene.json', d)]:
        with open(os.path.join(out, n), 'w', encoding='utf-8', newline='\n') as f: f.write(json.dumps(x, indent=1) + '\n')
    return d, new


def main(a):
    if a[:1] == ['presets']:
        for k, v in table()['presets'].items(): print('%-10s collapse %.2f  wear %.2f  growth %.2f  soot %.2f  kept %.2f   %s' % (k, v['collapse'], v['wear'], v['growth'], v['soot'], v['kept'], v['about']))
        return 0
    if '--help' in a or '-h' in a: print(__doc__); return 0
    if len(a) < 2 or len(a) % 2: print(__doc__); return 2
    s = {}
    try:
        for k, v in zip(a[2::2], a[3::2]):
            k = k[2:] if k.startswith('--') else k
            if k not in KEYS: print('no setting %r%s' % (k, scenery._near(k, KEYS))); return 2
            t = KEYS[k][0]
            try: s[k] = v if t == 'str' or isinstance(t, tuple) else v.split(',') if t == 'strs' else int(v) if t == 'int' else float(v)
            except ValueError: raise scenery.ScnError('--%s takes %s, not %r' % (k, 'a whole number' if t == 'int' else 'a number', v))
            if t == 'num' and not math.isfinite(s[k]): raise scenery.ScnError('--%s takes a number, not %r' % (k, v))
            if isinstance(t, tuple) and v not in t: raise scenery.ScnError('--%s: one of %s' % (k, ', '.join(t)))
        with open(a[0], encoding='utf-8', newline='') as f: src = f.read()
        try: d = json.loads(src)
        except ValueError as e: raise scenery.ScnError('%s is no JSON: %s' % (a[0], e))
        if not isinstance(d, dict): raise scenery.ScnError('%s: a species or a scene is wanted, {...}' % a[0])
        text = '  '.join('%s %.2f' % x for x in parts(_asked(s)).items())
        if 'scene_version' in d:
            home = os.path.dirname(os.path.abspath(a[0])); old = sum('ruin' in (scenery.load(os.path.join(home, f)).get('after') or {}) for f in {t['species'] for t in d.get('things') or []})
            _, new = scene(a[0], a[1], **s); n = sum('ruin' in (x.get('after') or {}) for x in new.values()) - old; rest = len(new) - n - old
            print('%s/scene.json: %d species, %d dressed%s%s  %s' % (a[1].replace('\\', '/').rstrip('/'), len(new), n, ', %d left as they were: ruins already' % old if old else '', ', %d that do not age' % rest if rest else '', text if n else '')); return 0
        r = dress(d, **s); err = scenery.validate(r)
        if err: raise scenery.ScnError(err)
        r = _lame(r, range(3)) if r is not d else r
        os.makedirs(os.path.dirname(os.path.abspath(a[1])), exist_ok=True)
        with open(a[1], 'w', encoding='utf-8', newline='') as f: f.write(src if r is d else json.dumps(r, indent=1) + '\n')
    except (fx.FxError, OSError, UnicodeDecodeError) as e: print('ruin: %s' % e); return 1
    print('%s  %s' % (a[1], text if r is not d else 'as it was: nothing asked of it')); return 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))

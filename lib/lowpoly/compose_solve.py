"""The composer's solver: from a request (compose.request) to a layout (profiles/places/FORMAT.md). Standard library only.

  L = solve(r, seed=1, judge=None)          the best layout found; L['stats']['faults'] is empty when it is sound; what had to be given up is in L['gave_up']
  several(r, seed, 3)                       up to three that really differ
  again(L, seed)    add(L, 'chest')    disturb(L, 'fled')      new answers from a layout: what is locked, or was not asked about, stays as it is
  audit(L) -> [fault]                       this module's own look at a finished layout: overlaps, doors, walls, a floor in one piece, every seat reached, every top carried

HOW. 1 patterns (rows, bays, grids, pairs) are laid by rule. 2 Anchors go in with their companions as ONE body, each at the cheapest of 90 places. 3 Small moves, taken less and less when they make it
worse (a fixed number of steps, never a clock). 4 Outdoors, ways: the cheapest line on a grid, old ways cost less, so tracks join; then they are closed to everything else. 5 A flood from the main door
says what can't be reached and starts repairs. 6 Small floor things, each with an owner, each kept only while the floor stays in one piece. 7 What hangs. 8 What lies on tops. 9 A few seats are pulled.
A judge (any function layout -> [faults], or ([faults], how many measures ask for a look)) may refuse the result: then the next seed, then the order of giving up; of several sound ones the least remarked wins. Random numbers come from SHA-256 of names, so a seed gives the same layout anywhere."""
import copy, heapq, json, math, os, re, sys, time
from collections import Counter

if __name__ == '__main__' or 'lowpoly' not in sys.modules: sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lowpoly import compose as C  # noqa: E402
from lowpoly.compose import FLAT, rnd, near as rounded, tags  # noqa: E402

BODY = 0.25                                                              # a person as a disc, m
BEHIND = C.rules()['gaps_m']['behind_seat']                            # wished for behind a loose seat
FUEL = {'fuel_stack', 'rack_wood', 'woodpile', 'fallen_beam'}               # may touch a hearth, and catch fire a hand away from it
LIGHT = {'light'}
HARD = 6.0                                                               # a cost from here on is a fault, below it a wish


# ------------------------------------------------------------------ boxes: (x, z, half width, half depth, turn)
def rot(x, z, t):
    if t % 90 == 0: return ((x, z), (z, -x), (-x, -z), (-z, x))[int(t // 90) % 4]
    a = math.radians(t); c, s = math.cos(a), math.sin(a); return x * c + z * s, -x * s + z * c


def corners(b): return [(b[0] + x, b[1] + z) for x, z in (rot(i * b[2], j * b[3], b[4]) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1)))]
def aabb(b): a = math.radians(b[4]); c, s = abs(math.cos(a)), abs(math.sin(a)); u, v = b[2] * c + b[3] * s, b[2] * s + b[3] * c; return b[0] - u, b[1] - v, b[0] + u, b[1] + v
def gap(A, B): return math.hypot(max(A[0] - B[2], B[0] - A[2], 0), max(A[1] - B[3], B[1] - A[3], 0))
def away(x, z, b): u, v = rot(x - b[0], z - b[1], -b[4]); return math.hypot(max(abs(u) - b[2], 0), max(abs(v) - b[3], 0))


def depth(a, b, A=None, B=None):
    """how deep two boxes overlap; below 0: they don't"""
    A = A or aabb(a); B = B or aabb(b); q = min(min(A[2], B[2]) - max(A[0], B[0]), min(A[3], B[3]) - max(A[1], B[1]))
    if q <= 0 or a[4] % 90 == 0 and b[4] % 90 == 0: return q
    P, Q = corners(a), corners(b)
    for t in (a[4], a[4] + 90, b[4], b[4] + 90):
        x, z = rot(1, 0, t); p = [u * x + v * z for u, v in P]; o = [u * x + v * z for u, v in Q]; q = min(q, min(max(p), max(o)) - max(min(p), min(o)))
        if q <= 0: return q
    return q


def item_box(i): return (i['at'][0], i['at'][2], i['size'][0] / 2, i['size'][1] / 2, i['turn'])


class Room:
    """the space of a request or a layout, ready for sums"""
    def __init__(self, r):
        s = self.d = r['space']; self.W, self.D = s['size_m']; self.out = r['setting'] == 'outdoor'; L = r['limits']; self.lane, self.lane_to, self.loop = L['lane_m'], L.get('lane_to') or [], L.get('loop'); A = self.W * self.D; self.q = .1 if A < 150 else .2 if A < 1300 else .4; self.high = s.get('height_m') or 1e9
        self.solids = [dict(b, box=(b['rect'][0] + b['rect'][2] / 2, b['rect'][1] + b['rect'][3] / 2, b['rect'][2] / 2, b['rect'][3] / 2, b['turn'])) for b in s['solid']]; self.SA = [aabb(b['box']) for b in self.solids]; self.doors, self.windows = s['doors'], s['windows']; self.main = next(d for d in self.doors if d['main'])
        self.keep = [self.landing(d) for d in self.doors] + [(x + w / 2, z + d / 2, w / 2, d / 2, 0) for x, z, w, d in s['keep_clear']]; self.KA = [aabb(k) for k in self.keep]; h = math.radians(r['camera'].get('heading_deg', 0)); self.cam = (0.0, 0.0) if r['camera'].get('free') else (math.sin(h), math.cos(h)); self.ground = s['ground']; self.path, self.ways, self.G = set(), [], r['_gaps'] if '_gaps' in r else C.rules()['gaps_m']
        for y in s.get('ways') or []:                                                                    # the ways a site has laid out
            for p, q in zip(y['points'], y['points'][1:]): n = math.dist(p, q); self.keep.append(((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, y['width_m'] / 2, n / 2, math.degrees(math.atan2(q[0] - p[0], q[1] - p[1])) % 360))
        self.KA = [aabb(k) for k in self.keep]; self.bad = set(); self.zones = {z['name']: (tuple(z['rect']), z.get('turn')) for z in s.get('zones') or [] if z.get('name')}; m = self.main; l = min(1.8, .5 * (self.D if m['turn'] % 180 == 0 else self.W)); x, z = rot(0, l / 2, m['turn']); self.entry = None if self.out else (m['at'][0] + x, m['at'][1] + z, min(.7, m['width_m']) / 2, l / 2, m['turn'])
        near = lambda a: {'N': (a[1], a[3]), 'W': (a[0], a[2]), 'S': (self.D - a[3], self.D - a[1]), 'E': (self.W - a[2], self.W - a[0])}
        self.posts = {k: 0 if self.out else max((near(a)[k][1] for b, a in zip(self.solids, self.SA) if not b.get('open') and max(a[2] - a[0], a[3] - a[1]) < .6 and near(a)[k][0] < .4), default=0) for k in 'NWSE'}
        self.panes = [(o, *(lambda b: (b, aabb(b)))((lambda x, z: (o['at'][0] + x, o['at'][1] + z, o['width_m'] * .46, .15, o['turn']))(*rot(0, .15, o['turn'])))) for o in self.windows]      # the floor before each window
        if self.ground:
            q, N = self.ground['cell_m'], self.ground['no_walk']; f = lambda v, n: min(n - 1, max(0, int(v / q + .5)))
            self.bad = {(i, j) for i in range(int(math.ceil(self.W / self.q))) for j in range(int(math.ceil(self.D / self.q))) if N[f((j + .5) * self.q, len(N))][f((i + .5) * self.q, len(N[0]))]}

    @staticmethod
    def landing(d): x, z = rot(0, d['landing_m'] / 2, d['turn']); return (d['at'][0] + x, d['at'][1] + z, d['width_m'] / 2, d['landing_m'] / 2, d['turn'])
    def y(self, x, z): return rounded(C.height(self.ground, x, z), 3)
    def over(self, a): return max(0, -a[0]) + max(0, a[2] - self.W) + max(0, -a[1]) + max(0, a[3] - self.D)

    def cells(self, a, r=0.0): q = self.q; return ((i, j) for i in range(max(0, int((a[0] - r) / q)), min(int(self.W / q + .999), int((a[2] + r) / q) + 1)) for j in range(max(0, int((a[1] - r) / q)), min(int(self.D / q + .999), int((a[3] + r) / q) + 1)))


# ------------------------------------------------------------------ an anchor with its companions
class Mover:
    """moves as one body. parts: {id, role, x, z, t (in the anchor's own axes), size, why, entry, wish}; riders: finished items that go along (what stands on it)"""
    def __init__(self, d, size_of):
        self.id, self.d, self.role = d['id'], d, d['role']; c = C.classes()[self.role]; self.rel = d.get('relations') or {}; self.home = d.get('home') or c['home']; self.locked = 'at' in d; self.pattern = d.get('pattern'); self.stage = d.get('stage', 2); self.strength = d.get('strength', 'must'); self.riders = []; self.items = None
        self.size, e, w = size_of(self.role, d.get('size'), d.get('asset')); self.parts = [dict(id=self.id, role=self.role, x=0.0, z=0.0, t=0, size=self.size, why=d['why'], entry=e, wish=w)]
        for x in d.get('with') or []: self._with(x, size_of)
        if self.home == 'wall' and any(x['relation'] in ('around', 'back', 'behind') for x in d.get('with') or []): self.home = 'free'
        self._ready()

    @classmethod
    def of(cls, items, piece=None):
        """from a group of finished items, the anchor first: it keeps every place in it to the millimetre"""
        self = cls.__new__(cls); a = next((i for i in items if i['id'] == i['group'] and i['on'] is None), next(i for i in items if i['on'] is None)); self.id, self.role = a['group'], a['role']; self.d = dict(piece or {}, id=self.id, role=self.role); self.rel = self.d.get('relations') or {}; self.home = self.d.get('home') or C.classes()[a['role']]['home']; self.pattern = None; self.stage, self.strength = 2, self.d.get('strength', 'must'); self.locked = True
        self.size = a['size']; self.items = items; self.pose0 = (a['at'][0], a['at'][2], a['turn']); self.parts = []; self.riders = []
        for i in sorted(items, key=lambda i: i is not a):
            x, z = rot(i['at'][0] - a['at'][0], i['at'][2] - a['at'][2], -a['turn'])
            if i['on'] is None: self.parts.append(dict(id=i['id'], role=i['role'], x=x, z=z, t=(i['turn'] - a['turn']) % 360, size=i['size'], why=i['why'], entry=None, wish=None))
            else: self.riders.append(i)
        self._ready(); return self

    def _ready(self):
        K = C.classes(); self.tags = tags(self.role); self.zones = []; self.seats = [k for k, p in enumerate(self.parts) if 'seat' in tags(p['role'])]
        for k, p in enumerate(self.parts):
            c = K[p['role']]; w, d = p['size'][0] / 2, p['size'][1] / 2; sat = [self.parts[o] for o in self.seats if o != k and abs(self.parts[o]['x'] - p['x']) < w and self.parts[o]['z'] > p['z']]
            for side, u in c['use_space_m'].items():
                if side == 'front' and k == 0 and sat and c['class'] == 'table': continue                 # the seats are its use
                for s in {'all': ('front', 'back', 'left', 'right'), 'side': ('left', 'right')}.get(side, (side,)):
                    o = {'front': (0, d + u / 2, w, u / 2), 'back': (0, -d - u / 2, w, u / 2), 'left': (-w - u / 2, 0, u / 2, d), 'right': (w + u / 2, 0, u / 2, d)}[s]; x, z = rot(o[0], o[1], p['t']); self.zones.append((k, side, (p['x'] + x, p['z'] + z, o[2], o[3], p['t'])))
            if k in self.seats and k and p['role'] != 'pew': b = BEHIND; x, z = rot(0, -d - b / 2, p['t']); self.zones.append((k, 'soft', (p['x'] + x, p['z'] + z, w, b / 2, p['t'])))
        self.solid = [k for k, p in enumerate(self.parts) if not FLAT & tags(p['role'])]; B = [aabb((p['x'], p['z'], p['size'][0] / 2, p['size'][1] / 2, p['t'])) for p in [self.parts[k] for k in (self.solid or range(len(self.parts)))]]; self.ext = (min(b[0] for b in B), min(b[1] for b in B), max(b[2] for b in B), max(b[3] for b in B)); self.area = (self.ext[2] - self.ext[0]) * (self.ext[3] - self.ext[1]); self.tall = max(p['size'][2] for p in self.parts); self._ext = {}
        self.made = C.classes()[self.role]['owner'] != 'scenery'; T = [tags(p['role']) for p in self.parts]; self.fire = [k for k, q in enumerate(T) if 'fire' in q]; self.burns = [k for k, q in enumerate(T) if 'burns' in q]

    def hull(self, t):
        """its outline round the pivot when turned"""
        if t not in self._ext: P = [rot(x, z, t) for x in self.ext[::2] for z in self.ext[1::2]]; self._ext[t] = (min(p[0] for p in P), min(p[1] for p in P), max(p[0] for p in P), max(p[1] for p in P))
        return self._ext[t]

    def _with(self, w, size_of):
        r, n, rel, g = w['role'], w.get('count', 1), w['relation'], w.get('gap_m', .03); W, D = self.size[0] / 2, self.size[1] / 2; wish = w.get('size')
        if rel == 'under' and not wish: seat = 'seat' in tags(self.role); ends = [abs(p['x']) - p['size'][1] / 2 + .3 for p in self.parts[1:] if p['t'] in (90, 270)] if seat else []; wish = [round(max([self.size[0] + (.5 if seat else 1.2)] + [2 * v for v in ends]), 1), max([1.7] + [round(2 * (p['z'] - p['size'][1] / 2 + .2 - f['z']), 1) for f in self.parts[1:2] for p in self.parts[2:] if p['t'] == 180 and p['x']]) if seat else round(self.size[1] + 1.2, 1), .02]
        if rel == 'long' and not wish: s = C.classes()[r]['size_m']; wish = [round(max(.9, self.size[0] - .2), 1), s[1], s[2]]
        sz, e, wish = size_of(r, wish, w.get('asset')); w2, d2 = sz[0] / 2, sz[1] / 2; out = []
        if rel in ('front', 'ahead', 'back', 'behind'):
            f = 1 if rel in ('front', 'ahead') else -1; step = max(sz[0] + .15, self.size[0] / max(n, 1)); out = [((i - (n - 1) / 2) * step, f * (D + g + d2), 180 if rel == 'front' else 0) for i in range(n)]
        elif rel == 'beside': out = [((1, -1)[i % 2] * (W + g + w2), -D + d2, 0) for i in range(n)]
        elif rel == 'flank':                                                                              # talking distance: at the ends of the low table, and one across it, beside the line of sight
            f = next((p for p in self.parts[1:] if p['t'] == 180 and p['x'] == 0), None); hw, hd, z0 = (f['size'][0] / 2, f['size'][1] / 2, f['z']) if f else (W, D, 0); g = max(g, .5); z1 = max(z0 + .1, D + .52 + w2); out = [(s * (hw + g + d2), z1, 270 if s > 0 else 90) for s in (1, -1)[:n]] + [(hw * .55 * (1, -1)[i % 2], z0 + hd + g + .15 + d2, 180) for i in range(max(0, n - 2))]
        elif rel == 'under': f = next((p for p in self.parts[1:] if p['t'] == 180 and p['x'] == 0), None); out = [(0, f['z'] if f and 'seat' in tags(self.role) else 0, 0)]
        elif rel == 'long': out = [(0, (1, -1)[i % 2] * (D + g + d2), (180, 0)[i % 2]) for i in range(n)]
        elif rel == 'around' and ('round' in tags(self.role) or abs(W - D) < .05):
            for i in range(n): a = 360 * i / n + (45 if n == 4 and w.get('diagonal') else 0); x, z = rot(0, W + g + d2, a); out.append((x, z, (a + 180) % 360))
        elif rel == 'around':
            long = min(n, 2 * max(1, int(self.size[0] / .61))); a = (long + 1) // 2
            for f, m in ((1, a), (-1, long - a)): out += [((i - (m - 1) / 2) * self.size[0] / m, f * (D + g + d2), 180 if f > 0 else 0) for i in range(m)]
            out += [(f * (W + g + d2), 0, 270 if f > 0 else 90) for f in (1, -1)[:n - long]]
        elif rel == 'ranks': col = w.get('columns', 2); aisle = w.get('aisle_m', 1.4); out = [((i % col - (col - 1) / 2) * (sz[0] + aisle), D + g + d2 + i // col * (sz[1] + .55), 180) for i in range(n)]
        for x, z, t in out: self.parts.append(dict(id='%s.%s%d' % (self.id, r, sum(p['role'] == r for p in self.parts) + 1), role=r, x=x, z=z, t=t, size=sz, why=w.get('why') or '%s the %s' % ({'long': 'along', 'under': 'under', 'around': 'round'}.get(rel, rel), self.role.replace('_', ' ')), entry=e, wish=wish))

    def world(self, pose):
        X, Z, T = pose; B = []
        for p in self.parts: x, z = rot(p['x'], p['z'], T); B.append((X + x, Z + z, p['size'][0] / 2, p['size'][1] / 2, (T + p['t']) % 360))
        U = []
        for k, side, b in self.zones: x, z = rot(b[0], b[1], T); b = (X + x, Z + z, b[2], b[3], (T + b[4]) % 360); U.append((k, side, b, aabb(b)))
        S = [B[k] for k in self.solid]; A = [aabb(b) for b in S]; H = (min((a[0] for a in A), default=X), min((a[1] for a in A), default=Z), max((a[2] for a in A), default=X), max((a[3] for a in A), default=Z))
        N = {}                                                                                            # where each role of it stands: "near the table" is not near its last chair
        for p, b in zip(self.parts, B):
            a = aabb(b); o = N.get(p['role']); N[p['role']] = a if o is None else (min(a[0], o[0]), min(a[1], o[1]), max(a[2], o[2]), max(a[3], o[3]))
        return dict(pose=pose, boxes=B, zones=U, solid=S, A=A, hull=H, near=N, seats=self.seats, kept={})


# ------------------------------------------------------------------ the floor as cells
class Floor:
    """what a disc of radius r can stand on. A piece's cells are kept with its place, so a move costs only itself"""
    def __init__(self, room): self.room, self.nx, self.nz, self.base = room, int(math.ceil(room.W / room.q - 1e-6)) + 2, int(math.ceil(room.D / room.q - 1e-6)) + 2, {}

    def _hit(self, boxes, r):
        q, nx, out = self.room.q, self.nx, set()
        for b in boxes:
            for i, j in self.room.cells(aabb(b), r):
                if away((i + .5) * q, (j + .5) * q, b) < r - 1e-6: out.add((j + 1) * nx + i + 1)
        return out

    def _still(self, r):
        if r not in self.base:
            R = self.room; q, nx, nz = R.q, self.nx, self.nz; B = bytearray(b'\1') * (nx * nz)
            for j in range(nz - 2):
                for i in range(nx - 2):
                    x, z = (i + .5) * q, (j + .5) * q; ok = r - q / 2 <= x <= R.W - r + q / 2 and r - q / 2 <= z <= R.D - r + q / 2
                    if not ok:
                        for d in R.doors:                                                               # the opening itself
                            if d['wall']:
                                u, v = rot(x - d['at'][0], z - d['at'][1], -d['turn'])
                                if abs(u) <= max(q, d['width_m'] / 2 - r) and 0 <= v <= r + q: ok = True
                    if ok: B[(j + 1) * nx + i + 1] = 0
            for k in self._hit([b['box'] for b in R.solids], r): B[k] = 1
            if R.bad: n = int(r / q + .5); [B.__setitem__((j + b + 1) * nx + i + a + 1, 1) for i, j in R.bad for a in range(-n, n + 1) for b in range(-n, n + 1) if 0 <= i + a < nx - 2 and 0 <= j + b < nz - 2 and math.hypot(a, b) * q <= r]
            self.base[r] = B
        return self.base[r]

    def grid(self, W, r):
        B = bytearray(self._still(r))
        for w in W:
            if ('hit', r) not in w['kept']: w['kept']['hit', r] = self._hit(w['solid'], r)
            for k in w['kept']['hit', r]: B[k] = 1
        return B

    def flood(self, W, r):
        """(where one gets from the main door, what is shut, how many cells)"""
        B = self.grid(W, r); seen = bytearray(B); nx, q, M = self.nx, self.room.q, self.room.main; x, z = rot(0, .4, M['turn']); x += M['at'][0]; z += M['at'][1]; Q = []
        for i, j in self.room.cells((x, z, x, z), .6 + q):
            k = (j + 1) * nx + i + 1
            if not B[k] and math.hypot((i + .5) * q - x, (j + .5) * q - z) < max(.6, q): Q.append(k); seen[k] = 1
        got = bytearray(len(B)); n = 0
        while Q:
            k = Q.pop(); got[k] = 1; n += 1
            for o in (k + 1, k - 1, k + nx, k - nx):
                if not seen[o]: seen[o] = 1; Q.append(o)
        return got, B, n

    def spots(self, w, key, b, r):
        """the cells within r of a box, kept with the place"""
        k = ('spot', key, r)
        if w is None or k not in w['kept']:
            v = self._hit([b], r)
            if w is None: return v
            w['kept'][k] = v
        return w['kept'][k]


class Solver:
    def __init__(self, room, movers, seed, steps=None):
        self.R, self.M, self.seed = room, movers, seed; self.floor = Floor(room); self.S = {}; self.by = {m.id: m for m in movers}; self.log = []; self.given = None; n = len(movers); self.steps = steps or int(min(150 * n + 600, 9000 + 25 * n))
        L = room.loop or {}; big = [m for m in movers if m.home == 'free' and m.solid and m.size[0] * m.size[1] >= L.get('island_m2', 4) - 1e-6] if L else []
        self.built = []                                                                                  # a fireplace the building has already: one may sit by it
        for h in room.d.get('hearths') or []:
            if h['drawn']: b = (h['at'][0], h['at'][1], h['width_m'] / 2, .03, h['turn']); a = aabb(b); self.built.append(dict(pose=(b[0], b[1], b[4]), boxes=[b], solid=[b], A=[a], hull=a, near={'hearth': a, 'great_hearth': a}))
        self.isle = max(big, key=lambda m: ('at' in m.d, m.size[0] * m.size[1])).id if big else None; self.ring = L.get('width_m', 3) + 2 * room.q      # what one runs round, and the ground kept free round it

    # ---------- places worth trying
    def at_wall(self, m, r):
        R = self.R; g = .02 + (r.uniform(0, .5) if R.out else 0); see = lambda n: n[0] * R.cam[0] + n[1] * R.cam[1]                       # the wall on the camera's side is seen last
        side = r.choices('NWSE', [L * (1 if see(rot(0, 1, t)) > -.5 else .35 if m.tall > 1.2 else .8) for L, t in ((R.W, 0), (R.D, 90), (R.W, 180), (R.D, 270))])[0]; t = C.COMPASS[side]; e = m.hull(t); lo, hi = ((-e[0], R.W - e[2]) if side in 'NS' else (-e[1], R.D - e[3])); lo += .02; hi -= .02
        if hi < lo: return None
        if not R.out and R.posts[side] and r.random() < .35: g = R.posts[side] + .03                    # posts stand before this wall: in front of them
        u = r.random(); p = lo if u < .15 else hi if u < .3 else r.uniform(lo, hi)
        if .3 <= u < .5 and self.S:                                                                     # flush with a neighbour on the same wall
            V = [w['hull'] for n, w in self.S.items() if n != m.id and w['pose'][2] == t]
            if V: h = r.choice(V); a, b = (h[0], h[2]) if side in 'NS' else (h[1], h[3]); k = 0 if side in 'NS' else 1; p = min(hi, max(lo, r.choice((b - e[k] + .03, a - e[k + 2] - .03))))
        return {'N': (p, g - e[1], t), 'S': (p, R.D - g - e[3], t), 'W': (g - e[0], p, t), 'E': (R.W - g - e[2], p, t)}[side]

    def at_solid(self, m, r):
        L = [b for b in self.R.solids if not b.get('open')]
        if not L: return self.at_wall(m, r)
        x, z, w, d, t = r.choice(L)['box']; side = r.choice((0, 90, 180, 270)); g = -m.ext[1] + r.uniform(.03, .12)
        a = (r.uniform(-w, w), (d + g) * (1 if side == 0 else -1)) if side % 180 == 0 else ((w + g) * (1 if side == 90 else -1), r.uniform(-d, d)); u, v = rot(a[0], a[1], t); return x + u, z + v, (t + side) % 360

    def heading(self, m, x, z, r, to):
        if to: H = to['hull']; a = math.degrees(math.atan2((H[0] + H[2]) / 2 - x, (H[1] + H[3]) / 2 - z)) % 360; return round(a) % 360 if self.R.out else round(a / 90) % 4 * 90
        if self.R.out and (m.d.get('turn') == 'any' or not m.made): return r.randrange(0, 360, 5)
        return r.choice((0, 90, 180, 270))

    def tumbled(self, m, p, r):
        """what fell lies as it fell"""
        if not p or not 'ruin' == C.classes()[m.role]['class'] or m.role == 'rubble_fan' or m.items: return p
        t = r.randrange(0, 360, 5); a, b = m.hull(p[2]), aabb((0, 0, m.size[0] / 2, m.size[1] / 2, t)); x, z = rot(0, max(0, max(b[2:]) - max(a[2:])), p[2]); return p[0] + x, p[1] + z, t

    def in_zone(self, m, r, to):
        """on its station's ground: by the wall at the station's back, or loose before it"""
        (X, Z, W, D), t = self.R.zones[m.d['zone']]; n = m.rel.get('near'); o = self.find(n['role'], m) if n else None
        if t is not None and (m.home in ('wall', 'corner', 'edge') or m.role in ('hearth', 'forge')):
            e = m.hull(t); g = .04 + r.uniform(0, .25); p = lambda lo, hi: r.uniform(lo, hi) if hi > lo else (lo + hi) / 2
            if t == 0: return p(X - e[0], X + W - e[2]), Z + g - e[1], t
            if t == 180: return p(X - e[0], X + W - e[2]), Z + D - g - e[3], t
            if t == 90: return X + g - e[0], p(Z - e[1], Z + D - e[3]), t
            return X + W - g - e[2], p(Z - e[1], Z + D - e[3]), t
        x, z = r.uniform(X, X + W), r.uniform(Z, Z + D); wild = C.classes()[m.role]['kind'] in ('grass', 'tree', 'bush', 'rock') and m.role not in ('hedge_run', 'clipped_cone')
        if o and r.random() < .6: H = o['near'].get(n['role']) or o['hull']; q = r.uniform(*n.get('gap_m', [0, 1.5])) + max(m.size[:2]) / 2; a = r.uniform(0, 6.2832); x = (H[0] + H[2]) / 2 + math.cos(a) * ((H[2] - H[0]) / 2 + q); z = (H[1] + H[3]) / 2 + math.sin(a) * ((H[3] - H[1]) / 2 + q)
        return x, z, r.randrange(0, 360, 5) if wild and not to else self.heading(m, x, z, r, to) if to or t is None or not m.made or r.random() < .25 else (t + r.choice((0, 0, 0, 90, 270)) + (r.choice((-1, 1)) * r.randrange(4, 24) if m.home != 'wall' and 'bed' not in m.role else 0)) % 360

    def propose(self, m, r, now=None):
        R = self.R; to = self.find(m.rel['faces']['role'], m) if 'faces' in m.rel else None; h = m.home
        if now and r.random() < .5:
            x, z, t = now; a = r.choice((.1, .3, .8)) * (1 if R.W * R.D < 1300 else 3)
            if h == 'axis' and r.random() < .6: return None
            if h == 'axis': return self.propose(m, r)
            if h in ('wall', 'corner') and not R.out: return (x + r.gauss(0, a), z, t) if t in (0, 180) else (x, z + r.gauss(0, a), t)
            return x + r.gauss(0, a), z + r.gauss(0, a), t
        if m.d.get('zone') in R.zones: return self.in_zone(m, r, to)
        if m.d.get('at_hint') and r.random() < .7: x, z, q = m.d['at_hint']; a = r.uniform(0, 6.2832); q *= math.sqrt(r.random()); x += q * math.cos(a); z += q * math.sin(a); return x, z, self.heading(m, x, z, r, to)
        if h == 'any': h = 'wall' if r.random() < .55 else 'free'
        if h == 'axis':
            t = (R.main['turn'] + 180) % 360; e = m.hull(t); g = m.d.get('off_wall_m', C.classes()[m.role]['use_space_m'].get('back', 0) if not any(p['z'] < 0 for p in m.parts) else 0) + .02; u = 0
            if not R.out and r.random() < .5: g += r.uniform(0, 1.6); u = r.choice((0, 0, r.uniform(-1.5, 1.5)))                # a post or a window stands there: before it, or beside it; self.cost makes that dearer
            return {0: (R.W / 2 + u, g - e[1], t), 180: (R.W / 2 + u, R.D - g - e[3], t), 90: (g - e[0], R.D / 2 + u, t), 270: (R.W - g - e[2], R.D / 2 + u, t)}.get(t)
        if h in ('wall', 'corner'): return self.at_solid(m, r) if m.d.get('by_solid') or R.out and R.solids and r.random() < .6 else self.at_wall(m, r)
        if h == 'edge':
            u = r.random()
            if R.solids and u < .5: return self.at_solid(m, r)
            if u < .85: return self.at_wall(m, r)
        n = m.rel.get('near')
        if n and r.random() < .7:
            o = self.find(n['role'], m)
            if o:
                H = o['near'].get(n['role']) or o['hull']; q = r.uniform(*n.get('gap_m', [0, 1.5])); a = r.uniform(0, 6.2832); e = (m.ext[3] - m.ext[1]) / 2; c, s = math.cos(a), math.sin(a); k = 1 / max(abs(c), abs(s)) if r.random() < .5 else 1; x = (H[0] + H[2]) / 2 + c * k * ((H[2] - H[0]) / 2 + q + e); z = (H[1] + H[3]) / 2 + s * k * ((H[3] - H[1]) / 2 + q + e); return x, z, self.heading(m, x, z, r, to)
        x, z = r.uniform(min(-m.ext[0], R.W / 2), max(R.W - m.ext[2], R.W / 2)), r.uniform(min(-m.ext[1], R.D / 2), max(R.D - m.ext[3], R.D / 2)); return x, z, self.heading(m, x, z, r, to)

    def find(self, role, m, every=False):
        L = [w for n, w in self.S.items() if n != m.id and any(p['role'] == role for p in self.by[n].parts)] or (self.built if role in ('hearth', 'great_hearth') else [])
        if every: return L
        if not L: return None
        if m.id not in self.S: return L[0]
        x, z, _ = self.S[m.id]['pose']; return min(L, key=lambda w: math.hypot(w['pose'][0] - x, w['pose'][1] - z))

    # ---------- what one place costs, given the others
    def cost(self, m, w):
        R = self.R; c = 0.0; g = R.G
        def out(b, a, solid):
            c = 0.0; o = R.over(a)
            if o > .005: c += 6 + 20 * o
            for k, ka in zip(R.solids, R.SA):
                q = depth(b, k['box'], a, ka)
                if q > .01: c += 6 + 20 * q
            if solid:
                for k, ka in zip(R.keep, R.KA):
                    q = depth(b, k, a, ka)
                    if q > .01: c += 6 + 20 * q
            if (R.path or R.bad) and solid: n = sum(k in R.path or k in R.bad for k in R.cells(a)); c += min(20, 5 + n) if n else 0
            return c
        for i, b in enumerate(w['boxes']): c += out(b, aabb(b), i in m.solid)
        if R.ground and m.made:
            for b in w['solid']: Y = [R.y(*p) for p in corners(b)] + [R.y(b[0], b[1])]; c += 12 * max(0, max(Y) - min(Y) - .12)
        x, z, t = w['pose']; fx, fz = rot(0, 1, t)
        if m.d.get('focus') and not R.out and fx * R.cam[0] + fz * R.cam[1] < -.5: c += 1.5                        # its face is turned from the camera
        if m.d.get('focus') and R.out and m.home == 'free' and not m.d.get('at_hint') and 'near' not in m.rel: c += 1.5 * max(0, math.hypot((x - R.W / 2) / R.W, (z - R.D / 2) / R.D) / .2 - 1)       # the others gather round it
        for k, side, b, a in w['zones']:
            firm = side not in ('side', 'all', 'soft'); o = max(0, -a[0], a[2] - R.W, -a[1], a[3] - R.D)
            if o > .05 and firm: c += 3 * min(1, o / .5) + 2
            if firm: c += sum(4 for s, ka in zip(R.solids, R.SA) if depth(b, s['box'], a, ka) > .1)
        H = w['hull']
        if self.isle and m.solid:                                                                             # nothing solid on the ring
            near = [gap(H, a) for a in R.SA] + [gap(H, v['hull']) for n, v in self.S.items() if n != m.id and self.by[n].solid] if m.id == self.isle else [gap(H, self.S[self.isle]['hull'])] if self.isle in self.S else []
            c += sum(5 + 3 * (self.ring - e) for e in near if e < self.ring)
        for n, v in self.S.items():
            if n == m.id: continue
            h = v['hull']
            if H[0] - 1.3 > h[2] or h[0] - 1.3 > H[2] or H[1] - 1.3 > h[3] or h[1] - 1.3 > H[3]: continue
            o = self.by[n]; mg = 9.0; sg = 9.0
            for p, q in ((m, o), (o, m)):                                                                 # grass inside a trunk is grass nobody sees
                if not p.solid and q.solid and 'flat' not in tags(p.role): b = (w if p is m else v)['boxes'][0]; c += sum(7 for b2, a2 in zip(*((v if p is m else w)[k] for k in ('solid', 'A'))) if depth(b, b2) > .3 * min(p.size[:2]))
            for i, (b, a) in enumerate(zip(w['solid'], w['A'])):
                for j, (b2, a2) in enumerate(zip(v['solid'], v['A'])):
                    q = depth(b, b2, a, a2)
                    if q > .01: c += 6 + 20 * q; mg = 0
                    elif mg > 0:
                        e = gap(a, a2); mg = min(mg, e)
                        if (m.solid[i] in m.seats and m.solid[i] or o.solid[j] in o.seats and o.solid[j]): sg = min(sg, e)
            if (m.fire and o.burns or o.fire and m.burns) and not (mg and not (_kin(m, o) or _kin(o, m))): c += _heat(m, w, o, v) + _heat(o, v, m, w)
            if mg and not (_kin(m, o) or _kin(o, m)):
                if g['closed_under'] < mg < g['open_over'] and (m.made or o.made): c += 3.5 * (1 - abs(mg - .3) / .3) + 1 if mg < .5 else .8       # neither shut nor a way: a trap
                if m.fire and o.burns or o.fire and m.burns: c += _heat(m, w, o, v) + _heat(o, v, m, w)
                if sg < .5: c += 1 + 4 * (.5 - sg)                                                    # no room to push a seat back
            for Z, B, A in ((w['zones'], v['solid'], v['A']), (v['zones'], w['solid'], w['A'])):
                for k, side, b, a in Z:
                    for b2, a2 in zip(B, A):
                        q = depth(b, b2, a, a2)
                        if q > .03: c += (3 if side not in ('side', 'all', 'soft') else 1.2) * min(1, q / .3) + .5
        if not R.out and m.home == 'free' and m.size[0] > 1.2:                                                # like stands in line with like
            L = [v['pose'] for n, v in self.S.items() if n != m.id and self.by[n].role == m.role]
            if L: c += min((0 if (t - p[2]) % 180 == 0 else 1.2) + min(1.2, 1.5 * min(abs(x - p[0]), abs(z - p[1]))) for p in L)
        q = m.rel; M = R.main
        if m.home == 'axis' and not R.out and M['turn'] % 90 == 0: back = {0: R.D - H[3], 180: H[1], 90: R.W - H[2], 270: H[0]}[M['turn']]; c += 1.5 * abs(x - R.W / 2 if M['turn'] % 180 == 0 else z - R.D / 2) + .6 * max(0, back - m.d.get('off_wall_m', C.classes()[m.role]['use_space_m'].get('back', 0)) - .1)
        if m.home == 'corner' and not R.out: c += min(1.5, min(H[0], R.W - H[2]) + min(H[1], R.D - H[3]))
        if 'near' in q:
            o = self.find(q['near']['role'], m)
            if o: n = next((n for n, v in self.S.items() if v is o), None); O = [aabb(b) for p, b in zip(self.by[n].parts, o['boxes']) if p['role'] == q['near']['role']] if n else o['A']; d = min(gap(a, b) for a in (w['A'] or [aabb(w['boxes'][0])]) for b in O); lo, hi = q['near'].get('gap_m', [0, 1.5]); c += 3 * min(2, max(lo - d, d - hi, 0))
        if 'apart' in q: c += sum(3 * max(0, q['apart'].get('gap_m', 1) - gap(H, o['hull'])) for o in self.find(q['apart']['role'], m, True))
        if 'faces' in q:
            o = self.find(q['faces']['role'], m)
            if o: a = o['hull']; dx, dz = (a[0] + a[2]) / 2 - x, (a[1] + a[3]) / 2 - z; u = (dx * fx + dz * fz) / (math.hypot(dx, dz) or 1); c += 4 * (1 - u) + (6 if m.role == 'sofa' and u < .77 else 0); lo, hi = q['faces'].get('gap_m', (0, 99)); e = gap(aabb(w['boxes'][0]), o['near'].get(q['faces']['role']) or a); c += 2 * min(3, max(lo - e, e - hi, 0))
        dx, dz = M['at'][0] - x, M['at'][1] - z; d = math.hypot(dx, dz) or 1
        if 'sees_door' in q: c += 5 * max(0, .26 - (dx * fx + dz * fz) / d)
        if 'by_door' in q: c += max(0, d - 2.5 - max(m.ext[2], -m.ext[0]))
        if 'far_door' in q: c += max(0, .55 * math.hypot(R.W, R.D) - d)
        if 'by_window' in q and R.windows: c += max(0, min(math.hypot(o['at'][0] - x, o['at'][1] - z) for o in R.windows) - 1.2)
        if 'on_view' in q: u, v = rot(0, 1, M['turn']); f = -dx * u - dz * v; c += 4 * (1 - f / d) + (3 if f < 1.5 else 0)
        if 'on_axis' in q: c += 3 * abs(x - R.W / 2)
        if m.d.get('at_hint'): a, b, e = m.d['at_hint']; c += 1.5 * max(0, math.hypot(a - x, b - z) - e)
        if m.tall > 1.0 and 'fades' not in m.tags and not R.out:
            near = max((px * R.cam[0] + pz * R.cam[1]) for px, pz in ((H[0], H[1]), (H[2], H[3]), (H[0], H[3]), (H[2], H[1]))); edge = max(px * R.cam[0] + pz * R.cam[1] for px in (0, R.W) for pz in (0, R.D))
            if edge - near < 1.0 and any(R.cam): c += 2.5                                                             # it would hide the room from the camera
        for o, b, a in R.panes:                                                                           # never a tall thing, or a fire, before the glass; a low one may stand under the sill
            for p, b2 in zip(m.parts, w['boxes']):
                if p['size'][2] > o['sill_m'] + .1 and depth(b2, b) > .04: c += 2 if LIGHT & tags(p['role']) - {'fire'} or p['role'] == 'planter' else 8 if p['size'][2] > 1.2 or 'fire' in tags(p['role']) else 4.5
        if R.entry and m.solid: c += 2 * min(1.5, sum(depth(b, R.entry) > .01 for b in w['solid']))      # one does not walk in onto a table's end
        z = R.zones.get(m.d.get('zone'))
        if z: (a, b, e, f), _ = z; o = max(0, a - H[0], H[2] - a - e, b - H[1], H[3] - b - f); c += 2.5 * max(0, min(4, o - .3))
        elif R.zones and m.solid and 'at' not in m.d:
            for (a, b, e, f), _ in R.zones.values():
                if min(H[2], a + e) - max(H[0], a) > .3 and min(H[3], b + f) - max(H[1], b) > .3: c += .9
        if m.role == 'floor_lamp' and not R.out: c += self.lamp(H)
        if m.home in ('free', 'any') and not R.out and 'near' not in q:
            e = min(H[0], R.W - H[2], H[1], R.D - H[3])
            if .1 < e < .55: c += 2                                                                   # neither at the wall nor a way behind it
        return c

    def lamp(self, H):
        """a standing lamp belongs in a corner, or beside or behind a seat; never in the middle of the floor or before the knees"""
        R = self.R; best = max(min(H[0], R.W - H[2]), min(H[1], R.D - H[3])); x, z = (H[0] + H[2]) / 2, (H[1] + H[3]) / 2
        if best < .5: return 0
        for v in self.S.values():
            for k, b in enumerate(v['boxes']):
                if k in v['seats']:
                    u, f = rot(x - b[0], z - b[1], -b[4])
                    if f < b[3]: best = min(best, gap(H, aabb(b)))
        return 0 if best < .55 else min(5, 3 + best)

    # ---------- who gets where
    def reach(self):
        F, R = self.floor, self.R; W = list(self.S.values()); got, B, n = F.flood(W, BODY); free = B.count(0); bad = []; hit = lambda S, G=got: any(G[k] for k in S)
        for m in self.M:
            w = self.S[m.id]; done = {}
            for z, (k, side, b, a) in enumerate(w['zones']):
                if side != 'soft': done.setdefault((k, side), []).append(hit(F.spots(w, z, b, R.q * .75)))
            bad += [(m.id, m.parts[k]['id'], side) for (k, side), v in done.items() if not (any(v) if side in ('all', 'side') else all(v))]
            bad += [(m.id, m.parts[k]['id'], 'seat') for k in m.seats if not hit(F.spots(w, 's%d' % k, w['boxes'][k], BODY + .16))]
        G = F.flood(W, R.lane / 2)[0]; r = max(.4, R.q * 1.5); lanes = []
        for d in R.doors:
            x, z = rot(0, .6, d['turn']); b = (d['at'][0] + x, d['at'][1] + z, .2, .2, 0)
            if not hit(F.spots(None, 0, b, r)): bad.append((None, d['id'], 'door'))
            if not hit(F.spots(None, 0, b, r), G):
                if getattr(self, 'wide', None) is None: self.wide = F.flood([w for w in W if any(w['hull'][0] - .3 < h['at'][0] < w['hull'][2] + .3 and w['hull'][1] - .3 < h['at'][1] < w['hull'][3] + .3 and m.role.endswith('hearth') for h in R.d.get('hearths') or [] for m in self.M if self.S.get(m.id) is w)], R.lane / 2)[0]                 # beside a stair well or its fire the house itself may be narrower than a lane: no thing is to blame
                if hit(F.spots(None, 0, b, r), self.wide): lanes.append(d['id'])
        for t in R.lane_to:
            if t in self.S and not hit(F.spots(self.S[t], 'lane', self.S[t]['boxes'][0], R.lane / 2 + .5), G): lanes.append(t)
        self.shut = []                                                                                   # where the floor nobody reaches is
        if n < .97 * free: nx, q = F.nx, R.q; g = set(self.given or ()); P = [k for k in range(len(B)) if not B[k] and not got[k] and k not in g]; self.shut = [((k % nx - .5) * q, (k // nx - .5) * q) for k in P[::max(1, len(P) // 60)]]
        if n < .97 * free:                                   # what the given walls and heaps close off with nothing in the place is told by the judge, and no thing can open it
            if self.given is None: e, E, _ = F.flood([], BODY); self.given = [k for k in range(len(E)) if not E[k] and not e[k]]
            n += sum(1 for k in self.given if not B[k] and not got[k])
        return bad, 1 - n / max(1, free), lanes

    def near_shut(self, m): H = self.S[m.id]['hull']; return min((math.hypot(max(H[0] - x, 0, x - H[2]), max(H[1] - z, 0, z - H[3])) for x, z in self.shut), default=0)
    def penalty(self): bad, cut, lanes = self.reach(); return 12 * len(bad) + 60 * cut + 25 * len(lanes), bad, lanes, cut
    def total(self): return sum(self.cost(m, self.S[m.id]) for m in self.M)

    def run(self, start=None, heat=3.0):
        r = rnd(self.seed, 'solve'); R = self.R; start = start or {}
        for m in self.M:
            if m.locked: self.S[m.id] = m.world(m.pose0 if m.items else (m.d['at'][0], m.d['at'][-1], m.d.get('turn', 0)))
        for st in sorted({m.stage for m in self.M}):
            L = [m for m in self.M if m.stage == st and not m.locked]
            for m in sorted(L, key=lambda m: (m.home != 'axis', 'near' in m.rel or 'faces' in m.rel, -m.area)):
                if m.id in start: self.S[m.id] = m.world(start[m.id]); continue
                best = None; rr = rnd(self.seed, m.id, 'place')
                for _ in range(90 if len(self.M) < 80 else 40):
                    p = self.tumbled(m, self.propose(m, rr), rr)
                    if p: w = m.world(p); c = self.cost(m, w); best = (c, w) if best is None or c < best[0] else best
                if best is None: self.log.append('no wall is long enough for %s' % m.id)
                else: self.S[m.id] = best[1]
            free = [m for m in L if m.id in self.S and m.id not in start]; N = int(self.steps * len(free) / max(1, len(self.M)))
            for i in range(N if free else 0):
                T = heat * (.03 / heat) ** (i / N); m = r.choice(free); old = self.S[m.id]; p = self.propose(m, r, old['pose'])
                if not p: continue
                a = self.cost(m, old)
                if a == 0: continue
                w = m.world(p); b = self.cost(m, w)
                if b <= a or r.random() < math.exp((a - b) / T): self.S[m.id] = w
            if st == 1 and R.out: self.route()
        self.M = [m for m in self.M if m.id in self.S]; cur, bad, lanes, cut = self.penalty(); k = 0
        while cur > 1.0 and k < (70 if not R.out else 25 if R.W * R.D < 1300 else 8):
            k += 1; ids = [b[0] for b in bad if b[0] and not self.by[b[0]].locked]; pool = [m for m in self.M if not m.locked and m.stage == 2] or [m for m in self.M if not m.locked]
            if start and k < 40: pool = [m for m in pool if m.id not in start] or pool; ids = [i for i in ids if i not in start]
            if not pool: break
            if ids and r.random() < .5: m = self.by[r.choice(ids)]
            elif ids: x, z, _ = self.S[r.choice(ids)]['pose']; m = min(pool, key=lambda q: math.hypot(self.S[q.id]['pose'][0] - x, self.S[q.id]['pose'][1] - z) + r.random() * 1.5)
            elif self.shut and r.random() < .8: m = min(r.sample(pool, max(1, len(pool) * 2 // 3)), key=lambda q: self.near_shut(q) + r.random() * .5)
            else: m = r.choice(pool)
            old = self.S[m.id]; a = self.cost(m, old); best = None
            for _ in range(25):
                p = self.propose(m, r, old['pose'])
                if p and p != old['pose']:
                    w = m.world(p); c = self.cost(m, w)
                    if best is None or c + r.random() * 3 < best[0]: best = (c, w)
            if not best: continue
            self.S[m.id] = best[1]; new = self.penalty()
            if new[0] + best[0] < cur + a: cur, bad, lanes, cut = new
            else: self.S[m.id] = old
        for m in [m for m in self.M if m.role == 'floor_lamp' and not m.locked and not R.out and self.lamp(self.S[m.id]['hull'])]:                       # a lamp left in the open takes the place of something small that was only liked
            was = dict(self.S); a = self.cost(m, was[m.id]); best = None; e = max(m.ext[2] - m.ext[0], m.ext[3] - m.ext[1]) / 2 + .03
            def seek(q, n):
                b = None
                for _ in range(n):
                    p = self.propose(q, r)
                    if p: w = q.world(p); c = self.cost(q, w); b = (c, w) if b is None or c < b[0] else b
                return b
            for o in [None] + [o for o in self.M if o.d.get('strength') == 'like' and not o.locked and o.id in was and o.area < 1]:
                self.S = dict(was); b = self.cost(o, was[o.id]) if o else 0
                if o: del self.S[o.id]
                x = seek(m, 60); spots = [m.world((u, v, t)) for u in (e, R.W - e) for v in (e, R.D - e) for t in (0, 180)]; x = min([x] * bool(x) + [(self.cost(m, w), w) for w in spots], key=lambda v: v[0]); self.S[m.id] = x[1]; y = seek(o, 60) if o else (0, None)
                if y is None: continue
                if o: self.S[o.id] = y[1]
                if x[0] + y[0] < min(a + b - .5, HARD) and (best is None or x[0] + y[0] - a - b < best[0]):
                    new = self.penalty()
                    if new[0] <= cur + .01: best = (x[0] + y[0] - a - b, dict(self.S), new)
            self.S = was
            if best: self.S = best[1]; cur, bad, lanes, cut = best[2]
        self.gone = []; blind = 0                                                                                    # one thing that was only liked and is in the way goes, not all of them
        for _ in range(24):
            many = Counter(m.role for m in self.M); odd = [m for m in self.M if (m.d.get('strength') == 'like' or many[m.role] > 1) and 'at' not in m.d and m.id != self.isle and (m.solid or m.made) and not m.locked]; worst = [(self.cost(m, self.S[m.id]), m) for m in odd]; worst = [(c, m) for c, m in worst if c >= HARD]; ids = {b[0] for b in bad if b[0]}
            if not worst and not (cur > 1.0 and odd): break
            if worst: out = max(worst, key=lambda v: (v[1].d.get('strength') == 'like', v[0], v[1].id))[1]
            else:                                                                                         # what bars the way: try who stands nearest to what cannot be reached
                P = [self.S[i]['pose'] for i in ids if i in self.S] + [(d['at'][0], d['at'][1]) for d in R.doors if d['id'] in lanes or any(b[1] == d['id'] for b in bad)] or [(R.W / 2, R.D / 2)]; out = None
                for m in sorted(odd, key=lambda m: self.near_shut(m) if not bad and not lanes else (m.id not in ids, min(math.hypot(self.S[m.id]['pose'][0] - p[0], self.S[m.id]['pose'][1] - p[1]) for p in P)))[:8 if bad or lanes else 14]:
                    w = self.S.pop(m.id); self.M.remove(m); new = self.penalty(); self.M.append(m); self.S[m.id] = w
                    if new[0] < cur - (.5 if bad or lanes else .25): out = m; break
                if out is None and not bad and not lanes and cut > .03 and blind < 6: out = min(odd, key=self.near_shut); blind += 1          # shut from two sides: open the nearest
                if out is None: break
            self.M = [m for m in self.M if m is not out]; self.S.pop(out.id); self.gone.append(out.id); cur, bad, lanes, cut = self.penalty()
        self.repairs, self.bad, self.lanes, self.cut = k, bad, lanes, cut; self.base = cur; self.hard = ['%s: %s cannot be reached' % (b[1], b[2]) for b in bad] + ['no lane to %s' % x for x in lanes] + (['%.0f%% of the floor is cut off' % (100 * cut)] if cut > .03 else []) + ['%s finds no sound place' % m.id for m in self.M if not (m.locked and m.items) and self.cost(m, self.S[m.id]) >= HARD] + self.log; self.tight = self._tight(); self.score = self.total() + cur; return self

    def _tight(self):
        """pairs of groups with a gap that is neither shut nor a way"""
        n, L, g = 0, [(m, self.S[m.id]) for m in self.M if m.solid], self.R.G
        for i, (m, w) in enumerate(L):
            for o, v in L[i + 1:]:
                if (m.made or o.made) and gap(w['hull'], v['hull']) < g['open_over'] and not (_kin(m, o) or _kin(o, m)): e = min(gap(a, b) for a in w['A'] for b in v['A']); n += g['closed_under'] < e < g['open_over'] - .05
        return n

    # ---------- ways outdoors
    def route(self):
        R = self.R; q, hw = R.q, R.d.get('_path_m', 1.8) / 2; nx, nz = self.floor.nx, self.floor.nz; axis = R.d.get('_axis')
        for shrink in (1, .8, .6):
            w = hw * shrink; B = self.floor.grid(list(self.S.values()), w + q); ends = []
            for d in R.doors: x, z = rot(0, w + 1.5 * q, d['turn']); ends.append((d['id'], (d['at'][0] + x, d['at'][1] + z), d))
            cell = lambda p: min(nx - 2, max(1, int(p[0] / q) + 1)) + nx * min(nz - 2, max(1, int(p[1] / q) + 1)); at = lambda k: ((k % nx - .5) * q, (k // nx - .5) * q); still = self.floor._hit([b['box'] for b in R.solids], w * .9); wet = {(j + 1) * nx + i + 1 for i, j in R.bad}
            for _, p, d in ends:
                n = max(2, int(w / q) + 1)
                for a in range(-n, n + 1):
                    for b in range(-n, n + 1):
                        k = cell((p[0] + a * q, p[1] + b * q)); B[k] = 0 if k not in still and k not in wet else B[k]
            net, wob, ways, miss = set(), {}, [], []
            def walk(a, goal, r):
                D, P, H = {a: 0.0}, {}, [(0.0, a)]
                while H:
                    d, u = heapq.heappop(H)
                    if d > D[u]: continue
                    if u in goal:
                        o = [u]
                        while u in P: u = P[u]; o.append(u)
                        return o
                    for k, l in ((1, 1), (-1, 1), (nx, 1), (-nx, 1), (nx + 1, 1.414), (nx - 1, 1.414), (1 - nx, 1.414), (-nx - 1, 1.414)):
                        v = u + k
                        if B[v] or v % nx in (0, nx - 1) or not nx <= v < nx * (nz - 1): continue
                        if v not in wob: x, z = at(v); wob[v] = 1 + .25 * math.sin(x * .9 + r) * math.sin(z * .8 + 2 * r) if not axis else 1 + .4 * min(1, abs(x - R.W / 2) / 2)
                        if R.ground: x, z = at(v); x0, z0 = at(u); s = abs(R.y(x, z) - R.y(x0, z0)) / (l * q); e = d + l * q * (.45 if v in net else wob[v]) * (1 + 6 * s)
                        else: e = d + l * q * (.45 if v in net else wob[v])
                        if e < D.get(v, 1e18): D[v] = e; P[v] = u; heapq.heappush(H, (e, v))
            r = rnd(self.seed, 'way').uniform(0, 9); home = next(p for _, p, d in ends if d['main']); aims = [(t, self.floor._hit([self.S[t]['boxes'][0]], w + 2.5 * q)) for t in R.lane_to if t in self.S] + [(n, {cell(p)}) for n, p, d in ends if not d['main']]
            for name, goal in aims:
                o = walk(cell(home), goal, r)
                if o is None: miss.append(name); continue
                net.update(o); ways.append((name, _simple([at(k) for k in o[::-1]], q * .9)))
            if not miss: break
        for name, P in ways:
            for d in R.doors:                                                                         # the paint reaches the edge
                if d['wall']:
                    if d['main']: P.insert(0, (d['at'][0], d['at'][1]))
                    elif d['id'] == name: P.append((d['at'][0], d['at'][1]))
        R.ways = [{'id': 'way%d' % (i + 1), 'to': n, 'width_m': rounded(2 * w, 2), 'points': [[rounded(x, 2), rounded(z, 2)] for x, z in P]} for i, (n, P) in enumerate(ways)]; self.log += ['no way to %s' % n for n in miss]
        for W in R.ways:
            for a, b in zip(W['points'], W['points'][1:]):
                for i, j in R.cells((min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])), w + q):
                    if _off(a, b, (i + .5) * q, (j + .5) * q) <= w + .72 * q: R.path.add((i, j))




def _kin(m, o):
    """is a small gap between these two meant?"""
    n = m.rel.get('near'); return bool(n and any(p['role'] == n['role'] for p in o.parts) and n.get('gap_m', [0])[0] < .7)


def _heat(m, w, o, v):
    """what burns keeps 1 m from an open flame; fuel may lie right against it"""
    c = 0.0
    for i in m.fire:
        lim = .3 if m.parts[i]['role'] == 'candle_stand' else 1.0; a = aabb(w['boxes'][i])
        for j in o.burns:
            g = gap(a, aabb(v['boxes'][j]))
            if g < lim + .02 and not (o.parts[j]['role'] in FUEL and (lim < 1 or g < .08)): c += 6 + 4 * (lim - g)
    return c


def _off(a, b, x, z): dx, dz = b[0] - a[0], b[1] - a[1]; l = dx * dx + dz * dz; t = max(0.0, min(1.0, ((x - a[0]) * dx + (z - a[1]) * dz) / l)) if l else 0.0; return math.hypot(a[0] + dx * t - x, a[1] + dz * t - z)


def _simple(P, tol):
    """a line with fewer points, nowhere further than tol from the old one"""
    if len(P) < 3: return list(P)
    k = max(range(1, len(P) - 1), key=lambda i: _off(P[0], P[-1], *P[i]))
    return [P[0], P[-1]] if _off(P[0], P[-1], *P[k]) <= tol else _simple(P[:k + 1], tol)[:-1] + _simple(P[k:], tol)


# ------------------------------------------------------------------ rows, bays, grids and pairs
def patterns(r, size_of, held=()):
    """gives the pieces of a pattern their places. Returns the pieces and what found none"""
    R = Room(r); W, D = R.W, R.D; keep = list(R.keep) + [b['box'] for b in R.solids] + list(held) + [(x + w / 2, z + d / 2, w / 2, d / 2, 0) for (x, z, w, d), _ in R.zones.values()]; air = []; by, rest, short, band = {}, [], [], 0
    for p in r['pieces']:
        k = next((k for k in C.PATTERNS if k in p['relations']), None)
        if k and 'at' not in p: by.setdefault((p['role'], k), []).append(p)
        else: rest.append(p)
    for p in rest:                                                                                        # under the flue, its back to the breast
        if 'flue' in p and 'at' not in p: s = size_of(p['role'], p.get('size'), p.get('asset'))[0]; f = p['flue']; x, z = rot(0, s[1] / 2 + .01 if p['role'] != 'floor_hearth' else 0, f['turn']); p.update(at=[rounded(f['at'][0] + x, 3), rounded(f['at'][1] + z, 3)], turn=f['turn'], pattern='flue'); keep.append((p['at'][0], p['at'][1], s[0] / 2, s[1] / 2, f['turn'])); air.append((p['at'][0] + rot(0, s[1] / 2 + .5, f['turn'])[0], p['at'][1] + rot(0, s[1] / 2 + .5, f['turn'])[1], s[0] / 2, .5, f['turn']))
    if not by: return r['pieces'], []
    for p in rest:
        if 'on_axis' in p['relations'] and 'at' not in p: s = size_of(p['role'], p.get('size'), p.get('asset'))[0]; p.update(at=[W / 2, D / 2], turn=0, pattern='on_axis'); keep.append((W / 2, D / 2, s[0] / 2 + 1, s[1] / 2 + 1, 0))
    done = []
    for (role, k), L in by.items():
        m = Mover(L[0], size_of); e = m.ext; wide, deep = e[2] - e[0], e[3] - e[1]; n = len(L); P = []; w, d, _ = m.size
        if k == 'grid' and not R.out:                                    # indoors: ranks and files with a lane between, as even as the room lets them
            px, pz = wide + .9, deep + .9; a0, b0 = max(1, int((W - .4 + .9) / px)), max(1, int((D - .4 + .9) / pz)); full = [(a, b) for a in range(1, a0 + 1) for b in range(1, b0 + 1) if a * b >= n] or [(a0, b0)]
            for a, b in sorted(full, key=lambda q: (q[0] * q[1], abs(W / q[0] - D / q[1]))):
                sx, sz = max(px, W / a) if a * px <= W else px, max(pz, D / b) if b * pz <= D else pz; Q = [(W / 2 + (i - (a - 1) / 2) * sx - (e[0] + e[2]) / 2, D / 2 + (j - (b - 1) / 2) * sz - (e[1] + e[3]) / 2, 0) for j in range(b) for i in range(a)]
                if len(_fitting(m, Q, keep, R, air=air)) > (len(_fitting(m, P, keep, R, air=air)) if P else 0): P = Q
        elif k == 'grid': g = min(8.5, max(6.0, math.sqrt(W * D / n) * .95)); a, b = int((W - 2) / g) + 1, int((D - 2) / g) + 1; P = [((W - (a - 1) * g) / 2 + i * g, (D - (b - 1) * g) / 2 + j * g, 0) for j in range(b) for i in range(a)]
        elif k in ('rows', 'one_heading'):
            px, pz, aisle = max(wide + .5, 1.3), deep + (1.4 if k == 'one_heading' else 2.6), 2.6; a = int((W / 2 - aisle / 2 - .8) / px)
            fit = max(1, int((D - 2) / pz)); few = min(max(a, 1), max(1, math.ceil(n / (2 * max(1, round(fit * .6)))))) if k == 'one_heading' else max(a, 1); rows = min(fit, math.ceil(n / (2 * few))); z0 = 1.4 + deep / 2
            if rows < fit: pz = min(pz * 1.35, (D - 2 - deep) / rows); z0 = max(z0, (D - (rows - 1) * pz) / 2)               # few of them: opened out, in the middle of the place
            fit = min(fit, int((D - 1 - z0) / pz) + 1); P = [(W / 2 + s * (aisle / 2 + px * (i + .5)), z0 + j * pz, 0) for I in (range(min(few, a)), range(few, a)) for j in range(fit) for i in I for s in (-1, 1)]
        elif k == 'bays':
            u = C.classes()[role]['use_space_m']; need = max([v for s, v in u.items() if s != 'front'] or [.1]); px = max(wide + .02, w + need + .02); long = 'NS' if W >= D else 'WE'; best = None
            for sides in (long, long[0], long[1], 'NS', 'WE', 'NWE'):                                            # both long walls, else one, else three
                Q = []
                for side in sides:
                    t = C.COMPASS[side]; h = m.hull(t); X = side in 'NS'; span = (W if X else D) - .1; c = int((span + need * .5) / px); lo = .05 - (h[0] if X else h[1]) + max(0, span - c * px + (px - wide)) / 2
                    Q += [((lo + i * px, .02 - h[1] if side == 'N' else D - .02 - h[3], t) if X else (.02 - h[0] if side == 'W' else W - .02 - h[2], lo + i * px, t)) for i in range(c)]
                Q = _fitting(m, Q, keep, R, air=air)
                room = _clear(m, Q, R)
                if room and (best is None or min(len(Q), n) > min(len(best), n)): best = Q
            P = best or []
        elif k == 'mirror':
            off = (.2, .32, .42)[band % 3] * W; band += 1; rows = max(1, min(math.ceil(n / 2), int((D - 3) / (d + 1.2)))); t = (90, 270) if m.made else (0, 0); far = sorted((x * .5 for x in range(int((w + 1.6)), int(W) - int(w))), key=lambda x: abs(x - off))        # the wished line first, then the lines nearest to it
            for o in [off] + far:
                for i in range(rows): z = D * (i + .5) / rows; P += [(W / 2 - o, z, t[0]), (W / 2 + o, z, t[1])]
        good = _fitting(m, P, keep, R, k == 'mirror', air)
        for p, q in zip(L, good): p.update(at=[rounded(q[0], 3), rounded(q[1], 3)], turn=q[2], pattern=k); keep += m.world(q)['solid']; air += _firm(m.world(q))
        done += L[:len(good)]; short += ['%d %s without a place in the pattern (%s)' % (n - len(good), role, k)] if len(good) < n else []
    return done + rest, short


def _firm(w): return [b for k, side, b, a in w['zones'] if side not in ('side', 'all', 'soft')]


def _fitting(m, P, keep, R, pairs=False, air=()):
    def ok(q): w = m.world(q); h = w['hull']; return not any(p['size'][2] > max(1.2, o['sill_m'] + .1) and depth(e, b) > .04 for o, b, _ in R.panes for p, e in zip(m.parts, w['boxes'])) and all(depth(b, c) <= .1 for b in _firm(w) for c in keep) and all(depth(b, c) <= .05 for b in w['solid'] for c in air) and h[0] >= -.001 and h[1] >= -.001 and h[2] <= R.W + .001 and h[3] <= R.D + .001 and all(depth(b, c) <= 0 for b in w['solid'] for c in keep) and not any(k in R.bad for a in w['A'] for k in R.cells(a))
    G = [ok(q) for q in P]; out = []; taken = []; front = []
    if pairs: G = [G[i] and G[i ^ 1] for i in range(len(P))]                                               # a pair stands or falls together
    for q, g in zip(P, G):
        if g:
            w = m.world(q)
            if all(depth(b, c) <= .01 for b in w['solid'] for c in taken + front) and all(depth(b, c) <= .1 for b in _firm(w) for c in taken): out.append(q); taken += w['solid']; front += _firm(w)
    return out


def _clear(m, Q, R):
    """does a lane stay open between opposite bays?"""
    H = [m.world(q)['hull'] for q in Q]; return all(gap(a, b) >= .75 or Q[i][2] == Q[j + i + 1][2] or gap(a, b) == 0 for i, a in enumerate(H) for j, b in enumerate(H[i + 1:]) if (Q[i][2] - Q[j + i + 1][2]) % 360 == 180)


# ------------------------------------------------------------------ small floor things, hung things, tops
def fill(s, spec, seed, size_of):
    """[(Mover, world)]: each small thing beside an owner, in clusters; a solid one only while the floor stays in one piece"""
    R = s.R; r = rnd(seed, 'fill'); owners = [(m.id, s.S[m.id]) for m in s.M if m.solid and (m.home != 'free' or m.role in ('well', 'great_tree', 'broken_statue', 'campfire'))]; owners = owners or [(m.id, s.S[m.id]) for m in s.M if m.solid]; out = []
    solid = [(b, a) for w in s.S.values() for b, a in zip(w['solid'], w['A'])] + [(b['box'], a) for b, a in zip(R.solids, R.SA)]; zones = [(b, a) for w in s.S.values() for k, side, b, a in w['zones'] if side not in ('side', 'all', 'soft')] + list(zip(R.keep, R.KA)); bays = {}; put = lambda b, a: [bays.setdefault((i, j), []).append((b, a)) for i in range(int(a[0] // 4), int(a[2] // 4) + 1) for j in range(int(a[1] // 4), int(a[3] // 4) + 1)]; near = lambda a: {id(o): o for i in range(int((a[0] - 1) // 4), int((a[2] + 1) // 4) + 1) for j in range(int((a[1] - 1) // 4), int((a[3] + 1) // 4) + 1) for o in bays.get((i, j), ())}.values()
    for b, a in solid: put(b, a)
    fires, tinder = ([aabb(b) for m in s.M for p, b in zip(m.parts, s.S[m.id]['boxes']) if t in tags(p['role'])] for t in ('fire', 'burns'))
    for f in spec:
        role = f['role']; sz, e, wish = size_of(role, f.get('size'), f.get('asset')); made = C.classes()[role]['owner'] != 'scenery'; soft = bool(FLAT & tags(role)); k, last, tries = 0, None, 0; many = max(sz[0], sz[1])
        while k < f['count'] and tries < f['count'] * 60:
            tries += 1; sc = 1 if made else round(r.uniform(.8, 1.2), 2); w, d = sz[0] * sc, sz[1] * sc
            if last and r.random() < .6: a = r.uniform(0, 6.2832); q = r.uniform(.8, 1.6) * many; x, z, own = last[0] + math.cos(a) * q, last[1] + math.sin(a) * q, last[2]
            elif not owners or R.solids and r.random() < .5 or r.random() < .25:                                    # at a solid's side, or at the edge of the place
                b = r.choice(R.solids) if R.solids else None; own = b['id'] if b else 'the edge' if R.out else 'the wall'; bx, bz, hw, hd, t = b['box'] if b else (R.W / 2, R.D / 2, R.W / 2, R.D / 2, 0); side = r.randrange(4); g = (1 if b else -1) * r.uniform(.52, .9); sg = (1, -1)[side % 2]
                u, v = (r.uniform(-hw, hw), sg * (hd + g * d)) if side < 2 else (sg * (hw + g * w), r.uniform(-hd, hd)); x, z = rot(u, v, t); x += bx; z += bz
            else: own, o = r.choice(owners); H = o['hull']; a = r.uniform(0, 6.2832); x = (H[0] + H[2]) / 2 + math.cos(a) * ((H[2] - H[0]) / 2 + w * .7); z = (H[1] + H[3]) / 2 + math.sin(a) * ((H[3] - H[1]) / 2 + d * .7)
            t = r.randrange(0, 360, 15) if sz[0] < 1 or not made else r.choice((0, 90, 180, 270)); b = (rounded(x, 3), rounded(z, 3), w / 2, d / 2, t); a = aabb(b)
            if a[0] < .02 or a[1] < .02 or a[2] > R.W - .02 or a[3] > R.D - .02 or any(q in R.path or q in R.bad for q in R.cells(a)): continue
            if s.isle and not soft and gap(a, s.S[s.isle]['hull']) < s.ring: continue
            if any(depth(b, c, a, e2) > 0 for c, e2 in near(a)) or any(depth(b, c, a, e2) > .02 for c, e2 in zones): continue
            if ('burns' in tags(role) and role not in FUEL and any(gap(a, f) < 1.02 for f in fires)) or ('fire' in tags(role) and any(gap(a, f) < 1.02 for f in tinder)): continue
            if not R.out and not soft and min(a[0], a[1], R.W - a[2], R.D - a[3]) > .5 and min([gap(a, e2) for _, e2 in near(a)] or [9]) > .12: continue          # in a room small things stand at something
            m = Mover({'id': '%s_f%d' % (role, k + 1), 'role': role, 'home': 'free', 'size': wish, 'why': 'belongs to %s' % own}, lambda *_: ([rounded(w, 3), rounded(d, 3), rounded(sz[2] * sc, 3)], e, wish)); m.scale = sc; W = m.world((b[0], b[1], t))
            if not soft:
                g = [gap(a, e2) for _, e2 in near(a)] + [a[0], a[1], R.W - a[2], R.D - a[3]]
                if any(C.rules()['gaps_m']['closed_under'] < v < .45 for v in g) and made and r.random() < .8: continue
                if sum(v < max(R.lane, 2 * BODY + 2 * R.q) for v in g):                                          # it stands near something: could it shut a way?
                    s.S[m.id] = W; s.by[m.id] = m; p = s.penalty()[0]
                    if p > s.base + .8: del s.S[m.id], s.by[m.id]; continue
                s.S[m.id] = W; s.by[m.id] = m; put(b, a)
            out.append((m, W)); last = (x, z, own); k += 1
            if k % r.randint(2, 4) == 0: last = None
    return out


def hang(r, R, items, spec, seed, size_of):
    """items on walls and under the ceiling: clear of openings, of each other and of tall furniture; over their table when they have one"""
    out = []; rr = rnd(seed, 'hung'); K = C.classes(); wall = [i for i in items if i.get('mount') == 'wall']; up = [i for i in items if i.get('mount') == 'ceiling']; note = []
    faces = [((0.0, 0.0), 0, R.W), ((0.0, R.D), 90, R.D), ((R.W, R.D), 180, R.W), ((R.W, 0.0), 270, R.D)] if not R.out else []                 # start, heading into the place, length along its right hand
    for b in R.solids:
        if b.get('open'): continue                                                                       # a flight of stairs or the well of one is no wall
        x, z, w, d, t = b['box']
        for side, (u, v), l in ((0, (-w, d), 2 * w), (90, (w, d), 2 * d), (180, (w, -d), 2 * w), (270, (-w, -d), 2 * d)): p = rot(u, v, t); faces.append(((x + p[0], z + p[1]), (t + side) % 360, l))
    low = [(item_box(i), i) for i in items if i['on'] is None and not i.get('mount') and not FLAT & tags(i['role'])]
    for f in spec:
        role = f['role']; c = K[role]; n = f['count']; hosts = [i for i in items if i['role'] == f.get('over')]
        for k in range(n):
            size, e, wish = size_of(role, f.get('size'), f.get('asset')); w, d, h = size; best = None
            for _ in range(80):
                if c['home'] == 'ceiling':
                    if R.high > 50: break
                    if hosts and k < len(hosts): o = hosts[k]; x, z = o['at'][0], o['at'][2]; y = o['at'][1] + o['size'][2] + c.get('over_m', c['hang_m']); t = o['turn']
                    else: x, z = rr.uniform(d, R.W - d), rr.uniform(d, R.D - d); y = c['hang_m']; t = 0
                    y = max(y, min(R.high - h, 2.3 if R.high > 3.2 and not (hosts and k < len(hosts)) else 0)); b = (x, z, w / 2, d / 2, t)
                    if y + .15 > R.high: note.append('%s: the ceiling is too low' % role); break
                    if R.over(aabb(b)) > 0 or any(depth(b, s['box']) > 0 for s in R.solids) or any(depth(b, (x_ + w_ / 2, z_ + d_ / 2, w_ / 2, d_ / 2, 0)) > 0 for x_, z_, w_, d_ in R.d.get('low') or ()) or any(math.dist((x, z), (o['at'][0], o['at'][2])) < 1.0 for o in up) or any(i['at'][1] + i['size'][2] > y - .05 and depth(b, q) > 0 for q, i in low): continue
                    s = -min([math.dist((x, z), (o['at'][0], o['at'][2])) for o in up] or [0]) - .3 * min(x, z, R.W - x, R.D - z) + sum(depth(b, q) > 0 and i['size'][2] > 1.2 for q, i in low); size = [w, d, rounded(R.high - y, 3)]
                    if 'burns' in c['tags']: s += 9 * any('fire' in tags(i['role']) and math.hypot(gap(aabb(b), aabb(q)), max(0, y - i['at'][1] - i['size'][2])) < 1.05 for q, i in low)
                    if best is None or s < best[0]: best = (s, x, y, z, t)
                    if hosts and k < len(hosts): break
                    continue
                L = [q for q in faces if q[2] > w + .1]
                if not L: break
                P0, t, l = rr.choices(L, [q[2] for q in L])[0]; a = rr.uniform(w / 2 + .05, l - w / 2 - .05); rx, rz = _along(t); u, v = rot(0, d / 2 + .005, t); x, z = P0[0] + rx * a + u, P0[1] + rz * a + v; y = max(0.0, min(c['hang_m'], R.high - h - .05)); b = (x, z, w / 2, d / 2, t); y += R.y(x, z)
                if R.over(aabb(b)) > .02 or any(depth(b, q['box']) > .02 for q in R.solids): continue
                if any(gap(aabb(b), aabb((o['at'][0], o['at'][1], o['width_m'] / 2, .02, o['turn']))) < .12 for o in R.windows + R.doors): continue
                if any(abs(o['at'][1] + o['size'][2] / 2 - y - h / 2) < (o['size'][2] + h) / 2 + .05 and gap(aabb(b), aabb(item_box(o))) < .12 for o in wall): continue
                front = (x + u * 5 / max(d, .1) * .1, z + v * 5 / max(d, .1) * .1, w / 2, .25, t); hid = [i for q, i in low if depth(front, q) > .02 and i['at'][1] + i['size'][2] > y - (.03 if role != 'picture' else .1)]
                if any(i['at'][1] + i['size'][2] > y and depth(b, q) > .005 for q, i in low): continue
                fx, fz = rot(0, 1, t); v = fx * R.cam[0] + fz * R.cam[1]; s = (2.5 if v < -.5 else .8 if v < .5 else 0) + 3 * len(hid) + rr.random(); same = [math.dist((x, z), (o['at'][0], o['at'][2])) for o in wall if o['role'] == role]; s -= .4 * min(same + [4]); s += 4 * any('fire' in tags(i['role']) and 'burns' in c['tags'] and math.hypot(gap(aabb(b), aabb(q)), max(0, y - i['at'][1] - i['size'][2])) < 1.05 for q, i in low)
                if role == 'wall_shelf' or role == 'tool_rack': s += .5 * min([gap(aabb(b), aabb(q)) for q, i in low if K[i['role']]['class'] == 'table' or i['role'] in ('hearth', 'forge')] or [2])
                if best is None or s < best[0]: best = (s, x, y, z, t)
            if not best: note.append('%s: no free wall' % role if c['home'] != 'ceiling' else '%s: no free place under the ceiling' % role); break
            _, x, y, z, t = best
            if c['home'] == 'ceiling': wish = [w, d, rounded(R.high - y, 3)]; size, e, wish = size_of(role, wish, f.get('asset')); size = [w, d, wish[2]]          # as long as its chain must be
            n0 = '%s_h%d' % (role, 1 + sum(i['role'] == role for i in items + out)); i = _item(n0, role, [rounded(x, 3), rounded(y, 3), rounded(z, 3)], t, size, n0, f.get('why') or 'hangs there', e, wish, detail=.4); i['mount'] = 'ceiling' if c['home'] == 'ceiling' else 'wall'
            if e and e.boards: i['surface_m'] = e.boards
            out.append(i); (up if i['mount'] == 'ceiling' else wall).append(i)
    return out, sorted(set(note))


def _along(t): x, z = rot(1, 0, t); return x, z


def dress(items, spec, seed, size_of):
    """small things on tops, by set: at each seat, or anywhere inside the rim; on shelves board by board"""
    out = []; S = C.sets()
    for e in spec:
        st = S[e['set']]; hosts = [p for p in items if p['role'] == e['on'] and not p.get('tip')]; n = max(1, round(len(hosts) * e.get('share', 1))) if hosts and e.get('share', 1) > 0 else 0
        for h in rnd(seed, e['set'], e['on']).sample(hosts, n):
            r = rnd(seed, h['id'], e['set']); W, D, H = h['size']; levels = h.get('surface_m') or [H]; used = []; seats = [p for p in items if p['group'] == h['group'] and 'seat' in tags(p['role']) and p is not h]; round_ = 'round' in tags(h['role']); count = {}
            def put(role, x, z, lev=0):
                (a, b, c), en, wish = size_of(role); y = levels[lev]; top = min([v for v in levels if v > y + .01] or [9]) - y
                if c > top - .05 or abs(x) + a / 2 > W / 2 - .03 or abs(z) + b / 2 > D / 2 - .02 or round_ and math.hypot(abs(x) + a / 2, abs(z) + b / 2) > W / 2 - .01 or any(l == lev and abs(x - u) < (a + p) / 2 + .01 and abs(z - v) < (b + q) / 2 + .01 for u, v, p, q, l in used): return False
                used.append((x, z, a, b, lev)); u, v = rot(x, z, h['turn']); count[role] = count.get(role, 0) + 1
                out.append(dict(_item('%s/%s%d' % (h['id'], role, count[role]), role, [rounded(h['at'][0] + u, 3), rounded(h['at'][1] + y, 3), rounded(h['at'][2] + v, 3)], h['turn'], (a, b, c), h['group'], '%s on the %s' % (e['set'].replace('_', ' '), h['role'].replace('_', ' ')), en, wish, detail=.6), on=h['id'])); return True
            for p in seats if 'per_seat' in st else []:
                k = max(1, int(p['size'][0] / .75))
                for i in range(k):
                    x, z = rot(p['at'][0] - h['at'][0], p['at'][2] - h['at'][2], -h['turn']); x += (i - (k - 1) / 2) * .75 if k > 1 else 0
                    if r.random() < .3: continue                                                        # not every seat was used
                    for t in st['per_seat']:
                        for _ in range(r.randint(*t['count'])):
                            for _ in range(12):
                                if round_ or abs(W - D) < .05: q = math.hypot(x, z) or 1; g = W / 2 - r.uniform(.14, .3); u, v = x / q * g + r.uniform(-.1, .1), z / q * g + r.uniform(-.1, .1)
                                elif abs(x) > W / 2: u, v = (W / 2 - r.uniform(.1, .28)) * (1 if x > 0 else -1), r.uniform(-.15, .15)
                                else: u, v = min(W / 2 - .15, max(.15 - W / 2, x + r.uniform(-.22, .22))), (D / 2 - r.uniform(.08, .28)) * (1 if z > 0 else -1)
                                if put(t['role'], u, v): break
            open_ = [k for k in range(len(levels)) if levels[k] > .02 and (len(levels) == 1 or levels[k] < 1.75)] or [0]
            for t in st.get('shared', []) + st.get('on_surface', []):
                for _ in range(r.randint(*t['count']) * (1 if len(levels) == 1 else 2)):
                    for _ in range(20):
                        if put(t['role'], r.uniform(-W / 2, W / 2), r.uniform(-D / 2, D / 2) * (.5 if seats else 1 if len(levels) == 1 else .4), r.choice(open_)): break
    return out


# ------------------------------------------------------------------ items
def _item(id, role, at, turn, size, group, why, e=None, wish=None, detail=0.0, scale=1, state=None):
    i = {'id': id, 'role': role, 'asset': e.asset if e and e.path else None, 'variant': 0, 'state': state, 'at': at, 'turn': rounded(turn % 360, 1), 'scale': scale, 'tint': None, 'size': [rounded(v, 3) for v in size], 'group': group, 'on': None, 'mount': None, 'detail': detail, 'lock': False, 'why': why}
    if not i['asset']: i['wish'] = [rounded(v, 3) for v in (wish or size)]
    return i


def _items(m, w, R, seed):
    """the items of a mover at its place"""
    if m.items:                                                                                            # it was there before: as it was, or all of it moved
        a, (x, z, t) = m.pose0, w['pose']; dt = (t - a[2]) % 360
        if a == w['pose']: return [dict(i) for i in m.items]
        out = []; y0 = R.y(a[0], a[1]); y = R.y(x, z)
        for i in m.items: u, v = rot(i['at'][0] - a[0], i['at'][2] - a[1], dt); out.append(dict(i, at=[rounded(x + u, 3), rounded(i['at'][1] - y0 + y, 3), rounded(z + v, 3)], turn=rounded((i['turn'] + dt) % 360, 1)))
        return out
    base = {'must': 0.0, 'should': .2, 'like': .4}[m.strength]; out = []
    for k, (p, b) in enumerate(zip(m.parts, w['boxes'])):
        i = _item(p['id'], p['role'], [rounded(b[0], 3), R.y(b[0], b[1]), rounded(b[1], 3)], b[4], p['size'], m.id, p['why'], p['entry'], p['wish'], base + (.1 if k else 0), getattr(m, 'scale', 1))
        if p['entry'] and p['entry'].boards: i['surface_m'] = p['entry'].boards
        elif 'surface_m' in C.classes()[p['role']]: i['surface_m'] = [C.classes()[p['role']]['surface_m']]
        if C.classes()[p['role']]['owner'] == 'scenery' or C.classes()[p['role']]['class'] == 'ruin': i['variant'] = rnd(seed, p['id'], 'variant').randrange(8)
        if m.d.get('tint') and k == 0: i['tint'] = m.d['tint']
        out.append(i)
    return out


def _rest(i, b, R, solid):
    """may a loose thing lie here?"""
    a = aabb(b); return R.over(a) <= 0 and not any(depth(b, item_box(o)) > .01 for o in solid if o is not i) and not any(depth(b, k) > .01 for k in R.keep) and not any(depth(b, s['box']) > .01 for s in R.solids) and not any(q in R.path or q in R.bad for q in R.cells(a))


def _loose(items): return [i for i in items if i['on'] is None and i['role'] in ('stool', 'chair', 'floor_cushion') and i['id'] != i['group'] and not i['lock'] and not i.get('tip')]


def live(items, R, seed, share):
    """some loose seats stand as they were left: turned 5 to 25 degrees, pulled 0.05 to 0.2 m"""
    r = rnd(seed, 'life'); solid = [i for i in items if i['on'] is None and not i['mount'] and not FLAT & tags(i['role'])]
    for i in _loose(items):
        if i['state'] or r.random() >= share: continue
        t = (i['turn'] + r.choice((-1, 1)) * r.uniform(5, 25)) % 360; x, z = rot(0, -r.uniform(.05, .2), i['turn']); b = (rounded(i['at'][0] + x, 3), rounded(i['at'][2] + z, 3), i['size'][0] / 2, i['size'][1] / 2, rounded(t, 1))
        if _rest(i, b, R, solid): i.update(at=[b[0], R.y(b[0], b[1]), b[1]], turn=b[4], state='pulled')


# ------------------------------------------------------------------ this module's own judge
def audit(L):
    """[text]: what is wrong with a finished layout, from the items alone"""
    R = Room(L); I = L['items']; by = {i['id']: i for i in I}; err = []; floor = [i for i in I if i['on'] is None and not i['mount']]; solid = [i for i in floor if not FLAT & tags(i['role'])]; B = [item_box(i) for i in solid]; A = [aabb(b) for b in B]; bins = {}
    if len(by) < len(I): err.append('two things share an id')
    for k, a in enumerate(A):
        near = set()
        for i in range(int(a[0] // 4), int(a[2] // 4) + 1):
            for j in range(int(a[1] // 4), int(a[3] // 4) + 1): near |= set(bins.get((i, j), ())); bins.setdefault((i, j), []).append(k)
        err += ['%s stands in %s' % (solid[k]['id'], solid[n]['id']) for n in near if depth(B[k], B[n], a, A[n]) > .02 and not _round_clear(solid[k], solid[n])]
        err += ['%s blocks the door %s' % (solid[k]['id'], d['id']) for d in R.doors if depth(B[k], R.landing(d), a) > .02]
        if any(q in R.bad for q in R.cells(a)) and 'pond' != solid[k]['role']: err.append('%s stands where the ground is water or too steep' % solid[k]['id'])
    for i in floor:
        a = aabb(item_box(i))
        if R.over(a) > .02: err.append('%s is outside' % i['id'])
        err += ['%s is in %s' % (i['id'], s['id']) for s in R.solids if depth(item_box(i), s['box']) > .03]
        if abs(i['at'][1] - R.y(i['at'][0], i['at'][2])) > .02: err.append('%s is not on the ground' % i['id'])
    for i in I:
        if i['on'] is not None:
            h = by.get(i['on'])
            if not h: err.append('%s: nothing carries it' % i['id']); continue
            if min(abs(i['at'][1] - h['at'][1] - y) for y in (h.get('surface_m') or [h['size'][2]])) > .012: err.append('%s floats or sinks' % i['id'])
            x, z = rot(i['at'][0] - h['at'][0], i['at'][2] - h['at'][2], -h['turn'])
            if abs(x) + i['size'][0] / 2 > h['size'][0] / 2 + .012 or abs(z) + i['size'][1] / 2 > h['size'][1] / 2 + .012: err.append('%s hangs over the rim' % i['id'])
        elif i['mount']:
            if R.over(aabb(item_box(i))) > .03: err.append('%s is outside' % i['id'])
            if i['at'][1] + i['size'][2] > R.high + .02: err.append('%s goes through the ceiling' % i['id'])
        if not i['why']: err.append('%s has no reason' % i['id'])
    G = {}
    for i in floor: G.setdefault(i['group'], []).append(i)
    s = Solver(R, [Mover.of(v) for v in G.values()], 0)
    s.S = {m.id: m.world(m.pose0) for m in s.M}
    for m in s.M: m.zones = [z for z in m.zones if not next(i for i in G[m.id] if i['id'] == m.parts[z[0]]['id']).get('tip')]
    s.S = {m.id: m.world(m.pose0) for m in s.M}; bad, cut, lanes = s.reach(); err += ['%s: %s cannot be reached' % (b[1], b[2]) for b in bad if not (b[1] in by and by[b[1]].get('tip'))] + ['no lane to %s' % x for x in lanes] + (['%.0f%% of the floor is cut off' % (100 * cut)] if cut > .03 else [])
    if L['limits'].get('pieces') and len(I) > L['limits']['pieces']: err.append('%d things, %d are allowed' % (len(I), L['limits']['pieces']))
    if R.loop: err += _loop(s, R)
    return err


def _round_clear(a, b):
    """a round thing's corners are not there"""
    A, B = 'round' in tags(a['role']), 'round' in tags(b['role']); d = math.dist((a['at'][0], a['at'][2]), (b['at'][0], b['at'][2])); r, s = max(a['size'][:2]) / 2, max(b['size'][:2]) / 2
    return A and B and d > r + s - .02 or A and not B and away(a['at'][0], a['at'][2], item_box(b)) > r - .02 or B and not A and away(b['at'][0], b['at'][2], item_box(a)) > s - .02


def _loop(s, R):
    """can one run round something? the shut ground that the free ground encloses"""
    F = s.floor; got, B, n = F.flood(list(s.S.values()), R.loop['width_m'] / 2); nx = F.nx; seen = bytearray(got); best = 0
    def spread(k):
        Q = [k]; seen[k] = 1; m = 0
        while Q:
            k = Q.pop(); m += 1
            for o in (k + 1, k - 1, k + nx, k - nx):
                if 0 <= o < len(seen) and not seen[o]: seen[o] = 1; Q.append(o)
        return m
    spread(0)
    for k in range(len(seen)):
        if not seen[k]: best = max(best, spread(k) * R.q ** 2)
    return [] if best >= R.loop.get('island_m2', 4) else ['no loop %.1f m wide round %.0f m2 (the largest island is %.1f)' % (R.loop['width_m'], R.loop.get('island_m2', 4), best)]


# ------------------------------------------------------------------ from a request to a layout
def _sizer(r):
    cat = r.get('_cat') or C.Catalogue(r.get('assets') or [], r.get('style')); r['_cat'] = cat; K = C.classes()
    def size_of(role, size=None, asset=None):
        """(the box a role takes, its Entry or None, the size to ask for)"""
        wish = list(size or (K.get(role) or C.small().get(role) or {'size_m': [.14, .14, .12]})['size_m']); e = cat.look(role, wish, asset); return (list(e.size) if e and e.size else wish), e, wish
    return size_of


def smaller(r, level):
    """what a designer gives up when a place is too small, in this order; a "must" stays. Returns the request and what was given up"""
    r = dict(r, pieces=copy.deepcopy(r['pieces']), limits=dict(r['limits'])); W, D = r['space']['size_m']; K = C.classes(); note = []
    for p in r['pieces']:
        for w in p['with']:
            if w['relation'] == 'ranks':                                                                # as many rows as fit before the door, the first nearer when it is tight
                s = w.get('size') or K[w['role']]['size_m']; col = w.get('columns', 2); w['aisle_m'] = 1.0 if W < 8 else 1.4; w['size'] = [round(min(s[0], (W - 1.5 - w['aisle_m'] * (col - 1)) / col), 2), s[1], s[2]]; free = D - (p.get('size') or K[p['role']]['size_m'])[1] - K[p['role']]['use_space_m'].get('back', 0) * (K[p['role']]['home'] == 'axis') - 1.2
                G = [(g, int((free - g + .55) / (s[1] + .55))) for g in sorted({w.get('gap_m', 1.8)} | {v for v in (1.4, 1.1, .9) if v < w.get('gap_m', 1.8)}, reverse=True)]; most = max(n for _, n in G[:3]) or max(n for _, n in G)
                g, rows = next(((g, n) for g, n in G if n * col >= w['count'] or n >= most), G[-1])          # the widest gap that has room for the asked rows, else for the most
                rows = max(1, rows - max(0, level - 1)); w['gap_m'] = g; was = w['count']; w['count'] = 1 if level >= 2 and free - g < s[1] else min(was, rows * col); note += ['%d of the %ss' % (was - w['count'], w['role'].replace('_', ' '))] if was > w['count'] else []
    for w in (w for p in r['pieces'] if level >= 1 and 'at' not in p for w in p['with'] if w['relation'] == 'flank' and w['count'] > 1): w['count'] -= 1; note.append('one %s' % w['role'].replace('_', ' '))
    if level >= 3:                                                              # a very small room: the sofa alone, not a chair in the door
        for p in r['pieces']:
            if 'at' not in p and any(w['relation'] == 'flank' for w in p['with']): note += ['the ' + w['role'].replace('_', ' ') for w in p['with'] if w['relation'] == 'flank']; p['with'] = [w for w in p['with'] if w['relation'] != 'flank']
    if level >= 1: n = len(r['pieces']); r['pieces'] = [p for p in r['pieces'] if p['strength'] != 'like' or 'at' in p]; note += ['%d pieces that were only liked' % (n - len(r['pieces']))] if n > len(r['pieces']) else []; r['fill'] = [dict(f, count=(f['count'] + 1) // 2) for f in r['fill']]
    if level >= 2:
        for p in r['pieces']:                                                                        # a rug that finds no room goes before the seats on it
            if 'at' not in p and any(w['relation'] == 'under' for w in p['with']): note += ['the ' + w['role'].replace('_', ' ') for w in p['with'] if w['relation'] == 'under']; p['with'] = [w for w in p['with'] if w['relation'] != 'under']
            if level >= 3 and p['role'] == 'sofa' and 'at' not in p: s = p.get('size') or K['sofa']['size_m']; p['size'] = [round(max(1.4, s[0] * (.8, .7, .62)[min(level, 5) - 3]), 2), s[1], s[2]]; note.append('a smaller sofa')
            if level >= 5 and 'at' not in p and 'ranks' not in [w['relation'] for w in p['with']]: gone = [w for w in p['with'] if not tags(w['role']) & {'seat', 'fire'}]; note += ['the ' + w['role'].replace('_', ' ') for w in gone]; p['with'] = [w for w in p['with'] if not any(w is g for g in gone)]
        r['limits']['lane_m'] = min(r['limits']['lane_m'], .75 if r['setting'] == 'indoor' else 1.2); k = (1, 1, .88, .8, .72, .66, .62)[min(level, 6)]
        for p in r['pieces']:
            if 'at' in p: continue
            for w in p['with']:
                if w['relation'] == 'around' and w['count'] > 2: w['count'] = max(2 if level < 5 else 1, math.ceil(w['count'] * (.67 if level < 5 else .5))); note.append('a third of the loose seats')
                if w['relation'] in ('beside', 'front') and w['count'] > 1 and 'bays' not in p['relations'] and level >= 3: w['count'] = 1
            s = p.get('size') or K[p['role']]['size_m']; t = K[p['role']]['class']
            if t in ('table', 'shelf', 'bench') and s[0] > .8: p['size'] = [round(max(.8, s[0] * k), 2), round(s[1] * max(k, .8), 2), s[2]]; note.append('smaller tables and shelves')
            if level >= 3 and 'bays' in p['relations'] and p['role'] == 'bed' and 'two sleep over' not in p['why']: p.update(role='bunk', zone=p.get('zone'), why=p['why'] + '; two sleep over each other'); p['with'] = [dict(w, gap_m=.05) for w in p['with'] if w['role'] != 'locker']; note.append('bunks in place of single beds')
        if any('two sleep over' in p['why'] for p in r['pieces']): B = [p for p in r['pieces'] if 'two sleep over' in p['why'] and 'at' not in p]; gone = B[(len(B) + 1) // 2:]; r['pieces'] = [p for p in r['pieces'] if not any(p is q for q in gone)]
    if level >= 4:
        seen = {(p['relations'].get('faces') or {}).get('role') for p in r['pieces'] if p['strength'] == 'must'}                     # what the seats look at goes last
        L = sorted((p for p in r['pieces'] if p['strength'] == 'should' and 'at' not in p), key=lambda p: (p['role'] in seen, -K[p['role']]['size_m'][0] * K[p['role']]['size_m'][1]))[:level - 3]; r['pieces'] = [p for p in r['pieces'] if not any(p is q for q in L)]; note += ['the ' + p['id'].replace('_', ' ') for p in L]
    return r, sorted(set(note), key=note.index)


def once(r, seed, tries=4, kept=(), start=None, heat=3.0):
    """one layout. kept: {group: its items} that stay; start: {id: pose} to begin from"""
    t0 = time.perf_counter(); size_of = _sizer(r); r = dict(r, pieces=copy.deepcopy(r['pieces'])); held = [i for v in kept.values() for i in v if i.get('mount')] if kept else []; floor = {g: v for g, v in (kept or {}).items() if any(i['on'] is None and not i['mount'] for i in v)}; r['pieces'] = [p for p in r['pieces'] if p['id'] not in floor]; r['pieces'], short = patterns(r, size_of, [item_box(i) for v in floor.values() for i in v if i['on'] is None and not i['mount'] and not FLAT & tags(i['role'])]); card = C.card(r['place']) if r.get('place') else {}; best = None; want = {p['id']: p for p in r['pieces']}
    outside = r['setting'] == 'outdoor'; focus = next((p['id'] for p in r['pieces'] if p['strength'] == 'must'), None)
    for p in r['pieces']:
        if outside and 'stage' not in p: p['stage'] = 1 if p['strength'] == 'must' and p.get('zone', 'anchor') in ('anchor', 'middle', 'centre', 'fire', 'command', 'water', 'view', 'axis', 'turn', 'rows') or p.get('at_hint') and p.get('zone') is None or 'at' in p or any(z['name'] == p.get('zone') for z in r['space'].get('zones') or []) else 2
        if p['id'] == focus: p['focus'] = True
    for k in range(tries):
        R = Room(r); R.d = dict(R.d, _path_m=r.get('path_m', 1.8), _axis='axis' in card.get('order', '')); old = {g: Mover.of(v, want.get(g)) for g, v in floor.items()}; s = Solver(R, list(old.values()) + [Mover(p, size_of) for p in r['pieces']], '%s/%d' % (seed, k)).run(start, heat); q = (len(s.hard), len(s.gone), s.tight, s.score)
        if best is None or q < best[0]: best = (q, s, R)
        if not s.hard and len(s.gone) <= R.out and not s.tight and k >= 1: break
    _, s, R = best; items = []; more = fill(s, r['fill'], seed, size_of) if r['fill'] else []
    for m in s.M: items += _items(m, s.S[m.id], R, seed)
    for m, w in more: items += [dict(i, detail=.7 if FLAT & tags(i['role']) else .5) for i in _items(m, w, R, seed)]
    old = []
    if r['state'].get('ruin', 0) > .08 and outside: from lowpoly import compose_yard; items, old = compose_yard.weather(items, R, r['state']['ruin'], seed, size_of, _item, _rest, {p['role'] for p in r['pieces'] if p['strength'] == 'must'})
    items += [dict(i) for i in held]; new, note = hang(r, R, items, [dict(h, count=h['count'] - sum(i['role'] == h['role'] for i in held)) for h in r['hung']], seed, size_of); items += new; loose = [i for i in items if i['id'] not in {j['id'] for v in (kept or {}).values() for j in v}]
    items += dress(loose, r['tops'], seed, size_of) if r['tops'] else []; live(items, R, seed, .33 * min(1, r['state']['use'] * 2)); cap = r['limits'].get('pieces')
    if cap and len(items) > cap:                                                                             # the budget: what shows least goes first
        for i in sorted((i for i in items if i['detail'] >= .4 and not i['lock']), key=lambda i: (-i['detail'], i['id']))[:len(items) - cap]: items = [j for j in items if j is not i and j['on'] != i['id']]
        note.append('small things over the budget of %d' % cap)
    shut = (r['space'].get('site') or {}).get('shut'); old += ['a way to %s: the fallen stone lies before it, and did before anything was set out' % ', '.join(shut)] if shut else []
    note = note + old; short = short + (['no room: %s' % ', '.join(s.gone)] if s.gone else [])
    req = {k: v for k, v in r.items() if not k.startswith('_')}
    return {'layout_version': 1, 'name': r['name'], 'place': r.get('place'), 'setting': r['setting'], 'style': r['style'], 'seed': seed, 'space': {k: v for k, v in R.d.items() if not k.startswith('_')}, 'people': r.get('people') or {}, 'state': r['state'], 'camera': r['camera'], 'limits': r['limits'], 'items': items, 'ways': R.ways, 'gave_up': [],
            'stats': {'seconds': round(time.perf_counter() - t0, 2), 'tries': k + 1, 'repairs': s.repairs, 'cost': round(s.score, 1), 'tight': s.tight, 'solver': s.hard, 'short': short, 'notes': note, 'faults': []}, 'request': req}


def solve(r, seed=1, judge=None, rounds=3, levels=7, **k):
    """the first sound layout: the next seeds first, then smaller and smaller wishes. The best one when none is sound, its faults in stats"""
    r = C.request(r) if isinstance(r, str) or '_folder' not in r else r; best = None; t = 0.0; n = 0; asked = [dict(p) for p in r['pieces']]; todo = list(range(levels)); bare = []
    for level in todo:
        q, note = smaller(r, level); note = bare + note
        if level and q['pieces'] == last['pieces'] and q['limits'] == last['limits'] and level > 2: continue
        last = q
        for i in range(rounds if level == 0 else 2):
            L = once(q, seed + 1000 * i, tries=4 if level == 0 else 3, **k); t += L['stats']['seconds']; n += 1; L['gave_up'] = r.get('_notes', []) + note + L['stats']['short'] + L['stats']['notes']; e = audit(L); j = [] if e or not judge else judge(C.public(L)); hard, soft = j if isinstance(j, tuple) else (j, 0); e += ['judge: %s' % (x,) for x in hard]
            L['stats'].update(faults=e, level=level, rounds=n, advice=soft); q_ = (len(e), len(L['stats']['solver']) if not e else 0, len([n for n in L['gave_up'] if not n.startswith(('the years', 'style: '))]) if not e else 0, soft, L['stats']['tight'], L['stats']['cost'])
            if best is None or q_ < best['_q']: best = L; best['_q'] = q_
            if not e and not soft and not [n for n in L['gave_up'] if not n.startswith(('the years', 'style: '))]: break
        rugs = {w['role'] for p in r['pieces'] if 'at' not in p for w in p['with'] if w['relation'] == 'under'}
        if level == 0 and not bare and any('.%s' % x in f for x in rugs for f in best['stats']['faults']):               # a post stands where the rug would lie: the rug goes, not the seats
            bare = ['the ' + x.replace('_', ' ') for x in sorted(rugs)]; r = dict(r, pieces=[p if 'at' in p else dict(p, **{'with': [w for w in p['with'] if w['relation'] != 'under']}) for p in r['pieces']]); todo.insert(1, 0); continue
        if not best['stats']['faults'] and (level or not best['stats']['solver']): break          # sound, but a piece found no good place: try once with less
    if best['stats']['faults']: _without(best, judge)
    best.pop('_q', None)
    best['stats']['seconds'] = round(t, 2); best['seed'] = seed; best['request']['pieces'] = [{a: b for a, b in p.items() if a not in ('stage', 'focus') and not (p.get('pattern') and a in ('at', 'turn', 'pattern'))} for p in best['request']['pieces']]; return best


def _without(L, judge):
    """nothing smaller helped: a piece that stands wrong and is no "must" goes, and is told, if the place is the better for it"""
    P = {p['id'] for p in L['request']['pieces'] if p['strength'] != 'must' and 'at' not in p}; gone = sorted({f.replace('judge: ', '').split()[0].split('.')[0] for f in L['stats']['faults']} & P)
    if not gone: return
    G = groups(L); was, said = L['items'], L['gave_up']; lost = {i['id'] for g in gone for i in G.get(g, ())}; L['items'] = [i for i in was if i['id'] not in lost]; L['gave_up'] = said + ['no room: %s' % ', '.join(gone)]; e = audit(L); j = [] if e or not judge else judge(C.public(L)); e += ['judge: %s' % (x,) for x in (j[0] if isinstance(j, tuple) else j)]
    if len(e) >= len(L['stats']['faults']): L['items'], L['gave_up'] = was, said; return
    L['stats']['faults'] = e; L['request']['pieces'] = [p for p in L['request']['pieces'] if p['id'] not in gone]


def differ(A, B):
    """do two layouts differ to the eye? a main piece on another wall, or half of the anchors moved over 1 m"""
    P = {i['id']: i for i in A['items'] if i['id'] == i['group'] and i['on'] is None and i['detail'] < .4}; Q = {i['id']: i for i in B['items']}; far = [math.dist(P[k]['at'], Q[k]['at']) > 1 for k in P if k in Q]; main = next(iter(P), None)
    return main in Q and P[main]['turn'] != Q[main]['turn'] or sum(far) * 2 > len(far)


def several(r, seed=1, show=3, judge=None):
    r = C.request(r) if isinstance(r, str) else r; out = []
    for i in range(show * 3):
        L = solve(r, seed + 17 * i, judge)
        if (not L['stats']['faults'] or not out) and all(differ(o, L) for o in out): out.append(L)
        if len(out) == show: break
    return out


# ------------------------------------------------------------------ changes to a finished layout
def groups(L):
    """{group: its items, things on tops with their host's}"""
    by = {i['id']: i for i in L['items']}; G = {}
    for i in L['items']:
        h = i
        while h['on'] in by: h = by[h['on']]
        G.setdefault(h['group'], []).append(i)
    return G


def _back(L):
    r = json.loads(json.dumps(L['request'])); r['_folder'] = '.'; r['space'] = L['space']; return r


def again(L, seed=None, judge=None):
    """a new answer round the locks"""
    r = _back(L); G = {g: v for g, v in groups(L).items() if any(i['lock'] for i in v)}; seed = L['seed'] + 1 if seed is None else seed; got = {i['role'] for v in G.values() for i in v if i['id'].split('_f')[-1].isdigit()}
    r['fill'] = [dict(f, count=max(0, f['count'] - sum(i['role'] == f['role'] and '_f' in i['id'] for v in G.values() for i in v))) if f['role'] in got else f for f in r['fill']]; out = solve(r, seed, judge, kept=G); out['request'] = dict(L['request'], pieces=L['request']['pieces']); return _names(out, G)


def _names(L, G):
    """what is new keeps clear of the names of what stayed"""
    seen, old = {i['id'] for v in G.values() for i in v}, {id(i) for i in L['items'] if any(i['id'] == j['id'] for v in G.values() for j in v)}; used = set(seen); first = set()
    for i in L['items']:
        if i['id'] in seen and i['id'] not in first: first.add(i['id']); continue
        if i['id'] in used:
            n, k = i['id'].rstrip('0123456789'), 1
            while n + str(k) in used: k += 1
            was = i['id']; i['id'] = n + str(k); i['group'] = i['id'] if i['group'] == was else i['group']
        used.add(i['id'])
    return L


def add(L, piece, seed=1, judge=None):
    """puts one thing in. piece: a role, or a piece of a request. First everything stays; then the small things in the way go; then what is not locked may move. Returns the layout, its stats saying what moved"""
    p = {'role': piece} if isinstance(piece, str) else dict(piece); K = C.classes(); r = _back(L); names = {i['id'] for i in L['items']} | {q['id'] for q in r['pieces']}
    if p.get('role') not in K: raise C.ComposeError('add: %r is not a role%s' % (p.get('role'), C._guess(p.get('role'), K)))
    n, k = p.get('id') or p['role'], 2
    while n in names: n = '%s%d' % (p.get('id') or p['role'], k); k += 1
    p = dict({'relations': {}, 'with': [], 'strength': 'must', 'why': 'asked for'}, **p); p['id'] = n; size_of = _sizer(r); G = groups(L); hung = K[p['role']]['home'] in ('hung', 'ceiling'); r['tops'] = []; r['fill'] = []; want = {q['id']: q for q in r['pieces']}; t0 = time.perf_counter()
    if hung:
        new, note = hang(r, Room(r), L['items'], [dict(role=p['role'], count=1, size=p.get('size'), over=p.get('over'), why=p['why'])], seed, size_of)
        if not new: raise C.ComposeError('add: %s' % '; '.join(note))
        out = json.loads(json.dumps(C.public(L))); new[0]['id'] = new[0]['group'] = n; out['items'].append(new[0]); out['request']['hung'] = out['request'].get('hung', []) + [{'role': p['role'], 'count': 1, 'why': p['why']}]; out['stats'].update(faults=audit(out), moved=[], dropped=[]); return out
    held = [i for v in G.values() for i in v if i['mount']]; small = {g for g, v in G.items() if re.search(r'_[fw]\d+$', g) and not any(i['lock'] for i in v)}; floor = {g: [i for i in v] for g, v in G.items() if not v[0]['mount']}; best = None
    for step, gone, loose in ((0, set(), False), (1, small, False), (2, set(), True), (3, small, True)):
        for s0 in range(3):
            R = Room(r); R.ways = L.get('ways', []); R.path = _painted(R); M = []; start = {}
            for g, v in floor.items():
                if g in gone: continue
                m = Mover.of(v, want.get(g)); m.locked = not loose or any(i['lock'] for i in v); M.append(m)
                if not m.locked: start[g] = m.pose0
            q = Mover(dict(p, focus=False), size_of); s = Solver(R, M + [q], '%s/%d/%d' % (seed, step, s0), 700)
            if loose: s.run({k: v for k, v in start.items()}, 1.0)
            else: s.run()
            if q.id not in s.S: continue
            items = [i for m in s.M for i in _items(m, s.S[m.id], R, seed)] + held; back = []
            for g in sorted(gone):                                                                            # the small things that are not in the way after all
                v = floor[g]
                if all(_rest(i, item_box(i), R, [o for o in items if o['on'] is None and not o['mount'] and not FLAT & tags(o['role'])]) for i in v if i['on'] is None): items += v; back.append(g)
            out = dict(json.loads(json.dumps(C.public(L))), items=items); out['request']['pieces'] = [o for o in out['request']['pieces'] if o['role'] != p['role'] or o['id'] in G] + [dict(p)]          # one of its kind that never fitted is what this one makes good
            e = audit(out); j = judge(C.public(out)) if judge and not e else []; e += ['judge: ' + h for h in (j[0] if isinstance(j, tuple) else j)]; was = {g: v[0]['at'] for g, v in floor.items()}; now = {i['id']: i['at'] for i in items}
            out['stats'].update(faults=e, seconds=round(time.perf_counter() - t0, 2), moved=[g for g, v in floor.items() if v[0]['id'] in now and math.dist(now[v[0]['id']], v[0]['at']) > .02], dropped=[g for g in sorted(gone) if g not in back])
            if best is None or len(e) < len(best['stats']['faults']): best = out
            if not e: return out
    if best is None: raise C.ComposeError('add: no wall is long enough for a %s' % p['role'])
    return best


def _painted(R):
    S = set()
    for W in R.ways:
        for a, b in zip(W['points'], W['points'][1:]): S |= {(i, j) for i, j in R.cells((min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])), W['width_m'] / 2 + R.q) if _off(a, b, (i + .5) * R.q, (j + .5) * R.q) <= W['width_m'] / 2 + .72 * R.q}
    return S


def disturb(L, event=None, use=None, neglect=0, seed=1, judge=None):
    """a tidy layout after something happened (events.json). Locked groups stay. Every change is checked where it is made; what still shuts a way or a door is taken back at the end"""
    E = C.events(); names = ([event] if event else []) + (['in_use'] if use and not event else []) + ([E['neglect'][min(4, max(1, int(math.ceil(neglect * 4 if neglect <= 1 and neglect != 1 else neglect)))) - 1]] if neglect else [])
    for n in names:
        if n not in E['events']: raise C.ComposeError('event: %r is not one of %s' % (n, ', '.join(E['events'])))
    L = json.loads(json.dumps(C.public(L))); R = Room(dict(L)); R.ways = L.get('ways', []); R.path = _painted(R); r0 = _back(L); size_of = _sizer(r0); told = []; K = C.classes(); M = R.main; door = (M['at'][0], M['at'][1]); size0 = len(L['items']); hist = []; roles0 = {i['id']: i['role'] for i in L['items']}; items0 = json.loads(json.dumps(L['items']))
    look = lambda: audit(L) or (lambda j: list(j[0] if isinstance(j, tuple) else j))(judge(C.public(L)) if judge else [])
    def was(i): hist.append((i['id'], json.loads(json.dumps(i))))
    for name in names:
        e = E['events'][name]; r = rnd(seed, name, L['name']); I = L['items']; by = {i['id']: i for i in I}; emptied = []; free = lambda i: not i['lock']
        def drop(T):
            ids = {i['id'] for i in T}; emptied.extend(by[i['on']] if i['on'] in by else i for i in T); L['items'][:] = [i for i in L['items'] if i['id'] not in ids and i['on'] not in ids and by.get(i['on'], i)['on'] not in ids]
        def solid(): return [i for i in L['items'] if i['on'] is None and not i['mount'] and not FLAT & tags(i['role'])]
        for g in e.get('gone', ()):
            W = set(g['what']); T = [i for i in L['items'] if free(i) and (i['role'] in W or W & tags(i['role']) or 'small' in W and i['on']) and r.random() < g['share']]
            if T: told.append('gone: %d %s' % (len(T), ', '.join(sorted({i['role'].replace('_', ' ') for i in T})[:6]))); drop(T)
        if 'burn' in e:
            fires = [i for i in L['items'] if 'fire' in tags(i['role'])] or [r.choice([i for i in solid()] or L['items'])] if L['items'] else []
            if not fires: told.append('nothing here can burn'); continue
            f = fires[0]['at']; core, away_ = e['burn']['core_m'], e['burn']['gone_m']; T = [i for i in L['items'] if free(i) and math.dist(i['at'], f) < away_ and ('burns' in tags(i['role']) or i['on'] and i['role'] in ('papers', 'book_stack', 'book_row', 'cloth_small', 'loaf', 'wrapping', 'notes'))]; drop(T); told.append('fire at the %s: %d things burnt away' % (fires[0]['role'].replace('_', ' '), len(T))); emptied[:] = [fires[0]]
            for i in L['items']:
                if free(i) and math.dist(i['at'], f) < core and i is not fires[0] and (K.get(i['role']) or {}).get('kind') in ('furniture', 'prop'): i['state'] = 'burnt'
            drop([i for i in L['items'] if i['on'] and by[i['on']]['state'] == 'burnt' and free(i)])
        for i in L['items']:
            if i['role'] in e.get('state', ()) and free(i) and i['state'] is None: i['state'] = e['state'][i['role']]
        seats = e.get('seats') or {}
        if 'pulled' in seats and not seats['pulled']:
            for i in _loose(L['items']):                                                                 # pushed in again
                if i['state'] == 'pulled':
                    h = next((o for o in L['items'] if o['id'] == i['group'] and o is not i), None)
                    if h: i['turn'] = round(i['turn'] / 90) * 90 % 360 if 'round' not in tags(h['role']) else i['turn']; i['state'] = None
        for i in _loose(L['items']):
            u = r.random(); a, b, c = seats.get('gone', 0), seats.get('fallen', 0), seats.get('pulled', 0)
            if u < a: drop([i])
            elif u < a + b:
                side = r.choice(('back', 'left', 'right')); w, d, h = i['size']; s = [w, h, d] if side == 'back' else [h, d, w]; x, z = rot(0, -1, i['turn'])
                for q in (.35, .5, .2, .7, .1):
                    bx = (rounded(i['at'][0] + x * q, 3), rounded(i['at'][2] + z * q, 3), s[0] / 2, s[1] / 2, i['turn'])
                    if _rest(i, bx, R, solid()): was(i); i.update(at=[bx[0], R.y(bx[0], bx[1]), bx[1]], size=s, state='fallen', tip=side); i.pop('surface_m', None); break
            elif u < a + b + c: i['state'] = i['state'] or '?'
        for i in L['items']:
            if i['state'] == '?': i['state'] = None; i['_pull'] = True
        for i in [i for i in L['items'] if i.pop('_pull', None)]: was(i); _pull(i, R, solid(), r)
        for h in sorted((i for i in L['items'] if K.get(i['role'], {}).get('class') == 'table' and free(i) and not i['mount'] and i['on'] is None), key=lambda i: math.dist((i['at'][0], i['at'][2]), door))[:e.get('tip', 0)]:
            w, d, t = h['size']; a = math.degrees(math.atan2(door[0] - h['at'][0], door[1] - h['at'][2])); turn = round((a + 180) / 15) * 15 % 360; drop([i for i in L['items'] if i['on'] == h['id']]); s = [w, t, d]; b = (h['at'][0], h['at'][2], w / 2, t / 2, turn); others = [i for i in solid() if i['group'] != h['id']]
            if _rest(h, b, R, others):
                was(h)
                h.update(turn=turn, size=s, state='fallen', tip='back'); h.pop('surface_m', None)
                for i in [i for i in solid() if i['group'] == h['id'] and i is not h and depth(b, item_box(i)) > .01]:
                    for _ in range(40):
                        x, z = i['at'][0] + r.uniform(-1.2, 1.2), i['at'][2] + r.uniform(-1.2, 1.2); q = (rounded(x, 3), rounded(z, 3), i['size'][0] / 2, i['size'][1] / 2, i['turn'])
                        if _rest(i, q, R, solid()): was(i); i.update(at=[q[0], R.y(x, z), q[1]]); break
                    else: drop([i])
        worst = len(look())
        for a in e.get('add', ()):
            role = a['role']; sz, en, wish = size_of(role); soft = bool(FLAT & tags(role)); n = max(1, round(a['per_10_m2'] * R.W * R.D / 10)); n = min(n, 40); got = 0
            for _ in range(n * 40):
                if got == n: break
                where = a['where']; cx, cz = R.W / 2, R.D / 2
                if where == 'way': u = r.random(); x, z = cx + (door[0] - cx) * u + r.gauss(0, .5), cz + (door[1] - cz) * u + r.gauss(0, .5)
                elif where == 'emptied' and emptied or where == 'source' and emptied: h = r.choice(emptied); u, v = rot(r.uniform(-.5, .5) * h['size'][0], h['size'][1] / 2 + sz[1] / 2 + r.uniform(0, .3), h['turn']) if where == 'emptied' else (r.gauss(0, .9), r.gauss(0, .9)); x, z = h['at'][0] + u, h['at'][2] + v
                elif where == 'openings': o = r.choice(R.doors + R.windows); u, v = rot(r.gauss(0, o['width_m'] / 2), sz[1] / 2 + abs(r.gauss(0, .6)), o['turn']); x, z = o['at'][0] + u, o['at'][1] + v
                elif where in ('walls', 'corners'): side = r.randrange(4); u = r.random() if where == 'walls' else r.choice((.06, .94)); x, z = ((u * R.W, sz[1] / 2 + .03), (u * R.W, R.D - sz[1] / 2 - .03), (sz[0] / 2 + .03, u * R.D), (R.W - sz[0] / 2 - .03, u * R.D))[side]
                else: x, z = r.uniform(0, R.W), r.uniform(0, R.D)
                t = r.randrange(0, 360, 15) if where not in ('walls', 'corners') else r.choice((0, 180)) if side < 2 else r.choice((90, 270)); b = (rounded(x, 3), rounded(z, 3), sz[0] / 2, sz[1] / 2, t)
                if where in ('walls', 'corners') and side > 1: b = (rounded((sz[1] / 2 + .03) if side == 2 else R.W - sz[1] / 2 - .03, 3), b[1], b[2], b[3], t)
                own = [i for i in L['items'] if i['role'] == role]
                hot = 'fire' if 'burns' in tags(role) else 'burns' if 'fire' in tags(role) and where != 'source' else None
                if hot and any(hot in tags(i['role']) and i['state'] not in ('burnt', 'empty') and gap(aabb(b), aabb(item_box(i))) < 1.02 for i in L['items']): continue
                if sz[2] > .05 and any(depth(b, k) > 0 for k in R.keep): continue                            # a door must still open
                if soft:
                    if R.over(aabb(b)) > 0 or any(depth(b, s['box']) > 0 for s in R.solids) or any(depth(b, item_box(o)) > .05 for o in solid()) or any(math.dist((x, z), (o['at'][0], o['at'][2])) < max(sz[:2]) for o in own): continue
                elif not _rest(None, b, R, solid()): continue
                m = '%s_e%d' % (role, got + 1); k = got + 1
                while any(i['id'] == m for i in L['items']): k += 1; m = '%s_e%d' % (role, k)
                i = _item(m, role, [b[0], R.y(b[0], b[1]), b[1]], t, sz, m, '%s: %s' % (name.replace('_', ' '), {'way': 'dropped on the way out', 'emptied': 'below what was emptied', 'openings': 'came in through the opening', 'walls': 'set down by the wall', 'source': 'where it burnt'}.get(where, 'left there')), en, wish, detail=.5); L['items'].append(i); hist.append((m, None))
                if not soft and len(look()) > worst: L['items'].pop(); hist.pop(); continue                  # it would shut a way: another place is tried
                got += 1
        L['state'] = dict(L['state'], **({'event': name} if name not in E['neglect'] else {'neglect': (E['neglect'].index(name) + 1) / 4}))
    if use is not None: [was(i) for i in _loose(L['items'])]; L['state']['use'] = use; live(L['items'], R, seed, .5 * use)
    for i in [i for i in L['items'] if i['mount'] == 'ceiling' and not i['lock'] and i['at'][1] < 2.0]:           # a lamp over a table that is gone would hit heads
        if not any(depth(item_box(i), item_box(o)) > 0 for o in L['items'] if K.get(o['role'], {}).get('class') == 'table' and not o.get('tip')):
            if R.high - 2.05 > .2: i['size'][2] = rounded(R.high - 2.05, 3); i['at'][1] = 2.05
            else: L['items'].remove(i)
    left = {i['id'] for i in L['items']}; lost = {}
    for i in L['items']:                                                                                    # what belonged to a thing that is gone stands for itself
        if i['group'] not in left: i['group'] = i['id']
    for n, q in roles0.items():
        if n not in left: lost[q] = lost.get(q, 0) + 1
    if lost: L['gave_up'] = L.get('gave_up', []) + ['%s took away: %s' % (' and '.join(names).replace('_', ' '), ', '.join('%d %s' % (v, k) for k, v in sorted(lost.items())))]
    L['request']['pieces'] = [p for p in L['request'].get('pieces', []) if p['id'] in left or p['id'] not in roles0 and not (p['role'] in lost and not any(i['role'] == p['role'] for i in L['items']))]                    # the tidy layout keeps the whole request
    err = look(); undone = 0
    def back(k): n, old = hist[k]; return [old if i['id'] == n and old else i for i in L['items'] if i['id'] != n or old]
    while err and hist:                                                                                     # the change that does the harm is taken back, or the last one when no single one does it
        now = L['items']; best = (len(err), len(hist) - 1, err)
        for k in range(len(hist) - 1, max(-1, len(hist) - 25), -1):
            L['items'] = back(k); e = look()
            if len(e) < best[0]: best = (len(e), k, e)
            if not e: break
        L['items'] = now; L['items'] = back(best[1]); n, old = hist.pop(best[1]); undone += 1; err = look()
        later = next((q for q in range(best[1], len(hist)) if hist[q][0] == n), None)
        if later is not None: hist[later] = (n, old)                                                       # a second change of the same thing now goes back to before the first
    for k, text in (('fallen', 'lies on its side'), ('pulled', 'was pushed back')):
        T = [i['role'] for i in L['items'] if i['state'] == k and any(n == i['id'] for n, _ in hist)]; told += ['%d %s %s' % (T.count(q), q.replace('_', ' '), text) for q in sorted(set(T))]
    T = [next(i['role'] for i in L['items'] if i['id'] == n) for n, old in hist if old is None and any(i['id'] == n for i in L['items'])]; told += ['new: %d %s' % (T.count(q), q.replace('_', ' ')) for q in sorted(set(T))]
    if L['items'] == items0: told.append('nothing could change: every try shut a way or a door, or there was nothing it touches')
    if undone: told.append('%d changes taken back: they shut a way or a door' % undone)
    L['stats'] = dict(L.get('stats') or {}, faults=err, told=told, before=size0, after=len(L['items'])); return L


def _pull(i, R, solid, r):
    t = (i['turn'] + r.choice((-1, 1)) * r.uniform(5, 25)) % 360; x, z = rot(0, -r.uniform(.1, .3), i['turn']); b = (rounded(i['at'][0] + x, 3), rounded(i['at'][2] + z, 3), i['size'][0] / 2, i['size'][1] / 2, rounded(t, 1))
    if _rest(i, b, R, solid): i.update(at=[b[0], R.y(b[0], b[1]), b[1]], turn=b[4], state='pulled')

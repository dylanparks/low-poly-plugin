"""The room inside a building, for lp compose: its floor, walls, doors, windows, what stands in it, and the ways up. Standard library only.

  room(path, room_at=None, storey=0, given=None) -> the "space" of a layout (profiles/places/FORMAT.md), in whole metres of the building
     path      a species with walls, or its .scn.json      room_at   [x, z] in the building: the room round that point; without it the one in the middle, or the largest when that is much larger
     storey    0 the ground floor, 1 the next ...; -1 a cellar      given     {"size_m", "doors", ...}: what a person says of a room no program finds
HOW. The floor of the storey (its "walk" surfaces) is laid out in squares of 10 cm; walls (collision boxes that reach from the knee over the head) take theirs away, doors are shut, arcades and posts are not walls:
what stays in one piece is the room. A layout needs a rectangle: the room's own box when it nearly fills it (a tower's foot or an apse in it becomes a solid), else the largest rectangle in it (a round hut, an L).
A stair is a solid; its foot, and on the floor above its head, is a door in the side of it, so the floor before it stays free and one can get there. On an upper storey the way up is the main door."""
import json, math, os

from lowpoly import compose as C

Q = .1
UP = ((0, 'S'), (90, 'E'), (180, 'N'), (270, 'W'))


def _head(t): a = math.radians(t); return round(math.sin(a), 6), round(math.cos(a), 6)
def _area(P): return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(P, P[1:] + P[:1]))) / 2


def _in(P, x, z):
    odd = False
    for (a, b), (c, d) in zip(P, P[1:] + P[:1]):
        if (b > z) != (d > z) and x < (c - a) * (z - b) / (d - b) + a: odd = not odd
    return odd


def _quad(cx, cz, w, d, t):
    f = _head(t); r = f[1], -f[0]; return [(cx + u * w / 2 * r[0] + v * d / 2 * f[0], cz + u * w / 2 * r[1] + v * d / 2 * f[1]) for u, v in ((1, 1), (-1, 1), (-1, -1), (1, -1))]


class Shell:
    """what a building says of itself, from its marks and sockets"""
    def __init__(self, d, path):
        from lowpoly import fx, scenery
        self.path = path; self.panes = []; self.thick = {}
        if 'scn_version' in d and 'format' not in d:
            i = scenery.assemble(scenery.Species(scenery.load(path)), 0); b = i.sp.bases[i.base]; marks = i.marks(); socks = [dict(group=s.group, pos=s.pos, q=s.q, **s.extras) for s in b.sockets]; nodes = dict(i.sp.d.get('nodes') or {})
            for q in getattr(i, 'pieces', ()):                   # glass that nobody opens, down to the floor, is a window
                if q.shape == 'leaf' and not q.k.get('node'): self.panes += C._middles(q.mesh)
                if q.shape == 'slab': self.thick[q.id] = q.k.get('thick_m') or .2
        else: b = d['bases'][0]; marks = b['marks']; socks = [dict(group=s['group'], pos=s['pos'], q=s['q'], **s['extras']) for s in b['sockets']]; nodes = {n['name']: n for n in b['nodes']}
        self.nodes = nodes; self.moves = any(n.get('move') == 'turn' for n in nodes.values()); self.pivots = [n['pivot'] for n in nodes.values() if n.get('move') == 'turn' and n.get('pivot')]
        self.socks = [s for s in socks if 'width_m' in s]; self.boxes, self.floors, self.ramps, own = [], [], [], {}
        for m in marks:
            q, (x, y, z), s = m['q'], m['at'], m.get('size'); e = m.get('extras') or m
            if m['name'] == 'collide.box' and s:
                t = 2 * math.degrees(math.atan2(q[1], q[3])); P = _quad(x, z, s[0], s[2], t); w, dd = (s[0], s[2]) if round(t / 90) % 2 == 0 else (s[2], s[0])
                k = dict(piece=m.get('piece'), x0=x - w / 2, y0=y - s[1] / 2, z0=z - dd / 2, x1=x + w / 2, y1=y + s[1] / 2, z1=z + dd / 2, quad=P, straight=min(t % 90, 90 - t % 90) < 1)
                if not k['straight']: k.update(x0=min(p[0] for p in P), x1=max(p[0] for p in P), z0=min(p[1] for p in P), z1=max(p[1] for p in P))
                self.boxes.append(k); own.setdefault(k['piece'], []).append(k)
            elif m['name'] == 'walk' and abs(q[0]) + abs(q[2]) < 1e-3:
                P = [tuple(p) for p in e.get('polygon') or ()] or (_quad(x, z, s[0], s[2], 2 * math.degrees(math.atan2(q[1], q[3]))) if s else [])
                if len(P) > 2 and _area(P) > .5: self.floors.append((y, P, [[tuple(p) for p in h] for h in e.get('holes') or ()], m.get('piece')))
            elif m['name'] == 'walk' and s: a, b_ = (fx._add((x, y, z), fx.qrot(q, (0, 0, k * s[2] / 2))) for k in (-1, 1)); self.ramps.append((*sorted((a, b_), key=lambda p: p[1]), s[0], m.get('piece')))
        room_of = {s['piece'] for s in self.socks if s.get('piece')}; far = lambda L: dict(x0=min(b['x0'] for b in L), y0=min(b['y0'] for b in L), z0=min(b['z0'] for b in L), x1=max(b['x1'] for b in L), y1=max(b['y1'] for b in L), z1=max(b['z1'] for b in L)); wide = lambda b: max(b['x1'] - b['x0'], b['z1'] - b['z0'])
        self.things = []                                         # a chimney, a stove, posts: they stand in the room or at it, they are not its walls
        for n, L in own.items():
            if n and n not in room_of:
                f = far(L); hollow = sum((b['x1'] - b['x0']) * (b['z1'] - b['z0']) for b in L) < .5 * (f['x1'] - f['x0']) * (f['z1'] - f['z0'])               # a rail round a well is its bars, not the hole
                self.things += L if hollow and f['y1'] - f['y0'] < 1.4 else [dict(f, piece=n)] if wide(f) < 3.2 else [b for b in L if wide(b) < .7]
        fires = d.get('hearths')
        if isinstance(fires, dict): fires = [dict(h, id=k) for k, h in fires.items()]
        if fires is None: fires = [{'role': m.get('role') or 'hearth', 'at': m['at'], 'turn': round(2 * math.degrees(math.atan2(m['q'][1], m['q'][3])) / 90) % 4 * 90, 'width_m': m['size'][0], 'drawn': bool(m.get('drawn'))} for m in marks if m['name'] == 'hearth'] or None
        self.basins = [(p['at'][0], p['at'][2]) for b in (d['bases'].values() if isinstance(d.get('bases'), dict) else ()) for p in b.get('pieces') or () if p.get('id') == 'basin' and p.get('at')]; self.fires = fires; self.storeys = d.get('storeys') or {}; self.stairs = [dict(w, id=n) for n, w in d['stairs'].items()] if isinstance(d.get('stairs'), dict) else None
        if self.stairs is None:                                  # an older file: from the ramps of its flights, those that are no steps up to a door
            self.stairs = []
            for n in sorted({r[3] for r in self.ramps}, key=str):
                L = sorted((r for r in self.ramps if r[3] == n), key=lambda r: r[0][1]); a, b_ = L[0], L[-1]; turn = lambda r: round(math.degrees(math.atan2(r[1][0] - r[0][0], r[1][2] - r[0][2]))) % 360
                if b_[1][1] - a[0][1] > 1.9: self.stairs.append({'id': n, 'outside': False, 'foot': a[0], 'foot_turn': turn(a), 'head': b_[1], 'head_turn': turn(b_), 'width_m': a[2], 'piece': n, 'well': None, 'climbable': True})

    def levels(self):
        """(the names of the storeys, their heights), the ground floor's among them"""
        low = min([s['pos'][1] for s in self.socks if s.get('height_m', 0) >= 1.6] or [y for y, *_ in self.floors] or [min((b['y0'] for b in self.boxes), default=0.0)])
        if self.storeys: L = {int(k): v['floor_m'] for k, v in self.storeys.items()}; return {**L, **({0: low} if abs(L.get(0, low) - low) < .6 else {})}
        L = {0: low}; last = low
        for y in sorted({y for y, P, *_ in self.floors if _area(P) > 3}):
            if y > last + 1.9: L[max(L) + 1] = last = y
        return L


def _cells(S, low, walls, arches):
    """({cell: True} floor that is free of walls, its lower corner)"""
    F = [(P, [h for h in H if _area(h) > 6]) for y, P, H, _ in S.floors if abs(y - low) < .13]
    if not F: return {}
    x0, z0 = min(p[0] for P, _ in F for p in P), min(p[1] for P, _ in F for p in P); x1, z1 = max(p[0] for P, _ in F for p in P), max(p[1] for P, _ in F for p in P); G = set(); nx, nz = int(math.ceil((x1 - x0) / Q)), int(math.ceil((z1 - z0) / Q)); at = lambda i, j: (x0 + (i + .5) * Q, z0 + (j + .5) * Q)
    for j in range(nz):
        for i in range(nx):
            p = at(i, j)
            if any(_in(P, *p) and not any(_in(h, *p) for h in H) for P, H in F) or any(_in(P, *p) for P in arches): G.add((i, j))
    whole = set(G)
    def shut(P):
        a, b, c, d = min(p[0] for p in P), min(p[1] for p in P), max(p[0] for p in P), max(p[1] for p in P)
        for i in range(max(0, int((a - x0) / Q)), min(nx, int((c - x0) / Q) + 1)):
            for j in range(max(0, int((b - z0) / Q)), min(nz, int((d - z0) / Q) + 1)):
                if (i, j) in G and _in(P, *at(i, j)): G.discard((i, j))
    for w in walls: shut(w['quad'])
    for s in S.socks:                                            # doors are shut, arches stay open
        if s['group'] != 'arch' and low - .4 < s['pos'][1] < low + .4 and s.get('height_m', 0) >= 1.6: t = 2 * math.degrees(math.atan2(s['q'][1], s['q'][3])); f = _head(t); e = s.get('thick_m', .4); shut(_quad(s['pos'][0] - f[0] * e / 2, s['pos'][2] - f[1] * e / 2, s['width_m'] + .1, max(e, .15), t))
    return {'free': G, 'all': whole, 'at': at, 'o': (x0, z0), 'n': (nx, nz)}


def _parts(G):
    left = set(G); out = []
    while left:
        k = left.pop(); T = {k}; todo = [k]
        while todo:
            i, j = todo.pop()
            for n in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
                if n in left: left.discard(n); T.add(n); todo.append(n)
        out.append(T)
    return sorted(out, key=lambda T: (-len(T), min(T)))


def _largest(T):
    """the largest rectangle of cells in a set: (i0, j0, i1, j1), the ends beyond"""
    I = [k[0] for k in T]; J = [k[1] for k in T]; a, b = min(I), max(I) + 1; up = [0] * (b - a + 1); best = (0, None)
    for j in range(min(J), max(J) + 1):
        for i in range(a, b): up[i - a] = up[i - a] + 1 if (i, j) in T else 0
        st = []
        for i in range(b - a + 1):
            s = i
            while st and st[-1][1] >= up[i]:
                s, h = st.pop(); n = h * (i - s)
                if n > best[0]: best = (n, (a + s, j + 1 - h, a + i, j + 1))
            st.append((s, up[i]))
    return best[1]


def _pieces(T, most=8):
    """a set of cells as few rectangles"""
    T = set(T); out = []
    while len(T) >= 4 and len(out) < most: a, b, c, d = _largest(T); out.append((a, b, c, d)); T -= {(i, j) for i in range(a, c) for j in range(b, d)}
    return out


def _bites(T, b):
    """(the box b of a room less what cuts more than half of a side off, the rectangles in it that are no floor): a tower's foot, an apse, a thicker wall between two thinner ones"""
    for _ in range(9):
        L = [q for p in _parts({(i, j) for i in range(b[0], b[2]) for j in range(b[1], b[3])} - T) if len(p) >= 4 for q in ([(min(k[0] for k in p), min(k[1] for k in p), max(k[0] for k in p) + 1, max(k[1] for k in p) + 1)] if len(p) > .6 * (max(k[0] for k in p) + 1 - min(k[0] for k in p)) * (max(k[1] for k in p) + 1 - min(k[1] for k in p)) else _pieces(p))]
        for q in L:
            k = next((k for k in range(4) if q[k] == b[k] and (q[3] - q[1] if k % 2 == 0 else q[2] - q[0]) > .5 * (b[3] - b[1] if k % 2 == 0 else b[2] - b[0]) and (q[2] - q[0] if k % 2 == 0 else q[3] - q[1]) < 1.6 / Q), None)
            if k is not None: b = tuple(q[(k + 2) % 4] if n == k else v for n, v in enumerate(b)); break
        else: return b, L
    return b, L


def _arcade(S, low, walls):
    """(the piers between the arches of an inner arcade: they stand in the room, the floor under the arches)"""
    out, under = [], {}; F = [P for y, P, *_ in S.floors if abs(y - low) < .13]; A = [s for s in S.socks if s['group'] == 'arch' and low - .4 < s['pos'][1] < low + .4]
    for w in walls:
        for s in A:
            if s.get('piece') != w['piece']: continue
            f = _head(2 * math.degrees(math.atan2(s['q'][1], s['q'][3]))); r = f[1], -f[0]; e = s.get('thick_m', .4); mx, mz = (w['x0'] + w['x1']) / 2, (w['z0'] + w['z1']) / 2; dx, dz = mx - s['pos'][0], mz - s['pos'][2]
            if abs(dx * f[0] + dz * f[1] + e / 2) > .3 or not all(any(_in(P, mx + k * f[0] * (e / 2 + .5), mz + k * f[1] * (e / 2 + .5)) for P in F) for k in (-1, 1)): continue
            if abs(abs(dx * r[0] + dz * r[1]) - s['width_m'] / 2 - (abs(r[0]) * (w['x1'] - w['x0']) + abs(r[1]) * (w['z1'] - w['z0'])) / 2) < .35:
                out.append(w) if not any(w is o for o in out) else None; under[s['pos'][0], s['pos'][2]] = _quad(s['pos'][0] - f[0] * e / 2, s['pos'][2] - f[1] * e / 2, s['width_m'], e + .5, 2 * math.degrees(math.atan2(s['q'][1], s['q'][3])))
    return out, list(under.values())


def shell(path, kept={}):
    """(the file, its Shell), read once as long as the file is the same"""
    k = os.path.abspath(path); d = C.read(path)
    if not isinstance(d, dict): raise C.ComposeError('space.from: %s is no building' % path)
    if 'scene_version' in d: return d, None
    t = hash(json.dumps(d, sort_keys=True))
    if kept.get('key') != (k, t):
        try: kept.update(shell=Shell(d, path), key=(k, t))
        except (KeyError, TypeError, IndexError, ValueError) as e: raise C.ComposeError('space.from: %s is no building this version can read (%s: %s)' % (path, type(e).__name__, e))
    return d, kept['shell']


def room(path, room_at=None, storey=None, given=None):
    if storey is None:                                           # the ground floor, or the first floor with a room when the building stands on a mass
        d, S = shell(path); L = sorted(S.levels()) if S is not None and S.boxes else [0]; L = [n for n in L if n >= 0] or L; first = None
        for n in L:
            try: return room(path, room_at, n, given)
            except C.ComposeError as e: first = first or e
        raise first
    d, S = shell(path)
    if S is None: return C.from_scene(d, path)
    given = given or {}; L = S.levels()
    if not S.boxes: raise C.ComposeError('space.from: %s has no walls with collision boxes; leave "from" out and give size_m and doors' % path)
    if storey not in L: raise C.ComposeError('space.storey: %s has no storey %s; there are %s' % (path, storey, ', '.join('%d (floor at %.2f m)' % v for v in sorted(L.items()))))
    low = L[storey]; inside = lambda b, t: b['x0'] > t['x0'] - .01 and b['x1'] < t['x1'] + .01 and b['z0'] > t['z0'] - .01 and b['z1'] < t['z1'] + .01
    walls = [b for b in S.boxes if b['y1'] - b['y0'] > 1.6 and b['y0'] < low + 1.0 and b['y1'] > low + 1.4 and not any(t['y0'] < low + 1.0 and inside(b, t) for t in S.things)]; piers, arches = _arcade(S, low, walls); walls = [w for w in walls if not any(w is p for p in piers)]
    G = _cells(S, low, walls, arches); by_hand = bool(given.get('size_m') and given.get('doors')); fail = None; low_over = []
    T = _parts(G['free']) if G else []; T = [t for t in T if len(t) * Q * Q > 1.5]
    if not T: fail = 'no floor with walls round it was found on storey %d' % storey
    else:
        at, (ox, oz) = G['at'], G['o']; I = [k for t in T for k in t]; mid = room_at or at((min(k[0] for k in I) + max(k[0] for k in I)) / 2 - .5, (min(k[1] for k in I) + max(k[1] for k in I)) / 2 - .5); near = [min(math.dist(at(*k), mid) for k in t) for t in T]
        if room_at: n = near.index(min(near)); fail = 'no floor at room_at %s on storey %d' % (list(room_at), storey) if near[n] > .6 else None
        else: n = next((i for i, v in enumerate(near) if v < .12 and len(T[i]) > .45 * len(T[0])), 0)
        if not room_at:                                          # a hall with a colonnade round it: the hall, not the colonnade
            lone = lambda t: sum((i + a, j + b) not in G['all'] for i, j in t for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))) < .1 * 4 * math.sqrt(len(t))
            if not lone(T[n]): n = next((i for i, t in enumerate(T) if len(t) * Q * Q > 10 and lone(t)), n)
        T = T[n]
    if fail:
        if not by_hand: raise C.ComposeError('space.from: %s: %s; give size_m and doors, too' % (path, fail))
        W, D = (float(v) for v in given['size_m']); B = S.boxes; cx, cz = room_at or ((min(b['x0'] for b in B) + max(b['x1'] for b in B)) / 2, (min(b['z0'] for b in B) + max(b['z1'] for b in B)) / 2); R = [cx - W / 2, cz - D / 2, cx + W / 2, cz + D / 2]; odd = []
    else:
        I = [k[0] for k in T]; J = [k[1] for k in T]; b = (min(I), min(J), max(I) + 1, max(J) + 1)
        if len(T) < .84 * (b[2] - b[0]) * (b[3] - b[1]): b = _largest(T)
        b, odd = _bites(T, b); R = [ox + b[0] * Q, oz + b[1] * Q, ox + b[2] * Q, oz + b[3] * Q]
        def face(k):                                             # the edge goes to the wall's own face
            n = 'x1 z1 x0 z0'.split()[k]; a, c = ('z0', 'z1') if k % 2 == 0 else ('x0', 'x1'); u, v = (R[1], R[3]) if k % 2 == 0 else (R[0], R[2]); H = {}
            for w in walls:
                o = min(w[c], v) - max(w[a], u)
                if w['straight'] and abs(w[n] - R[k]) < .16 and o > .2: H[round(w[n], 4)] = H.get(round(w[n], 4), 0) + o
            return max(H, key=lambda e: (H[e], -abs(e - R[k]))) if H else None
        E = [face(k) for k in range(4)]; R = [r if e is None else e for r, e in zip(R, E)]
        odd = [(ox + p[0] * Q, oz + p[1] * Q, ox + p[2] * Q, oz + p[3] * Q) for p in odd]; odd = [o for o in odd if min(o[2] - o[0], o[3] - o[1]) > .16 or not (o[0] < R[0] + .15 or o[1] < R[1] + .15 or o[2] > R[2] - .15 or o[3] > R[3] - .15)]
    x0, z0, x1, z1 = R; W, D = x1 - x0, z1 - z0
    # ---- how high
    tops = []
    for k, (a, c) in enumerate((('z0', 'z1'), ('x0', 'x1'), ('z0', 'z1'), ('x0', 'x1'))):
        n = 'x1 z1 x0 z0'.split()[k]; u, v = (z0, z1) if k % 2 == 0 else (x0, x1); H = [w['y1'] for w in walls if abs(w[n] - R[k]) < .16 and min(w[c], v) - max(w[a], u) > .2]; tops += [max(H)] if H else []
    posts = [t['y1'] for t in S.things if t['y1'] > low + 2 and t['y0'] < low + .6 and x0 - .4 < (t['x0'] + t['x1']) / 2 < x1 + .4 and z0 - .4 < (t['z0'] + t['z1']) / 2 < z1 + .4]; high = min(tops) if tops else min(posts) if posts else low + 2.8
    if piers:                                                    # the nave is higher than its aisles
        over = max(p['y1'] for p in piers)
        if over > high + .3:
            X = sorted({round(p['x0'], 3) for p in piers} | {round(p['x1'], 3) for p in piers}); Z = sorted({round(p['z0'], 3) for p in piers} | {round(p['z1'], 3) for p in piers}); side = X[-1] - X[0] < W - .6
            low_over = [r for r in ([x0, z0, X[0] - x0, D], [X[-1], z0, x1 - X[-1], D]) if r[2] > .5] if side else [r for r in ([x0, z0, W, Z[0] - z0], [x0, Z[-1], W, z1 - Z[-1]]) if r[3] > .5]; high = over
    for y, P, H, n in S.floors:                                  # the floor over it, less its boards
        if y < low + 1.9: continue
        N = [(x0 + W * (i + .5) / 9, z0 + D * (j + .5) / 9) for i in range(9) for j in range(9)]; hit = sum(_in(P, *p) and not any(_area(h) > 6 and _in(h, *p) for h in H) for p in N)
        if hit > .4 * len(N): high = min(high, y - S.thick.get(n, .25))
    high = max(high, low + 1.9)
    # ---- stairs: a solid, and a door in the side of it
    ways, solid = [], []; reach = lambda y: abs(y - low) < .45
    def clip(a, b, c, e): return [max(x0, a), max(z0, b), min(x1, c), min(z1, e)]
    def flight(w):
        L = [r for r in S.ramps if r[3] == w.get('piece') and low - .3 < r[0][1] < w['head'][1] - .1]; P = [(p[0] + k * f[1] * r[2] / 2, p[2] - k * f[0] * r[2] / 2) for r in L for f in [_head(math.degrees(math.atan2(r[1][0] - r[0][0], r[1][2] - r[0][2])))] for p in r[:2] for k in (-1, 1)]
        if not P: P = [(p[0] + k * f[1] * w['width_m'] / 2 + e * f[0], p[2] - k * f[0] * w['width_m'] / 2 + e * f[1]) for p, t, e in ((w['foot'], w['foot_turn'], .3), (w['head'], w['head_turn'], 0)) for f in [_head(t)] for k in (-1, 1)]
        return P
    for w in S.stairs:
        for end, turn in (('foot', w['foot_turn'] + 180), ('head', w['head_turn'])):
            p = w[end]
            if not reach(p[1]) or not (x0 - .2 < p[0] < x1 + .2 and z0 - .2 < p[2] < z1 + .2) or w.get('from', 0) is None and end == 'foot': continue
            t = round(turn / 90) % 4 * 90; f = _head(t); P = flight(w) if end == 'foot' else [tuple(q) for q in w.get('well') or ()] or next((h for y, _, H, _ in S.floors if abs(y - low) < .13 for h in H if min(math.dist(q, (p[0], p[2])) for q in h) < 1.3), None) or [(p[0] + k * f[1] * w['width_m'] / 2 - e * f[0], p[2] - k * f[0] * w['width_m'] / 2 - e * f[1]) for k in (-1, 1) for e in (0, 1.6)]
            r = clip(min(q[0] for q in P), min(q[1] for q in P), max(q[0] for q in P), max(q[1] for q in P)); px, pz = min(x1, max(x0, p[0])), min(z1, max(z0, p[2]))
            if r[2] - r[0] < .1 or r[3] - r[1] < .1: continue
            i = {(0, 1): 3, (1, 0): 2, (0, -1): 1, (-1, 0): 0}[int(f[0]), int(f[1])]; r[i] = (px, pz)[i % 2]                             # its side ends where one steps on or off
            for k, e in enumerate((x0, z0, x1, z1)):
                if k != i and abs(r[k] - e) < .4: r[k] = e          # no dead corner behind it
            room_ = [px - x0, pz - z0, x1 - px, z1 - pz][i]; far = lambda k: [r[0] - x0, r[1] - z0, x1 - r[2], z1 - r[3]][k]
            if room_ < .55:                                      # it ends at a wall: one steps on or off at the side
                i, was = max(((i + 1) % 4, (i + 3) % 4), key=far), i; px, pz = (r[i], pz - (.45 if was == 3 else -.45 if was == 1 else 0)) if i % 2 == 0 else (px - (.45 if was == 2 else -.45 if was == 0 else 0), r[i]); t = (270, 180, 90, 0)[i]; room_ = far(i); w = dict(w, width_m=.9)
            ways.append({'id': w['id'], 'wall': None, 'at': [C.near(px - x0, 3), C.near(pz - z0, 3)], 'turn': t, 'width_m': C.near(min(w['width_m'], (r[3] - r[1]) if i % 2 == 0 else (r[2] - r[0])), 3), 'swing': None, 'hinge': None, 'landing_m': C.near(max(.5, min(1.0, room_)), 3), 'stair': end})
            solid.append(dict(id=w['id'] if end == 'foot' else w['id'] + '_well', r=r, h=high - low if end == 'foot' else .9))
    # ---- what stands in it
    for t in S.things + piers:
        if t['y1'] > low + .3 and t['y0'] < low + 1.6: solid.append(dict(id=None, r=clip(t['x0'], t['z0'], t['x1'], t['z1']), h=t['y1'] - low))
    solid += [dict(id=None, r=clip(*o), h=high - low) for o in odd]; solid = [s for s in solid if s['r'][2] - s['r'][0] > .03 and s['r'][3] - s['r'][1] > .03]
    cover = lambda a, b: all(a[k] >= b[k] - .12 for k in (0, 1)) and all(a[k] <= b[k] + .12 for k in (2, 3)); solid = [s for i, s in enumerate(solid) if s['id'] or not any(o is not s and (o['id'] or j < i) and cover(s['r'], o['r']) for j, o in enumerate(solid))]
    # ---- openings
    doors, windows = [], []
    for s in S.socks:
        x, y, z = s['pos']
        if y > low + 2 or y < low - .6 or y > high - .3: continue
        side = min((abs(x - x0), 'W'), (abs(x - x1), 'E'), (abs(z - z0), 'N'), (abs(z - z1), 'S')); a, l = (x - x0, W) if side[1] in 'NS' else (z - z0, D); tall = s['height_m'] >= 1.6 and y < low + .3
        if side[0] > s.get('thick_m', .5) + .3 or not 0 < a < l: continue
        leaf = any(math.hypot(q[0] - x, q[2] - z) < .75 * s['width_m'] for q in S.pivots); pane = not leaf and any(math.hypot(q[0] - x, q[2] - z) < .4 * s['width_m'] and abs(q[1] - y - s['height_m'] / 2) < .5 * s['height_m'] for q in S.panes); a = C.near(a, 3)
        if tall and not leaf and s['width_m'] >= 1.6:             # a wide opening without a leaf, behind it an apse, a niche: walls, and no other way out. The altar may stand before it
            f = {'N': (0, -1), 'S': (0, 1), 'W': (-1, 0), 'E': (1, 0)}[side[1]]; far = lambda p: (p[0] - x) * f[0] + (p[2] - z) * f[1]
            if any(_in(w['quad'], x + f[0] * .1 * k, z + f[1] * .1 * k) for w in walls for k in range(8, 80)) and not any(o is not s and o.get('height_m', 0) >= 1.6 and far(o['pos']) > .5 for o in S.socks): continue
        if tall and not pane: doors.append({'wall': side[1], 'at_m': a, 'width_m': s['width_m'], 'swing': 'in' if S.moves and storey == 0 else None, '_leaf': 0 if leaf else 1})
        else: windows.append({'id': 'window%d' % (len(windows) + 1), 'wall': side[1], 'at_m': a, 'width_m': s['width_m'], 'sill_m': C.near(max(0, y - low), 3), 'head_m': C.near(y - low + s['height_m'], 3)})
    doors.sort(key=lambda q: q.pop('_leaf')); fit = lambda q: q['at_m'] - q['width_m'] / 2 >= -.001 and q['at_m'] + q['width_m'] / 2 <= (W if q['wall'] in 'NS' else D) + .001
    for q in doors + windows:                                    # an opening that begins behind the corner is cut to the room
        if not fit(q): l = W if q['wall'] in 'NS' else D; a, b_ = max(0, q['at_m'] - q['width_m'] / 2), min(l, q['at_m'] + q['width_m'] / 2); q.update(at_m=C.near((a + b_) / 2, 3), width_m=C.near(math.floor((b_ - a) * 1000) / 1000, 3))
    if not doors and storey == 0 and not by_hand:                # the door stands further off (a round hut), or the hall is open all round
        far = sorted((math.hypot(max(x0 - s['pos'][0], s['pos'][0] - x1, 0), max(z0 - s['pos'][2], s['pos'][2] - z1, 0)), i) for i, s in enumerate(S.socks) if s.get('height_m', 0) >= 1.6 and abs(s['pos'][1] - low) < .5); w = 1.2; side, a = 'S', W / 2
        if far and far[0][0] < 2.5: s = S.socks[far[0][1]]; x, _, z = s['pos']; f = _head(2 * math.degrees(math.atan2(s['q'][1], s['q'][3]))); side = ('E' if f[0] > 0 else 'W') if abs(f[0]) > abs(f[1]) else 'S' if f[1] > 0 else 'N'; a = x - x0 if side in 'NS' else z - z0; w = min(w, s['width_m'])
        elif walls and not any(o['stair'] for o in ways) and all(any(abs(b['x1' if k == 0 else 'z1' if k == 1 else 'x0' if k == 2 else 'z0'] - R[k]) < .2 for b in walls) for k in range(4)): raise C.ComposeError('space.from: %s: no way into this room was found; give size_m and doors, too' % path)
        l = W if side in 'NS' else D; a = min(l - w / 2 - .05, max(w / 2 + .05, a)); block = [(s['r'][0] - x0, s['r'][2] - x0) if side in 'NS' else (s['r'][1] - z0, s['r'][3] - z0) for s in solid if abs(s['r'][{'W': 0, 'N': 1, 'E': 2, 'S': 3}[side]] - R[{'W': 0, 'N': 1, 'E': 2, 'S': 3}[side]]) < 1.0]
        free = [v for v in sorted((k * .05 for k in range(int(l / .05) + 1)), key=lambda v: abs(v - a)) if w / 2 <= v <= l - w / 2 and not any(v - w / 2 < q and v + w / 2 > p for p, q in block)]; doors = [{'wall': side, 'at_m': C.near(free[0] if free else a, 3), 'width_m': C.near(w, 3), 'swing': None}]
    doors = [q for i, q in enumerate(doors) if not any(o['wall'] == q['wall'] and abs(o['at_m'] - q['at_m']) < (o['width_m'] + q['width_m']) / 2 - .1 for o in doors[:i])]         # a pair of leaves, or an arch with a door in it, is one way in
    doors = [dict(q, id='door%d' % (i + 1), main=not i) for i, q in enumerate(doors)]
    if storey: H = sorted((w for w in ways if w['stair'] == 'head'), key=lambda w: not next(s['climbable'] for s in S.stairs if s['id'] == w['id'])); doors = H[:1] + doors + H[1:]
    doors += [w for w in ways if not any(w is q for q in doors)]
    for i, q in enumerate(doors): q['main'] = not i
    if not doors and not by_hand: raise C.ComposeError('space.from: %s: no way up to storey %d was found; give size_m and doors, too' % (path, storey))
    # ---- fires
    hot = None
    if S.fires is not None:
        hot = []
        for h in S.fires:
            x, y, z = h['at']; up = storey > 0 and h.get('flue') and h['flue']['top_m'] > low + 2 and h['role'] == 'hearth' and y < low - 1.2
            if not (x0 - .8 < x < x1 + .8 and z0 - .8 < z < z1 + .8 and (up or abs(y - low) < 1.2)): continue
            q = {'role': h.get('role', 'hearth'), 'at': [C.near(min(max(x, x0), x1) - x0, 3), C.near(min(max(z, z0), z1) - z0, 3)], 'turn': h['turn'], 'width_m': C.near(h['width_m'], 3), 'drawn': bool(h.get('drawn')) and not up}
            if up:                                               # the flue goes on through this storey: a fire may stand at it, when the stair leaves it room
                f = _head(h['turn']); g = (q['at'][0] + x0 + f[0] * .8, q['at'][1] + z0 + f[1] * .8); w = q['width_m'] / 2; g = (g[0] - (w if f[1] else .8), g[1] - (w if f[0] else .8), g[0] + (w if f[1] else .8), g[1] + (w if f[0] else .8)); zone = [s['r'] for s in solid if s['id']] + [(lambda c, e: (c[0] - e[0], c[1] - e[1], c[0] + e[0], c[1] + e[1]))((o['at'][0] + x0 + _head(o['turn'])[0] * .5, o['at'][1] + z0 + _head(o['turn'])[1] * .5), (.6, .6)) for o in ways]
                if any(min(g[2], r[2]) - max(g[0], r[0]) > .05 and min(g[3], r[3]) - max(g[1], r[1]) > .05 for r in zone): continue
                if any(COMP[o['wall']] == h['turn'] and abs(o['at_m'] - q['at'][o['wall'] in 'EW']) < (o['width_m'] + q['width_m']) / 2 - .1 for o in windows + [o for o in doors if o['wall']]): continue
            hot.append(dict(q, id='hearth%d' % (len(hot) + 1)))
    windows = [w for w in windows if not any(COMP[w['wall']] == h['turn'] and abs(w['at_m'] - h['at'][w['wall'] in 'EW']) < .45 for h in hot or [] if h['drawn'])]              # the mouth of a fireplace is no window
    N = S.nodes; over = (S.storeys.get(str(storey + 1)) or {}).get('node'); above = [n for n in ('roof', over or ('upper' if storey == 0 else None)) if n and (n in N or not N)]; k = 0; out = []
    for s in sorted(solid, key=lambda s: (s['id'] is None, s['r'], s['h'])):
        a, b_, c, e = s['r']; k += s['id'] is None; out.append(dict({'id': s['id'] or ('basin' if any(a <= x <= c and b_ <= z <= e for x, z in S.basins) and max(c - a, e - b_) < 5 else 'fixed%d' % k), 'rect': [C.near(a - x0, 3), C.near(b_ - z0, 3), C.near(c - a, 3), C.near(e - b_, 3)], 'turn': 0, 'height_m': C.near(s['h'], 3)}, **({'open': True} if s['id'] else {})))
    return dict({'hearths': hot, 'size_m': [C.near(W, 3), C.near(D, 3)], 'height_m': C.near(high - low, 3), 'doors': doors, 'windows': windows, 'origin': {'at': [C.near(x0, 3), C.near(low, 3), C.near(z0, 3)], 'turn': 0}, 'solid': out, 'storey': storey, 'above': above}, **({'low': [[C.near(r[0] - x0, 3), C.near(r[1] - z0, 3), C.near(r[2], 3), C.near(r[3], 3)] for r in low_over]} if low_over else {}))


COMP = C.COMPASS

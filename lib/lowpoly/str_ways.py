"""Ways up: a stair or a ladder to every upper floor somebody could stand on, found room for before the building is put together. Standard library only.

  W = Ways(K, Y, rooms, ...)     K the Kit (str_build.py), Y the tops of the floors from the ground floor up, rooms [(x0, z0, x1, z1)] inside the walls, one a floor (or one Round for a tower)
  W.well(i)                      the openings floor i needs: give them to its slab as "holes"
  W.build(i, low, up)            after floor i + 1 is there: the flight from floor i to i + 1, its handrail, and the rail round the well above. low, up: the pieces it stands on and leans on
  shorten(K, ...)                rows of joists that stop at a well, with a trimmer across their ends
What was built is told in the species fields "stairs" and "storeys" (arch_fields.py).

HOW A STAIR IS CHOSEN. A walker 0.7 m wide who can lift a foot 0.35 m climbs what rises at most 0.225 a step, on treads of 0.19 and more, 0.88 m wide and more: any steeper and the second step ahead is already as
high as a knee. So the comfortable pitch is tried first (0.21 by 0.27), then a tighter one, straight along a wall, round a corner or back on itself, in every corner of the room. It must start on a floor with 0.85 m
before it, arrive with 0.85 m beyond it, keep off doors, hearths, posts and the well of the flight below, and one must be able to walk from the door (or from the head of the last flight) to its foot. The first that
does, by COST, is taken. A round room gets a stair that winds up along its wall, or round a newel where it is small or where doors need the wall. Only where none of them fits: a steep stair, then a ladder
through a hatch, both told as "climbable": false."""
import math

from lowpoly.str_shapes import treads

HEAD, CLEAR = 1.95, .85                                       # headroom over a tread; free floor before the foot and beyond the head
TIERS = ((.212, .27, 1.05), (.222, .24, .95), (.2245, .2, .88))      # rise, run, width: all of them a walker climbs
STEEP = (.27, .2, .72)
BODY = .37                                                    # the walker, and a hair


def turn_of(d): return round(math.degrees(math.atan2(d[0], d[1])), 1) % 360


def put(p, rot, at): c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot)); return (p[0] * c + p[1] * s + at[0], -p[0] * s + p[1] * c + at[1])


def box(P): return (min(p[0] for p in P), min(p[1] for p in P), max(p[0] for p in P), max(p[1] for p in P))


def meet(a, b, e=1e-6): return a[0] < b[2] - e and b[0] < a[2] - e and a[1] < b[3] - e and b[1] < a[3] - e


def within(a, b, e=1e-6): return a[0] >= b[0] - e and a[1] >= b[1] - e and a[2] <= b[2] + e and a[3] <= b[3] + e


def off(p, Q):
    """how far a point is from a convex outline, 0 inside"""
    best = 1e9; s = set()
    for a, b in zip(Q, Q[1:] + Q[:1]):
        dx, dz = b[0] - a[0], b[1] - a[1]; l = dx * dx + dz * dz
        if l < 1e-12: continue
        s.add((dx * (p[1] - a[1]) - dz * (p[0] - a[0])) > 0); t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dz) / l)); best = min(best, math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dz))
    return 0.0 if len(s) == 1 else best


class Flight:
    """one stair in its own space (as the shape "stairs": first riser at (0, 0), climbing toward -Z) and, once it has a place, in the building's"""
    def __init__(self, kind, H, tier, th, turn=1, first=.5, steep=False):
        ri, run, w = tier; n = max(3, int(math.ceil(H / ri - 1e-6))); h = H / n; self.kind, self.H, self.w, self.n, self.h, self.run, self.steep, self.turn, self.th = kind, H, w, n, h, run, steep, turn, th; self.k = dict(rise_m=H, width_m=w, step_m=[h, run]); self.inner = None
        low = max(0, int((H - th - HEAD) / h + 1e-6)); trim = lambda most: min(.04, -(min(low, most) * run) + .36); g = .04                      # so many steps may lie under the floor above
        if kind == 'straight': L = n * run; self.legs = [(-w / 2, -L, w / 2, 0.0)]; z0 = trim(n - 4); self.hole = [(-w / 2 - g, z0), (w / 2 + g, z0), (w / 2 + g, -L + .1), (-w / 2 - g, -L + .1)]; self.rails = [((s * w / 2, 0.0), (s * w / 2, -L), 0, n) for s in (-1, 1)]
        elif kind == 'quarter':
            n1 = max(1, min(n - 2, int(round((n - 1) * first)))); n2 = n - 1 - n1; a = n1 * run; self.k.update(type='landing', turn_deg=90 * turn, first=(n1 + .001) / (n - 1)); X = lambda x: x * turn; z0 = trim(n1); self.legs = [tuple(box([(X(-w / 2), -a - w), (X(w / 2), 0.0)])), tuple(box([(X(w / 2), -a - w), (X(w / 2 + n2 * run), -a)]))]
            e = w / 2 + n2 * run - .1; self.hole = [(X(x), z) for x, z in ([(-w / 2 - g, z0), (w / 2 + g, z0), (w / 2 + g, -a + g), (e, -a + g)] if z0 > -a + .3 else [(-w / 2 - g, -a + g), (e, -a + g)]) + [(e, -a - w - g), (-w / 2 - g, -a - w - g)]]
            self.rails = [((X(w / 2), 0.0), (X(w / 2), -a), 0, n1), ((X(w / 2), -a), (X(w / 2 + n2 * run), -a), n1 + 1, n), ((X(-w / 2), 0.0), (X(-w / 2), -a), 0, n1), ((X(w / 2), -a - w), (X(w / 2 + n2 * run), -a - w), n1 + 1, n)]
        elif kind == 'half':
            n1 = (n - 1) // 2; n2 = n - 2 - n1; a = n1 * run; self.k.update(type='landing', turn_deg=180 * turn, first=(n1 + .001) / (n - 2)); X = lambda x: x * turn; zh = (n2 - n1) * run; self.legs = [tuple(box([(X(-w / 2), -a - w), (X(w * 1.5), 0.0)]))]; self.hole = [(X(x), z) for x, z in ((-w / 2 - g, zh - .1), (w * 1.5 + g, zh - .1), (w * 1.5 + g, -a - w - g), (-w / 2 - g, -a - w - g))]
            self.rails = [((X(w / 2 + .05), -a), (X(w / 2 + .05), zh), n1 + 2, n), ((X(w * 1.5), -a), (X(w * 1.5), zh), n1 + 2, n), ((X(-w / 2), 0.0), (X(-w / 2), -a), 0, n1)]
        elif kind == 'ladder': L = H * (.28 if not steep else .17); self.legs = [(-.3, -L - .1, .3, 0.0)]; self.hole = [(-.42, -L + .72), (.42, -L + .72), (.42, -L - .14), (-.42, -L - .14)]; self.rails = []; self.run = L
        if kind == 'ladder': self.E = [((-.27, 0.0), (.27, 0.0)), ((-.27, -L - .14), (.27, -L - .14))]
        else: self.E = treads(self.k)[0]
        self.props = [(X(x), -a - w + .09) for x in (-w / 2 + .09, w / 2 - .09 if kind == 'quarter' else 1.5 * w - .09)] if kind in ('quarter', 'half') else []; self.mid = (n1 + 1) * h if self.props else 0       # posts under the landing
        self.rot, self.at = 0, (0.0, 0.0); self.climb = kind != 'ladder' and not steep; self._way()

    def _way(self):
        a, b = self.E[-1]; m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2); d = (b[1] - a[1], -(b[0] - a[0])); l = math.hypot(*d) or 1; self.head, self.hd = m, (d[0] / l, d[1] / l)
        if self.kind == 'half': self.hd = (0.0, 1.0)
        a, b = self.E[0]; d = (b[1] - a[1], -(b[0] - a[0])); l = math.hypot(*d) or 1; self.foot, self.fd = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), (d[0] / l, d[1] / l)

    def placed(self, rot, at):
        o = object.__new__(Flight); o.__dict__.update(self.__dict__); f = lambda p: put(p, rot, at); v = lambda p: put(p, rot, (0, 0)); o.rot, o.at = rot, at; o.legs = [box([f((l[0], l[1])), f((l[2], l[3]))]) for l in self.legs]; o.hole = [f(p) for p in self.hole]; o.rails = [(f(a), f(b), i, j) for a, b, i, j in self.rails]; o.E = [(f(a), f(b)) for a, b in self.E]; o.props = [f(p) for p in self.props]
        o.foot, o.head, o.hd, o.fd = f(self.foot), f(self.head), v(self.hd), v(self.fd); return o

    def zone(self, head=False):
        """the free floor before the foot, or beyond the head"""
        p, d, w, e = (self.head, self.hd, self.w, 1) if head else (self.foot, self.fd, self.w, -1); x, z = d[0] * e, d[1] * e; q = (-z, x); return box([(p[0] + q[0] * s * w / 2 + x * t, p[1] + q[1] * s * w / 2 + z * t) for s in (-1, 1) for t in (0, CLEAR if self.kind != 'ladder' else .5)])

    def solid(self):
        """what of it stands in the way on the lower floor"""
        if self.kind == 'ladder': return [[(l[0], l[1]), (l[2], l[1]), (l[2], l[3]), (l[0], l[3])] for l in self.legs]
        return [[a, b, d, c] for i, ((a, b), (c, d)) in enumerate(zip(self.E, self.E[1:])) if self.h * i - .2 < 1.9]

    def end(self, head=False): p, d, e = (self.head, self.hd, .47) if head else (self.foot, self.fd, -.47); return (p[0] + d[0] * e, p[1] + d[1] * e)


class Round:
    """a room in a tower: middle, how far its wall is (to the flats), where its door is (degrees, as at_deg: 90 is the front). how: 'wall' winds along the wall, 'newel' round a post, away from `face`, where the doors are.
    spins [(start, degrees a step)]: where doors on several sides leave little choice, flight by flight; 0 degrees a step: up along the wall as usual, only the start is given"""
    def __init__(self, x, z, r, door=90, how=None, face=None, gap=.95, spins=()): self.x, self.z, self.r, self.door, self.how, self.face, self.gap, self.spins = x, z, r, door, how or ('wall' if r > 1.75 else 'newel'), door if face is None else face, gap, spins


class Spiral(Flight):
    """a stair that winds about (cx, cz) from start degrees on, the way at_deg counts; step below 0: the other way"""
    def __init__(self, H, th, cx, cz, inner, w, start, step, post, most=None):
        n = steps(H); self.kind, self.H, self.w, self.n, self.h, self.th, self.steep, self.climb = 'spiral', H, w, n, H / n, th, False, True; g = self.turn = 1 if step > 0 else -1; self.c, self.inner, self.start, self.span, self.post = (cx, cz), inner, start, n * step, post; m = inner + w / 2; self.run = math.radians(abs(step)) * m
        self.k = dict(type='spiral', rise_m=H, width_m=w, step_m=[H / n, .3], inner_m=inner, turn_deg=self.span); self.rot = (180 if g > 0 else 0) - start; P = lambda r, a: (cx + r * math.cos(math.radians(a)), cz + r * math.sin(math.radians(a))); self.P = P; self.at = P(m, start); f = lambda p: put(p, self.rot, self.at); self.E = [(f(a), f(b)) for a, b in treads(self.k)[0]]
        self.foot, self.head = P(m, start), P(m, start + self.span); t = lambda a: (-g * math.sin(math.radians(a)), g * math.cos(math.radians(a))); self.fd, self.hd = t(start), t(start + self.span); b = inner + w
        low = max(0, int((H - th - HEAD) / self.h + 1e-6)); a0 = max(0.0, low * abs(step) - math.degrees(.36 / m)); a1 = abs(self.span) - math.degrees(.1 / m); a0 = max(a0, a1 - 345); self.a0, self.a1 = start + g * a0, start + g * a1; q = max(3, int(math.ceil((a1 - a0) / 24))); arc = [self.a0 + (self.a1 - self.a0) * i / q for i in range(q + 1)]; o = min(b + .05, most or 99)
        self.arc = [P(o / math.cos(math.radians((a1 - a0) / q / 2)) if 0 < i < q and not most else o, a) for i, a in enumerate(arc)]; inn = [P(max(.02, inner - .04), a) for a in arc[::-1]] if inner > .3 else [P(.02, self.a0 + (self.a1 - self.a0) / 2)]; self.hole = self.arc + inn; self.inn = inn; self.legs = [(cx - b, cz - b, cx + b, cz + b)]; self.rails = []

    def zone(self, head=False): p = self.end(head); return (p[0] - .3, p[1] - .3, p[0] + .3, p[1] + .3)


def steps(H): return max(4, int(math.ceil(H / .218 - 1e-6)))


def grown(P, by):
    """a well a little wider all round: where two slabs lie on each other, the edges of their wells don't lie in one plane"""
    x, z = sum(p[0] for p in P) / len(P), sum(p[1] for p in P) / len(P); return [[p[0] + math.copysign(by, p[0] - x), p[1] + math.copysign(by, p[1] - z)] for p in P]


def newel(H, th, cx, cz, R, face, post=True, most=None):
    """round a post, the free part of the circle turned toward face"""
    n = steps(H); step = max(15.5, min(18.0, 285.0 / n)); return Spiral(H, th, cx, cz, .1, R - .1, face + ((360 - n * step) / 2.0 if n * step < 340 else 40), step, post, most)


class Ways:
    def __init__(self, K, Y, rooms, th=.22, keep=(), door=None, look='boards', kinds=None, nodes=None, top=None, open_=(), wins=(), on_top=False, loose=None, fixed=None):
        """keep [(floor or None for all, (x0, z0, x1, z1))]: what a stair keeps off. door: where one comes in, on floor 0. top: how the last flight, to a roof, is built ('ladder', or None as the others)
        open_ {floor: [outline]}: openings a floor has anyway, a gallery's. fixed {floor it starts from: a placed Flight}: where the form itself knows"""
        self.K, self.Y, self.rooms, self.th, self.keep, self.look, self.top = K, Y, rooms, th, list(keep), look, top; self.open = dict(open_); self.kinds = kinds or K.g('structure', 'stair'); self.kinds = [self.kinds] if isinstance(self.kinds, str) else self.kinds; self.W = []; self.wins = wins; self._door = door
        self.nodes = nodes or [K.level(i, y) if not (on_top and i == len(Y) - 1) else 'roof' for i, y in enumerate(Y)]
        if on_top: K.storeys[str(len(Y) - 1)] = {'floor_m': round(float(Y[-1]), 4), 'node': 'roof'}
        if isinstance(rooms, Round): self._round(rooms); return
        at = door
        for i in range(len(Y) - 1):
            f = (fixed or {}).get(i) or self._find(i, at) or (Flight('ladder', Y[i + 1] - Y[i] + .012, STEEP, th).placed(*loose[i]) if loose and i in loose else None); self.W.append(f)
            if f is None: K.notes.append('stairs: no room for a way up to storey %d' % (i + 1)); at = None
            else: at = f.end(True)

    # ------------------------------------------------------------ towers
    def _round(self, R):
        a = None; Y = self.Y
        for i in range(len(Y) - 1):
            H = Y[i + 1] - Y[i] + .012
            if self.top and i == len(Y) - 2 and self.top == 'ladder': f = Flight('ladder', H, STEEP, self.th); t = math.radians((a if a is not None else R.door + 60) + 60); q = R.r * .3; rot = 0; f = f.placed(rot, (R.x, R.z + f.run / 2)); self.W.append(f); continue
            if R.spins and (R.how == 'newel' or R.spins[0][1]): f = Spiral(H, self.th, R.x, R.z, .1, R.r - .08, *R.spins[min(i, len(R.spins) - 1)], True)
            elif R.how == 'newel': big = R.r > 1.75; r = min(1.15, R.r) if big else R.r + .02; d = math.radians(R.face); e = R.r - r if big else 0.0; f = newel(H, self.th, R.x - math.cos(d) * e, R.z - math.sin(d) * e, r, R.face, most=None if big else R.r + .03)
            else:
                w = min(1.05, R.r * .5); m = R.r - w / 2; n = max(4, int(math.ceil(H / .218 - 1e-6))); step = math.degrees(.275 / m); a = R.spins[min(i, len(R.spins) - 1)][0] if R.spins else R.door + math.degrees(1.15 / R.r) if a is None else a; f = Spiral(H, self.th, R.x, R.z, R.r + .03 - w, w, a % 360, step, False); a = a + f.span + math.degrees(R.gap / m)
            self.W.append(f)

    # ------------------------------------------------------------ rooms with corners
    def _find(self, i, at):
        A, B = self.rooms[min(i, len(self.rooms) - 1)], self.rooms[min(i + 1, len(self.rooms) - 1)]; H = self.Y[i + 1] - self.Y[i] + .012; keep = lambda j: [r for s, r in self.keep if s is None or s == j]; under, over = keep(i), keep(i + 1); prev = self.W[-1] if self.W else None; pit = [box(prev.hole)] if prev else []; pit += [box(q) for q in self.open.get(i, ())]; gone = [box(q) for q in self.open.get(i + 1, ())]
        kinds = list(self.kinds or ('straight', 'quarter', 'half', 'spiral')); last = self.top == 'ladder' and i == len(self.Y) - 2
        if last: kinds = ['ladder']
        C = (max(A[0], B[0]), max(A[1], B[1]), min(A[2], B[2]), min(A[3], B[3])); area = (A[2] - A[0]) * (A[3] - A[1]); G = self.grid(i, A, under, prev); near = self.reach(G, at) if at else None; found = []
        def tries(kind, tier, t, steep=False):
            for turn in ((1, -1) if kind in ('quarter', 'half') else (1,)):
                for first in ((.3, .5, .7) if kind == 'quarter' else (.5,)):
                    try: f = Flight(kind, H, tier, self.th, turn, first, steep)
                    except Exception: continue
                    for rot in (0, 90, 180, 270):
                        q = f.placed(rot, (0.0, 0.0)); L = q.legs; b = (min(l[0] for l in L), min(l[1] for l in L), max(l[2] for l in L), max(l[3] for l in L)); z0, z1 = q.zone(), q.zone(True); e = (min(b[0], z0[0], z1[0]), min(b[1], z0[1], z1[1]), max(b[2], z0[2], z1[2]), max(b[3], z0[3], z1[3])); g = .03
                        X = {round(v, 3) for v in (C[0] + g - b[0], C[2] - g - b[2], C[0] + g - e[0], C[2] - g - e[2])}; Z = {round(v, 3) for v in (C[1] + g - b[1], C[3] - g - b[3], C[1] + g - e[1], C[3] - g - e[3])}
                        if self.W and self.W[-1] and self.W[-1].rot == rot: X.add(round(self.W[-1].at[0], 3)); Z.add(round(self.W[-1].at[1], 3))
                        for x in sorted(X):
                            for z in sorted(Z): self.consider(found, f.placed(rot, (x, z)), i, t, kinds, A, B, C, under, over, pit, gone, prev, area, at)
        for k in kinds:
            if k == 'spiral':
                R = 1.1
                for sx in (-1, 1):
                    for sz in (-1, 1): cx, cz = (C[0] + R + .02 if sx < 0 else C[2] - R - .02), (C[1] + R + .02 if sz < 0 else C[3] - R - .02); self.consider(found, newel(H, self.th, cx, cz, R, math.degrees(math.atan2(-sz, -sx))), i, 1.5, kinds, A, B, C, under, over, pit, gone, prev, area, at)
            elif k == 'ladder': tries('ladder', STEEP, 0)
            else: [tries(k, q, t) for t, q in enumerate(TIERS)]
        f = self.first(found, i, near, B, over, gone, last)
        if f or last:
            if not f: found.clear(); tries('ladder', STEEP, 0, True); f = self.first(found, i, near, B, over, gone, True)
            return f or self.tight(i, A, B, C)
        for ks in (('straight', 'quarter'), ('ladder',)):
            found.clear(); [tries(k, STEEP, 0, True) for k in ks]; f = self.first(found, i, near, B, over, gone, True)
            if f: return f
        return self.tight(i, A, B, C)

    def consider(self, found, f, i, t, kinds, A, B, C, under, over, pit, gone, prev, area, at):
        z0, z1 = f.zone(), f.zone(True); hole = box(f.hole); stacked = prev is not None and prev.kind == f.kind and prev.rot == f.rot and prev.turn == f.turn and abs((f.at[0] - prev.at[0]) * f.fd[0] + (f.at[1] - prev.at[1]) * f.fd[1]) < .06 and math.dist(prev.at, f.at) < .5 and f.H - f.th - .2 > HEAD
        if not all(within(l, C, .03) for l in f.legs) or not within(z0, A, .03) or not within(z1, B, .03) or not within(hole, B, .1): return
        if any(meet(l, r) for l in f.legs + [z0] for r in under) or any(meet(l, r) for l in [hole, z1] for r in over): return
        if any(meet(z0, r) for r in pit) or not stacked and any(meet(l, r) for l in f.legs for r in pit): return
        if any(meet(z1, r) for r in gone) or any(meet(hole, r) for r in gone): return
        mid = ((min(l[0] for l in f.legs) + max(l[2] for l in f.legs)) / 2, (min(l[1] for l in f.legs) + max(l[3] for l in f.legs)) / 2); used = sum((l[2] - l[0]) * (l[3] - l[1]) for l in f.legs + [z0]) / area
        cost = {'straight': 0, 'quarter': .25, 'half': .3, 'spiral': .5}.get(f.kind, 0) + kinds.index(f.kind) * .9 * bool(self.kinds) if f.kind in kinds else 3.0
        cost += .55 * t + 4 * used + .8 * (mid[1] - A[1]) / max(.1, A[3] - A[1]) + (.6 * math.dist(prev.head, f.foot) / math.hypot(A[2] - A[0], A[3] - A[1]) if prev else 0) + .15 * sum(any(meet(l, w) for l in f.legs) for s, w in self.wins if s == i); found.append((round(cost, 6), len(found), f))

    def tight(self, i, A, B, C):
        """nothing else fits: a ladder in the corner that is freest, with half a step before it"""
        f = Flight('ladder', self.Y[i + 1] - self.Y[i] + .012, STEEP, self.th, steep=True); L = f.run + .14; best = None; block = [box(self.W[-1].hole)] if self.W and self.W[-1] else []; block += [r for s, r in self.keep if s in (None, i, i + 1)] + [box(q) for j in (i, i + 1) for q in self.open.get(j, ())]
        for rot in (0, 90, 180, 270):
            q = f.placed(rot, (0.0, 0.0)); b = box([p for l in q.legs for p in ((l[0], l[1]), (l[2], l[3]))] + q.hole)
            for x in (C[0] + .04 - b[0], (C[0] + C[2] - b[0] - b[2]) / 2, C[2] - .04 - b[2]):
                for z in (C[1] + .04 - b[1], (C[1] + C[3] - b[1] - b[3]) / 2, C[3] - .04 - b[3]):
                    g = f.placed(rot, (x, z)); m = box([p for l in g.legs for p in ((l[0], l[1]), (l[2], l[3]))] + g.hole); e, h = g.end(), g.end(True); bad = 5 * (not within(m, C)) + sum(meet(m, r) for r in block) + .5 * (not within((e[0], e[1], e[0], e[1]), A)) + .5 * (not within((h[0], h[1], h[0], h[1]), B)); best = min(best or (99, 0), (round(bad, 3), len(self.K.pieces) * 0 + rot + round(x, 3) / 1e3 + round(z, 3) / 1e5, g), key=lambda t: t[:2])
        return best[2] if best[0] < 1.4 else None

    def grid(self, i, room, solids, prev):
        g = .16; nx, nz = int((room[2] - room[0]) / g), int((room[3] - room[1]) / g); X = [room[0] + (room[2] - room[0]) * (a + .5) / max(1, nx) for a in range(nx)]; Z = [room[1] + (room[3] - room[1]) * (a + .5) / max(1, nz) for a in range(nz)]; free = set(); Q = [[(r[0], r[1]), (r[2], r[1]), (r[2], r[3]), (r[0], r[3])] for r in solids if max(r[2] - r[0], r[3] - r[1]) < .8] + [list(q) for q in self.open.get(i, ())]
        if prev: Q += [prev.hole] if len(prev.hole) == 4 else [[a, b, c] for a, b, c in ((prev.hole[0], prev.hole[k], prev.hole[k + 1]) for k in range(1, len(prev.hole) - 1))] if prev.kind == 'spiral' else [[(l[0], l[1]), (l[2], l[1]), (l[2], l[3]), (l[0], l[3])] for l in prev.legs]
        for a, x in enumerate(X):
            for b, z in enumerate(Z):
                if x - room[0] >= BODY - .05 and room[2] - x >= BODY - .05 and z - room[1] >= BODY - .05 and room[3] - z >= BODY - .05 and all(off((x, z), q) >= BODY - .04 for q in Q): free.add((a, b))
        return X, Z, free

    def reach(self, G, at, more=()):
        """the cells one can get to from a point"""
        X, Z, free = G; ok = lambda c: c in free and all(off((X[c[0]], Z[c[1]]), q) >= BODY - .04 for q in more); s = [c for c in sorted(free, key=lambda c: (X[c[0]] - at[0]) ** 2 + (Z[c[1]] - at[1]) ** 2)[:12] if math.dist((X[c[0]], Z[c[1]]), at) < .75 and ok(c)][:1]; seen = set(s)
        while s:
            a, b = s.pop()
            for c in ((a + 1, b), (a - 1, b), (a, b + 1), (a, b - 1)):
                if c not in seen and ok(c): seen.add(c); s.append(c)
        return seen

    def first(self, found, i, near, B, over, gone, loose=False):
        """the cheapest one can walk to, from which one gets further"""
        n = 0; up = {}
        for _, _, f in sorted(found, key=lambda x: x[:2]):
            n += 1
            if n > 60: break
            A = self.rooms[min(i, len(self.rooms) - 1)]; prev = self.W[-1] if self.W else None; G = self._G = getattr(self, '_G', None) if getattr(self, '_Gi', None) == i else self.grid(i, A, [r for s, r in self.keep if s is None or s == i], prev); self._Gi = i; e = f.end(); at = self.W[-1].end(True) if self.W else self._door
            if at and i < 99:
                R = self.reach(G, at, f.solid()); X, Z, _ = G
                if not any(math.dist((X[a], Z[b]), e) < .3 for a, b in R): continue
            G2 = self.grid(i + 1, B, over, f); R = self.reach(G2, f.end(True)); whole = len(G2[2])
            if len(R) < max(6 if loose else 18, .3 * whole): continue
            return f
        return None

    # ------------------------------------------------------------ into the building
    def well(self, i): f = self.W[i - 1] if 0 < i <= len(self.W) else None; return ([[list(p) for p in f.hole]] if f else []) + [[list(p) for p in q] for q in self.open.get(i, ())] or None

    def build(self, i, low=None, up=None, rail=True):
        """rail 'hand': no rail round the well, the form draws the edge itself"""
        f = self.W[i] if i < len(self.W) else None
        if f is None: return None
        K = self.K; y0, y1 = self.Y[i], self.Y[i + 1]; a, b = self.nodes[i], self.nodes[i + 1]; on = [x for x in (low, up) if x]; s = self.look == 'stone' and (i == 0 or f.kind == 'spiral'); look = dict(look='paving', riser=('wall',), side=('wall',)) if s else dict(look='boards')
        if f.kind == 'ladder': id = self._ladder(f, y0, y1, a, on)
        else:
            id = K.add('stairs', 'stairs', look.pop('look'), **dict(f.k, below='solid' if s and i == 0 and f.kind != 'spiral' else 'slope', slab_m=.2 if s else .1 if f.steep else .16), at=[f.at[0], y0, f.at[1]], rot_deg=[0, f.rot, 0], node=a, rests_on=on or None, **look)
            if f.kind != 'spiral' and f.props and look.get('look') != 'x' and not (s and i == 0): K.add('landing_posts', 'post', 'timber', 'post', points=[[p[0], y0 - .01, p[1]] for p in f.props], size_m=.14, height_m=f.mid - (.1 if f.steep else .14), node=a, rests_on=[low] if low else None, role='post'); bring(K, id, K.last('landing_posts'))
            if f.kind == 'spiral' and f.post: K.add('newel', 'post', 'wall' if s else 'timber', None if s else 'post', at=[f.c[0], y0 - .02, f.c[1]], size_m=.24, sides=6, height_m=f.H + (.95 if rail else .02), node=a, rests_on=[low] if low else None, role='post')
            if f.kind == 'spiral': K.because['overhang:' + id] = {'why': 'its steps are let into the newel post they wind round' if f.post else 'every step is let into the wall it winds along', 'maybe': True}
            if f.kind == 'spiral' and s: K.because['column:newel*'] = {'why': 'every step is bedded in it and in the wall: it cannot bend out', 'maybe': True}
            if rail: self._hand(f, y0, a, id, self.rooms[min(i, len(self.rooms) - 1)] if not isinstance(self.rooms, Round) else None)
        if rail is True and up: self._round_well(f, y1, b, up, self.rooms[min(i + 1, len(self.rooms) - 1)] if not isinstance(self.rooms, Round) else None)
        n = getattr(self, 'ids', None) or range(99); K.way(f.kind, n[i], n[i + 1], [f.foot[0], y0, f.foot[1]], turn_of(f.fd), [f.head[0], y1, f.head[1]], turn_of(f.hd), f.w if f.kind != 'ladder' else .54, f.climb, id, [list(p) for p in f.hole], a); return id

    def _ladder(self, f, y0, y1, node, on):
        K = self.K; d = f.fd; q = (-d[1], d[0]); H = y1 - y0; k = (H + .85) / H; L = f.run; p = lambda s, t: [f.foot[0] + q[0] * s + d[0] * L * t, y0 + H * t, f.foot[1] + q[1] * s + d[1] * L * t]
        id = K.add('ladder', 'beam', 'timber', 'rail', **{'from': p(-.24, .0), 'to': p(-.24, k)}, size_m=[.075, .09], count=2, step_m=[q[0] * .48, 0, q[1] * .48], node=node, rests_on=on or None, role='trim')
        n = max(3, int(H / .33)); K.add('rungs', 'beam', 'timber', 'rail', **{'from': p(-.24, .33 / H), 'to': p(.24, .33 / H)}, size_m=[.06, .06], count=n, step_m=[d[0] * L * .33 / H, .33, d[1] * L * .33 / H], node=node, rests_on=[id], role='trim', caps='none'); return id

    def _hand(self, f, y0, node, on, room):
        """a rail on the open sides of a flight"""
        P = []; R = []
        for a, b, i, j in f.rails:
            m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            if room and min(m[0] - room[0], m[1] - room[1], room[2] - m[0], room[3] - m[1]) < .3 or j - i < 2: continue
            c = ((f.legs[0][0] + f.legs[0][2]) / 2, (f.legs[0][1] + f.legs[0][3]) / 2); L = math.dist(a, b); u = ((b[0] - a[0]) / L, (b[1] - a[1]) / L); q = (-u[1], u[0]); near = min(f.E, key=lambda e: math.dist(((e[0][0] + e[1][0]) / 2, (e[0][1] + e[1][1]) / 2), m)); e = ((near[0][0] + near[1][0]) / 2, (near[0][1] + near[1][1]) / 2); s = 1 if (e[0] - m[0]) * q[0] + (e[1] - m[1]) * q[1] > 0 else -1
            at = lambda t, h: [a[0] + (b[0] - a[0]) * t + q[0] * s * .06, y0 + h, a[1] + (b[1] - a[1]) * t + q[1] * s * .06]; n = j - i; t0, t1 = .5 / n, 1 - .5 / n; h = lambda t: f.h * (i + 1 + (n - 1) * (t - t0) / max(1e-6, t1 - t0))
            P += [at(t, h(t) - .02) for t in (t0, t1)]; R.append((at(t0, h(t0) + .86), at(t1, h(t1) + .86)))
        if not P: return
        p = self.K.add('hand_posts', 'post', 'timber', 'post', points=P, size_m=.1, height_m=.86, node=node, rests_on=[on], role='trim')
        for a, b in R: self.K.add('hand', 'beam', 'timber', 'rail', **{'from': a, 'to': b}, size_m=[.08, .1], node=node, rests_on=[p], role='trim')

    def _round_well(self, f, y, node, on, room):
        """a rail round the well, open where one arrives"""
        if f.kind == 'ladder':                                # the trapdoor, laid back beside its hatch
            if node == 'roof': d, q = f.hd, (-f.hd[1], f.hd[0]); b = box(f.hole); m = ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2); w, l = (b[2] - b[0], b[3] - b[1]) if abs(d[1]) > .5 else (b[3] - b[1], b[2] - b[0]); c = (m[0] + q[0] * (w + .08), m[1] + q[1] * (w + .08)); self.K.add('trapdoor', 'beam', 'boards', **{'from': [c[0] - d[0] * l / 2, y + .04, c[1] - d[1] * l / 2], 'to': [c[0] + d[0] * l / 2, y + .04, c[1] + d[1] * l / 2]}, size_m=[w, .07], node=node, rests_on=[on], role='trim')
            return
        if f.kind == 'spiral':
            q = max(2, int(abs(f.a1 - f.a0) / 40)); A = [f.a0 + (f.a1 - f.a0) * k / q for k in range(q + 1)]; e = math.degrees(.08 / (f.inner + f.w)) * f.turn; T = self.rooms if isinstance(self.rooms, Round) else None
            line = [f.P(f.inner + f.w - .08, A[0] - e), f.P(f.inner - .1, A[0] - e)] + [f.P(f.inner - .1, x) for x in A[1:]] if f.inner > .3 else [f.P(.16, A[0] - e * 2)] + [f.P(f.inner + f.w + .13, x - e * (i == 0)) for i, x in enumerate(A)]
            out = lambda m: min(m[0] - room[0], m[1] - room[1], room[2] - m[0], room[3] - m[1]) > .25 if room else math.dist(m, (T.x, T.z)) < T.r - .25 or f.inner > .3
            S = [(a, b) for a, b in zip(line, line[1:]) if out(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2))]
        else:
            S = []; e0, e1 = f.E[-1]; o = f.hole; area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(o, o[1:] + o[:1])); s = 1 if area > 0 else -1
            for a, b in zip(o, o[1:] + o[:1]):
                L = math.dist(a, b); u = ((b[0] - a[0]) / L, (b[1] - a[1]) / L); n = (u[1] * s * .07, -u[0] * s * .07); m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
                if room and min(m[0] - room[0], m[1] - room[1], room[2] - m[0], room[3] - m[1]) < .3 and L > .5: continue
                T = sorted((p[0] - a[0]) * u[0] + (p[1] - a[1]) * u[1] for p in (e0, e1)); apart = max(abs((p[0] - a[0]) * u[1] - (p[1] - a[1]) * u[0]) for p in (e0, e1)); parts = [(0.0, L)]
                if apart < .15 and T[1] > .05 and T[0] < L - .05: parts = [(0.0, T[0] - .02), (T[1] + .02, L)]
                for x, w in parts:
                    if w - x < .25: continue
                    x -= .07 * (x < 1e-6); w += .07 * (w > L - 1e-6); S.append(((a[0] + u[0] * x + n[0], a[1] + u[1] * x + n[1]), (a[0] + u[0] * w + n[0], a[1] + u[1] * w + n[1])))
        fence(self.K, S, y, node, on)


def bring(K, id, before):
    """what a flight stands on goes before it in the list"""
    P = K.pieces; i = next(k for k, p in enumerate(P) if p['id'] == id); j = next(k for k, p in enumerate(P) if p['id'] == before); P.insert(i, P.pop(j)); p = P[i + 1]; p['rests_on'] = (p.get('rests_on') or []) + [before]


def fence(K, S, y, node, on, look=('timber', 'rail'), h=.92, low=True, name='well'):
    """rails on posts along the runs [((x, z), (x, z))], two bars high"""
    if not S: return None
    P = []
    for a, b in S:
        L = math.dist(a, b); n = max(1, int(math.ceil(L / 1.9 - 1e-6)))
        for i in range(n + 1):
            p = (a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n)
            if all(math.dist(p, q) > .13 for q in P): P.append(p)
    posts = K.add(name + '_posts', 'post', look[0], 'post' if look[0] == 'timber' else look[1], points=[[p[0], y, p[1]] for p in P], size_m=.11, height_m=h, node=node, rests_on=[on], role='trim')
    for a, b in S:
        for q in (h - .07, h * .48) if low else (h - .07,): K.add(name + '_rail', 'beam', look[0], look[1], **{'from': [a[0], y + q, a[1]], 'to': [b[0], y + q, b[1]]}, size_m=[.08, .08], node=node, rests_on=[posts], role='trim', caps='none')
    return posts


def joists(K, x0, x1, z0, z1, y, m, node, on, wells=(), size=(.16, .2), over=.24):
    """a row of m joists from z0 to z1 between x0 and x1, y their middle; those that would cross a well stop at a trimmer beside it. m 0: only the two along each well"""
    X = [x0 + (x1 - x0) / (m - 1.0) * i for i in range(m)] if m else []; H = [box(w) for w in wells or ()]; rows = {}
    for h in H:                                               # one on each side of the well: the flight above lies on it, or the trimmers do
        for x in (h[0] - .1, h[2] + .1):
            if x0 + .1 < x < x1 - .1: X = sorted([v for v in X if abs(v - x) > .3 or v in (x0, x1)] + [x])
        for e, x in ((x0, h[0] - .1), (x1, h[2] + .1)):       # a well in the corner: the outermost lies on the side wall, whole, not cut by the well
            if over and e in X and h[0] - .02 < e < h[2] + .02 and abs(x - e) < .13: X = sorted([v for v in X if v != e] + [x])
    for x in X:
        c = [(max(z0, h[1]), min(z1, h[3])) for h in H if h[0] - .02 < x < h[2] + .02]; at = z0; parts = []
        for a, b in sorted(c): parts.append((at, a - .03)); at = b + .03
        parts.append((at, z1))
        for a, b in parts:                                    # what is left between a wall and a well beside it holds nothing up
            if b - a > (.3 if (a, b) == (z0, z1) else 4 * over): rows.setdefault((round(a, 3), round(b, 3)), []).append(x)
    ids = []; stops = []
    for h in H:
        L = max([x for x in X if x <= h[0] - .02], default=x0 - .1); R = min([x for x in X if x >= h[2] + .02], default=x1 + .1)
        for z in (h[1] - .1, h[3] + .1):
            if z0 + over + .3 < z < z1 - over - .3: stops.append((L, R, z))
        if over:                                              # the wall above stands on the jutting edge: where no joist reaches it, a beam from joist to joist does
            for gap, z in ((h[1] - .03 - z0, z0 + size[0] / 2 + .02), (z1 - h[3] - .03, z1 - size[0] / 2 - .02)):
                if gap <= 4 * over: stops.append((L, R, z))
    for (a, b), xs in sorted(rows.items(), key=lambda r: -(r[0][1] - r[0][0])):
        runs = []
        for x in xs:
            if runs and (len(runs[-1]) == 1 or abs(x - 2 * runs[-1][-1] + runs[-1][-2]) < .01): runs[-1].append(x)
            else: runs.append([x])
        if len(runs) > 1 and len(runs[-1]) == 1: runs[-1].insert(0, runs[-2].pop())          # the outermost may hang over the side: never alone
        for r in runs: ids.append((K.add('joists', 'beam', 'timber', 'post', end_material=('timber', 'ends'), **{'from': [r[0], y, a], 'to': [r[0], y, b]}, size_m=list(size), **(dict(count=len(r), step_m=[r[1] - r[0], 0, 0]) if len(r) > 1 else {}), node=node, rests_on=list(on) + ['trimmer*'] * bool(stops)), a, b))
    names = [i for i, a, b in ids if (a, b) == (round(z0, 3), round(z1, 3))]; made = [K.add('trimmer', 'beam', 'timber', 'post', **{'from': [a, y - .02, z], 'to': [b, y - .02, z]}, size_m=[size[0], size[1] + .04], node=node, rests_on=names + list(on)) for a, b, z in stops]
    for i, a, b in ids:
        p = next(q for q in K.pieces if q['id'] == i); p['rests_on'] = [r for r in p['rests_on'] if r != 'trimmer*'] + (made if i not in names else [])
    if made:                                                  # full joists first, then what lies across them, then the cut ones
        cut = [p for p in K.pieces if p['id'] in [i for i, a, b in ids if i not in names]]; K.pieces[:] = [p for p in K.pieces if p not in cut] + cut
    return [i for i, _, _ in ids]

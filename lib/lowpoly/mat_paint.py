"""What the tiling pictures are painted with: a sheet that wraps, pieces with their own outline (stones, tiles, boards), marks (blades, leaves, straws), and the last coat.
Used by materials.py, mat_ground.py and mat_object.py; it holds no picture itself. Needs Pillow.

WHY. A wall that is filtered noise reads as noise. So the structure is placed first, piece by piece, as a mason or a thatcher would: every piece has an outline, a tone, a tilt and a tint
of its own. The surface follows (grain, pits, cracks), then the joint, and the colour last.
LIGHT. None of it comes from a side: a tile is turned and mirrored. A piece is lighter at its rim and dark in its joint all round; crisp() lifts what stands higher than its surroundings,
whichever way it faces.

TURNS. Ground is laid at any quarter turn, next to any of its variants. For that the zone along the border is the same after a quarter turn about the middle, and the same in every variant:
  .near        0 on the border .. 1 inside, for each pixel
  .noise()     noise that keeps this rule by itself
  .scatter()   marks: one that crosses the border is set down four times, turned, and comes from the shared random numbers; the rest from the variant's
  .pack()      round stones of many sizes, those near the border likewise
So marks do run over the border, and no line shows where they would have stopped. Without turns=True a sheet only wraps, and only its border is shared by the variants."""
import math, random
from itertools import accumulate

from lowpoly.scn_textures import TAU, _clip, _level, _mix, _ramp, _step, _tinted
from lowpoly.fx_textures import _noise as _raw


def luma(c): return .299 * c[0] + .587 * c[1] + .114 * c[2]


def smooth(w, h, F, r):
    """F with everything finer than r pixels gone; wraps"""
    r = max(1, int(round(r * .75)))
    def rows(F, w, h, r):
        r = min(r, w - 1); n = 1.0 / (2 * r + 1); out = []
        for y in range(h): a = F[y * w:y * w + w]; s = list(accumulate(a[w - r:] + a + a[:r], initial=0.0)); out.append([(q - p) * n for p, q in zip(s, s[2 * r + 1:])])
        return out
    for _ in range(2): F = [v for c in zip(*rows(F, w, h, r)) for v in c]; F = [v for c in zip(*rows(F, h, w, r)) for v in c]
    return F


class Sheet:
    """a picture in the making: w x h pixels, m of them a metre. variant: another inside to the same border (None: the picture stands alone)"""

    def __init__(self, w, h, R, turns=False, variant=None, zone=.12):
        if turns and w != h: raise ValueError('a picture that is turned is square')
        self.w, self.h, self.n, self.turns = w, h, w * h, turns; self.ring = turns or variant is not None; s = R.getrandbits(48); self.Rs = random.Random('%d/border' % s); self.R = random.Random('%d/%d' % (s, int(variant or 0)))
        z = max(2.0, zone * min(w, h)); self.near = [_step(.5, z, min(x, y, w - 1 - x, h - 1 - y) + .5) for y in range(h) for x in range(w)] if self.ring else [1.0] * self.n

    # -------------------------------------------------------------- fields: a number a pixel
    def turned(self, F):
        """a quarter turn about the middle"""
        w = self.w; return [F[(w - 1 - x) * w + y] for y in range(w) for x in range(w)]

    def noise(self, cu, cv=None, octaves=3, gain=.55):
        """0..1 round .5, cu x cv lumps across"""
        w, h = self.w, self.h; cu = max(1, min(w, int(round(cu)))); cv = max(1, min(h, int(round(cv or cu * h / float(w))))); f = _raw(self.R, w, h, cu, cv, octaves, gain, (True, True))
        if not self.ring: return f
        s = _raw(self.Rs, w, h, cu, cv, octaves, gain, (True, True))
        if self.turns: a = self.turned(s); b = self.turned(a); s = [.5 + (p + q + r + t - 2) * .5 for p, q, r, t in zip(s, a, b, self.turned(b))]
        if self.turns and cu < w / 5.0:                                                   # where four corners meet a turn leaves everything in place, so a blot there would come back at every one: calm
            r = min(w / 5.0, 1.7 * w / cu)
            for y in range(h):
                for x in range(w):
                    d = math.hypot(min(x, w - 1 - x) + .5, min(y, h - 1 - y) + .5)
                    if d < r: k = y * w + x; s[k] = .5 + (s[k] - .5) * _step(.25, 1, d / r)
        return [_clip(.5 + ((p - .5) * (1 - k) + (q - .5) * k) / math.sqrt(k * k + (1 - k) ** 2)) for p, q, k in zip(s, f, self.near)]

    def grit(self, k=1.0): return self.noise(self.w / 1.15, self.h / 1.15, 1)

    def smooth(self, F, r): return smooth(self.w, self.h, F, r)

    def crisp(self, F, r=2, k=.8):
        """what stands above its surroundings lighter, what lies below them darker: light from everywhere"""
        return [a + k * (a - b) for a, b in zip(F, self.smooth(F, r))]

    def cracks(self, n, long, wide=.8, kink=.55, fork=.3):
        """n cracks as they run: straight for a bit, a kink, a branch, thinner to the end; 0..1. long: pixels. Placed as marks, so they may cross the border"""
        from PIL import Image, ImageDraw
        k = 3; im = Image.new('L', (self.w * k, self.h * k), 0); d = ImageDraw.Draw(im)
        def make(R):
            L = []
            def run(x, y, a, l, q):
                P = [(x, y)]; steps = max(2, int(l / 4.5))
                for i in range(steps):
                    a += R.gauss(0, kink) * (1 if R.random() < .5 else .3); x += math.cos(a) * l / steps; y += math.sin(a) * l / steps; P.append((x, y))
                    if q and R.random() < fork * 2.0 / steps: run(x, y, a + R.choice((-1, 1)) * R.uniform(.5, 1.1), l * R.uniform(.25, .5), 0)
                L.append(P)
            l = long * R.uniform(.5, 1.2); run(0, 0, R.uniform(0, TAU), l, 1)
            def draw(art, at):
                for P in L:
                    Q = [at(*p) for p in P]; m = len(Q) - 1
                    for i in range(m): t = 1 - .75 * i / m; d.line([(x * k, y * k) for x, y in Q[i:i + 2]], fill=int(255 * min(1, .35 + t)), width=max(1, int(wide * k * t + .7)))
            return l * 1.3, R.random() * self.w, R.random() * self.h, draw
        self.scatter(None, n, make); return [v / 255.0 for v in im.resize((self.w, self.h), Image.BOX).tobytes()]

    # -------------------------------------------------------------- pieces with an outline
    def pieces(self, polys, wob=0.0, wave=9, over=False, again=False):
        """polys: [(corners in pixels, clockwise as seen, rounding)], convex; they may run over the border. Gives (deep, own, dx, dy) for each pixel: how many pixels inside its piece (below 0: in the
        joint), which piece (-1 none), and where from its middle. wob: how far, in pixels, the outline wanders from a straight cut; wave: over how many. over: a later piece lies on the earlier ones; again: wandering as the last time"""
        w, h = self.w, self.h; D, I, X, Y = [-99.0] * self.n, [-1] * self.n, [0.0] * self.n, [0.0] * self.n
        if wob and not again: a, b = self.noise(w / wave, h / wave, 2), self.noise(w / wave, h / wave, 2); self._wob = [(p - .5) * 2.6 * wob * min(1, 3 * k) for p, k in zip(a, self.near)], [(p - .5) * 2.6 * wob * min(1, 3 * k) for p, k in zip(b, self.near)]
        A, B = self._wob if wob else (None, None)
        for i, (P, rnd) in enumerate(polys):
            E = []; m = len(P); cx, cy = sum(p[0] for p in P) / m, sum(p[1] for p in P) / m
            for (x0, y0), (x1, y1) in zip(P, P[1:] + P[:1]):
                l = math.hypot(x1 - x0, y1 - y0)
                if l > 1e-6: nx, ny = (y0 - y1) / l, (x1 - x0) / l; E.append((nx, ny, nx * x0 + ny * y0))
            g = 2 + wob * 1.5; rnd = max(.01, rnd)
            for y in range(int(math.floor(min(p[1] for p in P) - g)), int(math.ceil(max(p[1] for p in P) + g))):
                for x in range(int(math.floor(min(p[0] for p in P) - g)), int(math.ceil(max(p[0] for p in P) + g))):
                    j = y % h * w + x % w; px, py = x + .5, y + .5
                    if wob: px += A[j]; py += B[j]
                    lo, s = 1e9, 0.0
                    for nx, ny, c in E:
                        d = nx * px + ny * py - c
                        if d < lo: lo = d
                        if d < rnd: s += (rnd - d) ** 2
                    d = rnd - math.sqrt(s) if s else lo
                    if (over and d > 0) or d > D[j]: D[j], I[j], X[j], Y[j] = d, i, px - cx, py - cy
        return D, I, X, Y

    def pack(self, big, small, many=1.0, zone=None):
        """round places of many sizes that don't overlap much, big ones first: [(x, y, radius, turn, key)], in pixels. key: a number of its own (four turned copies share it)"""
        w, h = self.w, self.h; out = []; cell = 2.0 * big; gx, gy = max(1, int(w / cell)), max(1, int(h / cell)); G = {}; zone = zone if zone is not None else 2.4 * big
        def fits(x, y, r):
            i, j = int(x / w * gx), int(y / h * gy)
            for q in range(-1, 2):
                for p in range(-1, 2):
                    for a, b, s in G.get(((i + p) % gx, (j + q) % gy), ()):
                        dx, dy = abs(x - a), abs(y - b); dx, dy = min(dx, w - dx), min(dy, h - dy)
                        if dx * dx + dy * dy < ((r + s) * .92) ** 2: return False
            return True
        def put(x, y, r, t, k): out.append((x, y, r, t, k)); G.setdefault((int(x / w * gx), int(y / h * gy)), []).append((x, y, r))
        steps = 7; sizes = [big * (small / float(big)) ** (k / (steps - 1.0)) for k in range(steps)]
        for ring in ((True, False) if self.ring else (False,)):
            R = self.Rs if ring else self.R; part = 1 - max(0, 1 - 2 * zone / w) * max(0, 1 - 2 * zone / h) if self.ring else 1; part = part if ring else 1
            for r0 in sizes:
                for _ in range(int(many * part * 5.0 * w * h / (math.pi * r0 * r0) / (4 if ring and self.turns else 1) / steps * 2.2) + 1):
                    r = r0 * R.uniform(.9, 1.08); x, y = R.random() * w, R.random() * h; edge = min(x, y, w - x, h - y); k = R.random()
                    if self.ring and (edge < zone) != ring: continue
                    if ring and self.turns:
                        C = [(x, y), (h - y, x), (w - x, h - y), (y, w - x)]
                        if not all(fits(a % w, b % h, r) for a, b in C) or min(math.hypot((a - x + w / 2.0) % w - w / 2.0, (b - y + h / 2.0) % h - h / 2.0) for a, b in C[1:]) < 1.9 * r: continue
                        for t, (a, b) in enumerate(C): put(a % w, b % h, r, t, k)
                    elif fits(x, y, r): put(x, y, r, 0, k)
        return out

    def cells(self, P, wob=0.0, wave=9, flat=0.0, tall=1.0):
        """the ground shared out among the places of pack(): (deep, own, dx, dy) as pieces() gives. A bigger one gets more. tall: places drawn out down the picture by so much (never with turns)"""
        w, h = self.w, self.h; ht = h / tall; big = max(p[2] for p in P); gx, gy = max(1, int(w / (1.6 * big))), max(1, int(ht / (1.6 * big))); G = {}; rx, ry = min(gx // 2 + 1, 1 + int(2.6 * big * gx / w)), min(gy // 2 + 1, 1 + int(2.6 * big * gy / ht))
        for i, p in enumerate(P):
            for ox in (-w, 0, w):
                for oy in (-ht, 0, ht):
                    x, y = p[0] + ox, p[1] / tall + oy
                    if -3 * big < x < w + 3 * big and -3 * big < y < ht + 3 * big: G.setdefault((math.floor(x / w * gx), math.floor(y / ht * gy)), []).append((x, y, p[2] ** 2 * (1 - flat), i))
        a, b = (self.noise(w / wave, h / wave, 2), self.noise(w / wave, h / wave, 2)) if wob else (None, None); D, I, X, Y = [], [], [], []; near = {}
        for y in range(h):
            for x in range(w):
                j = y * w + x; px, py = x + .5, (y + .5) / tall; c = (int(px / w * gx), int(py / ht * gy)); L = near.get(c)
                if L is None: L = near[c] = [q for u in range(-rx, rx + 1) for v in range(-ry, ry + 1) for q in G.get((c[0] + u, c[1] + v), ())]
                if wob: k = 2.6 * wob * min(1, 3 * self.near[j]); px += (a[j] - .5) * k; py += (b[j] - .5) * k
                E = [((px - q[0]) ** 2 + (py - q[1]) ** 2 - q[2]) for q in L]; e = min(E); q = L[E.index(e)]; lo = 99.0
                for f, o in zip(E, L):
                    if o is not q and f - e < 60 * big:
                        d = (f - e) / (2 * math.hypot(o[0] - q[0], o[1] - q[1]) + 1e-6)
                        if d < lo: lo = d
                D.append(lo); I.append(q[3]); X.append(px - q[0]); Y.append((py - q[1]) * tall)
        return D, I, X, Y

    # -------------------------------------------------------------- marks
    def scatter(self, art, n, make):
        """sets down n marks. make(R) -> (reach, x, y, draw): draw(art, place) with place(dx, dy) -> a point of the picture, turned with the mark; reach: how far it goes from x, y"""
        w, h = self.w, self.h
        for ring in ((True, False) if self.ring else (False,)):
            R = self.Rs if ring else self.R
            for _ in range(int(n / 4.0 + .5) if ring and self.turns else int(n)):
                reach, x, y, draw = make(R); cross = min(x, y, w - x, h - y) < reach + 1
                if self.ring and cross != ring: continue
                for t in range(4 if ring and self.turns else 1):
                    c, s = ((1, 0), (0, 1), (-1, 0), (0, -1))[t]; a, b = ((x, y), (h - y, x), (w - x, h - y), (y, w - x))[t]
                    for ox in (-w, 0, w):
                        for oy in (-h, 0, h):
                            if -reach - 1 < a + ox < w + reach + 1 and -reach - 1 < b + oy < h + reach + 1: draw(art, lambda dx, dy, p=a + ox, q=b + oy, c=c, s=s: (p + dx * c - dy * s, q + dx * s + dy * c))


class Art:
    """marks drawn three times larger over a picture, and their height"""
    S = 3

    def __init__(self, sheet, px, H):
        from PIL import Image, ImageDraw
        self.sh = sheet; w, h = sheet.w, sheet.h; self.im = Image.new('RGB', (w, h)); self.im.putdata(px); self.im = self.im.resize((w * self.S, h * self.S), Image.NEAREST); self.d = ImageDraw.Draw(self.im)
        self.hi = Image.new('L', (w, h)); self.hi.putdata([int(255 * _clip(v)) for v in H]); self.hi = self.hi.resize((w * self.S, h * self.S), Image.NEAREST); self.e = ImageDraw.Draw(self.hi)

    def poly(self, P, col, high=.5): Q = [(x * self.S, y * self.S) for x, y in P]; self.d.polygon(Q, fill=tuple(col)); self.e.polygon(Q, fill=int(255 * _clip(high)))

    def line(self, P, wide, col, high=.5):
        Q = [(x * self.S, y * self.S) for x, y in P]; k = max(1, int(wide * self.S + .5)); self.d.line(Q, fill=tuple(col), width=k); self.e.line(Q, fill=int(255 * _clip(high)), width=k)

    def dot(self, p, r, col, high=.5, r2=None): S = self.S; q = (r2 or r) * S; r *= S; b = (p[0] * S - r, p[1] * S - q, p[0] * S + r, p[1] * S + q); self.d.ellipse(b, fill=tuple(col)); self.e.ellipse(b, fill=int(255 * _clip(high)))

    def done(self, sharp=70):
        """(pixels, heights). The edges are made crisp on a wrapped copy, so that the border isn't"""
        from PIL import Image, ImageFilter
        w, h = self.sh.w, self.sh.h; im = self.im.resize((w, h), Image.BOX); big = Image.new('RGB', (w + 16, h + 16)); [big.paste(im, (8 + a * w, 8 + b * h)) for a in (-1, 0, 1) for b in (-1, 0, 1)]
        return list(big.filter(ImageFilter.UnsharpMask(1.0, sharp, 0)).crop((8, 8, 8 + w, 8 + h)).getdata()), [v / 255.0 for v in self.hi.resize((w, h), Image.BOX).tobytes()]


# ------------------------------------------------------------------ colour
def ramp(*cols):
    """dark to light, as 256 colours"""
    f = _ramp(list(cols)); return [f(i / 255.0) for i in range(256)]


def tones(c, dark=None, light=None, deep=.62):
    """a material's own ramp: joint dark, shadow, itself, worn light"""
    d = dark or _mix(c, (18, 14, 10), .52); return ramp(_mix(d, (8, 6, 4), deep), d, c, light or _mix(c, (246, 238, 218), .38))


def shifted(L, tint, k): return [_tinted(c, tint, k) for c in L] if k > 0 else L


def coat(T, L, own=None, ramps=None):
    """tones to colours: one ramp L, or for each piece its own"""
    if ramps is None: return [L[0 if t <= 0 else 255 if t >= 1 else int(t * 255)] for t in T]
    return [(ramps[i] if i >= 0 else L)[0 if t <= 0 else 255 if t >= 1 else int(t * 255)] for t, i in zip(T, own)]


def lay(px, share, col):
    """a colour over the picture, share 0..1 a pixel; col one colour or a list"""
    return [p if k <= .004 else _mix(p, c, min(1.0, k)) for p, k, c in zip(px, share, col if isinstance(col, list) else [col] * len(px))]


def drift(S, px, warm, cool, k=.3, lumps=3):
    """nothing old is of one hue: a slow wander between a warm and a cool tint, the lightness kept, and stray pixels of either"""
    a, b, s = S.noise(lumps, None, 3, .7), S.noise(lumps + 1, None, 3, .7), S.grit(); out = []
    for p, u, v, z in zip(px, a, b, s): q = k * (_step(.42, .85, u) - _step(.42, .85, v)); q = k if z > .82 else -k if z < .18 else q; out.append(_tinted(p, warm if q > 0 else cool, abs(q)) if q else p)
    return out


def even(S, px, r, keep=.4):
    """what makes a repeat show is a slow light and dark: takes out all but `keep` of it, measured over r pixels; the zone at the border is left as it is"""
    Y = [luma(p) for p in px]; B = S.smooth(Y, r); m = sum(Y) / len(Y); out = []
    for p, b, k in zip(px, B, S.near): f = 1 + (m / max(1.0, b) - 1) * (1 - keep) * k; out.append(tuple(min(255, int(c * f + .5)) for c in p))
    return out


def image(w, h, px):
    from PIL import Image
    im = Image.new('RGB', (w, h)); im.putdata(px); return im


def grey(w, h, F):
    from PIL import Image
    return Image.frombytes('L', (w, h), bytes(int(255 * _clip(v) + .5) for v in F))


def masks(w, h, *F):
    """the tint picture: up to three lists of 0..1, or None"""
    from PIL import Image
    z = Image.new('L', (w, h), 0); C = [grey(w, h, f) if isinstance(f, list) else Image.new('L', (w, h), int(255 * f)) for f in F]; return Image.merge('RGB', (C + [z, z, z])[:3])


def box(x0, y0, x1, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def blade(place, a, L, W, bend=0.0):
    """a thin leaf as a polygon: from its foot at place(0, 0) toward angle a"""
    q = a + bend * .5; e = a + bend; m = (math.cos(a) * L * .5, math.sin(a) * L * .5); t = (m[0] + math.cos(q) * L * .5, m[1] + math.sin(q) * L * .5); n = (-math.sin(q) * W / 2, math.cos(q) * W / 2); f = (-math.sin(a) * W * .3, math.cos(a) * W * .3)
    return [place(-f[0], -f[1]), place(m[0] - n[0], m[1] - n[1]), place(*t), place(m[0] + n[0], m[1] + n[1]), place(*f)]


def ident(x, y): return x, y

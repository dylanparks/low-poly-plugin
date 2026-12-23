"""Ground that repeats: grass, earth, stones, sand, snow, a paved road, the rock of a cliff, and the pictures that lead from one ground to another. Interface: scn_registry.py, 2. Needs Pillow.

  256 px = 4 m. Every picture has its height beside it (white high): an engine blends two grounds by it, so that grass stays in the joints of the cobbles.
  with_height(name, ...) gives picture and height in one RGBA image, for engines that want it in the alpha channel.
VARIANTS  params {"variant": 0..3}, the same seed: another inside to the same border. Any variant joins any other at any quarter turn (mat_paint.py says how), so a field is laid with all four at random.
          rock_face stands upright: its variants join side by side and one above the other, but not turned.
DECOR     params {"decor": 0..1}: things you could point at (a flower, a stone, a twig), all clear of the border. They are what shows a repeat, so the plain pictures have none; use decor on one square in thirty.
PATHS     'path_edge' draws a tile of a path across a ground out of two of the pictures here, which keep their borders. Every side of the tile is all path or all ground:
            case 0: none (a worn patch), 1: the path ends, 2: a bend, 3: straight on, 4: the side of a wide path (three sides), 5: all path; variant 0 or 1. ground, path: numbers in GROUNDS
          The plain pictures beside it need the same drawing: "seed" of their material = ground_seed and path_seed here (0 unless you say otherwise).
          Sides that are path: CASES, at turn 0. wang(ground, path, seed) gives all twelve as {'2b': image}. Any tile whose sides agree joins, turned as you like."""
import math

from lowpoly.materials import STONE, _hues, _own, _moss, _sheet, tiling

GROUNDS = ('turf', 'turf_dry', 'rough_grass', 'forest_floor', 'soil', 'gravel', 'sand', 'snow', 'mud_wet', 'cobble')
CASES = {0: (), 1: ('left',), 2: ('left', 'bottom'), 3: ('left', 'right'), 4: ('left', 'right', 'bottom'), 5: ('left', 'right', 'top', 'bottom')}


def _ground(name, about, params, colours, cls='ground', **k): return tiling(name, about, dict({'variant': 0, 'decor': 0}, **params), colours, cls, **k)


def _end(M, S, pal, px, H, keep=.45, k=.2):
    """the last coat of every ground: a wander of hue, slow light and dark mostly taken out"""
    px = M.even(S, M.drift(S, px, pal['warm'], pal['cool'], k), S.w / 9.0, keep); return {'image': M.image(S.w, S.h, px), 'height': M.grey(S.w, S.h, H)}


def _strokes(M, S, A, n, ramps, tone, long, wide, bend=.35):
    """thin blades lying every way; n for 256 x 256"""
    w, h = S.w, S.h; q = w / 256.0
    def make(R):
        a, l, b, W = R.uniform(0, 6.283), R.uniform(*long) * q, R.gauss(0, bend), R.uniform(*wide) * q; t = R.uniform(*tone); c = R.choice(ramps)[int(255 * M._clip(t))]
        def draw(A, at):
            if W < 1.7 * q: A.line([at(0, 0), at(math.cos(a) * l * .5, math.sin(a) * l * .5), at(math.cos(a) * l * .5 + math.cos(a + b) * l * .5, math.sin(a) * l * .5 + math.sin(a + b) * l * .5)], W, c, t)
            else: A.poly(M.blade(at, a, l, W, b), c, t)
        return l, R.random() * w, R.random() * h, draw
    S.scatter(A, n, make)


def _bits(M, S, A, n, cols, long, wide, high=(.4, .9), shade=None, shape=None):
    """flat bits lying about: leaves, petals, chips, with a shadow all round"""
    w, h = S.w, S.h; q = w / 256.0
    def make(R):
        a, l, b = R.uniform(0, 6.283), R.uniform(*long) * q, R.uniform(*wide) * q; k = R.uniform(-.22, .22); c = M._mix(R.choice(cols), (255, 245, 220) if k > 0 else (0, 0, 0), abs(k)); hi = R.uniform(*high); P = [(-.5 * l, 0), (-.18 * l, -.5 * b), (.2 * l, -.42 * b), (.5 * l, 0), (.16 * l, .46 * b), (-.2 * l, .5 * b)]; P = [(x * (1 + R.uniform(-.2, .2)), y * (1 + R.uniform(-.25, .25))) for x, y in P]; co, si = math.cos(a), math.sin(a); dark = M._mix(c, (0, 0, 0), .42)
        def draw(A, at):
            Q = [(x * co - y * si, x * si + y * co) for x, y in P]
            if shade: A.poly([at(x * 1.22 + (.5 if x > 0 else -.5), y * 1.22 + (.5 if y > 0 else -.5)) for x, y in Q], shade, hi - .2)
            A.poly([at(*p) for p in Q], c, hi)
            if b > 3 * q: A.line([at(*Q[0]), at(*Q[3])], .7, dark, hi)
        return l, R.random() * w, R.random() * h, draw
    S.scatter(A, n, make)


def _inside(S, k=.16):
    """keeps decor off the border: R -> a place"""
    return lambda R: (S.w * R.uniform(k, 1 - k), S.h * R.uniform(k, 1 - k))


def _decor(M, S, A, much, what, pal, dark=(34, 32, 26)):
    """flowers, stones or twigs, a few, well inside"""
    if much <= 0: return
    R = S.R; at0 = _inside(S)
    for _ in range(int(round(2 + 7 * much))):
        x, y = at0(R)
        if what == 'flowers':
            col = M._mix((206, 196, 158), pal.get('petal', (154, 117, 150)), R.choice((0, 0, .8)))
            for _ in range(R.randrange(2, 6)):
                p, q = x + R.gauss(0, 6), y + R.gauss(0, 6); A.dot((p, q), 2.6, (40, 44, 26)); [A.dot((p + 1.25 * math.cos(k * 1.257), q + 1.25 * math.sin(k * 1.257)), .85, M._mix(col, (255, 255, 255), R.uniform(0, .25)), .9) for k in range(5)]; A.dot((p, q), .7, (178, 140, 60), .9)
        elif what == 'twigs':
            a, l = R.uniform(0, 6.3), R.uniform(10, 24); P = [(x + math.cos(a) * l * t - math.sin(a) * R.gauss(0, 1.2), y + math.sin(a) * l * t + math.cos(a) * R.gauss(0, 1.2)) for t in (0, .33, .66, 1)]; F = [P[1], (P[1][0] + math.cos(a + .7) * l * .35, P[1][1] + math.sin(a + .7) * l * .35)]
            for Q, z in ((P, 2.0), (F, 1.4)): A.line(Q, z + 1.6, (30, 24, 18), .5)
            for Q, z in ((P, 2.0), (F, 1.4)): A.line(Q, z, (104, 84, 62), .9); A.line(Q, z * .4, (142, 122, 94), .95)
        else:
            for _ in range(R.randrange(1, 4)):
                r = R.uniform(2.2, 6.5); p, q = x + R.gauss(0, 7), y + R.gauss(0, 7); o = [R.uniform(.8, 1.15) for _ in range(9)]; c = M._mix((126, 120, 106), (90, 88, 84), R.random())
                for k, col, z in ((1.28, dark, .4), (1.0, M._mix(c, (0, 0, 0), .30), .7), (.80, c, .9), (.45, M._mix(c, (240, 234, 214), .28), 1)): A.poly([(p + r * k * o[i] * math.cos(i * .698), q + r * k * .86 * o[i] * math.sin(i * .698)) for i in range(9)], col, z)


# ------------------------------------------------------------------ grass
def _grass(w, h, R, pal, a, fleck):
    M, S = _sheet(w, h, R, turns=True, variant=a['variant']); L = M.tones(pal['turf'], pal['turf_dark'], pal['turf_light'], .35); G, Y = M.shifted(L, pal['cool'], .5), M.shifted(L, pal['warm'], .55); f = S.noise(w / 9, None, 3, .7); H = [.46 + .30 * (p - .5) for p in f]; A = M.Art(S, M.coat(H, L), H); wear = a['worn']
    _strokes(M, S, A, 1500, (L, L, G), (.36, .58), (6, 12), (1.0, 1.6)); _strokes(M, S, A, 2300, (L, L, G, Y), (.50, .72), (6, 13), (.9, 1.4)); _strokes(M, S, A, 1000 * (1 - .5 * wear), (L, Y), (.62, .90), (5, 11), (.8, 1.1)); _strokes(M, S, A, 110, (M.tones(fleck),), (.62, .92), (2, 5), (1.0, 1.4))
    _decor(M, S, A, a['decor'], 'flowers', pal); px, H = A.done(35)
    if wear > 0: g = S.noise(w / 14, None, 4, .7); k = [.8 * M._step(1.02 - .5 * wear, 1.18 - .5 * wear, p + .3 * (.5 - q)) for p, q in zip(g, H)]; px = M.lay(px, k, M.coat([.4 + .6 * (z - .5) + .3 * (q - .5) for z, q in zip(S.grit(), g)], M.tones(pal['soil']))); H = [q * (1 - .6 * u) for q, u in zip(H, k)]
    return _end(M, S, pal, px, H)


@_ground('turf', 'short grass, a lawn seen from above; worn 0 to 1: earth shows through', {'worn': 0}, {'turf': '#868c4a', 'turf_dark': '#535930', 'turf_light': '#b2b26e', 'soil': '#6a5840', 'warm': '#8e8040', 'cool': '#5f7444', 'petal': '#9a7596'})
def _turf(w, h, R, pal, a): return _grass(w, h, R, pal, a, (166, 158, 92))


@_ground('turf_dry', 'the same grass in late summer, straw among it; worn 0 to 1', {'worn': .12}, {'turf': '#a1915a', 'turf_dark': '#6a5d3a', 'turf_light': '#beb07a', 'soil': '#7a6446', 'warm': '#9c7a44', 'cool': '#7e8452', 'petal': '#b59a6a'})
def _turf_dry(w, h, R, pal, a): return _grass(w, h, R, pal, a, (206, 194, 144))


@_ground('rough_grass', 'long grass in tufts, curled over one another, small leaves and dark gaps', {}, {'grass': '#787a4b', 'grass_dark': '#33371f', 'grass_light': '#a2a06e', 'leaf': '#5b6142', 'warm': '#86763e', 'cool': '#56693f', 'petal': '#9a7596'})
def _rough_grass(w, h, R, pal, a):
    M, S = _sheet(w, h, R, turns=True, variant=a['variant']); L = M.tones(pal['grass'], pal['grass_dark'], pal['grass_light'], .45); G, Y = M.shifted(L, pal['cool'], .55), M.shifted(L, pal['warm'], .55); f = S.noise(w / 12, None, 3, .7); H = [.36 + .22 * (p - .5) for p in f]; A = M.Art(S, M.coat(H, L), H); q = w / 256.0
    _strokes(M, S, A, 1500, (L, G, G), (.26, .54), (8, 18), (1.4, 2.4), .7)
    def tuft(R):                                                                          # blades from one foot, blown over one way, the outer ones lower
        n = R.randrange(8, 15); a0, b0 = R.uniform(0, 6.283), R.gauss(0, .8); B = sorted((R.uniform(.44, .80), a0 + R.gauss(0, .75), R.uniform(9, 20) * q, b0 + R.gauss(0, .35), R.uniform(1.5, 2.5) * q, R.choice((0, 0, 1, 2)), R.uniform(-3, 3), R.uniform(-3, 3)) for _ in range(n))
        def draw(A, at):
            for t, a1, l, b, W, r, ox, oy in B:
                r = (L, G, Y)[r]; f = lambda x, y, ox=ox, oy=oy: at(x + ox, y + oy); A.poly(M.blade(f, a1, l, W + 1.3, b), r[int(255 * t * .48)], t - .3); A.poly(M.blade(f, a1, l, W, b), r[int(255 * t)], t); e = a1 + b * .5
                A.line([f(math.cos(a1) * l * .12, math.sin(a1) * l * .12), f(math.cos(a1) * l * .5, math.sin(a1) * l * .5), f(math.cos(a1) * l * .5 + math.cos(e) * l * .25, math.sin(a1) * l * .5 + math.sin(e) * l * .25)], .75, r[int(255 * min(1, t + .17))], t)
        return 24 * q, R.random() * w, R.random() * h, draw
    S.scatter(A, 430, tuft); _bits(M, S, A, 90, [pal['leaf'], M._mix(pal['leaf'], pal['grass_light'], .4)], (4, 7), (2.4, 4), shade=pal['grass_dark']); _strokes(M, S, A, 170, (L, Y), (.70, .95), (6, 12), (.9, 1.3), .6); _decor(M, S, A, a['decor'], 'flowers', pal); px, H = A.done(40); return _end(M, S, pal, px, H, .4)


@_ground('forest_floor', 'fallen leaves, needles and bits of twig over dark earth', {'leaves': 1}, {'earth': '#625543', 'earth_dark': '#2e271e', 'earth_light': '#8d7d63', 'leaf': '#7e7848', 'leaf_alt': '#8a643f', 'straw': '#a8956a', 'warm': '#80583a', 'cool': '#5c6446'})
def _forest_floor(w, h, R, pal, a):
    M, S = _sheet(w, h, R, turns=True, variant=a['variant']); L = M.tones(pal['earth'], pal['earth_dark'], pal['earth_light']); f, g = S.noise(w / 8, None, 3, .7), S.noise(w / 2.6, None, 2); H = [.46 + .44 * (p - .5) + .36 * (q - .5) for p, q in zip(f, g)]; A = M.Art(S, M.coat(H, L), H); n = a['leaves']; dk = M._mix(pal['earth_dark'], pal['earth'], .35)
    _bits(M, S, A, 700 * n, [M._mix(pal[c], dk, .30) for c in ('leaf', 'leaf_alt', 'earth_light')], (3, 7), (2, 4), (.2, .5)); _strokes(M, S, A, 750, (M.tones(pal['straw'], dk), L), (.3, .7), (4, 10), (.7, 1.1), .3)
    _bits(M, S, A, 520 * n, [pal['leaf'], pal['leaf_alt'], pal['earth_light'], M._mix(pal['leaf_alt'], pal['straw'], .4)], (4, 8), (2.4, 4.6), (.5, .8), dk); _strokes(M, S, A, 420, (M.tones(pal['straw'], dk),), (.45, .85), (4, 11), (.7, 1.1), .3); _bits(M, S, A, 110 * n, [pal['straw'], M._mix(pal['leaf_alt'], pal['straw'], .6), M._mix(pal['leaf'], pal['straw'], .5)], (4, 7), (2.4, 4.2), (.8, 1), dk)
    _decor(M, S, A, a['decor'], 'twigs', pal); px, H = A.done(35); return _end(M, S, pal, px, H, .4)


# ------------------------------------------------------------------ earth and loose stones
def _stones(M, S, P, wob, base=.58, gap=1.1, lean=.12, dome=.16, tone=.14, low=.07):
    """places of pack() as rounded stones: (tones, own, per stone's row, how deep inside)"""
    import random
    G = S.cells(P, wob, 7, .1); K = []
    for x, y, r, t, k in P: q = random.Random(k); K.append((q.uniform(-tone, tone), q.uniform(0, 6.283) + t * math.pi / 2, lean * q.uniform(.2, 1), q.random(), q.random()))
    T = []; D = []
    for d, i, x, y in zip(*G):
        r = P[i][2]; d = min(d, r * 1.12 - math.hypot(x, y) + .9); D.append(d); t, an, l, _, _ = K[i]; e = M._step(gap - .8, gap + 1.3, d); T.append(low + (base - low + t + l * (x * math.cos(an) + y * math.sin(an)) / r + dome * min(1, max(0, d - gap) / (r * .7)) - dome * .5) * e)
    return T, G[1], K, D


@_ground('soil', 'trodden earth: crumbs, clods, a few small stones; damp 0 to 1: darker', {'stones': .35, 'damp': 0}, {'soil': '#7d6b51', 'soil_dark': '#3f3425', 'soil_light': '#a7967a', 'stone': '#8f8776', 'warm': '#866544', 'cool': '#6e6c56'})
def _soil(w, h, R, pal, a):
    M, S = _sheet(w, h, R, turns=True, variant=a['variant']); f, g, z = S.noise(w / 11, None, 4, .75), S.noise(w / 4, None, 2, .8), S.grit(); T = S.crisp([.60 + .40 * (p - .5) + .31 * (q - .5) + .15 * (r - .5) for p, q, r in zip(f, g, z)], 2, .45); L = M.tones(M._mix(pal['soil'], (20, 14, 8), .3 * a['damp']), pal['soil_dark'], pal['soil_light'], .5); A = M.Art(S, M.coat(T, L), T); dk = M._mix(pal['soil_dark'], pal['soil'], .55)
    _bits(M, S, A, 300, [L[125], L[150], L[108]], (2.4, 5.5), (2, 4.4), (.5, .8), dk); _bits(M, S, A, 330 * a['stones'], [pal['stone'], M._mix(pal['stone'], pal['soil_light'], .5)], (2.5, 6.5), (2.2, 5), (.7, 1), dk); _strokes(M, S, A, 60, (M.tones(pal['soil_light']),), (.5, .8), (4, 9), (.7, 1.0)); _decor(M, S, A, a['decor'], 'stones', pal); px, H = A.done(45); return _end(M, S, pal, px, H, .4)


@_ground('gravel', 'round pebbles of many sizes, 6 to 20 cm; sunk 0 to 1: how much earth lies over them', {'sunk': .3}, {'pebble': '#8f877a', 'pebble_dark': '#423d35', 'pebble_light': '#c0b7a6', 'soil': '#77664f', 'warm': '#94704e', 'cool': '#68747c'})
def _gravel(w, h, R, pal, a):
    M, S = _sheet(w, h, R, turns=True, variant=a['variant']); q = w / 256.0; P = S.pack(6.6 * q, 1.7 * q, 1.0, 20 * q); T, I, K, D = _stones(M, S, P, .5, .64, .5, .09, .16, .12, .22); f, g, z = S.noise(w / 9, None, 3, .7), S.noise(w / 3, None, 2), S.grit(); T = [t + .24 * (p - .5) + .14 * (r - .5) for t, p, r in zip(T, g, z)]; L = M.tones(pal['pebble'], pal['pebble_dark'], pal['pebble_light']); px = M.coat(T, L, I, _hues(K, L, pal['warm'], pal['cool'], .5))
    over = [max(M._step(1.1, -.4, d) * .75, .95 * M._step(1.12 - .75 * a['sunk'], 1.24 - .75 * a['sunk'], p + .34 * (.62 - t) + .15 * (y - .5) + .22 * (K[i][4] - .5))) for d, p, t, y, i in zip(D, f, T, z, I)]; px = M.lay(px, over, M.coat([.40 + .5 * (p - .5) + .55 * (y - .5) for p, y in zip(g, z)], M.tones(pal['soil']))); H = [t * (1 - .5 * o) for t, o in zip(T, over)]
    A = M.Art(S, px, H); _decor(M, S, A, a['decor'], 'stones', pal); px, H = A.done(20); return _end(M, S, pal, px, H, .4, .14)


@_ground('sand', 'fine sand: shallow dents; ripples 0 to 1: short wind ripples; grit 0 to 1: small stones and shells', {'ripples': .3, 'grit': .25}, {'sand': '#b89c76', 'sand_dark': '#8a7152', 'sand_light': '#d8c29c', 'warm': '#c08c5c', 'cool': '#a8a284'}, cls='smooth')
def _sand(w, h, R, pal, a):
    M, S = _sheet(w, h, R, turns=True, variant=a['variant']); f, d, z, b = S.noise(w / 14, None, 3, .6), S.noise(w / 7, None, 2, .5), S.grit(), S.noise(5, None, 3, .6); H = [.5 + .30 * (p - .5) + .22 * (q - .5) for p, q in zip(f, d)]; k = a['ripples']
    if k > 0:
        dx, dy = S.noise(4, None, 3, .5), S.noise(3, None, 2, .5)                        # wavy crests a hand apart, running one way inside and gone before the border, where the next tile may be turned
        for j in range(S.n): x, y = j % w, j // w; H[j] += .26 * k * S.near[j] * (1 - abs(math.sin(math.pi * (y / 10.0 + x / 128.0 + 1.6 * (dx[j] - .5) + 3.4 * (dy[j] - .5)))) ** .7 - .40) * M._step(.36, .60, b[j])
    T = S.crisp(H, 2, 1.3); T = [.55 + (t - .5) * .95 + .26 * (s - .5) for t, s in zip(T, z)]; L = M.ramp(M._mix(pal['sand_dark'], (40, 26, 14), .45), pal['sand_dark'], pal['sand'], pal['sand_light']); A = M.Art(S, M.coat(T, L), H)
    _bits(M, S, A, 260 * a['grit'], [pal['sand_light'], M._mix(pal['sand'], pal['sand_dark'], .6), M._mix(pal['sand_light'], (255, 255, 255), .3)], (1.8, 4), (1.6, 3), (.6, .9), L[70]); _decor(M, S, A, a['decor'], 'stones', pal, M._mix(pal['sand_dark'], (30, 22, 14), .25)); px, H = A.done(20); return _end(M, S, pal, px, H, .4, .12)


@_ground('snow', 'dry snow with the grain of the wind, soft hollows, a glint here and there; thin 0 to 1: the ground shows', {'thin': 0}, {'snow': '#e4e8eb', 'snow_dark': '#a9b8c6', 'snow_light': '#fbfcfa', 'soil': '#6a604e', 'warm': '#ece2d2', 'cool': '#cfdce8'}, cls='snow')
def _snow(w, h, R, pal, a):
    M, S = _sheet(w, h, R, turns=True, variant=a['variant']); f, g, z, s = S.noise(w / 26, None, 3, .55), S.noise(w / 6, None, 2, .6), S.grit(), S.noise(w / 1.3, None, 1); H = [.5 + .40 * (p - .5) + .26 * (q - .5) for p, q in zip(f, g)]; T = S.crisp(H, 4, .5); T = [.60 + .62 * (t - .5) + .20 * (y - .5) + (.30 if u > .93 else 0) for t, y, u in zip(T, z, s)]
    px = M.coat(T, M.ramp(M._mix(pal['snow_dark'], (60, 80, 110), .3), pal['snow_dark'], pal['snow'], pal['snow_light'])); v = a['thin']
    if v > 0: e = S.noise(w / 16, None, 4, .72); k = [M._step(1.05 - .62 * v, 1.13 - .62 * v, p + .22 * (.5 - t)) for p, t in zip(e, H)]; px = M.lay(px, k, M.coat([.42 + .7 * (y - .5) + .5 * (q - .5) for y, q in zip(z, g)], M.tones(pal['soil']))); H = [t * (1 - .7 * q) for t, q in zip(H, k)]
    A = M.Art(S, px, H); _decor(M, S, A, a['decor'], 'twigs', pal); px, H = A.done(10); return _end(M, S, pal, px, H, .4, .08)


@_ground('mud_wet', 'churned mud, water standing in the hollows; water 0 to 1', {'water': .4}, {'mud': '#69573f', 'mud_dark': '#2b2319', 'mud_light': '#8d7b5f', 'water': '#40403a', 'sheen': '#6f736c', 'warm': '#76542f', 'cool': '#58604e'})
def _mud_wet(w, h, R, pal, a):
    M, S = _sheet(w, h, R, turns=True, variant=a['variant']); f, g, z = S.noise(w / 22.0, None, 3, .45), S.noise(w / 5, None, 2, .7), S.grit(); b = S.smooth(f, w / 10.0); f = [.5 + (p - r) for p, r in zip(f, b)]; H = [.5 + 1.0 * (p - .5) + .20 * (q - .5) for p, q in zip(f, g)]; H = S.smooth(H, 1); lev = sorted(.5 + (v - .5) * .6 + (p - .5) * .5 for v, p in zip(H, f))[int(min(.95, .42 * a['water']) * (S.n - 1))]; W = [M._step(lev + .018, lev - .018, .5 + (v - .5) * .6 + (p - .5) * .5) for v, p in zip(H, f)]; T = S.crisp(H, 3, .7); T = [.52 + .34 * (t - .5) + .16 * (y - .5) + .22 * (q - .5) - .13 * M._step(.10, 0, v - lev) for t, y, v, q in zip(T, z, H, g)]
    px = M.coat(T, M.tones(pal['mud'], pal['mud_dark'], pal['mud_light'], .5)); m = S.noise(w / 24, None, 3, .6); deep = S.smooth(W, 3); px = M.lay(px, [.94 * k for k in W], [M._mix(M._mix(pal['mud_dark'], pal['water'], .75), pal['sheen'], .42 * M._step(.30, .70, q) * M._step(.3, .9, e) + .07 * (y - .5) + .16) for q, e, y in zip(m, deep, z)]); H = [max(lev, v) for v in H]
    A = M.Art(S, px, H); _bits(M, S, A, 90, [M._mix(pal['mud_light'], pal['mud'], .4), pal['mud']], (2, 5), (2, 4), (.6, .9), pal['mud_dark']); _decor(M, S, A, a['decor'], 'stones', pal); px, H = A.done(20); return _end(M, S, pal, px, H, .4, .16)


@_ground('cobble', 'a road of round-headed stones, 0.3 to 0.6 m, sand and moss in the joints; buried 0 to 1: earth lies over it', {'moss': .24, 'buried': .1}, dict(STONE, cobble='#8b877c', cobble_dark='#34332e', cobble_light='#b0ab9d', soil='#5d5140'), cls='paving')
def _cobble(w, h, R, pal, a):
    M, S = _sheet(w, h, R, turns=True, variant=a['variant']); q = w / 256.0; P = S.pack(18.0 * q, 7.0 * q, 1.4, 44 * q); T, I, K, D = _stones(M, S, P, 1.1, .56, 1.6, .10, .20, .11); f, g, z = S.noise(w / 16, None, 4, .7), S.noise(w / 3, None, 2), S.grit(); pit = S.noise(w / 3.2, None, 1); T = [t + (.34 * (p - .5) + .22 * (r - .5) - .20 * M._step(.84, .94, o)) * M._step(1, 4, d) + .12 * (y - .5) for t, p, r, y, d, o in zip(T, f, g, z, D, pit)]; T = S.crisp(T, 2, .3)
    L = M.tones(pal['cobble'], pal['cobble_dark'], pal['cobble_light']); px = M.coat(T, L, I, _hues(K, L, pal['warm'], pal['cool'], .36)); e = S.noise(w / 26, None, 4, .7); over = [max(.9 * M._step(1.9, .2, d), .96 * M._step(1.10 - .85 * a['buried'], 1.20 - .85 * a['buried'], p + .40 * (.55 - t) + .12 * (y - .5))) for d, p, t, y in zip(D, e, T, z)]
    px = M.lay(px, over, M.coat([.36 + .6 * (p - .5) + .6 * (y - .5) for p, y in zip(g, z)], M.tones(pal['soil']))); px = _moss(M, S, px, T, [d - 1.5 for d in D], a['moss'], pal['moss']); H = [t * (1 - .6 * o) for t, o in zip(T, over)]; A = M.Art(S, px, H); _decor(M, S, A, a['decor'], 'twigs', pal); px, H = A.done(15); return _end(M, S, pal, px, H, .45, .12)


# ------------------------------------------------------------------ the rock of cliffs
@tiling('rock_face', 'the face of a cliff, 4 m high: broken slabs lying aslant, big and small, leaning flats, dark clefts; variant 0 to 3 join side by side and up; beds 0 to 1: flat layers rather than lumps; moss', {'variant': 0, 'beds': .35, 'moss': .08}, dict(STONE, rock='#837a6a', rock_dark='#332e27', rock_light='#b8ae98', warm='#94704c', cool='#68747a'), 'rock')
def _rock_face(w, h, R, pal, a):
    import random
    M, S = _sheet(w, h, R, variant=a['variant'], zone=.16); q = w / 256.0; b = a['beds']; H, own = [0.0] * S.n, [.5] * S.n; lie = S.Rs.choice((-1, 1)) * (.42 - .30 * b)
    for big, small, high, warp, many in ((38, 20, 1.0, 4, 2.6), (15, 7.5, .24, 2.5, 1.3)):                          # lumps in two sizes, all lying aslant the same way: each a leaning flat with five to seven flanks; where two meet, the higher one wins
        big, small = big * q, small * q; J, O = [-9.0] * S.n, [.5] * S.n; dx, dy = S.noise(w / (3.0 * big), None, 2), S.noise(w / (3.0 * big), None, 2); dx, dy = [(v - .5) * warp * q for v in dx], [(v - .5) * warp * q for v in dy]
        for x, y, r, _, key in S.pack(big, small, many, 1.45 * big + warp * q) + S.pack(big * .9, small, many, 1.45 * big + warp * q):
            k = random.Random(key); n = k.randrange(4, 7); a0 = k.uniform(0, 6.283); wide = 1.0; flat = k.uniform(.55, .85) - .18 * b; th = lie + k.uniform(-.22, .22); ct, st = math.cos(th), math.sin(th); top = k.uniform(.35, 1.0) * high; tx, ty = k.uniform(-.8, .8) * high / r, k.uniform(-.6, .7) * high / r; tone = k.random(); E = []
            for i in range(n): t = a0 + (i + k.uniform(-.3, .3)) * 6.283 / n; c, s = math.cos(t), math.sin(t); E.append((c / wide, s / flat, k.uniform(.60, .95) * r, k.uniform(3.0, 7.0) * high / r))
            m = 1.42 * r + warp * q * .6
            for v in range(int(y - m), int(y + m) + 1):
                for u in range(int(x - m), int(x + m) + 1):
                    j = v % h * w + u % w; qx, qy = u + .5 - x + dx[j], v + .5 - y + dy[j]; px, py = qx * ct + qy * st, qy * ct - qx * st; z = top + tx * px + ty * py; o = max(e * (c * px + s * py - l) for c, s, l, e in E)
                    if o > 0: z -= o
                    o = px * px + py * py
                    if z > J[j] and o < 2 * r * r: J[j], O[j] = z, tone
        lo = -.25 * high
        for j in range(S.n): H[j] += max(lo, J[j]); own[j] += (O[j] - .5) * (.62 if big > 30 * q else .12)
    f, g, z = S.noise(w / 10, h / 5, 4, .78), S.noise(w / 2.8, h / 2.4, 2), S.grit(); L = M.tones(pal['rock'], pal['rock_dark'], pal['rock_light'], .75); cr = S.cracks(7, w * .20, .9, .5, .6); s1, s2, s3 = S.smooth(H, 2), S.smooth(H, 6), S.smooth(H, 16)
    T = [1.25 * (v - p) + .85 * (p - r) + .42 * (r - t) + .75 * (H[(j + w) % S.n] - H[j - w]) + .30 * (o - .5) + .40 * (n - .5) + .22 * (c - .5) - .34 * k + .09 * (y - .5) for j, (v, p, r, t, o, n, c, k, y) in enumerate(zip(H, s1, s2, s3, own, f, g, cr, z))]; lo = sorted(T); m0, m1 = lo[S.n // 20], lo[S.n * 19 // 20]
    T = [.17 + .67 * (t - m0) / (m1 - m0) for t in T]; W, C = [M.shifted(L, pal[k], .28) for k in ('warm', 'cool')]; px = [(W if o + .3 * (p - .5) > .64 else C if o + .3 * (p - .5) < .36 else L)[int(255 * M._clip(t))] for t, o, p in zip(T, own, f)]
    if a['moss'] > 0: n = S.noise(6, None, 4, .7); u = a['moss']; mr = M.tones(pal['moss']); px = M.lay(px, [.85 * M._step(1.0 - u, 1.18 - u, p + .25 * (.5 - t) + .12 * (y - .5)) for p, t, y in zip(n, T, z)], M.coat([.15 + .7 * t for t in T], mr))
    px = M.even(S, M.drift(S, px, pal['warm'], pal['cool'], .14), w / 5.0, .5); lo, hi = min(H), max(H); return {'image': M.image(w, h, px), 'height': M.grey(w, h, [(v - lo) / (hi - lo) for v in H])}


# ------------------------------------------------------------------ from one ground to another
def _part(M, S, case, w, h, R, wander=.9):
    """how far, in pixels, each pixel is on the path's side of the line between the two; the line runs into the corners where the sides change"""
    on = CASES[case]; n1, n2 = S.noise(3, None, 3, .6), S.noise(9, None, 2, .6); out = []; bias = {0: -9, 1: -.06, 2: .16, 3: .30, 4: .20, 5: 9}[case]
    for j in range(S.n):
        x, y = j % w + .5, j // w + .5; e = {'left': x, 'right': w - x, 'top': y, 'bottom': h - y}; P, G = [e[s] for s in on], [e[s] for s in e if s not in on]; p, g = min(P) if P else 9e9, min(G) if G else 9e9; near = min(p, g); m = min(e.values())
        if not P: r = .27 * w - math.hypot(x - w / 2.0, (y - h / 2.0) * 1.25); out.append(min(r + (1.1 * (n1[j] - .5) + .35 * (n2[j] - .5)) * w * .32, m - 5)); continue
        if not G: r = .16 * w - math.hypot(x - w * .5, y - h * .5); out.append(max(-(r + (1.0 * (n1[j] - .5) + .35 * (n2[j] - .5)) * w * .26), 5 - m)); continue
        out.append((g - p) * .71 + min(near, w * .22) * (2.2 * bias * 2 + wander * (2.3 * (n1[j] - .5) + 1.0 * (n2[j] - .5))))
    return out


@tiling('path_edge', 'a tile of a path over a ground: case 0 to 5 (CASES), variant 0 or 1, ground and path by their number in mat_ground.GROUNDS, rim 0 to 1: the shade under the grass at the edge', {'case': 3, 'variant': 0, 'ground': 0, 'path': 4, 'rim': .6, 'ground_seed': 0, 'path_seed': 0}, {}, 'path')
def _path_edge(w, h, R, pal, a):
    import random
    from lowpoly import scn_registry
    from lowpoly.scn_textures import PALETTE, _rgb
    M, S = _sheet(w, h, R, turns=True, variant=a['variant'] + 2 * a['case']); c = max(0, min(5, int(a['case']))); two = []
    for k in ('ground', 'path'):
        n = GROUNDS[int(a[k]) % len(GROUNDS)]; F = scn_registry.MOTIFS[n]; p = dict(pal, **{x: pal[x] if x in pal and pal[x] != _rgb(PALETTE.get(x, '#010203')) else _rgb(v) for x, v in F['colours'].items()})             # the species' colours, where it names them
        two.append(F['paint'](w, h, random.Random('%s/%d' % (n, a[k + '_seed'])), p, dict(F['params'], variant=int(a['variant']) + (2 if k == 'path' else 0))))
    (A, HA), (B, HB) = [(list(t['image'].getdata()), [v / 255.0 for v in t['height'].tobytes()]) for t in two]; D = _part(M, S, c, w, h, R); e = [min(1, max(0, (min(j % w, w - 1 - j % w, j // w, h - 1 - j // w) - 1) / 7.0)) for j in range(S.n)]; q = [d + k * 7.0 * (hb - ha) for d, ha, hb, k in zip(D, HA, HB, e)]
    on = [M._step(-1.1, 1.1, v) for v in q]; rim = [a['rim'] * .55 * M._step(-.6, 1.2, v) * M._step(6.0, 1.2, v) * k for v, k in zip(q, e)]; px = [M._mix(x, tuple(int(v * (1 - r)) for v in y), k) for x, y, k, r in zip(A, B, on, rim)]; return {'image': M.image(w, h, px), 'height': M.grey(w, h, [x * .5 * (1 - k) + .5 * (1 - k) + y * .5 * k for x, y, k in zip(HA, HB, on)])}


def wang(ground='turf', path='soil', size=256, seed=0, ground_seed=0, path_seed=0, palette=None, rim=.6):
    """the twelve tiles: {'0a': RGB image, '0b': ... '5b'}. Sides that are path at turn 0: CASES[int(name[0])]"""
    import json
    from lowpoly import scn_materials
    par = lambda c, v: json.dumps({'case': c, 'variant': v, 'ground': GROUNDS.index(ground), 'path': GROUNDS.index(path), 'rim': rim, 'ground_seed': ground_seed, 'path_seed': path_seed}, sort_keys=True); return {'%d%s' % (c, 'ab'[v]): scn_materials._painted('path_edge', size, size, json.dumps([palette or {}]), par(c, v), seed)[0].convert('RGB') for c in CASES for v in (0, 1)}


def with_height(name, size=256, seed=0, palette=None, **params):
    """picture and height as one RGBA image, height in alpha"""
    import json
    from lowpoly import scn_materials
    from lowpoly.scn_registry import MOTIFS
    im, _, high = scn_materials._painted(name, size, size, json.dumps([palette or {}]), json.dumps(dict(MOTIFS[name]['params'], **params), sort_keys=True), seed); im = im.convert('RGB').convert('RGBA'); im.putalpha(high); return im

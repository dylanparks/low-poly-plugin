"""Pictures that repeat, for walls, roofs, floors and trim. The interface is scn_registry.py, 2; the brushes are in mat_paint.py. Ground is in mat_ground.py, wood, cloth and
metal of objects in mat_object.py, the checks in mat_checks.py, the ranges they are held to in profiles/mat/. Needs Pillow to draw.

THE PIECES ARE PLACED, then painted: a course is laid stone by stone, a roof slate by slate, at the sizes measured on old game kits: oversized, so that they read from a high camera.
  wall, floor, roof     256 px = 4 m (64 px a metre), about 10 rough courses, 14 of brick, 10 rows of shingles, floor boards 0.4 m wide
  joint                 dark, 1 to 2 px, with the lighter rim of the piece beside it. Brick and tile: a light joint
  light                 none from a side, no gradient from top to foot: pictures may be mirrored, floors turned
Which way is up matters on walls and roofs (rows overlap downward); flagstone also joins at any quarter turn. Boards run up the picture (grain v), logs and trim along it (u).

TRIM SHEETS repeat along u only. A material that uses one names its strips itself; TRIM holds the ones they are painted for:
  "oak": {"motif": "trim_timber", "bands": {"beam": [0, 0.1875], ...}}      materials.bands('trim_timber') gives the whole table
A strip has a gutter of its own colour above and below, so a small picture far away doesn't take in its neighbour."""
import math

from lowpoly.scn_registry import motif

TRIM = {                                                                                  # name: (from, to) in 32nds of the picture's height
    'trim_timber': {'beam': (0, 6), 'post': (6, 11), 'board': (11, 18), 'rail': (18, 21), 'edge': (21, 23), 'carved': (23, 28), 'ends': (28, 32)},
    'trim_stone': {'course': (0, 9), 'step': (9, 15), 'ledge': (15, 19), 'cap': (19, 24), 'edge': (24, 26), 'carved': (26, 32)},
    'trim_metal': {'plate': (0, 10), 'strap': (10, 15), 'bar': (15, 18), 'edge': (18, 20), 'ornament': (20, 27), 'grid': (27, 32)},
    'glazed_bands': {'stars': (0, 10), 'chevron': (10, 16), 'diamonds': (16, 22), 'wave': (22, 28), 'line': (28, 32)},
}


def bands(name): return {b: [p / 32.0, q / 32.0] for b, (p, q) in TRIM[name].items()}


def ranges(name, cls=None):
    """{measure: (lo, hi)} of a motif from profiles/mat/<class>.json: the class's, under the motif's own"""
    import json, os
    d = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'profiles', 'mat', cls + '.json')
    with open(d, encoding='utf-8') as f: x = json.load(f)
    return {k: tuple(v) for k, v in dict(x['ranges'], **x['motifs'].get(name, {})).items()}


def tiling(name, about, params, colours, cls, tint=(), **k):
    """@motif with its ranges looked up, the seams among them"""
    t = {a: b for a, b in ranges(name, cls).items() if a in ('contrast', 'saturation', 'value', 'hue', 'grain', 'lump')}
    if not k.get('cut'): t['seam_u'] = (0, 1.3)                                             # the border of a cut-out is not measured
    if not k.get('cut') and name not in TRIM: t['seam_v'] = (0, 1.3)
    return motif(name, about, params, colours=colours, cls=cls, tint=tint, target=t, **k)


def _sheet(w, h, R, **k):
    from lowpoly import mat_paint
    return mat_paint, mat_paint.Sheet(w, h, R, **k)


# ------------------------------------------------------------------ laying things out
def _parts(R, total, n, uneven):
    """n lengths that add up to total"""
    q = [1 + uneven * R.uniform(-1, 1) for _ in range(n)]; k = total / sum(q); out = [0.0]
    for v in q: out.append(out[-1] + v * k)
    return [int(round(v)) for v in out]


def _lengths(R, a, b, lo, hi):
    """cuts from a to b, lo to hi apart"""
    out = [a]
    while b - out[-1] > hi:
        s = R.uniform(lo, hi); left = b - out[-1] - s
        if left < lo: s = (b - out[-1]) / 2.0
        out.append(out[-1] + s)
    return out + [b]


def _chipped(R, x0, y0, x1, y1, gap, loose, cut=0.0):
    """the outline of a dressed or rough block: its box less half the joint, corners moved by up to `loose` pixels, some of them knocked off by up to `cut` of the shorter side"""
    j = lambda: R.uniform(-loose, loose); P = [(x0 + gap + j(), y0 + gap + j()), (x1 - gap + j(), y0 + gap + j()), (x1 - gap + j(), y1 - gap + j()), (x0 + gap + j(), y1 - gap + j())]
    if not cut: return P
    out = []; m = min(x1 - x0, y1 - y0)
    for i, p in enumerate(P):
        k = R.uniform(0, cut) if R.random() < .7 else 0
        if k * m < 1: out.append(p); continue
        for q in (P[i - 1], P[(i + 1) % 4]): l = math.dist(p, q); s = min(.45, k * m * R.uniform(.6, 1.4) / l); out.append((p[0] + (q[0] - p[0]) * s, p[1] + (q[1] - p[1]) * s))
    return out


def _own(R, n, tone=.1, tilt=.1):
    """each piece's own: tone, which way its face leans and how much, two free numbers"""
    return [(R.uniform(-tone, tone), R.uniform(0, 6.283), R.uniform(.2, 1) * tilt, R.random(), R.random()) for _ in range(max(1, n))]


def _face(S, G, K, size, base=.60, joint=1.6, rim=.12, rimw=2.0, floor=.06, wear=0.0):
    """tones of blocks: their own tone, leaning faces, a lighter rim, the joint dark. size: pixels over which the lean counts"""
    from lowpoly.mat_paint import _step
    D, I, X, Y = G; out = []
    for d, i, x, y in zip(D, I, X, Y):
        if i < 0 or d <= -1: out.append(floor); continue
        t, a, l, _, _ = K[i]; q = max(-1, min(1, (x * math.cos(a) + y * math.sin(a)) / size)); e = _step(-.4, joint, d); b = max(0, 1 - abs(d - joint - rimw * .35) / rimw); out.append(floor + (base + t + l * q + rim * b - floor) * e - wear * _step(4, 0, d) * e)
    return out


def _hues(K, L, warm, cool, k=.3):
    """a ramp for each piece, some warmer, some cooler, none the same"""
    from lowpoly.mat_paint import shifted
    kept = [shifted(L, warm if q > 0 else cool, abs(q) / 4.0 * k) for q in range(-4, 5)]; return [kept[int(round((p[3] * 2 - 1) * 4)) + 4] for p in K]


def _moss(M, S, px, T, D, much, col, joints=True):
    """moss that sits in the joints first and creeps out over the faces in patches"""
    if much <= 0: return px
    n = S.noise(5, None, 4, .7); r = M.tones(col); g = S.grit(); s = [min(.92, M._step(1.02 - much, 1.22 - much, q + (.30 * M._step(3.0, -1, d) if joints else 0) + .12 * (z - .5))) for q, d, z in zip(n, D, g)]; return M.lay(px, s, M.coat([.22 + .55 * t + .35 * (z - .5) for t, z in zip(T, g)], r))


STONE = {'stone': '#8a8577', 'stone_dark': '#3f3b33', 'stone_light': '#bdb6a2', 'warm': '#8f7250', 'cool': '#6d7a78', 'moss': '#5a6236'}


# ------------------------------------------------------------------ walls of stone
def _rubble(R, w, h, n, lo, hi):
    ys = _parts(R, h, n, .28); out = []; gone = None
    for j in range(n):
        y0, y1 = ys[j], ys[j + 1]; H = y1 - y0; x = R.uniform(0, w)
        if gone: c = _lengths(R, gone[1], gone[0] + w, H * .8, H * 2.4); gone = None
        else: c = _lengths(R, x, x + w, H * lo, H * hi)
        two = R.randrange(len(c) - 1) if j + 1 < n and j % 3 == 1 else -1
        for i, (a, b) in enumerate(zip(c, c[1:])):
            if i == two and b - a < 3.2 * H: out.append((a, y0, b, ys[j + 2])); gone = (a, b)
            elif H > 22 and b - a < H * 1.1 and R.random() < .16: m = y0 + H * R.uniform(.4, .6); out += [(a, y0, b, m), (a, m, b, y1)]                     # two thin ones make up the height
            else: out.append((a, y0, b, y1))
    return out


@tiling('rubble_wall', 'rough stones in uneven courses, one or two through two courses; moss 0 to 1', {'courses': 10, 'moss': .12, 'rough': 1}, dict(STONE, mortar='#4a443a'), 'masonry')
def _rubble_wall(w, h, R, pal, a):
    M, S = _sheet(w, h, R); k = a['rough']; B = _rubble(R, w, h, max(2, int(a['courses'])), .8, 2.5); K = _own(R, len(B), .075, .07); G = S.pieces([(_chipped(R, *b, .30, 1.3 * k, .30 * k), 2.6) for b in B], .9 * k, 10); D, I, X, Y = G
    f, g, c, z = S.noise(w / 14, h / 9, 3, .7), S.noise(w / 3.5, h / 3.0, 2), S.cracks(9 * k, w * .10), S.grit(); T = _face(S, G, K, 16, .60, 1.7, .08, 2.0, .13)
    T = [t + (.15 * (p - .5) + .20 * (q - .5) - .16 * r) * M._step(0, 3, d) + .19 * (s - .5) for t, p, q, r, s, d in zip(T, f, g, c, z, D)]; T = S.crisp(T, 2, .52); L = M.tones(pal['stone'], pal['stone_dark'], pal['stone_light']); px = M.coat(T, L, I, _hues(K, L, pal['warm'], pal['cool'], .20))
    px = M.lay(px, [.8 * M._step(.6, -.9, d) * M._step(.40, .62, q) for d, q in zip(D, f)], M.coat([.30 + .5 * v for v in z], M.tones(pal['mortar']))); px = _moss(M, S, px, T, D, a['moss'], pal['moss']); return {'image': M.image(w, h, M.even(S, M.drift(S, px, pal['warm'], pal['cool'], .10), w / 8.0, .35)), 'height': M.grey(w, h, T)}


@tiling('ashlar', 'squared blocks with tight joints, courses of uneven height; worn 0 to 1: chipped corners and cracks', {'courses': 7, 'worn': .4, 'moss': 0}, STONE, 'masonry')
def _ashlar(w, h, R, pal, a):
    M, S = _sheet(w, h, R); n = max(2, int(a['courses'])); ys = _parts(R, h, n, .22); B = []; o = R.uniform(0, w); m = w / float(n)
    for j in range(n): o += m * R.uniform(.55, 1.05); c = _lengths(R, o, o + w, m * 1.15, m * 2.15); B += [(p, ys[j], q, ys[j + 1]) for p, q in zip(c, c[1:])]
    v = a['worn']; K = _own(R, len(B), .065, .045); G = S.pieces([(_chipped(R, *b, .55, .5, .30 * v if R.random() < .4 else 0), 1.4) for b in B], .55 * v + .15, 8); D, I, X, Y = G
    f, g, c, z = S.noise(w / 24, h / 18, 4, .7), S.noise(w / 2.6, h / 2.6, 2), S.cracks(14 * v, w * .13), S.grit(); pit = S.noise(w / 3.0, h / 3.0, 1)
    T = [t + (.14 * (p - .5) + .18 * (q - .5) - .30 * r - .17 * M._step(.82, .94, u)) * M._step(.3, 2.5, d) + .11 * (s - .5) for t, p, q, r, s, d, u in zip(_face(S, G, K, 20, .60, 1.4, .13, 1.5, .10), f, g, c, z, D, pit)]; T = S.crisp(T, 2, .30); L = M.tones(pal['stone'], pal['stone_dark'], pal['stone_light'])
    px = M.coat(T, L, I, _hues(K, L, pal['warm'], pal['cool'], .20)); px = _moss(M, S, px, T, D, a['moss'], pal['moss']); return {'image': M.image(w, h, M.even(S, M.drift(S, px, pal['warm'], pal['cool'], .09), w / 8.0, .4)), 'height': M.grey(w, h, T)}


@tiling('sandstone', 'big smooth blocks, soft joints, faint beds across them; worn 0 to 1: rounded and hollowed', {'courses': 4, 'worn': .4}, {'sand_stone': '#c0ac84', 'sand_stone_dark': '#7d6545', 'sand_stone_light': '#dccda6', 'warm': '#b98454', 'cool': '#a8a288'}, 'sandstone')
def _sandstone(w, h, R, pal, a):
    M, S = _sheet(w, h, R); n = max(2, int(a['courses'])); ys = _parts(R, h, n, .16); B = []; o = 0; m = w / float(n); v = a['worn']
    for j in range(n): o += m * R.uniform(.7, 1.3); c = _lengths(R, o, o + w, m * 1.4, m * 2.4); B += [(p, ys[j], q, ys[j + 1]) for p, q in zip(c, c[1:])]
    K = _own(R, len(B), .055, .05); G = S.pieces([(_chipped(R, *b, .6, .5, .10 * v), 2 + 2.5 * v) for b in B], .5 + .5 * v, 12); D, I, X, Y = G; f, g, z, hol = S.noise(w / 26, h / 22, 4, .7), S.noise(w / 14, h / 5, 2), S.grit(), S.noise(w / 9, h / 7, 2); rows = [S.R.uniform(-.5, .5) for _ in range(h)]; T = []
    for j, t in enumerate(_face(S, G, K, 30, .58, 3.0, .07, 2.5, .10)):
        bed = rows[(j // w + int(3 * f[j]) + 11 * I[j]) % h]; T.append(t + (.22 * (f[j] - .5) + .10 * (g[j] - .5) + .04 * bed - .30 * v * M._step(.72, .86, hol[j])) * M._step(0, 3, D[j]) + .11 * (z[j] - .5))
    L = M.ramp(M._mix(pal['sand_stone_dark'], (20, 12, 6), .45), pal['sand_stone_dark'], pal['sand_stone'], pal['sand_stone_light']); T = S.crisp(T, 2, .35)
    return {'image': M.image(w, h, M.even(S, M.drift(S, M.coat(T, L, I, _hues(K, L, pal['warm'], pal['cool'], .30)), pal['warm'], pal['cool'], .16), w / 8.0, .5)), 'height': M.grey(w, h, T)}


@tiling('brick', 'running bond, a thin light joint, every brick its own tone, some burnt dark; worn 0 to 1: chipped, some gone back', {'courses': 14, 'worn': .35, 'moss': 0}, {'brick': '#8c5a41', 'brick_dark': '#432b23', 'brick_light': '#b88a68', 'mortar': '#8f8370', 'warm': '#9a5a34', 'cool': '#7a6464', 'moss': '#5a6236'}, 'masonry')
def _brick(w, h, R, pal, a):
    M, S = _sheet(w, h, R); n = max(4, int(a['courses']) // 2 * 2); m = max(3, int(round(n * w / (h * 1.75)))); bw, bh = w / float(m), h / float(n); v = a['worn']; B = [((i + .5 * (j % 2)) * bw + R.uniform(-.6, .6), j * bh, (i + 1 + .5 * (j % 2)) * bw + R.uniform(-.6, .6), (j + 1) * bh) for j in range(n) for i in range(m)]
    K = [(t - (.11 if q < .12 else 0) - (.13 * v if s < .12 * v else 0), b, l, q, s) for t, b, l, q, s in _own(R, len(B), .16, .08)]; G = S.pieces([(_chipped(R, *b, .55, .45, .32 * v if R.random() < .35 else 0), 1.3) for b in B], .3 + .5 * v, 6); D, I, X, Y = G; f, g, z = S.noise(w / 12, h / 8, 3, .7), S.noise(w / 2.4, h / 2.4, 1), S.grit(); pit = S.noise(w / 3.2, h / 3.2, 1)
    T = [t + (.28 * (p - .5) + .20 * (q - .5) - .30 * M._step(.80, .92, u)) * M._step(.3, 2, d) + .12 * (s - .5) for t, p, q, s, d, u in zip(_face(S, G, K, 14, .58, 1.3, .10, 1.4, .30), f, g, z, D, pit)]; L = M.tones(pal['brick'], pal['brick_dark'], pal['brick_light']); px = M.coat(T, L, I, _hues(K, L, pal['warm'], pal['cool'], .5))
    J = M.coat([.42 + .45 * (p - .5) + .45 * (s - .5) for p, s in zip(f, z)], M.tones(pal['mortar'])); px = M.lay(px, [M._step(.75, -.25, d) * (.60 + .4 * M._step(.30, .55, p)) for d, p in zip(D, f)], J); px = _moss(M, S, px, T, D, a['moss'], pal['moss'])
    return {'image': M.image(w, h, M.even(S, M.drift(S, px, pal['warm'], pal['cool'], .14), w / 8.0, .55)), 'height': M.grey(w, h, T)}


@tiling('mud_brick', 'sun-dried bricks under a worn skin of mud with straw in it; bare 0 to 1: how much of the skin is gone', {'courses': 13, 'bare': .35, 'straw': 1}, {'mud': '#9d8463', 'mud_dark': '#5b432c', 'mud_light': '#c9ad83', 'warm': '#a8683c', 'cool': '#8e8468', 'straw': '#d0b87c'}, 'sandstone')
def _mud_brick(w, h, R, pal, a):
    M, S = _sheet(w, h, R); n = max(4, int(a['courses'])); n += n % 2; m = max(3, int(round(n * w / (h * 1.7)))); bw, bh = w / float(m), h / float(n); B = [((i + .5 * (j % 2)) * bw, j * bh, (i + 1 + .5 * (j % 2)) * bw, (j + 1) * bh) for j in range(n) for i in range(m)]
    K = _own(R, len(B), .09, .06); G = S.pieces([(_chipped(R, *b, 1.4, 1.1, .2), 3.5) for b in B], 1.0, 9); D, I, X, Y = G; big, f, g, z, c = S.noise(5, None, 4, .65), S.noise(w / 16, h / 12, 3, .7), S.noise(w / 3, h / 3, 2), S.grit(), S.cracks(9, w * .16); b = a['bare']; skin = [M._step(b - .07, b + .05, .5 + (p - .5) * 1.4 + .25 * (q - .5)) for p, q in zip(big, g)]; edge = S.smooth(skin, 3)
    T = [(t * (1 - s) + s * (.63 + .26 * (p - .5) - .22 * r)) + .22 * (q - .5) + .11 * (y - .5) - .30 * max(0, e - s) + .16 * max(0, s - e) for t, s, p, q, y, r, e in zip(_face(S, G, K, 14, .54, 2.8, .06, 2, .20), skin, f, g, z, c, edge)]; L = M.tones(pal['mud'], pal['mud_dark'], pal['mud_light'], .3); px = M.coat(T, L, I, _hues(K, L, pal['warm'], pal['cool'], .3)); px = M.even(S, M.drift(S, px, pal['warm'], pal['cool'], .18), w / 8.0, .5); A = M.Art(S, px, T)
    def straw(R): x, y, q, l = R.random() * w, R.random() * h, R.uniform(0, 6.3), R.uniform(3, 7); c = M._mix(pal['straw'], pal['mud'], R.uniform(.1, .6)); return l, x, y, lambda A, at: A.line([at(0, 0), at(math.cos(q) * l, math.sin(q) * l)], .8, c, .6)
    S.scatter(A, 170 * a['straw'] * w * h / 65536.0, straw); px, T = A.done(40); return {'image': M.image(w, h, px), 'height': M.grey(w, h, T)}


def _trowel(M, S, long):
    """a wall smoothed by hand: short flat strokes that lie every way, each a little lighter or darker than the last, 0..1 round .5. Noise drawn out along the courses would streak the whole wall one way"""
    w, h = S.w, S.h; A = M.Art(S, [(0, 0, 0)] * S.n, [.5] * S.n)
    def stroke(R):
        a, l, b, t, k = R.uniform(0, 6.283), long * R.uniform(.6, 1.3), R.gauss(0, .5), R.uniform(.12, .88), R.uniform(2.2, 4.6) * w / 256.0; P = [(math.cos(a + b * (i / 4.0 - .5)) * l * (i / 4.0 - .5), math.sin(a + b * (i / 4.0 - .5)) * l * (i / 4.0 - .5)) for i in range(5)]
        return l, R.random() * w, R.random() * h, lambda A, at: A.line([at(*p) for p in P], k, (0, 0, 0), t)
    S.scatter(A, 1500, stroke); return S.smooth(A.done(0)[1], 1.4)


@tiling('plaster', 'lime wash or render: blotches, trowel marks, fine cracks; bare 0 to 1: patches fallen off, the wall behind showing', {'cracks': .35, 'bare': 0, 'stain': .5}, {'plaster': '#bdb094', 'plaster_dark': '#7f7159', 'plaster_light': '#d8cfb8', 'brick': '#8c5a41', 'mortar': '#8f8370', 'warm': '#b8935c', 'cool': '#9aa090'}, 'plaster', tint=('paint',))
def _plaster(w, h, R, pal, a):
    M, S = _sheet(w, h, R); big, f, t, z = S.noise(3, None, 4, .62), S.noise(w / 14, h / 14, 3, .7), _trowel(M, S, w / 9.0), S.grit(); c1, c2 = S.cracks(9 * a['cracks'], w * .34, .9, .5, .6), S.cracks(26 * a['cracks'], w * .07, .5); pit = S.noise(w / 3.2, h / 3.2, 1)
    T = [.63 + .20 * (p - .5) + .17 * (q - .5) + .30 * (r - .5) + .12 * (s - .5) - .36 * max(u, .7 * v) - .22 * M._step(.84, .95, o) for p, q, r, s, u, v, o in zip(big, f, t, z, c1, c2, pit)]; T = S.crisp(T, 2, .4); px = M.coat(T, M.ramp(M._mix(pal['plaster_dark'], (30, 22, 14), .5), pal['plaster_dark'], pal['plaster'], pal['plaster_light']))
    st = S.noise(4, None, 4, .7); px = M.lay(px, [.55 * a['stain'] * M._step(.56, .80, v) for v in st], M._mix(pal['plaster_dark'], pal['warm'], .4)); px = M.even(S, M.drift(S, px, pal['warm'], pal['cool'], .10), w / 8.0, .4); mask = [1.0] * S.n
    if a['bare'] > 0:
        n, m = 14, 8; bw, bh = w / float(m), h / float(n); B = [((i + .5 * (j % 2)) * bw, j * bh, (i + 1 + .5 * (j % 2)) * bw, (j + 1) * bh) for j in range(n) for i in range(m)]; K = _own(R, len(B), .12, .06); G = S.pieces([(_chipped(R, *b, .6, .6, .2), 1.5) for b in B], .7, 6); b = .30 + .45 * a['bare']; e = S.noise(4, None, 5, .62); g = S.noise(w / 3, h / 3, 1)
        cut = [M._step(b + .010, b - .010, .5 + (p - .5) * 1.25 + .06 * (q - .5)) for p, q in zip(e, f)]; far = S.smooth(cut, 4); L = M.tones(pal['brick']); U = _face(S, G, K, 14, .52, 1.4, .08, 1.5, .34); under = M.lay(M.coat([u + .3 * (q - .5) for u, q in zip(U, g)], L, G[1], _hues(K, L, pal['warm'], pal['cool'], .5)), [.75 * M._step(.7, -.3, d) for d in G[0]], pal['mortar'])
        shade = [min(1.0, .62 + 1.0 * max(0, q - .5)) for q in far]; under = [tuple(int(c * s) for c in p) for p, s in zip(under, shade)]; px = M.lay(px, [.55 * max(0, q) * (1 - c) for q, c in zip(far, cut)], M._mix(pal['plaster_light'], (255, 255, 255), .2)); px = [p if c < .5 else q for p, q, c in zip(px, under, cut)]; mask = [1 - c for c in cut]; T = [t - .4 * c for t, c in zip(T, cut)]
    return {'image': M.image(w, h, px), 'tint': M.masks(w, h, mask), 'height': M.grey(w, h, T)}


# ------------------------------------------------------------------ wood
WOOD = {'wood': '#86745a', 'wood_dark': '#3a2e22', 'wood_light': '#b5a383', 'warm': '#8a6238', 'cool': '#75776a'}


def _fibre(S, G, K, across, long, knots=0.0, rings=.10, streak=.42):
    """what wood shows, for pieces that run up the picture (long = 1) or along it (0): streaks a pixel wide, slower bands that swing round the knots, each board from another log"""
    M = _paint(); w, h, R = S.w, S.h, S.R; D, I, X, Y = G; a, b = (w / 1.15, h / 30.0) if long else (w / 30.0, h / 1.15); f = S.noise(a, b, 3, .8); g = S.noise(w / 9.0 if long else 3, 3 if long else h / 9.0, 2); q = [(R.randrange(w), R.randrange(h), R.uniform(-.35, .35) * across, R.randrange(h if long else w), R.random() < knots) for _ in K]; out = []; N = h if long else w
    for j, i in enumerate(I):
        if i < 0: out.append(0.0); continue
        ox, oy, kx, ky, kn = q[i]; x, y = j % w, j // w; s = (y + oy) % h * w + (x + ox) % w; c, l = (X[j], y) if long else (Y[j], x); v = 0.0; bend = 0.0
        if kn:
            dl = ((l - ky + N / 2.0) % N - N / 2.0) * .42; r = math.hypot(c - kx, dl) / max(2.0, across * .15); bend = (1 if c > kx else -1) / (1 + r * r); v = -.55 * M._step(1.15, .55, r) - .20 * M._step(.4, 0, abs(r - 1.5))
        out.append(streak * (f[s] - .5) + rings * math.sin(6.283 * (c / max(4.0, across / 3.2) + 2.2 * (g[s] - .5) + bend)) + v - .32 * M._step(.74, .84, f[s]) * M._step(.5, .7, g[s]))
    return out


def _paint():
    from lowpoly import mat_paint
    return mat_paint


def _nails(S, T, at, dark=.12, light=.86):
    """nail heads: a dark dot two pixels wide with one light pixel in it"""
    for x, y in at:
        for dx, dy, t in ((-1, 0, dark), (1, 0, dark), (0, -1, dark), (0, 1, dark), (1, 1, dark), (0, 0, light)): T[(int(y) + dy) % S.h * S.w + (int(x) + dx) % S.w] = t


@tiling('boards', 'floor or wall boards that run up the picture, dark gaps, ends that meet here and there, nails; worn 0 to 1: grey, split, chewed', {'boards': 10, 'worn': .4, 'nails': 1}, WOOD, 'wood', tint=('wood',), grain='v')
def _boards(w, h, R, pal, a):
    M, S = _sheet(w, h, R); n = max(1, int(a['boards'])); xs = _parts(R, w, n, .20); v = a['worn']; B, N = [], []
    for i in range(n):
        m = 1 if R.random() < .35 else 2; o = R.uniform(0, h); c = [o] + ([o + h * R.uniform(.35, .65)] if m == 2 else []) + [o + h]
        for p, q in zip(c, c[1:]): B.append((xs[i], p, xs[i + 1], q)); N += [(x, y) for y in (p + 4, q - 5) for x in (xs[i] + 5, xs[i + 1] - 5)] if a['nails'] else []
    K = _own(R, len(B), .10, .03); G = S.pieces([(_chipped(R, *b, .5, .5 + .5 * v, .12 * v), .8) for b in B], .35 + .5 * v, 14); D = G[0]; F = _fibre(S, G, K, w / float(n), 1, .28 + .3 * v); z = S.grit(); T = [t + f * M._step(0, 1.5, d) + .10 * (s - .5) for t, f, s, d in zip(_face(S, G, K, 12, .56, 1.2, .13, 1.3, .03), F, z, D)]; T = S.crisp(T, 1, .25); _nails(S, T, N); L = M.tones(pal['wood'], pal['wood_dark'], pal['wood_light']); px = M.coat(T, L, G[1], _hues(K, L, pal['warm'], pal['cool'], .28))
    return {'image': M.image(w, h, M.even(S, M.drift(S, px, pal['warm'], pal['cool'], .16), w / 8.0, .6)), 'tint': M.masks(w, h, 1.0), 'height': M.grey(w, h, T)}


@tiling('logs', 'round logs lying on one another, dark between, split and knotted; chink 0 to 1: clay in the gaps', {'logs': 8, 'chink': 0}, {'log': '#75624a', 'log_dark': '#2c231a', 'log_light': '#a8957a', 'chink': '#a59a80', 'warm': '#7e5a36', 'cool': '#6c6c60'}, 'logs', tint=('wood',), grain='u')
def _logs(w, h, R, pal, a):
    M, S = _sheet(w, h, R); n = max(1, int(a['logs'])); ys = _parts(R, h, n, .10); K = _own(R, n, .09, 0); wob = S.noise(4, n, 2); D, I, X, Y = [], [], [], []
    for y in range(h):
        for x in range(w): p = (y + .5 + 3.4 * (wob[y * w + x] - .5)) % h; i = next(k for k in range(n) if p < ys[k + 1] or k == n - 1); c, r = (ys[i] + ys[i + 1]) / 2.0, (ys[i + 1] - ys[i]) / 2.0; D.append(r - abs(p - c)); I.append(i); X.append(0); Y.append(p - c)
    r = h / float(n) / 2; F = _fibre(S, (D, I, X, Y), K, 1.5 * r, 0, .4, .07, .50); s = _raw_cracks(S, w / 40.0, h / 3.5); z = S.grit(); T = []
    for d, i, y, f, c, q in zip(D, I, Y, F, s, z): u = 1 - (abs(y) / r) ** 2; T.append((.01 + .78 * max(0, u) ** .80 + K[i][0]) * M._step(-.6, 2.6, d) + (f - .55 * c) * (.35 + .65 * max(0, u)) + .09 * (q - .5))
    L = M.tones(pal['log'], pal['log_dark'], pal['log_light'], .75); px = M.drift(S, M.coat(T, L, I, _hues(K, L, pal['warm'], pal['cool'], .4)), pal['warm'], pal['cool'], .22); mask = [1.0] * S.n
    if a['chink'] > 0: e = S.noise(w / 10, h / 6, 2); mask = [1 - M._step(1.5 + 5.5 * a['chink'], .6 + 2.5 * a['chink'], d + 1.6 * (q - .5)) for d, q in zip(D, e)]; px = M.lay(px, [1 - m for m in mask], M.coat([.54 + .22 * (q - .5) + .3 * (g - .5) - .34 * M._step(.45, .95, m) for q, g, m in zip(e, z, mask)], M.tones(pal['chink'])))
    return {'image': M.image(w, h, px), 'tint': M.masks(w, h, mask), 'height': M.grey(w, h, T)}


def _raw_cracks(S, cu, cv):
    """splits that run along the wood and close again"""
    M = _paint(); a, b = S.noise(cu, cv, 2, .6), S.noise(max(3, cu * .8), cv * .5, 1); return [M._step(.045, .008, abs(p - .5)) * M._step(.60, .72, q) for p, q in zip(a, b)]


# ------------------------------------------------------------------ roofs
def _rows(S, R, n, lo, hi, long, ragged, half=False):
    """tiles that hang in rows, each row over the next one: [(x0, top, x1, foot)] from the lowest row up, so that a later one lies on top. The foot hangs `long` of a row over the row below"""
    w, h = S.w, S.h; H = h / float(n); out = []; o = 0.0
    for j in range(n - 1, -1, -1):
        o += R.uniform(.25, .75) * (lo + hi) / 2 if not half else 0
        if half: m = int(round(w / ((lo + hi) / 2.0))); c = [(i + .5 * (j % 2)) * w / m for i in range(m + 1)]
        else: c = _lengths(R, o, o + w, lo, hi)
        out += [(p, j * H - 2, q, (j + 1) * H + long * H + R.uniform(-ragged, ragged)) for p, q in zip(c, c[1:])]
    return out


def _hung(S, B, shape, wob, wave, H):
    """rows of tiles laid from the foot of the roof up, wrapping: (deep, own, dx, dy, below) with below: pixels under the foot of the tile above, where its shadow falls"""
    w, h = S.w, S.h; P = [(shape(i, b), 1.2) for i, b in enumerate(B)]; D, I, X, Y = S.pieces(P, wob, wave, over=True); low = [i for i, b in enumerate(B) if b[3] > h - H * .5]; E = S.pieces([P[i] for i in low], wob, wave, True, True)
    for j in range(int(H * .5) * w):                                                      # the lowest row hangs over the topmost where the picture begins again
        if E[0][j] > 0: D[j], I[j], X[j], Y[j] = E[0][j], low[E[1][j]], E[2][j], E[3][j]
    far = [99] * S.n
    for x in range(w):
        gone = 99
        for y in range(-int(H * 1.5), h): j, k = y % h * w + x, (y - 1) % h * w + x; gone = 0 if I[j] != I[k] and h * .5 < (B[I[k]][3] - B[I[j]][3]) % h < h - H * .4 else gone + 1; far[j] = gone
    return D, I, X, Y, far


@tiling('shingle', 'split wooden shingles, 10 rows, no two alike, a shadow under each row; worn 0 to 1: gaps, curled feet; moss', {'rows': 10, 'worn': .4, 'moss': .1}, {'shingle': '#7a6450', 'shingle_dark': '#352820', 'shingle_light': '#a8947a', 'warm': '#8a5434', 'cool': '#74726c', 'moss': '#5a6236'}, 'roof', tint=('roof',), grain='v')
def _shingle(w, h, R, pal, a):
    M, S = _sheet(w, h, R); n = max(3, int(a['rows'])); H = h / float(n); v = a['worn']; B = _rows(S, R, n, H * .45, H * 1.15, 0, 2.6 * v + .6); K = _own(R, len(B), .17, .08); lean = [(R.uniform(-1.4, 1.4) * v, R.uniform(-1.6, 1.6) * (v + .3)) for _ in B]
    G = _hung(S, B, lambda i, b: [(b[0] + .35, b[1]), (b[2] - .35, b[1]), (b[2] - .35 - lean[i][0], b[3] + lean[i][1]), (b[0] + .35 - lean[i][0], b[3] - lean[i][1])], .45, 9, H); D, I, X, Y, far = G; F = _fibre(S, G[:4], K, H * .8, 1, .05, .05, .46); z = S.grit(); T = []
    for t, d, i, y, f, q, o in zip(_face(S, G[:4], K, 9, .57, 1.3, .04, 1.4, .04), D, I, Y, F, z, far): foot = max(0, 1 - (B[i][3] - (B[i][1] + B[i][3]) / 2.0 - y) / 3.2) if i >= 0 else 0; T.append((t + f + .15 * foot) * (.26 + .74 * M._step(-.5, 5.0, o)) + .09 * (q - .5))
    L = M.tones(pal['shingle'], pal['shingle_dark'], pal['shingle_light']); px = M.coat(T, L, I, _hues(K, L, pal['warm'], pal['cool'], .42)); px = _moss(M, S, px, T, [min(o, 6) - 3 for o in far], a['moss'], pal['moss']); return {'image': M.image(w, h, M.even(S, M.drift(S, px, pal['warm'], pal['cool'], .16), w / 8.0, .55)), 'tint': M.masks(w, h, 1.0), 'height': M.grey(w, h, T)}


@tiling('slate', 'thin even slates, half over half, feet cut straight or clipped, a few newer ones; worn 0 to 1: slipped and broken', {'rows': 12, 'worn': .35, 'moss': .05}, {'slate': '#6f7278', 'slate_dark': '#2f3136', 'slate_light': '#9ea1a4', 'warm': '#80695c', 'cool': '#5f7484', 'moss': '#5f6640'}, 'roof', tint=('roof',), grain='v')
def _slate(w, h, R, pal, a):
    M, S = _sheet(w, h, R); n = max(4, int(a['rows']) // 2 * 2); H = h / float(n); v = a['worn']; B = _rows(S, R, n, H * 1.0, H * 1.0, 0, 1.6 * v + .3, True); K = [(t + (.12 if q > .93 else 0), b, l, q, s) for t, b, l, q, s in _own(R, len(B), .11, .10)]
    def cut(i, b):
        k = K[i][4]; c = 1.6 if k > v * .5 else 0; s = 3.5 * v if k < .06 else 0; g = R.uniform(-1, 1) * v; x0, y0, x1, y1 = b[0] + .35, b[1], b[2] - .35, b[3] + s
        if k < .16 * v: q = R.uniform(.25, .7); return [(x0, y0), (x1, y0), (x1, y1 - H * .45), (x0 + (x1 - x0) * q, y1), (x0, y1)]             # a corner broken off
        return [(x0, y0), (x1, y0), (x1, y1 - c + g), (x1 - c, y1 + g), (x0 + c, y1 - g), (x0, y1 - c - g)]
    D, I, X, Y, far = _hung(S, B, cut, .3, 8, H); f, g, z = S.noise(w / 10, h / 7, 3, .7), S.noise(w / 2.6, h / 5, 2), S.grit(); T = []
    for t, d, i, y, p, q, r, o in zip(_face(S, (D, I, X, Y), K, 11, .56, 1.1, .05, 1.3, .04), D, I, Y, f, g, z, far): foot = max(0, 1 - (B[i][3] - (B[i][1] + B[i][3]) / 2.0 - y) / 2.4) if i >= 0 else 0; T.append((t + .30 * (p - .5) + .20 * (q - .5) + .16 * foot) * (.30 + .70 * M._step(-.5, 3.4, o)) + .09 * (r - .5))
    L = M.tones(pal['slate'], pal['slate_dark'], pal['slate_light']); px = M.coat(T, L, I, _hues(K, L, pal['warm'], pal['cool'], .42)); px = _moss(M, S, px, T, [min(o, 6) - 3 for o in far], a['moss'], pal['moss']); return {'image': M.image(w, h, M.even(S, M.drift(S, px, pal['warm'], pal['cool'], .14), w / 8.0, .55)), 'tint': M.masks(w, h, 1.0), 'height': M.grey(w, h, T)}


@tiling('clay_tile', 'curved roof tiles: round covers over hollow channels, laid in rows; worn 0 to 1: tones apart, chipped, slipped', {'columns': 14, 'rows': 9, 'worn': .4, 'moss': 0}, {'tile': '#a3664a', 'tile_dark': '#4a2a20', 'tile_light': '#cd9a78', 'warm': '#b06a3a', 'cool': '#8a7468', 'moss': '#5f6640'}, 'roof', tint=('roof',), grain='v')
def _clay_tile(w, h, R, pal, a):
    M, S = _sheet(w, h, R); m, n = max(2, int(a['columns'])), max(2, int(a['rows'])); W, H = w / float(m), h / float(n); v = a['worn']; sh = [R.uniform(0, 1) * .16 + .5 * (i % 2) for i in range(m)]; sc = [R.uniform(0, 1) * .16 + .25 for i in range(m)]; K = _own(R, 2 * m * n, .13 + .08 * v, 0); slip = [R.uniform(-1, 1) * 1.4 * v for _ in K]; chip = [R.random() < .16 * v for _ in K]; f, g, z = S.noise(w / 12, h / 12, 3, .7), S.noise(w / 2.6, h / 2.6, 1), S.grit(); T, I = [], []
    for y in range(h):
        for x in range(w):
            j = y * w + x; u = (x + .5) / W; c = int(u) % m; s = (u % 1 - .5) * 2; top = abs(s) < .66                                                          # a cover takes two thirds of the width
            if top: q = s / .66; arc = 2.6 * (1 - q * q); k0 = 0; o = sh[c]
            else: c = int(u + .5) % m; q = (((u + .5) % 1) - .5) * 2 / .34; arc = -1.6 * (1 - q * q); k0 = m * n; o = sc[c]
            p = (y + .5 - arc) / H + o; r = int(math.floor(p)); i = k0 + r % n * m + c; p = (p - r) * H - slip[i]
            if p < 0: r -= 1; i = k0 + r % n * m + c; p += H
            left = H - p; e = M._step(-.4, 3.8 if top else 2.6, p); lip = max(0, 1 - abs(left - 1.6) / 1.8)
            if top: t = .34 + .34 * math.sqrt(max(0, 1 - q * q)) + .22 * lip
            else: t = .16 + .20 * (1 - q * q) + .08 * lip
            if chip[i] and left < 5 and abs(q + slip[i] * .5) < .45: t -= .26
            T.append((t + K[i][0] * (1 if top else .5)) * (.20 + .80 * e) + .22 * (f[j] - .5) * (1 if top else .6) + .15 * (g[j] - .5) + .08 * (z[j] - .5)); I.append(i)
    L = M.tones(pal['tile'], pal['tile_dark'], pal['tile_light'], .7); px = M.coat([.08 + 1.02 * t for t in T], L, I, _hues(K, L, pal['warm'], pal['cool'], .42)); px = _moss(M, S, px, T, [4 * t for t in T], a['moss'], pal['moss']); return {'image': M.image(w, h, M.even(S, M.drift(S, px, pal['warm'], pal['cool'], .16), w / 8.0, .55)), 'tint': M.masks(w, h, 1.0), 'height': M.grey(w, h, T)}


@tiling('thatch', 'straw laid down the roof in thick courses, tied with cords; worn 0 to 1: grey, ragged, holes', {'courses': 4, 'cords': 1, 'worn': .4}, {'thatch': '#8b7648', 'thatch_dark': '#2f2716', 'thatch_light': '#bda970', 'cord': '#4d4028', 'warm': '#8a6430', 'cool': '#76766a'}, 'thatch', tint=('roof',), grain='v')
def _thatch(w, h, R, pal, a):
    M, S = _sheet(w, h, R); n = max(1, int(a['courses'])); H = h / float(n); v = a['worn']; e = S.noise(7, 2, 3, .7); lump = S.noise(16, 12, 2, .6); at = [i * H + (H * R.uniform(-.13, .13) if n > 1 else 0) for i in range(n)]; at.append(at[0] + h); L = M.tones(pal['thatch'], pal['thatch_dark'], pal['thatch_light'], .5); G = M.shifted(L, pal['cool'], .8); px, T0 = [], []
    def share(y): y = at[0] + (y - at[0]) % h; i = next(i for i in range(n) if y < at[i + 1]); return (y - at[i]) / (at[i + 1] - at[i])
    for y in range(h):
        for x in range(w): j = y * w + x; p = share(y + 13 * (e[j] - .5)); t = .38 + .05 * p + .10 * (lump[j] - .5); T0.append(t); px.append(L[int(255 * M._clip(t))])
    A = M.Art(S, px, T0); many = w * h / 65536.0
    def straw(k, lo, hi):
        def make(R):
            x, y, l = R.random() * w, R.random() * h, R.uniform(8, 24); j = int(y) * w + int(x); p = share(y + l + 13 * (e[j] - .5)); t = R.uniform(lo, hi) + .07 * (p - .45) + .10 * (lump[j] - .5) - (.12 if p < .07 else 0); c = (G if R.random() < .15 + .3 * v else L)[int(255 * M._clip(t))]; q = R.gauss(0, .10 + .06 * v); b = R.gauss(0, 1.2); return l + 2, x, y, lambda A, at: A.line([at(0, 0), at(math.sin(q) * l * .5 + b * .5, l * .5), at(math.sin(q) * l + b, l)], k, c, t)
        return make
    for k, lo, hi, m in ((1.8, .24, .50, 1600), (1.4, .34, .66, 2300), (1.0, .46, .80, 1700)): S.scatter(A, m * many, straw(k, lo, hi))
    if a['cords']:
        for i in range(n):
            y0 = at[i] + .30 * (at[i + 1] - at[i]); f, q = R.choice((1, 2, 3)), R.uniform(0, 6.283)
            def cord(R, y0=y0):
                P = [(x, y0 + 2.2 * math.sin(6.283 * x / w * f + q) + 1.0 * math.sin(6.283 * x / w * 5 + 2 * i)) for x in range(-6, w + 7, 3)]
                def draw(A, at):
                    A.line([at(x, y - y0 + 1.2) for x, y in P], 1.2, L[46], .2); A.line([at(x, y - y0) for x, y in P], 1.5, M._mix(pal['cord'], pal['thatch'], .30), .8)
                    for x, y in P[::3]: A.dot(at(x, y - y0 - .2), .75, M._mix(pal['cord'], pal['thatch_light'], .5), .85)
                return 3, 0, y0 % h, draw
            x0 = S.scatter(_Once(A, w), 1, cord)
    px, T = A.done(40); return {'image': M.image(w, h, M.even(S, M.drift(S, px, pal['warm'], pal['cool'], .10), w / 12.0, .25)), 'tint': M.masks(w, h, 1.0), 'height': M.grey(w, h, T)}


class _Once:
    """an Art for a mark as long as the picture, which must not be set down again beside itself"""
    def __init__(self, A, w): self.A, self.w = A, w
    def line(self, P, *k):
        if abs(P[0][0] + 6) < 1: self.A.line(P, *k)
    def dot(self, p, *k):
        if -8 < p[0] < self.w + 8: self.A.dot(p, *k)


@tiling('sheet_metal', 'sheets of lead or copper with standing seams, for domes and flat roofs: dents, stains; green 0 to 1: verdigris', {'seams': 8, 'green': 0, 'stain': .5}, {'lead': '#7c8186', 'lead_dark': '#3c4046', 'lead_light': '#b2b6b6', 'verdigris': '#6fa08c', 'warm': '#8a7862', 'cool': '#6d8492'}, 'sheet', tint=('metal',), grain='v')
def _sheet_metal(w, h, R, pal, a):
    M, S = _sheet(w, h, R); n = max(1, int(a['seams'])); W = w / float(n); B = []
    for i in range(n): c = _lengths(R, (o := R.uniform(0, h)), o + h, W * 1.7, W * 3.0); B += [(i * W, p, (i + 1) * W, q) for p, q in zip(c, c[1:])]
    K = _own(R, len(B), .075, .11); G = S.pieces([(M.box(b[0], b[1] + .3, b[2], b[3] - .3), .6) for b in B], .25, 20); D, I, X, Y = G; f, g, st, z = S.noise(w / 14, h / 14, 3, .6), S.noise(w / 5, h / 16, 3, .7), S.noise(w / 7, 3, 3, .75), S.grit(); T = []
    for t, p, q, s, r, x in zip(_face(S, G, K, 16, .52, 1.6, .10, 1.4, .10), f, g, st, z, X): u = W / 2 - abs(x); T.append(t + .30 * (p - .5) + .16 * (q - .5) + .07 * (r - .5) - .22 * a['stain'] * M._step(.55, .85, s) + (.34 * M._step(2.4, 1.0, u) - .42 * M._step(1.6, 0, abs(u - 3.4)) if u < 6 else 0))
    T = S.crisp(T, 2, .25); L = M.tones(pal['lead'], pal['lead_dark'], pal['lead_light'], .5); px = M.drift(S, M.coat(T, L, I, _hues(K, L, pal['warm'], pal['cool'], .5)), pal['warm'], pal['cool'], .16)
    if a['green'] > 0: q = a['green']; m = S.noise(4, None, 5, .7); px = M.lay(px, [.92 * M._step(.92 - q, 1.12 - q, .5 + (v - .5) * 1.2 + .25 * (s - .5)) for v, s in zip(m, st)], M.coat([.10 + .85 * t + .22 * (v - .5) for t, v in zip(T, f)], M.tones(pal['verdigris'], None, None, .4)))
    return {'image': M.image(w, h, M.even(S, px, w / 8.0, .55)), 'tint': M.masks(w, h, 1.0), 'height': M.grey(w, h, T)}


# ------------------------------------------------------------------ floors
def _slabs(R, Rs, n):
    """an n x n floor of slabs of 1 to 3 squares, laid so that the ones over the border stay where they are at a quarter turn: [(x, y, wide, deep, turn, key)]"""
    turn = lambda x, y, a, b: (n - y - b, x, b, a); cells = lambda s: [((s[0] + i) % n, (s[1] + j) % n) for i in range(s[2]) for j in range(s[3])]
    for _ in range(4000):
        got, out = set(), []
        def put(s, t, k):
            c = cells(s)
            if len(set(c)) < len(c) or got & set(c): return False
            got.update(c); out.append((s[0] % n, s[1] % n, s[2], s[3], t, k)); return True
        def four(s):
            k = Rs.random(); done = []
            for t in range(4):
                key = frozenset(cells(s))
                if key not in done:
                    if not put(s, t, k): return False
                    done.append(key)
                s = turn(*s)
            return True
        if not four((-1, -1, 2, 2)): continue
        rows, y = [], 1
        while y < n / 2.0:
            left = n - 2 * y; k = Rs.choice([q for q in (1, 2, 3) if 2 * q <= left or q == left] or [0])
            if not k: break
            rows.append((y, k)); y += k
        ok = True
        for y, k in rows:
            a, b = (1, 1) if 2 * y + k == n else Rs.choice(((1, 1), (1, 2), (2, 1), (1, 1))); ok = ok and four((-a, y, a + b, k))
        if not ok or any((0, y) not in got for y in range(n)): continue
        def fill():
            free = next(((x, y) for y in range(n) for x in range(n) if (x, y) not in got), None)
            if free is None: return True
            sizes = [(2, 2), (3, 2), (2, 3), (3, 3), (2, 1), (1, 2), (1, 1)]; order = sorted(sizes, key=lambda s: R.random() / (s[0] * s[1]) ** 1.3)
            for a, b in order:
                if free[0] + a <= n and free[1] + b <= n and put((free[0], free[1], a, b), 0, R.random()):
                    if fill(): return True
                    s = out.pop(); got.difference_update(cells(s))
            return False
        if fill() and sum(s[2] * s[3] == 1 for s in out) <= 4: return out
    raise RuntimeError('no floor found')


@tiling('flagstone', 'worn paving slabs of several sizes, 0.4 to 1.2 m; joins at any quarter turn; variant 0 to 3: another floor to the same border; moss, worn 0 to 1', {'variant': 0, 'worn': .5, 'moss': .18}, {'flag': '#7f7c6c', 'flag_dark': '#38362e', 'flag_light': '#aeaa94', 'warm': '#8c7452', 'cool': '#6c7a7a', 'moss': '#5a6236'}, 'paving')
def _flagstone(w, h, R, pal, a):
    M, S = _sheet(w, h, R, turns=True, variant=a['variant']); n = 10; q = w / float(n); v = a['worn']; B = _slabs(S.R, S.Rs, n); L4 = ((1, 1), (-1, 1), (-1, -1), (1, -1)); P, K = [], []
    import random
    for x, y, c, d, t, k in B:
        r = random.Random(k); g = lambda: (r.uniform(-1.3, 1.3), r.uniform(-1.3, 1.3)); off = [g() for _ in range(4)]; cut = [r.uniform(0, 5) * v if r.random() < .5 else 0 for _ in range(4)]; C = [(x * q, y * q), ((x + c) * q, y * q), ((x + c) * q, (y + d) * q), (x * q, (y + d) * q)]; out = []
        for i in range(4):
            i0 = (i - t) % 4; ox, oy = off[i0]; ox, oy = ((ox, oy), (-oy, ox), (-ox, -oy), (oy, -ox))[t]; sx, sy = L4[i]; p = (C[i][0] + sx * .8 + ox, C[i][1] + sy * .8 + oy); z = cut[i0]
            if z < 1: out.append(p); continue
            e, f = ((0, sy * z), (sx * z, 0)) if i % 2 == 0 else ((sx * z, 0), (0, sy * z)); out += [(p[0] + e[0], p[1] + e[1]), (p[0] + f[0], p[1] + f[1])]
        P.append((out, 3.0)); K.append((r.uniform(-.10, .10), r.uniform(0, 6.283) + t * math.pi / 2, r.uniform(.02, .10), r.random(), r.random()))
    G = S.pieces(P, .5 + .8 * v, 11); D, I, X, Y = G; f, g, c, z, pit = S.noise(w / 24, None, 4, .7), S.noise(w / 3, None, 2), S.cracks(18 * v, w * .14), S.grit(), S.noise(w / 3.2, None, 1)
    T = [t + (.16 * (p - .5) + .18 * (r - .5) - .28 * u - .16 * M._step(.84, .95, o)) * M._step(.3, 3, d) + .13 * (s - .5) for t, p, r, u, s, d, o in zip(_face(S, G, K, 26, .58, 1.8, .12, 2.0), f, g, c, z, D, pit)]; T = S.crisp(T, 2, .3); L = M.tones(pal['flag'], pal['flag_dark'], pal['flag_light'])
    px = M.coat(T, L, I, _hues(K, L, pal['warm'], pal['cool'], .28)); px = _moss(M, S, px, T, D, a['moss'], pal['moss']); return {'image': M.image(w, h, M.even(S, M.drift(S, px, pal['warm'], pal['cool'], .10), w / 8.0, .45)), 'height': M.grey(w, h, T)}


# ------------------------------------------------------------------ trim: strips that repeat along u
def _band(S, name, b, pad=0.0): p, q = TRIM[name][b]; k = S.h / 32.0; return p * k + pad, q * k - pad


def _runs(R, w, y0, y1, lo, hi, gap=.4):
    """pieces end to end along a strip; one alone runs on without an end"""
    if not lo: return [(-60, y0, w + 60, y1)]
    o = R.uniform(0, w); c = _lengths(R, o, o + w, lo, hi); return [(a, y0, b, y1) for a, b in zip(c, c[1:])]


@tiling('trim_timber', 'hewn timber in strips: beam, post, board, rail, edge, carved, ends (cut ends side by side); worn 0 to 1', {'worn': .4}, dict(WOOD, wood='#7a6850'), 'trim', tint=('wood',), size=(256, 128), grain='u')
def _trim_timber(w, h, R, pal, a):
    M, S = _sheet(w, h, R); v = a['worn']; at = lambda b, p=.6: _band(S, 'trim_timber', b, p); B, soft = [], []
    for b, lo, hi in (('beam', 0, 0), ('post', 0, 0), ('board', w * .30, w * .62), ('rail', 0, 0), ('edge', 0, 0), ('carved', 0, 0)): N = _runs(R, w, *at(b), lo, hi); B += N; soft += [1.6 if b in ('beam', 'post') else 1.0] * len(N)
    e0, e1 = at('ends'); m = int(round(w / (e1 - e0))); ends = len(B); B += [(i * w / float(m) + .4, e0, (i + 1) * w / float(m) - .4, e1) for i in range(m)]; soft += [1.5] * m; K = _own(R, len(B), .07, .03); K[0] = (0, 0, 0, .55, 0); K[1] = (-.03, 0, 0, .3, 0)
    G = S.pieces([(M.box(*b), s) for b, s in zip(B, soft)], .3 + .5 * v, 22); D, I, X, Y = G; F = _fibre(S, G, K, h * .15, 0, .5, .08, .46); s, z = _raw_cracks(S, w / 40.0, h / 3.0), S.grit(); c0, c1 = at('carved'); mid = (c0 + c1) / 2; H = (c1 - c0) / 2; W = w / round(w / (2.2 * H)); T = []
    for j, (t, d, i, x, y, f, k, q) in enumerate(zip(_face(S, G, K, 30, .56, 1.0, .12, 1.4, .10), D, I, X, Y, F, s, z)):
        if i >= ends: r = math.hypot(x + K[i][3] * 3 - 1.5, y + K[i][4] * 3 - 1.5); t += .13 * math.sin(r * 2.1 + 3 * F[j]) - .35 * M._step(.10, .02, abs(math.sin(math.atan2(y, x) * 1.5 + 6 * K[i][3]))) * M._step(1.5, 4, r) - .10; f = 0
        elif i == ends - 1:                                                                                              # chip carving: rows of notched triangles, deep in their middle
            u, g = ((j % w + .5) / W) % 1, (j // w + .5 - mid) / (H - 1.6); e = 1 - abs(2 * u - 1) - (g + 1) / 2; o = min(1 - abs(g), abs(e)); f *= .5
            if abs(g) < 1: t += (-.40 * M._step(0, .5, o) if e > 0 else .08) - .20 * M._step(.10, 0, abs(e))
            else: t -= .12
        T.append(t + (f - .45 * k * (i < 2)) * M._step(0, 1.5, d) + .09 * (q - .5))
    T = S.crisp(T, 1, .25); L = M.tones(pal['wood'], pal['wood_dark'], pal['wood_light']); return {'image': M.image(w, h, M.drift(S, M.coat(T, L, I, _hues(K, L, pal['warm'], pal['cool'], .35)), pal['warm'], pal['cool'], .20)), 'tint': M.masks(w, h, 1.0), 'height': M.grey(w, h, T)}


@tiling('trim_stone', 'dressed stone in strips: course (blocks), step (long worn slabs), ledge and cap (mouldings), edge, carved (a fret); worn 0 to 1', {'worn': .4, 'moss': 0}, dict(STONE, stone='#8f897a'), 'trim', size=(256, 128), grain='u')
def _trim_stone(w, h, R, pal, a):
    M, S = _sheet(w, h, R); v = a['worn']; at = lambda b, p=.5: _band(S, 'trim_stone', b, p); B, cut = [], []
    for b, lo, hi, k in (('course', 34, 72, .22), ('step', 70, 120, .12), ('ledge', 80, 130, .2), ('cap', 60, 100, .2), ('edge', 60, 100, .1), ('carved', 60, 68, 0)): N = _runs(R, w, *at(b), lo, hi); B += N; cut += [k * v] * len(N)
    K = _own(R, len(B), .06, .04); G = S.pieces([(_chipped(R, *b, .3, .3, k), 1.4) for b, k in zip(B, cut)], .2 + .6 * v, 12); D, I, X, Y = G; f, g, z, pit = S.noise(w / 20, h / 14, 4, .7), S.noise(w / 2.8, h / 2.8, 2), S.grit(), S.noise(w / 3.2, h / 3.2, 1); c = S.cracks(12 * v, w * .08); y3 = {b: at(b, 0) for b in TRIM['trim_stone']}; T = _face(S, G, K, 30, .60, 1.4, .12, 1.4)
    roll = {'ledge': (-.14, .16, .20, .10, -.22, .06, .10, -.05), 'cap': (.10, .14, .10, -.26, -.04, .16, .18, .02, -.28, -.02, .06)}; Q = {}
    for b, P in roll.items():
        y0, y1 = y3[b]
        for y in range(int(y0), int(y1)): p = (y + .5 - y0) / (y1 - y0) * len(P) - .5; k = int(math.floor(p)); q = p - k; Q[y] = P[max(0, k)] * (1 - q) + P[min(len(P) - 1, k + 1)] * q
    y0, y1 = y3['carved']; m = int(round(w / ((y1 - y0) * 1.0))); W = w / float(m); A = M.Art(S, [(0, 0, 0)] * S.n, [0.0] * S.n); u = (y1 - y0) / 10.0; path = [(0, 8), (0, 2), (8, 2), (8, 6.4), (4.6, 6.4), (4.6, 4.4)]
    for i in range(-1, m + 1): k = W / 10.0; A.line([(i * W + (x + .8) * k, y0 + (y + .2) * u) for x, y in path], u * 1.15, (0, 0, 0), 1.0); A.line([(i * W - 9.2 * k + 10 * k, y0 + 8.2 * u), ((i + 1) * W + .8 * k, y0 + 8.2 * u)], u * 1.15, (0, 0, 0), 1.0)
    fret = A.done(0)[1]; soft = S.smooth(fret, 2)
    for j in range(S.n): y = j // w; T[j] += (Q.get(y, 0.0) - .36 * fret[j] + .22 * max(0, soft[j] - fret[j]) + .15 * (f[j] - .5) + .18 * (g[j] - .5) - .28 * c[j] - .16 * M._step(.85, .95, pit[j])) * M._step(0, 2, D[j]) + .11 * (z[j] - .5)
    T = S.crisp(T, 2, .3); L = M.tones(pal['stone'], pal['stone_dark'], pal['stone_light']); px = M.coat(T, L, I, _hues(K, L, pal['warm'], pal['cool'], .28)); px = _moss(M, S, px, T, D, a['moss'], pal['moss']); return {'image': M.image(w, h, M.drift(S, px, pal['warm'], pal['cool'], .14)), 'height': M.grey(w, h, T)}


@tiling('trim_metal', 'wrought iron in strips: plate (riveted), strap, bar (round), edge, ornament (scrolls), grid; rust 0 to 1', {'rust': .3}, {'iron': '#6a6865', 'iron_dark': '#26262a', 'iron_light': '#b0aca2', 'rust': '#7a4f38', 'warm': '#7e6450', 'cool': '#5c6878'}, 'trim', tint=('metal',), size=(256, 128), grain='u')
def _trim_metal(w, h, R, pal, a):
    M, S = _sheet(w, h, R); at = lambda b, p=.5: _band(S, 'trim_metal', b, p); B = []
    for b, lo, hi in (('plate', 60, 68), ('strap', 0, 0), ('bar', 0, 0), ('edge', 0, 0), ('ornament', 0, 0), ('grid', 0, 0)): B += _runs(R, w, *at(b), lo, hi)
    K = _own(R, len(B), .05, .05); G = S.pieces([(M.box(*b), 1.0) for b in B], .25, 16); D, I, X, Y = G; f, g, st, z = S.noise(w / 12, h / 12, 3, .65), S.noise(w / 4, h / 4, 2), S.noise(5, 4, 3, .7), S.grit(); T = _face(S, G, K, 30, .50, 1.0, .18, 1.2, .10); b0, b1 = at('bar', 0); g0, g1 = at('grid', 0)
    for j in range(S.n):
        y = j // w + .5; x = j % w + .5
        if b0 <= y < b1: q = (y - (b0 + b1) / 2) / (b1 - b0) * 2; T[j] = .16 + .66 * max(0, 1 - q * q) ** .8
        elif g0 <= y < g1: q = (g1 - g0) / 2.0; o = min(abs((x + y) % q - q / 2), abs((x - y) % q - q / 2)); T[j] = .10 + .62 * M._step(2.3, .5, o) if D[j] > 2 else T[j]
        T[j] += .30 * (f[j] - .5) + .22 * (g[j] - .5) + .09 * (z[j] - .5)
    A = M.Art(S, [(int(255 * M._clip(t)),) * 3 for t in T], T); at0 = lambda x, y: (x, y)
    def rivet(x, y, r=1.7):
        for ox in (-w, 0, w):
            if -4 < x + ox < w + 4: A.dot((x + ox, y), r + 1.0, (22,) * 3); A.dot((x + ox, y), r, (150,) * 3); A.dot((x + ox, y), r * .5, (228,) * 3)
    p0, p1 = at('plate', 0)
    for x0, _, x1, _ in B[:-5]:
        for y in (p0 + 4.5, p1 - 4.5): [rivet(x0 + (x1 - x0) * (i + .5) / 5, y) for i in range(5)]
    s0, s1 = at('strap', 0); [rivet((i + .5) * w / 8.0, (s0 + s1) / 2, 2.2) for i in range(8)]; o0, o1 = at('ornament', 0); mid = (o0 + o1) / 2; H = (o1 - o0) / 2 - 2; m = int(round(w / (2.6 * H))); W = w / float(m)
    for i in range(-1, m + 1):
        sg = 1 if i % 2 else -1; C = [(i * W + W * .5 + math.cos(q * .33 + math.pi) * H * (1 - q / 19.0) * .95, mid + sg * math.sin(q * .33 + math.pi) * H * (1 - q / 19.0) * .95) for q in range(17)]; J = [((i - .55 + q / 6.0) * W, mid - sg * H * .55 * math.sin(q / 6.0 * 3.1416)) for q in range(7)]
        for P in (J, C): A.line(P, 3.6, (16,) * 3); A.line(P, 2.0, (170,) * 3)
        A.dot((i * W + W * .5, mid), 1.6, (205,) * 3)
    px, _ = A.done(30); T = [p[0] / 255.0 for p in px]; L = M.tones(pal['iron'], pal['iron_dark'], pal['iron_light']); px = M.coat(T, L, I, _hues(K, L, pal['warm'], pal['cool'], .3)); u = a['rust']; mask = [M._step(1.0 - u, 1.18 - u, .5 + (p - .5) * 1.1 + .35 * (q - .5)) for p, q in zip(st, g)]
    px = M.lay(px, [.85 * k for k in mask], M.coat([.12 + .8 * t + .3 * (q - .5) for t, q in zip(T, g)], M.tones(pal['rust']))); return {'image': M.image(w, h, M.drift(S, px, pal['warm'], pal['cool'], .12)), 'tint': M.masks(w, h, [1 - .85 * k for k in mask]), 'height': M.grey(w, h, T)}


# ------------------------------------------------------------------ glazed tile and screens
GLAZE = {'glaze': '#2f6f86', 'glaze2': '#b58a3c', 'ground': '#d8d0b8', 'line': '#3b352c', 'warm': '#a89870', 'cool': '#6c8c98'}


def _glazed(M, S, pal, shapes, joints, worn, R):
    """shapes: [(corners, 'glaze' / 'glaze2' / 'ground')] over a pale ground, each with a dark line round it; joints: the square tiles they are painted on (sideways, down), pixels"""
    w, h = S.w, S.h; A, C = M.Art(S, [pal['ground']] * S.n, [.6] * S.n), M.Art(S, [(0, 0, 0)] * S.n, [0.0] * S.n)
    for P, c in shapes:
        k = R.uniform(-.13, .13); col = M._mix(pal[c], (255, 250, 235) if k > 0 else (0, 0, 10), abs(k)); m = {'glaze': (255, 0, 0), 'glaze2': (0, 255, 0)}.get(c, (0, 0, 0)); xs, ys = [p[0] for p in P], [p[1] for p in P]
        for ox in (-w, 0, w):
            for oy in (-h, 0, h):
                if max(xs) + ox > -2 and min(xs) + ox < w + 2 and max(ys) + oy > -2 and min(ys) + oy < h + 2: Q = [(x + ox, y + oy) for x, y in P]; A.poly(Q, col, .7); A.line(Q + Q[:2], .75, pal['line'], .3); C.poly(Q, m, 1); C.line(Q + Q[:2], .75, (0, 0, 0), 0)
    px, H = A.done(20); mk, _ = C.done(0); tone = [R.uniform(-.09, .09) for _ in range(4096)]; f, g, z, gone = S.noise(w / 9, h / 9, 3, .7), S.noise(w / 3, h / 3, 2), S.grit(), S.noise(w / 12, h / 12, 4, .7); cr = S.cracks(20 * worn, w * .06, .7); out, T, r, gr = [], [], [], []; jx, jy = joints; clay = M.tones((150, 112, 84))
    for j, p in enumerate(px):
        x, y = j % w + .5, j // w + .5; e = min(x % jx, jx - x % jx, y % jy, jy - y % jy); k = tone[(int(x / jx) + 61 * int(y / jy)) % 4096] + .34 * (f[j] - .5) + .10 * (z[j] - .5) + .10 * max(0, 1 - abs(e - 1.8) / 1.2) - .5 * M._step(1.05, .2, e) - .32 * cr[j]; lost = M._step(1.02 - .42 * worn, .98 - .42 * worn + .08, gone[j] + .10 * M._step(3, 0, e))
        q = tuple(max(0, min(255, int(c * (1 + k) + .5))) for c in p); out.append(M._mix(q, clay[int(255 * M._clip(.5 + .8 * (g[j] - .5) + .4 * (z[j] - .5)))], lost)); T.append(.6 + .5 * k - .3 * lost); r.append(mk[j][0] / 255.0 * (1 - lost)); gr.append(mk[j][1] / 255.0 * (1 - lost))
    return {'image': M.image(w, h, M.drift(S, out, pal['warm'], pal['cool'], .10)), 'tint': M.masks(w, h, r, gr), 'height': M.grey(w, h, T)}


def _star(x, y, r, q, n=8, turn=0.0): return [(x + math.cos(turn + i * math.pi / n) * (r if i % 2 == 0 else q), y + math.sin(turn + i * math.pi / n) * (r if i % 2 == 0 else q)) for i in range(2 * n)]


@tiling('glazed_tile', 'glazed wall tiles, eight-pointed stars and crosses; stars: how many across; worn 0 to 1: crazed, glaze lost', {'stars': 8, 'worn': .3}, GLAZE, 'glaze', tint=('glaze', 'glaze2'), size=(256, 256), tile_m=4.0)
def _glazed_tile(w, h, R, pal, a):
    M, S = _sheet(w, h, R); n = max(2, int(a['stars'])) // 2 * 2; W = w / float(n); P = []; r = W * .5
    for i in range(n):
        for j in range(n):
            x, y = (i + .5) * W, (j + .5) * W; o = (i + j) % 2; P.append((_star(x, y, r, r * .765), 'glaze' if o else 'ground')); P.append((_star(x, y, r * .50, r * .383), 'glaze2' if o else 'glaze')); c = [(x + W / 2 + a * r * .46, y + W / 2 + b * r * .46) for a, b in ((0, -1), (1, 0), (0, 1), (-1, 0))]; P.append((c, 'glaze2'))
    return _glazed(M, S, pal, P, (W, W), a['worn'], R)


@tiling('glazed_bands', 'glazed tile in strips: stars, chevron, diamonds, wave (stepped), line; worn 0 to 1', {'worn': .3}, GLAZE, 'glaze', tint=('glaze', 'glaze2'), size=(256, 128), grain='u')
def _glazed_bands(w, h, R, pal, a):
    M, S = _sheet(w, h, R); P = []; at = lambda b: _band(S, 'glazed_bands', b, 0)
    y0, y1 = at('stars'); H = y1 - y0; m = int(round(w / H / 2) * 2); W = w / float(m); P += [(M.box(-4, y0, w + 4, y1), 'ground')]
    for i in range(m): x, y = (i + .5) * W, (y0 + y1) / 2; k = i % 2; P += [(_star(x, y, H * .42, H * .32), 'glaze' if k else 'glaze2'), (_star(x, y, H * .22, H * .165), 'ground')]; P += [([(x + W / 2, y0 + H * s), (x + W / 2 + H * .13, y0 + H * (s + .13 * d)), (x + W / 2, y0 + H * (s + .26 * d)), (x + W / 2 - H * .13, y0 + H * (s + .13 * d))], 'glaze') for s, d in ((.04, 1), (.96, -1))]
    y0, y1 = at('chevron'); H = y1 - y0; m = 2 * int(round(w / H / 1.0 / 2)); W = w / float(m); P += [(M.box(-4, y0, w + 4, y1), 'ground')] + [([(i * W + k * W / 2, y0 + 1.2), (i * W + (k + .55) * W / 2, y0 + 1.2), (i * W + (k + 1.55) * W / 2, (y0 + y1) / 2), (i * W + (k + .55) * W / 2, y1 - 1.2), (i * W + k * W / 2, y1 - 1.2), (i * W + (k + 1) * W / 2, (y0 + y1) / 2)], ('glaze', 'glaze2')[k]) for i in range(m) for k in (0, 1)]
    y0, y1 = at('diamonds'); H = y1 - y0; m = int(round(w / H / 1.0)); W = w / float(m); P += [(M.box(-4, y0, w + 4, y1), 'glaze')]
    for i in range(m): x, y = (i + .5) * W, (y0 + y1) / 2; P += [([(x, y - H * q), (x + W * q, y), (x, y + H * q), (x - W * q, y)], c) for q, c in ((.44, 'ground'), (.22, 'glaze2'))]
    y0, y1 = at('wave'); H = y1 - y0; m = int(round(w / H / 1.35)); W = w / float(m); P += [(M.box(-4, y0, w + 4, y1), 'ground')] + [([((i + x) * W, y0 + 1 + (H - 2) * y) for x, y in ((0, 1), (0, .75), (.15, .75), (.15, .5), (.3, .5), (.3, .25), (.42, .25), (.42, 0), (.58, 0), (.58, .25), (.7, .25), (.7, .5), (.85, .5), (.85, .75), (1, .75), (1, 1))], 'glaze2' if i % 2 else 'glaze') for i in range(m)]
    y0, y1 = at('line'); P += [(M.box(-4, y0, w + 4, y1), 'glaze2'), (M.box(-4, y0 + 2.4, w + 4, y1 - 2.4), 'glaze')]; return _glazed(M, S, pal, P, (w / 16.0, 999), a['worn'], R)


@tiling('paper_screen', 'paper on a wooden lattice, panels 1 m wide between stiles; torn 0 to 1', {'panels': 2, 'cols': 3, 'rows': 5, 'torn': 0}, {'paper': '#d6cbac', 'paper_dark': '#9a8a66', 'wood': '#4f3b2a', 'wood_dark': '#20160f', 'wood_light': '#7d6248', 'warm': '#c09a5c', 'cool': '#a8ac98'}, 'screen', tint=('paper', 'wood'), size=(128, 128), tile_m=2.0)
def _paper_screen(w, h, R, pal, a):
    M, S = _sheet(w, h, R); f, g, z, st = S.noise(w / 3, h / 14, 2), S.noise(w / 14, h / 3, 2), S.grit(), S.noise(4, None, 3, .6); m = max(1, int(a['panels'])); W = w / float(m); c, n = max(1, int(a['cols'])), max(1, int(a['rows'])); fib = S.cracks(40, w * .10, .4, .3, 0); own = [R.uniform(-.05, .05) for _ in range(4096)]; T, share = [], []; stile, bar = max(2.0, W * .055), max(1.1, W * .022)
    for j in range(S.n):
        x, y = j % w + .5, j // w + .5; p = int(x / W); u = x % W; e = min(u, W - u); q = (W - 2 * stile) / c; v = (u - stile) % q if e > stile else 0; b = min(v, q - v); r = min(y % (h / n), h / n - y % (h / n)); d = max(stile - e, bar - b if e > stile else -9, bar - r); own_i = own[(int((u - stile) / q) + 7 * int(y / h * n) + 91 * p) % 4096]; k = M._step(-.5, .5, d); share.append(k); sh = M._step(-3.2, 0, d) * (1 - k)
        T.append(k * (.42 + .30 * (g[j] - .5) + .20 * M._step(1.6, .2, abs(d - 1)) + .10 * (z[j] - .5)) + (1 - k) * (.70 + own_i + .16 * (f[j] - .5) + .22 * (st[j] - .5) + .07 * (z[j] - .5) - .13 * fib[j] - .30 * sh))
    paper = M.coat(T, M.ramp(M._mix(pal['paper_dark'], (30, 20, 10), .6), pal['paper_dark'], pal['paper'], M._mix(pal['paper'], (255, 252, 240), .5))); wood = M.coat(T, M.tones(pal['wood'], pal['wood_dark'], pal['wood_light'])); px = [M._mix(p, q, k) for p, q, k in zip(paper, wood, share)]; hole = [0.0] * S.n
    if a['torn'] > 0: n1 = S.noise(6, None, 4, .7); q = .92 - .42 * a['torn']; hole = [M._step(q, q + .03, v) * (1 - k) for v, k in zip(n1, share)]; lip = S.smooth(hole, 2); px = M.lay(px, [min(1, 2 * o) * (1 - h0) * (1 - k) * .5 for o, h0, k in zip(lip, hole, share)], M._mix(pal['paper'], (255, 255, 255), .4)); px = M.lay(px, hole, (26, 21, 17))
    return {'image': M.image(w, h, M.drift(S, px, pal['warm'], pal['cool'], .10)), 'tint': M.masks(w, h, [(1 - k) * (1 - q) for k, q in zip(share, hole)], share), 'height': M.grey(w, h, [.35 + .5 * k - .3 * q for k, q in zip(share, hole)])}


@tiling('lattice', 'an open wooden screen, clear between the bars; star 1: eight-pointed openings, 0: a plain slanted grid', {'cells': 4, 'star': 1, 'bar': .11}, {'wood': '#6b4f36', 'wood_dark': '#2a1d13', 'wood_light': '#a08260', 'warm': '#8a5c34', 'cool': '#6e6c60'}, 'screen', tint=('wood',), size=(128, 128), tile_m=1.0, cut=True)
def _lattice(w, h, R, pal, a):
    M, S = _sheet(w, h, R); n = max(1, int(a['cells'])); W = w / float(n); q = a['bar'] * W; A = M.Art(S, [(0, 0, 0)] * S.n, [0.0] * S.n); f, g, z = S.noise(w / 4, h / 4, 2), S.noise(w / 10, h / 10, 2), S.grit(); L = M.tones(pal['wood'], pal['wood_dark'], pal['wood_light'])
    def bar(p, r): A.line([p, r], q, (255, 0, 0), 1.0)
    for i in range(-1, n + 1):
        for j in range(-1, n + 1):
            x, y = i * W, j * W
            if a['star'] >= .5:
                P = _star(x + W / 2, y + W / 2, W * .50, W * .3825); [bar(p, r) for p, r in zip(P, P[1:] + P[:1])]
            else: bar((x, y), (x + W, y + W)); bar((x + W, y), (x, y + W))
    _, H = A.done(0); B = S.smooth(H, 1); T = [.30 + .34 * k + .36 * (p - .5) + .22 * (r - .5) + .10 * (s - .5) for k, p, r, s in zip(B, f, g, z)]; im = M.image(w, h, M.drift(S, M.coat(T, L), pal['warm'], pal['cool'], .2)); im.putalpha(M.grey(w, h, [M._step(.22, .70, v) for v in H])); return {'image': im, 'tint': M.masks(w, h, 1.0), 'height': M.grey(w, h, H)}


@tiling('window_glass', 'glass from outside by day: dark, each pane set a little askew, here and there one that has the sky in it; bars of lead (wide .1: of wood). cols, rows: panes in the picture, which a leaf with "panes" fits to its opening; lit 0 to 1: how many have a lamp behind them',
        {'cols': 4, 'rows': 4, 'bar': .07, 'sky': .22, 'lit': 0}, {'glass': '#2c383c', 'glass_dark': '#141a1d', 'sheen': '#83959a', 'lamp': '#d29a4a', 'came': '#6e6c64', 'came_dark': '#2b2a27', 'warm': '#5a5440', 'cool': '#3c5058'}, 'window', tint=('glass', 'frame'), size=(128, 128), tile_m=1.6)
def _window_glass(w, h, R, pal, a):
    M, S = _sheet(w, h, R); c, n = max(1, int(a['cols'])), max(1, int(a['rows'])); W, H = w / float(c), h / float(n); f, g, z = S.noise(c * 2, n * 2, 2, .5), S.noise(w / 6, h / 6, 2), S.grit(); order = list(range(c * n)); R.shuffle(order); sky = set(order[:int(round(a['sky'] * c * n))]); lit = set(order[::-1][:int(round(a['lit'] * c * n))]); own = _own(R, c * n, .10, .5); half = max(.9, a['bar'] * W / 2)
    G_, B, L = M.ramp(M._mix(pal['glass_dark'], (0, 0, 0), .3), pal['glass_dark'], pal['glass'], pal['sheen'], M._mix(pal['sheen'], (240, 246, 246), .3)), M.tones(pal['came'], pal['came_dark']), M.ramp(M._mix(pal['lamp'], (40, 16, 4), .75), pal['lamp'], M._mix(pal['lamp'], (255, 240, 200), .6)); px, T, glass = [], [], []
    for j in range(S.n):
        x, y = j % w + .5, j // w + .5; i, k = int(x / W), int(y / H); u, v = x - i * W, y - k * H; e = min(u, W - u, v, H - v); q = k * c + i; t, an, l, _, _ = own[q]; bar = M._step(half + .45, half - .45, e)
        lean = ((u - W / 2) * math.cos(an) + (v - H / 2) * math.sin(an)) / W * l; tone = .32 + t + .5 * lean + .20 * (f[j] - .5) + .07 * (g[j] - .5) + (.32 + .3 * lean if q in sky else 0) - .14 * M._step(half + 2.6, half, e)
        p = L[int(255 * M._clip(.58 + 1.2 * t + .4 * (f[j] - .5) - .22 * M._step(half + 3, half, e)))] if q in lit else G_[int(255 * M._clip(tone))]; b = .56 + .20 * M._step(half, 0, e) + .2 * (z[j] - .5); px.append(M._mix(p, B[int(255 * M._clip(b))], bar)); glass.append((1 - bar) * (q not in lit)); T.append(.3 + .4 * bar)
    return {'image': M.image(w, h, px), 'tint': M.masks(w, h, glass, [M._step(half + .45, half - .45, min(j % w + .5 - int((j % w + .5) / W) * W, W - (j % w + .5) + int((j % w + .5) / W) * W, j // w + .5 - int((j // w + .5) / H) * H, H - (j // w + .5) + int((j // w + .5) / H) * H)) for j in range(S.n)]), 'height': M.grey(w, h, T)}


# ------------------------------------------------------------------ cloth (the others are in mat_object.py)
@motif('plain_weave', 'cloth of thick yarn, over and under, each thread a little lighter or darker than the next', {'threads': 32, 'uneven': 0.5}, size=(128, 128), tile_m=0.5,
       colours={'cloth': '#a39a88', 'cloth_dark': '#4d463c'}, tint=('fabric',), cls='cloth', target={'contrast': (.10, .46), 'seam_u': (0, 1.3), 'seam_v': (0, 1.3)})
def _plain_weave(w, h, R, pal, a):
    from PIL import Image
    from lowpoly import scn_textures as T
    n = max(2, min(int(a['threads']) // 2 * 2, min(w, h) // 4)); warp, weft = ([R.uniform(-1, 1) for _ in range(n)] for _ in 'ab'); slub = T._noise(R, w, h, n, n, 2); slow = T._noise(R, w, h, 3, 3, 2); tone = []
    for y in range(h):
        for x in range(w):
            u, v = (x + .5) * n / w, (y + .5) * n / h; i, j = int(u), int(v); up = (i + j) % 2; s, c = (v % 1, u % 1) if up else (u % 1, v % 1)            # s: along the thread on top, c: across it
            k = y * w + x; tone.append(.60 - .55 * (2 * c - 1) ** 4 - .26 * (2 * s - 1) ** 2 + .16 * a['uneven'] * (warp[i] if up else weft[j]) + .22 * (slub[k] - .5) + .10 * (slow[k] - .5))
    im = T._image(w, h, T._level(tone, .30, .84), T._ramp([T._mix(pal['cloth_dark'], (0, 0, 0), .3), pal['cloth_dark'], pal['cloth'], T._mix(pal['cloth'], (255, 250, 236), .35)]))
    return {'image': im, 'tint': Image.new('RGB', (w, h), (255, 0, 0)), 'height': None}

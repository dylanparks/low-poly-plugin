"""The effect sprites: every one made from a formula and seeded noise, none from a picture. Needs Pillow.

THE INTERFACE (fx_render, fx_metrics, `lp fx check`, `lp fx export` and `lp fx-textures` use only this)
  SPRITES = {id: {"size": n | [w, h],     pixels, powers of two: 64 by default, 128 for big soft shapes, 256 for rings, shafts and strands
                  "class": "energy" | "flame" | "matter" | "mask",
                           energy: soft and rimless, 0 on the quad's border; flame: a solid body with a feather and painted structure, 0 on the border;
                           matter: covers (alpha blend), the shape in alpha and its painted shading in a grey RGB; mask: strips, strands, signs
                  "tiles": [u, v],         true where the image must repeat without a seam
                  "grey": True,            no baked colour: one sprite serves every element (always so here)
                  "about": "...",
                  "hard": True,            only on chips, leaves and petals: a crisp outline (judged: soft <= 0.25)
                  "big": True,             only where 256 is right
                  "flipbook": {cols, rows, frames, fps},     only on a sheet of frames: what the layer's own "flipbook" should say
                  "target": {measure: [lo, hi]}}}            judged by check(); what each measure is: see measure()
  make(id, size=None, seed=0) -> Pillow RGBA image, straight alpha. Raises KeyError on an unknown id. Another seed is another drawing of the same kind.
  write_all(out) -> [paths]                <out>/<id>.png for every sprite
  measure(image or path) -> dict           a sprite in numbers; the same function made the targets
  check(folder=None, ids=None, seed=0) -> [[id, measure, value, lo, hi, ok], ...]       the self-check (`lp fx-textures <out> --check`)

Conventions: energy sprites have RGB = alpha, so they work under every blend: `add` draws T.rgb * T.a, the square of the profile (a tighter
core), and `add_hot` draws T.rgb. A flame's RGB is alpha times its inner structure. Strips run v = 0 (top row, bright) to v = 1. trail: u = 0
(tail) to u = 1 (head). streak, drop, leaf: the TOP leads (align "velocity" puts the image's top in front), so a drop's round end is up.

WHY THEY ARE NOT CLEAN MATHS. A perfect falloff reads as a computer's. Hand-made game sprites are uneven round the circle, mottled inside
and never quite centred, so each shape here is bent by low noise (big lumps, few octaves), and matter carries painted light and dark. The
targets are the ranges measured over FAMILIES of effect textures of the measured games (three to nine textures a family), never one texture;
where the plugin's own rule is stricter (nothing on the border) the rule wins. Shapes with too few of their own kind to make
a family (streak, petal, drop, cracks, strip_flame, flame_sheet) have ranges set by judgement round the nearest one."""
import functools, math, os, random, sys

if __name__ == '__main__' or 'lowpoly' not in sys.modules: sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TAU = 2 * math.pi


def _s(size, cls, about, target=None, tiles=(False, False), **k): return dict({'size': size, 'class': cls, 'about': about, 'tiles': list(tiles), 'grey': True, 'target': target or {}}, **k)
E0, U = [0, .02], (True, False)
SPRITES = {
    # light: add or add_hot
    'spark_star': _s(64, 'energy', 'the general spark and flash: a star glow, four long rays and four short', {'r50': [.15, .40], 'r10': [.35, .70], 'soft': [.95, 1], 'edge': E0, 'uneven': [.11, .44]}),
    'glow': _s(128, 'energy', 'a soft round light, near-linear falloff: cores, auras, lit ground', {'r50': [.40, .65], 'r10': [.70, .84], 'soft': [.95, 1], 'edge': E0, 'uneven': [.02, .14]}),
    'halo': _s(128, 'energy', 'a small bright centre in a wide dim halo: the light round a candle, an orb', {'halo50': [.28, .45], 'r10': [.70, .85], 'soft': [.95, 1], 'edge': E0, 'uneven': [.01, .12]}),
    'dot': _s(32, 'energy', 'a pin-point: embers, motes, snow, droplets of light', {'r50': [.12, .30], 'r10': [.30, .52], 'soft': [.90, 1], 'edge': E0, 'uneven': [.05, .41]}),
    'cross': _s(128, 'energy', 'thin four-point spikes: a glint', {'r50': [.18, .36], 'r10': [.34, .63], 'soft': [.76, 1], 'edge': E0, 'uneven': [.85, 1.55]}),
    'crystal6': _s(64, 'energy', 'six barbed arms: frost', {'r50': [.45, .88], 'r10': [.75, .97], 'soft': [.65, 1], 'edge': E0, 'uneven': [.50, .80]}),
    'ring': _s(256, 'energy', 'a soft band at 0.81 of the radius: a clean wave', {'ring': [.64, .88], 'ring_w': [.06, .26], 'hollow': [0, .02], 'soft': [.95, 1], 'edge': E0, 'uneven': [.04, .31]}, big=True),
    'ring_burst': _s(256, 'energy', 'a torn ring of outward streaks: a blast wave', {'ring': [.70, .87], 'ring_w': [.13, .44], 'hollow': [0, .02], 'soft': [.90, 1], 'edge': E0, 'uneven': [.08, .30]}, big=True),
    'wave': _s(256, 'energy', 'a wide torn ring, filled inward with fibres: a blast or a cast running out over the ground', {'ring': [.66, .84], 'ring_w': [.20, .50], 'hollow': [0, .03], 'soft': [.95, 1], 'edge': E0, 'uneven': [.08, .34]}, big=True),
    'rays': _s(256, 'energy', 'some thirty thin uneven rays from a hot middle: the first tenth of a second of a blast', {'r50': [.08, .30], 'r10': [.30, .75], 'soft': [.95, 1], 'edge': E0, 'uneven': [.28, 1.3]}, big=True),
    'ring_dots': _s(64, 'energy', 'eight dots in a ring: a charm, a charge', {'ring': [.72, .85], 'ring_w': [.05, .22], 'hollow': [0, .02], 'edge': E0, 'uneven': [.65, 1.10]}),
    'streak': _s([32, 128], 'energy', 'a needle of light, its head up: fast sparks, rain, speed lines (align velocity)', {'v_w': [.20, .60], 'u_w': [.08, .30], 'soft': [.90, 1], 'edge': E0}),
    'arc': _s(128, 'energy', 'a slash: a crescent, sharp outside and feathered in, thin at both ends', {'v_w': [.15, .30], 'fill': [.15, .39], 'soft': [.85, 1], 'edge': E0}),
    'swirl': _s(128, 'energy', 'spiral arms round a bright eye: vortex, portal, summoning (spin it)', {'r50': [.20, .55], 'r10': [.76, .98], 'soft': [.82, 1], 'edge': E0, 'uneven': [.13, .62]}),
    'specks': _s(128, 'energy', 'a cloud of some 700 points: many sparkles for one sprite', {'r50': [.30, .60], 'r10': [.70, .97], 'soft': [.95, 1], 'edge': E0, 'uneven': [.20, .54], 'grain': [.09, .22]}),
    # fire: add (or alpha, tinted)
    'flame': _s(128, 'flame', 'a fire blob: solid to 0.55, a lumpy feather, painted inside: fireballs, trails of fire', {'r50': [.66, .71], 'r10': [.84, .91], 'soft': [.64, 1], 'edge': E0, 'uneven': [.12, .20], 'shade': [.24, .50]}),
    'tongue': _s(128, 'flame', 'one licking flame, upright, narrow and faded at the foot: torches, burning things', {'r50': [.38, .66], 'r10': [.68, .93], 'soft': [.85, 1], 'edge': E0, 'uneven': [.33, .89], 'shade': [.33, .48]}),
    'teardrop': _s([64, 128], 'flame', 'one plain flame, round below and pointed above, its foot faded: candles, lamps, the body of a torch', {'edge': E0, 'soft': [.85, 1], 'shade': [.20, .60], 'fill': [.20, .55]}),
    'flame_sheet': _s([256, 128], 'flame', 'the licking flame in eight frames that loop', {'edge': E0, 'soft': [.80, 1], 'shade': [.25, .60]}, flipbook={'cols': 4, 'rows': 2, 'frames': 8, 'fps': 10}),
    # matter: alpha
    'mist': _s(128, 'matter', 'a bank of pale vapour, lumpy and wider than tall: fog, breath, magic haze', {'r50': [.41, .74], 'r10': [.80, .95], 'soft': [.98, 1], 'edge': E0, 'uneven': [.20, .33], 'grain': [.02, .065], 'shade': [0, .10]}),
    'mist_2': _s(128, 'matter', 'a second vapour, more torn: mix with mist', {'r50': [.41, .74], 'r10': [.80, .95], 'soft': [.98, 1], 'edge': E0, 'uneven': [.20, .33], 'grain': [.02, .065], 'shade': [0, .10]}),
    'dust': _s(64, 'matter', 'thin, even and pale: ground haze, made by forty of them', {'r50': [.50, .83], 'r10': [.80, 1], 'soft': [.98, 1], 'edge': E0, 'uneven': [.05, .33], 'grain': [.01, .065], 'shade': [.02, .20]}),
    'smoke': _s(64, 'matter', 'an uneven billowing puff with painted folds: smoke, dust', {'r50': [.52, .83], 'r10': [.90, 1], 'soft': [.93, 1], 'edge': [0, .05], 'uneven': [.05, .24], 'grain': [.015, .045], 'shade': [.06, .34]}),
    'smoke_2': _s(64, 'matter', 'a second puff', {'r50': [.52, .83], 'r10': [.90, 1], 'soft': [.93, 1], 'edge': [0, .05], 'uneven': [.05, .24], 'grain': [.015, .045], 'shade': [.06, .34]}),
    'smoke_3': _s(64, 'matter', 'a third puff, lopsided and thinner: the old smoke of a plume', {'r50': [.52, .83], 'r10': [.90, 1], 'soft': [.93, 1], 'edge': [0, .05], 'uneven': [.05, .24], 'grain': [.015, .045], 'shade': [.06, .34]}),
    'fleck': _s(32, 'matter', 'a chip of stone or wood with lit and dark facets', {'r50': [.72, .90], 'r10': [.80, 1], 'soft': [0, .20], 'shade': [.20, .40]}, hard=True),
    'leaf': _s(64, 'matter', 'a leaf with a rib, its stalk down', {'soft': [0, .25], 'fill': [.14, .47], 'shade': [.08, .38]}, hard=True),
    'petal': _s(32, 'matter', 'a petal or a scale', {'soft': [0, .25], 'fill': [.14, .55], 'shade': [.08, .28]}, hard=True),
    'drop': _s([32, 64], 'matter', 'a falling drop, round end leading (up), a thin tail', {'soft': [.40, .90], 'fill': [.20, .55], 'edge': E0, 'shade': [.05, .35]}),
    'splat': _s(64, 'matter', 'a wet burst with fingers and thrown drops: water, blood, slime', {'r50': [.41, .65], 'r10': [.86, .93], 'soft': [.65, .99], 'edge': E0, 'uneven': [.25, 1.1], 'shade': [.15, .52]}),
    'scorch': _s(128, 'matter', 'a burnt patch with a streaked rim: a mark on the ground', {'r50': [.55, .90], 'r10': [.90, 1], 'soft': [.88, 1], 'edge': E0, 'uneven': [.09, .63], 'shade': [.10, .86]}),
    'cracks': _s(128, 'matter', 'cracks running out from a blow: a mark on the ground', {'r10': [.75, 1], 'soft': [.70, 1], 'edge': E0, 'uneven': [.50, 1.6]}),
    # masks
    'strip': _s(64, 'mask', 'bright near the top row (feathered over the first eighth), streaked, fading down: walls of light, waves on the ground', {'top': [0, .20], 'bottom': [0, .02], 'v_w': [.24, .45], 'streak': [.05, .19], 'seam': [0, 1.2]}, U),
    'strip_flame': _s([128, 64], 'mask', 'flames licking down from a feathered top: fire walls and burning rings', {'top': [0, .20], 'bottom': [0, .02], 'v_w': [.20, .55], 'streak': [.05, .40], 'seam': [0, 1.2]}, U),
    'shafts': _s([256, 128], 'mask', 'light shafts of uneven width, fading down', {'top': [.55, .66], 'bottom': [0, .02], 'columns': [9, 24], 'streak': [.50, .77], 'seam': [0, 1.2]}, U, big=True),
    'beam': _s([256, 128], 'mask', 'light shafts fading at both ends: hanging in the air', {'top': [0, .02], 'bottom': [0, .02], 'columns': [6, 24], 'v_w': [.60, .81], 'streak': [.50, .77], 'seam': [0, 1.2]}, U, big=True),
    'band': _s(64, 'mask', 'a soft line along u: beams, rays, plain ribbons', {'v_w': [.44, .74], 'top': [0, .02], 'bottom': [0, .02], 'streak': [0, .10], 'seam': [0, 1.2]}, U),
    'trail': _s([128, 64], 'mask', 'a blade or arrow trail: streaked fingers fading to the tail', {'u50': [.48, .64], 'left': [0, .08], 'right': [.80, 1], 'top': [0, .02], 'bottom': [0, .02]}),
    'bolt': _s([256, 64], 'mask', 'a lightning strand with side forks, glow and all: along a beam', {'v_w': [.025, .36], 'fill': [.11, .50], 'soft': [.73, .99], 'streak': [.10, .41], 'top': [0, .02], 'bottom': [0, .035], 'seam': [0, 1.5]}, U, big=True),
    'lava': _s(128, 'mask', 'boiling crust in hard patches of three values: the skin of a fireball (kind shell)', {'shade': [.45, .80], 'seam': [0, 1.5], 'seam_v': [0, 1.5]}, (True, True)),
    'web': _s(128, 'mask', 'a net of bright veins: shields, charged skin, light under water', {'fill': [.45, .90], 'soft': [.70, 1], 'grain': [.07, .265], 'seam': [0, 1.5], 'seam_v': [0, 1.5]}, (True, True)),
    'rune_ring': _s(256, 'mask', "two thin rings with twelve of the plugin's own abstract marks between: magic circles", {'ring': [.64, .98], 'ring_w': [.01, .15], 'hollow': [0, .05], 'soft': [.67, 1], 'edge': E0, 'uneven': [.15, .76], 'fill': [.14, .46]}, big=True),
}


# ------------------------------------------------------------------ tools
def _key(keys, r):
    for (a, x), (b, y) in zip(keys, keys[1:]):
        if r <= b: return x + (y - x) * max(0.0, r - a) / (b - a)
    return keys[-1][1]


def _clip(x): return 0.0 if x < 0 else 1.0 if x > 1 else x
def _step(a, b, x): x = _clip((x - a) / (b - a)); return x * x * (3 - 2 * x)          # 0 at a, 1 at b (a may be over b)


def _noise(R, w, h, cu, cv, octaves=3, gain=0.5, tile=(False, False)):
    """a w x h list, about 0..1 round 0.5: smooth lumps, cu x cv of them across the image, finer ones on top. tile: wraps in u, in v"""
    from PIL import Image
    tot = [0.0] * (w * h); amp = 1.0; power = 0.0
    for o in range(octaves):
        a, b = cu << o, cv << o
        if o and (2 * a > w or 2 * b > h): break
        g = [[R.random() for _ in range(a + 4)] for _ in range(b + 4)]
        if tile[0]:
            for row in g: row[:2], row[-2:] = row[a:a + 2], row[2:4]
        if tile[1]: g[:2], g[-2:] = g[b:b + 2], g[2:4]
        im = Image.new('F', (a + 4, b + 4)); im.putdata([x for row in g for x in row])
        f = im.resize((w, h), Image.BICUBIC, box=(2, 2, a + 2, b + 2)).tobytes(); f = memoryview(f).cast('f')
        tot = [t + amp * (x - 0.5) for t, x in zip(tot, f)]; power += amp * amp; amp *= gain
    k = 0.85 / math.sqrt(power); return [_clip(0.5 + k * t) for t in tot]


def _wob(R, ks, amp):
    """a smooth unevenness round the circle, -amp..amp: how far from round a hand draws"""
    c = [(k, R.random() * TAU, 0.6 + 0.4 * R.random()) for k in ks]; n = sum(q for _, _, q in c)
    return lambda a: amp / n * sum(q * math.cos(k * a + p) for k, p, q in c)


@functools.lru_cache(8)
def _grid(w, h):
    """[(x, y, r, angle)] of the pixel centres, x and y -1..1, y down"""
    out = []
    for j in range(h):
        y = (2 * j + 1.0) / h - 1
        for i in range(w): x = (2 * i + 1.0) / w - 1; out.append((x, y, math.hypot(x, y), math.atan2(y, x)))
    return out


def _rays(rays, x, y):
    """light along needles from the middle: (angle's cos, sin, length, half width, strength); they add like light does, never over 1"""
    dark = 1.0
    for c, s, L, w, k in rays:
        t = (x * c + y * s) / L
        if 0 <= t < 1: d = (y * c - x * s) / (w * (1.05 - t)); dark *= 1 - k * (1 - t) ** 1.5 * math.exp(-d * d)
    return 1 - dark


def _drawn(w, h, k, draw, blur=0):
    """a list from an ImageDraw picture made k times larger: hand-made outlines with smooth edges"""
    from PIL import Image, ImageDraw, ImageFilter
    im = Image.new('L', (w * k, h * k)); draw(ImageDraw.Draw(im), w * k, h * k)
    if blur: im = im.filter(ImageFilter.GaussianBlur(blur * k))
    return [p / 255.0 for p in im.resize((w, h), Image.BOX).tobytes()]


# ------------------------------------------------------------------ the shapes: f(w, h, R) -> alpha, or (alpha, shade)
def _star(w, h, R):
    rays = [(math.cos(a), math.sin(a), L * (0.93 + 0.12 * R.random()), W, k) for i in range(8) for a in [i * TAU / 8] for L, W, k in [(0.98, 0.085, 0.8) if i % 2 == 0 else (0.70, 0.075, 0.5)]]
    return [1 - (1 - 0.97 * _clip(1 - r / 0.92) ** 2.5) * (1 - _rays(rays, x, y)) for x, y, r, a in _grid(w, h)]


def _glow(w, h, R):
    wb, n = _wob(R, (1, 2, 3), 0.035), _noise(R, w, h, 4, 4, 2); K = [(0, 1), (.06, .98), (.19, .88), (.31, .72), (.44, .55), (.56, .40), (.69, .25), (.81, .11), (.91, .035), (1, 0), (2, 0)]
    return [_key(K, r * (1 + wb(a))) * (1 + 0.14 * (m - 0.5)) for (x, y, r, a), m in zip(_grid(w, h), n)]


def _halo(w, h, R):
    wb, n = _wob(R, (1, 2, 3), 0.05), _noise(R, w, h, 4, 4, 2); K = [(0, .47), (.10, .44), (.20, .37), (.37, .235), (.6, .12), (.8, .058), (.92, .016), (1, 0), (2, 0)]
    return [_clip(_key(K, r * (1 + wb(a))) * (1 + 0.16 * (m - 0.5)) + 0.53 * math.exp(-(r / 0.05) ** 1.3)) for (x, y, r, a), m in zip(_grid(w, h), n)]


def _dot(w, h, R):
    rays = [(math.cos(a), math.sin(a), 0.62 + 0.1 * R.random(), 0.12, 0.35) for a in (0, TAU / 4, TAU / 2, 3 * TAU / 4)]
    return [1 - (1 - _key([(0, 1), (.08, .86), (.16, .52), (.25, .26), (.4, .08), (.6, 0), (2, 0)], r)) * (1 - _rays(rays, x, y)) for x, y, r, a in _grid(w, h)]


def _cross(w, h, R):
    rays = [(math.cos(a), math.sin(a), L * (0.97 + 0.08 * R.random()), W, 1) for a, L, W in ((0, .86, .075), (TAU / 4, .97, .08), (TAU / 2, .86, .075), (3 * TAU / 4, .97, .08))]
    return [1 - (1 - _rays(rays, x, y)) * (1 - 0.94 * math.exp(-(r / 0.14) ** 1.4) - 0.035 * _clip(1 - r / 0.7) ** 2) for x, y, r, a in _grid(w, h)]


def _crystal(w, h, R):
    seg = []                                                                    # every arm and barb: x0, y0, x1, y1, half width, strength
    for k in range(6):
        a = k * TAU / 6 + TAU / 12; L = 0.86 * (0.93 + 0.12 * R.random()); c, s = math.cos(a), math.sin(a); seg.append((0, 0, c * L, s * L, 0.078, 1))
        for t, b in ((0.42, 0.20), (0.66, 0.25)):
            t += 0.05 * (R.random() - 0.5)
            for side in (-1, 1): q = a + side * 0.95; seg.append((c * L * t, s * L * t, c * L * t + b * math.cos(q), s * L * t + b * math.sin(q), 0.052, 0.85))
    n = _noise(R, w, h, 5, 5, 2); out = []
    for (x, y, r, a), m in zip(_grid(w, h), n):
        dark = 1 - 0.12 * _clip(1 - r / 0.9)
        for x0, y0, x1, y1, W, k in seg:
            dx, dy = x1 - x0, y1 - y0; t = _clip(((x - x0) * dx + (y - y0) * dy) / (dx * dx + dy * dy)); d = math.hypot(x - x0 - t * dx, y - y0 - t * dy) / (W * (1.15 - 0.5 * t))
            if d < 3: dark *= 1 - k * (1 - 0.14 * t) * math.exp(-d * d)
        out.append((1 - dark) * (0.80 + 0.36 * m))
    return out


def _ring(w, h, R):
    wb, wd, lit = _wob(R, (2, 3, 5), 0.010), _wob(R, (1, 3, 4), 0.16), _wob(R, (1, 2, 5, 9), 0.16); out = []
    for x, y, r, a in _grid(w, h):
        d = (r - 0.81 - wb(a)) / (0.077 * (1 + wd(a))); out.append((0.84 + lit(a)) * math.exp(-d * d) if abs(d) < 3 else 0.0)
    return out


def _burst(w, h, R):
    W, H = 256, 32; st, big = _noise(R, W, H, 34, 1, 2, 0.8, U), _noise(R, W, 4, 9, 1, 2, 0.6, U); wb = _wob(R, (2, 3, 5, 7), 0.022); out = []
    for x, y, r, a in _grid(w, h):
        if not 0.3 < r < 1: out.append(0.0); continue
        i = int((a / TAU + 1) * W) % W; s = st[min(H - 1, int(r * H)) * W + i]; b = big[i]; ro = 0.89 + wb(a) + 0.05 * (s - 0.5); ri = 0.42 + 0.14 * (1 - b) + 0.24 * (1 - s)
        out.append(_step(ro + 0.04, ro - 0.07, r) * _step(ri - 0.12, ro - 0.04, r) ** 1.2 * _clip(0.52 + 0.8 * (s - 0.18)) * 0.97)
    return out


def _ring_dots(w, h, R):
    dots = [(0.77 * math.cos(a), 0.77 * math.sin(a), (0.105 if k % 2 == 0 else 0.075) * (0.92 + 0.2 * R.random())) for k in range(8) for a in [k * TAU / 8 + 0.05 * (R.random() - 0.5)]]
    return [min(1.0, sum(math.exp(-((x - p) ** 2 + (y - q) ** 2) / (s * s)) for p, q, s in dots) + 0.10 * math.exp(-((r - 0.77) / 0.05) ** 2)) for x, y, r, a in _grid(w, h)]


def _streak(w, h, R):
    n = _noise(R, w, h, 2, 6, 2); out = []
    for (x, y, r, a), m in zip(_grid(w, h), n):
        t = (y + 0.94) / 1.88                                                   # 0 at the head, 1 at the tail's end
        if not 0 < t < 1: out.append(0.0); continue
        W = 0.34 * min(1.0, t / 0.10) ** 0.5 * (1 - t) ** 0.55 + 0.04; k = min(1.0, t / 0.07) * (1 - t) ** 1.35; d = abs(x) / W
        out.append(k * (0.72 * math.exp(-(2.1 * d) ** 2) + 0.32 * math.exp(-d * d)) * (0.86 + 0.28 * m))
    return out


def _arc(w, h, R):
    n = _noise(R, 8, 128, 2, 14, 3, 0.8); C, L, out = 0.16, 0.99, []                 # a circle of radius L round (0, C): its top is the blade's edge
    for x, y, r, a in _grid(w, h):
        d = L - math.hypot(x, y - C); s = math.atan2(x, C - y) / 1.32                     # d: inward from the edge; s: -1..1 along the arc
        if d < -0.03 or abs(s) >= 1: out.append(0.0); continue
        T = 0.54 * (1 - s * s) ** 0.8 * (0.88 + 0.12 * s) + 0.01; q = d / T
        if q >= 1: out.append(0.0); continue
        f = n[min(127, int(_clip(q) * 128)) * 8 + min(7, int((s + 1) * 4))]
        out.append(_step(-0.022, 0.022, d) * (1 - max(0.0, q)) ** 1.15 * _clip(0.86 + 0.8 * f * (0.3 + q)) * (1 - abs(s)) ** 0.35 * (0.85 + 0.15 * s))
    return out


def _swirl(w, h, R):
    n, f, wb = _noise(R, w, h, 5, 5, 3), _noise(R, w, h, 9, 9, 2), _wob(R, (1, 2, 3), 0.05); out = []
    for (x, y, r, a), m, g in zip(_grid(w, h), n, f):
        r *= 1 + wb(a); ph = a - 3.6 * math.log(r + 0.10) + 1.1 * (m - 0.5)
        arm = (0.5 + 0.5 * math.cos(3 * ph)) ** 2.2 + 0.40 * (0.5 + 0.5 * math.cos(5 * ph + 2)) ** 3
        out.append(_clip(0.92 * math.exp(-(r / 0.17) ** 1.5) + (0.13 + 0.80 * arm) * _clip(1.10 - r) ** 1.15 * _clip(0.45 + 1.1 * g)))
    return out


def _specks(w, h, R):
    out = [0.05 * _clip(1 - r / 0.8) for _, _, r, _ in _grid(w, h)]
    for _ in range(700):
        q, a = min(0.93, (0.05 + 0.86 * R.random() ** 0.58) * (0.62 + 0.40 * R.random())), TAU * R.random(); s = (0.010 + 0.010 * R.random() ** 3) * w / 2; k = (0.25 + 0.75 * R.random() ** 1.5) * (1.0 - 0.62 * q)
        cx, cy = (1 + q * math.cos(a)) * w / 2 - .5, (1 + q * math.sin(a)) * h / 2 - .5; e = int(3 * s + 1)
        for j in range(max(0, int(cy) - e), min(h, int(cy) + e + 2)):
            for i in range(max(0, int(cx) - e), min(w, int(cx) + e + 2)): p = j * w + i; out[p] = 1 - (1 - out[p]) * (1 - min(1.0, k) * math.exp(-((i - cx) ** 2 + (j - cy) ** 2) / (s * s)))
    return out


def _ridge(m): return 1 - abs(2 * m - 1)                                        # noise folded into veins


def _flame(w, h, R):
    wb, n, f, g = _wob(R, (3, 4, 5, 7), 0.10), _noise(R, w, h, 5, 5, 3, 0.6), _noise(R, w, h, 4, 4, 4, 0.6), _noise(R, w, h, 9, 9, 3, 0.8); A, S = [], []
    for (x, y, r, a), m, p, q in zip(_grid(w, h), n, f, g):
        t = r * (1 + wb(a)) + 0.20 * (m - 0.5); A.append(_step(0.93, 0.50, t)); S.append(_clip(0.26 + 0.40 * _ridge(p) ** 1.3 + 0.32 * _clip(1 - r / 0.8) + 0.80 * (q - 0.5)))
    return A, S


def _licks(R, n, reach, tall, wide):
    """n tongues of fire: [(where the root is, height, half width, lean, phase)], the middle ones tallest"""
    out = []
    for k in range(n): q = (k + 0.5 + 0.5 * (R.random() - 0.5)) / n * 2 - 1; out.append((q * reach, tall * (1 - 0.40 * abs(q) ** 1.5) * (0.80 + 0.28 * R.random()), wide * (0.8 + 0.4 * R.random()), 0.22 * (R.random() - 0.5) - 0.25 * reach * q, R.random()))
    return out


def _fire(licks, x, t, phase, m, wrap=0, foot=0.45):
    """(cover, heat) at x, t up from the roots; m: a noise that rises with phase. Each tongue is an S that waves, tapers and grows and
    shrinks once a loop; they join like light, so roots merge and tips part"""
    dark = 1.0; heat = 0.0; x += 0.30 * t ** 0.8 * (m - 0.5)
    for x0, L, W, lean, ph in licks:
        q = t / (L * (1 + 0.16 * math.sin(TAU * (phase + ph))))
        if q >= 1: continue
        d = x - x0 - lean * q * q - 0.13 * q * math.sin(TAU * (phase + ph - 0.75 * q))
        if wrap: d = (d + wrap / 2) % wrap - wrap / 2
        d = abs(d) / (W * (1 - q) ** 0.62 * min(1.0, foot + 2.2 * q) + 1e-4)
        if d < 1: k = _step(1, 0.25, d) * (1 - q) ** 0.35; dark *= 1 - 0.93 * k; heat += k * (1 - 0.6 * q)
    return 1 - dark, heat


def _lick(w, h, n, licks, phase):
    """one frame of an upright flame, base down. n: noise 64 x 64 that wraps in v; phase 0..1 is one loop"""
    A, S = [], []; N = 64
    for x, y, r, a in _grid(w, h):
        t = (0.92 - y) / 1.84
        if not 0 < t < 1: A.append(0.0); S.append(0.0); continue
        u = (x + 1) * (N - 1.01) / 2; i = int(u); u -= i; v = (0.9 * t - phase) % 1 * N; j = int(v); v -= j; j %= N; g = (j + 1) % N * N + i; j = j * N + i; m = (n[j] * (1 - u) + n[j + 1] * u) * (1 - v) + (n[g] * (1 - u) + n[g + 1] * u) * v
        f = 0.42 + 0.58 * _step(0.02, 0.36, t); k, heat = _fire(licks, x / f, t, phase, m, 0, 0.6); A.append(k * _step(0.05, 0.27, t) * (0.80 + 0.30 * m) * _step(1, 0.86, t)); S.append(_clip(0.30 + 0.36 * heat + 0.7 * (m - 0.5) * (0.5 + 0.5 * t)))
    return A, S


def _tongue(w, h, R): return _lick(w, h, _noise(R, 64, 64, 5, 3, 3, 0.55, (False, True)), _licks(R, 6, 0.46, 1.04, 0.40), 0.0)


def _flames(w, h, R):
    c, r = w // 4, h // 2; n, f = _noise(R, 64, 64, 4, 3, 2, 0.5, (False, True)), _licks(R, 5, 0.46, 1.02, 0.44); A, S = [0.0] * (w * h), [0.0] * (w * h)
    for k in range(8):
        a, s = _lick(c, r, n, f, k / 8.0); x, y = k % 4 * c, k // 4 * r
        for j in range(r): o = (y + j) * w + x; A[o:o + c] = a[j * c:j * c + c]; S[o:o + c] = s[j * c:j * c + c]
    return A, S


def _lobes(R, n, reach, size, flat=1.0):
    """a billow: n soft balls round the middle, none on it, [(x, y, 1 / radius, strength)]. A cloud is lumps, not a disc with noise on it"""
    out = []
    for k in range(n): a = (k + 0.8 * R.random()) * TAU / n; q = reach * (0.55 + 0.45 * R.random()); out.append((q * math.cos(a), flat * q * math.sin(a), 1 / (size * (0.75 + 0.5 * R.random())), 0.62 + 0.38 * R.random()))
    return out


def _billow(L, x, y):
    dark = 1.0
    for p, q, i, k in L:
        d = ((x - p) ** 2 + (y - q) ** 2) * i * i
        if d < 1: dark *= 1 - k * (1 - d) ** 1.5
    return 1 - dark


def _mist(w, h, R, torn=0.0):
    L, n, f = _lobes(R, 5, 0.58, 0.68, 0.68), _noise(R, w, h, 3, 3, 4, 0.55), _noise(R, w, h, 5, 4, 3, 0.6); L = [(p, q, i, 0.72 * k) for p, q, i, k in L]
    return [0.97 * _billow(L, x + 0.16 * (m - 0.5), y + 0.16 * (p - 0.5)) * _step(1, 0.74, r) * _clip((1 - torn) * (0.62 + 0.76 * m) + torn * (0.42 + 0.9 * _ridge(p) * (0.4 + m))) for (x, y, r, a), m, p in zip(_grid(w, h), n, f)]


def _dust(w, h, R):
    """even and pale: many of them make a haze, and no one of them shows"""
    L, n, f = _lobes(R, 7, 0.42, 0.60, 0.85), _noise(R, w, h, 4, 4, 3, 0.5), _noise(R, w, h, 5, 5, 3, 0.6)
    return [0.62 * _clip(1.15 * _billow(L, x, y)) ** 0.8 * _step(1, 0.72, r) * (0.72 + 0.56 * m) for (x, y, r, a), m in zip(_grid(w, h), n)], [_clip(0.86 + 0.34 * (p - 0.5)) for p in f]


def _smoke(w, h, R, thin=0.0):
    L, n, f = _lobes(R, 6, 0.46, 0.68), _noise(R, w, h, 4, 4, 3, 0.55), _noise(R, w, h, 4, 4, 4, 0.6); A, S = [], []
    for (x, y, r, a), m, p in zip(_grid(w, h), n, f):
        b = _billow(L, x + 0.10 * (m - 0.5), y + 0.10 * (p - 0.5)); A.append(0.96 * b ** 0.9 * _clip(0.90 - 0.22 * thin + 0.40 * (m - 0.5) * (1 + 0.5 * thin)) * _step(1.02, 0.82, r))
        S.append(_clip(0.79 + 0.40 * (p - 0.5) + 0.22 * (m - 0.5) + 0.14 * (_ridge(p) - 0.5) + 0.16 * (b - 0.5) - 0.10 * y))
    return A, S


def _fleck(w, h, R):
    k = 7; pts = [(0.5 + q * math.cos(a), 0.5 + 0.92 * q * math.sin(a)) for i in range(k) for a in [(i + 0.55 * (R.random() - 0.5)) * TAU / k + 0.4] for q in [0.40 + 0.08 * R.random()]]; mid = (0.44 + 0.1 * R.random(), 0.42 + 0.08 * R.random())
    A = _drawn(w, h, 8, lambda d, W, H: d.polygon([(x * W, y * H) for x, y in pts], fill=255))
    def facets(d, W, H):                                                        # each side a plane, lit from the upper left
        d.rectangle((0, 0, W, H), fill=120)
        for i in range(k):
            a, b = pts[i], pts[(i + 1) % k]; nx, ny = (a[0] + b[0]) / 2 - mid[0], (a[1] + b[1]) / 2 - mid[1]; g = -(0.6 * nx + 0.8 * ny) / (math.hypot(nx, ny) or 1); out = lambda p: ((mid[0] + 1.3 * (p[0] - mid[0])) * W, (mid[1] + 1.3 * (p[1] - mid[1])) * H)
            d.polygon([(mid[0] * W, mid[1] * H), out(a), out(b)], fill=int(156 + 74 * g + 26 * (R.random() - 0.5)))
    n = _noise(R, w, h, 8, 8, 2, 0.9); return A, [_clip(s * (0.62 + 0.72 * m)) for s, m in zip(_drawn(w, h, 4, facets, 0.9), n)]


def _leafish(w, h, R, half, teeth, rib):
    """a blade shape, tip up: half(t) its half width at t (0 tip, 1 stalk), teeth along the edge, a rib and side veins painted in"""
    side = [[(0.5 + 0.03 * math.sin(3 * t) + s * (half(t) * (1 + 0.05 * R.random()) - (teeth and 0.035 * (t * teeth % 1))), 0.05 + 0.90 * t) for t in [i / 60.0 for i in range(61)]] for s in (-1, 1)]
    A = _drawn(w, h, 8, lambda d, W, H: d.polygon([(x * W, y * H) for x, y in side[0] + side[1][::-1]], fill=255)); n = _noise(R, w, h, 4, 4, 3); S = []
    for (x, y, r, a), m in zip(_grid(w, h), n):
        t = ((y + 1) / 2 - 0.05) / 0.90; c = (x + 1) / 2 - 0.5 - 0.03 * math.sin(3 * t); vein = abs((t + 0.9 * abs(c)) * 6.5 % 1 - 0.5) * 2
        S.append(_clip(0.66 - 0.06 * math.tanh(c / 0.03) * (1 if rib else 0) + 0.35 * (m - 0.5) + (rib * (0.32 * math.exp(-(c / 0.022) ** 2) - 0.10 * _step(0.7, 1, vein)) if rib else 0.42 * (t - 0.45))))
    return A, S


def _leaf(w, h, R): return _leafish(w, h, R, lambda t: 0.27 * math.sin(math.pi * min(1, t / 0.84) ** 0.85) ** 0.9 + 0.016 if t < 0.84 else 0.018, 9, 1)
def _petal(w, h, R): return _leafish(w, h, R, lambda t: 0.36 * math.sin(math.pi * t ** 0.62) ** 0.75 + 0.02 * (1 - t), 0, 0)


def _drop(w, h, R):
    A, S = [], []
    for x, y, r, a in _grid(w, h):
        t = (y + 0.88) / 1.72                                                   # 0 the leading round end, 1 the tail's end
        W = 0.70 * (math.sqrt(_clip(1 - ((t - 0.30) / 0.30) ** 2)) if t < 0.30 else (1 - _clip((t - 0.30) / 0.70)) ** 1.35) if 0 < t < 1 else 0.0
        d = abs(x) / W if W > 0.02 else 9.0; A.append(_step(1.12, 0.62, d) * (1 - 0.35 * _step(0.55, 1, t))); S.append(_clip(0.58 + 0.26 * _step(0.3, 1, d) + 0.30 * math.exp(-((x + 0.16) ** 2 + ((y + 0.42) * 1.6) ** 2) / 0.07)))
    return A, S


def _splat(w, h, R):
    b = [(0.0, 0.0, 0.24)] + [(q * math.cos(a), q * math.sin(a), 0.07 + 0.09 * R.random()) for i in range(7) for a in [(i + R.random()) * TAU / 7] for q in [0.22 + 0.20 * R.random()]]
    for i in range(11):                                                         # fingers: beads that shrink outwards, then thrown drops past a gap
        a = (i + 0.9 * R.random()) * TAU / 11; L = 0.58 + 0.36 * R.random() ** 0.8; k = 0.5 + 0.8 * R.random()
        for t in (0.45, 0.58, 0.70, 0.80): b.append((L * t * math.cos(a), L * t * math.sin(a), 0.085 * k * (1.3 - t)))
        a += 0.12 * (R.random() - 0.5); b.append((L * math.cos(a), L * math.sin(a), 0.035 + 0.06 * R.random() ** 1.5))
    n, f = _noise(R, w, h, 6, 6, 3), _noise(R, w, h, 5, 5, 3, 0.6); A, S = [], []
    for (x, y, r, a), m, g in zip(_grid(w, h), n, f):
        v = sum(s * s / ((x - p) ** 2 + (y - q) ** 2 + 1e-4) for p, q, s in b) - 0.55 * _step(0.2, 0.9, r)
        k = v + 0.8 * (m - 0.5); A.append(_step(0.55, 2.1, k) * (0.78 + 0.4 * m) * _step(0.97, 0.87, r)); S.append(_clip(0.52 + 1.0 * (g - 0.5) + 0.42 * (_ridge(m) - 0.6)))
    return A, S


def _scorch(w, h, R):
    W, H = 256, 16; st, wb = _noise(R, W, H, 24, 1, 3, 0.65, U), _wob(R, (2, 3, 5), 0.09); n, f = _noise(R, w, h, 5, 5, 4, 0.6), _noise(R, w, h, 9, 9, 3, 0.7); A, S = [], []
    for (x, y, r, a), m, p in zip(_grid(w, h), n, f):
        s = st[min(H - 1, int(r * H)) * W + int((a / TAU + 1) * W) % W]; t = r * (1 + wb(a)) + 0.20 * (s - 0.5) * _step(0.25, 0.8, r) + 0.42 * (m - 0.5)
        A.append(_step(1.0, 0.44, t) * _clip(0.62 + 0.6 * m) * _step(1, 0.88, r)); S.append(_clip(0.34 + 0.50 * (p - 0.5) + 0.45 * _step(0.45, 0.95, t)))
    return A, S


def _walk(R, x, y, a, L, wide, turn, fork, out, depth=0):
    """a crooked line of short strokes that thins to nothing, with forks: [(x0, y0, x1, y1, width)]"""
    n = max(3, int(L / 0.075))
    for i in range(n):
        a += turn * (R.random() - 0.5); s = L / n * (0.7 + 0.6 * R.random()); X, Y = x + s * math.cos(a), y + s * math.sin(a); out.append((x, y, X, Y, wide * (1 - 0.92 * i / n))); x, y = X, Y
        if depth < 2 and 0 < i < n - 1 and R.random() < fork: _walk(R, x, y, a + R.choice((-1, 1)) * (0.5 + 0.5 * R.random()), L * (0.35 + 0.25 * R.random()) * (1 - i / n), wide * 0.6 * (1 - 0.7 * i / n), turn, fork, out, depth + 1)
        a *= 0.999


def _strokes(d, L, sx, sy, ox, oy, k):
    for x0, y0, x1, y1, W in L:
        p, q, X, Y, r = ox + x0 * sx, oy + y0 * sy, ox + x1 * sx, oy + y1 * sy, max(0.5, W * k); d.line((p, q, X, Y), fill=255, width=max(1, int(2 * r))); d.ellipse((X - r, Y - r, X + r, Y + r), fill=255)


def _cracks(w, h, R):
    L = []
    def split(x, y, a, L0, W, depth):                                           # straight runs that turn at sharp corners, as stone breaks: a curve reads as a root
        n = 2 + int(3 * R.random()); turn = R.choice((-1, 1))
        for i in range(n):
            s = L0 / n * (0.6 + 0.8 * R.random()); X, Y = x + s * math.cos(a), y + s * math.sin(a); L.append((x, y, X, Y, W * (1 - 0.8 * i / n))); x, y = X, Y
            if depth < 2 and R.random() < 0.75: split(x, y, a + turn * (0.7 + 0.5 * R.random()), L0 * 0.45 * (1.1 - i / n), W * 0.55, depth + 1)
            a -= turn * (0.25 + 0.45 * R.random()); turn = -turn
    for i in range(6): split(0, 0, (i + 0.7 * R.random()) * TAU / 6, 0.75 + 0.35 * R.random(), 0.045, 0)
    draw = lambda d, W, H: _strokes(d, L, W / 2, H / 2, W / 2, H / 2, W / 2); fine, soft = _drawn(w, h, 4, draw), _drawn(w, h, 4, draw, 2.2); n = _noise(R, w, h, 8, 8, 2)
    A = [_clip(max(p * (0.75 + 0.4 * m), 0.55 * q)) * _step(1.0, 0.78, r) for p, q, m, (_, _, r, _) in zip(fine, soft, n, _grid(w, h))]; return A, [_clip(0.30 + 0.6 * (1 - p) * m) for p, m in zip(fine, n)]


def _strip(w, h, R):
    long, st, fine = _noise(R, w, 4, 9, 1, 3, 0.7, U), _noise(R, w, h, 14, 2, 2, 0.6, U), _noise(R, w, h, 21, 6, 1, 0.6, U); K = [(0, 1), (.06, .985), (.16, .92), (.27, .74), (.37, .55), (.5, .40), (.66, .27), (.8, .13), (.92, .02), (1, 0), (3, 0)]
    return [_key(K, v * (0.74 + 0.62 * long[i])) * (1 - (0.18 + 0.75 * v) * min(1.0, 6 * v) * (1 - st[j * w + i]) * (0.6 + 0.9 * fine[j * w + i])) * _step(1, 0.80, v) * _step(-0.01, 0.13, v) for j in range(h) for v in [(j + 0.5) / h] for i in range(w)]


def _strip_flame(w, h, R):
    n = _noise(R, w, h, 14, 2, 3, 0.55, U); L = []                                    # the image is 4 x 1 in the tongues' own units
    for k in range(13): L.append(((k + 0.7 * (R.random() - 0.5)) * 4 / 13.0, 0.50 + 0.46 * R.random(), 0.17 + 0.09 * R.random(), 0.22 * (R.random() - 0.5), R.random()))
    out = []
    for j in range(h):
        v = (j + 0.5) / h
        for i in range(w): m = n[j * w + i]; k = _fire(L, (i + 0.5) * 4.0 / w, v, 0.0, m, 4.0)[0]; out.append(max(k * (0.85 + 0.3 * m) * (1 - 0.35 * v), _step(0.42, 0.04, v + 0.25 * (m - 0.5) * min(1, 9 * v))) * _step(1, 0.88, v) * _step(-0.01, 0.14, v + 0.05 * (m - 0.5)))
    return out


def _columns(w, R, count):
    """uneven bright columns, each with its own width, strength and length; wraps"""
    c = [((k + 0.75 * (R.random() - 0.5)) / count, (0.17 + 0.26 * R.random()) / count, 0.40 + 0.60 * R.random(), 0.70 + 0.5 * R.random()) for k in range(count)]
    def at(u, reach):
        dark = 1.0
        for p, s, k, L in c: d = ((u - p + 0.5) % 1 - 0.5) / s; dark *= 1 - k * _clip(1 - reach / L) * math.exp(-abs(d) ** (2.6 if d < 0 else 1.6)) if abs(d) < 6 else 1
        return 1 - dark
    return at


def _shafts(w, h, R): at = _columns(w, R, 15); return [_clip(1.62 * (0.03 + 0.97 * at((i + .5) / w, 0.92 * v)) * (1 - v) ** 0.55 * _step(1, 0.9, v)) for j in range(h) for v in [(j + 0.5) / h] for i in range(w)]
def _beam(w, h, R):
    at = _columns(w, R, 13); one = [(0.06 + 0.94 * at((i + .5) / w, 0), 0.05 + 0.95 * at((i + .5) / w, 0.35)) for i in range(w)]
    return [(a + (b - a) * abs(2 * v - 1)) * _step(0, 0.28, v) * _step(1, 0.72, v) for j in range(h) for v in [(j + 0.5) / h] for i in range(w) for a, b in [one[i]]]


def _band(w, h, R):
    n = _noise(R, w, h, 3, 2, 2, 0.5, U); mid = _noise(R, w, 4, 3, 1, 2, 0.5, U); out = []
    for j in range(h):
        y = (2 * j + 1.0) / h - 1
        for i in range(w): d = abs(y - 0.05 * (mid[i] - 0.5)) / 0.92; out.append(_step(1, 0.02, d) ** 1.05 * (0.92 + 0.16 * (n[j * w + i] - 0.5)))
    return out


def _trail(w, h, R):
    c = [(((k + 0.5 + 0.5 * (R.random() - 0.5)) / 7) * 1.7 - 0.85, 0.62 * R.random() ** 0.8 if k % 2 else 0.12 * R.random(), 0.17 + 0.09 * R.random()) for k in range(7)]; f = _noise(R, w, h, 2, 9, 3, 0.7); out = []
    for j in range(h):                                                          # seven fingers, each from its own place on the tail to the head, joined there
        y = (2 * j + 1.0) / h - 1
        for i in range(w):
            u = (i + 0.5) / w; dark = 1.0
            for p, s, W in c:
                q = _clip((u - s) / (0.92 - s))
                if q > 0: d = (y - p) / (W * (0.35 + 1.3 * q)); dark *= 1 - 0.92 * _step(0, 1.0, q) ** 0.62 * math.exp(-d * d)
            out.append(1.03 * (1 - dark) * _step(1, 0.70, abs(y) + 0.10 * (1 - u)) * (1 - 0.35 * (1 - u) * (1 - f[j * w + i])))
    return out


def _bolt(w, h, R):
    n = 32; P = [0.0] * (n + 1); step = n; amp = 1.9                                   # midpoint displacement between equal ends, so it wraps
    while step > 1:
        for i in range(step // 2, n, step): P[i] = (P[i - step // 2] + P[i + step // 2]) / 2 + amp * (R.random() - 0.5)
        step //= 2; amp *= 0.62
    mean = sum(P) / len(P); P = [max(-0.66, min(0.66, p - mean)) for p in P]; xs = [i * 8.0 / n + (0.13 * (R.random() - 0.5) if 0 < i < n else 0) for i in range(n + 1)]; main, side = [], []
    for i in range(n): main.append((xs[i], P[i], xs[i + 1], P[i + 1], 0.040 + 0.035 * R.random()))
    for i in (3, 10, 18, 25): i += R.randrange(3); _walk(R, xs[i], P[i], R.choice((-1, 1)) * (0.45 + 0.5 * R.random()), 0.9 + 0.8 * R.random(), 0.036, 1.7, 0.22, side, 1)
    def draw(L, k): return lambda d, W, H: [_strokes(d, [(a, max(-.7, min(.7, b)), c, max(-.7, min(.7, e)), g) for a, b, c, e, g in L], W / 10.0, H / 2, (o * 0.8 + 0.1) * W, H / 2, H / 2 * k) for o in (-1, 0, 1)]
    m = w // 8                                                                  # drawn an eighth wider at both ends, so the glow's blur wraps too
    def cut(L, k, blur): big = _drawn(w + 2 * m, h, 4, draw(L, k), blur); return [p for j in range(h) for p in big[j * (w + 2 * m) + m:j * (w + 2 * m) + m + w]]
    core, near, far, fork = cut(main, 1, 0.35), cut(main, 1.3, 2.0), cut(main + side, 2.0, 5.0), cut(side, 1, 0.45)
    out = [_clip(1 - (1 - p) * (1 - 0.60 * q) * (1 - 0.42 * s) * (1 - 0.70 * f)) for p, q, s, f in zip(core, near, far, fork)]
    k = min(range(w), key=lambda i: sum(abs(p - q) for p, q in zip(out[i::w], out[(i - 1) % w::w])))       # the image starts where the strand runs level: the wrap is unseen
    return [out[j * w + (i + k) % w] for j in range(h) for i in range(w)]


def _needles(w, h, R):
    N = 512; wide = [[] for _ in range(N)]                                      # which rays lie near each angle
    for k in range(34):
        a = (k + 0.9 * (R.random() - 0.5)) / 34.0; L = 0.52 + 0.42 * R.random() ** 0.7; s = 0.0035 + 0.0075 * R.random() ** 1.5; q = 0.45 + 0.55 * R.random()
        for i in range(int((a - 4 * s) * N), int((a + 4 * s) * N) + 1): wide[i % N].append((a, L, s, q))
    out = []
    for x, y, r, a in _grid(w, h):
        u = (a / TAU + 1) % 1; dark = 1 - 0.96 * math.exp(-(r / 0.17) ** 1.3)
        for p, L, s, q in wide[int(u * N) % N]:
            if r < L: d = ((u - p + 0.5) % 1 - 0.5) / s; dark *= 1 - q * (1 - r / L) ** 0.8 * math.exp(-d * d) * min(1.0, 4 * r)
        out.append(1 - dark)
    return out


def _wave(w, h, R):
    W, H = 256, 16; st, big = _noise(R, W, H, 40, 1, 2, 0.8, U), _noise(R, W, 4, 7, 1, 3, 0.6, U); n = _noise(R, w, h, 5, 5, 3, 0.6); out = []
    for (x, y, r, a), m in zip(_grid(w, h), n):
        if not 0.2 < r < 1: out.append(0.0); continue
        i = int((a / TAU + 1) * W) % W; s = st[min(H - 1, int(r * H)) * W + i]; ro = 0.90 + 0.10 * (big[i] - 0.5) + 0.05 * (s - 0.5)
        out.append(0.92 * _step(ro + 0.03, ro - 0.13, r) * _step(0.24 + 0.16 * (big[i] - 0.5), 0.80, r) ** 0.8 * _clip(0.42 + 0.62 * s + 0.55 * (m - 0.5)))
    return out


def _lava(w, h, R):
    """boiling crust: hard patches in three values, dark skin, glowing cracks, white-hot veins. Alpha is whole: the shape is the ball's"""
    T = (True, True); N = w; a, b, c, e = (_noise(R, w, h, k, k, o, g, T) for k, o, g in ((3, 3, 0.5), (3, 3, 0.5), (5, 3, 0.5), (7, 3, 0.6))); S = []
    for j in range(h):
        for i in range(w):
            k = j * w + i; q = (j + int(26 * (b[k] - 0.5))) % h * w + (i + int(34 * (a[k] - 0.5))) % w; v = _ridge(c[q]) + 0.35 * (e[q] - 0.5)     # folded noise, bent by more noise
            S.append(0.10 + 0.14 * e[k] + 0.26 * _step(0.46, 0.60, v) + 0.24 * _step(0.68, 0.80, v) + 0.32 * _step(0.86, 1.0, v))
    return [1.0] * (w * h), S


def _teardrop(w, h, R):
    n, f = _noise(R, w, h, 3, 5, 3, 0.6), _noise(R, w, h, 4, 7, 3, 0.6); A, S = [], []
    for (x, y, r, a), m, p in zip(_grid(w, h), n, f):
        t = (0.90 - y) / 1.80                                                   # 0 the foot, 1 the tip
        if not 0 < t < 1: A.append(0.0); S.append(0.0); continue
        W = 0.80 * math.sin(math.pi * t ** 0.62) ** 0.9 * (1 - 0.45 * t) + 0.02; d = abs(x + 0.10 * math.sin(4 * t) * t + 0.22 * (m - 0.5) * t) / W
        A.append(0.97 * _step(1.05, 0.10, d) * _step(0, 0.22, t) * _step(1, 0.72, t)); S.append(_clip(0.34 + 0.55 * _clip(1 - d) * (1 - 0.5 * t) + 0.7 * (p - 0.5)))
    return A, S


def _web(w, h, R):
    N = 6; pt = {(i, j): (i + 0.15 + 0.7 * R.random(), j + 0.15 + 0.7 * R.random()) for i in range(N) for j in range(N)}; T = (True, True); a, b, lit = _noise(R, w, h, 6, 6, 4, 0.5, T), _noise(R, w, h, 6, 6, 4, 0.5, T), _noise(R, w, h, 4, 4, 3, 0.7, T); out = []
    for j in range(h):
        for i in range(w):
            k = j * w + i; x, y = (i + .5) * N / w + 1.1 * (a[k] - 0.5), (j + .5) * N / h + 1.1 * (b[k] - 0.5); X, Y = math.floor(x), math.floor(y); near = []
            for p in (-1, 0, 1):
                for q in (-1, 0, 1): s, t = pt[(X + p) % N, (Y + q) % N]; near.append(math.hypot(s + (X + p) - (X + p) % N - x, t + (Y + q) - (Y + q) % N - y))
            near.sort(); d = near[1] - near[0]; out.append(_clip((0.72 * math.exp(-d / (0.03 + 0.11 * lit[k])) + 0.42 * math.exp(-d / 0.32)) * (0.25 + 1.4 * lit[k])))
    return out


def _mark(R):
    """an abstract mark, the same left and right: a stack of crescents, rings and paired dots. Mirrored ornament, so that it reads as no letter or
    rune of any script: [[(x, y), ...] a stroke of points, or one point: a dot], x and y -1..1"""
    arc = lambda x, y, r, a, b, e=1.0: [(x + r * math.cos(a + (b - a) * i / 14), y + e * r * math.sin(a + (b - a) * i / 14)) for i in range(15)]; out = []; H = math.pi / 2; last = None
    for y in (-0.62, 0.0, 0.62):
        kind = R.choice([k for k in ('cup', 'cap', 'ring', 'dots', 'fan', 'gap') if k != last]); last = kind; r = 0.30 + 0.28 * R.random()
        if kind == 'cup': out.append(arc(0, y - 0.12, r, H - 1.25, H + 1.25))
        elif kind == 'cap': out.append(arc(0, y + 0.12, r, -H - 1.25, -H + 1.25))
        elif kind == 'ring': out.append(arc(0, y, 0.24, 0, TAU))
        elif kind == 'dots': out += [[(-r, y)], [(r, y)]]
        elif kind == 'fan': out += [arc(s * 0.62, y, 0.40, H + s * H - 0.9, H + s * H + 0.9) for s in (-1, 1)]
    return out or [arc(0, 0, 0.5, 0, TAU)]


def _rune_ring(w, h, R):
    marks = [_mark(R) for _ in range(12)]; ticks = [R.random() for _ in range(48)]
    def draw(d, W, H):
        c = W / 2.0
        for r, t in ((0.925, 0.016), (0.655, 0.011), (0.615, 0.006)): d.ellipse((c - r * c, c - r * c, c + r * c, c + r * c), outline=255, width=max(1, int(t * c)))
        for k, L in enumerate(marks):
            a = k * TAU / 12; co, si = math.cos(a), math.sin(a)
            def at(x, y): x, y = 0.105 * x, 0.79 - 0.082 * y; return c + c * (x * co + y * si), c + c * (x * si - y * co)
            for P in L:
                P = [at(*p) for p in P]; r = (0.0095 if len(P) > 1 else 0.016) * c
                for i, p in enumerate(P): q = r * (0.75 + 0.45 * math.sin(math.pi * i / max(1, len(P) - 1)) if len(P) > 1 else 1); d.line(P[i:i + 2] if i + 1 < len(P) else [p, p], fill=255, width=int(2 * q)); d.ellipse((p[0] - q, p[1] - q, p[0] + q, p[1] + q), fill=255)
            b = a + TAU / 24; z = (c + c * 0.79 * math.sin(b), c - c * 0.79 * math.cos(b)); r = 0.013 * c; d.ellipse((z[0] - r, z[1] - r, z[0] + r, z[1] + r), fill=255)
        for k, t in enumerate(ticks):
            if t > 0.35: a = k * TAU / 48; r0 = 0.575 - 0.035 * t; d.line((c + c * 0.60 * math.sin(a), c - c * 0.60 * math.cos(a), c + c * r0 * math.sin(a), c - c * r0 * math.cos(a)), fill=200, width=max(1, int(0.008 * c)))
    fine, near = _drawn(w, h, 4, draw, 0.45), _drawn(w, h, 2, draw, 3.0); n = _noise(R, w, h, 6, 6, 4, 0.7); return [_clip((1.25 * p + 0.95 * q) * (0.55 + 0.75 * m)) for p, q, m in zip(fine, near, n)]


MAKE = {'spark_star': _star, 'glow': _glow, 'halo': _halo, 'dot': _dot, 'cross': _cross, 'crystal6': _crystal, 'ring': _ring, 'ring_burst': _burst, 'ring_dots': _ring_dots, 'streak': _streak, 'arc': _arc,
        'swirl': _swirl, 'specks': _specks, 'flame': _flame, 'tongue': _tongue, 'flame_sheet': _flames, 'mist': _mist, 'mist_2': lambda w, h, R: _mist(w, h, R, 0.75), 'smoke': _smoke,
        'smoke_2': _smoke, 'smoke_3': lambda w, h, R: _smoke(w, h, R, 0.8), 'fleck': _fleck, 'leaf': _leaf, 'petal': _petal, 'drop': _drop, 'splat': _splat, 'scorch': _scorch, 'cracks': _cracks,
        'strip': _strip, 'strip_flame': _strip_flame, 'shafts': _shafts, 'beam': _beam, 'band': _band, 'trail': _trail, 'bolt': _bolt, 'rays': _needles, 'wave': _wave, 'lava': _lava, 'dust': _dust, 'teardrop': _teardrop, 'web': _web, 'rune_ring': _rune_ring}


def make(id, size=None, seed=0):
    from PIL import Image
    sp = SPRITES[id]; size = size or sp['size']; w, h = (size, size) if isinstance(size, int) else size
    A = MAKE[id](w, h, random.Random('%s/%d' % (id, seed))); A, S = A if isinstance(A, tuple) else (A, None)
    if sp['class'] in ('energy', 'flame'):                                      # nothing on the border, whatever the noise did: 0 there, whole 4 pixels in
        fb = sp.get('flipbook') or {'cols': 1, 'rows': 1}; a, b = w // fb['cols'], h // fb['rows']; win = lambda n: [min(1.0, min(i, n - 1 - i) / 4.0) for i in range(n)]
        X, Y = win(a) * fb['cols'], win(b) * fb['rows']; A = [p * X[k % w] * Y[k // w] for k, p in enumerate(A)]
    grey = lambda L: Image.frombytes('L', (w, h), bytes([int(255 * _clip(p) + 0.5) for p in L])); m = grey(A)
    if sp['class'] == 'matter': c = grey(S) if S else Image.new('L', (w, h), 255)
    else: c = grey([p * q for p, q in zip(A, S)]) if S else m
    return Image.merge('RGBA', (c, c, c, m))


def write_all(out, keep=False):
    """keep: leave the files that are there"""
    os.makedirs(out, exist_ok=True); made = []
    for id in SPRITES:
        p = os.path.join(out, id + '.png')
        if keep and os.path.isfile(p): continue
        make(id).save(p, optimize=True); made.append(p)
    return made


# ------------------------------------------------------------------ the self-check
def _fwhm(p):
    """(centre, width), as shares of the profile, of the stretch over half its peak"""
    n = len(p); k = max(range(n), key=lambda i: p[i]); half = p[k] / 2.0
    def walk(s):
        i = k
        while 0 <= i + s < n and p[i + s] >= half: i += s
        if not 0 <= i + s < n: return float(n if s > 0 else 0)
        return i + 0.5 + s * (p[i] - half) / max(1e-9, p[i] - p[i + s])
    a, b = walk(-1), walk(1); return (a + b) / 2 / n, (b - a) / n


def measure(im):
    """fx_metrics.sprite_stats (r50, r10, soft, edge, ...) and:
      uneven   how far from round: the spread of alpha round the circle, over the mean, averaged over the rings
      fill     share of the image over a tenth of the peak; grain: mean step between neighbours in the shape (both at 64 x 64, so sizes compare)
      halo50   r50 of what is left without a small bright centre (the peak read from r 0.12 out)
      ring, ring_w, hollow     the radius and the width of the brightest ring, and the middle against it
      v, v_w; u_w; u50         the brightest row (0 top) and the width over half; the same width across u; the first column over half the best
      top, bottom, left, right the mean alpha of the image's outermost rows and columns (a 32nd of it)
      streak, columns          the spread of the column means over their mean; how many columns peak above the mean
      seam, seam_v             the step across the wrap against a large (90th percentile) step inside: up to about 1 it cannot be seen
      shade    painted light and dark: the spread of luminance over its mean, weighted by alpha"""
    from PIL import Image
    from lowpoly.fx_metrics import sprite_stats
    if not isinstance(im, Image.Image): im = Image.open(im)
    im = im.convert('RGBA'); d = sprite_stats(im); w, h = im.size; A = im.split()[3]; px = A.tobytes(); top = float(max(px) or 1); S = A.resize((64, 64), Image.BOX if min(w, h) >= 64 else Image.BILINEAR).tobytes(); st = float(max(S) or 1)
    sec = [[[0, 0] for _ in range(16)] for _ in range(8)]; spread = []
    for p, (x, y, r, a) in zip(S, _grid(64, 64)):
        if r < 1: c = sec[int(r * 8)][int((a / TAU + 1) * 16 + 0.5) % 16]; c[0] += p / st; c[1] += 1
    for b in sec[1:7]:
        m = [c[0] / c[1] for c in b if c[1]]; mu = sum(m) / len(m)
        if mu > 0.05: spread.append(math.sqrt(sum((q - mu) ** 2 for q in m) / len(m)) / mu)
    vis = [i for i in range(64 * 63) if S[i] > 0.05 * st and i % 64 < 63]; bins = [[0, 0] for _ in range(64)]
    for p, (_, _, r, _) in zip(px, _grid(w, h)):
        if r < 1: b = bins[int(r * 64)]; b[0] += p; b[1] += 1
    P = [b[0] / b[1] / top if b[1] else 0.0 for b in bins]; rows, cols = [sum(px[y * w:y * w + w]) / 255.0 / w for y in range(h)], [sum(px[x::w]) / 255.0 / h for x in range(w)]; ring, ring_w = _fwhm(P); v, v_w = _fwhm(rows); mu = sum(cols) / w or 1.0
    outer = P[8:]; far = [i for i, q in enumerate(outer) if q >= max(outer[0], 1e-9) / 2]; end = lambda L: sum(L) / len(L); a, b = max(1, h // 32), max(1, w // 32)
    def seam(n, line):
        step = lambda i, j: sum(abs(p - q) for p, q in zip(line(i), line(j))) / float(len(line(0))); inner = sorted(step(i, i + 1) for i in range(n - 1)); return (step(n - 1, 0) + 0.5) / (inner[int(0.9 * len(inner))] + 0.5)
    L = im.convert('L').tobytes(); W = float(sum(px) or 1); m = sum(p * q for p, q in zip(L, px)) / W or 1.0
    d.update(uneven=sum(spread) / len(spread) if spread else 0.0, fill=sum(1 for q in S if q > 0.1 * st) / 4096.0, grain=sum(abs(S[i] - S[i + 1]) + abs(S[i] - S[i + 64]) for i in vis) / st / 2 / max(1, len(vis)), halo50=(far[-1] + 8.5) / 64 if far else 0.0,
             ring=ring, ring_w=ring_w, hollow=sum(P[:8]) / 8 / max(max(P), 1e-9), v=v, v_w=v_w, u_w=_fwhm(cols)[1], u50=next(i for i in range(w) if cols[i] >= 0.5 * max(cols)) / float(w), top=end(rows[:a]), bottom=end(rows[-a:]), left=end(cols[:b]), right=end(cols[-b:]),
             streak=math.sqrt(sum((q - mu) ** 2 for q in cols) / w) / mu, columns=sum(1 for i in range(w) if cols[i] > cols[i - 1] and cols[i] >= cols[(i + 1) % w] and cols[i] > mu), seam=seam(w, lambda i: px[i::w]), seam_v=seam(h, lambda j: px[j * w:j * w + w]),
             shade=math.sqrt(sum(p * (q - m) ** 2 for p, q in zip(px, L)) / W) / m)
    return {k: round(x, 3) if isinstance(x, float) else x for k, x in d.items()}


def check(folder=None, ids=None, seed=0):
    rows = []
    for id in ids or SPRITES:
        p = folder and os.path.join(folder, id + '.png'); m = measure(p if p and os.path.isfile(p) else make(id, seed=seed))
        rows += [[id, k, m[k], lo, hi, lo - 1e-9 <= m[k] <= hi + 1e-9] for k, (lo, hi) in SPRITES[id]['target'].items()] + ([] if m['grey'] else [[id, 'grey', False, True, True, False]])
    return rows

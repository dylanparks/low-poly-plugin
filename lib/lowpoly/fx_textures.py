"""The effect sprites, made from formulas. Needs Pillow. PLACEHOLDERS: plain profiles that make every id drawable; the sprite
library proper replaces the bodies, not the interface.

THE INTERFACE (fx_render, fx_metrics, `lp fx check`, `lp fx export` and `lp fx-textures` use only this)
  SPRITES = {id: {"size": n | [w, h],     pixels, a power of two: 64 by default, 128 for big soft shapes, 256 for rings and shafts
                  "class": "energy" | "flame" | "matter" | "mask",
                           energy: soft and rimless, fading to 0 inside its quad (judged: soft fraction >= 0.9, edge alpha <= 0.02)
                           flame:  flat-topped with a feather; matter: a hard outline (judged: soft fraction <= 0.25 for flecks);
                           mask:   strips, shafts, trails: fills its image, fades along an axis
                  "tiles": [u, v],         true where the image must repeat without a seam
                  "grey": True,            false only for baked colour (fire, blood, debris)
                  "about": "..."}}
  make(id, size=None, seed=0) -> Pillow RGBA image, straight alpha. Raises KeyError on an unknown id.
  write_all(out) -> [paths]                <out>/<id>.png for every sprite
Conventions: energy and flame sprites have RGB = alpha (grey), so they work under every blend: `add` draws T.rgb * T.a, the
square of the profile (a tighter core), and `add_hot` draws T.rgb. Matter and mist have flat RGB (white, or grey under 1) with the shape
in alpha. Strips run v = 0 (top row, bright) to v = 1; trail runs u = 0 (tail) to u = 1 (head)."""
import math, os


def _s(size, cls, about, tiles=(False, False), **k): return dict({'size': size, 'class': cls, 'about': about, 'tiles': list(tiles), 'grey': True}, **k)
SPRITES = {
    'spark_star': _s(64, 'energy', 'a star glow, four long rays and four short'),
    'glow': _s(128, 'energy', 'a soft round light, near-linear falloff'),
    'halo': _s(128, 'energy', 'a small bright centre in a wide dim halo'),
    'dot': _s(32, 'energy', 'a pin-point'),
    'cross': _s(256, 'energy', 'thin four-point spikes'),
    'crystal6': _s(64, 'energy', 'six arms, frost'),
    'ring': _s(256, 'energy', 'a soft band at 0.81 of the radius'),
    'ring_dots': _s(64, 'energy', 'eight dots in a ring'),
    'flame': _s(128, 'flame', 'a fire blob: solid to 0.55, then a feather'),
    'mist': _s(128, 'matter', 'pale vapour with a flat top'),
    'smoke': _s(64, 'matter', 'a dark uneven puff'),
    'fleck': _s(32, 'matter', 'a chip with a hard outline', hard=True),
    'strip': _s(64, 'mask', 'bright at the top row, fading down, streaked', (True, False)),
    'shafts': _s(256, 'mask', 'light shafts fading down', (True, False)),
    'beam': _s(256, 'mask', 'light shafts fading at both ends', (True, False)),
    'band': _s(64, 'mask', 'a bright line along u, soft across v: beams and bolts', (True, False)),
    'trail': _s(128, 'mask', 'fades along u, soft across v: ribbons'),
}


def _key(keys, r):
    for (a, x), (b, y) in zip(keys, keys[1:]):
        if r <= b: return x + (y - x) * max(0.0, r - a) / (b - a)
    return keys[-1][1]


def _wave(u, v, seed):
    """a cheap unevenness that tiles in u"""
    return 0.5 + 0.25 * math.sin(2 * math.pi * (3 * u + 0.4 * math.sin(5 * v + seed))) + 0.25 * math.sin(2 * math.pi * (5 * u + 0.31) + 7 * v + 2 * seed)


def _profile(id, u, v, seed):
    x, y = 2 * u - 1, 2 * v - 1; r = math.hypot(x, y); a = math.atan2(y, x)
    if id == 'spark_star':
        ray = 0.75 + 0.25 * math.cos(4 * a) + 0.12 * math.cos(8 * a); return max(0.0, 1 - r / 0.9) ** (2.6 / ray)
    if id == 'glow': return _key([(0, 1), (.06, .98), (.19, .88), (.31, .72), (.44, .55), (.56, .40), (.69, .25), (.81, .11), (.94, .02), (1, 0)], r)
    if id == 'halo': return _key([(0, 1), (.05, .5), (.19, .38), (.37, .25), (.6, .14), (.8, .05), (1, 0)], r)
    if id == 'dot': return _key([(0, 1), (.08, .79), (.16, .5), (.25, .25), (.4, .08), (.6, 0), (2, 0)], r)
    if id == 'cross': return max(0.0, 1 - r) * min(1.0, max(math.exp(-abs(x) * 28), math.exp(-abs(y) * 28)) + math.exp(-r * 9))
    if id == 'crystal6': return max(0.0, 1 - r / 0.92) ** 1.2 * (0.25 + 0.75 * abs(math.cos(3 * a)) ** 6)
    if id == 'ring': return math.exp(-((r - 0.81) / 0.078) ** 2) if r < 0.995 else 0.0
    if id == 'ring_dots':
        k = round(a / (math.pi / 4)) * math.pi / 4; return max(0.0, 1 - math.hypot(x - .82 * math.cos(k), y - .82 * math.sin(k)) / .14)
    if id == 'flame': return _key([(0, 1), (.55, 1), (.69, .5), (.88, .1), (.95, 0), (2, 0)], r * (1 + .1 * math.sin(5 * a + seed) + .06 * math.sin(3 * a + 1))) * min(1.0, 7 * (1 - max(abs(x), abs(y))))
    if id == 'mist': return _key([(0, .78), (.3, .74), (.63, .4), (.9, .06), (1, 0), (2, 0)], r) * (0.75 + 0.5 * _wave(u, v, seed))
    if id == 'smoke': return _key([(0, .95), (.3, .8), (.53, .5), (.8, .22), (.97, .05), (1, 0), (2, 0)], r * (1 + .1 * math.sin(4 * a + 2 + seed))) * (0.7 + 0.5 * _wave(u, v, seed))
    if id == 'fleck': return 1.0 if r < 0.74 * (1 + .14 * math.sin(3 * a + 1 + seed) + .1 * math.sin(5 * a)) else 0.0
    if id == 'strip': return _key([(0, 1), (.2, .85), (.4, .5), (.6, .34), (.8, .2), (.94, 0), (1, 0)], v) * (0.75 + 0.5 * (_wave(u, v, seed) - .5))
    if id in ('shafts', 'beam'):
        c = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(2 * math.pi * 14 * u + 2 * math.sin(2 * math.pi * 3 * u))) ** 2
        return c * (0.63 * (1 - v) if id == 'shafts' else min(1.0, 4 * min(v, 1 - v)) * 0.6)
    if id == 'band': return math.exp(-(y / 0.32) ** 2) * min(1.0, 6 * (1 - abs(y))) * (0.85 + .15 * math.sin(2 * math.pi * 2 * u))
    if id == 'trail': return _key([(0, 0), (.1, .06), (.35, .23), (.6, .5), (.8, .72), (1, 1)], u) * max(0.0, 1 - abs(y) ** 3)
    raise KeyError(id)


def make(id, size=None, seed=0):
    from PIL import Image
    sp = SPRITES[id]; size = size or sp['size']; w, h = (size, size) if isinstance(size, int) else size; m = bytearray()
    for j in range(h):
        for i in range(w): m.append(max(0, min(255, int(255 * _profile(id, (i + .5) / w, (j + .5) / h, seed) + .5))))
    A = Image.frombytes('L', (w, h), bytes(m)); C = Image.new('L', (w, h), 255) if sp['class'] == 'matter' else A
    return Image.merge('RGBA', (C, C, C, A))


def write_all(out):
    os.makedirs(out, exist_ok=True); made = []
    for id in SPRITES:
        p = os.path.join(out, id + '.png'); make(id).save(p, optimize=True); made.append(p)
    return made

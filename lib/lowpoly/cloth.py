"""Painted clothing and skin with depth: what a flat texture has to carry for a painted shirt to read as cloth on a body and not
as colour on it. The method, the numbers and why: skills/lowpoly-characters/references/clothing-and-skin.md.

Four things make the depth, and each is a function here:
  folds      Fold / height: ridges laid on the skin from where the cloth is held (a belt, an armpit, a bent elbow), each with its
             valley beside it. drag, fan, zigzag and gathers make the four common kinds.
  relief     the light those folds would catch, as a multiplier: only the difference from the bare mesh is painted, so the
             engine's own light isn't doubled. Lit along `up_in_motion`, the way up averaged over every clip.
  edge       a garment's end: its lit lip, the stitched line above it, and the shadow it drops on what is under it.
  MATERIALS  per material: how crisp its folds are, how deep its shade, how its shade is coloured, its grain and its gloss.
skin is the same for bare skin: a warm shade, and the redder places of a body.

Every function takes floats or numpy arrays alike (points as a tuple of three), so a per-texel painter (layers.py) and a script
that paints a whole chart at once share it. Standard library only; numpy is used only when it is given arrays."""
import base64, math, struct, sys


def _np():
    import numpy
    return numpy


def _is(x): return bool(getattr(x, 'shape', ()))      # an array, not one number
def _exp(x): return _np().exp(x) if _is(x) else math.exp(max(-700.0, x))
def _sqrt(x): return _np().sqrt(x) if _is(x) else math.sqrt(x)
def _floor(x): return _np().floor(x) if _is(x) else math.floor(x)
def _sin(x): return _np().sin(x) if _is(x) else math.sin(x)
def _max(a, b): return _np().maximum(a, b) if _is(a) or _is(b) else max(a, b)
def _min(a, b): return _np().minimum(a, b) if _is(a) or _is(b) else min(a, b)
def _where(c, a, b): return _np().where(c, a, b) if _is(c) else (a if c else b)
def clip(x, a=0.0, b=1.0): return _min(_max(x, a), b)
def dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def _sub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def _add(a, b, k=1.0): return (a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k)
def unit(a): l = _sqrt(dot(a, a)) + 1e-12; return (a[0] / l, a[1] / l, a[2] / l)


def smooth(a, b, x):
    """0 below a, 1 above b, eased between (a may be above b)"""
    t = clip((x - a) / (b - a)); return t * t * (3 - 2 * t)


def _hash(i, j, k):
    if _is(i):
        np = _np(); M = np.uint64(0xFFFFFFFF); u = lambda q: q.astype(np.int64).astype(np.uint64) & M
        n = (u(i) * np.uint64(374761393) + u(j) * np.uint64(668265263) + u(k) * np.uint64(2147483647)) & M
        n = ((n ^ (n >> np.uint64(13))) * np.uint64(1274126177)) & M; return ((n ^ (n >> np.uint64(16))) & np.uint64(0xFFFF)).astype(float) / 65535.0
    n = (int(i) * 374761393 + int(j) * 668265263 + int(k) * 2147483647) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF; return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0


def noise(x, y, z=0.0):
    """smooth value noise, 0 to 1, a cell a unit"""
    if _is(x) and not _is(z): z = x * 0 + z
    i, j, k = _floor(x), _floor(y), _floor(z); f, g, h = x - i, y - j, z - k
    f, g, h = f * f * (3 - 2 * f), g * g * (3 - 2 * g), h * h * (3 - 2 * h); out = 0.0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1): out = out + _hash(i + a, j + b, k + c) * (f if a else 1 - f) * (g if b else 1 - g) * (h if c else 1 - h)
    return out


# ---------------------------------------------------------------- the materials
# crisp   a fold's crest: 1 a crease, 2 a round roll.  deep  how dark its valley gets.  turn  how much a slope away from the eye darkens
# fall    how fast red, green and blue go down in shade (their luminance mean is about 1): unequal, so shade keeps a colour of its own
# lip     how thick an edge looks, metres.  drop  how dark the shadow under it is.  reach  how far that shadow runs, metres
# gloss   the strength of a painted highlight.  grain  the fine texture's strength
# top     the brightest its paint should go (of 1): a pale cloth painted near white has no room left for its folds in the light
MATERIALS = {
    'linen':   dict(crisp=1.25, deep=.36, turn=.34, fall=(.90, 1.02, 1.14), lip=.0045, drop=.46, reach=.016, gloss=.05, grain=.055, top=.66),
    'wool':    dict(crisp=1.90, deep=.34, turn=.30, fall=(.92, 1.02, 1.10), lip=.0070, drop=.50, reach=.020, gloss=.00, grain=.070, top=.60),
    'leather': dict(crisp=1.60, deep=.46, turn=.36, fall=(.78, 1.06, 1.24), lip=.0055, drop=.55, reach=.016, gloss=.34, grain=.060, top=.62),
    'hide':    dict(crisp=2.00, deep=.36, turn=.30, fall=(.86, 1.03, 1.16), lip=.0070, drop=.50, reach=.018, gloss=.04, grain=.090, top=.62),
    'fur':     dict(crisp=2.00, deep=.44, turn=.24, fall=(.88, 1.03, 1.14), lip=.0120, drop=.55, reach=.024, gloss=.08, grain=.200, top=.66),
    'cord':    dict(crisp=2.00, deep=.50, turn=.40, fall=(.90, 1.02, 1.12), lip=.0040, drop=.55, reach=.010, gloss=.03, grain=.060, top=.62),
    'metal':   dict(crisp=1.10, deep=.60, turn=.50, fall=(.90, 1.02, 1.16), lip=.0030, drop=.60, reach=.012, gloss=.80, grain=.040, top=.80)}


def grain(name, along, across, z=0.0):
    """a material's fine texture as a multiplier round 1. along: metres down the cloth (a strap's or a hair's length), across: metres over
    it. Coarser than the real thing on purpose: a thread is far under a texel, so what is painted is what a weave leaves at 2 to
    8 mm (linen's thick yarns, wool's fuzz, leather's blotches), and it fades to nothing at a game's distance"""
    k = MATERIALS[name]['grain']; n = lambda a, b, s=0.0: noise(along / a, across / b, z / b + s) - .5
    if name == 'linen': g = .9 * n(.0035, .030, 3) + .9 * n(.030, .0035, 9) + .7 * n(.05, .05, 5)            # thick yarns, both ways
    elif name == 'wool': g = 1.1 * n(.0045, .0045, 3) + .7 * n(.012, .010, 7) + .5 * n(.05, .05, 5)          # fuzz and heather
    elif name == 'leather': g = 1.5 * n(.030, .024, 3) + .7 * n(.010, .008, 7) + .5 * n(.0035, .0035, 5)     # patina, then pores
    elif name == 'hide': g = 1.4 * n(.040, .034, 3) + .8 * n(.011, .009, 7) + .5 * n(.0045, .0045, 5)        # a raw skin's clouds
    elif name == 'fur':                                                                                     # clumps, then hairs, drawn along the lie
        b = across + .006 * (noise(along / .03, across / .02, 11) - .5); g = .9 * (noise(along / .034, b / .011, 3) - .5) + .9 * (noise(along / .020, b / .0036, 7) - .5)
    elif name == 'cord': t = (along / .010 + across / .008); g = 6 * k * _sin(2 * math.pi * t) + .6 * n(.004, .004, 5)            # the lay of the strands
    else: g = .8 * n(.040, .004, 3) + .5 * n(.02, .02, 7)                                                    # metal: scratches
    return 1 + 2 * k * g


# ---------------------------------------------------------------- folds
class Fold:
    """one fold: a ridge along `path` (points on the skin, with the skin's normals there), `w` half wide and `h` high in metres at its
    start, with a valley on each side, the deeper one on the side `under` of its line (1 or -1; 0 even). `spread`: how many times
    wider it is at its end. `ends`: how much of each end eases out (a fold starts hard where the cloth is held: ends=(.06, .6))"""

    def __init__(self, path, normals, w, h, crisp=1.5, under=0, spread=1.6, ends=(.06, .6)):
        self.p, self.n, self.w, self.h, self.crisp, self.under, self.spread, self.ends = path, normals, w, h, crisp, under, spread, ends
        self.at = [0.0]
        for a, b in zip(path, path[1:]): self.at.append(self.at[-1] + math.dist(a, b))
        self.long = self.at[-1] or 1e-9; self.c = tuple(sum(q[k] for q in path) / len(path) for k in range(3))
        self.r = max(math.dist(self.c, q) for q in path) + 3.2 * w * max(1.0, spread)

    def _one(self, p):
        best, t, d, off = 1e9, 0.0, 0.0, 0.0
        for k in range(len(self.p) - 1):
            a, b, n = self.p[k], self.p[k + 1], self.n[k]; e = _sub(b, a); q = _sub(p, a); l = dot(e, e); u = clip(dot(q, e) / l); r = _sub(q, (e[0] * u, e[1] * u, e[2] * u)); m = dot(r, r)
            s = dot(cross(n, e), r); o = _where(m < best, 1, 0) if _is(m) else (m < best)
            t = _where(o, (self.at[k] + u * (self.at[k + 1] - self.at[k])) / self.long, t); d = _where(o, _where(s < 0, -1.0, 1.0), d); best = _where(o, m, best)
        return t, d * _sqrt(best)

    def height(self, p):
        t, d = self._one(p); w = self.w * (1 + (self.spread - 1) * t); x = d / w * (self.under or 1); lo, hi = self.ends
        env = smooth(0, max(lo, 1e-3), t) * smooth(1, 1 - max(hi, 1e-3), t); ax = _max(x, -x); near = .62 if self.under else .42; far = .20 if self.under else .42
        # past the path's ends the ridge rounds off
        ridge = _exp(-ax ** self.crisp) - near * _exp(-((x - 1.45) / .62) ** 2) - far * _exp(-((x + 1.55) / .70) ** 2)
        return self.h * env * ridge


def height(folds, p):
    """how far the folds lift the cloth at p, in metres (valleys under 0)"""
    if not _is(p[0]): return sum(f.height(p) for f in folds if math.dist(f.c, p) < f.r)
    np = _np(); out = np.zeros(p[0].shape)
    for f in folds:
        i = np.nonzero((p[0] - f.c[0]) ** 2 + (p[1] - f.c[1]) ** 2 + (p[2] - f.c[2]) ** 2 < f.r ** 2)
        if len(i[0]): out[i] += f.height((p[0][i], p[1][i], p[2][i]))
    return out


def relief(lift, p, n, up, name, deep=.006, eps=.0016, strength=1.0):
    """the light a lifted surface catches over the bare one, as a multiplier. lift: a function of a point giving the cloth's height;
    n: the mesh's smooth normal; up: the way up for that spot (a shorter vector gives weaker light: up_in_motion); deep: the
    height in metres of a full fold. Returns (multiplier, height / deep)"""
    m = MATERIALS[name]; ax = _where(_max(n[1], -n[1]) < .9, 0.0, 1.0); t = unit(cross((ax, 1.0 - ax, n[0] * 0.0), n)); b = cross(n, t); h = lift(p)
    gt, gb = (lift(_add(p, t, eps)) - h) / eps, (lift(_add(p, b, eps)) - h) / eps
    q = unit(tuple(n[k] - gt * t[k] - gb * b[k] for k in range(3))); x = h / deep
    v = (1 + .55 * strength * (dot(q, up) - dot(n, up))) * (1 - m['turn'] * strength * (1 - dot(q, n)) * 1.6)
    v = v * (1 + strength * (_where(x < 0, m['deep'] * _max(x, -1.0), .06 * _min(x, 1.0))))
    return clip(v, .34, 1.42), x


def edge(d, name, down=0.0, stitch=0.0):
    """a garment's end. d: metres from the edge, + on the garment; down: which way the edge faces, 1 a hem over what hangs below, -1 a top
    edge, 0 the side. Returns (cover, multiplier on the garment, multiplier on what is under it)"""
    m = MATERIALS[name]; t = m['lip']; on = 1 + (.16 - .10 * down) * _exp(-((d - .55 * t) / (.45 * t)) ** 2) - .34 * _exp(-((d - 1.55 * t) / (.45 * t)) ** 2) * (.55 if not stitch else 1.0)
    if stitch: on = on - .15 * _exp(-((d - stitch) / .0026) ** 2) + .06 * _exp(-((d - stitch - .0055) / .0028) ** 2)
    under = 1 - m['drop'] * (.72 + .28 * down) * _exp(-(_max(-d, 0.0) / (m['reach'] * (.75 + .35 * down))) ** 1.15)
    return _where(d >= 0, 1.0, 0.0), on, under


def paint(base, v, name, shine=0.0):
    """a material's colour (0 to 1 a channel) at light v (1 the plain colour): shade falls at the material's own rates, light and shine lift it
    toward a paler tone and stop at its `top`"""
    m = MATERIALS[name]; f = m['fall']; s = clip(m['gloss'] * shine); lum = .299 * base[0] + .587 * base[1] + .114 * base[2]; out = []
    for k in range(3):
        c = base[k] * _max(v, .02) ** f[k]; c = c + (min(1.0, .52 + .60 * base[k]) - c) * s
        knee = m['top'] * (.55 + .45 * base[k] / max(lum, 1e-3)); out.append(_where(c > .85 * knee, .85 * knee + .15 * knee * (1 - _exp(-(c - .85 * knee) / (.15 * knee))), c))
    return tuple(out)


# ---------------------------------------------------------------- the common kinds of fold, from paths on a surface
# place(a, b) gives (point, normal) on the skin, or None off it: usually degrees round a limb and metres along it, by a ray from its axis
def fan(place, origin, to, w, h, **kw):
    """folds that leave one held point: a pull from an armpit, a crotch, a strap"""
    out = []
    for a, b in to: out.append(along(place, [(origin[0] + (a - origin[0]) * k / 8.0, origin[1] + (b - origin[1]) * k / 8.0) for k in range(9)], w, h, **kw))
    return out


def drag(place, a0, b0, a1, b1, w, h, sag=0.0, **kw):
    """one long soft fold from (a0, b0) to (a1, b1), hanging `sag` metres in the middle (- down)"""
    return along(place, [(a0 + (a1 - a0) * k / 10, b0 + (b1 - b0) * k / 10 + sag * math.sin(math.pi * k / 10)) for k in range(11)], w, h, **dict(dict(spread=1.3, ends=(.25, .40)), **kw))


def zigzag(place, turns, w, h, **kw):
    """the folds of a joint closed up (inside an elbow, behind a knee, a trouser leg stacked on a boot): each (from, to) starts beside the
    end of the one before, never as rings right round the limb"""
    return [drag(place, *u, *v, w, h, **dict(dict(under=1 if u[0] < v[0] else -1, spread=1.0, ends=(.30, .48)), **kw)) for u, v in turns]


def gathers(place, a0, a1, b, lengths, w, h, seed=0, **kw):
    """short pipes that leave a line the cloth is drawn in by (a belt, a cuff, a yoke), unevenly spaced: lengths, one a fold, + up"""
    out = []; n = len(lengths)
    for k, l in enumerate(lengths):
        a = a0 + (a1 - a0) * (k + .5 + .5 * (_hash(k, seed, 1) - .5)) / n; lean = (a1 - a0) / n * .5 * (_hash(k, seed, 2) - .5) * 2
        out.append(along(place, [(a + lean * (j / 6.0) ** 1.5, b + l * j / 6.0) for j in range(7)], w * (.8 + .5 * _hash(k, seed, 3)), h * (.75 + .5 * _hash(k, seed, 4)), **kw))
    return out


def along(place, ab, w, h, **kw):
    """one fold through the points ab. Where place finds no skin (None), or jumps to another part of the body, the path is cut and its
    longest piece kept; with under half of it left there is no fold"""
    q = [place(a, b) for a, b in ab]; d = sorted(math.dist(u[0], v[0]) for u, v in zip(q, q[1:]) if u and v); far = 2.5 * d[len(d) // 2] + 1e-4 if d else 0; runs = [[]]
    for p in q:
        if p and runs[-1] and math.dist(runs[-1][-1][0], p[0]) > far or not p: runs.append([])
        if p: runs[-1].append(p)
    r = max(runs, key=len)
    if len(r) < max(2, len(q) / 2): return Fold([(9e3, 9e3, 9e3), (9e3, 9e3, 9.1e3)], [(0, 0, 1)] * 2, w, 0.0)
    return Fold([p for p, _ in r], [n for _, n in r], w, h, **kw)


# ---------------------------------------------------------------- the way up, over every clip
def bone_matrices(A, clip, phase):
    """per joint its bind-to-posed 4x4 (rows) at phase 0 to 1 of a clip. A: gltf_io.read_gltf's asset"""
    def mat(q, d):
        x, y, z, w = q; l = math.sqrt(x * x + y * y + z * z + w * w) or 1; x, y, z, w = x / l, y / l, z / l, w / l
        return [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w), d[0]], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w), d[1]], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y), d[2]], [0, 0, 0, 1]]
    def mul(a, b): return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]
    raw = base64.b64decode(A['anims'][clip]['k']); k = struct.unpack('<%df' % (len(raw) // 4), raw); p = 0; n = len(A['bones']); local = []
    def at(keys): return next((q for q in keys if q[0] >= phase), keys[-1])[1:] if keys else None
    for b in range(n):
        nr, nt = int(k[p]), int(k[p + 1]); p += 2; rot = [k[p + 5 * i:p + 5 * i + 5] for i in range(nr)]; p += 5 * nr; mov = [k[p + 4 * i:p + 4 * i + 4] for i in range(nt)]; p += 4 * nt
        local.append(mat(at(rot) or A['rest'][7 * b:7 * b + 4], at(mov) or A['rest'][7 * b + 4:7 * b + 7]))
    done = {}
    def world(b):
        if b not in done: q = A['parent'][b]; done[b] = local[b] if q is None or q < 0 or q == b else mul(world(q), local[b])
        return done[b]
    return [mul(world(b), mat(A['inv'][7 * b:7 * b + 4], A['inv'][7 * b + 4:7 * b + 7])) for b in range(n)]


def up_in_motion(weights, joints, frames):
    """per vertex, the world's up in the bind pose's frame, averaged over posed frames: along a hanging arm it points at the shoulder, on a
    limb that swings every way it is short, so the light painted there is weak. weights, joints: per vertex, 4 each; frames: a list of
    (weight, per joint its bind-to-posed matrix as rows: bone_matrices)"""
    tot = sum(w for w, _ in frames); J = [[sum(w * M[j][1][k] for w, M in frames) / tot for k in range(3)] for j in range(len(frames[0][1]))]
    return [tuple(sum(w * J[int(j)][k] for w, j in zip(ws, js)) for k in range(3)) for ws, js in zip(weights, joints)]


# ---------------------------------------------------------------- skin
SKIN_FALL = (.75, 1.04, 1.27)                               # red falls slowest, so skin's shade is warm (study: the face's paint)
def skin(base, v, flush=0.0, fall=SKIN_FALL):
    """skin at light v, flush 0 to 1 where blood shows (knuckles, elbows, knees, ears): redder at the same lightness"""
    f = clip(flush); return tuple(base[k] * _max(v, .02) ** fall[k] * (1 + f * (.07, -.05, -.05)[k]) for k in range(3))


# ---------------------------------------------------------------- a sheet of the materials
SWATCH = {'linen': (.630, .574, .482), 'wool': (.400, .312, .222), 'leather': (.275, .176, .115), 'hide': (.47, .36, .25), 'fur': (.30, .235, .175), 'cord': (.50, .40, .29), 'metal': (.66, .53, .29)}


def swatch(name, size=128, metres=.16):
    """one material as a flap of cloth over skin, upright, lit only by its paint: rows of (r, g, b)"""
    place = lambda a, b: ((a, b, 0.0), (0.0, 0.0, 1.0)); w, h, folds = .0085, .0062, []
    if name not in ('metal', 'cord'): folds = [drag(place, .030, .175, .040, .045, w, h, spread=1.6, ends=(.05, .45)), drag(place, .070, .180, .092, .040, w * 1.3, h * 1.2, under=1, spread=1.7, ends=(.05, .40)), drag(place, .128, .178, .134, .055, w, h, under=-1, spread=1.6, ends=(.05, .5))]
    out = []
    for j in range(size):
        row = []
        for i in range(size):
            x, y = (i + .5) / size * metres, (1 - (j + .5) / size) * metres; d = y - .034 - .002 * math.sin(x * 60); v, _ = relief(lambda p: height(folds, p), (x, y, 0.0), (0.0, 0.0, 1.0), (-.45, .72, .35), name); g = grain(name, y, x)
            if name == 'cord': r_ = (x % .022) / .022 * 2 - 1; v = v * (1.12 - .55 * r_ * r_)
            c, on, under = edge(d, name, 1, .012 if name in ('linen', 'wool', 'leather', 'hide') else 0.0); shine = .8 * _exp(-((y - .115 + x * .25) / .024) ** 2)
            row.append(paint(SWATCH[name], v * g * on, name, shine) if c else skin((.62, .43, .33), under))
        out.append(row)
    return out


def sheet(path, size=128):
    """every material side by side, as a PNG (needs Pillow)"""
    from PIL import Image
    im = Image.new('RGB', (len(SWATCH) * (size + 6) - 6, size), (40, 42, 48))
    for k, name in enumerate(SWATCH):
        q = Image.new('RGB', (size, size)); q.putdata([tuple(int(255 * clip(c) + .5) for c in px) for row in swatch(name, size) for px in row]); im.paste(q, (k * (size + 6), 0))
    im.save(path)


if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == '--swatches': sheet(sys.argv[2]); print('wrote %s: %s' % (sys.argv[2], ', '.join(SWATCH)))
    else: print(__doc__ + '\n\n  python cloth.py --swatches out.png    draws every material side by side (needs Pillow)')

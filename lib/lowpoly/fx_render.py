"""Pictures of an effect: a descriptor (lowpoly/fx.py) drawn at given times from a game camera, over a dark, a mid and a light
ground, with the measured games' blends (contract 15 of fx.py). Needs Pillow; no numpy.

An additive glow that looks rich over black is gone over snow, and dark smoke that reads over sand is gone over a cave
floor: so every sheet shows the same frames over three grounds.

API
  Textures(folder=None)               sprites by id: <folder>/<id>.png when there is one, else fx_textures.make(id)
  Camera(yaw=35, pitch=35, width_m=6, look_at=(0, 1, 0), size=(256, 256), dist=14)       a 3/4 game camera 14 m off; width_m
                                      is what the frame spans at look_at. yaw 0 looks at the figure's face, 90 at its left side
  fit_camera(sim, times, size, **over)          one that holds the figure and everything that shows
  render(sim, t, cam, tex, grounds=('dark', 'mid', 'light'), figure=True) -> [Pillow RGB image per ground]
                                      figure: False for none, or [x, y, z] to stand it aside (preview.figure: a torch, a pool)
                                      a ground may also be a colour (0..255, 3), then no plane, grid or figure is drawn on it
  pick_times(sim, n)                  n times spread over the effect, denser over its fast start
  sheet(effect, out, times=None, frames=12, size=256, ...) -> report dict; writes sheet.png and frames/<ground>_<k>.png
The figure is a grey capsule 1.8 m tall (fx.StandRig's sockets); with a model (ModelRig) it is the model, posed by its clip.
Limits: things are sorted by their centres against the figure, not per pixel; a strip that crosses itself shows its nearer layer
once; a light is a pool on the ground and a tint on the figure, no shadows."""
import base64, json, math, os, struct, sys

if __name__ == '__main__' or 'lowpoly' not in sys.modules: sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from PIL import Image, ImageChops, ImageDraw, ImageFont  # noqa: E402
from lowpoly import fx, fx_textures  # noqa: E402
from lowpoly.fx import _add, _sub, _mul, _dot, _cross, _norm, _lerp, basis, turn, TAU, INF  # noqa: E402

GROUNDS = {'dark': ((26, 27, 33), (17, 18, 24)), 'mid': ((104, 98, 82), (70, 72, 74)), 'light': ((206, 202, 192), (176, 182, 188))}    # ground, backdrop


# ------------------------------------------------------------------ textures
class Textures:
    def __init__(self, folder=None): self.folder, self.got = folder, {}

    def image(self, id):
        p = self.folder and os.path.join(self.folder, id + '.png')
        if p and os.path.isfile(p): return Image.open(p).convert('RGBA')
        try: return fx_textures.make(id)
        except KeyError: raise fx.FxError('no texture %r (in %s, or: %s)' % (id, self.folder or 'no folder', ', '.join(fx_textures.SPRITES)))

    def get(self, id, blend, frame=None, sheet=None, rim=False):
        """(colour image L or RGB, mask L or None): what the blend adds or lays down, as mip chains. rim: the colour image is RGB, the share of the texel
        that takes the layer's colour in red and the share that takes its rim in green (contract 15), which _tinted mixes"""
        rim = rim and id is not None; key = (id, blend, frame if sheet else None, rim)
        if key in self.got: return self.got[key]
        if id is None: im = Image.new('RGBA', (4, 4), (255, 255, 255, 255))
        else: im = self.image(id)
        if sheet:
            c, r = sheet; w, h = im.width // c, im.height // r; x, y = frame % c * w, frame // c * h; im = im.crop((x, y, x + w, y + h))
        R, G, B, A = im.split(); grey = all(d.getextrema()[1] <= 3 for d in (ImageChops.difference(R, G), ImageChops.difference(G, B)))
        col = R if grey else Image.merge('RGB', (R, G, B))
        if blend == 'alpha' and grey and fx_textures.SPRITES.get(id, {}).get('class') == 'energy': col = Image.new('L', im.size, 255); R = A
        elif blend == 'add': col = ImageChops.multiply(R, A) if grey else Image.merge('RGB', [ImageChops.multiply(x, A) for x in (R, G, B)])
        if rim: core = R.point(CORE); col = col.convert('L'); col = Image.merge('RGB', (ImageChops.multiply(col, core), ImageChops.multiply(col, ImageChops.invert(core)), Image.new('L', im.size)))
        self.got[key] = got = (_mips(col), _mips(A) if blend == 'alpha' else None, id is None)
        return got


CORE = [int(255 * s * s * (3 - 2 * s) + 0.5) for i in range(256) for s in [min(1.0, max(0.0, (i / 255.0 - 0.25) / 0.55))]]       # smoothstep(.25, .8): rim to core


def _mips(im):
    out = [im]
    while min(out[-1].size) > 2: out.append(out[-1].resize((max(1, out[-1].width // 2), max(1, out[-1].height // 2)), Image.BOX))
    return out


def _level(mips, px):
    """the smallest level still at least px wide"""
    k = 0
    while k + 1 < len(mips) and min(mips[k + 1].size) >= px: k += 1
    return k


# ------------------------------------------------------------------ camera
class Camera:
    def __init__(self, yaw=35, pitch=35, width_m=6, look_at=(0, 1, 0), size=(256, 256), dist=14.0):
        y, p = math.radians(yaw), math.radians(pitch); self.size = size; self.look, self.width, self.yaw, self.pitch = tuple(look_at), width_m, yaw, pitch
        self.back = (math.sin(y) * math.cos(p), math.sin(p), math.cos(y) * math.cos(p))              # from the subject to the camera
        self.right = _norm(_cross((0.0, 1.0, 0.0), self.back), (1.0, 0.0, 0.0)); self.up = _cross(self.back, self.right)
        self.dist = max(dist, width_m * 1.2); self.eye = _add(self.look, _mul(self.back, self.dist)); self.k = size[0] / float(width_m) * self.dist

    def project(self, p):
        """(x, y in pixels, depth in metres, pixels a metre there)"""
        d = _sub(p, self.eye); z = max(0.3, -_dot(d, self.back)); s = self.k / z
        return self.size[0] / 2 + _dot(d, self.right) * s, self.size[1] / 2 - _dot(d, self.up) * s, z, s


def fit_camera(sim, times, size, yaw=35, pitch=35, width_m=None, look_at=None):
    """frames the figure and what shows (instances at least a tenth as strong as the layer's best), outliers cut at 4%"""
    if width_m and look_at: return Camera(yaw, pitch, width_m, look_at, size)
    probe = Camera(yaw, pitch, 6, (0, 1, 0), (600, 600)); xs, ys = [], []
    for t in times:
        for it in sim.state(t):
            if it['alpha'] < 0.06 or it['primitive'] == 'light': continue
            r = max(it['size'], it.get('height', 0)) * 0.35 if it['primitive'] not in ('tube', 'beam', 'ribbon') else 0.0; ps = [it['pos']]
            if it['primitive'] == 'tube':
                e1, d, e2 = basis(it['axis'])
                ps = [_add(_add(it['pos'], _mul(d, it[h])), _mul(e, s * it[q])) for h, q in (('bottom', 'r_bottom'), ('top', 'r_top')) for e in (e1, e2) for s in (-1, 1)]
            elif 'points' in it: ps = it['points'][::3] + it['points'][-1:] + it.get('edge', [])[::3]
            for p in ps:
                a, b, _, s = probe.project(p); xs += [(a - r * s, 1), (a + r * s, 1)]; ys += [(b - r * s, 1), (b + r * s, 1)]
    def bound(v, keep):
        v = sorted(x for x, _ in v); n = len(v); k = int(n * 0.02)
        return (min(keep[0], v[k]), max(keep[1], v[n - 1 - k])) if n else keep
    b = [probe.project((x, y, z)) for x in (-.35, .35) for z in (-.35, .35) for y in (0, 1.85)]
    x0, x1 = bound(xs, (min(p[0] for p in b), max(p[0] for p in b))); y0, y1 = bound(ys, (min(p[1] for p in b), max(p[1] for p in b)))
    s = 600 / 6.0; cx, cy = (x0 + x1) / 2 - 300, 300 - (y0 + y1) / 2
    w = width_m or max(2.4, min(40.0, 1.12 * max((x1 - x0) / s, (y1 - y0) / s * size[0] / size[1])))
    return Camera(yaw, pitch, w, look_at or _add((0, 1, 0), _add(_mul(probe.right, cx / s), _mul(probe.up, cy / s))), size)


# ------------------------------------------------------------------ drawing
class _Paint:
    """one frame on every ground at once: each sprite is resampled once and blended on each"""
    def __init__(self, images): self.im = images; self.W, self.H = images[0].size

    def lay(self, box, col, mask, tint, alpha, blend, rim=None):
        """rim: the second tint of a colour image made with one (Textures.get). col: L or RGB image the size of box; add: dst + col * tint * alpha; alpha: lerp to col * tint by mask * alpha"""
        if blend == 'alpha':
            m = mask.point([int(i * alpha + 0.5) for i in range(256)])
            if m.getextrema()[1] == 0: return
            src = _tinted(col, tint, rim)
            for im in self.im: im.paste(src, box, m)
            return
        src = _tinted(col, _mul(tint, alpha), rim and _mul(rim, alpha))
        for im in self.im: im.paste(ImageChops.add(im.crop(box), src), box)

    def piece(self, quads, tex, tint, alpha, blend, tris=False, rim=None):
        """several quads of ONE surface as one layer (each pixel drawn once, so seams never add up). quads: (4 points, 4 uvs, strength). tris: the
        quads narrow by their shape (a cone, a ring, a tail), not by distance: drawn as the two triangles an engine draws. As one quad the warp
        would take the narrow end for the far end and stretch the image toward it"""
        cols, masks, flat = tex
        xs = [p[0] for q in quads for p in q[0]]; ys = [p[1] for q in quads for p in q[0]]
        x0, y0, x1, y1 = max(0, int(math.floor(min(xs)))), max(0, int(math.floor(min(ys)))), min(self.W, int(math.ceil(max(xs))) + 1), min(self.H, int(math.ceil(max(ys))) + 1)
        if x1 <= x0 or y1 <= y0: return
        bw, bh = x1 - x0, y1 - y0; mode = cols[0].mode; C = Image.new(mode, (bw, bh)); M = Image.new('L', (bw, bh)) if masks else None
        for dst, uv, k in quads:
            if k <= 0.004: continue
            d = [(p[0] - x0, p[1] - y0) for p in dst]
            qx0, qy0 = max(0, int(math.floor(min(p[0] for p in d)))), max(0, int(math.floor(min(p[1] for p in d))))
            qx1, qy1 = min(bw, int(math.ceil(max(p[0] for p in d))) + 1), min(bh, int(math.ceil(max(p[1] for p in d))) + 1)
            if qx1 <= qx0 or qy1 <= qy0: continue
            size = (qx1 - qx0, qy1 - qy0); poly = Image.new('L', size); ImageDraw.Draw(poly).polygon([(p[0] - qx0, p[1] - qy0) for p in d], fill=255)
            if flat:
                (C if not masks else M).paste(int(255 * k + .5) if not masks else int(255 * k + .5), (qx0, qy0, qx1, qy1), poly)
                if masks: C.paste(255 if mode == 'L' else (255, 255, 255), (qx0, qy0, qx1, qy1), poly)
                continue
            du = max(abs(a[0] - b[0]) for a in uv for b in uv) or 1.0; dv = max(abs(a[1] - b[1]) for a in uv for b in uv) or 1.0
            wide = max(math.dist(d[0], d[1]), math.dist(d[3], d[2])) / du; high = max(math.dist(d[0], d[3]), math.dist(d[1], d[2])) / dv
            lv = _level(cols, min(wide, high) * 0.9)
            for part in ((0, 1, 2), (0, 2, 3)) if tris else ((0, 1, 2, 3),):
                at = [(d[i][0] - qx0, d[i][1] - qy0) for i in part]
                if tris: poly = Image.new('L', size); ImageDraw.Draw(poly).polygon(at, fill=255)
                for src, out in ((cols, C), (masks, M)):
                    if not src: continue
                    s = _warp(src[lv], size, at, [uv[i] for i in part])
                    if s is None: continue
                    if k < 0.999 and (out is M or not masks): s = s.point([int(i * k + .5) for i in range(256)] * len(s.getbands()))
                    out.paste(s, (qx0, qy0), poly)
        self.lay((x0, y0, x1, y1), C, M, tint, alpha, blend, None if flat else rim)

    def sprite(self, tex, x, y, w, h, ang, tint, alpha, blend, rim=None):
        """a camera-facing image w x h pixels, turned by ang (counter-clockwise on screen)"""
        a0 = 1.0
        if w < 1.6: a0 *= w / 1.6; w = 1.6
        if h < 1.6: a0 *= h / 1.6; h = 1.6
        alpha *= a0; c, s = math.cos(ang), math.sin(ang); ex, ey = (abs(w * c) + abs(h * s)) / 2, (abs(w * s) + abs(h * c)) / 2
        x0, y0, x1, y1 = max(0, int(math.floor(x - ex))), max(0, int(math.floor(y - ey))), min(self.W, int(math.ceil(x + ex)) + 1), min(self.H, int(math.ceil(y + ey)) + 1)
        if x1 <= x0 or y1 <= y0 or max(tint) * alpha < 0.002: return
        cols, masks, _ = tex; lv = _level(cols, min(w, h) * 0.9)
        def cut(im):
            sx, sy = im.width / w, im.height / h        # screen offset -> image: turn back by ang, then scale
            return im.transform((x1 - x0, y1 - y0), Image.AFFINE, (c * sx, -s * sx, im.width / 2 + (c * (x0 - x) - s * (y0 - y)) * sx,
                                                                   s * sy, c * sy, im.height / 2 + (s * (x0 - x) + c * (y0 - y)) * sy), Image.BILINEAR)
        self.lay((x0, y0, x1, y1), cut(cols[lv]), cut(masks[lv]) if masks else None, tint, alpha, blend, None if tex[2] else rim)


def _tinted(col, tint, rim=None):
    if rim: return col.convert('RGB', (tint[0], rim[0], 0, 0, tint[1], rim[1], 0, 0, tint[2], rim[2], 0, 0))
    lut = [[min(255, int(i * c + 0.5)) for i in range(256)] for c in tint]
    return Image.merge('RGB', [col.point(l) for l in lut]) if col.mode == 'L' else col.point(lut[0] + lut[1] + lut[2])


_TILED = {}


def _tiled(im, nu, nv):
    """the image repeated nu x nv with a 2-pixel border (wrapped in u, held in v), so that an edge never samples the empty outside"""
    key = (id(im), nu, nv); got = _TILED.get(key)
    if got: return got[1]
    w, h = im.size; T = Image.new(im.mode, (w * nu + 4, h * nv + 4))
    for b in range(nv):
        for a in range(-1, nu + 1): T.paste(im, (2 + a * w, 2 + b * h))
    for y, src in ((0, 2), (1, 2), (h * nv + 2, h * nv + 1), (h * nv + 3, h * nv + 1)): T.paste(T.crop((0, src, T.width, src + 1)), (0, y))
    if len(_TILED) > 400: _TILED.clear()
    _TILED[key] = (im, T)                                       # holds im, so its id stays its own
    return T


def _warp(im, size, d, uv):
    """im resampled so that its uv corners land on the points d (four, or a triangle's three); repeats when a uv leaves 0..1"""
    u0, v0 = math.floor(min(p[0] for p in uv) + 1e-6), math.floor(min(p[1] for p in uv) + 1e-6)
    nu, nv = (int(math.ceil(max(p[k] for p in uv) - o - 1e-4)) for k, o in ((0, u0), (1, v0)))
    T = _tiled(im, min(8, max(1, nu)), min(8, max(1, nv)))
    S = [((p[0] - u0) * im.width + 2, (p[1] - v0) * im.height + 2) for p in uv]
    m = _homography(d, S) if len(d) == 4 else None
    if m: return T.transform(size, Image.PERSPECTIVE, m, Image.BILINEAR)
    keep = [0]                                                       # a corner fell on another (a cone's tip): three points
    for i in range(1, len(d)):
        if all(math.dist(d[i], d[k]) > 0.05 for k in keep): keep.append(i)
    if len(keep) < 3: return None
    a, b, c = (d[i] for i in keep[:3]); A, B, C = (S[i] for i in keep[:3]); det = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
    if abs(det) < 1e-6: return None
    out = []
    for k in (0, 1):
        p = ((B[k] - A[k]) * (c[1] - a[1]) - (C[k] - A[k]) * (b[1] - a[1])) / det; q = ((C[k] - A[k]) * (b[0] - a[0]) - (B[k] - A[k]) * (c[0] - a[0])) / det
        out += [p, q, A[k] - p * a[0] - q * a[1]]
    return T.transform(size, Image.AFFINE, out, Image.BILINEAR)


def _sq(q):
    """the 3x3 that takes the unit square's corners (0,0) (1,0) (1,1) (0,1) to q"""
    (x0, y0), (x1, y1), (x2, y2), (x3, y3) = q; sx, sy = x0 - x1 + x2 - x3, y0 - y1 + y2 - y3
    dx1, dx2, dy1, dy2 = x1 - x2, x3 - x2, y1 - y2, y3 - y2; det = dx1 * dy2 - dx2 * dy1
    if abs(det) < 1e-6: return None
    g, h = (sx * dy2 - dx2 * sy) / det, (dx1 * sy - sx * dy1) / det
    return (x1 - x0 + g * x1, x3 - x0 + h * x3, x0, y1 - y0 + g * y1, y3 - y0 + h * y3, y0, g, h, 1.0)


def _homography(d, s):
    """Pillow's eight numbers for output points d reading source points s, or None when d is degenerate"""
    for i in range(4):
        a, b, c = d[i], d[(i + 1) % 4], d[(i + 2) % 4]
        if abs((b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])) < 0.02: return None
    D, S = _sq(d), _sq(s)
    if not D or not S: return None
    a, b, c, e, f, g, h, i, j = D
    I = (f * j - g * i, c * i - b * j, b * g - c * f, g * h - e * j, a * j - c * h, c * e - a * g, e * i - f * h, b * h - a * i, a * f - b * e)
    m = [sum(S[3 * r + k] * I[3 * k + q] for k in range(3)) for r in range(3) for q in range(3)]
    return None if abs(m[8]) < 1e-9 else [x / m[8] for x in m[:8]]


def _facing(quad):
    """the sign of a screen quad's area: which side of the surface is seen"""
    return sum(quad[i][0] * quad[(i + 1) % 4][1] - quad[(i + 1) % 4][0] * quad[i][1] for i in range(4))


SUN = _norm((0.45, 0.8, 0.35))


def draw_item(P, cam, tex, it, half=None):
    """one draw item; half: for tube and sphere, 'back' or 'front' only"""
    prim, blend, tint, al = it['primitive'], it['blend'], it['colour'], it['alpha']
    if al <= 0.002 or prim == 'light': return
    if prim == 'mesh': return _mesh(P, cam, it)
    T = tex.get(it['texture'], blend, it.get('frame'), it.get('sheet'), bool(it.get('rim'))); rim = it.get('rim'); ou, ov = it.get('uv_offset', (0.0, 0.0)); pos = it['pos']
    if prim == 'sprite':
        w, h = it['size'], it['height']
        if w <= 0 or h <= 0: return
        if it['align'] == 'ground': return _flat(P, cam, T, pos, (0.0, 1.0, 0.0), w, h, it)
        x, y, z, s = cam.project(pos)
        if it['align'] == 'camera': return P.sprite(T, x, y, w * s, h * s, it['angle'], tint, al, blend, rim)
        d = _norm(it['velocity'] if it['align'] == 'velocity' else it['axis']); a, b = cam.project(_sub(pos, _mul(d, h / 2))), cam.project(_add(pos, _mul(d, h / 2)))
        dx, dy = b[0] - a[0], b[1] - a[1]; l = math.hypot(dx, dy); ang = math.atan2(dx, -dy) if l > 1e-6 else 0.0
        return P.sprite(T, x, y, w * s, max(l, w * s * 0.5), -ang, tint, al, blend, rim)
    if prim in ('disc', 'decal'):
        if it['size'] > 0: _flat(P, cam, T, pos if prim == 'disc' else (pos[0], pos[1] + 0.01, pos[2]), it['axis'] if prim == 'disc' else (0.0, 1.0, 0.0), it['size'], it['size'], it)
        return
    if prim in ('beam', 'ribbon'): return _strip(P, cam, T, it)
    e1, d, e2 = basis(it['axis']); n = it.get('segments', 14); ru, rv = it['uv_repeat']; ang = it['angle']; ou += 0.0
    def at(r, h, k): a = ang + TAU * k / n; return _add(_add(pos, _mul(d, h)), _add(_mul(e1, r * math.cos(a)), _mul(e2, r * math.sin(a))))
    if prim == 'ring': rows = [(it['r_out'], 0.0, 0.0), (it['r_in'], 0.0, 1.0)]
    elif prim == 'tube': rows = [(it['r_bottom'], it['bottom'], 0.0), (it['r_top'], it['top'], 1.0)]
    else: rows = [(it['size'] / 2 * math.sin(math.pi * k / 8), it['size'] / 2 * math.cos(math.pi * k / 8), k / 8.0) for k in range(9)]
    if max(abs(r[0]) for r in rows) <= 1e-4: return
    outward = prim == 'tube' and rows[0][1] <= rows[1][1]           # a rising tube's outside winds the other way from a sphere read pole down
    back, front = [], []
    for (ra, ha, va), (rb, hb, vb) in zip(rows, rows[1:]):
        A = [cam.project(at(ra, ha, k))[:2] for k in range(n + 1)]; B = [cam.project(at(rb, hb, k))[:2] for k in range(n + 1)]
        if it['uv_flip']: va, vb = 1 - va, 1 - vb
        for k in range(n):
            q = (A[k], A[k + 1], B[k + 1], B[k]); u0, u1 = ru * k / n + ou, ru * (k + 1) / n + ou
            uv = ((u0, va * rv + ov), (u1, va * rv + ov), (u1, vb * rv + ov), (u0, vb * rv + ov)); f = _facing(q)
            if abs(f) > 0.02: (front if (f > 0) == outward else back).append((q, uv, 1.0))
    if prim == 'ring': back, front = [], back + front
    for name, qs in (('back', back), ('front', front)):
        if qs and half in (None, name): P.piece(qs, T, tint, al, blend, True, rim)


def _flat(P, cam, T, pos, axis, w, h, it):
    """an image lying in the plane of an axis"""
    e1, d, e2 = basis(axis); a = it['angle']; x = _add(_mul(e1, math.cos(a)), _mul(e2, math.sin(a))); y = _cross(x, d)
    c = [cam.project(_add(pos, _add(_mul(x, sx * w / 2), _mul(y, -sy * h / 2))))[:2] for sx, sy in ((-1, 1), (1, 1), (1, -1), (-1, -1))]
    ou, ov = it.get('uv_offset', (0.0, 0.0)); P.piece([(c, ((ou, ov), (1 + ou, ov), (1 + ou, 1 + ov), (ou, 1 + ov)), 1.0)], T, it['colour'], it['alpha'], it['blend'], rim=it.get('rim'))


def _strip(P, cam, T, it):
    """a beam or a ribbon: a strip through its points, its width turned to the camera (or to the blade's other edge)"""
    pts = it['points']; n = len(pts); sc = [cam.project(p) for p in pts]; L, R = [], []; w = it['size']; W = it.get('widths', [1.0] * n)
    if 'edge' in it:                                   # the blade: from the socket's path toward the tip's, narrowing with the width curve
        for a, b, k in zip(pts, it['edge'], W): L.append(cam.project(_lerp(b, a, k))[:2]); R.append(cam.project(b)[:2])
    else:
        for i in range(n):
            a, b = sc[max(0, i - 1)], sc[min(n - 1, i + 1)]; dx, dy = b[0] - a[0], b[1] - a[1]; l = math.hypot(dx, dy)
            nx, ny = (-dy / l, dx / l) if l > 1e-6 else (0.0, 1.0); h = max(0.4, w * W[i] * sc[i][3] / 2)
            L.append((sc[i][0] + nx * h, sc[i][1] + ny * h)); R.append((sc[i][0] - nx * h, sc[i][1] - ny * h))
    ou, ov = it.get('uv_offset', (0.0, 0.0)); us = [k / float(n - 1) for k in range(n)] if it['primitive'] == 'beam' else [1 - s for s in it['shares']]
    al = it.get('alphas', [1.0] * n); qs = []
    if it['primitive'] == 'beam' and it.get('repeat_m'):
        run = [0.0]
        for a, b in zip(pts, pts[1:]): run.append(run[-1] + math.dist(a, b) / it['repeat_m'])
        us = run
    for i in range(n - 1):
        q = (L[i], L[i + 1], R[i + 1], R[i])
        if abs(_facing(q)) > 0.02: qs.append((q, ((us[i] + ou, ov), (us[i + 1] + ou, ov), (us[i + 1] + ou, 1 + ov), (us[i] + ou, 1 + ov)), (al[i] + al[i + 1]) / 2))
    if qs: P.piece(qs, T, it['colour'], it['alpha'], it['blend'], True, it.get('rim'))


def _mesh(P, cam, it):
    M = fx.MESHES.get(it['shape'] if not it['file'] else 'chunk') or fx.MESHES['chunk']; s = it['size']; e1, d, e2 = basis(it['axis'])
    if s <= 0: return
    V = []
    for v in M['verts']:
        v = turn(v, it['spin_axis'], it['angle']) if it['spin_axis'] else v
        V.append(_add(it['pos'], _mul(_add(_add(_mul(e1, v[0]), _mul(d, v[1])), _mul(e2, v[2])), s)))
    S = [cam.project(p) for p in V]; xs, ys = [p[0] for p in S], [p[1] for p in S]
    x0, y0, x1, y1 = max(0, int(min(xs))), max(0, int(min(ys))), min(P.W, int(max(xs)) + 2), min(P.H, int(max(ys)) + 2)
    if x1 <= x0 or y1 <= y0: return
    C = Image.new('RGB', (x1 - x0, y1 - y0)); A = Image.new('L', C.size); dc, da = ImageDraw.Draw(C), ImageDraw.Draw(A)
    for f in sorted(M['faces'], key=lambda f: -sum(S[i][2] for i in f)):
        n = _norm(_cross(_sub(V[f[1]], V[f[0]]), _sub(V[f[2]], V[f[0]])))
        see = _dot(n, _norm(_sub(cam.eye, V[f[0]])))
        if see <= 0: continue
        col = _lerp(it['colour'], it['rim'], 1 - see) if it.get('rim') else it['colour']; k = 0.45 + 0.65 * max(0.0, _dot(n, SUN)); pl = [(S[i][0] - x0, S[i][1] - y0) for i in f]
        dc.polygon(pl, fill=tuple(min(255, int(255 * c * k)) for c in col)); da.polygon(pl, fill=255)
    if it['blend'] == 'alpha': P.lay((x0, y0, x1, y1), C, A, (1, 1, 1), it['alpha'], 'alpha')
    else: P.lay((x0, y0, x1, y1), C, None, (1, 1, 1), it['alpha'], 'add')


# ------------------------------------------------------------------ the figure and the ground
FIGURE = [((-.12, .1, .03), (-.1, .8, 0), .085), ((.12, .1, .03), (.1, .8, 0), .085), ((0, .85, 0), (0, 1.32, 0), .19), ((-.24, 1.36, 0), (-.38, 1.0, .28), .06),
          ((.24, 1.36, 0), (.38, 1.0, .28), .06), ((0, 1.64, 0), (0, 1.68, 0), .125)]


def _capsules(P, cam, parts, at, shade, glow):
    rows = [(cam.project(_add(at, a)), cam.project(_add(at, b)), r) for a, b, r in parts]
    for a, b, r in sorted(rows, key=lambda c: -(c[0][2] + c[1][2])):
        for off, r2, k in ((0.0, r, 0.62), (-0.28 * r, r * .66, 1.0)):              # a dark rim and a lit side: enough to read as round
            for im, sh in zip(P.im, shade):
                col = tuple(min(255, int(k * (c + g))) for c, g in zip(sh, glow)); D = ImageDraw.Draw(im); w = r2 * a[3]; o = off * a[3]
                D.line([(a[0] + o, a[1] + o), (b[0] + o, b[1] + o)], fill=col, width=max(1, int(2 * w)))
                for q in (a, b): D.ellipse((q[0] + o - w, q[1] + o - w, q[0] + o + w, q[1] + o + w), fill=col)


def _uses(e, *names): return any(('"%s"' % n) in json.dumps([e['layers'], e['movers']]) for n in names)


def render(sim, t, cam, tex, grounds=('dark', 'mid', 'light'), figure=True):
    base = []
    for g in grounds:
        if not isinstance(g, str): base.append(Image.new('RGB', cam.size, tuple(g))); continue
        gc, sky = GROUNDS[g]; im = Image.new('RGB', cam.size, gc); D = ImageDraw.Draw(im); line = tuple(int(c * 0.86) if g == 'light' else min(255, int(c * 1.22 + 4)) for c in gc)
        n = int(min(20, max(3, cam.width))); cx, cz = round(cam.look[0]), round(cam.look[2])
        for k in range(-n, n + 1):                      # metre lines: the scale
            for a, b in (((cx + k, 0, cz - n), (cx + k, 0, cz + n)), ((cx - n, 0, cz + k), (cx + n, 0, cz + k))): D.line([cam.project(a)[:2], cam.project(b)[:2]], fill=line)
        base.append(im)
    P = _Paint(base); items = sim.state(t); scene = isinstance(grounds[0], str); shade = [(150, 150, 154) if g != 'dark' else (104, 106, 114) for g in grounds]
    glow = [0.0, 0.0, 0.0]; at = sim.socket('origin', t)[0] if figure else (0, 0, 0); at = _add(at, figure) if isinstance(figure, (list, tuple)) else at
    for it in items:                                    # lights: a pool on the ground, a tint on the figure
        if it['primitive'] != 'light' or not scene: continue
        R, h = it['size'] / 2, max(0.0, it['pos'][1]); r = math.sqrt(max(0.0, R * R - h * h)); k = it['alpha'] * max(0.0, 1 - h / max(R, 1e-6))
        if r > 0.05 and k > 0.004:
            if '_pool' not in tex.got: tex.got['_pool'] = (_mips(fx_textures.make('glow').split()[3]), None, False)
            for im, g in zip(P.im, grounds):
                _flat(_Paint([im]), cam, tex.got['_pool'], (it['pos'][0], 0.0, it['pos'][2]), (0, 1, 0), 2 * r, 2 * r,
                      dict(it, angle=0.0, alpha=k, blend='add', colour=tuple(c * (0.12 + v / 255.0 * 0.9) for c, v in zip(it['colour'], GROUNDS[g][0]))))
        d = math.dist(it['pos'], _add(at, (0, 1, 0))); f = max(0.0, 1 - d / max(R, 1e-6)) * it['alpha'] * 110
        for c in range(3): glow[c] += min(1.5, it['colour'][c]) * f
    figs = []                                           # the solid figures, far to near: (depth, how to draw it)
    if scene and figure:
        figs.append((cam.project(_add(at, (0, 1, 0)))[2], lambda: _figure(P, sim, cam, t, at, shade, glow)))
        for n in ('target', 'target_2', 'target_3'):
            if not _uses(sim.e, n, n + '_ground'): continue
            g = sim.socket(n + '_ground', t)[0]
            figs.append((cam.project(_add(g, (0, 1, 0)))[2], lambda g=g: _capsules(P, cam, DUMMY, g, [tuple(int(.8 * c) for c in s) for s in shade], (0, 0, 0))))
        figs.sort(key=lambda f: -f[0])
    slot = lambda z: 1 + sum(1 for f in figs if z < f[0]); steps = []     # 0: on the ground, under everything; k: after k - 1 figures
    for i, it in enumerate(items):
        p = it['pos']; z = cam.project(p)[2]; key = (it['order'], it['layer'], -z if it['blend'] == 'alpha' else 0.0, i)
        flat = it['primitive'] in ('decal', 'ring', 'disc') or it.get('align') == 'ground'
        if flat and p[1] < 0.5 and abs(it['axis'][1]) > 0.7: steps.append(((0,) + key, it, None))
        elif it['primitive'] in ('tube', 'sphere'):      # its far side behind what it surrounds, its near side before
            R = it['size'] / 2 if it['primitive'] == 'sphere' else max(it['r_bottom'], it['r_top'])
            steps += [((slot(z + R / 2),) + key, it, 'back'), ((slot(z - R / 2),) + key, it, 'front')]
        else: steps.append(((slot(z),) + key, it, None))
    drawn = 0
    for key, it, half in sorted(steps, key=lambda s: s[0]):
        while drawn < min(len(figs), key[0] - 1): figs[drawn][1](); drawn += 1
        draw_item(P, cam, tex, it, half)
    for f in figs[drawn:]: f[1]()
    return P.im


DUMMY = [((0, .25, 0), (0, 1.2, 0), .2), ((0, 1.62, 0), (0, 1.66, 0), .12)]


def _figure(P, sim, cam, t, at, shade, glow):
    if hasattr(sim.rig, 'draw'): sim.rig.draw(P, cam, t, shade, glow); return
    parts = list(FIGURE)
    if getattr(sim.rig, 'swing', None) or _uses(sim.e, 'weapon_base', 'weapon_tip', 'weapon_pt1'):
        o = sim.socket('origin', t)[0]; h, a, b = (_sub(sim.socket(n, t)[0], o) for n in ('hand_r', 'weapon_base', 'weapon_tip')); parts[3] = ((-.24, 1.36, 0), h, .06); parts.append((a, b, .022))
    _capsules(P, cam, parts, at, shade, glow)


# ------------------------------------------------------------------ a model instead of the figure
GUESS = {'hand_r': r'(hand|wrist|paw)', 'hand_l': r'(hand|wrist|paw)', 'foot_r': r'(foot|ankle)', 'foot_l': r'(foot|ankle)', 'head': r'head',
         'chest': r'(chest|spine2|spine_2|spine1|spine)'}


class ModelRig:
    """a glTF's bones as sockets, in one of its clips (looped past its end), and its mesh as the figure. Sockets come from the model's
    extras.lowpoly.sockets ({name: [bone, [x, y, z]]}, the offset in the bone's frame), then from bone names, then from the standing figure"""
    def __init__(self, path, clip=None, target=(0, 1.1, 5), loop=False):
        import re
        from lowpoly import gltf_io, animate
        self.slerp = animate.slerp; A = self.A = gltf_io.read_gltf(path)[0]; self.stand = fx.StandRig(target); self.loop = loop
        if clip and clip not in A['anims']: raise fx.FxError('no clip %r in %s (clips: %s)' % (clip, path, ', '.join(A['anims']) or 'none'))
        n = len(A['bones']); self.rest = [(tuple(A['rest'][7 * b:7 * b + 4]), tuple(A['rest'][7 * b + 4:7 * b + 7])) for b in range(n)]
        self.inv = [(tuple(A['inv'][7 * b:7 * b + 4]), tuple(A['inv'][7 * b + 4:7 * b + 7])) for b in range(n)]; self.d = 0.0; self.keys = None; self.memo = {}
        self.order = []; done = set()                       # parents before children, whatever order the file has
        while len(self.order) < n:
            for b in range(n):
                if b not in done and (A['parent'][b] is None or A['parent'][b] in done): self.order.append(b); done.add(b)
        if clip:
            an = A['anims'][clip]; raw = base64.b64decode(an['k']); f = struct.unpack('<%df' % (len(raw) // 4), raw); i = 0; self.d = an['d']; self.keys = []
            for b in range(n):
                nr, nt = int(f[i]), int(f[i + 1]); i += 2
                r = [(f[i + 5 * k], f[i + 5 * k + 1:i + 5 * k + 5]) for k in range(nr)]; i += 5 * nr
                p = [(f[i + 4 * k], f[i + 4 * k + 1:i + 4 * k + 4]) for k in range(nt)]; i += 4 * nt; self.keys.append((r, p))
        table = ((A.get('keep') or {}).get('lowpoly') or {}).get('sockets') or {}; self.sockets = {}; self.how = {}
        for name, (bone, off) in table.items():
            if bone not in A['bones']: raise fx.FxError('socket %r names bone %r, which the model lacks' % (name, bone))
            self.sockets[name] = (A['bones'].index(bone), tuple(off)); self.how[name] = 'extras'
        for name, pat in GUESS.items():
            if name in self.sockets: continue
            side = {'r': r'(^r[_ ]|[_ .]r$|right|_r_)', 'l': r'(^l[_ ]|[_ .]l$|left|_l_)'}.get(name[-1] if name[-2:-1] == '_' else '', '')
            hit = [b for b, bn in enumerate(A['bones']) if re.search(pat, bn, re.I) and (not side or re.search(side, bn, re.I))]
            if hit: self.sockets[name] = (hit[0], (0.0, 0.0, 0.0)); self.how[name] = 'bone name'

    def world(self, t):
        t = max(0.0, t); x = 0.0 if not self.d else (t / self.d) % 1.0 if self.loop else min(1.0, t / self.d)
        if x in self.memo: return self.memo[x]
        if len(self.memo) > 2000: self.memo.clear()
        def at(keys, rest, q):
            if not keys: return rest
            if x <= keys[0][0]: return keys[0][1]
            for a, b in zip(keys, keys[1:]):
                if x <= b[0]: s = (x - a[0]) / max(1e-9, b[0] - a[0]); return self.slerp(a[1], b[1], s) if q else _lerp(a[1], b[1], s)
            return keys[-1][1]
        W = [None] * len(self.rest)
        for b in self.order:
            q, p = self.rest[b]
            if self.keys: q, p = at(self.keys[b][0], q, True), at(self.keys[b][1], p, False)
            a = self.A['parent'][b]; W[b] = (q, p) if a is None else (fx.qmul(W[a][0], q), _add(W[a][1], fx.qrot(W[a][0], p)))
        self.memo[x] = W
        return W

    def __call__(self, name, t):
        if name.startswith('bone:'):
            if name[5:] not in self.A['bones']: raise fx.FxError('the model has no bone %r' % name[5:])
            q, p = self.world(t)[self.A['bones'].index(name[5:])]; return p, q
        if name in self.sockets:
            b, off = self.sockets[name]; q, p = self.world(t)[b]; return _add(p, fx.qrot(q, off)), q
        return self.stand(name, t)

    def draw(self, P, cam, t, shade, glow):
        W = self.world(t); mats = [(fx.qmul(w[0], i[0]), _add(w[1], fx.qrot(w[0], i[1]))) for w, i in zip(W, self.inv)]; faces = []
        for sub in self.A['subs']:
            raw = base64.b64decode(sub['v']); V = []
            for k in range(0, len(raw), 64):
                v = struct.unpack_from('<16f', raw, k); p = (0.0, 0.0, 0.0)
                for w, j in zip(v[8:12], v[12:16]):
                    if w > 1e-4: m = mats[int(j)]; p = _add(p, _mul(_add(fx.qrot(m[0], v[:3]), m[1]), w))
                V.append((p, cam.project(p)))
            ib = base64.b64decode(sub['i']); I = struct.unpack('<%dH' % (len(ib) // 2), ib); faces += [(V[I[k]], V[I[k + 1]], V[I[k + 2]]) for k in range(0, len(I) - 2, 3)]
        D = [ImageDraw.Draw(im) for im in P.im]
        for a, b, c in sorted(faces, key=lambda f: -(f[0][1][2] + f[1][1][2] + f[2][1][2])):
            n = _norm(_cross(_sub(b[0], a[0]), _sub(c[0], a[0])))
            if _dot(n, _sub(cam.eye, a[0])) <= 0: continue
            k = 0.4 + 0.6 * max(0.0, _dot(n, SUN))
            for d, s in zip(D, shade): d.polygon([a[1][:2], b[1][:2], c[1][:2]], fill=tuple(min(255, int(k * (x + g))) for x, g in zip(s, glow)))


# ------------------------------------------------------------------ sheets
def make_sim(effect, seed=0, detail=1.0, stop_s=None, model=None, clip=None):
    """the sim behind a picture: the preview's figure or a model; a loop is stopped for the picture at preview.stop_s, or at 3 s"""
    e = fx.resolve(effect)[0]; pv = effect.get('preview') or {}
    if e['loop'] == 'until_stopped' and stop_s is None: stop_s = pv.get('stop_s', 3.0)
    return fx.Sim(e, seed, ModelRig(model, clip, pv.get('target') or (0, 1.1, 5)) if model else None, detail, stop_s, resolved=True)


def pick_times(sim, n):
    end = sim.end()
    if end == INF: end = 4.0
    if sim.stop < INF: return [round(end * 0.985 * (k + 0.5) / n, 3) for k in range(n)]
    beats = [s[0] for s in sim.stages.values() if 0 < s[0] < end]; out = [end * 0.97 * ((k + 0.35) / n) ** 1.45 for k in range(n)]       # denser early
    for b in beats:                                       # and one just after each stage begins
        k = min(range(n), key=lambda i: abs(out[i] - (b + 0.06))); out[k] = b + 0.06
    return [round(t, 3) for t in sorted(out)]


def sheet(effect, out, times=None, frames=12, size=256, grounds=('dark', 'mid', 'light'), textures=None, seed=0, detail=1.0, stop_s=None, model=None, clip=None,
          yaw=None, pitch=None, width_m=None, figure=None):
    sim = make_sim(effect, seed, detail, stop_s, model, clip); pv = effect.get('preview') or {}; pc = pv.get('camera') or {}
    figure = pv.get('figure', True) if figure is None else figure
    times = list(times or pv.get('times') or pick_times(sim, frames)); tex = textures if isinstance(textures, Textures) else Textures(textures)
    cam = fit_camera(sim, times, (size, size), yaw if yaw is not None else pc.get('yaw', 35), pitch if pitch is not None else pc.get('pitch', 35), width_m or pc.get('width_m'), pc.get('look_at'))
    os.makedirs(os.path.join(out, 'frames'), exist_ok=True); cols = min(6, len(times)); rows = -(-len(times) // cols); pad, head = 4, 20; g = len(grounds)
    S = Image.new('RGB', (cols * (size + pad) + pad, rows * g * (size + pad) + rows * 16 + head + pad), (12, 12, 14)); D = ImageDraw.Draw(S)
    try: font = ImageFont.load_default(12)
    except TypeError: font = ImageFont.load_default()
    e = sim.e; live = []
    D.text((pad, 3), '%s   %s, %s   seed %d   frame %.1f m wide, grid 1 m' % (e['name'], e['family'], '%.2f s' % e['duration_s'] if e['duration_s'] and not sim.loop else 'loop, stopped at %.2f s' % sim.stop, seed, cam.width), fill=(220, 220, 220), font=font)
    for k, t in enumerate(times):
        ims = render(sim, t, cam, tex, grounds, figure); r, c = divmod(k, cols); x = pad + c * (size + pad); y0 = head + r * (g * (size + pad) + 16); n = sum(sim.live(t).values()); live.append(n)
        D.text((x, y0), '%.2f s   %d live' % (t, n), fill=(170, 170, 175), font=font)
        for j, im in enumerate(ims):
            im.save(os.path.join(out, 'frames', '%s_%02d.png' % (grounds[j], k))); S.paste(im, (x, y0 + 15 + j * (size + pad)))
    p = os.path.join(out, 'sheet.png'); S.save(p)
    return {'sheet': p, 'times': times, 'live': live, 'camera': {'yaw': cam.yaw, 'pitch': cam.pitch, 'width_m': round(cam.width, 2), 'look_at': [round(v, 2) for v in cam.look]}, 'sockets': getattr(sim.rig, 'how', None)}

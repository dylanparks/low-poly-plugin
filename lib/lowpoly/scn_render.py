"""Pictures of scenery: textured, alpha-tested, both sides drawn, a depth test per pixel, seen from a 3/4 game camera under a sun and a sky, with a
1.8 m figure for scale. Needs Pillow; no numpy.

HOW. Every triangle is a few Pillow operations on its own box: the texture warped by the exact perspective (1 / z, u / z and v / z are planes on the
screen), its alpha cut at the cutoff, its 1 / z compared with the picture's. Crossing cards therefore cross where they should, whatever their order.
Drawn at twice the size and reduced. Normals are used as stored on both sides (contract 4 of scenery.py): flip=True shades back faces as a plain
engine material would, darker, and is worth a look before blaming a texture.

API
  A species with materials has a list of Tex, one for each of Species.mats; wherever a Tex is taken, such a list is too, for a mesh that says each triangle's material (M)
  Tex(image, cutoff=0.5, surface='mask')      mipmaps that keep the cut-out's coverage (switch the same on in the engine); textures repeat
  fit(meshes, size, yaw, pitch, figure=True, zoom=1) -> fx_render.Camera       frames the meshes (posed) and the figure
  shot(items, cam, ground=GROUND, figure=(x, 0, z) or None, shadow=True, ss=2) -> Pillow RGB     items: [(posed mesh, Tex, fade 0..255)]; floor: a picture under them
  beside(meshes)                              where the figure stands: just clear of them, to the camera's right
  mask(mesh, tex, size, yaw, pitch, box=None) -> (L image, box)      the outline alone, flat projection: what scn_metrics reads
  sheet(species, out, seeds, ...)             sheet.png: several seeds from the game camera, then one seed turned round, from above and from eye level; with several bases and materials (a kit)
                                              each base once; with nodes also without what hides, and with what moves at the far end. hide, state, tints, base: contract 9, scn_materials
                                              (without the figure when it is under 0.9 m, so that it can be seen)
  grove(list, out, ...)                       grove.png: many copies with their rolled yaw, scale and lean on plain ground
  fade_sheet(species, out, seed)              fade.png: solid, half way and at fade_alpha, dithered, the figure behind it
Limits: sun shadows fall on the ground only; nothing shades itself; the light is display-space and simple, not an engine's."""
import functools, math, os, sys

if __name__ == '__main__' or 'lowpoly' not in sys.modules: sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageMath  # noqa: E402
from lowpoly import fx, fx_render, scenery, scn_materials, scn_textures, settings  # noqa: E402
from lowpoly.fx import _add, _sub, _mul, _dot, _cross, _norm, _lerp  # noqa: E402
from lowpoly.fx_render import Camera  # noqa: E402

GROUND, SKY_BACK = (104, 100, 78), (150, 156, 158)
SUN = _norm((0.45, 0.80, 0.35)); SUN_C, SKY_C, EARTH_C = (0.62, 0.58, 0.50), (0.50, 0.53, 0.58), (0.31, 0.29, 0.25)


def light(n, tint=(1.0, 1.0, 1.0)):
    s = max(0.0, _dot(n, SUN)); u = 0.5 + 0.5 * n[1]
    return tuple(t * (e + (k - e) * u + c * s) for t, e, k, c in zip(tint, EARTH_C, SKY_C, SUN_C))


class Tex:
    def __init__(self, image, cutoff=0.5, surface='mask'):
        im = image.convert('RGBA'); self.surface, self.cut = surface, int(cutoff * 255 + 0.5); self.size = im.size; self.mips = [im]; self.tiles = {}
        want = self._cover(im)
        while min(self.mips[-1].size) > 4 and len(self.mips) < 7:
            m = self.mips[-1].resize((self.mips[-1].width // 2, self.mips[-1].height // 2), Image.BOX); self.mips.append(m)
        if surface == 'mask':                                   # each level's alpha scaled until as much of it passes the test as in the picture itself
            for i, m in enumerate(self.mips[1:], 1):
                h = m.getchannel('A').histogram(); run, c = 0, 255; tot = m.width * m.height
                while c > 8 and run + h[c] <= want * tot: run += h[c]; c -= 1
                k = self.cut / float(max(8, c)); m.putalpha(m.getchannel('A').point([min(255, int(a * k + 0.5)) for a in range(256)]))

    def _cover(self, im): h = im.getchannel('A').histogram(); return sum(h[self.cut:]) / float(im.width * im.height)

    def tiled(self, level, nu, nv):
        """the level repeated nu x nv times with two texels more on every side"""
        key = (level, nu, nv)
        if key not in self.tiles:
            m = self.mips[level]; w, h = m.size; T = Image.new('RGBA', (w * nu + 4, h * nv + 4))
            for b in range(-1, nv + 1):
                for a in range(-1, nu + 1): T.paste(m, (2 + a * w, 2 + b * h))
            self.tiles[key] = T
        return self.tiles[key]


@functools.lru_cache(4096)
def _table(r, g, b): return [min(255, i * r >> 8) for i in range(256)] + [min(255, i * g >> 8) for i in range(256)] + [min(255, i * b >> 8) for i in range(256)]


def _steps(c):
    """a light in 256ths, its brightness in steps of 1/32 and its colour kept: each channel rounded alone made plain grey walls pink on one side and green on the other"""
    g = max(1e-6, max(c)); k = min(8.0, max(1, int(32 * g + 0.5)) / 32.0) / g; return tuple(int(256 * k * x + 0.5) for x in c)


def _plane(p, v):
    """(a, b, c) with a x + b y + c = v at the three screen points"""
    (x0, y0), (x1, y1), (x2, y2) = p; d = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
    if abs(d) < 1e-9: return None
    a = ((v[1] - v[0]) * (y2 - y0) - (v[2] - v[0]) * (y1 - y0)) / d; b = ((v[2] - v[0]) * (x1 - x0) - (v[1] - v[0]) * (x2 - x0)) / d
    return a, b, v[0] - a * x0 - b * y0


def _warp(tex, pts, w, uv, size):
    """the texture over a triangle's box (points relative to it): RGBA, or None for a sliver"""
    W, H = tex.size; ta = abs((uv[1][0] - uv[0][0]) * (uv[2][1] - uv[0][1]) - (uv[2][0] - uv[0][0]) * (uv[1][1] - uv[0][1])) * W * H; sa = abs((pts[1][0] - pts[0][0]) * (pts[2][1] - pts[0][1]) - (pts[2][0] - pts[0][0]) * (pts[1][1] - pts[0][1]))
    if sa < 0.05: return None
    level = max(0, min(len(tex.mips) - 1, int(math.log(max(1e-9, ta / sa), 4) + 0.5))) if ta > sa else 0
    u0, v0 = math.floor(min(q[0] for q in uv) + 1e-5), math.floor(min(q[1] for q in uv) + 1e-5); nu, nv = (max(1, min(24, int(math.ceil(max(q[k] for q in uv) - o - 1e-5)))) for k, o in ((0, u0), (1, v0)))
    T = tex.tiled(level, nu, nv); m = tex.mips[level]; X = [((q[0] - u0) * m.width + 2) for q in uv]; Y = [((q[1] - v0) * m.height + 2) for q in uv]
    U, V, Q = _plane(pts, [x * k for x, k in zip(X, w)]), _plane(pts, [y * k for y, k in zip(Y, w)]), _plane(pts, w)
    if not U or not V or not Q: return None
    if min(Q[2], Q[2] + Q[0] * size[0], Q[2] + Q[1] * size[1], Q[2] + Q[0] * size[0] + Q[1] * size[1]) > 1e-6: c = [x / Q[2] for x in U + V + Q[:2]]; return T.transform(size, Image.PERSPECTIVE, c, Image.BILINEAR)
    U, V = _plane(pts, X), _plane(pts, Y); return T.transform(size, Image.AFFINE, U + V, Image.BILINEAR)


class View:
    """a picture being drawn: colour and 1 / depth"""
    def __init__(self, cam, back):
        self.cam, self.im = cam, back; self.W, self.H = cam.size; self.D = Image.new('F', cam.size, 0.0)
        row = Image.new('F', (self.W, 1)); row.putdata([x + 0.5 for x in range(self.W)]); self.X = row.resize(cam.size, Image.NEAREST); col = Image.new('F', (1, self.H)); col.putdata([y + 0.5 for y in range(self.H)]); self.Y = col.resize(cam.size, Image.NEAREST)
        p = [cam.project(_add((cam.look[0], 0.0, cam.look[2]), q)) for q in ((0, 0, 0), (1, 0, 0), (0, 0, 1))]; g = _plane([q[:2] for q in p], [0.9995 / q[2] for q in p])
        if g: self.D = ImageMath.lambda_eval(lambda a: a['max'](a['X'] * g[0] + a['Y'] * g[1] + g[2], 0.0), X=self.X, Y=self.Y)       # the ground hides what is under it
        self.bayer = None

    def _box(self, s):
        x0, y0, x1, y1 = max(0, int(min(p[0] for p in s))), max(0, int(min(p[1] for p in s))), min(self.W, int(max(p[0] for p in s)) + 2), min(self.H, int(max(p[1] for p in s)) + 2)
        return (x0, y0, x1, y1) if x1 > x0 and y1 > y0 else None

    def draw(self, mesh, tex, fade=255, flip=False, dither=2):
        P, N, UV, C = mesh['P'], mesh['N'], mesh['UV'], mesh.get('C'); S = [self.cam.project(p) for p in P]; order = mesh['T']; eye = self.cam.eye
        if tex.surface == 'blend': order = sorted(order, key=lambda t: -sum(S[i][2] for i in t))
        if fade < 255 and not self.bayer:                       # one dither cell is `dither` pixels: one of the finished picture
            b = Image.new('L', (4 * dither, 4 * dither)); b.putdata([int((scenery.BAYER[y // dither][x // dither] + 0.5) * 16) for y in range(4 * dither) for x in range(4 * dither)]); self.bayer = Image.new('L', (self.W, self.H))
            for y in range(0, self.H, 4 * dither):
                for x in range(0, self.W, 4 * dither): self.bayer.paste(b, (x, y))
        for t in order:
            s = [S[i] for i in t]; bx = self._box(s)
            if not bx or min(p[2] for p in s) <= 0.31: continue
            x0, y0 = bx[:2]; size = (bx[2] - x0, bx[3] - y0); pts = [(p[0] - x0, p[1] - y0) for p in s]; w = [1.0 / p[2] for p in s]; I = _warp(tex, pts, w, [UV[i] for i in t], size)
            if I is None: continue
            pl = _plane([p[:2] for p in s], w)                  # held to the corners' own range: a steep face runs away in the half pixel past its edge
            if not pl: continue
            mk = Image.new('L', size); ImageDraw.Draw(mk).polygon(pts, fill=255); A = I.getchannel('A')
            if tex.surface == 'mask': mk = ImageChops.darker(mk, A.point([255 if a >= tex.cut else 0 for a in range(256)]))
            elif tex.surface == 'blend': mk = ImageChops.multiply(mk, A)
            if fade < 255: mk = ImageChops.darker(mk, self.bayer.crop(bx).point([255 if fade > i else 0 for i in range(256)]))
            if not mk.getbbox(): continue
            lo, hi = min(w), max(w); z = ImageMath.lambda_eval(lambda a: a['min'](a['max'](a['X'] * pl[0] + a['Y'] * pl[1] + pl[2], lo), hi), X=self.X.crop(bx), Y=self.Y.crop(bx)); see = ImageMath.lambda_eval(lambda a: a['convert']((a['z'] > a['D']) * 255, 'L'), z=z, D=self.D.crop(bx)); mk = ImageChops.darker(mk, see)
            n = [N[i] for i in t]
            if flip and _dot(_cross(_sub(P[t[1]], P[t[0]]), _sub(P[t[2]], P[t[0]])), _sub(eye, P[t[0]])) < 0: n = [_mul(v, -1) for v in n]
            L = [light(v, C[i][:3] if C else (1.0, 1.0, 1.0)) for v, i in zip(n, t)]; g = [c[1] for c in L]; top = max(L, key=lambda c: c[1]); rgb = I.convert('RGB').point(_table(*_steps(top)))
            if max(g) - min(g) > 0.03:                          # shaded smoothly across: a plane from corner to corner under the brightest one
                q = _plane(pts, [255 * v / max(g) for v in g])
                if q: k = ImageMath.lambda_eval(lambda a: a['convert'](a['min'](a['max'](a['X'] * q[0] + a['Y'] * q[1] + q[2], 0.0), 255.0), 'L'), X=self.X.crop((0, 0) + size), Y=self.Y.crop((0, 0) + size)); rgb = ImageChops.multiply(rgb, Image.merge('RGB', (k, k, k)))
            self.im.paste(rgb, bx, mk)
            if tex.surface != 'blend': self.D.paste(z, bx, mk)


def _each(items):
    """meshes of several materials taken apart, one item a material"""
    out = []
    for m, t, f in items:
        if not isinstance(t, (list, tuple)): out.append((m, t, f)); continue
        G = {}
        for k, a in enumerate(m['M']): G.setdefault(a, []).append(m['T'][k])
        out += [(dict(m, T=T), t[a], f) for a, T in sorted(G.items())]
    return out


def _shadow(cam, items, size):
    """how dark the ground is: the meshes thrown onto it along the sun, half size"""
    return cast(Camera(cam.yaw, cam.pitch, cam.width, cam.look, size, cam.dist), items, size)


def cast(c, items, size):
    """the shadow of things that stand on y = 0, as camera c sees that plane"""
    out = Image.new('L', size)
    for mesh, tex, _ in items:
        P, UV, T = list(mesh['P']), list(mesh['UV']), []
        for t in mesh['T']:                                      # what is under the ground casts nothing: a sunk piece must not seem to hover over its own shadow
            if min(P[i][1] for i in t) >= 0: T.append(t); continue
            q = scenery._clip([(P[i], *UV[i][:2]) for i in t], None, lambda a: a[0][1]); o = len(P); P += [a[0] for a in q]; UV += [a[1:] for a in q]; T += [(o, o + j, o + j + 1) for j in range(1, len(q) - 1)]
        S = [c.project(_sub(p, _mul(SUN, max(0.0, p[1]) / SUN[1]))) for p in P]
        for t in T:
            s = [S[i] for i in t]; x0, y0, x1, y1 = max(0, int(min(p[0] for p in s))), max(0, int(min(p[1] for p in s))), min(size[0], int(max(p[0] for p in s)) + 2), min(size[1], int(max(p[1] for p in s)) + 2)
            if x1 <= x0 or y1 <= y0 or min(p[2] for p in s) <= 0.31: continue
            pts = [(p[0] - x0, p[1] - y0) for p in s]; mk = Image.new('L', (x1 - x0, y1 - y0)); ImageDraw.Draw(mk).polygon(pts, fill=255)
            if tex.surface == 'mask':
                I = _warp(tex, pts, [1.0 / p[2] for p in s], [UV[i] for i in t], mk.size)
                if I is None: continue
                mk = ImageChops.darker(mk, I.getchannel('A').point([255 if a >= tex.cut else 0 for a in range(256)]))
            out.paste(255, (x0, y0, x1, y1), mk)
    return out.filter(ImageFilter.GaussianBlur(max(1.0, size[0] / 300.0)))


@functools.lru_cache(1)
def _figure():
    m = scenery.Mesh(); k = dict(scenery._fill(dict(scenery.ANY, **scenery.SHAPES['tube'][1]), {}), sides=6, cap='flat', cap_foot=True); rg = lambda u, v: (0.5, 0.5); rg.cut = False
    for a, b, r in fx_render.FIGURE:
        d = _norm(_sub(b, a)); a, b = _sub(a, _mul(d, r * 0.95)), _add(b, _mul(d, r * 0.95)); L = math.dist(a, b); s = min(0.45, r * 0.6 / L)
        m.add(scenery._tube(dict(k, points=[(*_lerp(a, b, t), r * w) for t, w in ((0, .5), (s, 1), (1 - s, 1), (1, .5))]), None, rg, {})[0])
    k = settings.active().size; return {'P': m.P if k == 1 else [_mul(p, k) for p in m.P], 'N': m.N, 'UV': m.UV, 'C': None, 'T': m.T}, Tex(Image.new('RGBA', (8, 8), (150, 146, 142, 255)), surface='opaque')


def _moved(m, at): return dict(m, P=[_add(p, at) for p in m['P']])


def beside(meshes, yaw=35):
    y = math.radians(yaw); r = (math.cos(y), 0.0, -math.sin(y)); P = [p for m in meshes for p in m['P']]; low = [p for p in P if p[1] < 2.0] or P
    x = max(_dot(p, r) for p in low); return _add(_mul(r, x + 0.55), _mul((math.sin(y), 0.0, math.cos(y)), 0.35))


def fit(meshes, size, yaw=35, pitch=35, figure=None, zoom=1.0, dist=14.0):
    P = [p for m in meshes for p in m['P']] + ([_add(figure, (x, h, 0)) for x in (-.4, .4) for h in (0, 1.85)] if figure else [])
    c = Camera(yaw, pitch, 1, (0, 0, 0), size); xs, ys, zs = [[_dot(p, a) for p in P] for a in (c.right, c.up, c.back)]; mid = [(min(v) + max(v)) / 2 for v in (xs, ys, zs)]
    look = _add(_add(_mul(c.right, mid[0]), _mul(c.up, mid[1])), _mul(c.back, mid[2])); w = max(max(xs) - min(xs), (max(ys) - min(ys)) * size[0] / size[1], 0.3) * 1.08 / zoom + 0.0; d = max(dist, 1.6 * (max(zs) - min(zs)), w * 1.4)
    for _ in range(4):                                          # nearer parts look bigger: widen until everything is inside
        c = Camera(yaw, pitch, w, look, size, d); q = [c.project(p) for p in P]; over = max(max(abs(a[0] / size[0] - .5), abs(a[1] / size[1] - .5)) for a in q) * 2 / zoom / 0.9        # a tenth free: the label's strip
        if over <= 1: break
        w *= over * 1.02
    return c


def shot(items, cam, ground=GROUND, figure=None, shadow=True, ss=2, flip=False, floor=None):
    """floor: (mesh, Tex) lying at y = 0 under everything; shadows fall on it"""
    W, H = cam.size; big = Camera(cam.yaw, cam.pitch, cam.width, cam.look, (W * ss, H * ss), cam.dist); items = _each(items)
    if figure is not None: f, ft = _figure(); items.append((_moved(f, figure), ft, 255))
    im = Image.new('RGB', big.size, ground); hz = big.size[1] / 2 - math.tan(math.radians(big.pitch)) * big.k            # the horizon
    if hz > 0: im.paste(SKY_BACK, (0, 0, big.size[0], int(hz)))
    v = View(big, im)
    if floor: v.draw(floor[0], floor[1], 255, False, ss)
    if shadow: sh = _shadow(cam, items, (W, H)).resize(big.size, Image.BILINEAR).point([int(i * 0.42) for i in range(256)]); im.paste(tuple(int(c * 0.25) for c in ground), (0, 0), sh)
    for solid in (True, False):                                 # glass last
        for m, t, fade in items:
            if (t.surface != 'blend') == solid: v.draw(m, t, fade, flip, ss)
    return im.resize((W, H), Image.BOX) if ss > 1 else im


def mask(mesh, tex, size=200, yaw=0, pitch=0, box=None):
    """the outline alone, no perspective: (L image, (x0, y0, x1, y1) in metres on the picture plane). box: draw into this frame instead of its own"""
    c = Camera(yaw, pitch, 1, (0, 0, 0)); S = [(_dot(p, c.right), -_dot(p, c.up)) for p in mesh['P']]
    b = box or (min(p[0] for p in S), min(p[1] for p in S), max(p[0] for p in S), max(p[1] for p in S)); k = size / max(1e-6, b[2] - b[0], b[3] - b[1]); W, H = max(2, int((b[2] - b[0]) * k + 1)), max(2, int((b[3] - b[1]) * k + 1)); im = Image.new('L', (W, H))
    many = isinstance(tex, (list, tuple))
    for n, t in enumerate(mesh['T']):
        if many: tex_ = tex[mesh['M'][n]]
        else: tex_ = tex
        s = [((S[i][0] - b[0]) * k, (S[i][1] - b[1]) * k) for i in t]; x0, y0, x1, y1 = max(0, int(min(p[0] for p in s))), max(0, int(min(p[1] for p in s))), min(W, int(max(p[0] for p in s)) + 2), min(H, int(max(p[1] for p in s)) + 2)
        if x1 <= x0 or y1 <= y0: continue
        pts = [(p[0] - x0, p[1] - y0) for p in s]; mk = Image.new('L', (x1 - x0, y1 - y0)); ImageDraw.Draw(mk).polygon(pts, fill=255)
        if tex_.surface == 'mask':
            I = _warp(tex_, pts, [1.0, 1.0, 1.0], [mesh['UV'][i] for i in t], mk.size)
            if I is None: continue
            mk = ImageChops.darker(mk, I.getchannel('A').point([255 if a >= tex_.cut else 0 for a in range(256)]))
        im.paste(255, (x0, y0, x1, y1), mk)
    return im, b


# ------------------------------------------------------------------ sheets
def texture(sp, set=None, folder=None, tints=None):
    tx = sp.d['textures']
    if sp.rich: return [Tex(scn_materials.picture(sp.d, n, set, folder, tints).image, sp.d['materials'][n]['cutoff'], sp.d['materials'][n]['alpha']) if n else Tex(scn_textures.atlas(sp.d, set if set in tx['sets'] else None, folder), tx['cutoff'], tx['surface']) for n in sp.mats]
    return Tex(scn_textures.atlas(sp.d, set, folder), tx['cutoff'], tx['surface'])


def _label(im, text):
    d = ImageDraw.Draw(im); f = ImageFont.load_default(size=13); w = d.textlength(text, font=f); d.rectangle((0, 0, w + 8, 17), fill=(24, 24, 24)); d.text((4, 1), text, fill=(235, 235, 225), font=f); return im


def _grid(cells, cols):
    w, h = cells[0].size; out = Image.new('RGB', (cols * (w + 4) - 4, ((len(cells) + cols - 1) // cols) * (h + 4) - 4), (24, 24, 24))
    for i, c in enumerate(cells): out.paste(c, ((i % cols) * (w + 4), (i // cols) * (h + 4)))
    return out


ANGLES = (('turned 90', 125, 35), ('turned 180', 215, 35), ('turned 270', 305, 35), ('from above', 35, 80), ('eye level', 35, 4), ('eye level 90', 125, 4))


def sheet(species, out, seeds=(0, 1, 2, 3, 4, 5), size=300, set=None, folder=None, yaw=35, pitch=40, posed=False, flip=False, ground=GROUND, angles=ANGLES, tex=None, hide=None, state=None, tints=None, base=None):
    """one scale for every seed; posed: with each one's own scale, yaw and lean. Returns {'sheet', 'seeds': {seed: triangles}}"""
    sp = species if isinstance(species, scenery.Species) else scenery.Species(species); tex = tex or texture(sp, set, folder, tints); kit = sp.rich and len(sp.bases) > 1 and base is None; I = [scenery.assemble(sp, seeds[0], base=b) for b in sp.bases] if kit else [scenery.assemble(sp, s, base=base) for s in seeds]; at = lambda i, h=None, st=None: i.mesh(list(hide or ()) + list(h or ()), dict(st or {}, **(state or {}))) if sp.rich else i.mesh(hide, state); M = [i.posed(mesh=at(i)) if posed else at(i) for i in I]; fig = beside(M, yaw)
    cam = fit(M, (size, size), yaw, pitch, fig); cells = [_label(shot([(m, tex, 255)], cam, ground, fig, flip=flip), 'seed %d %s: %d tris' % (i.seed, i.base, len(m['T']))) for i, m in zip(I, M)]
    big = max(max(abs(c) for c in q) for q in M[0]['P']) > 0.9                                            # beside a small piece the figure would only shrink it
    for name, y, p in angles: f = beside(M[:1], y) if big else None; cells.append(_label(shot([(M[0], tex, 255)], fit(M[:1], (size, size), y, p, f), ground, f, flip=flip), 'seed %d %s' % (seeds[0], name)))
    if sp.rich:                                                  # the hiding and the moving, each once
        i = I[0]; off, far = [n.name for n in i.nodes if n.hide], {n.name: 'open' for n in i.nodes if n.move}
        for name, h, st in ((('without ' + ', '.join(off))[:44], off, None), (('moved: ' + ', '.join(far))[:44], None, far)):
            if h or st: m = at(i, h, st); f = beside([m], yaw) if big else None; cells += [_label(shot([(m, tex, 255)], fit([m], (size, size), yaw, p, f), ground, f, flip=flip), name) for p in (pitch, 70)]
    im = _grid(cells, min(6, max(3, len(I)))); os.makedirs(out, exist_ok=True); p = os.path.join(out, 'sheet.png'); im.save(p); return {'sheet': p, 'seeds': {i.base if kit else i.seed: len(m['T']) for i, m in zip(I, M)}}


def spots(n, gap, seed=0):
    """n points over a disc, about gap apart, uneven the way a wood is: darts, each the farthest of a few throws"""
    out, i = [], 0; R = gap * math.sqrt(n) * 0.62
    while len(out) < n:
        best = None
        for _ in range(6):
            a, r = fx.TAU * fx.rnd(seed, 77, i, 0), R * math.sqrt(fx.rnd(seed, 77, i, 1)); i += 1; p = (r * math.cos(a), 0.0, r * math.sin(a)); d = min([math.dist(p, q) for q in out] or [9e9])
            if best is None or min(d, gap) > best[0]: best = (min(d, gap), p)
        out.append(best[1])
    return out


def grove(species, out, count=24, seed=0, size=(1400, 900), yaw=35, pitch=38, gap=None, sets=None, folders=None, ground=GROUND, flip=False, name='grove.png', zoom=1.0):
    """species: a list of (species, share). Each copy is one of its species' baked variants (its "varieties", or seeds 0 to variants - 1) under a pose of its own, as a scene will have it"""
    L = [(s if isinstance(s, scenery.Species) else scenery.Species(s), w) for s, w in species]; tx = [texture(s, (sets or {}).get(k), (folders or {}).get(k)) for k, (s, _) in enumerate(L)]; items = []; base = {}
    wide = [max(math.hypot(p[0], p[2]) for p in scenery.assemble(s, 0).mesh()['P']) for s, _ in L]; pts = spots(count, gap or max(0.4, 1.35 * max(wide)), seed)
    from lowpoly import scn_vary
    for n, at in enumerate(pts):
        k = scenery._weighted(fx.rnd(seed, 78, n, 0), [w for _, w in L]); sp = L[k][0]; kept = sp.d['varieties'] or []; v = int(fx.rnd(seed, 78, n, 1) * max(1, len(kept) or sp.d['variants'])); who = scenery.assemble(sp, fx.hash32(seed, 78, n, 2))
        if (k, v) not in base: a = scn_vary.grow(sp.src, kept[v]) if kept else scenery.assemble(sp, v); base[k, v] = (a, a.mesh())
        a, m = base[k, v]; pose = a.pose; a.pose = who.pose; items.append((a.posed(at, mesh=m), tx[k], 255)); a.pose = pose
    fig = max(((x, 0.0, z) for x in [q * 0.5 - 3 for q in range(13)] for z in [q * 0.5 - 3 for q in range(13)]), key=lambda p: min(math.dist(p, q) for q in pts) - 0.2 * math.hypot(p[0], p[2])); cam = fit([m for m, _, _ in items], size, yaw, pitch, fig, zoom, 18.0)
    im = shot(items, cam, ground, fig, flip=flip, ss=2); os.makedirs(out, exist_ok=True); p = os.path.join(out, name); _label(im, '%d copies, %d triangles' % (count, sum(len(m['T']) for m, _, _ in items))).save(p); return {'grove': p, 'copies': count, 'triangles': sum(len(m['T']) for m, _, _ in items)}


def fade_sheet(species, out, seed=0, size=420, set=None, folder=None, yaw=35, pitch=40, alpha=None, base=None, tints=None):
    sp = species if isinstance(species, scenery.Species) else scenery.Species(species); tex = texture(sp, set, folder, tints); m = scenery.assemble(sp, seed, base=base).mesh(); end = sp.d['camera']['fade_alpha'] if alpha is None else alpha
    y = math.radians(yaw); fig = _mul((math.sin(y), 0.0, math.cos(y)), -0.9 - sp.bases[scenery.assemble(sp, seed, base=base).base].foot); cam = fit([m], (size, size), yaw, pitch, fig); cells = [_label(shot([(m, tex, a)], cam, figure=fig), 'alpha %d' % a) for a in (255, (255 + end) // 2, end)]
    os.makedirs(out, exist_ok=True); p = os.path.join(out, 'fade.png'); _grid(cells, 3).save(p); return {'fade': p, 'fade_alpha': end}

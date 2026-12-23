"""Pictures of ground (terrain.py): the blend of its docstring, pixel by pixel, seen by a perspective camera from above or low down. Needs Pillow; no numpy.

HOW. Three passes. Every triangle first lays its layers' pictures, the noise, the weights, the light and its 1 / depth into buffers of the screen's size (Pillow's warps, as in
scn_render.py); then one formula blends the whole screen; then water and scenery are drawn over it by scn_render's own painter against the same depths.

API  Eye(at, yaw, pitch, dist, fov, size)     a camera that looks at a point; low, inside the patch too: triangles are cut at the near plane
     pictures(d, set=None, folder=None) -> [Pillow RGBA, height in alpha]     the layers as an engine gets them       noise_png() drift_png()
     shot(patch or [meshes], eye, pics, d, things=[(mesh, Tex)], figure=(x, y, z)) -> Pillow RGB
     sheet(patch, out, ...)     game camera from four sides, from above and from low down        plan(patch)     a map: layers, walkable, heights       pieces(kit, ...)     the kit laid out
Limits: the light is scn_render's sun and sky; things throw a shadow on the level ground they stand on, cliffs throw none; pictures shrink by whole triangles, so far ground is softer or crisper than an engine's."""
import math, os, sys

if __name__ == '__main__' or 'lowpoly' not in sys.modules: sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from PIL import Image, ImageChops, ImageDraw, ImageMath  # noqa: E402
from lowpoly import scn_materials, scn_render, settings, terrain  # noqa: E402
from lowpoly.fx import _add, _cross, _dot, _mul, _norm, _sub  # noqa: E402
from lowpoly.scn_render import Tex, _plane, _warp, light  # noqa: E402

SKY, NEAR = (150, 156, 158), 0.35
_ev = ImageMath.lambda_eval


class Eye:
    def __init__(self, at, yaw=0, pitch=50, dist=16.0, fov=60.0, size=(960, 600)):
        """fov: degrees from top to bottom of the picture. yaw 0 looks north (toward -Z), pitch 90 straight down"""
        y, p = math.radians(yaw), math.radians(min(pitch, 89.9)); self.size, self.look, self.yaw, self.pitch, self.dist = size, tuple(at), yaw, pitch, dist; self.back = (math.sin(y) * math.cos(p), math.sin(p), math.cos(y) * math.cos(p)); self.right = _norm(_cross((0.0, 1.0, 0.0), self.back)); self.up = _cross(self.back, self.right)
        self.eye = _add(self.look, _mul(self.back, dist)); self.fov = fov; self.k = size[1] / 2.0 / math.tan(math.radians(fov) / 2)

    def big(self, ss): return Eye(self.look, self.yaw, self.pitch, self.dist, self.fov, (self.size[0] * ss, self.size[1] * ss))
    def seen(self, p): d = _sub(p, self.eye); return _dot(d, self.right), _dot(d, self.up), -_dot(d, self.back)
    def screen(self, q): s = self.k / q[2]; return self.size[0] / 2 + q[0] * s, self.size[1] / 2 - q[1] * s
    def project(self, p): x, y, z = self.seen(p); z = max(0.3, z); s = self.k / z; return self.size[0] / 2 + x * s, self.size[1] / 2 - y * s, z, s


# ------------------------------------------------------------------ the pictures
def pictures(d, set=None, folder=None):
    """the layers' pictures, height in the alpha channel (128 where a picture has none), and what each says of itself"""
    s = terrain.species(d); s = dict(s, materials=dict(s['materials'])); scn_materials.resolve(s); out = []
    for n in d['layers']: Q = scn_materials.picture(s, n, set, folder); im = Q.image.convert('RGB').convert('RGBA'); im.putalpha(Q.height if Q.height else 128); im.info['tile_m'] = s['materials'][n]['tile_m']; out.append(im)
    return out


def noise_png(): f = Image.frombytes('L', (terrain.NOISE_PX,) * 2, terrain.noise_field()); return Image.merge('RGB', [ImageChops.offset(f, -a, -b) for a, b in terrain.SHIFT])


def drift_png():
    n = 64; im = Image.new('L', (n, n)); im.putdata([int(255 * max(0.0, min(1.0, 0.5 + 1.25 * (0.66 * _loop(x * 3.0 / n, y * 3.0 / n, 3, 0) + 0.34 * _loop(x * 5.0 / n, y * 5.0 / n, 5, 9) - 0.5)))) for y in range(n) for x in range(n)]); return im


def _loop(u, v, n, o):
    from lowpoly.fx import rnd
    i, j = int(u), int(v); f, g = u - i, v - j; f, g = f * f * (3 - 2 * f), g * g * (3 - 2 * g); at = lambda a, b: rnd(3, terrain.CH_NOISE + 7 + o, (a % n) * 64 + b % n, 0); return (at(i, j) * (1 - f) + at(i + 1, j) * f) * (1 - g) + (at(i, j + 1) * (1 - f) + at(i + 1, j + 1) * f) * g


# ------------------------------------------------------------------ one picture
class _Painter(scn_render.View):
    """scn_render's painter behind this camera, over buffers that are already there"""
    def __init__(self, cam, im, D, X, Y): self.cam, self.im, self.D, self.X, self.Y, self.bayer = cam, im, D, X, Y, None; self.W, self.H = cam.size


def _near(q):
    """a polygon of [x, y, z, ...] cut at the near plane"""
    out = []
    for a, b in zip(q, q[1:] + q[:1]):
        if a[2] >= NEAR: out.append(a)
        if (a[2] >= NEAR) != (b[2] >= NEAR): t = (NEAR - a[2]) / (b[2] - a[2]); out.append([x + (y - x) * t for x, y in zip(a, b)])
    return out


def _before(cam, m):
    """a thing's mesh cut at the near plane, for a camera that stands in a house"""
    Z = [cam.seen(p)[2] for p in m['P']]
    if min(Z) > NEAR: return m
    C = m.get('C'); k = len(C[0]) if C else 0; A = {'P': [], 'N': [], 'UV': [], 'C': [] if C else None, 'T': []}
    for t in m['T']:
        q = _near([[0.0, 0.0, Z[i], *m['P'][i], *m['N'][i], *m['UV'][i][:2], *(C[i] if C else ())] for i in t]); o = len(A['P'])
        for x in q:
            A['P'].append(tuple(x[3:6])); A['N'].append(tuple(x[6:9])); A['UV'].append(tuple(x[9:11]))
            if C: A['C'].append(tuple(x[11:11 + k]))
        A['T'] += [(o, o + i, o + i + 1) for i in range(1, len(q) - 1)]
    return A


def _smooth(x, a, b): t = lambda e: e['min'](e['max']((e['x'] - a) / (b - a), 0.0), 1.0); return _ev(lambda e: t(e) * t(e) * (3.0 - 2.0 * t(e)), x=x)


def shot(meshes, eye, pics, d, things=(), figure=None, ss=2, sky=SKY):
    """meshes: a Patch, or plain meshes with P N UV C T. things: [(posed mesh, Tex)]."""
    water = []
    if isinstance(meshes, terrain.Patch): water = [(s, w.w['colour'], w.w['alpha']) for w, s in meshes.water]; meshes = [meshes.mesh]
    cam = eye.big(ss); W, H = cam.size; row = Image.new('F', (W, 1)); row.putdata([x + 0.5 for x in range(W)]); X = row.resize(cam.size, Image.NEAREST); col = Image.new('F', (1, H)); col.putdata([y + 0.5 for y in range(H)]); Y = col.resize(cam.size, Image.NEAREST); D = Image.new('F', cam.size, 0.0)
    n = len(pics); tex = [Tex(p, surface='opaque') for p in pics]; tile = [p.info.get('tile_m', 4.0) for p in pics]; tn, td = Tex(noise_png().convert('RGBA'), surface='opaque'), Tex(drift_png().convert('RGBA'), surface='opaque'); td.mips = td.mips[:1]
    L = [Image.new('RGBA', cam.size, sky + (128,)) for _ in pics]; Nz = Image.new('RGB', cam.size, (128, 128, 128)); Dr = Image.new('L', cam.size, 128); Li = Image.new('RGB', cam.size, (128, 128, 128)); Wt = [Image.new('F', cam.size, 0.0) for _ in range(4)]; on = Image.new('L', cam.size, 0); c = terrain.constants(d); lo = 0.5 - c['s'] - 0.5 * (c['k'] + c['m'])
    polys = []
    for m in meshes:
        if not isinstance(m, dict): m = {'P': m.P, 'N': m.N, 'UV': m.UV, 'C': m.C, 'T': m.T}
        A = [list(cam.seen(p)) + list(uv) + [(p[0] + .924 * p[1]) / 16.0, (p[2] + .383 * p[1]) / 16.0, p[0] / 64.0, p[2] / 64.0] + list(k) + list(light(q)) for p, q, uv, k in zip(m['P'], m['N'], m['UV'], m['C'])]
        for t in m['T']:
            a, b, e = (m['P'][i] for i in t)
            if _dot(_cross(_sub(b, a), _sub(e, a)), _sub(cam.eye, a)) <= 0: continue
            q = _near([A[i] for i in t])
            for i in range(1, len(q) - 1): polys.append((min(q[0][2], q[i][2], q[i + 1][2]), (q[0], q[i], q[i + 1])))
    polys.sort(key=lambda p: p[0])
    for _, q in polys:
        s = [cam.screen(p) for p in q]; bx = (max(0, int(min(p[0] for p in s))), max(0, int(min(p[1] for p in s))), min(W, int(max(p[0] for p in s)) + 2), min(H, int(max(p[1] for p in s)) + 2))
        if bx[2] <= bx[0] or bx[3] <= bx[1]: continue
        size = (bx[2] - bx[0], bx[3] - bx[1]); pts = [(p[0] - bx[0], p[1] - bx[1]) for p in s]; w = [1.0 / p[2] for p in q]; pl = _plane(s, w)
        if not pl: continue
        x, y = X.crop(bx), Y.crop(bx); a, b = min(w), max(w); z = _ev(lambda e: e['min'](e['max'](e['X'] * pl[0] + e['Y'] * pl[1] + pl[2], a), b), X=x, Y=y); mk = Image.new('L', size); ImageDraw.Draw(mk).polygon(pts, fill=255); mk = ImageChops.darker(mk, _ev(lambda e: e['convert']((e['z'] > e['D']) * 255, 'L'), z=z, D=D.crop(bx)))
        if not mk.getbbox(): continue
        top = [max(p[9 + k] for p in q) for k in range(3)]; low = [min(p[9 + k] for p in q) for k in range(3)]; over = max([k + 1 for k in range(n - 1) if low[k] >= 1 - lo] or [0]); done = False
        for k in range(over, n):
            if k and top[k - 1] <= lo: continue
            f = 4.0 / tile[k]; I = _warp(tex[k], pts, w, [(p[3] * f, p[4] * f) for p in q], size)
            if I is None: break
            L[k].paste(I, bx, mk); done = True
        if not done: continue
        D.paste(z, bx, mk); on.paste(255, bx, mk); I = _warp(tn, pts, w, [(p[5], p[6]) for p in q], size)
        if I is not None: Nz.paste(I.convert('RGB'), bx, mk)
        I = _warp(td, pts, w, [(p[7], p[8]) for p in q], size)
        if I is not None: Dr.paste(I.convert('L'), bx, mk)
        for k in range(4):
            v = [p[9 + k] for p in q]
            if max(v) - min(v) < 1e-4: Wt[k].paste(v[0], bx, mk); continue
            g = _plane(s, [e * f for e, f in zip(v, w)]); a_, b_ = min(v), max(v); Wt[k].paste(_ev(lambda e: e['min'](e['max']((e['X'] * g[0] + e['Y'] * g[1] + g[2]) / e['z'], a_), b_), X=x, Y=y, z=z), bx, mk)
        ch = []
        for k in range(3):
            v = [p[13 + k] * 160 for p in q]; g = _plane(s, v); a_, b_ = min(v), max(v); ch.append(Image.new('L', size, int(v[0] + .5)) if b_ - a_ < 1 else _ev(lambda e: e['convert'](e['min'](e['max'](e['X'] * g[0] + e['Y'] * g[1] + g[2], a_), min(255.0, b_)), 'L'), X=x, Y=y))
        Li.paste(Image.merge('RGB', ch), bx, mk)
    # the formula
    im = L[0].convert('RGB'); N_ = [_ev(lambda e: e['float'](e['a']) / 255.0, a=x) for x in Nz.split()]
    for k in range(1, n):
        h = _ev(lambda e: e['float'](e['a']) / 255.0, a=L[k].getchannel('A')); e_ = _smooth(_ev(lambda e: e['w'] + c['k'] * (e['n'] - 0.5) + c['m'] * (e['h'] - 0.5), w=Wt[k - 1], n=N_[k - 1], h=h), 0.5 - c['s'], 0.5 + c['s']); im = Image.composite(L[k].convert('RGB'), im, _ev(lambda e: e['convert'](e['x'] * 255.0 + 0.5, 'L'), x=e_))
    wet = _smooth(_ev(lambda e: e['w'] + c['k'] * (e['n'] - 0.5), w=Wt[3], n=N_[0]), 0.4, 0.6); am = d['drift']['amount']; gain = _ev(lambda e: (1.0 + am * (e['float'](e['d']) / 127.5 - 1.0)) * (1.0 - 0.32 * e['w']) / 160.0, d=Dr, w=wet)
    im = Image.merge('RGB', [_ev(lambda e: e['convert'](e['min'](e['float'](e['c']) * e['float'](e['l']) * e['g'], 255.0), 'L'), c=a, l=b, g=gain) for a, b in zip(im.split(), Li.split())]); im = Image.composite(im, Image.new('RGB', cam.size, sky), on)
    if figure is not None: f, ft = scn_render._figure(); things = list(things) + [(scn_render._moved(f, figure), ft)]
    if things: im = _shadows(im, cam, things, D, X, Y)
    v = _Painter(cam, im, D, X, Y)
    for m, t, _ in scn_render._each([(m, t, 255) for m, t in things]): v.draw(_before(cam, m), t)
    for m, hexc, alpha in water:
        rgb = tuple(int(hexc[i:i + 2], 16) for i in (1, 3, 5)); t = Tex(Image.new('RGBA', (8, 8), rgb + (int(alpha * 255),)), surface='blend')
        mm = {'P': m.P, 'N': m.N, 'UV': m.UV, 'C': None, 'T': [q for q in m.T if min(cam.seen(m.P[i])[2] for i in q) > NEAR]}; v.draw(mm, t)
    return v.im.resize(eye.size, Image.BOX) if ss > 1 else v.im


class _Lifted:
    """a camera for things moved down by y"""
    def __init__(self, cam, y): self.cam, self.y = cam, y
    def project(self, p): return self.cam.project((p[0], p[1] + self.y, p[2]))


def _shadows(im, cam, things, D, X, Y):
    """each thing's shadow on the plane it stands on (its foot, to a quarter metre), where the ground really is about there"""
    G = {}; low = Eye(cam.look, cam.yaw, cam.pitch, cam.dist, cam.fov, (cam.size[0] // 2, cam.size[1] // 2)); dark = Image.new('L', cam.size, 0)
    for m, t in things:
        y = min(p[1] for p in m['P']); y = 0.25 * math.floor(max(y, sorted(p[1] for p in m['P'])[len(m['P']) // 20]) * 4 + 0.5); G.setdefault(y, []).append((m, t, 255))
    for y, L in G.items():
        L = scn_render._each([(scn_render._moved(m, (0.0, -y, 0.0)), t, f) for m, t, f in L]); sh = scn_render.cast(_Lifted(low, y), L, low.size).resize(cam.size, Image.BILINEAR)
        if not sh.getbbox(): continue
        q = [cam.seen((cam.look[0] + a, y, cam.look[2] + b)) for a, b in ((0, 0), (1, 0), (0, 1))]
        if min(p[2] for p in q) <= NEAR: continue
        g = _plane([cam.screen(p) for p in q], [1.0 / p[2] for p in q])
        if g: dark = ImageChops.lighter(dark, ImageChops.darker(sh, _ev(lambda e: e['convert']((abs(e['D'] / e['max'](e['X'] * g[0] + e['Y'] * g[1] + g[2], 1e-6) - 1.0) < 0.05) * 255, 'L'), X=X, Y=Y, D=D)))
    k = dark.point([255 - int(i * 0.42) for i in range(256)]); return ImageChops.multiply(im, Image.merge('RGB', (k, k, k)))


# ------------------------------------------------------------------ sheets
def dress(patch, folder=None, set=None):
    """the stands' and scatter rules' species, as things to draw: (things, {rule: count}, triangles)"""
    from lowpoly import scenery, scn_scene
    from lowpoly.fx import hash32, rnd
    things, count, tris, kept = [], {}, 0, {}
    for s in patch.d['stands']:
        g = s['species'] and patch.at(*s['at'])
        if g: z = scn_scene.Thing({k: s[k] for k in ('id', 'species', 'at', 'yaw_deg', 'seed', 'base', 'set', 'hide', 'state', 'q', 'scale', 'tint')}, folder or '.', kept, (s['at'][0], g['y'] + s['lift_m'], s['at'][1])); things.append((z.mesh, z.tex())); tris += len(z.mesh['T']); count[s['id']] = 1
    for name, r in patch.d['scatter'].items():
        S = [(x, 1.0) if isinstance(x, str) else (x[0], x[1]) for x in r['species']]; P = patch.place(name); count[name] = len(P)
        if not S: continue
        sp = []
        for f, w in S: f = os.path.join(folder or '.', f); s = scenery.Species(scenery.load(f)); sp.append((s, scn_render.texture(s, None, os.path.dirname(f)), {}))
        for p in P:
            k = scenery._weighted(rnd(p['seed'], 5, 0, 0), [w for _, w in S]); s, t, kept = sp[k]; v = p['seed'] % max(1, min(6, s.d['variants']))
            if v not in kept: a = scenery.assemble(s, v); kept[v] = (a, a.mesh())
            a, m = kept[v]; was = a.pose; a.pose = scenery.assemble(s, hash32(p['seed'], 6, 0, 0)).pose; things.append((a.posed(tuple(p['pos']), mesh=m), t)); a.pose = was; tris += len(m['T'])
    return things, count, tris


def stand(patch, x, z): g = patch.at(x, z); return (x, g['y'], z) if g else None


VIEWS = ('all', 'above', 'game', 'low')


def sheet(patch, out, set=None, folder=None, size=(960, 600), at=None, dist=17.0, things=(), name='sheet.png', fov=60.0, views=VIEWS):
    W = patch.world; pics = pictures(patch.d, set, folder); x, z = at or (W.x0 + W.X / 2, W.z0 + W.Z / 2); f = stand(patch, x, z); cells = []; mid = (W.x0 + W.X / 2, f[1], W.z0 + W.Z / 2)
    look = [('all of it', Eye(mid, 0, 60, max(W.X, W.Z) * 0.95, 60, size)), ('straight down', Eye(mid, 0, 89.9, max(W.X * size[1] / size[0], W.Z) * 0.92, 60, size))] + [('game camera, turned %d' % y, Eye(_add(f, (0, 1, 0)), y, settings.active().pitch(48), dist, fov, size)) for y in (0, 90, 180, 270)] + [('low, turned %d' % y, Eye(_add(f, (0, 1.2, 0)), y, 12, 7, 60, size)) for y in (20, 200)]
    look = [(l, e) for l, e in look if any({'all': 'all of', 'above': 'straight'}.get(v, v) in l for v in views)]
    for label, e in look: cells.append(scn_render._label(shot(patch, e, pics, patch.d, things, f), label))
    im = scn_render._grid(cells, 2); os.makedirs(out, exist_ok=True); p = os.path.join(out, name); im.save(p); return p


def plan(patch, px_m=10):
    """a map from above: heights as grey, what may be walked on green, water blue, path lines, level names; and the scatter rules' places"""
    m, W = patch.mesh, patch.world; s = lambda p: ((p[0] - W.x0) * px_m, (p[2] - W.z0) * px_m); im = Image.new('RGB', (int(W.X * px_m), int(W.Z * px_m)), (20, 20, 20)); d = ImageDraw.Draw(im); lo, hi = min(p[1] for p in m.P), max(p[1] for p in m.P)
    for i in sorted(range(len(m.T)), key=lambda k: sum(m.P[a][1] for a in m.T[k])): q = [m.P[a] for a in m.T[i]]; g = 70 + 130 * (sum(p[1] for p in q) / 3 - lo) / max(0.1, hi - lo); d.polygon([s(p) for p in q], fill=tuple(int(g * k) for k in ((.75, 1, .7) if m.walk[i] else (1.05, .72, .6))), outline=tuple(int(g * .7) for _ in 'abc'))
    for _, w in patch.water:
        for t in w.T: d.line([s(w.P[a]) for a in t], fill=(80, 130, 190))
    for _, way in W.paths: d.line([((x - W.x0) * px_m, (z - W.z0) * px_m) for x, z in way.P], fill=(230, 200, 90), width=2)
    for k, n in enumerate(patch.d['scatter']):
        c = ((240, 90, 200), (90, 230, 240), (250, 250, 250), (250, 140, 40))[k % 4]
        for p in patch.place(n): x, y = s(p['pos']); d.ellipse((x - 3, y - 3, x + 3, y + 3), outline=c)
    return im


def pieces(K, d, pics, size=(300, 260), cols=6, yaw=28, pitch=34):
    """every piece of a kit by itself, the figure beside it"""
    cells = []
    for n, p in K.items():
        m = terrain.Mesh(); L = terrain.rock_slot(d); terrain.lay(m, p, (0, 0), 0, 0, lambda x, z: [0.0] * 4, 'cliff', (0, 0), 0, L); w, dp = p.size; r = max(w, dp, p.height * 1.15); e = Eye((w / 2, p.height * 0.42, dp / 2), yaw, pitch, r * 1.75, 45, size); cells.append(scn_render._label(shot([m], e, pics, d, figure=(w + 0.7, 0, dp - 0.6), sky=(104, 104, 98)), '%s %d' % (n, p.triangles)))
    return scn_render._grid(cells, cols)

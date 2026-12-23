"""Shapes for objects: furniture, containers, loot, arms, sculpture. The interface is scn_registry.py, 1. Standard library only.
The furniture that is put together from them, from a style and a few sizes, is obj_furniture.py.

WHAT THEY SHARE. Triangles go to the OUTLINE (a cushion's edge, the bend of an arm, a rim), never to round legs: 6 sides are enough under 10 cm. Every form is closed where a turning camera
can look. A builder only says where its faces are (_Draw); normals are found at the end, soft over an edge that is flatter than the shape's crease and hard over a sharper one, so a bent
rod shades round along its length and a board keeps its arris. Pictures are laid on in metres, the grain along the part.

  wood and metal rods   bent_rod  leg  turned  twist      a rail that bends; a raked, sabre or cabriole leg; a lathe form from named turns; a square bar wrung round itself
  cloth and stuffing    cushion  back_cushion  sack  cloth     boxed upholstery with a crown, seam, piping, buttons; the same upright, leaned and curved; a tied bag; a cloth over a table or on a bar
  boxes                 plate  crate  open_box  chest_lid  panel_box     a cut-out board; battens; a box one looks into; its lid; a cabinet whose drawers and doors are nodes
  round vessels         disc  stave_round  vessel  bottle
  arms                  blade  hilt  weapon_head
  small and odd         book  coin_heap  chain  wheel  statue_base  robed_figure  rug  candle
A piece that sits on a rod or a leg can say "on": both give their middle line."""
import math

from lowpoly import scenery
from lowpoly.fx import _add, _cross, _dot, _len, _lerp, _mul, _norm, _sub
from lowpoly.scn_registry import field, shape

TAU = math.tau
UP, X_AXIS, Z_AXIS = (0.0, 1.0, 0.0), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0)


# ------------------------------------------------------------------ what the builders draw with
def _pol(r, a, y=0.0): return (r * math.cos(a), y, -r * math.sin(a))                    # counter-clockwise from above, from +X toward -Z


def _normal(ps): return _norm(tuple(sum(_cross(ps[i], ps[(i + 1) % len(ps)])[j] for i in range(len(ps))) for j in range(3)), UP)


def _round(n): return max(50.0, 360.0 / n + 5)                                           # the crease that keeps n sides soft


class _Draw:
    """faces as they come, each with corners of its own; mesh() joins them and finds the normals: every corner takes the mean, by angle, of the faces round it that turn less than the crease"""
    def __init__(self, R, crease=50.0): self.R, self.F, self.edge, self.node, self.twin = R, [], math.cos(math.radians(crease)), None, {}

    @staticmethod
    def key(p): return tuple(round(x * 2e4) for x in p)

    def tri(self, ps, uvs, skin, n=None):
        """n: a normal of its own (a groove that must be dark), which the faces beside it do not see"""
        if _len(_cross(_sub(ps[1], ps[0]), _sub(ps[2], ps[0]))) > 1e-9: self.F.append((tuple(ps), tuple(uvs), skin, self.node, n))

    def flat(self, ps, skin, along=None):
        """true to scale; along: a direction the grain runs, another strip of the picture each time. A band always goes along the face's longer side"""
        n = _normal(ps); sides = [_sub(ps[(i + 1) % len(ps)], ps[i]) for i in range(len(ps))]
        if along is None:
            if not skin.band: return [skin.plane(p, n) for p in ps]
            along = max(sides, key=_len)
        a = _sub(along, _mul(n, _dot(along, n)))
        if _len(a) < 0.2 * _len(along): a = max(sides, key=_len)                                # the sawn end of a board
        a = _norm(a); b = _cross(n, a); A, B = [_dot(p, a) for p in ps], [_dot(p, b) for p in ps]; a0, b0 = self.R(0, skin.tile[0 if skin.grain == 'u' else 1]), skin.slice(self.R, max(B) - min(B))
        return [skin.along(a0 + x - min(A), b0 + y - min(B)) for x, y in zip(A, B)]

    def poly(self, ps, skin, uvs=None, n=None, along=None):
        """a convex face, counter-clockwise from outside"""
        uvs = uvs or self.flat(ps, skin, along)
        for k in range(1, len(ps) - 1): self.tri((ps[0], ps[k], ps[k + 1]), (uvs[0], uvs[k], uvs[k + 1]), skin, n)

    def loft(self, A, B, skin, uv, closed=True, n=None):
        """one row of quads from ring A to ring B; a ring goes round right-handed about the way from A to B. uv(row 0 or 1, j, 0 or 1: the quad's left or right side)"""
        for j in range(len(A) if closed else len(A) - 1):
            i = (j + 1) % len(A); q = (A[j], A[i], B[i], B[j]); w = (uv(0, j, 0), uv(0, j, 1), uv(1, j, 1), uv(1, j, 0))
            for t in ((0, 1, 2), (0, 2, 3)) if math.dist(q[0], q[2]) <= math.dist(q[1], q[3]) + 1e-9 else ((0, 1, 3), (1, 2, 3)): self.tri([q[x] for x in t], [w[x] for x in t], skin, n)

    def strip(self, A, B, skin, along=None):
        """a flat strip between two lines of points that run the same way, A below B seen from outside: every point is a corner, so that the faces beside it meet it corner to corner"""
        a = _norm(_sub(A[-1], A[0])); s = lambda p: _dot(_sub(p, A[0]), a); q = A + B[::-1]; at = dict(zip(q, self.flat(q, skin, along))); i = j = 0
        while i < len(A) - 1 or j < len(B) - 1:
            if j == len(B) - 1 or (i < len(A) - 1 and s(A[i + 1]) <= s(B[j + 1]) + 1e-9): t = (A[i], A[i + 1], B[j]); i += 1
            else: t = (A[i], B[j + 1], B[j]); j += 1
            self.tri(t, [at[p] for p in t], skin)

    def ring(self, A, B, skin, along=None):
        """four or more flat faces between two outlines, each with its own strip of the picture"""
        for i in range(len(A)): j = (i + 1) % len(A); self.poly([A[i], A[j], B[j], B[i]], skin, along=along or _sub(A[j], A[i]))

    def box(self, lo, hi, skin, drop='', place=None):
        """a board from corner to corner, its grain along its longest side. drop: faces left out, of xXyYzZ (small: the low side). place: moves its corners, without mirroring"""
        (a, b, c), (x, y, z) = lo, hi; size = [x - a, y - b, z - c]; g = max(range(3), key=lambda i: size[i]); al = tuple(float(i == g) for i in range(3)); f = place or (lambda p: p)
        for w, q in (('x', [(a, b, c), (a, b, z), (a, y, z), (a, y, c)]), ('X', [(x, b, z), (x, b, c), (x, y, c), (x, y, z)]), ('y', [(a, b, c), (x, b, c), (x, b, z), (a, b, z)]),
                     ('Y', [(a, y, z), (x, y, z), (x, y, c), (a, y, c)]), ('z', [(x, b, c), (a, b, c), (a, y, c), (x, y, c)]), ('Z', [(a, b, z), (x, b, z), (x, y, z), (a, y, z)])):
            if w not in drop: self.poly([f(p) for p in q], skin, self.flat(q, skin, al))

    def moved(self, f): self.F = [(tuple(f(p) for p in ps), *r) for ps, *r in self.F]; return self

    def mesh(self):
        N = [_norm(_cross(_sub(f[0][1], f[0][0]), _sub(f[0][2], f[0][0]))) for f in self.F]; at = {}; m = scenery.Mesh(); use = {}; key = lambda p: self.twin.get(self.key(p), self.key(p))
        for k, (ps, _, _, _, own) in enumerate(self.F):
            if own is None:
                for i in range(3): at.setdefault(key(ps[i]), []).append((k, math.acos(max(-1.0, min(1.0, _dot(_norm(_sub(ps[(i + 1) % 3], ps[i])), _norm(_sub(ps[(i + 2) % 3], ps[i]))))))))
        for k, (ps, uvs, skin, node, own) in enumerate(self.F):
            I = []
            for p, uv in zip(ps, uvs):
                n = own
                if n is None:
                    s = (0.0, 0.0, 0.0)
                    for o, w in at[key(p)]:
                        if _dot(N[o], N[k]) > self.edge: s = _add(s, _mul(N[o], w))
                    n = _norm(s, N[k])
                j = (self.key(p), tuple(round(x, 5) for x in uv), tuple(round(x, 3) for x in n), skin.name, node)
                if j not in use: use[j] = m.v(p, n, uv)
                I.append(use[j])
            m.pen(skin, node).tri(*I, skin.cut)
        return m


def _around(skin, R, widths, snap=False):
    """where each side of a rod or a drum starts and ends across the grain: one run round it; on a band that is too low for that, a strip of its own for each side. snap: whole tiles round, so no seam"""
    g = sum(widths); T = skin.tile[1 if skin.grain == 'u' else 0]; out = []
    if skin.band and g > skin.height:
        for w in widths: b = skin.slice(R, w); out.append((b, b + w))
        return out
    k = T * max(1, int(g / T + 0.5)) / g if snap and not skin.band and g > 0.75 * T else 1.0; b = skin.slice(R, g) if k == 1.0 else 0.0
    for w in widths: out.append((b, b + w * k)); b += w * k
    return out


def _revolve(d, prof, n, skin, skins=None, lay=None, turn=0.0, foot=True, top=True, wob=None):
    """a turned form: prof [(radius, height)] from the foot; where it comes back down inside, that is the inner wall. skins, lay: {row: another picture}, {row: 'up', 'round', 'flat'}. wob(row, side): out of round"""
    skins, lay = skins or {}, lay or {}; G = [[_pol(r * (wob(i, j) if wob else 1.0), turn + j * TAU / n, y) for j in range(n)] for i, (r, y) in enumerate(prof)]
    w = 2 * max(r for r, _ in prof) * math.sin(math.pi / n); strips, s0, s = {}, {}, 0.0
    for i, (a, b) in enumerate(zip(prof, prof[1:])):
        sk = skins.get(i, skin); L = math.dist(a, b); how = lay.get(i) or ('flat' if abs(b[0] - a[0]) > 1.5 * abs(b[1] - a[1]) else 'up'); how = 'round' if how == 'flat' and sk.band else how
        if sk.ref not in strips: strips[sk.ref], s0[sk.ref] = _around(sk, d.R, [w] * n, True), d.R(0, sk.tile[0 if sk.grain == 'u' else 1])
        if how == 'flat': up = (0.0, 1.0 if b[0] < a[0] else -1.0, 0.0); uv = lambda r, j, e: sk.plane(G[i + r][(j + e) % n], up)
        elif how == 'round': b0 = sk.slice(d.R, L); uv = lambda r, j, e: sk.along(s0[sk.ref] + (j + e) * w, b0 + r * L)
        else: uv = lambda r, j, e: sk.along(s0[sk.ref] + s + r * L, strips[sk.ref][j][e])
        d.loft(G[i], G[i + 1], sk, uv); s += L
    if foot and prof[0][0] > 1e-6: d.poly(G[0][::-1], skins.get('foot', skin))
    if top and prof[-1][0] > 1e-6: d.poly(G[-1], skins.get('top', skin))


SECTION = {'square': [(1, -1), (1, 1), (-1, 1), (-1, -1)], 'soft': [(1, -.45), (1, .45), (.45, 1), (-.45, 1), (-1, .45), (-1, -.45), (-.45, -1), (.45, -1)]}
CREASE = {'round': 85, 'soft': 75, 'square': 40}


def _section(word, sides): return SECTION.get(word) or [(math.cos((j + 0.5) * TAU / sides), math.sin((j + 0.5) * TAU / sides)) for j in range(sides)]


def _bent_path(P, bend, rings, closed=False):
    """[(point, width, height)] with every corner cut by a smooth arc of `rings` rings (2 a chamfer, 3 reads as bent)"""
    n = len(P); out = []
    for i, (p, w, h) in enumerate(P):
        a, b = P[i - 1][0], P[(i + 1) % n][0]
        if not closed and i in (0, n - 1) or bend <= 0 or rings < 2 or _dot(_norm(_sub(p, a)), _norm(_sub(b, p))) > 0.9995: out.append((p, w, h)); continue
        la, lb = math.dist(a, p), math.dist(b, p); c = min(bend, 0.48 * la, 0.48 * lb); q0, q1 = _lerp(p, a, c / la), _lerp(p, b, c / lb)
        for k in range(rings): t = k / (rings - 1.0); out.append((_lerp(_lerp(q0, p, t), _lerp(p, q1, t), t), w, h))
    return out


def _sweep(d, path, section, skin, up=UP, closed=False, caps=('flat', 'flat')):
    """a section carried along [(point, width, height)] without twist; up: where its height points at the start. Returns the middle line"""
    P = [p for p, _, _ in path]; n = len(P); go = lambda i: _norm(_sub(P[(i + 1) % n], P[i % n])); G = []; u = up
    for i, (p, w, h) in enumerate(path):
        a = go(i - 1) if i or closed else go(0); b = go(i) if i < n - 1 or closed else go(n - 2); t = _norm(_add(a, b), a); u = _sub(u, _mul(t, _dot(u, t)))
        if _len(u) < 1e-3: r = Z_AXIS if abs(t[2]) < 0.9 else UP; u = _sub(r, _mul(t, _dot(r, t)))
        u = _norm(u); s = _cross(u, t); f = _sub(b, a); f = _norm(f) if _len(f) > 1e-6 else None; k = min(2.0, 1.0 / max(0.2, _dot(t, a))) - 1; ring = []
        for x, y in section:
            o = _add(_mul(s, x * w / 2), _mul(u, y * h / 2)); ring.append(_add(p, _add(o, _mul(f, _dot(o, f) * k)) if f else o))                                 # the mitre: as thick round the bend as before it
        G.append(ring)
    m = len(section); wide = max(G, key=lambda r: math.dist(r[0], r[m // 2])); B = _around(skin, d.R, [math.dist(wide[j], wide[(j + 1) % m]) for j in range(m)]); s = d.R(0, skin.tile[0 if skin.grain == 'u' else 1])
    for i in range(n if closed else n - 1): L = math.dist(P[i], P[(i + 1) % n]); d.loft(G[i], G[(i + 1) % n], skin, lambda r, j, e: skin.along(s + r * L, B[j][e])); s += L
    if closed: return None
    for ring, (mid, w, h), how, out in ((G[0][::-1], path[0], caps[0], _mul(go(0), -1)), (G[-1], path[-1], caps[1], go(n - 2))):
        if how == 'none': continue
        if how == 'round': top = [_add(_lerp(p, mid, 0.42), _mul(out, 0.32 * min(w, h))) for p in ring]; d.loft(ring, top, skin, lambda i, j, e: skin.along(s + 0.4 * w * i, B[j][e])); ring = top
        d.poly(ring, skin)
    return scenery.Line(P, [min(w, h) / 2 for _, w, h in path])


# ------------------------------------------------------------------ what a table can't check
def _over(*names): return lambda k: ['%s: over 0' % n for n in names if k[n] is not None and min(k[n] if isinstance(k[n], list) else [k[n]]) <= 0]


def _all(*fs): return lambda k: [x for f in fs for x in f(k)]


def _between(name, lo, hi): return lambda k: [] if k[name] is None or lo <= k[name] <= hi else ['%s: %s to %s' % (name, lo, hi)]


def _isnum(x): return isinstance(x, (int, float)) and not isinstance(x, bool)


def _points(name, sizes, least=2): return lambda k: [] if isinstance(k[name], list) and len(k[name]) >= least and all(isinstance(p, list) and len(p) in sizes and all(map(_isnum, p)) for p in k[name]) else ['%s: %d or more lists of %s numbers' % (name, least, ' or '.join(map(str, sizes)))]


def _unless(ok, text): return lambda k: [] if ok(k) else [text]


# ------------------------------------------------------------------ rods, legs, turned forms
@shape('bent_rod', 'a rail, arm, handle, hoop or stretcher: a rod along points, its corners bent smoothly, thinner toward its end if you like', {
    'points': ('list', None, '[[x, y, z], ...], or [x, y, z, width, height] where the section changes (required)'), 'size_m': ('vec2', [0.04, 0.03], 'the section: across, and toward "up"'), 'taper': ('num', 1, 'the end\'s section, share of the start\'s'),
    'section': (('round', 'square', 'soft'), 'round', 'round (an ellipse); square: a hard arris; soft: a flat bar with rounded edges, 8 sides, for slim bent wood'), 'sides': ('int', 6, 'round only'),
    'bend_m': ('num', 0.08, 'how far from a corner the bend begins; 0 a mitre'), 'bend_rings': ('int', 3, 'rings in a bend: 3 reads as bent, 4 for one that is seen close'), 'up': ('vec3', [0, 1, 0], 'where the section\'s height points at the start'),
    'closed': ('bool', False, 'a ring: a rail under a seat, a hoop'), 'cap': (('flat', 'round', 'none'), 'flat', 'the end'), 'cap_foot': (('flat', 'round', 'none'), 'flat', 'the start')},
    role='beam', faults=_all(_points('points', (3, 5)), _over('size_m', 'taper'), _between('sides', 3, 16), _between('bend_rings', 1, 8)))
def _bent_rod(k, R, job):
    P = [tuple(map(float, p)) for p in k['points']]; S = [0.0]; w, h = k['size_m']
    for a, b in zip(P, P[1:]): S.append(S[-1] + math.dist(a[:3], b[:3]))
    path = []
    for p, s in zip(P, S): t = 1 + (k['taper'] - 1) * s / max(1e-9, S[-1]); path.append((p[:3], *(p[3:] or (w * t, h * t))))
    d = _Draw(R, CREASE[k['section']]); line = _sweep(d, _bent_path(path, k['bend_m'], k['bend_rings'], k['closed']), _section(k['section'], k['sides']), job.skin(), tuple(map(float, k['up'])), k['closed'], (k['cap_foot'], k['cap']))
    T = [min(w, h) for _, w, h in path]; bits = sorted(a + (b - a) * (i + .5) / 8 for a, b, l in zip(T, T[1:], [q - p for p, q in zip(S, S[1:])]) for i in range(8) for _ in range(max(1, round(20 * l / S[-1]))))                 # as thick as four fifths of its length is at least: a stake's point and a toe's tip are not a thin bar
    job.solid(thick_m=bits[len(bits) // 5] if bits else min(T), data={'length_m': S[-1], 'width_m': bits[len(bits) // 5] if bits else min(T)}); m = d.mesh(); return (m, line) if line else m


def leg_path(form, height, top, foot, splay):
    """[(out, y, thickness)] of a leg from its top down, in the plane it leans in"""
    e = math.tan(math.radians(splay)) * height; mix = lambda s: top + (foot - top) * s; a = 0.11 * height
    if form == 'sabre': return [(e * s * s, height * (1 - s), mix(s)) for s in (0, .35, .7, 1)]
    if form == 'cabriole': return [(0, height, top), (a * .7, height * .87, top * 1.25), (a * .75, height * .70, top * 1.02), (a * .35 + e * .4, height * .38, mix(.72)), (e, height * .13, foot * .85), (e + a * .5, height * .045, foot * 1.5), (e + a * .5, 0, foot * 1.35)]
    return [(0, height, top), (0 if form == 'post' else e, 0, foot)]


@shape('leg', 'one leg, its pivot on the ground under its top; it leans, or swings out, toward out_deg', {
    'form': (('raked', 'sabre', 'cabriole', 'post'), 'raked', 'raked: a straight taper that leans out; sabre: swept out toward the foot; cabriole: a knee, an ankle and a pad; post: upright'), 'height_m': ('num', 0.4, ''), 'top_m': ('num', 0.042, 'thickness at the top'), 'foot_m': ('num', 0.028, 'and at the foot'),
    'splay_deg': ('num', 8, 'from upright, foot outward'), 'out_deg': ('num', 0, 'the way it leans: 0 = +X, 90 = +Z'), 'section': (('round', 'square', 'soft'), 'round', ''), 'sides': ('int', 6, 'round only'), 'flat': ('num', 1, 'its thickness sideways, share of that in the plane it leans in: 0.6 a blade'),
    'tip_m': ('num', 0, 'a ferrule this high at the foot'), 'tip': ('material', None, 'of the ferrule'), 'top': ('bool', False, 'closed on top (it is hidden under a seat)')},
    role='leg', faults=_all(_over('height_m', 'top_m', 'foot_m', 'flat'), _between('sides', 3, 12), _between('splay_deg', -45, 60), _unless(lambda k: 0 <= k['tip_m'] <= k['height_m'] / 2, 'tip_m: 0 to half the height')))
def _leg(k, R, job):
    a = math.radians(k['out_deg']); o = (math.cos(a), 0.0, math.sin(a)); d = _Draw(R, CREASE[k['section']]); sec = _section(k['section'], k['sides']); full = [((o[0] * x, y, o[2] * x), t * k['flat'], t) for x, y, t in leg_path(k['form'], k['height_m'], k['top_m'], k['foot_m'], k['splay_deg'])]; path = full; metal = k['tip_m'] and job.skin('tip')
    if metal:
        i = next(i for i, p in enumerate(path) if p[0][1] < k['tip_m']); (p, w, t), (q, v, r) = path[i - 1], path[i]; s = (p[1] - k['tip_m']) / (p[1] - q[1]); cut = (_lerp(p, q, s), w + (v - w) * s, t + (r - t) * s)
        _sweep(d, [(p, w * 1.1, t * 1.1) for p, w, t in [cut] + path[i:]], sec, metal, o); path = path[:i] + [cut]
    _sweep(d, path, sec, job.skin(), o, caps=('flat' if k['top'] else 'none', 'none' if metal else 'flat')); d.moved(lambda p: (p[0], max(0.0, p[1]), p[2])); job.solid(thick_m=min(w for _, w, _ in full)); return d.mesh(), scenery.Line([p for p, _, _ in full], [w / 2 for _, w, _ in full])


TURNS = {'cylinder': [(1, 0), (1, 1)], 'taper': [(1, 0), (None, 1)], 'ball': [(.5, 0), (.88, .16), (1, .5), (.88, .84), (.5, 1)], 'vase': [(.55, 0), (.93, .2), (1, .36), (.62, .78), (.5, 1)], 'urn': [(.5, 0), (.62, .22), (1, .64), (.93, .8), (.55, 1)],
         'ring': [(.78, 0), (1, .3), (1, .7), (.78, 1)], 'cove': [(1, 0), (.66, .45), (.8, 1)], 'bun': [(.62, 0), (1, .32), (.95, .7), (.5, 1)], 'spindle': [(.6, 0), (1, .45), (.6, 1)], 'dish': [(.3, 0), (.96, .72), (1, 1)], 'spike': [(1, 0), (.02, 1)], 'block': None}


@shape('turned', 'a lathe form from named turns, from the foot up: table legs, balusters, bedposts, pedestals, knobs, candlesticks', {
    'turns': ('list', None, '[[name, length share, radius share, end radius share], ...] from the foot up (required). Names: %s. taper goes from its radius to its end radius; block is left square, where rails join' % ', '.join(TURNS)),
    'height_m': ('num', 0.7, ''), 'radius_m': ('num', 0.05, 'the widest: radius share 1'), 'sides': ('int', 7, '6 to 8 for legs, 10 to 14 for a pedestal over 0.3 m wide'), 'foot': ('bool', True, 'closed below'), 'top': ('bool', True, 'closed on top')},
    role='leg', faults=_all(_over('height_m', 'radius_m'), _between('sides', 3, 24), _unless(lambda k: isinstance(k['turns'], list) and k['turns'] and all(isinstance(t, list) and 2 <= len(t) <= 4 and t[0] in TURNS and all(_isnum(x) and x > 0 for x in t[1:]) for t in k['turns']), 'turns: [name, length, radius, end radius], names: %s' % ', '.join(TURNS))))
def _turned(k, R, job):
    n = k['sides']; d = _Draw(R, _round(n)); skin = job.skin(); whole = float(sum(t[1] for t in k['turns'])); y = 0.0; H, r1 = k['height_m'], k['radius_m']; runs = [[]]; thin = [2 * r1]
    for name, L, *r in k['turns']:
        L = L / whole * H; a = (r[0] if r else 1.0) * r1; b = r[1] * r1 if len(r) > 1 else a
        if name == 'block': d.box((-a, y, -a), (a, y + L, a), skin, '' if y or k['foot'] else 'y'); runs.append([])                      # round it stands a square of the same width, closed, so nothing is open where they meet
        else: runs[-1] += [q for x, s in TURNS[name] for q in [(b if x is None else a * x, y + L * s)] if not runs[-1] or math.dist(q, runs[-1][-1]) > 1e-6]
        y += L
    for i, P in enumerate(runs):
        if len(P) > 1: _revolve(d, P, n, skin, foot=k['foot'] and i == 0, top=k['top'] and i == len(runs) - 1); thin += [2 * r for r, _ in P if r > .1 * r1]
    job.solid(thick_m=min(thin)); return d.mesh(), scenery.Line([(0.0, 0.0, 0.0), (0.0, H, 0.0)], [r1 * 0.6] * 2)


@shape('twist', 'a square bar wrung round itself, with a square block at each end where rails join: barley-sugar legs and posts', {
    'height_m': ('num', 0.42, ''), 'thick_m': ('num', 0.05, 'of the blocks; the twist is as thick over its corners'), 'turn_deg': ('num', 420, 'how far it is wrung: 270 to 450, more to the metre is noise'), 'rings': ('int', 6, 'lengths of the twisted part'), 'blocks': ('vec2', [0.12, 0.16], 'the block at the foot and at the top, shares of the height'),
    'foot': ('bool', True, 'a bun under the lower block')}, role='leg', faults=_all(_over('height_m', 'thick_m'), _between('rings', 3, 16), _unless(lambda k: min(k['blocks']) >= 0 and sum(k['blocks']) < .7, 'blocks: 0 to 0.7 together')))
def _twist(k, R, job):
    H, t, n = k['height_m'], k['thick_m'] / 2, k['rings']; skin = job.skin(); d = _Draw(R, 62); y0 = t * 1.1 if k['foot'] else 0.0; a, b = y0 + k['blocks'][0] * H, H - k['blocks'][1] * H; L = b - a; w = t * 1.24
    if k['foot']: _revolve(d, [(t * .6, 0), (t * 1.05, y0 * .5), (t * .6, y0)], 5, skin, top=False)
    if a > y0: d.box((-t, y0, -t), (t, a, t), skin)
    if H > b: d.box((-t, b, -t), (t, H, t), skin)
    G = [[(w * math.cos(q), a + L * i / n, -w * math.sin(q)) for j in range(4) for q in (math.radians(45 + k['turn_deg'] * i / float(n)) + j * TAU / 4,)] for i in range(n + 1)]; B = _around(skin, R, [w * math.sqrt(2)] * 4); s = R(0, skin.tile[0 if skin.grain == 'u' else 1])
    d.edge = math.cos(math.radians(38))
    for i in range(n): d.loft(G[i], G[i + 1], skin, lambda r, j, e: skin.along(s + (i + r) * L / n, B[j][e]))
    d.poly(G[0][::-1], skin); d.poly(G[-1], skin); job.solid(thick_m=2 * t * .9); return d.mesh(), scenery.Line([(0.0, 0.0, 0.0), (0.0, H, 0.0)], [t, t])


# ------------------------------------------------------------------ upholstery and cloth
def _rounded(w, d, r_front, r_back, n, inset=0.0, cols=1, puff=0.0):
    """a cushion's outline from above, counter-clockwise from the front's right corner: n points a corner, the front and the back cut in cols; the last `cols` sides are the front"""
    out = []; X, Z = w / 2 - inset, d / 2 - inset
    def long_side(sz): x0, z0 = out[-1]; out.extend((x0 - 2 * x0 * c / cols, z0 + sz * puff * (1 - (2.0 * c / cols - 1) ** 2)) for c in range(1, cols))
    for sx, sz, r, a in ((1, 1, r_front, -90), (1, -1, r_back, 0), (-1, -1, r_back, 90), (-1, 1, r_front, 180)):
        r = max(0.004, min(r - inset * 0.6, 0.98 * X, 0.98 * Z))
        for i in range(n): t = math.radians(a + 90.0 * i / (n - 1)); out.append((sx * (X - r) + r * math.cos(t), sz * (Z - r) - r * math.sin(t)))
        if a == 0: long_side(-1)
    long_side(1); return out


def _stitch(d, A, B, skin, uv, put):
    """a band of triangles between an outer loop and an inner one with fewer corners, both counter-clockwise from outside"""
    j0 = min(range(len(B)), key=lambda j: math.dist(A[0], B[j])); B = B[j0:] + B[:j0]; i = j = 0; a, b = len(A), len(B)
    while i < a or j < b:
        p, q, p1, q1 = A[i % a], B[j % b], A[(i + 1) % a], B[(j + 1) % b]
        if j >= b or i < a and math.dist(p1, q) <= math.dist(p, q1): T = (p, p1, q); i += 1
        else: T = (p, q1, q); j += 1
        d.tri([put(x) for x in T], [uv(x) for x in T], skin)


def _pad(k, R, job, w, t, dp, r_front, r_back, put, bent):
    """boxed upholstery in its own flat space: x across, y its thickness, z to the front, laid out as it is sewn: a big face, a strip round the side, a seam between them. put: from there to the piece's space"""
    d = _Draw(R, 105); skin = job.skin(); pipe = job.skin('piping') or skin; sag = 0.03 * k['used']; bc, br = [int(x) for x in k['buttons'] or (0, 0)]; cols, rows = max(int(k['panel'][0]), 2 * bc), max(int(k['panel'][1]), 2 * br)
    crown = min(k['crown_m'], 0.45 * t); seam = k['seam']; h = {'none': 0.0, 'line': 0.007, 'piping': 0.012}[seam]; y1 = t - crown - h / 2; ox, oz = R(0, skin.tile[0]), R(0, skin.tile[1]); extra = []; dents = []
    ring = lambda inset, y: [(x, y, z) for x, z in _rounded(w, dp, r_front, r_back, k['corner_points'], inset, cols, k['puff_m'])]; base = ring(0.0, 0.0); S = [base[0][0]]
    for p, q in zip(base, base[1:] + base[:1]): S.append(S[-1] + math.dist(p, q))
    whole = S[-1] - S[0]; front = len(base) - cols; lap = lambda j: whole if j >= front else 0.0                                          # the side takes up the big face's threads along the front; its own join is at the front's left corner
    side = lambda y0, y1: lambda i, j, e: skin.uv(ox + S[j + e] - lap(j), oz - dp / 2 - t + (y1 if i else y0)); flat = lambda sign: lambda p: skin.uv(ox + sign * p[0], oz - p[2])
    G = [ring(0.010, 0.0)] + ([ring(-k['bulge_m'], 0.46 * t)] if k['bulge_m'] else []) + [ring(0.004, y1)]; M = [[put(p) for p in g] for g in G]; start = G[-1]
    for A, B, a, b in zip(M, M[1:], G, G[1:]): d.loft(A, B, skin, side(a[0][1], b[0][1]))
    if h:
        start = ring(0.007, y1 + h); up = [put(p) for p in start]; d.twin.update((d.key(b), d.key(a)) for a, b in zip(M[-1], up))                  # both sides of the seam shade as one round edge
        if seam == 'line': d.loft(M[-1], up, pipe, side(y1, y1 + h) if pipe is skin else lambda i, j, e: pipe.along(S[j + e], i * h), n=(0.0, -1.0, 0.0))                  # a narrow face that looks down: always in shade, so it reads as the stitched line
        else: out = [put(p) for p in ring(-0.007, y1 + h * 0.55)]; c = _Draw(R, 80); lay = lambda i, j, e: pipe.along(S[j + e], 0.002 + 0.008 * i); c.loft(M[-1], out, pipe, lay); c.loft(out, up, pipe, lay); extra.append(c.mesh())
    def panel(A, y0, high, sign, top):
        """the big face: a grid inside the seam, raised to the crown, joined to the seam's loop"""
        r = max(r_front, r_back); e = max(min(0.09, 0.2 * min(w, dp)), .62 * r if r > .165 else 0); X, Z = w / 2 - e, dp / 2 - e; g = []; uv = flat(sign); hump = lambda s, n: 1 - abs(2.0 * s / n - 1)
        for i in range(cols + 1):
            for j in range(rows + 1):
                a, b = hump(i, cols), hump(j, rows); y = y0 + sign * high * (0.72 + 0.28 * a * (2 - a) * b * (2 - b))
                if top:
                    y -= 2.2 * sag * a * b
                    if bc and br and i % 2 and j % 2 and i < 2 * bc and j < 2 * br: y -= 0.016; dents.append((-X + 2 * X * i / cols, y, Z - 2 * Z * j / rows))
                g.append((-X + 2 * X * i / cols, y, Z - 2 * Z * j / rows))
        at = lambda i, j: g[i * (rows + 1) + j]; loop = [at(i, 0) for i in range(cols)] + [at(cols, j) for j in range(rows)] + [at(i, rows) for i in range(cols, 0, -1)] + [at(0, j) for j in range(rows, 0, -1)]
        _stitch(d, A[::sign], loop[::sign], skin, uv, put)
        for i in range(cols):
            for j in range(rows):
                q = [at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1)][::sign]
                for x in ((0, 1, 2), (0, 2, 3)) if (i < cols / 2.0) != (j < rows / 2.0) else ((0, 1, 3), (1, 2, 3)): d.tri([put(q[c]) for c in x], [uv(q[c]) for c in x], skin)
    panel(start, start[0][1], crown - (h / 2 if h else 0), 1, True)
    if bent: panel(G[0], 0.0, 0.25 * crown, -1, False)
    elif k['bottom']: d.poly(M[0][::-1], skin, [flat(-1)(p) for p in G[0]][::-1])
    b = _Draw(R, 80); r = 0.016
    for x, y, z in dents:
        rim = [(x + r * math.cos(a * TAU / 5), y + 0.002, z - r * math.sin(a * TAU / 5)) for a in range(5)]
        for a in range(5): q = (rim[a], rim[(a + 1) % 5], (x, y + 0.010, z)); b.tri([put(p) for p in q], [pipe.along(p[0] - x + r, p[2] - z + r) for p in q], pipe)
    m = d.mesh()
    for e in extra + [b.mesh()]: m.add(e)
    return m


_PAD = {'corner_points': ('int', 3, 'points on each rounded corner'), 'bulge_m': ('num', 0.012, 'the sides swell by this; 0 saves a ring of triangles: thin pads'), 'crown_m': ('num', 0.03, 'the big face\'s middle over its seam: foam 0.02 to 0.035, down 0.05'), 'puff_m': ('num', 0.012, 'the long edges swell in outline by this'),
        'seam': (('none', 'line', 'piping'), 'line', 'the edge of the big face: a stitched line, or a raised cord'), 'piping': ('material', None, 'of the seam, the cord and the buttons (default: the same)'), 'panel': ('vec2', [2, 2], 'cells of the big face, across and deep: 1, 1 is the cheapest'),
        'buttons': ('vec2', None, '[across, deep]: buttons, each in a dent'), 'used': ('num', 0, '0 new to 1: how far the middle has sunk'), 'bottom': ('bool', True, 'closed below, or behind')}
_pad_faults = _all(_over('size_m'), _between('corner_points', 2, 6), _between('used', 0, 1), _between('bulge_m', 0, 0.2), _between('crown_m', 0.006, 0.3), _unless(lambda k: all(1 <= x <= 12 for x in k['panel']), 'panel: 1 to 12 cells each way'),
                   _unless(lambda k: k['buttons'] is None or all(1 <= x <= 6 for x in k['buttons']), 'buttons: 1 to 6 each way'), _unless(lambda k: k['size_m'][1 if k['shape'] == 'cushion' else 2] >= 0.03, 'size_m: a cushion under 3 cm thick is a cloth or a plate'))


@shape('cushion', 'a boxed seat cushion, mattress or pad: soft corners, swelling sides, a crowned top, a seam. Its pivot the middle of its underside, its front to +Z. A wider sofa gets more of them, never a stretched one', dict({
    'size_m': ('vec3', [0.58, 0.15, 0.56], 'width, thickness, depth'), 'corner_m': ('num', 0.06, 'corner radius seen from above'), 'corner_back_m': ('num', None, 'and at the back (default: the same)'), 'seat': ('bool', False, 'somebody sits here: gives a "seat" socket on its top, looking to the front'), 'seats': ('int', 1, 'one cushion for so many: that many sockets side by side')}, **_PAD),
    role='cushion', faults=_pad_faults, sockets=lambda k: ['seat'] if k.get('seat') else [])
def _cushion(k, R, job):
    w, t, dp = k['size_m']; m = _pad(k, R, job, w, t, dp, k['corner_m'], k['corner_back_m'] if k['corner_back_m'] is not None else k['corner_m'], lambda p: p, False)
    for i in range(k['seats'] if k['seat'] else 0): b = w / k['seats']; job.socket('seat', ((i + .5) * b - w / 2, t, 0) if k['seats'] > 1 else (0, t, 0), width_m=round(b, 3), depth_m=round(dp, 3))
    job.solid(thick_m=t, data={'top_m': t}); return m


@shape('back_cushion', 'an upright pad to lean on: a sofa\'s back, a chair\'s curved shell, a headboard. Its pivot the middle of the foot of its FRONT face, its face to +Z', dict({
    'size_m': ('vec3', [0.58, 0.42, 0.12], 'width along the curve, height, thickness'), 'corner_m': ('num', 0.07, 'radius of the upper corners'), 'corner_low_m': ('num', 0.03, 'and of the lower ones'), 'lean_deg': ('num', 14, 'the top this far back from upright'),
    'wrap_deg': ('num', 0, 'curved round the sitter by this in all: 20 a dished back, 120 to 180 a shell'), 'arch_m': ('num', 0, 'its top edge this much higher in the middle'), 'flare': ('num', 1, 'the top\'s width, share of the foot\'s')}, **_PAD),
    role='cushion', faults=_all(_pad_faults, _between('lean_deg', -10, 60), _between('wrap_deg', 0, 300), _between('flare', 0.4, 2)))
def _back_cushion(k, R, job):
    w, h, t = k['size_m']; L = math.radians(k['lean_deg']); phi = math.radians(k['wrap_deg']); rho = w / phi if phi > 1e-3 else None; c, s = math.cos(L), math.sin(L); cells = [max(int(k['panel'][0]), int(math.ceil(k['wrap_deg'] / 26.0))), k['panel'][1]]
    def put(p):
        x, e, y = p[0], t - p[1], h / 2 - p[2]; u = y / h; x *= 1 + (k['flare'] - 1) * u; y += k['arch_m'] * u * (1 - (2.0 * p[0] / w) ** 2); z = -e
        if rho: a = x / rho; x, z = (rho + e) * math.sin(a), rho - (rho + e) * math.cos(a)
        return (x, y * c + z * s, z * c - y * s)
    m = _pad(dict(k, panel=cells), R, job, w, t, h, k['corner_low_m'], k['corner_m'], put, bool(rho) or k['arch_m'] > 0); job.solid(thick_m=t, data={'lean_deg': k['lean_deg']}); return m


SACK = {'stand': [(.74, 0), (.97, .07), (1.0, .28), (.9, .52), (.62, .72), (.24, .84), (.17, .87), (.34, .96), (.26, 1.0)], 'full': [(.72, 0), (.98, .1), (1.0, .4), (.84, .72), (.45, .92), (.001, 1.0)], 'open': [(.76, 0), (.98, .1), (1.0, .36), (.86, .7), (.84, .9), (.96, 1.0), (.8, .97), (.72, .8)]}


@shape('sack', 'a bag of grain, flour or coin: standing with a tied neck, open with something in it, or lying down', {
    'form': (('stand', 'full', 'open', 'lie'), 'stand', 'stand: tied at the neck; full: sewn shut; open: rolled rim, its contents a flat cap; lie: tied, on its side'), 'size_m': ('vec2', [0.42, 0.62], 'width, height (length when it lies)'), 'sides': ('int', 8, ''), 'lumps': ('num', 0.09, 'uneven by this share'),
    'slump': ('num', 0.5, '0 upright to 1: sagging to one side and out at the foot'), 'tie': ('material', None, 'of the cord round the neck'), 'fill': ('material', None, 'open: what is in it')},
    role='body', faults=_all(_over('size_m'), _between('sides', 5, 14), _between('lumps', 0, 0.4), _between('slump', 0, 1)))
def _sack(k, R, job):
    f = k['form']; lie = f == 'lie'; P = SACK['stand' if lie else f]; W, H = k['size_m']; n = k['sides']; skin = job.skin(); d = _Draw(R, 70); J = [[1 + k['lumps'] * R(-1, 1) * min(1.0, r * 1.4) for _ in range(n)] for r, _ in P]; z = k['slump']; lean = R(0, TAU)
    prof = [(r * W / 2 * (1 + 0.10 * z * max(0.0, 1 - s / .3)), s * H * (1 - 0.08 * z)) for r, s in P]; skins = {'top': job.skin('fill') or skin} if f == 'open' else {5: job.skin('tie')} if P is SACK['stand'] and k['tie'] else {}
    _revolve(d, prof, n, skin, skins, {5: 'round'}, wob=lambda i, j: J[i][j], top=f != 'full')
    def move(p):
        x, y, q = p; s = max(0.0, y / H); b = 0.10 * z * W * s * s; x += b * math.cos(lean); q -= b * math.sin(lean)
        return (x * 1.08, max(-0.30 * W, q * 0.78) + 0.30 * W, H / 2 - y) if lie else (x, y, q)                                       # on its side: flat where it lies, a little wider
    d.moved(move); job.solid(thick_m=W * 0.3); return d.mesh()


@shape('cloth', 'a cloth: over a table or bed with its edge falling in folds (its pivot the middle of the top it lies on), or hanging from a bar (its pivot the middle of its upper edge)', {
    'form': (('over', 'round', 'hang'), 'over', 'over a box, over a round table, or hanging: a banner, a curtain'), 'size_m': ('vec2', [1.2, 0.8], 'of what it lies on: width, depth (round: width); hanging: its width and length'), 'drop_m': ('nums', [0.25], 'over: how far it falls: one number, or front, right, back, left. 0: ends at that edge'),
    'fold_m': ('num', None, 'depth of the folds (default 0.035, hanging 0.07)'), 'cells': ('vec2', None, 'hang: across and down (default 4, 4)'), 'fold_every_m': ('num', 0.2, 'over: a fold every so often'), 'hem': (('straight', 'point', 'swallow', 'torn'), 'straight', 'hang: its lower edge'), 'lift_m': ('num', 0.006, 'over what it lies on'),
    'fit': ('bool', False, 'hang: the picture (or band) once over the whole cloth, for an emblem'), 'lining': ('material', None, 'its other side (default: the same)')},
    role='trim', faults=_all(_over('size_m', 'fold_every_m'), _between('fold_m', 0, 0.3), _unless(lambda k: len(k['drop_m']) in (1, 4) and min(k['drop_m']) >= 0, 'drop_m: one number, or four: front, right, back, left'), _unless(lambda k: k['cells'] is None or all(1 <= x <= 16 for x in k['cells']), 'cells: 1 to 16')))
def _cloth(k, R, job):
    skin = job.skin(); back = job.skin('lining') or skin; d, under = _Draw(R, 80), _Draw(R, 80); W, D = k['size_m']; F = k['fold_m'] if k['fold_m'] is not None else 0.07 if k['form'] == 'hang' else 0.035; ox, oz = R(0, skin.tile[0]), R(0, skin.tile[1])
    def sheet(A, B, uv, closed):
        """both sides, unless the material draws both itself; each has normals of its own"""
        d.loft(A, B, skin, uv, closed)
        if not skin.m['two_sided']: under.loft(B, A, back, lambda i, j, e: uv(1 - i, j, e), closed)
    if k['form'] == 'hang':
        c, r = [int(x) for x in k['cells'] or (4, 4)]; ph = R(0, TAU); G = []
        for j in range(r + 1):
            s = j / float(r); row = []
            for i in range(c + 1):
                x = i / float(c) - 0.5; e = abs(2 * x); y = -D * s
                if j == r: y += {'straight': 0, 'point': 0.18 * D * (e - 0.5), 'swallow': 0.16 * D * (0.5 - e), 'torn': D * R(-0.04, 0.12)}[k['hem']]
                row.append((W * x * (1 - 0.03 * s), y, F * (0.25 + 0.75 * s) * math.sin(ph + TAU * x * max(1.0, W / 0.55) + 1.3 * s) + 0.4 * F * s * math.sin(ph * 2 + 5 * s)))
            G.append(row)
        def lay(p, i):
            a = i / float(c); return skin.fit(a, min(1.0, max(0.0, -p[1] / D))) if k['fit'] else skin.along(ox - p[1], W * a) if skin.band else skin.uv(ox + W * a, oz + p[1])
        for j in range(r): sheet(G[j + 1], G[j], lambda i, x, e: lay(G[j + 1 - i][x + e], x + e), False)
    else:
        dr = [float(x) for x in (k['drop_m'] * 4 if len(k['drop_m']) == 1 else k['drop_m'])]; L = k['lift_m']; step = k['fold_every_m'] / 2; pts = []                                         # (x, z, the way out, how far it falls, how much of the fold)
        if k['form'] == 'round':
            n = 2 * max(5, int(math.pi * W / (2 * step) + 0.5))
            for i in range(n): a = i * TAU / n; pts.append((W / 2 * math.cos(a), -W / 2 * math.sin(a), (math.cos(a), -math.sin(a)), dr[0], float(i % 2)))
        else:
            C = [(-1, 1), (1, 1), (1, -1), (-1, -1)]
            for i in range(4):
                (a, b), (x, y) = C[i], C[(i + 1) % 4]; out = ((0, 1), (1, 0), (0, -1), (-1, 0))[i]; m = 2 * max(1, int((D if i % 2 else W) / (2 * step) + 0.5)); q = math.sqrt(.5); near = min(dr[i - 1], dr[i]); pts.append((a * W / 2, b * D / 2, (a * q, b * q), near * 1.22, 1.6))
                for c in range(1, m): t = c / float(m); pts.append((W / 2 * (a + (x - a) * t), D / 2 * (b + (y - b) * t), out, dr[i] * R(0.96, 1.04), float(c % 2 == 0)))
        row = lambda out, fall: [(x + o[0] * out(f), L - min(fall, dp), z + o[1] * out(f)) if dp else (x, L, z) for x, z, o, dp, f in pts]; rim, edge, hem = row(lambda f: 0.0, 0.0), row(lambda f: 0.010, 0.022), row(lambda f: 0.012 + F * (0.12 + 0.88 * f), 9.0); S = [0.0]; deep = sum(p[3] for p in pts) / len(pts)
        for a, b in zip(rim, rim[1:] + rim[:1]): S.append(S[-1] + math.dist(a, b))
        top = lambda p: skin.uv(ox + p[0], oz - p[2]) if not skin.band else skin.along(ox + p[0], D / 2 - p[2]); lay = lambda y0, y1: lambda i, j, e: skin.along(ox + S[j + e], y1 if i else y0) if skin.band else skin.uv(ox - W / 2 + S[j + e], oz - D / 2 - (y1 if i else y0)); mid = (0.0, L, 0.0)
        for a, b in zip(rim, rim[1:] + rim[:1]): d.tri((mid, a, b), (top(mid), top(a), top(b)), skin)
        sheet(edge, rim, lay(0.024, 0.0), True); sheet(hem, edge, lay(max(0.024, deep), 0.024), True)
    m = d.mesh(); m.add(under.mesh()); job.solid(thick_m=0.005); return m


@shape('rug', 'a rug, a mat or a skin lying flat: its picture once over the whole, its edge a finger thick, a ripple or a turned corner. Its pivot the middle of the ground it lies on', {
    'form': (('rect', 'round', 'skin'), 'rect', 'skin: the outline of a hide, legs and neck'), 'size_m': ('vec2', [2.0, 1.35], 'width, depth'), 'thick_m': ('num', 0.014, ''), 'cells': ('vec2', [4, 3], 'rect: only a rug that ripples needs them'), 'ripple_m': ('num', 0.0, 'it lies in low waves this high'), 'curl_m': ('num', 0.0, 'one corner turned up this high'),
    'edge': ('material', None, 'of the rim (default: the same)'), 'fringe_m': ('num', 0.0, 'threads on the two short ends, this long'), 'sides': ('int', 14, 'round'), 'fit': ('bool', True, 'the picture once over it; false: in metres')}, role='trim',
    faults=_all(_over('size_m', 'thick_m'), _between('ripple_m', 0, .2), _between('curl_m', 0, .3), _between('fringe_m', 0, .3), _between('sides', 6, 28), _unless(lambda k: all(1 <= x <= 12 for x in k['cells']), 'cells: 1 to 12')))
def _rug(k, R, job):
    W, D = k['size_m']; t = k['thick_m']; skin = job.skin(); rim = job.skin('edge') or skin; d = _Draw(R, 60); ph = R(0, TAU); o = R(0, skin.tile[0]), R(0, skin.tile[1])
    def up(x, z):
        c = max(0.0, (x / W + z / D - .62) / .38); return t + (k['ripple_m'] * (.5 + .5 * math.sin(ph + x * 7.0 / max(.8, W) * 1.6 + .8 * math.sin(z * 2.2))) if k['ripple_m'] else 0) * (1 if abs(x) < .49 * W else .3) + k['curl_m'] * c * c
    uv = lambda p: skin.fit(p[0] / W + .5, p[2] / D + .5) if k['fit'] else skin.uv(o[0] + p[0], o[1] - p[2])
    if k['form'] == 'rect':
        n, m = [int(x) for x in k['cells']] if k['ripple_m'] or k['curl_m'] else (1, 1); G = [[(x, up(x, z), z) for i in range(n + 1) for x in (W * (i / float(n) - .5),)] for j in range(m + 1) for z in (D * (.5 - j / float(m)),)]
        for j in range(m):
            for i in range(n):
                q = (G[j][i], G[j][i + 1], G[j + 1][i + 1], G[j + 1][i])
                for x in ((0, 1, 2), (0, 2, 3)) if (i + j) % 2 else ((0, 1, 3), (1, 2, 3)): d.tri([q[c] for c in x], [uv(q[c]) for c in x], skin)
        O = G[0][:-1] + [r[-1] for r in G][:-1] + G[-1][:0:-1] + [r[0] for r in G][:0:-1]
    else:
        n = k['sides']; P = [(.5 * math.cos(a * TAU / n), .5 * math.sin(a * TAU / n)) for a in range(n)] if k['form'] == 'round' else [(-.42, .38), (-.36, .24), (-.20, .27), (.0, .24), (.20, .27), (.34, .25), (.46, .40), (.50, .30), (.40, .14), (.43, .0), (.40, -.14), (.50, -.30), (.46, -.40), (.34, -.25), (.20, -.27), (.0, -.24), (-.20, -.27), (-.36, -.24), (-.42, -.38), (-.50, -.30), (-.44, -.20), (-.40, -.06), (-.56, .0), (-.40, .06), (-.44, .20), (-.50, .30)]
        if k['form'] == 'skin': P = [(x * W * (1 + R(-.05, .05)), -y * D * (1 + R(-.06, .06)) * 1.25) for x, y in P]
        else: P = [(x * W, y * D) for x, y in P]
        O = [(x, up(x, -y), -y) for x, y in P]
        for i, j, l in _ears(P): d.tri([O[i], O[j], O[l]], [uv(O[c]) for c in (i, j, l)], skin)
    L = [(p[0] * 1.004, 0.0, p[2] * 1.004) for p in O]; s = 0.0
    for i in range(len(O)): j = (i + 1) % len(O); w = math.dist(O[i], O[j]); q = [L[i], L[j], O[j], O[i]]; e = [uv(p) for p in (O[i], O[j], O[j], O[i])] if k['fit'] and rim is skin else [rim.along(s, 0), rim.along(s + w, 0), rim.along(s + w, t), rim.along(s, t)]; d.poly(q, rim, e); s += w
    if k['fringe_m'] and k['form'] == 'rect':
        f = k['fringe_m']; n = max(4, int(D / .11))
        for sx in (1, -1):
            for i in range(n): z = D * ((i + .5) / n - .5); h = D / n * .36; y = t * .7; q = [(sx * W / 2, y, z + h), (sx * (W / 2 + f * R(.75, 1.1)), .003, z + h * R(-.4, .4)), (sx * W / 2, y, z - h)]; d.poly(q if sx > 0 else q[::-1], rim)
    job.solid(thick_m=t); return d.mesh()


# ------------------------------------------------------------------ boards and boxes
OUTLINES = {'rect': [(-.5, 0), (.5, 0), (.5, 1), (-.5, 1)], 'shield': [(0, 0), (.24, .16), (.42, .40), (.5, .70), (.5, 1.0), (0, .95), (-.5, 1.0), (-.5, .70), (-.42, .40), (-.24, .16)],
            'arch': [(-.5, 0), (.5, 0), (.5, .68), (.44, .82), (.27, .95), (0, 1), (-.27, .95), (-.44, .82), (-.5, .68)], 'kite': [(0, 0), (.36, .45), (.5, .76), (.3, .95), (0, 1), (-.3, .95), (-.5, .76), (-.36, .45)],
            'trestle': [(-.5, 0), (-.34, 0), (-.26, .1), (.26, .1), (.34, 0), (.5, 0), (.5, .08), (.16, .3), (.13, .62), (.46, .88), (.46, 1), (-.46, 1), (-.46, .88), (-.13, .62), (-.16, .3), (-.5, .08)],
            'slab_end': [(-.5, 0), (-.3, 0), (0, .16), (.3, 0), (.5, 0), (.4, .5), (.46, 1), (-.46, 1), (-.4, .5)], 'clipped': [(-.5, 0), (.5, 0), (.5, .84), (.36, 1), (-.36, 1), (-.5, .84)]}


def _ears(P):
    """triangles of any simple polygon, counter-clockwise: [(i, j, k)]"""
    I = list(range(len(P))); out = []; turn = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    while len(I) > 3:
        best = None
        for n in range(len(I)):
            i, j, k = I[n - 1], I[n], I[(n + 1) % len(I)]; a, b, c = P[i], P[j], P[k]; area = turn(a, b, c)
            if area <= 1e-12 or any(turn(a, b, P[o]) >= -1e-12 and turn(b, c, P[o]) >= -1e-12 and turn(c, a, P[o]) >= -1e-12 for o in I if o not in (i, j, k)): continue
            q = area / max(1e-9, math.dist(a, b) ** 2 + math.dist(b, c) ** 2 + math.dist(c, a) ** 2)                 # the fattest ear first: no slivers across the board
            if best is None or q > best[0]: best = (q, n, (i, j, k))
        if best is None: del I[min(range(len(I)), key=lambda n: abs(turn(P[I[n - 1]], P[I[n]], P[I[(n + 1) % len(I)]])))]; continue                                    # only straight corners left
        out.append(best[2]); del I[best[1]]
    return out + [tuple(I)]


def _inward(P, e):
    """the outline moved in by e, its corners mitred"""
    out = []
    for i, p in enumerate(P):
        a, b = P[i - 1], P[(i + 1) % len(P)]; u, v = _norm((p[0] - a[0], p[1] - a[1], 0.0)), _norm((b[0] - p[0], b[1] - p[1], 0.0)); n1, n2 = (-u[1], u[0]), (-v[1], v[0]); q = max(0.35, 1 + n1[0] * n2[0] + n1[1] * n2[1]); out.append((p[0] + e * (n1[0] + n2[0]) / q, p[1] + e * (n1[1] + n2[1]) / q))
    return out


@shape('plate', 'a board cut to an outline: a sign, table top, trestle end, chair back, shield, tombstone, hinge, key, splinter. Upright with its face to +Z on its lower edge, or lying on its back', {
    'outline': (tuple(OUTLINES) + ('round', 'jagged', 'points'), 'rect', 'a named one, fitted to size_m, or your own points'), 'points': ('list', None, '[[x, y], ...] in metres, counter-clockwise from the front (with outline "points")'), 'size_m': ('vec2', [0.6, 0.4], 'width, height'), 'thick_m': ('num', 0.04, ''),
    'bevel_m': ('num', 0, 'a chamfer round the front face'), 'bow_m': ('num', 0, 'the middle of the face stands out by this: a shield (outlines without deep notches)'), 'uneven_m': ('num', 0, 'each corner off by up to this: hand-cut'), 'sides': ('int', 12, 'round, jagged'), 'soft': ('bool', False, 'worn edges: shaded round over the chamfer'),
    'lie': ('bool', False, 'flat on its back, its face up, its pivot the middle of the underside'), 'grain': (('x', 'y'), 'x', 'boards run across, or up'), 'edge': ('material', None, 'the rim (default: the same)'), 'back': ('material', None, 'the other face (default: the same)'), 'boss_m': ('num', 0, 'a round knob in the middle of the face, this wide'), 'seats': ('int', 0, 'lying: a plank for this many to sit on: "seat" sockets side by side'),
    'fit': ('bool', False, 'the picture once over the whole face: a painted sign, an emblem on a shield'), 'face': ('material', None, 'of the front face (default: the same)')},
    role='panel', sockets=lambda k: ['seat'] if k.get('seats') else [], faults=_all(_over('size_m', 'thick_m'), _between('sides', 5, 24), lambda k: _points('points', (2,), 3)(k) if k['outline'] == 'points' else [], _unless(lambda k: 0 <= k['bevel_m'] < min(k['thick_m'], min(k['size_m']) / 4 if k['outline'] != 'points' else 9), 'bevel_m: under the thickness and a quarter of the size')))
def _plate(k, R, job):
    W, H = k['size_m']; T, B, o, n, u, hub = k['thick_m'], k['bevel_m'], k['outline'], k['sides'], k['uneven_m'], k['bow_m']; skin = job.skin(); rim, rear = job.skin('edge') or skin, job.skin('back') or skin; d = _Draw(R, 62 if k['soft'] else 32)
    if o == 'points': P = [tuple(map(float, p)) for p in k['points']]
    else: P = [(x * W, y * H) for x, y in OUTLINES.get(o) or [(0.5 * r * math.cos(a * TAU / n), 0.5 + 0.5 * r * math.sin(a * TAU / n)) for a in range(n) for r in (R(0.62, 1.0) if o == 'jagged' else 1.0,)]]
    if sum(P[i - 1][0] * p[1] - p[0] * P[i - 1][1] for i, p in enumerate(P)) < 0: P = P[::-1]
    if u: P = [(x + R(-u, u), y + (R(-u, u) if y > 1e-6 or k['lie'] else 0)) for x, y in P]
    mid = (min(p[1] for p in P) + max(p[1] for p in P)) / 2; put = (lambda x, y, z: (x, z + T / 2, mid - y)) if k['lie'] else (lambda x, y, z: (x, y, z)); al = _sub(put(1, 0, 0) if k['grain'] == 'x' else put(0, 1, 0), put(0, 0, 0)); m = len(P)
    Q = _inward(P, B) if B else P; f, b, e = [put(x, y, T / 2) for x, y in Q], [put(x, y, -T / 2) for x, y in P], [put(x, y, T / 2 - B) for x, y in P]; c = (sum(p[0] for p in Q) / m, sum(p[1] for p in Q) / m)
    def face(pts, tris, sk):
        uv = d.flat(pts, sk, al if sk.grain else None)
        for t in tris: d.tri([pts[i] for i in t], [uv[i] for i in t], sk)
    front = job.skin('face') or skin; plain = face
    if k['fit']:
        lo, hi = [min(p[i] for p in Q) for i in (0, 1)], [max(p[i] for p in Q) for i in (0, 1)]; un = (lambda p: (p[0], mid - p[2])) if k['lie'] else (lambda p: (p[0], p[1]))
        def face(pts, tris, sk):
            if sk is not front: return plain(pts, tris, sk)
            uv = [sk.fit((x - lo[0]) / (hi[0] - lo[0]), 1 - (y - lo[1]) / (hi[1] - lo[1])) for x, y in map(un, pts)]
            for t in tris: d.tri([pts[i] for i in t], [uv[i] for i in t], sk)
    if hub: d.edge = math.cos(math.radians(42)); inner = [put(c[0] + (x - c[0]) * .5, c[1] + (y - c[1]) * .5, T / 2 + hub * .75) for x, y in Q]; face(f + inner + [put(*c, T / 2 + hub)], [t for i in range(m) for j in ((i + 1) % m,) for t in ((i, j, m + j), (i, m + j, m + i), (m + i, m + j, 2 * m))], front)
    else: face(f, _ears(Q), front)
    plain(b, [t[::-1] for t in _ears(P)], rear)
    if B: d.ring(e, f, rim)
    d.ring(b, e, rim)
    if k['boss_m']:
        r = k['boss_m'] / 2; z = T / 2 + hub * 0.9; g = [[put(c[0] + r * q * math.cos(a * TAU / 7), c[1] + r * q * math.sin(a * TAU / 7), z + h) for a in range(7)] for q, h in ((1, -0.004), (.72, r * .5), (0, r * .75))]; s = r * .8
        for i in (0, 1): d.loft(g[i], g[i + 1], rim, lambda row, j, q: rim.along((j + q) * s, min(rim.height, (i + row) * s * .5)))
    for i in range(k['seats']): b = W / k['seats']; job.socket('seat', put((i + .5) * b - W / 2, mid, T / 2), width_m=round(b, 3), depth_m=round(H, 3))
    job.solid(thick_m=T, data={'outline': [list(p) for p in P]}); return d.mesh()


@shape('crate', 'a box of boards held by battens that stand out: its pivot the middle of its foot', {
    'size_m': ('vec3', [0.8, 0.8, 0.8], ''), 'batten_m': ('num', 0.09, 'how wide the battens are; 0: a plain box'), 'proud_m': ('num', 0.02, 'how far they stand out'), 'batten': ('material', None, '(default: the same)'), 'posts': ('bool', False, 'upright battens at the corners as well'), 'brace': ('bool', False, 'a slanting one on each side'), 'bottom': ('bool', True, 'closed below')},
    role='body', faults=_all(_over('size_m'), _unless(lambda k: 0 <= k['batten_m'] < k['size_m'][1] / 3, 'batten_m: under a third of the height')))
def _crate(k, R, job):
    W, H, D = k['size_m']; b = k['batten_m']; p = k['proud_m'] if b else 0.0; skin = job.skin(); bat = job.skin('batten') or skin; d = _Draw(R, 40); X, Z = W / 2 - p, D / 2 - p; d.box((-X, 0, -Z), (X, H - p * 0.5, Z), skin, '' if k['bottom'] else 'y')
    ring = lambda e, y: [(-X - e, y, Z + e), (X + e, y, Z + e), (X + e, y, -Z - e), (-X - e, y, -Z - e)]
    if b:
        d.ring(ring(p, 0), ring(p, b), bat); d.ring(ring(p, b), ring(0, b), bat); d.ring(ring(0, H - b), ring(p, H - b), bat); d.ring(ring(p, H - b), ring(p, H), bat); d.ring(ring(p, H), ring(-p, H - p * .5), bat)
        if k['bottom']: d.ring(ring(0, 0), ring(p, 0), bat)
        for a in range(4) if k['posts'] or k['brace'] else ():
            w, z = (W, D / 2) if a % 2 == 0 else (D, W / 2); c, s = ((1, 0), (0, 1), (-1, 0), (0, -1))[a]; put = lambda q: (q[0] * c + (z + q[2]) * s, q[1], (z + q[2]) * c - q[0] * s); m = w / 2 - (b if k['posts'] else p)
            for x in (-w / 2, w / 2 - b) if k['posts'] else (): d.box((x, b, -p), (x + b, H - b, -.001), bat, 'yYz', put)
            if k['brace']:
                q = [(-m, b), (-m + b * 1.3, b), (m, H - b), (m - b * 1.3, H - b)]; f, g = ([put((*v, e)) for v in q] for e in (-p * .4, -p)); d.poly(f, bat, along=_sub(f[3], f[0]))
                for i in (1, 3): j = (i + 1) % 4; d.poly([g[i], g[j], f[j], f[i]], bat, along=_sub(f[j], f[i]))
    job.solid(thick_m=0.03); job.mark('collide.box', (0, H / 2, 0), size=(W, H, D)); return d.mesh()


_IRON = {'straps': ('nums', None, 'iron bands, where along the width, 0 to 1: [0.2, 0.8]'), 'iron': ('material', None, 'of the straps (default: the same)'), 'strap_m': ('num', 0.06, 'how wide'), 'proud_m': ('num', 0.008, 'how far they stand out')}
_straps = _unless(lambda k: k['straps'] is None or all(0 < x < 1 for x in k['straps']), 'straps: shares of the width, over 0 and under 1')


@shape('open_box', 'a box one can look into: a chest\'s body, a trough, a drawer, a coffin. Its pivot the middle of its foot', dict({
    'size_m': ('vec3', [1.0, 0.45, 0.6], ''), 'wall_m': ('num', 0.05, ''), 'floor_m': ('num', None, 'the floor over the ground (default: a wall\'s thickness)'), 'flare': ('num', 1, 'the top\'s size, share of the foot\'s: 1.2 a trough'), 'inside': ('material', None, 'the inner faces (default: the same)'),
    'fill': ('material', None, 'what is in it: a flat cap'), 'fill_at': ('num', 0.7, 'how full, 0 to 1'), 'plinth_m': ('num', 0, 'a foot moulding this high that stands out'), 'bottom': ('bool', True, 'closed below')}, **_IRON),
    role='body', faults=_all(_over('size_m', 'wall_m', 'flare'), _straps, _unless(lambda k: k['wall_m'] < min(k['size_m'][0], k['size_m'][2]) / 3, 'wall_m: under a third of the smaller side')))
def _open_box(k, R, job):
    W, H, D = k['size_m']; t, p, e, h = k['wall_m'], k['plinth_m'], k['proud_m'], k['strap_m'] / 2; y0 = k['floor_m'] if k['floor_m'] is not None else t; skin = job.skin(); ins, iron = job.skin('inside') or skin, job.skin('iron') or skin; d = _Draw(R, 40); g = lambda y: 1 + (k['flare'] - 1) * y / H
    ring = lambda y, e: [(x * (W / 2 * g(y) - e), y, z * (D / 2 * g(y) - e)) for x, z in ((-1, 1), (1, 1), (1, -1), (-1, -1))]; low = -0.02 if p else 0.0
    d.ring(ring(p, 0.0), ring(H, 0.0), skin); d.ring(ring(H, 0.0), ring(H, t), skin); d.ring(ring(H, t), ring(y0, t), ins); d.poly(ring(y0, t), ins, along=X_AXIS)
    if p: d.ring(ring(0, low), ring(p * .7, low), skin); d.ring(ring(p * .7, low), ring(p, 0.0), skin)
    if k['bottom']: d.poly(ring(0, low)[::-1], skin, along=X_AXIS)
    if k['fill']: d.poly(ring(y0 + (H - y0) * k['fill_at'], t), job.skin('fill'))
    for x in k['straps'] or ():
        for s in (1, -1):
            at = lambda q, y, o: ((x - .5) * W * g(y) + q, y, s * (D / 2 * g(y) + o)); a, b, T = -h * s, h * s, H + .003; d.poly([at(a, p, e), at(b, p, e), at(b, T, e), at(a, T, e)], iron, along=UP); d.poly([at(a, T, e), at(b, T, e), at(b, T, 0), at(a, T, 0)], iron, along=X_AXIS); d.poly([at(a, T, 0), at(b, T, 0), at(b, T, -t * .6), at(a, T, -t * .6)], iron, along=X_AXIS)
            d.poly([at(a, p, 0), at(a, p, e), at(a, T, e), at(a, T, 0)], iron, along=UP); d.poly([at(b, p, e), at(b, p, 0), at(b, T, 0), at(b, T, e)], iron, along=UP)
    job.solid(thick_m=t, data={'inside_m': [W - 2 * t, H - y0, D - 2 * t], 'floor_m': y0}); job.mark('collide.box', (0, H / 2, 0), size=(W * max(1, k['flare']), H, D * max(1, k['flare']))); return d.mesh()


def _lid_line(form, rise, depth, facets):
    """a lid's section, from the front's foot over the top to the back's: [(z, y)]"""
    z = depth / 2
    if form == 'flat': return [(z, 0), (z, rise), (-z, rise), (-z, 0)]
    if form == 'gable': return [(z, 0), (z, rise * .3), (z * .4, rise), (-z * .4, rise), (-z, rise * .3), (-z, 0)]
    s = rise * .28; return [(z, 0)] + [(z * math.cos(math.pi * i / facets), s + (rise - s) * math.sin(math.pi * i / facets)) for i in range(facets + 1)] + [(-z, 0)]


@shape('chest_lid', 'a lid for an open_box, hollow below: flat, vaulted or gabled. Its pivot the middle of its lower rim; put it on a node that turns about its back edge', dict({
    'form': (('vault', 'flat', 'gable'), 'vault', ''), 'size_m': ('vec3', [1.04, 0.2, 0.64], 'width, height, depth'), 'facets': ('int', 4, 'of a vault'), 'wall_m': ('num', 0.05, ''), 'inside': ('material', None, '(default: the same)'), 'ends': ('material', None, 'the two ends (default: the same)'), 'lock': ('material', None, 'a hasp that hangs over the front')}, **_IRON),
    role='top', faults=_all(_over('size_m', 'wall_m'), _between('facets', 2, 8), _straps))
def _chest_lid(k, R, job):
    W, H, D = k['size_m']; t, e, h = k['wall_m'], k['proud_m'], k['strap_m'] / 2; skin = job.skin(); ins, iron, side = job.skin('inside') or skin, job.skin('iron') or skin, job.skin('ends') or skin; P = _lid_line(k['form'], H, D, k['facets']); d = _Draw(R, 40); x = W / 2
    for (z0, y0), (z1, y1) in zip(P, P[1:]): d.poly([(-x, y0, z0), (x, y0, z0), (x, y1, z1), (-x, y1, z1)], skin, along=X_AXIS)
    d.poly([(-x, y, z) for z, y in P], side, along=Z_AXIS); d.poly([(x, y, z) for z, y in P[::-1]], side, along=Z_AXIS)
    ring = lambda q, y, s=1.0: [(-x + q, y, (D / 2 - q) * s), (x - q, y, (D / 2 - q) * s), (x - q, y, (q - D / 2) * s), (q - x, y, (q - D / 2) * s)]; b, c = ring(t, 0), ring(t, max(t * .6, H - t), 1.0 if k['form'] == 'flat' else 0.62)                                      # the hollow narrows under a vault
    d.ring(ring(0, 0)[::-1], b[::-1], skin); d.ring(b[::-1], c[::-1], ins); d.poly(c[::-1], ins, along=X_AXIS)
    O = [(z + math.copysign(e, z) * (1 if y < H * .5 else .7) * (abs(z) > 1e-6), y + e * (y > 0)) for z, y in P]
    for u in k['straps'] or ():
        l, r = (u - .5) * W - h, (u - .5) * W + h
        for (z0, y0), (z1, y1), (w0, v0), (w1, v1) in zip(O, O[1:], P, P[1:]):
            go = (0.0, y1 - y0, z1 - z0); d.poly([(l, y0, z0), (r, y0, z0), (r, y1, z1), (l, y1, z1)], iron, along=go); d.poly([(r, y0, z0), (r, v0, w0), (r, v1, w1), (r, y1, z1)], iron, along=go); d.poly([(l, v0, w0), (l, y0, z0), (l, y1, z1), (l, v1, w1)], iron, along=go)
    if k['lock']: d.box((-0.045, -0.10, D / 2), (0.045, 0.05, D / 2 + 0.018), job.skin('lock'))
    job.solid(thick_m=t); return d.mesh()


def _cells(k):
    """a cabinet's front: [(row, column, kind, x0, x1, y0, y1, node or None)]"""
    W, H, _ = k['size_m']; b = k['board_m']; rows = k['rows'] or [{'kind': 'panel'}]; free = H - b * (len(rows) + 1); whole = float(sum(r.get('h', 1) for r in rows)); y = H - b; out = []
    for i, r in enumerate(rows):
        n = int(r.get('cols', 1)); h = free * r.get('h', 1) / whole; w = (W - b * (n + 1)) / n; N = r.get('nodes') or []
        for c in range(n): x = -W / 2 + b + c * (w + b); out.append((i, c, r.get('kind', 'panel'), x, x + w, y - h, y, N[c] if c < len(N) else None))
        y -= h + b
    return out


def _box_faults(k):
    if k['rows'] is not None and not (k['rows'] and all(isinstance(r, dict) and not set(r) - {'kind', 'h', 'cols', 'nodes'} and r.get('kind', 'panel') in ('panel', 'open', 'drawer', 'door') and isinstance(r.get('cols', 1), int) and 1 <= r.get('cols', 1) <= 8 and _isnum(r.get('h', 1)) and r.get('h', 1) > 0 and isinstance(r.get('nodes') or [], list) for r in k['rows'])):
        return ['rows: [{"kind": panel, open, drawer or door, "h": share of the height, "cols": 1 to 8, "nodes": [a node for each]}, ...] from the top']
    return ['size_m: the boards leave no room'] if any(c[4] - c[3] < 0.04 or c[6] - c[5] < 0.03 for c in _cells(k)) else []


def panel_nodes(piece, slide=0.75, swing=105):
    """the "nodes" a panel_box piece needs for its drawers and doors: {name: node}, in the base's space (for a piece that is not turned)"""
    k = scenery._fill(dict(scenery.ANY, **scenery.SHAPES['panel_box'][1]), piece); x, y, z = k['at']; D = k['size_m'][2]; out = {}; r3 = lambda *p: [round(v, 4) for v in p]
    for _, c, kind, x0, x1, y0, y1, n in _cells(k):
        if n and kind == 'drawer': out[n] = {'move': 'slide', 'pivot': r3(x + (x0 + x1) / 2, y + (y0 + y1) / 2, z + D / 2), 'axis': [0, 0, 1], 'range': [0, round(slide * (D - k['board_m']), 3)], 'motion': {'open_s': 0.5}}
        elif n and kind == 'door': left = c % 2 == 0; out[n] = {'move': 'turn', 'pivot': r3(x + (x0 if left else x1), y + y0, z + D / 2), 'axis': [0, 1, 0], 'range': [-swing, 0] if left else [0, swing], 'motion': {'open_s': 0.6}}
    return out


@shape('panel_box', 'a cabinet, chest of drawers, sideboard or bedside box: a carcass whose front is rows of panels, open shelves, drawers and doors. Its pivot the middle of its foot, its front to +Z', {
    'size_m': ('vec3', [1.2, 0.6, 0.42], ''), 'board_m': ('num', 0.03, 'the carcass boards, seen from the front'), 'rows': ('list', None, 'from the top: [{"kind": "drawer", "h": 1, "cols": 3, "nodes": ["d1", "d2", "d3"]}, ...]. A drawer or door with a node opens and has an inside; without one it is only its face. panel_nodes() in obj_shapes.py writes the nodes'),
    'face': (('flat', 'framed'), 'flat', 'framed: each front a frame round a sunk panel, about 16 triangles more'), 'proud_m': ('num', 0.012, 'fronts stand out by this'), 'front': ('material', None, 'of the fronts (default: the same)'), 'inside': ('material', None, '(default: the same)'),
    'pull': (('none', 'knob', 'bar'), 'knob', ''), 'metal': ('material', None, 'of the pulls (default: the same)'), 'back': ('bool', True, 'closed behind'), 'bottom': ('bool', True, 'closed below')}, role='body', faults=_all(_over('size_m', 'board_m', 'proud_m'), _box_faults))
def _panel_box(k, R, job):
    W, H, D = k['size_m']; b, z, x, C = k['board_m'], D / 2, W / 2, _cells(k); skin = job.skin(); front, ins, metal = job.skin('front') or skin, job.skin('inside') or skin, job.skin('metal') or skin; d = _Draw(R, 40)
    R4 = lambda x0, x1, y0, y1, z: [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]; d.box((-x, 0, -z), (x, H, z), skin, 'xXZ' + ('' if k['back'] else 'z') + ('' if k['bottom'] else 'y')); rows = {}; last = H
    for c in C: rows.setdefault(c[0], []).append(c)
    above, ys = [-x, x], [H]; line = lambda V, y: [(v, y, z) for v in V]
    for i in sorted(rows):
        y0, y1 = rows[i][0][5:7]; xs = [-x] + [v for c in rows[i] for v in c[3:5]] + [x]; d.strip(line(xs, y1), line(above, last), skin, X_AXIS); above, last = xs, y0; ys += [y1, y0]
        for a in range(0, len(xs), 2): d.poly(R4(xs[a], xs[a + 1], y0, y1, z), skin, along=UP)
    d.strip(line([-x, x], 0), line(above, last), skin, X_AXIS); ys = [0] + ys[::-1]
    d.strip([(-x, y, z) for y in ys], [(-x, 0, -z), (-x, H, -z)], skin, UP); d.strip([(x, 0, -z), (x, H, -z)], [(x, y, z) for y in ys], skin, UP)
    for _, col, kind, x0, x1, y0, y1, node in C:
        al = X_AXIS if x1 - x0 > y1 - y0 else UP; f = z + k['proud_m']; thick = 0.02
        if kind == 'panel': d.ring(R4(x0, x1, y0, y1, z), R4(x0, x1, y0, y1, z - .016), skin); d.poly(R4(x0, x1, y0, y1, z - .016), front, along=al); continue
        if kind == 'open' or node: d.ring(R4(x0, x1, y0, y1, z), R4(x0, x1, y0, y1, b - z), ins); d.poly(R4(x0, x1, y0, y1, b - z), ins, along=al)
        if kind == 'open': continue
        d.node = node; g = 0.004 if node else 0.0; x0, x1, y0, y1 = x0 + g, x1 - g, y0 + g, y1 - g; d.ring(R4(x0, x1, y0, y1, f - thick if node else z), R4(x0, x1, y0, y1, f), front); e = min(0.05, 0.22 * min(x1 - x0, y1 - y0)); s = e + 0.010
        if k['face'] == 'framed' and e > 0.02: A, B, Q = R4(x0, x1, y0, y1, f), R4(x0 + e, x1 - e, y0 + e, y1 - e, f), R4(x0 + s, x1 - s, y0 + s, y1 - s, f - .010); d.ring(A, B, front); d.ring(B, Q, front); d.poly(Q, front, along=al)
        else: d.poly(R4(x0, x1, y0, y1, f), front, along=al)
        if node: d.poly(R4(x0, x1, y0, y1, f - thick)[::-1], front, along=al)
        if node and kind == 'drawer':
            t, zb, zi, h = 0.012, b - z + 0.02, f - thick, y0 + (y1 - y0) * .72; d.box((x0 + t, y0 + t, zb), (x1 - t, y0 + 2 * t, zi), ins, 'Z')
            for lo, hi, no in (((x0 + t, y0 + 2 * t, zb), (x0 + 2 * t, h, zi), 'yZ'), ((x1 - 2 * t, y0 + 2 * t, zb), (x1 - t, h, zi), 'yZ'), ((x0 + 2 * t, y0 + 2 * t, zb), (x1 - 2 * t, h, zb + t), 'yxX')): d.box(lo, hi, ins, no)
        if k['pull'] != 'none':
            m, y = (x0 + x1) / 2 if kind == 'drawer' else x1 - 0.045 if col % 2 == 0 else x0 + 0.045, (y0 + y1) / 2
            if k['pull'] == 'bar': q = (min(0.09, 0.3 * (x1 - x0)), 0.007) if kind == 'drawer' else (0.007, 0.07); d.box((m - q[0], y - q[1], f - (.011 if k['face'] == 'framed' else 0)), (m + q[0], y + q[1], f + 0.022), metal, 'z')
            else: a, c = ([(m + r * math.cos(t * TAU / 6), y + r * math.sin(t * TAU / 6), f + e) for t in range(6)] for r, e in ((.009, -.011 if k['face'] == 'framed' else 0), (.017, .022))); d.loft(a, c, metal, lambda i, j, e: metal.along((j + e) * .017, i * .022)); d.poly(c, metal)
        d.node = None
    job.solid(thick_m=b, data={'top_m': H}); job.mark('collide.box', (0, H / 2, 0), size=(W, H, D)); return d.mesh()


# ------------------------------------------------------------------ round things
@shape('disc', 'a flat round board: a table top, a lid, a plinth, a coin. Its pivot the middle of the underside', {
    'radius_m': ('num', 0.3, ''), 'thick_m': ('num', 0.03, ''), 'sides': ('int', 10, '6 for a coin, 10 to 14 for a table'), 'edge': ('material', None, 'the rim (default: the same)'), 'bottom': ('bool', True, 'closed below')},
    role='top', faults=lambda k: [] if k['radius_m'] > 0 and (k['thick_m'] or 0) > 0 and 3 <= k['sides'] <= 32 else ['radius_m and thick_m over 0, 3 to 32 sides'])
def _disc(k, R, job):
    n, r, t = k['sides'], k['radius_m'], k['thick_m']; m = scenery.Mesh(); skin = job.skin(); edge = job.skin('edge') or skin; at = lambda a, y: (r * math.cos(a * math.tau / n), y, -r * math.sin(a * math.tau / n)); w = 2 * r * math.sin(math.pi / n); b0 = edge.slice(R, t)
    m.face([at(a, t) for a in range(n)], skin)
    if k['bottom']: m.face([at(-a, 0.0) for a in range(n)], skin)
    for a in range(n): m.face([at(a, 0.0), at(a + 1, 0.0), at(a + 1, t), at(a, t)], edge, [edge.along(x, b0 + y) for x, y in ((a * w, 0), (a * w + w, 0), (a * w + w, t), (a * w, t))])
    job.solid(thick_m=t); return m


@shape('stave_round', 'staves held by hoops: a barrel, keg, tub or bucket. The staves\' ends stand over the heads, the hoops stand out', {
    'height_m': ('num', 0.95, ''), 'radius_m': ('num', 0.36, 'at the belly, or at the rim of a tub'), 'foot': ('num', 0.8, 'the foot\'s radius, share'), 'top': ('num', None, 'the top\'s, share (default: the foot\'s)'), 'belly': ('num', 0.5, 'where it is widest, share of the height: 0.5 a barrel, 1 a bucket or tub'),
    'sides': ('int', None, '8 to 10; 12 for a wide tub (default: 10, with more than two hoops 9)'), 'hoops': ('nums', [0.2, 0.8], 'where, shares of the height'), 'hoop_m': ('num', 0.055, 'how high'), 'proud_m': ('num', 0.009, 'how far they stand out'), 'hoop': ('material', None, '(default: the same)'),
    'open': ('bool', False, 'no upper head: one looks in'), 'wall_m': ('num', 0.03, ''), 'head': ('material', None, 'the boards of the heads (default: the same)'), 'fill': ('material', None, 'open: what is in it'), 'fill_at': ('num', 0.8, 'how full'), 'bottom': ('bool', True, 'closed below')},
    role='body', faults=_all(_over('height_m', 'radius_m', 'foot', 'hoop_m', 'wall_m'), _unless(lambda k: k['sides'] is None or 6 <= k['sides'] <= 20, 'sides: 6 to 20'), _between('belly', 0.3, 1), _unless(lambda k: all(0 <= h <= 1 for h in k['hoops']) and all(b - a > 1.05 * k['hoop_m'] / k['height_m'] for a, b in zip(sorted(k['hoops']), sorted(k['hoops'])[1:])), 'hoops: shares from 0 to 1, further apart than hoop_m')))
def _stave_round(k, R, job):
    many = len(k['hoops']) > 2; H, r, n, b, w, p, h = k['height_m'], k['radius_m'], k['sides'] or (9 if many else 10), k['belly'], k['wall_m'], k['proud_m'], k['hoop_m']; lo, hi = k['foot'], k['top'] if k['top'] is not None else k['foot']; skin = job.skin(); hoop, head = job.skin('hoop') or skin, job.skin('head') or skin; d = _Draw(R, _round(n))
    rad = lambda y: r * (lo + (1 - lo) * y / H if b >= 1 else 1 - (1 - lo) * (1 - y / H / b) ** 2 if y / H < b else 1 - (1 - hi) * ((y / H - b) / (1 - b)) ** 2); P, skins, lay = [(rad(0), 0.0)], {}, {}
    def step(y, out, band):
        if band: skins[len(P) - 1], lay[len(P) - 1] = hoop, 'round'
        P.append((rad(y) + out, y))
    cuts = [(a, a + h) for y in k['hoops'] for a in (max(0.004, min(H - h - 0.004, y * H - h / 2)),)]
    if b < 1 and len(cuts) < 4 and not any(a - .02 * H < b * H < c + .02 * H for a, c in cuts): cuts.append((b * H, None))
    for a, c in sorted(cuts, key=lambda x: x[0]):
        step(a, 0, False)
        if c is None: continue
        over = rad(c) < rad(a) - 1e-4                                                               # above the belly a hoop's upper edge stands out, below it the lower one: the other lies on the staves and needs no face
        if many: step(c, p * .6, True); continue                                                    # three hoops or more: each only leans out of the staves; a lip on every one costs a third of the barrel and is a hair wide
        if not over: step(a + .001, p, True)
        step(c, p if over or b >= 1 else 0, True)
        if over or b >= 1: step(c + .001, 0, True)
    step(H, 0, False); step(H, -w, False); y1 = H - min(0.035, .06 * H) if not k['open'] else w + (H - w) * k['fill_at'] if k['fill'] else w
    if k['open'] and b < 1 and y1 < b * H: step(b * H, -w, False)
    step(y1, -w, False); skins.update(top=job.skin('fill') if k['open'] and k['fill'] else head, foot=head); _revolve(d, P, n, skin, skins, lay, foot=k['bottom'])
    job.solid(thick_m=w); job.mark('collide.cylinder', (0, H / 2, 0), size=(2 * r, H, 2 * r)); return d.mesh(), scenery.Line([(0.0, 0.0, 0.0), (0.0, H, 0.0)], [r, rad(H)])


@shape('candle', 'a candle: wax with a run down one side, a wick, and a flame if it has a material for one. Marks "light" at the wick, where an effect goes', {
    'height_m': ('num', 0.12, 'of the wax'), 'radius_m': ('num', 0.018, 'drawn thicker than real, or it is lost'), 'sides': ('int', 6, ''), 'flame': ('material', None, 'two crossed leaves of it, for a picture without effects'), 'wick': ('material', None, '(default: the same)')}, role='body', faults=_all(_over('height_m', 'radius_m'), _between('sides', 4, 10)))
def _candle(k, R, job):
    H, r, n = k['height_m'], k['radius_m'], k['sides']; skin = job.skin(); d = _Draw(R, _round(n)); low = [R(.72, 1.0) for _ in range(n)]; _revolve(d, [(r * 1.12, 0), (r, H), (r * .5, H - r * .4)], n, skin, wob=lambda i, j: 1 + .10 * (low[j] < .80) if i == 0 else 1, foot=False); f = job.skin('flame')
    if f:
        h = min(.085, r * 4.2); y = H - r * .4; o = _Draw(R, 20)
        for a in (0, TAU / 4):
            c, s = math.cos(a) * h * .20, math.sin(a) * h * .20; q = [(0, y, 0), (c, y + h * .30, s), (0, y + h, 0), (-c, y + h * .30, -s)]; e = [f.fit(.5, 1), f.fit(.85, .7), f.fit(.5, 0), f.fit(.15, .7)]; o.poly(q, f, e); o.poly(q[::-1], f, e[::-1])
        m = d.mesh(); m.add(o.mesh())
    else: m = d.mesh()
    job.mark('light', (0, H + r * 1.6, 0)); return m


VESSELS = {'jar': [(.66, 0), (.92, .18), (1, .38), (.9, .66), (.55, .84), (.5, .9), (.66, 1)], 'urn': [(.42, 0), (.5, .07), (.86, .42), (1, .66), (.86, .84), (.5, .9), (.62, 1)], 'pot': [(.7, 0), (.96, .3), (1, .55), (.8, .88), (.9, 1)], 'bowl': [(.42, 0), (.46, .1), (.82, .5), (1, 1)],
           'cup': [(.72, 0), (.86, .3), (1, 1)], 'goblet': [(.7, 0), (.62, .04), (.16, .1), (.14, .46), (.6, .56), (.95, .74), (.88, 1)], 'shade': [(1, 0), (.72, 1)], 'drum': [(1, 0), (.94, 1)], 'dish': [(.62, 0), (.98, .45), (1, 1)]}


@shape('vessel', 'a turned thing one looks into: jar, urn, bowl, cup, a lamp\'s shade, a dished table top. Outside, rim and inside', {
    'form': (tuple(VESSELS) + ('profile',), 'jar', 'dish: a round board with a raised rim; shade, drum: open below too'), 'profile': ('list', None, '[[radius share, height share], ...] from the foot up, with form "profile"'), 'size_m': ('vec2', [0.5, 0.6], 'width, height'), 'sides': ('int', 8, '8; 10 to 14 over 0.8 m'), 'wall_m': ('num', 0.03, 'the rim\'s thickness'),
    'depth': ('num', 0.9, 'how far down one sees, share of the height'), 'inside': ('material', None, '(default: the same)'), 'fill': ('material', None, 'a flat cap at that depth: water, coals, grain'), 'rim': ('material', None, '(default: the same)'), 'lumps': ('num', 0, 'out of round by this share: hand-made'), 'light': ('bool', False, 'a lamp\'s shade, a brazier: marks "light" in its middle'), 'bottom': ('bool', True, 'closed below')},
    role='body', faults=_all(_over('size_m', 'wall_m'), _between('sides', 5, 24), _between('depth', 0.02, 1), lambda k: _points('profile', (2,))(k) if k['form'] == 'profile' else []))
def _vessel(k, R, job):
    W, H = k['size_m']; t, f, n = k['wall_m'], k['form'], k['sides']; P = [(r * W / 2, y * H) for r, y in (k['profile'] if f == 'profile' else VESSELS[f])]; skin = job.skin(); ins, rim = job.skin('inside') or skin, job.skin('rim') or skin; d = _Draw(R, _round(n)); through = f in ('shade', 'drum'); J = [1 + k['lumps'] * R(-1, 1) for _ in range(n)]
    y0 = 0.0 if through else max(H * (1 - k['depth']), min(t, .5 * H)); at = next(a[0] + (b[0] - a[0]) * (y0 - a[1]) / max(1e-9, b[1] - a[1]) for a, b in zip(P, P[1:]) if y0 <= b[1] + 1e-9); In = lambda r, y: (max(0.004, r - t), y); e = len(P) - 1
    Q = P + [In(P[-1][0], H)] + [In(r, y) for r, y in P[-2::-1] if y > y0 + 0.02 * H] + [In(at, y0)]; skins = {i: ins for i in range(e + 1, len(Q))}; skins.update({e: rim, 'top': job.skin('fill') or ins})
    if through: Q.append(Q[0]); skins[len(Q) - 2] = rim
    _revolve(d, Q, n, skin, skins, foot=k['bottom'] and not through, top=not through, wob=(lambda i, j: J[j]) if k['lumps'] else None); job.solid(thick_m=t, data={'inside_m': [2 * (P[-1][0] - t), y0]}); k['light'] and job.mark('light', (0, H * (.5 if through else .95), 0)); return d.mesh(), scenery.Line([(0.0, 0.0, 0.0), (0.0, H, 0.0)], [max(r for r, _ in P)] * 2)


BOTTLES = {'round': [(.5, 0), (.86, .08), (1, .28), (.84, .5), (.34, .62), (.28, .84), (.42, .86), (.42, .94)], 'cone': [(.94, 0), (1, .06), (.62, .4), (.26, .62), (.24, .84), (.36, .86), (.36, .94)], 'tall': [(.94, 0), (1, .04), (1, .56), (.42, .7), (.36, .88), (.46, .9), (.46, .97)], 'squat': [(.9, 0), (1, .1), (.98, .42), (.5, .6), (.44, .78), (.6, .8), (.6, .92)],
           'pear': [(.6, 0), (.96, .1), (1, .26), (.6, .52), (.3, .68), (.28, .86), (.42, .88), (.42, .95)], 'jug': [(.7, 0), (1, .22), (1, .44), (.5, .72), (.42, .84), (.56, .87), (.56, .95)]}


@shape('bottle', 'a bottle, flask, phial or jug, closed: glass above, its contents below, a cork', {
    'form': (tuple(BOTTLES), 'round', ''), 'size_m': ('vec2', [0.15, 0.23], 'width, height with the cork. In the hand 0.09 x 0.15; as loot it is drawn half as big again'), 'sides': ('int', 7, '6 to 8'), 'fill': ('num', 0.72, 'how full, share of the body under the neck'), 'liquid': ('material', None, 'what shows through (default: the glass itself)'),
    'cork': ('material', None, 'none: no cork'), 'facets': ('bool', False, 'cut glass: hard faces')}, role='body', faults=_all(_over('size_m'), _between('sides', 4, 14), _between('fill', 0, 1)))
def _bottle(k, R, job):
    W, H = k['size_m']; n = k['sides']; P = [(r * W / 2, y * H) for r, y in BOTTLES[k['form']]]; skin = job.skin(); liq, cork = job.skin('liquid'), job.skin('cork'); d = _Draw(R, 12 if k['facets'] else _round(n)); skins = {}
    if liq and k['fill'] > 0:
        neck = next(y for r, y in P if r < .3 * W and y > .3 * H); y = max(0.02 * H, k['fill'] * neck); i = next(i for i in range(len(P) - 1) if y <= P[i + 1][1]); (r0, y0), (r1, y1) = P[i], P[i + 1]
        if y - y0 > 0.01 * H:
            if y1 - y > 0.01 * H: P.insert(i + 1, (r0 + (r1 - r0) * (y - y0) / (y1 - y0), y))
            i += 1
        skins = {j: liq for j in range(i)}; skins['foot'] = liq
    _revolve(d, P, n, skin, skins)
    if cork: r, y = P[-1][0] * .72, P[-1][1]; _revolve(d, [(r, y - .002), (r * 1.12, H)], min(6, n), cork, foot=False)
    job.solid(thick_m=W * .3); return d.mesh(), scenery.Line([(0.0, 0.0, 0.0), (0.0, H, 0.0)], [W / 2, W / 6])


@shape('wheel', 'a cart wheel, a pulley, a gear\'s blank. It turns about X, its pivot the middle of its hub: put it at half its height, on a node that spins', {
    'radius_m': ('num', 0.45, ''), 'width_m': ('num', 0.07, 'of the rim'), 'rim_m': ('num', 0.08, 'how deep the rim is'), 'spokes': ('int', 8, '0: a solid disc of boards'), 'spoke_m': ('num', 0.045, ''), 'sides': ('int', 12, '10 for a solid one, 12 to 14 with spokes'), 'hub_m': ('vec2', [0.16, 0.2], 'its width across and its length'), 'tyre': ('material', None, 'iron round the rim (default: the same)'), 'hub': ('material', None, '(default: the same)')},
    role='body', faults=_all(_over('radius_m', 'width_m', 'rim_m', 'spoke_m', 'hub_m'), _between('sides', 6, 24), _between('spokes', 0, 16), _unless(lambda k: k['rim_m'] + k['hub_m'][0] / 2 < k['radius_m'], 'rim_m: rim and hub leave no room')))
def _wheel(k, R, job):
    r, w, n = k['radius_m'], k['width_m'] / 2, k['sides']; skin = job.skin(); tyre, hub = job.skin('tyre') or skin, job.skin('hub') or skin; d = _Draw(R, _round(n)); q = r - k['rim_m']; a, L = k['hub_m'][0] / 2, k['hub_m'][1] / 2; turn = math.pi / n
    if k['spokes']: _revolve(d, [(q, -w), (r, -w), (r, w), (q, w), (q, -w)], n, skin, {1: tyre}, dict.fromkeys(range(4), 'round'), turn, False, False)
    else: _revolve(d, [(r, -w), (r, w)], n, skin, {0: tyre}, {0: 'round'}, turn)
    for i in range(k['spokes']): t = i * TAU / k['spokes']; c, s = math.cos(t), math.sin(t); u, v = k['spoke_m'] / 2, min(w * .8, k['spoke_m'] * .4); d.box((a * .7, -v, -u), (q + .01, v, u), skin, 'xX', lambda p: (p[0] * c + p[2] * s, p[1], p[2] * c - p[0] * s))
    _revolve(d, [(a * .7, -L), (a, -L * .55), (a, L * .55), (a * .7, L)], 8, hub); d.moved(lambda p: (p[1], p[2], p[0]))                                             # Y becomes X: a turn of the axes, so the winding holds
    job.solid(thick_m=2 * w, data={'radius_m': r}); return d.mesh(), scenery.Line([(-L, 0.0, 0.0), (L, 0.0, 0.0)], [a, a])


@shape('statue_base', 'a plinth or pedestal: a foot, a moulding, a body and a cap, square or round. Gives a "stand" socket on its top', {
    'form': (('square', 'round'), 'square', ''), 'size_m': ('vec3', [0.9, 0.8, 0.9], 'at the foot, and its height'), 'sides': ('int', 8, 'round: 8, 10 over a metre'), 'steps': ('int', 1, 'steps at the foot: 0 to 3'), 'body': ('num', 0.74, 'the body\'s width, share of the foot\'s'), 'cap': ('bool', True, 'a slab on top that stands out'),
    'plaque': ('material', None, 'a raised panel in the front'), 'chips': ('num', 0, '0 to 1: corners knocked off'), 'bottom': ('bool', False, 'closed below')}, role='foot', faults=_all(_over('size_m'), _between('sides', 5, 20), _between('steps', 0, 3), _between('body', 0.3, 1), _between('chips', 0, 1)), sockets=lambda k: ['stand'])
def _statue_base(k, R, job):
    W, H, D = k['size_m']; sq = k['form'] == 'square'; n = 4 if sq else k['sides']; skin = job.skin(); d = _Draw(R, 34 if sq else _round(n)); b, s = k['body'], k['steps']; low = 0.12 * s * H; f = math.sqrt(2) if sq else 1.0; turn = math.pi / 4 if sq else math.pi / n; P = []
    for i in range(s): x = 1 - (1 - b - .06) * i / s; P += [(x, low * i / s), (x, low * (i + 1) / s - .02 * H), (x - .015, low * (i + 1) / s)]
    c = .10 * H if k['cap'] else 0; P += [(b + .06 if s else 1.0, low), (b, low + .08 * H), (b * .97, H - c * 1.7)] + ([(b + .07, H - c), (b + .07, H - .015 * H), (b + .055, H)] if c else []); G = []
    for x, y in P: G.append([(q[0], y, q[2] * D / W) for j in range(n) for q in (_pol(x * W / 2 * f * (1 - k['chips'] * .10 * max(0.0, R(-1.4, 1))), turn + j * TAU / n),)])
    for A, B in zip(G, G[1:]):
        for j in range(n): i = (j + 1) % n; d.poly([A[j], A[i], B[i], B[j]], skin)
    d.poly(G[-1], skin)
    if k['bottom']: d.poly(G[0][::-1], skin)
    if k['plaque'] and sq: x, y0, y1, z = b * W * .30, low + .2 * H, H - c * 1.7 - .1 * H, b * D / 2; plaque = job.skin('plaque'); q = [[(-x - e, y0 - e, v), (x + e, y0 - e, v), (x + e, y1 + e, v), (-x - e, y1 + e, v)] for e, v in ((.015, z - .012), (0, z + .012))]; d.ring(*q, plaque); d.poly(q[1], plaque)
    job.solid(thick_m=b * min(W, D), data={'top_m': H}); job.socket('stand', (0, H, 0), width_m=round(b * W, 3)); job.mark('collide.box', (0, H / 2, 0), size=(W, H, D)); return d.mesh()


@shape('robed_figure', 'a standing figure in a long robe, cut from one stone: hooded or bare-headed, its hands on a sword, a staff or a bowl, or folded. Its pivot between its feet, its face to +Z. Not a body for clips: a statue', {
    'height_m': ('num', 1.9, 'to the crown; larger than life reads as a monument'), 'holds': (('sword', 'staff', 'bowl', 'none'), 'sword', 'sword: point down before it'), 'head': (('hood', 'bare', 'crown', 'none'), 'hood', 'none: broken off at the neck'), 'sides': ('int', 14, 'of the robe: every second one a fold'),
    'fold': ('num', .15, 'how deep the folds are, share of the width'), 'arm': (('both', 'one'), 'both', 'one: the other has broken off'), 'metal': ('material', None, 'of what it holds (default: the same)')}, role='body', faults=_all(_over('height_m'), _between('sides', 8, 24), _between('fold', 0, .3)))
def _robed_figure(k, R, job):
    H = k['height_m'] / 1.9; n = k['sides']; skin = job.skin(); held = job.skin('metal') or skin; d = _Draw(R, 66); f = k['fold']
    #        height, half width, half depth, forward, how much of the folds
    rows = [(0, .31, .25, .0, 1.0), (.10, .285, .225, .0, 1.0), (.55, .225, .175, .0, .9), (.98, .185, .14, .0, .55), (1.13, .19, .145, .0, .25), (1.36, .235, .15, .0, .08), (1.49, .215, .125, -.005, 0), (1.56, .10, .085, .0, 0), (1.60, .072, .072, .005, 0)]
    off = [R(-.35, .35) for _ in range(n)]
    def ring(y, w, dp, z, q, m=n): return [((w * c * r) * H, (y + (.012 * q * (j % 2) if y == 0 else 0)) * H, (z - dp * s * r) * H) for j in range(m) for a in ((j + .5 + off[j % n] * .5 * q) * TAU / m,) for c, s in ((math.cos(a), math.sin(a)),) for r in (1 - f * q * 1.6 * (j % 2),)]
    G = [ring(*r) for r in rows]
    for p in G[0]: pass
    lay = lambda A, B, sk=skin: d.loft(A, B, sk, lambda i, j, e: (lambda p: sk.box(p, _norm((p[0], 0.0, p[2]), Z_AXIS)))((B if i else A)[(j + e) % len(A)]))
    G[0] = [(p[0], 0.0, p[2]) for p in G[0]]; d.poly(G[0][::-1], skin)
    for A, B in zip(G, G[1:]): lay(A, B)
    if k['head'] == 'none': d.poly(G[-1], skin)
    else:
        c = _Draw(R, 70); m = 8; rg = lambda y, w, b, z: [((w * math.cos((j + .5) * TAU / m)) * H, y * H, (z - b * math.sin((j + .5) * TAU / m)) * H) for j in range(m)]
        if k['head'] == 'hood': P = [(1.50, .125, .115, -.01), (1.60, .115, .125, .0), (1.74, .118, .135, .005), (1.85, .085, .105, -.02), (1.90, .02, .03, -.055)]
        else: P = [(1.58, .062, .068, .008), (1.64, .078, .092, .014), (1.74, .086, .102, .008), (1.84, .066, .080, -.004), (1.875, .022, .028, -.008)]
        Q = [rg(*p) for p in P]; low = d; d = c
        for A, B in zip(Q, Q[1:]): lay(A, B)
        d.poly(Q[-1], skin)
        if k['head'] == 'hood':                                            # the face lies back in the hood: a wedge of nose and brow in a dark hollow
            rim = [(-.074, 1.60, .125), (.074, 1.60, .125), (.092, 1.73, .150), (.055, 1.85, .150), (0, 1.885, .138), (-.055, 1.85, .150), (-.092, 1.73, .150)]; O, F, I = ([(x * a * H, (1.73 + (y - 1.73) * a) * H, (z if b is None else b) * H) for x, y, z in rim] for a, b in ((1.16, .045), (1, None), (.86, .055)))
            d.edge = math.cos(math.radians(34)); d.ring(O, F, skin); d.ring(F, I, skin); d.poly(I, skin); f3 = [(x * H, y * H, z * H) for x, y, z in ((-.045, 1.63, .056), (.045, 1.63, .056), (.05, 1.78, .056), (-.05, 1.78, .056), (0, 1.70, .108), (0, 1.625, .092))]; [d.poly([f3[a] for a in t], skin) for t in ((5, 1, 4), (0, 5, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4))]
        else:
            nose = [(x * H, y * H, z * H) for x, y, z in ((-.020, 1.655, .096), (.020, 1.655, .096), (.0, 1.745, .102), (.0, 1.668, .140))]; d.edge = math.cos(math.radians(30)); [d.poly([nose[a] for a in t], skin) for t in ((0, 1, 3), (1, 2, 3), (2, 0, 3))]
            if k['head'] == 'crown': A, B = ([(x * 1.16, y, z * 1.12) for x, _, z in Q[2] for y in (q * H,)] for q in (1.775, 1.845)); d.ring(A, B, held); [d.poly([B[i], B[(i + 1) % m], (lambda p: (p[0], p[1] + .07 * H, p[2]))(_mul(_add(B[i], B[(i + 1) % m]), .5))], held) for i in range(0, m)]; [d.poly([B[(i + 1) % m], B[i], (lambda p: (p[0], p[1] + .07 * H, p[2]))(_mul(_add(B[i], B[(i + 1) % m]), .5))], held) for i in range(0, m)]
        low.F += d.F; m_head = d; d = low
    hand = {'sword': (.035, 1.04, .235), 'staff': (.10, 1.10, .22), 'bowl': (.075, 1.10, .25), 'none': (.05, 1.08, .19)}[k['holds']]; sleeves = _Draw(R, 60)
    for s in (1, -1) if k['arm'] == 'both' else (1,):
        path = [((s * .185 * H, 1.44 * H, -.01 * H), .125 * H, .13 * H), ((s * .275 * H, 1.17 * H, .02 * H), .135 * H, .135 * H), ((s * (hand[0] + .06) * H, (hand[1] + .025) * H, (hand[2] - .06) * H), .15 * H, .17 * H)]
        _sweep(sleeves, path, _section('round', 7), skin, Z_AXIS, caps=('flat', 'flat')); _sweep(sleeves, [((s * (hand[0] + .075) * H, (hand[1] + .02) * H, (hand[2] - .05) * H), .06 * H, .06 * H), ((s * hand[0] * .6 * H, hand[1] * H, hand[2] * H), .075 * H, .08 * H)], SECTION['soft'][::2], skin, UP)
    if k['holds'] == 'sword': z = .235 * H; _sweep(sleeves, [((0.0, .02 * H, z), .02 * H, .012 * H), ((0.0, .16 * H, z), .075 * H, .026 * H), ((0.0, .93 * H, z), .085 * H, .030 * H)], [(1, 0), (0, 1), (-1, 0), (0, -1)], held, Z_AXIS); _sweep(sleeves, [((-.15 * H, .95 * H, z), .045 * H, .045 * H), ((.15 * H, .95 * H, z), .045 * H, .045 * H)], SECTION['square'], held); _sweep(sleeves, [((0.0, .97 * H, z), .038 * H, .038 * H), ((0.0, 1.17 * H, z), .038 * H, .038 * H)], _section('round', 5), held, Z_AXIS); _sweep(sleeves, [((0.0, 1.16 * H, z), .05 * H, .05 * H), ((0.0, 1.22 * H, z), .05 * H, .05 * H)], _section('round', 6), held, Z_AXIS)
    elif k['holds'] == 'staff': _sweep(sleeves, [((.10 * H, .0, .24 * H), .045 * H, .045 * H), ((.10 * H, 1.98 * H, .22 * H), .04 * H, .04 * H)], _section('round', 6), held, Z_AXIS); _sweep(sleeves, [((.10 * H, 1.96 * H, .22 * H), .04 * H, .04 * H), ((.10 * H, 2.05 * H, .22 * H), .12 * H, .12 * H), ((.10 * H, 2.17 * H, .22 * H), .01 * H, .01 * H)], _section('round', 6), held, Z_AXIS)
    elif k['holds'] == 'bowl': _sweep(sleeves, [((0.0, 1.08 * H, .26 * H), .10 * H, .10 * H), ((0.0, 1.13 * H, .26 * H), .26 * H, .26 * H), ((0.0, 1.17 * H, .26 * H), .30 * H, .30 * H)], _section('round', 8), held, Z_AXIS)
    m = d.mesh(); m.add(sleeves.mesh()); job.solid(thick_m=.3 * H); job.mark('collide.cylinder', (0, .95 * H, 0), size=(.6 * H, 1.9 * H, .6 * H)); return m


# ------------------------------------------------------------------ arms
@shape('blade', 'a blade from its pivot up +Y, its edges to left and right: sword, sabre, dagger, spear. A flat diamond with a ridge, 8 triangles a length', {
    'form': (('straight', 'leaf', 'taper', 'sabre', 'spear', 'broken'), 'straight', 'taper: narrows all the way; leaf: widest past the middle; sabre: curved, one edge; spear: short and broad; broken: ends in a slant'), 'length_m': ('num', 0.85, ''), 'width_m': ('num', 0.07, '7 to 8 cm: twice as wide as real, or it is lost from above'), 'thick_m': ('num', 0.024, 'at the ridge'),
    'curve_deg': ('num', 24, 'sabre'), 'segments': ('int', 4, 'sabre: lengths')}, role='body', faults=_all(_over('length_m', 'width_m', 'thick_m'), _between('segments', 2, 10)))
def _blade(k, R, job):
    L, w, t, f = k['length_m'], k['width_m'] / 2, k['thick_m'] / 2, k['form']; d = _Draw(R, 14); skin = job.skin()                                              # rows: height, the ridge's x, how wide to the left and to the right of it, half the thickness
    if f == 'sabre':
        n = k['segments']; bend = math.radians(k['curve_deg']); rows = [(L * s * (1 - bend * bend * s * s / 8), -L * bend / 2 * s * s, w * 1.45 * (1 - .15 * s), w * .45 * (1 - .15 * s), t * (1 - .3 * s)) for i in range(n) for s in (i / float(n),)]; tip = (L * (1 - bend * bend / 8), -L * bend / 2 - w * .3, 0.0, 0.0, 0.0)
        a = rows[-1]; rows += [tuple(x + (y - x) * .55 for x, y in zip(a, tip))[:2] + (a[2] * .8, a[3] * .9, a[4] * .85), tip]
    else: rows = [(L * s, 0.0, w * a, w * a, t * b) for s, a, b in {'straight': [(0, 1, 1), (.86, .82, .8), (1, 0, 0)], 'taper': [(0, 1, 1), (.6, .66, .7), (1, 0, 0)], 'leaf': [(0, .62, 1), (.3, .55, .9), (.64, 1, .8), (1, 0, 0)], 'spear': [(0, .2, 1.1), (.12, .3, 1.1), (.32, 1, .9), (1, 0, 0)], 'broken': [(0, 1, 1), (.7, .84, .8)]}[f]]
    G = [[(x + b, y, 0.0), (x, y, -h), (x - a, y, 0.0), (x, y, h)] for y, x, a, b, h in rows]; wide = max(a + b for _, _, a, b, _ in rows); s0 = R(0, skin.tile[0 if skin.grain == 'u' else 1]); b0 = max(0.0, (skin.height - wide) / 2) if skin.band else skin.slice(R, wide)
    if f == 'broken': G[-1] = [(x, y + (.10 * L if x > 0 else -.03 * L if x < 0 else R(0, .03) * L), z) for x, y, z in G[-1]]
    lay = lambda p, r: skin.along(s0 + p[1], b0 + max(0.0, min(wide, p[0] - r[1] + max(q[2] for q in rows))))
    for A, B, a, b in zip(G, G[1:], rows, rows[1:]): d.loft(A, B, skin, lambda i, j, e: lay((B if i else A)[(j + e) % 4], b if i else a))
    d.poly(G[0][::-1], skin)
    if f == 'broken': d.poly(G[-1], skin)
    job.solid(thick_m=2 * t, data={'length_m': L}); job.mark('blade_start', (0, 0, 0)); job.mark('tip', (rows[-1][1], rows[-1][0], 0)); return d.mesh(), scenery.Line([(r[1], r[0], 0.0) for r in rows], [max(.002, r[4]) for r in rows])


@shape('hilt', 'guard, grip and pommel for a blade: its pivot where the blade begins, the grip down -Y. Gives a "grip" mark where the hand closes', {
    'guard': (('bar', 'down', 'up', 'disc', 'none'), 'bar', 'down: its ends turn toward the hand'), 'guard_m': ('num', 0.22, 'its width: three blades'), 'grip_m': ('num', 0.17, 'length: 0.17 one hand, 0.3 two'), 'thick_m': ('num', 0.032, 'of the grip'), 'pommel': (('ball', 'disc', 'wedge', 'none'), 'ball', ''), 'grip': ('material', None, 'leather, wood, wire (default: the same)'), 'sides': ('int', 6, '')},
    role='body', faults=_all(_over('guard_m', 'grip_m', 'thick_m'), _between('sides', 4, 10)))
def _hilt(k, R, job):
    n = k['sides']; d = _Draw(R, _round(n)); skin = job.skin(); grip = job.skin('grip') or skin; g, L, t, form, end = k['guard_m'] / 2, k['grip_m'], k['thick_m'] / 2, k['guard'], k['pommel']; h = 0.0 if form == 'none' else max(.022, .1 * k['guard_m']); y = -h - L; r = t * 1.5
    if form == 'disc': _revolve(d, [(g * .8, -h), (g, -h * .5), (g * .8, 0)], max(8, n), skin)
    elif h: e = {'bar': 0, 'down': -.28, 'up': .28}[form] * g; _sweep(d, [((x * g, -h / 2 + e * abs(x), 0.0), h * (1.0 if x else 1.25), h * (1.15 if abs(x) == 1 else 1.0)) for x in ((-1, -.5, 0, .5, 1) if e else (-1, 0, 1))], SECTION['square'], skin)
    _revolve(d, [(t * .82, y), (t * 1.12, y + L * .45), (t * .9, .002 - h)], n, grip, foot=end == 'none', top=form == 'none')
    if end == 'ball': _revolve(d, [(r * .55, y - r * 1.7), (r, y - r), (r * .6, y + .004)], n, skin)
    elif end == 'disc': c = _Draw(R, _round(8)); _revolve(c, [(r * 1.25, -t * .7), (r * 1.25, t * .7)], 8, skin); d.F += c.moved(lambda p: (p[0], y - r * .9 - p[2], p[1])).F
    elif end == 'wedge': _sweep(d, [((0.0, y + .004, 0.0), t * 1.9, t * 1.7), ((0.0, y - r * 1.3, 0.0), t * 1.7, t * 2.9)], SECTION['square'], skin, X_AXIS)
    job.solid(thick_m=2 * t); job.mark('grip', (0, -h - L * .45, 0)); return d.mesh(), scenery.Line([(0.0, y, 0.0), (0.0, 0.0, 0.0)], [t, t])


@shape('weapon_head', 'the head of an axe, hammer, mace or pick, to go on a rod: its pivot on the middle of the shaft, the shaft along Y, its edge to +X', {
    'form': (('axe', 'double_axe', 'hammer', 'mace', 'pick'), 'axe', ''), 'size_m': ('vec2', [0.2, 0.24], 'reach from the shaft, and height along it (mace: width, height)'), 'thick_m': ('num', 0.045, 'at the shaft'), 'flanges': ('int', 6, 'mace')}, role='body', faults=_all(_over('size_m', 'thick_m'), _between('flanges', 3, 10)))
def _weapon_head(k, R, job):
    f = k['form']; W, H = k['size_m']; t = k['thick_m'] / 2; d = _Draw(R, 30); skin = job.skin()
    def bit(s):
        """from the eye out to the edge: a wedge, its lower corner drawn down (a beard). s = -1: the other side, turned half round"""
        A, B = ([(x, y1, z), (x, y0, z), (x, y0, -z), (x, y1, -z)] for x, y0, y1, z in ((t * .9, -H * .2, H * .2, t), (W * .42, -H * .2, H * .17, t * .62))); E = [(W * .92, H * .5, 0.0), (W, H * .14, 0.0), (W, -H * .2, 0.0), (W * .84, -H * .5, 0.0)]
        for q in ([A[1], B[1], B[0], A[0]], [A[3], B[3], B[2], A[2]], [A[0], B[0], B[3], A[3]], [A[2], B[2], B[1], A[1]], [B[0], E[0], B[3]], [B[2], E[3], B[1]], [B[1], E[3], E[2]], [B[1], E[2], E[1], B[0]], [B[0], E[1], E[0]], [B[2], E[2], E[3]], [B[3], E[1], E[2], B[2]], [B[3], E[0], E[1]]):
            d.poly([(x * s, y, z * s) for x, y, z in q], skin, along=UP if len(q) < 4 else X_AXIS)
    rod = lambda *P: _sweep(d, [((x * W, y * H, 0.0), z, h) for x, y, z, h in P], SECTION['square'], skin)
    if f in ('axe', 'double_axe'):
        d.box((-t * 1.15, -H * .22, -t * 1.1), (t * 1.15, H * .22, t * 1.1), skin); bit(1)
        if f == 'double_axe': bit(-1)
        else: d.box((-W * .32, -H * .12, -t * .7), (-t, H * .12, t * .7), skin, 'X')
    elif f == 'hammer': c = H * .36; rod(*[(x, 0, c * a, H * b) for x, a, b in ((-1, 1.5, .74), (-.82, 2, 1), (-.4, 1.8, .9), (.4, 1.8, .9), (.82, 2, 1), (1, 1.5, .74))])
    elif f == 'pick': rod((-1, -.28, t * .3, t * .4), (-.5, .05, t * 1.2, t * 1.5), (0, .16, t * 2.4, t * 2.6), (.5, .05, t * 1.2, t * 1.5), (1, -.28, t * .3, t * .4))
    else:
        r = W / 2; _revolve(d, [(r * .5, -H * .5), (r * .62, -H * .3), (r * .62, H * .3), (r * .34, H * .5)], 6, skin); P = [(r * .5, -H * .36), (r, -H * .02), (r * .92, H * .22), (r * .5, H * .4)]
        for i in range(k['flanges']):
            a = i * TAU / k['flanges']; c, s = math.cos(a), math.sin(a); F, B = ([(x * c + z * s, y, z * c - x * s) for j, (x, y) in enumerate(P) for z in (e * (1.8 if j in (0, 3) else .6),)] for e in (.008, -.008)); d.poly(F, skin, along=UP); d.poly(B[::-1], skin, along=UP)
            for j in range(3): d.poly([B[j], B[j + 1], F[j + 1], F[j]], skin, along=_sub(F[j + 1], F[j]))
    job.solid(thick_m=2 * t); return d.mesh()


# ------------------------------------------------------------------ small and odd
@shape('book', 'a book lying flat, its spine to -X, or open: its pivot the middle of its underside', {
    'size_m': ('vec3', [0.24, 0.07, 0.32], 'across the cover, thickness, along the spine'), 'open': ('bool', False, 'lies open: size_m is then one half\'s'), 'pages': ('material', None, 'paper (default: the same)'), 'cover_m': ('num', 0.009, 'the boards\' thickness')}, role='body', faults=_over('size_m', 'cover_m'))
def _book(k, R, job):
    W, T, D = k['size_m']; c = min(k['cover_m'], T / 4); skin = job.skin(); page = job.skin('pages') or skin; d = _Draw(R, 50); z = D / 2; o = min(.008, .05 * W); e = z - o
    if k['open']:
        P = [(.004, .62 * T), (.10 * W, .97 * T), (.34 * W, T), (.94 * W, .66 * T)]; d.box((-W, 0, -z), (W, c, z), skin)
        for s in (1, -1):
            put = lambda x, y, v: (s * x, y, s * v)                                                       # the left half is the right one, turned half round
            for (x0, y0), (x1, y1) in zip(P, P[1:]): d.poly([put(*q) for q in ((x0, y0, e), (x1, y1, e), (x1, y1, -e), (x0, y0, -e))], page, along=Z_AXIS)
            F = [(.004, c), (.94 * W, c)] + P[::-1]; x = .94 * W; d.poly([put(a, b, e) for a, b in F], page, along=X_AXIS); d.poly([put(a, b, -e) for a, b in F[::-1]], page, along=X_AXIS); d.poly([put(*q) for q in ((x, c, e), (x, c, -e), (x, .66 * T, -e), (x, .66 * T, e))], page, along=Z_AXIS)
    else:
        x0, x1 = -W / 2 + T * .22, W / 2; S = [(x0, T), (-W / 2 + T * .05, T * .76), (-W / 2, T * .5), (-W / 2 + T * .05, T * .24), (x0, 0)]; x = x1 - o
        for y0, y1 in ((0, c), (T - c, T)): d.box((x0, y0, -z), (x1, y1, z), skin, 'x')
        for (a, y0), (b, y1) in zip(S, S[1:]): d.poly([(a, y0, -z), (b, y1, -z), (b, y1, z), (a, y0, z)], skin, along=Z_AXIS)
        d.poly([(p, y, z) for p, y in S], skin, along=UP); d.poly([(p, y, -z) for p, y in S[::-1]], skin, along=UP)
        d.poly([(x, c, e), (x, c, -e), (x, T - c, -e), (x, T - c, e)], page, along=Z_AXIS); d.poly([(x0, c, e), (x, c, e), (x, T - c, e), (x0, T - c, e)], page, along=X_AXIS); d.poly([(x, c, -e), (x0, c, -e), (x0, T - c, -e), (x, T - c, -e)], page, along=X_AXIS)
    job.solid(thick_m=T); return d.mesh()


@shape('coin_heap', 'coins poured out: an uneven mound with separate coins on it and round its foot. Its pivot on the ground', {
    'radius_m': ('num', 0.3, ''), 'height_m': ('num', 0.14, 'about half the radius; 0: only the loose coins'), 'sides': ('int', 9, 'of the mound'), 'coins': ('int', 18, 'lying on it, 10 to 16 triangles each: the mound itself wants the motif coin_pile, the coins gold or brass'), 'loose': ('int', 4, 'and round about, on the ground, 16 each'), 'coin_m': ('num', 0.066, 'their width, two to three times real'), 'coin': ('material', None, 'of the separate ones (default: the same)')},
    role='body', faults=_all(_over('radius_m', 'coin_m'), _between('sides', 5, 16), _between('coins', 0, 60), _between('loose', 0, 40)))
def _coin_heap(k, R, job):
    r, H, n, c = k['radius_m'], k['height_m'], k['sides'], k['coin_m'] / 2; skin = job.skin(); coin = job.skin('coin') or skin; d = _Draw(R, 38); T = []
    if H > 0:
        G = [[_pol(r * a * R(.86, 1.12), (j + .5 * (i % 2) + R(-.18, .18)) * TAU / n, H * b * (R(.8, 1.18) if b else 1)) for j in range(n)] for i, (a, b) in enumerate(((1.0, 0.0), (.66, .52), (.3, .86)))]; tip = (R(-.05, .05) * r, H, R(-.05, .05) * r)
        T = [q for A, B in zip(G, G[1:]) for j in range(n) for i in ((j + 1) % n,) for q in ((A[j], A[i], B[j]), (A[i], B[i], B[j]))] + [(G[-1][j], G[-1][(j + 1) % n], tip) for j in range(n)]
    for q in T: m = _norm(_cross(_sub(q[1], q[0]), _sub(q[2], q[0]))); d.tri(q, [skin.box(p, m) if not skin.band else skin.along(p[0] + r, min(skin.height, p[1])) for p in q], skin)
    def ground(x, z):
        """the mound under a point: (height, normal)"""
        for q in T:
            m = _cross(_sub(q[1], q[0]), _sub(q[2], q[0]))
            if m[1] > 1e-9 and all(_cross(_sub(q[(j + 1) % 3], q[j]), _sub((x, q[j][1], z), q[j]))[1] >= -1e-9 for j in range(3)): return q[0][1] - (m[0] * (x - q[0][0]) + m[2] * (z - q[0][2])) / m[1], _norm(m)
        return 0.0, UP
    def one(at, up, tilt):
        az = R(0, TAU); up = _norm(_add(up, (tilt * math.cos(az), 0.0, tilt * math.sin(az)))); e = _norm(_cross(up, (0.3, 0.1, 0.95))); g = _cross(e, up); th = c * .34; top = [_add(at, _add(_mul(up, th), _add(_mul(e, c * math.cos(a * TAU / 6)), _mul(g, c * math.sin(a * TAU / 6))))) for a in range(6)]
        top = top if _dot(_normal(top), up) > 0 else top[::-1]; low = [_sub(p, _mul(up, th * 1.3)) for p in top]; out = [p[1] > ground(p[0], p[2])[0] - 1e-3 for p in top]; d.poly(top, coin, along=e if coin.grain else None)
        for a in range(6):
            b = (a + 1) % 6
            if out[a] or out[b]: d.poly([low[a], low[b], top[b], top[a]], coin, along=_sub(top[b], top[a]))                                  # no rim where the coin is buried
    for i in range(k['coins'] if T else 0):
        s = math.sqrt((i + .6) / k['coins']) * .92; a = i * 2.39996 + R(-.3, .3); x, z = r * s * math.cos(a), -r * s * math.sin(a); y, m = ground(x, z)
        if y > 0: one((x, y - c * .10, z), m, R(.15, .5))
    for i in range(k['loose']): a = R(0, TAU); s = r * R(1.12, 1.7); one((s * math.cos(a), c * .1, s * math.sin(a)), UP, R(0, .06))
    job.solid(thick_m=max(H, .01)); return d.mesh()


@shape('chain', 'links from point to point, each a quarter turn from the last; between two points it can sag', {
    'points': ('list', [[0, 0, 0], [0, -1, 0]], '[[x, y, z], ...]'), 'sag_m': ('num', 0, 'between each two points: hangs this far down'), 'link_m': ('num', 0.11, 'length of a link: twice real, or it is noise'), 'thick_m': ('num', 0.02, ''), 'link': (('flat', 'ring'), 'flat', 'flat: a diamond of 8 triangles, right at a distance; ring: open, 36')},
    role='trim', faults=_all(_points('points', (3,)), _over('link_m', 'thick_m')))
def _chain(k, R, job):
    d = _Draw(R, 40); skin = job.skin(); P = [tuple(map(float, p)) for p in k['points']]; way = []; L, t = k['link_m'], k['thick_m']; w = .30 * L; cuts = 12 if k['sag_m'] else 1
    for a, b in zip(P, P[1:]): way += [(q[0], q[1] - 4 * k['sag_m'] * s * (1 - s), q[2]) for i in range(cuts) for s in (i / float(cuts),) for q in (_lerp(a, b, s),)]
    way.append(P[-1]); line = scenery.Line(way, [t] * len(way)); n = max(1, int(round(line.L[-1] / (L * (.74 if k['link'] == 'ring' else .88)))))
    for i in range(n):
        c, y, e1, e2, _ = line.at((i + .5) / n); q = math.radians(45 + 90 * (i % 2)); s = _add(_mul(e1, math.cos(q)), _mul(e2, math.sin(q))); u = _cross(s, y); at = lambda a, b, h=0: _add(c, _add(_mul(s, a), _add(_mul(y, b), _mul(u, h))))
        if k['link'] == 'ring': _sweep(d, [(at(a, b), t, t) for a, b in ((w, -L * .2), (w, L * .2), (0, L * .5 - t / 2), (-w, L * .2), (-w, -L * .2), (0, -L * .5 + t / 2))], _section('round', 3), skin, u, closed=True); continue
        E = [at(w, 0), at(0, L / 2), at(-w, 0), at(0, -L / 2)]; uv = [skin.along(*v) for v in ((0, 0), (.4 * L, 0), (.2 * L, min(w, skin.height)))]
        for j in range(4): d.tri((E[j], E[(j + 1) % 4], at(0, 0, t * .6)), uv, skin); d.tri((E[(j + 1) % 4], E[j], at(0, 0, -t * .6)), uv, skin)
    job.solid(thick_m=t); return d.mesh(), line


@field('furnish', 'the request a piece of furniture was made from (obj_furniture.py): change a word and make it again', None)
def _furnish(species, value): return [] if isinstance(value, dict) and isinstance(value.get('furnish'), str) else ['furnish: the request, an object with "furnish"']

"""Shapes for structures: walls with real openings, roofs, arches, vaults, floors, stairs, beams, posts, frames, trim. The interface is scn_registry.py, 1. Standard library only.

HOW THEY FIT TOGETHER. A wall runs along a path on the ground, its outer face on the path. Later pieces name it instead of repeating numbers: a roof, a slab, a foundation or a second storey
says "over": "shell"; a frame or a door leaf says "of": "shell". They then stand where that wall is (leave "at" and "rot_deg" out), and a change to the wall moves them all.
OUTSIDE is the right-hand side of the direction the path runs in; a closed path finds its outside by itself. Sides are numbered as the path is written, side 0 from point 0 to point 1,
and at_m counts from the side's first point. Angles round a tower: 0 = +X, 90 = +Z.
NOTHING IS LEFT TO CROSS. Every flat face is cut with its openings in one go (str_geom.py), so faces that share an edge share its corners. What is open on purpose is in data["open"].
WHAT A LATER STEP READS, in Piece.data: "part" (wall, roof, dome, arch, vault, slab, stair, beam, post, buttress, brace, corbel, plinth, trim, panel), sizes in metres, "open" (the edges
without a neighbour), and for walls "W", the plan they were built from. rebuild(inst, piece, change) builds a wall again from a changed plan: that is how a ruin takes courses off the top.
SEEN FROM ABOVE. The game camera looks down by about 40 degrees, so an eave hides more of the wall than it covers: eave * (tan(pitch) + tan(40) / cos(turn)) metres from the wall's top down,
str_geom.eave_hides(). An eave of 0.5 m at 48 degrees hides 1.07 m; that is the upper half of a door. In order of what it costs:
  a higher wall       the head of a door that much under the wall's top. Eave 0.25 m at 48 degrees: 0.55 m
  a cut in the eave   roof "clear": ["door", "win"]: over these openings the eave is drawn back to clear_m and hides 0.13 m. 40 to 50 triangles an opening
  a porch             shape 'porch': its gable stands across the eave and says from every side where the door is. Its own roof hides depth_m * tan(40) of what is behind it: keep it under 0.9 m deep
  a gable front       door and windows on the gable side: no eave there, only the verge
An opening itself: glass or shutters near the face (back_m 0.06 to 0.1: at 40 degrees the reveal's head hides 0.84 of the depth), a dark room behind an open one ("after": {"gloom": {}}, look_hooks.py).
scn.front_seen (look_checks.py) measures it all: the share of each door and window that a game camera in front of it sees; 0.67 of a door was not enough, 0.75 is asked.
Thickness is real everywhere: job.solid(thick_m). Places in data (path, points, from, to, top_m ...) are in the base's space, "at" and "rot_deg" already in them; "W" is in the piece's own,
and so is the path of the small "panel"."""
import math

from lowpoly import scenery, scn_materials, str_geom as G
from lowpoly.fx import _add, _cross, _dot, _len, _lerp, _mul, _norm, _sub, qrot
from lowpoly.scn_registry import shape

UP, QID = (0.0, 1.0, 0.0), (0.0, 0.0, 0.0, 1.0)
CRESTS = {'square': [(0, 1), (1, 1)], 'pointed': [(0, 1), (1, .7)], 'stepped': [(0, 1), (.3, 1), (.3, .7), (.65, .7), (.65, .4), (1, .4)], 'round': [(0, 1), (.6, .86), (1, .45)],          # half a merlon, from its middle out
          'swallow': [(0, .58), (.6, .8), (1, 1)], 'coping': [(0, 1), (.7, 1), (1, .82)]}
OPENING = {
    'side': ('int', None, 'which side of the path; or a list of them, or "all"'), 'at_m': ('num', None, 'its near edge, from the side\'s first point; under 0: from the far end; null: the middle'),
    'at_deg': ('num', None, 'instead of side and at_m: in the middle of the side that looks that way; a round wall makes room there'), 'count': ('int', 1, 'this many, evenly along the side'),
    'size_m': ('vec2', [1.4, 2.4], 'clear width and height, the head included'), 'sill_m': ('num', 0, 'over the wall\'s foot line; 0: a door'), 'head': (G.HEADS, 'flat', 'its top. circle: a round hole, size_m[0] across'),
    'rise_m': ('num', None, 'the head over its springing line (default: by kind)'), 'arc': ('int', 6, 'edges of a curved head'), 'foils': ('int', 5, 'multifoil: how many'),
    'taper': ('num', 1, 'width at the springing line over that at the sill: 0.8 for a battered doorway'), 'splay_m': ('num', 0, 'wider by this on each side at the inner face: slits, thick walls'),
    'over': ('str', None, 'a node for the wall over it, up to the top, so that it can hide by itself'), 'socket': ('str', None, 'group of its socket (default door or window)'), 'id': ('str', None, 'for "opening" of a frame or a leaf'),
}
CREST = {'type': (tuple(CRESTS), 'square', ''), 'merlon_m': ('vec2', [0.7, 0.7], 'width, height'), 'gap_m': ('num', 0.6, 'about this wide; whole gaps fit each side')}


def _bad(x): return scenery.ScnError(x)


# ------------------------------------------------------------------ laying on
def _lv(skin, p, d): return _dot(_add(skin.at, qrot(skin.q, p)), qrot(skin.q, d)) if skin.world else _dot(p, d)


def _strip(m, skin, Q, d, c, R, b0=None, a=None):
    """a narrow flat face. With a grain: along it, d the long way, c across, another slice each time; without: true to scale like any face. a: metres along, when the face is bent"""
    if _flat(Q): return
    if not (skin.grain or skin.band) and a is None: m.face(Q, skin); return
    b = [_dot(q, c) for q in Q]; lo = min(b); b0 = (skin.slice(R, max(b) - lo) if skin.grain or skin.band else 0.0) if b0 is None else b0; m.face(Q, skin, [skin.along(_lv(skin, q, d) if a is None else a[i], b0 + v - lo) for i, (q, v) in enumerate(zip(Q, b))])


def _flat(Q): return max(_len(_cross(_sub(Q[i], Q[0]), _sub(Q[i + 1], Q[0]))) for i in range(1, len(Q) - 1)) < 1e-9


def _poly(m, skin, P, T, uv, flip=False):
    """corners in space with ready triangles"""
    was = m._pen; m._pen = (skin.name, was[1]); I = {}
    for t in T:
        for i in t:
            if i not in I: I[i] = m.v(P[i], UP, uv(P[i], i))
        a, b, c = (I[i] for i in t); m.tri(a, c, b, skin.cut) if flip else m.tri(a, b, c, skin.cut)
    m._pen = was


def _prism(m, Q, at, z0, z1, side, rim, R, holes=(), skip=(), ends=(True, True)):
    """an outline (counter-clockwise from the front) pushed from z0 back to z1 < z0; at(x, y, z) -> a point. skip: rim edges left out, by index"""
    P2 = list(Q) + [p for h in holes for p in h]; k = len(Q); H = []
    for h in holes: H.append(list(range(k, k + len(h)))[::-1]); k += len(h)
    T = G.triangulate(P2, list(range(len(Q))), H); n = _norm(_sub(at(0, 0, 1), at(0, 0, 0)))
    for z, flip, on in ((z0, False, ends[0]), (z1, True, ends[1])):
        if on: P = [at(x, y, z) for x, y in P2]; _face(m, side, P, T, _mul(n, -1) if flip else n, flip, R)
    for loop in [list(range(len(Q)))] + H:
        for i, j in zip(loop, loop[1:] + loop[:1]):
            if i in skip and loop[0] == 0: continue
            a, b = P2[i], P2[j]; _strip(m, rim, [at(*a, z0), at(*a, z1), at(*b, z1), at(*b, z0)], *((_norm(_sub(at(*b, 0), at(*a, 0))), n) if math.dist(a, b) > z0 - z1 else (n, _norm(_sub(at(*b, 0), at(*a, 0))))), R)


def _face(m, skin, P, T, n, flip, R):
    """a whole flat face: true to scale; on a band, turned the way it is narrowest"""
    if not skin.band: _poly(m, skin, P, T, lambda p, i: skin.plane(p, n), flip); return
    I = sorted({i for t in T for i in t}); best = None
    for t in T:
        for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
            r = _norm(_sub(P[b], P[a])); r = r if r > (0.0, 0.0, 0.0) else _mul(r, -1); u = _cross(n, r); h = [_dot(P[i], u) for i in I]; h = (round(max(h) - min(h), 5), min(h))
            if best is None or h[0] < best[0][0]: best = (h, r, u)
    (tall, lo), r, u = best; b0 = skin.slice(R, tall); _poly(m, skin, P, T, lambda p, i: skin.along(_lv(skin, p, r), b0 + _dot(p, u) - lo), flip)


def _axes(skin, n):
    """the picture's right and up on a face, in the piece's own space"""
    r, u = skin.axes(_norm(qrot(skin.q, n))); q = (-skin.q[0], -skin.q[1], -skin.q[2], skin.q[3]); return qrot(q, r), qrot(q, u)


def _zip(m, skin, lo, up, R, a_lo, a_up, tall):
    """a strip between two chains that run left to right seen from outside, whose corners need not stand over each other"""
    b0 = skin.slice(R, tall) if skin.grain or skin.band else 0.0; i = j = 0; L = lambda i: (lo[i], skin.along(a_lo[i], b0)); U = lambda j: (up[j], skin.along(a_up[j], b0 + tall))
    while i < len(lo) - 1 or j < len(up) - 1:
        if j == len(up) - 1 or (i < len(lo) - 1 and a_lo[i + 1] <= a_up[j + 1] + 1e-9): X = (L(i), L(i + 1), U(j)); i += 1
        else: X = (L(i), U(j + 1), U(j)); j += 1
        if not _flat([x[0] for x in X]): m.face([x[0] for x in X], skin, [x[1] for x in X])


def _sheet(m, skin, rows, uv, flip=False, keep=None):
    """rows of points, bottom up, each left to right seen from outside"""
    was = m._pen; m._pen = (skin.name, was[1]); I = [[m.v(p, UP, uv[j][i]) for i, p in enumerate(r)] for j, r in enumerate(rows)]
    for j in range(len(rows) - 1):
        for i in range(len(rows[j]) - 1):
            if keep and not keep(j, i): continue
            a, b, c, d = I[j][i], I[j][i + 1], I[j + 1][i + 1], I[j + 1][i]; P = m.P; cut = math.dist(P[a], P[c]) <= math.dist(P[b], P[d]) + 1e-9
            for t in (((a, b, c), (a, c, d)) if cut else ((a, b, d), (b, c, d))):
                if _len(_cross(_sub(P[t[1]], P[t[0]]), _sub(P[t[2]], P[t[0]]))) > 1e-9: m.tri(*((t[0], t[2], t[1]) if flip else t), skin.cut)
    m._pen = was


# ------------------------------------------------------------------ the plan of a wall
def _ring(radius, sides, start=0.0, flats=()):
    """a polygon on a circle, with sides wide enough for the openings: flats [(degrees, width)]"""
    want = []
    for d, w in flats:
        h = math.degrees(math.asin(min(.94, w / 2 / radius)))
        for x in want:
            if abs((x[0] - d + 180) % 360 - 180) < 1.5: x[1] = max(x[1], h); break
        else: want.append([d % 360, h])
    if not want: return [math.radians(start + 360.0 * (i - .5) / sides) for i in range(sides)]
    want.sort(); out = []
    for i, (d, h) in enumerate(want):
        e, g = want[(i + 1) % len(want)]; e += 360 if i == len(want) - 1 else 0; gap = e - g - d - h
        if gap < 8: raise _bad('openings at %.0f and %.0f degrees leave no wall between them: fewer or narrower openings, or a wider tower' % (d, e % 360))
        n = max(1, int(round(gap * sides / 360.0 + .15))); out += [math.radians(d + h + gap * k / n) for k in range(n)] + [math.radians(e - g)]
    return out


def _walls(path, closed, T=0.3, H=3.0, lean=0.0, lean_in=0.0, foot=0.0, y=0.0, round_=False):
    """the plan: plain data in the piece's own space, which rebuild() can change. A side: a, b, d (along), n (out), L, ka / kb (how far a mitre runs back a metre in), top and low
    [[s, height], ...], openings, na / nb (the next side, or null at an open end), S (metres of wall before it)"""
    P = [tuple(map(float, p)) for p in path]; n = len(P); out = -1.0 if closed and G.area(P) > 0 else 1.0; W = dict(closed=closed, out=out, T=T, H=H, lean=lean, lean_in=lean_in, foot=foot, y=y, round=round_, sides=[]); S = 0.0
    for i in range(n if closed else n - 1):
        a, b = P[i], P[(i + 1) % n]; L = math.dist(a, b)
        if L < 1e-3: raise _bad('path: points %d and %d are the same' % (i, (i + 1) % n))
        d = ((b[0] - a[0]) / L, (b[1] - a[1]) / L); W['sides'].append(dict(a=a, b=b, d=d, n=(-d[1] * out, d[0] * out), L=L, ka=0.0, kb=0.0, na=None, nb=None, S=S, top=[[0.0, H], [L, H]], low=[[0.0, foot], [L, foot]], openings=[])); S += L
    for i, s in enumerate(W['sides']):
        if not closed and i == 0: continue
        r = W['sides'][i - 1]; t = math.atan2(-(s['d'][0] * r['n'][0] + s['d'][1] * r['n'][1]), s['d'][0] * r['d'][0] + s['d'][1] * r['d'][1])
        if abs(t) > 2.8: raise _bad('path: it turns back on itself at point %d' % i)
        s['ka'] = r['kb'] = math.tan(t / 2); s['na'], r['nb'] = (i - 1) % len(W['sides']), i
    for i, s in enumerate(W['sides']):
        if s['L'] - max(0.0, s['ka'] * T) - max(0.0, s['kb'] * T) < 0.02: raise _bad('side %d is %.2f m long: too short for walls %.2f m thick at its corners' % (i, s['L'], T))
    return W


def _cutline(line, a, b):
    """the part of [[s, y], ...] from a to b; at a step, the height on the inner side"""
    e = 1e-6; i = max(k for k, p in enumerate(line[:-1]) if p[0] <= a + e); j = min(k for k, p in enumerate(line) if k and p[0] >= b - e)
    def at(s, p, q): return p[1] if q[0] - p[0] < e else p[1] + (q[1] - p[1]) * max(0.0, min(1.0, (s - p[0]) / (q[0] - p[0])))
    return [(a, at(a, line[i], line[i + 1]))] + [tuple(p) for p in line if a + e < p[0] < b - e] + [(b, at(b, line[j - 1], line[j]))]


def _crest(W, c):
    """battlements: whole gaps on every side, half a merlon bent round each corner"""
    c = scenery._fill(CREST, c); (w, h), half = c['merlon_m'], CRESTS[c['type']]; H = W['H']
    for i, s in enumerate(W['sides']):
        def end(k, free): return (w, half, True) if free else (max(w / 2, k * W['T'] + .06), [(0, 1), (1, 1)] if k > .25 or k < 0 else half, False)
        (la, qa, fa), (lb, qb, fb) = end(s['ka'], s['na'] is None), end(s['kb'], s['nb'] is None); free = s['L'] - la - lb; n = max(1, int(round((free + w) / (w + c['gap_m'])))) if free > .5 * c['gap_m'] else 0
        gap = (free - (n - 1) * w) / n if n else 0; one = lambda x: [[x + w / 2 - a * w / 2, H + b * h] for a, b in reversed(half)] + [[x + w / 2 + a * w / 2, H + b * h] for a, b in half if a]
        if not n: s['top'] = [[0.0, H + h], [s['L'], H + h]]; continue
        T = one(0.0) if fa else [[a * la, H + b * h] for a, b in qa]; x = la
        for k in range(n): T += [[x, H], [x + gap, H]] + (one(x + gap) if k < n - 1 else []); x += gap + w
        T += one(s['L'] - w) if fb else [[s['L'] - a * lb, H + b * h] for a, b in reversed(qb)]; s['top'] = T


def _opening_faults(os, w='openings'):
    err = []
    for i, o in enumerate(os or []):
        q = '%s[%d]' % (w, i)
        if not isinstance(o, dict): err.append('%s: must be an object' % q); continue
        s = o.get('side')
        if isinstance(s, list) or s == 'all':
            if s != 'all' and not all(isinstance(x, int) and not isinstance(x, bool) for x in s): err.append('%s.side: a number, a list of them or "all"' % q)
            o = {k: v for k, v in o.items() if k != 'side'}
        e = []; scenery._check(OPENING, o, q, e); err += e
        if e: continue
        f = scenery._fill(OPENING, o); r = G.rise_of(f['head'], f['size_m'][0], f['rise_m'])
        if min(f['size_m']) <= 0: err.append('%s.size_m: over 0' % q)
        elif f['head'] == 'circle' and abs(f['size_m'][0] - f['size_m'][1]) > 1e-6: err.append('%s: a circle is as high as it is wide' % q)
        elif f['head'] != 'flat' and r <= 0: err.append('%s.rise_m: over 0' % q)
        elif r > f['size_m'][1] + 1e-6: err.append('%s: a %s head %.2f m wide rises %.2f m, more than the %.2f m of its height: higher, narrower, or a smaller rise_m' % (q, f['head'], f['size_m'][0], r, f['size_m'][1]))
        if not .4 <= f['taper'] <= 1: err.append('%s.taper: 0.4 to 1' % q)
        if not 2 <= f['arc'] <= 24 or not 3 <= f['foils'] <= 11 or not 1 <= f['count'] <= 40: err.append('%s: arc 2 to 24, foils 3 to 11, count 1 to 40' % q)
        if f['splay_m'] < 0: err.append('%s.splay_m: 0 or more' % q)
        if f['over'] and (f['splay_m'] or f['head'] in ('circle', 'horseshoe')): err.append('%s.over: not with a splay, a circle or a horseshoe' % q)
    return err


def _outline(o, x):
    """the opening's edge, counter-clockwise from outside, from its left foot: (s, y), and how many corners come before the head"""
    w, h = o['size_m']; y = o['sill_m']
    if o['head'] == 'circle': return [(x + w / 2 + a, y + b) for a, b in G.head('circle', w, None, o['arc'])], 0
    r = G.rise_of(o['head'], w, o['rise_m']); t = o['taper']; H = [(x + w / 2 + a * t, y + h - r + b) for a, b in G.head(o['head'], w, o['rise_m'], o['arc'], o['foils'])]
    if h - r < 1e-6: return H, 0
    return [(x, y), (x + w, y)] + H, 2


def _put_openings(W, os):
    for i, o in enumerate(os or []):
        o = dict(scenery._fill(OPENING, dict(o, side=None)), side=o.get('side')); N = len(W['sides']); w, h = o['size_m']
        if o['at_deg'] is not None: a = math.radians(o['at_deg']); on = [max(range(N), key=lambda j: round(W['sides'][j]['n'][0] * math.cos(a) + W['sides'][j]['n'][1] * math.sin(a), 6))]
        else: on = range(N) if o['side'] == 'all' else o['side'] if isinstance(o['side'], list) else [o['side'] or 0]
        for j in on:
            if not -N <= j < N: raise _bad('openings[%d].side: %d, and the path has sides 0 to %d' % (i, j, N - 1))
            s = W['sides'][j]
            for c in range(o['count']):
                x = (s['L'] * (c + .5) / o['count'] - w / 2) if o['at_m'] is None or o['at_deg'] is not None or o['count'] > 1 else o['at_m'] if o['at_m'] >= 0 else s['L'] + o['at_m'] - w
                Q, k = _outline(o, x); s['openings'].append(dict(id=o['id'] or 'o%d' % i, n=i, x=x, w=w, h=h, sill=o['sill_m'], Q=Q, k=k, over=o['over'], splay=o['splay_m'], socket=o['socket'], head=o['head']))
    _judge(W)


def _judge(W):
    for j, s in enumerate(W['sides']):
        s['openings'].sort(key=lambda o: o['x'])
        for o in s['openings']:
            lo, hi, top = min(q[0] for q in o['Q']) - o['splay'], max(q[0] for q in o['Q']) + o['splay'], max(q[1] for q in o['Q']); T = W['T']; a, b = max(0.0, s['ka'] * T), s['L'] - max(0.0, s['kb'] * T); g = .04
            if lo < a + g or hi > b - g: raise _bad('opening %s on side %d reaches %.2f to %.2f m, and between the corners the wall is free from %.2f to %.2f: move it, narrow it, or lengthen the side' % (o['id'], j, lo, hi, a, b))
            if min(y for _, y in _cutline(s['top'], max(lo, 0), min(hi, s['L']))) < top + .04: raise _bad('opening %s on side %d is %.2f m high, and the wall there ends at %.2f: raise the wall or lower the head' % (o['id'], j, top, min(y for _, y in _cutline(s['top'], max(lo, 0), min(hi, s['L'])))))
        for o, p in zip(s['openings'], s['openings'][1:]):
            if max(q[0] for q in o['Q']) + o['splay'] > min(q[0] for q in p['Q']) - p['splay'] - .04 and not (max(q[1] for q in o['Q']) < p['sill'] - .04 or max(q[1] for q in p['Q']) < o['sill'] - .04): raise _bad('openings %s and %s on side %d run into each other' % (o['id'], p['id'], j))


# ------------------------------------------------------------------ building it
def _pt(W, s, e, x, y, inner):
    o = (W['T'] - W['lean_in'] * y) if inner else W['lean'] * y; a, b = s['ka'] * o, s['L'] - s['kb'] * o; x = a if e == 'a' else b if e == 'b' else max(a, min(b, x)) if a < b else (a + b) / 2
    return (x, y), (s['a'][0] + s['d'][0] * x - s['n'][0] * o, y + W['y'], s['a'][1] + s['d'][1] * x - s['n'][1] * o)


def _loops(W, s):
    """[(node, outer loop, holes)] of one side; a corner: (end or None, s, y, what the edge after it is, s at the inner face)"""
    sides = W['sides']; low = lambda x: _cutline(s['low'], 0.0, x)[-1][1] if x > 1e-6 else s['low'][0][1]; doors, slots, holes = [], [], []
    for o in s['openings']:
        q = dict(o, foot=o['head'] != 'circle' and o['sill'] <= low(o['x'] + o['w'] / 2) + 1e-6); (slots if o['over'] else doors if q['foot'] else holes).append(q)
    def inner(o, x): return o['x'] + o['w'] / 2 + (x - o['x'] - o['w'] / 2) * (1 + 2 * o['splay'] / o['w'])
    def ring(o):                                                 # the opening from its left foot over the head to its right foot, as a notch in the foot line
        Q = o['Q']; H = Q[o['k']:][::-1]; R = ([(Q[0], 'jamb')] if o['k'] else []) + [(p, 'head') for p in H]
        R[-1] = (H[-1], 'jamb' if o['k'] else 'low')
        if o['k']: R.append((Q[1], 'low'))
        return [(None, x, y, t, inner(o, x)) for (x, y), t in R]
    split = [o for o in slots if o['foot']]; bounds = [('a', 0.0, None)] + [z for o in split for z in ((None, o['x'], o), (None, o['x'] + o['w'], o))] + [('b', s['L'], None)]; out = []
    def spring(o): return o['Q'][2][1] if o['k'] else o['Q'][0][1]
    for (ea, xa, oa), (eb, xb, ob) in zip(bounds[::2], bounds[1::2]):
        mine = lambda o: xa - 1e-6 < o['x'] and o['x'] + o['w'] < xb + 1e-6; F = _cutline(s['low'], xa, xb); Tp = _cutline(s['top'], xa, xb); loop = []; D = [o for o in doors if mine(o)]
        for i, (x, y) in enumerate(F):
            if any(o['x'] <= x <= o['x'] + o['w'] for o in D) and 0 < i < len(F) - 1: continue
            loop.append([ea if i == 0 else eb if i == len(F) - 1 else None, x, y, 'low', x])
        for o in sorted(D, key=lambda o: -o['x']):
            at = next(i for i, p in enumerate(loop) if p[1] > o['x']); loop[at:at] = [list(p) for p in ring(o)]
        def upright(e, o, foot, top, n):                         # an end of this part of the wall: a slot's side, a mitre, or an open end
            if o: ys = [(foot, 'jamb')] + ([(spring(o), 'jamb')] if foot + 1e-6 < spring(o) < top - 1e-6 else [])
            else:
                h = (sides[n]['top'][0 if e == 'b' else -1][1]) if n is not None else None
                ys = [(foot, 'end' if h is None or h < foot + 1e-6 else 'mitre')] + ([(h, 'end')] if h is not None and foot + 1e-6 < h < top - 1e-6 else [])
            return ys
        R_ = upright(eb, ob, F[-1][1], Tp[-1][1], s['nb']); loop[-1][3] = R_[0][1]; loop += [[eb, xb, y, t, xb] for y, t in R_[1:]]
        top = [[eb if i == 0 else ea if i == len(Tp) - 1 else None, x, y, 'top', x] for i, (x, y) in enumerate(reversed(Tp))]
        for o in sorted((o for o in slots if mine(o) and not o['foot']), key=lambda o: -o['x']):
            x0, x1 = o['x'], o['x'] + o['w']; yr, yl = _cutline(s['top'], x1, s['L'])[0][1], _cutline(s['top'], 0.0, x0)[-1][1]; y1 = spring(o); top = [p for p in top if not x0 <= p[1] <= x1]; at = max(i for i, p in enumerate(top) if p[1] > x1)
            top[at + 1:at + 1] = [[None, x1, yr, 'jamb', x1], [None, x1, y1, 'jamb', x1]] + ([[None, x1, o['sill'], 'sill', x1], [None, x0, o['sill'], 'jamb', x0]] if o['sill'] < y1 - 1e-6 else []) + [[None, x0, y1, 'jamb', x0], [None, x0, yl, 'top', x0]]
        L_ = upright(ea, oa, F[0][1], Tp[0][1], s['na'])
        ups = [[ea, xa, y, None, xa] for y, t in reversed(L_[1:])]; chain = top + ups; tags = [t for _, t in reversed(L_)]        # going down: the edge from a height is the one that starts at the height below it
        for c, t in zip(chain[len(top) - 1:], tags): c[3] = t
        out.append((None, loop + chain, [_tagged(o, inner) for o in holes if mine(o)]))
    for o in slots:
        x0, x1 = o['x'], o['x'] + o['w']; H = o['Q'][o['k']:][::-1]; Tp = _cutline(s['top'], x0, x1)
        out.append((o['over'], [[None, x0 if i == 0 else x1 if i == len(H) - 1 else x, y, 'head', x] for i, (x, y) in enumerate(H)][:-1] + [[None, x1, H[-1][1], 'slot', x1]] + [[None, x, y, 'top', x] for x, y in reversed(Tp)][:-1] + [[None, x0, Tp[0][1], 'slot', x0]], []))
    return out


def _tagged(o, inner):
    """a hole, clockwise, each corner with the kind of edge that follows it"""
    Q = o['Q']; n = len(Q); out = []
    for i in range(n - 1, -1, -1):                               # the edge from Q[i] back to Q[i - 1]
        t = 'head' if not o['k'] else 'sill' if i == 1 else 'jamb' if i in (0, 2) else 'head'; out.append((None, *Q[i], t, inner(o, Q[i][0])))
    return out


def wall_mesh(W, skin, R, bottom=False, faces=('out', 'in'), rims=True):
    """skin(what) -> Skin for what: out, in, jamb, head, sill, top, end, low, and slot parts. Returns (mesh, {'open': [...]})"""
    m = scenery.Mesh(); f = W['out'] < 0; closed_len = sum(s['L'] for s in W['sides']); inner_at = 0.0
    def wrap(sk, L): n = max(1.0, round(L / sk.tile[0])); k = n * sk.tile[0] / L; return k if W['closed'] and .8 < k < 1.25 else 1.0
    for s in W['sides']:
        d, n = (s['d'][0], 0.0, s['d'][1]), (s['n'][0], 0.0, s['n'][1]); inn = inner_at; inner_at += s['L'] - (s['ka'] + s['kb']) * W['T']; b_top = None
        for node, loop, holes in _loops(W, s):
            A = [list(loop)] + [list(h) for h in holes]; flat = [p for l in A for p in l]; k = 0; I = []
            for l in A: I.append(list(range(k, k + len(l)))); k += len(l)
            O = [_pt(W, s, p[0], p[1], p[2], False) for p in flat]; J = [_pt(W, s, p[0], p[4], p[2], True) for p in flat]; m._pen = (None, node)
            for on, E, inside in (('out', O, False), ('in', J, True)):
                if on not in faces: continue
                sk = skin(on); T = G.triangulate([e[0] for e in E], I[0], I[1:]); l = W['lean_in'] if inside else W['lean']; nn = _norm((-n[0], l, -n[2]) if inside else (n[0], l, n[2])); P = [e[1] for e in E]
                if W['round']:
                    k_ = wrap(sk, closed_len if not inside else sum(z['L'] - (z['ka'] + z['kb']) * W['T'] for z in W['sides'])); at0 = inn - s['ka'] * W['T'] if inside else s['S']; g = (f == inside) and 1.0 or -1.0
                    _poly(m, sk, P, T, lambda p, i: sk.uv(g * (at0 + E[i][0][0]) * k_, E[i][0][1] - W['foot'] if sk.band else _lv(sk, p, UP)), f != inside)
                else: r, u = _axes(sk, nn); _poly(m, sk, P, T, lambda p, i: sk.uv(_lv(sk, p, r), E[i][0][1] - W['foot'] if sk.band else _lv(sk, p, u)), f != inside)
            if not rims: continue
            for l in I:
                arc = 0.0
                for i, j in zip(l, l[1:] + l[:1]):
                    t = flat[i][3]
                    if t in ('mitre', 'slot') or t == 'low' and not bottom: continue
                    Q = [O[i][1], J[i][1], J[j][1], O[j][1]]; sk = skin(t); long = _sub(O[j][1], O[i][1]); l_ = _len(long)
                    if l_ < 1e-6: continue
                    if f: Q = [Q[0], Q[3], Q[2], Q[1]]
                    if t == 'head': _strip(m, sk, Q, d, n, R, sk.slice(R, W['T'] + 1e-6) if (sk.grain or sk.band) and not arc else (None if arc == 0 else b_top), [arc, arc + l_, arc + l_, arc] if f else [arc, arc, arc + l_, arc + l_]); arc += l_; b_top = b_top if b_top is not None else 0.0
                    elif t in ('low', 'top') and abs(long[1]) < 1e-6:
                        if t == 'top' and (sk.grain or sk.band) and b_top is None: b_top = sk.slice(R, W['T'])
                        _strip(m, sk, Q, d, n, R, b_top if t == 'top' else None)
                    elif l_ >= W['T'] or t in ('jamb', 'end'): _strip(m, sk, Q, _mul(long, 1 / l_), n, R)
                    else: _strip(m, sk, Q, n, _mul(long, 1 / l_), R)
    m._pen = (None, None); return m


def _skins(job, k, main='material'):
    """what(edge) -> Skin, by a wall's keys"""
    S = {}; by = {'out': main, 'in': 'inside', 'top': 'top_material', 'end': 'end_material', 'jamb': 'reveal', 'head': 'reveal', 'sill': 'reveal', 'low': 'reveal'}
    def skin(what):
        if what not in S: S[what] = (job.skin(by[what]) if by[what] in k and k.get(by[what]) else None) or (job.skin('reveal') if what == 'end' and k.get('reveal') and not k.get('end_material') else None) or job.skin(main)
        return S[what]
    return skin


def rebuild(inst, piece, change, skins=None):
    """builds a placed wall (or arch, battlement) again from its plan, which change(W) edits in place: lower the "top" lines of its sides, drop or add openings. A line may step: two points at one s.
    A step nearer to a corner than the wall is thick gives a crooked cut there. The mesh of the piece is replaced; returns the plan"""
    import copy
    D = piece.data; W = copy.deepcopy(D['W']); change(W); mats = inst.sp.d['materials']
    class J:
        @staticmethod
        def skin(key): r = piece.k.get(key); return scn_materials.Skin(r, mats[scn_materials.split(r)[0]], D['at'], D['q']) if r else None
    m = wall_mesh(W, skins or _skins(J, piece.k), scenery.Rolls(1, piece.name + '#again'), D.get('bottom', False)); G.crease(m, D.get('smooth', 35.0)); w = scenery.Mesh().add(m, D['at'], D['q']); pos, q, s, mirror = piece.place
    if mirror: w.P = [(-x, y, z) for x, y, z in w.P]; w.N = [(-x, y, z) for x, y, z in w.N]; w.T = [(a, c, b) for a, b, c in w.T]
    out = scenery.Mesh().add(w, pos, q, s); names = {n.key: i for i, n in reversed(list(enumerate(inst.nodes)))}; out.ink = [(a, names.get(b) if b else None) for a, b in out.ink]; piece.mesh = out; piece.data = dict(D, W=W); return W


def _yaw(d): return (0.0, math.sin(math.atan2(-d[1], d[0]) / 2), 0.0, math.cos(math.atan2(-d[1], d[0]) / 2))


def walk_in(o, foot=0.0):
    """does one go in through an opening (id, w, h, sill)? Its sill is a step up at most and it is as tall as a person; or it is called a door or a gate, over the steps of a raised floor; or a way, which leads from one upper floor or walk to the next at any height"""
    return o['h'] >= 1.5 and o['w'] >= .6 and (o['sill'] <= max(0.0, foot) + .35 or o['sill'] <= 1.5 and str(o['id'] or '').startswith(('door', 'gate')) or str(o['id'] or '').startswith('way'))


def _tell(job, W, part, k, solid=True, **more):
    """sockets at the openings, simple boxes for the engine, and what later steps ask"""
    T = W['T']; base = lambda p: list(job.place(p)); path = [s['a'] for s in W['sides']] + ([] if W['closed'] else [W['sides'][-1]['b']]); found = []
    for j, s in enumerate(W['sides']):
        gaps, n = [], (s['n'][0], 0.0, s['n'][1])
        for o in s['openings']:
            at = _pt(W, s, None, o['x'] + o['w'] / 2, o['sill'], False)[1]; door = walk_in(o, W['foot']); job.socket(o['socket'] or ('door' if door else 'window'), at, out=n, piece=job.p['id'], width_m=round(o['w'], 4), height_m=round(o['h'], 4), thick_m=T)
            found.append({'id': o['id'], 'side': j, 'at': base(at), 'out': list(qrot(job.q, n)), 'width_m': o['w'], 'height_m': o['h'], 'sill_m': o['sill'], 'head': o['head']})
            if door: gaps.append((o['x'], o['x'] + o['w'], max(q[1] for q in o['Q']), o['sill']))
        if not solid: continue
        x = max(0.0, s['ka'] * T / 2) if s['ka'] < .2 else 0.0; lo = s['low'][0][1]; hi = min(W['H'], max(q[1] for q in s['top'])); q = _yaw(s['d'])
        def box(x0, x1, y0, y1):
            if x1 - x0 > .02 and y1 - y0 > .02: c = _pt(W, dict(s, ka=0, kb=0), None, (x0 + x1) / 2, (y0 + y1) / 2, False)[1]; job.mark('collide.box', _sub(c, _mul(n, T / 2)), q, (x1 - x0, y1 - y0, T))
        cut = [x] + sorted({v for g in gaps for v in g[:2]}) + [s['L']]
        for a, b in zip(cut, cut[1:]):                       # a door over a door leaves only the wall between them
            top = hi
            for _, _, y, z in sorted((g for g in gaps if g[0] < (a + b) / 2 < g[1]), key=lambda g: -g[3]): box(a, b, y, top); top = min(top, z) if z > max(0.0, W['foot']) + .35 else lo
            box(a, b, lo, top)
    job.solid(thick_m=min(T, T - (W['lean'] + W['lean_in']) * W['H']), data=dict(more, part=part, path=[base((x, W['y'], z))[::2] for x, z in path], closed=W['closed'], foot_m=base((0, W['y'] + W['foot'], 0))[1], level_m=base((0, W['y'], 0))[1], top_m=base((0, W['y'] + W['H'], 0))[1], high_m=base((0, W['y'] + max(q[1] for s in W['sides'] for q in s['top']), 0))[1],
                          length_m=sum(s['L'] for s in W['sides']), openings=found, W=W, at=job.at, q=job.q))


def _host(job, key):
    z = job.piece(job.p[key])
    if not (z.data or {}).get('path'): raise _bad('%s.%s: %r is a %s, and has no path to follow' % (job.p['id'], key, job.p[key], z.shape))
    return z


def _under(job, key='over'):
    """an earlier wall's path and top, in this piece's own space"""
    z = _host(job, key); D = z.data; P = [job.local((x, D['top_m'], y)) for x, y in D['path']]; return z, [(p[0], p[2]) for p in P], P[0][1]


def _inset(P, w, closed=True):
    """the path moved inward (toward where the wall is) by w"""
    if abs(w) < 1e-9: return list(P)
    W = _walls(P, closed, 0.0); return [_pt(dict(W, T=w), s, 'a' if s['na'] is not None else None, 0.0, 0.0, True)[1][::2] for s in W['sides']] + ([] if closed else [_pt(dict(W, T=w), W['sides'][-1], None, W['sides'][-1]['L'], 0.0, True)[1][::2]])


_PATH = {'path': ('list', None, '[[x, z], ...]: its outer face on the ground; or round_m, or over'), 'closed': ('bool', None, 'the last point joined to the first (default: yes from 3 points up)'),
         'round_m': ('num', None, 'instead of a path: a circle of this radius round the pivot'), 'sides': ('int', 12, 'round_m: how many flat sides'), 'over': ('piece', None, 'instead of a path: on top of an earlier wall, on the same path')}


def _path_faults(k, need=2, extra=True):
    got = [x for x in ('path', 'round_m', 'over') if k.get(x) is not None]; P = k.get('path')
    if len(got) != 1 and extra: return ['one of path, round_m and over%s' % (', not %s' % ' and '.join(got) if got else '')]
    if P is not None:
        if len(P) < need or any(not isinstance(p, list) or len(p) != 2 or not all(map(scenery._isnum, p)) for p in P): return ['path: %d or more [x, z]' % need]
        if (len(P) > 2 if k.get('closed') is None else k.get('closed')) and (len(P) < 3 or G.crossed([tuple(p) for p in P])): return ['path: a closed one has 3 points or more and does not cross itself']
    if k.get('round_m') is not None and (k['round_m'] <= 0 or not 3 <= k['sides'] <= 32): return ['round_m over 0, 3 to 32 sides']
    return []


def _get_path(k, job, flats=()):
    """(points, closed, round, the height it starts at)"""
    if k.get('over'): z, P, y = _under(job); W = (z.data.get('W') or {}); return P, z.data['closed'], bool(W.get('round')), y
    if k.get('round_m'): r = k['round_m']; return [(r * math.cos(a), r * math.sin(a)) for a in _ring(r, k['sides'], k.get('start_deg') or 0.0, flats)], True, True, 0.0
    P = [tuple(p) for p in k['path']]; return P, len(P) > 2 if k.get('closed') is None else k['closed'], False, 0.0


_SMOOTH = ('num', None, 'edges flatter than this are shaded round (default 35; 50 on a round wall)')
_WALL = dict(_PATH, **{
    'height_m': ('num', 3, 'to its top, without a crest'), 'thick_m': ('num', 0.4, 'inward from the path, at the foot'), 'top_thick_m': ('num', None, 'at the top: a battered wall'), 'batter': (('outer', 'inner', 'both'), 'outer', 'which face leans'),
    'foot_m': ('num', 0, 'under 0: it goes on into the ground this deep'), 'inset_m': ('num', 0, 'over: this much further in; under 0: out, a jetty'), 'start_deg': ('num', 0, 'round_m: turns the sides'), 'flats': ('list', [], 'round_m: [[degrees, width]], sides kept wide for what a storey above needs'),
    'inside': ('material', None, 'the inner face (default: the same)'), 'reveal': ('material', None, 'in the openings'), 'top_material': ('material', None, 'the closed top'), 'end_material': ('material', None, 'the ends of an open run'),
    'openings': ('list', [], '[Opening]: doors, windows, arches, slits; see OPENING in str_shapes.py: side, at_m or at_deg, count, size_m, sill_m, head, rise_m, taper, splay_m, over, id'),
    'crest': ('dict', None, '{"type": square / pointed / stepped / round / swallow / coping, "merlon_m": [w, h], "gap_m"}: battlements over height_m'),
    'top': ('list', None, 'for each side null or [[metres along, height], ...]: a sloping, stepped or broken top'), 'low': ('list', None, 'the same for its foot'), 'points_m': ('num', None, 'extra corners along foot and top every so many metres, for kits that must meet others there'),
    'bottom': ('bool', None, 'closed below (default: only when its foot is off the ground)'), 'smooth_deg': _SMOOTH})


def _line_faults(k):
    out = []
    for w in ('top', 'low'):
        for i, l in enumerate(k.get(w) or []):
            if l is not None and (not isinstance(l, list) or len(l) < 2 or any(not isinstance(p, list) or len(p) != 2 or not all(map(scenery._isnum, p)) for p in l) or any(a[0] > b[0] for a, b in zip(l, l[1:]))): out.append('%s[%d]: null or [[metres along, height], ...], going forward' % (w, i))
    return out


def _wall_faults(k):
    out = _path_faults(k) + _line_faults(k) + _opening_faults(k['openings'])
    if k['height_m'] <= 0 or k['thick_m'] <= 0 or (k['top_thick_m'] or 1) <= 0: out.append('height_m, thick_m and top_thick_m: over 0')
    if k['crest'] is not None: scenery._check(CREST, k['crest'], 'crest', out)
    if k['crest'] is not None and k['top']: out.append('crest or top, not both')
    if any(not isinstance(f, list) or len(f) != 2 or not all(map(scenery._isnum, f)) for f in k['flats']): out.append('flats: [[degrees, width]]')
    return out


def _wall_plan(k, job):
    fl = [(o['at_deg'], (o.get('size_m') or [1.4])[0] * (1.14 if o.get('head') == 'horseshoe' else 1) + 2 * (o.get('splay_m') or 0) + .3) for o in k['openings'] if o.get('at_deg') is not None] + [tuple(f) for f in k.get('flats') or []]
    if k.get('round_m'):                                         # inside, a side is narrower than outside: wide enough there too
        r, t = k['round_m'], k['thick_m']
        if t >= r * .8: raise _bad('%s: thick_m %.2f leaves no room in a radius of %.2f' % (job.p['id'], t, r))
        fl = [(d, min(1.9 * r, w * r / (r - t))) for d, w in fl]
    need = [w * (1 - k['thick_m'] / k['round_m']) - .21 for _, w in fl] if k.get('round_m') else []
    for again in range(4):
        P, closed, rd, y = _get_path(k, job, fl); T, H = k['thick_m'], k['height_m']; less = (T - (k['top_thick_m'] or T)) / H; P = _inset(P, k.get('inset_m') or 0.0, closed)
        W = _walls(P, closed, T, H, less if k['batter'] == 'outer' else less / 2 if k['batter'] == 'both' else 0.0, less if k['batter'] == 'inner' else less / 2 if k['batter'] == 'both' else 0.0, min(0.0, k['foot_m']), y, rd)
        tight = [n for n, o in enumerate([o for o in k['openings'] if o.get('at_deg') is not None]) for s in (max(W['sides'], key=lambda s: s['n'][0] * math.cos(math.radians(o['at_deg'])) + s['n'][1] * math.sin(math.radians(o['at_deg']))),) if s['L'] - 2 * max(0.0, s['ka'], s['kb']) * T < need[n]] if rd and k.get('round_m') and not k.get('over') else []
        if not tight: break                                      # beside wider sides the mitre goes deeper: a side that came out too narrow for its opening is made wider
        fl = [(d, min(1.9 * k['round_m'], w * 1.08)) if n in tight else (d, w) for n, (d, w) in enumerate(fl)]
    for what in ('top', 'low'):
        for s, l in zip(W['sides'], k.get(what) or []):
            if l: s[what] = [[0.0, l[0][1]]] * (l[0][0] > 1e-6) + [[float(a), float(b)] for a, b in l if a < s['L'] - 1e-6] + [[s['L'], _cutline(l, l[0][0], s['L'])[-1][1] if l[-1][0] >= s['L'] - 1e-6 else l[-1][1]]]
    if k['crest'] is not None: _crest(W, k['crest'])
    if k.get('points_m'):
        for s in W['sides']:
            for what in ('top', 'low'):
                n = int(s['L'] / k['points_m'] - 1e-6); have = [p[0] for p in s[what]]; more = [x for x in (k['points_m'] * (i + 1) for i in range(n)) if all(abs(x - h) > 1e-4 for h in have)]
                s[what] = sorted(s[what] + [[x, _cutline(s[what], 0.0, x)[-1][1]] for x in more], key=lambda p: p[0])
    _put_openings(W, k['openings']); return W


def _floats(job, W, k): return k['bottom'] if k.get('bottom') is not None else bool(k.get('over') and (k.get('inset_m') or 0) < 0) or not k.get('over') and job.place((0, W['y'], 0))[1] > .05


def _wall_sockets(k): return sorted({o.get('socket') or ('door' if walk_in({'id': o.get('id'), 'sill': o.get('sill_m') or 0, 'w': (o.get('size_m') or [1.4, 2.4])[0], 'h': (o.get('size_m') or [1.4, 2.4])[1]}, min(0.0, k.get('foot_m') or 0.0)) else 'window') for o in k.get('openings') or [] if isinstance(o, dict)})


@shape('wall', 'a wall along a path, straight, angled or round, both faces, its top always closed; doors, windows, arches and slits are real holes with reveals', _WALL, role='wall', faults=_wall_faults, sockets=_wall_sockets)
def _wall(k, R, job):
    W = _wall_plan(k, job); b = _floats(job, W, k); m = wall_mesh(W, _skins(job, k), R, b); deg = k['smooth_deg'] or (50.0 if W['round'] else 35.0); _tell(job, W, 'wall', k, bottom=b, smooth=deg, open=[] if b else ['foot'], thick_foot_m=W['T'])
    if k['over']: job.solid(rests_on=[k['over']])
    return G.crease(m, deg)


@shape('battlement', 'a parapet with merlons on top of an earlier wall, along its outer edge (all of it, or some sides); the rest of the wall\'s top is the walk', {
    'over': ('piece', None, 'the wall it stands on (required)'), 'on_sides': ('nums', None, 'only these sides'), 'height_m': ('num', 0.6, 'to the foot of the gaps'), 'thick_m': ('num', 0.4, ''), 'inset_m': ('num', 0, 'under 0: out over the wall\'s face, on corbels or a cornice'),
    'crest': ('dict', {}, 'as for a wall'), 'inside': ('material', None, ''), 'top_material': ('material', None, ''), 'reveal': ('material', None, ''), 'openings': ('list', [], 'slits in it'), 'smooth_deg': _SMOOTH}, role='wall',
    faults=lambda k: ([] if k['over'] else ['over: the wall it stands on']) + _opening_faults(k['openings']) + ([] if k['height_m'] > 0 and k['thick_m'] > 0 else ['height_m and thick_m: over 0']), sockets=_wall_sockets)
def _battlement(k, R, job):
    z, P, y = _under(job); runs = [(P, z.data['closed'])]; n = len(P); m = scenery.Mesh(); f = dict(k, path=None, round_m=None, top_thick_m=None, batter='outer', foot_m=0, top=None, low=None); err = scenery._check(CREST, k['crest'], 'crest', [])
    if not err: raise _bad('%s.crest: %s' % (job.p['id'], ', '.join(CREST)))
    if k['on_sides'] is not None:
        if any(not 0 <= i < (n if z.data['closed'] else n - 1) for i in k['on_sides']): raise _bad('%s.on_sides: %s has sides 0 to %d' % (job.p['id'], k['over'], (n if z.data['closed'] else n - 1) - 1))
        flip = z.data['closed'] and G.area(P) > 0; runs = [([P[(int(i) + 1) % n], P[int(i)]] if flip else [P[int(i)], P[(int(i) + 1) % n]], False) for i in k['on_sides']]
    for path, closed in runs:
        g = dict(f, over=None, path=[list(p) for p in path], closed=closed); W = _wall_plan(g, job); W['y'] = y; W['round'] = bool((z.data.get('W') or {}).get('round')); m.add(wall_mesh(W, _skins(job, k), R, k['inset_m'] < 0)); _tell(job, W, 'wall', k, bottom=k['inset_m'] < 0, smooth=50.0, open=[] if k['inset_m'] < 0 else ['foot'])
    if len(runs) > 1: job.said['data'].pop('W')
    job.solid(rests_on=[k['over']]); return G.crease(m, k['smooth_deg'] or 50.0)


@shape('arch', 'an arch or a row of them that stands free: arcade, gate, bridge. Runs along +X from its pivot, thick toward -Z. The top may be humped, and may carry two parapets', {
    'spans': ('int', 1, 'how many openings'), 'span_m': ('num', 2.4, 'clear width of each'), 'height_m': ('num', 3.4, 'to its top, at the ends'), 'clear_m': ('num', 2.6, 'clear height of each'), 'spring_m': ('num', 0, 'the foot of the openings, over the piece\'s: 0, or the top of the piers of a bridge'),
    'head': (G.HEADS, 'round', ''), 'rise_m': ('num', None, ''), 'arc': ('int', 6, 'edges of a head'), 'foils': ('int', 5, ''), 'pier_m': ('num', 0.6, 'between two'), 'end_m': ('num', None, 'beside the outer two (default: as pier_m)'), 'thick_m': ('num', 0.5, 'or the width of a bridge'),
    'hump_m': ('num', 0, 'the middle of the top higher by this'), 'middle': ('num', 1, 'the middle opening wider and higher than the outer ones by this much, those between in step: 1.4'), 'foot_m': ('num', 0, 'under 0: piers go on into the ground or water'),
    'parapet_m': ('vec2', None, '[height, thickness] along both edges'), 'top_material': ('material', None, 'the deck'), 'inside': ('material', None, 'the other side (default: the same)'), 'reveal': ('material', None, 'under the arches'), 'parapet_material': ('material', None, ''), 'coping': ('material', None, 'top of the parapets'), 'smooth_deg': _SMOOTH},
    role='arch', faults=lambda k: [] if min(k['spans'], k['span_m'], k['height_m'], k['pier_m'], k['thick_m'], k['clear_m']) > 0 and 1 <= k['spans'] <= 24 and k['middle'] >= 1 and (k['parapet_m'] is None or 0 < k['parapet_m'][1] < k['thick_m'] / 2 and k['parapet_m'][0] > 0) else ['sizes over 0, 1 to 24 spans, middle 1 or more, parapets thinner than half the width'],
    sockets=lambda k: ['arch'])
def _arch(k, R, job):
    n, e = k['spans'], k['pier_m'] if k['end_m'] is None else k['end_m']; big = [1 + (k['middle'] - 1) * (1 - abs(2 * i - n + 1) / max(1.0, n - 1.0)) if n > 1 else k['middle'] for i in range(n)]; x = e; os = []; low = min(k['foot_m'], 0.0) if k['spring_m'] <= 0 else k['spring_m']
    for g in big: os.append({'side': 0, 'at_m': x, 'size_m': [k['span_m'] * g, k['clear_m'] * g + max(0.0, -low)], 'sill_m': low, 'head': k['head'], 'rise_m': k['rise_m'] and k['rise_m'] * g, 'arc': k['arc'], 'foils': k['foils'], 'socket': 'arch'}); x += k['span_m'] * g + k['pier_m']
    L = x - k['pier_m'] + e; H, h = k['height_m'], k['hump_m']; c = max(4, 2 * n) if h else 1; top = [[L * i / c, H + h * (1 - (2 * i / c - 1) ** 2)] for i in range(c + 1)]; err = _opening_faults(os)
    if err: raise _bad(['%s: %s' % (job.p['id'], x) for x in err])
    f = dict(path=[[0, 0], [L, 0]], closed=False, thick_m=k['thick_m'], height_m=H, top_thick_m=None, batter='outer', foot_m=k['foot_m'], openings=os, crest=None, top=[top]); W = _wall_plan(f, job); m = wall_mesh(W, _skins(job, k), R); steep = 0.0
    if k['parapet_m']:
        ph, pt = k['parapet_m']; g = dict(k, material=k['parapet_material'] or k['material'], inside=None, top_material=k['coping'], reveal=None); W2 = lambda p: _wall_plan(dict(f, path=p, thick_m=pt, openings=[], top=[[[a, b + ph] for a, b in top]], low=[top]), job); s2 = {x: (job.skin('coping') if x == 'top' and k['coping'] else job.skin('parapet_material') or job.skin()) for x in ('out', 'in', 'top', 'end', 'low', 'jamb')}
        for p in ([[0, 0], [L, 0]], [[L, -k['thick_m']], [0, -k['thick_m']]]): m.add(wall_mesh(W2(p), lambda x: s2[x], R))
    for a, b in zip(top, top[1:]): job.mark('walk', ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, -k['thick_m'] / 2), scenery.axis_q((0, 0, 1), math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))), (math.dist(a, b), .1, k['thick_m'] - (2 * k['parapet_m'][1] if k['parapet_m'] else 0)))
    _tell(job, W, 'arch', k, open=['foot'] + (['parapet foot'] if k['parapet_m'] else []), smooth=35.0, spans=[k['span_m'] * g for g in big], rise_m=G.rise_of(k['head'], k['span_m'], k['rise_m']), crown_m=min(_cutline(top, 0, a['at_m'] + a['size_m'][0] / 2)[-1][1] - a['sill_m'] - a['size_m'][1] for a in os), pier_m=k['pier_m'], end_m=e, deck=k['thick_m'] >= 1.2)
    return G.crease(m, k['smooth_deg'] or 35.0)


# ------------------------------------------------------------------ roofs
RECT, ROUND = ('gable', 'hip', 'half_hip', 'gablet', 'lean_to'), ('cone', 'dome', 'onion', 'bell')
CURVES = {'onion': [(1, 0), (1.15, .13), (1.2, .27), (1.1, .42), (.8, .58), (.42, .73), (.14, .87), (0, 1)], 'bell': [(1, 0), (.95, .1), (.72, .3), (.47, .46), (.27, .63), (.12, .82), (0, 1)]}


def _slope(k, half, e, thick):
    """the cut through a roof from its eave to its middle: [(metres in from the wall's face, height)]. Skirt first, then the pitch, bent by curve_deg, broken by "break", rolled for thatch"""
    seg, p = [], k['pitch_deg']; at = 0.0
    if k['skirt_m']: seg.append((k['skirt_m'], k['skirt_deg'])); at = k['skirt_m']
    if k['break_at']: seg.append((half * k['break_at'][0], p)); seg.append((half, k['break_at'][1]))
    elif k['curve_deg']: n = k['bands']; seg += [(at + (half - at) * (i + 1) / n, p + k['curve_deg'] * (1 - 2 * i / (n - 1.0))) for i in range(n)]
    else: seg.append((half, p))
    tan = lambda a: math.tan(math.radians(a)); P = [(-e, -e * tan(seg[0][1]))]; d = h = 0.0
    for to, a in seg: h += (to - d) * tan(a); d = to; P.append((d, h))
    if e < 1e-9: P = [(0.0, 0.0)] + P[1:]
    if k['rolls']:
        S = [0.0]
        for a, b in zip(P, P[1:]): S.append(S[-1] + math.dist(a, b))
        def on(s): i = max(i for i in range(len(P) - 1) if S[i] <= s + 1e-9); t = (s - S[i]) / (S[i + 1] - S[i]); a, b = P[i], P[i + 1]; l = math.dist(a, b); return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t), ((a[1] - b[1]) / l, (b[0] - a[0]) / l)
        n = k['rolls']; Q = []
        for i in range(n): (a, _), (b, u) = on(S[-1] * i / n), on(S[-1] * (i + .16) / n); Q += [a, (b[0] + u[0] * k['roll_m'], b[1] + u[1] * k['roll_m'])]
        P = Q + [P[-1]]
    return P


def _at(P, d):
    for a, b in zip(P, P[1:]):
        if d <= b[0] + 1e-9: return a[1] + (b[1] - a[1]) * (d - a[0]) / max(1e-9, b[0] - a[0])
    return P[-1][1]


def _with(P, *ds):
    """the same cut with corners at these places too"""
    for d in ds:
        if P[0][0] < d < P[-1][0] and all(abs(d - p[0]) > 1e-4 for p in P): P = sorted(P + [(d, _at(P, d))])
    return P


def _upto(P, d): return [p for p in P if p[0] < d - 1e-6] + [(d, _at(P, d))] if d < P[-1][0] - 1e-6 else P


def _runs(P):
    S = [0.0]
    for a, b in zip(P, P[1:]): S.append(S[-1] + math.dist(a, b))
    return S


_ROOF = {
    'type': (RECT + ROUND + ('flat',), 'gable', 'gable; hip (all round; on a square: a pyramid); half_hip: clipped gable tips; gablet: a hip with a small gable on top; lean_to; cone: a point over a round or many-sided wall; dome, onion, bell; flat. Barrel: gable with curve_deg 15. '
             'Witch hat: cone with skirt_m. Two pitches: "break". Tent, pagoda eave: curve_deg under 0 and curl_m'),
    'over': ('piece', None, 'the wall under it'), 'size_m': ('vec2', None, 'or: along the ridge, across it, round the pivot'), 'rect': ('nums', None, 'or: [x0, z0, x1, z1], one wing of an L'), 'radius_m': ('num', None, 'or, for the round ones'), 'sides': ('int', 10, 'radius_m: how many'),
    'ridge': (('long', 'short', 'x', 'z'), 'long', 'which way the ridge runs'), 'pitch_deg': ('num', 45, ''), 'height_m': ('num', None, 'dome, onion, bell, cone: over the wall (default: by radius or pitch)'),
    'eave_m': ('num', 0.5, 'out over the wall'), 'verge_m': ('num', 0.35, 'out over the gable'), 'thick_m': ('num', 0.12, '0.12 boards, 0.3 thatch'), 'ends': ('strs', None, 'gable roofs: [at one end, at the other], each gable, hip, half_hip, gablet, open (no wall under it), buried (runs into another roof)'),
    'end_at': ('num', 0.5, 'half_hip, gablet: where it changes, share of the way in'), 'skirt_m': ('num', None, 'a flatter first stretch, this wide inside the wall line'), 'skirt_deg': ('num', 26, ''), 'break_at': ('vec2', None, '[share of the way in, upper pitch]: a gambrel or mansard; pitch_deg is then the lower one'),
    'curve_deg': ('num', 0, 'over 0: steeper at the eave, flatter at the top (barrel); under 0: hollow, flatter at the eave'), 'bands': ('int', 3, 'curve_deg, dome: rows up the slope'), 'rolls': ('int', 0, 'thatch: rolls up the slope, 3 to 5'), 'roll_m': ('num', 0.1, 'how fat'),
    'sag_m': ('num', 0, 'the ridge hangs this low in the middle'), 'lift_m': ('num', 0, 'the ridge kicks up this much at a gable'), 'curl_m': ('num', 0, 'the corners of the eave rise this much'), 'columns': ('int', None, 'cuts along the length (default 1; 4 with sag or lift, 6 with curl)'),
    'cut_m': ('num', None, 'ends this far in: a skirt roof round an upper storey, a drum\'s ring'), 'rib_m': ('num', 0, 'dome, onion: each side bulges out by this: melon ribs'), 'drum_m': ('num', 0, 'dome, onion: an upright ring first'),
    'under': (('soffit', 'full', 'none'), 'soffit', 'soffit: closed under the eaves; full: the whole underside; none: open below'), 'caps': (('all', 'ridge'), 'all', 'ridge_m on the hips too, or only along the ridge'), 'ridge_m': ('num', 0, 'a cap of tiles or a pole this wide over ridge and hips'), 'gable_openings': ('list', [], '[Opening] in the gables, at_m from their left; side 0 or 1. The gable then has thickness'), 'gable_thick_m': ('num', 0.2, ''),
    'parapet_m': ('num', 0, 'flat: a low wall round it'), 'parapet_thick_m': ('num', 0.3, ''), 'crest': ('dict', None, 'flat: battlements on the parapet'), 'gable': ('material', None, 'the gable walls (default: the wall\'s)'), 'gable_pane': ('material', None, 'fills the gable openings'), 'edge': ('material', None, 'eave and verge'), 'soffit': ('material', None, 'the underside'),
    'clear': ('strs', [], 'over: ids of openings under the eave: over each the eave is cut back, so that the game camera sees the door. Along the ridge only: the ends of a hip roof keep theirs'), 'clear_m': ('num', 0.06, 'what is left of the eave there'), 'clear_side_m': ('num', 0.25, 'the cut goes this far beyond the opening on each side, then slants out to the full eave'),
    'ridge_material': ('material', None, ''), 'parapet_material': ('material', None, ''), 'smooth_deg': _SMOOTH}


def _roof_faults(k):
    t = k['type']; out = []; where = [x for x in ('over', 'size_m', 'rect', 'radius_m') if k[x] is not None]
    if len(where) != 1: out.append('one of over, size_m, rect and radius_m')
    elif t in RECT and where[0] == 'radius_m' or t in ROUND and where[0] in ('size_m', 'rect'): out.append('%s: a %s roof takes %s' % (where[0], t, 'over, size_m or rect' if t in RECT else 'over or radius_m'))
    if k['rect'] and (len(k['rect']) != 4 or k['rect'][0] >= k['rect'][2] or k['rect'][1] >= k['rect'][3]) or k['size_m'] and min(k['size_m']) <= 0 or (k['radius_m'] or 1) <= 0: out.append('rect: [x0, z0, x1, z1] with x1 > x0 and z1 > z0; size_m and radius_m over 0')
    if not 3 <= k['pitch_deg'] + min(0, k['curve_deg']) or k['pitch_deg'] + abs(k['curve_deg']) > 82: out.append('pitch_deg with curve_deg: 3 to 82')
    if k['ends'] is not None and (t == 'lean_to' or t not in RECT or len(k['ends']) != 2 or any(e not in ('gable', 'hip', 'half_hip', 'gablet', 'open', 'buried') for e in k['ends'])): out.append('ends: two of gable, hip, half_hip, gablet, open, buried, on a gable or hip roof')
    if k['break_at'] and not (0 < k['break_at'][0] < 1 and 0 < k['break_at'][1] < 85): out.append('break_at: [share between 0 and 1, degrees]')
    if min(k['eave_m'], k['verge_m'], k['roll_m'], k['drum_m'], k['parapet_m'], k['rib_m'], k['ridge_m']) < 0 or k['thick_m'] <= 0 or not 1 <= (k['columns'] or 1) <= 24 or not 2 <= k['bands'] <= 12 or not 0 <= k['rolls'] <= 10 or not 3 <= k['sides'] <= 32 or not .1 <= k['end_at'] <= .9: out.append('sizes 0 or more, thick_m over 0, columns 1 to 24, bands 2 to 12, rolls 0 to 10, sides 3 to 32, end_at 0.1 to 0.9')
    if k['crest'] is not None: scenery._check(CREST, k['crest'], 'crest', out)
    if k['clear'] and (not k['over'] or t not in RECT or not 0 <= k['clear_m'] < k['eave_m'] or k['clear_side_m'] < .05): out.append('clear: on a gable, hip or lean-to roof with "over"; clear_m from 0 to under eave_m, clear_side_m 0.05 or more')
    return out + _opening_faults(k['gable_openings'], 'gable_openings')


@shape('roof', 'a roof over an earlier wall, or over a size: gable, hip, lean-to, cone, dome, onion, flat and what they become with skirt, break, curve, curl, sag and rolls. Has an edge and a soffit, and brings its gables, so it hides as one', _ROOF, role='roof', faults=_roof_faults, sockets=lambda k: ['gable_window'] if k.get('gable_openings') else [])
def _roof(k, R, job):
    t = k['type']; host, P, y = _under(job) if k['over'] else (None, None, 0.0); m = scenery.Mesh()
    if t == 'flat': _flat_roof(k, R, job, m, P, y)
    elif t in ROUND: _round_roof(k, R, job, m, P, y)
    else: _rect_roof(k, R, job, m, P, y, host)
    if host: job.solid(rests_on=[k['over']])
    return G.crease(m, k['smooth_deg'] or (50.0 if t in ROUND else 35.0))


def _box_of(k, P):
    """(middle, along the ridge, toward the front, half along, half across)"""
    if P is None:
        x0, z0, x1, z1 = k['rect'] or (-k['size_m'][0] / 2, -k['size_m'][1] / 2, k['size_m'][0] / 2, k['size_m'][1] / 2); P = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
        if k['size_m'] and k['ridge'] == 'long': k = dict(k, ridge='x')
    a, b = max(zip(P, P[1:] + P[:1]), key=lambda e: round(math.dist(*e), 6)); u = G._dir(a, b); u = u if u[0] > 1e-9 or abs(u[0]) <= 1e-9 and u[1] > 0 else (-u[0], -u[1]); v = (-u[1], u[0]); U, V = [[p[0] * w[0] + p[1] * w[1] for p in P] for w in (u, v)]; hu, hv = (max(U) - min(U)) / 2, (max(V) - min(V)) / 2; c0, c1 = (max(U) + min(U)) / 2, (max(V) + min(V)) / 2
    c = (u[0] * c0 + v[0] * c1, u[1] * c0 + v[1] * c1); turn = {'long': hv > hu + 1e-6, 'short': hu >= hv - 1e-6, 'x': abs(v[0]) > abs(u[0]), 'z': abs(v[1]) > abs(u[1])}[k['ridge']]
    return (c, (v[0], v[1]) if v[0] >= 0 else (-v[0], -v[1]), hv, hu) if turn else (c, u, hu, hv)


def _rect_roof(k, R, job, m, P, y0, host):
    c, ax, hl, hw = _box_of(k, P); bz = (-ax[1], ax[0]); lean = k['type'] == 'lean_to'; e, tv = k['eave_m'], k['thick_m'] / math.cos(math.radians(min(70.0, k['pitch_deg']))); far = 2 * hw if lean else hw
    ends = k['ends'] or [{'gable': 'gable', 'lean_to': 'gable'}.get(k['type'], k['type'])] * 2; vg = [0.0 if q == 'buried' else k['verge_m'] for q in ends]; d1 = far * k['end_at']; cut = min(k['cut_m'] or 1e9, far); half = [q == 'half_hip' for q in ends]
    if min(hl * 2, far) < .2: raise _bad('%s: nothing to cover' % job.p['id'])
    prof = _slope(k, far, e, tv); prof = _with(prof, *([d1] if {'half_hip', 'gablet'} & set(ends) else [])); prof = _upto(prof, cut); prof = _with(prof, .6) if k['clear'] and not any(.4 <= p[0] <= 1.0 for p in prof[:-1]) else prof; run = _runs(prof); H = lambda d: _at(prof, d); top = prof[-1][0]
    def into(i, d): q = ends[i]; return -vg[i] if q in ('gable', 'open', 'buried') or half[i] and d <= d1 else d - d1 - vg[i] if half[i] else min(d, d1) if q == 'gablet' else d
    if 2 * hl - into(0, top) - into(1, top) < -1e-6: raise _bad('%s: its hips are longer than the roof: turn the ridge the other way' % job.p['id'])
    kick = [k['lift_m'] if q in ('gable', 'open', 'half_hip') else 0.0 for q in ends]; n = k['columns'] or (6 if k['curl_m'] else 4 if k['sag_m'] or any(kick) else 1)
    w = lambda d: max(0.0, min(1.0, (d + e) / (far + e))); curl = lambda v, d: k['curl_m'] * abs(v) ** 3 * max(0.0, 1 - (d + e) / (.75 * far + e)) ** 1.5
    x0, x1 = (lambda d: -hl + into(0, d)), (lambda d: hl - into(1, d))
    def Y(d, x):
        a, b = x0(d), x1(d); u = 0.0 if b - a < 1e-6 else 2 * (x - a) / (b - a) - 1; u = max(-1.0, min(1.0, u)); return y0 + tv + H(d) - k['sag_m'] * (1 - u * u) * w(d) + kick[u > 0] * u * u * w(d) + (curl(u, d) if ends[u > 0] != 'buried' else 0.0)
    pt = lambda x, y, z: (c[0] + ax[0] * x + bz[0] * z, y, c[1] + ax[1] * x + bz[1] * z); A3, B3 = (ax[0], 0.0, ax[1]), (bz[0], 0.0, bz[1]); zf = lambda d: hw - d
    skin, edge, sof = job.skin(), job.skin('edge') or job.skin(), job.skin('soffit') or _plain(job, 'edge'); th = k['thick_m']; F = [i / float(n) for i in range(n + 1)]; ds = [p[0] for p in prof]; din = min(.08, top); under = k['under']
    walls = [i for i in (0, 1) if ends[i] in ('gable', 'half_hip', 'open')]; plane = [-hl + .06, hl - .06]
    def cols(d, extra):
        a, b = x0(d), x1(d); X = [a + (b - a) * f for f in F]
        if extra: X += [max(a, min(b, plane[i])) for i in walls if vg[i] > 0]
        return sorted(X)
    dc = next((d for d in ds[1:-1] if d >= .4), None); fall = (H(dc) - H(-e)) / (dc + e) if dc else 0.0; lost = _clears(job, k, host, c, ax, bz, hl, lean) if k['clear'] else {1: [], -1: []}
    if k['clear'] and dc is None: raise _bad('%s.clear: the roof is too small for a cut in its eave' % job.p['id'])
    def put(s, d, x):                                            # (d, height, metres it moved up the slope): over a cleared opening the lowest rows are pushed back up the slope
        q = max([min(1.0, max(0.0, 1 - max(a - x, x - b) / .4)) for a, b in lost[s]] or [0.0])
        if not q or d >= dc: return d, Y(d, x), 0.0
        g = (dc - d) * q * (e - k['clear_m']) / (dc + e); return d + g, Y(d, x) + g * fall, g * math.hypot(1, fall)
    def more(X, *S):                                             # its columns; a column of the roof's own right beside one gives way
        E = sorted({round(v, 5) for s in S for a, b in lost[s] for v in (a - .4, a, b, b + .4)}); return sorted([x for i, x in enumerate(X) if i in (0, len(X) - 1) or 'hip' in ends or 'gablet' in ends or not any(abs(x - v) < .12 for v in E) or any(abs(x - v) < 1e-9 for v in plane)] + E)
    bd = sorted(set([p for p in ds] + [x for x in ([din] if e or under == 'full' else []) + [d1 + vg[i] + .06 for i in (0, 1) if half[i]] if ds[0] < x < top])); slopes = [(1, A3)] if lean else [(1, A3), (-1, A3)]
    for s, _ in slopes:
        XU = [more(cols(d, False), s) if lost[s] and d <= dc + 1e-9 else cols(d, False) for d in ds]; at = [[put(s, d, x) for x in X] for d, X in zip(ds, XU)]; up = [[pt(x, h, s * zf(d)) for x, (d, h, _) in zip(X, r)] for X, r in zip(XU, at)]; uv = [[skin.uv(_lv(skin, p, A3), run[j] + g[2]) for p, g in zip(r, at[j])] for j, r in enumerate(up)]
        if lost[s]: j = ds.index(dc); _sheet(m, skin, up[:j + 1], uv[:j + 1], s < 0); _join(m, skin, (XU[j], up[j], uv[j]), (XU[j + 1], up[j + 1], uv[j + 1]), s < 0); _sheet(m, skin, up[j + 1:], uv[j + 1:], s < 0)
        else: _sheet(m, skin, up, uv, s < 0)
        XL = [more(cols(d, True), *((1, -1) if under == 'full' else (s,))) if k['clear'] else cols(d, True) for d in bd]; low = [[put(s, d, x) for x in X] for d, X in zip(bd, XL)]; lo = [[pt(x, h - tv, s * zf(d)) for x, (d, h, _) in zip(X, r)] for X, r in zip(XL, low)]; rb = [_run_at(prof, run, d) for d in bd]
        if under != 'none':
            keep = (lambda j, i: True) if under == 'full' else (lambda j, i: (e > 0 and bd[j + 1] <= din + 1e-6) or any((XL[j][i + 1] <= plane[0] + 1e-6 and XL[j + 1][i + 1] <= plane[0] + 1e-6) if q == 0 else (XL[j][i] >= plane[1] - 1e-6 and XL[j + 1][i] >= plane[1] - 1e-6) for q in walls if vg[q] > 0))
            _sheet(m, sof, lo, [[sof.uv(_lv(sof, p, A3), rb[j] + g[2]) for p, g in zip(r, low[j])] for j, r in enumerate(lo)], s > 0, keep)
        order = lambda C: C if s > 0 else C[::-1]; xs = lambda C: [s * _lv(edge, p, A3) for p in C]
        a, b = order(lo[0]), order(up[0]); _zip(m, edge, a, b, R, xs(a), xs(b), th)
        for i in (0, 1):                                         # the slanting edge at a gable, seen from that end
            if ends[i] in ('buried', 'hip'): continue
            pick = lambda D, d: (d <= d1 + 1e-6 if half[i] else d >= d1 - 1e-6 if ends[i] == 'gablet' else True); col = 0 if i == 0 else -1; ja, jb = [j for j, d in enumerate(bd) if pick(bd, d)], [j for j, d in enumerate(ds) if pick(ds, d)]
            if len(ja) < 2: continue
            a, b = [lo[j][col] for j in ja], [up[j][col] for j in jb]; ta, tb = [rb[j] for j in ja], [run[j] for j in jb]
            if (i == 1) != (s > 0): a, b, ta, tb = a[::-1], b[::-1], [-x for x in ta[::-1]], [-x for x in tb[::-1]]
            _zip(m, edge, a, b, R, ta, tb, th)
    if lean:                                                     # its high edge
        X = cols(top, False); a = [pt(x, Y(top, x) - tv, zf(top)) for x in cols(top, True)][::-1]; b = [pt(x, Y(top, x), zf(top)) for x in X][::-1]; _zip(m, edge, a, b, R, [-_lv(edge, p, A3) for p in a], [-_lv(edge, p, A3) for p in b], th)
    for i in (0, 1):                                             # hips and half hips
        if ends[i] not in ('hip', 'half_hip', 'gablet'): continue
        s = 1 if i else -1; D = [d for d in ds if (d >= d1 - 1e-6 if half[i] else d <= d1 + 1e-6 if ends[i] == 'gablet' else True)]; xe = lambda d: x1(d) if i else x0(d); nz = n if k['curl_m'] else 1
        def row(d, dy): return [pt(xe(d), Y(d, xe(d)) - (curl(1, d) - curl(1 - 2 * f, d)) - dy, s * zf(d) * (1 - 2 * f)) for f in (q / float(nz) for q in range(nz + 1))]
        up = [row(d, 0.0) for d in D]; B_ = _mul(B3, -s); _sheet(m, skin, up, [[skin.uv(_lv(skin, p, B_), _run_at(prof, run, d)) for p in r] for d, r in zip(D, up)]); lim = min(top, d1 + vg[i] + .06) if half[i] else din; Bd = [d for d in bd if D[0] - 1e-6 <= d <= (D[-1] if under == 'full' else lim) + 1e-6]
        lo = [row(d, tv) for d in Bd] if Bd else [row(D[0], tv)]
        if under != 'none' and (e > 0 or half[i] or under == 'full'): _sheet(m, sof, lo, [[sof.uv(_lv(sof, p, B_), _run_at(prof, run, d)) for p in r] for d, r in zip(Bd, lo)], True)
        a = [_lv(edge, p, B_) for p in lo[0]]; _zip(m, edge, lo[0], up[0], R, a, a, th)
    W = None; gs = job.skin('gable') or (_borrow(job, host.k['material']) if host else None) or skin
    for i in (0, 1):                                             # the gable walls, up into the middle of the roof's thickness
        if ends[i] not in ('gable', 'half_hip', 'gablet'): continue
        s = 1 if i else -1; x = s * (hl if ends[i] != 'gablet' else hl - d1 - .02); lo_, hi_ = (d1, top) if ends[i] == 'gablet' else (0.0, min(top, d1 + vg[i]) if half[i] else top); D = [d for d in [lo_] + [d for d in ds if lo_ + 1e-6 < d < hi_ - 1e-6] + [hi_]]; edge_y = lambda d: Y(d, x) - .5 * tv
        side = [(zf(d), edge_y(d)) for d in D]; base = y0 if ends[i] != 'gablet' else y0 + H(d1)
        line = side + ([(-z, h) for z, h in side[::-1]][(1 if abs(side[-1][0]) < 1e-6 else 0):] if not lean else [])
        mine = [o for o in k['gable_openings'] if (o.get('side') or 0) == i]; low = [(line[-1][0], base)] if line[-1][1] > base + 1e-6 else []; low2 = [(line[0][0], base)] if line[0][1] > base + 1e-6 else []
        Q = [(-s * z, h) for z, h in low2 + line + low]; Q = Q[::-1] if G.area(Q) < 0 else Q; n3 = _mul(A3, s); at = lambda a, b, z: _add(pt(x, b, -s * a), _mul(n3, z))
        if not mine: T = G.triangulate(Q, list(range(len(Q)))); _face(m, gs, [at(a, b, 0) for a, b in Q], T, n3, False, R); continue
        g0 = min(q[0] for q in Q); hs = []
        for o in mine:
            o = scenery._fill(OPENING, dict(o, side=None)); X = (max(q[0] for q in Q) - g0) / 2 - o['size_m'][0] / 2 if o['at_m'] is None else o['at_m']; q, _ = _outline(o, X + g0); q = [(a, b + base) for a, b in q]
            if any(not G.in_poly(Q, p) for p in q): raise _bad('%s: a gable opening reaches out of the gable: lower, smaller or nearer to the middle' % job.p['id'])
            hs.append(q); pane = job.skin('gable_pane'); (_prism(m, q, at, -.45 * k['gable_thick_m'], -.55 * k['gable_thick_m'], pane, pane, R, skip=set(range(len(q)))) if pane else None); job.socket(o['socket'] or 'gable_window', at(X + g0 + o['size_m'][0] / 2, base + o['sill_m'], 0), out=n3, piece=job.p['id'], width_m=o['size_m'][0], height_m=o['size_m'][1], thick_m=k['gable_thick_m'])
        _prism(m, Q, at, 0.0, -k['gable_thick_m'], gs, gs, R, hs, skip=set(range(len(Q))))
    if k['ridge_m']:
        rs = _ridge(job, edge, k['ridge_m']); L = [[pt(x, Y(top, x), zf(top)) for x in cols(top, False)]] if x1(top) - x0(top) > .05 and not lean and k['cut_m'] is None else []
        for i in (0, 1):
            if L and ends[i] == 'gablet' and len(L[0]) > 1:                          # its end stands clear of the edge of the covering
                a, b = L[0][-1 if i else 0], L[0][-2 if i else 1]; q = .02 / math.dist(a, b); L[0][-1 if i else 0] = tuple(u + (u - v) * q for u, v in zip(a, b))
            D = [d for d in ds if ends[i] == 'hip' or half[i] and d >= d1 - 1e-6 or ends[i] == 'gablet' and d <= d1 + 1e-6]
            if len(D) > 1 and k['caps'] == 'all': L += [[pt(x1(d) if i else x0(d), Y(d, x1(d) if i else x0(d)), s * zf(d)) for d in D] for s in (1, -1)]
        for l in L: _cap(m, rs, l, k['ridge_m'], R)
    hi = max(p[1] for p in m.P); opened = ([] if under == 'full' and k['cut_m'] is None else ['under']) + (['top'] if k['cut_m'] else [])
    job.solid(thick_m=th, data=dict(part='roof', type=k['type'], covering=job.p['material'], pitch_deg=k['pitch_deg'], span_m=2 * hw, length_m=2 * hl, eave_m=e, verge_m=k['verge_m'], ridge_m=job.place((0, hi, 0))[1], foot_m=job.place((0, y0, 0))[1], top_m=job.place((0, hi, 0))[1], ends=ends, open=opened + ['gable foot and back'] * any(q in ('gable', 'half_hip', 'gablet') for q in ends),
              path=[list(job.place(pt(a * hl, y0, b * hw)))[::2] for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], closed=True))


def _clears(job, k, host, c, ax, bz, hl, lean):
    """{1: [(from, to)], -1: [...]}: along the ridge, where the eaves of the front and the back slope give way to the openings named in "clear" """
    out = {1: [], -1: []}; ids = [o['id'] for o in host.data['openings']]
    for n in k['clear']:
        if n not in ids: raise _bad('%s.clear: %s has no opening %r (have: %s)' % (job.p['id'], host.id, n, ', '.join(dict.fromkeys(ids)) or 'none'))
    for o in host.data['openings']:
        if o['id'] not in k['clear']: continue
        p = job.local(o['at']); q = _sub(job.local(_add(o['at'], o['out'])), p); s = q[0] * bz[0] + q[2] * bz[1]; x = (p[0] - c[0]) * ax[0] + (p[2] - c[1]) * ax[1]; r = o['width_m'] / 2 + k['clear_side_m']
        if abs(s) < .7 or lean and s < 0: continue               # under a gable: nothing hides it
        x0, x1 = max(-hl + .45, x - r), min(hl - .45, x + r)
        if x1 - x0 < o['width_m'] / 2: raise _bad('%s.clear: opening %r is too near to the corner' % (job.p['id'], o['id']))
        out[1 if s > 0 else -1].append((x0, x1))
    for s in out:                                                # neighbours whose slants would meet share one cut
        L = sorted(out[s]); out[s] = []
        for a, b in L:
            if out[s] and a - out[s][-1][1] < .95: out[s][-1] = (out[s][-1][0], max(b, out[s][-1][1]))
            else: out[s].append((a, b))
    return out


def _join(m, skin, A, B, flip):
    """a strip between two rows whose corners don't stand over each other; a row: (places along it, points, picture coordinates)"""
    i = j = 0; (a, P, U), (b, Q, V) = A, B; was = m._pen; m._pen = (skin.name, was[1]); I, J = [m.v(p, UP, u) for p, u in zip(P, U)], [m.v(p, UP, u) for p, u in zip(Q, V)]
    while i < len(a) - 1 or j < len(b) - 1:
        if j == len(b) - 1 or i < len(a) - 1 and a[i + 1] + a[i] <= b[j + 1] + b[j] + 1e-9: t = (I[i], I[i + 1], J[j]); i += 1
        else: t = (I[i], J[j + 1], J[j]); j += 1
        if _len(_cross(_sub(m.P[t[1]], m.P[t[0]]), _sub(m.P[t[2]], m.P[t[0]]))) > 1e-9: m.tri(*((t[0], t[2], t[1]) if flip else t), skin.cut)
    m._pen = was


def _run_at(P, S, d):
    for i in range(len(P) - 1):
        if d <= P[i + 1][0] + 1e-9: return S[i] + (S[i + 1] - S[i]) * (d - P[i][0]) / max(1e-9, P[i + 1][0] - P[i][0])
    return S[-1]


def _borrow(job, ref): return scn_materials.Skin(ref, job.d['materials'][scn_materials.split(ref)[0]], job.at, job.q)


def _plain(job, key): x = job.skin(key); return x if x and not x.band else job.skin()


def _ridge(job, edge, w): return job.skin('ridge_material') or (edge if not edge.band or edge.height >= .8 * w else job.skin())            # the eave's band may be too low for it


def _cap(m, skin, line, w, R):
    """a ridge cap: three faces along a line, closed at its ends"""
    S = [(-w / 2, -.35 * w), (-.3 * w, .42 * w), (.3 * w, .42 * w), (w / 2, -.35 * w)]; ring = []; a = [0.0]
    for p, q in zip(line, line[1:]): a.append(a[-1] + math.dist(p, q))
    for i, p in enumerate(line): d = _norm(_sub(line[min(i + 1, len(line) - 1)], line[max(0, i - 1)])); r = _norm(_cross(d, UP)); u = _cross(r, d); ring.append([_add(p, _add(_mul(r, x), _mul(u, y))) for x, y in S])
    l = _len(_sub(ring[0][1], ring[0][0])); W = [0.0, l, l + .6 * w, 2 * l + .6 * w]; whole = not skin.band or W[-1] <= skin.height; W = W if whole else [0.0] * 4; bs = [skin.slice(R, W[-1]) if skin.grain else 0.0] * 3 if whole else [skin.slice(R, x) for x in (l, .6 * w, l)]; b0 = bs[0]
    for i in range(len(line) - 1):
        for j in range(3): Q = [ring[i][j], ring[i][j + 1], ring[i + 1][j + 1], ring[i + 1][j]]; m.face(Q, skin, [skin.along(a[i + x], bs[j] + (W[j + z] if whole else z * (.6 * w if j == 1 else l))) for x, z in ((0, 0), (0, 1), (1, 1), (1, 0))])
    for r, f in ((ring[0], 1), (ring[-1], -1)): Q = r[::-f]; m.face(Q, skin, [skin.along(S[j][0] + w, S[j][1] + .35 * w) for j in ((0, 1, 2, 3) if f < 0 else (3, 2, 1, 0))])


def _round_roof(k, R, job, m, P, y0):
    t = k['type']; P = P or [(k['radius_m'] * math.cos(a), k['radius_m'] * math.sin(a)) for a in _ring(k['radius_m'], k['sides'])]; P = P[::-1] if G.area(P) > 0 else list(P); n = len(P); c = (sum(p[0] for p in P) / n, sum(p[1] for p in P) / n); Rc = max(math.dist(p, c) for p in P)
    ap = min(abs(G.turn2(c, a, b)) / math.dist(a, b) for a, b in zip(P, P[1:] + P[:1]))
    if ap < .2 * Rc: raise _bad('%s: a %s roof needs a wall that goes round its middle; for an L or a long hall use gable or hip' % (job.p['id'], t))
    e = k['eave_m']; th = k['thick_m']; tv = th / math.cos(math.radians(min(70.0, k['pitch_deg']))) if t == 'cone' else th
    if t == 'cone':
        prof = _slope(k, ap, e, tv); f = 1.0
        if k['height_m']: f = k['height_m'] / prof[-1][1]
        prof = [(1 - d / ap, h * f) for d, h in prof]
    else:
        H = k['height_m'] or {'dome': Rc, 'onion': 1.75 * Rc, 'bell': 1.9 * Rc}[t]
        if t == 'dome':
            b = max(3, k['bands']) if k['bands'] != 3 else 4; r = max(Rc, (Rc * Rc + H * H) / (2 * H)); a0 = math.asin(min(1.0, Rc / r)) if H < Rc else math.pi / 2; f = 1.0 if H < Rc else H / Rc; q = [(r * math.sin(a0 * (1 - i / float(b))) / Rc, (r * math.cos(a0 * (1 - i / float(b))) - (r - H if H < Rc else 0)) * f) for i in range(b + 1)]; q[0], q[-1] = (1.0, 0.0), (0.0, H)
        else: q = [(a, b * H) for a, b in CURVES[t]]
        prof = ([(1 + e / Rc, 0.0)] if e else []) + ([(1.0, 0.0)] if k['drum_m'] and not e else []) + [(a, b + k['drum_m']) for a, b in q]
        if e and not k['drum_m']: prof = [(1 + e / Rc, -.15 * e)] + prof[1:]
    if k['cut_m']: r1 = 1 - k['cut_m'] / ap; j = next(j for j in range(len(prof) - 1) if prof[j + 1][0] < r1 and prof[j][0] >= r1) if prof[-1][0] < r1 else len(prof) - 2; a, b = prof[j], prof[j + 1]; f = (a[0] - r1) / max(1e-9, a[0] - b[0]); prof = prof[:j + 1] + [(r1, a[1] + (b[1] - a[1]) * f)]
    nc = k['columns'] or (4 if k['curl_m'] else 2 if k['rib_m'] else 1); run = _runs([(a * ap, b) for a, b in prof]); skin, edge = job.skin(), job.skin('edge') or job.skin(); sof = job.skin('soffit') or _plain(job, 'edge'); r0 = prof[0][0]; hi = prof[-1][1]
    def pt(i, u, r, y, dy=0.0):
        a, b = P[i], P[(i + 1) % n]; q = (a[0] + (b[0] - a[0]) * (u + 1) / 2, a[1] + (b[1] - a[1]) * (u + 1) / 2); s = r * (1 + (k['rib_m'] / Rc * (1 - u * u) if y > k['drum_m'] - 1e-6 or not k['drum_m'] else 0)); return (c[0] + (q[0] - c[0]) * s, y0 + tv * (t == 'cone') + y - dy + k['curl_m'] * abs(u) ** 3 * max(0.0, 1 - (r0 - r) / .75) ** 1.5, c[1] + (q[1] - c[1]) * s)
    U = [2 * i / float(nc) - 1 for i in range(nc + 1)]; S = 0.0; full = k['under'] == 'full'; brim = e > 0 or full; Pb = [prof[0], (1 - .08 / ap, None)] if not full else prof
    if not full: Pb[1] = (Pb[1][0], next((a[1] + (b[1] - a[1]) * (a[0] - Pb[1][0]) / max(1e-9, a[0] - b[0]) for a, b in zip(prof, prof[1:]) if b[0] <= Pb[1][0] <= a[0]), 0.0))
    if not full and k['drum_m']: Pb[1] = (Pb[1][0], 0.0)
    dy = tv if t == 'cone' else th; rim = brim or t == 'cone'
    for i in range(n):
        a, b = P[i], P[(i + 1) % n]; L = math.dist(a, b); d = ((b[0] - a[0]) / L, 0.0, (b[1] - a[1]) / L); mid = ((a[0] + b[0]) / 2, 0.0, (a[1] + b[1]) / 2)
        lat = lambda p: S + L / 2 + _dot(_sub(p, mid), d); rows = [[pt(i, u, r, h) for u in U] for r, h in prof]; _sheet(m, skin, rows, [[skin.uv(lat(p), run[j]) for p in r] for j, r in enumerate(rows)])
        lo = [[pt(i, u, r, h, dy) for u in U] for r, h in Pb]
        if rim:
            if k['under'] != 'none': _sheet(m, sof, lo, [[sof.uv(lat(p), .3 * j if not full else run[j]) for p in r] for j, r in enumerate(lo)], True)
            _zip(m, edge, lo[0], rows[0], R, [lat(p) for p in lo[0]], [lat(p) for p in rows[0]], th)
        if k['ridge_m'] and t == 'cone' and n <= 12: _cap(m, _ridge(job, edge, k['ridge_m']), [pt(i, -1.0, r, h) for r, h in (prof if prof[-1][0] > 1e-6 else prof[:-1] + [(.02, hi)])], k['ridge_m'], R)
        S += L
    top = job.place((c[0], y0 + tv * (t == 'cone') + hi, c[1])); job.solid(thick_m=th, data=dict(part='roof' if t == 'cone' else 'dome', type=t, covering=job.p['material'], pitch_deg=k['pitch_deg'] if t == 'cone' else None, span_m=2 * ap, eave_m=e, foot_m=job.place((0, y0, 0))[1], top_m=top[1], tip=list(top), open=[] if full else ['under'], path=[list(job.place((p[0], y0, p[1])))[::2] for p in P], closed=True))


def _flat_roof(k, R, job, m, P, y0):
    if P is None: P = [(k['radius_m'] * math.cos(a), k['radius_m'] * math.sin(a)) for a in _ring(k['radius_m'], k['sides'])] if k['radius_m'] else (lambda x0, z0, x1, z1: [(x0, z0), (x1, z0), (x1, z1), (x0, z1)])(*(k['rect'] or (-k['size_m'][0] / 2, -k['size_m'][1] / 2, k['size_m'][0] / 2, k['size_m'][1] / 2)))
    skin, edge = job.skin(), job.skin('edge') or job.skin(); th = k['thick_m']; e = k['eave_m']; Q = _inset(P, -e); out = [[x, z] for x, z in Q]; ph = k['parapet_m']; in_ = _inset(Q, k['parapet_thick_m']) if ph else Q; op = ['under'] if not e and k['under'] != 'full' else []
    _slab_mesh(m, Q, [], y0 + th, th, skin if not ph else None, edge, (job.skin('soffit') or _plain(job, 'edge')) if not op else None, R, top_path=in_)
    if ph:
        g = scenery._fill(_WALL, dict(path=out, closed=True, height_m=ph, thick_m=k['parapet_thick_m'], crest=k['crest'])); W = _wall_plan(g, job); W['y'] = y0 + th; ps = job.skin('parapet_material') or edge; m.add(wall_mesh(W, lambda x: ps, R)); A = [(x, z) for x, z in in_]; T = G.triangulate(*_ccw(A)); _level(m, skin, A, T, y0 + th)
    path = [list(job.place((x, 0, z)))[::2] for x, z in P]; job.mark('walk', (0, y0 + th, 0), polygon=[list(job.place((x, 0, z)))[::2] for x, z in in_])
    job.solid(thick_m=th, data=dict(part='slab', type='flat', eave_m=e, foot_m=job.place((0, y0, 0))[1], top_m=job.place((0, y0 + th, 0))[1], high_m=job.place((0, y0 + th + ph, 0))[1], path=[list(job.place((x, 0, z)))[::2] for x, z in Q], closed=True, open=op + (['parapet foot'] if ph else []), parapet_m=ph, covers=path))


# ------------------------------------------------------------------ floors, vaults
def _ccw(Q, holes=()):
    """for triangulate(): the outline and its holes as index loops, seen from above with z downward (x right, -z up)"""
    P = [(x, -z) for x, z in list(Q) + [p for h in holes for p in h]]; o = list(range(len(Q))); o = o if G.area([P[i] for i in o]) > 0 else o[::-1]; H = []; k = len(Q)
    for h in holes: l = list(range(k, k + len(h))); H.append(l if G.area([P[i] for i in l]) < 0 else l[::-1]); k += len(h)
    return P, o, H


def _level(m, skin, P, T, y, down=False, turn=False):
    if skin.band: _face(m, skin, [(x, y, z) for x, z in P], T, (0.0, -1.0 if down else 1.0, 0.0), down, lambda a, b: a); return
    def uv(p, i): a, b = _lv(skin, p, (1.0, 0.0, 0.0)), _lv(skin, p, (0.0, 0.0, -1.0)); return skin.uv(b, a) if turn else skin.uv(a, b)
    _poly(m, skin, [(x, y, z) for x, z in P], T, uv, down)


def _slab_mesh(m, Q, holes, y, th, top, rim, under, R, turn=False, top_path=None):
    P, o, H = _ccw(Q, holes); A = list(Q) + [p for h in holes for p in h]; T = G.triangulate(P, o, H)
    if top: _level(m, top, A, T, y, turn=turn)
    if under: _level(m, under, A, T, y - th, True, turn)
    if rim:
        for l in [o] + H:
            for i, j in zip(l, l[1:] + l[:1]): a, b = A[i], A[j]; d = G._dir(a, b); _strip(m, rim, [(a[0], y - th, a[1]), (b[0], y - th, b[1]), (b[0], y, b[1]), (a[0], y, a[1])], (d[0], 0.0, d[1]), UP, R)


@shape('slab', 'a floor, deck, paving or ceiling: any outline with holes, its top at the pivot\'s height and its thickness below. "over" lays it inside a wall, from inner face to inner face', dict({x: _PATH[x] for x in ('path', 'round_m', 'sides')}, **{
    'size_m': ('vec2', None, 'or a rectangle round the pivot'), 'inside': ('piece', None, 'or the room inside an earlier wall; level_m counts from that wall\'s foot line'), 'level_m': ('num', 0, 'inside: the floor\'s height'), 'let_in_m': ('num', 0.02, 'inside: how far its edge goes into the wall'),
    'thick_m': ('num', 0.12, ''), 'holes': ('list', [], '[[[x, z], ...]]: stair wells, hatches, an open eye'), 'bottom': ('bool', None, 'closed below (default: yes when it hangs free)'), 'rim': ('material', None, 'the edges'), 'under': ('material', None, ''), 'turn': ('bool', False, 'boards the other way')}), role='floor',
    faults=lambda k: ([] if sum(k[x] is not None for x in ('path', 'round_m', 'size_m', 'inside')) == 1 else ['one of path, round_m, size_m and inside']) + _path_faults(k, 3, False) + ([] if k['thick_m'] > 0 and (k['size_m'] is None or min(k['size_m']) > 0) else ['thick_m and size_m: over 0'])
    + ['holes[%d]: 3 or more [x, z]' % i for i, h in enumerate(k['holes']) if not isinstance(h, list) or len(h) < 3 or any(not isinstance(p, list) or len(p) != 2 or not all(map(scenery._isnum, p)) for p in h)])
def _slab(k, R, job):
    y = 0.0; rest = None
    if k['inside']:
        z, P, _ = _under(job, 'inside'); D = z.data
        if not D['closed']: raise _bad('%s.inside: %s is an open run' % (job.p['id'], k['inside']))
        y = job.local((0, D['level_m'], 0))[1] + k['level_m']; W = D.get('W') or {}; y -= .012 * any(abs(o['sill'] - k['level_m']) < .01 for w in W.get('sides', ()) for o in w['openings'])                  # never in the plane of a door's sill
        Q = _inset(P, D.get('thick_foot_m', z.thick_m) - W.get('lean_in', 0.0) * k['level_m'] - k['let_in_m']); rest = [k['inside']] if k['level_m'] > .35 else ['ground', k['inside']]
    elif k['size_m']: a, b = k['size_m'][0] / 2, k['size_m'][1] / 2; Q = [(-a, -b), (a, -b), (a, b), (-a, b)]
    else: Q = _get_path(dict(k, over=None, closed=True), job)[0]
    holes = [[tuple(p) for p in h] for h in k['holes']]
    if any(not G.in_poly(Q, p) for h in holes for p in h): raise _bad('%s.holes: outside the floor' % job.p['id'])
    skin = job.skin(); rim = job.skin('rim') or skin; under = job.skin('under') or skin; low = job.place((0, y - k['thick_m'], 0))[1]; bottom = k['bottom'] if k['bottom'] is not None else low > .35; m = scenery.Mesh()
    try: _slab_mesh(m, Q, holes, y, k['thick_m'], skin, None if k['inside'] and not bottom and not holes else rim, under if bottom else None, R, k['turn'])
    except ValueError as x: raise _bad('%s: %s' % (job.p['id'], x))
    X, Z = [p[0] for p in Q], [p[1] for p in Q]; flat = [list(job.place((x, 0, z)))[::2] for x, z in Q]; square = len(Q) == 4 and not holes and abs(abs(G.area([tuple(q) for q in Q])) - (max(X) - min(X)) * (max(Z) - min(Z))) < 1e-4
    if square: job.mark('collide.box', ((max(X) + min(X)) / 2, y - k['thick_m'] / 2, (max(Z) + min(Z)) / 2), size=(max(X) - min(X), k['thick_m'], max(Z) - min(Z)))
    job.mark('walk', ((max(X) + min(X)) / 2, y, (max(Z) + min(Z)) / 2), size=(max(X) - min(X), 0, max(Z) - min(Z)), polygon=flat, holes=[[list(job.place((x, 0, z)))[::2] for x, z in h] for h in holes])
    job.solid(thick_m=k['thick_m'], rests_on=rest, data=dict(part='slab', path=flat, closed=True, holes=k['holes'], foot_m=low, top_m=job.place((0, y, 0))[1], open=[] if bottom else ['under'])); return G.crease(m, 20.0)


@shape('vault', 'a ceiling of stone over a rectangle: barrel (any arch head), groin (two crossing), or pendentive: the four corner pieces between a square room and a round dome. Pivot: the middle, at the springing line; a barrel runs along X', {
    'type': (('barrel', 'groin', 'pendentive'), 'barrel', ''), 'size_m': ('vec2', [4, 4], 'clear length (barrel: along it) and width'), 'head': (tuple(h for h in G.HEADS if h not in ('flat', 'circle', 'multifoil')), 'round', 'the curve'), 'rise_m': ('num', None, ''), 'arc': ('int', 6, 'edges of the curve'),
    'thick_m': ('num', 0.3, 'at the crown'), 'top': (('flat', 'curved'), 'flat', 'flat: filled up level, a floor above; curved: barrel: seen as a vault from above'), 'top_material': ('material', None, ''), 'end_material': ('material', None, ''), 'smooth_deg': _SMOOTH}, role='arch',
    faults=lambda k: [] if min(k['size_m']) > 0 and k['thick_m'] > 0 and 2 <= k['arc'] <= 24 and (k['rise_m'] is None or k['rise_m'] > 0) else ['sizes over 0, arc 2 to 24'])
def _vault(k, R, job):
    L, B = k['size_m']; t = k['type']; T = k['thick_m']; m = scenery.Mesh(); skin = job.skin(); top, end = job.skin('top_material') or skin, job.skin('end_material') or skin; X0, Z0 = L / 2, B / 2
    if t == 'barrel':
        I = G.head(k['head'], B, k['rise_m'], k['arc']); rise = max(p[1] for p in I); n = len(I)
        if k['top'] == 'flat': ring = [(B / 2, rise + T), (-B / 2, rise + T)] + I[::-1]
        else: O = [(p[0] * (1 + 2 * T / B), p[1] * (1 + T / rise)) for p in I]; ring = O + I[::-1]
        Q = ring if G.area(ring) > 0 else ring[::-1]; at = lambda a, b, x: (x, b, -a); P2 = G.triangulate(Q, list(range(len(Q)))); inner = {(round(a, 6), round(b, 6)) for a, b in I}
        for x, f in ((X0, False), (-X0, True)): _face(m, end, [at(a, b, x) for a, b in Q], P2, (-1.0 if f else 1.0, 0.0, 0.0), f, R)
        for sk, on in ((skin, True), (top, False)):
            arc = 0.0; ks = [i for i in range(len(Q)) if all((round(q[0], 6), round(q[1], 6)) in inner for q in (Q[i], Q[(i + 1) % len(Q)])) == on]; ks = ks[next((j for j in range(len(ks)) if (ks[j] - 1) % len(Q) not in ks), 0):] + ks[:next((j for j in range(len(ks)) if (ks[j] - 1) % len(Q) not in ks), 0)]
            for i in ks:
                a, b = Q[i], Q[(i + 1) % len(Q)]; l = math.dist(a, b); q = [at(*a, X0), at(*a, -X0), at(*b, -X0), at(*b, X0)]
                if on or k['top'] == 'curved': m.face(q, sk, [sk.uv(x, arc + z) for x, z in ((X0, 0), (-X0, 0), (-X0, l), (X0, l))])
                else: m.face(q, sk)
                arc += l
    elif t == 'groin':
        if k['head'] in ('horseshoe',): raise _bad('%s: a groin vault springs upright: round, pointed, four_centred, ogee or triangle' % job.p['id'])
        n = max(2, k['arc'] // 2 * 2); I = G.head(k['head'], 2.0, None if k['rise_m'] is None else k['rise_m'] * 2 / min(L, B), n); s = min(L, B) / 2; I = [(a, b * s) for a, b in I]; rise = max(p[1] for p in I); mid = len(I) // 2; Y = rise + T
        for (ux, uz), (vx, vz) in (((X0, 0), (0, Z0)), ((0, -Z0), (X0, 0)), ((-X0, 0), (0, -Z0)), ((0, Z0), (-X0, 0))):         # u along the edge, v out to it
            e = lambda a, b: (ux * a + vx, b, uz * a + vz); g = lambda a, b: (ux * a + vx * abs(a), b, uz * a + vz * abs(a)); out = _norm((vx, 0, vz)); w = math.hypot(vx, vz); arc = 0.0; lu = math.hypot(ux, uz)
            for (a0, b0), (a1, b1) in zip(I, I[1:]):
                q = [e(a0, b0), e(a1, b1), g(a1, b1), g(a0, b0)]; l = math.hypot((a1 - a0) * lu, b1 - b0); U = [skin.uv(x, z) for x, z in ((w, arc), (w, arc + l), (w * abs(a1), arc + l), (w * abs(a0), arc))]; q, U = zip(*[(p, u) for i, (p, u) in enumerate(zip(q, U)) if math.dist(p, q[i - 1]) > 1e-7])
                if len(q) > 2: m.face(list(q), skin, list(U))
                arc += l
            Q = [(a * lu, b) for a, b in [(1, Y), (-1, Y)] + I[::-1]]; f = G.area(Q) < 0; Q = Q[::-1] if f else Q; r = _norm((ux, 0, uz)); _face(m, end, [_add(_add((vx, 0, vz), _mul(r, a)), (0, b, 0)) for a, b in Q], G.triangulate(Q, list(range(len(Q)))), out, False, R)
        m.face([(-X0, Y, Z0), (X0, Y, Z0), (X0, Y, -Z0), (-X0, Y, -Z0)], top)
    else:                                                        # the sphere through the four corners, cut level at the top: a ring that carries a drum or a dome
        r = min(X0, Z0); n = max(2, k['arc'] // 2); S = math.sqrt(2) * r; rise = r; Y = rise + T
        if abs(L - B) > 1e-6: raise _bad('%s: pendentives stand on a square' % job.p['id'])
        for q in range(4):
            c, s = math.cos(q * math.pi / 2), math.sin(q * math.pi / 2); rot = lambda x, y, z: (x * c + z * s, y, z * c - x * s); rows = []
            for j in range(n + 1): y = r * j / n; h = math.sqrt(S * S - y * y); a = math.acos(min(1.0, r / h)); rows.append([rot(h * math.cos(a + (math.pi / 2 - 2 * a) * i / n), y, h * math.sin(a + (math.pi / 2 - 2 * a) * i / n)) for i in range(n + 1)])
            _sheet(m, skin, rows, [[skin.uv(i * r * 1.4 / n * (j / float(n)), S * math.asin(j / float(n) * r / S)) for i in range(n + 1)] for j in range(n + 1)], False)
            edge = [(r, rows_y, z) for rows_y, z in [(r * j / n, math.sqrt(max(0.0, r * r - (r * j / n) ** 2))) for j in range(n + 1)]]; Q = [(-z, y) for _, y, z in edge] + [(z, y) for _, y, z in edge[-2::-1]] + [(r, Y), (0.0, Y), (-r, Y)]; Q = Q if G.area(Q) > 0 else Q[::-1]
            _face(m, end, [rot(r, b, -a) for a, b in Q], G.triangulate(Q, list(range(len(Q)))), rot(1, 0, 0), False, R); arc = rows[-1]
            for i in range(n): p, g = arc[i], arc[i + 1]; d = _norm(_sub(g, p)); m.face([p, g, _add(g, (0, T, 0)), _add(p, (0, T, 0))], skin, [skin.uv(x, z) for x, z in ((0, 0), (math.dist(p, g), 0), (math.dist(p, g), T), (0, T))])
            Q = [(p[0], p[2]) for p in arc] + [rot(r, 0, r)[::2]]; P2, l, _ = _ccw(Q); _level(m, top, Q, G.triangulate(P2, l), Y)
    job.solid(thick_m=T, data=dict(part='vault', type=t, span_m=B if t == 'barrel' else min(L, B), length_m=L, rise_m=rise, foot_m=job.place((0, 0, 0))[1], top_m=job.place((0, rise + T, 0))[1], path=[list(job.place((a * X0, 0, b * Z0)))[::2] for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], closed=True, open=[]))
    return G.crease(m, k['smooth_deg'] or 40.0)


# ------------------------------------------------------------------ stairs
def treads(k, who='stairs'):
    """the edge of every step on plan, left and right as one climbs, from the first riser to the last (which is the upper floor's edge), in the stair's own space: it climbs toward -Z from (0, 0). And {step: corner} of the
    square landings and corner steps. str_ways.py finds room for a stair with it before it is built"""
    H, w, (ri, run) = k['rise_m'], k['width_m'], k['step_m']; n = max(1, int(round(H / ri))); t = k.get('type', 'straight'); sg = 1.0 if k.get('turn_deg', 90) >= 0 else -1.0
    E = []
    if t == 'straight': E = [((-w / 2, -run * i), (w / 2, -run * i)) for i in range(n + 1)]; mids = {}
    elif t == 'spiral':
        a, b = k['inner_m'], k['inner_m'] + w; c = sg * (a + w / 2); an = lambda i: math.radians(abs(k['turn_deg'])) * i / n; inn, outr = [[(c - sg * r * math.cos(an(i)), -r * math.sin(an(i))) for i in range(n + 1)] for r in (a, b)]; E = [(o, q) if sg > 0 else (q, o) for q, o in zip(inn, outr)]; mids = {}
    else:                                                        # square corners: after each quarter the frame turns
        mids = {}; turns = int(abs(k['turn_deg'])) // 90; ex = 2 if t == 'winder' else 0; free = n - turns * (1 + ex)
        if free < 2: raise _bad('%s: %d steps are too few for its corners' % (who, n))
        n1 = max(1, min(free - 1, int(round(free * k['first'])))); o, d = (0.0, 0.0), (0.0, -1.0); rt = lambda d: (-d[1], d[0]); at = lambda o, d, x, y: (o[0] + rt(d)[0] * x + d[0] * y, o[1] + rt(d)[1] * x + d[1] * y); E = [(at(o, d, -w / 2, 0), at(o, d, w / 2, 0))]
        def flight(o, d, c):
            for i in range(1, c + 1): E.append((at(o, d, -w / 2, run * i), at(o, d, w / 2, run * i)))
            return at(o, d, 0, run * c)
        o = flight(o, d, n1)
        for q in range(turns):
            piv = at(o, d, sg * w / 2, 0); far = lambda x, y: at(o, d, -sg * w / 2 + sg * x, y); W_ = [far(0, 0)] + ([far(0, w * math.tan(math.radians(30))), far(w - w * math.tan(math.radians(30)), w)] if ex else []) + [far(w, w)]
            for i in range(1, len(W_)):
                if ex != 2 and i == 1 or ex == 2 and i == 2: mids[len(E) - 1] = far(0, w)
                E.append((W_[i], piv) if sg > 0 else (piv, W_[i]))
            d2 = rt(d) if sg > 0 else tuple(-x for x in rt(d)); o = ((piv[0] + W_[-1][0]) / 2, (piv[1] + W_[-1][1]) / 2); d = d2
        flight(o, d, n - len(E) + 1)
    return E, mids


@shape('stairs', 'steps: straight, a quarter or half turn with a landing or winders, or a spiral. Pivot: the middle of the foot of the first riser; it climbs toward -Z. Exported with ramps to walk on', {
    'type': (('straight', 'landing', 'winder', 'spiral'), 'straight', 'landing, winder: a flight, a square corner (level, or 3 wedge steps), a flight; to the right with turn_deg over 0'), 'rise_m': ('num', 3, 'the whole climb'), 'width_m': ('num', 1.2, ''), 'step_m': ('vec2', [0.22, 0.35], 'about this rise, and this run (spiral: worked out)'),
    'turn_deg': ('num', 90, 'landing, winder: 90 or -90, 180 or -180; spiral: the whole way round, over 0 to the right (clockwise going up)'), 'first': ('num', 0.5, 'landing, winder: share of the steps before the corner'), 'inner_m': ('num', 0.2, 'spiral: the newel\'s radius; the stair runs from there width_m outward'),
    'below': (('solid', 'slope', 'open'), 'solid', 'solid: mass down to the foot; slope: a sloping underside, slab_m thick; open: loose treads (add beams for the strings)'), 'slab_m': ('num', 0.2, 'thickness of slope; of the treads of open: at most 0.08'), 'nosing_m': ('num', 0, 'open: treads reach forward'),
    'riser': ('material', None, 'the fronts'), 'side': ('material', None, ''), 'back': ('bool', True, 'solid: closed at the high end')}, role='stair',
    faults=lambda k: ([] if min(k['rise_m'], k['width_m'], *k['step_m'], k['slab_m']) > 0 and k['inner_m'] > 0 else ['sizes over 0']) + ([] if k['type'] in ('straight', 'spiral') or abs(k['turn_deg']) in (90, 180) else ['turn_deg: 90, -90, 180 or -180']) + ([] if k['type'] != 'spiral' or 15 <= abs(k['turn_deg']) <= 1440 else ['turn_deg: 15 to 1440']) + ([] if .1 <= k['first'] <= .9 else ['first: 0.1 to 0.9']))
def _stairs(k, R, job):
    H, w, (ri, run) = k['rise_m'], k['width_m'], k['step_m']; n = max(1, int(round(H / ri))); h = H / n; t = k['type']; sg = 1.0 if k['turn_deg'] >= 0 else -1.0; m = scenery.Mesh(); top, front, side = job.skin(), job.skin('riser') or job.skin(), job.skin('side') or job.skin(); th = k['slab_m'] if k['below'] == 'slope' else min(.08, k['slab_m'])
    E, mids = treads(k, job.p['id'])
    n = len(E) - 1; p3 = lambda p, y: (p[0], y, p[1])
    def quad(skin, Q): Q = [q for i, q in enumerate(Q) if math.dist(q, Q[i - 1]) > 1e-6]; (m.face(Q, skin) if not _flat(Q) else None) if len(Q) > 2 else None
    def outline(i): (a, b), (c, d) = E[i], E[i + 1]; M = mids.get(i); left = [a] + ([M] if M and sg > 0 else []) + [c]; right = [b] + ([M] if M and sg < 0 else []) + [d]; return left, right
    if k['below'] == 'open':
        for i in range(n):
            left, right = outline(i); Q = [p for j, p in enumerate(left + right[::-1])]; Q = [p for j, p in enumerate(Q) if math.dist(p, Q[j - 1]) > 1e-6]
            if k['nosing_m']: f = _norm(_sub(p3(left[0], 0), p3(left[-1], 0))) if math.dist(left[0], left[-1]) > 1e-6 else _norm(_sub(p3(right[0], 0), p3(right[-1], 0))); Q = [(p[0] + f[0] * k['nosing_m'], p[1] + f[2] * k['nosing_m']) if p in (left[0], right[0]) else p for p in Q]
            _slab_mesh(m, Q, [], h * (i + 1), th, top, front, side, R)
    else:
        slope = k['below'] == 'slope'; low = lambda i: max(0.0, h * i - th) if slope else 0.0; turns_at = lambda i: E[i][0] == E[i + 1][0] or E[i][1] == E[i + 1][1] or i in mids
        for i in range(n):
            left, right = outline(i); y0, y1 = h * i, h * (i + 1); quad(front, [p3(left[0], y0 if i or not slope else 0.0), p3(right[0], y0 if i or not slope else 0.0), p3(right[0], y1), p3(left[0], y1)]); Q = left + right[::-1]; Q = [p for j, p in enumerate(Q) if math.dist(p, Q[j - 1]) > 1e-6]; P2, l, _ = _ccw(Q); T = G.triangulate(P2, l); _level(m, top, Q, T, y1)
            if slope and low(i + 1) > 0:                         # the underside: from edge to edge; under a corner level, with a small step up to the next
                if turns_at(i):
                    if low(i) > 0: _level(m, side, Q, T, low(i), True)
                    quad(side, [p3(right[-1], low(i)), p3(left[-1], low(i)), p3(left[-1], low(i + 1)), p3(right[-1], low(i + 1))])
                else: Y = {**{p: low(i) for p in (left[0], right[0])}, **{p: low(i + 1) for p in left[1:] + right[1:]}}; [quad(side, [p3(Q[a], Y[Q[a]]), p3(Q[c], Y[Q[c]]), p3(Q[b], Y[Q[b]])]) for a, b, c in T]
        for s, chain in ((0, [outline(i)[0] for i in range(n)]), (1, [outline(i)[1] for i in range(n)])):                      # the sides: straight stretches as one face each
            groups = []; i = 0
            while i < n:
                j = i; c = chain[i]
                if math.dist(c[0], c[-1]) < 1e-6: i += 1; continue
                while len(c) == 2 and j + 1 < n and not (slope and (turns_at(j) or turns_at(j + 1))) and len(chain[j + 1]) == 2 and math.dist(*chain[j + 1]) > 1e-6 and sum(x * y for x, y in zip(G._dir(*c), G._dir(*chain[j + 1]))) > .99999: j += 1
                groups.append((i, j)); i = j + 1
            for a, b in groups:
                legs = list(zip(chain[a], chain[a][1:])) if a == b else [(chain[a][0], chain[b][1])]
                for q, (p, r) in enumerate(legs):
                    L = math.dist(p, r); d = G._dir(p, r); xs = [0.0]
                    for i in range(a, b + 1): xs.append(xs[-1] + math.dist(*chain[i]) if a != b else L)
                    up = []
                    if a and not q: up.append((0.0, h * a))
                    for i in range(a, b + 1): up += [(xs[i - a], h * (i + 1)), (xs[i - a + 1], h * (i + 1))]
                    la, lb = low(a), low(a) if turns_at(a) else low(b + 1); Q = [(0.0, la), (L, lb)]
                    if slope: Q = [(0.0, la)] + [(xs[i - a], low(i)) for i in range(a + 1, b + 1)] + [(L, lb)]
                    up = [u for u in up if u[1] > la + 1e-6 or u[0] > 1e-6]; Q = Q + up[::-1]; Q = [x for i, x in enumerate(Q) if math.dist(x, Q[i - 1]) > 1e-6]
                    if len(Q) < 3 or abs(G.area(Q)) < 1e-6: continue
                    nrm = (d[1], 0.0, -d[0]) if s == 0 else (-d[1], 0.0, d[0]); T = G.triangulate(Q, list(range(len(Q)))); _face(m, side, [(p[0] + d[0] * x, y, p[1] + d[1] * x) for x, y in Q], T, nrm, s == 0, R)
        a, b = E[-1]; yb = low(n)
        if slope or k['back']: quad(side, [p3(b, yb), p3(a, yb), p3(a, H), p3(b, H)])
    steps = max(1, n // 4) if t == 'spiral' else 1; i = 0; ramps = []
    while i < n:                                                 # ramps: one a straight flight, short ones round a turn, level on a landing
        j = i + 1; mid = lambda q: tuple((x + y) / 2 for x, y in zip(*E[q])); d = G._dir(mid(i), mid(i + 1)); ln = i in mids and t == 'landing'
        while j < n and not ln and not (j in mids and t == 'landing') and (t == 'spiral' and j - i < 3 or t != 'spiral' and sum(x * y for x, y in zip(d, G._dir(mid(j), mid(j + 1)))) > .999): j += 1
        a, b = p3(mid(i), h * (i + 1) if ln else h * i), p3(mid(j), h * j); ramps.append((a, b)); i = j
    for a, b in ramps: u = _norm(_sub(b, a)); r = _norm(_cross(u, UP)); job.mark('walk', _mul(_add(a, b), .5), scenery.frame_q(_cross(r, u), _mul(u, -1)), (w, .05, math.dist(a, b)))
    a, b = E[-1]; ends = {'foot': list(job.place((0, 0, 0))), 'head': list(job.place(((a[0] + b[0]) / 2, H, (a[1] + b[1]) / 2))), 'head_out': list(qrot(job.q, _norm((b[1] - a[1], 0, -(b[0] - a[0])))))}
    job.solid(thick_m=th if k['below'] != 'solid' else min(w, H), data=dict(part='stair', type=t, rise_m=H, step_rise_m=h, step_run_m=run if t != 'spiral' else math.radians(abs(k['turn_deg'])) * (k['inner_m'] + w / 2) / n, steps=n, width_m=w, open={'open': [], 'slope': [], 'solid': ['foot'] + ([] if k['back'] else ['back'])}[k['below']], **ends)); return G.crease(G.mend(m) if mids else m, 20.0)


# ------------------------------------------------------------------ timber, posts, trim
def _bar(m, skin, end, A, B, w, d, up, R, bow=0.0, rings=1, taper=1.0, crook=0.0, sides=4, caps=(True, True), cham=0.0):
    """a bar from A to B, w across and d high; each long face its own strip of the picture"""
    u = _norm(_sub(B, A)); up = up if abs(_dot(u, up)) < .98 else (0.0, 0.0, 1.0); r = _norm(_cross(u, up)); v = _cross(r, u); L = math.dist(A, B)
    if sides == 4 and not cham: S = [(-1, -1), (1, -1), (1, 1), (-1, 1)]; S = [(x * w / 2, y * d / 2) for x, y in S]
    elif sides == 4: c = cham; S = [(-w / 2 + c, -d / 2), (w / 2 - c, -d / 2), (w / 2, -d / 2 + c), (w / 2, d / 2 - c), (w / 2 - c, d / 2), (-w / 2 + c, d / 2), (-w / 2, d / 2 - c), (-w / 2, -d / 2 + c)]
    else: S = [(w / 2 * math.cos(a), d / 2 * math.sin(a)) for a in (math.tau * (i + .5) / sides - math.pi / 2 for i in range(sides))]
    n = max(rings, 2 if bow or crook else 1); rows = []
    for i in range(n + 1):
        t = i / float(n); c = _add(_lerp(A, B, t), _mul(v, bow * 4 * t * (1 - t))); f = 1 + (taper - 1) * t
        if crook and 0 < i < n: c = _add(c, _add(_mul(r, R(-crook, crook)), _mul(v, R(-crook, crook))))
        rows.append([_add(c, _add(_mul(r, x * f), _mul(v, y * f))) for x, y in S])
    a0 = R(0, skin.tile[0 if skin.grain != 'v' else 1]) if skin.grain else 0.0; g = len(S); round_ = sides != 4; girth = sum(math.dist(S[i], S[(i + 1) % g]) for i in range(g)); whole = skin.height if skin.band else skin.tile[1 if skin.grain == 'u' else 0]; b_ = skin.slice(R, girth) if round_ and girth <= whole else 0.0; acc = 0.0
    for i in range(g):
        j = (i + 1) % g; l = math.dist(S[i], S[j]); b0 = (b_ + acc if girth <= whole or not skin.band else skin.slice(R, l)) if round_ else skin.slice(R, l) if skin.grain or skin.band else acc; acc += l
        for x in range(n): Q = [rows[x][i], rows[x + 1][i], rows[x + 1][j], rows[x][j]]; m.face(Q, skin, [skin.along(a0 + L * p, b0 + q) for p, q in ((x / float(n), 0), ((x + 1) / float(n), 0), ((x + 1) / float(n), l), (x / float(n), l))])
    for on, row, f in ((caps[0], rows[0], True), (caps[1], rows[-1], False)):
        if on:
            Q = row[::-1] if not f else row; Q = Q if _dot(_cross(_sub(Q[1], Q[0]), _sub(Q[2], Q[0])), u) * (-1 if f else 1) > 0 else Q[::-1]; c = [(_dot(_sub(p, row[0]), r), _dot(_sub(p, row[0]), v)) for p in Q]; lo = min(b for _, b in c); lx = min(a for a, _ in c); hgt = max(b for _, b in c) - lo
            m.face(Q, end, [end.along(a - lx, (end.slice(lambda a, b: a, hgt) if end.band else 0.0) + b - lo) for a, b in c])
    return u, r, v


@shape('beam', 'a squared timber, log or stone bar from one point to another, its grain along it and another strip of the picture for every face; "count" makes a row of them: joists, rafters, boards, a palisade', {
    'from': ('vec3', [0, 0, 0], 'the middle of one end'), 'to': ('vec3', [2, 0, 0], 'and of the other'), 'size_m': ('vec2', [0.2, 0.25], 'across, high'), 'sides': ('int', 4, '4 squared; 6 to 10 a log, size_m its thickness'), 'bow_m': ('num', 0, 'the middle higher by this; under 0: it sags'), 'crook_m': ('num', 0, 'rings off the line by up to this'),
    'rings': ('int', 1, 'cuts along it (at least 2 with bow or crook)'), 'taper': ('num', 1, 'the far end over the near one'), 'chamfer_m': ('num', 0, ''), 'up': ('vec3', [0, 1, 0], 'its high side looks that way'), 'count': ('int', 1, 'how many'), 'step_m': ('vec3', [0, 0, 0.6], 'from one to the next'), 'vary_m': ('num', 0, 'count: each longer or shorter by up to this at both ends'),
    'end_material': ('material', None, 'the cut ends'), 'caps': (('both', 'from', 'to', 'none'), 'both', 'which ends are closed: leave out those inside a wall'), 'smooth_deg': _SMOOTH}, role='beam',
    faults=lambda k: [] if min(k['size_m']) > 0 and k['taper'] > 0 and 1 <= k['count'] <= 64 and 1 <= k['rings'] <= 12 and (k['sides'] == 4 or 5 <= k['sides'] <= 16) and k['from'] != k['to'] and 0 <= k['chamfer_m'] < min(k['size_m']) / 2 else ['size_m and taper over 0, count 1 to 64, rings 1 to 12, 4 or 5 to 16 sides, from and to apart, chamfer_m under half the size'])
def _beam(k, R, job):
    m = scenery.Mesh(); skin = job.skin(); end = job.skin('end_material') or skin; A, B = tuple(k['from']), tuple(k['to']); u = _norm(_sub(B, A)); L = math.dist(A, B); w, d = k['size_m']
    for i in range(k['count']):
        o = _mul(k['step_m'], i); a, b = (R(-1, 1) * k['vary_m'] if k['vary_m'] else 0.0 for _ in 'ab'); p, q = _add(_add(A, o), _mul(u, a)), _add(_add(B, o), _mul(u, b)); _, r, v = _bar(m, skin, end, p, q, w, d, tuple(k['up']), R, k['bow_m'], k['rings'], k['taper'], k['crook_m'], k['sides'], (k['caps'] in ('both', 'from'), k['caps'] in ('both', 'to')), k['chamfer_m'])
    steep = abs(qrot(job.q, u)[1]); job.solid(role='post' if steep > .94 else None, thick_m=min(w, d), data=dict(part='post' if steep > .94 else 'beam', **{'from': list(job.place(A)), 'to': list(job.place(B))}, width_m=w, depth_m=d, length_m=L, count=k['count'], step_m=list(qrot(job.q, tuple(k['step_m']))), open=[] if k['caps'] == 'both' else ['ends']))
    if job.p.get('role') == 'foot' and job.d['kind'] in ('building', 'kit') and steep < .2:                                                   # a doorstep: without it one can't get up to the sill
        for i in range(k['count']): r = _norm(_cross(u, tuple(k['up']))); job.mark('collide.box', _add(_lerp(A, B, .5), _mul(k['step_m'], i)), scenery.frame_q(_cross(r, u), _mul(u, -1)), (w, d, L))
    return G.crease(m, k['smooth_deg'] or (30.0 if k['sides'] == 4 else 65.0))


# (radius over the shaft's, height as a share of the part): bases upward from the ground, capitals upward from the shaft
BASES = {'block': [(1.35, 0), (1.35, 1)], 'step': [(1.6, 0), (1.6, .5), (1.3, .5), (1.3, 1)], 'torus': [(1.45, 0), (1.45, .4), (1.5, .55), (1.4, .8), (1.1, 1)], 'bell': [(1.6, 0), (1.55, .3), (1.2, .7), (1.0, 1)], 'stone': [(1.5, 0), (1.7, .4), (1.45, 1)]}
CAPS = {'block': [(1.0, 0), (1.4, .45), (1.4, 1)], 'plate': [(1.0, 0), (1.35, .5), (1.55, .5), (1.55, 1)], 'cushion': [(1.0, 0), (1.35, .25), (1.6, .6), (1.6, 1)], 'bud': [(1.0, 0), (1.3, .2), (1.25, .5), (.95, .85), (1.1, .85), (1.1, 1)], 'flower': [(.95, 0), (1.05, .4), (1.3, .75), (1.75, .95), (1.75, 1)], 'fork': [(1.0, 0), (1.25, .3), (1.25, .45), (1.7, .7), (1.7, 1)]}


@shape('post', 'a post, pillar or column: square or round, tapered or swelling, on a base, under a capital; "points" stands a row of them', {
    'height_m': ('num', 3, 'all of it'), 'size_m': ('num', 0.3, 'thickness of the shaft at its foot'), 'sides': ('int', 4, '4 squared, 8 to 12 round'), 'top': ('num', 1, 'thickness at the top over that at the foot: 0.85'), 'swell': ('num', 0, 'fuller in the middle by this share: 0.03'), 'crook_m': ('num', 0, 'bent off the line by up to this at two heights'),
    'base': (tuple(BASES) + ('none',), 'none', ''), 'base_m': ('num', 0.2, 'its height'), 'capital': (tuple(CAPS) + ('none',), 'none', 'block, plate, cushion, bud (closed flower), flower (open), fork (two tiers of brackets)'), 'capital_m': ('num', 0.25, 'its height'), 'square_ends': ('bool', True, 'round posts: the lowest and highest plate square'),
    'points': ('list', None, '[[x, z], ...] or [[x, y, z], ...]: where they stand (default: the pivot)'), 'turn_deg': ('num', 0, ''), 'trim': ('material', None, 'base and capital'), 'top_material': ('material', None, 'the top, if it is seen'), 'closed': (('top', 'both', 'none'), 'top', ''), 'smooth_deg': _SMOOTH}, role='post',
    faults=lambda k: ([] if k['height_m'] > 0 and k['size_m'] > 0 and k['top'] > 0 and 3 <= k['sides'] <= 24 and (k['base'] == 'none' or k['base_m'] > 0) and (k['capital'] == 'none' or k['capital_m'] > 0) and k['height_m'] > k['base_m'] * (k['base'] != 'none') + k['capital_m'] * (k['capital'] != 'none') else ['height_m over base and capital together, sizes over 0, 3 to 24 sides'])
    + ['points[%d]: [x, z] or [x, y, z]' % i for i, p in enumerate(k['points'] or []) if not isinstance(p, list) or len(p) not in (2, 3) or not all(map(scenery._isnum, p))])
def _post(k, R, job):
    m = scenery.Mesh(); skin = job.skin(); trim = job.skin('trim') or skin; n, H, r = k['sides'], k['height_m'], k['size_m'] / 2; f = 1 / math.cos(math.pi / n) if n == 4 else 1.0; b = k['base_m'] if k['base'] != 'none' else 0.0; c = k['capital_m'] if k['capital'] != 'none' else 0.0; h = H - b - c
    pts = [tuple(p) if len(p) == 3 else (p[0], 0.0, p[1]) for p in k['points'] or [[0, 0]]]; deg = k['smooth_deg'] or (30.0 if n < 6 else 48.0)
    ys = [0.0] + ([1 / 3., 2 / 3.] if k['swell'] or k['crook_m'] else []) + [1.0]
    for o in pts:
        bend = {t: (R(-1, 1) * k['crook_m'], R(-1, 1) * k['crook_m']) if 0 < t < 1 else (0.0, 0.0) for t in ys}; shaft = [(r * (1 + (k['top'] - 1) * t) * (1 + 4 * k['swell'] * t * (1 - t)), b + h * t, bend[t]) for t in ys]
        run = [('t', [(r * a, b * y, (0.0, 0.0)) for a, y in BASES[k['base']]])] if b else []; run += [('s', shaft)]; run += [('t', [(shaft[-1][0] * a, b + h + c * y, (0.0, 0.0)) for a, y in CAPS[k['capital']]])] if c else []; last = None
        def ring(rad, y, off, sq=False):
            if sq and n >= 8:                                    # a square plate with as many corners as the shaft, so that they meet
                out = []
                for i in range(n): a = math.tau * (i + .5) / n; q = max(abs(math.cos(a)), abs(math.sin(a))); out.append((math.cos(a) / q, math.sin(a) / q))
            else: out = [(math.cos(a) * f, math.sin(a) * f) for a in (math.tau * (i + .5) / n for i in range(n))]
            t = math.radians(k['turn_deg']); return [(o[0] + off[0] + rad * (x * math.cos(t) - z * math.sin(t)), o[1] + y, o[2] + off[1] - rad * (x * math.sin(t) + z * math.cos(t))) for x, z in out]
        rows = []
        for what, prof in run:
            for i, (a, y, off) in enumerate(prof): edge = what == 't' and k['square_ends'] and n >= 8 and ((prof[0][1] < b and i < 2 and k['base'] in ('block', 'step', 'torus')) or (prof[0][1] >= b and i >= len(prof) - 2 and k['capital'] in ('plate', 'cushion', 'flower', 'fork'))); rows.append((what, ring(a, y, off, edge), a))
        a0 = {'s': R(0, 4), 't': R(0, 4)}; run_, acc = 0.0, []
        for j in range(len(rows) - 1):
            what = rows[j + 1][0] if rows[j][0] == rows[j + 1][0] else 't'; sk = skin if what == 's' and rows[j][0] == 's' else trim; A, B = rows[j][1], rows[j + 1][1]; l = math.dist(A[0], B[0])
            if max(math.dist(x, y) for x, y in zip(A, B)) < 1e-6: continue
            girth = sum(math.dist(A[i], A[(i + 1) % n]) for i in range(n)); grain = sk.grain or sk.band
            whole = (sk.height if sk.band else sk.tile[1 if sk.grain == 'u' else 0]); wrap = n > 4 and girth <= whole; b0 = sk.slice(R, girth) if grain and wrap else 0.0; g = 0.0
            for i in range(n):
                q = (i + 1) % n; w = math.dist(A[i], A[q]); wb = math.dist(B[i], B[q]); Q = [A[i], A[q], B[q], B[i]]; level = abs(A[0][1] - B[0][1]) < 1e-6
                if level or grain and l < w and what == 't': along = _norm(_sub(A[q], A[i])); up = _norm(_cross(_norm(_cross(_sub(A[q], A[i]), _sub(B[i], A[i]))), along)); _strip(m, sk, Q, along, up, R)
                elif grain: s0 = b0 + g if wrap else sk.slice(R, max(w, wb)); m.face(Q, sk, [sk.along(a0[what] + run_ + y, s0 + x) for x, y in ((0, 0), (w, 0), (w / 2 + wb / 2, l), (w / 2 - wb / 2, l))])
                else: m.face(Q, sk, [sk.uv(g + x, _lv(sk, (0, 0, 0), UP) + run_ + y) for x, y in ((0, 0), (w, 0), (w / 2 + wb / 2, l), (w / 2 - wb / 2, l))])
                g += w
            run_ += l
        for on, row, sk, down in ((k['closed'] != 'none', rows[-1][1], job.skin('top_material') or trim, False), (k['closed'] == 'both', rows[0][1], trim, True)):
            if on: Q = [(p[0], p[2]) for p in row]; P2, l, _ = _ccw(Q); _level(m, sk, Q, G.triangulate(P2, l), row[0][1], down)
        wide = 2 * max(a for _, _, a in rows); job.mark('collide.box', _add(o, (0, H / 2, 0)), size=(2 * r, H, 2 * r))
    job.solid(thick_m=2 * r * min(1, k['top']), data=dict(part='post', height_m=H, width_m=2 * r, count=len(pts), points=[list(job.place(p)) for p in pts], bearing_m=wide, open={'top': ['foot'], 'both': [], 'none': ['foot', 'top']}[k['closed']])); return G.crease(m, deg)


def _openings_of(job, key='of'):
    """the openings of an earlier wall that "opening" names, each with a map from the wall's flat space (along, up, out) into this piece's"""
    z = _host(job, key); D = z.data; W = D.get('W'); want = job.p.get('opening'); out = []
    if not W: raise _bad('%s.%s: %s has no openings of its own' % (job.p['id'], key, z.id))
    for s in W['sides']:
        for i, o in enumerate(s['openings']):
            if want is None or o['id'] == want or o['id'] == 'o%s' % want:
                def at(x, y, z_, s=s): p = _pt(W, dict(s, ka=0, kb=0), None, x, y, False)[1]; return job.local(_add(D['at'], qrot(D['q'], _add(p, _mul((s['n'][0], 0.0, s['n'][1]), z_)))))
                out.append((o, at, W, W['out'] < 0))
    if not out: raise _bad('%s.opening: %s has no opening %r (have: %s)' % (job.p['id'], z.id, want, ', '.join(dict.fromkeys(o['id'] for s in W['sides'] for o in s['openings'])) or 'none'))
    return z, out


_WHICH = {'of': ('piece', None, 'the wall (required)'), 'opening': ('str', None, 'its "id", or its number in the wall\'s list as text: "0" (default: every one)')}


@shape('frame', 'a frame round the openings of an earlier wall, following their heads: jambs and lintel, architrave, a ring of arch stones', dict(_WHICH, **{
    'width_m': ('num', 0.16, 'over the wall'), 'lip_m': ('num', 0.03, 'and over the opening'), 'out_m': ('num', 0.05, 'proud of the wall'), 'in_m': ('num', 0.12, 'back into the opening'), 'through': ('bool', False, 'right through, and proud at the inner face too'), 'sill': ('bool', None, 'closed below (default: windows yes, doors no)'), 'head_only': ('bool', False, 'only the head: arch stones, a lintel'),
    'inner': ('material', None, 'the faces in the opening')}), role='trim', faults=lambda k: ([] if k['of'] else ['of: the wall']) + ([] if k['width_m'] > 0 and k['out_m'] > 0 and k['in_m'] >= 0 else ['width_m and out_m over 0, in_m 0 or more']) + ([] if k['lip_m'] >= .01 else ['lip_m: 0.01 or more, or it lies in the plane of the reveal and flickers']))
def _frame(k, R, job):
    z, os = _openings_of(job); m = scenery.Mesh(); skin = job.skin(); inner = job.skin('inner') or skin; got = []; n_ = 0
    for o, at, W, f in os:
        C = [tuple(q) for q in o['Q']]; ring = o['k'] == 0 and o['head'] == 'circle'; shut = ring or (k['sill'] if k['sill'] is not None else o['sill'] > W['foot'] + .05); A, B = G.grown(C, -k['lip_m']), G.grown(C, k['width_m']); N = len(C); zi = -(W['T'] + k['out_m']) if k['through'] else -k['in_m']; zo = k['out_m']
        if not shut and o['k']:
            for Q in (A, B):
                for i in (0, 1): Q[i] = (Q[i][0], C[i][1])
        if o['k'] and not k['head_only']: E = [(i, i + 1) for i in range(1, N - 1)] + [(N - 1, 0)] + ([(0, 1)] if shut else [])
        elif o['k']: E = [(i, i + 1) for i in range(2, N - 1)]
        else: E = [(i, (i + 1) % N) for i in range(N)]
        def quad(sk, P, d, c, b0): (P.reverse() if f else None); _strip(m, sk, P, d, c, R, b0)
        b0 = {w: (skin.slice(R, w) if skin.grain or skin.band else None) for w in (k['width_m'] + k['lip_m'], zo - zi)}; arc = 0.0; bent = len(E) > 4
        for i, j in E:
            a, b, c, d = A[i], A[j], B[j], B[i]; al = _norm(_sub(at(*b, 0), at(*a, 0))); dp = _norm(_sub(at(0, 0, 1), at(0, 0, 0))); l, L = math.dist(a, b), math.dist(d, c); W_ = k['width_m'] + k['lip_m']
            for z_, flip in ((zo, False), (zi, True)):
                P = [at(*p, z_) for p in (a, d, c, b)]; U = [(arc, 0), (arc - (L - l) / 2, W_), (arc + (L + l) / 2, W_), (arc + l, 0)]
                if flip: P, U = P[::-1], U[::-1]
                if f: P, U = P[::-1], U[::-1]
                if skin.grain or skin.band: bb = b0[W_] if bent else skin.slice(R, W_); m.face(P, skin, [skin.along(x, bb + min(W_, y)) for x, y in U])
                else: m.face(P, skin)
            quad(skin, [at(*d, zo), at(*d, zi), at(*c, zi), at(*c, zo)], al, dp, None); quad(inner, [at(*a, zi), at(*a, zo), at(*b, zo), at(*b, zi)], al, dp, None); arc += l
        ends = [e for e in ((E[0][0], 1), (E[-1][1], 0))] if not (shut and not k['head_only']) and not ring else []
        for i, first in ends: a, d = A[i], B[i]; P = [at(*a, zo), at(*a, zi), at(*d, zi), at(*d, zo)]; P = P if first else P[::-1]; P = P[::-1] if f else P; _strip(m, skin, P, _norm(_sub(at(0, 0, 1), at(0, 0, 0))), _norm(_sub(at(*d, 0), at(*a, 0))), R)
        got.append(o['id'])
    job.solid(thick_m=k['out_m'], rests_on=[k['of']], data=dict(part='ornament', frames=got, open=[])); return G.crease(m, 20.0)


@shape('leaf', 'what fills an opening of an earlier wall: a door leaf (or two), a shutter, a pane, a grate; cut to the opening\'s own outline. Put it on a node to let it turn: data["hinges"] says where the pivots are', dict(_WHICH, **{
    'thick_m': ('num', 0.06, ''), 'back_m': ('num', 0.1, 'its face this far behind the wall\'s'), 'gap_m': ('num', 0.01, 'smaller than the opening all round (under 0: into the frame)'), 'halves': ('int', 1, 'or 2'), 'node2': ('node', None, 'halves 2: the node of the right one'), 'edge': ('material', None, ''), 'edges': ('bool', True, 'false: two faces only, for a pane or a grate'),
    'panes': ('vec2', None, '[across, up]: so many whole panes of the picture (its params cols and rows) fill the opening, so that bars meet the frame; other panes for each window. For window_glass')}), role='panel',
    faults=lambda k: ([] if k['of'] else ['of: the wall']) + ([] if k['thick_m'] > 0 and k['halves'] in (1, 2) else ['thick_m over 0, halves 1 or 2']) + ([] if k['panes'] is None or min(k['panes']) >= 1 else ['panes: 1 or more each way']))
def _leaf(k, R, job):
    z, os = _openings_of(job); m = scenery.Mesh(); skin = job.skin(); edge = job.skin('edge') or skin; H = []; got = []
    for o, at, W, f in os:
        Q = G.grown([tuple(q) for q in o['Q']], -k['gap_m']) if k['gap_m'] else [tuple(q) for q in o['Q']]; mid = o['x'] + o['w'] / 2; parts = [Q]
        if k['halves'] == 2:
            def cut(s):
                out = []
                for a, b in zip(Q, Q[1:] + Q[:1]):
                    if s * (a[0] - mid) >= -1e-9: out.append(a)
                    if (a[0] - mid) * (b[0] - mid) < -1e-12: t = (mid - a[0]) / (b[0] - a[0]); out.append((mid, a[1] + (b[1] - a[1]) * t))
                return out
            parts = [cut(-1), cut(1)]
        for i, q in enumerate(parts):
            m._pen = (None, k['node2'] if i else None); g = (lambda a, b, c, at=at: at(-a, b, c)) if f else at; q = [(-a, b) for a, b in q][::-1] if f else q
            thin = skin.m['alpha'] == 'blend' and not k['edges'] and k['panes']               # clear glass is one sheet, seen from both sides: two would tint twice
            if not thin: _prism(m, q, g, -k['back_m'], -k['back_m'] - k['thick_m'], skin, edge, R, skip=() if k['edges'] else set(range(len(q))), ends=(not k['panes'],) * 2)
            if k['panes']:
                cx, cy = (max(1, int((skin.m['params'] or {}).get(x) or 1)) for x in ('cols', 'rows')); a0, b0, a1, b1 = min(p[0] for p in q), min(p[1] for p in q), max(p[0] for p in q), max(p[1] for p in q); u0, v0 = int(R(0, cx)), int(R(0, cy)); T = G.triangulate(q, list(range(len(q))))
                for z_, flip in ((-k['back_m'], False), (-k['back_m'] - k['thick_m'], True))[:1 if thin else 2]: _poly(m, skin, [g(a, b, z_) for a, b in q], T, lambda p, i: ((u0 + (q[i][0] - a0) / (a1 - a0) * k['panes'][0]) / cx, -(v0 + (q[i][1] - b0) / (b1 - b0) * k['panes'][1]) / cy), flip)
        m._pen = (None, None); y = o['sill']; tall = walk_in(o, W['foot'])
        if tall and not k['node2'] and not (job.d['nodes'].get(job.p['node'] or '') or {}).get('move'): d = _norm(_sub(at(1, 0, 0), at(0, 0, 0))); top = max(q[1] for q in o['Q']); job.mark('collide.box', at(o['x'] + o['w'] / 2, (y + top) / 2, -k['back_m'] - k['thick_m'] / 2), _yaw((d[0], d[2])), (o['w'], top - y, max(.1, k['thick_m'])))          # the wall leaves such an opening free, for a door: glass that never opens shuts it
        H.append([list(job.place(at(x, y, -k['back_m'] - k['thick_m'] / 2))) for x in (o['x'], o['x'] + o['w'])]); got.append(o['id'])
    job.solid(thick_m=k['thick_m'], rests_on=[k['of']], data=dict(part='infill', fills=got, hinges=H, open=[] if k['edges'] else ['edges'])); return G.crease(m, 20.0)


@shape('shutters', 'a pair of open shutters beside the windows of an earlier wall, swung back against it. They say "window" from far above, where the glass is hardly seen; paint or tint them', dict(_WHICH, **{
    'open_deg': ('num', 165, '180: flat on the wall, 90: straight out'), 'thick_m': ('num', 0.045, ''), 'off_m': ('num', 0.14, 'hinges this far beside the opening: outside its frame'), 'out_m': ('num', 0.06, 'and this far proud of the wall'), 'one': ('bool', False, 'only the left one'), 'edge': ('material', None, '')}), role='trim',
    faults=lambda k: ([] if k['of'] else ['of: the wall']) + ([] if 60 <= k['open_deg'] <= 180 and k['thick_m'] > 0 and k['off_m'] >= 0 and k['out_m'] > 0 else ['open_deg 60 to 180, thick_m and out_m over 0, off_m 0 or more']))
def _shutters(k, R, job):
    z, os = _openings_of(job); m = scenery.Mesh(); skin = job.skin(); edge = job.skin('edge') or skin; a = math.radians(k['open_deg']); c, s = math.cos(a), math.sin(a); t = k['thick_m']; got = []
    for o, at, W, f in os:
        y0, y1, w = o['sill'], max(q[1] for q in o['Q']), o['w'] / 2 * (1 if not k['one'] else 1.6)
        for side in ((-1, 1) if not k['one'] else (-1,)):        # Q is seen from outside: x to the right along the leaf, z out of its face
            h = o['x'] - k['off_m'] if side < 0 else o['x'] + o['w'] + k['off_m']; Q = [(-w, y0), (0, y0), (0, y1), (-w, y1)] if side < 0 else [(0, y0), (w, y0), (w, y1), (0, y1)]
            g = lambda x, y, z_, h=h, side=side, at=at: at(h - x * c - side * z_ * s, y, k['out_m'] + side * x * s - z_ * c); g2 = (lambda x, y, z_, g=g: g(-x, y, z_)) if f else g; Q = [(-x, y) for x, y in Q][::-1] if f else Q; _prism(m, Q, g2, t, 0.0, skin, edge, R)
        got.append(o['id'])
    job.solid(thick_m=t, rests_on=[k['of']], data=dict(part='ornament', beside=got, open=[])); return G.crease(m, 20.0)


@shape('porch', 'a small gabled roof on two posts before a door of an earlier wall, in two pieces of the same measures (part). It stands across the eave, so that one sees from above where the door is. Its back runs into the main roof', dict(_WHICH, **{
    'depth_m': ('num', 0.8, 'out from the wall; its roof hides 0.84 of it from the door behind'), 'side_m': ('num', 0.3, 'wider than the opening by this on each side'), 'height_m': ('num', None, 'its eave over the wall\'s foot line (default: 0.15 over the opening)'), 'pitch_deg': ('num', 48, ''), 'back_m': ('num', 0.9, 'the roof goes on this far behind the wall\'s face, into the main roof; 0: stops at the wall'),
    'eave_m': ('num', 0.18, ''), 'verge_m': ('num', 0.18, ''), 'thick_m': ('num', 0.12, 'of the roof'), 'post_m': ('num', 0.16, ''), 'foot_m': ('num', 0, 'the foot of the posts'), 'posts': ('material', None, 'posts and plates'), 'gable': ('material', None, ''), 'edge': ('material', None, ''), 'soffit': ('material', None, ''), 'part': (('frame', 'roof'), 'roof', 'two pieces, as the roof hides and the posts stay: the frame of posts and plates (role post), and the roof over it on the main roof\'s node, with "rests_on": [the frame]')}), role='roof',
    faults=lambda k: ([] if k['of'] else ['of: the wall']) + ([] if min(k['depth_m'], k['side_m'], k['post_m'], k['thick_m']) > 0 and k['back_m'] >= 0 and 15 <= k['pitch_deg'] <= 70 and min(k['eave_m'], k['verge_m']) >= 0 else ['sizes over 0, pitch_deg 15 to 70']))
def _porch(k, R, job):
    z, os = _openings_of(job); m = scenery.Mesh(); ps = job.skin('posts') or job.skin(); d, b = k['depth_m'], k['post_m']; got = []; hi = 0.0
    for o, at, W, f in os:
        x0, x1 = o['x'] - k['side_m'], o['x'] + o['w'] + k['side_m']; H = k['height_m'] or max(q[1] for q in o['Q']) + .15; P3 = [at(x, 0.0, y) for x, y in ((x0, -k['back_m']), (x1, -k['back_m']), (x1, d), (x0, d))]; P = [(p[0], p[2]) for p in P3]; y0 = at(x0, H, 0.0)[1]; n = G._dir(P[1], P[2])
        r = scenery._fill(_ROOF, dict(type='gable', size_m=[1, 1], pitch_deg=k['pitch_deg'], eave_m=k['eave_m'], verge_m=k['verge_m'], thick_m=k['thick_m'])); r['ridge'] = 'long' if d + k['back_m'] >= x1 - x0 else 'short'; ax = _box_of(r, P)[1]; r['ends'] = ['buried', 'gable'] if ax[0] * n[0] + ax[1] * n[1] > 0 else ['gable', 'buried']; r['material'] = k['material']; got.append(o['id'])
        if k['part'] == 'roof': _rect_roof(r, R, job, m, P, y0, None); hi = max(hi, max(p[1] for p in m.P)); continue
        g = (lambda x, y, z_, at=at: at(-x, y, z_)) if f else at
        def bar(a0, a1, y, y2, z1, z0): Q = [(a0, y), (a1, y), (a1, y2), (a0, y2)]; Q = [(-x, y) for x, y in Q][::-1] if f else Q; _prism(m, Q, g, z1, z0, ps, ps, R)
        for x in (x0, x1 - b): bar(x, x + b, k['foot_m'], H - b, d, d - b); bar(x, x + b, H - b, H, d - b, .005)
        bar(x0, x1, H - b, H, d, d - b); hi = max(hi, max(p[1] for p in m.P))
    job.solid(role='post' if k['part'] == 'frame' else 'roof', thick_m=b if k['part'] == 'frame' else k['thick_m'], rests_on=['ground', k['of']] if k['part'] == 'frame' else [k['of']], data=dict(part='porch', shelters=got, depth_m=d, top_m=job.place((0, hi, 0))[1], open=['under'])); return G.crease(m, 35.0)


def _sweep(m, W, S, skin, R, jitter=None, columns=1, wave=0.0, gaps=None):
    """a section [(out, up), ...] carried along a wall's plan, mitred at its corners; seen from outside it runs upward. gaps: per side [(from, to)], closed at their ends"""
    f = W['out'] < 0; run = _runs(S)
    for si, s in enumerate(W['sides']):
        d, n3 = (s['d'][0], 0.0, s['d'][1]), (s['n'][0], 0.0, s['n'][1]); cuts = [('a', 0.0)]
        for a, b in (gaps or {}).get(si, []): cuts += [(None, a), (None, b)]
        cuts.append(('b', s['L']))
        for (ea, a), (eb, b) in zip(cuts[::2], cuts[1::2]):
            rows = [[] for _ in S]; back = [[] for _ in S]
            for i in range(columns + 1):
                t = i / float(columns); mid = 0 < i < columns; dx = wave * math.sin(math.pi * t) ** 2 if mid else 0.0
                for j, (o, y) in enumerate(S):
                    e = ea if i == 0 else eb if i == columns else None; J = jitter(j) if jitter and mid else (0.0, 0.0); oo = o + (dx if S[j][0] > 1e-6 or wave else 0.0) * (S[j][1] - S[0][1] > 1e-6) + J[0]; x = -s['ka'] * o if e == 'a' else s['L'] + s['kb'] * o if e == 'b' else a + (b - a) * t
                    rows[j].append((s['a'][0] + s['d'][0] * x + s['n'][0] * oo, W['y'] + y + J[1], s['a'][1] + s['d'][1] * x + s['n'][1] * oo))
            for j in range(len(S) - 1):
                sk = skin(j); l = run[j + 1] - run[j]
                if l < 1e-9: continue
                g = sk.grain or sk.band; b0 = sk.slice(R, l) if g else 0.0; base = _lv(sk, (0.0, W['y'] + S[0][1], 0.0), UP); lv = lambda p: _lv(sk, p, d) * (-1.0 if f else 1.0); A, B = rows[j], rows[j + 1]
                uv = [[sk.along(lv(p), b0 + y) if g else sk.uv(lv(p), base + run[q]) for p in r] for r, y, q in ((A, 0.0, j), (B, l, j + 1))]; _sheet(m, sk, [A, B], uv, f)
            for e, i, first in ((ea, 0, True), (eb, -1, False)):         # an open end: the section with its foot and its back
                if e == 'a' and s['na'] is not None or e == 'b' and s['nb'] is not None: continue
                o0 = min(min(o for o, _ in S), 0.0 if min(o for o, _ in S) > 1e-6 else 1e9); x = 0.0 if e == 'a' else s['L'] if e == 'b' else a if first else b; Q = list(S); low = min(y for _, y in S)
                if Q[0][0] > o0 + 1e-6: Q = [(o0, Q[0][1])] + Q
                if Q[-1][0] > o0 + 1e-6: Q = Q + [(o0, Q[-1][1])]
                Q = [p for q, p in enumerate(Q) if math.dist(p, Q[q - 1]) > 1e-7]
                if len(Q) < 3 or abs(G.area(Q)) < 1e-7: continue
                fl = G.area(Q) < 0; q2 = Q[::-1] if fl else Q; P = [(s['a'][0] + s['d'][0] * x + s['n'][0] * o, W['y'] + y, s['a'][1] + s['d'][1] * x + s['n'][1] * o) for o, y in q2]; nn = _mul(d, -1.0 if first else 1.0); T = G.triangulate(q2, list(range(len(q2)))); t0 = T[0]; want = _dot(_cross(_sub(P[t0[1]], P[t0[0]]), _sub(P[t0[2]], P[t0[0]])), nn) < 0
                sk = skin(0); _face(m, sk, P, T, nn, want, R)


def _doors(D, W, upto, side=.02):
    """where a strip along the foot of a wall must stop: {side: [(from, to)]}"""
    return {i: sorted((max(0.02, o['x'] - side), min(s['L'] - .02, o['x'] + o['w'] + side)) for o in s['openings'] if o['sill'] < upto - .02) for i, s in enumerate((D.get('W') or W)['sides'])}


def _along_wall(k, job, key='over'):
    """the plan of an earlier wall's path, or of this piece's own"""
    if k.get(key):
        z = _host(job, key); D = z.data; P = [job.local((x, D['level_m'] if 'level_m' in D else D['foot_m'], y)) for x, y in D['path']]; W = _walls([(p[0], p[2]) for p in P], D['closed'], 0.0, y=P[0][1], round_=bool((D.get('W') or {}).get('round'))); return z, W
    P, closed, rd, _ = _get_path(dict(k, over=None), job); return None, _walls(P, closed, 0.0, round_=rd)


@shape('foundation', 'the stone foot of a wall: a strip outside its face, flaring down into the ground, its lower edge uneven, a ledge on top; it stops at doors', dict({x: _PATH[x] for x in ('path', 'closed', 'round_m', 'sides')}, **{
    'over': ('piece', None, 'instead of a path: the wall it stands against'), 'height_m': ('num', 0.4, 'over the wall\'s foot line'), 'out_m': ('num', 0.06, 'proud of the wall at the top'), 'flare_m': ('num', 0.12, 'and this much more at the bottom'), 'sink_m': ('num', 0.3, 'into the ground'), 'jitter_m': ('num', 0.04, ''),
    'columns': ('int', None, 'cuts along each side (default: about one every 2 m; round walls 1)'), 'top_material': ('material', None, 'the ledge'), 'gaps': ('bool', True, 'stops at doors')}), role='foot', faults=lambda k: _path_faults(k) + ([] if k['height_m'] + k['sink_m'] > 0 and k['out_m'] > 0 and k['flare_m'] >= 0 and k['sink_m'] >= 0 else ['height_m and out_m over 0, flare_m and sink_m 0 or more']))
def _foundation(k, R, job):
    z, W = _along_wall(k, job); m = scenery.Mesh(); S = [(k['out_m'] + k['flare_m'], -k['sink_m']), (k['out_m'], k['height_m']), (0.0, k['height_m'] + .4 * k['out_m'])]; skin = job.skin(); ledge = job.skin('top_material') or skin; g = _doors(z.data, W, k['height_m']) if z and k['gaps'] else None; j = k['jitter_m']
    for i, s in enumerate(W['sides']):
        n = k['columns'] or (1 if W['round'] else max(1, int(round(s['L'] / 2.0)))); _sweep(m, dict(W, sides=[s]), S, lambda x: skin if x == 0 else ledge, R, (lambda q: (R(0, 1) * j if q == 0 else 0.0, 0.0)) if j else None, n, gaps={0: g[i]} if g and g.get(i) else None)
    job.solid(thick_m=k['out_m'], rests_on=['ground'], data=dict(part='plinth', height_m=k['height_m'], open=['underside', 'back'], path=[list(job.place((s['a'][0], 0, s['a'][1])))[::2] for s in W['sides']] + ([] if W['closed'] else [list(job.place((W['sides'][-1]['b'][0], 0, W['sides'][-1]['b'][1])))[::2]]), closed=W['closed'])); return G.crease(m, 35.0)


@shape('profile', 'a drawn section carried along a path: kit walls, cornices, string courses, rails, city walls. Its ends are frozen: the middle may wave, the ends never move, so pieces meet', dict(_PATH, **{
    'over': ('piece', None, 'instead of a path: along an earlier wall, outside its face; heights count from its foot line'), 'section': ('list', None, '[[out, up], ...] (required): drawn upward, out over the path; under 0: behind it'), 'level_m': ('num', 0, 'added to every height'), 'columns': ('int', 1, 'cuts along each side: 4 or more to wave'),
    'wave_m': ('num', 0, 'the middle of each side further out by this (under 0: back); the lowest point stays'), 'jitter_m': ('num', 0, 'corners inside a side moved by up to this'), 'gaps': ('bool', False, 'over: stops at doors'), 'top_material': ('material', None, 'faces that look up'), 'back': ('material', None, 'faces that look away from outside'), 'under': ('material', None, 'faces that look down'), 'smooth_deg': _SMOOTH}), role='trim',
    faults=lambda k: _path_faults(k) + ([] if k['section'] and len(k['section']) >= 2 and all(isinstance(p, list) and len(p) == 2 and all(map(scenery._isnum, p)) for p in k['section']) else ['section: two or more [out, up]']) + ([] if 1 <= k['columns'] <= 32 else ['columns: 1 to 32']))
def _profile(k, R, job):
    z, W = _along_wall(k, job); S = [(float(a), b + k['level_m']) for a, b in k['section']]; m = scenery.Mesh(); base = job.skin(); by = {x: job.skin(x) or base for x in ('top_material', 'back', 'under')}; j = k['jitter_m']; g = None
    def skin(i): a, b = S[i], S[(i + 1) % len(S)]; l = math.dist(a, b) or 1.0; o, u = (b[1] - a[1]) / l, -(b[0] - a[0]) / l; return by['top_material'] if u > .7 else by['under'] if u < -.7 else by['back'] if o < -.7 else base
    if z and k['gaps']: lo, hi = min(b for _, b in S), max(b for _, b in S); g = {i: [(o['x'] - .02, o['x'] + o['w'] + .02) for o in s['openings'] if o['sill'] < hi and max(q[1] for q in o['Q']) > lo] for i, s in enumerate((z.data.get('W') or W)['sides'])}
    _sweep(m, W, S, skin, R, (lambda i: (R(-j, j), R(-j, j) if 0 < i < len(S) - 1 else 0.0)) if j else None, k['columns'], k['wave_m'], g); ring = math.dist(S[0], S[-1]) < 1e-6; deg = k['smooth_deg'] or (50.0 if W['round'] else 30.0); G.crease(m, deg)
    if (k['wave_m'] or j) and not W['closed']: o = scenery.Mesh(); _sweep(o, W, S, skin, scenery.Rolls(1, 'plain'), None, 1, 0.0, g); _freeze(m, W, G.crease(o, deg))
    if z: job.solid(rests_on=[k['over']])
    job.solid(thick_m=max(.01, max(a for a, _ in S) - min(a for a, _ in S)), data=dict(part='ornament', section=[list(p) for p in S], open=[] if ring else ['between the first and the last point'], path=[list(job.place((s['a'][0], 0, s['a'][1])))[::2] for s in W['sides']] + ([] if W['closed'] else [list(job.place((W['sides'][-1]['b'][0], 0, W['sides'][-1]['b'][1])))[::2]]), closed=W['closed'], foot_m=job.place((0, W['y'] + min(b for _, b in S), 0))[1], top_m=job.place((0, W['y'] + max(b for _, b in S), 0))[1])); return m


def _freeze(m, W, plain):
    """at the two ends every corner takes its normal from the plain section, so that a waved piece shades like its neighbour"""
    for q in (W['sides'][0]['a'], W['sides'][-1]['b']):
        for d in (W['sides'][0]['d'], W['sides'][-1]['d']):
            at = lambda p: abs((p[0] - q[0]) * d[0] + (p[2] - q[1]) * d[1]) < 1e-5; have = [i for i, p in enumerate(plain.P) if at(p)]
            for i, p in enumerate(m.P):
                near = [plain.N[h] for h in have if math.dist(plain.P[h], p) < 1e-5] if at(p) else []
                if near: m.N[i] = max(near, key=lambda n: _dot(n, m.N[i]))


def _row(k): return [_mul(k['step_m'], i) for i in range(k['count'])]


@shape('bracket', 'what holds something that juts out: a brace, a corbel, a curved or carved bracket. Pivot: its top corner at the wall; it reaches out along +Z and down', {
    'type': (('brace', 'curve', 'corbel', 'wedge', 'scroll', 'tiers'), 'brace', 'brace: a slanting bar; curve: solid, hollowed; corbel: rounded stone steps; wedge: a cut stone; scroll: an S; tiers: blocks and arms that widen upward, of timber'), 'out_m': ('num', 0.6, ''), 'down_m': ('num', 0.7, ''), 'width_m': ('num', 0.14, ''),
    'bar_m': ('num', 0.14, 'brace, curve: how thick at its thinnest'), 'steps': ('int', 3, 'corbel, tiers'), 'count': ('int', 1, 'a row'), 'step_m': ('vec3', [1.5, 0, 0], ''), 'edge': ('material', None, 'the narrow faces')}, role='trim',
    faults=lambda k: [] if min(k['out_m'], k['down_m'], k['width_m'], k['bar_m']) > 0 and 1 <= k['steps'] <= 8 and 1 <= k['count'] <= 64 and k['bar_m'] < min(k['out_m'], k['down_m']) else ['sizes over 0, bar_m under out_m and down_m, steps 1 to 8, count 1 to 64'])
def _bracket(k, R, job):
    o, d, w, b, t, n = k['out_m'], k['down_m'], k['width_m'], k['bar_m'], k['type'], k['steps']; m = scenery.Mesh(); skin, edge = job.skin(), job.skin('edge') or job.skin()       # the outline as (out, up)
    if t == 'brace': c = math.hypot(o, d); Q = [(0, -d), (0, -d + b * c / o), (o - b * c / d, 0), (o, 0)]
    elif t == 'curve': Q = [(0, 0), (0, -d)] + [(b * .6 + (o - b * .6) * (1 - math.cos(a)), -d + (d - b * .6) * math.sin(a)) for a in (math.pi / 2 * i / 4 for i in range(5))] + [(o, 0)]
    elif t == 'wedge': Q = [(0, 0), (0, -d), (o * .35, -d * .8), (o, -d * .35), (o, 0)]
    elif t == 'scroll': Q = [(0, 0), (0, -d), (o * .22, -d * .93), (o * .36, -d * .7), (o * .42, -d * .48), (o * .62, -d * .4), (o * .9, -d * .36), (o, -d * .2), (o, 0)]
    else:
        Q = [(0, 0), (0, -d)]
        for i in range(n): x, y = o * (i + 1) / n, -d * (1 - (i + 1.0) / n); x0, y0 = o * i / n, -d * (1 - float(i) / n); Q += [(x0 + (x - x0) * .6, y0), (x, y0 + (y - y0) * .45), (x, y)] if t == 'corbel' else [(x, y0), (x, y0 + (y - y0) * .55), (x0 + (x - x0) * .7, y0 + (y - y0) * .55), (x0 + (x - x0) * .7, y)]
        if t == 'tiers': Q = Q[:-2] + [(o, 0)]
    Q = [p for i, p in enumerate(Q) if math.dist(p, Q[i - 1]) > 1e-6]; Q = Q if G.area(Q) > 0 else Q[::-1]; Q = [(-x, y) for x, y in Q][::-1]                                                                        # seen from +X, out (+Z) is to the left
    for s in _row(k): _prism(m, Q, lambda x, y, z: (s[0] + z, s[1] + y, s[2] - x), w / 2, -w / 2, skin, edge, R)
    job.solid(thick_m=min(w, b), data=dict(part='brace' if t in ('brace', 'curve') else 'corbel', type=t, out_m=o, down_m=d, count=k['count'], top=list(job.place((0, 0, 0))), step_m=list(qrot(job.q, tuple(k['step_m']))), open=[])); return G.crease(m, 32.0)


@shape('buttress', 'a pier that props a wall: plain, stepped, or flying (a pier apart, and a half arch over to the wall). Pivot: on the ground at the wall\'s face; it stands out along +Z', {
    'type': (('plain', 'stepped', 'flying'), 'stepped', ''), 'height_m': ('num', 4, 'where it ends on the wall'), 'out_m': ('num', 1.2, 'how far out at the ground; flying: to the far side of the pier'), 'width_m': ('num', 0.8, ''), 'steps': ('int', 2, 'stepped: set-offs'), 'pier_m': ('num', 1, 'flying: depth of the pier'), 'bar_m': ('num', 0.5, 'flying: depth of the arch'),
    'sink_m': ('num', 0.2, 'into the ground'), 'count': ('int', 1, ''), 'step_m': ('vec3', [4, 0, 0], ''), 'cap': ('material', None, 'the sloping tops')}, role='wall',
    faults=lambda k: [] if min(k['height_m'], k['out_m'], k['width_m'], k['pier_m'], k['bar_m']) > 0 and k['sink_m'] >= 0 and 1 <= k['steps'] <= 5 and 1 <= k['count'] <= 40 and (k['type'] != 'flying' or k['pier_m'] < k['out_m'] - .3) else ['sizes over 0, steps 1 to 5, count 1 to 40; flying: pier_m well under out_m'])
def _buttress(k, R, job):
    H, o, w, s, t = k['height_m'], k['out_m'], k['width_m'], -k['sink_m'], k['type']; m = scenery.Mesh(); skin, cap = job.skin(), job.skin('cap') or job.skin(); tops = []
    if t == 'plain': L = [[(0, s), (o, s), (o * .35, H * .97), (0, H)]]
    elif t == 'stepped':
        n = k['steps']; Q = [(0, s), (o, s)]
        for i in range(n): x0, x1 = o * (1 - i / (n + .35)), o * (1 - (i + 1) / (n + .35)) if i < n - 1 else 0.0; y = H * ((i + 1.0) / n) ** .8; f = min((x0 - x1) * 1.4, .4 * H / n); Q += [(x0, y - f), (x1, y)]
        L = [Q]
    else:
        p, b = k['pier_m'], k['bar_m']; x = o - p; r = x; y0 = H - b - r * .8; y0 = max(y0, .2 * H); n = 5
        arc = [(x * math.cos(math.pi / 2 * i / n), y0 + (H - b - y0) * math.sin(math.pi / 2 * i / n)) for i in range(n + 1)]; ph = y0 + (H - y0) * .45; L = [[(x, s), (o, s), (o, ph), (o - p / 2, ph + p * .6), (x, ph + .08)] + [(0, H), arc[-1]] + arc[-2:0:-1] + [(x, y0)]]
    for g in _row(k):
        for Q in L:
            Q = [q for i, q in enumerate(Q) if math.dist(q, Q[i - 1]) > 1e-6]; Q = Q if G.area(Q) > 0 else Q[::-1]; Q = [(-a, b) for a, b in Q][::-1]; at = lambda x, y, z: (g[0] + z, g[1] + y, g[2] - x); foot = {i for i in range(len(Q)) if abs(Q[i][1] - s) < 1e-6 and abs(Q[(i + 1) % len(Q)][1] - s) < 1e-6}; up = {i for i in range(len(Q)) if G._dir(Q[i], Q[(i + 1) % len(Q)])[0] < -.3 and i not in foot and G._dir(Q[i], Q[(i + 1) % len(Q)])[0] < 0}
            _prism(m, Q, at, w / 2, -w / 2, skin, skin, R, skip=foot | up); _prism(m, Q, at, w / 2, -w / 2, skin, cap, R, skip=set(range(len(Q))) - up, ends=(False, False))
        dp = k['pier_m'] if t == 'flying' else o; job.mark('collide.box', _add(g, (0, H / 2, o - dp / 2)), size=(w, H, dp))
    job.solid(thick_m=min(w, k['bar_m']) if t == 'flying' else w, data=dict(part='buttress', type=t, height_m=H, out_m=o, width_m=w, count=k['count'], open=['foot'])); return G.crease(m, 30.0)


@shape('panel', 'an upright slab: a plain wall, a partition, a door leaf. Runs along +X from its pivot, thick toward -Z, its face to +Z', {
    'size_m': ('vec3', [2, 2.6, 0.2], 'length, height, thickness'), 'back': ('material', None, 'the other side (default: the same)'),
    'rim': ('material', None, 'top and ends (default: the same)'), 'bottom': ('bool', False, 'closed below')},
    role='wall', faults=lambda k: ['size_m: over 0'] if min(k['size_m']) <= 0 else [])
def _panel(k, R, job):
    L, H, T = k['size_m']; m = scenery.Mesh(); front = job.skin(); back, rim = job.skin('back') or front, job.skin('rim') or front
    m.face([(0, 0, 0), (L, 0, 0), (L, H, 0), (0, H, 0)], front); m.face([(L, 0, -T), (0, 0, -T), (0, H, -T), (L, H, -T)], back)
    strip = lambda ps, long: m.face(ps, rim, [rim.along(a, b) for a, b in ((0, 0), (long, 0), (long, T), (0, T))])                 # a narrow face: along the trim, from the foot of its band
    strip([(0, H, 0), (L, H, 0), (L, H, -T), (0, H, -T)], L); strip([(L, 0, 0), (L, 0, -T), (L, H, -T), (L, H, 0)][1:] + [(L, 0, 0)], H); strip([(0, H, -T), (0, 0, -T), (0, 0, 0), (0, H, 0)], H)
    if k['bottom']: strip([(0, 0, -T), (L, 0, -T), (L, 0, 0), (0, 0, 0)], L)
    job.solid(thick_m=T, data={'part': 'panel', 'path': [list(job.place(p))[::2] for p in ((0, 0, 0), (L, 0, 0))], 'height_m': H}); job.mark('collide.box', (L / 2, H / 2, -T / 2), size=(L, H, T)); return m

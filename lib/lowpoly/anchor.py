"""Anchors: things attached to the body or to another piece are PHYSICALLY attached at every base point, in every frame.
Standard library only; character-agnostic (no character, class or layer is named here).

WHY. A spike built beside an arm wrap, a feather beside a headdress band, a trinket skull over the band: each was placed
by eye (a lift off the skin, a ray, an offset), then the band or the wrap was refit and the part was left hovering, with
nothing to say so. An anchor makes the attachment a declaration that a build step satisfies and a check proves.

API (positions in metres, bind pose; a "piece" is any object with P (positions), F (faces: (ids, group, uvs, attrs,
part)), WJ ({position: [(bone, weight)]}), D ({morph: {position: delta}}), bone and corners(): layers.Piece is one)
  anchor(pc, id, base, parent='skin', parent_parts=None, body=None, depth=SEAT_DEPTH, carry='rigid', weights=None,
         parent_tris=None) -> the anchor dict (kept in pc.anchors)
      base     the part's contact vertices (position indices): ALL of them. A list, or a list of lists for several contact
               groups (a strap's two ends, a clasp's two prongs).
      parent   'skin' (the base model), 'self' (another sub-part of this same piece: name it in parent_parts), or another
               piece's name (that piece must be passed to seat and be final: seat after the parent is conformed).
      parent_parts  the parent piece's face parts (Piece.face's `part`) that are the surface; None = all of it.
      parent_tris   an index subset of the parent surface's triangles (e.g. one limb's skin).
      body     what moves with the base: None (the connected pieces of the part that hold the base), a part name or a
               list of names (faces with that part), or a set of position indices.
      depth    how far the base is sunk below the parent surface, along its normal (default 1.5 mm).
      carry    'rigid' (the body follows its base's best-fit rotation and translation), 'translate' (the mean move),
               'blend' (each body vertex moves as its base vertices do, by inverse distance squared) or 'none'.
      weights  what the body's skin weights and morph deltas become: 'mean' (the base's mean: the part moves as one with
               its contact), 'blend' (inverse-distance blend of the base's), 'keep'. Default: 'mean' for a rigid or
               translated carry, 'blend' for a blended one.
  seat(pc, surfaces, ids=None) -> report     for every declared anchor (in order): (1) each base vertex goes to the
      nearest point of the parent surface, sunk `depth` along the parent's normal there; (2) it takes the parent's
      interpolated skin weights and EVERY morph delta at that point (barycentric on the parent triangle); (3) the body is
      carried and weighted as `carry` / `weights` say. surfaces: {'skin': Surface, '<piece name>': Surface or piece}.
  Surface(P, N, T, W, D, tris)   a parent surface over corners: positions, normals, triangles, per-corner [(bone, w)]
      and {morph: [delta per corner]}; nearest(p) -> (distance, signed distance, triangle, barycentrics, point, normal, card)
      (faces equally near go to the smaller signed distance; a card's two sides read unsigned); sample(tri, bary).
  model_surface(A, tris=None)    a gltf_io layout's first mesh as a Surface (the base skin: layers.skin_surface(G)).
  piece_surface(pc, parts=None, exclude=None)   a piece's faces (those parts) as a Surface, with its weights and morphs.
  cluster_frame(surf, p, growth, up, depth) -> (point, growth, up)   where a part that is NOT a ring of vertices sits: a leaf card, a twig, a
      cap. Its place is the nearest point of the surface, sunk; its direction is the asked growth, turned off the surface if it would run into it.
  seat with carry='cluster' and frame={'at': point, 'growth': dir, 'up': dir, 'angle_deg': n} on the anchor: for a card, whose root of one or two
      vertices (or three in a line) gives no rotation to fit. The body is turned so that its growth stands angle_deg off the surface normal
      (default: the angle it was authored with), leaning toward where it was aimed. Three or more root vertices off one line need none of this.
  size_gap(P, share=0.01)        an orphan gap that goes with the size: 1% of the height, never under ORPHAN_GAP. 2 mm is a hair on a 9 m tree
  find_floating(P, T, parts, ground, gap) -> [(name, centre, triangles)]   the orphan check for scenery: a part also counts as held where it CROSSES what holds it
      (a canopy fan whose hub sits inside the trunk is metres from its bark by vertices, and is held all the same)
  piece_sidecar(pc) -> dict      what the layer build writes beside the piece (<piece>_atlas.anchors.json): the face parts
      per triangle and the anchors in glTF corner indices.
THE CHECK
  check_joined(model, sidecar=None, clips=None, frames=12, tol=TOUCH_TOL, gap=ORPHAN_GAP) -> report
      model is a joined model (the base or a body variant with its layers' meshes appended, a body type baked in);
      the sidecar (<model>.anchors.json, written by the layer build) names the skin's and each part's triangle and vertex
      ranges, their face parts and anchors, and which parts are HELD (a weapon: grounded by its grip). Two checks:
      anchors  every base vertex's signed distance to its parent surface <= tol (touching or sunk) at the bind and in every
               frame of every clip; the worst per anchor and per contact group, and where.
      orphans  every connected component of every part must be GROUNDED at the bind: linked to the skin, or to a declared
               anchored part, by a chain of components each within `gap` of the next (a feather whose two sheets touch only
               each other is not); any that is not fails, by name (its part, face parts, centre, nearest distance and the
               rest of its island). A sidecar with "gap_share": 0.01 (scenery) sets the gap by the model's height instead of 2 mm.
  lp anchors <joined.gltf> [--sidecar file] [--frames N] [--out dir]   (the same, from the command line; exit 1 on a fail)
"""
import json, math, os, sys

SEAT_DEPTH = 0.0015        # a base vertex sits this far below its parent surface
TOUCH_TOL = 0.0005         # the check: a base vertex may stand at most this far off its parent
ORPHAN_GAP = 0.002         # an unanchored component further than this from the skin and from its own part's other components floats
LOOSE_GAP = 0.006         # (reported, not judged) the orphan check again at a worn piece's largest conform offset
TRACK_R = 0.015            # in motion a base vertex is measured against the parent triangles this near it at the bind


# ------------------------------------------------------------------ maths
def _sub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def _add(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
def _mul(a, s): return (a[0] * s, a[1] * s, a[2] * s)
def _dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def _cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def _norm(a):
    l = math.sqrt(_dot(a, a)); return (a[0] / l, a[1] / l, a[2] / l) if l > 1e-12 else (0.0, 0.0, 0.0)


def closest_on_tri(p, a, b, c):
    """the closest point to p on triangle abc and its barycentrics (Ericson's region test)"""
    ab, ac, ap = _sub(b, a), _sub(c, a), _sub(p, a); d1, d2 = _dot(ab, ap), _dot(ac, ap)
    if d1 <= 0 and d2 <= 0: return a, (1.0, 0.0, 0.0)
    bp = _sub(p, b); d3, d4 = _dot(ab, bp), _dot(ac, bp)
    if d3 >= 0 and d4 <= d3: return b, (0.0, 1.0, 0.0)
    vc = d1 * d4 - d3 * d2
    if vc <= 0 and d1 >= 0 and d3 <= 0:
        v = d1 / (d1 - d3); return _add(a, _mul(ab, v)), (1 - v, v, 0.0)
    cp = _sub(p, c); d5, d6 = _dot(ab, cp), _dot(ac, cp)
    if d6 >= 0 and d5 <= d6: return c, (0.0, 0.0, 1.0)
    vb = d5 * d2 - d1 * d6
    if vb <= 0 and d2 >= 0 and d6 <= 0:
        w = d2 / (d2 - d6); return _add(a, _mul(ac, w)), (1 - w, 0.0, w)
    va = d3 * d6 - d5 * d4
    if va <= 0 and (d4 - d3) >= 0 and (d5 - d6) >= 0:
        w = (d4 - d3) / ((d4 - d3) + (d5 - d6)); return _add(b, _mul(_sub(c, b), w)), (0.0, 1 - w, w)
    den = 1.0 / (va + vb + vc); v, w = vb * den, vc * den
    return _add(a, _add(_mul(ab, v), _mul(ac, w))), (1 - v - w, v, w)


def _box_dist(p, box):
    d = 0.0
    for k in range(3):
        lo, hi = box[k]
        e = lo - p[k] if p[k] < lo else p[k] - hi if p[k] > hi else 0.0
        d += e * e
    return math.sqrt(d)


def nearest_signed(p, P, N, T, tris, eps=1e-5, boxes=None):
    """the nearest point of triangles `tris` (indices into T over corner positions P, normals N) to p:
    (distance, signed distance, triangle, barycentrics, point, normal, card). The sign is the side of the interpolated
    normal. Faces equally near (within eps) resolve to the smaller signed distance (a point sunk midway into a thin closed
    band is inside both faces), EXCEPT the two sides of a card (equally near, opposite normals, opposite signs): a card has
    no inside, so the distance is unsigned there and `card` is True (seat sinks nothing into a card)"""
    best = None
    for ti in tris:
        if boxes is not None and best is not None and _box_dist(p, boxes[ti]) > best[0] + eps: continue
        t = T[ti]; a, b, c = P[t[0]], P[t[1]], P[t[2]]
        q, w = closest_on_tri(p, a, b, c); d = math.dist(p, q)
        if best is not None and d > best[0] + eps: continue
        n = _norm(tuple(w[0] * N[t[0]][k] + w[1] * N[t[1]][k] + w[2] * N[t[2]][k] for k in range(3)))
        if n == (0.0, 0.0, 0.0): n = _norm(_cross(_sub(b, a), _sub(c, a)))
        s = math.copysign(d, _dot(_sub(p, q), n)) if d > 1e-9 else 0.0
        if best is None or d < best[0] - eps: best = (d, s, ti, w, q, n, False); continue
        if (s < 0) != (best[1] < 0) and abs(s) > 1e-9 and abs(best[1]) > 1e-9 and _dot(n, best[5]) < -0.5:
            best = (d, d, ti, w, q, n, True) if s >= 0 else (best[0], best[0]) + best[2:6] + (True,)
        elif s < best[1] and not best[6]: best = (d, s, ti, w, q, n, False)
    return best


def _boxes(P, T, tris):
    return {ti: tuple((min(P[i][k] for i in T[ti]), max(P[i][k] for i in T[ti])) for k in range(3)) for ti in tris}


def _area2(P, t): return math.sqrt(_dot(*(2 * [_cross(_sub(P[t[1]], P[t[0]]), _sub(P[t[2]], P[t[0]]))])))


# ------------------------------------------------------------------ parent surfaces
class Surface:
    """a parent surface over corners: P positions, N normals, T triangles (outward wound), W per-corner [(bone, w)],
    D {morph: [delta per corner]}, tris the triangles it is made of (default all of T)"""
    def __init__(self, P, N, T, W=None, D=None, tris=None, name=''):
        self.P, self.N, self.T, self.W, self.D, self.name = P, N, T, W, D or {}, name
        self.tris = [ti for ti in (range(len(T)) if tris is None else tris) if _area2(P, T[ti]) > 1e-12]
        self.boxes = _boxes(P, T, self.tris)

    def nearest(self, p, tris=None):
        return nearest_signed(p, self.P, self.N, self.T, self.tris if tris is None else tris, boxes=self.boxes)

    def sample(self, ti, w):
        """the interpolated skin weights (top four, normalised) and morph deltas at barycentrics w of triangle ti"""
        t = self.T[ti]; acc = {}
        if self.W is not None:
            for k in range(3):
                for b, x in self.W[t[k]]:
                    if x > 0: acc[b] = acc.get(b, 0.0) + w[k] * x
        top = sorted(acc.items(), key=lambda kv: -kv[1])[:4]; tot = sum(x for _, x in top) or 1.0
        D = {m: tuple(sum(w[k] * d[t[k]][j] for k in range(3)) for j in range(3)) for m, d in self.D.items()}
        return [(b, x / tot) for b, x in top], D


def seg_tri(p, q, a, b, c):
    """does the segment pq cross triangle abc (both sides count; its plane alone does not)"""
    e1, e2, d = _sub(b, a), _sub(c, a), _sub(q, p); h = _cross(d, e2); det = _dot(e1, h)
    if abs(det) < 1e-15: return False
    f = 1.0 / det; s = _sub(p, a); u = f * _dot(s, h)
    if u < 0 or u > 1: return False
    k = _cross(s, e1); v = f * _dot(d, k)
    return v >= 0 and u + v <= 1 and 0 <= f * _dot(e2, k) <= 1


def size_gap(P, share=0.01): return max(ORPHAN_GAP, share * (max(p[1] for p in P) - min(p[1] for p in P))) if P else ORPHAN_GAP


def _held(P, T, A, B, bA, bB, gap):
    """do triangle sets A and B cross, or come within gap of each other"""
    box = lambda S, bx: [(min(bx[t][k][0] for t in S) - gap, max(bx[t][k][1] for t in S) + gap) for k in range(3)]
    near = lambda S, bx, b: [t for t in S if all(bx[t][k][0] <= b[k][1] and bx[t][k][1] >= b[k][0] for k in range(3))]
    B = near(B, bB, box(A, bA))
    if not B: return False
    A = near(A, bA, box(B, bB))
    for X, Y, by in ((A, B, bB), (B, A, bA)):
        for e in {(min(a, b), max(a, b)) for t in X for a, b in ((T[t][0], T[t][1]), (T[t][1], T[t][2]), (T[t][2], T[t][0]))}:
            p, q = P[e[0]], P[e[1]]; lo, hi = [min(p[k], q[k]) for k in range(3)], [max(p[k], q[k]) for k in range(3)]
            for t in Y:
                b = by[t]
                if b[0][0] <= hi[0] and b[0][1] >= lo[0] and b[1][0] <= hi[1] and b[1][1] >= lo[1] and b[2][0] <= hi[2] and b[2][1] >= lo[2] and seg_tri(p, q, P[T[t][0]], P[T[t][1]], P[T[t][2]]): return True
    for X, Y, by in ((A, B, bB), (B, A, bA)):
        for i in {i for t in X for i in T[t]}:
            if any(_box_dist(P[i], by[t]) <= gap and math.dist(P[i], closest_on_tri(P[i], P[T[t][0]], P[T[t][1]], P[T[t][2]])[0]) <= gap for t in Y): return True
    return False


def find_floating(P, T, parts, ground, gap):
    """parts: [(name, [triangle indices])]; ground: the triangles everything must be held by. Every connected piece of every part is held when it crosses
    or comes within gap of the ground or of a piece that is held. Returns [(name, centre, triangles)] of those that are not"""
    comps = [(n, c) for n, ts in parts for c in tri_components(P, T, [t for t in ts if _area2(P, T[t]) > 1e-12])]; ground = [t for t in ground if _area2(P, T[t]) > 1e-12]
    bx = _boxes(P, T, ground + [t for _, c in comps for t in c]); left = [i for i, (_, c) in enumerate(comps) if not _held(P, T, c, ground, bx, bx, gap)]
    held = [i for i in range(len(comps)) if i not in set(left)]
    while held and left:                                       # each newly held piece may hold others: only the ones still loose are tested
        now = [i for i in left if any(_held(P, T, comps[i][1], comps[j][1], bx, bx, gap) for j in held)]
        held, left = now, [i for i in left if i not in set(now)]
    out = []
    for i in left:
        cs = {v for t in comps[i][1] for v in T[t]}; out.append((comps[i][0], [round(sum(P[v][k] for v in cs) / len(cs), 3) for k in range(3)], len(comps[i][1])))
    return out


def _turn_to(a, b):
    """the shortest rotation (3 rows) that takes unit a to unit b"""
    v, c = _cross(a, b), _dot(a, b)
    if c < -0.999999:
        x = _norm(_cross(a, (1.0, 0.0, 0.0) if abs(a[0]) < 0.9 else (0.0, 1.0, 0.0))); return tuple(tuple(2 * x[i] * x[j] - (i == j) for j in range(3)) for i in range(3))
    k = 1.0 / (1.0 + c); x, y, z = v
    return ((c + k * x * x, k * x * y - z, k * x * z + y), (k * x * y + z, c + k * y * y, k * y * z - x), (k * x * z - y, k * y * z + x, c + k * z * z))


def cluster_frame(surf, p, growth, up, depth=SEAT_DEPTH, angle_deg=None, tris=None):
    """(point sunk under surf nearest p, growth, up) for a part grown from one point: growth stands angle_deg off the surface's normal in the plane of the
    normal and the asked growth (None: keeps the asked direction, lifted to 85 degrees when it points into the surface). up is made square to it"""
    d, s, ti, w, q, n, card = surf.nearest(p, tris); g = _norm(growth); side = _sub(g, _mul(n, _dot(g, n)))
    if math.sqrt(_dot(side, side)) < 1e-6: side = _sub(up, _mul(n, _dot(up, n)))
    side = _norm(side); a = math.radians(angle_deg) if angle_deg is not None else (math.radians(85) if _dot(g, n) < math.cos(math.radians(85)) and not card else None)
    if a is not None: g = _norm(_add(_mul(n, math.cos(a)), _mul(side, math.sin(a))))
    u = _sub(up, _mul(g, _dot(up, g)))
    if math.sqrt(_dot(u, u)) < 1e-6: u = _sub(n, _mul(g, _dot(n, g)))
    return _sub(q, _mul(n, 0.0 if card else depth)), g, _norm(u)


def model_surface(A, tris=None, sub=0, name='skin'):
    """a gltf_io layout's mesh (corners of 16 floats: position, normal, uv, 4 weights, 4 joints) as a Surface"""
    import base64, struct
    s = A['subs'][sub]; raw = base64.b64decode(s['v']); n = len(raw) // 64
    V = [struct.unpack_from('<16f', raw, k * 64) for k in range(n)]
    I = struct.unpack('<%dH' % (len(base64.b64decode(s['i'])) // 2), base64.b64decode(s['i']))
    T = [I[3 * k:3 * k + 3] for k in range(len(I) // 3)]
    names = A['bones']
    W = [[(names[int(round(v[12 + q]))], v[8 + q]) for q in range(4) if v[8 + q] > 0] for v in V]
    D = {}
    for m in s.get('morphs', []):
        d = struct.unpack('<%df' % (3 * n), base64.b64decode(m['d'])); D[m['name']] = [d[3 * k:3 * k + 3] for k in range(n)]
    return Surface([v[:3] for v in V], [v[3:6] for v in V], T, W, D, tris, name)


def piece_surface(pc, parts=None, exclude=None, name=None):
    """a piece's faces as a Surface (its corners as the glTF will have them: smooth normals per smoothing group, so a
    two-sided card keeps both sides), with its skin weights (WJ, default 1.0 to its bone) and morph deltas (D)"""
    C, tris = pc.corners()
    parts = None if parts is None else ({parts} if isinstance(parts, str) else set(parts))
    exclude = set() if exclude is None else ({exclude} if isinstance(exclude, str) else set(exclude))
    keep = [k for k, f in enumerate(pc.F) if (parts is None or f[4] in parts) and f[4] not in exclude]
    P = [tuple(pc.P[i]) for i, _, _ in C]; N = [tuple(n) for _, n, _ in C]
    W = [pc.WJ.get(i, [(pc.bone, 1.0)]) for i, _, _ in C]
    D = {m: [tuple(pc.D.get(m, {}).get(i, (0.0, 0.0, 0.0))) for i, _, _ in C] for m in pc.D}
    return Surface(P, N, [tuple(t) for t in tris], W, D, keep, name or pc.name)


# ------------------------------------------------------------------ declaring and seating
def anchor(pc, id, base, parent='skin', parent_parts=None, body=None, depth=SEAT_DEPTH, carry='rigid', weights=None,
           parent_tris=None, frame=None):
    """declare that part `id` of piece pc is attached at ALL of `base` to `parent` (module docstring). Returns the dict"""
    groups = [list(g) for g in base] if base and isinstance(base[0], (list, tuple, set)) else [list(base)]
    if not any(groups): raise ValueError('anchor %s: no base vertices' % id)
    if (carry == 'cluster') != (frame is not None): raise ValueError('anchor %s: carry "cluster" and a frame go together' % id)
    if carry not in ('rigid', 'translate', 'blend', 'none', 'cluster'): raise ValueError('anchor %s: carry %r' % (id, carry))
    weights = weights or ('blend' if carry == 'blend' else 'mean')
    if weights not in ('mean', 'blend', 'keep'): raise ValueError('anchor %s: weights %r' % (id, weights))
    if parent == 'self' and not parent_parts: raise ValueError('anchor %s: a "self" parent needs parent_parts' % id)
    a = {'id': id, 'base': groups, 'parent': parent, 'parent_parts': ([parent_parts] if isinstance(parent_parts, str) else
         list(parent_parts)) if parent_parts else None, 'parent_tris': list(parent_tris) if parent_tris is not None else None,
         'body': body, 'depth': float(depth), 'carry': carry, 'weights': weights}
    if frame is not None: a['frame'] = dict(frame)
    if not hasattr(pc, 'anchors'): pc.anchors = []
    pc.anchors = [x for x in pc.anchors if x['id'] != id] + [a]
    return a


def _components(pc, faces):
    par = {}
    def f(x):
        while par.setdefault(x, x) != x: par[x] = par[par[x]]; x = par[x]
        return x
    for k in faces:
        ids = pc.F[k][0]
        for i in ids[1:]: par[f(i)] = f(ids[0])
    comp = {}
    for k in faces:
        for i in pc.F[k][0]: comp.setdefault(f(i), set()).add(i)
    return list(comp.values())


def _body_of(pc, a, flat):
    parent_self = a['parent'] in ('self', pc.name)
    faces = [k for k, F in enumerate(pc.F) if not (parent_self and F[4] in (a['parent_parts'] or ()))]
    b = a['body']
    if b is None:
        out = set()
        for c in _components(pc, faces):
            if c & set(flat): out |= c
        return out | set(flat)
    if isinstance(b, str) or (isinstance(b, (list, tuple)) and b and isinstance(b[0], str)):
        names = {b} if isinstance(b, str) else set(b)
        return {i for k in faces if pc.F[k][4] in names for i in pc.F[k][0]} | set(flat)
    return set(b) | set(flat)


def _rigid_fit(src, dst):
    """the rotation (3x3) and translation taking src onto dst in the least-squares sense (Horn's quaternion method, the
    eigenvector by power iteration); a translation only when the points are fewer than three or on a line"""
    n = len(src); cs = _mul(tuple(map(sum, zip(*src))), 1 / n); cd = _mul(tuple(map(sum, zip(*dst))), 1 / n)
    I3 = ((1, 0, 0), (0, 1, 0), (0, 0, 1))
    if n < 3: return I3, _sub(cd, cs)
    p0 = max(src, key=lambda p: math.dist(p, cs)); p1 = max(src, key=lambda p: math.dist(p, p0))
    ax = _norm(_sub(p1, p0))
    off = max(math.dist(p, _add(p0, _mul(ax, _dot(_sub(p, p0), ax)))) for p in src)
    if off < 1e-4 or ax == (0.0, 0.0, 0.0): return I3, _sub(cd, cs)
    S = [[0.0] * 3 for _ in range(3)]
    for p, q in zip(src, dst):
        a, b = _sub(p, cs), _sub(q, cd)
        for i in range(3):
            for j in range(3): S[i][j] += a[i] * b[j]
    (xx, xy, xz), (yx, yy, yz), (zx, zy, zz) = S
    Nm = [[xx + yy + zz, yz - zy, zx - xz, xy - yx], [yz - zy, xx - yy - zz, xy + yx, zx + xz],
          [zx - xz, xy + yx, -xx + yy - zz, yz + zy], [xy - yx, zx + xz, yz + zy, -xx - yy + zz]]
    sh = sum(abs(x) for r in Nm for x in r) + 1e-12
    for i in range(4): Nm[i][i] += sh
    q = [1.0, 0.0, 0.0, 0.0]
    for _ in range(500):
        r = [sum(Nm[i][j] * q[j] for j in range(4)) for i in range(4)]; l = math.sqrt(sum(x * x for x in r)) or 1.0
        r = [x / l for x in r]
        if max(abs(r[i] - q[i]) for i in range(4)) < 1e-12: q = r; break
        q = r
    w, x, y, z = q
    R = ((1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)),
         (2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)),
         (2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)))
    rot = lambda p: tuple(_dot(R[i], p) for i in range(3))
    return R, _sub(cd, rot(cs))


def _merge(wjs, ws):
    acc = {}
    for wj, s in zip(wjs, ws):
        for b, x in wj: acc[b] = acc.get(b, 0.0) + s * x
    top = sorted(acc.items(), key=lambda kv: -kv[1])[:4]; tot = sum(x for _, x in top) or 1.0
    return [(b, x / tot) for b, x in top]


def seat(pc, surfaces, ids=None):
    """seat every declared anchor of pc (or those in ids), in declaration order (module docstring). Returns a report per
    anchor: the base's largest move, its signed distances after seating (all <= -depth + float noise), the body size,
    the carry's rotation in degrees and the bones the base took"""
    rep = {}
    for a in list(getattr(pc, 'anchors', [])):
        if ids is not None and a['id'] not in ids: continue
        par = a['parent']
        if par in ('self', pc.name): surf = piece_surface(pc, a['parent_parts'])
        else:
            if par not in surfaces: raise KeyError('anchor %s: no surface for parent %r (pass it to seat)' % (a['id'], par))
            s = surfaces[par]; surf = s if isinstance(s, Surface) else piece_surface(s, a['parent_parts'])
        tris = [ti for ti in a['parent_tris'] if ti in surf.boxes] if a.get('parent_tris') is not None else None
        flat = list(dict.fromkeys(i for g in a['base'] for i in g))
        body = _body_of(pc, a, flat) - set(flat)
        old = {i: tuple(pc.P[i]) for i in set(flat) | body}
        new, moved = {}, 0.0
        for i in flat:
            d, s_, ti, w, q, n, card = surf.nearest(old[i], tris)
            new[i] = _sub(q, _mul(n, 0.0 if card else a['depth'])); moved = max(moved, math.dist(old[i], new[i]))
            wj, D = surf.sample(ti, w)
            pc.WJ[i] = wj
            for m in set(D) | set(pc.D):
                pc.D.setdefault(m, {})[i] = D.get(m, (0.0, 0.0, 0.0))
        angle = 0.0
        if a['carry'] == 'cluster':
            f = a['frame']; at, g0, u0 = tuple(f['at']), _norm(f['growth']), _norm(f['up']); q, g1, u1 = cluster_frame(surf, at, g0, u0, a['depth'], f.get('angle_deg'), tris)
            R = _turn_to(g0, g1); angle = math.degrees(math.acos(max(-1.0, min(1.0, (R[0][0] + R[1][1] + R[2][2] - 1) / 2))))
            for i in body: pc.P[i] = _add(tuple(_dot(R[k], _sub(old[i], at)) for k in range(3)), q)      # the root keeps its own seating: every root vertex on the parent
        elif body and a['carry'] != 'none':
            if a['carry'] in ('rigid', 'translate'):
                R, t = _rigid_fit([old[i] for i in flat], [new[i] for i in flat]) if a['carry'] == 'rigid' else \
                    (((1, 0, 0), (0, 1, 0), (0, 0, 1)), _mul(tuple(map(sum, zip(*[_sub(new[i], old[i]) for i in flat]))), 1 / len(flat)))
                angle = math.degrees(math.acos(max(-1.0, min(1.0, (R[0][0] + R[1][1] + R[2][2] - 1) / 2))))
                for i in body: pc.P[i] = _add(tuple(_dot(R[k], old[i]) for k in range(3)), t)
            else:
                for i in body:
                    ws = [1.0 / max(math.dist(old[i], old[j]), 1e-6) ** 2 for j in flat]; tw = sum(ws)
                    dv = tuple(sum(w * (new[j][k] - old[j][k]) for w, j in zip(ws, flat)) / tw for k in range(3))
                    pc.P[i] = _add(old[i], dv)
        for i in flat: pc.P[i] = new[i]
        if body and a['weights'] != 'keep':
            morphs = set(pc.D)
            for i in body:
                ws = [1.0] * len(flat) if a['weights'] == 'mean' else \
                    [1.0 / max(math.dist(old[i], old[j]), 1e-6) ** 2 for j in flat]
                tw = sum(ws); pc.WJ[i] = _merge([pc.WJ[j] for j in flat], ws)
                for m in morphs:
                    pc.D[m][i] = tuple(sum(w * pc.D[m].get(j, (0.0, 0.0, 0.0))[k] for w, j in zip(ws, flat)) / tw for k in range(3))
        after = [surf.nearest(pc.P[i], tris)[1] for i in flat]
        a['seated'] = {'base_moved_mm': round(1000 * moved, 2), 'signed_mm_max': round(1000 * max(after), 2),
                       'body_vertices': len(body), 'rotation_deg': round(angle, 2)}
        rep[a['id']] = dict(a['seated'], parent=par, base=len(flat),
                            bones=sorted({b for i in flat for b, x in pc.WJ[i] if x > 0.05}))
    return rep


def piece_sidecar(pc):
    """the json the layer build writes beside a piece's glTF: its name, each triangle's face part (glTF order) and its
    anchors with the base groups and body as glTF corner indices (every corner of each position)"""
    C, tris = pc.corners(); of = {}
    for ci, (i, _, _) in enumerate(C): of.setdefault(i, []).append(ci)
    out = []
    for a in getattr(pc, 'anchors', []):
        flat = [i for g in a['base'] for i in g]
        body = sorted(_body_of(pc, a, flat) - set(flat))
        out.append({'id': a['id'], 'parent': pc.name if a['parent'] == 'self' else a['parent'],
                    'parent_parts': a['parent_parts'], 'depth': a['depth'],
                    'base': [[c for i in g for c in of.get(i, [])] for g in a['base']],
                    'body': [c for i in body for c in of.get(i, [])], 'seated': a.get('seated')})
    return {'piece': pc.name, 'tri_part': [str(f[4]) for f in pc.F], 'anchors': out}


# ------------------------------------------------------------------ the check, on a joined model
def _read_corners(model):
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from lowpoly import gltf_io
    import base64, struct
    A, _ = gltf_io.read_gltf(model); s = A['subs'][0]; raw = base64.b64decode(s['v']); n = len(raw) // 64
    V = [struct.unpack_from('<6f', raw, k * 64) for k in range(n)]
    I = struct.unpack('<%dH' % (len(base64.b64decode(s['i'])) // 2), base64.b64decode(s['i']))
    return A, [v[:3] for v in V], [v[3:6] for v in V], [tuple(I[3 * k:3 * k + 3]) for k in range(len(I) // 3)]


def _poser(model):
    """posed(clip, phase) -> (corner positions, normals): the plugin's own skinning (preview.py, what lp check and
    self_cross use)"""
    import contextlib, io, tempfile
    sp = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tools', 'preview.py')
    head = open(sp, encoding='utf-8').read().split('# yaw 0 looks at')[0]
    g = {'__file__': sp, '__name__': 'anchor_pose'}; argv = sys.argv
    sys.argv = ['preview.py', os.path.abspath(model), tempfile.gettempdir(), '-', '0']
    try:
        with contextlib.redirect_stdout(io.StringIO()): exec(compile(head, sp, 'exec'), g)
    finally: sys.argv = argv
    return g['posed'], g['A']


def _key(p): return (round(p[0], 5), round(p[1], 5), round(p[2], 5))


def tri_components(P, T, tris):
    """the connected pieces of triangles `tris` (welded by position): a list of triangle lists"""
    par = {}
    def f(x):
        while par.setdefault(x, x) != x: par[x] = par[par[x]]; x = par[x]
        return x
    for ti in tris:
        k = [_key(P[i]) for i in T[ti]]; par[f(k[1])] = f(k[0]); par[f(k[2])] = f(k[0])
    comp = {}
    for ti in tris: comp.setdefault(f(_key(P[T[ti][0]])), []).append(ti)
    return list(comp.values())


def set_distance(P, N, T, comp, targets, gap, exact=True):
    """the least distance between triangle sets comp and targets (vertices of each against the other's triangles) as
    (distance, target triangle): exact up to `gap`; past it, with exact, the vertices of comp against every target (a
    bound good enough to report), else None"""
    cv = {i for ti in comp for i in T[ti]}
    box = [(min(P[i][k] for i in cv) - gap, max(P[i][k] for i in cv) + gap) for k in range(3)]
    inbox = lambda p: all(box[k][0] <= p[k] <= box[k][1] for k in range(3))
    near = [ti for ti in targets if all(min(P[i][k] for i in T[ti]) <= box[k][1] and max(P[i][k] for i in T[ti]) >= box[k][0] for k in range(3))]
    best = None
    if near:
        bx = _boxes(P, T, near)
        for i in cv:
            r = nearest_signed(P[i], P, N, T, near, boxes=bx)
            if best is None or r[0] < best[0]: best = (r[0], r[2])
        cb = _boxes(P, T, comp)
        for ti in near:
            for i in T[ti]:
                if not inbox(P[i]): continue
                r = nearest_signed(P[i], P, N, T, comp, boxes=cb)
                if best is None or r[0] < best[0]: best = (r[0], ti)
    if best is not None and best[0] <= gap: return best
    if not exact: return None
    if not targets: return best
    bx = _boxes(P, T, targets)
    for i in cv:
        r = nearest_signed(P[i], P, N, T, targets, boxes=bx)
        if r and (best is None or r[0] < best[0]): best = (r[0], r[2])
    return best


def find_orphans(P, N, T, parts, skin_tris, gap=ORPHAN_GAP):
    """parts: [{'name', 'tris': [a, b], 'tri_part': [...] or None, 'exempt': set of anchored corners, 'held': bool}].
    Every connected
    component of every part is a node; two nodes touch when they come within `gap` of each other, a node touches the skin
    when it comes within `gap` of it. A component is GROUNDED when a chain of touching components links it to the skin or
    to a declared anchored part (whose own check is the anchor check) or, in a held part, to the component the hand holds;
    every other component floats: a trinket over a
    band, a two-sided feather whose two sheets only touch each other. Returns (rows for every component, the floating ones
    with their nearest distance to the skin or to a grounded component and the rest of their island)"""
    comps = []
    for pt in parts:
        a, b = pt['tris']; tris = [ti for ti in range(a, b) if _area2(P, T[ti]) > 1e-12]
        first = len(comps)
        for k, c in enumerate(tri_components(P, T, tris)):
            cs = {i for ti in c for i in T[ti]}
            names = sorted({pt['tri_part'][ti - a] for ti in c}) if pt.get('tri_part') else []
            cen = _mul(tuple(map(sum, zip(*[P[i] for i in cs]))), 1 / len(cs))
            box = tuple((min(P[i][d] for i in cs) - gap, max(P[i][d] for i in cs) + gap) for d in range(3))
            comps.append({'row': {'part': pt['name'], 'component': k, 'sub_parts': names, 'tris': len(c),
                                  'centre': [round(x, 3) for x in cen]}, 'tris': c, 'box': box,
                          'anchored': bool(cs & pt.get('exempt', set())), 'held': False})
        if pt.get('held') and len(comps) > first:
            # a HELD part (a weapon in the hand): the component nearest the skin is what the hand holds, grounded by the
            # grip (its gap reported as grip_mm); the rest of the part must chain to it
            g = min(range(first, len(comps)), key=lambda i: set_distance(P, N, T, comps[i]['tris'], skin_tris, gap)[0])
            comps[g]['held'] = True
    n = len(comps); adj = [set() for _ in range(n)]; grounded = set()
    for i, c in enumerate(comps):
        if c['anchored']: grounded.add(i); c['row'].update(status='anchored', to='anchor'); continue
        if c['held']:
            grounded.add(i); c['row'].update(status='held', to='grip',
                                             grip_mm=round(1000 * set_distance(P, N, T, c['tris'], skin_tris, gap)[0], 2)); continue
        d = set_distance(P, N, T, c['tris'], skin_tris, gap, exact=False)
        if d is not None and d[0] <= gap: grounded.add(i); c['row'].update(status='ok', to='skin', nearest_mm=round(1000 * d[0], 2))
    for i in range(n):
        for j in range(i + 1, n):
            bi, bj = comps[i]['box'], comps[j]['box']
            if any(bi[d][1] < bj[d][0] or bj[d][1] < bi[d][0] for d in range(3)): continue
            d = set_distance(P, N, T, comps[i]['tris'], comps[j]['tris'], gap, exact=False)
            if d is not None and d[0] <= gap: adj[i].add(j); adj[j].add(i)
    via = {i: None for i in grounded}; todo = list(grounded)
    while todo:
        i = todo.pop()
        for j in adj[i]:
            if j not in via: via[j] = i; todo.append(j)
    rows, bad = [], []
    ground_tris = [ti for i in via for ti in comps[i]['tris']]
    for i, c in enumerate(comps):
        r = c['row']
        if i in via and i not in grounded:
            o = comps[via[i]]['row']; r.update(status='ok', to='%s #%d' % (o['part'], o['component']))
        elif i not in via:
            ds = set_distance(P, N, T, c['tris'], skin_tris, gap)
            dg = set_distance(P, N, T, c['tris'], ground_tris, gap) if ground_tris else None
            cand = [(x[0], 'skin') for x in [ds] if x] + [(x[0], 'a grounded part') for x in [dg] if x]
            d, to = min(cand) if cand else (float('inf'), '-')
            isl, todo, seen = [], [i], {i}
            while todo:
                k = todo.pop()
                for j in adj[k]:
                    if j not in seen: seen.add(j); todo.append(j)
            isl = sorted('%s #%d' % (comps[k]['row']['part'], comps[k]['row']['component']) for k in seen if k != i)
            r.update(status='FLOATS', nearest_mm=round(1000 * d, 2), to=to, island=isl)
            bad.append(r)
        rows.append(r)
    return rows, bad


def check_joined(model, sidecar=None, clips=None, frames=12, tol=TOUCH_TOL, gap=ORPHAN_GAP):
    """the anchor and orphan checks on a joined model (module docstring). Returns the report (json-safe)"""
    sidecar = sidecar or os.path.splitext(model)[0] + '.anchors.json'
    sc = json.load(open(sidecar, encoding='utf-8'))
    A, P0, N0, T = _read_corners(model)
    if sc.get('gap_share'): gap = size_gap(P0, sc['gap_share'])
    skin = [ti for ti in range(*sc['skin']['tris']) if _area2(P0, T[ti]) > 1e-12]
    by_piece = {}
    for pt in sc['parts']:
        by_piece[pt['name']] = pt
        if pt.get('piece'): by_piece.setdefault(pt['piece'], pt)
    anchors, missing = [], []
    for pt in sc['parts']:
        v0, (t0, t1) = pt['verts'][0], pt['tris']
        pt['exempt'] = set()
        for a in pt.get('anchors') or []:
            base = [[v0 + c for c in g] for g in a['base']]
            pt['exempt'] |= {c for g in base for c in g} | {v0 + c for c in a.get('body', [])}
            if a['parent'] == 'skin': ptris = skin
            else:
                pp = by_piece.get(a['parent'])
                if pp is None: missing.append('%s/%s: parent %s is not in this model' % (pt['name'], a['id'], a['parent'])); continue
                pa, pb = pp['tris']; want = set(a.get('parent_parts') or [])
                ptris = [ti for ti in range(pa, pb) if (not want or (pp.get('tri_part') and pp['tri_part'][ti - pa] in want))
                         and _area2(P0, T[ti]) > 1e-12]
            anchors.append({'name': '%s/%s' % (pt['name'], a['id']), 'parent': a['parent'], 'parts': a.get('parent_parts'),
                            'base': base, 'tris': ptris})
    # each base vertex is tracked against the parent triangles near it at the bind (the parent moves with it)
    for an in anchors:
        bx = _boxes(P0, T, an['tris']); an['near'] = {}
        for g in an['base']:
            for c in g:
                nb = [ti for ti in an['tris'] if _box_dist(P0[c], bx[ti]) <= TRACK_R]
                an['near'][c] = nb or an['tris']
    res = {an['name']: {'parent': an['parent'], 'parent_parts': an['parts'], 'bind_mm': None, 'worst_mm': None,
                        'worst_at': None, 'groups_worst_mm': [None] * len(an['base'])} for an in anchors}

    def measure(P, N, where):
        for an in anchors:
            r = res[an['name']]
            for gi, g in enumerate(an['base']):
                for c in g:
                    h = nearest_signed(P[c], P, N, T, an['near'][c])
                    if h is None: continue
                    s = 1000 * h[1]
                    if where == ('bind', 0.0): r['bind_mm'] = s if r['bind_mm'] is None else max(r['bind_mm'], s)
                    if r['worst_mm'] is None or s > r['worst_mm']: r['worst_mm'], r['worst_at'] = s, list(where)
                    gw = r['groups_worst_mm'][gi]
                    if gw is None or s > gw: r['groups_worst_mm'][gi] = s
    used_clips = []
    if anchors:
        measure(P0, N0, ('bind', 0.0))
        posed, PA = _poser(model)
        used_clips = list(clips or PA.get('anims', {}))
        for clip in used_clips:
            for k in range(frames):
                P, N = posed(clip, k / frames); measure([tuple(p) for p in P], [tuple(n) for n in N], (clip, round(k / frames, 3)))
    for nm, r in res.items():
        for key in ('bind_mm', 'worst_mm'):
            if r[key] is not None: r[key] = round(r[key], 2)
        r['groups_worst_mm'] = [None if x is None else round(x, 2) for x in r['groups_worst_mm']]
        r['pass'] = r['worst_mm'] is not None and r['worst_mm'] <= 1000 * tol
    rows, bad = find_orphans(P0, N0, T, sc['parts'], skin, gap)
    # the same at a looser gap (LOOSE_GAP, a worn piece's largest conform offset): what floats even then hovers, while
    # what passes there and not at `gap` is conformed at an offset (cloth 3-6 mm off the skin) rather than resting on it
    loose = [{'part': x['part'], 'component': x['component'], 'sub_parts': x['sub_parts'], 'nearest_mm': x['nearest_mm']}
             for x in find_orphans(P0, N0, T, sc['parts'], skin, LOOSE_GAP)[1]] if bad else []
    ok = all(r['pass'] for r in res.values()) and not bad
    return {'model': os.path.abspath(model), 'tolerance_mm': 1000 * tol, 'gap_mm': 1000 * gap, 'frames': frames,
            'clips': used_clips, 'anchors': res, 'anchors_declared': len(anchors), 'parent_missing': missing,
            'orphans': {'components': len(rows), 'floating': bad, 'anchored': sum(r['status'] == 'anchored' for r in rows),
                        'held': {'%s #%d' % (r['part'], r['component']): r['grip_mm'] for r in rows if r['status'] == 'held'},
                        'loose_gap_mm': 1000 * LOOSE_GAP, 'floating_at_loose_gap': loose, 'rows': rows, 'pass': not bad},
            'pass': ok}


def to_md(r):
    L = ['# lp anchors: %s' % os.path.basename(r['model']), '',
         '**%s**: %d anchors declared (base vertices must be <= %.1f mm off their parent at the bind and in %d frames of '
         'each of %d clips); %d components, %d anchored, %d floating (not linked to the skin by parts each within %.1f mm of the next)' % (
             'PASSED' if r['pass'] else 'FAILED', r['anchors_declared'], r['tolerance_mm'], r['frames'], len(r['clips']),
             r['orphans']['components'], r['orphans']['anchored'], len(r['orphans']['floating']), r['gap_mm']), '']
    if r['anchors']:
        L += ['| Anchor | Parent | Bind mm | Worst mm | Where | Per group | Status |', '|---|---|---|---|---|---|---|']
        for nm, a in sorted(r['anchors'].items(), key=lambda kv: -(kv[1]['worst_mm'] or 0)):
            L.append('| %s | %s%s | %s | %s | %s | %s | %s |' % (nm, a['parent'], ' (%s)' % ', '.join(a['parent_parts']) if a['parent_parts'] else '',
                     a['bind_mm'], a['worst_mm'], a['worst_at'], a['groups_worst_mm'], 'pass' if a['pass'] else 'FAIL'))
        L.append('')
    for m in r['parent_missing']: L.append('- not checked: ' + m)
    for k, v in r['orphans']['held'].items(): L.append('- held: %s, grip gap %s mm' % (k, v))
    if r['orphans']['floating_at_loose_gap'] or r['orphans']['floating']:
        L.append('- still floating at %.0f mm: %s' % (r['orphans']['loose_gap_mm'], ', '.join('%s #%d %s (%s mm)' % (
            x['part'], x['component'], '+'.join(x['sub_parts']), x['nearest_mm']) for x in r['orphans']['floating_at_loose_gap']) or 'none'))
    L.append('')
    if r['orphans']['floating']:
        L += ['| Floating part | Component | Sub-parts | Triangles | Nearest mm (to) | Centre | Island |', '|---|---|---|---|---|---|---|']
        for x in r['orphans']['floating']:
            L.append('| %s | %d | %s | %d | %s (%s) | %s | %s |' % (x['part'], x['component'], ', '.join(x['sub_parts']) or '-', x['tris'],
                                                                 x['nearest_mm'], x['to'], x['centre'], ', '.join(x['island']) or '-'))
    return '\n'.join(L) + '\n'


def main(argv):
    """lp anchors <joined.gltf> [--sidecar file] [--frames N] [--out dir]"""
    if not argv or argv[0] in ('-h', '--help'): print(__doc__); return 0
    opts, pos, i = {}, [], 0
    while i < len(argv):
        if argv[i].startswith('--'): opts[argv[i][2:]] = argv[i + 1]; i += 2
        else: pos.append(argv[i]); i += 1
    r = check_joined(pos[0], opts.get('sidecar'), frames=int(opts.get('frames', 12)))
    out = opts.get('out') or os.path.splitext(os.path.abspath(pos[0]))[0] + '_anchors'
    os.makedirs(out, exist_ok=True)
    json.dump(r, open(os.path.join(out, 'anchors_report.json'), 'w', encoding='utf-8'), indent=1)
    md = to_md(r); open(os.path.join(out, 'anchors_report.md'), 'w', encoding='utf-8').write(md)
    sys.stdout.write(md); print('\nreport: %s' % os.path.join(out, 'anchors_report.json'))
    return 0 if r['pass'] else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))

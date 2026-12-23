"""What stops a person at a thing: one box or one upright cylinder for a table, a well, a cart, a trunk, so that an engine needs no mesh collider. Standard library only.

  stops(inst) -> [mark]     marks as job.mark writes them ({'name': 'collide.box' | 'collide.cylinder', 'piece', 'at', 'q', 'size', 'node', 'extras'}), or [] when nothing is missing

lp scn export adds them to furniture, props and statues, and lp scn bundle tells them of the plain species of scenery, whose files stay as they were. The rules:
  - Only what is over LOW is in the way; what hangs on a wall or from a ceiling is not, nor is an item, nor what sways when one walks through it.
  - A thing whose own shapes already mark enough of it is left alone. A table that marks nothing but its battens is not enough.
  - The thing's outline is taken where a body is, from knee to head: a lamp's shade or a tree's crown stops nobody.
  - Where a person fits inside that outline (a shed, a stall, a cart shelter), each piece gets its own box instead, and one walks in."""
import math

LOW, HEAD, STEP = .45, 1.7, .1                       # metres: what one steps over or on; a body's height, less its hair; the raster
HANGS = ('wall', 'ceiling')


def _points(m, lo, hi):
    """points on the triangles of a mesh between two heights, closer than STEP to each other"""
    P = m.P; out = []
    for t, cut in zip(m.T, m.cut if getattr(m, 'cut', None) else [False] * len(m.T)):
        if cut: continue
        a, b, c = (P[i] for i in t)
        if min(a[1], b[1], c[1]) > hi or max(a[1], b[1], c[1]) < lo: continue
        n = min(60, max(1, int(max(math.dist(a, b), math.dist(b, c), math.dist(a, c)) / (STEP * .8)) + 1))
        for i in range(n + 1):
            for j in range(n + 1 - i):
                u, v = i / n, j / n; p = tuple(a[k] + (b[k] - a[k]) * u + (c[k] - a[k]) * v for k in range(3))
                if lo <= p[1] <= hi: out.append(p)
    return out


def _box(Q): return min(p[0] for p in Q), min(p[2] for p in Q), max(p[0] for p in Q), max(p[2] for p in Q)


def _roomy(Q, b):
    """share of an outline where a person half a metre wide could stand between the parts"""
    full = {(int(p[0] // STEP), int(p[2] // STEP)) for p in Q}; near = {(i + a, j + c) for i, j in full for a in range(-3, 4) for c in range(-3, 4) if a * a + c * c <= 8}
    C = [(i, j) for i in range(int(b[0] // STEP), int(b[2] // STEP) + 1) for j in range(int(b[1] // STEP), int(b[3] // STEP) + 1)]; return sum(c not in near for c in C) / max(1, len(C))


def _covered(M, b, top):
    """share of an outline that marks of the thing's own already hold, as high as they need to"""
    C = [(x, z) for i in range(12) for j in range(12) for x, z in [(b[0] + (b[2] - b[0]) * (i + .5) / 12, b[1] + (b[3] - b[1]) * (j + .5) / 12)]]; n = 0
    for x, z in C:
        for m in M:
            (cx, cy, cz), (qx, qy, qz, qw), (w, h, d) = m['at'], m['q'], m['size']; t = 2 * math.atan2(qy, qw); u, v = (x - cx) * math.cos(t) - (z - cz) * math.sin(t), (x - cx) * math.sin(t) + (z - cz) * math.cos(t)
            if abs(u) <= w / 2 and abs(v) <= d / 2 and cy + h / 2 >= .8 * top: n += 1; break
    return n / len(C)


def _mark(Q, top, piece=None):
    x0, z0, x1, z1 = _box(Q); w, d = max(.04, x1 - x0), max(.04, z1 - z0); x, z = (x0 + x1) / 2, (z0 + z1) / 2; r = max(math.hypot(p[0] - x, p[2] - z) for p in Q); round_ = r <= 1.09 * max(w, d) / 2 and min(w, d) > .8 * max(w, d)
    return {'name': 'collide.cylinder' if round_ else 'collide.box', 'piece': piece, 'at': (x, top / 2, z), 'q': (0.0, 0.0, 0.0, 1.0), 'size': (2 * r, top, 2 * r) if round_ else (w, top, d), 'node': None, 'extras': {'whole': piece is None}}


def stops(inst):
    d = inst.sp.d; B = inst.sp.bases[inst.base]; on = (d.get('support') or {}).get('on')
    if d['kind'] in ('tree',): return trunk(B)
    if d['kind'] == 'kit' and any(m['name'].startswith(('collide', 'walk')) for b in inst.sp.bases.values() for m in b.marks): return []                  # walls and floors say it themselves
    if d['kind'] not in ('furniture', 'prop', 'statue', 'rock', 'crystal', 'log', 'kit') or on in HANGS or getattr(inst, 'ruin', None) and inst.ruin['parts'].get('collapse'): return []
    if not B.mesh.P or max(p[1] for p in B.mesh.P) <= LOW: return []
    moves = {n for n, x in (d.get('nodes') or {}).items() if (x or {}).get('move')}; L = [(i, z.mesh) for i, z in B.pieces.items() if z.node not in moves] if B.pieces else [(None, B.mesh)]
    S = [(i, _points(m, .25, HEAD), max((p[1] for p in m.P), default=0)) for i, m in L if m.P]; S = [(i, Q, t) for i, Q, t in S if Q]; Q = [p for _, q, _ in S for p in q]
    if not Q or max(p[1] for p in Q) <= LOW: return []
    b = _box(Q); top = min(max(t for _, _, t in S), max(HEAD + .1, max(p[1] for p in Q)))
    if max(b[2] - b[0], b[3] - b[1]) < .1 or _covered([m for m in inst.marks() if m['name'].startswith('collide')], b, min(top, HEAD)) >= .6: return []
    if _roomy(Q, b) <= .12: return [_mark(Q, top)]
    done = {m['piece'] for m in inst.marks() if m['name'].startswith('collide')}
    return [_mark(q, min(t, HEAD + .1), i) for i, q, t in S if i not in done and max(p[1] for p in q) > LOW and max(_box(q)[2] - _box(q)[0], _box(q)[3] - _box(q)[1]) >= .04]


def trunk(B):
    """a tree is its trunk: the thickest line that starts at the ground, as wide as at a man's knee"""
    L = [l for l in B.lines.values() if l.at(0)[0][1] < .6 and l.at(1)[0][1] > 1]
    if not L: return []
    l = max(L, key=lambda l: l.at(0)[4]); c, _, _, _, r = next((l.at(t / 40) for t in range(41) if l.at(t / 40)[0][1] >= .5), l.at(0)); h = min(3.0, l.at(1)[0][1])
    return [{'name': 'collide.cylinder', 'piece': None, 'at': (c[0], h / 2, c[2]), 'q': (0.0, 0.0, 0.0, 1.0), 'size': (2 * r, h, 2 * r), 'node': None, 'extras': {'whole': True}}]

"""A finishing step for looks: openings that read as holes into a dark room. The interface is scn_registry.py, 4. Standard library only.

WHY. Nothing in the pipeline darkens a room: through a window one sees the far wall in full sun, of the same stone as the wall round it, and the window is gone. Two cheap things make it read, both in
vertex colours, so they cost no picture and no material:
  the reveal   the faces inside an opening get darker from the outer edge to the inner one; it stays when the roof is off, and reads as thickness
  the card     where the opening stands empty, or behind a door that opens, a flat dark face just behind the wall's inner face. It lies on the node that covers the room there (the roof, the floor above):
               roof on, one looks into the dark; the player goes in, that node hides, and the card with it. It has no collider, and has the role 'growth', so that nothing is asked to carry it
A species asks with "after": {"gloom": {}}. An opening gets no card without something overhead that hides (a gate in a city wall, a ruin open to the sky), nor behind a pane that never opens.
It runs after a collapse (20) and before growth (80), and reads the wall's plan as it is then."""
import math

from lowpoly import scenery, str_geom as G
from lowpoly.fx import _add, _cross, _dot, _mul, _sub, qrot
from lowpoly.scn_registry import after


def _back(z, p):
    """a point of the instance's space in the space of the piece's own plan"""
    pos, q, s, mirror = z.place; inv = lambda q, v: qrot((-q[0], -q[1], -q[2], q[3]), v); p = _mul(inv(q, _sub(p, pos)), 1.0 / s); p = (-p[0], p[1], p[2]) if mirror else p; return inv(z.data['q'], _sub(p, z.data['at']))


def _out(z, p):
    pos, q, s, mirror = z.place; p = _add(z.data['at'], qrot(z.data['q'], p)); p = (-p[0], p[1], p[2]) if mirror else p; return _add(pos, qrot(q, _mul(p, s)))


def walls(inst): return [z for z in inst.pieces if (z.data or {}).get('W') and z.data.get('part') == 'wall' and z.data['W']['closed'] and z.mesh.P]


def cover(inst, p, skip=None):
    """the lowest roof, floor or vault over a point, or None"""
    best = None
    for z in inst.pieces:
        if z is skip or z.role not in ('roof', 'floor', 'arch') or not z.mesh.P: continue
        lo, hi = z.box()
        if hi[1] <= p[1] or not (lo[0] <= p[0] <= hi[0] and lo[2] <= p[2] <= hi[2]): continue
        P = z.mesh.P
        for (a, b, c), (_, node) in zip(z.mesh.T, z.mesh.ink):
            a, b, c = P[a], P[b], P[c]; d = (b[0] - a[0]) * (c[2] - a[2]) - (c[0] - a[0]) * (b[2] - a[2])
            if abs(d) < 1e-9: continue
            u = ((p[0] - a[0]) * (c[2] - a[2]) - (c[0] - a[0]) * (p[2] - a[2])) / d; v = ((b[0] - a[0]) * (p[2] - a[2]) - (p[0] - a[0]) * (b[2] - a[2])) / d
            if u < -1e-6 or v < -1e-6 or u + v > 1 + 1e-6: continue
            y = a[1] + u * (b[1] - a[1]) + v * (c[1] - a[1])
            if y > p[1] + .05 and (best is None or y < best[0]): best = (y, z.node if node is None else node)
    return best


def _hides(inst, node):
    """the node, or the one above it that hides"""
    n = inst.node_index(node)
    while n is not None and not inst.nodes[n].hide: n = inst.nodes[n].parent
    return n


def _shut(inst, wall):
    """ids of openings filled by something solid that never moves"""
    out = set(); M = inst.sp.d['materials']
    for z in inst.pieces:
        if (z.data or {}).get('part') != 'infill' or z.k.get('of') != wall.id or z.owner != wall.owner: continue
        moves = lambda n: n is not None and (inst.nodes[n].move or moves(inst.nodes[n].parent))
        if not any(moves(inst.node_index(z.node if n is None else n)) for _, n in z.mesh.ink) and M.get((z.material or '').split('/')[0], {}).get('alpha', 'opaque') == 'opaque': out.update(z.data['fills'])
    return out


@after('gloom', 'openings read as holes: reveals darker toward the room, and a dark face behind each empty opening or door, which hides with the roof', {
    'reveal': ('num', 0.42, 'brightness of the reveal at its inner edge; 1: as it is'), 'inside': ('num', 0.88, 'brightness of the walls inside'), 'dark': ('num', 0.07, 'brightness of the dark face, at its head; twice that at its foot'), 'cards': ('bool', True, 'false: only the shades')}, order=55)
def _gloom(inst, s):
    for z in walls(inst):
        W = z.data['W']; T = W['T']
        def tone(p, n):
            q = _back(z, p); m = _sub(_back(z, _add(p, n)), q); l = math.sqrt(_dot(m, m)) or 1.0; best = 1.0; y = q[1] - W['y']
            for e in W['sides']:
                r = (q[0] - e['a'][0], q[2] - e['a'][1]); x = r[0] * e['d'][0] + r[1] * e['d'][1]; deep = -(r[0] * e['n'][0] + r[1] * e['n'][1]); f = (m[0] * e['n'][0] + m[2] * e['n'][1]) / l
                if not -.05 <= x <= e['L'] + .05 or not -.05 <= deep <= T + .05: continue
                if f < -.9 and deep > .5 * T: best = min(best, s['inside'])
                elif abs(f) < .75 and any(min(a for a, _ in o['Q']) - o['splay'] - .03 <= x <= max(a for a, _ in o['Q']) + o['splay'] + .03 and min(b for _, b in o['Q']) - .03 <= y <= max(b for _, b in o['Q']) + .03 for o in e['openings']): best = min(best, 1 - (1 - s['reveal']) * min(1.0, max(0.0, deep / T)))
            return (best,) * 3
        inst.shade(z, tone)
    if not s['cards']: return
    for z in walls(inst):
        W = z.data['W']; shut = _shut(inst, z); n = 0
        for e in W['sides']:
            for o in e['openings']:
                if o['id'] in shut: continue
                x0, x1 = min(q[0] for q in o['Q']), max(q[0] for q in o['Q']); mid = (x0 + x1) / 2; top = max(q[1] for q in o['Q']); low = min(q[1] for q in o['Q']); k = (x1 - x0 + 2 * o['splay'] + .06) / (x1 - x0)
                at = lambda x, y, far: _out(z, (e['a'][0] + e['d'][0] * x - e['n'][0] * (W['T'] - W['lean_in'] * y + far), y + W['y'], e['a'][1] + e['d'][1] * x - e['n'][1] * (W['T'] - W['lean_in'] * y + far)))
                over = cover(inst, at(mid, top - .1, .35), z); node = over and _hides(inst, over[1])
                if node is None: continue
                Q = [(mid + (a - mid) * k, b + .03 * (b > low + .05)) for a, b in o['Q']]; m = scenery.Mesh(); sk = inst.skin((z.k.get('inside') or z.material).split('/')[0]); P = [at(a, b, .015) for a, b in Q]; out = _sub(at(mid, low, 0), at(mid, low, 1.0)); T_ = G.triangulate(Q, list(range(len(Q))))
                a, b, c = T_[0]; T_ = T_ if _dot(_cross(_sub(P[b], P[a]), _sub(P[c], P[a])), out) > 0 else [(a, c, b) for a, b, c in T_]; m.pen(sk); I = [m.v(p, out, sk.plane(p, out)) for p in P]
                for t in T_: m.tri(*[I[i] for i in t])
                piece = inst.add('%s.dark%02d' % (z.name.replace('/', '.'), n), m, 'growth', sk.name, inst.nodes[node].name, data={'part': 'gloom', 'open': ['back'], 'of': z.id}); piece.rests = [z.id]; n += 1; y0, y1 = min(p[1] for p in P), max(p[1] for p in P)
                inst.shade(piece, lambda p, _: (s['dark'] * (2 - (p[1] - y0) / max(1e-6, y1 - y0)),) * 3)

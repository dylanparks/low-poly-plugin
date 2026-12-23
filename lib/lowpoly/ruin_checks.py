"""Checks of a dressed ruin (ruin.py): nothing left that could not stand, doors that still let one in, nothing growing in front of them. A species that is no ruin has none of them."""
from lowpoly import ruin
from lowpoly.fx import _dot, _sub
from lowpoly.scn_registry import check

FEW = 6


def _ruins(q): return [i for i in q.instances[:FEW] if getattr(i, 'ruin', None)] if 'ruin' in (q.species.d.get('after') or {}) else []


@check('ruin.stands', max=0, level='fail', note='parts of a ruin that nothing real could hold, after the ruin control has taken away what it could. Another seed, or name the piece that must stand in "spare" and prop it')
def _stands(q):
    R = [i for i in _ruins(q) if i.ruin['support']]
    for i in R:
        for t in i.ruin['left'][:3]: q.note('seed %s: %s' % (i.seed, t))
    return max(len(i.ruin['left']) for i in R) if R else None


@check('ruin.way', max=0, level='warn', note='doors of the building one can no longer go in at. Often right, if there is another way; if not: "sides": "out", a smaller "kept", or "weak_deg" away from the door')
def _way(q):
    n = None
    for i in _ruins(q)[:3]:
        W = ruin.ways(i); n = max(n or 0, sum(not w['open'] for w in W)) if W else n
        for w in W:
            if not w['open']: q.note('seed %s: %s is %s' % (i.seed, w['id'], w['text']))
    return n


@check('ruin.clear', max=0, level='fail', note='plants of the ruin that stand in a doorway or hang over a door: the player must see it, and walk there')
def _clear(q):
    n = None
    for i in _ruins(q):
        D = ruin.doors(i); hit = 0
        for z in i.pieces:
            if not z.name.split(':', 1)[-1].startswith('ruin_') or z.role != 'growth' and ':' not in z.name: continue
            P = z.mesh.P; c = [sum(p[j] for p in P) / len(P) for j in range(3)]
            for o in D:
                v = _sub(c, o['at']); a, b = _dot(v, o['out']), abs(v[0] * o['out'][2] - v[2] * o['out'][0])
                if -o['thick'] < a < 1.5 and b < o['width_m'] / 2 and -.3 < v[1] < o['height_m']: hit += 1; q.note('seed %s: %s in front of %s' % (i.seed, z.name, o['id'])); break
        n = max(n or 0, hit) if D else n
    return n


@check('ruin.colliders', max=0, level='fail', note='doors that stand open in the picture and are closed by what the export gives an engine to bump into (str_walk.py): a box over the gap, a heap in it')
def _colliders(q):
    from lowpoly import str_walk
    n = None
    for i in _ruins(q)[:2]:
        S = str_walk.shut(i); W = ruin.ways(i) if S else (); S = [(k, t) for j, k, t in S if W[j]['open']]; n = max(n or 0, len(S)) if ruin.doors(i) else n
        for k, t in S: q.note('seed %s: %s is open, and the colliders do not let one %s' % (i.seed, k, t))
    return n

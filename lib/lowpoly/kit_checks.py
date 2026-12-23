"""Checks for kits: every piece looked at, not only the first few, and every join proved. The interface is scn_registry.py, 3; the proof is kit.py.

str_checks.py looks at 4 instances of a species: enough for a house, too few for a kit of 25 pieces. The same questions are asked here of all the others."""
from lowpoly import scn_faults as F, str_checks
from lowpoly.scn_registry import check


def _bases(q):
    """an instance of every base, whatever the seeds picked"""
    if not hasattr(q, '_every'):
        from lowpoly import scenery
        have = {i.base: i for i in q.instances}; q._every = [have.get(b) or scenery.assemble(q.species, 0, base=b) for b in q.species.bases]
    return q._every


def _rest(q):
    seen = {i.base for i in str_checks._some(q)}; return [i for i in _bases(q) if i.base not in seen]


def _whole(q, i):
    """a piece as it is seen: an end of a roof has an open side that the next length closes, so it is looked at with that on it"""
    from lowpoly import scenery
    K = q.species.d.get('kit'); P = K['pieces'] if K else {}; me = P.get(i.base) or {}
    if me.get('as') != 'roof_end': return i
    n = next((b for b, p in P.items() if p['as'] == 'roof' and p.get('span', 1) == me.get('span', 1)), None); B = q.species.src['bases']
    if n is None: return i
    more = [dict(p, id='next_' + p['id'], at=[p.get('at', [0, 0, 0])[0] + K['cell_m']] + p.get('at', [0, 0, 0])[1:]) for p in B[n]['pieces'] if p['shape'] == 'roof']
    return scenery.assemble(scenery.Species(dict({k: v for k, v in q.species.src.items() if k != 'kit'}, bases={i.base: dict(B[i.base], pieces=B[i.base]['pieces'] + more)})), 0)


@check('scn.kit_pieces', max=0, level='fail', note='the pieces beyond the first four with a fault that fails there too: nothing carries it, two materials flicker, or one sees the back of a face')
def _pieces(q):
    if q.kind != 'kit' or not q.species.rich: return None
    n = 0; T = []; holes = _bases(q) if len(_bases(q)) > 3 else []                               # str_checks looks for holes in three only
    for i in _rest(q):
        r = str_checks._site(q, i)[1]; z = str_checks._kept(q, 'zf', i, lambda: F.zfights(i)); L = (r.text(3) if r.refused else []) + ['%s and %s lie in one plane (%.1f mm apart)' % (a, b, mm) for a, b, cm, at, mm in z[:3]]; n += bool(L); T += ['base %s: %s' % (i.base, t) for t in L]
    for i in holes:
        s = max([(s, w) for s, w in str_checks._kept(q, 'holes', i, lambda: F.see_through(_whole(q, i)))[:3]] or [(0, '')]); n += s[0] > .001
        if s[0] > .001: T.append('base %s: %.1f%% of the picture is a hole %s' % (i.base, 100 * s[0], s[1]))
    str_checks._tell(q, T, 10); return n


@check('scn.kit_pieces_warn', max=0, level='warn', note='the pieces beyond the first four that are daring, crack along a seam, or do not fit people')
def _warned(q):
    if q.kind != 'kit' or not q.species.rich: return None
    n = 0; T = []
    for i in _rest(q):
        r = str_checks._site(q, i)[1]; t = str_checks._kept(q, 'tj', i, lambda: F.tjunctions(i)); L = (r.text(3) if r.doubts and not r.refused else []) + (['%d corners in the middle of an edge, the first at (%.2f, %.2f, %.2f) of %s' % ((len(t),) + t[0][1] + (t[0][0],))] if t else []) + [x for f, x in F.sizes(i, None) if f > 1.0005]; n += bool(L); T += ['base %s: %s' % (i.base, x) for x in L]
    str_checks._tell(q, T, 10); return n


@check('scn.kit_joins', max=0, level='fail', note='pieces that do not meet: outlines more than 1 mm apart, a wall\'s end that meets nothing, a picture that breaks off at the join, a floor\'s edge without a point every half cell, a room nobody gets into')
def _joins(q):
    if not q.species.d.get('kit'): return None
    from lowpoly import kit
    P = kit.prove(q.species); str_checks._tell(q, P.faults, 10)
    if not P.faults: q.note('kit: %d wall and roof ends, %d floor edges, %d points compared in %d layouts; the worst %.3f mm apart' % (P.joins, P.floors, P.points, len(P.K['layouts']), 1000 * P.worst_m))
    return len(P.faults)


@check('scn.kit_walk', min=0.9, level='fail', note='the least share of any room\'s floor that a figure 0.6 m wide reaches from outside, on the exported "walk" surfaces between the exported "collide.box"es alone: what an engine will have')
def _walk(q):
    if not q.species.d.get('kit') or not q.species.d['kit']['layouts']: return None
    from lowpoly import kit
    worst = 1.0
    for n, L in q.species.d['kit']['layouts'].items():
        P = kit.Plan(q.species.d['kit'], L)
        if P.errors: continue
        for (s, r), v in kit.walked(q.species, P).items():
            worst = min(worst, v)
            if v < .9: q.note('%s: %.0f%% of the room %s in storey %d is reached' % (n, 100 * v, r, s))
    return worst

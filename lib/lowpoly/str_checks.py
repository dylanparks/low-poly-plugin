"""Checks for structures and objects: does it stand, can one enter, walk and sit, is it closed. The interface is scn_registry.py, 3. The work is done in str_support.py (what carries what)
and scn_faults.py (holes, flicker, seams, walking, sizes); this file says what counts as a fault. The numbers people can argue about are in profiles/structure/*.json.
Pictures and pixels a metre are the core's own rows: scn.textures, scn.mat_texel, scn.mat_ratio, scn.mat_seam."""
import math

from lowpoly import scn_faults as F, str_support
from lowpoly.scn_registry import check

BUILT, STANDS = ('building', 'kit'), ('furniture', 'prop', 'statue')
MOST = 4                                                     # different instances looked at: enough for the bases of a kit, and quick


def _some(q, most=MOST):
    """instances that differ: the first of each base, then others of other parts"""
    if not hasattr(q, '_some'):
        seen, first, rest = set(), [], []; bases = set()
        for i in q.instances if q.species.rich else []:
            k = i.base, tuple(sorted((p.part, p.socket) for p in i.placements))
            if k in seen: continue
            seen.add(k); (rest if i.base in bases else first).append(i); bases.add(i.base)
        q._some = first + rest
    return q._some[:max(most, len(q.species.bases)) if q.kind == 'kit' else most]          # every piece of a kit


def _kept(q, name, inst, make):
    K = q.__dict__.setdefault('_str', {}); k = name, id(inst)
    if k not in K: K[k] = make()
    return K[k]


def _site(q, i):
    """(the Site, its Report); on "ground" unless the species says otherwise"""
    def make():
        d = i.sp.d; c = d['bases'][i.base]['class'] or d['class']; s = str_support.Site(str_support.solids(i), d['kind'], d.get('support'), c, str_support.ruined(d, c)); return s, s.judge()
    return _kept(q, 'site', i, make)


def _where(q, i): return '' if len(q.species.bases) < 2 else 'base %s: ' % i.base


def _tell(q, rows, most=6):
    for t in list(dict.fromkeys(rows))[:most]: q.note(t)
    if len(set(rows)) > most: q.note('... %d more' % (len(set(rows)) - most))


# ------------------------------------------------------------------ does it stand
@check('scn.support', max=0, level='fail', note='parts that nothing real could carry like this: a floating piece, a span no beam of that material makes, a wall or tower that falls, an arch with nothing against its push. A fantasy excuses one by name: "support": {"because": {"span:lintel": {"reason": "magic_bind", "why": "..."}}}')
def _support(q):
    if q.kind not in BUILT + STANDS or not _some(q): return None
    n, T = 0, []
    for i in _some(q):
        r = _site(q, i)[1]; n = max(n, len(r.refused)); T += [_where(q, i) + x for x in (r.text(6) if r.refused else r.notes)]
    _tell(q, T, 8); return n


@check('scn.support_strained', max=0, level='warn', note='daring, but seen in real buildings at the edge of what works: fine once as the thing a building is known for, not everywhere')
def _strained(q):
    if q.kind not in BUILT or not _some(q): return None
    n, T = 0, []
    for i in _some(q):
        r = _site(q, i)[1]; n = max(n, len(r.doubts))
        if not r.refused: T += [_where(q, i) + x for x in r.text(5)]
    _tell(q, T); return n


@check('scn.stands', min=5, level='fail', note='degrees it can be tipped before it falls over; 10 and more feels steady. Wider feet, or weight lower down')
def _stands(q):
    if q.kind not in STANDS: return None
    out = [(s.tip, i) for i in _some(q) for s in (_site(q, i)[0],) if s.on == 'ground' and getattr(s, 'tip', None) is not None]
    if not out: return None
    t, i = min(out, key=lambda x: x[0])
    if t < F.HUMAN['stands']['p']: q.note('%sit falls over when tipped %.0f degrees' % (_where(q, i), t))
    return t


@check('scn.wall_thin', min=0.18, level='warn', note='metres, the thinnest wall: under 0.18 it reads as a paper edge where it is cut or open. Partitions of planks are role "panel"')
def _wall_thin(q):
    walls = sorted({(p.thick_m, p.id) for i in q.instances for p in i.pieces if p.role == 'wall' and p.thick_m}) if q.species.rich and q.kind in BUILT else []
    if walls and walls[0][0] < 0.18: q.note('%s is a wall %.2f m thick' % (walls[0][1], walls[0][0]))
    return walls[0][0] if walls else None


@check('scn.hinge', max=0.08, level='warn', note='metres from the pivot of a turning door, shutter or pane to the side of its opening: over 0.08 it swings out of its frame. The note says where the hinge is')
def _hinge(q):
    if not _some(q): return None
    far = []
    for i in _some(q):
        for z in i.pieces:
            n = i.nodes[z.node if isinstance(z.node, int) else i.node_index(z.node or 'body')]
            if z.owner != 'base' or n.move != 'turn' or abs(n.axis[1]) < .99 or not z.data.get('hinges'): continue
            H = [p for pair in z.data['hinges'] for p in pair]; d, p = min((math.hypot(p[0] - n.pivot[0], p[2] - n.pivot[2]), p) for p in H); far.append(d)
            if d > .08: q.note('%s%s turns about (%.2f, %.2f): its hinge is at %s' % (_where(q, i), z.name, n.pivot[0], n.pivot[2], ' or '.join('(%.2f, %.2f, %.2f)' % tuple(p) for p in H)))
    return round(max(far), 3) if far else None


# ------------------------------------------------------------------ is it closed
@check('scn.backface', max=0.001, level='fail', note='the share of the picture that shows the back of a face, the worst of 8 cameras and every state of what hides or opens. The engine draws a hole there: close the shape, turn the face, or say "two_sided" on the material')
def _backface(q):
    if not _some(q): return None
    W = [(s, _where(q, i) + '%.1f%% of the picture is a hole %s' % (100 * s, w)) for i in _some(q, 3) for s, w in _kept(q, 'holes', i, lambda: F.see_through(i))[:3]]
    if not W: return 0.0
    W.sort(reverse=True); _tell(q, [t for s, t in W if s > .001], 3); return W[0][0]


@check('scn.tjunction', max=0, level='warn', note='corners that lie in the middle of a neighbour\'s edge: sparks of light crawl along the seam when the camera moves. Give both faces the same corners')
def _tjunction(q):
    if not _some(q): return None
    n, T = 0, []
    for i in _some(q):
        L = _kept(q, 'tj', i, lambda: F.tjunctions(i)); n = max(n, len(L)); by = {}
        for name, p in L: by.setdefault(name, []).append(p)
        T += ['%s%s: %d corners in the middle of an edge, the first at (%.2f, %.2f, %.2f)' % ((_where(q, i), k, len(v)) + v[0]) for k, v in by.items()]
    _tell(q, T); return n


@check('scn.zfight', max=0, level='fail', note='pairs of pieces with two materials in one plane: they flicker. Move one 1 cm out, or cut it away behind the other')
def _zfight(q):
    if not _some(q): return None
    n, T = 0, []
    for i in _some(q):
        L = _kept(q, 'zf', i, lambda: F.zfights(i)); n = max(n, len(L)); T += [_where(q, i) + ('%s: two of its materials' % a if a == b else '%s and %s' % (a, b)) + ' lie in one plane (%.1f mm apart) over %.0f cm2 at (%.2f, %.2f, %.2f)' % ((mm, cm) + at) for a, b, cm, at, mm in L]
    _tell(q, T); return n


# ------------------------------------------------------------------ does it fit people
def _entered(q): return [i for i in _some(q) if (i.sp.d['bases'][i.base]['class'] or i.sp.d['class']) != 'bridge'] if q.kind == 'building' else []
def _ground(q, i): return _kept(q, 'ground', i, lambda: F.Ground(i))


@check('scn.scale', max=1, level='warn', note='doors, storeys and steps against a 1.8 m figure seen from above; 1: right, 1.2: the worst one is out by a fifth')
def _scale(q):
    if q.kind not in BUILT or not _some(q): return None
    L = sorted({(round(f, 3), _where(q, i) + t) for i in _some(q) for f, t in F.sizes(i, _ground(q, i) if q.kind == 'building' else None)}, reverse=True); _tell(q, [t for f, t in L if f > 1.0005]); return max(1.0, L[0][0]) if L else None


@check('scn.hides', max=0, level='fail', note='a building one can enter needs its roof on a node with "hide": true, whole, and nothing the player stands on may hide with it')
def _hides(q):
    if not _entered(q): return None
    T = []
    for i in _entered(q):
        g = _ground(q, i); off = i.hidden([n.name for n in i.nodes if n.hide]); on = lambda z: z.node if isinstance(z.node, int) else i.node_index(z.node or 'body')
        if g.inside_m2 < 2 or not g.doorway: continue
        left = [z.name for z in i.pieces if z.role == 'roof' and any(n not in off for _, _, n in F._tris(i, z))]
        if left: T.append(_where(q, i) + 'one can walk in, and the roof stays: %s. Put it on a node with "hide": true' % ', '.join(left[:4]))
        low = [z.name for z in i.pieces if z.role in ('floor', 'stair', 'foot') and z.box()[1][1] < 1.0 and on(z) in off and i.nodes[on(z)].shown]
        if low: T.append(_where(q, i) + 'the player stands on %s, which hides' % ', '.join(low[:4]))
    _tell(q, T); return len(set(T)) if any(_ground(q, i).inside_m2 >= 2 and _ground(q, i).doorway for i in _entered(q)) else None


@check('scn.walk', max=0, level='fail', note='a figure 0.7 m wide and 1.8 m high, steps up to 0.35 m, walks in from outside with the doors open: rooms and stairs it can\'t reach')
def _walk(q):
    if not _entered(q): return None
    T, any_ = [], False
    for i in _entered(q):
        g = _ground(q, i)
        if g.doorway and g.inside_m2 >= 2:
            any_ = True
            if g.reached_m2 < min(1.0, .2 * g.inside_m2): T.append(_where(q, i) + 'nobody gets in: %.0f m2 inside, %.1f reached through a doorway %.2f wide and %.2f high' % (g.inside_m2, g.reached_m2, g.doorway[0], g.doorway[1]))
        steep = {w.get('piece') for w in (i.sp.d.get('stairs') or {}).values() if not w.get('climbable', True)}          # drawn to be seen, and it says so: scn.way_up looks at those
        if getattr(i, 'ruin', None) and g.stairs: from lowpoly import ruin; S = i.sp.d.get('stairs') or {}; steep |= {S[n]['piece'] for n in ruin.broken_ways(i)}          # fallen in this one, and its export says so (broken_ways)
        for n, y, top in g.stairs:
            any_ = True
            if n in steep: continue
            if y < top - .4: T.append(_where(q, i) + '%s: a walker gets to %.2f of its %.2f m: steps too high, too short, or something hangs over them' % (n, y, top))
    _tell(q, T); return len(set(T)) if any_ else None


@check('scn.way_up', max=0, level='fail', note='upper floors somebody could stand on, 2 m2 and more, that no stair, ladder or door leads to. How steep it is does not matter here; a space open to the roof has no such floor, its galleries and lofts have')
def _way_up(q):
    if not _entered(q): return None
    T, any_ = [], False
    for i in _entered(q):
        if getattr(i, 'ruin', None): continue                # its stairs came down with the walls
        r = F.ways_up(i, _ground(q, i))
        if r is None: continue
        any_ = True; T += [_where(q, i) + t for t in r[0]]
    _tell(q, T); return len(set(T)) if any_ else None


CLASSES = {'chair': 'chair', 'dining_chair': 'chair', 'lounge_chair': 'lounge', 'side_table': 'table', 'coffee_table': 'table', 'dining_table': 'table', 'stool': 'stool', 'bench': 'bench', 'pew': 'bench', 'settle': 'bench', 'armchair': 'lounge', 'lounge': 'lounge', 'throne': 'chair', 'sofa': 'sofa', 'couch': 'sofa', 'table': 'table', 'desk': 'table', 'bed': 'bed'}


@check('scn.human_fit', max=1, level='fail', note='a seat, a table or a bed for a 1.8 m figure: 0 right, 1 usable, 2 nobody can use it. Styles change width and thickness, never the height of a seat')
def _human_fit(q):
    if q.kind != 'furniture' or not _some(q): return None
    worst, T = None, []
    for i in _some(q):
        d = i.sp.d; c = CLASSES.get((d['bases'][i.base]['class'] or d['class'] or '').replace('ornate_', '', 1))                      # carved or plain, one sits on it
        if not c: continue
        for g, t in F.fit(c, _kept(q, 'sit', i, lambda: F.sit(i, c))): worst = max(worst or 0, g); g and T.append(_where(q, i) + t)
    _tell(q, T); return worst

"""Seeded shapes: many versions of one species, each a trunk or rock of its own. Needs Pillow for all but variety().

WHY. assemble(species, seed) picks and poses parts, but every copy of one base is the same trunk, the same boulder. Here a NUMBER also rolls the shapes
themselves, inside ranges the species names in "vary". Nothing else changes: a variety is an ordinary descriptor, so the assembly contract, the
checks and the export work on it as they are, and a species is grown as before by whoever doesn't ask for one.

  variety(species, v) -> descriptor       v's numbers written in, "vary" gone. The same species and v always give the same one.
  grow(species, v) -> Instance            variety(species, v) assembled with seed v: THE object that v means, on the sheet, in the page and in the export
  choose(species, count, first, ...)      candidates in number order, those the scn.* checks refuse dropped, then the most different ones kept
  distance(a, b)                          how unlike two objects look, 0 to 1 (looks())

"vary": "auto", or {"auto": false, "<where>": {"<key>": [lo, hi], ...}}. A range is what is rolled ON TOP of the species' own number:
  a factor for sizes and shares, degrees or whole numbers to add for angles and counts (KEYS says which). "size" and "thick" are linked rolls: size takes
  length, radius and all that hangs on them together, thick the radius alone, so a tall trunk isn't thin by accident.
  <where>  "<base or part>/<piece>" for a piece, "<base or part>@<socket group>" for sockets; * is any run of letters ("*/trunk", "limb*/*", "*@limb").
           Later entries win over earlier ones, key by key; all of them win over "auto". "key": 0 (or 1 for a factor) switches one off.
"auto" (AUTO) varies what nature does: trunks, limbs, stones, crystals, caps and where branches sit. Leaf cards are left alone, for they carry the picture,
and so are boxes, turned forms and everything on a "prop" or a "building": planks and barrels are made alike.
Every roll is hash(v, stream(where + "#" + key), axis): editing one entry never moves another."""
import copy, fnmatch, json, math, os, re, sys

if __name__ == '__main__' or 'lowpoly' not in sys.modules: sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lowpoly import fx, scenery  # noqa: E402
from lowpoly.scenery import CH, SHAPES, _match, _near, _pieces, stream  # noqa: E402

TIMES, PLUS, COUNT = 'times', 'plus', 'count'
# key: (how, lowest result, highest result)
KEYS = {'length_m': (TIMES, 0.01, 60), 'radius_m': (TIMES, 0.003, 20), 'height_m': (TIMES, 0.003, 20), 'width_m': (TIMES, 0.003, 20), 'size_m': (TIMES, 0.02, 40), 'tip': (TIMES, 0, 1), 'taper': (TIMES, 0.2, 4), 'flare': (TIMES, 1, 3), 'wobble_m': (TIMES, 0, 2),
        'lumps': (TIMES, 0, 0.6), 'rough': (TIMES, 0, 0.6), 'ragged': (TIMES, 0, 0.6), 'wave': (TIMES, 0, 0.6), 'squash': (TIMES, 0.3, 2), 'round': (TIMES, 0, 1), 'shoulder': (TIMES, 0.2, 0.95), 'reach': (TIMES, 1.2, 4), 'bend_deg': (TIMES, -170, 170), 'splinter_m': (TIMES, 0, 2),
        'bend_az_deg': (PLUS, -720, 720), 'azimuth_deg': (PLUS, -720, 720), 'angle_deg': (PLUS, 2, 130), 't': (PLUS, 0.02, 0.98), 'at': (PLUS, -100, 100), 'rot_deg': (PLUS, -720, 720), 'start_deg': (PLUS, -720, 720), 'chips': (COUNT, 0, 8), 'points': (COUNT, 8, 40), 'count': (COUNT, 1, 40)}
LINKED = {'size': ('length_m', 'radius_m', 'height_m', 'size_m', 'flare_m', 'wobble_m', 'splinter_m', 'lip_m', 'thick_m'), 'thick': ('radius_m',)}
# sockets: "from" and "to" move by a share of the tube; spread: given points further apart; turn_deg: all given points of all groups turned round the pivot together
SOCKET_KEYS = {'count': (COUNT, 1, 60), 'start_deg': (PLUS, -720, 720), 'divergence_deg': (PLUS, 0, 360), 'jitter_deg': (TIMES, 0, 60), 'angle_deg': (PLUS, 2, 130), 'from': (PLUS, 0, 0.98), 'to': (PLUS, 0.02, 1), 'radius_m': (TIMES, 0, 20), 'height_m': (TIMES, 0, 20), 'spread': (TIMES, 0.2, 5)}
AUTO = {'tube': {'size': [0.84, 1.2], 'thick': [0.85, 1.18], 'bend_deg': [0.4, 1.7], 'wobble_m': [0.6, 1.8], 'lumps': [0.6, 1.6], 'flare': [0.92, 1.12]},
        'tube on': {'t': [-0.08, 0.08], 'azimuth_deg': [-40, 40], 'angle_deg': [-12, 12]}, 'tube base': {'bend_az_deg': [0, 360]},
        'hull': {'size_m': [0.72, 1.35], 'points': [-1, 2], 'rough': [0.7, 1.5], 'chips': [-1, 2]}, 'shard': {'length_m': [0.72, 1.3], 'radius_m': [0.82, 1.2], 'shoulder': [0.88, 1.12]},
        'cap': {'size': [0.85, 1.18], 'height_m': [0.8, 1.25], 'wave': [0.6, 1.6]}, 'shelf': {'size': [0.8, 1.2]}, 'skirt': {'reach': [0.9, 1.12]}, 'roots': {'start_deg': [0, 360], 'length_m': [0.8, 1.25]},
        'spiral': {'count': [-1, 1], 'start_deg': [0, 360], 'from': [-0.06, 0.05], 'angle_deg': [-7, 7]}, 'ring': {'start_deg': [0, 360]}, 'points': {'spread': [0.85, 1.25]}}


# ------------------------------------------------------------------ what "vary" says
def _where(sp, live=False):
    """{address: (kind of thing, its dict, is it on a base)} of a species, in order. live: the species' own dicts, to write into (its pieces have their ids by then), not copies"""
    out = {}
    for key in ('bases', 'parts'):
        for n, o in (sp.get(key) or {}).items():
            for p in o['pieces'] if live else _pieces(o): out['%s/%s' % (n, p['id'])] = (p['shape'], p, key == 'bases')
            for g, s in (o.get('sockets') or {}).items(): out['%s@%s' % (n, g)] = (s.get('layout'), s, key == 'bases')
    return out


def faults(sp):
    """what is wrong with a sound species' "vary", as text"""
    V, err = sp.get('vary'), []
    if V is None or V == 'auto': return err
    if not isinstance(V, dict): return ['vary: "auto" or {"<where>": {"<key>": [lo, hi]}}']
    W = _where(sp)
    for a, E in V.items():
        w = 'vary.%s' % a
        if a == 'auto':
            if not isinstance(E, bool): err.append('%s: true or false' % w)
            continue
        hit = [x for x in W if fnmatch.fnmatchcase(x, a)]
        if not hit: err.append('%s: no piece or socket group is called that%s' % (w, _near(a, W))); continue
        if not isinstance(E, dict): err.append('%s: must be an object' % w); continue
        for k, r in E.items():
            tab = SOCKET_KEYS if '@' in a else dict(KEYS, **{x: (TIMES, 0, 0) for x in LINKED})
            if k not in tab: err.append('%s: cannot vary %r%s' % (w, k, _near(k, tab))); continue
            if '@' not in a and k not in LINKED and not any(k in SHAPES[W[x][0]][1] or k in scenery.ANY for x in hit): err.append('%s: %s has no %r' % (w, ' or '.join(sorted({W[x][0] for x in hit})), k)); continue
            q = scenery.span(r) if fx._isnum(r) or (isinstance(r, list) and len(r) == 2 and all(fx._isnum(x) for x in r)) else None
            if q is None or q[0] > q[1]: err.append('%s.%s: %s is not a number or [lo, hi]' % (w, k, json.dumps(r)[:60])); continue
            if tab[k][0] == TIMES and q[0] <= 0: err.append('%s.%s: a factor, over 0 (1 changes nothing)' % (w, k))
            if tab[k][0] == COUNT and any(x != int(x) for x in q): err.append('%s.%s: whole numbers to add' % (w, k))
    return err


def plan(sp):
    """{address: {key: [lo, hi]}}: "auto" and the species' own entries together"""
    V, out = sp.get('vary') or 'auto', {}; auto = V == 'auto' or V.get('auto', True); own = {} if V == 'auto' else {k: e for k, e in V.items() if k != 'auto'}
    for a, (what, d, base) in _where(sp).items():
        E = {}
        if auto and sp.get('kind') not in ('prop', 'building', 'kit', 'item', 'furniture', 'statue'):
            E.update(AUTO.get(what, {}))
            if what == 'tube': E.update(AUTO['tube on'] if d.get('on') else AUTO['tube base'] if base else {})
            if what == 'spiral' and (d.get('count') or 1) < 3: E.pop('count')
            if what == 'points' and not all(p.get('ground') for p in d.get('points') or []): E = {}
        for pat, e in own.items():
            if fnmatch.fnmatchcase(a, pat): E.update(e)
        if E: out[a] = E
    return out


def variety(species, v):
    sp = copy.deepcopy(species); P = plan(sp); sp.pop('vary', None); sp.pop('varieties', None)
    for o in (sp.get('parts') or {}).values():                  # a part written as one piece: into the long form, so that both are handled alike
        if o.get('pieces') is None and 'shape' in o: ps = _pieces(o); [o.pop(k) for k in list(o) if k not in scenery.PART]; o['pieces'] = ps
    for o in list(sp['bases'].values()) + list((sp.get('parts') or {}).values()): o['pieces'] = _pieces(o)
    W = _where(sp, True)
    for a, E in P.items():
        what, d, _ = W[a]; tab = scenery.SOCKETS if '@' in a else dict(scenery.ANY, **SHAPES[what][1])
        for k, r in E.items():
            lo, hi = scenery.span(r); roll = lambda i=0: lo + (hi - lo) * fx.rnd(v, stream(a + '#' + k), i, CH.SHAPE)
            if k in LINKED:
                f = roll()
                for q in LINKED[k]:
                    x = d.get(q, tab[q][1] if q in tab else None)
                    if q in tab and x is not None: d[q] = [round(y * f, 4) for y in x] if isinstance(x, list) else round(x * f, 4)
                if d.get('points') and what == 'tube': d['points'] = [[round(c * (f if j == 3 or k == 'size' else 1), 4) for j, c in enumerate(p)] for p in d['points']]
                continue
            if k == 'spread': f = roll(); d['points'] = [dict(p, at=[round(p['at'][0] * f, 4), p['at'][1], round(p['at'][2] * f, 4)]) for p in d['points']]; continue
            if k not in tab or (what == 'tube' and k == 'points'): continue
            x = d.get(k, tab[k][1])
            if x is None: continue
            how, least, most = (SOCKET_KEYS if '@' in a else KEYS)[k]; fit = lambda y: round(max(least, min(most, y)), 4)
            if how == COUNT: d[k] = int(max(least, min(most, x + int(math.floor(lo + (hi - lo + 1) * fx.rnd(v, stream(a + '#' + k), 0, CH.SHAPE))))))
            elif isinstance(x, list) and x and isinstance(x[0], list): n = roll(); d[k] = [[t, fit(y * n if how == TIMES else y + n)] for t, y in x]          # a curve moves as one
            elif isinstance(x, list): d[k] = [fit(y * roll(i) if how == TIMES else y + roll(i)) for i, y in enumerate(x)]                                    # a size: each axis by itself
            else: n = roll(); d[k] = fit(x * n if how == TIMES else x + n)
        if '@' in a and d.get('from', 0) >= d.get('to', 1): d['from'] = max(0, d.get('to', 1) - 0.05)
    sp['seed'] = fx.hash32(v, stream('variety'), species.get('seed') or 0, CH.SHAPE) >> 12; return sp


def grow(species, v, lod=0): return scenery.assemble(variety(species, v), v, lod)


# ------------------------------------------------------------------ do two look the same?
TURNS = 16


def looks(mesh, tex, size=13):
    """what a player tells objects apart by: the outline from 16 sides, seen from the game's camera, all at one apparent size and soft, so that masses count and single
    leaves don't. [size x size greys] per side. Centre and size come from the corners' mean and spread, which stay put when the object is turned"""
    from PIL import Image
    from lowpoly import scn_render
    P = mesh['P']; c = [sum(p[j] for p in P) / len(P) for j in range(3)]; M = dict(mesh, P=[tuple(p[j] - c[j] for j in range(3)) for p in P]); k = 2.2 * (math.sqrt(sum(p[0] ** 2 + p[1] ** 2 + p[2] ** 2 for p in M['P']) / len(P)) or 1.0)
    return [scn_render.mask(M, tex, size * 6, 360.0 * t / TURNS, 35, (-k, -k, k, k))[0].resize((size, size), Image.BOX).tobytes() for t in range(TURNS)]


def distance(a, b):
    """1 - the shared part of the two outlines, averaged over 8 sides, at the turn where they agree best: a copy that is only turned round is the same object"""
    best = 1.0
    for s in range(TURNS):
        n = 0.0
        for t in range(0, TURNS, 2):
            x, y = a[t], b[(t + s) % TURNS]; lo = sum(map(min, x, y)); n += 1 - lo / float(max(1, sum(x) + sum(y) - lo))
        best = min(best, 2 * n / TURNS)
    return best


def sameness(meshes, tex):
    """the distance under which two of a species are the same object: what its own objects score against themselves, turned between two of the sides and 5% wider.
    Leafy outlines score higher than plain ones, so each species sets its own"""
    D = []
    for m, deg in zip(meshes, (8, 98, 210)):
        c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg)); D.append(distance(looks(m, tex), looks(dict(m, P=[((x * c + z * s) * 1.05, y, z * c - x * s) for x, y, z in m['P']]), tex)))
    return round(min(0.3, sorted(D)[len(D) // 2] + 0.03), 3)


# ------------------------------------------------------------------ choosing
_KEEP = {}


def _start(species, folder):
    from lowpoly import scn_metrics, scn_render
    sp = scenery.Species(species); _KEEP.clear(); _KEEP.update(src=species, sp=sp, folder=folder, tex=scn_render.Tex(scn_metrics._pictures(sp.d, None, folder)[0], sp.d['textures']['cutoff'], sp.d['textures']['surface']))


def _try(job):
    """('v', a variety's number) or ('s', a seed of the species as drawn) -> {'n', 'fault', 'off': {check: (status, value, over its range (else under))}, 'looks', 'triangles', 'base'}"""
    from lowpoly import scn_cli, scn_metrics
    how, n = job
    try: src = variety(_KEEP['src'], n) if how == 'v' else _KEEP['src']; i = scenery.assemble(src if how == 'v' else _KEEP['sp'], n)
    except fx.FxError as e: return {'n': n, 'fault': 'cannot be built: ' + getattr(e, 'errors', [str(e)])[0], 'off': {}}
    off = {c['id']: (c['status'], c['value'], c['max'] is not None and c['value'] > c['max']) for c in scn_cli.verdict(scn_metrics.gather(src, folder=_KEEP['folder'], inst=[i])[0]) if c['status'] in ('fail', 'warn')}; m = i.mesh()
    return {'n': n, 'fault': None, 'off': off, 'looks': looks(m, _KEEP['tex']), 'triangles': len(m['T']), 'base': i.base}


DRAWN = 12


def choose(species, count=12, first=0, folder=None, tries=None, same=None, jobs=None):
    """{'kept': [numbers], 'tried', 'refused': {check: how many}, 'alike', 'nearest': the closest pair's distance, 'same', 'rows'}. A "fail" is always refused. A "warn"
    is refused when it goes past what the first 12 seeds of the species as drawn reach one by one: the ranges are for a species' middle, and a wood has its tallest tree"""
    import concurrent.futures as cf
    errs = scenery.validate(species)
    if errs: raise scenery.ScnError(errs)
    tries = tries or count * 4; jobs = jobs or min(12, max(1, (os.cpu_count() or 2) - 2)); J = [('s', s) for s in range(DRAWN)] + [('v', v) for v in range(first, first + tries)]; _start(species, folder)
    if jobs > 1:
        with cf.ProcessPoolExecutor(jobs, initializer=_start, initargs=(species, folder)) as ex: R = list(ex.map(_try, J, chunksize=2))
    else: R = [_try(j) for j in J]
    drawn, R, reach = R[:DRAWN], R[DRAWN:], {}
    for d in drawn:
        for c, (_, x, over) in d['off'].items(): reach[c, over] = (max if over else min)(x, reach.get((c, over), x))
    bad = lambda r: [r['fault']] if r['fault'] else sorted(c for c, (s, x, over) in r['off'].items() if s == 'fail' or (c, over) not in reach or (x > reach[c, over] if over else x < reach[c, over]))
    R = [(r['n'], bad(r), r.get('looks'), r.get('triangles'), r.get('base')) for r in R]
    if same is None: same = sameness([scenery.assemble(_KEEP['sp'], s).mesh() for s in range(3)], _KEEP['tex'])
    refused = {}
    for r in R:
        for c in r[1]: refused[c] = refused.get(c, 0) + 1
    good = [r for r in R if not r[1]]; kept, near = [], {}
    if good:                                                   # the first sound one, then always the one least like all that are kept
        kept = [good[0]]; near = {r[0]: distance(good[0][2], r[2]) for r in good[1:]}
        while near and len(kept) < count:
            v = max(near, key=lambda n: (near[n], -n))
            if near[v] < same: break
            r = next(x for x in good if x[0] == v); kept.append(r); near.pop(v)
            for x in good:
                if x[0] in near: near[x[0]] = min(near[x[0]], distance(r[2], x[2]))
    kept.sort(key=lambda r: r[0]); D = [distance(a[2], b[2]) for i, a in enumerate(kept) for b in kept[i + 1:]]
    return {'kept': [r[0] for r in kept], 'asked': count, 'first': first, 'tried': tries, 'sound': len(good), 'refused': dict(sorted(refused.items(), key=lambda x: -x[1])), 'drawn_reach': {c: x for (c, _), x in reach.items()}, 'alike': sum(1 for x in near.values() if x < same) if len(kept) < count else 0, 'same': same,
            'nearest': round(min(D), 3) if D else None, 'typical': round(sorted(D)[len(D) // 2], 3) if D else None, 'rows': [{'variety': r[0], 'triangles': r[3], 'base': r[4]} for r in kept]}


def report(r):
    """what choose() found, for people"""
    n = len(r['kept']); L = ['%d of %d numbers passed the checks; kept %d%s' % (r['sound'], r['tried'], n, ': ' + ', '.join(map(str, r['kept'])) if n else '')]
    for c, k in list(r['refused'].items())[:6]: L.append('  %d refused: %s' % (k, c))
    if r['drawn_reach']: L.append('  allowed as far as seeds of the species as drawn go: %s' % ', '.join('%s %g' % x for x in sorted(r['drawn_reach'].items())))
    if r['sound'] < r['tried'] / 2: L.append('Under half passed: narrow the ranges in "vary" that the refused checks speak of.')
    if n < r['asked'] and r['sound'] > n: L.append('%d asked, %d differ enough: the rest look like one of these. Widen "vary", add a base or parts, or raise --tries.' % (r['asked'], n))
    return '\n'.join(L)


def sheet(species, numbers, out, folder=None, size=300, name='varieties.png', yaw=35, pitch=40, cols=None):
    """the numbers from the game camera at one scale"""
    from lowpoly import scn_render as R
    tex = R.texture(scenery.Species(species), None, folder); I = [grow(species, v) for v in numbers]; M = [i.mesh() for i in I]; cam = R.fit(M, (size, size), yaw, pitch, R.beside(M, yaw)); os.makedirs(out, exist_ok=True); p = os.path.join(out, name)
    R._grid([R._label(R.shot([(m, tex, 255)], cam, figure=R.beside([m], yaw)), '%d: %d tris' % (v, len(m['T']))) for v, m in zip(numbers, M)], cols or min(6, max(1, len(M)))).save(p); return p


def keep(path, numbers):
    """writes "varieties" into the species file, and touches nothing else in it"""
    with open(path, encoding='utf-8-sig') as f: s = f.read()
    was = json.loads(s); new = '"varieties": [%s]' % ', '.join(map(str, numbers)); pat = r'"varieties"\s*:\s*\[[^\]]*\]'
    if 'varieties' in was: t = re.sub(pat, new, s, count=1)
    else: m = re.search(r'\{(\s*)', s); t = s[:m.end()] + new + ',' + (m.group(1) or ' ') + s[m.end():]
    if json.loads(t) != dict(was, varieties=list(numbers)): raise fx.FxError('%s: could not write "varieties" safely; add %s by hand' % (path, new))
    with open(path, 'w', encoding='utf-8', newline='\n') as f: f.write(t)

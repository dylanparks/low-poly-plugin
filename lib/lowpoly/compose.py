"""The composer: what stands in one place (a room, a yard, a camp), where, and what must still be made. Standard library only.

WHY. A model, or a person, is good at saying WHAT a place needs and what belongs with what; it is bad at coordinates. So a REQUEST says roles and relations ("a settle, near the hearth, facing it"),
the solver (compose_solve.py) finds positions, and a check that shares no code with it judges the result. The files are described in profiles/places/FORMAT.md; the place cards, the roles, the sets of small
things and the events are data beside it.

  r = compose.request('ferry.place.json')          every default written out; raises ComposeError with every fault
  r = compose.draft('tavern', [7, 5], style='alehouse')       the same from a place card, to be edited
  L = compose_solve.solve(r, seed=1)               a layout (a dict)
  Catalogue(folders).look(role, style, size)       the model that fills a role, or what lp furnish / lp scn would make, or neither
  shop(L)   export(L)   lock(L, ids)               shopping list, placements for an engine, locks

A SIZE in a layout is the model's own box whenever a model, or a recipe for one, is known; the class's size is only the wish."""
import ast, glob, json, math, os, random, hashlib, sys

if __name__ == '__main__' or 'lowpoly' not in sys.modules: sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lowpoly import settings  # noqa: E402

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'profiles', 'places'); STYLES = os.path.join(os.path.dirname(DATA), 'furniture')
FLAT = {'flat', 'soft'}; COMPASS = {'N': 0, 'W': 90, 'S': 180, 'E': 270}
RELATIONS = ('near', 'apart', 'faces', 'sees_door', 'by_door', 'far_door', 'by_window', 'on_view', 'on_axis'); PATTERNS = ('grid', 'mirror', 'rows', 'one_heading', 'bays'); WITH = ('front', 'ahead', 'back', 'behind', 'beside', 'around', 'long', 'under', 'ranks', 'flank')
HOMES = ('wall', 'corner', 'free', 'axis', 'edge', 'any', 'under', 'hung', 'ceiling')


class ComposeError(ValueError):
    """faults: list of texts"""
    def __init__(self, faults): self.faults = [faults] if isinstance(faults, str) else list(faults); super().__init__('; '.join(self.faults))


def _data(n, kept={}):
    if n not in kept: kept[n] = read(os.path.join(DATA, n))
    return kept[n]


def read(path):
    try:
        with open(path, encoding='utf-8') as f: return json.load(f)
    except OSError: raise ComposeError('not found: %s' % path)
    except ValueError as e: raise ComposeError('%s is not valid JSON: %s' % (path, e))


def write(path, d):
    """JSON with one thing a line in the long lists, so that a person can read and a diff shows what moved"""
    def show(o, n):
        pad = ' ' * n
        if isinstance(o, dict) and n < 3 and len(json.dumps(o)) > 200: return '{\n%s\n%s}' % (',\n'.join('%s "%s": %s' % (pad, k, show(v, n + 1)) for k, v in o.items()), pad)
        if isinstance(o, list) and o and isinstance(o[0], (dict, list)) and len(json.dumps(o)) > 120: return '[\n%s]' % ',\n'.join('%s %s' % (pad, json.dumps(v)) for v in o)
        return json.dumps(o)
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f: f.write(show(d, 0) + '\n')
    return path


def classes(): return _data('classes.json')
def rules(): return _data('rules.json')
def small(): return _data('sets.json')['small']
def sets(): return _data('sets.json')['sets']
def events(): return _data('events.json')
def places(): return sorted(os.path.basename(p)[:-5] for p in glob.glob(os.path.join(glob.escape(DATA), 'cards', '*.json')))
def variants(): return sorted(os.path.basename(p)[:-5] for p in glob.glob(os.path.join(glob.escape(DATA), 'variants', '*.json')))          # cards of their own that are a kind of another place
def tags(role): return set((classes().get(role) or {}).get('tags', ()))
def rnd(*k): return random.Random(int.from_bytes(hashlib.sha256('|'.join(map(str, k)).encode()).digest()[:8], 'big'))
def near(x, n): r = round(x, n); return 0.0 if r == 0 else r


def card(name):
    """a place card, a copy: whoever changes it changes only his own"""
    if name in variants(): return json.loads(json.dumps(_data('variants/%s.json' % name)))
    if name not in places(): raise ComposeError('place: no card %r; there are %s' % (name, ', '.join(find(name) or places() + variants())))
    return json.loads(json.dumps(_data('cards/%s.json' % name)))


def find(words):
    """cards whose name or loose names hold every word; else any word, the best first"""
    W = str(words).lower().replace('_', ' ').split(); out = []
    for n in places() + variants():
        c = card(n); text = ' '.join([n.replace('_', ' '), c['name'].lower()] + [a.lower() for a in c['also_called']]); hit = sum(w in text for w in W); own = sum(w in n.replace('_', ' ') for w in W)
        if hit: out.append((-hit, -own, n))
    out.sort(); return [n for h, _, n in out if h == out[0][0]]


# ------------------------------------------------------------------ the space
def opening(q, W, D, outdoor, door, n):
    """a door or window with everything written out; q: as the request has it"""
    o = dict(q); w = o.get('wall'); o.setdefault('id', ('door' if door else 'window') + str(n)); o['wall'] = w
    if w: a = float(o['at_m']); o['at'], o['turn'] = {'N': [a, 0.0], 'S': [a, D], 'W': [0.0, a], 'E': [W, a]}[w], COMPASS[w]
    else: o['at_m'] = None; o['at'] = [float(x) for x in o['at']]
    o['width_m'] = float(o.get('width_m', (1.0 if not outdoor else 2.4) if door else 1.2))
    if not door: o.setdefault('sill_m', 0.9); o.setdefault('head_m', round(max(2.0, o['sill_m'] + 0.6), 2)); return o
    o['main'] = bool(o.get('main')); o.setdefault('swing', None if outdoor else 'in'); o.setdefault('hinge', 'low' if o['swing'] else None); g = rules()['gaps_m']; leaf = o['width_m'] / (2 if o['hinge'] == 'both' else 1) if o['swing'] == 'in' else 0
    o['landing_m'] = round(max(float(o.get('landing_m', g['landing_outdoor' if outdoor else 'landing_indoor'])), leaf + (0.1 if leaf else 0)), 3); return o


def space(q, outdoor, folder='.'):
    """the request's "space", complete as a layout wants it"""
    s = json.loads(json.dumps(q)); err = []
    if s.get('from'): s = inside(s, folder)
    W, D = (float(x) for x in s['size_m']); s['size_m'] = [W, D]; s.setdefault('height_m', None if outdoor else 2.8); s.setdefault('from', None); s.setdefault('origin', {'at': [0, 0, 0], 'turn': 0})
    doors = s.get('doors') or [{'id': 'main', 'wall': 'S', 'at_m': round(W * (0.5 if outdoor else 0.7), 2), 'width_m': round(min(2.4 if outdoor else 1.0, W / 3), 2), 'main': True}]
    for what, L in (('doors', doors), ('windows', s.get('windows') or [])):
        for i, o in enumerate(L):
            if o.get('wall') not in (None,) + tuple(COMPASS): err.append('space.%s[%d].wall: N, E, S or W, or none with "at" and "turn"' % (what, i))
            elif o.get('wall') and not 0 <= float(o.get('at_m', -1)) - float(o.get('width_m', 0)) / 2 + 1e-6 <= (W if o['wall'] in 'NS' else D): err.append('space.%s[%d].at_m: the middle, within the wall' % (what, i))
            elif not o.get('wall') and not (o.get('at') and 'turn' in o): err.append('space.%s[%d]: a wall and "at_m", or "at" and "turn"' % (what, i))
    if err: raise ComposeError(err)
    s['doors'] = [opening(o, W, D, outdoor, True, i + 1) for i, o in enumerate(doors)]; s['windows'] = [opening(o, W, D, outdoor, False, i + 1) for i, o in enumerate(s.get('windows') or [])]
    first = next((o for o in s['doors'] if o['main']), s['doors'][0])
    for o in s['doors']: o['main'] = o is first
    s['solid'] = [dict({'id': 'solid%d' % (i + 1), 'turn': 0, 'height_m': 3.0 if outdoor else s['height_m']}, **o) for i, o in enumerate(s.get('solid') or [])]; s['keep_clear'] = s.get('keep_clear') or []
    if s.get('ground') and 'patch' in s['ground']: s['ground'], s['origin'] = from_patch(s['ground'], W, D, folder)
    s.setdefault('ground', None); s.pop('room_at', None); s.setdefault('hearths', None); s['keep_clear'] = s['keep_clear'] + [k for k in _before_fire(s) if k not in s['keep_clear']]; return s


def _before_fire(s):
    """the floor before a fireplace that the building has already: nothing stands there"""
    out = []
    for h in s.get('hearths') or []:
        if h.get('drawn') and h.get('role') != 'floor_hearth': a = math.radians(h['turn']); dx, dz = round(math.sin(a)), round(math.cos(a)); w, x, z = h['width_m'], h['at'][0], h['at'][1]; out.append([near(v, 3) for v in ((x - w / 2, z if dz > 0 else z - 1, w, 1) if dz else (x if dx > 0 else x - 1, z - w / 2, 1, w))])
    return out


def height(ground, x, z):
    """the ground's height at a place's own point"""
    if not ground: return 0.0
    H, q = ground['height_m'], ground['cell_m']; a, b = max(0.0, min(len(H[0]) - 1.001, x / q)), max(0.0, min(len(H) - 1.001, z / q)); i, j = int(a), int(b); u, v = a - i, b - j
    return (H[j][i] * (1 - u) + H[j][i + 1] * u) * (1 - v) + (H[j + 1][i] * (1 - u) + H[j + 1][i + 1] * u) * v


def from_patch(g, W, D, folder):
    """heights of a terrain patch under the place, and where one can't go: water, cliffs, the patch's end"""
    from lowpoly import terrain
    P = terrain.Patch(terrain.load(os.path.join(folder, g['patch']))); at, turn = g.get('at', [0, 0]), g.get('turn', 0); q = g.get('cell_m') or (0.5 if W * D < 1500 else 1.0); a = math.radians(turn); c, s = math.cos(a), math.sin(a); H, N = [], []; last = 0.0
    for j in range(int(math.ceil(D / q)) + 1):
        H.append([]); N.append([])
        for i in range(int(math.ceil(W / q)) + 1):
            x, z = min(W, i * q), min(D, j * q); p = P.at(at[0] + x * c + z * s, at[1] - x * s + z * c); last = p['y'] if p else last; H[-1].append(near(last, 3))
            N[-1].append(0 if p and p['walk'] and p['water_m'] > 0.05 and p['slope_deg'] <= 38 else 1)
    return {'source': g['patch'], 'cell_m': q, 'height_m': H, 'no_walk': N}, {'at': [at[0], 0, at[1]], 'turn': turn}


def _middles(m):
    """the middle of each loose part of a mesh"""
    up = {}
    def root(k):
        while up.setdefault(k, k) != k: k = up[k]
        return k
    key = lambda i: tuple(round(v, 3) for v in m.P[i])
    for t in m.T: up[root(key(t[0]))] = root(key(t[1])); up[root(key(t[1]))] = root(key(t[2]))
    G = {}
    for k in list(up): G.setdefault(root(k), []).append(k)
    return [tuple((min(p[k] for p in P) + max(p[k] for p in P)) / 2 for k in range(3)) for P in G.values()]


def from_building(path, room_at=None, storey=None, given=None):
    """size, doors, windows, hearths and stairs of a room in a building: a species with walls, or its .scn.json (compose_room.py says how); of a site, its yard"""
    from lowpoly import compose_room
    return compose_room.room(path, room_at, storey, given)


def inside(S, folder='.'):
    """a request's space with "from" worked out. What a person says beside it wins; with size_m and doors a room no program finds will do"""
    b = from_building(os.path.join(folder, S['from']), S.get('room_at'), S.get('storey'), S)
    if S.get('size_m') and not S.get('doors') and any(abs(x - y) > .05 for x, y in zip(S['size_m'], b['size_m'])): raise ComposeError('space.size_m: the room in %s is %g x %g m; leave size_m out, or give doors, too' % (S['from'], *b['size_m']))
    return dict(b, **{k: v for k, v in S.items() if v is not None})


def from_here(path, home):
    """a path as a file in the folder home names it: relative, or whole when it is on another drive"""
    try: return os.path.relpath(path, home).replace('\\', '/')
    except ValueError: return os.path.abspath(path).replace('\\', '/')


def from_scene(d, path):
    """the open ground of a site that lp build set out: its yard, the way in, the doors of its houses, and what stands in it"""
    y = d.get('yard')
    if not y: raise ComposeError('space.from: %s has no "yard"; lp build writes one for a palace or castle, else give size_m, doors and solid' % path)
    shut = _shut(y); site = _site(d, path)
    if shut: site['shut'] = shut
    return {'zones': json.loads(json.dumps(y.get('zones') or [])), 'ways': json.loads(json.dumps(y.get('ways') or [])), 'site': site, 'size_m': y['rect'][2:], 'height_m': 3.0, 'doors': json.loads(json.dumps([o for o in y['doors'] if o['id'] not in shut])), 'windows': [], 'solid': json.loads(json.dumps(y['solid'])), 'origin': {'at': [y['rect'][0], 0, y['rect'][1]], 'turn': 0}}


def _shut(y, lane=1.2, q=.25):
    """the doors of a ruin's yard that its own heaps cut off from the gate, before anything is set out: nobody is asked to keep a way to them"""
    from lowpoly import compose_checks as K
    main = next((o for o in y['doors'] if o.get('main')), None)
    if not main or main.get('at_m') is None or not any(b['id'].startswith('heap_') for b in y['solid']): return []
    W, D = y['rect'][2:]; nx, nz = int(W / q), int(D / q); free = [True] * (nx * nz); r = lane / 2 - .6 * q
    def cells(P):
        X, Z = [p[0] for p in P], [p[1] for p in P]
        return [(i, j) for j in range(max(0, int(min(Z) / q)), min(nz, int(max(Z) / q) + 1)) for i in range(max(0, int(min(X) / q)), min(nx, int(max(X) / q) + 1)) if K.inside(((i + .5) * q, (j + .5) * q), P)]
    for b in y['solid']:
        x, z, w, d = b['rect']
        for i, j in cells(K.outline(x + w / 2, z + d / 2, w, d, b.get('turn') or 0, grow=r)): free[j * nx + i] = False
    def before(o):
        t = {'N': 0, 'E': 270, 'S': 180, 'W': 90}[o['wall']] if o.get('wall') else o['turn']; at = o['at'] if o.get('at') else {'N': [o['at_m'], 0], 'S': [o['at_m'], D], 'W': [0, o['at_m']], 'E': [W, o['at_m']]}[o['wall']]
        f = K.head(t); deep = (o.get('landing_m') or 1.6) + .2; return cells(K.outline(at[0] + f[0] * deep / 2, at[1] + f[1] * deep / 2, max(.4, o['width_m']), deep, t))
    todo = [c for c in before(main) if free[c[1] * nx + c[0]]]; seen = set(todo)
    if not todo: return []
    while todo:
        i, j = todo.pop()
        for n in ((i - 1, j), (i + 1, j), (i, j - 1), (i, j + 1)):
            if 0 <= n[0] < nx and 0 <= n[1] < nz and free[n[1] * nx + n[0]] and n not in seen: seen.add(n); todo.append(n)
    return [o['id'] for o in y['doors'] if o is not main and not any(c in seen for c in before(o))]


def _site(d, path):
    """what the walls say of the place: their stone, broken, and how far the years have gone (0 to 1)"""
    from lowpoly import ruin as U
    stone, aged = {}, []; f = os.path.dirname(os.path.abspath(path))
    for n in sorted({t['species'] for t in d['things']}):
        try: q = read(os.path.join(f, n))
        except ComposeError: continue
        if q.get('kind') != 'building': continue
        M = q.get('materials') or {}; own = (q.get('after') or {}).get('ruin')
        if own: P = U.parts({k: v for k, v in own.items() if k in U.KEYS and v is not None}); aged.append((P['collapse'], P['wear'], P['growth']))
        for b in q['bases'].values():
            for p in b['pieces']:
                m = M.get(str(p.get('material')).split('/')[0]) or {}
                if p.get('shape') == 'wall' and m.get('motif') in U.STONE: k = json.dumps(M.get('ruin_core') or m, sort_keys=True); stone[k] = stone.get(k, 0) + 1
    a = [sum(v) / len(aged) for v in zip(*aged)] if aged else [0, 0, 0]; return {'stone': _broken(json.loads(max(sorted(stone), key=stone.get))) if stone else None, 'ruin': near(max(a[0], .75 * max(a[1:])), 2), 'wear': near(a[1], 2), 'growth': near(a[2], 2)}


def _broken(m):
    """a wall's material as its stones look inside: no joints, the same colours"""
    if m['motif'] == 'rock_face': return m
    from lowpoly import scn_materials
    own = dict(scn_materials.motif_of(m['motif'])['colours'], **{k: v for k, v in (m.get('palette') or {}).items() if isinstance(v, str)}); n = next((n for n in ('stone', 'sand_stone', 'brick', 'mud', 'rock') if n in own), None); P = {'rock' + e: own[n + e] for e in ('', '_dark', '_light') if n and n + e in own}; P.update({k: own[k] for k in ('warm', 'cool') if k in own})
    return {'motif': 'rock_face', 'tile_m': 2.0, 'params': {'beds': 0, **({'moss': m['params']['moss']} if 'moss' in (m.get('params') or {}) else {})}, 'palette': P}


# ------------------------------------------------------------------ the request
def _counted(v, A, S):
    if A <= S[0]: return v[0] * max(.5, A / S[0]) if v[0] > 1 else v[0]
    if A >= S[2]: return v[2]
    i = 0 if A <= S[1] else 1; return v[i] + (v[i + 1] - v[i]) * (A - S[i]) / (S[i + 1] - S[i])


def space_(S, out): return space({k: v for k, v in S.items() if k != 'from'}, out)


def draft(place, size=None, style=None, density='normal', name=None, space=None):
    """a request from a card: counts by floor area, every piece with its relations and its reason"""
    c = card(place); out = c['setting'] == 'outdoor'; size = [float(x) for x in (size or (space or {}).get('size_m') or _shape(c))]; A = size[0] * size[1]; k = rules()['density'].get(density)
    if not k: raise ComposeError('density: %s' % ', '.join(rules()['density']))
    if out and (space or {}).get('solid'): A = max(.4 * A, A - sum(b['rect'][2] * b['rect'][3] for b in space['solid']))                # by the ground that is free
    P = []; n = lambda v: _counted(v, A, c['size_m2']); heaps = ((space or {}).get('site') or {}).get('ruin', 0) > .3
    for p in c['pieces']:
        m = n(p['count']); m = int(m * (k['main'] if m > 2 else 1) * (.55 if heaps and m > 2 and classes()[p['role']]['class'] == 'ruin' else 1) + .5)          # the fallen walls have left their heaps already
        if any(q in p['relations'] for q in ('mirror',)): m += m % 2
        W = json.loads(json.dumps(p['with']))
        for w in W:
            if isinstance(w.get('count'), list): w['count'] = int(_counted(w['count'], A, c['size_m2']) + .5)
        W = [w for w in W if w.get('count', 1)]
        for i in range(m): P.append({'id': p['role'] + (str(i + 1) if m > 1 else ''), 'role': p['role'], 'relations': json.loads(json.dumps(p['relations'])), 'with': json.loads(json.dumps(W)), 'strength': p['strength'], 'zone': p['zone'], 'why': p['why']})
    count = lambda L: [dict({a: b for a, b in f.items() if a != 'count'}, count=m) for f in L for m in [int(n(f['count']) * (1 if 'why' in f else k['small']) + .5)] if m]
    S = dict(space or {}); S['size_m'] = size
    if out and not S.get('doors') and c.get('paths'):
        w = round(min(c['paths']['width_m'][0] + .4, size[0] / 3), 2); S['doors'] = [{'id': 'main', 'wall': 'S', 'at_m': round(size[0] / 2, 2), 'width_m': w, 'main': True}] + ([{'id': 'far', 'wall': 'N', 'at_m': round(size[0] * (.5 if 'axis' in c['order'] else .4), 2), 'width_m': w}] if c['paths']['entries'][1] > 1 else [])
    if not out and 'doors' not in S and not S.get('from'): S['doors'] = [{'id': 'main', 'wall': 'S', 'at_m': round(size[0] * (.5 if 'axis' in c['order'] else .7), 2), 'width_m': 1.0, 'main': True}]; v = round(min(1.2, size[0] / 2.6, size[1] / 2), 2); S.setdefault('windows', [{'id': 'window1', 'wall': 'W', 'at_m': round(size[1] / 2, 2), 'width_m': v}, {'id': 'window2', 'wall': 'N', 'at_m': round(max(size[0] / 4, v / 2 + .1), 2), 'width_m': v}])
    if not out: S.setdefault('height_m', 2.8 if A < 50 else 4.0 if A < 120 else 6.0)
    g = rules()['gaps_m']; lane = min(g['lane_outdoor'], c['paths']['width_m'][0]) if out else g['lane_indoor'] if A > 9 else g['lane_small']
    r = {'compose_version': 1, 'name': name or place, 'place': place, 'setting': c['setting'], 'style': style or default_style(c), 'mix': [], 'assets': [], 'space': S, 'people': {'number': None, 'wealth': 2}, 'density': density, 'state': {'use': .5, 'event': None}, 'camera': {'pitch_deg': 50, 'heading_deg': 0},
         'limits': {'lane_m': lane, 'pieces': None, 'forbid': [], 'loop': None, 'lane_to': [], 'year': None}, 'pieces': P, 'fill': count(c['fill']), 'tops': c['surface_sets'], 'hung': count(c.get('hung', []))}
    if out: r['path_m'] = min(2.4, c['paths']['width_m'][0])
    if c.get('ruin') is not None or S.get('site'): r['state']['ruin'] = S['site']['ruin'] if S.get('site') else c['ruin']
    if c.get('stations'):                                                                                # the corners of a yard, each with its job
        from lowpoly import compose_yard as Y
        zones, _ = Y.set_out(space_(S, out), Y.names(c, A), r['limits'], density); have = {p['role'] for p in P}; own = Y.pieces(zones, {Y.station(n) for n in Y.names(c, 1e9)}); r['pieces'] = P + [p for p in own if not (p['role'] in ('well', 'basin', 'campfire') and p['role'] in have)]
        for s in own:                                                                                   # the card's own well or fire stands on the station's ground, what belongs to it finds it there
            p = next((p for p in P if p['role'] == s['role'] in ('well', 'basin', 'campfire')), None)
            if p and p.get('zone') not in {z['name'] for z in zones}: p['zone'] = s['zone']
    if out and any(s.get('id') == 'basin' for s in S.get('solid') or []): _own_basin(r)
    return r


def _own_basin(r):
    """the building has water in its court: none beside it, and what looked at the card's basin looks where it likes"""
    gone = {'basin', 'well'}; r['pieces'] = [p for p in r['pieces'] if p['role'] not in gone]
    for p in r['pieces']: p['relations'] = {k: v for k, v in p['relations'].items() if not (isinstance(v, dict) and v.get('role') in gone)}


def _shape(c): A = c['size_m2'][0] * 1.2; w = round(math.sqrt(A * 1.35), 1); d = round(A / w, 1); return [d, w] if 'axis' in c['order'] else [w, d]
def default_style(c): p = c.get('period') or [None, None]; return 'larkwood' if (p[0] or 0) >= 1880 or 'modern' in c['name'].lower() else 'alehouse'


_num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)
def _n(a=-1e6, b=1e6): return ('a number from %g to %g' % (a, b) if b < 1e6 else 'a number over %g' % a if a > 0 else 'a number', lambda v: _num(v) and a <= v <= b)
def _l(n, a=-1e6, b=1e6): return ('%d numbers%s' % (n, ' over 0' if a > 0 else ''), lambda v: isinstance(v, (list, tuple)) and len(v) == n and all(_num(x) and a <= x <= b for x in v))
_T, _B, _ANY, _COUNT = ('a text', lambda v: isinstance(v, str)), ('true or false', lambda v: isinstance(v, bool)), ('', lambda v: True), ('a whole number, 0 to 500', lambda v: isinstance(v, int) and not isinstance(v, bool) and 0 <= v <= 500)
_TURN = ('degrees, or "any"', lambda v: _num(v) or v == 'any'); _GAP = ('metres, or [least, most]', lambda v: _num(v) or isinstance(v, (list, tuple)) and len(v) == 2 and all(map(_num, v)) and v[0] <= v[1])
_SIZE = _l(3, .01, 100); _OPENING = {'id': _T, 'wall': ('N, E, S or W', lambda v: v in COMPASS), 'at_m': _n(), 'at': _l(2), 'turn': _n(), 'width_m': _n(.2, 100), 'main': _B, 'landing_m': _n(0, 20), 'swing': _T, 'hinge': _T, 'sill_m': _n(), 'head_m': _n(), 'stair': _T}
_WITH = {'relation': _T, 'role': _T, 'count': _COUNT, 'gap_m': _n(0, 50), 'columns': ('a whole number, 1 to 20', lambda v: isinstance(v, int) and not isinstance(v, bool) and 1 <= v <= 20), 'aisle_m': _n(0, 20), 'diagonal': _B, 'size': _SIZE, 'asset': _T, 'why': _T}
# what each key of a request holds: (words, test), {} a table with these keys, [x] a list of x. A key that begins with "_" or "~" is not looked at; "~" in a table: others may be there, too
SHAPE = {'compose_version': _ANY, 'name': _T, 'place': _T, 'setting': ('indoor or outdoor', lambda v: v in ('indoor', 'outdoor')), 'style': _T, 'mix': [_ANY], 'assets': [_T], 'people': {'number': _n(0), 'wealth': _n(0, 10), '~': 1}, 'density': _T, 'about': _T, 'seed': _COUNT, 'path_m': _n(.2, 20), 'settings': _ANY,
         'space': {'from': _T, 'size_m': _l(2, .5, 5000), 'height_m': _n(1, 200), 'doors': [dict(_OPENING, **{'~': 1})], 'windows': [dict(_OPENING, **{'~': 1})], 'solid': [{'id': _T, 'rect': _l(4), 'turn': _n(), 'height_m': _n(0), '~': 1}], 'keep_clear': [_l(4)], 'ground': _ANY, 'origin': _ANY, 'room_at': _l(2), 'storey': ('a whole number: 0 the ground floor', lambda v: isinstance(v, int) and not isinstance(v, bool)),
                   'hearths': [_ANY], 'zones': [_ANY], 'ways': [_ANY], 'site': _ANY, 'above': [_T], 'low': [_l(4)]},
         'state': {'use': _n(0, 1), 'wear': _n(0, 1), 'neglect': _n(0, 4), 'event': _T, 'ruin': _n(0, 1)}, 'camera': {'pitch_deg': _n(0, 90), 'heading_deg': _n(), 'free': _B},
         'limits': {'lane_m': _n(.3, 20), 'pieces': _n(1), 'forbid': [_T], 'loop': {'width_m': _n(.5, 50), 'island_m2': _n(.1, 1e5)}, 'lane_to': [_T], 'year': _n()},
         'pieces': [{'id': _T, 'role': _T, 'count': ('a whole number, 1 to 100', lambda v: isinstance(v, int) and not isinstance(v, bool) and 1 <= v <= 100), 'relations': {'~': 1}, 'with': [_WITH], 'strength': ('must, should or like', lambda v: v in ('must', 'should', 'like')), 'zone': _T, 'why': _T, 'home': _T, 'at': ('[x, z], or [x, y, z]', lambda v: isinstance(v, (list, tuple)) and len(v) in (2, 3) and all(map(_num, v))), 'turn': _TURN, 'at_hint': _l(3), 'size': _SIZE, 'asset': _T, 'variant': _COUNT, 'tint': _ANY,
                     'by_solid': _B, 'off_wall_m': _n(0, 20), 'focus': _B, 'pattern': _T, 'stage': _COUNT, 'flue': _ANY}],
         'fill': [{'role': _T, 'count': _COUNT, 'size': _SIZE, 'asset': _T, 'why': _T}], 'hung': [{'role': _T, 'count': _COUNT, 'size': _SIZE, 'asset': _T, 'why': _T, 'over': _T}], 'tops': [{'set': _T, 'on': _T, 'share': _n(0, 1), 'why': _T}]}


def misfits(v, shape=SHAPE, name=''):
    """[text]: every key of a request that is not known, or holds the wrong kind of thing. null is as good as left out"""
    if v is None: return []
    if isinstance(shape, dict):
        if not isinstance(v, dict): return ['%s: should be {...}' % (name or 'a request')]
        dot = name + '.' if name else ''; return [e for k, x in v.items() for e in (misfits(x, shape[k], dot + k) if k in shape and k != '~' else [] if k[:1] == '_' or '~' in shape else ['%sunknown key %r%s' % (name + ': ' if name else '', k, _guess(k, shape))])]
    if isinstance(shape, list):
        if not isinstance(v, (list, tuple)): return ['%s: should be a list' % name]
        return [e for i, x in enumerate(v) for e in (misfits(x, shape[0], '%s[%d]' % (name, i)) if x is not None else ['%s[%d]: is null' % (name, i)])]
    return [] if shape[1](v) else ['%s: should be %s, not %s' % (name, shape[0], json.dumps(v)[:40])]


def request(r, folder='.'):
    """a request, complete: a path or a dict. Without "pieces", its card is drafted. Raises ComposeError with every fault"""
    if isinstance(r, str): folder = os.path.dirname(os.path.abspath(r)); r = read(r)
    if not isinstance(r, dict): raise ComposeError('a request is an object: {"compose_version": 1, ...}')
    r = json.loads(json.dumps(r)); err = misfits(r)
    if r.get('compose_version') != 1: raise ComposeError('compose_version: must be 1')
    err += settings.faults(r.get('settings'), folder)
    S = r.get('space') or {}
    if not err: err = ['space.solid[%d]: needs "rect": [x, z, width, depth], from the north-west corner' % i for i, b in enumerate(S.get('solid') or []) if not b.get('rect')]
    if err: raise ComposeError(err)
    if not S.get('size_m') and not S.get('from'): err.append('space.size_m: [width, depth], or "from": a building')
    if not r.get('place') and not r.get('pieces'): err.append('place: a card (lp compose places), or "pieces"')
    if r.get('density') and r['density'] not in rules()['density']: err.append('density: one of %s' % ', '.join(rules()['density']))
    if r.get('place') and r['place'] not in places() + variants(): err.append('place: no card %r; nearest: %s' % (r['place'], ', '.join(find(r['place'])[:5]) or 'none, see lp compose places'))
    if err: raise ComposeError(err)
    c = card(r['place']) if r.get('place') else None; out = (r.get('setting') or (c['setting'] if c else 'indoor')) == 'outdoor'
    if S.get('from'): S = inside(S, folder)
    A, most = S['size_m'][0] * S['size_m'][1], max(600, (12 if S.get('site') else 8) * c['size_m2'][2]) if c else 40000          # a site's court is measured with the houses that stand in it
    if A > most: raise ComposeError('space.size_m: %.0f m2 is too much for one %s (at most %.0f): make several places of it, or name a larger kind' % (A, r.get('place') or 'place', most))
    base = draft(r['place'], S['size_m'], r.get('style'), r.get('density', 'normal'), r.get('name'), S) if c else {'setting': 'indoor', 'style': 'alehouse', 'state': {'use': .5, 'event': None}, 'limits': {'lane_m': rules()['gaps_m']['lane_outdoor' if out else 'lane_indoor'], 'pieces': None, 'forbid': [], 'loop': None, 'lane_to': [], 'year': None}, 'people': {}, 'camera': {'pitch_deg': 50, 'heading_deg': 0}, 'mix': [], 'density': 'normal'}
    if r.get('pieces') is not None: base.update(fill=[], tops=[], hung=[])
    q = dict(base, **{k: v for k, v in r.items() if k not in ('limits', 'state', 'camera', 'space') and (v is not None or k == 'settings')}); q['space'] = dict(base.get('space') or {}, **S) if c and 'doors' not in S else S
    for k in ('limits', 'state', 'camera'): q[k] = dict(base[k], **{a: b for a, b in (r.get(k) or {}).items() if b is not None or base[k].get(a) is None})
    settings.of(r, folder).place(q, out)
    q['state'] = dict({'use': .5, 'wear': 0, 'neglect': 0, 'event': None, 'ruin': 0}, **q['state'])
    if S.get('site') and 'ruin' not in (r.get('state') or {}): q['state']['ruin'] = S['site']['ruin']                    # the walls tell how long nobody was here
    q['name'] = q.get('name') or q.get('place') or 'place'; q['setting'] = 'outdoor' if out else 'indoor'; q['assets'] = [a if os.path.isabs(a) else os.path.normpath(os.path.join(folder, a)) for a in q.get('assets') or []]
    if q['state']['event'] not in (None,) + tuple(events()['events']): err.append('state.event: one of %s' % ', '.join(events()['events']))
    many = []                                                                                            # "count": as many pieces of the same words, each to be placed by itself
    for p in q['pieces']:
        n = p.pop('count', 1) if isinstance(p, dict) else 1
        if n > 1 and 'at' in p: err.append('pieces: %s with "at" is one thing in one place, so not count %d' % (p.get('id') or p.get('role'), n)); n = 1
        many += [dict(json.loads(json.dumps(p)), **({'id': p['id'] + str(k + 1)} if k and p.get('id') else {})) for k in range(n)]
    q['pieces'] = many
    C = classes(); seen = set(); have = {p.get('role') for p in q['pieces']} | {w.get('role') for p in q['pieces'] for w in p.get('with') or []} | {f.get('role') for f in q.get('fill') or []}
    for i, p in enumerate(q['pieces']):
        w = 'pieces[%d]' % i
        if p.get('role') not in C: err.append('%s.role: %r is not a role of classes.json%s' % (w, p.get('role'), _guess(p.get('role'), C))); continue
        n = p.get('id') or p['role']; k = 2
        while n in seen and 'id' not in p: n = p['role'] + str(k); k += 1
        if n in seen: err.append('%s.id: %r is taken' % (w, n))
        p['id'] = n; seen.add(n); p.update(relations=p.get('relations') or {}, strength=p.get('strength') or 'must'); p['with'] = p.get('with') or []
        for k in [k for k, v in p.items() if v is None]: del p[k]
        p['why'] = p.get('why') or 'asked for'
        for a, b in p['relations'].items():
            if a not in RELATIONS + PATTERNS + ('spacing', 'grid_m', 'spacing_m'): err.append('%s.relations: %r is not one of %s' % (w, a, ', '.join(RELATIONS + PATTERNS)))
            elif a in ('near', 'apart', 'faces') and (not isinstance(b, dict) or b.get('role') not in C and b.get('role') != 'lane'): err.append('%s.relations.%s: {"role": a role%s}' % (w, a, '' if a == 'faces' else ', "gap_m": ...'))
            elif a in ('near', 'apart', 'faces') and b.get('gap_m') is not None and not (_num(b['gap_m']) if a == 'apart' else _GAP[1](b['gap_m']) and not _num(b['gap_m'])): err.append('%s.relations.%s.gap_m: %s' % (w, a, 'metres' if a == 'apart' else '[least, most] in metres'))
        for j, x in enumerate(p['with']):
            if x.get('count') is None: x['count'] = 1
            if x.get('relation') not in WITH: err.append('%s.with[%d].relation: one of %s' % (w, j, ', '.join(WITH)))
            if x.get('role') not in C: err.append('%s.with[%d].role: %r is not a role%s' % (w, j, x.get('role'), _guess(x.get('role'), C)))
        if p.get('home') not in (None,) + HOMES: err.append('%s.home: one of %s' % (w, ', '.join(HOMES)))
        if 'at' in p and p.get('turn', 'any') == 'any': p['turn'] = 0
        if p.get('asset') and p['asset'] not in _assets(q): err.append('%s.asset: no model %r in the folders of "assets"%s' % (w, p['asset'], _guess(p['asset'], _assets(q))))
    for k in ('fill', 'hung'):
        for i, f in enumerate(q.get(k) or []):
            if f.get('role') not in C: err.append('%s[%d].role: %r is not a role%s' % (k, i, f.get('role'), _guess(f.get('role'), C)))
            elif k == 'hung' and C[f['role']]['home'] not in ('hung', 'ceiling'): err.append('hung[%d].role: a %s does not hang' % (i, f['role']))
            f['count'] = 1 if f.get('count') is None else f['count']
    for i, t in enumerate(q.get('tops') or []):
        if t.get('set') not in sets(): err.append('tops[%d].set: one of %s' % (i, ', '.join(sets())))
        t['share'] = 1 if t.get('share') is None else t['share']
    for f in q['limits']['forbid']:
        if f not in C and f not in small(): err.append('limits.forbid: %r is not a role%s' % (f, _guess(f, C)))
    if not err: err += _tints(q)
    if err: raise ComposeError(err)
    q['space'] = space(q['space'], out, folder); q['_notes'] = _known_style(q['style']) + _fires(q) + (_houses(q) + _zones(q) if out else []); q['pieces'] = [dict(p) for p in q['pieces'] if p['role'] not in q['limits']['forbid']]; q['_folder'] = folder
    for k in ('fill', 'tops', 'hung'): q[k] = [f for f in q.get(k) or [] if f.get('role') not in q['limits']['forbid']]
    for t in q['limits']['lane_to']:
        if t not in seen: raise ComposeError('limits.lane_to: no piece with the id %r' % t)
    return q


def _assets(q, kept={}):
    """the names of the models in a request's folders"""
    k = tuple(q.get('assets') or ())
    if k not in kept: kept[k] = {a['asset'] for a in Catalogue(k, q.get('style')).all}
    return kept[k]


def _tints(q):
    """a colour for a slot its thing has not is refused here, not when the scene is written"""
    err = []; L = [(i, p) for i, p in enumerate(q['pieces']) if p.get('tint') is not None]
    if not L: return err
    from lowpoly import fx, scenery, scn_materials
    cat = Catalogue(q.get('assets') or [], q.get('style'))
    for i, p in L:
        w, t = 'pieces[%d].tint' % i, p['tint']
        if not isinstance(t, dict) or not all(fx._iscol(v) for v in t.values()): err.append('%s: {slot: "#rrggbb"}' % w); continue
        e = cat.look(p['role'], p.get('size'), p.get('asset'))
        if not e or not e.species or 'materials' not in e.species: continue
        S = scn_materials.slots(scenery.resolve(e.species)[0]); bad = [k for k in t if k not in S]
        if bad: err.append('%s: %s has no %s to colour; it has %s' % (w, p['role'].replace('_', ' '), ', '.join(map(repr, bad)), ', '.join(S) or 'none'))
    return err


def _row(s):
    """the style lp furnish knows by this word (an id, a name, an alias), as it is asked for there, or None"""
    from lowpoly import obj_furniture
    try: r, f = obj_furniture.resolve(str(s)) if s else (None, None)
    except ValueError: return None
    return r['id'] if r and r['status'] == 'roughly' else f


def _known_style(s):
    """a word that is no furniture style is told, with what is used instead"""
    have = sorted(os.path.basename(p)[:-5] for p in glob.glob(os.path.join(glob.escape(STYLES), '*.json')) if not os.path.basename(p).startswith('_'))
    return [] if s in have or _row(s) else ['style: there is no furniture style %r%s; %s is used (there are %s)' % (s, _guess(s, have), Catalogue((), s).style, ', '.join(have))]


def _fires(q):
    """a fire that needs a chimney goes where the building has one; returns what had to be left out"""
    H = q['space'].get('hearths')
    if H and any(h.get('drawn') for h in H):                                                             # the fire is what a sofa looks at
        for p in q['pieces']:
            if p['role'] == 'sofa' and (p['relations'].get('faces') or {}).get('role') == 'low_cabinet': p['relations']['faces'] = {'role': 'hearth', 'gap_m': [1.0, 4.5]}
    P = [p for p in q['pieces'] if p['role'] in ('hearth', 'great_hearth', 'floor_hearth') and 'at' not in p]; note = []
    if H is None or not P: return []
    if not H: return ['the building has no chimney: the %s stands where no flue is' % P[0]['role'].replace('_', ' ')]
    place = [h for h in H if not h.get('drawn')]; swap = {}
    for p in P:
        if place:
            h = place.pop(0); s = list(p.get('size') or classes()[p['role']]['size_m'])
            if h['role'] == 'floor_hearth' or p['role'] == 'floor_hearth': swap[p['role']] = h['role']; p['role'] = h['role']; s = list(classes()[h['role']]['size_m'])
            elif h['width_m'] < s[0]: p['size'] = [near(max(1.0, h['width_m']), 2), s[1], s[2]]
            p['flue'] = {k: h[k] for k in ('id', 'at', 'turn')}
        else: q['pieces'] = [o for o in q['pieces'] if o is not p]; note += [] if any(h.get('drawn') for h in H) else ['%s: the building has no more chimneys' % p['id']]
    for p in q['pieces']:                                                                                # who sat by the hearth sits by what is there
        for b in p['relations'].values():
            if isinstance(b, dict) and b.get('role') in swap: b['role'] = swap[b['role']]
    return note


def _houses(q):
    """a camp that has houses (solids with a door of their own) needs no tents; what stood by the great tent goes to the muster ground"""
    own = {d['id'] for d in q['space']['doors']} & {s['id'] for s in q['space']['solid']}; gone = [p for p in q['pieces'] if p['role'] in ('tent', 'command_tent') and 'at' not in p]
    if len(own) < 2 or not gone or not q['space'].get('zones'): return []
    q['pieces'] = [p for p in q['pieces'] if not any(p is g for g in gone)]; muster = next((z['name'] for z in q['space']['zones'] if z.get('name') == 'muster'), None)
    for p in q['pieces']:
        for k in ('near', 'faces', 'apart'):
            if (p['relations'].get(k) or {}).get('role') in ('tent', 'command_tent'):
                p['relations'] = {a: b for a, b in p['relations'].items() if a != k}
                if k == 'near' and muster: p['zone'] = muster
    return ['the houses of the site do instead of: %s' % ', '.join('%d %s' % (n, r) for r, n in sorted((r, sum(p['count'] if isinstance(p.get('count'), int) else 1 for p in gone if p['role'] == r)) for r in {p['role'] for p in gone}))]


def _zones(q):
    """gives every station its ground again, from the finished space: a file with other walls stays right"""
    from lowpoly import compose_yard as Y
    own = {base for c in Y.data()['stations'].values() for base in c['zone']} | set(Y.data()['stations']); N = list(dict.fromkeys(p['zone'] for p in q['pieces'] if p.get('zone') and Y.base(p['zone']) in own and 'at' not in p and 'at_hint' not in p)) if q.get('place') and card(q['place']).get('stations') or q['space'].get('zones') else []
    if not (q.get('place') and card(q['place']).get('stations')): N = [n for n in N if any(Y.base(z.get('name')) == Y.base(n) for z in q['space']['zones'])]
    order = Y.names(card(q['place']), 1e9) if q.get('place') else []; own = {p.get('zone') for p in card(q['place'])['pieces']} if q.get('place') else set(); site = {Y.base(z.get('name')) for z in q['space'].get('zones') or []}
    N = [n for n in N if n in order or n not in own or Y.base(n) in site]                                      # a card's own word for a part of the place ("fire") is no station
    if not N: return []
    N.sort(key=lambda n: order.index(n) if n in order else -1); Z, miss = Y.set_out(q['space'], N, q['limits'], q.get('density', 'normal')); q['space']['zones'] = Z; gone = [p for p in q['pieces'] if p.get('zone') in miss and p['strength'] != 'must']; q['pieces'] = [p for p in q['pieces'] if not any(p is g for g in gone)]
    return ['no ground for %s: %s' % (n, ', '.join(sorted({p['role'] for p in gone if p['zone'] == n}))) for n in miss if any(p['zone'] == n for p in gone)]


def _guess(w, have):
    import difflib
    g = difflib.get_close_matches(str(w), list(have), 2); return ' (did you mean %s?)' % ' or '.join(g) if g else ''


# ------------------------------------------------------------------ the catalogue
def slug(s): return ''.join(c if c.isalnum() else '-' for c in str(s).lower()).strip('-')


def _sum(e, v):
    """a text that begins with "=": a sum of numbers and w, d, h"""
    def go(n):
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)): return n.value
        if isinstance(n, ast.Name) and n.id in v: return v[n.id]
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.USub): return -go(n.operand)
        if isinstance(n, ast.BinOp) and type(n.op) in (ast.Add, ast.Sub, ast.Mult, ast.Div): a, b = go(n.left), go(n.right); return a + b if isinstance(n.op, ast.Add) else a - b if isinstance(n.op, ast.Sub) else a * b if isinstance(n.op, ast.Mult) else a / b
        raise ComposeError('makes.json: %r' % e)
    return round(go(ast.parse(e[1:].strip(), mode='eval').body), 4)


def _worked(o, v): return {k: _worked(x, v) for k, x in o.items()} if isinstance(o, dict) else [_worked(x, v) for x in o] if isinstance(o, list) else _sum(o, v) if isinstance(o, str) and o[:1] == '=' else o


def furnishing(role, size, style, name, seed=0, wear=0, tint=None):
    """the request for lp furnish that makes this role in this size, or None. Sizes a person could not use are left to the style"""
    from lowpoly import fx, obj_furniture as F
    c = classes().get(role) or {}; f = c.get('furnish')
    if not f: return None
    w, d, h = size; t = f['furnish']; r = dict(json.loads(json.dumps(f)), style=style, name=name, seed=seed); own = {}
    if wear: r['wear'] = round(wear, 2)
    if t in F.TABLES or t in ('shelf', 'cabinet'): own = {'width_m': round(w, 2), 'depth_m': round(max(d, .3) if t != 'cabinet' else d - .04, 2), 'height_m': round(h, 2)}
    if t == 'shelf': own['shelves'] = max(3, int(h / .42 + .5) + 1)
    if t == 'floor_lamp': own = {'height_m': round(h, 2)}
    if t in ('bench', 'sofa', 'bed'): one = {'bench': .6, 'sofa': .66, 'bed': .95}[t]; n = max(1, int(w / one + .35)); own = {'seats': n}
    if t == 'bed': own['height_m'] = .5
    if t == 'bench': own.update(seat_w_m=round(min(.8, max(.4, (w - .06) / own['seats'])), 2), seat_d_m=round(min(.6, max(.3, d - .12)), 2))
    if t == 'sofa': own['seat_w_m'] = round(min(.8, max(.5, (w - .14) / own['seats'])), 2)
    for k in ('height_m', 'depth_m', 'seat_d_m', 'shelves', 'width_m', None):
        try: F.furnish(dict(r, **own)); return dict(r, **own)
        except (ValueError, fx.FxError):
            if k is None: return None
            own.pop(k, None)


def recipe(role, size, style, name):
    """a simple species for lp scn, from makes.json and the style's own woods and cloths, or None"""
    M = _data('makes.json'); m = M['make'].get(role); plant = _data('plants.json')['plants'].get(role)
    if plant and not m: return dict({'scn_version': 1, 'name': name, 'about': 'a simple one for the role %s' % role}, **json.loads(json.dumps(plant)))
    if not m: return None
    from lowpoly import obj_furniture
    v = dict(zip('wdh', size)); d = _worked({k: x for k, x in m.items() if k not in ('surface_m',)}, v); st = obj_furniture.load(style); mats = dict(M['materials'])
    for k, pool in (('wood', 'woods'), ('fabric', 'fabrics'), ('metal', 'metals')): mats[k] = json.loads(json.dumps(st[pool][st['default'][k]]))
    mats['fabric']['tint'] = {'fabric': st['colours'].get(st['default'].get('colour'), '#7c6a58')}; mats['linen'] = json.loads(json.dumps(st['fabrics'].get('linen') or mats['fabric'])); col = [c for c in st['colours'] if c != st['default'].get('colour')]; mats['rugcloth'] = dict(json.loads(json.dumps(mats['fabric'])), tint={'fabric': st['colours'][col[0]] if col else '#7c6a58'}); used = []
    B = d.get('bases') or {'main': {'pieces': d['pieces']}}
    for p in (p for b in B.values() for p in b['pieces']):
        for x in p.values():
            if isinstance(x, str) and x in mats and x not in used: used.append(x)
    return dict({'scn_version': 1, 'name': name, 'kind': d['kind']}, **({'class': d['class']} if d.get('class') else {}), about='a first model for the role %s' % role, materials={k: mats[k] for k in used}, **({'nodes': d['nodes']} if d.get('nodes') else {}), bases=B, instance={'scale': [1, 1], 'width': [1, 1], 'yaw': 0, 'lean_deg': [0, 0]})


def box_of(species, seed=0):
    """(lo, hi, boards) of a species as it is drawn, without the instance's own rolls; boards: heights that carry things, or None"""
    from lowpoly import scenery
    i = scenery.assemble(scenery.Species(species), seed); P = i.mesh()['P']; lo, hi = [min(p[k] for p in P) for k in range(3)], [max(p[k] for p in P) for k in range(3)]
    b = [near(z.box()[1][1], 3) for z in getattr(i, 'pieces', ()) if z.id.startswith('shelf_')]; return lo, hi, sorted(b) or None


class Entry:
    """one way to fill a role. .asset its name, .path its species or None, .species the same as data, .size .lo .hi .boards; .make what builds it when it is not there yet"""
    def __init__(self, role, asset, species=None, path=None, make=None, box=None, style=None, boards=None):
        self.role, self.asset, self.species, self.path, self.make, self.style = role, asset, species, path, make, style
        if box is None and species: box = box_of(species)
        self.lo, self.hi = (box[0], box[1]) if box else (None, None); self.boards = boards or (box[2] if box and len(box) > 2 else None); self.size = [near(self.hi[k] - self.lo[k], 3) for k in (0, 2, 1)] if box else None
        if self.size and self.lo[1] < 0: self.size[2] = near(self.hi[1], 3)                              # what is sunk in the ground is not its height
    def middle(self): return ((self.lo[0] + self.hi[0]) / 2, (self.lo[2] + self.hi[2]) / 2) if self.lo else (0.0, 0.0)


class Catalogue:
    """models in folders: exported ones by their .scn.json, others by their species file. roles.json in a folder ({"asset": "role"}, as lp compose shop --make writes it) says what each is for"""
    def __init__(self, folders=(), style='alehouse', guess=True):
        self.style = style if os.path.isfile(os.path.join(STYLES, str(style) + '.json')) else _row(style) or ('larkwood' if style and any(w in str(style).lower() for w in ('modern', 'retro', 'warm', 'lounge')) else 'alehouse')
        self.guessing, self.found, self.kept, self.all, self.broken = guess, {}, {}, [], {}
        for f in folders:
            if not os.path.isdir(f): raise ComposeError('assets: no folder %s' % f)
            R = read(os.path.join(f, 'roles.json')) if os.path.isfile(os.path.join(f, 'roles.json')) else {}; done = set()
            for p in sorted(glob.glob(os.path.join(glob.escape(f), '**', '*.json'), recursive=True), key=lambda p: (not p.endswith('.scn.json'), p)):
                if os.path.basename(p) in ('roles.json',) or os.path.getsize(p) > 4e6: continue
                try: d = read(p)
                except ComposeError: continue
                if not isinstance(d, dict) or not ('scn_version' in d and d.get('kind')): continue
                name = d.get('slug') or os.path.basename(p)[:-5]
                if name not in done: done.add(name); self.all.append({'asset': name, 'path': p, 'd': d, 'role': R.get(name), 'sidecar': d.get('format') == 'lowpoly-scenery'})

    def _entry(self, a, role):
        if a['path'] not in self.kept:
            d = a['d']
            if a['sidecar']: b = d['bases'][0]['box']; self.kept[a['path']] = Entry(role, a['asset'], None, a['path'], None, (b[0], b[1]), d.get('style'))
            else:
                from lowpoly import scenery
                try: self.kept[a['path']] = Entry(role, a['asset'], scenery.load(a['path']), a['path'], style=(d.get('furnish') or {}).get('style'))
                except Exception as e: self.kept[a['path']] = None; self.broken[a['asset']] = (getattr(e, 'errors', None) or [str(e) or type(e).__name__])[0]
        return self.kept[a['path']]

    def _fits(self, a, role, size):
        """how well a model fills a role, lower is better, or None"""
        c = classes().get(role) or {'kind': None, 'class': None, 'owner': 'objects'}
        if a['role']: s = 0 if a['role'] == role else 2 if a['role'] in c.get('may_stand_in', ()) else None
        else:
            words = role.split('_'); n = a['asset'].replace('_', '-').split('-'); s = 1 if all(w in n for w in words) else None
            if s is None and c['owner'] == 'scenery' and a['d'].get('kind') == c['kind'] and self.guessing: s = 3
        if s is None: return None
        e = self._entry(a, role)
        if not e or not e.size: return None
        lim = .16 if c['owner'] != 'scenery' and role in classes() else 1.4; off = max(abs(x / y - 1) if x > y else abs(y / x - 1) for x, y in zip([max(v, .02) for v in e.size], [max(v, .02) for v in size]))
        return None if off > (lim if a['role'] != role else max(lim, .6)) else s + off

    def look(self, role, size=None, asset=None):
        """the best Entry for a role: a model from the folders, else one that lp furnish or lp scn can make now (.make), else None"""
        size = list(size or (classes().get(role) or small().get(role) or {}).get('size_m') or (.2, .2, .2)); k = (role, tuple(size), asset)
        if k in self.found: return self.found[k]
        if asset:
            a = next((a for a in self.all if a['asset'] == asset), None); e = self._entry(a, role) if a else None
            if e: self.found[k] = e; return e
        best = sorted((s, a['asset']) for a in self.all for s in [self._fits(a, role, size)] if s is not None)
        if best: a = next(a for a in self.all if a['asset'] == best[0][1]); e = self._entry(a, role)
        else: e = self._make(role, size)
        self.found[k] = e; return e

    def _make(self, role, size):
        c = classes().get(role); s = c['size_m'] if c else small()[role]['size_m'] if role in small() else size; odd = any(abs(a - b) > .011 for a, b in zip(size, s)); name = '%s-%s' % (self.style, slug(role)) + ('-%s' % '-'.join('%d' % round(100 * x) for x in size) if odd else ''); r = furnishing(role, size, self.style, name)
        if r:
            from lowpoly import fx, obj_furniture
            try: return Entry(role, name, obj_furniture.furnish(r), None, {'tool': 'lp furnish', 'request': r}, style=self.style)
            except (ValueError, fx.FxError): return None                                                                       # a size no such thing has: a brief instead
        d = recipe(role, size, self.style, name); M = _data('makes.json')['make'].get(role) or {}
        if not d: return None
        from lowpoly import scenery
        try: return Entry(role, name, d, None, {'tool': 'lp scn', 'species': d}, style=self.style, boards=_worked(M['surface_m'], dict(zip('wdh', size))) if 'surface_m' in M else None)
        except (ValueError, scenery.ScnError): return None                                                                    # a shape this version does not know: a brief instead


# ------------------------------------------------------------------ what comes out of a layout
def catalogue(L): return Catalogue((L.get('request') or {}).get('assets') or [], L.get('style'))


def shop(L, cat=None):
    """[line]: what the layout needs and no folder holds, the most needed first. "make" holds a request for lp furnish or a species for lp scn, ready to use; without it, a brief for the skill that owns the thing"""
    cat = cat or catalogue(L); C = classes(); lines = {}; want = {p['id']: p for p in (L.get('request') or {}).get('pieces', [])}
    for i in L['items']:
        if i['asset']: continue
        c = C.get(i['role']) or {'kind': 'prop', 'class': None, 'owner': 'objects', 'home': 'on'}; s = i['size'] if not i.get('tip') else None; e = cat.look(i['role'], i.get('wish') if i['mount'] == 'ceiling' else (want.get(i['id']) or {}).get('size')); size = i.get('wish') if i['mount'] == 'ceiling' and i.get('wish') else (want.get(i['id']) or {}).get('size') or (C.get(i['role']) or small().get(i['role']) or {'size_m': i['size']})['size_m']
        if c['owner'] == 'terrain': continue
        k = (i['role'], tuple(size)); l = lines.get(k)
        if not l:
            tol = .15 if c['owner'] != 'scenery' else .3; l = lines[k] = {'role': i['role'], 'name': e.asset if e else '%s-%s' % (cat.style, slug(i['role'])), 'kind': c['kind'], 'class': c.get('class'), 'owner': c['owner'], 'size_m': size, 'size_from': [near(x * (1 - tol), 3) for x in size], 'size_to': [near(x * (1 + tol), 3) for x in size], 'style': L.get('style'),
                'back': 'wall' if c['home'] in ('wall', 'corner', 'hung') else 'ceiling' if c['home'] == 'ceiling' else None, 'carries': [], 'count': 0, 'strength': 'like', 'why': i['why'], 'make': e.make if e else None}
        l['count'] += 1; st = (want.get(i['id']) or want.get(i['group']) or {}).get('strength', 'like'); l['strength'] = min(l['strength'], st, key=('must', 'should', 'like').index)
        for t in L['items']:
            if t['on'] == i['id'] and t['role'] not in l['carries']: l['carries'].append(t['role'])
    skill = {'scenery': 'lowpoly-scenery', 'structures': 'structures', 'objects': 'objects', 'characters': 'lowpoly-characters'}
    for l in lines.values():
        if not l['make']: l['brief'] = '%s, %s%s, %s wide, %s deep, %s high, style %s%s; %s. For the %s skill.' % (l['role'].replace('_', ' '), l['kind'] or 'thing', '/' + l['class'] if l['class'] else '', *['%.2f to %.2f m' % (a, b) for a, b in zip(l['size_from'], l['size_to'])], l['style'], ', back to a wall' if l['back'] == 'wall' else '', l['why'], skill.get(l['owner'], l['owner']))
    return sorted(lines.values(), key=lambda l: (('must', 'should', 'like').index(l['strength']), l['role'] in small(), -l['count'], l['role']))


def make(lines, folder):
    """writes every line that can be made as a species file into the folder, and roles.json; returns the names"""
    from lowpoly import obj_furniture
    os.makedirs(folder, exist_ok=True); p = os.path.join(folder, 'roles.json'); R = read(p) if os.path.isfile(p) else {}; done = []
    for l in lines:
        if not l['make']: continue
        d = l['make'].get('species') or obj_furniture.furnish(l['make']['request']); write(os.path.join(folder, l['name'] + '.json'), d); R[l['name']] = l['role']; done.append(l['name'])
    if done: write(p, dict(sorted(R.items())))
    return done


def pose(i, e=None):
    """(position, quaternion) of the model's own pivot for an item: the item says where its box is, a model's pivot need not be in the middle of its box; a fallen thing is laid on its side here"""
    from lowpoly import scenery
    from lowpoly.fx import qmul, qrot
    y = scenery.axis_q((0.0, 1.0, 0.0), i['turn']); s = i.get('scale', 1); at = i['at']
    if not e or not e.lo: return tuple(at), y
    t = {None: None, 'front': ((1, 0, 0), 90), 'back': ((1, 0, 0), -90), 'left': ((0, 0, 1), 90), 'right': ((0, 0, 1), -90)}[i.get('tip')]; q = qmul(y, scenery.axis_q(t[0], t[1])) if t else y; P = [qrot(q, (x * s, v * s, z * s)) for x in (e.lo[0], e.hi[0]) for v in (max(0.0, e.lo[1]) if not i.get('mount') else e.lo[1], e.hi[1]) for z in (e.lo[2], e.hi[2])]
    mx, mz = ((min(p[k] for p in P) + max(p[k] for p in P)) / 2 for k in (0, 2)); up = min(p[1] for p in P) if t or i.get('mount') else 0.0
    if not t: a, b = e.middle(); m = qrot(y, (a * s, 0.0, b * s)); mx, mz = m[0], m[2]
    return (at[0] - mx, at[1] - up, at[2] - mz), q


def export(L, cat=None, middle=False):
    """placements for an engine, in the plugin's own axes and in the world (space.origin). middle: round the middle of the place instead of its north-west corner"""
    from lowpoly import scenery
    from lowpoly.fx import qmul, qrot
    cat = cat or catalogue(L); o = L['space']['origin']; oq = scenery.axis_q((0.0, 1.0, 0.0), o['turn']); W, D = L['space']['size_m']; C = classes(); out = []
    for i in L['items']:
        e = cat.look(i['role'], None, i['asset']) if i['asset'] else None; p, q = pose(i, e); p = (p[0] - (W / 2 if middle else 0), p[1], p[2] - (D / 2 if middle else 0)); p = qrot(oq, p); q = qmul(oq, q); p = [near(a + (0 if middle else b), 4) for a, b in zip(p, o['at'])]
        T = tags(i['role']); out.append({'id': i['id'], 'asset': i['asset'], 'position': p, 'rotation': [near(x, 6) for x in q], 'yaw': near((i['turn'] + o['turn']) % 360, 2), 'scale': i['scale'], 'variant': i['variant'], 'state': i['state'], 'tint': i['tint'], 'parent': i['on'], 'group': i['group'], 'mount': i['mount'], 'detail': i['detail'],
            'fades': 'fades' in T or C.get(i['role'], {}).get('home') == 'ceiling', 'walkable': bool(T & FLAT), 'static': i['on'] is None and not (T & {'seat'}), 'lock': i['lock'], 'box': {'at': i['at'], 'size': i['size'], 'turn': i['turn']}, 'role': i['role']})
    return {'format': 'lowpoly-placement', 'version': 1, 'name': L['name'], 'about': 'Metres, degrees, right-handed, +Y up, +Z a piece\'s front; quaternions x y z w. position and rotation are the model\'s own pivot in the world; box is the thing\'s outline in the place. For a left-handed engine negate x of every position, and y and z of every quaternion (yaw changes its sign), as for scenery files. parent: move or remove them together. Update by id: a second import adds nothing.',
            'origin': o, 'size_m': [W, D], 'middle': middle, 'seed': L['seed'], 'missing': sorted({i['role'] for i in L['items'] if not i['asset']}), 'things': out, 'ways': L.get('ways', [])}


def overhead(L):
    """the nodes that are over the room of a layout: what a picture from above leaves out"""
    return L['space']['above'] if isinstance(L['space'].get('above'), list) else ['roof', 'upper'] if L['setting'] == 'indoor' else []


def scene(L, out, into=None, hide=(), cat=None):
    """the layout as a scene for lp scn scene, lp scn bundle and lp ruin, written to `out`; into: the building or the scene it stands in, whose nodes named in `hide` are left out (a roof, to look in, and what hangs from the ceiling with it).
    Models that no folder holds are made into the folder things/ beside it. Returns (scene, [roles that have no model])"""
    from lowpoly import fx, scenery
    from lowpoly.compose_sheet import Stage
    cat = cat or catalogue(L); out = os.path.abspath(out); home = os.path.dirname(out); rel = lambda p: from_here(p, home); things, miss, made = [], [], {}; o = L['space']['origin']; base = {}
    if into:
        base = read(into); f = os.path.dirname(os.path.abspath(into))
        if 'things' in base:
            for t in base['things']:
                p = os.path.join(f, t['species']); h = sorted(set(t.get('hide') or []) | set(hide) & set(read(p).get('nodes') or {})); things.append(dict({k: v for k, v in t.items() if k != 'hide'}, species=rel(p), **({'hide': h} if h else {})))
        else: things.append({'id': 'building', 'species': rel(os.path.abspath(into)), 'at': [0, 0], 'hide': [h for h in hide if h in (base.get('nodes') or {})]})
    site = L['space'].get('site') or {}; old = max((L.get('state') or {}).get('ruin') or 0, 0); grey = site.get('stone')
    def aged(d, role):
        """broken stone is the walls' own stone, and what stood there as long as they did is as worn and as green"""
        if grey and 'rubble' in (d.get('materials') or {}): d = dict(d, materials=dict(d['materials'], rubble=grey))
        if old < .1 or not d.get('materials') or role in _data('stations.json')['weeds']['roles']: return d
        from lowpoly import ruin as U
        try: return U.dress(d, collapse=0, wear=near(max(old, site.get('wear', 0)), 2), growth=near(.8 * max(old, site.get('growth', 0)), 2))
        except (scenery.ScnError, ValueError, KeyError): return d
    names = {t['id'] for t in things}; seen = {}; q0 = scenery.axis_q((0.0, 1.0, 0.0), o['turn'])
    for i in L['items']:
        if into and 'roof' in hide and i['mount'] == 'ceiling': continue      # what hangs from the ceiling goes with it
        e = cat.look(i['role'], i.get('wish'), i['asset'])
        if not e or not (e.path or e.species): miss.append(i['role']); continue
        if e.path: f = rel(os.path.abspath(Stage._source(e.path)))
        else:
            f = 'things/%s.json' % e.asset
            if f not in made: made[f] = aged(e.species, i['role']); os.makedirs(os.path.join(home, 'things'), exist_ok=True); write(os.path.join(home, f), made[f])
        p, q = pose(i, e); p = fx._add(fx.qrot(q0, p), o['at']); n = i['id']; k = 2
        while n in names: n = '%s.%d' % (i['id'], k); k += 1
        names.add(n); t = {'id': n, 'species': f, 'at': [near(p[0], 4), near(p[2], 4)]}
        if abs(p[1]) > 1e-4: t['lift_m'] = near(p[1], 4)
        if i.get('tip'): t['q'] = [near(v, 6) for v in fx.qmul(q0, q)]
        elif (i['turn'] + o['turn']) % 360: t['yaw_deg'] = near((i['turn'] + o['turn']) % 360, 2)
        if i['scale'] != 1: t['scale'] = i['scale']
        if i['variant'] or not e.path: t['seed'] = i['variant'] if e.path else seen.setdefault(f, 0); seen[f] = seen.get(f, 0) + 1
        if isinstance(i['tint'], dict) and i['tint']: t['tint'] = i['tint']
        if i['state'] == 'open':
            m = {k for k, v in ((e.species or read(Stage._source(e.path))).get('nodes') or {}).items() if v.get('move')}
            if m: t['state'] = {k: 'open' for k in sorted(m)}
        things.append(t)
    W, D = L['space']['size_m']; far = max([W / 2, D / 2] + [abs(o['at'][0]) + W, abs(o['at'][2]) + D] if not into else [1]); s = {'scene_version': 1, 'name': L['name'], 'about': 'Set out by lp compose, seed %s.' % L['seed']}
    s['ground'] = base.get('ground') or ({'motif': 'turf'} if L['setting'] == 'outdoor' else {'motif': 'soil'} if into else {'motif': 'boards'}); s['size_m'] = base.get('size_m') or [near(2 * far, 1)] * 2
    if into and 'things' not in base:
        b = scenery.assemble(scenery.Species(scenery.load(into)), 0).mesh()['P']; s['size_m'] = [near(2 * max(abs(p[k]) for p in b) + 3, 1) for k in (0, 2)]
    if base.get('yard'): s['yard'] = base['yard']
    s['things'] = things; write(out, s); return s, sorted(set(miss))


TIPS = ('front', 'back', 'left', 'right')
_ITEM = ('id', 'role', 'asset', 'at', 'turn', 'size', 'scale', 'variant', 'state', 'tint', 'group', 'on', 'mount', 'detail', 'lock')


def lacks(L):
    """[text]: what a layout needs before it can be locked, changed, drawn or handed on, and has not"""
    kinds = (('name', str, 'a text'), ('setting', str, 'a text'), ('seed', int, 'a whole number'), ('space', dict, 'a table'), ('limits', dict, 'a table'), ('state', dict, 'a table'), ('items', list, 'a list'), ('stats', dict, 'a table'), ('request', dict, 'a table: the request it was solved from'))
    err = ['%s: should be %s' % (k, w) for k, t, w in kinds if not isinstance(L.get(k), t)]; S = L.get('space') if isinstance(L.get('space'), dict) else {}
    if S and not _l(2, .01)[1](S.get('size_m')): err.append('space.size_m: [width, depth]')
    if S and not (isinstance(S.get('origin'), dict) and _l(3)[1](S['origin'].get('at')) and _num(S['origin'].get('turn'))): err.append('space.origin: {"at": [x, y, z], "turn": degrees}')
    for n, i in enumerate(L['items'] if isinstance(L.get('items'), list) else ()):
        if not isinstance(i, dict): err.append('items[%d]: should be a table' % n); continue
        w = 'items[%d] %s' % (n, i.get('id', '')); gone = [k for k in _ITEM if k not in i]
        if gone: err.append('%s: lacks %s' % (w.strip(), ', '.join(gone))); continue
        err += ['%s.%s: three numbers' % (w, k) for k in ('at', 'size') if not _l(3)[1](i[k])] + ['%s.turn: degrees' % w] * (not _num(i['turn']))
        if i.get('tip') is not None and i['tip'] not in TIPS: err.append('%s.tip: %r is not one of %s' % (w, i['tip'], ', '.join(TIPS)))
    return err


def lock(L, ids, on=True):
    """locks or frees whole groups; an id may be a piece, or a group's. Returns the groups"""
    by = {i['id']: i for i in L['items']}; miss = [x for x in ids if x not in by]
    if miss: raise ComposeError(['no item %r%s' % (x, _guess(x, by)) for x in miss])
    def top(i): return top(by[i['on']]) if i['on'] in by else i['group']
    G = {top(by[x]) for x in ids}
    for i in L['items']:
        if top(i) in G: i['lock'] = on
    return sorted(G)


def public(L): return {k: v for k, v in L.items() if not k.startswith('_')}

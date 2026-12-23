"""Ground: patches of outdoor terrain and the kit of edges that joins their levels, as data. Standard library only (ter_render.py draws, ter_cli.py is lp ter).

WHY. What reads as ground in an early-2000s game is level areas with sharp steps between them, one plain picture for each ground, and hard, torn borders where two
grounds meet. So a patch is LEVELS first (cliffs, ramps and slopes join them), then features: paths, streams, ponds and shores, painted areas, mounds, a little rolling. Nothing is
modelled by hand: a line and a width are enough, and one OUTLINE per height gives every cliff piece.

  P = terrain.Patch(terrain.load('glen.ter.json'))     P.mesh  P.water  P.at(x, z)  P.walk()  P.collide()  P.place('shrubs')
  K = terrain.kit(terrain.load('edges.ter.json'))      {name: Piece}, the 30 pieces of the first kit
  validate(d) -> [text]    resolve(d)    schema_md()    measure(P) -> numbers for the ter.* checks

SPACE. Metres, +Y up, right-handed, counter-clockwise from outside. Seen from above, +X is right and +Z is down the page (toward the viewer). Every point of a descriptor is in WORLD
metres; origin_m is the patch's own north-west corner, on the 4 m grid. Two patches with the same features and other origins therefore meet exactly: borders, normals and weights come from
world functions alone. (A ramp or a diagonal that would lie across the border belongs to one of them; keep ramps inside.)

GRID. 4 m tiles, border points every 2 m. A level stands on the grid's corners: a tile with four equal corners is ground, any other is a piece of the edge kit, chosen by its corners:
two low and two high a straight, one high an outer corner, one low an inner corner, an outer and an inner one behind each other a diagonal.

OUTLINE, the contract of the kit: outline(h) lists (d, y) from the low side to the high: 0.5 m level, a skirt, rows of at most 4 m, a bevelled lip, 0.5 m level; 4 m deep at any height.
The two side columns of a piece are exactly this and never move, and their normals lie in its plane. Relief moves inner columns only.

BLEND, the contract between this preview and an engine's shader. Up to 4 layers (materials) lie over each other in the order of "layers". The first has no weight: it is what is under the rest.
  COLOR_0      r, g, b: the weights of layers 2, 3 and 4; a: wetness. A weight is a DISTANCE, not a share: 0.5 on the line where the layer begins, rising by 1 over blend.ramp_m metres
               inward, so that wide triangles carry it straight. 0: none, 1: pure. Linear data, not a colour: no sRGB conversion
  TEXCOORD_0   metres along the surface / 4, already turned by quarters from tile to tile and laid sideways on steep faces: a shader does no projection. Layer i reads its picture at
               TEXCOORD_0 * 4 / tile_m of the layer. With "turns", tile_m must divide 4
  p            the position in world metres (origin_m added)
  noise        N, a grey field that repeats every 16 m (ter_noise.png), even between 0 and 1, read at q = (p.x + 0.924 p.y, p.z + 0.383 p.y) / 16, so that steep faces get it too
               its r, g and b channels are the noise of layers 2, 3 and 4 (the same field, shifted)
  s = width_m / (2 ramp_m)      k = wander_m / ramp_m      m = height_m / ramp_m        (all four in "blend"; written out in the sidecar)
  colour = L1.rgb
  for i in 2, 3, 4:   e = smoothstep(0.5 - s, 0.5 + s,  w_i + k (N_i - 0.5) + m (Li.height - 0.5));     colour = lerp(colour, Li.rgb, e)
  colour *= 1 + drift.amount * (2 D - 1)                             D: ter_drift.png, repeating every 64 m, read at p.xz / 64
  e = smoothstep(0.4, 0.6, a + k (N_2 - 0.5));   colour *= lerp(1, 0.68, e)                                 the wet band over the water line
  smoothstep(a, b, x): t = clamp((x - a) / (b - a), 0, 1); t t (3 - 2 t). Li.height: the layer's height picture (<name>_height.png beside it; an engine may pack it into alpha), 0.5 where it has none. Everything in the
  space of the stored pictures (display values), as the preview does; an engine that blends linear values gets borders a hair lighter, which does not show with borders this hard.
  The shares after this (each e times what later layers leave) sum to 1 by construction. shares() below is the same formula.
"""
import json, math, os, sys

if __name__ == '__main__' or 'lowpoly' not in sys.modules: sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lowpoly import fx  # noqa: E402
from lowpoly.fx import _add, _cross, _dot, _len, _mul, _norm, _sub, rnd  # noqa: E402

UP = (0.0, 1.0, 0.0); T = 4.0; NOISE_M, DRIFT_M, NOISE_PX = 16.0, 64.0, 256; STEEP, WALK = 40.0, 40.0
CH_RELIEF, CH_ROLL, CH_TURN, CH_WIDE, CH_SPOT, CH_NOISE = 901, 902, 903, 904, 905, 906

LAYER = ('str', None, 'a name in "layers"')
TER = {
    'ter_version': ('int', None, '1'), 'name': ('str', None, 'its own name'), 'about': ('str', '', ''),
    'kind': (('patch', 'kit'), 'patch', 'patch: a piece of ground; kit: the 30 edge pieces, each a file'),
    'size_m': ('vec2', [48, 48], 'patch: along x and z, whole tiles of 4 m'), 'origin_m': ('vec2', [0, 0], 'patch: its north-west corner in the world, on the 4 m grid'),
    'base_m': ('num', 0, 'height of the ground that no level covers'), 'seed': ('int', 0, 'relief, quarter turns, rolling'),
    'library': ('dict', None, 'a file of shared materials, as in a species (a path)'), 'materials': ('dict', {}, '{name: material}, as in a species (lp scn schema): pictures that repeat'),
    'palette': ('dict', {}, 'colours for all of them'), 'sets': ('dict', {}, '{name: {"palette", "materials": {name: changes}}}: another biome on the same mesh'),
    'layers': ('strs', None, '1 to 4 materials, the undermost first; later ones lie over earlier ones'),
    'blend': ({'ramp_m': ('num', 3.0, 'over how many metres a weight goes from 0 to 1; over the mesh\'s 2 m'), 'width_m': ('num', 0.15, 'softness of a border'),
               'wander_m': ('num', 1.0, 'how far noise tears a border, end to end'), 'height_m': ('num', 0.3, 'how far the pictures\' own height does')}, {}, 'borders between layers'),
    'drift': ({'amount': ('num', 0.08, 'share of brightness, up and down')}, {}, 'a wide, slow change of brightness'),
    'turns': ('bool', True, 'the picture turned by quarters from tile to tile'),
    'cliff': ({'layer': ('str', None, 'the rock\'s layer (default: the last)'), 'relief_m': ('num', 0.35, 'how far inner columns stand out or back')}, {}, 'the steps between levels'),
    'levels': ('list', [], 'level areas; later ones lie over earlier ones'), 'ramps': ('list', [], 'ways up a cliff'), 'paths': ('list', [], 'painted lines, never sunk'),
    'water': ('list', [], 'streams, ponds and shores'), 'areas': ('list', [], 'areas painted with a layer'), 'mounds': ('list', [], 'low round hills'),
    'stands': ('list', [], 'places for a building or anything else that needs level, free ground: no rolling under it, no scatter in it'),
    'rolling': ({'height_m': ('num', 0.0, 'highest over lowest; 0.1 to 0.3'), 'size_m': ('num', 14.0, 'from one rise to the next')}, {}, 'gentle unevenness, none at cliffs, water and paths'),
    'edges': (('world', 'tile'), 'world', 'world: what the features make of it, for a patch beside one with the same features; tile: borders level and pure, to meet any level kit edge'),
    'chunk_m': ('int', 16, 'export: a mesh for each square of 16 or 32 m; 0: one'), 'wade_m': ('num', 0.35, 'deepest water one can walk through'),
    'scatter': ('dict', {}, '{name: rule}: where scenery may stand'),
    'heights_m': ('nums', [4, 8, 12], 'kit: the cliffs'), 'slope_m': ('num', 2, 'kit: the gentle slope, 8 m deep'),
}
LEVEL = {'id': ('str', None, ''), 'height_m': ('num', None, ''), 'area': ('list', None, '[[x, z], ...]: the grid corners inside it (or on its line) are lifted'), 'closed': ('bool', False, 'not meant to be reached')}
RAMP = {'id': ('str', None, ''), 'at': ('vec2', None, 'a point on the cliff\'s line; the ramp is centred there, to the grid'), 'width_m': ('int', 8, '4, 8, 12 ...: a rock bank on each side, about 1 m of it')}
PATH = {'id': ('str', None, ''), 'layer': LAYER, 'points': ('list', None, '[[x, z], ...]: a smooth line goes through them'), 'width_m': ('num', 3.5, ''), 'uneven': ('num', 0.12, 'share the width changes along it')}
WATER = {'id': ('str', None, ''), 'kind': (('stream', 'pond', 'shore'), 'stream', 'stream: a line; pond: a closed area; shore: a closed area that reaches past the patch'),
         'points': ('list', None, '[[x, z], ...]'), 'bed': ('str', None, 'the layer under it (default: none)'), 'width_m': ('num', 4.5, 'stream: from bank to bank'), 'uneven': ('num', 0.1, 'share the width changes along it'),
         'bed_m': ('num', None, 'bed below the land (default 1.0, 1.2, 0.55)'), 'bank_m': ('num', None, 'width of the bank (default 1.5, 2.2, 2.4)'), 'water_m': ('num', None, 'surface below the land (default 0.55, 0.35, 0.25)'),
         'ford_m': ('num', 0.18, 'stream: depth of water where a path crosses'), 'speed_m_s': ('num', 0.8, 'stream: for the engine'), 'colour': ('str', '#56685f', ''), 'alpha': ('num', 0.62, '')}
DEEP = {'stream': (1.0, 1.5, 0.55), 'pond': (1.2, 2.2, 0.35), 'shore': (0.55, 2.4, 0.25)}
AREA = {'layer': LAYER, 'points': ('list', None, '[[x, z], ...], a closed area'), 'round': ('bool', True, 'a smooth outline')}
MOUND = {'at': ('vec2', None, ''), 'radius_m': ('num', 7, ''), 'height_m': ('num', 1.0, '')}
STAND = {'id': ('str', None, ''), 'at': ('vec2', None, 'its middle, the pivot of what stands there'), 'yaw_deg': ('num', 0, 'as lp scn turns things: 90 brings +Z round to +X'), 'size_m': ('vec2', [6, 6], 'the ground it takes, before the turn'), 'clear_m': ('num', 1.0, 'scatter keeps this far from it'),
         'layer': ('str', None, 'a layer worn into the ground round it'), 'apron_m': ('num', 0.7, 'how far that reaches'), 'species': ('str', None, 'a file: what stands there, for lp ter render --with yes and the export'), 'seed': ('int', 0, ''), 'base': ('str', None, 'which of its bases'), 'set': ('str', None, 'its texture set'), 'hide': ('strs', [], 'its nodes to leave out'), 'state': ('dict', {}, '{node: degrees, metres or "open"}'),
         'takes': ('bool', True, 'false: it stands on ground another stand has levelled (lp ter place) and takes none itself'), 'lift_m': ('num', 0, 'over the ground at its place'), 'q': ('nums', None, 'turned freely instead of yaw_deg, a quaternion x y z w'), 'scale': ('num', 1, ''), 'tint': ('dict', {}, '{slot: "#rrggbb"}')}
RULE = {'on': ('dict', {}, '{layer: least share}: the ground it may stand on, any of these; empty: any'), 'slope_deg': ('num', 25, 'steepest'), 'gap_m': ('num', 2.5, 'at least this far from each other'),
        'path_m': ('num', None, 'at least this far from a path\'s edge'), 'water_m': ('num', None, 'at least this far from the water\'s bank'), 'cliff_m': ('vec2', None, '[nearest, farthest] from a cliff\'s foot or lip'),
        'near_water_m': ('num', None, 'at most this far from it'), 'levels': ('strs', [], 'only on these ("base": no level)'), 'share': ('num', 1, 'of the places found'), 'max': ('int', 400, ''), 'species': ('list', [], '[file or [file, share]]: what lp ter render --with yes puts there')}


class TerError(fx.FxError):
    pass


# ------------------------------------------------------------------ reading and checking
def load(path):
    try: d = fx.load(path)
    except fx.FxError as e: raise TerError([x.replace('effect not found', 'ground not found') for x in e.errors])
    return load_library(d, os.path.dirname(os.path.abspath(path)))


def load_library(d, folder):
    if isinstance(d, dict) and isinstance(d.get('library'), str):
        from lowpoly import scn_materials
        d = scn_materials.load_library(dict(d), folder)
    return d


def _pts(v, n, w, err):
    if not isinstance(v, list) or len(v) < n or any(fx._bad('vec2', p) for p in v): err.append('%s: at least %d points [x, z]' % (w, n)); return False
    if any(math.dist(a, b) < 0.5 for a, b in zip(v, v[1:])): err.append('%s: points under 0.5 m apart' % w); return False
    return True


def species(d):
    """the descriptor as scn_materials wants it"""
    return {'name': d.get('name'), 'materials': d.get('materials') or {}, 'library': d.get('library'), 'textures': {'regions': {}, 'palette': d.get('palette') or {}, 'sets': d.get('sets') or {}}}


def validate(d):
    err = []
    if not isinstance(d, dict): return ['terrain: must be an object']
    fx._check(dict(TER, library=(TER['library'][0], None, '')), d, 'terrain', err)
    if d.get('ter_version') != 1: err.append('terrain.ter_version: 1')
    if not isinstance(d.get('name'), str) or not d.get('name'): err.append('terrain.name: give it a name of its own')
    if err: return err
    try: from lowpoly import scn_materials
    except ImportError: scn_materials = None
    if scn_materials: err += scn_materials.faults(species(d))
    L = d.get('layers') or []; mats = d.get('materials') or {}
    if not 1 <= len(L) <= 4 or len(set(L)) != len(L): err.append('terrain.layers: 1 to 4 different materials, got %d' % len(L))
    for n in L:
        if n not in mats: err.append('terrain.layers: no material %r' % n)
        elif isinstance(mats[n], dict) and mats[n].get('bands'): err.append('terrain.layers: %r has bands; a ground repeats both ways' % n)
    lay = lambda n, w: err.append('%s: %r is not in "layers" (%s)' % (w, n, ', '.join(L))) if n not in L else None
    r = fx._fill(TER, d); b, c = r['blend'], r['cliff']
    if not (b['ramp_m'] >= 2 and b['width_m'] > 0 and min(b['wander_m'], b['height_m']) >= 0): err.append('terrain.blend: ramp_m from 2 up (the mesh carries weights 2 m apart), width_m over 0')
    elif b['wander_m'] + b['height_m'] + b['width_m'] >= b['ramp_m']: err.append('terrain.blend: wander_m + height_m + width_m must stay under ramp_m, else pure ground shows spots')
    if c['layer']: lay(c['layer'], 'terrain.cliff.layer')
    if not 0 <= c['relief_m'] <= 0.6: err.append('terrain.cliff.relief_m: 0 to 0.6')
    if r['kind'] == 'kit':
        H = r['heights_m']
        if not H or any(not 3 <= h <= 24 for h in H) or H != sorted(set(H)): err.append('terrain.heights_m: rising, 3 to 24')
        return err
    for k in ('size_m', 'origin_m'):
        if any(abs(x / T - round(x / T)) > 1e-9 for x in r[k]): err.append('terrain.%s: whole tiles of 4 m' % k)
    if min(r['size_m']) < 4 or max(r['size_m']) > 128: err.append('terrain.size_m: 4 to 128')
    if r['chunk_m'] not in (0, 16, 32): err.append('terrain.chunk_m: 0, 16 or 32')
    seen = set()
    for key, tab, n in (('levels', LEVEL, 3), ('ramps', RAMP, 0), ('paths', PATH, 2), ('water', WATER, 2), ('areas', AREA, 3), ('mounds', MOUND, 0), ('stands', STAND, 0)):
        for i, x in enumerate(r[key]):
            w = 'terrain.%s[%d]' % (key, i); m = len(err); fx._check(tab, x, w, err)
            if len(err) > m: continue
            for k, (_, dflt, _) in tab.items():
                if dflt is None and x.get(k) is None and k in ('id', 'height_m', 'area', 'at', 'points', 'layer') and not (key == 'stands' and k == 'layer'): err.append('%s: needs %r' % (w, k))
            if len(err) > m: continue
            if 'id' in tab:
                if x['id'] in seen: err.append('%s: the id %r is taken' % (w, x['id']))
                seen.add(x['id'])
            if n: _pts(x['area' if key == 'levels' else 'points'], 3 if x.get('kind') in ('pond', 'shore') else n, w, err)
            for k in ('layer', 'bed'):
                if x.get(k): lay(x[k], '%s.%s' % (w, k))
            if key == 'ramps' and (x.get('width_m', 8) < 4 or x.get('width_m', 8) % 4): err.append('%s.width_m: 4, 8, 12 ...' % w)
            if key == 'paths' and not 1 <= x.get('width_m', 3.5) <= 12: err.append('%s.width_m: 1 to 12' % w)
            if key == 'mounds' and (x.get('radius_m', 7) < 2 or abs(x.get('height_m', 1)) > 0.36 * x.get('radius_m', 7)): err.append('%s: radius_m from 2 up, and at most 0.36 of it high (30 degrees)' % w)
            if key == 'stands' and x.get('q') is not None and (len(x['q']) != 4 or not any(x['q'])): err.append('%s.q: four numbers, not all 0' % w)
            if key == 'stands' and x.get('scale', 1) <= 0: err.append('%s.scale: over 0' % w)
            if key == 'stands' and not 0.2 <= min(x.get('size_m', [6, 6])): err.append('%s.size_m: over 0.2' % w)
            if key == 'water':
                q = fx._fill(WATER, x); bed, bank, top = _deep(q)
                if not 0 < top < bed: err.append('%s: water_m between 0 and bed_m' % w)
                if q['kind'] == 'stream' and q['width_m'] < 2 * bank + 0.5: err.append('%s: width_m %.1f leaves no bed between two banks of %.1f m' % (w, q['width_m'], bank))
                if not fx._iscol(q['colour']): err.append('%s.colour: "#rrggbb"' % w)
                if not 0 <= q['alpha'] <= 1: err.append('%s.alpha: 0 to 1' % w)
    for n, x in r['scatter'].items():
        w = 'terrain.scatter.%s' % n; m = len(err); fx._check(RULE, x, w, err)
        if len(err) == m:
            for k in x.get('on') or {}: lay(k, w + '.on')
            for k in x.get('levels') or []:
                if k != 'base' and k not in [l.get('id') for l in r['levels']]: err.append('%s.levels: no level %r' % (w, k))
            q = fx._fill(RULE, x)
            if not .05 <= q['gap_m'] <= 200: err.append('%s.gap_m: 0.05 to 200' % w)
            if q['max'] < 0: err.append('%s.max: 0 or more' % w)
            if not 0 <= q['share'] <= 1: err.append('%s.share: 0 to 1' % w)
            for k in q['species']:
                if not (isinstance(k, str) or isinstance(k, (list, tuple)) and len(k) == 2 and isinstance(k[0], str) and fx._isnum(k[1]) and k[1] >= 0): err.append('%s.species: a file, or [file, weight], not %r' % (w, k))
    if r['rolling'].get('size_m', 14) < 1: err.append('terrain.rolling.size_m: 1 or more')
    if not err:
        try: err += World(r).faults
        except TerError as e: err += e.errors
    return err


def _deep(w): return [w[k] if w[k] is not None else v for k, v in zip(('bed_m', 'bank_m', 'water_m'), DEEP[w['kind']])]


def resolve(d, check=True):
    if check:
        e = validate(d)
        if e: raise TerError(e)
    r = fx._fill(TER, d); r['library'] = d.get('library')
    for k, t in (('levels', LEVEL), ('ramps', RAMP), ('paths', PATH), ('water', WATER), ('areas', AREA), ('mounds', MOUND), ('stands', STAND)): r[k] = [fx._fill(t, x) for x in r[k]]
    r['scatter'] = {n: fx._fill(RULE, x) for n, x in r['scatter'].items()}; r['cliff']['layer'] = r['cliff']['layer'] or r['layers'][-1]
    for w in r['water']: w['bed_m'], w['bank_m'], w['water_m'] = _deep(w)
    return r


def schema_md():
    from lowpoly import scn_materials
    out = []
    def row(k, t, d, why): out.append('| %s | %s | %s | %s |' % (k, t if isinstance(t, str) else 'object' if isinstance(t, dict) else ' / '.join(t), '' if d is None else json.dumps(d), why))
    for title, tab in (('Terrain', TER), ('Level', LEVEL), ('Ramp', RAMP), ('Path', PATH), ('Water', WATER), ('Area', AREA), ('Mound', MOUND), ('Stand', STAND), ('Scatter rule', RULE), ('Material', scn_materials.MATERIAL)):
        out += ['## ' + title, '', '| Key | Type | Default | Meaning |', '|---|---|---|---|']
        for k, (t, d, why) in tab.items():
            row(k, t, d, why)
            if isinstance(t, dict):
                for k2, x in t.items(): row('&nbsp;&nbsp;%s.%s' % (k, k2), *x)
        out.append('')
    return '\n'.join(out)


# ------------------------------------------------------------------ small maths
def _step(a, b, x): t = max(0.0, min(1.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)


def field(seed, ch, x, z):
    """value noise, 0 to 1, one lattice step a unit"""
    i, j = math.floor(x), math.floor(z); a, b = x - i, z - j; a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b); g = lambda u, v: rnd(seed, ch, (u * 92821 + v * 68917) & 0xffffff, 0)
    return (g(i, j) * (1 - a) + g(i + 1, j) * a) * (1 - b) + (g(i, j + 1) * (1 - a) + g(i + 1, j + 1) * a) * b


def curve(P, step, closed=False):
    """a smooth line through the points, sampled about every step metres"""
    n = len(P); out = []; at = (lambda i: P[i % n]) if closed else (lambda i: P[max(0, min(n - 1, i))])
    for i in range(n if closed else n - 1):
        a, b, c, d = at(i - 1), at(i), at(i + 1), at(i + 2)
        if not closed and i == 0: a = (2 * b[0] - c[0], 2 * b[1] - c[1])
        if not closed and i == n - 2: d = (2 * c[0] - b[0], 2 * c[1] - b[1])
        k = max(1, int(math.dist(b, c) / step + 0.5))
        for j in range(k):
            t = j / float(k); out.append(tuple(0.5 * (2 * b[x] + (c[x] - a[x]) * t + (2 * a[x] - 5 * b[x] + 4 * c[x] - d[x]) * t * t + (3 * b[x] - a[x] - 3 * c[x] + d[x]) * t ** 3) for x in (0, 1)))
    return out if closed else out + [tuple(map(float, P[-1]))]


def inside(P, x, z):
    c = False
    for (x0, z0), (x1, z1) in zip(P, P[1:] + P[:1]):
        if (z0 > z) != (z1 > z) and x < x0 + (x1 - x0) * (z - z0) / (z1 - z0): c = not c
    return c


class Way:
    """a sampled line that knows how far a point is from it. closed: distances are negative inside"""
    def __init__(self, P, closed=False):
        self.P, self.closed = P, closed; self.Q = list(zip(P, P[1:] + P[:1])) if closed else list(zip(P, P[1:])); self.S = [0.0]; self._near = {}
        for a, b in self.Q: self.S.append(self.S[-1] + math.dist(a, b))

    def near(self, x, z, reach=8.0):
        """(distance, metres along it), or (reach, 0) when farther"""
        key = (int(x // T), int(z // T), reach); I = self._near.get(key)
        if I is None:
            m = ((key[0] + .5) * T, (key[1] + .5) * T); r = reach + 0.71 * T
            I = self._near[key] = [i for i, (a, b) in enumerate(self.Q) if min(a[0], b[0]) - r < m[0] < max(a[0], b[0]) + r and min(a[1], b[1]) - r < m[1] < max(a[1], b[1]) + r]
        best = (reach, 0.0)
        for i in I:
            (ax, az), (bx, bz) = self.Q[i]; dx, dz = bx - ax, bz - az; l2 = dx * dx + dz * dz; t = max(0.0, min(1.0, ((x - ax) * dx + (z - az) * dz) / l2)) if l2 else 0.0; d = math.hypot(ax + dx * t - x, az + dz * t - z)
            if d < best[0]: best = (d, self.S[i] + t * math.sqrt(l2))
        if self.closed and inside(self.P, x, z): return -best[0], best[1]
        return best

    def beside(self, off):
        """the line moved to its right by off(metres along) (to the outside of a closed one)"""
        n = len(self.P); out = []
        for i, p in enumerate(self.P):
            a, b = (self.P[(i - 1) % n], self.P[(i + 1) % n]) if self.closed else (self.P[max(0, i - 1)], self.P[min(n - 1, i + 1)]); l = math.dist(a, b) or 1.0; o = off(self.S[i]); out.append((p[0] - (b[1] - a[1]) / l * o, p[1] + (b[0] - a[0]) / l * o))
        return out


# ------------------------------------------------------------------ the outline
def outline(h):
    """[(key, d, y, rock)]: d metres in from the low side, y up, rock the weight of the rock's layer; key orders the rows, the same row of two heights has the same key"""
    if h < 3: return [(0, 0.0, 0.0, 0.0), (1, 0.5, 0.0, 0.3), (2, 1.3, 0.28 * h, 0.72), (50, 2.7, 0.8 * h, 0.66), (51, 3.5, h, 0.28), (52, 4.0, h, 0.0)]
    ds, ys, dl, yl = 1.22, max(0.55, min(1.05, 0.15 * h)), 3.1, h - 0.46; n = max(2, int(math.ceil((yl - ys) / 4.0 - 1e-9)) + (h < 6)); O = [(0, 0.0, 0.0, 0.0), (1, 0.5, 0.0, 0.42), (2, ds, ys, 0.82)]
    for i in range(1, n): t = i / float(n); O.append((2 + 40 * t, round(ds + (dl - ds) * t ** 0.7, 3), round(ys + (yl - ys) * t, 3), 1.0))
    return O + [(50, dl, yl, 0.68), (51, 3.5, h, 0.32), (52, 4.0, h, 0.0)]


def slope_line(h):
    """a gentle slope over 8 m, ground all the way"""
    return [(0, 0.0, 0.0, 0.0), (1, 1.0, 0.03 * h, 0.0), (2, 3.0, h / 3.0, 0.0), (3, 5.0, h * 2 / 3.0, 0.0), (4, 7.0, 0.97 * h, 0.0), (5, 8.0, h, 0.0)]


def ramp_line(h):
    """a path's ramp: 2 m of plan for each metre up, foot and head eased"""
    L = 2.0 * h; n = max(2, int((L - 2) / 1.6)); g = h / (L - 1.0); return [(0.0, 0.0, 0.0, 0.0)] + [(1 + (L - 2) * i / n, 1 + (L - 2) * i / n, g * (0.5 + (L - 2) * i / n), 0.0) for i in range(n + 1)] + [(L, L, h, 0.0)]


def _arc(O):
    s = [0.0]
    for a, b in zip(O, O[1:]): s.append(s[-1] + math.hypot(b[1] - a[1], b[2] - a[2]))
    return s


def _normals(O):
    """(toward the low side, up) for every point of an outline; level at both ends"""
    N = [_norm((b[2] - a[2], b[1] - a[1], 0.0)) for a, b in zip(O, O[1:])]; return [(0.0, 1.0)] + [_norm(_add(a, b))[:2] for a, b in zip(N, N[1:])] + [(0.0, 1.0)]


EDGES = {'level': lambda h: [(0, 0.0, 0.0, 0.0), (1, 2.0, 0.0, 0.0), (2, 4.0, 0.0, 0.0)], 'cliff': outline, 'slope': slope_line, 'ramp': ramp_line}


# ------------------------------------------------------------------ pieces
X_, Z_ = (1.0, 0.0), (0.0, 1.0)


class Piece:
    """a piece of the kit in its own space: the pivot on the tile's corner at the low level, x along the wall from 0, the high side toward -Z, the face toward +Z.
    V: [(point, metres up the face, rock weight, metres along the wall or None)]   F: [(a, b, c, axis, ground)]: axis (x, z), the way a picture runs along a steep face, used where
    the corners don't say it themselves; ground: may be walked on
    edges: [(name, height, first corner, last corner)]: the outline each side follows"""
    def __init__(self, name, size, height=0.0): self.name, self.size, self.height, self.V, self.F, self.edges, self.N, self._fix, self._at = name, size, height, [], [], [], [], {}, {}

    def v(self, p, s=0.0, w=0.0, n=None, u=None):
        k = tuple(round(x, 5) + 0.0 for x in p)
        if n: self._fix[k] = n
        j = (k, round(s, 4), None if u is None else round(u, 4))
        if j not in self._at: self._at[j] = len(self.V); self.V.append((k, s, w, u))
        return self._at[j]

    def tri(self, a, b, c, ax=X_, ground=False):
        A, B, C = (self.V[i][0] for i in (a, b, c))
        if len({A, B, C}) == 3 and _len(_cross(_sub(B, A), _sub(C, A))) > 1e-7: self.F.append((a, b, c, ax, ground or A[1] == B[1] == C[1]))

    def zip(self, A, B, ax=X_, ground=False):
        """the strip between two columns [(key, corner)], foot to lip, A to the left of B: a quad where both have the row, a triangle where one has not"""
        i = j = 0
        while i < len(A) - 1 or j < len(B) - 1:
            up = i < len(A) - 1 and (j == len(B) - 1 or A[i + 1][0] <= B[j + 1][0] + 1e-6); right = j < len(B) - 1 and (i == len(A) - 1 or B[j + 1][0] <= A[i + 1][0] + 1e-6); a, b = A[i][1], B[j][1]
            if up and right:
                c, d = B[j + 1][1], A[i + 1][1]; P = self.V
                if math.dist(P[a][0], P[c][0]) <= math.dist(P[b][0], P[d][0]) + 1e-6: self.tri(a, b, c, ax, ground); self.tri(a, c, d, ax, ground)
                else: self.tri(a, b, d, ax, ground); self.tri(b, c, d, ax, ground)
                i += 1; j += 1
            elif up: self.tri(a, b, A[i + 1][1], ax, ground); i += 1
            else: self.tri(a, b, B[j + 1][1], ax, ground); j += 1

    def finish(self):
        G = {}
        for a, b, c, _, _ in self.F:
            A, B, C = (self.V[i][0] for i in (a, b, c)); n = _cross(_sub(B, A), _sub(C, A))
            for p in (A, B, C): G[p] = _add(G.get(p, (0.0, 0.0, 0.0)), n)
        self.N = [self._fix.get(v[0]) or _norm(G.get(v[0], UP), UP) for v in self.V]; return self

    @property
    def triangles(self): return len(self.F)


class _Relief:
    """how far a row of an inner column stands out: with the neighbours above and below, never at the rims"""
    def __init__(self, seed, amount): self.seed, self.a = seed, amount

    def __call__(self, col, key):
        if key in (0, 52): return 0.0
        k = {1: 0.5, 2: 0.8, 50: 0.75, 51: 0.6}.get(key, 1.0); return self.a * k * ((1.0 if (col + self.seed) % 2 else -0.8) * (0.45 + 0.35 * rnd(self.seed, CH_RELIEF, col, 0)) + 0.55 * (2 * rnd(self.seed, CH_RELIEF, col, 1 + int(key)) - 1))


def _runs(cols, order, sign):
    order = list(order); U = {order[0]: [0.0] * len(cols[0])}
    for a, b in zip(order, order[1:]): U[b] = [u + sign * math.dist(p[1], q[1]) for u, p, q in zip(U[a], cols[a], cols[b])]
    return U


def _cliff(p, h, spots, R, line=outline, ground=False, tight=None, turn=None):
    """columns swept: spots = [(position for (d, y) -> point, way out -> (x, z), first corner, last corner, side?)]. tight(d): the radius there, for a corner; turn: the column where its halves meet"""
    O = line(h); S = _arc(O); N = _normals(O); cols = []; relief = R if line is outline else (lambda c, k: 0.0)
    for c, (at, out, a, z, side) in enumerate(spots):
        col = []
        for (key, d, y, w), s, (no, nu) in zip(O, S, N):
            r = 0.0 if side else relief(c, key) * (min(1.0, 0.15 + 0.25 * tight(d)) if tight else 1.0); q = a if key == O[0][0] and a else z if key == O[-1][0] and z else at(d - r, y); rim = key in (O[0][0], O[-1][0])
            col.append((key, q, s, w, UP if rim else _norm((out[0] * no, nu, out[1] * no)) if side else None))
        cols.append(col)
    if not tight:
        I = [[(k, p.v(q, s, w, n)) for k, q, s, w, n in col] for col in cols]
        for A, B in zip(I, I[1:]): p.zip(A, B, X_, ground)
        return
    half = turn if turn is not None else len(cols) // 2;      # round a corner: metres are counted along each row from the nearer side, so the picture meets the next piece; the two halves meet at the ridge
    for rng, sg in ((range(0, half + 1), 1.0), (range(len(cols) - 1, half - 1, -1), -1.0)):
        U = _runs(cols, rng, sg); I = {c: [(k, p.v(q, s, w, n, U[c][j])) for j, (k, q, s, w, n) in enumerate(cols[c])] for c in rng}; c = sorted(rng)
        for a, b in zip(c, c[1:]): p.zip(I[a], I[b], X_, ground)


def straight(h, R, line=outline, name='', deep=4.0):
    p = Piece(name, (4, deep), h); rock = line is outline
    def side(x, rim): return lambda d, y: (x, y, -d), (0.0, 1.0), (rim, 0.0, 0.0), (rim, h, -deep), x in (0.0, 4.0)
    j = 0.35 * R(90, 30) if rock and R.a else 0.0; _cliff(p, h, [side(*x) for x in (((0.0, 0.0), (1.15 + j, 0.0), (2.0 + 2 * j, 2.0), (3.0 + j, 4.0), (4.0, 4.0)) if rock else ((0.0, 0.0), (2.0, 2.0), (4.0, 4.0)))], R, line, not rock)
    k = 'cliff' if line is outline else 'slope'; p.edges = [(k, h, (0, 0, 0), (0, h, -deep)), (k, h, (4, 0, 0), (4, h, -deep))]; _level(p, [((0, 0), (4, 0), 0), ((0, -deep), (4, -deep), h)]); return p.finish()


def _level(p, sides):
    for (x0, z0), (x1, z1), y in sides:
        n = int(round(math.hypot(x1 - x0, z1 - z0) / 4.0))
        for i in range(n): f = lambda t: (x0 + (x1 - x0) * t, y, z0 + (z1 - z0) * t); p.edges.append(('level', 0, f(i / float(n)), f((i + 1) / float(n))))


def corner(h, R, inner, line=outline, name='', deep=4.0):
    p = Piece(name, (deep, deep), h); n = int(deep / 2); rim = [(2.0 * i, 0.0) for i in range(n)] + [(deep, -2.0 * i) for i in range(n + 1)]; spots = []                          # rim points across from the turning point, from the left side round
    for x, z in rim:
        if inner: q = (x, -deep - z); q = (q[0], q[1]); a = math.atan2(q[0], -q[1]); e = (math.sin(a), -math.cos(a)); at = lambda d, y, e=e: (d * e[0], y, d * e[1]); spots.append((at, (-e[0], -e[1]), (0.0, 0.0, 0.0), (q[0], h, q[1]), x == 0 or z == -deep))
        else: a = math.atan2(x, deep + z); e = (math.sin(a), math.cos(a)); at = lambda d, y, e=e: ((deep - d) * e[0], y, -deep + (deep - d) * e[1]); spots.append((at, e, (x, 0.0, z), (0.0, h, -deep), x == 0 or z == -deep))
    _cliff(p, h, spots, R, line, line is not outline, (lambda d: d) if inner else (lambda d: deep - d), n); k = 'cliff' if line is outline else 'slope'
    if inner: p.edges = [(k, h, (0, 0, 0), (0, h, -deep)), (k, h, (0, 0, 0), (deep, h, 0))]; _level(p, [((0, -deep), (deep, -deep), h), ((deep, -deep), (deep, 0), h)])
    else: p.edges = [(k, h, (0, 0, 0), (0, h, -deep)), (k, h, (deep, 0, -deep), (0, h, -deep))]; _level(p, [((0, 0), (deep, 0), 0), ((deep, 0), (deep, -deep), 0)])
    return p.finish()


def diagonal(h, R, right, name=''):
    """4 m wide, 8 m deep: the wall goes one tile back from its left side to its right (or the other way)"""
    p = Piece(name, (4, 8), h); O = outline(h); S = _arc([(k, d * 0.7071, y, w) for k, d, y, w in O]); N = _normals(O); cols = []; ax = (0.7071, 0.7071 if right else -0.7071)
    for c, (x, f) in enumerate(((0.0, 0.0), (1.05, 0.0), (2.0, 2.0), (2.95, 4.0), (4.0, 4.0))):
        back = 4.0 - x if right else x; rb = 4.0 - f if right else f; inner = 0 < c < 4; col = [(-rb + 2.0 * i, p.v((f, 0.0, -2.0 * i), 0.0, 0.0, UP)) for i in range(int(rb / 2))]
        for (key, d, y, w), s, (no, nu) in zip(O, S, N): r = R(c, key) if inner else 0.0; q = (f, y, -rb - d) if key in (0, 52) else (x, y, -back - d + r); col.append((key, p.v(q, s, w, UP if key in (0, 52) else None if inner else (0.0, nu, no))))
        col += [(52.0 + 2 * i, p.v((f, h, -rb - 4 - 2.0 * i), S[-1] + 2 * i, 0.0, UP)) for i in range(1, int((4 - rb) / 2) + 1)]; cols.append(col)
    for A, B in zip(cols, cols[1:]): p.zip(A, B, ax)
    l, r = (4, 0) if right else (0, 4); p.edges = [('cliff', h, (x, 0, -b), (x, h, -b - 4)) for x, b in ((l, 0), (r, 4))]; _level(p, [((r, 0), (r, -4), 0), ((l, -4), (l, -8), h), ((0, 0), (4, 0), 0), ((0, -8), (4, -8), h)]); return p.finish()


def change(h0, h1, R, right, name=''):
    """8 m wide: the lip climbs from h0 to h1 along a ramp's line, higher on the right (or the left); its back edge meets the open side of a ramp"""
    prof = [(d, h0 + y * (h1 - h0) / 4.0) for _, d, y, _ in ramp_line(4.0)]; p = Piece(name, (8, 4), h1); cols = []; slope = [(0.0, 1.0)] + [None] * (len(prof) - 2) + [(0.0, 1.0)]; n = len(prof)
    for i in range(1, n - 1): g = [(prof[j + 1][1] - prof[j][1]) / (prof[j + 1][0] - prof[j][0]) for j in (i - 1, i)]; a = _norm(_add(_norm((-g[0], 1.0, 0.0)), _norm((-g[1], 1.0, 0.0)))); slope[i] = (a[0], a[1])
    for c, ((x, h), (nx, ny)) in enumerate(zip(prof, slope)):
        O = outline(h); S = _arc(O); N = _normals(O); side = c in (0, n - 1); col = []; X = x if right else 8 - x; f = 2.0 * int(x / 2 + 0.5); f = f if right else 8 - f
        for (key, d, y, w), s, (no, nu) in zip(O, S, N):
            r = 0.0 if side else R(c, key); q = (f, 0.0, 0.0) if key == 0 else (X, y, -d + r); col.append((key, p.v(q, s, w, UP if key == 0 else (nx if right else -nx, ny, 0.0) if key == 52 else (0.0, nu, no) if side else None)))
        cols.append(col)
    for A, B in zip(cols, cols[1:]): p.zip(*((A, B) if right else (B, A)))
    l, r = (0, 8) if right else (8, 0); p.edges = [('cliff', h0, (l, 0, 0), (l, h0, -4)), ('cliff', h1, (r, 0, 0), (r, h1, -4)), ('ramp', h1 - h0, (l, h0, -4), (r, h1, -4))]; _level(p, [((0, 0), (8, 0), 0)]); return p.finish()


def ramp(h, R, left, right, name='', wide=4):
    """a way up through the wall, cut into the high ground: 2 h deep. left, right: a rock bank on that side, else open for the next ramp"""
    p = Piece(name, (wide, 2 * h), h); L = 2.0 * h; prof = ramp_line(h); X = [2.0 * i for i in range(int(wide / 2) + 1)]; O = outline(h) + [(52 + d, d, h, 0.0) for d in [6.0 + 2 * i for i in range(int((L - 4) / 2))]]
    def on(d): i = next(j for j in range(len(prof) - 1) if d <= prof[j + 1][1] + 1e-9); a, b = prof[i], prof[i + 1]; return a[2] + (b[2] - a[2]) * (d - a[1]) / (b[1] - a[1])
    N = [UP] + [None] * (len(prof) - 2) + [UP]
    for i in range(1, len(prof) - 1): g = [(prof[j + 1][2] - prof[j][2]) / (prof[j + 1][1] - prof[j][1]) for j in (i - 1, i)]; N[i] = _norm(_add(_norm((0.0, 1.0, g[0])), _norm((0.0, 1.0, g[1]))))
    flat = {x: [(d, p.v((x, y, -d), 0.0, 0.0, n)) for (_, d, y, _), n in zip(prof, N)] for x in X if not (x == 0 and left or x == wide and right)}
    def bank(x0, sg):
        A, B, F, C = [], [], [], []; S = _arc(O); M = _normals(outline(h))
        for i, (key, d, y, w) in enumerate(O):
            end = d in (0.0, L); g = on(d); up = max(0.0, y - g); lip = 0.42 + 0.12 * (2 * rnd(R.seed, CH_RELIEF, 40 + i, int(x0)) - 1); foot = min(1.55, lip + 0.12 + 0.30 * up + 0.2 * R(7 + int(x0), 60 + i))
            A.append((d, p.v((x0, y, -d), S[i], w if key < 52 else 0.0, (0.0, M[i][1], M[i][0]) if 0 < key < 52 else UP)))
            q = (x0, y, -d); top = (x0 + sg * lip, max(y, g), -d); r = max(w, 0.36); B.append((d, A[-1][1] if end else p.v(top, S[i], r))); F.append((d, p.v(q, 1.1 * y, 0.0, UP) if end else p.v(top, 1.1 * max(y, g), r)))
            C.append((d, p.v(q, 1.1 * y, 0.0, UP) if end else p.v((x0 + sg * foot, g, -d), 1.1 * g, 0.74 if up > 0.3 else 0.5)))
        return A, B, F, C
    order = [flat[x] for x in X if x in flat]
    if left: A, B, F, C = bank(0.0, 1.0); p.zip(A, B); p.zip(F, C, Z_); p.zip(C, order[0], X_, True)
    for A, B in zip(order, order[1:]): p.zip(A, B, X_, True)
    if right: A, B, F, C = bank(float(wide), -1.0); p.zip(order[-1], C, X_, True); p.zip(C, F, Z_); p.zip(B, A)
    _level(p, [((0, 0), (wide, 0), 0), ((0, -L), (wide, -L), h)])
    for x, b in ((0, left), (wide, right)):
        if b: p.edges.append(('cliff', h, (x, 0, 0), (x, h, -4))); _level(p, [((x, -4), (x, -L), h)] if L > 4 else [])
        else: p.edges.append(('ramp', h, (x, 0, 0), (x, h, -L)))
    return p.finish()


def end_cap(h, R, name=''):
    """closes a wall two straights thick (back to back, its crest at z -4): the crest falls by a third toward the end"""
    p = Piece(name, (4, 8), h); rim = [(0.0, 0.0), (2.0, 0.0)] + [(4.0, -2.0 * i) for i in range(5)] + [(2.0, -8.0), (0.0, -8.0)]; spots = []
    for x, z in rim:
        a = math.atan2(x, 4 + z); e = (math.sin(a), math.cos(a)); low = 1 - 0.34 * math.sin(a) ** 2; far = 1 + 0.12 * math.sin(a); at = lambda d, y, e=e, low=low, far=far: ((4 - d) * e[0] * far, y * low, -4 + (4 - d) * e[1]); spots.append((at, e, (x, 0.0, z), (0.0, h, -4.0), x == 0))
    _cliff(p, h, spots, R, tight=lambda d: 4 - d); p.edges = [('cliff', h, (0, 0, 0), (0, h, -4)), ('cliff', h, (0, 0, -8), (0, h, -4))]; _level(p, [((0, 0), (4, 0), 0), ((4, 0), (4, -8), 0), ((0, -8), (4, -8), 0)]); return p.finish()


def stack(h, R, name=''):
    """a rock that stands alone on one tile, finished all round"""
    p = Piece(name, (4, 4), h); rim = [(2, 0), (4, 0), (4, -2), (4, -4), (2, -4), (0, -4), (0, -2), (0, 0)]; O = [(0, 0, 0, 0.0), (1, 1.62, 0.0, 0.42), (2, 1.34, 0.16 * h, 0.85), (22, 1.08, 0.5 * h, 1.0), (40, 1.0, 0.78 * h, 1.0), (50, 0.86, h - 0.42, 0.8), (51, 0.5, h - 0.05, 0.45)]; cols = []
    for u, (x, z) in enumerate(rim + rim[:1]):                      # two pictures round it, so it closes without a seam
        c = u % 8; a = math.atan2(x - 2, z + 2); s = 0.0; col = [(0, p.v((x, 0.0, z), 0.0, 0.0, UP))]; last = None
        for key, r, y, w in O[1:]: r *= 1 + 0.55 * R(c, key); q = (2 + r * math.sin(a) + 0.12 * y / h, y, -2 + r * math.cos(a) * 0.9); s += math.dist(last, q) if last else 0.0; last = q; col.append((key, p.v(q, s, w, None, float(u))))
        col.append((52, p.v((2.12, h, -2.0), s + 0.5, 0.3, None, u + 0.5))); cols.append(col)
    for A, B in zip(cols, cols[1:]): p.zip(A, B)
    _level(p, [((0, 0), (4, 0), 0), ((4, 0), (4, -4), 0), ((0, -4), (4, -4), 0), ((0, 0), (0, -4), 0)]); return p.finish()


def level(wide, deep, name=''):
    p = Piece(name, (wide, deep)); g = lambda x, z: p.v((x, 0.0, -z), 0.0, 0.0, UP)
    for x in range(0, wide, 4):
        for z in range(0, deep, 4):
            c = g(x + 2, z + 2); r = [g(x + a, z + b) for a, b in ((0, 0), (2, 0), (4, 0), (4, 2), (4, 4), (2, 4), (0, 4), (0, 2))]
            for a, b in zip(r, r[1:] + r[:1]): p.tri(a, b, c, X_, True)
    _level(p, [((0, 0), (wide, 0), 0), ((wide, 0), (wide, -deep), 0), ((0, -deep), (wide, -deep), 0), ((0, 0), (0, -deep), 0)]); return p.finish()


def kit(d):
    """{name: Piece}. With three heights, the 30 pieces of the first kit"""
    r = d if 'heights_m' in d and isinstance(d.get('cliff'), dict) and 'relief_m' in d['cliff'] else resolve(d); K = {}; n = 0
    def add(name, make, *a, **k):
        K[name] = make(*a, name=name, **k)
    def R(): nonlocal n; n += 1; return _Relief(fx.hash32(r['seed'], CH_RELIEF, n, 9), r['cliff']['relief_m'])
    for a, b in ((4, 4), (4, 8), (8, 8)): add('level_%dx%d' % (a, b), level, a, b)
    H = r['heights_m']; h0 = H[0]
    for s, x in (('left', (1, 0)), ('right', (0, 1)), ('both', (1, 1))): add('ramp_%02d_%s' % (h0, s), ramp, h0, R(), *x)
    for h in H:
        add('cliff_%02d_straight' % h, straight, h, R())
        for s, x in (('outer', False), ('inner', True)): add('cliff_%02d_%s' % (h, s), corner, h, R(), x)
        for s, x in (('left', False), ('right', True)): add('cliff_%02d_diagonal_%s' % (h, s), diagonal, h, R(), x)
    for a, b in zip(H, H[1:]):
        if b - a == 4:
            for s, x in (('left', False), ('right', True)): add('change_%02d_%02d_%s' % (a, b, s), change, a, b, R(), x)
    s = r['slope_m']; add('slope_%02d_straight' % s, straight, s, R(), slope_line, deep=8.0); add('slope_%02d_outer' % s, corner, s, R(), False, slope_line, deep=8.0); add('slope_%02d_inner' % s, corner, s, R(), True, slope_line, deep=8.0)
    add('end_cap_%02d' % h0, end_cap, h0, R()); add('stack_%02d' % h0, stack, h0, R()); return K


# ------------------------------------------------------------------ a mesh of ground
class Mesh:
    """P N UV C (r g b a) per corner, T triangles; per triangle: tag ('ground', 'cliff', 'ramp'), walk, tile (the 4 m tile it belongs to), level (metres)"""
    def __init__(self): self.P, self.N, self.UV, self.C, self.T, self.tag, self.walk, self.tile, self.level, self._at = [], [], [], [], [], [], [], [], [], {}

    def v(self, p, n, uv, c):
        k = (tuple(round(x, 5) for x in p), tuple(round(x, 4) for x in n), tuple(round(x, 5) for x in uv), tuple(round(x, 4) for x in c))
        if k not in self._at: self._at[k] = len(self.P); self.P.append(tuple(x + 0.0 for x in k[0])); self.N.append(tuple(n)); self.UV.append(tuple(uv)); self.C.append(tuple(c))
        return self._at[k]

    def tri(self, a, b, c, tag, walk, tile, lev):
        if len({a, b, c}) == 3: self.T.append((a, b, c)); self.tag.append(tag); self.walk.append(walk); self.tile.append(tile); self.level.append(lev)

    def part(self, keep):
        """the triangles keep(index) says yes to, as a plain mesh"""
        use, T_ = {}, []
        for i, t in enumerate(self.T):
            if keep(i): T_.append(tuple(use.setdefault(a, len(use)) for a in t))
        I = sorted(use, key=use.get); return {'P': [self.P[i] for i in I], 'N': [self.N[i] for i in I], 'UV': [self.UV[i] for i in I], 'C': [self.C[i] for i in I], 'T': T_}


def _turned(x, z, q): return ((x, z), (z, -x), (-x, -z), (-z, x))[q]                                   # about the world's grid, by whole pictures
def _spin(p, q): return ((p[0], p[1], p[2]), (p[2], p[1], -p[0]), (-p[0], p[1], -p[2]), (-p[2], p[1], p[0]))[q]


def lay(m, p, at, q, y, weigh, tag, tile, turn=0, rock=2):
    """a kit piece into a mesh: its footprint's corner of least x and z at `at`, turned q quarters, its low level at y. weigh(x, z) -> [3 weights, wet] of everything but the rock"""
    W, D = p.size; far = [_spin(c, q) for c in ((0, 0, 0), (W, 0, -D))]; off = (at[0] - min(far[0][0], far[1][0]), y, at[1] - min(far[0][2], far[1][2])); P = [_add(_spin(v[0], q), off) for v in p.V]; N = [_spin(n, q) for n in p.N]
    for a, b, c, ax, ground in p.F:
        A, B, C = (p.V[i][0] for i in (a, b, c)); n = _norm(_cross(_sub(B, A), _sub(C, A))); top = n[1] >= (0.76 if ground else 0.92); I = []; M = _spin(n, q)
        for i in (a, b, c):
            w = list(weigh(P[i][0], P[i][2]))
            if rock is not None: w[rock] = max(w[rock], p.V[i][2])
            if top: g = _turned(P[i][0], P[i][2], turn); uv = (g[0] / T, g[1] / T)
            else: l = p.V[i]; g = _spin((ax[0], 0.0, ax[1]), q); sg = 1.0 if g[0] * M[2] - g[2] * M[0] >= 0 else -1.0; uv = ((sg * (g[0] * P[i][0] + g[2] * P[i][2]) if l[3] is None else l[3]) / T, -l[1] / T)
            I.append(m.v(P[i], N[i], uv, w))
        m.tri(*I, tag, bool(ground and top), tile, P[a][1] if P[a][1] == P[b][1] == P[c][1] else y)


# ------------------------------------------------------------------ triangles over one tile
def _cross2(a, b, c): return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def _circle(a, b, c, p):
    ax, ay, bx, by, cx, cy = a[0] - p[0], a[1] - p[1], b[0] - p[0], b[1] - p[1], c[0] - p[0], c[1] - p[1]
    return (ax * ax + ay * ay) * (bx * cy - cx * by) - (bx * bx + by * by) * (ax * cy - cx * ay) + (cx * cx + cy * cy) * (ax * by - bx * ay)


class Net:
    """Delaunay triangles over a square, point by point, then made to hold given segments. Counter-clockwise in (x, z)"""
    def __init__(self, corners): self.P = list(corners); self.F = {(0, 1, 2), (0, 2, 3)}

    def put(self, p):
        for i, q in enumerate(self.P):
            if math.dist(p, q) < 1e-6: return i
        k = len(self.P); self.P.append(p); P = self.P; bad = [f for f in self.F if _circle(P[f[0]], P[f[1]], P[f[2]], p) > 1e-9]; hold = [f for f in self.F if all(_cross2(P[f[i]], P[f[(i + 1) % 3]], p) >= -1e-9 for i in range(3))]
        seed = set(hold); grown = set(seed)                          # only what hangs together with the triangle that holds it: safe against rounding
        while seed:
            E = {frozenset((f[i], f[(i + 1) % 3])) for f in seed for i in range(3)}; seed = {f for f in bad if f not in grown and any(frozenset((f[i], f[(i + 1) % 3])) in E for i in range(3))}; grown |= seed
        E = [(f[i], f[(i + 1) % 3]) for f in grown for i in range(3)]; S = set(E); self.F -= grown
        for a, b in E:
            if (b, a) not in S and _cross2(P[a], P[b], p) > 1e-9: self.F.add((a, b, k))
        return k

    def hold(self, a, b):
        """turns edges until a to b is one"""
        P = self.P; on = lambda: any(a in f and b in f for f in self.F); n = 0
        while not on() and n < 60:
            n += 1; cut = []; E = {}
            for f in self.F:
                for i in range(3): E.setdefault(frozenset((f[i], f[(i + 1) % 3])), []).append((f, f[(i + 2) % 3]))
            for e, fs in E.items():
                u, v = tuple(e)
                if len(fs) == 2 and not {u, v} & {a, b} and _cross2(P[a], P[b], P[u]) * _cross2(P[a], P[b], P[v]) < -1e-12 and _cross2(P[u], P[v], P[a]) * _cross2(P[u], P[v], P[b]) < -1e-12: cut.append((u, v, fs))
            done = False
            for u, v, ((f, x), (g, y)) in sorted(cut, key=lambda c: ((n * 7 + c[0] * 3 + c[1]) % 11, c[0], c[1])):
                A, B = (x, u, y), (x, y, v)
                A, B = [t if _cross2(*(P[i] for i in t)) > 0 else (t[0], t[2], t[1]) for t in (A, B)]
                if _cross2(P[x], P[y], P[u]) * _cross2(P[x], P[y], P[v]) < -1e-9: self.F -= {f, g}; self.F |= {A, B}; done = True; break
            if not done: return False
        return on()

    def find(self, p):
        for f in self.F:
            a, b, c = (self.P[i] for i in f); s = _cross2(a, b, c); u, v = _cross2(b, c, p) / s, _cross2(c, a, p) / s
            if u >= -1e-7 and v >= -1e-7 and u + v <= 1 + 1e-7: return f, (u, v, 1 - u - v)


# ------------------------------------------------------------------ the world: what stands where, from the descriptor alone
class World:
    """levels on grid corners, features as functions of world metres. .faults: what cannot be built"""
    def __init__(self, r):
        r = r if r.get('cliff', {}).get('layer') else resolve(r, False); self.r = r; self.faults = []; self.L = r['layers']; self.x0, self.z0 = r['origin_m']; self.X, self.Z = r['size_m']; self.ni, self.nj = int(round(self.X / T)), int(round(self.Z / T)); self.i0, self.j0 = int(round(self.x0 / T)), int(round(self.z0 / T))
        self._takes = [s for s in r['stands'] if s['takes']]; self._c, self._rise, self._cl = {}, {}, {}; self.areas = [[tuple(map(float, p)) for p in l['area']] for l in r['levels']]; self.ramps, self.ramp_tiles = [], {}
        self.paths = [(p, Way(curve(p['points'], 1.0))) for p in r['paths']]; self.fields = [(a, Way(curve(a['points'], 1.0, True) if a['round'] else [tuple(map(float, p)) for p in a['points']], True)) for a in r['areas']]; self.waters = []
        for w in r['water']: self.waters.append(Water(self, w))
        for k in r['ramps']: self._ramp(k)
        self._look()

    def slot(self, layer): """the weight's channel, None for the undermost"""; i = self.L.index(layer) if layer in self.L else 0; return i - 1 if i else None

    def corner(self, i, j):
        """(height, level's number or -1) of a grid corner"""
        if (i, j) not in self._c:
            x, z = i * T, j * T; k = -1
            for n, A in enumerate(self.areas):
                if inside(A, x, z) or min(_seg(a, b, x, z) for a, b in zip(A, A[1:] + A[:1])) < 0.05: k = n
            self._c[i, j] = (self.r['levels'][k]['height_m'] if k >= 0 else self.r['base_m'], k)
        return self._c[i, j]

    def tile(self, i, j): """heights of its corners: north-west, north-east, south-east, south-west"""; return tuple(self.corner(a, b)[0] for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)))

    def level(self, i, j): h = self.tile(i, j); return h[0] if len(set(h)) == 1 and (i, j) not in self.ramp_tiles else None                # None: a kit piece stands here

    def kind(self, i, j):
        """(what, quarter turns, low, rise) of a tile between levels"""
        h = self.tile(i, j); lo, hi = min(h), max(h); up = [x == hi for x in h]; n = sum(up)
        if lo == hi: return None
        if len(set(h)) > 2: return ('three', 0, lo, hi - lo)
        if n == 2 and up in ([1, 0, 1, 0], [0, 1, 0, 1]): return ('saddle', 0, lo, hi - lo)
        if n == 2: return ('straight', {(1, 1, 0, 0): 0, (1, 0, 0, 1): 1, (0, 0, 1, 1): 2, (0, 1, 1, 0): 3}[tuple(map(int, up))], lo, hi - lo)
        if n == 1: return ('outer', {0: 0, 3: 1, 2: 2, 1: 3}[up.index(True)], lo, hi - lo)
        return ('inner', {3: 0, 2: 1, 1: 2, 0: 3}[up.index(False)], lo, hi - lo)

    def _ramp(self, k):
        x, z = k['at']; w = 'ramp %r' % k['id']; best = None
        for i in range(int(x // T) - 1, int(x // T) + 2):
            for j in range(int(z // T) - 1, int(z // T) + 2):
                q = self.kind(i, j)
                if q and q[0] == 'straight': d = math.dist(k['at'], ((i + .5) * T, (j + .5) * T)); best = min(best or (9e9,), (d, i, j, q))
        if not best: self.faults.append('%s: no straight piece of cliff at [%g, %g]' % (w, x, z)); return
        _, i, j, (_, q, lo, h) = best; n = k['width_m'] // 4; deep = int(math.ceil(2 * h / T))
        if h * 2 % 4 or not 2 <= h <= 12: self.faults.append('%s: the step is %g m; ramps climb 2, 4, 6 ... 12 m' % (w, h)); return
        along = x if q % 2 == 0 else z; a0 = int(round(along / T - n / 2.0)); back = {0: (0, -1), 1: (-1, 0), 2: (0, 1), 3: (1, 0)}[q]; front = [(a, j) if q % 2 == 0 else (i, a) for a in range(a0, a0 + n)]; tiles = [(a + back[0] * s, b + back[1] * s) for s in range(deep) for a, b in front]
        for s in range(deep):
            for a, b in front:
                t = (a + back[0] * s, b + back[1] * s); g = self.kind(*t); ok = g == ('straight', q, lo, h) if s == 0 else g is None and self.tile(*t)[0] == lo + h
                if not ok: self.faults.append('%s: needs %d straight tiles of cliff side by side and %d m of level ground behind them; the tile at [%g, %g] is %s' % (w, n, deep * 4 - 4, t[0] * T, t[1] * T, g[0] if g else 'another level')); return
                if t in self.ramp_tiles: self.faults.append('%s: lies on another ramp' % w); return
        for t in tiles: self.ramp_tiles[t] = len(self.ramps)
        self.ramps.append({'id': k['id'], 'q': q, 'low': lo, 'h': h, 'wide': n * 4, 'at': (min(t[0] for t in tiles) * T, min(t[1] for t in tiles) * T), 'tiles': tiles})

    def _look(self):
        """what the grid and the lines make impossible"""
        F = self.faults
        for j in range(self.j0, self.j0 + self.nj):
            for i in range(self.i0, self.i0 + self.ni):
                k = self.kind(i, j); at = '[%g, %g]' % (i * T, j * T)
                if k and k[0] == 'three': F.append('levels: three heights (%s m) meet in the tile at %s: keep 4 m of level ground between two steps' % (', '.join('%g' % x for x in sorted(set(self.tile(i, j)))), at))
                elif k and k[0] == 'saddle': F.append('levels: two corners of a level touch in the tile at %s: join them or keep them 4 m apart' % at)
                elif k and not 1.5 <= k[3] <= 24: F.append('levels: a step of %g m at %s: 1.5 to 24, or a mound' % (k[3], at))
                if self.level(i, j) is None:
                    for w in self.waters:
                        if w.touches(i, j): F.append('water %r: runs through the cliff or ramp at %s: falls are not built yet; keep its banks on one level' % (w.w['id'], at)); break
        for k in self.ramps:
            k['here'] = [self.i0 <= t[0] < self.i0 + self.ni and self.j0 <= t[1] < self.j0 + self.nj for t in k['tiles']]
            if any(k['here']) and not all(k['here']): F.append('ramp %r: lies across the patch\'s border' % k['id'])
        for w in self.waters:
            F += w.faults
            L = {self.level(int(x // T), int(z // T)) for x, z in w.way.P if self.has(x, z)} - {None}
            if len(L) > 1: F.append('water %r: lies on levels of %s m' % (w.w['id'], ' and '.join('%g' % x for x in sorted(L))))
        for a in range(len(self.waters)):
            for b in range(a): 
                if any(self.has(x, z) and self.waters[b].d(x, z)[0] < 0.5 for l in self.waters[a].lines for x, z in l): F.append('water %r and %r run together: joins are not built yet' % (self.waters[b].w['id'], self.waters[a].w['id']))
        for s in self.r['stands']:
            if not s['takes']:
                if not self.has(*s['at']) and any(self.has(*q['at']) for q in self.r['stands']): F.append('stand %r: lies outside the patch' % s['id'])
                continue
            w, d = s['size_m']; P = [self._stand(s, (a * w / 6.0, b * d / 6.0)) for a in range(-3, 4) for b in range(-3, 4)]; In = [self.has(*p) for p in P]
            if not any(In): continue
            if not all(In): F.append('stand %r: lies across the patch\'s border' % s['id']); continue
            L = {self.level(int(x // T), int(z // T)): (x, z) for x, z in P}
            if None in L: F.append('stand %r: at [%.1f, %.1f] it reaches a cliff or a ramp; the tile at [%g, %g] is one' % ((s['id'],) + L[None] + tuple(v // T * T for v in L[None])))
            elif len(L) > 1: F.append('stand %r: lies on two levels' % s['id'])
            elif any(q.d(x, z)[0] < 0 for q in self.waters for x, z in P): F.append('stand %r: stands in water' % s['id'])
        del F[12:]

    @staticmethod
    def _stand(s, p): a = math.radians(s['yaw_deg']); c, n = math.cos(a), math.sin(a); return s['at'][0] + p[0] * c + p[1] * n, s['at'][1] - p[0] * n + p[1] * c

    def stand_m(self, x, z, each=None):
        """metres from the nearest stand's edge, negative on it (each: of this one)"""
        best = 8.0
        for s in [each] if each else self._takes:
            a = math.radians(s['yaw_deg']); c, n = math.cos(a), math.sin(a); u, v = x - s['at'][0], z - s['at'][1]; p, q = abs(u * c - v * n) - s['size_m'][0] / 2, abs(u * n + v * c) - s['size_m'][1] / 2; best = min(best, math.hypot(max(p, 0), max(q, 0)) + min(0.0, max(p, q)))
        return best

    def has(self, x, z, by=0.0): return self.x0 - by <= x <= self.x0 + self.X + by and self.z0 - by <= z <= self.z0 + self.Z + by

    def cliff_m(self, x, z, far=8.0):
        """how far the nearest kit tile is"""
        i, j = int(x // T), int(z // T); n = int(far // T); best = far
        if (i, j, n) not in self._cl: self._cl[i, j, n] = [(a, b) for a in range(i - n - 1, i + n + 2) for b in range(j - n - 1, j + n + 2) if self.level(a, b) is None]
        for a, b in self._cl[i, j, n]: best = min(best, math.hypot(max(a * T - x, 0, x - a * T - T), max(b * T - z, 0, z - b * T - T)))
        return best

    def border_m(self, x, z): return min(x - self.x0, self.x0 + self.X - x, z - self.z0, self.z0 + self.Z - z) if self.r['edges'] == 'tile' else 9.0

    def path_m(self, x, z, far=8.0):
        """metres from the nearest path's edge, negative on it; looks as far as `far` from its middle"""
        best = far
        for p, way in self.paths: d, s = way.near(x, z, far); best = min(best, d - self._half(p, s))
        return best

    def _half(self, p, s): return 0.5 * p['width_m'] * (1 + p['uneven'] * (2 * field(self.r['seed'], CH_WIDE + len(p['id']), s / 5.0, 0.5) - 1))

    def rise(self, x, z):
        """rolling and mounds, gone at cliffs, water and level borders"""
        g = self.r['rolling']; h = 0.0
        if g['height_m']: u, v = x / g['size_m'], z / g['size_m']; h = g['height_m'] * (0.72 * field(self.r['seed'], CH_ROLL, u, v) + 0.28 * field(self.r['seed'], CH_ROLL, u * 2.3 + 7.7, v * 2.3 + 3.1) - 0.5) * 1.35 * (0.45 + 0.55 * _step(0, 2.5, self.path_m(x, z)))
        for k in self.r['mounds']: d = math.dist(k['at'], (x, z)) / k['radius_m']; h += k['height_m'] * (0.5 + 0.5 * math.cos(math.pi * d)) if d < 1 else 0.0
        if h: h *= _step(0, 4.5, self.cliff_m(x, z)) * _step(0, 4.0, self.border_m(x, z))
        for w in self.waters:
            if h: h *= _step(0.2, 4.0, w.d(x, z)[0])
        return h * _step(0.4, 4.5, self.stand_m(x, z)) if h and self.r['stands'] else h

    def height(self, x, z, lev):
        h = lev + self.rise(x, z)
        for w in self.waters: h -= w.cut(x, z)
        return h

    def normal(self, x, z, lev, e=0.3):
        if self.cliff_m(x, z) < 1e-6 or self.border_m(x, z) < 1e-6: return UP
        return _norm(((self.height(x - e, z, lev) - self.height(x + e, z, lev)) / (2 * e), 1.0, (self.height(x, z - e, lev) - self.height(x, z + e, lev)) / (2 * e)))

    def weigh(self, x, z):
        """[layer 2, 3, 4, wet] of everything but cliffs: 0.5 on a border, 1 / ramp_m a metre"""
        out = [0.0, 0.0, 0.0, 0.0]; R = self.r['blend']['ramp_m']; W = lambda d: max(0.0, min(1.0, 0.5 + d / R)); wet = -9.0
        def put(layer, w):
            k = self.slot(layer)
            if k is not None: out[k] = max(out[k], w)
            elif w > 0:                                              # the undermost over the others: they step back
                for n in range(3): out[n] = min(out[n], 1 - w)
        for a, way in self.fields: put(a['layer'], W(-way.near(x, z)[0]))
        for w in self.waters:
            d, line = w.d(x, z)
            if d < 4: wet = max(wet, w.wet_d(x, z) - d)
            if w.w['bed'] and d < R: put(w.w['bed'], W(-0.35 * w.w['bank_m'] - d))
        for p, way in self.paths: d, s = way.near(x, z); put(p['layer'], min(W(self._half(p, s) - d), W(-wet - 0.1)))
        for s in self._takes:
            if s['layer']: put(s['layer'], W(s['apron_m'] - self.stand_m(x, z, s)))
        out[3] = W(wet)
        b = self.border_m(x, z)
        if b < R: out = [min(w, b / R) for w in out]
        return out


def _seg(a, b, x, z): dx, dz = b[0] - a[0], b[1] - a[1]; l = dx * dx + dz * dz; t = max(0.0, min(1.0, ((x - a[0]) * dx + (z - a[1]) * dz) / l)) if l else 0.0; return math.hypot(a[0] + dx * t - x, a[1] + dz * t - z)


class Water:
    """a stream, a pond or a shore: how far a point is from its bank (negative over it), how deep the ground is cut there"""
    def __init__(self, world, w):
        self.w, self.world, self.faults = w, world, []; self.stream = w['kind'] == 'stream'; self.way = Way(curve(w['points'], 1.6, not self.stream), not self.stream); self.fords = []; seed = world.r['seed']
        self.half = (lambda s: 0.5 * w['width_m'] * (1 + w['uneven'] * (2 * field(seed, CH_WIDE, s / 6.0, 7.5) - 1))) if self.stream else (lambda s: 0.0)
        if self.stream:
            for p, way in world.paths:
                near = [(way.near(x, z)[0], s) for (x, z), s in zip(self.way.P, self.way.S)]
                for a, b, c in zip(near, near[1:], near[2:]):
                    if b[0] < 1.2 and b[0] <= a[0] and b[0] < c[0]: self.fords.append((b[1], p['width_m'] / 2.0))
        B = w['bank_m']; self.lines = [self.way.beside(lambda s, g=g, o=o: g * (self.half(s) - o)) for g in (1, -1) for o in (0.0, B)] if self.stream else [self.way.P, self.way.beside(self._in(B))]
        if self.stream:
            for l in self.lines:
                if any(_dot((b[0] - a[0], b[1] - a[1], 0), (d[0] - c[0], d[1] - c[1], 0)) <= 0 for a, b, c, d in zip(l, l[1:], self.way.P, self.way.P[1:])): self.faults.append('water %r: bends tighter than its own width; wider bends or a narrower stream' % w['id']); break
        elif len([1 for x, z in self.lines[1] if self.way.near(x, z)[0] > -0.6 * B]): self.faults.append('water %r: too narrow for two banks of %.1f m' % (w['id'], B))

    def _in(self, B):
        P = self.way.P; a = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(P, P[1:] + P[:1])); return lambda s: B if a > 0 else -B

    def d(self, x, z, far=8.0): d, s = self.way.near(x, z, far); return d - self.half(s) if d < far else far, s

    def deep(self, s):
        """the bed below the land at this place along it: shallow at a ford"""
        f = max([1 - _step(h + 0.6, h + 3.0, abs(s - a)) for a, h in self.fords] or [0.0]); b = self.w['bed_m']; return b + (min(b, self.w['water_m'] + self.w['ford_m']) - b) * f

    def cut(self, x, z): d, s = self.d(x, z); return self.deep(s) * min(1.0, -d / self.w['bank_m']) if d < 0 else 0.0

    def wet_d(self, x, z): s = self.d(x, z)[1]; return 0.28 - self.w['bank_m'] * min(1.0, self.w['water_m'] / self.deep(s))        # where the wet band ends, 0.28 m of plan over the water line

    def touches(self, i, j):
        for l in self.lines[:1] + self.lines[2:3]:
            if any(i * T - 0.01 < x < i * T + T + 0.01 and j * T - 0.01 < z < j * T + T + 0.01 for x, z in l): return True
        return any(self.d((i + a) * T, (j + b) * T)[0] < 0 for a in (0, .5, 1) for b in (0, .5, 1))

    def sheet(self):
        """the surface: a strip along a stream (u across, v metres along / 4), squares over a pond"""
        W, m = self.world, Mesh(); lev = next((W.level(int(x // T), int(z // T)) for x, z in self.way.P if W.has(x, z) and W.level(int(x // T), int(z // T)) is not None), None)
        if lev is None: lev = next((W.level(i, j) for i in range(W.i0, W.i0 + W.ni) for j in range(W.j0, W.j0 + W.nj) if self.touches(i, j) and W.level(i, j) is not None), W.r['base_m'])
        y = lev - self.w['water_m']; self.y = y; c = (1.0, 1.0, 1.0, 1.0)
        if self.stream:
            wide = lambda s: self.half(s) - 0.45 * self.w['bank_m'] * self.w['water_m'] / self.deep(s); A, B = self.way.beside(lambda s: -wide(s)), self.way.beside(wide); w0 = self.w['width_m'] / T
            for k in range(len(A) - 1):
                q = _clip_box([(A[k], 0.0, self.way.S[k] / T), (B[k], w0, self.way.S[k] / T), (B[k + 1], w0, self.way.S[k + 1] / T), (A[k + 1], 0.0, self.way.S[k + 1] / T)], W)
                I = [m.v((p[0], y, p[1]), UP, (u, v), c) for p, u, v in q]
                for a in range(1, len(I) - 1): _up(m, I[0], I[a], I[a + 1])
        else:
            for i in range(W.i0, W.i0 + W.ni):
                for j in range(W.j0, W.j0 + W.nj):
                    if any(self.d((i + a / 4.0) * T, (j + b / 4.0) * T)[0] < -0.2 for a in range(5) for b in range(5)): I = [m.v(((i + a) * T, y, (j + b) * T), UP, (i + a, j + b), c) for a, b in ((0, 0), (0, 1), (1, 1), (1, 0))]; _up(m, *I[:3]); _up(m, I[0], I[2], I[3])
        return m


def _up(m, a, b, c):
    A, B, C = (m.P[i] for i in (a, b, c)); n = _cross(_sub(B, A), _sub(C, A))[1]
    if abs(n) > 1e-9: m.tri(*((a, b, c) if n > 0 else (a, c, b)), 'water', False, (0, 0), A[1])


def _clip_box(q, W):
    from lowpoly.scenery import _clip
    q = [((p[0], p[1], 0.0), u, v) for p, u, v in q]
    for f in (lambda a: a[0][0] - W.x0, lambda a: W.x0 + W.X - a[0][0], lambda a: a[0][1] - W.z0, lambda a: W.z0 + W.Z - a[0][1]):
        if q: q = _clip(q, None, f)
    return [(p[:2], u, v) for p, u, v in q]


# ------------------------------------------------------------------ the patch
class Patch:
    def __init__(self, d, resolved=False):
        self.d = r = d if resolved else resolve(d); self.world = W = World(r)
        if W.faults: raise TerError(W.faults)
        self.mesh = m = Mesh(); self.pieces = []; self._rims = {}; self._bins = None; done = set(); rock = W.slot(r['cliff']['layer']); seed = r['seed']; turn = lambda i, j: int(rnd(seed, CH_TURN, (i * 7919 + j * 104729) & 0xffffff, 0) * 4) if r['turns'] else 0
        def put(name, p, i, j, q, low, tag): lay(m, p, (i * T, j * T), q, low, W.weigh, tag, (i, j), turn(i, j), rock); self.pieces.append({'piece': name, 'at': [i * T, low, j * T], 'turns': q, 'triangles': p.triangles})
        for k in W.ramps:
            if not k['here'][0]: continue                          # the next patch's
            i, j = int(round(k['at'][0] / T)), int(round(k['at'][1] / T)); put('ramp_%02d' % k['h'], ramp(k['h'], self._R(i, j), True, True, wide=k['wide']), i, j, k['q'], k['low'], 'ramp'); done |= set(k['tiles'])
        for j in range(W.j0, W.j0 + W.nj):
            for i in range(W.i0, W.i0 + W.ni):
                k = W.kind(i, j)
                if (i, j) in done or not k: continue
                if k[0] == 'outer':                                # with the inner corner behind it: a diagonal
                    up = k[1] in (0, 3); o = (i, j - 1 if up else j + 1); g = W.kind(*o)
                    if o not in done and o not in W.ramp_tiles and W.j0 <= o[1] < W.j0 + W.nj and g and g[0] == 'inner' and g[1] == {0: 1, 3: 0, 1: 2, 2: 3}[k[1]] and g[2:] == k[2:]:
                        right = k[1] in (3, 1); put('cliff_%02d_diagonal_%s' % (k[3], 'right' if right else 'left'), diagonal(k[3], self._R(i, j), right), i, min(j, o[1]), 0 if up else 2, k[2], 'cliff'); done |= {(i, j), o}
        for j in range(W.j0, W.j0 + W.nj):
            for i in range(W.i0, W.i0 + W.ni):
                k = W.kind(i, j)
                if (i, j) in done: continue
                if k: p = straight(k[3], self._R(i, j)) if k[0] == 'straight' else corner(k[3], self._R(i, j), k[0] == 'inner'); put('cliff_%02d_%s' % (k[3], k[0]), p, i, j, k[1], k[2], 'cliff')
                else: self._ground(i, j, W.level(i, j), turn(i, j))
        self.water = [(w, w.sheet()) for w in W.waters]

    def _R(self, i, j): return _Relief(fx.hash32(self.d['seed'], CH_RELIEF, (i * 7919 + j * 104729) & 0xffffff, 1), self.d['cliff']['relief_m'])

    def _rim(self, a, b):
        """the points between two neighbouring grid corners: every 2 m, and where a bank crosses. The same for both tiles, and for the next patch"""
        if (a, b) in self._rims: return self._rims[a, b]
        W = self.world; A, B = (a[0] * T, a[1] * T), (b[0] * T, b[1] * T); flat = a[1] == b[1]; sides = ((a[0], a[1]), (a[0], a[1] - 1)) if flat else ((a[0], a[1]), (a[0] - 1, a[1])); ts = []
        if all(W.level(*s) is not None for s in sides) and W.border_m((A[0] + B[0]) / 2, (A[1] + B[1]) / 2) > 0:
            for order in (0, 1):
                for w in W.waters:
                    for l in w.lines[order::2]:
                        for p, q in zip(l, l[1:] + (l[:1] if not w.stream else [])):
                            u, v = (0, 1) if flat else (1, 0)
                            if (p[v] - A[v]) * (q[v] - A[v]) < 0 or (p[v] == A[v]) != (q[v] == A[v]):
                                t = p[u] + (q[u] - p[u]) * (A[v] - p[v]) / (q[v] - p[v]) - A[u]
                                if 0.4 < t < 3.6 and all(abs(t - x) > 0.4 for x in ts): ts.append(t)
        if all(abs(t - 2) > 0.7 for t in ts): ts.append(2.0)
        out = self._rims[a, b] = [(A[0] + t, A[1]) if flat else (A[0], A[1] + t) for t in sorted(ts)]; return out

    def _ground(self, i, j, lev, turn):
        """a tile of open ground: its rims, the banks, the middle of a path, then points where height or weights are still off"""
        W, m = self.world, self.mesh; x, z = i * T, j * T; C = [(x, z), (x + T, z), (x + T, z + T), (x, z + T)]; net = Net(C); g = lambda a, b: (i + a, j + b)
        for a, b in ((g(0, 0), g(1, 0)), (g(1, 0), g(1, 1)), (g(0, 1), g(1, 1)), (g(0, 0), g(0, 1))):
            for p in self._rim(a, b): net.put(p)
        rims = list(net.P); inner = lambda p, e: x + e < p[0] < x + T - e and z + e < p[1] < z + T - e; free = lambda p, e: all(math.dist(p, q) >= e for q in net.P); segs = []
        for w in W.waters:
            for l in w.lines:
                L = l if w.stream else l + l[:1]; run = []; was = None
                def end(c): k = min(range(len(rims)), key=lambda n: math.dist(rims[n], c)); return k if math.dist(rims[k], c) < 0.75 else None
                for p, q in zip(L, L[1:]):
                    s = _cut((p, q), x, z)
                    if not s: continue
                    if s[0] > 0 or not run: run = run or []; e = end(_lerp2(p, q, s[0])) if s[0] > 0 else (net.put(p) if inner(p, 0.3) and free(p, 0.3) else None); run += [e] if e is not None else []
                    if s[1] < 1: e = end(_lerp2(p, q, s[1])); run += [e] if e is not None else []; segs.append(run); run = []
                    elif inner(q, 0.3) and free(q, 0.3): run.append(net.put(q))
                segs.append(run)
        for run in segs:
            for a, b in zip(run, run[1:]):
                if a != b: net.hold(a, b)
        for p, way in W.paths:
            for q, s in zip(way.P[::2], way.S[::2]):
                if inner(q, 0.7) and free(q, 0.9) and all(w.d(*q)[0] > 0.6 for w in W.waters): net.put(q)
        keep = [(a, b) for run in segs for a, b in zip(run, run[1:]) if a != b]; val = {}
        def see(p):
            if p not in val: val[p] = (W.height(p[0], p[1], lev), W.weigh(*p))
            return val[p]
        flat = all(see(p) == see(C[0]) for p in rims + [(x + a, z + b) for a in (1, 2, 3) for b in (1, 2, 3)])
        for _ in range(0 if flat else 10):
            worst = (1.0, None)
            for a in range(8):
                for b in range(8):
                    p = (x + 0.25 + a * 0.5, z + 0.25 + b * 0.5)
                    if not inner(p, 0.7) or not free(p, 0.85): continue
                    f, bc = net.find(p); V = [see(net.P[k]) for k in f]; h, w = see(p); e = abs(h - sum(c * v[0] for c, v in zip(bc, V))) / 0.07
                    for n in range(3):
                        g_ = sum(c * v[1][n] for c, v in zip(bc, V))
                        if abs(w[n] - 0.5) < 0.3 or abs(g_ - 0.5) < 0.2 or (w[n] - 0.5) * (g_ - 0.5) < 0: e = max(e, abs(w[n] - g_) / 0.13)
                    if e > worst[0]: worst = (e, p)
            if not worst[1]: break
            net.put(worst[1])
            for a, b in keep: net.hold(a, b)
        P = net.P; N = [W.normal(p[0], p[1], lev) for p in P]; lim = math.cos(math.radians(WALK))
        for f in sorted(net.F):
            Q = [(P[k][0], see(P[k])[0], P[k][1]) for k in f]; n = _norm(_cross(_sub(Q[2], Q[0]), _sub(Q[1], Q[0]))); I = []
            for k, p in zip(f, Q): u = _turned(p[0], p[2], turn); I.append(m.v(p, N[k], (u[0] / T, u[1] / T), see(P[k])[1]))
            mid = [sum(p[c] for p in Q) / 3 for c in (0, 2)]; deep = max([lev - w.w['water_m'] - sum(p[1] for p in Q) / 3 for w in W.waters if w.d(*mid)[0] < 0] or [0.0]); m.tri(I[0], I[2], I[1], 'ground', n[1] >= lim and deep <= self.d['wade_m'], (i, j), lev)

    # ---------------------------------------------------------------- questions
    def at(self, x, z):
        """what is at a place: {'y', 'normal', 'slope_deg', 'weights', 'shares': {layer: 0..1}, 'walk', 'tag', 'level', 'path_m', 'water_m', 'cliff_m'}, or None outside. The highest surface there"""
        m = self.mesh
        if self._bins is None:
            self._bins = {}
            for k, t in enumerate(m.T):
                X, Z = [m.P[i][0] for i in t], [m.P[i][2] for i in t]
                for a in range(int(min(X) // 2), int((max(X) - 1e-6) // 2) + 1):
                    for b in range(int(min(Z) // 2), int((max(Z) - 1e-6) // 2) + 1): self._bins.setdefault((a, b), []).append(k)
        best = None
        for k in self._bins.get((int(min(x, self.world.x0 + self.world.X - 1e-6) // 2), int(min(z, self.world.z0 + self.world.Z - 1e-6) // 2)), ()):
            t = m.T[k]; a, b, c = (m.P[i] for i in t); s = _cross2((a[0], a[2]), (b[0], b[2]), (c[0], c[2]))
            if abs(s) < 1e-9: continue
            u, v = _cross2((b[0], b[2]), (c[0], c[2]), (x, z)) / s, _cross2((c[0], c[2]), (a[0], a[2]), (x, z)) / s; w = 1 - u - v
            if min(u, v, w) < -1e-6: continue
            y = u * a[1] + v * b[1] + w * c[1]
            if best is None or y > best[0]: best = (y, k, (u, v, w))
        if not best: return None
        y, k, bc = best; t = m.T[k]; n = _norm(_cross(_sub(m.P[t[1]], m.P[t[0]]), _sub(m.P[t[2]], m.P[t[0]]))); w = [sum(f * m.C[i][q] for f, i in zip(bc, t)) for q in range(4)]; W = self.world; s = shares(self.d, w, x, y, z)
        return {'x': x, 'y': y, 'z': z, 'normal': n, 'slope_deg': math.degrees(math.acos(min(1.0, n[1]))), 'weights': w, 'shares': dict(zip(W.L, s)), 'walk': m.walk[k], 'tag': m.tag[k], 'level': m.level[k], 'path_m': W.path_m(x, z), 'water_m': min([q.d(x, z)[0] for q in W.waters] or [8.0]), 'cliff_m': W.cliff_m(x, z), 'stand_m': W.stand_m(x, z)}

    def fits(self, rule, g):
        """may something stand here? rule: resolved; g: what at() says"""
        r = rule
        if not g or g['tag'] != 'ground' and not (g['walk'] and g['tag'] == 'cliff') or g['slope_deg'] > r['slope_deg']: return False
        if any(self.world.stand_m(g['x'], g['z'], s) < s['clear_m'] for s in self.world._takes): return False
        if r['on'] and not any(g['shares'].get(k, 0) >= v for k, v in r['on'].items()): return False
        q = max(r['water_m'] or 0, r['near_water_m'] or 0); path, water = g['path_m'], g['water_m']          # at() looks 8 m far; a rule that asks for more looks as far as it needs
        if (r['path_m'] or 0) > 2: path = self.world.path_m(g['x'], g['z'], r['path_m'] + 7)
        if q > 2: water = min([w.d(g['x'], g['z'], q + 8)[0] for w in self.world.waters] or [q + 8])
        if r['path_m'] is not None and path < r['path_m'] or r['water_m'] is not None and water < r['water_m'] or r['near_water_m'] is not None and water > r['near_water_m']: return False
        if r['cliff_m'] and not r['cliff_m'][0] <= (g['cliff_m'] if r['cliff_m'][1] < 8 else self.world.cliff_m(g['x'], g['z'], r['cliff_m'][1] + 1)) + (0.5 if g['tag'] == 'ground' else 0.0) <= r['cliff_m'][1]: return False
        return not r['levels'] or any(abs(g['level'] - (self.d['base_m'] if n == 'base' else next(l['height_m'] for l in self.d['levels'] if l['id'] == n))) < 1e-6 for n in r['levels'])

    def place(self, name, seed=0):
        """[{'pos', 'normal', 'yaw', 'seed'}]: darts that keep gap_m, the same for the same seed"""
        r = self.d['scatter'][name]; W = self.world; g = r['gap_m']; tries = int(min(20000, 5 * W.X * W.Z / (g * g) + 30)); out = []; bins = {}; ch = CH_SPOT + sum(map(ord, name)) * 16
        for k in range(tries):
            x, z = W.x0 + W.X * rnd(seed, ch, k, 0), W.z0 + W.Z * rnd(seed, ch, k, 1); a, b = int(x // g), int(z // g)
            if any(math.dist((x, z), q) < g for i in (-1, 0, 1) for j in (-1, 0, 1) for q in bins.get((a + i, b + j), ())): continue
            h = self.at(x, z)
            if not self.fits(r, h) or rnd(seed, ch, k, 2) >= r['share']: continue
            bins.setdefault((a, b), []).append((x, z)); out.append({'pos': [x, h['y'], z], 'normal': list(h['normal']), 'yaw': 360 * rnd(seed, ch, k, 3), 'seed': fx.hash32(seed, ch, k, 4)})
            if len(out) >= r['max']: break
        return out

    def walk(self): """the triangles one may stand on"""; m = self.mesh; return m.part(lambda i: m.walk[i])

    def collide(self):
        """what stops a body and a camera: the ground as it is, and every cliff piece as it is too (about 45 triangles each)"""
        return self.mesh.part(lambda i: True)

    def chunks(self):
        """{(column, row): plain mesh}, squares of chunk_m; a piece goes whole to the square its corner lies in"""
        n = self.d['chunk_m']; W, m = self.world, self.mesh; at = [(int((i - W.i0) * T // n), int((j - W.j0) * T // n)) if n else (0, 0) for i, j in m.tile]; return {k: m.part(lambda i: at[i] == k) for k in sorted(set(at))}

    def mask(self, name, px_m=2):
        """(wide, high, bytes): 255 where the rule lets something stand, a pixel's middle asked; rows from the north"""
        r = self.d['scatter'][name]; W = self.world; w, h = int(W.X * px_m), int(W.Z * px_m); return w, h, bytes(255 if self.fits(r, self._spot(W.x0 + (x + .5) / px_m, W.z0 + (y + .5) / px_m)) else 0 for y in range(h) for x in range(w))

    def _spot(self, x, z):
        s = self.__dict__.setdefault('_spots', {}); k = (x, z)
        if k not in s: s[k] = self.at(x, z)
        return s[k]


# ------------------------------------------------------------------ the blend, in numbers
def _lerp2(a, b, t): return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t


def _cut(s, x, z):
    """the shares of a segment between which it is inside a tile, or None"""
    (a, b), t0, t1 = s, 0.0, 1.0
    for k, lo in ((0, x), (1, z)):
        d = b[k] - a[k]
        if abs(d) < 1e-12:
            if not lo <= a[k] < lo + T: return None
            continue
        u, v = sorted(((lo - a[k]) / d, (lo + T - a[k]) / d)); t0, t1 = max(t0, u), min(t1, v)
    return (t0, t1) if t1 - t0 > 1e-9 else None


_FIELDS = {}


def noise_field():
    """NOISE_PX square bytes, rows down: the field of the blend, its values spread evenly over 0 to 255. Fixed for good: an engine ships the picture"""
    if 'n' not in _FIELDS:
        n = NOISE_PX; V = [0.0] * (n * n)
        for o, (cells, amp) in enumerate(((13, 1.0), (27, 0.6), (53, 0.34))):
            G = [[rnd(11, CH_NOISE + o, a * 128 + b, 0) - 0.5 for a in range(cells)] for b in range(cells)]; ax = []
            for x in range(n): u = (x + 0.5) * cells / n; i = int(u); f = u - i; ax.append((i, (i + 1) % cells, f * f * (3 - 2 * f)))
            for y, (j, j1, g) in enumerate(ax):
                A, B = G[j], G[j1]; row = [A[k] + (B[k] - A[k]) * g for k in range(cells)]
                for x, (i, i1, f) in enumerate(ax): V[y * n + x] += amp * (row[i] + (row[i1] - row[i]) * f)
        order = sorted(range(n * n), key=V.__getitem__); out = bytearray(n * n)
        for k, i in enumerate(order): out[i] = k * 256 // (n * n)
        _FIELDS['n'] = bytes(out)
    return _FIELDS['n']


SHIFT = ((0, 0), (97, 41), (43, 151))                                                                       # pixels the field is moved by for layers 2, 3 and 4


def noise(x, y, z, k=0):
    """N of layer k + 2 at a world point, as a bilinear, repeating texture gives it"""
    F, n = noise_field(), NOISE_PX; u, v = (x + 0.924 * y) / NOISE_M * n - 0.5 + SHIFT[k][0], (z + 0.383 * y) / NOISE_M * n - 0.5 + SHIFT[k][1]; i, j = math.floor(u), math.floor(v); f, g = u - i, v - j; at = lambda a, b: F[(b % n) * n + a % n]
    return ((at(i, j) * (1 - f) + at(i + 1, j) * f) * (1 - g) + (at(i, j + 1) * (1 - f) + at(i + 1, j + 1) * f) * g) / 255.0


def constants(d): b = d['blend']; R = b['ramp_m']; return {'s': b['width_m'] / (2 * R), 'k': b['wander_m'] / R, 'm': b['height_m'] / R}


def shares(d, w, x, y, z, heights=(0.5, 0.5, 0.5)):
    """what is seen of each layer at a point, the undermost first: the formula of the docstring. Sums to 1"""
    c = constants(d); out = [1.0]
    for i in range(len(d['layers']) - 1): e = _step(0.5 - c['s'], 0.5 + c['s'], w[i] + c['k'] * (noise(x, y, z, i) - 0.5) + c['m'] * (heights[i] - 0.5)); out = [o * (1 - e) for o in out] + [e]
    return out


# ------------------------------------------------------------------ measuring
def _key(p): return tuple(round(x, 4) + 0.0 for x in p)


def open_edges(P, T_):
    """edges that only one triangle has, by position: a border, a crack or a point on another triangle's edge"""
    E = {}
    for t in T_:
        for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])): k = (_key(P[a]), _key(P[b])); E[k] = E.get(k, 0) + 1
    return [e for e, n in E.items() if n != E.get((e[1], e[0]), 0)]


def joins(m):
    """worst difference between corners that share a place: (normals in degrees, weights)"""
    G = {}; dn = dw = 0.0
    for p, n, c in zip(m.P, m.N, m.C):
        o = G.setdefault(_key(p), (n, c)); dn = max(dn, math.degrees(math.acos(max(-1.0, min(1.0, _dot(o[0], n)))))); dw = max([dw] + [abs(a - b) for a, b in zip(o[1], c)])
    return dn, dw


def stretch(P, UV, t):
    """(longer over shorter side of what a square of the picture becomes, area)"""
    a, b, c = (P[i] for i in t); e, f = _sub(b, a), _sub(c, a); (u0, v0), (u1, v1), (u2, v2) = (UV[i] for i in t); du1, dv1, du2, dv2 = u1 - u0, v1 - v0, u2 - u0, v2 - v0; det = du1 * dv2 - du2 * dv1; ar = _len(_cross(e, f)) / 2
    if abs(det) < 1e-12: return 99.0, ar
    U, V = [_mul(_sub(_mul(e, p), _mul(f, q)), 1 / det) for p, q in ((dv2, dv1), (-du2, -du1))]; A, B, C = _dot(U, U), _dot(U, V), _dot(V, V); r = math.sqrt(max(0.0, (A - C) ** 2 / 4 + B * B)); return math.sqrt((((A + C) / 2 + r)) / max(1e-9, (A + C) / 2 - r)), ar


def _share(R, q):
    """the value that a share q of the area stays under"""
    tot = sum(a for _, a in R); run = 0.0
    for v, a in sorted(R):
        run += a
        if run >= q * tot: return v
    return 1.0


def outline_faults(p):
    """a piece's sides against the outlines they are named after"""
    out = []; pts = {_key(v[0]) for v in p.V}
    for name, h, a, b in p.edges:
        L = math.hypot(b[0] - a[0], b[2] - a[2]); O = EDGES[name](h); want = {_key((a[0] + (b[0] - a[0]) * d / L, a[1] + y, a[2] + (b[2] - a[2]) * d / L)) for _, d, y, _ in O}
        flat = lambda q: abs((q[0] - a[0]) * (b[2] - a[2]) - (q[2] - a[2]) * (b[0] - a[0])) < 1e-4 and -1e-4 <= ((q[0] - a[0]) * (b[0] - a[0]) + (q[2] - a[2]) * (b[2] - a[2])) / L <= L + 1e-4
        got = {q for q in pts if flat(q)}
        if got != want: out.append('%s: its side %s %s to %s has %d points off the outline' % (p.name, name, a, b, len(got ^ want)))
    W, D = p.size
    for e in open_edges([v[0] for v in p.V], [f[:3] for f in p.F]):
        if not any(all(abs(q[k] - x) < 1e-4 for q in e) for k, x in ((0, 0), (0, W), (2, 0), (2, -D))): out.append('%s: open at %s' % (p.name, e[0])); break
    return out


def measure(P):
    """numbers of a patch for the ter.* checks, with the areas and counts behind them"""
    m, W, d = P.mesh, P.world, P.d; dn, dw = joins(m); G = {'rock': [], 'ground': []}; area = {}; X = (W.x0, W.x0 + W.X); Z = (W.z0, W.z0 + W.Z); plan = {}
    for t, tag, tile in zip(m.T, m.tag, m.tile):
        s, a = stretch(m.P, m.UV, t); n = _norm(_cross(_sub(m.P[t[1]], m.P[t[0]]), _sub(m.P[t[2]], m.P[t[0]]))); G['rock' if n[1] < math.cos(math.radians(STEEP)) else 'ground'].append((s, a)); k = 'water' if tag == 'ground' and any(w.touches(*tile) for w in W.waters) else tag; o = area.setdefault(k, [0, 0.0]); o[0] += 1; o[1] += a * n[1]
    loose = [e for e in open_edges(m.P, m.T) if not any(all(abs(q[k] - x) < 1e-3 for q in e) for k, b in ((0, X), (2, Z)) for x in b)]; bad = [c for c in m.C if any(not -1e-6 <= w <= 1 + 1e-6 for w in c)]
    F = {}                                                       # walkable triangles that hang together
    def root(a):
        while F.setdefault(a, a) != a: F[a] = F[F[a]]; a = F[a]
        return a
    for i, t in enumerate(m.T):
        if m.walk[i]:
            K = [_key(m.P[a]) for a in t]
            for a, b in ((0, 1), (1, 2)): F[root(K[a])] = root(K[b])
    isle = {}
    for i, t in enumerate(m.T):
        if m.walk[i]: q = [m.P[a] for a in t]; isle.setdefault(root(_key(q[0])), {}); e = isle[root(_key(q[0]))]; e[m.level[i] if m.tag[i] == 'ground' else None] = e.get(m.level[i] if m.tag[i] == 'ground' else None, 0.0) + _len(_cross(_sub(q[1], q[0]), _sub(q[2], q[0]))) / 2
    main = max(isle.values(), key=lambda e: sum(e.values())) if isle else {}; shut = {l['height_m'] for l in d['levels'] if l['closed']}; cut = [h for h in {l for e in isle.values() for l in e if l is not None} - set(main) if h not in shut]
    steep = 0.0
    for p, way in W.paths:
        Q = [(x, z) for x, z in way.P if W.has(x, z, -0.05)]; H = [P.at(*q) for q in Q]
        for (a, g), (b, h) in zip(zip(Q, H), list(zip(Q, H))[1:]):
            if g and h and math.dist(a, b) < 1.5: steep = max(steep, math.degrees(math.atan2(abs(g['y'] - h['y']), math.dist(a, b))))
    return {'triangles': len(m.T), 'water_triangles': sum(len(s.T) for _, s in P.water), 'corners': len(m.P), 'per_m2': len(m.T) / (W.X * W.Z), 'by_kind': {k: {'triangles': n, 'plan_m2': round(a, 1), 'per_m2': round(n / max(a, 1e-6), 2)} for k, (n, a) in sorted(area.items())},
            'open_edges': len(loose), 'open_at': loose[:3], 'normal_deg': round(dn, 3), 'weight': round(dw, 5), 'bad_weights': len(bad), 'stretch_rock': round(_share(G['rock'], .95), 3), 'stretch_ground': round(_share(G['ground'], .98), 3), 'path_deg': round(steep, 1), 'cut_off': sorted(cut), 'walk_m2': round(sum(sum(e.values()) for e in isle.values()), 1), 'pieces': len(P.pieces)}


def rock_slot(d): """the rock's weight channel, or None"""; i = d['layers'].index(d['cliff']['layer']); return i - 1 if i else None


CHECKS = (                                                       # id, the number of measure(), most (or least, when marked), level, what it means and what helps
    ('ter.join', 'normal_deg', 2.0, 'fail', 'corners at one place whose normals differ, degrees'), ('ter.join_weight', 'weight', 0.004, 'fail', 'corners at one place whose weights differ'),
    ('ter.tjunction', 'open_edges', 0, 'fail', 'cracks, or a corner on another triangle\'s edge'), ('ter.weights', 'bad_weights', 0, 'fail', 'weights outside 0 to 1'),
    ('ter.outline', 'outline', 0, 'fail', 'sides of kit pieces that leave their outline'), ('ter.budget', 'per_m2', 2.2, 'warn', 'triangles a square metre of plan, all of it'),
    ('ter.budget_ground', 'ground', 2.0, 'warn', 'the same, open ground: less rolling, fewer painted borders'), ('ter.budget_water', 'water', 3.5, 'warn', 'the same, tiles with a bank'), ('ter.budget_piece', 'piece', 110, 'warn', 'triangles of the heaviest 4 m piece of cliff'),
    ('ter.stretch_rock', 'stretch_rock', 1.5, 'warn', 'long over short side of a texel on steep faces, 95% of their area'), ('ter.stretch_ground', 'stretch_ground', 1.25, 'warn', 'the same on ground, 98% of its area: gentler banks'),
    ('ter.path_slope', 'path_deg', 30.0, 'warn', 'steepest along a path\'s line: take it over a ramp'), ('ter.path_width', 'path_odd', 0, 'warn', 'paths narrower than 2.5 m or wider than 7.5 m'),
    ('ter.walk', 'cut_off_n', 0, 'warn', 'levels no walkable ground leads to: a ramp, or "closed": true'), ('ter.texel', 'texel_odd', 0, 'warn', 'layers outside 45 to 85 pixels a metre'), ('ter.tile', 'tile_odd', 0, 'fail', 'layers whose tile_m does not divide 4 m, with "turns" on'))


def judge(d):
    """(rows [{id, value, limit, level, passed, note}], measures) of a resolved patch or kit"""
    from lowpoly import scn_materials
    s = species(d); s['materials'] = dict(s['materials']); scn_materials.resolve(s); L = [s['materials'][n] for n in d['layers']]; M = {'texel_odd': sum(not 45 <= m['size'][0] / m['tile_m'] <= 85 for m in L), 'tile_odd': sum(abs(T / m['tile_m'] - round(T / m['tile_m'])) > 1e-6 for m in L) if d['turns'] else 0}
    if d['kind'] == 'kit':
        K = kit(d); bad = [f for p in K.values() for f in outline_faults(p)]; R = []; M.update(outline=len(bad), pieces={n: p.triangles for n, p in K.items()}, faults=bad[:6], piece=max(p.triangles for n, p in K.items() if n.startswith('cliff')))
        dn = dw = 0.0
        for n, p in K.items():
            m = Mesh(); lay(m, p, (0, 0), 0, 0, lambda x, z: [0.0] * 4, 'cliff', (0, 0), 0, rock_slot(d)); a, b = joins(m); dn, dw = max(dn, a), max(dw, b)
            R += [stretch(m.P, m.UV, t) for t in m.T if _norm(_cross(_sub(m.P[t[1]], m.P[t[0]]), _sub(m.P[t[2]], m.P[t[0]])))[1] < math.cos(math.radians(STEEP))]
        M.update(normal_deg=round(dn, 3), weight=round(dw, 5), stretch_rock=round(_share(R, .95), 3))
    else:
        P = Patch(d, True); M.update(measure(P)); M.update(path_odd=sum(not 2.5 <= p['width_m'] <= 7.5 for p in d['paths']), cut_off_n=len(M['cut_off']), piece=max([p['triangles'] for p in P.pieces if p['piece'].startswith('cliff')] or [0]), **{k: M['by_kind'].get(k, {}).get('per_m2', 0) for k in ('ground', 'water')})
    return [{'id': i, 'value': M[k], 'limit': x, 'level': lv, 'passed': M[k] <= x, 'note': n} for i, k, x, lv, n in CHECKS if k in M], M

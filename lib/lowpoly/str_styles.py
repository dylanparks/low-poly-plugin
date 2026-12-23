"""Building styles as data: what each looks like, what it is made of, and how well the generator can build it. Standard library only.

WHERE. profiles/arch/*.json: 134 styles in six families, one line each (facts at real scale: spans, storeys, roofs, materials, what gives the style away, what never belongs to it).
       profiles/arch/recipes.json: how str_build.py makes them: a form, a plan, parts, looks. An entry may say "like": another entry, and only what differs.
       profiles/arch/looks.json: which tiling picture stands for a material, in its fresh and its weathered colour.

GRADES, said by hand after looking: built   made, looked at from several sides, reads as its style, passes the checks
                                    rough   comes out of the same parts and stands, but misses something the style is known for ("lacks" says what), or was not looked at closely
                                    none    the generator has no shape for it; "lacks" says what is missing. lp build refuses it

  styles() -> {id: facts}      find(words) -> [id]      get(name) -> Style: by id, name or alias; a file made by str_mix.py too
  Style   .id .facts .recipe .grade .lacks   .p(key) a number or word of the recipe   .look(role) -> 'material' or 'kind:material'
  look(name, age, palette) -> a material for a species: {'motif', 'palette', 'params', ...}      tone(motif, '#rrggbb') -> the motif's colours round a new main one
ROLES of a look: wall, upper, inside, foot, roof, dome, gable, timber (trim sheet), trim (stone trim sheet), boards, floor, paving, door, pane, screen, band, metal. A role that a recipe leaves out follows FALL."""
import functools, glob, json, os, re

from lowpoly import scn_registry

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'profiles', 'arch')
FALL = {'upper': 'wall', 'inside': 'wall', 'foot': 'wall', 'dome': 'roof', 'gable': 'upper', 'boards': 'floor', 'paving': 'floor', 'door': 'boards', 'screen': 'pane', 'band': 'trim', 'metal': 'trim', 'hat': 'roof', 'post': 'timber'}
GRADES = ('built', 'rough', 'none')
B = {'beam': [0, .1875], 'post': [.1875, .34375], 'board': [.34375, .5625], 'rail': [.5625, .65625], 'edge': [.65625, .71875], 'carved': [.71875, .875], 'ends': [.875, 1]}
S = {'course': [0, .28125], 'step': [.28125, .46875], 'ledge': [.46875, .59375], 'cap': [.59375, .75], 'edge': [.75, .8125], 'carved': [.8125, 1]}


class StyleError(ValueError): pass


def _read(n):
    with open(os.path.join(HERE, n + '.json'), encoding='utf-8') as f: return json.load(f)


@functools.lru_cache(1)
def styles():
    out = {}
    for p in sorted(glob.glob(os.path.join(glob.escape(HERE), '*.json'))):
        d = _read(os.path.basename(p)[:-5])
        for s in d.get('styles', []): out[s['id']] = dict(s, family=d['family'])
    return out


@functools.lru_cache(1)
def recipes(): return _read('recipes')['recipes']


@functools.lru_cache(1)
def looks(): return _read('looks')


def _join(a, b):
    """b over a; tables inside are joined, everything else is replaced"""
    out = dict(a)
    for k, v in b.items(): out[k] = _join(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def recipe(id):
    r = recipes().get(id)
    if r is None: return None
    if 'like' in r: up = {k: v for k, v in recipe(r['like']).items() if k not in ('grade', 'lacks', 'about')}; r = _join(up, {k: v for k, v in r.items() if k != 'like'})
    return r


def _key(x): return re.sub(r'[^a-z0-9]+', '_', str(x).lower()).strip('_')


def find(words):
    """ids, the best first: an id or alias that is the words, then those that hold them all"""
    q = _key(words); L = []
    for id, s in styles().items():
        names = [id, _key(s['name'])] + [_key(a) for a in s['aka']]
        if q in names: L.append((0, id)); continue
        text = '_'.join(names + [_key(s['region']), _key(s['family'])] + [_key(b) for b in s['builds']])
        if all(w in text for w in q.split('_')): L.append((1, id))
    return [i for _, i in sorted(L, key=lambda x: x[0])]


class Style:
    def __init__(self, id, facts, rec): self.id, self.facts, self.recipe = id, facts, rec; self.grade, self.lacks = rec.get('grade', 'none'), rec.get('lacks', '')

    def p(self, k, default=None): v = self.recipe.get(k); return default if v is None else v

    def look(self, role):
        L = self.recipe.get('looks', {}); seen = role
        while role not in L:
            if role not in FALL: raise StyleError('%s: no look for %s' % (self.id, seen))
            role = FALL[role]
        return L[role]

    def names(self): return self.facts.get('name', self.id)


def get(name, folder='.'):
    """a style by id, name or alias, or a saved mix (a file that ends in .arch.json)"""
    if isinstance(name, Style): return name
    if str(name).endswith('.json'):
        p = os.path.join(folder, name)
        if not os.path.isfile(p): raise StyleError('style: no file %s' % name)
        with open(p, encoding='utf-8') as f: d = json.load(f)
        if d.get('arch_version') != 1 or 'mix' not in d: raise StyleError('style: %s is not a saved mix ("arch_version": 1 with "mix")' % name)
        return d
    q = _key(name); S_ = styles(); hits = [q] if q in S_ else [i for i in find(name) if q in [_key(S_[i]['name'])] + [_key(a) for a in S_[i]['aka']]]
    if not hits:
        near = find(name)[:6]; raise StyleError('style: no %r%s; lp build --styles lists them' % (name, '; near it: ' + ', '.join(near) if near else ''))
    if len(hits) > 1: raise StyleError('style: %r could be %s' % (name, ' or '.join(hits)))
    return Style(hits[0], S_[hits[0]], recipe(hits[0]) or {'grade': 'none', 'lacks': 'no recipe yet'})


# ------------------------------------------------------------------ colours and pictures
def rgb(h): return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))
def hexa(c): return '#%02x%02x%02x' % tuple(max(0, min(255, int(round(x)))) for x in c)
def mixed(a, b, t): return hexa([p + (q - p) * t for p, q in zip(rgb(a), rgb(b))])
def luma(h): c = rgb(h); return (.299 * c[0] + .587 * c[1] + .114 * c[2]) / 255


def dull(h, top=.74, most=.62):
    """a pigment as it looks outdoors in an old game: never brighter than `top`, never more saturated than `most`"""
    c = rgb(h); l = luma(h); m = max(c); s = (m - min(c)) / max(1.0, m)
    if s > most: c = [l * 255 + (x - l * 255) * most / s for x in c]
    k = min(1.0, top / max(1e-6, l)); return hexa([x * k for x in c])


MAIN = {'rubble_wall': 'stone', 'ashlar': 'stone', 'sandstone': 'sand_stone', 'brick': 'brick', 'mud_brick': 'mud', 'plaster': 'plaster', 'clay_tile': 'tile', 'shingle': 'shingle', 'slate': 'slate', 'thatch': 'thatch', 'sheet_metal': 'lead', 'boards': 'wood', 'logs': 'log',
        'flagstone': 'flag', 'cobble': 'cobble', 'trim_stone': 'stone', 'trim_timber': 'wood', 'lattice': 'wood', 'glazed_tile': 'glaze', 'glazed_bands': 'glaze', 'gold': 'metal', 'brass': 'metal', 'iron': 'metal', 'steel': 'metal', 'glass': 'glass', 'window_glass': 'glass', 'leather': 'leather', 'turf': 'turf', 'soil': 'soil', 'sand': 'sand',
        'rock_face': 'rock', 'paper_screen': 'paper', 'bone': 'bone', 'plain_weave': 'cloth', 'linen': 'cloth', 'wicker': 'withy', 'snow': 'snow', 'gravel': 'pebble', 'wood_painted': 'paint', 'wood_dark': 'finish', 'flush_boards': 'wood', 'lap_boards': 'paint', 'smooth_plaster': 'plaster', 'concrete': 'concrete', 'clear_glass': 'glass'}


def tone(motif, col):
    """the motif's own colours moved round another main one: its darks stay as dark beside it, its warm and cool stones as different"""
    m = scn_registry.MOTIFS.get(motif) or (scn_registry.load('materials') or scn_registry.MOTIFS.get(motif))
    if not m: raise StyleError('no motif %r%s' % (motif, scn_registry.broken()))
    C = m['colours']; k = MAIN.get(motif)
    if k not in C: return {}
    a, b = rgb(C[k]), rgb(col); out = {k: hexa(b)}
    for n, h in C.items():
        c = rgb(h)
        if n == k: continue
        if n.startswith(k + '_'): out[n] = hexa([y * z / max(1, x) if z <= x else 255 - (255 - y) * (255 - z) / max(1, 255 - x) for x, y, z in zip(a, b, c)])
        elif n in ('warm', 'cool'): out[n] = hexa([y + (z - x) * .6 for x, y, z in zip(a, b, c)])
    return out


def look(name, age=.5, palette=None):
    """'oak' as a wall or floor; 'timber:oak' and 'trim:limestone' on a trim sheet; 'boards:pine' ... another picture than its own. age 0 fresh .. 1 weathered. palette: [colour, share] draws every
    material of a build toward one tone"""
    kind, _, mat = name.rpartition(':'); D = looks(); row = D['materials'].get(mat)
    if row is None: raise StyleError('look: no material %r' % mat)
    motif, fresh, aged = row[:3]; how = D['kinds'].get(kind or motif)
    if how is None: raise StyleError('look: no kind %r' % (kind or motif))
    col = dull(mixed(fresh, aged, age), how.get('top', .7), how.get('most', .6))
    if palette: col = mixed(col, palette[0], palette[1])
    out = {'motif': how['motif'], 'tile_m': how.get('tile_m', 4.0), 'palette': dict(tone(how['motif'], col), **how.get('palette', {}))}; par = dict(how.get('params', {}), **(row[3] if len(row) > 3 and not kind else {}))
    if par: out['params'] = par
    if how['motif'] in ('trim_timber', 'trim_stone'): out['size'], out['bands'] = [256, 128], B if how['motif'] == 'trim_timber' else S
    for k in ('roughness', 'alpha'):
        if how.get(k): out[k] = how[k]
    return out

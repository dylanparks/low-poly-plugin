"""A building from a style: build(request) gives an ordinary species (lp scn renders, checks and exports it), put together from the shapes of str_shapes.py. Standard library only.

  {"build": "house", "style": "viking_hall", "size": "m", "storeys": 1, "wealth": 3, "climate": "cold_wet", "seed": 4, "name": "Sedge Hall"}
  build      the use: one of the style's "uses" (lp build --styles <id> prints them); left out: the first
  style      an id or alias of profiles/arch, a saved mix (*.arch.json), or left out with "mix" (str_mix.py)
  size       s, m, l, or [width, depth] in metres (width along X; the front looks to +Z)
  storeys    whole; limited to what the style has      wealth 1 poor .. 5 palace: materials, how many windows, ornament
  climate    one of CLIMATES: roof pitch and thickness, size of windows; a roof that can't work there is refused, with the reason
  seed       which of the allowed parts, and small changes of proportion; the same request always gives the same building
  set        {"roof": {"pitch": 40}}: over the recipe, for one building      looks {"roof": "slate"}: over its materials

MASSING. A form (FORMS) sets out blocks, bays, storeys, wings, towers and courts, and calls the same few makers for walls, frames, openings, roofs and trim. Five JOBS, each a table of the recipe, say how
they are made: structure (what holds it up), roof, openings, ornament, small (kiosks, chimneys, finials). In a mix each job belongs to a style of its own, so a part is always whole and from one style.
PLAY SCALE. Doors 1.4 m wide, storeys 2.7 m and more: larger than life, for a camera above. Real sizes are in the facts. "settings" (settings.py) says otherwise for another view.
FIRE. A chimney stands behind a hearth: K.hearth() says where one belongs, keeps that stretch of wall free of windows on every storey and hands it on as the species field "hearths" (arch_fields.py has its
       words): lp compose puts its fireplace there, under the stack. The recipe's small.hearth "open": a fire on the floor in the middle, as in old halls and round houses; no stack.
WAYS UP. str_ways.py finds a stair, a steep stair or a ladder for every upper floor and tells of it in "stairs" (arch_fields.py). structure.stair asks for a kind; structure.hall 1.5 opens a great hall to its roof, with a gallery so deep round it.
walk       what a site says to its towers and gate: {"at_m": height of the walk on the walls beside them, "doors": [degrees]}: a floor lies on that level and doors lead out
NODES. roof hides; upper (floors over the player, and what stands on them) hides, storey_2 on it, storey_3 on that; round an open space upper_n, _e, _s, _w hide one side each; door turns. One can walk in through "door" unless the form is solid (says so in the note).

  K = Kit(req, {job: Style}, folder)   .add(id, shape, role, **keys)   .wall .frame .roof ...   finished by K.species()"""
import difflib, functools, math, random, re

from lowpoly import fx, scenery, settings, str_far, str_geom as G, str_styles as A

JOBS = ('structure', 'roof', 'openings', 'ornament', 'small')
JOB_OF = {'wall': 'structure', 'upper': 'structure', 'inside': 'structure', 'foot': 'structure', 'timber': 'structure', 'post': 'structure', 'boards': 'structure', 'floor': 'structure', 'paving': 'structure', 'gable': 'structure',
          'roof': 'roof', 'dome': 'roof', 'hat': 'small', 'door': 'openings', 'pane': 'openings', 'screen': 'openings', 'trim': 'ornament', 'band': 'ornament', 'metal': 'small'}
CLIMATES = ('temperate_wet', 'temperate_dry', 'warm_dry', 'hot_dry', 'hot_wet', 'cold_wet', 'cold_dry', 'cold_snow', 'mountain_snow', 'mountain_cool', 'windy_coast', 'arctic', 'any')
SAYS = {'walk', 'build', 'style', 'mix', 'size', 'storeys', 'wealth', 'climate', 'seed', 'name', 'set', 'looks', 'age', 'palette', 'texts', 'stair', 'detail', 'settings'}
FORMS = {}
BANDS = {'timber': 'post', 'trim': 'course', 'band': None}
MOST = 8                                                                                       # materials a building may use (targets.json, scn_materials)


class BuildError(ValueError): pass


def form(name, about, solid=False, roofs=None):
    def on(fn): FORMS[name] = dict(make=fn, about=about, solid=solid, roofs=roofs); return fn          # roofs: the types set.roof.type may name; None: any it knows
    return on


def rect(w, d, x=0.0, z=0.0): return [[x - w / 2, z - d / 2], [x + w / 2, z - d / 2], [x + w / 2, z + d / 2], [x - w / 2, z + d / 2]]          # side 0 back, 1 right (+X), 2 front (+Z), 3 left


def ngon(n, r, turn=0.0, x=0.0, z=0.0): return [[x + r * math.cos(math.radians(turn + 360.0 * i / n)), z + r * math.sin(math.radians(turn + 360.0 * i / n))] for i in range(n)]


def side(P, i):
    """a side of a path: its first point, direction, the way out, length"""
    a, b = P[i], P[(i + 1) % len(P)]; l = math.dist(a, b); d = ((b[0] - a[0]) / l, (b[1] - a[1]) / l); s = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(P, P[1:] + P[:1])); o = -1 if s > 0 else 1; return a, d, (-d[1] * o, d[0] * o), l


def on_side(P, i, s, y, out=0.0): a, d, n, l = side(P, i); return [a[0] + d[0] * s + n[0] * out, y, a[1] + d[1] * s + n[1] * out]


def strip(kind, wide):
    """the narrowest strip of a trim sheet that covers a face this wide"""
    T = A.B if kind == 'timber' else A.S; L = sorted(((b - a) * 2, n) for n, (a, b) in T.items() if n not in ('carved', 'ends')); return next((n for h, n in L if h >= wide - 1e-6), None)


def needs(p, k):
    """how wide the widest face is that a piece shows in material k: its strip has to cover it"""
    s = p['shape']; z = p.get('size_m'); big = lambda v: max(v) if isinstance(v, list) else v or .2
    if k == 'ridge_material': return p.get('ridge_m', .2) * .84
    if k in ('rim', 'edge', 'end_material') and s in ('slab', 'roof'): return p.get('thick_m', .15) + .01
    if s == 'wall' and k == 'reveal': return p['thick_m'] + .02
    if s == 'bracket': return 99 if p.get('type') == 'tiers' else max(p.get('width_m', .2), p.get('bar_m', .2)) + .06
    if s == 'stairs' and k != 'material': return p.get('rise_m', 1)
    if k == 'cap': return p.get('width_m', .5) + .1
    if s == 'beam': w = big(z); return w * (.6 if p.get('sides', 4) > 4 else 1.0) + .005
    if s == 'post' and p.get('top', 1) < 1 and p.get('base', 'none') != 'none': return 99
    if s == 'post' and p.get('sides', 4) >= 8 and p.get('capital', 'none') in ('plate', 'cushion', 'flower', 'fork') and not p.get('trim'): return z * 1.78
    if s == 'post': n = p.get('sides', 4); f = 1.0 if n == 4 else math.tan(math.pi / n); return max(z * f * (1.72 if (p.get('base', 'none') != 'none' or p.get('capital', 'none') != 'none') and k in ('material', 'trim') and not (k == 'material' and p.get('trim')) else 1.0), p.get('capital_m', 0) * .8 if p.get('capital', 'none') != 'none' else 0)
    if s == 'profile': return max(math.dist(a, b) for a, b in zip(p['section'], p['section'][1:])) + .005
    if s == 'frame': return max(p.get('width_m', .15) + p.get('lip_m', .03), p.get('out_m', .05) + p.get('in_m', .05) + p.get('lip_m', .02)) + .005
    if s == 'stairs': return p.get('step_m', [.2, .3])[1] + .06 if k == 'material' else 0
    if s == 'slab' and k == 'material': return 99
    return 0


def inset(P, d):
    """a closed outline drawn in by d"""
    A = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(P, P[1:] + P[:1])); s = 1 if A > 0 else -1; out = []; N = len(P)
    for i in range(N):
        a, b, c = P[i - 1], P[i], P[(i + 1) % N]; u, v = (b[0] - a[0], b[1] - a[1]), (c[0] - b[0], c[1] - b[1]); lu, lv = math.hypot(*u), math.hypot(*v); m, n = (-u[1] / lu * s, u[0] / lu * s), (-v[1] / lv * s, v[0] / lv * s); k = 1 + m[0] * n[0] + m[1] * n[1]
        out.append([b[0] + d * (m[0] + n[0]) / k, b[1] + d * (m[1] + n[1]) / k])
    return out


def r4(v): return [r4(x) for x in v] if isinstance(v, (list, tuple)) else round(v, 4) if isinstance(v, float) else {k: r4(x) for k, x in v.items()} if isinstance(v, dict) else v


class Kit:
    def __init__(self, req, by, folder='.'):
        self.req, self.by, self.folder = req, by, folder; self.lead = by['structure']; self.seed = int(req.get('seed', 0)); self.R = random.Random('build/%s/%d' % (self.lead.id, self.seed)); self.pieces, self.nodes, self.notes = [], {}, []
        self.see = set(); self.up = None; self.asked = set(); self.ids, self.used, self.support, self.because = set(), {}, {}, {}; self.wealth = req.get('wealth', self.main('wealth', 3)); self.climate = req.get('climate') or self.lead.facts.get('climate', 'any'); self.age = req.get('age', .5); self.cls = None; self.hearths = {}; self.settings = settings.of(req, folder); self.stairs, self.storeys, self.open, self.no_way = {}, {}, {}, {}

    # ---------------------------------------------------------- reading the recipe
    def main(self, k, d=None): v = self.by['structure'].recipe.get(k); return d if v is None else v

    def g(self, job, k, d=None):
        """a word of a job: the request's own "set" first, then the style that has the job"""
        self.asked.add((job, k)); v = (self.req.get('set') or {}).get(job, {}).get(k)
        if v is None: v = self.by[job].recipe.get(job, {}).get(k)
        if isinstance(v, dict) and v.get('pick'): v = v['pick'][random.Random('%s/%s/%d' % (job, k, self.seed)).randrange(len(v['pick']))]
        return d if v is None else v

    def mat(self, role, band=None):
        """the material's name in the species, with its band"""
        n = (self.req.get('looks') or {}).get(role) or self.by[JOB_OF[role]].look(role)
        if role in ('timber', 'post') and ':' not in n: n = 'timber:' + n
        if role == 'trim' and ':' not in n: n = 'trim:' + n
        kind, _, m = n.rpartition(':'); name = m if not kind else '%s_%s' % (m, {'timber': 'beams', 'trim': 'trim'}.get(kind, kind)); self.used[name] = n
        if kind not in ('timber', 'trim'): return name
        if isinstance(band, float): band = strip(kind, band) or 'beam' if kind == 'timber' else strip(kind, band) or 'course'
        return '%s/%s' % (name, band or BANDS[kind])

    def wide(self, ref, w):
        """the same strip, or a wider one, or the plain stone or wood"""
        name, _, band = ref.partition('/'); kind, _, m = self.used[name].rpartition(':'); T = A.B if kind == 'timber' else A.S
        if band in T and (T[band][1] - T[band][0]) * 2 >= w: return ref
        band = strip(kind, w)
        if band: return '%s/%s' % (name, band)
        self.used[m] = m; return m

    def add(self, id, shape, look=None, band=None, **k):
        i, n = id, 2
        while i in self.ids: i = '%s%d' % (id, n); n += 1
        self.ids.add(i); p = {'id': i, 'shape': shape}
        if look: p['material'] = self.mat(look, band)
        for a, v in k.items():
            if v is None: continue
            p[a] = self.mat(*(v if isinstance(v, tuple) else (v,))) if a in MATS and (isinstance(v, tuple) or v in JOB_OF) else r4(v)
        lean = next((q.get('thick_m', 0) - q.get('top_thick_m', q.get('thick_m', 0)) for q in self.pieces if q['id'] == p.get('of')), 0) if shape == 'frame' else 0
        for a in MATS & set(p):
            if isinstance(p[a], str) and '/' in p[a]: p[a] = self.wide(p[a], needs(p, a) + lean)
        if shape == 'slab' and 'inside' in p: self.bear(p)
        if p.get('node') and p['node'] not in self.nodes: self.nodes[p['node']] = dict(NODES.get(p['node'], {}))
        for o in p.get('openings', []):
            if o.get('head') == 'horseshoe' and G.rise_of('horseshoe', o['size_m'][0]) > o['size_m'][1]: o['head'], o['rise_m'] = 'pointed', r4(min(o['size_m'][1] - .02, o['size_m'][0] * .62)); self.told('%s: a horseshoe %.1f m wide does not fit its height; pointed there' % (id, o['size_m'][0]))
            if o.get('over') and o['over'] not in self.nodes: self.nodes[o['over']] = dict(NODES.get(o['over'], {'hide': True}))
        if shape == 'leaf' and p.get('panes') is None and PANES.get(self.used.get(p.get('material'), '').rpartition(':')[0]):
            w = PANES[self.used[p['material']].rpartition(':')[0]]; o = next((o for q in self.pieces if q['id'] == p.get('of') for o in q.get('openings', []) if o['id'] == p.get('opening')), None)
            if o and o.get('size_m'): p['panes'] = [max(1, int(round(o['size_m'][0] / w))), max(1, int(round(o['size_m'][1] / w / 1.15)))]
        self.pieces.append(p); return i

    def told(self, t):
        if t not in self.notes: self.notes.append(t)

    def bear(self, p, by=.11):
        """a floor between walls: its edge lies in the wall, as the ends of its beams do"""
        w = next(x for x in self.pieces if x['id'] == p['inside']); y = p['level_m'] - .012; t = w['thick_m'] - (w['thick_m'] - w.get('top_thick_m', w['thick_m'])) * max(0.0, min(1.0, y / w['height_m'])); d = t - min(by, t * .45); del p['inside'], p['level_m']; a = w.get('at', [0, 0, 0]); p['at'] = r4([a[0], a[1] + y, a[2]]); p.update({'holes': r4([[[x - a[0], z - a[2]] for x, z in h] for h in p['holes']])} if p.get('holes') and (a[0] or a[2]) else {}); p.setdefault('rests_on', [w['id']]); p.setdefault('role', 'floor')
        if w.get('round_m'): p['round_m'], p['sides'] = r4(w['round_m'] - d), w.get('sides', 12)
        else: p['path'] = r4(inset(w['path'], d))

    # ---------------------------------------------------------- parts
    def storey(self, d=2.9): return self.settings.storey(max(2.65, self.g('structure', 'storey', d)))

    def bays(self, L, want=None):
        n = max(1, int(round(L / (want or self.g('structure', 'bay', 2.6))))); return n, L / n

    def window(self):
        w = dict({'size': [.9, 1.2], 'head': 'flat', 'sill': 1.0}, **self.g('openings', 'win', {})); k = {'hot_dry': .8, 'cold_snow': .85, 'mountain_snow': .85, 'arctic': .7, 'cold_dry': .85, 'cold_wet': .9}.get(self.climate, 1.0) if self.climate != self.lead.facts.get('climate') else 1.0
        w['size'] = [w['size'][0] * k, w['size'][1] * k]; return self.settings.window(w)

    def door_size(self): d = dict({'size': [1.4, 2.35], 'head': 'flat'}, **self.g('openings', 'door', {})); d['size'] = self.settings.door([max(1.3, d['size'][0]), max(2.2, d['size'][1])]); return d

    def openings(self, P, level, h, sides, fill=None, door=None, skip=(), over=None, win=None, t=.4, margin=0.0):
        """windows bay by bay, one table for a storey. door: (side, bay or None for the middle)"""
        fill = self.g('openings', 'fill', .6) if fill is None else fill; fill = min(1.0, fill * (1 + .12 * (self.wealth - 3))); w = win or self.window(); D = self.door_size(); out = []; high = w['size'][1]; sill = min(w['sill'], h - high - .35)
        for s in sides:
            a, d, n, L = side(P, s); nb, bw = self.bays(L - 2 * margin); db = None
            if door and door[0] == s:
                db = nb // 2 if door[1] is None else door[1] % nb; ww, hh = D['size']; ww = min(ww, L - 2 * t - .3); c = margin + bw * (db + .5); c = L / 2 if door[1] is None and nb % 2 == 0 and self.g('openings', 'door_middle', nb < 4 or bool(self.g('ornament', 'portal'))) else c
                o = {'id': 'door', 'side': s, 'at_m': c - ww / 2, 'size_m': [ww, min(hh, h - .25)], 'sill_m': level, 'head': D['head'], 'rise_m': D.get('rise'), 'arc': D.get('arc', 4)}; out.append({k: v for k, v in o.items() if v is not None}); span = (c - ww / 2 - .35, c + ww / 2 + .35)
            for b in range(nb):
                c = margin + bw * (b + .5)
                if (s, b) in skip or w['size'][0] > bw - .35 or sill < .2: continue
                if db is not None and span[0] < c + w['size'][0] / 2 and span[1] > c - w['size'][0] / 2: continue
                if any(q == s and lo - .1 < c + w['size'][0] / 2 and hi + .1 > c - w['size'][0] / 2 for q, lo, hi in getattr(self, 'avoid', ())): continue
                if random.Random('%d/%d/%d/%.1f' % (self.seed, s, b, level)).random() > fill: continue
                if c - w['size'][0] / 2 < t + .12 or c + w['size'][0] / 2 > L - t - .12: continue
                o = {'id': 'win', 'side': s, 'at_m': c - w['size'][0] / 2 + .001 * round(level / 2.5), 'size_m': w['size'], 'sill_m': level + sill, 'head': w['head'], 'rise_m': w.get('rise'), 'arc': w.get('arc', 4), 'splay_m': w.get('splay')}; out.append({k: v for k, v in o.items() if v is not None})
        return out

    def dress(self, of, ops, node=None, P=None, y=0.0, t=.4, door=True):
        """what fills and frames the openings of a wall: panes, a frame or a lintel, the door on its hinge"""
        wins = [o for o in ops if o['id'] == 'win']; doors = [o for o in ops if o['id'] == 'door']; how = self.g('ornament', 'frame', 'lintel'); fr = self.g('ornament', 'frame_of', 'timber'); fb = {'timber': 'rail', 'trim': 'ledge'}[fr]; pane = self.g('openings', 'pane', 'pane')
        if wins and pane != 'none': self.add('panes', 'leaf', pane, of=of, opening='win', back_m=min(.2, t * .5), edges=False, node=node)
        fw = self.g('ornament', 'frame_m', .13)
        if wins and (how == 'full' and len(wins) <= 10 or wins[0].get('head', 'flat') not in ('flat',) and how != 'none' and len(wins) <= 8): self.add('frames', 'frame', fr, fb, of=of, opening='win', width_m=fw, lip_m=.03, out_m=.05, in_m=.08, node=node)
        elif wins and how != 'none' and P:
            for o in wins[:16]:
                w, h = o['size_m']; s0, s1 = o['at_m'] - .14, o['at_m'] + w + .14
                for yy in (o['sill_m'] - .05,) + ((o['sill_m'] + h + .06,) if o.get('head', 'flat') == 'flat' else ()): self.add('bar', 'beam', fr, fb, **{'from': on_side(P, o['side'], s0, y + yy, .0), 'to': on_side(P, o['side'], s1, y + yy, .0)}, size_m=[.14, .13], node=node, rests_on=[of], role='trim')
        if doors:
            self.add('jambs', 'frame', fr, 'post' if fr == 'timber' else 'ledge', of=of, opening='door', width_m=max(.18, fw), out_m=.07, node=node)
            if door and P:
                o = doors[0]; w, h = o['size_m']; b = .14; a = on_side(P, o['side'], o['at_m'], y, -b); n = 'door'; self.nodes.setdefault(n, {}); _, d, out, _ = side(P, o['side'])
                self.add('leaf', 'leaf', 'door', of=of, opening='door', back_m=b, thick_m=.07, node=n, edge=None); self.nodes[n] = {'move': 'turn', 'pivot': r4(a), 'axis': [0, 1, 0], 'range': [0, 105], 'state': 0, 'about': 'the way in'}; self.hinge = (o, P, y)

    def steps(self, P, s, at, level, w):
        """up to a door whose sill is `level` over the ground"""
        n = int(math.ceil(level / .26 - 1e-6)) - 1
        for i in range(n):
            h = level * (n - i) / (n + 1.0); a, d, o, _ = side(P, s); run = .34; self.add('step', 'beam', 'trim', 'course', **{'from': on_side(P, s, at - w / 2 - .12 * (i + 1), h / 2 - .06, run * (i + .5) + .04), 'to': on_side(P, s, at + w / 2 + .12 * (i + 1), h / 2 - .06, run * (i + .5) + .04)}, size_m=[run + .1, h + .12], role='foot', rests_on=['ground'])

    def footing(self, over, h=None): h = self.g('structure', 'foot_m', .35) if h is None else h; return self.add('foot', 'foundation', 'foot', over=over, height_m=h, out_m=.07, flare_m=.12, columns=int(math.ceil(self.longest(over) / 5)) if self.longest(over) > 10 else None) if h else None

    def timbers(self, P, y, h, ops, on, node=None, pattern=None):
        """a drawn frame on the faces of a storey: posts at the bays, a rail above and below, braces in blind bays"""
        pat = pattern or self.g('structure', 'pattern', 'brace'); t = self.g('structure', 'post_m', .2); corners = [[p[0], p[1]] for p in P]; pts = []
        cx, cz = sum(p[0] for p in P) / len(P), sum(p[1] for p in P) / len(P); q = t / 2 - .055
        pts += [[p[0] - math.copysign(q, p[0] - cx), y, p[1] - math.copysign(q, p[1] - cz)] for p in corners]
        for s in range(len(P)):
            a, d, n, L = side(P, s); nb, bw = self.bays(L); O = [o for o in ops if o['side'] == s]; clear = lambda x, e=.12: all(not (o['at_m'] - e - .06 < x + t / 2 and x - t / 2 < o['at_m'] + o['size_m'][0] + e + .06) for o in O)
            where = [bw * b for b in range(1, nb)]
            if pat == 'close': where = [L * i / (nb * 3.0) for i in range(1, nb * 3)]
            pts += [on_side(P, s, x, y, -q) for x in where if clear(x)]
            for yy, e in ((y + .1, 0.0), (y + h - .115, 0.0)):
                door = [o for o in O if o['id'] == 'door'] if yy < y + h / 2 else []; runs = [(.02, L - .02)] if not door else [(.02, door[0]['at_m'] - .17), (door[0]['at_m'] + door[0]['size_m'][0] + .17, L - .02)]
                for u, v in runs: self.add('rail', 'beam', 'timber', 'post', end_material=('timber', 'ends'), **{'from': on_side(P, s, u, yy, -.03), 'to': on_side(P, s, v, yy, -.03)}, size_m=[.2, .2], node=node, rests_on=[on], role='trim')
            for b in range(nb):
                u, v = bw * b, bw * (b + 1); has = [o for o in O if o['at_m'] < v and o['at_m'] + o['size_m'][0] > u]; ends = b in (0, nb - 1)
                if has and has[0]['id'] == 'door' or pat in ('plain', 'close') and not (ends and pat == 'close'): continue
                lo, hi = y + .18, (y + has[0]['sill_m'] - .16 if has else y + h - .2)
                if hi - lo < .45 or has and pat != 'rich': continue
                e = t / 2; ends_ = [(u + e, lo, v - e, hi)] if (b + s) % 2 else [(u + e, hi, v - e, lo)]
                if pat == 'rich' or (pat == 'cross' and not has): ends_ = [(u + e, lo, v - e, hi), (u + e, hi, v - e, lo)]
                for i, (s0, y0, s1, y1) in enumerate(ends_): self.add('brace', 'beam', 'timber', 'post', **{'from': on_side(P, s, s0, y0, -.045 - .012 * i), 'to': on_side(P, s, s1, y1, -.045 - .012 * i)}, size_m=[.15, .15], up=[n[0], 0, n[1]], caps='none', node=node, rests_on=[on], role='trim')
        self.add('posts', 'post', 'timber', 'post', points=pts, size_m=t, height_m=h - .012, node=node, rests_on=[on])

    def gable_frame(self, P, y, pitch, node, ridge_x, on):
        """raking timbers, a king post and a collar on the two gables"""
        for s in ((1, 3) if ridge_x else (0, 2)):
            a, d, n, L = side(P, s); rise = math.tan(math.radians(pitch)) * L / 2; c = math.cos(math.radians(pitch)); drop = .13 / c
            if any(q == s for q, lo, hi in getattr(self, 'avoid', ())): continue                # a chimney stands before it
            for u, v in ((0.0, L / 2), (L, L / 2)): self.add('rake', 'beam', 'timber', 'post', **{'from': on_side(P, s, u, y - drop + .08, -.08), 'to': on_side(P, s, v, y + rise - drop + .02, -.08)}, size_m=[.17, .22], up=[n[0], 0, n[1]], node=node, rests_on=[on], role='trim')
            if .6 < rise <= 1.8: self.add('king', 'beam', 'timber', 'post', **{'from': on_side(P, s, L / 2, y - .06, -.05), 'to': on_side(P, s, L / 2, y + rise - .25, -.05)}, size_m=[.16, .15], up=[n[0], 0, n[1]], node=node, rests_on=[on], role='trim')
            if rise > 1.8:
                yy = y + rise * .42; half = L / 2 * (1 - .42) - .02
                self.add('collar', 'beam', 'timber', 'post', **{'from': on_side(P, s, L / 2 - half, yy, -.055), 'to': on_side(P, s, L / 2 + half, yy, -.055)}, size_m=[.16, .16], node=node, rests_on=[on], role='trim'); self.add('king', 'beam', 'timber', 'post', **{'from': on_side(P, s, L / 2, yy + .08, -.05), 'to': on_side(P, s, L / 2, y + rise - .3, -.05)}, size_m=[.16, .15], up=[n[0], 0, n[1]], node=node, rests_on=[on], role='trim')

    def pitch(self):
        p = self.g('roof', 'pitch', 45); home = self.by['roof'].facts.get('climate'); c = self.climate
        if c in ('cold_snow', 'mountain_snow') and home != c and 12 < p < 40: p = min(52, p + 12)
        return p

    def roof(self, over=None, y=None, rec=None, ridge='long', node='roof', kind=None, **k):
        """the style's roof over a wall, or over a rectangle at a height"""
        t = kind or self.g('roof', 'type', 'gable'); e = self.g('roof', 'eave', .45); p = self.pitch(); th = self.g('roof', 'thick', .14); w = rec[2] - rec[0] if rec else None
        q = dict(type=t, pitch_deg=p, eave_m=e, verge_m=self.g('roof', 'verge', .35), thick_m=th, ridge=ridge, node=node, gable='gable', edge=self.edge(), soffit=None)
        for a, b in (('sag', 'sag_m'), ('lift', 'lift_m'), ('rolls', 'rolls'), ('roll', 'roll_m'), ('curve', 'curve_deg'), ('curl', 'curl_m'), ('skirt', 'skirt_m'), ('skirt_deg', 'skirt_deg'), ('break', 'break_at'), ('end_at', 'end_at'), ('ridge', 'ridge_m'), ('bands', 'bands'), ('columns', 'columns'), ('caps', 'caps')):
            v = self.g('roof', a)
            if v is not None: q[b] = v
        if self.settings.under() != 'soffit' and (q.get('curve_deg') or 0) <= 0: q['under'], q['soffit'] = self.settings.under(), 'boards'
        if q.get('ridge_m'): q['ridge_material'] = self.g('roof', 'ridge_of', 'timber')
        if self.climate in ('cold_snow', 'mountain_snow') and th < .2 and self.by['roof'].facts.get('climate') != self.climate: q['thick_m'] = .2
        q.update(k)
        if over:
            v = next(x for x in self.pieces if x['id'] == over); b = v['thick_m'] - v.get('top_thick_m', v['thick_m'])
            if b > .02 and len(v.get('path', ())) == 4: P = inset(v['path'], b); a = v.get('at', [0, 0, 0]); xs, zs = sorted(p_[0] for p_ in P), sorted(p_[1] for p_ in P); q['rect'], q['at'], q['rests_on'] = [xs[0], zs[0], xs[-1], zs[-1]], [a[0], a[1] + v['height_m'], a[2]], [over]; q['eave_m'], q['verge_m'] = max(e, b + .15), max(q['verge_m'], b + .1)    # the wall leans in: the roof lies on its top, not on its foot
            else: q['over'] = over
            if t in ('gable', 'half_hip', 'hip') and q['thick_m'] >= .25 and len(v.get('path', ())) == 4 and v['thick_m'] >= .35: self.plates(v, b, p - (q.get('curve_deg') or 0) / 2, q, over)
        else: q['rect'], q['at'] = rec, [0, y, 0]
        return self.add('roof', 'roof', 'roof', **q)

    def plates(self, v, b, p, q, over):
        """wall plates: a thick wall's top is level and the roof on it slopes, so a sloping roof touches only the wall's outer edge; the plate carries the rafter feet"""
        P = inset(v['path'], b); a = v.get('at', [0, 0, 0]); xs, zs = sorted(p_[0] for p_ in P), sorted(p_[1] for p_ in P); x0, x1, z0, z1 = xs[0], xs[-1], zs[0], zs[-1]; h = .2 * math.tan(math.radians(p)) + .05; y = a[1] + v['height_m'] + h / 2 - .03; e = v['thick_m'] - b + .02
        along = q['ridge'] if q['ridge'] in 'xz' else 'x' if x1 - x0 >= z1 - z0 else 'z'
        for s in (0, 1):
            c = (z0 + .2, z1 - .2)[s] if along == 'x' else (x0 + .2, x1 - .2)[s]; A, B = ([x0 + e, y, c], [x1 - e, y, c]) if along == 'x' else ([c, y, z0 + e], [c, y, z1 - e])
            self.add('plate', 'beam', 'timber', 'post', **{'from': [A[0] + a[0], A[1], A[2] + a[2]], 'to': [B[0] + a[0], B[1], B[2] + a[2]]}, size_m=[.18, h], node=q['node'], rests_on=[over], role='beam')
        q['rests_on'] = list(q.get('rests_on') or [over]) + self.ids_of('plate')

    def ids_of(self, id): return [p['id'] for p in self.pieces if p['id'].rstrip('0123456789') == id]

    def edge(self):
        e = self.g('roof', 'edge', 'timber'); return None if e == 'none' else (None if self.g('roof', 'thick', .14) > .4 else (e, float(self.g('roof', 'thick', .14)) + (.08 if self.climate in ('cold_snow', 'mountain_snow') else 0.0) + .01)) if e in ('timber', 'trim') else e

    def flat(self, over, P, H, t, node='roof', crest=None, parapet=None, holes=None):
        """a flat roof behind the wall's own upper edge (the wall is built `parapet` higher)"""
        self.add('deck', 'slab', 'roof', inside=over, level_m=H, thick_m=.24, under='boards', node=node, role='floor', holes=holes); self.support['deck'] = {'material': 'oak'}

    def chimney(self, x, z, top, w=1.2, y=-.3, cuts=()):
        """cuts: [(height, node)]: from there up it hides with that node, as the floors and the roof it stands beside do"""
        if self.g('small', 'chimney') in (None, 'none'): return
        m = self.g('small', 'chimney_of', 'foot'); cuts = [c for c in cuts if y + .5 < c[0] < top - .5]
        if cuts:
            h = cuts[0][0]; a = self.add('stack', 'wall', m, path=rect(w, w, x + .023, z + .031), height_m=h, thick_m=.46, foot_m=y)
            for (h, node), (e, _) in zip(cuts, list(cuts[1:]) + [(top, None)]): a = self.add('stack_up', 'wall', m, over=a, height_m=round(e - h, 4), thick_m=.46, node=node)
            self.add('stack_cap', 'profile', m, over=a, node=node, section=[[0, e - h - .32], [.09, e - h - .24], [.09, e - h - .06], [-.02, e - h - .06]]); return
        self.add('stack', 'wall', self.g('small', 'chimney_of', 'foot'), path=rect(w, w, x + .023, z + .031), height_m=top, thick_m=.42, foot_m=y); self.add('stack_cap', 'profile', self.g('small', 'chimney_of', 'foot'), over='stack' if 'stack2' not in self.ids else 'stack2', section=[[0, top - .32], [.09, top - .24], [.09, top - .06], [-.02, top - .06]])

    def hearth(self, wall, at, width=1.9, flue=None, drawn=False):
        """a place for a fire: a wall's letter (or None: open, on the floor), a point on the floor at the wall's room face, how much of the wall is free. flue: (piece, x, z, w, d, top)"""
        t = {'W': 90, 'E': 270, 'N': 0, 'S': 180, None: 0}[wall]; h = r4({'role': 'hearth' if wall else 'floor_hearth', 'at': [float(x) for x in at], 'turn': t, 'wall': wall, 'width_m': float(width), 'drawn': drawn, 'flue': {'piece': flue[0], 'at': [flue[1], flue[2]], 'size_m': [flue[3], flue[4]], 'top_m': flue[5]} if flue else None})
        self.hearths['hearth%d' % (len(self.hearths) + 1)] = h; return h

    def level(self, i, y, side=None):
        """the node of storey i, whose floor is at y: None for the ground floor, "upper" for the first over it, "storey_2" on that, "storey_3" on "storey_2": what hides one hides those over it. side: "n" "e" "s" "w", a node for that side of an open space alone"""
        up = lambda k: None if k < 1 else 'upper' if k == 1 else 'storey_%d' % k; n = up(i); s = self.storeys.setdefault(str(i), {'floor_m': r4(float(y)), 'node': n})
        for k in range(1, i + 1):
            if up(k) not in self.nodes: self.nodes[up(k)] = dict(NODES['upper'], **({'parent': up(k - 1)} if k > 1 else {}), about='floor %d and all over it' % k)
        if side and n: m = '%s_%s' % (n, side); self.nodes.setdefault(m, dict(NODES['upper'], parent=n, about='its %s side' % {'n': 'north', 'e': 'east', 's': 'south', 'w': 'west'}[side])); s.setdefault('sides', {})[side.upper()] = m; return m
        return n

    def way(self, kind, a, b, foot, foot_turn, head, head_turn, width, climb, piece, well=None, node=None, outside=False):
        """tells of a way up (arch_fields.py, "stairs")"""
        self.stairs['stair%d' % (len(self.stairs) + 1)] = r4({'kind': kind, 'outside': outside, 'from': a, 'to': b, 'foot': [float(x) for x in foot], 'foot_turn': foot_turn, 'head': [float(x) for x in head], 'head_turn': head_turn, 'width_m': float(width), 'climbable': bool(climb), 'piece': piece, 'well': well, 'node': node})

    def tall(self, id, kind, rect, a, b, sky=False): self.open[id] = r4({'kind': kind, 'rect': [float(x) for x in rect], 'from_m': float(a), 'to_m': float(b), 'sky': sky})          # a space open through storeys or to the roof

    def finial(self, x, y, z, h=.8, s=.12, node='roof', on=None): self.add('tip', 'post', 'metal', at=[x, y - .25, z], height_m=h + .2, size_m=max(.15, s), top=.25, sides=5, node=node, rests_on=[on] if on else None)

    def merlons(self, c, L):
        """battlements for a run of L metres: a long run has broader ones, 1.5 m from one to the next, or they cost more than the building under them (16 triangles each, a stepped one 24)"""
        c = dict({'type': 'square', 'merlon_m': [.7, .6], 'gap_m': .55}, **(c or {})); (w, h), g = c['merlon_m'], c['gap_m']; k = max(1.0, min(1.6, 1.5 / (w + g))) if L > 10 else 1.0; return dict(c, merlon_m=[w * k, h * min(1.15, k)], gap_m=g * k)

    def longest(self, id): P = next((p for p in self.pieces if p['id'] == id), {}).get('path') or []; return max([math.dist(a, b) for a, b in zip(P, P[1:])], default=0)

    def round_of(self, id):
        """how long the way round a wall is"""
        p = next((p for p in self.pieces if p['id'] == id), {}); P = p.get('path'); return 6.3 * p['round_m'] if p.get('round_m') else sum(math.dist(a, b) for a, b in zip(P, P[1:] + P[:1])) if P else 0.0

    def crest(self, over, h=.45, t=.34, inset=.0, node=None, role='wall', sides=None):
        c = self.g('ornament', 'crest'); c = {'type': c} if isinstance(c, str) else c
        return self.add('parapet', 'battlement', role, over=over, inset_m=inset, height_m=h, thick_m=t, crest=self.merlons(c, self.round_of(over)) if c else None, node=node, on_sides=sides)

    def cornice(self, over, y, out=.12, h=.24, role='trim', node=None, root=.01):
        p = next((p for p in self.pieces if p['id'] == over), {}); lean = max(0.0, p.get('thick_m', 0) - p.get('top_thick_m', p.get('thick_m', 0))) if root == .01 else 0; root += lean      # a wall that leans in has left the cornice by so much
        return self.add('cornice', 'profile', role, 'cap' if role == 'trim' else None, over=over, section=[[-root, y - h], [out * .5, y - h * .6], [out, y - h * .45], [out, y], [-root, y - .02 * (lean > 0)]], node=node)      # root: how far it is built into the wall, which is what holds it

    def kiosk(self, x, z, y, r=1.0, h=1.7, node='roof', on=None):
        """an open lantern of posts under a small dome: chhatri, belvedere, lamp room"""
        k = dict({'dome': 'dome', 'posts': 4}, **self.g('small', 'kiosk', {})); n = k['posts']; q = r * .82
        pts = ngon(n, q, 45 if n == 4 else 0); self.add('kiosk_foot', 'slab', 'trim', 'course', round_m=r * 1.12, sides=8 if n > 4 else 8, thick_m=.2, at=[x, y + .16, z], bottom=True, node=node, rests_on=[on] if on else None, role='floor')
        self.add('kiosk_posts', 'post', 'trim', 'course', at=[x, y + .16, z], points=pts, height_m=h, size_m=max(.16, r * .2), node=node, sides=4 if n == 4 else 6, rests_on=[self.last('kiosk_foot')])
        d = self.add('kiosk_eave', 'roof', 'dome', type='cone', at=[x, y + .16 + h, z], radius_m=r * .98, sides=8, pitch_deg=20, height_m=.25, eave_m=r * .35, thick_m=.1, node=node, rests_on=[self.last('kiosk_posts')], under='full', role='floor'); self.no_way[d] = 'the roof of an open lantern'
        if k['dome'] == 'hat': self.add('kiosk_dome', 'roof', 'dome', type='cone', at=[x, y + h + .2, z], radius_m=r * .95, sides=8, pitch_deg=k.get('pitch', 55), eave_m=.1, thick_m=.1, node=node, rests_on=[d]); top = y + h + .3 + r * .95 * math.tan(math.radians(k.get('pitch', 55)))
        else: hh = r * (1.35 if k['dome'] == 'onion' else .95); self.add('kiosk_dome', 'roof', 'dome', type=k['dome'], at=[x, y + h + .3, z], radius_m=r * .8, sides=8, height_m=hh, drum_m=.16, eave_m=0, thick_m=.12, node=node, rests_on=[d]); top = y + h + .46 + hh
        self.finial(x, top, z, .5, .17, node, self.last('kiosk_dome'))

    def last(self, id): L = [p['id'] for p in self.pieces if re.fullmatch(re.escape(id) + r'\d*', p['id'])]; return L[-1]

    def dome(self, x, z, y, r, node='roof', on=None, sides=16, drum=None, kind=None, h=None, windows=0, tip=True):
        """a drum, the dome on it, a finial. windows: arched openings round the drum"""
        kind = kind or self.g('roof', 'dome', 'dome'); drum = self.g('roof', 'drum', .5) * r if drum is None else drum; h = h or r * self.g('roof', 'dome_h', .95)
        if drum > .3:
            ops = [{'id': 'eye', 'at_deg': 360.0 * (i + .5) / windows, 'size_m': [min(.9, r * .3), drum * .62], 'sill_m': drum * .2, 'head': 'round', 'arc': 4} for i in range(windows)]; R = r / math.cos(math.pi / sides)
            d = self.add('drum', 'wall', self.g('roof', 'drum_of', 'wall'), round_m=r, sides=sides, height_m=drum, thick_m=max(.19, min(r * .4, .5)) if r < 2 else max(.5, r * .24), at=[x, y, z], openings=ops, node=node, rests_on=[on] if on else None, bottom=True)
            if windows: self.add('drum_panes', 'leaf', self.g('openings', 'pane', 'pane') if self.g('openings', 'pane', 'pane') != 'none' else 'pane', of=d, back_m=.2, edges=False, node=node)
            if self.g('ornament', 'band'): self.add('drum_band', 'profile', 'band', over=d, section=[[.03, drum - .5], [.05, drum - .48], [.05, drum - .12], [.03, drum - .1]] if drum > .9 else [[.03, .08], [.05, .1], [.05, drum - .12], [.03, drum - .1]], node=node)
            if drum > .3 and self.g('roof', 'step', True) and FAMILY.get(self.stuff_of('dome')) in ('plaster', 'stone', None): r = r * .82; self.support['dome*'] = {'material': 'brick'}    # the ring it steps back on takes its push
        else: d, drum = on, 0.0
        self.add('dome', 'roof', 'dome', type=kind, at=[x, y + drum - .01, z], radius_m=r, sides=sides, height_m=h, eave_m=.12, thick_m=max(.14, r * .075), bands=self.g('roof', 'bands', 4), rib_m=self.g('roof', 'rib', 0), node=node, rests_on=[d] if d else None); top = y + drum + h
        if tip: self.finial(x, top, z, max(.6, r * .3), max(.1, r * .05), node, self.last('dome'))
        return top

    def stuff_of(self, role):
        n = (self.req.get('looks') or {}).get(role) or self.by[JOB_OF[role]].look(role); k, _, m = n.rpartition(':'); return k or A.looks()['materials'][m][0]

    def arcade(self, L, want=None, corner=None):
        """how many arches fit a length: [(at, width)], pier"""
        a = dict({'head': 'round', 'span': 2.4, 'pier': .55, 'h': 2.7}, **self.g('openings', 'arcade', {})); p = a['pier']; c = corner or p; n = max(1, int(round((L - 2 * c + p) / ((want or a['span']) + p)))); n = max(n, int(math.ceil((L - 2 * c + p) / (getattr(self, 'widest', 99) + p) - 1e-6))); w = (L - 2 * c - (n - 1) * p) / n; return a, [(c + i * (w + p), w) for i in range(n)]

    def arches(self, sides, L_of, h, y0=0.0, skip=()):
        out = []
        for s in sides:
            a, runs = self.arcade(L_of(s))
            for i, (x, w) in enumerate(runs):
                if (s, i) in skip: continue
                r = a.get('rise'); r = None if r is None else r * w; q = {'id': 'arch', 'side': s, 'at_m': x, 'size_m': [w, h], 'sill_m': y0, 'head': a['head'], 'rise_m': r, 'arc': a.get('arc', 6), 'socket': 'arch', 'foils': a.get('foils')}; out.append({k: v for k, v in q.items() if v is not None})
        return out

    # ---------------------------------------------------------- the end
    def apart(self):
        """openings of a wall that would lie exactly over each other get a millimetre between them; one that reaches into a corner moves off it"""
        for p in self.pieces:
            seen = set(); Q = p.get('path') or ()
            for o in p.get('openings', []):
                if p['shape'] == 'wall' and len(Q) == 4 and p.get('closed', True) and 'at_m' in o:                # off the corners: a wall is as thick there as its neighbour
                    a, b = Q[o['side']], Q[(o['side'] + 1) % 4]; L = math.dist(a, b); lo = p['thick_m'] + .06
                    if L - 2 * lo > o['size_m'][0]: o['at_m'] = round(max(lo, min(L - lo - o['size_m'][0], o['at_m'])), 4)
                while 'at_m' in o and (o.get('side'), round(o['at_m'], 4), o['size_m'][0]) in seen: o['at_m'] = round(o['at_m'] + .001, 4)
                if 'at_m' in o: seen.add((o.get('side'), round(o['at_m'], 4), o['size_m'][0]))

    def species(self, use):
        self.apart()
        ref = {str(p[a]).split('/')[0] for p in self.pieces for a in MATS if a in p}; self.used = {n: v for n, v in self.used.items() if n in ref}
        self.fold(); name = self.req.get('name') or self.title(use); pal = self.req.get('palette')
        d = {'scn_version': 1, 'name': name, 'kind': 'building', 'class': self.cls or 'house', 'materials': {n: A.look(v, self.age, pal) for n, v in sorted(self.used.items())}}
        self.nodes = {n: v for n, v in self.nodes.items() if v.get('move') or n in self.worn()}
        top = max(((int(i), s['node']) for i, s in self.storeys.items() if s['node'] in self.nodes and s['node'] != 'roof'), default=(0, None))[1]
        for n in ('roof', 'spire'):                          # hiding a storey takes the roof over it along; the roof goes alone too
            if top and n in self.nodes and self.nodes[n].get('hide'): self.nodes[n] = dict(self.nodes[n], parent=top)
        if self.nodes: d['nodes'] = self.nodes
        d['bases'] = {'house': {'pieces': self.pieces}}; sup = dict(self.main('support', {})); because = dict(sup.get('because', {}), **self.because); D = A.looks()['materials']; stuff = {n: STUFF[k] for n in d['materials'] for k in [next((w for w in ('lead', 'copper') if self.used[n].rpartition(':')[2].startswith(w)), self.used[n].rpartition(':')[0] or D[self.used[n]][0])] if k in STUFF}
        if stuff: sup['materials'] = dict(stuff, **sup.get('materials', {}))
        q = [x for x in self.lead.facts.get('systems', []) if x in SYSTEMS()]
        if q: sup.setdefault('system', q[0])
        if because: sup['because'] = because
        if self.support: sup['parts'] = dict(self.support, **sup.get('parts', {}))
        if sup: d['support'] = sup
        gloom = self.g('openings', 'gloom', {})
        if gloom is not False: d['after'] = {'gloom': dict(self.settings.gloom(gloom), **({'see': sorted(self.see)} if self.see else {}))}
        there = {p['id'] for p in self.pieces}; self.no_way = {k: v for k, v in self.no_way.items() if k in there}
        for k, v in (('hearths', self.hearths), ('stairs', self.stairs), ('storeys', self.storeys if len(self.storeys) > 1 else {}), ('open', self.open), ('no_way_up', self.no_way)):
            if v: d[k] = v
        d['built'] = {k: v for k, v in self.req.items() if k not in ('texts',)}; return d

    def worn(self):
        """the nodes that something is on, and those they are on"""
        n = {p.get('node') for p in self.pieces} | {o.get('over') for p in self.pieces for o in p.get('openings', [])} | {s['node'] for s in self.storeys.values()}
        while True:
            m = n | {self.nodes[x].get('parent') for x in n if x in self.nodes}
            if m == n: return n
            n = m

    def title(self, use): return '%s %s %d' % (self.lead.facts.get('name', self.lead.id), use.replace('_', ' '), self.seed)

    def fold(self):
        """never more materials than a building may have: the least seen go first, each into its nearest relation"""
        kind = lambda n: self.used[n].rpartition(':')[0]
        def share(n): return sum(25 if a == 'material' and (p['shape'] == 'roof' or p.get('id') in ('shell', 'walls', 'nave', 'band')) else 1 for p in self.pieces for a, v in p.items() if a in MATS and isinstance(v, str) and v.split('/')[0] == n)
        D = A.looks()['materials']; rgb = lambda n: [int(D[self.used[n].rpartition(':')[2]][1][i:i + 2], 16) for i in (1, 3, 5)]
        while len(self.used) > MOST:
            mot = {n: (kind(n) or D[self.used[n].rpartition(':')[2]][0]) for n in self.used}; best = None
            for a in self.used:
                for b in self.used:
                    if a == b or (kind(a) or kind(b)) in ('timber', 'trim') and kind(a) != kind(b) or 'bands' in (mot[a], mot[b]): continue
                    fa, fb = FAMILY.get(mot[a], 'x'), FAMILY.get(mot[b], 'y'); c = (0 if fa == fb or mot[a] == mot[b] else 2.0 if {fa, fb} <= {'stone', 'plaster', 'earth'} else 2 if 'plaster' in (fa, fb) and share(a) == 1 else 6) + math.dist(rgb(a), rgb(b)) / 110 + share(a) / 12.0
                    if best is None or c < best[0]: best = (c, a, b)
            if not best: break
            _, a, b = best; del self.used[a]; self.notes.append('%s drawn as %s: %d materials are the most' % (a, b, MOST))
            for p in self.pieces:
                for x in list(p):
                    if x in MATS and isinstance(p[x], str) and p[x].split('/')[0] == a: p[x] = b + p[x][len(a):]


STUFF = {'lead': 'lead', 'copper': 'copper', 'concrete': 'reinforced_concrete', 'formwork': 'reinforced_concrete', 'screed': 'reinforced_concrete', 'cast': 'reinforced_concrete', 'flush': 'softwood', 'siding': 'softwood', 'sheet': 'iron_sheet', 'plank': 'softwood', 'boards': 'softwood', 'logs': 'softwood', 'lattice': 'softwood', 'paper': 'softwood', 'mud_brick': 'adobe'}
FAMILY = {'boards': 'wood', 'plank': 'wood', 'logs': 'wood', 'shingle': 'roof', 'slate': 'roof', 'tile': 'roof', 'thatch': 'roof', 'sheet': 'roof', 'turf': 'earth', 'soil': 'earth', 'ashlar': 'stone', 'sandstone': 'stone', 'rubble': 'stone', 'brick': 'stone', 'flags': 'stone', 'cobble': 'stone', 'rock': 'stone', 'plaster': 'plaster',
          'concrete': 'plaster', 'formwork': 'plaster', 'screed': 'plaster', 'cast': 'plaster', 'render': 'plaster', 'flush': 'wood', 'siding': 'wood', 'leaded': 'pane', 'sash': 'pane', 'clear': 'pane', 'window': 'pane', 'mud_brick': 'plaster', 'pane': 'pane', 'paper': 'pane', 'glass': 'pane', 'lattice': 'pane', 'glow': 'pane', 'gold': 'metal', 'brass': 'metal', 'iron': 'metal', 'steel': 'metal'}
PANES = {'leaded': .24, 'sash': .42, 'window': 1.2, 'clear': 1.2}                                # how wide a pane is in each kind of glass: the leaf gets as many whole ones as fit
def SYSTEMS():
    from lowpoly import str_support
    return str_support.RULES['systems']


MATS = {'material', 'inside', 'reveal', 'top_material', 'end_material', 'gable', 'gable_pane', 'edge', 'soffit', 'ridge_material', 'parapet_material', 'under', 'back', 'rim', 'trim', 'riser', 'side', 'coping', 'cap', 'inner'}
NODES = {'roof': {'hide': True, 'about': 'over the player'}, 'upper': {'hide': True, 'about': 'floors over the player'}, 'over_door': {'hide': True}, 'spire': {'hide': True, 'about': 'the roof of a tower, over its ladder'}}
SIZES = {'s': .8, 'm': 1.0, 'l': 1.3}


# ------------------------------------------------------------------ reading a request
def _faults(req, folder='.'):
    err = ['%s: not a word of a request%s; it takes %s' % (k, near(k, SAYS), ', '.join(sorted(SAYS - {'texts'}))) for k in sorted(set(req) - SAYS)]
    err += ['%s: a text' % k for k in ('style', 'build', 'name') if not isinstance(req.get(k, ''), str)] + ['%s: {%s: ...}' % (k, w) for k, w in (('set', 'job'), ('looks', 'role')) if not isinstance(req.get(k) or {}, dict)]
    if err: return err
    if not req.get('style') and not req.get('mix'): err.append('style: an id (lp build --styles), or "mix"')
    z = req.get('size', 'm')
    if not (isinstance(z, str) and z in SIZES or isinstance(z, list) and len(z) == 2 and all(_num(x) and 2 <= x <= 60 for x in z)): err.append('size: s, m, l or [width, depth], 2 to 60 m')
    for k, a, b in (('wealth', 1, 5), ('storeys', 1, 8), ('seed', 0, 10 ** 9)):
        if k in req and (not isinstance(req[k], int) or isinstance(req[k], bool) or not a <= req[k] <= b): err.append('%s: whole, %d to %d' % (k, a, b))
    err += settings.faults(req.get('settings'), folder)
    if 'climate' in req and req['climate'] not in CLIMATES: err.append('climate: one of %s' % ', '.join(CLIMATES))
    if req.get('detail', 'full') not in ('full', 'far'): err.append('detail: full, or far for a building seen from over 45 m (str_far.py)')
    k = req.get('walk')
    if k is not None and not (isinstance(k, dict) and _num(k.get('at_m')) and 2.5 <= k['at_m'] <= 20 and all(_num(x) for x in k.get('doors') or []) and not set(k) - {'at_m', 'doors'}): err.append('walk: {"at_m": how high the walk on the walls beside it lies, "doors": [degrees]}, what a site says to its towers and gate')
    if not (_num(req.get('age', .5)) and 0 <= req.get('age', .5) <= 1): err.append('age: 0 fresh to 1 weathered')
    p = req.get('palette')
    if p is not None and not (isinstance(p, list) and len(p) == 2 and isinstance(p[0], str) and re.fullmatch('#[0-9a-fA-F]{6}', p[0]) and _num(p[1]) and 0 <= p[1] <= .6): err.append('palette: ["#rrggbb", share 0 to 0.6]')
    for j in req.get('set') or {}:
        if j not in JOBS: err.append('set.%s: one of %s' % (j, ', '.join(JOBS)))
        elif not isinstance(req['set'][j], dict): err.append('set.%s: {word: value}, words of the job "%s" in profiles/arch' % (j, j))
        else:
            for w, v in req['set'][j].items():
                K = words(j).get(w)
                if K and not any(_like(v, x) for x in K): err.append('set.%s.%s: like %s, not %r' % (j, w, ' or '.join(dict.fromkeys(repr(x) for x in K[:3])), v))
    for r in req.get('looks') or {}:
        if r not in JOB_OF: err.append('looks.%s: one of %s' % (r, ', '.join(JOB_OF)))
        elif str(req['looks'][r]).rpartition(':')[2] not in A.looks()['materials']: err.append('looks.%s: no material %r in profiles/arch/looks.json' % (r, req['looks'][r]))
    return err


def _num(x): return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)
def _like(v, x): return _num(v) and _num(x) or isinstance(v, (list, tuple)) and isinstance(x, (list, tuple)) or v is False or type(v) is type(x) or v is None or isinstance(x, dict) and 'pick' in x and any(_like(v, y) for y in x['pick'])
def near(k, have): n = difflib.get_close_matches(str(k), [str(h) for h in have], 1); return ' (did you mean %r?)' % n[0] if n else ''


@functools.lru_cache(None)
def words(job):
    """{word: the values the styles give it} of a job"""
    out = {}
    for r in A.recipes().values():
        for t in [r] + [u.get('set') or {} for u in (r.get('uses') or {}).values() if isinstance(u, dict)]:
            for k, v in (t.get(job) or {}).items(): out.setdefault(k, []).append(v)
    return out


def unread(K, req):
    """what "set" asks that nobody listens to: a word no style knows is refused, a known one that this building has no use for is told"""
    err = []
    for j, t in (req.get('set') or {}).items():
        for w, v in t.items():
            if (j, w) not in K.asked and w not in words(j): err.append('set.%s.%s: not a word of this job%s' % (j, w, near(w, words(j))))
            elif (j, w) not in K.asked: K.notes.append('set.%s.%s does nothing here: this building has no use for it' % (j, w))
            elif isinstance(v, str) and ':' not in v and v not in str(words(j).get(w, v)): K.notes.append('set.%s.%s: no style says %r here; if nothing changed, it is misspelt%s' % (j, w, v, near(v, [x for x in words(j)[w] if isinstance(x, str)])))
    t = ((req.get('set') or {}).get('roof') or {}).get('type'); can = FORMS[K.form].get('roofs')
    if t and can and t not in can: err.append('set.roof.type: %r is not a roof this building can have; it takes %s' % (t, ', '.join(can)))
    if err: raise BuildError('; '.join(err))


def fits(req, folder, usual):
    """the size nearest to the one asked for that can be built, on the way to the usual one; None: not even that"""
    for t in (.15, .3, .45, .6, .8, 1.0):
        z = [round((a + (b - a) * t) * 2) / 2 for a, b in zip(req['size'], usual)]
        try: scenery.assemble(scenery.Species(_kit(dict(req, size=z), folder).d), 0); return z
        except (ValueError, ArithmeticError, LookupError, fx.FxError): pass


LOW = {'earth_flat': 'an earth roof', 'lime_flat': 'a lime roof', 'stone_flat': 'a stone terrace', 'brick_paving': 'a paved roof'}


def weather(style, climate):
    """why a roof can't work in a climate, or None"""
    r = style.recipe.get('roof', {}); t = r.get('type', 'gable'); c = [x[0] for x in style.facts.get('covers', [])]
    if climate in ('cold_snow', 'mountain_snow', 'cold_wet', 'temperate_wet', 'hot_wet') and t == 'flat' and any(x in LOW for x in c[:1]): return '%s on a flat roof washes out or freezes apart in %s; ask for a style with a pitched roof, or mix one in for the job "roof"' % (LOW[c[0]], climate)
    if climate in ('cold_snow', 'mountain_snow', 'arctic') and r.get('open'): return 'its walls are open: nobody lives in it in %s' % climate


def plan(K, use):
    """the use's own words over the recipe's, then the request's size and storeys. most: [width, depth] that size l may reach where a wider roof would lie on nothing"""
    U = K.main('uses', {'house': {}}); u = U.get(use, {}); w = u.get('plan') or K.main('plan', [8, 6]); z = K.req.get('size', 'm'); k = SIZES.get(z) if isinstance(z, str) else None; z_ = w[0] * w[1]; w = [min(m, x * k * K.R.uniform(.96, 1.05)) for x, m in zip(w, u.get('most') or K.main('most', [60, 60]))] if k else [float(x) for x in z]
    lo, hi = K.main('storeys', [1, 1]) if 'storeys' not in u else (u['storeys'] if isinstance(u['storeys'], list) else [u['storeys']] * 2); n = K.req.get('storeys'); d = u.get('usual') or K.main('usual') or lo
    if not k and w[0] * w[1] > 10 * z_ and w[0] * w[1] > 400: raise BuildError('size: %g x %g m is over ten times the usual %s of %s (%g m2)' % (w[0], w[1], use.replace('_', ' '), K.lead.id, z_))
    if n is not None and not lo <= n <= hi: raise BuildError('storeys: %s %s has %s' % (K.lead.id, use, lo if lo == hi else '%d to %d' % (lo, hi)))
    return [round(x * 20) / 20 for x in w], n or d, u


def plan_of(style, use): return style.p('uses', {}).get(use, {}).get('plan') or style.p('plan', [8, 6])


def make(req, by, folder='.'):
    """a species for a request, with a style for each job"""
    from lowpoly import str_forms                                                              # the forms register themselves  # noqa: F401
    lead = by['structure']; uses = list(lead.p('uses', {'house': {}})); use = req.get('build') or uses[0]
    if use not in uses: raise BuildError('build: %s has no %r; it has %s' % (lead.id, use, ', '.join(uses)))
    for s in dict.fromkeys(by.values()):
        if s.grade == 'none': raise BuildError('%s: not yet: %s' % (s.id, s.lacks or 'no shape for it'))
    c = req.get('climate')
    if c and weather(by['roof'], c): raise BuildError('climate: %s: %s' % (by['roof'].id, weather(by['roof'], c)))
    K = Kit(req, by, folder); u = lead.p('uses', {}).get(use, {}); K.form = u.get('form') or lead.p('form', 'house')
    if u.get('set') or u.get('looks'): K.req = dict(req, set=A._join(u.get('set', {}), req.get('set') or {}), looks=dict(u.get('looks', {}), **(req.get('looks') or {})))
    if K.form not in FORMS: raise BuildError('%s: no form %r' % (lead.id, K.form))
    w, n, u = plan(K, use); K.use = use; FORMS[K.form]['make'](K, w, n, u); K.req = req; d = K.species(use); d['built'].setdefault('build', use); d['built'].update(K.settings.mark()); d['class'] = u.get('class') or lead.p('class') or K.cls or 'house'; K.d = str_far.thin(d) if K.req.get('detail') == 'far' else d; return K


def budget(inst):
    """the most triangles a building may have by the ground it covers (its box, m2), roof and inside, and 600 more for every upper storey with its floor and its way up: what nine in ten of 204 builds keep. scn.budget judges what lp build made by this
    same number (scn_metrics.py), and other buildings by their class. A far one (str_far.py): aim for half of it.
    A whole site: 25,000 in full (castle 18,000, palace of three styles 24,000), of which a camera in the yard sees a third"""
    B_ = [z.box() for z in inst.pieces if z.mesh.P]; m2 = (max(b[1][0] for b in B_) - min(b[0][0] for b in B_)) * (max(b[1][2] for b in B_) - min(b[0][2] for b in B_)); return next(t for a, t in BUDGET if m2 < a) + 600 * sum(k != '0' and s.get('node') != 'roof' for k, s in (inst.sp.d.get('storeys') or {}).items())


BUDGET = ((40, 1200), (90, 3000), (160, 3500), (300, 5000), (1e9, 5500))


def build(req, folder='.'):
    """a species for a request. Raises BuildError or StyleError with every fault"""
    return kit(req, folder).d


def kit(req, folder='.'):
    """a finished Kit. Whatever the forms, the shapes or the sums can't do is a BuildError that says which word of the request to change: one with a "size" of its own or a "set" is put together here to see"""
    err = _faults(req, folder)
    if err: raise BuildError('; '.join(err))
    own = isinstance(req.get('size'), list); odd = own or bool(req.get('set'))
    try:
        K = _kit(req, folder); unread(K, req)
        if odd: scenery.assemble(scenery.Species(K.d), 0)
        return K
    except A.StyleError: raise
    except BuildError as e:
        if not own: raise
        why = str(e)
    except (fx.FxError, ArithmeticError, LookupError, TypeError, ValueError) as e:
        why = 'it cannot be built: ' + (str(e) if isinstance(e, fx.FxError) else 'the sums do not come out (%s: %s)' % (type(e).__name__, e))
        if not odd: raise BuildError(why) from e
        if req.get('set') and _goes({k: v for k, v in req.items() if k != 'set'}, folder): raise BuildError('set: %s; without "set" it can be built' % why) from e
        if not own: raise BuildError(why) from e
    z = fits(req, folder, usual(req, folder)); raise BuildError(why + ('; size %s can be built' % z if z else ''))


def _goes(req, folder):
    try: scenery.assemble(scenery.Species(_kit(req, folder).d), 0); return True
    except (ValueError, ArithmeticError, LookupError, TypeError, fx.FxError): return False


def usual(req, folder):
    s = req.get('style'); m = req.get('mix'); s = A.get(s or (m.get('lead') if isinstance(m, dict) else m[0]), folder); s = A.get(s['mix']['lead'] if isinstance(s['mix'], dict) else s['mix'][0], folder) if isinstance(s, dict) else s
    return plan_of(s, req.get('build') or next(iter(s.p('uses', {'house': {}}))))


def _kit(req, folder):
    from lowpoly import str_mix
    s = req.get('style')
    if req.get('mix'): return str_mix.build(req, folder)
    s = A.get(s, folder)
    if isinstance(s, dict): return str_mix.build(dict({k: v for k, v in s.items() if k in ('mix', 'palette', 'age')}, **{k: v for k, v in req.items() if k != 'style'}), folder)
    return make(req, {j: s for j in JOBS}, folder)

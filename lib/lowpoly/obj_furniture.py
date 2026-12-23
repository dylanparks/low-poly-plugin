"""Furniture from one style: furnish(request, style) gives an ordinary species (lp scn builds, checks and exports it), put together from the shapes in obj_shapes.py. Standard library only.

  python -I obj_furniture.py <request.json> [species.json]     a request, or a list of them: then the second is a folder
  python -I obj_furniture.py --parts | --styles [name] | --types       every part there is, by where it fits; every style with its status; every thing and set
  furnish({"furnish": "sofa", "style": "warm_retro", "seats": 2, "fabric": "velvet", "colour": "ink", "wood": "oak", "seed": 3})

A STYLE is a file (profiles/furniture/<name>.json, or a path): its woods, fabrics, metals and colours; the look every part takes its thicknesses, sections and leans from; the pool of parts for each fit;
and, for each type, what differs. One style file so gives a whole set. THE REQUEST may say:
  style      a style's name, a path, or the style itself        guest   {"style": another, "take": ["fabrics", "colours", "woods", "back", ...]}: a host gives the shape, a guest lends colours or parts
  seats      1, 2, 3 ... more of the same: a wider seat gets more cushions, longer rails, legs in the middle; nothing is stretched        parts   {"leg": "blade"}: a part by name; otherwise the seed picks one from the pool
  wood, fabric, metal    a name in the style, or a material as in a species        colour   a name in the style, or "#rrggbb"; it goes in as a tint, so an engine recolours it without a new material
  wear       0 new to 1: worn finish, sunken cushions, uneven boards        buttons, seam, look     the look changed for this piece
  and any size below, in metres and degrees. Sizes for sitting are held against profiles/structure/human.json: a style may be odd, a seat may not.

  accent, top    the second colour (loose cushions, stripes); the material of a table's top        candles, picture   how many; the pattern of a rug
ONE REQUEST, A MATCHING SET: {"furnish": "set", "set": "lounge", ...} is a list of pieces, all with the same parts, wood, cloth and wear (furnish_all; SETS below, or "pieces": ["sofa", {"furnish": "rug"}]).
STYLE NAMES. "lp furnish --styles" lists all of them with an honest status: built (its own file, its own parts), roughly (the nearest built one in its own colours), not_yet (refused, with the reason). Loose words ("tavern", "nordic") are resolved there.
MIXING. The host keeps its shapes, thicknesses and way of sitting. A guest lends at most two things: woods, fabrics, colours, metals, or one part that carries no load (arm, back, head, top). More is refused: two styles in equal parts are neither.
THINGS that are not furniture (barrel, cart, banner, well, sword ...) are asked for in the same words: obj_props.py.

FITS: leg, arm, back, seat, stretcher, top, head. A part is a function of the whole piece's sizes (@part below and in obj_parts.py), so any goes with any other."""
import json, math, os, re, sys

if __name__ == '__main__': sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lowpoly import fx, obj_shapes, scenery, scn_registry

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'profiles'); STYLES = os.path.join(HERE, 'furniture')
PARTS = {}; FITS = ('leg', 'arm', 'back', 'seat', 'stretcher', 'top', 'head')
HARD = ('plank', 'cane', 'steel', 'slab', 'hide')                       # seats with no cushion of their own: the height is their upper face
FOOTED = ('square', 'turned', 'twist', 'pillar', 'hoof', 'pier', 'log', 'stem', 'frame')                        # legs that stand at the very corners
SIDES = ((1, 'right'), (-1, 'left'))
POSTS = ('yoke', 'slats', 'ladder', 'panel', 'boards', 'tall', 'splat', 'leaf', 'stakes', 'hoop')                                  # the backs whose posts are the rear legs
SEATING = {'lounge_chair': 'lounge', 'sofa': 'sofa', 'dining_chair': 'chair', 'stool': 'stool', 'bench': 'bench'}; TABLES = ('side_table', 'coffee_table', 'dining_table')
ORNATE = tuple('ornate_' + n for n in ('stool', 'chair', 'bench', 'lounge', 'sofa', 'table', 'shelf', 'bed', 'cabinet'))                                    # classes of their own (targets.json) for a style that says look.ornate: carved, twisted, grown or lashed work costs corners
TYPES = {                                                               # what a type is unless its style or the request says otherwise; [low, high]: the seed picks
    'lounge_chair': {'seats': 1, 'seat_h_m': 0.43, 'seat_d_m': 0.54, 'seat_w_m': 0.58, 'arm_m': 0.17, 'tilt_deg': 5, 'lean_deg': 18, 'back_h_m': 0.51, 'cushion_m': 0.14, 'back_m': 0.115},
    'sofa': {'seats': 2, 'seat_h_m': 0.44, 'seat_d_m': 0.58, 'seat_w_m': 0.64, 'arm_m': 0.17, 'tilt_deg': 4, 'lean_deg': 16, 'back_h_m': 0.50, 'cushion_m': 0.15, 'back_m': 0.125},
    'dining_chair': {'seats': 1, 'seat_h_m': 0.45, 'seat_d_m': 0.43, 'seat_w_m': 0.47, 'arm_m': 0.20, 'tilt_deg': 2, 'lean_deg': 10, 'back_h_m': 0.36, 'cushion_m': 0.05, 'back_m': 0.05},
    'stool': {'seats': 1, 'seat_h_m': 0.45, 'seat_d_m': 0.36, 'seat_w_m': 0.40, 'arm_m': 0.2, 'tilt_deg': 0, 'lean_deg': 0, 'back_h_m': 0.3, 'cushion_m': 0.05, 'back_m': 0.05},
    'bench': {'seats': 2, 'seat_h_m': 0.45, 'seat_d_m': 0.34, 'seat_w_m': 0.62, 'arm_m': 0.2, 'tilt_deg': 0, 'lean_deg': 8, 'back_h_m': 0.4, 'cushion_m': 0.05, 'back_m': 0.05},
    'side_table': {'width_m': 0.46, 'depth_m': 0.46, 'height_m': 0.52}, 'coffee_table': {'width_m': 1.1, 'depth_m': 0.58, 'height_m': 0.42}, 'dining_table': {'width_m': 1.7, 'depth_m': 0.85, 'height_m': 0.74},
    'bed': {'seats': 1, 'seat_w_m': 0.92, 'length_m': 1.98, 'height_m': 0.50, 'cushion_m': 0.20, 'back_h_m': 0.55, 'lean_deg': 8, 'back_m': 0.08},
    'shelf': {'width_m': 0.85, 'depth_m': 0.36, 'height_m': 1.75, 'shelves': 5}, 'cabinet': {'width_m': 1.3, 'depth_m': 0.42, 'height_m': 0.72}, 'floor_lamp': {'height_m': 1.52, 'width_m': 0.40},
    'desk': {'width_m': 1.3, 'depth_m': 0.62, 'height_m': 0.76}, 'chest': {'width_m': 1.0, 'depth_m': 0.5, 'height_m': 0.52}, 'table_lamp': {'height_m': 0.46, 'width_m': 0.28}, 'candle_holder': {'height_m': 0.30, 'width_m': 0.16},
    'rug': {'width_m': 2.2, 'depth_m': 1.45}, 'cushion': {'width_m': 0.46, 'depth_m': 0.46, 'height_m': 0.15}}
ALIAS = {'chair': 'dining_chair', 'armchair': 'lounge_chair', 'easy_chair': 'lounge_chair', 'couch': 'sofa', 'settee': 'sofa', 'table': 'dining_table', 'end_table': 'side_table', 'bedside_table': 'side_table', 'bookcase': 'shelf', 'sideboard': 'cabinet', 'dresser': 'cabinet', 'cupboard': 'cabinet', 'lamp': 'floor_lamp', 'candlestick': 'candle_holder', 'carpet': 'rug', 'pillow': 'cushion'}
SETS = {'lounge': ['sofa', 'lounge_chair', 'coffee_table', 'side_table', 'floor_lamp', 'shelf', 'rug', 'cushion'], 'dining': ['dining_table', 'dining_chair', 'bench', 'cabinet', 'candle_holder'], 'bedroom': ['bed', 'side_table', 'cabinet', 'chest', 'stool', 'table_lamp', 'rug'], 'study': ['desk', 'dining_chair', 'shelf', 'table_lamp', 'rug']}
SETS['all'] = sorted(TYPES)
KIND, FORMS, ABOUT = {}, {}, {}                                            # of the types that are not furniture (obj_props.py): (kind, class); the names a "form" may have; one line each
SAYS = ('furnish', 'style', 'guest', 'name', 'seed', 'parts', 'wood', 'fabric', 'metal', 'colour', 'accent', 'top', 'wear', 'look', 'buttons', 'seam', 'rows', 'candles', 'picture')
LEND = {'linen': 'fabric', 'pillow': 'fabric', 'top': 'wood', 'front': 'wood', 'cane': 'wicker', 'trim': 'metal', 'band': 'trim', 'paper': None, 'glass': None}              # a kind of surface the style says nothing of is made of this one
PLAIN = {'wicker': {'motif': 'wicker'}, 'bone': {'motif': 'bone'}, 'rope': {'motif': 'rope'}, 'paper': {'motif': 'paper', 'params': {'lit': 1}}, 'glass': {'motif': 'glass'}, 'wax': {'motif': 'bone', 'tint': {'bone': '#d9cba6'}}, 'flame': {'motif': 'flame'}, 'embers': {'motif': 'embers'}, 'pierced': {'motif': 'pierced_metal'}, 'rug': {'motif': 'rug'}, 'fringe': {'motif': 'linen'},
    'iron': {'motif': 'iron'}, 'steel': {'motif': 'steel'}, 'brass': {'motif': 'brass'}, 'gold': {'motif': 'gold'}, 'leather': {'motif': 'leather', 'params': {'worn': .4}}, 'canvas': {'motif': 'linen', 'tint': {'fabric': '#a3957a'}}, 'clay': {'motif': 'clay'}, 'stone': {'motif': 'dressed_stone', 'params': {'polish': .15}}, 'water': {'motif': 'still_water'}, 'coins': {'motif': 'coin_pile'},
    'grain': {'motif': 'plaster', 'tint': {'paint': '#a8925e'}}, 'cork': {'motif': 'bark'}, 'pages': {'motif': 'paper', 'params': {'stains': .2}}, 'banner': {'motif': 'banner'}, 'sign': {'motif': 'sign_board'}, 'liquid': {'motif': 'glass', 'tint': {'glass': '#8c3340'}}, 'gem': {'motif': 'glass', 'tint': {'glass': '#3f7a6a'}}, 'straw': {'motif': 'thatch', 'tint': {'roof': '#a08a54'}, 'params': {'cords': 0}, 'tile_m': .8}}
LEND['timber'] = 'wood'                                                     # what a style makes a barrel of when its furniture is stone


def part(fit, name, about):
    def add(f): PARTS.setdefault(fit, {})[name] = (f, about); return f
    return add


def _faded(hexa, k):
    """toward a pale grey: sun and washing"""
    c = [int(hexa[i:i + 2], 16) for i in (1, 3, 5)]; g = .3 * c[0] + .59 * c[1] + .11 * c[2]; return '#%02x%02x%02x' % tuple(int(round(x + (.72 * g + 34 - x) * k)) for x in c)


# ------------------------------------------------------------------ the piece while it is made
class Kit:
    """the sizes (as attributes), the look, and the pieces so far"""
    def __init__(self, req, style):
        self.req, self.style, self.type, self.seed = req, style, req['furnish'], int(req.get('seed', 0)); self.wear = float(req.get('wear', 0)); self.klass = None; own = (style.get('types') or {}).get(self.type) or {}; self.n = 0
        self.look = dict(dict(style['look'], **(TYPES[self.type].get('look') or {})), **(own.get('look') or {})); self.look.update(req.get('look') or {}); self.look.update({k: req[k] for k in ('seam', 'buttons') if k in req})
        S = dict({k: v for k, v in TYPES[self.type].items() if k != 'look'}, **{k: v for k, v in own.items() if k not in ('parts', 'look')}); S.update({k: v for k, v in req.items() if k not in SAYS}); self.S = {k: round(self.rnd(v[0], v[1]), 3) if isinstance(v, list) else v for k, v in sorted(S.items())}
        self.look['uneven_m'] = round(self.look['uneven_m'] + .006 * self.wear, 4); one = lambda L, i: L[min(len(L) - 1, int(fx.rnd(self.seed, 17, i, 0) * len(L)))]                          # the same seed picks the same part for every type: a set matches
        self.names = {f: ((req.get('parts') or {}).get(f) or (own.get('parts') or {}).get(f) or (one(style['parts'][f], i) if style['parts'].get(f) else 'none')) for i, f in enumerate(FITS)}; self.pieces, self.nodes, self.mats, self.has = [], {}, {}, set()

    def rnd(self, a, b): self.n += 1; return a + (b - a) * fx.rnd(self.seed, 91, self.n, 0)
    def pick(self, L): return L[min(len(L) - 1, int(self.rnd(0, len(L))))]
    def do(self, fit, *a, **k): return None if self.names[fit] == 'none' else PARTS[fit][self.names[fit]][0](self, *a, **k)

    def mat(self, kind):
        """the material's name in the species, made the first time it is asked for. wood, fabric and metal are the style's pools; the other kinds are its "more", or lent (LEND), or plain ones"""
        scn_registry.load('materials'); st = self.style; pool = {'wood': 'woods', 'fabric': 'fabrics', 'metal': 'metals'}.get(kind); more = st.get('more') or {}; say = self.req.get(kind) if kind in ('wood', 'fabric', 'metal', 'top') else None
        if kind in self.mats: return kind
        if pool: say = say or st['default'].get(kind); m = say if isinstance(say, dict) else st[pool].get(say)
        elif say: pool = 'woods'; m = say if isinstance(say, dict) else st['woods'].get(say)
        elif kind == 'linen' and 'linen' in st['fabrics'] and 'linen' not in more: m = st['fabrics']['linen']
        else:
            m = more.get(kind) or PLAIN.get(kind)
            if isinstance(m, str) or m is None: return self.mat(m or LEND[kind])
        if m is None: raise ValueError('%s: %r is not one of %s' % (kind, say, ', '.join(sorted(st[pool]))))
        m = json.loads(json.dumps(m)); row = scn_registry.MOTIFS.get(m.get('motif')) or {'tint': (), 'params': {}}; own = isinstance(say, dict) and 'tint' in say; c, e = self.colour('colour'), self.colour('accent')
        if kind in ('fabric', 'pillow', 'rug') and not own and 'fabric' in row['tint']:
            T = m.setdefault('tint', {}); T['fabric'] = c if kind == 'fabric' or kind == 'rug' and self.req.get('colour') else T.get('fabric', c) if kind == 'rug' else e
            if 'accent' in row['tint']: T.setdefault('accent', e if kind != 'pillow' else c)
            if self.wear: T.update({k: _faded(v, .45 * self.wear) for k, v in T.items()})
        if self.wear and 'worn' in row['params']: p = m.setdefault('params', {}); p['worn'] = round(max(p.get('worn', row['params']['worn']), self.wear), 2)
        self.mats[kind] = m; return kind

    def colour(self, which):
        st = self.style; c = self.req.get(which) or st['default'].get(which) or st['default'].get('colour'); c = st['colours'].get(c, c)
        if not (isinstance(c, str) and len(c) == 7 and c[0] == '#'): raise ValueError('%s: %r is not one of %s, or "#rrggbb"' % (which, c, ', '.join(sorted(st['colours']))))
        return c

    def lash(self, i, at, t): self.add('lash_%s' % i, 'turned', 'rope', (at[0], at[1] - .042, at[2]), turns=[['cylinder', 1, 1]], height_m=.084, radius_m=t * .74, sides=5, role='trim')

    def skull(self, at, size):
        """a horned beast's: a wedge of bone and two horns"""
        x, y, z = at; s = size; self.rod('skull', [(x, y + s * .55, z, s * .50, s * .30), (x, y + s * .20, z + s * .16, s * .62, s * .40), (x, y - s * .55, z + s * .18, s * .28, s * .24)], (s, s), 'bone', section='square', up=(0, 0, 1), role='trim')
        for q, side in SIDES: self.rod('horn_' + side, [(x + q * s * .20, y + s * .34, z + s * .06, s * .20, s * .20), (x + q * s * .72, y + s * .42, z + s * .10, s * .16, s * .16), (x + q * s * .98, y + s * .92, z + s * .16, s * .02, s * .02)], (s * .2, s * .2), 'bone', section='round', sides=5, bend=s * .25, rings=2, cap='none', role='trim')

    def crest(self, id, at, w, h, lean):
        """a carved crest: two scrolls that rise to a shell. Its foot's middle at `at`"""
        P = [(-.50, .0), (.50, .0), (.53, .16), (.44, .30), (.34, .22), (.24, .44), (.15, .52), (.13, .82), (0, 1), (-.13, .82), (-.15, .52), (-.24, .44), (-.34, .22), (-.44, .30), (-.53, .16)]; self.add(id, 'plate', 'trim', at, rot_deg=[-lean, 0, 0], outline='points', points=[[x * w, y * h] for x, y in P], thick_m=.034, bevel_m=.010, soft=True, role='trim')
        r = h * .30; c = math.radians(lean); y = h * .50; fan = [(0, 0)] + [(r * (1 if i % 2 == 0 else .80) * math.cos(a), r * (1 if i % 2 == 0 else .80) * math.sin(a)) for i in range(7) for a in (math.radians(-6 + 32 * i),)]; self.add(id + '_shell', 'plate', 'trim', (at[0], at[1] + y * math.cos(c), at[2] - y * math.sin(c) + .030), rot_deg=[-lean, 0, 0], outline='points', points=[list(p) for p in fan], thick_m=.022, role='trim', rests_on=[id])

    def add(self, id, shape, mat, at=(0, 0, 0), **k):
        r = lambda v: [r(x) for x in v] if isinstance(v, (list, tuple)) else round(v, 4) if isinstance(v, float) else v
        if id.startswith('post_rear_'): self.pieces[:] = [p for p in self.pieces if p['id'] != id]                                                    # an arm brings a rear post for the backs that have none; a back's own takes its place
        self.pieces.append(dict({'id': id, 'shape': shape, 'material': self.mat(mat), 'at': r(at)}, **{a: r(b) for a, b in k.items() if b is not None})); return self.pieces[-1]

    def rod(self, id, pts, size, mat='wood', bend=0.0, rings=3, up=(0, 1, 0), section=None, cap='flat', cap_foot='flat', sides=None, **k):
        """a rod in the style's section; a soft one is a flat hexagon, which shades as bent wood at half the triangles of the eight-sided bar"""
        s = section or self.look['section']; return self.add(id, 'bent_rod', mat, points=[list(p) for p in pts], size_m=list(size), section='round' if s == 'soft' else s, sides=(sides or 6) if s in ('soft', 'round') else None, bend_m=bend, bend_rings=rings, up=list(up), cap=cap, cap_foot=cap_foot, **k)

    def board(self, id, lo, hi, mat='wood', **k): return self.add(id, 'crate', mat, [(lo[0] + hi[0]) / 2, lo[1], (lo[2] + hi[2]) / 2], size_m=[hi[i] - lo[i] for i in range(3)], batten_m=0, **k)

    def pad(self, id, shape, at, size, mat='fabric', **k):
        L = self.look; many = self.S.get('seats', 1) >= 3; k = dict({'crown_m': L['crown_m'], 'bulge_m': L['bulge_m'], 'corner_m': L['corner_m'], 'seam': L['seam'], 'used': round(0.8 * self.wear, 2), 'panel': [1, 1] if many else [2, 2], 'buttons': L.get('buttons') if shape == 'back_cushion' else None}, **k); return self.add(id, shape, mat, at, size_m=list(size), **k)


# ------------------------------------------------------------------ legs: under a rectangle w by d (their tops' middles), h high; rows: which are wanted
def _corners(w, d, rows, mid): return [(x, z, s) for z, s in ((d / 2, 'front'), (-d / 2, 'rear')) if s in rows for x in [-w / 2] + ([w * (i + 1.0) / (mid + 1) - w / 2 for i in range(mid)]) + [w / 2]]


def _four(K, w, d, h, rows, mid, form, size=1.0, section=None, mat='wood', splay=None, **k):
    a = K.look['splay_deg'] if splay is None else splay; t = K.look['leg_m'] * size
    for i, (x, z, s) in enumerate(_corners(w, d, rows, mid)): K.add('leg_%s_%d' % (s, i), 'leg', mat, (x, 0, z), form=form, height_m=h, top_m=t, foot_m=t * K.look['leg_foot'], splay_deg=a * (1.35 if s == 'rear' and 'seat_h_m' in K.S else 1.0), out_deg=math.degrees(math.atan2(z * 1.6, x * 1.0 if abs(x) > .4 * w else 0.0)), section=section or 'round', **k)


@part('leg', 'raked', 'round, tapered, leaning out')
def _raked(K, w, d, h, rows=('front', 'rear'), mid=0): _four(K, w, d, h, rows, mid, 'raked')
@part('leg', 'blade', 'flat bars of metal, swept out')
def _blade(K, w, d, h, rows=('front', 'rear'), mid=0): _four(K, w, d, h, rows, mid, 'sabre', 1.1, 'square', 'metal', flat=0.9)
@part('leg', 'square', 'upright square posts')
def _square(K, w, d, h, rows=('front', 'rear'), mid=0): _four(K, w, d, h, rows, mid, 'post', 1.0, 'square', splay=0)
@part('leg', 'cabriole', 'a knee, an ankle and a pad foot')
def _cabriole(K, w, d, h, rows=('front', 'rear'), mid=0): _four(K, w, d, h, rows, mid, 'cabriole', 1.1, splay=2)


@part('leg', 'turned', 'lathe-turned: a bun foot, a taper, a square block where the rails meet it')
def _turned(K, w, d, h, rows=('front', 'rear'), mid=0):
    low = h < .6                                                              # on a stool or a chair the bun is one cut: from where one plays it is a thick foot either way
    for i, (x, z, s) in enumerate(_corners(w, d, rows, mid)): K.add('leg_%s_%d' % (s, i), 'turned', 'wood', (x, 0, z), turns=[['taper', .6, .75, .95] if low else ['bun', .6, .95], ['taper', 2.6, .55, .9], ['block', 1.2, .84]], height_m=h, radius_m=K.look['leg_m'] * .6, sides=5 if low else 6, top=False)


@part('leg', 'slab', 'a cut board across each end')
def _slab(K, w, d, h, rows=('front', 'rear'), mid=0): _ends(K, 'slab_end', w, d, h, mid)
@part('leg', 'trestle', 'a trestle across each end')
def _trestle(K, w, d, h, rows=('front', 'rear'), mid=0): _ends(K, 'trestle', w, d, h, mid)


def _ends(K, outline, w, d, h, mid):
    t = K.look['board_m'] * 1.5; K.has.add('ends')
    for i in range(mid + 2): K.add('end_%d' % i, 'plate', 'wood', ((w - min(0.24, .3 * w)) * (i / (mid + 1.0) - .5), 0, 0), rot_deg=[0, 90, 0], outline=outline, size_m=[d + K.look['leg_m'], h], thick_m=t, grain='y', role='leg')


@part('leg', 'pedestal', 'one turned stem on a foot')
def _pedestal(K, w, d, h, rows=('front', 'rear'), mid=0): r = 0.30 * max(w, d) + 0.03; f = r; K.add('stem', 'turned', 'wood', turns=[['cylinder', .022, 1], ['taper', .055, .98, .42], ['taper', .07, .42, .17], ['taper', .50, .17, .12], ['taper', .36, .12, .62]], height_m=h, radius_m=f, sides=11, top=False)


# ------------------------------------------------------------------ seats: K.F has where things are
def _frame(K):
    """where a seat's parts meet, from its sizes: the deck the cushions lie on, the side frames, the back. All else asks this"""
    class F: pass
    S = K.S; F.n = S['seats']; F.D, F.H, F.T = S['seat_d_m'], S['seat_h_m'], S['cushion_m']; F.W = F.n * S['seat_w_m']; F.tilt = math.radians(S['tilt_deg']); c, s = math.cos(F.tilt), math.sin(F.tilt); F.y0 = F.H - F.T * c - s * F.D / 2 if K.names['seat'] not in HARD else F.H - s * F.D / 2
    F.deck = lambda z, y=0.0: (F.y0 + y * c + z * s, z * c - y * s); F.lean = math.radians(S['lean_deg']); F.mid = max(0, F.n - 1) if F.W > 1.5 else 0; w = K.look['rail_m'][0]
    F.x = F.W / 2 + (w / 2 + 0.022 if K.names['arm'] == 'swept' else -w / 2 + 0.004); F.spots = [(i - (F.n - 1) / 2.0) * S['seat_w_m'] for i in range(F.n)]; F.pad_w = S['seat_w_m'] - 2 * K.look['bulge_m'] + 0.004                                      # side by side their bulges touch
    F.arm = F.H + S['arm_m']; F.foot = F.deck(-F.D / 2, 0.002); F.back_z = lambda y, behind=0.0: F.foot[1] - (y - F.foot[0]) * math.tan(F.lean) - (S['back_m'] + behind) / math.cos(F.lean); return F


@part('seat', 'boxed', 'a thick cushion for each seat, on two rails')
def _boxed(K):
    F = K.F
    for i, x in enumerate(F.spots): y, z = F.deck(0); K.pad('cushion_%d' % (i + 1), 'cushion', (x, y, z), (F.pad_w, F.T, F.D), rot_deg=[-K.S['tilt_deg'], 0, 0], corner_back_m=0.03, seat=True, puff_m=0.010, bottom=False)
    h = (0.05 if F.n < 3 else .056) if K.look['section'] == 'soft' else 0.08
    for id, z, b in (('rail_front', .37 * F.D, .026), ('rail_rear', -.5 * F.D - .012, .055)): y, z = F.deck(z, -h / 2 + 0.006); K.rod(id, [(-F.x, y, z), (F.x, y, z)], (b if h < .06 else 0.05, h), section='square', cap='none' if K.names['arm'] == 'swept' else 'flat', cap_foot='none' if K.names['arm'] == 'swept' else 'flat')
    if K.names['arm'] != 'swept': K.board('deck', (-F.W / 2 + .01, F.y0 - max(.035, F.W / 38), -F.D / 2), (F.W / 2 - .01, F.y0 + 0.004, F.D / 2), rot_deg=[-K.S['tilt_deg'], 0, 0])


@part('seat', 'pad', 'a thin cushion on a frame')
def _padded(K):
    F = K.F; t = K.look['board_m']
    for i, x in enumerate(F.spots): y, z = F.deck(0); K.pad('cushion_%d' % (i + 1), 'cushion', (x, y, z), (F.pad_w, F.T, F.D), rot_deg=[-K.S['tilt_deg'], 0, 0], crown_m=0.020, bulge_m=0, corner_m=0.05, seat=True, puff_m=0, bottom=False, seam='none', panel=[1, 1])
    y, z = F.deck(0, -0.05); back = -.012 if K.names['back'] in POSTS else .018; K.board('apron', (-F.W / 2 + .018, y, z - F.D / 2 + back), (F.W / 2 - .018, y + .054, z + F.D / 2 - .018), rot_deg=[-K.S['tilt_deg'], 0, 0], role='beam')


@part('seat', 'plank', 'a thick board, or two')
def _plank(K):
    F = K.F; t = K.look['board_m'] * 1.1; y, z = F.deck(0, -t); w = F.W + (0.06 if K.names['back'] == 'none' else 0); K.add('seat', 'plate', 'wood', (0, y, z), rot_deg=[-K.S['tilt_deg'], 0, 0], size_m=[w, F.D + .03], thick_m=t, lie=True, bevel_m=0.010, soft=True, uneven_m=K.look['uneven_m'], seats=F.n, role='cushion')
    if 'slab' != K.names['leg']: K.board('apron', (-F.W / 2 + .05, y - .055, -F.D / 2 + .05), (F.W / 2 - .05, y + .004, F.D / 2 - .05), role='beam')


# ------------------------------------------------------------------ arms
@part('arm', 'swept', 'one bent rail: along the arm, past the front, down and back under the seat as the front leg; a rear leg of its own')
def _swept(K):
    F = K.F; w, t = K.look['rail_m']; K.has |= {'front', 'rear'}; posts = K.names['back'] in POSTS; ye = F.arm - 0.045; ze = F.back_z(ye, 0.028) + 0.012 if not posts else -F.D / 2 - K.look['leg_m'] * .25 - (ye - F.H) * math.tan(F.lean); zf = F.D / 2; F.end = (ye, ze); knee = (F.arm + 0.004, zf + 0.055); foot = (0.004, zf - 0.075); at = lambda a, b, v, i=0: a[1 - i] + (b[1 - i] - a[1 - i]) * (v - a[i]) / (b[i] - a[i]); r = (0, -F.D / 2 + 0.06); r = (at(knee, (ye, ze), r[1], 1) - .004, r[1]); q = (0.007, ze - 0.03)
    for s, side in ((1, 'right'), (-1, 'left')):
        x = s * F.x; K.rod('arm_' + side, [(x, foot[0], foot[1], w * .72, t * .95), (x, knee[0], knee[1], w, t * 1.05), (x, ye, ze, w * .78, t * .92)], (w, t), bend=0.15, rings=4, up=(0, 0, 1), cap_foot='none')
        if not posts: K.rod('leg_rear_' + side, [(x, r[0], r[1], w * .62, t * 1.05), (x, q[0], q[1], w * .54, t * .95)], (w, t), up=(0, 0, -1), cap='none', cap_foot='none')
        yf, yr = F.deck(.37 * F.D, -.02)[0], F.deck(-.5 * F.D, -.02)[0]; K.rod('rail_' + side, [(x, yf, at(foot, knee, yf)), (x, yr, -F.D / 2 - .01 if posts else at(r, q, yr))], (t * .95, w), section='square', cap='none', cap_foot='none')


@part('arm', 'post', 'a board on the front legs, which go on up, and into the back')
def _post(K):
    F = K.F; t = K.look['leg_m']; K.has.add('front'); z = F.D / 2 - t / 2
    for s, side in ((1, 'right'), (-1, 'left')): x = s * (F.x + t * .3); K.rod('post_' + side, [(x, 0, z), (x, F.arm - .02, z)], (t, t), section='square', up=(0, 0, 1), cap='none'); K.rod('arm_' + side, [(x, F.arm - .016, z + .06), (x, F.arm - .036, F.back_z(F.arm) + K.S['back_m'] - .02)], (K.look['rail_m'][0] * 1.4, .034), section='square')


@part('arm', 'track', 'upholstered blocks')
def _track(K):
    F = K.F; w = 0.115
    for s, side in ((1, 'right'), (-1, 'left')): K.pad('arm_' + side, 'cushion', (s * (F.W / 2 + w / 2 - .004), F.y0 - .03, -.05), (w, F.arm - F.y0 + .03, F.D + .14), corner_m=.035, crown_m=.022, panel=[1, 1], puff_m=0, bulge_m=.006, buttons=None)


# ------------------------------------------------------------------ backs
def _rear_posts(K, top):
    """rear legs that go on up as the back's posts: a bend at the seat, as steamed or sawn"""
    F = K.F; t = K.look['leg_m']; K.has.add('rear'); s0 = F.H - .03; z0 = -F.D / 2 - t * .25; h = top - F.H; f = K.look['leg_foot']; soft = K.look['section'] == 'soft'; zt = z0 - h * math.tan(F.lean); x = F.x - (.0 if soft else 0); zf = z0 - math.tan(math.radians(K.look['splay_deg'])) * s0 * .8
    for s, side in ((1, 'right'), (-1, 'left')): K.rod('post_rear_' + side, [(s * (x + (.02 if soft else 0)), 0, zf, t * f, t * f), (s * x, s0, z0, t * .9, t), (s * (x - (.015 if soft else 0)), top, zt, t * .7, t * .74)], (t, t), bend=.10, rings=2, up=(0, 0, 1))
    return x, lambda y: z0 - max(0.0, y - F.H) * math.tan(F.lean)


@part('back', 'wrapped', 'a pad for each seat, curved a little round the sitter, held by a rail between the arms')
def _wrapped(K, wrap=None, **k):
    F, S = K.F, K.S; wrap = (K.look['wrap_deg'] if wrap is None else wrap) * (1.0 if F.n == 1 else 0.4 if F.n == 2 else 0)
    for i, x in enumerate(F.spots): K.pad('back_%d' % (i + 1), 'back_cushion', (x, *F.foot), (F.pad_w, S['back_h_m'], S['back_m']), **dict({'lean_deg': S['lean_deg'], 'wrap_deg': round(wrap, 1), 'arch_m': K.look['arch_m'] if F.n < 3 else 0, 'corner_m': .10, 'corner_low_m': .03, 'puff_m': .006}, **k))
    r = 0.03; ye, ze = getattr(F, 'end', (F.arm - .03, F.back_z(F.arm - .03, .03))); w, t = K.look['rail_m']
    if K.names['arm'] == 'swept':
        zm = min(ze, F.back_z(ye, .5 * t) - .004); K.rod('rail_back', [(-F.x, ye, ze + .012), (-F.x * .55, ye, zm), (F.x * .55, ye, zm), (F.x, ye, ze + .012)], (t, w * .9), bend=.12, rings=2, section='square', cap='none', cap_foot='none')
        for i in range(F.mid): u = F.W * (i + 1.0) / (F.mid + 1) - F.W / 2; y, q = F.deck(-.5 * F.D - .026, -.02); K.rod('strut_%d' % i, [(u, y, q), (u, ye, zm - .004)], (.036, .026), section='square', up=(0, 0, 1), cap='none', cap_foot='none')
        return                                    # the pad stands on the rear rail and leans on this one
    top = F.foot[0] + S['back_h_m'] * .8 * math.cos(F.lean); y = top; z = F.back_z(y, .012); e = F.x + .012 if K.names['arm'] in ('flat', 'paddle', 'loop') else F.W / 2 - .03; flat = K.names['arm'] == 'flat'
    if K.names['arm'] in ('paddle', 'loop'): y, z = F.end[0], F.back_z(F.end[0], .012)
    K.rod('rail_back', [(-e, y, z), (e, y, z)], (t, w), section='square')
    y0 = F.foot[0] - .035
    for i, x in enumerate(x + a for x in F.spots for a in ((-S['seat_w_m'] * .26, S['seat_w_m'] * .26) if not flat else [S['seat_w_m'] * q for q in (-.36, -.12, .12, .36)])): K.rod('strut_%d' % i, [(x, y0, F.back_z(y0, .010)), (x, top, F.back_z(top, .010))], (w * .7, .026), section='square', up=(0, 0, 1), cap='none', cap_foot='none')


@part('back', 'loose', 'a loose square cushion for each seat against a rail')
def _loose(K): _wrapped(K, 0, corner_m=.05, arch_m=0, crown_m=K.look['crown_m'] * 1.4, puff_m=.012)


@part('back', 'yoke', 'two posts and a bent top rail that takes the shoulders')
def _yoke(K):
    F = K.F; top = F.H + K.S['back_h_m']; x, z = _rear_posts(K, top); y = top - .05; w = K.look['rail_m'][0]
    K.rod('yoke', [(-x - .012, y, z(y) + .012), (-x * .5, y + .006, z(y) - .022), (x * .5, y + .006, z(y) - .022), (x + .012, y, z(y) + .012)], (.027, w * 2.0), bend=.12, rings=3, section='square', role='panel', rests_on=['post_rear_left', 'post_rear_right']); y = F.H + K.S['back_h_m'] * .42; K.rod('rail_low', [(-x, y, z(y)), (x, y, z(y))], (.026, w * .8), section='square', cap='none', cap_foot='none')


@part('back', 'slats', 'two posts, a top rail and upright slats')
def _slats(K):
    F = K.F; top = F.H + K.S['back_h_m']; x, z = _rear_posts(K, top); n = max(3, int(2 * x / .15)); a, b = F.H + .06, top - .05; t = K.look['rail_m']
    for id, y in (('rail_top', b), ('rail_low', a)): K.rod(id, [(-x, y, z(y)), (x, y, z(y))], (t[1] * .96, t[0] * 1.6), section='square', cap='none', cap_foot='none')
    for i in range(n): u = (i + .5) / n * 2 - 1; K.rod('slat_%d' % i, [(u * x * .92, a, z(a)), (u * x * .92, b, z(b))], (.055, .025), section='square', up=(0, 0, 1), cap='none', cap_foot='none')


@part('back', 'ladder', 'two posts and boards across')
def _ladder(K):
    F = K.F; top = F.H + K.S['back_h_m']; x, z = _rear_posts(K, top); n = 2 if K.S['back_h_m'] < .42 else 3
    for i in range(n): y = F.H + K.S['back_h_m'] * (.30 + .62 * i / (n - 1.0)) - .02; e = K.rnd(-1, 1) * K.look['uneven_m']; K.rod('slat_%d' % i, [(-x, y - e, z(y)), (x, y + e, z(y))], (.026, .085 + .012 * i), section='square', cap='none', cap_foot='none')
    if F.n > 1:
        for i in range(1, F.n): u = -F.W / 2 + i * K.S['seat_w_m']; K.rod('post_mid_%d' % i, [(u, F.H - .06, z(F.H)), (u, top - .03, z(top - .03) - .008)], (K.look['leg_m'] * .8, .045), section='square', up=(0, 0, 1))


# ------------------------------------------------------------------ stretchers and tops
def _leg_at(K, sx, sz, w, d, y):
    """(x, z) of the corner leg on that side at that height: legs lean out, and a rail that ends where they start hangs in the air"""
    for p in K.pieces:
        if p['shape'] == 'leg' and p['at'][0] * sx > 0 and p['at'][2] * sz > 0 and abs(p['at'][0]) > .4 * w:
            r = (p['height_m'] + p['at'][1] - y) * math.tan(math.radians(p.get('splay_deg') or 0)); a = math.radians(p.get('out_deg') or 0); return p['at'][0] + r * math.cos(a), p['at'][2] + r * math.sin(a)
        if sz < 0 and p['id'] == 'post_rear_' + ('right' if sx > 0 else 'left'):
            for a, b in zip(p['points'], p['points'][1:]):
                if a[1] <= y <= b[1]: k = (y - a[1]) / max(1e-6, b[1] - a[1]); return a[0] + (b[0] - a[0]) * k, a[2] + (b[2] - a[2]) * k
    return sx * w / 2, sz * d / 2


@part('stretcher', 'box', 'rails between the legs, near the ground')
def _box(K, w, d, h):
    if 'ends' in K.has: return _beam(K, w, d, h)
    t = K.look['rail_m']; y = h * .28; r = (t[1] * .8, t[0] * .8); n = {'section': 'square', 'cap': 'none', 'cap_foot': 'none'}
    M = []
    for s, side in SIDES: a, b = _leg_at(K, s, -1, w, d, y), _leg_at(K, s, 1, w, d, y); K.rod('stretcher_' + side, [(a[0], y, a[1]), (b[0], y, b[1])], r, **n); M.append(((a[0] + b[0]) / 2, y, (a[1] + b[1]) / 2))
    K.rod('stretcher_mid', M[::-1], r, **n)


@part('stretcher', 'beam', 'one long beam between two ends, wedged outside them')
def _beam(K, w, d, h):
    if 'ends' not in K.has:                                                  # legs at the corners: a rail between each pair carries the beam
        t = K.look['leg_m'] * .6
        for s, side in SIDES: a, b = _leg_at(K, s, -1, w, d, h * .27), _leg_at(K, s, 1, w, d, h * .27); K.rod('stretcher_' + side, [(a[0], h * .27, a[1]), (b[0], h * .27, b[1])], (t, t * 1.3), section='square', cap='none', cap_foot='none'); w = max(w, a[0] + b[0])
        K.board('beam', (-w / 2, h * .27 - t * .4, -t * .55), (w / 2, h * .27 + max(t * .5, w / 36 - t * .4), t * .55), role='beam'); return
    e = w / 2 - min(.12, .15 * w) + (.10 if h > .6 else .05); K.board('beam', (-e, h * .40, -.025), (e, h * .40 + (.11 if h > .6 else .07), .025), role='beam')


@part('top', 'round', 'a round board')
def _round(K, w, d, h):
    t = K.look['board_m']; u = K.look['under']; K.add('top', 'plate', 'top', (0, h if u else h - t, 0), rot_deg=[0, 0, 180] if u else None, outline='round', sides=14 if w < .8 else 18, size_m=[w, d], thick_m=t, lie=True, bevel_m=t * .55 if u else t * .2, soft=not u, role='top')


@part('top', 'soft', 'a board with round corners, thin at its edge')
def _soft(K, w, d, h):
    t = K.look['board_m'] * (1.15 if w > 1.3 else 1); r = .22 * min(w, d); P = [(sx * (w / 2 - r) + r * math.cos(math.radians(a + b)), sy * (d / 2 - r) + r * math.sin(math.radians(a + b))) for sx, sy, a in ((1, -1, -90), (1, 1, 0), (-1, 1, 90), (-1, -1, 180)) for b in (0, 30, 60, 90)]
    u = K.look['under']; K.add('top', 'plate', 'top', (0, h if u else h - t, 0), rot_deg=[0, 0, 180] if u else None, outline='points', points=[list(p) for p in P], thick_m=t, lie=True, bevel_m=t * .5, role='top')


@part('top', 'plank', 'planks side by side, a hair apart, none quite like the next')
def _planks(K, w, d, h):
    t = K.look['board_m'] * 1.25; n = max(2, int(d / .27 + .5)); b = d / n
    for i, x in enumerate((-1, 1) if K.names['leg'] in ('slab', 'trestle') else ()): K.board('cleat_%d' % i, (x * (w / 2 - .39) - .035, h - t - .04, -d / 2 + .012), (x * (w / 2 - .39) + .035, h - t + .008, d / 2 - .012), role='beam')
    for i in range(n): e = K.rnd(-1, 1) * K.look['uneven_m']; K.add('top_%d' % (i + 1), 'plate', 'wood', (e * 1.5, h - t + e * .4, (i - (n - 1) / 2.0) * b), size_m=[w + 2 * e, b - .006], thick_m=t, lie=True, bevel_m=.008, soft=True, uneven_m=K.look['uneven_m'] * .5, role='top', rests_on=['cleat_0', 'cleat_1'] if K.names['leg'] in ('slab', 'trestle') else None)


@part('head', 'pads', 'an upholstered headboard, a pad for each sleeper')
def _pads(K, w, y, z):
    S = K.S; n = S['seats']; b = w / n
    for i in range(n): K.pad('head_%d' % (i + 1), 'back_cushion', ((i - (n - 1) / 2.0) * b, y, z), (b - 2 * K.look['bulge_m'] + .004, S['back_h_m'], S['back_m']), lean_deg=S['lean_deg'], corner_m=.09, panel=[1, 1], bulge_m=0, rests_on=['head_rail'])


@part('head', 'boards', 'a cut board between two posts')
def _boards(K, w, y, z):
    t = K.look['leg_m'] * 1.15; h = y + K.S['back_h_m']; K.has.add('rear'); K.add('head', 'plate', 'wood', (0, y - .12, z - t / 2), outline='arch', size_m=[w - .01, h - y + .15], thick_m=K.look['board_m'], role='panel')
    for s in (1, -1): K.rod('post_head_%s' % ('right' if s > 0 else 'left'), [(s * w / 2, 0, z - t / 2), (s * w / 2, h - .10, z - t / 2)], (t, t), section='square', up=(0, 0, 1))


# ------------------------------------------------------------------ the types
def _seat(K):
    F = K.F = _frame(K)
    for fit in ('seat', 'arm', 'back'): K.do(fit)
    rows = [r for r in ('front', 'rear') if r not in K.has]; a = K.look['leg_m']; h = getattr(F, 'under', None) or F.deck(0, -.025 if K.names['seat'] != 'plank' else -K.look['board_m'] * 1.1 + .004)[0]; w, d = F.W - 2 * a - (.03 if K.names['leg'] in ('raked', 'blade') else 0), F.D - 2 * a
    if K.names['leg'] in FOOTED or K.names['back'] in POSTS[1:]: i = .05 if K.names['seat'] == 'pad' and len(rows) == 2 else 0; w, d = 2 * F.x if len(rows) < 2 else F.W - a - i, F.D - a - i
    if K.names['arm'] == 'track': w += .12; h = F.y0 - .025
    if F.n > 2 and K.names['leg'] in FOOTED and not F.mid: F.mid = 1
    if rows: K.do('leg', w, d, h, rows, F.mid if len(rows) == 2 else 0)
    if F.mid and K.names['arm'] == 'swept':                                       # a long seat: legs in the middle, under the two rails
        for i in range(F.mid):
            for z, s in ((.37 * F.D, 'front'), (-.5 * F.D - .012, 'rear')): y, q = F.deck(z, -.03); K.add('leg_mid_%s_%d' % (s, i), 'leg', 'wood', (F.W * (i + 1.0) / (F.mid + 1) - F.W / 2, 0, q), height_m=y, top_m=a * .8, foot_m=a * .56, splay_deg=3, out_deg=90 if z > 0 else -90)
    if (K.names['leg'] != 'pedestal' or not rows) and K.names['seat'] not in ('platform', 'pebble') and K.names['arm'] not in ('track', 'block', 'loop', 'paddle', 'swept'): K.do('stretcher', w, d if 'rear' in rows else d + a, h)


def _top_m(K, w, h):
    """how thick the top is, or how far under its face the legs may end"""
    t = K.look['board_m']; return {'plank': t * 1.25, 'soft': t * (1.15 if w > 1.3 else 1), 'framed': max(.03, t * 1.1), 'moulded': t + .022, 'slab': t * (1.15 if w > 1.2 else 1), 'drum': min(.075, .2 * h), 'tray': .044}.get(K.names['top'], t)


def _table(K):
    w, d, h = (K.S[k] for k in ('width_m', 'depth_m', 'height_m')); leg = K.names['leg']; t = K.look['board_m']; a = K.look['leg_m']; K.do('top', w, d, h); T = _top_m(K, w, h)
    if leg == 'pedestal': K.do('leg', w, d, h - t * .9); return
    if leg in ('drum', 'fold'): K.do('leg', w - (.12 if leg == 'fold' else 0), d - (.14 if leg == 'fold' else 0), h - T + .004); return
    lean = leg in ('raked', 'blade', 'staked'); low = h - T + .004; g = .20 if lean and w > .8 else .05 if leg in FOOTED and leg != 'square' else .09; g = max(g, .16 * w) if K.names['top'] in ('leaf', 'round') else g; iw, idp = w - 2 * g, d - 2 * (min(g, .16) if K.names['top'] not in ('leaf', 'round') else g)
    if leg in ('slab', 'trestle'): K.do('leg', w - .36, d - .16, low); K.do('stretcher', w - .36, d, low); return
    if leg in ('frame', 'staked', 'log'): iw, idp = (w - 2 * g, d - 2 * g) if leg != 'frame' else (w - .16, d - .10); K.do('leg', iw, idp, low, mid=1 if leg == 'frame' and w > 2.2 else 0); K.do('stretcher', iw, idp, low) if h > .3 else None; return
    if h > .3: f = (.06 if h < .6 else .08) * (1.3 if K.look.get('carved') else 1); e = a * .15; f = max(f, iw / (17.0 if w > 1.5 else 9.0)) if leg == 'pier' else f; K.board('apron', (-iw / 2 - e, h - T - f, -idp / 2 - e), (iw / 2 + e, low - .008 if K.names['top'] in ('plank', 'moulded', 'slab', 'leaf', 'tray') else h - t * .9, idp / 2 + e), 'trim' if K.look.get('carved') else 'wood', role='beam')
    K.do('leg', iw, idp, low if leg in FOOTED else h - t - .02, mid=1 if leg == 'pier' and w > 1.5 else 0); K.do('stretcher', iw, idp, h) if h > .3 else None


def _desk(K):
    """a table with drawers in the knee's upper edge, the drawers on nodes"""
    w, d, h = (K.S[k] for k in ('width_m', 'depth_m', 'height_m')); leg = K.names['leg'] = K.names['leg'] if K.names['leg'] in FOOTED + ('raked', 'cabriole', 'staked') else 'frame' if K.look.get('metal_frame') else 'square'; K.do('top', w, d, h); T = _top_m(K, w, h); f = .125; b = K.look['board_m']; y = h - T - f + .002; n = max(1, int(w / .5 + .4)); g = .05 if leg in FOOTED else .10
    rows = K.req.get('rows') or [{'kind': 'drawer', 'cols': n, 'nodes': ['drawer_%d' % (i + 1) for i in range(n)]}]; p = K.add('case', 'panel_box', 'wood', (0, y, 0), size_m=[w - 2 * g + .01, f, d - 2 * g + .01], board_m=min(.03, b), rows=rows, pull=K.look.get('pull', 'knob'), metal=K.mat('metal'), front=K.mat('front'), role='panel'); K.nodes.update(obj_shapes.panel_nodes(p))
    a = K.look['leg_m']; K.do('leg', w - 2 * g - a, d - 2 * g - a, y + .004)
    if leg == 'frame' or K.names['stretcher'] == 'box': K.do('stretcher', w - 2 * g - a, d - 2 * g - a, y)


def _bed(K):
    S = K.S; n = S['seats']; w = n * S['seat_w_m'] if n == 1 else n * S['seat_w_m'] * .84; L, H, T = S['length_m'], S['height_m'], S['cushion_m']; a, b = K.look['leg_m'], min(.06, K.look['board_m']); y = H - T; r = .11; fw = w + .05; warm = K.look['section'] == 'soft'; block = K.look.get('stand') in ('block', 'platform')
    if block: e = .10 if K.look['stand'] == 'platform' and K.names['head'] == 'pads' else -.02; K.board('base', (-fw / 2 + e, 0, -L / 2 + e / 2), (fw / 2 - e, y - .05, L / 2 - e), 'front', role='foot'); K.board('deck', (-fw / 2 - .035, y - .06, -L / 2 - .02), (fw / 2 + .035, y + .02, L / 2 + .035), role='beam')
    else:
        for s, side in SIDES: K.board('side_' + side, (s * fw / 2 - b / 2, y - r + .05, -L / 2), (s * fw / 2 + b / 2, y + .05, L / 2), 'wood', role='beam')
        K.board('foot_board', (-fw / 2 - b / 2, y - r + .05 if warm else y - r, L / 2 - .001), (fw / 2 + b / 2, y + .05 if warm else y + .13, L / 2 + b), 'metal' if K.look.get('metal_frame') else 'wood', role='beam')
    K.pad('mattress', 'cushion', (0, y - .002, 0), (w + .010, T, L - .02), 'linen', crown_m=.014, bulge_m=0, seam='none', corner_m=.07, puff_m=0, panel=[1, 1], bottom=False, buttons=None); K.board('head_rail', (-fw / 2 - b / 2, y - r + .05, -L / 2 - b), (fw / 2 + b / 2, y + .05, -L / 2 + .001), role='beam'); K.do('head', fw, y + .02 if warm or K.names['head'] not in ('boards',) else H - .10, -L / 2 - .004); rows = [x for x in ('front', 'rear') if x not in K.has and not block]
    if warm and rows:
        K.do('leg', fw - .16, L - .3, y - r + .09, rows, 0)
        for i, z in enumerate((-1, 1)): K.board('slat_%d' % i, (-fw / 2, y - .055, z * (L - .3) / 2 - .035), (fw / 2, y, z * (L - .3) / 2 + .035), role='beam')
    elif rows:
        leg = K.names['leg']; tall = {'twist': .20, 'pillar': .16, 'square': .16, 'stem': 0, 'log': .20}.get(leg, 0) if not K.look.get('metal_frame') else 0; K.names['leg'] = leg if leg in FOOTED and leg != 'frame' else 'square'
        if K.look.get('metal_frame'): [K.rod('leg_front_' + side, [(s * fw / 2, 0, L / 2), (s * fw / 2, y + .02, L / 2)], (a, a), 'metal', section='square', up=(0, 0, 1), role='leg') for s, side in SIDES]
        else: K.do('leg', fw, L + b, y + .02 + tall, rows, 0)
        if K.look.get('metal_frame') and 'rear' in rows: [K.rod('leg_rear_' + side, [(s * fw / 2, 0, -L / 2 - b / 2), (s * fw / 2, y + .02, -L / 2 - b / 2)], (a, a), 'metal', section='square', up=(0, 0, 1), role='leg') for s, side in SIDES]
    if not block and not (warm and rows) and b < .055:                                             # between thin sides the mattress needs something under it
        for i, z in enumerate((-1, 1)): K.board('slat_%d' % i, (-fw / 2, y - .045, z * L * .32 - .035), (fw / 2, y, z * L * .32 + .035), role='beam')
    m = w / n
    for i in range(n): K.pad('pillow_%d' % (i + 1), 'cushion', ((i - (n - 1) / 2.0) * m, H + .012, -L / 2 + .27), (min(.62, m - .1), .10, .38), 'linen', rot_deg=[8, round(K.rnd(-4, 4), 1), 0], crown_m=.045, bulge_m=.02, corner_m=.05, puff_m=-.012, seam='none', panel=[1, 1], buttons=None, used=round(max(.2, K.wear), 2))
    l = L * .60; K.add('blanket', 'cloth', 'fabric', (0, H + .010, L / 2 - l / 2 - .016), size_m=[w + .008, l], drop_m=[.10, T * .9, 0, T * .9], fold_m=.02, fold_every_m=.7)


def _crown(K, w, d, h):
    """what a tall piece carries on its head"""
    c = K.look.get('crown', 'none'); f = d / 2; b = K.look['board_m']
    if c in ('cornice', 'crest'): K.add('cornice', 'plate', 'wood', (0, h - .004, 0), size_m=[w + .10, d + .06], thick_m=.055, lie=True, bevel_m=0, role='top'); K.board('moulding', (-w / 2 - .022, h - .040, -f - .010), (w / 2 + .022, h - .002, f + .018), 'trim' if c == 'crest' else 'wood', role='trim')
    if c == 'crest': K.crest('crest', (0, h + .048, f - .02), w * .62, .20, 0)
    if c == 'stepped': K.add('crown', 'plate', 'wood', (0, h - .004, f - .05), outline='points', points=[[x * w, y] for x, y in ((-.5, 0), (.5, 0), (.5, .06), (.34, .06), (.30, .12), (.15, .12), (.12, .17), (-.12, .17), (-.15, .12), (-.30, .12), (-.34, .06), (-.5, .06))], thick_m=.10, bevel_m=.014, role='trim'); K.add('badge', 'plate', 'band', (0, h + .012, f + .002), size_m=[w * .52, .095], thick_m=.014, role='trim', rests_on=['crown'])
    if c == 'leaf': K.add('crown', 'plate', 'wood', (0, h - .004, f - .02), outline='points', points=[[x * w, y] for x, y in ((-.5, 0), (.5, 0), (.5, .055), (.36, .070), (.22, .105), (.11, .165), (.04, .235), (0, .30), (-.04, .235), (-.11, .165), (-.22, .105), (-.36, .070), (-.5, .055))], thick_m=.045, bevel_m=0, role='trim'); K.add('crown_leaf', 'plate', 'trim', (0, h + .028, f + .0035), outline='points', points=[[x * .5, y] for x, y in ((0, 0), (.09, .055), (.10, .11), (0, .215), (-.10, .11), (-.09, .055))], thick_m=.016, role='trim', rests_on=['crown'])
    if c == 'horns': K.skull((0, h - .03, f + .012), .22)


def _shelf(K):
    w, d, h, n = (K.S[k] for k in ('width_m', 'depth_m', 'height_m', 'shelves')); t = K.look['board_m']; warm = K.look['section'] == 'soft'; f = .16 if warm else 0; b = t if warm else t * .8; form = K.look.get('open', 'boards'); a = K.look['leg_m']; u = K.look['uneven_m']
    if form == 'posts':                                                      # four uprights, boards housed between them: iron, hardwood or crooked poles
        metal = K.look.get('metal_frame'); log = K.names['leg'] == 'log'; a = a if metal else min(max(a, .042), .055) if not log else a; x, z = w / 2 - a / 2, d / 2 - a / 2; t = min(t, .055)
        for i, (sx, sz) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))): r = lambda k=1.5: K.rnd(-k, k) * u; e = K.rnd(0, .12) if log else 0; K.rod('post_%d' % i, [(sx * x + r(), 0, sz * z + r())] + ([(sx * x + r(), h * .5, sz * z + r())] if log else []) + [(sx * x + r(), h + e, sz * z + r())], (a, a), 'metal' if metal else 'wood', section='round' if log or metal else 'square', bend=.05 if log else 0, rings=2, up=(0, 0, 1), role='leg')
        for i in range(n):
            y = .10 + (h - .10 - t - (.10 if log else 0)) * i / (n - 1.0); e = K.rnd(-1, 1) * u; K.board('shelf_%d' % (i + 1), (-w / 2 + (a * .5 if metal else a * .3), y + e, -d / 2 + (.012 if metal else .006)), (w / 2 - (a * .5 if metal else a * .3), y + t * .8 + e, d / 2 - (.012 if metal else .006)), role='panel', rests_on=['post_0', 'post_1', 'post_2', 'post_3'])
        if metal: [K.rod('brace_%d' % i, [(-x, .14 if s > 0 else h - .10, -z - .004 - .013 * (s > 0)), (x, h - .10 if s > 0 else .14, -z - .004 - .013 * (s > 0))], (.028, .025), 'metal', section='square', cap='none', cap_foot='none') for i, s in enumerate((1, -1))]
        if log: [K.lash(i, (sx * x, h * .5, z), a * 1.1) for i, sx in enumerate((1, -1))]
        elif not metal: [K.rod('gallery_%s' % side, [(s * x, h * .5 + .06, -z), (s * x, h * .5 + .06, z)], (.026, .03), section='square', cap='none', cap_foot='none') for s, side in SIDES]
        _crown(K, w, d - .040, h - (.10 if log else 0)) if K.look.get('crown') != 'stepped' else None; return
    foot = K.look.get('stand', 'legs' if warm else 'plinth'); g = f if foot == 'legs' else 0; g = .13 if foot == 'legs' and not warm else g; s0 = 0 if foot == 'plinth' else g; k = .08 if s0 == 0 else 0
    for s, side in SIDES: K.board('side_' + side, (s * (w - b) / 2 - b / 2, s0, -d / 2), (s * (w - b) / 2 + b / 2, h, d / 2), role='panel')
    for i in range(n): y = s0 + k + (h - s0 - k - t) * (i / (n - 1.0)) ** (.9 if warm else 1); K.board('shelf_%d' % (i + 1), (-w / 2 + b * .4, y, -d / 2 + .004), (w / 2 - b * .4, y + t * .9, d / 2 - (.004 if i in (0, n - 1) else .02)), role='panel', rests_on=['side_left', 'side_right'])
    K.board('back', (-w / 2 + b * .8, s0 + .01, -d / 2 + .001), (w / 2 - b * .8, h - .01, -d / 2 + .026), role='panel')
    if K.look.get('open') == 'arch':                                          # a cut board under the top: the opening is an arch
        e = w / 2 - b * .5; q = .20; K.add('arch', 'plate', 'front', (0, h - q - t * .5, d / 2 - .022), outline='points', points=[[e - .004, q], [-e + .004, q]] + [[-x * (e - .004), y * q] for x, y in ((1, 0), (.93, .28), (.72, .58), (.40, .78), (0, .97), (-.40, .78), (-.72, .58), (-.93, .28), (-1, 0))], thick_m=.026, role='trim', rests_on=['side_left', 'side_right'])
    if foot == 'legs': K.names['leg'] = 'raked' if K.names['leg'] in ('pedestal', 'slab', 'trestle', 'drum', 'fold', 'frame') else K.names['leg']; K.do('leg', w - (.14 if warm else a), d - (.02 if warm else a), s0 + .004)
    _crown(K, w, d, h)


def _cabinet(K):
    w, d, h = (K.S[k] for k in ('width_m', 'depth_m', 'height_m')); warm = K.look['section'] == 'soft'; stand = K.look.get('stand', 'legs' if warm else 'plinth'); f = .17 if stand == 'legs' else .05 if stand == 'platform' else .07; c = max(2, int(w / .45 + .5)); T = K.look['board_m']; own = K.look.get('top_board', not warm and stand != 'platform')
    rows = K.req.get('rows') or [{'kind': 'drawer', 'cols': c, 'nodes': ['drawer_%d' % (i + 1) for i in range(c)]}, {'kind': 'door', 'h': 1.7, 'cols': c, 'nodes': ['door_%d' % (i + 1) for i in range(c)]}]; rows = [dict(r) for r in rows]; count = {}
    for r in rows:                                                                     # a drawer or door nobody named still opens
        if r.get('kind') in ('drawer', 'door') and 'nodes' not in r: i = count.get(r['kind'], 0); r['nodes'] = ['%s_%d' % (r['kind'], i + j + 1) for j in range(int(r.get('cols', 1)))]
        count[r.get('kind')] = count.get(r.get('kind'), 0) + int(r.get('cols', 1))
    crowned = K.look.get('crown', 'none') != 'none'; top = T * .8 if own and not crowned else 0; p = K.add('case', 'panel_box', 'wood', (0, f, 0), size_m=[w, h - f - top, d], board_m=min(.045, T), rows=rows, pull=K.look.get('pull', 'bar' if warm else 'knob'), metal=K.mat('metal'), front=K.mat('front'), face=K.look.get('face', 'flat' if warm else 'framed')); K.nodes.update(obj_shapes.panel_nodes(p))
    if top: K.add('top', 'plate', 'top', (0, h - top, .01), size_m=[w + .05, d + .05], thick_m=top, lie=True, bevel_m=min(.01, top * .3), role='top')
    if stand == 'legs': leg = K.names['leg'] = 'raked' if K.names['leg'] in ('pedestal', 'slab', 'trestle', 'drum', 'fold') else K.names['leg']; e = K.look['leg_m']; K.do('leg', w - (.24 if warm else e), d - (.12 if warm else e), f + .004)
    elif stand == 'feet':
        for i, (x, z, s) in enumerate(_corners(w - .10, d - .10, ('front', 'rear'), 0)): K.add('foot_%s_%d' % (s, i), 'turned', 'wood', (x, 0, z), turns=[['bun', 1, 1]], height_m=f + .004, radius_m=.052, sides=5, role='foot')
    elif stand == 'block':
        K.board('plinth', (-w / 2 - .03, 0, -d / 2), (w / 2 + .03, f + .004, d / 2 + .03))
        for s, side in SIDES: K.board('cap_' + side, (s * w / 2 - .055, h - top - .13, d / 2 - .055), (s * w / 2 + .022 if s > 0 else -w / 2 + .055, h - top - .002, d / 2 + .024), 'trim', role='trim') if s > 0 else K.board('cap_' + side, (-w / 2 - .022, h - top - .13, d / 2 - .055), (-w / 2 + .055, h - top - .002, d / 2 + .024), 'trim', role='trim')
    else: e = .02 if stand == 'plinth' else .05; K.board('plinth', (-w / 2 + e, 0, -d / 2 + .02), (w / 2 - e, f + .004, d / 2 - e))
    _crown(K, w, d, h)


def _chest(K):
    """body and lid; the lid turns on its node"""
    w, d, h = (K.S[k] for k in ('width_m', 'depth_m', 'height_m')); L = K.look; form = L.get('lid', 'flat'); q = {'vault': .20 * d + .08, 'flat': .055, 'gable': .16}[form]; b = min(.05 if K.names['leg'] != 'pier' else .068, max(.03, L['board_m'])); legs = L.get('stand') == 'legs' and L.get('chest_legs', True); f = .13 if legs else 0; straps = [.18, .82] if L.get('straps', True) else None; e = .02
    K.add('body', 'open_box', 'wood', (0, f, 0), size_m=[w - 2 * e, h - q - f, d - 2 * e], wall_m=b, straps=straps, iron=K.mat('trim') if straps else None, plinth_m=0 if legs else .05); K.add('lid', 'chest_lid', 'wood', (0, h - q, 0), size_m=[w, q, d], form=form, wall_m=min(b, q * .6), straps=straps, strap_m=.06 if straps else None, iron=K.mat('trim') if straps else None, lock=K.mat('trim') if straps else K.mat('metal'), node='lid')
    K.nodes['lid'] = {'move': 'turn', 'pivot': [0, round(h - q, 4), round(-d / 2, 4)], 'axis': [1, 0, 0], 'range': [-105, 0], 'motion': {'open_s': 0.7}}
    if legs: a = L['leg_m']; K.names['leg'] = K.names['leg'] if K.names['leg'] in FOOTED[:-1] + ('raked', 'cabriole') else 'square'; K.do('leg', w - 2 * e - a, d - 2 * e - a, f + .012)
    if L.get('panel') and not straps: K.add('panel', 'plate', 'band', (0, f + (h - q - f) * .22, d / 2 - e + .004), size_m=[w * .74, (h - q - f) * .56], thick_m=.014, role='trim', rests_on=['body'])


def _rug(K):
    w, d = K.S['width_m'], K.S['depth_m']; form = K.look.get('rug', 'rect'); m = K.mat('rug'); p = K.mats[m]
    if p['motif'] == 'rug':
        q = p.setdefault('params', {}); q['aspect'] = round(w / d, 2); q['worn'] = round(max(q.get('worn', .3), K.wear), 2)
        if 'picture' in K.req: q['pattern'] = K.req['picture']
    fringe = K.look.get('fringe_m', 0) if form == 'rect' else 0; K.add('rug', 'rug', 'rug', form=form, size_m=[w - 2 * fringe, d], fit=p['motif'] == 'rug', fringe_m=fringe, edge=K.mat('fringe') if fringe else None, sides=18 if form == 'round' else None, ripple_m=round(.02 * K.wear, 3) if form == 'rect' else 0, curl_m=round(.10 * max(0, K.wear - .4), 3) if form == 'rect' else 0, thick_m=K.look.get('rug_m', .014))


def _cushion(K): w, d, h = (K.S[k] for k in ('width_m', 'depth_m', 'height_m')); K.pad('cushion', 'cushion', (0, 0, 0), (w, h, d), 'pillow', crown_m=h * .34, bulge_m=.02, corner_m=.05 if K.look.get('cushion') != 'round' else .42 * min(w, d), corner_points=5 if K.look.get('cushion') == 'round' else None, puff_m=-.012 if K.look.get('cushion') != 'round' else 0, panel=[2, 2], bottom=True)


# ------------------------------------------------------------------ light: the same forms tall on the floor and small on a table
def _candles(K, at, n, r=.017, long=.13, spread=.2, sag=0.0):
    """n candles in their cups in a row (or a ring of 5 and more) on arms from `at`"""
    x, y, z = at; m = K.look.get('arm_wood') and 'wood' or 'metal'
    for i in range(n):
        a = math.tau * i / n; u = (0 if n == 1 else (i - (n - 1) / 2.0) / ((n - 1) / 2.0)) if n < 5 else math.cos(a); v = 0 if n < 5 else math.sin(a); X, Z = x + u * spread, z + v * spread; up = 0 if n < 5 and abs(u) > .5 else .05 if n > 2 and n < 5 else 0; t = max(.020, spread * .10)
        if abs(u) + abs(v) > .1: K.rod('arm_%d' % (i + 1), [(x, y - .05 - sag, z), (x + u * spread * .55, y - .075 - sag * 1.6, z + v * spread * .55), (X, y - .02, Z)], (t, t), m, bend=0, section='round', sides=4, cap='none', cap_foot='none')
        elif up or n == 1: K.rod('arm_%d' % (i + 1), [(x, y - .06, z), (X, y + up - .004, Z)], (t, t), m, section='round', sides=4, up=(0, 0, 1), cap='none', cap_foot='none')
        K.add('cup_%d' % (i + 1), 'turned', m, (X, y + up - .022, Z), turns=[['taper', 1, .45, 1]], height_m=.030, radius_m=r * 2.1, sides=6, role='trim'); K.add('candle_%d' % (i + 1), 'candle', 'wax', (X, y + up + .006, Z), height_m=long * K.rnd(.7, 1.05), radius_m=r, sides=5, flame=K.mat('flame'), role='trim', rests_on=['cup_%d' % (i + 1)])


def _shade(K, at, w, s, form='drum', mat='linen'):
    x, y, z = at; K.rod('spider', [(x - w * .455, y + s - .035, z), (x + w * .455, y + s - .035, z)], (.014, .014), 'metal', section='square', cap='none', cap_foot='none', role='trim', rests_on=['stem']); K.add('shade', 'vessel', mat, (x, y, z), form=form, size_m=[w, s], sides=12 if w > .3 else 9, wall_m=.008, light=True, role='trim', rests_on=['spider'])


def _lamp(K):
    h, w = K.S['height_m'], K.S['width_m']; small = h < .9; form = K.look.get('light', 'tripod'); a = K.look['leg_m']; m = 'metal' if K.look.get('lamp', 'wood') == 'metal' else 'wood'; warm = K.look['section'] == 'soft'; n = int(K.req.get('candles', K.look.get('candles', 3)))
    if form == 'tripod' and not small:
        t = max(.034, a * .8); s = .62 * w; hub = h - s - .06; r = .32
        for i in range(3): q = math.radians(90 + 120 * i); c, z = math.cos(q), math.sin(q); K.rod('leg_%d' % (i + 1), [(c * r, 0, z * r, t * .8, t * .8), (c * .022, hub, z * .022, t, t)], (t, t), section='round' if warm else 'square', cap='flat', role='leg')
        K.add('stem', 'turned', 'metal', (0, hub - .05, 0), turns=[['cylinder', 1, 1], ['cylinder', 1.6, .42]], height_m=s + .075, radius_m=.034, sides=8, role='beam'); _shade(K, (0, h - s, 0), w, s, 'drum' if warm else 'shade', 'linen'); return
    if form in ('tripod', 'stem', 'round'):                                              # a foot, a stem, a shade
        s = (.42 if small else .24) * h if form != 'round' else .5 * w; r = (.36 * w if small else .15) if form != 'round' else .30 * w; y = h - s
        if form == 'round': K.add('stem', 'turned', 'top', (0, 0, 0), turns=[['cylinder', .10, 1.0], ['taper', .70, .62, .42], ['taper', .24, .42, .30]], height_m=h - .04, radius_m=r, sides=10, role='leg'); K.add('shade', 'vessel', 'linen', (0, y, 0), form='profile', profile=[[1, 0], [.93, .45], [.66, .82], [.22, 1]], size_m=[w, s], sides=12, wall_m=.02, depth=.02, light=True, role='trim', rests_on=['stem']); return
        K.add('stem', 'turned', m, (0, 0, 0), turns=[['cylinder', .03, 1], ['taper', .03, .9, .20], ['taper', .80, .14, .10], ['cylinder', .14, .09]] if not small else [['cylinder', .06, .9], ['vase', .44, .95], ['ring', .06, .40], ['cylinder', .44, .14]], height_m=h - .02, radius_m=r, sides=8, role='leg'); _shade(K, (0, y, 0), w, s, 'drum', 'linen'); return
    if form == 'pipe':                                                      # iron tube that bends over, a bare bulb in a cup
        t = .034 if not small else .024; r = .17 if not small else .10; e = min(.30, .20 * h) if not small else .10; K.add('foot', 'turned', 'metal', (0, 0, e * .35), turns=[['cylinder', 1, 1], ['cylinder', .8, .5]], height_m=.05 if not small else .03, radius_m=r * 1.12, sides=8, role='foot'); K.rod('stem', [(0, .02, -e * .3), (0, h - .03, -e * .3), (0, h - .03, e), (0, h - .20 * (.6 if small else 1), e)], (t, t), 'metal', bend=.07 if not small else .04, rings=2, up=(0, 0, 1), section='round')
        s = .15 if not small else .10; y = h - .20 * (.6 if small else 1) - s + .02; K.add('shade', 'vessel', 'metal', (0, y, e), form='profile', profile=[[1, 0], [.95, .2], [.45, .72], [.22, 1]], size_m=[w * .82, s], sides=8, wall_m=.010, depth=.02, light=True, role='trim', rests_on=['stem']); K.add('bulb', 'turned', 'flame', (0, y - .020, e), turns=[['ball', 1, 1]], height_m=s * .80, radius_m=.034 if not small else .024, sides=6, role='trim', rests_on=['stem', 'shade']); return
    if form in ('candles', 'brazier'): K.klass = ''                             # no lamp with a shade, which is what the class "lamp" was measured on: only its kind judges it
    if form == 'candles':                                                     # a stand of iron, gold or wood with n candles
        foot = .26 if not small else .11; t = max(.026, a * .55) if not small else .020; y = h - .19 if not small else h - .15
        for i in range(3): q = math.radians(90 + 120 * i); c, z = math.cos(q), math.sin(q); K.rod('foot_%d' % (i + 1), [(c * foot, t * .4, z * foot, t * 1.1, t * .8), (c * foot * .55, foot * .42, z * foot * .55, t, t), (0, foot * .62, 0, t * 1.2, t * 1.2)], (t, t), m, bend=0, section='round', sides=5, cap='none', role='leg')
        K.add('stem', 'twist' if K.names['leg'] == 'twist' and not small else 'turned', m, (0, foot * .5, 0), **({'height_m': y - foot * .5, 'thick_m': .055, 'turn_deg': 900, 'rings': 11, 'blocks': [.05, .05], 'foot': False} if K.names['leg'] == 'twist' and not small else {'turns': [['taper', .5, .62, .5], ['taper', .04, .5, 1], ['taper', .04, 1, .5], ['taper', .42, .5, .62]], 'height_m': y - foot * .5, 'radius_m': t * 1.1, 'sides': 6}), role='beam')
        _candles(K, (0, y, 0), min(n, 3) if small else n, r=.019 if not small else .016, long=.15 if not small else .10, spread=w * .5 if not small else w * .42); return
    if form in ('paper', 'pierced'):                                          # four posts and panels a flame shines through
        s = .34 if not small else h * .74; e = w / 2 * (.8 if not small else .85); f = h - s - .05 if not small else 0; t = .028 if not small else .022; g = 'paper' if form == 'paper' else 'pierced'; mt = 'metal' if form == 'pierced' else 'wood'
        if not small:
            K.add('stem', 'turned', m, (0, .03, 0), turns=[['cylinder', .5, .5], ['ring', .03, 1], ['cylinder', .45, .5]], height_m=f - .02, radius_m=.034, sides=6, role='beam')
            for i, (x, z) in enumerate(((1, 0), (0, 1))): K.board('foot_%d' % i, (-x * .27 - z * .027, 0, -z * .27 - x * .027), (x * .27 + z * .027, .055 + .004 * i, z * .27 + x * .027), role='foot')
        K.board('tray', (-e - .02, f, -e - .02), (e + .02, f + .028, e + .02), mt, role='panel')
        for i, (x, z) in enumerate(((1, 1), (1, -1), (-1, -1), (-1, 1))): K.rod('post_%d' % i, [(x * e, f + .02, z * e), (x * e, f + s, z * e)], (t, t), mt, section='square', up=(0, 0, 1), cap='none', cap_foot='none')
        K.board('glow', (-e + .004, f + .026, -e + .004), (e - .004, f + s - .01, e - .004), g, role='panel'); K.add('roof', 'turned', mt, (0, f + s - .012, 0), turns=[['taper', .55, 1, .45], ['taper', .25, .30, .14], ['ball', .3, .20]], height_m=.10 if not small else h - f - s + .010, radius_m=(e + .03) * 1.30, sides=8, role='top'); return
    if form == 'brazier':                                                     # a bowl of coals on a pier or on lashed poles
        r = w / 2 if not small else w * .5; y = h - r * .9; log = K.names['leg'] == 'log'
        if log:
            for i in range(3): q = math.radians(90 + 120 * i); c, z = math.cos(q), math.sin(q); o = r * 1.05; K.rod('leg_%d' % (i + 1), [(c * o, 0, z * o, a, a), (-c * .03, y * .62, -z * .03, a * .9, a * .9), (-c * r * .72, h - r * .25, -z * r * .72, a * .8, a * .8), (-c * r * .8, h + r * .25, -z * r * .8, .006, .006)], (a, a), section='round', sides=5, bend=.03, rings=2, up=(0, 0, 1), role='leg')
            K.lash(0, (0, y * .62, 0), a * 2.2)
        else: b = max(.10, .30 * w); K.rod('pier', [(0, 0, 0, b * 1.9, b * 1.9), (0, y * .10, 0, b * 1.9, b * 1.9), (0, y * .18, 0, b, b), (0, y * .80, 0, b, b), (0, y * .92, 0, b * 1.5, b * 1.5), (0, y + r * .12, 0, b * 1.5, b * 1.5)], (b, b), section='square', up=(0, 0, 1), role='leg')
        K.add('bowl', 'vessel', 'metal', (0, y, 0), form='bowl', size_m=[2 * r, r * .9], sides=10, wall_m=.022, depth=.42, fill=K.mat('embers'), light=True, role='body', rests_on=['leg_1', 'leg_2', 'leg_3'] if log else ['pier']); return
    if form == 'stem_leaf':                                                  # a stem that grows out of three roots and bows over, a bud of light hanging from its tip
        t = a * (1.5 if not small else .6); r = .32 if not small else .14; o = w * (.62 if not small else .36)
        for i in range(3): q = math.radians(-90 + 120 * i); c, z = math.cos(q), math.sin(q); K.rod('root_%d' % (i + 1), [(c * r, .006, z * r, t * .3, t * .3), (c * r * .5, r * .16, z * r * .5, t * .8, t * .8), (0, r * .75, 0, t, t)], (t, t), section='round', sides=5, bend=0, cap='none', role='leg')
        K.rod('stem', [(0, r * .5, 0, t * 1.3, t * 1.3), (-o * .16, h * .40, 0, t, t), (-o * .12, h * .72, 0, t * .8, t * .8), (o * .16, h * .95, 0, t * .65, t * .65), (o * .55, h, 0, t * .5, t * .5), (o * .82, h * .955, 0, .008, .008)], (t, t), section='round', bend=.10 * h, rings=2, up=(0, 0, 1), cap='none', role='beam')
        if not small: [K.add('blade_%d' % i, 'plate', 'trim', (x, y * h, 0), rot_deg=[-18, 0, q], outline='points', points=[[p * .30, v * .30] for p, v in ((0, 0), (.20, .30), (.17, .62), (0, 1), (-.17, .62), (-.20, .30))], thick_m=.014, role='trim', rests_on=['stem']) for i, (x, y, q) in enumerate(((-o * .165, .44, 42), (-o * .135, .62, -46)))]
        L = .31 if not small else .13; y = h * .995 - L; K.add('bud', 'turned', 'paper', (o * .56, y - .012, 0), turns=[['spike', .001, .05]] and [['taper', .30, .10, .80], ['taper', .28, .80, 1.0], ['taper', .42, 1.0, .16]], height_m=L, radius_m=L * .36, sides=8, role='trim', rests_on=['stem']); K.add('cap', 'turned', 'metal', (o * .56, y + L * .62, 0), turns=[['taper', 1, 1, .15]], height_m=L * .40, radius_m=L * .36, sides=8, role='trim', rests_on=['stem']); return
    raise ValueError('look.light: %r is not one of tripod, stem, round, pipe, candles, paper, pierced, brazier, stem_leaf' % form)


def _holder(K):
    """something small with a flame, for a table or a hand"""
    h, w = K.S['height_m'], K.S['width_m']; form = K.look.get('candle', 'stick'); n = int(K.req.get('candles', 3 if form == 'branch' else 1)); f = K.mat('flame')
    if form == 'branch' or n > 1 and form == 'stick': K.look.update(light='candles', candles=n); K.S['width_m'] = max(w, .26); return _lamp(K)
    if form == 'lantern': K.look.update(light='pierced'); return _lamp(K)
    if form == 'paper': K.look.update(light='paper'); return _lamp(K)
    if form == 'dish': K.add('dish', 'vessel', 'metal', form='dish', size_m=[w, .030], sides=9, wall_m=.012, depth=.6); K.rod('ring', [(w * .44, .016, 0), (w * .62, .026, .030), (w * .80, .020, 0), (w * .62, .026, -.030)], (.012, .012), 'metal', section='round', sides=4, bend=.015, rings=2, closed=True, role='trim'); K.add('candle', 'candle', 'wax', (0, .012, 0), height_m=h - .09, radius_m=.021, sides=7, flame=f, rests_on=['dish']); return
    if form == 'block': b = w * .62; K.add('base', 'crate', 'wood', size_m=[w, h * .16, w], batten_m=0, role='foot'); K.rod('pier', [(0, h * .12, 0, b * 1.1, b * 1.1), (0, h * .24, 0, b * .8, b * .8), (0, h * .46, 0, b * .8, b * .8), (0, h * .54, 0, b * 1.2, b * 1.2)], (b, b), section='square', up=(0, 0, 1)); K.add('cup', 'crate', 'trim', (0, h * .52, 0), size_m=[b * 1.3, h * .10, b * 1.3], batten_m=0, role='trim'); K.add('candle', 'candle', 'wax', (0, h * .60, 0), height_m=h * .30, radius_m=.024, flame=f); return
    if form == 'skull': K.rod('jaw', [(0, 0, -w * .28, w * .62, w * .30), (0, .010, w * .22, w * .5, w * .26), (0, .012, w * .55, w * .34, w * .18)], (w, w), 'bone', section='square'); K.rod('skull', [(0, h * .22, -w * .36, w * .66, w * .62), (0, h * .24, w * .06, w * .80, w * .66), (0, h * .18, w * .42, w * .50, w * .40), (0, h * .15, w * .74, w * .36, w * .26)], (w, w), 'bone', section='round', sides=8, bend=0); [K.rod('horn_' + side, [(s * w * .30, h * .34, -w * .16, w * .22, w * .22), (s * w * .78, h * .40, -w * .10, w * .16, w * .16), (s * w * 1.05, h * .70, w * .02, .004, .004)], (.03, .03), 'bone', sides=5, bend=.03, rings=2, cap='none', role='trim') for s, side in SIDES]; K.add('candle', 'candle', 'wax', (0, h * .38, -w * .05), height_m=h * .34, radius_m=.024, flame=f); return
    if form == 'cup': K.add('cup', 'vessel', 'top', form='cup', size_m=[w * .8, h * .5], sides=9, wall_m=.014, depth=.5, fill=K.mat('wax')); K.add('candle', 'candle', 'wax', (0, h * .24, 0), height_m=h * .44, radius_m=.024, flame=f, rests_on=['cup']); return
    K.add('stick', 'turned', 'metal', turns=[['bun', .10, 1], ['cove', .10, .55], ['vase', .55, .40], ['ring', .08, .52], ['dish', .17, .62]], height_m=h * .56, radius_m=w * .42, sides=8, role='leg'); K.add('candle', 'candle', 'wax', (0, h * .55, 0), height_m=h * .33, radius_m=.018, flame=f, rests_on=['stick'])


MAKE = dict({k: _seat for k in SEATING}, **{k: _table for k in TABLES}, bed=_bed, shelf=_shelf, cabinet=_cabinet, floor_lamp=_lamp, table_lamp=_lamp, desk=_desk, chest=_chest, rug=_rug, cushion=_cushion, candle_holder=_holder); CLASS = dict(SEATING, side_table='table', coffee_table='table', dining_table='table', bed='bed', shelf='shelf', cabinet='cabinet', floor_lamp='lamp', desk='cabinet', rug='rug', cushion='cushion')


# ------------------------------------------------------------------ the request
def styles():
    """the names with a file of their own"""
    return sorted(f[:-5] for f in os.listdir(STYLES) if f.endswith('.json') and f[0] != '_')


def presets():
    with open(os.path.join(STYLES, '_presets.json'), encoding='utf-8') as f: return json.load(f)


def resolve(name):
    """(the row of the index, or None for a file only; the file's name) of a style by its id, its name, an alias or a loose word"""
    P = presets(); say = ' '.join(str(name).lower().replace('_', ' ').replace('-', ' ').split()); norm = lambda s: ' '.join(str(s).lower().replace('_', ' ').replace('-', ' ').split()); R = {r['id']: r for r in P['styles']}
    if name in styles(): return next((r for r in P['styles'] if r['status'] == 'built' and r['style'] == name), None), name
    r = R.get({norm(k): v for k, v in P['words'].items()}.get(say)) or next((r for r in P['styles'] if say in [norm(x) for x in [r['id'], r['name']] + r['aliases']]), None)
    if not r: raise ValueError('style: no %r; built are %s; "lp furnish --styles" lists the rest; or give a path to a .json' % (name, ', '.join(styles())))
    if r['status'] == 'not_yet': raise ValueError('style: %s is not built yet: %s' % (r['id'], r['why']))
    return r, r['style']


def load(style, at='.'):
    if isinstance(style, dict): st = style
    else:
        r = None
        if str(style).endswith('.json'):
            p = os.path.join(at, style)
            if not os.path.isfile(p): raise ValueError('style: no file %r' % style)
        else: r, f = resolve(style); p = os.path.join(STYLES, f + '.json')
        with open(p, encoding='utf-8') as f: st = json.load(f)
        if r and r['status'] == 'roughly':                                        # the nearest built one in this one's colours, with the parts it names
            o = r['over']; st['name'] = r['id']; st['status'] = 'roughly'; st['woods'], st['colours'] = o['woods'], o['colours']; st['metals'] = o.get('metals') or st['metals']; st['default'] = dict(st['default'], **o['default']); st['parts'] = dict(st['parts'], **o.get('parts', {})); st['look'] = dict(st['look'], **o.get('look', {})); more = st.get('more') or {}; wood = st['woods'][st['default']['wood']]; tint = [o['colours'][k] for k in sorted(o['colours'])]
            for t in st['types'].values():
                for fit in o.get('parts', {}): (t.get('parts') or {}).get(fit) not in (None, 'none') and t['parts'].pop(fit)
                for k in o.get('look', {}): (t.get('look') or {}).pop(k, None)
            for k in ('front', 'top'):
                if isinstance(more.get(k), dict) and more[k]['motif'].startswith('wood'): more[k] = wood
            if (more.get('rug') or {}).get('motif') == 'rug': a = st['colours'][st['default']['colour']]; more['rug']['tint'] = {'fabric': a, 'accent': tint[0] if tint[0] != a else _faded(a, .5), 'third': '#a8946a'}
            elif st['look'].get('rug') == 'skin' and (more.get('rug') or {}).get('motif') != 'hide': more['rug'] = {'motif': 'hide', 'tile_m': .7}
    miss = [k for k in ('name', 'woods', 'fabrics', 'metals', 'colours', 'default', 'parts', 'look') if k not in st]
    if st.get('style_version') != 1 or miss: raise ValueError('style: %s' % ('missing ' + ', '.join(miss) if miss else '"style_version" must be 1'))
    return st


def _guest(st, g, at):
    """a host gives the shapes, a guest lends what is named: a pool of materials, or its parts for a fit"""
    if not isinstance(g, dict) or not g.get('style') or not isinstance(g.get('take'), list): raise ValueError('guest: {"style": a style, "take": [one or two of woods, fabrics, colours, metals, arm, back, head, top]}')
    if len(g['take']) > 2: raise ValueError('guest.take: %d things; at most two, or neither style is the host' % len(g['take']))
    other = load(g['style'], at); st = json.loads(json.dumps(st)); held = [x for x in g['take'] if x in ('leg', 'seat', 'stretcher')]
    if held: raise ValueError('guest.take: %s carries the piece, and stays the host\'s; take arm, back, head or top, or colours and materials' % ' and '.join(held))
    if st.get('sits', 'chair') != other.get('sits', 'chair') and any(x in FITS for x in g['take']): raise ValueError('guest.take: %s sits %s and %s sits %s; only colours and materials pass between them' % (st['name'], st.get('sits', 'chair'), other['name'], other.get('sits', 'chair')))
    for x in g['take']:
        if x in ('woods', 'fabrics', 'colours', 'metals'): st[x] = dict(other[x], **{a: b for a, b in st[x].items() if a not in other[x]}); k = {'woods': 'wood', 'fabrics': 'fabric', 'colours': 'colour', 'metals': 'metal'}[x]; st['default'][k] = other['default'].get(k, st['default'][k])
        elif x in FITS:
            st['parts'][x] = other['parts'].get(x, ['none'])
            for n in set(st.get('types') or {}) | set(other.get('types') or {}):                   # as the guest builds that type; a stool of the host stays without a back
                own = st.setdefault('types', {}).setdefault(n, {}).setdefault('parts', {}); its = ((other.get('types') or {}).get(n, {}).get('parts') or {}).get(x)
                if own.get(x) != 'none': own.pop(x, None); own.update({x: its} if its else {})
        else: raise ValueError('guest.take: %r is not one of woods, fabrics, colours, metals, %s' % (x, ', '.join(FITS)))
    return st


SPAN = {'width_m': (.02, 12), 'depth_m': (.02, 12), 'height_m': (.02, 12), 'length_m': (.02, 12)}                       # no thing of ours is smaller or larger than this; what stands in a room keeps to the second
SPAN_IN = {'width_m': (.05, 8), 'depth_m': (.05, 6), 'height_m': (.05, 3.2)}
OWN = {'bed': {'length_m': (1.1, 2.6), 'seat_w_m': (.5, 1.3)}, 'shelf': {'shelves': (1, 14), 'width_m': (.2, 6), 'depth_m': (.1, 1)}, 'chest': {'width_m': (.2, 2.4), 'depth_m': (.15, 1.2), 'height_m': (.12, 1.4)}}


def faults(req, K=None):
    """[text]: what is wrong with a request; with K, with the sizes it came to"""
    t = req.get('furnish'); err = []; own = [k for k in TYPES.get(t, ()) if k != 'look']
    if t not in TYPES: return ['furnish: %r is not one of %s' % (t, ', '.join(sorted(TYPES)))]
    err += ['%s: not a word of a %s; it takes %s' % (k, t, ', '.join(sorted(set(SAYS) | set(own)))) for k in sorted(set(req) - set(SAYS) - set(own))]; f = req.get('form')
    if t in FORMS and f is not None and f not in FORMS[t]: err.append('form: %r is not one of %s' % (f, ', '.join(FORMS[t])))
    err += ['%s: not %s' % (k, json.dumps(req[k])[:30]) + (', but a table: {...}' if k in ('parts', 'look') else ', but a text') for k in ('parts', 'look', 'name', 'wood', 'metal', 'top') if req.get(k) is not None and not isinstance(req[k], dict if k in ('parts', 'look') else (str, dict) if k != 'name' else str)]
    err += ['%s: a whole number' % k for k in ('seed', 'shelves') if req.get(k) is not None and (isinstance(req[k], bool) or not isinstance(req[k], (int, float)) or req[k] != int(req[k]))]
    if err: return err
    err += ['%s: a number' % k for k in own if k in req and k.rsplit('_', 1)[-1] in ('m', 'deg') and (isinstance(req[k], bool) or not isinstance(req[k], (int, float)))]
    if 'wear' in req and not (isinstance(req['wear'], (int, float)) and 0 <= req['wear'] <= 1): err.append('wear: 0 new to 1')
    for f, n in (req.get('parts') or {}).items():
        if f not in FITS: err.append('parts.%s: not one of %s' % (f, ', '.join(FITS)))
        elif n != 'none' and n not in PARTS[f]: err.append('parts.%s: %r is not one of none, %s' % (f, n, ', '.join(sorted(PARTS[f]))))
    if not K: return err
    n = K.S.get('seats', 1)
    if not isinstance(n, int) or not 1 <= n <= 8: err.append('seats: 1 to 8, whole')
    err += ['%s: over 0' % k for k, v in K.S.items() if k.endswith('_m') and v is not None and not v > 0]
    err += ['%s: %g; a %s has %g to %g' % (k, K.S[k], t.replace('_', ' '), a, b) for k, (a, b) in {**SPAN, **({} if t in KIND else SPAN_IN), **OWN.get(t, {})}.items() if K.S.get(k) is not None and isinstance(K.S[k], (int, float)) and K.S[k] > 0 and not a <= K.S[k] <= b]
    with open(os.path.join(HERE, 'structure', 'human.json'), encoding='utf-8') as f: H = json.load(f)
    G = H['seat'].get(SEATING.get(t)) or {}
    for k, g in (('seat_h_m', 'height'), ('seat_d_m', 'depth'), ('arm_m', 'arm'), ('lean_deg', 'lean')):
        if g in G and not (g == 'arm' and K.names['arm'] == 'none' or g == 'lean' and K.names['back'] == 'none') and not G[g]['s'][0] <= K.S[k] <= G[g]['s'][1]: err.append('%s: %s; a person can use %s to %s' % (k, K.S[k], *G[g]['s']))
    if t in SEATING and not .22 <= K.S['seat_w_m'] <= .8: err.append('seat_w_m: %s for one person; 0.22 to 0.8, and "seats" for more of them' % K.S['seat_w_m'])
    if t in TABLES and not any(a <= K.S['height_m'] <= b for a, b in H['top']['table']['height']['s']): err.append('height_m: %s; a table is %s' % (K.S['height_m'], ' or '.join('%s to %s' % tuple(r) for r in H['top']['table']['height']['s'])))
    if t in SEATING and K.names['seat'] == 'none': err.append('parts.seat: a seat needs one')
    if t in TABLES and K.names['top'] == 'none': err.append('parts.top: a table needs one')
    return err


FOLDS = [('metal', 'steel'), ('metal', 'iron'), ('brass', 'metal'), ('stone', 'masonry'), ('rope', 'canvas'), ('rope', 'fabric'), ('rope', 'wood'), ('rope', 'timber'), ('pillow', 'fabric'), ('wax', 'linen'), ('wood', 'iron'), ('timber', 'iron'), ('wood', 'metal'), ('metal', 'wood'), ('metal', 'timber'), ('front', 'wood'), ('linen', 'fabric'), ('stone', 'wood'), ('stone', 'timber')]     # which small material gives way to which, in this order, when a piece has more than its kind may; a style's own "fold" comes first
KEEPS = dict.fromkeys(('wood', 'timber'), ('floor_lamp', 'table_lamp', 'candle_holder', 'brazier'))                 # wood gives way only where it is a candle's stand or a basket's pole


def _settle(d, K):
    """what is only known when the whole piece stands: no more materials than its kind may have, and its lowest corner on the ground"""
    registry = scn_registry
    most = fx.load(os.path.join(os.path.dirname(HERE), 'targets.json'))['scn_materials']['limits'][d['kind']]; P = d['bases']['main']['pieces']
    def uses(): return [(p, k) for p in P for k, v in registry.SHAPES[p['shape']]['keys'].items() if v[0] == 'material' and p.get(k)] + [(p, 'material') for p in P if p.get('material')]
    for a, b in [tuple(x) for x in K.style.get('fold', [])] + FOLDS:
        U = uses(); L = {p[k] for p, k in U}
        if len(L) <= most: break
        if a not in L or b not in L or a in KEEPS and d['furnish']['furnish'] not in KEEPS[a]: continue
        for p, k in U:
            if p[k] == a: p[k] = b
    L = {p[k] for p, k in uses()}; d['materials'] = {k: v for k, v in d['materials'].items() if k in L}
    if 'wall' in K.has: return d
    y = min(p[1] for p in scenery.assemble(scenery.Species(json.loads(json.dumps(d))), 0).mesh()['P'])
    if abs(y) > .002:
        for p in P: p['at'] = [p['at'][0], round(p['at'][1] - y, 4), p['at'][2]] if p.get('at') else [0, round(-y, 4), 0]
        for n in (d.get('nodes') or {}).values(): n['pivot'] = [n['pivot'][0], round(n['pivot'][1] - y, 4), n['pivot'][2]]
    return d


def furnish(req, style=None, at='.'):
    """a species, ready for lp scn. Raises ValueError with every fault. style: over the request's own"""
    if not isinstance(req, dict): raise ValueError('a request is an object: {"furnish": "stool", ...}, not %s' % json.dumps(req)[:40])
    req = dict(req, furnish=ALIAS.get(req.get('furnish'), req.get('furnish'))); err = faults(req)
    if err: raise ValueError('; '.join(err))
    named = req.get('style') or 'larkwood'; st = load(style or named, at); st = _guest(st, req['guest'], at) if req.get('guest') else st
    for k, pool in (('wood', 'woods'), ('fabric', 'fabrics'), ('metal', 'metals'), ('top', 'woods')):          # also where this piece has no use for it: a misspelt word is told, never passed over
        if isinstance(req.get(k), str) and req[k] not in (st.get(pool) or {}): raise ValueError('%s: %r is not one of %s' % (k, req[k], ', '.join(sorted(st.get(pool) or {}))))
    K = Kit(req, st); err = faults(req, K)
    if err: raise ValueError('; '.join(err))
    MAKE[req['furnish']](K)
    if req.get('guest') and set(req['guest']['take']) & set(FITS):                  # a joint that the host's own parts would cover is open to the eye beside a guest's
        for p in K.pieces:
            for c in ('cap', 'cap_foot'):
                if p.get(c) == 'none': p[c] = 'flat'
            if p.get('bottom') is False: p['bottom'] = True
    keep = dict(req, style=st['name'] if isinstance(named, dict) or style else named)
    if st.get('status'): keep['status'] = st['status']
    out = {'scn_version': 1, 'name': req.get('name') or '%s-%s' % (st['name'], req['furnish'].replace('_', '-')), 'kind': KIND.get(req['furnish'], ('furniture',))[0], 'materials': K.mats, 'bases': {'main': {'pieces': K.pieces}}, 'furnish': keep}
    c = CLASS.get(req['furnish']) if K.klass is None else K.klass; c = 'ornate_' + c if K.look.get('ornate') and 'ornate_' + str(c) in ORNATE else c
    if c: out['class'] = c
    if K.nodes: out['nodes'] = K.nodes
    ids = {p['id'] for p in K.pieces}; held = {'materials': dict(st.get('stuff') or {}), 'parts': {n: {'mass_kg': .15} for n in ('glow', 'shade', 'bud', 'cap', 'bulb') if n in ids}}             # what a picture does not tell the judge of what stands: gilding is oak under gold leaf, a lantern is paper round air
    out = _settle(out, K); held['materials'] = {k: v for k, v in held['materials'].items() if k in out['materials']}; held = {k: v for k, v in held.items() if v}
    if K.has & {'lean', 'hung'}: held['on'] = 'wall'
    if held: out['support'] = held
    return out


def furnish_all(req, style=None, at='.'):
    """[species] of a request, or of a set of matching pieces: every word said for the set goes to each piece that has it, and a piece may say its own"""
    if not isinstance(req, dict) or req.get('furnish') != 'set': return [furnish(req, style, at)]
    L = req.get('pieces') or SETS.get(req.get('set', 'lounge'))
    if not isinstance(L, list): raise ValueError('set: %r is not one of %s; or give "pieces"' % (req.get('set'), ', '.join(sorted(SETS))))
    out = []; own = {k: v for k, v in req.items() if k not in ('furnish', 'set', 'pieces', 'name')}; used = {}
    for p in L:
        p = dict(p) if isinstance(p, dict) else {'furnish': p}; t = p['furnish'] = ALIAS.get(p.get('furnish'), p.get('furnish')); err = faults(dict({k: v for k, v in own.items() if k in SAYS}, **p)); size = {k: v for k, v in own.items() if k in SAYS or k in TYPES.get(t, ())}
        if err: raise ValueError('pieces: ' + '; '.join(err))
        n = used[t] = used.get(t, 0) + 1; name = '%s-%s%s' % (req.get('name') or (own['style'] if isinstance(own.get('style'), str) and not own['style'].endswith('.json') else 'set'), t.replace('_', '-'), '-%d' % n if n > 1 else ''); out.append(furnish(dict(size, name=name.replace(' ', '-'), **p) if 'name' not in p else dict(size, **p), style, at))
    wrong = sorted(k for k in own if k not in SAYS and not any(k in TYPES.get(s['furnish']['furnish'], ()) for s in out))
    if wrong: raise ValueError('set: no piece of it knows %s' % ', '.join(wrong))
    return out


def main(argv):
    if argv[:1] == ['--parts']:
        for f in FITS: print(f); [print('  %-9s %s' % (n, a)) for n, (_, a) in PARTS.get(f, {}).items()]
        return 0
    if argv[:1] == ['--styles'] and argv[1:]:
        try: r, _ = resolve(argv[1]); st = load(argv[1], '.')
        except (ValueError, fx.FxError) as e: print('error: %s' % e); return 1
        print('%s (%s): %s' % (r['id'], r['status'], r['recognise']))
        for k in ('woods', 'fabrics', 'metals'): print('  %-8s %s' % (k, ', '.join(sorted(st.get(k) or {})) or 'none'))
        print('  %-8s %s' % ('colours', ', '.join('%s %s' % x for x in sorted((st.get('colours') or {}).items())))); print('  %-8s %s' % ('usual', ', '.join('%s %s' % x for x in sorted((st.get('default') or {}).items())))); return 0
    if argv[:1] == ['--styles']:
        P = presets(); own = {r['style'] for r in P['styles'] if r['status'] == 'built'}
        for s in ('built', 'roughly', 'not_yet'): print(s); [print('  %-22s %s' % (r['id'], {'built': r['recognise'], 'roughly': 'from %s. %s' % (r.get('style'), r['recognise']), 'not_yet': r.get('why')}[s])) for r in P['styles'] if r['status'] == s]
        print('files with no row above: %s' % ', '.join(sorted(set(styles()) - own))); print('loose words: %s' % ', '.join('%s = %s' % x for x in sorted(P['words'].items()))); return 0
    if argv[:1] == ['--types']:
        print('furniture: %s' % ', '.join(sorted(set(TYPES) - set(KIND)))); print('sets: %s' % ', '.join('%s (%s)' % (k, ' '.join(x if isinstance(x, str) else x['furnish'] for x in v)) for k, v in SETS.items() if k != 'all')); [print('  %-12s %-5s %s%s' % (t, KIND[t][0], ABOUT[t], '; form: ' + ', '.join(FORMS[t]) if t in FORMS else '')) for t in KIND]; return 0
    if not 1 <= len(argv) <= 2: print(__doc__); return 2
    many = False; said = lambda e: (print('\n'.join('error: %s' % x for x in getattr(e, 'errors', None) or [e])), 1)[1]
    try:
        with open(argv[0], encoding='utf-8-sig') as f: req = json.load(f)
    except (OSError, ValueError) as e: return said('%s: %s' % (argv[0], e))
    many = isinstance(req, list) or isinstance(req, dict) and req.get('furnish') == 'set'; at = os.path.dirname(os.path.abspath(argv[0]))
    try: S = [s for r in (req if isinstance(req, list) else [req]) for s in furnish_all(r, at=at)]
    except (ValueError, fx.FxError) as e: return said(e)
    used = set()
    for s in S:
        text = json.dumps(s, indent=1); p = argv[1] if len(argv) > 1 else None
        if p and many:                                                       # a name is a person's: it stays in the folder, and two of one name are two files
            n = stem = re.sub(r'[^A-Za-z0-9_.-]+', '-', s['name']).strip('.-') or 'piece'; k = 2
            while n.lower() in used: n = '%s-%d' % (stem, k); k += 1
            used.add(n.lower()); p = os.path.join(p, n + '.json')
            if n != s['name']: s['name'] = n; text = json.dumps(s, indent=1)
        try:
            if p: os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True); open(p, 'w', encoding='utf-8', newline='\n').write(text + '\n'); print(p)
            else: print(text)
        except OSError as e: return said(e)
    return 0


from lowpoly import obj_parts, obj_props                            # the parts past the first two styles; they need part() and Kit from above
if __name__ == '__main__': from lowpoly import obj_furniture as whole; sys.exit(whole.main(sys.argv[1:]))

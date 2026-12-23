"""Furniture from one style: furnish(request, style) gives an ordinary species (lp scn builds, checks and exports it), put together from the shapes in obj_shapes.py. Standard library only.

  python -I obj_furniture.py <request.json> [species.json]     a request, or a list of them: then the second is a folder
  python -I obj_furniture.py --parts                           every part there is, by where it fits
  furnish({"furnish": "sofa", "style": "larkwood", "seats": 2, "fabric": "velvet", "colour": "ink", "wood": "oak", "seed": 3})

A STYLE is a file (profiles/furniture/<name>.json, or a path): its woods, fabrics, metals and colours; the look every part takes its thicknesses, sections and leans from; the pool of parts for each fit;
and, for each type, what differs. One style file so gives a whole set. THE REQUEST may say:
  style      a style's name, a path, or the style itself        guest   {"style": another, "take": ["fabrics", "colours", "woods", "back", ...]}: a host gives the shape, a guest lends colours or parts
  seats      1, 2, 3 ... more of the same: a wider seat gets more cushions, longer rails, legs in the middle; nothing is stretched        parts   {"leg": "blade"}: a part by name; otherwise the seed picks one from the pool
  wood, fabric, metal    a name in the style, or a material as in a species        colour   a name in the style, or "#rrggbb"; it goes in as a tint, so an engine recolours it without a new material
  wear       0 new to 1: worn finish, sunken cushions, uneven boards        buttons, seam, look     the look changed for this piece
  and any size below, in metres and degrees. Sizes for sitting are held against profiles/structure/human.json: a style may be odd, a seat may not.

FITS: leg, arm, back, seat, stretcher, top, head. A part is a function of the whole piece's sizes (@part below), so any goes with any other: that is what lets styles mix."""
import json, math, os, sys

if __name__ == '__main__': sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lowpoly import fx, obj_shapes, scenery

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'profiles'); STYLES = os.path.join(HERE, 'furniture')
PARTS = {}; FITS = ('leg', 'arm', 'back', 'seat', 'stretcher', 'top', 'head')
POSTS = ('yoke', 'slats', 'ladder')                                  # the backs whose posts are the rear legs
SEATING = {'lounge_chair': 'lounge', 'sofa': 'sofa', 'dining_chair': 'chair', 'stool': 'stool', 'bench': 'bench'}; TABLES = ('side_table', 'coffee_table', 'dining_table')
TYPES = {                                                               # what a type is unless its style or the request says otherwise; [low, high]: the seed picks
    'lounge_chair': {'seats': 1, 'seat_h_m': 0.43, 'seat_d_m': 0.54, 'seat_w_m': 0.58, 'arm_m': 0.17, 'tilt_deg': 5, 'lean_deg': 18, 'back_h_m': 0.51, 'cushion_m': 0.14, 'back_m': 0.115},
    'sofa': {'seats': 2, 'seat_h_m': 0.44, 'seat_d_m': 0.58, 'seat_w_m': 0.64, 'arm_m': 0.17, 'tilt_deg': 4, 'lean_deg': 16, 'back_h_m': 0.50, 'cushion_m': 0.15, 'back_m': 0.125},
    'dining_chair': {'seats': 1, 'seat_h_m': 0.45, 'seat_d_m': 0.43, 'seat_w_m': 0.47, 'arm_m': 0.20, 'tilt_deg': 2, 'lean_deg': 10, 'back_h_m': 0.36, 'cushion_m': 0.05, 'back_m': 0.05},
    'stool': {'seats': 1, 'seat_h_m': 0.45, 'seat_d_m': 0.36, 'seat_w_m': 0.40, 'arm_m': 0.2, 'tilt_deg': 0, 'lean_deg': 0, 'back_h_m': 0.3, 'cushion_m': 0.05, 'back_m': 0.05},
    'bench': {'seats': 2, 'seat_h_m': 0.45, 'seat_d_m': 0.34, 'seat_w_m': 0.62, 'arm_m': 0.2, 'tilt_deg': 0, 'lean_deg': 8, 'back_h_m': 0.4, 'cushion_m': 0.05, 'back_m': 0.05},
    'side_table': {'width_m': 0.46, 'depth_m': 0.46, 'height_m': 0.52}, 'coffee_table': {'width_m': 1.1, 'depth_m': 0.58, 'height_m': 0.42}, 'dining_table': {'width_m': 1.7, 'depth_m': 0.85, 'height_m': 0.74},
    'bed': {'seats': 1, 'seat_w_m': 0.92, 'length_m': 1.98, 'height_m': 0.50, 'cushion_m': 0.20, 'back_h_m': 0.55, 'lean_deg': 8, 'back_m': 0.08},
    'shelf': {'width_m': 0.85, 'depth_m': 0.36, 'height_m': 1.75, 'shelves': 5}, 'cabinet': {'width_m': 1.3, 'depth_m': 0.42, 'height_m': 0.72}, 'floor_lamp': {'height_m': 1.52, 'width_m': 0.40}}
SAYS = ('furnish', 'style', 'guest', 'name', 'seed', 'parts', 'wood', 'fabric', 'metal', 'colour', 'wear', 'look', 'buttons', 'seam', 'rows')


def part(fit, name, about):
    def add(f): PARTS.setdefault(fit, {})[name] = (f, about); return f
    return add


# ------------------------------------------------------------------ the piece while it is made
class Kit:
    """the sizes (as attributes), the look, and the pieces so far"""
    def __init__(self, req, style):
        self.req, self.style, self.type, self.seed = req, style, req['furnish'], int(req.get('seed', 0)); self.wear = float(req.get('wear', 0)); own = (style.get('types') or {}).get(self.type) or {}; self.n = 0
        self.look = dict(style['look'], **(own.get('look') or {})); self.look.update(req.get('look') or {}); self.look.update({k: req[k] for k in ('seam', 'buttons') if k in req})
        S = dict(TYPES[self.type], **{k: v for k, v in own.items() if k not in ('parts', 'look')}); S.update({k: v for k, v in req.items() if k not in SAYS}); self.S = {k: round(self.rnd(v[0], v[1]), 3) if isinstance(v, list) else v for k, v in sorted(S.items())}
        self.names = {f: ((req.get('parts') or {}).get(f) or (own.get('parts') or {}).get(f) or (self.pick(style['parts'][f]) if style['parts'].get(f) else 'none')) for f in FITS}; self.pieces, self.nodes, self.mats, self.has = [], {}, {}, set()

    def rnd(self, a, b): self.n += 1; return a + (b - a) * fx.rnd(self.seed, 91, self.n, 0)
    def pick(self, L): return L[min(len(L) - 1, int(self.rnd(0, len(L))))]
    def do(self, fit, *a, **k): return None if self.names[fit] == 'none' else PARTS[fit][self.names[fit]][0](self, *a, **k)

    def mat(self, kind):
        """the material's name in the species, made the first time it is asked for"""
        if kind not in self.mats:
            pool = {'wood': 'woods', 'fabric': 'fabrics', 'metal': 'metals', 'linen': 'fabrics'}[kind]; st = self.style; say = 'linen' if kind == 'linen' else self.req.get(kind) or st['default'].get(kind); m = say if isinstance(say, dict) else st[pool].get(say)
            if m is None: raise ValueError('%s: %r is not one of %s' % (kind, say, ', '.join(sorted(st[pool]))))
            m = json.loads(json.dumps(m)); c = self.req.get('colour') or st['default'].get('colour')
            if kind == 'fabric' and not (isinstance(say, dict) and 'tint' in say): m['tint'] = {'fabric': st['colours'].get(c, c)}
            if self.wear and kind == 'wood': p = m.setdefault('params', {}); p['worn'] = round(max(p.get('worn', 0.15), self.wear), 2)
            self.mats[kind] = m
        return kind

    def add(self, id, shape, mat, at=(0, 0, 0), **k):
        r = lambda v: [r(x) for x in v] if isinstance(v, (list, tuple)) else round(v, 4) if isinstance(v, float) else v
        self.pieces.append(dict({'id': id, 'shape': shape, 'material': self.mat(mat), 'at': r(at)}, **{a: r(b) for a, b in k.items() if b is not None})); return self.pieces[-1]

    def rod(self, id, pts, size, mat='wood', bend=0.0, rings=3, up=(0, 1, 0), section=None, cap='flat', cap_foot='flat', **k):
        """a rod in the style's section; a soft one is a flat hexagon, which shades as bent wood at half the triangles of the eight-sided bar"""
        s = section or self.look['section']; return self.add(id, 'bent_rod', mat, points=[list(p) for p in pts], size_m=list(size), section='round' if s == 'soft' else s, sides=6 if s in ('soft', 'round') else None, bend_m=bend, bend_rings=rings, up=list(up), cap=cap, cap_foot=cap_foot, **k)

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
    for i, (x, z, s) in enumerate(_corners(w, d, rows, mid)): K.add('leg_%s_%d' % (s, i), 'turned', 'wood', (x, 0, z), turns=[['bun', .6, .95], ['taper', 2.6, .55, .9], ['block', 1.2, .84]], height_m=h, radius_m=K.look['leg_m'] * .6, sides=6, top=False)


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
    S = K.S; F.n = S['seats']; F.D, F.H, F.T = S['seat_d_m'], S['seat_h_m'], S['cushion_m']; F.W = F.n * S['seat_w_m']; F.tilt = math.radians(S['tilt_deg']); c, s = math.cos(F.tilt), math.sin(F.tilt); F.y0 = F.H - F.T * c - s * F.D / 2 if K.names['seat'] != 'plank' else F.H - s * F.D / 2
    F.deck = lambda z, y=0.0: (F.y0 + y * c + z * s, z * c - y * s); F.lean = math.radians(S['lean_deg']); F.mid = max(0, F.n - 1) if F.W > 1.5 else 0; w = K.look['rail_m'][0]
    F.x = F.W / 2 + (w / 2 + 0.022 if K.names['arm'] == 'swept' else -w / 2 + 0.004); F.spots = [(i - (F.n - 1) / 2.0) * S['seat_w_m'] for i in range(F.n)]; F.pad_w = S['seat_w_m'] - 2 * K.look['bulge_m'] + 0.004                                      # side by side their bulges touch
    F.arm = F.H + S['arm_m']; F.foot = F.deck(-F.D / 2, 0.002); F.back_z = lambda y, behind=0.0: F.foot[1] - (y - F.foot[0]) * math.tan(F.lean) - (S['back_m'] + behind) / math.cos(F.lean); return F


@part('seat', 'boxed', 'a thick cushion for each seat, on two rails')
def _boxed(K):
    F = K.F
    for i, x in enumerate(F.spots): y, z = F.deck(0); K.pad('cushion_%d' % (i + 1), 'cushion', (x, y, z), (F.pad_w, F.T, F.D), rot_deg=[-K.S['tilt_deg'], 0, 0], corner_back_m=0.03, seat=True, puff_m=0.010, bottom=False)
    h = (0.05 if F.n < 3 else .056) if K.look['section'] == 'soft' else 0.08
    for id, z, b in (('rail_front', .37 * F.D, .026), ('rail_rear', -.5 * F.D - .012, .055)): y, z = F.deck(z, -h / 2 + 0.006); K.rod(id, [(-F.x, y, z), (F.x, y, z)], (b if h < .06 else 0.05, h), section='square', cap='none' if K.names['arm'] == 'swept' else 'flat', cap_foot='none' if K.names['arm'] == 'swept' else 'flat')
    if K.names['arm'] != 'swept': K.board('deck', (-F.W / 2 + .01, F.y0 - 0.035, -F.D / 2), (F.W / 2 - .01, F.y0 + 0.004, F.D / 2), rot_deg=[-K.S['tilt_deg'], 0, 0])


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
    top = F.foot[0] + S['back_h_m'] * .8 * math.cos(F.lean); y = top; z = F.back_z(y, .012); K.rod('rail_back', [(-F.W / 2 + .03, y, z), (F.W / 2 - .03, y, z)], (t, w), section='square')
    y0 = F.foot[0] - .035
    for i, x in enumerate(x + a for x in F.spots for a in (-S['seat_w_m'] * .26, S['seat_w_m'] * .26)): K.rod('strut_%d' % i, [(x, y0, F.back_z(y0, .010)), (x, top, F.back_z(top, .010))], (w * .7, .026), section='square', up=(0, 0, 1), cap='none', cap_foot='none')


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
@part('stretcher', 'box', 'rails between the legs, near the ground')
def _box(K, w, d, h):
    if 'ends' in K.has: return _beam(K, w, d, h)
    t = K.look['rail_m']; y = h * .28; r = (t[1] * .8, t[0] * .8); n = {'section': 'square', 'cap': 'none', 'cap_foot': 'none'}
    for s, side in ((1, 'right'), (-1, 'left')): K.rod('stretcher_' + side, [(s * w / 2, y, -d / 2), (s * w / 2, y, d / 2)], r, **n)
    K.rod('stretcher_mid', [(-w / 2, y, 0), (w / 2, y, 0)], r, **n)


@part('stretcher', 'beam', 'one long beam between two ends, wedged outside them')
def _beam(K, w, d, h): e = w / 2 - min(.12, .15 * w) + (.10 if h > .6 else .05); K.board('beam', (-e, h * .40, -.025), (e, h * .40 + (.11 if h > .6 else .07), .025), role='beam')


@part('top', 'round', 'a round board')
def _round(K, w, d, h):
    t = K.look['board_m']; u = K.look['under']; K.add('top', 'plate', 'wood', (0, h if u else h - t, 0), rot_deg=[0, 0, 180] if u else None, outline='round', sides=14 if w < .8 else 18, size_m=[w, d], thick_m=t, lie=True, bevel_m=t * .55 if u else t * .2, soft=not u, role='top')


@part('top', 'soft', 'a board with round corners, thin at its edge')
def _soft(K, w, d, h):
    t = K.look['board_m'] * (1.15 if w > 1.3 else 1); r = .22 * min(w, d); P = [(sx * (w / 2 - r) + r * math.cos(math.radians(a + b)), sy * (d / 2 - r) + r * math.sin(math.radians(a + b))) for sx, sy, a in ((1, -1, -90), (1, 1, 0), (-1, 1, 90), (-1, -1, 180)) for b in (0, 30, 60, 90)]
    u = K.look['under']; K.add('top', 'plate', 'wood', (0, h if u else h - t, 0), rot_deg=[0, 0, 180] if u else None, outline='points', points=[list(p) for p in P], thick_m=t, lie=True, bevel_m=t * .5, role='top')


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
    rows = [r for r in ('front', 'rear') if r not in K.has]; a = K.look['leg_m']; h = F.deck(0, -.025 if K.names['seat'] != 'plank' else -K.look['board_m'] * 1.1 + .004)[0]; w, d = F.W - 2 * a - (.03 if K.names['leg'] in ('raked', 'blade') else 0), F.D - 2 * a
    if K.names['leg'] in ('square', 'turned') and len(rows) == 2 or K.names['back'] in ('slats', 'ladder'): w, d = 2 * F.x if len(rows) < 2 else F.W - a, F.D - a
    if K.names['arm'] == 'track': w += .12; h = F.y0 - .025
    if rows: K.do('leg', w, d, h, rows, F.mid if len(rows) == 2 else 0)
    if F.mid and K.names['arm'] == 'swept':                                       # a long seat: legs in the middle, under the two rails
        for i in range(F.mid):
            for z, s in ((.37 * F.D, 'front'), (-.5 * F.D - .012, 'rear')): y, q = F.deck(z, -.03); K.add('leg_mid_%s_%d' % (s, i), 'leg', 'wood', (F.W * (i + 1.0) / (F.mid + 1) - F.W / 2, 0, q), height_m=y, top_m=a * .8, foot_m=a * .56, splay_deg=3, out_deg=90 if z > 0 else -90)
    if K.names['leg'] != 'pedestal' or not rows: K.do('stretcher', w, d if 'rear' in rows else d + a, h)


def _table(K):
    w, d, h = (K.S[k] for k in ('width_m', 'depth_m', 'height_m')); leg = K.names['leg']; t = K.look['board_m']; a = K.look['leg_m']; K.do('top', w, d, h)
    if leg == 'pedestal': K.do('leg', w, d, h - t * .9); return
    lean = leg in ('raked', 'blade'); low = h - t * 1.25 + .004; g = .20 if lean and w > .8 else .09; iw, idp = w - 2 * g, d - 2 * min(g, .16)
    if leg in ('slab', 'trestle'): K.do('leg', w - .36, d - .16, low); K.do('stretcher', w - .36, d, low); return
    if h > .3: f = .06 if h < .6 else .08; e = a * .15; K.board('apron', (-iw / 2 - e, h - t - f, -idp / 2 - e), (iw / 2 + e, h - t * .9 if K.names['top'] != 'plank' else low + .004, idp / 2 + e), role='beam')
    K.do('leg', iw, idp, h - t - .02); K.do('stretcher', iw, idp, h) if h > .3 else None


def _bed(K):
    S = K.S; n = S['seats']; w = n * S['seat_w_m'] if n == 1 else n * S['seat_w_m'] * .84; L, H, T = S['length_m'], S['height_m'], S['cushion_m']; a, b = K.look['leg_m'], K.look['board_m']; y = H - T; r = .11; fw = w + .05; warm = K.look['section'] == 'soft'
    for s, side in ((1, 'right'), (-1, 'left')): K.board('side_' + side, (s * fw / 2 - b / 2, y - r + .05, -L / 2), (s * fw / 2 + b / 2, y + .05, L / 2), role='beam')
    K.board('foot_board', (-fw / 2 - b / 2, y - r + .05 if warm else y - r, L / 2 - .001), (fw / 2 + b / 2, y + .05 if warm else y + .13, L / 2 + b), role='beam')
    K.pad('mattress', 'cushion', (0, y - .002, 0), (w, T, L - .02), 'linen', crown_m=.014, bulge_m=0, seam='none', corner_m=.07, puff_m=0, panel=[1, 1], bottom=False, buttons=None); K.board('head_rail', (-fw / 2 - b / 2, y - r + .05, -L / 2 - b), (fw / 2 + b / 2, y + .05, -L / 2 + .001), role='beam'); K.do('head', fw, y + .02 if warm else H - .10, -L / 2 - .004); rows = [x for x in ('front', 'rear') if x not in K.has]
    if warm:
        K.do('leg', fw - .16, L - .3, y - r + .09, rows, 0)
        for i, z in enumerate((-1, 1)): K.board('slat_%d' % i, (-fw / 2, y - .055, z * (L - .3) / 2 - .035), (fw / 2, y, z * (L - .3) / 2 + .035), role='beam')
    else: K.names['leg'] = 'square'; K.do('leg', fw, L + b, y + .02, rows, 0)
    m = w / n
    for i in range(n): K.pad('pillow_%d' % (i + 1), 'cushion', ((i - (n - 1) / 2.0) * m, H + .012, -L / 2 + .27), (min(.62, m - .1), .10, .38), 'linen', rot_deg=[8, round(K.rnd(-4, 4), 1), 0], crown_m=.045, bulge_m=.02, corner_m=.05, puff_m=-.012, seam='none', panel=[1, 1], buttons=None, used=round(max(.2, K.wear), 2))
    l = L * .60; K.add('blanket', 'cloth', 'fabric', (0, H + .010, L / 2 - l / 2 - .016), size_m=[w + .008, l], drop_m=[.10, T * .9, 0, T * .9], fold_m=.02, fold_every_m=.7)


def _shelf(K):
    w, d, h, n = (K.S[k] for k in ('width_m', 'depth_m', 'height_m', 'shelves')); t = K.look['board_m']; warm = K.look['section'] == 'soft'; f = .16 if warm else 0; b = t if warm else t * .8
    for s, side in ((1, 'right'), (-1, 'left')): K.board('side_' + side, (s * (w - b) / 2 - b / 2, f, -d / 2), (s * (w - b) / 2 + b / 2, h, d / 2), role='panel')
    for i in range(n): y = f + (0 if warm else .08) + (h - f - (0 if warm else .08) - t) * (i / (n - 1.0)) ** (.9 if warm else 1); K.board('shelf_%d' % (i + 1), (-w / 2 + b * .4, y, -d / 2 + .004), (w / 2 - b * .4, y + t * .9, d / 2 - (.004 if i in (0, n - 1) else .02)), role='panel', rests_on=['side_left', 'side_right'])
    K.board('back', (-w / 2 + b * .8, f + .01, -d / 2 + .001), (w / 2 - b * .8, h - .01, -d / 2 + .016), role='panel')
    if warm: K.names['leg'] = 'raked' if K.names['leg'] == 'pedestal' else K.names['leg']; K.do('leg', w - .14, d - .02, f + .004)


def _cabinet(K):
    w, d, h = (K.S[k] for k in ('width_m', 'depth_m', 'height_m')); warm = K.look['section'] == 'soft'; f = .17 if warm else .07; c = max(2, int(w / .45 + .5)); rows = K.req.get('rows') or [{'kind': 'drawer', 'cols': c, 'nodes': ['drawer_%d' % (i + 1) for i in range(c)]}, {'kind': 'door', 'h': 1.7, 'cols': c, 'nodes': ['door_%d' % (i + 1) for i in range(c)]}]
    p = K.add('case', 'panel_box', 'wood', (0, f, 0), size_m=[w, h - f, d], board_m=K.look['board_m'], rows=rows, pull='bar' if warm else 'knob', metal=K.mat('metal'), face='flat' if warm else 'framed'); K.nodes.update(obj_shapes.panel_nodes(p))
    if warm: K.do('leg', w - .24, d - .12, f + .004)
    else: K.board('plinth', (-w / 2 + .02, 0, -d / 2 + .02), (w / 2 - .02, f + .004, d / 2 - .02))


def _lamp(K):
    h, w = K.S['height_m'], K.S['width_m']; t = max(.034, K.look['leg_m'] * .8); s = .62 * w; hub = h - s - .06; warm = K.look['section'] == 'soft'; r = .29
    for i in range(3): a = math.radians(90 + 120 * i); c, z = math.cos(a), math.sin(a); K.rod('leg_%d' % (i + 1), [(c * r, 0, z * r, t * .8, t * .8), (c * .022, hub, z * .022, t, t)], (t, t), section='round' if warm else 'square', cap='flat', role='leg')
    K.add('stem', 'turned', 'metal', (0, hub - .05, 0), turns=[['cylinder', 1, 1], ['cylinder', 1.6, .42]], height_m=s + .075, radius_m=.034, sides=8, role='beam'); K.rod('spider', [(-w * .485, h - .035, 0), (w * .485, h - .035, 0)], (.014, .014), 'metal', section='square', cap='none', cap_foot='none', role='trim', rests_on=['stem']); K.add('shade', 'vessel', 'linen' if 'linen' in K.style['fabrics'] else 'fabric', (0, h - s, 0), form='drum' if warm else 'shade', size_m=[w, s], sides=12, wall_m=.008, light=True, role='trim', rests_on=['spider'])


MAKE = dict({k: _seat for k in SEATING}, **{k: _table for k in TABLES}, bed=_bed, shelf=_shelf, cabinet=_cabinet, floor_lamp=_lamp); CLASS = dict(SEATING, side_table='table', coffee_table='table', dining_table='table', bed='bed', shelf='shelf', cabinet='cabinet', floor_lamp='lamp')


# ------------------------------------------------------------------ the request
def load(style, at='.'):
    if isinstance(style, dict): st = style
    else:
        p = os.path.join(STYLES, style + '.json') if not str(style).endswith('.json') else os.path.join(at, style)
        if not os.path.isfile(p): raise ValueError('style: no %r; there are %s, or give a path to a .json' % (style, ', '.join(sorted(f[:-5] for f in os.listdir(STYLES)))))
        st = json.load(open(p, encoding='utf-8'))
    miss = [k for k in ('name', 'woods', 'fabrics', 'metals', 'colours', 'default', 'parts', 'look') if k not in st]
    if st.get('style_version') != 1 or miss: raise ValueError('style: %s' % ('missing ' + ', '.join(miss) if miss else '"style_version" must be 1'))
    return st


def _guest(st, g, at):
    """a host gives the shapes, a guest lends what is named: a pool of materials, or its parts for a fit"""
    other = load(g['style'], at); st = json.loads(json.dumps(st))
    for x in g['take']:
        if x in ('woods', 'fabrics', 'colours', 'metals'): st[x] = dict(st[x], **other[x]); k = {'woods': 'wood', 'fabrics': 'fabric', 'colours': 'colour', 'metals': 'metal'}[x]; st['default'][k] = other['default'].get(k, st['default'][k])
        elif x in FITS:
            st['parts'][x] = other['parts'].get(x, ['none'])
            for t in (st.get('types') or {}).values(): (t.get('parts') or {}).pop(x, None)
        else: raise ValueError('guest.take: %r is not one of woods, fabrics, colours, metals, %s' % (x, ', '.join(FITS)))
    return st


def faults(req, K=None):
    """[text]: what is wrong with a request; with K, with the sizes it came to"""
    t = req.get('furnish'); err = []
    if t not in TYPES: return ['furnish: %r is not one of %s' % (t, ', '.join(sorted(TYPES)))]
    err += ['%s: not a word of a %s; it takes %s' % (k, t, ', '.join(sorted(set(SAYS) | set(TYPES[t])))) for k in sorted(set(req) - set(SAYS) - set(TYPES[t]))]
    for f, n in (req.get('parts') or {}).items():
        if f not in FITS: err.append('parts.%s: not one of %s' % (f, ', '.join(FITS)))
        elif n != 'none' and n not in PARTS[f]: err.append('parts.%s: %r is not one of none, %s' % (f, n, ', '.join(sorted(PARTS[f]))))
    if not K: return err
    n = K.S.get('seats', 1)
    if not isinstance(n, int) or not 1 <= n <= 8: err.append('seats: 1 to 8, whole')
    err += ['%s: over 0' % k for k, v in K.S.items() if k.endswith('_m') and not v > 0]
    H = json.load(open(os.path.join(HERE, 'structure', 'human.json'), encoding='utf-8')); G = H['seat'].get(SEATING.get(t)) or {}
    for k, g in (('seat_h_m', 'height'), ('seat_d_m', 'depth'), ('arm_m', 'arm'), ('lean_deg', 'lean')):
        if g in G and not (g == 'arm' and K.names['arm'] == 'none' or g == 'lean' and K.names['back'] == 'none') and not G[g]['s'][0] <= K.S[k] <= G[g]['s'][1]: err.append('%s: %s; a person can use %s to %s' % (k, K.S[k], *G[g]['s']))
    if t in SEATING and not .22 <= K.S['seat_w_m'] <= .8: err.append('seat_w_m: %s for one person; 0.22 to 0.8, and "seats" for more of them' % K.S['seat_w_m'])
    if t in TABLES and not any(a <= K.S['height_m'] <= b for a, b in H['top']['table']['height']['s']): err.append('height_m: %s; a table is %s' % (K.S['height_m'], ' or '.join('%s to %s' % tuple(r) for r in H['top']['table']['height']['s'])))
    if t in SEATING and K.names['seat'] == 'none': err.append('parts.seat: a seat needs one')
    if t in TABLES and K.names['top'] == 'none': err.append('parts.top: a table needs one')
    return err


def furnish(req, style=None, at='.'):
    """a species, ready for lp scn. Raises ValueError with every fault. style: over the request's own"""
    err = faults(req)
    if err: raise ValueError('; '.join(err))
    st = load(style or req.get('style', 'larkwood'), at); st = _guest(st, req['guest'], at) if req.get('guest') else st; K = Kit(req, st); err = faults(req, K)
    if err: raise ValueError('; '.join(err))
    MAKE[req['furnish']](K); keep = dict(req, style=st['name'] if isinstance(req.get('style', ''), dict) or style else req.get('style', 'larkwood'))
    out = {'scn_version': 1, 'name': req.get('name') or '%s-%s' % (st['name'], req['furnish'].replace('_', '-')), 'kind': 'furniture', 'materials': K.mats, 'bases': {'main': {'pieces': K.pieces}}, 'furnish': keep}
    if req['furnish'] in CLASS: out['class'] = CLASS[req['furnish']]
    if K.nodes: out['nodes'] = K.nodes
    return out


def main(argv):
    if argv[:1] == ['--parts']:
        for f in FITS: print(f); [print('  %-9s %s' % (n, a)) for n, (_, a) in PARTS.get(f, {}).items()]
        return 0
    if not 1 <= len(argv) <= 2: print(__doc__); return 2
    req = json.load(open(argv[0], encoding='utf-8')); many = isinstance(req, list); at = os.path.dirname(os.path.abspath(argv[0]))
    try: S = [furnish(r, at=at) for r in (req if many else [req])]
    except ValueError as e: print('error: %s' % e); return 1
    for s in S:
        p = os.path.join(argv[1], s['name'] + '.json') if many and len(argv) > 1 else argv[1] if len(argv) > 1 else None; text = json.dumps(s, indent=1)
        if p: os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True); open(p, 'w', encoding='utf-8', newline='\n').write(text + '\n'); print(p)
        else: print(text)
    return 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))

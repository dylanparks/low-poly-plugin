"""The forms of str_build.py: how the blocks of a building are set out. Each takes the Kit, [width, depth], the storeys and the use's own words, and adds pieces. Front +Z, ground 0."""
import math

from lowpoly import str_geom as G, str_ways as ways
from lowpoly.str_build import BuildError, form, inset, ngon, on_side, r4, rect, side


# ------------------------------------------------------------------ blocks that several forms share
def crown(P, sides, H, rise, how):
    """the tops of gable walls that stand up over a roof: straight, stepped or curved"""
    top = [None] * len(P)
    for s in sides:
        L = side(P, s)[3]
        if how == 'steps':
            n = max(3, int(rise / .75)); c = min(.9, L * .16); line = []
            for i in range(n): x = (L / 2 - c / 2) * i / (n - 1.0); y0 = H + .45 + (rise + .35) * (i - 1) / (n - 1.0) if i else H; y1 = H + .45 + (rise + .35) * i / (n - 1.0); line += ([[x, y0]] if i else []) + [[x, y1]]
            top[s] = line + [[L - x, y] for x, y in line[::-1]]
        elif how == 'curve':
            q = [(0, .3), (.1, .3), (.13, .75), (.2, 1.1), (.27, 1.3), (.27, 1.75)]; k = (rise + .3) / 2.4; line = [[L * a, H + b * k * 1.0] for a, b in q] + [[L * (.27 + .23 * math.sin(math.radians(a))), H + k * (1.75 + .85 * (1 - math.cos(math.radians(90 - a))) * 0 + .7 * math.sin(math.radians(a)))] for a in (30, 60)]
            top[s] = line + [[L / 2, H + k * 2.45]] + [[L - x, y] for x, y in line[::-1]]
        else: top[s] = [[0, H + .4], [L / 2, H + rise + .4], [L, H + .4]]
    return top


def keeps(K, P, t, ops, door=None, posts=()):
    """what a stair keeps off in a room of thick walls, for str_ways.Ways: (keep, the point where one comes in, the windows). Doors, hearths (K.avoid) and rows of posts across the room at these z"""
    x0, x1 = min(p[0] for p in P) + t, max(p[0] for p in P) - t; z0, z1 = min(p[1] for p in P) + t, max(p[1] for p in P) - t; keep, wins, at = [], [], None
    def strip(s, a, b, deep): q = [on_side(P, s, u, 0, -v) for u in (a, b) for v in (t, t + deep)]; return min(p[0] for p in q), min(p[2] for p in q), max(p[0] for p in q), max(p[2] for p in q)
    for o in ops:
        if o.get('at_m') is None: continue
        u, w = o['at_m'], o['size_m'][0]
        if o['id'] in ('door', 'way'): i = 0 if o['id'] == 'door' else None; keep.append((i, strip(o['side'], u - .1, u + w + .1, 1.15))); q = on_side(P, o['side'], u + w / 2, 0, -t - .45); at = (q[0], q[2]) if o['id'] == 'door' and at is None else at
        elif o['id'] in ('win', 'glass'): wins.append((o['sill_m'], strip(o['side'], u, u + w, .2)))
    keep += [(0, strip(s, lo, hi, 1.3)) for s, lo, hi in getattr(K, 'avoid', ()) if not any((s, lo, hi) == q for q in getattr(K, 'beside', ()))]; keep += [(None, (x0, z - .2, x1, z + .2)) for z in posts] + list(getattr(K, 'taken', ()))
    return keep, at or ((x0 + x1) / 2, z1 - .5), wins, (x0, z0, x1, z1)


def rows(D, z=0.0): return [] if D <= 4.6 else [z - D / 6, z + D / 6] if D > 9.6 else [z]          # where middle() puts its posts


def along(P, s, x, z): a, d, _, _ = side(P, s); return (x - a[0]) * d[0] + (z - a[1]) * d[1]          # how far along a side of a wall this point lies


def hall_of(K, W, D, t, x=0.0, z=0.0, n=2):
    """the opening in the first upper floor of a great hall, a gallery all round it (structure.hall: how deep the gallery is), or None. [x0, z0, x1, z1]"""
    g = K.g('structure', 'hall')
    if not g or n < 2: return None
    a, b = W / 2 - t - g, D / 2 - t - g; return [x - a, z - b, x + a, z + b] if a > 1.2 and b > 1.0 else None


def corners(r): return [[r[0], r[1]], [r[2], r[1]], [r[2], r[3]], [r[0], r[3]]]


def edge_of(r, o=0.0): q = corners([r[0] - o, r[1] - o, r[2] + o, r[3] + o]); return list(zip(q, q[1:] + q[:1]))


def gallery_posts(K, r, y0, y1, low, beams=True, size=.24):
    """what carries the edge of a gallery: posts along the two long sides, a beam on them unless the trimmers of the floor do it. Before the floor"""
    o = .1; n = max(1, int(math.ceil((r[2] - r[0]) / 3.4))); e = .26 if beams else 0.0; X = [r[0] - o + (r[2] - r[0] + 2 * o) * i / n for i in range(n + 1)]; K.add('hall_posts', 'post', 'timber', 'post', points=[[x, y0, z] for z in (r[1] - o, r[3] + o) for x in X], size_m=size, height_m=y1 - y0 - e, rests_on=[low])
    if beams: [K.add('hall_beam', 'beam', 'timber', 'post', **{'from': [r[0] - .35, y1 - e / 2 - .01, z], 'to': [r[2] + .35, y1 - e / 2 - .01, z]}, size_m=[.24, e], rests_on=['hall_posts']) for z in (r[1] - o, r[3] + o)]


def balustrade(K, runs, y, node, on, look=('timber', 'rail'), h=.95, gap=.42, name='balustrade'):
    """a low rail with balusters along runs of an edge, [((x, z), (x, z))]: what one sees of a gallery from below"""
    P = []
    for a, b in runs:
        L = math.dist(a, b); n = max(1, int(round(L / gap)))
        for i in range(n + 1):
            p = (a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n)
            if all(math.dist(p, q) > .15 for q in P): P.append(p)
    K.add(name, 'post', look[0], 'post' if look[0] == 'timber' else look[1], points=[[p[0], y, p[1]] for p in P], size_m=.1 if look[0] == 'timber' else .16, height_m=h - .08, node=node, rests_on=[on], role='trim', closed='none')
    for a, b in runs: K.add(name + '_rail', 'beam', look[0], look[1], **{'from': [a[0], y + h - .06, a[1]], 'to': [b[0], y + h - .06, b[1]]}, size_m=[.16, .12] if look[0] == 'timber' else [.2, .12], node=node, rests_on=[name], role='trim')


def stairs(K, P, t, ops, Y, D=None, z=0.0, hall=None, **k):
    """ways up between floors at the heights Y in a room of thick walls; D: how deep it is between the walls, where posts stand across its middle"""
    keep, at, wins, room = keeps(K, P, t, ops, posts=rows(D, z) if D and not hall else ())
    if hall: keep += [(i, (room[0], v - .2, room[2], v + .2)) for i in range(1, len(Y)) for v in rows(D, z)] + [(0, (hall[0] - .25, v - .25, hall[2] + .25, v + .25)) for v in (hall[1] - .1, hall[3] + .1)]; k['open_'] = {1: [corners(hall)]}
    S = (Y[-1] - Y[0]) / max(1, len(Y) - 1); wins = [(min(len(Y) - 1, max(0, int((y - Y[0]) / S))), w) for y, w in wins]; return ways.Ways(K, Y, k.pop('rooms', None) or [room] * len(Y), keep=keep + list(k.pop('keep', ())), door=at, wins=wins, **k)


def reveal(K, t):
    """what lines an opening: a strip of the trim sheet, where it is wide enough"""
    r = K.g('structure', 'reveal')
    if r == 'timber' and K.door_size()['head'] != 'flat': return None
    return ('timber', 'board') if r == 'timber' and t <= .43 else ('trim', 'course') if r == 'trim' and t <= .55 else None if r in ('timber', 'trim') else r


def mass(K, W, D, x, z, n, S, door=None, sides=(0, 1, 2, 3), id='shell', level=.2, parapet=0.0, top=None, fill=None, node=None, stairs_=True, crest=None, tall=0.0, P=None, floors=True, thick=None, extra=(), win=None, look='boards', roof=None):
    """a block with thick walls: one wall to the eaves, windows storey by storey, floors on it"""
    P = P or rect(W, D, x, z); t = thick or K.g('structure', 'thick', .45); H = level + n * S + tall; ops = list(extra); bat = K.g('structure', 'batter', 0.0)
    for i in range(n): ops += K.openings(P, level + i * S, S, sides, fill=(fill[min(i, len(fill) - 1)] if isinstance(fill, (list, tuple)) else fill), door=door if i == 0 else None, t=t, win=win)
    w = K.add(id, 'wall', 'wall', path=P, height_m=H + parapet, thick_m=t, top_thick_m=t - bat if bat else None, foot_m=-.3, inside='inside', reveal=reveal(K, t), openings=ops, top=top, crest=crest, node=node)
    if level > .05 and floors: K.add('floor', 'slab', 'paving' if K.g('structure', 'floor', 'boards') == 'paving' else 'floor', inside=w, level_m=level)
    if floors and (n > 1 or roof):
        Y = [level - .012 if level > .05 else 0.0] + [level + S * i - .012 for i in range(1, n)] + ([H - .012] if roof else []); hall = hall_of(K, W, D, t, x, z, n); U = stairs(K, P, t, ops, Y, D - 2 * t, z, hall=hall, look=look, top=roof, on_top=bool(roof)) if stairs_ else None; K.up = U
        for i in range(1, n):
            low, on, a = 'floor' if i == 1 else K.last('storey'), K.level(i - 1, Y[i - 1]), K.level(i, Y[i]); open_ = hall if i == 1 else None; gallery_posts(K, hall, level, level + S - .22, low) if open_ else (D - 2 * t > 4.6 and middle(K, W - 2 * t + .44, D - 2 * t, x, z, level + S * (i - 1), S - .22, low, on))
            K.add('storey', 'slab', 'boards', inside=w, level_m=level + S * i, thick_m=.22, node=a, holes=U.well(i) if U else None, bottom=True); U and U.build(i - 1, low if 'floor' in K.ids else None, K.last('storey'))
            if open_: balustrade(K, edge_of(hall, .08), Y[1], a, K.last('storey')); K.tall('hall', 'hall', hall, level, level + S * 2)
    return dict(id=w, P=P, H=H, t=t, ops=ops, W=W, D=D, x=x, z=z, S=S)


def middle(K, W, D, x, z, y, h, on, node=None, ends=0.0, size=.28):
    """a beam across the middle of a deep storey on posts, where the joists meet"""
    if D > 9.6 and not ends:
        for s in (-1, 1): middle(K, W, 6.0, x, z + s * D / 6, y, h, on, node, ends, size)
        return
    n = max(1, int(math.ceil(W / 3.6)) - 1); K.add('inner_posts', 'post', 'timber', 'post', points=[[x - W / 2 + W * (i + 1) / (n + 1), y, z] for i in range(n)] + ([[x - W / 2 + ends, y, z], [x + W / 2 - ends, y, z]] if ends else []), size_m=size, height_m=h - max(.24, size), node=node, rests_on=[on]); K.add('girder', 'beam', 'timber', 'post', **{'from': [x - W / 2 + .06, y + h - .015 - max(.24, size) / 2, z], 'to': [x + W / 2 - .06, y + h - .015 - max(.24, size) / 2, z]}, size_m=[max(.22, size * .8), max(.24, size)], node=node, rests_on=[K.last('inner_posts')])


def frames(K, W, D, n, S, y0, first=0, jet=None):
    """how the storeys of a timber frame stand on each other: [(width, depth, foot of its walls, its floor, how far it juts)], first to n - 1"""
    jet = K.g('structure', 'jetty', 0.0) if jet is None else jet; both = K.g('structure', 'jetty_all', True); y = y0; out = [(W, D, y, y, 0.0)]
    for i in range(first + 1, n):
        j = jet if i - first <= 2 else 0.0; W, D = W + (2 * j if both else 0), D + 2 * j; y += S + (.2 if j else 0) + .16; out.append((W, D, y, y, j))
    return out


def frame_ways(K, F, S, door, t, ground=None, x=0.0, z=0.0, hall=None):
    """the ways up in a timber frame. F: frames(); ground: (path, thickness, openings, its floor) of a stone storey under it"""
    room = lambda w, d: (x - w / 2 + t, z - d / 2 + t, x + w / 2 - t, z + d / 2 - t); Y = [f[3] for f in F]; R = [room(f[0], f[1]) for f in F]
    if ground: P, tt, ops, y = ground; Y = [y] + Y; q = keeps(K, P, tt, ops); R = [q[3]] + R; posts = [(i, (r[0], v - .2, r[2], v + .2)) for i, r in enumerate(R[:-1]) if (r[3] - r[1]) + 2 * (tt if not i else t) > 5.5 for v in rows(r[3] - r[1] + (0 if not i else 2 * t), z)]
    else: P = rect(F[0][0], F[0][1], x, z); ops = K.openings(P, 0.0, S, (0, 1, 2, 3), door=door, t=t); q = keeps(K, P, t, ops); posts = [(i, (r[0], v - .24, r[2], v + .24)) for i, (f, r) in enumerate(zip(F[:-1], R)) if f[1] > 5.5 and not (hall and i == 0) for v in rows(f[1], z)] + ([(0, (hall[0] - .25, v - .25, hall[2] + .25, v + .25)) for v in (hall[1] - .1, hall[3] + .1)] if hall else [])
    if len(Y) < 2: return None
    return ways.Ways(K, Y, R, th=.36, keep=q[0] + posts, door=q[1], wins=[(0, w) for y, w in q[2]], open_={1: [corners(hall)]} if hall else {})


def between(K, got, x, z, y, node):
    """what closes the wall between the ends of the joists that jut over it: without it one sees the sky from inside, under the floor"""
    for s in (-1, 1): q = z + s * (got['D'] - got['t']) / 2; K.add('infill', 'beam', 'timber', 'post', **{'from': [x - got['W'] / 2 + .12, y + .096, q], 'to': [x + got['W'] / 2 - .12, y + .096, q]}, size_m=[.1, .188], node=node, rests_on=[got['id']])


def frame(K, W, D, x, z, n, S, y0, door=None, sides=(0, 1, 2, 3), on=None, first=0, jet=None, level=0.0, U=None, hall=None):
    """storeys of a timber frame, each on the joists of the one below. U: its ways up (frame_ways)"""
    K.support['walls*'] = {'material': 'oak'}; t = K.g('structure', 'thick', .22); got = None; F = frames(K, W, D, n, S, y0, first, jet)
    for i in range(first, n):
        node = K.level(i, F[i - first][3]) if i else None; W, D, y, _, j = F[i - first]; wells = U.well(i) if U else None
        if got:
            m = max(3, int(round(W / 1.25))); X = W / 2 - .22; yy = y - .16 - (.2 if j else 0)
            if hall and i == 1: gallery_posts(K, hall, F[0][3], yy if j else yy - .22, 'floor', beams=False)
            if j: got_j = ways.joists(K, x - X, x + X, z - D / 2 - .02, z + D / 2 + .02, yy + .1, m, node, [got['id']], wells, over=j, size=(.16 if D < 9.6 else .22, .2))
            elif wells: got_j = ways.joists(K, x - X, x + X, z - D / 2 + t - .06, z + D / 2 - t + .06, yy - .1, 0, node, [got['id']] + ([K.last('girder')] if 'girder' in K.ids and D > 5.5 and i > 1 else []), wells, over=0)
            K.add('deck', 'slab', 'boards', size_m=[W, D], at=[x, y, z], rim=('timber', 'rail'), thick_m=.16, node=node, rests_on=got_j if j else [got['id']] + (got_j if wells else []), holes=wells); low, on = on, K.last('deck')
            if j: between(K, got, x, z, yy, node)
            if U: U.build(i - 1, low if i - 1 != 0 or low != K.ground_on else 'floor', on)
            if hall and i == 1: balustrade(K, edge_of(hall, .08), y, node, on); K.tall('hall', 'hall', hall, F[0][3], y + S)
            if j and K.g('ornament', 'brackets', True):
                for sx in (-1, 1): K.add('knee', 'bracket', 'timber', 'board', type='curve', at=[x + sx * (W / 2 - j - .16), y - .52, z + D / 2 - j], out_m=j, down_m=.6, width_m=.16, bar_m=min(.12, j * .4), edge=('timber', 'rail'), rests_on=[got['id']], node='upper' if i == 1 else node)
        P = rect(W, D, x, z); ops = K.openings(P, level if not got else 0.0, S, sides, door=door if i == 0 else None, t=t); at = [0, y, 0]
        w = K.add('walls', 'wall', 'upper', path=P, height_m=S, thick_m=t, at=at, inside='inside', reveal=('timber', 'board'), top_material=('timber', 'board'), openings=ops, node=node, rests_on=[on] if on else None, bottom=False if on else None)
        K.timbers(P, y, S, ops, on or w, node); K.dress(w, ops, node, P, y, t)
        if D > 5.5 and i < n - 1 and ('floor' in K.ids or got) and not (hall and i == 0): middle(K, W, D, x, z, y + (.02 if not got else 0), S - (.02 if not got else 0), 'floor' if not got else on, node, ends=t + .16, size=.38 if i < n - 2 else .3)
        got = dict(id=w, P=P, H=y + S, t=t, W=W, D=D, x=x, z=z, ops=ops, S=S)
    return got


def ridge_of(K, W, D, u): f = u.get('face') or K.g('roof', 'face', 'eave'); return 'z' if f == 'gable' else 'x'


def cover(K, b, ridge='x', **k):
    """the style's roof on a block, with whatever goes with its type"""
    t = K.g('roof', 'type', 'gable'); W, D, H, P = b['W'], b['D'], b['H'], b['P']
    if t == 'flat': return None
    if K.g('roof', 'overhang'): K.support['roof'] = {'overhang': K.g('roof', 'overhang')}
    s = min(W, D) if t in ('hip', 'gablet') else D if ridge == 'x' else W
    if s > 7.8 and not K.g('structure', 'inner_posts'): K.support['roof'] = dict(K.support.get('roof', {}), span='queen_post_truss' if s <= 12 else 'composite_truss')
    r = K.roof(over=b['id'], ridge=ridge, **k); return r


# ------------------------------------------------------------------ houses
@form('house', 'one block or more under pitched or flat roofs, of thick walls, of a timber frame, or a frame on a stone storey', roofs=('gable', 'hip', 'half_hip', 'gablet', 'flat'))
def _house(K, w, n, u):
    W, D = w; S = K.storey(); how = K.g('structure', 'wall', 'mass'); level = K.g('structure', 'level', .25); rt = K.g('roof', 'type', 'gable'); ridge = ridge_of(K, W, D, u); par = K.g('roof', 'parapet', .5) if rt == 'flat' else 0.0
    door = (2, u.get('door_bay')); up = K.g('ornament', 'raised'); wing = u.get('wing') or K.main('wing', 'none'); wing = wing if isinstance(wing, str) else wing[K.R.randrange(len(wing))]; gab = (0, 2) if ridge == 'z' else (1, 3)
    if wing in ('L', 'T') and rt != 'flat' and not up and how == 'mass': ww = min(W * .38, D * .8); c = W / 2 - (W / 2 - ww / 2 - .03 if wing == 'L' else 0); nb = K.bays(W)[0]; door = (2, nb - 1 if nb < 4 or wing == 'T' else nb - 2); K.beside = [(2, c - ww / 2 - .1, c + ww / 2 + .1)]
    if K.g('small', 'chimney') not in (None, 'none'): cz = -.18 * D if ridge == 'x' else -.22 * D; K.avoid = [(3, D / 2 - cz - 1.05, D / 2 - cz + 1.05)] + ([(1, D / 2 + cz - 1.05, D / 2 + cz + 1.05)] if K.g('small', 'chimney') == 'both' and ridge == 'x' else [])
    K.avoid = getattr(K, 'avoid', []) + getattr(K, 'beside', [])
    if K.main('stack') and W > 7 and K.g('roof', 'type') == 'flat': a, c, x, z = stack_plan(W, D); K.taken = [(None, (-W / 2, z + c / 2 - .4, W / 2, z + c / 2)), (None, (x + a / 2 - .4, -D / 2, x + a / 2, z + c / 2))]
    if K.main('tower') and u.get('tower', True): a, x, z = tower_plan({'W': W, 'D': D}, K.main('tower')); K.taken = [(None, (x - a / 2, z - a / 2, x + a / 2 + .05, z + a / 2 + .95))]
    if how == 'frame':
        h = K.g('structure', 'plinth', .45); foot = K.add('plinth', 'wall', 'foot', path=rect(W + .14, D + .14), height_m=h, thick_m=.42, foot_m=-.3); K.add('floor', 'slab', 'floor', size_m=[W - .3, D - .3], at=[0, h + .02, 0], thick_m=.16, bottom=False, rests_on=['ground', foot]); F = frames(K, W, D, n, S, h); F[0] = F[0][:3] + (h + .02,) + F[0][4:]; K.ground_on = foot; hall = hall_of(K, W, D, K.g('structure', 'thick', .22), n=n); b = frame(K, W, D, 0, 0, n, S, h, door, on=foot, U=frame_ways(K, F, S, door, K.g('structure', 'thick', .22), hall=hall), hall=hall); fix_steps(K, h) if h > .3 else None
    elif how == 'mixed':
        g = mass(K, W, D, 0, 0, 1, S, door, level=level, stairs_=False, thick=K.g('structure', 'ground_thick', .5)); K.dress(g['id'], g['ops'], None, g['P'], 0.0, g['t']); K.footing(g['id']); b = dict(g)
        j = K.g('structure', 'jetty', .3); W2, D2 = W + 2 * j, D + 2 * j; m = max(3, int(round(W2 / 1.2))); X = W2 / 2 - .22
        if n > 1:
            if D > 5.5: middle(K, W - g['t'], D, 0, 0, level, g['H'] - level, 'floor')
            t = K.g('structure', 'thick', .22); y = g['H'] + .36; F = frames(K, W2, D2, n, S, y, 1); U = frame_ways(K, F, S, None, t, (g['P'], g['t'], g['ops'], level - .012)); node = K.level(1, y); K.ground_on = None
            q = ways.joists(K, -X, X, -D2 / 2 - .02, D2 / 2 + .02, g['H'] + .1, m, node, [g['id']], U.well(1), size=(.17, .2), over=j); K.add('deck', 'slab', 'boards', size_m=[W2, D2], at=[0, y, 0], rim=('timber', 'rail'), thick_m=.16, node=node, rests_on=q, holes=U.well(1)); between(K, g, 0, 0, g['H'], node); U.build(0, 'floor', K.last('deck'))
            b = frame(K, W2, D2, 0, 0, n, S, y, None, on=K.last('deck'), first=1, U=U)
    else:
        rise = math.tan(math.radians(K.pitch())) * (W if ridge == 'z' else D) / 2; P = rect(W, D); top = crown(P, gab, level + n * S, rise, up) if up else None
        b = mass(K, W, D, 0, 0, n, S, door, level=level, parapet=par if not up else 0, top=top, crest=None, roof='ladder' if rt == 'flat' and par >= .3 and not (K.main('stack') and W > 7) else None); K.dress(b['id'], b['ops'], None, P, 0.0, b['t']); K.footing(b['id'])
        if level > .3: fix_steps(K, level)
        if K.g('ornament', 'string') and n > 1:
            for i in range(1, n): K.add('string', 'profile', 'trim', 'cap', over=b['id'], section=[[-.01, level + i * S - .1], [.06, level + i * S - .04], [.06, level + i * S + .1], [-.01, level + i * S + .13]])
        if K.g('ornament', 'quoins'):
            for p in P: K.add('quoin', 'post', 'trim', 'course', at=[p[0] - math.copysign(.2, p[0]), 0, p[1] - math.copysign(.2, p[1])], size_m=.52, height_m=b['H'] - .02, rests_on=['ground'], role='trim')
        if K.g('ornament', 'cornice') and not up: K.cornice(b['id'], b['H'] + (par if rt == 'flat' else 0) - .02, .16, .34)
        if K.g('ornament', 'pilasters'):
            nb, bw = K.bays(W)
            for i in range(nb + 1): x = -W / 2 + bw * i; K.add('pilaster', 'post', 'trim', 'course', at=[max(-W / 2 + .2, min(W / 2 - .2, x)), 0, D / 2 - .1], size_m=.4, height_m=b['H'] - .4, rests_on=['ground'], role='trim')
    H = b['H']; W1, D1 = b['W'], b['D']
    if rt == 'flat':
        if how == 'mass' and K.up and len(K.up.Y) > n: K.flat(b['id'], b['P'], H, b['t'], holes=K.up.well(n)); K.up.build(n - 1, 'floor' if n == 1 else K.last('storey'), 'deck')
        else: K.flat(b['id'], b['P'], H, b['t']); K.no_way['deck'] = 'a flat roof without a parapet: nobody walks on it'
        if D1 - 2 * b['t'] > 4.6 and not (K.main('stack') and W1 > 7): middle(K, W1 - 2 * b['t'] + .44, D1 - 2 * b['t'], 0, 0, level + S * (n - 1), S - .24, 'floor' if n == 1 else K.last('storey'), 'upper' if n > 1 else None); before(K, 'deck', ('inner_posts', 'girder'))
        if K.g('ornament', 'vigas'): vigas(K, b, H)
        if K.g('ornament', 'horns'): horns(K, b['P'], H + par, K.g('ornament', 'horns'))
        if K.g('ornament', 'crest'): K.crest(b['id'], .12, min(.34, b['t'] - .05), node=None)
        if K.main('stack') and n >= 1 and W1 > 7: stack(K, b, H, S, par)
    elif up:
        a, c = (W1, D1) if ridge == 'x' else (D1, W1); i = b['t'] - .04; rec = [-W1 / 2 + (i if ridge == 'x' else 0), -D1 / 2 + (i if ridge == 'z' else 0), W1 / 2 - (i if ridge == 'x' else 0), D1 / 2 - (i if ridge == 'z' else 0)]; K.roof(rec=rec, y=H, ridge=ridge, ends=['buried', 'buried'], verge_m=0, rests_on=[b['id']])
    else:
        go = None; gw = K.g('roof', 'gable_win')
        if gw and K.g('roof', 'type') in ('gable',): go = [{'side': 0, 'size_m': gw, 'sill_m': .7}, {'side': 1, 'size_m': gw, 'sill_m': .7}]
        cover(K, b, ridge, gable_openings=go, gable_pane='pane' if go else None)
        if how != 'mass' and K.g('roof', 'type') == 'gable' and K.g('structure', 'gable_frame', True): K.gable_frame(b['P'], H, K.pitch(), 'roof', ridge == 'x', b['id'])
        if K.g('small', 'beasts'): beasts(K, b, H, ridge)
    if K.g('structure', 'props'): props(K, b, H, ridge)
    if K.g('structure', 'inner_posts'): inner(K, b, H, ridge)
    pk = math.tan(math.radians(K.pitch())) * (D1 if ridge == 'x' else W1) / 2 if rt != 'flat' else .6; c = K.g('small', 'chimney')
    if c and c != 'none':
        cw = 1.1; cuts = [(round(K.storeys[str(i)]['floor_m'] + .03, 3), K.storeys[str(i)]['node']) for i in range(1, n) if str(i) in K.storeys] + [(round(H + .03, 3), 'roof')]
        z, top = (-.18 * D, H + pk + .9) if ridge == 'x' else (-.22 * D, H + pk * .75 + 1.2); fl = fire_floor(K, how, level); t = next(p['thick_m'] for p in K.pieces if p['id'] in ('walls', 'shell')); wx = W1 / 2 + cw / 2 - min(.35, b['t'] - .03, t - .03)          # it stands in the wall, not in the room: the hearth goes there
        for s in (-1, 1) if c == 'both' and ridge == 'x' else (-1,):
            K.chimney(s * wx, z, top, cw, cuts=cuts); n_ = K.last('stack'); gap = wx - cw / 2 - W / 2
            if gap > .15: K.add('breast', 'wall', K.g('small', 'chimney_of', 'foot'), path=rect(gap + .25, cw - .04, s * (W / 2 + gap / 2 + .02), z + .031), height_m=cuts[0][0] - .3, thick_m=.12 if gap < .3 else .2, foot_m=-.3, rests_on=['ground'])      # the storeys above stand out: what joins the wall below to the stack
            K.hearth('W' if s < 0 else 'E', [s * (W / 2 - t), fl, z], 2 * min(.95, D / 2 + z - t - .05), (n_, s * wx, z, cw, cw, top))
    if K.g('small', 'hearth') == 'open' and n == 1: K.hearth(None, [0.0, fire_floor(K, how, level), 0.0], 1.6)
    if wing in ('L', 'T', 'H') and rt != 'flat' and not up and how == 'mass': wings(K, b, wing, S, level)
    if K.g('small', 'porch') and how != 'mixed': porch(K, b, level if how == 'mass' else K.g('structure', 'plinth', .45))
    if K.main('tower') and u.get('tower', True): square_tower(K, b, S, K.main('tower'), level, n)
    if K.g('small', 'awning'): K.add('awning', 'roof', 'boards', type='lean_to', rect=[-W1 * .42, D / 2, W1 * .42, D / 2 + 1.0], at=[0, S + level - .55, 0], ridge='x', pitch_deg=18, eave_m=.1, verge_m=.05, thick_m=.08, role='trim', rests_on=[b['id']])
    K.cls = 'hall' if W * D * n > 190 else 'house'


def fire_floor(K, how, level): return K.g('structure', 'plinth', .45) + .02 if how == 'frame' else level


def fix_steps(K, h):
    """steps before the door that was drawn"""
    if any(p['id'].startswith('step') for p in K.pieces): return
    if hasattr(K, 'hinge'): o, P, y = K.hinge; K.steps(P, o['side'], o['at_m'] + o['size_m'][0] / 2, h, o['size_m'][0] + .3)


def vigas(K, b, H, deep=None):
    """the ends of the roof beams through the wall"""
    q = K.g('ornament', 'viga_out', .4); z = b['z']; X = b['W'] / 2 - .5; n = max(3, int(b['W'] / 1.0)); d = K.g('ornament', 'viga_m', .2)
    for s in (1, -1): K.add('vigas', 'beam', 'timber', 'post', end_material=('timber', 'ends'), **{'from': [b['x'] - X, H - .34, z + s * (b['D'] / 2 - (deep or 1.15 + K.g('structure', 'batter', 0)))], 'to': [b['x'] - X, H - .34, z + s * (b['D'] / 2 + q)]}, sides=6, size_m=[d, d], count=n, step_m=[2 * X / (n - 1), 0, 0], node='roof', rests_on=[b['id']], role='trim')


def horns(K, P, H, h):
    q = .24 + K.g('structure', 'batter', 0)
    for p in P: K.add('horn', 'post', 'wall', at=[p[0] - math.copysign(q, p[0]), H - .05, p[1] - math.copysign(q, p[1])], size_m=.42, height_m=h, top=.45, rests_on=['shell'])


def stack_plan(W, D): w, d = W * .55, D * .62; return w, d, -W / 2 + w / 2 + .02, -D / 2 + d / 2 + .02


def stack(K, b, H, S, par):
    """a smaller storey on the roof, set back: its terrace is the roof below"""
    W, D, x, z = stack_plan(b['W'], b['D']); t = .4
    P = rect(W, D, x, z); ops = K.openings(P, 0, S, (1, 2), door=(2, 0), t=t); ops = [dict(o, id='win') if o['id'] == 'door' else o for o in ops]
    for o in ops:
        if o.get('sill_m', 0) < .1: o['id'] = 'way'
        L = (W, D)[o['side'] % 2]; o['size_m'] = [min(o['size_m'][0], L - 2 * t - .3), o['size_m'][1]]; o['at_m'] = max(t + .1, min(L - t - .1 - o['size_m'][0], o['at_m']))
    for k, (a, c) in enumerate((([-b['W'] / 2 + .2, z + D / 2 - .2], [b['W'] / 2 - .2, z + D / 2 - .2]), ([x + W / 2 - .2, -b['D'] / 2 + .2], [x + W / 2 - .2, z + D / 2 - .3]))): L = math.dist(a, c); K.add('inner_wall', 'wall', 'inside', path=[a, c], height_m=H - .22, thick_m=.36, foot_m=-.1, openings=[{'id': 'way', 'side': 0, 'at_m': L * .3, 'size_m': [1.3, 2.1], 'sill_m': .2 + S * i} for i in range(max(1, int(round((H - .2) / S))))])       # what the upper room stands on
    fix_order(K, 'deck', 'inner_wall'); fix_order(K, 'deck', 'inner_wall2')
    if D > 5:
        middle(K, W - 1.0, 6.0, x, z, .2, H - .24, 'floor'); q = b['W'] / 2 - x - W / 2 - .3
        if q > 4: middle(K, q, 6.0, x + W / 2 + q / 2, z, .2, H - .24, 'floor')
        before(K, 'deck', ('inner_posts', 'girder'))
    w = K.add('upper_room', 'wall', 'wall', path=P, at=[0, H + .01, 0], height_m=S + par * .8, thick_m=t, inside='inside', openings=ops, node='roof', rests_on=[b['id'], 'deck']); K.add('deck2', 'slab', 'roof', inside=w, level_m=S, thick_m=.24, node='roof', role='roof'); K.dress(w, [o for o in ops if o['id'] == 'win'], 'roof', P, H, t, False)
    if K.g('ornament', 'vigas'): vigas(K, dict(P=P, W=W, D=D, x=x, z=z, id=w), H + S, .95)
    lx, lz = b['W'] / 2 - 1.1, b['D'] / 2 - K.g('structure', 'batter', 0.0)
    for s in (-.28, .28): K.add('ladder', 'beam', 'timber', 'rail', **{'from': [lx + s, -.08, lz + 1.06], 'to': [lx + s, H + par + .7, lz - .1 - 1.0 * .7 / (H + par)]}, size_m=[.108, .108], rests_on=['ground', b['id']], role='trim')
    m = int((H + par) / .42); K.add('rungs', 'beam', 'timber', 'rail', **{'from': [lx - .32, .35, lz + .96 - .35 / (H + par)], 'to': [lx + .32, .35, lz + .96 - .35 / (H + par)]}, size_m=[.07, .07], count=m, step_m=[0, .42, -.42 / (H + par)], role='trim', rests_on=['ladder']); i = len(K.storeys) or 1; K.storeys.setdefault('0', {'floor_m': .2, 'node': None}); K.storeys[str(i)] = {'floor_m': r4(H), 'node': 'roof'}; K.no_way['deck2'] = 'the roof of the upper room: nobody walks on it'
    K.way('ladder', None, i, [lx, 0.0, lz + 1.06], 180.0, [lx, H, lz - .5], 180.0, .56, False, 'ladder', outside=True)


def beasts(K, b, H, ridge):
    """crossed boards at the gable tips"""
    p = math.radians(K.pitch()); W, D = b['W'], b['D']; e = K.g('roof', 'verge', .35); th = K.g('roof', 'thick', .14)
    span, l = (D, W) if ridge == 'x' else (W, D); y = H + math.tan(p) * span / 2 + th / math.cos(p) + K.g('roof', 'lift', 0)
    for s in (-1, 1):
        for q in (-1, 1):
            a, c = [s * (l / 2 + e - .02 - .05 * (q > 0)), y - .75, q * .75 / math.tan(p) + q * .02], [s * (l / 2 + e - .02 - .05 * (q > 0)), y + .75, -q * .75 / math.tan(p) + q * .02]
            if ridge == 'z': a, c = [a[2], a[1], a[0]], [c[2], c[1], c[0]]
            K.add('beast', 'beam', 'timber', 'post', **{'from': a, 'to': c}, size_m=[.12, .22], up=[0, 1, 0], taper=.55, node='roof', role='trim', rests_on=[K.last('roof')])


def props(K, b, H, ridge):
    """raking posts along the long walls, from the ground to the wall plate"""
    W, D = b['W'], b['D']; n = max(3, int(W / 2.2)); X = W / 2 - .5; o = K.g('structure', 'props', 1.2); d = [q for q in b['ops'] if q['id'] == 'door']
    for s in (-1, 1):
        for i in range(n):
            x = -X + 2 * X * i / (n - 1)
            if s > 0 and d and abs(on_side(b['P'], 2, d[0]['at_m'] + d[0]['size_m'][0] / 2, 0)[0] - x) < 1.15: continue
            K.add('prop', 'beam', 'timber', 'post', **{'from': [x, -.2, s * (D / 2 + o)], 'to': [x, H - .12, s * (D / 2 + .02)]}, size_m=[.2, .22], up=[0, 0, s], rests_on=['ground', b['id']])


def inner(K, b, H, ridge):
    """two rows of posts that share the roof's load, and their plates"""
    W, D = b['W'], b['D']; n = max(2, int(W / 2.8)); X = W / 2 - 1.4; q = D * .22; h = H + math.tan(math.radians(K.pitch())) * (D / 2 - q) - .3
    pts = [[-X + 2 * X * i / (n - 1), .2, s * q] for i in range(n) for s in (-1, 1)]; K.add('aisle', 'post', 'timber', 'post', points=pts, size_m=.26, height_m=h - .2, rests_on=['floor' if 'floor' in K.ids else 'ground'])
    for s in (-1, 1): K.add('plate', 'beam', 'timber', 'post', **{'from': [-X - .4, h - .11, s * q], 'to': [X + .4, h - .11, s * q]}, size_m=[.2, .22], node='roof', rests_on=['aisle'])


def wings(K, b, how, S, level):
    """wings to the front whose ridge runs into the main roof"""
    W, D, t = b['W'], b['D'], b['t']; ww = min(W * .38, D * .8); out = D * .55; H = b['H'] - .35; n = max(1, int((H - level) / S + .2)); xs = {'L': [W / 2 - ww / 2 - .03], 'T': [0.0], 'H': [-W / 2 + ww / 2 + .03, W / 2 - ww / 2 - .03]}[how]
    for x in xs:
        z0 = D / 2 - t + .06; z1 = D / 2 + out; P = rect(ww, z1 - z0, x, (z0 + z1) / 2); SS = (H - level) / n; ops = []
        keep, K.avoid = K.avoid, []
        for i in range(n): one = dict(K.window()); one['size'] = [min(one['size'][0], ww - 2 * t - .5), one['size'][1]]; ops += K.openings(P, level + i * SS, SS, (1, 3), t=t - .1) + [{'id': 'win', 'side': 2, 'at_m': ww / 2 - one['size'][0] / 2 + .001 * i, 'size_m': one['size'], 'sill_m': level + i * SS + min(one['sill'], SS - one['size'][1] - .35), 'head': one['head'], 'arc': 4}]
        K.avoid = keep
        ops = [o for o in ops if not (o['side'] in (1, 3) and on_side(P, o['side'], o['at_m'], 0)[2] < D / 2 + .3 or o['side'] in (1, 3) and on_side(P, o['side'], o['at_m'] + o['size_m'][0], 0)[2] < D / 2 + .3)]
        K.see.add('way'); way = [{'id': 'way', 'at_m': 0, 'size_m': [min(1.6, ww - 2 * t - .4), 2.2], 'sill_m': level + S * i, 'head': 'flat'} for i in range(n)]; main = next(p for p in K.pieces if p['id'] == b['id']); mid = lambda Q, s, o: dict(o, side=s, at_m=(x - Q[0][0] if s == 0 else Q[1][0] - x) - o['size_m'][0] / 2); ops += [mid(P, 0, dict(o, size_m=[o['size_m'][0] + .05, o['size_m'][1] + .03], sill_m=o['sill_m'] - .02)) for o in way]; main['openings'] = main['openings'] + [mid(b['P'], 2, o) for o in way]
        w = K.add('wing', 'wall', 'wall', path=P, height_m=H, thick_m=t - .1, foot_m=-.3, inside='inside', openings=ops); K.dress(w, ops, None, P, 0.0, t - .1, False); K.footing(w); K.add('wing_floor', 'slab', 'paving' if K.g('structure', 'floor', 'boards') == 'paving' else 'floor', inside=w, level_m=level)
        for i in range(1, n): K.add('wing_storey', 'slab', 'boards', inside=w, level_m=level + S * i, thick_m=.22, node=K.level(i, level + S * i), bottom=True)
        q = K.pitch(); K.roof(rec=[P[0][0], 0.0, P[1][0], z1], y=H, ridge='z', ends=['buried', K.g('roof', 'wing_end', 'gable')], rests_on=[w], columns=None)



def porch(K, b, level):
    o, P, y = K.hinge if hasattr(K, 'hinge') else (None, None, 0)
    if not o: return
    c = on_side(P, 2, o['at_m'] + o['size_m'][0] / 2, 0)[0]; w, d = o['size_m'][0] + 1.5, 1.5; z = b['D'] / 2; h = level + o['size_m'][1] + .3
    K.add('porch_posts', 'post', 'timber', 'post', points=[[c - w / 2 + .12, 0, z + d - .15], [c + w / 2 - .12, 0, z + d - .15]], size_m=.2, height_m=h, rests_on=['ground']); K.add('porch_beam', 'beam', 'timber', 'post', **{'from': [c - w / 2 - .1, h + .1, z + d - .15], 'to': [c + w / 2 + .1, h + .1, z + d - .15]}, size_m=[.2, .2], rests_on=['porch_posts'])
    for s in (-1, 1): K.add('porch_side', 'beam', 'timber', 'post', **{'from': [c + s * (w / 2 - .12), h + .1, z - .1], 'to': [c + s * (w / 2 - .12), h + .1, z + d - .1]}, size_m=[.16, .18], rests_on=['porch_posts', b['id']])
    K.add('porch_roof', 'roof', 'roof', type='gable', rect=[c - w / 2, z - .3, c + w / 2, z + d - .05], at=[0, h + .2, 0], ridge='z', ends=['buried', 'gable'], pitch_deg=min(48, K.pitch()), eave_m=.25, verge_m=.2, thick_m=min(.16, K.g('roof', 'thick', .14)), gable='gable', edge=K.edge(), rests_on=['porch_beam'], role='roof', node='roof')


def tower_plan(b, how): a = how.get('w', 3.6); return a, -b['W'] / 2 + a / 2 - .5, -b['D'] / 2 + a / 2 - .5


def square_tower(K, b, S, how, level=.2, n=1):
    """a squat tower on a back corner: a way in from the top storey of the house, a ladder to the chamber under its roof"""
    level += S * (n - 1)
    a, x, z = tower_plan(b, how); h = b['H'] + how.get('up', 3.4); y = h - 2.5; P = rect(a, a, x, z); ops = [o for o in K.openings(P, h - 2.4, 2.4, (0, 1, 2, 3), fill=1.0)]; w = min(1.2, a - 1.6); way = {'id': 'way', 'side': 2, 'at_m': a / 2 - .4 - w / 2, 'size_m': [w, 2.1], 'sill_m': level}
    w = K.add('tower', 'wall', 'wall', path=P, height_m=h, thick_m=.45, foot_m=-.3, inside='inside', openings=ops + [way]); K.dress(w, ops, None, P, 0.0, .45, False); K.footing(w); i = n; low = 'floor' if n == 1 else K.last('storey'); e = b['t'] + .06; r = (max(x - a / 2 + .47, -b['W'] / 2 + e), max(z - a / 2 + .47, -b['D'] / 2 + e), x + a / 2 - .47, z + a / 2 - .47)
    c = on_side(P, 2, a / 2 - .4, 0)[0]; U = ways.Ways(K, [level - .012, y - .012], [r, r], door=(c, z + a / 2 - .9), top='ladder', loose={0: (0, (r[0] + .45 if c > x else r[2] - .45, r[3] - .3))}, nodes=[K.level(n - 1, level), 'roof']); K.add('chamber', 'slab', 'boards', inside=w, level_m=y, thick_m=.2, node='roof', bottom=True, holes=U.well(1), role='floor'); U.build(0, low, 'chamber'); K.storeys[str(i)] = {'floor_m': r4(y), 'node': 'roof'}
    for q in K.stairs.values():
        if q['piece'] == K.last('ladder'): q['from'], q['to'] = i - 1, i
    K.roof(over=w, kind='hip', ridge='long', pitch_deg=K.pitch() + 4, node='roof', sag_m=0, lift_m=0)


# ------------------------------------------------------------------ halls with aisles, vaults and buttresses
@form('nave', 'a tall nave, with aisles behind arcades, buttresses at every bay, a tower or turrets at the front')
def _nave(K, w, n, u):
    W, D = w; bay = K.g('structure', 'bay', 4.0); nb = max(2, int(round(D / bay))); m0 = K.g('structure', 'thick', .7) + .12; bw = (D - 2 * m0) / nb; aisle = K.g('structure', 'aisle', 0.0) * W; aisle = aisle if aisle > 2.6 * K.g('structure', 'thick', .7) else 0.0; Wn = W - 2 * aisle; H = K.g('structure', 'height', 7.5); t = K.g('structure', 'thick', .7); Pn = rect(Wn, D); level = .3; win = K.window(); A = K.g('openings', 'arcade', {}); ops = []
    ha = K.g('structure', 'aisle_h', 3.6); f = K.door_size(); f['size'] = [min(2.6, Wn * .3), 3.4]; rose = K.g('openings', 'rose')
    door = {'id': 'door', 'side': 2, 'at_m': Wn / 2 - f['size'][0] / 2, 'size_m': f['size'], 'sill_m': level, 'head': f['head'], 'arc': 6}; ops.append(door); wh, ww = win['size'][1], win['size'][0]
    if rose: ops.append({'id': 'rose', 'side': 2, 'at_m': Wn / 2 - rose / 2, 'size_m': [rose, rose], 'sill_m': H - rose - .35, 'head': 'circle', 'arc': 12})
    else:
        for x in ((Wn / 2,) if Wn < 5 else (Wn * .28, Wn * .5, Wn * .72)): ops.append({'id': 'win', 'side': 2, 'at_m': x - ww / 2, 'size_m': [ww, min(wh, H - 4.6)], 'sill_m': 4.2, 'head': win['head'], 'arc': 4})
    q = max(Wn * .25, t + ww / 2 + .05)
    for k, x in enumerate((q, Wn * .5, Wn - q) if Wn - 2 * q > 2 * ww + .8 else (q, Wn - q)): ops.append({'id': 'win', 'side': 0, 'at_m': x - ww / 2, 'size_m': [ww, H * .55 + (.5 if k == 1 else 0)], 'sill_m': H * .28, 'head': win['head'], 'arc': 4})
    for s in (1, 3):
        for i in range(nb):
            c = m0 + bw * (i + .5)
            if aisle:
                a = min(bw - A.get('pier', .7), A.get('span', 3)); ops.append({'id': 'arch', 'side': s, 'at_m': c - a / 2, 'size_m': [a, min(3.2, ha - .35)], 'sill_m': level, 'head': A.get('head', 'round'), 'arc': 6, 'socket': 'arch'}); top = ha + math.tan(math.radians(28)) * aisle + .35; hh = H - .5 - top; hh > .7 and ops.append({'id': 'win', 'side': s, 'at_m': c - ww * .5, 'size_m': [ww, hh], 'sill_m': top, 'head': win['head'], 'arc': 4, 'rise_m': min(hh * .8, ww * .8) if win['head'] == 'pointed' and hh < ww * 1.1 else None})
            else: h2 = min(wh, H - 2.2); ops.append({'id': 'win', 'side': s, 'at_m': c - ww / 2, 'size_m': [ww, h2], 'sill_m': H - .6 - h2, 'head': win['head'], 'arc': 4, 'splay_m': win.get('splay')})
    tw = K.g('small', 'tower') if u.get('tower', True) else None; peak = H + math.tan(math.radians(K.pitch())) * Wn / 2; yg = level + 3.4 + .5; west = Wn - 2 * t > 3.6 and H > yg + 2.6 and D > 11.4          # west: a gallery over the door
    if aisle:                                                # small arches over the arcade, open to the dark under the aisle roof
        th = min(1.15, math.tan(math.radians(28)) * aisle - .45)
        for s in (1, 3) if th > .6 else ():
            for i in range(nb): ops += [{'id': 'triforium', 'side': s, 'at_m': m0 + bw * (i + .5) + q - .36, 'size_m': [.72, th], 'sill_m': ha + .3, 'head': A.get('head', 'round'), 'arc': 4} for q in ((-.55, .55) if bw > 2.9 else (0,))]
    if tw:
        ta = tw.get('w', 4.0); tz = D / 2 - ta / 2 + .35
        for s in (1, 3) if tw.get('two') else (3,): u0 = along(Pn, s, 0, tz); ops = [o for o in ops if o['side'] != s or o['id'] == 'arch' or not o['at_m'] < u0 + ta / 2 or not o['at_m'] + o['size_m'][0] > u0 - ta / 2]          # nothing opens into the wall of a tower
        o3 = [o for o in ops if o['id'] == 'arch' and o['side'] == 3]; tc = tz if not o3 else (lambda v: Pn[3][1] + side(Pn, 3)[1][1] * v)(min((o['at_m'] + o['size_m'][0] / 2 for o in o3), key=lambda v: abs(v - along(Pn, 3, 0, tz)))); tc = max(tz - .7, min(tz + .7, tc)); ways_ = ([] if o3 else [level]) + ([yg] if west else []); ops += [{'id': 'way', 'side': 3, 'at_m': along(Pn, 3, 0, tc if y == level else tz) - .5, 'size_m': [1.0, 2.1], 'sill_m': y, 'head': f['head'], 'arc': 4} for y in ways_]
    r0 = Wn * .36
    if K.g('structure', 'apse'):                             # a half round for the altar, open to the nave
        aw0 = 2 * (r0 - min(.55, r0 * .26)) - .5; ah0 = min(H * .7 - level - .5, aw0 * 1.55); ops = [o for o in ops if o['side'] != 0 or abs(o['at_m'] + o['size_m'][0] / 2 - Wn / 2) > r0 + o['size_m'][0] / 2] + [{'id': 'arch', 'side': 0, 'at_m': Wn / 2 - aw0 / 2, 'size_m': [aw0, ah0], 'sill_m': level, 'head': A.get('head', win['head'] if win['head'] != 'flat' else 'round'), 'arc': 6}]
    ops = [{k: v for k, v in o.items() if v is not None} for o in ops]
    nave = K.add('nave', 'wall', 'wall', path=Pn, height_m=H, thick_m=t, foot_m=-.4, inside='inside', reveal=('trim', 'course'), openings=ops); K.add('floor', 'slab', 'paving', inside=nave, level_m=level); K.add('panes', 'leaf', 'pane', of=nave, opening='win', back_m=.3, edges=False)
    if rose: K.add('rose_pane', 'leaf', 'pane', of=nave, opening='rose', back_m=.3, edges=False); K.add('rose_ring', 'frame', 'trim', 'ledge', of=nave, opening='rose', width_m=.25, out_m=.1)
    K.see |= {'arch', 'triforium', 'way'}; K.tall('nave', 'nave', [-Wn / 2 + t, -D / 2 + t, Wn / 2 - t, D / 2 - t], level, H)
    if west:
        ax = Wn / 2 - t; z1 = D / 2 - t; z0 = z1 - 2.6; L = 2 * ax + .1; mid = min(2.6, L * .4); sd = (L - mid) / 2 - .95; hh = yg - .24 - level; Q = [[-L / 2, z0 + .4], [L / 2, z0 + .4]]; o2 = [{'id': 'arch', 'side': 0, 'at_m': L / 2 - mid / 2, 'size_m': [mid, hh - .4], 'head': A.get('head', win['head'] if win['head'] != 'flat' else 'round'), 'arc': 6}] + [{'id': 'arch', 'side': 0, 'at_m': q - sd / 2, 'size_m': [sd, hh - .65], 'head': A.get('head', win['head'] if win['head'] != 'flat' else 'round'), 'arc': 6} for q in (.45 + sd / 2, L - .45 - sd / 2) if sd > .9]
        K.add('screen', 'wall', 'inside', path=Q, closed=False, at=[0, level - .04, 0], height_m=hh + .07, thick_m=.5, foot_m=-.5, openings=o2, rests_on=['ground'], reveal=('trim', 'course')); K.add('west_gallery', 'slab', 'boards', path=rect(2 * ax + .16, 2.76, 0, z0 + 1.3 + .02), at=[0, yg - .012, 0], thick_m=.228, node=K.level(1, yg), bottom=True, rests_on=[nave, 'screen'], role='floor'); e0 = -ax + .03
        if not tw:                                           # up from the nave: a stair along its wall, or a ladder where arcades stand there
            f3 = ways.Flight('ladder', yg - level + .012, ways.STEEP, .24) if aisle else ways.Flight('straight', yg - level + .012, ways.TIERS[2], .24); x3 = -ax + (.55 if aisle else f3.w / 2 + .04); U = ways.Ways(K, [level - .012, yg], [(-ax, -z1, ax, z1)] * 2, th=.24, look='stone', fixed={0: f3.placed(180, (x3, z0 + (.34 if aisle else .04) - (f3.run if aisle else f3.n * f3.run)))}); U.build(0, 'floor', 'west_gallery', rail='hand'); e0 = x3 + (.38 if aisle else f3.w / 2 + .08)
        balustrade(K, [((e0, z0 + .06), (ax - .03, z0 + .06))], yg, K.level(1, yg), 'west_gallery', ('trim', 'course'), gap=.5)
    K.dress(nave, [door], None, Pn, 0.0, t); K.steps(Pn, 2, Wn / 2, level, 2.8); K.footing(nave, .5)
    if aisle:
        for s in (-1, 1):
            x0, x1 = Wn / 2 - .08, W / 2; zf = tz - ta / 2 + .08 if tw and (s < 0 or tw.get('two')) else D / 2 - .1; P = [[s * x0, -D / 2 + .1], [s * x1, -D / 2 + .1], [s * x1, zf], [s * x0, zf]]; P = P[::-1] if s > 0 else P; so = 1; L = zf + D / 2 - .1; zm = (zf - D / 2 + .1) / 2; o2 = []; m = max(1, int(round(nb * L / D)))          # it ends at the tower
            for i in range(m): c = L * (i + .5) / m; h2 = min(wh, ha - 1.6); c = max(t * .8 + ww / 2 + .06, min(L - t * .8 - ww / 2 - .06, c)); o2.append({'id': 'win', 'side': so, 'at_m': c - ww / 2, 'size_m': [ww, h2], 'sill_m': 1.2, 'head': win['head'], 'arc': 4})
            q = K.add('aisle', 'wall', 'wall', path=P, closed=False, height_m=ha, thick_m=t * .8, foot_m=-.4, inside='inside', reveal=('trim', 'course'), openings=o2, rests_on=['ground']); K.add('aisle_panes', 'leaf', 'pane', of=q, opening='win', back_m=.25, edges=False); K.add('aisle_floor', 'slab', 'paving', path=rect(x1 - x0 - t * .8 + .06, L - t * 1.6 + .06, s * (x0 + x1 - t * .8) / 2, zm), at=[0, level - .012, 0], thick_m=.2, rests_on=['ground'], bottom=False)
            lean(K, s, x0 - .1, x1, L, ha, 28, q, nave, zm)
    but = K.g('ornament', 'buttress'); x1 = W / 2
    if but:
        bh, bo, bt = (ha if aisle else H) * .92, but.get('out', 1.0), but.get('type', 'stepped')
        for s in (1, -1):
            for i in range(nb + 1):
                z = max(-D / 2 + .45, min(D / 2 - .45, -D / 2 + m0 + bw * i))
                if tw and (s < 0 or tw.get('two')) and z > tz - ta / 2 - .4: continue
                K.add('buttress', 'buttress', 'wall', type=bt if bt != 'flying' else 'stepped', height_m=bh, out_m=bo, width_m=but.get('w', .75), at=[s * (x1 - .02 if aisle else Wn / 2), 0, z], rot_deg=[0, 90 * s, 0], sink_m=.4)
                if but.get('pinnacle'): h = but['pinnacle']; X = s * ((x1 if aisle else Wn / 2) + bo * .28); y = bh * .86; K.add('needle_foot', 'post', 'trim', 'course', at=[X, y - .5, z], size_m=.56, height_m=1.3, rests_on=[K.last('buttress')]); K.add('needle', 'post', 'trim', 'course', at=[X, y + .78, z], size_m=.46, height_m=h, top=.08, rests_on=[K.last('needle_foot')])
            if bt == 'flying' and aisle:
                for i in range(1, nb): z = -D / 2 + m0 + bw * i; hf = H * .82; K.add('flyer', 'buttress', 'wall', type='flying', height_m=hf, out_m=aisle + bo * .95, width_m=.5, pier_m=bo * .7, bar_m=.42, at=[s * (Wn / 2), 0, z], rot_deg=[0, 90 * s, 0], sink_m=.4, cap=('trim', 'ledge'))
    r = K.roof(over=nave, ridge='z', gable='wall')
    if K.g('structure', 'vault') and K.wealth >= 2:
        vh = K.g('structure', 'vault'); hv = {'groin': 'groin', 'rib': 'groin', 'barrel': 'barrel'}[vh]; span = Wn - 2 * t; head = 'round' if vh != 'rib' else 'pointed'; rise = min(span * (.5 if head == 'round' else .62), H * .4)
        for i in range(nb if hv == 'groin' else 1): short = 2.7 if west and tw and hv == 'barrel' else 0.0; L = (D - 2 * t - short) / (nb if hv == 'groin' else 1); K.add('vault', 'vault', 'inside', type=hv, size_m=[L, span], rise_m=rise, head=head, arc=6, thick_m=.22, at=[0, H - rise - .3, -D / 2 + t + L * (i + .5)], rot_deg=[0, 90, 0], node='roof', rests_on=[nave])
    ap = K.g('structure', 'apse')
    if ap:
        n0 = 5; zb = -D / 2 + t * .4; AP = [[r0 * math.cos(math.pi * k / n0), zb - r0 * math.sin(math.pi * k / n0)] for k in range(n0 + 1)]; ta0 = min(.55, r0 * .26); l0 = math.dist(AP[0], AP[1]) - ta0 * .45; w0 = min(ww, l0 * .55); lw = math.dist(AP[0], AP[1])
        a = K.add('apse', 'wall', 'wall', path=AP, height_m=H * .7, thick_m=ta0, foot_m=-.4, inside='inside', role='body', openings=[{'id': 'win', 'side': k, 'at_m': lw / 2 - w0 / 2, 'size_m': [w0, min(wh, 1.7)], 'sill_m': 1.8, 'head': win['head'], 'arc': 4} for k in (1, 2, 3)] + [{'id': 'arch', 'side': n0, 'at_m': r0 - aw0 / 2, 'size_m': [aw0, ah0], 'sill_m': level, 'head': A.get('head', win['head'] if win['head'] != 'flat' else 'round'), 'arc': 6}]); K.add('apse_floor', 'slab', 'paving', inside=a, level_m=level + .1); K.add('apse_panes', 'leaf', 'pane', of=a, opening='win', back_m=.25, edges=False); K.add('apse_roof', 'roof', 'roof', type='cone', over=a, pitch_deg=32, eave_m=.25, thick_m=.14, edge=K.edge(), node='roof'); K.footing(a, .5)
    if tw:
        a = ta; up = tw.get('h', 1.35) * peak; tt = tw.get('t', .8); xs = [-Wn / 2 - a / 2 + .5, Wn / 2 + a / 2 - .5] if tw.get('two') else [-Wn / 2 - a / 2 + .5]
        for x in xs:
            z = D / 2 - a / 2 + .35; P = rect(a, a, x, z); o = [{'id': 'win', 'side': s, 'at_m': a / 2 - ww * .7, 'size_m': [ww * 1.4, min(2.2, wh)], 'sill_m': up - 3.0, 'head': win['head'], 'arc': 4} for s in range(4)] + [{'id': 'slit', 'side': 2, 'at_m': a / 2 - .15, 'size_m': [.3, 1.2], 'sill_m': up * .4, 'splay_m': .15}]; first = x == xs[0]; o += [{'id': 'way', 'side': 1, 'at_m': along(P, 1, 0, tc if y == level else z) - .5, 'size_m': [1.0, 2.1], 'sill_m': y, 'head': f['head'], 'arc': 4} for y in [level] + ([yg] if west else [])] if first else []
            v = K.add('tower', 'wall', 'wall', path=P, height_m=up, thick_m=tt, foot_m=-.4, openings=o, inside='inside', role='body'); K.add('tower_panes', 'leaf', 'pane', of=v, opening='win', back_m=.3, edges=False); K.footing(v, .6); K.cornice(v, up - .02, .16, .4); K.cornice(v, up * .62, .1, .3)
            flat = tw.get('top') == 'battlement'; U = None
            if first:                                        # one tower has the way up: to the gallery, to the bells, and out onto its top
                R = (x - a / 2 + tt, z - a / 2 + tt, x + a / 2 - tt, z + a / 2 - tt); yb = up - 4.0; y0 = yg if west else level; k = max(1, int(round((yb - y0) / 4.2))); Y = [level - .012] + ([yg] if west else []) + [y0 + (yb - y0) * (i + 1) / k for i in range(k)] + ([up - .312] if flat else []); K.add('tower_floor', 'slab', 'paving', inside=v, level_m=level); low = 'tower_floor'
                r9 = a / 2 - tt; U = ways.Ways(K, Y, [R] * len(Y), th=.22, fixed={0: ways.newel(Y[1] - Y[0] + .012, .22, x, z, r9, 0, most=r9 + .03)} if west and r9 > .95 else None, keep=[(i, (R[2] - .5, c - .5, R[2], c + .5)) for i, c in ((0, tc), (1, z)) if i == 0 or west], door=(R[2] - .45, tc), top='ladder', on_top=flat, look='boards')
                for i in range(1, len(Y) - (1 if flat else 0)): K.add('tower_storey', 'slab', 'boards', inside=v, level_m=Y[i], thick_m=.22, node=K.level(i, Y[i]), holes=U.well(i), bottom=True); U.build(i - 1, low, K.last('tower_storey')); low = K.last('tower_storey')
            if flat:
                K.add('tower_deck', 'slab', 'floor', inside=v, level_m=up - .3, thick_m=.3, bottom=True, node='roof', holes=U.well(len(Y) - 1) if U else None); U and U.build(len(Y) - 2, low, K.last('tower_deck')); K.crest(v, .5, .4)
                if not U: K.no_way[K.last('tower_deck')] = 'the top of the second tower: nothing up there but its parapet'
            else: K.add('spire', 'roof', 'roof', type='hip', over=v, pitch_deg=tw.get('pitch', 55), eave_m=.2, thick_m=.14, edge=K.edge(), node='spire', ends=None); K.finial(x, up + math.tan(math.radians(tw.get('pitch', 55))) * a / 2, z, 1.1, .12, 'spire', 'spire')
    if K.g('small', 'spires'):
        for x in (-Wn / 2 + .1, Wn / 2 - .1):
            a = 1.25; y = H + .6; v = K.add('turret', 'wall', 'wall', round_m=a * .62, sides=8, height_m=y, thick_m=.3, foot_m=-.4, at=[x, 0, D / 2 - .1]); K.add('needle_roof', 'roof', 'roof', type='cone', over=v, sides=8, height_m=K.g('small', 'spires'), eave_m=.12, thick_m=.1, node='roof', edge=K.edge()); K.finial(x, y + K.g('small', 'spires') + .1, D / 2 - .1, .8, .09, 'roof', K.last('needle_roof'))
    K.cls = 'hall'


def lean(K, s, x0, x1, D, y, p, wall, nave, z=0.0):
    """a lean-to between a high wall and a low one; drawn as a gable roof cut at the high wall"""
    q = K.add('aisle_roof', 'roof', 'roof', type='lean_to', size_m=[D, x1 - x0], pitch_deg=p, at=[s * (x0 + x1) / 2, y, z], rot_deg=[0, 90 * s, 0], ridge='x', eave_m=.25, verge_m=.08, thick_m=.14, edge=K.edge(), gable='gable', node='roof', rests_on=[wall, nave]); return q


# ------------------------------------------------------------------ castles
def rooms_of(r, t, sides): return (r - t) * math.cos(math.pi / sides)


def round_tower(K, x, z, r, H, sides=12, door=None, hat=None, node_hat='roof', name='tower', slits=((20, .3), (140, .52), (250, .7)), wins=(), taper=.35, floors=True, levels=None, ways_out=(), spins=(), how=None, climb=True, thick=None, ids=None):
    """levels: its floors from the ground up, without the top; every 3 m or so when nobody says. ways_out [(degrees, floor, width)]: doors higher up, onto a wall or into the next room. climb False: floors for the eye, reached from ways_out; ids: which storeys of the building they are, when it has fewer than those"""
    t = thick or min(1.25, r * (.4 if r > 2.4 else .3)); hat = K.g('small', 'hat') if hat is None else hat; m = max(1, int(round((H - .3) / 3.1 - .15))); L = list(levels or [.25 + (H - .31) * i / m for i in range(m)]); f = K.door_size(); outs = [(d, L[i], w) for d, i, w in ways_out]; taken = ([(door, .25, 1.3)] if door is not None else []) + outs
    if outs: K.see.add('way'); f = dict(f, head='round' if f['head'] == 'horseshoe' else f['head'])          # a horseshoe bulges: with others beside it no wall is left
    ops = [{'id': 'slit', 'at_deg': d, 'sill_m': next((l + .3 for l in L[1:] if -.2 < H * q - l < .25), H * q), 'size_m': [.26, 1.3], 'splay_m': .22} for d, q in slits if all(abs((d - a + 180) % 360 - 180) > 40 or H * q > y + 2.5 or H * q + 1.4 < y for a, y, _ in taken)]
    if door is not None: ops.append({'id': 'door', 'at_deg': door, 'size_m': [1.3, 2.3], 'sill_m': .25, 'head': f['head'], 'arc': 4})
    for d, y, w in outs: ops.append({'id': 'way', 'at_deg': d % 360, 'size_m': [w, 2.4 if f['head'] in ('pointed', 'ogee') else 2.1], 'sill_m': y + .01, 'head': f['head'], 'arc': 4})
    for d, y, a, b in wins: y = next((l + .45 for l in L if -.4 < y - l < .4), y); ops.append({'id': 'win', 'at_deg': d, 'sill_m': y, 'size_m': [a, b], 'head': K.window()['head'], 'arc': 4})
    v = K.add(name, 'wall', 'wall', round_m=r, sides=sides, height_m=H, thick_m=t, top_thick_m=t * (1 - (taper if r > 2.4 else .04)), foot_m=-.5, at=[x, 0, z], openings=ops, inside='inside'); K.footing(v)
    if any(o['id'] == 'win' for o in ops): K.add('tower_panes', 'leaf', K.g('openings', 'pane', 'pane'), of=v, opening='win', back_m=.2, edges=False)
    if door is not None: K.add('ring', 'frame', 'trim', 'ledge', of=v, opening='door', width_m=.22, out_m=.07)
    if floors:
        kiosk = K.g('small', 'kiosks'); up = not hat and not kiosk; Y = [y - .012 for y in L] + ([H - .06] if up else []); U = ways.Ways(K, Y, ways.Round(x, z, rooms_of(r, t, sides), door if door is not None else 90, how, spins=spins), th=.22, look='stone', on_top=up, top=None if climb else 'ladder') if climb is True else None
        g = low = K.add('tower_floor', 'slab', 'paving', inside=v, level_m=L[0])
        great = r - t > 3.3; under = None
        for i in range(1, len(L)):
            if great: under = pier(K, x, z, Y[i - 1], Y[i] - Y[i - 1] - .22, K.level(ids[i - 1] if ids else i - 1, Y[i - 1]) if i > 1 else None, low)
            K.add('tower_storey', 'slab', 'boards', inside=v, level_m=L[i], thick_m=.22, node=K.level(ids[i] if ids else i, Y[i]), holes=U.well(i) if U else None, bottom=True, rests_on=[v, under] if under else None); U and U.build(i - 1, low, K.last('tower_storey')); low = K.last('tower_storey')
        if great: under = pier(K, x, z, Y[-1] if len(Y) == len(L) else Y[-2], H - .36 - L[-1], K.level(ids[-1] if ids else len(L) - 1, L[-1]) if len(L) > 1 else None, low)
        q = Flight_up(K, x, z, r, t, H, low, L, Y, ids) if up and not U else None
        top = K.add('tower_top', 'slab', 'floor', inside=v, level_m=H - .048 if up or kiosk else H - .06, thick_m=.3, node='roof', bottom=True, role='floor' if up or kiosk else 'roof', rests_on=[v, under] if under else None, holes=U.well(len(L)) if U and up else [[list(p) for p in q.hole]] if q else None)
        if U and up: U.build(len(L) - 1, low, top)
        if q: q.U.W = [None] * (len(L) - 1) + [q]; q.U.build(len(L) - 1, low, top)
    crown_of(K, v, H)
    if hat: R = r * .72; K.add('tower_hat', 'roof', 'hat', type='cone', at=[x, H + .0, z], radius_m=R, sides=sides, eave_m=.3, pitch_deg=hat, thick_m=.12, skirt_m=.5 if hat > 45 else None, skirt_deg=35 if hat > 45 else None, node=node_hat, rests_on=[v], under='full'); tilt = math.tan(math.radians(hat)); K.finial(x, H + tilt * R - (.38 * (tilt - math.tan(math.radians(35))) if hat > 45 else 0), z, .9, .1, node_hat, K.last('tower_hat'))
    if not hat and floors and kiosk: K.kiosk(x, z, H - .1, min(1.25, r * .52), 1.75, node_hat, K.last('tower_top')); K.no_way[K.last('tower_top')] = K.no_way[K.last('kiosk_foot')] = 'the floor of a small open pavilion, only for the eye'
    return v


def pier(K, x, z, y, h, node, on):
    """a great tower: a stone pier in the middle of every storey, for no beam goes all the way across"""
    return K.add('pier', 'post', 'wall', at=[x, y, z], points=[[0, 0, 0]], size_m=.8, sides=8, height_m=h, node=node, rests_on=[on], role='post')


def Flight_up(K, x, z, r, t, H, low, L, Y, ids=None):
    """a ladder alone, from the last floor of a tower to its top"""
    f = ways.Flight('ladder', Y[-1] - Y[-2] + .012, ways.STEEP, .3).placed(0, (x, z + .9)); f.U = ways.Ways.__new__(ways.Ways); f.U.K, f.U.Y, f.U.nodes, f.U.look, f.U.rooms = K, Y, [K.level(ids[i] if ids else i, y) for i, y in enumerate(Y[:-1])] + ['roof'], 'stone', ways.Round(x, z, r - t); f.U.ids = ids; K.storeys[str(ids[-1] if ids else len(Y) - 1)] = {'floor_m': round(Y[-1], 4), 'node': 'roof'}; return f


def crown_of(K, v, H, corbels=.0):
    """a string course, then battlements a little out over it. A battered wall has leaned in by b at its top: both follow its face there, not its foot's"""
    w = next(x for x in K.pieces if x['id'] == v) if isinstance(v, str) else v; b = w['thick_m'] - (w.get('top_thick_m') or w['thick_m']); at = lambda y: -b * max(0.0, min(1.0, y / w['height_m'])); o = K.g('ornament', 'overhang', .14); K.add('corbel', 'profile', 'trim', 'cap', over=v, section=[[at(H) - .3, H - .5], [at(H - .5) + .02, H - .5], [at(H) + o + .06, H - .16], [at(H) + o + .06, H + .02], [at(H) - .3, H + .02]], top_material=('trim', 'ledge')); K.add('parapet', 'battlement', 'wall', over=v, inset_m=b - o, height_m=.5, thick_m=.36, crest=K.merlons(dict({'type': 'square', 'merlon_m': [.75, .65], 'gap_m': .5}, **({'type': K.g('ornament', 'crest')} if isinstance(K.g('ornament', 'crest'), str) else K.g('ornament', 'crest') or {})), K.round_of(v)))
    if K.g('ornament', 'band'): K.add('band', 'profile', 'band', over=v, section=[[at(H - y) + x, H - y] for x, y in ((.02, 1.5), (.05, 1.45), (.05, .85), (.02, .8))])


@form('curtain', 'a stretch of town or castle wall with a walk on top, thick enough to stand by itself', solid=True)
def _curtain(K, w, n, u):
    L, T = w; H = K.g('structure', 'curtain_h', 6.0); T = max(1.8, T); P = rect(L, T); v = K.add('curtain', 'wall', 'wall', path=P, height_m=H, thick_m=T / 2 - .06, top_thick_m=T / 2 - .16, foot_m=-.5, openings=[]); K.add('walk', 'slab', 'paving', inside=v, level_m=H - .02, thick_m=.4, bottom=True, role='floor')
    K.add('corbel', 'profile', 'trim', 'cap', over=v, section=[[-.3, H - .4], [.02, H - .4], [.16, H - .12], [.16, H + .03], [-.3, H + .03]]); c = K.g('ornament', 'crest', 'square'); K.add('parapet', 'battlement', 'wall', over=v, on_sides=[2], inset_m=.02, height_m=.55, thick_m=.45, crest=K.merlons(dict({'type': 'square', 'merlon_m': [.8, .7], 'gap_m': .5}, **({'type': c} if isinstance(c, str) else c)), L))
    up = flight(K, L, T, H, v) if K.req.get('stair') is not None else None
    if not up: K.add('rail', 'wall', 'wall', path=[[L / 2, -T / 2], [-L / 2, -T / 2]], at=[0, H, 0], height_m=.8, thick_m=.35, rests_on=[v])            # toward the yard a plain breast wall: nobody shoots that way
    K.storeys.update({'0': {'floor_m': 0.0, 'node': None}, '1': {'floor_m': H, 'node': None}})
    if not up: K.no_way['walk'] = 'the walk of a stretch of wall: reached from the towers and the steps beside it'
    K.footing(v, .5); m = max(0, int(L / 6) - 1)
    if K.g('ornament', 'band'): K.add('band', 'profile', 'band', over=v, section=[[.0, H - 1.35], [.05, H - 1.3], [.05, H - .75], [.0, H - .7]])
    for i in range(m): [K.add('pier', 'buttress', 'wall', type='plain', height_m=H * .75, out_m=.8, width_m=1.0, at=[-L / 2 + L * (i + 1) / (m + 1), 0, q * (T / 2 - .05)], rot_deg=[0, 0 if q > 0 else 180, 0], sink_m=.4) for q in (1, -1) if q > 0 or not up or not up[0] - .6 < -L / 2 + L * (i + 1) / (m + 1) < up[1] + .6]
    K.cls = 'bridge'


def flight(K, L, T, H, v):
    """stone steps up the inner face to the walk, a landing at their head and a gap in the rail there; K.req["stair"]: where they begin, metres from the middle. Returns the stretch they take, or None"""
    n = max(3, int(math.ceil(H / .222))); run = .3; w = 1.7; x = float(K.req['stair']); e = x + n * run; f = e + 1.8; z = -T / 2 - w / 2
    if x < -L / 2 + .3 or f > L / 2 - .3: raise BuildError('stair: the steps to a walk at %.1f m take %.1f m; from %.1f they leave this wall of %.1f m' % (H, f - x, x, L))
    K.add('steps', 'stairs', 'paving', rise_m=H, width_m=w, step_m=[H / n, run], at=[x, 0, z], rot_deg=[0, -90, 0], below='solid', riser=('wall',), side=('wall',), rests_on=['ground'])
    K.add('landing', 'slab', 'paving', rim=('wall',), at=[0, H, 0], path=[[e, z - w / 2], [f, z - w / 2], [f, z + w / 2 + .05], [e, z + w / 2 + .05]], thick_m=H, role='body', rests_on=['ground'])
    K.way('straight', None, 1, [x, 0.0, z], 90.0, [e, H, z], 90.0, w, True, 'steps', outside=True)
    for i, (a, b) in enumerate(((-L / 2, e + .1), (f - .1, L / 2))): K.add('rail', 'wall', 'wall', path=[[b, -T / 2], [a, -T / 2]], at=[0, H, 0], height_m=.8, thick_m=.35, rests_on=[v])
    return x, f


@form('palisade', 'a run of sharpened trunks rammed into the ground, two rails behind them', solid=True)
def _palisade(K, w, n, u):
    L = w[0]; n = max(3, int(round(L / .42))); pts = [[-L / 2 + L * (i + .5) / n, -.7 + K.R.uniform(-.25, .1), K.R.uniform(-.05, .05)] for i in range(n)]; h = K.g('structure', 'fence_h', 2.7)
    for s in range(3): K.add('stakes', 'post', 'timber', 'post', points=pts[s::3], size_m=[.3, .34, .27][s], height_m=h + .7 + [0, .22, -.14][s], sides=6, top=.3, rests_on=['ground'], closed='none')
    for y in (.8, 1.9): K.add('rail', 'beam', 'timber', 'post', **{'from': [-L / 2, y, -.2], 'to': [L / 2, y + .06, -.2]}, size_m=[.16, .16], sides=5, rests_on=['stakes'], role='trim')
    K.cls = 'bridge'


@form('tower', 'a round or square tower with a crown', solid=False)
def _tower(K, w, n, u):
    r = min(w) / 2; S = K.storey(); H = .25 + n * S + .6
    walk = K.req.get('walk')
    if K.g('structure', 'square'): square_keep(K, 2 * r, 2 * r, n, S, turrets=False)
    elif walk:                                               # it stands where walls meet: a floor level with their walk and a door to each; the stair keeps to the far side
        y = walk['at_m']; k = max(1, int(round((y - .25) / 3.0))); H = max(H, y + 2.95); m = max(1, int((H - y) / 2.9)); th = min(.95, r * .26) if r < 5 else 1.2; inner = rooms_of(r, th, 12) > 1.75
        round_tower(K, 0, 0, r, H, door=90, hat=K.g('small', 'hat', 0), slits=((250, .25), (290, .6)), levels=[.25 + (y - .25) * i / k for i in range(k)] + [y + (H - y) * i / m for i in range(m)], ways_out=[(d, k, .95) for d in walk.get('doors') or ()], thick=th, spins=[(172, 0 if inner else 15.5)])
    else: round_tower(K, 0, 0, r, H, door=90, hat=K.g('small', 'hat', 0), wins=((90, H * .55, .9, 1.6),) if n > 1 else (), slits=((10, .25), (170, .45), (290, .6)))
    K.cls = 'tower'


def square_keep(K, W, D, n, S, turrets=True):
    t = K.g('structure', 'thick', 1.1); fire = D - 2 * t > 4.5; K.avoid = [(3, D * .4 - 1.05, D * .4 + 1.05)] if fire else []
    b = mass(K, W, D, 0, 0, n, S, (2, None), level=.25, fill=[0, .34, .6, .6], thick=K.g('structure', 'thick', 1.1), parapet=.35, look='stone', roof='ladder'); K.dress(b['id'], b['ops'], None, b['P'], 0.0, .8); K.footing(b['id'], .8); H = b['H']
    if fire: K.hearth('W', [-W / 2 + t, .25, D * .1], 2.0)                    # its flue goes up inside the wall
    K.add('top', 'slab', 'floor', inside=b['id'], level_m=H, thick_m=.3, node='roof', bottom=True, role='floor', holes=K.up.well(n)); K.up.build(n - 1, 'floor' if n == 1 else K.last('storey'), 'top'); low = 'floor' if n == 1 else K.last('storey'); D - 2 * t > 4.6 and (middle(K, W - 2 * t + .44, D - 2 * t, 0, 0, .25 + S * (n - 1), S - .3, low, K.level(n - 1, 0) if n > 1 else None, size=.34), before(K, 'top', ('inner_posts', 'girder'))); H2 = H + .35; crown_of(K, b['id'], H2)
    if turrets:
        for i, p in enumerate(b['P']):
            r = max(1.0, W * .13); x, z = p[0] * .97, p[1] * .97; v = K.add('turret', 'wall', 'wall', round_m=r, sides=8, height_m=H2 + 1.7, thick_m=.4, foot_m=-.4, at=[x, 0, z]); crown_of(K, v, H2 + 1.7)
            K.add('turret_top', 'slab', 'floor', inside=v, level_m=H2 + 1.62, thick_m=.2, bottom=True, node='roof', role='roof')
            if K.g('small', 'hat'): K.add('hat', 'roof', 'hat', type='cone', at=[x, H2 + 1.7, z], radius_m=r * .75, sides=8, eave_m=.2, pitch_deg=K.g('small', 'hat'), thick_m=.1, node='roof', rests_on=[v], under='full')
    else:
        for x in (-W / 2 + .5, W / 2 - .5): K.add('strip', 'buttress', 'wall', type='stepped', height_m=H * .8, out_m=.7, width_m=1.0, at=[x, 0, D / 2 - .05], sink_m=.4)
    return b


@form('keep', 'a square great tower with corner turrets')
def _keep(K, w, n, u): S = max(3.0, K.storey(3.2)); square_keep(K, w[0], w[1], n, S, u.get('turrets', True)); K.cls = 'hall'


@form('gate', 'a gatehouse: a passage under a room, between two towers')
def _gate(K, w, n, u):
    W, D = w; S = K.storey(3.4); a = K.door_size(); aw = K.g('openings', 'gate_w', 3.0); ah = K.g('openings', 'gate_h', 3.7); r = max(2.2, K.g('structure', 'tower_r', 1.9)); bw = aw + 2.6; ah2 = {'pointed': 4.2, 'horseshoe': 3.9}.get(a['head'], ah); P = rect(bw, D); yr = max(ah2 + .35, (K.req.get('walk') or {}).get('at_m') or K.g('structure', 'curtain_h', 6.0)); H = yr + 2.85; tz = D * .12; pz = tz - .78          # the room lies level with the walk on the walls to both sides
    ops = [{'id': 'gate', 'side': s, 'size_m': [aw, ah2], 'head': a['head'] if a['head'] != 'flat' else 'round', 'arc': 8, 'socket': 'arch'} for s in (0, 2)] + [{'id': 'slit', 'side': 2, 'at_m': bw / 2 + q - .15, 'size_m': [.3, 1.2], 'sill_m': yr + .7, 'splay_m': .15} for q in (-1.3, 0, 1.3)] + [{'id': 'way', 'side': s, 'at_m': along(P, s, 0, pz) - .6, 'size_m': [1.2, 2.2], 'sill_m': yr} for s in (1, 3)]
    v = K.add('house', 'wall', 'wall', path=P, height_m=H, thick_m=.8, foot_m=-.5, openings=ops, inside='inside', reveal=None); K.add('room', 'slab', 'boards', inside=v, level_m=yr, thick_m=.25, node=K.level(2, yr), bottom=True); K.add('top', 'slab', 'floor', inside=v, level_m=H - .05, thick_m=.3, node='roof', bottom=True, role='roof'); K.add('road', 'slab', 'paving', size_m=[aw - .02, D + 1.2], at=[0, .05, 0], thick_m=.35, bottom=False, rests_on=['ground'], role='floor')
    crown_of(K, v, H); K.add('ring', 'frame', 'trim', 'ledge', of=v, opening='gate', width_m=.35, out_m=.1, in_m=.1)
    if K.g('ornament', 'panel'): portal_panel(K, v, P, aw, ah2, H)
    K.nodes['grate'] = {'move': 'slide', 'axis': [0, 1, 0], 'range': [0, 2.6], 'state': 0, 'about': 'the falling grate'}
    K.add('grate', 'beam', 'timber', 'rail', **{'from': [-aw / 2 + .2, .08, D / 2 - 1.1], 'to': [-aw / 2 + .2, ah2 - .05 - (.0), D / 2 - 1.1]}, size_m=[.11, .11], count=int(aw / .45), step_m=[(aw - .4) / (int(aw / .45) - 1), 0, 0], node='grate', role='panel', rests_on=['road']); K.add('grate_bars', 'beam', 'timber', 'rail', **{'from': [-aw / 2 + .06, .7, D / 2 - 1.1], 'to': [aw / 2 - .06, .7, D / 2 - 1.1]}, size_m=[.09, .13], count=3, step_m=[0, .8, 0], node='grate', role='panel', rests_on=['grate'])
    walk = K.req.get('walk') is not None and abs(yr - K.req['walk']['at_m']) < .02                    # doors to the yard; on the walk's level into the room, and out onto the walk where walls join on ("walk")
    for s in (-1, 1):
        f = lambda d: d if s > 0 else 180 - d; outs = [(f(203), 2, 1.1)] + ([(f(339), 2, .95)] if walk else []); y1 = .25 + (yr - .25) / 2
        round_tower(K, s * (bw / 2 + r - .5), tz, r, H + 1.1, sides=12, door=270, slits=((90, .25), (90 - 90 * s, .55), (90, .62)), thick=.4 if walk else min(.5, r * .3), levels=[.25, y1, yr] if s < 0 else [.25, yr], ways_out=[(a_, i_ if s < 0 else 1, w_) for a_, i_, w_ in outs], spins=[(f(-32), s * 15.5), (f(-32), s * 15.5), (f(-20), s * 15.5)], climb=s < 0, ids=None if s < 0 else [0, 2, 3])          # one tower has the stair; the other is reached through the room
    K.cls = 'hall'


def portal_panel(K, v, P, aw, ah, H):
    """the tiled frame round a great arch"""
    a, d, n, L = side(P, 2); w = aw / 2 + .5
    for s in (-1, 1): K.add('panel', 'post', 'band', at=on_side(P, 2, L / 2 + s * (w + .14), .02, .06), size_m=.3, height_m=ah + .75, rests_on=['ground'], role='trim')
    K.add('panel_top', 'beam', 'band', **{'from': on_side(P, 2, L / 2 - w - .3, ah + .9, .03), 'to': on_side(P, 2, L / 2 + w + .3, ah + .9, .03)}, size_m=[.32, .34], rests_on=['panel'], role='trim')


# ------------------------------------------------------------------ courts
@form('court', 'rooms round an open court behind arcades; the street sees plain walls and one gate', roofs=('gable', 'flat'))
def _court(K, w, n, u):
    W, D = w; S = K.storey(3.2); t = K.g('structure', 'thick', .55); deep = K.g('structure', 'range_m', 3.6); level = .2; flat = K.g('roof', 'type') == 'flat'; par = K.g('roof', 'parapet', .7) if flat else 0.0; H = level + n * S; P = rect(W, D); door = (2, None)
    ops = []
    for i in range(n): ops += K.openings(P, level + i * S, S, (0, 1, 2, 3), fill=K.g('openings', 'street', .12) if i == 0 else K.g('openings', 'street', .12) * 3, door=door if i == 0 else None, t=t)
    g = K.g('openings', 'gate'); d = [o for o in ops if o['id'] == 'door'][0]
    if g: K.see.add('door'); d.update(at_m=W / 2 - g[0] / 2, size_m=[g[0], min(g[1], S * n - .4)], arc=8); ops = [o for o in ops if o is d or not (o['side'] == 2 and o['at_m'] < W / 2 + g[0] / 2 + .4 and o['at_m'] + o['size_m'][0] > W / 2 - g[0] / 2 - .4)]
    crest = K.g('ornament', 'crest'); v = K.add('shell', 'wall', 'wall', path=P, height_m=H + par, thick_m=t, foot_m=-.3, inside='inside', reveal=None, openings=ops); K.dress(v, ops, None, P, 0.0, t); K.footing(v)
    if flat and crest: K.crest(v, .1, min(.34, t - .05))
    if flat and K.g('ornament', 'horns'): horns(K, P, H + par, K.g('ornament', 'horns'))
    cw, cd = W - 2 * deep, D - 2 * deep; C = rect(cw, cd); ring = C + [C[0]]; A = K.arcade(cw)[0]; col = A.get('column'); hh = min(A['h'], S - .45); K.widest = (hh - 1.75) / {'round': .5, 'horseshoe': .84, 'pointed': .75, 'multifoil': .6, 'ogee': .75, 'corbelled': .6}.get(A['head'], .5) if col and A['head'] != 'flat' else 99; q = K.g('openings', 'gallery', True)
    if cw < 3 or cd < 3: raise BuildError('size: a court needs %.0f x %.0f m or more here' % (2 * deep + 3, 2 * deep + 3))
    K.support['deck'] = {'material': 'oak'}; lens = {0: cw, 1: cd, 2: cw, 3: cd}; K.add('court_floor', 'slab', 'paving', path=rect(W - 2 * t + .04, D - 2 * t + .04), at=[0, level - .012, 0], thick_m=.35, rests_on=['ground'], bottom=False)
    tt = .42; YY = [level - .012] + [level + S * i for i in range(1, n)] + ([H] if flat and par >= .3 else []); U = None; strip = (-W / 2 + t, -D / 2 + t, W / 2 - t, -cd / 2 - tt)
    if len(YY) > 1:                                          # the stairs stand in the range at the back; from each gallery one sees the court
        kp, _, wins, _ = keeps(K, P, t, ops); U = ways.Ways(K, YY, [strip] * len(YY), th=.25, keep=kp, door=(0.0, -cd / 2 - tt - .45), wins=[(min(n - 1, max(0, int((q[0] - level) / S))), q[1]) for q in wins], on_top=len(YY) > n, top='ladder' if len(YY) > n else None)
    K.tall('court', 'court', [-cw / 2, -cd / 2, cw / 2, cd / 2], level, H, sky=True)
    for i in range(n):
        y = level + i * S; h = S - .02; ar = K.arches((0, 1, 2, 3), lambda s: lens[s], hh if i == 0 else min(hh, S - .55), 0.0 if i == 0 else .0)
        if col and i == 0:
            pts = []; sp = hh - (min(lens.values()) and ar[0]['size_m'][0] * .5); sp = max(1.7, hh - max(o['size_m'][0] for o in ar) * {'round': .5, 'horseshoe': .9, 'pointed': .75, 'multifoil': .6, 'ogee': .75, 'flat': .0, 'corbelled': .6}.get(A['head'], .5))
            for s in range(4):
                a = [o for o in ar if o['side'] == s]
                for o1, o2 in zip(a, a[1:]): m = (o1['at_m'] + o1['size_m'][0] + o2['at_m']) / 2; pts.append(on_side(C, s, m, y, tt / 2))
                pts.append([C[s][0] + math.copysign(tt / 2, C[s][0]), y, C[s][1] + math.copysign(tt / 2, C[s][1])])
            if A['head'] == 'flat': ar = []; sp = hh; K.support['arcade'] = {'material': 'oak'}
            for o in ar:
                o['size_m'] = [o['size_m'][0], hh - sp]
                if A['head'] == 'horseshoe': o.pop('rise_m', None)
                else: o['rise_m'] = min(hh - sp - .02, o['size_m'][0] * .9)
            K.add('columns', 'post', A.get('of', 'trim'), 'course' if A.get('of', 'trim') == 'trim' else 'post', points=pts, size_m=col, height_m=sp, sides=8 if A.get('of', 'trim') == 'trim' else 4, base='none', capital=A.get('capital', 'cushion'), capital_m=.25, rests_on=['court_floor'], closed='none'); K.add('arcade', 'wall', 'upper', path=ring, closed=False, at=[0, y + sp, 0], height_m=h - sp, thick_m=tt, inside='inside', openings=ar, bottom=True, rests_on=['columns'], reveal='upper', role='beam' if A['head'] == 'flat' else None)
        elif i == 0 or q:
            if not i: K.add('arcade', 'wall', 'upper', path=ring, closed=False, at=[0, y, 0], height_m=h, thick_m=tt, inside='inside', openings=ar, rests_on=['court_floor'], bottom=False)
            else:                                            # each side of the court by itself, for whoever wants to see past the near one
                below = [p['id'] for p in K.pieces if p['id'].rstrip('0123456789') in ('arcade', 'columns', 'gallery_corners')][-5:]
                K.add('gallery_corners', 'post', 'upper', points=[[p[0] + math.copysign(.28, p[0]), y, p[1] + math.copysign(.28, p[1])] for p in C], size_m=.56, height_m=h, node=K.level(i, YY[i]), rests_on=below, closed='top')
                for s in range(4):
                    a, b = ring[s], ring[s + 1]; m = K.level(i, YY[i], 'nesw'[s]); o = side(C, s)[2]; f = [[q[0] + .24 * o[0], q[1] + .24 * o[1]] for q in (a, b)]
                    K.add('arcade', 'wall', 'upper', path=[a, b], closed=False, at=[0, y, 0], height_m=h, thick_m=tt, inside='inside', openings=[dict(q, side=0) for q in ar if q['side'] == s], rests_on=below, bottom=False, node=m); K.add('rail', 'wall', 'upper', path=f, closed=False, at=[0, y, 0], height_m=.75, thick_m=.12, node=m, rests_on=['storey%s' % ('' if (i - 1) * 4 + s == 0 else (i - 1) * 4 + s + 1)], role='panel')
        top = y + S; out = rect(W - 2 * t + .26, D - 2 * t + .26); hole = rect(cw + .08, cd + .08)
        carry = [v] + [p['id'] for p in K.pieces if p['id'].rstrip('0123456789') == 'arcade'][-4 if i else -1:]
        if i < n - 1:
            ox, oz, hx, hz = W / 2 - t + .13, D / 2 - t + .13, cw / 2 + .04, cd / 2 + .04; first = None
            for s, r in enumerate([(-ox, -oz, ox, -hz), (hx, -hz, ox, hz), (-ox, hz, ox, oz), (-ox, -hz, -hx, hz)]): q = K.add('storey', 'slab', 'boards', path=corners(r), holes=U.well(i + 1) if s == 0 else None, at=[0, top, 0], thick_m=.25, node=K.level(i + 1, YY[i + 1], 'nesw'[s]), bottom=True, rests_on=carry, role='floor'); first = first or q
            U.build(i, 'court_floor' if i == 0 else was, first); was = first
        elif flat: K.add('deck', 'slab', 'roof', path=out, holes=[hole] + (U.well(n) or [] if U and len(YY) > n else []), at=[0, top, 0], thick_m=.25, node='roof', bottom=True, rests_on=[v, K.last('arcade')], role='roof'); K.add('lip', 'wall', 'upper', path=ring, closed=False, at=[0, top, 0], height_m=par * .7, thick_m=.3, node='roof', rests_on=[K.last('arcade')], bottom=False, role='wall'); U and len(YY) > n and U.build(n - 1, 'court_floor' if n == 1 else was, 'deck')
    if K.g('ornament', 'band'): K.add('band', 'profile', 'band', path=ring, closed=False, section=[[.0, S + level - .5], [.04, S + level - .46], [.04, S + level - .12], [.0, S + level - .08]], node='upper' if n > 1 else None, rests_on=['arcade'])
    if not flat:
        K.because['span:range_roof*'] = 'four roofs over rooms %.0f m deep, read as one' % deep
        p = K.pitch(); e = K.g('roof', 'eave', .5); dd = deep + tt * .0; ym = H
        for s, (L, x, z, r) in enumerate([(W, 0, -(D / 2 - deep / 2), 0), (D, W / 2 - deep / 2, 0, 90), (W, 0, D / 2 - deep / 2, 0), (D, -(W / 2 - deep / 2), 0, 90)]): K.add('range_roof', 'roof', 'roof', type='gable', size_m=[L - .02 * (s % 2), deep + .8], at=[x * (1 - .0), ym + .01 * (s % 2), z], rot_deg=[0, r, 0], ridge='x', ends=['hip', 'hip'], pitch_deg=p, eave_m=e, thick_m=K.g('roof', 'thick', .14), edge=K.edge(), node='roof', rests_on=[v, K.last('arcade')], curve_deg=K.g('roof', 'curve'), ridge_m=K.g('roof', 'ridge'), ridge_material=K.g('roof', 'ridge_of', 'trim') if K.g('roof', 'ridge') else None, caps='ridge')
    elif K.g('ornament', 'tile_eave'):
        for s, (L, x, z, r) in enumerate([(cw, 0, -cd / 2, 0), (cd, cw / 2, 0, -90), (cw, 0, cd / 2, 180), (cd, -cw / 2, 0, 90)]): K.add('court_eave', 'roof', 'gable', type='lean_to', size_m=[L + .5, .75], at=[x * (1 + .1 / (cw / 2)), H - .1, z * (1 + .1 / (cd / 2))], rot_deg=[0, r, 0], ridge='x', pitch_deg=26, eave_m=.35, verge_m=0, thick_m=.1, node='roof', rests_on=['arcade'], role='trim', edge=K.edge())
    f = K.g('small', 'fountain')
    if f: r = min(1.6, cw * .16); K.add('basin', 'wall', 'trim', 'course', round_m=r, sides=8, height_m=.5, thick_m=.22, at=[0, level, 0], rests_on=['court_floor'], role='body'); K.add('water', 'slab', 'band', round_m=r * .86, sides=8, at=[0, level + .36, 0], thick_m=.1, rests_on=['basin'], role='body', bottom=False); K.add('spout', 'post', 'trim', 'course', at=[0, level, 0], size_m=.3, height_m=1.0, sides=8, capital='flower', capital_m=.35, rests_on=['court_floor'])
    if K.g('ornament', 'portal') or K.g('small', 'corner_towers'): court_front(K, v, P, W, D, H + par, d)
    K.cls = 'hall'


def court_front(K, v, P, W, D, H, d):
    q = K.g('ornament', 'portal')
    if q:
        w = d['size_m'][0]; h = d['size_m'][1] + d['sill_m']; L = w + q.get('side', 1.4) * 2; t = q.get('deep', 1.0); top = max(H + q.get('up', 1.2), h + 1.0); a = K.add('portal', 'arch', 'wall', spans=1, span_m=w + .5, height_m=top, clear_m=min(top - .8, h + .7), head=d['head'] if d['head'] != 'flat' else 'pointed', arc=8, pier_m=q.get('side', 1.4) - .25, thick_m=t, foot_m=-.3, at=[-L / 2, 0, D / 2 + t - .04], reveal='wall'); K.add('portal_ring', 'frame', 'trim', 'ledge', of=a, width_m=.3, out_m=.08)
        if K.g('ornament', 'band'): PP = [[-L / 2, D / 2], [L / 2, D / 2], [L / 2, D / 2 + t - .04], [-L / 2, D / 2 + t - .04]]; portal_panel(K, a, PP, w + .3, min(top - 1.45, h + .6), top)
    r = K.g('small', 'corner_towers')
    if r:
        for p in P: x, z = p[0] * .985, p[1] * .985; a = K.add('corner', 'wall', 'wall', round_m=r, sides=10, height_m=H + .7, thick_m=.45, top_thick_m=.35, foot_m=-.4, at=[x, 0, z]); K.add('corner_top', 'slab', 'roof', inside=a, level_m=H + .4, thick_m=.2, bottom=True, role='roof', node='roof'); K.footing(a)
        if K.g('ornament', 'crest'):
            for i in range(4): K.crest('corner' + (str(i + 1) if i else ''), .1, .3)


# ------------------------------------------------------------------ halls on a platform
@form('pavilion', 'posts on a platform carry a big roof; the walls between them only fill')
def _pavilion(K, w, n, u):
    W, D = w; bw = K.g('structure', 'bay', 3.2); nx = max(1, int(round(W / bw))); nx += 1 - nx % 2; nz = max(1, int(round(D / bw))); y0 = K.g('structure', 'platform', .7); ap = K.g('structure', 'apron', 1.3); S = K.storey(3.4); ps = K.g('structure', 'post_m', .36); deck = K.g('structure', 'deck'); sides = K.g('structure', 'post_sides', 8); node = None
    if deck:                                                 # a floor on short posts, a veranda round it
        pts = [[-W / 2 - ap * .8 + (W + ap * 1.6) * i / nx, -.1, -D / 2 - ap * .8 + (D + ap * 1.6) * j / nz] for i in range(nx + 1) for j in range(nz + 1)]; K.add('stilts', 'post', 'timber', 'post', points=pts, size_m=.2, height_m=y0 - .12 + .1, rests_on=['ground']); K.add('platform', 'slab', 'floor', size_m=[W + 2 * ap, D + 2 * ap], at=[0, y0, 0], thick_m=.14, rim=('timber', 'board'), under='floor', bottom=True, rests_on=['stilts'], role='floor')
    else: K.add('base', 'wall', 'foot', path=rect(W + 2 * ap, D + 2 * ap), height_m=y0 - .08, thick_m=(min(W, D) + 2 * ap) / 2 - .1, foot_m=-.3, role='foot'); K.add('platform', 'slab', 'paving', size_m=[W + 2 * ap + .16, D + 2 * ap + .16], at=[0, y0, 0], thick_m=.16, rim=('trim', 'ledge'), bottom=False, rests_on=['base', 'ground'], role='floor')
    ns = max(1, int(round(y0 / .24))); K.add('stairs', 'stairs', 'trim', 'step', rise_m=y0, width_m=min(W / nx * 1.0, 3.2), step_m=[.24, .34], at=[0, 0, D / 2 + ap + .34 * ns + (.11 if not deck else 0)], side=('trim', 'course'), riser=('trim', 'course')) if not deck else K.add('stairs', 'stairs', 'boards', rise_m=y0, width_m=1.8, step_m=[.24, .34], at=[0, 0, D / 2 + ap + .34 * ns])
    X = [-W / 2 + W * i / nx for i in range(nx + 1)]; Z = [-D / 2 + D * j / nz for j in range(nz + 1)]; edge = [[x, y0, z] for x in X for z in Z if x in (X[0], X[-1]) or z in (Z[0], Z[-1])]; mid = [[x, y0, z] for x in X[1:-1] for z in Z[1:-1] if nz > 1 and nx > 2 and not K.g('structure', 'free')]
    base = K.g('structure', 'post_base', 'none'); hb = min(.43, K.g('ornament', 'brackets') or 0); beam = .3 if ps > .25 else .2; hp = S - beam
    K.add('posts', 'post', 'post', 'post', points=edge + mid, size_m=ps, sides=sides, height_m=hp, base=base, base_m=.22, trim=('trim', 'course') if base != 'none' else None, rests_on=['platform'], closed='none' if not mid else 'top')
    for a, b, c in ((X[0], X[-1], z) for z in (Z[0], Z[-1])): K.add('tie', 'beam', 'post', 'post', **{'from': [a - .3, y0 + hp + beam / 2, c], 'to': [b + .3, y0 + hp + beam / 2, c]}, size_m=[ps * .8, beam], rests_on=['posts'], node=None)
    for x in (X[0], X[-1]) if nz < 3 or K.g('structure', 'free') else X: K.add('cross', 'beam', 'post', 'post', **{'from': [x, y0 + hp + beam / 2 - .01, Z[0] - .28], 'to': [x, y0 + hp + beam / 2 - .01, Z[-1] + .28]}, size_m=[ps * .75, beam], rests_on=['posts'])
    fill_walls(K, X, Z, y0, hp, ps, u); y = y0 + S; e = K.g('roof', 'eave', 1.4)
    if hb:
        out = min(e * .55, 1.0)
        for s, (r, pts) in enumerate([(0, [(x, Z[-1]) for x in X]), (180, [(x, Z[0]) for x in X]), (90, [(X[-1], z) for z in Z]), (-90, [(X[0], z) for z in Z])]):
            for x, z in pts: K.add('bracket', 'bracket', 'post', 'board', type='tiers', at=[x, y + hb - .02, z], rot_deg=[0, r, 0], out_m=out, down_m=hb, width_m=.2, steps=2, rests_on=['tie' if r in (0, 180) else 'cross'])
        K.add('frieze', 'wall', 'band' if K.g('ornament', 'band') else 'timber', None if K.g('ornament', 'band') else 'board', path=rect(W + .1, D + .1), at=[0, y - .005, 0], height_m=hb, thick_m=.2, rests_on=['tie'], bottom=True, role='beam', **{}); y += hb
    rec = [-W / 2, -D / 2, W / 2, D / 2]; two = K.g('roof', 'double')
    if two:
        c = min(W, D) * .16 + .4; r1 = K.roof(rec=rec, y=y, kind='hip', cut_m=c, rests_on=['posts'], ridge_m=K.g('roof', 'ridge'), curve_deg=0, pitch_deg=max(22, K.pitch() - 8), caps='all'); y1 = y + math.tan(math.radians(max(22, K.pitch() - 8))) * c + .12; h = K.g('structure', 'clerestory', 1.1)
        K.add('upper', 'wall', 'upper', path=rect(W - 2 * c, D - 2 * c), at=[0, y - .02, 0], height_m=y1 - y + h, thick_m=.3, node='roof', rests_on=['tie', 'posts', 'aloft']); K.add('aloft', 'slab', 'boards', size_m=[W + .1, D + .1], at=[0, y - .02, 0], thick_m=.18, node='roof', bottom=True, rests_on=['tie', 'cross'], role='roof'); rec = [-W / 2 + c, -D / 2 + c, W / 2 - c, D / 2 - c]; y = y1 + h - .02
        fix_order(K, 'upper', 'aloft')
    K.roof(rec=rec, y=y, rests_on=['upper'] if two else ['tie', 'cross', 'posts'])
    if K.g('roof', 'tips'): tips(K, rec, y)
    rail = K.g('ornament', 'rail')
    if rail and y0 > .45: railing(K, W + 2 * ap, D + 2 * ap, y0, 2.0)
    K.cls = 'hall' if W * D > 90 or two else 'house'; K.support['roof'] = dict({'span': 'post_and_beam_frame' if min(W, D) <= 8 else 'queen_post_truss'}, **({'overhang': 'bracketed'} if hb else {}))


def before(K, a, names):
    """every piece of these names that was built after a goes before it, in the same order"""
    i = next(k for k, p in enumerate(K.pieces) if p['id'] == a); late = [p for p in K.pieces[i:] if p['id'].rstrip('0123456789') in names]; K.pieces[:] = K.pieces[:i] + late + [p for p in K.pieces[i:] if p not in late]


def fix_order(K, a, b):
    """b before a: a piece may only rest on what is there"""
    i, j = [next(k for k, p in enumerate(K.pieces) if p['id'] == x) for x in (a, b)]
    if j > i: K.pieces.insert(i, K.pieces.pop(j))


def tips(K, rec, y):
    """turned-up ends on the ridge"""
    x0, z0, x1, z1 = rec; h = math.tan(math.radians(K.pitch())) * (z1 - z0) / 2 + K.g('roof', 'thick', .2); g = K.g('roof', 'type') in ('gablet', 'hip'); q = (z1 - z0) / 2 * (K.g('roof', 'end_at', .5) if K.g('roof', 'type') == 'gablet' else 1.0) if g else -.2
    for s in (-1, 1): X = (x1 if s > 0 else x0) - s * q; K.add('tip', 'beam', 'trim', 'course', **{'from': [X - s * .3, y + h, 0], 'to': [X + s * .3, y + h + K.g('roof', 'tips'), 0]}, size_m=[.18, .34], taper=.6, node='roof', role='trim', rests_on=[K.last('roof')])


def railing(K, W, D, y, gap):
    """a rail on posts round a platform, open at the stair"""
    q = .12; run = [([gap / 2 + .1, D / 2 - q], [W / 2 - q, D / 2 - q]), ([W / 2 - q, D / 2 - q], [W / 2 - q, -D / 2 + q]), ([-W / 2 + q, -D / 2 + q], [-W / 2 + q, D / 2 - q]), ([-W / 2 + q, D / 2 - q], [-gap / 2 - .1, D / 2 - q])]; pts = []
    for a, b in run: L = math.dist(a, b); n = max(1, int(round(L / 1.9))); pts += [[a[0] + (b[0] - a[0]) * i / n, y, a[1] + (b[1] - a[1]) * i / n] for i in range(n + 1)]
    seen = []; [seen.append(p) for p in pts if p not in seen]; K.add('rail_posts', 'post', 'post', 'rail', points=seen, size_m=.2, height_m=.96, role='post', rests_on=['platform'])
    for a, b in run:
        for h in (.42, .84): K.add('rail', 'beam', 'post', 'rail', **{'from': [a[0], y + h, a[1]], 'to': [b[0], y + h, b[1]]}, size_m=[.09, .09], role='beam', rests_on=['rail_posts'], caps='none')


def fill_walls(K, X, Z, y0, h, ps, u):
    """what stands between the posts: plaster, boards or screens; the front opens"""
    how = K.g('openings', 'walls', 'screens')
    if how == 'open' or u.get('open'): return
    inset = K.g('structure', 'veranda', 0); X = X[inset:len(X) - inset] if inset and len(X) > 2 * inset + 1 else X; Z = Z[inset:len(Z) - inset] if inset and len(Z) > 2 * inset + 1 else Z
    if inset and len(X) >= 2: K.add('inner_posts', 'post', 'post', 'post', points=[[x, y0, z] for x in (X[0], X[-1]) for z in (Z[0], Z[-1])], size_m=ps, height_m=h, rests_on=['platform'])
    W, D = X[-1] - X[0], Z[-1] - Z[0]; cx = (X[0] + X[-1]) / 2; cz = (Z[0] + Z[-1]) / 2; t = .2; P = rect(W + t * .2, D + t * .2, cx, cz); ops = []; nx, nz = len(X) - 1, len(Z) - 1; mid = nx // 2; sc = {'front': (2,), 'all': (0, 1, 2, 3), 'sides': (1, 2, 3)}[K.g('openings', 'screens', 'front')]; dw = K.g('openings', 'way', 1.7)
    for s, m, L in ((0, nx, W), (1, nz, D), (2, nx, W), (3, nz, D)):
        a = side(P, s)[3]; bw = a / m
        for i in range(m):
            c = bw * (i + .5); way = i == mid and (s == 2 or s == 0 and y0 > 1.2 and K.g('structure', 'deck'))          # a high platform goes on behind the house: a door leads there
            if way: ops.append({'id': 'door', 'side': s, 'at_m': c - min(dw, bw - ps - .2) / 2, 'size_m': [min(dw, bw - ps - .2), min(2.4, h - .3)], 'sill_m': .0})
            elif s in sc: x0, x1 = max(t + .06, c - (bw - ps - .1) / 2), min(a - t - .06, c + (bw - ps - .1) / 2); ops.append({'id': 'screen', 'side': s, 'at_m': x0, 'size_m': [x1 - x0, h - .62], 'sill_m': .35})
    v = K.add('shell', 'wall', 'upper', path=P, at=[0, y0, 0], height_m=h - .01, thick_m=t, inside='inside', reveal=('timber', 'board') if K.g('structure', 'reveal') != 'post' else ('post', 'board'), top_material=('timber', 'board'), openings=ops, rests_on=['platform'], bottom=False)
    if any(o['id'] == 'screen' for o in ops): K.add('screens', 'leaf', 'screen', of=v, opening='screen', back_m=.1, edges=False)
    K.add('jambs', 'frame', 'post', 'rail', of=v, opening='door', width_m=.16, out_m=.05); K.support['shell'] = {'span': 'post_and_beam_frame'}


# ------------------------------------------------------------------ stacked roofs
@form('tiers', 'storeys that shrink upward, a skirt of roof round each; a keep on a stone base, a tiered tower, a pagoda')
def _tiers(K, w, n, u):
    W, D = w; S = K.storey(3.0); bh = K.g('structure', 'base_h', 0.0); k = K.g('structure', 'shrink', .82); t = K.g('structure', 'thick', .35); e = K.g('roof', 'eave', 1.2); p = K.g('roof', 'skirt_pitch', 30); y = .2; on = None
    if bh:
        q = K.g('structure', 'base_out', 1.6); core = K.add('mound', 'wall', 'foot', path=rect(W + .5, D + .5), height_m=bh, thick_m=1.2, foot_m=-.4, openings=[]); K.add('slope', 'profile', 'foot', over=core, section=[[q, -.35], [q * .56, bh * .3], [q * .24, bh * .62], [.06, bh * .9], [0.02, bh]], role='foot', rests_on=['ground'], columns=1)
        K.add('yard', 'slab', 'paving', inside=core, level_m=bh - .02, thick_m=.4, bottom=True); y = bh; on = K.last('yard'); stairs_up(K, W, D, bh, q)
    else: K.add('ground', 'slab', 'paving', size_m=[W + 1.2, D + 1.2], at=[0, y, 0], thick_m=.5, rim=('trim', 'course'), rests_on=['ground'], bottom=False, role='floor'); on = 'ground'
    Y, R, yy, w_, d_, yv = [y - .012 if not bh else y - .02], [], y, W, D, 0.0                                      # the floors, before they are built: each a little smaller
    for i in range(n):
        R.append((-w_ / 2 + t, -d_ / 2 + t, w_ / 2 - t, d_ / 2 - t)); c = min(w_ - w_ * k, d_ - d_ * k) / 2 + .02; yy += (S if i == 0 or not K.g('structure', 'low') else S * .8) + (yv if i else 0) + .02; yv = math.tan(math.radians(p)) * c + .14
        if i < n - 1: Y.append(yy); w_, d_ = w_ * k, d_ * k
    ops0 = K.openings(rect(W, D), 0, S, (0, 1, 2, 3), door=(2, None), t=t); kp, at, wins, _ = keeps(K, rect(W, D), t, ops0); kp += [(j, (r[0], v - .2, r[2], v + .2)) for j, r in enumerate(R[:-1]) if r[3] - r[1] + 2 * t > 4.7 for v in rows(r[3] - r[1] + 2 * t - .1)]; U = ways.Ways(K, Y, R, th=.24, keep=kp, door=at, wins=[(0, q[1]) for q in wins])
    for i in range(n):
        node = K.level(i, Y[i]); P = rect(W, D); last = i == n - 1; Wn, Dn = W * k, D * k; c = (min(W - Wn, D - Dn)) / 2 + .02; rise = 0 if last else math.tan(math.radians(p)) * c + .14; H = S if i == 0 or not K.g('structure', 'low') else S * .8
        ops = K.openings(P, 0 if not i else yv, H if not i else H, (0, 1, 2, 3), door=(2, None) if i == 0 else None, t=t); h = H + (yv if i else 0)
        v = K.add('storey', 'wall', 'wall' if i else 'upper' if K.g('structure', 'first') else 'wall', path=P, at=[0, y, 0], height_m=h, thick_m=t, inside='inside', reveal=('timber', 'board'), openings=ops, node=node, rests_on=[on], **({} if i else {'bottom': False})); K.dress(v, ops, node, P, y, t, door=i == 0)
        if K.g('structure', 'skirting'): K.add('boarding', 'profile', 'boards', over=v, section=[[-.05, .02 if not i else yv + .02], [.05, .02 if not i else yv + .02], [.05, (0 if not i else yv) + H * .4], [-.05, (0 if not i else yv) + H * .4 + .04]], gaps=True, node=node)
        if K.g('structure', 'drawn_frame'): K.timbers(P, y + (yv if i else 0), H, ops, v, node, 'plain')
        y += h
        if not last:
            K.add('skirt', 'roof', 'roof', type='hip', over=v, cut_m=c, pitch_deg=p, eave_m=e, thick_m=K.g('roof', 'thick', .2), curl_m=K.g('roof', 'curl'), edge=K.edge(), soffit='gable', node=K.level(i + 1, Y[i + 1]), ridge_m=K.g('roof', 'ridge'), ridge_material=K.g('roof', 'ridge_of', 'trim') if K.g('roof', 'ridge') else None, sag_m=0); [middle(K, W - .1, D - .1, 0, 0, y - h + .02, h - .22, 'ground' if on == 'ground' else on, node, size=.28 if n - i < 4 else .38) for _ in (1,) if D > 4.6]; K.add('floor', 'slab', 'boards', size_m=[W - .1, D - .1], at=[0, y + .02, 0], thick_m=.24, node=K.level(i + 1, Y[i + 1]), rests_on=[v], bottom=True, role='floor', holes=U.well(i + 1)); y += .02; low = on; on = K.last('floor'); yv = rise; U.build(i, low if low != 'ground' or 'ground' in K.ids else None, on)
            if K.g('roof', 'dormer') and (i + K.seed) % 2 == 0: gablet(K, W, D, y, c, e, p, v)
            struts = K.g('ornament', 'struts')
            if struts:
                for s in range(4):
                    L = side(P, s)[3]; m = max(2, int(L / 1.5))
                    for j in range(m): a, b = on_side(P, s, L * (j + .5) / m, y - 1.1, 0), on_side(P, s, L * (j + .5) / m, y - .18 - math.tan(math.radians(p)) * e * .6, e * .6); K.add('strut', 'beam', 'timber', 'post', **{'from': a, 'to': b}, size_m=[.14, .16], node='roof', role='trim', rests_on=[v])
            W, D = Wn, Dn
    r = K.roof(over=v, ridge='long', node='roof', soffit='gable'); K.K_top = y
    if K.g('roof', 'tips'): tips(K, [-W / 2, -D / 2, W / 2, D / 2], y)
    if K.g('small', 'finial'): h = math.tan(math.radians(K.pitch())) * min(W, D) / 2; K.finial(0, y + h, 0, K.g('small', 'finial'), .22, 'roof', 'roof')
    K.cls = 'tower' if min(w) < 6.5 else 'hall'; K.support.update({'skirt*': {'overhang': 'bracketed'}, 'roof': {'overhang': 'bracketed'}})


def stairs_up(K, W, D, h, q):
    """a stair to the top of the base, along its front"""
    n = int(round(h / .3)); K.add('ramp', 'stairs', 'trim', 'step', rise_m=h, width_m=2.0, step_m=[.3, .36], at=[0, 0, D / 2 + .25 + n * .36], side='foot', riser=('trim', 'course')); K.way('straight', None, 0, [0.0, 0.0, D / 2 + .25 + n * .36], 180.0, [0.0, h, D / 2 + .25], 180.0, 2.0, True, 'ramp', outside=True)


def gablet(K, W, D, y, c, e, p, v):
    """a small gable on the front of a skirt roof"""
    node = next(p['node'] for p in K.pieces if p['id'] == K.last('skirt'))
    w = min(W * .42, 3.4); yy = y - .02 + math.tan(math.radians(p)) * (-e * .3) + .22; K.add('dormer', 'roof', 'roof', type='gable', rect=[-w / 2, D / 2 - c - .3, w / 2, D / 2 + e * .3], at=[0, yy, 0], ridge='z', ends=['buried', 'gable'], pitch_deg=38, eave_m=.3, verge_m=.3, thick_m=.16, gable='gable', edge=K.edge(), node=node, rests_on=['skirt', v], curl_m=.12, soffit='gable'); K.add('dormer', 'roof', 'roof', type='gable', rect=[-w / 2, -D / 2 - e * .3, w / 2, -D / 2 + c + .3], at=[0, yy, 0], ridge='z', ends=['gable', 'buried'], pitch_deg=38, eave_m=.3, verge_m=.3, thick_m=.16, gable='gable', edge=K.edge(), node=node, rests_on=['skirt', v], curl_m=.12, soffit='gable')


# ------------------------------------------------------------------ domes
@form('domed', 'a square or eight-sided hall under a dome on a drum, with portals, side domes or corner kiosks')
def _domed(K, w, n, u):
    W, D = w; S = K.storey(4.2); t = K.g('structure', 'thick', 1.0); pl = K.g('structure', 'plinth', .6); oct_ = K.g('structure', 'cut', 0.0) * W; H = max(K.g('structure', 'height', 5.2) * (1 if n == 1 else 1.0 + .55 * (n - 1)), min(W, D) * K.g('roof', 'r', .36) + 2.5); ap = K.g('structure', 'apron', 1.6)
    if pl: K.add('base', 'wall', 'foot', path=rect(W + 2 * ap, D + 2 * ap), height_m=pl - .06, thick_m=(min(W, D) + 2 * ap) / 2 - .1, foot_m=-.3, role='foot'); K.add('platform', 'slab', 'paving', size_m=[W + 2 * ap + .16, D + 2 * ap + .16], at=[0, pl, 0], thick_m=.16, rim=('trim', 'ledge'), rests_on=['base', 'ground'], bottom=False, role='floor'); K.add('stairs', 'stairs', 'trim', 'step', rise_m=pl, width_m=3.0, step_m=[.24, .34], at=[0, 0, D / 2 + ap + .11 + max(1, int(round(pl / .24))) * .34], side=('trim', 'course'), riser=('trim', 'course'))
    c = oct_; P = rect(W, D) if not c else [[-W / 2 + c, -D / 2], [W / 2 - c, -D / 2], [W / 2, -D / 2 + c], [W / 2, D / 2 - c], [W / 2 - c, D / 2], [-W / 2 + c, D / 2], [-W / 2, D / 2 - c], [-W / 2, -D / 2 + c]]
    A = dict({'head': 'pointed'}, **K.g('openings', 'arcade', {})); main = (0, 1, 2, 3) if not c else (0, 2, 4, 6); front = 2 if not c else 4; wv = K.window(); ops = []; por = K.g('ornament', 'iwan'); dz = K.door_size(); dw, dh = min(2.4, W * .25), min(3.4, H * .62)
    for s in range(len(P)):
        L = side(P, s)[3]
        if s in main:
            if s == front: ops.append({'id': 'door', 'side': s, 'at_m': L / 2 - dw / 2, 'size_m': [dw, dh], 'sill_m': .02, 'head': dz['head'] if dz['head'] != 'flat' else A['head'], 'arc': 8})
            xs = ([L * .17, L * .83] if L > 6 else [L / 2]) if por else [t + .4 + (L - 2 * t - .8) * (i + .5) / 5 for i in range(5)] if L > 9 else [L * .2, L * .5, L * .8]; xs = [x for x in xs if abs(x - L / 2) > (dw / 2 + .6 if s == front else -1)]
            for lv in range(2 if H > 6 or n > 1 else 1):
                for x in xs: hh = min(wv['size'][1], H / 2 - 1.2); ops.append({'id': 'win', 'side': s, 'at_m': x - wv['size'][0] / 2 + .001 * lv, 'size_m': [wv['size'][0], hh], 'sill_m': 1.0 + lv * (H * .5), 'head': wv['head'], 'arc': 4})
        elif L > 1.6:
            for lv in range(2 if H > 6 else 1): hh = min(wv['size'][1] * 1.2, H / 2 - 1.2); ops.append({'id': 'win', 'side': s, 'at_m': L / 2 - wv['size'][0] / 2 + .001 * lv, 'size_m': [wv['size'][0], hh], 'sill_m': 1.0 + lv * H * .5, 'head': wv['head'], 'arc': 4})
    v = K.add('shell', 'wall', 'wall', path=P, at=[0, pl, 0], height_m=H, thick_m=t, inside='inside', reveal=None, openings=ops, rests_on=['platform'] if pl else None, foot_m=0 if pl else -.4, bottom=False if pl else None)
    if not pl: K.add('floor', 'slab', 'paving', inside=v, level_m=.0 + .02)
    K.dress(v, ops, None, P, pl, t); K.footing(v) if not pl else None; y = pl + H; open_ = K.g('roof', 'r', .36)
    r = min(W, D) * open_; under = []; s2 = 2 * r + .5; ps = max(.8, r * .3)                                       # four piers, and spherical corners that turn the square into the dome's ring
    pend = s2 / 2; K.add('piers', 'post', 'wall', points=[[sx * (s2 / 2 + ps * .3), pl + .02, sz * (s2 / 2 + ps * .3)] for sx in (-1, 1) for sz in (-1, 1)], size_m=ps, height_m=H - .33 - .02, rests_on=['platform' if pl else 'floor'], role='post')
    dk, vt = max(.35, W * .03), max(.2, s2 * .035); K.add('pendentives', 'vault', 'wall', type='pendentive', size_m=[s2, s2], rise_m=pend, thick_m=vt, at=[0, y + .22 - dk - vt - pend, 0], node='roof', rests_on=['piers']); under = ['pendentives', 'piers']; K.support['pendentives'] = {'span': 'brick_or_stone_dome'}; hole = [ngon(16, r - .35)]; K.add('deck', 'slab', 'roof' if K.g('roof', 'flat_of') else 'paving', path=[[p[0] * (1 - .3 / W), p[1] * (1 - .3 / D)] for p in P], at=[0, y + .02, 0], thick_m=dk, holes=hole, node='roof', rests_on=[v] + under, bottom=True, role='floor')
    ch = K.g('ornament', 'eave_slab')
    if ch: K.add('eave', 'profile', 'trim', 'cap', over=v, section=[[-.02, H - .75], [ch, H - .95], [ch, H - .85], [-.02, H - .6]], node=None)
    if K.g('ornament', 'band'): K.add('band', 'profile', 'band', over=v, section=[[-.0, H - 1.5 + .1], [.04, H - 1.35], [.04, H - 1.0], [0, H - .97]] if ch else [[0, H - .9], [.05, H - .85], [.05, H - .35], [0, H - .3]])
    K.crest(v, .35, .32) if K.g('ornament', 'crest') else K.cornice(v, H - .012, .18, .5) if not ch else K.crest(v, .4, .3)
    r = min(W, D) * open_
    if K.g('roof', 'half'):                                    # lower domes round the great one
        r2 = r * .62; q = r * .72
        for x, z in ((0, r + .3), (0, -r - .3), (r + .3, 0), (-r - .3, 0)): K.dome(x, z, y - .05, r2, on='deck', sides=12, drum=.55, h=r2 * .6, tip=False)
        up = K.g('roof', 'lift', 1.7); K.add('square', 'wall', 'wall', path=rect(2 * r + .9, 2 * r + .9), at=[0, y, 0], height_m=up, thick_m=.9, node='roof', rests_on=['deck'], bottom=False, openings=[]); K.add('square_top', 'slab', 'wall', size_m=[2 * r + 1.1, 2 * r + 1.1], at=[0, y + up + .14, 0], thick_m=.4, holes=[ngon(16, r - .35)], node='roof', rests_on=['square'], bottom=True, role='floor'); y1 = y + up + .13
        for sx in (-1, 1):
            for sz in (-1, 1): K.dome(sx * (W / 2 - 1.05), sz * (D / 2 - 1.05), y, .75, on='deck', sides=8, drum=.7, tip=False) if K.g('small', 'weights', True) else None
    else: y1 = y
    top = K.dome(0, 0, y1, r, on='square_top' if K.g('roof', 'half') else 'deck', sides=16, windows=K.g('roof', 'drum_windows', 0))
    if por:
        for s in main if K.wealth >= 3 else (front,):
            L = side(P, s)[3]; pw = min(L * .62, por.get('w', 5.4)); ph = H + por.get('up', 1.1); th = por.get('deep', .9); a, d, o, _ = side(P, s); sp = pw - 2 * por.get('side', .95); cl = min(ph - .9, sp * 1.75); at = on_side(P, s, L / 2, pl if pl else -.0, th - .03); ang = {0: 180, 1: 90, 2: 0, 3: -90}[main.index(s)]; ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang)); base = [at[0] - ca * pw / 2, at[1], at[2] + sa * pw / 2]
            i = K.add('iwan', 'arch', 'wall', spans=1, span_m=sp, height_m=ph, clear_m=cl, head=A['head'], arc=8, rise_m=sp * A['rise'] if A.get('rise') else None, pier_m=por.get('side', .95), thick_m=th, at=base, rot_deg=[0, ang, 0], reveal='wall', rests_on=['platform'] if pl else ['ground']); K.add('iwan_ring', 'frame', 'trim', 'ledge', of=i, width_m=.22, out_m=.06, in_m=.1)
            if K.g('ornament', 'band'):
                f = lambda x, y_, o_: [base[0] + ca * x + sa * o_, base[1] + y_, base[2] - sa * x + ca * o_]; g_ = .34
                for x in (g_, pw - g_): K.add('panel', 'beam', 'band', **{'from': f(x, .3, -.05), 'to': f(x, ph - .45, -.05)}, size_m=[.3, .18], up=[sa, 0, ca], role='trim', rests_on=[i], caps='none')
                K.add('panel', 'beam', 'band', **{'from': f(g_ - .15, ph - .3, -.05), 'to': f(pw - g_ + .15, ph - .3, -.05)}, size_m=[.3, .18], up=[sa, 0, ca], role='trim', rests_on=[i], caps='none')
    ks = K.g('small', 'kiosks')
    if ks:
        for sx in (-1, 1):
            for sz in (-1, 1): q = ks if isinstance(ks, (int, float)) else 1.0; K.kiosk(sx * (W / 2 - q * 1.3 - c * .35), sz * (D / 2 - q * 1.3 - c * .35), y, q, 1.5 * max(.8, q), on='deck')
    if K.g('small', 'corner_piers'):
        for sx in (-1, 1):
            for sz in (-1, 1): x, z = sx * (W / 2 + ap - 1.0), sz * (D / 2 + ap - 1.0); a = K.add('shaft', 'wall', 'wall', round_m=.8, sides=8, height_m=H + 2.2, thick_m=.3, top_thick_m=.2, at=[x, pl, z], rests_on=['platform']); K.cornice(a, H + 2.2, .3, .5); K.kiosk(x, z, pl + H + 2.2, .85, 1.3, on=a, node='roof')
    K.cls = 'hall'; K.support['deck'] = {'span': 'brick_or_stone_dome'}; K.no_way.update({i: 'the roof round a dome: nobody goes there but to mend it' for i in ('deck', 'square_top')})


@form('kiosk', 'an open pavilion: posts, arches, a wide eave and a dome or a tent roof')
def _kiosk(K, w, n, u):
    W = min(w); y = K.g('structure', 'platform', .6); A = K.arcade(W)[0]; eight = K.g('structure', 'eight'); P = ngon(8, W / 2 / math.cos(math.pi / 8), 22.5) if eight else rect(W, W); s0 = max(.5, K.g('structure', 'post_m', .3)); N = len(P); L = side(P, 0)[3]; h = A['h']; sp = h * .68; F = P if not eight else ngon(8, (W / 2 + 1.0) / math.cos(math.pi / 8), 22.5)
    if eight: K.add('platform', 'slab', 'paving', path=F, at=[0, y, 0], thick_m=y + .3, rim=('trim', 'course') if y + .3 < 1.1 else 'foot', bottom=False, rests_on=['ground'], role='foot')
    else: K.add('platform', 'slab', 'paving', size_m=[W + 1.8, W + 1.8], at=[0, y, 0], thick_m=y + .3, rim=('trim', 'course'), bottom=False, rests_on=['ground'], role='foot')
    K.add('stairs', 'stairs', 'trim', 'step', rise_m=y, width_m=2.0, step_m=[.2, .33], at=[0, 0, W / 2 + (1.0 if eight else .9) + max(1, int(round(y / .2))) * .33 + .03], side=('trim', 'course'), riser=('trim', 'course')); q = .2
    n2 = 1 if L < 3.6 else 2 if eight else 3 if L > 6 else 1; pts = []
    if A['head'] == 'horseshoe': n2 = 1 if L < 3.4 else 2 if eight else 3 if L < 7.6 else 5; tall = G.rise_of('horseshoe', (L - 1.32 - (n2 - 1) * .4) / n2) + .03; h = max(h, 1.6 + tall); sp = h - tall          # as high as it is wide, and more: narrow bays, on posts long enough to walk under
    for i in range(N): b = P[i]; r = math.hypot(*b); pts.append([b[0] * (r - q * 1.41 * (1 if not eight else .77)) / r, y, b[1] * (r - q * 1.41 * (1 if not eight else .77)) / r])
    if n2 > 1:
        for i in range(N): pts += [on_side(P, i, L * j / n2, y, -q) for j in range(1, n2)]
    K.add('posts', 'post', A.get('of', 'trim'), 'course' if A.get('of', 'trim') == 'trim' else 'post', points=pts, size_m=s0, sides=8, height_m=sp, base='bell', base_m=.25, capital='flower', capital_m=.28, rests_on=['platform']); top = K.g('structure', 'spandrel', .45); hh = h - sp; ops = []
    c0 = .5 if A['head'] != 'horseshoe' else .66
    for i in range(N):
        a = (L - 2 * c0 - (n2 - 1) * .4) / n2
        for j in range(n2): ops.append({'id': 'arch', 'side': i, 'at_m': c0 + j * (a + .4), 'size_m': [a, hh], 'head': A['head'], 'rise_m': min(hh - .02, a * (A.get('rise') or .5)), 'foils': A.get('foils', 7), 'arc': 6, 'socket': 'arch'})
    v = K.add('arcade', 'wall', 'wall', path=P, at=[0, y + sp, 0], height_m=hh + top, thick_m=.4, bottom=True, openings=ops, rests_on=['posts'], reveal='wall'); yy = y + sp + hh + top
    if K.g('ornament', 'band'): K.add('band', 'profile', 'band', over=v, section=[[.0, hh + top - .4], [.04, hh + top - .37], [.04, hh + top - .1], [0, hh + top - .07]])
    if K.g('roof', 'tent'): K.add('roof', 'roof', 'roof', type='cone', over=v, pitch_deg=K.pitch(), eave_m=K.g('roof', 'eave', .7), thick_m=.14, curve_deg=K.g('roof', 'curve'), curl_m=None, edge=K.edge(), node='roof', under='full', **({} if eight else {'type': 'hip'})) if eight else K.roof(over=v, kind='hip'); K.finial(0, yy + math.tan(math.radians(K.pitch())) * W / 2, 0, .8, .14, 'roof', 'roof')
    else:
        r = (W / 2) * K.g('roof', 'r_open', .8); e = K.g('roof', 'eave', .6); K.add('eave', 'slab', 'trim', 'cap', path=[[p[0] * (1 + 2 * e / W), p[1] * (1 + 2 * e / W)] for p in P], at=[0, yy + .3, 0], thick_m=.32, holes=[ngon(16, r - .3)], bottom=True, rim=('trim', 'edge'), node='roof', rests_on=[v], role='floor'); K.support['eave'] = {'overhang': 'stone_bracket'}; K.no_way['eave'] = 'the roof round a dome: nobody goes there but to mend it'; K.dome(0, 0, yy + .28, r, on='eave', sides=16, drum=.45, tip=True)
        if not eight and K.g('small', 'kiosks'):
            for sx in (-1, 1):
                for sz in (-1, 1): K.dome(sx * (W / 2 - .3), sz * (W / 2 - .3), yy + .28, .42, on='eave', sides=8, drum=.35, tip=False)
    K.cls = 'house'


# ------------------------------------------------------------------ columns and beams of stone
@form('temple', 'a stepped base, a ring of columns, stone beams, a low gable or a flat roof; a room inside')
def _temple(K, w, n, u):
    W, D = w; steps = K.g('structure', 'steps', 3); r = K.g('structure', 'rise', .28); y = steps * r; h = K.g('structure', 'column_h', 5.0); d = K.g('structure', 'column_m', .8); gap = K.g('structure', 'bay', 2.3); full = K.g('structure', 'ring', True); nx = max(3, int(round((W - d) / gap))); nx += (nx + 1) % 2; nz = max(3, int(round((D - d) / gap)))
    for i in range(steps):
        o = .32 * (steps - 1 - i) + .3; K.add('step', 'slab', 'trim' if i < steps - 1 else 'paving', 'course' if i < steps - 1 else None, size_m=[W + 2 * o, D + 2 * o], at=[0, r * (i + 1), 0], thick_m=r + (.3 if i == 0 else .1), rim=('trim', 'course'), bottom=False, rests_on=['ground'] if i == 0 else ['ground', K.last('step')], role='foot' if i < steps - 1 else 'floor')
    top = K.last('step'); X = [-(W - d) / 2 + (W - d) * i / nx for i in range(nx + 1)]; Z = [-(D - d) / 2 + (D - d) * i / nz for i in range(nz + 1)]; ch = h * .1 + .12
    pts = [[x, y, z] for x in X for z in Z if (x in (X[0], X[-1]) or z in (Z[0], Z[-1])) and full or z >= Z[-1] - .01 or (K.g('structure', 'deep') and z >= Z[-2] - .01 and x in (X[0], X[-1]))]
    if not full: pts = [p for p in pts if p[2] > 0]
    K.add('columns', 'post', 'trim', 'course', points=pts, size_m=d, sides=8, height_m=h, top=.82, swell=.02, base=K.g('structure', 'base', 'none'), base_m=.25, capital=K.g('structure', 'capital', 'cushion'), capital_m=ch, rests_on=[top]); eh = max(.7, h * .15)
    zz = Z[-1] - Z[0] + d * .9; v = K.add('beam', 'wall', 'wall', path=rect(X[-1] - X[0] + d * .9, zz), at=[0, y + h, 0], height_m=eh, thick_m=d * .82, bottom=True, rests_on=['columns'] + ([] if full else ['cella']), role='beam', openings=[]); K.cornice(v, eh - .03, .28, .3); K.support['beam'] = {'material': 'oak'} if 'plaster' in K.stuff_of('wall') else {}; K.support = {a: b for a, b in K.support.items() if b}
    ci = gap * .95 if full else .35; cz = ci if full else .35; CW, CD = W - 2 * ci - d if full else W - d * .1, D - 2 * cz - (d if full else gap * (2 if K.g('structure', 'deep') else 1) + d * .4); zc = 0 if full else -(D - CD) / 2 + cz + d * .05; P = rect(CW, CD, 0, zc); dw = min(1.5, CW * .4); dh = min(h - .8, 3.9); ops = [{'id': 'door', 'side': 2, 'at_m': CW / 2 - dw / 2, 'size_m': [dw, dh], 'sill_m': .0, 'taper': K.g('openings', 'taper', .92)}]
    c = K.add('cella', 'wall', 'wall', path=P, at=[0, y, 0], height_m=h + (.0 if full else -.01), thick_m=.6, inside='inside', openings=ops, rests_on=[top], bottom=False); K.dress(c, ops, None, P, y, .6)
    if not full: fix_order(K, 'beam', 'cella')
    K.add('ceiling', 'slab', 'boards', path=rect(X[-1] - X[0] + .1, zz - d * .8), at=[0, y + h + .312, 0], thick_m=.3, bottom=True, node='roof', rests_on=[v, 'cella'], role='roof')
    if K.g('roof', 'type') == 'flat': K.add('roof', 'roof', 'roof', type='flat', over=v, eave_m=.35, thick_m=.3, node='roof', edge=('trim', 'edge'))
    else:
        K.support['roof'] = {'span': 'queen_post_truss' if W <= 12 else 'composite_truss'}; K.roof(over=v, ridge='z', gable='wall', eave_m=.3, verge_m=.28); pk = math.tan(math.radians(K.pitch())) * W / 2
        for s in (-1, 1): K.add('leaf_tip', 'post', 'trim', 'course', at=[0, y + h + eh + pk + .1, s * (zz / 2 + .1)], size_m=.3, height_m=.7, top=.3, sides=6, node='roof', rests_on=['roof'], role='trim') if K.g('small', 'tips') else None
    if K.g('small', 'pylon'): pylon(K, W, D, y, h)
    K.cls = 'hall'


def pylon(K, W, D, y, h):
    """two battered towers before the hall, a gate between them"""
    H = h * 1.7 + y; a = W * .42; t = 2.0; z = D / 2 + 2.6
    for s in (-1, 1): p = rect(a, t * 1.5, s * (a / 2 + 1.25), z); v = K.add('pylon', 'wall', 'wall', path=p, height_m=H, thick_m=.75, top_thick_m=.35, foot_m=-.4, openings=[]); K.add('pylon_top', 'slab', 'paving', inside=v, level_m=H - .03, thick_m=.3, bottom=True); K.no_way[K.last('pylon_top')] = 'the top of a gate that is all wall: no rooms, no way up'; K.add('pylon_roll', 'profile', 'trim', 'cap', over=v, section=[[-.42, H - .6], [-.32, H - .6], [-.05, H + .1], [-.05, H + .25], [-.6, H + .25]])
    K.add('gate_beam', 'beam', 'trim', 'course', **{'from': [-1.7, H * .55, z], 'to': [1.7, H * .55, z]}, size_m=[1.4, .9], rests_on=['pylon', 'pylon2'])


# ------------------------------------------------------------------ round houses, tents, huts
@form('round', 'a round wall and a cone or dome of a roof: hut, broch house, tent, burrow')
def _round(K, w, n, u):
    r = min(w) / 2; H = K.g('structure', 'height', 1.9); t = K.g('structure', 'thick', .35); p = K.pitch(); e = K.g('roof', 'eave', .6); kind = K.g('roof', 'type', 'cone'); sides = K.g('structure', 'sides', 14); lv = .06; dz = K.door_size(); dh = max(2.15, min(dz['size'][1], 2.3)); up = K.g('structure', 'wall', 'mass'); hd = max(H, dh + .3) if K.g('openings', 'door_wall', True) else H
    ops = [{'id': 'door', 'at_deg': 90, 'size_m': [1.3, dh], 'sill_m': lv, 'head': dz['head'], 'arc': 4}] + [{'id': 'win', 'at_deg': d, 'size_m': K.window()['size'], 'sill_m': 1.0, 'head': K.window()['head'], 'arc': 4} for d in ((0, 180) if K.g('openings', 'fill', 0) else ())]; bat = K.g('structure', 'batter', 0)
    v = K.add('shell', 'wall', 'wall', round_m=r, sides=sides, height_m=hd, thick_m=t, top_thick_m=t - bat if bat else None, foot_m=-.3, inside='inside', openings=ops, reveal=('timber', 'board') if K.g('structure', 'reveal') == 'timber' else None); K.add('floor', 'slab', 'floor', inside=v, level_m=lv); K.dress(v, ops, None, None, 0, t, False); K.footing(v)
    if K.g('small', 'hearth') == 'open' and r > 2.2: K.hearth(None, [0.0, lv, 0.0], 1.4)
    if kind in ('cone',): K.add('roof', 'roof', 'roof', type='cone', over=v, pitch_deg=p, eave_m=e, thick_m=K.g('roof', 'thick', .3), rolls=K.g('roof', 'rolls'), curve_deg=K.g('roof', 'curve'), edge=K.edge(), node='roof', under='full', skirt_m=K.g('roof', 'skirt'), skirt_deg=K.g('roof', 'skirt_deg')); pk = hd + r * math.tan(math.radians(p))
    else: hh = K.g('roof', 'height', .8) * r; K.add('roof', 'roof', 'roof', type=kind, over=v, height_m=hh, eave_m=e, thick_m=K.g('roof', 'thick', .2), bands=5, rib_m=K.g('roof', 'rib'), node='roof', under='full', edge=K.edge()); pk = hd + hh
    post = K.g('structure', 'inner')
    if post: q = r * .52; k = 6; hh = hd + (r - q) * math.tan(math.radians(p + min(0, K.g('roof', 'curve', 0)))) - .28 if kind == 'cone' else hd; pts = ngon(k, q, 0); K.add('ring_posts', 'post', 'timber', 'post', points=[[a[0], lv, a[1]] for a in pts], size_m=.2, height_m=hh - lv, rests_on=['floor'], crook_m=K.g('structure', 'crook'))
    if post: [K.add('ring_beam', 'beam', 'timber', 'post', **{'from': [a[0], hh - .02, a[1]], 'to': [b[0], hh - .02, b[1]]}, size_m=[.18, .18], node='roof', rests_on=['ring_posts']) for a, b in zip(pts, pts[1:] + pts[:1])]
    if K.g('small', 'poles'): poles(K, r, hd, pk, p)
    if K.g('small', 'spikes'): spikes(K, r)
    if K.g('small', 'finial'): K.finial(0, pk, 0, K.g('small', 'finial'), .2, 'roof', 'roof')
    if K.g('small', 'crown_ring'): K.add('crown', 'wall', 'timber', 'post', round_m=.6, sides=8, height_m=.3, thick_m=.2, at=[0, pk - .42, 0], node='roof', rests_on=['roof'], role='trim', bottom=True)
    if K.g('small', 'porch'):
        z = r + 1.1; K.add('porch_posts', 'post', 'timber', 'post', points=[[-.95, 0, z], [.95, 0, z]], size_m=.2, height_m=2.35, rests_on=['ground'], crook_m=K.g('structure', 'crook')); K.add('porch_beam', 'beam', 'timber', 'post', **{'from': [-1.15, 2.45, z], 'to': [1.15, 2.45, z]}, size_m=[.2, .2], rests_on=['porch_posts']); K.add('porch_roof', 'roof', 'roof', type='gable', rect=[-1.05, r * .55, 1.05, z + .05], at=[0, 2.55, 0], ridge='z', ends=['buried', 'open'], pitch_deg=45, eave_m=.3, verge_m=.25, thick_m=min(.22, K.g('roof', 'thick', .3)), node='roof', rests_on=['porch_beam', v], under='full', edge=K.edge())
    K.cls = 'hut' if r < 4 else 'house'


def poles(K, r, H, pk, p):
    """the tips of the roof poles, crossed over the smoke hole"""
    n = K.g('small', 'poles')
    for i in range(n):
        a = 2 * math.pi * (i + .3) / n; q = .55 + .12 * K.R.uniform(-1, 1); L = K.R.uniform(.9, 1.5); u = (math.cos(a), math.sin(a)); s = math.tan(math.radians(p)); f = K.g('roof', 'thick', .1) + .02; K.add('pole', 'beam', 'timber', 'post', **{'from': [u[0] * q * 1.4, pk - q * 1.4 * s + f, u[1] * q * 1.4], 'to': [-u[0] * L * .5, pk + L * .5 * s + f, -u[1] * L * .5]}, sides=5, size_m=[.13, .13], taper=.6, node='roof', role='trim', rests_on=['roof'])


def spikes(K, r):
    """a ring of bent tusks round the hut, leaving the way in free"""
    n = K.g('small', 'spikes')
    for i in range(n):
        a = math.radians(90 + 42 + (360 - 84.0) * i / (n - 1)); u = (math.cos(a), math.sin(a)); h = K.R.uniform(1.5, 2.3); q = r + .75
        K.add('tusk', 'beam', 'metal', **{'from': [u[0] * q, -.25, u[1] * q], 'to': [u[0] * (q + .55), h, u[1] * (q + .55)]}, sides=6, size_m=[.26, .26], taper=.16, rings=3, bow_m=-.22, role='trim', rests_on=['ground'], up=[u[0], .3, u[1]])
    for s in (-1, 1): K.add('gate_tusk', 'beam', 'metal', **{'from': [s * 1.15, -.2, r + .5], 'to': [s * .1, 3.2, r + .62]}, sides=6, size_m=[.32, .32], taper=.25, rings=4, bow_m=.45, role='trim', rests_on=['ground'], up=[s, .4, 0])


# ------------------------------------------------------------------ slender towers
@form('shaft', 'a tall slender tower with a wider head and a hat or a lantern')
def _shaft(K, w, n, u):
    r = min(w) / 2; S = K.storey(3.0); H = .3 + n * S; sq = K.g('structure', 'sides', 12); head = K.g('structure', 'head', 1.35); wv = K.window(); f = K.door_size(); t = min(.8, r * .34); tp = K.g('structure', 'taper', .82); tp = 1.0 if K.req.get('walk') else tp if r > 2.8 else max(tp, .88); t = min(.7, r * .28); q = {12: 4, 16: 5, 10: 3}.get(sq, 3); f_ = sq // q; spots = [360.0 / sq * f_ * k for k in ((0, 2, 1, 3) if q == 4 else (0, 2, 4, 1, 3) if q == 5 else (0, 1, 2))]
    if K.req.get('walk'): lv_ = max(1, int(round((K.req['walk']['at_m'] - .25) / S))); S = (K.req['walk']['at_m'] - .25) / lv_; n = max(n, lv_ + 1); H = .3 + n * S          # one floor level with the walk on the walls beside it
    ops = [{'id': 'door', 'at_deg': 90, 'size_m': K.settings.door([1.3, 2.35]), 'sill_m': .25, 'head': f['head'], 'arc': 4}] + [{'id': 'win', 'at_deg': round((90 + spots[i % len(spots)]) % 360, 2), 'size_m': [min(.8, wv['size'][0]), min(1.4, wv['size'][1])], 'sill_m': .3 + S * i + 1.0, 'head': wv['head'], 'arc': 4} for i in range(1, min(n, len(spots)))]
    walk = K.req.get('walk')
    if walk: K.see.add('way'); ops = ops[:1] + [{'id': 'way', 'at_deg': d, 'size_m': [1.0, 2.1], 'sill_m': walk['at_m'], 'head': f['head'], 'arc': 4} for d in walk.get('doors') or ()] + [{'id': 'slit', 'at_deg': d, 'sill_m': H * q, 'size_m': [.26, 1.2], 'splay_m': .2} for d, q in ((250, .3), (290, .7))]
    r1 = r * tp; v = K.add('shaft', 'wall', 'wall', round_m=r, sides=sq, height_m=H, thick_m=t + (r - r1), top_thick_m=t, foot_m=-.5, inside='inside', openings=ops); K.add('floor', 'slab', 'paving', inside=v, level_m=.25); K.footing(v, .6); K.add('ring', 'frame', 'trim', 'ledge', of=v, opening='door', width_m=.22, out_m=.07); K.add('panes', 'leaf', 'pane', of=v, opening='win', back_m=.2, edges=False) if any(o['id'] == 'win' for o in ops) else None
    if K.g('ornament', 'string'): [K.add('string', 'profile', 'trim', 'cap', over=v, section=[[-(r - r1) * y / H - .06, y - .15], [-(r - r1) * y / H + .08, y], [-(r - r1) * y / H + .08, y + .16], [-(r - r1) * y / H - .06, y + .24]]) for y in (H * .34, H * .67)]
    wide = head > 1.05; Y = [.238] + [.25 + S * i for i in range(1, n)] + ([H + .14] if wide else []); U = ways.Ways(K, Y, ways.Round(0, 0, (r1 - t) * math.cos(math.pi / sq), 90, spins=[(172, 0 if (r1 - t) * math.cos(math.pi / sq) > 1.75 else 15.5)] if walk else ()), th=.2, look='stone' if K.stuff_of('wall') not in ('plank', 'boards') else 'boards'); low = 'floor'
    for i in range(1, n): K.add('storey', 'slab', 'boards', round_m=r - (r - r1) * (S * i / H) - t * .8 - (r - r1) * (1 - S * i / H) + .04, sides=sq, at=[0, .25 + S * i, 0], thick_m=.2, node=K.level(i, Y[i]), bottom=True, rests_on=[v], holes=U.well(i)); U.build(i - 1, low, K.last('storey')); low = K.last('storey')
    y = H; up = K.level(n, H) if wide else 'upper'
    if head > 1.05:
        r2 = min(r1 * head, r1 + .95); K.add('flare', 'profile', 'trim', 'step', round_m=r1, sides=sq, closed=True, section=[[-.25, H - .9], [.0, H - .9], [r2 - r1 + .02, H - .1], [r2 - r1 + .02, H + .12], [-.4, H + .12], [-.25, H - .9]], role='wall', rests_on=[v]); K.support['flare'] = {'overhang': 'corbel'}; h = K.g('structure', 'head_h', 2.7); o2 = [{'id': 'win', 'at_deg': 360.0 * i / 6 + 30, 'size_m': [min(1.0, wv['size'][0] * 1.1), min(h - .9, 1.6)], 'sill_m': .7, 'head': wv['head'], 'arc': 4} for i in range(6)]
        K.add('head_floor', 'slab', 'boards', round_m=r2 - .1, sides=sq, at=[0, H + .14, 0], thick_m=.2, node=up, bottom=True, rests_on=[v], role='floor', holes=U.well(n)); U.build(n - 1, low, 'head_floor')
        hd = K.add('head', 'wall', 'upper', round_m=r2, sides=sq, at=[0, H + .1, 0], height_m=h, thick_m=.3, inside='inside', openings=o2, node=up, rests_on=['flare', v], bottom=False); K.add('head_panes', 'leaf', 'pane', of=hd, back_m=.12, edges=False, node=up); y = H + .1 + h; last, rr = hd, r2
    else: last, rr = v, r1; q = r - r1; K.add('cornice', 'profile', 'trim', 'cap', over=v, section=[[-q - .05, H - .4], [.1 - q, H - .24], [.2 - q, H - .18], [.2 - q, H], [-q - .05, H]])          # the wall has leaned in by q up there
    if K.g('ornament', 'crest'): crown_of(K, last, y - (H + .1 if last != v else 0)) if last == v else None
    hat = K.g('small', 'hat', 60); lant = K.g('small', 'lantern')
    if lant: K.add('gallery', 'slab', 'trim', 'ledge', round_m=rr + .55, sides=sq, at=[0, y + .12, 0], thick_m=.42, bottom=True, rests_on=[last], node='roof', role='floor'); K.no_way['gallery'] = 'the narrow ledge round a lantern: a hatch in it is not drawn'; a = K.add('lantern', 'wall', 'pane', round_m=rr * .62, sides=8, at=[0, y + .1, 0], height_m=1.7, thick_m=.14, node='roof', rests_on=['gallery'], role='panel', bottom=True); K.add('hat', 'roof', 'dome', type='dome', at=[0, y + 1.78, 0], radius_m=rr * .7, sides=10, height_m=rr * .55, eave_m=.1, thick_m=.1, node='roof', rests_on=[a], under='full'); K.finial(0, y + 1.75 + rr * .55, 0, .8, .09, 'roof', 'hat')
    else: K.add('hat', 'roof', 'hat', type='cone', over=last, pitch_deg=hat, eave_m=K.g('roof', 'eave', .4), thick_m=.12, skirt_m=.6, skirt_deg=40, curve_deg=0, node='roof', under='full', edge=K.edge()); K.finial(0, y + (rr - .6) * math.tan(math.radians(hat)) + .5, 0, 1.0, .1, 'roof', 'hat')
    K.cls = 'tower'


# ------------------------------------------------------------------ long low modern houses
@form('modern', 'flat or barely sloping planes on thin posts, whole walls of glass, one heavy chimney or core', roofs=('gable', 'flat'))
def _modern(K, w, n, u):
    # the carport is a frame of its own, posts, beam and ties into the wall: roof off, it still stands for something
    W, D = w; S = K.storey(3.0); lv = .15; bw = K.g('structure', 'bay', 2.4); nx = max(3, int(round(W / bw))); X = [-W / 2 + W * i / nx for i in range(nx + 1)]; t = .24; e = K.g('roof', 'eave', 1.2); flat = K.g('roof', 'type') == 'flat'; sol = max(1, int(round(nx * K.g('openings', 'solid', .34)))); y = lv; id_ = None
    sh = K.g('structure', 'shift', 0); Y = [lv + (S + .28) * i + .02 for i in range(n)]; R = [(sh * (i % 2) - W / 2 + t, sh * (i % 2) * .3 - D / 2 + t, sh * (i % 2) + W / 2 - t, sh * (i % 2) * .3 + D / 2 - t) for i in range(n)]; dx0 = (W * sol / nx + W * (sol + 1) / nx) / 2 - W / 2; U = None
    if n > 1: K.R_ = None; U = ways.Ways(K, Y, R, th=.3, door=(-dx0, D / 2 - t - .5), keep=[(0, (min(-dx0, dx0) - .8, D / 2 - t - 1.1, max(-dx0, dx0) + .8, D / 2))] + ([(None, (W / 2 - W * sol / nx * .5 - 1.3, D / 2 - 2.0, W / 2 - W * sol / nx * .5 + 1.3, D / 2))] if K.g('small', 'chimney') else []))
    wells = (U.well(1) or []) if U else []
    K.add('pad', 'slab', 'paving', size_m=[W + 2 * e * .8, D + 2 * e * .8], at=[0, lv - .012, 0], thick_m=.4, bottom=False, rests_on=['ground'], role='floor', rim='paving')
    for i in range(n):
        dx = K.g('structure', 'shift', 0) * (i % 2); node = K.level(i, Y[i]); P = rect(W, D, dx, dx * .3); ops = []; g = lambda s, a, b, sill=.0, top=.32: ops.append({'id': 'glass', 'side': s, 'at_m': a, 'size_m': [b - a, S - top - max(sill, .015 if i else 0)], 'sill_m': max(sill, .015 if i else 0)})
        for k in range(nx):
            a = W * k / nx + .09 + (.24 if k == 0 else 0); b = W * (k + 1) / nx - .09 - (.24 if k == nx - 1 else 0)
            if k < sol and i == 0: continue
            if k == sol and i == 0: ops.append({'id': 'door', 'side': 2, 'at_m': (a + b) / 2 - .7, 'size_m': K.settings.door([1.4, 2.4]), 'sill_m': .0}); continue
            g(2, a, b)
        for k in range(nx):
            a = W * k / nx + .09 + (.24 if k == 0 else 0); b = W * (k + 1) / nx - .09 - (.24 if k == nx - 1 else 0)
            if k >= nx - sol or K.g('openings', 'back', True) is False: g(0, a + .2, b - .2, 1.7, .4) if k % 2 == 0 else None
            elif not (i == 0 and any(min(p[0] for p in h) < W / 2 - a - .3 and max(p[0] for p in h) > W / 2 - b + .3 and min(p[1] for p in h) < -D / 2 + 1.0 for h in wells)): g(0, a, b)          # a stair stands against a wall, not against glass
        g(1 if K.seed % 2 else 3, .35, D * .55)
        v = K.add('walls', 'wall', 'wall', path=P, at=[0, y, 0], height_m=S, thick_m=t, inside='inside', openings=ops, node=node, foot_m=-.08, rests_on=['pad'] if i == 0 else [K.last('slab')], bottom=False, reveal=('timber', 'board')); K.add('glass', 'leaf', 'pane', of=v, opening='glass', back_m=.12, edges=False, node=node, panes=[1, 1] if K.stuff_of('pane') in ('window', 'clear') else None); K.dress(v, [o for o in ops if o['id'] == 'door'], node, P, y, t); K.add('boards', 'slab', 'floor', inside=v, level_m=.02, thick_m=.06, node=node, rests_on=['pad'] if i == 0 else [K.last('slab')], bottom=False, holes=U.well(i) if U else None); i and U.build(i - 1, K.last('boards') if i == 1 and False else 'boards' if i == 1 else 'boards%d' % i, K.last('slab')); y += S
        if i < n - 1: K.add('slab', 'slab', 'upper', size_m=[W + .9 + abs(K.g('structure', 'shift', 0)) * 2, D + 1.4], at=[0, y + .28, 0], thick_m=.28, node=K.level(i + 1, Y[i + 1]), bottom=True, rests_on=[v], role='floor', rim='upper', holes=[ways.grown(h, .012) for h in U.well(i + 1) or []]); y += .28
    ov = [(-W / 2 - e, W / 2 + e)]; m = nx + 1; car = K.g('small', 'carport')
    cx = W / 2 + car if car else W / 2
    if flat:
        x0, x1 = -W / 2 - e + dx, cx + e + dx; K.add('roof', 'slab', 'roof', size_m=[x1 - x0, D + 2 * e], at=[(x0 + x1) / 2, y + .34, dx * .3], thick_m=.32, rim=('timber', 'board') if K.g('roof', 'edge') != 'none' else 'upper', under='boards', bottom=True, node='roof', rests_on=[v], role='roof')
        if K.g('ornament', 'beams', True): K.add('beams', 'beam', 'timber', 'post', end_material=('timber', 'ends'), **{'from': [X[0] + .1 + dx, y - .02, -D / 2 - e - .25 + dx * .3], 'to': [X[0] + .1 + dx, y - .02, D / 2 + e + .25 + dx * .3]}, size_m=[.14, .28], count=m, step_m=[(W - .2) / nx, 0, 0], node='roof', rests_on=[v], role='beam')
    else:
        x0, x1 = -W / 2, cx
        p = K.pitch(); K.roof(rec=[x0, -D / 2, x1, D / 2], y=y, ridge='x', rests_on=[v], ends=['open', 'gable'], under='full', soffit='boards', gable='pane', gable_openings=None)
        for sx in range(nx + 1):
            for s in (-1, 1): xx = X[sx] * .985; K.add('rafter', 'beam', 'timber', 'post', end_material=('timber', 'ends'), **{'from': [xx, y - .16 - math.tan(math.radians(p)) * (e + .08), s * (D / 2 + e + .08)], 'to': [xx, y - .16 + math.tan(math.radians(p)) * D / 2, 0]}, size_m=[.13, .26], node='roof', rests_on=[v], role='beam')
    if car: K.add('carport', 'post', 'timber', 'post', points=[[cx - .1, lv - .1, z] for z in (-D / 2 + .15, 0, D / 2 - .15)], size_m=.16, height_m=y - lv + (.0 if flat else -.06) + .08, rests_on=['ground'])
    if car: K.add('carbeam', 'beam', 'timber', 'post', **{'from': [cx - .1, y - .13, -D / 2 - .3], 'to': [cx - .1, y - .13, D / 2 + .3]}, size_m=[.16, .24], rests_on=['carport']); [K.add('cartie', 'beam', 'timber', 'post', **{'from': [W / 2 - .2, y - .13, z], 'to': [cx - .03, y - .13, z]}, size_m=[.14, .28], rests_on=[K.last('carbeam'), v]) for z in (-D / 2 + .15, 0, D / 2 - .15)]; K.add('drive', 'slab', 'paving', size_m=[car + e, D + .6], at=[W / 2 + e * .8 + (car + e) / 2 - .02, .1, 0], thick_m=.35, bottom=False, rests_on=['ground'], role='floor')
    if K.g('small', 'chimney'):                              # a broad breast in the front wall, its fireplace toward the room
        cw, cd = K.g('small', 'chimney_size', [2.2, .9]); cx_, cz_ = W / 2 - W * sol / nx * .5, D / 2 - .1; top = y + .03 + (1.47 if flat else 1.87); K.add('stack', 'wall', K.g('small', 'chimney_of', 'foot'), path=rect(cw, cd, cx_, cz_), height_m=y + .03, thick_m=.28, foot_m=-.3, openings=[{'id': 'fire', 'side': 0, 'at_m': cw / 2 - .45, 'size_m': [.9, .75], 'sill_m': lv + .3, 'socket': 'hearth'}])
        K.add('fireback', 'panel', K.g('small', 'chimney_of', 'foot'), size_m=[1.2, .95, .08], at=[cx_ - .6, lv + .2, cz_ - cd / 2 + .365], rests_on=[K.last('stack')], role='panel')          # or one sees the plaster of the house through the fire
        K.hearth('S', [cx_, lv + .02, cz_ - cd / 2], cw, ('stack', cx_, cz_, cw, cd, top), True); K.add('stack_up', 'wall', K.g('small', 'chimney_of', 'foot'), over=K.last('stack'), thick_m=.28, height_m=1.47 if flat else 1.87, node='roof')
    c = {'material': 'reinforced_concrete'}; K.support['slab*'] = dict(c, overhang='beam_cantilever'); K.support['walls*'] = c if n > 1 else {'material': 'softwood'}
    K.cls = 'house' if n == 1 or W * D * n < 220 else 'hall'; K.support['roof'] = {'overhang': 'beam_cantilever', 'span': 'laminated_beam'}


# ------------------------------------------------------------------ terraces
@form('stepped', 'solid terraces that step back, a stair up the front, a room on top', solid=True)
def _stepped(K, w, n, u):
    W, D = w; h = K.g('structure', 'tier', 1.6); inn = K.g('structure', 'inset', 1.5); y = 0.0; bat = K.g('structure', 'batter', .3); on = 'ground'; W0, D0 = W, D; inn = min(inn, (min(W, D) - 3.55) / 2 / n)          # many terraces on a small foot: each steps back less
    if inn < .7: raise BuildError('size: %d terraces need a wider foot' % n)
    for i in range(n):
        P = rect(W, D); v = K.add('tier', 'wall', 'wall', path=P, at=[0, y, 0], height_m=h, thick_m=min(W, D) / 2 - .1, top_thick_m=min(W, D) / 2 - .1 - bat, foot_m=-.4 if i == 0 else 0, openings=[], rests_on=[on], bottom=False if i else None); K.add('terrace', 'slab', 'paving', path=inset(P, bat + .5), at=[0, y + h + .03, 0], thick_m=.2, bottom=False, rests_on=[v], role='floor'); on = K.last('terrace')
        if K.g('ornament', 'panels'): K.add('mould', 'profile', 'trim', 'cap', over=v, section=[[-bat * .62, h * .62], [-bat * .62 + .16, h * .66], [-bat + .16, h - .03], [-bat - .05, h - .03]])
        y += h; W, D = W - 2 * inn, D - 2 * inn
    s = y / (n * inn); st = max(.2, min(.3, .3)); m = int(round(y / .27)); run = (n - 1) * inn + bat; run = max(run, y / 1.15); w2 = K.g('structure', 'stair_w', 2.8); z = D / 2 + inn + run; K.add('stairs', 'stairs', 'trim', 'step', rise_m=y, width_m=w2, step_m=[y / m, run / m], at=[0, 0, z + .0], side='wall', riser=('trim', 'course'))
    for q in (-1, 1): K.add('cheek', 'beam', 'trim', 'course', **{'from': [q * (w2 / 2 + .17), -.1, z + .1], 'to': [q * (w2 / 2 + .17), y + .1, D / 2 + inn]}, size_m=[.42, .55], role='stair', rests_on=['tier', 'ground', 'stairs'])
    K.storeys.update({'0': {'floor_m': 0.0, 'node': None}, '1': {'floor_m': r4(y), 'node': None}}); K.way('straight', None, 1, [0.0, 0.0, z], 180.0, [0.0, y, z - m * run / m], 180.0, w2, True, 'stairs', outside=True)
    for i in range(n - 1): K.no_way['terrace%s' % (i + 1 if i else '')] = 'a step of a solid mass, there for the eye; the great stair passes it'
    sh = K.g('small', 'shrine', {}); f, b = max(D * .15 + .3, 1.45), max(D * .15 - .3, .12); W, D, z0 = W * .8, D - f - b, (b - f) / 2; H = sh.get('h', 3.0); P = rect(W, D, 0, z0); ops = [{'id': 'door', 'side': 2, 'at_m': W / 2 - .75, 'size_m': [1.5, 2.2], 'sill_m': 0, 'head': K.door_size()['head']}]
    v = K.add('room', 'wall', 'upper', path=P, at=[0, y, 0], height_m=H, thick_m=.5, inside='inside', openings=ops, rests_on=[on], bottom=False); K.dress(v, ops, None, P, y, .5)
    if K.g('roof', 'type') == 'flat': K.add('lid', 'roof', 'roof', type='flat', over=v, eave_m=.12, thick_m=.35, node='roof', edge=('trim', 'edge')); K.cornice(v, H * .74, .16, .28, root=.06)
    else: K.roof(over=v)
    if sh.get('comb'): K.add('comb', 'wall', 'upper', path=rect(W * .7, .7, 0, z0), at=[0, y + H + .34, 0], height_m=sh['comb'], thick_m=.3, node='roof', rests_on=['lid'], openings=[{'id': 'eye', 'side': q, 'count': 2, 'size_m': [.45, .7], 'sill_m': .5} for q in (0, 2)], bottom=False)
    K.cls = 'hall'


# ------------------------------------------------------------------ invented peoples
@form('pods', 'round rooms of different heights that lean on each other, tall pointed openings, bell-shaped leaf roofs')
def _pods(K, w, n, u):
    r = min(w) / 2; S = K.storey(3.3); wv = K.window(); a = [(0, 0, r, n, None)] + [(r * 1.28, r * .5, r * .56, max(1, n - 1), 1), (-r * 1.2, -r * .55, r * .5, n + 1 if n < 3 else n, 2)][:2 if K.wealth > 2 else 1]; f = K.door_size(); A = K.arcade(5)[0]
    for i, (x, z, q, m, _) in enumerate(a):
        H = .3 + m * S * 1.0; away = math.degrees(math.atan2(z, x)) if i else 90; ops = [] if i else [{'id': 'door', 'at_deg': 90, 'size_m': K.settings.door([1.5, 2.75]), 'sill_m': .3, 'head': f['head'], 'arc': 6}]
        K.see.add('way'); links = [(math.degrees(math.atan2(b[1], b[0])), b[3]) for b in a[1:]] if i == 0 else [(away + 180, n)]; ops += [{'id': 'way', 'at_deg': round(d % 360, 2), 'size_m': [1.1, 2.2], 'sill_m': .3 + S * lv, 'head': f['head'], 'arc': 6} for d, k in links for lv in range(min(k, m))]           # from room to room, on every floor they share
        if i == 0 and n > 1: ops.append({'id': 'way', 'at_deg': 90, 'size_m': [1.1, 2.2], 'sill_m': .3 + S, 'head': f['head'], 'arc': 6})
        for lv in range(m):
            ww = min(wv['size'][0], q * .42 if q > 2.6 else q * .3)
            for k in (range(6) if i == 0 else (0, 2) if lv % 2 else (1,)):
                d = 90 + 60 * k if i == 0 else away + 62 * (k - 1)
                if i == 0 and (k == 0 and lv < 2 or any(abs((d - math.degrees(math.atan2(b[1], b[0])) + 180) % 360 - 180) < 40 for b in a[1:])): continue
                ops.append({'id': 'win', 'at_deg': d % 360, 'size_m': [ww, min(wv['size'][1], S - 1.1 if K.settings.up == 1 else min(S - 1.1, H - .4 - lv * S - .75 * K.settings.up))], 'sill_m': .3 + lv * S + .75 * K.settings.up, 'head': wv['head'], 'arc': 6})
        v = K.add('pod', 'wall', 'wall', round_m=q, sides=16 if i == 0 else 12, height_m=H, thick_m=.4, top_thick_m=.28, foot_m=-.4, at=[x, 0, z], inside='inside', openings=ops, role=None if i == 0 else 'body'); K.add('pod_floor', 'slab', 'floor', inside=v, level_m=.3); K.add('pod_panes', 'leaf', 'pane', of=v, opening='win', back_m=.16, edges=False)
        K.add('pod_foot', 'profile', 'trim', 'step', over=v, section=[[.5, -.3], [.3, .12], [.12, .5], [-.02, 1.0]], gaps=True, role='foot', rests_on=['ground']) ; K.add('pod_frames', 'frame', 'trim', 'ledge', of=v, width_m=.15, out_m=.06, lip_m=.03, in_m=.06) if i == 0 else None
        if q > 4.2 and m > 1: [middle(K, 2 * q - .5, 6.0, x, z, .3 + S * lv, S - .2, 'pod_floor' if not lv else K.last('girder'), K.level(lv, .3 + S * lv)) for lv in range(m - 1)]
        elif q > 3 and m > 1: K.add('heart_post', 'post', 'trim', 'course', at=[x, .3, z], size_m=.5, sides=8, height_m=S * (m - 1) - .1, rests_on=['pod_floor'])
        Y = [.288] + [.3 + S * lv - .012 for lv in range(1, m)]; base = K.last('pod_floor'); go = i == 0 or m > n; U = ways.Ways(K, Y, ways.Round(x, z, (q - .4) * math.cos(math.pi / (16 if i == 0 else 12)), 90 if i == 0 else away + 180, 'newel'), th=.2) if m > 1 and go else None; low = base          # the side rooms are walked into from the great one: only a storey of their own needs a stair
        for lv in range(1, m):
            own = U and (i == 0 or lv >= n); K.add('storey', 'slab', 'boards', inside=v, level_m=.3 + S * lv, thick_m=.2, node=K.level(lv, Y[lv]), bottom=True, holes=U.well(lv) if own else None); own and U.build(lv - 1, low, K.last('storey')); low = K.last('storey')
        K.add('leaf_eave', 'profile', 'trim', 'cap', over=v, section=[[-.14, H - .5], [.1, H - .3], [.28, H - .02], [-.1, H - .02]])
        hh = q * K.g('roof', 'height', 2.1) * (1.0 if i else .92); K.add('roof', 'roof', 'roof', type='bell', over=v, height_m=hh, eave_m=K.g('roof', 'eave', .8), thick_m=.14, node='roof', under='full', edge=('trim', 'edge')); K.finial(x, H + hh, z, 1.5 if i == 0 else 1.0, .12, 'roof', K.last('roof'))
    if n > 1:                                                # a gallery on slender posts, in threes, round the front
        y = .3 + S; R = r + 1.5; g = 8; pts = [[R * .92 * math.cos(math.radians(d)), 0, R * .92 * math.sin(math.radians(d))] for d in range(10, 171, 32)]; pts = [p for p in pts if abs(p[0]) > .9]
        out = [[R * math.cos(math.radians(d)), R * math.sin(math.radians(d))] for d in range(0, 181, 15)] + [[-r * .8, 0], [r * .8, 0]]; inn = [[(r - .2) * math.cos(math.radians(d)), (r - .2) * math.sin(math.radians(d))] for d in range(180, -1, -15)]
        K.add('gallery', 'slab', 'floor', path=out[:13] + inn, at=[0, y - .014, 0], thick_m=.2, rim=('trim', 'ledge'), bottom=True, rests_on=['pod', 'gallery_posts'], role='floor', node=K.level(1, y)); K.add('gallery_posts', 'post', 'trim', 'course', points=pts, size_m=.34, sides=6, height_m=y - .2, top=.85, capital='bud', capital_m=.5, base='none', rests_on=['ground']); fix_order(K, 'gallery', 'gallery_posts')
        E = out[:13]
        for u_, b in zip(E[::2], E[2::2]): K.add('gallery_rail', 'beam', 'trim', 'edge', **{'from': [u_[0] * .98, y + .85, u_[1] * .98], 'to': [b[0] * .98, y + .85, b[1] * .98]}, size_m=[.15, .14], role='trim', node='upper', rests_on=['rail_posts'], caps='none')
        K.add('rail_posts', 'post', 'trim', 'edge', points=[[p[0] * .98, y, p[1] * .98] for p in E[::2]], size_m=.17, height_m=.86, role='trim', node='upper', rests_on=['gallery']); [fix_order(K, i, 'rail_posts') for i in ['gallery_rail']]
    K.add('step', 'slab', 'trim', 'step', round_m=1.6, sides=10, at=[0, .15, r + .2], thick_m=.4, rests_on=['ground'], bottom=False, role='foot', rim=('trim', 'course')); K.cls = 'hall' if n > 1 else 'house'


@form('delve', 'a hall of huge dressed blocks: walls that lean in, a deep portal with a corbelled head, square piers, a stone roof')
def _delve(K, w, n, u):
    W, D = w; S = K.storey(3.6); H = .3 + n * S; t = K.g('structure', 'thick', 1.3); bat = K.g('structure', 'batter', .5); P = rect(W, D); wv = K.window(); dw, dh = 2.0, 2.9; ops = [{'id': 'door', 'side': 2, 'at_m': W / 2 - dw / 2, 'size_m': [dw, dh], 'sill_m': .3, 'head': K.door_size()['head'], 'arc': 6}]; nb, bw = K.bays(D)
    clear = lambda s, i: K.g('small', 'chimney') in (None, 'none') or abs((bw * (i + .5) if s == 1 else D - bw * (i + .5)) - t - 1.15) > 1.05 + wv['size'][0] / 2
    for s in (1, 3): ops += [{'id': 'win', 'side': s, 'at_m': max(t + .3, min(D - t - .3 - wv['size'][0], bw * (i + .5) - wv['size'][0] / 2)), 'size_m': wv['size'], 'sill_m': H - wv['size'][1] - .9, 'head': wv['head'], 'splay_m': .2} for i in range(nb) if clear(s, i)]
    ops += [{'id': 'win', 'side': 2, 'at_m': W / 2 + q - wv['size'][0] / 2, 'size_m': wv['size'], 'sill_m': H - wv['size'][1] - .7, 'head': wv['head'], 'splay_m': .2} for q in ((-W * .3, W * .3) if W >= 9 else ())]
    v = K.add('shell', 'wall', 'wall', path=P, height_m=H, thick_m=t, top_thick_m=t - bat, foot_m=-.5, inside='inside', reveal=('trim', 'course'), openings=ops); K.add('floor', 'slab', 'paving', inside=v, level_m=.3); K.dress(v, ops, None, P, 0.0, t); K.steps(P, 2, W / 2, .3, 2.6); K.footing(v, .7)
    K.add('bandcourse', 'profile', 'trim', 'carved', over=v, section=[[-bat * .5 - .06, H * .5 - .28], [-bat * .5 + .1, H * .5 - .22], [-bat * .5 + .1, H * .5 + .22], [-bat * .5 - .1, H * .5 + .28]], gaps=False) if H * .5 - .3 > dh + .35 else None
    K.add('corn', 'profile', 'trim', 'course', over=v, section=[[-bat - .02, H - .7], [-bat + .3, H - .5], [-bat + .3, H + .03], [-bat - .3, H + .03]]); q = 1.15; pw = dw / 2 + .95; ph = dh + 1.0
    for s in (-1, 1): K.add('portal', 'post', 'wall', at=[s * pw, -.2, D / 2 + .25], size_m=q, height_m=ph + .2, top=.86, rests_on=['ground']); K.add('portal_cap', 'post', 'trim', 'course', at=[s * pw, ph, D / 2 + .25], size_m=q + .1, height_m=.42, rests_on=[K.last('portal')], closed='both')
    K.add('lintel', 'beam', 'trim', 'course', **{'from': [-pw - q * .62, ph + .75, D / 2 + .2], 'to': [pw + q * .62, ph + .75, D / 2 + .2]}, size_m=[1.0, .7], rests_on=['portal_cap', 'portal_cap2']); K.add('key', 'post', 'metal', at=[0, ph + .45, D / 2 + .5], size_m=.62, height_m=.72, turn_deg=0, rests_on=['lintel'], role='trim', closed='both')
    vz = -D / 2 + t + 1.15; stacks = K.g('small', 'chimney') not in (None, 'none'); a, c = W / 2 - t, D / 2 - t          # a, c: how far the walls are inside
    for sx in (-1, 1):
        for i in range(nb + 1):
            z = max(-D / 2 + .5, min(D / 2 - .5, -D / 2 + bw * i))
            if stacks and abs(z - vz) < 1.3 and i: continue        # the stack props the wall there
            K.add('pier', 'buttress', 'wall', type='stepped', steps=3, height_m=H * .86, out_m=1.0, width_m=1.0, at=[sx * (W / 2 - .04), 0, z], rot_deg=[0, 90 * sx, 0], sink_m=.4)
    px = W * .22; m = max(2, nb); K.add('pillars', 'post', 'trim', 'course', points=[[s * px, .3, -D / 2 + t + .8 + (D - 2 * t - 1.6) * i / (m - 1.0)] for i in range(m) for s in (-1, 1)], size_m=.85, sides=8, height_m=H + math.tan(math.radians(K.pitch())) * (W / 2 - px) - .55 - .3, base='step', base_m=.4, capital='block', capital_m=.5, rests_on=['floor'], closed='top')
    for s in (-1, 1): K.add('purlin', 'beam', 'trim', 'course', **{'from': [s * px, H + math.tan(math.radians(K.pitch())) * (W / 2 - px) - .32, -D / 2 + .3], 'to': [s * px, H + math.tan(math.radians(K.pitch())) * (W / 2 - px) - .32, D / 2 - .3]}, size_m=[.5, .45], node='roof', rests_on=['pillars', v])
    K.tall('hall', 'hall', [-px, -c, px, c], .3, H)
    if n > 1:                                                # the high middle stays open; a floor behind the pillars at the far end, and along one side where there is width for it
        S = min(S, 3.5); y1 = .3 + S; rows_ = [-c + .8 + (2 * c - 1.6) * i / (m - 1.0) for i in range(m)]; z0 = rows_[1] if m > 2 and rows_[1] < -c + c else -c + 2.2; aisle = a - px - .5; arm = aisle >= .95; X, Z, e = a + .12, c + .12, px - .12
        F = [ways.Flight('straight', S + .012, q, .25) for q in ways.TIERS]; f = next((q for q in F if q.n * q.run < c - z0 - .95 and (not arm or q.w < aisle - .04)), F[-1]); x = (px + .5 + a) / 2 if arm else px - .56 - f.w / 2; U = ways.Ways(K, [.288, y1], [(-a, -c, a, c)] * 2, th=.25, look='stone', fixed={0: f.placed(0, (x, z0 + .02 + f.n * f.run))})
        K.support['gallery'] = {'material': 'oak'}; K.add('gallery_beam', 'beam', 'timber', 'post', **{'from': [-X, y1 - .42, z0], 'to': [X, y1 - .42, z0]}, size_m=[.3, .36], rests_on=['pillars', v]); arm and K.add('gallery_beam', 'beam', 'timber', 'post', **{'from': [-px, y1 - .42, z0], 'to': [-px, y1 - .42, Z + .03]}, size_m=[.3, .36], rests_on=['pillars', v])
        g = K.add('gallery', 'slab', 'boards', path=[[-X, -Z], [X, -Z], [X, z0 + .12]] + ([[-e, z0 + .12], [-e, Z], [-X, Z]] if arm else [[-X, z0 + .12]]), at=[0, y1, 0], thick_m=.25, node=K.level(1, y1), bottom=True, rests_on=[v, 'gallery_beam', 'gallery_beam2', 'pillars'][:4 if arm else 2], role='floor'); U.build(0, 'floor', g, rail='hand'); zz = z0 + .04; ex = -px + .04; w = f.w / 2 + .06
        balustrade(K, ([((ex, zz), (px + .3, zz)), ((ex, zz), (ex, c - .05))] if arm else [((-a + .05, zz), (x - w, zz)), ((x + w, zz), (a - .05, zz))]), y1, K.level(1, y1), g, ('trim', 'course'), gap=.5)
    K.roof(over=v, ridge='z', gable='wall', ends=['gable', 'gable']); pk = H + math.tan(math.radians(K.pitch())) * W / 2
    K.add('spine', 'beam', 'trim', 'course', **{'from': [0, pk + .3, -D / 2 - .5], 'to': [0, pk + .3, D / 2 + .5]}, size_m=[.55, .5], node='roof', rests_on=['roof'], role='trim')
    if stacks:
        for s in (-1, 1): K.hearth('W' if s < 0 else 'E', [s * (W / 2 - t), .3, vz], 2.0, ('vent' if s < 0 else 'vent2', s * (W / 2 - .3), vz, 1.5, 1.5, pk + .9))
        for s in (-1, 1): a = K.add('vent', 'wall', 'wall', path=rect(1.5, 1.5, s * (W / 2 - .3), vz), height_m=pk + .9, thick_m=.4, top_thick_m=.3, foot_m=-.4); K.add('vent_cap', 'profile', 'trim', 'course', over=a, section=[[-.12, pk + .3], [.16, pk + .45], [.16, pk + .95], [-.2, pk + .95]])
    K.cls = 'hall'


@form('bridge', 'arches over water, a deck to walk on, parapets', solid=True)
def _bridge(K, w, n, u):
    L, T = w; A = dict({'head': 'round'}, **K.g('openings', 'arcade', {})); m = 3 if L > 11 else 1; pier = 1.1; end = 1.4; sp = (L - 2 * end - (m - 1) * pier) / (m + (.35 if m > 1 else 0)); K.add('body', 'arch', 'wall', spans=m, span_m=sp, middle=1.35 if m > 1 else 1, clear_m=max(1.5, sp * .55), height_m=max(2.1, sp * .55 + .6), hump_m=.7, pier_m=pier, end_m=end, thick_m=T, parapet_m=[.75, .3], foot_m=-1.0, at=[-L / 2, 0, T / 2], arc=8, head=A['head'], top_material='paving', coping=('trim', 'cap'), reveal='wall'); K.add('stones', 'frame', 'trim', 'ledge', of='body', head_only=True, width_m=.22, lip_m=.02, out_m=.06, in_m=.1); K.cls = 'bridge'

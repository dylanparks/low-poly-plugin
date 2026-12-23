"""The forms of str_build.py: how the blocks of a building are set out. Each takes the Kit, [width, depth], the storeys and the use's own words, and adds pieces. Front +Z, ground 0."""
import math

from lowpoly.str_build import BuildError, form, inset, ngon, on_side, rect, side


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


def stair(K, W, D, x, z, t, S, n, level, node):
    """a flight for every storey, in two lanes along the back wall that go up in turn, and the holes the floors need: one list a floor"""
    run = .3; steps = int(round(S / .265)); L = steps * run; w = 1.15 if n < 3 else 1.0; out = []
    if W - 2 * t < L + 1.3 or D - 2 * t < 3.6: return None
    if n > 2 and D - 2 * t < 4.2: K.notes.append('stairs: too shallow for two lanes; only the first flight is built'); n = 2
    for i in range(n - 1):
        s = -1 if i % 2 else 1; x1 = x + s * (W / 2 - t - .25); zc = z - D / 2 + t + w / 2 + .06 + (i % 2) * (w + .1); a, b = sorted((x1 - s * (L - .07), x1 + s * .12)); out.append([[[a, zc - w / 2 - .03], [b, zc - w / 2 - .03], [b, zc + w / 2 + .05], [a, zc + w / 2 + .05]]])
        K.add('stairs', 'stairs', 'boards', rise_m=S, width_m=w, step_m=[.265, run], at=[x1, level + S * i, zc], rot_deg=[0, 90 * s, 0], below='slope', slab_m=.16, node=node if i else None, rests_on=[K.last('floor')] if not i else None)
        K.add('stair_posts', 'post', 'timber', 'post', points=[[x1 - s * (L - .16), level + S * i, zc + q * (w / 2 - .1)] for q in (-1, 1)], size_m=.13, height_m=S - .25, node=node if i else None, rests_on=[K.last('stairs')], role='post')        # what the head of a flight stands on
    return out


def reveal(K, t):
    """what lines an opening: a strip of the trim sheet, where it is wide enough"""
    r = K.g('structure', 'reveal')
    if r == 'timber' and K.door_size()['head'] != 'flat': return None
    return ('timber', 'board') if r == 'timber' and t <= .43 else ('trim', 'course') if r == 'trim' and t <= .55 else None if r in ('timber', 'trim') else r


def mass(K, W, D, x, z, n, S, door=None, sides=(0, 1, 2, 3), id='shell', level=.2, parapet=0.0, top=None, fill=None, node=None, stairs=True, crest=None, tall=0.0, P=None, floors=True, thick=None, extra=(), win=None):
    """a block with thick walls: one wall to the eaves, windows storey by storey, floors on it"""
    P = P or rect(W, D, x, z); t = thick or K.g('structure', 'thick', .45); H = level + n * S + tall; ops = list(extra); bat = K.g('structure', 'batter', 0.0)
    for i in range(n): ops += K.openings(P, level + i * S, S, sides, fill=(fill[min(i, len(fill) - 1)] if isinstance(fill, (list, tuple)) else fill), door=door if i == 0 else None, t=t, win=win)
    w = K.add(id, 'wall', 'wall', path=P, height_m=H + parapet, thick_m=t, top_thick_m=t - bat if bat else None, foot_m=-.3, inside='inside', reveal=reveal(K, t), openings=ops, top=top, crest=crest, node=node)
    if level > .05 and floors: K.add('floor', 'slab', 'paving' if K.g('structure', 'floor', 'boards') == 'paving' else 'floor', inside=w, level_m=level)
    if floors and n > 1:
        holes = stair(K, W, D, x, z, t, S, n, level, 'upper') if stairs else None
        for i in range(1, n): (D - 2 * t > 4.6 and middle(K, W - 2 * t + .44, D - 2 * t, x, z, level + S * (i - 1), S - .22, 'floor' if i == 1 else K.last('storey'), 'upper' if i > 1 else None)); K.add('storey', 'slab', 'boards', inside=w, level_m=level + S * i, thick_m=.22, node='upper', holes=holes[i - 1] if holes and i <= len(holes) else None, bottom=True)
    return dict(id=w, P=P, H=H, t=t, ops=ops, W=W, D=D, x=x, z=z, S=S)


def middle(K, W, D, x, z, y, h, on, node=None, ends=0.0, size=.28):
    """a beam across the middle of a deep storey on posts, where the joists meet"""
    if D > 9.6 and not ends:
        for s in (-1, 1): middle(K, W, 6.0, x, z + s * D / 6, y, h, on, node, ends, size)
        return
    n = max(1, int(math.ceil(W / 3.6)) - 1); K.add('inner_posts', 'post', 'timber', 'post', points=[[x - W / 2 + W * (i + 1) / (n + 1), y, z] for i in range(n)] + ([[x - W / 2 + ends, y, z], [x + W / 2 - ends, y, z]] if ends else []), size_m=size, height_m=h - max(.24, size), node=node, rests_on=[on]); K.add('girder', 'beam', 'timber', 'post', **{'from': [x - W / 2 + .06, y + h - .015 - max(.24, size) / 2, z], 'to': [x + W / 2 - .06, y + h - .015 - max(.24, size) / 2, z]}, size_m=[max(.22, size * .8), max(.24, size)], node=node, rests_on=[K.last('inner_posts')])


def frame(K, W, D, x, z, n, S, y0, door=None, sides=(0, 1, 2, 3), on=None, first=0, jet=None, level=0.0):
    """storeys of a timber frame, each on the joists of the one below"""
    K.support['walls*'] = {'material': 'oak'}; t = K.g('structure', 'thick', .22); jet = K.g('structure', 'jetty', 0.0) if jet is None else jet; y = y0; got = None; both = K.g('structure', 'jetty_all', True)
    for i in range(first, n):
        node = 'upper' if i else None
        if got:
            j = jet if i - first <= 2 else 0.0; W2, D2 = (W + (2 * j if both else 0)), D + 2 * j; m = max(3, int(round(W2 / 1.25))); X = W2 / 2 - .22
            if j: K.add('joists', 'beam', 'timber', 'post', end_material=('timber', 'ends'), **{'from': [x - X, y + .1, z - D2 / 2 - .02], 'to': [x - X, y + .1, z + D2 / 2 + .02]}, size_m=[.16, .2], count=m, step_m=[2 * X / (m - 1), 0, 0], node=node, rests_on=[got['id']]); y += .2
            K.add('deck', 'slab', 'boards', size_m=[W2, D2], at=[x, y + .16, z], rim=('timber', 'rail'), thick_m=.16, node=node, rests_on=[K.last('joists') if j else got['id']]); y += .16; W, D = W2, D2; on = K.last('deck')
            if j and K.g('ornament', 'brackets', True):
                for sx in (-1, 1): K.add('knee', 'bracket', 'timber', 'board', type='curve', at=[x + sx * (W2 / 2 - j - .16), y - .36, z + D / 2 - j], out_m=j, down_m=.6, width_m=.16, bar_m=min(.12, j * .4), edge=('timber', 'rail'), rests_on=[got['id']], node='upper')
        P = rect(W, D, x, z); ops = K.openings(P, level if not got else 0.0, S, sides, door=door if i == 0 else None, t=t); at = [0, y, 0]
        w = K.add('walls', 'wall', 'upper', path=P, height_m=S, thick_m=t, at=at, inside='inside', reveal=('timber', 'board'), top_material=('timber', 'board'), openings=ops, node=node, rests_on=[on] if on else None, bottom=False if on else None)
        K.timbers(P, y, S, ops, on or w, node); K.dress(w, ops, node, P, y, t)
        if D > 5.5 and i < n - 1 and ('floor' in K.ids or got): middle(K, W, D, x, z, y + (.02 if not got else 0), S - (.02 if not got else 0), 'floor' if not got else on, node, ends=t + .16, size=.38 if i < n - 2 else .3)
        got = dict(id=w, P=P, H=y + S, t=t, W=W, D=D, x=x, z=z, ops=ops, S=S); y += S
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
@form('house', 'one block or more under pitched or flat roofs, of thick walls, of a timber frame, or a frame on a stone storey')
def _house(K, w, n, u):
    W, D = w; S = K.storey(); how = K.g('structure', 'wall', 'mass'); level = K.g('structure', 'level', .25); rt = K.g('roof', 'type', 'gable'); ridge = ridge_of(K, W, D, u); par = K.g('roof', 'parapet', .5) if rt == 'flat' else 0.0
    door = (2, u.get('door_bay')); up = K.g('ornament', 'raised'); wing = u.get('wing') or K.main('wing', 'none'); wing = wing if isinstance(wing, str) else wing[K.R.randrange(len(wing))]; gab = (0, 2) if ridge == 'z' else (1, 3)
    if wing in ('L', 'T') and rt != 'flat' and not up and how == 'mass': ww = min(W * .38, D * .8); c = W / 2 - (W / 2 - ww / 2 - .03 if wing == 'L' else 0); nb = K.bays(W)[0]; door = (2, nb - 1 if nb < 4 or wing == 'T' else nb - 2); K.beside = [(2, c - ww / 2 - .1, c + ww / 2 + .1)]
    if K.g('small', 'chimney') not in (None, 'none'): cz = -.18 * D if ridge == 'x' else -.22 * D; K.avoid = [(3, D / 2 - cz - 1.05, D / 2 - cz + 1.05)] + ([(1, D / 2 + cz - 1.05, D / 2 + cz + 1.05)] if K.g('small', 'chimney') == 'both' and ridge == 'x' else [])
    K.avoid = getattr(K, 'avoid', []) + getattr(K, 'beside', [])
    if how == 'frame':
        h = K.g('structure', 'plinth', .45); foot = K.add('plinth', 'wall', 'foot', path=rect(W + .14, D + .14), height_m=h, thick_m=.42, foot_m=-.3); K.add('floor', 'slab', 'floor', size_m=[W - .3, D - .3], at=[0, h + .02, 0], thick_m=.16, bottom=False, rests_on=['ground', foot]); b = frame(K, W, D, 0, 0, n, S, h, door, on=foot); fix_steps(K, h) if h > .3 else None
    elif how == 'mixed':
        g = mass(K, W, D, 0, 0, 1, S, door, level=level, stairs=False, thick=K.g('structure', 'ground_thick', .5)); K.dress(g['id'], g['ops'], None, g['P'], 0.0, g['t']); K.footing(g['id']); b = dict(g)
        j = K.g('structure', 'jetty', .3); W2, D2 = W + 2 * j, D + 2 * j; m = max(3, int(round(W2 / 1.2))); X = W2 / 2 - .22
        if n > 1:
            if D > 5.5: middle(K, W - g['t'], D, 0, 0, level, g['H'] - level, 'floor')
            K.add('joists', 'beam', 'timber', 'post', end_material=('timber', 'ends'), **{'from': [-X, g['H'] + .1, -D2 / 2 - .02], 'to': [-X, g['H'] + .1, D2 / 2 + .02]}, size_m=[.17, .2], count=m, step_m=[2 * X / (m - 1), 0, 0], node='upper', rests_on=[g['id']]); K.add('deck', 'slab', 'boards', size_m=[W2, D2], at=[0, g['H'] + .36, 0], rim=('timber', 'rail'), thick_m=.16, node='upper', rests_on=[K.last('joists')])
            b = frame(K, W2, D2, 0, 0, n, S, g['H'] + .36, None, on=K.last('deck'), first=1)
    else:
        rise = math.tan(math.radians(K.pitch())) * (W if ridge == 'z' else D) / 2; P = rect(W, D); top = crown(P, gab, level + n * S, rise, up) if up else None
        b = mass(K, W, D, 0, 0, n, S, door, level=level, parapet=par if not up else 0, top=top, crest=None); K.dress(b['id'], b['ops'], None, P, 0.0, b['t']); K.footing(b['id'])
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
        K.flat(b['id'], b['P'], H, b['t'])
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
        cw = 1.1; cuts = ([(round(H - (n - 1) * S + .03, 3), 'upper')] if n > 1 else []) + [(round(H + .03, 3), 'roof')]
        z, top = (-.18 * D, H + pk + .9) if ridge == 'x' else (-.22 * D, H + pk * .75 + 1.2); fl = fire_floor(K, how, level); t = next(p['thick_m'] for p in K.pieces if p['id'] in ('walls', 'shell')); wx = W1 / 2 + cw / 2 - min(.35, b['t'] - .03, t - .03)          # it stands in the wall, not in the room: the hearth goes there
        for s in (-1, 1) if c == 'both' and ridge == 'x' else (-1,):
            K.chimney(s * wx, z, top, cw, cuts=cuts); n_ = K.last('stack'); gap = wx - cw / 2 - W / 2
            if gap > .15: K.add('breast', 'wall', K.g('small', 'chimney_of', 'foot'), path=rect(gap + .25, cw - .04, s * (W / 2 + gap / 2 + .02), z + .031), height_m=(cuts[0][0] if n > 1 else H) - .3, thick_m=.12 if gap < .3 else .2, foot_m=-.3, rests_on=['ground'])      # the storeys above stand out: what joins the wall below to the stack
            K.hearth('W' if s < 0 else 'E', [s * (W / 2 - t), fl, z], 2 * min(.95, D / 2 + z - t - .05), (n_, s * wx, z, cw, cw, top))
    if K.g('small', 'hearth') == 'open' and n == 1: K.hearth(None, [0.0, fire_floor(K, how, level), 0.0], 1.6)
    if wing in ('L', 'T', 'H') and rt != 'flat' and not up and how == 'mass': wings(K, b, wing, S, level)
    if K.g('small', 'porch') and how != 'mixed': porch(K, b, level if how == 'mass' else K.g('structure', 'plinth', .45))
    if K.main('tower') and u.get('tower', True): square_tower(K, b, S, K.main('tower'))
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


def stack(K, b, H, S, par):
    """a smaller storey on the roof, set back: its terrace is the roof below"""
    W, D = b['W'] * .55, b['D'] * .62; x = -b['W'] / 2 + W / 2 + .02; z = -b['D'] / 2 + D / 2 + .02; t = .4
    P = rect(W, D, x, z); ops = K.openings(P, 0, S, (1, 2), door=(2, 0), t=t); ops = [dict(o, id='win') if o['id'] == 'door' else o for o in ops]
    for o in ops:
        if o.get('sill_m', 0) < .1: o['id'] = 'way'
        L = (W, D)[o['side'] % 2]; o['size_m'] = [min(o['size_m'][0], L - 2 * t - .3), o['size_m'][1]]; o['at_m'] = max(t + .1, min(L - t - .1 - o['size_m'][0], o['at_m']))
    for k, (a, c) in enumerate((([-b['W'] / 2 + .2, z + D / 2 - .2], [b['W'] / 2 - .2, z + D / 2 - .2]), ([x + W / 2 - .2, -b['D'] / 2 + .2], [x + W / 2 - .2, z + D / 2 - .3]))): L = math.dist(a, c); K.add('inner_wall', 'wall', 'inside', path=[a, c], height_m=H - .22, thick_m=.36, foot_m=-.1, openings=[{'id': 'way', 'side': 0, 'at_m': L * .3, 'size_m': [1.3, 2.1], 'sill_m': .2}])       # what the upper room stands on
    fix_order(K, 'deck', 'inner_wall'); fix_order(K, 'deck', 'inner_wall2')
    if D > 5:
        middle(K, W - 1.0, 6.0, x, z, .2, H - .24, 'floor'); q = b['W'] / 2 - x - W / 2 - .3
        if q > 4: middle(K, q, 6.0, x + W / 2 + q / 2, z, .2, H - .24, 'floor')
        before(K, 'deck', ('inner_posts', 'girder'))
    w = K.add('upper_room', 'wall', 'wall', path=P, at=[0, H + .01, 0], height_m=S + par * .8, thick_m=t, inside='inside', openings=ops, node='upper', rests_on=[b['id'], 'deck']); K.add('deck2', 'slab', 'roof', inside=w, level_m=S, thick_m=.24, node='roof', role='roof'); K.dress(w, [o for o in ops if o['id'] == 'win'], 'upper', P, H, t, False)
    if K.g('ornament', 'vigas'): vigas(K, dict(P=P, W=W, D=D, x=x, z=z, id=w), H + S, .95)
    lx, lz = b['W'] / 2 - 1.1, b['D'] / 2 - K.g('structure', 'batter', 0.0)
    for s in (-.28, .28): K.add('ladder', 'beam', 'timber', 'rail', **{'from': [lx + s, -.08, lz + 1.06], 'to': [lx + s, H + par + .7, lz - .04 - 1.0 * .7 / (H + par)]}, size_m=[.13, .13], rests_on=['ground', b['id']], role='trim')
    m = int((H + par) / .42); K.add('rungs', 'beam', 'timber', 'rail', **{'from': [lx - .32, .35, lz + .96 - .35 / (H + par)], 'to': [lx + .32, .35, lz + .96 - .35 / (H + par)]}, size_m=[.07, .07], count=m, step_m=[0, .42, -.42 / (H + par)], role='trim', rests_on=['ladder'])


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
        w = K.add('wing', 'wall', 'wall', path=P, height_m=H, thick_m=t - .1, foot_m=-.3, inside='inside', openings=ops); K.dress(w, ops, None, P, 0.0, t - .1, False); K.footing(w)
        q = K.pitch(); K.roof(rec=[P[0][0], 0.0, P[1][0], z1], y=H, ridge='z', ends=['buried', K.g('roof', 'wing_end', 'gable')], rests_on=[w], columns=None)



def porch(K, b, level):
    o, P, y = K.hinge if hasattr(K, 'hinge') else (None, None, 0)
    if not o: return
    c = on_side(P, 2, o['at_m'] + o['size_m'][0] / 2, 0)[0]; w, d = o['size_m'][0] + 1.5, 1.5; z = b['D'] / 2; h = level + o['size_m'][1] + .3
    K.add('porch_posts', 'post', 'timber', 'post', points=[[c - w / 2 + .12, 0, z + d - .15], [c + w / 2 - .12, 0, z + d - .15]], size_m=.2, height_m=h, rests_on=['ground']); K.add('porch_beam', 'beam', 'timber', 'post', **{'from': [c - w / 2 - .1, h + .1, z + d - .15], 'to': [c + w / 2 + .1, h + .1, z + d - .15]}, size_m=[.2, .2], rests_on=['porch_posts'])
    for s in (-1, 1): K.add('porch_side', 'beam', 'timber', 'post', **{'from': [c + s * (w / 2 - .12), h + .1, z - .1], 'to': [c + s * (w / 2 - .12), h + .1, z + d - .1]}, size_m=[.16, .18], rests_on=['porch_posts', b['id']])
    K.add('porch_roof', 'roof', 'roof', type='gable', rect=[c - w / 2, z - .3, c + w / 2, z + d - .05], at=[0, h + .2, 0], ridge='z', ends=['buried', 'gable'], pitch_deg=min(48, K.pitch()), eave_m=.25, verge_m=.2, thick_m=min(.16, K.g('roof', 'thick', .14)), gable='gable', edge=K.edge(), rests_on=['porch_beam'], role='roof', node='roof')


def square_tower(K, b, S, how):
    """a squat tower on a back corner"""
    a = how.get('w', 3.6); h = b['H'] + how.get('up', 3.4); x, z = -b['W'] / 2 + a / 2 - .5, -b['D'] / 2 + a / 2 - .5; P = rect(a, a, x, z); ops = [o for o in K.openings(P, h - 2.4, 2.4, (0, 1, 2, 3), fill=1.0)]
    w = K.add('tower', 'wall', 'wall', path=P, height_m=h, thick_m=.45, foot_m=-.3, inside='inside', openings=ops); K.dress(w, ops, None, P, 0.0, .45, False); K.footing(w); K.roof(over=w, kind='hip', ridge='long', pitch_deg=K.pitch() + 4, node='roof', sag_m=0, lift_m=0)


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
    ops = [{k: v for k, v in o.items() if v is not None} for o in ops]
    nave = K.add('nave', 'wall', 'wall', path=Pn, height_m=H, thick_m=t, foot_m=-.4, inside='inside', reveal=('trim', 'course'), openings=ops); K.add('floor', 'slab', 'paving', inside=nave, level_m=level); K.add('panes', 'leaf', 'pane', of=nave, opening='win', back_m=.3, edges=False)
    if rose: K.add('rose_pane', 'leaf', 'pane', of=nave, opening='rose', back_m=.3, edges=False); K.add('rose_ring', 'frame', 'trim', 'ledge', of=nave, opening='rose', width_m=.25, out_m=.1)
    K.dress(nave, [door], None, Pn, 0.0, t); K.steps(Pn, 2, Wn / 2, level, 2.8); K.footing(nave, .5)
    if aisle:
        for s in (-1, 1):
            x0, x1 = Wn / 2 - .08, W / 2; P = [[s * x0, -D / 2 + .1], [s * x1, -D / 2 + .1], [s * x1, D / 2 - .1], [s * x0, D / 2 - .1]]; P = P[::-1] if s > 0 else P; so = 1; L = D - .2; o2 = []
            for i in range(nb): c = L * (i + .5) / nb; h2 = min(wh, ha - 1.6); c = max(t * .8 + ww / 2 + .06, min(L - t * .8 - ww / 2 - .06, c)); o2.append({'id': 'win', 'side': so, 'at_m': c - ww / 2, 'size_m': [ww, h2], 'sill_m': 1.2, 'head': win['head'], 'arc': 4})
            q = K.add('aisle', 'wall', 'wall', path=P, closed=False, height_m=ha, thick_m=t * .8, foot_m=-.4, inside='inside', reveal=('trim', 'course'), openings=o2, rests_on=['ground']); K.add('aisle_panes', 'leaf', 'pane', of=q, opening='win', back_m=.25, edges=False); K.add('aisle_floor', 'slab', 'paving', path=rect(x1 - x0 - t * .8 + .06, D - .2 - t * 1.6 + .06, s * (x0 + x1 - t * .8) / 2, 0), at=[0, level - .012, 0], thick_m=.2, rests_on=['ground'], bottom=False)
            lean(K, s, x0 - .1, x1, D - .2, ha, 28, q, nave)
    but = K.g('ornament', 'buttress'); x1 = W / 2
    if but:
        bh, bo, bt = (ha if aisle else H) * .92, but.get('out', 1.0), but.get('type', 'stepped')
        for s in (1, -1):
            for i in range(nb + 1):
                z = max(-D / 2 + .45, min(D / 2 - .45, -D / 2 + m0 + bw * i)); K.add('buttress', 'buttress', 'wall', type=bt if bt != 'flying' else 'stepped', height_m=bh, out_m=bo, width_m=but.get('w', .75), at=[s * (x1 - .02 if aisle else Wn / 2), 0, z], rot_deg=[0, 90 * s, 0], sink_m=.4)
                if but.get('pinnacle'): h = but['pinnacle']; X = s * ((x1 if aisle else Wn / 2) + bo * .28); y = bh * .86; K.add('needle_foot', 'post', 'trim', 'course', at=[X, y - .5, z], size_m=.56, height_m=1.3, rests_on=[K.last('buttress')]); K.add('needle', 'post', 'trim', 'course', at=[X, y + .78, z], size_m=.46, height_m=h, top=.08, rests_on=[K.last('needle_foot')])
            if bt == 'flying' and aisle:
                for i in range(1, nb): z = -D / 2 + m0 + bw * i; hf = H * .82; K.add('flyer', 'buttress', 'wall', type='flying', height_m=hf, out_m=aisle + bo * .95, width_m=.5, pier_m=bo * .7, bar_m=.42, at=[s * (Wn / 2), 0, z], rot_deg=[0, 90 * s, 0], sink_m=.4, cap=('trim', 'ledge'))
    r = K.roof(over=nave, ridge='z', gable='wall'); p = K.pitch(); peak = H + math.tan(math.radians(p)) * Wn / 2
    if K.g('structure', 'vault') and K.wealth >= 2:
        vh = K.g('structure', 'vault'); hv = {'groin': 'groin', 'rib': 'groin', 'barrel': 'barrel'}[vh]; span = Wn - 2 * t; head = 'round' if vh != 'rib' else 'pointed'; rise = min(span * (.5 if head == 'round' else .62), H * .4)
        for i in range(nb if hv == 'groin' else 1): L = (D - 2 * t) / (nb if hv == 'groin' else 1); K.add('vault', 'vault', 'inside', type=hv, size_m=[L, span], rise_m=rise, head=head, arc=6, thick_m=.22, at=[0, H - rise - .3, -D / 2 + t + L * (i + .5)], rot_deg=[0, 90, 0], node='roof', rests_on=[nave])
    ap = K.g('structure', 'apse')
    if ap:
        r0 = Wn * .36; a = K.add('apse', 'wall', 'wall', round_m=r0, sides=12, height_m=H * .7, thick_m=min(t * .8, r0 * .34), foot_m=-.4, at=[0, 0, -D / 2 + .1], inside='inside', openings=[{'id': 'win', 'at_deg': d, 'size_m': [min(ww, r0 * .3), min(wh, 1.7)], 'sill_m': 1.8, 'head': win['head'], 'arc': 4} for d in (-150, -90, -30)], role='body'); K.add('apse_panes', 'leaf', 'pane', of=a, back_m=.25, edges=False); K.add('apse_roof', 'roof', 'roof', type='cone', over=a, pitch_deg=32, eave_m=.25, thick_m=.14, edge=K.edge(), node='roof'); K.footing(a, .5)
    tw = K.g('small', 'tower') if u.get('tower', True) else None
    if tw:
        a = tw.get('w', 4.0); up = tw.get('h', 1.35) * peak; tt = tw.get('t', .8); xs = [-Wn / 2 - a / 2 + .5, Wn / 2 + a / 2 - .5] if tw.get('two') else [-Wn / 2 - a / 2 + .5]
        for x in xs:
            z = D / 2 - a / 2 + .35; P = rect(a, a, x, z); o = [{'id': 'win', 'side': s, 'at_m': a / 2 - ww * .7, 'size_m': [ww * 1.4, min(2.2, wh)], 'sill_m': up - 3.0, 'head': win['head'], 'arc': 4} for s in range(4)] + [{'id': 'slit', 'side': 2, 'at_m': a / 2 - .15, 'size_m': [.3, 1.2], 'sill_m': up * .4, 'splay_m': .15}]
            v = K.add('tower', 'wall', 'wall', path=P, height_m=up, thick_m=tt, foot_m=-.4, openings=o, inside='inside', role='body'); K.add('tower_panes', 'leaf', 'pane', of=v, opening='win', back_m=.3, edges=False); K.footing(v, .6); K.cornice(v, up - .02, .16, .4); K.cornice(v, up * .62, .1, .3)
            if tw.get('top') == 'battlement': K.add('tower_deck', 'slab', 'floor', inside=v, level_m=up - .3, thick_m=.3, bottom=True); K.crest(v, .5, .4)
            else: K.add('spire', 'roof', 'roof', type='hip', over=v, pitch_deg=tw.get('pitch', 55), eave_m=.2, thick_m=.14, edge=K.edge(), node='spire', ends=None); K.finial(x, up + math.tan(math.radians(tw.get('pitch', 55))) * a / 2, z, 1.1, .12, 'spire', 'spire')
    if K.g('small', 'spires'):
        for x in (-Wn / 2 + .1, Wn / 2 - .1):
            a = 1.25; y = H + .6; v = K.add('turret', 'wall', 'wall', round_m=a * .62, sides=8, height_m=y, thick_m=.3, foot_m=-.4, at=[x, 0, D / 2 - .1]); K.add('needle_roof', 'roof', 'roof', type='cone', over=v, sides=8, height_m=K.g('small', 'spires'), eave_m=.12, thick_m=.1, node='roof', edge=K.edge()); K.finial(x, y + K.g('small', 'spires') + .1, D / 2 - .1, .8, .09, 'roof', K.last('needle_roof'))
    K.cls = 'hall'


def lean(K, s, x0, x1, D, y, p, wall, nave):
    """a lean-to between a high wall and a low one; drawn as a gable roof cut at the high wall"""
    q = K.add('aisle_roof', 'roof', 'roof', type='lean_to', size_m=[D, x1 - x0], pitch_deg=p, at=[s * (x0 + x1) / 2, y, 0], rot_deg=[0, 90 * s, 0], ridge='x', eave_m=.25, verge_m=.08, thick_m=.14, edge=K.edge(), gable='gable', node='roof', rests_on=[wall, nave]); return q


# ------------------------------------------------------------------ castles
def round_tower(K, x, z, r, H, sides=12, door=None, hat=None, node_hat='roof', name='tower', slits=((20, .3), (140, .52), (250, .7)), wins=(), taper=.35, floors=True):
    t = min(1.25, r * (.4 if r > 2.4 else .3)); ops = [{'id': 'slit', 'at_deg': d, 'sill_m': H * f, 'size_m': [.26, 1.3], 'splay_m': .22} for d, f in slits]; f = K.door_size()
    if door is not None: ops.append({'id': 'door', 'at_deg': door, 'size_m': [1.3, 2.3], 'sill_m': .25, 'head': f['head'], 'arc': 4})
    for d, y, a, b in wins: ops.append({'id': 'win', 'at_deg': d, 'sill_m': y, 'size_m': [a, b], 'head': K.window()['head'], 'arc': 4})
    v = K.add(name, 'wall', 'wall', round_m=r, sides=sides, height_m=H, thick_m=t, top_thick_m=t * (1 - (taper if r > 2.4 else .04)), foot_m=-.5, at=[x, 0, z], openings=ops, inside='inside'); K.footing(v)
    if any(o['id'] == 'win' for o in ops): K.add('tower_panes', 'leaf', K.g('openings', 'pane', 'pane'), of=v, opening='win', back_m=.2, edges=False)
    if door is not None: K.add('ring', 'frame', 'trim', 'ledge', of=v, opening='door', width_m=.22, out_m=.07)
    if floors:
        K.add('tower_floor', 'slab', 'paving', inside=v, level_m=.25); K.add('tower_top', 'slab', 'floor', inside=v, level_m=H - .06, thick_m=.3, node='roof', bottom=True, role='floor' if K.g('small', 'kiosks') else 'roof')
    crown_of(K, v, H); hat = K.g('small', 'hat') if hat is None else hat
    if hat: R = r * .72; K.add('tower_hat', 'roof', 'hat', type='cone', at=[x, H + .0, z], radius_m=R, sides=sides, eave_m=.3, pitch_deg=hat, thick_m=.12, skirt_m=.5 if hat > 45 else None, skirt_deg=35 if hat > 45 else None, node=node_hat, rests_on=[v], under='full'); tilt = math.tan(math.radians(hat)); K.finial(x, H + tilt * R - (.38 * (tilt - math.tan(math.radians(35))) if hat > 45 else 0), z, .9, .1, node_hat, K.last('tower_hat'))
    if not hat and floors and K.g('small', 'kiosks'): K.kiosk(x, z, H - .1, min(1.25, r * .52), 1.75, node_hat, K.last('tower_top'))
    return v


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
    K.footing(v, .5); m = max(0, int(L / 6) - 1)
    if K.g('ornament', 'band'): K.add('band', 'profile', 'band', over=v, section=[[.0, H - 1.35], [.05, H - 1.3], [.05, H - .75], [.0, H - .7]])
    for i in range(m): [K.add('pier', 'buttress', 'wall', type='plain', height_m=H * .75, out_m=.8, width_m=1.0, at=[-L / 2 + L * (i + 1) / (m + 1), 0, q * (T / 2 - .05)], rot_deg=[0, 0 if q > 0 else 180, 0], sink_m=.4) for q in (1, -1) if q > 0 or not up or not up[0] - .6 < -L / 2 + L * (i + 1) / (m + 1) < up[1] + .6]
    K.cls = 'bridge'


def flight(K, L, T, H, v):
    """stone steps up the inner face to the walk, a landing at their head and a gap in the rail there; K.req["stair"]: where they begin, metres from the middle. Returns the stretch they take, or None"""
    n = max(3, int(round(H / .24))); run = .33; w = 1.7; x = float(K.req['stair']); e = x + n * run; f = e + 1.8; z = -T / 2 - w / 2
    if x < -L / 2 + .3 or f > L / 2 - .3: raise BuildError('stair: the steps to a walk at %.1f m take %.1f m; from %.1f they leave this wall of %.1f m' % (H, f - x, x, L))
    K.add('steps', 'stairs', 'paving', rise_m=H, width_m=w, step_m=[H / n, run], at=[x, 0, z], rot_deg=[0, -90, 0], below='solid', riser=('wall',), side=('wall',), rests_on=['ground'])
    K.add('landing', 'slab', 'paving', rim=('wall',), at=[0, H, 0], path=[[e, z - w / 2], [f, z - w / 2], [f, z + w / 2 + .05], [e, z + w / 2 + .05]], thick_m=H, role='body', rests_on=['ground'])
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
    if K.g('structure', 'square'): square_keep(K, 2 * r, 2 * r, n, S, turrets=False)
    else: round_tower(K, 0, 0, r, H, door=90, hat=K.g('small', 'hat', 0), wins=((90, H * .55, .9, 1.6),), slits=((10, .25), (170, .45), (290, .6)))
    K.cls = 'tower'


def square_keep(K, W, D, n, S, turrets=True):
    t = K.g('structure', 'thick', 1.1); fire = D - 2 * t > 4.5; K.avoid = [(3, D * .4 - 1.05, D * .4 + 1.05)] if fire else []
    b = mass(K, W, D, 0, 0, n, S, (2, None), level=.25, fill=[0, .34, .6, .6], thick=K.g('structure', 'thick', 1.1), stairs=W > 8.5, parapet=.35); K.dress(b['id'], b['ops'], None, b['P'], 0.0, .8); K.footing(b['id'], .8); H = b['H']
    if fire: K.hearth('W', [-W / 2 + t, .25, D * .1], 2.0)                    # its flue goes up inside the wall
    K.add('top', 'slab', 'floor', inside=b['id'], level_m=H, thick_m=.3, node='roof', bottom=True, role='roof'); H2 = H + .35; crown_of(K, b['id'], H2)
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
    W, D = w; S = K.storey(3.4); a = K.door_size(); aw = K.g('openings', 'gate_w', 3.0); ah = K.g('openings', 'gate_h', 3.7); H = ah + 3.2; r = K.g('structure', 'tower_r', 1.9); bw = aw + 2.6; ah2 = {'pointed': 4.2, 'horseshoe': 3.9}.get(a['head'], ah); P = rect(bw, D)
    ops = [{'id': 'gate', 'side': s, 'size_m': [aw, ah2], 'head': a['head'] if a['head'] != 'flat' else 'round', 'arc': 8, 'socket': 'arch'} for s in (0, 2)] + [{'id': 'slit', 'side': 2, 'at_m': bw / 2 + q - .15, 'size_m': [.3, 1.2], 'sill_m': ah2 + .9, 'splay_m': .15} for q in (-1.3, 0, 1.3)]
    v = K.add('house', 'wall', 'wall', path=P, height_m=H, thick_m=.8, foot_m=-.5, openings=ops, inside='inside', reveal=None); K.add('room', 'slab', 'boards', inside=v, level_m=ah2 + .35, thick_m=.25, node='upper', bottom=True); K.add('top', 'slab', 'floor', inside=v, level_m=H - .05, thick_m=.3, node='roof', bottom=True, role='roof'); K.add('road', 'slab', 'paving', size_m=[aw - .02, D + 1.2], at=[0, .05, 0], thick_m=.35, bottom=False, rests_on=['ground'], role='floor')
    crown_of(K, v, H); K.add('ring', 'frame', 'trim', 'ledge', of=v, opening='gate', width_m=.35, out_m=.1, in_m=.1)
    if K.g('ornament', 'panel'): portal_panel(K, v, P, aw, ah2, H)
    K.nodes['grate'] = {'move': 'slide', 'axis': [0, 1, 0], 'range': [0, 2.6], 'state': 0, 'about': 'the falling grate'}
    K.add('grate', 'beam', 'timber', 'rail', **{'from': [-aw / 2 + .2, .08, D / 2 - 1.1], 'to': [-aw / 2 + .2, ah2 - .05 - (.0), D / 2 - 1.1]}, size_m=[.11, .11], count=int(aw / .45), step_m=[(aw - .4) / (int(aw / .45) - 1), 0, 0], node='grate', role='panel', rests_on=['road']); K.add('grate_bars', 'beam', 'timber', 'rail', **{'from': [-aw / 2 + .06, .7, D / 2 - 1.1], 'to': [aw / 2 - .06, .7, D / 2 - 1.1]}, size_m=[.09, .13], count=3, step_m=[0, .8, 0], node='grate', role='panel', rests_on=['grate'])
    for s in (-1, 1): round_tower(K, s * (bw / 2 + r * .55), D * .12, r, H + 1.1, sides=12, slits=((90, .25), (90 - 90 * s, .55), (270, .5)), floors=True)
    K.cls = 'hall'


def portal_panel(K, v, P, aw, ah, H):
    """the tiled frame round a great arch"""
    a, d, n, L = side(P, 2); w = aw / 2 + .5
    for s in (-1, 1): K.add('panel', 'post', 'band', at=on_side(P, 2, L / 2 + s * (w + .16), .02, .03), size_m=.3, height_m=ah + .75, rests_on=['ground'], role='trim')
    K.add('panel_top', 'beam', 'band', **{'from': on_side(P, 2, L / 2 - w - .3, ah + .9, .03), 'to': on_side(P, 2, L / 2 + w + .3, ah + .9, .03)}, size_m=[.32, .34], rests_on=['panel'], role='trim')


# ------------------------------------------------------------------ courts
@form('court', 'rooms round an open court behind arcades; the street sees plain walls and one gate')
def _court(K, w, n, u):
    W, D = w; S = K.storey(3.2); t = K.g('structure', 'thick', .55); deep = K.g('structure', 'range_m', 3.6); level = .2; flat = K.g('roof', 'type') == 'flat'; par = K.g('roof', 'parapet', .7) if flat else 0.0; H = level + n * S; P = rect(W, D); door = (2, None)
    ops = []
    for i in range(n): ops += K.openings(P, level + i * S, S, (0, 1, 2, 3), fill=K.g('openings', 'street', .12) if i == 0 else K.g('openings', 'street', .12) * 3, door=door if i == 0 else None, t=t)
    g = K.g('openings', 'gate'); d = [o for o in ops if o['id'] == 'door'][0]
    if g: d.update(at_m=W / 2 - g[0] / 2, size_m=[g[0], min(g[1], S * n - .4)], arc=8); ops = [o for o in ops if o is d or not (o['side'] == 2 and o['at_m'] < W / 2 + g[0] / 2 + .4 and o['at_m'] + o['size_m'][0] > W / 2 - g[0] / 2 - .4)]
    crest = K.g('ornament', 'crest'); v = K.add('shell', 'wall', 'wall', path=P, height_m=H + par, thick_m=t, foot_m=-.3, inside='inside', reveal=None, openings=ops); K.dress(v, ops, None, P, 0.0, t); K.footing(v)
    if flat and crest: K.crest(v, .1, min(.34, t - .05))
    if flat and K.g('ornament', 'horns'): horns(K, P, H + par, K.g('ornament', 'horns'))
    cw, cd = W - 2 * deep, D - 2 * deep; C = rect(cw, cd); ring = C + [C[0]]; A = K.arcade(cw)[0]; col = A.get('column'); hh = min(A['h'], S - .45); K.widest = (hh - 1.75) / {'round': .5, 'horseshoe': .84, 'pointed': .75, 'multifoil': .6, 'ogee': .75, 'corbelled': .6}.get(A['head'], .5) if col and A['head'] != 'flat' else 99; q = K.g('openings', 'gallery', True)
    if cw < 3 or cd < 3: raise BuildError('size: a court needs %.0f x %.0f m or more here' % (2 * deep + 3, 2 * deep + 3))
    K.support['deck'] = {'material': 'oak'}; lens = {0: cw, 1: cd, 2: cw, 3: cd}; K.add('court_floor', 'slab', 'paving', path=rect(W - 2 * t + .04, D - 2 * t + .04), at=[0, level - .012, 0], thick_m=.35, rests_on=['ground'], bottom=False)
    tt = .42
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
            K.add('arcade', 'wall', 'upper', path=ring, closed=False, at=[0, y, 0], height_m=h, thick_m=tt, inside='inside', openings=ar, rests_on=['court_floor' if i == 0 else K.last('arcade')], bottom=False, node='upper' if i else None)
            if i: K.add('rail', 'wall', 'upper', path=[[p[0] * (1 + .24 / (cw / 2)), p[1] * (1 + .24 / (cd / 2))] for p in ring], closed=False, at=[0, y, 0], height_m=.75, thick_m=.12, node='upper', rests_on=[K.last('storey')], role='panel')
        top = y + S; out = rect(W - 2 * t + .26, D - 2 * t + .26); hole = rect(cw + .08, cd + .08)
        if i < n - 1: K.add('storey', 'slab', 'boards', path=out, holes=[hole], at=[0, top, 0], thick_m=.25, node='upper', bottom=True, rests_on=[v, K.last('arcade')], role='floor')
        elif flat: K.add('deck', 'slab', 'roof', path=out, holes=[hole], at=[0, top, 0], thick_m=.25, node='roof', bottom=True, rests_on=[v, K.last('arcade')], role='roof'); K.add('lip', 'wall', 'upper', path=ring, closed=False, at=[0, top, 0], height_m=par * .7, thick_m=.3, node='roof', rests_on=[K.last('arcade')], bottom=False, role='wall')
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
            c = bw * (i + .5); way = s == 2 and i == mid
            if way: ops.append({'id': 'door', 'side': 2, 'at_m': c - min(dw, bw - ps - .2) / 2, 'size_m': [min(dw, bw - ps - .2), min(2.4, h - .3)], 'sill_m': .0})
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
    for i in range(n):
        node = 'upper' if i else None; P = rect(W, D); last = i == n - 1; Wn, Dn = W * k, D * k; c = (min(W - Wn, D - Dn)) / 2 + .02; rise = 0 if last else math.tan(math.radians(p)) * c + .14; H = S if i == 0 or not K.g('structure', 'low') else S * .8
        ops = K.openings(P, 0 if not i else yv, H if not i else H, (0, 1, 2, 3), door=(2, None) if i == 0 else None, t=t); h = H + (yv if i else 0)
        v = K.add('storey', 'wall', 'wall' if i else 'upper' if K.g('structure', 'first') else 'wall', path=P, at=[0, y, 0], height_m=h, thick_m=t, inside='inside', reveal=('timber', 'board'), openings=ops, node=node, rests_on=[on], bottom=False if i else None); K.dress(v, ops, node, P, y, t, door=i == 0)
        if K.g('structure', 'skirting'): K.add('boarding', 'profile', 'boards', over=v, section=[[-.05, .02 if not i else yv + .02], [.05, .02 if not i else yv + .02], [.05, (0 if not i else yv) + H * .4], [-.05, (0 if not i else yv) + H * .4 + .04]], gaps=True, node=node)
        if K.g('structure', 'drawn_frame'): K.timbers(P, y + (yv if i else 0), H, ops, v, node, 'plain')
        y += h
        if not last:
            K.add('skirt', 'roof', 'roof', type='hip', over=v, cut_m=c, pitch_deg=p, eave_m=e, thick_m=K.g('roof', 'thick', .2), curl_m=K.g('roof', 'curl'), edge=K.edge(), soffit='gable', node='roof', ridge_m=K.g('roof', 'ridge'), ridge_material=K.g('roof', 'ridge_of', 'trim') if K.g('roof', 'ridge') else None, sag_m=0); [middle(K, W - .1, D - .1, 0, 0, y - h + .02, h - .22, 'ground' if on == 'ground' else on, node, size=.28 if n - i < 4 else .38) for _ in (1,) if D > 4.6]; K.add('floor', 'slab', 'boards', size_m=[W - .1, D - .1], at=[0, y + .02, 0], thick_m=.2, node='upper', rests_on=[v], bottom=True, role='floor'); y += .02; on = K.last('floor'); yv = rise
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
    n = int(round(h / .3)); K.add('ramp', 'stairs', 'trim', 'step', rise_m=h, width_m=2.0, step_m=[.3, .36], at=[0, 0, D / 2 + .25 + n * .36], side='foot', riser=('trim', 'course'))


def gablet(K, W, D, y, c, e, p, v):
    """a small gable on the front of a skirt roof"""
    w = min(W * .42, 3.4); yy = y - .02 + math.tan(math.radians(p)) * (-e * .3) + .22; K.add('dormer', 'roof', 'roof', type='gable', rect=[-w / 2, D / 2 - c - .3, w / 2, D / 2 + e * .3], at=[0, yy, 0], ridge='z', ends=['buried', 'gable'], pitch_deg=38, eave_m=.3, verge_m=.3, thick_m=.16, gable='gable', edge=K.edge(), node='roof', rests_on=['skirt', v], curl_m=.12, soffit='gable'); K.add('dormer', 'roof', 'roof', type='gable', rect=[-w / 2, -D / 2 - e * .3, w / 2, -D / 2 + c + .3], at=[0, yy, 0], ridge='z', ends=['gable', 'buried'], pitch_deg=38, eave_m=.3, verge_m=.3, thick_m=.16, gable='gable', edge=K.edge(), node='roof', rests_on=['skirt', v], curl_m=.12, soffit='gable')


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
    K.crest(v, .35, .32) if K.g('ornament', 'crest') else K.cornice(v, H + .3, .18, .5) if not ch else K.crest(v, .4, .3)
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
    K.cls = 'hall'; K.support['deck'] = {'span': 'brick_or_stone_dome'}


@form('kiosk', 'an open pavilion: posts, arches, a wide eave and a dome or a tent roof')
def _kiosk(K, w, n, u):
    W = min(w); y = K.g('structure', 'platform', .6); A = K.arcade(W)[0]; eight = K.g('structure', 'eight'); P = ngon(8, W / 2 / math.cos(math.pi / 8), 22.5) if eight else rect(W, W); s0 = max(.5, K.g('structure', 'post_m', .3)); N = len(P); L = side(P, 0)[3]; h = A['h']; sp = h * .68; F = P if not eight else ngon(8, (W / 2 + 1.0) / math.cos(math.pi / 8), 22.5)
    if eight: K.add('platform', 'slab', 'paving', path=F, at=[0, y, 0], thick_m=y + .3, rim=('trim', 'course') if y + .3 < 1.1 else 'foot', bottom=False, rests_on=['ground'], role='foot')
    else: K.add('platform', 'slab', 'paving', size_m=[W + 1.8, W + 1.8], at=[0, y, 0], thick_m=y + .3, rim=('trim', 'course'), bottom=False, rests_on=['ground'], role='foot')
    K.add('stairs', 'stairs', 'trim', 'step', rise_m=y, width_m=2.0, step_m=[.2, .33], at=[0, 0, W / 2 + (1.0 if eight else .9) + max(1, int(round(y / .2))) * .33 + .03], side=('trim', 'course'), riser=('trim', 'course')); q = .2
    n2 = 1 if L < 3.6 else 2 if eight else 3 if L > 6 else 1; pts = []
    for i in range(N): b = P[i]; r = math.hypot(*b); pts.append([b[0] * (r - q * 1.41 * (1 if not eight else .77)) / r, y, b[1] * (r - q * 1.41 * (1 if not eight else .77)) / r])
    if n2 > 1:
        for i in range(N): pts += [on_side(P, i, L * j / n2, y, -q) for j in range(1, n2)]
    K.add('posts', 'post', A.get('of', 'trim'), 'course' if A.get('of', 'trim') == 'trim' else 'post', points=pts, size_m=s0, sides=8, height_m=sp, base='bell', base_m=.25, capital='flower', capital_m=.28, rests_on=['platform']); top = K.g('structure', 'spandrel', .45); hh = h - sp; ops = []
    c0 = .5
    for i in range(N):
        a = (L - 2 * c0 - (n2 - 1) * .4) / n2
        for j in range(n2): ops.append({'id': 'arch', 'side': i, 'at_m': c0 + j * (a + .4), 'size_m': [a, hh], 'head': A['head'], 'rise_m': min(hh - .02, a * (A.get('rise') or .5)), 'foils': A.get('foils', 7), 'arc': 6, 'socket': 'arch'})
    v = K.add('arcade', 'wall', 'wall', path=P, at=[0, y + sp, 0], height_m=hh + top, thick_m=.4, bottom=True, openings=ops, rests_on=['posts'], reveal='wall'); yy = y + sp + hh + top
    if K.g('ornament', 'band'): K.add('band', 'profile', 'band', over=v, section=[[.0, hh + top - .4], [.04, hh + top - .37], [.04, hh + top - .1], [0, hh + top - .07]])
    if K.g('roof', 'tent'): K.add('roof', 'roof', 'roof', type='cone', over=v, pitch_deg=K.pitch(), eave_m=K.g('roof', 'eave', .7), thick_m=.14, curve_deg=K.g('roof', 'curve'), curl_m=None, edge=K.edge(), node='roof', under='full', **({} if eight else {'type': 'hip'})) if eight else K.roof(over=v, kind='hip'); K.finial(0, yy + math.tan(math.radians(K.pitch())) * W / 2, 0, .8, .14, 'roof', 'roof')
    else:
        r = (W / 2) * K.g('roof', 'r_open', .8); e = K.g('roof', 'eave', .6); K.add('eave', 'slab', 'trim', 'cap', path=[[p[0] * (1 + 2 * e / W), p[1] * (1 + 2 * e / W)] for p in P], at=[0, yy + .3, 0], thick_m=.32, holes=[ngon(16, r - .3)], bottom=True, rim=('trim', 'edge'), node='roof', rests_on=[v], role='floor'); K.support['eave'] = {'overhang': 'stone_bracket'}; K.dome(0, 0, yy + .28, r, on='eave', sides=16, drum=.45, tip=True)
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
    K.add('ceiling', 'slab', 'boards', path=rect(X[-1] - X[0] + .1, zz - d * .8), at=[0, y + h + .3, 0], thick_m=.3, bottom=True, node='roof', rests_on=[v, 'cella'], role='roof')
    if K.g('roof', 'type') == 'flat': K.add('roof', 'roof', 'roof', type='flat', over=v, eave_m=.35, thick_m=.3, node='roof', edge=('trim', 'edge'))
    else:
        K.support['roof'] = {'span': 'queen_post_truss' if W <= 12 else 'composite_truss'}; K.roof(over=v, ridge='z', gable='wall', eave_m=.3, verge_m=.28); pk = math.tan(math.radians(K.pitch())) * W / 2
        for s in (-1, 1): K.add('leaf_tip', 'post', 'trim', 'course', at=[0, y + h + eh + pk + .1, s * (zz / 2 + .1)], size_m=.3, height_m=.7, top=.3, sides=6, node='roof', rests_on=['roof'], role='trim') if K.g('small', 'tips') else None
    if K.g('small', 'pylon'): pylon(K, W, D, y, h)
    K.cls = 'hall'


def pylon(K, W, D, y, h):
    """two battered towers before the hall, a gate between them"""
    H = h * 1.7 + y; a = W * .42; t = 2.0; z = D / 2 + 2.6
    for s in (-1, 1): p = rect(a, t * 1.5, s * (a / 2 + 1.25), z); v = K.add('pylon', 'wall', 'wall', path=p, height_m=H, thick_m=.75, top_thick_m=.35, foot_m=-.4, openings=[]); K.add('pylon_top', 'slab', 'paving', inside=v, level_m=H - .03, thick_m=.3, bottom=True); K.add('pylon_roll', 'profile', 'trim', 'cap', over=v, section=[[-.42, H - .6], [-.32, H - .6], [-.05, H + .1], [-.05, H + .25], [-.6, H + .25]])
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
    r = min(w) / 2; S = K.storey(3.0); H = .3 + n * S; sq = K.g('structure', 'sides', 12); head = K.g('structure', 'head', 1.35); wv = K.window(); f = K.door_size(); t = min(.8, r * .34); tp = K.g('structure', 'taper', .82); tp = tp if r > 2.8 else max(tp, .88); t = min(.7, r * .28); q = {12: 4, 16: 5, 10: 3}.get(sq, 3); f_ = sq // q; spots = [360.0 / sq * f_ * k for k in ((0, 2, 1, 3) if q == 4 else (0, 2, 4, 1, 3) if q == 5 else (0, 1, 2))]
    ops = [{'id': 'door', 'at_deg': 90, 'size_m': K.settings.door([1.3, 2.35]), 'sill_m': .25, 'head': f['head'], 'arc': 4}] + [{'id': 'win', 'at_deg': round((90 + spots[i % len(spots)]) % 360, 2), 'size_m': [min(.8, wv['size'][0]), min(1.4, wv['size'][1])], 'sill_m': .3 + S * i + 1.0, 'head': wv['head'], 'arc': 4} for i in range(1, min(n, len(spots)))]
    r1 = r * tp; v = K.add('shaft', 'wall', 'wall', round_m=r, sides=sq, height_m=H, thick_m=t + (r - r1), top_thick_m=t, foot_m=-.5, inside='inside', openings=ops); K.add('floor', 'slab', 'paving', inside=v, level_m=.25); K.footing(v, .6); K.add('ring', 'frame', 'trim', 'ledge', of=v, opening='door', width_m=.22, out_m=.07); K.add('panes', 'leaf', 'pane', of=v, opening='win', back_m=.2, edges=False) if n > 1 else None
    if K.g('ornament', 'string'): [K.add('string', 'profile', 'trim', 'cap', over=v, section=[[-(r - r1) * y / H - .06, y - .15], [-(r - r1) * y / H + .08, y], [-(r - r1) * y / H + .08, y + .16], [-(r - r1) * y / H - .06, y + .24]]) for y in (H * .34, H * .67)]
    for i in range(1, n): K.add('storey', 'slab', 'boards', round_m=r - (r - r1) * (S * i / H) - t * .8 - (r - r1) * (1 - S * i / H) + .04, sides=sq, at=[0, .25 + S * i, 0], thick_m=.2, node='upper', bottom=True, rests_on=[v])
    y = H
    if head > 1.05:
        r2 = r1 * head; K.add('flare', 'profile', 'trim', 'step', round_m=r1, sides=sq, closed=True, section=[[-.25, H - .9], [.0, H - .9], [r2 - r1 + .02, H - .1], [r2 - r1 + .02, H + .12], [-.4, H + .12]], role='wall', rests_on=[v]); K.support['flare'] = {'overhang': 'corbel'}; h = K.g('structure', 'head_h', 2.7); o2 = [{'id': 'win', 'at_deg': 360.0 * i / 6 + 30, 'size_m': [min(1.0, wv['size'][0] * 1.1), min(h - .9, 1.6)], 'sill_m': .7, 'head': wv['head'], 'arc': 4} for i in range(6)]
        K.add('head_floor', 'slab', 'boards', round_m=r2 - .1, sides=sq, at=[0, H + .14, 0], thick_m=.2, node='upper', bottom=True, rests_on=[v], role='floor')
        hd = K.add('head', 'wall', 'upper', round_m=r2, sides=sq, at=[0, H + .1, 0], height_m=h, thick_m=.3, inside='inside', openings=o2, node='upper', rests_on=['flare', v], bottom=False); K.add('head_panes', 'leaf', 'pane', of=hd, back_m=.12, edges=False, node='upper'); y = H + .1 + h; last, rr = hd, r2
    else: last, rr = v, r1; K.cornice(v, H, .2, .4)
    if K.g('ornament', 'crest'): crown_of(K, last, y - (H + .1 if last != v else 0)) if last == v else None
    hat = K.g('small', 'hat', 60); lant = K.g('small', 'lantern')
    if lant: K.add('gallery', 'slab', 'trim', 'ledge', round_m=rr + .55, sides=sq, at=[0, y + .12, 0], thick_m=.42, bottom=True, rests_on=[last], node='roof', role='floor'); a = K.add('lantern', 'wall', 'pane', round_m=rr * .62, sides=8, at=[0, y + .1, 0], height_m=1.7, thick_m=.14, node='roof', rests_on=['gallery'], role='panel', bottom=True); K.add('hat', 'roof', 'dome', type='dome', at=[0, y + 1.78, 0], radius_m=rr * .7, sides=10, height_m=rr * .55, eave_m=.1, thick_m=.1, node='roof', rests_on=[a], under='full'); K.finial(0, y + 1.75 + rr * .55, 0, .8, .09, 'roof', 'hat')
    else: K.add('hat', 'roof', 'hat', type='cone', over=last, pitch_deg=hat, eave_m=K.g('roof', 'eave', .4), thick_m=.12, skirt_m=.6, skirt_deg=40, curve_deg=0, node='roof', under='full', edge=K.edge()); K.finial(0, y + (rr - .6) * math.tan(math.radians(hat)) + .5, 0, 1.0, .1, 'roof', 'hat')
    K.cls = 'tower'


# ------------------------------------------------------------------ long low modern houses
@form('modern', 'flat or barely sloping planes on thin posts, whole walls of glass, one heavy chimney or core')
def _modern(K, w, n, u):
    # the carport is a frame of its own, posts, beam and ties into the wall: roof off, it still stands for something
    W, D = w; S = K.storey(3.0); lv = .15; bw = K.g('structure', 'bay', 2.4); nx = max(3, int(round(W / bw))); X = [-W / 2 + W * i / nx for i in range(nx + 1)]; t = .24; e = K.g('roof', 'eave', 1.2); flat = K.g('roof', 'type') == 'flat'; sol = max(1, int(round(nx * K.g('openings', 'solid', .34)))); y = lv; id_ = None
    K.add('pad', 'slab', 'paving', size_m=[W + 2 * e * .8, D + 2 * e * .8], at=[0, lv - .012, 0], thick_m=.4, bottom=False, rests_on=['ground'], role='floor', rim='paving')
    for i in range(n):
        dx = K.g('structure', 'shift', 0) * (i % 2); node = 'upper' if i else None; P = rect(W, D, dx, dx * .3); ops = []; g = lambda s, a, b, sill=.0, top=.32: ops.append({'id': 'glass', 'side': s, 'at_m': a, 'size_m': [b - a, S - top - sill], 'sill_m': sill})
        for k in range(nx):
            a = W * k / nx + .09 + (.24 if k == 0 else 0); b = W * (k + 1) / nx - .09 - (.24 if k == nx - 1 else 0)
            if k < sol and i == 0: continue
            if k == sol and i == 0: ops.append({'id': 'door', 'side': 2, 'at_m': (a + b) / 2 - .7, 'size_m': K.settings.door([1.4, 2.4]), 'sill_m': .0}); continue
            g(2, a, b)
        for k in range(nx):
            a = W * k / nx + .09 + (.24 if k == 0 else 0); b = W * (k + 1) / nx - .09 - (.24 if k == nx - 1 else 0)
            if k >= nx - sol or K.g('openings', 'back', True) is False: g(0, a + .2, b - .2, 1.7, .4) if k % 2 == 0 else None
            else: g(0, a, b)
        g(1 if K.seed % 2 else 3, .35, D * .55)
        v = K.add('walls', 'wall', 'wall', path=P, at=[0, y, 0], height_m=S, thick_m=t, inside='inside', openings=ops, node=node, foot_m=-.08, rests_on=['pad'] if i == 0 else [K.last('slab')], bottom=False, reveal=('timber', 'board')); K.add('glass', 'leaf', 'pane', of=v, opening='glass', back_m=.12, edges=False, node=node, panes=[1, 1] if K.stuff_of('pane') in ('window', 'clear') else None); K.dress(v, [o for o in ops if o['id'] == 'door'], node, P, y, t); K.add('boards', 'slab', 'floor', inside=v, level_m=.02, thick_m=.06, node=node, rests_on=['pad'] if i == 0 else [K.last('slab')], bottom=False); y += S
        if i < n - 1: K.add('slab', 'slab', 'upper', size_m=[W + .9 + abs(K.g('structure', 'shift', 0)) * 2, D + 1.4], at=[0, y + .28, 0], thick_m=.28, node='upper', bottom=True, rests_on=[v], role='floor', rim='upper'); y += .28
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
    if car: K.add('carbeam', 'beam', 'timber', 'post', **{'from': [cx - .1, y - .13, -D / 2 - .3], 'to': [cx - .1, y - .13, D / 2 + .3]}, size_m=[.16, .24], rests_on=['carport']); [K.add('cartie', 'beam', 'timber', 'post', **{'from': [W / 2 - .2, y - .13, z], 'to': [cx - .1, y - .13, z]}, size_m=[.14, .28], rests_on=[K.last('carbeam'), v]) for z in (-D / 2 + .15, 0, D / 2 - .15)]; K.add('drive', 'slab', 'paving', size_m=[car + e, D + .6], at=[W / 2 + e * .8 + (car + e) / 2 - .02, .1, 0], thick_m=.35, bottom=False, rests_on=['ground'], role='floor')
    if K.g('small', 'chimney'):                              # a broad breast in the front wall, its fireplace toward the room
        cw, cd = K.g('small', 'chimney_size', [2.2, .9]); cx_, cz_ = W / 2 - W * sol / nx * .5, D / 2 - .1; top = y + .03 + (1.47 if flat else 1.87); K.add('stack', 'wall', K.g('small', 'chimney_of', 'foot'), path=rect(cw, cd, cx_, cz_), height_m=y + .03, thick_m=.28, foot_m=-.3, openings=[{'id': 'fire', 'side': 0, 'at_m': cw / 2 - .6, 'size_m': [1.2, .75], 'sill_m': lv + .3, 'socket': 'hearth'}])
        K.hearth('S', [cx_, lv + .02, cz_ - cd / 2], cw, ('stack', cx_, cz_, cw, cd, top), True); K.add('stack_up', 'wall', K.g('small', 'chimney_of', 'foot'), over=K.last('stack'), thick_m=.28, height_m=1.47 if flat else 1.87, node='roof')
    c = {'material': 'reinforced_concrete'}; K.support['slab*'] = dict(c, overhang='beam_cantilever'); K.support['walls*'] = c if n > 1 else {'material': 'softwood'}
    K.cls = 'house' if n == 1 or W * D * n < 220 else 'hall'; K.support['roof'] = {'overhang': 'beam_cantilever', 'span': 'laminated_beam'}


# ------------------------------------------------------------------ terraces
@form('stepped', 'solid terraces that step back, a stair up the front, a room on top', solid=True)
def _stepped(K, w, n, u):
    W, D = w; h = K.g('structure', 'tier', 1.6); inn = K.g('structure', 'inset', 1.5); y = 0.0; bat = K.g('structure', 'batter', .3); on = 'ground'; W0, D0 = W, D
    for i in range(n):
        P = rect(W, D); v = K.add('tier', 'wall', 'wall', path=P, at=[0, y, 0], height_m=h, thick_m=min(W, D) / 2 - .1, top_thick_m=min(W, D) / 2 - .1 - bat, foot_m=-.4 if i == 0 else 0, openings=[], rests_on=[on], bottom=False if i else None); K.add('terrace', 'slab', 'paving', path=inset(P, bat + .5), at=[0, y + h + .03, 0], thick_m=.2, bottom=False, rests_on=[v], role='floor'); on = K.last('terrace')
        if K.g('ornament', 'panels'): K.add('mould', 'profile', 'trim', 'cap', over=v, section=[[-bat * .62, h * .62], [-bat * .62 + .16, h * .66], [-bat + .16, h - .03], [-bat - .05, h - .03]])
        y += h; W, D = W - 2 * inn, D - 2 * inn
        if min(W, D) < 3.5: raise BuildError('size: %d terraces need a wider foot' % n)
    s = y / (n * inn); st = max(.2, min(.3, .3)); m = int(round(y / .27)); run = (n - 1) * inn + bat; run = max(run, y / 1.15); w2 = K.g('structure', 'stair_w', 2.8); z = D / 2 + inn + run; K.add('stairs', 'stairs', 'trim', 'step', rise_m=y, width_m=w2, step_m=[y / m, run / m], at=[0, 0, z + .0], side='wall', riser=('trim', 'course'))
    for q in (-1, 1): K.add('cheek', 'beam', 'trim', 'course', **{'from': [q * (w2 / 2 + .17), -.1, z + .1], 'to': [q * (w2 / 2 + .17), y + .1, D / 2 + inn]}, size_m=[.42, .55], role='stair', rests_on=['tier', 'ground', 'stairs'])
    sh = K.g('small', 'shrine', {}); W, D = W * .8, D * .7; H = sh.get('h', 3.0); P = rect(W, D, 0, -.3); ops = [{'id': 'door', 'side': 2, 'at_m': W / 2 - .75, 'size_m': [1.5, 2.2], 'sill_m': 0, 'head': K.door_size()['head']}]
    v = K.add('room', 'wall', 'upper', path=P, at=[0, y, 0], height_m=H, thick_m=.5, inside='inside', openings=ops, rests_on=[on], bottom=False); K.dress(v, ops, None, P, y, .5)
    if K.g('roof', 'type') == 'flat': K.add('lid', 'roof', 'roof', type='flat', over=v, eave_m=.12, thick_m=.35, node='roof', edge=('trim', 'edge')); K.cornice(v, H * .74, .16, .28, root=.06)
    else: K.roof(over=v)
    if sh.get('comb'): K.add('comb', 'wall', 'upper', path=rect(W * .7, .7, 0, -.3), at=[0, y + H + .34, 0], height_m=sh['comb'], thick_m=.3, node='roof', rests_on=['lid'], openings=[{'id': 'eye', 'side': q, 'count': 2, 'size_m': [.45, .7], 'sill_m': .5} for q in (0, 2)], bottom=False)
    K.cls = 'hall'


# ------------------------------------------------------------------ invented peoples
@form('pods', 'round rooms of different heights that lean on each other, tall pointed openings, bell-shaped leaf roofs')
def _pods(K, w, n, u):
    r = min(w) / 2; S = K.storey(3.3); wv = K.window(); a = [(0, 0, r, n, None)] + [(r * 1.28, r * .5, r * .56, max(1, n - 1), 1), (-r * 1.2, -r * .55, r * .5, n + 1 if n < 3 else n, 2)][:2 if K.wealth > 2 else 1]; f = K.door_size(); A = K.arcade(5)[0]
    for i, (x, z, q, m, _) in enumerate(a):
        H = .3 + m * S * (1.0 if i != 2 else .95); away = math.degrees(math.atan2(z, x)) if i else 90; ops = [] if i else [{'id': 'door', 'at_deg': 90, 'size_m': K.settings.door([1.5, 2.75]), 'sill_m': .3, 'head': f['head'], 'arc': 6}]
        for lv in range(m):
            ww = min(wv['size'][0], q * .42 if q > 2.6 else q * .3)
            for k in (range(6) if i == 0 else (0, 2) if lv % 2 else (1,)):
                d = 90 + 60 * k if i == 0 else away + 62 * (k - 1)
                if i == 0 and (k == 0 and lv == 0 or lv < 2 and any(abs((d - math.degrees(math.atan2(b[1], b[0])) + 180) % 360 - 180) < 40 for b in a[1:])): continue
                ops.append({'id': 'win', 'at_deg': d % 360, 'size_m': [ww, min(wv['size'][1], S - 1.1 if K.settings.up == 1 else min(S - 1.1, H - .4 - lv * S - .75 * K.settings.up))], 'sill_m': .3 + lv * S + .75 * K.settings.up, 'head': wv['head'], 'arc': 6})
        v = K.add('pod', 'wall', 'wall', round_m=q, sides=16 if i == 0 else 12, height_m=H, thick_m=.4, top_thick_m=.28, foot_m=-.4, at=[x, 0, z], inside='inside', openings=ops, role=None if i == 0 else 'body'); K.add('pod_floor', 'slab', 'floor', inside=v, level_m=.3); K.add('pod_panes', 'leaf', 'pane', of=v, opening='win', back_m=.16, edges=False)
        K.add('pod_foot', 'profile', 'trim', 'step', over=v, section=[[.5, -.3], [.3, .12], [.12, .5], [-.02, 1.0]], gaps=True, role='foot', rests_on=['ground']) ; K.add('pod_frames', 'frame', 'trim', 'ledge', of=v, width_m=.15, out_m=.06, lip_m=.03, in_m=.06) if i == 0 else None
        if q > 4.2 and m > 1: [middle(K, 2 * q - .5, 6.0, x, z, .3 + S * lv, S - .2, 'pod_floor' if not lv else K.last('girder'), 'upper' if lv else None) for lv in range(m - 1)]
        elif q > 3 and m > 1: K.add('heart_post', 'post', 'trim', 'course', at=[x, .3, z], size_m=.5, sides=8, height_m=S * (m - 1) - .1, rests_on=['pod_floor'])
        for lv in range(1, m): K.add('storey', 'slab', 'boards', inside=v, level_m=.3 + S * lv, thick_m=.2, node='upper', bottom=True)
        K.add('leaf_eave', 'profile', 'trim', 'cap', over=v, section=[[-.14, H - .5], [.1, H - .3], [.28, H - .02], [-.1, H - .02]])
        hh = q * K.g('roof', 'height', 2.1) * (1.0 if i else .92); K.add('roof', 'roof', 'roof', type='bell', over=v, height_m=hh, eave_m=K.g('roof', 'eave', .8), thick_m=.14, node='roof', under='full', edge=('trim', 'edge')); K.finial(x, H + hh, z, 1.5 if i == 0 else 1.0, .12, 'roof', K.last('roof'))
    if n > 1:                                                # a gallery on slender posts, in threes, round the front
        y = .3 + S; R = r + 1.5; g = 8; pts = [[R * .92 * math.cos(math.radians(d)), 0, R * .92 * math.sin(math.radians(d))] for d in range(10, 171, 32)]; pts = [p for p in pts if abs(p[0]) > .9]
        out = [[R * math.cos(math.radians(d)), R * math.sin(math.radians(d))] for d in range(0, 181, 15)] + [[-r * .8, 0], [r * .8, 0]]; inn = [[(r - .2) * math.cos(math.radians(d)), (r - .2) * math.sin(math.radians(d))] for d in range(180, -1, -15)]
        K.add('gallery', 'slab', 'floor', path=out[:13] + inn, at=[0, y - .014, 0], thick_m=.2, rim=('trim', 'ledge'), bottom=True, rests_on=['pod', 'gallery_posts'], role='floor', node='upper'); K.add('gallery_posts', 'post', 'trim', 'course', points=pts, size_m=.34, sides=6, height_m=y - .2, top=.85, capital='bud', capital_m=.5, base='none', rests_on=['ground']); fix_order(K, 'gallery', 'gallery_posts')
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
    vz = -D / 2 + t + 1.15; stacks = K.g('small', 'chimney') not in (None, 'none')
    for sx in (-1, 1):
        for i in range(nb + 1):
            z = max(-D / 2 + .5, min(D / 2 - .5, -D / 2 + bw * i))
            if stacks and abs(z - vz) < 1.3 and i: continue        # the stack props the wall there
            K.add('pier', 'buttress', 'wall', type='stepped', steps=3, height_m=H * .86, out_m=1.0, width_m=1.0, at=[sx * (W / 2 - .04), 0, z], rot_deg=[0, 90 * sx, 0], sink_m=.4)
    px = W * .22; m = max(2, nb); K.add('pillars', 'post', 'trim', 'course', points=[[s * px, .3, -D / 2 + t + .8 + (D - 2 * t - 1.6) * i / (m - 1.0)] for i in range(m) for s in (-1, 1)], size_m=.85, sides=8, height_m=H + math.tan(math.radians(K.pitch())) * (W / 2 - px) - .55 - .3, base='step', base_m=.4, capital='block', capital_m=.5, rests_on=['floor'], closed='top')
    for s in (-1, 1): K.add('purlin', 'beam', 'trim', 'course', **{'from': [s * px, H + math.tan(math.radians(K.pitch())) * (W / 2 - px) - .32, -D / 2 + .3], 'to': [s * px, H + math.tan(math.radians(K.pitch())) * (W / 2 - px) - .32, D / 2 - .3]}, size_m=[.5, .45], node='roof', rests_on=['pillars', v])
    K.roof(over=v, ridge='z', gable='wall', ends=['gable', 'gable']); pk = H + math.tan(math.radians(K.pitch())) * W / 2
    K.add('spine', 'beam', 'trim', 'course', **{'from': [0, pk + .3, -D / 2 - .5], 'to': [0, pk + .3, D / 2 + .5]}, size_m=[.55, .5], node='roof', rests_on=['roof'], role='trim')
    if stacks:
        for s in (-1, 1): K.hearth('W' if s < 0 else 'E', [s * (W / 2 - t), .3, vz], 2.0, ('vent' if s < 0 else 'vent2', s * (W / 2 - .3), vz, 1.5, 1.5, pk + .9))
        for s in (-1, 1): a = K.add('vent', 'wall', 'wall', path=rect(1.5, 1.5, s * (W / 2 - .3), vz), height_m=pk + .9, thick_m=.4, top_thick_m=.3, foot_m=-.4); K.add('vent_cap', 'profile', 'trim', 'course', over=a, section=[[-.12, pk + .3], [.16, pk + .45], [.16, pk + .95], [-.2, pk + .95]])
    K.cls = 'hall'


@form('bridge', 'arches over water, a deck to walk on, parapets', solid=True)
def _bridge(K, w, n, u):
    L, T = w; A = dict({'head': 'round'}, **K.g('openings', 'arcade', {})); m = 3 if L > 11 else 1; pier = 1.1; end = 1.4; sp = (L - 2 * end - (m - 1) * pier) / (m + (.35 if m > 1 else 0)); K.add('body', 'arch', 'wall', spans=m, span_m=sp, middle=1.35 if m > 1 else 1, clear_m=max(1.5, sp * .55), height_m=max(2.1, sp * .55 + .6), hump_m=.7, pier_m=pier, end_m=end, thick_m=T, parapet_m=[.75, .3], foot_m=-1.0, at=[-L / 2, 0, T / 2], arc=8, head=A['head'], top_material='paving', coping=('trim', 'cap'), reveal='wall'); K.add('stones', 'frame', 'trim', 'ledge', of='body', head_only=True, width_m=.22, lip_m=.02, out_m=.06, in_m=.1); K.cls = 'bridge'

"""Common things that are not furniture, asked for in furniture's words: {"furnish": "barrel", "style": "fantasy_tavern", "form": "tub", "wear": 0.5}. Standard library only; obj_furniture.py reads the request.
Each is a function of a Kit: its wood and metal are the style's, so a cask stands with the bench beside it. "lp furnish --types" lists them.

  store     barrel  crate  sack  pot  basket  bucket  bottle  mug  books                       kind prop (what lies in a hand: item)
  work      tool  ladder  anvil  cart
  show      sign  banner  statue  fountain  well  brazier
  loot      coins  gem  ring  potion  key  scroll  sword  dagger  axe  mace  hammer  spear  staff  bow  shield          kind item; the set "loot" has one of most

WHAT IS CARRIED LIES as it would lie on the ground, its middle at the pivot, and keeps the "grip" mark of its hilt. What stands is on its foot. Loot is drawn half as large again as real, or it is lost from the game's camera."""
import math

from lowpoly.obj_furniture import ABOUT, FORMS, KIND, LEND, MAKE, SETS, TYPES

TAU = math.tau; LIE = [0, 90, 90]                                          # a thing made upright laid along X, its head to the left


def thing(name, kind, cls, about, forms=None, look=None, **sizes):
    def on(fn):
        TYPES[name] = dict(sizes, **({'form': forms[0]} if forms else {}), **({'look': look} if look else {})); KIND[name] = (kind, cls); ABOUT[name] = about; MAKE[name] = lambda K: (setattr(K, 'klass', cls or ''), fn(K, K.S.get('form')))
        if forms: FORMS[name] = forms
        return fn
    return on


def _lay(K, id, shape, mat, y=0.0, c=0.0, t=.02, **k): return K.add(id, shape, mat, (c - y, t, 0), rot_deg=LIE, **k)          # y: where its pivot is on the upright thing; c: half its length, so that the pivot is the middle


def _shaft(K, L, r, mat='timber', c=0.0, t=.02, id='shaft', sides=5, **k): return K.add(id, 'bent_rod', mat, points=[[c, t, 0], [c - L, t, 0]], size_m=[2 * r, 2 * r], section='round', sides=sides, role='body', **k)


# ------------------------------------------------------------------ to keep things in
@thing('barrel', 'prop', 'barrel', 'staves and hoops: a cask, a keg on its side in a cradle, a wash tub', ('cask', 'keg', 'tub'), height_m=.92, width_m=.70)
def _barrel(K, f):
    h, w = K.S['height_m'], K.S['width_m']; hoop = 'metal' if K.style['name'] != 'tavern_1300' else 'straw'
    if f == 'cask': K.add('cask', 'stave_round', 'timber', height_m=h, radius_m=w / 2, hoop=K.mat(hoop), hoops=[.12, .30, .70, .88], hoop_m=.05); return
    if f == 'tub': K.add('tub', 'stave_round', 'timber', height_m=h * .55, radius_m=w * .56, sides=9, foot=.86, belly=1, open=True, hoop=K.mat(hoop), hoops=[.22, .78], hoop_m=.045, fill=K.mat('water'), fill_at=.72); return
    L, r = h * .8, w * .40; K.klass = ''; K.add('keg', 'stave_round', 'timber', (0, r + .10, -L / 2), rot_deg=[90, 0, 0], height_m=L, radius_m=r, sides=8, hoop=K.mat(hoop), hoops=[.16, .84], hoop_m=.05, rests_on=None)
    for i, z in enumerate((-.28, .28)): K.add('cradle_%d' % i, 'plate', 'timber', (0, 0, z * L), outline='points', points=[[-r, 0], [r, 0], [r, .20], [r * .62, .15], [0, .115], [-r * .62, .15], [-r, .20]], thick_m=.06, role='foot')
    K.add('tap', 'turned', 'brass', (0, r * .52 + .10, L / 2 - .06), rot_deg=[90, 0, 0], turns=[['cylinder', 1, .6], ['cylinder', .4, 1]], height_m=.14, radius_m=.022, sides=6, role='trim')


@thing('crate', 'prop', 'crate', 'boards and battens; open, with straw in it', ('plain', 'braced', 'open'), width_m=.70, depth_m=.55, height_m=.50)
def _crate(K, f):
    w, d, h = (K.S[k] for k in ('width_m', 'depth_m', 'height_m')); K.add('crate', 'crate' if f != 'open' else 'open_box', 'timber', **({'size_m': [w, h, d], 'batten_m': min(.075, h * .2), 'brace': f == 'braced'} if f != 'open' else {'size_m': [w, h, d], 'wall_m': .032, 'fill': K.mat('straw'), 'fill_at': .72}))
    if f == 'open': [K.board('batten_%d' % i, (-w / 2 - .012, y * h, s * d / 2 - .012), (w / 2 + .012, y * h + .06, s * d / 2 + .012), 'timber', role='trim') for i, (y, s) in enumerate(((.12, 1), (.72, 1), (.12, -1), (.72, -1)))]


@thing('sack', 'prop', None, 'a bag: tied and standing, open with grain in it, lying, or a heap of three', ('stand', 'open', 'lie', 'heap'), width_m=.46, height_m=.62)
def _sack(K, f):
    w, h = K.S['width_m'], K.S['height_m']; one = lambda id, form, at=(0, 0, 0), r=0, s=1.0, **k: K.add(id, 'sack', 'canvas', at, rot_deg=[0, r, 0] if r else None, form=form, size_m=[w * s, h * s], tie=K.mat('rope') if form in ('stand', 'lie') else None, fill=K.mat('grain') if form == 'open' else None, **k)
    if f != 'heap': one('sack', f); return
    one('sack_1', 'lie', (0, 0, .02), 8); one('sack_2', 'lie', (.04, 0, -w * .82), -14, .95); one('sack_3', 'stand', (-h * .62, 0, -.10), 30, .9)


@thing('pot', 'prop', 'vessel', 'clay: a jar, an urn with two handles, a cooking pot, a jug, a lidded jar', ('jar', 'urn', 'pot', 'jug', 'lidded'), width_m=.42, height_m=.52)
def _pot(K, f):
    w, h = K.S['width_m'], K.S['height_m']; ear = lambda id, s, y0, y1, x0, x1, out: K.rod(id, [(s * x0, y0, 0), (s * out, y0 + .02, 0), (s * out, y1 + .01, 0), (s * x1, y1, 0)], (w * .10, w * .075), 'clay', bend=w * .10, rings=1, section='round', sides=5, up=(0, 0, 1), cap='none', cap_foot='none', role='trim')
    if f == 'jug': h *= .72; w *= .72; K.add('jug', 'vessel', 'clay', form='profile', profile=[[.66, 0], [.96, .18], [1, .36], [.84, .58], [.50, .78], [.46, .88], [.60, 1]], size_m=[w, h], sides=9, wall_m=.02, depth=.4, lumps=.02); ear('handle', 1, h * .42, h * .90, w * .46, w * .24, w * .66); return
    if f == 'lidded': K.add('jar', 'vessel', 'clay', form='jar', size_m=[w, h * .9], sides=8, wall_m=.03, depth=.2, lumps=.02); K.add('lid', 'turned', 'clay', (0, h * .895, 0), turns=[['taper', .4, 1, .7], ['taper', .2, .7, .22], ['ball', .4, .34]], height_m=h * .14, radius_m=w * .33, sides=8, role='top'); return
    K.add('pot', 'vessel', 'clay' if f != 'pot' else 'iron', form=f, size_m=[w, h if f != 'pot' else h * .72], sides=9 if f == 'jar' else 8, wall_m=.026, depth=.6, lumps=.025)
    if f == 'urn': [ear('handle_%d' % s, s, h * .56, h * .90, w * .46, w * .24, w * .60) for s in (1, -1)]
    if f == 'pot': y = h * .72; K.rod('bail', [(-w * .44, y * .94, 0), (-w * .40, y * 1.30, 0), (0, y * 1.5, 0), (w * .40, y * 1.30, 0), (w * .44, y * .94, 0)], (.02, .02), 'iron', bend=.05, rings=1, section='round', sides=4, up=(0, 0, 1), cap='none', cap_foot='none', role='trim')


@thing('basket', 'prop', 'vessel', 'woven: low with a hoop handle, tall for the back, a flat tray', ('hoop', 'tall', 'tray'), width_m=.46, height_m=.26)
def _basket(K, f):
    w, h = K.S['width_m'], K.S['height_m'] * {'hoop': 1, 'tall': 2.4, 'tray': .45}[f]; w *= {'hoop': 1, 'tall': .95, 'tray': 1.25}[f]; K.add('basket', 'vessel', 'wicker', form='profile', profile=[[.76, 0], [.90, .45], [.96, .86], [1, 1]] if f != 'tall' else [[.62, 0], [.78, .45], [.94, .92], [1, 1]], size_m=[w, h], sides=10, wall_m=.024, depth=.85, fill=K.mat('straw') if f == 'hoop' else None)
    if f == 'hoop': K.rod('handle', [(-w * .47, h * .7, 0), (-w * .42, h * 1.75, 0), (0, h * 2.1, 0), (w * .42, h * 1.75, 0), (w * .47, h * .7, 0)], (.030, .022), 'wicker', bend=.07, rings=1, section='round', sides=5, up=(0, 0, 1), cap='none', cap_foot='none', role='trim')
    if f == 'tray': [K.rod('grip_%d' % s, [(s * w * .46, h * .8, -.07), (s * w * .52, h * 1.5, -.05), (s * w * .52, h * 1.5, .05), (s * w * .46, h * .8, .07)], (.022, .022), 'wicker', section='round', sides=5, up=(1, 0, 0), cap='none', cap_foot='none', role='trim') for s in (1, -1)]


@thing('bucket', 'prop', 'barrel', 'staves, two hoops, a bail; water in it', ('water', 'empty'), width_m=.34, height_m=.42)
def _bucket(K, f): w, h = K.S['width_m'], K.S['height_m'] * .72; K.add('bucket', 'stave_round', 'timber', height_m=h, radius_m=w / 2, foot=.78, belly=1, sides=8, open=True, wall_m=.02, hoop=K.mat('metal'), hoops=[.22, .80], hoop_m=.03, fill=K.mat('water') if f == 'water' else None, fill_at=.7); K.rod('bail', [(-w * .49, h * .9, 0), (-w * .46, h * 1.24, 0), (0, h * 1.40, 0), (w * .46, h * 1.24, 0), (w * .49, h * .9, 0)], (.016, .016), 'metal', bend=.04, rings=1, section='round', sides=4, up=(0, 0, 1), cap='none', cap_foot='none', role='trim')


@thing('bottle', 'item', None, 'glass: tall, round, squat, a stone jug', ('tall', 'round', 'squat', 'jug'), width_m=.13, height_m=.34)
def _bottle(K, f): w, h = K.S['width_m'], K.S['height_m']; K.add('bottle', 'bottle', 'glass' if f != 'jug' else 'clay', form=f, size_m=[w if f in ('tall',) else w * 1.4, h if f == 'tall' else h * .72], sides=7, cork=K.mat('cork'))


@thing('mug', 'item', None, 'staved or clay, with a handle; ale to the brim', ('wood', 'clay', 'metal'), width_m=.13, height_m=.16)
def _mug(K, f): w, h = K.S['width_m'], K.S['height_m']; m = {'wood': 'timber', 'clay': 'clay', 'metal': 'metal'}[f]; K.add('mug', 'vessel', m, form='profile', profile=[[1, 0], [.92, .5], [.94, 1]] if f == 'wood' else [[.78, 0], [1, .4], [.88, 1]], size_m=[w, h], sides=8, wall_m=.012, depth=.22, fill=K.mat('pages')); K.rod('handle', [(w * .42, h * .22, 0), (w * .80, h * .28, 0), (w * .80, h * .76, 0), (w * .42, h * .82, 0)], (.024, .018), m, section='round', sides=4, up=(0, 0, 1), cap='none', cap_foot='none', role='trim')


@thing('books', 'item', None, 'one lying, a pile, a row for a shelf', ('one', 'pile', 'row'), width_m=.26)
def _books(K, f):
    w = K.S['width_m']; cover = lambda i: ('fabric', 'pillow', 'leather')[i % 3]
    for i in range({'one': 1, 'pile': 4, 'row': 7}[f]):
        t = .045 * K.rnd(.8, 1.35); h = w * K.rnd(.80, 1.0); K.x = getattr(K, 'x', 0.0); z = K.rnd(-.01, .01)
        if f == 'row': K.add('book_%d' % i, 'crate', cover(i), (K.x + t / 2 - .19, 0, z), size_m=[t - .003, h, h * .74], batten_m=0); K.add('pages_%d' % i, 'crate', 'pages', (K.x + t / 2 - .19, .004, z), size_m=[t * .62, h, h * .74 + .008], batten_m=0, role='trim', rests_on=['book_%d' % i])
        else: K.add('book_%d' % i, 'crate', 'pages', (0, K.x + .007, .004), rot_deg=[0, round(K.rnd(-24, 24), 1) if f == 'pile' else 0, 0], size_m=[h * .94, t - .014, h * .70], batten_m=0); r = K.pieces[-1]['rot_deg'][1]; a = math.radians(r); [K.add('cover_%d_%s' % (i, s), 'crate', cover(i), (0, K.x + y, 0), rot_deg=[0, r, 0], size_m=[h, .008, h * .76], batten_m=0) for s, y in (('low', 0), ('top', t - .008))]; o = h * .49; K.add('spine_%d' % i, 'crate', cover(i), (-o * math.cos(a), K.x, o * math.sin(a)), rot_deg=[0, r, 0], size_m=[.010, t, h * .76], batten_m=0)
        K.x += t


# ------------------------------------------------------------------ to work with
@thing('tool', 'item', 'one_hand', 'lies as dropped: hammer, axe, pick, shovel, fork, broom, tongs', ('hammer', 'axe', 'pick', 'shovel', 'fork', 'broom', 'tongs'), length_m=None)
def _tool(K, f):
    L = K.S['length_m'] or {'hammer': .42, 'axe': .80, 'pick': .95, 'shovel': 1.25, 'fork': 1.45, 'broom': 1.35, 'tongs': .60}[f]; c = L / 2; K.S['length_m'] = L; r = .020 if L < .6 else .021
    if f == 'tongs': [K.rod('arm_%d' % s, [(c, .009, s * .055), (.02, .009, s * .022), (-.06, .009, -s * .024), (-c * .72, .009, -s * .060), (-c, .009, -s * .006)], (.020, .018), 'iron', section='square', bend=.03, rings=1) for s in (1, -1)]; K.add('pin', 'disc', 'iron', (-.02, .014, 0), radius_m=.022, thick_m=.012, sides=6, role='trim'); return
    _shaft(K, L if f in ('hammer', 'axe', 'pick') else L * .80, r, c=c, sides=6)
    if f in ('hammer', 'axe', 'pick'): _lay(K, 'head', 'weapon_head', 'iron', L - {'hammer': .045, 'axe': .11, 'pick': .06}[f], c, form=f, size_m={'hammer': [.10, .06], 'axe': [.17, .19], 'pick': [.28, .07]}[f], thick_m={'hammer': .055, 'axe': .045, 'pick': .045}[f]); _lay(K, 'butt', 'turned', 'timber', -.005, c, turns=[['bun', 1, 1]], height_m=.05, radius_m=r * 1.5, sides=6, role='trim'); [K.add('wrap_%d' % i, 'turned', 'leather', (c - .09 - .055 * i, .02, 0), rot_deg=LIE, turns=[['cylinder', 1, 1]], height_m=.046, radius_m=r * 1.22, sides=6, role='trim') for i in range(2)]; return
    x = c - L * .78
    if f == 'shovel': P = [(-.045, 0), (.045, 0), (.12, .03), (.125, .24), (.07, .33), (0, .36), (-.07, .33), (-.125, .24), (-.12, .03)]; K.add('blade', 'plate', 'iron', (x + .02, .012, 0), rot_deg=[0, 90, 0], outline='points', points=[[a, b] for a, b in P], thick_m=.016, lie=True, bevel_m=.006, role='body'); K.add('socket', 'turned', 'iron', (x + .10, .022, 0), rot_deg=LIE, turns=[['taper', 1, 1, 1.4]], height_m=.20, radius_m=.028, sides=6, role='trim'); K.rod('grip', [(c - .006, .022, -.07), (c - .006, .022, .07)], (.032, .032), 'timber', section='round', sides=6)
    elif f == 'fork': K.rod('yoke', [(x - .10, .02, -.11), (x - .01, .02, -.07), (x - .01, .02, .07), (x - .10, .02, .11)], (.022, .022), 'iron', section='round', sides=5, bend=.03, rings=1, cap='none', cap_foot='none'); [K.rod('tine_%d' % i, [(x - (.09 if s else .0), .02, s * .11), (x - .22, .024, s * .115), (x - .36, .012, s * .10, .004, .004)], (.020, .020), 'iron', section='round', sides=5, cap='none') for i, s in enumerate((-1, 0, 1))]
    else: K.add('bristles', 'bent_rod', 'straw', points=[[x + .05, .045, 0, .06, .06], [x - .02, .05, 0, .13, .09], [x - .26, .045, 0, .30, .085]], size_m=[.1, .08], section='round', sides=8, bend_m=0, role='body'); K.add('tie', 'turned', 'rope', (x + .02, .048, 0), rot_deg=LIE, turns=[['cylinder', 1, 1]], height_m=.05, radius_m=.066, sides=7, role='trim')


@thing('ladder', 'prop', None, 'two rails and rungs, flat on the ground or leaning against a wall 0.0 m behind its head', ('lean', 'flat'), length_m=2.6, width_m=.46)
def _ladder(K, f):
    L, w = K.S['length_m'], K.S['width_m']; a = math.radians(17); at = (lambda s, o=0: (s * math.cos(a), L * math.sin(a) - s * math.sin(a))) if f == 'lean' else (lambda s, o=0: (.03, s - L / 2)); n = max(3, int(L / .32)); K.has.add('lean')
    for i, x in enumerate((-w / 2, w / 2)): K.rod('rail_%d' % i, [(x, *at(0)), (x * .9, *at(L))], (.050, .065), 'timber', section='square', up=(0, 0, 1) if f == 'lean' else (0, 1, 0), role='beam')
    for i in range(n): s = L * (i + .7) / n; x = w / 2 * (1 - .1 * s / L); K.rod('rung_%d' % i, [(-x, *at(s)), (x, *at(s))], (.036, .036), 'timber', section='round', sides=5, cap='none', cap_foot='none')


@thing('anvil', 'prop', None, 'iron on a stump', None, width_m=.62, height_m=.78)
def _anvil(K, f):
    w, h = K.S['width_m'], K.S['height_m']; s = h - .30; K.add('stump', 'turned', 'timber', turns=[['taper', .85, 1, .92], ['cylinder', .15, .9]], height_m=s, radius_m=.26, sides=9, role='foot'); K.add('hoop', 'turned', 'iron', (0, s * .62, 0), turns=[['cylinder', 1, 1]], height_m=.05, radius_m=.262, sides=9, role='trim')
    K.rod('body', [(0, s - .005, 0, .30, .24), (0, s + .06, 0, .28, .20), (0, s + .10, 0, .14, .13), (0, s + .17, 0, .16, .14), (0, s + .20, 0, .34, .17), (0, s + .30, 0, .36, .17)], (.3, .2), 'iron', section='square', bend=0, up=(0, 0, 1), role='body'); K.rod('horn', [(-.17, s + .25, 0, .10, .15), (-.26, s + .262, 0, .075, .11), (-w * .62, s + .285, 0, .008, .012)], (.1, .1), 'iron', section='round', sides=6, bend=0, cap='none'); K.board('heel', (.17, s + .22, -.075), (w * .46, s + .30, .075), 'iron')


@thing('cart', 'prop', 'cart', 'two wheels on nodes that turn: a hand cart with shafts, or a barrow with one wheel; a load on it if asked', ('hand', 'barrow', 'loaded'), length_m=1.5, width_m=.95)
def _cart(K, f):
    L, w = K.S['length_m'], K.S['width_m']
    def wheel(id, x, r, z=0.0, t=.07): K.add(id, 'wheel', 'timber', (x, r, z), radius_m=r, width_m=t, rim_m=.07 if r > .3 else .05, spokes=6 if r > .3 else 0, sides=10, tyre=K.mat('metal'), hub_m=[.13, .17] if r > .3 else [.07, .11], node=id); K.nodes[id] = {'move': 'spin', 'pivot': [round(x, 4), round(r, 4), round(z, 4)], 'axis': [1, 0, 0]}
    if f == 'barrow':
        w *= .62; L *= .55; y = .30; wheel('wheel', 0, .20, L * .78, .06); K.add('box', 'open_box', 'timber', (0, y, 0), size_m=[w, .30, L], wall_m=.034, flare=1.12, inside=None)
        for s in (1, -1): K.rod('shaft_%d' % s, [(s * .07, .20, L * .80), (s * w * .40, y - .015, L * .42), (s * w * .46, y + .02, -L * .5), (s * w * .46, y + .16, -L * 1.12)], (.05, .055), 'timber', section='square', bend=.05, rings=1); K.rod('leg_%d' % s, [(s * w * .44, 0, -L * .40), (s * w * .44, y + .02, -L * .34)], (.05, .05), 'timber', section='square', up=(0, 0, 1))
        K.rod('axle', [(-.10, .20, L * .78), (.10, .20, L * .78)], (.035, .035), 'metal', sides=5); return
    r = .42; b = w / 2; wheel('wheel_right', b + .09, r); wheel('wheel_left', -b - .09, r); K.rod('axle', [(-b - .15, r, 0), (b + .15, r, 0)], (.075, .075), 'timber', section='square'); K.board('bed', (-b, r + .035, -L / 2), (b, r + .085, L / 2), 'timber', role='panel')
    for s in (1, -1):
        K.rod('shaft_%d' % s, [(s * b * .72, r + .012, -L * .48), (s * b * .72, r + .012, L * .5), (s * b * .62, r + .10, L * 1.02)], (.062, .070), 'timber', section='square', bend=.10, rings=1); K.board('side_low_%d' % s, (s * b - .018, r + .13, -L / 2), (s * b + .018, r + .22, L / 2), 'timber', role='panel'); K.board('side_top_%d' % s, (s * b - .018, r + .28, -L / 2), (s * b + .018, r + .37, L / 2), 'timber', role='panel')
        for i, z in enumerate((-.46, .46)): K.rod('stake_%d_%d' % (s, i), [(s * (b - .040), r + .06, z * L), (s * (b - .040), r + .41, z * L)], (.045, .045), 'timber', section='square', up=(0, 0, 1))
    K.board('tail', (-b, r + .13, -L / 2 - .018), (b, r + .34, -L / 2 + .018), 'timber', role='panel'); K.rod('grip', [(-b * .66, r + .10, L * .99), (b * .66, r + .10, L * .99)], (.042, .042), 'timber', section='round', sides=5)
    K.rod('prop', [(0, 0, L * .46), (0, r + .05, L * .42)], (.05, .05), 'timber', section='square', up=(0, 0, 1), role='leg')
    if f == 'loaded': K.klass = ''; y = r + .085; K.add('load_1', 'sack', 'canvas', (-w * .20, y, .16 * L), rot_deg=[0, 80, 0], form='lie', size_m=[.42, .62], tie=K.mat('rope')); K.add('load_2', 'crate', 'timber', (w * .20, y, -.10 * L), rot_deg=[0, 8, 0], size_m=[.40, .34, .48], batten_m=.05); K.add('load_3', 'sack', 'canvas', (-w * .22, y, -.26 * L), rot_deg=[0, 20, 0], form='stand', size_m=[.38, .52], tie=K.mat('rope'))


# ------------------------------------------------------------------ to be seen
@thing('sign', 'prop', None, 'a painted board: hung from an arm on a wall (its pivot on the wall), or on two posts. picture: 0 mug, 1 bed, 2 anvil, 3 loaf, 4 boot, 5 key, 6 flask, 7 fish, 8 bare', ('hang', 'post'), width_m=.75, height_m=.58)
def _sign(K, f):
    w, h = K.S['width_m'], K.S['height_m']; m = K.mat('sign'); K.mats[m].setdefault('params', {}).update(picture=int(K.req.get('picture', 0)), aspect=round(w / h, 2), worn=round(max(.2, .7 * K.wear), 2)); K.mats[m]['tint'] = {'paint': K.colour('colour'), 'mark': '#c8b487'}
    board = lambda y, z: K.add('board', 'plate', 'timber', (0, y, z), size_m=[w, h], thick_m=.045, bevel_m=.008, face=m, back=m, fit=True, role='panel', outline='clipped' if f == 'post' else 'rect', node='board' if f == 'hang' else None)
    if f == 'post': [K.rod('post_%d' % s, [(s * w * .40, 0, 0), (s * w * .40, 1.0 + h * .9, 0)], (.08, .08), 'timber', section='square', up=(0, 0, 1), role='leg') for s in (1, -1)]; [K.board('sole_%d' % s, (s * w * .40 - .035, 0, -.26), (s * w * .40 + .035, .075, .26), 'timber', role='foot') for s in (1, -1)]; board(1.0, .055); return
    y = -.13 - h; a = w / 2 + .10; K.has.add('wall'); board(y, 0); K.board('plate', (-a - .02, -.62, -.05), (-a + .012, .14, .05), 'metal', role='trim'); K.rod('arm', [(-a, 0, 0), (a, 0, 0)], (.042, .042), 'metal', section='square'); K.rod('tip', [(a - .01, 0, 0), (a + .06, .02, 0), (a + .05, .09, 0), (a - .01, .07, 0)], (.030, .030), 'metal', section='round', sides=5, bend=.02, rings=1); K.rod('brace', [(-a, -.56, 0), (-a + .12, -.24, 0), (-a + .42, -.01, 0)], (.034, .034), 'metal', section='square', bend=.10, rings=2, up=(0, 0, 1))
    for i, s in enumerate((1, -1)): K.rod('link_%d' % i, [(s * w * .36, .012, 0), (s * w * .36, -.145, 0)], (.028, .028), 'metal', section='round', sides=5, up=(0, 0, 1), cap='none', cap_foot='none', role='trim', node='board')
    K.nodes['board'] = {'move': 'turn', 'pivot': [0, 0, 0], 'axis': [1, 0, 0], 'range': [-14, 14]}


@thing('banner', 'prop', 'banner', 'cloth with a charge: hung flat on a wall from a bar (its pivot the bar\'s middle), or on a standing pole. picture: 0 bars, 1 chevrons, 2 halves, 3 leaf, 4 tower, 5 sun, 6 blades', ('wall', 'pole', 'torn'), width_m=.80, height_m=1.9)
def _banner(K, f):
    w, h = K.S['width_m'], K.S['height_m']; m = K.mat('banner'); a, b = K.colour('colour'), K.colour('accent'); K.mats[m].setdefault('params', {}).update(charge=int(K.req.get('picture', 5)), aspect=round(w / h, 2)); K.mats[m]['tint'] = {'fabric': a, 'accent': b if b != a else '#b8a67c', 'third': '#a88e58'}
    y = 0.0 if f != 'pole' else h + .75; K.add('cloth', 'cloth', m, (0, y - .015, .025), form='hang', size_m=[w, h], fit=True, hem={'wall': 'swallow', 'pole': 'point', 'torn': 'torn'}[f], fold_m=.05, cells=[4, 5], role='trim'); K.rod('bar', [(-w * .58, y, 0), (w * .58, y, 0)], (.045, .045), 'timber', section='round', sides=6); [K.add('knob_%d' % s, 'turned', 'metal', (s * w * .58, y - .035, 0), turns=[['ball', 1, 1]], height_m=.07, radius_m=.036, sides=6, role='trim') for s in (1, -1)]
    if f != 'pole': K.has |= {'wall', 'hung'}; [K.rod('hook_%d' % s, [(s * w * .34, y - .01, -.10), (s * w * .34, y - .01, .0), (s * w * .34, y + .05, .035)], (.024, .024), 'metal', section='square', cap='flat', role='trim') for s in (1, -1)]; return
    K.rod('pole', [(0, .05, -.048), (0, y + .10, -.048)], (.068, .068), 'timber', section='round', sides=6, up=(0, 0, 1), role='leg'); K.add('point', 'blade', 'metal', (0, y + .08, -.048), form='spear', length_m=.24, width_m=.085, role='trim'); K.add('foot', 'statue_base', 'stone', size_m=[.40, .16, .40], steps=0, cap=False)


@thing('statue', 'statue', 'figure', 'a robed figure on a base: hooded with a sword, bare-headed with a staff, crowned with a bowl, or broken off at the neck', ('sword', 'staff', 'bowl', 'broken'), height_m=2.75, width_m=.95)
def _statue(K, f): H, w = K.S['height_m'], K.S['width_m']; b = H * .29; m = 'stone' if K.req.get('metal') is None else 'metal'; K.klass = 'figure' if f != 'broken' else 'broken'; K.add('base', 'statue_base', 'stone', size_m=[w, b, w], steps=2, plaque=None, chips=round(.2 + .6 * K.wear, 2)); K.add('figure', 'robed_figure', m, (0, b - .003, 0), height_m=(H - b) / (1.14 if f == 'staff' else 1.0), holds=f if f != 'broken' else 'none', head={'sword': 'hood', 'staff': 'bare', 'bowl': 'crown', 'broken': 'none'}[f], arm='one' if f == 'broken' else 'both')


@thing('fountain', 'prop', None, 'a round basin with a bowl on a column, or a wall spout over a trough (its back to the wall). Marks "water" where it falls', ('round', 'wall'), width_m=2.8, height_m=1.7)
def _fountain(K, f):
    w, h = K.S['width_m'], K.S['height_m']
    if f == 'wall':
        w *= .5; K.board('back', (-w * .42, 0, -.26), (w * .42, h * .82, -.04), 'stone', role='panel'); K.add('head', 'plate', 'stone', (0, h * .80, -.15), outline='arch', size_m=[w * .92, h * .20], thick_m=.26, role='trim'); K.add('basin', 'open_box', 'stone', (0, 0, .22), size_m=[w, .52, .62], wall_m=.10, fill=K.mat('water'), fill_at=.80, plinth_m=.09); K.add('mask', 'turned', 'metal', (0, h * .56, -.05), rot_deg=[90, 0, 0], turns=[['cylinder', .3, 1], ['taper', .3, .8, .5]], height_m=.09, radius_m=.13, sides=9, role='trim'); K.rod('spout', [(0, h * .56, -.02), (0, h * .57, .12), (0, h * .53, .17)], (.05, .05), 'metal', section='round', sides=6, bend=.03, rings=1); return
    K.add('step', 'disc', 'stone', radius_m=w * .56, thick_m=.12, sides=16); K.add('basin', 'vessel', 'stone', (0, .115, 0), form='profile', profile=[[.93, 0], [.93, .74], [1, .80], [1, 1]], size_m=[w, .46], sides=16, wall_m=.15, depth=.40, fill=K.mat('water'))
    K.add('column', 'turned', 'stone', (0, .30, 0), turns=[['block', .24, .9], ['ring', .10, .8], ['vase', .75, .72], ['ring', .08, .6]], height_m=h * .56, radius_m=.24, sides=9, role='leg'); y = .30 + h * .56 - .04; K.add('bowl', 'vessel', 'stone', (0, y, 0), form='profile', profile=[[.24, 0], [.40, .18], [.86, .62], [1, .80], [1, 1]], size_m=[w * .44, .30], sides=14, wall_m=.06, depth=.26, fill=K.mat('water')); K.add('jet', 'turned', 'stone', (0, y + .20, 0), turns=[['urn', 1, 1], ['spike', .5, .5]], height_m=max(.18, h - y - .20), radius_m=.09, sides=7, role='trim')


@thing('well', 'prop', None, 'a ring of stones with water far down; a roof, a windlass on its node and a bucket, or the ring alone', ('roof', 'ring'), width_m=1.5, height_m=2.5)
def _well(K, f):
    w, h = K.S['width_m'], K.S['height_m']; K.mats['masonry'] = {'motif': 'rubble_wall', 'tile_m': 1.5, 'params': {'moss': .5}}; y = .80; K.add('step', 'disc', 'stone', radius_m=w * .62, thick_m=.09, sides=12); K.add('ring', 'vessel', 'masonry', (0, .085, 0), form='profile', profile=[[1, 0], [.96, 1]], size_m=[w, y - .20], sides=12, wall_m=.20, depth=.80, fill=K.mat('water')); K.add('coping', 'vessel', 'stone', (0, y - .125, 0), form='drum', size_m=[w * 1.08, .13], sides=12, wall_m=.29, role='trim', rests_on=['ring'])
    if f == 'ring': return
    e = w * .44; a = w * .78; top = h - .55; t = .10
    for s, n in ((1, 'right'), (-1, 'left')):
        K.rod('post_' + n, [(s * e, y - .03, 0), (s * e, top + .40, 0)], (t, t), 'timber', section='square', up=(0, 0, 1), role='leg'); K.rod('tie_' + n, [(s * e, top, -a * .80), (s * e, top, a * .80)], (.075, .085), 'timber', section='square')
        K.rod('rafter_%s_f' % n, [(s * e, top - .02, a * .82), (s * e, top + .46, 0)], (.06, .07), 'timber', section='square'); K.rod('rafter_%s_b' % n, [(s * e, top - .02, -a * .82), (s * e, top + .46, 0)], (.06, .07), 'timber', section='square'); K.rod('strut_' + n, [(s * e, top - .42, 0), (s * e, top - .02, .36)], (.055, .055), 'timber', section='square', cap='none', cap_foot='none')
    q = math.degrees(math.atan2(.48, a * .82)); L = math.hypot(.48, a * .82) + .16
    for s, n in ((1, 'front'), (-1, 'back')): b = L / 3; [K.add('roof_%s_%d' % (n, i), 'crate', 'timber', (K.rnd(-.02, .02), top + .50 - (i + .55) * b * math.sin(math.radians(q)) - .010 * i, s * (i + .55) * b * math.cos(math.radians(q))), rot_deg=[s * q, 0, 0], size_m=[2 * e + .52, .030, b + .05], batten_m=0, role='panel') for i in range(3)]
    K.board('ridge', (-e - .24, top + .475, -.06), (e + .24, top + .535, .06), 'timber', role='beam'); m = y + .52; K.rod('windlass', [(-e - .02, m, 0), (e + .10, m, 0)], (.13, .13), 'timber', section='round', sides=7, node='windlass'); K.rod('crank', [(e + .08, m, 0), (e + .20, m, 0), (e + .20, m - .22, 0), (e + .34, m - .22, 0)], (.032, .032), 'metal', section='round', sides=5, bend=.03, rings=1, node='windlass'); K.nodes['windlass'] = {'move': 'spin', 'pivot': [0, round(m, 3), 0], 'axis': [1, 0, 0]}
    K.rod('rope', [(0, m, .062), (0, y + .20, .062)], (.026, .026), 'rope', section='round', sides=5, up=(0, 0, 1)); K.add('bucket', 'vessel', 'timber', (0, y - .10, .062), form='profile', profile=[[.8, 0], [1, 1]], size_m=[.27, .24], sides=8, wall_m=.02, depth=.7, rests_on=['rope']); K.rod('bail', [(-.12, y + .13, .062), (0, y + .22, .062), (.12, y + .13, .062)], (.026, .026), 'metal', section='round', sides=4, up=(0, 0, 1), rests_on=['rope', 'bucket'])


@thing('brazier', 'prop', None, 'coals in an iron bowl on three legs, on a stone pier, or a basket on a pole. Marks "light"', ('tripod', 'pier', 'basket'), width_m=.60, height_m=.95)
def _brazier(K, f):
    w, h = K.S['width_m'], K.S['height_m']; r = w / 2
    if f == 'pier': K.add('pier', 'statue_base', 'stone', size_m=[w * .85, h * .70, w * .85], steps=1); K.add('bowl', 'vessel', 'metal', (0, h * .69, 0), form='bowl', size_m=[w, h * .31], sides=12, wall_m=.028, depth=.40, fill=K.mat('embers'), light=True); return
    if f == 'basket':
        H = h * 2.0; K.rod('pole', [(0, .0, 0), (0, H - .30, 0)], (.065, .065), 'timber', section='round', sides=6, up=(0, 0, 1), role='leg'); K.add('foot', 'crate', 'stone', size_m=[.42, .14, .42], batten_m=0, role='foot'); K.add('pan', 'vessel', 'iron', (0, H - .34, 0), form='bowl', size_m=[w * .60, .16], sides=8, wall_m=.02, depth=.30, fill=K.mat('embers'), light=True)
        for i in range(6): a = TAU * i / 6; c, s = math.cos(a), math.sin(a); K.rod('bar_%d' % i, [(c * r * .52, H - .24, s * r * .52), (c * r * .74, H - .06, s * r * .74), (c * r * .86, H + .03, s * r * .86, .006, .006)], (.028, .028), 'iron', section='square', up=(0, 1, 0), cap='none', role='trim')
        K.rod('hoop', [(r * .72 * math.cos(TAU * i / 8), H - .08, r * .72 * math.sin(TAU * i / 8)) for i in range(8)], (.026, .030), 'iron', section='square', closed=True, bend=0, role='trim'); return
    K.add('bowl', 'vessel', 'metal', (0, h - w * .36, 0), form='bowl', size_m=[w, w * .36], sides=12, wall_m=.028, depth=.38, fill=K.mat('embers'), light=True)
    for i in range(3): a = math.radians(90 + 120 * i); c, s = math.cos(a), math.sin(a); K.rod('leg_%d' % (i + 1), [(c * r * .98, 0, s * r * .98), (c * r * .50, h * .45, s * r * .50), (c * r * .97, h - .045, s * r * .97), (c * r * 1.16, h + .04, s * r * 1.16)], (.036, .032), 'metal', section='square', bend=.07, rings=2, up=(0, 0, 1), role='leg')
    K.rod('ring', [(r * .54 * math.cos(TAU * i / 9), h * .40, r * .54 * math.sin(TAU * i / 9)) for i in range(9)], (.024, .030), 'metal', section='square', closed=True, bend=0, role='trim')


# ------------------------------------------------------------------ to find
@thing('coins', 'item', None, 'a scatter of coins and a small heap', None, width_m=.34)
def _coins(K, f):
    w = K.S['width_m']; K.add('heap', 'turned', 'coins', turns=[['taper', .55, 1, .62], ['taper', .45, .62, .10]], height_m=w * .22, radius_m=w * .30, sides=7, role='body')
    for i in range(4): a = K.rnd(0, 90) + 90 * i; q = w * K.rnd(.36, .46); K.add('coin_%d' % i, 'disc', 'gold', (q * math.cos(math.radians(a)), 0, q * math.sin(math.radians(a))), rot_deg=[0, round(K.rnd(0, 60)), 0], radius_m=.030, thick_m=.010, sides=6, bottom=False)


@thing('gem', 'item', 'solid', 'a cut stone', None, width_m=.11)
def _gem(K, f): w = K.S['width_m']; K.mat('gem'); K.mats['gem']['tint'] = {'glass': K.colour('colour')} if K.req.get('colour') else K.mats['gem']['tint']; K.add('gem', 'turned', 'gem', (0, 0, 0), turns=[['taper', .62, .10, 1], ['taper', .10, 1, 1], ['taper', .28, 1, .62]], height_m=w * .80, radius_m=w / 2, sides=6)


@thing('ring', 'item', 'solid', 'a finger ring with a stone, drawn large', None, width_m=.10)
def _ring(K, f): w = K.S['width_m']; r = w * .40; n = 7; K.rod('band', [(r * math.cos(TAU * i / n), .009, r * math.sin(TAU * i / n)) for i in range(n)], (.018, .016), 'gold', section='square', closed=True, bend=0); K.add('stone', 'turned', 'gem', (0, .001, r + .004), turns=[['taper', .5, .7, 1], ['taper', .5, 1, .5]], height_m=.030, radius_m=.021, sides=5, role='trim')


@thing('potion', 'item', 'solid', 'a stoppered flask; the colour is the liquid\'s', ('round', 'cone', 'pear'), width_m=.13, height_m=.20)
def _potion(K, f): K.mat('liquid'); K.mats['liquid']['tint'] = {'glass': K.colour('colour')} if K.req.get('colour') else K.mats['liquid']['tint']; K.add('flask', 'bottle', 'glass', form=f, size_m=[K.S['width_m'], K.S['height_m']], sides=6, liquid=K.mat('liquid'), cork=K.mat('cork'), fill=.7)


@thing('key', 'item', 'solid', 'a ring, a shaft, two teeth', None, length_m=.20)
def _key(K, f):
    L = K.S['length_m']; r = L * .16; n = 6; m = 'brass'; K.rod('bow', [(L / 2 - r + r * math.cos(TAU * i / n), .009, r * math.sin(TAU * i / n)) for i in range(n)], (.016, .016), m, section='square', closed=True, bend=0); K.rod('shaft', [(L / 2 - 2 * r + .006, .009, 0), (-L / 2, .009, 0)], (.018, .018), m, section='square'); [K.board('tooth_%d' % i, (x, .002, 0), (x + .016, .016, d), m) for i, (x, d) in enumerate(((-L / 2 + .004, .048), (-L / 2 + .034, .036)))]


@thing('scroll', 'item', 'solid', 'rolled and tied, a corner loose', None, length_m=.30)
def _scroll(K, f): L = K.S['length_m']; r = .026; K.rod('roll', [(-L / 2, r, 0), (L / 2, r, 0)], (2 * r, 2 * r), 'pages', section='round', sides=8); K.add('flap', 'crate', 'pages', (0, .002, r + .012), rot_deg=[0, 2, 0], size_m=[L - .01, .005, .055], batten_m=0); K.add('tie', 'turned', 'fabric', (.012, r, 0), rot_deg=LIE, turns=[['cylinder', 1, 1]], height_m=.026, radius_m=r * 1.12, sides=8, role='trim')


def _hilted(K, blade, L, w, grip, guard, gw=.22, pommel='ball', mark=True, **k):
    c = (L + grip) / 2 - grip; _lay(K, 'blade', 'blade', 'steel', 0, c, form=blade, length_m=L, width_m=w, **k); _lay(K, 'hilt', 'hilt', 'metal', 0, c, grip=K.mat('leather'), guard=guard, guard_m=gw, grip_m=grip, pommel=pommel, sides=7)


@thing('sword', 'item', 'one_hand', 'straight, sabre, or a two-hander', ('straight', 'sabre', 'great'), length_m=None)
def _sword(K, f):
    if f == 'great': K.klass = 'two_hands'; _hilted(K, 'taper', K.S['length_m'] or 1.25, .115, .34, 'bar', .34); _lay(K, 'collar', 'turned', 'metal', .0, ((K.S['length_m'] or 1.25) - .34) / 2, turns=[['taper', 1, 1, .7]], height_m=.10, radius_m=.040, sides=6, role='trim')
    else: L = K.S['length_m'] or .82; _hilted(K, f, L, .072 if f == 'straight' else .066, .17, 'down' if f == 'straight' else 'up'); c = (L - .17) / 2; _lay(K, 'collar', 'turned', 'metal', .004, c, turns=[['taper', 1, 1, .7]], height_m=.05, radius_m=.034, sides=6, role='trim')
    K.S['length_m'] = K.S['length_m'] or 1


@thing('dagger', 'item', 'one_hand', 'short and broad', ('leaf', 'taper'), length_m=.32)
def _dagger(K, f): _hilted(K, f, K.S['length_m'], .062, .13, 'bar', .15, 'disc'); _lay(K, 'collar', 'turned', 'metal', 0, (K.S['length_m'] - .13) / 2, turns=[['taper', 1, 1, .7]], height_m=.035, radius_m=.03, sides=6, role='trim')


def _hafted(K, L, head, size, t, wraps=2, spike=None, r=.021, at=.11):
    c = L / 2; _shaft(K, L, r, c=c, sides=6); _lay(K, 'head', 'weapon_head', 'steel', L - at, c, form=head, size_m=size, thick_m=t); _lay(K, 'butt', 'turned', 'metal', -.006, c, turns=[['bun', 1, 1]], height_m=.045, radius_m=r * 1.6, sides=6, role='trim'); [_lay(K, 'wrap_%d' % i, 'turned', 'leather', .07 + .075 * i, c, turns=[['cylinder', 1, 1]], height_m=.060, radius_m=r * 1.25, sides=6, role='trim') for i in range(wraps)]
    if spike: _lay(K, 'spike', 'blade', 'steel', L - .01, c, form='spear', length_m=spike, width_m=.045)


@thing('axe', 'item', 'one_hand', 'one edge, two edges, or a long one for two hands', ('one', 'double', 'great'), length_m=None)
def _axe(K, f):
    if f == 'great': K.klass = 'two_hands'
    L = K.S['length_m'] = K.S['length_m'] or {'one': .70, 'double': .78, 'great': 1.35}[f]; _hafted(K, L, 'axe' if f == 'one' else 'double_axe', [.20, .24] if f == 'one' else [.19, .27] if f == 'double' else [.24, .36], .045, 3 if f == 'great' else 2, spike=.10)


@thing('mace', 'item', 'one_hand', 'flanged', None, length_m=.66)
def _mace(K, f): _hafted(K, K.S['length_m'], 'mace', [.17, .15], .045, 2, at=.090)


@thing('hammer', 'item', 'two_hands', 'a war hammer', None, length_m=1.15)
def _hammer(K, f): _hafted(K, K.S['length_m'], 'hammer', [.17, .12], .11, 3, spike=.12, r=.023, at=.09)


@thing('spear', 'item', 'two_hands', 'a leaf blade on an ash shaft', None, length_m=2.1)
def _spear(K, f): L = K.S['length_m']; c = (L + .30) / 2; _shaft(K, L, .020, c=c, sides=6); _lay(K, 'point', 'blade', 'steel', L - .02, c, form='leaf', length_m=.38, width_m=.105); _lay(K, 'socket', 'turned', 'steel', L - .16, c, turns=[['taper', 1, 1, .8]], height_m=.17, radius_m=.028, sides=6, role='trim'); _lay(K, 'butt', 'turned', 'metal', -.05, c, turns=[['taper', 1, .3, 1]], height_m=.10, radius_m=.026, sides=6, role='trim'); [_lay(K, 'wrap_%d' % i, 'turned', 'leather', L * .42 + .085 * i, c, turns=[['cylinder', 1, 1]], height_m=.070, radius_m=.025, sides=6, role='trim') for i in range(3)]


@thing('staff', 'item', 'two_hands', 'a mage\'s: a crooked stave whose head holds a stone', None, length_m=1.75)
def _staff(K, f):
    L = K.S['length_m']; c = L / 2; K.rod('stave', [(c, .024, 0, .034, .034), (c - L * .35, .024, .018), (c - L * .62, .024, -.014), (c - L * .84, .026, 0, .048, .048), (c - L * .92, .026, .075, .040, .040), (c - L * 1.0, .026, .055, .026, .026), (c - L * .985, .026, .0, .010, .010)], (.044, .044), 'timber', section='round', sides=6, bend=.035, rings=2, cap='none'); K.rod('horn', [(c - L * .83, .026, -.01, .040, .040), (c - L * .90, .026, -.065, .032, .032), (c - L * .975, .026, -.060, .008, .008)], (.03, .03), 'timber', section='round', sides=5, bend=.03, rings=2, cap='none')
    K.add('stone', 'turned', 'gem', (c - L * .865, .026, .008), rot_deg=LIE, turns=[['taper', .4, .2, 1], ['taper', .6, 1, .05]], height_m=.13, radius_m=.034, sides=6, role='trim'); [K.add('band_%d' % i, 'turned', 'metal', (c - L * x, .025, z), rot_deg=LIE, turns=[['cylinder', 1, 1]], height_m=.045, radius_m=.030, sides=6, role='trim') for i, (x, z) in enumerate(((.33, .014), (.58, -.008), (.79, -.004)))]


@thing('bow', 'item', 'two_hands', 'strung, lying', None, length_m=1.5)
def _bow(K, f):
    L = K.S['length_m']; b = .11 * L; K.rod('stave', [(-L / 2, .018, -b * .7, .016, .014), (-L * .46, .018, -b * .82, .022, .020), (-L * .28, .018, b * .22, .030, .028), (-.07, .018, b * .62, .034, .032), (.07, .018, b * .62, .034, .032), (L * .28, .018, b * .22, .030, .028), (L * .46, .018, -b * .82, .022, .020), (L / 2, .018, -b * .7, .016, .014)], (.03, .03), 'timber', section='round', sides=5, bend=.05, rings=1); K.rod('string', [(-L * .465, .018, -b * .80), (L * .465, .018, -b * .80)], (.010, .010), 'rope', section='square', cap='none', cap_foot='none', role='trim'); K.rod('wrap', [(-.075, .018, b * .62), (.075, .018, b * .62)], (.042, .040), 'leather', section='round', sides=6)


@thing('shield', 'item', 'shield', 'round with a boss, a heater, or a kite, lying on its back; picture: the banner\'s charges', ('round', 'heater', 'kite'), width_m=None)
def _shield(K, f):
    w = K.S['width_m'] = K.S['width_m'] or {'round': .74, 'heater': .58, 'kite': .60}[f]; h = w * {'round': 1, 'heater': 1.22, 'kite': 1.7}[f]; m = K.mat('banner'); a, b = K.colour('colour'), K.colour('accent'); K.mats[m].setdefault('params', {}).update(charge=int(K.req.get('picture', 1)), aspect=round(w / h, 2)); K.mats[m]['tint'] = {'fabric': a, 'accent': b if b != a else '#b8a67c', 'third': '#8a7a5a'}
    K.add('board', 'plate', 'timber', (0, 0, 0), outline={'round': 'round', 'heater': 'shield', 'kite': 'kite'}[f], size_m=[w, h], thick_m=.030, lie=True, bow_m=.055, sides=12, edge=K.mat('metal'), face=m, fit=True, role='body')
    K.add('boss', 'turned', 'metal', (0, .058, 0), turns=[['taper', .25, 1, .92], ['taper', .45, .92, .62], ['taper', .30, .62, .08]], height_m=.085, radius_m=.10 if f == 'round' else .055, sides=9 if f == 'round' else 7, role='trim')
    if f == 'round': [K.add('rivet_%d' % i, 'turned', 'metal', (w * .40 * math.cos(TAU * (i + .5) / 6), .034, w * .40 * math.sin(TAU * (i + .5) / 6)), turns=[['taper', 1, 1, .5]], height_m=.018, radius_m=.020, sides=5, foot=False, role='trim') for i in range(6)]


LEND.setdefault('timber', 'wood')
SETS['loot'] = [{'furnish': n} for n in ('coins', 'gem', 'ring', 'potion', 'key', 'scroll', 'sword', 'dagger', 'axe', 'mace', 'bow', 'shield')]; SETS['store'] = [{'furnish': 'barrel'}, {'furnish': 'barrel', 'form': 'keg'}, {'furnish': 'crate'}, {'furnish': 'sack', 'form': 'heap'}, {'furnish': 'pot', 'form': 'lidded'}, {'furnish': 'basket'}, {'furnish': 'bucket'}]

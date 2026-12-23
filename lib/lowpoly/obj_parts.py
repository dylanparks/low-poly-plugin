"""More parts for obj_furniture.py, by the way they are made: what the styles past the first two need. The interface is its @part: a function of the whole piece's sizes, so any part goes with any other. Standard library only.

  leg        staked  twist  pillar  hoof  frame  fold  pier  stem  log  drum             bench end to sculpted: each names its style in profiles/furniture
  arm        paddle  loop  flat  scroll  round  block  tusk  sweep  bolster
  back       panel  boards  tall  splat  leaf  stepped  stakes  hoop  shell  wall
  seat       cane  steel  slab  hide  platform  pebble
  stretcher  x  foot  brace  pole
  top        rect  moulded  framed  slab  drum  tray  leaf
  head       slats  crest  leaf  stepped  stakes  rails

Things hold together as they would be made: a leg reaches the rail it carries, a rail ends in a post, a back stands on the seat or in the posts. lp scn check says so for each."""
import math

from lowpoly.obj_furniture import SIDES, _beam, _corners, _four, _rear_posts, _wrapped, part

TAU = math.tau


def _ends_at(P, a): return [(x * math.cos(a) + z * math.sin(a), y, z * math.cos(a) - x * math.sin(a)) for x, y, z in P]


# ------------------------------------------------------------------ legs
@part('leg', 'staked', 'thick rough sticks wedged into the underside, leaning well out')
def _staked(K, w, d, h, rows=('front', 'rear'), mid=0): _four(K, w, d, h + .012, rows, mid, 'raked', 1.0, splay=max(9, K.look['splay_deg']), sides=5)


@part('leg', 'twist', 'square bars wrung like barley sugar, on bun feet')
def _twisted(K, w, d, h, rows=('front', 'rear'), mid=0):
    t = K.look['leg_m']; tall = h > .65
    for i, (x, z, s) in enumerate(_corners(w, d, rows, mid)): K.add('leg_%s_%d' % (s, i), 'twist', 'wood', (x, 0, z), height_m=h, thick_m=t, turn_deg=540 if tall else 360 if h > .5 else 270, rings=7 if tall else 5 if h > .5 else 4, blocks=[.10, .16])


@part('leg', 'pillar', 'turned like a small column: a bun, a swelling, a ring under the rail')
def _pillar(K, w, d, h, rows=('front', 'rear'), mid=0):
    for i, (x, z, s) in enumerate(_corners(w, d, rows, mid)): K.add('leg_%s_%d' % (s, i), 'turned', 'wood', (x, 0, z), turns=[['taper', .5, .62, .98], ['taper', .5, .98, .55], ['taper', 1.1, .55, 1], ['taper', 1.9, 1, .52], ['block', 1.1, .8]], height_m=h, radius_m=K.look['leg_m'] * .66, sides=6, top=False)


@part('leg', 'hoof', 'straight and square, the foot curling in like a hoof')
def _hoof(K, w, d, h, rows=('front', 'rear'), mid=0):
    t = K.look['leg_m']
    for i, (x, z, s) in enumerate(_corners(w, d, rows, mid)):
        a, b = (1 if x > 0 else -1), (1 if z > 0 else -1); e = min(.05, .12 * h); f = lambda k: (x - a * k, z - b * k)
        K.rod('leg_%s_%d' % (s, i), [(f(e * .45)[0], 0, f(e * .45)[1], t * 1.25, t * 1.25), (f(e * .22)[0], e * .8, f(e * .22)[1], t * 1.2, t * 1.2), (x, e * 2.4, z, t * .88, t * .88), (x, h, z, t, t)], (t, t), section='square', up=(0, 0, 1), cap='none', role='leg')


@part('leg', 'frame', 'a hoop of square iron tube at each end')
def _hoops(K, w, d, h, rows=('front', 'rear'), mid=0):
    t = K.look['leg_m']; K.has |= {'ends', 'front', 'rear'}; K.hoops = (w, d, h)
    for i in range(mid + 2): x = w * (i / (mid + 1.0) - .5); K.rod('end_%d' % i, [(x, t / 2, d / 2), (x, h - t / 2, d / 2), (x, h - t / 2, -d / 2), (x, t / 2, -d / 2)], (t, t), 'metal', section='square', up=(0, 0, 1), closed=True, role='leg')


@part('leg', 'fold', 'crossed laths at each end that fold: a stand for a tray')
def _fold(K, w, d, h, rows=('front', 'rear'), mid=0):
    t = K.look['leg_m'] * .8; K.has |= {'ends', 'front', 'rear'}; e = .5 * d
    for i, x in enumerate((-w / 2, w / 2)):
        for j, s in enumerate((1, -1)): u = x * (1 - .11 * j); K.rod('lath_%d_%d' % (i, j), [(u, 0, s * e), (u, h, -s * e)], (t * .8, t * 1.4), section='square', up=(0, 0, 1), role='leg')
    for j, s in enumerate((1, -1)): y = h * .94; K.rod('bar_%d' % j, [(-w / 2 * (1 - .11 * j), y, -s * e * .88), (w / 2 * (1 - .11 * j), y, -s * e * .88)], (t * .8, t * .8), section='square', cap='none', cap_foot='none')
    K.rod('pin', [(-w * .5, h / 2, 0), (w * .5, h / 2, 0)], (t * .6, t * .6), sides=5)


@part('leg', 'pier', 'short piers of stone, wide at the foot and under the load')
def _pier(K, w, d, h, rows=('front', 'rear'), mid=0):
    t = min(K.look['leg_m'], .26 * min(w, d) + .02); q = .03 if 'width_m' in K.S else 0
    for i, (x, z, s) in enumerate(_corners(w - t * .3 - 2 * q, d - t * .3 - 2 * q, rows, mid)): e = min(.07, h * .2); K.rod('leg_%s_%d' % (s, i), [(x, 0, z, t * 1.35, t * 1.35), (x, e, z, t * 1.35, t * 1.35), (x, e * 1.7, z, t, t), (x, h - e * 1.4, z, t, t), (x, h - e * .5, z, t * 1.25, t * 1.25), (x, h, z, t * 1.25, t * 1.25)], (t, t), section='square', up=(0, 0, 1), cap='none', role='leg')


@part('leg', 'stem', 'thin stems that bow in and step out to a pointed toe')
def _stem(K, w, d, h, rows=('front', 'rear'), mid=0):
    t = K.look['leg_m']
    for i, (x, z, s) in enumerate(_corners(w, d, rows, mid)):
        a, b = (1 if x > 0 else -1) * (0 if abs(x) < .3 * w else 1), (1 if z > 0 else -1); q = math.hypot(a, b); a, b = a / q, b / q; f = min(.16 * h, .10)
        K.rod('leg_%s_%d' % (s, i), [(x + a * k * f, y * h, z + b * k * f, t * v, t * v) for k, y, v in ((1.30, 0.005, .30), (.62, .055, .75), (-.02, .20, .80), (-.42, .48, .92), (-.28, .76, 1.15), (.05, 1, 1.5))], (t, t), section='round', sides=5, bend=0, up=(0, 0, 1), role='leg')


@part('leg', 'log', 'branches with the bark on, none straight')
def _log(K, w, d, h, rows=('front', 'rear'), mid=0):
    t = K.look['leg_m']; u = K.look['uneven_m']
    for i, (x, z, s) in enumerate(_corners(w, d, rows, mid)):
        r = lambda k=2.0: K.rnd(-k, k) * u; o = 1.12; K.rod('leg_%s_%d' % (s, i), [(x * o + r(), 0, z * o + r(), t * 1.15, t * 1.15), (x + r(), h * .5, z + r(), t * .95, t * .95), (x + r(.5), h + .02, z + r(.5), t, t)], (t, t), section='round', sides=5, bend=.05, rings=1, up=(0, 0, 1), role='leg')
        K.lash(i, (x + r(.2), h - .05, z + r(.2)), t)


@part('leg', 'drum', 'three fat round feet')
def _drum_feet(K, w, d, h, rows=('front', 'rear'), mid=0):
    r = min(.16, .17 * min(w, d) + .02); K.has |= {'front', 'rear'}; n = 3 if w < 1.5 * d else 2
    for i in range(n): a = math.radians(90 + 360.0 / n * i + (90 if n == 2 else 0)); K.add('foot_%d' % i, 'turned', 'top', (math.cos(a) * w * (.24 if n == 3 else .26), 0, -math.sin(a) * d * .24), turns=[['cylinder', 1, 1]], height_m=h + .004, radius_m=r, sides=10, top=False)


# ------------------------------------------------------------------ arms
@part('arm', 'paddle', 'a flat arm that swells like a blade of an oar, on two round posts')
def _paddle(K):
    F = K.F; w, t = K.look['rail_m']; a = K.look['leg_m']; K.has |= {'front', 'rear'}; ye = F.arm; ze = F.back_z(ye, .03); zf = F.D / 2 - .03; zr = -F.D / 2 - .03; F.end = (ye - .035, ze + .02); b = K.look.get('arm_m', .085)
    for s, side in SIDES:
        x = s * (F.x + w * .5); y = F.arm - .024; K.rod('leg_front_' + side, [(x + s * .012, 0, zf + .045, a * .62, a * .62), (x, F.H * .8, zf + .01, a, a), (x, y + .006, zf - .02, a * .7, a * .7)], (a, a), bend=.12, rings=2, up=(0, 0, 1), cap='none', role='leg'); K.rod('leg_rear_' + side, [(x + s * .012, 0, zr - .09, a * .62, a * .62), (x, F.H * .75, zr - .01, a, a), (x, ye - .01, ze + .035, a * .7, a * .7)], (a, a), bend=.12, rings=2, up=(0, 0, 1), cap='none', role='leg')
        P = [(-b * .28, ze - .012), (b * .28, ze - .012), (b * .30, ze + .18), (b * .52, zf - .10), (b * .50, zf + .02), (b * .22, zf + .065), (-b * .22, zf + .065), (-b * .50, zf + .02), (-b * .52, zf - .10), (-b * .30, ze + .18)]; m = sum((min(q[1] for q in P), max(q[1] for q in P))) / 2
        K.add('arm_' + side, 'plate', 'wood', (x, y, m), outline='points', points=[[p, m - q] for p, q in P[::-1]], thick_m=.026, lie=True, bevel_m=.010, soft=True, grain='y', role='beam')
        yf, yr = F.deck(zf, -.03)[0], F.deck(zr, -.03)[0]; K.rod('rail_' + side, [(x, yf, zf + .012), (x, yr, zr - .005)], (.026, .05), section='square', cap='none', cap_foot='none')


@part('arm', 'loop', 'one hoop of flat wood a side: foot, arm and both legs')
def _loop(K):
    F = K.F; w, t = K.look['rail_m']; K.has |= {'front', 'rear'}; ye = F.arm - t / 2; zf = F.D / 2 + .01; ze = F.back_z(ye, .03); F.end = (ye - .05, ze + .03); zr = min(ze, -F.D / 2 - .10)
    for s, side in SIDES:
        x = s * (F.x + w * .5); K.rod('arm_' + side, [(x, t / 2, zf - .03), (x, ye, zf), (x, ye, ze - .02), (x, t / 2, zr)], (w, t), section='square', bend=.085, rings=3, up=(0, 0, 1), closed=True, role='beam')
        y0, y1 = F.deck(zf, -.03)[0], F.deck(zr, -.03)[0]; K.rod('rail_' + side, [(x, y0, zf - .012), (x, y1, zr + .012)], (w * .8, .05), section='square', cap='none', cap_foot='none')


@part('arm', 'flat', 'a board wide enough for a cup, on square posts, with slats below it')
def _flat(K):
    F = K.F; t = K.look['leg_m']; b = K.look.get('arm_m', .13); K.has.add('front'); z = F.D / 2 - t / 2; ze = -F.D / 2 - t * .25; top = F.arm; y = top - .03; low = F.deck(0, -.05)[0]
    for s, side in SIDES:
        x = s * (F.x + t * .3); K.rod('post_' + side, [(x, 0, z), (x, y + .004, z)], (t, t), section='square', up=(0, 0, 1), cap='none', role='leg'); K.add('arm_' + side, 'crate', 'wood', (x + s * (b - t) * .30, y, (z + ze) / 2 + .02), size_m=[b, .032, z - ze + t + .10], batten_m=0, role='beam')
        K.board('rail_' + side, (x - .016, low - .055, ze), (x + .016, low + .015, z), role='beam'); n = K.look.get('arm_slats', 4)
        for i in range(n): u = ze + t * .7 + (z - ze - t * 1.4) * (i + .5) / n; K.board('slat_%s_%d' % (side, i), (x - .011, low + .012, u - .026), (x + .011, y + .003, u + .026), role='panel')
        if 'rear' not in K.has and K.names['back'] not in ('slats', 'ladder', 'panel', 'boards', 'tall'): K.rod('post_rear_' + side, [(x, 0, ze), (x, y + .004, ze)], (t, t), section='square', up=(0, 0, 1), cap='none', role='leg')
    if K.names['back'] not in ('slats', 'ladder', 'panel', 'boards', 'tall'): K.has.add('rear'); F.end = (F.arm - .06, ze)


@part('arm', 'scroll', 'a carved arm that dips and curls over at the hand')
def _scroll(K):
    F = K.F; t = K.look['leg_m'] * .8; z = F.D / 2 - .07; zb = F.back_z(F.arm + .05) + K.S['back_m'] * .5
    for s, side in SIDES:
        x = s * F.x; o = s * .035; K.rod('arm_' + side, [(x, F.arm + .045, zb, t * .7, t * .8), (x + o * .4, F.arm - .010, zb + (z - zb) * .45, t * .85, t * .75), (x + o, F.arm + .004, z + .03, t * 1.1, t * .95), (x + o * 1.2, F.arm - .040, z + .085, t * 1.15, t * .9), (x + o * 1.1, F.arm - .070, z + .045, t * .8, t * .6)], (t, t), section='round', bend=.03, rings=1)
        K.rod('post_' + side, [(x, F.H - .06, z - .02, t, t), (x + o * .3, F.H + .06, z - .045, t * .75, t * .75), (x + o, F.arm - .008, z + .02, t * .95, t * .95)], (t, t), section='round', bend=.05, rings=1, up=(0, 0, 1), cap='none')


@part('arm', 'round', 'thin round rails that come forward from the back and turn down into the front legs')
def _round_arm(K):
    F = K.F; t = K.look['leg_m']; K.has.add('front'); z = F.D / 2 - t * .6; zb = -F.D / 2 - t * .25 - (F.arm + .05 - F.H) * math.tan(F.lean)
    for s, side in SIDES:
        x = s * F.x; K.rod('arm_' + side, [(x, 0, z, t, t), (x, F.arm - .02, z + .004, t * .9, t * .9), (x + s * .008, F.arm + .025, z - .20, t * .85, t * .85), (x, F.arm + .05, zb, t * .85, t * .85)], (t, t), section='round', bend=.10, rings=3, up=(0, 0, 1), cap='none', role='leg')


@part('arm', 'block', 'the whole side one thick slab with cut corners, a metal cap on its nose')
def _block(K):
    F = K.F; t = K.look.get('arm_m', .13); K.has |= {'front', 'rear'}; h = F.arm; z0, z1 = -F.D / 2 - .10, F.D / 2 + .05; c = .05; D = z1 - z0; b = K.look['board_m'] * .16
    for s, side in SIDES:
        x = s * (F.W / 2 + t / 2 - .006); P = [(-D / 2, 0), (D / 2, 0), (D / 2, .07), (D / 2 - .035, .11), (D / 2 - .035, h - .09), (D / 2, h - .05), (D / 2, h - .012), (D / 2 - .012, h), (-D / 2, h)]
        K.add('side_' + side, 'plate', 'wood', (x, 0, (z0 + z1) / 2), rot_deg=[0, -90, 0], outline='points', points=[[p[0], p[1]] for p in P], thick_m=t, role='body', grain='x'); K.add('cap_' + side, 'crate', 'trim', (x, h - .052, z1 - .055), size_m=[t + .014, .058, .125], batten_m=0, role='trim')
        K.add('band_' + side, 'plate', 'band', (x + s * (t / 2 + .003), .10, (z0 + z1) / 2 - .02), rot_deg=[0, 90 * s, 0], size_m=[D - .13, .10], thick_m=.012, role='trim')


@part('arm', 'tusk', 'a branch for the arm, and a great tooth lashed to its end')
def _tusk(K):
    F = K.F; t = K.look['leg_m']; K.has.add('front'); z = F.D / 2; zb = -F.D / 2 - t * .3 - (F.arm - F.H) * math.tan(F.lean); u = K.look['uneven_m']
    for i, (s, side) in enumerate(SIDES):
        x = s * (F.x + t * .3); r = lambda: K.rnd(-1.4, 1.4) * u; K.rod('post_' + side, [(x + s * .03 + r(), 0, z + .03, t * 1.15, t * 1.15), (x + r(), F.H * .6, z, t, t), (x, F.arm + .03 + r(), z - .01, t * .85, t * .85)], (t, t), section='round', sides=5, bend=.05, rings=1, up=(0, 0, 1), role='leg')
        K.rod('arm_' + side, [(x, F.arm - .02, z + .05, t * .75, t * .75), (x + r(), F.arm - .03 + r(), 0, t * .85, t * .85), (x, F.arm + .01, zb, t * .8, t * .8)], (t, t), section='round', sides=5, bend=.06, rings=1); K.lash('a%d' % i, (x, F.arm - .012, z), t * 1.05)
        K.rod('tusk_' + side, [(x + s * t * .62, F.arm - .14, z - .02, .050, .050), (x + s * (t * .62 + .055), F.arm - .02, z + .06, .046, .046), (x + s * (t * .62 + .05), F.arm + .13, z + .08, .028, .028), (x + s * (t * .5 + .01), F.arm + .22, z + .05, .004, .004)], (.05, .05), 'bone', section='round', sides=5, bend=.05, rings=1, up=(0, 0, 1), role='trim', cap='none')


@part('arm', 'sweep', 'a thin arm that flows out of the back and ends in a raised leaf tip')
def _sweep_arm(K):
    F = K.F; t = K.look['leg_m']; z = F.D / 2 - .03; ya = F.arm + .04; zb = -F.D / 2 - t * .25 - (ya - F.H) * math.tan(F.lean)
    for s, side in SIDES:
        x = s * F.x; K.rod('arm_' + side, [(x, ya + .03, zb, t * 1.0, t * 1.0), (x + s * .02, F.arm + .0, zb + .14, t * .95, t * .8), (x + s * .035, F.arm - .012, z - .10, t * 1.1, t * .7), (x + s * .042, F.arm + .012, z + .03, t * .9, t * .74), (x + s * .03, F.arm + .055, z + .08, .008, .008)], (t, t), section='round', cap='none')
        K.rod('post_' + side, [(x, F.H - .05, z - .06, t * 1.1, t * 1.1), (x + s * .008, F.H + .05, z - .035, t * .8, t * .8), (x + s * .035, F.arm - .008, z - .085, t * .9, t * .9)], (t, t), section='round', bend=0, up=(0, 0, 1), cap='none')


@part('arm', 'bolster', 'a round cushion lying at each end')
def _bolster(K):
    F = K.F; r = .20
    for s, side in SIDES: x = s * (F.W / 2 - r * .55); K.add('arm_' + side, 'bent_rod', 'pillow', points=[[x, F.H + r * .44, F.D / 2 - .05], [x, F.H + r * .44, -F.D / 2 + .04]], size_m=[r, r], section='round', sides=9, cap='round', cap_foot='round', role='cushion')


# ------------------------------------------------------------------ backs
@part('back', 'panel', 'two boards between posts, a heart or a lozenge cut where they meet')
def _panel(K):
    F = K.F; top = F.H + K.S['back_h_m']; x, z = _rear_posts(K, top); a, b = F.H + .07, top - .055; t = K.look['rail_m']; L = (b - a) / math.cos(F.lean); T = max(.026, K.look['board_m'] * .5)
    for id, y, k in (('rail_top', b + .01, 2.0), ('rail_low', a, 1.2)): K.rod(id, [(-x, y, z(y)), (x, y, z(y))], (t[1], t[0] * k), section='square', cap='none', cap_foot='none')
    n = max(1, F.n); wide = 2 * x / n; H = K.look.get('cut', 'heart'); m = L * .60; r = min(.075, .20 * wide)
    cut = {'heart': [(0, m - r * 1.05), (r * .95, m + r * .10), (r * .95, m + r * .62), (r * .45, m + r * .90), (0, m + r * .52)], 'lozenge': [(0, m - r * 1.2), (r * .8, m), (0, m + r * 1.2)], 'none': []}[H]
    for i in range(n):
        for s, side in SIDES: w = wide / 2 - .012; P = [(w, 0), (w, L), (0.002, L)] + cut[::-1] + [(0.002, 0)]; K.add('board_%d_%s' % (i, side), 'plate', 'wood', ((i - (n - 1) / 2.0) * wide, a, z(a)), rot_deg=[-K.S['lean_deg'], 0, 0], outline='points', points=[[s * p, q] for p, q in P], thick_m=T, grain='y', role='panel', rests_on=['rail_low'])


@part('back', 'boards', 'a wall of planks between two posts')
def _wainscot(K):
    F = K.F; top = F.H + K.S['back_h_m']; x, z = _rear_posts(K, top); n = max(2, int(K.S['back_h_m'] / .19)); a, b = F.H + .02, top - .03; h = (b - a) / n
    for i in range(n): y = a + h * (i + .5); e = K.rnd(-1, 1) * K.look['uneven_m'] * .5; K.rod('plank_%d' % i, [(-x, y - e, z(y)), (x, y + e, z(y))], (.026, h - .008), section='square', cap='none', cap_foot='none', role='panel')


@part('back', 'tall', 'a high padded panel between posts under a carved and gilded crest')
def _tall(K):
    F = K.F; top = F.H + K.S['back_h_m']; x, z = _rear_posts(K, top); a = F.H + .13; w = 2 * x - K.look['leg_m'] * .9; L = (top - .02 - a) / math.cos(F.lean); y = a - .03; r = K.look['rail_m']; n = F.n; b = w / n; K.rod('rail_low', [(-x, y, z(y)), (x, y, z(y))], (.034, .06), section='square', cap='none', cap_foot='none')
    for i in range(n): K.pad('back_%d' % (i + 1), 'back_cushion', ((i - (n - 1) / 2.0) * b, a, z(a) + .034), (b + .002, L, .062), lean_deg=K.S['lean_deg'], corner_m=.012, corner_low_m=.012, crown_m=.024, bulge_m=0, puff_m=0, seam='none', arch_m=0, panel=[1, 1], buttons=None, role='panel', rests_on=['rail_low', 'post_rear_left', 'post_rear_right'])
    K.crest('crest', (0, top - .035, z(top) - .006), 2 * x + .07, .15 if n < 2 else .17, K.S['lean_deg'])


@part('back', 'splat', 'two round posts under a bowed yoke, one curved board between')
def _splat(K):
    F = K.F; t = K.look['leg_m']; K.has.add('rear'); top = F.H + K.S['back_h_m']; x = F.x; z0 = -F.D / 2 - t * .25; g = math.tan(F.lean); zt = lambda y: z0 - max(0.0, y - F.H) * g; h = K.S['back_h_m']
    for s, side in SIDES: K.rod('post_rear_' + side, [(s * x, 0, z0, t, t), (s * x, F.H + .05, z0, t, t), (s * x, F.H + h * .6, zt(F.H + h * .6) + .012, t * .9, t * .9), (s * x, top - .01, zt(top), t * .85, t * .85)], (t, t), section='round', bend=.08, rings=1, up=(0, 0, 1), cap='none', role='leg')
    e = .085 if F.n < 3 else .06; K.rod('yoke', [(-x - e, top + .020, zt(top) + .022, t * .75, t * .75), (-x * .62, top - .012, zt(top) - .004, t, t), (0, top + .024, zt(top) - .030, t * 1.05, t * 1.5), (x * .62, top - .012, zt(top) - .004, t, t), (x + e, top + .020, zt(top) + .022, t * .75, t * .75)], (t, t), section='round', bend=.07, rings=2, cap='flat', cap_foot='flat')
    for i in range(F.n):
        u = F.spots[i]; w = .15; K.rod('splat_%d' % i, [(u, min(F.H - .01, F.foot[0] - .02), z0 + .004), (u, F.H + h * .30, zt(F.H + h * .30) + .030), (u, F.H + h * .68, zt(F.H + h * .68) - .012), (u, top + (.004 if F.n % 2 else -.004), zt(top) - .012)], (w, .024), section='square', bend=.08, rings=1, up=(0, 0, 1), cap='none', cap_foot='none', role='panel')


@part('back', 'leaf', 'two stems that grow out of the rear legs, cross at a pointed tip and hold a leaf between them')
def _leaf_back(K):
    F = K.F; t = K.look['leg_m']; K.has.add('rear'); h = K.S['back_h_m']; z0 = -F.D / 2 - t * .3; g = math.tan(F.lean); zt = lambda y: z0 - max(0.0, y - F.H) * g; top = F.H + h; n = F.n; wide = 2 * F.x / n
    for i in range(n):
        c = -F.x + wide * (i + .5); half = wide / 2
        for s, side in SIDES:
            legs = i == 0 and s < 0 or i == n - 1 and s > 0; P = [(1.0, .80, F.H + .0, 1.35), (1.02, 1.0, F.H + h * .24, 1.1), (.86, 1.0, F.H + h * .52, 1.0), (.42, 1.0, F.H + h * .82, .90), (.03, 1.0, top + .015, .74)]; Q = [(c + s * half * k, y, zt(y) + (.02 if 0 < j < 3 else 0), t * v, t * v) for j, (k, _, y, v) in enumerate(P)]
            if legs: Q = [(c + s * (half + .055), .008, z0 - .10, t * .35, t * .35), (c + s * (half + .025), .03, z0 - .06, t * .8, t * .8), (c + s * half * .985, F.H * .45, z0 + .015, t * .95, t * .95)] + Q
            K.rod('stem_%d_%s' % (i, side), Q, (t, t), section='round', bend=0, up=(0, 0, 1), cap='none', role='leg' if legs else 'beam')
        a = F.H + h * .10; L = h * .74; lw = half * .92; P = [(0, 0), (.38, .16), (.50, .40), (.36, .70), (0, 1), (-.36, .70), (-.50, .40), (-.38, .16)]; K.add('leaf_%d' % i, 'plate', 'fabric' if K.look.get('leaf') == 'cloth' else 'wood', (c, a, zt(a) + .004), rot_deg=[-K.S['lean_deg'], 0, 0], outline='points', points=[[p * lw * 1.35, q * L / math.cos(F.lean)] for p, q in P], thick_m=.026, bow_m=.018, grain='y', role='panel', rests_on=['stem_%d_left' % i, 'stem_%d_right' % i])
        K.rod('vein_%d' % i, [(c, F.H - .06, z0 + .012, t * .9, t * .9), (c, F.H + h * .45, zt(F.H + h * .45) + .030, t * .82, t * .82), (c, top - .01, zt(top) + .004, t * .76, t * .76)], (t, t), 'trim', section='round', sides=5, bend=0, up=(0, 0, 1), cap='none')


@part('back', 'stepped', 'a slab that stands on the ground, its top cut in steps, a metal rim showing round it')
def _stepped(K):
    F = K.F; K.has.add('rear'); arm = K.names['arm'] == 'block'; w = F.W + (.0 if arm else .02); top = F.H + K.S['back_h_m']; T = .060; z = -F.D / 2 - T * .5 + .004; a = 3; y0 = 0.0
    def steps(w, h, e): u = .055 + e; return [(-w / 2, y0), (w / 2, y0), (w / 2, h - .20), (w / 2 - .03, h - .16), (w * .32, h - .16), (w * .32, h - .08), (w * .30 - .03, h - .05), (w * .16, h - .05), (w * .13, h), (-w * .13, h), (-w * .16, h - .05), (-w * .30 + .03, h - .05), (-w * .32, h - .08), (-w * .32, h - .16), (-w / 2 + .03, h - .16), (-w / 2, h - .20)]
    K.add('back', 'plate', 'wood', (0, 0, z), rot_deg=[-a, 0, 0], outline='points', points=[list(p) for p in steps(w, top, 0)], thick_m=T, bevel_m=.014, grain='x', role='panel'); K.add('rim', 'plate', 'trim', (0, .004, z - T * .5 - .006), rot_deg=[-a, 0, 0], outline='points', points=[[p[0] * (1 + .045 / w), p[1] + (.022 if p[1] > .1 else 0)] for p in steps(w, top, 0)], thick_m=.020, role='trim', rests_on=['back'])
    K.add('rear', 'plate', 'wood', (0, 0, z - T * .5 - .027), rot_deg=[-a, 0, 0], outline='points', points=[list(p) for p in steps(w - .01, top - .01, 0)], thick_m=.026, grain='x', role='panel', rests_on=['rim'])                # its back is stone: the metal is only a line round the edge
    K.board('back_foot', (-w / 2 - .012, 0, z - T * .5 - .100), (w / 2 + .012, .095, z - T * .5 + .012), role='foot')                                       # and a low step behind, or so much stone goes over backwards
    for i in range(F.n): u = F.spots[i]; y = F.H + K.S['back_h_m'] * .56; K.add('badge_%d' % i, 'plate', 'band', (u, y - .052, z + T * .5 - (y - .0) * math.tan(math.radians(a)) + .002), rot_deg=[-a, 0, 0], size_m=[min(.40, F.W / F.n * .72), .105], thick_m=.014, role='trim', rests_on=['back'])


@part('back', 'stakes', 'sharpened stakes of every height, lashed to two poles')
def _stakes(K):
    F = K.F; t = K.look['leg_m']; K.has.add('rear'); h = K.S['back_h_m']; x = F.x; z0 = -F.D / 2 - t * .3; g = math.tan(F.lean); zt = lambda y: z0 - max(0.0, y - F.H) * g; u = K.look['uneven_m']; r = lambda k=1.5: K.rnd(-k, k) * u; n = max(3, int(2 * x / .15))
    for i, (s, side) in enumerate(SIDES): top = F.H + h * K.rnd(.95, 1.15); K.rod('post_rear_' + side, [(s * x + s * .03 + r(), 0, z0 - .05, t * 1.15, t * 1.15), (s * x + r(), F.H, z0, t, t), (s * x + r(2.5), top - .14, zt(top - .14), t * .85, t * .85), (s * x + r(3), top, zt(top), .010, .010)], (t, t), section='round', sides=5, bend=0, up=(0, 0, 1), role='leg')
    for id, y in (('pole_low', F.H + .10), ('pole_top', F.H + h * .62)): K.rod(id, [(-x - .07, y + r(), zt(y) + t * .55), (0, y + r(), zt(y) + t * .6), (x + .07, y + r(), zt(y) + t * .55)], (t * .82, t * .82), section='round', bend=.06, rings=1, sides=5)
    for i in range(n): v = -x + 2 * x * (i + .5) / n * 1.0; q = h * (K.rnd(.70, 1.02) + .22 * (1 - abs(2 * (i + .5) / n - 1))); a = F.H + .02; K.rod('stake_%d' % i, [(v + r(), a, zt(a)), (v + r(2), F.H + q - .11, zt(F.H + q - .11), t * .8, t * .6), (v + r(3), F.H + q, zt(F.H + q), .008, .008)], (t * .85, t * .65), section='round', sides=4, bend=0, up=(0, 0, 1), role='panel', rests_on=['pole_low', 'pole_top'])
    for i, (s, side) in enumerate(SIDES): K.lash('b%d' % i, (s * x, F.H + h * .62, zt(F.H + h * .62) + t * .2), t * 1.1)
    if F.n < 2 and K.look.get('trophy', True): K.skull((0, F.H + h * .70, zt(F.H + h * .70) + t * .95), .15)


@part('back', 'hoop', 'one bent tube from foot to foot round a pressed panel')
def _hoop_back(K):
    F = K.F; t = K.look['leg_m'] * .75; K.has.add('rear'); h = K.S['back_h_m']; g = math.tan(F.lean); z0 = -F.D / 2 + .01; zt = lambda y: z0 - max(0.0, y - F.H) * g; top = F.H + h; n = F.n
    for i in range(n):
        x = K.S['seat_w_m'] / 2 - .03; c = F.spots[i]; K.rod('hoop_%d' % i, [(c - x - .02, 0, z0 - .07), (c - x, F.H, z0), (c - x + .02, top, zt(top)), (c + x - .02, top, zt(top)), (c + x, F.H, z0), (c + x + .02, 0, z0 - .07)], (t, t), 'metal', section='round', sides=5, bend=.07, rings=3, up=(0, 0, 1), role='leg')
        K.rod('panel_%d' % i, [(c, F.H - .012, z0 + .002), (c, F.H + h * .45, zt(F.H + h * .45) - .012), (c, top - .004, zt(top))], (.15, .025), 'metal', section='square', bend=.10, rings=2, up=(0, 0, 1), cap='none', cap_foot='none', role='panel')


@part('back', 'shell', 'back and arms in one soft crescent')
def _shell(K):
    F = K.F; S = K.S; T = S['back_m']; h = S['back_h_m']; y = F.foot[0] - (.02 if S['seat_w_m'] > .6 else .10); h += .02 if S['seat_w_m'] > .6 else .10; n = F.n; K.has |= {'front', 'rear'}
    wrap = {1: 205, 2: 150}.get(n, 120); arc = math.radians(wrap); R = F.W / 2 + .02 if n == 1 else (F.W / 2 + .06) / math.sin(arc / 2) if wrap < 180 else F.W / 2; L = arc * R; z = -F.D / 2 - .01 if n > 1 else -F.D / 2 + (0 if S['seat_w_m'] > .6 else .03)
    K.pad('back', 'back_cushion', (0, y, z), (L, h, T), lean_deg=3 if n == 1 else 8, wrap_deg=wrap, corner_m=min(h * .46, .16), corner_low_m=.05, crown_m=T * .28, bulge_m=T * .10, puff_m=0, arch_m=.05 if n == 1 else .03, seam='none', panel=[8 if n == 1 else 7 + n, 1], corner_points=3 if n == 1 else 4, buttons=None, rests_on=['cushion_1'] if any(p['id'] == 'cushion_1' for p in K.pieces) else None)


@part('back', 'wall', 'big square cushions stood along the wall behind')
def _wall_cushions(K):
    F = K.F; S = K.S
    for i, x in enumerate(F.spots): y, z = F.deck(-F.D / 2 + S['back_m'] * .9, F.T); K.pad('back_%d' % (i + 1), 'back_cushion', (x + K.rnd(-.01, .01), y - .012, z), (F.pad_w - .04, S['back_h_m'], S['back_m']), 'pillow', lean_deg=S['lean_deg'], corner_m=.05, corner_low_m=.05, crown_m=S['back_m'] * .45, bulge_m=.01, puff_m=-.014, seam='none', panel=[1, 1], buttons=None, rests_on=['cushion_%d' % (i + 1)] if any(p['id'] == 'cushion_1' for p in K.pieces) else None)


# ------------------------------------------------------------------ seats
@part('seat', 'cane', 'a frame of four boards with woven cane in it')
def _cane(K):
    F = K.F; t = max(.034, K.look['board_m'] * 1.1, F.W / 33); w, d, b = F.W + .02, F.D + .02, .055; y = F.H - t; T = K.S['tilt_deg']
    for id, lo, hi in (('edge_front', (-w / 2, y, d / 2 - b), (w / 2, F.H, d / 2)), ('edge_rear', (-w / 2, y, -d / 2), (w / 2, F.H, -d / 2 + b)), ('edge_left', (-w / 2, y, -d / 2 + b), (-w / 2 + b, F.H, d / 2 - b)), ('edge_right', (w / 2 - b, y, -d / 2 + b), (w / 2, F.H, d / 2 - b))): K.board(id, lo, hi, role='beam')
    K.add('seat', 'plate', 'cane', (0, F.H - .0305, 0), size_m=[w - 2 * b + .01, d - 2 * b + .01], thick_m=.026, lie=True, seats=F.n, role='cushion', rests_on=['edge_left', 'edge_right']); K.board('apron', (-w / 2 + .03, y - max(.045, F.W / 36), d / 2 - .040), (w / 2 - .03, y + .004, d / 2 - .014), role='beam'); F.under = y + .004


@part('seat', 'steel', 'pressed sheet, dished, with a rolled edge')
def _steel(K):
    F = K.F; t = .028
    for i, x in enumerate(F.spots): w = K.S['seat_w_m'] - .02; K.add('seat_%d' % (i + 1), 'plate', 'metal', (x, F.H - t, 0), outline='clipped', size_m=[w, F.D + .02], thick_m=t, lie=True, bevel_m=.010, soft=True, seats=1, role='cushion')
    F.under = F.H - t + .006


@part('seat', 'slab', 'one thick slab with cut edges, a hide thrown over it')
def _slab_seat(K):
    F = K.F; t = K.look['board_m']; arm = K.names['arm'] == 'block'; w = F.W + (.004 if arm else .05); d = F.D + .02; K.add('seat', 'plate', 'wood', (0, F.H - t, .01), size_m=[w, d], thick_m=t, lie=True, bevel_m=.018, seats=F.n, role='cushion'); F.under = F.H - t + .006
    for i, x in enumerate(F.spots): s = K.S['seat_w_m'] - .07; K.add('hide_%d' % (i + 1), 'cloth', 'fabric', (x + K.rnd(-.01, .01), F.H + .002, .025), size_m=[s, F.D - .02], drop_m=[min(.13, t + .05), 0, 0, 0], fold_m=.012, fold_every_m=.34, lift_m=.010)
    if not arm: [K.board('strap_%s' % side, (s * (w / 2 - .06) - .03, F.H - t - .006, F.D / 2 + .016), (s * (w / 2 - .06) + .03, F.H + .006, F.D / 2 + .032), 'trim', role='trim') for s, side in SIDES]


@part('seat', 'hide', 'a hide stretched over four crooked poles')
def _hide_seat(K):
    F = K.F; t = K.look['leg_m']; u = K.look['uneven_m']; r = lambda: K.rnd(-1, 1) * u; x, z = F.x, F.D / 2; y = F.H - t * .52
    for id, a, b in (('pole_front', (-x - .06, y + r(), z), (x + .06, y + r(), z)), ('pole_rear', (-x - .05, y + r(), -z), (x + .05, y + r(), -z)), ('pole_left', (-x, y - .01, -z - .03), (-x, y - .01, z + .05)), ('pole_right', (x, y - .01, -z - .03), (x, y - .01, z + .05))): m = [(p + q) / 2 + r() * .6 for p, q in zip(a, b)]; K.rod(id, [a, m, b], (max(t * .8, F.W / 25 if 'rear' in id or 'front' in id else 0),) * 2, section='round', bend=.05, rings=1, sides=5)
    K.add('seat', 'plate', 'wood', (0, F.H - .036, 0), size_m=[2 * x + .02, F.D + .01], thick_m=.034, lie=True, uneven_m=u, seats=F.n, role='cushion', rests_on=['pole_left', 'pole_right', 'pole_front', 'pole_rear']); K.add('pelt', 'cloth', 'fabric', (0, F.H, .02), size_m=[2 * x * .92, F.D * .94], drop_m=[.12, .05, 0, .07], fold_m=.02, fold_every_m=.30, lift_m=.012); F.under = F.H - .05


@part('seat', 'platform', 'a low bench built in: boards to the ground, a row of arches along its front, a firm mattress on it')
def _platform(K):
    F = K.F; K.has |= {'front', 'rear', 'ends'}; T = F.T; h = F.y0; w, d = F.W, F.D
    K.board('base', (-w / 2, 0, -d / 2), (w / 2, h, d / 2 - .03), role='body'); n = max(2, int(w / .32)); b = w / n; y1 = h - .035
    K.board('ledge', (-w / 2 - .012, h - .036, -d / 2), (w / 2 + .012, h + .004, d / 2 + .012), role='beam')
    for i in range(n + 1): u = -w / 2 + b * i; e = .022; lo, hi = max(-w / 2, u - e), min(w / 2, u + e); K.board('pier_%d' % i, (lo - (.003 if i == 0 else 0), 0, d / 2 - .032), (hi + (.003 if i == n else 0), y1, d / 2 - .002), 'front', role='trim')
    for i in range(n): u = -w / 2 + b * (i + .5); a = b / 2 - .018; s = min(a * .62, y1 * .5); P = [(-a, y1 - s * .95), (-a * .72, y1 - s * .50), (-a * .35, y1 - s * .24), (0, y1 - s * .10), (a * .35, y1 - s * .24), (a * .72, y1 - s * .50), (a, y1 - s * .95), (a, y1), (-a, y1)]; K.add('arch_%d' % i, 'plate', 'front', (u, 0, d / 2 - .017), outline='points', points=[list(p) for p in P], thick_m=.028, role='trim', rests_on=['pier_%d' % i, 'pier_%d' % (i + 1)])
    for i, x in enumerate(F.spots): K.pad('cushion_%d' % (i + 1), 'cushion', (x, h, 0), (F.pad_w, T, d - .01), seat=True, crown_m=.022, bulge_m=.008, corner_m=.03, puff_m=0, seam=K.look['seam'], bottom=False, panel=[1, 1])


@part('seat', 'pebble', 'one deep rounded cushion on a dark plinth set back')
def _pebble(K):
    F = K.F; K.has |= {'front', 'rear'}; w = F.W + (.10 if F.n > 1 else .04); d = F.D + .04; p = .055; T = F.H - p; K.board('plinth', (-w / 2 + .13, 0, -d / 2 + .10), (w / 2 - .13, p + .01, d / 2 - .12), 'front', role='foot')
    K.pad('cushion_1', 'cushion', (0, p, 0), (w, T, d), seat=True, seats=F.n, corner_m=min(.24, .44 * d), corner_back_m=.44 * d if F.n == 1 else .22, corner_points=5, crown_m=min(.09, T * .28), bulge_m=.030, puff_m=.05 if F.n > 1 else 0, seam='none', panel=[2 * F.n, 2], buttons=None)


# ------------------------------------------------------------------ stretchers
@part('stretcher', 'x', 'two curved bars that cross under a turned finial')
def _x(K, w, d, h):
    if 'ends' in K.has: return _beam(K, w, d, h)
    t = K.look['rail_m']; y = h * .19 if h < .6 else h * .16
    for i, s in enumerate((1, -1)): K.rod('stretcher_%d' % i, [(-w / 2, y, -s * d / 2), (-w * .16, y + .004 * i, -s * d * .10), (w * .16, y + .004 * i, s * d * .10), (w / 2, y, s * d / 2)], (t[0] * .75, .026), section='square', bend=0, cap='none', cap_foot='none')
    K.add('finial', 'turned', 'trim', (0, y, 0), turns=[['taper', .5, 1, .5], ['taper', .6, .5, 1], ['taper', 1.1, 1, .02]], height_m=.105, radius_m=.036, sides=6, role='trim')


@part('stretcher', 'foot', 'a low bar in front for the feet, higher ones at the sides')
def _foot_bar(K, w, d, h):
    if 'ends' in K.has: return None
    t = K.look['leg_m']; x = w / 2; z = d / 2; n = dict(cap='none', cap_foot='none'); low = h > .6
    if low: [K.rod('rail_%d' % i, [(-x, h - .11, s * z), (-x * .72, h - .055, s * z), (x * .72, h - .055, s * z), (x, h - .11, s * z)], (t * .75, t * .75), bend=.06, rings=2, **n) for i, s in enumerate((1, -1))]; return None
    K.board('step', (-x, .055, z - .012), (x, .082, z + .034), role='trim'); K.board('step_apron', (-x + .01, .030, z - .004), (x - .01, .057, z + .014), role='trim')
    for s, side in SIDES: K.rod('stretcher_' + side, [(s * x, .13, -z), (s * x, .13, z)], (t * .7, t * .8), **n)
    K.rod('stretcher_rear', [(-x, .17, -z), (x, .17, -z)], (t * .7, max(t * .8, w / 34)), **n)


@part('stretcher', 'brace', 'flat iron laid crosswise between the hoops')
def _brace(K, w, d, h):
    if 'ends' not in K.has and h < .36: return None
    t = K.look['leg_m']; z = -d / 2 if h > .5 or 'ends' not in K.has else -d / 2; y0, y1 = t * 1.2, h - t * 1.2
    for i, s in enumerate((1, -1)): K.rod('brace_%d' % i, [(-w / 2, y0 if s > 0 else y1, z + .013 * s), (w / 2, y1 if s > 0 else y0, z + .013 * s)], (.034, .025), 'metal', section='square', up=(0, 1, 0), cap='none', cap_foot='none')
    K.rod('tie', [(-w / 2, h - t / 2, 0), (w / 2, h - t / 2, 0)], (t, t), 'metal', section='square', cap='none', cap_foot='none')


@part('stretcher', 'pole', 'crooked poles tied across')
def _pole(K, w, d, h):
    t = K.look['leg_m'] * .7; u = K.look['uneven_m']; r = lambda: K.rnd(-1, 1) * u; y = h * .36
    if 'ends' in K.has: return _beam(K, w, d, h)
    for s, side in SIDES: K.rod('tie_' + side, [(s * w / 2 * 1.05, y + r(), -d / 2 - .05), (s * w / 2 * 1.06, y + r(), 0), (s * w / 2 * 1.05, y + r(), d / 2 + .05)], (t, t), sides=5, bend=.05, rings=1)
    K.rod('tie_mid', [(-w / 2 - .06, y + .02, 0), (0, y + .02 + r(), r()), (w / 2 + .06, y + .02, 0)], (t, t), sides=5, bend=.05, rings=1)


# ------------------------------------------------------------------ tops
@part('top', 'rect', 'a plain board, its edges eased')
def _rect(K, w, d, h): t = K.look['board_m']; K.add('top', 'plate', 'top', (0, h - t, 0), size_m=[w, d], thick_m=t, lie=True, bevel_m=min(.012, t * .35), role='top')


@part('top', 'moulded', 'a polished slab over a carved and gilded edge')
def _moulded(K, w, d, h):
    t = K.look['board_m']; K.add('top', 'plate', 'top', (0, h - t, 0), outline='points', points=[[x * w / 2, y * d / 2] for x, y in ((-.94, -1), (.94, -1), (1, -.9), (1, .9), (.94, 1), (-.94, 1), (-1, .9), (-1, -.9))], thick_m=t, lie=True, bevel_m=t * .4, soft=True, role='top'); K.add('edge', 'plate', 'trim', (0, h - t - .024, 0), size_m=[w - .05, d - .05], thick_m=.026, lie=True, role='trim')


@part('top', 'framed', 'a panel floating in a mitred frame')
def _framed(K, w, d, h):
    t = max(.03, K.look['board_m'] * 1.1); b = min(.09, .16 * d); X, Z = w / 2, d / 2; y = h - t
    for id, P in (('front', [(-X, -Z), (X, -Z), (X - b, b - Z), (b - X, b - Z)]), ('right', [(X, -Z), (X, Z), (X - b, Z - b), (X - b, b - Z)]), ('rear', [(X, Z), (-X, Z), (b - X, Z - b), (X - b, Z - b)]), ('left', [(-X, Z), (-X, -Z), (b - X, b - Z), (b - X, Z - b)])):
        m = sum((min(p[1] for p in P), max(p[1] for p in P))) / 2; K.add('frame_' + id, 'plate', 'wood', (0, y, -m), outline='points', points=[list(p) for p in P], thick_m=t, lie=True, grain='x' if id in ('front', 'rear') else 'y', role='top')
    K.add('top', 'plate', 'top', (0, y + .004, 0), size_m=[w - 2 * b + .006, d - 2 * b + .006], thick_m=t - .010, lie=True, role='top', rests_on=['frame_left', 'frame_right', 'frame_front', 'frame_rear'])


@part('top', 'slab', 'a thick block with cut corners, metal on each of them and a patterned band along the front')
def _slab_top(K, w, d, h):
    t = K.look['board_m'] * (1.15 if w > 1.2 else 1); c = min(.10, .16 * d); P = [(-w / 2 + c, -d / 2), (w / 2 - c, -d / 2), (w / 2, -d / 2 + c), (w / 2, d / 2 - c), (w / 2 - c, d / 2), (-w / 2 + c, d / 2), (-w / 2, d / 2 - c), (-w / 2, -d / 2 + c)]
    K.add('top', 'plate', 'wood', (0, h - t, 0), outline='points', points=[list(p) for p in P], thick_m=t, lie=True, bevel_m=.018, role='top'); g = min(t * .92, .115)
    for i, (sx, sz) in enumerate(((1, 1), (1, -1), (-1, -1), (-1, 1))): a = math.degrees(math.atan2(sx, sz)); K.add('cap_%d' % i, 'crate', 'trim', (sx * (w / 2 - c / 2 - .008), h - t - .006, sz * (d / 2 - c / 2 - .008)), rot_deg=[0, round(a, 2), 0], size_m=[c * 1.42 + .02, t - .006, .05], batten_m=0, role='trim')
    for i, (z, r) in enumerate(((d / 2, 0), (-d / 2, 180))): K.add('band_%d' % i, 'plate', 'band', (0, h - t * .5 - g / 2 - .008, z + (.002 if z > 0 else -.002)), rot_deg=[0, r, 0], size_m=[w - 2 * c - .06, g * .9], thick_m=.012, role='trim', rests_on=['top'])


@part('top', 'drum', 'a thick round stone, its edge rolled')
def _drum_top(K, w, d, h):
    t = min(.075, .2 * h); n = 20 if w > .7 else 14; e = max(w, d); K.add('top', 'turned', 'top', (0, h - t, 0), turns=[['cylinder', .2, .93], ['cylinder', .6, 1], ['cylinder', .2, .95]], height_m=t, radius_m=e / 2, sides=n, role='top') if w < 1.4 * d else K.add('top', 'plate', 'top', (0, h - t, 0), outline='points', points=[[w / 2 * abs(math.cos(a)) ** .75 * (1 if math.cos(a) > 0 else -1), d / 2 * abs(math.sin(a)) ** .75 * (1 if math.sin(a) > 0 else -1)] for i in range(18) for a in ((i + .5) * TAU / 18,)], thick_m=t, lie=True, bevel_m=t * .3, soft=True, role='top')


@part('top', 'tray', 'a round tray of beaten metal with a raised rim')
def _tray(K, w, d, h):
    e = min(w, d) if w < 1.5 * d else d * 1.15; K.add('top', 'vessel', 'metal', (0, h - .045, 0), form='profile', profile=[[.80, 0], [.90, .25], [.985, 1]], size_m=[e, .055], sides=16, wall_m=.022, depth=.72, role='top')


@part('top', 'leaf', 'an oval with pointed ends, thin at its edge')
def _leaf_top(K, w, d, h):
    t = K.look['board_m']; n = 9; P = [(-w / 2 + w * i / n, -d / 2 * math.sin(math.pi * i / n) ** .72) for i in range(n)] + [(w / 2 - w * i / n, d / 2 * math.sin(math.pi * i / n) ** .72) for i in range(n)]; K.add('top', 'plate', 'top', (0, h, 0), rot_deg=[0, 0, 180], outline='points', points=[list(p) for p in P], thick_m=t, lie=True, bevel_m=t * .55, role='top')


# ------------------------------------------------------------------ heads of beds: w wide, their foot at y, against z
def _head_posts(K, w, h, z, t, **k):
    K.has.add('rear')
    for s, side in SIDES: K.rod('post_head_' + side, [(s * w / 2, 0, z - t / 2), (s * w / 2, h, z - t / 2)], (t, t), section='square', up=(0, 0, 1), role='leg', **k)


@part('head', 'slats', 'upright slats between two rails')
def _head_slats(K, w, y, z):
    t = K.look['leg_m']; h = y + K.S['back_h_m']; _head_posts(K, w, h + .03, z, t); a = y - .10; n = max(5, int(w / .16)); K.board('head_top', (-w / 2, h - .11, z - t * .85), (w / 2, h, z - t * .15), role='beam'); K.board('head_low', (-w / 2, a, z - t * .8), (w / 2, a + .07, z - t * .2), role='beam')
    for i in range(n): x = -w / 2 + w * (i + .5) / n * 1.0; K.board('slat_h_%d' % i, (x - .03, a + .066, z - t * .5 - .013), (x + .03, h - .106, z - t * .5 + .013), role='panel')


@part('head', 'crest', 'a padded panel under a gilded crest, between twisted posts')
def _head_crest(K, w, y, z):
    t = K.look['leg_m'] * 1.25; S = K.S; h = y + S['back_h_m']; K.has.add('rear')
    for s, side in SIDES: K.add('post_head_' + side, 'twist', 'wood', (s * w / 2, 0, z - t / 2), height_m=h + .10, thick_m=t, turn_deg=540, rings=7, blocks=[.30, .08]); K.add('knob_' + side, 'turned', 'trim', (s * w / 2, h + .098, z - t / 2), turns=[['taper', .3, .7, .55], ['taper', .5, .62, 1], ['taper', .45, 1, .35]], height_m=.10, radius_m=.045, sides=6, role='trim')
    K.board('head_rail_top', (-w / 2, h - .05, z - t * .8), (w / 2, h + .02, z - t * .2), role='beam'); K.pad('head_1', 'back_cushion', (0, y - .02, z - .012), (w - t * .9, h - y - .02, .05), lean_deg=0, corner_m=.012, corner_low_m=.012, crown_m=.02, bulge_m=0, puff_m=0, panel=[1, 1], buttons=[3, 1], seam='none', rests_on=['head_rail', 'post_head_left']); K.crest('crest', (0, h - .01, z - t * .5), w * .82, .26, 0)


@part('head', 'leaf', 'two stems meeting over the sleeper in a pointed arch, a leaf in it')
def _head_leaf(K, w, y, z):
    t = K.look['leg_m'] * 1.2; h = K.S['back_h_m']; K.has.add('rear'); e = z - t * .6
    for s, side in SIDES: K.rod('stem_head_' + side, [(s * (w / 2 + .05), 0, e, t * .7, t * .7), (s * w / 2, y * .7, e, t * 1.1, t * 1.1), (s * w * .505, y + h * .25, e, t, t), (s * w * .43, y + h * .55, e, t * .95, t * .95), (s * w * .22, y + h * .84, e, t * .85, t * .85), (s * -.01, y + h * 1.04, e, t * .5, t * .5)], (t, t), section='round', bend=0, up=(0, 0, 1), cap='none', role='leg')
    P = [(-.46, 0), (.46, 0), (.47, .24), (.38, .54), (.19, .80), (0, .95), (-.19, .80), (-.38, .54), (-.47, .24)]; K.add('head', 'plate', 'fabric' if K.look.get('leaf') == 'cloth' else 'wood', (0, y - .10, e), outline='points', points=[[p * w, q * (h + .10)] for p, q in P], thick_m=.028, bow_m=.03, grain='y', role='panel', rests_on=['stem_head_left', 'stem_head_right'])
    for i, k in enumerate((-.24, 0, .24)): K.rod('vein_%d' % i, [(k * w * .5, y - .08, e + .026, t * .6, t * .6), (k * w * .95, y + h * .30, e + .036, t * .55, t * .55), (k * w * .55, y + h * (.80 if k == 0 else .62), e + .020, t * .3, t * .3)], (t, t), 'trim', section='round', sides=5, bend=0, up=(0, 0, 1), cap='none', role='trim', rests_on=['head'])


@part('head', 'stepped', 'a stepped slab of stone with a metal rim')
def _head_stepped(K, w, y, z):
    K.has.add('rear'); T = .10; h = y + K.S['back_h_m']; q = lambda e: [(-w / 2 - .05 - e, 0), (w / 2 + .05 + e, 0), (w / 2 + .05 + e, h - .22 + e), (w * .34 + e, h - .22 + e), (w * .34 + e, h - .10 + e), (w * .18 + e, h - .10 + e), (w * .15 + e, h + e), (-w * .15 - e, h + e), (-w * .18 - e, h - .10 + e), (-w * .34 - e, h - .10 + e), (-w * .34 - e, h - .22 + e), (-w / 2 - .05 - e, h - .22 + e)]
    K.add('head', 'plate', 'wood', (0, 0, z - T / 2), outline='points', points=[list(p) for p in q(0)], thick_m=T, bevel_m=.018, role='panel'); K.add('rim', 'plate', 'trim', (0, .002, z - T - .008), outline='points', points=[list(p) for p in q(.022)], thick_m=.022, role='trim', rests_on=['head']); K.add('rear', 'plate', 'wood', (0, .002, z - T - .024), outline='points', points=[list(p) for p in q(-.006)], thick_m=.020, role='panel', rests_on=['rim']); K.add('badge', 'plate', 'band', (0, y + (h - y) * .42, z + .002), size_m=[w * .62, .115], thick_m=.014, role='trim', rests_on=['head'])


@part('head', 'stakes', 'sharpened stakes lashed side by side')
def _head_stakes(K, w, y, z):
    t = K.look['leg_m']; K.has.add('rear'); u = K.look['uneven_m']; r = lambda k=1.5: K.rnd(-k, k) * u; h = K.S['back_h_m']; n = max(5, int(w / .17))
    for i in range(n + 1): x = w * (i / float(n) - .5); q = y + h * (K.rnd(.62, .95) + .25 * (1 - abs(2.0 * i / n - 1))); K.rod('stake_%d' % i, [(x + r(), 0, z - t * .5), (x + r(), y, z - t * .5), (x + r(2), q - .12, z - t * .55, t * .85, t * .85), (x + r(3), q, z - t * .6, .008, .008)], (t, t), section='round', sides=5, bend=0, up=(0, 0, 1), role='leg')
    v = y + h * .45; K.rod('pole_head', [(-w / 2 - .08, v + r(), z + t * .25), (0, v + r(), z + t * .3), (w / 2 + .08, v + r(), z + t * .25)], (t * .7, t * .7), sides=5, bend=.06, rings=2); [K.lash('h%d' % i, (s * w / 2, v, z - t * .2), t * 1.15) for i, s in enumerate((1, -1))]; K.skull((0, v - .06, z + t * .6), .2)


@part('head', 'rails', 'a low rail of round bars on three sides')
def _head_rails(K, w, y, z):
    t = K.look['leg_m'] * .8; S = K.S; L = S['length_m']; h = y + S['back_h_m'] * .62; z1 = z - .02; q = dict(cap='none', cap_foot='none'); f = L * .36
    K.rod('rail_top', [(-w / 2, h - .06, z1 + f), (-w / 2, h, z1), (w / 2, h, z1), (w / 2, h - .06, z1 + f)], (t, t), section='round', bend=.05, rings=2)
    for i in range(6): x = -w / 2 + w * i / 5.0; K.rod('bar_%d' % i, [(x, y - .06, z1), (x, h, z1)], (t * .8, t * .8), up=(0, 0, 1), sides=5, **q)
    for s, side in SIDES: [K.rod('bar_%s_%d' % (side, j), [(s * w / 2, y - .06, z1 + f * k), (s * w / 2, h - .06 * k, z1 + f * k)], (t * .8, t * .8), up=(0, 0, 1), sides=5, **q) for j, k in enumerate((.48, .96))]

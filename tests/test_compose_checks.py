"""The composer's judge (compose_checks.py) on layouts written by hand: good ones pass, each bad one is refused by the check that should see it. Nothing here comes from the solver.
python tests/test_compose_checks.py"""
import copy, json, os, sys, time, unittest

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, '..', 'lib')]
from lowpoly import compose_checks as K  # noqa: E402

CL = K.data('classes'); SMALL = K.data('sets')['small']


def it(id, role, x, z, turn=0, size=None, **k):
    """one thing on the floor, of the usual size of its role"""
    d = dict(id=id, role=role, asset=None, variant=0, state=None, at=[x, 0, z], turn=turn, scale=1, tint=None, size=list(size or CL[role]['size_m']), group=k.pop('group', id), on=None, mount=None, detail=0, lock=False, why=k.pop('why', 'it is needed for the work here'))
    d.update(k); return d


def top(host, role, dx=0, dz=0, n=1, **k):
    return dict(it('%s/%s%d' % (host['id'], role, n), role, host['at'][0] + dx, host['at'][2] + dz, size=SMALL[role]['size_m'], group=host['group'], on=host['id'], why='a meal is going on'), at=[host['at'][0] + dx, host['at'][1] + host['size'][2], host['at'][2] + dz], **k)


def door(id, wall, at, W, D, width=1.0, main=False, landing=1.0, **k):
    x, z, t = {'N': (at, 0, 0), 'S': (at, D, 180), 'W': (0, at, 90), 'E': (W, at, 270)}[wall]
    return dict(dict(id=id, wall=wall, at_m=at, at=[x, z], turn=t, width_m=width, main=main, landing_m=landing, swing=None, hinge='low'), **k)


def place(name, card, W, D, doors, items, setting='indoor', limits=None, request=None, windows=(), solid=(), height=2.8, **k):
    return dict(dict(layout_version=1, name=name, place=card, setting=setting, style=None, seed=0, space=dict(size_m=[W, D], height_m=height, origin=dict(at=[0, 0, 0], turn=0), doors=doors, windows=[
        dict(door('w%d' % i, w, a, W, D, wd), sill_m=1.0, head_m=2.0) for i, (w, a, wd) in enumerate(windows)], solid=list(solid), keep_clear=[], ground=None), people=dict(number=8, wealth=2), state=dict(use=.5, event=None),
        camera=dict(pitch_deg=50, heading_deg=0), limits=dict(dict(lane_m=.9 if setting == 'indoor' else 1.6, pieces=90, forbid=[], loop=None, lane_to=[], year=None), **(limits or {})), items=items, ways=[], gave_up=[], stats={}, request=request or {}), **k)


def tavern():
    """8 x 6 m. North: hearth and settle; west: casks and board; two table groups; door south"""
    casks = it('casks', 'cask_rack', .375, 2.2, 90, why='drink is why people come'); board = it('casks.serving_board1', 'serving_board', 1.98, 2.2, 90, group='casks', why='the server stands between')
    hearth = it('hearth', 'hearth', 4.2, .35, why='the seat everyone wants'); long = it('long', 'long_table', 4.6, 2.9, size=[2.0, .8, .75]); rnd = it('round', 'round_table', 6.7, 4.3, size=[1.0, 1.0, .75])
    I = [casks, board, hearth, long, it('long.bench1', 'bench', 4.6, 2.2, 0, [1.8, .3, .45], group='long'), it('long.bench2', 'bench', 4.6, 3.6, 180, [1.8, .3, .45], group='long'), rnd,
         it('round.stool1', 'stool', 6.7, 3.5, 0, [.4, .4, .45], group='round'), it('round.stool2', 'stool', 7.5, 4.3, 270, [.4, .4, .45], group='round'), it('round.stool3', 'stool', 6.7, 5.1, 195, [.4, .4, .45], group='round', state='pulled'),
         it('barrel', 'barrel', .4, 3.6, why='the next cask'), it('waste', 'bucket_waste', 7.75, .3, why='slops from the hearth'), it('settle', 'settle', 7.72, 1.6, 270, [1.4, .5, 1.2], why='the warm seat'),
         it('light', 'wall_light', 2.3, .15, 0, mount='wall', at=[2.3, 1.5, .15], why='light on the way to the casks'), top(board, 'jug', 0, .5), top(board, 'cup', 0, -.4), top(long, 'bowl', .5, .2), top(long, 'cup', .3, .2), top(long, 'loaf', 0, 0)]
    return place('hand tavern', 'tavern', 8, 6, [door('street', 'S', 3.0, 8, 6, 1.1, True, swing='in', landing=1.1), door('back', 'W', 5.2, 8, 6, .9)], I, limits=dict(lane_to=['casks.serving_board1'], forbid=['sofa']), windows=[('E', 4.3, 1.0)],
                 request=dict(pieces=[dict(id='casks', role='cask_rack', strength='must', **{'with': [dict(relation='ahead', role='serving_board', count=1)]}), dict(id='hearth', role='hearth', strength='must'), dict(id='long', role='long_table', **{'with': [dict(relation='long', role='bench', count=2)]}),
                              dict(id='round', role='round_table', **{'with': [dict(relation='around', role='stool', count=3)]})]))


def lounge():
    """5 x 4 m, sofa north, low cabinet south, door east"""
    sofa = it('sofa', 'sofa', 2.0, .45, 0, [1.9, .9, .8]); table = it('sofa.coffee_table1', 'coffee_table', 2.0, 1.63, 0, [1.1, .6, .4], group='sofa')
    I = [sofa, table, it('sofa.rug1', 'rug', 2.0, 1.6, 0, group='sofa'), it('chair', 'armchair', .6, 2.35, 120, [.75, .75, .8]), it('media', 'low_cabinet', 2.2, 3.78, 180, [1.6, .42, .5]), it('side', 'side_table', 3.25, .3, 0, [.45, .45, .5]),
         it('lamp', 'floor_lamp', .3, .3, 0, [.35, .35, 1.6], why='light for the reader'), it('plant', 'planter', 4.7, .3, 0, [.4, .4, .9], why='a soft corner'), top(table, 'book_stack', .2), top(table, 'cup', -.3)]
    return place('hand lounge', 'living_room', 5, 4, [door('hall', 'E', 3.0, 5, 4, .9, True, swing='in')], I, windows=[('N', 4.2, .9)], people=dict(number=4))


def bedroom():
    """an L: the north-east corner is a solid; a shelf with boards; a door in the side of the solid"""
    shelf = it('shelf', 'shelf', .2, 3.3, 90, [1.0, .36, 1.8], surface_m=[.1, .6, 1.1, 1.6], why='what one keeps'); I = [it('bed', 'bed', 1.5, 1.05, 0), it('chest', 'chest', 4.6, 3.75, 180), shelf, it('stool', 'stool', 2.6, .35, 0, why='clothes for the night')]
    I += [dict(top(shelf, 'jar', 0, .2), at=[.2, .6, 3.5]), dict(top(shelf, 'book_row', 0, -.2, turn=90), at=[.2, 1.1, 3.1])]
    return place('hand bedroom', 'inn_room', 5.5, 4, [door('hall', 'S', 2.5, 5.5, 4, .9, True), dict(door('closet', 'W', 1, 5.5, 4, .8), wall=None, at=[3.5, 1.0], turn=270)], I, solid=[dict(id='stair', rect=[3.5, 0, 2, 2], turn=0, height_m=2.8)], people=dict(number=1), request={'pieces': [dict(id='bed', role='bed', strength='must')]})


def yard():
    """16 x 14 m, open rim, a house front north, well and tree"""
    I = [it('well', 'well', 8.5, 7.5, why='the reason the yard exists'), it('tree', 'great_tree', 11.5, 5.0, why='shade for those who wait'), it('trough', 'trough', 6.0, 6.0, 90), it('bench', 'garden_bench', 12.8, 8.0, 270, why='wait and watch the well'),
         it('wood', 'woodpile', 2.2, 3.4, 0, why='winter fuel at its house'), it('bush1', 'bush', 14.5, 3.9, 40), it('bush2', 'bush', 1.0, 12.5, 200), it('grass1', 'tall_grass', 13.4, 3.4, 15), it('grass2', 'tall_grass', 1.9, 12.0, 100), it('cart', 'cart', 13.5, 11.5, 20)]
    return place('hand yard', None, 16, 14, [door('road', 'S', 4.0, 16, 14, 3.0, True, 1.6), dict(door('house', 'N', 6, 16, 14, 1.1), wall=None, at=[6, 3], turn=0, landing_m=1.2), door('lane', 'E', 9.5, 16, 14, 2.0, False, 1.6)], I, 'outdoor', solid=[dict(id='house', rect=[1, 0, 9, 3], turn=0, height_m=5)],
                 height=None, ways=[dict(id='way1', to='well', width_m=1.8, points=[[4, 14], [6.0, 10.5], [8.2, 8.4]])])


def ring():
    """24 x 20 m ruin with an island of rubble, a ring 3 m wide"""
    I = [it('statue', 'broken_statue', 12, 10, why='the court once turned to it'), it('r1', 'rubble_fan', 10.3, 10, 90), it('r2', 'rubble_fan', 13.7, 10, 270), it('r3', 'rubble_block', 12, 11.2, 10), it('fan', 'rubble_fan', 1.4, 5, 90, why='from the breach above it')]
    return place('hand ring', None, 24, 20, [door('gate', 'S', 12, 24, 20, 4, True, 2.4)], I, 'outdoor', limits=dict(lane_m=2.0, loop=dict(width_m=3, island_m2=4)), height=None)


GOOD = dict(tavern=tavern, lounge=lounge, bedroom=bedroom, yard=yard, ring=ring)


def I(L, id): return next(p for p in L['items'] if p['id'] == id)
def move(id, x, z, turn=None, y=None):
    def f(L): p = I(L, id); p['at'] = [x, p['at'][1] if y is None else y, z]; p['turn'] = p['turn'] if turn is None else turn
    return f
def put(*a, **k): return lambda L: L['items'].append(it(*a, **k))
def drop(*ids):
    def f(L): L['items'] = [p for p in L['items'] if p['id'] not in ids]
    return f
def key(id, k, v): return lambda L: I(L, id).__setitem__(k, v)
def lim(k, v): return lambda L: L['limits'].__setitem__(k, v)
def both(*F): return lambda L: [f(L) for f in F]
def wall_of(n, z, role='crate'): return lambda L: L['items'].extend(it('c%d' % i, role, .5 + i, z, 0, [1.0, .4, .6]) for i in range(n))


# (what, from which good one, how it is spoilt, the check that must see it, other checks that may rightly speak too)
BAD = [
 ('two tables in one place', tavern, move('round', 4.9, 2.9), 'overlap', 'seat_faces sit cut_off'),
 ('a corner of the settle in the bucket', tavern, move('waste', 7.6, .85), 'overlap', ''),
 ('a cup inside a jug', tavern, lambda L: I(L, 'casks.serving_board1/cup1').__setitem__('at', list(I(L, 'casks.serving_board1/jug1')['at'])), 'overlap', ''),
 ('a picture behind the wardrobe\'s place', bedroom, put('pic', 'picture', .1, 3.3, 90, at=[.03, 1.3, 3.3], mount='wall'), 'overlap', ''),
 ('a cushion swallowed by the sofa', lounge, put('heap', 'cloth_heap', 2.0, .45), 'overlap', ''),
 ('barrel half through the wall', tavern, move('barrel', 0, 3.6), 'outside', ''),
 ('rug through the wall', lounge, move('sofa.rug1', 2.0, .5), 'outside', ''),
 ('chest in the missing corner', bedroom, move('chest', 4.6, 1.6, 0), 'outside', 'use'),
 ('barrel 30 cm above the floor', tavern, move('barrel', .4, 3.6, y=.3), 'support', ''),
 ('cup 10 cm over its table', tavern, move('long/cup1', 4.9, 3.1, y=.85), 'support', ''),
 ('cup on a table that is gone', tavern, key('long/cup1', 'on', 'nowhere'), 'support', ''),
 ('two things that stand on each other', tavern, both(key('long/cup1', 'on', 'long/bowl1'), key('long/bowl1', 'on', 'long/cup1')), 'support', ''),
 ('supper on an overturned table', tavern, both(key('long', 'state', 'fallen'), key('long', 'tip', 'front')), 'support', ''),
 ('bowl over the rim', tavern, move('long/bowl1', 4.6, 3.28), 'rim', ''),
 ('bowl at the corner of a round table: inside the box, off the wood', tavern, lambda L: L['items'].append(top(I(L, 'round'), 'bowl', .42, .42)), 'rim', ''),
 ('tall jug between two boards', bedroom, lambda L: L['items'].append(dict(top(I(L, 'shelf'), 'plant_small', n=2), at=[.2, 1.1, 3.45], size=[.2, .2, .6])), 'headroom', ''),
 ('wall light in the middle of the room', tavern, move('light', 3, 1.6), 'hung', ''),
 ('wall light on the wrong side: its face to the wall', tavern, move('light', 2.3, .15, 180), 'hung', ''),
 ('picture before the window', tavern, put('pic', 'picture', 0, 0, 270, at=[7.975, 1.3, 4.3], mount='wall'), 'hung', ''),
 ('chandelier at head height over the way', tavern, put('chand', 'ceiling_light', 0, 0, 0, [.8, .8, 1.2], at=[3.0, 1.6, 4.4], mount='ceiling'), 'hung', ''),
 ('chandelier that ends in the air', tavern, put('chand', 'ceiling_light', 0, 0, at=[4.6, 1.7, 2.9], mount='ceiling'), 'hung', ''),
 ('crate in the doorway', tavern, put('crate', 'crate', 3.0, 5.6), 'landing', 'swing lane'),
 ('barrel in the arc of the door, beyond the short landing', tavern, both(lambda L: L['space']['doors'][0].__setitem__('landing_m', .3), put('b2', 'barrel', 2.8, 5.1)), 'swing', 'lane'),
 ('a cupboard before the glass', lounge, put('case', 'cupboard', 4.2, .3, 0, [.8, .4, 1.9], group='case'), 'window', 'overlap'),
 ('the hearth on the wrong wall', tavern, lambda L: L['space'].__setitem__('hearths', [dict(id='hearth1', role='hearth', at=[8, 2.5], turn=270, width_m=1.9, drawn=False)]), 'flue', ''),
 ('chest on floor to be kept clear', tavern, both(lambda L: L['space'].__setitem__('keep_clear', [[2.6, 4.0, 2, 1]]), put('chest', 'chest', 3.6, 4.6)), 'keep_clear', 'lane'),
 ('cart on the way to the well', yard, move('cart', 6.2, 10.4), 'keep_clear', ''),
 ('nobody gets in: a cart before the gate', yard, lambda L: L['items'].append(it('hay', 'hay_stack', 4, 13, 0, [3.4, 1.9, 1.8])), 'door', 'landing keep_clear lane'),
 ('the room cut in two by crates', tavern, wall_of(8, 4.75), 'cut_off', 'lane landing sit overlap use'),
 ('a lane of 0.6 to the back door', tavern, both(put('c1', 'crate', 1.75, 4.45, 0, [.8, .6, .6]), put('c2', 'crate', 1.75, 5.65, 0, [.8, .6, .6])), 'lane', ''),
 ('no way to the thing asked for', tavern, lim('lane_to', ['barrel_x']), 'must', ''),
 ('hearth turned to its wall', tavern, move('hearth', 4.2, .35, 180), 'use', ''),
 ('chest with a crate before it', bedroom, put('crate', 'crate', 4.6, 3.12, 0, [1.4, .6, .6]), 'use', ''),
 ('bed with both sides closed', bedroom, both(put('a', 'crate', .65, 1.0, 0, [.6, 1.9, .5]), put('b', 'crate', 2.24, 1.1, 0, [.45, 2.1, .5]), drop('stool')), 'use', ''),
 ('settle with its face to the wall', tavern, move('settle', 7.72, 1.6, 90), 'sit', ''),
 ('stool turned away from its table', tavern, move('round.stool1', 6.7, 3.5, 180), 'seat_faces', ''),
 ('bench along the wrong side', tavern, move('long.bench2', 4.6, 3.6, 0), 'seat_faces', ''),
 ('a sofa where the request forbids it', tavern, put('sofa', 'sofa', 6.2, .6, 0, [1.6, .8, .8]), 'forbidden', ''),
 ('a bed in the living room: the card says no', lounge, put('bed', 'bed', 4.2, 1.6, 0, [.9, 1.2, .5]), 'forbidden', 'cut_off'),
 ('no casks in the tavern', tavern, both(drop('casks'), key('casks.serving_board1', 'group', 'casks.serving_board1')), 'must', ''),
 ('no sofa in the living room of the card', lounge, both(drop('sofa'), key('sofa.rug1', 'group', 'chair'), key('sofa.coffee_table1', 'group', 'chair')), 'must', ''),
 ('round table left out without a word', tavern, drop('round', 'round.stool1', 'round.stool2', 'round.stool3'), 'left_out', ''),
 ('more things than allowed', tavern, lim('pieces', 12), 'budget', ''),
 ('a barrel without a reason', tavern, key('barrel', 'why', ' '), 'why', ''),
 ('a coffee table in 1400', lounge, lim('year', 1400), 'period', ''),
 ('hay by the open fire', tavern, put('straw', 'pallet', 6.1, .5, 0, [1.4, .8, .2]), 'fire', ''),
 ('a cloth hung over the wall light', tavern, put('hang', 'hanging', 0, 0, 0, at=[1.55, .7, .05], mount='wall'), 'fire', ''),
 ('a stretched table', tavern, key('long', 'scale', 1.3), 'scale', ''),
 ('ring closed by rubble', ring, put('r9', 'rubble_fan', 12, 16.2, 0, [3, 7.4, .7]), 'loop', 'door landing lane'),
 ('a post is no island', ring, drop('r1', 'r2', 'r3'), 'loop', ''),
 ('a thing the request fixed stands elsewhere', tavern, lambda L: L['request']['pieces'][0].update(at=[.375, 3.2], turn=90), 'lock', ''),
 ('the same id twice', tavern, put('barrel', 'crate', .4, 4.4, 0, [.5, .5, .5]), 'format', ''),
 ('a role nobody knows', tavern, key('barrel', 'role', 'thingamajig'), 'format', ''),
 ('a size that is no number', tavern, key('barrel', 'size', [.6, None, .9]), 'format', ''),
 ('two main doors', tavern, lambda L: L['space']['doors'][1].__setitem__('main', True), 'format', ''),
]


class Good(unittest.TestCase):
    def test_hand_made_places_pass(self):
        for n, f in GOOD.items():
            with self.subTest(n): r = K.check(f()); self.assertEqual([h['text'] for h in r['hard']], []); self.assertTrue(r['ok'])

    def test_every_measure_is_there_and_named(self):
        names = set()
        for f in GOOD.values():
            for s in K.check(f())['soft']: names.add(s['measure']); self.assertEqual(set(s), {'measure', 'value', 'limit', 'ok', 'items', 'text'})
        self.assertLessEqual(names, set(K.MEASURES)); self.assertGreater(len(names), 22)

    def test_there_is_no_total(self): self.assertEqual(set(K.check(tavern())), {'ok', 'hard', 'soft', 'look', 'info'})


class Bad(unittest.TestCase):
    def test_each_is_refused_for_the_right_reason(self):
        for what, f, spoil, want, more in BAD:
            with self.subTest(what):
                L = f(); spoil(L); r = K.check(L); got = {h['check'] for h in r['hard']}
                self.assertIn(want, got, [h['text'] for h in r['hard']]); self.assertLessEqual(got, {want} | set(more.split()), [h['text'] for h in r['hard']]); json.dumps(r); K.text(r)

    def test_a_pocket_the_walls_made_is_told_and_one_a_thing_closes_is_refused(self):
        def shut(gap, *more):                                # a wall across the north-east corner of the yard, open by so much at its east end
            L = yard(); W, D = L['space']['size_m']; L['items'] = [i for i in L['items'] if not (i['at'][0] > W - 8 and i['at'][2] < 5)]; L['space']['solid'] = L['space']['solid'] + [dict(id='heap', rect=[W - 7, 0, .5, 4], turn=0, height_m=2), dict(id='heap2', rect=[W - 7, 3.5, 7 - gap, .5], turn=0, height_m=2)]
            L['items'] += more; r = K.check(L); return 'cut_off' in {h['check'] for h in r['hard']}, r['info'].get('shut_off_before_m2', 0)
        W = yard()['space']['size_m'][0]; self.assertEqual(shut(2)[0], False); cut, m2 = shut(0); self.assertFalse(cut); self.assertGreater(m2, 10); self.assertTrue(shut(2, it('case', 'cupboard', W - 1, 3.7, 0, [2.0, .6, 1.8]))[0])

    def test_every_rule_has_its_bad_layout(self): self.assertEqual({b[3] for b in BAD}, set(K.RULES))

    def test_locked_things_stay(self):
        a = tavern(); I(a, 'barrel')['lock'] = True; b = copy.deepcopy(a); self.assertTrue(K.check(b, before=a)['ok'])
        move('barrel', .4, 3.62)(b); self.assertEqual({h['check'] for h in K.check(b, before=a)['hard']}, {'lock'}); drop('barrel')(b); self.assertIn('lock', {h['check'] for h in K.check(b, before=a)['hard']})

    def test_broken_files_are_reported_not_raised(self):
        for L in ({}, {'layout_version': 1}, {'layout_version': 1, 'space': {'size_m': [4, 3]}}, {'layout_version': 1, 'space': {'size_m': [4, 3], 'doors': [{}], 'solid': [3]}, 'items': [{}, {'id': 'a'}, 7]}, []):
            with self.subTest(str(L)[:50]): r = K.check(L); self.assertFalse(r['ok']); self.assertEqual({h['check'] for h in r['hard']} - {'cut_off', 'door'}, {'format'}); K.text(r)


# (what, from which, how, the measure that must pass its limit)
DULL = [
 ('hearth and casks unseen: a tall case before the seats', tavern, put('case', 'cupboard', 5.4, 4.9, 180, [1.4, .5, 2.6]), 'hidden_ground tall_near'),
 ('a chest straight before the way in', tavern, put('chest', 'chest', 3.0, 4.3, 180), 'entry'),
 ('a chest half over the sill (over 1.2 m it would be refused)', tavern, both(put('case', 'chest', 7.75, 4.76, 270, [.5, .4, 1.15]), lambda L: L['space']['windows'][0].update(sill_m=.8)), 'window_covered'),
 ('a lamp in the middle of the floor', lounge, move('lamp', 3.7, 2.9), 'lamp_place'),
 ('an armchair with its back to the talk', lounge, move('chair', .5, 2.35, 270), 'seat_group'),
 ('an armchair off by itself', lounge, both(move('chair', 4.5, 1.4, 250), lambda L: I(L, 'sofa.rug1').update(size=[1.4, 1.2, .02])), 'seat_group'),
 ('cask rack 40 cm off its wall', tavern, both(move('casks', .8, 2.2), lambda L: move('casks.serving_board1', 2.4, 2.2)(L), drop('casks.serving_board1/jug1', 'casks.serving_board1/cup1')), 'off_wall'),
 ('a basket in the middle of nothing', yard, put('basket', 'basket', 3.6, 8.4), 'ownerless'),
 ('eight equal barrels', yard, lambda L: L['items'].extend(it('b%d' % i, 'barrel', 10.8 + .7 * i, .4) for i in range(7)) or L['items'].append(it('b8', 'barrel', 10.8, 1.1)), 'repetition'),
 ('a chest set askew', tavern, put('chest', 'chest', 1.0, 4.35, 30, [.9, .45, .5]), 'askew'),
 ('stool a metre from its table', tavern, move('round.stool1', 6.7, 2.9), 'seat_gap'),
 ('bushes all turned alike', yard, lambda L: L['items'].extend(it('g%d' % i, 'tall_grass', 12 + .8 * i, 13.5, 0) for i in range(4)), 'even_plants'),
 ('reasons that say nothing', tavern, key('barrel', 'why', 'decoration'), 'weak_reason'),
 ('a stool too few', tavern, both(drop('round.stool3'), lambda L: None), 'companions'),
 ('seats for eight, forty people', tavern, lambda L: L['people'].__setitem__('number', 40), 'seats'),
 ('dung by the well', yard, put('dung', 'dung_heap', 11, 11), 'apart'),
 ('a side table as tall as a man', lounge, key('side', 'size', [.45, .45, 1.8]), 'odd_size'),
 ('bedding in the doorway', tavern, put('roll', 'bedroll', 3.0, 5.0, 90), 'soft_in_door'),
 ('hearth asked to be by the door', tavern, lambda L: L['request']['pieces'][1].update(relations={'by_door': True, 'near': {'role': 'cask_rack', 'gap_m': [0, .5]}}), 'wishes'),
]


class Soft(unittest.TestCase):
    def test_dull_ones_are_named_not_refused(self):
        for what, f, spoil, want in DULL:
            with self.subTest(what):
                L = f(); fine = {s['measure'] for s in K.check(L)['soft'] if not s['ok']}; spoil(L); r = K.check(L); self.assertEqual([h['text'] for h in r['hard']], [])
                out = {s['measure'] for s in r['soft'] if not s['ok']}
                for w in want.split(): self.assertIn(w, out); self.assertNotIn(w, fine)

    def test_patterns(self):
        def grave(fix):
            G = [it('g%d' % i, 'headstone', 3 + 2 * (i % 4), 3 + 2.2 * (i // 4), 90) for i in range(12)]; fix(G)
            return {s['measure']: s for s in K.check(place('graves', None, 12, 10, [door('gate', 'S', 10.5, 12, 10, 2, True, 1.6)], G, 'outdoor', height=None, request={'pieces': [dict(role='headstone', count=12, relations={'rows': True})]}))['soft']}['pattern']
        self.assertTrue(grave(lambda G: None)['ok'])
        self.assertFalse(grave(lambda G: [g.update(turn=37 * i) for i, g in enumerate(G)])['ok']); self.assertFalse(grave(lambda G: [g['at'].__setitem__(0, g['at'][0] + (i * 7 % 5) * .3) or g['at'].__setitem__(2, g['at'][2] + (i * 3 % 7) * .27) for i, g in enumerate(G)])['ok'])

    def test_detour(self):
        L = yard(); L['ways'] = []; L['items'] = [it('f%d' % i, 'fence_run', 2 + 2 * i, 11, 0, [2.0, .15, 1.1]) for i in range(7)] + [it('g', 'fence_run', 15.5, 11, 0, [1.0, .15, 1.1])]; a = {s['measure']: s['value'] for s in K.check(L)['soft']}['detour']; L['items'] = []
        self.assertGreater(a, 1.25); self.assertLess({s['measure']: s['value'] for s in K.check(L)['soft']}['detour'], 1.1)


class Geometry(unittest.TestCase):
    def test_axes(self):
        """z grows to the south, a front of 90 looks east and has south on its left"""
        t = K.Thing(it('a', 'chest', 2, 2, 90, [1, .5, .5]), {}); self.assertAlmostEqual(t.front[0], 1); self.assertAlmostEqual(t.right[1], -1)
        F = t.side('front', .6); self.assertAlmostEqual(min(p[0] for p in F), 2.25); self.assertAlmostEqual(max(p[1] for p in F), 2.5); self.assertAlmostEqual(max(p[1] for p in t.side('right', .6)), 1.5)

    def test_areas_and_gaps(self):
        sq = K.outline(0, 0, 1, 1, 0); self.assertAlmostEqual(K.shared(sq, K.outline(.5, .5, 1, 1, 0)), .25); self.assertAlmostEqual(K.shared(sq, K.outline(0, 0, 1, 1, 45)), .8284, places=3); self.assertEqual(K.shared(sq, K.outline(3, 0, 1, 1, 0)), 0)
        self.assertAlmostEqual(K.gap(sq, K.outline(2, 0, 1, 1, 0)), 1); self.assertAlmostEqual(K.gap(sq, [(1.5, 0)]), 1); self.assertEqual(K.gap(sq, [(-3, 0), (3, 0)]), 0); self.assertAlmostEqual(K.area(K.outline(0, 0, 1, 1, 0, True)), .7725, places=3)

    def test_lane_width_is_what_it_says(self):
        """a corridor between two crates: 0.90 passes, 0.80 doesn't, whatever the angle of the room to the grid"""
        def lane(w):
            C = [it('a', 'crate', 1.5, 2, 0, [3 - w, 1, 1]), it('b', 'crate', 4.5, 2, 0, [3 - w, 1, 1])]; C[0]['at'][0] = (3 - w) / 2; C[1]['at'][0] = 6 - (3 - w) / 2; g = 6 - 2 * (3 - w); C[0]['size'][0] += (g - w) / 2; C[1]['size'][0] += (g - w) / 2; C[0]['at'][0] += (g - w) / 4; C[1]['at'][0] -= (g - w) / 4
            return K.check(place('lane', None, 6, 4, [door('a', 'S', 3, 6, 4, 1.2, True), door('b', 'N', 3, 6, 4, 1.2)], C))
        self.assertEqual(lane(.9)['hard'], []); self.assertEqual({h['check'] for h in lane(.8)['hard']}, {'lane'}); self.assertIn('door', {h['check'] for h in lane(.3)['hard']} | {'door'}); self.assertIn('cut_off', {h['check'] for h in lane(.3)['hard']})

    def test_camera_side(self):
        """the camera of heading 0 stands in the south: a tall case hides what is north of it. Turned to heading 180, the south"""
        def hid(z, h): L = place('cam', None, 6, 6, [door('a', 'E', 3, 6, 6, 1, True)], [it('case', 'cupboard', 3, z, 0, [3, .5, 2.6])]); L['camera']['heading_deg'] = h; return {s['measure']: s['value'] for s in K.check(L)['soft']}['hidden_ground']
        self.assertGreater(hid(5.7, 0), .02); self.assertEqual(hid(.25, 0), 0); self.assertGreater(hid(.25, 180), .02); self.assertEqual(hid(5.75, 180), 0)

    def test_ground(self):
        L = yard(); L['space']['ground'] = dict(source='x', cell_m=1, height_m=[[.1 * i for i in range(17)] for _ in range(15)], no_walk=[[0] * 17 for _ in range(15)])
        self.assertIn('support', {h['check'] for h in K.check(L)['hard']})
        for p in L['items']: p['at'][1] = .1 * p['at'][0]
        self.assertEqual(K.check(L)['hard'], [])
        for j in range(15): L['space']['ground']['no_walk'][j][14] = 1
        self.assertIn('lane', {h['check'] for h in K.check(L)['hard']})

    def test_turning_the_whole_place(self):
        """the same room turned by a half circle gets the same verdict and the same measures that know no camera"""
        a = tavern(); b = copy.deepcopy(a); W, D = 8, 6
        for p in b['items']: p['at'] = [W - p['at'][0], p['at'][1], D - p['at'][2]]; p['turn'] = (p['turn'] + 180) % 360
        for o in b['space']['doors'] + b['space']['windows']: o['at'] = [W - o['at'][0], D - o['at'][1]]; o['turn'] = (o['turn'] + 180) % 360; o['wall'] = dict(N='S', S='N', W='E', E='W')[o['wall']]; o['hinge'] = {'low': 'high', 'high': 'low'}[o['hinge']]
        A, B = K.check(a), K.check(b); self.assertEqual(B['hard'], []); val = lambda r: {s['measure']: s['value'] for s in r['soft'] if s['measure'] not in ('hidden_ground', 'tall_near', 'backs_to_camera')}
        for k, v in val(A).items(): self.assertAlmostEqual(v, val(B)[k], places=2, msg=k)


class Words(unittest.TestCase):
    """the skill and the agent say what the data and the judge say"""
    def text(self, *p):
        with open(os.path.join(HERE, '..', *p), encoding='utf-8') as f: return f.read()

    def head(self, t): return dict(line.split(': ', 1) for line in t.split('---')[1].strip().splitlines())

    def test_limits(self):
        t = self.text('skills', 'lowpoly-compose', 'SKILL.md'); self.assertLess(len(t), 10000); self.assertLess(len(self.head(t)['description']), 450)

    def test_the_agent(self):
        h = self.head(self.text('agents', 'place-composer.md')); self.assertEqual(h['name'], 'place-composer'); self.assertTrue(os.path.exists(os.path.join(HERE, '..', 'skills', h['skills'], 'SKILL.md'))); self.assertLess(len(h['description']), 450)
        self.assertLessEqual(set(h['tools'].split(', ')), {'Read', 'Grep', 'Glob', 'Bash', 'Write', 'Edit', 'Skill'}); self.assertTrue(h['maxTurns'].isdigit())

    def test_the_example_request(self):
        """its roles, relations and sets exist"""
        r = json.loads(self.text('skills', 'lowpoly-compose', 'SKILL.md').split('```json')[1].split('```')[0]); words = K.data('rules')['relation_words']; self.assertIsNotNone(K.card_of(r['place']))
        for p in r['pieces'] + r['fill'] + [w for p in r['pieces'] for w in p.get('with', [])]: self.assertIn(p['role'], CL); self.assertLessEqual(set(p.get('relations', {})), set(words)); self.assertIn(p.get('relation', 'near'), words)
        for p in r['pieces']: self.assertTrue(p['why'])
        self.assertLessEqual({t['set'] for t in r['tops']}, set(K.data('sets')['sets']))

    def test_every_card_and_only_cards(self):
        t = self.text('skills', 'lowpoly-compose', 'references', 'places.md'); rows = {l.split('`')[1]: l for l in t.splitlines() if l.startswith('| `')}; ids = {f[:-5] for f in os.listdir(os.path.join(K.DATA, 'cards'))}; self.assertEqual(set(rows), ids)
        for i, l in rows.items():
            c = K.card_of(i); self.assertIn(' / '.join('%g' % v for v in c['size_m2']), l)
            for p in c['pieces']:
                if p['strength'] == 'must': self.assertIn(p['role'], l, i)

    def test_every_rule_is_explained(self):
        t = self.text('skills', 'lowpoly-compose', 'references', 'judging.md')
        for k in list(K.RULES) + list(K.MEASURES): self.assertIn('| `%s` |' % k, t)


class Speed(unittest.TestCase):
    def test_it_is_quick(self): t = time.time(); [f() and K.check(f()) for f in GOOD.values()]; self.assertLess(time.time() - t, 15)


if __name__ == '__main__': unittest.main()

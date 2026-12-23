"""Sound and bad cases for every rule of str_support.py that spares a piece: a rule that spares must not spare the bad neighbour of what it was made for.
CASES: {rule: {name: ('ok' | 'bad' | 'warn', species)}}; ok = plausible, bad = refused (or tips over under 5 degrees), warn = strained at least (openings are never refused). Used by test_str_checks.py."""
import copy, math
import str_cases as C

RULES = {'par': 'a low wall and a parapet need no cross walls', 'chim': 'a chimney stands on its own stack', 'open': 'openings above one another count once', 'lean': 'a lean is the whole wall moving, not a batter', 'thin': 'a thin piece gets columns of its own', 'touch': 'furniture: a hair of a gap is a joint, a finger is not', 'tie': 'a tie bears only itself', 'round': 'round poles', 'cab': 'a cabinet is one box', 'stem': 'a stem on its foot', 'gen': 'domes and lintels', 'own': 'walls that touch are each as high as themselves'}
CASES = {k: {} for k in RULES}

box = C.box
W = lambda **k: dict({'id':'w', 'shape':'wall', 'material':'stone', 'thick_m':.4, 'foot_m':0}, **k)
rect = lambda w, d, x = 0, z = 0:[[x-w/2, z-d/2], [x+w/2, z-d/2], [x+w/2, z+d/2], [x-w/2, z+d/2]]
def B(*P): return {'scn_version':1, 'name':'Judged', 'kind':'building', 'materials':{'stone':{'motif':'rubble_wall', 'tile_m':4.0}, 'ash':{'motif':'ashlar', 'tile_m':4.0}, 'oak':{'motif':'boards', 'tile_m':4.0}}, 'bases':{'a':{'pieces':list(P)}}}
sp = lambda P, **k:C.species(P, **k); F = lambda P:C.species(P, kind='furniture')
rod = lambda id, a, b, s, **k:dict({'id':id, 'shape':'bent_rod', 'material':'oak', 'points':[a, b], 'size_m':s, 'role':'beam'}, **k)
def tilt(b, deg, ax=0): r = [0, 0, 0]; r[ax] = deg; b = dict(b, rot_deg=r); return b
def _put(how, n, s): k, name = n.split(' ', 1); CASES[k][name] = (how, s)
def bad(n, s): _put('bad', n, s)
def ok(n, s): _put('ok', n, s)
def warn(n, s): _put('warn', n, s)


bad('par long 4 m wall', B(W(path=[[-15, 0], [15, 0]], height_m=4)))
bad('par stacked courses', sp([box('c%d'%i, 'brick', (-6, 6), (1.2*i, 1.2*i+1.2), (-.1, .1), 'wall') for i in range(3)]))
bad('par 5 cm brick 1.25 high', sp([box('w', 'brick', (-6, 6), (0, 1.25), (-.025, .025), 'wall')]))
bad('par tall thin unbraced', sp([box('w', 'brick', (-4, 4), (0, 5), (-.15, .15), 'wall')]))
ok('par garden wall', B(W(path=[[-15, 0], [15, 0]], height_m=1.2, thick_m=.3)))
def crest(h, m, w=.9): return B(W(id='c', path=[[-15, 0], [15, 0]], height_m=6, thick_m=2.0), dict(W(id='p', path=[[-15, -.7], [15, -.7]], height_m=h, thick_m=.45, at=[0, 6, 0], rests_on=['c']), crest={'type': 'square', 'merlon_m': [w, m], 'gap_m': .6}))
ok('par merlons on a breast wall', crest(.55, .8))
warn('par merlons of a man and a half', crest(.55, 2.4))
warn('par merlons on a wall over head height', crest(2.0, .8))
ok('par garden wall w footing', B(W(path=[[-15, 0], [15, 0]], height_m=1.2, thick_m=.3, foot_m=-.4)))
ok('par curtain wall+parapet', B(W(id='c', path=[[-15, 0], [15, 0]], height_m=6, thick_m=2.0), W(id='p', path=[[-15, -.7], [15, -.7]], height_m=1.2, thick_m=.4, at=[0, 6, 0], rests_on=['c'])))

keep = W(id='keep', path=rect(9, 9), height_m=8, thick_m=1.1); wing = lambda h, t, l=5.0, **k: dict(W(id='wing', path=[[4.4, 0], [4.4 + l, 0]], height_m=h, thick_m=t), **k)
ok('own a low thin wall against a keep', B(keep, wing(2.2, .6, 2.5)))
bad('own a thin wall as high as the keep', B(keep, wing(8, .4)))
bad('own a thin wall a little lower', B(keep, wing(7.2, .35)))
bad('own low thin courses to the same height', B(keep, wing(2.4, .35), *[wing(2.0, .35, at=[0, 2.4 + 2 * i, 0], id='c%d' % i, rests_on=['wing' if not i else 'c%d' % (i - 1)]) for i in range(3)]))

shell = {'id':'shell', 'shape':'wall', 'material':'oak', 'path':rect(6, 4), 'height_m':2.6, 'thick_m':.12}
st = [{'id':'stack', 'shape':'wall', 'material':'stone', 'path':rect(1.2, 1, 3.2), 'height_m':2.6, 'thick_m':.4, 'foot_m':-.3}, {'id':'up', 'shape':'wall', 'material':'stone', 'over':'stack', 'height_m':2.5, 'thick_m':.4}]
ok('chim beside light wall', B(shell, *st))
ok('chim through light wall', B(shell, *[dict(st[0], path=rect(1.2, 1, 3.0)), st[1]]))
bad('chim stone storey joined to it', B(shell, *st, {'id':'top', 'shape':'wall', 'material':'stone', 'path':rect(6, 4), 'at':[0, 2.6, 0], 'height_m':2.6, 'thick_m':.5}))
bad('chim over a thin stack, much wider', B(dict(shell, path=rect(6, 4)), dict(st[0], path=rect(.9, .9, 2.4), thick_m=.3), dict(st[1], inset_m=-1.2, thick_m=.4)))
bad('chim stone on boards', B(shell, {'id':'top', 'shape':'wall', 'material':'stone', 'over':'shell', 'height_m':2.6, 'thick_m':.5}))

def op(*O, h=6, w=6, wd=1.2, ht=1.2, x=()): return B(W(path=rect(w, 5), height_m=h, thick_m=.5, openings=[{'id':'o%d'%i, 'side':2, 'at_m':a, 'size_m':[wd, ht], 'sill_m':y} for i, (a, y) in enumerate(O)]), *x)
FL = [{'id':'f%d'%i, 'shape':'slab', 'material':'oak', 'inside':'w', 'level_m':y} for i, y in enumerate((3, 6))]
ok('open three storeys aligned', op(*[(a, y) for a in (.9, 4.1) for y in (.9, 3.9, 6.9)], h=9, wd=.95, x=FL))
ok('open storeys offset', op((.9, .9), (4.1, .9), (2.5, 3.9), h=6, wd=.95, x=FL[:1]))
warn('open checkerboard in a storey', op((.7, .3), (3.0, .3), (1.85, 1.55), (4.15, 1.55), h=3.2, wd=1.1, ht=1.1))
warn('open many side by side', op((.7, .9), (1.9, .9), (3.1, .9), (4.25, .9), h=3, wd=1.1))
warn('open two rows touching', op((.6, .3), (1.75, 1.0), (2.9, .3), (4.05, 1.75), h=3.2, wd=1.1, ht=1.0))

bad('lean free wall', sp([tilt(box('w', 'rubble', (-3, 3), (0, 3), (-.3, .3), 'wall'), 14)]))
bad('lean one wall of a room', sp([box('l', 'rubble', (-3, -2.5), (0, 3), (-2.5, 2.5), 'wall'), box('r', 'rubble', (2.5, 3), (0, 3), (-2.5, 2.5), 'wall'), box('b', 'rubble', (-2.5, 2.5), (0, 3), (-2.5, -2), 'wall'), tilt(box('f', 'rubble', (-2.5, 2.5), (0, 3), (2, 2.5), 'wall'), 20)]))
bad('lean tower 8 deg', sp([dict(tilt(box('t', 'rubble', (-2, 2), (-.4, 14), (-2, 2), 'body'), 8, 2))], cls='tower'))
bad('lean tall wall with return', sp([tilt(box('w', 'rubble', (-3, 3), (0, 4), (-.3, .3), 'wall'), 18), box('r', 'rubble', (-3.4, -2.8), (0, 4), (-2.5, -.3), 'wall')]))
ok('lean batter', B({'id':'t', 'shape':'wall', 'material':'stone', 'round_m':2.5, 'sides':12, 'height_m':5, 'thick_m':1.3, 'top_thick_m':.8}))
ok('lean low wing and chimney', B(W(id='s', path=rect(8, 6), height_m=3.9, thick_m=.5), W(id='g', path=rect(4, 4, 6, 0), height_m=2.6, thick_m=.5), W(id='c', path=rect(1.4, 1.4, -4.5, 0), height_m=7, thick_m=.5)))

deck = [box('deck', 'oak', (-2, 2), (0, .3), (-2, 2), 'floor')]
wallb = [box('w', 'ashlar', (-3, 3), (0, 3), (-.5, .5), 'wall')]
bad('thin finial 16 cm beside', sp(wallb+[box('fin', 'oak', (3.16, 3.2), (1.5, 2.6), (-.02, .02), 'post')]))
bad('thin rail 12 cm above', sp(wallb+[box('rail', 'oak', (-2.5, 2.5), (3.12, 3.16), (-.02, .02), 'beam')]))
bad('thin finial 10 cm above', sp(wallb+[box('fin', 'oak', (-.02, .02), (3.1, 4), (-.02, .02), 'post')]))
bad('thin ladder hung in air', sp(wallb+[box('lad', 'oak', (1, 1.04), (.5, 2.6), (.72, .76), 'post')]))
ok('thin finial on top', sp(wallb+[box('fin', 'oak', (-.02, .02), (3, 4), (-.02, .02), 'post')]))
ok('thin rail on posts', sp(wallb+[box('p%d'%i, 'oak', (x-.05, x+.05), (3, 3.9), (-.05, .05), 'post') for i, x in enumerate((-2.5, -1.25, 0, 1.25, 2.45))]+[box('rail', 'oak', (-2.55, 2.55), (3.9, 3.98), (-.04, .04), 'beam')]))

sides = [box('l', 'oak', (-.5, -.47), (0, 1.8), (-.15, .15), 'body'), box('r', 'oak', (.47, .5), (0, 1.8), (-.15, .15), 'body'), box('cap', 'oak', (-.5, .5), (1.8, 1.83), (-.15, .15), 'top')]
sh = lambda a, b, t = .025:box('shelf', 'oak', (a, b), (.9, .9+t), (-.14, .14), 'floor')
ok('touch shelf housed', F(sides+[sh(-.47, .47)]))
ok('touch shelf 2 mm short', F(sides+[sh(-.468, .468)]))
bad('touch shelf 12 mm short', F(sides+[sh(-.458, .458)]))
bad('touch shelf held one end', F(sides+[sh(-.47, .3)]))
bad('touch top hovers 4 cm', F([box('l%d%d'%(x, z), 'oak', (x*.5-.03, x*.5+.03), (0, .7), (z*.3-.03, z*.3+.03), 'leg') for x in (-1, 1) for z in (-1, 1)]+[box('top', 'oak', (-.6, .6), (.74, .78), (-.4, .4), 'top')]))
T = C.table(); T1 = copy.deepcopy(T); P = T1['bases']['b']['pieces']; P[:] = [p for p in P if not p['id'].startswith('leg1')]
bad('touch table legs on one side', T1)
ok('touch table', T)
ok('touch C table with foot', F([box('foot', 'oak', (-.3, .25), (0, .04), (-.2, .2), 'foot'), box('stem', 'oak', (-.3, -.26), (.04, .55), (-.2, .2), 'post'), box('top', 'oak', (-.3, .2), (.55, .58), (-.2, .2), 'top')]))

legs = [box('l%d%d'%(x, z), 'oak', (x*.85-.03, x*.85+.03), (0, .7), (z*.3-.03, z*.3+.03), 'leg') for x in (-1, 1) for z in (-1, 1)]
tab = lambda t, *m:F(legs+[box('top', 'oak', (-.95, .95), (.7, .7+t), (-.4, .4), 'top')]+list(m))
ok('tie 35 mm', tab(.05, box('tie', 'oak', (-.82, .82), (.2, .24), (-.32, -.28), 'beam')))
bad('tie 12 mm', tab(.05, box('tie', 'oak', (-.82, .82), (.2, .212), (-.32, -.28), 'beam')))
bad('tie top of 2 cm unloaded', tab(.02))
bad('tie seat board 2.4 m x 3 cm', F([box('a', 'oak', (-1.2, -1.1), (0, .41), (-.15, .15), 'leg'), box('b', 'oak', (1.1, 1.2), (0, .41), (-.15, .15), 'leg'), box('seat', 'oak', (-1.2, 1.2), (.41, .44), (-.17, .17), 'top')]))
bad('tie shelf 1.8 m x 2 cm', F([box('l', 'oak', (-.93, -.9), (0, 1.8), (-.15, .15), 'body'), box('r', 'oak', (.9, .93), (0, 1.8), (-.15, .15), 'body'), sh(-.9, .9, .02), box('cap', 'oak', (-.93, .93), (1.8, 1.86), (-.15, .15), 'top')]))
bad('tie loaded', tab(.05, box('tie', 'oak', (-.82, .82), (.2, .222), (-.32, -.28), 'beam'), box('blk', 'oak', (-.6, .6), (.222, .5), (-.35, -.25), 'body')))

ok('round 4 cm rail', tab(.05, rod('tie', [-.82, .25, -.3], [.82, .25, -.3], [.04, .04])))
bad('round flat bar 60x8 mm loaded', tab(.05, rod('tie', [-.82, .25, -.3], [.82, .25, -.3], [.06, .008], section='soft'), box('blk', 'oak', (-.6, .6), (.254, .5), (-.35, -.25), 'body')))
bad('round 14 mm loaded', tab(.05, rod('tie', [-.82, .25, -.3], [.82, .25, -.3], [.014, .014]), box('blk', 'oak', (-.6, .6), (.257, .5), (-.35, -.25), 'body')))
bad('round 1.6 m pole 12 mm', tab(.05, rod('tie', [-.82, .25, -.3], [.82, .25, -.3], [.012, .012])))

feet = lambda w:[box('f%d%d'%(x, z), 'oak', (x*w-.03, x*w+.03), (0, .12), (z*.15-.03, z*.15+.03), 'leg') for x in (-1, 1) for z in (-1, 1)]
case = lambda w, h:{'id':'case', 'shape':'panel_box', 'material':'oak', 'size_m':[2*w+.06, h, .4], 'at':[0, .12, 0], 'board_m':.02}
ok('cab sideboard 2.2 m', F(feet(1.1)+[case(1.1, .6)]))
bad('cab 3 m and 6 cm deep', F(feet(1.5)+[dict(case(1.5, .06), board_m=.008)]))
bad('cab 2.6 m tray 6 cm loaded', F(feet(1.3)+[dict(case(1.3, .06), board_m=.008), box('blk', 'granite', (-.5, .5), (.18, .6), (-.15, .15), 'body')]))
bad('cab legs at one end', F(feet(1.1)[:2]+[case(1.1, .6)]))

stem = lambda y:[box('stem', 'oak', (-.04, .04), (y, 1.5), (-.04, .04), 'post'), box('head', 'oak', (-.15, .15), (1.5, 1.7), (-.15, .15), 'body')]
ok('stem on foot', F([box('foot', 'oak', (-.18, .18), (0, .04), (-.18, .18), 'foot')]+stem(.04)))
ok('stem ends 5 mm over the ground in its foot', F([box('foot', 'oak', (-.18, .18), (0, .04), (-.18, .18), 'foot')]+stem(.005)))
ok('stem through foot', F([box('foot', 'oak', (-.18, .18), (0, .04), (-.18, .18), 'foot')]+stem(0)))
bad('stem 3 cm over its plate', F([box('foot', 'oak', (-.18, .18), (0, .004), (-.18, .18), 'foot')]+stem(.03)))
bad('stem lamp beside a chest', F([box('foot', 'oak', (-.05, .05), (0, .04), (-.05, .05), 'foot')]+stem(.04)[:1]+[box('head', 'granite', (-.15, .15), (1.5, 1.7), (-.15, .15), 'body'), box('chest', 'oak', (.08, .85), (0, .4), (-.3, .3), 'body')]))
bad('stem foot too small', C.lamp())

dome = {'id':'dome', 'shape':'lathe', 'material':'ashlar', 'role':'arch', 'sides':16, 'cap':False, 'profile':[[4.5*math.cos(t), 4.5*math.sin(t)] for t in [math.pi/2*.96*k/8 for k in range(9)]], 'at':[0, 4, 0], 'thick_m':.4}
bad('gen dome on thin walls', sp([dict(dome)]+C.room('brick', 8.7, 8.7, 4.05, .2, 0)))
ok('gen dome on thick walls', sp([dict(dome)]+C.room('ashlar', 11.2, 11.2, 4.05, 1.5, 0), support={'system':'ashlar_box'}))
bad('gen lintel no bearing', sp([box('l', 'ashlar', (-3, -.8), (0, 2.4), (-.3, .3), 'wall'), box('r', 'ashlar', (.8, 3), (0, 2.4), (-.3, .3), 'wall'), box('lin', 'ashlar', (-.8, .8), (2.4, 2.8), (-.3, .3), 'beam')]))
bad('gen lintel 1 cm bearing', sp([box('l', 'ashlar', (-3, -.8), (0, 2.4), (-.3, .3), 'wall'), box('r', 'ashlar', (.8, 3), (0, 2.4), (-.3, .3), 'wall'), box('lin', 'ashlar', (-.81, .81), (2.4, 2.8), (-.3, .3), 'beam')]))
ok('gen lintel', sp([box('l', 'ashlar', (-3, -.8), (0, 2.4), (-.3, .3), 'wall'), box('r', 'ashlar', (.8, 3), (0, 2.4), (-.3, .3), 'wall'), box('lin', 'ashlar', (-1.0, 1.0), (2.4, 2.8), (-.3, .3), 'beam')]))

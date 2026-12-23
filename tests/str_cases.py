"""Buildings for the tests of the support check: plain boxes with roles. The first are proportioned after common real types and must be believed; the absurd ones must be refused."""
MATS = {'rubble': {'motif': 'masonry'}, 'ashlar': {'motif': 'masonry'}, 'brick': {'motif': 'masonry'}, 'adobe': {'motif': 'stone'}, 'oak': {'motif': 'plank'}, 'thatch': {'motif': 'plank'}, 'slate': {'motif': 'stone'}, 'daub': {'motif': 'stone'}, 'granite': {'motif': 'stone'}}
REAL = {'rubble': 'rubble', 'ashlar': 'limestone', 'brick': 'brick', 'adobe': 'adobe', 'oak': 'oak', 'thatch': 'thatch', 'slate': 'slate', 'daub': 'daub', 'granite': 'granite'}


def box(id, mat, x, y, z, role, **k):
    """from (x0, x1), (y0, y1), (z0, z1)"""
    return dict({'id': id, 'shape': 'box', 'material': mat, 'role': role, 'size_m': [round(b - a, 4) for a, b in (x, y, z)], 'at': [round((x[0] + x[1]) / 2, 4), y[0], round((z[0] + z[1]) / 2, 4)], 'bottom': True}, **k)


def room(mat, w, d, h, t, door=1.2, head=2.2, y=0.0, lintel='oak', n=''):
    """four walls round w x d (outside), a door in the front, a lintel of its own"""
    a, b = w / 2, d / 2; e = door / 2; P = [box(n + 'left', mat, (-a, -a + t), (y, y + h), (-b, b), 'wall'), box(n + 'right', mat, (a - t, a), (y, y + h), (-b, b), 'wall'), box(n + 'back', mat, (-a + t, a - t), (y, y + h), (-b, -b + t), 'wall')]
    if not door: return P + [box(n + 'front', mat, (-a + t, a - t), (y, y + h), (b - t, b), 'wall')]
    return P + [box(n + 'front_l', mat, (-a + t, -e), (y, y + h), (b - t, b), 'wall'), box(n + 'front_r', mat, (e, a - t), (y, y + h), (b - t, b), 'wall'), box(n + 'lintel', lintel, (-e - .2, e + .2), (y + head, y + head + .25), (b - t + .02, b + .03), 'beam')] + ([box(n + 'over', mat, (-e, e), (y + head + .25, y + h), (b - t, b), 'wall')] if h > head + .3 else [])


def gable(mat, w, d, y, pitch, eave=.35, t=.15, n='roof', x0=0.0):
    """two slopes over walls whose tops are at y and stand at x = +-w/2; the ridge runs along z"""
    import math
    a = math.radians(pitch); L = (w / 2 + eave) / math.cos(a); P = []
    for s, id in ((1, n + '_r'), (-1, n + '_l')):
        cx = x0 + s * (w / 2 + eave) / 2; cy = y + (w / 2) * math.tan(a) - (w / 2 + eave) / 2 * math.tan(a)
        P.append({'id': id, 'shape': 'box', 'material': mat, 'role': 'roof', 'size_m': [L, t, d + 2 * eave], 'at': [cx, cy, 0], 'rot_deg': [0, 0, -s * pitch], 'bottom': True, 'thick_m': t, 'node': 'roof'})
    return P


def ties(w, d, y, n, mat='oak', s=.25): return [box('tie%d' % i, mat, (-w / 2 - .04, w / 2 + .04), (y - s, y), (-d / 2 + d * (i + .5) / n - s / 2, -d / 2 + d * (i + .5) / n + s / 2), 'beam') for i in range(n)]


def arch(id, mat, span, ring, y, z, x0=0.0, role='arch', n=10, rise=None):
    """half round (or a segment) of blocks: a lathe has no such form, so the core's tube with points"""
    import math
    r = span / 2 + ring / 2; R = (rise or span / 2) + ring / 2; h = (z[1] - z[0]); return {'id': id, 'shape': 'tube', 'material': mat, 'role': role, 'sides': 4, 'tip': 1, 'at': [x0, y, (z[0] + z[1]) / 2], 'points': [[-r * math.cos(math.pi * k / n), R * math.sin(math.pi * k / n), 0, ring / math.sqrt(2)] for k in range(n + 1)], 'cap': 'flat', 'cap_foot': 'flat'}


def species(P, name='Trial House', cls=None, kind='building', support=None, **k):
    used = {p['material'] for p in P}; nodes = {'nodes': {'roof': {'hide': True, 'about': 'over the player'}}} if any(p.get('node') for p in P) else {}; return dict({'scn_version': 1, 'name': name, 'kind': kind, 'materials': {m: dict(v, tile_m=4.0) for m, v in MATS.items() if m in used}, **nodes, **{'support': dict({'materials': {m: v for m, v in REAL.items() if m in used}}, **(support or {})), 'bases': {'b': dict({'pieces': P}, **({'class': cls} if cls else {}))}}}, **k)


def posts(xs, zs, h, s, mat='oak', y=0.0, n='post'): return [box('%s%d%d' % (n, i, j), mat, (x - s / 2, x + s / 2), (y, y + h), (z - s / 2, z + s / 2), 'post') for i, x in enumerate(xs) for j, z in enumerate(zs)]
def brace(id, x, y, z, l=1.1, s=.14, way=1, along='x'):
    """at 45 degrees from a post up to a beam"""
    return {'id': id, 'shape': 'box', 'material': 'oak', 'role': 'beam', 'size_m': [s, l, s], 'at': [x, y, z], 'rot_deg': [0, 0, -45 * way] if along == 'x' else [45 * way, 0, 0], 'bottom': True}


def plausible():
    C = {}
    C['cottage'] = species(room('rubble', 6, 5, 2.6, .5) + ties(6, 5, 2.75, 3) + gable('thatch', 6, 5, 2.65, 48, .4, .3), 'Stone Cottage', 'house')
    C['adobe'] = species(room('adobe', 5, 4, 2.8, .5, 1.2, 2.15) + [box('beam%d' % i, 'oak', (-2.4 + i * .8 - .07, -2.4 + i * .8 + .07), (2.8, 2.95), (-2.1, 2.1), 'beam') for i in range(7)] + [box('roof', 'adobe', (-2.55, 2.55), (2.95, 3.15), (-2.05, 2.05), 'floor')], 'Mud House', 'hut')
    P = posts((-3, 0, 3), (-2.25, 2.25), 2.5, .24) + [box('sill_%s' % n, 'rubble', x, (0, .4), z, 'foot') for n, x, z in (('f', (-3.1, .1), (2.1, 2.4)), ('b', (-3.1, 3.1), (-2.4, -2.1)), ('l', (-3.15, -2.85), (-2.1, 2.1)), ('r', (2.85, 3.15), (-2.1, 2.1)))]
    P += [box('plate_%s' % n, 'oak', (-3.1, 3.1), (2.45, 2.7), (z - .13, z + .13), 'beam') for n, z in (('f', 2.25), ('b', -2.25))] + [box('joist%d' % i, 'oak', (-3 + i * .75 - .09, -3 + i * .75 + .09), (2.7, 2.95), (-2.85, 2.85), 'beam') for i in range(9)] + [box('deck', 'oak', (-3.1, 3.1), (2.95, 3.01), (-2.85, 2.85), 'floor')]
    P += [box('fill_%s' % n, 'daub', x, (.4, 2.5), z, 'panel', thick_m=.12) for n, x, z in (('f1', (-2.9, -.1), (2.16, 2.28)), ('b1', (-2.9, -.1), (-2.32, -2.2)), ('b2', (.1, 2.9), (-2.32, -2.2)), ('l', (-3.06, -2.94), (-2.1, 2.1)), ('r', (2.94, 3.06), (-2.1, 2.1)))] + [brace('br1', -2.9, 1.8, 2.25, .95), brace('br2', -2.9, 1.8, -2.25, .95), brace('br3', -3, 2.0, 2.15, 1.05, along='z', way=-1), brace('br4', -3, 2.0, -2.15, 1.05, along='z')]
    P += [dict(p, material='daub', at=[p['at'][0], 3.01, p['at'][2]]) for p in room('daub', 6.2, 5.7, 2.3, .16, 0, n='up_')] + ties(6.24, 5.7, 5.35, 3, s=.28) + gable('slate', 6.2, 5.7, 5.33, 50, .3, .12); C['jetty'] = species(P, 'Jettied House', 'house')
    C['barn'] = species([dict(p) for p in room('oak', 6.5, 10, 3, .2, 2.4, 2.6)] + ties(6.5, 10, 3.2, 4, s=.32) + gable('thatch', 6.5, 10, 3.05, 50, .4, .3), 'Plank Barn', 'hall')
    C['hall'] = species(room('ashlar', 9, 14, 5, .8, 1.6, 2.8) + [box('butt%d%d' % (i, j), 'ashlar', (s * 4.5 if s > 0 else -5.2, 5.2 if s > 0 else -4.5), (0, 4), (z - .4, z + .4), 'foot') for i, s in enumerate((-1, 1)) for j, z in enumerate((-3.5, 0, 3.5))] + ties(8.6, 14, 5.2, 4, s=.42) + gable('slate', 9, 14, 5.05, 52, .3, .12), 'Truss Hall', 'hall', support={'system': 'truss_roof'})
    C['keep'] = species(room('rubble', 9, 9, 14, 1.8, 1.2, 2.2) + [box('floor%d' % i, 'oak', (-2.9, 2.9), (4 * i + 3.7, 4 * i + 4), (-2.9, 2.9), 'floor') for i in range(3)] + [box('joist%d%d' % (i, j), 'oak', (-2.9, 2.9), (4 * i + 3.4, 4 * i + 3.7), (z - .14, z + .14), 'beam') for i in range(3) for j, z in enumerate((-2, -1, 0, 1, 2))], 'Square Keep', 'tower')
    X = (-3.6, -1.2, 1.2, 3.6); Z = (-6, -3, 0, 3, 6); P = [box('platform', 'ashlar', (-5, 5), (0, .3), (-7.4, 7.4), 'foot'), box('step', 'ashlar', (-4.6, 4.6), (.3, .6), (-7, 7), 'foot')] + [p for p in posts(X, Z, 5.4, .75, 'ashlar', .6, 'col') if p['at'][0] in (-3.6, 3.6) or p['at'][2] in (-6, 6)]
    P += [box('arch_%s' % n, 'ashlar', x, (6, 6.8), z, 'beam') for n, x, z in (('l', (-3.95, -3.25), (-6.4, 6.4)), ('r', (3.25, 3.95), (-6.4, 6.4)), ('f', (-3.7, 3.7), (5.65, 6.35)), ('b', (-3.7, 3.7), (-6.35, -5.65)))] + [dict(p, at=[p['at'][0], p['at'][1] + .6, p['at'][2]]) for p in room('ashlar', 5.2, 8.4, 6.1, .65, 1.4, 3.2, lintel='granite', n='cella_')] + ties(7.5, 12.6, 7.0, 5, s=.4) + gable('slate', 7.8, 12.8, 6.85, 25, .3, .15)
    C['temple'] = species(P, 'Column Temple', 'hall', support={'system': 'trabeated_stone'})
    P = [box('bank_l', 'ashlar', (-9, -5.8), (0, 1.8), (-1.6, 1.6), 'foot'), box('bank_r', 'ashlar', (5.8, 9), (0, 1.8), (-1.6, 1.6), 'foot'), box('pier', 'ashlar', (-.8, .8), (0, 1.8), (-1.6, 1.6), 'foot'), arch('arch_l', 'ashlar', 5, .5, 1.8, (-1.4, 1.4), -3.3), arch('arch_r', 'ashlar', 5, .5, 1.8, (-1.4, 1.4), 3.3)]
    for q in P[3:]: q['points'] = [[a, b, 0, .36] for a, b, _, _ in q['points']]
    C['bridge'] = species(P + [box('spandrel', 'ashlar', (-9, 9), (4.6, 5.3), (-.3, .3), 'floor')] + [box('fill%d' % i, 'ashlar', x, (1.8, 4.6), (-.3, .3), 'foot') for i, x in enumerate(((-9, -6.4), (-.7, .7), (6.4, 9)))], 'Two Arch Bridge', 'bridge')
    C['pavilion'] = species(posts((-2, 2), (-2, 2), 2.6, .26) + [box('plate%d' % i, 'oak', *x, 'beam') for i, x in enumerate((((-2.3, 2.3), (2.6, 2.85), (1.87, 2.13)), ((-2.3, 2.3), (2.6, 2.85), (-2.13, -1.87)), ((-2.13, -1.87), (2.6, 2.85), (-1.87, 1.87)), ((1.87, 2.13), (2.6, 2.85), (-1.87, 1.87))))] + [brace('b%d' % i, x * 1.95, 1.95, z * 2, .9, way=-x) for i, (x, z) in enumerate(((-1, -1), (-1, 1), (1, -1), (1, 1)))] + [brace('c%d' % i, x * 2, 1.95, z * 1.95, .9, way=z, along='z') for i, (x, z) in enumerate(((-1, -1), (-1, 1), (1, -1), (1, 1)))] + gable('thatch', 4.2, 4.2, 2.8, 45, .4, .25), 'Market Shelter', 'hut')
    C['bell'] = species(room('brick', 4.6, 4.6, 22, .9, 1.2, 2.2, lintel='granite') + [box('stage%d' % i, 'oak', (-1.5, 1.5), (y, y + .25), (-1.5, 1.5), 'floor') for i, y in enumerate((4.5, 9, 13.5, 18))] + [box('top', 'ashlar', (-2.4, 2.4), (22, 22.5), (-2.4, 2.4), 'floor')], 'Brick Bell Tower', 'tower')
    return C


def absurd():
    import math
    C = {}
    C['long_lintel'] = (species([box('pier_l', 'ashlar', (-7, -6), (0, 3), (-.5, .5), 'post'), box('pier_r', 'ashlar', (6, 7), (0, 3), (-.5, .5), 'post'), box('lintel', 'ashlar', (-6.6, 6.6), (3, 3.6), (-.4, .4), 'beam')], 'Long Lintel'), 'span:lintel')
    P = room('rubble', 6, 5, 2.6, .5) + gable('thatch', 6, 5, 2.65, 48, .4, .3) + [box('tie', 'oak', (-2.9, 1.2), (2.3, 2.5), (-.1, .1), 'beam')]; C['beam_in_air'] = (species(P, 'Beam End in the Air'), 'overhang:tie')
    C['slate_on_sticks'] = (species(posts((-3, 3), (-3, 3), 3, .08) + [box('plate%d' % i, 'oak', (-3.1, 3.1), (3, 3.12), (z - .05, z + .05), 'beam') for i, z in enumerate((-3, 3))] + gable('slate', 6.2, 6.2, 3.1, 45, .3, .12), 'Slate on Sticks'), 'bracing:')
    a = 17.0; C['leaning'] = (species([{'id': 'tower', 'shape': 'box', 'material': 'rubble', 'role': 'body', 'size_m': [4, 18, 4], 'at': [0, -.5, 0], 'rot_deg': [0, 0, -a], 'bottom': True}], 'Tower Past Its Foot', 'tower'), 'balance:tower')
    C['thin_wall'] = (species([box('wall', 'brick', (-6, 6), (0, 3), (-.1, .1), 'wall')], 'Paper Wall'), 'wall:wall')
    n = 12; dome = {'id': 'dome', 'shape': 'lathe', 'material': 'ashlar', 'role': 'arch', 'sides': 16, 'cap': False, 'profile': [[4.5 * math.cos(t), 4.5 * math.sin(t)] for t in [math.pi / 2 * .96 * k / 8 for k in range(9)][::-1]][::-1] , 'at': [0, 4, 0]}
    C['dome_on_nothing'] = (species([dict(dome, thick_m=.4)] + [box('stump', 'ashlar', (-.5, .5), (0, 1), (-.5, .5), 'foot')], 'Dome on Nothing'), 'ground:dome')
    C['dome_on_sticks'] = (species([dict(dome, thick_m=.4)] + posts((-3.05, 3.05), (-3.05, 3.05), 4.15, .35, 'ashlar'), 'Dome on Sticks'), 'thrust:dome')
    C['keep_on_porch'] = (species(posts((-2, 2), (-2, 2), 2.6, .2) + [box('deck', 'oak', (-2.2, 2.2), (2.6, 2.7), (-2.2, 2.2), 'floor')] + [dict(p, at=[p['at'][0], p['at'][1] + 2.7, p['at'][2]]) for p in room('rubble', 4, 4, 8, .8, 0)], 'Keep on a Porch', 'tower'), 'crush:post')
    return C


def more():
    """a second set, written after the check was finished with the first: {name: (species, verdicts that are right)}"""
    H = {}
    import math
    def lathe(id,mat,prof,role,at=(0,0,0),sides=14,**k): return dict({'id':id,'shape':'lathe','material':mat,'role':role,'sides':sides,'cap':False,'profile':prof,'at':list(at)},**k)
    P=room('rubble',10,10,12,2.2,1.3,2.3)+[box('floor%d'%i,'oak',(-2.8,2.8),(y,y+.25),(-2.8,2.8),'floor') for i,y in enumerate((4,8))]+[box('j%d%d'%(i,j),'oak',(-2.9,2.9),(y-.28,y),(z-.13,z+.13),'beam') for i,y in enumerate((4,8)) for j,z in enumerate((-2.2,-1.1,0,1.1,2.2))]+gable('slate',10,10,12.05,50,.3,.12)+ties(9.6,10,12.2,5,s=.42)
    H['tower_house']=(species(P,cls='tower',support={'system':'truss_roof'}),'plausible')
    H['round_tower']=(species([lathe('shell','rubble',[[2.6,0],[2.6,14],[1.7,14],[1.7,0]],'wall',thick_m=.9)]+[lathe('fl%d'%i,'oak',[[1.85,y],[1.85,y+.25],[.02,y+.25]],'floor') for i,y in enumerate((3.5,7,10.5))]+[lathe('cone','slate',[[2.95,13.7],[.02,20.5]],'roof',thick_m=.2)],cls='tower'),'plausible')
    logs=[p for p in room('oak',6,5,2.6,.25,1.2,2.2)]
    H['log_cabin']=(species(logs+[box('purl%d'%i,'oak',(x-.12,x+.12),(y-.24,y),(-2.7,2.7),'beam') for i,(x,y) in enumerate(((-1.5,3.33),(0,4.2),(1.5,3.33)))]+[box('gab%s%d'%(n,i),'oak',(-w,w),(2.6+i*.5,3.1+i*.5),(z-.12,z+.12),'wall') for n,z in (('f',2.38),('b',-2.38)) for i,w in enumerate((2.8,1.9,1.0))]+gable('oak',6,5,2.65,30,.5,.1),cls='hut'),'plausible')
    H['lean_to']=(species([box('back','brick',(-2,2),(0,3),(-1.5,-1.2),'wall'),box('l','brick',(-2,-1.75),(0,2.2),(-1.2,1.5),'wall'),box('r','brick',(1.75,2),(0,2.2),(-1.2,1.5),'wall'),{'id':'roof','shape':'box','material':'slate','role':'roof','size_m':[4.4,.12,3.3],'at':[0,2.55,.05],'rot_deg':[15.5,0,0],'bottom':True,'thick_m':.12,'node':'roof'}],cls='hut'),'strained')
    H['dolmen']=(species([box('a','granite',(-1.3,-.8),(0,1.8),(-1,1),'post'),box('b','granite',(.8,1.3),(0,1.8),(-.9,1),'post'),box('c','granite',(-.8,.8),(0,1.8),(-1.1,-.7),'post'),box('cap','granite',(-1.7,1.6),(1.8,2.4),(-1.4,1.4),'floor')],cls='hut'),'plausible')
    H['stilt_house']=(species(posts((-2.2,0,2.2),(-1.8,1.8),1.8,.22)+[box('g%d'%i,'oak',(-2.5,2.5),(1.8,2.05),(z-.11,z+.11),'beam') for i,z in enumerate((-1.8,1.8))]+[box('jo%d'%i,'oak',(x-.07,x+.07),(2.05,2.23),(-2.1,2.1),'beam') for i,x in enumerate((-2.2,-1.5,-.75,0,.75,1.5,2.2))]+[box('deck','oak',(-2.4,2.4),(2.23,2.3),(-2.1,2.1),'floor')]+[dict(p,at=[p['at'][0],2.3,p['at'][2]]) for p in room('oak',4.4,3.8,2.1,.1,0,n='u_')]+gable('thatch',4.4,3.8,4.4,45,.4,.25)+[brace('b%d'%i,x*2.1,1.15,z*1.8,.9,way=-x) for i,(x,z) in enumerate(((-1,-1),(-1,1),(1,-1),(1,1)))]+[brace('d%d'%i,x*2.2,1.15,z*1.7,.95,way=z,along='z') for i,(x,z) in enumerate(((-1,-1),(-1,1),(1,-1),(1,1)))],cls='hut'),'plausible')
    H['flat_roof_house']=(species(room('brick',9,6,2.8,.25,1.2,2.2)+[box('mid','brick',(-.12,.12),(0,2.8),(-2.75,2.75),'wall'),box('slab','oak',(-5.2,5.2),(2.8,3.1),(-3.7,3.7),'roof',thick_m=.3)],cls='house'),'plausible')
    H['clapper']=(species([box('p%d'%i,'granite',(x-.5,x+.5),(0,1),(-.7,.7),'foot') for i,x in enumerate((-4.2,0,4.2))]+[box('s%d'%i,'granite',(x-2.05,x+2.05),(1,1.32),(-.6,.6),'floor') for i,x in enumerate((-2.1,2.1))],cls='bridge'),'plausible|strained')
    H['gate']=(species([box('l','ashlar',(-3.5,-1.7),(0,6),(-.8,.8),'wall'),box('r','ashlar',(1.7,3.5),(0,6),(-.8,.8),'wall'),arch('ring','ashlar',3.0,.5,2.4,(-.25,.25)),box('over','ashlar',(-1.7,1.7),(4.3,6),(-.8,.8),'wall')],cls='wall'),'plausible|strained')
    # absurd
    H['jetty3m']=(species(room('rubble',5,5,2.6,.5,0)+[box('d','oak',(-2.5,5.6),(2.6,2.8),(-2.5,2.5),'floor')]+[dict(p,at=[p['at'][0]+3.1,2.8,p['at'][2]]) for p in room('daub',5,5,2.4,.16,0,n='u')],cls='house'),'impossible')
    H['half_arch']=(species([box('pier','ashlar',(-4.2,-3),(0,3),(-.5,.5),'foot'),dict(arch('half','ashlar',6,.5,3,(-.4,.4)),points=arch('h','ashlar',6,.5,3,(-.4,.4))['points'][:6])],cls='bridge'),'impossible')
    H['paper_walls']=(species(room('rubble',7,7,4.5,.15)+ties(7,7,4.6,3)+gable('thatch',7,7,4.55,48,.4,.3),cls='house'),'impossible')
    H['stone_on_glass']=(species([box('g%d'%i,'daub',x,(0,2.5),z,'panel',thick_m=.05) for i,(x,z) in enumerate((((-2,2),(1.95,2)),((-2,2),(-2,-1.95)),((-2,-1.95),(-1.95,1.95)),((1.95,2),(-1.95,1.95))))]+[dict(p,at=[p['at'][0],2.5,p['at'][2]]) for p in room('rubble',4,4,3,.6,0)],cls='house'),'impossible')
    H['hovering_floor']=(species(room('brick',6,6,6,.4)+[box('fl','oak',(-2,2),(3,3.2),(-2,2),'floor')],cls='house'),'impossible')
    H['mushroom']=(species([box('stem','rubble',(-.6,.6),(0,4),(-.6,.6),'body')]+[box('hut','rubble',(-1,5),(4,7),(-2,2),'body')],cls='house'),'impossible')
    H['balcony']=(species(room('brick',5,5,6,.4)+[box('bal','ashlar',(2.4,5.4),(3,3.2),(-1,1),'floor')],cls='house'),'impossible')
    return H


def seat(h=.44, w=.5, d=.46, back=.55, arms=0.0, lean=8, leg=.05, cls='chair', spread=0.0, kind='furniture', **k):
    """a chair of boards: the seat's top at h, a back that leans, four legs"""
    P = [box('seat', 'oak', (-w / 2, w / 2), (h - .04, h), (-d / 2, d / 2), 'top')] + [box('leg%d%d' % (i, j), 'oak', (x - leg / 2, x + leg / 2), (0, h - .04), (z - leg / 2, z + leg / 2), 'leg') for i, x in enumerate((-w / 2 + leg / 2 + spread, w / 2 - leg / 2 - spread)) for j, z in enumerate((-d / 2 + leg / 2 + spread, d / 2 - leg / 2 - spread))]
    if back: P.append({'id': 'back', 'shape': 'box', 'material': 'oak', 'role': 'panel', 'size_m': [w, back, .04], 'at': [0, h - .01, -d / 2 + .03], 'rot_deg': [-lean, 0, 0], 'bottom': True})
    if arms: P += [box('arm%d' % i, 'oak', (x - .03, x + .03), (h + arms - .04, h + arms), (-d / 2 + .02, d / 2 - .04), 'top') for i, x in enumerate((-w / 2 + .03, w / 2 - .03))] + [box('prop%d' % i, 'oak', (x - .02, x + .02), (h, h + arms - .04), (d / 2 - .1, d / 2 - .06), 'leg') for i, x in enumerate((-w / 2 + .03, w / 2 - .03))]
    return species(P, 'Trial Seat', cls, kind, **k)


def table(h=.74, w=1.4, d=.8, apron=.09, leg=.07, cls='table'): return species([box('top', 'oak', (-w / 2, w / 2), (h - .04, h), (-d / 2, d / 2), 'top')] + [box('leg%d%d' % (i, j), 'oak', (x - leg / 2, x + leg / 2), (0, h - .04), (z - leg / 2, z + leg / 2), 'leg') for i, x in enumerate((-w / 2 + .1, w / 2 - .1)) for j, z in enumerate((-d / 2 + .1, d / 2 - .1))] + [box('apron%d' % i, 'oak', (-w / 2 + .1, w / 2 - .1), (h - .04 - apron, h - .04), (z - .015, z + .015), 'beam') for i, z in enumerate((-d / 2 + .1, d / 2 - .1))], 'Trial Table', cls, 'furniture')
def barrel(tip=0): return species([{'id': 'staves', 'shape': 'lathe', 'material': 'oak', 'role': 'body', 'sides': 14, 'profile': [[.24, 0], [.31, .45], [.24, .9]], 'cap': True, 'at': [0, 0, 0], 'rot_deg': [0, 0, tip]}], 'Trial Barrel', 'barrel', 'prop')
def lamp(foot=.09, top=.24): return species([box('foot', 'oak', (-foot, foot), (0, .04), (-foot, foot), 'foot'), box('stem', 'oak', (-.02, .02), (.04, 1.5), (-.02, .02), 'post'), box('head', 'ashlar', (-top, top), (1.5, 1.8), (-top, top), 'body')], 'Trial Lamp', None, 'furniture')

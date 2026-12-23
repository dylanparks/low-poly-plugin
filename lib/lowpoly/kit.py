"""Kits: walls, corners, arches, floors, stairs, pillars and roofs that join on a grid, and rooms built from them out of a few lines of text. Pillow only for the pictures.

  python kit.py make <stone-interior | timber-house> <out.json> [--seed n] [--name text]
  python kit.py layout <kit.json> <layout | layout.json> <out dir> [--picture no] [--storey n]
                                                       scene.json (lp scn scene and lp scn view read it), layout.json, scene.png, places.json; --storey: without roofs and what is higher
  python kit.py prove <kit.json>                                                      every layout, every join; exit 1 on a fault

THE GRID. A cell is 4 m (half cell 2), a storey 3 m. A piece's pivot is on a crossing of the grid at floor level; pieces are set down in quarter turns, at scale 1. A wall stands on an edge of a cell,
the grid line in the middle of its thickness, from node_m / 2 to cell_m - node_m / 2; a square column fills each crossing. So corners, tees, crosses, ends and straight joints are one
piece, and every join is a flat face against a flat face. Where walls of different heights meet the column is a pier, proud of them. Floors go on under the walls, lift_m over their level.

A LAYOUT is drawn with a character for each cell, each edge and each crossing, storey by storey:
  {"levels": [["+-+-+",      the first line: the north edges of the first row of cells
               "|A A|",      a cell is a letter, its room; between two cells their common edge
               "+ +D+",
               "|A|b|",      a small letter: the room, and a pillar in the middle of this cell
               "+D+-+"]],
   "rooms": {"B": {"floor_m": 1}}, "seed": 3, "roofs": "auto"}
  edge      - or |  a wall, some of them with a detail    X a plain one    D door    O arch    W window    N one with a detail    = a rail    space: nothing
  cell      A to Z  a room    ^ v < >  a stair in that room's own half cell, climbing that way (^ is north, -Z)    # no floor: open to the room below    . or space: outside
  crossing  not read; + by custom
A room's floor may be any number of "low" pieces up: a door in its wall gets steps on the lower side. A stair cell needs the cell before its foot open to it, and the cell above it drawn with # or left out of the storey above;
the half beside the stair is floored, and what one could fall from gets a rail.
"roofs": "auto" (one gable roof when the top storey is a rectangle one or two cells deep), "none", or [{"rect": [column, row, columns, rows], "ridge": "x" or "z", "level": storey, "into": "first" or "last"}]:
into, that end runs on into the slope of a roof beside it, or ends against the wall of a higher storey.

API  make(name, seed, title) -> species     faults(K, layout) -> [text]     Plan(K, layout) -> .things [{id, base, at, lift_m, yaw_deg}] .cells .doors .notes .rooms() .reached()
     scene(species file, layout, name) -> a scene of scn_scene.py     prove(species, layout=None) -> Proof: .faults [text] .joins, .floors, .points how many were compared, .worst_m"""
import json, math, os, sys

if __name__ == '__main__' or 'lowpoly' not in sys.modules: sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lowpoly import fx, kit_fields  # noqa: E402
from lowpoly.fx import _add, _cross, _dot, _mul, _norm, _sub, qrot  # noqa: E402

LAYOUT = ('levels', 'rooms', 'seed', 'roofs', 'about')
CLIMB = {'^': 0, '<': 90, 'v': 180, '>': 270}                                  # yaw of a stair
WAY = {0: (0, -1), 90: (-1, 0), 180: (0, 1), 270: (1, 0)}
EDGES = {'-': 'wall', '|': 'wall', 'X': 'plain', 'D': 'door', 'O': 'arch', 'W': 'window', 'N': 'detail', '=': 'rail'}
EPS = 1e-3


# ------------------------------------------------------------------ the two kits
def _trim(name, **k):
    from lowpoly import materials
    return dict({'motif': name, 'size': [256, 128], 'tile_m': 4.0, 'bands': materials.bands(name)}, **k)


def _p(id, shape, material, **k): return dict({'id': id, 'shape': shape, 'material': material}, **k)


def _ends(node, cell=4.0, kind='wall'): return _snaps(kind, [[node / 2, 0, 0, 270], [cell - node / 2, 0, 0, 90]])
def _snaps(kind, pts): return {'id': 'snap_' + kind, 'shape': 'snap', 'kind': kind, 'points': pts, 'material': None}
def _square(a, b, c, d): return [[a, b], [(a + c) / 2, b], [c, b], [c, (b + d) / 2], [c, d], [(a + c) / 2, d], [a, d], [a, (b + d) / 2]]                     # with a point every half cell


def _slabs(P, mat, rim, under, lift, th, cell=4.0, joists=None):
    h = cell / 2; edge = lambda w, d: _snaps('floor', [[w / 2, 0, 0, 180], [w / 2, 0, d, 0], [0, 0, d / 2, 270], [w, 0, d / 2, 90]]); up = dict(rim=rim, under=under, bottom=True)
    P['floor'] = ('floor', 'floor', [_p('slab', 'slab', mat, path=_square(0, 0, cell, cell), at=[0, lift, 0], thick_m=.2, bottom=False), edge(cell, cell)])
    P['upper'] = ('upper', None, [_p('slab', 'slab', mat, path=_square(0, 0, cell, cell), at=[0, lift, 0], thick_m=th, **up)] + (joists(cell) if joists else []) + [edge(cell, cell)])
    for side, (x, z) in {0: (h, 0), 90: (0, 0), 180: (0, 0), 270: (0, h)}.items():                 # four, not one turned: the picture runs on into the floor beside it
        w, d = (h, cell) if side % 180 == 0 else (cell, h); path = [[a + x, b + z] for a, b in _square(0, 0, w, d) if (a, b) not in ((h / 2, 0), (h / 2, cell), (0, h / 2), (cell, h / 2))]
        P['upper-half' + ('-%d' % side if side else '')] = ('upper_half', None, [_p('slab', 'slab', mat, path=path, at=[0, lift, 0], thick_m=th, **up)] + (joists(w, d, x, z) if joists else []) + [_snaps('floor', [[x + w / 2, 0, z, 180], [x + w / 2, 0, z + d, 0], [x, 0, z + d / 2, 270], [x + w, 0, z + d / 2, 90]])], {'side': side})


# No class where the measured ranges mean another thing: their "corner" brings two metres of wall each way, ours is a column of 10 triangles; their floors have no underside and no joists
def stone(seed=0):
    """a dungeon, cellar or keep from inside: ashlar 0.5 thick, open on top"""
    T, H = .5, 3.0; a, b = T / 2, 4 - T / 2; wall = lambda **k: _p('wall', 'wall', 'ashlar', path=[[a, a], [b, a]], thick_m=T, height_m=H, points_m=2, top_material='trim/course', bottom=False, **k); P = {}
    hole = lambda id, w, h, **k: dict({'id': id, 'size_m': [w, h], 'at_m': (b - a - w) / 2}, **k); ring = lambda of, w: _p('ring', 'frame', 'trim/ledge', of='wall', opening=of, width_m=w, lip_m=.02, out_m=.05, in_m=.1)
    P['wall'] = ('wall', 'wall', [wall()], {'weight': 3}); P['wall-worn'] = ('wall', 'wall', [wall(), _p('course', 'beam', 'trim/ledge', **{'from': [a + .15, .9, a], 'to': [b - .15, .9, a]}, size_m=[.12, .16], role='trim')], {'weight': 2})
    P['wall-pier'] = ('detail', 'arch', [wall(), _p('shaft', 'post', 'ashlar', at=[2, 0, a - .04], height_m=H - .03, size_m=.6, sides=8, base='step', base_m=.3, capital='plate', capital_m=.3, top_material='ashlar', role='trim')])
    P['wall-niche'] = ('detail', 'wall', [wall(openings=[hole('niche', 1.3, 1.7, sill_m=.6, head='round', arc=4)]), _p('back', 'leaf', 'ashlar', of='wall', opening='niche', back_m=.32, thick_m=.1, gap_m=-.02, edges=False), _p('sill', 'beam', 'trim/ledge', **{'from': [1.2, .56, a], 'to': [2.8, .56, a]}, size_m=[.2, .1], role='trim')])
    P['wall-slit'] = ('window', 'wall', [wall(openings=[hole('slit', .5, 1.2, sill_m=1.2, head='round', arc=4, splay_m=.2)])])
    P['wall-door'] = ('door', 'arch', [wall(openings=[hole('door', 1.4, 2.3)]), _p('lintel', 'frame', 'trim/ledge', of='wall', opening='door', width_m=.2, lip_m=.02, out_m=.06, in_m=.1, sill=False), _p('leaf', 'leaf', 'boards', of='wall', opening='door', back_m=.2, thick_m=.07, node='door')])
    P['wall-arch'] = ('arch', 'arch', [wall(openings=[hole('arch', 2.0, 2.6, head='round', arc=8)]), dict(ring('arch', .2), sill=False)])
    P['wall-low'] = ('low', 'wall', [_p('wall', 'wall', 'ashlar', path=[[a, a], [b, a]], thick_m=T, height_m=1, points_m=2, top_material='trim/course', bottom=False)], {'height_m': 1})
    P['corner'] = ('node', None, [_p('block', 'slab', 'trim/course', path=[[-a, -a], [a, -a], [a, a], [-a, a]], at=[0, H, 0], thick_m=H, rim='ashlar', bottom=False, role='post')])
    P['pier'] = ('pier', None, [_p('shaft', 'post', 'ashlar', height_m=H, size_m=.66, sides=4, base='none', capital='block', capital_m=.22, top_material='ashlar')])
    P['pier-low'] = ('pier_low', None, [_p('shaft', 'post', 'ashlar', height_m=1, size_m=.66, sides=4, base='block', base_m=.3, top_material='ashlar')], {'height_m': 1})
    _slabs(P, 'flag', 'trim/ledge', 'flag', .02, .24)
    P['stair'] = ('stair', 'stairs', [_p('flight', 'stairs', 'trim/step', at=[1.125, 0, 3.78], rise_m=H + .02, width_m=1.75, step_m=[.215, .27], riser='ashlar', side='ashlar', below='solid'), _snaps('stair', [[1.125, 0, 3.78, 0], [1.125, H, 0, 180]])])
    P['steps'] = ('steps', 'stairs', [_p('flight', 'stairs', 'trim/step', at=[2, 0, a + 1.5], rise_m=1.02, width_m=2, step_m=[.2, .3], riser='ashlar', side='ashlar', below='solid'), _snaps('stair', [[2, 0, a + 1.5, 0], [2, 1, a, 180]])], {'height_m': 1})
    rail = lambda x0, x1: [_p('rail', 'wall', 'ashlar', path=[[x0, .13], [x1, .13]], thick_m=.26, height_m=1.0, top_material='trim/course', bottom=False)]
    P['rail'] = ('rail', 'wall', rail(0, 4)); P['rail-half'] = ('rail_half', 'wall', rail(0, 1.87))
    P['pillar'] = ('pillar', 'pillar', [_p('shaft', 'post', 'ashlar', height_m=H, size_m=.72, sides=8, base='step', base_m=.35, capital='plate', capital_m=.35, top_material='ashlar')])
    return dict(name='Coldwater Undercroft', style='rich', materials={'ashlar': {'motif': 'ashlar'}, 'trim': _trim('trim_stone'), 'flag': {'motif': 'flagstone'}, 'boards': {'motif': 'boards'}}, wall_m=T, node_m=T, front='in', nodes={'door': dict(DOOR, pivot=[1.31, 0, .015])}, ends=T), P


DOOR = {'move': 'turn', 'range': [0, 100], 'motion': {'open_s': 0.7}}


def timber(seed=0):
    """a house of posts and beams, limewash between them, seen from outside; its roof and upper storeys hide"""
    N, T, D, H = .3, .2, .26, 3.0; a, b = N / 2, 4 - N / 2; P = {}; w = b - a; beam = lambda id, p, q, s, m='oak/post', **k: _p(id, 'beam', m, **{'from': p, 'to': q}, size_m=s, **k)
    fill = lambda **k: _p('wall', 'wall', 'lime', path=[[a, T / 2], [b, T / 2]], thick_m=T, height_m=H - .11, bottom=False, points_m=None, **k); hole = lambda id, w, h, **k: dict({'id': id, 'size_m': [w, h], 'at_m': (b - a - w) / 2}, **k)
    plate = beam('plate', [a, H - .11, 0], [b, H - .11, 0], [D, .22], caps='none'); sill = beam('sill', [a, .1, 0], [b, .1, 0], [D, .2], caps='none'); up = lambda id, x, y0=.2, y1=H - .22, s=.2: beam(id, [x, y0, 0], [x, y1, 0], [s, D], caps='none', up=[0, 0, 1])
    brace = lambda id, x0, y0, x1, y1: [beam(id, [x0, y0, 0], [x1, y1, 0], [.24, .17], role='trim', up=[0, 1, 0])]           # one timber through the wall: it shows on both sides
    P['wall'] = ('wall', 'wall', [fill(), sill, plate, up('stud', 2)], {'weight': 3}); P['wall-braced'] = ('wall', 'wall', [fill(), sill, plate, up('stud', 2)] + brace('left', .3, .15, 1.88, 2.82) + brace('right', 3.7, .15, 2.12, 2.82), {'weight': 2})
    P['wall-railed'] = ('wall', 'wall', [fill(), sill, plate, beam('mid', [a, 1.35, 0], [b, 1.35, 0], [D, .18], caps='none'), up('stud', 2, y0=1.44)] + brace('left', .24, 1.3, 1.34, .15) + brace('right', 3.76, 1.3, 2.66, .15), {'weight': 1})
    P['wall-window'] = ('window', 'arch', [fill(openings=[hole('win', 1.1, 1.2, sill_m=1.0)], reveal='oak/board'), sill, plate, up('left', 1.35, s=.18), up('right', 2.65, s=.18), beam('ledge', [1.44, .92, 0], [2.56, .92, 0], [.34, .1], m='oak/beam', caps='both'), beam('head', [1.44, 2.27, 0], [2.56, 2.27, 0], [D, .16], caps='none'), _p('pane', 'leaf', 'lead', of='wall', opening='win', back_m=.09, thick_m=.03, edges=False, gap_m=-.02)])
    cut = [beam('sill_l', [a, .1, 0], [1.3, .1, 0], [D, .2], caps='to'), beam('sill_r', [2.7, .1, 0], [b, .1, 0], [D, .2], caps='from')]
    P['wall-door'] = ('door', 'arch', [fill(openings=[hole('door', 1.24, 2.25)], reveal='oak/board')] + cut + [plate, up('left', 1.27, y0=0, s=.22), up('right', 2.73, y0=0, s=.22), beam('head', [1.38, 2.35, 0], [2.62, 2.35, 0], [D, .2], caps='none'), _p('leaf', 'leaf', 'boards', of='wall', opening='door', back_m=.06, thick_m=.07, node='door')])
    P['wall-arch'] = ('arch', 'wall', [dict(plate, caps='both'), beam('head', [a, 2.68, 0], [b, 2.68, 0], [D, .2]), up('jamb_l', .24, y0=0, y1=2.6, s=.18), up('jamb_r', 3.76, y0=0, y1=2.6, s=.18), beam('knee_l', [.28, 1.95, 0], [.95, 2.62, 0], [.16, .16], caps='none'), beam('knee_r', [3.72, 1.95, 0], [3.05, 2.62, 0], [.16, .16], caps='none')])
    P['foot'] = ('low', None, [_p('wall', 'wall', 'stone', path=[[a, .22], [b, .22]], thick_m=.44, height_m=.4, points_m=2, bottom=False)], {'height_m': .4}); P['foot-corner'] = ('low_node', None, [_p('block', 'slab', 'stone', path=[[-.24, -.24], [.24, -.24], [.24, .24], [-.24, .24]], at=[0, .4, 0], thick_m=.4, rim='stone', bottom=False, role='post')], {'height_m': .4})
    P['post'] = ('node', None, [_p('post', 'post', 'oak/post', height_m=H, size_m=N, sides=4, top_material='oak/post')])
    _slabs(P, 'boards', 'oak/rail', 'boards', .02, .1, joists=lambda w, d=4, x=0, z=0: [beam('joist%d' % i, [x + v, -.17, z], [x + v, -.17, z + d], [.16, .18]) for i, v in enumerate((1, 3) if w > 3 else (1,))])
    P['stair'] = ('stair', 'stairs', [_p('flight', 'stairs', 'boards', at=[1.0, 0, 3.78], rise_m=H + .02, width_m=1.4, step_m=[.215, .27], below='slope', slab_m=.1)] + [beam('string%d' % i, [x, -.08, 3.86], [x, 2.96, .03], [.07, .26], m='oak/post') for i, x in enumerate((.27, 1.73))] + [_snaps('stair', [[1.0, 0, 3.78, 0], [1.0, H, 0, 180]])])
    P['doorstep'] = ('doorstep', None, [_p('flight', 'stairs', 'stone', at=[2, -.4, .22 + .6], rise_m=.4, width_m=1.9, step_m=[.2, .3], below='solid'), _snaps('stair', [[2, -.4, .82, 0], [2, 0, .22, 180]])], {'height_m': .4})
    def rail(x0, x1): n = int(round((x1 - x0) / .5)); return [beam('hand', [x0, .97, 0], [x1, .97, 0], [.1, .1], m='oak/rail'), _p('bars', 'post', 'oak/edge', points=[[x0 + (x1 - x0) * (i + .5) / n, 0, 0] for i in range(n)], height_m=.93, size_m=.07, closed='none', role='trim')]
    P['rail'] = ('rail', 'wall', rail(0, 4)); P['rail-half'] = ('rail_half', 'wall', rail(0, 1.95))
    P['pillar'] = ('pillar', 'pillar', [_p('pad', 'slab', 'stone', path=[[-.22, -.22], [.22, -.22], [.22, .22], [-.22, .22]], at=[0, .14, 0], thick_m=.14, rim='stone', bottom=False, role='foot'), _p('post', 'post', 'oak/post', height_m=H - .2, size_m=.3, sides=4, top_material='oak/post'), beam('head', [-.7, H - .1, 0], [.7, H - .1, 0], [.24, .2])] + [beam('knee%d' % i, [s * .1, 2.1, 0], [s * .62, 2.82, 0], [.14, .14], caps='none') for i, s in enumerate((1, -1))])
    for span in (1, 2):
        d = 4 * span; e = '-wide' if span == 2 else ''; rf = lambda L, x, ends, **k: _p('roof', 'roof', 'shingle', size_m=[L, d + D], ridge='x', at=[x, 0, 0], pitch_deg=48, eave_m=.45, thick_m=.14, ends=ends, gable='lime', edge='oak/rail', soffit='boards', under='full', ridge_m=.16, ridge_material='oak/rail', node='roof', **k); rise = (d + D) / 2 * math.tan(math.radians(48)); sn = lambda *x: _snaps('roof', [[p, 0, 0, q] for p, q in x])
        P['roof' + e] = ('roof', 'roof', [rf(4, 2, ['open', 'open'], verge_m=0), sn((0, 270), (4, 90))], {'span': span})
        g = [dict(beam('tie', [-.16, .1, d / 2 - .1], [-.16, .1, -d / 2 + .1], [.1, .2]), node='roof'), dict(beam('king', [-.16, .18, 0], [-.16, rise - .3, 0], [.18, .17 if span == 2 else .1], m='oak/post', up=[1, 0, 0]), node='roof')]
        if span == 2: g += [dict(beam('collar', [-.16, rise * .5, d * .235], [-.16, rise * .5, -d * .235], [.1, .18]), node='roof')]
        P['roof-end' + e] = ('roof_end', 'roof', [rf(4 + D / 2, 2 - D / 4, ['gable', 'buried'], verge_m=.35)] + g + [sn((4, 90))], {'span': span}); L = d / 2 + D
        P['roof-into' + e] = ('roof_into', 'roof', [rf(L, L / 2, ['open', 'open'], verge_m=0), sn((0, 270))], {'span': span})
    mats = {'lime': {'motif': 'plaster', 'tint': {'paint': None}}, 'oak': _trim('trim_timber'), 'boards': {'motif': 'boards'}, 'shingle': {'motif': 'shingle', 'tint': {'roof': None}}, 'stone': {'motif': 'rubble_wall'}, 'lead': {'motif': 'sheet_metal'}}
    for m in mats.values():
        if 'tint' in m: m['tint'] = {s: {'color': None} for s in m['tint']}
    return dict(name='Hazelwick Frame', style='rich', materials=mats, wall_m=D, node_m=N, front='out', nodes={'roof': {'hide': True, 'about': 'over the player'}, 'door': dict(DOOR, pivot=[1.39, 0, .005])}, ends=N), P


KITS = {'stone-interior': stone, 'timber-house': timber}
TRIALS = {
    'stone-interior': {
        'room': {'seed': 2, 'levels': [['+-+-+-+',
                                        '|A A A|',
                                        '+ + + +',
                                        '|A a A|',
                                        '+-+D+-+']]},
        'cellars': {'about': 'four rooms, two of them a metre up', 'seed': 4, 'rooms': {'B': {'floor_m': 1}, 'C': {'floor_m': 1}},
                    'levels': [['+-+-+-+-+-+',
                                '|A A A|B B|',
                                '+ + + + + +',
                                '|A a ADB B|',
                                '+-+O+-+-+D+',
                                '  |E E|C C|',
                                '  + + +-+-+',
                                '  |E e|    ',
                                '  +D+-+    ']]},
        'gallery': {'about': 'a hall two storeys high, a stair to the gallery across its end', 'seed': 7,
                    'levels': [['+-+-+-+',
                                '|A A A|',
                                '+ + + +',
                                '|A A ^|',
                                '+ + + +',
                                '|A A A|',
                                '+-+D+-+'],
                               ['+W+W+W+',
                                '|G G G|',
                                '+=+=+ +',
                                '|# # #|',
                                '+ + + +',
                                '|# # #|',
                                '+W+-+W+']]}},
    'timber-house': {
        'cottage': {'seed': 1, 'levels': [['+W+-+',
                                           '|A A|',
                                           '+ + +',
                                           'WA A|',
                                           '+W+D+']]},
        'farm': {'about': 'a long house and a wing whose roof runs into it', 'seed': 3,
                 'levels': [['+-+W+-+',
                             'WA A|B|',
                             '+ + + +',
                             '|A ADBW',
                             '+D+O+W+',
                             '  WK|  ',
                             '  + +  ',
                             '  |KW  ',
                             '  +W+  ']], 'roofs': [{'rect': [0, 0, 3, 2], 'ridge': 'x'}, {'rect': [1, 2, 1, 2], 'ridge': 'z', 'into': 'first'}]},
        'inn': {'about': 'two storeys, a stair, and a low wing against its wall', 'seed': 5,
                'levels': [['+-+W+-+W+',
                            '|AOB B B|',
                            '+ + + + +',
                            'WA|B < B|',
                            '+W+O+W+D+',
                            '  |K|    ',
                            '  + +    ',
                            '  |KD    ',
                            '  +W+    '],
                           ['+W+W+W+W+',
                            '|CDE E E|',
                            '+ + + + +',
                            'WC|E # E|',
                            '+W+-+W+W+']], 'roofs': [{'rect': [0, 0, 4, 2], 'ridge': 'x', 'level': 1}, {'rect': [1, 2, 1, 2], 'ridge': 'z', 'level': 0, 'into': 'first'}]}},
}


def make(name, seed=0, title=None):
    if name not in KITS: raise fx.FxError('no kit %r (have: %s)' % (name, ', '.join(KITS)))
    o, P = KITS[name](seed); ends = o['ends']; bases, pieces = {}, {}
    for n, (role, cls, L, *more) in P.items():
        L = [dict(p) for p in L]
        if kit_fields.ROLES[role][1] and role not in ('steps', 'doorstep', 'rail', 'rail_half'): L.append(_ends(ends, kind='low' if role == 'low' else 'wall'))
        if role in ('node', 'pier', 'pier_low', 'low_node'): h = o['wall_m' if 0 else 'node_m'] / 2 if role == 'node' else max(p['size_m'] / 2 if p['shape'] == 'post' else .24 for p in L); L.append(_snaps('low' if role == 'low_node' else 'wall', [[0, 0, h, 0], [h, 0, 0, 90], [0, 0, -h, 180], [-h, 0, 0, 270]]))
        for p in L:
            p['id'] = p['id'].replace('-', '_')
            if p.get('material', 1) is None: p['material'] = next(q['material'] for q in L if q.get('material'))
            for k in [k for k, v in p.items() if v is None]: del p[k]
        bases[n] = dict({'class': cls} if cls else {}, pieces=json.loads(json.dumps(L))); pieces[n] = dict({'as': role}, **(more[0] if more else {}))
    used = {str(p.get(k, '')).split('/')[0] for b in bases.values() for p in b['pieces'] for k in p}; sp = {'scn_version': 1, 'name': title or o['name'], 'about': (KITS[name].__doc__ or '').strip(), 'kind': 'kit', 'style': o['style'], 'seed': seed, 'materials': {n: m for n, m in o['materials'].items() if n in used}, 'nodes': o['nodes'], 'bases': bases,
          'kit': {'cell_m': 4, 'storey_m': 3, 'wall_m': o['wall_m'], 'node_m': o['node_m'], 'lift_m': .02, 'front': o['front'], 'pieces': pieces, 'layouts': json.loads(json.dumps(TRIALS[name]))}}
    return sp


# ------------------------------------------------------------------ reading a layout
class _Text:
    """a storey's characters: cell(c, r), edge('h', c, r) north of the cell, edge('v', c, r) west of it"""
    def __init__(self, L): self.L = L; self.rows = (len(L) - 1) // 2; self.cols = max([(len(l) - 1) // 2 for l in L] or [0])
    def at(self, x, y): return self.L[y][x] if 0 <= y < len(self.L) and 0 <= x < len(self.L[y]) else ' '
    def cell(self, c, r): return ' ' if c < 0 or r < 0 else self.at(2 * c + 1, 2 * r + 1)
    def edge(self, way, c, r): return self.at(2 * c + 1, 2 * r) if way == 'h' else self.at(2 * c, 2 * r + 1)


def _sides(way, c, r): return ((c, r - 1), (c, r)) if way == 'h' else ((c - 1, r), (c, r))
def _solid(ch): return ch not in ' =+'


def _have(K): H = {}; [H.setdefault(p['as'], []).append((n, float(p.get('weight', 1)), p)) for n, p in K['pieces'].items()]; return H


def faults(K, L):
    """what is wrong with a layout, in words; [] when it can be built"""
    if not isinstance(L, dict) or not isinstance(L.get('levels'), list) or not L['levels'] or any(not isinstance(x, list) or len(x) < 3 or not len(x) % 2 or any(not isinstance(s, str) for s in x) for x in L['levels']): return ['"levels": for each storey an odd number of lines of text, three or more']
    err = ['unknown key %r (%s)' % (k, ', '.join(LAYOUT)) for k in L if k not in LAYOUT]
    num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)
    if not isinstance(L.get('seed', 0), int) or isinstance(L.get('seed'), bool): err.append('"seed": a whole number, not %r' % (L['seed'],))
    R = L.get('rooms') or {}; O = L.get('roofs', 'auto')
    if not isinstance(R, dict) or any(not isinstance(v, dict) for v in R.values()): err.append('"rooms": {letter: {"floor_m": number}}, not %r' % (R,))
    else: err += ['room %s: "floor_m" is a number of metres, not %r' % (k, v['floor_m']) for k, v in R.items() if not num(v.get('floor_m', 0))]
    if O not in ('auto', 'none', None) and not (isinstance(O, list) and all(isinstance(r, dict) and isinstance(r.get('rect'), list) and len(r['rect']) == 4 and all(isinstance(x, int) for x in r['rect']) and isinstance(r.get('level', 0), int) for r in O)): err.append('"roofs": "auto", "none" or [{"rect": [column, row, columns, rows], "ridge", "level", "into"}], not %r' % (O,))
    if err: return err
    try: P = Plan(K, L)
    except fx.FxError as e: return getattr(e, 'errors', [str(e)])
    return P.errors


class Plan:
    """a layout as pieces on the grid. .cells {(storey, c, r): {'room', 'y', 'stair': yaw or None, 'open'}} .edges {(storey, way, c, r): {'as', 'y', 'base'}} .doors [...] .things [...]"""
    def __init__(self, K, L):
        self.K = K = dict({k: v[1] for k, v in _defaults().items() if v[1] is not None}, **K); self.L = L; self.have = _have(K); self.C, self.H = K['cell_m'], K['storey_m']; self.errors, self.notes = [], []; self.seed = int(L.get('seed', 0)); self.T = [_Text(x) for x in L['levels']]; self.cells, self.edges, self.things, self.doors, self.n, self.against = {}, {}, [], [], {}, set()
        self.low = next((p['height_m'] for _, _, p in self.have.get('low', []) if p.get('height_m')), None); self._cells(); self._edges()
        if not self.errors: self._build()
        self.errors = list(dict.fromkeys(self.errors))

    def bad(self, s, c, r, t): self.errors.append('storey %d, row %d, column %d: %s' % (s, r, c, t))

    def one(self, role, *key):
        """a piece for a role; the same key gives the same one"""
        L = self.have.get(role)
        if not L: return None
        x = fx.rnd(self.seed, 7, fx.hash32(*[k & 0xffffffff for k in (list(key) + [0, 0, 0, 0])[:4]]) % 99991, 0) * sum(w for _, w, _ in L)
        for n, w, _ in L:
            x -= w
            if x < 0: return n
        return L[-1][0]

    def _cells(self):
        rooms = self.L.get('rooms') or {}; stairs = []
        for s, T in enumerate(self.T):
            for r in range(T.rows):
                for c in range(T.cols):
                    ch = T.cell(c, r)
                    if ch in ' .': continue
                    if ch in CLIMB: stairs.append((s, c, r, CLIMB[ch])); continue
                    if ch != '#' and not ch.isalpha(): self.bad(s, c, r, 'a cell is a letter, one of ^ v < >, # or a space, not %r' % ch); continue
                    self.cells[s, c, r] = {'room': ch.upper() if ch != '#' else None, 'y': s * self.H + float((rooms.get(ch.upper()) or {}).get('floor_m', 0)), 'stair': None, 'open': ch == '#', 'pillar': ch.islower()}
        for s, c, r, yaw in stairs:
            dx, dz = WAY[yaw]; foot = self.cells.get((s, c - dx, r - dz)); T = self.T[s]; near = [self.cells[s, a, b] for a, b, w, x, y in ((c + 1, r, 'v', c + 1, r), (c - 1, r, 'v', c, r), (c, r + 1, 'h', c, r + 1), (c, r - 1, 'h', c, r)) if T.edge(w, x, y) == ' ' and (s, a, b) in self.cells and self.cells[s, a, b]['room']]
            if not near: self.bad(s, c, r, 'a stair joins a room: leave an edge of its cell open'); continue
            if foot not in near: self.bad(s, c, r, 'this stair starts against a wall: leave column %d, row %d open to it, in the same storey' % (c - dx, r - dz)); continue       # from the side one would have a strip of 0.25 m
            home = foot; self.cells[s, c, r] = {'room': home['room'], 'y': home['y'], 'stair': yaw, 'open': False, 'pillar': False}
            if not self.have.get('stair'): self.bad(s, c, r, 'the kit has no stair')
            top = self.cells.get((s + 1, c + dx, r + dz)); over = self.cells.get((s + 1, c, r)); gap = _between(c, r, c + dx, r + dz)
            if s + 1 >= len(self.T) or not top or top['room'] is None: self.bad(s, c, r, 'this stair ends in the air: draw a room in the storey above at column %d, row %d' % (c + dx, r + dz)); continue
            if over and over['room']: self.bad(s + 1, c, r, 'over a stair: draw # here')
            if self.T[s + 1].edge(*gap) not in ' DO': self.bad(s + 1, c, r, 'the stair arrives against a wall')
            if abs(top['y'] - home['y'] - self.H) > 1e-6: self.bad(s, c, r, 'the stair climbs %.2f m and the floor above is %.2f m up' % (self.H, top['y'] - home['y']))
            self.cells[s + 1, c, r] = {'room': None, 'y': top['y'], 'stair': None, 'open': True, 'pillar': False, 'half': yaw, 'joined': top['room']}
        for rm, v in rooms.items():
            y = (v or {}).get('floor_m', 0); n = y / self.low if self.low else 0
            if y and (not self.low or abs(n - round(n)) > 1e-6 or y < 0): self.errors.append('rooms.%s.floor_m: %s' % (rm, 'a number of times %g, not under 0' % self.low if self.low else 'this kit has no "low" piece to raise a floor with'))
        if not any(x['room'] for x in self.cells.values()): self.errors.append('no room is drawn')
        for (s, c, r), x in self.cells.items():
            if s and x['room'] and not (s - 1, c, r) in self.cells: self.notes.append('storey %d, row %d, column %d hangs out over nothing' % (s, r, c))
            if x['open'] and not s: self.bad(s, c, r, '# on the ground: there is no room below')

    def _edges(self):
        for s, T in enumerate(self.T):
            for way in 'hv':
                for r in range(T.rows + 1):
                    for c in range(T.cols + 1):
                        if way == 'h' and c >= T.cols or way == 'v' and r >= T.rows: continue
                        ch = T.edge(way, c, r); A, B = (self.cells.get((s,) + p) for p in _sides(way, c, r)); L = [x for x in (A, B) if x]
                        if ch not in ' +' and ch not in EDGES: self.bad(s, c, r, 'an edge is one of %s or a space, not %r' % (' '.join(EDGES), ch)); continue
                        if not L:
                            if ch in EDGES: self.bad(s, c, r, 'a wall with no room beside it')
                            continue
                        in_ = [x for x in L if x['room'] or x.get('joined')]
                        if ch in ' +':
                            if len(L) == 1 and L[0]['room']: self.bad(s, c, r, 'the room %s is open to the outside here: draw its wall' % L[0]['room'])
                            elif len(L) == 2 and A['room'] and B['room'] and A['y'] != B['y']: self.bad(s, c, r, 'floors at %g and %g m meet without a wall' % (A['y'], B['y']))
                            elif len(L) == 2 and A['room'] != B['room'] and (A['open'] != B['open']) and self.have.get('rail') and not self._arrives(s, way, c, r): self.edges[s, way, c, r] = {'as': 'rail', 'y': max(x['y'] for x in L), 'auto': True}
                            continue
                        y = max(x['y'] for x in L); as_ = EDGES[ch]
                        if as_ == 'door' and any(not x['room'] for x in L): self.bad(s, c, r, 'a door over an open well')
                        if as_ == 'door' and len(L) == 1 and s: self.notes.append('storey %d: a door to the outside at column %d, row %d' % (s, c, r))
                        if as_ == 'rail' and len({x['y'] for x in L}) > 1: self.bad(s, c, r, 'a rail between two heights: draw a wall')
                        if as_ not in ('wall', 'plain') and not self.have.get(as_): self.bad(s, c, r, 'the kit has no %s' % as_)
                        self.edges[s, way, c, r] = {'as': as_, 'y': y, 'from': min([x['y'] for x in L if not x['open']] or [y]) if len(L) == 2 else s * self.H if s else 0.0, 'outer': len(L) == 1}

    def _arrives(self, s, way, c, r):
        """the foot or the head of a stair's well"""
        for p, q in (_sides(way, c, r), _sides(way, c, r)[::-1]):
            w = self.cells.get((s,) + p) or {}
            if w.get('half') is not None:
                dx, dz = WAY[w['half']]
                if q == (p[0] + dx, p[1] + dz): return True
        return False

    def add(self, base, x, y, z, yaw, what, s, why=''):
        k = 's%d.%s' % (s, what); self.n[k] = self.n.get(k, -1) + 1; self.things.append({'id': '%s.%02d' % (k, self.n[k]), 'base': base, 'at': [x, z], 'lift_m': round(y, 6), 'yaw_deg': yaw}); return self.things[-1]

    def _on_edge(self, base, way, c, r, y, flip, what, s):
        """flip: the piece's +Z looks to the lower cell number's side (north, west)"""
        C = self.C; at = (c * C, r * C, 0) if way == 'h' and not flip else ((c + 1) * C, r * C, 180) if way == 'h' else (c * C, (r + 1) * C, 90) if not flip else (c * C, r * C, 270); return self.add(base, at[0], y, at[1], at[2], what, s)

    def _on_cell(self, base, c, r, y, yaw, what, s):
        C = self.C; x, z = {0: (c, r), 90: (c, r + 1), 180: (c + 1, r + 1), 270: (c + 1, r)}[yaw]; return self.add(base, x * C, y, z * C, yaw, what, s)

    def _build(self):
        K, H, half = self.K, self.H, self.have; last = None; spans = {}
        for (s, way, c, r), e in sorted(self.edges.items()):
            A, B = (self.cells.get((s,) + p) for p in _sides(way, c, r)); h = lambda *k: fx.rnd(self.seed, 11, (s * 7919 + c * 211 + r * 31 + (way == 'v')) & 0xffff, *k)
            if e['as'] in ('rail',):
                C = self.C; w = next((x for x in (A, B) if x and x.get('half') is not None), None); flip = False
                if w is not None and e.get('auto'):                                   # a well: only the stair's half is open. Where the edge runs along the half slab the floor goes on
                    yaw = w['half']; mine = A if w is A else B; p = _sides(way, c, r)[0 if w is A else 1]; dx, dz = WAY[yaw]; q = _sides(way, c, r)[1 if w is A else 0]
                    if q == (p[0] - dx, p[1] - dz): self._half_rail(p, yaw, e['y'], s); continue
                    left = (dz, -dx)                                                  # the stair climbs in the half on its left hand
                    if q != (p[0] + left[0], p[1] + left[1]): continue                # beside the half slab: floor to floor
                self._on_edge(self.one('rail', s, c, r), way, c, r, e['y'], flip, 'rail', s); continue
            as_ = e['as']; key = (s, c, r, way == 'v')
            if as_ == 'wall': as_ = 'detail' if half.get('detail') and e['outer'] and h(2) < .34 and last != 'detail' else 'wall'
            if as_ == 'plain': base = half['wall'][0][0]
            else: base = self.one(as_, *key)
            last = as_; inner = A is not None                                           # the lower cell number's side
            if e['outer']: flip = inner if K['front'] == 'in' else not inner
            else:
                flip = bool(h(4) < .5)
                if A['y'] != B['y']: flip = A['y'] < B['y']                             # it looks at the lower room
                elif A['open'] != B['open']: flip = not A['open']
            e.update(base=base, flip=flip); y0 = e['from']
            for k in range(int(round((e['y'] - y0) / self.low)) if self.low and e['y'] > y0 else 0): self._on_edge(self.one('low'), way, c, r, y0 + k * self.low, flip, 'wall', s)
            self._on_edge(base, way, c, r, e['y'], flip, 'wall', s); under = e['outer'] and not s and half.get('doorstep') and half.get('low')
            if under: self._on_edge(self.one('low'), way, c, r, -self.low, flip, 'foot', s); y0 = -self.low
            if e['as'] in ('door', 'arch'):
                self.doors.append({'storey': s, 'edge': [way, c, r], 'outer': e['outer'], 'rooms': [x and x['room'] for x in (A, B)], 'y': e['y'], 'as': e['as']})
                if under: self._on_edge(self.one('doorstep'), way, c, r, 0.0, flip, 'step', s)
                elif e['y'] > e['from'] and not (e['outer'] and s):
                    n = (e['y'] - e['from']) / self.low
                    if n > 1.01 or not half.get('steps'): self.bad(s, c, r, 'a door %.2f m over the floor beside it, and the kit has %s' % (e['y'] - e['from'], 'steps for %.2f' % self.low if half.get('steps') else 'no steps'))
                    else: self._on_edge(self.one('steps'), way, c, r, e['from'], flip, 'step', s)
            for n in ((c, r), (c + 1, r) if way == 'h' else (c, r + 1)): spans.setdefault((s,) + n, []).append((e['y'], e['y'] + H, e['from'], under))
        for (s, c, r), L in sorted(spans.items()):
            x, z = c * self.C, r * self.C
            if len({(a, b) for a, b, _, _ in L}) == 1 and all(a == f for a, _, f, _ in L): self.add(self.one('node'), x, L[0][0], z, 0, 'node', s)
            else:                                                                       # a pier from the lowest foot to the highest top: low parts below, the whole one on them
                if not half.get('pier') or not half.get('pier_low'): self.errors.append('storey %d: walls of different heights meet at column %d, row %d, and the kit has no pier' % (s, c, r)); continue
                y = min(f for _, _, f, _ in L); top = max(b for _, b, _, _ in L)
                for k in range(int(round((top - y - H) / self.low))): self.add(self.one('pier_low'), x, y + k * self.low, z, 0, 'node', s)
                self.add(self.one('pier'), x, top - H, z, 0, 'node', s)
            if any(u for *_, u in L) and half.get('low_node'): self.add(self.one('low_node'), x, -self.low, z, 0, 'foot', s)
        for (s, c, r), q in sorted(self.cells.items()):
            if q.get('half') is not None: self._on_half(q, s, c, r)
            if q['open']: continue
            raised = s > 0; b = self.one('upper' if raised and half.get('upper') else 'floor', s, c, r)
            if b: self._on_cell(b, c, r, q['y'], 0, 'floor', s)
            if q['stair'] is not None: self._on_cell(self.one('stair'), c, r, q['y'], q['stair'], 'stair', s)
            if q['pillar'] and half.get('pillar'): self.add(self.one('pillar'), (c + .5) * self.C, q['y'], (r + .5) * self.C, 0, 'pillar', s)
        self._roofs()

    def _on_half(self, q, s, c, r):
        """over a stair: its own half stays open, the other is floored"""
        C = self.C; yaw = q['half']; b = next((n for n, _, p in self.have.get('upper_half', []) if p.get('side', 0) == yaw), None)
        if b: self._on_cell(b, c, r, q['y'], 0, 'floor', s)
        if self.have.get('rail'): x, z, a = {0: (c + .5, r + 1, 90), 90: (c + 1, r + .5, 180), 180: (c + .5, r, 270), 270: (c, r + .5, 0)}[yaw]; self.add(self.one('rail'), x * C, q['y'], z * C, a, 'rail', s)
        dx, dz = WAY[yaw]; foot, right = (c - dx, r - dz), (c - dz, r + dx); bare = lambda p: (s,) + _between(c, r, *p) not in self.edges and not (self.cells.get((s,) + p) or {}).get('room')
        if self.have.get('rail') and bare(right): x, z, a = {0: (c + 1, r + 1, 90), 90: (c + 1, r, 180), 180: (c, r, 270), 270: (c, r + 1, 0)}[yaw]; self.add(self.one('rail'), x * C, q['y'], z * C, a, 'rail', s)
        if self.have.get('rail_half') and bare(foot): self._half_rail((c, r), yaw, q['y'], s, .5)

    def _half_rail(self, p, yaw, y, s, over=0):
        """across the foot of a well: in the stair's half, or in the floored one"""
        b = self.one('rail_half'); C = self.C; c, r = p
        if b: x, z = {0: (c + over, r + 1), 90: (c + 1, r + 1 - over), 180: (c + 1 - over, r), 270: (c, r + over)}[yaw]; self.add(b, x * C, y, z * C, yaw, 'rail', s)

    def _roofs(self):
        want = self.L.get('roofs', 'auto'); R = self.have.get('roof')
        if want in ('none', None) or not R and want == 'auto': return
        top = len(self.T) - 1; cells = [(c, r) for s, c, r in self.cells if s == top]
        if want == 'auto':
            c0, r0, c1, r1 = min(c for c, _ in cells), min(r for _, r in cells), max(c for c, _ in cells) + 1, max(r for _, r in cells) + 1; w, h = c1 - c0, r1 - r0
            if len(cells) != w * h or min(w, h) > 2: self.notes.append('no roof: the top storey is not a rectangle one or two cells deep; say "roofs"'); return
            want = [{'rect': [c0, r0, w, h], 'ridge': 'x' if w >= h and h <= 2 else 'z', 'level': top}]
        for q in want:
            if not isinstance(q, dict) or set(q) - {'rect', 'ridge', 'level', 'into'} or not isinstance(q.get('rect'), list) or len(q['rect']) != 4 or q.get('ridge', 'x') not in ('x', 'z') or q.get('into') not in (None, 'first', 'last'): self.errors.append('roofs: {"rect": [column, row, columns, rows], "ridge": "x" or "z", "level", "into": "first" or "last"}'); continue
            c, r, w, h = q['rect']; x = q.get('ridge', 'x') == 'x'; n, span = (w, h) if x else (h, w); s = q.get('level', top); y = (s + 1) * self.H; pick = {k: next((b for b, _, p in self.have.get(k, []) if p.get('span', 1) == span), None) for k in ('roof', 'roof_end', 'roof_into')}
            if None in (pick['roof'], pick['roof_end']): self.errors.append('roofs: the kit has no roof %d cells deep' % span); continue
            C = self.C; mid = (r + span / 2.) * C if x else (c + span / 2.) * C; at = lambda i, back: ((c + i) * C, mid) if x else (mid, (r + i) * C)          # i: along the ridge. The ridge along z is a quarter turn: local +X is world +Z at 270
            for i in range(n):
                first, lst = i == 0, i == n - 1; into = q.get('into')
                if first and into != 'first': px, pz = at(i, 0); self.add(pick['roof_end'], px, y, pz, 0 if x else 270, 'roof', s)
                elif lst and into != 'last': px, pz = at(i + 1, 1); self.add(pick['roof_end'], px, y, pz, 180 if x else 90, 'roof', s)
                else: px, pz = at(i, 0); self.add(pick['roof'], px, y, pz, 0 if x else 270, 'roof', s)
            if n == 1 and into is None: self.errors.append('roofs: a roof one cell long needs a neighbour ("into"), or two cells')
            if q.get('into'):
                f = q['into'] == 'first'; past = [(c - 1 if f else c + w, r + j) if x else (c + j, r - 1 if f else r + h) for j in range(span)]
                if all((s + 1,) + p in self.cells for p in past): self.against.add((0 if x else 2, ((c if f else c + w) if x else (r if f else r + h)) * C, y)); continue          # against the wall of a higher storey
                if not pick['roof_into']: self.errors.append('roofs: the kit has nothing that runs into another roof'); continue
                px, pz = at(0 if f else n, f); self.add(pick['roof_into'], px, y, pz, ((180 if f else 0) if x else (90 if f else 270)), 'roof', s)

    # -------------------------------------------------------------- who can get where
    def links(self):
        """[(cell, cell, why)]: where one can walk; None is the outside"""
        out = []
        for (s, c, r), q in self.cells.items():
            for way, p in (('h', (c, r - 1)), ('v', (c - 1, r))):
                e = self.edges.get((s, way, c, r)); o = self.cells.get((s,) + p)
                if o and not e and q['room'] and o['room'] and q['y'] == o['y'] or o and e and e['as'] in ('door', 'arch') and q['room'] and o['room']: out.append(((s, c, r), (s,) + p, e['as'] if e else 'open'))
            if q['stair'] is not None: dx, dz = WAY[q['stair']]; out.append(((s, c, r), (s + 1, c + dx, r + dz), 'stair'))
        for d in self.doors:
            if d['outer'] and not d['storey']: p = next(p for p in _sides(*d['edge']) if (0,) + p in self.cells); out.append((None, (0,) + p, 'door'))
        return out

    def reached(self, start=None):
        L = self.links(); near = {}; [near.setdefault(x, []).append(y) for a, b, _ in L for x, y in ((a, b), (b, a))]
        seen = {start if start is not None or None in near else min(k for k, q in self.cells.items() if q['room'])}; todo = list(seen)
        while todo:
            for n in near.get(todo.pop(), []):
                if n not in seen: seen.add(n); todo.append(n)
        return seen

    def rooms(self): R = {}; [R.setdefault((k[0], q['room']), []).append(k) for k, q in sorted(self.cells.items()) if q['room']]; return R

    def data(self):
        got = self.reached(); return {'cell_m': self.C, 'storey_m': self.H, 'rooms': [{'storey': s, 'room': n, 'floor_m': self.cells[L[0]]['y'], 'm2': len(L) * self.C ** 2, 'cells': [list(k[1:]) for k in L], 'reached': any(k in got for k in L)} for (s, n), L in self.rooms().items()], 'doors': self.doors, 'notes': self.notes}


def _defaults(): from lowpoly import scn_registry; return scn_registry.FIELDS['kit']['keys']
def _between(c, r, c2, r2): e = ('h', c, max(r, r2)) if c == c2 else ('v', max(c, c2), r); return e


def scene(species, L, name, K):
    P = Plan(K, L)
    if P.errors: raise fx.FxError(P.errors)
    X = [t['at'][0] for t in P.things]; Z = [t['at'][1] for t in P.things]; mx, mz = (min(X) + max(X)) / 2, (min(Z) + max(Z)) / 2; mx, mz = round(mx / P.C) * P.C, round(mz / P.C) * P.C                           # whole cells: the pictures on the ground keep their phase
    drop = P.low if any(t['id'].startswith('s0.foot') for t in P.things) else 0
    return {'scene_version': 1, 'name': name, 'size_m': [max(X) - min(X) + 10, max(Z) - min(Z) + 10], 'things': [dict({'species': species}, **dict(t, at=[t['at'][0] - mx, t['at'][1] - mz], lift_m=round(t['lift_m'] + drop, 6))) for t in P.things]}, P


# ------------------------------------------------------------------ proof
def turned(P, t):
    """points of a piece where a thing of the layout stands; quarter turns are exact"""
    q = t['yaw_deg'] % 360; f = {0: lambda x, z: (x, z), 90: lambda x, z: (z, -x), 180: lambda x, z: (-x, -z), 270: lambda x, z: (-z, x)}[q]; a, b = t['at']; h = t['lift_m']; return [((lambda u: (u[0] + a, p[1] + h, u[1] + b))(f(p[0], p[2]))) for p in P]


def outline(mesh, axis, at, tol=EPS):
    """the points of a mesh in a plane across x (0) or z (2), as (across, up), each once"""
    return sorted({(round(p[2 - axis], 4) + 0.0, round(p[1], 4) + 0.0) for p in mesh['P'] if abs(p[axis] - at) < tol})


def _faces(mesh, axis, at, sign):
    """triangles in that plane whose front looks along sign, as (across, up)"""
    out = []
    for t in mesh['T']:
        A = [mesh['P'][i] for i in t]
        if all(abs(p[axis] - at) < EPS for p in A):
            n = _cross(_sub(A[1], A[0]), _sub(A[2], A[0]))
            if n[axis] * sign > 1e-9: out.append([(p[2 - axis], p[1]) for p in A])
    return out


def _covers(T, p, tol=EPS):
    for a, b, c in T:
        s = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if abs(s) < 1e-12: continue
        if all(((v[0] - u[0]) * (p[1] - u[1]) - (v[1] - u[1]) * (p[0] - u[0])) * (1 if s > 0 else -1) >= -tol * max(1e-9, math.dist(u, v)) for u, v in ((a, b), (b, c), (c, a))): return True
    return False


class Proof:
    def __init__(self, sp):
        from lowpoly import scenery
        self.sp = sp if isinstance(sp, scenery.Species) else scenery.Species(sp); self.K = self.sp.d['kit']; self.M = {}; self.faults = []; self.joins = self.floors = self.points = 0; self.worst_m = 0.0; self.pieces()

    def mesh(self, b):
        if b not in self.M:
            from lowpoly import scenery
            i = scenery.assemble(self.sp, 0, base=b); m = i.whole(); self.M[b] = {'P': m['P'], 'T': m['T'], 'UV': m['UV'], 'M': m['M'], 'N': m['N'], 'marks': self.sp.bases[b].marks}
        return self.M[b]

    def say(self, t): self.faults.append(t) if t not in self.faults else None

    def same(self, A, B, what):
        """two outlines of the same points, to a millimetre"""
        self.points += len(A)
        if not A or not B: self.say('%s: nothing there to join' % what); return
        far = max(min(math.dist(p, q) for q in Y) for X, Y in ((A, B), (B, A)) for p in X); self.worst_m = max(self.worst_m, far)
        if len(A) != len(B) or far > EPS: self.say('%s: %d points against %d, up to %.1f mm apart' % (what, len(A), len(B), 1000 * far))

    def pieces(self):
        """each piece alone: does it end where its neighbours begin?"""
        K, C, h = self.K, self.K['cell_m'], self.K['node_m'] / 2.0; ref = {}
        for n, m in self.sp.d['materials'].items():
            k = C / m['tile_m']
            if m['phase'] == 'world' and abs(k - round(k)) > 1e-6: self.say('material %s: %g m across, which does not divide the cell of %g m: its picture breaks off at every join' % (n, m['tile_m'], C))
        for b, p in K['pieces'].items():
            m = self.mesh(b); role = p['as']
            if role in kit_fields.ROLES and kit_fields.ROLES[role][1] and role not in ('steps', 'doorstep', 'rail', 'rail_half'):
                k = 'low' if role == 'low' else 'open' if role == 'arch' and not [q for q in outline(m, 0, h) if q[1] < .5] else 'wall'; w = K['wall_m'] if k != 'low' else None
                for at, sign in ((h, 1), (C - h, -1)):
                    o = [(round(a * sign, 4) + 0.0, y) for a, y in outline(m, 0, at)]; out = [q[0] for q in m['P']]
                    if min(out) < h - EPS or max(out) > C - h + EPS: self.say('%s reaches into its neighbour: x from %.3f to %.3f, and the wall is from %.3f to %.3f' % (b, min(out), max(out), h, C - h))
                    o = sorted({(abs(a), y) for a, y in o})                                                        # both ends and both ways round
                    if k == 'wall' and o and (abs(max(y for _, y in o) - K['storey_m']) > EPS or abs(min(y for _, y in o)) > EPS): self.say('%s: its end is from %.3f to %.3f m high, a storey is %g' % (b, min(y for _, y in o), max(y for _, y in o), K['storey_m']))
                    if k == 'wall' and o and max(a for a, _ in o) > w / 2 + EPS: self.say('%s: its end is %.3f m thick, over wall_m %.3f' % (b, 2 * max(a for a, _ in o), w))
                    e = sorted({(max(a for a, _ in o), f(y for _, y in o)) for f in (min, max)}) if o else []
                    if k in ref: self.same(e, ref[k][1], '%s against %s, at x = %g' % (b, ref[k][0], at))
                    elif e: ref[k] = (b, e)
            if role in ('floor', 'upper', 'upper_half'):
                X = [q[0] for q in m['P']]; Z = [q[2] for q in m['P']]; y = max(q[1] for q in m['P'])
                if abs(y - K['lift_m']) > EPS: self.say('%s: its floor is %.3f m over its level, lift_m says %.3f' % (b, y, K['lift_m']))
                for axis, at, U in ((0, min(X), Z), (0, max(X), Z), (2, min(Z), X), (2, max(Z), X)): self.same([q for q in outline(m, axis, at) if q[1] > y - EPS], [(C / 2 * i, round(y, 4)) for i in range(int(round(2 * min(U) / C)), int(round(2 * max(U) / C)) + 1)], '%s, the edge at %s = %g (a point every %g m)' % (b, 'xyz'[axis], at, C / 2))
            if role in ('roof', 'roof_end', 'roof_into'):
                k = 'roof', p.get('span', 1)
                for at in ((0, C) if role == 'roof' else (C,) if role == 'roof_end' else (0,)):
                    o = outline(m, 0, at)
                    if k in ref: self.same(o, ref[k][1], '%s against %s, at x = %g' % (b, ref[k][0], at))
                    elif o: ref[k] = b, o
            if role in ('stair', 'steps', 'doorstep'):
                rise = K['storey_m'] if role == 'stair' else p.get('height_m', 1); z = 0.0 if role == 'stair' else max(K['wall_m'] / 2, max((q[2] for x, y in K['pieces'].items() if y['as'] == 'low' and role == 'doorstep' for q in self.mesh(x)['P']), default=0)); top = max(q[1] for q in m['P'] if abs(q[2] - z) < EPS) if any(abs(q[2] - z) < EPS for q in m['P']) else None; want = (0 if role == 'doorstep' else rise) + (0 if role == 'doorstep' else K['lift_m'])
                if top is None or not -EPS <= want - top <= .021: self.say('%s: its head is at %s, the floor there at %.3f (z = %g)' % (b, top, want, z))

    def layout(self, L, name='layout'):
        """the pieces set down: every wall's end against the faces of what stands at its crossing; every floor's edge against the next; rooms all round; who gets where"""
        P = Plan(self.K, L)
        if P.errors: [self.say('%s: %s' % (name, e)) for e in P.errors]; return P
        K, C, h = self.K, self.K['cell_m'], self.K['node_m'] / 2.0; ends, face, floors, roofs = [], {}, {}, {}
        for t in P.things:
            role = K['pieces'][t['base']]['as']; m = self.mesh(t['base']); W = dict(m, P=turned(m['P'], t), N=turned(m['N'], dict(t, at=[0, 0], lift_m=0)))
            if kit_fields.ROLES[role][1] and role not in ('steps', 'doorstep', 'rail', 'rail_half'):
                for x, s in ((h, -1), (C - h, 1)):
                    a, = turned([(x, 0, 0)], dict(t, lift_m=0)); o, = turned([(s, 0, 0)], dict(t, at=[0, 0], lift_m=0)); axis = 0 if abs(o[0]) > .5 else 2; ends.append((t, W, axis, a[axis], 1 if o[axis] > 0 else -1, tuple(round((a[j] + o[j] * h) / C) for j in (0, 2))))
            elif role in ('node', 'pier', 'pier_low', 'low_node'): face.setdefault(tuple(int(round(v / C)) for v in t['at']), []).append((t, W))
            elif role in ('floor', 'upper', 'upper_half'):
                for (a, i), (b, j) in ((x, y) for tri in W['T'] for x, y in ((((W['P'][tri[k]]), tri[k]), ((W['P'][tri[k - 2]]), tri[k - 2])) for k in range(3))):
                    if abs(a[1] - b[1]) < 1e-9 and abs(a[1] - t['lift_m'] - K['lift_m']) < EPS and m['N'][i][1] > .5: floors.setdefault((tuple(round(v, 3) + 0.0 for v in a), tuple(round(v, 3) + 0.0 for v in b)), []).append((t['id'], W['UV'][i], W['UV'][j], W['M'][0]))
            elif role.startswith('roof'):
                for x, s in ((0, -1), (C, 1)):
                    if role == 'roof_end' and x == 0 or role == 'roof_into' and x: continue
                    a, = turned([(x, 0, 0)], t); o, = turned([(s, 0, 0)], dict(t, at=[0, 0], lift_m=0)); axis = 0 if abs(o[0]) > .5 else 2; roofs.setdefault((axis, round(a[axis], 3), round(a[2 - axis], 3), t['lift_m']), []).append((t['id'], outline(W, axis, a[axis])))
        for t, W, axis, at, sign, node in ends:
            self.joins += 1; o = outline(W, axis, at)
            if not o: continue
            F = [(f, x) for x, w in face.get(node, []) for f in [_faces(w, axis, at, -sign)] if f]
            far = [w for _, w in face.get(node, []) if min(q[axis] for q in w['P']) + EPS < at < max(q[axis] for q in w['P']) - EPS]                    # a pier or a wider foot: the end lies inside it
            inside = lambda p: any(min(q[2 - axis] for q in w['P']) - EPS <= p[0] <= max(q[2 - axis] for q in w['P']) + EPS and min(q[1] for q in w['P']) - EPS <= p[1] <= max(q[1] for q in w['P']) + EPS for w in far)
            T = [q for f, _ in F for q in f]; bad = [p for p in o if not _covers(T, p) and not inside(p)]; self.points += len(o)
            if F:
                for x, w in ((x, w) for x, w in face[node]):                                                     # where both are of one material the picture must run on over the join
                    V = {}; [V.setdefault((round(p[0], 3), round(p[1], 3), round(p[2], 3)), []).append((n, uv, a)) for p, n, uv, a in _corners(w)]
                    for p, n, uv, a in _corners(W):
                        for n2, uv2, a2 in V.get((round(p[0], 3), round(p[1], 3), round(p[2], 3)), ()) if abs(p[axis] - at) < EPS else ():
                            if a == a2 and _dot(n, n2) > .999 and abs(n[1]) < .5:
                                d = max(abs((u - v + .5) % 1 - .5) for u, v in list(zip(uv, uv2))[:2 if t['lift_m'] == x['lift_m'] else 1])           # between storeys only sideways: 3 m is no whole picture
                                if d > .002: self.say('%s: the picture jumps by %.0f%% between %s and %s' % (name, 100 * d, t['base'], x['base']))
            if bad: self.say('%s: %s ends open at the crossing (%d, %d): %d of its %d corners meet nothing, the first %.2f m up' % (name, t['id'], node[0], node[1], len(bad), len(o), bad[0][1]))
        at = {}
        for (a, b), L_ in floors.items(): at.setdefault(a, []).append(b)
        for (a, b), L_ in floors.items():
            for i, ua, ub, mat in L_:
                for j, vb, va, mat2 in floors.get((b, a), ()):
                    if i != j:
                        self.floors += 1; self.points += 2
                        if mat == mat2 and max(abs((x - y + .5) % 1 - .5) for x, y in zip(ua + ub, va + vb)) > .002: self.say('%s: the picture jumps between the floors %s and %s' % (name, i, j))
        for (s, c, r), q in P.cells.items():                                       # neighbours on one height share the whole edge, or an edge of points nobody shares is a crack
            for c2, r2 in ((c + 1, r), (c, r + 1)):
                o = P.cells.get((s, c2, r2))
                if not o or q['open'] or o['open'] or q['y'] != o['y']: continue
                x0, z0 = (c2 * C, r2 * C); y = q['y'] + K['lift_m']; pts = [(x0, y, z0 + C / 2 * k) if c2 > c else (x0 + C / 2 * k, y, z0) for k in range(3)]; pts = [tuple(round(v, 3) + 0.0 for v in p) for p in pts]
                for a, b in zip(pts, pts[1:]):
                    if (a, b) not in floors or (b, a) not in floors: self.say('%s: the floors of (%d, %d) and (%d, %d) do not share an edge' % (name, c, r, c2, r2))
        for k, L_ in roofs.items():
            if len(L_) == 2: self.joins += 1; self.same(L_[0][1], L_[1][1], '%s: %s against %s' % (name, L_[0][0], L_[1][0]))
            elif not any(t['id'] == L_[0][0] and K['pieces'][t['base']]['as'] == 'roof_into' for t in P.things) and (k[0], k[1], k[3]) not in P.against: self.say('%s: the roof %s ends open' % (name, L_[0][0]))
        got = P.reached()
        for (s, n), L_ in P.rooms().items():
            if not any(k in got for k in L_): self.say('%s: nobody gets into the room %s of storey %d: it has no door, arch or stair' % (name, n, s))
        return P


def _corners(m): return [(m['P'][i], m['N'][i], m['UV'][i], a) for t, a in zip(m['T'], m['M']) for i in t]


def prove(sp, layouts=None):
    X = Proof(sp)
    for n, L in (X.K['layouts'] if layouts is None else layouts).items(): X.layout(L, n)
    return X


# ------------------------------------------------------------------ walking, from the marks an engine gets
def surfaces(sp, P):
    """(boxes [(middle, quaternion, size)], walks [(polygon [[x, z]], holes, y) or (middle, quaternion, size)]) of a plan, from the marks alone"""
    from lowpoly import scenery
    boxes, walks = [], []
    for t in P.things:
        q = scenery.axis_q((0, 1, 0), t['yaw_deg']); put = lambda p: turned([p], t)[0]
        for m in sp.bases[t['base']].marks:
            e = m['extras']
            if m['name'] == 'collide.box': boxes.append((put(m['at']), fx.qmul(q, m['q']), m['size'], t['id']))
            elif m['name'] == 'walk' and e.get('polygon'): walks.append(([put((x, 0, z))[::2] for x, z in e['polygon']], [[put((x, 0, z))[::2] for x, z in h] for h in e.get('holes') or []], put(m['at'])[1], t['id']))
            elif m['name'] == 'walk': walks.append((put(m['at']), fx.qmul(q, m['q']), m['size'], t['id']))
    return boxes, walks


def walked(sp, P, step=.25, body=.3, tall=1.8, climb=.36):
    """floods the plan from its first way in with a figure body_m thick, on the exported walk surfaces between the exported boxes: {(storey, room): share of its floor reached}"""
    from lowpoly.str_geom import in_poly
    boxes, walks = surfaces(sp, P); inv = lambda q: (-q[0], -q[1], -q[2], q[3]); G = {}; cell = lambda x, z: (int(math.floor(x / step)), int(math.floor(z / step)))
    def grid(c, r, w, item): [G.setdefault((i, j), []).append(item) for i in range(int((c - w) // 2), int((c + w) // 2) + 1) for j in range(int((r - w) // 2), int((r + w) // 2) + 1)]
    for b in boxes: grid(b[0][0], b[0][2], math.hypot(*b[2][::2]) / 2 + body, ('b', b))
    for w in walks:
        if len(w[0]) > 2 and not isinstance(w[0][0], float): X, Z = [p[0] for p in w[0]], [p[1] for p in w[0]]; grid((min(X) + max(X)) / 2, (min(Z) + max(Z)) / 2, max(max(X) - min(X), max(Z) - min(Z)) / 2 + step, ('p', w))
        else: grid(w[0][0], w[0][2], max(w[2]) / 2 + step, ('r', w))
    near = lambda x, z: G.get((int(x // 2), int(z // 2)), ())
    def heights(x, z):
        out = [0.0] if not any(k == 'p' and in_poly(w[0], (x, z)) and w[2] < .5 for k, w in near(x, z)) else []
        for k, w in near(x, z):
            if k == 'p' and in_poly([tuple(p) for p in w[0]], (x, z)) and not any(in_poly([tuple(p) for p in h], (x, z)) for h in w[1]): out.append(w[2])
            if k == 'r':
                n = qrot(w[1], (0, 1, 0)); o = w[0]; y = o[1] - (n[0] * (x - o[0]) + n[2] * (z - o[2])) / n[1]; p = qrot(inv(w[1]), _sub((x, y, z), o))
                if abs(p[0]) <= w[2][0] / 2 + 1e-6 and abs(p[2]) <= w[2][2] / 2 + step: out.append(y)
        return out
    def free(x, y, z):
        for k, b in near(x, z):
            if k != 'b' or b[0][1] + b[2][1] / 2 < y + climb or b[0][1] - b[2][1] / 2 > y + tall: continue
            p = qrot(inv(b[1]), _sub((x, b[0][1], z), b[0]))
            if abs(p[0]) < b[2][0] / 2 + body and abs(p[2]) < b[2][2] / 2 + body: return False
        return True
    doors = [d for d in P.doors if d['outer'] and not d['storey']]; C = P.C; low = -(P.low or 0) if any(t['id'].startswith('s0.foot') for t in P.things) else 0.0
    if doors: way, c, r = doors[0]['edge']; k = 1 if (0, *_sides(way, c, r)[0]) in P.cells else -1; at = ((c + .5) * C, r * C + 1.6 * k) if way == 'h' else (c * C + 1.6 * k, (r + .5) * C); y0 = low
    else: c, r = next(k[1:] for k, q in sorted(P.cells.items()) if q['room']); at = (c * C + 1, r * C + 1); y0 = min(q['y'] for q in P.cells.values())
    X = [t['at'][0] for t in P.things]; Z = [t['at'][1] for t in P.things]; lim = (min(X) - 3, max(X) + 3, min(Z) - 3, max(Z) + 3); s0 = cell(*at); seen = {(s0, round(y0 / .1)): y0}; todo = [(s0, y0)]
    while todo:
        (i, j), y = todo.pop()
        for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (i + a, j + b); x, z = (n[0] + .5) * step, (n[1] + .5) * step
            if not (lim[0] < x < lim[1] and lim[2] < z < lim[3]): continue
            H = [v if v else low for v in heights(x, z)] if low else heights(x, z)
            for h in H:
                if abs(h - y) <= climb and (n, round(h / .1)) not in seen and free(x, h, z): seen[n, round(h / .1)] = h; todo.append((n, h))
    out = {}
    for (s, room), L in P.rooms().items():
        tot = hit = 0
        for _, c, r in L:
            y = P.cells[s, c, r]['y'] + P.K['lift_m']; k = int(round(C / step))
            for i in range(k):
                for j in range(k):
                    n = (int(round(c * C / step)) + i, int(round(r * C / step)) + j); x, z = (n[0] + .5) * step, (n[1] + .5) * step
                    if free(x, y, z): tot += 1; hit += any(abs(v - y) < .05 for v in (seen.get((n, q)) for q in range(round(y / .1) - 1, round(y / .1) + 2)) if v is not None)
        out[s, room] = hit / float(max(1, tot))
    return out


# ------------------------------------------------------------------ the command line
def _write(p, d): os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True); f = open(p, 'w', encoding='utf-8', newline='\n'); f.write(json.dumps(d, indent=1)); f.close(); print('wrote', p)


def _seen(path, folder):
    try: p = os.path.relpath(os.path.abspath(path), os.path.abspath(folder))
    except ValueError: p = os.path.abspath(path)                 # another drive
    return p.replace('\\', '/')


def main(argv):
    from lowpoly import scenery
    for f in (sys.stdout, sys.stderr): getattr(f, 'reconfigure', lambda **k: None)(encoding='utf-8')
    o, a = {}, []; it = iter(argv); knows = {'make': ('seed', 'name'), 'prove': (), 'layout': ('picture', 'storey', 'size', 'yaw', 'pitch', 'zoom')}
    def whole(k, low=None):
        try: v = int(o[k])
        except ValueError: raise fx.FxError('--%s takes a whole number, not %r' % (k, o[k]))
        if low is not None and v < low: raise fx.FxError('--%s: %d or more, not %d' % (k, low, v))
        return v
    def kit(p):
        d = scenery.load(p)
        if not isinstance(d, dict) or not isinstance(d.get('kit'), dict): raise fx.FxError('%s is no kit: it has no "kit" field. lp kit make writes one (%s)' % (p, ', '.join(KITS)))
        return d
    try:
        for x in it:
            if not x.startswith('--'): a.append(x); continue
            if a and a[0] in knows and x[2:] not in knows[a[0]]: raise fx.FxError('kit %s knows no %s (it knows: %s)' % (a[0], x, ', '.join('--' + k for k in knows[a[0]]) or 'none'))
            o[x[2:]] = next(it, None)
            if o[x[2:]] is None: raise fx.FxError('%s wants a value' % x)
        if a[:1] == ['make'] and len(a) == 3: _write(a[2], make(a[1], whole('seed') if 'seed' in o else 0, o.get('name'))); return 0
        if a[:1] == ['prove'] and len(a) == 2:
            sp = scenery.Species(kit(a[1])); X = prove(sp); print('%d pieces, %d layouts: %d wall and roof ends, %d floor edges, %d points; the worst %.3f mm off' % (len(sp.bases), len(X.K['layouts']), X.joins, X.floors, X.points, 1000 * X.worst_m))
            for n, L in X.K['layouts'].items():
                if not X.faults: print('  %s: walked to %s' % (n, ', '.join('%s%d %.0f%%' % (r, s, 100 * v) for (s, r), v in sorted(walked(sp, Plan(X.K, L)).items()))))
            for t in X.faults: print('  FAULT', t)
            return 1 if X.faults else 0
        if a[:1] == ['layout'] and len(a) == 4:
            K = dict(kit(a[1])['kit']); top = whole('storey', 0) if 'storey' in o else None
            if a[2] not in (K.get('layouts') or {}) and not os.path.isfile(a[2]): raise fx.FxError('no layout %r: neither a file nor one of the kit\'s own (%s)' % (a[2], ', '.join(K.get('layouts') or {}) or 'it has none'))
            L = K['layouts'][a[2]] if a[2] in (K.get('layouts') or {}) else fx.load(a[2]); e = faults(K, L)
            if e: raise fx.FxError(e)
            os.makedirs(a[3], exist_ok=True); S, P = scene(_seen(a[1], a[3]), L, os.path.splitext(os.path.basename(a[2]))[0], K)
            if top is not None: S['things'] = [t for t in S['things'] if int(t['id'].split('.')[0][1:]) <= top and '.roof.' not in t['id']]
            _write(os.path.join(a[3], 'scene.json'), S); _write(os.path.join(a[3], 'layout.json'), P.data())
            if o.get('picture') != 'no': from lowpoly import scn_cli; return scn_cli.main(['scene', os.path.join(a[3], 'scene.json'), '--out', a[3]] + [x for k in ('size', 'yaw', 'pitch', 'zoom') if k in o for x in ('--' + k, o[k])])
            return 0
    except (fx.FxError, OSError, ValueError) as e: [sys.stderr.write('kit: %s\n' % x) for x in getattr(e, 'errors', [str(e)])]; return 2
    print(__doc__); return 0 if a[:1] in ([], ['help']) else 2


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))

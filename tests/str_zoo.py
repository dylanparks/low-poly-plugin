"""Small buildings of our own, for the tests of str_shapes.py and as worked samples of how its shapes go together: each wall is said once, and what stands on it says "over"."""
B = {'beam': [0, .1875], 'post': [.1875, .34375], 'board': [.34375, .5625], 'rail': [.5625, .65625], 'edge': [.65625, .71875], 'carved': [.71875, .875], 'ends': [.875, 1]}
S = {'course': [0, .28125], 'step': [.28125, .46875], 'ledge': [.46875, .59375], 'cap': [.59375, .75], 'edge': [.75, .8125], 'carved': [.8125, 1]}
M = {'stone': {'motif': 'rubble_wall'}, 'block': {'motif': 'ashlar'}, 'sand': {'motif': 'sandstone'}, 'lime': {'motif': 'plaster'}, 'oak': {'motif': 'trim_timber', 'size': [256, 128], 'bands': B}, 'trim': {'motif': 'trim_stone', 'size': [256, 128], 'bands': S}, 'flags': {'motif': 'flagstone'},
     'boards': {'motif': 'boards'}, 'shingle': {'motif': 'shingle'}, 'slate': {'motif': 'slate'}, 'thatch': {'motif': 'thatch'}, 'lead': {'motif': 'sheet_metal'}}


def building(name, cls, pieces, nodes=None, **k):
    used = {str(p.get(x)).split('/')[0] for p in pieces for x in p}; N = {'roof': {'hide': True, 'about': 'over the player'}, 'over_door': {'hide': True}, 'upper': {'hide': True}}; on = {p.get('node') for p in pieces} | {o.get('over') for p in pieces for o in p.get('openings', [])}
    return dict({'scn_version': 1, 'name': name, 'kind': 'building', 'class': cls, 'materials': {m: dict(v, tile_m=4.0) for m, v in M.items() if m in used}, 'nodes': dict({n: v for n, v in N.items() if n in on}, **(nodes or {})), 'bases': {'house': {'pieces': pieces}}}, **k)


def rect(w, d): return [[-w / 2, -d / 2], [w / 2, -d / 2], [w / 2, d / 2], [-w / 2, d / 2]]            # side 2 is the front, toward +Z; side 0 the back; 1 the right


def chimney(x, z, top, w=1.0):
    return [{'id': 'stack', 'shape': 'wall', 'material': 'stone', 'path': [[x - w / 2, z - w / 2], [x + w / 2, z - w / 2], [x + w / 2, z + w / 2], [x - w / 2, z + w / 2]], 'height_m': top, 'thick_m': .32, 'foot_m': -.3}]


COTTAGE = building('Harrow End Cottage', 'house', [
    {'id': 'shell', 'shape': 'wall', 'material': 'stone', 'inside': 'lime', 'reveal': 'oak/board', 'top_material': 'oak/board', 'path': rect(8, 6), 'height_m': 2.8, 'thick_m': .42, 'foot_m': -.3, 'openings': [
        {'id': 'door', 'side': 2, 'at_m': 2.2, 'size_m': [1.4, 2.35], 'sill_m': .25, 'over': 'over_door'}, {'id': 'win', 'side': 2, 'at_m': 5.4, 'sill_m': 1.15, 'size_m': [.95, 1.15]}, {'id': 'win', 'side': 0, 'count': 2, 'sill_m': 1.15, 'size_m': [.95, 1.15]}, {'id': 'win', 'side': 1, 'at_m': 3.6, 'sill_m': 1.15, 'size_m': [.95, 1.15]}]},
    {'id': 'foot', 'shape': 'foundation', 'material': 'stone', 'over': 'shell', 'height_m': .3, 'flare_m': .16},
    {'id': 'floor', 'shape': 'slab', 'material': 'boards', 'inside': 'shell', 'level_m': .25},
    {'id': 'frames', 'shape': 'frame', 'material': 'oak/rail', 'of': 'shell', 'opening': 'win', 'width_m': .13, 'lip_m': .03}, {'id': 'panes', 'shape': 'leaf', 'material': 'lead', 'of': 'shell', 'opening': 'win', 'back_m': .2, 'edges': False},
    {'id': 'jambs', 'shape': 'frame', 'material': 'oak/post', 'of': 'shell', 'opening': 'door', 'width_m': .2, 'out_m': .07}, {'id': 'step', 'shape': 'beam', 'material': 'stone', 'from': [.1, .04, 3.35], 'to': [2.1, .04, 3.35], 'size_m': [.6, .3]},
    {'id': 'thatch', 'shape': 'roof', 'material': 'thatch', 'gable': 'lime', 'over': 'shell', 'node': 'roof', 'pitch_deg': 48, 'thick_m': .3, 'eave_m': .5, 'verge_m': .4, 'rolls': 4, 'sag_m': .14, 'lift_m': .16, 'columns': 4, 'gable_openings': [{'side': 1, 'size_m': [.6, .7], 'sill_m': 1.1}], 'gable_pane': 'lead', 'ridge_m': .2, 'ridge_material': 'oak/post'}] + chimney(-4.4, -.8, 8.0, 1.2))

ELL = building('Tanner\'s Ell', 'house', [
    {'id': 'shell', 'shape': 'wall', 'material': 'lime', 'reveal': 'oak/board', 'top_material': 'oak/board', 'path': [[-5, -3], [5, -3], [5, 2], [0, 2], [0, 6], [-5, 6]], 'height_m': 3, 'thick_m': .34, 'foot_m': -.3, 'openings': [
        {'id': 'door', 'side': 3, 'at_m': 1.2, 'size_m': [1.4, 2.4], 'sill_m': .2, 'head': 'round', 'rise_m': .3, 'arc': 4}, {'id': 'win', 'side': 0, 'count': 3, 'sill_m': 1.1, 'size_m': [.9, 1.2]}, {'id': 'win', 'side': 2, 'count': 2, 'sill_m': 1.1, 'size_m': [.9, 1.2]}, {'id': 'win', 'side': [1, 4], 'sill_m': 1.1, 'size_m': [.9, 1.2]}, {'id': 'win', 'side': 5, 'count': 2, 'sill_m': 1.1, 'size_m': [.9, 1.2]}]},
    {'id': 'foot', 'shape': 'foundation', 'material': 'stone', 'over': 'shell', 'height_m': .5}, {'id': 'floor', 'shape': 'slab', 'material': 'flags', 'inside': 'shell', 'level_m': .2},
    {'id': 'frames', 'shape': 'frame', 'material': 'oak/rail', 'of': 'shell', 'width_m': .13}, {'id': 'panes', 'shape': 'leaf', 'material': 'lead', 'of': 'shell', 'opening': 'win', 'back_m': .18, 'edges': False},
    {'id': 'long', 'shape': 'roof', 'material': 'slate', 'edge': 'oak/edge', 'gable': 'boards', 'rect': [-5, -3, 5, 2], 'at': [0, 3, 0], 'ends': ['hip', 'gable'], 'caps': 'ridge', 'node': 'roof', 'pitch_deg': 46, 'sag_m': .1, 'rests_on': ['shell'], 'ridge_m': .2, 'ridge_material': 'oak/post'},
    {'id': 'wing', 'shape': 'roof', 'material': 'slate', 'edge': 'oak/edge', 'gable': 'boards', 'rect': [-5, -.5, 0, 6], 'ridge': 'z', 'at': [0, 3.015, 0], 'node': 'roof', 'pitch_deg': 46, 'ends': ['buried', 'half_hip'], 'end_at': .6, 'rests_on': ['shell'], 'ridge_m': .2, 'ridge_material': 'oak/post'}])

TOWER = building('Gull Watch', 'tower', [
    {'id': 'shaft', 'shape': 'wall', 'material': 'stone', 'reveal': 'block', 'round_m': 3.0, 'sides': 12, 'height_m': 9, 'thick_m': .8, 'top_thick_m': .55, 'foot_m': -.4, 'openings': [
        {'id': 'door', 'at_deg': 90, 'size_m': [1.3, 2.5], 'sill_m': .2, 'head': 'round'}, {'id': 'slit', 'at_deg': 0, 'sill_m': 2.2, 'size_m': [.24, 1.3], 'splay_m': .22}, {'id': 'slit', 'at_deg': 200, 'sill_m': 5.2, 'size_m': [.24, 1.3], 'splay_m': .22}, {'id': 'win', 'at_deg': 90, 'sill_m': 5.4, 'size_m': [.8, 1.6], 'head': 'round'}]},
    {'id': 'ground', 'shape': 'slab', 'material': 'flags', 'inside': 'shaft', 'level_m': .2}, {'id': 'first', 'shape': 'slab', 'material': 'boards', 'inside': 'shaft', 'level_m': 4.2, 'node': 'upper'},
    {'id': 'ring', 'shape': 'frame', 'material': 'trim/ledge', 'of': 'shaft', 'opening': 'door', 'width_m': .2, 'out_m': .06}, {'id': 'string', 'shape': 'profile', 'material': 'trim/cap', 'top_material': 'block', 'under': 'block', 'over': 'shaft', 'section': [[-.22, 8.6], [.05, 8.8], [.05, 9.0], [-.22, 9.0]]},
    {'id': 'top', 'shape': 'battlement', 'material': 'stone', 'over': 'shaft', 'inset_m': .2, 'height_m': .5, 'thick_m': .32, 'crest': {'merlon_m': [.7, .6], 'gap_m': .6}},
    {'id': 'hat', 'shape': 'roof', 'type': 'cone', 'material': 'shingle', 'at': [0, 9, 0], 'radius_m': 2.1, 'sides': 10, 'eave_m': .35, 'pitch_deg': 62, 'skirt_m': .6, 'skirt_deg': 30, 'node': 'roof', 'rests_on': ['shaft'], 'curve_deg': 0}])

KIOSK = building('Salt Court Kiosk', 'house', [
    {'id': 'plinth', 'shape': 'slab', 'material': 'flags', 'rim': 'trim/course', 'size_m': [6, 6], 'thick_m': .56, 'at': [0, .5, 0], 'bottom': False, 'role': 'foot'},
    {'id': 'stairs', 'shape': 'stairs', 'material': 'trim/step', 'riser': 'trim/course', 'side': 'sand', 'rise_m': .5, 'width_m': 2.2, 'step_m': [.17, .34], 'at': [0, 0, 4.02]},
    {'id': 'legs', 'shape': 'post', 'material': 'sand', 'trim': 'sand', 'points': [[-1.95, .5, 1.95], [1.95, .5, 1.95], [1.95, .5, -1.95], [-1.95, .5, -1.95]], 'height_m': 2, 'size_m': .3, 'sides': 8, 'base': 'bell', 'capital': 'flower', 'capital_m': .3, 'rests_on': ['plinth']},
    {'id': 'arcade', 'shape': 'wall', 'material': 'sand', 'reveal': 'sand', 'path': rect(4.3, 4.3), 'height_m': 1.9, 'thick_m': .4, 'at': [0, 2.5, 0], 'bottom': True, 'rests_on': ['legs'], 'openings': [{'id': 'arch', 'side': 'all', 'size_m': [3.3, 1.45], 'head': 'multifoil', 'rise_m': 1.4, 'foils': 7, 'arc': 6, 'socket': 'arch'}]},
    {'id': 'eave', 'shape': 'roof', 'type': 'flat', 'material': 'sand', 'edge': 'trim/edge', 'over': 'arcade', 'eave_m': .55, 'thick_m': .12, 'node': 'roof'},
    {'id': 'dome', 'shape': 'roof', 'type': 'onion', 'material': 'lead', 'radius_m': 1.85, 'sides': 12, 'drum_m': .4, 'height_m': 2.5, 'eave_m': 0, 'at': [0, 4.52, 0], 'node': 'roof', 'rests_on': ['eave']},
    {'id': 'tip', 'shape': 'post', 'material': 'trim/edge', 'at': [0, 7.3, 0], 'height_m': .7, 'size_m': .1, 'top': .3, 'sides': 5, 'node': 'roof', 'rests_on': ['dome']}])

FRAMED = building('Weaver\'s Gable', 'house', [
    {'id': 'foot', 'shape': 'wall', 'material': 'stone', 'top_material': 'trim/course', 'path': rect(7.1, 5.1), 'height_m': .45, 'thick_m': .4, 'foot_m': -.3, 'openings': []},
    {'id': 'ground', 'shape': 'wall', 'material': 'lime', 'reveal': 'oak/board', 'top_material': 'oak/board', 'over': 'foot', 'inset_m': .08, 'height_m': 2.55, 'thick_m': .24, 'openings': [{'id': 'door', 'side': 2, 'at_m': 2.75, 'size_m': [1.3, 2.25]}, {'id': 'win', 'side': 2, 'at_m': .75, 'sill_m': .8, 'size_m': [1.3, 1.1]}, {'id': 'win', 'side': 0, 'count': 2, 'sill_m': .8, 'size_m': [.9, 1.1]}, {'id': 'win', 'side': 1, 'sill_m': .8, 'size_m': [.9, 1.1]}]},
    {'id': 'floor', 'shape': 'slab', 'material': 'boards', 'inside': 'ground', 'level_m': .02, 'rests_on': ['foot']},
    {'id': 'joists', 'shape': 'beam', 'material': 'oak/post', 'end_material': 'oak/ends', 'from': [-3.3, 3.075, -2.9], 'to': [-3.3, 3.075, 2.9], 'size_m': [.18, .25], 'count': 6, 'step_m': [1.32, 0, 0], 'node': 'upper', 'rests_on': ['ground']},
    {'id': 'deck', 'shape': 'slab', 'material': 'boards', 'size_m': [7.0, 5.9], 'rim': 'oak/rail', 'thick_m': .16, 'at': [0, 3.36, 0], 'node': 'upper', 'rests_on': ['joists']},
    {'id': 'upper', 'shape': 'wall', 'material': 'lime', 'reveal': 'oak/board', 'top_material': 'oak/board', 'path': rect(7.0, 5.9), 'at': [0, 3.36, 0], 'height_m': 2.5, 'thick_m': .22, 'node': 'upper', 'rests_on': ['deck'], 'bottom': False, 'openings': [{'id': 'win', 'side': [0, 2], 'count': 3, 'sill_m': .8, 'size_m': [.85, 1.1]}, {'id': 'win', 'side': 3, 'sill_m': .8, 'size_m': [.85, 1.1]}]},
    {'id': 'posts0', 'shape': 'post', 'material': 'oak/post', 'size_m': .22, 'height_m': 2.5, 'points': [[x, .45, z] for x in (-3.42, -.92, .95, 3.42) for z in (2.42,)] + [[-3.42, .45, -2.42], [3.42, .45, -2.42]], 'closed': 'none', 'rests_on': ['foot']},
    {'id': 'posts1', 'shape': 'post', 'material': 'oak/post', 'size_m': .22, 'height_m': 2.5, 'points': [[x, 3.36, z] for x in (-3.45, -1.17, 1.17, 3.45) for z in (2.9, -2.9)], 'closed': 'none', 'node': 'upper', 'rests_on': ['deck']},
    {'id': 'rails', 'shape': 'beam', 'material': 'oak/post', 'from': [-3.6, 5.76, 2.93], 'to': [3.6, 5.76, 2.93], 'size_m': [.18, .22], 'count': 2, 'step_m': [0, 0, -5.86], 'node': 'upper', 'rests_on': ['posts1']},
    {'id': 'braces', 'shape': 'bracket', 'type': 'curve', 'material': 'oak/board', 'edge': 'oak/rail', 'at': [-3.3, 3.0, 2.47], 'out_m': .42, 'down_m': .6, 'width_m': .16, 'bar_m': .12, 'count': 2, 'step_m': [6.6, 0, 0], 'rests_on': ['ground']},
    {'id': 'step', 'shape': 'beam', 'material': 'stone', 'from': [-1.0, .08, 2.8], 'to': [.8, .08, 2.8], 'size_m': [.6, .36]},
    {'id': 'frames', 'shape': 'frame', 'material': 'oak/rail', 'of': 'ground', 'width_m': .13}, {'id': 'panes', 'shape': 'leaf', 'material': 'lead', 'of': 'ground', 'opening': 'win', 'back_m': .1, 'edges': False},
    {'id': 'frames1', 'shape': 'frame', 'material': 'oak/rail', 'of': 'upper', 'width_m': .11, 'node': 'upper'}, {'id': 'panes1', 'shape': 'leaf', 'material': 'lead', 'of': 'upper', 'back_m': .1, 'edges': False, 'node': 'upper'},
    {'id': 'top', 'shape': 'roof', 'material': 'shingle', 'edge': 'oak/edge', 'soffit': 'boards', 'gable': 'lime', 'over': 'upper', 'node': 'roof', 'pitch_deg': 52, 'eave_m': .45, 'sag_m': .12, 'skirt_m': .5, 'skirt_deg': 36, 'gable_openings': [{'side': 0, 'size_m': [.7, .9], 'sill_m': .9}, {'side': 1, 'size_m': [.7, .9], 'sill_m': .9}], 'gable_pane': 'lead'},
    {'id': 'king', 'shape': 'beam', 'material': 'oak/rail', 'from': [-3.54, 5.95, -2.6], 'to': [-3.54, 9.2, 0], 'size_m': [.16, .16], 'node': 'roof', 'rests_on': ['upper']}, {'id': 'king2', 'shape': 'beam', 'material': 'oak/rail', 'from': [-3.54, 5.95, 2.6], 'to': [-3.54, 9.2, 0], 'size_m': [.16, .16], 'node': 'roof', 'rests_on': ['upper']},
    {'id': 'king3', 'shape': 'beam', 'material': 'oak/rail', 'from': [3.54, 5.95, -2.6], 'to': [3.54, 9.2, 0], 'size_m': [.16, .16], 'node': 'roof', 'rests_on': ['upper']}, {'id': 'king4', 'shape': 'beam', 'material': 'oak/rail', 'from': [3.54, 5.95, 2.6], 'to': [3.54, 9.2, 0], 'size_m': [.16, .16], 'node': 'roof', 'rests_on': ['upper']}])

BRIDGE = building('Otter Bridge', 'bridge', [
    {'id': 'body', 'shape': 'arch', 'material': 'stone', 'top_material': 'flags', 'reveal': 'block', 'coping': 'trim/cap', 'spans': 3, 'span_m': 3, 'middle': 1.35, 'clear_m': 1.7, 'rise_m': 1.25, 'height_m': 2.3, 'hump_m': .8, 'pier_m': 1.1, 'end_m': 1.6, 'thick_m': 3.4, 'parapet_m': [.75, .3], 'foot_m': -1, 'at': [-7.2, 0, 1.7], 'arc': 8},
    {'id': 'stones', 'shape': 'frame', 'material': 'trim/ledge', 'of': 'body', 'head_only': True, 'width_m': .22, 'lip_m': .02, 'out_m': .06, 'in_m': .1}])
ZOO = {'cottage': COTTAGE, 'ell': ELL, 'tower': TOWER, 'kiosk': KIOSK, 'framed': FRAMED, 'bridge': BRIDGE}

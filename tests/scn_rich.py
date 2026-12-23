"""Species with materials, nodes and finishing steps, for the tests: small, and one for each thing the core does. They are not examples of good building: the shapes that
make real walls and roofs come in files of their own."""
MATS = {'stones': {'motif': 'masonry', 'tile_m': 4.0}, 'boards': {'motif': 'plank', 'tile_m': 2.0, 'size': [128, 128]},
        'cloth': {'motif': 'plain_weave', 'size': [128, 128], 'tile_m': 2.0, 'roughness': 0.95, 'tint': {'fabric': {'color': '#8a4a3a', 'about': 'awning and cushions'}}},
        'trim': {'motif': 'plain_weave', 'size': [128, 128], 'tile_m': 2.0, 'bands': {'edge': [0, 0.25], 'wide': [0.25, 1]}}}
LIBRARY = {'mat_version': 1, 'name': 'Dunholt', 'about': 'shared by the hut and the wall pieces', 'materials': MATS, 'palette': {'stone': '#7a7466', 'wood': '#7a6248'},
           'sets': {'frost': {'materials': {'stones': {'palette': {'stone': '#8c949a', 'stone_light': '#c9d2d6'}}}}}}

HUT = {'scn_version': 1, 'name': 'Reed Warden Hut', 'kind': 'building', 'class': 'hut', 'materials': MATS, 'nodes': {
    'roof': {'hide': True, 'about': 'over the player'}, 'door': {'move': 'turn', 'pivot': [0.6, 0, 1.9], 'range': [-100, 0], 'motion': {'open_s': 0.8}}, 'bolt': {'move': 'slide', 'parent': 'door', 'axis': [1, 0, 0], 'range': [-0.2, 0], 'pivot': [0, 0, 0]}},
    'after': {'grime': {'height_m': 0.7}},
    'bases': {'hut': {'pieces': [
        {'id': 'left', 'shape': 'panel', 'material': 'stones', 'size_m': [3.6, 2.6, 0.3], 'at': [-2.1, 0, 2], 'rot_deg': [0, 90, 0]},
        {'id': 'right', 'shape': 'panel', 'material': 'stones', 'size_m': [3.6, 2.6, 0.3], 'at': [2.1, 0, -1.6], 'rot_deg': [0, -90, 0]},
        {'id': 'back', 'shape': 'panel', 'material': 'stones', 'size_m': [4.2, 2.6, 0.3], 'at': [2.1, 0, -1.7], 'rot_deg': [0, 180, 0]},
        {'id': 'front_l', 'shape': 'panel', 'material': 'stones', 'size_m': [1.5, 2.6, 0.3], 'at': [-2.1, 0, 2]}, {'id': 'front_r', 'shape': 'panel', 'material': 'stones', 'size_m': [1.5, 2.6, 0.3], 'at': [0.6, 0, 2]},
        {'id': 'lintel', 'shape': 'panel', 'material': 'boards', 'role': 'beam', 'size_m': [1.2, 0.4, 0.3], 'at': [-0.6, 2.2, 2], 'rests_on': ['front_l', 'front_r'], 'bottom': True},
        {'id': 'leaf', 'shape': 'panel', 'material': 'boards', 'role': 'panel', 'size_m': [1.2, 2.2, 0.08], 'at': [-0.6, 0, 1.94], 'node': 'door'},
        {'id': 'bar', 'shape': 'box', 'material': 'boards', 'size_m': [0.5, 0.12, 0.08], 'grain': 'x', 'at': [-0.3, 1.1, 1.97], 'node': 'bolt'},
        {'id': 'slope_l', 'shape': 'panel', 'material': 'boards', 'role': 'roof', 'size_m': [4.6, 2.9, 0.12], 'at': [-2.3, 2.45, 2.4], 'rot_deg': [-52, 0, 0], 'node': 'roof', 'rests_on': ['left', 'right'], 'bottom': True},
        {'id': 'slope_r', 'shape': 'panel', 'material': 'boards', 'role': 'roof', 'size_m': [4.6, 2.9, 0.12], 'at': [2.3, 2.45, -2.1], 'rot_deg': [-42, 180, 0], 'node': 'roof', 'rests_on': ['left', 'right'], 'bottom': True},
        {'id': 'floor', 'shape': 'box', 'material': 'boards', 'role': 'floor', 'size_m': [4.0, 0.08, 3.6], 'grain': 'x', 'at': [0, 0, 0.1]}],
        'sockets': {'ridge': {'node': 'roof', 'layout': 'points', 'points': [{'at': [1.2, 3.0, 0.15], 'growth': [0, 1, 0]}]}, 'awn': {'layout': 'points', 'points': [{'at': [0, 2.2, 1.98], 'growth': [0, 0, 1]}]}}}},
    'parts': {'pot': {'pieces': [{'id': 'stack', 'shape': 'tube', 'material': 'stones', 'radius_m': 0.28, 'sides': 6, 'tip': 0.85, 'length_m': 1.6, 'cap': 'flat'}]},
              'awning': {'pieces': [{'id': 'sheet', 'shape': 'strip', 'material': 'cloth', 'width_m': 1.8, 'length_m': 1.1, 'uv': 'plane'}]}},
    'groups': {'ridge': {'fill': 1, 'pool': [{'part': 'pot'}]}, 'awn': {'fill': 1, 'pool': [{'part': 'awning'}]}}}

CHEST = {'scn_version': 1, 'name': 'Marsh Coffer', 'kind': 'prop', 'class': 'chest', 'materials': {'boards': dict(MATS['boards'], tile_m=1.0), 'cloth': dict(MATS['cloth'], tile_m=0.8)}, 'nodes': {
    'lid': {'move': 'turn', 'pivot': [0, 0.45, -0.3], 'axis': [1, 0, 0], 'range': [-110, 0]}, 'burst': {'shown': False, 'about': 'after it broke'}},
    'bases': {'chest': {'pieces': [{'id': 'body', 'shape': 'box', 'material': 'boards', 'size_m': [1.0, 0.45, 0.6], 'grain': 'x'}, {'id': 'lid', 'shape': 'box', 'material': 'boards', 'size_m': [1.06, 0.16, 0.66], 'grain': 'x', 'at': [0, 0.45, 0], 'node': 'lid', 'rests_on': ['body']},
              {'id': 'pad', 'shape': 'disc', 'material': 'cloth', 'radius_m': 0.26, 'thick_m': 0.05, 'sides': 14, 'at': [0, 0.61, 0], 'node': 'lid'}, {'id': 'shard', 'shape': 'box', 'material': 'boards', 'size_m': [0.3, 0.05, 0.1], 'at': [0.9, 0, 0.2], 'node': 'burst'}]}}}

KIT = {'scn_version': 1, 'name': 'Low Keep Pieces', 'kind': 'kit', 'library': 'dunholt.mat.json', 'textures': {'sets': {'frost': {'about': 'hoar', 'palette': {'stone': '#8c949a'}}}}, 'bases': {
    'wall': {'class': 'wall', 'pieces': [{'id': 'w', 'shape': 'panel', 'material': 'stones', 'size_m': [4, 3, 0.4]}]}, 'half': {'class': 'wall', 'pieces': [{'id': 'w', 'shape': 'panel', 'material': 'stones', 'size_m': [2, 3, 0.4]}]},
    'floor': {'class': 'floor', 'pieces': [{'id': 'f', 'shape': 'box', 'role': 'floor', 'material': 'boards', 'size_m': [4, 0.1, 4], 'grain': 'x', 'at': [2, 0, -2]}]}}}

# the hut's door group twice on a base, mirrored copies of a part that has nodes of its own
SHUTTERS = {'scn_version': 1, 'name': 'Twin Shutter Wall', 'kind': 'kit', 'class': 'wall', 'materials': MATS, 'nodes': {'leaf': {'move': 'turn', 'pivot': [0, 0, 0.04], 'range': [-120, 0]}, 'latch': {'move': 'slide', 'parent': 'leaf', 'axis': [1, 0, 0], 'range': [0, 0.3]}},
            'bases': {'wall': {'pieces': [{'id': 'w', 'shape': 'panel', 'material': 'stones', 'size_m': [4, 3, 0.4]}], 'sockets': {'side': {'layout': 'points', 'points': [{'at': [1, 1, 0.02], 'growth': [0, 1, 0], 'up': [0, 0, 1]}, {'at': [3, 1, 0.02], 'growth': [0, 1, 0], 'up': [0, 0, 1]}]}}}},
            'parts': {'shutter': {'pieces': [{'id': 'b', 'shape': 'panel', 'role': 'panel', 'material': 'boards', 'size_m': [0.8, 1.2, 0.05], 'at': [0, 0, 0.04], 'node': 'leaf'}, {'id': 'l', 'shape': 'box', 'material': 'trim/edge', 'size_m': [0.2, 0.06, 0.05], 'grain': 'x', 'at': [0.6, 0.6, 0.06], 'node': 'latch'}]}},
            'groups': {'side': {'fill': 1, 'mirror': 1, 'pool': [{'part': 'shutter'}]}}}
RICH = {'hut': HUT, 'chest': CHEST, 'kit': KIT, 'shutters': SHUTTERS}

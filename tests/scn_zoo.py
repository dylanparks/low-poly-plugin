"""Small species that use every shape, layout and rule once: fixtures for test_scenery.py, not models to copy."""
FULL = [0, 0, 1, 1]


def sp(name, kind, regions, bases, parts=None, groups=None, **k):
    return dict({'name': name, 'kind': kind, 'textures': dict({'regions': {n: dict({'rect': r, 'motif': m}, **(a[0] if a else {})) for n, (r, m, *a) in regions.items()}}, **k.pop('textures', {})), 'bases': bases, 'parts': parts or {}, 'groups': groups or {}}, **k)


ZOO = {
    'bush': sp('Test Bush', 'bush', {'bark': ([0, 0, .25, 1], 'bark'), 'leaves': ([.25, 0, 1, .75], 'cluster')},
               {'stems': {'pieces': [{'id': 'stem', 'shape': 'tube', 'region': 'bark', 'length_m': .9, 'radius_m': .05, 'sides': 3, 'bend_deg': 15},
                                     {'id': 'side', 'shape': 'tube', 'region': 'bark', 'on': 'stem', 't': .2, 'azimuth_deg': 120, 'angle_deg': 45, 'length_m': .7, 'radius_m': .035, 'sides': 3}],
                          'sockets': {'top': {'layout': 'tips', 'on': ['stem', 'side'], 'level': .8}, 'low': {'layout': 'spiral', 'on': 'stem', 'count': 5, 'from': .25, 'to': .85, 'level': .6}}}},
               {'fan': {'shape': 'fan', 'region': 'leaves', 'radius_m': .75, 'sides': 4, 'slope_deg': 18}},
               {'top': {'pool': [{'part': 'fan'}], 'roll_deg': [0, 360], 'pitch_deg': [-10, 10]}, 'low': {'fill': [.6, .9], 'pool': [{'part': 'fan'}], 'size': [.6, .95], 'roll_deg': [0, 360], 'pitch_deg': [-20, 20], 'mirror': .5}}),
    'grass': sp('Test Tussock', 'grass', {'blade': (FULL, 'blades')},
                {'clump': {'sockets': {'foot': {'layout': 'scatter', 'count': 7, 'radius_m': .22, 'lean_deg': 28, 'sink': .02}}}},
                {'card': {'shape': 'strip', 'region': 'blade', 'length_m': .7, 'width_m': .55, 'segments': 2, 'bend_deg': -20, 'up': .4}, 'pair': {'shape': 'cross', 'region': 'blade', 'length_m': .6, 'width_m': .5, 'up': .4}},
                {'foot': {'fill': [.7, 1], 'pool': [{'part': 'card', 'weight': 3}, {'part': 'pair', 'max': 1}], 'size': [.7, 1.2], 'shift_m': [-.05, .05], 'roll_deg': [-40, 40]}}, style='rich', sway={'period_s': 3}),
    'fern': sp('Test Fern', 'plant', {'frond': (FULL, 'frond')}, {'crown': {'sockets': {'fronds': {'layout': 'ring', 'count': 9, 'radius_m': .03, 'height_m': -.01, 'lean_deg': [25, 65]}}}},
               {'frond': {'shape': 'strip', 'region': 'frond', 'length_m': .75, 'width_m': .3, 'segments': 2, 'bend_deg': 45, 'fold_deg': 18, 'up': .6}}, {'fronds': {'fill': [.7, 1], 'min': 5, 'pool': [{'part': 'frond'}], 'size': [.75, 1.15], 'swing_deg': [-8, 8], 'roll_deg': [-12, 12]}}),
    'herb': sp('Test Herb', 'plant', {'stem': ([0, 0, .25, 1], 'stem'), 'leaf': ([.25, 0, .6, 1], 'leaf'), 'tuft': ([.6, 0, 1, 1], 'spray')},
               {'one': {'pieces': [{'id': 'stem', 'shape': 'tube', 'region': 'stem', 'length_m': .8, 'radius_m': .015, 'sides': 3, 'rings': 1, 'bend_deg': 12}, {'shape': 'tuft', 'region': 'leaf', 'count': 5, 'length_m': [.2, .3], 'width_m': .1, 'lean_deg': [50, 80], 'tip': 'square'}],
                        'sockets': {'twig': {'layout': 'spiral', 'on': 'stem', 'count': 5, 'from': .4, 'to': .95, 'per_node': 2, 'divergence_deg': 90, 'angle_deg': 50}}}},
               {'twig': {'pieces': [{'id': 't', 'shape': 'tube', 'region': 'stem', 'length_m': .2, 'radius_m': .006, 'sides': 3}], 'sockets': {'leaves': {'layout': 'spiral', 'on': 't', 'count': 3, 'from': .4, 'to': 1, 'divergence_deg': 180, 'sink': 1}}},
                'leaf': {'shape': 'strip', 'region': 'tuft', 'length_m': .16, 'width_m': .1, 'fold': 'corner', 'fold_deg': 20}},
               {'twig': {'fill': [.6, 1], 'pool': [{'part': 'twig'}], 'mirror': .5, 'by_height': [[0, 1], [1, .6]]}, 'leaves': {'pool': [{'part': 'leaf'}], 'fill': [.6, 1], 'mirror': .5}}, style='rich'),
    'mushroom': sp('Test Cap', 'mushroom', {'cap': ([0, 0, .5, .5], 'cap'), 'gills': ([.5, 0, 1, .5], 'gills'), 'stem': ([0, .5, 1, 1], 'stem')},
                   {'pair': {'pieces': [{'id': 'big', 'shape': 'tube', 'region': 'stem', 'length_m': .45, 'radius_m': .05, 'tip': .7, 'sides': 5, 'bend_deg': 12, 'flare': 1.4, 'flare_m': .15}], 'sockets': {'cap': {'layout': 'tips', 'on': 'big'}, 'young': {'layout': 'scatter', 'count': 4, 'radius_m': .28, 'lean_deg': 15}}}},
                   {'cap': {'shape': 'cap', 'region': 'cap', 'gills': 'gills', 'radius_m': .24, 'height_m': .14, 'sides': 7}, 'young': {'pieces': [{'shape': 'tube', 'region': 'stem', 'length_m': .205, 'radius_m': .025, 'tip': .8, 'sides': 3}, {'shape': 'cap', 'region': 'cap', 'at': [0, .15, 0], 'radius_m': .08, 'height_m': .07, 'sides': 5}]}},
                   {'cap': {'pool': [{'part': 'cap'}], 'pitch_deg': [-10, 10], 'swing_deg': [-10, 10]}, 'young': {'fill': [.2, .8], 'pool': [{'part': 'young'}], 'size': [.6, 1.3]}}),
    'rock': sp('Test Boulder', 'rock', {'stone': (FULL, 'stone')}, {'a': {'pieces': [{'shape': 'hull', 'region': 'stone', 'size_m': [1.4, .8, 1.1], 'points': 18}, {'shape': 'hull', 'region': 'stone', 'size_m': [.5, .3, .45], 'points': 10, 'at': [.8, 0, .4], 'seed': 3}]}, 'b': {'pieces': [{'shape': 'hull', 'region': 'stone', 'size_m': [1, 1.2, .9], 'points': 20, 'chips': 4}]}}),
    'crystal': sp('Test Shards', 'crystal', {'facet': ([0, 0, .5, 1], 'crystal'), 'stone': ([.5, 0, 1, 1], 'stone')},
                  {'a': {'pieces': [{'id': 'bed', 'shape': 'hull', 'region': 'stone', 'size_m': [.7, .22, .6], 'points': 10}, {'shape': 'shard', 'region': 'facet', 'length_m': 1.5, 'radius_m': .16, 'rot_deg': [6, 0, -5]}], 'sockets': {'shard': {'layout': 'surface', 'on': 'bed', 'count': 6, 'elev_deg': [35, 60], 'sink': .06}}}},
                  {'shard': {'shape': 'shard', 'region': 'facet', 'length_m': .7, 'radius_m': .08, 'sides': 4}}, {'shard': {'fill': [.6, 1], 'pool': [{'part': 'shard'}], 'size': [.6, 1.3], 'pitch_deg': [0, 15]}}, textures={'surface': 'opaque'}),
    'log': sp('Test Log', 'log', {'bark': ([0, 0, .5, 1], 'bark'), 'rings': ([.5, 0, 1, .5], 'rings'), 'fungus': ([.5, .5, 1, 1], 'cap')},
              {'lying': {'pieces': [{'id': 'log', 'shape': 'tube', 'region': 'bark', 'length_m': 2.6, 'radius_m': .28, 'tip': .8, 'sides': 7, 'rings': 1, 'at': [0, .24, -1.3], 'rot_deg': [90, 0, 0], 'cap': 'broken', 'cap_foot': True, 'cap_region': 'rings', 'tile_m': 1.5}],
                         'sockets': {'shelf': {'layout': 'spiral', 'on': 'log', 'count': 5, 'from': .15, 'to': .8, 'divergence_deg': 40, 'start_deg': -20, 'angle_deg': 90}}},
               'stump': {'pieces': [{'id': 'log', 'shape': 'tube', 'region': 'bark', 'length_m': .6, 'radius_m': .34, 'tip': .85, 'sides': 7, 'flare': 1.3, 'cap': 'flat', 'cap_region': 'rings', 'tile_m': 1.5}, {'shape': 'roots', 'region': 'bark', 'on': 'log', 'count': 4}],
                         'sockets': {'shelf': {'layout': 'spiral', 'on': 'log', 'count': 4, 'from': .4, 'to': .85, 'angle_deg': 90}}}},
              {'shelf': {'shape': 'shelf', 'region': 'fungus', 'radius_m': .16, 'thick_m': .05}}, {'shelf': {'fill': [.2, .8], 'pool': [{'part': 'shelf'}], 'size': [.6, 1.3]}}),
    'prop': sp('Test Crate and Jar', 'prop', {'plank': ([0, 0, .5, 1], 'plank'), 'clay': ([.5, 0, 1, .5], 'stem'), 'rings': ([.5, .5, 1, 1], 'rings')},
               {'a': {'pieces': [{'shape': 'box', 'region': 'plank', 'size_m': [.7, .6, .5], 'warp': .03}, {'shape': 'lathe', 'region': 'clay', 'at': [.75, 0, .1], 'profile': [[.12, 0], [.2, .2], [.18, .35], [.09, .42]], 'cap_region': 'rings'}]}}),
    'tiered': sp('Test Tiers', 'tree', {'bark': ([0, 0, .25, 1], 'bark'), 'spray': ([.25, 0, .75, .5], 'sprig'), 'roots': ([.25, .5, .5, .75], 'roots', {'palette': {'bark': '#6d6556'}, 'seed': 3}), 'moss': ([.5, .5, .75, .75], 'moss'), 'rot': ([.8, 0, 1, 1], 'hollow')},
                 {'one': {'pieces': [{'id': 'trunk', 'shape': 'tube', 'region': 'bark', 'length_m': 4, 'radius_m': .22, 'tip': .5, 'sides': 6, 'rings': 1, 'cap': 'hollow', 'cap_region': 'rot', 'bend_deg': 10},
                                     {'id': 'collar', 'shape': 'skirt', 'region': 'roots', 'on': 'trunk'}, {'id': 'stone', 'shape': 'hull', 'region': 'bark', 'size_m': [.8, .5, .7], 'points': 12, 'at': [.25, 0, .2]}, {'shape': 'patch', 'region': 'moss', 'over': 'stone', 'size_m': .6}],
                          'sockets': {'low': {'layout': 'spiral', 'on': 'trunk', 'count': 6, 'from': .3, 'to': .7, 'angle_deg': 75}, 'high': {'layout': 'spiral', 'on': 'trunk', 'count': 5, 'from': .6, 'to': .95, 'angle_deg': 40, 'level': .3}}}},
                 {'spray': {'shape': 'strip', 'region': 'spray', 'length_m': 1.4, 'width_m': 1.3, 'fold': 'kite', 'fold_deg': 12, 'up': .85}},
                 {'low': {'flat': .8, 'pool': [{'part': 'spray'}], 'pitch_deg': [-15, 15], 'roll_deg': [-20, 20], 'mirror': .5}, 'high': {'level': .6, 'flat': .5, 'fill': [.6, 1], 'pool': [{'part': 'spray'}], 'swing_deg': [-20, 20]}}, style='rich'),
}

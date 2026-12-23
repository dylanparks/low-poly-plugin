"""The field "kit" of a species: what each base is for, on which grid, and trial layouts. kit.py builds with it, kit_checks.py proves it. Standard library only."""
from lowpoly.scn_registry import field, shape

ROLES = {                                                    # what a base may be for: (what it is, does it stand on an edge)
    'wall': ('a blank wall over one edge of a cell; several share the work by weight', True), 'detail': ('a wall with something on it: a pier, a niche. Every third or so', True), 'window': ('a wall with a window', True), 'door': ('a wall with a door', True), 'arch': ('a wall with an open arch', True),
    'node': ('fills the corner where edges meet: one square column does for corners, tees, crosses, ends and joints', False), 'pier': ('the same, proud of the walls: for where walls of different heights meet', False), 'pier_low': ('its lower part, as high as "low"', False),
    'low': ('a low wall under a raised floor, or the foot of a house', True), 'low_node': ('its corner', False), 'floor': ('a floor of one cell on the ground', False), 'upper': ('a floor of one cell over a room', False), 'upper_half': ('half of it, beside a stair that climbs the way "side" says; one for each of 0, 90, 180, 270', False),
    'stair': ('a storey, in the half x 0 to half of one cell, up from z = cell to z = 0', False), 'steps': ('up to a raised room, before a door: from +Z to the wall\'s face', True), 'doorstep': ('from outside up to a door', True), 'rail': ('an edge one could fall from', True), 'rail_half': ('half an edge', True),
    'pillar': ('stands free in the middle of a cell', False), 'roof': ('a cell\'s length of roof, open at both ends', False), 'roof_end': ('the same with its gable at x = 0', False), 'roof_into': ('runs on from x = 0 into the slope of another roof', False)}
WALLS = ('wall', 'detail', 'window', 'door', 'arch')


@field('kit', 'pieces that join on a grid: what each base is for, and trial layouts drawn as text (kit.py)', {
    'cell_m': ('num', 4, 'the side of a cell; half of it is the finest step'), 'storey_m': ('num', 3, 'floor to floor'), 'wall_m': ('num', 0.5, 'thickness of a wall where it meets a corner piece'), 'node_m': ('num', 0.5, 'side of the corner pieces: a wall runs from node_m / 2 to cell_m - node_m / 2'),
    'lift_m': ('num', 0.02, 'floors lie this much over their level, so that no floor is in one plane with a wall\'s top'), 'front': (('in', 'out'), 'in', 'where the walls\' +Z looks: into the room (a dungeon), or out of the house'),
    'pieces': ('dict', None, '{base: {"as": role, "weight": 1, "height_m": of a low piece, "span": cells under a roof, "side": way of the stair beside half a floor}}'), 'layouts': ('dict', {}, '{name: layout}: see kit.py')})
def _kit(sp, v):
    err = []; B = sp.get('bases') or {}
    if sp.get('kind') != 'kit': err.append('kit: for a species of kind "kit"')
    for n, p in (v.get('pieces') or {}).items():
        if n not in B: err.append('kit.pieces.%s: no base of that name' % n)
        if not isinstance(p, dict) or p.get('as') not in ROLES or set(p) - {'as', 'weight', 'height_m', 'span', 'side'}: err.append('kit.pieces.%s: {"as": one of %s, "weight", "height_m", "span", "side"}' % (n, ', '.join(ROLES)))
    if not v.get('pieces'): err.append('kit.pieces: say what each base is for')
    if err: return err
    from lowpoly import kit
    for n, l in (v.get('layouts') or {}).items(): err += ['kit.layouts.%s: %s' % (n, x) for x in kit.faults(dict(v), l)]
    return err


@shape('snap', 'no geometry: marks where a neighbour joins on, exported as empty nodes snap.<kind>.NN whose +Z looks at the neighbour', {'kind': ('str', 'wall', ''), 'points': ('list', None, '[[x, y, z, degrees], ...]: the way out, 0 = +Z, 90 = +X (required)')},
       faults=lambda k: [] if isinstance(k['points'], list) and all(isinstance(p, list) and len(p) == 4 for p in k['points']) else ['points: [[x, y, z, degrees], ...]'])
def _snap(k, R, job):
    from lowpoly import scenery
    for x, y, z, d in k['points']: job.mark('snap.' + k['kind'], (x, y, z), scenery.axis_q((0.0, 1.0, 0.0), d))
    return scenery.Mesh()

"""Fields of a species that is a building. Standard library only.

  built      the request it was made from
  hearths    where a fire belongs in it, and the flue over it, in the building's own space (metres, +Y up, front to +Z), for whoever puts the furniture in (lp compose):
             {"hearth1": {"role": "hearth", "at": [x, y, z], "turn": 90, "wall": "W", "width_m": 1.9, "drawn": false, "flue": {"piece": "stack", "at": [x, z], "size_m": [1.1, 1.1], "top_m": 7.2}}, ...}
     role       "hearth": a fireplace against a wall; "floor_hearth": an open fire on the floor
     at         on the floor. hearth: the middle of its BACK, on the room's face of the wall (or of the chimney breast that stands in the room). floor_hearth: its middle
     turn       which way it looks, as in a layout: 0 to +Z, 90 to +X, 180 to -Z, 270 to -X. A hearth on the west wall looks east: 90        wall   "N" "E" "S" "W" (-Z, +X, +Z, -X), or null
     width_m    this much of the wall is free for it: no window or door, on any storey, and no corner. Keep the furniture's width within it; the stack stands behind its middle
     drawn      true: the building has its fireplace already (an opening in the breast): put none there, only keep the floor before it free
     flue       the chimney: its piece, middle and size on the plan, top over the ground; null: a flue inside the wall, or smoke that leaves by the roof
  stairs     every way from one floor to another, inside or out (str_ways.py puts them in), same space:
             {"stair1": {"kind": "half", "outside": false, "from": 0, "to": 1, "foot": [x, y, z], "foot_turn": 0, "head": [x, y, z], "head_turn": 180, "width_m": 1.0, "climbable": true, "piece": "stairs", "well": [[x, z], ...], "node": null}, ...}
     kind       "straight", "quarter" and "half" (turns, with landings), "spiral", "ladder" (through a hatch, or up an outer wall)
     from, to   storeys, by the names in "storeys": 0 is the ground floor, null the ground outside
     foot, head on the lower and the upper floor, the middle of the first and the last edge. Keep 0.9 m clear BEFORE the foot and BEYOND the head, as wide as the stair
     foot_turn, head_turn   which way one walks there, going up: 0 to +Z, 90 to +X, 180 to -Z, 270 to -X. The clear ground before the foot lies the other way, that beyond the head the same way
     climbable  true: a figure 0.7 m wide walks up it. false: for the eye, or for a climbing action of the game (every ladder), or broken: lp ruin sets it false where the flight or a floor it joins has fallen
     piece      the flight; well: the opening it needs in the upper floor (null: none); node: what hides with it
  storeys    {"0": {"floor_m": 0.2, "node": null}, "1": {"floor_m": 3.05, "node": "upper"}, "2": {"floor_m": 5.9, "node": "storey_2"}, ...}: the floors one could stand on, and the node that takes away that floor
             and all above it. "upper" holds storey 1, "storey_2" is on "upper", "storey_3" on "storey_2": hide one and the higher ones go too. "sides" {"N": "upper_n", ...}: round an open space one can hide a side alone
  open       spaces that go up through several storeys, or to the roof: {"hall": {"kind": "nave" "hall" "court" "barn" "dome" "shaft", "rect": [x0, z0, x1, z1], "from_m": 0.2, "to_m": 9.8, "sky": false}}. Nothing floors them, so they need no stair;
             what lies round them (galleries, lofts, towers) does
  no_way_up  {"deck": "a roof nobody walks on"}: floors, by piece, that have no way up on purpose, and why. scn.way_up (str_checks.py) lets no other floor go without
  lp scn export writes them into the .scn.json as they are."""
from lowpoly.scn_registry import field

HEARTH = {'role', 'at', 'turn', 'wall', 'width_m', 'drawn', 'flue'}


@field('built', 'the request a building was made from (str_build.py): change a word and make it again with lp build', None)
def _built(species, value): return [] if isinstance(value, dict) and ('style' in value or 'mix' in value) else ['built: the request it was made from, {"build", "style" or "mix", ...}']


@field('hearths', 'where a fire belongs in a building and the flue over it (arch_fields.py): {name: {"role", "at", "turn", "wall", "width_m", "drawn", "flue"}}', None)
def _hearths(species, value):
    num = lambda v, n: isinstance(v, list) and len(v) == n and all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in v)
    if not isinstance(value, dict): return ['hearths: {name: {...}}']
    return ['hearths.%s: %s' % (i, w) for i, h in value.items() for w in ([] if isinstance(h, dict) and set(h) == HEARTH and h['role'] in ('hearth', 'floor_hearth') and num(h['at'], 3) and h['turn'] in (0, 90, 180, 270) and h['wall'] in ('N', 'E', 'S', 'W', None) and h['width_m'] > 0 else ['needs %s; role hearth or floor_hearth, turn 0, 90, 180 or 270' % ', '.join(sorted(HEARTH))])]


WAY = {'kind', 'outside', 'from', 'to', 'foot', 'foot_turn', 'head', 'head_turn', 'width_m', 'climbable', 'piece', 'well', 'node'}
KINDS = ('straight', 'quarter', 'half', 'spiral', 'ladder')


def _xyz(v, n=3): return isinstance(v, (list, tuple)) and len(v) == n and all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in v)


@field('stairs', 'every way from one floor to another (arch_fields.py): {name: {"kind", "outside", "from", "to", "foot", "foot_turn", "head", "head_turn", "width_m", "climbable", "piece", "well", "node"}}', None)
def _stairs(species, value):
    if not isinstance(value, dict): return ['stairs: {name: {...}}']
    ok = lambda w: isinstance(w, dict) and set(w) == WAY and w['kind'] in KINDS and _xyz(w['foot']) and _xyz(w['head']) and w['head'][1] > w['foot'][1] and _xyz([w['foot_turn'], w['head_turn'], w['width_m']]) and isinstance(w['climbable'], bool) and isinstance(w['outside'], bool)
    return ['stairs.%s: needs %s; kind one of %s; the head over the foot' % (i, ', '.join(sorted(WAY)), ', '.join(KINDS)) for i, w in value.items() if not ok(w)]


@field('storeys', 'the floors of a building and the node that hides each and all above it (arch_fields.py): {"0": {"floor_m", "node", "sides"}, "1": ...}', None)
def _storeys(species, value):
    N = species.get('nodes') or {}
    if not isinstance(value, dict): return ['storeys: {"0": {"floor_m", "node"}, ...}']
    return ['storeys.%s: a whole number as its name, floor_m, and nodes that are there' % i for i, s in value.items() if not (str(i).isdigit() and isinstance(s, dict) and not set(s) - {'floor_m', 'node', 'sides'} and _xyz([s.get('floor_m')], 1) and all(n is None or n in N for n in [s.get('node')] + list((s.get('sides') or {}).values())))]


@field('open', 'spaces that go up through several storeys or to the roof (arch_fields.py): {name: {"kind", "rect", "from_m", "to_m", "sky"}}', None)
def _open(species, value):
    if not isinstance(value, dict): return ['open: {name: {...}}']
    return ['open.%s: needs kind, rect [x0, z0, x1, z1], from_m, to_m, sky' % i for i, s in value.items() if not (isinstance(s, dict) and set(s) == {'kind', 'rect', 'from_m', 'to_m', 'sky'} and _xyz(s['rect'], 4) and _xyz([s['from_m'], s['to_m']], 2))]


@field('no_way_up', 'floors without a way up on purpose, by piece, and why (arch_fields.py)', None)
def _no_way(species, value): return [] if isinstance(value, dict) and all(isinstance(v, str) and len(v) > 8 for v in value.values()) else ['no_way_up: {"piece": "the reason"}']

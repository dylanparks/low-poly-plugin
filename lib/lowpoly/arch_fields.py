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
  lp scn export writes it into the .scn.json as it is."""
from lowpoly.scn_registry import field

HEARTH = {'role', 'at', 'turn', 'wall', 'width_m', 'drawn', 'flue'}


@field('built', 'the request a building was made from (str_build.py): change a word and make it again with lp build', None)
def _built(species, value): return [] if isinstance(value, dict) and ('style' in value or 'mix' in value) else ['built: the request it was made from, {"build", "style" or "mix", ...}']


@field('hearths', 'where a fire belongs in a building and the flue over it (arch_fields.py): {name: {"role", "at", "turn", "wall", "width_m", "drawn", "flue"}}', None)
def _hearths(species, value):
    num = lambda v, n: isinstance(v, list) and len(v) == n and all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in v)
    if not isinstance(value, dict): return ['hearths: {name: {...}}']
    return ['hearths.%s: %s' % (i, w) for i, h in value.items() for w in ([] if isinstance(h, dict) and set(h) == HEARTH and h['role'] in ('hearth', 'floor_hearth') and num(h['at'], 3) and h['turn'] in (0, 90, 180, 270) and h['wall'] in ('N', 'E', 'S', 'W', None) and h['width_m'] > 0 else ['needs %s; role hearth or floor_hearth, turn 0, 90, 180 or 270' % ', '.join(sorted(HEARTH))])]

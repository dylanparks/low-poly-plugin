# Kits on a grid, and buildings by hand

## A kit

For dungeons, cellars, and many houses that differ in plan but not in make. A named style makes better single houses.

```
lp scn kit make stone-interior cellar.kit.json --seed 2
lp scn kit prove cellar.kit.json
lp scn kit layout cellar.kit.json examples/tallow-cellars.layout.json cellars
```

Two kits exist: `stone-interior` (22 pieces, no roof) and `timber-house` (26, with roofs). A plan is text:

```json
{"levels": [["+-+-+-+",
             "|A A|B|",
             "+ + +O+",
             "|A a|C|",
             "+-+D+-+"]],
 "rooms": {"B": {"floor_m": 1}, "C": {"floor_m": 1}}, "seed": 4, "roofs": "none"}
```

- A cell is 4 m, a storey 3 m. A letter is a room; a small letter puts a pillar in that cell. Between cells: `-` `|` wall, `D` door, `O` arch, `W` window, `N` a wall with a detail, `=` a rail, a space for nothing.
- `^ v < >` a stair climbing that way; `#` no floor, open to the room below. A second storey is a second list of lines. The whole alphabet: docstring of `lib/lowpoly/kit.py`.
- The result is a `scene.json` like any other: `lp scn scene`, `lp ruin`, `lp scn bundle`.

What makes kit rooms good: something changes every 4 to 8 m (door, niche, pillar, corner); straight runs short; rooms of 3 x 4 cells, corridors 2 cells wide for a fight; levels a metre apart, joined by a few steps; walls nearest the camera low
or arches. A cell is a grid, not a room size: a room of one cell is a cupboard.

**A kit of your own**: change a copy of a made file. Rules that keep the joins exact: the pivot on a grid crossing at floor level; quarter turns only, scale 1; the ends of a wall are frozen, only its middle may wave; a floor's edge has a point
every half cell; one square column fills each crossing, so corners and tees need no pieces of their own. `prove` compares every join and walks every room; it must say 0.000 mm and 100 %.

## By hand

When no style makes it. It is a species (`lp scn schema` has every key; `lowpoly-scenery` the format) with `"kind": "building"` and a `class` (hut, house, tower, hall ...). `examples/harrow-end.species.json` is a finished cottage in 17 pieces that
passes with no warning. Copy its order:

1. `wall` "shell": a path on the ground, the outer face on it, thickness, openings named by side. **Later pieces name it instead of repeating numbers**: `"over": "shell"`, `"inside": "shell"`, `"of": "shell"`. Move the wall, and all follows.
2. `foundation`, then `slab` for the floor.
3. `frame` round openings; `leaf` for panes and the door (on node `door`); `shutters`.
4. `roof` over the shell, on node `roof` with `"hide": true`; `clear` where the eave hides an opening; `porch` where the door must read.
5. A chimney is a `wall` round a small square, in **two** pieces: `stack` to the wall's top, `stack_up` over it on node `roof`, or it stands alone when the roof hides.
6. `"after": {"gloom": {}}`.

Other shapes: `battlement`, `arch`, `vault`, `stairs`, `beam`, `post`, `bracket`, `buttress`, `profile`, `panel`. What each takes: `lp scn schema`; how they fit: docstring of `lib/lowpoly/str_shapes.py`.

- Block out with shell, roof and door, render, and settle the proportions before any trim.
- A door that turns has its pivot on the hinge side of its opening (`scn.hinge`).
- Two materials in one plane flicker: 1 cm apart (`scn.zfight`).
- `box` and `tube` are for things without an inside. A building one enters is a `wall`.
- Before you write a second one by hand, ask whether it is a style with other `looks` and `set`.

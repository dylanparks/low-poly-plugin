# Ground pictures, borders, biomes

## Choosing

Motifs for ground: `turf`, `turf_dry`, `rough_grass`, `forest_floor`, `soil`, `gravel`, `sand`, `snow`, `mud_wet`, `cobble`; for cliffs `rock_face`. `lp scn materials <out>` draws every
picture alone and tiled; look at `materials.png` before choosing. The ranges each is held to are in `lib/lowpoly/profiles/mat/` (`ground.json`, `rock.json`, `smooth.json`, `snow.json`, `paving.json`).

| Place | layers, undermost first |
|---|---|
| meadow, glen | turf, gravel (bed), soil (path), rock_face |
| old forest | forest_floor, turf, soil, rock_face |
| moor, swamp | rough_grass, mud_wet, rock_face |
| dry land, coast | turf_dry, sand, rock_face |
| desert | sand, gravel, rock_face with a sand palette |
| winter | snow, mud_wet (path), gravel, rock_face |
| village | turf, soil, cobble, rock_face |

- **Two grounds that touch differ in brightness**, not only in hue: the path a little darker or lighter than the grass, seen in grey. Much more than that and it is a stripe.
- `rough_grass` and `cobble` show their repeat first from above: keep them to small areas or well covered.
- **Dull.** Grass is olive, never a pure green; no plain ground is stronger than the creatures on it. Recolour through `palette` in the material (its colour names: `lp scn schema`), not with a tint.
- Sizes are fixed for a reason: 256 pixels on 4 m. Leave `tile_m` alone; it must divide 4 or the turned tiles do not meet (`ter.tile`).
- A picture of your own: `"file"` beside the descriptor, repeating both ways, no light from one side (it is turned by quarters), no single mark.

## Biomes on one mesh

`"sets": {"snow": {"materials": {"turf": {"motif": "snow"}, "soil": {"motif": "mud_wet"}}}}`, then `lp ter render --set snow` and `lp ter export --set snow`. The mesh, paths and places stay.
The trees do not change with it: give the scenery its own set. Two biomes in one world: let them meet at a cliff, a stream or a gate, or let one layer be common to both.

## Borders

All in `blend`. The defaults make the hard, torn border of the era.

| Seen | Do |
|---|---|
| a border like a cut with scissors | `wander_m` up to 1.4 |
| crumbs and islands far from the line | `wander_m` down; all three together must stay under `ramp_m` |
| a soft airbrushed edge | `width_m` back to 0.15 or less |
| pebbles do not lie on the grass | `height_m` up to 0.5: the pictures' own height decides |
| the path gets thin or vanishes | its line is narrower than two ramps: `width_m` of the path 2.5 or more |

## Repeat

Turning the tiles hides much, the wide drift of brightness hides blots, **nothing hides one nameable mark**. In this order: take the mark out of the picture; more layers in play (bare earth under trees and round
doors); scenery on the big empty fields; only then `drift.amount` (to 0.1). Judge on the sheet's first picture, from far.

Cliffs: rows show on long straight walls. Break the line in plan, cut the wall in two steps, let a few bushes and stones stand in front.

## Smears

Pictures are laid along the surface, so steep faces are not stretched. `ter.stretch_ground` means a bank or mound too steep for grass; `ter.stretch_rock` a very high or leaning wall. Both are the shape's fault, not the picture's.

## Other engines

The blend is one short formula in the docstring of `lib/lowpoly/terrain.py`, written out for a port, with the constants in the exported `.ground.json`. `--plain yes` also writes a mesh with one picture a triangle for viewers
without that shader; `--height yes` a height file and a weight picture for an engine's own terrain, which loses the exact cliffs: use it for the open ground and set kit pieces for the steps.

# Levels, cliffs, ramps, paths, water

`lp ter schema` has each key with its default. Here is how they behave together. Limits quoted without a source are what `lp ter validate` enforces; the limits of the check are printed by `lp ter check`.

## Levels and cliffs

- A level lifts the **corners of the 4 m grid** that lie inside its `area` or on its line. So draw areas on multiples of 4; a point at 13.2 does nothing useful.
- Later levels lie over earlier ones. A step is 1.5 to 24 m; lower than that is a mound. Common steps: 2, 4, 8, 12 m. In a patch a 2 m step is a small cliff too; the gentle 2 m slope is a piece of the kit only.
- **The cliff's shape in plan:** between two corners a line may go straight, or by 4 m sideways in 4 or 8 m along. That gives lines at 27 and 45 degrees. Use them: a line of right angles looks like a staircase.
- **Two steps need 4 m of level ground between them.** "Three heights meet" means there is less.
- Two areas that touch at one corner only are refused: join them or part them by 4 m.
- A cliff of one height for its whole length looks built. Let it run out: a second level that is 4 m higher for part of the way, or a corner with a ramp.
- The rock's layer is the last of `layers` unless `cliff.layer` says otherwise. `cliff.relief_m` moves the inner columns; the sides never move, which is why pieces meet.

## Ramps

- `at` is a point on the cliff's line; it needs a **straight** run of cliff as wide as the ramp (8 m by default: 6 m of way, 1 m of rock at each side) and level ground behind.
- It climbs even steps from 4 to 12 m (one of 2 m works but is 34 degrees steep, and warns) and is **as long as it is high times two**. Lead the path straight up for that length; if it turns early it runs over the rock and `ter.path_slope` warns.
- Lie the ramp inside the patch, not across its border.
- `ter.walk` names each height nobody can reach. Either a ramp, or `"closed": true` for a level that is only looked at.

## Paths

- A smooth line through the points. Give a point every 6 to 10 m; two bends per 40 m is enough.
- 2.5 to 4.5 m is a path, up to 7.5 a road or a place. Where two join, start one exactly on a point of the other.
- `areas` paint a yard, a beach, a burnt patch. A `stand` with `layer` wears the ground round a building.
- A path over a stream makes a **ford**: the bed rises until the water is `ford_m` deep. For a bridge, place a structure there and end both paths at its heads.

## Mounds, rolling

- A mound is at most 0.36 of its radius high (30 degrees). One or two on open ground, where nobody fights.
- `rolling` stays away from cliffs, water, paths and stands by itself.

## Water

- **Stream:** a line, from bank to bank `width_m` (4.5), on one level only. Its bends must be wider than the stream. **Pond:** a closed area at least twice as wide as its two banks. **Shore:** a closed area
  that reaches well past the patch on the water's side.
- Bed, bank and surface have defaults for each kind (the last lines of `lp ter schema`, "Water"). Raise the surface before you deepen the bed: from above, a high surface reads as water, a low one as a trench.
- `bed` names a layer: gravel for a brook, sand for a shore. The wet band over the water line is made by itself.
- One can wade up to `wade_m`; deeper water stops the walk.
- The line between water and land is dressed by plants, stones and pads (a `scatter` rule), not by more mesh.
- **What the surface shows:** the export gives each sheet a colour, an alpha and `flow_m_s`; nothing moves by itself. In the engine: one tiling picture, moving slowly in two directions (0.04 m/s
  still, 1 to 2 m/s a stream), dark, deeper colour with depth. A blurred sky colour is enough reflection. Foam, ripples, drips and mist are effects (`lowpoly-effects`).
- **A fall** is not built. By hand: a scenery species with a `strip` of 2 to 4 quads across that follows the rock, its own streaked picture scrolling down in the engine, foam at its foot as an effect,
  and a pond below. Say that it is hand-made.

## Loose pieces instead of a patch

`"kind": "kit"` makes 30 edge pieces (straight, corners, diagonals, changes of height, ramps, a slope, a cap, a free stack) for a level editor. Each file carries its sides' outlines, pivots
lie on the tile's corner at the low level, only quarter turns, scale 1. Choose the kit when someone lays out many maps by hand; choose a patch when the plan is known. Both can meet: a patch with `"edges": "tile"` ends level and pure.

## Patches side by side

Up to 128 m each. Give both the **same features in world metres** and the same seed, and another `origin_m` on the 4 m grid: heights, normals, borders and pictures then agree. No ramp and no stand may lie on the line between them.

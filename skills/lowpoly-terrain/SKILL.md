---
name: lowpoly-terrain
description: Make or critique outdoor ground for a low-poly game, namely levels, cliffs, ramps, hills, paths, stream beds, ponds, beaches, the pictures blended over them and where plants may grow, as data checked and exported by lp ter. Use for a landscape, a map tile, a cliff kit, a road through grass, snow or desert ground, or ground that repeats, smears, cracks or looks like a rolling green sheet. Not floors indoors or single rocks.
---

# Low-poly ground

A **patch** is a small JSON file: level areas, then what joins them (cliffs, ramps), then lines and areas drawn on top (paths, water, bare earth). `lp ter` makes the
mesh, the cliff pieces, the blended borders, the collision and the places for plants. You never model or paint a vertex.

The style: **level ground with sharp steps**, one plain picture for each ground, hard torn borders. Not rolling fields, not soft fades. The defaults and limits come from
measuring the ground of shipped games of the era; only the measurements are used.

| Read | When |
|---|---|
| `examples/thornbeck-glen.ter.json` | first: a cliff, a ramp, a ford, a pond, a yard, three plant rules, a snow set. Copy its shape, not its layout |
| `examples/saltmarl-cove.ter.json`, `examples/grey-crag-edges.ter.json` | a beach under two steps; the kit of edge pieces |
| `references/features.md` | you lay out cliffs, ramps, paths or water, or `lp ter validate` refuses something |
| `references/pictures.md` | you choose grounds and biomes, a border or a repeat looks wrong, or two patches must meet |
| `lp ter schema` | the exact keys, types and defaults |
| `lowpoly-scenery/references/export-files.md` | it goes into an engine |

## The method

1. **Say what happens there** in a sentence: who walks from where to where, where they fight, what they see first. The way through decides the ground, not the other way round.
2. **Draw the plan on 4 m squares.** x to the right, z down the page (the camera stands at the bottom). Choose:
   - one to three **levels**, 4 m apart to begin with. Keep the open floor 13 m wide or more where things happen;
   - the **cliff line** with corners and diagonals: no more than four or five straight tiles in a row. Tall steps belong at the far side, where they hide nobody;
   - one **ramp** for each level a player shall reach; the others get `"closed": true`;
   - the **main path**, over the ramps, through its points in a soft curve;
   - water, then a `stand` (level, free ground) for each building.
3. **Write the file** with 2 to 4 `layers`: the common ground first, then the bed or gravel, the path, the rock last. Start with every number at its default.
4. `lp ter validate`. Each fault names its place and what would help. Mend the plan, not the numbers.
5. `lp ter render <file> --at x,z` with the place a player stands. **Open `sheet.png` and `plan.png`.** Ask: where can I walk? Where does my eye go? Is there a straight line, a
   stripe or a repeated mark? Is a level only a green table?
6. **Dress the edges.** Bare feet of cliffs, banks and walls are what makes ground look unfinished: a `scatter` rule for the first metre at the cliff's foot, one for the water's
   edge, one for trees away from the path. Then `--with yes`, which sets the species down (one to three minutes; leave it out while you move things).
7. `lp ter check`: a "fail" is a crack or a broken join; answer each warning or mend it.
8. `lp ter export`, or `lp scn bundle` for the ground with everything on it.

```
lp ter validate glen.ter.json
lp ter render glen.ter.json --out glen_r --at 14,22 --with yes
lp ter check glen.ter.json --out glen_r
lp scn bundle glen.ter.json glen_bundle
```

## The smallest patch that has everything

```json
{"ter_version": 1, "name": "Aldermoss Rise", "size_m": [32, 32], "seed": 3,
 "materials": {"turf": {"motif": "turf"}, "soil": {"motif": "soil"}, "rock": {"motif": "rock_face"}},
 "layers": ["turf", "soil", "rock"],
 "levels": [{"id": "top", "height_m": 4, "area": [[-8, -8], [40, -8], [40, 8], [24, 8], [20, 12], [-8, 12]]}],
 "ramps": [{"id": "up", "at": [12, 14]}],
 "paths": [{"id": "way", "layer": "soil", "points": [[18, 36], [14, 26], [12, 18], [12, 8], [16, -4]]}],
 "rolling": {"height_m": 0.2},
 "scatter": {"foot": {"cliff_m": [0, 1.2], "levels": ["base"], "slope_deg": 12, "gap_m": 1.6, "path_m": 0.5}}}
```

Areas, paths and water that reach the border run **past it** by 4 m or more, so that they do not end or round off there.

## Rules that decide the look

1. **Three quarters of the ground is level.** Height comes from steps and short ramps. `rolling` of 0.1 to 0.3 m only takes the ruler out of it.
2. **Taller is steeper, not deeper.** A cliff takes one 4 m tile at any height. So a high wall costs no floor.
3. **The path is paint**, not a ditch: 2.5 to 4.5 m wide, a border that wanders about a metre. It crosses a step on a ramp, never through the rock.
4. **Ground is calm, rock is not.** That difference, more than colour, says where one may walk. No drawn mark on the common ground: a flower or a dark twig in the picture shows the
   repeat at once. Marks are scenery.
5. **Steps up to 4 m rarely hide a player** from above; taller ones in front of the camera do. Turn the plan so that they lie behind.
6. **Cheap:** a 48 m patch is 1,500 to 2,500 triangles. The triangles go to lips, corners and banks. When `ter.budget` warns, there is too much rolling or too many painted borders.
7. **Trees leave the way open.** In the example a rule with 5 m gaps and all places taken hid the player from most sides; `"share": 0.3` and `"path_m": 2.5` were right.

## What stands on it

- **Rules** (`scatter`) say where: on which layer, how far from path, water and cliff, how steep, on which level, how close together. For a band along the water give both
  `"near_water_m": 1` and `"water_m": 0`; without the second it also fills the water. A rule spreads evenly: groves with gaps come from two or three rules with
  different `species` and `levels`, or from the exported mask in the engine.
- `path_m` over 6 or `water_m` over 8 finds no place at all, without a message.
- What the plants are: `lowpoly-scenery`. The example birch is an autumn one, yellow; for a green wood copy it with the palette's `from` `green` and without its four `leaf` colours, or take the tree `lp compose scene` makes. Under 25 degrees for most plants, 15 for trees.
- **A building** gets a `stand`: its middle, its turn, its size, and `species` with its file. `"layer": "soil"` wears the ground round it. Its front (the door)
  looks down the page, +Z; `"yaw_deg": 90` turns it to the right, -90 to the left. Lead a path there.
- **A whole castle, camp or furnished place** (a folder with `scene.json`) comes in thing by thing: `lowpoly-scene/references/recipes.md`, "On the ground". Add one plain `stand` of its size, so that the ground is level and no plant grows inside.
- Cover in the engine (grass cards) takes its colour from the ground picture, or it looks laid on.

## Built, rough, not yet

| | |
|---|---|
| Built and tested | levels, cliffs 1.5 to 24 m, ramps to 12 m, 2 m slopes, paths, streams with fords, ponds, shores, 4 blended layers, sets, patches that meet, 30 kit pieces, export, import in Unity |
| Rough | still water is one flat colour, its ends show at the patch's border; the shore has no waves; long cliffs of one rock picture show their rows; sand is a little coarse and red |
| Not yet | waterfalls, streams that join or run down a step, overhangs, caves, bridges in the patch (a bridge is a structure on a stand), three heights in one tile, roads with kerbs, rolling dunes, patches over 128 m (lay several) |

Say so when a request needs something of the last row, and offer the nearest thing that works: a stream that ends in a pond under the cliff instead of a fall.

## Before you hand over

- [ ] validate and check are clean, or each warning has a sentence.
- [ ] You opened the sheet: from all four sides the player is seen, the way reads, no level is an empty table, no edge is bare.
- [ ] Every level can be reached or is `closed`.
- [ ] The report names what was invented and what the tools could not do.

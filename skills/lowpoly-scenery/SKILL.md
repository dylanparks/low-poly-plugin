---
name: lowpoly-scenery
description: Make or critique low-poly scenery (trees, bushes, grass, plants, mushrooms, rocks, crystals, logs, stumps, simple props such as a cart, fence, barrel or chest) in the style of late-90s/early-2000s RPGs, as species that a seed grows into many different instances for an engine such as Unity. Use when asked for foliage, a forest, a rock set, undergrowth or environment props for a low-poly game, for leaf cards and cut-out textures, for randomized variants of one plant, or when scenery looks like green blobs, floats, repeats, or hides the player. For a whole scene or map, or a picture with several kinds of thing in it, start at lowpoly-scene.
---

# Low-poly scenery (late-90s RPG style)

Complete in itself: it needs no other skill. Buildings, ground, still water, fog and light are in `lowpoly-scene` §4.

A **species** is a JSON descriptor: hand-shaped **bases** (a trunk with limbs, a stump, a rock) with named **sockets**, a pool of
**parts** (leaf fans, sprays, blades, caps, shards) and ranges. A seed picks and poses the parts; the same seed always gives the
same object, here and in the engine. One finished object is one mesh and one texture. The ranges come from measuring scenery in
two shipped RPGs of the era; only the measurements are used. Every species is an original design with its own name.

| Read | For |
|---|---|
| `references/families.md` | each kind: the jobs its parts must do, budgets, cards, texel density, palette, heights |
| `references/formats.md` | regions and motifs, the export folder, the sidecar, what an importer and a shader must do |
| `examples/*.json` | seven finished species in the `rich` look (palm, birch, snag, log, crystals, toadstools, flowers): read one for how the parts fit, then design your own |
| `references/example-species.json` | the smallest worked example, in the `classic` look |
| `lp scn schema` | every key, its type, default and meaning, every shape and socket layout |
| the docstring of `lib/lowpoly/scenery.py` | the assembly contract, for a port |

## What makes it read

1. **Few pieces, placed by hand.** A tree is a trunk of four to six sides, a few limbs and cards: 15 to 65 nearly level folded ones in the `rich` look (the
   default), 4 to 12 big fans in the `classic`. Shape the bases and parts yourself; chance only chooses and tilts them.
2. **The texture is the leaves.** The mesh says where the masses are, the cut-out says what they are made of. Its outline must be leafy, not round; the twig is
   dark, the leaves lighten toward the tips, and the picture runs corner to corner (`sprig`, `needles`) so a card has no straight edge.
3. **Lit like the ground.** Canopy normals look up (`up` 0.8 to 1), both sides of a card are shaded with them, and the crown reads as one mass.
4. **Botany decides the places.** Branches turn by 137.5 degrees (elm and grass 180, ash and maple in crossed pairs 90), low ones flat and long, high ones
   steep and short. `spiral`, `by_height` and `angle_deg` along t do this. Even spacing and equal lengths look made by a machine.
5. **Nothing floats.** Every part grows from a socket sunk in its parent. The check tries 40 seeds.
6. **Foliage first, wood second.** From the game camera one sees a full crown with a few gaps and hints of limbs, never limbs with some leaves on (a tree whose bent bare wood is its
   character is the exception: flag `open`, and leaves in a few pads). An outline that
   fills its hull is a blob.
7. **Dull colours, crisp solids.** Foliage is olive and mid-dark (saturation 0.1 to 0.35, value about 0.35 to 0.4). Only crystals are vivid. Bark, wood and stone show grain,
   cracks, light flecks and drifting hue at 90 pixels a metre and more: smooth noise reads as plastic.
8. **Variety is two or three bases and a pool, then seeded shapes** (below), not more jitter. If two seeds cannot be told apart at game distance, add a base.
9. **It gets out of the way.** Trees and bushes fade when they hide the player; small plants are dropped at low detail.

## From a request to a species

1. Say in a sentence what it is, how it grows and what its outline is. Pick `kind`, `style` (`rich`, the default: many small folded cards, 256 px;
   `classic`: big flat fans, 128 px) and `biome`. Name it. Do not lay it out after any one existing game object: take ranges, never an arrangement.
2. Write one base. `lp scn validate`, then `lp scn render` with the groups' fill at 0 if the trunk itself is in doubt. Fix the bare form first.
3. Add the pool and groups, the biggest masses first. **Make limbs parts, not base pieces:** a limb with leaf sockets of its own (`tips` and a `spiral` along it) gives each seed another
   skeleton. Put a part on every branch end (`tips`), always filled, so no bare stub sticks out.
4. `lp scn render`: **look at the sheet**, at six seeds, turned round, from above and at eye level. Then `lp scn grove`, where repetition shows. `lp scn view <pieces> <out dir>` is the same live:
   any seed, each part alone, sockets, wind, grounds, and the figure walking behind while the piece fades.
5. `lp scn check`. A warning is a question; answer it or say why it stands. Passing says it is not absurd, never that it looks right.
6. `lp scn vary <species.json>`: many trunks or rocks from this one species. Look at `varieties.png`, then `--keep` the numbers you like.
7. `lp scn export <species.json> <folder>`. It bakes the kept varieties, or seeds 0 to `variants` - 1 without any.

**Budget the nesting.** A tree's triangles are the trunk + limbs x (limb + its sockets x card): 6 limbs with 7 kite cards each are already 84 for the leaves.
Add it up before drawing.

## Many of one kind: seeded shapes

A seed only picks and poses parts; every copy keeps the same trunk. A **variety** also rolls the shapes: lengths, thickness, bends, where limbs sit, a rock's
sides and chips. `lp scn vary` tries 48 numbers, drops what fails the checks, floats or looks like another at game distance, and keeps the 12 most different.
The same number always gives the same object, so there is no end of them and none has to be stored.

- `"vary": "auto"` (also when left out) is right for trees, rocks, crystals, mushrooms and logs. Props and leaf cards stay as drawn.
- Say more only where the species needs it, as factors or additions on its own numbers: `{"trunk/bole": {"bend_deg": [0.5, 3]}, "limb*/*": {"size": [0.7, 1.3]}, "*@limb": {"count": [-1, 1]}}`.
  Ranges come from how the thing grows or breaks, never from the family of any one game.
- It says when it cannot: under half passing means a range is too wide (the refused check names it); fewer kept than asked means the species has too little in it.
- For a map: 6 to 20 kept varieties a species; per copy only yaw, size, lean and tint change, so they still draw in batches.

## Filling a crown

In this order, for the first two cost no triangles:

1. **More leaves in the picture.** The motifs' defaults leave half the card empty. For a tree in leaf: `sprig_lobed` `{"leaves": 1.1, "twigs": 11}`, `sprig`
   `{"leaves": 1.25, "twigs": 12}`, `needles` `{"twigs": 17}`: about 30% clear. Past `leaves` 1.5 the leafy edge goes and the card shows.
2. **More fold.** `fold_deg` 28 to 38 gives a card depth from the side; at 10 to 20 it is a line at eye level. Let group `flat` down to 0.6 or 0.7.
3. **Cards from nearer the trunk.** The spiral along a limb starts at 0.22 to 0.28 of it, not 0.4, with one card more.
4. **Then bigger cards,** 5 to 10%, until `scn.texel` objects. For a conifer, keep the top boughs at a third of the lowest ones or more.

`scn.outline` warns under 0.36 for a `rich` tree. A crown thin by nature (a palm) says so with `"flags": ["open"]`.
**Anatomy first, and density follows from it: never one density for every tree.** Settle how the species grows (trunk, limb angle, where the leaves sit, crown shape, age), then give it its own
outline as `"fill": [lo, hi]`, which replaces the kind's range. Single crowns in full leaf were measured to stop this much light: ash 76%, birch 79%, sycamore 80%, oak 83%, beech 84%, horse chestnut 85%, lime 91%;
the steps are small, so shape and branching tell species apart more than leaf count does. Worked by eye:

| | Skeleton | Leaves | `fill` |
|---|---|---|---|
| Oak | short stout trunk, 4 to 6 crooked limbs at 45 to 85 degrees, crown as wide as tall | broad clumps at the limb and side-branch ends (`leaf_pad_lobed`), limbs visible between | .50 to .82 |
| Birch | slim stem to the tip, 13 to 20 thin arms at 30 to 60 degrees | narrow clumps that hang 60 degrees down (`leaf_pad`), stem and sky between | .36 to .70 |
| Box and other round shrubs | 3 or 4 stems from one foot | about ten small clumps that merge into a globe, down to the ground (`leaf_pad`) | .60 to .92 |
| Evergreen | one stem | boughs hung on the trunk itself, below | .50 to .92 |

A **leaf clump** is one part of three cards (6 triangles) laid through one another about its middle: a light one near level on top, darker ones 60 degrees up and 50 down (recipe: `references/formats.md`, radial). Many
small clumps, never a few big balls: fork each limb into 2 or 3 side branches with a clump on every end, sizes .75 to 1.2, so that sky, dark gaps and bare limbs part them. Hanging leaves: narrower cards, 60 to 70 degrees
down, and a clump halfway along the branch too, or they look like balls on sticks.

**Age is anatomy too, not scale.** A young tree is 4 to 8 m, leafed low. A full-grown one is a species file of its own with `"flags": ["grown"]` (11 to 32 m, 100 to 420 triangles, 512 px): a forest conifer 19 to 28 m,
trunk about 1 m thick, bare for the lowest 35 to 47% but for dead stubs; an oak 13 to 16 m and as wide, its trunk 1.5 m; a birch 15 to 19 m, bare for 38%. A forest is full-grown trees over young ones over shrubs. The camera
looks down on their crowns, so they must fade when they hide the player.

A thick evergreen is `"flags": ["dense"]`: 35 to 45 `needles_dense` cards on a spiral on the trunk (137.5 degrees, one a node), hung 35 to 50 degrees down, their pitch, swing and size
uneven by 20 degrees and a fifth. Dense, not sealed: the trunk runs to the tip and, with 5 to 8 short bare limbs (3-sided tubes, hung like the boughs), shows in small gaps: about 1% of the tree at eye level. Never fill the crown with a dark solid: it shows as a black block. Below the
crown the trunk bends 3 to 8 degrees, one tree in five up to 20.

## Faults that recur

| What you see | Why | Do |
|---|---|---|
| a stub poking out of the crown | no part at the tip, or a thick tip | a `tips` group with fill 1; tube `tip` 0.1 or less |
| a stack of plates at eye level | flat fans all level and alike | tilt (`pitch_deg`, `swing_deg` 10 to 15), two fan shapes, side sprays with `level` 0.5 |
| straight cut edges on leaves | the picture runs past the fan | keep the motif within 0.40 of the width, or 4 sides |
| dark half on grass and ferns | `up` too low for upright cards | `up` 0.7 to 0.8 for blades and reeds; 0.25 for solid things (caps, shelves) |
| cards hang on edge, a crown of slats | they follow the limb's slant | group `flat` 0.6 to 0.9: the card is turned level first, then pitched and rolled a little |
| a conifer like a fishbone | too few tiers, all alike | six tiers or more, 4 or 5 boughs a node, an `infill` spiral half a tier off, `power` under 1 to close the top; a small leader |
| the leader or the top is a blob | an upright card too wide | a `cross` under a tenth of the height, half as wide as long |
| bare forks above the leaves | limbs too steep or their tips too thick | flatter `angle_deg`, limb `tip` 0.06 to 0.12, the last spiral node at 0.95; tip cards only half level (`flat` about 0.5), so they carry on the limb's line |
| the trunk ends in the ground like a pipe | no foot | `flare` 1.4 to 1.7 and a `skirt` collar with the `roots` motif, its colour the bark's, darker |
| bark or stone looks smeared | stretched or thin pixels (`scn.stretch`, `scn.solid_texel`) | leave `tile_m` and `wraps` out: they are worked out for square, dense texels; keep thin twigs at 5 cm and up |
| a shelf of moss with a straight edge | a card laid on the rock | `patch` over the piece: it takes the surface's own faces |
| a cap like a cut polygon | the rim is the mesh | the `cap` motif is torn at the rim; give the cap `wave` and `ragged` |
| lumps are all one shape at one size | one hull scaled | two or three lumps in a pool on `points`, none over twice the next |
| a cap or a leaf reported floating | its stem ends short of it, or the twig is thinner than the offset | run the stem up into the cap; `sink` 1 on twigs |
| a tree looks bare, limbs with a few leaves | half-empty leaf pictures, flat cards, cards only at the limbs' ends | "Filling a crown" |
| all seeds alike | one base and `roll_deg` 0 | a second base, `mirror` 0.5, fill 0.6 to 0.9 |
| a fringe of the neighbour's colour on far trees | regions too close | leave 4 px and more between regions; the gutter fills them |
| blurred leaves | a big card on a small region | more pixels a metre: a larger region or smaller cards |

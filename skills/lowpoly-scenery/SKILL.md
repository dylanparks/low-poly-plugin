---
name: lowpoly-scenery
description: Make or critique low-poly scenery (trees, bushes, grass, plants, mushrooms, rocks, crystals, logs, stumps, simple props) in the style of late-90s/early-2000s RPGs, as species that a seed grows into many different instances for an engine such as Unity. Use when asked for foliage, a forest, a rock set, undergrowth or environment props for a low-poly game, for leaf cards and cut-out textures, for randomized variants of one plant, or when scenery looks like green blobs, floats, repeats, or hides the player.
---

# Low-poly scenery (late-90s RPG style)

A **species** is a JSON descriptor: hand-shaped **bases** (a trunk with limbs, a stump, a rock) with named **sockets**, a pool of
**parts** (leaf fans, sprays, blades, caps, shards) and ranges. A seed picks and poses the parts; the same seed always gives the
same object, here and in the engine. One finished object is one mesh and one texture. The ranges come from measuring scenery in
two shipped RPGs of the era; only the measurements are used. Every species is an original design with its own name.

| Read | For |
|---|---|
| `references/families.md` | each kind: the jobs its parts must do, budgets, cards, texel density, palette, heights |
| `references/formats.md` | regions and motifs, the export folder, the sidecar, what an importer and a shader must do |
| `references/example-species.json` | a worked example of the format |
| `lp scn schema` | every key, its type, default and meaning, every shape and socket layout |
| the docstring of `lib/lowpoly/scenery.py` | the assembly contract, for a port |

## What makes it read

1. **Few big pieces, placed by hand.** A tree is a trunk of four to six sides and a handful of cards. Shape the bases and parts yourself; chance only
   chooses and tilts them.
2. **The texture is the leaves.** The mesh says where the masses are, the cut-out says what they are made of. Its outline must be leafy, not round.
3. **Lit like the ground.** Canopy normals look up (`up` 0.8 to 1), both sides of a card are shaded with them, and the crown reads as one mass.
4. **Botany decides the places.** Branches turn by 137.5 degrees (elm and grass 180, ash and maple in crossed pairs 90), low ones flat and long, high ones
   steep and short. `spiral`, `by_height` and `angle_deg` along t do this. Even spacing and equal lengths look made by a machine.
5. **Nothing floats.** Every part grows from a socket sunk in its parent. The check tries 40 seeds.
6. **Gaps, and a trunk that shows.** Sky inside the crown is right. An outline that fills its hull is a blob.
7. **Dull colours.** Foliage is olive and mid-dark (saturation about 0.3, value about 0.35 to 0.4). Only crystals are vivid.
8. **Variety is two or three bases and a pool,** not more jitter. If two seeds cannot be told apart at game distance, add a base.
9. **It gets out of the way.** Trees and bushes fade when they hide the player; small plants are dropped at low detail.

## From a request to a species

1. Say in a sentence what it is, how it grows and what its outline is. Pick `kind`, `style` (`classic`: big flat fans, 128 px; `rich`: many small folded
   cards, 256 px) and `biome`. Name it. Do not lay it out after any one existing game object: take ranges, never an arrangement.
2. Write one base. `lp scn validate`, then `lp scn render` with the groups' fill at 0 if the trunk itself is in doubt. Fix the bare form first.
3. Add the pool and groups, the biggest masses first. Put a part on every branch end (`tips`), always filled, so no bare stub sticks out.
4. `lp scn render`: **look at the sheet**, at six seeds, turned round, from above and at eye level. Then `lp scn grove`, where repetition shows. `lp scn view <pieces> <out dir>` is the same live:
   any seed, each part alone, sockets, wind, grounds, and the figure walking behind while the piece fades.
5. `lp scn check`. A warning is a question; answer it or say why it stands. Passing says it is not absurd, never that it looks right.
6. `lp scn export <species.json> <folder>`.

## Faults that recur

| What you see | Why | Do |
|---|---|---|
| a stub poking out of the crown | no part at the tip, or a thick tip | a `tips` group with fill 1; tube `tip` 0.1 or less |
| a stack of plates at eye level | flat fans all level and alike | tilt (`pitch_deg`, `swing_deg` 10 to 15), two fan shapes, side sprays with `level` 0.5 |
| straight cut edges on leaves | the picture runs past the fan | keep the motif within 0.40 of the width, or 4 sides |
| dark half on grass and ferns | `up` too low for upright cards | `up` 0.4 to 0.7 |
| a cap or a leaf reported floating | its stem ends short of it, or the twig is thinner than the offset | run the stem up into the cap; `sink` 1 on twigs |
| all seeds alike | one base and `roll_deg` 0 | a second base, `mirror` 0.5, fill 0.6 to 0.9 |
| blurred leaves | a big card on a small region | more pixels a metre: a larger region or smaller cards |

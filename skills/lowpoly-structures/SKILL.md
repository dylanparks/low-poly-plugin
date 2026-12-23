---
name: lowpoly-structures
description: Make or critique buildings for a low-poly game (houses, halls, huts, towers, temples, bridges, city walls) and groups of them (castle, palace, camp, street), in a named architectural style or a mix, believable in what holds them up, new, worn, overgrown or ruined, plus modular dungeon and house kits on a grid. Use when a wall looks paper-thin, a roof hides the door or a ruin looks random. Not for ground, furniture or what stands in a room.
---

# Low-poly buildings

You write a small **request**; `lp build` makes the building, `lp ruin` ages it, checks judge it. You choose the style, the size, the weight and the state, look at the
pictures and mend. You rarely place a wall yourself.

The look: **a big plain shell under a big plain roof, with the money in the trim**, thick walls, larger-than-life doors, seen from about 40 degrees above. The sizes come from
measuring buildings of shipped RPGs of the era, the styles from published facts about real architecture; no building of either is copied. A request that names a game's or an
architect's building gets that *kind* of building, on a plan of its own.

| Read | When |
|---|---|
| `references/styles.md` | words must become a style ("snowy tavern", "Arabian"), a date matters, or the style belongs to a living culture |
| `references/construction.md` | sizes, wall widths, how walls, floors, roofs and openings go together, pixels a metre, what is modelled and what painted, budget, far level |
| `references/weight.md` | the support check says strained or refuses, a span or overhang is in question, or magic holds something up |
| `references/mixing-and-sites.md` | two or three styles in one building; a castle, palace, camp or street; what its yard is for |
| `references/ruins.md` | anything worn, broken, burnt or overgrown |
| `references/kits-and-by-hand.md` | a dungeon or houses from pieces on a grid; a building no style makes |

## Which tool

| Wanted | Take |
|---|---|
| a building in a style, or a mix | `lp build`, one request; a list of requests for several |
| a castle, palace, camp or street | `lp build` with `"site"`: a folder of buildings and a `scene.json` |
| rooms, cellars, many houses of one make | `lp scn kit`: pieces on a 4 m grid and a plan drawn in letters |
| something no style makes | a species by hand from the same wall, roof and porch shapes; start from `examples/harrow-end.species.json` |
| old, broken, green | build it sound, then `lp ruin`. Never build a ruin directly |

## The method

1. **Say it in a sentence**: who built it, of what, for what use, in what weather, in what state. Guess what you were not told and list the guesses. Ask only what changes the frame or the
   roof: real place and date or fantasy? Is it entered, or only seen from outside?
2. **Find the style**: `lp build --styles castle` lists by word, `lp build --styles viking_hall` prints one: its uses, sizes, storeys, facts and what never belongs to it. Take `built` before
   `rough`. For `none`, say so and offer the nearest that is built.
3. **Write the request.** Start with style, use and seed; add a word only for a reason.
4. **Build it** with `--check`. Read every line: what was refused, what was drawn as something else, what is strained.
5. **Look**: `lp scn render <file> --seeds 0`, and open `sheet.png`. Is it this style and no other? Where is the door? Do the walls look as heavy as they are? Look at the pictures
   without the roof as well.
6. **Try three seeds and keep the best.** The seed chooses proportions and parts; it often turns a strained house into a plausible one, and it is cheaper than tuning.
7. **Check**: `lp scn check <file>`, exit 1 on a fail (10 to 60 s a building). Mend by the request, not by editing the file: the next build would undo it.
8. Then the state (`lp ruin`), then the rooms and the yard (`lowpoly-compose`), then the ground (`lowpoly-terrain`: a `stand`).

```
lp build examples/fennick-cot.json cot.json --check
lp scn render cot.json --out cot_r --seeds 0
lp scn check cot.json --out cot_r
lp ruin cot.json cot_old.json --amount 0.5
lp scn export cot.json cot_x --variants 1
```

## The request

```json
{"style": "jettied_town_house", "build": "house", "storeys": 2, "wealth": 3, "seed": 4, "age": 0.3,
 "looks": {"roof": "slate"}, "set": {"roof": {"pitch": 52}}}
```

- `build`: a use of that style. `size`: s, m, l or `[width, depth]` in metres. `climate`: only refuses a roof that can't work there; it does not redesign the house.
- `wealth` 1 to 5 mostly changes the number of windows. For a poor or rich *look* change `looks`, size and style as well. `age` 0 to 1: fresh to weathered colours.
  `palette`: `["#8a7a5c", 0.4]` pulls all colours toward one.
- `looks`: a material by role (wall, upper, roof, floor, door, trim, pane ...). Roles: docstring of `lib/lowpoly/str_styles.py`; materials: `lib/lowpoly/profiles/arch/looks.json`.
- `set`: numbers of the style's recipe, in five jobs: structure, roof, openings, ornament, small. Copy the names from the recipe in `lib/lowpoly/profiles/arch/recipes.json`.
  **A word the form does not know is ignored without a message**, so compare the picture or the triangle count.
- At most 8 materials a building; past that a similar one is taken, and the output says which.
- `--anyway` writes a building the judge refused. Only for a thing that *should* look impossible, with its excuse in sight (`references/weight.md`).

## What makes a building read

1. **The roof is most of the picture.** Choose its shape and colour first; two neighbours never share both.
2. **Walls have width.** Every breach, gate, parapet and roofless wall shows it. A castle wall is metres thick, not half a metre.
3. **The door must be seen from above.** A low eave hides it. Never raise `eave` to look cosy: 0.9 m hid the cottage's door and every window. How to win it back: `references/construction.md`.
4. **Layers from bottom to top**: rough stone foot, wall, dark timber line, roof. A material changes at an edge, never in the middle of a wall.
5. **Openings are dark or glazed**, never flat pictures. The generator does it; glass is dull by day.
6. **Heavy below light**, openings above one another, one system holding it up.
7. **Crooked in the big lines, straight in the walls**: the ridge sags, corners stand. New and formal buildings do not sag.
8. **Plain field, rich edge.** Ornament at door, eaves and corners. If everything is decorated, nothing is.

## Handing it on

- **Nodes**: `roof` hides, `upper` (floors overhead) hides, `door` turns. A game shows the room by hiding `roof` and `upper`.
- **Hearths**: a building with a chimney says where the fire goes, and keeps that wall free of windows. A site says what each part of its **yard** is for. `lp compose draft <card> <out> --from <file>`
  reads both. Do not furnish by hand.
- **Order**: build, ruin, then furnish, then age the furniture. A ruin never rises again; go back to the sound file.
- **Engine**: `lp scn export` for one, `lp scn bundle` for a scene; `lowpoly-scenery/references/formats.md`, "Into Unity".

## When something is wrong

| What you see or read | Do |
|---|---|
| refused: no such use, storeys, climate | the message lists what there is; `lp build --styles <id>` |
| `could not stand` | another seed, a smaller size, fewer storeys; then `references/weight.md` |
| `support: strained` | fine once on a landmark. On a plain house: another seed, or the repair it names |
| `scn.front_seen` | the gable to the front, a smaller eave, a porch (`references/construction.md`) |
| `scn.walk` | often a stair too steep for a figure. If the inside is not entered, say so and leave it. The castle keep did this when this was written: its stairs were too steep |
| `scn.backface` on a ruin | small ruined houses fail this at every seed tried so far (0.2 to 4 % of the picture): say so, and look from low and behind, or stand them with that side to a wood or wall |
| `mat.levels`, `mat.repeat`, `mat.mark`, `scn.mat_texel` | warnings about pictures; look at the wall from the game camera, change that role in `looks` if it bothers you |
| `scn.budget` | too many triangles for its class; compare with the budget in `references/construction.md` before cutting |
| it looks like any medieval house | the style's `see` line and `never` list name what is missing; a `rough` style may lack just that |
| a site with one building, "left out" | the style has no wall, gate or tower; give those to another style (`references/mixing-and-sites.md`) |
| paper-thin, floating, random ruin | `lp ruin` on the sound building, not holes cut by hand |

## Built, rough, not yet

- `lp build --styles` is the truth: about half the styles are `built`, a quarter `rough` with what they lack, a quarter `none`. "Built" means looked at and passed, not approved by an expert.
- **Styles of living cultures and faiths need a look by someone who knows them** before they ship. Say this in the hand-over whenever you use one.
- Rough: large halls and domed mixes are often strained; modern houses have little to simplify far away; a far level is a second folder that the engine swaps, by a rule of your own.
- Not yet: curved long walls, caves cut in rock, stacked future towers, scrap patchwork, moving mill parts, whole furnished sites set on a terrain patch by the tools.

## Before you hand over

- [ ] You opened the sheet: from every side it stands, the door is found, it is this style and no other.
- [ ] The check exits 0; each warning and each "strained" has a sentence.
- [ ] The report names style and grade, seed, guesses, what was drawn as something else, what is missing, and whether a person of that culture should look at it.

---
name: lowpoly-structures
description: Make or critique buildings for a low-poly game (houses, halls, huts, towers, temples, bridges, city walls) and groups of them (castle, palace, camp, street), in a named architectural style or a mix, believable in what holds them up, new, worn, overgrown or ruined, plus modular dungeon and house kits on a grid. Use when a wall looks paper-thin, a roof hides the door or a ruin looks random. Not for ground, furniture or what stands in a room.
---

# Low-poly buildings

You write a small **request**; `lp build` makes the building, `lp ruin` ages it, checks judge it. You choose style, size, weight and state, look and mend. You rarely place a wall yourself.

The look: **a big plain shell under a big plain roof, with the money in the trim**, thick walls, larger-than-life doors. The numbers are for a camera about 40 degrees above; for another view say so with `lp --settings` (`references/construction.md`). The sizes come from
measuring buildings of shipped RPGs of the era, the styles from published facts about real architecture. None is copied: a request that names a game's or an
architect's building gets that *kind* of building, on a plan of its own.

| Read | When |
|---|---|
| `lowpoly-scene/references/recipes.md` | first, when it is to be furnished or stand on ground: whole requests to copy |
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

1. **Say it in a sentence**: who built it, of what, for what use, weather, state. List what you guessed. Ask only what changes the frame or the roof: real place and date or fantasy? Entered, or only seen from outside?
2. **Find the style**: `lp build --styles castle` lists by word, `lp build --styles viking_hall` prints one: its uses, sizes, storeys, facts and what never belongs to it. Take `built` before
   `rough`; for `none` offer the nearest that is built.
3. **Write the request.** Start with style, use and seed; add a word only for a reason.
4. **Build it** with `--check`. Read every line: what was refused, what was drawn as something else, what is strained.
5. **Look**: `lp scn render <file> --seeds 0`, open `sheet.png`, the pictures without the roof as well. Is it this style and no other? Where is the door? Do the walls look as heavy as they are?
6. **Try three seeds and keep the best**: cheaper than tuning, and often a strained house becomes a plausible one. If the triangle counts are equal (`mid_century`), the seed does nothing there: vary `size`, `looks`, `set.roof.type`.
7. **Check**: `lp scn check <file>`, exit 1 on a fail. 10 to 70 s a building, 4 minutes for a ruined keep: check a castle's files in the background. Mend by the request, not by editing the file: the next build would undo it.
8. Then the state (`lp ruin`), the rooms and the yard (`lowpoly-compose`), the ground (`lowpoly-terrain`).

```
lp build examples/fennick-cot.json cot.json --check
lp scn render cot.json --out cot_r --seeds 0
lp scn check cot.json --out cot_r
lp ruin cot.json cot_old.json --amount 0.5
lp scn export cot.json cot_x
```

## The request

```json
{"style": "jettied_town_house", "build": "house", "storeys": 2, "wealth": 3, "seed": 4, "age": 0.3,
 "looks": {"roof": "slate"}, "set": {"roof": {"pitch": 52}}}
```

- `build`: a use of that style. `size`: s, m, l or `[width, depth]` in metres, over all; s is still the style's own small (11 by 5 m inside for `mid_century`). For one furnished room give metres: 8 by 6.4. `climate`: only refuses a roof that can't work there; it does not redesign the house.
- `wealth` 1 to 5 mostly changes the number of windows. For a poor or rich *look* change `looks`, size and style as well. `age` 0 to 1: fresh to weathered colours.
  `palette`: `["#8a7a5c", 0.4]` pulls all colours toward one.
- `looks`: a material by role (wall, upper, roof, floor, door, trim, pane ...). Roles: docstring of `lib/lowpoly/str_styles.py`; materials: `lib/lowpoly/profiles/arch/looks.json`.
- `set`: numbers of the style's recipe, in five jobs: structure, roof, openings, ornament, small. The names stand in `lib/lowpoly/profiles/arch/recipes.json`. A wrong word is refused, one without effect is told.
  `{"structure": {"hall": 1.5}}`: a house of two storeys opens to its upper floor, round it a gallery 1.5 m deep. `{"structure": {"stair": "spiral"}}`: that kind of stair.
- At most 8 materials a building; past that a similar one is taken, and the output says which.
- `--anyway` writes what the judge refused: only what *should* look impossible, its excuse in sight (`references/weight.md`).

## What makes a building read

1. **The roof is most of the picture.** Choose its shape and colour first; two neighbours never share both.
2. **Walls have width.** Every breach, gate, parapet and roofless wall shows it. A castle wall is metres thick, not half a metre.
3. **For a camera above, the door must be seen.** A low eave hides it: 0.9 m hid a cottage's door and every window. How to win it back: `references/construction.md`.
4. **Layers upward**: rough stone foot, wall, dark timber line, roof. A material changes at an edge, never in mid-wall.
5. **Openings are dark or glazed**, never flat pictures. The generator does it; glass is dull by day.
6. **Heavy below light**, openings above one another, one system holding it up.
7. **Crooked in the big lines, straight in the walls**: the ridge sags, corners stand. New and formal buildings do not sag.
8. **Plain field, rich edge.** Ornament at door, eaves and corners. If everything is decorated, nothing is.

## Handing it on

- **Nodes**: `roof` hides, `upper` (first floor overhead), `storey_2`, `storey_3` ... hide one by one, `upper_n/_e/_s/_w` are the sides round an open hall or court, `spire` a tower's roof, `door` turns. Hiding a storey takes along
  all above it. The outer wall of a courtyard house or round tower is one piece and stays.
- **Ways up**: every upper floor has one, listed under `stairs`; steep stairs and ladders say `climbable: false`: the game needs a climbing action there. A floor nobody goes to says why in `no_way_up`.
- **Hearths and yard**: a building says where its fire goes, a site what each part of its yard is for. `lp compose draft <card> <out> --from <file>` reads both. Do not furnish by hand.
- **Order**: build, ruin, furnish, age the furniture. For less ruin go back to the sound file.
- **Engine**: `lp scn export` for one (a ruin gives several variants), `lp scn bundle` for a scene; every file: `lowpoly-scenery/references/export-files.md`.

## When something is wrong

| What you see or read | Do |
|---|---|
| refused: no such use, storeys, climate | the message lists what there is; `lp build --styles <id>` |
| `could not stand` | another seed, a smaller size, fewer storeys; then `references/weight.md` |
| `support: strained` | fine once on a landmark. On a plain house: another seed, or the repair it names |
| `scn.front_seen` | the gable to the front, a smaller eave, a porch (`references/construction.md`) |
| `scn.walk` | a door, a room or a flight that says `climbable: true` stops the figure: another size or `stair` |
| `scn.way_up` | an upper floor nobody can get to: another size, storeys or `stair` |
| `scn.backface`, `scn.orphans` on a ruin | rare: another seed, and report it |
| `mat.levels`, `mat.repeat`, `mat.mark`, `scn.mat_texel` | warnings about pictures; look at the wall from the game camera, change that role in `looks` if it bothers you |
| `scn.budget` | too many triangles for its ground and storeys: `references/construction.md` |
| it looks like any medieval house | the style's `see` line and `never` list name what is missing; a `rough` style may lack just that |
| "left out" in a site | the style has no such part: `references/mixing-and-sites.md` |
| paper-thin, floating, random ruin | `lp ruin` on the sound building, not holes cut by hand |

## Built, rough, not yet

- `lp build --styles` is the truth: about half the styles are `built`, a quarter `rough` with what they lack, a quarter `none`.
- **Styles of living cultures and faiths need a look by someone who knows them** before they ship: say so in the hand-over.
- Rough: large halls and domed mixes are often strained; a far level is a second folder for the engine to swap.
- Not yet: curved long walls, caves cut in rock, stacked future towers, scrap patchwork, moving mill parts.

## Before you hand over

- [ ] You opened the sheet: from every side it stands, the door is found, it is this style and no other.
- [ ] The check exits 0; each warning and each "strained" has a sentence.
- [ ] The report names style and grade, seed, guesses, what was drawn as something else, what is missing, whether someone of that culture should look.

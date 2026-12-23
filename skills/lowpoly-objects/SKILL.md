---
name: lowpoly-objects
description: Make or critique single objects for a low-poly game, such as furniture (sofa, chair, table, bed, shelf, lamp), containers, tools, signs, statues, carts, weapons and loot, in a named style and customised by cloth, colour, wood, parts and wear, alone or as a matching set. Use when asked how one object should look. Not for arranging a room (lowpoly-compose) or gear worn by a character.
---

# Low-poly objects

One object is one JSON file, a *species*: a few simple solids, up to three repeating pictures, one mesh. **Ask for it, don't draw it**: `lp furnish` turns a few words into a
species that already has the right heights, a budget and a style. Draw by hand only what it has no word for.

| Read | When |
|---|---|
| `references/styles.md` | the style is not named, is a loose word ("medieval", "modern"), belongs to a date or a living culture, or two are to be mixed |
| `references/furniture.md` | customising: every word of a request, sets, sizes, your own style file |
| `references/things.md` | containers, tools, statues, lamps, loot, things that open or break, or something `lp furnish` cannot make |
| `lp furnish --styles`, `--types`, `--parts` | what exists today. Trust these over any list in a guide |

## What makes it read

1. **Seen from above (the default view).** Tops, seats, cushions and bed covers carry the style; legs much less. Spend shape and picture there. For a view at eye level fronts and legs count as much.
2. **Real heights, fat parts.** A seat is where a person can sit whatever the style; boards and legs are up to three times their real thickness. Nothing thinner than 2.5 cm.
3. **Triangles go to the outline:** a cushion's edge, the bend of an arm, a rim, a crest. A round leg needs 6 sides, a barrel 8 to 10.
4. **Model what breaks the outline, paint the rest.** Pegs, nails, seams, weave, shallow carving are picture; overhangs, gaps, lids, straps are mesh.
5. **Two materials and one accent.** Dull wood and one cloth, then a touch of metal. Strong colour is for gold, gems, dyed cloth and potions.
6. **A gap and its shadow** under a seat say "chair" from 15 m; a closed block says "box". Choose on purpose.
7. **Wider means more, never stretched:** a longer sofa gets another cushion, a longer bench another pair of legs.
8. **Small things are drawn larger,** or they vanish: a ring is many times real, a sword only thicker.
9. **It stands.** Every part touches what holds it, and what looks heavy rests on something that could carry it.
10. **Nothing leans or breaks without a cause.** Age is colour first, form last.

## From words to an object

1. **Style first.** "Tavern" alone is the popular one, not the historical one: `references/styles.md` has the words that mislead. Say in one line which you took.
2. **Ask** in a file, one piece, a list, or a set:

```json
{"furnish": "sofa", "style": "warm_retro", "seats": 2, "fabric": "velvet", "colour": "ink", "wood": "oak", "seed": 3}
```

3. **Make and look:**

```
lp furnish sofa.json sofa.species.json
lp scn render sofa.species.json --seeds 0 --out look
lp scn check sofa.species.json
```

   Open `look/sheet.png`. The first picture is the game camera and decides; then turned round, from above, at eye level, beside a 1.8 m figure.
4. **Change the request, not the species.** The species is output: the next run overwrites it. The request is kept inside it, under `furnish`.
5. **Beside its neighbours:** put a set into a scene file (`references/things.md`, "A few things together") and `lp scn scene` it, or hand it to `lowpoly-compose`. Two pieces that are fine alone may clash in colour or pixel size.
6. **Hand over:** `lp scn view <folder> <out>` is a page to turn, open and recolour the pieces; `lp scn export` writes files for an engine; `lp scn bundle` one folder for a
   whole scene (`lowpoly-scenery/references/export-files.md`).

Two requests to start from, both run: `examples/retro-lounge.json` (a matching room) and `examples/tavern-1300.json` (the opposite). `examples/wash-stand.json` is a species drawn by hand.

## Customising, in one table

| Wish | Word |
|---|---|
| another cloth, its colour | `fabric`, `colour` (a name of the style, or `"#rrggbb"`) |
| loose cushions, stripes, second colour | `accent` |
| another wood or metal; the table top alone | `wood`, `metal`; `top` |
| wider | `seats` 1 to 8; for tables and cases `width_m` |
| other legs, arms, back | `"parts": {"leg": "blade", "arm": "track"}` |
| another draw of the same style | `seed`; one seed gives a whole set the same parts |
| used, faded, sagging | `wear` 0 to 1; under 0.4 hardly seen |
| a matching room | `"furnish": "set"` with `set` or `pieces` |
| a touch of another style | `"guest": {"style": "nordic_pale", "take": ["fabrics", "colours"]}`, two things at most |

A name the style does not have is refused, and the message lists the ones it has: ask, read, correct. Colours are tints, so an engine can recolour a copy without a new
material: try it with `lp scn render <species> --tint fabric=#34455a`.

## Sizes and budgets

Not in this guide, because they are checked: `lib/lowpoly/profiles/structure/human.json` holds sitting, table and bed sizes for a 1.8 m figure, `lib/lowpoly/targets.json`
(`scn_classes`) triangles and height by class, for `rich` and `classic`. Three things to know:

- A species has a **class** (stool, sofa, barrel, one_hand ...). Styles that are carved, twisted or lashed get an `ornate_` class with about two to three times the room.
- Over budget is a warning. Up to a quarter over, on a piece seen close, is a fair trade; twice over means a rich part too many. Take one away.
- At most three materials. `lp furnish` folds the smallest into another by itself.

## Reading the check

`lp scn check` exits 1 on a fail. Mend a fail; answer a warning.

| Line | Means | Mend |
|---|---|---|
| `scn.orphans`, `scn.support` | something floats, or rests on what cannot carry it; the note names the part | let the pieces overlap by 1 cm; run a rail into the leg, not beside it |
| `scn.stands` | it tips easily | wider feet, or less weight on top |
| `scn.human_fit` | nobody can use it | back to the ranges; change width or thickness, never seat height |
| `scn.backface` | a hole from some side | usual after lending a back or an arm: take the host's own part, or another guest |
| `scn.budget` | outside its class | fewer rich parts, `"seam": "none"`, no `buttons` |
| `scn.mat_texel`, `scn.mat_ratio` | one material much sharper than the one beside it | another cloth or metal; harmless on tiny parts |
| `scn.height` on a rug, a cushion or a candle holder | the class ranges are for upright things | leave it |

It cannot say whether the piece is *good*. Ask: what is it, from the first picture alone? Which style, with the colour taken away? Would it stand in the same room as its neighbours?

## When it looks wrong

| What you see | Likely cause |
|---|---|
| a real chair, shrunk: thin and lost | real thickness. Take the style's own parts, or raise `look.leg_m`, `look.board_m` |
| any style, only in other colours | a style marked *roughly*, or `parts` that undo its shape |
| cushions like bricks, or like marshmallows | `look.corner_m`, `look.crown_m`, `look.bulge_m` |
| busy, striped wood on a large top | a rougher wood than the style's default; ask for the calmer one |
| two styles in equal parts | drop the guest's part, keep its colours |
| a copy of one known product | change at least four together: arm into leg, back outline, rail, leg section |
| wear that nobody notices | from above it is mostly faded colour. Say age with the room as well: `lp compose disturb` |

## What is built, honestly

- **Styles:** `lp furnish --styles` marks each *built* (own shapes, looked at piece by piece), *roughly* (the nearest built one in other colours and a few parts: right in tone, not in
  every shape) or *not_yet* (refused, with the reason). Tell the user when you deliver a *roughly*.
- **Things:** barrels to swords have one to seven forms each, in the style's own wood and metal. They are good stock, not heroes. A chest opens, drawers and doors move, a cart's wheels turn.
- **Not built:** breaking into pieces, a full and an empty state for every container, office chairs, clothes and armour lying as loot.
- **Not proven:** the fit of every style with every guest. The looks were judged by their makers only.
- **Living cultures:** those pieces are first attempts from general descriptions. Say so, and have someone who knows the culture look before you ship (`references/styles.md`).

## Where it ends

Where things stand in a room: `lowpoly-compose`. Doors, stairs, fireplaces, windows: `lowpoly-structures`. What a character wears or holds: `lowpoly-characters`. Flame, glint, smoke:
`lowpoly-effects`, hung on the object's `light` mark. Plants in the pot: `lowpoly-scenery`.

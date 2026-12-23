---
name: lowpoly-compose
description: Furnish or lay out one place for a game, such as a room, shop, tavern, hall, castle yard, garden, street, camp or ruin. Decides which things belong there, how many, where, facing what, and what to leave out, then checks that people can walk, sit and see. Use when asked to fill, dress, furnish or arrange a space. Not for how one object looks, nor for a whole map (lowpoly-scene).
---

# One place: what belongs in it, and where

You decide **what is there, how many, where, facing what, and what is missing**. Not how a chair looks
(`lowpoly-objects`, `lowpoly-scenery`), how a wall stands (`lowpoly-structures`), or which places a map has (`lowpoly-scene`).

Three jobs, kept apart:
- **you** write purpose, contents and *relations* in a request;
- **the solver** (`lp compose solve`) finds positions. Rooms from guessed coordinates look no better than chance;
- **the judge** (`lp compose check`) refuses what cannot be used. That a room is dull, only looking can tell.

| Read | When |
|---|---|
| `references/places.md` | to find the card of a place: sizes, and what each cannot do without |
| `references/rooms-and-yards.md` | a room has a sofa, a fire or much glass; the place stands in a building, a castle or a ruin you already have |
| `examples/README.md` | to copy a whole place: living room, cottage, tavern, castle court |
| `references/numbers.md` | a size, gap or lane is in question, indoors, outdoors or for the camera |
| `references/judging.md` | the report names something, or a picture looks wrong: every rule, every measure, common mistakes |
| `references/life-and-style.md` | use, neglect, events, ruin; period, wealth, mixing styles, living cultures; add, reuse, make or leave out |
| `lib/lowpoly/profiles/places/FORMAT.md` | the exact keys of a request and a layout |

## The method

1. **Say in one sentence why the place exists**, then who does what there. "Drink is sold, strangers share a table, one keeps an eye on the door." Every
   activity needs a user, every piece an activity. List what you guessed. Ask only what changes the plan: is it walked through or only looked into? What must never be blocked? What happened here?
2. **Take the nearest card.** For a mix take two and name the leader. A card is a starting point, not a duty.
3. **Fixed things first:** doors and their landings, windows, hearth, slopes, house fronts. This floor is spent.
4. **Zones:** public near the door, private and precious far from it. If zones plus lanes do not fit, drop a zone now, not a chair later.
5. **One focus,** seen from the main door: the hearth, the bar, the well, the throne. Nothing equal beside it.
6. **One large anchor per zone,** then what each cannot work without (`must`), then `should`, then `like`. Then stop.
7. **Give everything a `why`.** "Decoration" is not one. No reason, no piece.
8. **Solve, check, look** at plan and game view. Name three faults, even when it passed, and mend them. At most four rounds.
9. **Take away.** One quiet side, a third of the tables bare, no second focus, no barrel without a cask rack, a cart or a trade, no signs of a living faith as decoration. Then a person can say in three seconds what the place is for.
10. **Tidy first, then disturb:** use, wear, neglect, event, ruin, in this order. A mess without a tidy room under it reads as noise.
11. **Hand over:** layout, pictures, shopping list, what was guessed, what was given up.

## The request

```json
{"compose_version": 1, "name": "ferry_tavern", "place": "tavern", "style": "alehouse",
 "space": {"size_m": [8, 6], "height_m": 2.8, "doors": [{"id": "street", "wall": "S", "at_m": 3, "width_m": 1.1, "main": true}], "windows": [{"wall": "E", "at_m": 4.3, "width_m": 1.0}]},
 "people": {"number": 9, "wealth": 2}, "density": "normal", "limits": {"lane_m": 0.9, "pieces": 60, "forbid": ["sofa"], "lane_to": ["casks"]},
 "pieces": [
  {"id": "casks", "role": "cask_rack", "strength": "must", "relations": {"sees_door": true}, "why": "drink is why people come",
   "with": [{"relation": "ahead", "role": "serving_board", "gap_m": 0.9, "why": "the server stands between"}]},
  {"id": "hearth", "role": "hearth", "strength": "must", "relations": {"apart": {"role": "cask_rack", "gap_m": 1.2}}, "why": "the second pull, and the light"},
  {"id": "long", "role": "long_table", "strength": "must", "with": [{"relation": "long", "role": "bench", "count": 2}], "why": "strangers share it"},
  {"id": "round", "role": "round_table", "strength": "must", "why": "a group of three", "with": [{"relation": "around", "role": "stool", "count": 3}]}],
 "fill": [{"role": "bucket_waste", "count": 1}], "tops": [{"set": "meal", "on": "long_table", "share": 1}]}
```

- North is z = 0, the game camera stands in the south. `at_m` runs along the wall, from the west or the north end.
- **Companions** (`with`) move with their anchor: `front` (before it, facing it), `ahead` (before it, same heading), `back`, `beside`, `flank` (armchairs of a sofa), `around`, `long`, `under`, `ranks`.
- **Relations** between groups: `near`, `apart`, `faces`; `sees_door by_door far_door by_window on_view on_axis` as true.
- **`count`** on a piece makes that many of the same words, each placed by itself: `stall`, `stall2` ... Not together with `at`.
- **Patterns** are made by rule, never by chance: `"relations": {"mirror": true}` (or `grid rows one_heading bays`) on every piece of the role. An example: `references/rooms-and-yards.md`.
- **Colour**: `"tint": {"fabric": "#a8762c"}` on a piece or a companion; slots `fabric`, `wood`, `accent`, `metal`, as far as the model has them.
- **`style`** names a *furniture* style (`lp furnish --styles`), not a building's. One the composer has no file for is replaced: `gave up` says by what.
- **Sets** for `tops`: `meal feast_table coffee desk bedside cook serving shop mantel shelf_books shelf_goods shelf_pots bench_work lab guard altar`.
- A role is the *job*; the model comes from the catalogue. None yet: a grey box keeps its place and a line goes on the shopping list.
- `limits` holds a game's own rules: a fighting loop, a lane, forbidden things. They stay in that game's project, never in a card.

**In a building, castle or ruin you have already**, take the space from it: `lp compose draft <place> --from building.json | site/scene.json`, with `--storey 1` the floor above. Walls, doors, windows, chimney, stairs, posts,
ways and work zones come along; `lp compose scene ... --into` the same file puts the models back in. One layout is one room on one floor. Never copy measures by hand.

## Ten numbers

| | m |
|---|---|
| lane indoors; past one short thing | 0.90; 0.75 |
| main path of a village; cart way | 1.8 to 3; 3 to 4 |
| floor kept free before a door | 1.0 deep, the door's width |
| before a cabinet; beside a bed | 0.61; 0.75 |
| sofa to low table | 0.40 to 0.46 |
| behind an occupied chair, to walk | 1.12 |
| straw, cloth, books from an open fire | 1.0 |
| gap to avoid: close it or open it | 0.12 to 0.50 |
| a tall piece (over 1.2) | at the far wall, a side wall or a corner, never before a window |
| free floor | home 40 to 60%, hall 60 to 80% |

Plan with the **model's own box**: game furniture is up to 1.4 times wider than real, so a plan from real sizes jams.

## Outdoors

The same, with other walls. **Ways first**, then what stands beside them. Wild plants make clumps and gaps, planted ones keep a rhythm, graves and tents keep rows. Planting covers foundations, corners and joints; the middle
stays open, for that is where things happen. A ring for fighting comes first and the rest is fitted round it. On a terrain patch: `lowpoly-scene/references/recipes.md`, the village green. Large wild scatter is the patch's `scatter`.

## Reading the result

Open **both pictures** of `lp compose sheet` and ask: what is it for? Where does my eye go? How do I walk? Then the report:
- **Hard faults** refuse the layout. Mend the request (take something away, another wall, a smaller size), never the numbers.
- **Measures** are advice with limits. For each one over its limit: mend it, or say why it stays.
- **Questions** under "look": answer each.

What only the eye finds: the last table of `references/judging.md`.

## When it does not fit

Give up in this order: small floor things, `like` pieces, a third of the loose seats, a slightly smaller variant, the largest `should`, the second zone.
Never: a `must`, the door landing, the lane, a ring the game asked for. What was given up stands in `gave_up`: read it.
Too large a room is a fault as well: a group on the floor with a lane round it, not furniture along four far walls.

## Commands

| | |
|---|---|
| `lp compose places [words]` | find a card |
| `lp compose draft <place> --size 8x6 --style tavern_1300` | a request from the card, to edit |
| `lp compose solve <request> --seed 1 --show 3 --out d` | the layout, or up to three that differ |
| `lp compose check <layout>` | the judge; exit 1 on a hard fault |
| `lp compose sheet <layout>` | plan and game view; `--close <id>` |
| `lp compose lock`, `again`, `add` | keep some, ask again; one more thing, the rest stays |
| `lp compose disturb <layout> [event]` | what happened here, on a tidy layout; `--use`, `--neglect` |
| `lp compose scene <layout> <out.json> --into <building or site>` | real models in their building, for `lp scn scene`, `lp ruin` and `lp scn bundle` |
| `lp compose shop <layout> --make <folder>` | what must be made, with first models; name the folder in `assets` |
| `lp compose export <layout> <out.json>` | the placement for the engine |

`<layout>` has the name of the request's *file*: `inn.place.json` gives `inn.layout.json`. Several places at once: one `place-composer` agent each, one brief each.

**Hand over** when the check exits 0, the pictures are newer than the layout, every measure over its limit has an answer, and the shopping list says of each
missing piece: role, size, style, what it carries, how many, why.

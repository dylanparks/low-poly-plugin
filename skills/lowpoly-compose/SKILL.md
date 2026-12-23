---
name: lowpoly-compose
description: Furnish or lay out one place for a game, such as a room, shop, tavern, hall, castle yard, garden, street, camp or ruin. Decides which things belong there, how many, where, facing what, and what to leave out, then checks that people can walk, sit and see. Use when asked to fill, dress, furnish or arrange a space. Not for how one object looks, nor for a whole map (lowpoly-scene).
---

# One place: what belongs in it, and where

You are the interior or landscape designer. You decide **what is there, how many, where, facing what, and what is missing**. Not how a chair looks
(`lowpoly-objects`, `lowpoly-scenery`), how a wall stands (`lowpoly-structures`), or which places a map has (`lowpoly-scene`).

Three jobs, kept apart:
- **you** write purpose, contents and *relations* in a request;
- **the solver** (`lp compose solve`) finds positions. Never write coordinates yourself: rooms from guessed coordinates look no better than chance;
- **the judge** (`lp compose check`) refuses what cannot be used. It cannot tell you that a room is dull. Only looking can.

| Read | When |
|---|---|
| `references/places.md` | to find the card of a place: sizes, and what each cannot do without |
| `references/rooms-and-yards.md` | a room has a sofa, a fire or much glass; the place stands in a building, a castle or a ruin you already have |
| `examples/README.md` | to copy a whole place |
| `references/numbers.md` | a size, gap or lane is in question, indoors, outdoors or for the camera |
| `references/judging.md` | the report names something, or a picture looks wrong: every rule, every measure, common mistakes |
| `references/life-and-style.md` | use, neglect, events, ruin; period, wealth, mixing styles, living cultures; add, reuse, make or leave out |
| `lib/lowpoly/profiles/places/FORMAT.md` | the exact keys of a request and a layout |

## The method

1. **Say in one sentence why the place exists**, then who does what there. "Drink is sold, strangers share a table, one keeps an eye on the door." Every
   activity needs a user, every piece an activity. Guess what you were not told, and list what you guessed. Ask at most three questions, only if the answer
   changes the plan: is it walked through or only looked into? What must never be blocked? What happened here?
2. **Take the nearest card.** For a mix take two and name the leader. A card is a starting point, not a duty.
3. **Fixed things first:** doors and their landings, windows, hearth, slopes, house fronts. This floor is spent.
4. **Zones:** public near the door, private and precious far from it. If zones plus lanes do not fit, drop a zone now, not a chair later.
5. **One focus,** seen from the main door: the hearth, the bar, the well, the throne. Nothing equal beside it.
6. **One large anchor per zone,** then what each cannot work without (`must`), then `should`, then `like`. Then stop and look at the free floor.
7. **Give everything a `why`.** "Decoration" is not one. No reason, no piece.
8. **Solve, check, look** at the plan and the game view. Name three faults, even when it passed. Mend them. At most four rounds.
9. **Take away.** One quiet side, a third of the tables bare. Then a person can say in three seconds what the place is for.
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
  {"id": "round", "role": "round_table", "strength": "should", "with": [{"relation": "around", "role": "stool", "count": 3}], "why": "a group of three"}],
 "fill": [{"role": "bucket_waste", "count": 1}], "tops": [{"set": "meal", "on": "long_table", "share": 1}]}
```

- North is z = 0, the game camera stands in the south. `at_m` runs along the wall, from the west or the north end.
- **Companions** (`with`) move with their anchor: `front` (before it, facing it), `ahead` (before it, same heading), `back`, `beside`, `flank` (armchairs of a sofa), `around`, `long`, `under`, `ranks`.
- **Relations** between groups: `near`, `apart`, `faces`; `sees_door by_door far_door by_window on_view on_axis` as true.
- **Patterns** are made by rule, never by chance: `grid rows one_heading bays mirror`. Graves, beds, tents, orchards, clipped gardens.
- A role is the *job*; the model that fills it comes from the catalogue. No model yet: a grey box keeps its place and a line goes on the shopping list.
- `limits` is where a game's own rules go: a fighting loop, a lane, forbidden things. They stay in that game's project, never in a card.

**In a building, castle or ruin you have already**, take the space from it: `lp compose draft <place> --from building.json | site/scene.json`. Walls, doors, windows, chimney, posts,
ways and work zones come along; `lp compose scene ... --into` the same file puts the models back in. Never copy its measures by hand.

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

The same, with other walls. **Ways first**, then what stands beside them: later ways join earlier ones, as real tracks do. Wild plants make clumps and gaps,
planted ones keep a rhythm, graves and tents keep rows: say which before placing. Planting covers foundations, corners and joints, not the middle. The middle
stays open; it is where things happen. A ring for fighting comes first and the rest is fitted round it. Large wild scatter is the scenery tools' work: return
the mask and the density.

## Reading the result

Open **both pictures** of `lp compose sheet` and ask: what is it for? Where does my eye go? How do I walk? Then the report:
- **Hard faults** refuse the layout. Mend the request (take something away, another wall, a smaller size), never the numbers.
- **Measures** are advice with limits. There is no total, on purpose. For each one over its limit: mend it, or say why it stays.
- **Questions** under "look": the card's own warnings that no program can see. Answer each.

Usual finds by eye alone: two groups that merge into one lump; every wall lined; everything square to everything; a group that floats because its rug is centred on
the wrong piece; the back of a cabinet towards the camera; the focus lost among equals.

## When it does not fit

Give up in this order: small floor things, `like` pieces, a third of the loose seats, a slightly smaller variant, the largest `should`, the second zone.
Never: a `must`, the door landing, the lane, a ring the game asked for. What was given up stands in `gave_up`; a thing that is silently missing is a fault.
Too large a room for its use is a fault as well: make a group on the floor with a lane round it, not furniture along four far walls.

## What to leave out

Good places are finished by removal. No second focus. No barrel without a cask rack, a cart or a trade. No table set for a meal nobody eats. Poor is few
pieces with two jobs, not dirt; rich is few kinds, repeated, with much free floor. No signs of a living faith as decoration.

## Commands

| | |
|---|---|
| `lp compose places [words]` | find a card |
| `lp compose draft <place> --size 8x6 --style tavern` | a request from the card, to edit |
| `lp compose solve <request> --seed 1 --show 3 --out d` | the layout, or up to three that differ |
| `lp compose check <layout>` | the judge; exit 1 on a hard fault |
| `lp compose sheet <layout>` | plan and game view; `--close <id>` |
| `lp compose lock`, `again`, `add` | keep some, ask again; one more thing, the rest stays |
| `lp compose disturb <layout> [event]` | what happened here, on a tidy layout; `--use`, `--neglect` |
| `lp compose scene <layout> <out.json> --into <building or site>` | real models in their building, for `lp scn scene`, `lp ruin` and `lp scn bundle` |
| `lp compose shop <layout> --make <folder>` | what must be made, with first models; name the folder in `assets` |
| `lp compose export <layout> <out.json>` | the placement for the engine |

`lp compose --help` has every option. Several places at once: one `place-composer` agent each, one brief each.

**Hand over** when the check exits 0, the pictures are newer than the layout, every measure over its limit has an answer, and the shopping list names for each
missing piece: role, size range, style, which side stands at the wall, what it must carry, how many, why.

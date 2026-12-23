# Things: stores, tools, signs, statues, lamps, loot

The same request as furniture: `{"furnish": "barrel", "form": "tub", "style": "fantasy_tavern", "wear": 0.5}`. `lp furnish --types` lists the kinds with their `form`s.

## Three ways to a model, cheapest first

1. **`lp furnish`** knows it: about 30 things in every style.
2. **The composer has a first model.** `lib/lowpoly/profiles/places/makes.json` holds simple ones for about 150 more roles (stall, forge, bellows, grindstone, hay stack, wagon, tent, food, dishes).
   Ask for the roles as a place and take only the shopping list:

```json
{"compose_version": 1, "name": "props", "style": "tavern_1300", "setting": "outdoor", "space": {"size_m": [14, 14]},
 "pieces": [{"id": "g", "role": "grindstone", "why": "wanted"}, {"id": "s", "role": "stall", "why": "wanted"}]}
```
```
lp compose solve props.place.json --out d
lp compose shop d/props.layout.json --make made
```

   They are plain. A thing the player looks at deserves better.
3. **Draw it.** A species of kind `furniture`, `prop`, `item` or `statue`: `examples/wash-stand.json` is one, nine pieces on a page. `lp scn schema` has every shape with its keys; read only
   the ones you need: `crate open_box chest_lid plate disc` for boards and boxes, `leg turned bent_rod twist` for frames, `vessel bottle stave_round sack` for containers, `cloth rug cushion back_cushion` for
   cloth, `blade hilt weapon_head` for arms, `wheel chain candle book coin_heap robed_figure statue_base`.

**Drawing one.** Silhouette first, from above and from the front. 3 to 9 solids pushed into each other; every meeting overlaps by about 1 cm. The pivot is the foot's middle on the ground, the front looks
to +Z. Give it a `class`, so that its budget is right, and at most three materials. A lid, door or wheel goes on a `node` with its pivot on the hinge. Rims, thickness and an inside only where the player can look in.

## How each kind reads

- **Containers.** Staves, hoops and boards are picture; the belly, the rim that stands out and the lid are shape. A pot is known by the step from neck to lip. Filled ones have a flat cap below the rim.
  What can be opened or broken in the game must look different from what cannot: another colour of iron, a lock, a rope.
- **Tools** lie as dropped, or lean. A tool on a wall needs its hook.
- **Signs and banners.** The board says the trade by one picture, large; text cannot be read from above. A wall sign has its pivot *on the wall*, a wall banner in the middle of its bar.
- **Statues** are simplified people: legs merged into the robe, hands into what they hold, one arm or object outside the outline. Not a character model with a grey picture. A broken one shows a clean break
  and keeps its base. No living faith's image as decoration.
- **Lamps** are a body and a mark, `light`, where the flame or bulb is. The flame's picture and flicker are an effect, the light itself is the engine's: about 4 to 10 m, warm.
- **Carts** stand on their wheels *and* their shafts or a prop. Loaded ones say more than empty ones.

## A few things together

Outside a room one writes the places by hand, in a scene file: x to the right, z toward the camera, metres. `on` puts a thing on another, `lift_m` over the ground or over that thing.

```json
{"scene_version": 1, "name": "hoard", "ground": {"motif": "flagstone"}, "size_m": [4, 4], "things": [
 {"id": "chest", "species": "loot/chest.json", "at": [0, 0], "state": {"lid": "open"}},
 {"id": "coins", "species": "loot/coins.json", "at": [0.55, 0.45], "yaw_deg": 20},
 {"id": "coins2", "species": "loot/coins.json", "at": [0.8, 0.3], "yaw_deg": 130, "seed": 1},
 {"id": "sword", "species": "loot/sword.json", "at": [0.65, 0.6], "lift_m": 0.08, "yaw_deg": 70}]}
```

The files come from a list, `[{"furnish": "chest", "style": "dwarven", "name": "chest"}, ...]`, with `lp furnish things.json loot`. Then `lp scn scene hoard.json --out look`; `--at 0.4,0.4 --wide 3` for a close one, `--figure no` when the
figure stands in the way. Every key: the last tables of `lp scn schema`. **A pile** is things that overlap: three heaps of coins a hand apart, one large thing half in them, small ones (ring, key) on top and never beside a larger one.

## Loot

- A dropped thing is drawn **lying**, its lowest point on the ground, and keeps its `grip` mark, so that the same model can be held. How it sits in the hand: `lowpoly-characters`.
- It is drawn half as large again as real, a ring or a coin far more. At 15 m the smallest needs to be about a hand's length.
- Broad side up: a blade flat, a shield on its back. Potions stand.
- **Colour says what it does, not how rare it is.** A potion's `colour` is its liquid. Rarity is the label's or an effect's job; plain things get no glint.
- One accent each: a gem, a wrapped grip. A set (`"set": "loot"`) in the style of its makers tells whose hoard it is.
- Toss, pick-up distance and how long it lies are the game's rules, not the model's.

## Age and damage

| Wanted | Way |
|---|---|
| used, faded | `wear` in the request |
| in a ruin with moss and the walls' own stone | lay the place out from the ruined site; `lp compose scene` gives the things the walls' wear and growth |
| robbed, burnt, after a fight | `lp compose disturb`: things fall, vanish or are swapped; the models stay whole |
| breaks when hit | **not built.** The era's way: hide it, drop about six closed pieces in the same material, let them sink after some seconds |
| a broken statue, torn banner, wrecked cart | `form` `broken`, `torn`; the roles `wreck`, `broken_pot` |

## What holds it up

`lp scn check` reads weights and contacts from the shapes. What it cannot see you say in the species' `support` field (`lp scn schema`, "Field support"): hung on a wall, `{"on": "wall"}`; a stone-looking box
that is hollow wood, `{"materials": {"stone": "oak"}}`. Give a magical excuse by name in `because`, never to hush a real fault: a shelf that ends short of its side looks wrong to a player as well.

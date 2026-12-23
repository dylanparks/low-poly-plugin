# Rooms and yards: what the solver does for you, and how to ask

Read this when a room has a sofa, a fire or big windows, or when a place stands in a building, a castle or a ruin that is already made.

## A room in a building

```
lp build inn.json inn.species.json
lp compose draft tavern room.place.json --from inn.species.json --style tavern_1300
lp compose solve room.place.json --seed 1 --out d
lp compose check d/room.layout.json
lp compose scene d/room.layout.json d/room/scene.json --into inn.species.json
lp scn scene d/room/scene.json --out look
```

The draft holds `"space": {"from": "inn.species.json"}`: size, doors, windows, posts and hearth are read at solving, so a rebuilt house needs only a new solve. Never copy them by hand.
Say `--style`: without it the furniture is the card's own style, not the building's. The scene hides roof and upper storeys, and what hangs from the ceiling goes with them; `--hide none` keeps them.

| Part | What happens | What you do |
|---|---|---|
| **Hearth** | the building names the places under its chimneys; the hearth of your request goes there. One that is already *drawn* counts as the room's fire: none is added, seats look at it. A second hearth only where a second place is | give the hearth no `at` and no wall. A house without a chimney has none: the report says so. Then a stove, a brazier, or another house |
| **Windows** | nothing over 1.2 m and no fire before the glass; what is lower than the sill may stand there | in a room with much glass drop the tall shelf, or ask for a low one |
| **Posts** | solid; lanes and seats go round them | nothing. Many posts are a reason for fewer tables |
| **Floor** | the building's | choose furniture lighter or darker than it. Brown on the same brown is lost from above |

## The seat group

The sofa is the anchor and the rest are its `with`:

```json
{"id": "sofa", "role": "sofa", "strength": "must", "why": "the seat everyone sees first", "relations": {"faces": {"role": "low_cabinet", "gap_m": [1.2, 4.5]}},
 "with": [{"relation": "front", "role": "coffee_table", "gap_m": 0.43}, {"relation": "flank", "role": "armchair", "count": 2, "gap_m": 0.5},
          {"relation": "beside", "role": "side_table", "gap_m": 0.06}, {"relation": "under", "role": "rug"}]}
```

- `flank` puts the first two armchairs at the ends of the low table, facing in, the third across it. Armchairs as pieces of their own drift off: that is the usual reason for `seat_group`.
- The group looks at **one** thing: fire, cabinet, window or another seat. With a fireplace in the room it takes that; do not add a second focus.
- The rug is made to fit the group. Do not give it a size.
- A small room loses an armchair first, and says so. That is right: one sofa and one chair with a lane beat four seats without.
- In a large room the group stands on the floor with a lane round it, not along the walls. A second zone (a round table) balances it.

**Lamps.** A standing lamp belongs to a seat or a corner: `{"near": {"role": "armchair", "gap_m": [0.05, 0.45]}}`. One lamp a group is enough; a second goes to another zone. Table lamps come from the sets on
tops. Ceiling lights hang over a table, and hide with the roof: never let one carry the look.

## A yard in a site

```
lp build castle.json site
lp compose draft castle_yard yard.place.json --from site/scene.json --style castle_hall
lp compose solve yard.place.json --seed 3 --out d
lp compose scene d/yard.layout.json full/scene.json --into site/scene.json
```

- **Card:** `castle_yard` for a castle, `courtyard` for a house or a palace, `ruin_court` where nobody lives any more, `army_camp` or `travellers_camp` for tents.
- **Ways first.** The site gives the cart way from gate to hall and the foot ways to the wall stairs. They stay free.
- **Zones and stations.** A station is a corner with a job: water, stable, smith, stores, gate, fuel, garden, flowers, trees, drill, market, cook, horses, wagons. The site names zones for some; the solver finds
  free ground for the rest, in the order of the card. `lib/lowpoly/profiles/places/stations.json` says what stands in each, what it keeps near and far, and from what yard size it comes.
- **Fewer corners, not thinner ones.** Too full: `--density sparse`, or delete a whole station's pieces from the draft (they share its `zone`). One crate in each corner says nothing.
- The middle stays open. That is the plan, not a gap to fill.
- **Expect** `hidden_ground` over its limit in a walled yard: the near walls hide floor, and the engine fades or cuts them. Mend it only when your own things cause it. `repetition` of barrels in the stores is fair as well.
- A site without a `yard` block (built by an older version) is refused: build it again.

## The same yard, ruined

Ruin the **empty** site, then lay it out again:

```
lp ruin site/scene.json old --amount 0.6
lp compose draft castle_yard oldyard.place.json --from old/scene.json --style castle_hall
```

- The draft carries `state.ruin` from the walls. Then sacks and hay are gone, carts and sheds are wrecks, barrels have fallen, beds are overgrown, weeds stand at the foot of things. The report lists what the years took.
- Heaps of rubble are solids with their own ground. Made things get the wear and growth of the walls, broken stone the walls' own stone.
- `lp ruin` on a finished, furnished scene only ages the looks of its things. They all still stand where they stood: right for `--collapse 0`, wrong for a fallen castle.
- Indoors `state.ruin` does nothing. There use `lp compose disturb` with `--neglect`.
- Ground that the walls or heaps shut off by themselves is told, not judged.

## Known to be weak

The cafe gets a rustic ceiling light. Quay, farmyard and back lane have no stations yet and look sparse. Some roles are grey boxes, for example loom, pond, shrine, pavilion, small boat, curtained bed:
`lp compose shop` names them for your layout. A finished picture still needs your eye for clumps of equal brown.

# From a request to a finished place

Three requests as commands to copy. Work in a folder of your own, copy the files named there into it, and change them. You need no other page for a first result; open a skill when a line of the output or a picture asks for it.
The order is always: **build, let it fall, furnish, set on ground, look.** Look with every `scn scene`: open the picture before the next step.

| Step | Time on an ordinary PC |
|---|---|
| a house; a castle | 1 s; 15 s, and as much again to ruin it |
| a room; a castle court | 3 to 10 s; up to 2 minutes |
| pictures of a scene; of ground with `--with yes` | 20 to 40 s; 1 to 3 minutes: without `--with` while you move things |
| `lp scn check` | 10 to 70 s a building, a whole ruined castle 10 minutes: in the background |

## A furnished house

From `lowpoly-compose/examples/`: `living-room.build.json`, `living-room.place.json`.

```
lp build living-room.build.json living-room.scn.json --check
lp compose solve living-room.place.json --out .
lp compose check living-room.layout.json
lp compose scene living-room.layout.json in/scene.json --into living-room.scn.json
lp scn scene in/scene.json --out in
lp scn bundle in/scene.json in_bundle
```

- Another room: `lp compose places kitchen` finds the card, `lp compose draft <card> x.place.json --from living-room.scn.json` writes the request. Another floor: `--storey 1`.
- Read "gave up" at solving. A lost armchair means that the room is too small for these seats: from 8 by 6.4 m over all the group stays whole in `warm_retro`, `nordic_teak`, `nordic_pale` and `mission_oak`; the
  broad seats of `organic_modern`, `industrial_loft` and `grand_baroque` do not fit even in 9 by 6.6 m.
- **Five different ones:** the same six lines in a loop, one line of words for each. Let differ what one sees: size, wall, roof, the cloth of the sofa, the furniture style. The seed alone changes little.

```
n=0
while read size roof wall cloth style; do n=$((n+1)); mkdir -p v$n
  echo "{\"style\": \"mid_century\", \"build\": \"house\", \"size\": $size, \"seed\": $n, \"looks\": {\"wall\": \"$wall\"}, \"set\": {\"roof\": {\"type\": \"$roof\"}}}" > v$n/house.json
  sed "s/#a8762c/$cloth/; s/warm_retro/$style/" living-room.place.json > v$n/living-room.place.json
  lp build v$n/house.json v$n/living-room.scn.json
  lp compose solve v$n/living-room.place.json --seed $n --out v$n
  lp compose scene v$n/living-room.layout.json v$n/in/scene.json --into v$n/living-room.scn.json
done <<X
[8.0,6.4] flat render:stucco_cream #a8762c warm_retro
[9.0,6.6] gable cedar #9c5a35 nordic_teak
[8.4,6.6] flat limestone #6d7a45 mission_oak
[9.5,6.6] gable render:gypsum_white #3f6373 nordic_pale
[8.8,6.8] flat brick_buff #8c3f3a warm_retro
X
```

## A ruined castle on a hill

```json
{"site": "castle", "style": "stone_castle", "size": "l", "thick_m": 3.6, "seed": 1}
```

```
lp build castle.json sound
lp ruin sound/scene.json old --preset overgrown --collapse 0.75 --kept 0.3
lp compose draft ruin_court court.place.json --from old/scene.json
lp compose solve court.place.json --out .
lp compose check court.layout.json
lp compose scene court.layout.json full/scene.json --into old/scene.json
lp scn scene full/scene.json --out full
```

"could not stand" for one tower: another `thick_m` or seed. Ruin the empty castle, then furnish: a court laid out first would stand in the rubble. `ruin_court` is for a place nobody uses; people who still live there: `castle_yard`. Then the hill, below under "On the ground".

- **Five different ones:** seeds, `--collapse` 0.55 to 0.85, and what changes the outline: `size`, `thick_m`, `parts`, the style.

## A village green

From `lowpoly-scene/examples/`: `green-inn.build.json`, `green.ter.json`, `green-market.place.json`.

```
lp build green-inn.build.json green-inn.scn.json
lp ter validate green.ter.json
lp ter render green.ter.json --out ground
lp compose solve green-market.place.json --out .
lp compose check green-market.layout.json
lp compose scene green-market.layout.json market/scene.json
```

- The ground comes first: roads, pond, a `stand` for the inn. The place then says where it lies on it, `"space": {"ground": {"patch": "green.ter.json", "at": [6, 16]}}`: water and steep ground are kept free, and the things get the ground's height.
- **The patch's paths are not read.** Give each as rectangles in `keep_clear`, and a door where it crosses the place's edge.
- What must face the road is fixed by hand: `"at": [x, 0, z], "turn": 90`. The rest by relations.

## On the ground

A finished scene comes onto a patch thing by thing, each as a `stand`. `lowpoly-scene/examples/on_ground.py` writes them, moved by x and z metres:

```
python on_ground.py market/scene.json green.ter.json green-all.ter.json
python on_ground.py full/scene.json hill.ter.json hill-all.ter.json 48 40
lp ter validate green-all.ter.json
lp ter render green-all.ter.json --out look --with yes --at 18,27
lp ter check green-all.ter.json --out look
lp scn bundle green-all.ter.json bundle
```

- A place laid out with `space.ground`, such as the market, is already in the patch's metres: no move. A castle has its own middle at 0, 0: give the point of the patch where that shall lie.
- **Make room first**: a level at least 6 m larger than the scene's `size_m` on every side, and one empty `stand` of that size there (it must stay clear of cliffs and ramps), which keeps the ground flat and the trees out. The path leads to the gate, which looks to +Z, down the page.
- What lies on tables is left out, for a stand has no lift. In an engine nothing is lost: bundle the scene and the ground apart and put both at one origin; the scene's things carry their heights when it was laid out with `space.ground`.

`hill.ter.json` for the castle: two steps with a ramp each, a path that climbs them to the gate. Woods round it: a `scatter` rule, as in the example grounds of `lowpoly-terrain`.

```json
{"ter_version": 1, "name": "Castle Hill", "size_m": [96, 112], "seed": 3,
 "materials": {"turf": {"motif": "turf"}, "soil": {"motif": "soil"}, "rock": {"motif": "rock_face"}}, "layers": ["turf", "soil", "rock"],
 "levels": [{"id": "shoulder", "height_m": 4, "area": [[12, -8], [84, -8], [92, 12], [92, 72], [84, 88], [72, 96], [24, 96], [12, 88], [4, 72], [4, 12]]},
            {"id": "crown", "height_m": 8, "area": [[16, 4], [80, 4], [84, 8], [84, 76], [80, 80], [16, 80], [12, 76], [12, 8]]}],
 "ramps": [{"id": "low", "at": [36, 96]}, {"id": "high", "at": [52, 80]}],
 "paths": [{"id": "way", "layer": "soil", "width_m": 3, "points": [[28, 118], [36, 108], [36, 96], [40, 91], [50, 90], [52, 81], [51, 72], [50, 63]]}],
 "rolling": {"height_m": 0.25}, "stands": [{"id": "castle", "at": [48, 40], "size_m": [52, 62]}]}
```

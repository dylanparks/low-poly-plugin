# Four places to copy

Each is two small files: what to build, and what stands in it. The place file names the building it belongs to under `space.from`, so work in a folder of your own and keep the names.

| Example | Built from | Holds |
|---|---|---|
| living room | `living-room.build.json` | a small modern house: sofa group before the fire, a breakfast table at the window; every line of its request is short. Five variations of it: `lowpoly-scene/references/recipes.md` |
| cottage | `cottage.build.json` | one room for a family: hearth under the chimney, table, beds, water by the door |
| tavern | `tavern.build.json` | the ground floor of an inn of two storeys: casks and a board, long tables, round ones, a settle by the fire |
| castle court | `castle-court.build.json` | a small castle (41 by 50 m): well, stable, smith, stores, garden, each in a zone the site left for it |

```
lp build cottage.build.json cottage.scn.json                             # living room and tavern the same; the castle is a site, so its second name is a folder: castle-court
lp compose solve cottage.place.json --out .                              # writes cottage.layout.json
lp compose check cottage.layout.json                                     # no hard fault; the rest is advice
lp compose scene cottage.layout.json in/scene.json --into cottage.scn.json      # the roof is off; --hide none leaves it on
lp scn scene in/scene.json --out in                                      # then look
```

The castle: `--from`, `--into` and `space.from` name `castle-court/scene.json`. As a ruin, let it fall first and furnish it after, so that things stand where there is still ground:

```
lp ruin castle-court/scene.json old --amount 0.6
lp compose draft castle_yard old.place.json --from old/scene.json
lp compose solve old.place.json --out .
lp compose scene old.layout.json old-in/scene.json --into old/scene.json
```

To make one your own, change the build request first (`style`, `size`, `seed`), draft anew with `--from`, then edit the pieces: every one has a `why`.

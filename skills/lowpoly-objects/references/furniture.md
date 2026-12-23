# Customising furniture

`lp furnish --help` lists every word, `--parts` every part with one line, `--types` every thing, form and set. This page is how to use them well.

## A request, all in one

```json
{"furnish": "lounge_chair", "name": "reading-chair", "style": "warm_retro", "wood": "walnut", "fabric": "leather", "colour": "#7a3b2e",
 "parts": {"arm": "track", "leg": "blade"}, "seam": "piping", "buttons": [3, 1], "wear": 0.3, "seed": 5}
```

This shows the words, not good measure: padded arms, piping and buttons together go well over the budget. Two or three of these words make a piece your own.

- **`style`**: an id, a loose word, or the path of your own file. Without one you get the retro family.
- **`seed`** picks parts from the style's pool. Same seed, same parts for every type: that is what makes pieces match. A style with one part in each pool looks the same with every seed; vary it with `parts`.
- **`colour`, `accent`**: a name of the style or `"#rrggbb"`. The style's names are already dulled to sit together; a free colour at full strength will shout.
- **`fabric`, `wood`, `metal`**: a name of the style. A material object works too, `{"motif": "plain_weave", "tint": {"fabric": "#446677"}}`; motifs are the pictures `lp scn materials` draws. A cloth lends its own weave, so change cloth *or* colour first, not both.
- **`parts`**: leg, arm, back, seat, stretcher, top, head; `"none"` leaves one out. Any part fits any piece, but not every pair is pretty. Backs, crests and arms are the dear ones.
- **`seam`** `none`, `line`, `piping`; **`buttons`** `[across, up]`, two numbers. Both cost triangles and hardly show from the game camera: for a piece seen close.
- **`wear`**: fades the cloth, roughens the wood, sinks the cushions, makes boards uneven. From above it is mostly the fading.
- **Sizes** in metres: `seats`, `seat_h_m`, `seat_d_m`, `seat_w_m`, `lean_deg` for seats; `width_m`, `depth_m`, `height_m` for tables, cases, lamps, rugs; `shelves` for a shelf. Outside what a person can use is refused with the range.
- **`rows`** for a cabinet or a desk, from the top down: `[{"kind": "door", "h": 1.5, "cols": 2}, {"kind": "drawer", "cols": 3}]`. **`candles`**, how many; **`top`**, another wood for a table's top alone.
- **`look`** changes the style's thicknesses for this piece: `{"leg_m": 0.06}`, `{"light": "paper"}` for a lamp. The keys stand in the style files.

## Several pieces

| | |
|---|---|
| a named set | `{"furnish": "set", "set": "lounge", ...}`: lounge, dining, bedroom, study, loot, store |
| your own set | `"pieces": ["dining_table", {"furnish": "bench", "seats": 4}]` |
| unrelated pieces | a list of requests |

- The second argument is then a **folder**. What is said for the set goes to every piece that has the word; a piece may say its own.
- A style's own woods, cloths, metals and colours: `lp furnish --styles nordic_teak`. A word it has not is refused.
- Files are named after style and type, or by `name`, cleaned; a repeat gets -2.
- A set makes one of each. How many chairs stand at the table is the room's question.

## One model, many copies

The number of *files* costs work and memory, copies cost little. For a home, 6 to 9 made pieces are enough. Vary copies in the engine by tint (`fabric`, `wood`, `accent`...: the export lists the slots
and writes a mask picture for each) and by turning them; make a second model only when more than six equal ones stand in view. Never scale furniture.

## Your own style

A style is one file. Copy the nearest built one from `lib/lowpoly/profiles/furniture/` into the project, give it a new `name`, and name the file as `"style": "marsh_folk.json"`; the path counts from the request.

| Key | What to change |
|---|---|
| `woods`, `fabrics`, `metals`, `colours` | 2 to 4 names each, dull; `default` says which are taken unasked |
| `parts` | the pool for each fit: one or two that belong together. This decides the silhouette |
| `look` | `section`, `leg_m`, `board_m`, `splay_deg`, `corner_m`, `uneven_m`, `seam`, `light`, ... thicknesses and stance |
| `types` | where a type differs: its sizes, its own parts |
| `sits` | `chair` or `low` |
| `look.ornate` | true only if its parts are carved, twisted or lashed: it opens the larger budget |

Change `parts` and `look` before colours, or it stays the old style repainted. Then make the `lounge`, `dining` and `bedroom` sets, check each piece, and put them beside the style you started from.
Styles belong to the game's own project; add one to the plugin only if any game could use it.

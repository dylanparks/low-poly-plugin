# Files of the composer, format 1

Two files matter: `<name>.place.json`, the **request** (written by hand or by `lp compose draft`), and `<name>.layout.json`, the **layout** (written by `lp compose solve`, read by the check, the sheet and the export). A reader must accept keys that it doesn't know. A change that an old reader would misread raises the version.

## Axes and measures

Metres and degrees, y up, right-handed: the plugin's own axes, the same as in terrain.

- A place is a rectangle `size_m` = [W, D]. **The origin is its north-west corner; +X is east, +Z is south.** So `N` is the side z = 0, `S` is z = D, `W` is x = 0, `E` is x = W. The game camera at `heading_deg` 0 stands in the south and looks north, so x runs to the right in its picture and z comes nearer.
- `turn` is about +Y. A piece's front looks to (sin turn, cos turn): 0 = south (to the camera), 90 = east, 180 = north, 270 = west. Its own right-hand axis is (cos turn, -sin turn), written as [x, z].
- A piece's box: `size` = [width, depth, height], the width along its own right-hand axis, the depth along its front. `at` = [x, y, z] is the middle of the box in x and z and its **lowest** point in y.

## Layout

```json
{"layout_version": 1, "name": "ferry_tavern", "place": "tavern", "setting": "indoor", "style": "alehouse", "seed": 3,
 "space": {}, "people": {"number": 10, "wealth": 2}, "state": {"use": 0.5, "wear": 0.3, "neglect": 0, "event": null, "ruin": 0},
 "camera": {"pitch_deg": 50, "heading_deg": 0}, "limits": {}, "items": [], "ways": [], "gave_up": [], "stats": {}, "request": {}}
```

`request` is the whole request the layout came from, so `again` and `add` need no second file. `gave_up`: sentences about what was left out or made smaller. `stats` is for people; nothing may depend on it.

### `items`: every thing, small ones included, in one list

```json
{"id": "round1.stool2", "role": "stool", "asset": "oak_stool", "variant": 1, "state": "pulled", "at": [3.5, 0, 2.47], "turn": 300,
 "scale": 1, "tint": null, "size": [0.4, 0.4, 0.45], "group": "round1", "on": null, "mount": null, "detail": 0, "lock": false, "why": "easy to pull"}
```

| Key | Meaning |
|---|---|
| `id` | its own name, unique. A companion is `<group>.<role><n>`, a thing on a top `<host>/<role><n>` |
| `role` | what the place needs it for. For things that stand on the floor or hang: a key of `classes.json`. For things on tops: a key of `small` in `sets.json` |
| `asset` | name of the model that fills it, or null: still on the shopping list, drawn as a grey box |
| `variant` | the seed of the model, from 0 |
| `state` | null, or a word: `pulled`, `fallen`, `open`, `broken`, `burnt`, `empty`, `stacked` |
| `at`, `turn`, `size` | as above, for the thing **as it lies now**: a fallen stool's size is that of the lying stool. Sizes are after `scale` |
| `scale` | 1 for everything made; plants and rocks 0.8 to 1.25 |
| `tint` | null or `{slot: "#rrggbb"}` |
| `group` | the id of the anchor the thing belongs to; an anchor and a loose thing name themselves |
| `on` | the id of the thing it stands on, or null for the floor and for hung things |
| `mount` | null, `"wall"` or `"ceiling"`: it hangs, and `at[1]` is its lower edge. A wall thing has its back (local -Z) on the wall or on a solid; a ceiling thing has its top (`at[1]` + height) at `space.height_m` |
| `tip` | only when fallen: `"front"`, `"back"`, `"left"` or `"right"`, the side the thing fell to from its upright place; `turn` is still that of the upright thing |
| `surface_m` | only for a piece whose own boards carry things (a shelf, a bed, a real model): list of heights over its `at[1]` on which things may stand |
| `detail` | 0 to 1: an engine that must save drops the highest first |
| `lock` | true: no command moves it. A lock holds for the whole group |
| `why` | one short reason, never empty |

Support: a thing on a host has `at[1]` = host `at[1]` + one of the host item's `surface_m`, or, when the item has none, host `at[1]` + host height; and its outline lies inside the host's. A thing on the floor has `at[1]` = the ground's height under its middle: 0 when `space.ground` is null.

### `space`: always complete in a layout, no key left to guess

```json
{"size_m": [7, 5], "height_m": 2.8, "from": null, "origin": {"at": [0, 0, 0], "turn": 0},
 "doors": [{"id": "street", "wall": "S", "at_m": 5.4, "at": [5.4, 5], "turn": 180, "width_m": 1.1, "main": true, "landing_m": 1.0, "swing": "in", "hinge": "low"}],
 "windows": [{"id": "window1", "wall": "W", "at_m": 1.6, "at": [0, 1.6], "turn": 90, "width_m": 1.0, "sill_m": 1.0, "head_m": 2.0}],
 "solid": [{"id": "stair", "rect": [0, 0, 1, 2], "turn": 0, "height_m": 2.8}],
 "keep_clear": [[2, 2, 1, 1]], "ground": null}
```

- **Openings.** `at_m` is the x of the middle on `N` and `S`, the z of the middle on `W` and `E`. `at` = [x, z] says the same as a point, and `turn` is the heading **into** the place (`N` 0, `W` 90, `S` 180, `E` 270). An opening in the side of a solid has `wall: null` and only `at` and `turn`. Judge by `at` and `turn`. Outdoors a door is any way in, or the door of a house. Exactly one has `main: true`.
- **Door landing.** The floor before a door, `width_m` wide and `landing_m` deep, stays empty. `swing`: `"in"` (the leaf turns over that floor, so `landing_m` is at least the leaf's width), `"out"` or `null` (no leaf). `hinge`: `"low"` or `"high"`, the end with the smaller or larger x or z; `"both"`: two leaves.
- **Solids** are rectangles nobody walks through and nothing stands in: house fronts, ruined walls, chimney breasts, the missing corner of an L-shaped room. `rect` = [x, z, width, depth] from the corner with the smallest x and z, before `turn`, which is about the rectangle's middle.
- **`keep_clear`**: [x, z, width, depth], floor on which nothing solid may stand.
- **`hearths`** (from a building's own field of that name): `[{"id", "role": "hearth" | "floor_hearth", "at": [x, z], "turn", "width_m", "drawn"}]`; `at` is the middle of the hearth's back at floor height, under the flue. A hearth of the request goes there, a second one only when there is a second place; `drawn`: the building has its fireplace, the composer adds none, keeps 1 m before it free and lets seats face it. `null`: the building says nothing, `[]`: it has no chimney (said in `gave_up`).
- **`zones`** (outdoors): `[{"name", "rect": [x, z, width, depth], "turn"}]`, ground with a job. A piece whose `zone` is that name stays on it, its back to the zone's back (`turn`: the way out, `null` open all round); others keep off. A site's own zones (`yard.zones`, `use`) win; for the rest `compose_yard.set_out` finds ground. **`ways`**: the site's own ways, kept free.
- **`site`** (from a scene): `{"stone": material of the broken wall, "ruin", "wear", "growth"}`, 0 to 1, read from its buildings.
- **`origin`**: where the place's north-west corner lies in the world, and how the place is turned about it. Only the export uses it.
- **`ground`**: null = level. Else heights read from a terrain patch, in the place's own axes: `{"source": "glen.ter.json", "cell_m": 0.5, "height_m": [[...], ...], "no_walk": [[0, 1, ...], ...]}`. Rows run with +z, columns with +x, both from 0; the value [j][i] belongs to the point (i * cell_m, j * cell_m), and between points it is bilinear. `no_walk` 1: water, a cliff or too steep; a fence for people as for things. The two tables have the same shape.

### `limits`

`{"lane_m": 0.9, "pieces": 90, "forbid": ["sofa"], "loop": null, "lane_to": ["casks"], "year": null}`. `lane_m`: width of the way from the main door to every door and to the ids in `lane_to`. `pieces`: the most entries `items` may have. `loop`: `{"width_m": 3, "island_m2": 4}`: one can run round an island of that size on ground that wide; the solver keeps that ring clear round the largest free thing (give it `at` to say where the island is). `year`: the year the place belongs to; null = no judgement of period.

### `ways`: outdoors, where the ground is worn

`[{"id": "way1", "to": "well", "width_m": 1.8, "points": [[10, 20], [9.6, 14], ...]}]`, middle lines, [x, z]. Nothing solid stands within `width_m` / 2 of a line. Terrain paints them.

## Request

The keys of a layout that a person may set, plus what goes into the place. Only `compose_version`, `name`, `place` (or `pieces`) and `space.size_m` are needed; everything else has a default.

```json
{"compose_version": 1, "name": "ferry_tavern", "place": "tavern", "setting": "indoor", "style": "alehouse", "mix": [], "assets": ["../assets"],
 "space": {"size_m": [7, 5], "height_m": 2.8, "doors": [{"id": "street", "wall": "S", "at_m": 5.4, "width_m": 1.1, "main": true}], "windows": [], "solid": [], "keep_clear": []},
 "people": {"number": 10, "wealth": 2}, "density": "normal", "state": {"use": 0.5, "event": null}, "camera": {"pitch_deg": 50, "heading_deg": 0},
 "limits": {"lane_m": 0.9, "pieces": 90, "forbid": ["sofa"], "loop": null, "lane_to": ["casks"]},
 "pieces": [{"id": "casks", "role": "cask_rack", "relations": {"sees_door": true},
   "with": [{"relation": "ahead", "role": "serving_board", "gap_m": 0.85, "why": "the server stands between"}], "why": "drink is why people come"}],
 "fill": [{"role": "basket", "count": 1}], "tops": [{"set": "meal", "on": "trestle_table", "share": 1}], "hung": [{"role": "ceiling_light", "over": "trestle_table"}]}
```

- Without `pieces`, the place's card is used as `lp compose draft` would write it.
- `space.from`: a structure's `.scn.json` or species file; size, doors and windows are read from it. `space.ground` in a request: `{"patch": "glen.ter.json", "at": [x, z], "turn": 0}`, the place's north-west corner in the patch; the layout then holds the heights. It may also be the `scene.json` of a site (`lp build` or `lp ruin`): the court is then read from its `yard`, `{"rect", "doors", "solid"}`, walls, wall stairs and heaps of rubble as solids. In a building, chimneys, stoves and posts are solids too, and a pane down to the floor is a window, not a door.
- `space.storey` with `space.from`: which floor of the building, 0 the ground floor (left out: the ground floor, or the first with a room). The room's height ends under the floor above it. Of a hall with aisles the room is nave and aisles together, the arcade's piers are solids, and `space.low` holds the aisles, `[[x, z, width, depth]]`, where nothing hangs from the ceiling.
- Stairs and ladders of the building: the flight and the well of the one from below are solids with `"open": true` (nothing leans on them, nothing hangs on them), and their foot and head are doors with `"wall": null` and `"stair": "foot"` or `"head"`, so the way to them stays free. On an upper storey the stair's head is the main door. `space.above` names the nodes to hide to look into that storey; `lp compose scene` hides them unless `--hide` says otherwise.
- `size_m` and `doors` beside `from` are used when no room is found there (then the room is put round `room_at`, or the middle of the building). `size_m` alone must be the room's own.
- What is said is checked before anything is solved: an unknown key, a wrong kind of value, an `asset` no folder holds are refused, all at once. A `style` that does not exist is told in `gave_up`, with the one used instead. A key that begins with `_` is not looked at.
- A piece: `id role size asset variant tint home relations with strength (must, should, like) at_hint [x, z, radius] why`. `at` + `turn` fix it, as a lock does.
- `relations`: `near {role, gap_m [lo, hi]}`, `apart {role, gap_m}`, `faces {role}`, and `sees_door by_door far_door by_window on_view on_axis` as true. Patterns made by rule: `grid rows one_heading bays mirror`.
- `with`, companions that move with their anchor: `front ahead back beside around long under ranks`.

## Data beside this file

| File | Holds |
|---|---|
| `classes.json` | `{role: {kind, class, owner, size_m [w, d, h], home, use_space_m {side: depth}, tags [], may_stand_in [], not_before, not_after, surface_m, hang_m, furnish}}` |
| `sets.json` | `sets`: what lies on tops; `small`: `{role: {size_m, why}}` |
| `plants.json` | plain bushes, trees and herbs `lp compose scene` uses where no better plant is given |
| `events.json` | what an event takes away, leaves and changes |
| `rules.json` | densities, the words of relations, the numbers of the solver |
| `cards/<place>.json` | one card for each place |

`use_space_m`: floor one needs beside a thing in use. Sides `front back left right`; `side` = left **or** right is enough; `all` = any one side is enough. A seat at a table counts as the table's use on that side.
Tags: `seat`, `flat` (one walks over it), `soft` (one walks through it), `round`, `fades` (its crown is hidden when a person is behind it), `tall_ok`, `fire` (an open flame), `burns`, `wet`, `light`, `fixed` (part of the building).
`home`: `wall corner free axis edge any under`, and `hung` or `ceiling`: `hang_m` is the lower edge of a wall thing, and the room that must stay under a ceiling thing where people walk (`over_m`: over a table's top, when it hangs over one).

## Changes

- 1, first commit.
- 1, second commit: the item key `surface_m` was added (shelves carry things on their boards, not on their top); the class key of that name is only its default.
- 1, third commit, with the solver. `wish` was added to items without an asset: the size that was asked for, `[w, d, h]`; `size` is the box of the model that can be made for it. `camera.heading_deg` is now said exactly: the camera stands toward (sin h, cos h) from the middle, so 0 is in the south looking north, 90 in the east. A request piece may say `by_solid: true`: its back goes to a solid of the space rather than to the edge.
- After an event (`lp compose disturb`) `gave_up` says what the event took away, and `request.pieces` holds only what still stands; the tidy layout beside it keeps the whole request.
- 1, fourth commit: `space.from` also reads a site's `scene.json`; `lp compose scene` writes a layout as a scene, inside the building or site it came from.

## Yards: `stations.json`, and `state.ruin`

A card with `"stations": ["water", "stable", ...]` has corners with a job. `stations.json` says of each which zone names mean it, where it belongs (`wall`, `sun`, `middle`, `gate`, `edge`), its ground in a yard of middling size, what it keeps near and far, and its pieces with `count` [small, middling, large]. Stations take a share of the free ground (`share` by density), so the middle stays open; what finds no ground is told. The list's order is the order of choice; a name twice is two of them. `variants/` holds cards that are a kind of another place (`of`): `castle_yard` is a courtyard with a garrison.

`state.ruin` over 0.08, outdoors: `time` in `stations.json` says for each role from which ruin it is `gone`, `fallen` or `swap`ped (a cart for a wreck), and at which the share is full. `weeds` come up at the foot of things and walls. The last of a role that is a `must` stays. `lp compose scene` gives the made things the wear and the growth of the walls, and broken stone the walls' own stone.

`with` counts may be [small, middle, large] in a card, like `count`. `faces` takes `gap_m`, measured from the piece itself.

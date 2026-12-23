# The exported files, for whoever writes an importer

Plain glTF 2.0 with JSON beside it. Nothing here belongs to one engine. Metres, +Y up, right-handed, a front looks to +Z, quaternions x y z w, angles in degrees. A left-handed engine
negates x of positions and normals, turns each triangle's order round, and takes (x, -y, -z, w) of a quaternion.

| Command | Writes |
|---|---|
| `lp scn export <species.json> <dir>` | one plant, object or building: `<slug>_v00.gltf` ... , pictures, `<slug>.scn.json` |
| `lp ter export <x.ter.json> <dir>` | a patch of ground: `<name>.gltf`, `<name>.collide.gltf`, pictures, `<name>.ground.json`; with `--height yes` a height field |
| `lp scn bundle <scene, ground or species> <dir>` | all of a scene in one folder, each species once, and `<name>.bundle.json`: what stands where |
| `lp compose export <x.layout.json> <out.json>` | the furnishing of one place as a list, for a game with its own models |

**The least that works:** read the bundle; for each place load the glTF of its species and seed; set position, turn and scale; draw pictures with alpha test; add colliders from the marks. The rest is comfort.

## A plant or a simple object (`version` 1)

One mesh, one material, one picture. The sidecar has `texture` (picture, `cutoff`), `variants`, `instance` (ranges to scatter with), `camera`, `detail_min`, `sway`. [formats.md](formats.md) has the grown kind.

## An object of several materials, a building (`version` 2)

**Nodes** of each `<slug>_vNN.gltf`, from the root (named as the species) down:

| Node | What |
|---|---|
| `body` | what is always there |
| `hide.<name>` | may be taken away: `hide.roof`, `hide.upper` |
| `move.<name>` | a door, a lid, a drawer. Its origin is the pivot |
| `node.<name>` | any other named part, such as one that is hidden at first |
| `socket.<group>.NN` | an empty place for something else (a lamp, a window, a door): extras `group`, `index`, `scale`, and for openings `width_m`, `height_m`, `thick_m` |
| `collide.*`, `walk.NN` | what stops a body, what it stands on: below |
| `snap.*` | where pieces of a kit join |

Named nodes carry `extras`: `of` (the name to ask for), `hide`, `shown` (false: hidden at first), `move` (`turn`, `slide`, `spin`), `axis`, `range` [from, to] in degrees or metres, `state` (now), `motion.open_s` (seconds
for the whole way). A child is hidden with its parent. The levels of detail (`_lod1`, `_lod2`) have the same nodes: hide or move a name in **every** level, or a roof comes back when the camera draws away.

**`<slug>.scn.json`**

| Key | What |
|---|---|
| `slug`, `kind`, `class` | what it is |
| `files.sets` | the pictures of each set (summer, snow ...) |
| `materials.{name}` | `file`; `alpha` `opaque`, `mask` (with `cutoff`) or `blend` (clear glass: it should cast no shadow); `two_sided`, `roughness`, `tile_m`, `repeat`; `tints` and `tint_mask`: which slot may be recoloured and where; `height` |
| `bases[]` | for each shape: `box`, `nodes`, `sockets`, `marks`: the same as in the glTF, for tools that do not read extras |
| `variants[]` | `seed`, `files` {`lod0`, `lod1` ...}, `triangles`, `base` |
| `instance`, `camera`, `detail_min`, `sway` | how to scatter it, whether it stands before the camera, at which detail setting it is left out, how it moves in wind |

Vertex colour, where present, is shade: it multiplies the picture. No metal, no normal maps needed.

### Buildings

- **`storeys`**: `{"0": {"floor_m": 0.2, "node": null}, "1": {"floor_m": 3.05, "node": "upper"}, "2": {"node": "storey_2", ...}}`. Hiding a storey's `node` takes away that floor and all above it. `sides` {"N": "upper_n"}: round an
  open space one side can go alone. The roof is `roof`. Show the storey the figure is on: hide the node of the next one and `roof`.
- **`open`**: halls that go up through several storeys: `kind`, `rect` [x0, z0, x1, z1], `from_m`, `to_m`, `sky` (no roof).
- **`stairs`**: every way up: `kind` (`straight`, `quarter`, `half`, `spiral`, `ladder`), `outside`, `from` and `to` (storeys; null: the ground outside), `foot` and `head` (the middle of the first and last edge),
  `foot_turn` and `head_turn` (the way one walks there, going up: 0 to +Z, 90 to +X), `width_m`, `climbable` (false: a ladder, which needs a climbing action, or a broken flight), `well`, `node`. In a ruin each variant also has `broken_ways`:
  the names in `stairs` nobody climbs any more in that file. The top-level `climbable` is false if any variant lost that way.
- **Doors**: `move.door...` turns about its hinge; `socket.door.NN` stands in the opening with its size. A door's own leaf has no mark: give it a collider if a shut door should stop someone.
- **`hearths`**: where a fire goes. **`built`**: the request it was made from; `settings` in it, if any, are the view and scale it was made for. **`no_way_up`**: floors nobody is meant to reach.
- An older export may lack `storeys`, `open` and `stairs`: treat them as empty.

### What stops a body, what it stands on

Empty nodes, each with its place and turn:

| Mark | Shape |
|---|---|
| `collide.box.NN` | extras `size` [x, y, z], its middle at the node |
| `collide.cylinder.NN` | `size` [diameter, height, diameter], upright, its middle at the node |
| `collide.mesh.NN` | `points` [[x, y, z], ...] from the node, `triangles` [[a, b, c], ...] counter-clockwise from outside; `walk` true: one may stand on it |
| `walk.NN` with `polygon` | a flat floor at the node's height: `polygon` and `holes` as [x, z] in the **asset's** own space, not from the node |
| `walk.NN` without | a ramp or a stair: a sheet `size` (width, -, length) turned with the node. Walk on it, not on the steps |

A mark under a `hide` node goes with it. Only the finest level has marks. What stops a body may be crossed by eye and shot, as the game decides.

## A bundle

`bundle_version` 1, `kind` (`scene`, `ground`, `species`), `species` {key: path of its .scn.json}, and

- `places[]`: `id`, `species` (the key), `base`, `seed` (picks the variant), `pos`, `q`, `scale` (a number or [x, y, z]), `set`, `tint` {slot: "#rrggbb"}, `hide` [names], `state` {name: degrees or metres};
- `floor`: `picture`, `tile_m`, `size_m`, or null; `ground`: the `.ground.json`, or null (what grows on it is already in `places`);
- `collide`: {key: [marks]} for plain species (a trunk, a boulder), in the asset's metres before `scale`.

**Tint**, in display values: `light = brightness(picture) / brightness(slot.color)`, `colour = lerp(picture, light * wanted, mask)`, brightness .299 r + .587 g + .114 b. A material's `tints` gives each slot's `color` and its `channel` of the `tint_mask` picture: r, g, b, or all (mask 1 everywhere).

## A furnished place, `lp compose export`

`format` `lowpoly-placement`, version 1; `size_m`, `origin` (corner or middle); `things[]`: `id`, `asset`, `role`, `position`, `rotation` (quaternion) and `yaw`, `scale`, `variant`, `state`, `tint`, `parent` (what it stands on), `group` (what
moves together), `mount` (floor, wall, ceiling, on), `detail`, `fades`, `walkable`, `static`, `lock`, `box`; `ways`: the lines that stay free.

## Ground

`<name>.gltf`: nodes `ground.<column>_<row>` (pieces to cull) and `water.<id>`. `<name>.collide.gltf`: `collide` (all of it) and `walk` (what one can walk on). `<name>.ground.json`: `layers` (up to 4: `picture`, `height`, `tile_m`, `roughness`,
`weight` null, r, g, b), `blend`, `drift`, `noise`, `wet`, `size_m`, `origin_m`, `levels`, `ramps`, `paths`, `water`, `walk` (steepest slope, wading depth), `scatter`, `stands`, and `height` (a 16-bit little-endian file: `samples`, `step_m`, `low_m`, `high_m`).

**The blend.** `COLOR_0` r, g, b are the weights of layers 2, 3, 4 (0.5 on the line where a layer begins; data, no colour conversion), a is wetness. Layer i reads its pictures at `TEXCOORD_0 * 4 / tile_m`.
p is the position in world metres, `origin_m` added. In the values the pictures are stored in:

```
R = blend.ramp_m    s = blend.width_m / 2R    k = blend.wander_m / R    m = blend.height_m / R
N = noise picture at (p.x + .924 p.y, p.z + .383 p.y) / 16          its r, g, b belong to layers 2, 3, 4
colour = layer 1
for i = 2, 3, 4:   e = smoothstep(.5 - s, .5 + s, weight_i + k (N_i - .5) + m (height_i - .5));   colour = lerp(colour, layer_i, e)
colour *= 1 + drift.amount (2 D - 1)                                D = drift picture at p.xz / 64
colour *= lerp(1, .68, smoothstep(.4, .6, a + k (N.r - .5)))        the wet band by the water
```

`height_i` is .5 where a layer has no height picture. Turn display values into the engine's linear space only after this. The head of `lib/lowpoly/terrain.py` is the contract; `ter_render.py` draws exactly this and is the picture to compare with.

## Prove it

A port that grows plants itself is checked against `golden.json` (`tests/scn_port.py` is one). By eye, for the rest: a cottage with `roof` hidden near and far, its door half open, a figure on every floor of a building with `stairs`, a path that crosses a bank. The helpers under `engines/` are worked examples.

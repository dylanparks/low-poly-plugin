# Scenery formats

`lp scn schema` prints every key. This page says how the pieces fit together.

## Textures

`textures.regions` names rectangles of one atlas; each has a `motif` that `lib/lowpoly/scn_textures.py` draws, or `textures.file` is a finished RGBA picture laid out the
same way. `lp scn-textures <out>` writes every motif as a picture; look before choosing. The top of a region is the tip, the bottom the root.

| Frame | Motifs | For |
|---|---|---|
| radial (from above, hub in the middle) | `cluster` `cluster_round` `cluster_lobed` `cluster_narrow` (leaves on twigs), `skeleton` (bare), `whorl` `whorl_long` (spruce, pine), `tussock` (grass from above), `rosette`, `flowers`, `ivy`, `moss`, `litter`, `pebbles` | fans, flat cards, ground patches |
| spray (from the bottom middle) | `spray`, `bough`, `frond`, `palm`, `leaf`, `blades`, `reeds`, `bloom`, `twig`, `vine` (hang it by its foot) | strips, crosses, tufts |
| strip (u wraps, v repeats) | `bark` (furrows), `bark_plates` (pine), `bark_smooth` (birch, beech), `bark_fibre` (cedar), `palm_trunk`, `plank`, `stem` (does not repeat) | tubes, boxes |
| disc | `rings`, `cap`, `gills` | log ends, mushrooms |
| solid (repeats, but for the crystal) | `stone`, `stone_cracked`, `stone_layered`, `masonry`, `crystal` | hulls, shards, walls |

- **Args.** `MOTIFS[id]["args"]` lists each motif's own: `leaves` (how many: fewer is airier), `leaf` (its length as a share of the region), `boughs`, `fruit` (0 to 1), `petals`, `moss`
  (0 to 1, on every bark and stone), `spots`, `alpha` (crystal, with surface `blend`). A leaf never gets under 7 texels: a small region has fewer, not finer ones.
- **Palette.** Colours by name; `{"from": "autumn"}` takes a season or biome: `olive` (default), `green`, `jungle`, `swamp`, `desert`, `autumn`, `rust`, `dead` (most leaves gone), `snow`, `frost`, and
  `gem_red` `gem_gold` `gem_violet` `gem_ice`. Colours beside it win. Conifers want `green` or a bluer leaf; flowers take `petal` and `eye`.
- **Sets** are other pictures for the same meshes: `"sets": {"snow": {"palette": {"from": "snow"}, "flags": ["snow"]}}`. A set that names a season starts from it, not from the species' own palette.
- **Room.** A fan of five sides and more shows only a disc: radial motifs end within 0.43 of the width. Bark that repeats along a trunk (`tile_m`) needs the atlas' full height.
- **Size.** Give the leaves most of the atlas. Under 48 px a motif is only a blot of the right colours; bark needs 32 px round.

## The export folder

| File | What |
|---|---|
| `<name>_v00.gltf` ... | baked instances: one mesh, one material, unposed, the pivot on the ground. `_lod1`, `_lod2` where groups have `lod_drop` |
| `<name>.png`, `<name>_<set>.png` | the shared picture and its other sets |
| `<name>.trunk.gltf` | the bases as nodes `base.<id>`, their sockets as empty children `socket.<group>.<NN>` (+Y the growth, +Z the upper side) |
| `<name>.parts.gltf` | the parts as nodes `part.<id>`, each at its pivot, growing along +Y |
| `<name>.scn.json` | the sidecar: sockets, groups in their order, ranges, fade, detail, sway, texture settings, variants |
| `golden.json` | for five seeds: every placement, bounds, counts, the sum of the normals. A port that matches these is right |

Two ways to use it. **Baked:** import the variants as prefabs and scatter them with the ranges in `instance` (yaw, scale, lean); enough for most scenes, and it instances well.
**Grown:** port the contract in `scenery.py` (one screen of code; `tests/scn_port.py` is one written from the text), grow at edit time from trunk, parts and sidecar, and save one merged mesh.

## What the engine must do

- **Material:** alpha test at `texture.cutoff`, no blending (crystals with surface `blend` excepted); both sides drawn; back faces shaded with the normal as stored, not flipped.
- **Texture:** repeat, mipmaps on, coverage kept across mips, or distant trees go bald.
- **Fade** (`camera.blocks_camera`): the whole object to `fade_alpha` of 255 in `fade_time_s` when it stands between camera and player, by an ordered dither in the same alpha-tested pass; its shadow stays.
- **Detail:** left out under `detail_min`. **Sway:** contract 6, phase per instance.
- **Axes:** glTF is right-handed. A left-handed engine negates x; its glTF importer does this for the meshes, a port must do it for the sidecar's sockets.
- **glTF extras** (`lowpoly.scenery`): name, kind, seed, base, camera, detail and sway, so a variant alone still says what it is.

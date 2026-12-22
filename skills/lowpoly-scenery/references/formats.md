# Scenery formats

`lp scn schema` prints every key. This page says how the pieces fit together.

## Textures

`textures.regions` names rectangles of one atlas; each has a `motif` that `lib/lowpoly/scn_textures.py` draws (its `MOTIFS`: `cluster`, `whorl`, `spray`, `frond`, `leaf`,
`blades`, `litter`, `bark`, `rings`, `plank`, `stone`, `crystal`, `cap`, `gills`, `stem`), or `textures.file` is a finished RGBA picture laid out the same way.
`palette` recolours by name; `sets` are other pictures for the same meshes (autumn, snow, dead). Top of a region is the tip, bottom the root. A fan of five sides and more shows a
disc: keep the motif within 0.40 of the width from the middle. A bark region that repeats along a trunk (`tile_m`) needs the atlas' full height.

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

# Formats, for plants, objects, buildings and ground

`lp scn schema` prints every key of a species, `lp ter schema` of a ground. This page says how the pieces fit together. **Into Unity** is below, once for all kinds of asset.

## Textures

`textures.regions` names rectangles of one atlas; each has a `motif` that `lib/lowpoly/scn_textures.py` draws, or `textures.file` is a finished RGBA picture laid out the
same way. `lp scn-textures <out>` writes every motif as a picture; look before choosing. The top of a region is the tip, the bottom the root.

| Frame | Motifs | For |
|---|---|---|
| radial (from above, hub in the middle) | `leaf_pad` and `leaf_pad_lobed` (a loose round of leaves whose edge thins out along small twigs, `fringe` of them: a solid edge reads as a hard line, so the leafy core fills only two thirds of the picture; `twigs` of them show between the leaves. Add a few bare `twig` cards (2 triangles each) on the inner two thirds of the limbs, short enough to stay inside the crown: they break up the leaves, but one that sticks out of the top reads as dead; `light` .72 for a clump's top card, .36 for an under card; a clump is three strips with `fold` `corner`, 27 degrees (flatter ones show as straight lines from the side), centred on one point, 90 to 140 degrees apart, its radius a third of the limb; fans of leaves look like thatch, long arching cards like palms), `cluster` `cluster_round` `cluster_lobed` `cluster_narrow` (leaves on twigs), `skeleton` (bare), `whorl` `whorl_long` (spruce, pine), `tussock` (grass from above), `rosette`, `flowers`, `lily_pad` and `lily` (water lilies), `ivy`, `moss`, `litter`, `pebbles`, `roots` | fans, flat cards, `skirt`, `patch` |
| corner (from the bottom left to the top right) | `sprig` (oval leaves), `sprig_lobed` (oak), `sprig_narrow` (willow, olive), `sprig_bloom`, `sprig_full` and `sprig_full_lobed` (a leafy branch end several twigs deep, for full crowns; `hang` for drooping leaves), `needles_dense` (thick evergreen: a solid middle, thin sprigs of uneven length past it, `fringe` of them, and some wood between the boughs, `twigs`), `needles` | strips with `fold` `kite`: the rich look's leaf card (a fold over 25 degrees shows its crease as a straight line from above) |
| spray (from the bottom middle) | `spray`, `bough`, `frond`, `palm`, `leaf`, `blades`, `seedgrass` (both: `fine` under 1 for thinner blades), `reeds`, `bloom`, `twig`, `vine` (hang it by its foot) | strips, crosses, tufts |
| strip (u wraps, v repeats) | `bark` (furrows), `bark_plates` (pine), `bark_smooth` (birch, beech), `bark_fibre` (cedar), `palm_trunk`, `plank`, `stem` (does not repeat), `hollow` (inside a log) | tubes, boxes |
| disc | `rings`, `cap`, `gills` (the last two torn at the rim) | log ends, mushrooms |
| solid (repeats, but for the crystal) | `stone`, `stone_cracked`, `stone_layered`, `masonry`, `crystal` | hulls, shards, walls |

- **Args.** `MOTIFS[id]["args"]` lists each motif's own: `leaves` (how many: fewer is airier), `leaf` (its length as a share of the region), `boughs`, `fruit` (0 to 1), `petals`, `moss`
  (0 to 1, on every bark and stone), `spots`, `alpha` (crystal, with surface `blend`). A leaf never gets under 7 texels: a small region has fewer, not finer ones.
- **Palette.** Colours by name; `{"from": "autumn"}` takes a season or biome: `olive` (default), `green`, `jungle`, `swamp`, `desert`, `autumn`, `rust`, `dead` (most leaves gone), `snow`, `frost`, and
  `gem_red` `gem_gold` `gem_violet` `gem_ice`. Colours beside it win. Conifers want `green` or a bluer leaf; flowers take `petal` and `eye`.
- **One region's own look.** `palette` and `seed` inside a region: brown roots under a green crown, a second plank that is not the first.
- **Gutter.** The space between cut-out regions is filled with their edge colour and stays clear, so mipmaps do not bleed; solids are carried on a few pixels. Leave 4 px and more.
- **Sets** are other pictures for the same meshes: `"sets": {"snow": {"palette": {"from": "snow"}, "flags": ["snow"]}}`. A set that names a season starts from it, not from the species' own palette.
- **Room.** A fan of five sides and more shows only a disc: radial motifs end within 0.43 of the width. Bark that repeats along a trunk (`tile_m`) needs the atlas' full height.
- **Size.** Give the leaves most of the atlas. Under 48 px a motif is only a blot of the right colours; bark needs 32 px round.

## The export folder

| File | What |
|---|---|
| `<name>_v00.gltf` ... | baked instances, one for each of the species' kept `varieties` (else seeds 0 to `variants` - 1): one mesh, one material, unposed, the pivot on the ground. `_lod1`, `_lod2` where groups have `lod_drop` |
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
- **No sparkles:** with multisampling on, interpolate world position, normal, colour and fade as `centroid`. A blade seen edge-on is otherwise shaded from a point outside its own triangle: now and then one pixel
  comes out far too bright, and bloom makes it glow. In one test 118 sparkles in 360 still frames became 0, at no cost. A graph editor may not offer it: then in the shader's code.
- **Fade:** see below.
- **Detail:** left out under `detail_min`. **Sway:** contract 6, phase per instance.
- **Axes:** glTF is right-handed. A left-handed engine negates x; its glTF importer does this for the meshes, a port must do it for the sidecar's sockets.
- **glTF extras** (`lowpoly.scenery`): name, kind, seed, base, camera, detail and sway, so a variant alone still says what it is.

## Into Unity

The same way for a plant, an object, a building, a furnished place, a whole site or a patch of ground:

1. Check it: `lp scn check`, `lp ter check` or `lp compose check`.
2. `lp scn bundle <scene.json | ground.ter.json | species.json> <out dir>`: everything in one folder, each species once, with a list of what stands where.
3. Copy the plugin's `unity/` folder into the project once, and the bundle under `Assets/`. Right-click its `.bundle.json`: Lowpoly > Import.

`unity/README.md` has the rest: versions, the calls that hide a roof, open a door, tint or fade a copy, and the limits. It needs no glTF package and sets up textures, materials, levels of detail, colliders and
walk surfaces itself. Importing again updates the same assets. The folders of `lp scn export` and `lp ter export` import too.

Yours to do in the project: the test whether something hides the player (then `Yield(true)`, next section), moving water, light and fog, a nav mesh from the walk surfaces, the change to a far version
(`"detail": "far"` of a building, a second folder), and for hundreds of copies batching: never one object a leaf or a blade.

**Without that importer** (another engine, HDRP, another glTF importer), these go wrong most often:

- Texture: alpha from input, **Preserve Coverage** at the cutoff, wrap Repeat, no low-colour block format (BC7 or none). Alpha is not transparency.
- Material: one a picture, alpha clipping, both faces for cut-outs, no metallic, smoothness near 0. In a shader graph do not flip the normal by *Is Front Face*, or the undersides of level cards turn black. Vertex colour, where present, multiplies the base colour.
- A trunk collider, never the crown's. Leave out a detail level that saves under 15% (`scn.lod`). Pictures of far trees on single cards paid only under a tenth of the screen's height.
- Scatter by `instance`: any yaw, `scale` in its whole range, a lean on `lean_share` of the copies, 6 variants or more on one material.
- Baked variants are enough for most scenes; a variety's own shapes exist only baked (`variants[].variety` is its number). Growing at edit time needs a port of the contract in `scenery.py`, checked against `golden.json`.

A static model made with other tools is measured by `lp scn metrics <model.gltf>`; its spec says `{"body_plan": "scenery", "kind": "building"}`, or `lp check` judges it as a creature.

## The near-camera fade

A camera above and behind the player looks through crowns. What has `camera.blocks_camera` gives way: all of the object, evenly, never a round hole.

- **When.** Each frame, or ten times a second, cast from the camera to the player's chest (a sphere of about 0.5 m) against a layer of loose capsules round trunk and crown, triggers only. Hit: the object's
  target is `fade_alpha` / 255 (a tree about 0.25, a bush about 0.65). Not hit: 1. Move toward the target so that the whole way takes `fade_time_s` (0.3 s); wait 0.1 to 0.2 s before it comes back, or it flickers when the player walks along a hedge.
- **How.** Not by blending: sorting breaks and shadows go. Dither in the same alpha-tested pass: after the clip for the leaf, `clip(fade - threshold(pixel))`, the threshold from a 4 x 4 ordered (Bayer)
  pattern in screen space. In Shader Graph: the *Dither* node on Screen Position, compared with a per-instance `_Fade`. Depth stays right, the pass stays opaque.
- **Shadow.** The shadow pass ignores `_Fade`: the light in the clearing must not jump.
- **Per instance.** `_Fade` goes in an instanced property (MaterialPropertyBlock, or the instance buffer), not in the shared material. With the SRP Batcher, prefer a renderer's own user value or a few instances swapped to a fading material.
- **LOD.** The same dither, with the pattern turned over, crossfades two levels. **Temporal anti-aliasing** smooths the dither to a veil; without it the pattern shows, which suits the look.

`lp scn render` draws the fade as a sheet, `lp scn view` shows it live as the figure walks behind. `LowpolyPiece` in `unity/` does the dither and the timing; the cast from the camera is the game's.

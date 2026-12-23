# Engine test helpers

Optional. A helper brings exported assets into one engine, to look at them there and to walk through them. The plugin itself never needs one: nothing in `lib/` or in the core's tests uses this folder, and the exports are plain
glTF, PNG and JSON for any engine or for your own importer.

| Folder | Engine | State |
|---|---|---|
| [unity/](unity/README.md) | Unity 6, URP | tried, the only one so far |

## What a helper does

1. Reads a bundle (`lp scn bundle`), or the folder of `lp scn export` or `lp ter export`. [export-files.md](../skills/lowpoly-scenery/references/export-files.md) describes every file.
2. Makes the engine's own assets: meshes, levels of detail, materials with alpha test and tint, the blend of ground, colliders, walk surfaces, named empty nodes for sockets.
3. Offers three things on each copy, on every level of detail: show or hide a named part, open a door part of the way or all of it, tint.
4. Updates the same assets when it is run again.

**What it does not do:** decide. When a building gives way to a camera, which storey is shown, who may open a door, how a figure climbs: those are rules of a game, and belong in the game.

## Another engine

Make `engines/<name>/` with a README (version tried, steps, limits) and the code. Begin with a cottage, by the list under "Prove it" of export-files.md; then a building of two storeys, a furnished room, ground with a path and water. Say in the
table above what was tried and what was not. No dependency may reach back into `lib/`.

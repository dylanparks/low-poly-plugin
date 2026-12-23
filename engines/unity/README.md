# Unity (URP)

An importer and a small component, to try assets in a real engine. Tested with Unity 6000.3 and URP 17.3; HDRP and the built-in pipeline are not tried. Needs no glTF package.

1. Copy this folder into the project, for example to `Assets/Lowpoly`.
2. Write a bundle, everything of a scene, a patch of ground or a species in one folder: `python lib/lowpoly/tools/scn_bundle.py <scene.json | ground.ter.json | species.json> <out dir>`. Copy the folder under `Assets`. A folder of `lp scn export` or `lp ter export` works too.
3. Right-click its `.bundle.json`, `.scn.json` or `.ground.json`: Lowpoly > Import. In code: `Lowpoly.LowpolyImport.Bundle(path)`, `.Species(path, set)`, `.Ground(path)`.

What comes in: a prefab for each variant in `Prefabs/` beside the file (levels of detail as a LODGroup), one asset of meshes, a material for each picture. `collide.box`, `collide.cylinder` and `collide.mesh` (the rubble and the broken floors of a ruin) become colliders, `walk` a thin floor or ramp, sockets and snaps empty transforms with their names. Importing again updates the same assets. x is turned round (glTF is right-handed), so a front stays +Z.

`LowpolyPiece` sits on each prefab. A call reaches every level of detail:

    piece.Show("roof", false);              // hide a node
    piece.Open("door");                     // move it to its far end, in its own time; Open("door", false) closes it
    piece.Set("door", 40);                  // degrees, metres for a slide
    piece.Tint("fabric", colour);           // this copy alone, through a property block; ClearTint

When to hide, open or fade something is the game's rule, so nothing here decides it. For Unity's own glTF importers or a shader graph: alpha from input, Preserve Coverage at the cutoff, alpha clipping, and no flip of the normal by *Is Front Face*.

**Materials.** The importer makes one a picture and species, so a furnished castle came to 88, a tavern room to 38 (measured). The SRP batcher takes most of the cost. To have fewer: let species share a `library` of materials and point their prefabs at one asset; pack the small pictures of a room's furniture into one atlas; mark what never moves static.

Limits: three tint slots a material. A copy that is tinted leaves the SRP batcher while it is. Clear glass casts no shadow. A moving leaf has no collider of its own. The ground is lit without lightmaps. A kit in its hundreds of pieces is one renderer a piece: combine what never moves (static batching) before shipping.
The formulas of tint and ground run in display values as the preview's do. Measured in a linear project; a gamma project has its branch, not tried.

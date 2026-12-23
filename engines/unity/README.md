# Into Unity (URP)

Tested with Unity 6000.3 and URP 17.3. Needs no glTF package.

1. Copy this folder into the project, for example to `Assets/Lowpoly`.
2. Write a bundle, everything of a scene, a patch of ground or a species in one folder: `python lib/lowpoly/tools/scn_bundle.py <scene.json | ground.ter.json | species.json> <out dir>`. Copy the folder under `Assets`. A folder of `lp scn export` or `lp ter export` works too.
3. Right-click its `.bundle.json`, `.scn.json` or `.ground.json`: Lowpoly > Import. In code: `Lowpoly.LowpolyImport.Bundle(path)`, `.Species(path, set)`, `.Ground(path)`.

What comes in: a prefab for each variant in `Prefabs/` beside the file (levels of detail as a LODGroup), one asset of meshes, a material for each picture. `collide.box` and `collide.cylinder` become colliders, `walk` a thin floor or ramp, sockets and snaps empty transforms with their names. Importing again updates the same assets. x is turned round (glTF is right-handed), so a front stays +Z.

`LowpolyPiece` sits on each prefab:

    piece.Show("roof", false);              // hide a node
    piece.Open("door");                     // move it to its far end, in its own time; Open("door", false) closes it
    piece.Set("door", 40);                  // degrees, metres for a slide
    piece.Tint("fabric", colour);           // this copy alone, through a property block; ClearTint
    piece.Yield(true);                      // it hides the player: fade to its own alpha, and back with false

Limits: three tint slots a material. A copy that is tinted or fading leaves the SRP batcher while it is. A moving leaf has no collider of its own. The ground is lit without lightmaps. A kit in its hundreds of pieces is one renderer a piece: combine what never moves (static batching) before shipping.
The formulas of tint and ground run in display values as the preview's do. Measured in a linear project; a gamma project has its branch, not tried.

---
name: lowpoly-scene
description: Plan a whole low-poly scene, map area, level, biome or diorama, or a picture that holds several kinds of thing at once (a hut, trees, a pond, a creature, fog). Use first when asked to recreate a concept picture as game assets, to build or dress a map, to generate many areas from a game's rules, or when it is unclear which skill something belongs to. It splits the request, sends each part to its owner, and fixes scale, camera, light, palette and budgets once.
---

# Low-poly scenes: from a request to assets

Read this once at the start. Then open **one** other skill at a time, for the asset in hand. A scene needs no skill in full up front.

Numbers marked * are working judgement, not measurements: start there, look, and change them when the picture says so.

## 1. Decide once, for every asset

Write these ten lines in the scene's notes before any asset. Ask the user only for what neither the request nor the picture answers **and** what would change the work;
otherwise choose, and say what you chose.

1. **Scale:** metres. A 1.8 m figure stands in every view. Read sizes in a picture off a human figure, a door or a step (an ogre is not 1.8 m), and state the guess.
2. **Camera:** the game's, not the picture's. A concept picture is often at eye level; most games of this look see from above, 10 to 20 m away. Budgets and checks assume that.
   If the game really has the picture's camera (leaves at arm's length), say so: the few nearest assets then go to the top of their kind's range, never past it, with twice the pixels*.
3. **Style:** scenery `rich` or `classic`, one for the whole scene.
4. **Light:** one sun direction, and what the engine lights. Textures carry only soft shade from above (lighter tops, dark undersides and joins), never the picture's sun.
5. **Palette:** 5 to 8 colours taken from the picture, dulled into the kinds' ranges. One accent, kept for what the player should look at.
6. **Pixels a metre:** foliage about 150, solids 90 and up (`rich`), buildings and ground 64; neighbours within a factor of about two.
7. **Densities:** what is a landmark (one, two at most), what is a mass (tens), what is filler (hundreds).
8. **What blocks** the player and what fades before the camera.
9. **Names:** each piece its own; the arrangement is yours, never one from an existing game.
10. **The engine** and its units.

**A picture as the reference.** The user's picture decides look, silhouette and proportions. It shows one side: invent the others and list what you invented; do not stop to ask for
more views of a plant, a rock or a hut. A modern render is translated, not copied: keep the outline, the big colour areas and one or two marks; soft fur, blur, light through leaves and fine
surface become paint. Only a creature or a person the camera comes near still
needs real anatomy references: for them the picture gives the look and the outline, the anatomy gives joints and lengths.

## 2. Who owns what

| Thing | Owner | Notes |
|---|---|---|
| tree, bush, fern, grass, reeds, flowers, lily pads, mushroom, single rock, crystal, log, stump | `lowpoly-scenery` | a species each; one species and `lp scn vary` for many of a kind |
| furniture, barrel, chest, cart, sign, fence, lamp, tool, weapon, pot, one loose object | `lowpoly-objects` | `lp furnish`; a flame on it: effects |
| a lid, wheel or door that turns | the object's owner | a node with its pivot on the hinge, moved by the engine: no rig, no core |
| hut, house, tower, castle, camp, street, bridge, ruin, a modular kit | `lowpoly-structures` | `lp build`, `lp ruin`, `lp scn kit` |
| ground, slope, cliff, path, bank; the surface of a pond, stream or sea; a waterfall | `lowpoly-terrain` | `lp ter`; spray, foam and drips: `lowpoly-effects` |
| what belongs in one room, yard, garden or street, and where | `lowpoly-compose` | `lp compose`, one brief a place |
| animal, creature | `lowpoly-core`, then `lowpoly-animals` | the only case, with the next row, that needs core |
| person, humanoid (ogre, goblin, a walking skeleton), and all they wear or hold | `lowpoly-core`, then `lowpoly-characters` | clothes and gear are layers: `lowpoly-characters/references/outfits-and-layers.md`. A small far figure: that skill's §2, "In the background", whose shortcuts win |
| spell, fire, smoke, sparks, dust, rain, snow, low mist, falling leaves, drifting motes | `lowpoly-effects` | data, not meshes |
| glow of an object (a lamp, a rune, a glowing cap) | the object's owner | a bright region of its texture. Our tools write one lit material: making that region glow is a step in the engine (say so). A halo or flicker round it is an effect |
| distance fog, sun, sky, lamps' light | here, §5 | engine settings, not assets |
| a wing, horn or skull used as decoration | `lowpoly-objects` | read only that part's section in the animal skill |

**Do not read** core, its references or the animal skill for anything that has no skeleton (the last row aside): their reference set, temperament, one closed skin, mirrored half, rig and gates are for living things.
**Conflicts:** the owner's own rule wins for its asset. The scene's ten lines choose among what an owner allows. No scene decision raises a triangle limit: the
ranges `lp` checks are the ceiling. A warning that comes from what the thing is (a lily pad lower than any plant) is answered in the report, not built away.

## 3. The order

1. **List** what is there, in a table: thing, owner, landmark / mass / filler, how many, size in metres, triangles each, what it reuses. Merge ruthlessly: three rocks, two or three trees, one
   bush, one fern, one grass and one flower with seeded varieties fill most pictures. Show the list before building if the user is there.
2. **Ground first, bare:** levels, way and water (`lp ter render`), with a `stand` where the landmark goes. Fix the composition now; it costs nothing.
3. **Landmark next**, for it sets palette and detail. Then the places round it, masses, filler, creatures beside them, effects last.
4. **After each asset** put it on that ground beside the figure and its neighbours. An asset that passes its checks can still be wrong here: too bright, too crisp, too big.
5. **Light and fog** when half the assets are in, then the effects.

**Budget for what is on screen**, not per asset: about 100,000 to 300,000 triangles* at once on a current PC is far from the limit, so the style, not the hardware, keeps pieces small. What costs is
the number of different materials: one atlas a species, one species reused. The landmark may use the top of its kind's range, common pieces the middle, filler the bottom.

**Placing.** A room, yard, garden, street or camp goes to `lowpoly-compose`. Wild ground: the terrain's scatter rules, then by hand touching clumps of one big, two or three middling and several small, small things at the feet of big ones, the open left open. Every copy rolls yaw, size, lean and tint. In a picture with depth: full assets near, the same in fog behind.

## 4. How the parts come together

All makers write the same kind of file (a species), so they stand in one another. Two chains, both run as written:

```
# a hut in a glen: the stand in glen.ter.json names hut.species.json as its "species"
# hut.json: {"style": "wattle_cottage", "build": "house", "size": "s", "seed": 2}
lp build hut.json hut.species.json
lp ter render glen.ter.json --with yes
lp scn bundle glen.ter.json glen_bundle

# a castle with a yard that is lived in
# keep.json: {"site": "castle", "style": "stone_castle", "seed": 1, "name": "Corrow Hold"}
lp build keep.json site
lp compose draft castle_yard yard.place.json --from site/scene.json
lp compose solve yard.place.json --out .
lp compose scene yard.layout.json full/scene.json --into site/scene.json
lp scn scene full/scene.json --out full
lp scn bundle full/scene.json full_bundle
```

An old or broken one: `lp ruin site/scene.json old --amount 0.5` before the yard is drafted. A room the same way, from one building's file. **Not joined by the tools yet:** a whole site or composed place on a
terrain patch. Export both, put them together in the engine, on a `stand` of the site's size.

**Many areas from a game's rules.** Every request is JSON with a `seed`, and the same request gives the same result. So the rules (sizes, lanes, what stands beside a way, what each kind of area holds) belong in the **game's own project**, as a script that writes
requests: `lp build` (style, size, storeys), `lp compose` (`space`, `people`, `limits`), `lp ter` (levels, paths, scatter). Keep a result only when its check exits 0, and look at every tenth. This is generation while the game is made, not while it runs: the engine
gets finished pieces and placements.

## 5. Light and fog

One sun with shadows, a sky fill of another hue, no black shade. Distance fog in the sky's colour is the engine's, never particles: none at the player, full at the world's edge. A misty picture starts it
nearer, so that it veils the landmark by a fifth or so. Low haze over water is an effect of layer kind `mist`, many faint sprites. Shafts of light are 2 to 5 fixed, very faint cards. Check a dull asset under this light before repainting it.

## 6. Before calling the scene done

- [ ] Every line of the list has an asset, a reuse or a stated omission; what was invented is listed.
- [ ] From the game camera: the landmark is seen first, paths read, no filler as bright as a creature.
- [ ] No two neighbours look like copies; nothing floats or ends in the air; no hard line where things meet the ground.
- [ ] Each asset passed its owner's checks, or the report says why not. What was only judged by eye is named as such.

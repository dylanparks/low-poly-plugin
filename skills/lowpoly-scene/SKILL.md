---
name: lowpoly-scene
description: Plan a whole low-poly scene, map area or environment, or a request or picture that holds several kinds of thing at once (a hut, trees, a pond, a creature, fog), in the style of late-90s/early-2000s RPGs. Use first when asked to recreate a scene or concept picture as game assets, to build a level, biome or diorama, to dress a map, for any single hut, tower, wall or ruin, for terrain, ponds, rivers and waterfalls, or when it is unclear which low-poly skill fog, light or a glowing object belongs to. It splits the request into assets, sends each to the one skill that owns it, fixes scale, camera, light, palette and budgets once for all, and says what not to read. For one plant, rock, prop, creature, person or effect go straight to its own skill.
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
6. **Pixels a metre:** foliage about 150, solids 90 and up (`rich`), a building or the ground 40 to 60 and up; neighbours within a factor of about two.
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
| tree, bush, fern, grass, reeds, flowers, lily pads, mushroom, rock, cliff, crystal, log, stump | `lowpoly-scenery` | a species each; one species and `lp scn vary` for many of a kind |
| fence, sign, cart, barrel, chest, torch, lamp, poles, rope, one loose object | `lowpoly-objects` | repeated pieces inside one mesh; a flame on it: effects |
| a lid, wheel or door that turns | the object's owner | a second rigid piece, its pivot on the hinge or axle, turned by the engine: no rig, no core |
| hut, house, tower, castle, bridge, ruin, a modular kit | `lowpoly-structures` | its small parts are objects |
| ground, slope, cliff, bank, path, water's edge | `lowpoly-terrain` | |
| water's surface: pond, river, swamp, a falling sheet | here, §4 | its spray, foam, drips and ripples: `lowpoly-effects` |
| animal, creature | `lowpoly-core`, then `lowpoly-animals` | the only case, with the next row, that needs core |
| person, humanoid (ogre, goblin, a walking skeleton), and all they wear or hold | `lowpoly-core`, then `lowpoly-characters` | clothes and gear are layers: `lowpoly-characters/references/outfits-and-layers.md`. A small far figure: that skill's §2, "In the background", whose shortcuts win |
| spell, fire, smoke, sparks, dust, rain, snow, low mist, falling leaves, drifting motes | `lowpoly-effects` | data, not meshes |
| glow of an object (a lamp, a rune, a glowing cap) | the object's owner | a bright region of its texture. Our tools write one lit material: making that region glow is a step in the engine (say so). A halo or flicker round it is an effect |
| distance fog, sun, sky, lamps' light | here, §4 | engine settings, not assets |
| a wing, horn or skull used as decoration | `lowpoly-scenery`, kind `prop` | read only that part's section in the animal skill |

**Do not read** core, its references or the animal skill for anything that has no skeleton (the last row aside): their reference set, temperament, one closed skin, mirrored half, rig and gates are for living things.
**Conflicts:** the owner's own rule wins for its asset. The scene's ten lines choose among what an owner allows. No scene decision raises a triangle limit: the
ranges `lp` checks are the ceiling. A warning that comes from what the thing is (a lily pad lower than any plant) is answered in the report, not built away.

## 3. The order

1. **List** what is there, in a table: thing, owner, landmark / mass / filler, how many, size in metres, triangles each, what it reuses. Merge ruthlessly: three rocks, two or three trees, one
   bush, one fern, one grass and one flower with seeded varieties fill most pictures. Show the list before building if the user is there.
2. **Grey-box:** ground, water level, landmark as plain boxes, the figure, the game camera. Fix the composition now; it costs nothing.
3. **Landmark first**, for it sets palette and detail. Then masses, then filler, creatures beside them, effects last.
4. **After each asset** put it in the grey-box beside the figure and its neighbours. An asset that passes its checks can still be wrong here: too bright, too crisp, too big.
5. **Light and fog** when half the assets are in, then the effects.

**Budget for what is on screen**, not per asset: about 100,000 to 300,000 triangles* at once on a current PC is far from the limit, so the style, not the hardware, keeps pieces small. What costs is
the number of different materials: one atlas a species, one species reused. The landmark may use the top of its kind's range, common pieces the middle, filler the bottom.

**Placing.** A room, yard, garden, street or camp goes to `lowpoly-compose`, one brief a place. Wild ground: touching clumps of one big, two or three middling and several small, small things at the feet of big ones and along edges, the open left open. Every copy rolls yaw, size, lean and tint. In a picture with depth: full assets near, the same in fog behind.

## 4. What no other skill covers

Rules of thumb*, checked by eye with `lp preview` or in the engine. A static model made any other way is measured by `lp scn metrics <model.gltf>`; its spec says
`{"body_plan": "scenery", "kind": "building"}`, or `lp check` judges it as a small prop or a creature.

**Buildings and ruins.** Made as a scenery species of kind `building` (`lowpoly-scenery`, "From a request to a species"): `box` for walls and beams, `tube` with `points` for curved shells and poles, `strip` for
cloth, small parts on `points` sockets; `lp scn check` holds it to 1,500 triangles. No finished example exists yet, so check the bare form early. Static: no rig, no mirrored half unless it is symmetric. Pieces may pass through each other (a beam into a wall), as long as nothing ends in the air. A small hut 300 to 800
triangles, a landmark to 1,500, a wall section 40 to 150. Silhouette first: a roof that sags, one thing crooked. Bevel only outline edges the camera meets.
Openings: a dark, shallow recess if nobody enters; a real room only if the player does, its roof then a separate piece that hides. An organic shell (a gourd, a snail's spiral) is a tube of 8 to 12 sides swept along its curve, ribs as rings.
The tools cannot cut a hole in a tube: its open end is the door, a second opening is a dark patch with a rim round it. Over 5 m, let the surface texture tile (a tube does so when `tile_m` is left out; a box needs it) and
carry ribs and stains in the shape, a trim piece or vertex colour; one huge region goes blurred.
Cloth: a strip whose lower edge is cut in the shape (there is no cloth motif; a painted atlas of your own goes in `textures.file`), both sides drawn, sinking into the pole. Rope thinner than 4 cm is paint. Parts that repeat on several buildings are a kit on one grid (2 or 4 m).

**Ground.** One mesh with quads of 1 to 4 m, finer only along banks and paths; smooth normals. Two or three tiling textures (256 px over 2 to 4 m) blended by vertex colour, the blend broken by noise. Hide
every edge that meets something: rocks, tufts, a darker ring under trees.

**Water.** Still or slow: a flat sheet a little above the bed, one tiling texture moving slowly in two directions, dark and barely see-through, deeper colour with depth if the engine can. Shore: a darker wet band
in the ground's paint, then reeds, rocks and pads over the line. Pads are flat cards 1 to 3 cm above the sheet, in clumps. Reflection: a blurred sky colour is enough. Falling or fast: a strip of 2 to 4 quads across that follows the rock,
its streaked texture scrolling down, edges torn by the cut-out; the foam at its foot is an effect.

**Light and fog.** One sun with shadows, a sky fill of another hue, no black shade. Distance fog in the sky's colour is the engine's, never particles: none at the player, full at the world's edge. A misty picture starts it
nearer, so that it veils the landmark by a fifth or so. Low haze over water is an effect of layer kind `mist`, many faint sprites. Shafts of light are 2 to 5 fixed, very faint cards. Check a dull asset under this light before repainting it.

## 5. Before calling the scene done

- [ ] Every line of the list has an asset, a reuse or a stated omission; what was invented is listed.
- [ ] From the game camera: the landmark is seen first, paths read, no filler as bright as a creature.
- [ ] No two neighbours look like copies; nothing floats or ends in the air; no hard line where things meet the ground.
- [ ] Each asset passed its owner's checks, or the report says why not. What was only judged by eye is named as such.

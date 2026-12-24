# A crowd of one model: variety, movement and drawing

For any model that stands or runs beside many copies of itself: a horde, a herd, a town. The model is built as usual; this is
what it needs on top. Making a light model for a crowd is `lowpoly-characters/references/crowd-models.md`; how enemies run, wait and die is
`lowpoly-characters/references/enemy-motion.md`. **[decided]** marks decisions of the reviewer the plugin was built with, a default to offer in another game. **[measured]** numbers come from one engine test on a fast desktop card (goblins of 1,640 and 1,720 triangles with
shadows, 1920 x 1080): the ratios should carry over better than the milliseconds, so time it again on the weakest machine.

## 1. No two alike, at no cost

Copies give themselves away by sharing one colour, one height and one step. All of these are numbers per copy, drawn when it spawns
and sent with its position: no extra texture, mesh or draw call, and no change in frame time at 500 or 2,000 copies. **[measured]**

- **Skin or coat.** The tone option's mask (`lowpoly-characters/references/texture.md`, "Options the player changes") goes in the
  texture's alpha channel. The shader multiplies masked texels by `tone / painted`, both in linear light, as the viewer does.
  - **Cut the clothes out of it:** lay every worn layer's `_mask_overlay` over the base's mask, or cloth, eyes and claws take the skin's colour.
  - The alpha is then data: import it as neither transparency nor colour.
- **Which tones.** A slider may reach extremes a crowd should not, so choose the crowd's range on purpose. For a fantasy race, one working scale
  **travels in hue at about one lightness**: a goblin's from blue-green through green, yellow-green and gold to orange. It keeps the
  copies' values, and so the painted shading, alike. Leave out near-white, grey and near-black unless the design wants them, and keep the painted tone as one of the stops.
  - **Judge the ends on the model, not as swatches.** The multiplier exaggerates a hue far from the painted one: the first blue-green came out teal and the first
    orange pumpkin, and both were pulled back twice.
- **Cloth.** One brightness per copy for everything outside the mask, about 0.8 to 1.1.
- **Height.** Give a class its stature with `lp height --bake`, which changes the proportions. Then scale each copy evenly by a little: about 5% either
  way (two standard deviations of 2.7%), small enough that even scaling doesn't show. Two classes' ranges may meet but should not swap.
  Reach, spacing and stride follow the copy's scale.
- **Phase, pace and heading.** Start each copy at its own point in the cycle, its pace within 8% and its heading a few degrees off. In step, five hundred good runs look like
  "remote controlled robots". **[decided]**
- **Clips.** Two runs for a type that comes in swarms, two or three deaths for every type, picked per copy: the death by the side the blow came from.
- **Draw looks from the copy's id,** not from the random numbers that decide the game, so that looks never change an outcome.

## 2. A run made for the speed it is played at

**A crowd's speed comes from the game, and the run must be made for it.** A crouched run made for 1.25 m/s, used at 4 to 5 m/s, skated about 3 m/s.
Playing it faster is no cure: planted feet would need 3.4x.

- **Set the speed as a share of the player's:** an everyday enemy clearly slower, close to it only in a swarm event, which takes a run of its own. **[decided]** Shares that were
  picked: `enemy-motion.md`, "How fast".
- **Measure:** `lp foot-slide <model> [clip] --speed <m/s>` prints the speed a gait is made for, the playback rate the wanted speed needs, and the slide.
- **Play at** `speed / (the clip's speed x the copy's scale)`. Near 1x is best. Past about 1.8x, or under about 0.6x, make another gait.
- **Ground speed = sweep / (duty x cycle).** To go faster, lengthen the sweep, shorten the time on the ground, then the cycle. A charge that worked for a
  1.19 m goblin: 0.46 s a cycle, each foot down 28% of it, sweeping 0.54 m: 4.2 m/s, with planted skin sliding about 0.05 m/s. The foot is already moving back as it lands.
- **A shorter model covers less ground** with the same clip: at 0.90 of the height, 3.7 m/s. Measure after baking the height.
- **Key a fast clip densely:** about 100 keys a second. Sparse keys cut the foot's corners.
- **Check it on the dressed model.** A longer stride opens gaps and crossings the slow run never had (`lp anchors`; `lp check` motion.crossings).

## 3. Room for every body

- Take the spacing from the model's width in its running pose, not from a guess: shoulders 0.5 m wide at 0.38 m apart stood inside each other. Allow a little more
  front to back than side to side, times the copy's scale.
- A blocked copy slows to the pace of the one ahead and waits in its **fighting stance**; only the front rank attacks. So a crowd model needs that stance as a clip, or an attack that begins and ends in it.

## 4. Drawing hundreds

- **Baked movement.** Each clip stored as vertex positions and normals in a texture, moved on the graphics card, all copies of a kind drawn together. The whole frame, over an empty scene's 3.6 ms: **[measured]**

  | Copies | Baked | One animated skeleton each |
  |---|---|---|
  | 300 | 3.7 ms | 4.1 ms |
  | 500 | 3.8 ms | 5.1 ms |
  | 1,000 | 4.1 ms | 8.7 ms |

  Skeletons are limited by the processor, which also runs the game. Keep them for the player and the few that matter.
- **Judge every crowd clip in the crowd:** several hundred copies at the game's camera, in motion. **[decided]** One copy alone tells you nothing about the beat.
- **What that asks of the model:** one mesh, one texture, few split vertices (every one is stored in every frame), and few clips. Half and quarter meshes for small copies share the
  full mesh's vertices, so that they read the same texture.
- **Blend two clips** by mixing their positions over about 0.1 s: short enough that limbs don't visibly shrink.

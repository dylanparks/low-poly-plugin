# Effects on a creature's clips

Which creatures get effects, and how an effect hangs on a clip so the two stay in time. Formats are in `formats.md`, recipes in `families.md`.
**[decided]** marks a decision of the reviewer the plugin was built with, for their game; in another game it is the default to offer.

## By rank

| Rank | Effects |
|---|---|
| lesser enemies | none: "just the dying animation". **[decided]** By the hundred, a puff each is fog |
| elites | only what tells the player something (a charge, a cast). Not built yet |
| boss | light dust and a small camera shake where the weapon lands; one big, rolling thud where the body falls. **[decided]** |
| a creature that is light or fire | the effect is its body (below) |

A heavy fall is sold by the animation first (`lowpoly-characters/references/enemy-motion.md`, "Dying"). Dust under a fall with no weight looks like a trick.

## An effect is its own piece

**The clip says when and where, the effect says what.** Never bake dust, flame or glow into the clip or the mesh.

- **Events** in the clip's `extras.events`, set where the contact is hardest, not where the pose is lowest: `impact_dust`, `knees_thud`, `body_thud`, `camera_shake`. Marks with no
  effect yet (`footstep`, `weapon_thump`) are still worth writing: sound uses them.
- **One effect, several sizes.** Each event has a `radius`; note in the effect's `about` the radius it was made for, and the player scales by the two.
- **Sources live with the creature,** in `<creature>/fx/<creature>-<what>.json`. Exports are made from them and not committed: `lp fx export <effect.json> <folder> --model m.gltf --clip <name>`.
- **`lp fx check --model m.gltf --clip <name>`** proves that the event lies in its clip and that the sockets exist.

## A creature made of fire or light

From a will-o'-wisp whose flame was modelled first, and rebuilt because "an animated effect" moves better.

- **Only the hard thing is a mesh** (a crystal, a skull, a stone); the flame round it is a looping effect on `bone:<name>`. **[decided]**
- **The core glows until its edge is lost** in the light. Tone the model to the flame's own colour, or its edge shows inside the flame. **[decided]**
- **A steady flame is slim:** about twice the core's width, one cone held in place, a single tip. The reviewer asked for "more Bunsen burner", not "a constant explosion". **[decided]**
  The kind `fire` rises by itself: set its velocity and gravity to 0 for a held cone.
- **Additive sprites stacked on a pale core clip to white.** Lower their alpha before touching the colour.
- Its burst and its death are effects of their own, started by events in those clips.

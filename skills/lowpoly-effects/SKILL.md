---
name: lowpoly-effects
description: Make or critique game effects (spells, particles, projectiles, impacts, explosions, auras, trails, dust, smoke, fire, splashing water, rain, snow, low mist, item glints, level-up events) in the style of late-90s/early-2000s RPGs, as data that a viewer or an engine plays. Use when asked for a spell or particle effect, a glow, a hit, a footstep's dust, a weapon trail, an aura or a torch's flame for a low-poly game, when hooking an effect to a model's hand, eyes, weapon or feet, or when an effect looks too bright, too flat, too busy, square-edged or out of time with its animation. Everything is generated (sprites from formulas, motion from a descriptor); no game's texture or script is used. Not for the glow painted on an object, the surface of a pond, river or waterfall, distance fog or scene lighting (lowpoly-scene says who owns those).
---

# Low-poly effects (late-90s RPG style)

An effect is a JSON **descriptor**: layers of simple primitives (a sprite, a ring, a tube, a beam, a ribbon, a decal, a few
debris meshes, a light) with counts, timing and curves. `lib/lowpoly/fx.py` defines exactly how it plays, so the plugin's
renderer, the viewer and the engine show the same thing. The ranges come from measuring two shipped RPGs of the era; only
the measurements are used. Every effect is an original design with its own name.

| Read | For |
|---|---|
| `references/families.md` | the families, a recipe for each, the layer kinds: measured counts, lives, sizes, timing, colour |
| `references/formats.md` | sockets, clip events, material curves, the export folder, what a player must do |
| `references/sprites.md` | the sprite ids, their classes and how each blend uses them |
| `references/creatures.md` | effects on a creature's clips: which rank gets any, dust on a blow or a fall, a body of flame |
| `examples/*.json` | `hearth-dart` (charge, flight, hit), `cinderwell` (an eruption), `rimeburst` (frost), `thornspark-relay` (chained bolts), `copper-crescent` (skill swing) |
| `lp fx schema` | every key, its type, default and meaning |
| the docstring of `lib/lowpoly/fx.py` | the simulation contract |

## What makes it read

1. **Many thin soft sprites, few images.** A body of fire, frost or haze is 60 to 100 sprites of one or two images, each at alpha 0.2 to 0.5,
   three to six deep where it is full. Four big sprites at full alpha are a lens flare; a dozen small ones are confetti.
2. **Light adds, matter covers.** Glows, fire and magic are `add`; smoke, dust and debris are `alpha` and dark; `add_hot` is
   for a flash or a bolt that lasts a fifth of a second.
3. **Two tints a layer.** `rim` colours each sprite's thin edge, `colour` its core: overlaps burn pale, the outline keeps its hue. The core's
   weakest channel stays under 0.3 (except frost, lightning and plain blue-white magic, whose cores are near white: there the rim holds the hue).
4. **Short lives, fast beats.** Fire 0.5 s, sparks 0.6, smoke 0.8, glows 1.3, mist 1.5. Beats 0.05 to 0.5 s apart.
5. **Born invisible.** Alpha starts at 0 and is up in about 0.1 s. Only a flash starts at full.
6. **It goes by alpha, at its size.** Shrinking to nothing reads as beads. One channel of the tint near 1; strength is alpha. Fire goes yellow, orange, deep red.
7. **It hangs on something and leaves something behind.** The core follows its socket; the trail stays in the world.
8. **Charge, cast, travel, hit**, in time with the animation. The brightest moment is the first tenth of the hit; haze, embers and smoke outlive it.
9. **Soft mass, small points, one figure.** A soft body, points a fifth of its sprites' size to give it scale, and at most one crisp drawn figure (a rune, a
   swirl, a ring), with puffs lying on it.
10. **Restraint.** Plain swings, plain gear and most footsteps get nothing. A stronger spell is another effect, not a bigger one.

## From a request to an effect

1. **Say what it is in one sentence**, in game terms: who, from where, to where, how long, what it should feel like. Pick
   the family (`spell projectile impact explosion aura dust smoke fire water weather item event`). If the request names an
   existing game's spell, take the kind of thing it is (a homing frost bolt), not that effect: matching an effect's layers one for one is
   copying it, even with your own sprites and numbers.
2. **Lay out the beats** as `stages`, before any layer: charge 0.3 to 1.6 s, travel by a mover at 10 to 20 m/s, the hit's
   flash at 0, sparks and fire at 0 to 0.1, smoke from 0.1 to 0.3 (an explosion's from 0.5, or it hides the fire), what stays. For a loop, what fades in, what fades out.
3. **Name the sockets** (below). A projectile is a mover from `hand_r` to `target`; its layers use the mover's name.
4. **Block it with kinds.** `{"kind": "fire", "socket": "bolt", "stage": "travel", "emit": {"rate": 140}}` is a whole layer:
   the kind (`profiles/fx/layer-*.json`) supplies texture, blend, life, size and curves. Three to six layers first; start from the family's
   recipe in `references/families.md`. For a school of magic add its ranges: `"profiles": ["fx/school-ice"]` (fire, ice, lightning, poison, healing, portal).
5. **`lp fx validate`, then `lp fx render`, and look at the sheet**, on all three grounds. At 256 pixels you should be able to
   say what it is. Fix silhouette and timing before colour. `--at 0,0.05,0.1` zooms in on a beat; `--yaw 90` turns it. `lp fx view <effect.json ...>
   <folder>` writes a page that plays them live: judge the timing, the flicker and a loop there, and give it to whoever asked.
6. **Then refine**: size and alpha over life, a second tint, a light, a decal that ties it to the ground.
7. **`lp fx check`.** Read each warning: it names the layer and the range; `fx.style` compares the picture (light, cover, saturation, white, attack, decay,
   softness, overlap) with the family's, and its notes say what to change. A range is what the era did, not a law; when you
   leave one on purpose, say so in `about`.
8. **On a model**: `lp fx render ... --model m.gltf --clip attack` uses its sockets and pose; put the event in the clip
   (`references/formats.md`) and check with `--model`.
9. **`lp fx export <effect.json> <folder>`** for the engine: the resolved descriptor, its textures, and golden states. An effect on a model's
   bones (`bone:<name>`, or the model's own sockets) exports with `--model m.gltf --clip <name>`: its golden states hold the model posed at the clip's start.

## Sockets

| Socket | For |
|---|---|
| `hand_r`, `hand_l` | charge-ups, where a projectile leaves |
| `weapon_base`, `weapon_tip`, `weapon_pt1..n` | enchants (a `line` shape between the two), swing trails (`ribbon.to`) |
| `chest` | where hits land and shields centre; `front`: just before the body |
| `head`, `eye_l`, `eye_r` | eye glows |
| `foot_l`, `foot_r`, `ground`, `origin` | dust, ground rings, runes |
| `light` | a prop's flame point |
| `target`, `target_ground` | the other end, given by the game; `target_2`, `target_3` (and `_ground`) for a chain |
| `bone:<name>` | any bone |

A model declares them in `extras.lowpoly.sockets` (`{"hand_r": ["hand_R", [0, 0.06, 0]]}`). With no model, a standing figure 1.8 m
tall stands in: `"preview": {"target": [x, y, z], "swing": [t0, t1], "move": [vx, vy, vz]}`; for a prop's or a
place's effect, `"figure": [1, 0, 0]` stands it aside for scale.

## The contract, in brief

- Metres, seconds, radians; +Y up, +Z the way the figure faces, +X its left. Gravity is positive UP; drag is positive.
- A key that takes a range is a number or `[low, high]`, drawn once per instance. A curve is a number or
  `[[u, value], ...]` over the instance's life, u from 0 to 1.
- The state at any time is a function of (descriptor, seed, sockets, t). No frame rate, no order, no hidden state.
- `"life_s": "hold"` lives as long as its stage (auras, cores, blade trails) and fades by `fade_s`.
- `follow.pos` is false for sprites, meshes and decals (they stay where they were born) and true for ring, tube, beam, sphere, disc and light.
- Colours are display values, 0 to 1; blending is in display space, as the era's was.

## When it looks wrong

| What you see | Likely cause |
|---|---|
| a white blob | the colour's weakest channel is too high: bring it under 0.3 and set a `rim`; then alpha 0.35 to 0.6. Do not cut the count: a thin heap looks poor |
| thin, sparse, see the single sprites | too few: `fx.style` overlap under 1.5. 60 to 100 in the body, or a rate of 120 and more |
| a drawn emblem, a ruled ring | a `shock` with a hard image: use texture `wave`, or kind `puff_ring`; `shape.jitter_m` 0.1 to 0.3 |
| confetti, beads that shrink | `size_curve` ending at 0: hold the size, end the alpha |
| a string of smoke balls | born on one point: spread the birth by a third of the puff's size, use `textures` |
| flat, one colour | no `rim`, or no `colour_2`; frost needs a white core, fire a yellow one |
| an explosion that is a puff | no dense body, nothing thrown: 100 to 300 fires in one shape (or kind `shell` under fewer), and sparks, lumps or cinders that land |
| gone on the light ground | light alone can't show over a bright floor: add smoke, a dark decal, a deeper tint |
| square edges | the sprite's RGB doesn't fall to black (`add_hot`) or its alpha doesn't reach 0 at the border |
| a lamp-lit fog | smoke that adds, or a tint over 0.6 (the sprite's own grey takes a fifth off) |
| pulsing in step | the same life and size for all: use ranges; loops need `desync` |
| popping in or out | `alpha_curve` that doesn't start or end at 0; a stage cutting a `hold` with no `fade_s` |
| a trail glued to the projectile | `follow.pos` true on the tail |
| a flat cut along the bottom of haze or dust | the floor hides the lower half of each sprite: raise the layer (`offset_m`) by a third of the sprite's size |
| debris sunk in the floor | instances are placed by their centre: raise `floor.y` by half their size |

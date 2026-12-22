---
name: lowpoly-effects
description: Make or critique game effects (spells, particles, projectiles, impacts, explosions, auras, trails, dust, smoke, fire, water, weather, item glints, level-up events) in the style of late-90s/early-2000s RPGs, as data that a viewer or an engine plays. Use when asked for a spell or particle effect, a glow, a hit, a footstep's dust, a weapon trail, an aura or a torch for a low-poly game, when hooking an effect to a model's hand, eyes, weapon or feet, or when an effect looks too bright, too flat, too busy, square-edged or out of time with its animation. Everything is generated: sprites from formulas, motion from a descriptor; no game's texture or script is used.
---

# Low-poly effects (late-90s RPG style)

An effect is a JSON **descriptor**: layers of simple primitives (a sprite, a ring, a tube, a beam, a ribbon, a decal, a few
debris meshes, a light) with counts, timing and curves. `lib/lowpoly/fx.py` defines exactly how it plays, so the plugin's
renderer, the viewer and the engine show the same thing. The ranges come from measuring two shipped RPGs of the era; only
the measurements are used. Every effect is an original design with its own name.

| Read | For |
|---|---|
| `references/families.md` | the families and layer kinds: measured counts, lives, sizes, timing, colour |
| `references/formats.md` | sockets, clip events, material curves, the export folder, what a player must do |
| `references/sprites.md` | the sprite ids, their classes and how each blend uses them |
| `examples/hearth-dart.json` | a charge, a flight and a hit, using most of the format |
| `lp fx schema` | every key, its type, default and meaning |
| the docstring of `lib/lowpoly/fx.py` | the simulation contract |

## What makes it read

1. **A few soft grey sprites, tinted.** Shape comes from motion and layering, not from texture detail.
2. **Light adds, matter covers.** Glows, fire and magic are `add`; smoke, dust and debris are `alpha` and dark; `add_hot` is
   for a flash or a bolt that lasts a fifth of a second.
3. **Small numbers.** A burst is about 12 instances and rarely over 75; a stream about 40 a second and rarely over 200.
4. **Short lives, fast beats.** Fire 0.5 s, sparks 0.6, smoke 0.8, glows 1.3, mist 1.5. Beats 0.05 to 0.5 s apart.
5. **Born invisible.** Alpha starts at 0 and is up in about 0.1 s. Only a flash starts at full.
6. **Colour is a bright tint that changes over life.** One channel near 1; strength is alpha. Fire goes pale, orange, deep red.
7. **It hangs on something and leaves something behind.** The core follows its socket; the trail stays in the world.
8. **Charge, cast, travel, hit**, in time with the animation.
9. **Restraint.** Plain swings, plain gear and most footsteps get nothing. A stronger spell is another effect, not a bigger one.

## From a request to an effect

1. **Say what it is in one sentence**, in game terms: who, from where, to where, how long, what it should feel like. Pick
   the family (`spell projectile impact explosion aura dust smoke fire water weather item event`). If the request names an
   existing game's spell, take the kind of thing it is (a homing frost bolt), not that effect.
2. **Lay out the beats** as `stages`, before any layer: charge 0.3 to 1.6 s, travel by a mover at 10 to 20 m/s, the hit's
   flash at 0, sparks and fire at 0 to 0.1, smoke from 0.1 to 0.3, what stays. For a loop, what fades in, what fades out.
3. **Name the sockets** (below). A projectile is a mover from `hand_r` to `target`; its layers use the mover's name.
4. **Block it with kinds.** `{"kind": "fire", "socket": "bolt", "stage": "travel", "emit": {"rate": 140}}` is a whole layer:
   the kind (`profiles/fx/layer-*.json`) supplies texture, blend, life, size and curves. Three to six layers first.
5. **`lp fx validate`, then `lp fx render`, and look at the sheet**, on all three grounds. At 256 pixels you should be able to
   say what it is. Fix silhouette and timing before colour. `--at 0,0.05,0.1` zooms in on a beat; `--yaw 90` turns it. `lp fx view <effect.json ...>
   <folder>` writes a page that plays them live: judge the timing, the flicker and a loop there, and give it to whoever asked.
6. **Then refine**: size and alpha over life, a second tint, a light, a decal that ties it to the ground.
7. **`lp fx check`.** Read each warning: it names the layer and the range. A range is what the era did, not a law; when you
   leave one on purpose, say so in `about`.
8. **On a model**: `lp fx render ... --model m.gltf --clip attack` uses its sockets and pose; put the event in the clip
   (`references/formats.md`) and check with `--model`.
9. **`lp fx export <effect.json> <folder>`** for the engine: the resolved descriptor, its textures, and golden states.

## Sockets

| Socket | For |
|---|---|
| `hand_r`, `hand_l` | charge-ups, where a projectile leaves |
| `weapon_base`, `weapon_tip`, `weapon_pt1..n` | enchants (a `line` shape between the two), swing trails (`ribbon.to`) |
| `chest` | where hits land and shields centre; `front`: just before the body |
| `head`, `eye_l`, `eye_r` | eye glows |
| `foot_l`, `foot_r`, `ground`, `origin` | dust, ground rings, runes |
| `light` | a prop's flame point |
| `target`, `target_ground` | the other end, given by the game |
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
| a white blob | too many additive layers at full alpha: alpha 0.3 to 0.6 on fire, fewer and larger sprites, intensity 1 |
| gone on the light ground | light alone can't show over a bright floor: add smoke, a dark decal, a deeper tint |
| square edges | the sprite's RGB doesn't fall to black (`add_hot`) or its alpha doesn't reach 0 at the border |
| a lamp-lit fog | smoke that adds, or a tint over 0.45 |
| pulsing in step | the same life and size for all: use ranges; loops need `desync` |
| popping in or out | `alpha_curve` that doesn't start or end at 0; a stage cutting a `hold` with no `fade_s` |
| a trail glued to the projectile | `follow.pos` true on the tail |
| debris sunk in the floor | instances are placed by their centre: raise `floor.y` by half their size |

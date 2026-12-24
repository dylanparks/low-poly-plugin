# Formats: sockets, clip events, material curves, export

## In the glTF

Written by a build script after the model's own export; `gltf_io` keeps all three through a read and a write.

**Sockets**, `extras.lowpoly.sockets`: `{name: [bone, [x, y, z]]}`, the offset in metres in the bone's own frame.

```json
{"extras": {"lowpoly": {"sockets": {"hand_r": ["hand_R", [0, 0.06, 0]], "weapon_tip": ["grip_R", [0, 0.8, 0]]}}}}
```

The names are the skill's list (SKILL.md, Sockets). Without the table `lp fx` guesses the hands, feet, head and chest from bone names and says
so; the weapon and the eyes can't be guessed.

**Events**, `animations[i].extras.events`: a list, in time order.

```json
{"events": [{"t": 0.42, "name": "swing", "effect": "ember-arc", "socket": "weapon_base"},
            {"t": 1.18, "name": "slam", "effect": "stomp-ring", "pos": [0.1, 0, 1.6], "radius": 1.45},
            {"t": 1.18, "name": "camera_shake", "strength": 0.6, "duration": 0.35}]}
```

| Key | Meaning |
|---|---|
| `t` | seconds from the clip's start; inside the clip (`fx.event_in_clip`) |
| `name` | what happens, for the engine |
| `effect` | the exported effect's file name without `.fx.json`; optional when `name` says it all |
| `socket` or `pos` | where: a socket, or a point in the model's space (metres) |
| `radius` | the size the effect should reach, metres |
| `strength`, `duration` | camera shake: metres, seconds |
| `note` | for people |

Which creatures get effects, and where these files live: `creatures.md`.

The effect starts at `t`. When its cast should fall on a frame, start it a charge earlier: `t = frame time - charge`.

**Material curves**, `animations[i].extras.material`: a factor on the material over the clip, linear between keys, held outside.

```json
{"material": {"emissive": [[0, 1.0], [0.6, 1.0], [1, 0.0]], "alpha": [[0.7, 1.0], [1, 0.0]]}}
```

Keys are `[share of the clip 0..1, factor]`. `emissive` multiplies the emissive strength, `alpha` the base colour's alpha. A body whose material is
always see-through (a ghost) says `"spectral": true` in `extras.lowpoly`.

## The export folder (`lp fx export`)

| File | What |
|---|---|
| `<name>.fx.json` | the descriptor with every profile and default written out: a player needs no profiles. Plus `textures` (file, size, class, `tiles` [u, v]: repeat or clamp) and `meshes` (vertices in a unit box, triangles) |
| `textures/<id>.png` | straight alpha |
| `golden.json` | `seed`, `stop_s`, still `sockets`, `stages`, three known random numbers, and ten `states`: the items a player must produce. With `--model m.gltf --clip <name>`, `sockets` are the model's (its `extras.lowpoly.sockets` and every `bone:<name>` the effect uses), posed at the clip's start, and `figure` names the model and clip |

An effect anchored to `bone:<name>` exports only with `--model`: the standing figure has no bones, so `lp fx export` stops and says so, writing nothing.

## What a player does

1. Port `rnd`, `curve`, `Sim` from `lib/lowpoly/fx.py` (its docstring is the specification; `lib/lowpoly/tools/fx_sim.js` is a finished port, ready to
   use on a web page) and pass `golden.json` to about 1e-3.
2. Each frame, `state(t)` with the live sockets. World-space instances need the socket's position at their BIRTH: keep each instance's birth anchor
   when it is born, rather than asking for an old pose. A ribbon needs its socket's last `trail_s` seconds: keep a short history.
3. Draw in item order, depth test on, depth write off, no culling, unlit, gamma-space blending:

| Blend | OpenGL / Unity factors | Shader output |
|---|---|---|
| add | One, One | `T.rgb * C * T.a * a` |
| add_hot | One, One | `T.rgb * C * a` |
| alpha | SrcAlpha, OneMinusSrcAlpha | `(T.rgb * C, T.a * a)` |

   With a `rim`, C is mixed per texel: `C = lerp(rim, colour, smoothstep(0.25, 0.8, T.r))` (two colours a vertex, one line of shader). A texture of
   class `energy` under `alpha` is drawn with `T.rgb = 1`; its `class` is in the exported `textures`.
4. `emit.from`: a child is born where a living instance of the named, earlier layer is at that moment; its parent is drawn from its own random numbers,
   so a port needs no list of who threw what. `textures`: one image an instance, so a layer can need several draw calls.
5. Wrap: repeat an image in an axis where its `tiles` says so, or where the layer runs it past its edge (`uv_scroll`, `uv_repeat` over 1,
   `beam.repeat_m`); clamp otherwise. Mipmap an `add` image as `T.rgb * T.a`, the others as they are.
6. A project that renders in linear space should draw effects into a gamma-space target, or expect softer glows and heavier smoke.
7. Left-handed engines (Unity): negate x of positions, directions and mesh vertices, reverse angles about an axis and the triangle order.

Mapping to a built-in particle system loses exactness (its noise and randomness are its own) but keeps the numbers: burst and rate, shape, start
speed, force over lifetime, drag, size, colour and rotation over lifetime all have a direct field.

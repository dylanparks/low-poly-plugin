# Sprites

Made by `lib/lowpoly/fx_textures.py` from formulas and seeded noise; none comes from a picture. `lp fx-textures <out>` writes them,
`lp fx-textures <out> --check` measures the files in a folder against each sprite's targets. The interface is in that file's docstring. A
folder given with `--textures` replaces any id by `<id>.png`; a hand-painted replacement can be judged with the same `--check`.

## Which one

| Id | Size | Class | For |
|---|---|---|---|
| spark_star | 64 | energy | the general spark and flash |
| glow | 128 | energy | cores, auras, lit ground |
| halo | 128 | energy | the wide dim light round a candle or an orb |
| dot | 32 | energy | embers, motes, snow |
| cross | 128 | energy | a glint: one, large, brief |
| crystal6 | 64 | energy | frost |
| ring, ring_burst | 256 | energy | a clean wave; a torn blast wave (flat on the ground or facing the camera) |
| ring_dots | 64 | energy | a charm, a charge; spin it |
| wave | 256 | energy | a wide torn ring filled inward with fibres: a wave over the ground (kind `shock`) |
| rays | 256 | energy | thin uneven rays from a hot middle: the first moment of a blast |
| streak | 32 x 128 | energy | fast sparks, rain, speed lines: `align: velocity`, `aspect: 4` |
| arc | 128 | energy | a slash: spin it a little and let it live 0.15-0.3 s |
| swirl | 128 | energy | vortex, portal, summoning; spin it |
| specks | 128 | energy | many sparkles for one sprite |
| flame | 128 | flame | a fire blob: fireballs, fire trails |
| tongue | 128 | flame | one licking flame, upright (`angle: 0`) |
| teardrop | 64 x 128 | flame | one plain flame, round below, pointed above: candles, a torch's tips, thin flames in a ring |
| flame_sheet | 256 x 128 | flame | the same burning: `flipbook: {"cols": 4, "rows": 2, "fps": 10, "random_start": true}`, `angle: 0` |
| mist, mist_2 | 128 | matter | fog, breath, magic haze |
| dust | 64 | matter | thin, even and pale: ground haze, forty at a time |
| smoke, smoke_2, smoke_3 | 64 | matter | smoke; use two or three in one plume, so the puffs do not repeat |
| fleck | 32 | matter, hard | chips of stone and wood |
| leaf, petal | 64, 32 | matter, hard | wind, nature magic, petals, scales |
| drop | 32 x 64 | matter | falling drops: `align: velocity`, `aspect: 2` |
| splat | 64 | matter | water, blood or slime at the moment of a hit |
| scorch, cracks | 128 | matter | marks on the ground (`decal`) |
| strip | 64 | mask, tiles in u | walls of light on tubes, waves on rings |
| strip_flame | 128 x 64 | mask, tiles in u | fire walls and burning rings |
| shafts, beam | 256 x 128 | mask, tiles in u | light shafts from the ground; the same hanging free |
| band | 64 | mask, tiles in u | beams, rays, plain ribbons |
| trail | 128 x 64 | mask | blade and arrow trails (`ribbon`) |
| bolt | 256 x 64 | mask, tiles in u | a lightning strand with forks, along a `beam` |
| lava | 128 | mask, tiles both ways | boiling crust in hard patches: the skin of a fireball (`shell`) |
| web | 128 | mask, tiles both ways | shields, charged skin, light under water; scroll it slowly |
| rune_ring | 256 | mask | magic circles: abstract mirrored marks, no script |

## Rules

| Class | Rule (judged by `lp fx check` and `--check`) |
|---|---|
| energy | soft all through (at least 0.9 of the visible pixels partly transparent; frost and glints less), 0 on the border; RGB = alpha |
| flame | a solid body, a lumpy feather, 0 on the border; RGB = alpha x its painted structure |
| matter | the shape in alpha, painted light and dark in a grey RGB (smoke and dust have a mean near 0.8, chips and marks less: tint a little lighter than the colour you want); hard ones have at most 0.25 partly transparent |
| mask | a strip, a strand or a sign; may touch the border where it tiles or starts |

**No baked colour.** Every sprite is grey and takes the layer's `colour`, so one flame serves fire, poison and frost.

**Uneven on purpose.** A perfect falloff looks computed. The shapes are bent, mottled and never quite centred; `make(id, seed=n)` draws another of
the same kind. Only seed 0 is held to the targets; other seeds keep the clean border but may miss a range by a little.

**Targets** are ranges over families of effect textures of the measured games, never one texture: `SPRITES[id]["target"]`; `measure()` says what
each number is.

**Sizes:** 64 by default, 128 for big soft shapes, 256 for rings, shafts and strands. The set is about 0.75 M texels: 0.75 MB in one channel,
3 MB as RGBA before mips; an effect uses four to eight of them.

**How a blend uses one.** `add` draws RGB x alpha, so a grey sprite is squared and its core looks tighter than the image; `add_hot`
draws RGB alone and looks as wide as the image; `alpha` covers with alpha, and an energy sprite under `alpha` is drawn as its shape alone, in the layer's colour. Judge a sprite in the blend it is for.

**Which way up.** `strip`, `strip_flame`, `shafts`: the top is the bright side (feathered over the first eighth, so no line is ruled), on a tube's bottom rim and a ring's outer rim. `trail`: the
right end is the head. `band`, `bolt`: along u, soft across v. `streak`, `drop`: the top leads. `tongue`, `flame_sheet`, `leaf`: as seen, so
`angle: 0` keeps a flame upright.

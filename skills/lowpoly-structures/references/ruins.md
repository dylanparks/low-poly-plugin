# Worn, broken, overgrown

`lp ruin` takes a **sound** building, or a whole `scene.json`, and ages it. One number, or its parts apart. The same settings and seed give the same ruin; 0.5 is 0.4 with more gone, never another ruin. So make the sound one good first,
keep its file, and always dress that one.

```
lp ruin cot.json cot_half.json --amount 0.5
lp ruin cot.json cot_green.json --collapse 0 --growth 0.9
lp ruin hold/scene.json hold_old --preset overgrown
lp scn scene hold_old/scene.json --out hold_old_p
lp ruin presets
```

## The number

| `--amount` | What one sees |
|---|---|
| 0.2 | worn: stains, a hole in the roof, a few battlements |
| 0.4 | a first breach, the core shows, part of the roof gone. A castle still reads as whole |
| 0.5 to 0.6 | broken runs with stepped ends, a tower open on one side, heaps with clear ground between. **What most people mean by "ruined"** |
| 0.8 | stumps and corners, a gate or a tower shell |
| 0.9 | what still tells the plan |
| 1 | footings |

The measured shares of wall, height and rubble at each step: "steps" in `lib/lowpoly/profiles/ruin/presets.json`. They were fitted to castles, cottages and town houses; a pavilion or a fence behaves otherwise.

## The parts

| Part | Does | Alone it says |
|---|---|---|
| collapse | takes roof, floors, walls; makes heaps | with little wear and growth: last week |
| wear | the same pictures more worn, bare, mossy and grey; splash and streaks | old and poor, still lived in |
| growth | moss, ivy, grass, ferns, a young tree, in patches | left, not broken |
| soot | over openings and under roofs | burnt |

| Story | Preset |
|---|---|
| stormed and burnt | `siege` |
| walked away from, still sound | `abandoned` |
| a romantic old ruin | `old` |
| the wood has it back | `overgrown` |
| used as a quarry | `robbed` |
| looked after, mown | `kept` |

Take a preset for a story, the number for a slider in a game, parts for "standing but green" (`--collapse 0`). A part you give wins over the preset; `--amount` beside a preset is refused, so for "mostly ruined and overgrown" say `--preset overgrown --collapse 0.75`. A part that you leave out next to other parts counts as 0; with nothing
given at all the amount is 0.4.

More settings, all in `lp ruin --help` or the table `KEYS` in `lib/lowpoly/ruin.py`: `seed`; `biome` (temperate, swamp, jungle, autumn, desert, snow, cave); `weak_deg`, the side that goes first (0 is +X, 90 is +Z); `sides`, where the stones fell;
`kept`, how much of them still lies there; `spare`, pieces that must stay; `spread`, how unevenly a site ages (one corner first). Written as options, `--weak_deg 90`.

## How it falls, so that you can judge it

- A breach opens at **one place** and widens. Corners, gates, gables and chimneys stand longest; what a wall held goes with it: frames, bars, doors, upper storeys, turrets.
- The broken edge steps in courses, and shows the wall's full width as rough core.
- **Rubble lies under its own breach**, about as much as is missing less what was carted off.
- Growth follows ledges, joints, the damp side and heaps, with bare stone between, and never closes a door.
- At the end the support check judges what is left, and takes away what nothing holds.

Good signs from above: you can still say what it was; one tall broken piece is the landmark; the floor of the court is clear enough to walk. Bad signs: an even coat of green, a tooth-edged wall top all round, rubble with no breach over it.

## Then

- **Check** a building: `lp scn check`, about 2 minutes for a ruined house, so in the background, adds `ruin.stands`, `ruin.way` (doors one can no longer use; often right when a breach is the new way in), `ruin.clear`, and
  `ruin.colliders`: a door open in the picture that the exported colliders close to a figure. `scn.orphans` (a piece nothing holds) turns up now and then: another seed, or report it.
- **Furnish after the collapse, age the furniture after that.** The composer draws the court from the ruined scene, with what is gone, fallen and overgrown. Then age the things;
  the walls, a ruin already, are left alone: `lp ruin full/scene.json full_aged --collapse 0 --wear 0.9 --growth 0.8`.
- **Cost**: about 1.3 times the sound building; a small house up to 900 triangles more, because its rafters come into sight.

## Limits

- Timber houses with jutting storeys lose both upper infills at once from about 0.3 on, and the bare frame stands.
- At 0.9 a tower may keep one slim finger at full height. Another seed.
- Other biomes change density and colour of the same temperate plants; there are no vines or strangling roots yet. Only temperate was looked at closely.
- Checks of pictures (`mat.repeat`, `mat.mark`, `mat.levels`) warn on most ruins: stains and moss are marks. Judge them by eye.
- A ruin keeps to 8 materials: the least seen are drawn as their nearest relation.
- Ivy hides with the storey it climbs; a stump stands at least as high as its plinth.
- Colliders follow what stands: boxes for walls, `collide.mesh` for rubble and broken floors. Stairs that broke are `climbable: false`; the floor above them may then have no way up.
- `lp ruin` on a scene needs a folder other than the scene's own.
- A far building (`"detail": "far"`) is refused: ruin the full one.
- The sound and the ruined building are two files. There is no morph between them; for a slider in a game, make three or four steps and swap.

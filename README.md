# lowpoly-modeling

A Claude Code plugin for building and checking low-poly, game-ready assets in the style of late-90s and early-2000s RPGs. Ten skills and one command, `lp`:

- `skills/lowpoly-scene/`: where a whole scene, map or picture starts: it splits the request into assets, sends each to the skill that owns it, sets scale, camera,
  light, palette and budgets once, says how the parts are joined, and has the rules for light and fog.
- `skills/lowpoly-core/`: the method every model with a skeleton shares: the reference set and measuring against it in every view,
  budgets, one-skin topology, rigs and weights, the texture method (seams, density, stretched faces, the engine's lights),
  temperament, the motion checks, and the failures that recur in any build. The next two load it.
- `skills/lowpoly-animals/`: what is particular to animals, on top of the core: body plans, limb joins, feet, heads, coats
  and skins, gaits. `references/parts.md` indexes the body parts the builds have solved (wings, beaks, jaws, feet, tails,
  manes, skins) as modules, the groundwork for composite and fantasy animals assembled from real parts;
  `references/reptile-skin.md` is the standard for a reptile's hide.
- `skills/lowpoly-characters/`: humans and humanoid races built on the human base: measuring a body against a survey, the
  torso and limbs from muscle, body types as morph targets and blend spaces, the head's planes, ears, eyes and mouth,
  hands and thumbs, joints that fold with soft tissue meeting, a character's charts and recolour options, hair of types 1 to 4 (straight, wavy, curly and coily),
  how two-legged enemies look, run, wait and die (`references/enemy-motion.md`), light versions for crowds (`references/crowd-models.md`), and
  `references/races.md` for orcs, ogres, trolls, goblins, dwarves and elves from the real anatomy each borrows. Its case
  study is the first player character, a median man.
- `skills/lowpoly-effects/`: spells, projectiles, hits, explosions, auras, trails, dust, smoke, fire, water and weather as
  data: a JSON descriptor of a few layers, sprites made from formulas, a seeded simulation defined exactly so that a viewer
  and an engine play the same thing, a renderer over three grounds, and checks against measured ranges.
- `skills/lowpoly-scenery/`: trees, bushes, grass, mushrooms, rocks, crystals and logs as species: hand-shaped bases with
  sockets, a pool of parts and ranges, grown by a seed (exactly defined, so an engine can grow the same ones) into one mesh and
  one cut-out texture; a renderer from the game camera, a grove view, checks and an export for engines. Buildings and objects are species too, so all of it shares one format.
- `skills/lowpoly-structures/`: houses, halls, towers, palaces, castles and camps from a named style or a mix, ruins at any strength, and kits of pieces that meet on a grid.
- `skills/lowpoly-terrain/`: ground as data: levels, cliffs, ramps, paths, streams, ponds and shores, up to four pictures blended with torn borders, and where plants may stand.
- `skills/lowpoly-objects/`: furniture in matching sets and common things (barrel, pot, tool, weapon) from a style file.
- `skills/lowpoly-compose/`: what belongs in one room, yard, street or camp, how many, where and what is missing; `lp compose` places it,
  a separate judge checks it, and `agents/place-composer.md` does one place on its own

## Make something

Say what you want in Claude Code; the skills load by themselves. By hand, or to see how the parts meet: `skills/lowpoly-scene/references/recipes.md` has a furnished house, a ruined
castle on a hill and a village green, each as a few commands to copy. You need none of the tables in `docs/library.md` for that.

```
lp build --styles cottage                            # buildings: which styles there are
lp furnish --styles                                  # furniture and things
lp compose places tavern                             # rooms, yards, gardens: what belongs in one
lp --help                                            # every command
```

A camera other than one from above, a figure of another size, true-scale doors: say it once in a small file and pass it to every command, `lp --settings game.json build ...`. The keys are explained at the head of
`lib/lowpoly/settings.py`; the file belongs in the game's own project. No engine is assumed: `skills/lowpoly-scenery/references/export-files.md` describes the exported files, `engines/` holds optional helpers.

The animal skills' measured ranges come from the shipped animal models of a late-1990s commercial RPG. The character
skill's numbers come from anatomy (a public body survey, clinical and art-anatomy references, biomechanics papers); that
game's human models were measured as era context only. Only measurements are used; no model, texture, file or name from
that game is part of this plugin.

## Install

In Claude Code, with this repository's address on GitHub (`owner/repository`):

```
/plugin marketplace add <owner/repository>
/plugin install lowpoly-modeling@lowpoly
```

Then start a new session. The skills load by themselves when a request fits, and `lp` is on the path of the session's shell. It needs Python 3.8 or newer, and Pillow for
scenery, effects and layers. `/plugin marketplace update lowpoly` fetches a newer version. Remove older copies of these skills from your own skills folder: two sets of the
same guidance contradict each other. The `lp` on the path must be this version too:
`lp build --styles` has to answer with a list. If it does not know `build`, an older installed copy is in the way; run `python lib/lowpoly/cli.py` of this folder instead.

## Tests

`python3 tests/run_all.py` runs every file at once, a process each (minutes instead of half an hour; name a file, such as `test_kit`, to run only that). `python3 -m unittest discover -s tests` runs the same one after another. From this folder: the glTF round trip (`gltf_io.py`), the clip kinds (`lib/lowpoly/clip_kinds.py`) and the death
checks (motion.death_pin, motion.death_slide, motion.death_length with a game's levels file, a death's held end) on a
box-built quadruped written to glTF on the fly; and the effects (`test_fx.py`: known random numbers, exact counts, closed-form motion,
the blends, validation, and an export played back from its own files; the drawing tests need Pillow); and painted cloth (`test_cloth.py`: folds, edges, room for light on pale cloth, the way up in a posed limb). Scenery, buildings, ruins, objects, ground and the composer each have suites of their own (`test_scn_*`, `test_str_*`, `test_ruin.py`, `test_obj_*`, `test_terrain.py`, `test_compose*.py`).

The guidance is tested too (`test_skills.py`): every skill's header parses, so it loads; every reference path, `lp` command, subcommand and option it names
exists; the skills stay short and no two describe themselves alike; the example grounds pass their check; no personal path or commercial game's name is in the repository. `.github/workflows/checks.yml` runs all of this on every pull request, on
Linux and Windows.

## More

- `docs/library.md`: every command with its reports, the library's modules, the measuring tools, the checks by stage, what is still to do in them. For whoever works on the plugin.
- `docs/history.md`: the builds that taught the plugin its rules, and what each one changed.
- `docs/automation-plan.md`: turning the process into a pipeline: an `lp` command, a shared build library, one agent for each stage and a read-only reviewer, hooks that refuse to move on until the checks pass.
- `docs/gait-speed-plan.md`: a plan, not yet built, for gaits from walk to sprint on a speed slider (delete it once it is implemented).

## Not done yet

- **Examples of creatures.** The case studies' build scripts are not bundled, nor is the human base mesh that the character skill adapts: a new character is built from its numbers.
- **A player for effects in the engine.** They export exact descriptions and golden states; the player is still to be written. For what stands still there is a helper for one engine in `engines/`.
- **Ground:** waterfalls, streams that join, overhangs and caves, roads with kerbs, rolling dunes.
- **Building styles:** of the styles described, `lp build --styles` says which are built, rough or not. Styles of living cultures need a look by someone who knows them before they ship in a game.

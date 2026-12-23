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
  hands and thumbs, joints that fold with soft tissue meeting, a character's charts and recolour options, hair of types 1 to 2b (straight to loose waves), and
  `references/races.md` for orcs, ogres, trolls, goblins, dwarves and elves from the real anatomy each borrows. Its case
  study is the first player character, a median man.
- `skills/lowpoly-effects/`: spells, projectiles, hits, explosions, auras, trails, dust, smoke, fire, water and weather as
  data: a JSON descriptor of a few layers, sprites made from formulas, a seeded simulation defined exactly so that a viewer
  and an engine play the same thing, a renderer over three grounds, and checks against measured ranges.
- `skills/lowpoly-scenery/`: trees, bushes, grass, mushrooms, rocks, crystals and logs as species: hand-shaped bases with
  sockets, a pool of parts and ranges, grown by a seed (exactly defined, so an engine can grow the same ones) into one mesh and
  one cut-out texture; a renderer from the game camera, a grove view, checks and an export for Unity. Buildings and objects are species too, so all of it shares one format.
- `skills/lowpoly-structures/`: houses, halls, towers, palaces, castles and camps from a named style or a mix, ruins at any strength, and kits of pieces that meet on a grid.
- `skills/lowpoly-terrain/`: ground as data: levels, cliffs, ramps, paths, streams, ponds and shores, up to four pictures blended with torn borders, and where plants may stand.
- `skills/lowpoly-objects/`: furniture in matching sets and common things (barrel, pot, tool, weapon) from a style file.
- `skills/lowpoly-compose/`: what belongs in one room, yard, street or camp, how many, where and what is missing; `lp compose` places it,
  a separate judge checks it, and `agents/place-composer.md` does one place on its own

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
same guidance contradict each other.

## Tests

`python3 -m unittest discover -s tests` from this folder: the glTF round trip (`gltf_io.py`), the clip kinds (`lib/lowpoly/clip_kinds.py`) and the death
checks (motion.death_pin, motion.death_slide, motion.death_length with a game's levels file, a death's held end) on a
box-built quadruped written to glTF on the fly; and the effects (`test_fx.py`: known random numbers, exact counts, closed-form motion,
the blends, validation, and an export played back from its own files; the drawing tests need Pillow). Scenery, buildings, ruins, objects, ground and the composer each have suites of their own (`test_scn_*`, `test_str_*`, `test_ruin.py`, `test_obj_*`, `test_terrain.py`, `test_compose*.py`).

The guidance is tested too (`test_skills.py`): every skill's header parses, so it loads; every reference path, `lp` command, subcommand and option it names
exists; the skills stay short and no two describe themselves alike; the example grounds pass their check; no personal path or commercial game's name is in the repository. `.github/workflows/checks.yml` runs all of this on every pull request, on
Linux and Windows.

## Plans

- `docs/automation-plan.md`: turning the process into a pipeline.
- `docs/gait-speed-plan.md`: a plan, not yet built, for gaits from walk to sprint on a speed slider (delete it once
  it is implemented).
  - **Scripts:** an `lp` command in `bin/`, a shared build library and `targets.json` for every measured range.
  - **Agents:** one specialist per stage and a read-only reviewer.
  - **Hooks:** `SubagentStop`, `Stop` and `PreToolUse` refuse to move on until the checks pass.

## Commands

`bin/lp` (and `bin/lp.cmd` on Windows) runs `lib/lowpoly/cli.py`. Python 3.8 or newer; nothing else, except Pillow for
reading JPEG references in `silhouette_measure.py`, for the layer library (`lib/lowpoly/layers.py`, `lp
layers-selftest`) and for the effects (`lp fx`). `lp --help` has the full usage.

| Command | What it does |
|---|---|
| `lp check <model> [--spec spec.json] [--stage mesh\|rig\|texture\|motion\|all] [--out dir]` | Runs the tools that apply to the spec and judges 94 checks against `lib/lowpoly/targets.json`; writes `report.json`, `report.md` and each tool's raw output; exits 1 on a check at the "fail" level |
| `lp waste <model>` | How the model spends its polygons: rendered vertices per position, each part's share of the triangles against its share of the surface, mirrored construction, and every edge that could be collapsed with almost no change. Run on the untextured blockout (gate 1) |
| `lp contract <spec.json> [--out brief.md]` | Resolves a style contract: the shared profiles in `lib/lowpoly/profiles/` (style, muzzle and eye kinds, species, colour, scale, temperament) layered under the model's own parts, palette and rules; prints the brief every part builder works from (`skills/lowpoly-core/references/contracts.md`) |
| `lp preview <model> [--clip c] [--phase p] [--out dir] [--refs refs.json]` | Six fixed views (3/4 front, 3/4 rear, side, front, rear, top) shaded as the viewer shades them, with a ground line and scale bar; `preview.html` to turn it round and play clips; with `--refs`, `compare.html` sets each view beside its references |
| `lp render <model> [--clip c] [--out dir]` | The head textured and lit, the hindquarters and the walk |
| `lp overlay <model> <refs.json> [--threshold 5] [--out dir]` | The model's landmarks and outlines against each reference's, aligned on two landmarks (optionally rotated), errors in metres and as a share of the span |
| `lp bake-springs <model> <springs.json> <out.gltf>` | Secondary motion (tails, feathers, ears, hair) baked into the clips as rotation keys: spring bones with stiffness, drag, gravity, colliders and the ground; per-clip settings and key counts |
| `lp anchors <joined.gltf> [--sidecar file] [--frames N] [--out dir]` | Attachments that float: every declared anchor's base vertices within 0.5 mm of their parent at the bind and in every frame of every clip, and every component of every layer grounded (linked to the skin, an anchored part or a held grip by gaps of at most 2 mm); exits 1 on a fail |
| `lp height <model> [--bake -1..1 --out out.gltf] [--character file] [--option id]` | An anatomical Height option (per-segment allometry, calibrated to the model's stature): prints the option for `<model>.character.json`, or bakes the model at a slider value with its clips, morphs and weights |
| `lp foot-slide <model> [--clip c] [--speed m/s]` | The ground speed each gait is made for, how long each foot is down and how fast planted feet slide; with a speed, the playback rate it needs, or that it needs its own gait |
| `lp layers-selftest <base.gltf> <out dir>` | Builds one layer of each kind (paint, shell, hanging flap, anchored spike, hair-hiding cap, body variants, viewer options) on any skinned character and checks them in code, the anchor check included |
| `lp scn validate\|build\|render\|grove\|metrics\|vary\|check\|export\|view\|schema`, `lp scn-textures <out> [--check]` | Scenery (`skills/lowpoly-scenery/`): is the species sound; one instance as a model; several seeds from the game camera with a figure, and the near-camera fade; many copies on plain ground; the numbers; many versions of one tree or rock from ranges on the shapes themselves, checked and the most different kept; scn.* checks against its kind's, style's and biome's ranges (`profiles/scn/`) and nothing floating over 40 seeds; baked variants, trunk with sockets, parts, sidecar and golden states for an engine; a live page of any pieces (seeds, grove, parts, sockets, wind, camera fade); every key; the texture motifs |
| `lp build <request.json> <out>`, `lp build --styles` | Houses, halls, towers, whole sites in a named style or a mix of up to three; prints whether it stands |
| `lp furnish <request.json> [species.json \| folder]`, `lp furnish --styles \| --types \| --parts` | Furniture, matching sets and common things in a named style (`skills/lowpoly-objects/`) |
| `lp ter validate\|render\|check\|export\|schema` | Ground (`skills/lowpoly-terrain/`): is the plan sound; pictures from the game camera and a map, with `--with yes` the plants and buildings on it; joins, cracks, slopes, budget and reach; chunks, collision, blend weights, masks and places for an engine; every key |
| `lp ruin <species.json> <out.json>`, `lp ruin <site/scene.json> <new folder>` | The same thing aged or broken: `--amount`, or `--collapse`, `--wear`, `--growth`, `--soot` apart; a whole scene at once |
| `lp compose draft\|solve\|check\|sheet\|scene` | What belongs in a place and where (`skills/lowpoly-compose/`); `scene` sets it down as models, inside a building or a site |
| `lp scn scene <scene.json> --out <dir> [--at x,z --wide 8]`, `lp scn kit`, `lp scn bundle` | Pictures of a whole scene, or one close up; building pieces that fit; one folder for an engine (`engines/README.md`) |
| `lp fx validate\|render\|metrics\|check\|export\|view\|schema`, `lp fx-textures <out> [--check]` | Effects (`skills/lowpoly-effects/`): is the descriptor sound; frames over a dark, a mid and a light ground with a figure or a model in its clip; the effect in numbers; 32 fx.* checks against its family's and kinds' ranges (`profiles/fx/`); the resolved descriptor, textures and golden states for an engine; a page that plays effects live; every key; every sprite, and with `--check` each against its target ranges |
| `lp export-viewer <dir> <id> <out.gltf>` | Converts a model from the viewer format the tools were first written for |

The spec (`lp --help`) says what the model is, so only the checks that apply run: body plan (a `flyer` skips the standing
checks; a `humanoid`, a person or humanoid race, skips the animal leg rules, while a `biped`, a two-legged animal, keeps
them), skin, feet, tier, eye (`"eyes": "glow"` for a pupil-less glow), open edges by design (`"cards"`), the references
(`"refs"`, `"ref_parts"`), a survey table for a body (`"measurements"`) and `"hero": true`, which makes the reference
checks fail instead of warn.

## Library

- `lib/lowpoly/build.py`: the half-model builder: arcs, strips, holes and loop bridges for the left half, `mirror_and_weld`,
  per-piece winding, a one-UV-per-vertex mirrored pelt, `pose_x` for an off-centre bind pose, `to_model` for `write_gltf`.
  `python -m lowpoly.build` runs its self-test.
- `lib/lowpoly/gltf_io.py`: glTF 2.0 in and out (.gltf with .bin, or .glb): skin, rest pose, clips, texture. A .bin that
  doesn't match its .gltf is refused.
- `lib/lowpoly/rig_parts.py`: the head, limbs and feet read from the rig (bone names, else the rig's shape), shared by the
  tools that once guessed them from the height.
- `lib/lowpoly/spring_bake.py`: the spring-bone baker behind `lp bake-springs` (the VRM spring-bone method, written from its
  description).
- `lib/lowpoly/animate.py`: building blocks for clips that read as alive: quaternions, a two-bone limb solved in three
  dimensions (a pelvis that turns and shifts over planted, pivoting or stepping feet), and timing curves (ease, overshoot,
  a damped settle, a lag down a chain). `python -m lowpoly.animate` runs its self-test.
- `lib/lowpoly/layers.py`: outfits, armour, gear and weapons as layers over one bare skinned character (paint layers in
  the base's UVs with mask overlays, skin-following shells, free pieces in a shared atlas with contact-point packing,
  body hiding as body variants, the viewer's Outfit and slot options, supersampled painting), the fit helpers
  (`conform`, `morph_clear`, `hang_rigid`, `rigid_morph`, `trunk_strap_weights`), worn-pigment paint helpers and the
  layer motion check. Needs Pillow. `python lib/lowpoly/layers.py --selftest <base.gltf> <out dir>` (or `lp
  layers-selftest`) runs its self-test. The rules: `skills/lowpoly-characters/references/outfits-and-layers.md`.
- `lib/lowpoly/anchor.py`: attachments declared and seated at every base point (`anchor`, `seat`: sunk 1.5 mm into the
  parent with its weights and morph deltas) and the anchor and orphan check behind `lp anchors`. Standard library only;
  `layers.py` re-exports it.
- `lib/lowpoly/stature.py`: the Height option behind `lp height` and the viewer's skeleton slider: per-segment allometry
  from adult survey data (legs most, the head least), calibrated per end to the model's stature.
- `lib/lowpoly/scenery.py`: the species descriptor, its shapes, sockets and seeded assembler; its docstring is the contract a port follows.
  Standard library only. `scn_vary.py` turns a species and a number into a descriptor with shapes of its own (seeded shapes) and picks the ones that differ.
  `scn_render.py` (Pillow) draws it, `scn_metrics.py` measures it or any static model, `scn_textures.py` draws the
  atlas (54 painted motifs, 14 seasons and gems, each judged against its class's ranges), `scn_cli.py` is behind `lp scn`. `gltf_io.read_scene` and `write_scene` hold static models: several nodes,
  sockets as empty nodes, alpha test, colours. `tools/scn_asm.js` is the assembler in JavaScript and `tools/scn_page.html` the WebGL page that `tools/scn_view.py` (`lp scn view`) fills;
  it takes its style, GL helpers and camera controls from `fx_page.html` (the parts marked `// <<<`), and `test_scn_view.py` holds the two
  assemblers together (needs node). `test_scn_vary.py` holds the seeded shapes to their rules; `test_scenery.py` checks the rest, with a second assembler written from the contract (`scn_port.py`).
- `lib/lowpoly/fx.py`: the effect descriptor, its validation, profiles and simulation; its docstring is the contract a player ports.
  Standard library only. `fx_render.py` (Pillow) draws it, `fx_metrics.py` measures it and the sprites, `fx_textures.py` makes the
  sprites, `fx_cli.py` is behind `lp fx`. `tools/fx_sim.js` is the same simulation in JavaScript and `tools/fx_page.html` its WebGL
  player, which `tools/fx_view.py` (`lp fx view`) fills with effects; `test_fx_view.py` holds the two simulations together (needs node).
- `lib/lowpoly/mesh_tidy.py`: removes slivers without changing the shape (welds, quad diagonals, mirrored stitching).
- `lib/lowpoly/targets.json`: every measured range the checks use, with its stage, level, what it applies to and the
  reference that explains it.

## Tools (`lib/lowpoly/tools/`, each prints its usage with `--help`)

| Area | Tools |
|---|---|
| Views | `preview.py` (behind `lp preview`), `lit_view.py` (viewer-shaded close-up at any angle), `head_views.py` and `head_textured.py` (the head untextured and textured), `region_views.py`, `walk_sheet.py` |
| References | `measure_overlay.py` (behind `lp overlay`), `ref_overlay.py` (draws a side view over a reference), `silhouette_measure.py` (dense outline measurements from a dead-on reference image) |
| Mesh and motion | `self_cross.py` (parts passing through each other, `--where`), `visible_area.py`, `thin_triangles.py`, `edge_angles.py`, `limb_widths.py`, `foot_study.py`, `stand_study.py`, `rig_study.py`, `topo_study.py` (behind `lp waste`: rendered vertices, triangle shares by part, mirrored construction, edges that shape nothing), `jaw_study.py` (the gape in every clip, modelled or painted teeth), `rear_study.py` (the haunch outline from behind: bulge, notch, corner), `leg_bend_study.py` (joints bent backwards, joint rings pinching, skin stretching along the legs, paired legs in lockstep, in every clip), `motion_quality.py` (whether each clip moves as a body with weight: parts all peaking at once, chains out of order, still bones, a head fixed to the trunk, feet that never shift or that slide, dead holds, mirrored limbs, the pelvis and chest in a gait; `--detail` lists every bone; behind `lp check`'s liveliness checks) |
| Texture | `uv_study.py`, `uv_reuse.py`, `body_study.py`, `skin_study.py`, `region_detail.py`, `eye_study.py`, `nose_study.py`, `ear_study.py`, `head_detail.py`, `foot_detail.py` |
| Characters | `body_measure.py` (a humanoid measured as a person against a survey table; behind `lp check`'s body.* checks), `character_view.py` (the character viewer: tone, morph and skeleton options, style options as picture cards whose choices can move other options and start a clip (an Outfit), clip blend spaces, orbit, pan and zoom; reads `<model>.character.json`) |

## Checks, by stage

- **Mesh:** budget per tier, closed skin (minus declared cards), loose pieces, slivers, feet, thighs, the overlay against the
  references, the reference set itself (`refs.views`, `refs.parts`, `refs.detail`: every view and named part has a
  measurable, dense reference), and a humanoid's body against its survey table (`body.*`).
- **Rig:** bones, blended corners.
- **Texture:** seams, stretch, coat layers (fur) or skin type, eyes, nose, limb detail and brightness.
- **Motion:** the walk's duty and lift, standing balance and planted feet that don't slide (not for flyers), parts crossing
  in any frame of any clip (a blend-space variant clip judged on its own morph body), joints bent backwards, and the animal
  leg rules (not for humanoids).

## Still to do

- `ref_overlay.py` (the drawing overlay) should flip a reference that faces the other way, as `lp overlay` does.
- The renderers now shade as the stand-in viewer does (three.js, Lambert); neither is checked against the game's own
  lighting.
- `body_study.py` reads its torso from the bind pose's middle band, so wings or a mane inside that band, or a small torso
  between spread wings, distort the coat checks.

## Not done yet

- **Examples of creatures.** The case studies' build scripts are not bundled, nor is the human base mesh that the character skill adapts: a new character is built from its numbers.
- **A player for effects in the engine.** They export exact descriptions and golden states; the player is still to be written. Everything that stands still has its Unity importer in `engines/unity/`.
- **Ground:** waterfalls, streams that join, overhangs and caves, roads with kerbs, rolling dunes; a whole site or composed place set on a patch by the tools (put them together in the engine).
- **Building styles:** of the styles described, `lp build --styles` says which are built, rough or not. Styles of living cultures need a look by someone who knows them before they ship in a game.

The builds that taught the plugin its rules, and what each one changed: `docs/history.md`.

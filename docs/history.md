# The builds behind the rules

- **Red fox (2026-11-21):** built from the animal skill alone (before the core was split out), with no game reference.
  See `skills/lowpoly-animals/references/case-study-fox.md`. It passed the skill's checks. The gaps it found are folded into
  the skill: the scripts weren't bundled (they are now), the overlay's orientation, the stand-in renderer's brightness, painting texels
  from their 3D points, and where to find reference plates.
- **The agent trial (2026-11-21 to 22):** three builders (a Nile crocodile, a bald eagle, an emperor scorpion) worked from the
  plugin alone, with a reviewer and the person between rounds. `docs/agent-trial-findings.md` has the patterns and what was
  built from them (`lp preview`, `rig_parts.py`, `lp overlay`, `lp bake-springs`); `docs/agent-trial-log.md` has every
  friction point.
- **The bats (2026-11-22 to 23):** a docile flying fox and a hostile giant vampire bat, the first membrane wings and the
  first temperament pair (`skills/lowpoly-core/references/temperament.md`). They drove `mesh.loose`, `motion.crossings`, the claw, ear, jaw,
  glowing-eye and white-coat guidance, and the per-clip spring settings.
- **The housecat QA (2026-11-23):** the oldest build re-checked against the newer checks and guidance; it led to the
  reference checks (`refs.*`), the dense measuring tool and the preview's viewer-matched shading (two post-mortems).
- **The alicorn (shipped at round 13, 2026-11-23):** the first fantasy animal assembled from parts (a horse, a swan's wings,
  a horn, a mane). Its wing and flight lessons are `skills/lowpoly-animals/references/parts.md` ("Wing on a quadruped")
  and `references/locomotion.md` ("Flying on a winged quadruped"); its swap overlap drove `motion.pieces`.
- **The gorilla (hostile, 2026-11-23):** a knuckle-walker and a threat display; it shipped a docile eye from a sentence in
  its rules, which led to the `temperament/hostile` profile and the hostile-eye warning in `lp contract`.
- **The small-tier housecats (2026-11-23):** the flame point and blue point at about 280 triangles, now the standard for
  animals about a housecat's size (`scale/small-animal`), with boot-shaped paws.
- **The eagle's head (2026-11-23 to 24):** rebuilt from the user's concept images; feathers painted at about 0.03 detail,
  the beak as smooth horn kept clear of the feather strokes.
- **The Komodo dragon (hostile, 2026-11-23 to 24):** nine texture rounds, measured against two reference reptiles' bellies
  mapped onto their meshes. Its lessons are `skills/lowpoly-animals/references/reptile-skin.md`: plates in a surface grid
  (not domes), the head's beads on the back and feet, broad crossfades, colour matching by measurement, and the
  underbelly as soft rolls contoured to the muscle. The hostile mobs' jaws were opened about 30% wider at the same time,
  and the glow eye sized to the face (0.09 of the head's width on a short face, 0.12 on a long or broad one).
- **The dragon-prep builds (2026-11-24):** five builders, each with a focus study, after a full QA of the plugin (which fixed
  `limb_widths` reading a hip bone as the thigh, and led to `eye.size` leaving horns out of the height and noting a stale
  spec eye size). A greater kudu (horns), a green iguana (crest spines), Temminck's ground pangolin (overlapping armour and
  a curl), a mute swan (a long neck) and a hostile Kodiak bear (heavy legs and feet, the aggressive stance, rearing). Their
  lessons are the "Horns", "Crests, spines and frills", "Overlapping armour" and "Long necks" modules in
  `skills/lowpoly-animals/references/parts.md`, the heavy legs and plantigrade feet in `limbs.md` and `feet.md`, and the
  aggressive stance and rearing in `skills/lowpoly-animals/references/rearing.md`.
- **The player character (2026-11-26 to 27):** a median man from a body survey, with thin and muscular morph targets,
  skin-tone and hair-colour options, and idle, run and attack clips, reviewed round by round in the character viewer. It
  is the `lowpoly-characters` skill's case study (`skills/lowpoly-characters/references/case-study-human-male.md`), and
  drove the character tier, the `humanoid` body plan, the body.* checks, `body_measure.py`, `character_view.py`, the
  helper bones where soft tissue meets, and judging variant clips on their own morph body.
- **The goblin (2026-12-17 to 18, thirteen rounds):** a hostile humanoid race re-proportioned from the human base, with
  four outfit classes (a scout, a berserker, a shaman, a runt) built as layers over one bare body. It drove
  `lib/lowpoly/layers.py`, `anchor.py` and `lp anchors`, `stature.py` and `lp height`, the Outfit choice that moves every
  slot and starts the class's idle, and the lessons in `skills/lowpoly-characters/references/outfits-and-layers.md`
  (the conforming fit, hanging flaps and the legs, anchors, one object one mesh, skull helms), `body.md` (the muscle cap
  and Height), `texture.md` (painted muscle, worn pigment), the closed-mouth snarl and the humanoid glow eye.
- **The goblin crowd (2026-12-22):** two of the goblins by the hundred in an engine test. Their run skated at a crowd's speed, copies looked
  alike and stood inside each other, and thin grass sparkled. It drove `skills/lowpoly-core/references/crowds.md`, `lp foot-slide` and the
  `centroid` rule in `skills/lowpoly-scenery/references/formats.md`.
- **Clothes that read as cloth (2026-12-23):** the first character's outfit looked "quite flat like body paint". A linen shirt, wool
  trousers, leather belt and boots and the bare neck, arms and hands were painted again, after the chart under them was mended
  (shoulders stretched 23 to 1, a thumb folded to a line, hips over the belt). It drove `lib/lowpoly/cloth.py` and
  `skills/lowpoly-characters/references/clothing-and-skin.md`. Then six tops, six bottoms, seven kinds of shoes (sandals among them,
  which took a rounder foot) and five belts to mix, or none of each, each slot with its own row of colours, which drove the viewer's `color` option,
  its six masks, the `off_with` rule, its phone layout and the guide's section on designs and colours.
- **The six men's hairstyles (2026-12-20 to 22, 38 rounds):** a layered spiky cut, a two-block cut, two shaggy cuts, long waves to the
  chest and a short side part, straight to loose waves (types 1 to 2b), each read off a photo or a ten-view sheet and judged by the
  reviewer. They drove `skills/lowpoly-characters/references/hair.md`.
- **The four hair types (2026-12-23 to 24):** six cuts (a textured crop, a low fade, a quiff, a burst fade, a classic taper, a long top), each in
  straight, wavy, curly and coily hair, read lock by lock off a sheet per type: 24 hairs of 1,086 to 1,978 triangles. Curls went from
  "drawn on spaghetti" to shapes in the mesh, coily hair from many flat clumps to fewer, larger ones with dark gaps, and straight and wavy
  locks stopped running together once only the seen patch of each was built. They drove the guide's type names, its constructions D to F,
  "Curls", "Coils" and "Light and dark, for every type".
- **Structures, ground, objects and the composer (2026-12, five sections in parallel):** two game kits measured for how their buildings, ground and
  furniture are put together, then generators of our own: `lp build`, `lp ruin`, `lp ter`, `lp furnish`, `lp scn kit` and `lp compose`, all on the scenery
  format, with a support judge that refuses what could not stand and a Unity importer. For ground the measurements turned an assumption round: old game
  ground is not rolling, three quarters of it is exactly level, with sharp steps between, and its borders are hard and torn (`skills/lowpoly-terrain/`).
- **The will-o'-wisp (2026-12-23):** the first creature whose effects (flame, burst, death) hang on its own bones. `lp fx export` could only
  pose effects on the standing figure, so it couldn't export them; it drove `lp fx export --model --clip`.
- **Nine goblins (2026-12-20 to 24):** the five classes again, three elites and a boss, taken through new heads, bodies, feet, clothes, shoulder armour, light versions
  and motion, with the reviewer turning rounds down on the way: folds like "an unintended harsh line", a pad like a coin, weapons cut at the fist, a run "like Goofy" and
  then one "too stiff now", twitching idles, deaths "extremely unrealistic". They drove `skills/lowpoly-characters/references/enemy-motion.md` and `crowd-models.md` beside it, "Enemy
  faces", "Nothing is outlined, and no fold is a line", "Shoulder armour", the filled hand and the clawed foot, and `skills/lowpoly-effects/references/creatures.md`. Three
  older rules went: idles of 2 to 4 s with quick head turns, sharp dark lines round the eyes and mouth, and a mesh for every diagonal strap.
- **The male face again (2026-12-22):** four faces that read as robotic, alike, old or drawn on, reworked with 20 sliders whose ends come from surveys. It drove "A man's face that is not a
  robot, a twin or an old man" in `skills/lowpoly-characters/references/head-and-face.md` and the cap on a muscular neck.

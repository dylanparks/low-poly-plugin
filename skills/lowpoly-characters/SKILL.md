---
name: lowpoly-characters
description: Build or critique a low-poly, game-ready humanoid character (a human, or a humanoid race built on the human base such as an orc, ogre, troll, goblin, dwarf, elf or a walking skeleton) in the style of late-90s/early-2000s RPGs. Use when generating a person or humanoid mesh in code, adapting the human base to another race or body type, building hair from a photo or a sheet (straight, wavy, curly or coily), texturing a face, skin or hair, rigging hands and joints, or animating an idle, run, attack or death of a person or a two-legged enemy, or making a light version for a crowd, or when a character's face, jaw, ears, hands, armpits, elbows or knees look wrong. Also covers hands, hair, body types, outfits, armour, helmets and weapons as layers, recolour options and a Height option. Loads lowpoly-core for the shared method. For a scene with a person in it among other things, start at lowpoly-scene.
---

# Low-poly humanoid characters (late-90s RPG style)

**Load `lowpoly-core` first.** It holds the method this skill builds on: the reference set and measuring (§1 there),
budgets (§2), one-skin topology (§3), rigs and weights (§4), the texture method (§5), the motion checks (§6) and the checks
in code. Section numbers here are this skill's; "lowpoly-core §n" names that skill's.

**What the numbers come from.** Anatomy first: a body survey (ANSUR II, 4,082 US Army men, public), clinical and
art-anatomy references for the face, ears and hands, and biomechanics papers for the joints and gaits. Every rule was
built and checked on the plugin's first player character, a median man (`references/case-study-human-male.md`), with a
reviewer looking at it in the viewer from every side. The reference game's human models were measured as era context
(how much a face is modelled versus painted, how a jaw is cut); they are named generically and are never a target.

**This is a base to adapt.** The human build is written as rings, a body-type parameter and parts built from parameter
sets (the ear, the thumb), so an orc, ogre, troll or goblin is a change of proportions and shapes on the
same construction. `references/races.md` says what to change and what to keep for each.

**An enemy or a creature on two legs** starts at `references/races.md` (its body), then "Enemy faces" in `references/head-and-face.md`, `references/outfits-and-layers.md`, and
`references/enemy-motion.md`; seen by the hundred, also `references/crowd-models.md`.

**The tags.** **[decided]**: a decision of the reviewer this plugin was built with. Working for them, keep it until they change it. Working for anyone else, it is the default to offer, in one question for
the whole game (do enemies glow, is there metal, who gets effects), not one for each rule. **[measured]**: read off anatomy or a build. **[ours]**: it worked, others may.

**Reference files** (read the one for the step you are on):

| File | What it holds |
|---|---|
| `references/body.md` | measuring a body against a survey; the torso's rings; limbs from muscle; the neck, shoulders, armpits, deltoids, lats and glutes, judged standing; body types as morph targets; the muscle cap from real girths; Height by per-segment allometry; a bare foot with toes, heel and claws |
| `references/head-and-face.md` | the face's thirds and fifths, the profile, the head's planes, the jaw and chin, the throat, ears, eyes, brows and mouth, nothing outlined and folds that are shade and not lines, enemy faces (scowl, self-lit eyes, a class apart from a class, an elite from a common one), a man's face that is not robotic, old or drawn on, sliders, triangles where they show, and faces of different populations from measured means |
| `references/hands.md` | the mitten hand, the thumb's anatomy and joints, the hand at rest, in a fist and on a grip, and the filled hand of a crowd model |
| `references/joints-and-motion.md` | single-hinge knees and elbows, helper bones where soft tissue meets, contact versus crossing, a player character's idle, run and strikes, blend spaces |
| `references/enemy-motion.md` | how two-legged enemies run, wait and die: a personality for each type, speed as a share of the player's, loose but not a clown (head and elbow in degrees), heavy gear carried low, calm long idles, falls from the body's own weight, two-weapon and heavy swings, judging a clip by the hundred |
| `references/crowd-models.md` | a light version of a finished character at half its triangles for crowds: what to merge, flatten and paint, filled hands, nothing floating, comparing it with the full one |
| `references/hair.md` | hair of types 1 to 4 (straight, wavy, curly, coily) from a reference: naming the type first ("low fade, 3a"), what changes with it, reading a sheet or a photo, six ways to build it as one surface, waves, curls and coils, light and dark that holds on every hair colour, painted fades and hairlines, long ends resting on the body and moving, budgets and checks; what no build has tried yet |
| `references/texture.md` | a character's charts, seams between regions, paint placed by where the skin faces, recolour masks and tone ramps (shared texels, the eye, over-bright light), a plain hair shell painted along its flow, the ear as an attached piece, faces and hairstyles as parts, matching the skin of two builds |
| `references/clothing-and-skin.md` | painted clothes that read as cloth and not body paint (`lib/lowpoly/cloth.py`): edges with a lip and a shadow, folds from where cloth is held, light that holds in motion, linen, wool, leather, hide, fur, cord and metal, bare skin and hands to match the face |
| `references/outfits-and-layers.md` | clothing, armour, helmets, gear and weapons as layers over a bare base (`lib/lowpoly/layers.py`): paint or mesh, the conforming fit, hanging flaps and the legs, straps, anchored attachments (`lp anchors`), shoulder armour round the whole shoulder with its rim and strap, held weapons as one shape through the hand, the head slot's hair rules and budgets, animal-skull helms, the layer checks, a primitive gear style |
| `references/races.md` | adapting the base: ogres, trolls, orcs, goblins, dwarves, elves, from the real anatomy each borrows; what nine goblin classes settled, as a table to start from |
| `references/common-failures.md` | faults by what you see (folds, thumb, ears, seams, hair, floating gear, hovering cloth), cause and fix |
| `references/case-study-human-male.md` | the first character, round by round, and a second round grafting a head with face and hairstyle options onto it: every fault the reviewer found, its cause and the fix |

## 1. The character's references

The reference set and its views are lowpoly-core §1; for a character:
- **A body survey for the proportions.** ANSUR II's medians (or another survey's) for heights, breadths, depths, girths and
  lengths, written to the spec's `"measurements"` file. `body_measure.py` measures the model as an anthropometrist would,
  over its clothes, and `lp check` judges it (body.median at most 4%, body.worst at most 15%; a girth over clothes may run
  8% over). A race starts from the human survey and scales it by the race's analog (`references/races.md`).
- **Anatomy plates** for the skeleton and the muscles in front, side, top and back views; the head's planes (Loomis,
  Reilly, Proko's planes of the head); clinical norms for the face's profile, the ear and the jaw; the hand's joint
  ranges.
- **Photos and drawings from the reviewer** win over a rule when they show the specific character. A sketch of a hairline
  or a fist is a reference: measure it.

**The spec, the character file and the viewer.**
- **The spec** (`lp --help` has every key) for a person or humanoid race:
  `{"tier": "character", "body_plan": "humanoid", "feet": "shod", "skin": "cloth", "standing_clips": ["stand"],
  "measurements": "refs/measurements.json", "profiles": ["style/late-90s-rpg"]}`. `"body_plan": "humanoid"` is a person
  or a humanoid race; `"biped"` is a two-legged animal (a theropod, an ostrich) and keeps the animal leg rules. `"feet"`
  is `"shod"` in boots or shoes; `"skin"` is what covers most of the body (`"cloth"` when dressed).
- **`<model>.character.json`**, beside the model, lists what a player can change: tone options (a mask, the painted
  colour and a ramp), color options (the same with swatches: a garment's dyes, apart from its design), a morph option for the body type, `"clip_blends"` for the clips that vary with it, a Height
  option (`lp height <model>` prints it, `lowpoly/stature.py height_option`; `references/body.md`, "Height": a `skeleton` option, each segment scaled by its allometric exponent, legs
  most and the head least, so one rig, its clips and every worn layer serve every height), and style
  options shown as picture cards (a face or a hairstyle: a whole model, or a morph target, a texture and masks, or an
  attachment with its overlays, which combine across options; `references/texture.md`, "Faces and hairstyles as parts";
  `references/joints-and-motion.md`; the format is in `character_view.py --help`).
- **The viewer:** `python lib/lowpoly/tools/character_view.py <model.gltf>` writes `character/character.html`, one
  self-contained page with the options' sliders, the clips and their blends, orbit, pan and zoom. Review every change in
  it at every option's extremes. `lp preview` still gives the six fixed views for a report.
- **Body measures:** `lp check` runs `body_measure.py` when the spec names `"measurements"`. The file is the survey's
  medians in metres, grouped: `{"heights": {"stature": {"median": 1.755}, ...}, "head": {...}, "torso": {...},
  "arm": {...}, "leg": {...}}`, with ANSUR II's measure names (`body_measure.py --help`). Each measure past ±6% (a girth
  over clothes +8%) counts in body.past.
- **Morph targets:** build the mesh once per body type with the same vertices in the same order, and write each as a
  morph target on the model's first sub-mesh (`subs[0]["morphs"]`: a name and the per-corner position deltas from the
  median, which `gltf_io.write_gltf` writes as glTF morph targets).

## 2. Budget and parts

The `character` tier (lowpoly-core §2): 400-720 vertices, 760-1400 triangles, 24-44 bones (a 32-bone skeleton and ten
helper bones at the folds, §4). A human with a face, hands
and joints that read as human, and modelled hair, takes nearly all of it: the first build ended at 707 vertices, 1398
triangles and 42 bones.

- **Pieces.** One closed skin for the body and head, its clothes painted on it and shaped into its rings
  (`references/body.md`, "Clothes, boots and feet"). The ears are separate closed pieces whose edges sink into the skin
  (lowpoly-core §3, rule 1; `mesh.loose` reads 0 when an edge passes through). The hair is a separate piece too: one surface
  whose open edge lies on the skin, that edge declared as the spec's `"cards"` (`references/hair.md`). With several hairstyles
  the hair is a swappable attachment, so a hairstyle costs one piece whatever the number of faces.
- **Outfits are layers, never baked** when a player can change them: the base is bare (skin and one plain underlayer,
  or the painted outfit a character wears with no armour equipped, which is never geometry),
  thin clothing is paint over its UVs, and only what leaves the silhouette is a mesh, fitted to the skin and seated where
  it attaches (`references/outfits-and-layers.md`). A hero outfit stays at or under about 2.2x the bare base's
  triangles.
- **Where the triangles go.** On the first build the head's skin took 14% of the triangles at 2.5 times the body's
  density, and the hair, a separate piece, another 22%. Move triangles to where the outline turns (the jaw's angle, the cheekbone, a muscle's fullest point) and where
  joints fold; take them from flats hidden by the hair or the clothes (a scalp under hair can be a fan).
- **A dressed, armed enemy goes over the tier,** and that was accepted: nine goblins stand at 1,769 to 3,684 triangles, their light versions at 978 to 1,589. The spec still says `"tier": "character"`; mesh.triangles warns, and the
  notes say why. Hold the bare body to the tier.
- **When the budget is spent,** spend paint before polygons: an ear's antihelix, the mouth's line and the eyes' sockets
  are painted; a rim's thickness or a finger's third joint is what the tier can't buy.

**In the background.** A figure the camera never comes near (one in a scene, one of a crowd far off) is `"tier": "background-character"`: 160-400 vertices, 300-760 triangles
(working judgement, not yet tested on a build). Say in the notes that it is one. An enemy that comes at the player by the hundred is not one: it keeps its rig and clips (`references/crowd-models.md`). These lines then override the rest of this skill, core and the race file:
- take look and build from the picture or the request, proportions from `references/races.md` or the survey's median; ask nothing, gather no plates. Hostile, with or without glowing eyes, only if the request says so;
- mitten hands without finger joints, ears and mouth painted, hair, ears and clothes one skin with the body or painted on: nothing swaps. What it holds is one rigid piece on the hand's bone;
- one idle, or the one pose the scene shows; no body types, options, finger, toe or helper bones, so 16 to 20 bones;
- the spec is `{"tier": "background-character", "body_plan": "humanoid", "feet": "shod", "skin": "cloth"}`, with no `measurements`;
- read lowpoly-core §2 to §5, here §2 to §4 and, for another race, its paragraph in `references/races.md` with "How to adapt"; no other file until something looks wrong. Closed skin, joints where the bones are, planted feet and `lp check` hold as ever.

## 3. Topology for characters

The general rules are lowpoly-core §3. For a humanoid:
1. **Torso: half rings from the front midline to the back.** Each ring is a superellipse with its own half-width, front
   depth and back depth from the survey, and a squareness: 1 is an ellipse, higher squares the corners toward a rounded
   rectangle, below 1 pinches toward a diamond (a point at angle t is x = half-width × sin(t)^(1/s), z = depth ×
   cos(t)^(1/s)). The waist and hips 1.35-1.4, the chest 2, the shoulders 2.2: seen from above a man's shoulder top is a
   rounded rectangle, and a wide, shallow ring nearer an ellipse (1.35, then 1.9) read as pointed, then as an almond
   (`references/body.md`).
   **Side counts at the character tier:** the torso's half ring 7 points (12 round the body), an arm ring 6, a leg ring
   8 on the thigh, 7 round the knee and calf and 6 at the shin and ankle, the thumb 4. These are more than the animal tiers' (lowpoly-core §3, rule 3): a limb
   the camera follows needs a rounder section, and its folds need points on the inside of the joint.
2. **Limbs from the muscle, not the bone.** Arm rings round their own axis, from a hole between the axilla and shoulder
   rings; leg rings from a loop round the hip. A ring at every mass's fullest point (the deltoid, the biceps, the calf a
   third of the way down from the knee) and at each joint's line.
3. **The head in planes.** Rings at the head's horizontal breaks (chin, lips, nose base, nose tip, eyes, brow, forehead);
   the lower face's rows local to the mouth's barrel, the cheek one plane from the cheekbone to the jaw. Rows wrapped round
   the whole head draw bands across the cheek (`references/head-and-face.md`).
4. **The ear and thumb are parts built from parameter sets**, so a race changes numbers, not the construction; the hair is built
   from its locks, given as numbers.
   The thumb is grown from the palm's skin (it bends: lowpoly-core §3, rule 1). The ears are separate rigid
   pieces set into the skin; the hair is one surface laid on it, or moving on bones of its own when it is long (`references/hair.md`). An animal's ears are closed into its head's skin (lowpoly-animals §5); a person's are a
   separate piece because the head's rings are too few at the side of the skull to grow a shell from, and a piece can be
   placed and shaped by its own measurements.
5. **Build one half and mirror it; break the symmetry after.** Hair is never quite symmetric: a cut that is alike on both sides
   is mirrored, then moved a few millimetres on each side; a side part or a cut that leans is built whole.
   `lp check` mesh.mirror and mesh.sides then warn on the hair alone: say so in the report.
6. **Bind pose: upright and symmetric, the arms in an A-pose** (45 degrees down from level), the palms toward the thighs,
   the feet flat. This is the exception to lowpoly-core §3, rule 7: the shoulder has to deform both up (a punch, a reach)
   and down (the arms at rest), and the idle brings the arms down. The body's measures are taken in this pose.

## 4. Rig and skin weights

The general rules are lowpoly-core §4. The humanoid rig, 32 bones: root, spine, chest, neck, head; per side a clavicle, upper arm,
forearm, hand, two finger bones (the mitten's knuckles and middle joint), three thumb bones (base, knuckle, end joint),
thigh, shin, foot and toe; a weapon mount on the right hand. Then ten helper bones where soft tissue meets
(`references/joints-and-motion.md`).

- **A hinge is one joint.** A knee bends at one ring set on the joint's line, shared between the two bones; the rings
  above and below belong to their own bone. Where the budget leaves no ring on the joint's line (the first build's
  elbow), the two rings either side of it share the bend, each about 0.75 its own bone. Spreading the bend over three
  rings is how an animal's leg keeps its width: on a human it makes a second joint, a block between two creases. (`lp check` leaves the animal leg rules off for
  `"body_plan": "humanoid"`.)
- **Where soft tissue meets in a fold, it touches.** The calf against the hamstrings behind a bent knee, the forearm's
  flexors against the biceps, the arm's inner side against the chest: a helper bone presses the tissue into the fold as
  the joint closes (five a side). In a fist the fingertips meet the palm and the thumb the fingers, by the pose alone. Skin that crosses there is contact, not a
  fault; judge it in the renders. A slit, notch or V where they should meet is the fault.
- **The thumb bends across the palm,** about its own axis, its pad toward the index; it never curls with the fingers.

## 5. Heads, faces and ears

In `references/head-and-face.md`. In brief:
- **Proportions:** thirds about 1 : 1 : 1, the eyes at half the head's height, the rule of fifths across the eyes; the
  survey's head length, breadth, menton-sellion and bizygomatic breadth.
- **Profile:** the chin on the nasion's vertical, the lower lip a few mm behind the nose-chin line, nasofacial angle 30-40,
  nasolabial 90-95, a dip under the lip 4-6 mm deep.
- **Jaw:** the lower edge, menton to gonion, at about 25 ± 5 degrees to the Frankfort line; the gonion under the ear; the
  gonial angle 120-125 in men; a man's jaw stays nearly as wide as its angle until it turns to the chin.
- **Ears:** 64 x 36 mm, standing 23 mm off the head; the top at the brow's outer end, the lobe at the nose's tip, the tragus
  about an ear's length behind the eye socket's rim, tilted back about 20 degrees; seen from the front a C, widest in its
  upper half; joined along a broad root, lit with the head's normals.
- **Paint soft shade, no outlines:** broad soft shadows (the eye's socket, under the nose, under the lower lip); lids, lashes and lips are the skin's own colour in shade, and a fold is soft on
  both sides and gone at its ends **[decided]**; the eye's white never brighter than the cheek (0.65-0.87 of it).
- **Enemies:** a scowl and eyes that light themselves, kept subtle; each class its own; the common one plainer than its elite.
- **Faces of other populations:** from measured means (Farkas; Virdi), each within about one standard deviation of the
  base: vertex moves on the same rings plus paint parameters, so a face is a morph target and a texture.

## 6. Texture

In `references/texture.md` (hair: `references/hair.md`; clothes, bare limbs and hands: `references/clothing-and-skin.md`). A character's texture is one chart per region, each unwrapped round its own axis and shared by
both sides (the head mirrored, the hair in cells of its own, one for each lock), the head and hair at twice the body's density. Every
option a player can change (skin tone, hair colour) is a mask of the texels it recolours plus a tone ramp; shading stays
in the paint, so the recolour keeps it. A strip that mixes two regions' vertices goes wholly to one chart, with the two
paints made to agree on the ring where the seam sits. Muscle is painted as lit and shaded form, war paint as worn,
hand-rubbed pigment, and every painter is supersampled (`references/texture.md`, "Painted muscle and worn paint").

## 7. Animation

The rules that make a clip read as alive, the order to build one in and the liveliness checks are in
`lowpoly-core/references/motion-principles.md`: read it before writing a clip, and research the real motion first for
any clip it has no numbers for (a hit reaction, getting up: "Research the motion before you build it"). An enemy's gait, idle and death are in
`references/enemy-motion.md`. What is
particular to a character is in
`references/joints-and-motion.md`. Every body type gets its own variants of the clips where mass changes the pose (the
idle's arms, the run's arm swing and the calf), blended by the body-type option as a blend space; the checks judge each
variant on its own morph body. A run's feet keep one ground speed (planted, nothing slides), and the game must move the
character at the clip's speed.

## 8. Checklist (before calling it done)

Run lowpoly-core's checklist first (§7 there); then:
- [ ] `lp check` passes, with every warning explained (a deliberate asymmetry, a contact fold, a budget over by choice).
      A joined model fails mesh.closed and mesh.loose by design (open cloth, separate pieces): the bare base passes both,
      and the report says so (`references/outfits-and-layers.md`, "Checks for a layered character").
- [ ] Body measures against the survey (or the race's scaled table): median within 4%, the worst within 15%.
- [ ] Every body type viewed: thin, median and muscular, front, side, back, three-quarters, above and below; the idle and
      every clip played at each.
- [ ] Joints folded in every clip with nothing open where tissue meets: knees, elbows, armpits, the fist.
- [ ] The face against its proportions and profile, the jaw's angle, the ears from the front, side and back.
- [ ] Hair: named by its cut and its type (`references/hair.md`, "The type comes first"); every rule under "What every cut must do" and every line of "Checks" in `references/hair.md`, for each hairstyle.
- [ ] Clothes read as cloth, not body paint: every line of "Checks" in `references/clothing-and-skin.md`.
- [ ] No seam, sawtooth or stray line where two charts meet (the throat, the hairline, an ear's root); every option's
      mask checked at its extremes (the darkest skin, the palest hair), at the eyes and every skin-to-cloth edge.
- [ ] With face and hairstyle options: every combination assembled in the viewer, each hairstyle's overlay checked
      against a full build, and the skin matched from the face to the body at light, mid and dark tones.
- [ ] Every attached part (spikes, feathers, trinkets, clasps, straps) declared as an anchor and seated; `lp anchors` clean on
      every outfit and body: no anchor off its parent in any frame, no floating component.
- [ ] An enemy: every line of "Checks" in `references/enemy-motion.md`; a crowd version: every line of "Compare" in `references/crowd-models.md`.
- [ ] With outfits: every worn piece fitted (gap median <= 6 mm, p90 <= 12; fur and pads median <= 10) and passing the
      layer check on every body's own clips (no new crossings, stretch <= 1.35); nothing spans both thighs below the
      crotch; one physical object one mesh; the hair rule of every head layer checked on every hairstyle.
- [ ] With a Height option: every set baked at both ends (`lp height --bake -1` and `+1`) and checked in motion, with
      the layer check and `lp anchors`.
- [ ] The studies written (what was measured, against what, the numbers before and after), so the next character starts
      from them.

## Common failures

`references/common-failures.md`: what showed, its cause and the fix. Look the symptom up there before changing anything, and read it once before a review.

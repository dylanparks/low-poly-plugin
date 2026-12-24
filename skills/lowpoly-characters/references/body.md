# The body: measured as a person, built from muscle

## Measure it as a person

- **The table.** A survey's medians in metres, grouped (heights, head, torso, arm, leg), in the spec's `"measurements"`
  file. ANSUR II's median man: stature 1.755, acromion 1.439, axilla 1.328, chest 1.289, waist 1.055, trochanter 0.899,
  crotch 0.845, mid-knee 0.487; head 0.200 long and 0.154 wide; chest 0.289 x 0.253 (girth 1.056); waist 0.325 x 0.234
  (0.937); hips 0.344; biceps 0.357 (flexed), forearm 0.310, wrist 0.176; hand 0.193 long, 0.088 across; foot 0.271 x 0.102.
- **How it is taken.** `body_measure.py` slices the skin as a tape measure goes round it (the convex outline of a level
  slice; the arm square to its own axis), over the clothes, in the bind pose. The first build: 2.3% median, 11.8% worst.
- **A race** scales this table by its analog's proportions (`races.md`) and writes its own file; the checks are the same.

## The torso

- **Half rings, front midline to back, each a superellipse** with a half-width, a front depth, a back depth, a centre and
  a squareness. The first build's rings: hip, glute, pelvis, waist, abdomen, ribs, chest, axilla, shoulder, trapezius,
  neck base, neck: 12 rings of 7 points.
- **Squareness by region** (1 an ellipse, higher squarer: SKILL.md §3). Waist and hips about 1.35, the ribs 1.5, the
  chest 2.0, the axilla 1.9. The shoulder ring 2.2: from above, a man's shoulder top is a rounded rectangle, the
  deltoid's end 11-12 cm deep. At 1.35 the wide, shallow ring read as pointed from above, at 1.9 as an almond. The
  trapezius 1.8, the neck base and neck about 1 (round).
- **The arm's hole** is the side of the torso between the axilla and shoulder rings. The hole's floor follows the arm about
  half, so the armpit's folds (the pectoral in front, the lat behind) slope from the torso down onto the arm. On 35% the
  folds stayed on the torso: a shelf. Lowering them 4 cm stretched the texture and closed no gap.
- **The folds' points, placed for the arm hanging.** The hole's front point is the pectoral's lower edge (the anterior
  axillary fold); its back point is the lat's and teres major's (the posterior fold). Measure them in the standing pose,
  not the bind:
  - **The fault.** Built in the A-pose, set 2.5 cm low and 40-50% on the arm, each swung in with the arm as it came
    down. The front ended 5 mm inside and 14 mm behind the chest's point below it, and the back slid in under the arm.
    The chest folded back up into them: a slit facing down along the armpit, from the front a vertical slot between the
    chest and the arm.
  - **The rule.** Each point lowered only 1.5 cm, set out toward the arm (front +2.0 cm, back +1.6 cm) and toward its own
    side (front 1.4 cm forward, back 1.2 cm back), and weighted chest 0.45, armpit helper 0.25, arm 0.30. Standing, each
    then sits just outside the torso's edge, between it and the deltoid (front x 0.163 against the chest's 0.148 on the
    median build), and the chest and the back run on round onto the arm.
  - **The back point's offset fades out with muscle.** A bodybuilder's back is already 1.58x deeper: the same offset put it
    as far out as the rear deltoid and 5 cm behind it, a fin past the arm with a slit beside it.
- **The lats.** Square torso rings run straight down from the armpit, a slab from behind. The back corners of the axilla,
  chest and ribs rings come out by 4.5%, 4.0% and 2.0% of their half-width (x0.7 very thin, x0.5 bodybuilder, whose
  lats are in the body-type table), so seen from behind the back narrows from the armpit to the ribs.
- **The shoulder.** The trapezius slopes about 20 degrees from the neck to the acromion, and the deltoid, not the torso,
  makes the shoulder's outer point: bideltoid 0.509 against biacromial 0.415. The shoulder ring's outer points ride half
  on the arm, so the deltoid caps the joint in every pose.
- **The deltoid's cap, judged standing.**
  - **The fault.** The deltoid ring's top points, 85% on the arm, swung down with it from the A-pose to 5 cm under the
    shoulder ring's outer point and 7 cm out. From the front the outline ran in one straight 45-degree line from the
    shoulder to the deltoid, then straight down the arm. The upper arm's ring stood as far out as the deltoid: a square
    corner, no cap.
  - **The rule.** The cap's top points ride more on the clavicle (arm 0.55, clavicle 0.45; the rear point 0.70 and 0.30),
    so the cap stays near the shoulder's height and rounds over. The upper arm's outer side comes in 8 mm, so the deltoid
    is wider than the arm under it and tapers in at its insertion, a third of the way down. On the median build the front
    outline widens to 0.264 at y 1.375 (the cap) and narrows to about 0.255 down the arm.

## Body types: morph targets and the blend of muscle

One parameter, from -1 (very thin) through 0 (the survey's median) to +1 (a bodybuilder), scales each ring: per ring a
(half-width thin, buff, front depth thin, buff, back depth thin, buff, rise when buff). The mesh is built at -1, 0 and +1;
the model is the median with two morph targets, and the viewer's slider blends them.

What each region does, and what the first build found:
- **Very thin.** The ribcage is bone: the chest keeps 93% of its width and the axilla 98%, and they lose depth instead
  (about 80%). At 86% the chest pulled away from the arms and opened a slot down from the armpit. The arm's root and upper
  arm keep 78% of their girth: a thin man's deltoid still caps the joint (at 66% and 62% the root pulled in off the
  armpit).
- **Bodybuilder.**
  - **Chest and back.** The chest deepens. The lats widen the axilla.
  - **Upper back.** The trapezius climbs the neck and thickens with the muscles between the shoulder blades into a hump,
    each ring's back behind the one above. It never grows wider than the shoulder ring below it.
  - **Shoulder and arm.** The deltoid's ring grows 1.44 times and the upper arm 1.65; the torso's side 1.30 at the
    axilla and 1.20 at the chest. Grown further (1.80, 1.86, 1.40 and 1.26) the upper arms sank into the torso's sides as
    they hung: 50-59 crossings, judged on the muscular body.
  - **The rear deltoid.** The back grows 1.58-1.75 times deeper and the deltoid only 1.44, so the hanging arm stood 8 cm
    in front of the back beside it: a crevice behind the shoulder, a slit where the rear deltoid should be. With muscle
    only, the deltoid ring's back point goes back 3 cm, its top-back 1.5 cm and the upper arm's back 1.2 cm, so the rear
    deltoid sits level with the back at the armpit's edge (z -0.125 against -0.124). The arm swings in x and y from the
    A-pose, so a z offset in the bind holds standing.
  - **Neck.** It grows at the back (the trapezius) and at the front corners (the sternocleidomastoids). The throat stays
    where the larynx and hyoid hold it, so the line under the chin keeps about 4 cm and the cervicomental angle 105-120.
    Grown 32-40% at the front, the throat came 2 cm forward and the chin all but vanished from the side. Squared up
    (squareness 1.3), its front corners stood out under the jaw. Keep the neck's ring round, about as wide as the jaw's
    angle.
  - **How thick.** At most 1.10 times the jaw's width. The first muscular neck, 52.6 cm round and 1.30 times the jaw, stood wider than the head on it; 47.8 cm holds (thin 32.7, median 39.1).
    The skull and the face's bones don't follow the muscle slider; the jaw's angle, neck and traps do. **[measured]** The cap is **[ours]**, made when the reviewer asked for the neck to be trimmed. It holds for a person and a common enemy; it wins over the 0.25 of stature
    below (about 44 cm on this man, inside the cap); a boss may break it by choice (`races.md`).
  - **Glutes.** They project, and the buttock's top rounds into the lower back. A pelvis ring left behind a large glute
    ring stepped 6 cm in 5.5 cm of height, a shelf from the side; spread the volume up into the pelvis ring.
  - **The back of the thigh** grows less, so the fold under the buttock shows.
  - **The jaw's angle** widens with the masseter. The waist stays narrow.
- **Every bone-led part keeps its size**: the skull, the jaw's angle on a thin build (it shows more, it doesn't shrink),
  the hands' length, the feet.

**How far +1 goes: cap it from real anatomy, belly by belly.** A fantasy race may carry a fully grown man's muscle on a
small body, within reason. Set the cap from measured girths, as a share of the stature, and grow each vertex only over
the muscle belly under it:
- **The ladder.** Competitive bodybuilders before weigh-in (J Sports Sci Med 18:772, 2019: 1.73 m) sit at the natural
  limit, a fat-free mass index about 24-25; elite strongmen (Kraemer et al. 2020) at about 33.6. A heavy off-season man
  (index 29-30, about 1.19x the bodybuilders' lean mass) is "within reason" for a brute; girth goes as the square root
  of cross-section, so about +9% on the bellies that grow most (deltoid, arm, quads, trapezius), less on the chest and
  calf, nothing on bone. Bodybuilders differ from weightlifters mainly in shoulder, chest, biceps and forearm girth
  (Katch et al. 1980).
- **Targets at that cap** (girth over stature): upper arm 0.27, forearm 0.20, chest 0.70, neck 0.25, thigh 0.40, calf
  0.245, the waist at most 0.50 (the V-taper; chest over waist 1.42-1.45). On a big-headed race use an effective
  stature (the shoulder height times the human's stature-to-shoulder ratio): the head would otherwise hide a sixth of
  the body's girth.
- **Grow only the bellies, at their fullest point:** each ring vertex moves out from the ring's centre by its own factor
  (the deltoid's cap 1.10-1.14, the triceps' long head 1.15, the vastus lateralis' sweep at mid-thigh 1.18-1.20, the
  vastus medialis' teardrop above the knee 1.16, the lats' flare 1.10, the gastrocnemius' medial head 1.08). Bone,
  tendon and hollows stay at 1.00: the clavicle and sternum, the acromion, the epicondyles and olecranon, the wrist's
  tendons, the iliac crest and greater trochanter, the femoral triangle, the patella and IT band, the tibia's crest and
  face, the malleoli, the linea alba, the armpit's hollow. A factor linear in Muscle above 0 and nothing below leaves
  the median and thin bodies byte-identical.
- **The armpit on a heavy body:** the pectoral and latissimus insert 5-8 cm down the humerus, so the torso's skin runs
  further down the arm before it turns. Grown about the shoulder joint (1.44x), the arm root's inner points went 1-4 cm
  inside the chest wall (12 bind crossings); sliding them 5 cm down the arm at full muscle, not grown (0.85-0.88),
  brought it to 4. A 6.5 cm slide cleared the bind but stretched the armpit 2.9x with the arm overhead.
- **The inner thigh is clamped at the midline:** a heavy man's thighs touch; growth there only crosses the other leg.
- On the test build the raised cap took the main skin's worst muscular crossings down in most clips (bind 12 -> 4, the
  idles 24-38 -> 12-30) and left `lp check` motion.crossings unchanged. Layers over a growing muscle need
  `layers.morph_clear` (`outfits-and-layers.md`).

## Height: per-segment allometry, not a uniform scale

A Height option (`lowpoly/stature.py`, `lp height`) varies stature the way adults of one sex vary: each segment by its
own allometric exponent (segment = k x stature^e): thigh 1.2 and shin 1.3 (the legs carry most of the variation), trunk
and neck 0.9, upper arm 0.95 and forearm 0.9, hand 0.75 and foot 0.85, the head 0.3 (it hardly changes), shoulder and
pelvis breadth 0.55, girths 0.5. The spread is the survey's: SD 4.0% of the median (ANSUR II men 1756 mm, SD 69), the
slider from -2.5 SD to +2.5 SD (about the 0.6th to 99.4th percentile). The exponents are calibrated per end so the
measured stature lands exactly on median x (1 +- 2.5 x 0.04): a big-headed race needs a little more from the rest of
the body (factor 1.03-1.04).
- **Below the median, the limbs between creases keep their girth-to-length ratio.** At the anatomical girth exponent a
  short body's elbows and knees are relatively thicker and fold into themselves (elbow 6 -> 10 crossing triangles in a
  run, knee 0 -> 5).
- **Weapon mounts scale uniformly** with the stature: kept rigid, a short character's planted staff went 8 cm into the
  ground.
- **The viewer applies it live, before skinning** (a `skeleton` option): every clip, morph target and worn layer follows;
  child joints follow their parent's map, keyed translations go through it, the root's keyed offsets scale with the hip
  height, and the soles stay on the ground. `lp height --bake` writes the same into a model for engines and checks (the
  page and the bake agree within a micrometre in the bind and 1.4 mm in clips).
- **Classes by height** come from real variation: a runt at -2.5 SD and a brute at +2 SD stand at 0.83 of each other,
  both inside the adult range. An Outfit choice can set Height with Muscle.
- Check both ends: every set baked at -1 and +1, `lp check --stage motion`, the layer check and `lp anchors` (on the
  test build nothing failed, the feet stayed planted, anchors held on all 24 bakes; the short end added 0-4 skin
  crossings per body).

## Limbs

- **Rings at the masses.** The upper arm: the deltoid ring deep front to back (it wraps the joint), the biceps' fullest
  ring, the elbow's two rings, the forearm's fullest a third of the way down, then the wrist. The leg: the thigh just under
  the crotch (its back grows less than its front at full muscle: the glute's fold), mid-thigh, above the knee, the knee on
  the joint's line, below the knee, the calf, the shin, the ankle.
- **The calf** is widest about a third of the way down from the knee, where calf girth is measured (13 cm below a knee at
  48.5 cm). The gastrocnemius' medial head is larger and reaches lower: the ring's back-medial points come back 4 mm.
- **Seen from the front** a leg is fullest at about mid-thigh, the knee narrower than the thigh (`lp check`'s
  limbs.hind_peak and limbs.hind_knee).

## Clothes, boots and feet

- **Clothes are the skin's surface.** A shirt, trousers and boots are painted on the one skin and shaped into its rings
  (a belt's ridge, a rolled cuff, a boot's top); they are not separate layers. The body is measured over them, so girths
  may run 8% over the survey's. For outfits a player swaps (armour, robes, helmets, weapons) the base is built bare and
  every garment is a layer over it: `outfits-and-layers.md`.
- **Where cloth ends and skin shows** (the neck, the forearms under rolled sleeves, the hands) is a mask edge in the
  paint: the skin-tone option recolours only the bare skin's texels (`texture.md`).
- **The foot** (`"feet": "shod"`): an ankle ring, a mid-foot ring and a flat sole at the ground, the heel behind the
  ankle; a foot bone at the ankle and a toe bone at the ball, so the heel can rise over the ball in a stride. The ball's
  ring is split between the two; the toe's tip is on the toe bone alone. A boot adds to the survey's foot length and
  breadth, which is what body.past allows for.

## A bare foot with claws

For a goblin, an orc or anything two-legged and unshod (a person's bare foot is in `clothing-and-skin.md`). One wedge with claws painted on was sent back; this is what replaced it on nine
builds, for about 80 triangles a pair more.
- **Keep the old ankle ring.** Below it: a heel, the arch, the ball, four toes with gaps between them, a claw on each. **Toes, heel and outline are shape**; knuckles, creases, tendons, nails' edges and
  the paler sole are paint.
- **Same length, same width, same ground line as the foot it replaces,** or every clip has to be made again. Even so look at each death: a longer toe went 1 to 2 cm under.
- Fold at the ball: toes on the toe bone, heel and arch on the foot, the ball's ring shared.
- **In the spec it is `"feet": "long-toed"`.** `"clawed"` is an animal's foot, and a humanoid one fails feet.reach and feet.claw_tips under it. Expect warnings for contact points (19 to 22) and
  corners (41 to 47): those ranges come from simpler animal feet. Say so in the notes.

## The armpit with the arm down

Place and judge everything the arm and the torso share in the standing pose: a point built in the A-pose and weighted
part to the arm swings in as the arm comes down. The folds' points and the deltoid's cap are above ("The torso").

The arm is built in an A-pose (45 degrees down); hanging, the points shared by the chest and the arm follow it only part
way. The arm's root swung 1-2 cm inside the chest's side line, its inner face sloping out below: a V-shaped slit from the
armpit down. An armpit helper bone presses the hole's floor and the arm root's inner points out against the arm as it
comes down (`joints-and-motion.md`). The arm's inner side then rests on the chest along a crease.

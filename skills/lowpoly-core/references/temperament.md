# Temperament: docile and hostile

It began as the brief for one pair, a docile bat and a hostile giant bat, and has been revised on every hostile build
since.

The same species can be ambient wildlife (docile) or an enemy (hostile), and the player reads which one it is at a glance.
That reading comes from a few features. The anatomy stays real either way: a hostile animal is still built from its
skeleton and muscle and measured against its references. Temperament changes which species and individuals are referenced,
and how a few features are shaped and posed.

## Ask first

If the request doesn't say which it is, ask before gathering references. A "giant bat" could be either, and a "fox" is
usually docile. The answer changes:
- the species the references come from (a hostile bat draws on a vampire bat; a docile one on a fruit bat);
- the head;
- the extremities;
- the idle and attack clips.

## What changes

| Feature | Docile ("this couldn't hurt me") | Hostile ("this is a threat") |
|---|---|---|
| **Eyes** | Round, large and dark, with a soft highlight; the lids relaxed; often set to the sides (a prey animal's eyes watch all round) | Front-facing, like a predator's: both eyes look at the viewer and show whole in a front view. Angular: the upper lid cut straight or slanted down toward the nose, under a modelled brow fold, with a bright, hard-edged glow for an eye (no pupil, no iris) that reads against a dark face |
| **Mouth and jaw** | Closed, no teeth showing | A jaw on its own bone, built as geometry, with visible teeth from the species' dental formula: the canines, the incisor rows and the cheek teeth that show when it opens (`lowpoly-animals/references/heads.md`, "Jaws and mouths"). Canines alone read as a mouth missing its teeth (the Kodiak bear, 2026-11-24). Held part open in the idle and fully open in the attack (`lowpoly-animals/references/heads.md`, "Jaws and mouths") |
| **Head shape** | Rounded cranium, smooth muzzle | Sharper planes: a heavier brow over the eyes, a blunt or snarling nose and wrinkles over the muzzle, ears set wide; follow the species (a vampire bat has a flat nose pad, no nose leaf, and upright pointed ears) |
| **Skin and coat** | Soft, fuzzy fur; even tones; clean edges | Rougher, straggly fur at the edges; higher contrast; darker overall, with the eyes and mouth the brightest points. Darken by shifting the whole value range, keeping its layers (large masses, form shading, fine hair, tufts) and the flow field: re-run `lp check`'s coat checks after darkening. The giant bat's near-black pass flattened every layer to almost nothing and ran every stroke one way |
| **Extremities** | Smooth curves | Longer, more hooked claws. Keep the real animal's outline otherwise: a ragged, torn wing edge was tried on the hostile giant bat and reverted, because the reviewer preferred a real bat's wing; the threat reads from the head, eyes, teeth and pose |
| **Pose and motion** | Relaxed: head level or lowered, slow breathing | Forward-leaning and tense: head low and forward, shoulders up, a slow glance and a snarl in a long, calm idle (never a string of twitches: `motion-principles.md`, "Idle"). The attack from the species' own hunting behaviour, each leg on its own timing (below, "The attack") |

## Eyes: front-facing, under a brow

**Predator against prey.** A predator's eyes face forward, so both look at you; a prey animal's sit on the sides of the head.
That is much of why an animal reads as threatening, and it holds for most mammals and reptiles. It isn't a hard rule:
follow the species, and for insects use the eyes' colour and size instead.

**How the reference game's wolf builds it** (one of its monster models, measured on its head; not one of the 22 ambient
animals):
- The eyes are **painted, not modelled**: there is no eyeball geometry.
- Each eye sits on a facet angled forward beside the nose bridge, directly under a **brow fold**. The fold is an angled crease
  where the forehead plane meets the muzzle plane, sloping down toward the nose.
- The painted upper lid lies on that crease, so the brow shades the lid and the glare holds from every angle.
- **The mouth is painted on open geometry, not modelled teeth** (re-measured 2026-11-26 with `lib/lowpoly/tools/jaw_study.py`;
  an earlier version of this note said the wolf's teeth were closed pyramids, which the file does not bear out). The jaw is a
  small wedge of 8 vertices (16% of the head's) on its own bone, held 7 degrees open in every pose, a 2.7 cm gap. There is no
  cavity: the two lip rims are left as open edges. The teeth are painted on a 68 x 44 texel strip of gums and teeth, mapped
  onto 12 triangles that face forward and down: 7 under the snout (the upper row, on the head bone) and 5 on the jaw's front
  (the lower row). From the game's 3/4 camera that reads as a snarl full of teeth for no extra vertices.
- **Which to build: a hostile mob gets modelled teeth at the small tier and up** (the row below is 32 vertices; a
  tiny or swarm model has 15-54 in all, so its teeth are painted). The reference game's painted mouth is era context, not
  the default. Tried on a medium-tier mountain lion (2026-11-26), teeth painted on the palate and floor behind a 4 cm
  opening at the snout's tip read from the game camera as a pink slit: no jaw, no teeth. Rebuilt as below it read at once,
  in the idle snarl and in the attack. The same lesson as the T. rex's (a painted mouth looked painted on), the Kodiak's and
  the gorilla's (canines alone read as a mouth missing teeth):
  - **A visible row of closed pyramids, sunk in the lip rims:** per side an upper and a lower canine (the lower in front)
    and an upper and a lower incisor block, painted as three incisors with two dark gaps. The cheek teeth may be painted
    along the rim behind the canines. 8 pyramids, 32 vertices and 32 triangles: pay for them from the body's straight
    runs, not the head's landmarks (the lion gave back two barrel rings and a tail ring).
  - **A mouth as long as the species':** the corner under the eye's front on a cat or dog, the lower jaw swinging from
    there (the corner half on each jaw), not a slit at the snout's tip.
  - **The jaw's front a rounded U** (the giant bat), and the inside kept dark (`lowpoly-animals/references/heads.md`).
  - A docile animal keeps its mouth closed, and needs no teeth. Say in the report which you built.

**The glow: no pupil, hard-edged, and smaller than you think.** A hostile mammal's or bird's eye reads best as a small,
bright glow with no pupil, no slit and no soft fade. **The fierce glare the user settled on** (the Kodiak, 2026-11-24,
from their reference image): bulky half-moons, not slits (a flat top over a deep round bottom, about as deep as half
their width), the top sloping steeply down toward the nose (about 0.5 of its run); a flat, bright yellow core going to
an orange band at the edge, with a hard border about a texel wide, no soft fade; set deep in a dark socket that hugs the
glow on every side, a heavy brow shadow on its top along the slope, the brow ridge lit above, frown creases between the
brows, and darkness under it. What read sad before was a small, soft glow with the slope the wrong way and a soft ring
round it: the anger comes from the steep slope and the brow, and the dark socket gives the bright glow its contrast. A
slit pupil and a large almond read as a cartoon villain, not an elite enemy.

**Size it to the face,** and judge it on the rendered face. One glow's width:

| Face | Width | Approved on | Rejected |
|---|---|---|---|
| Short | 0.09 of the head's width | the giant bat; the measured wolf's is about 6 x 3 texels, core luminance 0.75 against a 0.13 surround | |
| Long or broad | 0.10-0.12 of the head's width | the gorilla 0.12 (37 mm), the Komodo dragon (20 mm), the Kodiak bear 0.105 (42 mm on a 0.40 m head) | 0.09 read as a pinprick; 0.12 (48 mm) read a little big on the Kodiak |
| Humanoid | about 0.17 of the **face's** width | the goblin (25 mm on a 0.143 m face, 2026-12) | 0.11-0.13 (16-18 mm) read as amber dots at the 3/4 game camera |

- **On a humanoid face** three more things carry it at that distance: a near-white centre in the yellow core, a faint
  halo in the glow's own colour on the lids and socket round it, and the glow left out of the skin-tone mask and unshaded. Under a heavy brow or a helm's
  rim, a little of that light painted on the cheek and the sides of the nose still shows from above when the eye itself doesn't.
- **Let it light itself, and keep it subtle.** An emissive picture beside the texture keeps the eye bright in shade. "Keep it subtle": no larger glow to make up for a
  far camera. (The reviewer's decision.) A scowl and a colour for each class: `lowpoly-characters/references/head-and-face.md`, "Enemy faces".
- **A reptile takes the glow too** (the Komodo dragon's, approved by the user); keep a slit pupil only when the contract
  asks for it.
- **The checks:** eye.size, eye.catchlight, eye.body and eye.rim are measured from pupil eyes, so `lp check` leaves them
  out when the spec's eyes are a glow.

**Ask for it with the profile, not a sentence.** A hostile silverback gorilla shipped a docile brown eye with a
catchlight: its colour profile said "dark brown, small and deep-set", its eye kind (`eyes/forward`) asked for a
catchlight and a rim, and "hostile" was only a word in its rules, so every layer the builder read described a pupil eye
and the pupil-eye checks passed it. Add `temperament/hostile` to the contract's profiles: it sets `"eyes": "glow"` (the
pupil-eye checks then don't apply), puts the glow in the palette and replaces the pupil, lid and eye-size rules of the
eye kind and the species, and it resolves after every other layer wherever it is listed. A humanoid whose glow the user
has chosen (ask: `lowpoly-characters/references/races.md`, "Temperament") takes `temperament/hostile-humanoid`.
`lp contract` and `lp check` note a spec whose name or rules say hostile without it; a hostile animal that keeps a real
pupil on purpose (a reptile's slit) sets `"eyes": "pupil"` in the contract.

**So for a hostile head:**
- Angle the eye facets about 25-40 degrees off straight ahead.
- Add a brow fold over each eye (a vertex or two pulled out to make the crease). Optionally push the eye's centre in a
  little for a shallow socket; paint its shadow on the brow above the eye, not as a ring round it.
- Paint the eye on those facets. No eyeball mesh is needed.
- Check it in a dead-front view: both eyes whole.
- **Measure which way the eye's face points, in the head's own frame** (the head is often pitched in the bind pose). The
  Kodiak's eye was painted on the forehead's slope, inward of the brow line: its face pointed 39 degrees up and 11 out, so
  the eyes looked at the sky and read even from directly above. Put the eye on the face under the brow, at the corner of
  the face, and pull the brow vertex out and a little forward until that face points 25-40 degrees out and level (the bear:
  42 degrees out, 4 down). Then test the eye's visibility by casting from the camera onto its skin, not from its centre,
  which sits inside the head.
- **Then check the eye against the species' skull, front and side.** Facing alone isn't placement: moved to the corner of the
  face to face forward, the Kodiak's eyes sat 0.85 of the head's half-width out, at the face's corners; a bear's sit close
  beside the nose bridge, about 0.4 of the half-width out, at about 0.35-0.43 of the head's length from the nose (the user's
  front photo). To have them there and facing forward, steepen the stop (bring the forehead's front vertices forward) so
  the face beside the bridge looks ahead. **Draw a forward-facing eye's shape across the face** (x out from its centre), not
  along the head (s): on a face that looks forward, s barely changes across it, and the glow smeared into a bar.
- **An angry glow slants down toward the nose, and the anger is in the brow, not a ring.** The Kodiak first read sad:
  its slant was measured along a coordinate that ran the other way once the eye faced forward (the inner corners high: a
  worried brow), and a dark ring round each eye read as sunken and tired. Slant the glow's top down toward the nose, lay
  a heavy brow shadow right on that top along the same slant, light the brow ridge above it, add two frown creases
  pinching between the brows (each leaning outward as it rises, a "\ /" that meets low over the nose: leaned the other
  way, a "/ \", they read as a raised, worried brow, which the user caught on the Kodiak), and darkness under it; then
  make the glow bulky, bright and hard-edged in a deep dark socket (above). Check the slant's direction on the rendered
  face, both eyes. Keep the socket and the under-eye dark off the snout: a socket stretched along the slant carries its
  low inner end down the side of the muzzle, and on the Kodiak it read as a streak of black paint under each eye (the
  user, 2026-11-24). Tighten the socket toward the nose and below the glow, and fade the under-eye shade to nothing at
  the inner corner. **Keep the socket's top tight too.** The socket is an ellipse round the glow in its slanted frame;
  drawn as tall above the glow as below (1.15 x the glow's depth), its dark ran 11 mm up onto the brow ridge's mesh and
  smeared the lit brow (the user, 2026-12-18). The upper half at 0.70 x the depth, the lower at 0.95, ends the dark
  about 4 mm above the glow: the heavy brow shadow lying right on the glow's top does the work above it, and the halo
  shrinks with the socket.
- **Paint the face by position, not by facing.** Snout terms that switched on each face's normal (a lit bridge, a shaded
  side) drew a hard line along the edge between the bridge's faces and the side's, right past the eye's inner corner.
  (Position chooses what is painted where. The smooth, interpolated normal may shade it or fade it through a soft ramp,
  never switch it face by face: `lowpoly-characters/references/texture.md`, "Paint placed by where the skin faces".)
- **Open the jaw wide when it threatens.** The user found the first hostile mobs' gapes too timid and asked for them wider
  (2026-11-24). What shipped: the giant bat's bite 70 degrees at its peak (from 58), its snarls 38; the Komodo's threat
  and lunge about 40 (from about 31); the gorilla's roar about 40 (from 30) and its charge 24. Leave the idle's resting
  gap alone. A wider jaw can drive the chin into the chest: the gorilla's threat went from 18 to 34 crossings until the
  head tipped back 0.12 radians with the gape (a roaring animal lifts its head anyway), which brought it to 16.
- **How far a jaw can open is the species' anatomy** (measure every clip with `lib/lowpoly/tools/jaw_study.py`: the angle at
  the hinge between the upper lip's front and the chin):
  - **The limit:** no clip opens past the species' maximum bony gape. A modern cat's is about 65 degrees (the puma is the
    worked example in Kitchener, Van Valkenburgh and Yamaguchi, "Felid form and function"); measured domestic cats average
    45-51 degrees at full opening (Renner et al., Journal of Veterinary Dentistry, 2023). Look up the species' figure, or its
    family's, before animating, and cite it: a gape past it reads as a broken jaw, not a threat.
  - **The threat uses most of it:** a hostile attack or roar near the maximum, the idle's snarl a third to a half of it.
  - **At rest and on the move** the mouth is shut, unless the species pants or the contract asks for a snarl.
  - **In a death** the jaw goes slack and hangs partly open with the tongue out, inside the same limit: a jaw with no tone,
    not a held snarl (`motion-principles.md`, "Death"). The measured reference animal's death opens 19-60 degrees
    (`lowpoly-animals/references/reference-measurements.md`); a dying cry at full gape is a style choice.
  - **The head follows the bite:** lift the head as the jaw opens until the chin clears the chest (motion.crossings), as the
    gorilla's threat needed; how high comes from the species' own footage, not another model.
  - Snapping bites (open, shut within a few frames, open again) are an animation style of the reference game's era: use them
    when the contract asks for that look.

## By body plan

- **Mammals and reptiles** have every row available; the jaw and teeth carry the most.
- **Birds:** the beak's hook, the eyes (a fixed glare under a heavy brow ridge), raised hackles.
- **Insects and arthropods** have no jaw to show. The eyes do the work, with their colour, brightness and shape, along with
  the mouthparts (mandibles held open), spines and the stinger's carriage.

## References

A hostile build still needs the real animal's skeleton, muscle and photos (SKILL.md §1). Style references (concept art, a
costume, a painted texture) are good for the mood: the eye shape, the ragged edge, the contrast. Use them to describe
features and to compare against, never to trace geometry or texture from.

## The aggressive stance and rearing

A heavy quadruped's threat idle and its rear onto the hind legs, with numbers: `lowpoly-animals/references/rearing.md`.

## The attack: the species' own hunting behaviour

Build the attack from how the species kills, read from its references (wildlife agencies, field guides, footage), not from
another model's clip. Write the sequence down first, with its sources, then animate it in place, starting and ending on the
stand so it repeats in melee.
- **The mountain lion (2026-11-26):** an ambush hunter that stalks as close as it can, bursts in two or three bounds, leaps
  onto the prey, holds it with the forepaws and kills with one sustained bite to the neck or the base of the skull (NPS,
  Yellowstone cougar; California Department of Fish and Wildlife). The clip: a crouch with the hind feet treading and the
  tail tip twitching, a spring that rears the forequarters about 30 degrees with the forelegs reaching high and wide, the
  grab and one clamped bite held through a wrench of the head, the drop and a recovery a leg at a time. A first version
  snapped twice and lunged with the legs in lockstep; the reviewer asked for the species' own attack.
- **Retractile claws stay sheathed.** A cat's claws are hidden at rest and on the move; modelled claws on the lion were
  removed at the reviewer's request, the paws reading as paws. Hooked claws as geometry belong to species that show them.
- **The legs move each on their own** and bend as the anatomy does (`lowpoly-animals/references/limbs.md`, "Legs that bend").

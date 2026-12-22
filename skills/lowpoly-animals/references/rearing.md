# The aggressive stance and rearing, for a heavy quadruped

To build a threat idle or a rear. What makes a model hostile at all is `lowpoly-core/references/temperament.md`.

## The aggressive stance and rearing (the Kodiak bear, hostile, 2026-11-24; *approved by lp check*: 43 checks, no warnings)

**The aggressive stance** of a heavy quadruped, in the idle: the weight forward onto braced forelegs (the root 5% of the length
forward and a little down, the centre of mass toward the forefeet), the shoulders up (the chest raised on straight forelegs, so
the hump or withers bunch), the head low and thrust forward below the back line with the face turned up to look ahead, the ears
pinned back, the jaw part open on the canines, heavy breathing with a huff, and sudden small moves (a bear's jaw pops, a low
swing of the head). The feet stay planted by the IK.

**Rearing onto the hind legs must be balanced on the hind feet** (motion.balance) from the moment the forefeet leave the ground
until they land again. Order it by the balance, not by the look: first *gather* (the hind feet step forward under the body, the
forefeet step back, the hips sit back) until the centre of mass is over the hind toes; then pitch up about the hips, lifting the
forefeet as soon as the arms can no longer reach (by then the weight is already back); hold; on the way down the forefeet reach
the ground before the centre of mass passes the hind toes, then the heavy landing, then the feet step back. Measure the centre
of mass every frame while tuning. On the Kodiak: hind feet 0.26 m forward, forefeet 0.16 m back, hips 0.18 m back; pitch 1.52
rad; standing 1.87 times the hump's height; worst margin 0.38. Bake a clip with stepping feet at 30 keys a second or more: the
engine interpolates between keys, not the IK, and a step's foot slides between sparse keys.

**The forelegs raised in a threat** are held before the chest at about shoulder height and out to the sides (the elbows out),
palms forward with the claws spread (the toe bones extended); held higher, the upper arm's skin crumples at the shoulder
(17 crossings on one arm on the Kodiak until the wrists came down to shoulder height).

**Check a rear frame by frame** (the Kodiak's rear QA, 2026-11-24: a script that poses every frame with the clip's own pose
function and measures each leg):
- **Blend every switch.** A paw rotation that switched from the ground's to the raised one at half the lift snapped 83
  degrees in one frame, and an elbow pole that switched at 30% flipped the elbow 54 degrees. Slerp the paw's rotation over
  the middle of the arm's travel (flat before it touches down), and blend the pole from the rest bend to the raised one.
- **Untwist the IK.** A 2-bone IK that swings each bone from rest leaves the lower bone twisted against the upper (38
  degrees at the elbow) and the paw against the lower (45 at the wrist): candy-wrapped skin. Roll the upper bone about its
  own axis to take the elbow's twist (a hinge has none), and give the lower bone half the paw's twist, as the radius turns
  over the ulna. Both fell under 10 degrees.
- **A standing foreleg is nearly straight** (99.5% of its reach on the bear), so as the chest rises the paw is dragged off
  the ground on a locked arm unless it first rolls onto its toes (heel up at most about 34 degrees, let go as the lift
  starts). Keep the claws flat while the paw is down: rolled with it, they dipped 3 cm below the ground.
- **Place the raised paw from the shoulder joint**, forward and a little out and down, so the elbow opens to 100-120
  degrees. Folded to 79 degrees, with the paw at the chest's side, the forelegs read from the front as paws without arms.
  Palms forward and a little down (the sole about 75 degrees from straight down), not up (136 read as begging).
- **Turn the shoulder blade up as the arm rises**, as a bear's does: it kept the upper arm at 0.82-0.85 of its thickness.
- **Weight the flank fold to the pelvis, not the spine above it.** The spine pitches past the pelvis as the body rises,
  and a fold weighted to it stretched 2.76 times; on the pelvis, with the thigh ring's front sharing a little of it, 1.64.
- **Measure:** each joint's interior angle and its change per frame (the worst left: about 23 degrees in a frame at the
  landing's touchdown), the twist at each joint, the paw's height and sole angle, the skin's stretch on each leg's edges
  (1.33 on the forelegs, 1.64 on the hind) and each segment's thickness against rest.


**For the dragon:** its heavy stance is this bear's: columns under the shoulders and hips, the weight on braced forelegs, the
head low and forward. Its forefeet gripping rock are the bear's forefeet on rock: plantigrade palms on the stone with the
claws hooked over its edge, so build the forefoot with two-vertex claws, give the toe bone a curl so the claws can close round
an edge, and plant it with the same IK, its sole pitched to the rock's face.

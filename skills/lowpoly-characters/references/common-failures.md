# What goes wrong on a character

Each was found in a real build. Failures of any living model are in `lowpoly-core/references/common-failures.md`.

| What showed | Cause | Fix |
|---|---|---|
| A V-shaped cutout behind a bent knee, inside a bent elbow or down from the armpit | the skin there blended between two bones only, so the fold opened as the joint closed | a helper bone presses the tissue into the fold (calf and hamstrings, biceps and flexors, the armpit's fold) |
| The knee bent in two places, a block between creases | the bend spread over three rings, as an animal's leg is weighted | one shared ring at the joint's line |
| The thumb stood out like a thorn | a separate spike bending about the fingers' curl axis | a jointed tube grown from the palm, bending across the palm about its own axis |
| The fist had a tunnel through it | the mitten's middle joint folded no further than one real finger joint | fold it past either real joint (126 degrees): it stands for two |
| Clothes like body paint | no lip or shadow at the garment's ends; soft noise in place of folds; every material matt | `cloth.py`: edges, folds from where cloth is held, a material each (`references/clothing-and-skin.md`) |
| A pale shirt burned out to white from the chest up | painted at 0.84 under a light of 1.9 to 2.7 | paint pale cloth near 0.6 and hold back what faces up |
| Ink-blot shapes on a chest, camouflage on the legs | soft noise mirrored left to right | folds laid one by one; something real on the midline |
| A belt cut into teeth | the hip's triangles lay over the belt's texels in the chart | move them to the leg's chart before painting |
| The ears hung like fangs from the front | the lower ear stood furthest off the head | the upper back of the rim furthest out, the lobe tucked in |
| The ear looked stuck on | its back fanned to one sunk point (a stalk); lit by its own faces | a broad root under the skin; normals blended with the head's |
| A sawtooth of light and dark under the jaw | the jaw-to-neck strip split between the head's and body's charts, painted with two lights | the strip on one chart; the lights blended to agree at the seam |
| Lines across the throat | the mouth's paint placed by height alone, landing on the jaw's underside | the face's lines on front-facing skin only |
| A hair lock clipped through the bridge of the nose | the fringe's long lock swept onto the midline below the brow | the fringe's tips stop above the brows |
| Hair like wood planks, then marble | stripes and noise with no flow | paint along a flow field from the whorl and the part, clumps big, medium and small |
| Any other fault in the hair: stuck-on spikes, gaps, a zigzag hem, kinked strands, floating ends, dark undersides | | the table at the end of `references/hair.md` |
| The lower face heavy, the line under the chin long | the jaw's lower edge at 14 degrees, near level | about 25 degrees to the Frankfort line |
| No chin from the side on a muscular build | the throat pushed forward with the neck's growth | the neck grows at the back and sides; the throat stays where the skeleton holds it |
| The whites of the eyes glared | the white brighter than the skin | the white at 0.65-0.87 of the cheek, in the socket's shadow |
| The variant clips judged wrong | checked on the average body | judge each variant clip on its own morph body |
| A slot between the chest and the hanging arm, or a notch at the back of the armpit | the folds' points, built in the A-pose and part on the arm, swung inside the torso as the arm came down | place and weight them for the arm hanging; judge standing |
| The shoulder a straight slope into a square corner | the deltoid's top swung down with the arm; the upper arm as wide as the deltoid | the cap's top on the clavicle; the upper arm's outside in |
| A slit at the rear deltoid on a bodybuilder | the back grown deeper than the deltoid | the rear deltoid back with muscle; shared offsets fading with muscle |
| A muscled character's arms far wider than the average body's in an arms-out stance | the build's arm push-out added in full to a pose whose arms already stand clear of the trunk | fade the push-out with the pose's own out-angle (`references/joints-and-motion.md`, blend spaces) |
| The eyes' whites or a pale rim tinted by the skin tone | the eye's opening inside the skin mask, or left out to the lid's edge | the mask cut in from the lids by a texel |
| A peach or pink edge where skin meets cloth on dark tones | part-masked texels keeping the painted pale skin | unmix in the viewer; masks raised to the paint's skin share |
| Salmon skin on surfaces facing up | the viewer's light past full brightness, clipped per channel | scale the colour whole; bake shade where the light runs hot |
| The weapon broke in two at the hand: a shaft stopping at the fist and starting again below it, or a haft with no butt | the shaft was cut where the closed fingers lie, to keep the crossing count down | one shaft through the fist, a butt below it; fingers crossing it inside the hand are contact (`references/outfits-and-layers.md`, held weapons) |
| Floating attachments: a spike beside the arm wrap it should sit in, feathers and a trinket hovering over a headdress band | each part placed by its own rule (a lift off the skin, a ray, an offset), nothing tying it to what it sits on, so a refit of the band or wrap left it behind | declare and seat (`lib/lowpoly/anchor.py`): the part names its parent (the skin, another piece, or a sub-part of its own piece) and ALL its base vertices, every contact group of a strap or clasp; `seat`, run after the parent is final, sinks each base vertex 1.5 mm into the parent along its normal, copies the parent's weights and every morph delta there and carries the rest of the part with it. Check with `lp anchors <joined.gltf>`: every base vertex within 0.5 mm of its parent at the bind and in every frame of every clip, on every body; every component grounded: linked to the skin (or an anchored part, or a held weapon's grip) by a chain of components each within 2 mm of the next; the rest named as floating |
| Clothing hovering off the body: fins of skirt, a collar ring, a band over the scalp | clearances of 2-5 cm added to stop crossings in motion | fit, don't clear: each vertex on the skin plus 3-6 mm (fur 6-10), with the skin's weights and morph deltas (`references/outfits-and-layers.md`, "The fit") |
| A loincloth or fur panel torn by the thighs or swallowed into the groin in a run | a sheet spanning both thighs below the crotch, its rows shared between them; no weight split fixes it | a narrow flap rigid on the pelvis that the thighs pass beside (`layers.hang_rigid`); measure the thighs' sweep in the pelvis's frame first |
| A hood or cape read as long hair from the front | the cape's front columns hanging past the face to the chest | end the cape at the collarbone; a cloth weave and a rolled lit lip at the face edge |
| A helmet's snout or horns looked stuck on | built as blocks abutting the dome | one closed mesh with one chart: snout lofted from the cranium, orbits as sunk cone sockets, horns swelling from a boss |
| The mouth read as permanently gaping | the bind built open and the clips only opening it further | close the mouth in the bind (lips meeting at a seam), open it in the clips; never below 0 |
| A glowing eye's socket smeared dark onto the brow | the socket drawn as tall above the glow as below | the socket's upper half tight (0.70 of the glow's depth), the brow shadow on the glow's top doing the work above |
| A line round the neck where two builds meet | a strip textured across a chart gap, stretched | the strip on its own chart, one gradient |
| Everyone runs like a cartoon dog: heads bob, arms flail | springs on neck and trunk left to ring; looseness used for personality | `enemy-motion.md`: head nod under 5 degrees a stride, personality from posture |
| A run stiff as a toy soldier's | elbows held at one angle (3 to 20 degrees of work) | elbows open and close by 36 to 41, late; wrists later |
| A stone club carried like a feather | the arms lifted to chest height | gear low by the hip, shoulders pulled down, each landing dragging it |
| An enemy twitching without pause | a short loop with several fast jerks | 11 to 13 s, one gesture, the head under 80 degrees a second |
| A death that kneels, freezes, then tips like a plank | keyed poses in a row, no cause | a blow, a direction, muscles failing in an order; `enemy-motion.md`, "Dying" |
| A hand, a toe or a dropped club under the ground after a fall | the fall made on another foot, height or weapon | lift eased, the weapon laid flat, checked on the finished model |
| Harsh lines on a face or at the jaw | folds drawn as lines; a tight seam in the mesh | shade soft on both sides and gone at its ends; the seam opened (`head-and-face.md`) |
| Eyes or lips look drawn on | an outline round them | shade in the skin's own colour, no border |
| Every face looks like the same man | the faces share one frame, 1 mm apart | move the bones too, about 4 mm apart, inside real men's range |
| A shoulder pad like a coin on the shoulder | a small flat disc, a thread of a strap | one shell round all three delts, a folded rim, a wide painted strap (`outfits-and-layers.md`, "Shoulder armour") |
| A shoulder plate wrung like a cloth | it took the skin's own weights | one share for each row, all the way round |
| Braids or trinkets floating after a model was thinned | the surface under them moved | seat every piece again last; `lp anchors` |
| An ink blot down the middle of a helm or a hood | blotches crossing a mirrored chart's midline | keep them off it; something real on it |

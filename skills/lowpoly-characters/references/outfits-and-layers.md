# Outfits as layers: clothing, gear and weapons over one bare body

Everything worn or held (clothing, armour, helmets, jewellery, straps, weapons) is a **layer over one bare, skinned
base**, never baked into it. One base then serves every outfit: a scout, a warrior and a shaman are layer sets on the
same body, rig and clips, and a single piece can be swapped. The machinery is `lib/lowpoly/layers.py` (paint layers,
shells, free pieces, the shared atlas, body hiding, the viewer's options, the fit helpers and the layer checks) and
`lib/lowpoly/anchor.py` (attachments and their check). `lp layers-selftest <base.gltf> <out dir>` builds one layer of
each kind on any character and checks it.

Measured on a four-outfit humanoid build (a 1.19 m race on the human base; 1220-triangle bare base; thirteen rounds of
review). The reference game's layered outfits were measured for the era's construction, never copied.

## The base and the layer record

- **The base is bare:** skin, face, hands and feet, and one plain underlayer (a hip wrap or plain smallclothes) that
  shows when every slot is empty. No outfit paint or mesh is in the base build.
- **A character who is dressed with no armour equipped** (a player character) has a base outfit in place of the plain underlayer: shirt,
  trousers, belt and boots painted on the body mesh, never geometry (`references/clothing-and-skin.md`). Its slots start empty, and every
  equipped piece of armour is a separate layer over that paint, fitted to the body as below.
- **Slots:** head, torso, arms, hands, waist, legs, feet, back, weapon_r, weapon_l. A set wears at most one layer per
  slot; the viewer shows one style option per slot plus an Outfit option whose choice moves every slot (and Muscle,
  Height and the class's idle clip: a choice's `sets` and `clip`, `character_view.py --help`). Every default is None,
  so the character loads bare.
- **Kinds:**
  - `paint`: an RGBA overlay in the base's own UVs plus a mask overlay that takes the covered texels out of every tone
    mask, so the skin and hair sliders never recolour cloth.
  - `mesh`: its own glTF skinned to the base's skeleton (the same bone list: a weapon weighted 1.0 to its mount bone),
    its chart in free texels of the shared atlas.
  - `both`: a mesh plus paint, such as a shell over the skin painted to match it.
- **A set** names its layers and a **weapon class**. The class picks the clips' stance and attack (a one-handed blade,
  dual hatchets, a staff, a bludgeon), never the weapon piece. A layer can be listed in several sets.
- **Build every layer of every set in ONE atlas pass** (`atlas_used` once, `place_in_atlas` for every chart), so gear
  and clothing never overlap. `place_in_atlas` uses `find_free_contact`, a contact-point packer (the free spot whose
  border touches the most used texels): lowest-first packing split the free space into holes once four outfits shared
  one 512 x 512 atlas, and a 99 x 130 helm and a 112 x 50 hem no longer fitted with 80k texels still free. With contact
  packing every chart fitted with 75k to spare.

## Paint or mesh

1. **Thin clothing is paint; geometry only where the silhouette leaves the body.** Painted clothing needs edges, folds and a
   material, or it reads as body paint: `references/clothing-and-skin.md`. A scout outfit was five paint
   layers (jerkin and scarf, belt and loincloth panels, bracers, shin wraps, sandals) and four meshes (hood, hanging
   flap, bow with its strap, knife).
2. **Where the base texture is mirrored, anything asymmetric is a mesh** (a single pauldron, one hanging scarf fold). A mesh piece may have its own unmirrored chart.
   **A flat diagonal strap is worth an unmirrored trunk** (unwrap the trunk's left and right halves into separate places, for twice its texels; limbs stay mirrored): painted, it hugs the skin in every clip, where a mesh one crossed a working chest however it was weighted.
3. **The silhouette class is separate from the material.** One cuirass mesh painted as leather, scrap or iron.
4. **The body layer decides the extremities' reach:** a sleeveless jerkin allows long bracers; a robe forces low-collar
   footwear.
5. **Hidden body triangles are hidden per outfit, never deleted from the base.** A layer's `hide` (indices or a
   predicate) writes a body variant (`write_hiding_variants`); keep one ring of overlap under every shell edge. A set
   wearing two hiding layers gets a `style_models` entry for the union.
6. **Seams end on ring landmarks** (neck, wrist, ankle, waist), and a piece that ends on a ring copies that ring's
   positions AND weights, so the seam cannot open in motion.

## The fit: copy the skin, don't clear it

**The failure:** clothing "hovering off the model". Clearances pushed up to stop crossings in motion (2-5 cm) made
skirts splay like fins, a fur mantle stand off the neck as a thick ring and a headdress band float over the scalp.

**The rule:** a worn piece copies the skin under it. `layers.conform(G, pc, ids, off)` puts each vertex on the nearest
skin point plus the skin normal times a small offset and gives it that point's interpolated weights and EVERY morph
delta (mirrored pairs stay mirrored; a midline vertex stays on x = 0 with both sides' weights). The piece then moves with
the skin and needs no clearance to stay out of it.

| Piece | Offset |
|---|---|
| cloth, bands, wraps, collars, caps, hoods | 3-6 mm |
| fur, pads, thick hide | 6-10 mm |
| anything that hangs (hem strips, flaps, fetishes, feathers) | from a root row that sits flush; the rest hangs |

Measured gap to the skin (median / 90th percentile, mm) before and after, median body, bind: a mantle 45 / 61 -> 4 / 10;
a headdress band 16 / 20 -> 6 / 9; a hood's crown 24 / 49 -> 4.5 / 11 and its cape 34 / 71 -> 8.4 / 11.5; a robe's belt
band 34 / 39 -> 5 / 5; torn tunic strips 19 / 50 -> 5 / 7. Targets: median <= 6 and p90 <= 12 (fur and pads: median <= 10),
at the bind and at four phases of the idle, on every body. Nothing goes behind the skin.

**Morph clearance.** A conformed piece copies the morph deltas of the skin point nearest it in the BIND pose. Where a
body morph grows skin the piece was not conformed to (a muscular trapezius and neck rising under a hood's nape, which
was conformed to the skull), the morphed skin comes up through it. `layers.morph_clear(G, pc, ids, off)` pushes each
vertex's delta out along the morphed skin's normal until it clears by `off`. On a hood: muscular bind / new crossings
61 / 68 -> 45 / 23, for a gap of 4.8 / 10.4 -> 6.2 / 12.0 mm. Don't run it on a piece whose nearest morphed skin is
the mouth's inner faces (a collar under the jaw): it pushed deltas 6 cm off there.

**Rigid pieces on growing muscle** (a pad, a plate): `layers.rigid_morph(G, pc, bones)` gives the piece the mean morph
shift of the skin on those bones, so it moves out with the muscle instead of sinking into it.

## Hanging pieces and the legs

**No sheet may span both thighs below the crotch.** Measured in the pelvis's frame over every frame of a run, a crouch
and an attack: the crotch skin within about 2.5 cm of the midline barely moves, while a raised thigh sweeps its top
15-25 cm forward of the bind just beside it, and the hip crease 3-5 cm off the midline rises 6-9 cm. A front panel whose
rows were shared between the thighs (0.4 thigh_L + 0.4 thigh_R) collapsed back into the groin when the thighs swung
apart, and its upper rows rode up into the belly: 71 new crossings in a muscular run. Weight variants could not fix it
(two rounds tried): slitting the panel into one tab per thigh was worse (75-95: a whole thigh share lifts a tab into the
belly), and splitting a fur panel's thigh share per side raised it to 91 with 4.5x stretch.

**What works: a narrow flap rigid on the pelvis, which the thighs pass beside.** `layers.hang_rigid(G, pc, rows,
'root', clear)`: the root row seated in the belt (an anchor), every row below weighted to the pelvis alone, straight
below the root, never nearer the bind skin than `clear` (14 mm in front, 10 mm behind), with the root's morph deltas and
`morph_clear` keeping it off the morphed skin. Front: half width 26 mm at the belt, 14 mm at the hem, the hem 2.5 cm
below the crotch, four columns. Back: wider (66 / 60 mm half width: the thighs extend back less than they flex forward),
seven columns. Result: the waist's new crossings 48 / 24 / 71 -> 10 / 6 / 33 (median / thin / muscular, worst clip),
the muscular run 71 -> 14, stretch 2.58 -> 2.42. Paint the pelvis and upper thighs to carry the rest of the garment
(fur shorts under the flap). The cost: in a crouch the back flap hangs away from the thighs as a stiff sheet.

**Short flaps open at the sides** (a loincloth, a tabard) may instead be ROW-RIGID: every vertex of a row has the same
weights (root plus an equal share of each thigh), so the cloth moves as a stack of rigid strips and cannot tear. Split
per side, one crouch stretched a flap 2-3x across the thighs; row-rigid, its stretch was 1.00 in every clip.

**Side pieces** (grass blades, fur tufts, strips on the hips): skinned as the skin under them, and placed clear of the
raised thigh's sweep: a blade at 64 degrees from the front lay in it and caused most of the crossings left after the
flap fix; from 76 degrees it did not. Their top segment stretches most (2.4x on a muscular crouch); a longer single
segment cut the hip with its chord.

**Long skirts and robes** (full rings, no legs inside): the cone. The centre vertices split equally over both legs, the
sides follow their own leg, and the hem clears the widest stride by 2 cm. A robe fitted snug to the hips folds at the
hip crease in the run and the attack (new crossings 46-75, stretch up to 5.3). The hip-crease handling that helped: the
rows below the hips on cone weights and a floor under the crease so the skirt cannot fold up into it (new crossings
18-40); the stretch stays 2.9-3.4, still over the limit, so a robe for a crouching body is not solved yet. Add no
cloth bones until the crossing check fails.

**Loose plates** (scrap armour hung on the trunk or a limb; a shell that wraps the shoulder is "Shoulder armour", below): rigid, one bone each, gapped, at least 1.5 cm off the skin, clearance measured against the
deformed base in every frame; where plates overlap at a joint they sit on different bones, the upper plate outside.

**Straps over the trunk.** Paint first: a flat strap on a trunk whose left and right have texels of their own. A mesh only where the trunk is mirrored, or the strap leaves the body or carries something that hangs. For a mesh one
(a baldric, a bow sling): `layers.trunk_strap_weights` - the chest above the lower chest, the
pelvis at the hip end, LINEAR between, never the spine. Skinned as the skin under it, a strap took spine weight across
the belly fold and cut into the belly and pelvis as the trunk pitched forward (stretch 1.7-2.1); with this rule 1.2-1.3.
A smoothstep over a short band put a 0.3 -> 1.0 chest jump on a 4 cm edge (2.05x).

## Shoulder armour

What the reviewer asked for, after a small disc on top of the shoulder: armour "around all sides of the shoulder (all 3 delts)", held by a leather strap broad enough to see, with "some edging
detail texture around the shoulder pad too". **[decided]** What did it, on four builds: **[ours]**

- **One shell round front, side and back,** from the top of the shoulder to a third of the way down the arm. Lay it by rays from the upper arm's axis, so it closes round the muscle on
  every build.
- **It stands off like a stiff plate:** its hollow follows the highest skin near it, not every dent, and its border comes back down onto the skin, so no gap shows from any side.
- **Each row turns with the arm by one share all the way round:** .62, .82, .95, 1 from shoulder to elbow, the rest on the collarbone. With the skin's own weights, which change from front to
  back, a plate is wrung like a cloth.
- **Tuck the skin it covers** about 9 mm in, moving with the plate, or it comes through when the arm rises. The plate keeps 4.5 mm over the skin. Spikes sink their feet about 1 mm.
- **The rim is what makes it a thing:** folded over, laced, nicked, its thickness lit. A plate that ends in a line is paint.
- **The strap is paint** across chest and back, wide, worn pale at both edges with a stitched line, running on over the plate (rule 2 of "Paint or mesh").
- **The material by class:** hide, turtle shell, lashed slate. Same shell.
- **Check it with the arm up,** forward, back, across the chest and overhead, as well as in every clip: count the skin points that stand over the plate, frame by frame. No `lp` command does it
  yet; `lp check` motion.pieces counts the crossings.

## Anchors: attached at every base point

**The failure:** spikes standing a few millimetres beside the arm wraps they should grow from, feathers and a trinket
skull hovering over a headdress band. Each part had been placed by its own rule (a lift off the skin, a ray, an offset);
nothing tied it to what it sits on, and nothing measured it, so a refit of the band or wrap left it behind. Invisible
in a full-body sheet, obvious up close and in motion.

**The rule.** A part attached to the body or to another piece DECLARES its parent and ALL its base vertices; a seat
step puts them there after the parent is final; a check proves it in every frame.

| Call | What it does |
|---|---|
| `layers.anchor(pc, id, base, parent='skin', parent_parts=None, body=None, depth=1.5 mm, carry='rigid', weights=None, parent_tris=None)` | Declares part `id` of piece `pc`. `base`: position indices, ALL of them; a list of lists for several contact groups (a strap's two ends, a clasp's prongs). `parent`: `'skin'`, `'self'` (a sub-part of the same piece, named by face part) or another piece's name. `carry`: `'rigid'` (best-fit rotation and translation), `'translate'`, `'blend'`, `'none'`. `weights`: `'mean'` of the base (default for rigid), `'blend'`, `'keep'` |
| `layers.seat(G, pc, parents=None)` | Each base vertex to the nearest parent point, sunk `depth` along the parent's normal (nothing into a two-sided card), taking the parent's interpolated weights and EVERY morph delta there; the body follows (`carry`) and takes the base's weights and deltas |
| `layers.write_piece_atlas` | Also writes `<piece>_atlas.anchors.json` (face part per triangle, anchors in glTF corner indices) |
| `layers.joined_anchors(info, names, paths, out_json, held)` | The joined model's sidecar; weapon slots are `held` |
| `lp anchors <joined.gltf>` | The check (below) |

**Worked example: a spike on an arm wrap** (the wrap is paint, so the parent is the skin, narrowed to the limb):

```python
k0 = len(pc.P)
spike(pc, base, direction, radius, length, 3, 'spike', uv, weights)   # a 3-sided base ring, then the tip
ring = list(range(k0, len(pc.P) - 1))                                  # every vertex that should touch
layers.anchor(pc, 'spike_L%d' % k, ring, parent='skin', parent_tris=limb)
...
layers.seat(G, pc)     # after every spike is declared; replaces any lift or per-vertex conform
```

**A feather in a headdress band** (one piece; the band's faces have part `'band'` and are conformed first):

```python
layers.anchor(pc, 'feather_3', quill_root, parent='self', parent_parts=['band'])
layers.anchor(pc, 'trinket', skull_underside, parent='self', parent_parts=['band'])
layers.seat(G, pc)
```

A part needs base vertices to declare: a spike's base ring, a quill's root, a trinket's flat underside or its cord's two
ends. A part that only touches at a point (a sphere on a band) gets a flattened underside first.

**The check** (`lp anchors`, `layers.check_anchors`), with why each number:
- **anchors:** every base vertex's signed distance to its parent surface <= 0.5 mm (touching or sunk) at the bind and in
  12 frames of every clip, on every body. Seated 1.5 mm deep, the worst base vertex over every frame of the test build
  stood +0.3 mm off its parent (bases ride a deforming surface); 0.5 catches a part that slides off without failing a
  seated one.
- **orphans:** every connected component of every mesh layer must be GROUNDED at the bind: linked to the skin, to an
  anchored part or to a held weapon's grip by a chain of components each within 2 mm of the next. A feather whose two
  sheets touch only each other is not. Also reported at 6 mm (not judged): what floats even there hovers; what passes
  at 6 and not at 2 is conformed cloth at its offset, not resting on the skin.
- Before anchors, the four outfits had 4-59 floating components each at 2 mm; after, every anchor passed on every body
  and nothing floated at 2 or 6 mm. Seated bases add bind-pose crossings with their parent by design: split contact
  from real crossings before judging a layer's bind count.

**Held weapons are one object, one mesh, and run through the hand.** The shaft, haft, handle or shield bar is one continuous
piece from end to end, rigid on the grip bone, straight or bent the way the wood grew. It enters one side of the fist and
leaves the other.
- **Never leave a gap for the fist.** The two ways of doing it were both tried on the goblins and both read as a broken weapon
  up close: split and capped (the stub below the hand floated 6-9 mm off it), and started at the fist's top face (a haft with no
  butt, balanced on the knuckles). A thin pin through the fist joins the mesh and still looks broken.
- **The fingers may cross the shaft.** A mitten fist has no clear tunnel: the closed fingers sit on the grip's axis in every
  clip. Inside the fist nobody sees it, so it is contact (`joints-and-motion.md`), not a crossing to clear. Keep the shaft at least
  0.16 of the hand's length (wrist to knuckles) in half width there, so it fills the hand and shows no neck beside it.
- **A one-handed haft ends in a butt below the fist:** 0.8 to 1.05 of the hand's length from the fist's middle, about 1.9 for a javelin.
  Shorten it where it would meet the body or the ground. Check it in every clip, attacks and the death first.
- **No triangles are saved by the gap.** Caps and an extra ring cost as much as the stretch between them (measured: 6 to 12 more on
  a one-hander that gains a butt, 10 fewer where a pinned gap went).
- **For a light, crowd version, fill the fist** (`hands.md`, "A filled hand"): the shaft runs straight through it.
- **The striking end reads the right way round** at the game's camera. A jaw bone used as a club "almost looks backwards", since its weight sat by the hand; a boulder in a split branch, bound with sinew, read at once.
  **[decided]** Heavy end far, narrow end in the hand.

Weapon mounts scale uniformly with the Height option, so a planted staff still reaches the ground.

## The head slot

**Our hair is a separate mesh**, so every head layer declares a hair rule (`layers.HAIR_RULES`): `keep`; `hide` (a
helmet); `capped` (hidden, the layer carries a short cut piece); `clip` (only the hair inside the layer is hidden: a hood
over a crest). Each hairstyle has a volume class (flat, full, tall, long) to plan the rules by.

**One object = one mesh and one texture.** A skull helm is one animal skull: braincase, face, orbits, snout, horns and
teeth are one closed skin with one chart, grown out of the same surface with holes, bridges and lofted rings. A snout
built as a block abutting the dome read as stuck on. Things that are physically separate objects (feathers in a band, a
trinket tied on, beads, cords, a clasp) stay separate pieces, each anchored. Ask: would it come apart in your hands? It holds for paint too: a wolf pelt
hood painted ear, brow and cape apart read as a jumble, and was mended as one pelt, its fur combed from the nose back. **[decided]**

**Two halves on one chart meet in the middle.** Blotches, wear and blood that touch the midline there make a mirror image, an ink blot. Keep them off it, put
something real on it (a skull's own seam), and lay red paint in strokes.

| Head-slot kind | Construction | Triangles |
|---|---|---|
| cap, or a cropped piece of hair under a helm | a thin shell 2-6 mm off the scalp (a hairstyle of its own: `references/hair.md`) | 80-250 |
| hood / hat | a shell plus a brim or folds | 120-350 |
| helmet | its own forms; the inside fits the head (rim 3-6 mm off the skin) | plain 150-350; hero or organic 400-700 |
| attachments | separate small pieces, anchored | 8-60 each |

A helmet hides the scalp it covers (a `hide` predicate: every corner under the inner shell, at least 1.5 cm inside the
rim, all corners on the head bone). An open helm on a big-faced head hid only 40 of 316 head triangles; a closed one
hides 250-300. **A hero outfit stays at or under about 2.2x the bare base** (the heaviest measured: 2623 / 1220 =
2.15x, a 654-triangle helm included). Cheapen a helm in this order: the inside arcs, horn sides 6 -> 4, the teeth; the
orbits and the continuous face last, because they are what reads as a skull.

**An animal-skull helm** (measured on CC-BY museum photos of a goat skull, side, front and three-quarter, and a cattle
cranium from above; ratios only):
- **Orbits are real sockets, not tubes.** A complete bony ring about 0.2 of the skull's length, slightly taller than
  long, the rim a thin lip widest at the top and behind (the postorbital bar). The cavity is a cone that slopes in all
  round toward the back and inner side, shallow at the front: a lip ring at 80%, a deep ring at 45% with an irregular
  outline, the floor about 2.3 cm in; painted lit bone at the rim into dark. Seen from the front the orbits stand out
  beyond the face like goggles, opening out and 15-25 degrees forward. A straight tube read as a pipe; a painted blob
  reads flat.
- **The snout is lofted from the cranium**, one continuous profile: deepest at the orbits, the nasal line falling
  steadily to a thin premaxilla. Facial length about 0.55 of the skull; nasal tip about 1.7 orbit diameters ahead of the
  orbit centre; face depth 1.4 / 1.2 / 1.0 orbit diameters at 0.5 / 1.0 / 1.5 ahead; the tip 0.35-0.4 of the width
  across the orbits. Wider low than high in section.
- **Horns swell out of a boss** just behind and above the orbits, close together, an oval root (long fore-aft) with no
  step and a slight ridge (the burr) where the sheath starts. A horn root needs its own loft station between the
  forehead and the orbit; pushed forward without one the quads fold (aspect 18-41).
- **Enough polygons for the organic form:** a 654-triangle helm spent 188 on the outer bone (11-vertex sections), 80 on
  the orbit cavities, 54 on the nasal aperture, 108 on horns with burrs (6 sides), 24 on teeth, 68 on rims and 132 on
  the never-seen inside.
- Checks: closed, one piece, no self-crossings; rim gap median 3-6 mm on every body; 0 crossings with the skin in every
  clip; slivers under aspect 10; side, 3/4, top and front views show one continuous profile, the cavities reading from
  geometry first.

## Checks for a layered character

- `layers.layer_motion_check(joined, ranges)` on every body with its own clips: new crossings beyond the bind 0
  (`CROSS_NEW_MAX`), edge stretch at most 1.35 (`STRETCH_MAX`), squash reported (0.35). Judge each body's own clips.
- The gap check above (median <= 6 mm, p90 <= 12) on every worn piece, hanging vertices left out, at the bind and in the
  idle.
- `lp anchors` on every set's joined model on every body, and on its Height ends baked with `lp height --bake -1/+1`
  (anchors held on all 24 bakes of the test build).
- `lp check` on the bare base and on each joined model. On a joined model `mesh.closed` (open single-surface cloth) and
  `mesh.loose` (separate pieces) fail by design: lp has no layer-aware variant yet. Say so in the report.
- An `lp preview` sheet you actually look at, and crops of the head, neck and waist at bind and idle from four sides:
  a 480 x 360 sheet is too small to see a piece in the skin.

## Primitive, worn, makeshift gear (a style)

For a primitive or tribal outfit (a goblin or orc band, a stone-age people):
- **Materials:** raw-edged hide and fur scraps, rawhide; bone (animal-skull helmets, bone and tooth necklaces, bone
  toggles and spikes); knapped stone or flint blades and axe heads; branches and crooked hafts; sinew, cord and rag
  lashing; plant fibre (grass skirts), shell, slate, river stone. Nothing forged, finished or symmetrical. Settle one question first: do they have metal? The reviewer's
  goblins are Stone Age and have **none at all** **[decided]**. A people who live beside smiths may have scavenged scrap, dented and lashed on, and then the scrap blades below.
- **Finish:** frayed hems cut in uneven points; holes, crude patches and big stitches; dirt, stains and soot; mismatched
  pieces; cloth wraps on the forearms and shins.
- **Weapons:** a bone, stone or chipped scrap blade on a wrapped grip; a stone or bone axe lashed to a crooked haft
  (chipped, lopsided outlines, a flake notch); a crude self bow; feathers and teeth tied on (anchored).
- **Pigment is rubbed on by hand**, not printed: `layers.worn_pigment` and `layers.smudged` (`texture.md`, "Painted
  muscle and worn paint").
- **Read it at the game's camera.** A clean slab tunic read as a backpack; a long torn hem, slack drapes and a sagging
  neck read as a sack. A hood whose front cape columns hung past the face read as long red hair: end the cape at the
  collarbone.

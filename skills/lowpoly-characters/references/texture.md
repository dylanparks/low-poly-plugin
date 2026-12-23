# Texture for characters

## Charts

A standing person can't share an animal's side-view pelt: the chest, the face and the shins face forward and would be
edge-on in it. Each region is unwrapped round its own axis, ring by ring: a row per ring, the angle round the ring across.

- **Body and head.** The torso and the head span the front midline to the back midline, with no seam on either.
- **Limbs and hands.** The legs, feet, arms and hands wrap all the way round, the seam on the inside where the camera
  sees least.
- **Mirrored, except the hair.** Both sides share the left's texels. The hair isn't symmetric: a plain shell's chart wraps the whole
  way round, each side its own texels.
- **Density.** The head and hair at twice the body's density, the ear 2.6 times on its front and 1.6 on its back. The
  first build's face ran about 2 mm a texel: an iris about 6 texels across.
- **A separate piece gets its own chart.** Mapped to the nearest ring, it shares that ring's texels: the old ear was a
  blob of ear colour painted on the side of the head. The ear's front and back are two charts, each flat in the ear's
  plane, so the paint knows which side it is on. A rim vertex is shared by both faces, so its normal can't tell them.

## Seams between regions

- **A strip that mixes two regions goes wholly to one.** The strip from the jaw down to the neck's top ring alternates
  triangles with two jaw corners and two neck corners. Assigned by majority, its triangles alternated between the head's
  chart and the body's, painted with two lights: a sawtooth of light and dark under the jaw. Give the whole strip to the
  head, and give its lower ring its own row in the head's chart. Left to the nearest ring's coordinates, the throat
  overlapped the mouth's texels and showed the mouth's lines.
- **Make the two paints agree where the seam sits.** Down the neck to its top ring, the head's baked light becomes the
  body's formula. Anything painted on one side only (stubble) fades out before the seam.

## Paint placed by where the skin faces

Position chooses what is painted where (lowpoly-core's rule: "paint by position, not by facing"; a zone or colour
switched on each face's normal draws a hard line along the faces' edges). Facing does two smaller jobs, always from the
smooth, interpolated normal and through a soft ramp:

- **The face's features belong on its front.** Paint limited by depth alone reaches the jaw's underside, which lies
  inside the face's depth: fade the mouth's lines and shadows out where the skin stops facing forward (a ramp on the
  normal's forward share from about 0.15 to 0.45).
- **Shade by the mesh's own surfaces wherever possible.** Downward faces are in shade: under the brow ridge, the nose and
  the lower lip, the jaw's underside. Then the shading stays matched when the mesh moves.
- **The head's baked light is gentler than the body's.** The face's forms are small and steep, and the renderer lights
  the mesh as well. Darkening downward faces about 15% on top of the renderer's own lighting made a heavy chin.

## Options the player changes: masks and tone ramps

- **An option is a mask plus a ramp.** Each option (skin tone, hair colour) is a greyscale mask of the texels it recolours
  plus a ramp of colours. The viewer and the game recolour masked texels by `tone / painted`, keeping the paint's shading,
  so paint everything in shades of one mid colour.
- **A colour picked from a row** (a garment's dyes) is a `color` option: the same mask and painted colour, with swatches in place
  of the ramp. Up to four masks in all. Designs apart from their colours: `clothing-and-skin.md`.
- **Skin tone ramp.** Palest to darkest natural skin, the dark end following the Monk Skin Tone Scale (Monk 07-10, CC BY
  4.0), its deepest two warmed a little so the warmth runs smoothly along the slider. A little sheen keeps the painted
  highlights on the deepest tones. The first build's ramp: (238, 204, 179), (222, 177, 142), (198, 148, 110),
  (165, 115, 80), (130, 92, 67), (96, 65, 52), (64, 47, 35), (48, 34, 26).
- **Masks are exactly what was painted, mixed by share.** The brows are in the hair colour's mask, not the skin's. Masks
  mixed one after the other, or a hair mask wider than the brow's paint, left a pale halo round the brows on dark skin.
- **Hair colour.** Its shadows soften toward the platinum end, and a sheen keeps the highlights on black.
  Paint light and shadow as brightness only, so they hold on every colour. Where a painted highlight passes full
  brightness on a pale tone, scale the whole colour down and ease it toward white; clipping each channel on its own turned
  platinum's highlights a little green.
- **Texels shared by a masked region and an unmasked one.** The GPU blends neighbouring texels, so every edge has
  part-masked texels. The viewer unmixes them against the blend of both painted references: the unmasked share is the
  texel less the painted skin's share at the texel's shading. Without that, the unmasked share kept the painted pale
  skin, a peach line at the collar on dark tones.
  - Partial texels in the paint itself are fixed where they are made. On cloth, a texel shared by skin and cloth goes
    wholly to the side that covers most of it.
  - A mask narrower than its paint is raised to the skin share each texel's colour shows. The first build's skin read
    1.32 red to green, its shirt 1.05-1.10, and its shaded shirt up to 1.13: start the rule there, at 1.15.
  - Where a feature is only a few texels wide (an open collar's V, 3-4 texels), nearly every texel is a blend. Take the
    cloth's share out of the colour of texels that are mostly skin and make them skin, or the cloth's white mixes with
    the tone into pink.
- **The eye's opening is not skin.** A face's skin mask must leave out the whites and the iris, or the tone tints them.
  Cut the mask in from the lids by about a texel, so the texels on the lid's edge, part lid and part eye, stay skin:
  left out, their painted pale skin showed as a rim on dark tones.
- **The viewer's light can push a tone past full brightness.** It lights a surface facing up into its sun (a neck's base,
  an open collar) at about 2.2, the face's front at 1.3. Clipped one channel at a time, red saturates first on brown
  skin while green and blue keep climbing: (0.46, 0.32, 0.24) x 2.2 came to salmon. The character viewer scales an
  over-bright colour down whole, keeping its hue, and eases it a little toward white.
- **Check every option at its extremes:** the darkest skin, the palest and darkest hair, every body type.

## Hair painted along its flow

This is for a plain hair shell: the first build's, a small figure's, a crowd's. Hair modelled in locks, its hem, its light and shadow
and its fades are in `references/hair.md` (types 1 to 2b).

- **Build the flow field.**
  - **Whorl.** At the back of the crown, about 2 cm off the midline on the part's side, clockwise in most people (about
    70%).
  - **The part.** Hair diverges from it on both sides.
  - **Combing.** The swept side runs across and forward into the fringe.
  - **Gravity.** It takes over on the sides and the back.
- **Paint along it.** Clumps and strands are noise smeared along the flow by short streamline tracing (line-integral
  convolution): big clumps about 1.4 cm, medium clumps inside them, a few strands, and the layers' ends shading the layer
  beneath.
- **Two highlights** across the strands (Kajiya-Kay): a narrow bright one shifted per clump so the band breaks up, and a
  wider dim one masked by strand noise for sparkle.
- **What failed first.** Stripes round the head's axis, parallel stripes and repeating lock tips all read as wood planks;
  noise without flow read as marble.
- **The hair's mesh.**
  - **Edge.** A smooth hem, split only where the hair parts: the part, the fringe's edges, the temples, round the ears. A clean
    taper over the ears. One sawtooth all round read as goop.
  - **Standoff.** Each edge vertex is set a few mm off the real skin: 2.5 mm, 5 at the nape.
  - **Clearances.** The fringe's tips stop above the brows. The edge over the ears clears the helix's top.

## Painted muscle and worn paint

**Muscle is painted as form, not lines.** Abs drawn as dark grooves (a six-pack of soot bars, lines a texel wide) read as
hand-drawn marks on the skin. What reads as part of the model is each mass lit and shaded: per block a lit top, a soft
shadow under it, soft grooves fading at the rectus' edge; the linea alba and linea semilunaris as soft shade; the
pectorals lit across their upper middle and turning under into shade at the lower edge, with the shadow they cast on the
ribs; the serratus' digitations slanting down toward the front; the obliques a soft roll over the hip. Paint it in
neutral warm light and shade at partial alpha (about 0.34 light, 0.56 shade) so it works on any skin tone, and keep those
texels IN the tone recolour: only cloth and pigment clear the tone masks. Place it from the body's measured landmarks
(the tendinous intersections' heights, the pectoral's lower edge, the rectus' lateral edge), anatomy first.

**War paint and pigment are rubbed on by hand** (`layers.worn_pigment`, `layers.smudged`): a ragged, fingered edge;
uneven loading; dry-brush streaks along the stroke; patches rubbed off; worn thin on the high points of the painted form
and thinner in the creases; smudged along a drag direction; darker and a little cracked where it lies thick. A clean
signed-distance shape at full alpha read as a decal. Handprints, claw marks, bands round the arms, a band across the
eyes, stripes on the cheeks all take the same treatment.

**Supersample every painter** (`lowpoly-core/references/texture-method.md`): without it each line edge is a hard
staircase of texels, which the reviewer read as "drawn in an old paint program".

## Clothes and bare skin

How painted cloth, leather, hide and fur get depth, and how the neck, arms and hands match the face, is in
`references/clothing-and-skin.md`.

## Attached pieces: the ear

The general method (blend the piece's normals with the skin's, a broad root, the root painted in the skin's shaded
tone) is `lowpoly-core/references/texture-method.md`, "Attached pieces". On the ear: its normals fully the head's at
the helix's root, the tragus and the two root points, about 0.55 over the shell; its back and the head's contact shadow
round its root both 0.40 toward the skin's shade.

## Hair that moves

Short hair is rigid on the head bone. A ponytail or a few locks take spring bones baked into the clips: `lp bake-springs`
(`lowpoly-animals/references/locomotion.md`, the spring bones). Long hair that rests on the shoulders needs more:
`references/hair.md`, "Hair in motion".

## Faces and hairstyles as parts

When a character has several faces and several hairstyles, build them as parts, not as one whole model per
combination: every new hairstyle would otherwise cost one model per face.
- **A face is a morph target plus a texture.** Faces are vertex moves on the same head (`head-and-face.md`, "Faces of
  different populations"), so each is a morph target on the body, and its paint is its own texture. The face option
  sets the morph and swaps the texture and masks.
- **Every face uses the base face's UV layout.** The head's chart is laid out from its geometry, so a face's moves shifted
  its texels by up to 3 and nothing could be shared between faces. Lay out the base face first, then build each face's
  geometry on that layout. Copy every row the layout reads, including any sliced copy of a row.
- **A hairstyle is an attachment plus an overlay.** Its mesh is a separate piece on the same skeleton, with the same morph
  targets (each built against that face's or body type's head, so the hair follows a wider cheekbone). What it paints on
  the skin (a feathered hairline, a nape's taper, a skin fade) and its own texels are an RGBA overlay laid over any
  face's texture, and its masks likewise.
- **The overlay is exact for blends toward the hair's colour.** Every hair effect on the skin blends toward the hair's
  colour. From a bare build and a haired build of the same face, each texel's alpha is the blend that turns one into the
  other, with the colour that makes it exact. The hair's own chart is opaque, padding included: take the chart's whole
  box, because the build's padding reaches past the texels tagged as hair.
- **Check the overlay against the full builds.** On the base face the overlay rebuilt the haired texture to within 1
  level, on two other faces too. On a face that widens the cheekbone beside the sideburn, about 100 texels round the
  temple differed, and the hair's baked shading by up to 24 levels.
- **The viewer composites the layers.** It joins the body and the hair into one mesh, applies the face's morph to both,
  and draws the face's texture, then the hairstyle's overlay, on a canvas (`character_view.py --help`: a style choice's
  `morph`, `texture`, `masks` and `attach`).
- **Brows, eyes and lips can be parts too.** Paint a bare skin per face, and each feature as an RGBA layer over it with its own
  tone-mask layers: a brow takes the hair's colour, an eyeball and its lashes neither tone, a lip the skin's. Each is a style
  option whose choices attach a stub model (`layers.write_stub`) and an overlay; a face's `sets` picks its usual three.
- **Paint that follows a slider.** A morph target moves the skin, not the shade painted on it: a heavier brow casts no deeper
  shadow. Give the morph option a `shade`: a small grey map an end, the log of how much the skin's light changes with that
  target full on (`character_view.py --help`). Logs add, so any mix of sliders is a sum of maps. Read the light off the moved
  mesh (direction, occlusion, curvature), and leave out where one piece slides over another (the skin under an ear).

## Matching the skin of two builds

When parts from two builds share a body (a head from one build on another's body), match them like for like, on what
the player sees:
- **Compare like with like.** Match the body's skin to the face's lit front planes, not to the head build's own neck. Both
  builds painted their necks bright and flat, so matching neck to neck left the body brighter than the face.
- **Give the body's visible skin the head's baked light.** A neck painted flat read 166 on the front and 167 on the
  sides, against the face's 154 and 129. With the head's light model applied, relative to a front-facing plane, it read
  151 and 127.
- **A strip that bridges the two builds gets its own chart.** Under the jaw, a strip textured across the gap between the
  head's chart and the torso's ran about 5 texels, from the jaw's dark row through padding. On a taller neck that 1-texel
  jump stretched into a line round the neck. Give it a band of its own, unrolled round the neck, painted as one gradient
  from the body's colour at the ring to the jaw's at the top. A flat-colour test in the viewer tells paint from shading.
- **Bake shade where the viewer's light runs hot.** Skin facing up into the sun (lit about 2.2 against the face's 1.3)
  is darkened by (1.3 / light)^0.75 above the face's light, so it matches the face and still reads lit. Read the
  rendered pixels to confirm: the collar's V came to (255, 195, 149) against the cheek's (255, 198, 157) at tone 0.3.

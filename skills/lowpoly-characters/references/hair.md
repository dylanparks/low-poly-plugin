# Hair from a reference photo

Hair of any length is built from a short spec by `lowpoly.hair`. A reference photo gives the spec its numbers through
`lowpoly.tools.hair_ref`. The method comes from measuring low-poly game hair (polygons and texture) and real photos side
by side, and boiling both down to what a few hundred triangles and one 128-texel swatch can carry.

## What the low-poly hair does (measured)

Measured on 31 distinct low-poly head meshes (123 colour variants), short to long, each a closed mesh of 350-1300
triangles with a 128 x 128 texture:

- **Hair is half the head or more:** 50-85% of the triangles, 300-820 of them. A medium cut about 450-650, a long one
  about 600-800.
- **Polygons go where the surface turns.** Across each edge the surface bends a median of 19-25 degrees. About a fifth
  of the edges are nearly flat (under 8 degrees). A hanging sheet is a few long rows. The turn over the skull, the
  shoulders and each clump's ridge carries the rest.
- **The shell stands off the skull, closed.** One surface over the head: the head is its inside. A second surface
  exists only where the hair hangs free and its underside can be seen.
- **The hem is clump tips:** 8-13 across the back's outline, so 16-26 round the head. Each tip is 5-10% of the head's
  height deep (up to 14% on long hair). A layered cut is tiers, each with its own row of tips.
- **Long hair is two parts, split at the shoulders.** Locks in front of the shoulders: from the sideburns and temples,
  falling past the face onto the collarbone, a few clumps wide. A curtain behind them, down the back. They meet only
  at the hairline. One sheet across the top of the shoulder cuts through it, and through the arm in the armpit. Each
  part narrows toward its tips: a part that hangs as wide as the shoulders down to a straight hem reads as a cape.
  The front locks are a few clumps wide across the chest, never a string.
- **From the front, long hair frames the face in an A.** Measured on long reference meshes, in head heights
  (chin to the top of the hair):
  - width at the temples 0.68-0.74: close to the skull, a smooth dome, no crest;
  - at the eyes 0.84-0.93;
  - at the chin 0.89-1.16, as wide as at the eyes or wider;
  - half a head below the chin about 1.0-1.1.

  The hair beside the face is one continuous mass from the temple past the jaw. It flares out to the front of the
  shoulders, with the curtain behind the neck showing as wide as the head. No skin wedge shows at the temples.
- **The texture is a strand swatch in flow space:** v root to tip, u across the clumps, one swatch reused round the
  head.
  - **Streaks:** fine, soft and dense, 4-8 texels apart on a 128 texture, sd / mean 0.10-0.70.
  - **Light:** one soft highlight band near the top; roots a little darker, ends often lighter.
  - **Locks:** they separate (dark gaps, rounded tips) only toward the ends.
  - **Two families:**
    - Straight hair: a field of thin bright streaks on a darker base.
    - Curly or textured hair: tapered comma-shaped tufts, stacked in rows.
- **The face texture paints the hairline**, and the scalp under the hair is painted the roots' colour, so a gap
  between clumps shows hair, not skin.

## The generator: lowpoly.hair

`hair.build(Body(P, F, bone, C), spec)` builds the mesh. `hair.paint_swatch(spec, W, H, base)` paints its swatch. The
spec's keys are in the module's docstring. How it works:

1. **Seeds along the hairline the hair leaves.** A centre or side part fans down both sides and round the crown. A
   swept-back style is seeded across the forehead and down each side in front of the ear: those columns comb back
   over the ear, or with `front_fall` fall forward beside the cheek.
2. **Each line is traced** from its seed along its comb direction, turning toward gravity over `comb` metres. It slides
   over the skull at its `volume` and hangs below it, kept off the skin, and is cut at its length. The length is set
   front, side and back in head units: 0 the chin, 1 the crown.
3. **Lines alternate clump centre and clump edge.** Centres run longer (the tip), edges shorter (the notch), with
   jitter. Each centre is raised and each edge sunk (`ridge`), so every clump is rounded across.
4. **Rows go where each line bends.** Each row turns about `bend` degrees, with one row per `row_len` head heights of
   straight run. Every line of a tier has the same number of rows, placed on its own bends.
5. **Below the chin each line keeps to its side of the body:**
   - in front of it or behind it, `shoulder_gap` off, arms included;
   - the side is chosen by where the line, hanging free, passes the shoulders;
   - the sheet is cut between neighbouring lines that go opposite ways; one line shared by both parts would lie on
     itself down to the chin (a seam and flicker), while the half-column gap at the root sits over scalp painted the
     roots' colour;
   - the front parts flare from ear height down to `front_x` from the middle, over the collarbone. They are
     `front_width` across there, widening below the jaw;
   - each part is drawn toward its own middle over its lower length (`taper`; a fifth as much in front). This starts
     below the shoulders, so the curtain behind the neck stays as wide as the head.

   Below the shoulders' top each line is also draped onto the body under it, not left where it fell. It lies
   `shoulder_gap` (6 mm, the slab's centre) off the collarbone, chest, shoulders and back. Only the nape, behind the
   neck, hangs free. The push looks just under 1 cm ahead and to each side: a wider look holds the hair off the
   highest point nearby, so it floats 3-4 cm off the chest.

   A keep-clear pass then samples each hanging face, so a long straight row's chord does not sink into a rounded back
   or chest. Each corner moves by its share of the sunk sample: moving every corner by the deepest shortfall held the
   whole face a centimetre off.
6. **The slab is thick only off the skull.** The underside skips rows where the lines run straight. Root, tip and the
   open ends come to an edge, so the piece is closed.
7. **A clearance pass** pushes out any face whose surface sinks into the skull, sampled across the face.
8. **The swatch:**
   - a strand field 1-8 texels wide, tiling across;
   - locks that separate only toward the ends (`sheet`);
   - one broken highlight band, dark roots and an ends colour;
   - waves painted as a sway rather than modelled: a modelled wave costs a row every quarter period.

## From a photo: lowpoly.tools.hair_ref

1. **Look at the photo and mark it:**
   - the chin;
   - the top of the skull (under the hair's volume: the eyes sit about halfway from the chin to the crown);
   - the hair's outline, round it;
   - the view and the part.

   Save these landmarks as JSON (the tool's docstring gives the format).
2. **Run `python -m lowpoly.tools.hair_ref landmarks.json spec.json`.** It measures:
   - lengths in head units, by where round the head the hair ends;
   - the volume over the skull and at the temples;
   - the palette by height (roots, mid, ends) and the highlight's height;
   - the streaks' contrast across the strands;
   - the clumps from dark gaps toward the ends, scaled to the round of the head;
   - the hem's tooth depth and the sides' sway.

   Its contrasts are scaled down to what a 128-texel swatch reads at.
3. **Set what one view cannot show by eye:** the back's length on a front view, the part's place on a side view, tiers
   and front-falling sides. Name the photo in the spec's `reference`.
4. **Simplify.** The photo's hundred locks become 12-20 columns; its strands become the swatch's streaks; a wave becomes
   paint.
5. **Check:**
   - `lp check` on the head with the hair merged: `mesh.closed` 0, `texture.seam_worst` within 0.25;
   - no hair inside the body in any of its shapes (base, thin, muscular).

     The hair's morph targets move it with the skin under it. Below the chin they are then kept clear of each morphed
     body, as in step 5, because a muscular chest outgrows the skin's average move. The base shape is the one to
     collide against: taking the widest shape counts the change twice and throws the front locks 6 cm off the chest;
   - render front, 3/4, side and back;
   - beside the photo: the hem's height, the silhouette's width at the jaw, the colour of roots and ends.

## What went wrong on the way

| Fault | Cause | Fix |
|---|---|---|
| Hair like a helmet with blotchy paint | a ring shell from crown to hairline, painted per texel | clump columns traced from the hairline, one strand swatch in flow space |
| Polygons on flat runs, few on the skull | rows spaced evenly by length | rows placed by each line's own bends |
| Half the triangles invisible | an inner surface lying on the skull | the underside only where the hair hangs free |
| A dark band across the hair | the underside skipped a row across a bend and cut out through the top | skip rows only where the lines run straight; keep the first row off the skull |
| Holes at the back of the crown | rows shared across lines that bend at different places; a wide face spanning a curve | rows per line; the clearance pass samples across each face |
| Bare temples and sides on a swept-back style | seeds only along the front hairline, combed up | seeds down the sides in front of the ears, combed back over them |
| Front strands like noodles | separate thin ribbons off the shell | the curtain's own sides falling forward beside the cheek |
| Zebra stripes and blocks | locks, dark gaps and wave bands painted the whole length | fine streaks first; locks only toward the ends; waves as a sway |
| Open edges, then edges shared by four faces | a sheet with no inside over the skull; flat interior lines in a closed slab | inner rows only where the slab is thick; the zipper never reuses an outer diagonal |
| Long hair cutting through the shoulders into the armpits | one sheet from the forward-falling sides round to the back, over the shoulder's top; arms left out of the collision | two parts, in front of and behind the shoulders, each kept clear of the body with its arms |
| The bottom like a cape | the back hanging as wide as the shoulders to a nearly straight hem | each part tapers toward its middle; deeper, uneven clump tips |
| Front locks thrown forward off the chest | the push round the shoulder kept as the line's heading | the heading from the free step: a push moves the line, it does not aim it |
| The back showing through the curtain on a muscular build | the morph moved only the corners; a long row's chord sank into the bigger back | the morph targets kept clear of each morphed body, sampled across the faces |
| The hair folding through itself when the head turns | the weights blended from head to chest over 6 cm | the blend over the neck's length, from the ear's lobe to below the chin |
| From the front: bare temples, a crest on top, two strings beside a narrow jaw | front locks hanging straight from the sideburn; the back tapering from a third of the way down; lift and ridges on the crown | front parts flaring out to the collarbone (`front_x`); the taper starting below the shoulders; a lower temple hairline, less lift and ridge |
| Hair floating over the shoulders and chest | a 1.2 cm clearance taken from the highest point 3-4 cm around; nothing drew a line back once clear; the keep-clear pass lifting whole faces | lines draped onto the body below the shoulders' top, 6 mm off; the push looks under 1 cm around; corners moved by their share |
| A colour seam where the underside meets the top | the underside painted from a dark band of its own | the underside shares the top's texels; the light darkens it |

## Reference photos

Viewed for measurement only; not stored.
- **Shoulder-length centre part:** `File:Audi_quattro-Cup_37.JPG`, Werner100359, CC BY-SA 4.0.
- **Long, swept back, side view:** `File:Jared_Leto_Soho_(cropped).jpg`, James Ackerley, CC BY-SA 3.0.
- **Long-medium, shaggy tips:**
  `File:26th_Tokyo_International_Film_Festival_Yakusho_Koji.jpg`, Dick Thomas Johnson, CC BY 2.0.
- **More references:**
  - https://commons.wikimedia.org/wiki/Category:Men_with_shoulder-length_hair
  - https://commons.wikimedia.org/wiki/Category:Men_with_long_hair

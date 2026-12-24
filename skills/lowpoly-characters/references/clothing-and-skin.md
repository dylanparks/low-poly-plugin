# Clothing and skin: painted, but with depth

How to paint clothes on a low-poly body so they read as cloth, and bare skin so it matches the face. Read it before painting any
garment, wrap, strap or bare limb. The functions are in `lib/lowpoly/cloth.py`; `python lib/lowpoly/cloth.py --swatches out.png`
draws every material. The outfit a character wears with no armour equipped is always paint (below); for everything else, whether a
piece is paint or mesh is `outfits-and-layers.md`.

It comes from repainting one built character (a linen shirt, wool trousers, leather belt and boots, bare neck, arms and hands)
whose first outfit the reviewer called "quite flat like body paint". Numbers without another source were measured on that
character at 274 texels a metre; "judgement" marks the rest.

## Why painted clothes read as paint

Look for these first. The first outfit had all of them.

1. **No thickness.** The garment ends on a hard line of colour: no lip, no stitching, no shadow on what is under it.
2. **No folds, or folds in the wrong place.** Soft noise in place of folds. Mirrored left to right, it makes ink-blot shapes on a
   chest and camouflage on a leg. Real folds start where cloth is held.
3. **The muscles show through as shade.** Cloth bridges hollows: a shirt shows its own folds, not the abdomen.
4. **Pale cloth with no room left.** A front face is lit about 1.9 times in the viewer, one facing up 2.7. Paint above about 0.5
   burns out there, and the folds with it. The first shirt was painted at 0.84: white from the chest up.
5. **One finish for everything.** Cloth, leather and brass all equally matt, with the same soft edges.
6. **The chart, not the paint.** Shoulders stretched 23 to 1, a thumb folded to a line, hip triangles lying over the belt's
   texels (a belt cut into teeth). Fix the chart first: no paint survives it.

## The four things that make depth

**1. Edges.** The strongest cue, and the cheapest. Every garment's end gets three things (`cloth.edge`):
- a lit lip 4 to 7 mm wide, with a thin dark line behind it;
- a stitched line where the piece would have one, 9 to 13 mm in;
- a shadow on what is under it, darkest at the edge and gone in 1 to 2.5 cm: longest under a hem, shortest over a top edge.

A turned-back cuff or boot top is a band of its own: lit along its upper edge, the sleeve above it shaded, the skin below in its
shadow. Cloth tucked into something darkens as it goes in.

**2. Folds from where the cloth is held.** Lay each fold as a path on the skin (`drag`, `fan`, `zigzag`, `gathers`), each a ridge
with a deeper valley on one side. The usual places:

| Where | What | Call |
|---|---|---|
| a belt, cuff, yoke, drawn neck | short pipes, uneven in length and spacing | `gathers` |
| an armpit, a crotch, a strap's end | long pulls that fan out and fade | `fan` |
| inside an elbow, behind a knee, trousers on a boot | a zigzag: each starts beside the end of the last | `zigzag` |
| a slack side, a hip, a thigh | one or two long soft falls | `drag` |

- Fade a fold's free end over half its length. Keep the held end hard.
- Never even spacing, never rings right round a limb, never a short stroke on its own: it reads as a scratch or a stain.
- A mirrored texture mirrors every fold. Hide it: no fold crosses the front midline, and something real sits there (a placket, a
  slit, laces, a fly).
- Cloth that is loose takes fewer, wider folds; cloth that is tight takes thin ones that point at what pulls it.
- The largest folds are 1 to 1.5 cm half wide and 5 to 8 mm high: they are what is left at a game camera.

**3. Light that belongs to the fold.** `relief` turns height into light and gives only the difference from the bare mesh, because
the engine lights the mesh already. Two rules keep it right when the character moves:
- Light it along `up_in_motion`, the way up averaged over the clips. On a hanging arm it points to the shoulder, on a limb that
  swings every way it is short, so its painted light is weak. Shade painted for the bind pose lights a sleeve from the wrong side.
- Average the shelter between limbs (under an arm, between thighs) over the same frames.

**4. The material.** Same folds, another finish (`cloth.MATERIALS`):

| | Folds | Edges | Light |
|---|---|---|---|
| linen | many, thin, with crisp crests | thin lip, sharp shadow | a broad pale sheen, no point of light |
| wool | few, broad, round | thick lip, soft shadow | none: matt, lit by its fuzz |
| leather | only where it flexes | worn pale at the edge, a pressed or stitched line | a broad gloss on what bulges |
| hide | few, stiff, wide | thick and uneven | almost none, cloudy colour |
| fur | clumps in place of folds | ragged, a long shadow | on the clumps' tips |
| cord, rope | the twist of its strands | round: dark at both sides | on the middle of the round |
| metal | none | thin and bright | the only hard, narrow highlight |

Dark, dull and pale, matt beside each other do more than any texture: keep neighbours apart in value (belt against shirt and
trousers) and keep the smallest, hardest highlight for metal.

## Colour

- **Shade is a colour, not black.** Each channel falls at its own rate (`fall`): leather's and skin's shade turns warm.
- **Pale cloth is painted grey-beige, not white.** The light makes it white. Unbleached linen measures about (.63, .57, .48) in a
  museum's photograph, and that is about the ceiling. `cloth.paint` stops each material at its `top`.
- **Pull it away from skin.** A warm cream beside pale skin merges at a game camera. Take the yellow down until a bare forearm
  and a sleeve still part.
- **Hold back what faces up**, by the averaged way up (about 1.5 over the viewer's light, to the power 0.9), and deepen the folds
  there by a third: strong light flattens them.

## Texture

- A thread is about 0.3 mm, a tenth of a texel. Paint what a weave leaves at 3 to 8 mm (thick yarns, fuzz, leather's clouds)
  at 5 to 9% strength (`grain`). It is there in a close view and gone at a game camera, where fine weave only shimmers.
- Run it along the cloth: down a sleeve, round a strap, along the fur.
- Wear goes where things rub: knees, toes, cuffs, a belt's holes. A little, and soft.

## Skin

- **One shade for the whole body.** Take the face's falls (`cloth.skin`): warm shade, red falling slowest. The body's is gentler
  than the face's by about two thirds, or the neck turns orange.
- **Blood shows** at the knuckles, finger joints, palms, elbows and knees: redder, not darker (`flush`). Real skin is also a
  little paler on the inside of the arm than the outside, and redder on the face than the hand.
- **Form over lines.** A forearm is two soft swells with a hollow between, and tendons only at the wrist.
- **Hands need texels before paint.** A mitten hand reads as a hand with the clefts between its fingers, a row of knuckles, the
  nails and two creases in the palm. The first character's hand had 270 texels a metre and no
  room for them; at 520, on charts of its own for its back and palm, they all fit.
- **The garment shades the skin**: under a cuff, a collar and a hem.
- **The body goes with the head.** When a head is repainted or replaced, the body's skin is too: "fix the skin detail on the goblin bodies to match the new heads". **[decided]** Use the face's own ramp, grain and
  blotches on every bare part. Lay muscle, ribs, collarbones, knuckles, kneecaps and shins from the **bones**, so one painter fits every build, with a number a class for how much of each shows (an old
  one's ribs, a brute's veins, a peon's dirt). Fade that relief out at the neck's ring, and touch only skin.

## With the layer library

`layers.render_paint_layer(G, paint, ...)` calls `paint(p, n, region)` a point at a time, and every function in `cloth.py` takes
plain floats. Its colours run 0 to 1, a layer's 0 to 255. Build the folds once, outside the painter:

```python
FOLDS = cloth.gathers(place, 8, 175, BELT - .012, [-.09, -.06, -.12, -.07, -.10], .0085, .0062, spread=1.8, ends=(.03, .55))

def garment(p, n, region):
    d = p[1] - HEM                                                                    # metres inside the hem
    if d < 0: return None
    v, _ = cloth.relief(lambda q: cloth.height(FOLDS, q), p, n, (0., 1., 0.), 'hide')
    v *= cloth.edge(d, 'hide', 1, .012)[1] * cloth.grain('hide', p[1], math.atan2(p[0], p[2]) * .11)
    return tuple(255 * c for c in cloth.paint(HIDE, v, 'hide'))

def shadow(p, n, region):
    d = p[1] - HEM; under = cloth.edge(d, 'hide', 1)[2]
    return (0, 0, 0, 255 * (1 - under)) if d < 0 and under < .98 else None
```

- The shadow is a paint layer of its own, laid under the garment with `clears=()`: dark texels at a low alpha that leave the skin's
  tone mask alone, so it falls on every skin tone.
- With several clips, pass each point's averaged way up in place of `(0., 1., 0.)`: `bone_matrices` and `up_in_motion` give it per
  vertex, and the nearest vertex is close enough. A crouched creature needs it most.
- `place(a, b)` gives a point and its normal on the skin: a ray from the limb's axis, degrees round and metres along.
- A script that paints a whole chart passes arrays to the same functions (a 512 x 512 half at 4 x 4 samples takes about half a minute).

## The base outfit stays paint

What a character wears with no armour equipped is its base outfit, and it is **paint on the body mesh, with no geometry of its own**.
Equipped armour is laid over it as separate pieces (`outfits-and-layers.md`), so a raised cuff, boot top or hem would stand between
the armour and the skin it is fitted to. A sleeve that ends flush with the arm, seen edge-on, is right here: its depth comes from the
lip, the shadow and the folds. If something has to leave the body's outline, it is a piece of armour or gear, not the base outfit.

**Painted cloth gets this depth on everyone,** enemies too: the same method "for all models". **[decided]** What hangs or stands off a body (a robe's skirt, a flap, a mantle) stays a mesh and takes the same edges, folds
and grain in its own paint. To give a finished enemy better cloth, repaint inside the outlines its garments already have, on the full and the light model alike.

## Tops, bottoms, shoes and belts, each with its own colour

A base outfit a player customizes is four slots, each a design and a colour picked apart. The design is paint; the colour is not
part of it.

- **One colour for all the cloth of a kind.** Paint every top's cloth in one colour (unbleached linen), every bottom's in one
  (brown wool) and all shoes and belts in one leather, so one `painted` value and one dye give the same colour on every design.
  The material still shows, in its folds, grain and edges.
- **The colour is a `color` option** in the character file (`character_view.py`): a mask, the colour it was painted in, and
  swatches. Each design's `attach` carries its own share of that mask, so a dye holds when the design changes. The viewer takes
  six such masks: skin, hair, top, bottom, shoes, belt.
- **Only the cloth or the leather takes the dye.** Metal, laces, woven trim, leg wraps, wooden soles and a shirt under a jerkin
  keep their own colour: they are what makes a design read when the dye is dark, and what keeps two pieces apart when their
  dyes match.
- **Take most of the hue out of the shade** (about 70%) where the colour is picked. Warm shade and cool light look right on undyed
  linen and turn grey cloth brown and blue in patches.
- **Dyes darker than they should look.** The viewer lifts a front face 1.9 times: madder is painted (98, 33, 27) and seen as a
  red about (190, 64, 52). A little sheen (0.12) keeps folds on black.

**Two slots divide the body, two lie over it.**

- **Top and bottom split the texels at the waist**, and each covers its whole half: the arms' bare skin belongs to the top, the legs'
  and feet's to the bottom. Every bottom ends in its own waistband, so no belt is a choice too.
- **A bottom paints the whole leg**, down to a bare or stockinged foot, whatever shoe goes over it. Then a tall boot, a low shoe and a
  sandal all work with every bottom, and nothing of an old shoe is left behind.
- **Shoes and belt are overlays with soft edges**: opaque paint, and round it their shadow as black at part strength, so the shadow falls
  on whatever is under it, in its colour. Each clears the masks below it (black, with the paint's coverage), or the trousers' dye
  tints the boot.
- **Folds start under the edge that holds them.** A gather that begins on the waist's own line leaves a row of dark dashes there: begin
  it a centimetre inside the band.
- **Average only a piece's own samples** in a texel that two pieces share, or the edge goes dark.

**Bare arms and legs need the skin's depth.** Short sleeves and shorts show more skin than any other base outfit. Shade the
inside of the elbow, the forearm, the kneecap and the hollow under it, the edge of the shin, both heads of the calf, the ankle bones; redden the knee,
the elbow and the toes a little; and let the hem drop its shadow on it.

**A bare foot needs a foot's outline.** A base foot is often one wedge with a single point at the toe: right for no shoe and wrong for a
bare foot. The same points can carry a foot: the inner front corner of the sole is the big toe, the outer one the fourth toe, and the top
point comes forward to the toes' front edge, 3 cm up, so from above the outline has three front corners in place of one. Widest at the
ball, longest at the big toe. Give the two front points to the toe bone, lay the foot's chart out again (it had been stretched 9 to 1 round the
toe, and came down to 4 to 1), and look at every shoe: boots get a round toe too. Then the toes are paint: five capsules seen from above,
carried straight down the front face, a dark cleft between them and a nail each. Keep sandal straps at least two texels wide.

**Nothing on is a choice too**, in every slot, and it is a design like the others:

- **No shirt** is a painted torso. Write the muscles as one height map over the body (chest, collarbones, belly, ribs at the side, shoulder
  blades, spine and the cords beside it) and take the light from its slope and its hollows. Blur the map by about a centimetre: sharper
  than that and the belly reads as drawn boxes. Only the fold under the chest and the navel are crisp. Use the arms' and neck's own shade at the
  edges, blended over 5 cm, so no seam shows. The map sits on the skin's texels, so it follows the muscle slider.
- **No pants** is underwear, not a bare hip: medieval braies, loose undyed linen gathered into a roll at the waist, hemmed at mid thigh, with
  no dye row.
- **No shoes** paints nothing: the foot under every shoe is already the bottom's, bare or in hose.

**What can't go together is a rule in the character file**, not in the page. `"off_with": {"bottom": [6]}` on the belt turns it off while the
bottom is choice 6 (underwear): nothing is worn, its row is hidden, and its pick is kept for when the pants are back. Use the same for a
dye row with nothing to dye. A game reads the rule with `layers.is_off(option, values)`.

**Make the designs differ in cut, not in texture.** At a game camera only four things are left: where the garment ends, a line down
its front, the direction of its folds, and trim that keeps its own colour. Give each design a different set of them.

| Design | Ends | Front | Folds and construction |
|---|---|---|---|
| shirt | rolled below the elbow | a laced slit | gathers at the neck and belt, a back yoke |
| short sleeves | halfway down the upper arm | none, a round bound neck | a few slack falls, creases at the armpit |
| rolled sleeves | a thick roll above the elbow | an open slit with a collar | as the shirt; the roll in three turns |
| tunic | the wrist | a keyhole slit with a band round it | long soft pulls; gores in the sides, a square under the arm |
| jerkin over a shirt | no sleeve; the shirt's to the wrist | open, laced to the chest | few and stiff; back and side seams |
| doublet | the wrist, a standing collar | a row of buttons | quilting: channels down the body and round the sleeve |
| shorts | mid thigh | a drawstring | loose, fanned from the crotch; a narrow hem |
| knee shorts | just above the knee, turned up | a fly | heavier, few folds |
| trousers | a boot's top | a fly | crotch, knee, stacked at the ankle |
| wrapped legs | below the knee, then wraps to the ankle | a fly | loose; each turn of the wrap lies over the one below |
| hose | the ankle | a laced flap | tight, thin folds at the joints; a back seam, ties under the waistband, a garter |
| braies | mid thigh | a cord's two ends | full, gathered into a rolled waist |
| breeches | a buttoned band at the knee | none | deep pleats from the waist |

- **Quilting is shape, not stripes.** Shade each channel round, from its middle to its stitches, and keep the stitched line itself
  faint. Dark lines alone read as a striped cloth. Round a sleeve, the upper side of each channel takes the light.
- **Pleats fade in** over the first third of their length, or a row of bright dots shows under the belt.
- **Shoes** differ in height first (ankle, calf, knee), then in what they show: laces, a cuff, a buckle, bare skin.
- **Belts** differ in width and in what hangs: a buckle, a long studded end, a wide laced band, two turns of rope, a wound sash.

## Checks

- [ ] Every top with every belt and with none, and every bottom with every shoe and barefoot, on the slimmest and the heaviest body.
- [ ] The bare torso over every waistband, at both ends of the skin tone and the muscle slider, front and back.
- [ ] The soles in every clip: no toe through the floor.
- [ ] Every design in the darkest and the palest dye, and in grey: grey shows a stray hue that the other dyes hide.

- [ ] Old and new, same views, same light: front, back, side, each edge close up, and at the game camera's size. Look at them.
- [ ] The slimmest and the heaviest body, every skin tone, every clip at its widest reach.
- [ ] The base outfit adds no triangles: the body's count is the same with it and without it.
- [ ] Every garment's end has a lip and drops a shadow. Every fold starts where cloth is held.
- [ ] No part burns out: under 5% of the cloth above 0.98 in the viewer's light.
- [ ] `lp check`: `texture.limb_detail`, `texture.stretch`, `texture.seam_median`. Contrast alone proves nothing: blotches pass it.
- [ ] The chart first: nothing stretched over 4 to 1 where it is seen, nothing lying over another part's texels.

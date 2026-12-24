# Light models for crowds: half the triangles, the same character

How to make the version of a character that fills the screen, from a finished full one. Read it when an enemy will be seen by the hundred, or when a
finished character is over its budget. What every copy varies, and how hundreds are drawn, is in `lowpoly-core/references/crowds.md`; a figure
that was never near the camera is simply built small (SKILL.md §2, "In the background").

It comes from five goblins, 1,769 to 3,125 triangles, taken down to 978 to 1,589. **[decided]** marks the reviewer's own decisions (SKILL.md, "The tags"), **[measured]** numbers
read off those builds, **[ours]** choices that worked there.

## What gets one

- **Spend by how many are on screen.** Lesser types come in swarms, casters are common, elites are rare, there is one boss: the first two get light versions, elites and
  the boss keep theirs. The full model stays beside the light one. **[decided]**
- **"Without removing entirely the vibes of each character."** **[decided]** List the four or five things a player knows it by at the game's camera (an outline, a colour,
  a weapon, a gait) and hold them back from every step below.
- **Targets that held,** whole model, dressed and armed: small fodder 900, a scout 1,000, a shield bearer 1,300, a brute 1,400, a caster in robes 1,600. **[decided]** Real toes
  and rimmed armour added about 80 each afterwards, a price the reviewer took. The triangles saved are 41 to 51%. **[measured]**
- **Heads are trimmed at the source,** on the full model, with no crowd head of their own. **[decided]** (`head-and-face.md`, "Triangles where they show")
- One mesh, one material, one draw call. The full model's bones and clips, so no clip is made twice.

## The order

Start from the full model with its head and weapon on. If clothes, feet and armour are put on by a script that takes any model, run it afterwards on both versions, so both get the same; if not, start from the dressed one.

1. **Drop what is never seen:** skin under a hat, a skirt or a pad, judged over every clip and not only at rest. Keep one ring under every edge.
2. **Thin what is left** by folding away the edge that changes the shape least, counted **over every clip**, so a knee keeps what it needs to
   bend. Fold both halves alike. Hold back the face, the eyes, the outline and the wrists.
3. **Flatten small hanging things:** feathers, locks, flaps, teeth, rings. Each becomes a leaf cut to its outline, seen from both sides. **Solid, not see-through:** a
   cut-out texture costs more in a crowd than the corners it saves. **[ours]**
4. **Paint what lies flat:** patches, cords, straps, lashings, stitches, small trinkets, holes, folds. Paint each with three things its real piece gave: the
   shade it dropped, a lit upper edge, a dark lower one. A flat drawing of the piece without them reads as a sticker.
5. **Fill the hands** (`hands.md`, "A filled hand").
6. **Join everything** into one mesh, one picture, keeping each piece's part name and its anchors in
   the sidecar (`layers.joined_anchors`), so that a piece can still be found and moved. Draw both sides of every cut in the picture to the shade between them, or each cut shows as a line.
7. **Seat every loose piece** (below), then run the weapons through the hand once more (`outfits-and-layers.md`, held weapons).

## Nothing floats

**Every piece touches what it hangs on.** Braids must be "actually connected to the headband", and every accessory is checked "to make sure nothing is flo[a]ting". **[decided]**
Thinning moves the surface under a piece by millimetres, so this comes back each time.

- Write a list: each loose piece and the thing it hangs on. No piece is left off it.
- Measure each and move what does not touch. Do it last, on the thinned model.
- `lp anchors <model>` proves it over every clip, at 12 frames each (`--frames` for more). It is the check for this rule; a model whose pieces have no declared anchors is not checked by it.

## Compare

- [ ] Full and light side by side at the game's camera: say which is which. If you can, find the cue that gives it away.
- [ ] Then close up: thinning is allowed to show there, a sticker or a floating piece is not.
- [ ] Every clip on the light model: `lp check --stage motion`, `lp anchors`. Fewer rings bend differently.
- [ ] Triangles **and corners**. A corner is stored for every frame when movement is baked, so a model with few triangles and many cuts is not light.
- [ ] Built again after any change to the full one, in one fixed order: body, head, weapon, light version, clothes and armour, clips last. **[ours]**

# Scenery by kind

Measured over whole categories of two shipped RPGs. `rich` is the later look and the default, `classic` the older. Aim inside a range; never at one object. The same
numbers are in `lib/lowpoly/profiles/scn/` (`kind-*`, `style-*`, `biome-*`), where `lp scn check` reads them.

| Kind | Triangles classic: typical (range) | Triangles rich: typical (range) | Pixels a metre, classic / rich | Height, metres |
|---|---|---|---|---|
| tree | 45 (30-120) | 160 (40-270) | 64 / 149 | 4 to 12, giants 34 |
| bush | 21 (9-60) | 30 (16-120) | 64 / 121 | 0.6 to 3 |
| grass, plant | 48 (4-150) | 120 (18-260) | 116 / 114 | 0.1 to 1.6, reeds 3 |
| mushroom | 64 (2-100) | 40 (29-76; a group to 200) | 127 / 126 | 0.2 to 1 |
| rock | 42 (20-190) | 56 (35-160) | 106 / 232 | 0.2 to 1.7, a cliff piece to 4 |
| crystal | 67 (24-114) | 20 (16-60; a cluster to 114) | 53 / 113 | 1.5 to 4 / 0.2 to 0.8 |
| log, stump | 68 (43-170) | 130 (37-580) | 89 / 93 | 0.5 to 1.9 |
| building | 40-1500* | 40-1500* | 40 and up* | 1 to 16 |
| prop | 64 (18-340) | 60 (20-280) | 115 / 152 | as made |

\* Working judgement, not measured: `lowpoly-scene` §4 has the building rules.

**Every kind.** One texture (32 to 256 px a side; 128 classic, 256 rich). Foliage atlases are 30 to 85% clear, 6 to 16% half-clear (0.40 at most), the clear texels
holding the leaf tone. Bark: contrast 0.33 to 0.65, grain 0.07 to 0.17, a hue that drifts 4 to 28 degrees; stone: 0.35 to 0.42 with cracks that run one way. Saturation 0.14 / 0.30 / 0.49 and value 0.27 / 0.38 / 0.58 (low, middle, high); hues 30 to 120, most between 40 and 90. Placed with any
yaw, a lean of 1 to 4 degrees on about one in ten, and a wider scale than one expects: conifers 0.5 to 1.3, mushrooms 0.5 to 2, rocks 0.4 to 2.2, the rest 0.8 to 1.2.

## The jobs

**Leaves true to shape and size, on every seed** (`scn.leaf_stretch` under 1.4, `scn.leaf_size` under 2.2). A card is as wide for its length as its region is in pixels: a leaf squeezed on
the card looks wrong however well it is drawn, and if it then looks too fat, draw it finer. Size draws stay near 0.85 to 1.15, for parts and for the whole plant, because a scaled card scales its
leaves. Where a plant needs small cards (a conifer's top), give them a part with a smaller region of its own, chosen by height with the pool's `t`. A full-grown tree's leaves are about as big as the
young one's: a smaller `leaf` and more `leaves` in its picture, not the same picture enlarged.

**Tree.** A trunk that tapers and is not straight; a foot that meets the ground (flare or roots); limbs or none; a mass at the top that hides where the trunk ends;
masses under it that differ in size and tilt, with gaps. Classic: 4 to 12 fans of 3 to 8 triangles, 1 to 4 m in radius. Rich: 15 to 65 cards of 0.5 to 3 m folded on
the diagonal (`fold` `kite`, `fold_deg` 20 to 38: each half's slope, so the crease opens about twice that; 10 to 20 looks bare from the side), 14 to 45 degrees from level (`flat` 0.5 to 0.9), 0.1 to 0.6 m apart.
Outline from the side: 0.36 to 0.8 of its hull (`rich`), 0.45 to 0.55 for a tree in full leaf; less only for a palm (`open`) or a dead tree.
- *Conifer:* closed tiers, six or more, shrinking upward; boughs 23 to 39 degrees under level near the ground, flatter at the top; infill between tiers; near-black green; about 8 m. A taller one gets longer boughs, not more of them.
- *Broadleaf:* two to four limbs or more, as parts, each ending in leaves; layers of sprays that overlap from above, some sky between; the trunk visible for a third of the height, limbs only in glimpses.
- *Palm:* one point that fronds of several ages leave, the old ones hanging, a trunk that leans or curves.
- *Dead:* no leaves, so more limb, forks of uneven size, a broken end; twig cards at the tips.

**Bush.** Two to three times as wide as tall. Classic 3 to 13 cards, rich 12 to 25, at least 60% nearly flat (seen from above), a few tilted to break the edge, the lowest near the ground; arching stems
with the wood showing between the sprays, the outline at most 0.7 of its hull in the upper half. Low cards on a `ring`, more along the stems, one on each tip.

**Grass, plants.** Blades or cards leaving one foot, leaning outward, uneven lengths, bases under the ground. A meadow is 3 or 4 species of different height and colour, not one: a short green carpet (0.3 m), knee-high straw with seed heads (0.6 to 0.8 m), waist-high plumes (1.3 m) in clumps by the wood edge, a dark sedge by the water (`blades`, `seedgrass`). Turn each card freely (`roll_deg` -80 to 80), or a scatter stands in rings round a bare middle; from above also lay 2 or 3 low `tussock` fans under the blades, darker than them, or bare ground or stars show. About 40 to 60 triangles a square metre, dense where it grows and open on paths.
**Water plants.** Cattails: stiff `reeds` cards with brown heads over bent leaves, in the shallows, their foot 10 cm under. Lilies: `lily_pad` fans (7 sides, rim 3 to 4 degrees down) of uneven size, turned freely, 6 to 9 in a drift, with 1 or 2 `lily` blossoms (two nested cups, 24 and 52 degrees); the species' zero is the water, so place it 1 to 3 cm over the sheet. Ferns: 5 to 9 fronds folded along the rib. Herbs: a stem with
leaves in the plant's own order. Flowers: single blossoms (`flowers` with `blooms` 1, `bloom` 0.4) on stems of uneven height over a mat of leaves. `detail_min` 0.1 to 0.9, typically 0.4 for grass.

**Mushroom.** Stem and cap from one topology reshaped by age: young closed and tall, old flat and tilted. 0.2 to 0.8 m as placed. In clumps, a big one with small ones. The rim is torn and never level
(`wave` 0.12 to 0.22, `ragged` 0.07 to 0.1). Brackets grow level from wood.

**Rock.** One lump with a few big flat faces and a few small ones, an open base sunk 5 to 15 cm. Outline at least half its hull. The colour is the ground's. A group: one lead, one about two thirds of it, rubble under a third,
from a pool on `points`. Moss as a `patch` on the upward faces of some seeds, a tuft of grass where stone meets ground.

**Crystal.** A leader and leaning followers from one foot, hard faces, an off-centre point. The only saturated scenery.

**Log, stump.** Nearly closed and opaque; the end (sawn rings, splinters, a hollow: `cap` `flat`, `broken`, `hollow`) is the detail; it lies in the ground, not on it, sagging a little. Stubs of limbs, moss along the back.
On a lying tube a `spiral` with `angle_deg` 90 points up at one azimuth: try 90 first, and look.

**Prop.** Boxes and turned forms with a small warp; repeated pieces inside one mesh. Timber 8 cm and thicker, or it vanishes at game distance; one thing broken or askew.
There is no pose that makes a piece lie or tumble: a fallen part is laid by its own `points`, or by `pitch_deg` near 80.

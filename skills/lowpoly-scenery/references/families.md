# Scenery by kind

Measured over whole categories of two shipped RPGs. `classic` is the older look, `rich` the later. Aim inside a range; never at one object. The same
numbers are in `lib/lowpoly/profiles/scn/` (`kind-*`, `style-*`, `biome-*`), where `lp scn check` reads them.

| Kind | Triangles classic: typical (range) | Triangles rich: typical (range) | Pixels a metre, classic / rich | Height, metres |
|---|---|---|---|---|
| tree | 45 (30-120; a landmark to 420) | 100 (40-270; to 500) | 64 / 149 | 4 to 12, giants 34 |
| bush | 21 (9-60) | 30 (16-120) | 64 / 121 | 0.6 to 3 |
| grass, plant | 48 (4-150) | 120 (18-260) | 116 / 114 | 0.1 to 1.6, reeds 3 |
| mushroom | 64 (2-100) | 40 (29-76) | 127 / 126 | 0.2 to 1 |
| rock | 42 (20-190) | 56 (35-160) | 106 / 232 | 0.2 to 1.7 |
| crystal | 67 (24-114) | 20 (16-60) | 53 / 113 | 1.5 to 4 / 0.2 to 0.8 |
| log, stump | 68 (43-170) | 130 (37-580) | 89 / 93 | 0.5 to 1.9 |
| prop | 64 (18-340) | 60 (20-280) | 115 / 152 | as made |

**Every kind.** One texture (32 to 256 px a side; 128 classic, 256 rich). Foliage atlases are 30 to 85% clear, 6 to 16% half-clear (0.40 at most), the clear texels
holding the leaf tone. Saturation 0.14 / 0.30 / 0.49 and value 0.27 / 0.38 / 0.58 (low, middle, high); hues 30 to 120, most between 40 and 90. Placed with any
yaw, scale 0.8 to 1.2, a lean of 1 to 4 degrees on about one in ten.

## The jobs

**Tree.** A trunk that tapers and is not straight; a foot that meets the ground (flare or roots); limbs or none; a mass at the top that hides where the trunk ends;
masses under it that differ in size and tilt, with gaps. Classic: 4 to 12 fans of 3 to 8 triangles, 1 to 4 m in radius. Rich: 15 to 65 quads of 0.5 to 3 m folded on
the diagonal. A conifer's masses shrink and steepen upward; a broadleaf's sit at limb ends; a palm's leave one point; a dead tree has none and needs more limb.
Outline from the side: 0.22 to 0.8 of its hull.

**Bush.** 3 to 13 cards, at least 60% nearly flat (seen from above), a few tilted to break the edge, the lowest near the ground so no legs show.

**Grass, plants.** Blades or cards leaving one foot, leaning outward, uneven lengths, bases under the ground. Ferns: 5 to 9 fronds folded along the rib. Herbs: a stem with
leaves in the plant's own order. `detail_min` 0.1 to 0.9, typically 0.4 for grass.

**Mushroom.** Stem and cap from one topology reshaped by age: young closed and tall, old flat and tilted. In clumps, a big one with small ones. Brackets grow level from wood.

**Rock.** One lump with a few big flat faces and a few small ones, an open base sunk 5 to 15 cm. Outline at least half its hull. The colour is the ground's.

**Crystal.** A leader and leaning followers from one foot, hard faces, an off-centre point. The only saturated scenery.

**Log, stump.** Nearly closed and opaque; the end (sawn rings, splinters, a hollow) is the detail; it lies in the ground, not on it.

**Prop.** Boxes and turned forms with a small warp; repeated pieces inside one mesh.

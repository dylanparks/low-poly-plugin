# How a building is put together

Metres. Measured values come from two shipped RPGs of the era; "ours" is what the generator makes for an ordinary timber or stone house. A style's own numbers:
`lib/lowpoly/profiles/arch/recipes.json`; the limits people argue about: `lib/lowpoly/profiles/structure/`.

## Sizes

| Part | Measured | Ours |
|---|---|---|
| ground storey, floor to wall top | 3.0 to 4.0 | 2.7 and more; 4 for stone towns |
| doorway | 1.2 to 1.5 x 2.1 to 2.5 | 1.4 wide |
| window, glass; sill | 0.85 to 1.0 x 1.2 to 1.3; 0.8 to 1.1 | about 0.95 x 1.1; 0.85 |
| eave past the wall | 0.3 to 0.7 | by style, 0.3 to 0.5 for a pitched roof |
| foundation | 0.3 to 1.0 high, flared 10 to 34 degrees | 0.25 to 0.7 |
| chimney | 1.2 to 1.9 square, 1 m and more over the roof's foot | 1.1 square |
| step, rise x run | 0.20 to 0.27 x 0.30 to 0.50 | up to 0.30 rise; the limit is in `human.json` |
| one-room cottage | 9 to 15 x 9 to 13 over all, 6 to 13 high | 5 to 8 m sides |

Doors and storeys are larger than life by default, for a camera above, where a true door is a slot. For another view say so once: `lp --settings <file>` with `{"view": "first"}` (true doors 0.92 x 2.07 m, rooms closed
overhead); keys at the head of `lib/lowpoly/settings.py`. **Scale never varies within a game, shape does**: one door size and one storey for a whole town.

## Real wall widths

| Wall | Width |
|---|---|
| board or half-timber | 0.2 to 0.25 |
| logs | 0.4 to 0.5 |
| stucco or stone cottage | 0.3 to 0.5 |
| desert town, earth or block | 1.0 |
| tower house | 0.6 to 1.1 |
| castle: parapet; inner wall; outer wall with its walk | 0.5 to 0.75; 1.0; 4 to 5 at the middle, up to 7 |

A wall with a walk is parapet, 1.2 m or more of walk, parapet: never under 2 m. `lp build` takes `"thick_m"` for a site's outer walls (1.8 to 6.5; without it 2.6, which is light for a great castle).

## From the ground up

1. **Foot**: a strip of rougher stone outside the wall, flaring into the ground, its lower edge uneven. Earth and timber never touch wet ground.
2. **Wall**: one solid with an outer and an inner face, a closed top, and true holes with reveals. The top is seen as soon as the roof hides, so it has a material of its own. The next storey stands on it and is
   never thicker.
3. **Floor**: a slab inside the wall, a little over the ground; upper floors sit on `upper`, `storey_2` ...; every one has a way up, listed in the species under `stairs`. A ladder or a steep
   stair (`climbable: false`) is there where a stair would eat the room. Halls open to the roof (`open`) have galleries instead of a floor.
4. **Openings**: a frame that stands proud, the pane or leaf set back, dark behind it.
5. **Trim**: posts, plates, braces and sills are loose bars pushed into the shell, never cut into it. That is where the triangles go: measured, trim has 38 % of them and the roof 6 %, while the
   roof fills half the picture and more.
6. **Roof**, gables included, on node `roof`, so that all walls end at one level when it hides. Thatch and tile show a thick edge; the ridge sags about 1/60 of its length on an old village house, nothing on a new or formal one.
7. **Chimney** last, from the ground through the wall, on one end: it is the asymmetry that makes a plain house a particular one.

What a roof covering asks for in pitch and edge thickness: "roof_pitch" in `lib/lowpoly/profiles/structure/rules.json`. The covering sets the pitch: thatch at 12 degrees is reported at once.

## What must read from above

An eave hides more than it covers: `eave x (tan(pitch) + tan(40))` metres from the wall's top down. 0.5 m at 48 degrees hides 1.07 m, the upper half of a door. `scn.front_seen` measures the share of each door and
window in sight; three quarters of a door is asked. In order of cost:

1. a smaller eave: `"set": {"roof": {"eave": 0.3}}`;
2. the gable to the front, where there is only a verge: `"set": {"roof": {"face": "gable"}}`. It costs nothing, where the form has one ridge;
3. a higher wall: `"set": {"structure": {"storey": 3.0}}`;
4. a porch across the eave: `"set": {"small": {"porch": true}}` where the form has one; by hand the shape `porch`, less than 0.9 m deep;
5. by hand: the roof's `"clear": ["door", "win"]` draws the eave back over those openings.

A carport or deep veranda hides what is behind it as long as the roof is on; some modern and tiered styles therefore always warn. Then the *way in* must read by something else: a path, steps, a lantern, a break in the roof.

## Glass and dark insides

- Every opening darkens inward, and an empty one gets a dark face behind it that hides with the roof (`"after": {"gloom": {}}`). For an open pavilion or a sunlit ruin: `"set": {"openings": {"gloom": false}}`.
- Glass kinds go in `looks` as `"pane": "leaded:glass_dull"` (old, small panes), `"sash:glass_dull"` (18th and 19th century), `"clear:glass_dull"` (modern, see-through). An ordinary house before about 1500 has shutters, no glass.
- A lit window is `glow_window`, for a night scene only, and not on every window.

## Pictures

- **One scale: 64 pixels a metre**, a 256 px picture covers 4 m. Hold it on walls, roofs, floors and trim alike; up to twice as fine on parts under a metre.
- Painted detail is oversized: stones 0.25 to 1 m, boards 0.35 to 0.5, shingle rows 0.4. Nothing thinner than a pixel or two.
- Each stone has its bright edge and dark joint, but the picture has **no light direction and no gradient**: it repeats and may be mirrored.
- Dull, warm grey-browns, saturation about 0.12 to 0.28 for stone, plaster and wood. Colour belongs to doors, cloth, glass and banners. Foot, wall and roof differ in value or hue.
- Timbers take a long strip of one trim picture, grain along the bar.
- Fresh or worn is the material's work (`age`, and `lp ruin` for more), not a new picture.

**Model** what changes the outline or stands 3 cm proud and throws a shadow: roof edge, ridge, eave brackets every 1.5 to 2.5 m, plinth, buttress, corner posts, door depth, chimney. **Paint** the rest:
joints, small braces high up, pegs, carving, repeated ornament. The one part a style is known for may be a fifth too large.

## Budget and the far level

- By ground covered, inside included: 1,200 triangles under 40 m2, 3,000 under 90, 3,500 under 160, 5,000 under 300, else 5,500 (`BUDGET` in `lib/lowpoly/str_build.py`), plus 600 for each upper storey. `scn.budget`
  judges by the same table. A castle site is about 18,000 to 20,000, one with courtyard houses more.
- Too many: fewer windows (`"fill"` under openings: 0.2 saved a fifth on a timbered house, but does nothing in styles with a fixed set of windows), no jetty on all sides, one ridge instead of three. Not thinner walls.
- `"detail": "far"` in the same request makes the same building with about half the triangles: same outline, no inside. Build it into a second folder and swap by distance; 45 m is a judgement from
  pictures, not tried in an engine. It is only looked at: no way in, no support verdict, and `lp ruin` refuses it.

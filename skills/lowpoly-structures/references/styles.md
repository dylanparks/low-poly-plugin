# From words to a style

`lp build --styles` lists them by family with a grade and what each lacks; `lp build --styles castle` searches names, places and by-names. The facts of a style (one line each, real scale) are in
`lib/lowpoly/profiles/arch/`. This page helps to choose; it does not repeat them.

## Listening

Five things: **place, date, mood, use, state**. Place and date beat a mood word. "An old snowy tavern" gives use, state and climate; place and date are missing, so say which you took.

| Words | Popular picture | History | Take |
|---|---|---|---|
| medieval village | black and white timber, chimneys | bare or limewashed frame, no chimney | `fantasy_village`; dated: `wattle_cottage`, `box_frame_hall` |
| old inn, tavern | a timbered house with a sign | a hall range along a road | `fantasy_village`; dated: `inn_1300` |
| viking | a stave church as a house | a long low hall, no windows, smoke hole | `viking_hall` |
| barbarian | bone huts | thatched round houses | `roundhouse`; monsters: `orc_goblin` |
| castle | walls half a metre thick | metres thick with a walk | `stone_castle` as a site |
| Arabian city | Morocco to India in one street | several regions | `courtyard_medina`, one landmark of another |
| African village | one mud hut for a continent | dozens of ways to build | ask the region: `sahelian`, `african_round_house`, `swahili` |
| Asian temple | one curled roof for all | each country has its own curve, colour, base | ask the country |
| Moroccan palace, riad | a sand-coloured fort | a blind wall round a tiled court | `courtyard_medina`; a desert fort: `amazigh_ksar` |
| jungle pyramid | grey, green | plastered and painted | `maya`; grey and green is a ruin |
| 1950s, retro house | glass box | low roof, wood, one stone chimney | `mid_century` |

Popular words get the popular version; a date or "accurate" gets the historical one. Say the difference in one line.

**A second word changes one layer.** Snowy: roof, eaves, plinth. Rich: size, ornament, materials. Ruined: `lp ruin`. "Dwarven and steam": a mix. `set.roof.type` takes only what `lp build --styles <id>` lists for that shape.

## What makes a style, in the order the eye takes it

1. **Roof**: shape, pitch, covering, how far it reaches.
2. **Mass**: long and low, a cluster of towers, rooms round a court, steps.
3. **What holds it up**: timber frame, stacked logs, thick earth, stone and arch, columns and beams, steel.
4. **Openness**: blind with a court inside, few and small, regular, open on posts, glass.
5. **Material and colour**: two and an accent, about 60 / 30 / 10.
6. **Line**: straight, curved, stepped, pointed, leaning. **Ornament** last.

Two styles that differ in three or more of these are never confused from above. If a faction must stand out, change three, not one.

## Climate and what is at hand

| Weather | Roof | Eave | Wall, openings | Foot |
|---|---|---|---|---|
| heavy snow | 45 to 60 to shed it, or low and very strong | 0.6 to 2 | compact, small | 0.5 to 1 |
| mild, wet | 40 to 55 | 0.3 to 0.6 | medium | 0.3 to 0.6 |
| hot, wet | 30 to 50 | 0.8 to 2 | light, screens | on posts |
| hot, dry | flat with a parapet | none | thick, tiny outside, a court | on the ground |
| windy coast | low, hipped, weighted | under 0.3 | low, heavy | on rock |
| cold, no trees | round, turf | none | dug in | sunk |

Big trees give rooms of 5 to 7 m; poles only 3 to 5; stone without wood 3 to 4, or vaults; earth 3 to 4 on poles.

Wide eaves cost the view of the door (`references/construction.md`), so a snow or monsoon style needs its door in the gable or a clear sign of the way in.

## A style for an invented people

Climate gives the roof, material the span, tools the surface (none: lashed; axe: logs; saw: planks; quarry: arches; furnace: tile, glass, iron). Body height H gives the door at 1.15 to 1.2 H, the storey at 1.4 to 1.6 H.
Then: one support that returns on hut, hall and gate; one opening shape; one motif in one place; at most one broken law, with its excuse in sight. In practice: take the nearest built style, change `looks` and `set`, or mix two and `--save` it,
and use that file for the whole people. Test: the black outline from above beside the other factions.

## Too early for its date

Only when a date was given, and as a note, not a refusal. Window glass in ordinary houses: after 1500. Wall chimney there: 16th century; before, an open hearth. Jetty: 13th century. Pointed vault: 12th.
Stone arch over a wide gate: Rome. Sash window: 1670s. Corrugated iron: 1840s. Light stud wall: 1830s. Steel and concrete frames: about 1900. Black paint on timber: mostly 19th century.

## Living cultures, faiths, real buildings

- **No one of these cultures has reviewed the styles.** Most of the lists for Asia, Africa, the Middle East, the Americas and the Pacific, and every temple, chapel and mosque-like form, belong to people alive today. Use the exact name,
  keep ornament plain, and write in the hand-over: "needs a look by someone who knows it before it ships".
- What is `none` for this reason (a carved meeting house, say) stays so. Do not invent the carving, and do not build it from another style.
- No script, invented or real, no emblem, grave mark or image of a god as filler. A great dome with slim towers reads as a mosque: for a palace take corner kiosks and plain finials.
- A real people's house or dress is not a monster's. For those there are `orc_goblin`, `necropolis` and your own mixes.
- A family of buildings, not one building: no famous plan or outline, above all none by a living or recent architect.

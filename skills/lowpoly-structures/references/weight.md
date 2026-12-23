# What holds it up

For the **look** only: limits a viewer would not believe to be passed. It is not engineering and must never be used for a real building.

The support check runs in `lp build` and in `lp scn check` (`scn.support`). Everything it knows is in `lib/lowpoly/profiles/structure/rules.json`: each limit as p (plausible to here), s (strained), x (impossible beyond).
Look a number up there; the ones below are the few to have in your head.

## Twelve sentences

1. The covering sets the pitch, the pitch sets the ridge's height.
2. Every part passes its weight down to something that may carry it. Name the path: covering, rafters, plate, wall, foot. `lp build --styles <id>` prints it as "load".
3. Stone likes to be squashed, timber can bend, iron can pull.
4. A flat stone spans 1 to 3 m, a temple's 4 to 6. Wider is an arch.
5. Timber spans 3 to 6 m, 9 with a huge beam; beyond that a truss.
6. A timber beam is a twentieth of its span deep, a loaded stone one a fifth or more.
7. A wall is an eighth of its storey thick in rubble, a sixth in earth, a twelfth to sixteenth in brick.
8. Arches, vaults and domes push outward. Show what stops them: a neighbour, thick wall, buttress, tie.
9. Rafters push outward too, unless a tie beam holds them.
10. A frame of posts folds unless braced both ways: a diagonal, a solid panel, a stiff corner.
11. Openings keep off the corners and stand above one another. In rubble and earth they take about a third of a wall, in brick half.
12. Timber sags in curves; masonry cracks, steps and tilts.

## Systems

| Built of | Holds by | Looks right with | Never |
|---|---|---|---|
| timber frame | posts, beams, braces; the panels only fill | posts every 2 to 3 m, dark lines, jetty of 0.4 | an opening through a post; a stone storey on top |
| logs | logs crossed at the corners | one log between cross walls, 6 m; low, small openings | tall and thin; wide glass |
| earth | its own mass | 0.4 to 1 m, rooms 3 to 4 m deep, soft edges, a plinth | wide windows, wet ground, a steep heavy roof |
| rubble, brick | mass and cross walls | openings with a lintel or arch, stacked; thinner upward | a long high wall without a return |
| castle wall | two faces, rubble between | 3 m and more, a batter at the foot | half a metre |
| column and beam in stone | short beams on fat columns | gaps of 2 to 3 column widths | arches in it; slim, far-spaced columns |
| arch, vault, dome | push against mass | thick piers, buttress at each bay, drum and corner pieces under a dome | a dome on timber or a thin wall |
| bracketed timber (East Asia) | heavy roof on posts and rails | deep eaves on brackets, level rails | diagonal braces in sight |
| steel, concrete frame | slim posts, slabs | wide glass, thin flat roofs, one solid core | massive walls that carry nothing |
| cloth, hide on poles | tension, a ring or a mast | ropes, pegs, 4 to 8 m | anything standing on it |

## Reading a finding

`span:storey: storey (pine ...): it spans 5.66 m; plausible to 4.5 m, impossible over 7 m. Add a post or a wall under it ...`: the test, the piece, the measure, the limits, one repair.

| Test | In a request |
|---|---|
| `span`, `depth`, `bending` | smaller `size`; another seed; a style with inner posts, or a vault |
| `openings` | another seed; fewer (`"set": {"openings": {"fill": 0.4}}`) where the style heeds it |
| `overhang` | a smaller eave |
| `pitch` | the pitch the covering wants, or another covering in `looks` |
| `balance`, `lean`, `wall`, `tower` | thicker (`"set": {"structure": {"thick": 0.6}}`), lower |
| `thrust`, `heavy_on_light` | in a mix, give "structure" to the style that can carry it; else masonry under masonry, a buttress |
| `bracing` | a style with braces or solid panels |

**Impossible** is refused. **Strained** is at the edge of what real buildings do: right for the one thing a building is known for, wrong for every house in a street. Great halls and domed buildings are nearly always strained
somewhere; read the lines once, look at the place, and go on when you would believe it.

## Breaking a law on purpose

One law per building, and the excuse in sight; everything else still obeys. In the species file: `"support": {"because": {"span:lintel": {"reason": "dwarven_iron", "why": "straps under it"}}}`. The reasons
(`dwarven_iron living_wood giant_bone magic_float magic_bind ice_magic carved_rock crystal giants`), what each allows and what it must *show* are under "reasons" in `rules.json`. A floating tower's doors still have lintels. With no reason
that a player could see, change the building.

What a skin hides can be said as well: `"support": {"materials": {"limewash": "cob"}}`. The field's keys: `lib/lowpoly/support_fields.py`.

What it does not know: wind, hidden trusses (believed), joints (good when drawn touching), a wall that bends only near its top.

# Reading the report, and common mistakes

`lp compose check <layout>` prints three things. They are never added up: a total would let a fine carpet pay for a blocked door.

## Hard faults: each one refuses the layout

| Rule | What is wrong | To mend |
|---|---|---|
| `format` | the file breaks its own format: a key, an id, a role or a number | see profiles/places/FORMAT.md |
| `overlap` | two solid things in one place, over 0.012 m2 | move or drop one of them |
| `outside` | outside the place or inside a wall: over 2% of a solid thing, 3% of a flat or soft one | move it in, or take the smaller size |
| `support` | floats, sinks, or stands on nothing | at[1] = host at[1] + its surface or height; on the floor: the ground there |
| `rim` | hangs over the edge of what carries it | move it in, or put fewer things there |
| `headroom` | taller than the room under the next board | a lower thing, or the top board |
| `hung` | a hung thing with no wall behind it, not at the ceiling, before a door or window, or low enough to hit a head | hang it on a free piece of wall; a lamp over a table |
| `landing` | something stands on the floor before a door, over 0.02 m2 | keep the landing empty |
| `swing` | the door cannot open: something stands in the way of its leaf | move it, hang the door the other way or let it open outwards |
| `keep_clear` | something solid on floor that must stay clear, or on a way | move it off |
| `door` | the main door is blocked: nobody gets in | clear the way in |
| `cut_off` | over 3% of the floor cannot be reached from the main door | open the gap or close the pocket with one larger piece. A pocket that the building's own walls, stairs or heaps shut off before anything stood there is only told (`shut_off_before_m2`) |
| `lane` | no way of the asked width to a door or a thing | take something away; never narrow the lane |
| `use` | nobody can stand where the thing is used | turn it, or clear the side named |
| `sit` | nobody can get to the seat, or it faces a wall at knee distance | turn it, move it, or take it away |
| `seat_faces` | a seat turned away from its table | turn it to the table |
| `forbidden` | a role the request or the place rules out | leave it out, or ask for it by name in the request |
| `must` | something the place is wrong without is missing | make room: small things and "like" pieces go first |
| `left_out` | asked for, not there, and gave_up does not say so | name it in gave_up, with the reason |
| `budget` | more things than limits.pieces | drop what has the weakest reason |
| `why` | a piece without a reason | no reason, no piece |
| `period` | did not exist in the year of the place | another role that does the job (may_stand_in) |
| `fire` | open flame too near to what burns: 1.0 m, a candle or wall light 0.3 m | move the straw, cloth or books |
| `window` | something over 1.2 m, or a fire, stands before the glass | a wall without glass; only what is lower than the sill goes under it |
| `flue` | the hearth is not at the chimney the building has | take the space from the building (`space.from`), and leave the hearth without a place of its own |
| `scale` | furniture is never scaled; plants and rocks 0.8 to 1.25 | another size of the model |
| `loop` | no way round an island of the asked size on ground of the asked width | clear the ring first, then fit the rest round it |
| `lock` | a locked or fixed thing has moved | start from its place |

Mend the *request*, in this order: take something away, another wall or home, a smaller size, a looser relation. Never the limit, and never a position by hand.

The judge walks a grid, so a lane up to 7 cm too narrow may pass indoors, 13 cm in a large yard. It sees boxes: a table's legs, an open shelf's back and what a model really looks like are for your eyes.

## Measures: advice with a limit

Mend each one over its limit, or say why it stays. Some are often right to stay: a shop is dense, a ruin has many equal blocks, houses you were given hide ground.

| Measure | Meaning |
|---|---|
| `free_floor` | share of the floor with nothing standing on it (the card names the least) |
| `entry` | free floor straight ahead of the main door, m: one should not walk in onto the end of a table |
| `density` | things per 10 m2, small ones included (the card's own number for a dense place of that size) |
| `use_crowded` | use sides more than a fifth taken by other things or walls |
| `hidden_ground` | walkable floor where a person is wholly hidden from the game camera |
| `tall_near` | things over 1.2 m in the third nearest the camera, away from side walls |
| `window_covered` | windows with something standing before the glass |
| `backs_to_camera` | share of pieces with a front whose front the camera never sees |
| `focus` | how much the strongest piece outweighs the next of another kind, seen from the main door |
| `calm` | things in the quietest quarter against the average quarter (no limit where the order is an axis, rows or a grid) |
| `repetition` | equal loose pieces: same role, model, variant, size and state |
| `pattern` | share of things out of the grid, row, pair or heading that was asked for |
| `even_plants` | share of wild plants that share one heading |
| `askew` | large pieces that stand neither along nor across the walls, for no reason |
| `off_wall` | wall pieces standing 0.06 to 0.8 m off the wall: looks like a mistake |
| `narrow_gaps` | gaps of 0.12 to 0.5 m between groups, a trap for a walking figure, per 10 pieces |
| `ownerless` | one or two small floor things over 0.6 m from any wall or larger thing: litter |
| `seat_view` | seats that look at nothing: no table, fire, seat, opening or thing within 5 m |
| `seat_gap` | seats more than 0.45 m from their own table |
| `seat_room` | chairs and stools with less than 0.3 m behind them, so nobody can pull them out |
| `lamp_place` | standing lamps in the middle of the floor: a corner, or beside or behind a seat |
| `seat_group` | sofa and armchairs that make no group: one rug, within 2.6 m, turned to each other, with a fire, cabinet, seat or window to look at. Armchairs as `with` of the sofa, relation `flank` |
| `seats` | places to sit against the number of people |
| `dressed` | share of the tables that carry something (a place in use: half to two thirds) |
| `wishes` | relations of the request that do not hold |
| `companions` | things that belong to a piece by request and are missing |
| `apart` | things better kept apart: dung and well 8 m, tent and camp fire 4.6, tree and camp fire 3 |
| `soft_in_door` | soft or flat things lying in a doorway, m2 |
| `slope` | pieces on ground that falls more than 0.15 m under them |
| `odd_size` | pieces 1.6 times larger or smaller than their role is thought of |
| `weak_reason` | reasons that say nothing |
| `balance` | weight centre off the middle, share of half the size |
| `detour` | longest way from the main door to another, against the straight line |

## Mistakes, and what is better

| Mistake | Better |
|---|---|
| Listing nice objects, then finding room | list activities, then what each cannot do without |
| Writing coordinates | relations; the solver places |
| Every table laid, every wall filled | two thirds dressed, one quiet side |
| All furniture along the walls of a large room | a group on the floor with a lane round it |
| Random scatter for graves, beds, tents, orchards | rows, bays, grids: the pattern relations |
| Rows for wild plants | clumps, gaps, clearings |
| Barrels and crates as filler | each belongs to a cask rack, a door, a cart, a trade |
| Hearth and bar on one wall | two walls: two pulls, and the whole room lives |
| Rug centred on the sofa | centred on the table, front legs of the seats on it |
| Two tables 0.2 to 0.3 apart | join them on purpose, or leave a way of 0.9 |
| "It passed, so it is good" | checks find faults; only looking finds dullness |
| Tilting things to look lively | tidy first, then a cause |
| A tall shelf on the camera side | low pieces there; tall ones at the far and side walls |
| Styles in equal parts | one leads |
| Loot, skulls, blood as decoration | ask, or leave out; never in a living faith's room |
| A plan from real sizes, filled with widened models | measure the model, then plan |
| Narrowing the lane to save a chair | drop the chair |

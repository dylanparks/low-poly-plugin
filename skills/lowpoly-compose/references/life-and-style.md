# Life, style, and what to make

## Add, reuse, make or leave out

For each role, in this order:

1. **Does the place work without it?** Then it is a `like`: leave it out until the end.
2. **Is there a model with the role, the style, and a size within 15%?** Use it.
3. **One that differs only in colour, wear or what lies on it?** Adapt it.
4. **May another role do the job?** `may_stand_in` in the classes: a chest as a table, a trestle for a counter. Mind the period.
5. **Make it** if it is a `must`, the focus, or used in three places or more: a shopping line.
6. **Otherwise leave it out,** and say so.

A shopping line can be built without another question: *small table, 0.45 to 0.60 wide, 0.50 to 0.55 high, larkwood, stands at a sofa arm, carries a lamp of 0.14 base, one, a cup needs a place.*

## What goes with what

- **Together:** cook and eat; forge, anvil and water; read and light; sleep and clothes; sell and stock; well and trough; wood and chopping block; gate and notice.
- **Apart:** straw and fire; books and water; sleep and noise; dung and well; clean work and dust.
- **Seats** face a table, a fire, a person or a view. **Beds** have the head at a solid wall, see the door, and one side free (a double: two).
- **Wall pieces** touch the wall. **Small things** have an owner: a table, a wall, a stack, a door. In the middle of nothing they are litter.
- **On tops** lies what one activity needs, as a set. Dress half to two thirds of the tables in a used place.
- Threes and fives look casual, pairs look formal [taste].

## Period, wealth, mixing

- The style file says which pieces **exist** and what they are made of, the card which **jobs** need one. Both must agree. Set `limits.year` and the judge catches the usual slips: coffee tables (1875), floor lamps (about 1850),
  bar counters (about 1650), walls of books (about 1590), wardrobes (about 1650). Rounded; regions differ. A fantasy tavern may have a bar and a chandelier: leave the year out, and don't call it historical.
- **Poor** is few pieces with two jobs, not dirt. **Rich** is few kinds, repeated, with much free floor. Clutter is not wealth.
- **Mixing styles:** one leads with at least half of the pieces, one supports, a third only accents. The guest gives colour, cloth, a motif or one piece. Rooms where one sits on the floor and rooms with chairs do not mix in one zone.
- **Living cultures:** cards with `care` describe customs of people alive today. Offer them by name, never as decoration for another faith, and suggest a check by someone who knows them. Rules of compass and altar are belief: off unless asked. No emblem of a faith, no invented script.

General need: reach, passing width, light on the task, support, warmth, water, a way out. Custom: talking distance, seat height, where the guest sits, which way rows face, whether there are tables at all.

## Use, wear, neglect, event, ruin

Five values (0 to 1; neglect 0 to 4), applied to a **tidy** layout that has passed, in this order. Check and look again after them.

| Value | Changes | Where |
|---|---|---|
| use | cups, an open book, a third of the loose seats turned 5 to 25 degrees and pulled 0.05 to 0.30 | tops, seats |
| wear | the model's state, not its place: worn edges, faded cloth | seat fronts, steps, handles, the way from door to fire |
| neglect | 0 to 4: dust, then leaves, then damp and fallen cloth, then rot and plants | corners, under the leak, at openings |
| event | things gone, turned, broken (`lp compose disturb <layout> fled`; `feast`, `looted`, `fight`, `fire`, `siege`, `moved_out`, `night`) | along one line, with a cause |
| ruin | collapse, wear and growth, each its own; a yard reads it from its walls (`references/rooms-and-yards.md`) | below |

- **Test of an event:** can a player say what happened, from where to where? Three clear marks beat thirty random ones.
- **Fallen means fallen.** A tilted thing reads as an accident. A thing that can be broken must look different from one that is.
- Even after an event the way through stays: a fight does not brick up the door.
- **Ruin** belongs to structures and objects; you place its effects. Rubble lies under its own breach, most of it within the height of the wall, about as much as is missing. Growth comes where light, water and soil
  meet: joints and north sides first (0.2), low ivy and weeds on tops (0.4), shrubs on rubble (0.6), trees in roofless rooms (0.8), bumps under turf (1.0). Never an even coat. Timber goes first where people reach it.
- A ruin keeps its **plan**: rows of stumps, a threshold, a hearth. That makes it a ruined *something*. One later trace, a crate out of the wind, says somebody was here.

## Four places, in short

- **Tavern, 7 x 5.** Casks where they see the door, the board 0.85 before them, the hearth on *another* wall (sharing one kills the rest of the room), a long table with benches for most seats on least floor, a round one with three
  stools because the fourth closes the lane, a nook for two that stays bare. Left out: chandelier over the lane, stairs, notice board, bar stools.
- **Living room, 5 x 4.** A sofa of 1.85, not 2.2, for the lane; the low table at 0.43; the rug centred on the *table*; one armchair, for a second closes the way; low media unit opposite, not on the camera's wall. Left out: dining set, desk, second sofa.
- **Village yard, 20 x 20.** The well a little off the centre, so ways pass it; a great tree near it for those who wait; ways next, then trough, bench, notice at the gate; each trade has its things at its own wall. The middle stays open. Left out: fountain, statue, stalls.
- **Ruined court, 28 x 24, a ring to fight in.** Ring first, 3.2 wide; the broken statue with its own rubble as island; high walls only north and at the sides; three ways in; rubble fans at each breach. Left out: furniture, burning torches, ivy everywhere.

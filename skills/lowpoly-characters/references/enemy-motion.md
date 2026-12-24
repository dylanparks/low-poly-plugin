# Two-legged enemies: how they run, wait and die

Read it before writing a gait, an idle or a death for a humanoid enemy, alone or in a crowd. The rules every clip follows are in
`lowpoly-core/references/motion-principles.md`; a player character's idle, run and strikes are in `joints-and-motion.md`; spacing,
pace and variety per copy are in `lowpoly-core/references/crowds.md`. It comes from nine goblins (1.1 to 3.2 m) taken through four rounds of
gaits, two of idles and two of deaths.

**[decided]** the reviewer's own decision (who that is: SKILL.md, "The tags"). **[measured]** read off people or off the clips they approved.
**[ours]** a value that worked here. **[goblin]** that build's own: a start for a goblin; choose again for another creature, a decided one included.

## Personality first

**Each type has a run of its own, from its character.** **[decided]** Write one line for each type before any key: who it is, what it carries,
how it feels about getting there. The line picks posture, step and tempo. Personality comes from those three, **not from how far
things swing**: two types with the same looseness and different postures read apart, one type swung twice as far reads as a clown.

| Type | Line | Posture and step | Arms | Loose |
|---|---|---|---|---|
| Small fodder (Runt) | a frantic scurry | hunched, short quick steps | weapon half up, the free arm busy | loosest |
| Scout | a stalker | flat back, deep knees, narrow and soft | low and close | middle |
| Shield bearer (Grunt) | a drilled trot | upright, square, even | low, both held down by the gear | tightest |
| Brute (Berserker) | a bull | head down, trunk forward, wide and pounding | weapons low, swinging late | middle |
| Old caster (Shaman) | "older and wiser" | a stooped walk, flat short steps, never a run | the staff planted every other step | small |
| Boss (Warlord) | unhurried | a slow, heavy walk | the weapon carried low | small |

**[goblin]** The method carries over; the lines do not.

## How fast

- **An everyday enemy is clearly slower than the player.** A "normal pace", never closing in too quickly "unless there's some special event swarm".
  **[decided]** Give each speed as a share of the player's run, so it holds when the game changes the player's speed.
- Shares picked for the goblins: old caster 0.22, shield bearer 0.48, small fodder 0.55, brute 0.65, scout 0.78, small fodder in a swarm 0.95. **[decided, goblin]**
  Elites and the boss came out at 0.40 to 0.90. **[ours, goblin]**
- **A swarm's run is a clip of its own,** not the everyday one played faster: a longer flight, the foot down 20% of the cycle where the
  everyday run has 30%. **[ours]**
- Write the ground speed a clip is made for into its `extras.speed`, and measure it with `lp foot-slide`. Playback: `crowds.md`, section 2.

## Loose, but not a clown: the window

Three rounds were turned down before the fourth was picked. Too loose, everyone moved like a cartoon dog, heads bobbing and arms flailing;
the round after was "too stiff now", the elbows above all. What they asked for: "bodies and heads move subtly and fluidly". **[decided]** The numbers
behind each verdict: **[measured]**

| Over one stride, both rows together | Too loose | Too stiff | Picked | A man's own run |
|---|---|---|---|---|
| Head nod | 40-70 degrees | 1-3.4 | 1.5-4.6 | 4.2 |
| Elbow opens and closes by | free | 3-20 degrees | 36-41 light weapon or none; 22 an old walker's free arm; 14-18 heavy gear | 41 |
| Hands travel | 7-44 cm | 3-22 cm | not measured | |

- **No single number condemns a run.** The stiff round's heads were fine; with the elbows locked as well, nothing moved. Heavy gear may hold the elbows still, since the eye sees why.
- **The head stays small, the elbow works.** The two are set apart. Turning both down together gave the stiff round.
- `python lib/lowpoly/tools/motion_quality.py <model> <clip> --detail` prints each bone's range: read the neck, head and forearm against the table.
  `lp check` has no limit for either yet.

**What makes it fluid**
1. **The elbow is late and never still.** It closes just behind the forward swing and opens just behind the back swing, about 0.055 of the
   cycle after the upper arm (0.09 with heavy gear). The wrist comes last, about 0.2 later. **[ours]**
2. **The chest turns against the hips, a beat late** (0.03 of the cycle). **[ours]**
3. **Each landing travels up the body** as one smooth, damped pulse: trunk after 15 ms, chest and arms 35, head 60. **[ours]** Springs left to
   ring by themselves are what made the bobbing head.
4. **The face holds its aim.** Neck and head take out the trunk's pitch and turn, and keep a small late nod, turn and tilt.
5. **The swing foot is one smooth curve** that leaves and meets the ground at ground speed. A path made of pieces snaps the knee.
6. **Planted is planted:** toe drift at most 0.1 cm, no step at the loop. **[measured]**
7. **Hands clear the body by opening the shoulder** (up to 14 degrees), not by moving the hand. Weapons clear it by about 5 cm. **[ours]**

**Heavy gear is carried low.** **[decided]** A stone club and a shield pull both arms and both shoulders down, the weapon hangs by the
hip, and each landing drags it. Lifted to chest height it weighed nothing. Give the gear a weight in kilograms before choosing the pose (there, 6 kg
of gear on a 30 kg body).

**A run for a body of another size** changes its cycle by the square root of the height ratio (1.26 times taller, 1.12 times slower). **[measured]**

## Waiting

**Calm, and long.** A twitch in an idle is fine; "WAAAY too intense and fast" is not, and the loop is long enough that nobody is "constantly
spazzing out". **[decided]** For anything seen in numbers:

- **11 to 13 s,** a different length for each type. Feet planted, 3 to 5 breaths, one slow shift of weight, one to three glances at uneven moments,
  **one gesture of its own** (hitching up the shield, weaving a hand, leaning on the staff). **[ours]**
- **A twitch has the limb's weight.** Hold the muscle and let it tremble at 2 to 3 Hz. A pose reached in under a tenth of a second is a glitch.
- **Measured before and after:** the head's fastest turn fell from 462 to 80 degrees a second on the small one and from 257 to 59 on the brute;
  jerks over 60 degrees a second from 30 in ten seconds to under 2. **[measured]** Aim under about 80 and under 2. **[ours]** `lp check` doesn't count
  jerks yet: read peak speeds with `motion_quality.py --detail`.
- Fingers, jaw and gear may rest in a calm idle. motion.static then warns: say so.

## Dying

**What "extremely unrealistic" was.** The first boss death: down on both knees in a straight line, a near freeze, a push back up to
roar, then over like a plank with the toes pinned, both arms snapping 100 degrees in one frame. No check failed it. Two rules came out of it:

- **A fall has a cause and a direction.** A blow, a body already moving, muscles that give out in an order, the ground. No beat is there to be posed in.
- **No joint turns faster than a falling limb does.** The arms snapped at 3,200 and 4,000 degrees a second. Look at anything past about 1,000 (judgement).

**The real event.** A standing person hits the ground in about 0.7 s; about a third of falls start backward and over half land that way; a hand or
forearm lands first in three of four; a third change direction on the way down; falling back, it is hips, back, head. **[measured]** (sources below)

**Beats, light body** (0.95 s for the smallest, 1.2 for the other common types): the blow in mid-stride, a stagger of one step, the legs give out, the fall in the direction he was going, the
landing with one small rebound, still.

**An elite** (1.42 to 1.55 s) falls by the same beats with one more of its own: a step it nearly holds, a last swing carried through.

**Beats, a heavy boss** (2.9 s): the blow rocks him back; a catch step; his weight goes onto a leg that won't hold; the knees land at 1.2 to 1.6 s;
the chest slams down; what he carries arrives a beat later. His fall leaves "a big thud". **[decided]** Mark each contact as a clip event where
the force peaks, not where the pose looks lowest (weapon, knees, body, camera shake); the dust hangs on the marks
(`lowpoly-effects/references/creatures.md`).

**Two or three for each type, by the blow** (`death` falls the way he was going, `death_back` from a blow in front, `death_side` or `death_spin`
from the side), each starting from a stride of his own run and blended into over about 0.1 s. A spin that became a cartwheel went back
to a stumble.

**Length** goes by level, the same for every creature of that level, with a band for bosses. **[decided]** (`motion-principles.md`, "Length by role"; `lp check`
motion.death_length: without a levels file it judges by `"role"`, where fodder has 0.5 to 1.0 s, so give the game a levels file before making longer ones.)

**Finish every fall**
- An elbow stops about 6 degrees short of straight and a knee never bends back (motion.hyperextended). An ankle stays in its range and the knee carries the foot.
- Nothing ends under the ground: body, long fingers, a dropped club's head, a staff's tip (motion.below_ground). Lift the body with an eased curve, not in one frame.
- **What he held lands as a thing of its own.** The grip opens 0.12 to 0.42 s after the blow, and the weapon comes to rest flat.
- A staggering body moves its feet, so motion.death_pin and motion.death_slide warn on purpose. Say so in the notes.
- **Look again after any change to the feet, the gear or the height.** Clips made for the old feet put new ones 1 to 2 cm into the ground.

## Letting the body's weight do it

Keyed falls and heavy carries kept looking keyed. What worked was simulating them on the creature's own bones and storing the result as ordinary clips.
No recorded motion, nothing new at run time.

1. **The body as a ragdoll:** a hull for each bone from its skin, mass shared out as in a real body, stops on every joint, the gear with its own
   weight. MuJoCo (Apache 2.0) did it: ask before installing anything.
2. **Muscles hold a pose, and can fail.** Each joint is pulled toward a pose with a strength. In a death the strength fades over 0.05 to 0.5 s, not
   everywhere at once.
3. **Start from a frame of the run, with its speed,** then add the blow as a push.
4. **Try several and pick by eye** at the game's camera, then finish as above.
5. **A gait** is part rule, part weight: a planted foot fixed to the ground, the hips in free fall between steps, and trunk, head, arms and gear carried
   by them, every joint keeping a set share of its swing about its middle. That share is the loose-or-stiff control.
6. **Swap clips last,** after mesh, feet, clothes and gear are final, and check them on that model.

Without a simulator, use the beats and the order above and check the speeds: the causes matter more than the tool.

## Swings

- **Two weapons land almost together,** "with only the slightest delay": 41 to 45 ms. **[decided]** Not a mirror image: one cocked high behind the head and
  coming in on a diagonal, the other straighter and outside it, both heads on one target, 18 to 20 cm apart. **[ours]**
- **A light weapon doesn't take a heavy one's timing.** **[decided]** A one-handed hatchet's chop is about 1 s in all; a boss's stone mace 2.25 s.
- **A heavy overhead blow:** the body moves before the weapon, which trails low as it is dragged up; a short hang that never freezes; the drive from
  the hips, straight down; the lead foot down before the hit; a dead-blow rebound of a few centimetres (stone into dirt keeps about 4% of its speed **[measured]**), a hold,
  a slow recovery.
- Blend arm directions on the sphere. Averaged as numbers, up-and-back and down-and-forward cancel half way, and the arm flips in one frame.

## Look at five hundred

**Judge a crowd clip in a crowd,** at the game's camera, with several hundred copies: "when there's like 500 of them" they must not look like
"remote controlled robots". **[decided]** A clip that charms alone can beat like a drum in a crowd. What each copy varies: `crowds.md`, section 1.

## Checks

- [ ] One line of character for each type; side by side at one speed, you can tell them apart by posture alone.
- [ ] Head nod and elbow range inside the window; heavy gear low.
- [ ] `lp foot-slide` at the game's speed: playback near 1.
- [ ] Idle 11 s or longer, head under about 80 degrees a second.
- [ ] Every death: a cause, nothing under the ground, no joint past about 1,000 degrees a second, its length in its level's band.
- [ ] `lp check --stage motion` on the finished, dressed model, full and light.
- [ ] Seen by the hundred, at the game's camera, in motion.

## Sources

Falls: Robinovitch and others, falls caught on video (PMC3832581, PMC3655003); standing falls in a laboratory (PMC6262780); backward falls
(PMC10685694). Loss of tone: PMC8788644. Pace against size: Alexander and Jayes, Journal of Zoology 201, 1983. A block dropped on soil: Labiouse and
Heidenreich, Natural Hazards and Earth System Sciences 9, 2009.

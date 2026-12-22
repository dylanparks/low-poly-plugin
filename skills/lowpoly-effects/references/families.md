# Families and layer kinds

The numbers are measured over whole families of effects in two shipped RPGs (medians, 90th percentiles, extremes), never one
effect. The working ranges live in `lib/lowpoly/profiles/fx/`: `effect-<family>.json` (duration, layers, instances alive)
and `layer-<kind>.json` (defaults, and ranges for life, size, speed, counts). `lp fx check` judges against those files.

## Families

| Family | Beats and length | Layers | How it is built |
|---|---|---|---|
| spell | charge 0.3-1.6 s, whole 1-6 s | 2-14 | gather at the hand, a flash or ring at the cast, a result at the target |
| projectile | 10-20 m/s, 5 s at most in flight | 3-14 | a mover; a core that follows, a tail of 140-170/s left in the world, smoke 35/s, then a hit |
| impact | 0.1-0.7 s; dust to 2 s | 1-8 | one flash 0.15-0.2 s, 12-25 sparks at 6-8 m/s, a ring to 3-4 m in 0.35 s |
| explosion | flash 0.3 s, fire 0.5-1, smoke 2-4, debris to 11 | 4-16 | flashes of 3-11 m, 50-200 sparks, 20-40 fire blobs burning to black by 0.3 s, a scorch |
| aura | loops; in 0.1 s, out 1 s | 1-8 | about 30/s on a ring of 0.4-0.6 m turning at 3 rad/s, alpha 0.4; or tubes turning against each other |
| dust | 0.5-1.5 s | 1-4 | 20-60 smoke sprites in a ring r to r+0.2, out 1-1.2 m/s, up 0.75-1.25 |
| smoke | loops | 1-5 | 10-25/s, 0.05-0.1 m growing to 0.45 by 1.2 s, rising 0.75-1.25 m/s, starting clear above its source |
| fire | loops | 1-9 | low detail: flame and smoke; high: tongues that re-draw every 0.5-1 s, embers 20/s, a glow, a light at 10-12 Hz |
| water | 0.5-2 s | 1-7 | 5-24 drops at 9.8 down, ripples (flat rings) at 0, 0.3 and 0.7 s |
| weather | loops | 1-5 | a box round the camera; rain 100-200 drops, snow to 250 flakes of 0.15 m falling at 2-5 m/s |
| item | loops, or 1 s | 1-7 | an enchant on the line between the blade's ends; colour says what, never how strong |
| event | 2.5-8.6 s | 2-16 | an emblem or pillar, sparkles 140-200/s out at 2-5 m/s, a light of radius 3 for 5 s |

## Layer kinds

| Kind | Life s (median) | Size m | Motion | Blend, colour |
|---|---|---|---|---|
| fire | 0.5 | 0.3-0.7, blooming then to 0 | gravity +0.5 to +2.5 | add; pale, orange (1, .5, .2), red |
| spark | 0.6 | 0.05-0.15 | thrown 3-12 out, gravity -12; or drifting | add; near white to the tint |
| glow | 1.3 | 0.5-1 | rides its socket | add; one sprite does |
| flash | 0.2 | 1-3 for a hit, 3-11 for a blast | none | add_hot |
| smoke | 0.8 | 0.25 growing 2-5 times | gravity +0.4 to +2 | alpha 0.25-0.4, brightest channel under 0.45 |
| dust | 1.0 | 0.15 to 0.45 | out 1, up 0.75, then drag | alpha; the ground's colour, darker |
| mist | 1.5 | 0.5-1 | slow | alpha 0.15-0.4, pale |
| water | 0.5 | 0.03-0.1 | gravity -9.8 | alpha, pale |
| debris | 1, or 4-11 for chunks | 0.05-0.35 | up 2-5, gravity -6 to -12, bounce 0.15-0.35 | alpha; opaque to the edge, gone in the last tenth |
| shock | 0.35-0.5 | grows to 3-4 | the edge at 6-8 m/s, braking | add; two or three 0.1 s apart |
| band | 0.8-1.9 | radius 0.5-1.5, height 2 | turning at 1-2 rad/s, or 10-15 fast | add at 0.2-0.5; 10-24 sides |
| bolt | 0.3 | 0.1-0.2 wide | 2-3 points a metre, moved up to 0.3 m | add_hot; 2-3 at once, tints apart |
| trail | tail 0.05-0.3 | an arrow 0.05-0.1 | behind its socket | add |
| mark | 3 | 1-15 (4) | on the ground | alpha scorch, add rune |
| light | 0.5, or held | diameter 6 | flicker 10-12 Hz by 0.15 | - |

## Forces by job

Drips -9.8. Blood -10 to -30. Sparks -12. Debris -6. Smoke and fire +0.5 to +2.5. Drag 1 to 12 per second, often only in a late
window (a ring brakes hard from 0.25 to 0.6 s). A flame licks with two opposite side pushes, one early in its life and one late.

## Colour

| Use | Tint |
|---|---|
| generic magic | pale blue (.5, .5, 1), (.7, .7, 1) |
| fire | (1, .4-.6, .2-.3); hot core (1, .75, .5) |
| poison | (.35-.5, .75-1, .15-.2) |
| dust | (.3, .3, .22) |
| smoke | (.27, .27, .27) and darker |

Blue leads overall, then red, orange and green; grey and white a tenth to a quarter.

## Detail

Combat is never thinned out. Ambient layers carry `detail_min`: extra glows 0.4, a torch's smoke 0.5, falling leaves 0.85.

## Where nothing is drawn

A plain melee swing, plain weapons and armour, footsteps on ordinary ground, a body falling. An effect there needs a reason.

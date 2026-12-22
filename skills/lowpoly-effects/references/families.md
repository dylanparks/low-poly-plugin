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
| fire | 0.5 | 0.3-0.7, bloom in 0.05 s, then held | gravity +0.5 to +2.5 | add; yellow, orange, red, rim deep orange; 60 in a burst or 120-170/s |
| spark | 0.6 | 0.05-0.15 | thrown 3-12 out, gravity -12; or drifting | add; near white to the tint |
| glow | 1.3 | 0.5-1 | rides its socket | add; one or two for a core |
| vapour | 1-2.5 | 0.4-1.2 | out 1-5, drag 2.5 | add 0.25-0.45; haze that gives light: 40-80 of them |
| puff_ring | 1-1.6 | 0.45-0.8 | on a ring, turning 0.4-0.9 rad/s | add 0.15-0.35; 30-70 alive |
| flash | 0.2 | 1-3 for a hit, 3-11 for a blast | none | add_hot |
| smoke | 0.8 | 0.3-0.55, growing by half to twice (a column 3 times) | gravity +0.4 to +2 | alpha 0.3-0.6; tint 0.1-0.3, steam to 0.55 |
| dust | 1.0 | 0.2-0.4, growing to twice | out 1, up 0.75, then drag; a slam 3-4 | alpha; the ground's own colour (.62, .56, .45), 40-70 of them |
| mist | 1.5 | 0.5-1 | slow | alpha 0.15-0.4, pale |
| water | 0.5 | 0.03-0.1 | gravity -9.8 | alpha, pale |
| debris | 1, or 4-11 for chunks | 0.05-0.35 | up 2-5, gravity -6 to -12, bounce 0.15-0.35 | alpha; opaque to the edge, gone in the last tenth |
| shell | 1.5-3 | 2 m at once, 4-6 | a ball of `lava`, slowly turning | alpha; yellow, red, dark brown; 3-8 overlapping |
| shock | 0.35-0.5 | grows to 3-4; a blast to 17-23 | the edge at 6-8 m/s, braking | add; texture `wave`, no outline |
| swing | arc stands 0.4-0.5 | the blade's length | a sheet behind the blade (`ribbon.to`) | add 0.4-0.55 |
| spike | 1.5-2 | 0.5-1.3 | grows in 0.12 s, leaning 8-38 degrees | alpha; pale rim |
| band | 0.8-1.9 | radius 0.5-1.5, height 2 | turning at 1-2 rad/s, or 10-15 fast | add at 0.2-0.5; 10-24 sides |
| bolt | 0.3 | 0.6-1.0 wide (the image is mostly halo) | 2.5 points a metre, moved up to 0.3 m, new every 0.06 s | add; 2 and a thin late one; white core, violet rim |
| trail | tail 0.05-0.3 | an arrow 0.05-0.1 | behind its socket | add |
| mark | 3 | 1-15 (4) | on the ground | alpha scorch, add rune |
| light | 0.5, or held | diameter 6 | flicker 10-12 Hz by 0.15 | - |

## Recipes

Layers in drawing order, with the numbers to start from. "Body" is the layer that must be dense.

**Thrown fire.** Palm: sparks drawn in 90/s, fire 80/s. Flight: smoke 60/s behind, fire 220/s (0.2-0.36 m) left in the world, one stretched glow as the head.
Hit: flash 2.6 m 0.13 s; body, fire 95 in a sphere of 0.3 m thrown out 1.5-6.5 m/s with drag 6; a second heap of 60 thrown on past the target; 44 sparks; at 0.12 s,
26 dark smokes behind; a scorch. *Fails as* a cream-white ball (weak channel too high) or a scatter of beads (under 40 sprites, or sizes ending at 0).

**Frost.** Vapour drawn in low, then vapour 85 pushed out at 2.4-6.4 m/s with drag 2.6; spikes, their feet under more vapour (44/s); 130 points of 0.05-0.13 m;
a few shards. White in the middle, periwinkle at the edge. *Fails as* cyan, as thin rings, as bare spikes on a clean floor.

**Lightning.** Crackle at the hand 0.3-0.4 s. Each leap: two bolts 0.7-1 m wide for 0.3 s, a thin one 0.05 s late, a flash of 1.9 m, 14 violet vapours, 22 falling sparks.
Leaps 0.12 s apart. *Fails as* one clean line, as blue, as a bolt that lasts.

**Poison.** A bulge, then an acid-yellow spit (44 vapours and 46 drops, gone in 0.6 s), then 34 dull smokes and a bank of mist fed at 24/s, tint value under 0.45, with
points winking in it. *Fails as* neon: only the spit is light.

**Drain, beam.** A dark cord under the bright ones (alpha, order -1), three bolts of 0.4-0.75 m with flicker, 80/s vapour and 80/s points going home to the hand.
*Fails as* a rope with beads: the haze must hide the line.

**Explosion.** Decide first where the force goes (up, out, along a line, inward) and what it leaves: that is the design, and it is what keeps two blasts from
looking alike. Then fill four jobs, each with a layer or two of your own choosing: a *flash* of 3-11 m for 0.2-0.3 s; a *body* of 100 to 300 fires of 0.7-1.6 m,
dense enough to hide what is behind it; something *thrown* that arcs and lands (sparks, lumps with `emit.from`, cinders); *smoke* from 0.5 s, dark, that takes the body's shape
over. Then a scar and embers. 500 to 3,000 alive. `cinderwell` sends it all up: 0.5 s of swelling glow, a column at 420 fires a second for 0.75 s, a crown at 3 m from 0.4 s,
150 cinders falling back, a canopy of smoke. *Fails as* a puff: no dense body, nothing thrown; or as a grey cloud: smoke that starts before 0.5 s.

**Aura.** Two puff rings turning against each other (44/s and 16/s), a thin vapour standing to the knee, 42 embers a second climbing. A tenth of an attack's light; the
body is never hidden. *Fails as* an emblem on the floor, as a lampshade (tubes at alpha over 0.3).

**Mending.** Two jittered spirals of soft glows, the lower in one hue, the upper in the next, 140/s each; points among them; a warm chest at the end.

**Portal.** Motes rush in, a flash; then a dark disc, a swirl at half strength on it, vapour 190/s on the rim and 80/s inside turning faster, 140 motes a second drawn in, haze on the
floor. `scale_s` opens and closes a held shape. *Fails as* a flat spinning wheel: the drawn figure is at most half of it.

**Skill swing.** The blade glows 0.1-0.2 s before (glows on the line from base to tip); a `swing` sheet for 0.42 s, a second shorter one, fire 300/s and points 170/s shed from the
tip; at the hit a star, 46 sparks thrown the blade's way. *Fails as* a decal: a sheet with a hard edge and nothing shed.

**Slam.** Cracks and a stain, one flash, a ring of 110 dusts out at 2.8-4.4 m/s with drag 3, 40 more thrown up, 40 grit, a few slabs. *Fails as* dark smoke: the dust is the ground's own colour.

**Torch.** Heart 46/s, tongues 17/s from the flame sheet, teardrops 9/s, all leaning as one (`wander.shared`); smoke 20/s starting clear above. *Fails as* a glow ball: the tongues must show.

**Smoke column.** 27/s in three images, born 0.3 m across, up 1-1.35 m/s, growing 3 times, tint 0.27 with a paler third.

**Rank gained, arrival.** Haze and thin flames at the feet 0.5 s, a wreath of vapour climbing at 2.4 m/s, then a flash with rays, 80 vapours opening overhead, 150 points, petals that fall for 2 s.

**Water.** Water is matter lit by the scene, not light: a jet is kind `water` with a `mist` sprite (190/s, up 5.5-7.8 m/s in a 6 degree cone, 0.35-0.5 m growing by half, tint 0.42 0.6 0.72,
alpha 0.3-0.5, stretched along its flight), 340 drops a second round it on wider arcs, thin `streak` sparks (160/s) for the shine, slow mist at the foot, two or three ripples, a wet
stain that outlasts it. *Fails as* a white-hot blaze: a column of `vapour` adds up to white, and the checks do not see it.

**Ward, shell.** A sphere with `web` scrolled slowly, 2 m across at alpha 0.14 (tubes and shells never over 0.3), a puff ring at the feet at 0.15-0.3, points drifting on the skin; it opens and
closes with `scale_s`, and a burst of points leaves the skin when it drops. *Fails as* a cage: the net brighter than the body in it. "Covers too much" is the shell's size, whichever layer the note names.

**Curse.** Dark first, light second: smoke of tint 0.1 drawn in along the floor (80/s from 1.6-2.2 m), closing to a coil that climbs the legs (60/s, turning at 3 rad/s), then a small vapour light
through it at the chest, one flash, flakes when it lets go. *Fails as* a glow with soot: keep the light under a third of the smoke's width.

## Forces by job

Drips -9.8. Blood -10 to -30. Sparks -12. Debris -6. Smoke and fire +0.5 to +2.5. Drag 1 to 12 per second, often only in a late
window (a ring brakes hard from 0.25 to 0.6 s). A flame licks with two opposite side pushes, one early in its life and one late.

## Colour

| Use | Tint |
|---|---|
| generic magic | core (.5, .52, 1) to white, rim (.24, .18, .9) |
| fire | core (1, .74, .2) to (1, .5, .07), hue 28-40; rim (1, .35, .05) to dark red, hue 10-26 |
| frost | core (.85, .85, 1), rim (.5, .5, 1) to (.28, .26, .8): hue 232-245, never cyan |
| lightning | core (.95, .92, 1), rim (.45, .3, 1): hue 240-270 |
| poison | spit (.95, 1, .18), hue 58-68; cloud (.33, .42, .13), hue 80-120 |
| gold, blessing | core (1, .76, .3), rim (.85, .4, .06) |
| blood, drain | core (1, .34, .3), rim (.72, .03, .1) |
| dust | the ground's, (.62, .56, .45) |
| smoke | (.27, .27, .27) and darker |

Blue leads overall, then red, orange and green; grey and white a tenth to a quarter.

## Detail

Combat is never thinned out. Ambient layers carry `detail_min`: extra glows 0.4, a torch's smoke 0.5, falling leaves 0.85.

## Where nothing is drawn

A plain melee swing, plain weapons and armour, footsteps on ordinary ground, a body falling. An effect there needs a reason.

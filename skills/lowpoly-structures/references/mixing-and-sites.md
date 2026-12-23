# Mixed styles and whole sites

## One building of several styles

```json
{"build": "hall", "mix": {"lead": "ottoman", "support": "mughal", "accent": "courtyard_medina", "motif": "pointed"}, "seed": 1, "name": "Three Lamps"}
```

A mix gives each style a **job**; it never averages shapes. Jobs: `structure`, `roof`, `openings`, `ornament`, `small`. The lead has structure and roof, the support openings and ornament, the accent the small parts.
Change that with `"jobs": {"openings": "mughal"}`; share a job with `"blend": {"ornament": {"mughal": 2, "courtyard_medina": 1}}`, in whole parts. All keys: docstring of `lib/lowpoly/str_mix.py`.

1. **Choose by what they share**: climate, roof, arch, court, line. The output lists "shared" and each "clash" with who won. Three clashes and nothing shared: take another partner.
2. **Look for a precedent.** The output names one when it knows it (Ottoman domes over Maghreb courts, Norman halls with Arab arcades); "none known" means that you must judge alone.
3. **One lead.** About half of what one sees. If a job makes another style larger, the request is refused: swap lead and support.
4. **One system carries** (`references/weight.md`). A dome needs masonry and a square plan.
5. **What unifies is done for you**: the lead's stone everywhere, one accent from each other style, one storey height, one arch, one wear. Do not undo it with `looks`.
6. **Plain outside, rich inside** and toward the top.
7. Two styles are enough for a house. A third is for a palace.

| Refusal | Way out |
|---|---|
| no style leads | the style with the greater share leads |
| the dome of A on the walls of B | A holds it up too, or B takes only openings and ornament |
| a dome stands over a square | the `size` it names, or a site |
| an earth roof in a wet climate | the roof from a pitched style |
| a roof on a round, tented or stepped form | keep its own roof; mix openings and ornament |
| not built yet | `lp build --styles` |

A mix you like becomes a style: `lp build three-lamps.json lamps.arch.json --save`, then `{"style": "lamps.arch.json", "build": "kiosk"}`. Build a whole town from it.

## A site

```json
{"site": "castle", "style": "stone_castle", "thick_m": 3.6, "seed": 1, "name": "Corrow Hold"}
```

```
lp build examples/corrow-hold.json hold
lp scn scene hold/scene.json --out hold_p
lp scn scene hold/scene.json --out hold_p --at 0,15 --wide 14
```

| `site` | What you get | Words of its own |
|---|---|---|
| `castle`, `palace` (the same) | walls with a walk and stairs, corner towers, gate, great hall; court house and kiosk if a style has them | `plan`, `thick_m` (1.8 to 6.5), `parts`, `ages` |
| `camp` | a big hut, smaller ones facing it, a fence with a way in if the style has one | `count` |
| `street` | houses in two rows, no two alike | `count` |

Also `size`, `wealth`, `climate`, `age`, `palette`, `detail`, `mix`, `ground` (`"flagstone"`, or `{"motif": ...}`). `plan` is the outline: `square`, `cut` (a front corner taken off by a slanting wall), `long` (a tower in
the middle of each side) or `cut_long`; left out, the seed chooses it, and where the gate stands. `count` is 2 to 24. A site is written whole or not at all. In a mixed site each **building** is whole and of one style: the lead has walls, towers and gate.

- **Read the last lines.** "left out" means that no style of the request has that part. A whole castle comes from `stone_castle`, `wizard_tower`, `mughal` or `chinese_city_wall` alone; `stone_tower_house` has
  no corner towers, and `courtyard_medina` no great hall: name one, `"parts": {"hall": "mughal"}`. Most other styles give one hall in an empty field, and still say "wrote". Let one of the four lead and give the hall to the other:
  `"mix": {"lead": "stone_castle", "support": "gothic"}`.
- `"parts": {"hall": "ottoman"}` says who builds what. `"ages": {"wall": 0.9, "hall": 0.2}`: an old fortress round a younger hall.
- **Ways up**: tower doors open onto the wall walks, and stairs lead from the yard to every tower, gate room and walk.
- A building may use 8 materials; a castle is a dozen files for that reason, and each hides its own roof.
- The rows of a street are regular. For a grown village, build a list of houses, and place them by hand or with `lowpoly-compose`; turn some by 5 to 30 degrees, gaps of 4 to 9 m, the largest house at the hub.

## The yard

The scene of a castle, palace or camp has a `yard`: `ways` (a cart way of 3 m from gate to hall, foot ways to doors and stairs) and `zones`, each with a use, a rectangle, its back and the things that belong there: stable and smith
by the gate, store and wood by the hall, garden in the sun, well beside the way, the open middle for a crowd or a fight. Why each is there: docstring of `lib/lowpoly/str_yard.py`. To furnish it, from the folder of the site:

```
lp compose draft castle_yard yard.place.json --from hold/scene.json --style tavern_1300
lp compose solve yard.place.json --seed 3 --out yard
lp compose check yard/yard.layout.json
lp compose scene yard/yard.layout.json full/scene.json --into hold/scene.json
```

The rest belongs to `lowpoly-compose`. A site written before yards existed must be built again.

# The places

One card each in `lib/lowpoly/profiles/places/cards/`. `lp compose places <words>` finds them by name or loose words; `lp compose draft <id>` turns one into a request.

**How to read a card.** `size_m2`, `main_pieces` and `all_things_dense` are for a small, middle and large place. A piece's `count` is for the same three, dense; `density` scales it. `strength`: `must` (wrong without it), `should` (left out for space, wealth or period), `like` (first to go). `order` is the shape of the whole. `must_not` is what spoils it: read it before you add anything. `care`: a living custom.

Counts are our design targets, not measurements of real rooms. **No card fits?** Take the one with the same *order* and change its activities (a museum is a shop where nobody buys: things on show, a way past each, one guard's seat), or write `pieces` without a `place`.

## Indoors

| Card | m2, small to large | Order | Cannot do without | Also |
|---|---|---|---|---|
| `barracks` | 20 / 50 / 120 | one repeated bay | bed, rack_weapon | dormitory, bunk room, soldiers' quarters |
| `bedroom` | 8 / 12 / 20 | axis on the bed | bed_double, bed, wardrobe | bedroom, guest room |
| `cafe` | 25 / 60 / 140 | small tables, one counter | rack_goods, round_table | coffee shop, bakery, diner |
| `carpenter` | 15 / 35 / 80 | bench at the window | workbench, rack_wood, saw_horse | joiner, wood shop |
| `chapel` (care) | 40 / 100 / 250 | axis | altar | church, prayer hall |
| `cottage` | 15 / 25 / 45 | corners | hearth, trestle_table, pallet, chest, water_tub | croft, hut, peasant house, farmer's home |
| `crypt` | 15 / 40 / 120 | axis or niches | sarcophagus | burial vault, tomb, catacomb |
| `dining_room` | 10 / 18 / 35 | axis on the table | table | dining room, eating room |
| `great_bedchamber` | 20 / 35 / 60 | axis on the bed | bed_curtained, hearth, chest | solar, royal bedroom, lord's room |
| `great_hall` | 60 / 140 / 300 | axis, rank | high_table, long_table | banquet hall, feast hall, mead hall |
| `guard_room` | 8 / 16 / 30 | table sees the door | small_table, rack_weapon | watch house, gate room |
| `guest_hall_low` (care) | 16 / 35 / 80 | perimeter, empty middle | low_seat_run | majlis, divan room, salon |
| `image_temple` (care) | 30 / 80 / 200 | axis | image | shrine room, cult hall |
| `infirmary` | 25 / 60 / 150 | beds on the walls | bed, small_table, cupboard, water_tub | hospital ward, sick room |
| `inn_room` | 8 / 14 / 25 | beds on one wall | bed, coffer | guest chamber, travellers' room |
| `kitchen_great` | 40 / 80 / 150 | bays | great_hearth, long_table, chopping_block, water_tub, serving_board, fuel_stack | castle kitchen, inn kitchen |
| `kitchen_house` | 8 / 15 / 30 | triangle | hearth, table, water_tub, larder | kitchen, cook's room |
| `laboratory` | 12 / 25 / 60 | work chain | furnace, workbench, shelf | wizard's lab, still room |
| `library` (care) | 30 / 80 / 200 | bays | book_case_bay, long_table | archive, book room, scriptorium |
| `living_room` | 12 / 20 / 35 | group | sofa, armchair | lounge, sitting room, apartment, family room |
| `mat_room` (care) | 8 / 13 / 25 | low, asymmetric |  | tatami room, tea house, samurai house |
| `office_modern` | 20 / 60 / 150 | bays of desks | desk | open office, studio, startup |
| `prison_cell` | 4 / 6 / 12 | nothing chosen | sleeping_bench, bucket | cell, lock-up, dungeon cell |
| `schoolroom` | 20 / 45 / 80 | rows facing one way | teacher_place | classroom, lesson hall |
| `shop` | 12 / 25 / 60 | counter rules | rack_goods, shelf | store, merchant, general store, apothecary |
| `smithy` | 15 / 35 / 80 | work chain | forge, anvil, water_tub, bellows, workbench | forge, blacksmith, armourer |
| `storeroom` | 8 / 20 / 60 | rows | rack_goods, barrel, crate | pantry, cellar, warehouse |
| `study` | 6 / 12 / 25 | desk rules | desk, bookcase | office at home, scholar's room, den |
| `tavern` | 40 / 90 / 200 | loose groups | hearth, cask_rack, long_table, round_table | inn, pub, alehouse, bar |
| `throne_room` | 60 / 150 / 400 | axis | throne | audience hall, court |
| `workshop` | 12 / 30 / 70 | the machine rules | work_machine, shelf, rack_goods | craft room, studio |

## Outdoors

| Card | m2, small to large | Order | Cannot do without | Also |
|---|---|---|---|---|
| `army_camp` | 600 / 1500 / 4000 | grid | command_tent, standard, tent | fort camp, siege camp, legion camp |
| `back_lane` | 60 / 150 / 350 | line, narrow |  | alley, service lane |
| `battlefield` | 400 / 1500 / 5000 | line of contact | standard | war zone, aftermath |
| `clearing` | 200 / 500 / 1500 | scatter at the rim | bush | glade, forest opening |
| `cottage_garden` | 60 / 150 / 350 | path and plots | vegetable_bed | kitchen garden, flower garden |
| `courtyard` | 40 / 100 / 250 | walls and one middle | basin | patio, riad court, inner yard |
| `farmyard` | 300 / 700 / 1600 | buildings are the walls | cart, trough | farm, barn yard |
| `ford_spring` | 100 / 250 / 600 | funnel to the crossing | pond | river crossing, watering place |
| `formal_garden` | 400 / 1200 / 4000 | axis, mirror | basin, flower_bed, clipped_cone | palace garden, parterre |
| `four_part_garden` | 200 / 600 / 1600 | crossing axes | basin, fruit_tree, flower_bed | paradise garden, charbagh, riad garden |
| `graveyard` (care) | 150 / 400 / 1000 | rows, one heading | headstone | cemetery, churchyard |
| `green` | 400 / 900 / 2500 | node, cut across freely | well | village square, plaza, town square |
| `landscape_park` | 2500 / 6000 / 15000 | scatter in clumps | pond, tree | parkland, estate, open park |
| `main_street` | 300 / 800 / 2000 | line |  | high street, town road |
| `market` | 300 / 800 / 2000 | aisles by trade | stone_cross, stall | bazaar, fair, trading square |
| `orchard` | 400 / 1000 / 3000 | grid | fruit_tree | fruit garden, grove of fruit trees |
| `physic_garden` | 100 / 250 / 600 | grid of beds | well, physic_bed | monastery garden, herb garden, cloister |
| `precinct` (care) | 400 / 1000 / 3000 | axis or slow bend | shrine, basin, tree | temple court, sacred grove |
| `quay` | 300 / 800 / 2000 | strip along the water | crane, bollard, bale, crate | dock, wharf, pier |
| `rooftop_terrace` | 25 / 60 / 150 | one lounge, one table | sofa | patio, deck, balcony, poolside |
| `ruin_court` | 200 / 500 / 1500 | the old plan shows | rubble_fan, rubble_block | ruined castle, broken keep, fallen abbey |
| `scholar_garden` (care) | 150 / 400 / 1000 | scenes in turn | pond, pavilion, rockery | chinese garden, suzhou garden |
| `stroll_garden` (care) | 100 / 300 / 900 | asymmetric | standing_stone, boulder | zen garden, japanese garden, tea garden |
| `travellers_camp` | 100 / 250 / 500 | ring round a fire | campfire, tent | campsite, bandit camp, caravan stop |
| `wayside_shrine` | 60 / 100 / 150 | one thing by the road | shrine | roadside shrine, cross at the crossroads |

One variant is asked for by name like a card: `castle_yard` (250 / 800 / 2200 m2), a kind of `courtyard`: a well, and work stations by the ground there is (stable, smith,
stores, wood, garden, muster ground), taken from the site's own zones when it is drafted `--from` one.

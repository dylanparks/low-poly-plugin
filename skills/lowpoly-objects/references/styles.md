# Choosing a style

`lp furnish --styles` lists every style with one line on how to recognise it, and its status. This page is what the list cannot say: which one is meant, how they differ, what not to mix.

## The order

Words, then style, then how people sit, then who owns it, then how old it is, then the pieces. Two questions at most; without an answer take the default and say so.

| If unclear | Take |
|---|---|
| true to the date, or what people expect? | a date, "historical" or "authentic": true. A bare word ("tavern", "medieval"): what people expect |
| poor, middling, rich? | middling. Poor is fewer and barer pieces, rich is more cloth, then carving. Never dirt or clutter |
| new or old? | `wear` 0.2; a tavern or a workshop 0.5 |
| one piece or a room? | one; for a room a set, so that leg, wood, metal and accent agree |

## Words that mislead

| Said | Meant |
|---|---|
| tavern, fantasy inn | `fantasy_tavern`; with a date or "historical", `tavern_1300` |
| medieval | a poor house `peasant_house`, a lord's table `castle_hall`, his bedroom `rich_chamber` |
| modern, mid-century, a shop's catalogue | today's home `warm_retro`; the real 1950s `american_midcentury` |
| nordic, scandinavian | pale and new `nordic_pale`; warm brown, 1950s `nordic_teak`; with ships and mead `norse_hall` |
| gothic | ask: the real Middle Ages, the 1800s (`gothic_revival`), or dark fantasy (`necropolis`) |
| rustic, farmhouse | old `country_stick`; new `modern_farmhouse` |
| retro | ask which decade |
| victorian, haunted house | `rococo_revival`, for the second with `wear` |
| pirate | at sea `great_cabin`, ashore `port_tavern` |
| tribal, oriental, african | not a style. Ask which people and time; if there is no answer, use an invented style |
| cosy, cheap, luxurious, old | not styles: owner and wear |

A reference photo gives the **type** and the **values** (outline from above, gap under it, top or cushion thickness, colour blocks), never the outline to trace. Change at least four things together: how
the arm meets the leg, the back's outline, the rail, the leg's section. No product or designer names in files.

## What separates styles, strongest first

From the game's camera: **how one sits** (chair, low bench, floor), **the base** (grounded block, short legs, open frame), **weight** (thin to massive), **upholstery** (none, loose
cushion, deep), **colour**, **line** (straight, bent, curled, cut), **edge**. Joints and ornament come last. Two styles for two factions in one game must differ in three of these, as grey shapes; colour alone is not enough.

| Family | Shape | Built examples |
|---|---|---|
| bare plank | thick boards, rough legs, no cloth | `tavern_1300`, `fantasy_tavern` (heavier, with chairs, warm) |
| straight slats | square posts, loose leather | `mission_oak` |
| slim wood | thin frames, small cushions, floor showing | `nordic_teak`, `nordic_pale`, `warm_retro` (softer, deeper) |
| metal frame | thick top on thin black iron | `industrial_loft` |
| soft block | no legs at all, round | `organic_modern` |
| court | tall backs, twisted or curled wood, gold | `grand_baroque` |
| fine frame | open legs, calm large tops | `ming_scholar` |
| low and built in | a bench round the wall, one round tray | `moroccan_house` |
| invented | cut stone with metal edge; pale curling stems; crooked poles and spikes | `dwarven`, `elven`, `orc_goblin` |

## The same four pieces, twice

A warm retro room against a tavern of 1300: what changes, and what does not (the seat's height).

| | `warm_retro` | `tavern_1300` |
|---|---|---|
| to sit | sofa and armchair, soft, each seat its own cushion | one long bare bench for four, stools; no back |
| legs | round, slim, tapered, a clear gap below | rough sticks wedged into the plank, leaning far out |
| table | low, soft corners, beside the sofa, for a cup | long loose boards on trestles, for everything |
| wood | walnut, even, satin | oak, scrubbed pale on top, dark below |
| cloth | muted, one accent | almost none |
| light | a standing lamp with a shade | the fire, one candle |
| storage | a long low cabinet on legs, open shelf | a plank chest that is also a seat, a cask |
| wear | 0 to 0.2 | 0.4 to 0.7 |
| never | pegs, straps, carving | counter, a chair for each guest, padding, bottles |

If only one thing is right: the sofa has cushions over a shadow gap; the tavern has long bare planks and no chairs. Both rooms as requests: `examples/`.

## Period

- A room holds its own date **and older** things, never newer. `lp furnish --styles` gives the look; `dates` and `avoid` in `lib/lowpoly/profiles/furniture/_presets.json` say what does not belong.
- The checker knows some first years by role: set `limits.year` in a room's request (`lowpoly-compose`). The usual slips: low sofa tables, floor lamps, bar counters, bottles, padded seats and wardrobes in the Middle Ages.
- A fantasy inn may have all of them. Then don't call it historical.

## Mixing two

One is the **host**: shape, thickness, way of sitting. The **guest** lends at most two of cloth, colours, woods, metals, or one part that carries nothing (`arm`, `back`, `head`, `top`). The tool refuses more, refuses legs and seats, and refuses
parts between styles that sit differently. In a room: the host has at least half of the pieces, a third style only accents.

- Colours and cloth hardly ever cause trouble. A **back** between plain styles works; an ornate back on a plain chair goes over budget, and a curled one may leave a hole: run `lp scn check`.
- Keep one wood, one metal, one accent over the whole room.

## Inventing a people's style

Decide in this order: where they live and what they build with; one main shape, one second; heavier or thinner than usual; one kind of edge; two materials and an accent; one joint that can be seen from 15 m;
one motif in one fixed place; three things they never make. Then write the file (`references/furniture.md`, "Your own style"). Test it grey, beside the other peoples of the game.

## Living and past cultures

- Styles such as `ming_scholar`, `qing_kang`, `joseon`, `mughal_court`, `persian_korsi`, `ottoman_cairo`, `moroccan_house` describe real households. Ours are simplified first attempts. Say so on
  delivery and ask for a look by someone who knows the culture **before** the game ships. Offer them by their name and time, not as "exotic".
- Never mix two of them into one "eastern" or "tribal" room.
- No altars, burial goods, ancestor stools or images of a living faith as seats, loot or clutter. No imitation of a real script, no emblem of a faith or a state.
- Many more cultures are *not_yet*: better refused than guessed.

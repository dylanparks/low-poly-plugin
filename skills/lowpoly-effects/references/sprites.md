# Sprites

Made by `lib/lowpoly/fx_textures.py` from formulas; `lp fx-textures <out>` writes them. The interface is in that file's
docstring. A folder given with `--textures` replaces any id by `<id>.png`.

| Class | Ids | Rule (judged by `lp fx check`) |
|---|---|---|
| energy | spark_star, glow, halo, dot, cross, crystal6, ring, ring_dots | soft all through (at least 0.9 of the visible pixels partly transparent), 0 at the border; RGB = alpha |
| flame | flame | solid to 0.55 of the radius, then a feather; RGB = alpha |
| matter | mist, smoke, fleck | the shape in alpha, flat RGB; a fleck is hard (at most 0.25 partly transparent) |
| mask | strip, shafts, beam, band, trail | fills its image and fades along an axis; strip, shafts, beam and band tile in u |

**Sizes:** 64 by default, 128 for big soft shapes, 256 for rings and shafts. The set stays under about 1 MB uncompressed where it can.

**How a blend uses one.** `add` draws RGB x alpha, so a grey sprite is squared and its core looks tighter than the image; `add_hot`
draws RGB alone and looks as wide as the image; `alpha` covers with alpha. Judge a sprite in the blend it is for.

**Which way up.** `strip`: the top row is the bright one, on a tube's bottom rim and a ring's outer rim. `trail`: the right end is the
head. `band`: along u, soft across v.

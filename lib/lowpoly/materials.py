"""Pictures that repeat, for walls, roofs, floors, trim and cloth. The interface is scn_registry.py, 2; helpers to paint with (noise, cells, cracks, ramps) are in
scn_textures.py. More pictures may go into files named mat_*.py beside this one. Needs Pillow to draw.
So far one small picture, which also shows how the others are written."""
from lowpoly.scn_registry import motif


@motif('plain_weave', 'cloth of thick yarn, over and under, each thread a little lighter or darker than the next', {'threads': 32, 'uneven': 0.5}, size=(128, 128), tile_m=0.5,
       colours={'cloth': '#a39a88', 'cloth_dark': '#4d463c'}, tint=('fabric',), cls='cloth', target={'contrast': (.10, .46), 'seam_u': (0, 1.3), 'seam_v': (0, 1.3)})
def _plain_weave(w, h, R, pal, a):
    from PIL import Image
    from lowpoly import scn_textures as T
    n = max(2, min(int(a['threads']) // 2 * 2, min(w, h) // 4)); warp, weft = ([R.uniform(-1, 1) for _ in range(n)] for _ in 'ab'); slub = T._noise(R, w, h, n, n, 2); slow = T._noise(R, w, h, 3, 3, 2); tone = []
    for y in range(h):
        for x in range(w):
            u, v = (x + .5) * n / w, (y + .5) * n / h; i, j = int(u), int(v); up = (i + j) % 2; s, c = (v % 1, u % 1) if up else (u % 1, v % 1)            # s: along the thread on top, c: across it
            k = y * w + x; tone.append(.60 - .55 * (2 * c - 1) ** 4 - .26 * (2 * s - 1) ** 2 + .16 * a['uneven'] * (warp[i] if up else weft[j]) + .34 * (slub[k] - .5) + .16 * (slow[k] - .5))
    im = T._image(w, h, T._level(tone, .06, .92), T._ramp([T._mix(pal['cloth_dark'], (0, 0, 0), .3), pal['cloth_dark'], pal['cloth'], T._mix(pal['cloth'], (255, 250, 236), .35)]))
    return {'image': im, 'tint': Image.new('RGB', (w, h), (255, 0, 0)), 'height': None}

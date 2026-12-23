"""Pictures for furniture and small things that mat_object.py has not: rugs, banners and signs laid on once, hide, dressed and pitted stone, rope, coals, water, paper, an ornamented metal band.
Interface: scn_registry.py, 2. Needs Pillow. cls is None: none of them is judged by a class of mat_checks.py, only for its border.

ONCE.   rug, banner, sign_board are drawn whole and laid on whole (shapes rug, cloth with "fit", plate with "fit"). Their border is one colour all round, so they repeat without a line all the same.
        "aspect": the length over the breadth of what they lie on; the pattern is drawn for it, so a lozenge on a long rug is not a stretched one
NO SIGN BELONGS TO ANYBODY. Lozenges, bars, chevrons, stars of six or eight points used as fill, a mug, a key: no faith's emblem, no writing, not even something that looks like writing."""
import math

from lowpoly.materials import _sheet
from lowpoly.scn_registry import motif

TAU = math.tau
YARN = {'cloth': '#a39a88', 'cloth_dark': '#4d463c', 'accent': '#7a4a3e', 'accent_dark': '#35201b', 'third': '#b59a62', 'third_dark': '#54421f', 'warm': '#ac9470', 'cool': '#929a98'}


def _mask(w, h, draw, k=4):
    """shapes as 0..1 a pixel: draw(ImageDraw, put) with put(x, y) for x, y in 0..1"""
    from PIL import Image, ImageDraw
    im = Image.new('L', (w * k, h * k), 0); draw(ImageDraw.Draw(im), lambda x, y: (x * w * k, y * h * k)); return [v / 255.0 for v in im.resize((w, h), Image.BOX).tobytes()]


def _yarn(M, pal, a): return M.ramp(M._mix(pal[a + '_dark'], (0, 0, 0), .3), pal[a + '_dark'], pal[a], M._mix(pal[a], (255, 250, 236), .30))


def _woven_picture(w, h, R, pal, A, B, knots=1.0, worn=0.0):
    """three yarns in one cloth: the ground, where A the accent, where B the third. A and B are shares a pixel; the cloth's own knots over all"""
    M, S = _sheet(w, h, R); f, g, z = S.noise(w / 2.0, h / 3.0, 1), S.noise(6, None, 3, .6), S.grit(); T = [.60 + .30 * knots * (p - .5) + .14 * (q - .5) + .16 * (y - .5) for p, q, y in zip(f, g, z)]
    if worn > 0: k = S.noise(4, None, 4, .7); T = [t + .25 * worn * M._step(.5, .85, p) for t, p in zip(T, k)]
    L = [_yarn(M, pal, a) for a in ('cloth', 'accent', 'third')]; px = [M._mix(M._mix(L[0][i], L[1][i], a), L[2][i], b) for t, a, b in zip(T, A, B) for i in (int(255 * M._clip(t)),)]
    return {'image': M.image(w, h, M.drift(S, px, pal['warm'], pal['cool'], .12)), 'tint': M.masks(w, h, [(1 - a) * (1 - b) for a, b in zip(A, B)], [a * (1 - b) for a, b in zip(A, B)], B), 'height': M.grey(w, h, T)}


@motif('rug', 'a rug, whole: pattern 0 bordered plain, 1 lozenges in a row, 2 broad stripes with small teeth, 3 one medallion and corners, 4 loose lozenge lines on a pale ground', {'pattern': 1, 'aspect': 1.5, 'worn': .3}, size=(256, 256), tile_m=2.4, colours=YARN, tint=('fabric', 'accent', 'third'))
def _rug(w, h, R, pal, a):
    p, q = int(a['pattern']), 1.0 / max(.2, a['aspect']); X = lambda u: u * q                                                                      # a step along the breadth as long as one along the length
    def field(d, put, which):
        box = lambda x0, y0, x1, y1, v: d.polygon([put(x0, y0), put(x1, y0), put(x1, y1), put(x0, y1)], fill=v); loz = lambda x, y, r, v, k=1.0: d.polygon([put(x - r * q, y), put(x, y - r * k), put(x + r * q, y), put(x, y + r * k)], fill=v)
        def frame(e0, e1, v, inner=0): box(X(e0), e0, 1 - X(e0), 1 - e0, v); box(X(e1), e1, 1 - X(e1), 1 - e1, inner)
        def teeth(y, n, r, v, up=1):
            for i in range(n): x = (i + .5) / n; d.polygon([put(x - .5 / n, y), put(x + .5 / n, y), put(x, y + up * r)], fill=v)
        n = max(2, int(round(1 / q / .72)))
        if which == 'accent':
            if p == 0: frame(.05, .16, 255)
            elif p == 1:
                frame(.04, .145, 255); [loz(X(.17) + (1 - 2 * X(.17)) * (i + .5) / n, .5, .29, 255) or loz(X(.17) + (1 - 2 * X(.17)) * (i + .5) / n, .5, .20, 0) or loz(X(.17) + (1 - 2 * X(.17)) * (i + .5) / n, .5, .075, 255) for i in range(n)]
                for i in range(n + 1): [loz(X(.17) + (1 - 2 * X(.17)) * i / n, y, .085, 255) for y in (.27, .73) if 0 < i < n]
            elif p == 2:
                for x0, x1 in ((.06, .15), (.27, .36), (.46, .54), (.64, .73), (.85, .94)): d.polygon([put(x0, 0), put(x1, 0), put(x1, 1), put(x0, 1)], fill=255)
            elif p == 3: frame(.035, .15, 255); loz(.5, .5, .33, 255, 1.0); loz(.5, .5, .25, 0); loz(.5, .5, .19, 255); [d.polygon([put(x, y), put(x + sx * X(.24), y), put(x, y + sy * .24)], fill=255) for x, y, sx, sy in ((X(.19), .19, 1, 1), (1 - X(.19), .19, -1, 1), (X(.19), .81, 1, -1), (1 - X(.19), .81, -1, -1))]
            else:
                m = max(2, int(round(1.6 / q)))
                for i in range(-m, 2 * m):
                    for s in (1, -1): x = i / float(m); d.line([put(x, 0), put(x + s * q, 1)], fill=255, width=max(2, int(.020 * h * 4)))
                e = .022; [box(*b, 0) for b in ((0, 0, 1, e), (0, 1 - e, 1, 1), (0, 0, X(e), 1), (1 - X(e), 0, 1, 1))]                         # a plain selvage: the lines end before the edge
        else:
            if p in (0, 1, 3):
                frame(.075, .115, 255) if p != 1 else None
                if p == 1: e = .0925; [loz(X(e) + (1 - 2 * X(e)) * i / (3.0 * n), y, .032, 255) for i in range(3 * n + 1) for y in (e, 1 - e)]; [loz(x, e + (1 - 2 * e) * i / 6.0, .032, 255) for i in range(1, 6) for x in (X(e), 1 - X(e))]
                if p == 1: [loz(X(.17) + (1 - 2 * X(.17)) * (i + .5) / n, .5, .125, 255) or loz(X(.17) + (1 - 2 * X(.17)) * (i + .5) / n, .5, .075, 0) for i in range(n)]
                if p == 3: loz(.5, .5, .10, 255); [loz(.5 + s * X(.5), .5, .06, 255) for s in (1, -1)]
            elif p == 2:
                for x in (.21, .41, .59, .79): [d.polygon([put(x - .022, (i + .0) / 9), put(x + .022, (i + .5) / 9), put(x - .022, (i + 1.0) / 9)], fill=255) for i in range(9)]
    A, B = _mask(w, h, lambda d, put: field(d, put, 'accent')), _mask(w, h, lambda d, put: field(d, put, 'third')); return _woven_picture(w, h, R, pal, A, B, .9, a['worn'])


@motif('banner', 'a banner, whole, its edge plain: charge 0 bars, 1 chevrons, 2 halves, 3 a leaf, 4 a tower, 5 a sun of eight rays, 6 crossed blades', {'charge': 1, 'aspect': .5}, size=(128, 256), tile_m=.8, colours=YARN, tint=('fabric', 'accent', 'third'))
def _banner(w, h, R, pal, a):
    c, q = int(a['charge']), max(.1, a['aspect']); y0, r = .40, .40                                                                                 # the charge sits a little over the middle, where it is seen when the foot is torn; q: width over height
    def field(d, put, which):
        P = lambda L, v=255: d.polygon([put(.5 + x, y0 + y * q) for x, y in L], fill=v); sun = lambda n, a_, b_: P([((a_ if i % 2 == 0 else b_) * math.sin(i * math.pi / n), -(a_ if i % 2 == 0 else b_) * math.cos(i * math.pi / n)) for i in range(2 * n)])
        if which == 'third': d.polygon([put(0, 0), put(1, 0), put(1, 1), put(0, 1)], fill=255); d.polygon([put(.055, .055 * q), put(.945, .055 * q), put(.945, 1 - .055 * q), put(.055, 1 - .055 * q)], fill=0)
        elif c == 0: [d.polygon([put(0, y), put(1, y), put(1, y + .11), put(0, y + .11)], fill=255) for y in (.18, .42, .66)]
        elif c == 1: [d.polygon([put(0, y + .5 * q), put(.5, y), put(1, y + .5 * q), put(1, y + .5 * q + .10), put(.5, y + .10), put(0, y + .5 * q + .10)], fill=255) for y in (.05, .28, .51)]
        elif c == 2: d.polygon([put(.5, 0), put(1, 0), put(1, 1), put(.5, 1)], fill=255)
        elif c == 3: P([(0, -r), (.16, -.24), (.27, -.02), (.22, .17), (.04, .27), (.04, .42), (-.04, .42), (-.04, .27), (-.22, .17), (-.27, -.02), (-.16, -.24)]); [d.line([put(.5, y0 + (y + .13) * q), put(.5 + s * .17, y0 + (y - .02) * q)], fill=0, width=9) for s in (1, -1) for y in (-.12, .0, .12)]; d.line([put(.5, y0 - .30 * q), put(.5, y0 + .25 * q)], fill=0, width=9)
        elif c == 4: P([(-.24, .36), (-.24, -.12), (-.31, -.12), (-.31, -.36), (-.19, -.36), (-.19, -.25), (-.06, -.25), (-.06, -.36), (.06, -.36), (.06, -.25), (.19, -.25), (.19, -.36), (.31, -.36), (.31, -.12), (.24, -.12), (.24, .36)]); P([(-.07, .36), (-.07, .12), (0, .04), (.07, .12), (.07, .36)], 0)
        elif c == 5: sun(8, .37, .20); P([(.13 * math.cos(i * TAU / 16), .13 * math.sin(i * TAU / 16)) for i in range(16)], 0); P([(.085 * math.cos(i * TAU / 16), .085 * math.sin(i * TAU / 16)) for i in range(16)])
        else:
            for s in (1, -1): f = lambda L: P([(s * (x * .78 + y * .62), y * .78 - x * .62) for x, y in L]); f([(0, -.50), (.045, -.42), (.045, .20), (-.045, .20), (-.045, -.42)]); f([(-.15, .20), (.15, .20), (.15, .26), (-.15, .26)]); f([(-.03, .26), (.03, .26), (.03, .42), (-.03, .42)])
    A, B = _mask(w, h, lambda d, put: field(d, put, 'accent')), _mask(w, h, lambda d, put: field(d, put, 'third')); return _woven_picture(w, h, R, pal, A, B, .5, .5)


@motif('sign_board', 'a painted board, whole: picture 0 a mug, 1 a bed, 2 an anvil, 3 a loaf, 4 a boot, 5 a key, 6 a flask, 7 a fish, 8 none', {'picture': 0, 'aspect': 1.3, 'worn': .2}, size=(128, 128), tile_m=.7, colours={'paint': '#6e6a52', 'paint_dark': '#2c2a20', 'mark': '#c9b685', 'mark_dark': '#6e5c36', 'wood': '#7a6448', 'wood_dark': '#33261a', 'warm': '#9a7444', 'cool': '#78806c'}, tint=('paint', 'mark'))
def _sign(w, h, R, pal, a):
    c, q = int(a['picture']), max(.2, a['aspect']); f = min(1.0, q) * .92
    PIC = {0: [[(-.24, -.26), (.16, -.26), (.19, .32), (-.27, .32)], [(.15, -.16), (.34, -.12), (.34, .16), (.17, .22), (.17, .12), (.25, .09), (.25, -.05), (.15, -.07)], [(-.29, -.28), (-.24, -.39), (-.10, -.36), (.02, -.42), (.12, -.36), (.21, -.38), (.22, -.24), (-.26, -.22)]],
           1: [[(-.42, -.26), (-.34, -.26), (-.34, .02), (.42, .02), (.42, .30), (.34, .30), (.34, .18), (-.34, .18), (-.34, .30), (-.42, .30)], [(-.31, -.12), (-.12, -.12), (-.10, -.02), (-.31, -.02)]], 2: [[(-.42, -.20), (.20, -.24), (.42, -.10), (.16, -.02), (.08, .10), (.24, .28), (-.24, .28), (-.10, .10), (-.16, .0), (-.30, -.04)]],
           3: [[(-.38, .10), (-.34, -.10), (-.18, -.22), (.18, -.22), (.34, -.10), (.38, .10), (.30, .20), (-.30, .20)]], 4: [[(-.16, -.36), (.12, -.36), (.12, .06), (.34, .16), (.36, .32), (-.18, .32)]],
           5: [[(-.06 + .17 * math.cos(i * TAU / 12) - .22, .17 * math.sin(i * TAU / 12)) for i in range(12)], [(-.14, -.045), (.40, -.045), (.40, .20), (.31, .20), (.31, .10), (.25, .10), (.25, .17), (.17, .17), (.17, .045), (-.14, .045)]], 6: [[(-.08, -.36), (.08, -.36), (.08, -.12), (.28, .22), (.22, .34), (-.22, .34), (-.28, .22), (-.08, -.12)]],
           7: [[(-.40, .0), (-.22, -.15), (.02, -.17), (.22, -.03), (.40, -.18), (.36, .0), (.40, .18), (.22, .03), (.02, .17), (-.22, .15)]], 8: []}[c]
    HOLE = {3: [[(x, -.18), (x + .05, -.18), (x - .03, .08), (x - .08, .08)] for x in (-.17, .02, .21)], 5: [[(-.28 + .075 * math.cos(i * TAU / 10), .075 * math.sin(i * TAU / 10)) for i in range(10)]], 7: [[(-.28 + .03 * math.cos(i * TAU / 8), -.03 + .03 * math.sin(i * TAU / 8)) for i in range(8)]]}.get(c, [])
    P = _mask(w, h, lambda d, put: [d.polygon([put(.5 + x * f / q, .5 + y * f) for x, y in L], fill=v) for K, v in ((PIC, 255), (HOLE, 0)) for L in K]); e = .06
    E = _mask(w, h, lambda d, put: (d.rectangle((*put(0, 0), *put(1, 1)), fill=255), d.rectangle((*put(e / q, e), *put(1 - e / q, 1 - e)), fill=0)))
    M, S = _sheet(w, h, R); g, b, z, k = S.noise(4, h / 2.0, 2, .7), S.noise(w / 9.0, h / 5.0, 3, .7), S.grit(), S.noise(5, 9, 4, .72); T = [.56 + .22 * (p - .5) + .14 * (r - .5) + .10 * (y - .5) for p, r, y in zip(g, b, z)]
    bare = [M._step(1.05 - .55 * a['worn'], 1.10 - .55 * a['worn'], .5 + (p - .5) * 1.2 + .30 * r) for p, r in zip(k, E)]; ed = [max(r, x) for r, x in zip([0.0] * len(E), E)]; tone = lambda n: M.tones(pal[n], pal[n + '_dark'], None, .5)
    px = M.lay(M.lay(M.lay(M.coat(T, tone('paint')), P, M.coat([t + .06 for t in T], tone('mark'))), ed, M.coat([t - .05 for t in T], tone('mark'))), bare, M.coat([t - .05 for t in T], tone('wood')))
    return {'image': M.image(w, h, M.drift(S, px, pal['warm'], pal['cool'], .12)), 'tint': M.masks(w, h, [(1 - max(p, r)) * (1 - x) for p, r, x in zip(P, ed, bare)], [max(p, r) * (1 - x) for p, r, x in zip(P, ed, bare)]), 'height': M.grey(w, h, T)}


# ------------------------------------------------------------------ stone for furniture
STONE = {'stone': '#8c8a84', 'stone_dark': '#45443f', 'stone_light': '#b9b6ac', 'warm': '#94806a', 'cool': '#7c8489'}


@motif('dressed_stone', 'a smooth block: grey, specks, a few chisel strokes; polish 0 to 1: how even', {'polish': .4, 'cracks': .3}, size=(256, 256), tile_m=1.25, colours=STONE, tint=('stone',))
def _dressed(w, h, R, pal, a):
    M, S = _sheet(w, h, R); s = 1 - .7 * a['polish']; f, g, z, p = S.noise(5, None, 4, .62), S.noise(w / 7, None, 2), S.grit(), S.noise(w / 2.2, None, 1); c = S.cracks(9 * a['cracks'], w * .30, .8, .5, .5); tool = S.cracks(150 * s, w * .035, .9, .05, 0)
    T = [.55 + .22 * (q - .5) + .22 * s * (r - .5) + .16 * (y - .5) + .10 * M._step(.74, .86, v) - .14 * M._step(.26, .16, v) - .45 * k - .10 * t for q, r, y, v, k, t in zip(f, g, z, p, c, tool)]; px = M.coat(T, M.tones(pal['stone'], pal['stone_dark'], pal['stone_light'], .5))
    return {'image': M.image(w, h, M.even(S, M.drift(S, px, pal['warm'], pal['cool'], .16), w / 5.0, .6)), 'tint': M.masks(w, h, 1.0), 'height': M.grey(w, h, T)}


@motif('travertine', 'pale stone in faint beds, long pits filled with shadow', {'pits': 1}, size=(256, 256), tile_m=1.25, colours={'stone': '#bdac90', 'stone_dark': '#6f5f47', 'stone_light': '#ddd0b8', 'warm': '#c49c6c', 'cool': '#aeab9c'}, tint=('stone',))
def _travertine(w, h, R, pal, a):
    M, S = _sheet(w, h, R); bed, f, g, z = S.noise(2, h / 9.0, 3, .6), S.noise(w / 9.0, h / 2.4, 2, .6), S.noise(6, None, 3, .6), S.grit(); T = [.62 + .17 * (p - .5) + .10 * (r - .5) + .07 * (y - .5) - .15 * a['pits'] * M._step(.70, .82, q) * M._step(.40, .62, p) for p, q, r, y in zip(bed, f, g, z)]
    px = M.coat(T, M.tones(pal['stone'], pal['stone_dark'], pal['stone_light'], .35)); return {'image': M.image(w, h, M.even(S, M.drift(S, px, pal['warm'], pal['cool'], .16), w / 5.0, .6)), 'tint': M.masks(w, h, 1.0), 'height': M.grey(w, h, T)}


# ------------------------------------------------------------------ hide, rope, paper
@motif('hide', 'fur or a hairy hide: short strands all one way, darker and paler patches', {'long': 1, 'patches': .5}, size=(128, 128), tile_m=.6, colours={'fur': '#7a6248', 'fur_dark': '#2e2318', 'fur_light': '#b09a78', 'warm': '#8e6238', 'cool': '#6c6a62'}, tint=('fabric',), grain='v')
def _hide(w, h, R, pal, a):
    M, S = _sheet(w, h, R); k = S.noise(3, None, 3, .6); H = [.30 + .4 * (p - .5) for p in S.noise(w / 5, None, 2)]; L = M.ramp(M._mix(pal['fur_dark'], (0, 0, 0), .3), pal['fur_dark'], pal['fur'], pal['fur_light']); A = M.Art(S, M.coat(H, L), H); q = w / 128.0; lay = S.noise(3, None, 1)
    for m, lo, hi in ((900, .34, .48), (1000, .42, .58), (620, .50, .70)):
        def hair(R, lo=lo, hi=hi):
            x, y, n, b = R.random() * w, R.random() * h, R.uniform(8, 15) * q * a['long'], math.pi / 2 + .5 * (lay[int(R.random() * S.n)] - .5) + R.uniform(-.14, .14); t = R.uniform(lo, hi) + a['patches'] * .5 * (k[int(y) % h * w + int(x) % w] - .5); P = M.blade(M.ident, b, n, 1.5 * q, R.uniform(-.22, .22)); c = L[int(255 * M._clip(t))]
            return n, x, y, lambda A, at: A.poly([at(*p) for p in P], c, t)
        S.scatter(A, m, hair)
    px, H = A.done(40); return {'image': M.image(w, h, M.even(S, M.drift(S, px, pal['warm'], pal['cool'], .16), w / 4.0, .7)), 'tint': M.masks(w, h, 1.0), 'height': M.grey(w, h, H)}


@motif('rope', 'laid rope: strands slanting across, for cords and lashings', {'strands': 8}, size=(64, 64), tile_m=.24, colours={'rope': '#a08c64', 'rope_dark': '#43361f', 'rope_light': '#cdbb92', 'warm': '#a88448', 'cool': '#8f8c7a'}, tint=('rope',), grain='u')
def _rope(w, h, R, pal, a):
    M, S = _sheet(w, h, R); n = max(2, int(a['strands'])); K = [R.uniform(-.06, .06) for _ in range(n)]; z = S.grit(); T = []
    for j in range(S.n): u = ((j % w + .5) / w + .5 * (j // w + .5) / h * 2) * n; e = abs(2 * (u % 1) - 1); T.append(.66 + K[int(u) % n] - .50 * e ** 2.4 + .20 * (z[j] - .5) + .07 * math.sin(TAU * 3 * (u + 2 * (j // w) * n / float(h))))
    px = M.coat(T, M.tones(pal['rope'], pal['rope_dark'], pal['rope_light'], .4)); return {'image': M.image(w, h, M.drift(S, px, pal['warm'], pal['cool'], .12)), 'tint': M.masks(w, h, 1.0), 'height': M.grey(w, h, T)}


@motif('paper', 'thick paper or parchment: fibres, a few brown stains; lit 0 to 1: with a flame behind it', {'stains': .4, 'lit': 0}, size=(128, 128), tile_m=.6, colours={'paper': '#cdbf9c', 'paper_dark': '#86744e', 'paper_light': '#ece2c6', 'warm': '#d09a50', 'cool': '#b4b298'}, tint=('paper',))
def _paper(w, h, R, pal, a):
    M, S = _sheet(w, h, R); f, g, z, st = S.noise(w / 4, None, 2), S.noise(5, None, 3, .6), S.grit(), S.noise(4, None, 4, .7); c = S.cracks(40, w * .06, .5, .3, 0); T = [.60 + .12 * (p - .5) + .14 * (q - .5) + .08 * (y - .5) + .10 * k + .14 * a['lit'] for p, q, y, k in zip(f, g, z, c)]; px = M.coat(T, M.tones(pal['paper'], pal['paper_dark'], pal['paper_light'], .3))
    px = M.lay(px, [.5 * a['stains'] * M._step(.56, .70, p) * (1 - M._step(.70, .80, p) * .5) for p in st], M.shifted([pal['paper_dark']], pal['warm'], .4)[0]); return {'image': M.image(w, h, M.drift(S, px, pal['warm'], pal['cool'], .12 + .3 * a['lit'])), 'tint': M.masks(w, h, 1.0), 'height': M.grey(w, h, T)}


# ------------------------------------------------------------------ fire and water
@motif('embers', 'coals in a brazier: black lumps, orange light between them; hot 0 to 1', {'hot': .7}, size=(128, 128), tile_m=.6, colours={'coal': '#3a3330', 'coal_dark': '#120d0b', 'coal_light': '#7c706a', 'glow': '#e07a24', 'glow_light': '#ffd070', 'warm': '#7a4a34', 'cool': '#4a4a50'})
def _embers(w, h, R, pal, a):
    M, S = _sheet(w, h, R); P = S.pack(9.0 * w / 128, 4.5 * w / 128, 1.0); D, I, X, Y = S.cells(P, .8, 6, .5); f, g, z = S.noise(w / 9, None, 3, .7), S.noise(5, None, 3, .7), S.grit(); K = [R.uniform(-.12, .12) for _ in P]; T = [.42 + K[i] + .3 * (p - .5) + .14 * (y - .5) + .05 * min(d, 3) for d, i, p, y in zip(D, I, f, z)]; px = M.coat(T, M.tones(pal['coal'], pal['coal_dark'], pal['coal_light']))
    hot = [M._clip(a['hot'] * (1.25 * M._step(2.4, .1, d) + .7 * M._step(.62, .82, p)) * (2.6 * M._step(.40, .75, q))) for d, p, q in zip(D, f, g)]; px = M.lay(px, hot, [M._mix(pal['glow'], pal['glow_light'], M._step(.5, 1, k)) for k in hot]); return {'image': M.image(w, h, px), 'height': M.grey(w, h, T)}


@motif('still_water', 'water in a basin, painted opaque: dark, with a few pale rings and streaks', {'rings': 5}, size=(128, 128), tile_m=1.2, colours={'water': '#4c6a6c', 'water_dark': '#22383c', 'water_light': '#a9c2be', 'warm': '#6a7458', 'cool': '#4a6a80'}, tint=('water',))
def _still(w, h, R, pal, a):
    M, S = _sheet(w, h, R); f, g = S.noise(4, None, 3, .6), S.noise(9, 14, 3, .6); C = [(R.random() * w, R.random() * h, R.uniform(8, 20) * w / 128) for _ in range(int(a['rings']))]; T = []
    for j in range(S.n):
        x, y = j % w, j // w; t = .44 + .34 * (f[j] - .5) + .22 * M._step(.62, .74, g[j])
        for u, v, r in C: d = math.hypot((x - u + w / 2) % w - w / 2, (y - v + h / 2) % h - h / 2); t += .20 * sum(M._step(1.6, .2, abs(d - r * k)) for k in (1, .55))
        T.append(t)
    px = M.coat(T, M.tones(pal['water'], pal['water_dark'], pal['water_light'])); return {'image': M.image(w, h, M.drift(S, px, pal['warm'], pal['cool'], .2)), 'tint': M.masks(w, h, 1.0), 'height': M.grey(w, h, T)}


# ------------------------------------------------------------------ ornament that covers a face
@motif('metal_band', 'a strip of metal with a raised pattern, for the rim of a slab, a shield, a chest: pattern 0 angular key, 1 chevrons, 2 rivets, 3 a wave of leaves', {'pattern': 0, 'worn': .4}, size=(128, 32), tile_m=.5, colours={'metal': '#94763c', 'metal_dark': '#3a2c18', 'metal_light': '#d8bd7a', 'warm': '#9c7038', 'cool': '#7c7c58'}, tint=('metal',), grain='u')
def _band(w, h, R, pal, a):
    p = int(a['pattern'])
    def field(d, put):
        l = lambda L, k=.10: d.line([put(*q) for q in L], fill=255, width=int(k * h * 4)); l([(0, .07), (1, .07)], .12); l([(0, .93), (1, .93)], .12); n = 4
        for i in range(n):
            x = i / float(n); s = 1.0 / n
            if p == 0: l([(x, .78), (x + .12 * s, .78), (x + .12 * s, .24), (x + .82 * s, .24), (x + .82 * s, .62), (x + .44 * s, .62), (x + .44 * s, .44)]); l([(x + .12 * s, .78), (x + s, .78)])
            elif p == 1: l([(x, .78), (x + .5 * s, .22), (x + s, .78)], .13); l([(x + .28 * s, .80), (x + .5 * s, .56), (x + .72 * s, .80)], .08)
            elif p == 2: c = put(x + .5 * s, .5); r = .17 * h * 4; d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=255)
            else: l([(x + s * k / 8.0, .5 + .16 * math.sin(TAU * k / 8.0)) for k in range(9)], .07); d.polygon([put(x + u * s, v) for u, v in ((.20, .66), (.30, .30), (.44, .22), (.36, .56))], fill=255); d.polygon([put(x + u * s, v) for u, v in ((.70, .34), (.80, .70), (.94, .78), (.86, .44))], fill=255)
    A = _mask(w, h, field); M, S = _sheet(w, h, R); f, g, z = S.noise(3, 1, 2, .5), S.noise(w / 9, None, 3, .7), S.grit(); T = [.34 + .30 * m + .22 * (q - .5) + .16 * (r - .5) + .10 * (y - .5) for m, q, r, y in zip(A, f, g, z)]; T = S.crisp(T, 1.5, .5)
    px = M.coat(T, M.ramp(M._mix(pal['metal_dark'], (0, 0, 0), .5), pal['metal_dark'], pal['metal'], pal['metal_light'])); return {'image': M.image(w, h, M.drift(S, px, pal['warm'], pal['cool'], .12)), 'tint': M.masks(w, h, 1.0), 'height': M.grey(w, h, T)}


@motif('damask', 'velvet or silk with a large pattern in its own colour: leaves round a pointed oval', {'depth': .5}, size=(256, 256), tile_m=.8, colours={'cloth': '#8c8378', 'cloth_dark': '#3a342f', 'warm': '#94806a', 'cool': '#7e8488'}, tint=('fabric',))
def _damask(w, h, R, pal, a):
    def field(d, put):
        for ox, oy in ((0, 0), (.5, .5), (1, 0), (0, 1), (1, 1), (.5, -.5), (-.5, .5), (1.5, .5), (.5, 1.5)):
            P = lambda L, v: [d.polygon([put(ox + s * x, oy + y) for x, y in L], fill=v) for s in (1, -1)]
            P([(0, -.34), (.10, -.22), (.17, -.06), (.15, .08), (.07, .20), (0, .26)], 255); P([(0, -.28), (.075, -.19), (.125, -.06), (.11, .06), (.05, .15), (0, .20)], 0); P([(0, -.17), (.05, -.06), (.03, .05), (0, .10)], 255)
            P([(.02, .27), (.13, .20), (.22, .24), (.27, .16), (.23, .33), (.12, .31)], 255); P([(.02, .33), (.10, .36), (.13, .44), (.05, .41)], 255); P([(.19, -.02), (.25, -.10), (.24, -.20), (.31, -.08), (.27, .03), (.20, .06)], 255); P([(.01, -.36), (.07, -.42), (.06, -.34)], 255)
    A = _mask(w, h, field); M, S = _sheet(w, h, R); k, f, z = S.noise(6, None, 3, .6), S.noise(w / 2.5, None, 1), S.grit(); T = [.44 + .30 * a['depth'] * (2 * m - 1) + .24 * (p - .5) + .14 * (q - .5) + .08 * (y - .5) for m, p, q, y in zip(A, k, f, z)]
    px = M.coat(T, M.ramp(M._mix(pal['cloth_dark'], (0, 0, 0), .35), pal['cloth_dark'], pal['cloth'], M._mix(pal['cloth'], (255, 250, 236), .35))); return {'image': M.image(w, h, M.even(S, M.drift(S, px, pal['warm'], pal['cool'], .10), w / 5.0, .6)), 'tint': M.masks(w, h, 1.0), 'height': M.grey(w, h, T)}


@motif('pierced_metal', 'sheet metal with small stars and dots cut through and light behind them: the sides of a lantern', {'stars': 3, 'lit': 1}, size=(128, 128), tile_m=.24, colours={'metal': '#96783e', 'metal_dark': '#33260f', 'metal_light': '#d2b670', 'glow': '#ffcf7a', 'warm': '#a87838', 'cool': '#80805a'}, tint=('metal',))
def _pierced(w, h, R, pal, a):
    n = max(1, int(a['stars']))
    def field(d, put):
        for i in range(-1, n + 1):
            for j in range(-1, n + 1):
                x, y = (i + .5) / n, (j + .5) / n; r = .34 / n; d.polygon([put(x + (r if k % 2 == 0 else r * .52) * math.cos(k * TAU / 16), y + (r if k % 2 == 0 else r * .52) * math.sin(k * TAU / 16)) for k in range(16)], fill=255)
                c = put(i / float(n), j / float(n)); e = .07 / n * w * 4; d.ellipse((c[0] - e, c[1] - e, c[0] + e, c[1] + e), fill=255)
    A = _mask(w, h, field); M, S = _sheet(w, h, R); g, f, z = S.noise(3, None, 2), S.noise(w / 8, None, 3, .7), S.grit(); T = [.5 + .3 * (p - .5) + .2 * (q - .5) + .1 * (y - .5) for p, q, y in zip(g, f, z)]; px = M.coat(T, M.ramp(M._mix(pal['metal_dark'], (0, 0, 0), .5), pal['metal_dark'], pal['metal'], pal['metal_light'])); hole = M._mix((16, 12, 8), pal['glow'], a['lit'])
    return {'image': M.image(w, h, M.lay(M.drift(S, px, pal['warm'], pal['cool'], .12), A, hole)), 'tint': M.masks(w, h, [1 - m for m in A]), 'height': M.grey(w, h, T)}


@motif('flame', 'a painted flame for a candle or a torch seen from far: pale in its middle, orange at foot and tip. Where the game has effects, use the "light" mark instead', {}, size=(32, 64), tile_m=.1, colours={'glow': '#e8862c', 'glow_light': '#fff0b8', 'glow_dark': '#a8441c'})
def _flame(w, h, R, pal, a):
    M, S = _sheet(w, h, R); z = S.grit(); T = [M._clip(1 - abs((j // w + .5) / h - .62) * 2.0 - .9 * abs((j % w + .5) / w - .5) + .10 * (z[j] - .5)) * (1 - (2 * (j % w + .5) / w - 1) ** 6) * M._clip(1 - ((2 * (j // w + .5) / h - 1) / .96) ** 8) for j in range(S.n)]; return {'image': M.image(w, h, M.coat(T, M.ramp(pal['glow_dark'], pal['glow'], pal['glow_light'], pal['glow_light']))), 'height': M.grey(w, h, T)}

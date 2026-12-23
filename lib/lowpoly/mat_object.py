"""Surfaces of things one stands beside: finished wood, cloth, leather, metal, clay, glass, bone, wicker. Interface: scn_registry.py, 2. Needs Pillow.

  wood      256 px = 1.25 m (205 px a metre), grain along u, so a leg or rail takes a slice of it. Same size and scale for all: swap one for another in a texture set
  cloth     128 px = 0.5 m or 256 = 1 m (256 px a metre): the thread is as thick on a sofa as on a chair
  metal, clay, bone, glass   128 px = 0.5 m
TINT. Slots keep their name from picture to picture, so that a colour chosen once lasts when the material is swapped: "fabric" for all that covers a cushion, leather too ("accent": the
second colour of stripe and check), "wood" for every wood, "metal", "clay", "glass", "bone", "wicker". For a neutral cloth to tint, leave the colours as they are and give the slot a colour.
No light from a side, but metal carries soft bands of light and dark along u, as an engine without reflections needs them to read as metal."""
import math

from lowpoly.materials import _own, _sheet, tiling

# ------------------------------------------------------------------ finished wood
def _wood(name, about, params, colours, **k): return tiling(name, about, dict({'staves': 4, 'rings': 5, 'pores': .5, 'knots': 0, 'worn': .15}, **params), colours, 'finish', tint=('wood',), size=(256, 256), tile_m=1.25, grain='u', **k)


def _grain(w, h, R, pal, a, paint=0.0):
    """boards glued side by side, each sawn from another place in the log: arcs of the year rings, dark on one side and fading on the other, pores in short dashes"""
    M, S = _sheet(w, h, R); n = max(1, int(a['staves'])); K = _own(R, n, .07, 0); H = h / float(n); bow, wave, f, g, z = S.noise(2, n, 2, .5), S.noise(5, 3 * n, 2, .5), S.noise(w / 26.0, h / 1.2, 2, .8), S.noise(w / 9.0, h / 1.1, 1), S.grit(); slow = S.noise(3, n * 2, 3, .6); C = [(R.uniform(-.4, .4), R.uniform(.7, 1.4), R.randrange(w), R.uniform(.5, 1.5)) for _ in range(n)]
    Q = [(R.randrange(n), R.random() * w, R.uniform(.25, .75), R.uniform(2.2, 3.6) * h / 256.0) for _ in range(int(a['knots']))]; T = []
    for y in range(h):
        i = min(n - 1, int((y + .5) / H)); v = (y + .5) / H - i; e = min(v, 1 - v) * H; c0, dens, ox, arch = C[i]; near = [(x0, (v - v0) * H, r) for b, x0, v0, r in Q if b == i]
        for x in range(w):
            j = y * w + (x + ox) % w; dip = 0.0; dark = 0.0
            for x0, dy, r in near: dx = (x - x0 + w / 2.0) % w - w / 2.0; q = math.hypot(dx * .34, dy) / r; dip += (1 if dy > 0 else -1) * 1.1 / (1 + (q * .55) ** 2); dark = max(dark, M._step(1.25, .7, q) * .75 + .22 * M._step(.45, 0, abs(q - 1.7)))
            u = v - .5 - c0; ring = a['rings'] * dens * (math.sqrt(u * u + .012) * 2.0 + arch * .55 * (bow[j] - .5) + .16 * (wave[j] - .5)) + dip; p = ring % 1; late = p ** 2.2 * M._step(1.0, .90, p)                      # the ring darkens slowly and ends sharply
            po = M._step(.66, .80, f[j]) * M._step(.35, .65, g[j]) * (.55 + .8 * late)
            T.append(.62 + K[i][0] + (.24 * (.36 - late) + .10 * (f[j] - .5)) * (1 - .55 * paint) - .34 * a['pores'] * po * (1 - .4 * paint) + .14 * (slow[y * w + x] - .5) + .05 * (z[j] - .5) - dark * (1 - .6 * paint) - .16 * M._step(1.1, .1, e))
    return M, S, T, K


def _finished(w, h, R, pal, a):
    M, S, T, K = _grain(w, h, R, pal, a); L = M.tones(pal['finish'], pal['finish_dark'], pal['finish_light'], .4); px = M.coat(T, L); wear = S.noise(w / 40.0, h / 9.0, 3, .7); v = a['worn']; k = [.5 * v * M._step(.55, .8, p) for p in wear]; px = M.lay(px, k, M._mix(pal['finish_light'], (150, 140, 122), .4)); sc = S.cracks(26 * v, w * .10, .5, .12, 0); px = M.lay(px, [.35 * c for c in sc], pal['finish_light'])
    return {'image': M.image(w, h, M.even(S, M.drift(S, px, pal['warm'], pal['cool'], .10), w / 6.0, .6)), 'tint': M.masks(w, h, 1.0), 'height': M.grey(w, h, T)}


@_wood('wood_walnut', 'walnut, oiled: dark brown, wavy rings, fine pores', {'rings': 5, 'pores': .5}, {'finish': '#6b4a33', 'finish_dark': '#33211a', 'finish_light': '#94704f', 'warm': '#80502e', 'cool': '#5c5048'})
def _walnut(w, h, R, pal, a): return _finished(w, h, R, pal, a)


@_wood('wood_oak', 'oak: straw brown, strong rings, long open pores', {'rings': 6, 'pores': 1}, {'finish': '#927a59', 'finish_dark': '#574430', 'finish_light': '#bba380', 'warm': '#97744c', 'cool': '#857f69'})
def _oak(w, h, R, pal, a): return _finished(w, h, R, pal, a)


@_wood('wood_ash', 'ash: pale, wide arcs with dark lines of pores', {'rings': 4, 'pores': .9}, {'finish': '#bda581', 'finish_dark': '#82694a', 'finish_light': '#dccaa8', 'warm': '#c09a66', 'cool': '#aca68e'})
def _ash(w, h, R, pal, a): return _finished(w, h, R, pal, a)


@_wood('wood_pine', 'pine: honey yellow, orange rings, knots', {'rings': 6, 'pores': .1, 'knots': 5}, {'finish': '#a98c63', 'finish_dark': '#6b4b2d', 'finish_light': '#cbb48b', 'warm': '#ac8350', 'cool': '#9c9170'})
def _pine(w, h, R, pal, a): return _finished(w, h, R, pal, a)


@_wood('wood_dark', 'stained nearly black, a brown glow in the grain, worn paler', {'rings': 5, 'pores': .6, 'worn': .3}, {'finish': '#46362c', 'finish_dark': '#1d1613', 'finish_light': '#70594a', 'warm': '#5a3826', 'cool': '#40403e'})
def _dark(w, h, R, pal, a): return _finished(w, h, R, pal, a)


@_wood('wood_painted', 'painted wood: the grain shows through, brush marks; worn 0 to 1: chipped to the bare wood at the joints', {'worn': .22, 'pores': .4}, {'paint': '#c4bfb0', 'paint_dark': '#8b8677', 'paint_light': '#e4e0d2', 'finish': '#8a6a48', 'finish_dark': '#46321f', 'finish_light': '#b4926a', 'warm': '#c8b48c', 'cool': '#b4bcb8'})
def _painted(w, h, R, pal, a):
    M, S, T, K = _grain(w, h, R, pal, a, 1.0); H = h / float(max(1, int(a['staves']))); b = S.noise(w / 30.0, h / 1.6, 2, .7); f, e1 = S.noise(w / 16.0, h / 6.0, 4, .75), S.noise(4, 5, 3, .6); v = a['worn']; bare = [min(1.0, 12 * v) * M._step(1.06 - .5 * v, 1.09 - .5 * v, p + .24 * (q - .5) + .17 * M._step(5, 0, min((j // w + .5) % H, H - (j // w + .5) % H))) for j, (p, q) in enumerate(zip(f, e1))]; edge = S.smooth(bare, 2)
    P = M.coat([t + .16 * (q - .5) - .04 for t, q in zip(T, b)], M.ramp(M._mix(pal['paint_dark'], (20, 16, 12), .5), pal['paint_dark'], pal['paint'], pal['paint_light'])); B = M.coat([t - .12 - .35 * max(0, k - q) for t, k, q in zip(T, bare, edge)], M.tones(pal['finish'], pal['finish_dark'], pal['finish_light'])); px = M.lay(P, [.6 * max(0, q - k) for k, q in zip(bare, edge)], pal['paint_light']); px = M.lay(px, bare, B)
    return {'image': M.image(w, h, M.even(S, M.drift(S, px, pal['warm'], pal['cool'], .08), w / 6.0, .6)), 'tint': M.masks(w, h, [1 - k for k in bare]), 'height': M.grey(w, h, [t - .2 * k for t, k in zip(T, bare)])}


# ------------------------------------------------------------------ cloth
CLOTH = {'cloth': '#a39a88', 'cloth_dark': '#4d463c', 'warm': '#ac9470', 'cool': '#929a98'}


def _woven(M, S, a, over):
    """tones of a weave; over(i, j): is the upright thread on top there. (tones, is it the upright one, thread across, thread up)"""
    w, h, R = S.w, S.h, S.R; n = max(4, min(int(a['threads']) // 4 * 4, min(w, h) // 3)); own = [[R.uniform(-1, 1) for _ in range(n)] for _ in 'ab']; slub, slow, z = S.noise(n, None, 2), S.noise(3, None, 2), S.grit(); T, I = [], []
    for j in range(S.n):
        u, v = (j % w + .5) * n / w, (j // w + .5) * n / h; i, k = int(u), int(v); up = over(i, k); s, c = (v, u % 1) if up else (u, v % 1); q = i if up else k; m = k if up else i; run = 1
        first = (over(i, (k - 1) % n) if up else not over((i - 1) % n, k)); last = (over(i, (k + 1) % n) if up else not over((i + 1) % n, k)); f = s % 1; sink = (0 if first else (1 - f) ** 3) + (0 if last else f ** 3)          # a thread dives where the next one comes up
        T.append(.62 - .52 * (2 * c - 1) ** 4 - .34 * sink + .16 * a['uneven'] * own[0 if up else 1][q] + .30 * (slub[j] - .5) + .16 * (slow[j] - .5) + .08 * (z[j] - .5)); I.append((up, i, k))
    return T, I, n


def _cloth_ramp(M, pal, a='cloth', b='cloth_dark'): return M.ramp(M._mix(pal[b], (0, 0, 0), .3), pal[b], pal[a], M._mix(pal[a], (255, 250, 236), .35))


@tiling('basket_weave', 'heavy cloth, two threads over two', {'threads': 32, 'uneven': .6}, CLOTH, 'cloth', tint=('fabric',), size=(128, 128), tile_m=.5)
def _basket(w, h, R, pal, a):
    M, S = _sheet(w, h, R); T, _, _ = _woven(M, S, a, lambda i, j: (i // 2 + j // 2) % 2 == 0); return {'image': M.image(w, h, M.drift(S, M.coat(M._level(T, .32, .82), _cloth_ramp(M, pal)), pal['warm'], pal['cool'], .12)), 'tint': M.masks(w, h, 1.0), 'height': M.grey(w, h, T)}


@tiling('linen', 'fine cloth: threads too thin to count, slubs both ways', {'slubs': .6}, dict(CLOTH, cloth='#b0a78f', cloth_dark='#6e6550'), 'cloth', tint=('fabric',), size=(128, 128), tile_m=.5)
def _linen(w, h, R, pal, a):
    M, S = _sheet(w, h, R); p, q, z, s, u, v = S.noise(w / 1.05, h / 12.0, 2, .8), S.noise(w / 12.0, h / 1.05, 2, .8), S.grit(), S.noise(3, None, 3, .6), S.noise(w / 14.0, h / 1.05, 1), S.noise(w / 1.05, h / 14.0, 1); k = a['slubs']; T = [.60 + .19 * (a1 - .5) + .19 * (b - .5) + .13 * (c - .5) + .08 * (d - .5) + .10 * k * (M._step(.82, .95, e) + M._step(.82, .95, f)) + .07 * ((i % w + i // w) % 2 - .5) for i, (a1, b, c, d, e, f) in enumerate(zip(p, q, z, s, u, v))]
    return {'image': M.image(w, h, M.drift(S, M.coat(T, _cloth_ramp(M, pal)), pal['warm'], pal['cool'], .12)), 'tint': M.masks(w, h, 1.0), 'height': M.grey(w, h, T)}


@tiling('velvet', 'velvet: deep and soft, the pile pressed this way and that; crushed 0 to 1', {'crushed': .4}, {'cloth': '#8c8378', 'cloth_dark': '#3a342f', 'warm': '#94806a', 'cool': '#7e8488'}, 'velvet', tint=('fabric',), size=(256, 256), tile_m=1.0)
def _velvet(w, h, R, pal, a):
    M, S = _sheet(w, h, R); c = a['crushed']; dx, dy = S.noise(5, None, 3, .6), S.noise(5, None, 3, .6); f = S.noise(7, None, 3, .55); g, z, st = S.noise(w / 1.1, h / 2.6, 1), S.grit(), S.noise(w / 5, None, 2, .7); F = [f[(j // w + int(46 * (q - .5))) % h * w + (j + int(46 * (p - .5))) % w] for j, (p, q) in enumerate(zip(dx, dy))]; fold = [1 - abs(2 * v - 1) for v in F]
    T = [.50 + .22 * c * (v - .5) + .12 * c * M._step(.55, 1.0, r) - .04 * c + .17 * (p - .5) + .10 * (q - .5) + .14 * (s - .5) for v, r, p, q, s in zip(F, fold, g, z, st)]; px = M.coat(T, M.ramp(M._mix(pal['cloth_dark'], (0, 0, 0), .35), pal['cloth_dark'], pal['cloth'], M._mix(pal['cloth'], (255, 250, 244), .5)))
    return {'image': M.image(w, h, M.even(S, M.drift(S, px, pal['warm'], pal['cool'], .10), w / 5.0, .6)), 'tint': M.masks(w, h, 1.0), 'height': M.grey(w, h, T)}


@tiling('leather', 'leather: fine grain, creases, a paler worn middle here and there; worn 0 to 1', {'worn': .4}, {'leather': '#80603f', 'leather_dark': '#3a2719', 'leather_light': '#b08e66', 'warm': '#8c5630', 'cool': '#6c6252'}, 'leather', tint=('fabric',), size=(256, 256), tile_m=1.0)
def _leather(w, h, R, pal, a):
    M, S = _sheet(w, h, R); v = a['worn']; P = S.pack(4.6 * w / 256, 2.3 * w / 256, 1.0); D, I, X, Y = S.cells(P, .8, 6, .4); K = [R.uniform(-.04, .04) for _ in P]; f, g, z = S.noise(5, None, 3, .6), S.noise(w / 9, None, 3, .7), S.grit(); c = S.cracks(16 + 30 * v, w * .16, .6, .35, .7); s = S.smooth(c, 2); sc = S.cracks(20 * v, w * .10, .5, .1, 0)
    T = [.54 + K[i] - .075 * M._step(1.0, .1, d) + .13 * (p - .5) + .15 * (q - .5) + .08 * (y - .5) - .24 * k + .26 * max(0, e - k) + .15 * v * M._step(.56, .80, p) + .22 * u for i, d, p, q, y, k, e, u in zip(I, D, f, g, z, c, s, sc)]; px = M.coat(T, M.tones(pal['leather'], pal['leather_dark'], pal['leather_light']))
    return {'image': M.image(w, h, M.even(S, M.drift(S, px, pal['warm'], pal['cool'], .16), w / 5.0, .6)), 'tint': M.masks(w, h, 1.0), 'height': M.grey(w, h, T)}


@tiling('boucle', 'looped wool: small curls thrown over one another', {'loops': 1}, {'cloth': '#c2b8a4', 'cloth_dark': '#6e6453', 'warm': '#c4ac84', 'cool': '#b0b2aa'}, 'cloth', tint=('fabric',), size=(128, 128), tile_m=.5)
def _boucle(w, h, R, pal, a):
    M, S = _sheet(w, h, R); L = _cloth_ramp(M, pal); f = S.noise(w / 5, None, 2); H = [.48 + .16 * (p - .5) for p in f]; A = M.Art(S, M.coat(H, L), H); q = w / 128.0                    # one pale mass: the loops differ little from each other, or it reads as wicker or as stone chips
    for m, lo, hi in ((520, .52, .59), (560, .56, .65), (420, .61, .70)):
        def curl(R, lo=lo, hi=hi):
            r, a0, e, t, k = R.uniform(2.0, 3.3) * q, R.uniform(0, 6.283), R.uniform(3.4, 5.6), R.uniform(lo, hi), R.uniform(.62, 1); P = [(r * math.cos(a0 + e * i / 9.0), r * k * math.sin(a0 + e * i / 9.0)) for i in range(10)]
            def draw(A, at): Q = [at(*p) for p in P]; A.line(Q, 3.0 * q, L[int(255 * t * .85)], t * .7); A.line(Q, 2.1 * q, L[int(255 * t)], t); A.line(Q[2:7], 1.0 * q, L[int(255 * min(1, t + .045))], t)
            return r + 2, R.random() * w, R.random() * h, draw
        S.scatter(A, m * a['loops'], curl)
    px, H = A.done(12); return {'image': M.image(w, h, M.even(S, M.drift(S, px, pal['warm'], pal['cool'], .04), w / 5.0, .7)), 'tint': M.masks(w, h, 1.0), 'height': M.grey(w, h, H)}


def _dyed(w, h, R, pal, a, both):
    M, S = _sheet(w, h, R); T, I, n = _woven(M, S, a, lambda i, j: (i + j) % 2 == 0); T = M._level(T, .32, .84); m = max(1, int(a['bands'])); q = n / float(m)
    def dyed(i): p = (i % q) / q; return (.0 <= p < .34) or (.42 <= p < .50 and a['pin'] > 0) or (.84 <= p < .92 and a['pin'] > 0)
    A, B = _cloth_ramp(M, pal), _cloth_ramp(M, pal, 'accent', 'accent_dark'); on = [1.0 if (dyed(i) if up or not both else dyed(k)) else 0.0 for up, i, k in I]; px = [(B if o else A)[int(255 * M._clip(t))] for t, o in zip(T, on)]
    return {'image': M.image(w, h, M.drift(S, px, pal['warm'], pal['cool'], .10)), 'tint': M.masks(w, h, [1 - o for o in on], on), 'height': M.grey(w, h, T)}


DYED = {'cloth': '#b8ad96', 'cloth_dark': '#625843', 'accent': '#7a4a3e', 'accent_dark': '#35201b', 'warm': '#b89a70', 'cool': '#9a9f9a'}


@tiling('stripe', 'woven stripes that run up the picture: a wide one, and pin 1: thin ones beside it', {'threads': 32, 'uneven': .4, 'bands': 2, 'pin': 1}, DYED, 'cloth', tint=('fabric', 'accent'), size=(128, 128), tile_m=.5, grain='v')
def _stripe(w, h, R, pal, a): return _dyed(w, h, R, pal, a, False)


@tiling('check', 'a woven check: the same bands both ways, mixed where they cross', {'threads': 32, 'uneven': .4, 'bands': 2, 'pin': 0}, DYED, 'cloth', tint=('fabric', 'accent'), size=(128, 128), tile_m=.5)
def _check(w, h, R, pal, a): return _dyed(w, h, R, pal, a, True)


# ------------------------------------------------------------------ metal
def _metal(w, h, R, pal, a):
    """bands of light along u, dents of the hammer, scratches; rust or tarnish in the hollows"""
    M, S = _sheet(w, h, R); q = w / 128.0; k = a['hammered']; band, f, g, z, st = S.noise(2, 5, 2, .5), S.noise(w / 9, None, 3, .7), S.noise(w / 2.6, None, 1), S.grit(), S.noise(5, None, 4, .72); T = [.50 + .36 * (p - .5) + .14 * (r - .5) + .10 * (y - .5) for p, r, y in zip(band, f, z)]
    if k > 0:
        P = S.pack(7.5 * q, 4.2 * q, 1.0); D, I, X, Y = S.cells(P, .5, 8, .2); t = _own(R, len(P), .10, .20)
        for j in range(S.n): o, b, l, _, _ = t[I[j]]; r = P[I[j]][2]; T[j] += k * (o + l * (X[j] * math.cos(b) + Y[j] * math.sin(b)) / r + .15 * min(1.2, (X[j] ** 2 + Y[j] ** 2) / (r * r)) - .08)
    T = S.smooth(T, 1) if k > 0 else T; T = [t + .10 * (y - .5) + .12 * (r - .5) for t, y, r in zip(T, z, g)]; sc = S.cracks(16 * a['scratched'], w * .22, .45, .10, 0); pit = S.noise(w / 2.8, None, 1); T = [t + .30 * c - .20 * M._step(.86, .95, p) for t, c, p in zip(T, sc, pit)]; px = M.coat(T, M.ramp(M._mix(pal['metal_dark'], (0, 0, 0), .55), pal['metal_dark'], pal['metal'], pal['metal_light'], M._mix(pal['metal_light'], (255, 252, 240), .55))); u = a['tarnish']; mask = [M._step(1.0 - .8 * u, 1.18 - .8 * u, .5 + (p - .5) * 1.1 + .3 * (r - .5) + .30 * (.5 - t)) for p, r, t in zip(st, g, T)]
    px = M.lay(px, [.85 * m for m in mask], M.coat([.18 + .55 * t + .40 * (r - .5) for t, r in zip(T, g)], M.tones(pal['tarnish']))); return {'image': M.image(w, h, M.even(S, M.drift(S, px, pal['warm'], pal['cool'], .10), w / 4.0, .75)), 'tint': M.masks(w, h, [1 - .85 * m for m in mask]), 'height': M.grey(w, h, T)}


def _smithed(name, about, params, colours, cls='metal'): return tiling(name, about, dict({'hammered': .5, 'scratched': .5, 'tarnish': .2}, **params), colours, cls, tint=('metal',), size=(128, 128), tile_m=.5, grain='u')


@_smithed('iron', 'wrought iron: dark, hammered; tarnish 0 to 1: rust', {'hammered': .4, 'tarnish': .2}, {'metal': '#565554', 'metal_dark': '#26262a', 'metal_light': '#827f79', 'tarnish': '#7a4f36', 'warm': '#7c6a58', 'cool': '#5e6876'})
def _iron(w, h, R, pal, a): return _metal(w, h, R, pal, a)


@_smithed('steel', 'ground steel: pale, scratched along its length', {'hammered': 0, 'scratched': 1, 'tarnish': .08}, {'metal': '#8d9096', 'metal_dark': '#474b54', 'metal_light': '#c6c9cb', 'tarnish': '#6e5a48', 'warm': '#97907f', 'cool': '#7c8a9c'})
def _steel(w, h, R, pal, a): return _metal(w, h, R, pal, a)


@_smithed('brass', 'brass: olive in the shade, dull yellow in the light; tarnish: brown-green', {'hammered': .25, 'tarnish': .25}, {'metal': '#a08648', 'metal_dark': '#4d3f20', 'metal_light': '#d6bf7c', 'tarnish': '#5a5236', 'warm': '#a87838', 'cool': '#8c8c58'}, 'gold')
def _brass(w, h, R, pal, a): return _metal(w, h, R, pal, a)


@_smithed('gold', 'old gold: brown shadow, pale yellow light', {'hammered': .3, 'scratched': .3, 'tarnish': .1}, {'metal': '#bf9a48', 'metal_dark': '#664a1e', 'metal_light': '#ecd48c', 'tarnish': '#6e5428', 'warm': '#c48434', 'cool': '#b0a45c'}, 'gold')
def _gold(w, h, R, pal, a): return _metal(w, h, R, pal, a)


@tiling('coin_pile', 'coins heaped flat over one another, for the mound of a hoard; stamped 0 to 1: how clear the mark on each is', {'coins': 1, 'stamped': .6}, {'metal': '#ac8c48', 'metal_dark': '#3c2c14', 'metal_light': '#dcc47e', 'warm': '#ac7638', 'cool': '#a09a62'}, 'gold', tint=('metal',), size=(128, 128), tile_m=.5)
def _coin_pile(w, h, R, pal, a):
    M, S = _sheet(w, h, R); L = M.tones(pal['metal'], pal['metal_dark'], pal['metal_light']); f = S.noise(w / 6, None, 2); H = [.12 + .16 * (p - .5) for p in f]; A = M.Art(S, M.coat(H, L), H); q = w / 128.0
    for m, lo, hi in ((90, .30, .44), (90, .42, .56), (80, .52, .70)):
        def coin(R, lo=lo, hi=hi):
            r, t, k, turn, warm, d = 8.2 * q * R.uniform(.92, 1.06), R.uniform(lo, hi), R.uniform(.62, 1), R.uniform(0, 6.283), R.uniform(-.3, .3), R.uniform(0, 6.283); c, s = math.cos(turn), math.sin(turn); C = M.shifted(L, pal['warm'] if warm > 0 else pal['cool'], abs(warm))
            ring = lambda at, e, x=0.0, y=0.0: [at(e * (math.cos(j * .3927) * c - math.sin(j * .3927) * k * s) + x, e * (math.cos(j * .3927) * s + math.sin(j * .3927) * k * c) + y) for j in range(16)]; v = lambda x: C[int(255 * max(0, min(1, x)))]
            def draw(A, at):
                A.poly(ring(at, r + 1.1 * q), v(.10), t - .1); A.poly(ring(at, r), v(t + .16), t); A.poly(ring(at, r - 1.2 * q), v(t - .10 * a['stamped']), t); A.poly(ring(at, r - 2.0 * q), v(t + .03), t)
                A.poly(ring(at, r * .36, r * .10 * math.cos(d), r * .10 * math.sin(d)), v(t + .20 * a['stamped']), t + .02); A.poly(ring(at, r * .16, r * .34 * math.cos(d), r * .34 * math.sin(d)), v(t - .16 * a['stamped']), t)                # a worn head, no lettering
            return r + 3 * q, R.random() * w, R.random() * h, draw
        S.scatter(A, m * a['coins'], coin)
    px, H = A.done(30); return {'image': M.image(w, h, M.even(S, M.drift(S, px, pal['warm'], pal['cool'], .10), w / 5.0, .6)), 'tint': M.masks(w, h, 1.0), 'height': M.grey(w, h, H)}


# ------------------------------------------------------------------ clay, glass, bone, wicker
@tiling('clay', 'fired clay: turning marks round it, specks, darker clouds from the kiln', {'turned': .6, 'sooty': .4}, {'clay': '#a06c4c', 'clay_dark': '#56341f', 'clay_light': '#c89a74', 'warm': '#ac6438', 'cool': '#8e7c68'}, 'clay', tint=('clay',), size=(128, 128), tile_m=.5, grain='u')
def _clay(w, h, R, pal, a):
    M, S = _sheet(w, h, R); r1, r2, f, g, z, s = S.noise(2, h / 5, 2, .7), S.noise(3, h / 1.6, 1), S.noise(w / 8, None, 3, .7), S.noise(w / 2.6, None, 1), S.grit(), S.noise(4, None, 3, .6); k = a['turned']; c = S.cracks(5, w * .10, .5)
    T = [.60 + k * (.34 * (p - .5) + .28 * (q - .5)) + .20 * (u - .5) + .10 * (y - .5) - .28 * M._step(.84, .94, v) - .34 * a['sooty'] * M._step(.55, .85, o) - .3 * e for p, q, u, v, y, o, e in zip(r1, r2, f, g, z, s, c)]; px = M.coat(T, M.tones(pal['clay'], pal['clay_dark'], pal['clay_light'])); return {'image': M.image(w, h, M.even(S, M.drift(S, px, pal['warm'], pal['cool'], .18), w / 4.0, .7)), 'tint': M.masks(w, h, 1.0), 'height': M.grey(w, h, T)}


@tiling('glass', 'thick old glass, painted opaque: pale upright streaks, cloudy depth, bubbles', {'streaks': .6}, {'glass': '#6f8a80', 'glass_dark': '#2f423e', 'glass_light': '#c6d8cc', 'warm': '#80886a', 'cool': '#648a98'}, 'glass', tint=('glass',), size=(128, 128), tile_m=.5, grain='v')
def _glass(w, h, R, pal, a):
    M, S = _sheet(w, h, R); s1, s2, f, z = S.noise(7, 1, 2, .6), S.noise(w / 5, 2, 2, .6), S.noise(4, None, 3, .55), S.grit(); k = a['streaks']; T = [.46 + .26 * (p - .5) + .30 * k * M._step(.58, .86, q) + .22 * k * M._step(.80, .92, u) + .05 * (y - .5) for p, q, u, y in zip(f, s1, s2, z)]; A = M.Art(S, M.coat(T, M.ramp(M._mix(pal['glass_dark'], (0, 0, 0), .4), pal['glass_dark'], pal['glass'], pal['glass_light'], (244, 250, 246))), T); q = w / 128.0
    def bubble(R): r = R.uniform(.7, 1.9) * q; return 4 * q, R.random() * w, R.random() * h, lambda A, at: (A.dot(at(0, 0), r + .7 * q, pal['glass_dark'], .3), A.dot(at(0, 0), r, M._mix(pal['glass'], pal['glass_light'], .4), .6), A.dot(at(0, -r * .3), r * .4, pal['glass_light'], .9))
    S.scatter(A, 26, bubble); px, H = A.done(20); return {'image': M.image(w, h, M.even(S, M.drift(S, px, pal['warm'], pal['cool'], .16), w / 4.0, .75)), 'tint': M.masks(w, h, 1.0), 'height': M.grey(w, h, H)}


@tiling('bone', 'old bone, horn, ivory: smooth and pale, brown in the hollows, fine splits along it', {'old': .5}, {'bone': '#c0b496', 'bone_dark': '#77664a', 'bone_light': '#e2dabf', 'warm': '#c49c62', 'cool': '#aeb09c'}, 'bone', tint=('bone',), size=(128, 128), tile_m=.5, grain='u')
def _bone(w, h, R, pal, a):
    M, S = _sheet(w, h, R); v = a['old']; f, l, g, z, s, p2 = S.noise(6, None, 3, .6), S.noise(w / 24, h / 2, 2, .7), S.noise(w / 2.8, None, 1), S.grit(), S.noise(5, 6, 4, .72), S.noise(w / 7, h / 7, 2); q1, q2 = S.noise(w / 26.0, h / 3.0, 2, .6), S.noise(5, h / 9.0, 1); sp = [M._step(.04, .008, abs(p - .5)) * M._step(.55, .70, q) for p, q in zip(q1, q2)]
    T = [.66 + .26 * (p - .5) + .20 * (q - .5) + .06 * (y - .5) - .34 * v * M._step(.80, .94, u) * M._step(.4, .7, r) - .48 * c for p, q, u, y, c, r in zip(f, l, g, z, sp, p2)]; px = M.coat(T, M.ramp(M._mix(pal['bone_dark'], (20, 12, 4), .55), pal['bone_dark'], pal['bone'], pal['bone_light'])); px = M.lay(px, [.55 * v * M._step(.58, .82, o) for o in s], M._mix(pal['bone_dark'], pal['warm'], .35)); return {'image': M.image(w, h, M.even(S, M.drift(S, px, pal['warm'], pal['cool'], .12), w / 4.0, .7)), 'tint': M.masks(w, h, 1.0), 'height': M.grey(w, h, T)}


@tiling('wicker', 'withies woven round uprights, dark holes between; rods: uprights across, rows: withies up', {'rods': 8, 'rows': 24, 'uneven': .6}, {'withy': '#a5895a', 'withy_dark': '#3f2f1b', 'withy_light': '#d4bd8c', 'warm': '#a87840', 'cool': '#8e8c68'}, 'wicker', tint=('wicker',), size=(128, 128), tile_m=.4, grain='u')
def _wicker(w, h, R, pal, a):
    M, S = _sheet(w, h, R); n, m = max(1, int(a['rods'])) + int(a['rods']) % 2, max(2, int(a['rows'])) // 2 * 2; W, H = w / float(n), h / float(m); v = a['uneven']; own = [R.uniform(-.14, .14) * v for _ in range(m)]; thick = [1 + R.uniform(-.2, .2) * v for _ in range(m)]; f, g, z, wob = S.noise(w / 10, h / 1.2, 2, .8), S.noise(w / 4, h / 2, 1), S.grit(), S.noise(n, m // 2, 2); T, I = [], []
    for j in range(S.n):
        x, y = j % w + .5, j // w + .5 + .22 * H * v * 4 * (wob[j] - .5); r = int(math.floor(y / H)) % m; q = (y / H) % 1 * 2 - 1; s = (x / W + .5 + (r % 2)) % 2; over = s < 1; b = math.sin(math.pi * (s % 1)); hi = b if over else -b; ar = 1 - (abs(q) / (.96 * thick[r])) ** 2; t = .42 + .24 * hi + own[r] + .26 * max(-1, ar) - .12
        if not over: rod = 1 - ((s % 1 - .5) * W / (W * .20)) ** 2; t = t if rod < 0 else max(t * .5, .30 + .42 * math.sqrt(rod) - .10)                      # behind the upright
        T.append(t + .26 * (f[j] - .5) + .10 * (g[j] - .5) + .08 * (z[j] - .5) - .30 * M._step(.62, .22, b) * M._step(.3, .95, abs(q))); I.append(r)
    px = M.coat(T, M.tones(pal['withy'], pal['withy_dark'], pal['withy_light'], .7)); return {'image': M.image(w, h, M.drift(S, px, pal['warm'], pal['cool'], .18)), 'tint': M.masks(w, h, 1.0), 'height': M.grey(w, h, T)}

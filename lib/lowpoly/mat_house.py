"""Pictures of newer houses: even floor strips, lapped wall boards, cast concrete, clear glass. The interface is scn_registry.py, 2; the brushes are in mat_paint.py, the ranges in profiles/mat/. Needs Pillow.

WHY THEY ARE THEIR OWN. An old wall is alive: knots, blotches, stones no two alike, and from above that reads as age. A modern room painted with the same pictures reads as a hut. What says "new" is evenness:
  flush_boards   narrow strips, joints one soft pixel, no knots, no nails, no ends in a row: the floor of a calm room, and the flat panels of a wall
  lap_boards     painted boards that lie level, each with its foot over the next: a dark line under each, nothing else
  smooth_plaster one even tone: painted plaster inside, render outside
  concrete       cast panels with thin joints and four tie holes each, clouds a metre wide; planks 0 to 1: the grain of the forms. Never a trowel mark: that is plaster
  clear_glass    glass one sees through ("alpha": "blend"): a thin even tint, a slanted sheen of sky, a slim dark frame that is solid. cols, rows as in window_glass, for a leaf with "panes" """
import math

from lowpoly.materials import WOOD, _hues, _own, _parts, _sheet, tiling


@tiling('flush_boards', 'narrow boards or strips laid flush, even and calm: no knots, no nails; varied 0 to 1: how far their tones lie apart', {'boards': 20, 'varied': .4}, dict(WOOD, wood='#a08a68', wood_dark='#5e4c36', wood_light='#c4b08c'), 'strips', tint=('wood',), grain='v')
def _flush_boards(w, h, R, pal, a):
    M, S = _sheet(w, h, R); n = max(1, int(a['boards'])); xs = _parts(R, w, n, .02); B = []
    for i in range(n):
        o = R.uniform(0, h); c = [o, o + h * R.uniform(.4, .6), o + h]; B += [(xs[i], p, xs[i + 1], q) for p, q in zip(c, c[1:])]
    K = _own(R, len(B), .11 * a['varied'], .0); G = S.pieces([([(x0 + .25, y0 + .2), (x1 - .25, y0 + .2), (x1 - .25, y1 - .2), (x0 + .25, y1 - .2)], .3) for x0, y0, x1, y1 in B], 0.0, 9); F, z = S.noise(w / 1.3, h / 40.0, 2, .7), S.grit(); T = []
    for d, i, f, s in zip(G[0], G[1], F, z): T.append((.60 + (K[i][0] if i >= 0 else 0) + .13 * (f - .5) + .05 * (s - .5)) * (1 - .30 * M._step(.62, -.1, d)))
    L = M.tones(pal['wood'], pal['wood_dark'], pal['wood_light']); return {'image': M.image(w, h, M.coat(T, L, G[1], _hues(K, L, pal['warm'], pal['cool'], .10))), 'tint': M.masks(w, h, 1.0), 'height': M.grey(w, h, T)}


@tiling('lap_boards', 'painted wall boards that lie level, each over the next one down, a shadow under its foot; worn 0 to 1: paint gone along the feet', {'rows': 18, 'worn': 0}, {'paint': '#c8c2b0', 'paint_dark': '#77705f', 'paint_light': '#e2ddcf', 'wood': '#83735a', 'warm': '#b89a68', 'cool': '#98a09a'}, 'lapped', tint=('paint',), grain='u')
def _lap_boards(w, h, R, pal, a):
    M, S = _sheet(w, h, R); n = max(1, int(a['rows'])); H = h / float(n); f, z, big = S.noise(3, h / 1.6, 2, .7), S.grit(), S.noise(4, None, 3, .6); own = [R.uniform(-.035, .035) for _ in range(n)]; ends = [R.sample(range(w), 2) for _ in range(n)]; peel = S.noise(w / 9, h / 3, 3, .7); T, bare = [], []
    for j in range(S.n):
        x, y = j % w, j // w + .5; k = int(y / H); v = y - k * H; seam = min(min(abs(x - e), w - abs(x - e)) for e in ends[k])
        T.append(.66 + own[k] + .07 * (f[j] - .5) + .05 * (z[j] - .5) + .06 * (big[j] - .5) - .42 * M._step(1.9, .3, v) + .10 * M._step(H - 2.4, H - .8, v) - (.16 if seam < 1 else 0)); bare.append(M._step(1.02 - .5 * a['worn'], 1.06 - .5 * a['worn'], peel[j] + .22 * (v / H - .5)) if a['worn'] > 0 else 0.0)
    px = M.coat(T, M.ramp(M._mix(pal['paint_dark'], (30, 26, 20), .55), pal['paint_dark'], pal['paint'], pal['paint_light'])); px = M.lay(px, [.8 * b for b in bare], pal['wood']); return {'image': M.image(w, h, M.drift(S, px, pal['warm'], pal['cool'], .06)), 'tint': M.masks(w, h, [1 - b for b in bare]), 'height': M.grey(w, h, T)}


@tiling('smooth_plaster', 'new plaster or render, painted: one even tone with the faintest cloud and grain; worn 0 to 1: hair cracks and water marks', {'worn': 0}, {'plaster': '#cfc7b4', 'plaster_dark': '#8f8673', 'plaster_light': '#e4ddcc', 'warm': '#c0a578', 'cool': '#a4aaa6'}, 'evenwall', tint=('paint',))
def _smooth_plaster(w, h, R, pal, a):
    M, S = _sheet(w, h, R); big, f, z = S.noise(4, None, 2, .5), S.noise(w / 5, h / 5, 2), S.grit(); c = S.cracks(5 * a['worn'], w * .3, .8, .5, .5); st = S.noise(4, None, 4, .7)
    T = [.66 + .05 * (p - .5) + .07 * (q - .5) + .06 * (r - .5) - .3 * u for p, q, r, u in zip(big, f, z, c)]; px = M.coat(T, M.ramp(M._mix(pal['plaster_dark'], (30, 24, 16), .5), pal['plaster_dark'], pal['plaster'], pal['plaster_light'])); px = M.lay(px, [.4 * a['worn'] * M._step(.56, .8, v) for v in st], pal['plaster_dark'])
    return {'image': M.image(w, h, M.drift(S, px, pal['warm'], pal['cool'], .04)), 'tint': M.masks(w, h, 1.0), 'height': M.grey(w, h, T)}


@tiling('concrete', 'cast concrete: panels with thin joints, four tie holes in each, soft clouds; planks 0 to 1: the grain of the wooden forms; stain 0 to 1: dark runs under the joints; holes 0: none, for floors', {'cols': 2, 'rows': 3, 'planks': 0, 'stain': .15, 'holes': 1}, {'concrete': '#9a978e', 'concrete_dark': '#5b5953', 'concrete_light': '#bdbab0', 'warm': '#a08c6a', 'cool': '#8a949a'}, 'concrete', tint=('paint',))
def _concrete(w, h, R, pal, a):
    M, S = _sheet(w, h, R); c, n = max(1, int(a['cols'])), max(1, int(a['rows'])); W, H = w / float(c), h / float(n); big, f, z, run = S.noise(4, None, 3, .55), S.noise(w / 9, h / 9, 2), S.grit(), S.noise(w / 4, 2, 2); own = [R.uniform(-.035, .035) for _ in range(c * n)]; m = 7 * n; plank = [R.uniform(-.06, .06) for _ in range(m)]; grain = S.noise(5, h / 1.4, 2, .7); T, st = [], []; hole = (W * .2, H * .24)
    for j in range(S.n):
        x, y = j % w + .5, j // w + .5; p, q = int(x / W), int(y / H); u, v = x - p * W, y - q * H; e = min(u, W - u, v, H - v); d = math.hypot(min(u, W - u) - hole[0], min(v, H - v) - hole[1]); r = int(y / h * m) % m; lip = min(y / h * m % 1, 1 - y / h * m % 1) * h / m
        t = .58 + own[q * c + p] + .15 * (big[j] - .5) + .07 * (f[j] - .5) + .07 * (z[j] - .5) + a['planks'] * (plank[r] + .14 * (grain[j] - .5) - .12 * M._step(.9, .2, lip)) - .30 * M._step(1.1, .3, e) + .06 * M._step(1.0, 1.9, e) * M._step(3.4, 2.0, e) - a['holes'] * (.34 * M._step(1.9, .9, d) - .07 * M._step(1.9, 2.5, d) * M._step(3.8, 2.6, d)); T.append(t); st.append(.5 * a['stain'] * M._step(.5, .8, run[j]) * (1 - min(1, v / H)) )
    px = M.coat(T, M.ramp(M._mix(pal['concrete_dark'], (20, 20, 20), .55), pal['concrete_dark'], pal['concrete'], pal['concrete_light'])); px = M.lay(px, st, pal['concrete_dark']); return {'image': M.image(w, h, M.drift(S, px, pal['warm'], pal['cool'], .07)), 'tint': M.masks(w, h, 1.0), 'height': M.grey(w, h, T)}


@tiling('clear_glass', 'glass one sees through (give it "alpha": "blend"): a thin tint, a slanted sheen of sky, a slim solid frame round each pane. see 0 to 1: how much shows through; cols, rows: panes in the picture, for a leaf with "panes"', {'cols': 1, 'rows': 1, 'bar': .03, 'see': .72, 'sheen': .5}, {'glass': '#7f969a', 'glass_dark': '#4c6066', 'sheen': '#cfdcdc', 'came': '#46423b', 'came_dark': '#26241f', 'warm': '#8a8468', 'cool': '#7a94a0'}, 'clear', tint=('glass', 'frame'), size=(128, 128), tile_m=2.0)
def _clear_glass(w, h, R, pal, a):
    M, S = _sheet(w, h, R); c, n = max(1, int(a['cols'])), max(1, int(a['rows'])); W, H = w / float(c), h / float(n); half = max(1.4, a['bar'] * W / 2 + .6); z, f = S.grit(), S.noise(3, 3, 2); shift = [R.uniform(-.12, .12) for _ in range(c * n)]; B = M.tones(pal['came'], pal['came_dark']); G = M.ramp(pal['glass_dark'], pal['glass'], pal['sheen']); px, A, glass, bars, T = [], [], [], [], []
    for j in range(S.n):
        x, y = j % w + .5, j // w + .5; p, q = int(x / W), int(y / H); u, v = x - p * W, y - q * H; e = min(u, W - u, v, H - v); bar = M._step(half + .45, half - .45, e); s = u / W + .55 * v / H - .78 + shift[q * c + p]                      # two slanted bands, a broad and a narrow one
        light = a['sheen'] * max(M._step(.17, .13, abs(s)), .7 * M._step(.045, .02, abs(s - .27))); px.append(M._mix(G[int(255 * M._clip(.34 + .12 * (f[j] - .5) + .6 * light))], B[int(255 * M._clip(.52 + .16 * (z[j] - .5) + .16 * M._step(half, 0, e)))], bar)); A.append(max(bar, min(1.0, (1 - a['see']) * (1 + 1.3 * light) + .10 * M._step(half + 5, half, e)))); glass.append(1 - bar); bars.append(bar); T.append(.3 + .4 * bar)
    im = M.image(w, h, px); im.putalpha(M.grey(w, h, A)); return {'image': im, 'tint': M.masks(w, h, glass, bars), 'height': M.grey(w, h, T)}

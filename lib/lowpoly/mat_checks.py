"""Checks of pictures that repeat (scn_registry.py, 3): does the border show, does the repeat, does one mark, is it of the colour and grain of its class, is it to scale.
The ranges are in profiles/mat/<class>.json, one file a class of motif; a material from a file has no class and is only checked for its border.

measures(image, px_m, turns) -> {seam, spread, dark, repeat, mark, saturation, value, hue}
  seam     the step over the border against the largest step inside, both ways; turns: against its own four sides, as a neighbour lies that was turned by a quarter, a half, three quarters
  spread   standard deviation of the brightness over its mean        dark     share of pixels under half the mean: the joints
  repeat   the spread of cells of half a metre: slow light and dark, which shows as a chequer when the picture is laid ten times
  mark     how far the one most conspicuous blot (after a blur of a quarter metre) stands from the mean, as a share of the mean: what the eye finds again in every copy"""
import functools, json, math, os

from lowpoly.scn_registry import check

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'profiles', 'mat')


@functools.lru_cache(None)
def profile(cls):
    p = os.path.join(HERE, '%s.json' % cls)
    if not cls or not os.path.exists(p): return None
    with open(p, encoding='utf-8') as f: return json.load(f)


def _steps(L, w, h):
    U = [sum(abs(L[y * w + x] - L[y * w + (x + 1) % w]) for y in range(h)) / h for x in range(w)]; V = [sum(abs(L[y * w + x] - L[(y + 1) % h * w + x]) for x in range(w)) / w for y in range(h)]; return U, V


def seam(L, w, h, turns=False, along=False):
    """along: only the way u, a trim sheet"""
    U, V = _steps(L, w, h); a, b = U[-1] / max(1e-6, max(U[:-1])), V[-1] / max(1e-6, max(V[:-1]))
    if not turns: return a if along else max(a, b)
    S = [L[:w], [L[y * w + w - 1] for y in range(h)], L[(h - 1) * w:][::-1], [L[y * w] for y in range(h)][::-1]]              # the sides, all read clockwise
    return max([a, b] + [sum(abs(p - q) for p, q in zip(s, t[::-1])) / w / max(1e-6, max(U[:-1] + V[:-1])) for s in S for t in S])


def meets(one, other):
    """the same between two pictures of a size, any side to any side: variants, tiles of a path"""
    from lowpoly.mat_paint import luma
    w, h = one.size; P = [[luma(p) for p in im.convert('RGB').getdata()] for im in (one, other)]; big = max(max(max(U[:-1]), max(V[:-1])) for U, V in (_steps(L, w, h) for L in P))
    A, B = ([L[:w], [L[y * w + w - 1] for y in range(h)], L[(h - 1) * w:][::-1], [L[y * w] for y in range(h)][::-1]] for L in P); return max(sum(abs(p - q) for p, q in zip(s, t[::-1])) / w / big for s in A for t in B)


def measures(im, px_m, turns=False, along=False):
    from lowpoly import scn_metrics
    from lowpoly.mat_paint import luma, smooth
    w, h = im.size; rgba = im.convert('RGBA'); see = [a >= 128 for a in rgba.getchannel('A').tobytes()]; L = [luma(p) for p in im.convert('RGB').getdata()]; V = [v for v, s in zip(L, see) if s] or [0.0]; m = sum(V) / len(V) or 1.0; d = scn_metrics.texture(rgba)
    d = {k: d[k] for k in ('hue', 'saturation', 'value', 'mean')}; d.update(spread=math.sqrt(sum((v - m) ** 2 for v in V) / len(V)) / m, dark=sum(v < m / 2 for v in V) / float(len(V)), seam=seam(L, w, h, turns, along), repeat=None, mark=None); c = int(round(px_m / 2.0))
    if all(see) and not along and c >= 4 and min(w, h) >= 4 * c:
        nx, ny = w // c, h // c; C = [sum(L[(j * h // ny + b) * w + i * w // nx + a] for a in range(c) for b in range(c)) / float(c * c) for i in range(nx) for j in range(ny)]; k = sum(C) / len(C); d['repeat'] = math.sqrt(sum((v - k) ** 2 for v in C) / len(C)) / m; d['mark'] = max(abs(v - m) for v in smooth(w, h, L, px_m * .25)) / m
    return {k: round(v, 3) if isinstance(v, float) else v for k, v in d.items()}


@functools.lru_cache(64)
def _seen(size, raw, px_m, turns, along):
    from PIL import Image
    return measures(Image.frombytes('RGBA', size, raw), px_m, turns, along)


def _each(q):
    """(name, material, its class's profile, its measures) for the materials of a species"""
    from lowpoly import scn_materials
    for n, im in zip(q.materials, q.pictures):
        m = q.species.d['materials'].get(n)
        if not m: continue
        M = scn_materials.motif_of(m['motif']) if m['motif'] else None; P = profile((M or {}).get('cls')); yield n, m, M, P, _seen(im.size, im.convert('RGBA').tobytes(), round(m['size'][0] / m['tile_m'], 3), bool(P and P.get('turns')), bool(m['bands']) or bool(P and P.get('strips')))


def _limit(P, motif, k): return dict((P or {}).get('ranges') or {}, **((P or {}).get('motifs') or {}).get(motif, {})).get(k)


def _worst(q, one):
    """one(name, material, motif, profile, measures) -> [(number, what)]; the largest, its reason noted"""
    X = [x for row in _each(q) for x in one(*row)]
    if not X: return None
    v, why = max(X); why and v > 1 and q.note(why); return round(v, 3)


REF = 'lowpoly-scenery/references/families.md'


@check('mat.seam', max=1.3, level='fail', note='the step over a picture\'s border against the largest inside; ground also at every quarter turn. Over this a line shows at each tile', ref=REF)
def _seam(q): return _worst(q, lambda n, m, M, P, d: [(d['seam'], 'material %s: its border shows (%.2f)' % (n, d['seam']))] if all(d[k] is not None for k in ('seam',)) and m['alpha'] == 'opaque' else [])


@check('mat.repeat', max=1.0, level='warn', note='slow light and dark in a picture, against what its class may have: it reads as a chequer from afar. Even it out, use variants, or cover it', ref=REF)
def _repeat(q): return _worst(q, lambda n, m, M, P, d: [(d['repeat'] / _limit(P, m['motif'], 'repeat')[1], 'material %s: half-metre cells differ by %.1f%%, and %.1f%% is the most for it' % (n, 100 * d['repeat'], 100 * _limit(P, m['motif'], 'repeat')[1]))] if d['repeat'] is not None and _limit(P, m['motif'], 'repeat') else [])


@check('mat.mark', max=1.0, level='warn', note='one blot that stands out, against what its class may have: the eye finds it again in every tile. Move it to a decor picture or a decal', ref=REF)
def _mark(q): return _worst(q, lambda n, m, M, P, d: [(d['mark'] / _limit(P, m['motif'], 'mark')[1], 'material %s: one blot is %.0f%% off the mean, and %.0f%% is the most for it' % (n, 100 * d['mark'], 100 * _limit(P, m['motif'], 'mark')[1]))] if d['mark'] is not None and _limit(P, m['motif'], 'mark') else [])


@check('mat.levels', max=1.0, level='warn', note='colour and grain of a picture as a factor outside its class: too gaudy, too flat, too rough', ref=REF)
def _levels(q):
    def one(n, m, M, P, d):
        out = []
        for k in ('saturation', 'spread'):
            r = _limit(P, m['motif'], k)
            if r and d[k] is not None and not (k == 'saturation' and m['tint']): v = max(d[k] / r[1], r[0] / max(1e-3, d[k]) if k == 'spread' else 0); out.append((max(1.0, v), 'material %s: %s %.2f, and its class has %.2f to %.2f' % (n, k, d[k], *r)))
        return out
    return _worst(q, one)


@check('mat.texel', max=1.0, level='warn', note='pixels a metre of a material against what its motif is drawn for: beyond it stones, threads or boards are the wrong size, or blurred', ref=REF)
def _texel(q):
    def one(n, m, M, P, d):
        r = _limit(P, m['motif'], 'px_m'); v = m['size'][0] / m['tile_m']; return [(max(1.0, v / r[1], r[0] / v), 'material %s: %.0f px a metre, and it is drawn for %g to %g' % (n, v, *r))] if r else []
    return _worst(q, one)

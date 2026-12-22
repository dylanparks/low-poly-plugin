"""Scenery in numbers: budget, cards, size, outline, canopy gaps, texel density, palette, alpha, normals, and how much the seeds differ. Needs Pillow.

The same functions read our pieces and any other mesh, so a comparison measures both alike:
  mesh(m, image, cutoff=0.5, surface='mask') -> dict       m: {'P', 'N', 'UV', 'T'}, optional 'cut' (else worked out from the image's alpha). Y up, metres
  texture(image, box=None) -> dict                         box: (u0, v0, u1, v1), a region of it
  seeds(meshes, tex) -> dict                               how far apart instances of one species are
  measure(species or path, n=12, set=None) -> dict         {'kind', 'texture', 'regions', 'seeds': [mesh dicts], 'median', 'spread', 'floating'}; a .gltf or .glb gives one mesh
  gather(species, ...) -> (measures for targets.json's scn.* checks, notes, everything)
WHAT THE NUMBERS ARE
  triangles, corners, cards (connected pieces of cut-out faces) and, of them: flat (its face within 45 degrees of level), upright (within 20 of standing)
  height, width (larger of x and z), low (the lowest y), card_m (median card size: root of its area)
  outline, from four sides at eye level and one from the game camera: fill (share of its box), solid (area / its hull's area: 1 a blob, 0.5 a branchy thing),
    rough (perimeter / the hull's perimeter: 1 smooth, 2 and up leafy), aspect (height / width), gaps (sky seen inside the outline, share)
  slope: degrees between a card's face and level, median.   solid_texel, stretch: on faces without holes, pixels a metre along the thinner way, and how much denser the other way
    is, medians by area: over 3 the picture is smeared into stripes.   leaves(species, instances): the same for the foliage, picture by picture
  texel: pixels a metre, median by area.   up: corners of flat cards whose normal has y > 0.5.   doubled: faces repeated the other way round
  texture: clear (alpha 0), fringe (partly transparent), of all texels; hue (weighted by saturation), saturation, value: means over alpha >= 128;
    matte_off (distance, 0 to 441, of the clear texels' colour from the visible mean)
Numbers inside their range say a piece is not absurd. They never say it looks right."""
import colorsys, json, math, os, statistics, struct, sys

if __name__ == '__main__' or 'lowpoly' not in sys.modules: sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from PIL import Image, ImageChops, ImageDraw  # noqa: E402
from lowpoly import fx, gltf_io, scenery, scn_render, scn_textures  # noqa: E402
from lowpoly.fx import _sub, _cross, _len  # noqa: E402
from lowpoly.fx_metrics import _off  # noqa: E402

VEG = ('tree', 'bush', 'grass', 'plant')
SIDES = ((0, 0), (45, 0), (90, 0), (135, 0), (35, 40))


def _r(x, n=3): return None if x is None else round(x, n)


def texture(im, box=None):
    im = im.convert('RGBA')
    if box: W, H = im.size; im = im.crop((int(round(box[0] * W)), int(round(box[1] * H)), max(int(round(box[0] * W)) + 1, int(round(box[2] * W))), max(int(round(box[1] * H)) + 1, int(round(box[3] * H)))))
    b = im.tobytes(); n = len(b) // 4; al = b[3::4]; vis = clear = part = 0; S = V = x = y = 0.0; C, M = [0, 0, 0], [0, 0, 0]; memo = {}
    for i in range(n):
        a = al[i]; c = b[i * 4:i * 4 + 3]
        if a == 0:
            clear += 1
            for k in range(3): M[k] += c[k]
        elif a < 255: part += 1
        if a >= 128:
            vis += 1
            if c not in memo: memo[c] = colorsys.rgb_to_hsv(c[0] / 255.0, c[1] / 255.0, c[2] / 255.0)
            h, s, v = memo[c]; S += s; V += v; x += s * math.cos(h * math.tau); y += s * math.sin(h * math.tau)
            for k in range(3): C[k] += c[k]
    d = {'size': list(im.size), 'clear': _r(clear / float(n)), 'fringe': _r(part / float(n)), 'hue': None, 'saturation': None, 'value': None, 'mean': None, 'matte_off': None}
    if vis:
        m = [c / float(vis) for c in C]; d.update(hue=_r(math.degrees(math.atan2(y, x)) % 360, 1), saturation=_r(S / vis), value=_r(V / vis), mean='#%02x%02x%02x' % tuple(int(c + .5) for c in m))
        if clear: d['matte_off'] = _r(math.dist(m, [c / float(clear) for c in M]), 1)
    return d


def cut_of(m, im, cutoff=0.5):
    """per triangle: does the picture have a hole there? Read at 15 points"""
    A = im.convert('RGBA').getchannel('A'); W, H = A.size; px = A.load(); lim = cutoff * 255; pts = [(i / 4.0, j / 4.0) for i in range(5) for j in range(5 - i)]; out = []
    for t in m['T']:
        a, b, c = (m['UV'][i] for i in t); out.append(any(px[int((a[0] + (b[0] - a[0]) * p + (c[0] - a[0]) * q) % 1 * W) % W, int((a[1] + (b[1] - a[1]) * p + (c[1] - a[1]) * q) % 1 * H) % H] < lim for p, q in pts))
    return out


def _hull2(P):
    P = sorted(set(P))
    if len(P) < 3: return P
    def half(Q):
        o = []
        for p in Q:
            while len(o) > 1 and (o[-1][0] - o[-2][0]) * (p[1] - o[-2][1]) - (o[-1][1] - o[-2][1]) * (p[0] - o[-2][0]) <= 0: o.pop()
            o.append(p)
        return o[:-1]
    return half(P) + half(P[::-1])


def outline(mask):
    """fill, solid, rough, aspect, gaps of an L mask"""
    bx = mask.getbbox()
    if not bx: return None
    m = mask.crop(bx).point([255 if i > 127 else 0 for i in range(256)]); w, h = m.size; area = m.histogram()[255]; b = m.tobytes(); E = []
    for y in range(h):
        row = b[y * w:(y + 1) * w]; a = row.find(255)
        if a >= 0: E += [(a, y), (row.rfind(255) + 1, y), (a, y + 1), (row.rfind(255) + 1, y + 1)]
    H = _hull2(E); ha = abs(sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(H, H[1:] + H[:1]))) / 2 or 1.0; hp = sum(math.dist(p, q) for p, q in zip(H, H[1:] + H[:1])) or 1.0
    pad = Image.new('L', (w + 2, h + 2)); pad.paste(m, (1, 1)); per = sum(ImageChops.difference(pad.crop((dx, dy, w + 2, h + 2)), pad.crop((0, 0, w + 2 - dx, h + 2 - dy))).histogram()[255] for dx, dy in ((1, 0), (0, 1))) * math.pi / 4
    out = pad.copy(); ImageDraw.floodfill(out, (0, 0), 128); holes = out.histogram()[0]
    return {'fill': area / float(w * h), 'solid': area / ha, 'rough': per / hp, 'aspect': h / float(w), 'gaps': holes / float(area + holes)}


def _cards(m, cut):
    """connected pieces of cut-out faces, joined by place: [[triangle, ...], ...]"""
    up = {}
    def find(a):
        while up.setdefault(a, a) != a: up[a] = up[up[a]]; a = up[a]
        return a
    own = m.get('own') or [''] * len(m['T']); key = lambda k, i: (own[k],) + tuple(round(c, 4) for c in m['P'][i]); T = [k for k in range(len(m['T'])) if cut[k]]
    for k in T: a, b, c = (find(key(k, i)) for i in m['T'][k]); up[b] = a; up[find(c)] = find(a)
    G = {}
    for k in T: G.setdefault(find(key(k, m['T'][k][0])), []).append(k)
    return list(G.values())


def _thin(p, u, size):
    """a face's picture density (pixels a metre) along its densest and its thinnest direction, and its area"""
    e, f = _sub(p[1], p[0]), _sub(p[2], p[0]); l = _len(e)
    if l < 1e-6: return None
    x = [v / l for v in e]; dx = sum(a * b for a, b in zip(f, x)); h = _len([a - dx * b for a, b in zip(f, x)])
    if h < 1e-6: return None
    a = [(u[1][j] - u[0][j]) * size[j] / l for j in (0, 1)]; b = [((u[2][j] - u[0][j]) * size[j] - dx * a[j]) / h for j in (0, 1)]; E, G, F = a[0] ** 2 + a[1] ** 2, b[0] ** 2 + b[1] ** 2, a[0] * b[0] + a[1] * b[1]; q = math.sqrt((E - G) ** 2 + 4 * F * F)
    return math.sqrt((E + G + q) / 2), math.sqrt(max(0.0, (E + G - q) / 2)), l * h / 2


def leaves(sp, inst):
    """the foliage pictures on the cards the groups place: {region: (how much denser one way than the other, median by area; how far their scale varies inside one plant, 90th
    over 10th percentile, median of the seeds; wide over tall of a texel in metres)}. A leaf is drawn true to shape in its region, so both should stay near 1"""
    size = sp.d['textures']['size']; R = sp.d['textures']['regions']; C, out = {}, {}
    for n, b in sp.parts.items():
        m = b.mesh
        for t, c in zip(m.T, m.cut):
            if not c: continue
            u = [m.UV[i] for i in t]; x, y = (sum(q[j] for q in u) / 3 for j in (0, 1)); r = next((k for k, g in R.items() if g['rect'][0] <= x <= g['rect'][2] and g['rect'][1] <= y <= g['rect'][3]), None); p = [m.P[i] for i in t]; d = _thin(p, u, size)
            if r is None or not d or d[1] < 1e-3: continue
            a, b_, e, f = u[1][0] - u[0][0], u[2][0] - u[0][0], u[1][1] - u[0][1], u[2][1] - u[0][1]; k = (a * f - b_ * e) or 1e-9; P, Q = _sub(p[1], p[0]), _sub(p[2], p[0])
            wide = _len([(f * v - e * w) / k for v, w in zip(P, Q)]) / size[0]; tall = _len([(a * w - b_ * v) / k for v, w in zip(P, Q)]) / size[1]; C.setdefault(n, []).append((r, d[0] / d[1], math.sqrt(d[0] * d[1]), d[2], wide / max(tall, 1e-9)))
    use, vary = {}, {}
    for i in inst:
        seen = {}
        for q in i.placements:
            if q.group is None: continue
            for r, s, dens, ar, w in C.get(q.part, ()): use.setdefault(r, []).append((s, ar * q.s ** 2, w)); seen.setdefault(r, []).append(dens / q.s)
        for r, v in seen.items(): v.sort(); n = len(v) - 1; vary.setdefault(r, []).append(v[int(n * .9)] / v[int(math.ceil(n * .1))] if n > 3 else 1.0)
    for r, L in use.items(): out[r] = (round(_heavy([(s, a) for s, a, _ in L]), 2), round(statistics.median(vary[r]), 2), round(_heavy([(w, a) for _, a, w in L]), 2))
    return out


def _heavy(L):
    """median of [(value, weight)]"""
    L = sorted(L); half = sum(w for _, w in L) / 2
    for v, w in L:
        half -= w
        if half <= 0: return v


def mesh(m, im, cutoff=0.5, surface='mask', size=150, tex=None):
    P, T = m['P'], m['T']; cut = m.get('cut') or (cut_of(m, im, cutoff) if surface == 'mask' else [False] * len(T)); W, H = im.size; X = [_cross(_sub(P[b], P[a]), _sub(P[c], P[a])) for a, b, c in T]; A = [_len(x) / 2 for x in X]; dens = []
    for (a, b, c), ar in zip(T, A):
        (u0, v0), (u1, v1), (u2, v2) = (m['UV'][i][:2] for i in (a, b, c)); ta = abs((u1 - u0) * (v2 - v0) - (u2 - u0) * (v1 - v0)) / 2 * W * H
        if ar > 1e-9: dens.append((math.sqrt(ta / ar), ar))
    dens.sort(); half, run, texel = sum(a for _, a in dens) / 2, 0.0, None
    for d, a in dens:
        run += a
        if run >= half: texel = d; break
    flat = stand = 0; cs, ups, slope = [], [], []; D = [x for x in (_thin([P[i] for i in t], [m['UV'][i] for i in t], (W, H)) for t, c in zip(T, cut) if not c) if x]
    for g in _cards(m, cut):
        ar = sum(A[k] for k in g) or 1e-9; ny = sum(abs(X[k][1]) / 2 for k in g) / ar; cs.append(math.sqrt(ar)); slope.append(math.degrees(math.acos(min(1.0, ny)))); flat += ny > 0.707; stand += ny < 0.34
        if ny > 0.707: ups += [m['N'][i][1] > 0.5 for k in g for i in T[k]]
    sides = {}; dup = 0; q = lambda i: tuple(round(c, 4) for c in P[i])
    for t in T:
        k = tuple(sorted(map(q, t))); dup += k in sides; sides[k] = 1
    lo, hi = [min(p[j] for p in P) for j in range(3)], [max(p[j] for p in P) for j in range(3)]; tx = tex or scn_render.Tex(im, cutoff, surface); O = [o for o in (outline(scn_render.mask(m, tx, size, y, p)[0]) for y, p in SIDES) if o]; n = float(len(cs) or 1)
    d = {'triangles': len(T), 'corners': len(P), 'cards': len(cs), 'flat': _r(flat / n) if cs else None, 'upright': _r(stand / n) if cs else None, 'card_m': _r(statistics.median(cs)) if cs else None, 'height': _r(hi[1] - max(0.0, lo[1]) if hi[1] > 0 else 0.0), 'width': _r(max(hi[0] - lo[0], hi[2] - lo[2])),
         'low': _r(lo[1]), 'texel': _r(texel, 1), 'up': _r(sum(ups) / float(len(ups))) if ups else None, 'doubled': _r(dup / float(len(T))), 'slope': _r(statistics.median(slope), 1) if slope else None, 'solid_texel': _r(_heavy([(b, w) for _, b, w in D]), 1) if D else None, 'stretch': _r(_heavy([(min(99.0, a / max(b, .01)), w) for a, b, w in D]), 2) if D else None}
    for k in ('fill', 'solid', 'rough', 'aspect'): d[k] = _r(statistics.median(o[k] for o in O[:4])) if O else None
    d['gaps'] = _r(O[-1]['gaps']) if O else None; d['solid_top'] = _r(O[-1]['solid']) if O else None; return d


def seeds(M, tex, size=90):
    """differ: 1 - the overlap of two instances' outlines (same side, same frame), median over pairs: under about 0.08 they are one object. sizes and triangles: spread"""
    if len(M) < 2: return {}
    out = []
    for yaw, pitch in ((0, 0), (90, 0), (35, 40)):
        B = [scn_render.mask(m, tex, 8, yaw, pitch)[1] for m in M]; b = (min(x[0] for x in B), min(x[1] for x in B), max(x[2] for x in B), max(x[3] for x in B)); I = [scn_render.mask(m, tex, size, yaw, pitch, b)[0].point([255 if i > 127 else 0 for i in range(256)]) for m in M]
        for i in range(len(I)):
            for j in range(i + 1, len(I)): u = ImageChops.lighter(I[i], I[j]).histogram()[255]; out.append(1 - ImageChops.darker(I[i], I[j]).histogram()[255] / float(u or 1))
    return {'differ': _r(statistics.median(out)), 'differ_least': _r(min(out)), 'triangles': [min(len(m['T']) for m in M), max(len(m['T']) for m in M)]}


def _model(path):
    """a static glTF as (mesh, image, cutoff, surface, extras)"""
    try: S = gltf_io.read_scene(path); m = gltf_io.scene_flat(S)
    except (OSError, ValueError, KeyError, IndexError, TypeError, AttributeError, struct.error) as e: raise fx.FxError('could not read %s as glTF: %s' % (path, e or type(e).__name__))
    if not m['T']: raise fx.FxError('%s has no triangles' % path)
    mats = S['materials']; k = mats[m['M'][0]] if mats and m['M'] and m['M'][0] is not None else {}; im = Image.open(k['png']).convert('RGBA') if k.get('png') else Image.new('RGBA', (8, 8), (150, 150, 150, 255))
    e = ((S.get('extras') or {}).get('lowpoly') or {}).get('scenery') or {}
    return m, im, k.get('alphaCutoff', 0.5), {'MASK': 'mask', 'BLEND': 'blend'}.get(k.get('alphaMode'), 'opaque'), e, len(set(m['M']))


def _middle(L):
    out = {}
    for k in L[0]: v = [d[k] for d in L if d[k] is not None]; out[k] = _r(statistics.median(v)) if v else None
    return out


_ATLAS = {}


def _pictures(d, set, folder):
    """(the atlas, its measures, each region's): drawn once for all the varieties of a species, which share it"""
    tx = d['textures']; key = json.dumps([tx, set], sort_keys=True); keep = not tx['file'] and not any(s.get('file') for s in tx['sets'].values())
    if keep and key in _ATLAS: return _ATLAS[key]
    im = scn_textures.atlas(d, set, folder); out = (im, texture(im), {k: texture(im, r['rect']) for k, r in tx['regions'].items()})
    if keep: _ATLAS.clear(); _ATLAS[key] = out
    return out


def measure(what, n=12, set=None, folder=None, inst=None):
    """inst: judge these instances, all of one species, instead of seeds 0 to n - 1"""
    if isinstance(what, str) and what.lower().endswith(('.gltf', '.glb')):
        m, im, cutoff, surface, e, mats = _model(what); one = mesh(m, im, cutoff, surface)
        return {'kind': e.get('kind'), 'style': e.get('style'), 'materials': mats, 'surface': surface, 'texture': texture(im), 'regions': {}, 'seeds': [one], 'median': one, 'spread': {}, 'floating': []}
    if isinstance(what, str): folder = folder or os.path.dirname(os.path.abspath(what)); what = scenery.load(what)
    sp = what if isinstance(what, scenery.Species) else scenery.Species(what); tx = sp.d['textures']; im, whole, parts = _pictures(sp.d, set, folder); tex = scn_render.Tex(im, tx['cutoff'], tx['surface']); I = inst or [scenery.assemble(sp, s) for s in range(max(1, n))]; M = [i.mesh() for i in I]
    L = [dict(mesh(m, im, tx['cutoff'], tx['surface'], tex=tex), seed=i.seed, base=i.base) for i, m in zip(I, M)]
    fl = [[i.seed] + list(f) for i in I + ([] if inst else [scenery.assemble(sp, s) for s in range(len(I), 40)]) for f in scenery.floating(i)]
    return {'kind': sp.d['kind'], 'style': sp.d['style'], 'materials': 1, 'surface': tx['surface'], 'texture': whole, 'regions': parts, 'seeds': L, 'median': _middle([{k: v for k, v in d.items() if k not in ('seed', 'base')} for d in L]), 'spread': seeds(M[:6], tex), 'floating': fl}


def gather(what, n=12, set=None, spec=None, folder=None, inst=None):
    """what the scn.* checks read. *_off: how far outside its range, as a factor (1 = inside)"""
    F = measure(what, n, set, folder, inst); d = None
    if isinstance(what, str) and what.lower().endswith(('.gltf', '.glb')):
        kind, style = (spec or {}).get('kind') or F['kind'] or 'prop', (spec or {}).get('style') or F['style'] or scenery.SPECIES['style'][1]; rg = scenery._merged({'kind': kind, 'style': style})[1]['ranges']; flags = (spec or {}).get('flags') or []
    else:
        d, info = scenery.resolve(scenery.load(what) if isinstance(what, str) else what); kind, style, rg = d['kind'], d['style'], info['ranges']; flags = list(d['flags'] or []) + list(((d['textures']['sets'].get(set) or {}).get('flags') or []) if set else [])
    if 'dense' in flags:                                                                 # many boughs hung like shingles round a trunk that shows here and there: steeper cards, a fuller outline
        flags = [f for f in flags if f != 'dense']; rg = dict(rg, slope=[8, 62], flat=[0, 1], clear=[.18, .85], solid=[max(.5, (rg.get('solid') or [0])[0]), .92], **({'solid_top': [.18, .88]} if rg.get('solid_top') else {}))
    if 'grown' in flags:                                                                 # full-grown: forest scale, so more cards on a taller stem, its crown seen from further away
        flags = [f for f in flags if f != 'grown']; up = {'height': [11, 32], 'triangles': [100, 420], 'cards': [20, 110], 'texel': [40, 224]}; rg = dict(rg, **{k: v for k, v in up.items() if rg.get(k)})
    if 'open' in flags:                                                                  # thin by nature: the outline's floor alone goes, the colours are still judged
        flags = [f for f in flags if f != 'open']
        if rg.get('solid'): rg = dict(rg, solid=[0.13, rg['solid'][1]])
    own = (d or spec or {}).get('fill')
    if own: rg = dict(rg, solid=[max(.3, own[0]), min(.92, own[1])])                         # what this species is, not one density for all
    F['kind'], F['style'], F['ranges'] = kind, style, rg; m, t, S = F['median'], F['texture'], F['seeds']; notes, M = [], {'scn.errors': 0, 'scn.materials': F['materials'], 'scn.floating': len(F['floating'])}
    for s, name, c, k in F['floating'][:8]: notes.append('seed %d: %s floats, or lies wholly inside another piece: %d triangle%s round (%.2f, %.2f, %.2f)' % ((s, name, k, '' if k == 1 else 's') + tuple(c)))
    def off(key, vals, name, what_, tip=''):
        v = sorted(x for x in vals if x is not None)
        if not v or not rg.get(name): return
        f = _off([v[0], v[-1]], rg[name]); M[key] = round(f, 3)
        if f > 1.0005: notes.append('%s %s; a %s %s has %s%s' % (what_, v[0] if v[0] == v[-1] else '%s to %s' % (v[0], v[-1]), style, kind, rg[name], tip))
    count = [s['triangles'] for s in S]
    if d:                                                                                # adding up is cheap, so over many seeds: the rare full one is over the budget first
        sp = inst[0].sp if inst else scenery.Species(d_src(what)); count += [len(sp.bases[i.base].mesh.T) + sum(len(sp.parts[p.part].mesh.T) for p in i.placements if p.group is not None) for i in (inst or (scenery.assemble(sp, s) for s in range(120)))]
    off('scn.triangles_off', count, 'triangles', 'triangles'); off('scn.height_off', [m['height']], 'height', 'height (m)'); off('scn.texel_off', [m['texel']], 'texel', 'texels a metre', ': a bigger or smaller region, not a bigger image')
    dead = 'dead' in flags
    if not dead: off('scn.solid_off', [m['solid']], 'solid', 'outline: its area over its hull\'s', ': under is bare (more leaves in the picture first, then bigger and more folded cards), over is a blob'); off('scn.top_off', [m['solid_top']], 'solid_top', 'outline seen from the game\'s camera: its area over its hull\'s', ': over is a closed cushion; fewer cards further apart, airier leaves')
    off('scn.solid_texel_off', [m['solid_texel']], 'solid_texel', 'pixels a metre on solid faces, the thinner way', ': leave out tile_m, or give the bark a wider region')
    if m['stretch'] and F['surface'] != 'blend': M['scn.stretch'] = m['stretch']
    if d and kind in VEG and F['surface'] == 'mask':
        Q = leaves(sp, inst or [scenery.assemble(sp, s) for s in range(24)]); F['leaves'] = Q
        if Q: M['scn.leaf_stretch'] = max(v[0] for v in Q.values()); M['scn.leaf_size'] = max(v[1] for v in Q.values())
        for r, (s, v, w) in sorted(Q.items()):
            if s > 1.4: notes.append('leaves in the picture %r come out %.1f times too %s: make its cards %s, or its region %s' % (r, s, 'wide' if w > 1 else 'narrow', 'narrower' if w > 1 else 'wider', 'shorter' if w > 1 else 'narrower'))
            if v > 2.2: notes.append('leaves in the picture %r vary %.1f times in size inside one plant: a narrower "size" and "by_height", and a smaller picture of its own for the small cards' % (r, v))
    off('scn.texture_px_off', t['size'], 'texture_px', 'texture side'); cut = F['surface'] == 'mask'
    if m['cards']:
        off('scn.cards_off', [m['cards']], 'cards', 'cut-out cards')
        if not dead: off('scn.slope_off', [m['slope']], 'slope', 'the cards\' slope in degrees', ': the group\'s "level" and "flat" lay them down')
        for k in (('upright',) if dead else ('flat', 'upright')): off('scn.%s_off' % k, [m[k]], k, 'share of cards that are ' + k)
        off('scn.up_off', [m['up']], 'up_normals', 'flat cards\' corners lit from above', ': raise the parts\' "up"')
    if cut:
        if kind in VEG: off('scn.clear_off', [t['clear']], 'clear', 'clear texels'); off('scn.fringe_off', [t['fringe']], 'fringe', 'half-clear texels')
        M['scn.matte'] = max([r['matte_off'] or 0 for r in F['regions'].values()] or [t['matte_off'] or 0])
        if M['scn.matte'] > 60: notes.append('the colour under the clear texels is %.0f away from the leaves\': a dark or bright rim at a distance' % M['scn.matte'])
    if not flags:
        for k in ('saturation', 'value'): off('scn.%s_off' % k, [t[k]], k, k)
        if t['saturation'] and t['saturation'] > 0.12 and rg.get('hue') and rg['hue'][1] - rg['hue'][0] < 360:
            h, (lo, hi) = t['hue'], rg['hue']; h = h - 360 if h > (hi + lo + 360) / 2.0 else h; M['scn.hue_off'] = round(max(0.0, lo - h, h - hi), 1)
            if M['scn.hue_off']: notes.append('hue %.0f; here %s (a flag, "autumn" or "dead", says it is meant)' % (h, rg['hue']))
    M['scn.low'] = min(s['low'] for s in S); M['scn.high_foot'] = max(s['low'] for s in S); M['scn.doubled'] = m['doubled']
    if F['spread'] and kind != 'building': M['scn.differ'] = F['spread']['differ']                 # a hut is one of its kind
    if d:
        want = {'tree': 1, 'bush': 1, 'building': 1}.get(kind, 0); c = d['camera']; M['scn.fade_wrong'] = int(bool(c['blocks_camera']) != bool(want) or bool(want) != (c['fade_alpha'] < 255))
        if kind in ('grass', 'plant'): off('scn.detail_off', [d['detail_min']], 'detail_min', 'detail_min')
        if d['sway']: M['scn.sway_s'] = d['sway']['period_s']
        if any(g['lod_drop'] for g in d['groups'].values()):
            sp = scenery.Species(d_src(what)); a, b = (sum(len(scenery.assemble(sp, s, l).mesh()['T']) for s in range(6)) for l in (0, 2)); M['scn.lod'] = round(b / float(a), 3)
        fixed = [g for g, G in d['groups'].items() if all(scenery.span(G[k])[0] == scenery.span(G[k])[1] for k in ('fill', 'size', 'pitch_deg', 'swing_deg', 'roll_deg')) and len(G['pool']) == 1]
        if fixed: notes.append('nothing varies in the group%s %s' % ('' if len(fixed) == 1 else 's', ', '.join(fixed)))
    return M, notes, F


def d_src(what): return scenery.load(what) if isinstance(what, str) else what.src if isinstance(what, scenery.Species) else what

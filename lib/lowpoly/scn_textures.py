"""The scenery textures: one RGBA atlas a species, every texel drawn from formulas and seeded noise, none from a picture. Needs Pillow (not to read MOTIFS).

THE INTERFACE (scenery, scn_render, scn_metrics, scn_cli use only this)
  MOTIFS = {id: {"frame": what the geometry does with the picture (below), "cut": has transparent texels, "about", "colours": palette names it uses, "args": {name: default}}}
  PALETTE = {name: "#rrggbb"}             the default colours; a species' textures.palette and a set's palette override them by name
  paint(motif, (w, h), palette=None, args=None, seed=0) -> RGBA image    one region. palette: names it does not hold fall back to PALETTE
  atlas(d, set=None, folder=None) -> RGBA image     d: a RESOLVED species (scenery.resolve). Its file (from folder) if it has one, else every region painted
                                                    into its rect; set: a name in textures.sets. Transparent texels hold a foliage tone (matte), never black
  write_samples(out, keep=False) -> [paths]           `lp scn-textures <out>`: every motif by itself as <id>.png
  check(folder=None) -> [[motif, measure, value, lo, hi, ok], ...]       `lp scn-textures <out> --check`
FRAMES (u right, v down; the top of the picture is the tip, the bottom the root)
  radial   seen from above, hub in the middle. On a fan of 5 sides and more only the disc of radius 0.5 cos(180 / sides) is whole (0.40 of the width for five):
           the leaves should end inside it, or the outline is cut straight. 4 sides show the whole square
  spray    grows from the bottom middle: leaves, fronds, twigs with leaves, blades. The bottom 3% must hold the stem, opaque, or the part looks cut from its branch
  strip    wraps a tube: u round (wraps without a seam), v along; repeats in v when the region has the whole height
  solid    no direction, opaque: stone, crystal, soil
  disc     opaque, radial: log ends, mushroom caps and gills
RULES. Soft edges: 6 to 16% of the visible texels partly transparent, the rest clear or solid. Olive, dull, dark-to-mid colours. Light painted in from above.

STATE: placeholders. They are clean enough to judge the geometry by; the drawing itself is to be replaced behind this interface."""
import math, os, random, sys

if __name__ == '__main__' or 'lowpoly' not in sys.modules: sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TAU = 2 * math.pi
PALETTE = {'leaf': '#5c6640', 'leaf_dark': '#2f3824', 'leaf_light': '#8b9460', 'twig': '#4a4032', 'bark': '#5b5143', 'bark_dark': '#332d26', 'bark_light': '#857a66', 'wood': '#8a7352', 'wood_dark': '#574630',
           'stone': '#7b7768', 'stone_dark': '#4a483f', 'stone_light': '#a5a08d', 'moss': '#5a6238', 'cap': '#7d4b36', 'cap_light': '#b08a68', 'gill': '#b8a88a', 'stem': '#a89a80',
           'crystal': '#3f9a94', 'crystal_light': '#a8e0d8', 'soil': '#4c4434', 'straw': '#8d8354', 'petal': '#a98aa0'}


def _m(frame, cut, about, colours, **args): return {'frame': frame, 'cut': cut, 'about': about, 'colours': colours.split(), 'args': args}
_L = 'leaf leaf_dark leaf_light twig'
MOTIFS = {
    'cluster': _m('radial', True, 'a clump of broad leaves on radiating twigs', _L, leaves=46, leaf=0.16),
    'whorl': _m('radial', True, 'needled boughs radiating from the trunk', _L, boughs=9),
    'spray': _m('spray', True, 'a twig with leaves both sides', _L, leaves=17, leaf=0.24),
    'frond': _m('spray', True, 'a feather leaf: a midrib with narrow leaflets', _L, pairs=14),
    'leaf': _m('spray', True, 'one broad leaf', _L),
    'blades': _m('spray', True, 'several grass blades from one foot', 'leaf leaf_dark leaf_light straw', blades=9),
    'litter': _m('radial', True, 'fallen leaves and needles on the ground', 'soil twig straw leaf_dark', bits=60),
    'bark': _m('strip', False, 'ridged bark', 'bark bark_dark bark_light', ridges=7),
    'rings': _m('disc', False, 'a sawn end: year rings', 'wood wood_dark bark_dark', rings=6),
    'plank': _m('strip', False, 'weathered wood, the grain along v', 'wood wood_dark'),
    'stone': _m('solid', False, 'mottled rock, lighter above', 'stone stone_dark stone_light moss', moss=0.25),
    'crystal': _m('solid', False, 'a glassy facet, paler at the tip', 'crystal crystal_light'),
    'cap': _m('disc', False, 'a mushroom cap seen from above', 'cap cap_light', spots=9),
    'gills': _m('disc', False, 'the cap\'s underside', 'gill stem'),
    'stem': _m('strip', False, 'a pale stalk, darker at the foot', 'stem soil'),
}


def _rgb(h): return tuple(int(h[k:k + 2], 16) for k in (1, 3, 5))
def _mix(a, b, t): return tuple(int(x + (y - x) * t + 0.5) for x, y in zip(a, b))


def _leaf(d, x, y, a, L, w, col, rib=None):
    """a pointed oval from (x, y) toward angle a (0 = right, down positive)"""
    c, s = math.cos(a), math.sin(a); P = []
    for t, k in ((0, .1), (.25, .8), (.5, 1), (.78, .62), (1, 0), (.78, -.62), (.5, -1), (.25, -.8), (0, -.1)): P.append((x + c * t * L - s * k * w / 2, y + s * t * L + c * k * w / 2))
    d.polygon(P, fill=col + (255,))
    if rib: d.line([(x, y), (x + c * L * .9, y + s * L * .9)], fill=rib + (255,), width=max(1, int(w * .1)))


def _noise_im(R, w, h, cu, cv, octaves=3, tile=(False, False)):
    from PIL import Image
    from lowpoly import fx_textures
    return Image.frombytes('L', (w, h), bytes(int(255 * x) for x in fx_textures._noise(R, w, h, max(1, cu), max(1, cv), octaves, 0.55, tile)))


def _ramp(im, *cols):
    """a grey image coloured along the given colours"""
    from PIL import Image
    n = len(cols) - 1; at = lambda i, c: (lambda x, k: int(cols[k][c] + (cols[k + 1][c] - cols[k][c]) * (x - k) + .5))(i / 255.0 * n, min(n - 1, int(i / 255.0 * n)))
    return Image.merge('RGB', [im.point([at(i, c) for i in range(256)]) for c in range(3)])


def paint(motif, size, palette=None, args=None, seed=0):
    from PIL import Image, ImageChops, ImageDraw
    M = MOTIFS[motif]; w, h = size; pal = {k: _rgb(v) for k, v in dict(PALETTE, **(palette or {})).items()}; a = dict(M['args'], **(args or {})); R = random.Random('%s/%d' % (motif, seed)); S = 4
    if not M['cut']:
        w2, h2 = max(4, w), max(4, h)
        if motif == 'bark': im = _ramp(_noise_im(R, w2, h2, a['ridges'], max(2, a['ridges'] * h2 // (w2 * 3)), 3, (True, True)), pal['bark_dark'], pal['bark'], pal['bark_light'])
        elif motif == 'plank': im = _ramp(_noise_im(R, w2, h2, max(3, w2 // 5), 2, 2, (True, True)), pal['wood_dark'], pal['wood'], pal['wood'])
        elif motif == 'stem': n = _noise_im(R, w2, h2, 4, 3, 2, (True, False)); g = Image.linear_gradient('L').resize((w2, h2)).point([int(i * i / 255 * .8) for i in range(256)]); im = Image.composite(Image.new('RGB', (w2, h2), pal['soil']), _ramp(n, _mix(pal['stem'], pal['soil'], .3), pal['stem']), g)
        elif motif == 'stone':
            im = _ramp(_noise_im(R, w2, h2, 4, 4, 4, (True, True)), pal['stone_dark'], pal['stone'], pal['stone_light']); g = _noise_im(R, w2, h2, 3, 3, 3, (True, True)); t = 255 * (1 - a['moss'])
            im = Image.composite(Image.new('RGB', im.size, pal['moss']), im, g.point([int(max(0, min(200, (i - t) * 5))) for i in range(256)]))
        elif motif == 'crystal': g = Image.linear_gradient('L').resize((w2, h2)); im = _ramp(ImageChops.add(_noise_im(R, w2, h2, 6, 2, 2), ImageChops.invert(g), 2), _mix(pal['crystal'], (0, 0, 0), .45), pal['crystal'], pal['crystal_light'])
        else:
            q = max(w2, h2) * 2; im = Image.new('RGB', (q, q), pal[{'rings': 'bark_dark', 'cap': 'cap', 'gills': 'gill'}[motif]]); d = ImageDraw.Draw(im); c = q / 2.0; disc = lambda r, col: d.ellipse((c - r, c - r, c + r, c + r), fill=col)
            if motif == 'rings':
                n = 2 * a['rings']
                for k in range(n): disc(c * .93 * (1 - k / float(n)), pal['wood'] if k % 2 == 0 else _mix(pal['wood'], pal['wood_dark'], .6))
            elif motif == 'cap':
                for k in range(8): disc(c * (1 - k / 8.0), _mix(pal['cap'], pal['cap_light'], k / 14.0))
                for k in range(a['spots']): t, r = R.random() * TAU, c * R.uniform(.25, .85); z = c * R.uniform(.04, .1); x, y = c + r * math.cos(t), c + r * math.sin(t); d.ellipse((x - z, y - z, x + z, y + z), fill=pal['cap_light'])
            else:
                for k in range(36): t = TAU * k / 36; d.line([(c, c), (c + c * 1.5 * math.cos(t), c + c * 1.5 * math.sin(t))], fill=_mix(pal['gill'], pal['soil'], .5), width=max(1, q // 90))
                disc(c * .2, pal['stem'])
            im = im.resize((w2, h2), Image.LANCZOS)
        return im.resize((w, h)).convert('RGBA')
    W, H = w * S, h * S; im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im); tone = lambda t: _mix(pal['leaf_dark'], pal['leaf'], t * 2) if t < .5 else _mix(pal['leaf'], pal['leaf_light'], t * 2 - 1); jig = lambda t: tone(max(0, min(1, t + R.uniform(-.18, .18))))
    cx, cy, r0 = W / 2.0, H / 2.0, .40 * min(W, H)
    if motif in ('cluster', 'litter'):
        n = a.get('leaves', a.get('bits')); lf = a.get('leaf', .09)
        if motif == 'cluster':
            for k in range(7): t = TAU * (k + R.random() * .5) / 7; d.line([(cx, cy), (cx + .8 * r0 * math.cos(t), cy + .8 * r0 * math.sin(t))], fill=pal['twig'] + (255,), width=int(W * .014))
        for k in range(n):
            s = math.sqrt(1 - k / float(n)) if motif == 'cluster' else math.sqrt(R.random()); t = 2.39996 * k + R.uniform(-.5, .5); L = lf * min(W, H) * R.uniform(.8, 1.25); r = max(0, s * r0 - L * .75)
            col = jig(1 - .75 * s) if motif == 'cluster' else pal[R.choice(['soil', 'twig', 'straw', 'leaf_dark'])]; _leaf(d, cx + r * math.cos(t), cy + r * math.sin(t), t + R.uniform(-.7, .7), L, L * .5, col, _mix(col, pal['leaf_dark'], .4))
    elif motif == 'whorl':
        n = a['boughs']
        for k in range(n):
            t = TAU * (k + R.uniform(-.25, .25)) / n; L = r0 * R.uniform(.8, 1.0); c, s = math.cos(t), math.sin(t); d.line([(cx, cy), (cx + L * c, cy + L * s)], fill=pal['twig'] + (255,), width=int(W * .012))
            for j in range(26):
                u = .08 + .92 * j / 26.0; q = L * .30 * (1 - u * .72)
                for sg in (-1, 1): _leaf(d, cx + L * u * c, cy + L * u * s, t + sg * R.uniform(.6, .95), q * R.uniform(.8, 1.2), W * .018, jig(.25 + .5 * u))
    elif motif == 'blades':
        for k in range(a['blades']): x = cx + W * R.uniform(-.12, .12); _leaf(d, x, H, -math.pi / 2 + (k / (a['blades'] - 1.0) - .5) * .95 + R.uniform(-.1, .1), H * R.uniform(.6, .97), W * .07, _mix(jig(.5), pal['straw'], R.random() * .5))
    elif motif == 'leaf': _leaf(d, cx, H, -math.pi / 2, H * .98, W * .9, pal['leaf'], pal['leaf_light'])
    else:
        d.line([(cx, H), (cx, H * .08)], fill=pal['twig'] + (255,), width=max(2, int(W * .03))); n = a.get('pairs', a.get('leaves', 16) // 2); fr = motif == 'frond'
        for k in range(n):
            u = (k + .6) / n; y = H * (1 - .9 * u); L = W * (.5 * math.sin(math.pi * (.18 + .78 * u)) if fr else a['leaf'] * R.uniform(1.2, 1.7))
            for sg in (-1, 1): _leaf(d, cx, y, -math.pi / 2 + sg * (R.uniform(.9, 1.1) if fr else R.uniform(.5, 1.05)), L, H * .5 / n if fr else L * .5, jig(.3 + .4 * u), None if fr else pal['leaf_dark'])
        if not fr: _leaf(d, cx, H * .22, -math.pi / 2, H * .2, W * .16, jig(.7))
    return matte(im.resize((w, h), Image.BOX))


def matte(im):
    """the colour under transparent texels: the visible texels' mean, darkened a little, so that mipmaps and filtering never pull in black"""
    from PIL import Image, ImageStat
    al = im.getchannel('A'); solid = al.point([255 if i > 127 else 0 for i in range(256)])
    if not solid.getbbox(): return im
    mean = tuple(int(x * .92) for x in ImageStat.Stat(im.convert('RGB'), solid).mean)
    out = Image.new('RGBA', im.size); out.putdata([p if p[3] > 200 else mean + (p[3],) for p in im.getdata()]); return out      # the fringe takes the tone too: a downsampled one is mixed with black


def atlas(d, set=None, folder=None):
    from PIL import Image
    tx = d['textures']; st = {}
    if set is not None:
        if set not in tx['sets']: raise KeyError('no texture set %r (have: %s)' % (set, ', '.join(tx['sets']) or 'none'))
        st = tx['sets'][set]
    f = st.get('file') or (tx['file'] if not st.get('palette') else None)
    if f: return Image.open(os.path.join(folder or '.', f)).convert('RGBA')
    W, H = tx['size']; pal = dict(tx['palette'], **(st.get('palette') or {})); out = Image.new('RGBA', (W, H), _rgb(pal.get('leaf_dark', PALETTE['leaf_dark'])) + (0,)); used = {}
    for k, (n, r) in enumerate(tx['regions'].items()):
        u0, v0, u1, v1 = r['rect']; x0, y0, x1, y1 = int(round(u0 * W)), int(round(v0 * H)), int(round(u1 * W)), int(round(v1 * H))
        out.paste(paint(r['motif'], (max(1, x1 - x0), max(1, y1 - y0)), pal, r['args'], d['seed'] * 31 + k), (x0, y0))
    return out


def write_samples(out, keep=False):
    """keep: leave the files that are there"""
    os.makedirs(out, exist_ok=True); made = []
    for m, k in MOTIFS.items():
        p = os.path.join(out, m + '.png')
        if not (keep and os.path.isfile(p)): paint(m, (64, 128) if k['frame'] in ('strip', 'spray') else (128, 128)).save(p); made.append(p)
    return made


def check(folder=None):
    """alpha shares, matte, saturation and value of every motif against the foliage ranges"""
    from PIL import Image
    from lowpoly import scn_metrics
    rows = []
    for m, k in MOTIFS.items():
        p = folder and os.path.join(folder, m + '.png'); im = Image.open(p).convert('RGBA') if p and os.path.isfile(p) else paint(m, (128, 128)); t = scn_metrics.texture(im)
        for name, lo, hi in ((('clear', .30, .85), ('fringe', 0, .40), ('matte_off', 0, 60)) if k['cut'] else ()) + (('saturation', 0, .6), ('value', .15, .75)): rows.append([m, name, t[name], lo, hi, t[name] is not None and lo <= t[name] <= hi])
    return rows

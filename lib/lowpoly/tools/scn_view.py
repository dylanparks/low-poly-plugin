"""The scenery gallery: one HTML page that grows pieces live, to judge what a sheet can't show (the same piece from every side, any seed, the wind,
the fade in front of the player, a grove to walk the eye through).
Usage: lp scn view <species.json | export folder | folder | pattern ...> <out dir> [--title text]
   (or: python scn_view.py with the same arguments; needs Pillow)
Takes descriptors and exported folders (their .scn.json with the trunk, parts and pictures beside it), in any mix; a folder means every piece in
it. Writes <out dir>/scenery.html, one self-contained file (data, pictures and code inline, WebGL 1, no network), and prints its path.
On the page: a list by kind, the seed, a strip of variants, one piece or a grove, LODs, texture sets, each part on, off or alone, triangle counts,
wireframe, sockets, the pose a seed rolls, sway, back faces as a plain engine material shades them, grounds by biome, the 1.8 m figure, and the
figure walking behind the piece while it fades. Opens on #<name-in-dashes>.
Species with materials or moving nodes, kits, scenes (lp scn scene) and patches of ground (lp ter) go on a page of their own, <out dir>/sets.html:
scn_set.py. With both sorts, both are written.
How it is built: scn_asm.js is the assembler in JavaScript (tests/test_scn_view.py holds it to scenery.py), fed with the sidecar and meshes lp scn
export writes; scn_page.html draws with scn_render's camera and light and takes its look, its GL helpers and its camera controls from fx_page.html.
Mipmaps are made here: a browser's own keep no promise about how much of a cut-out is left, and a canvas would lose the colour under clear texels."""
import glob, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
if __name__ == '__main__' or 'lowpoly' not in sys.modules: sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from lowpoly import fx, gltf_io, scenery  # noqa: E402
from lowpoly.fx_cli import _plain  # noqa: E402

GROUNDS = {                                                    # ground, sky: plain colours to judge a piece against, not a measured palette; earthy, so that foliage stands out
    'plain': (None, None), 'temperate': ((128, 120, 84), (158, 168, 172)), 'autumn': ((112, 92, 58), (172, 164, 150)), 'swamp': ((92, 86, 68), (128, 134, 122)), 'desert': ((168, 144, 104), (196, 190, 172)),
    'snow': ((196, 202, 208), (172, 182, 192)), 'jungle': ((92, 82, 58), (142, 158, 146)), 'cave': ((58, 54, 50), (26, 26, 30))}


def _kind(p):
    """'species', 'export' or None: what a JSON file is"""
    try: d = fx.load(p)
    except fx.FxError: return None
    if not isinstance(d, dict): return None
    if d.get('scene_version') or d.get('ter_version') and d.get('kind', 'patch') == 'patch': return 'set'
    return 'export' if d.get('format') == 'lowpoly-scenery' and d.get('version', 1) < 2 else 'species' if 'bases' in d and d.get('kind') in scenery.KINDS else None


def find(args):
    """the files that paths, folders and patterns mean, each once, in the order given. A folder: its own pieces, or those of its subfolders"""
    out = []
    for a in args:
        if os.path.isfile(a): got = [a]
        else:
            pats = [os.path.join(glob.escape(a), *x, '*.json') for x in ((), ('*',))] if os.path.isdir(a) else [a]; got = []
            for q in pats: got = got or [p for p in sorted(glob.glob(q)) if _kind(p)]
        if not got: raise fx.FxError('no scenery at %s' % a)
        out += got
    return list(dict.fromkeys(os.path.normpath(p) for p in out))


def mips(im, cutoff, surface):
    """every level down to 1 x 1 (WebGL 1 takes no shorter chain). For a cut-out each level's alpha is scaled until as much of it passes the test as in the
    picture itself, as scn_render.Tex does; colours are averaged by alpha, and where nothing is left by themselves, so that no dark fringe comes in"""
    from PIL import Image
    from lowpoly.tools.fx_view import _pot
    out = [_pot(im.convert('RGBA'))]; cut = int(cutoff * 255 + 0.5); share = lambda m, c: sum(m.getchannel('A').histogram()[c:]) / float(m.width * m.height); want = share(out[0], cut); raw = out[0]
    while max(raw.size) > 1:
        size = tuple(max(1, n // 2) for n in raw.size); flat = Image.merge('RGBA', [b.resize(size, Image.BOX) for b in raw.split()]); A = flat.getchannel('A'); by = raw.resize(size, Image.BOX)
        raw = Image.composite(by, flat, A.point([0] + [255] * 255)); raw.putalpha(A); m = raw
        if surface == 'mask' and 0 < want < 1:
            c = min(range(1, 256), key=lambda c: (abs(share(raw, c) - want), abs(c - cut))); m = raw.copy(); m.putalpha(A.point([min(255, int(a * cut / float(c) + 0.5)) for a in range(256)]))
        out.append(m)
    return out


def _uris(im, tx):
    from lowpoly.tools.fx_view import _uri
    return [_uri(m) for m in mips(im, tx['cutoff'], tx['surface'])]


def _flat(m): return {'P': _plain(m['P']), 'N': _plain(m['N']), 'UV': _plain(m['UV']), 'T': [list(t) for t in m['T']]}


def from_species(path, number=None):
    """number: that variety of it (scn_vary), opened at its own seed"""
    from lowpoly import scn_cli, scn_textures, scn_vary
    try:
        src = scenery.load(path); sp = scenery.Species(src)
        if number is not None: sp = scenery.Species(scn_vary.variety(src, number))
    except fx.FxError as e: raise fx.FxError(['%s: %s' % (path, x) for x in getattr(e, 'errors', [str(e)])])
    folder = os.path.dirname(os.path.abspath(path)); piece = scn_cli.sidecar(sp, {}, sp.d['variants']); piece['about'] = sp.d['about']; piece['seed'] = number or 0; tx = piece['texture']
    piece['meshes'] = {b['node']: _flat({k: getattr(m.mesh, k) for k in ('P', 'N', 'UV', 'T')}) for key, built in (('bases', sp.bases), ('parts', sp.parts)) for b, m in zip(piece[key], built.values())}
    piece['pictures'] = {s or 'default': _uris(scn_textures.atlas(sp.d, s, folder), tx) for s in [None] + list(sp.d['textures']['sets'])}; return piece


def from_export(path):
    from PIL import Image
    piece = fx.load(path); folder = os.path.dirname(os.path.abspath(path)); f = piece['files']; piece['about'] = ''; piece['meshes'] = {}; at = lambda n: os.path.join(folder, n)
    try:
        for n in filter(None, (f['trunk'], f['parts'])):
            S = gltf_io.read_scene(at(n)); piece['meshes'].update({o['name']: _flat(S['meshes'][o['mesh']]['prims'][0]) for o in S['nodes'] if o['mesh'] is not None})
        piece['pictures'] = {}
        for s, n in [('default', f['texture'])] + list(f['sets'].items()):
            with Image.open(at(n)) as im: piece['pictures'][s] = _uris(im, piece['texture'])
    except (OSError, KeyError) as e: raise fx.FxError('%s: its export is not whole: %s' % (path, e))
    piece['variants'] = len(piece['variants']); return piece


def gather(paths, numbers=None):
    from lowpoly import fx_render, scn_render
    unit = lambda c: [round(x / 255.0, 4) for x in c]; out = {'pieces': [], 'figure': fx_render.FIGURE, 'light': {'sun': scn_render.SUN, 'sun_c': scn_render.SUN_C, 'sky_c': scn_render.SKY_C, 'earth_c': scn_render.EARTH_C}, 'grounds': {}}; slugs = {}
    for g, (ground, sky) in GROUNDS.items(): out['grounds'][g] = {'ground': unit(ground or scn_render.GROUND), 'sky': unit(sky or scn_render.SKY_BACK)}
    for p, v in [(p, v) for p in paths for v in numbers or [None]]:
        x = from_export(p) if _kind(p) == 'export' else from_species(p, v)
        if v is not None: x['name'] += ' %d' % v; x['slug'] += '-%d' % v
        slugs[x['slug']] = slugs.get(x['slug'], 0) + 1
        if slugs[x['slug']] > 1: x['slug'] += '-%d' % slugs[x['slug']]
        x.pop('files'); out['pieces'].append(x)
    out['pieces'].sort(key=lambda x: scenery.KINDS.index(x['kind'])); return out


def _read(name):
    with open(os.path.join(HERE, name), encoding='utf-8') as fh: return fh.read()


def _shared(name):
    """a stretch of fx_page.html between '// <<< name' and '// >>> name' (its style: STYLE): the two pages keep one look and one set of controls"""
    page = _read('fx_page.html'); m = re.search(r'<style>\n(.*?)</style>' if name == 'STYLE' else r'// <<< %s.*?\n(.*?)// >>> %s\n' % (name, name), page, re.S)
    if not m: raise RuntimeError('fx_page.html has no part marked %r' % name)
    return m.group(1)


def build(paths, out, title='Scenery', numbers=None):
    """writes <out>/scenery.html; returns its path. numbers: a piece for each of these varieties of the species. What scn_set.py shows goes to <out>/sets.html, whose path is returned when there is nothing else"""
    from lowpoly.tools import scn_set
    paths = find(paths); sets = [p for p in paths if scn_set.read(p)]
    if sets:
        q = scn_set.build(sets, out, title); paths = [p for p in paths if p not in sets]
        if not paths: return q
        print('wrote', q)
    data = gather(paths, numbers); fill = {'TITLE': title.replace('&', '&amp;').replace('<', '&lt;'), 'SIM': _read('fx_sim.js'), 'ASM': _read('scn_asm.js'), 'DATA': json.dumps(data, separators=(',', ':')).replace('</', '<\\/')}
    html = re.sub(r'__(TITLE|SIM|ASM|DATA|STYLE|FX:(\w+))__', lambda m: _shared(m.group(2) or 'STYLE') if m.group(2) or m.group(1) == 'STYLE' else fill[m.group(1)], _read('scn_page.html')); os.makedirs(out, exist_ok=True); p = os.path.join(out, 'scenery.html')
    with open(p, 'w', encoding='utf-8', newline='\n') as fh: fh.write(html)
    return p


if __name__ == '__main__':
    from lowpoly import scn_cli
    if len(sys.argv) < 2 or sys.argv[1] in ('-h', '--help'): print(__doc__); sys.exit(0 if sys.argv[1:2] in (['-h'], ['--help']) else 2)
    a = sys.argv[1:]; t = a.index('--title') if '--title' in a[:-1] else None; title = a[t + 1] if t is not None else 'Scenery'; a = a[:t] + a[t + 2:] if t is not None else a
    if len(a) < 2 or any(x.startswith('--') for x in a): sys.exit(scn_cli.main(['view'] + sys.argv[1:]))
    try: print('wrote', build(a[:-1], a[-1], title))
    except (fx.FxError, OSError) as e: [sys.stderr.write('scn_view: %s\n' % x) for x in getattr(e, 'errors', [str(e)])]; sys.exit(2)

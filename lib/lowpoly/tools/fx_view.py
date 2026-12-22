"""The effect gallery: one HTML page that plays effects live, to judge what a sheet can't show (timing, flicker, a loop's seam).
Usage: lp fx view <effect.json | folder | pattern ...> <out dir> [--textures dir] [--title text]
   (or: python fx_view.py with the same arguments; needs Pillow)
Takes descriptors and exported .fx.json files, in any mix; a folder means every effect in it. Writes <out dir>/effects.html, one
self-contained file (data, sprites and code inline, WebGL 1, no network), and prints its path.
On the page: a list by family, play, scrub, speed, loop, seed, stop (for an effect that runs until stopped), each layer on, off or alone
with its live count, three grounds, orbit, pan and zoom, the standing figure for scale, camera shake. Opens on #<name-in-dashes>.
How it is built: fx_sim.js is fx.py's simulation in JavaScript (tests/test_fx_view.py holds one to the other); fx_page.html draws its items
with contract 15's blends, from the sheet's own camera. Sprites come from --textures, else the textures folder beside an exported effect, else
fx_textures. Flipbook sheets are cut into frames here, so that a frame's edge never samples its neighbour."""
import base64, glob, io, json, math, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
if __name__ == '__main__' or 'lowpoly' not in sys.modules: sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from lowpoly import fx  # noqa: E402


def slug(name): return re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-') or 'effect'


def _is_effect(p):
    try: d = fx.load(p)
    except fx.FxError: return False
    return isinstance(d, dict) and 'layers' in d and 'family' in d


def find(args):
    """the effect files that paths, folders and patterns mean, each once, in the order given"""
    out = []
    for a in args:
        if os.path.isdir(a):                                   # its own effects, or those of its subfolders (one folder an effect)
            got = [p for p in sorted(glob.glob(os.path.join(glob.escape(a), '*.json'))) if _is_effect(p)] or [p for p in sorted(glob.glob(os.path.join(glob.escape(a), '*', '*.json'))) if _is_effect(p)]
        elif os.path.isfile(a): got = [a]
        else: got = [p for p in sorted(glob.glob(a)) if _is_effect(p)]
        if not got: raise fx.FxError('no effect at %s' % a)
        out += got
    return list(dict.fromkeys(os.path.normpath(p) for p in out))


def _pot(im):
    """a power-of-two size (WebGL 1 needs it to repeat or to shrink cleanly), resized band by band: a joint resize would lose the colour under
    alpha 0, which add_hot shows"""
    from PIL import Image
    size = tuple(min(1024, 2 ** int(math.ceil(math.log2(max(1, n)) - 1e-9))) for n in im.size)
    return im if size == im.size else Image.merge('RGBA', [b.resize(size, Image.BILINEAR) for b in im.split()])


def _uri(im):
    b = io.BytesIO(); _pot(im).save(b, 'PNG', optimize=True); return 'data:image/png;base64,' + base64.b64encode(b.getvalue()).decode()


def gather(paths, textures=None):
    """what the page needs: every effect resolved with its camera, and each different sprite once"""
    from lowpoly import fx_render, fx_textures
    out = {'effects': [], 'textures': {}, 'meshes': fx.MESHES, 'grounds': {}, 'stand': {'at': fx.StandRig.AT, 'reach': fx.StandRig.REACH, 'figure': fx_render.FIGURE, 'dummy': fx_render.DUMMY}}
    for g, (ground, sky) in fx_render.GROUNDS.items():
        out['grounds'][g] = {k: [round(c / 255.0, 4) for c in v] for k, v in (('ground', ground), ('sky', sky), ('line', [c * 0.86 if g == 'light' else min(255, c * 1.22 + 4) for c in ground]),
                                                                              ('figure', (104, 106, 114) if g == 'dark' else (150, 150, 154)))}
    cache, keys, slugs = {}, {}, {}
    for p in paths:
        raw = fx.load(p)
        try: E, _ = fx.resolve(raw)
        except fx.FxError as e: raise fx.FxError(['%s: %s' % (p, x) for x in e.errors])
        beside = os.path.join(os.path.dirname(os.path.abspath(p)), 'textures'); folder = textures or (beside if raw.get('textures') and os.path.isdir(beside) else None)
        T = cache.setdefault(folder, fx_render.Textures(folder)); used = {}
        for l in E['layers']:
            fb = l['flipbook']
            for i in fx.sprites(l):
                name = i + ('#%dx%d' % (fb['cols'], fb['rows']) if fb else '')
                if (folder, name) not in keys:
                    im = T.image(i); c, r = (fb['cols'], fb['rows']) if fb else (1, 1); w, h = im.width // c, im.height // r
                    images = [_uri(im.crop((k % c * w, k // c * h, k % c * w + w, k // c * h + h)) if fb else im) for k in range(c * r)]
                    about = (raw.get('textures') or {}).get(i, {}) or fx_textures.SPRITES.get(i, {}); rec = {'images': images, 'tiles': list(about.get('tiles') or [False, False]), 'class': about.get('class', 'custom')}
                    key = next((k for k, v in out['textures'].items() if v == rec), None)         # the same picture from two folders goes in once
                    if key is None: key = '%s@%d' % (name, len(out['textures'])); out['textures'][key] = rec
                    keys[(folder, name)] = key
                used[name] = keys[(folder, name)]
        sim = fx_render.make_sim(E); pc = (E.get('preview') or {}).get('camera') or {}
        cam = fx_render.fit_camera(sim, (E.get('preview') or {}).get('times') or fx_render.pick_times(sim, 12), (256, 256), pc.get('yaw', 35), pc.get('pitch', 35), pc.get('width_m'), pc.get('look_at'))
        s = slug(E['name']); slugs[s] = slugs.get(s, 0) + 1; s += '-%d' % slugs[s] if slugs[s] > 1 else ''
        E.pop('textures'); E.pop('meshes')
        out['effects'].append({'slug': s, 'effect': E, 'textures': used, 'camera': {'yaw': cam.yaw, 'pitch': cam.pitch, 'width_m': round(cam.width, 3), 'look_at': [round(v, 4) for v in cam.look]}})
    out['effects'].sort(key=lambda d: fx.FAMILIES.index(d['effect']['family']))                    # the page's list goes by family
    return out


def _read(name):
    with open(os.path.join(HERE, name), encoding='utf-8') as fh: return fh.read()


def build(paths, out, textures=None, title='Effects'):
    """writes <out>/effects.html; returns its path"""
    data = gather(find(paths), textures)
    esc = title.replace('&', '&amp;').replace('<', '&lt;'); fill = {'TITLE': esc, 'SIM': _read('fx_sim.js'), 'DATA': json.dumps(data, separators=(',', ':')).replace('</', '<\\/')}
    html = re.sub('__(TITLE|SIM|DATA)__', lambda m: fill[m.group(1)], _read('fx_page.html')); os.makedirs(out, exist_ok=True); p = os.path.join(out, 'effects.html')
    with open(p, 'w', encoding='utf-8', newline='\n') as fh: fh.write(html)
    return p


if __name__ == '__main__':
    from lowpoly import fx_cli
    if len(sys.argv) < 2 or sys.argv[1] in ('-h', '--help'): print(__doc__); sys.exit(0 if sys.argv[1:2] in (['-h'], ['--help']) else 2)
    sys.exit(fx_cli.main(['view'] + sys.argv[1:]))

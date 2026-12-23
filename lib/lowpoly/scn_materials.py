"""Materials: whole pictures that repeat, laid on in metres, for walls, roofs, ground, wood and cloth. Needs Pillow only to draw them.

WHY. A tree has one small atlas, each region stretched over one card. A wall is bigger than any picture: it needs a picture that repeats at a fixed size, so that
stones are as big on a tower as on a hut, whatever the piece measures. A material says once how many metres its picture spans; every shape then maps in metres.

  "materials": {"oak": {"motif": "plank", "size": [256, 256], "tile_m": 2.0, "bands": {"beam": [0, 0.4], "board": [0.4, 1]}, "params": {}, "seed": 3, "roughness": 0.9,
                        "tint": {"wood": {"color": "#7a5a3a"}}}}
  a piece says "material": "oak", or "oak/beam" for one band. "library": "../ashwick.mat.json" takes the materials of a file that several species share
  ({"mat_version": 1, "name", "materials", "palette", "sets"}): they keep the library's name, palette and seeds, so ten houses use the same few engine materials.
  A material of the species' own with the same name wins.

SCALE. tile_m is the width of the picture in metres; its height follows from the pixels (256 x 128 at 4 m is 4 x 2 m), so texels are always square.
BANDS repeat along u only; v is held half a texel inside the band. A face taller than its band is an error, never a stretch.
PHASE "world" (default): counted from the base's origin, so pieces side by side in one plane continue each other, and so do kit pieces whose grid is a whole number of tiles.
"piece": from the piece's own pivot.
TINT. A slot is a part of the picture that an engine may recolour per copy without a new material: a channel of a mask picture (r, g, b; what the motif or "tint_file" gives) or "all" of
it. The picture is written with the slot's default colour in it, so it is right without any shader. To recolour, per texel, in the space the engine shades in:
    shade = luminance(base) / luminance(default colour);  rgb = lerp(base, shade * colour, mask)      luminance = .299 r + .587 g + .114 b
Slots of one name in several materials are one choice (all of a sofa's cloth). Default colour null: as painted.

API  load_library(species, folder)   faults(species) -> [text]   resolve(species)   Skin   picture(d, name, set, folder, tints) -> Picture   names(d)   slots(d)"""
import functools, json, math, os, random, sys
from collections import namedtuple

if __name__ == '__main__' or 'lowpoly' not in sys.modules: sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lowpoly import fx, scn_registry as registry  # noqa: E402
from lowpoly.fx import _add, _cross, _dot, _norm, qrot  # noqa: E402

UP = (0.0, 1.0, 0.0)
MATERIAL = {
    'motif': ('str', None, 'what draws it (this or "file"): a tiling picture of materials.py, or a bark, plank, stone or masonry motif of scn_textures.py'),
    'file': ('str', None, 'or a finished picture beside the descriptor, repeating both ways (with bands: along u)'),
    'size': ('vec2', None, 'pixels, powers of two (default: the motif\'s own, 256 x 256 without one)'),
    'tile_m': ('num', None, 'metres the picture\'s width spans (default: the motif\'s own, else 4)'),
    'bands': ('dict', {}, '{name: [v0, v1]}: a trim sheet, its strips from the top of the picture down, 0 to 1'),
    'params': ('dict', {}, 'the motif\'s own numbers'),
    'palette': ('dict', {}, 'its colours by name, over the species\''),
    'seed': ('int', None, 'another drawing of the same motif (default: from its name)'),
    'grain': (('u', 'v', 'none'), None, 'the way boards or fibres run in the picture (default: the motif\'s own; bands: u)'),
    'phase': (('world', 'piece'), 'world', 'world: neighbours in one plane continue each other; piece: from each piece\'s own pivot'),
    'roughness': ('num', 1, '1 dull, 0 a mirror'),
    'alpha': (('opaque', 'mask', 'blend'), None, 'default: mask for a motif with holes, else opaque'),
    'cutoff': ('num', 0.5, 'the alpha test'),
    'two_sided': ('bool', None, 'drawn from both sides (default: unless opaque)'),
    'tint': ('dict', {}, '{slot: {"color": "#rrggbb", "channel": "r" / "g" / "b" / "all", "about"}}, or {slot: "#rrggbb"}: what an engine may recolour per copy. Default channel: the one the motif gives a slot of that name, else all'),
    'tint_file': ('str', None, 'with "file": the mask picture, a channel a slot'),
    'about': ('str', '', ''),
}
SWAP = ('motif', 'file', 'params', 'palette', 'seed', 'roughness', 'tint', 'tint_file', 'about')             # what a texture set may change: never what the UVs were made for
SLOT = ('color', 'channel', 'about')
Picture = namedtuple('Picture', 'image mask height tints')                                                  # RGBA; RGB or None; L or None; {slot: {'color', 'channel'}}


def _errors(x):
    from lowpoly import scenery
    return scenery.ScnError(x)


def motif_of(name):
    """one table for both sorts of motif, or None"""
    registry.load('materials')
    if name in registry.MOTIFS: return registry.MOTIFS[name]
    from lowpoly import scn_textures
    m = scn_textures.MOTIFS.get(name)
    if not m or not (scn_textures.tiles(name) or m['cut']): return None
    return dict(about=m['about'], params=m['args'], size=(256, 256), tile_m=4.0 if m['frame'] == 'solid' else 1.5, grain='v' if m['frame'] == 'strip' else None, colours={}, tint=(), cls=m['class'], target={}, cut=m['cut'], paint=None, file='scn_textures.py')


def motifs():
    registry.load('materials')
    from lowpoly import scn_textures
    return list(registry.MOTIFS) + [n for n in scn_textures.MOTIFS if n not in registry.MOTIFS and motif_of(n)]


# ------------------------------------------------------------------ reading and checking
def load_library(species, folder):
    """the species with its library's materials beside its own, the library noted as {"file", "name", "materials", "palette", "sets"}"""
    f = species.get('library')
    if not isinstance(f, str): return species
    try: L = fx.load(os.path.join(folder, f))
    except fx.FxError as e: raise _errors([x.replace('effect not found', 'library: not found') for x in e.errors])
    if not isinstance(L, dict) or L.get('mat_version') != 1 or not isinstance(L.get('name'), str) or not isinstance(L.get('materials'), dict): raise _errors('library %s: {"mat_version": 1, "name", "materials": {...}}' % f)
    more = set(L) - {'mat_version', 'name', 'about', 'materials', 'palette', 'sets'}
    if more: raise _errors('library %s: unknown key %r' % (f, sorted(more)[0]))
    own = species.get('materials') or {}; here = os.path.dirname(f).replace('\\', '/'); mats = {}
    if not isinstance(own, dict): return species
    for n, m in L['materials'].items(): mats[n] = dict(m, **{k: (here + '/' if here else '') + m[k] for k in ('file', 'tint_file') if isinstance(m.get(k), str)}) if isinstance(m, dict) else m
    return dict(species, materials=dict(mats, **own), library={'file': f, 'name': L['name'], 'materials': [n for n in mats if n not in own], 'palette': L.get('palette') or {}, 'sets': L.get('sets') or {}})


def split(ref): a, _, b = ref.partition('/'); return a, b or None


def ref_fault(ref, mats):
    from lowpoly.scenery import _near
    n, b = split(ref)
    if n not in mats: return 'no material %r%s' % (n, _near(n, mats))
    bands = mats[n].get('bands') if isinstance(mats[n], dict) else None
    if b and b not in (bands or {}): return 'the material %r has no band %r%s' % (n, b, _near(b, bands or {}))


def _slot_faults(tint, m, w, err):
    for s, t in tint.items():
        t = {'color': t} if isinstance(t, str) else t
        if not s or not isinstance(t, dict) or set(t) - set(SLOT): err.append('%s.tint.%s: "#rrggbb" or {"color", "channel", "about"}' % (w, s)); continue
        c = t.get('color')
        if c is not None and not (isinstance(c, str) and fx._iscol(c)): err.append('%s.tint.%s.color: "#rrggbb", got %s' % (w, s, json.dumps(c)[:40]))
        elif c is not None and _lum([int(c[k:k + 2], 16) for k in (1, 3, 5)]) < 20: err.append('%s.tint.%s.color: too dark to recolour from: the shade is what is left after dividing by it. Take a lighter default' % (w, s))
        ch = t.get('channel')
        if ch not in (None, 'r', 'g', 'b', 'all'): err.append('%s.tint.%s.channel: r, g, b or all' % (w, s))
        elif ch in ('r', 'g', 'b') and not m.get('tint_file') and 'rgb'.index(ch) >= len((motif_of(m.get('motif')) or {}).get('tint') or ()): err.append('%s.tint.%s: nothing gives a mask in channel %s' % (w, s, ch))


def one_fault(m, w, err):
    from lowpoly.scenery import _near, _check
    if not _check(MATERIAL, m, w, err): return
    mo = m.get('motif'); M = motif_of(mo) if mo else None
    if bool(mo) == bool(m.get('file')): err.append('%s: a "motif" or a "file"' % w)
    elif mo and not M: err.append('%s.motif: no tiling motif %r%s%s' % (w, mo, _near(mo, motifs()), registry.broken()))
    if m.get('bands') and (M or {}).get('grain') == 'v': err.append('%s.bands: bands run along the picture, and the boards or fibres of %s run up it: a trim motif, or no bands' % (w, mo))
    if m.get('size') and any(v != int(v) or int(v) & (int(v) - 1) or not 8 <= v <= 2048 for v in m['size']): err.append('%s.size: powers of two, 8 to 2048' % w)
    if m.get('tile_m') is not None and not 0 < m['tile_m'] <= 100: err.append('%s.tile_m: over 0, at most 100' % w)
    for k in ('roughness', 'cutoff'):
        if m.get(k) is not None and not 0 <= m[k] <= 1: err.append('%s.%s: 0 to 1' % (w, k))
    for b, v in (m.get('bands') or {}).items():
        if fx._bad('vec2', v) or not 0 <= v[0] < v[1] <= 1 or '/' in b or not b: err.append('%s.bands.%s: [v0, v1] inside 0 to 1, from the top' % (w, b))
    for k, v in (m.get('params') or {}).items():
        if M and k not in M['params']: err.append('%s.params.%s: %s has %s' % (w, k, mo, ', '.join(M['params']) or 'no params'))
        elif not fx._isnum(v): err.append('%s.params.%s: a number' % (w, k))
    for k, v in (m.get('palette') or {}).items():
        from lowpoly import scn_textures
        if k == 'from':
            if not isinstance(v, str) or v not in scn_textures.PALETTES: err.append('%s.palette.from: no palette %r%s' % (w, v, _near(str(v), scn_textures.PALETTES)))
        elif not (isinstance(v, str) and fx._iscol(v)): err.append('%s.palette.%s: "#rrggbb", got %s' % (w, k, json.dumps(v)[:40]))
    if m.get('tint_file') and not m.get('file'): err.append('%s.tint_file: goes with "file"' % w)
    _slot_faults(m.get('tint') or {}, m, w, err)


def faults(sp):
    from lowpoly.scenery import _near
    err = []; mats = sp.get('materials') or {}
    if isinstance(sp.get('library'), str): return ['library: read the species with scenery.load(path), which brings the shared materials in']
    for n, m in mats.items():
        w = 'materials.%s' % n
        if not n or '/' in n: err.append('%s: a name without "/"' % w)
        if not isinstance(m, dict): err.append('%s: must be an object' % w); continue
        one_fault(m, w, err)
    lib = (sp.get('library') or {}).get('sets') or {}
    for where, sets in (('textures.sets', (sp.get('textures') or {}).get('sets') or {}), ('library.sets', lib)):
        for s, x in sets.items():
            for n, o in ((x.get('materials') or {}) if isinstance(x, dict) else {}).items():
                w = '%s.%s.materials.%s' % (where, s, n)
                if n not in mats: err.append('%s: no material of that name%s' % (w, _near(n, mats))); continue
                if not isinstance(o, dict): err.append('%s: must be an object' % w); continue
                bad = [k for k in o if k not in SWAP]
                if bad: err.append('%s.%s: a set cannot change it, the pieces are mapped for it (it may change %s)' % (w, bad[0], ', '.join(SWAP)))
                elif isinstance(mats[n], dict): one_fault(swapped(mats[n], o), w, err)
    return err


def swapped(m, o):
    """a material with a set's changes: a new picture drops the old one's own settings"""
    m = dict(m)
    if o.get('motif') or o.get('file'):
        for k in ('motif', 'file', 'params', 'tint_file'): m.pop(k, None)
        if o.get('file') is None and not o.get('tint'): m['tint'] = {s: ({'color': t} if isinstance(t, str) else {k: v for k, v in t.items() if k != 'channel'}) for s, t in (m.get('tint') or {}).items()}
    return dict(m, **o)


def filled(name, m):
    """every default written out"""
    from lowpoly.scenery import _fill, stream
    m = _fill(MATERIAL, m); M = motif_of(m['motif']) if m['motif'] else {}; M = M or {}
    m['size'] = [int(x) for x in m['size'] or M.get('size') or (256, 256)]; m['tile_m'] = float(m['tile_m'] or M.get('tile_m') or 4.0); m['seed'] = stream(name) & 0xffff if m['seed'] is None else m['seed']; m['params'] = dict(M.get('params') or {}, **m['params'])
    m['grain'] = 'u' if m['bands'] else {'none': None}.get(m['grain'], m['grain']) if m['grain'] else M.get('grain'); m['alpha'] = m['alpha'] or ('mask' if M.get('cut') else 'opaque'); m['two_sided'] = m['alpha'] != 'opaque' if m['two_sided'] is None else m['two_sided']; T = {}
    for s, t in m['tint'].items(): t = {'color': t} if isinstance(t, str) else t; T[s] = {'color': t.get('color'), 'channel': t.get('channel') or ('rgb'[M['tint'].index(s)] if s in M.get('tint', ()) else 'all'), 'about': t.get('about', '')}
    m['tint'] = T; return m


def resolve(d): d['materials'] = {n: filled(n, m) for n, m in d['materials'].items()}


def names(d):
    """the materials by index, as in a mesh's M: '' is the species' atlas, when it has regions"""
    return ([''] if d['textures']['regions'] or not d['materials'] else []) + list(d['materials'])


def sets(d):
    """the texture sets a species can have: its own and its library's"""
    return list(dict.fromkeys(list(((d.get('textures') or {}).get('sets')) or {}) + list(((d.get('library') if isinstance(d.get('library'), dict) else {}) or {}).get('sets') or {})))


def slots(d):
    """{slot: {'color', 'materials': [names], 'about'}}"""
    out = {}
    for n, m in d['materials'].items():
        for s, t in m['tint'].items(): x = out.setdefault(s, {'color': t['color'], 'materials': [], 'about': t['about']}); x['materials'].append(n); x['color'] = x['color'] or t['color']
    return out


# ------------------------------------------------------------------ laying a picture on
class Skin:
    """a material (or one band) as a builder uses it. Metres in, picture coordinates out; points and normals are in the piece's own space"""
    def __init__(self, ref, m, at=(0.0, 0.0, 0.0), q=(0.0, 0.0, 0.0, 1.0)):
        self.ref = ref; self.name, self.band = split(ref); self.m, self.at, self.q = m, at, q; W, H = m['size']; self.tile = (m['tile_m'], m['tile_m'] * H / float(W)); self.px_m = W / m['tile_m']; self.cut = m['alpha'] == 'mask'; self.grain = m['grain']; self.world = m['phase'] == 'world'
        self.v0, self.v1 = m['bands'][self.band] if self.band else (0.0, 1.0); self.height = (self.v1 - self.v0) * self.tile[1]; self._half = 0.5 / H if self.band else 0.0       # height: metres from the foot of the band to its top

    def uv(self, right, up):
        """right along the picture, up from its foot (or the band's)"""
        v = self.v1 - up / self.tile[1]
        if self.band:
            if not -1e-4 <= up <= self.height + 1e-4: raise _errors('material %s: %.2f m up, and the band is %.2f m high: use a higher band, or the whole picture' % (self.ref, up, self.height))
            v = min(self.v1 - self._half, max(self.v0 + self._half, v))
        return right / self.tile[0], v

    def fit(self, u, v): """0 to 1 each way, once: for a card"""; return u, self.v0 + (self.v1 - self.v0) * v

    def axes(self, n):
        """(right, up) in the plane of a face that looks along n: level, and up the slope. A level face: +X and -Z"""
        if abs(n[1]) > 0.9999: return (1.0, 0.0, 0.0), (0.0, 0.0, -1.0 if n[1] > 0 else 1.0)
        r = _norm(_cross(UP, n)); return r, _cross(n, r)

    def _in(self, p, n): return (_add(self.at, qrot(self.q, p)), _norm(qrot(self.q, n))) if self.world else (p, n)

    def plane(self, p, n):
        """a corner of a flat face, true to scale at any slope; coplanar faces continue each other"""
        p, n = self._in(p, n); r, u = self.axes(n); return self.uv(_dot(p, r), _dot(p, u))

    def box(self, p, n):
        """from the axis n looks along most: joins up over a bent or lumpy surface, at the cost of up to 1.4 times stretch where it faces between two axes"""
        p, n = self._in(p, n); j = max(range(3), key=lambda k: abs(n[k])); r, u = self.axes(tuple(math.copysign(1.0, n[j]) if k == j else 0.0 for k in range(3))); return self.uv(_dot(p, r), _dot(p, u))

    def along(self, a, b):
        """a metres along the grain, b across it (from 0 to at most .height on a band). No grain: a goes up the picture"""
        return self.uv(a, b) if self.grain == 'u' else self.uv(b, a)

    def slice(self, R, across):
        """where a strip this wide may start, across the grain: another one for each beam"""
        if not self.band: return R(0, self.tile[1] if self.grain == 'u' else self.tile[0])
        if across > self.height + 1e-4: raise _errors('material %s: a face %.2f m wide, and the band is %.2f m high: use a higher band, or the whole picture' % (self.ref, across, self.height))
        return R(0, max(0.0, self.height - across))


# ------------------------------------------------------------------ drawing
def _lum(c): return .299 * c[0] + .587 * c[1] + .114 * c[2]


def _hex(c): return '#%02x%02x%02x' % tuple(max(0, min(255, int(x + .5))) for x in c)


def _palette(motif, dicts):
    """the motif's own colours under everything the dicts name; a dict with "from" starts from that season"""
    from lowpoly import scn_textures
    p = {}
    for d in dicts: p = dict(d) if d.get('from') else dict(p, **d)
    C, tr = scn_textures.colours(p); said = set(p) | set(scn_textures.PALETTES[p['from']]['colours'] if p.get('from') else ())
    for n, h in motif['colours'].items():
        if n not in said: C[n] = scn_textures._rgb(h)
    return C, tr, p


@functools.lru_cache(64)
def _painted(name, w, h, dicts, params, seed):
    from PIL import Image
    from lowpoly import scn_textures
    M = motif_of(name); C, tr, p = _palette(M, json.loads(dicts)); a = json.loads(params)
    if M['paint'] is None: return scn_textures.paint(name, (w, h), p, a, seed), None, None
    out = M['paint'](w, h, random.Random('%s/%d' % (name, seed)), C, a); out = out if isinstance(out, dict) else {'image': out}; im = out['image'].convert('RGBA')
    for k in ('image', 'tint', 'height'):
        if out.get(k) is not None and out[k].size != (w, h): raise _errors('motif %s: its %s is %s, not %s' % (name, k, out[k].size, (w, h)))
    if M['tint'] and out.get('tint') is None: raise _errors('motif %s: names the slots %s and gives no "tint" picture' % (name, ', '.join(M['tint'])))
    return im, out['tint'].convert('RGB') if out.get('tint') is not None else None, out['height'].convert('L') if out.get('height') is not None else None


def recolour(im, mask, colour, default=None):
    """(the picture with the masked part in this colour, the colour it had). default: what its light is measured against (else its lit parts there: the mean colour, as bright as its brightest
    fifth begins, so that a colour comes out as named where the light falls, and a pale one doesn't burn out). The engine's formula, in Pillow"""
    from PIL import Image, ImageStat
    rgb = im.convert('RGB'); g = im.convert('L')
    if default is None:
        if not mask.getbbox(): return im, (128, 128, 128)
        on = mask.point([0] * 128 + [255] * 128); on = on if on.getbbox() else mask; h, k, i = g.histogram(on), 0, 256
        while i and k < 0.2 * sum(h): i -= 1; k += h[i]
        c = ImageStat.Stat(rgb, on).mean; f = max(1, i) / max(1.0, _lum(c)); default = [min(255.0, x * f) for x in c]
    if colour is None: return im, default
    k = 1.0 / max(1.0, _lum(default)); new = Image.merge('RGB', [g.point([min(255, int(i * k * c + .5)) for i in range(256)]) for c in colour]); out = Image.composite(new, rgb, mask).convert('RGBA'); out.putalpha(im.getchannel('A')); return out, default


def material(d, name, set=None):
    """(the material as a texture set has it, the palettes that go over each other, is it the library's)"""
    lib = d.get('library') if isinstance(d.get('library'), dict) else {}; shared = name in (lib.get('materials') or ()); m = d['materials'][name]; tx = d['textures']; x = ((lib.get('sets') or {}) if shared else tx['sets']).get(set) or {}
    o = (x.get('materials') or {}).get(name) or (((tx['sets'].get(set) or {}).get('materials') or {}).get(name) if shared else None)
    if o: raw = swapped(m, o); raw = {k: v for k, v in raw.items() if v is not None}; raw['grain'] = m['grain'] or 'none'; m = filled(name, raw)
    return m, [p for p in ((lib.get('palette') if shared else tx['palette']), x.get('palette'), m['palette']) if p], shared and not ((tx['sets'].get(set) or {}).get('materials') or {}).get(name)


def picture(d, name, set=None, folder=None, tints=None):
    """d: a RESOLVED species. tints: {slot: "#rrggbb"}, instead of the default colours"""
    from PIL import Image
    if set is not None and set not in sets(d): raise KeyError('no texture set %r (have: %s)' % (set, ', '.join(sets(d)) or 'none'))
    m, pal, _ = material(d, name, set)
    if m['file']:
        def opened(f, mode):
            try:
                with Image.open(os.path.join(folder or '.', f)) as im: return im.convert(mode)
            except OSError as e: raise _errors('materials.%s: %s' % (name, e))
        im = opened(m['file'], 'RGBA'); mask = opened(m['tint_file'], 'RGB').resize(im.size) if m['tint_file'] else None; high = None
        if abs(im.width * m['size'][1] - im.height * m['size'][0]) > 1e-6: raise _errors('materials.%s: %s is %d x %d; "size" has another shape, and the pieces are mapped for that' % (name, m['file'], *im.size))
    else: im, mask, high = _painted(m['motif'], *m['size'], json.dumps(pal), json.dumps(m['params'], sort_keys=True), m['seed'])
    T = {}
    for s, t in m['tint'].items():
        k = Image.new('L', im.size, 255) if t['channel'] == 'all' else mask.getchannel('rgb'.index(t['channel'])); want = (tints or {}).get(s) or t['color']; rgb = want and [int(want[j:j + 2], 16) for j in (1, 3, 5)]
        im, was = recolour(im, k, rgb); T[s] = {'color': want or _hex(was), 'channel': t['channel']}
    return Picture(im.copy(), mask if any(t['channel'] != 'all' for t in T.values()) else None, high, T)

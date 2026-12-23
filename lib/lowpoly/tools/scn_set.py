"""The second gallery page: what is made of several materials and moving parts, and what stands together. lp scn view and scn_view.py call it; needs Pillow.

Takes species with materials or nodes (houses, furniture, kits), scenes (lp scn scene: "scene_version") and patches of ground (lp ter: "ter_version"), in any mix, and writes <out dir>/sets.html:
one self-contained file (WebGL 1, no network). A kit shows its pieces one by one and each of its layouts as a scene.
On the page: what hides (a roof, a storey) as boxes, what opens as sliders, each tint slot as a colour, for everything or for one thing; colliders, walk surfaces, snaps and sockets as lines;
triangles, back faces as an engine leaves them out, the 1.8 m figure. Opens on #<name-in-dashes>.
Two formulas are held to their Python originals: the tint is scn_materials.recolour (light = brightness / the default colour's brightness; the masked part takes light * colour), and the ground is the
BLEND contract in terrain.py. Both work on the stored pictures' own values, as the previews do.

  read(path) -> ('species' | 'scene' | 'ground', data) or None for anything else       build(paths, out, title) -> path"""
import array, base64, json, math, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
if __name__ == '__main__' or 'lowpoly' not in sys.modules: sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from lowpoly import fx, scenery, scn_materials, scn_scene  # noqa: E402


def read(path):
    """what a file is to this page; None: not for it (a plant or a rock goes to the page that grows it)"""
    try: d = fx.load(path)
    except fx.FxError: return None
    if not isinstance(d, dict): return None
    if d.get('scene_version'): return 'scene', d
    if d.get('ter_version') and d.get('kind', 'patch') == 'patch': return 'ground', d
    return ('species', d) if 'bases' in d and any(d.get(k) for k in ('materials', 'nodes', 'after')) else None


def _b64(kind, L): return base64.b64encode(array.array(kind, L).tobytes()).decode()


def _corners(m, colour=True):
    """position, normal, uv, colour: 12 floats a corner; and the triangles"""
    V = []; C = m.get('C') if colour else None
    for i, p in enumerate(m['P']): c = C[i] if C else (1.0, 1.0, 1.0, 1.0); V += [*p, *m['N'][i], *(m['UV'][i] if m.get('UV') else (0.0, 0.0)), *c, *((1.0,) if len(c) == 3 else ())]
    return {'v': _b64('f', V), 't': _b64('I', [i for t in m['T'] for i in t])}


class Book:
    """what the items of a page share: pictures, materials and models, each once"""
    def __init__(self): self.pictures, self.materials, self.models, self._mat, self._mod, self._sp = {}, [], [], {}, {}, {}

    def picture(self, im, cut=None):
        """its name. cut: the alpha test of a cut-out, whose smaller levels are made here so that leaves keep their size; else one level, and the page makes the rest"""
        from lowpoly.tools import scn_view
        from lowpoly.tools.fx_view import _uri
        import hashlib
        k = hashlib.sha1(repr((im.mode, im.size, cut)).encode() + im.tobytes()).hexdigest()[:12]
        if k not in self.pictures: self.pictures[k] = [_uri(im)] if cut is None else [_uri(m) for m in scn_view.mips(im, cut, 'mask')]
        return k

    def material(self, sp, n, set, folder, where):
        key = where, n, set
        if key not in self._mat:
            from lowpoly import scn_textures
            if n:
                m, _, _ = scn_materials.material(sp.d, n, set); Q = scn_materials.picture(sp.d, n, set, folder); im, a, cut, two = Q.image, m['alpha'], m['cutoff'], m['two_sided']; T = [dict(slot=s, color=t['color'], channel=t['channel']) for s, t in Q.tints.items()]; mask = Q.mask
            else: x = sp.d['textures']; im = scn_textures.atlas(sp.d, set if set in x['sets'] else None, folder); a, cut, two, T, mask = x['surface'], x['cutoff'], True, [], None
            row = {'name': n or 'atlas', 'picture': self.picture(im.convert('RGB') if a == 'opaque' else im, cut if a == 'mask' else None), 'alpha': a, 'cut': cut if a == 'mask' else None, 'two': two, 'tints': T, 'mask': self.picture(mask) if mask else None}
            self._mat[key] = len(self.materials); self.materials.append(row)
        return self._mat[key]

    def model(self, sp, inst, set, folder, where):
        """an instance as the page draws it: a list of corners for each node and material"""
        key = where, set, inst.seed, inst.base
        if key not in self._mod:
            if sp.rich:
                m = inst.whole(); G = scenery.groups_of(m); mats = [self.material(sp, n, set, folder, where) if any(a == i for _, a, _ in G) else None for i, n in enumerate(sp.mats)]
                N = [{'name': x.name, 'key': x.key, 'parent': x.parent, 'pivot': x.pivot, 'axis': x.axis, 'move': x.move, 'range': [v * (x.reach if x.move == 'slide' else 1) for v in x.range] if x.move else None, 'state': x.state * (x.reach if x.move == 'slide' else 1), 'hide': bool(x.hide), 'shown': bool(x.shown), 'about': x.about} for x in inst.nodes]
                B = sp.bases[inst.base]; marks = [{'name': k['name'], 'at': k['at'], 'q': k['q'], 'size': k['size'], 'node': inst._own.get(k['node'], 0) if k['node'] else 0, **{a: k['extras'][a] for a in ('polygon', 'holes', 'points', 'triangles') if k['extras'].get(a)}} for k in inst.marks()] + [{'name': 'socket.' + s.group, 'at': s.pos, 'q': s.q, 'size': [1, 1, 1], 'node': inst._own.get(s.node, 0) if s.node else 0} for s in B.sockets]
            else: m = inst.mesh(); G = [(0, 0, m)]; mats = [self.material(sp, '', set, folder, where)]; N = [{'name': 'body', 'key': 'body', 'parent': None, 'pivot': [0, 0, 0], 'axis': [0, 1, 0], 'move': None, 'range': None, 'state': 0, 'hide': False, 'shown': True, 'about': ''}]; marks = []
            P = m['P'] or [(0, 0, 0)]; self._mod[key] = len(self.models)
            self.models.append({'nodes': N, 'prims': [dict(_corners(g), node=n, mat=mats[a]) for n, a, g in G], 'marks': marks, 'box': [[f(p[j] for p in P) for j in range(3)] for f in (min, max)], 'n': len(m['T'])})
        return self._mod[key]

    def species(self, path):
        if path not in self._sp: self._sp[path] = scenery.Species(scenery.load(path))
        return self._sp[path]


def _matrix(q, s, t):
    X = [fx.qrot(q, e) for e in ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))]; return [v for x in X for v in (*(c * s for c in x), 0.0)] + [*t, 1.0]


def _thing(B, z, id=None, extra=None):
    """a scn_scene.Thing for the page"""
    t = z.t; S = {}
    for n, v in t['state'].items():
        for x in z.inst.nodes:
            if n in (x.name, x.key) and x.move: S[x.name] = (max(x.range, key=abs) if v == 'open' else v) * (x.reach if x.move == 'slide' else 1)
    return dict({'id': id or z.id, 'model': B.model(z.sp, z.inst, t['set'], z.folder, os.path.join(z.folder, z.t['species'])), 'M': _matrix(z.q, z.scale, z.pos), 'tint': t['tint'], 'state': S, 'hide': [x.name for x in z.inst.nodes if x.name in t['hide'] or x.key in t['hide']]}, **(extra or {}))


def _scene(B, d, folder, name=None):
    from lowpoly import scn_render
    S = scn_scene.Scene(d, folder); f = scn_scene.floor(S.d, folder); out = {'things': [_thing(B, z) for z in S.things]}
    if f: g = d['ground']; r, _ = scenery.resolve({'scn_version': 1, 'name': 'g', 'kind': 'building', 'bases': {}, 'materials': {'ground': g}}, check=False); out['floor'] = dict(_corners(f[0]), picture=B.picture(scn_materials.picture(r, 'ground', None, folder).image.convert('RGB')))
    out['stand'] = scn_render.beside([z.mesh for z in S.things], 35); return out


def _ground(B, d, folder):
    from lowpoly import scn_materials as _, scn_render, ter_render, terrain  # noqa: F401
    from lowpoly.fx import hash32, rnd
    P = terrain.Patch(d); r = P.d; W = P.world; L = ter_render.pictures(r, None, folder); m = P.mesh; whole = m.part(lambda i: True); c = terrain.constants(r); things = []
    G = {'mesh': _corners(whole), 'layers': [{'name': n, 'picture': B.picture(p), 'tile_m': p.info.get('tile_m', 4.0)} for n, p in zip(r['layers'], L)], 's': c['s'], 'k': c['k'], 'm': c['m'], 'drift': r['drift']['amount'], 'noise': B.picture(ter_render.noise_png()), 'drift_picture': B.picture(ter_render.drift_png()),
         'walk': _corners(P.walk(), False), 'collide': _corners(P.collide(), False), 'n': len(m.T), 'box': [[f(p[j] for p in m.P) for j in range(3)] for f in (min, max)],
         'water': [dict(_corners(s.part(lambda i: True), False), colour=[int(w.w['colour'][i:i + 2], 16) / 255.0 for i in (1, 3, 5)] + [w.w['alpha']]) for w, s in P.water if s.T]}
    kept = {}
    for s in r['stands']:
        g = s['species'] and P.at(*s['at'])
        if g: things.append(_thing(B, scn_scene.Thing({k: s[k] for k in ('id', 'species', 'at', 'yaw_deg', 'seed', 'base', 'set', 'hide', 'state')}, folder, kept, (s['at'][0], g['y'], s['at'][1])), s['id']))
    for name, q in r['scatter'].items():                                                       # the same draws as ter_render.dress
        S = [(x, 1.0) if isinstance(x, str) else (x[0], x[1]) for x in q['species']]
        for i, p in enumerate(P.place(name) if S else ()):
            f = os.path.join(folder, S[scenery._weighted(rnd(p['seed'], 5, 0, 0), [w for _, w in S])][0]); sp = B.species(f); a = scenery.assemble(sp, p['seed'] % max(1, min(6, sp.d['variants']))); k = B.model(sp, a, None, os.path.dirname(f), f)
            a.pose = scenery.assemble(sp, hash32(p['seed'], 6, 0, 0)).pose; E = a.posed(tuple(p['pos']), mesh={'P': [(0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)], 'N': [(0.0, 1.0, 0.0)] * 4, 'UV': [(0.0, 0.0)] * 4, 'C': None, 'T': [], 'cut': [], 'own': []})['P']
            things.append({'id': '%s.%02d' % (name, i), 'model': k, 'M': [v for e in E[1:] for v in (*fx._sub(e, E[0]), 0.0)] + [*E[0], 1.0], 'tint': {}, 'state': {}, 'hide': []})
    x, z = W.x0 + W.X / 2, W.z0 + W.Z / 2; g = P.at(x, z); return {'things': things, 'ground': G, 'stand': [x, g['y'] if g else 0, z]}


def _fail(path, e): raise fx.FxError(['%s: %s' % (path, x) for x in getattr(e, 'errors', [str(e)])])


def gather(paths):
    from lowpoly import fx_render, scn_render
    B = Book(); I = []; slugs = {}
    def put(name, group, about, **k):
        s = scenery.slug(name); slugs[s] = slugs.get(s, 0) + 1; I.append(dict({'name': name, 'slug': s + ('-%d' % slugs[s] if slugs[s] > 1 else ''), 'group': group, 'about': about or ''}, **k))
    for p in paths:
        kind, d = read(p) or (None, None); folder = os.path.dirname(os.path.abspath(p))
        try:
            if kind == 'scene': put(d.get('name') or 'scene', 'Scenes', d.get('about'), **_scene(B, d, folder))
            elif kind == 'ground': put(d.get('name') or 'ground', 'Ground', d.get('about'), **_ground(B, d, folder))
            elif kind == 'species':
                sp = B.species(p); V = []; r = sp.d; own = bool(r['groups'] or r['after'])
                for b in sp.bases:
                    for s in range(min(6, r['variants']) if own else 1):
                        t = {'species': os.path.basename(p), 'base': b, 'seed': s}; z = scn_scene.Thing(dict(t, id=b), folder, {os.path.join(folder, t['species']): sp}); V.append({'label': (b if len(sp.bases) > 1 else '') + (' seed %d' % s if own else ''), 'thing': _thing(B, z, b), 'stand': scn_render.beside([z.mesh], 35)})
                put(r['name'], 'Kits' if r['kind'] == 'kit' else r['kind'].capitalize() + 's', r['about'], variants=V)
                if r.get('kit'):
                    from lowpoly import kit
                    for n, L in r['kit']['layouts'].items(): S, _ = kit.scene(os.path.basename(p), L, n, r['kit']); put('%s: %s' % (r['name'], n), 'Kits', L.get('about'), **_scene(B, S, folder))
        except (fx.FxError, OSError) as e: _fail(p, e)
    return {'items': I, 'pictures': B.pictures, 'materials': B.materials, 'models': B.models, 'figure': fx_render.FIGURE, 'light': {'sun': scn_render.SUN, 'sun_c': scn_render.SUN_C, 'sky_c': scn_render.SKY_C, 'earth_c': scn_render.EARTH_C}, 'back': [x / 255.0 for x in scn_render.SKY_BACK], 'plain': [x / 255.0 for x in scn_render.GROUND]}


def _round(x): return round(x, 6) if isinstance(x, float) else [_round(v) for v in x] if isinstance(x, (list, tuple)) else {k: _round(v) for k, v in x.items()} if isinstance(x, dict) else x


def build(paths, out, title='Sets'):
    from lowpoly.tools import scn_view as V
    data = _round(gather(paths)); fill = {'TITLE': title.replace('&', '&amp;').replace('<', '&lt;'), 'SIM': V._read('fx_sim.js'), 'DATA': json.dumps(data, separators=(',', ':')).replace('</', '<\\/')}
    html = re.sub(r'__(TITLE|SIM|DATA|STYLE|FX:(\w+))__', lambda m: V._shared(m.group(2) or 'STYLE') if m.group(2) or m.group(1) == 'STYLE' else fill[m.group(1)], V._read('scn_set_page.html')); os.makedirs(out, exist_ok=True); p = os.path.join(out, 'sets.html')
    with open(p, 'w', encoding='utf-8', newline='\n') as fh: fh.write(html)
    return p

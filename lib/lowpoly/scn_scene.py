"""Several things together, each where it is put: a corner of an inn, a set of furniture, a kit's pieces laid out. Data and maths; Pillow only for the pictures.

WHY. A piece is judged alone, but it is seen beside others: their scale, their colours and their pixels a metre must agree. lp scn grove throws plants about; this sets things down.

  {"scene_version": 1, "name": "Snug", "ground": {"motif": "flagstone"}, "size_m": [6, 5],
   "things": [{"id": "table", "species": "table.json", "at": [0, 0]},
              {"species": "bottle.json", "on": "table", "at": [0.3, 0.1], "yaw_deg": 40},
              {"species": "house.json", "at": [6, 0], "hide": ["roof"], "state": {"door": "open"}, "tint": {"wood": "#6a4a30"}}]}

  s = load(path)     faults(s)     S = Scene(s, folder)
  S.things          [Thing]: .id .inst (scenery.Instance) .pos .q .scale .mesh (where it stands, as the state and hide ask) .tex() .top(x, z)
  S.places()        what an engine needs: [{'id', 'species', 'pos', 'q', 'scale', 'seed', 'base', 'set', 'tint', 'hide', 'state', 'on'}]
  sheet(S, out)     scene.png: the game camera from four sides, closer, and at eye level

A thing is not rolled: it stands as its species is drawn, turned by yaw_deg, at the seed given. "on" lays it on the highest surface of an earlier thing at that place, so a jug follows its table when
the table's height changes. thing() is also what lp ter puts on its "stands"."""
import json, math, os, sys

if __name__ == '__main__' or 'lowpoly' not in sys.modules: sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lowpoly import fx, scenery, scn_materials  # noqa: E402
from lowpoly.fx import _add, _mul, qrot  # noqa: E402

SCENE = {
    'scene_version': ('int', None, '1'), 'name': ('str', None, 'its own name'), 'about': ('str', '', ''),
    'ground': ('dict', None, 'a material as in a species, lying flat under everything; none: plain earth'), 'size_m': ('vec2', [8, 8], 'how much of it, round the middle'),
    'things': ('list', None, 'what stands there, in order: "on" names an earlier one'),
    'yard': ('dict', None, 'the open ground between its walls, for lp compose (space.from): {"rect": [x, z, width, depth], "doors", "solid"} as in profiles/places/FORMAT.md, from that corner. lp build writes it'),
}
THING = {
    'id': ('str', None, 'a name for "on" (default: the file\'s, numbered from the second on)'), 'species': ('str', None, 'a file, from the scene\'s folder'), 'at': ('vec2', [0, 0], '[x, z]'), 'on': ('str', None, 'lies on this thing, at that place'),
    'lift_m': ('num', 0, 'over the ground, or over what it lies on'), 'yaw_deg': ('num', 0, 'turned about its pivot: 90 brings its front (+Z) round to +X'), 'q': ('nums', None, 'turned freely instead, a quaternion x y z w: what has fallen over'), 'scale': ('num', 1, ''), 'seed': ('int', 0, ''), 'base': ('str', None, 'which of its bases'),
    'set': ('str', None, 'its texture set'), 'tint': ('dict', {}, '{slot: "#rrggbb"}'), 'hide': ('strs', [], 'nodes to leave out'), 'state': ('dict', {}, '{node: degrees, metres or "open"}'),
}


class SceneError(scenery.ScnError): pass


def load(path):
    try: return fx.load(path)
    except fx.FxError as e: raise SceneError([x.replace('effect not found', 'scene not found') for x in e.errors])


def faults(s):
    err = []
    if not isinstance(s, dict): return ['scene: must be an object']
    fx._check(SCENE, s, 'scene', err)
    if s.get('scene_version') != 1: err.append('scene.scene_version: 1')
    if not s.get('name'): err.append('scene.name: give it a name of its own')
    if not s.get('things'): err.append('scene.things: at least one')
    if err: return err
    if s.get('ground'): err += [e.replace('species.materials.ground', 'scene.ground') for e in scn_materials.faults({'scn_version': 1, 'name': 'g', 'materials': {'ground': s['ground']}})]
    seen = set()
    for i, t in enumerate(s['things']):
        w = 'scene.things[%d]' % i; n = len(err); fx._check(THING, t, w, err)
        if len(err) > n: continue
        if not t.get('species'): err.append('%s: needs "species"' % w); continue
        if t.get('q') is not None and (len(t['q']) != 4 or not any(t['q'])): err.append('%s.q: four numbers, not all 0' % w)
        if t.get('scale', 1) <= 0: err.append('%s.scale: over 0' % w)
        if t.get('on') and t['on'] not in seen: err.append('%s.on: no earlier thing %r (have: %s)' % (w, t['on'], ', '.join(sorted(seen)) or 'none'))
        if t.get('id') in seen: err.append('%s.id: %r is taken' % (w, t['id']))
        seen.add(t.get('id') or _name(t, seen))
    return err


def _name(t, seen):
    a = b = os.path.splitext(os.path.basename(t['species']))[0]; k = 2
    while b in seen: b = '%s.%d' % (a, k); k += 1
    return b


class Thing:
    """one thing where it stands. kept: {path: Species}, shared by all of a scene"""
    def __init__(self, t, folder, kept, pos=None):
        self.t = t = fx._fill(THING, t); self.id = t['id']; p = os.path.join(folder, t['species'])
        if p not in kept: kept[p] = scenery.Species(scenery.load(p))
        self.sp, self.folder = kept[p], os.path.dirname(os.path.abspath(p)); self.inst = scenery.assemble(self.sp, t['seed'], base=t['base']); self.q = tuple(x / math.sqrt(sum(y * y for y in t['q'])) for x in t['q']) if t['q'] else scenery.axis_q((0.0, 1.0, 0.0), t['yaw_deg']); self.scale = float(t['scale'])
        if not self.sp.rich and (t['hide'] or t['state']): raise SceneError('%s: %s has no nodes to hide or move' % (self.id, t['species']))
        if t['set'] is not None and t['set'] not in scn_materials.sets(self.sp.d): raise SceneError('%s: %s has no texture set %r' % (self.id, t['species'], t['set']))
        for k, v in t['tint'].items():
            if k not in scn_materials.slots(self.sp.d) or not fx._iscol(v): raise SceneError('%s.tint: "#rrggbb" for one of %s' % (self.id, ', '.join(scn_materials.slots(self.sp.d)) or 'no slots'))
        self._own = self.inst.mesh(t['hide'], t['state']); self.put(pos or (t['at'][0], t['lift_m'], t['at'][1]))

    def put(self, pos): self.pos = tuple(map(float, pos)); m = self._own; self.mesh = dict(m, P=[_add(self.pos, _mul(qrot(self.q, p), self.scale)) for p in m['P']], N=[qrot(self.q, n) for n in m['N']])

    def top(self, x, z):
        """the highest surface at a place, or None"""
        P, best = self.mesh['P'], None
        for t in self.mesh['T']:
            a, b, c = (P[i] for i in t); s = (b[0] - a[0]) * (c[2] - a[2]) - (b[2] - a[2]) * (c[0] - a[0])
            if abs(s) < 1e-9: continue
            v = ((x - a[0]) * (c[2] - a[2]) - (z - a[2]) * (c[0] - a[0])) / s; w = ((b[0] - a[0]) * (z - a[2]) - (b[2] - a[2]) * (x - a[0])) / s
            if min(v, w, 1 - v - w) >= -1e-6: y = a[1] + v * (b[1] - a[1]) + w * (c[1] - a[1]); best = y if best is None else max(best, y)
        return best

    def tex(self):
        from lowpoly import scn_render
        return scn_render.texture(self.sp, self.t['set'], self.folder, self.t['tint'] or None)


class Scene:
    def __init__(self, s, folder='.'):
        e = faults(s)
        if e: raise SceneError(e)
        self.d = d = fx._fill(SCENE, s); self.folder = folder; self.things, kept, seen = [], {}, set()
        for t in d['things']:
            t = dict(t, id=t.get('id') or _name(t, seen)); seen.add(t['id']); z = Thing(t, folder, kept)
            if z.t['on']:
                y = next(x for x in self.things if x.id == z.t['on']).top(*z.t['at'])
                if y is None: raise SceneError('%s: %s is not under [%g, %g]' % (z.id, z.t['on'], *z.t['at']))
                z.put((z.pos[0], y + z.t['lift_m'], z.pos[2]))
            self.things.append(z)

    def places(self): return [dict({k: z.t[k] for k in ('id', 'species', 'scale', 'seed', 'set', 'tint', 'hide', 'state', 'on')}, base=z.inst.base, pos=[round(x, 4) for x in z.pos], q=[round(x, 6) for x in z.q]) for z in self.things]


def floor(s, folder):
    """(mesh, Tex) of the ground, or None"""
    if not s['ground']: return None
    from lowpoly import scn_render
    d, _ = scenery.resolve({'scn_version': 1, 'name': 'g', 'kind': 'building', 'bases': {}, 'materials': {'ground': s['ground']}}, check=False); m = d['materials']['ground']; w, h = m['tile_m'], m['tile_m'] * m['size'][1] / m['size'][0]; X, Z = (x / 2.0 for x in s['size_m']); P, UV, T = [], [], []; n = [max(1, int(math.ceil(2 * a / 2.0))) for a in (X, Z)]
    for j in range(n[1] + 1):
        for i in range(n[0] + 1): x, z = -X + 2 * X * i / n[0], -Z + 2 * Z * j / n[1]; P.append((x, 0.0, z)); UV.append((x / w, z / h))
    for j in range(n[1]):
        for i in range(n[0]): a = j * (n[0] + 1) + i; T += [(a, a + n[0] + 1, a + n[0] + 2), (a, a + n[0] + 2, a + 1)]
    return {'P': P, 'N': [(0.0, 1.0, 0.0)] * len(P), 'UV': UV, 'C': None, 'T': T}, scn_render.Tex(scn_materials.picture(d, 'ground', None, folder).image, surface='opaque')


def sheet(S, out, size=640, yaw=35, pitch=40, zoom=1.7, figure=True, name='scene.png'):
    """the game camera from four sides, twice closer, and at eye level"""
    from lowpoly import scn_render as R
    tex = {}; items = []
    for z in S.things:
        k = (id(z.sp), z.t['set'], json.dumps(z.t['tint'], sort_keys=True)); tex[k] = tex.get(k) or z.tex(); items.append((z.mesh, tex[k], 255))
    fl = floor(S.d, S.folder); M = [m for m, _, _ in items]; cells = []; n = sum(len(m['T']) for m in M)
    for label, y, p, k in (('game camera, %d triangles' % n, yaw, pitch, 1), ('turned 90', yaw + 90, pitch, 1), ('turned 180', yaw + 180, pitch, 1), ('turned 270', yaw + 270, pitch, 1), ('closer', yaw, pitch - 8, zoom), ('eye level', yaw, 8, 1)):
        f = R.beside(M, y) if figure else None; cam = R.fit(M, (size, size * 3 // 4), y, p, f if k == 1 else None, k); cells.append(R._label(R.shot(items, cam, figure=f, floor=fl), label))
    os.makedirs(out, exist_ok=True); p = os.path.join(out, name); R._grid(cells, 2).save(p); return p


def close(S, out, at, wide=8.0, size=960, yaw=35, pitch=40, figure=True, name='close.png', up=0.8):
    """one picture, `wide` metres across round the place `at` [x, z]"""
    from lowpoly import scn_render as R
    tex = {}; items = []
    for z in S.things: k = (id(z.sp), z.t['set'], json.dumps(z.t['tint'], sort_keys=True)); tex[k] = tex.get(k) or z.tex(); items.append((z.mesh, tex[k], 255))
    cam = R.Camera(yaw, pitch, wide, (at[0], up, at[1]), (size, size * 3 // 4), max(14.0, wide * 1.6)); os.makedirs(out, exist_ok=True); p = os.path.join(out, name); R.shot(items, cam, figure=(at[0] + .2 * wide * math.cos(math.radians(yaw)), 0.0, at[1] - .2 * wide * math.sin(math.radians(yaw))) if figure else None, floor=floor(S.d, S.folder)).convert('RGB').save(p); return p


def schema_md():
    out = []
    for title, tab in (('Scene', SCENE), ('Thing', THING)):
        out += ['## ' + title, '', '| Key | Type | Default | Meaning |', '|---|---|---|---|'] + ['| %s | %s | %s | %s |' % (k, t, '' if d is None else json.dumps(d), why) for k, (t, d, why) in tab.items()] + ['']
    return '\n'.join(out)

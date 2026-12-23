"""Everything of a scene for an engine in one folder: the files lp scn export and lp ter export write, and one list of what stands where.
Usage: python scn_bundle.py <scene.json | ground.ter.json | species.json> <out dir> [--each no]        needs Pillow

  <out>/<name>.bundle.json   {"bundle_version": 1, "name", "kind": "scene" | "ground" | "species", "species": {key: "<folder>/<slug>.scn.json"}, "places": [...], "floor", "ground"}
      places     [{"id", "species": key, "base", "seed", "pos", "q", "scale": number or [x, y, z], "set", "tint": {slot: "#rrggbb"}, "hide": [node], "state": {node: degrees or metres}}]
      floor      {"picture", "tile_m": [x, z], "size_m": [x, z]} of a scene with "ground", round the middle at height 0, or null
      ground     the .ground.json of a patch, or null; what stands on it (its stands and scatter rules) is in "places", in world metres
      collide    {key: [{"name": "collide.cylinder" | "collide.box", "at", "size"}]} what stops a person at a plain species (a trunk, a boulder), in its own metres before "scale"; one with materials has its marks in its files
  <out>/<species>/           each species once, with the seeds the places ask for
The Unity importer (unity/ in the plugin) takes this file: menu Assets > Lowpoly > Import bundle. Metres, right-handed, +Y up, quaternions x y z w.
A place whose texture set isn't the default carries its name; the export has that set's pictures under files.sets."""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
if __name__ == '__main__' or 'lowpoly' not in sys.modules: sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from lowpoly import fx, obj_collide, scenery  # noqa: E402


def _r(x, n=6): return round(x, n) + 0.0 if isinstance(x, float) else [_r(v, n) for v in x] if isinstance(x, (list, tuple)) else x


def _state(z):
    """a thing's own values, by each node's own name, in what the files are in: degrees, or metres after the shape's scale"""
    out = {}
    for n, v in z.t['state'].items():
        for x in z.inst.nodes:
            if n in (x.name, x.key) and x.move: out[x.name] = (max(x.range, key=abs) if v == 'open' else v) * (x.reach if x.move == 'slide' else 1.0)
    return out


def _scatter(P, folder):
    """the places of a patch's scatter rules, each with the species and the look ter_render.dress gives it"""
    from lowpoly.fx import hash32, rnd
    out, kept = [], {}
    for name, r in P.d['scatter'].items():
        S = [(x, 1.0) if isinstance(x, str) else (x[0], x[1]) for x in r['species']]
        for i, p in enumerate(P.place(name) if S else ()):
            f = S[scenery._weighted(rnd(p['seed'], 5, 0, 0), [w for _, w in S])][0]; f = os.path.normpath(os.path.join(folder, f)); sp = kept.get(f) or kept.setdefault(f, scenery.Species(scenery.load(f)))
            seed = p['seed'] % max(1, min(6, sp.d['variants'])); a = scenery.assemble(sp, seed); base = a.base; a.pose = scenery.assemble(sp, hash32(p['seed'], 6, 0, 0)).pose; q, s, drop = a.matrix(); x, y, z = p['pos']
            out.append((f, {'id': '%s.%02d' % (name, i), 'base': base, 'seed': seed, 'pos': [x, y - drop, z], 'q': q, 'scale': list(s), 'set': None, 'tint': {}, 'hide': [], 'state': {}}))
    return out


def bundle(path, out, each=None):
    """writes the folder; returns the path of its .bundle.json. each: for a single species, every base as a place of its own, side by side (default: of a kit)"""
    from lowpoly import scn_cli, scn_materials, scn_scene, ter_cli, terrain
    d = scenery.load(path)
    if not isinstance(d, dict): raise fx.FxError('%s: a scene, a ground or a species is an object' % path)
    folder = os.path.dirname(os.path.abspath(path)); L = []; B = {'bundle_version': 1, 'name': d.get('name') or 'scene', 'kind': 'species', 'species': {}, 'collide': {}, 'places': [], 'floor': None, 'ground': None}; os.makedirs(out, exist_ok=True)
    full = lambda f: os.path.normpath(os.path.join(folder, f))
    if d.get('scene_version'):
        S = scn_scene.Scene(d, folder); B['kind'] = 'scene'; L = [(full(p['species']), dict({k: v for k, v in p.items() if k not in ('species', 'on')}, state=_state(z))) for p, z in zip(S.places(), S.things)]
        if S.d['ground']:
            g, _ = scenery.resolve({'scn_version': 1, 'name': 'g', 'kind': 'building', 'bases': {}, 'materials': {'ground': S.d['ground']}}, check=False); m = g['materials']['ground']; os.makedirs(os.path.join(out, 'materials'), exist_ok=True); f = 'materials/%s.floor.png' % scenery.slug(B['name'])
            scn_materials.picture(g, 'ground', None, folder).image.convert('RGB').save(os.path.join(out, *f.split('/')), optimize=True); B['floor'] = {'picture': f, 'tile_m': [m['tile_m'], m['tile_m'] * m['size'][1] / m['size'][0]], 'size_m': list(S.d['size_m'])}
    elif d.get('ter_version'):
        r = terrain.resolve(d); B['kind'] = 'ground'; P = terrain.Patch(r, True); s = scenery.slug(r['name']); ter_cli.export(path, os.path.join(out, s)); B['ground'] = '%s/%s.ground.json' % (s, s); kept = {}
        for x in r['stands']:
            g = x['species'] and P.at(*x['at'])
            if g: z = scn_scene.Thing({k: x[k] for k in ('id', 'species', 'at', 'yaw_deg', 'seed', 'base', 'set', 'hide', 'state')}, folder, kept, (x['at'][0], g['y'], x['at'][1])); L.append((full(x['species']), {'id': x['id'], 'base': z.inst.base, 'seed': x['seed'], 'pos': list(z.pos), 'q': z.q, 'scale': 1, 'set': x['set'], 'tint': {}, 'hide': x['hide'], 'state': _state(z)}))
        L += _scatter(P, folder)
    else:
        sp = scenery.Species(d); every = sp.d['kind'] == 'kit' if each is None else each; x = 0.0
        for b in sp.bases if every else (None,):
            i = scenery.assemble(sp, 0, base=b); X = [p[0] for p in i.whole()['P']] if sp.rich else [p[0] for p in i.mesh()['P']]
            L.append((full(os.path.basename(path)), {'id': i.base, 'base': i.base, 'seed': 0, 'pos': [x - min(X), 0.0, 0.0] if every else [0.0, 0.0, 0.0], 'q': scenery.QID, 'scale': 1, 'set': None, 'tint': {}, 'hide': [], 'state': {}})); x += max(X) - min(X) + 1
    keys = {}
    for f in dict.fromkeys(f for f, _ in L):
        n = scenery.slug(scenery.load(f)['name']); k = n; j = 2
        while k in keys.values(): k = '%s-%d' % (n, j); j += 1
        keys[f] = k; sp = scenery.Species(scenery.load(f)); mine = [p for g, p in L if g == f]; scn_cli.export(f, os.path.join(out, k), seeds=sorted({p['seed'] for p in mine}), each=True if sp.rich and (len(sp.bases) > 1) else None); B['species'][k] = '%s/%s.scn.json' % (k, n)
        if not sp.rich:                                       # its own files hold no marks
            M = obj_collide.stops(scenery.assemble(sp, mine[0]['seed'], base=mine[0]['base']))
            if M: B['collide'][k] = [{'name': m['name'], 'at': _r(m['at'], 4), 'size': _r(m['size'], 4)} for m in M]
    B['places'] = [dict({'id': p['id'], 'species': keys[f]}, **{k: _r(v) for k, v in p.items() if k != 'id'}) for f, p in L]; p = os.path.join(out, scenery.slug(B['name']) + '.bundle.json')
    with open(p, 'w', encoding='utf-8', newline='\n') as fh: fh.write(json.dumps(B, indent=1))
    return p


def main(argv):
    if len(argv) < 2 or argv[0] in ('-h', '--help'): print(__doc__); return 0 if argv[:1] in (['-h'], ['--help']) else 2
    try: print('wrote', bundle(argv[0], argv[1], {'yes': True, 'no': False}.get(argv[argv.index('--each') + 1]) if '--each' in argv[:-1] else None)); return 0
    except (fx.FxError, OSError, KeyError) as e: [sys.stderr.write('scn_bundle: %s\n' % x) for x in getattr(e, 'errors', [str(e)])]; return 2


if __name__ == '__main__':
    for f in (sys.stdout, sys.stderr): f.reconfigure(encoding='utf-8')
    sys.exit(main(sys.argv[1:]))

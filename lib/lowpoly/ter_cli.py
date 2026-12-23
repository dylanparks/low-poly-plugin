"""lp ter: ground as data: patches of outdoor terrain (levels, cliffs, ramps, paths, water) and the kit of edge pieces. Needs Pillow for all but validate and schema.

  lp ter validate <ground.ter.json>
      Can it be built? Every fault with its place; exit 1 on any.
  lp ter render <ground.ter.json> [--out dir] [--set name] [--size 960] [--at x,z] [--dist 17] [--with yes] [--fov 60] [--views all,above,game,low]
      sheet.png: all of it, straight down, the game camera from four sides and two low views round --at (default the middle), with a 1.8 m figure; plan.png: a map with triangles,
      walkable ground (green), water, path lines and the places of the scatter rules. --set: another biome on the same mesh. --with yes puts the species of the stands and the scatter rules there.
      --views: only these; a big patch with a castle and a wood on it takes about 15 s a picture.
      A kit: kit.png, every piece with its triangles.
  lp ter check <ground.ter.json> [--out dir]
      The ter.* checks: joins, cracks, outlines, weights, budget, stretch, paths, levels one can reach; report.json and report.md in --out; exit 1 on a "fail".
  lp ter export <ground.ter.json> <folder> [--set name] [--glb yes] [--plain yes] [--masks 2] [--height yes]
      For an engine: <name>.gltf (a node for each chunk, ground.<column>_<row>, and each water sheet, water.<id>), <name>.collide.gltf (collide, walk), <name>.ground.json (layers, blend
      constants, levels, lines, water, pieces, stands, places for scenery), <name>.mask.<rule>.png (--masks pixels a metre, 0: none), and in materials/ the layers' pictures, their _height, ter_noise.png
      and ter_drift.png. The shader's formula is in lowpoly/terrain.py. --plain yes also writes <name>.plain.gltf: every triangle with the one picture it shows most, for a
      viewer without that shader (borders follow triangles there). --height yes: <name>.height.r16 (16 bit, little-endian, 2 samples a metre) and <name>.shares.png, for an engine's own terrain.
      A kit: one <piece>.gltf each, its sides' outlines in the extras.
  lp ter place <scene.json | building.json> <ground.ter.json> <out.ter.json> [--at x,z] [--yaw deg] [--layer soil]
      A site, a composed scene or one building set down on the ground: a new ground with a level plot under all of it and a stand for every thing (lowpoly/ter_place.py), so that render --with yes
      shows it and export lists it. --at: the ground's x,z for the scene's own 0,0 (default the middle). --layer: worn into the ground round it. Needs level ground of that size; says so when there is none.
  lp ter schema
      Every key of the descriptor, its type, default and meaning, as Markdown."""
import json, math, os, struct, sys, types

HERE = os.path.dirname(os.path.abspath(__file__))
if sys.path and os.path.abspath(sys.path[0] or '.') == HERE: sys.path[0] = os.path.dirname(HERE)      # run as a script: its folder must not shadow packages
else: sys.path.insert(0, os.path.dirname(HERE))
from lowpoly import fx, gltf_io, scenery, terrain  # noqa: E402
from lowpoly.cli import UsageError  # noqa: E402

OPTIONS = {'validate': (), 'schema': (), 'render': ('out', 'set', 'size', 'at', 'dist', 'with', 'fov', 'views'), 'check': ('out',), 'export': ('set', 'glb', 'plain', 'masks', 'height'), 'place': ('at', 'yaw', 'layer')}
ARGS = {'validate': 1, 'schema': 0, 'render': 1, 'check': 1, 'export': 2, 'place': 3}


def usage(cmd):
    L = __doc__.splitlines(); head = [i for i, l in enumerate(L) if l.lstrip().startswith('lp ter ') and i]; k = next(i for i in head if (L[i].strip() + ' ').startswith('lp ter %s ' % cmd)); n = next((i for i in head if i > k), len(L)); return '\n'.join(L[k:n])


def _write(p, text):
    with open(p, 'w', encoding='utf-8', newline='\n') as f: f.write(text)


def _round(x, n=4): return round(x, n) if isinstance(x, float) else [_round(v, n) for v in x] if isinstance(x, (list, tuple)) else {k: _round(v, n) for k, v in x.items()} if isinstance(x, dict) else x


def _pictures(d, folder, src, set=None):
    """the layers' pictures under materials/, named and shared as lp scn export does it"""
    from lowpoly import scn_cli, scn_materials
    s = terrain.species(d); s['materials'] = dict(s['materials']); s['library'] = d.get('library') if isinstance(d.get('library'), dict) else None; scn_materials.resolve(s)
    out = scn_cli.pictures(types.SimpleNamespace(d=s, mats=list(d['layers'])), folder, src, set); return out, [s['materials'][n] for n in d['layers']]


def _prim(m, k=0, colour=True): return {'P': m['P'], 'N': m['N'], 'UV': m['UV'], 'C': m['C'] if colour else None, 'T': m['T'], 'material': k}


def _scene(name, nodes, mats, extras, at=(0, 0, 0)):
    S = {'name': name, 'extras': {'lowpoly': {'terrain': extras}}, 'nodes': [{'name': name, 'parent': None, 't': at, 'r': (0, 0, 0, 1), 's': (1, 1, 1), 'mesh': None}], 'meshes': [], 'materials': mats}
    for n, prims, e in nodes:
        S['nodes'].append({'name': n, 'parent': 0, 't': (0, 0, 0), 'r': (0, 0, 0, 1), 's': (1, 1, 1), 'mesh': len(S['meshes']), **({'extras': e} if e else {})}); S['meshes'].append({'name': n, 'prims': prims})
    return S


def _off(m, x, z): return dict(m, P=[(p[0] - x, p[1], p[2] - z) for p in m['P']])


def _layers(d, pics, mats):
    c = terrain.constants(d); return {'layers': [{'name': n, 'weight': (None, 'r', 'g', 'b')[i], 'picture': pics[n]['uri'], 'height': pics[n]['extras']['lowpoly'].get('height'), 'tile_m': m['tile_m'], 'roughness': m['roughness']} for i, (n, m) in enumerate(zip(d['layers'], mats))],
                                      'blend': dict(d['blend'], **{k: round(v, 6) for k, v in c.items()}), 'drift': {'amount': d['drift']['amount'], 'picture': 'materials/ter_drift.png', 'tile_m': terrain.DRIFT_M}, 'noise': {'picture': 'materials/ter_noise.png', 'tile_m': terrain.NOISE_M, 'lean': [0.924, 0.383]}, 'wet': 0.68}


def _weights(d, m, i):
    """what each layer shows of triangle i, in the middle, as shares"""
    t = m['T'][i]; return terrain.shares(d, [sum(m['C'][a][k] for a in t) / 3 for k in range(4)], *[sum(m['P'][a][k] for a in t) / 3 for k in range(3)])


def export(path, folder, set=None, glb=False, plain=False, masks=2, height=False):
    from lowpoly import ter_render
    d = terrain.resolve(terrain.load(path)); src = os.path.dirname(os.path.abspath(path)); n = scenery.slug(d['name']); ext = '.glb' if glb else '.gltf'; out = []; os.makedirs(os.path.join(folder, 'materials'), exist_ok=True)
    if set is not None and set not in d['sets'] and set not in ((d.get('library') or {}).get('sets') or {}): raise UsageError('no set %r (have: %s)' % (set, ', '.join(d['sets']) or 'none'))
    pics, mats = _pictures(d, folder, src, set); look = _layers(d, pics, mats); own = dict(pics[d['layers'][0]], name=n + '.ground'); own['extras'] = {'lowpoly': {'terrain': look}}
    for f, im in (('ter_noise', ter_render.noise_png()), ('ter_drift', ter_render.drift_png())): im.save(os.path.join(folder, 'materials', f + '.png'), optimize=True)
    side = {'terrain_version': 1, 'name': d['name'], 'kind': d['kind'], 'set': set, 'units': 'metres, +Y up, right-handed', **look, 'files': out}
    def put(name, S): p = os.path.join(folder, name + ext); gltf_io.write_scene(S, p); out.append(name + ext)
    if d['kind'] == 'kit':
        side['pieces'] = {}
        for k, p in terrain.kit(d).items():
            m = terrain.Mesh(); terrain.lay(m, p, (0, -p.size[1]), 0, 0, lambda x, z: [0.0] * 4, 'cliff', (0, 0), 0, terrain.rock_slot(d)); e = {'size_m': list(p.size), 'height_m': p.height, 'triangles': len(m.T), 'edges': [{'outline': a if a == 'level' else '%s_%02d' % (a, h), 'from': list(b), 'to': list(c)} for a, h, b, c in p.edges]}; side['pieces'][k] = e
            nodes = [(k, [_prim(m.part(lambda i: True))], None)]; walk = m.part(lambda i: m.walk[i]); put('%s.%s' % (n, k), _scene(k, nodes + ([('walk', [_prim(walk, 0, False)], {'walk': True, 'hidden': True})] if walk['T'] else []), [own], _round(e)))
        side['outlines'] = {'%s_%02d' % (k, h): _round([[x, y, w] for _, x, y, w in f(h)]) for k, f, H in (('cliff', terrain.outline, d['heights_m']), ('ramp', terrain.ramp_line, d['heights_m'][:1]), ('slope', terrain.slope_line, [d['slope_m']])) for h in H}
    else:
        P = terrain.Patch(d, True); W = P.world; x, z = W.x0, W.z0; C = P.chunks(); nodes = [('ground.%d_%d' % k, [_prim(_off(m, x, z))], None) for k, m in C.items()]; M = [own]
        for w, s in P.water:
            k = w.w['colour']; M.append({'name': '%s.water.%s' % (n, scenery.slug(w.w['id'])), 'alphaMode': 'BLEND', 'doubleSided': False, 'pbrMetallicRoughness': {'baseColorFactor': [((int(k[i:i + 2], 16) / 255.0 + .055) / 1.055) ** 2.4 for i in (1, 3, 5)] + [w.w['alpha']], 'metallicFactor': 0, 'roughnessFactor': 0.25}})
            if s.T: nodes.append(('water.%s' % scenery.slug(w.w['id']), [_prim(_off(s.part(lambda i: True), x, z), len(M) - 1, False)], {'water': True, 'flow_m_s': w.w['speed_m_s'] if w.stream else 0}))
        e = {'name': d['name'], 'size_m': d['size_m'], 'origin_m': d['origin_m'], 'triangles': len(P.mesh.T)}; put(n, _scene(n, nodes, M, e, (x, 0, z)))
        gray = [{'name': 'collide', 'pbrMetallicRoughness': {'baseColorFactor': [.5, .5, .5, 1], 'metallicFactor': 0}}]; put(n + '.collide', _scene(n, [(k, [_prim(_off(m, x, z), 0, False)], {k: True}) for k, m in (('collide', P.collide()), ('walk', P.walk()))], gray, e, (x, 0, z)))
        if plain:
            nodes = []
            for k, m in C.items():
                G = {}
                for i in range(len(m['T'])): s = _weights(d, m, i); G.setdefault(s.index(max(s)), []).append(m['T'][i])
                nodes.append(('ground.%d_%d' % k, [_prim(_off(dict(m, T=t, UV=[(u * terrain.T / mats[a]['tile_m'], v * terrain.T / mats[a]['tile_m']) for u, v in m['UV']]), x, z), a, False) for a, t in sorted(G.items())], None))
            put(n + '.plain', _scene(n, nodes, [pics[a] for a in d['layers']], e, (x, 0, z)))
        side.update(size_m=d['size_m'], origin_m=d['origin_m'], turns=d['turns'], levels=[{'id': 'base', 'height_m': d['base_m']}] + [{k: l[k] for k in ('id', 'height_m', 'area', 'closed')} for l in d['levels']], ramps=[{'id': k['id'], 'low_m': k['low'], 'rise_m': k['h'], 'width_m': k['wide'], 'turns': k['q'], 'at': list(k['at'])} for k in W.ramps if k['here'][0]],
                    paths=[{'id': p['id'], 'layer': p['layer'], 'width_m': p['width_m'], 'line': _round([list(q) for q in way.P], 2)} for p, way in W.paths],
                    water=[{'id': w.w['id'], 'kind': w.w['kind'], 'surface_m': round(w.y, 3), 'speed_m_s': w.w['speed_m_s'] if w.stream else 0, 'line': _round([list(q) for q in w.way.P], 2), 'banks': [_round([list(q) for q in l], 2) for l in w.lines[::2]], 'fords': [round(s, 2) for s, _ in w.fords]} for w in W.waters],
                    stands=[dict({k: s[k] for k in ('id', 'species', 'yaw_deg', 'size_m', 'seed', 'base', 'set', 'hide', 'state')}, **{k: s[k] for k in ('q', 'scale', 'tint') if s[k] not in (None, 1, {})}, pos=[round(x, 4) for x in (s['at'][0], P.at(*s['at'])['y'] + s['lift_m'], s['at'][1])]) for s in d['stands'] if W.has(*s['at'])],
                    pieces=P.pieces, walk={'steepest_deg': terrain.WALK, 'wade_m': d['wade_m']}, scatter={k: {'species': r['species'], 'places': _round(P.place(k))} for k, r in d['scatter'].items()})
        from PIL import Image
        if masks:
            for k in d['scatter']: f = '%s.mask.%s.png' % (n, scenery.slug(k)); w, h, b = P.mask(k, masks); Image.frombytes('L', (w, h), b).save(os.path.join(folder, f), optimize=True); side['scatter'][k]['mask'] = f; out.append(f)
        if height:
            nx, nz = int(W.X * 2) + 1, int(W.Z * 2) + 1; G = [P.at(x + min(a / 2.0, W.X - 1e-4), z + min(b / 2.0, W.Z - 1e-4)) for b in range(nz) for a in range(nx)]; lo = min(g['y'] for g in G); hi = max(max(g['y'] for g in G), lo + 0.01)
            with open(os.path.join(folder, n + '.height.r16'), 'wb') as f: f.write(struct.pack('<%dH' % len(G), *[int((g['y'] - lo) / (hi - lo) * 65535 + .5) for g in G]))
            S = [(list(g['shares'].values()) + [0, 0, 0])[:4] for g in G]; Image.frombytes('RGBA', (nx, nz), bytes(int(v * 255 + .5) for s in S for v in s)).save(os.path.join(folder, n + '.shares.png')); out += [n + '.height.r16', n + '.shares.png']; side['height'] = {'file': n + '.height.r16', 'samples': [nx, nz], 'step_m': 0.5, 'low_m': round(lo, 4), 'high_m': round(hi, 4), 'shares': n + '.shares.png'}
    f = '%s.ground.json' % n; _write(os.path.join(folder, f), json.dumps(side, indent=1) + '\n'); return [os.path.join(folder, x) for x in out + [f]]


def check(path, out=None):
    d = terrain.resolve(terrain.load(path)); rows, M = terrain.judge(d); ok = all(r['passed'] or r['level'] != 'fail' for r in rows); T = ['# %s' % d['name'], '', '| check | value | limit | |', '|---|---|---|---|'] + ['| %s | %s | %s | %s |' % (r['id'], r['value'], r['limit'], 'ok' if r['passed'] else '%s: %s' % (r['level'].upper(), r['note'])) for r in rows]
    if d['kind'] == 'kit': T += ['', 'Pieces: ' + ', '.join('%s %d' % x for x in M['pieces'].items())] + M['faults']
    else: T += ['', '%d triangles (%.2f per m2), %d of water, %d kit pieces, %.0f m2 to walk on' % (M['triangles'], M['per_m2'], M['water_triangles'], M['pieces'], M['walk_m2'])] + (['Open at %s' % M['open_at']] if M['open_edges'] else []) + (['Out of reach: %s' % ', '.join('%g m' % h for h in M['cut_off'])] if M['cut_off'] else [])
    md = '\n'.join(T) + '\n'
    if out: os.makedirs(out, exist_ok=True); _write(os.path.join(out, 'report.json'), json.dumps({'name': d['name'], 'passed': ok, 'checks': rows, 'measures': M}, indent=1)); _write(os.path.join(out, 'report.md'), md)
    return ok, md


def run(argv):
    if not argv or argv[0] in ('-h', '--help', 'help'): print(__doc__); return 0
    cmd, rest = argv[0], argv[1:]
    if cmd not in ARGS: raise UsageError('unknown command %r (%s)' % (cmd, ', '.join(ARGS)))
    if '-h' in rest or '--help' in rest: print(usage(cmd)); return 0
    o, pos, i = {}, [], 0
    while i < len(rest):
        if rest[i].startswith('--'):
            n, eq, val = rest[i][2:].partition('=')
            if n not in OPTIONS[cmd]: raise UsageError('lp ter %s does not take --%s' % (cmd, n))
            if not eq:
                if i + 1 >= len(rest) or rest[i + 1].startswith('--'): raise UsageError('--%s needs a value' % n)
                i += 1; val = rest[i]
            o[n] = val; i += 1
        else: pos.append(rest[i]); i += 1
    if len(pos) != ARGS[cmd]: raise UsageError('lp ter %s takes %d argument%s, got %d' % (cmd, ARGS[cmd], '' if ARGS[cmd] == 1 else 's', len(pos)))
    yes = lambda k: o.get(k, 'no').lower() in ('yes', 'true', '1')
    def num(k, dflt, lo, hi):
        try: v = float(o.get(k, dflt))
        except ValueError: v = None
        if v is None or not lo <= v <= hi: raise UsageError('--%s takes a number from %g to %g' % (k, lo, hi))
        return v
    if cmd == 'schema': print(terrain.schema_md()); return 0
    if cmd == 'validate':
        d = terrain.load(pos[0]); e = terrain.validate(d)
        for x in e: print(x)
        if not e: print('ok: %s' % d['name'])
        return 1 if e else 0
    if cmd == 'place':
        from lowpoly import ter_place
        try: at = [float(v) for v in o['at'].split(',')] if 'at' in o else None
        except ValueError: at = []
        if at is not None and (len(at) != 2 or not all(map(math.isfinite, at))): raise UsageError('--at takes x,z')
        d, p, notes = ter_place.place(pos[0], pos[1], pos[2], at, num('yaw', 0, -360, 360), o.get('layer')); n = sum(not s.get('takes', True) for s in d['stands'])
        print('wrote %s: a plot of %g x %g m at [%g, %g], %d things on the ground; lp ter render %s --with yes shows it' % (pos[2], p['size_m'][0], p['size_m'][1], p['at'][0], p['at'][1], n, pos[2]))
        for x in notes: print('  ' + x)
        return 0
    if cmd == 'check': ok, md = check(pos[0], o.get('out')); print(md, end=''); return 0 if ok else 1
    if cmd == 'export':
        for p in export(pos[0], pos[1], o.get('set'), yes('glb'), yes('plain'), int(num('masks', 2, 0, 8)), yes('height')): print('wrote', p)
        return 0
    from lowpoly import ter_render
    d = terrain.resolve(terrain.load(pos[0])); src = os.path.dirname(os.path.abspath(pos[0])); out = o.get('out') or os.path.splitext(os.path.splitext(pos[0])[0])[0] + '_render'; os.makedirs(out, exist_ok=True)
    if o.get('set') and o['set'] not in d['sets'] and o['set'] not in ((d.get('library') or {}).get('sets') or {}): raise UsageError('no set %r (have: %s)' % (o['set'], ', '.join(d['sets']) or 'none'))
    if d['kind'] == 'kit': p = os.path.join(out, 'kit.png'); ter_render.pieces(terrain.kit(d), d, ter_render.pictures(d, o.get('set'), src)).save(p); print('wrote', p); return 0
    P = terrain.Patch(d, True); w = int(num('size', 960, 160, 2400)); at = None
    if 'at' in o:
        try: at = tuple(float(v) for v in o['at'].split(','))
        except ValueError: at = ()
        if len(at) != 2 or not P.world.has(*at): raise UsageError('--at takes x,z inside the patch')
    views = o['views'].split(',') if 'views' in o else ter_render.VIEWS; bad = [v for v in views if v not in ter_render.VIEWS]
    if bad: raise UsageError('--views takes %s, not %s' % (', '.join(ter_render.VIEWS), ', '.join(bad)))
    things, count, tris = ter_render.dress(P, src) if yes('with') else ([], {}, 0)
    print('wrote', ter_render.sheet(P, out, o.get('set'), src, (w, w * 5 // 8), at, num('dist', 17, 3, 80), things, fov=num('fov', 60, 15, 100), views=views)); p = os.path.join(out, 'plan.png'); ter_render.plan(P).save(p); print('wrote', p); print('%d triangles of ground, %d of water%s' % (len(P.mesh.T), sum(len(s.T) for _, s in P.water), ''.join(', %d %s' % (n, k) for k, n in count.items()) + (', %d triangles of scenery' % tris if tris else ''))); return 0


def main(argv):
    for f in (sys.stdout, sys.stderr):
        try: f.reconfigure(encoding='utf-8')
        except Exception: pass
    try: return run(argv)
    except (UsageError, fx.FxError) as e:
        for line in getattr(e, 'errors', [str(e)]): sys.stderr.write('lp ter: %s\n' % line)
        return 2


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))

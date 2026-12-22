"""lp scn: scenery (trees, bushes, grass, plants, mushrooms, rocks, crystals, logs, props) as data. Needs Pillow for all but validate and schema.

  lp scn validate <species.json>
      Can it be built? Every fault with its place; exit 1 on any.
  lp scn build <species.json> <out.gltf|.glb> [--seed n] [--lod 0..2] [--set name] [--posed yes]
      One instance: one static mesh, one texture. --posed bakes its rolled scale, yaw and lean too (left to the engine otherwise).
  lp scn render <species.json> [--out dir] [--seeds 0,1,2,3,4,5] [--size 300] [--set name] [--yaw deg] [--pitch deg] [--posed yes] [--flip yes]
      sheet.png: the seeds from the game camera at one scale, then the first one turned round, from above and at eye level, with a 1.8 m figure;
      fade.png when it fades. --flip shades back faces as an engine's plain two-sided material would.
  lp scn grove <species.json[:share]> ... <out dir> [--count 24] [--seed n] [--gap m] [--set name] [--yaw deg] [--pitch deg] [--zoom 1]
      grove.png: many copies with their own yaw, scale and lean on plain ground. Repetition and tiling show here, not on the sheet.
  lp scn metrics <species.json | model.gltf> [--out file.json] [--seeds 12] [--set name]
      Budget, cards, size, outline, gaps, texel density, palette, alpha, difference between seeds (lowpoly/scn_metrics.py says what each is).
  lp scn check <species.json | model.gltf> [--out dir] [--seeds 12] [--set name] [--spec spec.json]
      The numbers judged against its kind's, style's and biome's ranges (profiles/scn) and targets.json's scn.* checks, and every part of 40
      seeds tested for floating; report.json and report.md in --out (default <species>_report beside it); exit 1 on a "fail". A model's kind and
      style come from its extras or from --spec {"body_plan": "scenery", "kind": "tree", "style": "rich"}.
  lp scn export <species.json> <folder> [--variants n] [--seeds 3,8,21] [--glb yes]
      For an engine: <name>_v00.gltf ... (merged, unposed), their _lod1 and _lod2 where groups have lod_drop, <name>.png and one picture per texture
      set, <name>.trunk.gltf and <name>.parts.gltf (the authoring form: bases with their sockets as empty nodes, parts), <name>.scn.json (the
      sidecar: every range an assembler needs) and golden.json (known answers to test a port of the contract in lowpoly/scenery.py).
  lp scn vary <species.json> [--count 12] [--from 0] [--tries 48] [--out dir] [--keep 7,31,44]
      Seeded shapes: numbers that also change the trunk or the rock itself, inside the species' "vary" ranges ("auto" without one). Tries --tries numbers
      from --from on, drops what fails lp scn check or looks like another, and keeps the --count most different: varieties.png with their numbers,
      scenery.html to turn them round, varieties.json. Fewer are kept when the ranges don't hold that many, and it says so. --keep draws just the numbers given,
      writes "varieties" into the species file and stops; lp scn export then bakes those. The same numbers always give the same shapes.
  lp scn view <species.json | export folder | folder | pattern ...> <out dir> [--title text]
      scenery.html: one self-contained page that grows the pieces live, any seed, alone or as a grove, parts on and off, sockets, wind, and the figure
      walking behind while the piece fades (tools/scn_view.py).
  lp scn schema
      Every key of the descriptor, its type, default and meaning, as Markdown.
  lp scn-textures <out> [--check]
      Every texture motif as <out>/<id>.png. --check measures the files in <out> (writing only what is missing); exit 1 on a miss."""
import json, math, os, re, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
if sys.path and os.path.abspath(sys.path[0] or '.') == HERE: sys.path[0] = os.path.dirname(HERE)      # run as a script: its folder must not shadow packages
else: sys.path.insert(0, os.path.dirname(HERE))
from lowpoly import fx, gltf_io, scenery  # noqa: E402
from lowpoly.cli import UsageError, judge, to_md  # noqa: E402
from lowpoly.fx_cli import _plain, _write  # noqa: E402

OPTIONS = {'validate': (), 'schema': (), 'build': ('seed', 'lod', 'set', 'posed'), 'render': ('out', 'seeds', 'size', 'set', 'yaw', 'pitch', 'posed', 'flip'),
           'grove': ('count', 'seed', 'gap', 'set', 'yaw', 'pitch', 'zoom'), 'metrics': ('out', 'seeds', 'set'), 'check': ('out', 'seeds', 'set', 'spec'), 'export': ('variants', 'seeds', 'glb'), 'view': ('title',), 'vary': ('count', 'from', 'tries', 'out', 'keep')}
ARGS = {'validate': 1, 'schema': 0, 'build': 2, 'render': 1, 'grove': 2, 'metrics': 1, 'check': 1, 'export': 2, 'view': 2, 'vary': 1}
GOLDEN_SEEDS = (0, 1, 7, 2026, 4294967295)


def usage(cmd=None):
    L = __doc__.splitlines(); head = [i for i, l in enumerate(L) if re.match(r' {0,2}lp scn\S* ', l + ' ') and i]
    k = next((i for i in head if cmd and (L[i].strip() + ' ').startswith('lp %s ' % cmd)), None)
    return __doc__ if k is None else '\n'.join(L[k:next((i for i in head if i > k), len(L))])


def material(d, png):
    tx = d['textures']; m = {'name': scenery.slug(d['name']), 'png': png, 'doubleSided': any(r['cut'] for r in tx['regions'].values())}
    if tx['surface'] == 'mask': m.update(alphaMode='MASK', alphaCutoff=tx['cutoff'])
    elif tx['surface'] == 'blend': m['alphaMode'] = 'BLEND'
    return m


def _prim(m): return {'P': m['P'], 'N': m['N'], 'UV': m['UV'], 'C': m.get('C'), 'T': m['T'], 'material': 0}


def scene(inst, png, posed=False):
    """an instance as gltf_io.write_scene takes it. Its extras say what it is, what it does near the camera and in the wind"""
    d = inst.sp.d; m = inst.posed() if posed else inst.mesh(); n = scenery.slug(d['name'])
    e = {'name': d['name'], 'kind': d['kind'], 'style': d['style'], 'seed': inst.seed, 'lod': inst.lod, 'base': inst.base, 'triangles': len(m['T']), 'camera': d['camera'], 'detail_min': d['detail_min'], 'sway': d['sway'], 'flags': d['flags']}
    return {'name': n, 'extras': {'lowpoly': {'scenery': e}}, 'nodes': [{'name': n, 'parent': None, 't': (0, 0, 0), 'r': (0, 0, 0, 1), 's': (1, 1, 1), 'mesh': 0}], 'meshes': [{'name': n, 'prims': [_prim(m)]}], 'materials': [material(d, png)]}


def authoring(sp, built, prefix, png):
    """the bases or the parts as named nodes side by side at the origin, their sockets as empty children"""
    S = {'name': scenery.slug(sp.d['name']), 'extras': {'lowpoly': {'scenery': {'name': sp.d['name'], 'form': prefix}}}, 'nodes': [], 'meshes': [], 'materials': [material(sp.d, png)]}
    for n, b in built.items():
        k = len(S['nodes']); node = {'name': '%s.%s' % (prefix, n), 'parent': None, 't': (0, 0, 0), 'r': (0, 0, 0, 1), 's': (1, 1, 1), 'mesh': None, 'extras': {'cut_v': b.cut_v, 'cut_t': b.cut_t, 'up': b.up}}
        if b.mesh.P: node['mesh'] = len(S['meshes']); S['meshes'].append({'name': node['name'], 'prims': [_prim(dict(P=b.mesh.P, N=b.mesh.N, UV=b.mesh.UV, T=b.mesh.T))]})
        S['nodes'].append(node)
        for s in b.sockets: S['nodes'].append({'name': s.name, 'parent': k, 't': s.pos, 'r': s.q, 's': (1, 1, 1), 'mesh': None, 'extras': {'group': s.group, 'index': s.index, 't': s.t, 'scale': s.scale, 'ground': s.ground}})
    return S


def _socks(b): return [_plain({'name': s.name, 'group': s.group, 'index': s.index, 'pos': s.pos, 'q': s.q, 't': s.t, 'scale': s.scale, 'ground': s.ground, 'radius_m': s.radius}) for s in b.sockets]


def sidecar(sp, files, variants):
    d = sp.d; tx = d['textures']; keep = lambda b: _plain({'cut_v': b.cut_v, 'cut_t': b.cut_t, 'corners': len(b.mesh.P), 'triangles': len(b.mesh.T), 'up': b.up, 'foot_m': b.foot, 'sockets': _socks(b)})
    return {'format': 'lowpoly-scenery', 'version': 1, 'about': 'docstring of lowpoly/scenery.py: the assembly contract these numbers feed. Metres, degrees, right-handed, Y up, quaternions x y z w.',
            'name': d['name'], 'slug': scenery.slug(d['name']), 'kind': d['kind'], 'style': d['style'], 'biome': d['biome'], 'files': files,
            'texture': {'size': tx['size'], 'surface': tx['surface'], 'cutoff': tx['cutoff'], 'two_sided': material(d, None)['doubleSided'], 'keep_normal_on_back_faces': True, 'mipmaps_keep_coverage': tx['surface'] == 'mask', 'wrap': 'repeat'},
            'bases': [dict({'id': n, 'node': 'base.' + n, 'weight': d['bases'][n]['weight']}, **keep(b)) for n, b in sp.bases.items()], 'parts': [dict({'id': n, 'node': 'part.' + n}, **keep(b)) for n, b in sp.parts.items()],
            'groups': [dict({'name': g, 'stream': scenery.stream(g)}, **G) for g, G in sp.groups], 'instance': d['instance'], 'camera': d['camera'], 'detail_min': d['detail_min'], 'sway': d['sway'], 'ground_shade': d['ground_shade'], 'variants': variants}


def golden(sp, seeds=GOLDEN_SEEDS):
    out = []
    for s in seeds:
        i = scenery.assemble(sp, s); m = i.mesh(); p = i.posed(mesh=m); box = lambda P: _plain([[min(q[k] for q in P) for k in range(3)], [max(q[k] for q in P) for k in range(3)]])
        out.append({'seed': i.seed, 'base': i.base, 'light_deg': _plain(i.light), 'tint': _plain(i.tint), 'pose': _plain(i.pose), 'corners': len(m['P']), 'triangles': len(m['T']), 'box': box(m['P']), 'posed_box': box(p['P']), 'normal_sum': _plain([sum(n[k] for n in m['N']) for k in range(3)]),
                    'placements': [_plain({'group': q.group, 'k': q.k, 'i': q.i, 'socket': q.socket, 'parent': None if q.parent is None else i.placements.index(q.parent), 'part': q.part, 'pos': q.pos, 'q': q.q, 'scale': q.s, 'mirror': q.mirror}) for q in i.placements]})
    return {'about': 'assemble(species, seed) for each seed, to about 1e-4. A quaternion and its negative are the same turn', 'stream': {g: scenery.stream(g) for g, _ in sp.groups}, 'rnd': [[a, fx.hash32(*a), _plain(fx.rnd(*a))] for a in ((0, 0, 0, 0), (1, 2, 3, 4), (4294967295, 31, 100000, 42))], 'instances': out}


def _png(sp, folder, src, set=None):
    from lowpoly import scn_textures
    os.makedirs(folder, exist_ok=True); p = os.path.join(folder, scenery.slug(sp.d['name']) + ('_' + scenery.slug(set) if set else '') + '.png'); im = scn_textures.atlas(sp.d, set, src)
    if sp.d['textures']['surface'] == 'opaque': im = im.convert('RGB')
    im.save(p, optimize=True); return p


def export(path, folder, variants=None, seeds=None, glb=False):
    sp = scenery.Species(scenery.load(path)); d = sp.d; src = os.path.dirname(os.path.abspath(path)); n = scenery.slug(d['name']); png = _png(sp, folder, src); made = [png]; V = []; ext = '.glb' if glb else '.gltf'
    sets = {s: os.path.basename(_png(sp, folder, src, s)) for s in d['textures']['sets']}; made += [os.path.join(folder, f) for f in sets.values()]; drops = [g['lod_drop'] for g in d['groups'].values()]
    from lowpoly import scn_vary
    kept = d['varieties'] if seeds is None and variants is None else None                # the varieties somebody picked; asked for by seed or number: the shapes as drawn
    for k, s in enumerate(kept or (seeds if seeds is not None else range(d['variants'] if variants is None else variants))):
        row = {'seed': s, 'files': [], 'triangles': []}; own = scenery.Species(scn_vary.variety(sp.src, s)) if kept else sp
        if kept: row['variety'] = s
        for lod in range(3):
            if lod and not any(x >= 3 - lod > 0 for x in drops if x): continue
            i = scenery.assemble(own, s, lod); S = scene(i, png); t = len(S['meshes'][0]['prims'][0]['T'])
            if lod and t >= row['triangles'][-1]: continue
            p = os.path.join(folder, '%s_v%02d%s%s' % (n, k, '_lod%d' % lod if lod else '', ext)); gltf_io.write_scene(S, p); made.append(p); row['base'] = i.base; row['files'].append(os.path.basename(p)); row['triangles'].append(t)
        V.append(row)
    files = {'texture': os.path.basename(png), 'sets': sets, 'trunk': n + '.trunk.gltf', 'parts': n + '.parts.gltf' if sp.parts else None, 'golden': 'golden.json'}
    for key, built, pre in (('trunk', sp.bases, 'base'), ('parts', sp.parts, 'part')):
        if files[key]: p = os.path.join(folder, files[key]); gltf_io.write_scene(authoring(sp, built, pre, png), p); made.append(p)
    for name, x in ((n + '.scn.json', sidecar(sp, files, V)), ('golden.json', golden(sp))): p = os.path.join(folder, name); _write(p, json.dumps(x, indent=1)); made.append(p)
    return made


def verdict(M):
    """the scn.* measures judged against targets.json: one row a check"""
    targets = fx.load(os.path.join(HERE, 'targets.json')); out = []
    for c in targets['checks']:
        if c['stage'] != 'scn': continue
        v = M.get(c['measure'])
        if v is None: out.append(dict(id=c['id'], stage='scn', status='n/a', value=None, note='nothing here to measure', ref=c.get('ref', ''))); continue
        lo, hi, status, why = judge(c, v, targets, {}); out.append(dict(id=c['id'], stage='scn', measure=c['measure'], value=v, min=lo, max=hi, level=c['level'], status=status, note=why or c.get('note', ''), ref=c.get('ref', '')))
    return out


def check(path, out=None, n=12, set=None, spec=None):
    """(report in lp check's form, its folder)"""
    from lowpoly import scn_metrics
    tag = os.path.splitext(os.path.basename(path))[0]; out = out or os.path.join(os.path.dirname(os.path.abspath(path)), tag + '_report'); os.makedirs(out, exist_ok=True); t0 = time.time(); full = {}; sp = None
    if path.lower().endswith(('.gltf', '.glb')): M, notes, full = scn_metrics.gather(path, spec=spec)
    else:
        sp = scenery.load(path); errs = scenery.validate(sp); M, notes = {'scn.errors': len(errs)}, list(errs)
        if not errs: M, notes, full = scn_metrics.gather(path, n, set, folder=os.path.dirname(os.path.abspath(path)))
        elif not isinstance(sp, dict): sp = {}
    results = verdict(M)
    counts = {k: sum(1 for r in results if r['status'] == k) for k in ('pass', 'fail', 'warn', 'skip', 'n/a')}
    r = dict(model=os.path.abspath(path), name=(sp or {}).get('name') or tag, spec={k: full.get(k) or (sp or {}).get(k) for k in ('kind', 'style')}, stages=['scn'], counts=counts, passed=not counts['fail'], seconds=round(time.time() - t0, 1), measures=M, results=results, notes=notes, metrics=full)
    _write(os.path.join(out, 'report.json'), json.dumps(r, indent=1)); _write(os.path.join(out, 'report.md'), to_md(r)); return r, out


def main(argv):
    for f in (sys.stdout, sys.stderr):
        try: f.reconfigure(encoding='utf-8')
        except Exception: pass
    try: return run(argv)
    except (UsageError, fx.FxError) as e:
        for line in getattr(e, 'errors', [str(e)]): sys.stderr.write('lp scn: %s\n' % line)
        return 2


def run(argv):
    if argv[:1] == ['scn-textures']:
        rest = argv[1:]
        if '-h' in rest or '--help' in rest: print(usage('scn-textures')); return 0
        judge_it = '--check' in rest; rest = [a for a in rest if a != '--check']
        if len(rest) != 1 or rest[0].startswith('-'): raise UsageError('lp scn-textures takes one folder, and --check')
        from lowpoly import scn_textures
        for p in scn_textures.write_samples(rest[0], judge_it): print('wrote', p)
        if not judge_it: return 0
        rows = scn_textures.check(rest[0]); print('| motif | measure | target | ours | |\n|---|---|---|---|---|')
        for i, k, x, lo, hi, ok in rows: print('| %s | %s | %s to %s | %s | %s |' % (i, k, lo, hi, x, 'ok' if ok else 'MISS'))
        bad = sum(not r[5] for r in rows); print('\n%d motifs, %d measures, %d missed' % (len(scn_textures.MOTIFS), len(rows), bad)); return 1 if bad else 0
    if not argv or argv[0] in ('-h', '--help', 'help'): print(__doc__); return 0
    cmd, rest = argv[0], argv[1:]
    if cmd not in ARGS: raise UsageError('unknown command %r (%s)' % (cmd, ', '.join(ARGS)))
    if '-h' in rest or '--help' in rest: print(usage('scn ' + cmd)); return 0
    o, pos, i = {}, [], 0
    while i < len(rest):
        if rest[i].startswith('--'):
            n, eq, val = rest[i][2:].partition('=')
            if n not in OPTIONS[cmd]: raise UsageError('lp scn %s does not take --%s' % (cmd, n))
            if not eq:
                if i + 1 >= len(rest) or rest[i + 1].startswith('--'): raise UsageError('--%s needs a value' % n)
                i += 1; val = rest[i]
            o[n] = val; i += 1
        else: pos.append(rest[i]); i += 1
    if len(pos) != ARGS[cmd] and not (cmd in ('grove', 'view') and len(pos) > 2): raise UsageError('lp scn %s takes %d argument%s, got %d' % (cmd, ARGS[cmd], '' if ARGS[cmd] == 1 else 's', len(pos)))
    if cmd == 'view':
        from lowpoly.tools import scn_view
        print('wrote', scn_view.build(pos[:-1], pos[-1], o.get('title', 'Scenery'))); return 0
    def num(k, d, cast=float, lo=None, hi=None):
        if k not in o: return d
        try:
            v = cast(o[k])
            if math.isfinite(v) and (lo is None or v >= lo) and (hi is None or v <= hi): return v
        except ValueError: pass
        raise UsageError('--%s takes a %s%s, got %r' % (k, 'whole number' if cast is int else 'number', '' if lo is None else ' from %g%s' % (lo, '' if hi is None else ' to %g' % hi), o[k]))
    def ints(k, d):
        if k not in o: return d
        try: v = [int(x) for x in o[k].split(',')]
        except ValueError: v = []
        if not v or min(v) < 0 or max(v) > scenery.M32: raise UsageError('--%s takes whole numbers, 0,1,2 (to 4294967295)' % k)
        return v
    def flag(k):
        if o.get(k, 'no') not in ('yes', 'no'): raise UsageError('--%s takes yes or no' % k)
        return o.get(k) == 'yes'
    def species(path):
        s = scenery.load(path)
        if 'set' in o and o['set'] not in (((s.get('textures') or {}).get('sets') or {}) if isinstance(s, dict) else {}): raise UsageError('--set: %s has no texture set %r' % (path, o['set']))
        return s
    if cmd == 'schema': print(scenery.schema_md()); return 0
    if cmd == 'validate':
        errs = scenery.validate(scenery.load(pos[0]))
        for e in errs: print(e)
        print('%s: %s' % (pos[0], '%d fault%s' % (len(errs), '' if len(errs) == 1 else 's') if errs else 'valid')); return 1 if errs else 0
    tag = os.path.splitext(pos[0])[0]; src = os.path.dirname(os.path.abspath(pos[0])); model = pos[0].lower().endswith(('.gltf', '.glb'))
    if model and not os.path.isfile(pos[0]): raise UsageError('not found: %s' % pos[0])
    if cmd == 'build':
        if not pos[1].lower().endswith(('.gltf', '.glb')): raise UsageError('lp scn build writes a .gltf or a .glb, got %s' % pos[1])
        sp = scenery.Species(species(pos[0])); I = scenery.assemble(sp, num('seed', 0, int, 0, scenery.M32), num('lod', 0, int, 0, 2)); folder = os.path.dirname(os.path.abspath(pos[1])); S = scene(I, _png(sp, folder, src, o.get('set')), flag('posed')); gltf_io.write_scene(S, pos[1])
        print('wrote %s: seed %d, base %s, %d triangles' % (pos[1], I.seed, I.base, len(S['meshes'][0]['prims'][0]['T']))); return 0
    if cmd == 'render':
        from lowpoly import scn_render
        sp = scenery.Species(species(pos[0])); out = o.get('out') or tag + '_scn'; r = scn_render.sheet(sp, out, ints('seeds', [0, 1, 2, 3, 4, 5]), num('size', 300, int, 32, 1024), o.get('set'), src, num('yaw', 35.0), num('pitch', 40.0, float, 0, 89), flag('posed'), flag('flip'))
        print('wrote %s\n%s' % (r['sheet'], json.dumps(r['seeds'])))
        if sp.d['camera']['blocks_camera']: print('wrote', scn_render.fade_sheet(sp, out, ints('seeds', [0])[0], set=o.get('set'), folder=src)['fade'])
        return 0
    if cmd == 'grove':
        from lowpoly import scn_render
        L, F = [], []
        for p in pos[:-1]:
            m = re.match(r'(.*\.json):([0-9.]+)$', p); f = m.group(1) if m else p
            if m and (m.group(2).count('.') > 1 or not re.search('[1-9]', m.group(2))): raise UsageError('%s: the share is a number over 0' % p)
            L.append((scenery.Species(species(f)), float(m.group(2)) if m else 1.0)); F.append(os.path.dirname(os.path.abspath(f)))
        r = scn_render.grove(L, pos[-1], num('count', 24, int, 1, 400), num('seed', 0, int, 0, scenery.M32), yaw=num('yaw', 35.0), pitch=num('pitch', 38.0, float, 0, 89), gap=num('gap', None, float, 0.01), sets={k: o['set'] for k in range(len(L))} if 'set' in o else None, folders=dict(enumerate(F)), zoom=num('zoom', 1.0, float, 0.1, 20))
        print('wrote %s: %d copies, %d triangles' % (r['grove'], r['copies'], r['triangles'])); return 0
    if cmd == 'vary':
        from lowpoly import scn_vary
        if model: raise UsageError('lp scn vary takes a species, not a model')
        sp = species(pos[0]); out = o.get('out') or tag + '_varieties'; errs = scenery.validate(sp)
        if errs: raise scenery.ScnError(errs)
        if 'keep' in o:
            for k in ('count', 'from', 'tries'):
                if k in o: raise UsageError('--keep takes the numbers as they are; leave out --%s' % k)
            N = list(dict.fromkeys(ints('keep', None)))
            if max(N) > scenery.M32: raise UsageError('--keep takes numbers up to 4294967295')
            print('wrote', scn_vary.sheet(sp, N, out, src, name='kept.png')); scn_vary.keep(pos[0], N); print('wrote "varieties" into %s: %s' % (pos[0], ', '.join(map(str, N)))); return 0
        count = num('count', 12, int, 1, 60); first = num('from', 0, int, 0, scenery.M32 - 2000); r = scn_vary.choose(sp, count, first, src, num('tries', max(24, count * 4), int, 1, 2000)); os.makedirs(out, exist_ok=True); p = os.path.join(out, 'varieties.json'); _write(p, json.dumps(r, indent=1)); print('wrote', p)
        print(scn_vary.report(r))
        if not r['kept']: return 1
        from lowpoly.tools import scn_view
        print('wrote', scn_vary.sheet(sp, r['kept'], out, src)); print('wrote', scn_view.build([pos[0]], out, 'Varieties of ' + sp['name'], r['kept'])); return 0
    if cmd == 'metrics':
        from lowpoly import scn_metrics
        if not model: species(pos[0])
        m = json.dumps(scn_metrics.measure(pos[0], num('seeds', 12, int, 1, 200), o.get('set')), indent=1)
        if 'out' in o: os.makedirs(os.path.dirname(os.path.abspath(o['out'])), exist_ok=True); _write(o['out'], m); print('wrote', o['out'])
        else: print(m)
        return 0
    if cmd == 'check':
        if not model: species(pos[0])
        if 'spec' in o and not os.path.isfile(o['spec']): raise UsageError('--spec: not found: %s' % o['spec'])
        spec = fx.load(o['spec']) if 'spec' in o else None
        for k, have in (('kind', scenery.KINDS), ('style', scenery.STYLES)):
            if spec and spec.get(k) is not None and spec[k] not in have: raise UsageError('%s in %s: one of %s, got %r' % (k, o['spec'], ', '.join(have), spec[k]))
        r, out = check(pos[0], o.get('out'), num('seeds', 12, int, 1, 200), o.get('set'), spec); sys.stdout.write(to_md(r)); print('\nreport: %s' % os.path.join(out, 'report.json')); return 0 if r['passed'] else 1
    for p in export(pos[0], pos[1], num('variants', None, int, 0, 64), ints('seeds', None), flag('glb')): print('wrote', p)
    return 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))

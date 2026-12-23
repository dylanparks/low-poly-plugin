"""lp fx: effects (spells, particles, dust, explosions, auras, weather) as data. Needs Pillow for render, metrics, check and export.

  lp fx validate <effect.json>
      Can it be played? Every fault with its place; exit 1 on any.
  lp fx render <effect.json> [--out dir] [--at 0,0.1,...] [--frames 12] [--size 256] [--grounds dark,mid,light] [--textures dir]
               [--seed n] [--detail 0..1] [--stop s] [--yaw deg] [--pitch deg] [--width m] [--model m.gltf] [--clip name]
      sheet.png (the frames over a dark, a mid and a light ground, a 1 m grid and a 1.8 m figure) and frames/<ground>_<k>.png. A loop is
      stopped at --stop (its preview.stop_s, or 3 s). With --model the sockets and the figure are the model's, in the clip.
  lp fx metrics <effect.json> [--out file.json] [--textures dir] [--seed n] [--stop s] [--size 128] [--frames 48]
      What it is in numbers (lowpoly/fx_metrics.py lists them): counts, rates, lives, sizes, speeds, light over time, coverage, hue.
  lp fx check <effect.json> [--out dir] [--textures dir] [--seed n] [--model m.gltf] [--clip name]
      The numbers judged against its family's and kinds' ranges (profiles/fx) and targets.json's fx.* checks; report.json and report.md
      in --out (default <effect>_report beside it); exit 1 on a check at the "fail" level.
  lp fx export <effect.json> <folder> [--textures dir] [--model m.gltf] [--clip name]
      For an engine or a viewer: <name>.fx.json with every profile and default written out, textures/<id>.png, and golden.json: sampled
      states to test a player against the simulation contract (the docstring of lowpoly/fx.py). golden.json holds its sockets still,
      as the standing figure's, or with --model as the model's (its extras sockets and bone:<name>, posed at the clip's start); an
      effect that names a bone needs --model.
  lp fx view <effect.json | folder | pattern ...> <out dir> [--textures dir] [--title text]
      effects.html: one self-contained page that plays them live (WebGL): scrub, speed, loop, seed, layers on and off, three grounds, orbit.
  lp fx schema
      Every key of the descriptor, its type, default and meaning, as Markdown.
  lp fx-textures <out> [--check]
      Writes every generated sprite as <out>/<id>.png. --check measures the files in <out> (falloff, softness, border, unevenness, seams, painted
      shading) against each sprite's target range and prints the table; what is not in <out> is written first; exit 1 on a miss."""
import json, math, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
if sys.path and os.path.abspath(sys.path[0] or '.') == HERE: sys.path[0] = os.path.dirname(HERE)      # run as a script: its folder must not shadow packages
else: sys.path.insert(0, os.path.dirname(HERE))
from lowpoly import fx  # noqa: E402
from lowpoly.cli import UsageError, judge, applies, to_md  # noqa: E402

OPTIONS = {'validate': (), 'schema': (), 'export': ('textures', 'model', 'clip'), 'metrics': ('out', 'textures', 'seed', 'stop', 'size', 'frames'),
           'render': ('out', 'at', 'frames', 'size', 'grounds', 'textures', 'seed', 'detail', 'stop', 'yaw', 'pitch', 'width', 'model', 'clip'),
           'check': ('out', 'textures', 'seed', 'model', 'clip'), 'view': ('textures', 'title')}
ARGS = {'validate': 1, 'render': 1, 'metrics': 1, 'check': 1, 'export': 2, 'view': 2, 'schema': 0}


def usage(cmd=None):
    """the whole help, or one command's block"""
    L = __doc__.splitlines(); head = [i for i, l in enumerate(L) if re.match(r' {0,2}lp fx\S* ', l + ' ') and i]       # 3.13 strips a docstring's indent
    k = next((i for i in head if cmd and (L[i].strip() + ' ').startswith('lp %s ' % cmd)), None)
    return __doc__ if k is None else '\n'.join(L[k:next((i for i in head if i > k), len(L))])


def slug(name): return re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-') or 'effect'


def _write(path, text):
    with open(path, 'w', encoding='utf-8', newline='\n') as fh: fh.write(text)


def check(path, out=None, textures=None, seed=0, model=None, clip=None):
    """(report in lp check's form, its folder)"""
    import time
    effect = fx.load(path); tag = os.path.splitext(os.path.basename(path))[0]; out = out or os.path.join(os.path.dirname(os.path.abspath(path)), tag + '_report')
    os.makedirs(out, exist_ok=True); t0 = time.time(); targets = fx.load(os.path.join(HERE, 'targets.json'))
    errs = fx.validate(effect); M, notes, full = {'fx.errors': len(errs)}, list(errs), {}
    if not errs:
        from lowpoly import fx_metrics
        M, notes, full = fx_metrics.gather(effect, textures, seed, model, clip)
    results = []
    for c in targets['checks']:
        if c['stage'] != 'fx': continue
        v = M.get(c['measure'])
        if v is None: results.append(dict(id=c['id'], stage='fx', status='n/a', value=None, note='nothing here to measure', ref=c.get('ref', ''))); continue
        lo, hi, status, why = judge(c, v, targets, {})
        results.append(dict(id=c['id'], stage='fx', measure=c['measure'], value=v, min=lo, max=hi, level=c['level'], status=status, note=(why or c.get('note', '')) + (' [worst: %s]' % full['worst'][c['measure']] if status != 'pass' and (full.get('worst') or {}).get(c['measure']) else ''), ref=c.get('ref', '')))
    counts = {k: sum(1 for r in results if r['status'] == k) for k in ('pass', 'fail', 'warn', 'skip', 'n/a')}
    r = dict(model=os.path.abspath(path), name=effect.get('name') if isinstance(effect, dict) else tag, spec={'family': effect.get('family')} if isinstance(effect, dict) else {}, stages=['fx'], counts=counts,
             passed=not counts['fail'], seconds=round(time.time() - t0, 1), measures=M, results=results, notes=notes, metrics=full)
    _write(os.path.join(out, 'report.json'), json.dumps(r, indent=1)); _write(os.path.join(out, 'report.md'), to_md(r))
    return r, out


def _plain(x):
    if isinstance(x, float): return round(x, 6)
    if isinstance(x, (list, tuple)): return [_plain(v) for v in x]
    if isinstance(x, dict): return {k: _plain(v) for k, v in x.items()}
    return x


def golden(E, seed=7, samples=10, model=None, clip=None):
    """sampled states of a resolved effect with a still figure: what a port's Sim(effect, seed).state(t) must give to about 1e-3. The figure
    is the standing one, or a model (its sockets and bones posed at the start of a clip, or in the bind pose); either stands still"""
    tgt = (E.get('preview') or {}).get('target') or (0, 1.1, 5); loop = E['loop'] == 'until_stopped'
    if model:
        from lowpoly import fx_render
        posed = fx_render.ModelRig(model, clip, tgt); rig = lambda n, t: posed(n, 0.0)
    else:
        bones = sorted({n for n in _socket_names(E) if n.startswith('bone:')})
        if bones: raise fx.FxError('the effect anchors to %s, which only a model has: export it with --model <model.gltf> (and --clip <name>)' % ', '.join(bones))
        rig = fx.StandRig(tgt)
    asked = []; seen = lambda n, t: (asked.append(n), rig(n, t))[1]          # every socket the sim asks for, a bone or a mover's too
    sim = fx.Sim(E, seed, seen, stop_s=2.0 if loop else None, resolved=True); end = min(sim.end(), 12.0)
    ts = [round(end * (k + 0.5) / samples, 4) for k in range(samples)]; states = [{'t': t, 'items': _plain(sim.state(t))} for t in ts]
    names = list(fx.SOCKETS) + ['weapon_pt%d' % k for k in range(1, 9)] + sorted(set(asked) - set(fx.SOCKETS))
    if model: names += sorted(set(getattr(posed, 'sockets', {})) - set(names))
    out = {'about': 'Sim(effect, seed, sockets, detail=1, stop_s).state(t) for each t: items in draw order. Sockets stand still: {name: [position, quaternion]}',
           'seed': seed, 'stop_s': 2.0 if loop else None, 'sockets': {n: _plain(rig(n, 0.0)) for n in dict.fromkeys(names)}, 'stages': {k: [_plain(v) if v != fx.INF else None for v in s[:2]] for k, s in sim.stages.items()},
           'rnd': [[a, _plain(fx.rnd(*a)), fx.hash32(*a)] for a in ((0, 0, 0, 0), (1, 2, 3, 4), (4294967295, 31, 100000, 42))],
           'states': states}
    if model: out['figure'] = {'model': os.path.basename(model), 'clip': clip, 'at_s': 0.0}
    return out


def _socket_names(E):
    """every socket name a resolved effect's layers anchor to or aim at (strings anywhere under socket-like keys)"""
    out = set()
    def walk(x, key=None):
        if isinstance(x, dict):
            for k, v in x.items(): walk(v, k)
        elif isinstance(x, list):
            for v in x: walk(v, key)
        elif isinstance(x, str) and x.startswith('bone:'): out.add(x)
    walk(E.get('layers', [])); walk(E.get('movers', {}))
    return out


def export(path, folder, textures=None, model=None, clip=None):
    effect = fx.load(path); E, _ = fx.resolve(effect); G = golden(E, model=model, clip=clip)     # first: an effect it can't export writes nothing
    from lowpoly import fx_render, fx_textures
    T = fx_render.Textures(textures); os.makedirs(folder, exist_ok=True); made = []; ids = sorted({t for l in E['layers'] for t in fx.sprites(l)}); E['textures'] = {}
    for i in ids:
        im = T.image(i); os.makedirs(os.path.join(folder, 'textures'), exist_ok=True); p = os.path.join(folder, 'textures', i + '.png'); im.save(p, optimize=True); made.append(p)
        sp = fx_textures.SPRITES.get(i, {}); E['textures'][i] = {'file': 'textures/%s.png' % i, 'size': list(im.size), 'class': sp.get('class', 'custom'), 'tiles': sp.get('tiles', [False, False])}
    E['meshes'] = {l['mesh']['shape']: fx.MESHES[l['mesh']['shape']] for l in E['layers'] if l['primitive'] == 'mesh' and not l['mesh']['file']}
    for name, d in (('%s.fx.json' % slug(E['name']), E), ('golden.json', G)):
        p = os.path.join(folder, name); _write(p, json.dumps(d, indent=1 if d is E else None)); made.append(p)
    return made


def main(argv):
    for f in (sys.stdout, sys.stderr):
        try: f.reconfigure(encoding='utf-8')
        except Exception: pass
    try: return run(argv)
    except (UsageError, fx.FxError) as e:
        for line in getattr(e, 'errors', [str(e)]): sys.stderr.write('lp fx: %s\n' % line)
        return 2


def run(argv):
    if argv[:1] == ['fx-textures']:
        rest = argv[1:]
        if '-h' in rest or '--help' in rest: print(usage('fx-textures')); return 0
        judge_it = '--check' in rest; rest = [a for a in rest if a != '--check']
        if len(rest) != 1 or rest[0].startswith('-'): raise UsageError('lp fx-textures takes one folder, and --check')
        from lowpoly import fx_textures
        if not judge_it:
            for p in fx_textures.write_all(rest[0]): print('wrote', p)
            return 0
        for p in fx_textures.write_all(rest[0], keep=True): print('wrote', p)
        rows = fx_textures.check(rest[0]); print('| sprite | measure | target | ours | |\n|---|---|---|---|---|')
        for i, k, x, lo, hi, ok in rows: print('| %s | %s | %s to %s | %s | %s |' % (i, k, lo, hi, x, 'ok' if ok else 'MISS'))
        bad = sum(not r[5] for r in rows); print('\n%d sprites, %d measures, %d missed' % (len(fx_textures.SPRITES), len(rows), bad)); return 1 if bad else 0
    if not argv or argv[0] in ('-h', '--help', 'help'): print(__doc__); return 0
    cmd, rest = argv[0], argv[1:]
    if cmd not in ARGS: raise UsageError('unknown command %r (%s)' % (cmd, ', '.join(ARGS)))
    if '-h' in rest or '--help' in rest: print(usage('fx ' + cmd)); return 0
    o, pos, i = {}, [], 0
    while i < len(rest):
        if rest[i].startswith('--'):
            n, eq, val = rest[i][2:].partition('=')
            if n not in OPTIONS[cmd]: raise UsageError('lp fx %s does not take --%s' % (cmd, n))
            if not eq:
                if i + 1 >= len(rest) or rest[i + 1].startswith('--'): raise UsageError('--%s needs a value' % n)
                i += 1; val = rest[i]
            o[n] = val; i += 1
        else: pos.append(rest[i]); i += 1
    if len(pos) != ARGS[cmd] and not (cmd == 'view' and len(pos) > 2): raise UsageError('lp fx %s takes %d argument%s, got %d' % (cmd, ARGS[cmd], '' if ARGS[cmd] == 1 else 's', len(pos)))
    def num(k, d, cast=float):
        if k not in o: return d
        try:
            v = cast(o[k])
            if math.isfinite(v): return v
        except ValueError: pass
        raise UsageError('--%s takes a %s, got %r' % (k, 'whole number' if cast is int else 'number', o[k]))
    for k in ('textures', 'model'):
        if k in o and not os.path.exists(o[k]): raise UsageError('--%s not found: %s' % (k, o[k]))
    if 'width' in o and num('width', None) <= 0: raise UsageError('--width takes metres over 0, got %r' % o['width'])
    if 'model' in o:
        from lowpoly import gltf_io
        try: gltf_io.read_gltf(o['model'])
        except Exception as e: raise UsageError('--model %s cannot be read as a glTF: %s' % (o['model'], e))
    if cmd == 'view':
        from lowpoly.tools import fx_view
        print('wrote', fx_view.build(pos[:-1], pos[-1], o.get('textures'), o.get('title', 'Effects'))); return 0
    if cmd == 'schema': print(fx.schema_md()); return 0
    if cmd == 'validate':
        errs = fx.validate(fx.load(pos[0]))
        for e in errs: print(e)
        print('%s: %s' % (pos[0], '%d fault%s' % (len(errs), '' if len(errs) == 1 else 's') if errs else 'valid')); return 1 if errs else 0
    tag = os.path.splitext(pos[0])[0]
    if cmd == 'render':
        from lowpoly import fx_render
        try: at = [float(x) for x in o['at'].split(',')] if 'at' in o else None
        except ValueError: at = [math.nan]
        if at and not all(map(math.isfinite, at)): raise UsageError('--at takes times in seconds, 0,0.1,0.25')
        gr = tuple(o.get('grounds', 'dark,mid,light').split(','))
        if not all(g in fx_render.GROUNDS for g in gr): raise UsageError('--grounds takes some of %s' % ','.join(fx_render.GROUNDS))
        r = fx_render.sheet(fx.load(pos[0]), o.get('out') or tag + '_fx', at, max(1, num('frames', 12, int)), max(32, num('size', 256, int)), gr, o.get('textures'), num('seed', 0, int),
                            num('detail', 1.0), num('stop', None), o.get('model'), o.get('clip'), num('yaw', None), num('pitch', None), num('width', None))
        print('wrote %s\n%s' % (r['sheet'], json.dumps({k: v for k, v in r.items() if k != 'sheet' and v}))); return 0
    if cmd == 'metrics':
        from lowpoly import fx_metrics
        m = json.dumps(fx_metrics.measure(fx.load(pos[0]), num('seed', 0, int), o.get('textures'), stop_s=num('stop', None), size=max(32, num('size', 128, int)), frames=max(4, num('frames', 48, int))), indent=1)
        if 'out' in o: os.makedirs(os.path.dirname(os.path.abspath(o['out'])), exist_ok=True); _write(o['out'], m); print('wrote', o['out'])
        else: print(m)
        return 0
    if cmd == 'check':
        r, out = check(pos[0], o.get('out'), o.get('textures'), num('seed', 0, int), o.get('model'), o.get('clip'))
        sys.stdout.write(to_md(r)); print('\nreport: %s' % os.path.join(out, 'report.json')); return 0 if r['passed'] else 1
    if 'clip' in o and 'model' not in o: raise UsageError('--clip needs --model')
    for p in export(pos[0], pos[1], o.get('textures'), o.get('model'), o.get('clip')): print('wrote', p)
    return 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))

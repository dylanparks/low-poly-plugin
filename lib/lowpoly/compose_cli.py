"""lp compose: fills a place. You say what a place is for and what belongs there; the composer puts it down, looks for faults, lists what is missing and hands placements to an engine.

  lp compose places [words]
      The places there are cards for, or the ones that fit the words ("pub", "castle kitchen"), with sizes. --show name: the whole card.
  lp compose draft <place> [x.place.json] [--size 7x5] [--style alehouse] [--density sparse|normal|dense] [--name "The Heron"] [--from building.json | site/scene.json] [--storey 0]
      A request written from the card: pieces, relations, reasons. Read it, change what makes this place itself, then solve. Without a file it is printed.
      --storey: which floor of the building, 0 the ground floor; the foot and the head of the stairs stay free. --size with --from: the room must have that size, unless the request gives doors, too.
  lp compose solve <x.place.json | place> [--size 7x5] [--style name] [--seed 1] [--show 3] [--out dir] [--sheet yes]
      <name>.layout.json, and up to --show that really differ (<name>.2.layout.json ...). Exit 1 when no sound layout was found: the best one is written, with its faults.
  lp compose again <x.layout.json> [--seed 2] [--out file]
      Another answer round what is locked. One with faults is not written over the layout it came from.
  lp compose lock <x.layout.json> <id> [id ...]     lp compose unlock <x.layout.json> <id | all> [id ...]
      A lock holds a group (a table with its seats and what lies on it) to the millimetre.
  lp compose add <x.layout.json> <role> [--near role] [--faces role] [--size 1.2x0.6x0.8] [--id name] [--why "..."] [--seed 1] [--out file]
      One thing more. First nothing else moves; then small things give way; then what is not locked. It says what moved.
  lp compose disturb <x.layout.json> [event] [--use 0..1] [--neglect 0..4] [--seed 1] [--out file]
      What happened here: %s. The tidy layout stays; the new one is <name>.<event>.layout.json.
  lp compose check <x.layout.json> [--json yes] [--before old.layout.json]
      Hard rules, measures and questions for whoever looks; exit 1 on a hard fault.
  lp compose shop <x.layout.json> [--make folder]
      What it needs that no folder holds. --make writes every line that can be made as a species (lp scn render, check, export take it) with roles.json; name that folder in the request's "assets".
  lp compose sheet <x.layout.json> [--out dir] [--close id] [--size 900]
      Plan, game camera, turned, close. Real models where there are any, boxes otherwise.
  lp compose scene <x.layout.json> <out.scene.json> [--into building.json | site/scene.json] [--hide roof,upper | none]
      The place as a scene of real models (a room without its roof and upper storeys: --hide none keeps them) for lp scn scene, lp scn bundle and lp ruin, standing in its building or its castle. What no folder holds is made into things/ beside it.
  lp compose export <x.layout.json> <out.json> [--origin corner|middle]
      Placements for an engine: asset, position, rotation, scale, variant, state, tint, parent.

The formats: profiles/places/FORMAT.md."""
import json, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
if sys.path and os.path.abspath(sys.path[0] or '.') == HERE: sys.path[0] = os.path.dirname(HERE)      # run as a script: its folder must not shadow packages
else: sys.path.insert(0, os.path.dirname(HERE))
from lowpoly import compose as C, fx  # noqa: E402
from lowpoly.cli import UsageError  # noqa: E402

__doc__ = __doc__ % ', '.join(n for n in C.events()['events'] if n not in C.events()['neglect'])
OPTIONS = {'places': ('show',), 'draft': ('size', 'style', 'density', 'name', 'from', 'storey'), 'solve': ('size', 'style', 'seed', 'show', 'out', 'sheet'), 'again': ('seed', 'out'), 'lock': ('out',), 'unlock': ('out',), 'add': ('near', 'faces', 'size', 'id', 'why', 'seed', 'out'),
           'disturb': ('use', 'neglect', 'seed', 'out'), 'check': ('json', 'before'), 'shop': ('make',), 'sheet': ('out', 'close', 'size'), 'scene': ('into', 'hide'), 'export': ('origin',)}
ARGS = {'places': (0, 9), 'draft': (1, 2), 'solve': (1, 1), 'again': (1, 1), 'lock': (2, 99), 'unlock': (2, 99), 'add': (2, 2), 'disturb': (1, 2), 'check': (1, 1), 'shop': (1, 1), 'sheet': (1, 1), 'scene': (2, 2), 'export': (2, 2)}


def usage(cmd):
    L = __doc__.splitlines(); head = [i for i, l in enumerate(L) if l.startswith('  lp compose ')]; k = next(i for i in head if '  lp compose %s ' % cmd in L[i] + ' '); n = next((i for i in head if i > k), len(L) - 2); return '\n'.join(L[k:n])


def judge(L):
    """(what the independent judge refuses, how many of its measures ask for a look)"""
    from lowpoly import compose_checks
    r = compose_checks.check(L); return ['%s: %s' % (h['check'], h['text']) for h in r['hard']], sum(not s['ok'] for s in r['soft'])


def _size(t, n):
    try: v = [float(x) for x in t.lower().split('x')]
    except ValueError: v = []
    if len(v) != n or not all(math.isfinite(x) and x > 0 for x in v): raise UsageError('--size takes %s' % ('7x5' if n == 2 else '1.2x0.6x0.8: width, depth, height'))
    return v


def _layout(p):
    L = C.read(p)
    if not isinstance(L, dict) or L.get('layout_version') != 1: raise UsageError('%s is not a layout (layout_version 1); lp compose solve writes one' % p)
    bad = C.lacks(L)
    if bad: raise C.ComposeError(['%s: %s' % (os.path.basename(p), x) for x in bad])
    return L


def _base(p): b = os.path.basename(p); return b[:-12] if b.endswith('.layout.json') else os.path.splitext(b)[0]


def _tell(L, p):
    s = L['stats']; print('wrote %s: %d things, %d ways, seed %s, %.1f s' % (p, len(L['items']), len(L.get('ways', [])), L['seed'], s.get('seconds', 0)))
    for x in L.get('gave_up', []): print('  gave up: %s' % x)
    for x in s.get('faults', []): print('  FAULT %s' % x)
    return 1 if s.get('faults') else 0


def _save(L, p): C.write(p, C.public(L)); return _tell(L, p)


def run(argv):
    if not argv or argv[0] in ('-h', '--help'): print(__doc__); return 0
    cmd, rest = argv[0], argv[1:]
    if cmd not in OPTIONS: raise UsageError('unknown command %r (%s)' % (cmd, ', '.join(OPTIONS)))
    if '-h' in rest or '--help' in rest: print(usage(cmd)); return 0
    o, pos, i = {}, [], 0
    while i < len(rest):
        if rest[i].startswith('--'):
            n, eq, val = rest[i][2:].partition('=')
            if n not in OPTIONS[cmd]: raise UsageError('lp compose %s does not take --%s%s' % (cmd, n, ' (%s)' % ', '.join('--' + x for x in OPTIONS[cmd]) if OPTIONS[cmd] else ''))
            if not eq:
                if i + 1 >= len(rest) or rest[i + 1].startswith('--'): raise UsageError('--%s needs a value' % n)
                i += 1; val = rest[i]
            o[n] = val; i += 1
        else: pos.append(rest[i]); i += 1
    lo, hi = ARGS[cmd]
    if not lo <= len(pos) <= hi: raise UsageError('lp compose %s takes %s, got %d\n%s' % (cmd, '%d argument%s' % (lo, 's' * (lo != 1)) if lo == hi else 'at least %d' % lo if hi == 99 else '%d to %d arguments' % (lo, hi), len(pos), usage(cmd)))
    def num(k, d, a, b, whole=False):
        try: v = (int if whole else float)(o.get(k, d))
        except ValueError: v = None
        if v is None or not a <= v <= b: raise UsageError('--%s takes a %s from %g to %g' % (k, 'whole number' if whole else 'number', a, b))
        return v
    if cmd == 'places':
        if 'show' in o: print(json.dumps(C.card(o['show']), indent=1, ensure_ascii=False)); return 0
        P = C.find(' '.join(pos)) if pos else C.places() + C.variants()
        if not P: print('no card fits; name the nearest use: %s' % ', '.join(C.places())); return 1
        for n in P[:12] if pos else P: c = C.card(n); print('%-18s %-8s %5g to %5g m2  %s%s' % (n, c['setting'], c['size_m2'][0], c['size_m2'][2], c['name'], ' (%s)' % ', '.join(c['also_called'][:4]) if c.get('also_called') else ''))
        return 0
    if cmd == 'draft':
        if 'storey' in o and 'from' not in o: raise UsageError('--storey goes with --from')
        S = dict({'from': os.path.abspath(o['from'])}, **({'storey': num('storey', 0, -5, 60, True)} if 'storey' in o else {})) if 'from' in o else {}; b = C.inside(dict(S, **({'size_m': _size(o['size'], 2)} if 'size' in o else {}))) if S else {}
        r = C.draft(pos[0], _size(o['size'], 2) if 'size' in o else b.get('size_m'), o.get('style'), o.get('density', 'normal'), o.get('name'), dict(b, **S) if S else None); r.pop('_folder', None)
        if len(pos) < 2: print(json.dumps(r, indent=1, ensure_ascii=False)); return 0
        if S: r['space'] = dict(S, **{'from': C.from_here(S['from'], os.path.dirname(os.path.abspath(pos[1])))})
        C.write(pos[1], r); print('wrote %s: %d pieces with a reason each; read it before solving' % (pos[1], len(r['pieces']))); return 0
    from lowpoly import compose_solve as V
    if cmd == 'solve':
        if os.path.isfile(pos[0]):
            r = C.read(pos[0]); folder = os.path.dirname(os.path.abspath(pos[0]))
            if not isinstance(r, dict): raise UsageError('%s is not a request (an object with compose_version 1)' % pos[0])
            if 'size' in o: r.setdefault('space', {})['size_m'] = _size(o['size'], 2)
            if 'style' in o: r['style'] = o['style']
            name = os.path.basename(pos[0]).replace('.place.json', '').replace('.json', '')
        elif pos[0].endswith('.json'): raise UsageError('not found: %s' % pos[0])
        else: r = {'compose_version': 1, 'place': pos[0], 'space': {'size_m': _size(o['size'], 2) if 'size' in o else C._shape(C.card(pos[0]))}, **({'style': o['style']} if 'style' in o else {})}; folder = '.'; name = pos[0]
        r = C.request(r, folder); out = o.get('out') or (folder if folder != '.' else '.'); os.makedirs(out, exist_ok=True); bad = 0; n = num('show', 1, 1, 6, True); seed = num('seed', r.get('seed', 1), 0, 10 ** 9, True); r['_cat'] = C.Catalogue(r.get('assets') or [], r.get('style')); S = V.several(r, seed, n, judge) if n > 1 else [V.solve(r, seed, judge)]
        for a, why in sorted(r['_cat'].broken.items()): print('  model left out: %s: %s' % (a, why))
        if len(S) < n: print('  %d of %d: no other sound layout differed enough from these' % (len(S), n))
        for k, L in enumerate(S):
            p = os.path.join(out, name + ('.%d' % (k + 1) if k else '') + '.layout.json'); bad |= _save(L, p)
            if o.get('sheet', 'no') in ('yes', 'true', '1'): from lowpoly import compose_sheet; print('wrote', compose_sheet.sheet(L, out, _base(p)))
        return bad
    L = _layout(pos[0]); p = o.get('out') or pos[0]; b = _base(pos[0]); folder = os.path.dirname(os.path.abspath(pos[0]))
    if cmd in ('lock', 'unlock'):
        ids = [i['id'] for i in L['items']] if pos[1:] == ['all'] else pos[1:]; G = C.lock(L, ids, cmd == 'lock'); C.write(p, L); print('%sed: %s' % (cmd, ', '.join(G))); return 0
    if cmd == 'again':
        n = V.again(L, num('seed', L['seed'] + 1, 0, 10 ** 9, True), judge)
        if n['stats']['faults'] and os.path.abspath(p) == os.path.abspath(pos[0]):
            print('no sound answer with seed %s; %s is as it was (--out file writes this one)' % (n['seed'], pos[0])); [print('  ' + f) for f in n['stats']['faults'][:6]]; return 1
        return _save(n, p)
    if cmd == 'add':
        q = {'role': pos[1], **{k: o[k] for k in ('id', 'why') if k in o}}
        if 'size' in o: q['size'] = _size(o['size'], 3)
        R = {k: dict({'role': o[k]}, **({'gap_m': [0, 1.5]} if k == 'near' else {})) for k in ('near', 'faces') if k in o}
        for k in R:
            if R[k]['role'] not in C.classes(): raise UsageError('--%s: %r is not a role%s' % (k, R[k]['role'], C._guess(R[k]['role'], C.classes())))
        n = V.add(L, dict(q, **({'relations': R} if R else {})), num('seed', 1, 0, 10 ** 9, True), judge); s = n['stats']
        if s['faults']: print('no sound place for a %s; nothing was changed' % pos[1]); [print('  ' + f) for f in s['faults'][:6]]; return 1
        bad = _save(n, p); print('  moved: %s; taken away: %s' % (', '.join(s['moved']) or 'nothing', ', '.join(s['dropped']) or 'nothing')); return bad
    if cmd == 'disturb':
        if len(pos) < 2 and 'use' not in o and 'neglect' not in o: raise UsageError('disturb needs an event, --use or --neglect\n' + usage(cmd))
        n = V.disturb(L, pos[1] if len(pos) > 1 else None, num('use', 0, 0, 1) if 'use' in o else None, num('neglect', 0, 0, 4), num('seed', 1, 0, 10 ** 9, True), judge); p = o.get('out') or os.path.join(folder, '%s.%s.layout.json' % (b, pos[1] if len(pos) > 1 else 'neglect' if 'neglect' in o else 'use')); bad = _save(n, p)
        for x in n['stats']['told']: print('  ' + x)
        return bad
    if cmd == 'check':
        from lowpoly import compose_checks
        r = compose_checks.check(L, None, _layout(o['before']) if 'before' in o else None); print(json.dumps(r, indent=1) if o.get('json', 'no') in ('yes', 'true', '1') else compose_checks.text(r)); return 0 if r['ok'] else 1
    if cmd == 'shop':
        S = C.shop(L)
        for l in S: print('%-7s %2d x %-16s %s  %s' % (l['strength'], l['count'], l['role'], ' x '.join('%g' % x for x in l['size_m']), (l['make']['tool'] + ': ' + l['name']) if l['make'] else 'BRIEF ' + l['brief']))
        if not S: print('nothing: every thing has its model')
        if 'make' in o: print('wrote %d species and roles.json in %s; add the folder to "assets" of the request and solve again' % (len(C.make(S, o['make'])), o['make']))
        return 0
    if cmd == 'sheet':
        from lowpoly import compose_sheet
        if 'close' in o and o['close'] not in {i['id'] for i in L['items']}: raise UsageError('--close: no item %r' % o['close'])
        w = num('size', 900, 200, 1800, True); print('wrote', compose_sheet.sheet(L, o.get('out') or folder, b, (w, w * 3 // 4), o.get('close'))); return 0
    if cmd == 'scene':
        if 'into' in o and not os.path.isfile(o['into']): raise UsageError('--into: not found: %s' % o['into'])
        if 'into' in o and 'ter_version' in C.read(o['into']): raise UsageError('--into: %s is ground: write the scene without --into, then lp ter place %s %s <out.ter.json> --at x,z' % (o['into'], pos[1], o['into']))
        S, miss = C.scene(L, pos[1], o.get('into'), [h for h in o['hide'].split(',') if h and h != 'none'] if 'hide' in o else C.overhead(L)); print('wrote %s: %d things%s; lp scn scene %s shows it' % (pos[1], len(S['things']), ', left out (no model yet): ' + ', '.join(miss) if miss else '', pos[1])); return 0
    if o.get('origin', 'corner') not in ('corner', 'middle'): raise UsageError('--origin takes corner or middle')
    E = C.export(L, middle=o.get('origin') == 'middle'); C.write(pos[1], E); print('wrote %s: %d placements%s' % (pos[1], len(E['things']), '; no model yet for %s' % ', '.join(E['missing']) if E['missing'] else '')); return 0


def main(argv):
    for f in (sys.stdout, sys.stderr):
        try: f.reconfigure(encoding='utf-8')
        except Exception: pass
    try: return run(argv)
    except (UsageError, C.ComposeError, fx.FxError, OSError) as e:
        for line in getattr(e, 'faults', None) or getattr(e, 'errors', None) or [str(e)]: sys.stderr.write('lp compose: %s\n' % line)
        return 2


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))

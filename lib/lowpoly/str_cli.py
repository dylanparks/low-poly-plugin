"""lp build: buildings from a style, a mix of styles, or a whole site.

  lp build <request.json> [out.json | folder] [--check | --anyway]
      {"style": "viking_hall", "build": "hall", "size": "m", "storeys": 1, "wealth": 3, "climate": "cold_wet", "seed": 4}      one building, or a list of them: ordinary species for lp scn (str_build.py)
      {"build": "hall", "mix": {"lead": "ottoman", "support": "mughal", "accent": "courtyard_medina"}, "seed": 1}               one building of several styles, each with a job (str_mix.py)
      {"site": "palace" | "castle" | "camp" | "street", "style" or "mix": ...}      a folder of species and scene.json for lp scn scene (str_site.py)
      Each is judged by the support check before it is written, and one that could not stand is refused; --check prints what is strained too (lp scn check does all the rest),
      --anyway writes it whatever the judge says.
      "detail": "far" in a request, a building's or a site's: the same with half the triangles, for beyond 45 m (str_far.py). Same places, same file names: build into a second folder and swap by distance
  lp build <request.json> <name>.arch.json --save      keeps the request's mix as a style of its own; then {"style": "<name>.arch.json"}
  lp build --styles [words | id]                       the styles and how well each is built: built, rough or none; one id: its uses, parts and facts
A request that can't stand, or can't keep out its weather, is refused with the reason; exit 1."""
import json, os

from lowpoly import fx, scenery, str_build, str_mix, str_site, str_styles as A, str_support


def _styles(words):
    S = A.styles(); ids = [words] if words in S else A.find(words) if words else list(S)
    if not ids: print('no style like %r' % words); return 1
    if len(ids) == 1:
        s = A.get(ids[0]); f = s.facts; print('%s (%s), %s: %s' % (s.id, f['name'], f['region'], s.grade) + ('; lacks: ' + s.lacks if s.lacks else ''))
        if s.grade != 'none':
            for u, v in s.p('uses', {'house': {}}).items(): print('  build %-14s %s, %s m, storeys %s' % (u, v.get('form') or s.p('form', 'house'), ' x '.join('%g' % x for x in v.get('plan') or s.p('plan', [8, 6])), v.get('storeys') or s.p('storeys', [1, 1])))
            from lowpoly import str_forms                      # the forms register themselves  # noqa: F401
            can = str_build.FORMS.get(s.p('form', 'house'), {}).get('roofs')
            if can: print('  set.roof.type: %s (usual: %s); "roofs" below is what the real ones have' % (', '.join(can), s.recipe.get('roof', {}).get('type', 'gable')))
        for k in ('see', 'climate', 'load', 'walls', 'roofs', 'covers', 'openings', 'ornament', 'never', 'aka'): print('  %-9s %s' % (k, json.dumps(f[k], ensure_ascii=False) if isinstance(f.get(k), list) else f.get(k)))
        return 0
    fam = None
    for i in ids:
        s = A.get(i)
        if s.facts['family'] != fam: fam = s.facts['family']; print(fam.replace('_', ' '))
        print('  %-6s %-24s %s%s' % (s.grade, i, ', '.join(s.p('uses', {'house': {}})) if s.grade != 'none' else '-', '   lacks: ' + s.lacks if s.lacks else ''))
    g = [A.get(i).grade for i in ids]; print(', '.join('%d %s' % (g.count(x), x) for x in A.GRADES)); return 0


def _write(path, d):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f: json.dump(d, f, indent=1, ensure_ascii=False); f.write('\n')


def _slug(name, other='building'):
    """a name as a file's: letters, digits and _, none that Windows keeps for itself"""
    n = ''.join(c for c in str(name).lower().replace(' ', '_') if c.isalnum() or c == '_')[:60].strip('_') or other; return n + '_' if n in ('con', 'prn', 'aux', 'nul') or n[:3] in ('com', 'lpt') and n[3:].isdigit() else n


def _judged(path, d, notes, flags):
    """(what to print, may it be written)"""
    I = scenery.assemble(scenery.Species(d), 0); m = I.mesh([], {}); far = (d.get('built') or {}).get('detail') == 'far'
    if far: return ['wrote %s: %s, far, %d triangles; only looked at, so its support is not judged: build the full one too' % (path, d['name'], len(m['T']))], True
    J = str_support.judge(I)
    if J.verdict == 'impossible' and '--anyway' not in flags: return ['refused: %s could not stand; another seed or size may, or --anyway writes it' % d['name']] + ['    ' + x for x in J.text(4)], False
    return ['wrote %s: %s, %s, %d triangles, %.1f m high, %d materials' % (path, d['name'], d['class'], len(m['T']), max(p[1] for p in m['P']), len(d['materials']))] + ['  ' + n for n in notes] + ['  support: ' + J.verdict] + ['    ' + x for x in (J.text(8) if '--check' in flags and J.verdict != 'plausible' else [])], True


def _site(r, folder, out, flags):
    """a site is written whole or not at all: a scene that names a part which could not stand is no scene"""
    S = str_site.site(r, folder); L = [(f, d, *_judged(os.path.join(out, f), d, [], flags)) for f, d in S['species'].items()]; no = [f for f, _, _, ok in L if not ok]
    if no: [print(x) for _, _, T, ok in L if not ok for x in T]; print('nothing written: %d of %d parts could not stand (%s)' % (len(no), len(L), ', '.join(no))); return 1
    for f, d, T, _ in L: _write(os.path.join(out, f), d); [print(x) for x in T]
    p = os.path.join(out, 'scene.json'); _write(p, S['scene']); print('wrote %s: %d things; lp scn scene %s shows it' % (p, len(S['scene']['things']), p)); [print('  ' + x) for x in S['report']]; return 0


def main(argv):
    if not argv or argv[0] in ('-h', '--help'): print(__doc__); return 0
    if argv[0] == '--styles': return _styles(' '.join(argv[1:]))
    flags = {a for a in argv if a.startswith('--')}; pos = [a for a in argv if not a.startswith('--')]
    if flags - {'--check', '--save', '--anyway'}: print('no option %s; lp build --help' % ', '.join(sorted(flags - {'--check', '--save', '--anyway'}))); return 2
    if not 1 <= len(pos) <= 2: print('lp build <request.json> [out.json | folder]; lp build --help'); return 2
    try:
        with open(pos[0], encoding='utf-8-sig') as f: reqs = json.load(f)
    except (OSError, ValueError) as e: print('%s: %s' % (pos[0], e)); return 1
    folder = os.path.dirname(os.path.abspath(pos[0])); stem = os.path.splitext(os.path.basename(pos[0]))[0]; many = isinstance(reqs, list); L = reqs if many else [reqs]; bad = 0
    if not L or not all(isinstance(r, dict) for r in L): print('%s: a request, or a list of them' % pos[0]); return 1
    if '--save' in flags:
        if many or 'mix' not in L[0] or len(pos) < 2 or not pos[1].endswith('.arch.json'): print('--save: one request with "mix", and a file that ends in .arch.json'); return 2
        try: str_mix.plan(L[0]['mix'], folder); _write(pos[1], str_mix.save(L[0], L[0].get('name') or os.path.basename(pos[1])[:-10])); print('wrote', pos[1]); return 0
        except (ValueError, fx.FxError, OSError) as e: print('refused:', e); return 1
    for i, r in enumerate(L):
        try:
            if 'site' in r: bad += _site(r, folder, (pos[1] if len(pos) > 1 else os.path.join(folder, stem + '_site')) + ('_%d' % (i + 1) if many else ''), flags); continue
            K = str_build.kit(r, folder); name = _slug(r.get('name') or '%s_%d' % (K.use, i + 1))
            if many: p = os.path.join(pos[1] if len(pos) > 1 else os.path.join(folder, stem + '_built'), '%02d_%s.json' % (i + 1, name))
            else: p = pos[1] if len(pos) > 1 else os.path.join(folder, stem + '_built.json')
            if os.path.isdir(p): p = os.path.join(p, name + '.json')
            T, ok = _judged(p, K.d, K.notes, flags)
            if ok: _write(p, K.d)
            [print(x) for x in T]; bad += not ok
        except (ValueError, fx.FxError, OSError) as e: print('refused%s: %s' % (' %d' % (i + 1) if many else '', e)); bad += 1
    return 1 if bad else 0

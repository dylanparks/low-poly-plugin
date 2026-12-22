"""The JavaScript assembler (tools/scn_asm.js) against scenery.py on the very data a page holds, its mipmaps, and the page lp scn view writes.
python3 -m unittest discover -s tests. The comparison needs node, all of it Pillow; run this file with --report [species.json ...] for the largest
difference of each field over 200 seeds."""
import json, math, os, re, shutil, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, '..', 'lib'), HERE]
from lowpoly import fx, scenery  # noqa: E402
from scn_zoo import ZOO  # noqa: E402
try:
    from PIL import Image
    from lowpoly import scn_cli, scn_render
    from lowpoly.tools import scn_view
except ImportError: Image = None
NODE = shutil.which('node'); ASM = os.path.abspath(os.path.join(HERE, '..', 'lib', 'lowpoly', 'tools', 'scn_asm.js')); EXAMPLE = os.path.join(HERE, '..', 'skills', 'lowpoly-scenery', 'references', 'example-species.json')
RUN = """const A = require(process.argv[1]), I = JSON.parse(require('fs').readFileSync(0, 'utf8'));
const out = I.cases.map(c => { const p = I.pieces[c.piece], i = A.assemble(p, c.seed, { lod: c.lod }), m = A.merge(p, i), M = A.matrix(i, 15, [1, 2, 3]);
  return { base: i.base.id, light: i.light, tint: i.tint, pose: i.pose, parts: i.placements.map(q => q.part), sockets: i.placements.map(q => q.socket), ids: i.placements.map(q => q.i), parents: i.placements.map(q => q.parent ? i.placements.indexOf(q.parent) : -1),
    pos: i.placements.map(q => q.pos), q: i.placements.map(q => q.q), scale: i.placements.map(q => q.scale), mirror: i.placements.map(q => q.mirror), P: m.P, N: m.N, UV: m.UV, C: m.C, T: m.T,
    posed: m.P.map(v => [0, 1, 2].map(k => M[k] * v[0] + M[4 + k] * v[1] + M[8 + k] * v[2] + M[12 + k])) }; });
process.stdout.write(JSON.stringify({ out, stream: I.names.map(A.stream), spots: A.spots(30, 2.5, 9, 6) }));"""


def deep():
    """what the zoo leaves out: weighted bases, tint, ground shade, lean, windows of t, max, light bias, LODs, mirrored parents with children"""
    d = json.loads(json.dumps(ZOO['herb'])); d.update(name='Test Deep', instance={'lean_share': .6, 'lean_deg': [2, 9], 'tint_value': .3, 'tint_warm': .1, 'width': [.8, 1.2]}, ground_shade=[.4, .5])
    two = json.loads(json.dumps(d['bases']['one'])); two['weight'] = 2.5; two['pieces'][0]['bend_deg'] = 40; d['bases']['two'] = two; g = d['groups']; g['twig'].update(pool=[{'part': 'twig', 'weight': 3, 't': [0, .8]}, {'part': 'leaf', 'max': 2}], light_bias=.3, roll_deg=[0, 360], roll_step_deg=30, mirror=.7)
    g['leaves'].update(light_bias=.2, lod_drop=1, swing_deg=[-20, 20], pitch_deg=[-15, 30], size=[.5, 1.5]); return d


def compare(pieces, seeds, lods=(0,)):
    """({field: largest difference}, placements compared, corners compared, [where the two disagree in kind]). pieces: {name: (Species, page data)}"""
    cases = [dict(piece=n, seed=s, lod=l) for n in pieces for s in seeds for l in lods]; names = ['', 'a', 'tier', 'écorce']
    r = subprocess.run([NODE, '-e', RUN, ASM], input=json.dumps({'cases': cases, 'pieces': {n: {k: v for k, v in x[1].items() if k != 'pictures'} for n, x in pieces.items()}, 'names': names}), capture_output=True, text=True, encoding='utf-8')
    if r.returncode: raise AssertionError(r.stderr)
    got = json.loads(r.stdout); worst, bad, parts, corners = {}, [], 0, 0
    def same(a, b, field, where):
        if a is None or isinstance(a, (str, bool)) or b is None: bad.append('%s: %r, %r' % (where, a, b)) if a != b else None
        elif isinstance(a, (int, float)): worst[field] = max(worst.get(field, 0.0), abs(a - b))
        elif isinstance(a, dict): [same(a[k], b.get(k), field + '.' + k, where) for k in a]
        elif len(a) != len(b): bad.append('%s: %d values, %d' % (where, len(a), len(b)))
        else: [same(x, y, field, where) for x, y in zip(a, b)]
    if got['stream'] != [scenery.stream(n) for n in names]: bad.append('stream')
    same(scn_render.spots(30, 2.5, 9), [s['at'] for s in got['spots']], 'spots', 'spots'); same([[fx.hash32(9, 78, n, 2), int(fx.rnd(9, 78, n, 1) * 6)] for n in range(30)], [[s['seed'], s['variant']] for s in got['spots']], 'copies', 'spots')
    for c, g in zip(cases, got['out']):
        i = scenery.assemble(pieces[c['piece']][0], c['seed'], c['lod']); m = i.mesh(); L = i.placements; w = '%s seed %d lod %d' % (c['piece'], c['seed'], c['lod']); parts += len(L); corners += len(m['P'])
        want = dict(base=i.base, light=i.light, tint=i.tint, pose=i.pose, parts=[p.part for p in L], sockets=[p.socket for p in L], ids=[p.i for p in L], parents=[-1 if p.parent is None else L.index(p.parent) for p in L], pos=[p.pos for p in L], q=[p.q for p in L], scale=[p.s for p in L],
                    mirror=[p.mirror for p in L], P=m['P'], N=m['N'], UV=m['UV'], C=m['C'], posed=i.posed((1, 2, 3), 15, m)['P'])
        for k, v in want.items(): same(v, g[k], k, w + ' ' + k)
        if [list(t) for t in m['T']] != g['T']: bad.append('%s: %d of %d triangles differ' % (w, sum(list(a) != b for a, b in zip(m['T'], g['T'])), len(m['T'])))
    return worst, parts, corners, bad


def held(species, folder):
    out = {}
    for n, d in species.items():
        p = os.path.join(folder, n + '.json')
        with open(p, 'w', encoding='utf-8') as fh: json.dump(d, fh)
        out[n] = (scenery.Species(d), scn_view.from_species(p))
    return out


@unittest.skipUnless(NODE and Image, 'needs node and Pillow')
class Parity(unittest.TestCase):
    def test_every_piece(self):
        with tempfile.TemporaryDirectory() as t: pieces = held(dict(ZOO, deep=deep(), example=scenery.load(EXAMPLE)), t)
        worst, parts, corners, bad = compare(pieces, list(range(24)) + [2026, 4294967295]); self.assertEqual(bad[:9], []); self.assertGreater(parts, 1000); self.assertLess(max(worst.values()), 2e-5, worst)
        self.assertEqual({k: v for k, v in worst.items() if k in ('ids', 'parents', 'copies')}, {'ids': 0, 'parents': 0, 'copies': 0})

    def test_lods(self):
        with tempfile.TemporaryDirectory() as t: pieces = held({'deep': deep(), 'example': scenery.load(EXAMPLE)}, t)
        worst, _, _, bad = compare(pieces, range(8), (1, 2)); self.assertEqual(bad, []); self.assertLess(max(worst.values()), 2e-5, worst)

    def test_from_an_export(self):
        """the same from the files an engine gets"""
        with tempfile.TemporaryDirectory() as t:
            scn_cli.export(EXAMPLE, t, 2); self.assertEqual([os.path.basename(p) for p in scn_view.find([t])], [f for f in os.listdir(t) if f.endswith('.scn.json')])
            piece = scn_view.from_export(scn_view.find([t])[0]); worst, _, _, bad = compare({'x': (scenery.Species(scenery.load(EXAMPLE)), piece)}, range(12)); self.assertEqual(bad, []); self.assertLess(max(worst.values()), 2e-5, worst)

    def test_a_wrong_port_is_caught(self):
        global ASM
        with tempfile.TemporaryDirectory() as t:
            with open(ASM, encoding='utf-8') as fh: src = fh.read()
            wrong = src.replace('ROLL: 26, MIRROR: 27', 'ROLL: 27, MIRROR: 26').replace("'./fx_sim.js'", json.dumps(os.path.join(os.path.dirname(ASM), 'fx_sim.js'))); p = os.path.join(t, 'x.js')
            with open(p, 'w', encoding='utf-8') as fh: fh.write(wrong)
            pieces = held({'bush': ZOO['bush']}, t); keep = ASM
            try: ASM = p; worst, _, _, bad = compare(pieces, range(3))
            finally: ASM = keep
            self.assertTrue(bad or max(worst.values()) > 1e-3)


@unittest.skipUnless(Image, 'needs Pillow')
class Page(unittest.TestCase):
    def test_mipmaps_keep_the_leaves(self):
        d = scenery.resolve(scenery.load(EXAMPLE))[0]; from lowpoly import scn_textures
        L = scn_view.mips(scn_textures.atlas(d), 0.5, 'mask'); share = [sum(m.getchannel('A').histogram()[128:]) / (m.width * m.height) for m in L]; self.assertEqual(L[-1].size, (1, 1))
        for m, s in zip(L, share):
            if min(m.size) >= 8: self.assertLess(abs(s - share[0]), 0.03, m.size)
        for a, b in zip(L, L[1:]): self.assertEqual(b.size, tuple(max(1, n // 2) for n in a.size))
        im = Image.new('RGBA', (8, 8), (90, 110, 60, 0)); im.paste((90, 110, 60, 255), (0, 0, 3, 8)); self.assertTrue(all(abs(e - c) <= 2 for m in scn_view.mips(im, 0.5, 'mask') for b, c in zip(m.split(), (90, 110, 60)) for e in b.getextrema()))       # no dark fringe

    def test_one_file(self):
        with tempfile.TemporaryDirectory() as t:
            bush = dict(ZOO['bush'], about='</script><b>', textures=dict(ZOO['bush']['textures'], sets={'snow': {'palette': {'leaf': '#e0e4e8'}}})); p = os.path.join(t, 'bush.json')
            with open(p, 'w', encoding='utf-8') as fh: json.dump(bush, fh)
            with open(os.path.join(t, 'golden.json'), 'w') as fh: fh.write('{}')
            self.assertEqual(scn_view.find([t]), [os.path.normpath(p)]); self.assertRaises(fx.FxError, scn_view.find, [os.path.join(t, 'none*')])
            with open(scn_view.build([t, EXAMPLE], os.path.join(t, 'out'), 'A & B'), encoding='utf-8') as fh: html = fh.read()
            self.assertIn('<title>A &amp; B</title>', html); self.assertEqual(html.count('</script>'), 3); self.assertNotRegex(html, r'__(DATA|SIM|ASM|STYLE|TITLE|FX:\w+)__|https?://|src="')
            D = json.loads(re.search(r'const DATA = (.*);\n', html).group(1)); self.assertEqual([x['kind'] for x in D['pieces']], ['tree', 'bush']); self.assertEqual(set(D['pieces'][1]['pictures']), {'default', 'snow'}); self.assertNotIn(t.replace('\\', '/'), html.replace('\\\\', '/'))
            if NODE:
                for k, js in enumerate(re.findall(r'<script>\n(.*?)</script>', html, re.S)):
                    q = os.path.join(t, 's%d.js' % k)
                    with open(q, 'w', encoding='utf-8') as fh: fh.write(js)
                    r = subprocess.run([NODE, '--check', q], capture_output=True, text=True); self.assertEqual(r.returncode, 0, r.stderr)

    def test_cli(self):
        cli = os.path.join(HERE, '..', 'lib', 'lowpoly', 'cli.py'); run = lambda *a: subprocess.run([sys.executable, '-I', cli, 'scn', 'view'] + list(a), capture_output=True, text=True, encoding='utf-8')
        with tempfile.TemporaryDirectory() as t:
            r = run(EXAMPLE, t); self.assertEqual(r.returncode, 0, r.stderr); self.assertTrue(os.path.isfile(os.path.join(t, 'scenery.html')))
            self.assertEqual(run(EXAMPLE).returncode, 2); self.assertEqual(run(os.path.join(t, 'no.json'), t).returncode, 2); self.assertIn('lp scn view', run('--help').stdout)


if __name__ == '__main__':
    if '--report' in sys.argv:
        files = sys.argv[sys.argv.index('--report') + 1:]
        with tempfile.TemporaryDirectory() as t: pieces = {scenery.slug(scenery.load(f)['name']): (scenery.Species(scenery.load(f)), scn_view.from_species(f)) for f in files} or held(dict(ZOO, deep=deep(), example=scenery.load(EXAMPLE)), t)
        worst, parts, corners, bad = compare(pieces, range(200)); print('%d pieces x 200 seeds: %d placements, %d corners, %d mismatches; largest differences: %s' % (len(pieces), parts, corners, len(bad), ', '.join('%s %.2g' % kv for kv in sorted(worst.items(), key=lambda kv: -kv[1])))); print('\n'.join(bad[:20]))
    else: unittest.main()

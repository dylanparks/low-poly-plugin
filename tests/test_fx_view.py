"""The JavaScript simulation (tools/fx_sim.js) against the Python one, item by item and field by field, and the page lp fx view writes.
python3 -m unittest discover -s tests. The comparison needs node; run this file with --report to see the largest difference of each field."""
import json, math, os, re, shutil, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'lib'))
from lowpoly import fx  # noqa: E402
try: import PIL  # noqa: F401
except ImportError: PIL = None
NODE = shutil.which('node'); SIM = os.path.abspath(os.path.join(HERE, '..', 'lib', 'lowpoly', 'tools', 'fx_sim.js'))
SAMPLE = os.path.join(HERE, '..', 'skills', 'lowpoly-effects', 'examples', 'hearth-dart.json')
RUN = """const F = require(process.argv[1]), I = JSON.parse(require('fs').readFileSync(0, 'utf8'));
const out = I.cases.map(c => { const pv = c.effect.preview || {}, rig = new F.StandRig({ target: pv.target, swing: pv.swing, move: pv.move, at: I.at, reach: I.reach });
  const s = new F.Sim(c.effect, { seed: c.seed, detail: c.detail, stop: c.stop === null ? Infinity : c.stop, sockets: (n, t) => rig.get(n, t) }), e = s.end();
  return { end: e === Infinity ? null : e, cues: s.cues().map(x => x.t), states: c.times.map(t => s.state(t)), live: c.times.map(t => s.live(t)) }; });
process.stdout.write(JSON.stringify({ hash: I.hash.map(a => F.hash32(...a)), out }));"""


def text(p):
    with open(p, encoding='utf-8') as fh: return fh.read()


def every():
    """effects that between them use every key a simulation reads: each shape, primitive, mover, follow and clock"""
    b = {'alpha_curve': [[0, 0], [0.2, 1], [1, 0.1]], 'life_s': [0.4, 1.1], 'emit': {'burst': 6, 'stagger_s': 0.07}, 'size_m': [0.1, 0.4], 'velocity': {'out': [0.5, 2], 'random': [0, 1]}}
    L = lambda **k: dict(json.loads(json.dumps(b)), **k)
    shapes = [L(shape=dict({'kind': k, 'r': [0.2, 0.7], 'h': [0, 1.5]}, **x), velocity={'out': [0.2, 1], 'along': [1, 2], 'cone_deg': 25, 'swirl': [0.5, 2], 'random': 0.3}, axis=a, angle=[0, 6], spin_rads=[-3, 3])
              for k, x, a in (('point', {}, [0, 1, 0]), ('sphere', {'upper': True}, [1, 0.2, 0]), ('ring', {'even': True, 'phase': 1}, [0, 0, 1]), ('cylinder', {}, [0.3, 1, -0.4]), ('disc', {}, [0, -1, 0]),
                              ('spiral', {'turns': 2, 'arms': 3, 'steps': 9}, [0, 1, 0]), ('line', {'to': 'head'}, [0, 1, 0]), ('line', {'to': 'head', 'even': True}, [0, 1, 0]), ('box', {'size': [1, 2, 3]}, [1, 1, 1]))]
    motion = [L(gravity_ms2=[-12, -6], floor={'y': 0.05, 'bounce': 0.5, 'friction': 0.2}, socket='chest', spin_rads=[4, 9], primitive='mesh', mesh={'shape': 'shard'}),
              L(gravity_ms2=-9.8, floor={'die': True}, socket='chest'), L(gravity_ms2=-9.8, floor={'bounce': 0.8}, drag={'k': [1, 3]}, velocity={'along': [2, 5], 'cone_deg': 40}, life_s=2),
              L(drag={'k': [2, 6], 'window': [0.1, 0.4]}, forces=[{'acc': [3, 0, 1], 'window': [0, 0.3], 'vary': True}, {'out': -4, 'window': [0.2, 0.6]}, {'acc': [0, 2, 0], 'vary': True}]),
              L(orbit_rads=[2, 4], radius_curve=[[0, 1], [1, 0.1]], wander={'amp_m': 0.2, 'hz': 1.5}, follow={'pos': True}, shape={'kind': 'ring', 'r': 0.8}),
              L(home={'to': 'weapon_tip', 'power': 1.7}, inherit=0.5, socket='weapon_tip', emit={'rate': 30, 'for_s': 0.8}),
              L(follow={'pos': True, 'rot': True}, socket='weapon_tip', offset_m=[0.1, 0.2, 0.3], axis=[0, 0, 1], velocity={'along': 2}, primitive='tube', tube={'r_bottom': [[0, 0.1], [1, 1]], 'top': [[0, 0], [1, 2]]}, uv_scroll=[0.2, -1], uv_repeat=[3, 1]),
              L(follow={'pos': True, 'rot': True}, socket='hand_r', aim='target', velocity={'along': 3}, align='velocity', stretch_s=0.1, aspect=2),
              L(follow={'pos': True}, socket='weapon_base', shape={'kind': 'line', 'to': 'weapon_tip', 'r': 0.05})]
    looks = [L(pulse={'period_s': 0.4, 'amount': 0.5, 'of': 'both'}, flicker={'hz': 14, 'amount': 0.4}, colour=[[0, [1, 0.5, 0]], [0.5, [1, 1, 0]], [0.5, [0, 1, 1]], [1, [0, 0, 1]]], colour_jitter=0.4, intensity=1.5),
             L(flipbook={'cols': 4, 'rows': 2, 'fps': 9, 'random_start': True}, texture='smoke', align='ground', blend='alpha', order=-1), L(flipbook={'cols': 4, 'rows': 2, 'frames': 7, 'fps': 0}, texture='smoke', align='axis'),
             L(primitive='ring', ring={'inner': [[0, 0.2], [1, 0.9]]}, uv_flip=True, fade_s=[0.1, 0.2]), L(primitive='sphere', spin_rads=2), L(primitive='disc'), L(primitive='decal', order=-2), L(primitive='light'),
             L(primitive='beam', socket='hand_r', beam={'to': 'target', 'points_per_m': 3, 'jitter_m': 0.3, 'repeat_m': 1}), L(primitive='beam', socket='orb', follow={'pos': False}, beam={'to': 'dart', 'points_per_m': 2, 'jitter_m': 0.1}),
             L(primitive='ribbon', socket='weapon_base', life_s='hold', emit={'burst': 1}, stage='go', ribbon={'to': 'weapon_tip', 'trail_s': 0.3}), L(primitive='ribbon', ribbon={'points': 7, 'trail_s': 0.2, 'width_curve': [[0, 0.3], [0.4, 1], [1, 0]]}),
             L(socket='dart', stage='fly', emit={'rate': 60}), L(socket='orb', emit={'rate': 25, 'for_s': 1, 'jitter': 0.5}, detail_min=0.6)]
    more = [L(id='lump', gravity_ms2=-9, velocity={'along': [4, 8], 'cone_deg': 50}, floor={'y': 0.1, 'bounce': 0.4}, primitive='mesh', lean_deg=[10, 60], shape={'kind': 'ring', 'r': 0.5}),
            L(id='arm', emit={'rate': 90, 'for_s': 1.2, 'from': 'lump'}, inherit=0.3, textures=['smoke', 'smoke_2', 'flame'], colour_2=[[0, [0, 1, 0]], [1, [0, 0, 1]]], rim=[[0, [1, 0, 0]], [1, [0.2, 0, 0]]], colour_jitter=0.3, stage='go'),
            L(id='puffs', emit={'burst': 30, 'stagger_s': 0.03, 'from': 'arm'}, shape={'kind': 'sphere', 'r': [0, 0.2], 'jitter_m': 0.2}, scale_s=[0.1, 0.2]), L(emit={'rate': 9, 'for_s': 0.5, 'from': 'puffs'}, stage='end'),
            L(shape={'kind': 'spiral', 'r': [0.3, 0.8], 'h': [0, 2], 'turns': 2, 'arms': 2, 'jitter_m': 0.15}, wander={'amp_m': 0.3, 'hz': 0.7, 'shared': True}, socket='target_2'),
            L(primitive='mesh', mesh={'shape': 'spike'}, shape={'kind': 'disc', 'r': [0, 1]}, lean_deg=25, axis=[0.2, 1, 0], rim='#ffffff', socket='target_3_ground', velocity={}), L(primitive='beam', socket='target_2', beam={'to': 'target_3'}),
            L(primitive='ribbon', socket='weapon_tip', ribbon={'to': 'weapon_base'}, follow={'pos': True}, rim=[1, 0, 0])]
    mv = {'dart': {'from': 'hand_r', 'to': 'target', 'speed_ms': 9, 'arc_m': 0.6, 'ease': 1.6, 'wobble': {'r_m': 0.2, 'turns': 3}}, 'orb': {'orbit': 'chest', 'r_m': 0.8, 'rads': 5, 'phase': 1, 'h_m': 0.3, 'rise_ms': 0.4, 'start_s': 0.2}}
    base = {'family': 'spell', 'duration_s': 3.0, 'stages': [{'name': 'go', 'duration_s': 1.4}, {'name': 'fly', 'after': 'go', 'start_s': 0.1, 'mover': 'dart'}, {'name': 'end', 'after': 'fly', 'duration_s': 0.5}], 'movers': mv,
            'shake': [{'stage': 'fly', 'start_s': 0.1, 'strength_m': 0.1, 'duration_s': 0.2}], 'events': [{'name': 'x', 'stage': 'end', 'at_s': 0.05}], 'preview': {'target': [1, 1, 4], 'swing': [0.1, 0.7], 'move': [0.5, 0, 1]}}
    loop = {'family': 'aura', 'loop': 'until_stopped', 'prewarm_s': 1.5, 'desync': {'first_delay': [0, 0.6], 'period': [0.5, 0.9]}, 'movers': {'orb': mv['orb']},
            'stages': [{'name': 'on'}, {'name': 'off', 'after': 'stop', 'start_s': 0.1, 'duration_s': 0.6}, {'name': 'last', 'after': 'off', 'duration_s': 0.3}], 'preview': {'move': [0, 0, 1.2]},
            'layers': [L(emit={'rate': 40}, socket='foot_l'), L(repeat={}, inherit=1, socket='foot_r'), L(repeat={'every': 0.7, 'count': 3}, desync=False), L(life_s='hold', emit={'burst': 5}, shape={'kind': 'ring', 'r': 1, 'even': True}, orbit_rads=2, follow={'pos': True}, fade_s=[0.3, 0.4]),
                       L(repeat={'every': [0.3, 0.8]}, emit={'rate': 20, 'for_s': 0.2}), L(stage='off', emit={'burst': 9}, socket='orb'), L(stage='last', emit={'rate': 30}), L(primitive='ribbon', socket='orb', life_s='hold', emit={'burst': 1})]}
    return [dict(base, name='shapes', layers=shapes), dict(base, name='motion', layers=motion), dict(base, name='looks', layers=looks), dict(loop, name='loop'), dict(base, name='more', layers=more)]


def compare(effects, seeds=(0, 7, 4294967295), n=9):
    """({field: largest difference}, items compared, [where the two disagree in kind])"""
    cases, sims = [], []
    for e in effects:
        E = fx.resolve(e)[0]; loop = E['loop'] == 'until_stopped'
        for k, seed in enumerate(seeds):
            stop = [None, 2.3, 0.9][k % 3] if loop else None; detail = 0.5 if k == 2 else 1.0; s = fx.Sim(E, seed, detail=detail, stop_s=stop, resolved=True); end = min(s.end(), 6.0)
            times = [0.0] + [round(end * (i + 0.37) / n, 4) for i in range(n)]; cases.append(dict(effect=E, seed=seed, stop=stop, detail=detail, times=times)); sims.append(s)
    known = [[0, 0, 0, 0], [1, 2, 3, 4], [4294967295, 31, 100000, 42]]
    r = subprocess.run([NODE, '-e', RUN, SIM], input=json.dumps({'cases': cases, 'at': fx.StandRig.AT, 'reach': fx.StandRig.REACH, 'hash': known}), capture_output=True, text=True, encoding='utf-8')
    if r.returncode: raise AssertionError(r.stderr)
    got = json.loads(r.stdout); worst, bad, items = {}, [], 0
    def same(a, b, field, where):
        if isinstance(a, bool) or a is None or isinstance(a, str): bad.append('%s: %r, %r' % (where, a, b)) if a != b else None
        elif isinstance(a, (int, float)):
            if not isinstance(b, (int, float)): bad.append('%s: %r, %r' % (where, a, b)); return
            worst[field] = max(worst.get(field, 0.0), abs(a - b))
        elif len(a) != len(b): bad.append('%s: %d values, %d' % (where, len(a), len(b)))
        elif isinstance(a, dict):
            if set(a) != set(b): bad.append('%s: %s' % (where, sorted(set(a) ^ set(b)))); return
            for k in a: same(a[k], b[k], k if field == 'item' else field, where + '.' + k)
        else:
            for k, (x, y) in enumerate(zip(a, b)): same(x, y, field, '%s[%d]' % (where, k))
    same([fx.hash32(*a) for a in known], got['hash'], 'hash', 'hash')
    for c, s, g in zip(cases, sims, got['out']):
        w = '%s seed %d' % (c['effect']['name'], c['seed']); same(None if s.end() == fx.INF else s.end(), g['end'], 'end', w + ' end'); same([q['t'] for q in s.cues()], g['cues'], 'cues', w + ' cues')
        for t, js, lv in zip(c['times'], g['states'], g['live']):
            py = s.state(t); items += len(py); same(s.live(t), lv, 'live', '%s t %g live' % (w, t))
            if len(py) != len(js): bad.append('%s t %g: %d items, %d' % (w, t, len(py), len(js))); continue
            for a, b in zip(py, js): same(a, b, 'item', '%s t %g %s %d' % (w, t, a['id'], a['n']))
    return worst, items, bad


@unittest.skipUnless(NODE, 'needs node')
class Parity(unittest.TestCase):
    def test_every_feature(self):
        E = every(); self.assertEqual([fx.validate(e) for e in E], [[]] * len(E)); worst, items, bad = compare(E)
        self.assertEqual(bad, []); self.assertGreater(items, 2000); self.assertLess(max(worst.values()), 1e-6, worst)
        for k in ('pos', 'velocity', 'alpha', 'size', 'colour', 'angle', 'points', 'edge', 'uv_offset', 'frame', 'spin_axis', 'r_top', 'height', 'rim', 'axis'): self.assertIn(k, worst)      # the comparison reached them

    def test_sample(self):
        d = os.path.dirname(SAMPLE); worst, items, bad = compare([fx.load(os.path.join(d, f)) for f in sorted(os.listdir(d))], (0, 1), 12); self.assertEqual(bad, []); self.assertLess(max(worst.values()), 1e-6, worst)

    def test_a_wrong_port_is_caught(self):
        global SIM
        with tempfile.TemporaryDirectory() as d:
            src = text(SIM); keep, p = SIM, os.path.join(d, 'x.js'); wrong = src.replace('WANDER: 26', 'WANDER: 27'); self.assertNotEqual(src, wrong)
            with open(p, 'w', encoding='utf-8') as fh: fh.write(wrong)
            try: SIM = p; worst, _, bad = compare(every()[1:2], (0,))
            finally: SIM = keep
            self.assertTrue(bad or max(worst.values()) > 1e-3)


@unittest.skipUnless(PIL, 'needs Pillow')
class Page(unittest.TestCase):
    def test_one_file(self):
        from lowpoly.tools import fx_view
        with tempfile.TemporaryDirectory() as d:
            e = every()[2]; e['about'] = '</script><b>'; p = os.path.join(d, 'looks.json')
            with open(p, 'w', encoding='utf-8') as fh: json.dump(e, fh)
            with open(os.path.join(d, 'golden.json'), 'w') as fh: fh.write('{}')
            self.assertEqual(fx_view.find([d]), [os.path.normpath(p)]); self.assertRaises(fx.FxError, fx_view.find, [os.path.join(d, 'none*')])
            html = text(fx_view.build([d, SAMPLE, SAMPLE], os.path.join(d, 'out'), title='A & B'))
            self.assertIn('<title>A &amp; B</title>', html); self.assertEqual(html.count('</script>'), 2); self.assertNotRegex(html, r'__(DATA|SIM|TITLE)__|https?://|src="')
            D = json.loads(re.search(r'const DATA = (.*);\n', html).group(1)); self.assertEqual([x['slug'] for x in D['effects']], ['looks', 'hearth-dart'])
            self.assertEqual(len(D['textures'][D['effects'][0]['textures']['smoke#4x2']]['images']), 8)
            for x in D['effects']:
                for l in x['effect']['layers']:
                    if l['texture'] and l['primitive'] not in ('mesh', 'light'): self.assertIn(x['textures'][l['texture'] + ('#4x2' if l['flipbook'] else '')], D['textures'])
            if NODE:
                for k, js in enumerate(re.findall(r'<script>\n(.*?)</script>', html, re.S)):
                    q = os.path.join(d, 's%d.js' % k)
                    with open(q, 'w', encoding='utf-8') as fh: fh.write(js)
                    r = subprocess.run([NODE, '--check', q], capture_output=True, text=True); self.assertEqual(r.returncode, 0, r.stderr)

    def test_cli(self):
        cli = os.path.join(HERE, '..', 'lib', 'lowpoly', 'cli.py'); run = lambda *a: subprocess.run([sys.executable, '-I', cli, 'fx', 'view'] + list(a), capture_output=True, text=True, encoding='utf-8')
        with tempfile.TemporaryDirectory() as d:
            r = run(SAMPLE, d); self.assertEqual(r.returncode, 0, r.stderr); self.assertTrue(os.path.isfile(os.path.join(d, 'effects.html')))
            self.assertEqual(run(SAMPLE).returncode, 2); self.assertEqual(run(os.path.join(d, 'no.json'), d).returncode, 2); self.assertIn('lp fx view', run('--help').stdout)


if __name__ == '__main__':
    if '--report' in sys.argv:
        for name, E, a in (('every feature', every(), ()), ('the sample', [fx.load(SAMPLE)], ((0, 1, 99), 20))):
            worst, items, bad = compare(E, *a); print('%s: %d items, %d mismatches; largest differences: %s' % (name, items, len(bad), ', '.join('%s %.2g' % kv for kv in sorted(worst.items(), key=lambda kv: -kv[1])))); print('\n'.join(bad[:20]))
    else: unittest.main()

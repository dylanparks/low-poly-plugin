"""One settings file for what a game's camera and scale ask (lib/lowpoly/settings.py): the defaults change nothing, and another view reaches the builder, the checks, the composer and the command line."""
import json, os, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'lib'))
from lowpoly import compose, scenery, scn_faults, settings, str_build as B  # noqa: E402

COTTAGE = {'style': 'fantasy_village', 'build': 'cottage', 'seed': 4}
FIRST, TRUE = {'view': 'first'}, {'doors': 'true', 'storeys': 'true'}


def door(d): i = scenery.assemble(scenery.Species(d), 0); return max((w, h) for z in i.pieces for w, h, sill, _ in scn_faults._openings(z) if sill < .3 and h > 1.2)


class Reader(unittest.TestCase):
    def setUp(self): self.was = os.environ.pop(settings.ENV, None)
    def tearDown(self): os.environ.pop(settings.ENV, None); self.was and os.environ.__setitem__(settings.ENV, self.was)

    def test_defaults_are_what_was_always_there(self):
        S = settings.active(); self.assertIs(S.human(), settings.HUMAN); self.assertEqual(S.door([1.4, 2.35]), [1.4, 2.35]); self.assertEqual(S.storey(2.9), 2.9); self.assertEqual([S.pitch(p) for p in (38.0, 40.0, 48)], [38.0, 40.0, 48])
        self.assertEqual(S.eye(), (40.0, 35.0)); self.assertEqual(S.camera(), {'pitch_deg': 50, 'heading_deg': 0}); self.assertEqual(S.under(), 'soffit'); self.assertEqual(S.mark(), {}); g = {'cards': True}; self.assertIs(S.gloom(g), g)
        self.assertEqual(settings.read(dict(settings_version=1, view='above', figure_m=1.8)).said, {})

    def test_views(self):
        for v in settings.VIEWS: S = settings.read({'view': v}); self.assertEqual(S.view, v); self.assertEqual('free' in S.camera(), v in ('third', 'first'))
        F = settings.read(FIRST); w, h = F.door([1.4, 2.35]); self.assertAlmostEqual(w, .924); self.assertAlmostEqual(h, 2.068); self.assertLess(F.human()['door']['width'], .85); self.assertEqual(settings.HUMAN['door']['width'], 1.2)

    def test_a_small_figure_takes_all_with_it(self):
        S = settings.read({'figure_m': .9}); self.assertAlmostEqual(S.storey(2.9), 1.45); self.assertAlmostEqual(S.human()['walker']['height'], .9); self.assertAlmostEqual(S.door([1.4, 2.4])[1], 1.2)

    def test_faults_say_what_is_wrong(self):
        for v, w in (({'veiw': 'first'}, 'did you mean view'), ({'view': 'top'}, 'above'), ({'doors': [1]}, 'width'), ({'figure_m': 'tall'}, '0.3 to 6'), ({'pitch_deg': 120}, '0 to 89'), ({'detail': 'most'}, 'seen or all'), ('nowhere.json', 'no file'), (7, 'an object')):
            f = settings.faults(v); self.assertTrue(f and w in f[0], (v, f))
            with self.assertRaises(settings.SettingsError): settings.read(v)
        self.assertEqual(settings.faults(None), [])

    def test_command_line(self):
        a = ['str', 'styles']; self.assertIs(settings.take(a), a)
        with tempfile.TemporaryDirectory() as T:
            p = os.path.join(T, 's.json'); open(p, 'w', encoding='utf-8').write('{"view": "side"}'); self.assertEqual(settings.take(['--settings', p, 'scn', 'check']), ['scn', 'check']); self.assertEqual(settings.active().view, 'side'); self.assertEqual(settings.take(['x', '--settings=' + p]), ['x'])
            with self.assertRaises(settings.SettingsError): settings.take(['x', '--settings'])
            r = subprocess.run([sys.executable, os.path.join(HERE, '..', 'lib', 'lowpoly', 'cli.py'), '--settings', os.path.join(T, 'none.json'), 'check', 'x.glb'], capture_output=True, text=True); self.assertEqual(r.returncode, 2); self.assertIn('no file', r.stdout + r.stderr); self.assertNotIn('Traceback', r.stderr)


class Reaches(unittest.TestCase):
    def test_a_building(self):
        a, b, c = B.build(COTTAGE), B.build(dict(COTTAGE, settings=FIRST)), B.build(dict(COTTAGE, settings={'view': 'above'})); self.assertNotIn('settings', a['built'])
        self.assertEqual(json.dumps(a['bases']), json.dumps(c['bases'])); self.assertEqual(b['built']['settings'], FIRST); self.assertAlmostEqual(door(b)[0] / door(a)[0], .66, 2); self.assertAlmostEqual(door(b)[1] / door(a)[1], .88, 2)
        i = scenery.assemble(scenery.Species(b), 0); g = scn_faults.Ground(i); self.assertGreater(g.inside_m2, 5); self.assertGreater(g.reached_m2 / g.inside_m2, .9)                   # one still gets in
        self.assertLessEqual(max([x[0] for x in scn_faults.sizes(i, g)] or [0]), 1.02)                                                    # and by its own settings nothing is too small
        with self.assertRaises(Exception) as e: B.build(dict(COTTAGE, settings={'view': 'nose'}))
        self.assertIn('settings.view', str(e.exception))

    def test_a_place(self):
        q = lambda **k: compose.request(dict({'compose_version': 1, 'place': 'living_room', 'space': {'size_m': [6, 5]}}, **k)); a, b = q(), q(settings=FIRST)
        self.assertNotIn('free', a['camera']); self.assertEqual(a['camera']['pitch_deg'], 50); self.assertTrue(b['camera']['free']); self.assertEqual(q(settings=FIRST, camera={'pitch_deg': 30})['camera']['pitch_deg'], 30)
        with self.assertRaises(compose.ComposeError): q(settings={'view': 'nose'})
        y = lambda **k: compose.request(dict({'compose_version': 1, 'place': 'courtyard', 'space': {'size_m': [16, 14]}}, **k))['limits']
        self.assertGreaterEqual(y(settings={'clear_way_m': 4})['lane_m'], 4); self.assertEqual(y(settings={'clear_way_m': 4}, limits={'loop': {}})['loop']['width_m'], 4); self.assertEqual(y(limits={'loop': {}})['loop']['width_m'], 3)


if __name__ == '__main__': unittest.main()

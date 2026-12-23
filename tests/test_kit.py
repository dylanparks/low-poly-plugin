"""Kits (lib/lowpoly/kit.py, kit_fields.py, kit_checks.py): pieces on a grid that meet exactly, and small text plans that become rooms. python tests/test_kit.py"""
import copy, json, math, os, pathlib, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, '..', 'lib'), HERE]
from lowpoly import kit, scenery, scn_metrics, scn_registry as R  # noqa: E402

R.load('checks')
MADE = {n: kit.make(n) for n in kit.KITS}; SP = {n: scenery.Species(d) for n, d in MADE.items()}


def prove(name, change=None, layouts=None):
    d = copy.deepcopy(MADE[name]); change and change(d)
    if layouts is not None: d['kit']['layouts'] = layouts
    return kit.prove(scenery.Species(d))


def ask(id, d):
    sp = scenery.Species(d); notes = []; return R.CHECKS[id]['run'](scn_metrics.Question(sp, [scenery.assemble(sp, k) for k in range(2)], [], {}, notes)), notes


class Joins(unittest.TestCase):
    def test_every_piece_and_layout_meets(self):
        for n in MADE:
            X = kit.prove(SP[n]); self.assertEqual(X.faults, [], n); self.assertLess(X.worst_m, 1e-5); self.assertGreater(X.joins, 100); self.assertGreater(X.floors, 100)

    def test_a_shifted_wall_is_found(self):
        def f(d): d['bases']['wall']['pieces'][0]['path'] = [[x, z + .004] for x, z in d['bases']['wall']['pieces'][0]['path']]
        X = prove('stone-interior', f); self.assertTrue(any('wall' in t and 'apart' in t for t in X.faults), X.faults)

    def test_a_lower_wall_is_found(self):
        def f(d): d['bases']['wall-window' if 'wall-window' in d['bases'] else 'wall']['pieces'][0]['height_m'] = 2.9
        self.assertTrue(prove('stone-interior', f).faults)

    def test_a_picture_that_breaks_off_is_found(self):
        def f(d): d['materials']['ashlar']['tile_m'] = 3.7
        self.assertTrue(any('picture' in t for t in prove('stone-interior', f).faults))

    def test_a_missing_column_leaves_the_walls_open(self):
        def f(d): d['bases']['post']['pieces'][0].update(size_m=.2)
        self.assertTrue(any('open' in t or 'apart' in t or 'thick' in t for t in prove('timber-house', f).faults))

    def test_a_closed_room_has_no_gap(self):
        """rays from the middle of a room of plain walls: every one meets a face before it is outside"""
        L = {'levels': [['+-+-+', '|A A|', '+ + +', '|A A|', '+-+-+']], 'start': None}; L.pop('start')
        for n in MADE:
            K = MADE[n]['kit']; P = kit.Plan(K, L); X = kit.Proof(SP[n]); T = []
            for t in P.things:
                if '.roof.' in t['id'] or '.floor.' in t['id']: continue
                m = X.mesh(t['base']); Q = kit.turned(m['P'], t); T += [tuple(Q[i] for i in f) for f in m['T']]
            miss = 0; o = (4.013, 1.507, 3.981); top = K['storey_m']
            for i in range(240):
                a = 2 * math.pi * (i + .37) / 240
                for y in (.03, .4, 1.1, 1.9, 2.6, top - .03):
                    e = (o[0] + 5 * math.cos(a), y, o[2] + 5 * math.sin(a)); r = 4 / max(abs(math.cos(a)), abs(math.sin(a))); d = (r * math.cos(a), (y - o[1]) , r * math.sin(a)); miss += not any(_hit(o, d, t) for t in T)
            self.assertEqual(miss, 0, n)


def _hit(o, d, t):
    s = lambda a, b: (a[0] - b[0], a[1] - b[1], a[2] - b[2]); x = lambda a, b: (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]); dot = lambda a, b: a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
    e, f = s(t[1], t[0]), s(t[2], t[0]); h = x(d, f); a = dot(e, h)
    if abs(a) < 1e-12: return False
    g = s(o, t[0]); u = dot(g, h) / a; q = x(g, e); v = dot(d, q) / a; k = dot(f, q) / a; return u >= -1e-9 and v >= -1e-9 and u + v <= 1 + 1e-9 and 0 < k <= 1.13


class Plans(unittest.TestCase):
    def plan(self, n, L): return kit.Plan(MADE[n]['kit'], L)

    def test_same_text_same_rooms(self):
        for n in MADE:
            for k, L in MADE[n]['kit']['layouts'].items(): self.assertEqual(self.plan(n, L).data(), self.plan(n, copy.deepcopy(L)).data(), k)

    def test_a_room_without_a_door_is_named(self):
        X = prove('stone-interior', layouts={'x': {'levels': [['+-+-+', '|A|B|', '+D+-+']]}}); self.assertTrue(any('B' in t for t in X.faults), X.faults)
        self.assertFalse(prove('stone-interior', layouts={'x': {'levels': [['+-+-+', '|ADB|', '+D+-+']]}}).faults)

    def test_a_malformed_text_is_refused_with_its_place(self):
        for L in ([['+-+', '|A?', '+-+']], [['+-+', '|A']]): self.assertTrue(kit.faults(MADE['stone-interior']['kit'], {'levels': L}) or self.plan('stone-interior', {'levels': L}).errors, L)

    def test_a_stair_has_room_at_its_foot(self):
        """one that starts against an outer wall can be climbed from the side only, through a strip narrower than a figure: an engine's navigation mesh refuses it"""
        up = ['+-+-+', '|A A|', '+ + +', '|A #|', '+-+-+']; bad = self.plan('timber-house', {'levels': [['+-+-+', '|A A|', '+ + +', '|A ^|', '+-+-+'], up]})
        self.assertTrue(any('against a wall' in e for e in bad.errors), bad.errors)

    def test_figures_walk_every_room_of_every_storey(self):
        for n in MADE:
            for k, L in MADE[n]['kit']['layouts'].items():
                W = kit.walked(SP[n], self.plan(n, L)); self.assertTrue(W); self.assertGreater(min(W.values()), .95, (k, W))

    def test_a_missing_flight_cuts_the_upper_storey_off(self):
        P = self.plan('timber-house', MADE['timber-house']['kit']['layouts']['inn']); P.things = [t for t in P.things if t['base'] != 'stair']; W = kit.walked(SP['timber-house'], P)
        self.assertEqual(max(v for (s, r), v in W.items() if s == 1), 0); self.assertGreater(min(v for (s, r), v in W.items() if s == 0), .8)


class Checks(unittest.TestCase):
    def test_every_base_is_looked_at(self):
        """a fault in the last piece, which the checks of single things never reach"""
        d = copy.deepcopy(MADE['timber-house']); d['kit']['layouts'] = {}; b = 'upper'; self.assertGreater(list(d['bases']).index(b), 4); d['bases'][b]['pieces'].append({'id': 'stray', 'shape': 'beam', 'material': 'oak/post', 'from': [1.7, 6.0, 2], 'to': [2.3, 6.0, 2], 'size_m': [.2, .2], 'role': 'beam'}); v, N = ask('scn.kit_pieces', d)
        self.assertGreater(v, 0); self.assertTrue(any(b in t and 'stray' in t for t in N), N)

    def test_ours_pass(self):
        for n, d in MADE.items():
            for id in ('scn.kit_pieces', 'scn.kit_pieces_warn', 'scn.kit_joins'): v, N = ask(id, d); self.assertEqual(v, 0, (n, id, N))

    def test_wrong_input_is_told(self):
        import contextlib, io
        with tempfile.TemporaryDirectory() as t:
            K, H, L = (os.path.join(t, x) for x in ('k.json', 'h.json', 'l.json')); T = ['+-+', '|A|', '+D+']
            def run(*a):
                e = io.StringIO()
                with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(e): r = kit.main(list(a))
                return r, e.getvalue()
            self.assertEqual(run('make', 'stone-interior', K)[0], 0); pathlib.Path(H).write_text(json.dumps({'scn_version': 1, 'name': 'x', 'kind': 'prop', 'bases': {}}))
            for a, word in ((('make', 'stone-interior', H, '--seed', 'a'), 'whole number'), (('make', 'stone-interior', H, '--sed', '1'), '--sed'), (('make', 'stone-interior', H, '--seed'), 'a value'), (('prove', H), 'no kit'), (('layout', H, 'a', t), 'no kit'), (('layout', K, 'attic', t), 'no layout'), (('layout', K, 'room', t, '--storey', '-1'), '0 or more')):
                r, e = run(*a); self.assertEqual(r, 2, a); self.assertIn(word, e)
            for bad, word in (({'seed': 1.5}, 'seed'), ({'rooms': {'A': 3}}, 'rooms'), ({'rooms': {'A': {'floor_m': 'x'}}}, 'floor_m'), ({'roofs': 'x'}, 'roofs'), ({'roofs': [{'rect': [0, 0, 1, 1], 'level': 'a'}]}, 'roofs')):
                pathlib.Path(L).write_text(json.dumps(dict(bad, levels=[T]))); r, e = run('layout', K, L, os.path.join(t, 'o'), '--picture', 'no'); self.assertEqual(r, 2, bad); self.assertIn(word, e)

    def test_not_a_kit(self):
        import str_cases as C
        for id in ('scn.kit_pieces', 'scn.kit_joins', 'scn.kit_walk'): self.assertIsNone(ask(id, C.plausible()['cottage'])[0])


class Out(unittest.TestCase):
    def test_scene_and_export(self):
        from lowpoly import scn_cli
        with tempfile.TemporaryDirectory() as t:
            f = os.path.join(t, 'k.json'); pathlib.Path(f).write_text(json.dumps(MADE['stone-interior']), encoding='utf-8'); load = lambda p: json.loads(pathlib.Path(p).read_text(encoding='utf-8'))
            self.assertEqual(kit.main(['layout', f, 'gallery', os.path.join(t, 'o'), '--picture', 'no']), 0); s = load(os.path.join(t, 'o', 'scene.json')); self.assertGreater(len(s['things']), 40); self.assertEqual(len({x['id'] for x in s['things']}), len(s['things']))
            self.assertEqual(scn_cli.main(['export', f, os.path.join(t, 'e')]), 0); L = [os.path.join(r, n) for r, _, N in os.walk(os.path.join(t, 'e')) for n in N]; side = load(next(p for p in L if p.endswith('.scn.json')))
            M = {b['id']: [m['name'] for m in b['marks']] for b in side['bases']}; self.assertEqual(set(M), set(MADE['stone-interior']['bases']))
            for b, p in MADE['stone-interior']['kit']['pieces'].items():
                if p['as'] in kit.kit_fields.WALLS: self.assertTrue(any(m.startswith('snap.') for m in M[b]), b); self.assertTrue(any(m.startswith('collide.') for m in M[b]), b)
                if p['as'] in ('floor', 'upper', 'stair'): self.assertTrue(any(m.startswith('walk') for m in M[b]), b)


if __name__ == '__main__': unittest.main()

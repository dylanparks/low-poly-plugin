"""Ground (terrain.py, ter_render.py, ter_cli.py): the outline as a contract, exact joins, patches that meet, the blend as written, what may be walked on, exports."""
import copy, json, math, os, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'lib'))
from lowpoly import gltf_io, terrain as t  # noqa: E402
try:
    from PIL import Image
    from lowpoly import ter_cli, ter_render
except ImportError: Image = None
CLI = os.path.join(HERE, '..', 'lib', 'lowpoly', 'ter_cli.py')
MATS = {n: {'motif': 'stone', 'tile_m': 4.0, 'palette': {'stone': c}} for n, c in (('turf', '#6f7540'), ('pebble', '#6c665e'), ('earth', '#77634a'), ('crag', '#5e594f'))}
GLEN = {'ter_version': 1, 'name': 'Hollin Glen', 'size_m': [48, 48], 'seed': 4, 'materials': MATS, 'layers': ['turf', 'pebble', 'earth', 'crag'],
        'levels': [{'id': 'shelf', 'height_m': 4, 'area': [[-8, -8], [56, -8], [56, 8], [48, 8], [40, 16], [12, 16], [8, 20], [8, 28], [-8, 28]]}],
        'ramps': [{'id': 'way_up', 'at': [28, 18]}], 'paths': [{'id': 'track', 'layer': 'earth', 'points': [[20, 52], [22, 44], [29, 36], [31, 28], [28, 20], [28, 10], [24, 4], [23, -4]], 'width_m': 3.2}],
        'water': [{'id': 'beck', 'points': [[-4, 42], [6, 38], [14, 34], [24, 35], [34, 40], [42, 36], [52, 34]], 'bed': 'pebble'}], 'mounds': [{'at': [42, 26], 'radius_m': 6, 'height_m': 1.2}], 'rolling': {'height_m': 0.3},
        'scatter': {'tree': {'on': {'turf': .9}, 'slope_deg': 15, 'gap_m': 5, 'path_m': 2, 'water_m': 1, 'cliff_m': [1, 99]}, 'foot': {'cliff_m': [0, 1], 'levels': ['base'], 'gap_m': 1.5}}}
COAST = {'ter_version': 1, 'name': 'Skerrow Strand', 'size_m': [48, 32], 'materials': MATS, 'layers': ['turf', 'earth', 'crag'], 'seed': 9, 'chunk_m': 0,
         'levels': [{'id': 'low', 'height_m': 4, 'area': [[0, 0], [48, 0], [48, 12], [28, 12], [0, 12]]}, {'id': 'high', 'height_m': 12, 'area': [[0, 0], [12, 0], [12, 4], [0, 4]]}],
         'water': [{'id': 'sea', 'kind': 'shore', 'points': [[-20, 26], [6, 25], [20, 27], [34, 24], [70, 26], [70, 60], [-20, 60]], 'bed': 'earth'}], 'areas': [{'layer': 'earth', 'points': [[-20, 22], [10, 21], [24, 23], [36, 20], [70, 22], [70, 60], [-20, 60]]}]}
KIT = {'ter_version': 1, 'name': 'Crag Edges', 'kind': 'kit', 'materials': MATS, 'layers': ['turf', 'crag'], 'seed': 2}


def with_(d, **k): return dict(copy.deepcopy(d), **k)


def dump(p, d):
    with open(p, 'w', encoding='utf-8') as f: json.dump(d, f)


def read(p):
    with open(p, encoding='utf-8') as f: return json.load(f)


def inner_open(P): return [e for e in t.open_edges(P.mesh.P, P.mesh.T) if not any(all(abs(q[k] - b) < 1e-3 for q in e) for k, b in ((0, P.world.x0), (0, P.world.x0 + P.world.X), (2, P.world.z0), (2, P.world.z0 + P.world.Z)))]


class Kit(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.d = t.resolve(KIT); cls.K = t.kit(cls.d)

    def test_thirty_pieces_on_their_outlines(self):
        self.assertEqual(len(self.K), 30)
        for n, p in self.K.items(): self.assertEqual(t.outline_faults(p), [], n); self.assertLessEqual(p.triangles, 110, n)

    def test_same_seed_same_kit(self):
        L = t.kit(self.d); self.assertEqual([(p.V, p.F) for p in L.values()], [(p.V, p.F) for p in self.K.values()]); M = t.kit(t.resolve(dict(KIT, seed=3)))
        self.assertNotEqual(M['cliff_04_straight'].V, L['cliff_04_straight'].V); self.assertEqual(M['cliff_04_straight'].edges, L['cliff_04_straight'].edges)

    def laid(self, places):
        m = t.Mesh(); ground = {'cliff': 'cliff', 'ramp': 'ramp'}
        for name, x, z, q, y in places: t.lay(m, self.K[name], (x, z), q, y, lambda a, b: [0.0] * 4, ground.get(name[:4], 'cliff'), (int(x // 4), int(z // 4)), 0, 0)
        return m

    def test_pieces_from_a_change_of_height_to_a_ramp_close(self):
        """a wall that grows from 4 to 8 m, the ground behind it climbing: the change's upper edge meets the open side of a ramp"""
        m = self.laid([('cliff_04_straight', 0, 4, 0, 0), ('change_04_08_right', 4, 4, 0, 0), ('cliff_08_straight', 12, 4, 0, 0), ('ramp_04_left', 4, 0, 3, 4)]); loose = t.open_edges(m.P, m.T)
        inside = [e for e in loose if all(abs(q[2] - 4) < 1e-3 and 4 - 1e-3 <= q[0] <= 12 + 1e-3 for q in e) or all(abs(q[0] - x) < 1e-3 and q[2] >= 4 - 1e-3 for q in e for x in (4,)) or all(abs(q[0] - 12) < 1e-3 and q[2] >= 4 - 1e-3 for q in e)]
        self.assertEqual(inside, []); dn, dw = t.joins(m); self.assertLess(dn, 0.5); self.assertLess(dw, 1e-4)

    def test_a_gentle_hill_closes_all_round(self):
        o = 'slope_02_outer'; m = self.laid([(o, 8, 0, 1, 0), (o, 0, 0, 2, 0), (o, 0, 8, 3, 0), (o, 8, 8, 0, 0)])
        self.assertEqual([e for e in t.open_edges(m.P, m.T) if not all(abs(q[1]) < 1e-6 for q in e)], []); self.assertLess(t.joins(m)[0], 0.5)

    def test_a_wall_two_straights_thick_is_closed_by_a_cap(self):
        m = self.laid([('cliff_04_straight', 0, 4, 0, 0), ('cliff_04_straight', 0, 0, 2, 0), ('end_cap_04', 4, 0, 0, 0)]); self.assertEqual([e for e in t.open_edges(m.P, m.T) if any(q[0] > 4 - 1e-3 and q[1] > 0 for q in e)], []); self.assertLess(t.joins(m)[0], 0.5)


class Patch(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.G = t.Patch(GLEN); cls.C = t.Patch(COAST); cls.M = t.measure(cls.G)

    def test_closed_and_smooth(self):
        for P in (self.G, self.C): self.assertEqual(inner_open(P), []); dn, dw = t.joins(P.mesh); self.assertLess(dn, 0.5); self.assertLess(dw, 1e-3)

    def test_budget_and_kinds(self):
        self.assertLess(self.M['triangles'], 5000); names = {p['piece'] for p in self.G.pieces}
        self.assertLessEqual({'ramp_04', 'cliff_04_straight', 'cliff_04_inner', 'cliff_04_outer', 'cliff_04_diagonal_left'}, names); self.assertIn('cliff_08_outer', {p['piece'] for p in self.C.pieces})

    def test_faces_look_up_or_out(self):
        m = self.G.mesh
        for k, tr in enumerate(m.T):
            a, b, c = (m.P[i] for i in tr); n = t._norm(t._cross(t._sub(b, a), t._sub(c, a))); self.assertGreater(n[1], 0.05, (m.tag[k], a))

    def test_covers_its_plan_once(self): m = self.G.mesh; self.assertAlmostEqual(sum(abs(t._cross2(*[(m.P[i][0], m.P[i][2]) for i in tr])) / 2 for tr in m.T), 48 * 48, places=2)

    def test_levels_ramp_and_ford_can_be_walked(self):
        self.assertEqual(self.M['cut_off'], []); self.assertLessEqual(self.M['path_deg'], 30.5); self.assertGreater(self.M['walk_m2'], 1900)
        self.assertEqual(t.measure(t.Patch(with_(GLEN, ramps=[])))['cut_off'], [4])

    def test_at(self):
        P = self.G; g = P.at(4.0, 4.0); self.assertAlmostEqual(g['y'], 4, delta=.3); self.assertTrue(g['walk']); self.assertAlmostEqual(sum(g['shares'].values()), 1, places=6)
        w = P.world.waters[0]; x, z = w.way.P[len(w.way.P) // 3]; b = P.at(x, z); self.assertLess(b['y'], -.7); self.assertFalse(b['walk']); self.assertGreater(b['shares']['pebble'], .9); self.assertIsNone(P.at(-1, 5))
        self.assertGreater(P.at(28, 12)['shares']['earth'], .9); f = P.at(12.05, 23)
        self.assertEqual(f['tag'], 'ground')

    def test_patches_beside_each_other_meet(self):
        A = t.Patch(with_(GLEN, size_m=[48, 24], origin_m=[0, 24])); far = with_(GLEN, size_m=[24, 24], origin_m=[48, 24]); B = t.Patch(far); side = lambda P: sorted({(round(p[1], 4), round(p[2], 4), tuple(round(x, 4) for x in n), tuple(round(x, 4) for x in c)) for p, n, c in zip(P.mesh.P, P.mesh.N, P.mesh.C) if abs(p[0] - 48) < 1e-6})
        self.assertGreater(len(side(A)), 12); self.assertEqual(side(A), side(B))

    def test_edges_tile_are_level_and_pure(self):
        P = t.Patch(with_(GLEN, edges='tile', water=[], levels=[], ramps=[])); W = P.world
        for p, n, c in zip(P.mesh.P, P.mesh.N, P.mesh.C):
            if W.border_m(p[0], p[2]) < 1e-6: self.assertEqual((p[1], max(c)), (0, 0)); self.assertEqual(n, (0, 1, 0))

    def test_same_mesh_for_every_set(self):
        a = t.Patch(with_(GLEN, sets={'red': {'materials': {'turf': {'palette': {'stone': '#884433'}}}}})).mesh; self.assertEqual((a.P, a.T, a.C, a.UV), (self.G.mesh.P, self.G.mesh.T, self.G.mesh.C, self.G.mesh.UV))

    def test_pictures_are_not_stretched(self): self.assertLess(self.M['stretch_rock'], 1.5); self.assertLess(self.M['stretch_ground'], 1.25)

    def test_scatter_keeps_its_rules(self):
        P = self.G; T_ = P.place('tree'); self.assertGreater(len(T_), 10); self.assertEqual(T_, P.place('tree'))
        for i, p in enumerate(T_):
            x, y, z = p['pos']; self.assertGreaterEqual(P.world.path_m(x, z), 2); self.assertGreaterEqual(P.world.waters[0].d(x, z)[0], 1); self.assertGreaterEqual(P.at(x, z)['shares']['turf'], .9)
            for q in T_[:i]: self.assertGreaterEqual(math.dist((x, z), (q['pos'][0], q['pos'][2])), 5)
        F = P.place('foot'); self.assertGreater(len(F), 5); self.assertTrue(all(p['pos'][1] < 1 for p in F)); w, h, b = P.mask('tree', 1); self.assertEqual((w, h, len(b)), (48, 48, 2304)); self.assertTrue(200 < sum(v > 0 for v in b) < 2000)

    def test_scatter_far_from_a_path_and_near_water(self):
        P = t.Patch(t.resolve(with_(GLEN, scatter={'far': {'path_m': 12, 'gap_m': 3}, 'wet': {'near_water_m': 10, 'gap_m': 3}})), True); F = P.place('far'); self.assertGreater(len(F), 5)
        for p in F: self.assertGreaterEqual(P.world.path_m(p['pos'][0], p['pos'][2], 30), 12)
        W = P.place('wet'); self.assertGreater(len(W), 5); self.assertTrue(all(P.world.waters[0].d(p['pos'][0], p['pos'][2], 40)[0] <= 10 for p in W))


class Place(unittest.TestCase):
    """lp ter place: a scene on the ground"""
    BOX = {'scn_version': 1, 'name': 'Block', 'kind': 'building', 'materials': {'s': {'motif': 'ashlar'}}, 'bases': {'a': {'pieces': [{'id': 'w', 'shape': 'wall', 'material': 's', 'path': [[-2, -1], [2, -1], [2, 1], [-2, 1]], 'height_m': 2, 'thick_m': .3, 'inside': 's'}]}}}

    def test_a_scene_stands_where_it_was_told(self):
        from lowpoly import ter_place
        with tempfile.TemporaryDirectory() as tmp:
            j = lambda *a: os.path.join(tmp, *a); os.makedirs(j('site')); dump(j('site', 'b.json'), self.BOX); dump(j('g.ter.json'), GLEN)
            dump(j('site', 'scene.json'), {'scene_version': 1, 'name': 'Two', 'things': [{'id': 'a', 'species': 'b.json', 'at': [3, 0]}, {'id': 'b', 'species': 'b.json', 'at': [-3, 0], 'lift_m': .5, 'yaw_deg': 90, 'scale': .5}]})
            with self.assertRaisesRegex(t.TerError, 'there is room with --at'): ter_place.place(j('site', 'scene.json'), j('g.ter.json'), j('o', 'x.ter.json'), [28, 18])
            self.assertFalse(os.path.exists(j('o')))
            d, plot, _ = ter_place.place(j('site', 'scene.json'), j('g.ter.json'), j('o', 'x.ter.json'), [40, 26], 90); S = {s['id']: s for s in d['stands']}
            self.assertEqual(S['a']['at'], [40, 23]); self.assertEqual(S['b']['yaw_deg'], 180); self.assertEqual(S['b']['lift_m'], .5); self.assertEqual(S['a']['species'], '../site/b.json')
            P = t.Patch(t.resolve(t.load(j('o', 'x.ter.json'))), True); hs = [P.at(*P.world._stand(plot, (a, b)))['y'] for a in (-4, 0, 4) for b in (-1, 0, 1)]; self.assertLess(max(hs) - min(hs), .02)
            self.assertFalse([p for p in P.place('tree') if P.world.stand_m(p['pos'][0], p['pos'][2]) < 1])
            if Image: T, n, _ = ter_render.dress(P, j('o')); self.assertEqual((n['a'], n['b']), (1, 1)); self.assertAlmostEqual(min(p[1] for p in T[-1][0]['P']), P.at(*S['b']['at'])['y'] + .5, places=2)
            s = json.load(open(j('site', 'scene.json'), encoding='utf-8'))                       # the same, laid out on the raised ground itself: its height counts once
            for x in s['things']: x['lift_m'] = x.get('lift_m', 0) + 4
            dump(j('site', 'up.json'), s); d, _, notes = ter_place.place(j('site', 'up.json'), j('g.ter.json'), j('o', 'y.ter.json'), [40, 26], 90); T = {s['id']: s for s in d['stands']}; self.assertEqual((T['a'].get('lift_m'), T['b']['lift_m']), (None, .5)); self.assertIn('4.00 m up', notes[0])


class Tall(unittest.TestCase):
    def test_a_24_m_wall_leans_two_degrees_at_most_and_only_its_rock(self):
        P = t.Patch({'ter_version': 1, 'name': 'Tall', 'size_m': [24, 24], 'seed': 3, 'materials': MATS, 'layers': ['turf', 'crag'], 'levels': [{'id': 'a', 'height_m': 24, 'area': [[-4, -4], [12, -4], [12, 12], [-4, 12]]}]}); m = P.mesh; self.assertEqual(inner_open(P), [])
        for k, tr in enumerate(m.T): a, b, c = (m.P[i] for i in tr); n = t._norm(t._cross(t._sub(b, a), t._sub(c, a))); self.assertGreater(n[1], -.05 if m.tag[k] == 'cliff' else .3)


class Faults(unittest.TestCase):
    def test_numbers_that_would_break_a_step_later(self):
        for k, v in (('gap_m', 0), ('gap_m', -1), ('max', -1), ('share', 5), ('species', [5])): self.has(k, scatter={'x': {'species': [], k: v}})
        self.has('rolling.size_m', rolling={'height_m': .2, 'size_m': 0}); self.has('alpha', water=[dict(GLEN['water'][0], alpha=9)])
        with self.assertRaises(t.TerError) as e: t.load('no_such_file.json')
        self.assertIn('ground not found', str(e.exception))

    def has(self, text, **k): e = t.validate(with_(GLEN, **k)); self.assertTrue(any(text in x for x in e), (text, e))

    def test_said_plainly(self):
        self.assertEqual(t.validate(GLEN), []); self.assertEqual(t.validate(COAST), []); self.assertEqual(t.validate(KIT), [])
        self.has("no material 'moss'", layers=['turf', 'moss']); self.has('1 to 4 different', layers=['turf', 'turf']); self.has('unknown key', path=[]); self.has('whole tiles', size_m=[46, 48]); self.has('is not in "layers"', layers=['turf', 'pebble', 'crag'])
        self.has('three heights', levels=GLEN['levels'] + [{'id': 'top', 'height_m': 8, 'area': [[-8, -8], [56, -8], [56, 8], [-8, 8]]}], ramps=[], paths=[]); self.has('two corners', levels=[{'id': 'a', 'height_m': 4, 'area': [[4, 4], [12, 4], [12, 12], [4, 12]]}, {'id': 'b', 'height_m': 4, 'area': [[16, 16], [24, 16], [24, 24], [16, 24]]}], ramps=[], water=[])
        self.has('no straight piece', ramps=[{'id': 'r', 'at': [30, 40]}]); self.has('needs 8 straight tiles', ramps=[{'id': 'r', 'at': [28, 18], 'width_m': 32}]); self.has('runs through the cliff', water=[{'id': 'w', 'points': [[20, -4], [21, 20], [20, 52]]}]); self.has('leaves no bed', water=[{'id': 'w', 'points': [[0, 40], [48, 40]], 'width_m': 3}])
        self.has('must stay under ramp_m', blend={'wander_m': 3}); self.has('30 degrees', mounds=[{'at': [40, 26], 'radius_m': 3, 'height_m': 2}]); self.has('no level', scatter={'x': {'levels': ['moon']}}); self.has('is taken', ramps=GLEN['ramps'] * 2)
        self.has('tighter than', water=[{'id': 'w', 'points': [[4, 38], [20, 38], [21, 40], [20, 42], [4, 42]]}])

    def test_net_holds_segments(self):
        n = t.Net([(0, 0), (4, 0), (4, 4), (0, 4)]); I = [n.put((x * .5 + .25, 2 + .9 * math.sin(x * 2.1))) for x in range(8)]
        for a, b in zip(I, I[1:]): self.assertTrue(n.hold(a, b))
        self.assertAlmostEqual(sum(t._cross2(*(n.P[i] for i in f)) for f in n.F), 32, places=6); self.assertTrue(all(t._cross2(*(n.P[i] for i in f)) > 0 for f in n.F))


class Blend(unittest.TestCase):
    def test_pure_weights_stay_pure(self):
        d = t.resolve(GLEN)
        for i in range(200): x, z = i * .73, i * 1.31; self.assertEqual(t.shares(d, (0, 0, 0), x, 0, z), [1, 0, 0, 0]); self.assertEqual(t.shares(d, (0, 1, 0), x, 0, z, (0, 0, 0)), [0, 0, 1, 0]); s = t.shares(d, (.5, .4, .6), x, 1, z); self.assertAlmostEqual(sum(s), 1)

    def test_noise_is_even_and_repeats(self):
        f = t.noise_field(); self.assertEqual([f.count(bytes([k])) for k in (0, 100, 255)], [256] * 3); self.assertAlmostEqual(t.noise(3.3, 0, 7.1), t.noise(19.3, 0, -8.9), places=6)

    def test_a_border_wanders_as_far_as_said(self):
        """along a straight path of width 4 the border lies within half of wander_m (and the height term) of its line, and uses most of it"""
        d = t.resolve(GLEN); far = []
        for i in range(400):
            z = i * .11; d_ = next(x * .02 for x in range(-100, 100) if t.shares(d, (0, .5 - x * .02 / 3.0, 0), 20 + x * .02, 0, z)[2] < .5); far.append(d_)
        self.assertLessEqual(max(map(abs, far)), .56); self.assertGreater(max(far) - min(far), .6)

    @unittest.skipUnless(Image, 'needs Pillow')
    def test_picture_and_formula_agree(self):
        """four flat colours seen from straight above: the shares read back from the picture are those of shares()"""
        P = t.Patch(with_(GLEN, drift={'amount': 0})); pics = []
        for c in ((0, 0, 0), (120, 0, 0), (0, 120, 0), (0, 0, 120)): im = Image.new('RGBA', (32, 32), c + (128,)); im.info['tile_m'] = 4.0; pics.append(im)
        e = ter_render.Eye((24, 0, 40), 0, 89.9, 14, 60, (400, 400)); im = ter_render.shot(P, e, pics, P.d); flat = ter_render.shot(P, e, [Image.new('RGBA', (32, 32), (120, 120, 120, 128)) for _ in 'abcd'], P.d); off = []; ok = 0
        for k in range(300):
            x, z = 24 + 13 * (t.rnd(1, 1, k, 0) - .5), 40 + 13 * (t.rnd(1, 1, k, 1) - .5); g = P.at(x, z); s = list(g['shares'].values())
            if g['water_m'] < 1.6: continue                      # water lies over it
            u, v, _, _ = e.project((x, g['y'], z)); a, b = im.getpixel((int(u), int(v))), flat.getpixel((int(u), int(v))); off.append(max(abs(p / max(1, q) - w) for p, q, w in zip(a, b, s[1:]))); ok += off[-1] < .12
        self.assertGreater(len(off), 80); self.assertGreater(ok / len(off), .93, sorted(off)[-10:])


@unittest.skipUnless(Image, 'needs Pillow')
class Files(unittest.TestCase):
    def test_export_reads_back(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, 'g.ter.json'); dump(p, dict(GLEN, materials={n: dict(m, size=[32, 32], tile_m=4) for n, m in MATS.items()}, sets={'red': {'materials': {'turf': {'palette': {'stone': '#884433'}}}}})); out = os.path.join(tmp, 'o')
            files = ter_cli.export(p, out, plain=True, height=True); names = {os.path.basename(f) for f in files}; self.assertLessEqual({'hollin-glen.gltf', 'hollin-glen.collide.gltf', 'hollin-glen.plain.gltf', 'hollin-glen.ground.json', 'hollin-glen.mask.tree.png', 'hollin-glen.height.r16'}, names)
            S = gltf_io.read_scene(os.path.join(out, 'hollin-glen.gltf')); P = t.Patch(GLEN); tri = sum(len(q['T']) for n in S['nodes'] if n['mesh'] is not None and n['name'].startswith('ground.') for q in S['meshes'][n['mesh']]['prims']); self.assertEqual(tri, len(P.mesh.T)); self.assertEqual(sum(n['name'].startswith('ground.') for n in S['nodes']), 9)
            C = [c for n in S['nodes'] if n['mesh'] is not None and n['name'].startswith('ground.') for q in S['meshes'][n['mesh']]['prims'] for c in q['C']]; self.assertEqual(len(C[0]), 4)
            j = read(os.path.join(out, 'hollin-glen.ground.json')); self.assertEqual([x['weight'] for x in j['layers']], [None, 'r', 'g', 'b'])
            for x in j['layers']: self.assertTrue(os.path.isfile(os.path.join(out, x['picture'])))
            self.assertTrue(j['scatter']['tree']['places']); self.assertEqual(os.path.getsize(os.path.join(out, 'hollin-glen.height.r16')), 97 * 97 * 2); ter_cli.export(p, out, set='red'); j2 = read(os.path.join(out, 'hollin-glen.ground.json')); self.assertNotEqual(j['layers'][0]['picture'], j2['layers'][0]['picture']); self.assertEqual(j['layers'][1]['picture'], j2['layers'][1]['picture'])
            dump(p, dict(KIT, materials={n: dict(m, size=[32, 32]) for n, m in MATS.items()})); f = ter_cli.export(p, os.path.join(tmp, 'k')); self.assertEqual(sum(x.endswith('.gltf') for x in f), 30)

    def test_command_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, 'g.ter.json'); dump(p, GLEN); run = lambda *a: subprocess.run([sys.executable, CLI] + list(a), capture_output=True, text=True, encoding='utf-8')
            r = run('check', p, '--out', os.path.join(tmp, 'r')); self.assertEqual(r.returncode, 0, r.stdout + r.stderr); self.assertTrue(read(os.path.join(tmp, 'r', 'report.json'))['passed'])
            r = run('render', p, '--size', '160', '--out', os.path.join(tmp, 'v')); self.assertEqual(r.returncode, 0, r.stderr); self.assertTrue(os.path.isfile(os.path.join(tmp, 'v', 'sheet.png'))); r = run('render', p, '--set', 'moon'); self.assertEqual(r.returncode, 2); self.assertIn('no set', r.stderr)
            dump(p, dict(GLEN, layers=[])); r = run('validate', p); self.assertEqual(r.returncode, 1); self.assertIn('1 to 4', r.stdout); self.assertIn('## Terrain', run('schema').stdout)


if __name__ == '__main__': unittest.main()

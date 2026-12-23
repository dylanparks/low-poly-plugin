"""The parts together: a site that lp build sets out, ruined as a whole, furnished by lp compose, back as a scene."""
import contextlib, copy, io, json, math, os, sys, tempfile, unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'lib'))
from lowpoly import cli, compose as C, compose_solve as V, ruin, scenery, scn_scene, str_geom as G, str_support as U  # noqa: E402


def lp(*a):
    s = io.StringIO()
    with contextlib.redirect_stdout(s), contextlib.redirect_stderr(s): c = cli.main(list(a))
    return c or 0, s.getvalue()


def put(folder, name, d):
    p = os.path.join(folder, name)
    with open(p, 'w', encoding='utf-8') as f: json.dump(d, f)
    return p


class Site(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(); d = cls.d = cls.tmp.name; cls.site = os.path.join(d, 'site'); cls.scene = os.path.join(cls.site, 'scene.json')
        c, out = lp('build', put(d, 'castle.json', {'site': 'castle', 'style': 'stone_castle', 'thick_m': 3.6, 'seed': 1, 'name': 'Test Hold'}), cls.site); assert c == 0, out

    @classmethod
    def tearDownClass(cls): cls.tmp.cleanup()

    def test_walls_are_as_thick_as_asked_and_have_stairs(self):
        d = scn_scene.load(self.scene); self.assertEqual(scn_scene.faults(d), []); T = []; steps = 0
        for f in [t['species'] for t in d['things'] if t['species'].startswith('wall')]:
            for p in next(iter(scenery.load(os.path.join(self.site, f))['bases'].values()))['pieces']:
                if p['id'] == 'curtain': T.append(max(q[1] for q in p['path']) - min(q[1] for q in p['path']))      # two faces and what is between
                steps += p['id'] == 'steps'
        self.assertEqual({round(t, 3) for t in T}, {3.6}); self.assertEqual(steps, 2); y = d['yard']; self.assertEqual(y['doors'][0]['id'], 'gate'); self.assertTrue(any(s['id'].endswith('_steps') for s in y['solid']))

    def test_a_ruined_site_is_composed_with_a_ring(self):
        out = os.path.join(self.d, 'fallen'); c, said = lp('ruin', self.scene, out, '--amount', '0.9'); self.assertEqual(c, 0, said); fallen = os.path.join(out, 'scene.json'); d = scn_scene.load(fallen); self.assertEqual(scn_scene.faults(d), [])
        self.assertTrue(any(s['id'].startswith('heap_') for s in d['yard']['solid'])); self.assertEqual(d['ground']['motif'], 'turf'); walls = [t for t in d['things'] if t['species'] == 'tower.json']; self.assertEqual(len({t['seed'] for t in walls}), len(walls))
        for f in {t['species'] for t in d['things']}: self.assertEqual(scenery.validate(scenery.load(os.path.join(out, f))), [], f)
        r = C.draft('ruin_court', space=dict(C.from_building(fallen)), name='court'); r['limits']['loop'] = {'width_m': 3, 'island_m2': 4}
        r['pieces'] = [{'id': 'basin', 'role': 'basin', 'size': [2.6, 2.6, .6], 'at': [11.5, 25.5], 'turn': 0, 'strength': 'must', 'why': 'water'}] + [p for p in r['pieces'] if p['role'] != 'broken_statue']
        L = V.solve(C.request(r)); self.assertEqual(L['stats']['faults'], []); b = next(i for i in L['items'] if i['id'] == 'basin')
        for i in L['items']:
            if i is not b and i['on'] is None and not i['mount'] and not V.FLAT & C.tags(i['role']): self.assertGreater(V.gap(V.aabb(V.item_box(b)), V.aabb(V.item_box(i))), 3.0, i['id'])
        into = os.path.join(self.d, 'whole', 'scene.json'); s, miss = C.scene(L, into, fallen); self.assertEqual(miss, []); self.assertEqual(scn_scene.faults(scn_scene.load(into)), [])
        again = os.path.join(self.d, 'aged'); ruin.scene(into, again, collapse=0, wear=.9)                      # what is a ruin already is left alone
        tower = next(t['species'] for t in scn_scene.load(os.path.join(again, 'scene.json'))['things'] if 'tower' in t['species']); self.assertEqual(scenery.load(os.path.join(again, tower))['after']['ruin'], scenery.load(os.path.join(out, 'tower.json'))['after']['ruin'])


class Rooms(unittest.TestCase):
    def build(self, d, **r): p = os.path.join(d, 'h.scn.json'); c, out = lp('build', put(d, 'h.json', r), p); self.assertEqual(c, 0, out); return p

    def test_a_chimney_and_posts_stand_in_the_room_and_glass_is_no_door(self):
        with tempfile.TemporaryDirectory() as d:
            s = C.from_building(self.build(d, style='inn_1300', build='inn', size='m', storeys=2, seed=3)); self.assertGreater(s['size_m'][1], 6); self.assertGreaterEqual(len(s['solid']), 5); self.assertEqual([x['wall'] for x in s['doors'] if not x.get('stair')], ['S']); self.assertTrue(any(x.get('stair') == 'foot' for x in s['doors']))
            s = C.from_building(self.build(d, style='mid_century', build='house', size='s', seed=3)); self.assertEqual(len(s['doors']), 1); self.assertTrue(s['doors'][0]['main']); self.assertTrue(any(w['sill_m'] < .1 for w in s['windows']))

    def test_what_hangs_from_the_ceiling_goes_with_the_roof(self):
        with tempfile.TemporaryDirectory() as d:
            h = self.build(d, style='inn_1300', build='inn', size='m', storeys=2, seed=3); L = V.solve(C.request(C.draft('tavern', space=dict(C.from_building(h)), name='tap'))); up = {i['id'] for i in L['items'] if i['mount'] == 'ceiling'}; self.assertTrue(up)
            for hide, want in ((['roof', 'upper'], set()), ([], up)): S, _ = C.scene(L, os.path.join(d, 's', 'scene.json'), h, hide); self.assertEqual({t['id'] for t in S['things']} & up, want)

    def test_the_chimney_hides_with_the_floors_and_the_roof(self):
        with tempfile.TemporaryDirectory() as d:
            q = scenery.load(self.build(d, style='inn_1300', build='inn', size='m', storeys=2, seed=3)); P = next(iter(q['bases'].values()))['pieces']; self.assertEqual({p.get('node') for p in P if p['id'].startswith('stack')}, {None, 'upper', 'roof'})


class Small(unittest.TestCase):
    def test_a_far_building_is_not_ruined(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, 't.scn.json'); c, out = lp('build', put(d, 't.json', {'style': 'stone_castle', 'build': 'tower', 'seed': 1, 'detail': 'far'}), p); self.assertEqual(c, 0, out)
            c, out = lp('ruin', p, os.path.join(d, 'r.json'), '--amount', '0.5'); self.assertEqual(c, 1); self.assertIn('far level', out); self.assertEqual(lp('ruin', p, os.path.join(d, 'r.json'), '--wear', '0.5')[0], 0)

    def test_grey_stays_grey_in_the_pictures(self):
        try: from lowpoly import scn_render as R
        except ImportError: self.skipTest('needs Pillow')
        for k in range(1, 40):
            for c in ((1, 1, 1), (1.02, 1.0, .97)): r, g, b = R._steps([k * .043 * x for x in c]); self.assertAlmostEqual(r / g, c[0] / c[1], delta=.02 + .7 / g); self.assertAlmostEqual(b / g, c[2] / c[1], delta=.02 + .7 / g)

    def test_a_site_with_nothing_left_to_judge(self): self.assertEqual(U.Site([], 'building', {}).judge().verdict, 'plausible')

    def test_simple_plants_and_a_basin(self):
        K = C._data('plants.json')['plants']; self.assertIn('tree', K)
        for r in K: self.assertEqual(scenery.validate(C.recipe(r, [1, 1, 1], 'alehouse', r)), [], r)
        self.assertEqual(scenery.validate(C.recipe('basin', [2.6, 2.6, .6], 'alehouse', 'b')), [])

    def test_a_spike_in_an_outline_has_no_area(self):
        P = [(0, 0), (4, 0), (4, 3), (4, 1), (3, 1), (3, .5), (1, .5), (1, 2), (0, 2), (0, 3), (0, 2)]; T = G.triangulate(P, list(range(len(P)))); a = sum(abs(G.turn2(*(P[i] for i in t))) / 2 for t in T); self.assertAlmostEqual(a, 1 + 1 + 2, places=3)



def judged(*pieces):
    """what the support judge finds, by test: only the tests asked about here"""
    d = {'scn_version': 1, 'name': 'Judged', 'kind': 'building', 'materials': {'stone': {'motif': 'rubble_wall', 'tile_m': 4.0}, 'oak': {'motif': 'boards', 'tile_m': 4.0}}, 'bases': {'a': {'pieces': list(pieces)}}}; assert not scenery.validate(d), scenery.validate(d)
    r = U.judge(scenery.assemble(scenery.Species(d), 0)); return {f.test: f.value for f in r.findings}, r.verdict


class Judge(unittest.TestCase):
    """each case that is let through has its true fault beside it, still refused"""
    def rect(self, w, d, x=0): return [[x - w / 2, -d / 2], [x + w / 2, -d / 2], [x + w / 2, d / 2], [x - w / 2, d / 2]]

    def test_a_chimney_beside_a_light_wall_but_no_stone_on_boards(self):
        shell = {'id': 'shell', 'shape': 'wall', 'material': 'oak', 'path': self.rect(6, 4), 'height_m': 2.6, 'thick_m': .12}
        f, v = judged(shell, {'id': 'stack', 'shape': 'wall', 'material': 'stone', 'path': self.rect(1.2, 1.0, 3.2), 'height_m': 2.6, 'thick_m': .4, 'foot_m': -.3}, {'id': 'up', 'shape': 'wall', 'material': 'stone', 'over': 'stack', 'height_m': 2.5, 'thick_m': .4}); self.assertNotIn('heavy_on_light', f)
        f, v = judged(shell, {'id': 'top', 'shape': 'wall', 'material': 'stone', 'over': 'shell', 'height_m': 2.6, 'thick_m': .5}); self.assertIn('heavy_on_light', f); self.assertEqual(v, 'impossible')

    def test_a_long_parapet_but_no_long_high_wall(self):
        w = {'id': 'w', 'shape': 'wall', 'material': 'stone', 'path': [[-15, 0], [15, 0]], 'thick_m': .4}; self.assertNotIn('wall_length', judged(dict(w, height_m=1.1))[0]); f, v = judged(dict(w, height_m=4)); self.assertIn('wall_length', f); self.assertEqual(v, 'impossible')

    def test_openings_over_one_another_take_one_piece_of_wall(self):
        def share(*O): return judged({'id': 'w', 'shape': 'wall', 'material': 'stone', 'path': self.rect(6, 5), 'height_m': 6, 'thick_m': .5, 'openings': [{'id': 'o%d' % i, 'side': 2, 'at_m': a, 'size_m': [1.2, 1.2], 'sill_m': y} for i, (a, y) in enumerate(O)]})[0].get('openings', 0)
        one = share((.8, .9), (3.6, .9)); self.assertEqual(one, share((.8, .9), (3.6, .9), (.8, 3.9), (3.6, 3.9))); self.assertGreater(share((.6, .9), (2.4, .9), (4.2, .9)), one)


if __name__ == '__main__': unittest.main()

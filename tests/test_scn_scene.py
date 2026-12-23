"""Things set down together: scn_scene.py, the stands of a terrain, lp furnish, a door on its hinge."""
import copy, json, os, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, '..', 'lib'), HERE]
from lowpoly import scenery, scn_registry, scn_scene as S, terrain  # noqa: E402
try:
    from PIL import Image
    import str_zoo as Z
except ImportError: Image = None
LIB = os.path.join(HERE, '..', 'lib', 'lowpoly')
TABLE = {'scn_version': 1, 'name': 'Slab', 'kind': 'prop', 'materials': {'oak': {'motif': 'wood_oak'}}, 'nodes': {'lid': {'hide': True}},
         'bases': {'main': {'pieces': [{'id': 'top', 'shape': 'box', 'material': 'oak', 'size_m': [1.0, .1, 1.0], 'at': [0, .7, 0]}, {'id': 'lid', 'shape': 'box', 'material': 'oak', 'size_m': [.4, .1, .4], 'at': [0, .8, 0], 'node': 'lid'}]}}}
GLEN = {'ter_version': 1, 'name': 'Pad', 'size_m': [32, 32], 'seed': 3, 'materials': {'turf': {'motif': 'turf'}, 'soil': {'motif': 'soil'}, 'rock': {'motif': 'rock_face'}}, 'layers': ['turf', 'soil', 'rock'],
        'levels': [{'id': 'up', 'height_m': 4, 'closed': True, 'area': [[-8, -8], [48, -8], [48, 8], [-8, 8]]}], 'rolling': {'height_m': .5}, 'mounds': [{'at': [18, 20], 'radius_m': 5, 'height_m': 1}],
        'scatter': {'bush': {'gap_m': 1.2, 'levels': ['base']}}, 'stands': [{'id': 'hut', 'at': [18, 20], 'yaw_deg': 30, 'size_m': [6, 4], 'clear_m': 1.0, 'layer': 'soil'}]}


def write(folder, name, d):
    p = os.path.join(folder, name)
    with open(p, 'w', encoding='utf-8') as f: json.dump(d, f)
    return p


def lp(script, *a): return subprocess.run([sys.executable, os.path.join(LIB, script)] + list(a), capture_output=True, text=True, encoding='utf-8')


@unittest.skipUnless(Image, 'needs Pillow')
class Scene(unittest.TestCase):
    def setUp(self): self.t = tempfile.TemporaryDirectory(); self.d = self.t.name; write(self.d, 'slab.json', TABLE)
    def tearDown(self): self.t.cleanup()
    def scene(self, *things): return S.Scene({'scene_version': 1, 'name': 'x', 'things': list(things)}, self.d)

    def test_on_lies_on_the_highest_surface(self):
        a = self.scene({'species': 'slab.json'}, {'id': 'b', 'species': 'slab.json', 'on': 'slab', 'at': [.4, 0], 'lift_m': .01}, {'id': 'c', 'species': 'slab.json', 'on': 'slab', 'at': [0, 0]})
        y = [z.pos[1] for z in a.things]; self.assertEqual([z.id for z in a.things], ['slab', 'b', 'c']); self.assertLess(y[1], y[2]); self.assertAlmostEqual(y[1] - .01, a.things[0].top(.4, 0), 6)
        self.assertAlmostEqual(self.scene({'species': 'slab.json', 'hide': ['lid']}).things[0].top(0, 0), a.things[0].top(.4, 0), 6)

    def test_a_turn_of_90_brings_z_to_x(self):
        q = self.scene({'species': 'slab.json', 'yaw_deg': 90}).places()[0]['q']; v = scenery.qrot(tuple(q), (0.0, 0.0, 1.0)); self.assertAlmostEqual(v[0], 1, 5)

    def test_faults(self):
        base = {'scene_version': 1, 'name': 'x', 'things': [{'species': 'slab.json'}]}; self.assertEqual(S.faults(base), [])
        for bad, word in (({'things': [{'species': 'slab.json', 'on': 'nothing'}]}, 'no earlier'), ({'things': [{'id': 'a', 'species': 'slab.json'}, {'id': 'a', 'species': 'slab.json'}]}, 'taken'), ({'things': [{'species': 'slab.json', 'scale': 0}]}, 'scale'), ({'things': []}, 'at least one'), ({'ground': {'motif': 'no_such'}}, 'no_such')):
            self.assertIn(word, ' '.join(S.faults(dict(base, **bad))), bad)
        with self.assertRaises(S.SceneError): self.scene({'species': 'slab.json'}, {'species': 'slab.json', 'on': 'slab', 'at': [5, 5]})
        with self.assertRaises(S.SceneError): self.scene({'species': 'slab.json', 'tint': {'nope': '#ffffff'}})

    def test_the_command(self):
        p = write(self.d, 's.json', {'scene_version': 1, 'name': 'x', 'ground': {'motif': 'flagstone'}, 'size_m': [3, 3], 'things': [{'species': 'slab.json'}]}); out = os.path.join(self.d, 'o'); r = lp('scn_cli.py', 'scene', p, '--out', out, '--size', '160')
        self.assertEqual(r.returncode, 0, r.stderr); self.assertTrue(os.path.getsize(os.path.join(out, 'scene.png')) > 1000)
        with open(os.path.join(out, 'places.json'), encoding='utf-8') as f: self.assertIn('slab', f.read())
        for a, b in (('0,0', 'c0.png'), ('1.2,-.5', 'c1.png')): r = lp('scn_cli.py', 'scene', p, '--out', os.path.join(self.d, b), '--at', a, '--wide', '2', '--size', '160'); self.assertEqual(r.returncode, 0, r.stderr); self.assertIn('wrote', r.stdout)
        f = [os.path.join(q, x) for q, _, X in os.walk(self.d) for x in X if x.endswith('.png') and os.sep + 'c' in os.path.join(q, x)[len(self.d):]]; self.assertEqual(len(f), 2, f); self.assertNotEqual(*(Image.open(x).convert('RGB').tobytes() for x in f))                      # it looks where it is told
        for bad in ('1', '1,x', '1,2,3'): r = lp('scn_cli.py', 'scene', p, '--at', bad); self.assertEqual(r.returncode, 2); self.assertIn('--at takes x,z', r.stdout + r.stderr)

    def test_a_layout_becomes_a_scene_with_or_without_its_roof(self):
        lay = {k: os.path.join(self.d, k) for k in ('a.place.json', 'a.layout.json', 'x.json', 'y.json', 'house.json')}
        write(self.d, 'house.json', Z.building('Shed', 'house', [{'id': 'shell', 'shape': 'wall', 'material': 'stone', 'path': Z.rect(6, 5), 'height_m': 2.8, 'thick_m': .4}, {'id': 'lid', 'shape': 'roof', 'material': 'stone', 'over': 'shell', 'node': 'roof'}], nodes={'roof': {'hide': True}}))
        for a in (['draft', 'study', lay['a.place.json'], '--size', '3.4x2.6'], ['solve', lay['a.place.json']], ['scene', lay['a.layout.json'], lay['x.json'], '--into', lay['house.json']], ['scene', lay['a.layout.json'], lay['y.json'], '--into', lay['house.json'], '--hide', 'none']): r = lp('cli.py', 'compose', *a); self.assertEqual(r.returncode, 0, (a, r.stdout + r.stderr))
        hid = []
        for k in ('x.json', 'y.json'):
            with open(lay[k], encoding='utf-8') as f: hid.append([h for t in json.load(f)['things'] for h in t.get('hide') or []])
        self.assertIn('roof', hid[0]); self.assertEqual(hid[1], [])


class Stands(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.d = terrain.resolve(GLEN); cls.P = terrain.Patch(cls.d); cls.W = cls.P.world

    def test_level_under_it(self):
        s = self.d['stands'][0]; Y = [self.P.at(*self.W._stand(s, (a, b)))['y'] for a in (-3, 0, 3) for b in (-2, 0, 2)]; self.assertLess(max(Y) - min(Y), .02)
        free = terrain.Patch(terrain.resolve(dict(GLEN, stands=[]))); Y = [free.at(18 + a, 20 + b)['y'] for a in (-3, 0, 3) for b in (-2, 0, 2)]; self.assertGreater(max(Y) - min(Y), .2)

    def test_scatter_keeps_off(self):
        n = 0
        for i in range(33):
            for j in range(10, 33):
                g = self.P.at(min(31.9, i), min(31.9, j)); ok = self.P.fits(self.d['scatter']['bush'], g); n += ok
                if self.W.stand_m(g['x'], g['z']) < 1.0: self.assertFalse(ok)
        self.assertGreater(n, 50)

    def test_the_layer_is_worn_round_it(self): self.assertGreater(self.P.at(*self.W._stand(self.d['stands'][0], (3.05, 0)))['shares']['soil'], .5)

    def test_on_a_cliff_is_a_fault(self):
        for at in ([18, 8], [1, 20]): self.assertTrue(any('hut' in f for f in terrain.validate(dict(copy.deepcopy(GLEN), stands=[dict(GLEN['stands'][0], at=at)]))), at)

    @unittest.skipUnless(Image, 'needs Pillow')
    def test_the_export_says_where(self):
        with tempfile.TemporaryDirectory() as t:
            r = lp('ter_cli.py', 'export', write(t, 'g.json', GLEN), os.path.join(t, 'o'), '--masks', '0'); self.assertEqual(r.returncode, 0, r.stderr); f = next(x for x in os.listdir(os.path.join(t, 'o')) if x.endswith('.ground.json'))
            with open(os.path.join(t, 'o', f), encoding='utf-8') as h: s = json.load(h)['stands'][0]
            self.assertEqual((s['id'], s['yaw_deg']), ('hut', 30)); self.assertAlmostEqual(s['pos'][0], 18, 3)

    def test_help_of_a_command(self): r = lp('ter_cli.py', 'render', '-h'); self.assertEqual(r.returncode, 0, r.stderr); self.assertIn('sheet.png', r.stdout)


@unittest.skipUnless(Image, 'needs Pillow')
class Hinge(unittest.TestCase):
    @classmethod
    def setUpClass(cls): scn_registry.load('checks')

    def ask(self, pivot):
        d = Z.building('Shed', 'house', [{'id': 'shell', 'shape': 'wall', 'material': 'stone', 'path': Z.rect(6, 5), 'height_m': 2.8, 'thick_m': .4, 'openings': [{'id': 'door', 'side': 2, 'at_m': 2, 'size_m': [1.2, 2.2], 'sill_m': 0}]}, {'id': 'gate', 'shape': 'leaf', 'material': 'boards', 'of': 'shell', 'opening': 'door', 'back_m': .2, 'node': 'gate'}], nodes={'gate': {'move': 'turn', 'pivot': pivot}})
        sp = scenery.Species(d); q = type('Q', (), dict(species=sp, instances=[scenery.assemble(sp, 0)], kind='building', notes=[]))(); q.note = q.notes.append; return scn_registry.CHECKS['scn.hinge']['run'](q), q.notes

    def test_a_door_turns_about_its_side(self):
        v, notes = self.ask([0, 0, 0]); self.assertGreater(v, 1); self.assertEqual(len(notes), 1); x, y, z = map(float, notes[0].split(' at (')[1].split(')')[0].split(', ')); self.assertLess(self.ask([x, y, z])[0], .02)

    def test_the_box_of_a_wall_leaves_its_door_open(self):
        """also where the wall goes on into the ground, and the door's sill with it"""
        for foot, sill, open_ in ((0, 0, True), (-.4, 0, True), (-.4, -.2, True), (-.4, .9, False)):
            i = scenery.assemble(Z.building('Shed', 'house', [{'id': 'p', 'shape': 'wall', 'material': 'stone', 'path': [[-3, 0], [3, 0]], 'height_m': 3.4, 'thick_m': .4, 'foot_m': foot, 'openings': [{'id': 'd', 'side': 0, 'at_m': 2.4, 'size_m': [1.2, 2.1], 'sill_m': sill}]}]))
            B = [m for m in i.sp.bases['house'].marks if m['name'] == 'collide.box']; inside = lambda x, y: any(abs(x - m['at'][0]) < m['size'][0] / 2 and abs(y - m['at'][1]) < m['size'][1] / 2 for m in B)
            with self.subTest((foot, sill)): self.assertEqual([inside(0, y) for y in (.3, 1.0, 1.7)], [not open_] * 3); self.assertTrue(inside(0, 3.2) and inside(-2, 1) and inside(2, 1))


@unittest.skipUnless(Image, 'needs Pillow')
class Moved(unittest.TestCase):
    def test_a_piece_carries_the_same_wherever_it_is_put(self):
        from lowpoly import str_support
        def refused(at, turn):
            P = [{'id': 'wall', 'shape': 'wall', 'material': 'stone', 'path': Z.rect(6, 5), 'height_m': 2.8, 'thick_m': .4}, {'id': 'tie', 'shape': 'beam', 'material': 'oak/beam', 'from': [-2.8, 2.9, 0], 'to': [2.8, 2.9, 0], 'size_m': [.25, .25]}]
            i = scenery.assemble(scenery.Species(Z.building('Pen', 'house', [dict(p, at=at, rot_deg=[0, turn, 0]) for p in P])), 0); r = str_support.Site(str_support.solids(i), 'building', None, 'house').judge(); return sorted(str(x).split(':')[0] for x in r.refused)
        self.assertEqual(refused([0, 0, 0], 0), refused([7, 0, -4], 90))


class Furnish(unittest.TestCase):
    def test_the_command(self):
        with tempfile.TemporaryDirectory() as t:
            p = write(t, 'r.json', [{'furnish': 'stool', 'name': 'a'}, {'furnish': 'cabinet', 'name': 'b'}]); r = lp('cli.py', 'furnish', p, os.path.join(t, 'o')); self.assertEqual(r.returncode, 0, r.stderr); self.assertEqual(sorted(os.listdir(os.path.join(t, 'o'))), ['a.json', 'b.json'])


if __name__ == '__main__': unittest.main()

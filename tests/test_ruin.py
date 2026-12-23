"""The ruin control: nothing at 0, the same ruin twice, more of the same with more, nothing floating, doors still in use. Run: python tests/test_ruin.py"""
import copy, functools, json, math, os, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'lib'))
from lowpoly import ruin, scenery, scn_cli, str_support  # noqa: E402

GATE = {'scn_version': 1, 'name': 'Test Gate', 'kind': 'building', 'materials': {'stone': {'motif': 'ashlar', 'tile_m': 4.0}, 'boards': {'motif': 'boards', 'tile_m': 4.0}},
        'nodes': {'gate': {'move': 'turn', 'pivot': [-1.4, 0, 0.47], 'axis': [0, 1, 0], 'range': [0, 95]}},
        'bases': {'a': {'pieces': [
            {'id': 'curtain', 'shape': 'wall', 'material': 'stone', 'path': [[-8, 1], [8, 1]], 'height_m': 5.0, 'thick_m': 1.6, 'foot_m': -0.4, 'openings': [{'id': 'gate', 'side': 0, 'size_m': [2.8, 3.2], 'sill_m': 0, 'head': 'round'}]},
            {'id': 'leaf', 'shape': 'leaf', 'material': 'boards', 'of': 'curtain', 'opening': 'gate', 'node': 'gate'},
            {'id': 'top', 'shape': 'battlement', 'material': 'stone', 'over': 'curtain', 'height_m': 0.8, 'thick_m': 0.45, 'crest': {'merlon_m': [1.1, 0.8], 'gap_m': 0.7}}]}}}
HOUSE = {'scn_version': 1, 'name': 'Test House', 'kind': 'building', 'materials': {'stone': {'motif': 'rubble_wall', 'tile_m': 4.0}, 'lime': {'motif': 'plaster', 'tile_m': 4.0}, 'boards': {'motif': 'boards', 'tile_m': 4.0}, 'thatch': {'motif': 'thatch', 'tile_m': 4.0}},
         'bases': {'a': {'pieces': [
             {'id': 'shell', 'shape': 'wall', 'material': 'stone', 'inside': 'lime', 'path': [[-3.5, -2.5], [3.5, -2.5], [3.5, 2.5], [-3.5, 2.5]], 'height_m': 2.7, 'thick_m': 0.42, 'foot_m': -0.3,
              'openings': [{'id': 'door', 'side': 2, 'size_m': [1.1, 2.1], 'sill_m': 0}, {'id': 'win', 'side': 1, 'size_m': [0.8, 0.9], 'sill_m': 1.0}]},
             {'id': 'roof', 'shape': 'roof', 'material': 'thatch', 'over': 'shell', 'pitch_deg': 45, 'eave_m': 0.3, 'thick_m': 0.3, 'gable': 'lime'}]}}}
CRATE = {'scn_version': 1, 'name': 'Test Crate', 'kind': 'prop', 'materials': {'oak': {'motif': 'wood_oak'}, 'cloth': {'motif': 'linen', 'tint': {'fabric': '#5f7365'}}}, 'bases': {'a': {'pieces': [{'id': 'box', 'shape': 'open_box', 'material': 'oak', 'size_m': [0.8, 0.8, 0.8]}]}}}


@functools.lru_cache(None)
def _built(which, seed, items): return scenery.assemble(scenery.Species(ruin.dress({'gate': GATE, 'house': HOUSE, 'crate': CRATE}[which], **dict(items))), seed)
def built(which, seed=0, **s): return _built(which, seed, tuple(sorted(s.items())))
def flat(inst): m = inst.mesh(); return json.dumps([m['T'], [[round(x, 6) for x in p] for p in m['P']]])


class Dressing(unittest.TestCase):
    def test_nothing_at_zero(self):
        for d in (GATE, HOUSE, CRATE):
            self.assertIs(ruin.dress(d, 0), d)
            self.assertIs(ruin.dress(d, collapse=0, wear=0, growth=0), d)

    def test_the_file_is_the_same_bytes_at_zero(self):
        with tempfile.TemporaryDirectory() as t:
            for i, end in enumerate((b'\n', b'\r\n')):
                a, b = os.path.join(t, 'a%d.json' % i), os.path.join(t, 'b%d.json' % i); src = json.dumps(HOUSE, indent=2).encode().replace(b'\n', end) + end
                with open(a, 'wb') as f: f.write(src)
                self.assertEqual(ruin.main([a, b, '--amount', '0']), 0)
                with open(b, 'rb') as f: self.assertEqual(f.read(), src)

    def test_the_sound_species_is_left_alone(self):
        d = copy.deepcopy(HOUSE); ruin.dress(d, 0.7); self.assertEqual(d, HOUSE)

    def test_valid_at_every_amount_and_preset(self):
        for s in [{'amount': a} for a in (.1, .4, .7, 1)] + [{'preset': p} for p in ruin.table()['presets']] + [{'amount': .6, 'biome': b} for b in ruin.table()['growth'] if b != 'about']: self.assertFalse(scenery.validate(ruin.dress(HOUSE, **s)), s)

    def test_faults_are_named(self):
        for s, t in (({'colapse': 1}, 'collapse'), ({'preset': 'sieg'}, 'siege'), ({'wear': 2}, 'wear'), ({'amount': .4, 'biome': 'swmp'}, 'swamp')):
            with self.assertRaises(scenery.ScnError) as e: ruin.dress(HOUSE, **s)
            self.assertIn(t, str(e.exception))
        with self.assertRaises(scenery.ScnError): ruin.dress(ruin.dress(HOUSE, .3), .3)

    def test_each_part_alone(self):
        w, g, c = built('house', wear=.8), built('house', growth=.8), built('house', collapse=.8); self.assertFalse(w.ruin['fallen']); self.assertFalse(g.ruin['fallen']); self.assertFalse(w.ruin.get('plants')); self.assertTrue(g.ruin['plants']); self.assertTrue(c.ruin['fallen']); self.assertFalse(c.ruin.get('plants'))

    def test_presets(self):
        s, a = ruin.parts({'preset': 'siege'}), ruin.parts({'preset': 'abandoned'}); self.assertGreater(s['collapse'], .5); self.assertLess(s['growth'], .1); self.assertLess(a['collapse'], .2); self.assertGreater(a['growth'], .7)
        self.assertEqual(ruin.parts({'preset': 'siege', 'growth': .4})['growth'], .4)


class Falling(unittest.TestCase):
    def test_same_ruin_twice(self):
        d = ruin.dress(HOUSE, .6); self.assertEqual(*(flat(scenery.assemble(scenery.Species(d), 3)) for _ in range(2))); self.assertNotEqual(flat(built('house', 3, amount=.6)), flat(built('house', 4, amount=.6)))

    def test_more_is_more_of_the_same(self):
        for w in ('gate', 'house'):
            last = None
            for c in (.3, .4, .5, .6, .7, .85, 1):
                i = built(w, collapse=c); S = [round(z.box()[1][1], 2) for z in i.pieces if z.id in ('curtain', 'shell')]; lost = i.ruin['lost_m3']
                if last is not None: self.assertGreaterEqual(lost, .8 * last, (w, c))      # propping what is left may cost a stone more at a lower number
                last = max(lost, last or 0)
            self.assertGreater(last, 10)

    def test_stands_and_nothing_floats(self):
        for w in ('gate', 'house'):
            for k in range(3):
                for s in ({'amount': .4}, {'amount': .6}, {'amount': .9}, {'preset': 'siege'}, {'preset': 'abandoned'}):
                    i = built(w, k, **s); self.assertEqual(scenery.floating(i), [], (w, k, s)); self.assertEqual(i.ruin['left'], [], (w, k, s))
                    bad = [f.name for f in str_support.judge(i).refused if f.test != 'lean']; self.assertEqual(bad, [], (w, k, s))     # lean: a cut round or notched wall has its middle elsewhere, it has not turned

    def test_heap_formula(self):
        t = math.tan(math.radians(37)); h = math.sqrt(2.8 * .9 * 3 * 2 * t); self.assertAlmostEqual(h, 3.4, delta=.05); self.assertAlmostEqual(h / t, 4.5, delta=.05)
        i = built('gate', preset='siege'); self.assertAlmostEqual(i.ruin['heap_m3'] / i.ruin['lost_m3'], 1.4 * .9, delta=.15)
        self.assertLess(built('gate', preset='robbed').ruin['heap_m3'] / built('gate', preset='robbed').ruin['lost_m3'], .55)

    def test_broken_walls_are_closed_and_show_the_core(self):
        from lowpoly import str_geom
        for w, id in (('gate', 'curtain'), ('house', 'shell')):
            i = built(w, collapse=.7); n = 0
            for z in i.pieces:
                if z.id.split('_')[0] != id: continue
                A = str_geom.audit(z.mesh); self.assertEqual(len(A['tee']), 0); n += sum(k[0] == ruin.CORE for k in z.mesh.ink)
                self.assertTrue(all(max(p[1], q[1]) < .05 for p, q in A['open']), z.name)          # only the foot in the ground is open
            self.assertGreater(n, 6)

    def test_doors(self):
        for w in ('gate', 'house'):
            for s in ({'amount': .5}, {'amount': .9}, {'preset': 'siege'}): W = ruin.ways(built(w, **s)); self.assertEqual(len(W), 1); self.assertTrue(W[0]['open'], (w, s, W))

    def test_nothing_grows_in_the_way(self):
        i = built('house', growth=1); D = ruin.doors(i); self.assertEqual(len(D), 1); o = D[0]; n = 0
        for z in i.pieces:
            if ':ruin_' not in z.name: continue
            n += 1; P = z.mesh.P; c = [sum(p[j] for p in P) / len(P) for j in range(3)]; v = [c[j] - o['at'][j] for j in range(3)]
            self.assertFalse(-o['thick'] < v[2] < 1.5 and abs(v[0]) < o['width_m'] / 2 and v[1] < o['height_m'], z.name)
        self.assertGreater(n, 20)

    def test_spare(self): self.assertNotIn('roof', scenery.assemble(scenery.Species(ruin.dress(HOUSE, .9, spare=['roof', 'shell'])), 0).ruin['fallen'])

    def test_things_only_age(self):
        i = built('crate', amount=.9); self.assertEqual(i.ruin['fallen'], {}); self.assertTrue(i.ruin['notes']); d = ruin.dress(CRATE, wear=1); self.assertNotEqual(d['materials']['cloth']['tint'], CRATE['materials']['cloth']['tint'])

    def test_exports(self):
        with tempfile.TemporaryDirectory() as t:
            p = os.path.join(t, 'h.json')
            with open(p, 'w', encoding='utf-8') as f: json.dump(ruin.dress(HOUSE, .6), f)
            scn_cli.export(p, os.path.join(t, 'out')); self.assertTrue([x for x in os.listdir(os.path.join(t, 'out')) if x.endswith('.gltf')])


if __name__ == '__main__': unittest.main()

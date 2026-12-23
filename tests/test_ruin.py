"""The ruin control: nothing at 0, the same ruin twice, more of the same with more, nothing floating, doors still in use. Run: python tests/test_ruin.py"""
import copy, functools, json, math, os, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'lib'))
from lowpoly import ruin, scenery, scn_cli, str_build, str_support  # noqa: E402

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


TOWER = {'scn_version': 1, 'name': 'Test Tower', 'kind': 'building', 'materials': dict(GATE['materials'], iron={'motif': 'iron'}), 'bases': {'a': {'pieces': [
    {'id': 'shaft', 'shape': 'wall', 'material': 'stone', 'round_m': 2.8, 'sides': 10, 'height_m': 8.5, 'thick_m': 0.9, 'foot_m': -0.4,
     'openings': [{'id': 'door', 'at_deg': 90, 'size_m': [1.1, 2.1], 'sill_m': 0}, {'id': 'slit', 'at_deg': 270, 'size_m': [0.3, 1.2], 'sill_m': 4.5, 'splay_m': 0.15}]},
    {'id': 'deck', 'shape': 'slab', 'material': 'boards', 'inside': 'shaft', 'level_m': 8.1, 'thick_m': 0.2},
    {'id': 'top', 'shape': 'battlement', 'material': 'stone', 'over': 'shaft', 'height_m': 0.8, 'thick_m': 0.4, 'crest': {'merlon_m': [0.9, 0.8], 'gap_m': 0.6}}]}}}
HALL = {'scn_version': 1, 'name': 'Test Hall', 'kind': 'building', 'materials': HOUSE['materials'], 'bases': {'a': {'pieces': [
    {'id': 'shell', 'shape': 'wall', 'material': 'stone', 'path': [[-7, -4.5], [7, -4.5], [7, 4.5], [-7, 4.5]], 'height_m': 5.5, 'thick_m': 0.8, 'foot_m': -0.3,
     'openings': [{'id': 'door', 'side': 2, 'size_m': [1.8, 2.8], 'sill_m': 0, 'head': 'round'}, {'id': 'win', 'side': 1, 'size_m': [0.9, 1.6], 'sill_m': 2.2}, {'id': 'win2', 'side': 3, 'size_m': [0.9, 1.6], 'sill_m': 2.2}]},
    {'id': 'roof', 'shape': 'roof', 'material': 'thatch', 'over': 'shell', 'pitch_deg': 42, 'eave_m': 0.4, 'thick_m': 0.3, 'gable': 'stone'}]}}}
ALL = {'gate': GATE, 'house': HOUSE, 'crate': CRATE, 'tower': TOWER, 'hall': HALL}


@functools.lru_cache(None)
def _built(which, seed, items): d = ALL[which]; return scenery.assemble(scenery.Species(ruin.dress(d, **dict(items)) if items else d), seed)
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


class Steps(unittest.TestCase):
    """the targets of profiles/ruin/presets.json, under steps"""
    def test_what_stands_at_each_step(self):
        S = ruin.table()['steps']
        for w in ('gate', 'house', 'tower', 'hall'):
            sound = ruin.measure(built(w))['triangles']; most = max(S['cost']['times'] * sound, sound + S['cost']['more'])
            for a in ('0.2', '0.4', '0.5', '0.6', '0.8', '0.9', '1'):
                for k in (0, 1):
                    i = built(w, k, amount=float(a)); m = ruin.measure(i); self.assertEqual([n for n in i.ruin['notes'] if 'closed up' in n], [])
                    for x in ('walls', 'tallest', 'rubble'): self.assertTrue(S[a][x][0] <= m[x] <= S[a][x][1], (w, a, k, x, m[x], S[a][x]))
                    self.assertLessEqual(m['triangles'], most, (w, a, k))

    def test_no_jumps_between_the_steps(self):
        E = ruin.table()['steps']['even']
        for w in ('gate', 'hall'):
            M = [ruin.measure(built(w, 0, amount=round(.05 * n, 2)) if n else built(w))['walls'] for n in range(21)]
            for n, (a, b) in enumerate(zip(M, M[1:])): self.assertLessEqual(a - b, E['walls'] if n < 17 else E['last'], (w, n)); self.assertLessEqual(b - a, .03, (w, n))

    def test_a_site_does_not_fall_evenly(self):
        def share(k, **s): return built('hall', k, amount=.55, **s).ruin['parts']['collapse']
        self.assertEqual(len({share(k) for k in range(6)}), 1); self.assertGreater(len({round(share(k, spread=.28), 2) for k in range(6)}), 3)


class WithTheWall(unittest.TestCase):
    """what a wall held goes when it goes"""
    def test_bars_chains_and_signs_go_with_the_gate(self):
        d = copy.deepcopy(GATE); P = d['bases']['a']['pieces']; del P[1]; d['materials']['iron'] = {'motif': 'iron'}; d['nodes'] = {'grate': {'move': 'slide', 'axis': [0, 1, 0], 'range': [0, 2.6]}}
        P += [{'id': 'bars%d' % i, 'shape': 'beam', 'material': 'iron', 'role': 'panel', 'node': 'grate', 'from': [x, .1, 1], 'to': [x, 3.0, 1], 'size_m': [.08, .08]} for i, x in enumerate((-.9, -.3, .3, .9))]
        P += [{'id': 'rail', 'shape': 'beam', 'material': 'iron', 'role': 'panel', 'node': 'grate', 'from': [-1.35, 1.6, 1], 'to': [1.35, 1.6, 1], 'size_m': [.08, .08]}, {'id': 'sign', 'shape': 'box', 'material': 'boards', 'role': 'trim', 'size_m': [1.0, .7, .08], 'at': [-4, 3.6, 1.83]}]
        seen = set()
        for c in (.2, .5, .6, .7, .8, .9, 1):
            for k in range(3):
                i = scenery.assemble(scenery.Species(ruin.dress(d, c)), k); have = {z.id for z in i.pieces}; G_ = [n for n in ['rail'] + ['bars%d' % j for j in range(4)] if n in have]; self.assertIn(len(G_), (0, 5), (c, k, G_))
                stands = lambda x: next((b for b in i.ruin['boxes'] if abs(b['at'][0] - x) < b['size'][0] / 2 + .05), None); seen.add(len(G_))
                if G_: self.assertTrue(any(z.id.startswith('curtain') and any(o['id'] == 'gate' for o in z.data['openings']) for z in i.pieces), (c, k))
                if 'sign' in have: z = next(z for z in i.pieces if z.id.startswith('curtain') and z.box()[0][0] < -4 < z.box()[1][0]); self.assertGreater(max(p[1] for p in z.mesh.P if abs(p[0] + 4) < 1.6), 3.2, (c, k))
                self.assertEqual(scenery.floating(i), [], (c, k))
        self.assertEqual(seen, {0, 5})

    def test_marks_after_the_fall(self):
        for w, D in (('gate', GATE), ('tower', TOWER), ('hall', HALL)):
            for c in (.4, .6, .9, 1):
                i = built(w, 0, amount=c); have = {z.id for z in i.pieces}; M = i.marks(); B = [m for m in M if m['name'] == 'collide.box']
                self.assertEqual([m for m in M if m['name'] != 'collide.box' and m.get('piece') and m['piece'] not in have], [], (w, c))
                top = max(z.box()[1][1] for z in i.pieces if z.role == 'wall')
                for m in B: self.assertGreater(min(m['size']), 0); self.assertLess(m['at'][1] - m['size'][1] / 2, top)
                if c < 1: self.assertTrue(B, (w, c))

    def test_a_buttress_is_no_higher_than_its_wall(self):
        d = copy.deepcopy(HALL); d['bases']['a']['pieces'].append({'id': 'pier', 'shape': 'buttress', 'material': 'stone', 'at': [0, 0, -4.5], 'rot_deg': [0, 180, 0], 'height_m': 4.6, 'width_m': .9, 'out_m': 1.1}); n = 0
        for k in range(4):
            i = scenery.assemble(scenery.Species(ruin.dress(d, .8, weak_deg=270)), k); z = next((z for z in i.pieces if z.id == 'pier'), None)
            if not z: n += 1; continue
            W = [p[1] for y in i.pieces if y.role == 'wall' and y.id != 'pier' for p in y.mesh.P if abs(p[0]) < 1.3 and p[2] < -3.4]; self.assertLessEqual(z.box()[1][1], max(W or [0]) + .1, k); n += z.box()[1][1] < 4.4
        self.assertGreater(n, 0)


class WholeStyles(unittest.TestCase):
    """buildings as lp build makes them, not only the small ones above"""
    def ruined(self, style, use, amount, seed=1):
        d = str_build.build({'style': style, 'build': use, 'seed': 1}); a = scenery.assemble(scenery.Species(d), seed); b = scenery.assemble(scenery.Species(ruin.dress(d, amount=amount)), seed)
        return {p.name: p for p in a.pieces if p.owner == 'base'}, {p.name: p for p in b.pieces if p.owner == 'base'}, b

    def test_little_ruin_takes_little(self):
        """what lies a hand's width from its support in the sound building is not lost for it"""
        for style, use in (('chinese_hall', 'hall'), ('greek_temple', 'temple'), ('mughal', 'tomb_hall'), ('international', 'house')):
            a, b, i = self.ruined(style, use, .15); self.assertGreater(len(set(a) & set(b)), .9 * len(a), '%s: %s' % (style, i.ruin['fallen'])); self.assertIn('roof' if 'roof' in a else 'dome', b, style)

    def test_steps_and_terraces_stay(self):
        """what is solid down to the ground has nothing to fall into; what stands on it falls, and is held"""
        for style, use, keep in (('neoclassical', 'hall', 'step5'), ('ziggurat', 'temple', 'terrace3'), ('maya', 'temple', 'tier4'), ('chinese_hall', 'hall', 'platform')):
            for amount in (.5, .9):
                a, b, i = self.ruined(style, use, amount)
                self.assertTrue(all(abs(p - q) < .1 for x, y in zip(a[keep].box(), b[keep].box()) for p, q in zip(x, y)), style); self.assertNotEqual(i.ruin['support'], 'impossible', style); self.assertFalse(i.ruin['left'], style); self.assertTrue(i.ruin['fallen'], style)

    def test_a_crown_stands_on_its_tower(self):
        d = str_build.build({'style': 'stone_castle', 'build': 'tower', 'seed': 1}); a = scenery.assemble(scenery.Species(d), 0); b = scenery.assemble(scenery.Species(ruin.dress(d, amount=.2)), 0)
        self.assertFalse(scenery.floating(a)); self.assertFalse([k for k, v in b.ruin['fallen'].items() if v == 'nothing held it'])

    def test_a_stair_goes_down_with_its_wall(self):
        d = {'scn_version': 1, 'name': 'Test Stair', 'kind': 'building', 'materials': GATE['materials'], 'bases': {'a': {'pieces': [GATE['bases']['a']['pieces'][0],
            {'id': 'steps', 'shape': 'stairs', 'material': 'stone', 'rise_m': 5.0, 'width_m': 1.4, 'step_m': [.25, .28], 'at': [5.0, 0, -6.2], 'rot_deg': [0, 180, 0]}]}}}; self.assertFalse(scenery.validate(d)); low = []
        for amount in (0, .9, 1):
            i = scenery.assemble(scenery.Species(ruin.dress(d, collapse=amount) if amount else d), 0); low.append((max([p.box()[1][1] for p in i.pieces if p.name == 'steps'] or [0]), max([q[1] for p in i.pieces if p.role == 'wall' for q in p.mesh.P if 3.5 < q[0] < 6.5] or [0])))
        self.assertGreater(low[0][0], 4.9); self.assertLess(low[1][0], 4.0); self.assertLess(low[2][0], 2.0); self.assertLess(low[1][0], low[1][1] + .3, low)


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

    def test_growth_lies_in_patches(self):
        """green in some places and bare stone in others, more of it with more"""
        def share(g): C = [c[1] / c[0] for z in built('gate', collapse=0, wear=0, growth=g).pieces if z.role == 'wall' and z.C for c in z.C]; return sum(x > 1.08 for x in C) / len(C), sum(x < 1.02 for x in C) / len(C)
        G_ = [share(g) for g in (.3, .7, 1)]; self.assertLess(G_[0][0], G_[1][0]); self.assertLess(G_[1][0], G_[2][0]); self.assertGreater(G_[1][0], .15); self.assertGreater(G_[2][1], .15)
        i = built('hall', preset='overgrown'); self.assertGreater(sum('ruin_ivy' in p.label for p in i.placements), 10)

    def test_spare(self): self.assertNotIn('roof', scenery.assemble(scenery.Species(ruin.dress(HOUSE, .9, spare=['roof', 'shell'])), 0).ruin['fallen'])

    def test_things_only_age(self):
        i = built('crate', amount=.9); self.assertEqual(i.ruin['fallen'], {}); self.assertTrue(i.ruin['notes']); d = ruin.dress(CRATE, wear=1); self.assertNotEqual(d['materials']['cloth']['tint'], CRATE['materials']['cloth']['tint'])

    def test_exports(self):
        with tempfile.TemporaryDirectory() as t:
            p = os.path.join(t, 'h.json')
            with open(p, 'w', encoding='utf-8') as f: json.dump(ruin.dress(HOUSE, .6), f)
            scn_cli.export(p, os.path.join(t, 'out')); self.assertTrue([x for x in os.listdir(os.path.join(t, 'out')) if x.endswith('.gltf')])


class Edges(unittest.TestCase):
    def test_nothing_lies_flush_in_a_fallen_house(self):
        """a torn floor's slivers must not turn over on the joists, nor the last rafter stand flush with the gable"""
        from lowpoly import scn_faults, str_build
        for q, seed, a in (({'style': 'jettied_town_house', 'storeys': 2, 'seed': 3}, 2, .5), ({'style': 'gothic', 'seed': 3}, 3, .65)):
            self.assertEqual(scn_faults.zfights(scenery.assemble(scenery.Species(ruin.dress(str_build.build(q), a, seed=seed)), 0)), [], q['style'])

    def test_no_plinth_shows_its_undrawn_side(self):
        from lowpoly import scn_faults, str_build
        i = scenery.assemble(scenery.Species(ruin.dress(str_build.build({'style': 'elven', 'build': 'house', 'seed': 0}), .8, seed=1)), 0); self.assertLess(max([s for s, _ in scn_faults.see_through(i)], default=0), .001)

    def test_what_leans_too_far_falls_and_ivy_goes_with_its_wall(self):
        from lowpoly import str_build
        i = scenery.assemble(scenery.Species(ruin.dress(str_build.build({'style': 'courtyard_medina', 'storeys': 2, 'seed': 0}), .75, seed=1)), 0); self.assertNotEqual(i.ruin['support'], 'impossible')
        i = scenery.assemble(scenery.Species(ruin.dress(str_build.build({'style': 'georgian', 'storeys': 3, 'seed': 2}), .6, seed=1)), 0); self.assertIn('upper', {i.nodes[z.node].name for z in i.pieces if 'ruin_ivy' in z.name})


if __name__ == '__main__': unittest.main()

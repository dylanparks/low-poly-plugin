"""str_shapes.py and str_geom.py: every shape closed or open where it says so, no corner in the middle of an edge, faces outward, plausible costs; openings, sockets, faults, rebuild; and
the six small buildings of str_zoo.py. Standard library only (no picture is drawn here)."""
import copy, math, os, random, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, '..', 'lib'), HERE]
from lowpoly import look_checks, scenery, str_geom as G, str_shapes as X  # noqa: E402
import str_zoo  # noqa: E402
from str_zoo import ZOO, building, rect  # noqa: E402

WALL = {'id': 'w', 'shape': 'wall', 'path': rect(8, 6), 'height_m': 3}
OUT = ['flat', 'round', 'pointed', 'horseshoe', 'multifoil', 'ogee', 'four_centred', 'triangle', 'corbelled', 'circle']


def make(*pieces): return building('Trial Piece', 'house', [dict({'id': 'p', 'material': 'stone'}, **p) for p in pieces])


def one(*pieces, which=None):
    """(piece, audit of its mesh) of the last piece, or of the one named"""
    d = make(*pieces); e = scenery.validate(d)
    if e: raise AssertionError('%s: %s' % (pieces[-1], e))
    i = scenery.assemble(d); z = next(p for p in i.pieces if p.id == which) if which else i.pieces[-1]; return z, G.audit(z.mesh)


def socks(i): return i.sp.bases['house'].sockets


def faults(*pieces): return ' | '.join(scenery.validate(make(*pieces)))


class Case(unittest.TestCase):
    def sound(self, name, z, a, closed=None):
        self.assertFalse(a['tee'], name + ': a corner in the middle of an edge'); self.assertFalse(a['thin'], name + ': a face without area'); self.assertFalse(a['turned'], name + ': neighbours that face opposite ways')
        self.assertTrue(all(all(map(math.isfinite, p)) for p in z.mesh.P), name); self.assertTrue(all(all(map(math.isfinite, q)) for q in z.mesh.UV), name)
        closed = not z.data['open'] if closed is None else closed
        if closed: self.assertFalse(a['open'], name + ': open, and does not say so'); self.assertGreater(a['volume'], 0, name + ': inside out')
        elif a['open']: self.assertTrue(z.data['open'], name)


class Flat(unittest.TestCase):
    """cutting in the plane"""
    def test_random_outlines_with_holes(self):
        R = random.Random(4)
        for _ in range(60):
            n = R.randint(3, 14); P = [((3 + 2 * R.random()) * math.cos(2 * math.pi * i / n), (3 + 2 * R.random()) * math.sin(2 * math.pi * i / n)) for i in range(n)]; holes = []; want = abs(G.area(P)); I = [list(range(n))]
            for c in ((-.6, -.5), (.6, .1), (-.4, .6))[:R.randint(0, 3)]:
                m = R.randint(3, 7); H = [(c[0] + .3 * math.cos(2 * math.pi * i / m), c[1] + .3 * math.sin(2 * math.pi * i / m)) for i in range(m)]
                if not all(G.in_poly(P, p) for p in H): continue
                want -= abs(G.area(H)); I.append(list(range(len(P), len(P) + m))[::-1]); P = P + H
            T = G.triangulate(P, I[0], I[1:]); self.assertEqual(len(T), len(P) + 2 * (len(I) - 1) - 2); self.assertAlmostEqual(sum(abs(G.area([P[i] for i in t])) for t in T), want, 6)

    def test_heads_fill_their_box(self):
        self.assertEqual(sorted(G.HEADS), sorted(OUT))


class Walls(Case):
    def test_closed_wall_and_its_cost(self):
        z, a = one(dict(WALL, bottom=True)); self.sound('closed', z, a, True); self.assertAlmostEqual(a['volume'], 3 * (48 - (8 - .6) * (6 - .6)) if z.thick_m == .3 else a['volume'], 4)
        z, a = one(WALL); self.assertEqual(len(z.mesh.T), 24); self.assertTrue(z.data['open']); self.assertEqual(len(a['open']), 8); self.assertEqual(z.role, 'wall'); self.assertGreater(z.thick_m, 0)

    def test_every_head_is_a_real_hole(self):
        for h in OUT:
            o = {'id': 'o', 'side': 0, 'size_m': [1.2, 1.2 if h == 'circle' else 1.6], 'sill_m': .8, 'head': h}; w = dict(id='w', shape='wall', path=[[0, 0], [4, 0]], height_m=3.4, thick_m=.4, bottom=True); solid, b = one(w); z, a = one(dict(w, openings=[o]))
            self.sound(h, z, a, True); Q = z.data['W']['sides'][0]['openings'][0]['Q']; self.assertAlmostEqual(b['volume'] - a['volume'], .4 * abs(G.area(Q)), 5, h); self.assertLess(len(z.mesh.T), 200, h)

    def test_openings_go_where_they_are_told(self):
        d = make(dict(WALL, openings=[{'id': 'door', 'side': 2, 'at_m': 1, 'size_m': [1.4, 2.3]}, {'id': 'win', 'side': [0, 1], 'count': 2, 'sill_m': 1, 'size_m': [.9, 1.2]}, {'id': 'slit', 'side': 3, 'at_m': -.8, 'size_m': [.25, 1], 'sill_m': 1}])); i = scenery.assemble(d)
        got = i.pieces[0].data['openings']; self.assertEqual(sorted(o['id'] for o in got), ['door', 'slit'] + ['win'] * 4)
        door = next(o for o in got if o['id'] == 'door'); self.assertAlmostEqual(door['at'][0], 4 - 1 - .7); self.assertAlmostEqual(door['at'][2], 3); self.assertAlmostEqual(door['out'][2], 1); self.assertEqual(sorted({s.group for s in socks(i)}), ['door', 'window'])

    def test_a_round_wall_makes_room_for_its_openings(self):
        w = dict(id='w', shape='wall', round_m=4.325, sides=12, height_m=15.3, thick_m=1.911, top_thick_m=.7, bottom=True, openings=[{'id': 'door', 'at_deg': 90, 'size_m': [1.3, 2.35], 'sill_m': .25}] + [{'id': 'win', 'at_deg': d, 'size_m': [.6, 1.0], 'sill_m': y} for d, y in ((270, 4.3), (180, 7.3), (0, 10.3))])
        z, a = one(w); self.sound('narrow side', z, a, True); self.assertEqual(len(z.data['openings']), 4)

    def test_walls_of_many_kinds(self):
        r = dict(id='w', shape='wall', round_m=3, sides=12, height_m=7, thick_m=.7, top_thick_m=.5)
        for name, w in {'L': dict(WALL, path=[[-5, -3], [5, -3], [5, 2], [0, 2], [0, 6], [-5, 6]]), 'run': dict(WALL, path=[[0, 0], [5, 0], [7, 2], [7, 6]], closed=False), 'batter': dict(WALL, thick_m=.9, top_thick_m=.5), 'tower': dict(r, openings=[{'id': 'd', 'at_deg': 90, 'head': 'round'}, {'id': 's', 'at_deg': 200, 'size_m': [.25, 1.2], 'sill_m': 3, 'splay_m': .2}]),
                        'steps': dict(WALL, path=[[0, 0], [6, 0]], top=[[[0, 1.2], [1.1, 1.2], [1.1, 2.1], [2.3, 2.1], [2.3, 3], [4, 3], [4, 1.6], [6, 1.4]]])}.items(): self.sound(name, *one(dict(w, bottom=True)), closed=True)

    def test_crests(self):
        for c in X.CRESTS:
            z, a = one(dict(WALL, crest={'type': c}, bottom=True)); self.sound(c, z, a, True)
            z, a = one(WALL, {'id': 'b', 'shape': 'battlement', 'over': 'w', 'crest': {'type': c}}); self.sound('battlement ' + c, z, a); self.assertIn('w', z.rests)

    def test_a_jetty_follows_the_wall_below(self):
        z, a = one(WALL, dict(id='u', shape='wall', over='w', inset_m=-.4, height_m=2.5)); self.sound('jetty', z, a, True); X_ = [p[0] for p in z.mesh.P]; self.assertAlmostEqual(max(X_), 4.4); self.assertAlmostEqual(min(p[1] for p in z.mesh.P), 3); self.assertIn('w', z.rests)

    def test_rebuild_lowers_the_top_and_keeps_it_closed(self):
        d = make(dict(WALL, bottom=True, openings=[{'id': 'win', 'side': 0, 'sill_m': 1, 'size_m': [.9, 1.2]}])); i = scenery.assemble(d); z = i.pieces[0]; same = [tuple(round(c, 6) for c in p) for p in z.mesh.P]; vol = G.audit(z.mesh)['volume']
        X.rebuild(i, z, lambda W: None); self.assertEqual(sorted(same), sorted(tuple(round(c, 6) for c in p) for p in z.mesh.P))
        def ruin(W):
            for s in W['sides']: L = s['L']; s['openings'] = []; s['top'] = [(0, 2), (L * .3, 2), (L * .3, 1.1), (L * .6, 1.1), (L * .6, 1.7), (L, 1.7)]
        X.rebuild(i, z, ruin); a = G.audit(z.mesh); self.sound('ruin', z, a, True); self.assertLess(a['volume'], .7 * vol)

    def test_arch(self):
        for k in (dict(spans=1), dict(spans=3, span_m=3, height_m=2.4, clear_m=1.8, hump_m=.7, thick_m=3.2, parapet_m=[.7, .3], foot_m=-1), dict(spans=4, head='pointed')):
            z, a = one(dict(k, id='a', shape='arch')); self.sound(str(k), z, a); self.assertEqual(len(z.data['openings']), k['spans'])


class Roofs(Case):
    def test_roofs(self):
        rnd = dict(id='w', shape='wall', round_m=2.4, sides=10, height_m=2)
        for name, h, k, most in (('gable', WALL, {}, 60), ('sag', WALL, dict(sag_m=.15, lift_m=.2, ridge_m=.2), 140), ('hip', WALL, dict(type='hip'), 40), ('half_hip', WALL, dict(type='half_hip'), 90), ('gablet', WALL, dict(type='gablet', curve_deg=-10, curl_m=.3, pitch_deg=36), 400), ('lean_to', WALL, dict(type='lean_to', pitch_deg=22), 40),
                                ('barrel', WALL, dict(curve_deg=16), 130), ('gambrel', WALL, dict(break_at=[.4, 28], pitch_deg=62), 100), ('thatch', WALL, dict(rolls=4, thick_m=.3), 420), ('skirt', WALL, dict(type='hip', cut_m=1.2), 60), ('open', WALL, dict(ends=['open', 'gable']), 80), ('flat', WALL, dict(type='flat', parapet_m=.6, eave_m=0), 60),
                                ('cone', rnd, dict(type='cone'), 70), ('witch', rnd, dict(type='cone', pitch_deg=66, skirt_m=.8), 90), ('dome', rnd, dict(type='dome', eave_m=0), 100), ('ribbed', rnd, dict(type='dome', rib_m=.2, height_m=1.5), 320), ('onion', rnd, dict(type='onion', drum_m=.5, eave_m=0), 200), ('bell', rnd, dict(type='bell'), 230)):
            with self.subTest(name):
                z, a = one(h, dict(k, id='r', shape='roof', over='w')); self.sound(name, z, a); self.assertLessEqual(len(z.mesh.T), most); self.assertGreaterEqual(min(p[1] for p in z.mesh.P), h['height_m'] - 1.5); self.assertEqual(z.role, 'roof'); self.assertIn('w', z.rests)

    def test_full_underside_is_closed(self):
        z, a = one(WALL, dict(id='r', shape='roof', over='w', type='hip', under='full')); self.sound('full', z, a, True)

    def test_gable_window(self):
        d = make(WALL, dict(id='r', shape='roof', over='w', pitch_deg=50, gable_openings=[{'side': 1, 'size_m': [.8, .8], 'sill_m': .8, 'head': 'circle'}])); i = scenery.assemble(d); self.assertIn('gable_window', [s.group for s in socks(i)]); self.sound('window', i.pieces[1], G.audit(i.pieces[1].mesh))
        with self.assertRaises(scenery.ScnError): scenery.assemble(make(WALL, dict(id='r', shape='roof', over='w', gable_openings=[{'side': 1, 'size_m': [5, 3]}])))


class Rest(Case):
    def test_vaults_and_slabs(self):
        for t in ('barrel', 'groin', 'pendentive'):
            for h in ('round', 'pointed') if t != 'pendentive' else ('round',): self.sound(t + h, *one(dict(id='v', shape='vault', type=t, head=h, at=[0, 2, 0])), closed=True)
        z, a = one(WALL, dict(id='s', shape='slab', inside='w')); self.assertEqual(len(z.mesh.T), 2); self.sound('floor', z, a)
        z, a = one(WALL, dict(id='s', shape='slab', inside='w', level_m=2, holes=[[[-1, -1], [1, -1], [1, 1], [-1, 1]]])); self.sound('hole', z, a, True); self.assertIn('w', z.rests)

    def test_a_floor_never_lies_in_a_door_sill(self):
        z, _ = one(dict(WALL, openings=[{'id': 'd', 'side': 0, 'sill_m': .2}]), dict(id='s', shape='slab', inside='w', level_m=.2)); y = max(p[1] for p in z.mesh.P); self.assertTrue(.18 < y < .195, y)

    def test_stairs_climb_to_their_height(self):
        for t in ('straight', 'landing', 'winder', 'spiral'):
            for b in ('solid', 'slope', 'open'):
                z, a = one(dict(id='s', shape='stairs', type=t, below=b, rise_m=2.8)); self.sound(t + b, z, a); self.assertAlmostEqual(max(p[1] for p in z.mesh.P), 2.8, 5); self.assertLess(len(z.mesh.T), 200); self.assertLess(z.data['step_rise_m'], .35)

    def test_bars_posts_brackets_buttresses(self):
        for k in ({}, dict(sides=8), dict(chamfer_m=.03), dict(bow_m=.2, rings=4, count=3, step_m=[0, 0, 1])): self.sound('beam %s' % k, *one(dict(k, id='b', shape='beam', **{'from': [0, 2, 0], 'to': [3, 2.5, 1]})), closed=True)
        for k in ({}, dict(base='step', capital='cushion', sides=8), dict(base='torus', capital='flower', sides=10), dict(capital='bud', sides=10), dict(base='block', capital='plate'), dict(base='stone', capital='fork')): self.sound('post %s' % k, *one(dict(k, id='b', shape='post')))
        for t in ('brace', 'curve', 'corbel', 'wedge', 'scroll', 'tiers'): self.sound(t, *one(dict(id='b', shape='bracket', type=t, at=[0, 3, 0])), closed=True)
        for t in ('plain', 'stepped', 'flying'): self.sound(t, *one(dict(id='b', shape='buttress', type=t, height_m=4, out_m=3 if t == 'flying' else 1)))

    def test_frames_and_leaves_follow_the_openings(self):
        for h in OUT:
            w = dict(WALL, openings=[{'id': 'o', 'side': 0, 'size_m': [1.2, 1.2 if h == 'circle' else 1.4], 'sill_m': .8, 'head': h}]); self.sound('frame ' + h, *one(w, dict(id='f', shape='frame', of='w'))); z, a = one(w, dict(id='f', shape='leaf', of='w')); self.sound('leaf ' + h, z, a, True); self.assertTrue(z.data['hinges']); self.assertIn('w', z.rests)

    def test_a_profile_ends_frozen(self):
        k = dict(id='f', shape='profile', path=[[0, 0], [4, 0]], closed=False, columns=4, section=[[0, 0], [.25, 1.8], [.7, 2.4], [-.5, 3], [-.5, 0]]); plain, _ = one(k); z, a = one(dict(k, wave_m=-.3, jitter_m=.05)); self.sound('profile', z, a)
        ends = lambda m, x: sorted({tuple(round(c, 4) + 0.0 for c in p) for p in m.P if abs(p[0] - x) < 1e-6}); norm = lambda m, x: sorted({tuple(round(c, 2) + 0.0 for c in n) for p, n in zip(m.P, m.N) if abs(p[0] - x) < 1e-6 and abs(n[0]) < .95})
        for x in (0, 4): self.assertEqual(ends(plain.mesh, x), ends(z.mesh, x)); self.assertEqual(norm(plain.mesh, x), norm(z.mesh, x))
        self.assertNotEqual(ends(plain.mesh, 2), ends(z.mesh, 2))

    def test_the_foundation_stops_at_doors(self):
        z, a = one(dict(WALL, openings=[{'id': 'd', 'side': 2, 'size_m': [2, 2.4]}]), dict(id='f', shape='foundation', over='w', columns=1)); self.sound('foot', z, a); self.assertFalse([p for p in z.mesh.P if p[2] > 3 and abs(p[0]) < .95]); self.assertEqual(z.role, 'foot')

    def test_the_same_seed_gives_the_same_mesh(self):
        for d in (ZOO['cottage'], ZOO['tower']): a, b = scenery.assemble(copy.deepcopy(d)).mesh(), scenery.assemble(copy.deepcopy(d)).mesh(); self.assertEqual([a[k] for k in ('P', 'UV', 'T')], [b[k] for k in ('P', 'UV', 'T')])


class Faults(unittest.TestCase):
    def test_messages_name_the_key(self):
        for pieces, word in (((dict(WALL, path=[[0, 0]]),), 'path'), ((dict(WALL, height_m=0),), 'height_m'), ((dict(WALL, openings=[{'side': 0, 'head': 'rond'}]),), 'head'), ((dict(WALL, openings=[{'side': 9}]),), 'side'), ((dict(WALL, openings=[{'side': 0, 'size_m': [9, 2]}]),), 'opening'), ((dict(id='r', shape='roof'),), 'over'),
                             ((dict(id='r', shape='roof', size_m=[4, 4], pitch_deg=88),), 'pitch_deg'), ((WALL, dict(id='f', shape='frame', of='w', lip_m=0)), 'lip_m'), ((dict(id='f', shape='frame'),), 'of'), ((dict(id='f', shape='profile', path=[[0, 0], [1, 0]]),), 'section'), ((WALL, dict(id='f', shape='frame', of='wal')), 'wal')): self.assertIn(word, faults(*pieces), pieces[-1])


class Buildings(Case):
    def test_they_are_sound_and_within_their_budget(self):
        top = {'cottage': 1000, 'ell': 1100, 'tower': 950, 'kiosk': 1500, 'framed': 1500, 'bridge': 550}
        for n, d in ZOO.items():
            with self.subTest(n):
                self.assertEqual(scenery.validate(d), []); i = scenery.assemble(d); self.assertLessEqual(sum(len(z.mesh.T) for z in i.pieces), top[n]); self.assertFalse(scenery.floating(i)); self.assertLessEqual(len(d['materials']), 8)
                for z in i.pieces: self.sound(n + '.' + z.id, z, G.audit(z.mesh)); self.assertTrue(z.role and z.thick_m, z.id); self.assertTrue(z.data['part'], z.id)

    def test_the_roof_hides_whole(self):
        for n in ('cottage', 'ell', 'framed'): i = scenery.assemble(ZOO[n]); m = i.mesh(hide=['roof']); self.assertLess(len(m['T']), len(i.mesh()['T'])); self.assertTrue(all(z.role != 'roof' or z.node for z in i.pieces))


class SeenFromAbove(Case):
    """doors and windows under an eave, and openings that read as holes"""
    def house(self, *more, after=None, **roof):
        d = copy.deepcopy(ZOO['cottage']); L = d['bases']['house']['pieces']; next(p for p in L if p['shape'] == 'roof').update(roof); L += [dict({'material': 'oak/post'}, **p) for p in more]
        if after: d['after'] = after
        self.assertEqual(scenery.validate(d), []); i = scenery.assemble(d); [self.sound(z.id, z, G.audit(z.mesh)) for z in i.pieces if (z.data or {}).get('part') != 'gloom']; return i

    def least(self, i): S = look_checks.seen(i); return min(s for _, _, door, s, _ in S if door), min(s for _, _, door, s, _ in S if not door)

    def test_the_rule(self):
        self.assertAlmostEqual(G.eave_hides(.5, 48), 1.067, 3); self.assertAlmostEqual(G.eave_hides(G.eave_for(.8, 48), 48), .8, 9); self.assertEqual(G.eave_for(-1, 48), 0)

    def test_a_cut_in_the_eave_shows_the_door(self):
        was = self.house(); d, w = self.least(was); self.assertLess(d, look_checks.DOOR); self.assertLess(w, look_checks.WINDOW)
        for t in ('gable', 'hip'):
            i = self.house(clear=['door', 'win'], type=t); d, w = self.least(i); self.assertGreater(d, .95, t); t == 'hip' or self.assertGreater(w, .9, t)
        i = self.house(clear=['door', 'win']); self.assertLess(sum(len(z.mesh.T) for z in i.pieces) - sum(len(z.mesh.T) for z in was.pieces), 60 * 4)
        a, b = (next(z for z in j.pieces if z.id == 'thatch').box() for j in (was, i)); self.assertEqual([round(x, 6) for x in a[0] + a[1]], [round(x, 6) for x in b[0] + b[1]])

    def test_a_small_eave_needs_nothing(self): self.assertGreater(self.least(self.house(eave_m=.1))[0], .95)

    def test_porch_and_shutters(self):
        p = dict(shape='porch', of='shell', opening='door', side_m=.36); i = self.house(dict(p, id='posts', part='frame'), dict(p, id='cap', node='roof', material='thatch', gable='lime'), dict(id='sh', shape='shutters', of='shell', opening='win', material='boards'))
        z = {z.id: z for z in i.pieces}; self.assertEqual((z['posts'].role, z['cap'].role), ('post', 'roof')); self.assertAlmostEqual(z['posts'].box()[1][2], 3.8, 5); self.assertGreater(z['cap'].box()[1][2], 3.8); self.assertGreater(self.least(i)[0], look_checks.DOOR)
        self.assertEqual(len(z['sh'].mesh.T), 4 * 2 * 12); self.assertFalse(scenery.floating(i)); self.assertIn('open_deg', faults(WALL, dict(id='s', shape='shutters', of='w', open_deg=20)))

    def test_whole_panes_fill_the_opening(self):
        d = make(dict(WALL, openings=[{'id': 'win', 'side': 0, 'sill_m': 1, 'size_m': [.9, 1.2]}]), dict(id='g', shape='leaf', of='w', opening='win', material='glass', panes=[2, 3], edges=False, back_m=.08)); d['materials']['glass'] = {'motif': 'window_glass'}; self.assertEqual(scenery.validate(d), []); z = scenery.assemble(d).pieces[-1]
        for k, n in ((0, 2), (1, 3)): V = [p[k] * 4 for p in z.mesh.UV]; self.assertAlmostEqual(max(V) - min(V), n, 5); self.assertAlmostEqual(min(V), round(min(V)), 5)

    def test_gloom(self):
        i = self.house(after={'gloom': {}}); D = [z for z in i.pieces if (z.data or {}).get('part') == 'gloom']; self.assertEqual(len(D), 1); self.assertTrue(all(max(c) < .15 for z in D for c in z.C)); self.assertFalse(any('dark' in z.name and i.nodes[i.node_index(z.node)].hide is False for z in D))
        w = next(z for z in i.pieces if z.id == 'shell'); self.assertLess(min(min(c) for c in w.C), .5); self.assertEqual(max(max(c) for c in w.C), 1.0)
        out = next(o for o in w.data['openings'] if o['id'] == 'door')['out']; z = D[0]; P = z.mesh.P; a, b, c = z.mesh.T[0]; n = G._cross(G._sub(P[b], P[a]), G._sub(P[c], P[a])); self.assertGreater(G._dot(n, out), 0)
        d = copy.deepcopy(ZOO['cottage']); d['after'] = {'gloom': {}}; d['bases']['house']['pieces'] = [p for p in d['bases']['house']['pieces'] if p['shape'] != 'roof']; self.assertFalse([z for z in scenery.assemble(d).pieces if (z.data or {}).get('part') == 'gloom'])


if __name__ == '__main__': unittest.main()

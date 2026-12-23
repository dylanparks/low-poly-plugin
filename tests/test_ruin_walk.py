"""A ruin as a game gets it: a figure walks on the exported colliders alone, stairs that broke say so, materials stay few, no dark card where one looks through. Run: python tests/test_ruin_walk.py"""
import contextlib, functools, glob, io, json, os, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'lib'))
from lowpoly import look_hooks, ruin, scenery, scn_cli, scn_faults, str_build, str_walk  # noqa: E402

SOME = [('stone_castle', 'gate'), ('viking_hall', 'hall'), ('fachwerk', 'house'), ('georgian', 'house'), ('courtyard_medina', 'palace')]


@functools.lru_cache(None)
def made(style, build): return str_build.build({'style': style, 'build': build})
@functools.lru_cache(None)
def fallen(style, build, amount, seed=0): d = made(style, build); return scenery.assemble(scenery.Species(ruin.dress(d, amount) if amount else d), seed)
def quiet(f, *a):
    o, e = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(o), contextlib.redirect_stderr(e): r = f(*a)
    return r, o.getvalue() + e.getvalue()


class Colliders(unittest.TestCase):
    def test_every_open_door_is_open_to_the_colliders(self):
        for s, b in SOME[:4]:
            for a in (.5,):
                i = fallen(s, b, a); S = str_walk.shut(i); W = ruin.ways(i) if S else (); self.assertEqual([(k, t) for n, k, t in S if W[n]['open']], [], (s, b, a))

    def test_a_doorway_is_never_walled_up(self):
        i = fallen('shoin_teahouse', 'house', .4, 1); self.assertEqual(str_walk.shut(i), [])         # the cut ran into its window

    def test_a_door_over_a_door(self):
        for a in (0, .3): self.assertEqual(str_walk.shut(fallen('arts_crafts', 'house', a)), [], a)

    def test_the_walker_finds_a_box_in_the_door(self):
        i = fallen('viking_hall', 'hall', 0); o = ruin.doors(i)[0]; M = str_walk.marks(i); self.assertEqual(str_walk.through(str_walk.Walk(M), o), '')
        box = {'name': 'collide.box', 'piece': 'x', 'at': (o['at'][0], 1.0, o['at'][2]), 'q': scenery.QID, 'size': (o['width_m'] + 1, 2.0, o['width_m'] + 1), 'node': None, 'extras': {}}
        self.assertNotEqual(str_walk.through(str_walk.Walk(M + [box]), o), '')

    def test_rubble_stops_a_figure(self):
        i = fallen('stone_castle', 'gate', .8); H = [z for z in i.pieces if z.id == 'ruin_heap']; M = [m for m in str_walk.marks(i) if m['piece'] == 'ruin_heap']
        self.assertTrue(H); self.assertEqual({m['name'] for m in M}, {'collide.mesh'}); W = str_walk.Walk(M, flood=False); P = H[0].mesh.P; x, y, z = max(P, key=lambda p: p[1])
        tops = [t for k in ((0, 0), (.1, 0), (-.1, 0), (0, .1), (0, -.1)) for _, t in W.col.get(W.cell(x + k[0], z + k[1]), ())]; self.assertAlmostEqual(max(tops), y, delta=.35)

    def test_nobody_stands_on_a_floor_that_fell(self):
        for s, b in (('georgian', 'house'), ('fachwerk', 'house')):
            i = fallen(s, b, .8); T = [t for z in i.pieces for t in ([z.mesh.P[k] for k in t] for t in z.mesh.T)]; bad = 0
            for m in str_walk.marks(i):
                if m['name'] != 'walk' and not (m['name'] == 'collide.mesh' and m['extras'].get('walk')): continue
                W = str_walk.Walk([m], flood=False)
                for (a, c), L in list(W.col.items())[::11]:
                    x, z = (a + .5) * W.c, (c + .5) * W.c
                    for _, y in L: bad += not any(min(p[0] for p in t) - .15 <= x <= max(p[0] for p in t) + .15 and min(p[2] for p in t) - .15 <= z <= max(p[2] for p in t) + .15 and min(p[1] for p in t) - .3 <= y <= max(p[1] for p in t) + .3 for t in T)
            self.assertEqual(bad, 0, (s, b))

    def test_walls_keep_their_own_thickness(self):
        for a in (.2, .5):
            i = fallen('stone_castle', 'gate', a); thin = {z.id: z.data['W']['T'] for z in i.pieces if z.role == 'wall' and isinstance(z.data, dict) and z.data.get('part') == 'wall' and z.data.get('W')}; n = 0
            for m in i.marks():
                if m['name'] == 'collide.box' and m['piece'] in thin: n += 1; self.assertAlmostEqual(m['size'][2], thin[m['piece']], delta=.02)
            self.assertGreater(n, 4)


class Stairs(unittest.TestCase):
    def setUp(self):
        if not made('georgian', 'house').get('stairs'): self.skipTest('the builder tells no stairs yet')

    def test_broken_ways_are_not_climbable(self):
        self.assertEqual(ruin.broken_ways(fallen('georgian', 'house', 0)), []); self.assertEqual(ruin.broken_ways(fallen('georgian', 'house', .1)), [])
        self.assertEqual(sorted(ruin.broken_ways(fallen('georgian', 'house', .9))), sorted(made('georgian', 'house')['stairs']))

    def test_the_file_and_each_variant_say_so(self):
        with tempfile.TemporaryDirectory() as t:
            a, b, e = (os.path.join(t, x) for x in ('a.json', 'b.json', 'e'))
            with open(a, 'w', encoding='utf-8') as f: json.dump(made('georgian', 'house'), f)
            self.assertEqual(quiet(ruin.main, [a, b, '--amount', '.8'])[0], 0)
            with open(b, encoding='utf-8') as f: self.assertIn(False, [w['climbable'] for w in json.load(f)['stairs'].values()])
            quiet(scn_cli.export, b, e, 1); side = json.load(open(glob.glob(os.path.join(e, '*.scn.json'))[0], encoding='utf-8')); gone = side['variants'][0]['broken_ways']; self.assertTrue(gone)
            self.assertTrue(all(side['stairs'][n]['climbable'] is False for n in gone)); self.assertIn('collide.mesh', {m['name'] for m in side['bases'][0]['marks']})
            self.assertFalse(scenery.Species(made('georgian', 'house')).varies)     # a sound building rolls nothing: one file, not six alike


class Looks(unittest.TestCase):
    def test_few_materials(self):
        for s, b in SOME[::2] + SOME[3:4]:
            d = made(s, b)
            for a in (.3, .9): r = scenery.resolve(ruin.dress(d, a))[0]; self.assertLessEqual(len(r['materials']) + bool((r.get('textures') or {}).get('regions')), 8, (s, b, a))

    def test_no_cards_where_one_looks_through(self):
        i = fallen('stone_castle', 'gate', 0); G = [(z, k) for z in look_hooks.walls(i) for k in look_hooks.passages(i, z, look_hooks._shut(i, z))]; self.assertTrue(G); W = G[0][0].data['W']
        o = W['sides'][G[0][1][0]]['openings'][G[0][1][1]]; self.assertIn('gate', o['id']); D = next(d for d in ruin.doors(i) if d['id'].endswith(o['id'])); n = D['out']
        for z in i.pieces:                                       # nothing black stands across the way
            if isinstance(z.data, dict) and z.data.get('part') == 'gloom': self.assertFalse(any(abs((sum(z.mesh.P[k][0] for k in t) / 3 - D['at'][0]) * n[2] - (sum(z.mesh.P[k][2] for k in t) / 3 - D['at'][2]) * n[0]) < .3 and sum(z.mesh.P[k][1] for k in t) / 3 < D['height_m'] for t in z.mesh.T), z.id)

    def test_no_backs_in_a_small_ruin(self):
        for s, b in (('viking_hall', 'hall'), ('wattle_cottage', 'cottage'), ('japanese_castle', 'turret')):
            sound = max([v for v, _ in scn_faults.see_through(fallen(s, b, 0))] or [0])
            for a in (.3, .5): self.assertLessEqual(max([v for v, _ in scn_faults.see_through(fallen(s, b, a))] or [0]), max(.001, sound), (s, b, a))


class Command(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); self.addCleanup(self.t.cleanup); self.f = os.path.join(self.t.name, 'a.json')
        with open(self.f, 'w', encoding='utf-8') as f: json.dump(made('viking_hall', 'hall'), f)

    def test_wrong_input_is_told(self):
        o = os.path.join(self.t.name, 'o.json'); bad = os.path.join(self.t.name, 'bad.json')
        with open(bad, 'w') as f: f.write('{')
        for a, word in ((['--amount', 'much'], 'a number'), (['--amount', 'nan'], 'a number'), (['--amount', '5'], '0 to 1'), (['--amount', '.3', '--preset', 'old'], 'give one'), (['--spread', '9'], '0 to 0.4'), (['--seed', '1.5'], 'whole'), (['--biome', 'mars'], 'mars'), (['--preset', 'x'], 'have'), (['--sides', 'x'], 'one of'), (['--amont', '1'], 'amount')):
            r, t = quiet(ruin.main, [self.f, o] + a); self.assertIn(r, (1, 2), a); self.assertIn(word, t); self.assertFalse(os.path.exists(o), a)
        for f in (bad, os.path.join(self.t.name, 'none.json')): self.assertEqual(quiet(ruin.main, [f, o])[0], 1)

    def test_a_scene_keeps_its_sound_buildings(self):
        s = os.path.join(self.t.name, 'scene.json')
        with open(s, 'w', encoding='utf-8') as f: json.dump({'scene_version': 1, 'name': 'Test', 'things': [{'id': 'a', 'species': 'a.json', 'at': [0, 0]}]}, f)
        was = open(self.f, 'rb').read(); r, t = quiet(ruin.main, [s, self.t.name, '--amount', '.5']); self.assertEqual(r, 1); self.assertIn('itself', t); self.assertEqual(open(self.f, 'rb').read(), was)
        r, t = quiet(ruin.main, [s, os.path.join(self.t.name, 'r'), '--amount', '.5']); self.assertEqual(r, 0, t); self.assertIn('1 dressed', t); self.assertEqual(open(self.f, 'rb').read(), was)


if __name__ == '__main__': unittest.main()

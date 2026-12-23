"""The composer: requests, solver, locks, additions, events, shopping, export, pictures, command line. python tests/test_compose.py"""
import json, math, os, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__)); LIB = os.path.join(HERE, '..', 'lib'); sys.path.insert(0, LIB)
from lowpoly import compose as C, compose_checks as K, compose_cli, compose_solve as V, fx, obj_furniture, scenery  # noqa: E402

CLI = os.path.join(LIB, 'lowpoly', 'cli.py'); KEPT = {}


def ask(place, size, **k): return C.request(dict({'compose_version': 1, 'place': place, 'space': {'size_m': size}}, **k))
def solved(place, size, seed=1):
    if (place, tuple(size), seed) not in KEPT: KEPT[place, tuple(size), seed] = V.solve(ask(place, size), seed, compose_cli.judge)
    return json.loads(json.dumps(C.public(KEPT[place, tuple(size), seed])))
def bare(L): return {k: v for k, v in C.public(L).items() if k != 'stats'}
def room(W, D, pieces, **k): return C.request(dict({'compose_version': 1, 'name': 't', 'setting': 'indoor', 'space': {'size_m': [W, D], 'doors': [{'id': 'main', 'wall': 'S', 'at_m': W * .7, 'width_m': 1.0, 'main': True}]}, 'pieces': pieces}, **k))


class Data(unittest.TestCase):
    def test_cards_name_what_exists(self):
        R, S = C.classes(), C.sets()
        for n in C.places():
            c = C.card(n); self.assertEqual(c['id'], n)
            for p in c['pieces']:
                self.assertIn(p['role'], R, n); self.assertTrue(p['why'], n)
                for w in p['with']: self.assertIn(w['role'], R, n)
            for f in c['fill'] + c.get('hung', []): self.assertIn(f['role'], R, n)
            for t in c['surface_sets']: self.assertIn(t['set'], S, n); self.assertIn(t['on'], R, n)

    def test_words_find_a_place(self):
        self.assertEqual(C.find('pub')[0], 'tavern'); self.assertEqual(C.find('castle kitchen')[0], 'kitchen_great')

    def test_a_bad_request_says_everything_at_once(self):
        with self.assertRaises(C.ComposeError) as e: C.request({'compose_version': 1, 'setting': 'indoor', 'space': {'size_m': [5, 4]}, 'pieces': [{'role': 'chiar'}, {'role': 'table', 'relations': {'nearby': 1}}]})
        self.assertEqual(len(e.exception.faults), 2); self.assertIn('chair', e.exception.faults[0])


class Solve(unittest.TestCase):
    def test_places_are_sound(self):
        """of every kind of order: free, rows, bays, axis, grid, mirror, paths; the small dining room and barracks that used to fail; one very large place"""
        for p, s in (('tavern', [7, 5]), ('dining_room', [2.7, 3.7]), ('barracks', [5.2, 3.8]), ('schoolroom', [5.2, 3.8]), ('chapel', [6.9, 9.2]), ('orchard', [23, 17]), ('formal_garden', [17, 23]), ('kitchen_great', [8.7, 6.5]), ('landscape_park', [90, 67])):
            with self.subTest(p): L = solved(p, s); self.assertEqual(L['stats']['faults'], []); self.assertTrue(K.check(L)['ok'])

    def test_same_seed_same_layout(self):
        A = V.solve(ask('cottage', [5.1, 3.8]), 7); B = V.solve(ask('cottage', [5.1, 3.8]), 7); self.assertEqual(bare(A), bare(B)); self.assertNotEqual(bare(A)['items'], bare(V.solve(ask('cottage', [5.1, 3.8]), 8))['items'])

    def test_several_differ(self):
        L = V.several(ask('tavern', [7, 5]), 1, 2); self.assertEqual(len(L), 2); self.assertTrue(V.differ(*L))

    def test_no_trap_between_tables(self):
        r = room(6, 5, [{'id': 'a', 'role': 'table'}, {'id': 'b', 'role': 'table'}, {'id': 'c', 'role': 'cupboard'}])
        for seed in range(4):
            B = [V.aabb(V.item_box(i)) for i in V.solve(r, seed)['items'] if i['on'] is None]
            for i, a in enumerate(B):
                for b in B[i + 1:]: g = V.gap(a, b); self.assertFalse(.1 < g < .5, (seed, g))

    def test_too_much_is_given_up_aloud(self):
        L = V.solve(room(3, 2.6, [{'id': 't', 'role': 'table', 'with': [{'relation': 'around', 'role': 'chair', 'count': 6}]}] + [{'id': 's%d' % i, 'role': 'cupboard', 'strength': 'like'} for i in range(4)]), 1); self.assertTrue(L['gave_up']); self.assertIn('t', [i['id'] for i in L['items']])

    def test_audit_sees_mistakes(self):
        L = solved('tavern', [7, 5]); F = [i for i in L['items'] if i['on'] is None and not i['mount'] and i['id'] == i['group']]
        def broken(f): X = json.loads(json.dumps(L)); f(X, {i['id']: i for i in X['items']}); return ' '.join(V.audit(X))
        self.assertIn('stands in', broken(lambda X, by: by[F[0]['id']].update(at=by[F[1]['id']]['at']))); self.assertIn('outside', broken(lambda X, by: by[F[0]['id']].update(at=[-1, 0, 1])))
        d = L['space']['doors'][0]; self.assertIn('blocks the door', broken(lambda X, by: by[F[0]['id']].update(at=[d['at'][0], 0, d['at'][1] - .5]))); top = next(i for i in L['items'] if i['on']); self.assertIn('floats', broken(lambda X, by: by[top['id']]['at'].__setitem__(1, 3.0)))

    def test_hung_things(self):
        L = solved('kitchen_great', [8.7, 6.5]); H = [i for i in L['items'] if i['mount']]; self.assertTrue(H)
        for i in H:
            if i['mount'] == 'ceiling': self.assertAlmostEqual(i['at'][1] + i['size'][2], L['space']['height_m'], 2)
            else: x, z = i['at'][0], i['at'][2]; W, D = L['space']['size_m']; self.assertLess(min(x, z, W - x, D - z), .5)

    def test_shelves_carry_on_their_boards(self):
        L = solved('library', [8.1, 6]); by = {i['id']: i for i in L['items']}; T = [i for i in L['items'] if i['on'] and by[i['on']]['role'] == 'book_case_bay']; self.assertTrue(T); self.assertGreater(len({i['at'][1] for i in T}), 2)
        for i in T: self.assertLess(min(abs(i['at'][1] - y) for y in by[i['on']]['surface_m']), .012)

    def test_ground(self):
        """a slope with a pond: everything stands on the ground, and nothing in the water"""
        n = 25; H = [[round(.08 * j * .5, 3) for i in range(n)] for j in range(n)]; N = [[int(4 <= i <= 9 and 4 <= j <= 9) for i in range(n)] for j in range(n)]
        r = C.request({'compose_version': 1, 'place': 'travellers_camp', 'space': {'size_m': [12, 12], 'ground': {'source': None, 'cell_m': .5, 'height_m': H, 'no_walk': N}}}); L = V.solve(r, 1, compose_cli.judge); self.assertEqual(L['stats']['faults'], [])
        for i in L['items']:
            if i['on'] is None: self.assertAlmostEqual(i['at'][1], .08 * i['at'][2], 1); x, z = i['at'][0], i['at'][2]; self.assertFalse(2 < x < 4.5 and 2 < z < 4.5, i['id'])


class Change(unittest.TestCase):
    def test_lock_holds_to_the_millimetre(self):
        for p, s in (('tavern', [7, 5]), ('barracks', [8, 6])):
            L = solved(p, s); g = next(i['id'] for i in L['items'] if i['on'] is None and not i['mount']); C.lock(L, [g]); old = [i for i in L['items'] if i['lock']]; self.assertTrue(old); N = V.again(L, 9, compose_cli.judge); by = {i['id']: i for i in N['items']}
            self.assertEqual([by[i['id']] for i in old], old); self.assertEqual(N['stats']['faults'], []); self.assertTrue(K.check(N, None, L)['ok']); self.assertEqual(len(by), len(N['items'])); C.lock(N, [g], False); self.assertFalse(any(i['lock'] for i in N['items']))

    def test_add(self):
        L = solved('tavern', [7, 5]); N = V.add(L, 'cupboard', 1, compose_cli.judge); self.assertEqual(N['stats']['faults'], []); self.assertEqual(sum(i['role'] == 'cupboard' for i in N['items']), sum(i['role'] == 'cupboard' for i in L['items']) + 1)
        a = {i['id']: i['at'] for i in L['items']}; b = {i['id']: i for i in N['items']}; moved = {b[k]['group'] for k in a if k in b and b[k]['on'] is None and b[k]['at'] != a[k]}; self.assertEqual(moved - set(N['stats']['moved']), set())
        with self.assertRaises(C.ComposeError): V.add(L, 'cupbord')

    def test_events_keep_the_ways_open(self):
        L = solved('tavern', [7, 5])
        for e in ('fled', 'fight', 'fire', 'looted', 'moved_out', 'feast', 'open'):
            with self.subTest(e): N = V.disturb(L, e, seed=2, judge=compose_cli.judge); self.assertEqual(N['stats']['faults'], []); self.assertEqual(N['state']['event'], None if e == 'open' else e); self.assertNotEqual(N['items'], L['items'])
        N = V.disturb(L, 'fight', seed=2); self.assertTrue([i for i in N['items'] if i.get('tip')])
        for i in N['items']:
            if i.get('tip') == 'back': o = next(j for j in L['items'] if j['id'] == i['id']); self.assertEqual(i['size'], [o['size'][0], o['size'][2], o['size'][1]])


class Out(unittest.TestCase):
    def test_a_shopping_line_makes_the_thing(self):
        L = solved('tavern', [7, 5]); S = C.shop(L); self.assertTrue(S); self.assertEqual(sum(l['count'] for l in S), sum(not i['asset'] for i in L['items']))
        for l in S:
            if l['make']: d = l['make'].get('species') or obj_furniture.furnish(l['make']['request']); self.assertEqual(scenery.validate(d), [], l['name'])
            else: self.assertIn('For the', l['brief'])

    def test_the_round_trip_uses_the_models(self):
        with tempfile.TemporaryDirectory() as t:
            L = solved('tavern', [7, 5]); C.make(C.shop(L), t); N = V.solve(dict(ask('tavern', [7, 5]), assets=[t]), 1); have = [i for i in N['items'] if i['asset']]; self.assertGreater(len(have), .8 * len(N['items'])); self.assertLess(len(C.shop(N)), 4)
            E = C.export(N); self.assertEqual(len(E['things']), len(N['items'])); self.assertTrue(all(x['asset'] for x in E['things'] if x['role'] not in E['missing']))

    def test_export_is_not_mirrored(self):
        """an L-shaped model: its long arm must point where the item is turned to"""
        d = {'scn_version': 1, 'name': 'ell', 'kind': 'prop', 'materials': {'m': {'motif': 'iron', 'tile_m': 1.0}}, 'bases': {'main': {'pieces': [{'id': 'a', 'shape': 'box', 'material': 'm', 'size_m': [.2, .2, 1.0], 'at': [0, 0, .5]}, {'id': 'b', 'shape': 'box', 'material': 'm', 'size_m': [.6, .2, .2], 'at': [.4, 0, .1]}]}}}
        e = C.Entry('crate', 'ell', d)
        for turn, arm in ((0, (0, 1)), (90, (1, 0)), (180, (0, -1)), (270, (-1, 0))):
            i = {'at': [3, 0, 2], 'turn': turn, 'size': e.size, 'scale': 1, 'mount': None}; p, q = C.pose(i, e); P = [fx._add(p, fx.qrot(q, v)) for v in ((0, 0, 1), (.7, 0, .1))]; a = (P[0][0] - p[0], P[0][2] - p[2]); self.assertAlmostEqual(a[0], arm[0], 5); self.assertAlmostEqual(a[1], arm[1], 5)
            B = [fx._add(p, fx.qrot(q, (x, y, z))) for x in (e.lo[0], e.hi[0]) for y in (0,) for z in (e.lo[2], e.hi[2])]; self.assertAlmostEqual((min(b[0] for b in B) + max(b[0] for b in B)) / 2, 3, 5); self.assertAlmostEqual((min(b[2] for b in B) + max(b[2] for b in B)) / 2, 2, 5)

    def test_export_origin_and_parents(self):
        L = solved('tavern', [7, 5]); L['space']['origin'] = {'at': [10, 1, 20], 'turn': 90}; E = {x['id']: x for x in C.export(L)['things']}
        for i in L['items']:
            x, z = V.rot(i['at'][0], i['at'][2], 90); e = E[i['id']]; self.assertEqual(e['parent'], i['on']); self.assertAlmostEqual(e['yaw'], (i['turn'] + 90) % 360, 1); self.assertLess(math.dist(e['position'], (10 + x, 1 + i['at'][1], 20 + z)), .7)

    def test_command_line(self):
        with tempfile.TemporaryDirectory() as t:
            def lp(*a, code=0): r = subprocess.run([sys.executable, CLI, 'compose', *a], capture_output=True, text=True, encoding='utf-8', cwd=t); self.assertEqual(r.returncode, code, r.stdout + r.stderr); return r.stdout + r.stderr
            self.assertIn('tavern', lp('places', 'pub')); lp('draft', 'study', 'a.place.json', '--size', '3.4x2.6'); self.assertIn('wrote', lp('solve', 'a.place.json')); lp('lock', 'a.layout.json', 'desk'); lp('again', 'a.layout.json', '--out', 'b.layout.json'); lp('disturb', 'a.layout.json', 'fled'); self.assertIn('sound', lp('check', 'a.layout.json', '--before', 'a.layout.json'))
            lp('shop', 'a.layout.json', '--make', 'm'); lp('export', 'a.layout.json', 'a.json'); lp('sheet', 'a.layout.json', '--size', '240'); self.assertTrue(os.path.isfile(os.path.join(t, 'a.png'))); self.assertTrue(os.path.isfile(os.path.join(t, 'a.fled.layout.json')))
            self.assertIn('no item', lp('lock', 'a.layout.json', 'dsk', code=2)); self.assertIn('does not take', lp('solve', 'a.place.json', '--sede', '3', code=2)); self.assertIn('unknown command', lp('resolve', code=2)); self.assertIn('lp compose add', lp('add', '--help'))


if __name__ == '__main__': unittest.main()

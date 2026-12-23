"""Rooms of buildings on any floor, and what the composer says to wrong input. python tests/test_compose_rooms.py"""
import json, math, os, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'lib'))
from lowpoly import compose as C, compose_checks, compose_cli, compose_solve as V, str_build  # noqa: E402


def quiet(*a):
    import contextlib, io
    o = io.StringIO()
    with contextlib.redirect_stdout(o), contextlib.redirect_stderr(o): c = compose_cli.main(list(a))
    return c, o.getvalue()


def ask(**k): return dict({'compose_version': 1, 'name': 't', 'setting': 'indoor', 'space': {'size_m': [5, 4]}, 'pieces': [{'role': 'table'}]}, **k)


class House(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(); cls.d = cls.tmp.name; cls.p = os.path.join(cls.d, 'house.json')
        with open(cls.p, 'w', encoding='utf-8') as f: json.dump(str_build.kit({'style': 'georgian', 'build': 'house', 'storeys': 2, 'seed': 3, 'name': 'Two Floors'}, cls.d).d, f)

    @classmethod
    def tearDownClass(cls): cls.tmp.cleanup()

    def solve(self, place, storey): return V.solve(C.request({'compose_version': 1, 'place': place, 'space': {'from': self.p, 'storey': storey}}), 1, compose_cli.judge)

    def test_a_room_ends_under_the_floor_above(self):
        with open(self.p, encoding='utf-8') as f: S = json.load(f)['storeys']
        a = C.from_building(self.p); up = S['1']['floor_m'] - S['0']['floor_m']; self.assertLess(a['height_m'], up); self.assertGreater(a['height_m'], up - .6); b = C.from_building(self.p, storey=1); self.assertLess(b['height_m'], 4); self.assertAlmostEqual(b['origin']['at'][1] - a['origin']['at'][1], up, delta=.1)
        with self.assertRaises(C.ComposeError) as e: C.from_building(self.p, storey=7)
        self.assertIn('there are 0', str(e.exception))

    def test_both_floors_and_free_stairs(self):
        for place, n, end in (('living_room', 0, 'foot'), ('bedroom', 1, 'head')):
            L = self.solve(place, n); self.assertEqual(L['stats']['faults'], [], place); self.assertTrue(compose_checks.check(C.public(L))['ok']); w = next(d for d in L['space']['doors'] if d.get('stair') == end); self.assertEqual(w['main'], n == 1); zone = V.Room.landing(w)
            stairs = [(b['rect'][0] + b['rect'][2] / 2, b['rect'][1] + b['rect'][3] / 2, b['rect'][2] / 2, b['rect'][3] / 2, 0) for b in L['space']['solid'] if b.get('open')]; self.assertTrue(stairs)
            for i in L['items']:
                if i['on'] is None and not i['mount'] and not V.FLAT & C.tags(i['role']):
                    for z in [zone] + stairs: self.assertLess(V.depth(V.item_box(i), z), .06, '%s: %s' % (place, i['id']))
            self.assertEqual('upper' in C.overhead(L), n == 0)

    def test_a_size_given_beside_a_building(self):
        W, D = C.from_building(self.p)['size_m']; self.assertEqual(C.request({'compose_version': 1, 'place': 'study', 'space': {'from': self.p, 'size_m': [W, D]}})['space']['size_m'], [W, D])
        with self.assertRaises(C.ComposeError): C.request({'compose_version': 1, 'place': 'study', 'space': {'from': self.p, 'size_m': [3, 3]}})

    def test_a_draft_keeps_its_storey(self):
        p = os.path.join(self.d, 'up.place.json'); c, said = quiet('draft', 'bedroom', p, '--from', self.p, '--storey', '1'); self.assertEqual(c, 0, said); self.assertEqual(C.read(p)['space'], {'from': 'house.json', 'storey': 1})


class Halls(unittest.TestCase):
    def room(self, style, use, **k):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, 'h.json')
            with open(p, 'w', encoding='utf-8') as f: json.dump(str_build.kit(dict({'style': style, 'build': use, 'seed': 1, 'name': 'Hall'}, **k), d).d, f)
            return C.from_building(p)

    def test_the_hall_and_not_its_colonnade(self): r = self.room('neoclassical', 'hall'); self.assertLess(max(r['size_m']), 12); self.assertEqual([b for b in r['solid'] if max(b['rect'][2:]) > 5], []); self.assertGreater(r['height_m'], 4)
    def test_an_apse_is_no_door(self): r = self.room('romanesque', 'chapel'); self.assertEqual([d['wall'] for d in r['doors']], ['S'])
    def test_nave_and_aisles_are_one_room(self): r = self.room('gothic', 'hall'); self.assertGreater(r['size_m'][0], 9); self.assertEqual(len(r['low']), 2); self.assertGreaterEqual(len(r['solid']), 6)


class Words(unittest.TestCase):
    def refused(self, r, *words):
        with self.assertRaises(C.ComposeError) as e: C.request(r)
        for w in words: self.assertIn(w, str(e.exception))

    def test_wrong_kinds_are_told_not_thrown(self):
        for v in ([5], '7x5', ['a', 'b'], [5, float('nan')]): self.refused(ask(space={'size_m': v}), 'space.size_m')
        for k, v in (('strength', 'maybe'), ('size', [1]), ('size', 'big'), ('size', [0, 0, 0]), ('size', [-1, 1, 1]), ('at', 'x'), ('at', [1]), ('turn', 'N'), ('asset', 'nope'), ('colour', 'red')): self.refused(ask(pieces=[{'role': 'table', k: v}]), k)
        for k, v, w in (('pieces', ['table'], 'pieces[0]'), ('state', {'use': 'x'}, 'state.use'), ('limits', {'lane_m': 'wide'}, 'lane_m'), ('limits', {'lanes': 1}, 'lanes'), ('fill', [{'role': 'basket', 'count': 'x'}], 'count'), ('density', 'huge', 'density'), ('space', {'size_m': [5, 4], 'solid': [{}]}, 'rect')): self.refused(ask(**{k: v}), w)
        self.refused({'compose_version': 1, 'place': 'living_room', 'space': {'size_m': [400, 300]}}, 'too much'); self.refused([1], 'object')

    def test_null_is_as_good_as_left_out(self):
        q = C.request(ask(pieces=[{'role': 'table', 'relations': None, 'strength': None, 'with': [{'relation': 'ranks', 'role': 'bench'}]}])); self.assertEqual((q['pieces'][0]['strength'], q['pieces'][0]['with'][0]['count']), ('must', 1))

    def test_an_unknown_style_is_told(self): self.assertIn('elven', ' '.join(C.request(ask(style='elvn'))['_notes']))

    def test_a_size_no_thing_has_is_a_grey_box(self):
        for role in ('side_table', 'chest', 'shelf'): C.Catalogue((), 'alehouse').look(role, [.01, .01, .5])

    def test_a_card_is_the_readers_own(self):
        a = json.dumps(C.card('living_room')); d = C.draft('living_room', [6, 5]); [p['relations'].update(near={'role': 'x'}) for p in d['pieces']]; C.card('living_room')['pieces'].clear(); self.assertEqual(json.dumps(C.card('living_room')), a)

    def test_a_layout_says_what_it_lacks(self):
        L = C.public(V.solve(C.request({'compose_version': 1, 'place': 'study', 'space': {'size_m': [4, 3]}}), 1, compose_cli.judge)); self.assertEqual(C.lacks(L), [])
        with tempfile.TemporaryDirectory() as d:
            for k in ('limits', 'request', 'stats'): p = os.path.join(d, k + '.json'); C.write(p, {a: b for a, b in L.items() if a != k}); c, said = quiet('check', p); self.assertEqual(c, 2); self.assertIn(k, said)
            M = json.loads(json.dumps(L)); M['items'][0]['tip'] = 'nope'; del M['items'][1]['group']; p = os.path.join(d, 'm.json'); C.write(p, M); c, said = quiet('export', p, os.path.join(d, 'e.json')); self.assertEqual(c, 2); self.assertIn('group', said); self.assertIn('nope', said)
            p = os.path.join(d, 'l.json'); C.write(p, [1]); self.assertEqual([quiet(c, p)[0] for c in ('check', 'shop', 'solve')], [2, 2, 2]); self.assertEqual(quiet('draft', 'study', '--size', 'infx4')[0], 2)

    def test_a_fire_leaves_the_locked_alone(self):
        L = V.solve(C.request({'compose_version': 1, 'place': 'tavern', 'space': {'size_m': [7, 5]}}), 1, compose_cli.judge); C.lock(L, [i['id'] for i in L['items']]); was = json.dumps(L['items'], sort_keys=True); keep = {i['id']: i for i in json.loads(was)}
        for seed in range(1, 6):
            for i in V.disturb(json.loads(json.dumps(L)), 'fire', seed=seed)['items']:
                if i['id'] in keep: self.assertEqual(i, keep[i['id']])
        V.disturb(dict(C.public(L), items=[]), 'fire')

    def test_nothing_hangs_over_an_aisle(self):
        q = C.request({'compose_version': 1, 'place': 'tavern', 'space': {'size_m': [12, 8], 'height_m': 7}}); q['space']['low'] = [[0, 0, 2, 8], [10, 0, 2, 8]]; L = V.solve(q, 1); up = [i for i in L['items'] if i['mount'] == 'ceiling']; self.assertTrue(up)
        for i in up: a = V.aabb(V.item_box(i)); self.assertTrue(a[0] >= 1.95 and a[2] <= 10.05, i['id'])


class Asked(unittest.TestCase):
    """words of a request that did nothing, or less than they said"""
    ROOM = {'compose_version': 1, 'space': {'size_m': [10, 8]}, 'place': 'barracks'}

    def solved(self, pieces): return V.solve(C.request(dict(self.ROOM, pieces=pieces), '.'), 1)

    def test_a_count_makes_as_many_pieces(self):
        L = self.solved([{'role': 'bed', 'id': 'b', 'count': 4}]); self.assertEqual(sorted(i['id'] for i in L['items'] if i['role'] == 'bed'), ['b', 'b2', 'b3', 'b4'])
        with self.assertRaisesRegex(C.ComposeError, 'one place'): C.request(dict(self.ROOM, pieces=[{'role': 'bed', 'at': [2, 2], 'count': 2}]), '.')

    def test_a_grid_indoors_holds_its_beds(self):
        L = self.solved([{'role': 'bed', 'count': 6, 'relations': {'grid': True}}]); self.assertEqual(sum(i['role'] == 'bed' for i in L['items']), 6); self.assertFalse(L['stats']['faults'])

    def test_a_stair_beside_the_houses_own_fire_is_no_fault_of_the_things(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, 'h.json')
            with open(p, 'w', encoding='utf-8') as f: json.dump(str_build.build({'style': 'jettied_town_house', 'storeys': 2, 'seed': 3}), f)
            S = {'from': p}; L = V.solve(C.request(C.draft('cottage', space=dict(C.inside(S), **S)), tmp), 1); self.assertEqual(L['stats']['faults'], []); self.assertGreater(len(L['items']), 20)

    def test_a_stall_is_whole_in_every_size(self):
        from lowpoly import scenery, scn_faults, str_support
        for size in ([2.0, 1.0, 2.2], [2.6, 1.5, 2.4], [3.5, 2.0, 2.6]):
            i = scenery.assemble(scenery.Species(C.recipe('stall', size, 'tavern_1300', 'stall')), 0); self.assertEqual((scn_faults.see_through(i), scn_faults.zfights(i), scenery.floating(i)), ([], [], []), size); self.assertNotEqual(str_support.judge(i).verdict, 'impossible')

    def test_a_colour_for_nothing_is_refused(self):
        with self.assertRaisesRegex(C.ComposeError, 'it has '): C.request(dict(self.ROOM, pieces=[{'role': 'bed', 'tint': {'nope': '#aabbcc'}}]), '.')

    def test_a_door_behind_fallen_stone_is_nobodys_fault(self):
        door = lambda i, x, z, t, **k: dict({'id': i, 'wall': None, 'at': [x, z], 'turn': t, 'width_m': 1.3, 'landing_m': 1.5, 'main': False}, **k)
        y = {'rect': [0, 0, 20, 16], 'doors': [door('gate', 10, 16, 180, main=True, wall='S', at_m=10, width_m=3.0), door('tower_1', 1, 1, 45), door('tower_2', 19, 1, 315)], 'solid': [{'id': 'heap_1', 'rect': [14, 0, .8, 7], 'turn': 0, 'height_m': .8}, {'id': 'heap_2', 'rect': [14, 6, 6, .8], 'turn': 0, 'height_m': .8}]}
        self.assertEqual(C._shut(y), ['tower_2']); y['solid'][1]['rect'][2] = 3; self.assertEqual(C._shut(y), [])                # a gap of 3 m is a way
        y['solid'] = [dict(b, id='shed%d' % k, rect=r) for k, (b, r) in enumerate(zip(y['solid'], ([14, 0, .8, 7], [14, 6, 6, .8])))]; self.assertEqual(C._shut(y), [])          # what was built there is still judged

    def test_every_style_lp_furnish_has_is_one_here(self):
        for said, means in (('warm_retro', 'larkwood'), ('american_midcentury', 'american_midcentury'), ('courtyard_medina', 'alehouse')):
            self.assertEqual(C.Catalogue((), said).style, means); self.assertEqual(C._known_style(said) == [], said != 'courtyard_medina')
        self.assertNotEqual(C.recipe('stall', [2.6, 1.5, 2.4], 'american_midcentury', 's')['materials'], C.recipe('stall', [2.6, 1.5, 2.4], 'larkwood', 's')['materials'])

    def test_a_court_with_water_gets_no_second_basin(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, 'h.json')
            with open(p, 'w', encoding='utf-8') as f: json.dump(str_build.build({'style': 'courtyard_medina', 'build': 'house'}), f)
            S = {'from': p}; q = C.draft('courtyard', space=dict(C.inside(S), **S)); self.assertNotIn('basin', [x['role'] for x in q['pieces']]); self.assertGreater(len(q['pieces']), 5)
            L = V.solve(q, 1, compose_cli.judge); self.assertEqual(L['stats']['faults'], []); self.assertGreater(len(L['items']), 8)               # a tree with no room goes, and is told


if __name__== '__main__': unittest.main()

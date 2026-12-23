"""Buildings from styles, mixes and sites (str_styles, str_build, str_forms, str_mix, str_site, str_cli): the data is whole, what is called built stands, what can't stand is refused with its reason."""
import contextlib, io, json, os, random, sys, tempfile, unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
from lowpoly import scenery, str_build as B, str_cli, str_forms, str_mix as M, str_site, str_styles as A, str_support  # noqa: E402,F401


def judged(d): return str_support.judge(scenery.assemble(scenery.Species(d), 0)).verdict


class Data(unittest.TestCase):
    def test_every_style_has_facts_a_recipe_and_a_grade(self):
        S = A.styles(); self.assertEqual(len(S), 134)
        for i in S:
            s = A.get(i); self.assertIn(s.grade, A.GRADES)
            if s.grade != 'built': self.assertTrue(s.lacks, '%s: says %s, and not what is missing' % (i, s.grade))
            if s.grade == 'none': continue
            for r in B.JOB_OF: k, _, m = s.look(r).rpartition(':'); self.assertIn(m, A.looks()['materials'], '%s %s' % (i, r)); self.assertTrue(not k or k in A.looks()['kinds'])
            for u, v in s.p('uses', {'house': {}}).items(): self.assertIn(v.get('form') or s.p('form', 'house'), B.FORMS, '%s %s' % (i, u))
        self.assertGreaterEqual(sum(A.get(i).grade == 'built' for i in S), 60)

    def test_names(self):
        self.assertEqual(A.get('norse longhouse').id, 'viking_hall'); self.assertIn('ottoman', A.find('turkish'))
        with self.assertRaisesRegex(A.StyleError, 'no .*lp build --styles'): A.get('no such style')


class Builds(unittest.TestCase):
    def test_built_styles_stand(self):
        for q in ({'style': 'wattle_cottage'}, {'style': 'jettied_town_house', 'storeys': 4, 'seed': 2}, {'style': 'viking_hall', 'build': 'hall'}, {'style': 'stone_castle', 'build': 'wall'}, {'style': 'stone_castle', 'build': 'gate'}, {'style': 'romanesque', 'build': 'chapel'},
                  {'style': 'mediterranean_farm'}, {'style': 'shoin_teahouse', 'build': 'teahouse'}, {'style': 'pueblo'}, {'style': 'mid_century'}, {'style': 'dwarven', 'build': 'forge'}, {'style': 'orc_goblin'}, {'style': 'mughal', 'build': 'pavilion'}, {'style': 'nordic_turf'}):
            with self.subTest(**q): d = B.build(q); self.assertEqual(scenery.validate(d), []); self.assertLessEqual(len(d['materials']), 8); self.assertNotEqual(judged(d), 'impossible')

    def test_other_seeds_and_sizes_stand_too(self):
        for style, use, seed, size in (('jettied_town_house', 'house', 2, 's'), ('jettied_town_house', 'house', 6, 'l'), ('inn_1300', 'inn', 5, 's'), ('courtyard_medina', 'palace', 2, 's'), ('newar', 'tower', 7, 'm'), ('elven', 'library', 3, 'm'),
                                       ('frontier_town', 'shop', 2, 's'), ('huizhou', 'house', 4, 'l'), ('roman_monumental', 'hall', 4, 'l'), ('lighthouse', 'tower', 4, 'l')):
            with self.subTest(style=style, seed=seed, size=size): self.assertNotEqual(judged(B.build({'style': style, 'build': use, 'seed': seed, 'size': size})), 'impossible')

    def test_the_same_request_gives_the_same_building(self):
        q = {'style': 'fantasy_village', 'seed': 5, 'wealth': 4}; a, b, c = B.build(q), B.build(q), B.build(dict(q, seed=6)); self.assertEqual(json.dumps(a), json.dumps(b)); self.assertNotEqual(a['bases'], c['bases'])

    def test_parts_are_really_there(self):
        ids = lambda **q: {p['id'].rstrip('0123456789') for p in B.build(q)['bases']['house']['pieces']}
        self.assertLessEqual({'posts', 'brace', 'joists', 'infill', 'rail'}, ids(style='jettied_town_house')); self.assertLessEqual({'buttress', 'flyer', 'vault'}, ids(style='gothic', build='hall')); self.assertLessEqual({'piers', 'pendentives', 'drum', 'dome'}, ids(style='mughal')); self.assertLessEqual({'stairs', 'hand_posts', 'storey'}, ids(style='tibetan'))

    def test_a_yard_says_what_its_ground_is_for(self):
        for q, must in (({'site': 'castle', 'style': 'stone_castle', 'seed': 1}, ('well', 'stable', 'smith', 'store', 'garden')), ({'site': 'palace', 'style': 'japanese_castle', 'seed': 1}, ('garden', 'stable')), ({'site': 'camp', 'style': 'orc_goblin', 'seed': 3}, ('fire', 'well', 'store'))):
            with self.subTest(**q):
                y = str_site.site(q)['scene']['yard']; W, D = y['rect'][2:]; Z = {z['use']: z for z in y['zones']}; self.assertLessEqual(set(must), set(Z)); self.assertEqual((y['ways'][0]['id'], y['ways'][0]['width_m']), ('cart_way', 3.0)); L = [z['rect'] for z in y['zones']]
                for i, (x, z, w, d) in enumerate(L):
                    self.assertTrue(x >= 0 and z >= 0 and x + w <= W + 1e-6 and z + d <= D + 1e-6)
                    for a, b, c, e in L[:i] + [s['rect'] for s in y['solid'] if s['turn'] % 180 == 0]: self.assertFalse(x < a + c and a < x + w and z < b + e and b < z + d, (x, z, a, b))
                    for v in y['ways']:
                        for p, q_ in zip(v['points'], v['points'][1:]):
                            for k in range(41): u = [p[j] + (q_[j] - p[j]) * k / 40 for j in (0, 1)]; self.assertGreater(max(x - u[0], u[0] - x - w, z - u[1], u[1] - z - d), v['width_m'] / 2 - .55, v['id'])

    def test_a_hearth_has_its_flue_behind_it_and_no_window(self):
        for q in ({'style': 'wattle_cottage'}, {'style': 'inn_1300', 'build': 'inn', 'storeys': 3}, {'style': 'georgian', 'seed': 2}, {'style': 'tudor_jacobean', 'seed': 3}, {'style': 'jettied_town_house'}, {'style': 'mid_century', 'seed': 3}, {'style': 'dwarven'}, {'style': 'log_cabin'}):
            with self.subTest(**q):
                d = B.build(q); self.assertTrue(d['hearths']); I = scenery.assemble(scenery.Species(d), 0); room = next(p for p in I.pieces if p.id in ('shell', 'walls')).data
                for h in d['hearths'].values():
                    x, y, z = h['at']; f = h['flue']; i = 0 if h['wall'] in 'EW' else 2; self.assertAlmostEqual(f['at'][1 if i == 0 else 0], h['at'][2 - i], 2); self.assertIn(f['piece'], [p.id for p in I.pieces])
                    if not h['drawn']: self.assertLess(abs(h['at'][i]), abs(f['at'][0]) - f['size_m'][0] / 2 + .001)                      # the stack does not stand in the room
                    for o in room['openings']:
                        if abs(o['at'][i] - h['at'][i]) < 1.6 and abs(o['out'][i]) > .9: self.assertGreater(abs(o['at'][2 - i] - h['at'][2 - i]), h['width_m'] / 2 + o['width_m'] / 2 - .02, o['id'])
        self.assertEqual(B.build({'style': 'viking_hall', 'build': 'hall'})['hearths']['hearth1']['role'], 'floor_hearth'); self.assertNotIn('hearths', B.build({'style': 'greek_temple'}))

    def test_far_is_half_and_stands_in_the_same_place(self):
        """the far one: the same outline within a hand, half the triangles, nothing inside; the full one within what its ground allows. A round tower saves least: its crown keeps every merlon, or it goes bald"""
        from lowpoly import str_far
        size = lambda I: [f(z.box()[j][k] for z in I.pieces if z.mesh.P and z.role in ('wall', 'roof')) for j, f in ((0, min), (1, max)) for k in (0, 1, 2)]; count = lambda I: sum(len(z.mesh.T) for z in I.pieces)
        for q, share in (({'style': 'stone_castle', 'build': 'keep'}, .6), ({'style': 'ottoman'}, .85), ({'style': 'mughal', 'build': 'tower'}, .8), ({'style': 'mughal', 'build': 'wall', 'size': [44, 2.6]}, .65), ({'style': 'georgian'}, .7), ({'style': 'wattle_cottage'}, .9), ({'style': 'fachwerk'}, .8), ({'style': 'mid_century'}, .95)):
            with self.subTest(**q):
                full, far = (scenery.assemble(scenery.Species(B.build(dict(q, seed=1, detail=x))), 0) for x in ('full', 'far')); self.assertLess(count(far), share * count(full)); self.assertLess(count(full), B.budget(full) * (1.25 if q['style'] == 'fachwerk' else 1))      # carved frames on four faces: one of the tenth that goes over
                for a, b in zip(size(full), size(far)): self.assertAlmostEqual(a, b, delta=.35)
        d = B.build({'style': 'inn_1300'}); e = json.dumps(d); str_far.thin(d); self.assertEqual(json.dumps(d), e)
        with self.assertRaises(B.BuildError): B.build({'style': 'inn_1300', 'detail': 'near'})

    def test_refused_with_a_reason(self):
        for q, why in (({'style': 'pueblo', 'climate': 'cold_snow'}, 'earth roof'), ({'style': 'viking_hall', 'storeys': 3}, 'storeys'), ({'style': 'viking_hall', 'build': 'mosque'}, 'it has'), ({'style': 'iglu'}, 'not yet'), ({'style': 'georgian', 'colour': 1}, 'not a word'), ({}, 'style'), ({'style': 'georgian', 'size': [1, 5]}, 'size')):
            with self.subTest(**q), self.assertRaisesRegex(B.BuildError, why): B.build(q)


PALACE = {'lead': 'ottoman', 'support': 'mughal', 'accent': 'courtyard_medina'}


class Mixes(unittest.TestCase):
    def test_jobs_and_shares(self):
        m = M.plan(PALACE); self.assertEqual([m.by[j].id for j in B.JOBS], ['ottoman', 'ottoman', 'mughal', 'mughal', 'courtyard_medina']); r = m.report
        self.assertGreaterEqual(r['share']['ottoman'], .5); self.assertTrue(any('climate' in x for x in r['shared'])); self.assertTrue(all(c['answer'] for c in r['clash'])); self.assertTrue(r['precedent'][0].startswith('courtyard_medina and ottoman')); self.assertEqual(set(r['accents']), {'mughal', 'courtyard_medina'})
        self.assertTrue(M.plan({**PALACE, 'also': ['gothic']}).report['warnings'])

    def test_a_ratio_shares_out_whole_things(self):
        g = M.ratio([('a', 2), ('b', 1)], range(9), random.Random(1)); self.assertEqual(sorted(g.values()).count('a'), 6); g = M.ratio([('a', 2), ('b', 1)], 'xyz', random.Random(1), lambda who, n: who == 'a' or n == 'z'); self.assertEqual(g, {'x': 'a', 'y': 'a', 'z': 'b'})

    def test_blend_takes_parts_whole(self):
        q = {'lead': 'courtyard_medina', 'support': 'mughal', 'blend': {'ornament': {'mughal': 2, 'courtyard_medina': 1}}}; a = M.plan(q, seed=1).report['parts']['ornament']; n = list(a.values()); self.assertEqual((n.count('mughal'), n.count('courtyard_medina')), (3, 2) if len(n) == 5 else (4, 2)); self.assertGreater(len({json.dumps(M.plan(q, seed=s).report['parts']) for s in range(6)}), 1)

    def test_a_distant_pair(self):
        d = B.build({'build': 'hall', 'mix': {'lead': 'viking_hall', 'support': 'shoin_teahouse', 'jobs': {'roof': 'shoin_teahouse', 'openings': 'viking_hall'}}}); self.assertNotEqual(judged(d), 'impossible'); self.assertEqual(d['built']['who']['roof'], 'shoin_teahouse'); self.assertIn('cedar_grey', d['materials'])

    def test_a_dome_gets_its_joining_piece(self):
        m = M.plan({'lead': 'georgian', 'support': 'mughal', 'jobs': {'roof': 'mughal', 'openings': 'georgian'}}); self.assertEqual(m.form, 'domed'); self.assertTrue(any('pendentives' in x for x in m.report['joins']))

    def test_what_cannot_stand_is_refused(self):
        for q, why in (({'lead': 'viking_hall', 'support': 'mughal', 'jobs': {'roof': 'mughal', 'openings': 'viking_hall'}}, 'pushes outward'), ({'lead': 'viking_hall', 'support': 'pueblo', 'jobs': {'roof': 'pueblo', 'openings': 'viking_hall'}}, 'washes out'), ({'lead': 'roundhouse', 'support': 'georgian', 'jobs': {'roof': 'georgian', 'openings': 'roundhouse'}}, 'round wall'),
                       ({'lead': 'georgian', 'support': 'gothic', 'jobs': {'structure': 'gothic', 'roof': 'gothic'}}, 'no style leads'), ({'lead': 'georgian'}, 'second style'), ({'lead': 'georgian', 'support': 'iglu'}, 'not built yet')):
            with self.subTest(**q), self.assertRaisesRegex(M.MixError, why): M.plan(q)

    def test_saved_and_used_again(self):
        with tempfile.TemporaryDirectory() as t:
            q = {'mix': {'lead': 'viking_hall', 'support': 'shoin_teahouse'}, 'seed': 2}
            for n, d in (('q.json', q), ('r.json', {'style': 'north.arch.json', 'build': 'house'})):
                with open(os.path.join(t, n), 'w', encoding='utf-8') as f: json.dump(d, f)
            with contextlib.redirect_stdout(io.StringIO()) as o:
                self.assertEqual(str_cli.main([os.path.join(t, 'q.json'), os.path.join(t, 'north.arch.json'), '--save']), 0); self.assertEqual(str_cli.main([os.path.join(t, 'r.json'), os.path.join(t, 'house.json'), '--check']), 0); self.assertEqual(str_cli.main(['--styles', 'mughal']), 0)
            self.assertIn('support: plausible', o.getvalue()); self.assertEqual(scenery.load(os.path.join(t, 'house.json'))['built']['who']['structure'], 'viking_hall')


class Sites(unittest.TestCase):
    def test_a_camp(self):
        from lowpoly import scn_scene
        S = str_site.site({'site': 'camp', 'style': 'orc_goblin', 'seed': 3}); self.assertEqual(scn_scene.faults(S['scene']), []); self.assertEqual({t['species'] for t in S['scene']['things']}, set(S['species'])); self.assertGreater(len(S['scene']['things']), 12)

    def test_a_street_keeps_the_ratio(self):
        S = str_site.site({'site': 'street', 'count': 6, 'seed': 1, 'mix': {'lead': 'wattle_cottage', 'support': 'viking_hall', 'blend': {'site': {'wattle_cottage': 2, 'viking_hall': 1}}}}); who = [S['species'][t['species']]['built']['who']['structure'] for t in S['scene']['things']]; self.assertEqual((who.count('wattle_cottage'), who.count('viking_hall')), (4, 2))

    def test_refused(self):
        with self.assertRaisesRegex(B.BuildError, 'one of'): str_site.site({'site': 'moon', 'style': 'georgian'})


if __name__ == '__main__': unittest.main()

"""Ways up and open halls: every upper floor has one, the figure climbs those that say so, open halls show their storeys, a site's towers open onto its walls."""
import math, os, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'lib'))
from lowpoly import scenery, scn_faults, str_build as B, str_site, str_support, str_walk


def built(**q): d = B.build(dict({'seed': 1}, **q)); return d, scenery.assemble(scenery.Species(d), 0)


class Ways(unittest.TestCase):
    CASES = ({'style': 'georgian', 'storeys': 3}, {'style': 'jettied_town_house', 'storeys': 3}, {'style': 'stone_castle', 'build': 'tower', 'storeys': 3}, {'style': 'stone_castle', 'build': 'gate'}, {'style': 'pueblo', 'build': 'house', 'storeys': 2},
             {'style': 'chinese_pagoda', 'storeys': 3}, {'style': 'romanesque', 'build': 'hall'}, {'style': 'courtyard_medina', 'build': 'house', 'storeys': 2}, {'style': 'contemporary', 'storeys': 2}, {'style': 'wizard_tower', 'build': 'tower', 'storeys': 3})

    def test_every_floor_is_reached_and_climbable_ones_are_climbed(self):
        for q in self.CASES:
            with self.subTest(**q):
                d, i = built(**q); g = scn_faults.Ground(i); self.assertFalse(scenery.validate(d)); self.assertTrue(d['stairs']); up = scn_faults.ways_up(i, g); self.assertIsNotNone(up); self.assertEqual(up[0], [])
                can = {w['piece'] for w in d['stairs'].values() if w['climbable']}
                for n, got, top in g.stairs:
                    if n in can: self.assertAlmostEqual(got, top, delta=.05, msg=n)
                self.assertNotEqual(str_support.judge(i).verdict, 'impossible')
                for w in d['stairs'].values():
                    self.assertTrue(w['from'] is None or str(w['from']) in d['storeys']); self.assertIn(str(w['to']), d['storeys']); self.assertAlmostEqual(w['head'][1], d['storeys'][str(w['to'])]['floor_m'], delta=.1)

    def test_a_floor_without_a_way_up_fails(self):
        d, _ = built(style='georgian', storeys=2); gone = {w['piece'] for w in d.pop('stairs').values()}
        for b in d['bases'].values():
            for p in b['pieces']:
                if p['id'].startswith('hand') or p['id'] in gone or gone & set(p.get('rests_on') or []): gone.add(p['id'])          # and its handrail
            b['pieces'] = [p for p in b['pieces'] if p['id'] not in gone]
        i = scenery.assemble(scenery.Species(d), 0); bad, said = scn_faults.ways_up(i, scn_faults.Ground(i)); self.assertTrue(bad); self.assertIn('nothing leads up', bad[0])
        d['no_way_up'] = {bad[0].split(':')[0]: 'boarded up by whoever left last'}; i = scenery.assemble(scenery.Species(d), 0); bad2, said = scn_faults.ways_up(i, scn_faults.Ground(i)); self.assertLess(len(bad2), len(bad)); self.assertTrue(said)

    def test_open_halls_show_their_storeys_by_side(self):
        for q, kind, sides in (({'style': 'courtyard_medina', 'build': 'house', 'storeys': 2}, 'court', 4), ({'style': 'romanesque', 'build': 'hall'}, 'nave', 0), ({'style': 'box_frame_hall', 'storeys': 2}, 'hall', 0), ({'style': 'dwarven', 'build': 'hall'}, 'hall', 0)):
            with self.subTest(**q):
                d, i = built(**q); o = [x for x in d['open'].values() if x['kind'] == kind]; self.assertTrue(o); self.assertGreater(o[0]['to_m'] - o[0]['from_m'], 4)
                if sides: S = d['storeys']['1']['sides']; self.assertEqual(sorted(S), ['E', 'N', 'S', 'W']); self.assertTrue(all(d['nodes'][n]['parent'] == d['storeys']['1']['node'] for n in S.values()))

    def test_no_hidden_storey_leaves_a_hole(self):
        """a skirt roof goes with the storey it runs round, the roof with the storey under it; what is left is closed and does not flicker"""
        for q in ({'style': 'japanese_castle', 'build': 'keep', 'storeys': 3}, {'style': 'contemporary', 'storeys': 2}, {'style': 'lighthouse', 'build': 'tower', 'storeys': 3}, {'style': 'ottoman', 'build': 'bath'}):
            with self.subTest(**q):
                d, i = built(**q); self.assertLessEqual(max([s for s, _ in scn_faults.see_through(i)], default=0), .001); self.assertEqual(scn_faults.zfights(i), [])
        d, _ = built(style='japanese_castle', build='keep', storeys=3); self.assertEqual(d['nodes']['roof']['parent'], 'storey_2'); self.assertEqual([p['node'] for p in d['bases']['house']['pieces'] if p['id'].startswith('skirt')], ['upper', 'storey_2'])

    def test_a_ring_shut_twice_is_no_lid(self):
        _, i = built(style='chinese_city_wall', build='tower', storeys=2); s = next(s for s in str_support.solids(i) if s.name == 'parapet'); c = str_support.Site([s], 'building', {}, cell=.1)
        for x, z in ((.55, 1.37), (0, 0), (-1.2, .3)): self.assertFalse(c.all.get(c.cell(x, z)))

    def test_the_far_one_has_no_way_up(self):
        d, _ = built(style='georgian', storeys=3, detail='far'); self.assertNotIn('stairs', d); self.assertFalse(scenery.validate(d)); self.assertFalse([p['id'] for b in d['bases'].values() for p in b['pieces'] if p['id'].startswith('stairs')])

    def test_the_word_walk(self):
        for bad in ({'at_m': 1}, {'at_m': 6, 'door': [45]}, 6):
            with self.assertRaisesRegex(B.BuildError, 'walk'): B.build({'style': 'stone_castle', 'build': 'tower', 'walk': bad})

    def test_a_turned_wall_is_judged_like_a_straight_one(self):
        c, s = math.cos(.7), math.sin(.7); P = [(0, 0), (9, 0), (9, .5), (0, .5)]; Q = [(x * c - z * s, x * s + z * c) for x, z in P]; Q += [(x + 1e-16, z - 1e-16) for x, z in Q]
        self.assertEqual(len(str_support.hull(Q)), 4)


class Castle(unittest.TestCase):
    def test_one_gets_from_the_yard_up_every_tower_and_round_the_walls(self):
        """by the colliders alone, as an engine gets them: of every outline, and of walls so thick that the towers need a pier inside"""
        for q in ({'plan': 'square'}, {'plan': 'cut_long'}, {'plan': 'long', 'thick_m': 5}):
            with self.subTest(**q): self.goes(q)

    def goes(self, q):
        R = str_site.site(dict({'site': 'castle', 'style': 'stone_castle', 'seed': 1}, **q)); T = R['scene']['things']; M = {f: str_walk.marks(scenery.assemble(scenery.Species(d), 0)) for f, d in R['species'].items()}
        W = str_walk.Walk([(M[t['species']], t['at'], t['yaw_deg']) for t in T]); n = 0
        for t in T:
            d = R['species'][t['species']]; y = math.radians(t['yaw_deg'])
            for w in (d.get('stairs') or {}).values():
                if w['climbable']: x, h, z = w['head']; n += 1; self.assertTrue(W.near(t['at'][0] + x * math.cos(y) + z * math.sin(y), t['at'][1] - x * math.sin(y) + z * math.cos(y), h - .4, h + .4, .8), (t['id'], w['piece']))
            if t['id'].startswith('wall'): h = d['storeys']['1']['floor_m']; self.assertTrue(W.near(t['at'][0], t['at'][1], h - .4, h + .4, 1.5), t['id'])
        self.assertGreater(n, 14)
        doors = {o['id']: o for o in R['scene']['yard']['doors']}; self.assertFalse([f for f, d in R['species'].items() if str_support.judge(scenery.assemble(scenery.Species(d), 0)).verdict == 'impossible'])
        if q['plan'] == 'square': self.assertEqual(sorted(doors[k]['turn'] for k in doors if k.startswith('tower')), [45, 135, 225, 315])


if __name__ == '__main__': unittest.main()

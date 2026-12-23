"""The checks for structures and objects: str_support.py (what carries what), scn_faults.py (holes, flicker, walking, sitting), str_checks.py. python tests/test_str_checks.py"""
import copy, json, os, pathlib, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, '..', 'lib'), HERE]
import str_cases as C  # noqa: E402
import str_rules  # noqa: E402
from lowpoly import scenery, scn_faults as F, scn_metrics, scn_registry as R, str_support as S  # noqa: E402

R.load('checks')


def ask(id, sp, change=None):
    """(value, notes) of one check; change(instance) may spoil the finished mesh"""
    sp = scenery.Species(sp); I = [scenery.assemble(sp, k) for k in range(2)]; notes = []
    if change: change(I[0]); I = I[:1]
    return R.CHECKS[id]['run'](scn_metrics.Question(sp, I, [], {}, notes)), notes


def judge(sp): return S.judge(scenery.assemble(sp))


def cottage(change=None, drop=(), **k):
    s = copy.deepcopy(C.plausible()['cottage']); L = s['bases']['b']['pieces']; L[:] = [p for p in L if p['id'] not in drop]; change and change(L); s.update(k); return s


class Stands(unittest.TestCase):
    def test_real_types_are_believed(self):
        for n, s in C.plausible().items():
            with self.subTest(n): self.assertEqual(scenery.validate(s), []); r = judge(s); self.assertEqual((r.verdict, r.text()), ('plausible', []))

    def test_absurd_ones_are_refused_for_the_right_reason(self):
        for n, (s, why) in C.absurd().items():
            with self.subTest(n): r = judge(s); self.assertEqual(r.verdict, 'impossible'); self.assertTrue([f for f in r.refused if f.name.startswith(why)], r.text())

    def test_the_second_set(self):
        for n, (s, right) in C.more().items():
            with self.subTest(n): r = judge(s); self.assertIn(r.verdict, right.split('|'), r.text())

    def test_the_message_says_what_to_do(self):
        r = judge(C.absurd()['long_lintel'][0]); t = r.text()[0]
        for w in ('span:lintel', 'limestone', '12 m', 'arch'): self.assertIn(w, t)

    def test_because(self):
        s = copy.deepcopy(C.absurd()['long_lintel'][0]); names = [f.name for f in judge(s).refused]
        s['support']['because'] = {n: {'reason': 'magic_bind', 'why': 'three rune stones carry it'} for n in names}; self.assertEqual(scenery.validate(s), []); r = judge(s); self.assertEqual(r.refused, []); self.assertTrue(all('rune' in f.because for f in r.findings if f.because)); self.assertEqual(ask('scn.support', s)[0], 0)
        s['support']['because'] = {'span:nothing': 'there is no such piece'}; self.assertTrue(any('excuses nothing' in x for x in judge(s).notes))
        for bad in ({'span': 'a reason in words'}, {'span:lintel': 'x'}, {'span:lintel': {'reason': 'bravado'}}, {'color:lintel': 'a reason in words'}): s['support']['because'] = bad; self.assertTrue(scenery.validate(s), bad)

    def test_fields_are_checked(self):
        for bad in ({'system': 'hope'}, {'materials': {'oak': 'cheese'}}, {'parts': {'lintel': {'span': 'far'}}}, {'parts': {'lintel': {'weight': 3}}}):
            s = copy.deepcopy(C.absurd()['long_lintel'][0]); s['support'].update(bad); self.assertTrue(scenery.validate(s), bad)

    def test_weight(self):
        s = C.species([C.box('a', 'granite', (0, 1), (0, 1), (0, 1), 'body')]); r = judge(s); d = S.RULES['materials']['granite']['density_use']; self.assertAlmostEqual(r.mass_kg, d, delta=1); self.assertAlmostEqual(r.parts['a']['m3'], 1, places=3)
        s['support']['parts'] = {'a': {'mass_kg': 5}}; self.assertEqual(judge(s).mass_kg, 5)

    def test_a_ruin_may_be_strained_never_impossible(self):
        P = [C.box('a', 'ashlar', (-2.6, -2), (0, 3), (-.5, .5), 'post'), C.box('b', 'ashlar', (2, 2.6), (0, 3), (-.5, .5), 'post'), C.box('lintel', 'ashlar', (-2.5, 2.5), (3, 3.6), (-.4, .4), 'beam')]
        self.assertEqual(judge(C.species(P)).verdict, 'strained'); self.assertEqual(judge(C.species(P, cls='ruin')).verdict, 'plausible'); self.assertEqual(judge(C.species(P[1:], cls='ruin')).verdict, 'impossible')

    def test_limits_are_data(self):
        for t in ('spans', 'overhangs', 'walls', 'columns'):
            for n, r in S.RULES[t].items(): self.assertTrue(set('psx') <= set(r), (t, n))
        for n, r in S.RULES['spans'].items(): self.assertLessEqual(r['p'], r['s'], n); self.assertLessEqual(r['s'], r['x'], n)


class Fits(unittest.TestCase):
    def test_seats(self):
        for n, k in (('plain', {}), ('arms', {'arms': .22, 'w': .6, 'd': .5}), ('stool', {'back': 0, 'cls': 'stool', 'w': .36, 'd': .36}), ('wide', {'w': .8, 'arms': .25})):
            with self.subTest(n): v, t = ask('scn.human_fit', C.seat(**k)); self.assertEqual((v, t), (0, []))
        for n, k, w in (('bar high', {'h': .75}, 'height'), ('low', {'h': .25}, 'height'), ('shallow', {'d': .2}, 'depth'), ('leaning', {'lean': 45}, 'lean'), ('wire', {'leg': .008}, 'thinnest')):
            with self.subTest(n): v, t = ask('scn.human_fit', C.seat(**k)); self.assertEqual(v, 2, t); self.assertTrue(any(w in x for x in t), t)

    def test_what_is_measured(self):
        m = F.sit(scenery.assemble(C.seat(arms=.22, lean=10, w=.6)), 'chair')
        for k, v, d in (('height', .44, .01), ('width', .48, .04), ('arm', .22, .02), ('lean', 10, 3)): self.assertAlmostEqual(m[k], v, delta=d, msg=k)

    def test_tables(self):
        self.assertEqual(ask('scn.human_fit', C.table()), (0, [])); self.assertEqual(ask('scn.human_fit', C.table(h=1.4))[0], 2)
        v, t = ask('scn.human_fit', C.table(apron=.25)); self.assertEqual(v, 1); self.assertIn('knees', t[0])

    def test_it_stands(self):
        for s in (C.seat(), C.table(), C.barrel()): self.assertGreater(ask('scn.stands', s)[0], 10); self.assertEqual(ask('scn.support', s)[0], 0)
        self.assertLess(ask('scn.stands', C.lamp())[0], 5); self.assertGreater(ask('scn.stands', C.lamp(.3, .1))[0], 5); self.assertLess(ask('scn.stands', C.seat(spread=.2))[0], 10)


class Closed(unittest.TestCase):
    def test_good_ones(self):
        for n in ('cottage', 'hall', 'bridge'):
            for id in ('scn.backface', 'scn.tjunction', 'scn.zfight'):
                with self.subTest((n, id)): v, t = ask(id, C.plausible()[n]); self.assertEqual((v, t), (0, []))

    def test_a_hole(self):
        def spoil(i): z = next(p for p in i.pieces if p.id == 'roof_r'); k = max(range(len(z.mesh.T)), key=lambda k: F._cross(*(F._sub(z.mesh.P[c], z.mesh.P[z.mesh.T[k][0]]) for c in z.mesh.T[k][1:]))[1]); z.mesh.T[k] = z.mesh.T[k][::-1]
        v, t = ask('scn.backface', cottage(), spoil); self.assertGreater(v, .02); self.assertIn('hole', t[0])

    def test_a_hole_that_shows_only_without_the_roof(self):
        def spoil(i):
            z = next(p for p in i.pieces if p.id == 'back'); m = z.mesh; keep = [k for k, t in enumerate(m.T) if not all(abs(m.P[c][2] + 2.0) < 1e-6 for c in t)]; self.assertLess(len(keep), len(m.T)); m.T, m.cut, m.ink = ([x[k] for k in keep] for x in (m.T, m.cut, m.ink))
        s = cottage(); v, t = ask('scn.backface', s, spoil); self.assertGreater(v, .005); self.assertTrue(any('without roof' in x for x in t), t)

    def test_a_corner_on_an_edge(self):
        def spoil(i):
            z = i.pieces[0]; m = z.mesh; a, b, c = m.T[0]; p = tuple((x + y) / 2 for x, y in zip(m.P[a], m.P[b])); m.P.append(p); m.N.append(m.N[a]); m.UV.append(m.UV[a]); k = len(m.P) - 1; m.T[0] = (a, k, c); m.T.append((k, b, c)); m.cut.append(m.cut[0]); m.ink.append(m.ink[0])
        v, t = ask('scn.tjunction', cottage(), spoil); self.assertEqual(v, 1); self.assertIn('middle of an edge', t[0])

    def test_flicker(self):
        def flush(L): z = next(p for p in L if p['id'] == 'lintel'); z['size_m'][2] = .5; z['at'][2] = 2.25
        v, t = ask('scn.zfight', cottage(flush)); self.assertEqual(v, 2); self.assertIn('lintel', t[0])
        def under(L): L.append(C.box('core', 'oak', (-2.9, -2.6), (0, 2), (-1, 1), 'beam')); L.append(C.box('face', 'thatch', (-2.95, -2.6), (0, 2), (-1, 1), 'beam'))       # inside the wall: nobody sees it
        self.assertEqual(ask('scn.zfight', cottage(under))[0], 0)


class Lived(unittest.TestCase):
    def test_a_way_in(self):
        for id in ('scn.scale', 'scn.hides', 'scn.walk'):
            for n in ('cottage', 'barn', 'temple'): v, t = ask(id, C.plausible()[n]); self.assertEqual((v, t), (1 if id == 'scn.scale' else 0, []), (id, n))

    def test_a_narrow_door(self):
        s = C.species(C.room('rubble', 6, 5, 2.6, .5, .55, 2.0) + C.gable('thatch', 6, 5, 2.65, 48, .4, .3)); self.assertEqual(ask('scn.walk', s)[0], 1); self.assertGreater(ask('scn.scale', s)[0], 1.5)

    def test_a_closed_leaf_is_no_wall(self):
        leaf = C.box('leaf', 'oak', (-.6, .6), (0, 2.2), (2.2, 2.28), 'panel', node='door'); s = cottage(lambda L: L.append(leaf)); s['nodes']['door'] = {'move': 'turn', 'pivot': [-.6, 0, 2.24], 'range': [-100, 0]}; self.assertEqual(ask('scn.walk', s)[0], 0)
        leaf.pop('node'); s = cottage(lambda L: L.append(leaf)); self.assertNotEqual(ask('scn.walk', s)[0], 0)

    def test_the_roof_must_hide(self):
        def stay(L):
            for p in L: p.pop('node', None)
        v, t = ask('scn.hides', cottage(stay)); self.assertEqual(v, 1); self.assertIn('roof_l', t[0])
        v, t = ask('scn.hides', cottage(lambda L: L.append(C.box('deck', 'oak', (-2.5, 2.5), (0, .1), (-2, 2), 'floor', node='roof')))); self.assertEqual(v, 1); self.assertIn('deck', t[0])

    def test_stairs(self):
        def steps(h, n): return lambda L: L.extend(C.box('st%d' % i, 'rubble', (-6 - i * .4, -5.6 - i * .4), (0, h * (i + 1)), (-.8, .8), 'stair') for i in range(n))
        self.assertEqual(ask('scn.walk', cottage(steps(.2, 6)))[0], 0); v, t = ask('scn.walk', cottage(steps(.7, 2))); self.assertGreater(v, 0); self.assertIn('steps too high', t[0])


def _have(*shapes): return all(x in R.SHAPES for x in shapes)


class RealShapes(unittest.TestCase):
    """the same checks on the shapes of str_shapes.py and the furniture of obj_furniture.py, once those files are there"""
    def test_buildings(self):
        try: import str_zoo
        except ImportError: self.skipTest('no str_zoo.py yet')
        if not _have('wall', 'roof', 'slab', 'arch'): self.skipTest('its shapes are not there yet')
        for n, s in str_zoo.ZOO.items():
            for id in ('scn.support', 'scn.backface', 'scn.walk', 'scn.hides'):
                with self.subTest((n, id)): v, t = ask(id, s); self.assertFalse(v, t)

    def test_furniture(self):
        try: from lowpoly import obj_furniture
        except ImportError: self.skipTest('no obj_furniture.py yet')
        for t in ('dining_chair', 'sofa', 'stool', 'dining_table', 'bed'):
            s = obj_furniture.furnish({'furnish': t, 'style': 'larkwood', 'seed': 1})
            for id in ('scn.support', 'scn.human_fit', 'scn.backface'):
                with self.subTest((t, id)): self.assertFalse(ask(id, s)[0])
            self.assertGreater(ask('scn.stands', s)[0], 10)


class ThinThings(unittest.TestCase):
    """furniture is thinner than the grid of columns: what touches there is felt, what does not still floats"""
    @staticmethod
    def table(gap=0.0, rail=.03, load=False):
        L = [C.box('leg%d%d' % (x, z), 'oak', (x * .5 - .03, x * .5 + .03), (0, .70), (z * .3 - .03, z * .3 + .03), 'leg') for x in (-1, 1) for z in (-1, 1)]
        L += [C.box('top', 'oak', (-.6, .6), (.70, .74), (-.4, .4), 'top'), C.box('band', 'oak', (.6 + gap, .604 + gap), (.705, .735), (-.3, .3), 'trim')]
        L += [C.box('tie', 'oak', (-.47, .47), (.30, .30 + rail), (-.31, -.29), 'beam')] + ([C.box('block', 'oak', (-.4, .4), (.30 + rail, .60 + rail), (-.34, -.26), 'trim')] if load else [])
        return C.species(L, kind='furniture')

    def refused(self, **k): return [f.name for f in judge(self.table(**k)).refused]

    def test_a_thin_band_that_touches_is_carried(self): self.assertEqual(self.refused(), [])

    def test_a_band_a_finger_away_floats(self): self.assertIn('ground:band', self.refused(gap=.012))

    def test_a_tie_bears_itself_but_not_a_load(self):
        self.assertEqual(self.refused(rail=.024), []); self.assertTrue([n for n in self.refused(rail=.016, load=True) if n.endswith(':tie')])


class SparingRules(unittest.TestCase):
    """every rule that spares a piece, against its sound case and its bad neighbour (str_rules.py)"""
    def rule(self, k):
        self.assertGreaterEqual(sum(h != 'ok' for h, _ in str_rules.CASES[k].values()), 2)
        for n, (how, s) in str_rules.CASES[k].items():
            with self.subTest((k, n)):
                self.assertEqual(scenery.validate(s), []); r = judge(s); tips = s['kind'] == 'furniture' and r.verdict != 'impossible' and ask('scn.stands', s)[0] < 5
                if how == 'ok': self.assertEqual((r.verdict, tips), ('plausible', False), r.text())
                elif how == 'warn': self.assertNotEqual(r.verdict, 'plausible')
                else: self.assertTrue(r.verdict == 'impossible' or tips, r.text())

    def test_an_ornate_seat_is_sat_on_too(self):
        from lowpoly import obj_furniture
        d = obj_furniture.furnish({'furnish': 'dining_chair', 'style': 'grand_baroque', 'seed': 1}); self.assertEqual(d['class'], 'ornate_chair'); self.assertFalse(ask('scn.human_fit', d)[0])
        for p in d['bases']['main']['pieces']: p['at'] = [p['at'][0], p['at'][1] + .4, p['at'][2]]
        self.assertGreater(ask('scn.human_fit', d)[0], 0)

    def test_a_chest_lid_lies_on_its_rim(self):
        from lowpoly import obj_furniture
        for st in ('larkwood', 'dwarven'): self.assertEqual([f.name for f in judge(obj_furniture.furnish({'furnish': 'chest', 'style': st, 'seed': 2})).refused], [])


for _k in str_rules.RULES: setattr(SparingRules, 'test_rule_' + _k, lambda self, k=_k: self.rule(k))


class Whole(unittest.TestCase):
    def test_nothing_is_broken(self): self.assertEqual({k: v for k, v in R.BROKEN.items() if k in ('str_checks.py', 'support_fields.py')}, {})

    def test_other_kinds_are_left_alone(self):
        s = C.species([C.box('a', 'oak', (0, 1), (0, 1), (0, 1), 'body')], kind='prop')
        for id in ('scn.support_strained', 'scn.scale', 'scn.hides', 'scn.walk', 'scn.human_fit', 'scn.wall_thin'): self.assertIsNone(ask(id, s)[0], id)

    def test_profiles_parse(self):
        d = os.path.join(HERE, '..', 'lib', 'lowpoly', 'profiles', 'structure')
        for n in ('rules', 'support', 'human'): self.assertTrue(json.loads(pathlib.Path(d, n + '.json').read_text(encoding='utf-8')))


if __name__ == '__main__': unittest.main()

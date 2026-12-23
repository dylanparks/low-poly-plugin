"""What stops a person at a thing (obj_collide.py), the files an export writes of it, and lp furnish on wrong input. python tests/test_obj_collide.py"""
import contextlib, io, json, os, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'lib'))
from lowpoly import compose as C, obj_collide, obj_furniture as F, scenery, scn_cli, str_build  # noqa: E402

CAT = C.Catalogue((), 'alehouse')


def thing(role): return scenery.assemble(scenery.Species(CAT.look(role).species), 0)
def said(f, *a):
    o = io.StringIO()
    with contextlib.redirect_stdout(o), contextlib.redirect_stderr(o): c = f(list(a))
    return c, o.getvalue()


class Stops(unittest.TestCase):
    def test_one_shape_as_large_as_the_thing(self):
        for role, kind in (('well', 'box'), ('forge', 'box'), ('cart', 'box'), ('handcart', 'box'), ('sofa', 'box'), ('armchair', 'box'), ('long_table', 'box'), ('side_table', 'box'), ('grindstone', 'box'), ('dung_heap', 'box'), ('planter', 'box'), ('hearth', 'box'), ('round_table', 'cylinder')):
            i = thing(role); M = obj_collide.stops(i); self.assertEqual([m['name'] for m in M], ['collide.' + kind], role); P = i.whole()['P']; w, h, d = M[0]['size']; x, z = (max(p[k] for p in P) - min(p[k] for p in P) for k in (0, 2)); self.assertLessEqual(w, 1.12 * x + .01, role); self.assertGreater(w * d, .5 * x * z, role); self.assertGreater(h, .45, role)

    def test_what_marks_itself_or_stops_nobody_gets_none(self):
        for role in ('barrel', 'crate', 'chest', 'wardrobe', 'rug', 'bowl', 'stool', 'bush', 'tall_grass'): self.assertEqual(obj_collide.stops(thing(role)), [], role)

    def test_one_walks_into_a_shed(self):
        M = obj_collide.stops(thing('stable_shed')); self.assertGreater(len(M), 3); self.assertFalse(any(abs(m['at'][0] - 1) < m['size'][0] / 2 + .3 and abs(m['at'][2] - .3) < m['size'][2] / 2 + .3 for m in M))

    def test_a_tree_is_its_trunk(self):
        i = thing('tree'); m, = obj_collide.stops(i); self.assertEqual(m['name'], 'collide.cylinder'); self.assertLess(m['size'][0], 1.0); self.assertGreater(m['size'][1], 1.7)

    def test_the_export_carries_it(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, 't.json')
            with open(p, 'w', encoding='utf-8') as f: json.dump(F.furnish({'furnish': 'sofa', 'name': 'Seat'}), f)
            made = scn_cli.export(p, os.path.join(d, 'o'))
            with open(next(m for m in made if m.endswith('.scn.json')), encoding='utf-8') as f: self.assertTrue(any(m['name'] == 'collide.box' and m['extras'].get('whole') for m in json.load(f)['bases'][0]['marks']))
            with open(next(m for m in made if m.endswith('.gltf')), encoding='utf-8') as f: self.assertTrue(any(n['name'].startswith('collide.box') for n in json.load(f)['nodes']))


class Building(unittest.TestCase):
    def test_metrics_and_one_file_of_a_house_that_rolls_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, 'h.json')
            with open(p, 'w', encoding='utf-8') as f: json.dump(str_build.kit({'style': 'wattle_cottage', 'build': 'cottage', 'seed': 1, 'name': 'Cot'}, d).d, f)
            c, out = said(scn_cli.main, 'metrics', p, '--seeds', '1'); self.assertEqual(c, 0, out[:200]); json.loads(out); made = scn_cli.export(p, os.path.join(d, 'o')); self.assertEqual(sum(m.endswith('.gltf') for m in made), 1)


class Furnish(unittest.TestCase):
    def test_wrong_input_is_told(self):
        with tempfile.TemporaryDirectory() as d:
            for n, (v, word) in enumerate((([1, 2], 'object'), ({'furnish': 'stool', 'parts': [1]}, 'parts'), ({'furnish': 'stool', 'look': 'x'}, 'look'), ({'furnish': 'stool', 'colour': '#zzzzzz'}, 'rrggbb'), ({'furnish': 'chest', 'width_m': .1}, 'width_m'), ({'furnish': 'shelf', 'height_m': 9}, 'height_m'), ({'furnish': 'shelf', 'shelves': 60}, 'shelves'), ({'furnish': 'bed', 'length_m': .2}, 'length_m'), ({'furnish': 'table', 'width_m': 30}, 'width_m'), ({'furnish': 'sofa', 'buttons': True}, 'buttons'), ({'furnish': 'sofa', 'fabric': {'motif': 'canvas'}}, 'motif'))):
                p = os.path.join(d, '%d.json' % n)
                with open(p, 'w', encoding='utf-8') as f: json.dump(v, f)
                c, out = said(F.main, p); self.assertEqual(c, 1, v); self.assertIn(word, out)
            self.assertEqual(said(F.main, os.path.join(d, 'none.json'))[0], 1)

    def test_a_guests_part_leaves_no_hole_and_rugs_have_their_class(self):
        from lowpoly import scn_metrics
        for q in ({'furnish': 'dining_chair', 'style': 'fantasy_tavern', 'guest': {'style': 'elven', 'take': ['back']}}, {'furnish': 'lounge_chair', 'style': 'industrial_loft', 'guest': {'style': 'warm_retro', 'take': ['arm']}}): self.assertLessEqual(scn_metrics.gather(F.furnish(q), 1)[0]['scn.backface'], .001, q)
        for t in ('rug', 'cushion'): M = scn_metrics.gather(F.furnish({'furnish': t}), 1)[0]; self.assertLessEqual(max(M['scn.height_off'], M['scn.triangles_off']), 1.0005, t)

    def test_every_piece_of_a_list_is_its_own_file_in_the_folder(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, 'l.json'); o = os.path.join(d, 'a', 'b')
            with open(p, 'w', encoding='utf-8') as f: json.dump([{'furnish': 'stool', 'name': n} for n in ('../esc', 'a: b?', 'Seat', 'Seat')], f)
            c, out = said(F.main, p, o); self.assertEqual(c, 0, out); self.assertEqual(sorted(os.listdir(o)), ['Seat-2.json', 'Seat.json', 'a-b.json', 'esc.json']); self.assertEqual(os.listdir(os.path.join(d, 'a')), ['b'])


if __name__ == '__main__': unittest.main()

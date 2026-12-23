"""lp build with every kind of wrong request: a sentence that names the word, never a traceback, and nothing written. Run: python tests/test_str_requests.py"""
import contextlib, io, json, os, sys, tempfile, unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'lib'))
from lowpoly import scenery, scn_materials, str_build as B, str_cli, str_site, str_walk  # noqa: E402

HALL = {'style': 'viking_hall', 'build': 'hall'}
CAMP = {'site': 'camp', 'style': 'viking_hall'}


class Requests(unittest.TestCase):
    def setUp(self): self.t = tempfile.TemporaryDirectory(); self.addCleanup(self.t.cleanup)

    def run_(self, req, out):
        p = os.path.join(self.t.name, 'r.json'); o = io.StringIO()
        with open(p, 'w') as f: json.dump(req, f)
        with contextlib.redirect_stdout(o), contextlib.redirect_stderr(o): r = str_cli.main([p, os.path.join(self.t.name, *out.split('/'))])
        return r, o.getvalue()

    def test_a_building_refuses_in_words(self):
        for q, word in (({'set': 3}, 'set'), ({'set': {'roof': 3}}, 'roof'), ({'looks': 4}, 'looks'), ({'name': 5}, 'name'), ({'age': 'x'}, 'age'), ({'seed': 1.5}, 'seed'), ({'style': 5}, 'style'), ({'climat': 'any'}, 'climate'), ({'palette': ['#ffffff', 'x']}, 'palette'), ({'door': 99}, 'door'), ({'save': 1}, 'save'), ({'size': [90, 90]}, 'size'), ({'mix': 3}, 'mix'), ({'set': {'roof': {'pitch': 90}}}, '')):
            r, t = self.run_(dict(HALL, **q), 'new/o.json'); self.assertNotEqual(r, 0, q); self.assertIn(word, t); self.assertFalse(os.path.exists(os.path.join(self.t.name, 'new')), q)

    def test_a_site_refuses_in_words(self):
        for q, word in (({'parts': 5}, 'parts'), ({'ages': .5}, 'ages'), ({'mix': 3}, 'mix'), ({'climate': 'mars'}, 'climate'), ({'ages': {'hut': 9}}, 'ages.hut'), ({'seed': 1.7}, 'seed'), ({'count': 2500}, 'count'), ({'count': 0}, 'count'), ({'wealth': 'x'}, 'wealth')):
            r, t = self.run_(dict(CAMP, **q), 's'); self.assertNotEqual(r, 0, q); self.assertIn(word, t); self.assertFalse(os.path.exists(os.path.join(self.t.name, 's')), q)

    def test_roofs_a_shape_can_not_have(self):
        for s, t in (('mid_century', 'shed'), ('mid_century', 'hip'), ('georgian', 'dome'), ('courtyard_medina', 'hip')):
            with self.assertRaisesRegex(B.BuildError, 'takes gable'): B.build({'style': s, 'set': {'roof': {'type': t}}})

    def test_the_outline_and_the_ground_of_a_castle(self):
        q = {'site': 'castle', 'style': 'stone_castle', 'seed': 1}
        for bad, word in (({'plan': 'star'}, 'plan'), ({'ground': 'no_such_stuff'}, 'ground'), ({'thick_m': 7}, 'thick_m')):
            r, t = self.run_(dict(q, **bad), 's'); self.assertNotEqual(r, 0, bad); self.assertIn(word, t); self.assertNotIn('Traceback', t)
        self.assertGreater(len({len(str_site.site(dict(q, seed=s))['scene']['things']) for s in range(3)}), 1)          # the seed picks an outline

    def test_a_palace_led_by_horseshoe_arches(self):
        R = str_site.site({'site': 'palace', 'mix': {'lead': 'courtyard_medina', 'support': 'mughal'}, 'seed': 2, 'size': 's'}); self.assertGreater(len(R['species']), 4)

    def test_one_part_refused_leaves_nothing(self):
        S = str_site.site(CAMP); last = sorted(S['species'])[-1]; S['species'][last] = dict(S['species'][last], bases={'house': {'pieces': [{'id': 'x', 'shape': 'no_such_shape', 'material': 'oak'}]}})
        with mock.patch.object(str_site, 'site', lambda *a, **k: S): r, t = self.run_(CAMP, 's')
        self.assertNotEqual(r, 0); self.assertFalse(os.path.exists(os.path.join(self.t.name, 's', 'scene.json'))); self.assertFalse(os.path.exists(os.path.join(self.t.name, 's')))

    def test_it_makes_the_folder(self):
        r, t = self.run_(HALL, 'a/b/o.json'); self.assertEqual(r, 0, t); self.assertTrue(os.path.exists(os.path.join(self.t.name, 'a', 'b', 'o.json')))

    def test_a_texture_set_that_is_not_there(self):
        d = scenery.resolve(B.build(HALL))[0]
        with self.assertRaisesRegex(scenery.ScnError, 'no texture set'): scn_materials.picture(d, next(iter(d['materials'])), 'nope')


class Doors(unittest.TestCase):
    def test_a_palace_door_stands_in_its_portal(self):
        for seed in (0, 1, 2): self.assertEqual(str_walk.shut(scenery.assemble(scenery.Species(B.build({'style': 'courtyard_medina', 'build': 'palace', 'seed': seed})), 0)), [], seed)

    def test_a_pane_for_good_has_a_box_a_door_has_none(self):
        i = scenery.assemble(scenery.Species(B.build({'style': 'international', 'build': 'house'})), 0); panes = {z.id for z in i.pieces if z.role == 'panel' and not z.k.get('node')}
        self.assertTrue(any(m['name'] == 'collide.box' and m['piece'] in panes and m['size'][1] > 1.5 for m in i.marks()))
        i = scenery.assemble(scenery.Species(B.build({'style': 'viking_hall', 'build': 'house'})), 0); self.assertEqual(str_walk.shut(i), [])         # over a raised threshold


if __name__ == '__main__': unittest.main()

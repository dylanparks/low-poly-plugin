"""Seeded shapes: a number gives one object, always; entries don't move each other; ranges are kept; faults are named; copies are told from others; the command."""
import copy, json, os, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, '..', 'lib'), HERE]
from lowpoly import scenery, scn_vary as V  # noqa: E402
from scn_zoo import ZOO  # noqa: E402
try:
    from PIL import Image
    from lowpoly import scn_render
except ImportError: Image = None

BASE = os.path.join(HERE, '..', 'skills', 'lowpoly-scenery'); EXAMPLE = os.path.join(BASE, 'references', 'example-species.json'); EX = scenery.load(EXAMPLE)
ALL = dict(ZOO, example=EX, **{f[:-5]: scenery.load(os.path.join(BASE, 'examples', f)) for f in sorted(os.listdir(os.path.join(BASE, 'examples'))) if f.endswith('.json')})
TREE = {'name': 'Test', 'kind': 'tree', 'textures': {'regions': {'bark': {'rect': [0, 0, 0.25, 1], 'motif': 'bark'}}},
        'bases': {'b': {'pieces': [{'id': 'trunk', 'shape': 'tube', 'region': 'bark', 'length_m': 4, 'radius_m': 0.3, 'bend_deg': 10}, {'id': 'arm', 'shape': 'tube', 'region': 'bark', 'length_m': 1, 'radius_m': 0.1, 'on': 'trunk'}]}}}


def with_(**v): return dict(copy.deepcopy(TREE), **v)
def piece(d, i): return next(p for p in d['bases']['b']['pieces'] if p['id'] == i)


class Numbers(unittest.TestCase):
    def test_known_number(self):                                 # a change here changes every kept variety in every project
        d = V.variety(dict(TREE, vary={'auto': False, 'b/trunk': {'length_m': [0.5, 1.5]}}), 7); self.assertEqual((piece(d, 'trunk')['length_m'], d['seed']), KNOWN)

    def test_same_number_same_object(self):
        for n, s in ALL.items(): self.assertEqual(json.dumps(V.variety(s, 5)), json.dumps(V.variety(s, 5)), n)
        self.assertEqual(V.grow(EX, 9).mesh(), V.grow(EX, 9).mesh()); self.assertNotEqual(V.grow(EX, 9).mesh()['P'], V.grow(EX, 10).mesh()['P'])

    def test_nothing_changes_without_asking(self):
        for v in ({'vary': 'auto'}, {'varieties': [3, 4]}): self.assertEqual(scenery.assemble(scenery.Species(EX), 3).mesh(), scenery.assemble(scenery.Species(dict(EX, **v)), 3).mesh())
        before = json.dumps(EX); V.variety(EX, 1); self.assertEqual(before, json.dumps(EX))

    def test_varieties_are_sound(self):
        for n, s in ALL.items():
            for v in range(6): d = V.variety(s, v); self.assertNotIn('vary', d); self.assertEqual(scenery.validate(d), [], (n, v))

    def test_editing_one_entry_leaves_the_others(self):
        a = {'auto': False, 'b/trunk': {'length_m': [0.8, 1.2], 'bend_deg': [0.5, 2]}}; b = copy.deepcopy(a); b['b/trunk']['bend_deg'] = [1, 3]; b['b/arm'] = {'t': [-0.2, 0.2]}
        for v in range(9): x, y = V.variety(with_(vary=a), v), V.variety(with_(vary=b), v); self.assertEqual(piece(x, 'trunk')['length_m'], piece(y, 'trunk')['length_m'])

    def test_ranges_are_kept(self):
        L = [piece(V.variety(with_(vary={'auto': False, 'b/trunk': {'size': [0.5, 2]}}), v), 'trunk') for v in range(200)]
        self.assertTrue(all(2 <= p['length_m'] <= 8 for p in L)); self.assertLess(min(p['length_m'] for p in L), 2.2); self.assertGreater(max(p['length_m'] for p in L), 7.5)
        for p in L: self.assertAlmostEqual(p['length_m'] / p['radius_m'], 4 / 0.3, delta=0.2)          # one roll takes both: tall isn't thin
        r = V.variety(with_(vary={'auto': False, 'b/trunk': {'bend_deg': 1}}), 3); self.assertEqual(piece(r, 'trunk')['bend_deg'], 10)

    def test_props_stay_as_drawn(self): self.assertEqual([V.plan(dict(TREE, kind=k)) for k in ('prop', 'building')], [{}, {}]); self.assertTrue(V.plan(TREE)['b/trunk'])

    def test_faults(self):
        for v, want in (('yes', 'auto'), ({'b/trunc': {'t': 0}}, "did you mean 'b/trunk'"), ({'b/trunk': {'lenght_m': 1}}, "did you mean 'length_m'"), ({'b/trunk': {'length_m': [2, 1]}}, '[lo, hi]'), ({'b/trunk': {'length_m': [0, 1]}}, 'over 0'),
                        ({'b/trunk': {'chips': 1}}, "has no 'chips'"), ({'b/trunk': 3}, 'object'), ({'auto': 1}, 'true or false')):
            e = scenery.validate(with_(vary=v)); self.assertEqual(len(e), 1, (v, e)); self.assertIn(want, e[0])
        for v in ([-1], [1, 1], 'x', [1.5]): self.assertTrue(scenery.validate(with_(varieties=v)), v)


@unittest.skipUnless(Image, 'needs Pillow')
class Looks(unittest.TestCase):
    def test_a_turned_copy_is_the_same(self):
        sp = scenery.Species(EX); tex = scn_render.texture(sp); M = [scenery.assemble(sp, s).mesh() for s in range(3)]; t = dict(M[0], P=[(z, y, -x) for x, y, z in M[0]['P']]); a, b, c = V.looks(M[0], tex), V.looks(t, tex), V.looks(V.grow(EX, 40).mesh(), tex); same = V.sameness(M, tex)
        self.assertLess(V.distance(a, b), 0.05); self.assertLess(V.distance(a, b), same); self.assertGreater(V.distance(a, c), same)

    def test_a_species_with_one_look_says_so(self):
        r = V.choose(with_(vary={'auto': False}), 4, tries=6); self.assertEqual(len(r['kept']), 1); self.assertIn('differ enough', V.report(r))


@unittest.skipUnless(Image, 'needs Pillow')
class Command(unittest.TestCase):
    def lp(self, *a): r = subprocess.run([sys.executable, '-I', os.path.join(HERE, '..', 'lib', 'lowpoly', 'cli.py'), 'scn'] + list(a), capture_output=True, text=True, encoding='utf-8'); return r.returncode, r.stdout + r.stderr

    def test_pick_keep_export(self):
        with tempfile.TemporaryDirectory() as t:
            f = os.path.join(t, 's.json'); src = open(EXAMPLE, encoding='utf-8').read(); open(f, 'w', encoding='utf-8', newline='\n').write(src); o = os.path.join(t, 'o')
            c, out = self.lp('vary', f, '--count', '3', '--tries', '10', '--out', o); self.assertEqual(c, 0, out); self.assertEqual(sorted(os.listdir(o)), ['scenery.html', 'varieties.json', 'varieties.png']); one = open(os.path.join(o, 'varieties.json')).read(); self.lp('vary', f, '--count', '3', '--tries', '10', '--out', o); self.assertEqual(one, open(os.path.join(o, 'varieties.json')).read())
            self.assertEqual(self.lp('vary', f, '--keep', '7,3', '--out', o)[0], 0); self.assertEqual(scenery.load(f), dict(EX, varieties=[7, 3])); self.lp('vary', f, '--keep', '8', '--out', o); self.assertEqual(scenery.load(f)['varieties'], [8]); self.lp('vary', f, '--keep', '7,3', '--out', o)
            e = os.path.join(t, 'e'); c, out = self.lp('export', f, e); self.assertEqual(c, 0, out); n = scenery.slug(EX['name']); self.assertEqual([v['variety'] for v in json.load(open(os.path.join(e, n + '.scn.json')))['variants']], [7, 3])
            from lowpoly import gltf_io; self.assertEqual(len(gltf_io.scene_flat(gltf_io.read_scene(os.path.join(e, n + '_v00.gltf')))['T']), len(V.grow(EX, 7).mesh()['T']))
            for bad in (('--keep', 'x'), ('--keep', '1', '--count', '3'), ('--count', '0'), ('--size', '3')): self.assertEqual(self.lp('vary', f, *bad)[0], 2, bad)


KNOWN = (3.3431, 137736)

if __name__ == '__main__': unittest.main()

import json, os, sys, tempfile, unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'lib'))
from lowpoly import kit  # noqa: E402
from lowpoly.tools import scn_bundle  # noqa: E402


class Bundle(unittest.TestCase):
    """what the Unity importer is given: every place finds its file, its base and its seed"""
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(); f = os.path.join(cls.tmp.name, 'k.json')
        with open(f, 'w', encoding='utf-8') as fh: json.dump(kit.make('timber-house'), fh)
        s = {'scene_version': 1, 'name': 'Two walls', 'things': [{'id': 'a', 'species': 'k.json', 'base': 'wall-door', 'at': [0, 0], 'state': {'door': 'open'}}, {'id': 'b', 'species': 'k.json', 'base': 'wall', 'at': [4, 0], 'yaw_deg': 90}]}
        cls.scene = os.path.join(cls.tmp.name, 's.json')
        with open(cls.scene, 'w', encoding='utf-8') as fh: json.dump(s, fh)
        cls.out = os.path.join(cls.tmp.name, 'out'); cls.path = scn_bundle.bundle(cls.scene, cls.out)
        with open(cls.path, encoding='utf-8') as fh: cls.b = json.load(fh)

    @classmethod
    def tearDownClass(cls): cls.tmp.cleanup()

    def test_every_place_has_its_file(self):
        self.assertEqual((self.b['kind'], len(self.b['places'])), ('scene', 2))
        for p in self.b['places']:
            side = os.path.join(self.out, self.b['species'][p['species']])
            with open(side, encoding='utf-8') as fh: d = json.load(fh)
            v = [v for v in d['variants'] if (v['base'], v['seed']) == (p['base'], p['seed'])]; self.assertEqual(len(v), 1, p['id'])
            for f in v[0]['files']: self.assertTrue(os.path.exists(os.path.join(os.path.dirname(side), f)))

    def test_states_are_numbers_by_the_nodes_own_names(self):
        a, b = self.b['places']; self.assertEqual(b['state'], {}); self.assertEqual(len(a['state']), 1)
        with open(os.path.join(self.out, self.b['species'][a['species']]), encoding='utf-8') as fh: n = [n for x in json.load(fh)['bases'] if x['id'] == a['base'] for n in x['nodes'] if n['move']]
        self.assertEqual(a['state'], {n[0]['name']: max(n[0]['range'], key=abs)})


if __name__ == '__main__': unittest.main()

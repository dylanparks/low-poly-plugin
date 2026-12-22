"""The character viewer's page carries what the character file asks for: python3 -m unittest discover -s tests"""
import base64, json, os, re, struct, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(ROOT, 'lib'))
import box_quadruped as bq  # noqa: E402
from lowpoly import gltf_io  # noqa: E402
from test_gltf_roundtrip import data, png  # noqa: E402

BOX = [0.5, 0.0, 1.0, 0.61]


class Shade(unittest.TestCase):
    """a morph option's shade maps reach the page as pictures, and a character without any still opens"""

    def page(self, shade):
        with tempfile.TemporaryDirectory() as tmp:
            A, _ = gltf_io.read_gltf(bq.write(os.path.join(tmp, 'raw.gltf'), {'walk': lambda u: {'head': (bq.qx(0.3 * u), None)}}))
            s = A['subs'][0]; n = len(base64.b64decode(s['v'])) // 64
            s['morphs'] = [{'name': m, 'd': base64.b64encode(struct.pack('<%df' % (3 * n), *([d, 0.0, 0.0] * n))).decode()} for m, d in (('narrow', -0.01), ('wide', 0.01))]
            A['tex'] = ['skin']; path = os.path.join(tmp, 'box.gltf'); gltf_io.write_gltf(A, path, png(os.path.join(tmp, 't.png'), (90, 80, 70)))
            o = {'id': 'w', 'label': 'Width', 'type': 'morph', 'min': -1, 'max': 1, 'default': 0, 'below': 'narrow', 'above': 'wide'}
            cfg = {'options': [o]}; want = {}
            if shade:
                for end, v in (('below', 100), ('above', 150)): want[end] = data(png(os.path.join(tmp, end + '.png'), (v, v, v)))
                o['shade'] = {'below': 'below.png', 'above': 'above.png'}; cfg['shade'] = {'box': BOX, 'range': 0.5, 'falloff': [0.8, 1.0, 1.3]}
            json.dump(cfg, open(os.path.join(tmp, 'box.character.json'), 'w'))
            subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'lib', 'lowpoly', 'tools', 'character_view.py'), path, tmp], check=True, capture_output=True)
            html = open(os.path.join(tmp, 'character.html'), encoding='utf-8').read()
        return json.loads(re.search(r'^const DATA = (.*);$', html, re.M).group(1)), want

    def test_maps_are_embedded(self):
        D, want = self.page(True); self.assertEqual(D['shade']['box'], BOX)
        for end, raw in want.items():
            head, b64 = D['options'][0]['shade'][end].split(','); self.assertEqual(head, 'data:image/png;base64'); self.assertEqual(base64.b64decode(b64), raw)

    def test_without_maps(self):
        D, _ = self.page(False); self.assertIsNone(D['shade']); self.assertNotIn('shade', D['options'][0])


if __name__ == '__main__': unittest.main()

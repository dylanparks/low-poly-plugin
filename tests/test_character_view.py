"""The character viewer's page carries what the character file asks for: python3 -m unittest discover -s tests"""
import base64, json, os, re, struct, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(ROOT, 'lib'))
import box_quadruped as bq  # noqa: E402
from lowpoly import gltf_io  # noqa: E402
from test_gltf_roundtrip import data, png  # noqa: E402

BOX = [0.5, 0.0, 1.0, 0.61]


def shown(html):
    """the page's data, with what several choices share put back where it is used"""
    D = json.loads(re.search(r'^const DATA = (.*);$', html, re.M).group(1)); S = D.pop('shared')
    def put(x): return {k: put(v) for k, v in x.items()} if isinstance(x, dict) else [put(v) for v in x] if isinstance(x, list) else S[int(x[1:])] if isinstance(x, str) and re.match(r'@\d+$', x) else x
    return put(D)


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
        return shown(html), want

    def test_maps_are_embedded(self):
        D, want = self.page(True); self.assertEqual(D['shade']['box'], BOX)
        for end, raw in want.items():
            head, b64 = D['options'][0]['shade'][end].split(','); self.assertEqual(head, 'data:image/png;base64'); self.assertEqual(base64.b64decode(b64), raw)

    def test_without_maps(self):
        D, _ = self.page(False); self.assertIsNone(D['shade']); self.assertNotIn('shade', D['options'][0])



class Dyes(unittest.TestCase):
    """a color option, apart from the design it recolours: its mask and every design's share of it reach the page, after the tones'"""

    def test_color_apart_from_design(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = bq.write(os.path.join(tmp, 'box.gltf'), {'walk': lambda u: {'head': (bq.qx(0.3 * u), None)}}); A, _ = gltf_io.read_gltf(path)
            A['tex'] = ['skin']; gltf_io.write_gltf(A, path, png(os.path.join(tmp, 't.png'), (90, 80, 70)))
            grey = lambda n, v: data(png(os.path.join(tmp, n), (v, v, v))); skin, cloth, one, two = grey('skin.png', 10), grey('cloth.png', 20), grey('one.png', 30), grey('two.png', 40)
            design = lambda n: {'label': n, 'attach': {'model': 'box.gltf', 'overlay': n + '.png', 'mask_overlays': ['', n + '.png']}}
            dyes = [{'label': 'Madder', 'color': [98, 33, 27]}, {'label': 'Woad', 'color': [39, 54, 75]}]
            cfg = {'options': [{'id': 'top', 'label': 'Top', 'type': 'style', 'default': 0, 'choices': [design('one'), design('two')]},
                               {'id': 'skin', 'label': 'Skin', 'type': 'tone', 'mask': 'skin.png', 'painted': [206, 156, 124], 'default': .3, 'ramp': [[238, 204, 179], [48, 34, 26]]},
                               {'id': 'top_color', 'label': 'Top color', 'type': 'color', 'mask': 'cloth.png', 'painted': [161, 146, 123], 'default': 1, 'choices': dyes}]}
            json.dump(cfg, open(os.path.join(tmp, 'box.character.json'), 'w'))
            subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'lib', 'lowpoly', 'tools', 'character_view.py'), path, tmp], check=True, capture_output=True)
            html = open(os.path.join(tmp, 'character.html'), encoding='utf-8').read()
        D = shown(html); raw = lambda u: base64.b64decode(u.split(',')[1])
        self.assertEqual([raw(m) for m in D['masks']], [skin, cloth]); mesh = D['options'][0]['choices'][0]['attach']['v']; self.assertEqual(html.count(mesh), 1)
        self.assertEqual([[raw(m) if m else '' for m in c['attach']['mask_overlays']] for c in D['options'][0]['choices']], [['', one], ['', two]])
        self.assertEqual(D['options'][2]['choices'], dyes); self.assertEqual(D['options'][2]['default'], 1)


    def test_the_page_draws_every_mask_a_dressed_character_has(self):
        """skin, hair, top, bottom, shoes, belt: six masks and the base, within the eight texture units every WebGL has"""
        page = open(os.path.join(ROOT, 'lib', 'lowpoly', 'tools', 'character_page.html'), encoding='utf-8').read()
        n = int(re.search(r'\bNT = (\d+)', page).group(1)); self.assertEqual(n, 6); self.assertLessEqual(n + 2, 8)



class Off(unittest.TestCase):
    """an option another one turns off: the rule is in the character file, so the page and a game follow the same one"""

    def test_a_belt_needs_something_to_hold_up(self):
        from lowpoly import layers
        belt = {'id': 'belt', 'type': 'style', 'default': 1, 'off_with': {'bottom': [6]}}
        self.assertFalse(layers.is_off(belt, {'bottom': 0, 'belt': 3})); self.assertTrue(layers.is_off(belt, {'bottom': 6, 'belt': 3})); self.assertFalse(layers.is_off({'id': 'top'}, {'bottom': 6}))
        page = open(os.path.join(ROOT, 'lib', 'lowpoly', 'tools', 'character_page.html'), encoding='utf-8').read()
        self.assertIn("filter(o => !off(o)).map(o => o.choices[VAL[o.id]])", page)


if __name__ == '__main__': unittest.main()

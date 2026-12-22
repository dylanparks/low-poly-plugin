"""A read and a write of a glTF keep what a build added after the plugin's own write: python3 -m unittest discover -s tests"""
import json, os, struct, sys, tempfile, unittest, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'lib'))
import box_quadruped as bq  # noqa: E402
from lowpoly import gltf_io  # noqa: E402

EVENTS = [{'t': 0.5, 'effect': 'dust', 'pos': [0, 0, 1]}]
CURVES = {'emissive': [[0, 1.0], [1, 0.0]]}
SCALE = [(0.0, 1.0), (0.6, 0.5), (1.2, 0.01)]                 # seconds, uniform scale


def png(path, rgb):
    ch = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    open(path, 'wb').write(b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', 1, 1, 8, 2, 0, 0, 0))
                           + ch(b'IDAT', zlib.compress(b'\0' + bytes(rgb))) + ch(b'IEND', b''))
    return path


def data(path): return open(path, 'rb').read()
def doc(path): return json.load(open(path, encoding='utf-8'))


def decorate(path, emissive):
    """add the fields the plugin's writer has no input for, the way an asset's build script does"""
    d = doc(path); m = d['materials'][0]; binp = os.path.join(os.path.dirname(path), d['buffers'][0]['uri'])
    d['images'].append({'uri': os.path.basename(emissive)}); d['textures'].append({'source': 1, 'sampler': 0})
    m.update(emissiveTexture={'index': 1}, emissiveFactor=[1.0, 0.5, 0.25], alphaMode='BLEND', doubleSided=True,
             extensions={'KHR_materials_emissive_strength': {'emissiveStrength': 2.0}})
    m['pbrMetallicRoughness']['baseColorFactor'] = [1.0, 1.0, 1.0, 0.72]
    d['extensionsUsed'] = ['KHR_materials_emissive_strength']
    d['extras']['credit'] = 'a note'; d['extras']['lowpoly']['tier'] = 'spectral'
    an = next(a for a in d['animations'] if a['name'] == 'death'); an['extras'].update(events=EVENTS, material=CURVES)
    buf = bytearray(data(binp))
    for vals, typ in (([t for t, _ in SCALE], 'SCALAR'), ([s for _, s in SCALE for _k in range(3)], 'VEC3')):
        while len(buf) % 4: buf.append(0)
        d['bufferViews'].append({'buffer': 0, 'byteOffset': len(buf), 'byteLength': 4 * len(vals)})
        buf.extend(struct.pack('<%df' % len(vals), *vals))
        d['accessors'].append({'bufferView': len(d['bufferViews']) - 1, 'componentType': 5126, 'count': len(SCALE), 'type': typ})
    d['accessors'][-2].update(min=[0.0], max=[1.2])
    an['samplers'].append({'input': len(d['accessors']) - 2, 'output': len(d['accessors']) - 1, 'interpolation': 'LINEAR'})
    an['channels'].append({'sampler': len(an['samplers']) - 1, 'target': {'node': bq.BONES.index('head'), 'path': 'scale'}})
    d['buffers'][0]['byteLength'] = len(buf); open(binp, 'wb').write(bytes(buf))
    json.dump(d, open(path, 'w', encoding='utf-8'))


class RoundTrip(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.tmp = t.name
        self.src = os.path.join(self.tmp, 'src'); self.dst = os.path.join(self.tmp, 'dst'); os.mkdir(self.src); os.mkdir(self.dst)
        self.path = os.path.join(self.src, 'box.gltf')
        nod = lambda u: {'head': (bq.qx(0.3 * u), None)}
        A, _ = gltf_io.read_gltf(bq.write(os.path.join(self.tmp, 'raw.gltf'), {'death': nod, 'walk': nod}))
        A['tex'] = ['skin']; gltf_io.write_gltf(A, self.path, png(os.path.join(self.tmp, 't.png'), (90, 80, 70)))

    def check(self, path):
        d = doc(path); m = d['materials'][0]; here = os.path.dirname(path)
        img = lambda ref: data(os.path.join(here, d['images'][d['textures'][ref['index']]['source']]['uri']))
        self.assertEqual(img(m['emissiveTexture']), data(self.emissive))
        self.assertEqual(img(m['pbrMetallicRoughness']['baseColorTexture']), data(os.path.join(self.tmp, 't.png')))
        self.assertEqual((m['emissiveFactor'], m['alphaMode'], m['doubleSided']), ([1.0, 0.5, 0.25], 'BLEND', True))
        self.assertEqual(m['pbrMetallicRoughness']['baseColorFactor'], [1.0, 1.0, 1.0, 0.72])
        self.assertEqual(m['extensions'], {'KHR_materials_emissive_strength': {'emissiveStrength': 2.0}})
        self.assertEqual(d['extensionsUsed'], ['KHR_materials_emissive_strength'])
        self.assertEqual((d['extras']['credit'], d['extras']['lowpoly']['tier']), ('a note', 'spectral'))
        by = {a['name']: a for a in d['animations']}
        self.assertEqual((by['death']['extras']['events'], by['death']['extras']['material']), (EVENTS, CURVES))
        self.assertEqual(set(by['walk']['extras']), {'duration'})
        self.assertFalse([c for c in by['walk']['channels'] if c['target']['path'] == 'scale'])
        ch, = [c for c in by['death']['channels'] if c['target']['path'] == 'scale']
        self.assertEqual(d['nodes'][ch['target']['node']]['name'], 'head')
        _, bufs, _ = gltf_io._load(path); s = by['death']['samplers'][ch['sampler']]
        got = [(t[0],) + v for t, v in zip(gltf_io._accessor(d, bufs, s['input']), gltf_io._accessor(d, bufs, s['output']))]
        for g, (t, v) in zip(got, SCALE):
            for a, b in zip(g, (t, v, v, v)): self.assertAlmostEqual(a, b, places=5)
        self.assertEqual(len(got), len(SCALE))

    def decorated(self):
        self.emissive = png(os.path.join(self.src, 'glow.png'), (255, 200, 0)); decorate(self.path, self.emissive)

    def test_added_fields_survive(self):
        self.decorated(); out = os.path.join(self.dst, 'out.gltf')
        A, tex = gltf_io.read_gltf(self.path); gltf_io.write_gltf(A, out, tex); self.check(out)
        A, tex = gltf_io.read_gltf(out); gltf_io.write_gltf(A, out, tex); self.check(out)      # again, over itself

    def test_spring_bake_keeps_them(self):
        from lowpoly import spring_bake
        self.decorated(); cfg = os.path.join(self.tmp, 'springs.json'); out = os.path.join(self.dst, 'baked.gltf')
        json.dump({'chains': [{'bones': ['chest', 'head']}]}, open(cfg, 'w'))
        spring_bake.bake_file(self.path, cfg, out); self.check(out)

    def test_plain_model_is_unchanged(self):
        A, tex = gltf_io.read_gltf(self.path); self.assertNotIn('keep', A)
        self.assertEqual(set(A['anims']['death']), {'d', 'k'})
        out = os.path.join(self.dst, 'box.gltf'); gltf_io.write_gltf(A, out, tex)
        for e in ('.gltf', '.bin', '.png'): self.assertEqual(data(out[:-5] + e), data(self.path[:-5] + e))


if __name__ == '__main__': unittest.main()

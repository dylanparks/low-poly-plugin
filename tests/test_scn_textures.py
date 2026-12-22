"""The generated scenery textures: each meets its class's ranges, tiles where it says so, keeps the frame's promises at any size, and takes every season."""
import math, os, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'lib'))
from lowpoly import scenery, scn_textures as T  # noqa: E402
try: from PIL import Image
except ImportError: Image = None
CUT = [m for m, k in T.MOTIFS.items() if k['cut']]


def small(m, n=48): w, h = T.MOTIFS[m]['size']; k = n / max(w, h); return int(w * k), int(h * k)


@unittest.skipUnless(Image, 'needs Pillow')
class Textures(unittest.TestCase):
    def test_targets(self):
        """the module's own check, on the motifs as sampled (seed 0)"""
        rows = T.check(); self.assertEqual([r for r in rows if not r[5]], []); self.assertEqual({r[0] for r in rows}, set(T.MOTIFS))

    def test_another_seed_is_the_same_kind(self):
        """seeds 1 and 2: another drawing, and at most a hair outside one range in fifty"""
        out = n = 0
        for m, k in T.MOTIFS.items():
            a = T.paint(m, k['size'])
            for s in (1, 2):
                im = T.paint(m, k['size'], seed=s); self.assertNotEqual(im.tobytes(), a.tobytes(), m); d = T.measure(im)
                for name, (lo, hi) in T.targets(m).items(): n += 1; out += not lo <= d[name] <= hi; self.assertTrue(lo - .1 * max(.1, hi - lo) <= d[name] <= hi + .1 * max(.1, hi - lo), (m, s, name, d[name], lo, hi))
        self.assertLess(out, n / 50.0)

    def test_a_leaf_pad_has_a_light_top_and_a_dark_underside(self):
        def tone(l):
            im = T.paint('leaf_pad', (96, 96), {}, {'light': l}, 3); q = [sum(p[:3]) for p in im.getdata() if p[3] > 127]; return len(q), sum(q) / len(q)
        (n, a), (m, b) = tone(.72), tone(.36); self.assertEqual(n, m); self.assertGreater(a, b * 1.12)

    def test_a_lily_pad_is_whole_but_for_its_notch(self):
        im = T.paint('lily_pad', (96, 96), {}, {'turn': 0}, 3); al = im.getchannel('A'); r = 25
        ring = [al.getpixel((int(48 + r * math.cos(math.radians(d))), int(48 + r * math.sin(math.radians(d))))) > 127 for d in range(0, 360, 5)]
        self.assertFalse(ring[0]); self.assertTrue(all(ring[6:-6]))

    def test_a_leaf_pad_thins_out_to_its_edge(self):
        """solid in the middle, half gone two thirds out, only stray leaves at the end: no hard outline"""
        for m in ('leaf_pad', 'leaf_pad_lobed'):
            for s in range(4):
                al = T.paint(m, (192, 192), seed=s).getchannel('A'); C = []
                for lo, hi in ((.05, .20), (.28, .34), (.37, .42)):
                    q = [al.getpixel((x, y)) > 127 for x in range(192) for y in range(192) if lo <= math.hypot(x - 95.5, y - 95.5) / 192 < hi]; C.append(sum(q) / len(q))
                self.assertGreater(C[0], .9, (m, s)); self.assertTrue(.35 < C[1] < .9, (m, s, C)); self.assertTrue(.03 < C[2] < .4, (m, s, C))

    def test_a_dense_bough_ends_in_sprigs(self):
        """thick in the middle; along the two outer edges sprigs with gaps between them, not a line"""
        for s in range(4):
            al = T.paint('needles_dense', (192, 192), seed=s).getchannel('A'); on = lambda x0, x1, y0, y1: sum(al.getpixel((x, y)) > 127 for x in range(x0, x1) for y in range(y0, y1)) / float((x1 - x0) * (y1 - y0))
            self.assertGreater(on(60, 130, 70, 140), .95, s); self.assertTrue(.05 < on(40, 175, 14, 26) < .75, (s, on(40, 175, 14, 26))); self.assertTrue(.05 < on(166, 178, 20, 150) < .75, (s, on(166, 178, 20, 150)))

    def test_the_check_sees_a_bad_picture(self):
        with tempfile.TemporaryDirectory() as d:
            Image.new('RGBA', (128, 128), (60, 200, 40, 255)).save(os.path.join(d, 'cluster.png'))                                        # a flat, bright, solid square
            im = T.paint('blades', (128, 128)); im.paste((0, 0, 0, 0), (0, 124, 128, 128)); im.save(os.path.join(d, 'blades.png'))        # no foot, black under the clear texels
            im = T.paint('bark', (64, 128)).convert('RGB');                                                                               # paler to one side: a seam
            im = Image.composite(im, Image.new('RGB', im.size, (190, 180, 160)), Image.linear_gradient('L').rotate(90).resize(im.size)); im.save(os.path.join(d, 'bark.png'))
            bad = {(r[0], r[1]) for r in T.check(d) if not r[5]}
        self.assertTrue({('cluster', 'clear'), ('cluster', 'reach'), ('cluster', 'contrast'), ('cluster', 'saturation'), ('blades', 'root'), ('bark', 'seam_u')} <= bad, bad); self.assertEqual({m for m, _ in bad}, {'cluster', 'blades', 'bark'})

    def test_known_and_kept(self):
        """the same words give the same picture, and a caller may draw on what it gets"""
        a = T.paint('ivy', (64, 64), {'from': 'rust'}, {'leaf': .12}, 5); b = a.tobytes(); a.paste((1, 2, 3, 4), (0, 0, 64, 64)); T._painted.cache_clear(); self.assertEqual(T.paint('ivy', (64, 64), {'from': 'rust'}, {'leaf': .12}, 5).tobytes(), b)

    def test_every_size(self):
        """8 px to a lopsided 128 x 32: the size asked for, something to see, the foot of a spray solid, its sides not cut"""
        for m, k in T.MOTIFS.items():
            for size in ((8, 8), (16, 128), (32, 32), (128, 32)):
                im = T.paint(m, size, seed=3); self.assertEqual((im.mode, im.size), ('RGBA', size), m); self.assertGreater(max(im.getchannel('A').tobytes()), 200, (m, size))
                if not k['cut']: self.assertEqual(im.getchannel('A').getextrema(), (255, 255), m)
        for m in CUT:
            for s in range(4):
                w, h = T.MOTIFS[m]['size']; im = T.paint(m, (w, h), seed=s); A = im.getchannel('A')
                if T.MOTIFS[m]['frame'] == 'spray': self.assertEqual(T.measure(im)['root'], 1, (m, s)); side = max(sum(a > 127 for a in A.crop((x, 0, x + 1, h * 9 // 10)).tobytes()) for x in (0, w - 1)); self.assertLessEqual(side, 6, (m, s))
                elif T.MOTIFS[m]['frame'] == 'corner': self.assertEqual(T.measure(im)['corner'], 1, (m, s)); self.assertLess(max(max(A.crop(b).tobytes()) for b in ((0, 0, w, 1), (w - 1, 0, w, h))), 128, (m, s))
                else: self.assertLess(max(max(A.crop(b).tobytes()) for b in ((0, 0, w, 1), (0, h - 1, w, h), (0, 0, 1, h), (w - 1, 0, w, h))), 128, (m, s))

    def test_leaves_are_shapes_not_noise(self):
        """dark at the hub, light at the tips, so that a flat card has depth; and every broadleaf holds near-black and lit texels"""
        for m in ('cluster', 'cluster_round', 'cluster_lobed', 'cluster_narrow'):
            im = T.paint(m, (128, 128)); px = [p for p in im.getdata() if p[3] > 200]; Y = sorted(sum(p[:3]) / 3 for p in px); self.assertLess(Y[len(Y) // 20], 45, m); self.assertGreater(Y[-len(Y) // 20], 105, m)
            g = im.convert('L'); mean = lambda lo, hi: (lambda v: sum(v) / len(v))([g.getpixel((x, y)) for x in range(128) for y in range(128) if lo <= ((x - 63.5) ** 2 + (y - 63.5) ** 2) ** .5 / 128 < hi and im.getpixel((x, y))[3] > 200]); self.assertLess(mean(0, .12), mean(.24, .40), m)

    def test_seasons(self):
        for p, k in T.PALETTES.items():
            self.assertLessEqual(set(k['colours']), set(T.PALETTE), p)
            for m in ('cluster', 'whorl', 'frond', 'blades', 'flowers', 'moss', 'bark', 'stone', 'crystal'): self.assertLess(T.measure(T.paint(m, small(m), {'from': p}))['matte_off'] or 0, 60, (p, m))
        see = lambda m, p: T.measure(T.paint(m, (128, 128), {'from': p})); a = {p: see('cluster', p) for p in T.PALETTES if not p.startswith('gem')}
        self.assertGreater(a['dead']['clear'], a['olive']['clear'] + .05); self.assertGreater(a['snow']['value'], a['olive']['value'] + .1); self.assertGreater(a['snow']['value'], a['frost']['value']); self.assertLess(a['snow']['saturation'], .3); self.assertLess(a['rust']['hue'], a['autumn']['hue']); self.assertLess(a['autumn']['hue'], 50); self.assertGreater(a['jungle']['hue'], a['olive']['hue']); self.assertLess(a['swamp']['saturation'], .3)
        for b in ('temperate', 'jungle', 'swamp', 'desert', 'autumn', 'snow'):                                     # each inside its biome's ranges in profiles/scn
            R = scenery.fx.json.load(open(os.path.join(HERE, '..', 'lib', 'lowpoly', 'profiles', 'scn', 'biome-%s.json' % b)))['ranges']; d = a[{'temperate': 'olive'}.get(b, b)]
            for n in ('hue', 'saturation', 'value'): lo, hi = R['tree.' + n]; self.assertTrue(lo <= d[n] <= hi, (b, n, d[n], lo, hi))
        self.assertEqual(T.colours({'from': 'rust', 'leaf': '#010203'})[0]['leaf'], (1, 2, 3)); self.assertRaises(KeyError, T.colours, {'from': 'mauve'}); self.assertRaises(KeyError, T.paint, 'bark', (8, 8), None, {'ridge': 3})

    def test_in_a_species(self):
        """a season as a set, faults in palette and args, and the whole atlas"""
        s = {'name': 'Tex Test', 'kind': 'bush', 'textures': {'size': [128, 128], 'palette': {'leaf': '#446688'}, 'sets': {'cold': {'palette': {'from': 'snow'}, 'flags': ['snow']}, 'red': {'palette': {'leaf': '#884422'}}},
             'regions': {'b': {'rect': [0, 0, .25, 1], 'motif': 'bark', 'args': {'moss': .4}}, 'l': {'rect': [.25, 0, 1, .75], 'motif': 'cluster'}}}, 'bases': {'a': {'pieces': [{'id': 't', 'shape': 'tube', 'region': 'b', 'length_m': 1, 'radius_m': .05}]}}}
        self.assertEqual(scenery.validate(s), []); d = scenery.resolve(s)[0]; a, b, c = (T.atlas(d, k) for k in (None, 'cold', 'red')); self.assertEqual(a.size, (128, 128)); self.assertEqual(len({x.tobytes() for x in (a, b, c)}), 3); self.assertGreater(T.measure(b)['value'], T.measure(a)['value'])
        self.assertEqual(a.crop((0, 0, 32, 128)).tobytes(), T.paint('bark', (32, 128), {'leaf': '#446688'}, {'moss': .4}, 0).tobytes())
        s['textures']['palette']['from'] = 'autum'; s['textures']['regions']['b']['args'] = {'mos': 1, 'ridges': 'six'}; e = ' | '.join(scenery.validate(s))
        for w in ("did you mean 'autumn'", 'args.mos', 'args.ridges: a number'): self.assertIn(w, e)

    def test_glass(self):
        A = T.paint('crystal', (32, 64), None, {'alpha': .7}).getchannel('A').getextrema(); self.assertGreaterEqual(A[0], 170); self.assertLess(A[0], 200); self.assertLessEqual(A[1], 255)

    def test_region_palette_and_seed(self):
        reg = lambda **k: dict({'rect': [0, 0, 1, 1], 'motif': 'bark'}, **k); d = lambda *R: {'textures': {'size': [128, 128], 'regions': {'r%d' % i: r for i, r in enumerate(R)}}}
        from lowpoly import scenery
        def pic(r): x = d(r); x.update(name='T', kind='rock', bases={'a': {'pieces': [{'shape': 'hull', 'region': 'r0'}]}}); return T.atlas(scenery.Species(x).d)
        a, b, c = pic(reg()), pic(reg(seed=5)), pic(reg(palette={'bark': '#aa3322', 'bark_light': '#dd6644', 'bark_dark': '#661100'})); self.assertNotEqual(a.tobytes(), b.tobytes()); self.assertGreater(T.measure(c)['saturation'], T.measure(a)['saturation'] + .2); self.assertEqual(a.tobytes(), pic(reg()).tobytes())


if __name__ == '__main__': unittest.main()

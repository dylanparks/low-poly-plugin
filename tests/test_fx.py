"""The effect descriptor, its simulation contract, the blends and the lp fx commands: python3 -m unittest discover -s tests"""
import copy, json, math, os, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'lib'))
from lowpoly import fx  # noqa: E402
from lowpoly.fx import CH, Sim, rnd  # noqa: E402
try: import PIL  # noqa: F401
except ImportError: PIL = None
SAMPLE = os.path.join(HERE, '..', 'skills', 'lowpoly-effects', 'examples', 'hearth-dart.json')


def one(layer=None, **k):
    """an effect of one plain layer: constant alpha, no spin, one instance living a second"""
    l = dict({'alpha_curve': 1, 'angle': 0, 'life_s': 1.0}, **(layer or {}))
    return dict({'name': 't', 'family': 'spell', 'duration_s': 2.0, 'layers': [l]}, **k)


def only(e, t, **k):
    items = Sim(e, **k).state(t); assert len(items) == 1, items; return items[0]


class Random(unittest.TestCase):
    """known answers: a port that gives these numbers draws the same effects"""
    def test_known(self):
        for args, h in (((0, 0, 0, 0), 4171267304), ((1, 2, 3, 4), 4025014440), ((4294967295, 31, 100000, 42), 263755047)):
            self.assertEqual(fx.hash32(*args), h, args); self.assertEqual(rnd(*args), (h >> 8) / 16777216.0)
        self.assertEqual([fx.mix(x) for x in (0, 1, 0xFFFFFFFF)], [0, 1364076727, 2180083513])        # murmur3's 32-bit finaliser

    def test_even(self):
        for axis in range(4):                             # uniform and uncorrelated along each argument
            v = [rnd(*[k if a == axis else 3 for a in range(4)]) for k in range(4000)]
            self.assertAlmostEqual(sum(v) / 4000, 0.5, delta=0.02); self.assertAlmostEqual(sum((x - .5) ** 2 for x in v) / 4000, 1 / 12., delta=0.005)
            self.assertLess(abs(sum((a - .5) * (b - .5) for a, b in zip(v, v[1:])) / 4000), 0.005)

    def test_channels_are_distinct(self):
        v = [x for k, x in vars(CH).items() if k.isupper()]; self.assertEqual(len(v), len(set(v)))
        self.assertTrue(all(not CH.FORCE <= x < CH.FORCE + 8 for x in v if x != CH.FORCE))


class Timing(unittest.TestCase):
    def test_same_in_any_order(self):
        e = fx.load(SAMPLE); ts = [0.1, 0.55, 0.9, 1.0, 1.6]; a = [Sim(e, 5).state(t) for t in ts]; s = Sim(e, 5); b = [s.state(t) for t in reversed(ts)][::-1]
        self.assertEqual(a, b); self.assertNotEqual(a, [Sim(e, 6).state(t) for t in ts])

    def test_counts(self):
        s = Sim(one({'emit': {'burst': 17}})); self.assertEqual((len(s.state(0)), len(s.state(0.999)), len(s.state(1.0))), (17, 17, 0))
        s = Sim(one({'emit': {'rate': 40, 'for_s': 0.5, 'jitter': 0}, 'life_s': 5}, duration_s=6)); self.assertEqual(s.total(), {'sprite_0': 20})
        self.assertEqual([len(s.state(t)) for t in (0, 0.0251, 0.249, 0.51, 4.9)], [1, 2, 10, 20, 20])
        s = Sim(one({'emit': {'rate': 40, 'for_s': 0.5}, 'life_s': 5}, duration_s=6)); self.assertEqual(len(s.state(1)), 20)     # jittered births, the same number
        s = Sim(one({'emit': {'burst': 3, 'stagger_s': 0.1}, 'life_s': 0.25})); self.assertEqual([len(s.state(t)) for t in (0, .11, .21, .26, .36, .46)], [1, 2, 3, 2, 1, 0])

    def test_steady_rate(self):
        e = one({'emit': {'rate': 30}, 'life_s': [0.5, 1.5]}, loop='until_stopped'); s = Sim(e)
        n = [len(s.state(50 + k * 0.37)) for k in range(200)]; self.assertAlmostEqual(sum(n) / 200.0, 30, delta=2)              # rate x mean life, far into a loop

    def test_repeat_gaps(self):
        e = one({'emit': {'burst': 1}, 'life_s': 0.01, 'repeat': {'every': [0.4, 0.8]}}, loop='until_stopped'); l = Sim(e, 3).layers[0]
        w = [l.window(c) for c in range(500)]; g = [b - a for a, b in zip(w, w[1:])]
        self.assertGreaterEqual(min(g), 0.4); self.assertLessEqual(max(g), 0.8); self.assertGreater(max(g) - min(g), 0.3)
        s = Sim(one({'emit': {'burst': 4}, 'life_s': 0.1, 'repeat': {'every': 0.3, 'count': 3}})); self.assertEqual(s.total(), {'sprite_0': 12})
        self.assertEqual([len(s.state(t)) for t in (.05, .2, .35, .65, .95)], [4, 0, 4, 4, 0])

    def test_stages_and_mover(self):
        s = Sim(fx.load(SAMPLE), 0, fx.StandRig((0, 0.98, 6.82))); a, b = s.stages['travel'][:2]                    # from the hand: (0.38, 0, 6.5) away
        self.assertAlmostEqual(a, 0.5); self.assertAlmostEqual(b - a, math.hypot(0.38, 6.5) / 13, places=9); self.assertAlmostEqual(s.stages['hit'][0], b)
        self.assertEqual(s.socket('dart', 0.2)[0], fx.StandRig.AT['hand_r']); self.assertAlmostEqual(math.dist(s.socket('dart', b)[0], (0, 0.98, 6.82)), 0, places=9)
        self.assertAlmostEqual(s.socket('dart', (a + b) / 2)[0][1], 0.98 + 0.25, places=9)                          # the arc's top
        self.assertEqual([c['t'] for c in s.cues()], [0.5, b, b]); self.assertLessEqual(s.end(), 3.0)

    def test_stop(self):
        e = one({'emit': {'rate': 50}, 'life_s': 0.5}, loop='until_stopped'); e['layers'].append({'id': 'ring', 'primitive': 'ring', 'life_s': 'hold', 'fade_s': [0.1, 0.4]})
        e['stages'] = [{'name': 'run'}, {'name': 'out', 'after': 'stop', 'duration_s': 0.2}]; e['layers'].append({'id': 'bye', 'stage': 'out', 'emit': {'burst': 2}, 'life_s': 0.3})
        s = Sim(e, stop_s=2.0); self.assertEqual(s.live(1.9)['ring'], 1); self.assertEqual(s.live(2.6), {'sprite_0': 0, 'ring': 0, 'bye': 0})
        self.assertEqual((s.live(1.99)['bye'], s.live(2.01)['bye']), (0, 2)); self.assertAlmostEqual(next(i for i in s.state(2.2) if i['id'] == 'ring')['alpha'], 0.5)
        self.assertEqual(Sim(e).end(), fx.INF); self.assertAlmostEqual(s.end(), 2.5)

    def test_prewarm_detail_desync(self):
        e = one({'emit': {'rate': 20}, 'life_s': 1, 'detail_min': 0.5}, loop='until_stopped', prewarm_s=2); self.assertEqual(len(Sim(e).state(0)), 20)
        self.assertEqual(Sim(e, detail=0.4).state(1), []); e = one({'emit': {'rate': 20}}, loop='until_stopped', desync={'first_delay': [0.5, 3]})
        d = [Sim(e, k).layers[0].start for k in range(40)]; self.assertTrue(0.5 <= min(d) < 1 and 2.5 < max(d) < 3)


class Motion(unittest.TestCase):
    def test_gravity(self):
        it = only(one({'velocity': {'along': 5}, 'gravity_ms2': -9.8}), 0.6); self.assertAlmostEqual(it['pos'][1], 5 * .6 - 4.9 * .36, places=9)

    def test_drag_window(self):
        it = only(one({'velocity': {'along': 6}, 'drag': {'k': 4, 'window': [0.2, 0.5]}}), 0.9); v = 6 * math.exp(-1.2)
        self.assertAlmostEqual(it['pos'][1], 1.2 + 6 * (1 - math.exp(-1.2)) / 4 + v * 0.4, places=9); self.assertAlmostEqual(it['velocity'][1], v, places=9)

    def test_exact_against_small_steps(self):
        """the closed form against brute integration, with drag, gravity and two forces"""
        l = {'velocity': {'along': 3}, 'gravity_ms2': -6, 'drag': {'k': 2.5}, 'forces': [{'acc': [4, 0, 0], 'window': [0.2, 0.4]}, {'acc': [-4, 0, 1], 'window': [0.6, 0.8]}]}
        p, v, h = [0., 0., 0.], [0., 3., 0.], 1e-5
        for k in range(90000):
            t = (k + .5) * h; A = [4. if .2 <= t < .4 else -4. if .6 <= t < .8 else 0., -6., 1. if .6 <= t < .8 else 0.]
            for i in range(3): a = A[i] - 2.5 * v[i]; m = v[i] + a * h / 2; p[i] += m * h; v[i] += (A[i] - 2.5 * m) * h
        self.assertLess(math.dist(only(one(l), 0.9)['pos'], p), 1e-6)

    def test_bounce(self):
        s = Sim(one({'offset_m': [0, 1, 0], 'velocity': {'along': 0}, 'gravity_ms2': -10, 'floor': {'bounce': 0.5, 'friction': 0}, 'life_s': 5}, duration_s=5)); hit = math.sqrt(0.2)
        self.assertAlmostEqual(s.state(hit)[0]['pos'][1], 0, places=5); up = 0.5 * 10 * hit
        self.assertAlmostEqual(s.state(hit + up / 10)[0]['pos'][1], up * up / 20, places=5)                          # a quarter of the height
        self.assertTrue(all(s.state(k * 0.05)[0]['pos'][1] >= 0 for k in range(99))); self.assertEqual(s.state(4.9)[0]['pos'][1], 0)
        self.assertEqual(Sim(one({'offset_m': [0, 1, 0], 'gravity_ms2': -10, 'floor': {'die': True}})).state(0.5), [])

    def test_trail_stays_core_follows(self):
        s = Sim(one({'emit': {'rate': 20}, 'socket': 'm'}, movers={'m': {'from': 'ground', 'to': 'target', 'travel_s': 1}}, stages=[{'name': 'a', 'mover': 'm'}])); old = s.state(0.3)[0]
        self.assertEqual(old['pos'], s.state(0.8)[0]['pos'])
        s = Sim(one({'follow': {'pos': True}, 'socket': 'm'}, movers={'m': {'from': 'ground', 'to': 'target', 'travel_s': 1}})); self.assertAlmostEqual(s.state(0.5)[0]['pos'][2], 2.5)

    def test_frames(self):
        e1, d, e2 = fx.basis((0., 1., 0.)); self.assertEqual((e1, e2), ((1, 0, 0), (0, 0, 1)))
        for a in ((0, 0, 1), (.6, .8, 0), (0, -1, 0), (-.48, .6, .64)):
            e1, d, e2 = fx.basis(a); self.assertLess(math.dist(fx._cross(e1, d), e2), 1e-9); self.assertLess(math.dist(fx.qrot(fx.look_q(a), (0, 0, 1)), a), 1e-9)

    def test_shapes(self):
        s = Sim(one({'emit': {'burst': 200}, 'shape': {'kind': 'sphere', 'r': [0.4, 0.5], 'upper': True}})); r = [math.hypot(*i['pos']) for i in s.state(0)]
        self.assertTrue(0.4 <= min(r) and max(r) <= 0.5 and min(i['pos'][1] for i in s.state(0)) >= 0)
        s = Sim(one({'emit': {'burst': 4}, 'shape': {'kind': 'ring', 'r': 2, 'even': True}, 'velocity': {'swirl': 1}})); it = s.state(0)
        for a, b in zip([i['pos'] for i in it], ((2, 0, 0), (0, 0, 2), (-2, 0, 0), (0, 0, -2))): self.assertLess(math.dist(a, b), 1e-9)
        self.assertLess(math.dist(it[0]['velocity'], (0, 0, 1)), 1e-9)

    def test_over_life(self):
        it = only(one({'size_m': 2, 'size_curve': [[0, 0], [0.5, 1], [1, 0.5]], 'alpha_curve': [[0, 0], [1, 1]], 'colour': [[0, '#ff0000'], [1, [0, 0, 1]]], 'intensity': 2, 'spin_rads': 3}), 0.75)
        self.assertAlmostEqual(it['size'], 1.5); self.assertAlmostEqual(it['alpha'], 0.75); self.assertEqual(it['colour'], (0.5, 0, 1.5)); self.assertAlmostEqual(it['angle'], 2.25)
        self.assertEqual([fx.curve([[0, 1], [.5, 1], [.5, 3], [1, 3]], u) for u in (-1, .49, .5, 2)], [1, 1, 3, 3])

    def test_ribbon_and_beam(self):
        m = {'m': {'from': 'ground', 'to': 'target_ground', 'travel_s': 1}}
        it = only(one({'primitive': 'ribbon', 'socket': 'm', 'life_s': 'hold', 'ribbon': {'trail_s': 0.4, 'points': 5}}, movers=m), 0.6); self.assertEqual([round(p[2], 6) for p in it['points']], [3, 2.5, 2, 1.5, 1])
        l = {'primitive': 'beam', 'socket': 'ground', 'beam': {'to': 'target_ground', 'points_per_m': 2, 'jitter_m': 0.3, 'rejitter_s': 0.1}}; s = Sim(one(l)); a, b, c = (s.state(t)[0]['points'] for t in (.01, .09, .11))
        self.assertEqual(len(a), 11); self.assertEqual(a, b); self.assertNotEqual(a, c); self.assertEqual((a[0], a[-1]), ((0, 0, 0), (0, 0, 5)))
        self.assertTrue(all(math.dist(p, (0, 0, k / 2.)) <= 0.3 for k, p in enumerate(a)))


class Validation(unittest.TestCase):
    def bad(self, e, *say):
        err = ' | '.join(fx.validate(e))
        for w in say: self.assertIn(w, err)
        self.assertRaises(fx.FxError, fx.Sim, e)

    def test_sound(self):
        self.assertEqual(fx.validate(fx.load(SAMPLE)), []); self.assertEqual(fx.validate(one()), [])
        E, _ = fx.resolve(fx.load(SAMPLE)); self.assertEqual(fx.validate(E), []); self.assertEqual(fx.resolve(E)[0], E)            # a resolved effect resolves to itself
        self.assertEqual(Sim(E, 4).state(1.0), Sim(fx.load(SAMPLE), 4).state(1.0))

    def test_faults(self):
        self.bad({}, "'name' is required", "'layers' is required"); self.bad(one({'siz_m': 1}), "did you mean 'size_m'?"); self.bad(one({'socket': 'hand'}), "did you mean 'hand_")
        self.bad(one({'emit': {'burst': 3, 'rate': 4}}), 'needs one of "burst" and "rate"'); self.bad(one({'emit': {'rate': 5}}), 'needs "for_s"'); self.bad(one({'emit': 5}), 'must be an object')
        self.bad(one({'life_s': 0}), 'life_s'); self.bad(one({'blend': 'screen'}), 'add, alpha, add_hot'); self.bad(one({'size_curve': [[0.5, 1], [0.2, 1]]}), 'u rising'); self.bad(one({'colour': [1, 2]}), 'colour')
        self.bad(one({'drag': {'k': -5}}), 'positive'); self.bad(one({'kind': 'plasma'}), 'unknown profile'); self.bad(one({'primitive': 'beam'}), 'needs "to"'); self.bad(one({'stage': 'x'}), "no stage 'x'")
        self.bad(one({'floor': {}, 'follow': {'pos': True}}), 'left in the world'); self.bad(one(family='wizardry'), 'is not one of'); self.bad(one({'life_s': 'hold', 'emit': {'rate': 3, 'for_s': 1}}), 'piling up')
        self.bad(one(movers={'a': {'from': 'b', 'to': 'chest', 'travel_s': 1}, 'b': {'orbit': 'a'}}), 'depends on itself'); self.bad(one(stages=[{'name': 'b', 'after': 'a'}, {'name': 'a'}]), 'not an earlier stage')
        self.bad(one({'shape': {'kind': 'ring', 'even': True}, 'emit': {'rate': 9}}, loop='until_stopped'), 'needs "steps"')

    def test_wrong_types(self):
        """a value of the wrong type is a fault in the list, never a crash"""
        mv = {'from': 'hand_r', 'to': 'target', 'travel_s': 1}
        self.bad(one({'socket': ''}), 'a socket name'); self.bad(one(profiles=[3]), 'a list of names'); self.bad(one(movers={'a': dict(mv, to=['target'])}), 'movers.a.to'); self.bad(one(movers={'a': 5}), 'movers.a')
        self.bad(one(movers={'a': 'x'}, stages=[{'name': 'b', 'until': 'a'}]), 'movers.a'); self.bad(one(stages=[4]), 'stages[0]'); self.bad(one(events=[{'name': 'e', 'stage': ['main']}]), 'no stage')
        for k, v in {'target': 'far', 'target_2': [1, 2], 'move': 3, 'swing': [1], 'figure': 'left', 'times': ['a'], 'stop_s': 'x', 'camera': {'width_m': 0}}.items(): self.bad(one(preview={k: v}), 'preview.' + (k if k != 'camera' else 'camera.width_m'))
        self.bad(one(preview={'camera': [1]}), 'preview.camera'); self.bad(one(preview={'tarket': [0, 0, 1]}), "did you mean 'target'?")
        self.assertEqual(fx.validate(one(preview={'target': [0, 1, 3], 'figure': False, 'times': [0, 1], 'swing': [0, 1], 'camera': {'yaw': 20}})), [])

    def test_profiles(self):
        d = os.path.join(HERE, '..', 'lib', 'lowpoly', 'profiles', 'fx'); have = {f[:-5] for f in os.listdir(d)}
        self.assertEqual({'effect-' + f for f in fx.FAMILIES}, {h for h in have if h.startswith('effect-')})
        for k in sorted(h[6:] for h in have if h.startswith('layer-')):
            l = {'kind': k}; l.update({'beam': {'to': 'target'}} if k == 'bolt' else {}); e = {'name': k, 'family': 'spell', 'duration_s': 4, 'stages': [{'name': 'a', 'duration_s': 1}], 'layers': [l]}
            self.assertEqual(fx.validate(e), [], k); self.assertTrue(any(Sim(e).state(t) for t in (.05, .15, .5)), k)


@unittest.skipUnless(PIL, 'needs Pillow')
class Drawing(unittest.TestCase):
    def draw(self, layer, bg, tex=(255, 255, 255, 255), t=0.5, **k):
        """the middle pixel of a frame filled by the layer's sprite over a flat ground"""
        from PIL import Image
        from lowpoly import fx_render as R
        with tempfile.TemporaryDirectory() as d:
            Image.new('RGBA', (8, 8), tex).save(os.path.join(d, 'flat.png'))
            sim = Sim(one(dict({'texture': 'flat', 'size_m': 9}, **layer), **k)); cam = R.Camera(size=(32, 32), look_at=(0, 0, 0), width_m=2)
            return R.render(sim, t, cam, R.Textures(d), (bg,), figure=False)[0].getpixel((16, 16))

    def near(self, a, b):
        for x, y in zip(a, b): self.assertAlmostEqual(x, y, delta=2, msg='%s %s' % (a, b))

    def test_blends(self):
        bg, tx = (100, 50, 200), (255, 128, 64, 128); C = {'colour': [1, .5, 1], 'alpha': 0.5}; a = 128 / 255. * 0.5
        self.near(self.draw(dict(C, blend='add'), bg, tx), (100 + 255 * a, 50 + 64 * a, 200 + 64 * a)); self.near(self.draw(dict(C, blend='add_hot'), bg, tx), (100 + 127, 50 + 32, 200 + 32))
        self.near(self.draw(dict(C, blend='alpha'), bg, tx), [b + (c - b) * a for b, c in zip(bg, (255, 64, 64))]); self.near(self.draw({'blend': 'add'}, bg), (255, 255, 255))

    def test_every_primitive_draws(self):
        from lowpoly import fx_render as R
        for p, x in (('sprite', {}), ('sprite', {'align': 'ground'}), ('sprite', {'align': 'velocity', 'velocity': {'along': 1}}), ('ring', {'size_m': 2}), ('tube', {}), ('beam', {'beam': {'to': 'target'}}), ('sphere', {}),
                     ('disc', {'size_m': 1}), ('decal', {'size_m': 1}), ('mesh', {'size_m': 1}), ('light', {'size_m': 4}), ('ribbon', {'velocity': {'along': 2}, 'life_s': 1, 'size_m': 0.2})):
            sim = Sim(one(dict({'primitive': p, 'offset_m': [0.8, 0.3, 0.8]}, **x))); cam = R.Camera(size=(64, 64), width_m=5); a, b = (R.render(sim, t, cam, R.Textures(), ('dark',))[0] for t in (0.4, 1.9)); self.assertNotEqual(a.tobytes(), b.tobytes(), (p, x))

    def test_a_tube_has_no_seam_and_no_double_edge(self):
        """flat colour on a tube's one near wall: every pixel inside is the same"""
        from lowpoly import fx_render as R
        sim = Sim(one({'primitive': 'tube', 'texture': None, 'alpha': 0.25, 'tube': {'bottom': -9, 'top': 9, 'r_bottom': 1, 'r_top': 1}})); im = R.render(sim, .5, R.Camera(pitch=0, size=(64, 64), width_m=1.2, look_at=(0, 0, 0)), R.Textures(), ((0, 0, 0),), figure=False)[0]
        self.assertEqual(len(im.crop((4, 4, 60, 60)).getcolors()), 1); self.near(im.getpixel((30, 30)), (128, 128, 128))            # two walls of a quarter

    def test_a_cone_keeps_its_image_even(self):
        """a wall that narrows by its shape is not a wall seen in perspective: the image's middle row stays half way up it, as an engine draws it"""
        from PIL import Image
        from lowpoly import fx_render as R
        P = R._Paint([Image.new('RGB', (100, 100))]); im = Image.new('L', (8, 128)); im.putdata([2 * (k // 8) for k in range(8 * 128)])
        P.piece([(((0, 100), (100, 100), (60, 0), (40, 0)), ((0, 0), (1, 0), (1, 1), (0, 1)), 1.0)], ([im], None, False), (1, 1, 1), 1.0, 'add', True)
        self.assertAlmostEqual(P.im[0].getpixel((50, 50))[0], 128, delta=6); self.assertAlmostEqual(P.im[0].getpixel((50, 25))[0], 192, delta=6)

    def test_metrics(self):
        from lowpoly import fx_metrics
        m = fx_metrics.measure(one({'kind': 'glow', 'emit': {'burst': 5}, 'life_s': 1, 'size_m': 1, 'colour': [1, 0.5, 0], 'alpha': 0.15, 'alpha_curve': [[0, 0], [0.5, 1], [1, 0]]}, duration_s=1), frames=20)
        self.assertEqual((m['effect']['live_peak'], m['effect']['total'], m['effect']['additive_share']), (5, 5, 1)); self.assertAlmostEqual(m['picture']['light_peak_s'], 0.5, delta=0.06)
        self.assertAlmostEqual(m['picture']['hue_deg'], 30, delta=6); self.assertGreater(m['picture']['soft_energy'], 0.7); json.dumps(m)

    def test_overlap_and_children(self):
        from lowpoly import fx_metrics
        apart, heap = (fx_metrics.overlap(Sim(one({'kind': 'glow', 'emit': {'burst': 30}, 'life_s': 1, 'size_m': 0.5, 'size_curve': 1, 'shape': {'kind': 'ring', 'r': r, 'even': True}}, duration_s=1)), 1.0) for r in (4, 0.2))
        self.assertLess(apart, 1.3); self.assertGreater(heap, 4)
        e = one({'id': 'lump', 'kind': 'spark', 'emit': {'burst': 3}, 'life_s': 0.3}, duration_s=2)
        e['layers'].append({'id': 'tail', 'kind': 'fire', 'emit': {'rate': 100, 'for_s': 1.5, 'from': 'lump'}, 'life_s': 0.2, 'size_m': 0.3})          # most of the tail has no parent left: never born
        self.assertEqual(fx.validate(e), []); m = fx_metrics.measure(e, frames=8); self.assertEqual(m['layers'][1]['id'], 'tail'); self.assertEqual(m['layers'][1]['size_m'][1], 0.315)
        self.assertEqual(Sim(e).state(1.0), [])

    def test_style(self):
        from lowpoly import fx_metrics
        e = one({'id': 'thin', 'kind': 'fire', 'socket': 'chest', 'emit': {'burst': 4}, 'colour': [1, 1, 1], 'rim': None}, duration_s=2); e['family'] = 'explosion'
        M, notes, _ = fx_metrics.gather(e); self.assertGreater(M['fx.style_off'], 1.5); text = ' '.join(notes)
        for w in ('coverage_peak', 'saturation', 'raise thin first'): self.assertIn(w, text)

    def test_kind_objects_merge(self):
        E, _ = fx.resolve(one({'kind': 'bolt', 'beam': {'to': 'target'}})); self.assertEqual((E['layers'][0]['beam']['to'], E['layers'][0]['beam']['points_per_m']), ('target', 2.5))
        E, _ = fx.resolve(one({'kind': 'smoke', 'texture': 'dust', 'emit': {'burst': 5}})); self.assertEqual(list(fx.sprites(E['layers'][0])), ['dust'])

    def test_cli(self):
        lp = lambda *a: subprocess.run([sys.executable, '-I', os.path.join(HERE, '..', 'lib', 'lowpoly', 'cli.py')] + list(a), capture_output=True, text=True, encoding='utf-8')
        with tempfile.TemporaryDirectory() as d:
            r = lp('fx', 'check', SAMPLE, '--out', d); self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            r = lp('fx', 'export', SAMPLE, d); self.assertEqual(r.returncode, 0, r.stderr); E, G = (fx.load(os.path.join(d, n)) for n in ('hearth-dart.fx.json', 'golden.json'))
            self.assertEqual(fx.validate(E), []); self.assertTrue(all(os.path.isfile(os.path.join(d, t['file'])) for t in E['textures'].values()))
            sock = lambda n, t: tuple(map(tuple, G['sockets'][n])); s = Sim(E, G['seed'], sock, resolved=True)                 # a player with only the exported files
            for st in G['states']:
                got = s.state(st['t']); self.assertEqual(len(got), len(st['items']))
                for a, b in zip(got, st['items']): self.assertLess(math.dist(a['pos'], b['pos']), 1e-4); self.assertAlmostEqual(a['alpha'], b['alpha'], places=4)
            bad = os.path.join(d, 'bad.json')
            def put(x):
                with open(bad, 'w') as fh: json.dump(x, fh)
            e = one({'socket': 'nowhere'}); put(e); self.assertEqual(lp('fx', 'validate', bad).returncode, 1); self.assertEqual(lp('fx', 'render', bad).returncode, 2)
            pop = one({'kind': 'smoke', 'blend': 'add', 'emit': {'burst': 5}}); put(pop); r = lp('fx', 'check', bad, '--out', d); self.assertEqual(r.returncode, 1); self.assertIn('FAIL | fx.matter_blend', r.stdout)


    def test_export_with_a_model(self):
        """an effect anchored to a model's bones exports with --model: its golden states hold the bones posed at the clip's start, and a
        player with only the exported files plays them back; without --model it says what it needs and writes nothing"""
        sys.path.insert(0, HERE); import box_quadruped as bq
        lp = lambda *a: subprocess.run([sys.executable, '-I', os.path.join(HERE, '..', 'lib', 'lowpoly', 'cli.py')] + list(a), capture_output=True, text=True, encoding='utf-8')
        with tempfile.TemporaryDirectory() as d:
            model = os.path.join(d, 'box.gltf'); bq.write(model, {'idle': lambda u: {}, 'raise': lambda u: {'head': (bq.IDENT, (0.0, 0.2 + 0.2 * u, 0.3))}})
            e = one({'id': 'aura', 'kind': 'glow', 'socket': 'bone:head', 'emit': {'burst': 1}, 'life_s': 'hold', 'follow': {'pos': True}}, duration_s=1)
            e['layers'].append({'id': 'motes', 'kind': 'spark', 'socket': 'bone:paw_l', 'emit': {'rate': 20, 'for_s': 0.5}})
            src = os.path.join(d, 'aura.json')
            with open(src, 'w') as fh: json.dump(e, fh)
            r = lp('fx', 'export', src, os.path.join(d, 'none')); self.assertEqual(r.returncode, 2); self.assertIn('--model', r.stderr)
            self.assertIn('bone:head', r.stderr); self.assertFalse(os.path.exists(os.path.join(d, 'none', 'golden.json')))
            self.assertEqual(lp('fx', 'export', src, os.path.join(d, 'x'), '--clip', 'idle').returncode, 2)          # a clip without a model
            out = os.path.join(d, 'out'); r = lp('fx', 'export', src, out, '--model', model, '--clip', 'idle'); self.assertEqual(r.returncode, 0, r.stderr)
            G = fx.load(os.path.join(out, 'golden.json')); E = fx.load(os.path.join(out, [n for n in os.listdir(out) if n.endswith('.fx.json')][0]))
            self.assertEqual(G['figure'], {'model': 'box.gltf', 'clip': 'idle', 'at_s': 0.0})
            for n in ('bone:head', 'bone:paw_l'): self.assertLess(math.dist(G['sockets'][n][0], bq.JOINT[n[5:]]), 1e-4, n)
            sock = lambda n, t: tuple(map(tuple, G['sockets'][n])); s = Sim(E, G['seed'], sock, stop_s=G['stop_s'], resolved=True)
            for st in G['states']:
                got = s.state(st['t']); self.assertEqual(len(got), len(st['items']))
                for a, b in zip(got, st['items']): self.assertLess(math.dist(a['pos'], b['pos']), 1e-4)
            aura = [it for st in G['states'] for it in st['items'] if it['layer'] == 0]; self.assertTrue(aura)
            self.assertTrue(all(math.dist(it['pos'], bq.JOINT['head']) < 1e-3 for it in aura))
            r = lp('fx', 'export', src, os.path.join(d, 'raised'), '--model', model, '--clip', 'raise'); self.assertEqual(r.returncode, 0, r.stderr)
            self.assertLess(math.dist(fx.load(os.path.join(d, 'raised', 'golden.json'))['sockets']['bone:head'][0], (0, 0.8, 0.6)), 1e-4)   # the clip's first pose


class Help(unittest.TestCase):
    def test_every_command(self):
        cli = os.path.join(HERE, '..', 'lib', 'lowpoly', 'cli.py')
        for c in ('check', 'contract', 'export-viewer', 'render', 'waste', 'anchors', 'height', 'layers-selftest', 'fx', 'fx render'):
            r = subprocess.run([sys.executable, '-I', cli] + c.split() + ['--help'], capture_output=True, text=True, encoding='utf-8')
            self.assertEqual(r.returncode, 0, c); self.assertTrue(len(r.stdout) > 60, c)
            if c in ('check', 'contract', 'export-viewer', 'render', 'waste', 'fx render'): self.assertIn('lp ' + c + ' ', r.stdout.splitlines()[0])

    @unittest.skipUnless(PIL, 'needs Pillow')
    def test_bad_options(self):
        cli = os.path.join(HERE, '..', 'lib', 'lowpoly', 'cli.py')
        for a in (['--width', '-3'], ['--width', '0'], ['--at', 'nan'], ['--at', 'x'], ['--seed', '1.5'], ['--stop', 'inf'], ['--model', os.path.abspath(__file__)]):
            r = subprocess.run([sys.executable, '-I', cli, 'fx', 'render', SAMPLE] + a, capture_output=True, text=True, encoding='utf-8')
            self.assertEqual(r.returncode, 2, a); self.assertIn(a[0], r.stderr + r.stdout); self.assertNotIn('Traceback', r.stderr)


if __name__ == '__main__': unittest.main()

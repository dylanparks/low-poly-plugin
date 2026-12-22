"""Scenery: the random numbers and the assembly contract against known answers and a second implementation, seating over many seeds, every shape and layout,
static glTF round trips, validation messages, the measures, the pictures and the command line. The last three need Pillow."""
import copy, json, math, os, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, '..', 'lib'), HERE]
from lowpoly import anchor, fx, gltf_io, scenery  # noqa: E402
from scn_port import Port  # noqa: E402
from scn_zoo import ZOO  # noqa: E402
try:
    from PIL import Image
    from lowpoly import scn_cli, scn_metrics, scn_render, scn_textures
except ImportError: Image = None

EXAMPLE = os.path.join(HERE, '..', 'skills', 'lowpoly-scenery', 'references', 'example-species.json'); EXAMPLES = os.path.join(HERE, '..', 'skills', 'lowpoly-scenery', 'examples')
ALL = dict(ZOO, example=scenery.load(EXAMPLE)); BUILT = {}


def built(n):
    if n not in BUILT: BUILT[n] = scenery.Species(ALL[n])
    return BUILT[n]


def close(a, b, eps):
    if isinstance(a, (list, tuple)): return len(a) == len(b) and all(close(x, y, eps) for x, y in zip(a, b))
    return abs(a - b) <= eps


def tier(flat):
    d = copy.deepcopy(ZOO['tiered']); d['groups']['low'].update(flat=flat, roll_deg=[0, 0], pitch_deg=[0, 0]); d['bases']['one']['sockets']['low']['angle_deg'] = 20; return d


def slopes(i):
    """degrees from level of every face of the low cards"""
    m = i.mesh(); out = []
    for t, o in zip(m['T'], m['own']):
        if ':low.' in o: n = fx._norm(fx._cross(*[fx._sub(m['P'][t[k]], m['P'][t[0]]) for k in (1, 2)])); out.append(math.degrees(math.acos(min(1, abs(n[1])))))
    return out


class Contract(unittest.TestCase):
    def test_known_numbers(self):
        self.assertEqual([scenery.stream(s) for s in ('', 'a', 'tier')], KNOWN['stream'])
        self.assertEqual(scenery.stream('a'), 0xe40c292c)                             # FNV-1a's published value
        self.assertEqual(fx.hash32(1, 2, 3, 4), 4025014440)

    def test_known_tree(self):
        i = scenery.assemble(built('example'), 7)
        self.assertEqual([(p.socket, p.part) for p in i.placements], KNOWN['parts'])
        self.assertTrue(close([i.pose['scale'], i.pose['yaw_deg'], i.light, i.placements[0].s], KNOWN['pose'], 1e-5), [i.pose['scale'], i.pose['yaw_deg'], i.light, i.placements[0].s])

    def test_same_seed_same_object(self):
        for n in ALL:
            a, b = scenery.assemble(scenery.Species(ALL[n]), 11).mesh(), scenery.assemble(built(n), 11).mesh(); self.assertEqual(a, b, n)
            self.assertGreater(len({json.dumps(scenery.assemble(built(n), s).pose) for s in range(8)}), 7 if n != 'prop' else 1)

    def test_editing_one_group_leaves_the_others(self):
        d = copy.deepcopy(ALL['example']); d['groups']['tier']['pool'].append({'part': 'fan_small', 'weight': 5}); d['groups']['tier']['fill'] = 0.4
        a, b = ([(p.socket, p.part, p.pos, p.q, p.s) for p in scenery.assemble(s, 5).placements if p.group != 'tier'] for s in (built('example'), scenery.Species(d))); self.assertEqual(a, b)

    def test_lod_only_removes(self):
        for s in range(6):
            full, low = scenery.assemble(built('example'), s), scenery.assemble(built('example'), s, 1); left = [p for p in full.placements if p.group != 'side']; self.assertEqual([p.pos for p in left], [p.pos for p in low.placements]); self.assertLess(len(low.placements), len(full.placements))

    def test_limits(self):
        for n in ALL:
            G = dict(built(n).groups)
            for s in range(40):
                i = scenery.assemble(built(n), s); seen = {}
                for p in i.placements: seen.setdefault((p.group, id(p.parent)), []).append(p); self.assertTrue(all(map(math.isfinite, p.pos + p.q)))
                for (g, _), ps in seen.items(): self.assertGreaterEqual(len(ps), G[g]['min'])
                if n == 'grass': self.assertLessEqual(sum(p.part == 'pair' for p in i.placements), 1)


class Seating(unittest.TestCase):
    def test_nothing_floats(self):
        for n in ALL:
            for s in range(80): self.assertEqual(scenery.floating(scenery.assemble(built(n), s)), [], '%s seed %d' % (n, s))

    def test_a_lifted_part_is_found(self):
        i = scenery.assemble(built('example'), 0); p = i.placements[1]; p.pos = (p.pos[0] + 6, p.pos[1] + 1, p.pos[2]); self.assertEqual([f[0] for f in scenery.floating(i)], [p.label])
        d = copy.deepcopy(ZOO['rock']); d['bases'] = {'a': d['bases']['a']}; d['bases']['a']['pieces'][1]['at'] = [3, .5, 0]; self.assertTrue(scenery.floating(scenery.assemble(d, 0)))

    def test_foot_on_the_ground_when_leaning(self):
        d = copy.deepcopy(ALL['example']); d['instance'].update(lean_share=1, lean_deg=8); sp = scenery.Species(d)
        for s in range(20):
            i = scenery.assemble(sp, s); m = i.posed(); low = [m['P'][k][1] for t, o in zip(m['T'], m['own']) if o == 'base' for k in t]; n = len(sp.bases['forked'].mesh.P); foot = [p[1] for p, q in zip(m['P'][:n], sp.bases['forked'].mesh.P) if abs(q[1]) < 1e-6]
            self.assertLess(max(foot), 0.02); self.assertGreater(min(low), -0.45)


class Shapes(unittest.TestCase):
    def test_solids_face_out(self):
        for n, base, vol in (('rock', 'a', .2), ('rock', 'b', .2), ('prop', 'a', .1), ('log', 'lying', .2)):
            m = built(n).bases[base].mesh; v = sum(fx._dot(m.P[a], fx._cross(m.P[b], m.P[c])) for a, b, c in m.T) / 6; self.assertGreater(v, vol, (n, base))
        for n in ALL:                                                                  # every stored normal is a unit one on its face's side
            m = scenery.assemble(built(n), 3).mesh()
            for t in m['T']:
                a, b, c = t; f = fx._cross(fx._sub(m['P'][b], m['P'][a]), fx._sub(m['P'][c], m['P'][a])); self.assertGreater(fx._len(f), 1e-9, n); s = [m['N'][i] for i in t]; self.assertGreaterEqual(fx._dot(f, fx._add(fx._add(s[0], s[1]), s[2])), -1e-9, n)
                for q in s: self.assertAlmostEqual(fx._len(q), 1, 5)

    def test_uvs_stay_in_their_region(self):
        for n in ALL:
            free = built(n).d['style'] == 'rich' or any(p.get('tile_m') for o in list(built(n).d['bases'].values()) + list(built(n).d['parts'].values()) for p in o['pieces'])
            for u, v in scenery.assemble(built(n), 1).mesh()['UV']: self.assertTrue(-1e-6 <= u <= 1 + 1e-6 and (free or -1e-6 <= v <= 1 + 1e-6), (n, u, v))

    def test_phyllotaxis(self):
        S = [s for s in built('example').bases['forked'].sockets if s.group == 'side']; self.assertEqual([s.name for s in S], ['socket.side.%02d' % k for k in range(5)]); d = copy.deepcopy(ALL['example']); d['bases']['forked']['sockets']['side'].update(jitter_deg=0, level=0)
        A = [math.degrees(math.atan2(g[2], g[0])) for s in scenery.Species(d).bases['forked'].sockets if s.group == 'side' for g in [scenery.qrot(s.q, scenery.UP)]]
        for a, b in zip(A, A[1:]): self.assertLess(abs(((b - a) % 360) - 137.5), 25)      # the trunk bends, so not exactly

    def test_folded_card_root_is_no_line(self):
        d = scenery._fill(dict(scenery.ANY, **scenery.SHAPES['strip'][1]), {'shape': 'strip', 'region': 'x', 'fold_deg': 20}); m = scenery._strip(d, None, scenery.Rect({'rect': [0, 0, 1, 1], 'cut': True, 'motif': 'spray'}, (64, 64)), {})[0]; root = [p for p in m.P if p[1] < 1e-6]; self.assertEqual(len(root), 3); self.assertGreater(fx._len(fx._cross(fx._sub(root[1], root[0]), fx._sub(root[2], root[0]))), 1e-3)


class Validation(unittest.TestCase):
    def bad(self, word, edit, of='example'):
        d = copy.deepcopy(ALL[of]); edit(d); e = scenery.validate(d); self.assertTrue(e and any(word in x for x in e), (word, e)); self.assertRaises(scenery.ScnError, scenery.Species, d)

    def test_sound(self):
        for n in ALL: self.assertEqual(scenery.validate(ALL[n]), [], n)

    def test_faults(self):
        F = lambda d: d['bases']['forked']
        for word, edit in (("'name' is required", lambda d: d.pop('name')), ('kind', lambda d: d.update(kind='shrub')), ("did you mean 'fan_deep'", lambda d: d['groups']['top']['pool'][0].update(part='fan_dep')), ("did you mean 'leaves'", lambda d: d['parts']['fan_wide'].update(region='leafs')),
                           ('no shape', lambda d: d['parts']['fan_wide'].update(shape='fann')), ('unknown key', lambda d: d['parts']['fan_wide'].update(radius=2)), ('nothing fills', lambda d: d['groups'].pop('side')), ('no base or part has sockets', lambda d: d['groups'].update(extra={'pool': [{'part': 'fan_wide'}]})),
                           ('not an earlier tube', lambda d: F(d)['pieces'][1].update(on='trunc')), ('names no tube', lambda d: F(d)['sockets']['tier'].update(on='twig*')), ('needs a "pool"', lambda d: d['groups']['tier'].pop('pool')), ('powers of two', lambda d: d['textures'].update(size=[100, 128])),
                           ('tile_m', lambda d: d['textures']['regions']['bark'].update(rect=[0, 0, .25, .5])), ('no motif', lambda d: d['textures']['regions']['bark'].update(motif='brak')), ('shift_m', lambda d: d['groups']['tier'].update(shift_m=[-1, 1])), ('0 to 1', lambda d: d['groups']['tier'].update(fill=[.5, 2])),
                           ('sides', lambda d: F(d)['pieces'][0].update(sides=2)), ('0 to 255', lambda d: d.update(camera={'fade_alpha': 300})), ('biome', lambda d: d.update(biome='moon')), ('inside 0 to 1', lambda d: d['textures']['regions']['bark'].update(rect=[0, 0, 0, 1]))): self.bad(word, edit)
        self.bad('hold itself', lambda d: d['parts']['leaf'].update(sockets={'leaves': {'layout': 'ring'}}), 'herb'); self.assertTrue(scenery.validate([]) and scenery.validate({})); self.assertRaises(scenery.ScnError, scenery.load, 'nowhere.json')

    def test_broken_values_are_faults_not_crashes(self):
        """any value of any key put somewhere it does not belong is answered with words"""
        def paths(o, p=()):
            for k, v in o.items() if isinstance(o, dict) else enumerate(o) if isinstance(o, list) else (): yield p + (k,); yield from paths(v, p + (k,))
        for n in ('herb', 'mushroom', 'example'):
            P = list(paths(ALL[n]))
            for junk in ([1, 2], {'a': 1}, 10 ** 400, float('nan'), True, '', -1):
                for p in P[P.index(('bases',)) % 3::3]:
                    d = copy.deepcopy(ALL[n]); o = d
                    for k in p[:-1]: o = o[k]
                    o[p[-1]] = junk; self.assertIsInstance(scenery.validate(d), list)

    def test_empty_and_backward(self):
        self.bad('may come out empty', lambda d: d['groups']['foot'].update(fill=[0, .05]), 'grass'); self.bad('size: over 0', lambda d: d['groups']['foot'].update(size=[1, -1]), 'grass'); self.bad('10 km', lambda d: d['parts']['card'].update(length_m=1e9), 'grass'); self.bad('shift_m: over 10 km', lambda d: d['groups']['foot'].update(shift_m=[0, 1e9]), 'grass')
        t = {'id': 't', 'shape': 'tube', 'region': 'card'}
        for k in ('taper', 'flare_m'): self.bad(k + ': over 0', lambda d: d['bases']['clump'].update(pieces=[dict(t, **{k: 0})]), 'grass')

    def test_style_left_out_is_the_default_one(self):
        d = {k: v for k, v in ALL['herb'].items() if k != 'style'}; a, i = scenery.resolve(d); b, j = scenery.resolve(dict(d, style=scenery.SPECIES['style'][1])); self.assertEqual((a, i), (b, j)); self.assertEqual(i['layers'][1], 'scn/style-' + a['style'])

    def test_schema_lists_every_key(self):
        t = scenery.schema_md()
        for tab in (scenery.SPECIES, scenery.GROUP, scenery.SOCKETS, scenery.PART, scenery.BASE, scenery.ANY) + tuple(s[1] for s in scenery.SHAPES.values()):
            for k in tab: self.assertIn('| %s |' % k, t)
        for s in scenery.SHAPES: self.assertIn(s, scenery.BUILD)


class Static(unittest.TestCase):
    def setUp(self): self.t = tempfile.TemporaryDirectory(); self.addCleanup(self.t.cleanup); self.p = lambda f: os.path.join(self.t.name, f)

    def scene(self):
        import struct, zlib
        chunk = lambda k, b: struct.pack('>I', len(b)) + k + b + struct.pack('>I', zlib.crc32(k + b)); png = self.p('leaf.png')
        with open(png, 'wb') as fh: fh.write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', 2, 1, 8, 6, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(b'\0' + bytes((90, 100, 60, 0, 90, 100, 60, 255)))) + chunk(b'IEND', b''))
        q = {'P': [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)], 'N': [(0, 0, 1)] * 4, 'UV': [(0, 3), (1, 3), (1, 0), (0, 0)], 'C': [(.5, .6, .7)] * 4, 'T': [(0, 1, 2), (0, 2, 3)], 'material': 0}
        return {'name': 'card', 'extras': {'lowpoly': {'scenery': {'kind': 'tree'}}}, 'nodes': [{'name': 'a', 'parent': None, 't': (1, 2, 3), 'r': (0, 0, 0, 1), 's': (2, 1, -1), 'mesh': 0, 'extras': {'cut_v': 4}}, {'name': 'socket.tier.00', 'parent': 0, 't': (0, 1, 0), 'r': (0, 0, 0, 1), 's': (1, 1, 1), 'mesh': None}],
                'meshes': [{'name': 'm', 'prims': [q]}], 'materials': [{'name': 'leaf', 'png': png, 'alphaMode': 'MASK', 'alphaCutoff': .4, 'doubleSided': True}]}

    def test_round_trip(self):
        for ext in ('.gltf', '.glb'):
            S = self.scene(); gltf_io.write_scene(S, self.p('x' + ext)); R = gltf_io.read_scene(self.p('x' + ext)); m = R['materials'][0]; self.assertEqual((m['alphaMode'], m['doubleSided']), ('MASK', True)); self.assertAlmostEqual(m['alphaCutoff'], .4)
            self.assertEqual(open(m['png'], 'rb').read(), open(S['materials'][0]['png'], 'rb').read()); self.assertEqual(R['extras'], S['extras']); self.assertEqual([n['name'] for n in R['nodes']], ['a', 'socket.tier.00']); self.assertEqual(R['nodes'][1]['parent'], 0); self.assertEqual(R['nodes'][0]['extras'], {'cut_v': 4}); self.assertTrue(close(R['nodes'][0]['s'], (2, 1, -1), 1e-6))
            a, b = R['meshes'][0]['prims'][0], S['meshes'][0]['prims'][0]
            for k in ('P', 'N', 'UV'): self.assertTrue(close([tuple(v) for v in a[k]], b[k], 1e-6), k)
            self.assertTrue(close([tuple(c)[:3] for c in a['C']], b['C'], .01)); self.assertEqual([tuple(t) for t in a['T']], b['T']); F = gltf_io.scene_flat(R); self.assertEqual(F['P'][2], (3, 3, 3)); self.assertEqual(F['T'][0], (0, 2, 1)); self.assertTrue(close(F['N'][0], (0, 0, -1), 1e-6))
            if ext == '.gltf': s = json.load(open(self.p('x.gltf')))['samplers'][0]; self.assertEqual((s.get('wrapS', 10497), s.get('wrapT', 10497)), (10497, 10497))

    def test_model_layout(self):
        gltf_io.write_scene(self.scene(), self.p('x.gltf')); A, png = gltf_io.read_gltf(self.p('x.gltf')); self.assertTrue(A['static']); os.mkdir(self.p('two')); gltf_io.write_gltf(A, os.path.join(self.p('two'), 'y.gltf'), png); R = gltf_io.read_scene(os.path.join(self.p('two'), 'y.gltf'))
        self.assertEqual((R['materials'][0]['alphaMode'], R['materials'][0]['doubleSided']), ('MASK', True)); self.assertIn('socket.tier.00', [n['name'] for n in R['nodes']]); self.assertEqual(R['extras']['lowpoly']['scenery'], {'kind': 'tree'}); self.assertTrue(close(*[[F['P'][i] for t in F['T'] for i in t] for F in (gltf_io.scene_flat(R), gltf_io.scene_flat(gltf_io.read_scene(self.p('x.gltf'))))], 1e-6))

    def test_many_corners(self):
        n = 22000; S = self.scene(); S['meshes'][0]['prims'][0] = {'P': [(k, j, 0) for k in range(n) for j in range(3)], 'N': [(0, 0, 1)] * (3 * n), 'UV': [(0, 0)] * (3 * n), 'C': None, 'T': [(3 * k, 3 * k + 1, 3 * k + 2) for k in range(n)], 'material': 0}
        gltf_io.write_scene(S, self.p('big.gltf')); self.assertEqual(gltf_io.read_scene(self.p('big.gltf'))['meshes'][0]['prims'][0]['T'][-1], (65997, 65998, 65999)); self.assertRaises(ValueError, gltf_io.read_gltf, self.p('big.gltf'))


class Anchors(unittest.TestCase):
    """what anchor.py gained for scenery"""
    def surf(self): return anchor.Surface([(-1, 0, -1), (-1, 0, 1), (1, 0, 1), (1, 0, -1)], [(0, 1, 0)] * 4, [(0, 1, 2), (0, 2, 3)], [[('root', 1.0)]] * 4)

    def test_cluster_frame(self):
        at, g, u = anchor.cluster_frame(self.surf(), (.2, .5, .1), (1, .2, 0), (0, 1, 0), .03); self.assertTrue(close(at, (.2, -.03, .1), 1e-6)); self.assertTrue(close(g, fx._norm((1, .2, 0)), 1e-6)); self.assertAlmostEqual(fx._dot(g, u), 0, 6)
        self.assertAlmostEqual(math.degrees(math.acos(anchor.cluster_frame(self.surf(), (0, 0, 0), (1, .2, 0), (0, 1, 0), 0, 30)[1][1])), 30, 4); self.assertGreater(anchor.cluster_frame(self.surf(), (0, 0, 0), (1, -1, 0), (0, 1, 0), 0)[1][1], 0)

    def test_seat_a_card_by_its_frame(self):
        import types
        P = {i: p for i, p in enumerate([(-.1, .4, 0), (.1, .4, 0), (.1, 1.4, 0), (-.1, 1.4, 0)])}; pc = types.SimpleNamespace(name='card', P=P, N=[(0, 0, 1)] * 4, T=[(0, 1, 2), (0, 2, 3)], WJ={i: [('x', 1.0)] for i in P}, D={}, part=['card'] * 2, F=[(0, 1, 2), (0, 2, 3)])
        anchor.anchor(pc, 'leaf', [0, 1], depth=.02, carry='cluster', body=[0, 1, 2, 3], frame={'at': (0, .4, 0), 'growth': (0, 1, 0), 'up': (0, 0, 1), 'angle_deg': 40}); anchor.seat(pc, {'skin': self.surf()})
        self.assertTrue(all(abs(pc.P[i][1] + .02) < 1e-6 for i in (0, 1))); d = fx._norm(fx._sub(fx._mul(fx._add(pc.P[2], pc.P[3]), .5), (0, -.02, 0))); self.assertAlmostEqual(math.degrees(math.acos(d[1])), 40, 3); self.assertRaises(ValueError, anchor.anchor, pc, 'b', [0], carry='cluster')

    def test_gap_and_crossing(self):
        self.assertEqual(anchor.size_gap([(0, 0, 0), (0, 9, 0)]), .09); self.assertEqual(anchor.size_gap([(0, 0, 0), (0, .01, 0)]), anchor.ORPHAN_GAP); self.assertTrue(anchor.seg_tri((0, -1, 0), (0, 1, 0), (-1, 0, -1), (1, 0, -1), (0, 0, 2))); self.assertFalse(anchor.seg_tri((3, -1, 0), (3, 1, 0), (-1, 0, -1), (1, 0, -1), (0, 0, 2)))
        P = [(-9, 0, -9), (9, 0, -9), (0, 0, 9), (0, -1, 0), (0, 5, 0), (.1, 5, 0), (-2, 4, -2), (2, 4, -2), (0, 4, 3), (5, 4, 0), (6, 4, 0), (5, 5, 0)]; T = [(0, 1, 2), (3, 4, 5), (6, 7, 8), (9, 10, 11)]; self.assertEqual([f[0] for f in anchor.find_floating(P, T, [('post', [1]), ('fan', [2]), ('stray', [3])], [0], .01)], ['stray'])      # the fan has no vertex near the post


class Rich(unittest.TestCase):
    def test_cards_brought_level(self):
        slope = lambda flat: sorted(slopes(scenery.assemble(tier(flat), 3)))
        a, b = slope(0), slope(.95); self.assertGreater(a[len(a) // 2], b[len(b) // 2] + 10); self.assertLess(b[len(b) // 2], 40)

    def test_a_kite_is_four_corners_and_two_faces(self):
        m = built('tiered').parts['spray'].mesh; self.assertEqual((len(m.T), len({tuple(round(x, 6) for x in m.P[i]) for t in m.T for i in t})), (2, 4)); far = max(m.P, key=lambda p: math.dist(p, (0, 0, 0))); self.assertAlmostEqual(math.dist(far, (0, 0, 0)), 1.4, 2)

    def test_bark_keeps_its_density(self):
        for r_ in (.05, .2, .6):                                            # a thicker trunk takes the picture more often round it, not coarser
            d = {'name': 'T', 'kind': 'tree', 'style': 'rich', 'textures': {'size': [256, 256], 'regions': {'b': {'rect': [0, 0, .25, 1], 'motif': 'bark'}}}, 'bases': {'a': {'pieces': [{'shape': 'tube', 'region': 'b', 'length_m': 3, 'radius_m': r_, 'sides': 8}]}}}
            m = scenery.assemble(d, 0).mesh(); L = []
            for t in m['T']:
                p, q = [m['P'][i] for i in t], [m['UV'][i] for i in t]; A = math.sqrt(sum(x * x for x in fx._cross(fx._sub(p[1], p[0]), fx._sub(p[2], p[0])))); B = abs((q[1][0] - q[0][0]) * (q[2][1] - q[0][1]) - (q[2][0] - q[0][0]) * (q[1][1] - q[0][1])) * 65536
                if A > 1e-6 and B > 1e-6: L.append(math.sqrt(B / A))
            self.assertTrue(75 < sorted(L)[len(L) // 2] < 420, (r_, sorted(L)[len(L) // 2]))

    def test_collar_and_moss_hold(self):
        for s_ in range(40): self.assertEqual(scenery.floating(scenery.assemble(built('tiered'), s_)), [])


@unittest.skipUnless(Image, 'needs Pillow')
class Examples(unittest.TestCase):
    def test_shipped_species(self):
        L = sorted(f for f in os.listdir(EXAMPLES) if f.endswith('.json')); self.assertGreaterEqual(len(L), 6)
        for f in L:
            d = scenery.load(os.path.join(EXAMPLES, f)); sp = scenery.Species(d); self.assertEqual(scenery.slug(d['name']), f[:-5])
            for s_ in range(12): self.assertEqual(scenery.floating(scenery.assemble(sp, s_)), [], '%s seed %d' % (f, s_))


@unittest.skipUnless(Image, 'needs Pillow')
class Export(unittest.TestCase):
    def test_a_port_grows_the_same(self):
        for n in ('example', 'herb', 'grass', 'crystal', 'log', 'bush', 'mushroom', 'tiered'):
            d = copy.deepcopy(ALL[n])
            if n == 'herb': d['instance'] = {'tint_value': .3, 'tint_warm': .1, 'lean_share': .6}
            with tempfile.TemporaryDirectory() as t:
                p = os.path.join(t, 's.json'); json.dump(d, open(p, 'w')); out = os.path.join(t, 'out'); scn_cli.export(p, out, 2); port = Port(out, fx.hash32, gltf_io.read_scene); G = json.load(open(os.path.join(out, 'golden.json')))
                for g in G['instances']:
                    got = port.grow(g['seed']); self.assertEqual(port.base['id'], g['base']); self.assertTrue(close([port.pose[k] for k in sorted(g['pose'])], [g['pose'][k] for k in sorted(g['pose'])], 1e-4)); self.assertTrue(close(port.tint, g['tint'], 1e-5)); self.assertEqual([(a['g']['name'], a['k'], a['i'], a['part']['id'], a['mirror'], a['parent']) for a in got], [(b['group'], b['k'], b['i'], b['part'], b['mirror'], b['parent']) for b in g['placements']], n)
                    for a, b in zip(got, g['placements']): self.assertTrue(close([*a['pos'], a['s']], [*b['pos'], b['scale']], 1e-4), n); self.assertGreater(abs(sum(x * y for x, y in zip(a['q'], b['q']))), 1 - 1e-5)
                    P, N, T = port.merged(); box = lambda P: [[f(p[k] for p in P) for k in range(3)] for f in (min, max)]; self.assertEqual((len(P), len(T)), (g['corners'], g['triangles'])); self.assertTrue(close(box(P), g['box'], 1e-4), n); self.assertTrue(close(box(port.posed(P)), g['posed_box'], 1e-3), n); self.assertTrue(close([sum(v[k] for v in N) for k in range(3)], g['normal_sum'], 1e-2), n)
                    if g['seed'] < 2: m = scenery.assemble(scenery.Species(d), g['seed']).mesh(); self.assertEqual(T, m['T'], n)

    def test_files(self):
        with tempfile.TemporaryDirectory() as t:
            scn_cli.export(EXAMPLE, t, 2); f = sorted(os.listdir(t)); S = json.load(open(os.path.join(t, 'marrow-alder.scn.json'), encoding='utf-8')); self.assertEqual(len(S['variants']), 2); self.assertEqual(sum(x.endswith('.png') for x in f), 1)
            for v in S['variants']:
                self.assertEqual(sorted(v['triangles'], reverse=True), v['triangles'])
                for x in v['files']: R = gltf_io.read_scene(os.path.join(t, x)); self.assertEqual((len(R['meshes']), len(R['meshes'][0]['prims']), len(R['materials'])), (1, 1, 1)); self.assertEqual((R['materials'][0]['alphaMode'], R['materials'][0]['doubleSided']), ('MASK', True)); self.assertEqual(os.path.basename(R['materials'][0]['png']), 'marrow-alder.png'); self.assertTrue(R['extras']['lowpoly']['scenery']['camera']['blocks_camera'])
            T = gltf_io.read_scene(os.path.join(t, 'marrow-alder.trunk.gltf')); self.assertEqual([n['name'] for n in T['nodes'] if n['mesh'] is None], [s['name'] for s in S['bases'][0]['sockets']])
            m = scn_metrics.measure(os.path.join(t, S['variants'][0]['files'][0])); self.assertEqual(m['median']['triangles'], S['variants'][0]['triangles'][0]); self.assertEqual(m['median']['cards'], sum(p.group is not None for p in scenery.assemble(built('example'), 0).placements))


@unittest.skipUnless(Image, 'needs Pillow')
class Pictures(unittest.TestCase):
    def test_depth_and_cutout(self):
        red, holes = Image.new('RGBA', (16, 16), (255, 0, 0, 255)), Image.new('RGBA', (16, 16), (0, 0, 255, 0)); holes.paste((0, 0, 255, 255), (8, 0, 16, 16)); quad = lambda z, uv=((0, 1), (1, 1), (1, 0), (0, 0)): {'P': [(-1, 0, z), (1, 0, z), (1, 2, z), (-1, 2, z)], 'N': [(0, 1, 0)] * 4, 'UV': list(uv), 'T': [(0, 1, 2), (0, 2, 3)]}
        cam = scn_render.Camera(0, 0, 3, (0, 1, 0), (90, 90)); a, b = (quad(-.5), scn_render.Tex(red, surface='opaque'), 255), (quad(.5), scn_render.Tex(holes), 255)
        for items in ([a, b], [b, a]): im = scn_render.shot(items, cam, shadow=False); l, r = im.getpixel((28, 45)), im.getpixel((62, 45)); self.assertGreater(l[0], l[2] + 80); self.assertGreater(r[2], r[0] + 80)      # in front, whatever the order; seen through its holes
        x = {'P': [(-1, 0, -1), (1, 0, 1), (1, 2, 1), (-1, 2, -1)], 'N': [(0, 1, 0)] * 4, 'UV': a[0]['UV'], 'T': a[0]['T']}; im = scn_render.shot([(x, a[1], 255), (quad(0), scn_render.Tex(Image.new('RGBA', (8, 8), (0, 0, 255, 255)), surface='opaque'), 255)], cam, shadow=False); self.assertGreater(im.getpixel((62, 45))[0], 100); self.assertGreater(im.getpixel((28, 45))[2], 100)      # crossing planes cross
        g = [scn_render.shot([(quad(0), a[1], f)], cam, shadow=False).crop((30, 30, 60, 60)).resize((1, 1), Image.BOX).getpixel((0, 0))[1] for f in (255, 128, 0)]; self.assertTrue(g[0] < g[1] - 20 < g[2] - 40, g)

    def test_mips_keep_the_canopy(self):
        im = scn_textures.paint('whorl', (128, 128)); t = scn_render.Tex(im); a = [t._cover(m) for m in t.mips[:5]]
        for x in a: self.assertLess(abs(x - a[0]), .08, a)

    def test_sheets(self):
        with tempfile.TemporaryDirectory() as t:
            r = scn_render.sheet(built('example'), t, (0, 1, 2), size=80); self.assertEqual(Image.open(r['sheet']).size, (3 * 84 - 4, 3 * 84 - 4)); scn_render.fade_sheet(built('example'), t, size=80); g = scn_render.grove([(built('bush'), 2), (built('rock'), 1)], t, 8, size=(200, 140)); self.assertEqual(g['copies'], 8)


@unittest.skipUnless(Image, 'needs Pillow')
class Measures(unittest.TestCase):
    def test_outline(self):
        im = Image.new('L', (60, 60)); im.paste(255, (10, 10, 50, 50)); o = scn_metrics.outline(im); self.assertAlmostEqual(o['fill'], 1, 2); self.assertAlmostEqual(o['solid'], 1, 2); self.assertEqual(o['gaps'], 0); im.paste(0, (20, 20, 40, 40)); self.assertAlmostEqual(scn_metrics.outline(im)['gaps'], .25, 2)

    def test_texture(self):
        im = Image.new('RGBA', (10, 10), (0, 0, 0, 0)); im.paste((100, 100, 50, 255), (0, 0, 10, 4)); t = scn_metrics.texture(im); self.assertEqual((t['clear'], t['fringe'], t['hue'], t['saturation']), (.6, 0, 60, .5)); self.assertEqual(t['matte_off'], 150); self.assertLess(scn_metrics.texture(scn_textures.paint('cluster', (64, 64)))['matte_off'], 60)

    def test_texel_and_cards(self):
        m = {'P': [(0, 0, 0), (2, 0, 0), (2, 0, 2), (0, 0, 2)], 'N': [(0, 1, 0)] * 4, 'UV': [(0, 0), (1, 0), (1, 1), (0, 1)], 'T': [(0, 2, 1), (0, 3, 2)]}; im = Image.new('RGBA', (64, 64), (90, 90, 60, 0)); im.paste((90, 90, 60, 255), (8, 8, 56, 56)); r = scn_metrics.mesh(m, im); self.assertEqual((r['texel'], r['cards'], r['flat'], r['up'], r['doubled']), (32, 1, 1, 1, 0))

    def test_leaves_keep_their_shape(self):
        """a card as wide for its length as its region is in pixels: true; half as wide: twice too narrow"""
        def one(w):
            d = {'scn_version': 1, 'name': 'T', 'kind': 'bush', 'style': 'rich', 'textures': {'size': [256, 256], 'regions': {'a': {'rect': [0, 0, 1, 1], 'motif': 'leaf_pad'}}}, 'bases': {'b': {'sockets': {'x': {'layout': 'scatter', 'count': 8, 'radius_m': .5}}}},
                 'parts': {'p': {'shape': 'strip', 'region': 'a', 'length_m': 1.0, 'width_m': w}}, 'groups': {'x': {'pool': [{'part': 'p'}], 'size': [1, 1]}}}
            sp = scenery.Species(d); return scn_metrics.leaves(sp, [scenery.assemble(sp, s) for s in range(3)])['a']
        s, v, w = one(1.0); self.assertAlmostEqual(s, 1, 1); self.assertAlmostEqual(v, 1, 2); s, v, w = one(.5); self.assertAlmostEqual(s, 2, 1); self.assertLess(w, .6)

    def test_stretched_picture(self):
        im = Image.new('RGBA', (64, 64), (90, 90, 60, 255)); sq = lambda w: {'P': [(0, 0, 0), (w, 0, 0), (w, 0, 2), (0, 0, 2)], 'N': [(0, 1, 0)] * 4, 'UV': [(0, 0), (1, 0), (1, 1), (0, 1)], 'T': [(0, 2, 1), (0, 3, 2)], 'cut': [False, False]}
        a, b = scn_metrics.mesh(sq(2), im), scn_metrics.mesh(sq(.25), im); self.assertAlmostEqual(a['stretch'], 1, 2); self.assertAlmostEqual(b['stretch'], 8, 1)

    def test_no_shadow_from_under_the_ground(self):
        cam = scn_render.Camera(0, 20, 6, (0, .5, 0), (80, 80)); tex = scn_render.Tex(Image.new('RGBA', (8, 8), (90, 90, 90, 255)), surface='opaque'); q = lambda y: {'P': [(-1, y, -1), (1, y, -1), (1, y, 1), (-1, y, 1)], 'N': [(0, 1, 0)] * 4, 'UV': [(0, 0), (1, 0), (1, 1), (0, 1)], 'T': [(0, 1, 2), (0, 2, 3)]}
        none = scn_render.shot([], cam); self.assertEqual(scn_render.shot([(q(-1), tex, 255)], cam).tobytes(), none.tobytes()); self.assertNotEqual(scn_render.shot([(q(1), tex, 255)], cam).tobytes(), none.tobytes())

    def test_example_passes(self):
        with tempfile.TemporaryDirectory() as t: r, _ = scn_cli.check(EXAMPLE, t, 8); self.assertEqual([(x['id'], x['value']) for x in r['results'] if x['status'] in ('fail', 'warn')], [])


    def test_a_bare_crown_is_named(self):
        birch = scenery.load(os.path.join(EXAMPLES, 'paleshank-birch.json')); bare = copy.deepcopy(birch); bare['groups']['along']['fill'] = 0; off = lambda d: scn_metrics.gather(d, 4)[0]['scn.solid_off']
        self.assertLessEqual(off(birch), 1.0005); self.assertGreater(off(bare), 1.05); self.assertLessEqual(off(dict(bare, flags=['autumn', 'open'])), 1.0005)


    def test_dense_asks_for_more(self):
        """the flag allows steeper boughs, never more of them or more triangles, and wants a fuller outline than any other tree"""
        birch = scenery.load(os.path.join(EXAMPLES, 'paleshank-birch.json')); a, b = (scn_metrics.gather(dict(birch, flags=f), 2)[2]['ranges'] for f in ([], ['dense']))
        self.assertGreater(b['slope'][1], a['slope'][1]); self.assertGreaterEqual(b['solid'][0], .5); self.assertGreater(b['solid'][0], a['solid'][0]); self.assertEqual([b[k] for k in ('cards', 'triangles')], [a[k] for k in ('cards', 'triangles')])

    def test_a_species_has_its_own_density_and_age(self):
        """"fill" replaces the kind's outline range, also over the dense flag; "grown" allows forest scale and asks for it"""
        birch = scenery.load(os.path.join(EXAMPLES, 'paleshank-birch.json')); g = lambda **k: scn_metrics.gather(dict(birch, **k), 2)
        self.assertEqual(g(fill=[.4, .7], flags=['dense'])[2]['ranges']['solid'], [.4, .7]); self.assertEqual(g(fill=[.1, .99])[2]['ranges']['solid'], [.3, .92])
        a, b = g(flags=[])[2]['ranges'], g(flags=['grown'])[2]['ranges']
        self.assertGreater(b['triangles'][1], a['triangles'][1]); self.assertGreater(b['height'][0], a['height'][0]); self.assertGreater(g(flags=['grown'])[0]['scn.height_off'], 1)

    def test_a_building_is_judged_as_one(self):
        """A hut on the ground passes what a small prop would fail (triangles, height, coarser walls); past the cap it is told so."""
        wall = lambda n: {'id': 'w', 'shape': 'tube', 'region': 'wall', 'sides': 10, 'points': [[0, -.1 + 5.6 * i / n, 0, 2.4 + .3 * math.sin(3 * i / n)] for i in range(n + 1)]}
        hut = lambda kind, n: {'scn_version': 1, 'name': 'Test Round Hut', 'kind': kind, 'textures': {'size': [256, 256], 'regions': {'wall': {'rect': [0, 0, 1, 1], 'motif': 'bark_smooth'}}}, 'bases': {'a': {'pieces': [wall(n)]}}}
        M = scn_metrics.gather(hut('building', 20), 2)[0]
        self.assertEqual((M['scn.floating'], M['scn.fade_wrong'], M['scn.triangles_off'], M['scn.solid_texel_off']), (0, 0, 1, 1)); self.assertNotIn('scn.differ', M)
        self.assertGreater(scn_metrics.gather(hut('prop', 20), 2)[0]['scn.triangles_off'], 1); self.assertGreater(scn_metrics.gather(hut('building', 90), 2)[0]['scn.triangles_off'], 1)


@unittest.skipUnless(Image, 'needs Pillow')
class Command(unittest.TestCase):
    def lp(self, *a): r = subprocess.run([sys.executable, '-I', os.path.join(HERE, '..', 'lib', 'lowpoly', 'cli.py')] + list(a), capture_output=True, text=True, encoding='utf-8'); return r.returncode, r.stdout + r.stderr

    def test_routes(self):
        with tempfile.TemporaryDirectory() as t:
            self.assertEqual(self.lp('scn', 'validate', EXAMPLE)[0], 0); g = os.path.join(t, 'a.gltf'); self.assertEqual(self.lp('scn', 'build', EXAMPLE, g, '--seed', '4')[0], 0); c, out = self.lp('check', g, '--out', t); self.assertEqual(c, 0, out); self.assertIn('scn.orphans', out); self.assertNotIn('mesh.mirror', out)
            c, out = self.lp('scn', 'validate', os.path.join(t, 'no.json')); self.assertEqual(c, 2); self.assertIn('species not found', out); self.assertEqual(self.lp('scn', 'render', EXAMPLE, '--sizes', '3')[0], 2)
            f = os.path.join(t, 'f.gltf'); open(f, 'w').close(); c, out = self.lp('scn', 'metrics', f); self.assertEqual(c, 2, out); self.assertIn('could not read', out)


KNOWN = {'stream': [2166136261, 3826002220, 1548858633], 'parts': [('socket.top.00', 'fan_wide'), ('socket.top.01', 'fan_deep'), ('socket.tier.00', 'fan_deep'), ('socket.tier.01', 'fan_deep'), ('socket.tier.02', 'fan_deep'), ('socket.side.01', 'fan_small'), ('socket.side.03', 'fan_small'), ('socket.side.04', 'fan_small')],
         'pose': [1.190379, 330.613546, 44.64155, 0.931254]}

if __name__ == '__main__': unittest.main()

"""Scenery's core for structures and objects: old species come out as they always did; materials in metres, tints, nodes, finishing steps, registered shapes, pictures, checks and
fields; metrics, checks and exports of them. Needs Pillow but for the first classes."""
import copy, hashlib, io, json, math, os, random, re, struct, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, '..', 'lib'), HERE]
from lowpoly import fx, gltf_io, scenery, scn_registry as registry  # noqa: E402
from scn_rich import CHEST, HUT, KIT, LIBRARY, MATS, RICH, SHUTTERS  # noqa: E402
from scn_zoo import ZOO  # noqa: E402
try:
    from PIL import Image
    from lowpoly import scn_cli, scn_materials, scn_metrics, scn_render
except ImportError: Image = None
SK = os.path.join(HERE, '..', 'skills', 'lowpoly-scenery'); GOLD = os.path.join(HERE, 'scn_golden.json'); NEAR = os.path.join(HERE, 'scn_golden_near.json')


def close(a, b, eps=1e-5): return len(a) == len(b) and all(close(x, y, eps) if isinstance(x, (list, tuple)) else abs(x - y) <= eps for x, y in zip(a, b))


def shelf(folder):
    """the test species as files, with the library beside them"""
    out = {}
    for n, d in RICH.items(): out[n] = os.path.join(folder, n + '.json'); fx_dump(out[n], d)
    fx_dump(os.path.join(folder, 'dunholt.mat.json'), LIBRARY); return out


def fx_dump(p, d):
    with open(p, 'w', encoding='utf-8') as f: json.dump(d, f)


def with_(d, **k): return dict(copy.deepcopy(d), **k)


def one(piece, **k): return dict({'scn_version': 1, 'name': 'Bare Piece', 'kind': 'prop', 'materials': MATS, 'bases': {'b': {'pieces': [dict({'id': 'p'}, **piece)]}}}, **k)


def folder_hash(d):
    """one number for all the files: text without its line ends, pictures by their pixels, so that neither git's line ends nor Pillow's compressor counts"""
    h = hashlib.sha256()
    for f in sorted(os.listdir(d)):
        with open(os.path.join(d, f), 'rb') as x: b = x.read()
        if f.endswith('.png'):
            with Image.open(io.BytesIO(b)) as im: b = ('%s %s' % (im.mode, im.size)).encode() + im.tobytes()
        elif not f.endswith(('.bin', '.glb')): b = b.replace(b'\r\n', b'\n')
        h.update(f.encode() + b'\0' + hashlib.sha256(b).digest())
    return h.hexdigest()


NUMBER = re.compile(r'-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?'); SIGNS = 6
SLACK = {'numbers': 1e-4, 'pixels': 60}          # metres and the like; steps of 1/255. A last digit moves a sum by 1e-9 and by about 10


def bin_numbers(d, f):
    """every value the .gltf beside a .bin reads from it"""
    with open(os.path.join(d, f[:-4] + '.gltf'), encoding='utf-8') as x: g = json.load(x)
    with open(os.path.join(d, f), 'rb') as x: b = x.read()
    out = []
    for a in g['accessors']:
        v = g['bufferViews'][a['bufferView']]; n = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}[a['type']]; c = {5120: 'b', 5121: 'B', 5122: 'h', 5123: 'H', 5125: 'I', 5126: 'f'}[a['componentType']]
        fmt = '<%d%s' % (n, c); step = v.get('byteStride') or struct.calcsize(fmt); at = v.get('byteOffset', 0) + a.get('byteOffset', 0)
        for i in range(a['count']): out += struct.unpack_from(fmt, b, at + i * step)
    return out, str(len(b))


def one_way(x, key=None):
    """turns written one way: a quaternion and its negative are the same turn, and which of them comes out can hang on the last digit"""
    if isinstance(x, dict): return {k: one_way(v, k) for k, v in x.items()}
    if not isinstance(x, list): return x
    if key in ('q', 'rotation') and len(x) == 4 and all(isinstance(v, (int, float)) for v in x):
        first = next(v for v in x if abs(v) > max(map(abs, x)) - 1e-4); return [0.0 - v for v in x] if first < 0 else x
    return [one_way(v, key) for v in x]


def signs(values, name):
    """sums of all the values with plus and minus drawn from the file's name: a value that moves by d moves every sum by d, and noise in the last digit stays tiny"""
    r = random.Random(name); out = []
    for _ in range(SIGNS): bits = r.getrandbits(len(values) or 1); out.append(math.fsum(v if bits >> i & 1 else -v for i, v in enumerate(values)) if len(values) < 20000 else sum(v if c == '1' else -v for v, c in zip(values, bin(bits)[2:].zfill(len(values)))))
    return out


def near(d):
    """what the files of a folder hold, for a system whose sin and cos end in another digit: {file: [kind, how many, a hash of all that is no number, sums]}"""
    out = {}
    for f in sorted(os.listdir(d)):
        p = os.path.join(d, f); kind = 'numbers'
        if f.endswith('.png'):
            with Image.open(p) as im: v, rest, kind = im.tobytes(), '%s %s' % (im.mode, im.size), 'pixels'
        elif f.endswith('.bin'): v, rest = bin_numbers(d, f)
        else:
            with open(p, encoding='utf-8') as x: t = json.dumps(one_way(json.load(x)))
            v, rest = [float(n) for n in NUMBER.findall(t)], NUMBER.sub('#', t)
        out[f] = [kind, len(v), hashlib.sha256(rest.encode()).hexdigest()[:16], [round(x, 6) for x in signs(v, f)]]
    return out


def apart(have, want):
    """the files that differ by more than the last digit"""
    out = [f for f in set(have) ^ set(want)]
    for f in set(have) & set(want):
        a, b = have[f], want[f]
        if a[:3] != b[:3] or any(abs(x - y) > SLACK[a[0]] for x, y in zip(a[3], b[3])): out.append('%s: %s, wanted %s' % (f, a, b))
    return sorted(out)


def gold(folder, how=folder_hash):
    out = {}
    src = [('zoo-' + n, s, [0, 1, 2]) for n, s in ZOO.items()] + [(f[:-5], os.path.join(SK, 'examples', f), None) for f in sorted(os.listdir(os.path.join(SK, 'examples'))) if f.endswith('.json')] + [('example', os.path.join(SK, 'references', 'example-species.json'), None)]
    for n, s, seeds in src:
        if not isinstance(s, str): p = os.path.join(folder, n + '.json'); fx_dump(p, s); s = p
        d = os.path.join(folder, n); os.makedirs(d); scn_cli.export(s, d, seeds=seeds); out[n] = how(d)
    return out


@unittest.skipUnless(Image, 'needs Pillow')
class Same(unittest.TestCase):
    maxDiff = None

    def test_a_species_without_materials_exports_as_before(self):
        """every file of every export of the 18 species, against scn_golden.json (written before materials and nodes came). A change here changes what is already in somebody's game: only on purpose, then
        python tests/test_scn_core.py --golden writes it anew"""
        # byte for byte where the file was written; elsewhere the maths library may end in another digit, so there every number is compared, with a hair of slack
        exact = sys.platform == 'win32'
        with open(GOLD if exact else NEAR, encoding='utf-8') as f: want = json.load(f)
        with tempfile.TemporaryDirectory() as t: have = gold(t, folder_hash if exact else near)
        self.assertEqual(sorted(have), sorted(want)); bad = {n: have[n] if exact else apart(have[n], want[n]) for n in want if (have[n] != want[n] if exact else apart(have[n], want[n]))}; self.assertEqual(bad, {})

    def test_the_slack_lets_the_last_digit_by_and_nothing_else(self):
        with open(NEAR, encoding='utf-8') as f: want = json.load(f)
        with tempfile.TemporaryDirectory() as t:
            gold(t); d = os.path.join(t, 'zoo-bush'); self.assertEqual(apart(near(d), want['zoo-bush']), []); p = os.path.join(d, 'test-bush_v00.bin')
            with open(p, 'rb') as f: b = f.read()
            for move, seen in ((1e-7, False), (1e-3, True)):
                with open(p, 'wb') as f: f.write(struct.pack('<f', struct.unpack('<f', b[:4])[0] + move) + b[4:])
                self.assertEqual([x.split(':')[0] for x in apart(near(d), want['zoo-bush'])], ['test-bush_v00.bin'] if seen else [])
            with open(p, 'wb') as f: f.write(b)
            self.assertEqual(one_way({'q': [.6, -.3, -.6, -.3]}), one_way({'q': [-.6, .3, .6, .3]})); self.assertNotEqual(one_way({'q': [.6, -.3, -.6, -.3]}), one_way({'q': [.6, -.3, -.6, .3]}))
            q = os.path.join(d, 'test-bush.png')
            with Image.open(q) as im: im = im.copy()
            for x in range(8): im.putpixel((x, 0), tuple(255 - c for c in im.getpixel((x, 0))))
            im.save(q); self.assertEqual([x.split(':')[0] for x in apart(near(d), want['zoo-bush'])], ['test-bush.png'])


class Descriptor(unittest.TestCase):
    def faults(self, d): return '\n'.join(scenery.validate(d))

    def test_what_is_wrong_is_said_with_its_place(self):
        for d in (HUT, CHEST, SHUTTERS): self.assertEqual(scenery.validate(d), [])
        self.assertIn('library: read the species with scenery.load', self.faults(KIT))
        def bad(d, path, v, text):
            d = copy.deepcopy(d); x = d
            for k in path[:-1]: x = x[k]
            x[path[-1]] = v; self.assertIn(text, self.faults(d), (path, v))
        P = ('bases', 'chest', 'pieces', 0)
        for path, v, text in ((P + ('material',), 'bords', "no material 'bords' (did you mean 'boards'?)"), (P + ('material',), 'boards/edge', "has no band 'edge'"), (P + ('region',), 'x', 'goes with an atlas region'), (P + ('material',), None, 'region'), (P + ('node',), 'lit', "no node 'lit'"),
                              (P + ('rests_on',), ['lid'], 'not an earlier piece'), (P + ('role',), 'wal', 'role'), (P + ('cap_region',), 'x', 'cap_region'), (('nodes', 'lid', 'range'), [10, 90], 'around 0'), (('nodes', 'lid', 'state'), 20, 'inside its range'), (('nodes', 'lid', 'parent'), 'lid', 'its own parent'),
                              (('nodes', 'lid', 'axis'), [0, 0, 0], 'a direction'), (('nodes', 'body'), {}, 'another name'), (('nodes', 'burst', 'state'), 5, 'need a "move"'), (('materials', 'boards', 'size'), [100, 128], 'powers of two'), (('materials', 'boards', 'motif'), 'plonk', "did you mean 'plank'?"),
                              (('materials', 'boards', 'motif'), 'cluster', ''), (('materials', 'boards', 'params'), {'zz': 1}, 'params.zz'), (('materials', 'boards', 'bands'), {'a': [0, .5]}, 'run up it'), (('materials', 'cloth', 'bands'), {'a': [.5, .2]}, 'inside 0 to 1'), (('materials', 'cloth', 'tint'), {'fabric': '#050505'}, 'too dark'),
                              (('materials', 'cloth', 'tint'), {'fabric': {'channel': 'g'}}, 'nothing gives a mask'), (('materials', 'cloth', 'file'), 'x.png', 'a "motif" or a "file"'), (('after',), {'grim': {}}, "did you mean 'grime'?"), (('after',), {'grime': {'hight': 1}}, 'hight')):
            bad(CHEST, path, v, text)
        self.assertIn("a set cannot change it", self.faults(with_(CHEST, textures={'sets': {'old': {'materials': {'boards': {'tile_m': 3}}}}}))); self.assertIn('needs a "material"', self.faults(one({'shape': 'panel'}))); self.assertIn('size_m: over 0', self.faults(one({'shape': 'panel', 'material': 'stones', 'size_m': [1, 0, 1]})))

    def test_the_schema_lists_what_the_files_add(self):
        s = scenery.schema_md()
        for x in ('Material (in "materials")', 'Node (in "nodes")', 'Shape "panel"', 'Shape "disc"', 'After "grime"'): self.assertIn(x, s)

    def test_every_added_file_loads(self):
        for k in registry.FILES: registry.load(k)
        self.assertEqual(registry.BROKEN, {})

    def test_a_shape_in_a_file_of_its_own(self):
        """the whole interface of a shape: keys and faults, skin, earlier pieces, solid, socket, mark; and a field"""
        def build(k, R, job):
            m = scenery.Mesh(); y = job.local((0, job.piece(k['under']).box()[1][1], 0))[1]; m.pen(job.skin()); m.face([(0, y, 0), (k['len_m'], y, 0), (k['len_m'], y + 1, 0), (0, y + 1, 0)], job.skin('trim') or job.skin()); job.solid(role='beam', thick_m=.2, rests_on=[k['under']], data={'n': R()})
            job.socket('hook', (k['len_m'], y, 0), node='swing'); job.mark('walk', (0, y, 0), size=(1, 2, 3), kind='ramp'); return m
        try:
            registry.shape('t_bar', 'a test', {'len_m': ('num', 1, ''), 'under': ('piece', None, ''), 'trim': ('material', None, '')}, faults=lambda k: ['len_m: over 0'] if k['len_m'] <= 0 else [], sockets=lambda k: ['hook'])(build)
            registry.field('t_use', 'how', {'opens': ('node', None, ''), 'far_m': ('num', 1.5, '')})(lambda sp, v: ['far_m: under 9'] if v.get('far_m', 0) > 9 else [])
            d = with_(CHEST, t_use={'opens': 'lid'}); P = d['bases']['chest']['pieces']; P.append({'id': 'bar', 'shape': 't_bar', 'material': 'boards', 'trim': 'cloth', 'under': 'body', 'at': [0, .1, .3], 'rot_deg': [0, 90, 0]}); d['nodes']['swing'] = {'move': 'turn', 'range': [-20, 20]}
            d['parts'] = {'ring': {'shape': 'disc', 'material': 'boards', 'radius_m': .1}}; d['groups'] = {'hook': {'pool': [{'part': 'ring'}]}}; self.assertEqual(scenery.validate(d), []); i = scenery.assemble(d, 3); z = next(z for z in i.pieces if z.id == 'bar')
            self.assertEqual((z.role, z.thick_m, z.rests), ('beam', .2, ['body'])); self.assertAlmostEqual(min(p[1] for p in z.mesh.P), .45); self.assertTrue(0 <= z.data['n'] < 1); self.assertEqual(i.sp.bases['chest'].marks[0]['extras'], {'kind': 'ramp'}); self.assertEqual(i.nodes[i.placements[0].node].name, 'swing')
            self.assertEqual({i.sp.mats[a] for a, z_ in zip(i.mesh()['M'], i.mesh()['piece']) if i.pieces[z_] is z}, {'cloth'}); self.assertEqual(i.sp.d['t_use'], {'opens': 'lid', 'far_m': 1.5})
            e = copy.deepcopy(d); del e['nodes']['swing']; self.assertRaisesRegex(scenery.ScnError, "the node 'swing'", scenery.assemble, e)
            for k, v, text in (('len_m', -1, 'len_m: over 0'), ('under', 'bdy', "did you mean 'body'?"), ('trim', 'no', 'no material')): P[-1][k], old = v, P[-1].get(k, 1); self.assertIn(text, self.faults(d)); P[-1][k] = old
            self.assertIn("no node 'lad'", self.faults(with_(d, t_use={'opens': 'lad'}))); self.assertIn('t_use: far_m', self.faults(with_(d, t_use={'far_m': 10})))
        finally:
            for t in (registry.SHAPES, scenery.SHAPES, scenery.BUILD): t.pop('t_bar', None)
            registry.FIELDS.pop('t_use', None); scenery.SPECIES.pop('t_use', None)
        with self.assertRaises(ValueError): registry.shape('box', '', {})(build)


class Laying(unittest.TestCase):
    """pictures in metres"""
    def test_a_metre_is_a_metre_on_every_face(self):
        D = {'panel': {'shape': 'panel', 'material': 'stones', 'size_m': [3, 2.2, .3], 'bottom': True}, 'turned': {'shape': 'panel', 'material': 'stones', 'rot_deg': [35, 20, 10]}, 'disc': {'shape': 'disc', 'material': 'boards'}, 'box': {'shape': 'box', 'material': 'boards', 'size_m': [.4, 2, .3], 'bottom': True},
             'beam': {'shape': 'box', 'material': 'trim/edge', 'size_m': [2.5, .3, .2], 'grain': 'x', 'bottom': True}, 'post': {'shape': 'tube', 'material': 'boards', 'radius_m': .3, 'tip': 1, 'sides': 8, 'length_m': 2, 'cap': 'flat'}, 'shard': {'shape': 'shard', 'material': 'stones'}}
        for n, p in D.items():
            i = scenery.assemble(one(p)); m = i.mesh(); ratio = []
            for t, a in zip(m['T'], m['M']):
                s = i.skin(i.sp.mats[a]); P, U = ([m[k][j] for j in t] for k in ('P', 'UV')); U = [(u * s.tile[0], v * s.tile[1]) for u, v in U]; ratio += [math.dist(U[j], U[j - 1]) / math.dist(P[j], P[j - 1]) for j in range(3)]
            self.assertTrue(all(.72 < r < 1.32 for r in ratio) if n == 'post' else all(abs(r - 1) < 1e-3 for r in ratio), (n, min(ratio), max(ratio)))

    def test_neighbours_go_on(self):
        """two walls end to end, and one on a grid of whole tiles: the same place in the picture on both sides of the joint; from its own pivot when asked"""
        def wall(x, **m): d = one({'shape': 'panel', 'material': 'stones', 'size_m': [1.3, 2, .3], 'at': [x, 0, 0]}); d['materials'] = dict(MATS, stones=dict(MATS['stones'], **m)); return scenery.assemble(d).mesh()
        at = lambda m, x: next(u for p, u, n in zip(m['P'], m['UV'], m['N']) if close(p, (x, 0, 0)) and n[2] > .9)
        self.assertTrue(close(at(wall(0), 1.3), at(wall(1.3), 1.3))); self.assertTrue(close(at(wall(0, phase='piece'), 0), at(wall(1.3, phase='piece'), 1.3))); a, b = at(wall(0), 0), at(wall(4), 4); self.assertAlmostEqual((a[0] - b[0]) % 1, 0, 6)

    def test_bands_hold(self):
        i = scenery.assemble(one({'shape': 'box', 'material': 'trim/edge', 'size_m': [2.5, .3, .2], 'grain': 'x'})); v = [u[1] for u in i.mesh()['UV']]; self.assertTrue(0 < min(v) and max(v) < .25)
        with self.assertRaises(scenery.ScnError) as e: scenery.assemble(one({'shape': 'box', 'material': 'trim/edge', 'size_m': [2.5, .9, .2], 'grain': 'x'}))
        self.assertIn('the band is 0.50 m high', str(e.exception))

    def test_a_material_leaves_the_form_alone(self):
        """the same draws: a shape has the same corners with a region and with a material"""
        for p in ({'shape': 'hull'}, {'shape': 'tube', 'bend_deg': 20, 'gnarl': .3, 'flare': .3} if 'gnarl' in scenery.SHAPES['tube'][1] else {'shape': 'tube', 'bend_deg': 20}, {'shape': 'box', 'warp': .1}):
            a = scenery.assemble(one(dict(p, material='stones')), 5).mesh(); b = scenery.assemble(dict(one(dict(p, region='r')), materials={}, textures={'regions': {'r': {'rect': [0, 0, 1, 1], 'motif': 'stone'}}}), 5).mesh()
            self.assertEqual([[tuple(round(c, 9) for c in a['P'][k]) for k in t] for t in a['T']], [[tuple(round(c, 9) for c in b['P'][k]) for k in t] for t in b['T']], p['shape'])


class Nodes(unittest.TestCase):
    def test_what_hangs_on_what(self):
        i = scenery.assemble(HUT, 0); N = {n.name: n for n in i.nodes}; self.assertEqual([n.name for n in i.nodes], ['body', 'roof', 'door', 'bolt']); self.assertEqual(i.nodes[N['bolt'].parent].name, 'door')
        own = {z.name: i.nodes[z.node].name for z in i.pieces}; self.assertEqual({own[k] for k in own if k.endswith('stack')}, {'roof'}); self.assertEqual({own[k] for k in own if k.endswith('sheet')}, {'body'})          # a chimney goes with its roof
        gone = i.mesh(hide=['roof']); self.assertNotIn(1, gone['node']); self.assertLess(max(p[1] for p in gone['P']), 2.7); self.assertEqual(set(i.mesh(hide=['door'])['node']), {0, 1})                                        # and a bolt with its door
        with self.assertRaises(scenery.ScnError): i.mesh(hide=['rof'])
        m = i.mesh(); self.assertEqual(sum(len(g['T']) for _, _, g in scenery.groups_of(m)), len(m['T'])); self.assertEqual([(a, b) for a, b, _ in scenery.groups_of(m)], sorted(set(zip(m['node'], m['M']))))

    def test_a_door_turns_and_its_bolt_with_it(self):
        i = scenery.assemble(HUT, 0); at = lambda **s: [p for p, n in zip(*(lambda m: ([m['P'][t[0]] for t in m['T']], m['node']))(i.mesh(state=s))) if n == 3]
        a, b, c = at(), at(door=-90), at(door=-90, bolt=-.2); turn = lambda p: (.6 - (p[2] - 1.9), p[1], 1.9 + (p[0] - .6)); self.assertTrue(all(close(turn(p), q) for p, q in zip(a, b))); self.assertTrue(all(abs(math.dist(p, q) - .2) < 1e-6 and abs(p[0] - q[0]) < 1e-6 for p, q in zip(b, c)))          # its slide is turned too
        self.assertEqual(i.mesh(state={'door': 'open'})['P'], i.mesh(state={'door': -100})['P'])
        with self.assertRaises(scenery.ScnError): i.mesh(state={'roof': 3})

    def test_copies_have_nodes_of_their_own(self):
        """on a mirrored copy the hinge is on the other side and the leaf opens the other way"""
        d = copy.deepcopy(SHUTTERS); d['groups']['side']['mirror'] = .5; sp = scenery.Species(d); i = next(i for i in (scenery.Instance(sp, s) for s in range(40)) if len({p.mirror for p in i.placements}) == 2); self.assertEqual([n.name for n in i.nodes], ['body', 'leaf.00', 'latch.00', 'leaf.01', 'latch.01'])
        A, B = [], []
        for s, out in (({}, A), ({'leaf': 'open', 'latch': .3}, B)):
            m = i.mesh(state=s)
            for k, p in enumerate(i.placements):
                inv = (-p.q[0], -p.q[1], -p.q[2], p.q[3]); out.append([(lambda v: (-v[0] if p.mirror else v[0], v[1], v[2]))(fx.qrot(inv, fx._mul(fx._sub(m['P'][c], p.pos), 1 / p.s))) for t, n in zip(m['T'], m['node']) if n in (1 + 2 * k, 2 + 2 * k) for c in sorted(t)])
        key = lambda P: sorted(tuple(round(c, 4) + 0.0 for c in p) for p in P); self.assertEqual(key(A[0]), key(A[1])); self.assertEqual(key(B[0]), key(B[1])); self.assertNotEqual(key(A[0]), key(B[0])); self.assertGreater(min(p[2] for p in B[0]), 0)                                                    # and clear of the wall

    def test_hidden_until_needed(self): i = scenery.assemble(CHEST); self.assertNotIn(i.node_index('burst'), i.mesh()['node']); self.assertIn(i.node_index('burst'), i.whole()['node'])

    def test_finishing_steps(self):
        i = scenery.assemble(HUT, 0); m = i.mesh(); foot = [c[0] for p, c, t in zip(m['P'], m['C'], m['P']) if p[1] < .01]; self.assertLess(min(foot), .7); self.assertEqual(max(c[0] for c in m['C']), 1.0); self.assertEqual(sorted(i.rests_on(next(z for z in i.pieces if z.id == 'lintel'))), ['front_l', 'front_r'])
        w = next(z for z in i.pieces if z.id == 'left'); self.assertEqual((w.role, w.thick_m, i.rests_on(w)), ('wall', .3, ['ground'])); [self.assertAlmostEqual(a, b, 9) for p, q in zip(w.data['path'], [[-2.1, 2.0], [-2.1, -1.6]]) for a, b in zip(p, q)]; n = len(i.whole()['T']); i.drop(w); i.add('rubble', w.mesh, material='boards', node='roof'); m = i.whole(); self.assertEqual(len(m['T']), n)
        self.assertEqual({(i.nodes[a].name, i.sp.mats[b]) for a, b, z in zip(m['node'], m['M'], m['piece']) if i.pieces[z].id == 'rubble'}, {('roof', 'boards')})

    def test_a_step_can_grow_things(self):
        try:
            @registry.after('t_grow', 'a test', {'at_y': ('num', 1, '')}, order=80, sockets=lambda s: ['ledge'])
            def _g(i, s): i.plant('ledge', [scenery.Socket('ledge', 0, (0, s['at_y'], 2), (0, 1, 0), (0, 0, 1))])
            d = copy.deepcopy(HUT); d['after']['t_grow'] = {'at_y': 1.5}; d['parts']['tuft'] = {'shape': 'disc', 'material': 'cloth', 'radius_m': .2}; d['groups']['ledge'] = {'pool': [{'part': 'tuft'}]}; self.assertEqual(scenery.validate(d), []); a, b = scenery.assemble(d, 1), scenery.assemble(HUT, 1)
            self.assertEqual(len(a.pieces), len(b.pieces) + 1); self.assertEqual([p.pos for p in a.placements][:len(b.placements)], [p.pos for p in b.placements]); self.assertEqual(len({p.label for p in a.placements}), len(a.placements)); self.assertEqual(scenery.floating(a), [])
            for drop, left in ((0, (1, 1, 1)), (1, (1, 1, 0)), (2, (1, 0, 0))): d['groups']['ledge']['lod_drop'] = drop; self.assertEqual(tuple(sum(p.group == 'ledge' for p in scenery.assemble(d, 1, lod=k).placements) for k in range(3)), left)
        finally: registry.AFTER.pop('t_grow', None)


@unittest.skipUnless(Image, 'needs Pillow')
class Pictures(unittest.TestCase):
    def test_a_tint_is_the_engines_sum(self):
        """the exported picture recoloured by the documented formula is the picture painted in that colour"""
        d, _ = scenery.resolve(CHEST); a, b = scn_materials.picture(d, 'cloth'), scn_materials.picture(d, 'cloth', tints={'fabric': '#4a6a8a'}); lum = lambda c: .299 * c[0] + .587 * c[1] + .114 * c[2]; k0 = lum((0x8a, 0x4a, 0x3a)); self.assertEqual(a.tints['fabric'], {'color': '#8a4a3a', 'channel': 'r'}); off = []
        for p, q, m in zip(*(list(x.convert('RGB').getdata()) for x in (a.image, b.image, a.mask))): s = lum(p) / k0; off += [abs(p[j] + (min(255, s * t) - p[j]) * m[0] / 255 - q[j]) for j, t in enumerate((0x4a, 0x6a, 0x8a))]
        self.assertLess(sum(off) / len(off), 1.5); self.assertLess(max(off), 6); self.assertEqual(scn_materials.slots(d), {'fabric': {'color': '#8a4a3a', 'materials': ['cloth'], 'about': 'awning and cushions'}})

    def test_a_named_colour_comes_out_as_named(self):
        d, _ = scenery.resolve(CHEST); L = sorted(scn_materials.picture(d, 'cloth').image.convert('L').getdata()); self.assertAlmostEqual(L[int(.8 * len(L))], .299 * 0x8a + .587 * 0x4a + .114 * 0x3a, delta=5)

    def test_a_library_is_the_same_for_all(self):
        with tempfile.TemporaryDirectory() as t:
            f = shelf(t); a = scenery.resolve(scenery.load(f['kit']))[0]; b = dict(scenery.load(f['kit']), name='Other House', textures={'palette': {'stone': '#ff0000'}}); b = scenery.resolve(b)[0]; pic = lambda d, s=None: scn_materials.picture(d, 'stones', s).image.tobytes(); self.assertEqual(pic(a), pic(b)); self.assertNotEqual(pic(a), pic(a, 'frost'))
            own = dict(KIT, materials={'stones': {'motif': 'stone'}}); fx_dump(f['kit'], own); c = scenery.load(f['kit']); self.assertEqual(c['materials']['stones'], {'motif': 'stone'}); self.assertNotIn('stones', c['library']['materials']); fx_dump(f['kit'], dict(KIT, library='no.mat.json'))
            with self.assertRaises(scenery.ScnError): scenery.load(f['kit'])

    def test_a_finished_picture_with_its_mask(self):
        """a file instead of a motif: only what the mask covers takes the colour, and a colour left out is as painted"""
        with tempfile.TemporaryDirectory() as t:
            im = Image.new('RGB', (32, 32), (200, 100, 50)); im.save(os.path.join(t, 'a.png')); k = Image.new('RGB', (32, 32), (0, 0, 0)); k.paste((0, 255, 0), (0, 0, 16, 32)); k.save(os.path.join(t, 'k.png')); m = {'file': 'a.png', 'tint_file': 'k.png', 'size': [32, 32], 'tile_m': .5, 'tint': {'paint': {'channel': 'g'}}}
            d, _ = scenery.resolve(one({'shape': 'disc', 'material': 'm'}, materials={'m': m})); p = scn_materials.picture(d, 'm', folder=t); c = p.tints['paint']['color']; self.assertTrue(close([int(c[j:j + 2], 16) for j in (1, 3, 5)], (200, 100, 50), 2), c); self.assertEqual(p.image.getpixel((3, 3))[:3], (200, 100, 50)); q = scn_materials.picture(d, 'm', folder=t, tints={'paint': '#3264c8'}).image
            self.assertEqual(q.getpixel((20, 3))[:3], (200, 100, 50)); self.assertGreater(q.getpixel((3, 3))[2], q.getpixel((3, 3))[0]); d, _ = scenery.resolve(one({'shape': 'disc', 'material': 'm'}, materials={'m': dict(m, size=[64, 32])})); self.assertRaisesRegex(scenery.ScnError, 'another shape', scn_materials.picture, d, 'm', None, t)

    def test_registered_motifs_paint_as_told(self):
        registry.load('materials')
        for n, m in registry.MOTIFS.items():
            w, h = m['size']; d, _ = scenery.resolve({'scn_version': 1, 'name': 'm', 'kind': 'building', 'bases': {}, 'materials': {'x': {'motif': n}}}, check=False); p = scn_materials.picture(d, 'x'); self.assertEqual(p.image.size, (w, h), n); self.assertEqual(scn_materials.picture(d, 'x').image.tobytes(), p.image.tobytes(), n)


@unittest.skipUnless(Image, 'needs Pillow')
class Measured(unittest.TestCase):
    def test_each_material_with_its_own_picture(self):
        d = copy.deepcopy(CHEST); d['materials']['boards']['tile_m'] = 4.0; M, notes, F = scn_metrics.gather(d, 2); self.assertEqual(M['scn.materials'], 2); self.assertAlmostEqual(F['by_material']['boards']['texel'], 32, delta=1); self.assertAlmostEqual(F['by_material']['cloth']['texel'], 160, delta=2)
        self.assertGreater(M['scn.mat_ratio'], 4); self.assertGreater(M['scn.mat_texel_off'], 1.5); self.assertTrue(any('material boards' in n for n in notes)); self.assertEqual(M['scn.floating'], 0); self.assertEqual(M['scn.checks_lost'], 0)

    def test_the_file_says_what_the_species_says(self):
        """the old fault: only the first material was read. And what waits to be shown is not counted"""
        with tempfile.TemporaryDirectory() as t:
            f = shelf(t); scn_cli.export(f['chest'], os.path.join(t, 'x')); a = scn_metrics.measure(f['chest'], folder=t); b = scn_metrics.measure(os.path.join(t, 'x', 'marsh-coffer.gltf')); self.assertEqual(b['materials'], 2); self.assertEqual(a['median']['triangles'], b['median']['triangles'])
            for k in ('boards', 'cloth'): self.assertAlmostEqual(a['by_material'][k]['texel'], b['by_material']['marsh-coffer.' + k]['texel'], delta=.6)
            self.assertAlmostEqual(a['texture']['value'], b['texture']['value'], delta=.01)

    def test_limits_go_by_kind(self):
        row = lambda M: next(r for r in scn_cli.verdict(M) if r['id'] == 'scn.textures'); self.assertEqual(row({'scn.materials': 2})['status'], 'fail')
        for kind, most in (('building', 8), ('kit', 4), ('furniture', 3), ('tree', 1)): self.assertEqual([row({'scn.materials': n, 'scn.kind': kind})['status'] for n in (most, most + 1)], ['pass', 'fail'], kind)
        self.assertEqual(scn_metrics.limits('building', 'hut')['triangles'], [200, 800]); self.assertEqual(scn_metrics.limits('prop', 'crate', 'classic')['triangles'], [10, 28])
        with self.assertRaises(fx.FxError): scn_metrics.limits('building', 'hutt')

    def test_what_blocks_the_view_gives_way(self):
        f = lambda d: scn_metrics.gather(d, 1)[0]['scn.fade_wrong']; solid = {'camera': {'blocks_camera': False, 'fade_alpha': 255}}; self.assertEqual(f(HUT), 0); self.assertEqual(f(with_(HUT, **solid)), 0); d = with_(HUT, **solid); d['nodes']['roof']['hide'] = False; self.assertEqual(f(d), 1); self.assertEqual(f(CHEST), 0)

    def test_added_checks(self):
        d = copy.deepcopy(HUT); d['bases']['hut']['pieces'][0]['size_m'][2] = .1; M, notes, _ = scn_metrics.gather(d, 1); self.assertEqual(M['scn.wall_thin'], .1); r = next(r for r in scn_cli.verdict(M) if r['id'] == 'scn.wall_thin'); self.assertEqual(r['status'], 'warn')
        try: registry.check('scn.t_stops', max=0)(lambda q: 1 / 0); M, notes, _ = scn_metrics.gather(CHEST, 1); self.assertEqual(M['scn.checks_lost'], 1); self.assertTrue(any('scn.t_stops stopped' in n for n in notes))
        finally: registry.CHECKS.pop('scn.t_stops', None)


@unittest.skipUnless(Image, 'needs Pillow')
class Files(unittest.TestCase):
    @classmethod
    def setUpClass(c): c.t = tempfile.TemporaryDirectory(); c.f = shelf(c.t.name); c.made = {n: scn_cli.export(p, os.path.join(c.t.name, 'x_' + n)) for n, p in c.f.items()}

    @classmethod
    def tearDownClass(c): c.t.cleanup()

    def side(self, n):
        with open(self.made[n][-1], encoding='utf-8') as f: return json.load(f)

    def test_a_file_puts_everything_where_it_was(self):
        """nodes with pivots, parents, a default state that is not closed, mirrored copies, and the pose"""
        S = copy.deepcopy(HUT); S['nodes']['door']['state'] = -40; S['nodes']['bolt']['state'] = -.1; S['instance'] = {'scale': [1.1, 1.1], 'lean_deg': [3, 3]}
        T = copy.deepcopy(SHUTTERS); T['groups']['side']['mirror'] = .5; T['nodes']['leaf']['state'] = -50
        for d, posed in ((S, False), (S, True), (T, False)):
            sp = scenery.Species(d); i = scenery.assemble(sp, 2); p = os.path.join(self.t.name, 'one', 'a.gltf'); os.makedirs(os.path.dirname(p), exist_ok=True); gltf_io.write_scene(scn_cli.scene_rich(i, scn_cli.Pictures(sp, os.path.dirname(p), '.'), posed), p); a = gltf_io.scene_flat(gltf_io.read_scene(p)); b = i.posed() if posed else i.mesh()
            self.assertEqual(len(a['T']), len(b['T'])); rows = lambda m: sorted([[round(x, 3) + 0.0 for c in t for x in m['P'][c] + m['UV'][c]] for t in m['T']]); self.assertTrue(close(rows(a), rows(b), .0021), (d['name'], posed)); N = lambda m: sorted([sum(m['N'][c][k] for t in m['T'] for c in t) for k in range(3)]); self.assertTrue(close(N(a), N(b), .01 * len(a['T'])))

    def test_names_for_an_engine(self):
        S = gltf_io.read_scene(self.made['hut'][0]); n = [x['name'] for x in S['nodes']]
        for x in ('body', 'hide.roof', 'move.door', 'move.bolt', 'socket.ridge.00', 'collide.box.00', 'collide.box.08'): self.assertIn(x, n)
        door = S['nodes'][n.index('move.door')]; self.assertTrue(close(door['t'], (.6, 0, 1.9))); self.assertEqual((door['extras']['range'], door['extras']['motion']), ([-100, 0], {'open_s': .8})); self.assertEqual(S['nodes'][S['nodes'][n.index('move.bolt')]['parent']]['name'], 'move.door'); self.assertEqual(S['extras']['lowpoly']['scenery']['class'], 'hut')
        cloth = next(m for m in S['materials'] if m['name'].endswith('.cloth')); self.assertEqual(cloth['pbrMetallicRoughness']['roughnessFactor'], .95); self.assertEqual(cloth['extras']['lowpoly']['tints']['fabric']['color'], '#8a4a3a'); mask = os.path.join(self.t.name, 'x_hut', cloth['extras']['lowpoly']['tint_mask'] or 'none'); self.assertTrue(os.path.isfile(mask))

    def test_pictures_are_written_once(self):
        for n, folder in ((n, os.path.join(self.t.name, 'x_' + n)) for n in RICH):
            here = os.listdir(folder); self.assertFalse([f for f in here if f.endswith('.png')], n)
            for g in (f for f in here if f.endswith('.gltf')):
                with open(os.path.join(folder, g), encoding='utf-8') as f:
                    for im in json.load(f)['images']: self.assertTrue(im['uri'].startswith('materials/') and os.path.isfile(os.path.join(folder, im['uri'])), im)
        self.assertEqual(sorted(os.listdir(os.path.join(self.t.name, 'x_kit', 'materials'))), ['dunholt.boards.png', 'dunholt.stones.png', 'dunholt.stones_frost.png'])                # of the library only what is used

    def test_the_sidecar(self):
        s = self.side('kit'); self.assertEqual([b['id'] for b in s['bases']], ['wall', 'half', 'floor']); self.assertEqual([v['files'] for v in s['variants']], [['low-keep-pieces_%s.gltf' % b] for b in ('wall', 'half', 'floor')]); self.assertEqual(s['files']['sets'], {'frost': {'stones': 'materials/dunholt.stones_frost.png'}}); self.assertTrue(close(s['bases'][0]['box'], [[0, 0, -.4], [4, 3, 0]]))
        s = self.side('chest'); self.assertEqual(len(s['variants']), 1); self.assertEqual({n['name']: n['shown'] for n in s['bases'][0]['nodes']}, {'body': True, 'lid': True, 'burst': False}); self.assertEqual(s['tints']['fabric']['materials'], ['cloth']); self.assertEqual(s['materials']['cloth']['channel'] if 'channel' in s['materials']['cloth'] else s['materials']['cloth']['tints']['fabric']['channel'], 'r')

    def test_the_command_line(self):
        def lp(*a): r = subprocess.run([sys.executable, os.path.join(HERE, '..', 'lib', 'lowpoly', 'cli.py'), 'scn', *a], capture_output=True, text=True, encoding='utf-8'); return r.returncode, r.stdout + r.stderr
        o = os.path.join(self.t.name, 'r'); hut = self.f['hut']; lib = os.path.join(self.t.name, 'dunholt.mat.json')
        for want, text, *a in ((0, 'sheet.png', 'render', hut, '--out', o, '--seeds', '0', '--size', '64', '--hide', 'roof', '--state', 'door=-60,bolt=open', '--tint', 'fabric=#446688'), (2, "no node 'rof'", 'render', hut, '--out', o, '--hide', 'rof'), (2, "no slot 'cloth'", 'render', hut, '--out', o, '--tint', 'cloth=#446688'),
                               (2, 'no base', 'build', hut, os.path.join(o, 'a.gltf'), '--base', 'x'), (0, 'wrote', 'build', self.f['kit'], os.path.join(o, 'a.glb'), '--base', 'half', '--set', 'frost'), (0, '0 missed', 'materials', o, '--of', lib, '--check', 'yes'), (0, '0 missed', 'materials', o, '--check', 'yes'), (0, 'PASSED', 'check', self.f['kit'], '--out', o),
                               (0, 'sets.html', 'view', hut, o), (0, 'copies', 'grove', hut, o, '--count', '3'), (0, 'scn.mat_ratio', 'check', self.made['hut'][0], '--out', o)): c, out = lp(*a); self.assertEqual(c, want, (a, out)); self.assertIn(text, out)

    def test_hiding_is_seen(self):
        sp = scenery.Species(CHEST); tex = scn_render.texture(sp); i = scenery.assemble(sp); cam = scn_render.fit([i.mesh()], (96, 96), 35, 40, None); a, b = (scn_render.shot([(m, tex, 255)], cam).tobytes() for m in (i.mesh(), i.mesh(hide=['lid']))); self.assertNotEqual(a, b)


if __name__ == '__main__':
    if '--golden' in sys.argv:
        for path, how in ((GOLD, folder_hash), (NEAR, near)):
            with tempfile.TemporaryDirectory() as t: g = gold(t, how)
            with open(path, 'w', encoding='utf-8', newline='\n') as f: json.dump(g, f, indent=None if how is near else 1, separators=(',', ':') if how is near else None); f.write('\n')
    else: unittest.main()

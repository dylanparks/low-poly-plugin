"""The pictures that repeat: walls, roofs, trims, ground, paths, finishes. Each is measured, not only painted: its border at every turn it is laid at, how far it repeats, its colour and grain
against its class in profiles/mat, its tint masks. Painted in six processes; about a minute."""
import copy, json, os, sys, unittest
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, '..', 'lib'), HERE]
from lowpoly import scn_registry as registry  # noqa: E402
try:
    from PIL import Image, ImageChops, ImageStat
    from lowpoly import mat_checks, mat_ground, materials, scenery, scn_materials
except ImportError: Image = None

WANTED = {
    'structures': 'rubble_wall ashlar brick plaster logs shingle slate clay_tile thatch flagstone boards trim_timber trim_stone trim_metal mud_brick sandstone glazed_bands glazed_tile sheet_metal paper_screen lattice',
    'terrain': 'turf turf_dry rough_grass forest_floor soil gravel sand snow mud_wet cobble rock_face path_edge',
    'objects': 'wood_walnut wood_oak wood_ash wood_pine wood_dark wood_painted plain_weave basket_weave velvet leather boucle stripe check iron brass gold clay glass bone wicker coin_pile'}
ALL = [n for v in WANTED.values() for n in v.split()]
HOUSE = ['flush_boards', 'lap_boards', 'smooth_plaster', 'concrete', 'clear_glass']
OWN = ALL + ['linen', 'steel', 'window_glass'] + HOUSE
TINTED = {'plaster': ('paint',), 'thatch': ('roof',), 'sheet_metal': ('metal',), 'glazed_tile': None, 'glazed_bands': ('glaze', 'glaze2'), 'paper_screen': ('paper', 'wood'), 'velvet': ('fabric',), 'leather': None, 'boucle': ('fabric',),
          'stripe': ('fabric', 'accent'), 'check': ('fabric', 'accent'), 'basket_weave': ('fabric',), 'iron': ('metal',), 'brass': ('metal',), 'gold': ('metal',), 'wood_oak': ('wood',), 'wood_painted': ('wood',), 'plain_weave': None}
GROUND = [n for n in mat_ground.GROUNDS] if Image else []


def species(n, seed=0, **k): return {'scn_version': 1, 'name': 'm', 'kind': 'building', 'bases': {}, 'materials': {'x': dict({'motif': n, 'seed': seed}, **k)}}


def paint(n, seed=0, **k): return scn_materials.picture(scenery.resolve(species(n, seed, **k), check=False)[0], 'x')


def look(a):
    """one job, in a process of its own: (key, measures)"""
    n, seed, params = a; registry.load('materials'); M = registry.MOTIFS[n]; P = mat_checks.profile(M['cls']) or {}; p = paint(n, seed, params=params)
    return a[:2] + (json.dumps(params),), mat_checks.measures(p.image, M['size'][0] / M['tile_m'], bool(P.get('turns')), bool(P.get('strips')) or n in materials.TRIM)


def join(n):
    """how variants of a ground meet: every pair, every side to every side"""
    V = [mat_ground.with_height(n, variant=v).convert('RGB') for v in range(4)]; return n, max(mat_checks.meets(a, b) for i, a in enumerate(V) for b in V[i:]), len({v.tobytes() for v in V})


def sides(im):
    """its four sides, read so that two pictures laid side by side have the same"""
    im = im.convert('RGB'); w, h = im.size; g = im.load(); return {'top': [g[x, 0] for x in range(w)], 'right': [g[w - 1, y] for y in range(h)], 'bottom': [g[x, h - 1] for x in range(w)][::-1], 'left': [g[0, y] for y in range(h)][::-1]}


def road(pair):
    """a path in a ground: the twelve tiles, the worst step from a side of one to the same kind of side of another, and to the plain pictures"""
    ground, path = pair; T = mat_ground.wang(ground, path); G, P = (mat_ground.with_height(n).convert('RGB') for n in pair); kinds = {True: [], False: []}
    for k, im in T.items():
        for s, row in sides(im).items(): kinds[s in mat_ground.CASES[int(k[0])]].append(row)
    lu = lambda c: .299 * c[0] + .587 * c[1] + .114 * c[2]; gap = lambda a, b: sum(abs(lu(p) - lu(q)) for p, q in zip(a, b)) / len(a); own = lambda rows: max(gap(rows[0], r) for r in rows)
    plain = sides(G)['top']; return pair, sorted(T), own(kinds[False]), own(kinds[True]), min(gap(plain, r) for r in kinds[False]), len({im.tobytes() for im in T.values()})


R = {}


def setUpModule():
    if not Image: raise unittest.SkipTest('needs Pillow')
    registry.load('materials')
    with ProcessPoolExecutor(min(6, os.cpu_count() or 2)) as X:
        a = [X.submit(look, (n, s, {})) for n in OWN if n in registry.MOTIFS for s in (3,)]; b = [X.submit(join, n) for n in GROUND + ['flagstone']]; c = [X.submit(road, p) for p in (('turf', 'soil'), ('turf_dry', 'cobble'))]
        R['look'] = dict(f.result() for f in a); R['join'] = [f.result() for f in b]; R['road'] = [f.result() for f in c]


class Materials(unittest.TestCase):
    def test_all_there(self):
        self.assertEqual([n for n in ALL if n not in registry.MOTIFS], []); self.assertFalse(registry.BROKEN)

    def test_borders_do_not_show(self):
        """at every turn a class is laid at: ground at all four"""
        self.assertEqual({k[:2]: d['seam'] for k, d in R['look'].items() if d['seam'] > 1.3}, {})
        self.assertTrue(all(mat_checks.profile(registry.MOTIFS[n]['cls'])['turns'] for n in GROUND + ['flagstone']))

    def test_variants_join(self):
        for n, worst, many in R['join']: self.assertLessEqual(worst, 1.3, n); self.assertEqual(many, 4, n)

    def test_paths_join(self):
        for pair, names, ground, path, plain, many in R['road']:
            self.assertEqual(names, ['%d%s' % (c, v) for c in range(6) for v in 'ab']); self.assertEqual(many, 12, pair)
            self.assertEqual(plain, 0, pair); self.assertLess(max(ground, path), 5, pair)                  # of 255; a side beside a bend differs near its corner only

    def test_in_their_class(self):
        """colour, grain, repeat, one mark, against profiles/mat"""
        bad = []
        for (n, s, _), d in R['look'].items():
            P = mat_checks.profile(registry.MOTIFS[n]['cls'])
            for k in ('spread', 'dark', 'repeat', 'mark', 'saturation', 'value', 'hue'):
                r = mat_checks._limit(P, n, k); v = d[k]
                if not r or v is None or (k == 'hue' and d['saturation'] < .12): continue
                if not r[0] <= v <= r[1]: bad.append('%s/%d %s %.3f not in %s' % (n, s, k, v, r))
        self.assertEqual(bad, [])

    def test_calm_over_a_whole_building(self):
        """what stood out on large roofs, towers, floors and chairs: bands, blotches, streaks. Half or less of what the first pictures had; ten seeds stay a fifth under these"""
        for n, repeat, mark, spread in (('rubble_wall', .07, .18, .35), ('ashlar', .07, .17, .30), ('thatch', .05, .16, .39), ('plaster', .034, .1, .1), ('mud_wet', .055, .17, .25), ('linen', None, None, .1)):
            for (m, s, _), d in R['look'].items():
                if m != n: continue
                self.assertLess(d['spread'], spread, (n, s))
                if repeat: self.assertLess(d['repeat'], repeat, (n, s)); self.assertLess(d['mark'], mark, (n, s))

    def test_plaster_has_no_direction(self):
        """steps along x and along y, a few pixels apart, are as large"""
        im = paint('plaster').image.convert('L'); w, h = im.size; g = im.load(); step = lambda dx, dy: sum(abs(g[x, y] - g[(x + dx) % w, (y + dy) % h]) for x in range(0, w, 2) for y in range(0, h, 2))
        for k in (3, 8): self.assertLess(max(step(k, 0), step(0, k)) / float(min(step(k, 0), step(0, k))), 1.15, k)

    def test_a_check_can_fail(self):
        """a picture whose right half is light has a border and a chequer, and is told so"""
        im = Image.new('RGB', (256, 256), (70, 70, 70)); im.paste((150, 150, 150), (128, 0, 256, 256)); im = im.filter(__import__('PIL.ImageFilter', fromlist=['x']).GaussianBlur(3)); d = mat_checks.measures(im, 64)
        self.assertGreater(d['seam'], 1.3); self.assertGreater(d['repeat'], .2); self.assertGreater(d['mark'], .2)
        turf = mat_ground.with_height('turf').convert('RGB'); self.assertGreater(mat_checks.meets(turf, mat_ground.with_height('snow').convert('RGB')), 1.3)

    def test_same_every_time_and_not_twice(self):
        for n in ('ashlar', 'turf', 'wood_oak'):
            scn_materials._painted.cache_clear(); a = paint(n).image.tobytes(); scn_materials._painted.cache_clear(); self.assertEqual(a, paint(n).image.tobytes()); self.assertNotEqual(a, paint(n, 1).image.tobytes())

    def test_tints(self):
        """a mask is there, covers something, and recolouring moves only what it covers"""
        for n, want in TINTED.items():
            have = tuple(registry.MOTIFS[n]['tint']); self.assertTrue(have, n)
            if want: self.assertEqual(have, want, n)
            slots = {s: {} for s in have}; plain = paint(n, tint=slots); self.assertIsNotNone(plain.mask, n); ch = dict(zip('rgb', plain.mask.split()))
            for i, slot in enumerate(have):
                m = ch['rgb'[i]]; self.assertGreater(ImageStat.Stat(m).mean[0], 5, (n, slot)); d = scenery.resolve(species(n, tint=slots), check=False)[0]; new = scn_materials.picture(d, 'x', tints={slot: '#3a6ea8'}).image
                diff = ImageChops.difference(plain.image.convert('RGB'), new.convert('RGB')).convert('L'); on = ImageStat.Stat(diff, m.point(lambda v: 255 * (v > 200))); off = m.point(lambda v: 255 * (v == 0)); self.assertGreater(on.mean[0] if on.count[0] else 99, 6, (n, slot))
                if ImageStat.Stat(off).sum[0]: self.assertLess(ImageStat.Stat(diff, off).mean[0], 1, (n, slot))

    def test_height(self):
        for n in GROUND + ['rock_face']:
            im = mat_ground.with_height(n); lo, hi = im.getchannel('A').getextrema(); self.assertEqual(im.mode, 'RGBA'); self.assertGreater(hi - lo, 40, n)

    def test_trims(self):
        for n in materials.TRIM:
            B = sorted(materials.bands(n).values()); self.assertEqual((B[0][0], B[-1][1]), (0, 1)); self.assertTrue(all(a[1] == b[0] for a, b in zip(B, B[1:])), n)

    def test_params_do_something(self):
        for n, k, v in (('plaster', 'bare', .4), ('plaster', 'cracks', 1), ('logs', 'chink', 1), ('sheet_metal', 'green', 1), ('cobble', 'buried', .8), ('turf', 'decor', 1), ('iron', 'tarnish', 1), ('lattice', 'star', 0), ('concrete', 'planks', 1), ('concrete', 'holes', 0), ('lap_boards', 'worn', .8), ('smooth_plaster', 'worn', 1), ('clear_glass', 'cols', 2)):
            self.assertIn(k, registry.MOTIFS[n]['params'], n); self.assertNotEqual(paint(n).image.tobytes(), paint(n, params={k: v}).image.tobytes(), (n, k))

    def test_glass_is_seen_through(self):
        """its frame is solid, its panes let more than half through, the sheen too"""
        a = paint('clear_glass').image.getchannel('A'); w, h = a.size; self.assertEqual(a.getpixel((0, h // 2)), 255); self.assertLess(sorted(a.getdata())[w * h // 2], 100); self.assertLess(max(a.crop((8, 8, w - 8, h - 8)).getdata()), 160)

    def test_new_houses_are_calm(self):
        """painted plaster has no blotch, floor strips no knot: half or less of what the old ones have"""
        L = {k[0]: d for k, d in R['look'].items()}; self.assertLess(L['smooth_plaster']['spread'], .5 * L['plaster']['spread']); self.assertLess(L['flush_boards']['spread'], .33 * L['boards']['spread']); self.assertLess(L['concrete']['saturation'], .6 * L['plaster']['saturation'])

    def test_lattice_is_cut(self):
        a = paint('lattice').image.getchannel('A'); self.assertEqual(set(a.getextrema()), {0, 255})

    def test_profiles(self):
        d = mat_checks.HERE; used = {registry.MOTIFS[n]['cls'] for n in OWN}
        for f in os.listdir(d):
            with open(os.path.join(d, f), encoding='utf-8') as h: x = json.load(h)
            self.assertGreater(len(x['about']), 20, f); self.assertTrue(all(len(r) == 2 and r[0] <= r[1] for g in [x['ranges'], *x['motifs'].values()] for r in g.values()), f); self.assertIn(f[:-5], used); self.assertEqual([m for m in x['motifs'] if m not in registry.MOTIFS], [], f)

    def test_checks_run(self):
        """mat.* on a small building; a material stretched is told; a species without materials has nothing to be told"""
        from lowpoly import scn_metrics
        from scn_zoo import ZOO
        wall = lambda **k: dict(species('ashlar', 0, **k), bases={'b': {'pieces': [{'id': 'w', 'shape': 'box', 'material': 'x', 'size_m': [4, 3, .4], 'at': [0, 0, 0]}]}}); ids = ('mat.seam', 'mat.repeat', 'mat.mark', 'mat.levels', 'mat.texel')
        good = scn_metrics.gather(wall(), 1)[0]; self.assertEqual([k for k in ids if not good[k] <= (1.3 if k == 'mat.seam' else 1)], [])
        M, notes, _ = scn_metrics.gather(wall(tile_m=16.0), 1); self.assertGreater(M['mat.texel'], 2); self.assertTrue(any('px a metre' in n for n in notes)); old = scn_metrics.gather(copy.deepcopy(next(iter(ZOO.values()))), 1)[0]; self.assertEqual([old.get(k) for k in ids], [None] * 5)


if __name__ == '__main__': unittest.main()

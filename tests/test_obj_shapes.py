"""The shapes of objects (obj_shapes.py) and the furniture made from them (obj_furniture.py): python -m unittest tests.test_obj_shapes. Standard library only."""
import json, math, os, re, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__)); LIB = os.path.join(HERE, '..', 'lib'); sys.path.insert(0, LIB)
from lowpoly import obj_furniture as fur, obj_shapes as obj, scenery, scn_faults, scn_registry as registry
from lowpoly.fx import _add, _cross, _dot, _len, _sub

MATS = {'w': {'motif': 'plank', 'tile_m': 1.0}, 'c': {'motif': 'plain_weave', 'tile_m': 0.5}}
OWN = sorted(n for n, x in registry.SHAPES.items() if n in ('bent_rod leg turned cushion back_cushion sack cloth plate crate open_box chest_lid panel_box disc stave_round vessel bottle wheel statue_base blade hilt weapon_head book coin_heap chain twist rug robed_figure candle'.split()))


def base(*pieces, nodes=None):
    ps = [dict({'id': 'p%d' % i, 'material': 'w'}, **p) for i, p in enumerate(pieces)]
    return scenery.Species({'scn_version': 1, 'name': 'x', 'kind': 'prop', 'materials': {n: m for n, m in MATS.items() if any(n == v for p in ps for v in p.values())}, 'nodes': nodes or {}, 'bases': {'b': {'pieces': ps}}}).bases['b']


def mesh(**p): return base(p).mesh


def measure(m):
    """(edges with no neighbour, volume of each separate lump, corners whose normal looks into the form)"""
    key = lambda p: tuple(round(x * 2e4) for x in p); E, up, V = {}, {}, {}
    def f(a):
        while up.setdefault(a, a) != a: a = up[a]
        return a
    for t in m.T:
        q = [key(m.P[i]) for i in t]
        for i in range(3): e = (q[i], q[(i + 1) % 3]); E[e] = E.get(e, 0) + 1; up[f(e[0])] = f(e[1])
    bad = 0
    for t in m.T:
        a, b, c = (m.P[i] for i in t); g = f(key(a)); V[g] = V.get(g, 0) + _dot(a, _cross(b, c)) / 6; n = _cross(_sub(b, a), _sub(c, a)); bad += sum(_dot(m.N[i], n) < 0 for i in t)
    return sum(abs(E[e] - E.get(e[::-1], 0)) for e in E), list(V.values()), bad


ROWS = [{'kind': 'drawer', 'cols': 2, 'nodes': ['a', 'b']}, {'kind': 'door', 'h': 2, 'cols': 2, 'nodes': ['c', 'd']}, {'kind': 'open'}, {'kind': 'panel'}]
CLOSED = [dict(shape='bent_rod', points=[[0, 0, 0], [0, .5, 0], [.5, .5, .1]], section=s, cap=c, cap_foot=c) for s in ('round', 'square', 'soft') for c in ('flat', 'round')] + [dict(shape='bent_rod', points=[[-.3, 0, -.3], [.3, 0, -.3], [.3, 0, .3], [-.3, 0, .3]], closed=True)] \
    + [dict(shape='leg', form=f, section=s, top=True) for f in ('raked', 'sabre', 'cabriole', 'post') for s in ('round', 'square')] + [dict(shape='turned', turns=[['bun', 1, 1], ['taper', 3, .5, .7], ['vase', 2, 1], ['ring', .3, .8]])] \
    + [dict(shape='cushion', seam=s, panel=p, bulge_m=b) for s in ('none', 'line') for p in ([1, 1], [2, 2], [3, 2]) for b in (0, .012)] + [dict(shape='back_cushion', wrap_deg=w, arch_m=a) for w in (0, 30, 150) for a in (0, .05)] \
    + [dict(shape='sack', form=f) for f in ('stand', 'open', 'lie')] + [dict(shape='plate', outline=o, bevel_m=b, lie=l) for o in list(obj.OUTLINES) + ['round', 'jagged'] for b, l in ((0, True), (.01, False))] + [dict(shape='crate', batten_m=0), dict(shape='open_box'), dict(shape='open_box', flare=1.2)] \
    + [dict(shape='chest_lid', form=f) for f in ('vault', 'flat', 'gable')] + [dict(shape='disc')] + [dict(shape='stave_round', **k) for k in ({}, {'open': True}, {'open': True, 'belly': 1}, {'hoops': [.1, .3, .7, .9]}, {'hoops': []})] + [dict(shape='vessel', form=f) for f in obj.VESSELS] + [dict(shape='bottle', form=f) for f in obj.BOTTLES] \
    + [dict(shape='wheel', spokes=0), dict(shape='statue_base', bottom=True), dict(shape='statue_base', form='round', steps=0, bottom=True)] + [dict(shape='blade', form=f) for f in ('straight', 'leaf', 'taper', 'sabre', 'spear', 'broken')] + [dict(shape='weapon_head', form=f) for f in ('hammer', 'pick')] + [dict(shape='chain'), dict(shape='chain', link='ring', sag_m=.2, points=[[0, 0, 0], [1, 0, 0]])]
OPEN = [dict(shape='cushion', seam='piping', piping='c', buttons=[3, 2]), dict(shape='cushion', bottom=False), dict(shape='sack', form='full'), dict(shape='cloth'), dict(shape='cloth', form='round'), dict(shape='cloth', drop_m=[.3, .3, 0, .3])] + [dict(shape='cloth', form='hang', hem=h) for h in ('straight', 'point', 'swallow', 'torn')] \
    + [dict(shape='plate', outline='shield', bow_m=.08, boss_m=.14), dict(shape='crate', posts=True, brace=True), dict(shape='open_box', straps=[.2, .8], plinth_m=.06, fill='c'), dict(shape='chest_lid', straps=[.2, .8], lock='c'), dict(shape='panel_box', rows=[{'kind': 'drawer', 'cols': 2}, {'kind': 'door', 'cols': 2}], face='framed', pull='bar', size_m=[1, .8, .4]),
       dict(shape='bottle', liquid='c', cork='c'), dict(shape='wheel'), dict(shape='statue_base', plaque='c'), dict(shape='book'), dict(shape='book', open=True), dict(shape='coin_heap'), dict(shape='leg', tip_m=.05, tip='c'), dict(shape='candle', flame='c'), dict(shape='twist')] + [dict(shape='rug', form=f) for f in ('rect', 'round', 'skin')] + [dict(shape='robed_figure', holds=h, head=d, arm=a) for h, d, a in (('sword', 'hood', 'both'), ('staff', 'bare', 'both'), ('bowl', 'crown', 'both'), ('none', 'none', 'one'))] + [dict(shape='hilt', guard=g, pommel=p) for g, p in (('bar', 'ball'), ('down', 'disc'), ('up', 'wedge'), ('disc', 'none'), ('none', 'ball'))] + [dict(shape='weapon_head', form=f) for f in ('axe', 'double_axe', 'mace')]


class Shapes(unittest.TestCase):
    def test_every_shape_is_tried(self): self.assertEqual(sorted({p['shape'] for p in CLOSED + OPEN}), OWN)

    def test_closed_forms_are_closed_and_face_out(self):
        for p in CLOSED:
            with self.subTest(p):
                gap, vol, bad = measure(mesh(**p)); self.assertEqual(gap, 0); self.assertGreater(min(vol), 0)
                if p.get('seam') != 'line' and not (p['shape'] == 'back_cushion'): self.assertEqual(bad, 0)              # the seam's strip looks down on purpose

    def test_the_others_build_and_face_out(self):
        for p in OPEN:
            with self.subTest(p):
                m = mesh(**p); self.assertGreater(len(m.T), 9); bad = measure(m)[2]
                if p['shape'] != 'cushion': self.assertEqual(bad, 0)
                for t in m.T: self.assertGreater(_len(_cross(_sub(m.P[t[1]], m.P[t[0]]), _sub(m.P[t[2]], m.P[t[0]]))), 1e-10)

    def test_same_seed_same_piece(self):
        for p in (dict(shape='coin_heap'), dict(shape='sack'), dict(shape='cloth')): a, b = mesh(**p), mesh(**p); self.assertEqual((a.P, a.UV, a.T), (b.P, b.UV, b.T))

    def test_costs(self):
        """what the docs promise: a change that doubles a part is noticed here"""
        for most, p in ((130, dict(shape='cushion')), (80, dict(shape='cushion', panel=[1, 1], seam='none')), (150, dict(shape='back_cushion', wrap_deg=26)), (220, dict(shape='stave_round')), (80, dict(shape='crate')), (20, dict(shape='leg')), (12, dict(shape='crate', batten_m=0)), (140, dict(shape='bottle', liquid='c', cork='c')), (410, dict(shape='coin_heap')), (24, dict(shape='blade')), (90, dict(shape='hilt')), (40, dict(shape='book')), (220, dict(shape='stave_round', hoops=[.12, .30, .70, .88])), (60, dict(shape='candle', flame='c')), (520, dict(shape='robed_figure'))):
            with self.subTest(p): self.assertLessEqual(len(mesh(**p).T), most)

    def test_faults(self):
        for says, p in (('points', dict(shape='bent_rod', points=[[0, 0, 0]])), ('points', dict(shape='bent_rod', points=[[0, 0, 0], [0, 1]])), ('turns', dict(shape='turned', turns=[['blob', 1]])), ('under 3 cm', dict(shape='cushion', size_m=[.5, .02, .5])), ('buttons', dict(shape='cushion', buttons=[9, 1])), ('drop_m', dict(shape='cloth', drop_m=[1, 2])),
                        ('hoops', dict(shape='stave_round', hoops=[.5, .52])), ('rows', dict(shape='panel_box', rows=[{'kind': 'hatch'}])), ('no room', dict(shape='panel_box', size_m=[.2, .5, .3], rows=[{'cols': 6}])), ('rim_m', dict(shape='wheel', rim_m=.5)), ('straps', dict(shape='open_box', straps=[2])), ('bevel_m', dict(shape='plate', bevel_m=.2))):
            with self.subTest(p):
                with self.assertRaises(scenery.ScnError) as e: base(p)
                self.assertIn(says, str(e.exception))

    def test_a_notched_board_is_cut_right(self):
        for o, P in obj.OUTLINES.items():
            area = abs(sum(P[i - 1][0] * p[1] - p[0] * P[i - 1][1] for i, p in enumerate(P))) / 2; got = sum(abs((P[j][0] - P[i][0]) * (P[k][1] - P[i][1]) - (P[j][1] - P[i][1]) * (P[k][0] - P[i][0])) / 2 for i, j, k in obj._ears(P)); self.assertAlmostEqual(area, got, 9, o)

    def test_a_bend_keeps_its_thickness(self):
        b = base(dict(shape='bent_rod', points=[[0, 0, 0], [0, .5, 0], [.5, .5, 0]], size_m=[.04, .04], bend_m=.12, bend_rings=4)); line = b.lines['p0']
        for p in b.mesh.P: self.assertLess(abs(min(math.dist(p, line.at(i / 60.0)[0]) for i in range(61)) - .02), .004)

    def test_the_grain_runs_along_a_leg(self):
        m = mesh(shape='bent_rod', points=[[0, 0, 0], [0, .7, 0]], cap='none', cap_foot='none'); i = 1; span = lambda k: max(u[k] for u in m.UV) - min(u[k] for u in m.UV); self.assertGreater(span(i), 3 * span(1 - i))

    def test_drawers_and_doors_open_and_close(self):
        q = dict(shape='panel_box', id='case', rows=ROWS, size_m=[1, 1, .4]); N = obj.panel_nodes(q); self.assertEqual(sorted(N), ['a', 'b', 'c', 'd']); sp = scenery.Species({'scn_version': 1, 'name': 'x', 'kind': 'furniture', 'materials': {'w': MATS['w']}, 'nodes': N, 'bases': {'b': {'pieces': [dict(q, material='w')]}}}); i = scenery.assemble(sp, 0)
        z = lambda st: max(p[2] for p in i.mesh(state=st)['P']); shut = z({}); self.assertGreater(z({'a': 'open'}), shut + .2); self.assertGreater(z({'c': 'open'}), shut + .3)

    def test_an_open_lid_clears_the_box(self):
        lid = {'move': 'turn', 'pivot': [0, .4, -.3], 'axis': [1, 0, 0], 'range': [-105, 0]}; b = [dict(id='body', shape='open_box', size_m=[.95, .4, .56]), dict(id='lid', shape='chest_lid', size_m=[.99, .2, .6], at=[0, .4, 0], node='lid')]
        sp = scenery.Species({'scn_version': 1, 'name': 'x', 'kind': 'prop', 'materials': {'w': MATS['w']}, 'nodes': {'lid': lid}, 'bases': {'b': {'pieces': [dict(p, material='w') for p in b]}}}); m = scenery.assemble(sp, 0).mesh(state={'lid': 'open'}); body = len(sp.bases['b'].meshes['body'].P)
        for p in m['P'][body:]: self.assertFalse(p[1] < .37 and p[2] > -.26, p)

    def test_seats_and_marks(self):
        b = base(dict(shape='cushion', seat=True, size_m=[.5, .1, .5]), dict(shape='plate', lie=True, seats=3, size_m=[1.8, .35], at=[0, .4, 1])); S = [s for s in b.sockets if s.group == 'seat']; self.assertEqual(len(S), 4); self.assertEqual({m['name'] for m in base(dict(shape='blade'), dict(shape='hilt'), dict(shape='vessel', light=True)).marks}, {'blade_start', 'tip', 'grip', 'light'})


class Furniture(unittest.TestCase):
    STYLES = fur.styles()

    def test_things_that_are_not_furniture(self):
        """every form of every one, in one style that has wood and one that has stone instead: whole, on the ground (or hung), of no more materials than its kind may have"""
        for st in ('fantasy_tavern', 'dwarven'):
            for t in fur.KIND:
                for f in fur.FORMS.get(t, (None,)):
                    with self.subTest((st, t, f)):
                        d = fur.furnish(dict({'furnish': t, 'style': st}, **({'form': f} if f else {}))); json.dumps(d); sp = scenery.Species(d); i = scenery.assemble(sp, 0); y = [p[1] for p in i.mesh()['P']]; self.assertEqual(scenery.floating(i), []); self.assertLessEqual(len(sp.mats), 3); self.assertEqual(d['kind'], fur.KIND[t][0])
                        if t == 'banner' and f != 'pole' or t == 'sign' and f == 'hang': self.assertLess(min(y), -.3)
                        else: self.assertAlmostEqual(min(y), 0, delta=.003)

    def test_a_set_matches(self):
        for name in fur.SETS:
            with self.subTest(name): L = fur.furnish_all({'furnish': 'set', 'set': name, 'style': 'mission_oak', 'seed': 3}); self.assertEqual(len(L), len(fur.SETS[name])); self.assertEqual(len({d['name'] for d in L}), len(L)); self.assertEqual({d['furnish']['style'] for d in L}, {'mission_oak'}); [scenery.Species(d) for d in L]
        L = fur.furnish_all({'furnish': 'set', 'pieces': ['armchair', {'furnish': 'couch', 'colour': '#808080'}, 'armchair'], 'style': 'nordic pale', 'colour': '#5a7a8a', 'seats': 2}); self.assertEqual([d['furnish']['furnish'] for d in L], ['lounge_chair', 'sofa', 'lounge_chair']); self.assertEqual([d['materials']['fabric']['tint']['fabric'] for d in L], ['#5a7a8a', '#808080', '#5a7a8a']); self.assertEqual(len({d['name'] for d in L}), 3)
        for r, says in (({'furnish': 'set', 'set': 'garage'}, 'garage'), ({'furnish': 'set', 'pieces': ['sofa'], 'hoops': 3}, 'hoops')):
            with self.assertRaisesRegex(ValueError, says): fur.furnish_all(r)

    def test_the_index_of_styles_is_honest(self):
        P = fur.presets(); ids = [r['id'] for r in P['styles']]; self.assertEqual(len(ids), len(set(ids))); self.assertGreaterEqual(sum(r['status'] == 'built' for r in P['styles']), 14); self.assertEqual({r['status'] for r in P['styles']}, {'built', 'roughly', 'not_yet'}); self.assertLessEqual(set(P['words'].values()), set(ids))
        for r in P['styles']:
            with self.subTest(r['id']):
                if r['status'] == 'not_yet':
                    with self.assertRaisesRegex(ValueError, 'not built yet'): fur.load(r['id'])
                else:
                    self.assertIn(r['style'], fur.styles()); st = fur.load(r['id']); self.assertEqual(st.get('status'), 'roughly' if r['status'] == 'roughly' else None)
                    for t in ('dining_chair', 'cabinet', 'bed', 'rug') if st.get('status') else (): d = fur.furnish({'furnish': t, 'style': r['id']}); self.assertEqual(d['furnish']['status'], 'roughly'); self.assertEqual(scenery.floating(scenery.assemble(scenery.Species(d), 0)), [])
        for said, means in (('Danish Modern', 'nordic_teak'), ('modern', 'larkwood'), ('goblin', 'goblin'), ('medieval tavern', 'tavern_1300')): self.assertEqual(fur.resolve(said)[1], means)

    def test_a_guest_stays_a_guest(self):
        ok = lambda take, guest='fantasy_tavern', host='nordic_pale': fur.furnish({'furnish': 'lounge_chair', 'style': host, 'guest': {'style': guest, 'take': take}})
        self.assertEqual(ok(['colours', 'fabrics'])['name'], 'nordic_pale-lounge-chair')
        for says, a in (('at most two', (['woods', 'fabrics', 'back'],)), ('leg carries', (['leg'],)), ('sits', (['back'], 'moroccan_house'))):
            with self.subTest(says):
                with self.assertRaisesRegex(ValueError, says): ok(*a)
        ok(['fabrics', 'colours'], 'moroccan_house')                                 # cloth may come from a house that sits on the floor; shapes may not

    def test_what_opens_is_named(self):
        for t, st in (('cabinet', 'mission_oak'), ('desk', 'ming_scholar'), ('chest', 'fantasy_tavern')): N = fur.furnish({'furnish': t, 'style': st})['nodes']; self.assertTrue(N and all(re.fullmatch(r'(drawer|door|lid)(_\d+)?', n) for n in N), N)

    def test_carved_and_very_small_things_have_classes_of_their_own(self):
        """an ornate style and a flask are measured by their own rows, and keep to them; a plain style stays in the plain row"""
        from lowpoly import scn_metrics
        self.assertEqual(fur.furnish({'furnish': 'stool', 'style': 'larkwood', 'seed': 1})['class'], 'stool'); self.assertEqual(fur.furnish({'furnish': 'potion', 'style': 'larkwood', 'seed': 1})['class'], 'flask')
        for st in ('grand_baroque', 'elven', 'goblin'):
            for t in ('lounge_chair', 'sofa', 'dining_chair', 'stool', 'bench', 'side_table', 'dining_table', 'bed', 'shelf', 'cabinet'):
                d = fur.furnish({'furnish': t, 'style': st, 'seed': 1}); lo, hi = scn_metrics.limits('furniture', d['class'])['triangles']; n = len(scenery.assemble(d).whole()['T'])
                with self.subTest((st, t)): self.assertTrue(d['class'].startswith('ornate_')); self.assertTrue(lo <= n <= hi, (n, lo, hi))
        for f in ('round', 'cone', 'pear'): d = fur.furnish({'furnish': 'potion', 'style': 'larkwood', 'seed': 1, 'form': f}); lo, hi = scn_metrics.limits('item', 'flask')['triangles']; n = len(scenery.assemble(d).whole()['T']); self.assertTrue(lo <= n <= hi, (f, n))

    def test_every_type_in_every_style(self):
        for st in self.STYLES:
            for t in [t for t in fur.TYPES if t not in fur.KIND]:
                with self.subTest((st, t)):
                    d = fur.furnish({'furnish': t, 'style': st}); json.dumps(d); sp = scenery.Species(d); i = scenery.assemble(sp, 0); m = i.mesh(); self.assertLessEqual(len(sp.mats), 3); self.assertAlmostEqual(min(p[1] for p in m['P']), 0, delta=.006); self.assertEqual(scenery.floating(i), [])
                    c = d.get('class')
                    if c in ('chair', 'lounge', 'sofa', 'stool', 'bench', 'table', 'bed'): self.assertEqual([x for x in scn_faults.fit(c, scn_faults.sit(i, c)) if x[0] > 1], [])
                    if t in fur.SEATING: self.assertEqual(sum(s.group == 'seat' for s in sp.bases['main'].sockets), fur.load(st).get('types', {}).get(t, {}).get('seats', fur.TYPES[t]['seats']))

    def test_every_part_goes_with_every_other(self):
        A, B, C = (list(fur.PARTS[f]) + ['none'] * (f != 'seat') for f in ('arm', 'back', 'seat'))                # every arm with every back, and each of those with a third of the seats, so that every two have met
        for i, arm in enumerate(A):
            for j, back in enumerate(B):
                for k, seat in enumerate(C):
                    if (i + j + k) % 3: continue
                    with self.subTest((arm, back, seat)): scenery.Species(fur.furnish({'furnish': 'lounge_chair', 'parts': {'arm': arm, 'back': back, 'seat': seat}}))
        for leg in fur.PARTS['leg']:
            for t in ('side_table', 'stool'):
                for top in fur.PARTS['top']: scenery.Species(fur.furnish({'furnish': t, 'style': 'alehouse', 'parts': {'leg': leg, 'top': top}}))

    def test_a_guest_lends_the_part_it_uses_for_that_type(self):
        g = {'style': 'mission_oak', 'take': ['back', 'woods']}; ids = lambda t: {p['id'] for p in fur.furnish({'furnish': t, 'style': 'larkwood', 'guest': g})['bases']['main']['pieces']}
        self.assertIn('post_rear_left', ids('dining_chair')); self.assertFalse([i for i in ids('stool') if i.startswith(('back', 'slat', 'post_rear'))])

    def test_rails_reach_legs_that_lean(self):
        for t in ('stool', 'bench', 'side_table', 'dining_chair'):
            for s in ('box', 'beam'):
                with self.subTest((t, s)): self.assertEqual(scenery.floating(scenery.assemble(scenery.Species(fur.furnish({'furnish': t, 'style': 'tavern_1300', 'parts': {'stretcher': s}})), 0)), [])

    def test_more_seats_are_more_cushions_never_wider_ones(self):
        size = set()
        for n in (1, 2, 3, 4):
            P = fur.furnish({'furnish': 'sofa', 'seats': n})['bases']['main']['pieces']; C = [p for p in P if p['shape'] == 'cushion']; self.assertEqual(len(C), n); self.assertEqual(sum(p['shape'] == 'back_cushion' for p in P), n); size |= {tuple(p['size_m']) for p in C}
            X = sorted(p['at'][0] for p in C); self.assertTrue(all(abs(b - a - fur.TYPES['sofa']['seat_w_m']) < 1e-6 for a, b in zip(X, X[1:])))
        self.assertEqual(len(size), 1)

    def test_the_cloth_is_as_fine_on_every_size(self):
        def fine(n):
            i = scenery.assemble(scenery.Species(fur.furnish({'furnish': 'sofa', 'seats': n})), 0); m = i.sp.bases['main'].meshes['cushion_1']; a = u = 0
            for t in m.T: P, Q = [m.P[j] for j in t], [m.UV[j] for j in t]; a += _len(_cross(_sub(P[1], P[0]), _sub(P[2], P[0]))); u += abs((Q[1][0] - Q[0][0]) * (Q[2][1] - Q[0][1]) - (Q[1][1] - Q[0][1]) * (Q[2][0] - Q[0][0]))
            return u / a
        self.assertAlmostEqual(fine(1) / fine(3), 1, delta=.06)

    def test_the_request_is_heard(self):
        d = fur.furnish({'furnish': 'sofa', 'fabric': 'velvet', 'colour': '#123456', 'wood': 'oak', 'wear': .6}); self.assertEqual(fur.furnish({'furnish': 'sofa', 'fabric': 'velvet', 'colour': '#123456'})['materials']['fabric']['tint'], {'fabric': '#123456'}); a, b = (sum(int(c[i:i + 2], 16) for i in (1, 3, 5)) for c in ('#123456', d['materials']['fabric']['tint']['fabric'])); self.assertGreater(b, a); self.assertEqual((d['materials']['fabric']['motif'], d['materials']['wood']['motif'], d['materials']['wood']['params']['worn']), ('velvet', 'wood_oak', .6))
        g = fur.furnish({'furnish': 'lounge_chair', 'guest': {'style': 'alehouse', 'take': ['woods', 'back']}}); self.assertEqual(g['materials']['wood']['motif'], 'wood_oak'); self.assertTrue(any(p['id'].startswith(('slat', 'post_rear')) for p in g['bases']['main']['pieces'])); self.assertEqual(d, fur.furnish(d['furnish']))

    def test_what_nobody_can_sit_on_is_refused(self):
        for says, r in (('seat_h_m', {'furnish': 'sofa', 'seat_h_m': .8}), ('lean_deg', {'furnish': 'lounge_chair', 'lean_deg': 60}), ('height_m', {'furnish': 'dining_table', 'height_m': 2}), ('seat_w_m', {'furnish': 'sofa', 'seat_w_m': 1.4}), ('furnish', {'furnish': 'throne'}), ('parts.leg', {'furnish': 'stool', 'parts': {'leg': 'wheel'}}), ('fabric', {'furnish': 'sofa', 'fabric': 'silk'}), ('style', {'furnish': 'sofa', 'style': 'nope'}), ('colr', {'furnish': 'sofa', 'colr': 'ink'})):
            with self.subTest(r):
                with self.assertRaises(ValueError) as e: fur.furnish(r)
                self.assertIn(says, str(e.exception))


class Clean(unittest.TestCase):
    def test_no_paths_or_addresses(self):
        for p in [obj.__file__, fur.__file__, fur.obj_parts.__file__, fur.obj_props.__file__] + [os.path.join(fur.STYLES, f) for f in os.listdir(fur.STYLES)]:
            t = open(p, encoding='utf-8').read(); self.assertIsNone(re.search(r'[A-Z]:[\\/]|https?:|/Users/', t), p); self.assertTrue(all(ord(c) < 128 for c in t), p)


if __name__ == '__main__': unittest.main()

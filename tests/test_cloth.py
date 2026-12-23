"""Painted cloth and skin (lib/lowpoly/cloth.py): folds lie where they are put, edges cast the way they should, pale cloth keeps room for
its folds, shade keeps a colour, and the way up follows a posed limb. Standard library only."""
import base64, math, os, struct, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'lib'))
from lowpoly import cloth  # noqa: E402

FRONT, UP = (0.0, 0.0, 1.0), (0.0, 1.0, 0.0)


def flat(a, b): return (a, b, 0.0), FRONT


class Folds(unittest.TestCase):
    def test_a_fold_is_a_ridge_with_valleys(self):
        f = [cloth.drag(flat, .1, .3, .1, .1, .01, .006, spread=1.0)]
        crest, valley, away = (cloth.height(f, (.1 + d, .2, 0.0)) for d in (0, .015, .08))
        self.assertGreater(crest, .004); self.assertLess(valley, 0); self.assertAlmostEqual(away, 0, places=4)

    def test_under_puts_the_deeper_valley_on_one_side(self):
        f = [cloth.drag(flat, .1, .3, .1, .1, .01, .006, spread=1.0, under=1)]; g = [cloth.drag(flat, .1, .3, .1, .1, .01, .006, spread=1.0, under=-1)]
        l, r = (.1 - .0145, .2, 0.0), (.1 + .0145, .2, 0.0)
        self.assertLess((cloth.height(f, l) - cloth.height(f, r)) * (cloth.height(g, l) - cloth.height(g, r)), 0)

    def test_a_path_that_leaves_the_body_is_cut(self):
        gap = lambda a, b: None if b > .2 else flat(a, b)
        self.assertLessEqual(max(p[1] for p in cloth.along(gap, [(.1, .02 * k) for k in range(14)], .01, .006).p), .2001)
        jump = lambda a, b: ((a, b, 0.0 if b < .2 else .5), FRONT)                       # the ray meets another part of the body
        self.assertLess(max(p[2] for p in cloth.along(jump, [(.1, .02 * k) for k in range(14)], .01, .006).p), .01)
        self.assertEqual(cloth.along(lambda a, b: None, [(0, 0), (0, 1)], .01, .006).h, 0)

    def test_relief_is_only_the_difference_from_the_bare_mesh(self):
        for n in (FRONT, UP, (.6, .8, 0.0)): self.assertAlmostEqual(cloth.relief(lambda p: 0.0, (0, 0, 0), n, UP, 'wool')[0], 1.0, places=6)

    def test_relief_is_lit_above_and_dark_below(self):
        f = [cloth.drag(flat, .0, .2, .2, .2, .010, .006, spread=1.0)]; v = lambda y: cloth.relief(lambda p: cloth.height(f, p), (.1, y, 0.0), FRONT, UP, 'linen')[0]
        self.assertGreater(v(.206), v(.194) + .1)


class Edges(unittest.TestCase):
    def test_every_material_has_a_lip_and_a_shadow(self):
        for name in cloth.MATERIALS:
            cover, on, _ = cloth.edge(.0005, name, 1); self.assertEqual(cover, 1.0)
            out, _, near = cloth.edge(-.001, name, 1); self.assertEqual(out, 0.0)
            self.assertLess(near, .65, name); self.assertGreater(cloth.edge(-.08, name, 1)[2], .98, name)

    def test_a_hem_casts_more_than_a_top_edge(self): self.assertLess(cloth.edge(-.002, 'wool', 1)[2], cloth.edge(-.002, 'wool', -1)[2])


class Colour(unittest.TestCase):
    def test_pale_cloth_keeps_room_for_its_folds(self):
        for name in cloth.MATERIALS:
            if name != 'metal': self.assertLess(max(cloth.paint((.95, .95, .92), 1.4, name)), .80, name)

    def test_shade_is_warm_and_never_black(self):
        lit, dark = cloth.skin((.62, .43, .33), 1.0), cloth.skin((.62, .43, .33), .5)
        self.assertGreater(dark[0] / dark[2], lit[0] / lit[2]); self.assertGreater(min(cloth.paint((.3, .2, .13), .34, 'leather')), .02)

    def test_grain_stays_round_one(self):
        for name in cloth.MATERIALS:
            v = [cloth.grain(name, .0031 * i, .0047 * j) for i in range(30) for j in range(30)]; self.assertAlmostEqual(sum(v) / len(v), 1, delta=.04, msg=name); self.assertGreater(min(v), .5, name)


class Up(unittest.TestCase):
    def asset(self, q):
        """two joints, the second 1 m up the first and turned by q half way through the clip"""
        k = [0, 0, 2, 0, 0.0, 0, 0, 0, 1, 1.0, *q]
        return dict(bones=['a', 'b'], parent=[-1, 0], rest=[0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 1, 0, 1, 0], inv=[0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 1, 0, -1, 0], anims={'c': {'k': base64.b64encode(struct.pack('<%df' % len(k), *k)).decode()}})

    def test_the_way_up_follows_a_turned_limb(self):
        A = self.asset((0, 0, math.sin(math.pi / 4), math.cos(math.pi / 4))); M = [cloth.bone_matrices(A, 'c', t) for t in (0.0, 1.0)]           # a quarter turn round z
        top = [sum(M[1][1][i][j] * (0, 1, 0, 1)[j] for j in range(4)) for i in range(3)]; self.assertAlmostEqual(math.dist(top, (0, 1, 0)), 0, places=5)     # turned about its own joint
        still, turned = (cloth.up_in_motion([(1, 0, 0, 0)], [(1, 0, 0, 0)], [(1, m)])[0] for m in M); self.assertAlmostEqual(math.dist(still, UP), 0, places=5); self.assertAlmostEqual(math.dist(turned, (1, 0, 0)), 0, places=5)
        self.assertAlmostEqual(math.hypot(*cloth.up_in_motion([(1, 0, 0, 0)], [(1, 0, 0, 0)], [(1, M[0]), (1, M[1])])[0]), math.sqrt(.5), places=5)      # over both frames: shorter, so weaker light


class Arrays(unittest.TestCase):
    def test_arrays_and_floats_agree(self):
        try: import numpy as np
        except ImportError: self.skipTest('numpy is not installed')
        f = [cloth.drag(flat, .0, .2, .2, .15, .010, .006, under=1)]; X, Y = np.linspace(.02, .18, 9), np.linspace(.15, .21, 9); Z = X * 0; one = X * 0 + 1
        v, h = cloth.relief(lambda p: cloth.height(f, p), (X, Y, Z), (Z, Z, one), (Z, one, Z), 'linen'); g = cloth.grain('wool', X, Y); e = cloth.edge(Y - .18, 'hide', 1, .01)
        for i in range(9):
            a, b = cloth.relief(lambda p: cloth.height(f, p), (X[i], Y[i], 0.0), FRONT, UP, 'linen'); self.assertAlmostEqual(a, v[i], places=9); self.assertAlmostEqual(b, h[i], places=9)
            self.assertAlmostEqual(cloth.grain('wool', float(X[i]), float(Y[i])), g[i], places=9)
            for p, q in zip(cloth.edge(float(Y[i]) - .18, 'hide', 1, .01), e): self.assertAlmostEqual(p, q[i], places=9)


if __name__ == '__main__': unittest.main()

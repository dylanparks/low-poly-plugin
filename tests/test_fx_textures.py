"""The generated effect sprites: each meets its targets, repeats without a seam where it says so, and shows no square edge."""
import os, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'lib'))
from lowpoly import fx, fx_textures as T  # noqa: E402
try: from PIL import Image
except ImportError: Image = None


@unittest.skipUnless(Image, 'needs Pillow')
class Sprites(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.im = {i: T.make(i) for i in T.SPRITES}

    def border(self, im, u=True, v=True):
        w, h = im.size; A = im.split()[3]; b = ([(0, 0, w, 1), (0, h - 1, w, h)] if v else []) + ([(0, 0, 1, h), (w - 1, 0, w, h)] if u else []); return max(max(A.crop(x).tobytes()) for x in b)

    def test_targets(self):
        """the module's own check, on the sprites as shipped (seed 0)"""
        rows = T.check(); self.assertEqual([r for r in rows if not r[5]], []); self.assertEqual({r[0] for r in rows}, set(T.SPRITES))

    def test_the_check_sees_a_bad_sprite(self):
        with tempfile.TemporaryDirectory() as d:
            Image.new('RGBA', (128, 128), (255, 255, 255, 255)).save(os.path.join(d, 'glow.png')); Image.new('RGBA', (64, 64), (200, 90, 0, 90)).save(os.path.join(d, 'smoke.png'))
            bad = {(r[0], r[1]) for r in T.check(d, ['glow', 'smoke', 'dot']) if not r[5]}
        self.assertTrue({('glow', 'edge'), ('glow', 'soft'), ('smoke', 'edge'), ('smoke', 'grey')} <= bad, bad); self.assertFalse(any(i == 'dot' for i, _ in bad))

    def test_form(self):
        self.assertEqual(set(T.MAKE), set(T.SPRITES))
        for i, s in T.SPRITES.items():
            im = self.im[i]; size = s['size'] if isinstance(s['size'], list) else [s['size']] * 2; self.assertEqual((im.mode, list(im.size)), ('RGBA', size), i); self.assertTrue(all(n & (n - 1) == 0 for n in size), i)
            self.assertLessEqual(max(size), 256 if s.get('big') or s.get('flipbook') else 128, i); R, G, B, A = im.split(); self.assertTrue(R.tobytes() == G.tobytes() == B.tobytes(), i)
            if s['class'] == 'energy': self.assertEqual(R.tobytes(), A.tobytes(), i)
            if s['class'] == 'flame': self.assertTrue(all(a <= b for a, b in zip(R.tobytes(), A.tobytes())), i)
        self.assertLess(sum(im.width * im.height for im in self.im.values()), 800 * 1024)           # texels: the whole set in one channel

    def test_no_square_edge_whatever_the_seed(self):
        for i, s in T.SPRITES.items():
            for seed in (0, 1, 2):
                im = self.im[i] if seed == 0 else T.make(i, seed=seed); c = s['class']
                if c in ('energy', 'flame'): self.assertEqual(self.border(im), 0, (i, seed))
                elif c == 'matter' and not s.get('hard'): self.assertLessEqual(self.border(im), 13, (i, seed))
        for i in ('beam', 'band', 'bolt', 'trail'): self.assertLessEqual(self.border(self.im[i], u=False), 9, i)

    def test_frames(self):
        """every frame fades inside its own cell; the loop closes: the last frame is as near the first as neighbours are"""
        im = self.im['flame_sheet']; f = T.SPRITES['flame_sheet']['flipbook']; w, h = im.width // f['cols'], im.height // f['rows']; self.assertEqual(f['frames'], f['cols'] * f['rows'])
        fr = [im.crop((k % f['cols'] * w, k // f['cols'] * h, (k % f['cols'] + 1) * w, (k // f['cols'] + 1) * h)) for k in range(f['frames'])]
        for k, x in enumerate(fr): self.assertEqual(self.border(x), 0, k)
        gap = [sum(abs(a - b) for a, b in zip(fr[k].split()[3].tobytes(), fr[(k + 1) % len(fr)].split()[3].tobytes())) for k in range(len(fr))]; self.assertGreater(min(gap), 0); self.assertLess(gap[-1], 1.5 * max(gap[:-1]))

    def test_seeds_and_sizes(self):
        a = T.make('smoke'); self.assertEqual(a.tobytes(), T.make('smoke').tobytes()); self.assertNotEqual(a.tobytes(), T.make('smoke', seed=1).tobytes()); self.assertNotEqual(a.tobytes(), T.make('smoke_2').tobytes())
        big = T.make('smoke', 128); self.assertEqual(big.size, (128, 128)); near = big.resize((64, 64), Image.BOX).split()[3].tobytes()                    # the same drawing at another size
        self.assertLess(sum(abs(p - q) for p, q in zip(near, a.split()[3].tobytes())) / 4096.0, 9); self.assertRaises(KeyError, T.make, 'no_such')

    def test_profiles_use_known_sprites(self):
        d = os.path.join(HERE, '..', 'lib', 'lowpoly', 'profiles', 'fx'); kinds = [n for n in os.listdir(d) if n.startswith('layer-')]; self.assertGreater(len(kinds), 10)
        for n in kinds: t = fx.load(os.path.join(d, n))['set'].get('texture'); self.assertTrue(t is None or t in T.SPRITES, (n, t))

    def test_cli(self):
        lp = lambda *a: subprocess.run([sys.executable, '-I', os.path.join(HERE, '..', 'lib', 'lowpoly', 'cli.py'), 'fx-textures'] + list(a), capture_output=True, text=True, encoding='utf-8')
        with tempfile.TemporaryDirectory() as d:
            r = lp(d, '--check'); self.assertEqual(r.returncode, 0, r.stdout + r.stderr); self.assertIn(' 0 missed', r.stdout); self.assertEqual(sorted(os.listdir(d)), sorted(i + '.png' for i in T.SPRITES))
            Image.new('RGBA', (64, 64), (255, 255, 255, 255)).save(os.path.join(d, 'dot.png')); r = lp(d, '--check'); self.assertEqual(r.returncode, 1); self.assertIn('MISS', r.stdout)      # a file that is there is judged, not rewritten
        self.assertEqual(lp().returncode, 2)


if __name__ == '__main__': unittest.main()

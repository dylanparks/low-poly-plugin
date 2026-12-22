"""lp foot-slide against a gait whose ground speed is known: python3 -m unittest discover -s tests (from the plugin's folder)."""
import os, subprocess, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'lib'))
import box_quadruped as bq  # noqa: E402
CLI = os.path.join(HERE, '..', 'lib', 'lowpoly', 'cli.py')
SWEEP, DUTY, CYCLE = 0.4, 0.5, 1.0                       # 0.8 m/s


def gait(uneven=0.0):
    """each foot swept back SWEEP over DUTY of the cycle, then lifted forward; `uneven` adds a skid to the left hind foot"""
    def at(u):
        d = {}
        for name, ph in (('foot_l', 0), ('foot_r', 0.5), ('paw_l', 0.5), ('paw_r', 0)):
            q = (u - ph) % 1.0; sw = SWEEP + (uneven if name == 'foot_l' else 0)
            z, y = (sw * (0.5 - q / DUTY), 0) if q < DUTY else (sw * ((q - DUTY) / (1 - DUTY) - 0.5), 0.05 + 0.1 * min(q - DUTY, 1 - q))
            x0, y0, z0 = bq.local(bq.BONES.index(name)); d[name] = (None, (x0, y0 + y, z0 + z))
        return d
    return at


class FootSlide(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.TemporaryDirectory(); cls.addClassCleanup(cls.dir.cleanup)
        cls.model = bq.write(os.path.join(cls.dir.name, 'box.gltf'), {'walk': gait(), 'walk_skid': gait(0.2), 'roar': lambda u: {}}, dur=CYCLE, samples=61)
        from lowpoly.tools import foot_slide
        cls.rows = {r['clip']: r for r in foot_slide.study(cls.model)}

    def test_speed_and_duty(self):
        r = self.rows['walk']
        self.assertAlmostEqual(r['speed'], SWEEP / (DUTY * CYCLE), delta=0.02)
        self.assertAlmostEqual(r['down'][0], DUTY, delta=0.05); self.assertAlmostEqual(r['down'][1], DUTY, delta=0.05)
        self.assertLess(r['slide'][1], 0.02)

    def test_a_skidding_foot_shows(self):
        self.assertGreater(self.rows['walk_skid']['slide'][1], 0.3)

    def test_only_gaits_unless_named(self):
        self.assertEqual(set(self.rows), {'walk', 'walk_skid'})

    def lp(self, *a):
        r = subprocess.run([sys.executable, CLI, 'foot-slide', self.model, *a], capture_output=True, text=True); return r.returncode, r.stdout + r.stderr

    def test_command(self):
        code, out = self.lp('--clip', 'walk', '--speed', '1.2'); self.assertEqual(code, 0, out); self.assertIn('play it at 1.5', out); self.assertNotIn('too far', out)
        code, out = self.lp('--clip', 'walk', '--speed', '4'); self.assertIn('make a gait for this speed', out)
        code, out = self.lp('--clip', 'roar', '--speed', '4'); self.assertEqual(code, 0, out); self.assertIn('stands still', out)
        for bad in (('--clip', 'nope'), ('--speed', '0'), ('--speed', 'fast')): self.assertEqual(self.lp(*bad)[0], 2, bad)


if __name__ == '__main__': unittest.main()

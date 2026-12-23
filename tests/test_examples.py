"""The places a reader copies from (skills/lowpoly-compose/examples): they build, solve and pass, and the castle may fall. Run: python tests/test_examples.py"""
import json, os, shutil, subprocess, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HERE = os.path.join(ROOT, 'skills', 'lowpoly-compose', 'examples')


class Places(unittest.TestCase):
    def setUp(self):
        self.old = os.getcwd(); self.dir = tempfile.mkdtemp(); os.chdir(self.dir)
        for f in os.listdir(HERE): shutil.copy(os.path.join(HERE, f), f)

    def tearDown(self): os.chdir(self.old); shutil.rmtree(self.dir, ignore_errors=True)

    def lp(self, *args):
        r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'lib', 'lowpoly', 'cli.py')] + list(args), capture_output=True, text=True, encoding='utf-8', env=dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONUTF8='1'))
        self.assertEqual(r.returncode, 0, 'lp %s\n%s' % (' '.join(args), (r.stdout + r.stderr)[-1500:])); return r.stdout

    def place(self, name, built, into):
        self.lp('compose', 'solve', name + '.place.json', '--out', '.'); text = self.lp('compose', 'check', name + '.layout.json'); self.assertIn('no hard fault', text)
        self.lp('compose', 'scene', name + '.layout.json', into, '--into', built)
        with open(into, encoding='utf-8') as f: return json.load(f)['things']

    def test_cottage(self): self.lp('build', 'cottage.build.json', 'cottage.scn.json'); self.assertGreater(len(self.place('cottage', 'cottage.scn.json', 'in/scene.json')), 15)
    def test_tavern(self): self.lp('build', 'tavern.build.json', 'tavern.scn.json'); self.assertGreater(len(self.place('tavern', 'tavern.scn.json', 'in/scene.json')), 40)

    def test_castle_court_whole_and_fallen(self):
        self.lp('build', 'castle-court.build.json', 'castle-court'); self.assertGreater(len(self.place('castle-court', 'castle-court/scene.json', 'in/scene.json')), 40)
        self.lp('ruin', 'castle-court/scene.json', 'old', '--amount', '0.6'); self.lp('compose', 'draft', 'castle_yard', 'old.place.json', '--from', 'old/scene.json'); self.assertGreater(len(self.place('old', 'old/scene.json', 'old-in/scene.json')), 30)

    def test_they_stay_small(self): self.assertLess(sum(os.path.getsize(os.path.join(HERE, f)) for f in os.listdir(HERE)), 20000)


if __name__ == '__main__': unittest.main()

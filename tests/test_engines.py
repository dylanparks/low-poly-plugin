"""The engine helpers stay optional, and free of any game's rules (engines/README.md). Text alone: the code itself runs only in its engine."""
import os, re, unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); ENGINES = os.path.join(ROOT, 'engines')


def files(top, *ends): return [os.path.join(a, x) for a, _, f in os.walk(top) for x in f if x.endswith(ends) and '__pycache__' not in a]
def text(p):
    with open(p, encoding='utf-8-sig') as f: return f.read()


class Engines(unittest.TestCase):
    def test_the_core_opens_nothing_there(self):
        for p in files(os.path.join(ROOT, 'lib'), '.py', '.json') + files(os.path.join(ROOT, 'tests'), '.py'):
            if os.path.samefile(p, __file__): continue
            t = re.sub(r'""".*?"""', '', text(p), flags=re.S); self.assertNotRegex(t, r"""['"/\\]engines['"/\\]""", p)                 # a docstring may point there; code may not

    def test_each_has_its_page(self):
        t = text(os.path.join(ENGINES, 'README.md'))
        for n in os.listdir(ENGINES):
            if os.path.isdir(os.path.join(ENGINES, n)): self.assertTrue(os.path.isfile(os.path.join(ENGINES, n, 'README.md')), n); self.assertIn('(%s/README.md)' % n, t)
        self.assertFalse(os.path.isdir(os.path.join(ROOT, 'unity')))

    def test_no_rule_of_a_game(self):
        for p in files(ENGINES, '.cs', '.shader', '.hlsl', '.md'): self.assertNotRegex(text(p), r'(?i)\bYield\(|_Fade\b|hidesPlayer|blocksCamera|\benemy|\bhorde\b', p)

    def test_unity(self):
        t = text(os.path.join(ENGINES, 'unity', 'Editor', 'LowpolyImport.cs')); u = text(os.path.join(ENGINES, 'unity', 'Runtime', 'LowpolyPiece.cs'))
        self.assertIn('if (e != null && e.Str("of") is string key', t); self.assertNotIn('full && e != null && e.Str("of")', t)                # the nodes of every level of detail, not of the finest alone
        self.assertIn('SetShaderPassEnabled("ShadowCaster", !glass)', t); self.assertIn('StartsWith("collide.mesh")', t)
        for f in ('Show', 'Set', 'Open', 'Tint', 'ClearTint'): self.assertRegex(u, r'public \w+ %s\(' % f)


if __name__ == '__main__': unittest.main()

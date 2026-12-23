"""The guidance itself, checked like code: every skill loads, every pointer leads somewhere, and nothing private or borrowed is in
the repository. A skill whose frontmatter does not parse is installed with no name and no description, so it is never used, and
nothing says so: that is why the first test is strict."""
import glob, hashlib, json, os, re, shutil, subprocess, sys, tempfile, unittest
from concurrent.futures import ThreadPoolExecutor
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILLS = sorted(glob.glob(os.path.join(ROOT, 'skills', '*', 'SKILL.md')))
CLI = os.path.join(ROOT, 'lib', 'lowpoly', 'cli.py')
# Names of commercial games this repository must not contain, as SHA-256 of the lower-case words joined without spaces, so that the
# list does not itself name them. A hit prints where it is, not what it is. To add one: sha256(b'gamename').
NAMES = {
    '0a629377619e15cb32b5859c632dc94513059ca24984c4196a6cbc87659826b0',
    '3338a5fdfc10e11cebdef7ffa6662e03257106eb43345c4436898c2370a92dc8',
    '38d792ca0964c9253ad71dea27ff9bef2bedefcd30ca3fc1526fa0de5fc2bc3e',
    '75e7a56a890f3b1a085c89ff77a4b51874d9142343c8c2e1d297cfc85b0f30cc',
    '7a75f8b57fd66d97bafcf528aaefbae8d991055b31ca766e5332d4ac76cb11b5',
    '8e989056e72c82d9b694eea9fd97007ed390792ebfbfebbd278f6b02f69dec7a',
    'a9cb89c5edaebd17751afe2c16185be8ff443e5026692f3fb894e73e8fdf94ca',
    'b0daedb8a133398d90953597e36f701a0c73f2a245fa24c3cc5e40d92a3ca326',
    'd79bf316720024f12ca959083d4539206a60b76a24fc26bec7c9755d56da9463',
    'da3ecf58095a5b24753e6c8b0ee0451dae58f72288889846239669c7f7d28e75',
    'db14be6687dec83d507d23431e76aad5608551dac62e7377751b4063f58bb45c',
    'fee8c4a08c1c792b3a5bb2f8827c658d38bf3e693c2a7a01874088cc968cfbe8',
}
PATHS = re.compile(r'[A-Za-z]:[\\/]+Users[\\/]|/home/\w+/|/Users/\w+/|[\w.+-]+@(?:gmail|outlook|hotmail|yahoo)\.')


def read(p):
    with open(p, encoding='utf-8') as f: return f.read()


def tracked():
    out = subprocess.run(['git', '-C', ROOT, 'ls-files', '-z'], capture_output=True)
    if out.returncode: raise unittest.SkipTest('not a git checkout')
    return [f for f in out.stdout.decode('utf-8').split('\0') if f and os.path.exists(os.path.join(ROOT, f))]


def commands(text):
    """Every `lp ...` line of a page, inline or in a fenced block, as (command, [subcommands], [options]); `a|b` names both."""
    fenced = re.findall(r'^```[^\n]*\n(.*?)^```', text, re.S | re.M); rest = re.sub(r'^```.*?^```', '', text, flags=re.S | re.M)
    lines = [l.split(' #')[0].strip() for b in fenced for l in b.splitlines()] + [' '.join(c.split()) for c in re.findall(r'`(lp [^`]+)`', rest)]
    out = []
    for l in lines:
        m = re.match(r'lp ([a-z][a-z-]+)(?: ([a-z][a-z\\|-]*)(?![\w./]))?(.*)', l)
        if m: out.append((m.group(1), re.split(r'\\?\|', m.group(2)) if m.group(2) else [], re.findall(r'(?<![\w-])--[a-z][a-z-]*', m.group(3))))
    return out


def frontmatter(text):
    """The keys of a SKILL.md header, by the strict subset of YAML every loader reads alike: one `key: value` a line, and a value
    that needs no quoting (or is quoted whole)."""
    m = re.match(r'---\r?\n(.*?)\r?\n---\r?\n', text, re.S)
    if not m: raise ValueError('no frontmatter between --- lines')
    out = {}
    for line in m.group(1).splitlines():
        k, sep, v = line.partition(': ')
        if not sep or not re.fullmatch(r'[\w-]+', k): raise ValueError('not "key: value": %r' % line[:60])
        v = v.strip()
        if v[:1] in '"\'':
            if len(v) < 2 or v[-1] != v[0] or v[0] in v[1:-1]: raise ValueError('%s: broken quotes' % k)
            v = v[1:-1]
        elif ': ' in v or ' #' in v or v.endswith(':') or v[:1] in '[]{}>|*&!%#`@,?-':
            i = max(v.find(': '), v.find(' #'), 0)
            raise ValueError('%s: breaks YAML near %r; reword it or quote the value' % (k, v[max(0, i - 25):i + 15]))
        out[k] = v
    return out


def guidance():
    """the pages whose commands must be true: all but the plans and logs in docs/"""
    return [f for f in tracked() if f.endswith('.md') and (not f.startswith('docs/') or f == 'docs/library.md')]


class Skills(unittest.TestCase):
    def test_every_skill_loads(self):
        self.assertTrue(SKILLS)
        for p in SKILLS:
            folder = os.path.basename(os.path.dirname(p))
            with self.subTest(folder):
                h = frontmatter(read(p))
                self.assertEqual(h.get('name'), folder)
                self.assertTrue(40 <= len(h.get('description', '')) <= 1536, 'description: %d characters' % len(h.get('description', '')))

    def test_a_broken_header_is_caught(self):
        for bad in ('a: b: c', 'a: b #c', 'a: [b', 'a', "a: 'b"):
            with self.assertRaises(ValueError): frontmatter('---\n%s\n---\n' % bad)

    def test_pointers(self):
        """`references/x.md`, `lowpoly-<kind>/references/x.md` and `skills/...` in the guidance name files that exist."""
        lost = []
        for f in [p for p in tracked() if p.endswith('.md')]:
            m = re.match(r'skills/([\w-]+)/', f)
            for ref in re.findall(r'(?<![\w/-])((?:skills/)?(?:lowpoly-[\w-]+/)?references/[\w*-]+\.md)', read(os.path.join(ROOT, f))):
                r = re.sub(r'^skills/', '', ref)
                if r.startswith('references/'):
                    if not m: continue
                    r = m.group(1) + '/' + r
                if not glob.glob(os.path.join(ROOT, 'skills', *r.split('/'))): lost.append('%s -> %s' % (f, ref))
        self.assertEqual(lost, [])

    def test_commands(self):
        """Every `lp <command>` the guidance names has help."""
        named = set()
        for f in guidance(): named |= set(re.findall(r'`lp ([a-z][a-z-]+)', read(os.path.join(ROOT, f))))
        self.assertIn('check', named)
        runs = {c: subprocess.Popen([sys.executable, CLI, c, '--help'], stdout=subprocess.PIPE, stderr=subprocess.STDOUT) for c in sorted(named)}
        bad = [c for c, p in runs.items() if (p.communicate()[0] is None) or p.returncode]
        self.assertEqual(bad, [])


    def test_subcommands_and_options(self):
        """Every `lp <command> <subcommand> --option` in the guidance exists: the subcommand answers --help, the help names the option."""
        said, groups = {}, ('scn', 'ter', 'compose', 'fx')
        for f in guidance():
            for c, subs, opts in commands(read(os.path.join(ROOT, f))):
                for sub in subs if c in groups and subs else ['']: said.setdefault((c, sub), {}).update({o: f for o in opts})
        def helps(a):
            r = subprocess.run([sys.executable, CLI] + [x for x in a if x] + ['--help'], capture_output=True, timeout=120)
            return a, r.returncode, (r.stdout + r.stderr).decode('utf-8', 'replace')
        with ThreadPoolExecutor(4) as pool: got = {a: (code, text) for a, code, text in pool.map(helps, sorted(set(said) | {(c, '') for c, _ in said} | {('', '')}))}
        bad = ['lp %s %s: no help' % a for a in said if got[a][0]]
        for (c, sub), opts in said.items():
            text = got[c, sub][1] + got[c, ''][1] + got['', ''][1]
            bad += ['%s: lp %s %s has no %s' % (f, c, sub, o) for o, f in opts.items() if not re.search(re.escape(o) + r'(?![\w-])', text)]
        self.assertEqual(sorted(bad), [])

    def test_commands_are_read_out_of_a_page(self):
        self.assertEqual(commands('see `lp scn a\\|b <x> --out d` and `lp build x.json`\n```\nlp ter check g --out r  # --not\n```\n'),
                         [('ter', ['check'], ['--out']), ('scn', ['a', 'b'], ['--out']), ('build', [], [])])


class Size(unittest.TestCase):
    """A skill is read whole each time it is used, a description in every session: these stay small, the detail goes to references/."""
    SHORT = ('lowpoly-compose', 'lowpoly-effects', 'lowpoly-objects', 'lowpoly-structures', 'lowpoly-terrain')

    def test_skills_stay_short(self):
        for p in SKILLS:
            n = os.path.basename(os.path.dirname(p))
            if n in self.SHORT:
                with self.subTest(n): self.assertLess(len(read(p)), 10000)

    def test_new_descriptions_stay_short(self):
        for p in SKILLS:
            n = os.path.basename(os.path.dirname(p))
            if n in self.SHORT and n != 'lowpoly-effects':
                with self.subTest(n): self.assertLessEqual(len(frontmatter(read(p))['description']), 460)

    def test_no_two_descriptions_alike(self):
        """Two skills that describe themselves in the same words are chosen by chance."""
        words = {os.path.basename(os.path.dirname(p)): set(re.findall(r'[a-z]{4,}', frontmatter(read(p))['description'].lower())) for p in SKILLS}
        names = sorted(words)
        near = ['%s, %s: %.2f' % (a, b, len(words[a] & words[b]) / len(words[a] | words[b])) for i, a in enumerate(names) for b in names[i + 1:]
                if len(words[a] & words[b]) > 0.4 * len(words[a] | words[b])]
        self.assertEqual(near, [])


class Examples(unittest.TestCase):
    def test_example_grounds_pass(self):
        """Every ground a fresh reader copies from, the one printed in the terrain skill included, builds and passes its check without a warning."""
        sys.path.insert(0, os.path.join(ROOT, 'lib'))
        try: from lowpoly import scn_materials, terrain  # noqa: F401  (the pictures' sizes need Pillow)
        except ImportError: raise unittest.SkipTest('needs Pillow')
        folder = os.path.join(ROOT, 'skills', 'lowpoly-terrain')
        D = {os.path.basename(p): terrain.load(p) for p in glob.glob(os.path.join(folder, 'examples', '*.ter.json'))}
        D['SKILL.md'] = json.loads(re.search(r'```json\n(.*?)```', read(os.path.join(folder, 'SKILL.md')), re.S).group(1))
        self.assertGreater(len(D), 3)
        for n, d in sorted(D.items()):
            with self.subTest(n):
                self.assertEqual(terrain.validate(d), [])
                self.assertEqual([r['id'] for r in terrain.judge(terrain.resolve(d))[0] if not r['passed']], [])


class Recipes(unittest.TestCase):
    """The requests a fresh reader copies (skills/lowpoly-scene/references/recipes.md) do what the page says."""
    def setUp(self):
        self.dir = tempfile.mkdtemp(); self.addCleanup(shutil.rmtree, self.dir, True)
        for folder in ('lowpoly-scene', 'lowpoly-compose'):
            for p in glob.glob(os.path.join(ROOT, 'skills', folder, 'examples', '*')): shutil.copy(p, self.dir)

    def run_page(self, heading):
        """the commands of the first fenced block without a language under this heading, in a copy of the examples"""
        page = read(os.path.join(ROOT, 'skills', 'lowpoly-scene', 'references', 'recipes.md')); part = re.search(r'^## %s\n(.*?)(?=^## |\Z)' % re.escape(heading), page, re.S | re.M).group(1); said = ''
        for line in re.search(r'^```\n(.*?)^```', part, re.S | re.M).group(1).splitlines():
            w = line.split(' #')[0].split()
            if w[:2] == ['lp', 'scn'] or w[:3] == ['lp', 'ter', 'render']: continue            # pictures and bundles: slow, and tested elsewhere
            r = subprocess.run([sys.executable] + ([CLI] + w[1:] if w[0] == 'lp' else w[1:]), cwd=self.dir, capture_output=True, text=True, encoding='utf-8', env=dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONUTF8='1'))
            self.assertEqual(r.returncode, 0, line + '\n' + (r.stdout + r.stderr)[-1500:]); said += r.stdout
        return said

    def made(self, name): return json.loads(read(os.path.join(self.dir, *name.split('/'))))

    def test_a_furnished_house(self):
        self.assertNotIn('one armchair', self.run_page('A furnished house')); self.assertGreater(len(self.made('in/scene.json')['things']), 20)

    def test_a_village_green(self):
        self.run_page('A village green'); n = len(self.made('market/scene.json')['things']); self.assertGreater(n, 20)
        self.run_page('On the ground'); self.assertGreater(len(self.made('green-all.ter.json')['stands']), n)


class Routing(unittest.TestCase):
    def test_every_skill_is_reachable(self):
        """The scene skill names every other skill, and so does the README; the marketplace offers the plugin under its own name."""
        scene, readme = read(os.path.join(ROOT, 'skills', 'lowpoly-scene', 'SKILL.md')), read(os.path.join(ROOT, 'README.md'))
        for p in SKILLS:
            n = os.path.basename(os.path.dirname(p))
            with self.subTest(n): self.assertIn(n, scene); self.assertIn('skills/%s/' % n, readme)
        plug, shop = (json.loads(read(os.path.join(ROOT, '.claude-plugin', f))) for f in ('plugin.json', 'marketplace.json'))
        self.assertEqual([(q['name'], q['source']) for q in shop['plugins']], [(plug['name'], './')])

    def test_the_way_in_stays_short(self):
        """What is read for a scene before its first tree: descriptions, the scene skill and the scenery skill."""
        self.assertLess(sum(len(frontmatter(read(p))['description']) for p in SKILLS), 6000)
        self.assertLess(sum(len(t) + t.count(b'\n') for t in (open(os.path.join(ROOT, 'skills', n, 'SKILL.md'), 'rb').read().replace(b'\r\n', b'\n') for n in ('lowpoly-scene', 'lowpoly-scenery'))), 24000)


class Contracts(unittest.TestCase):
    def test_hostile_replaces_the_pupil_eye(self):
        """No species or eye kind leaves a pupil eye's rule beside the glow, and every rule a profile replaces still exists."""
        sys.path.insert(0, os.path.join(ROOT, 'lib'))
        from lowpoly import contract
        names = ['/'.join(re.split(r'[\\/]', p)[-2:])[:-5] for p in glob.glob(os.path.join(contract.PROFILES, '*', '*.json'))]
        rules = [r for n in names for r in contract.load_profile(n).get('rules', [])]
        for n in names:
            for pre in contract.load_profile(n).get('supersedes', []):
                self.assertTrue(any(r.startswith(pre) for r in rules), '%s replaces a rule that is gone: %s' % (n, pre))
        for n in [x for x in names if x.split('/')[0] in ('species', 'eyes', 'colour')]:
            with self.subTest(n):
                spec, res = contract.resolve({'profiles': ['temperament/hostile', n]})
                self.assertEqual(spec['eyes'], 'glow')
                left = [r for s, r in res['rules'] if not s.startswith('temperament/') and 'temperament/hostile' not in r
                        and re.search(r'catchlight|pupil|\blids?\b|eye is', r, re.I)]
                self.assertEqual(left, [])


class Repository(unittest.TestCase):
    def test_json(self):
        for f in tracked():
            if f.endswith('.json'):
                with self.subTest(f): json.loads(read(os.path.join(ROOT, f)))

    def test_nothing_private_or_borrowed(self):
        """No personal path or address, no commercial game's name (file names included)."""
        bad = []
        for f in tracked():
            with open(os.path.join(ROOT, f), 'rb') as h: raw = h.read()
            text = '' if b'\0' in raw[:8000] else raw.decode('utf-8', 'replace')
            for n, line in enumerate([f] + text.splitlines()):
                where = '%s:%d' % (f, n)
                if PATHS.search(line): bad.append(where + ' a personal path or address')
                w = re.findall(r'[a-z0-9]+', line.lower())
                # (a name split over words counts from six letters: a shorter one meets arithmetic, `dx + 1`)
                runs = {''.join(w[i:i + k]) for k in (1, 2, 3) for i in range(len(w) - k + 1) if k == 1 or len(''.join(w[i:i + k])) > 5}
                if any(hashlib.sha256(x.encode()).hexdigest() in NAMES for x in runs):
                    bad.append(where + ' a game\'s name')
        self.assertEqual(bad, [])


if __name__ == '__main__': unittest.main()

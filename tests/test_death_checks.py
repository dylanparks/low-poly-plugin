"""The death checks and the clip kinds: python3 -m unittest discover -s tests (from the plugin's folder)."""
import json, math, os, re, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.path.join(HERE, '..', 'lib')
sys.path.insert(0, HERE); sys.path.insert(0, LIB)
import box_quadruped as bq  # noqa: E402
from lowpoly import clip_kinds  # noqa: E402

LEGS = ('thigh_l', 'thigh_r', 'arm_l', 'arm_r')


def nod(u):
    """the head moving to 0.8 of the clip, then still"""
    return {'head': (bq.qx(0.3 * math.sin(math.pi * 3 * min(u, 0.8))), None)}


def roll(u):
    """the fault the research found: the body rolled about its own middle with the legs rigid, so the feet swing across
    the ground before any leg folds"""
    d = nod(u); d['hips'] = (bq.qz(math.radians(80) * bq.ramp(u, 0.1, 0.6)), None); return d


def fold(u):
    """hind legs fold first, then the forelegs, the body sinks straight down"""
    d = nod(u)
    for top, mid, a, b in (('thigh', 'shin', 0.2, 0.5), ('arm', 'fore', 0.4, 0.7)):
        t = math.radians(40) * bq.ramp(u, a, b)
        for s in 'lr':
            d[top + '_' + s] = (bq.qx(t), None); d[mid + '_' + s] = (bq.qx(-2 * t), None)
    d['hips'] = (None, (0.0, 0.6 - 0.25 * bq.ramp(u, 0.35, 0.75), -0.3)); return d


def pause(u):
    """moves, stops dead in mid-fall, moves again, then lies still"""
    k = bq.ramp(u, 0.0, 0.3) * 0.5 + bq.ramp(u, 0.7, 0.9) * 0.5
    return {'head': (bq.qx(0.6 * k), None), 'hips': (None, (0.0, 0.6 - 0.2 * k, -0.3))}


def lunge(u):
    """an attack whose feet skate forward with the body"""
    d = nod(u); d['hips'] = (None, (0.0, 0.6, -0.3 + 0.2 * math.sin(math.pi * u))); return d


class ClipKinds(unittest.TestCase):
    def test_names(self):
        k = clip_kinds.kind_of
        for n in ('death', 'die', 'Death_Drop', 'wolf_dies', 'dying', 'dead_fall', 'death_run', 'death_stand', 'die_hover'):
            self.assertEqual(k(n), 'death', n)
        for n, want in (('diet', 'action'), ('studied', 'action'), ('walk', 'gait'), ('run_thin', 'gait'), ('stand', 'idle'),
                        ('hover', 'idle'), ('attack', 'action'), ('hop', 'gait'), ('fs0_ds', 'action')):
            self.assertEqual(k(n), want, n)

    def test_overrides(self):
        spec = {'standing_clips': ['hang'], 'walk_clip': 'amble', 'clip_kinds': {'collapse': 'death', 'death_pose': 'idle'}}
        kinds = clip_kinds.spec_kinds(spec)
        self.assertEqual(clip_kinds.kind_of('hang', kinds), 'idle')
        self.assertEqual(clip_kinds.kind_of('amble', kinds), 'gait')
        self.assertEqual(clip_kinds.kind_of('collapse', kinds), 'death')
        self.assertEqual(clip_kinds.kind_of('death_pose', kinds), 'idle')


class DeathChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        cls.model = bq.write(os.path.join(cls.tmp, 'box.gltf'),
                             {'death_roll': roll, 'death_fold': fold, 'death_run': fold, 'die_pause': pause, 'attack': lunge})
        out = subprocess.run([sys.executable, '-I', os.path.join(LIB, 'lowpoly', 'tools', 'motion_quality.py'), cls.model],
                             capture_output=True, text=True)
        cls.text = out.stdout + out.stderr
        cls.rows = {}
        for name, kind, rest in re.findall(r'^clip (\S+) \[(\w+)\]: (.*)$', cls.text, re.M):
            hold = float(re.search(r'hold ([\d.]+)', rest).group(1))
            slide = float(re.search(r'slide ([\d.]+)', rest).group(1))
            pin = re.search(r'pin (\S+)', rest).group(1)
            cls.rows[name] = dict(kind=kind, hold=hold, slide=slide, pin=float(pin) if pin != 'nan' else None)

    def test_rig_read(self):
        self.assertIn('4 legs', self.text)

    def test_kinds(self):
        self.assertEqual(self.rows['death_roll']['kind'], 'death')
        self.assertEqual(self.rows['death_run']['kind'], 'death')    # named for a gait, still a death
        self.assertEqual(self.rows['attack']['kind'], 'action')
        self.assertIsNone(self.rows['attack']['pin'])                # pin is for deaths only

    def test_pin(self):
        self.assertGreater(self.rows['death_roll']['pin'], 5.0)     # feet swung across the ground before any leg folded
        self.assertLess(self.rows['death_fold']['pin'], 1.5)        # feet stayed put until their legs gave way
        self.assertLess(self.rows['death_run']['pin'], 1.5)

    def test_hold(self):
        self.assertLess(self.rows['death_fold']['hold'], 0.15)      # the corpse's hold at the end is not counted
        self.assertGreater(self.rows['die_pause']['hold'], 0.3)     # a stop in mid-fall is

    def test_lp_check(self):
        out = os.path.join(self.tmp, 'report')
        subprocess.run([sys.executable, '-I', os.path.join(LIB, 'lowpoly', 'cli.py'), 'check', self.model, '--stage', 'motion',
                        '--out', out], capture_output=True, text=True)
        with open(os.path.join(out, 'report.json'), encoding='utf-8') as fh: rep = json.load(fh)
        M = rep['measures']; res = {r['id']: r for r in rep['results']}
        self.assertEqual(M['life.death_pin_max_clip'], 'death_roll')
        self.assertEqual(M['life.action_slide_max_clip'], 'attack')     # the attack's slide no longer stands for the deaths
        self.assertIn('life.death_slide_max', M)
        self.assertEqual(res['motion.death_pin']['status'], 'warn')
        self.assertEqual(M['life.hold_max_clip'], 'die_pause')


class DeathLength(unittest.TestCase):
    """the main death's length against the game's level table, or the role's band, so creatures at one level die alike"""
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        cls.model = bq.write(os.path.join(cls.tmp, 'box.gltf'), {'death': fold, 'death_drop': fold, 'walk': lunge}, dur=1.2)
        with open(os.path.join(cls.tmp, 'levels.json'), 'w', encoding='utf-8') as fh:
            json.dump({'death_length': {'1': [0.5, 1.0], '2': [1.1, 1.3], '3': [1.4, 1.7], 'boss': [2.0, 2.6]}}, fh)
        with open(os.path.join(cls.tmp, 'levels_down.json'), 'w', encoding='utf-8') as fh:
            json.dump({'death_length': {'1': [0.9, 1.1], '2': [0.6, 0.8]}}, fh)

    def check(self, spec):
        sp = os.path.join(self.tmp, 'spec_%d.json' % abs(hash(json.dumps(spec, sort_keys=True))))
        with open(sp, 'w', encoding='utf-8') as fh: json.dump(spec, fh)
        out = sp[:-5] + '_report'
        subprocess.run([sys.executable, '-I', os.path.join(LIB, 'lowpoly', 'cli.py'), 'check', self.model, '--spec', sp,
                        '--stage', 'motion', '--out', out], capture_output=True, text=True)
        with open(os.path.join(out, 'report.json'), encoding='utf-8') as fh: rep = json.load(fh)
        return {r['id']: r for r in rep['results']}['motion.death_length'], rep

    def test_role(self):
        r, rep = self.check({'role': 'elite'})
        self.assertEqual((r['status'], r['value'], r['min'], r['max']), ('pass', 1.2, 1.2, 1.6))
        self.assertEqual(rep['measures']['life.death_length_clip'], 'death')    # the clip named death, not the variant
        self.assertEqual(self.check({'role': 'fodder'})[0]['status'], 'warn')

    def test_level_table(self):
        r, _ = self.check({'level': 2, 'levels': 'levels.json', 'role': 'fodder'})
        self.assertEqual((r['status'], r['min'], r['max']), ('pass', 1.1, 1.3))  # the game's level wins over the role
        self.assertEqual(self.check({'level': 1, 'levels': 'levels.json'})[0]['status'], 'warn')

    def test_boss_band(self):
        r, rep = self.check({'level': 2, 'levels': 'levels.json', 'role': 'boss'})
        self.assertEqual((r['status'], r['min'], r['max']), ('warn', 2.0, 2.6))  # its own band, not level 2's
        self.assertFalse([n for n in rep['notes'] if n.startswith('levels')], rep['notes'])  # a "boss" row is not a bad level
        r, rep = self.check({'level': 3, 'levels': 'levels.json'})                # the boss row leaves the levels alone
        self.assertEqual((r['min'], r['max']), (1.4, 1.7))
        self.assertFalse([n for n in rep['notes'] if n.startswith('levels')], rep['notes'])
        r, _ = self.check({'level': 2, 'role': 'boss'})                          # no levels file: the default boss band
        self.assertEqual((r['min'], r['max']), (2.0, 3.0))
        with open(os.path.join(self.tmp, 'levels_lowboss.json'), 'w', encoding='utf-8') as fh:
            json.dump({'death_length': {'1': [0.5, 1.0], '2': [1.1, 1.3], 'boss': [0.9, 1.2]}}, fh)
        _, rep = self.check({'level': 1, 'levels': 'levels_lowboss.json'})
        self.assertTrue(any('boss band' in n for n in rep['notes']), rep['notes'])

    def test_table_must_step_up(self):
        _, rep = self.check({'level': 1, 'levels': 'levels_down.json'})
        self.assertTrue(any('does not step up' in n for n in rep['notes']), rep['notes'])

    def test_nothing_to_judge(self):
        self.assertEqual(self.check({})[0]['status'], 'skip')
        r, _ = self.check({'level': 4, 'levels': 'levels.json'})               # a level the table lacks, and no role
        self.assertEqual(r['status'], 'skip')


def run_mq(model):
    out = subprocess.run([sys.executable, '-I', os.path.join(LIB, 'lowpoly', 'tools', 'motion_quality.py'), model],
                         capture_output=True, text=True)
    text = out.stdout + out.stderr
    rows = {n: dict(kind=k, slide=float(re.search(r'slide ([\d.]+)', r).group(1)))
            for n, k, r in re.findall(r'^clip (\S+) \[(\w+)\]: (.*)$', text, re.M)}
    return text, rows


class HoverRig(unittest.TestCase):
    """an insect bound in a hover: its abdomen lowest, its legs dangling. The legs are read from the rig all the same, and a
    foot kicking in the air (the insect dead on its back) is not sliding, while a foot dragged over the floor is"""
    @classmethod
    def setUpClass(cls):
        import box_insect as bi
        cls.tmp = tempfile.mkdtemp()

        def kicks(u):
            d = {'root': (bq.qz(math.pi * bq.ramp(u, 0.0, 0.5)), (0.0, 0.8 - 0.62 * bq.ramp(u, 0.0, 0.5), 0.0))}
            for n in '123':
                for s in 'LR':
                    d['leg%s_tib_%s' % (n, s)] = (bq.qx(0.8 * math.sin(2 * math.pi * 3 * u + int(n))), None)
                    d['leg%s_fem_%s' % (n, s)] = (None, None)
            return d

        def drag(u):
            return {'root': (None, (0.25 * u, 0.8 - 0.33, 0.0))}       # landed, feet on the floor, dragged sideways
        cls.model = bq.write(os.path.join(cls.tmp, 'insect.gltf'), {'death': kicks, 'shove': drag}, dur=1.2, rig=bi.RIG)
        cls.text, cls.rows = run_mq(cls.model)

    def test_legs_found(self):
        self.assertIn('6 legs', self.text)

    def test_air_kicks_are_not_a_slide(self):
        self.assertLess(self.rows['death']['slide'], 0.5)

    def test_dragged_feet_still_slide(self):
        self.assertGreater(self.rows['shove']['slide'], 1.5)


@unittest.skipUnless(os.environ.get('LOWPOLY_SKEWERWING_DIR'), 'set LOWPOLY_SKEWERWING_DIR to a Skewerwing checkout to run')
class RealHoverRigs(unittest.TestCase):
    """the same on real hover-bound insect rigs, read from a checkout that is not part of this repo"""
    def test_rigs(self):
        import glob
        files = sorted(glob.glob(os.path.join(os.environ['LOWPOLY_SKEWERWING_DIR'], '*', '*.gltf')))
        self.assertTrue(files)
        for f in files:
            text, rows = run_mq(f)
            self.assertIn('6 legs', text, f)
            self.assertLess(rows['death']['slide'], 1.5, f)


if __name__ == '__main__':
    unittest.main()

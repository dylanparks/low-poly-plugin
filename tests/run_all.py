"""Every test file in a process of its own, as many at a time as there are cores: python tests/run_all.py [how many at a time] [test_name ...]. What failed is printed whole."""
import os, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))


def run(name):
    t = time.time(); r = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'unittest', 'discover', '-s', 'tests', '-p', name + '.py', '-v'], cwd=os.path.dirname(HERE), stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    s = r.stdout.decode('utf-8', 'replace'); k = re.search(r'Ran (\d+) test', s); n = int(k[1]) if k else 0; ok = r.returncode == 0 and n > 0
    print('%-6s %-24s %3d tests %5.0f s' % ('ok' if ok else 'FAILED', name, n, time.time() - t) + ('' if ok else '\n' + s), flush=True); return name, n, ok


def main(args):
    at_once = int(args.pop(0)) if args and args[0].isdigit() else os.cpu_count() or 2
    names = args or sorted((f[:-3] for f in os.listdir(HERE) if re.fullmatch(r'test_\w+\.py', f)), key=lambda f: (-os.path.getsize(os.path.join(HERE, f + '.py')), f))
    with ThreadPoolExecutor(at_once) as ex: R = list(ex.map(run, names))
    bad = [n for n, _, ok in R if not ok]; print('%d tests in %d files; %s' % (sum(n for _, n, _ in R), len(R), 'FAILED: ' + ', '.join(bad) if bad else 'all passed')); return 1 if bad else 0


if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.exit(main(sys.argv[1:]))

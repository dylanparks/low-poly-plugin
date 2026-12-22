"""Do a gait's feet hold the ground? In-place gaits are made for one ground speed: the speed the planted feet slide back at.
Moved through the world at any other speed, at the same playback rate, the feet skate by the difference.
Usage: python -I foot_slide.py <model.gltf|.glb> [clip ...] [--speed <m/s>]
Each clip (default: every gait, lowpoly/clip_kinds.py) is sampled 60 times over its cycle and the skin of each foot
(rig_parts.py) is posed. A foot is down while part of it stays within 0.7% of the model's height of the lowest point any
foot reaches in the clip. Prints per clip:
  made for  the ground speed: the middle speed of the planted skin, m/s, over the whole cycle and all feet
  down      the share of the cycle each foot is down, least and most
  slide     how fast planted skin moves over the ground at that speed: middle, and nine tenths are under
With --speed, for a character that moves that fast in the world: the playback rate that keeps the feet planted, and the
slide if the clip is left at 1x. Rates far from 1 look wrong however well the feet hold: past about 1.8, or under about
0.6, make a gait for that speed. For a model drawn scaled by k, divide the speed by k first.
Not for flyers, swimmers, or a clip whose root travels. Standard library only."""
import sys as _sys  # _usage_guard: too few arguments, or -h / --help, prints the usage above
if __name__ == '__main__' and (len(_sys.argv) < 2 or _sys.argv[1] in ('-h', '--help')):
    print(__doc__); _sys.exit(0 if _sys.argv[1:2] in (['-h'], ['--help']) else 2)
import base64, math, os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from lowpoly import clip_kinds, gltf_io, rig_parts  # noqa: E402
from lowpoly.spring_bake import decode_clip, sample, qmul, qrot  # noqa: E402
N, NEAR = 60, 0.007


def study(path, clips=()):
    """[{'clip', 'cycle', 'speed', 'down': (least, most), 'slide': (middle, nine tenths)}]; no 'speed' when no foot stays down"""
    A, _ = gltf_io.read_gltf(path); nb = len(A['bones']); C = []
    for s in A['subs']:
        raw = base64.b64decode(s['v']); C += [struct.unpack_from('<16f', raw, k * 64) for k in range(len(raw) // 64)]
    W = [[(int(round(c[12 + j])), c[8 + j]) for j in range(4) if c[8 + j] > 0] for c in C]
    R = rig_parts.parts(A, [(c[:3], w) for c, w in zip(C, W)])
    if not R['limbs']: raise SystemExit('no legs that reach the ground in this rig')
    feet = []
    for f in rig_parts.foot_corners(R):          # one of each corner that texture seams and hard edges split
        feet.append(list({(tuple(round(x, 5) for x in C[c][:3]), tuple(sorted(W[c]))): c for c in f}.values()))
    par = [None if p is None or p < 0 or p == i else p for i, p in enumerate(A['parent'])]
    inv = [(A['inv'][i * 7:i * 7 + 4], A['inv'][i * 7 + 4:i * 7 + 7]) for i in range(nb)]
    rest = [(tuple(A['rest'][i * 7:i * 7 + 4]), tuple(A['rest'][i * 7 + 4:i * 7 + 7])) for i in range(nb)]

    def pose(keys, u):
        M, S = [None] * nb, [None] * nb
        def world(i):
            if M[i] is None:
                q, p = sample(keys[i][0], u, 4) or rest[i][0], sample(keys[i][1], u, 3) or rest[i][1]
                if par[i] is not None: a, b = world(par[i]); q, p = qmul(a, q), tuple(x + y for x, y in zip(b, qrot(a, p)))
                M[i] = (q, p)
            return M[i]
        def skin(i):
            if S[i] is None: q, p = world(i); S[i] = (qmul(q, inv[i][0]), tuple(x + y for x, y in zip(p, qrot(q, inv[i][1]))))
            return S[i]
        out = []
        for f in feet:
            row = []
            for c in f:
                v = [0.0, 0.0, 0.0]
                for b, w in W[c]:
                    q, p = skin(b); r = qrot(q, C[c][:3])
                    for k in range(3): v[k] += w * (r[k] + p[k])
                row.append(v)
            out.append(row)
        return out

    mid = lambda v, q=0.5: sorted(v)[min(len(v) - 1, int(q * len(v)))]
    rows = []
    for name in clips or [n for n in A['anims'] if clip_kinds.kind_of(n) == 'gait']:
        if name not in A['anims']: raise SystemExit('no clip %r (clips: %s)' % (name, ', '.join(A['anims'])))
        a = A['anims'][name]; keys = decode_clip(a, nb); F = [pose(keys, k / N) for k in range(N + 1)]; dt = a['d'] / N
        top = min(v[1] for X in F for f in X for v in f) + NEAR * R['height']; V = []; down = [0] * len(feet)
        for X, Y in zip(F, F[1:]):
            for i, (f, g) in enumerate(zip(X, Y)):
                v = [((q[0] - p[0]) / dt, (q[2] - p[2]) / dt) for p, q in zip(f, g) if p[1] < top and q[1] < top]
                if v: down[i] += 1; V.append((mid([x for x, _ in v]), mid([z for _, z in v])))
        r = {'clip': name, 'cycle': a['d']}; rows.append(r)
        if not V: continue
        g = (mid([x for x, _ in V]), mid([z for _, z in V])); off = [math.dist(v, g) for v in V]
        r.update(speed=math.hypot(*g), down=(min(down) / N, max(down) / N), slide=(mid(off), mid(off, 0.9)))
    return rows


def main(argv):
    speed = None
    if '--speed' in argv:
        i = argv.index('--speed')
        try: speed = float(argv[i + 1])
        except (IndexError, ValueError): speed = 0
        if not 0 < speed < 1000: raise SystemExit('--speed takes metres a second, above 0')
        argv = argv[:i] + argv[i + 2:]
    rows = study(argv[0], argv[1:])
    if not rows: print('no gait clips (name one to measure it anyway)')
    for r in rows:
        if 'speed' not in r: print('%s: no foot stays down' % r['clip']); continue
        print('%s: %.2f s a cycle, made for %.2f m/s | down %.0f-%.0f%% | slide %.2f m/s, nine tenths under %.2f'
              % (r['clip'], r['cycle'], r['speed'], 100 * r['down'][0], 100 * r['down'][1], *r['slide']))
        if speed and r['speed'] < 0.05: print('  stands still: no playback rate carries it at %.2f m/s' % speed)
        elif speed:
            k = speed / r['speed']
            print('  at %.2f m/s: play it at %.2fx%s; left at 1x the feet skate %.2f m/s'
                  % (speed, k, '' if 0.6 <= k <= 1.8 else ', too far from 1: make a gait for this speed', abs(speed - r['speed'])))


if __name__ == '__main__': main(sys.argv[1:])

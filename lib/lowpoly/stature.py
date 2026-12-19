"""Stature: an anatomically based Height option for a rigged character, and the same re-proportioning baked into a model.

Height is not a uniform scale. Among adults of one sex each body segment grows with stature by its own allometric
exponent e (segment = k * stature^e, the slope of log segment on log stature, = r * CV_segment / CV_stature):
  - the legs take more than their share of extra stature (e about 1.25: they are the most variable part of stature);
  - the head hardly changes (e about 0.3: head height has a low correlation with stature and a small spread);
  - the trunk and neck fall between (about 0.9), the arms near 1, hands and feet a little under (0.75-0.85);
  - breadths scale less than lengths (biacromial and hip breadth about 0.55), and limb and trunk girths, with weight
    going about as stature squared (BMI independent of stature), about 0.5.
SEGMENTS below holds these per bone (by base name, the _L / _R stripped); the rules and the survey numbers are in
skills/lowpoly-characters/references/body.md, "Height". A bone not named takes its parent's map
(muscle helpers); GEAR bones (weapon mounts) scale uniformly with the stature, gear made to its wielder's size:
not stretched with the hand's own proportions, and a staff
planted on the ground still reaches it from a fist that is lower or higher (kept rigid, the short shaman's staff went 8 cm
into the ground).

How it is applied. Each bone gets a linear map in the bind pose, M_b = g I + (l - g) a a^T (its length scale l along its
axis a, toward its main child, and its girth scale g across). A vertex moves by the blend of its bones' maps,
p' = sum_k w_k (J'_b + M_b (p - J_b)), with the weights it has, so joints stay smooth; a child's joint follows its parent's
map, J'_c = J'_p + M_p (J_c - J_p); morph deltas go through the same blended map; the soles are put back on the ground.
In the clips the rotations are kept, a child's keyed translation goes through its parent's map, and the root's keyed
offsets (bob, travel) scale with the hip height, so planted feet stay planted. The character page does exactly this live
(a 'skeleton' option: the maps applied before skinning), so one rig serves every height and every clip, morph target and
worn layer follows it; bake() writes the same thing into a model for engines and for the checks.

Calibration: the exponents above are multiplied by one factor per end, found so the model's measured stature lands
exactly on mean * (1 + SD * CV) (a big-headed model needs more from the rest of the body to reach the same stature).

Usage (or `lp height <model.gltf> [--bake value --out out.gltf] [--character file] [--option id]`):
  python -I stature.py option <model.gltf> [sd_lo sd_hi [cv]]     the option JSON for <model>.character.json (stdout)
  python -I stature.py bake <model.gltf> <value -1..1> <out.gltf> [character.json [option id [ground model]]]
Standard library only."""
import sys as _sys  # _usage_guard
if __name__ == '__main__' and (len(_sys.argv) < 3 or _sys.argv[1] in ('-h', '--help')):
    print(__doc__); _sys.exit(0 if _sys.argv[1:2] in (['-h'], ['--help']) else 2)
import base64, json, math, os, struct

CV = 0.040             # adult male stature SD / mean (ANSUR II men 1756 mm, SD 69: 3.9 %; NHANES 2015-18 men: 4.3 %)
SD_RANGE = 2.5         # the slider's ends: about the 0.6th and 99.4th percentiles
# per bone base name: (length exponent, girth exponent); see the module docstring and lowpoly-characters body.md
SEGMENTS = {
    'root': (0.90, 0.55), 'spine': (0.90, 0.50), 'chest': (0.90, 0.50), 'neck': (0.90, 0.50),
    'head': (0.30, 0.30), 'jaw': (0.30, 0.30),
    'clav': (0.55, 0.50), 'arm': (0.95, 0.50), 'fore': (0.90, 0.50),
    'hand': (0.75, 0.60), 'fingers': (0.75, 0.60), 'fingers2': (0.75, 0.60),
    'thumb': (0.75, 0.60), 'thumb2': (0.75, 0.60), 'thumb3': (0.75, 0.60),
    'thigh': (1.20, 0.50), 'shin': (1.30, 0.50), 'foot': (0.85, 0.60), 'toe': (0.85, 0.60)}
# below the median the limbs between creases keep their bind girth-to-length ratio (girth exponent = length exponent):
# at girth 0.5 a short body's elbows and knees are relatively thicker and the crease topology folds them into each other
# (a goblin at -2.5 SD: elbow 6 -> 10 crossing triangles in the run, knee 0 -> 5 in the spar; with this, back to the bind
# build's numbers). A mesh limit, not anatomy: the anatomical exponent is in SEGMENTS, and crease_safe=False uses it
CREASE_LIMBS = ('arm', 'fore', 'thigh', 'shin')
GEAR = ('grip',)       # weapon mounts: a uniform scale by the stature ratio (gear made to its wielder)
UNIFORM = ('head', 'jaw')

base_name = lambda n: n[:-2] if n.endswith(('_L', '_R')) else n


# ---------------------------------------------------------------- small maths
def _qmul(a, b):
    ax, ay, az, aw = a; bx, by, bz, bw = b
    return (aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz)


def _qrot(q, v):
    x, y, z, w = q; vx, vy, vz = v
    tx, ty, tz = 2 * (y * vz - z * vy), 2 * (z * vx - x * vz), 2 * (x * vy - y * vx)
    return (vx + w * tx + y * tz - z * ty, vy + w * ty + z * tx - x * tz, vz + w * tz + x * ty - y * tx)


_conj = lambda q: (-q[0], -q[1], -q[2], q[3])
I3 = (1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0)          # 3x3 matrices row-major, 9 floats


def mv(m, v): return (m[0] * v[0] + m[1] * v[1] + m[2] * v[2], m[3] * v[0] + m[4] * v[1] + m[5] * v[2],
                      m[6] * v[0] + m[7] * v[1] + m[8] * v[2])


def mmul(a, b): return tuple(sum(a[r * 3 + k] * b[k * 3 + c] for k in range(3)) for r in range(3) for c in range(3))


def minv(m):
    a, b, c, d, e, f, g, h, i = m
    A_, B_, C_ = e * i - f * h, f * g - d * i, d * h - e * g; det = a * A_ + b * B_ + c * C_
    return (A_ / det, (c * h - b * i) / det, (b * f - c * e) / det, B_ / det, (a * i - c * g) / det, (c * d - a * f) / det,
            C_ / det, (b * g - a * h) / det, (a * e - b * d) / det)


def mT(m): return (m[0], m[3], m[6], m[1], m[4], m[7], m[2], m[5], m[8])


def uniaxial(a, l, g):
    """length scale l along unit axis a, girth scale g across it"""
    return tuple(g * (1.0 if r == c else 0.0) + (l - g) * a[r] * a[c] for r in range(3) for c in range(3))


# ---------------------------------------------------------------- the rig
def bind(A):
    """each bone's inverse-bind rotation and its joint in the bind pose (from the inverse bind matrices)"""
    iq, J = [], []
    for b in range(len(A['bones'])):
        q, p = tuple(A['inv'][b * 7:b * 7 + 4]), tuple(A['inv'][b * 7 + 4:b * 7 + 7])
        r = _qrot(_conj(q), p); iq.append(q); J.append((-r[0], -r[1], -r[2]))
    return iq, J


def axes(A):
    """each bone's axis, toward its main child: of the children that have children of their own (else of all), the one
    that best continues the line from the parent's joint (the root: up). A bone with no child: its parent's line.
    So the chest points at the neck (not a clavicle), the hand at the fingers (not the thumb or a weapon mount), the
    thigh at the shin (not a muscle helper)."""
    _, J = bind(A); par = A['parent']; NB = len(J)
    kids = [[c for c in range(NB) if par[c] is not None and par[c] >= 0 and par[c] == b and c != b] for b in range(NB)]
    unit = lambda v: (lambda l: tuple(x / l for x in v) if l > 1e-9 else (0.0, 1.0, 0.0))(math.sqrt(sum(x * x for x in v)))
    sub = lambda a, b: tuple(a[k] - b[k] for k in range(3))
    out = []
    for b in range(NB):
        p = par[b]; cont = unit(sub(J[b], J[p])) if p is not None and p >= 0 and p != b else (0.0, 1.0, 0.0)
        ks = [c for c in kids[b] if kids[c]] or kids[b]
        if not ks: out.append(cont); continue
        best = max(ks, key=lambda c: sum(x * y for x, y in zip(unit(sub(J[c], J[b])), cont)))
        out.append(unit(sub(J[best], J[b])))
    return out


def maps(A, factors):
    """factors {bone name or base name: (length, girth)} -> one 3x3 map per bone (a bone not named: its parent's map;
    a named UNIFORM bone: its length scale in every direction)"""
    names = A['bones']; par = A['parent']; ax = axes(A); out = [None] * len(names)

    def get(b):
        if out[b] is not None: return out[b]
        n = names[b]; f = factors.get(n, factors.get(base_name(n)))
        if f is None:
            p = par[b]; out[b] = get(p) if p is not None and p >= 0 and p != b else I3
        elif base_name(n) in UNIFORM: out[b] = uniaxial(ax[b], f[0], f[0])
        else: out[b] = uniaxial(ax[b], f[0], f[1])
        return out[b]
    for b in range(len(names)): get(b)
    return out


def factors_at(dS, k=1.0, table=None, crease_safe=True):
    """{base name: (length, girth)} for a relative stature change dS (-0.1 = 10 % shorter), the exponents times k"""
    t = SEGMENTS if table is None else table
    ge = lambda n, e: e[0] if crease_safe and dS < 0 and n in CREASE_LIMBS else e[1]
    f = {n: ((1 + dS) ** (k * e[0]), (1 + dS) ** (k * ge(n, e))) for n, e in t.items()}
    for n in GEAR: f[n] = (1 + dS, 1 + dS)
    return f


def option_maps(A, opt, value):
    """the per-bone maps an option's value sets, as the page computes them: I + |value| (M_end - I)"""
    if not value: return [I3] * len(A['bones'])
    end = maps(A, {n: tuple(f) for n, f in opt['below' if value < 0 else 'above'].items()}); w = min(1.0, abs(value))
    return [tuple(I3[k] + (m[k] - I3[k]) * w for k in range(9)) for m in end]


# ---------------------------------------------------------------- applying the maps
def _verts(A):
    s = A['subs'][0]; raw = base64.b64decode(s['v'])
    return [list(struct.unpack_from('<16f', raw, k * 64)) for k in range(len(raw) // 64)]


def _joints_after(A, M):
    _, J = bind(A); par = A['parent']; NB = len(J); Jn = [None] * NB

    def get(b):
        if Jn[b] is None:
            p = par[b]
            if p is None or p < 0 or p == b: Jn[b] = J[b]
            else: d = mv(M[p], tuple(J[b][k] - J[p][k] for k in range(3))); Jn[b] = tuple(get(p)[k] + d[k] for k in range(3))
        return Jn[b]
    for b in range(NB): get(b)
    return J, Jn


def _move(v, J, Jn, M):
    out = [0.0, 0.0, 0.0]
    for k in range(4):
        w = v[8 + k]
        if w <= 0: continue
        b = int(round(v[12 + k])); d = mv(M[b], (v[0] - J[b][0], v[1] - J[b][1], v[2] - J[b][2]))
        for c in range(3): out[c] += w * (Jn[b][c] + d[c])
    return out


def ground_lift(A, M):
    """how far the re-proportioned body is raised so its lowest point is where it was (the soles on the ground)"""
    J, Jn = _joints_after(A, M); V = _verts(A)
    return min(v[1] for v in V) - min(_move(v, J, Jn, M)[1] for v in V)


def measure(A, M=None):
    """the stature (top minus bottom of the bind pose) after the maps"""
    V = _verts(A)
    if M is None: ys = [v[1] for v in V]
    else: J, Jn = _joints_after(A, M); ys = [_move(v, J, Jn, M)[1] for v in V]
    return max(ys) - min(ys)


def bake(A, M, ground=None):
    """a copy of model A re-proportioned by the per-bone maps M: mesh, normals, morph deltas, rest pose, inverse binds and
    the clips' translation keys. ground: the model whose soles set the lift (the bare body when A wears gear that might
    hang below its feet; default A itself). The same arithmetic as the character page's skeleton option."""
    iq, J = bind(A); _, Jn = _joints_after(A, M); par = A['parent']; NB = len(J)
    lift = ground_lift(ground if ground is not None else A, M)
    Jn = [(j[0], j[1] + lift, j[2]) for j in Jn]
    Mi = [mT(minv(m)) for m in M]
    s = A['subs'][0]; V = _verts(A); NV = len(V); NEWV, BM = [], []
    for v in V:
        p = _move(v, J, Jn, M); n = [0.0, 0.0, 0.0]; Mb = [0.0] * 9
        for k in range(4):
            w = v[8 + k]
            if w <= 0: continue
            b = int(round(v[12 + k])); nn = mv(Mi[b], v[3:6])
            for c in range(3): n[c] += w * nn[c]
            for c in range(9): Mb[c] += w * M[b][c]
        l = math.sqrt(sum(c * c for c in n)) or 1.0
        NEWV.append(p + [c / l for c in n] + v[6:]); BM.append(Mb)
    s2 = dict(s); s2['v'] = base64.b64encode(b''.join(struct.pack('<16f', *v) for v in NEWV)).decode()
    morphs = []
    for m in s.get('morphs', []):
        d = struct.unpack('<%df' % (3 * NV), base64.b64decode(m['d'])); nd = []
        for k in range(NV): nd += mv(BM[k], d[3 * k:3 * k + 3])
        morphs.append(dict(m, d=base64.b64encode(struct.pack('<%df' % len(nd), *nd)).decode()))
    if morphs: s2['morphs'] = morphs
    rest = list(A['rest']); inv = list(A['inv'])
    wq = [_conj(q) for q in iq]                                   # each bone's world rotation in the bind pose
    local = lambda p_, t: _qrot(iq[p_], mv(M[p_], _qrot(wq[p_], t)))   # a child's translation through its parent's map
    roots = [b for b in range(NB) if par[b] is None or par[b] < 0 or par[b] == b]
    scale = {}
    for b in range(NB):
        p = par[b]
        if b in roots: t = Jn[b]; scale[b] = (J[b][1] + lift) / J[b][1] if abs(J[b][1]) > 1e-3 else 1.0
        else: t = local(p, rest[b * 7 + 4:b * 7 + 7])
        rest[b * 7 + 4:b * 7 + 7] = list(t)
        r = _qrot(iq[b], Jn[b]); inv[b * 7 + 4:b * 7 + 7] = [-r[0], -r[1], -r[2]]
    anims = {}
    for name, c in A.get('anims', {}).items():
        raw = base64.b64decode(c['k']); f = list(struct.unpack('<%df' % (len(raw) // 4), raw)); p = 0
        for b in range(NB):
            nr, npos = int(f[p]), int(f[p + 1]); p += 2 + 5 * nr
            r0 = A['rest'][b * 7 + 4:b * 7 + 7]
            for _ in range(npos):
                t = f[p + 1:p + 4]
                if b in roots: f[p + 1:p + 4] = [rest[b * 7 + 4 + k] + scale[b] * (t[k] - r0[k]) for k in range(3)]
                else: f[p + 1:p + 4] = list(local(par[b], t))
                p += 4
        anims[name] = dict(c, k=base64.b64encode(struct.pack('<%df' % len(f), *f)).decode())
    B = dict(A); B['subs'] = [s2] + list(A['subs'][1:]); B['rest'] = rest; B['inv'] = inv; B['anims'] = anims
    return B


# ---------------------------------------------------------------- the option
def height_option(A, sd_lo=-SD_RANGE, sd_hi=SD_RANGE, cv=CV, id='height', label='Height', default=0.0, table=None,
                  digits=2, crease_safe=True):
    """the character file's Height option for model A (its stature is the median): per-bone (length, girth) factors at
    each end, calibrated so the stature is exactly median * (1 + SD * cv) there, and the stature readout"""
    S0 = measure(A); ends = {}
    for key, sd in (('below', sd_lo), ('above', sd_hi)):
        dS = sd * cv; target = S0 * (1 + dS)
        lo, hi = 0.5, 2.0                                       # the multiplier on the exponents: bisect (stature is monotone in it)
        for _ in range(30):
            k = (lo + hi) / 2; S = measure(A, maps(A, factors_at(dS, k, table, crease_safe)))
            if (S < target) == (dS > 0): lo = k
            else: hi = k
        k = (lo + hi) / 2; f = factors_at(dS, k, table, crease_safe)
        named = {n: [round(x, 5) for x in f[n]] for n in sorted(f)}
        ends[key] = {'factors': named, 'k': k, 'stature': measure(A, maps(A, f)), 'sd': sd}
    return {'id': id, 'label': label, 'type': 'skeleton', 'min': -1.0, 'max': 1.0, 'default': default,
            'below': ends['below']['factors'], 'above': ends['above']['factors'],
            'scale': [round(ends['below']['stature'], 4), round(S0, 4), round(ends['above']['stature'], 4)], 'unit': ' m',
            'digits': digits, 'sd': [sd_lo, sd_hi], 'cv': cv, 'calibration': [round(ends['below']['k'], 4), round(ends['above']['k'], 4)],
            'min_label': 'short (%+.1f SD)' % sd_lo, 'max_label': 'tall (%+.1f SD)' % sd_hi,
            'note': ('stature from %+.1f to %+.1f SD of adult variation (SD = %.1f %% of the median), by segment: the legs '
                     'take the most, the trunk and arms about their share, the head almost none; breadths and girths less '
                     'than lengths' % (sd_lo, sd_hi, cv * 100))}


def segment_table(A, opt):
    """per segment: the length and girth factor at each end (for a report)"""
    rows = []
    for n in sorted(set(base_name(b) for b in A['bones'])):
        lo = opt['below'].get(n); hi = opt['above'].get(n)
        if lo and hi: rows.append((n, lo[0], hi[0], lo[1], hi[1]))
    return rows


if __name__ == '__main__':
    sys = _sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from lowpoly import gltf_io
    cmd = sys.argv[1]; A, tex = gltf_io.read_gltf(sys.argv[2])
    if cmd == 'option':
        a = [float(x) for x in sys.argv[3:6]]
        o = height_option(A, *(a[:2] or [-SD_RANGE, SD_RANGE]), *(a[2:3] or [CV]))
        print(json.dumps(o, indent=1))
    elif cmd == 'bake':
        val = float(sys.argv[3]); out = sys.argv[4]
        if len(sys.argv) > 5:
            cfg = json.load(open(sys.argv[5], encoding='utf-8')); oid = sys.argv[6] if len(sys.argv) > 6 else 'height'
            opt = next(o for o in cfg['options'] if o['id'] == oid)
        else: opt = height_option(A)
        G = gltf_io.read_gltf(sys.argv[7])[0] if len(sys.argv) > 7 else None
        B = bake(A, option_maps(A, opt, val), ground=G)
        gltf_io.write_gltf(B, out, tex if isinstance(tex, str) or tex is None else tex[0])
        print('baked %s at %+.2f: stature %.3f m -> %s' % (sys.argv[2], val, measure(B), out))
    else: raise SystemExit('unknown command %r (option or bake)' % cmd)

"""Hair from a reference: any length, as the era built it (skills/lowpoly-characters/references/hair.md).

A hairstyle is a few TIERS of CLUMP COLUMNS. Each column is a strand line traced over the scalp along the comb direction
and then down under gravity, kept off the skin and the body; neighbouring lines alternate between clump centres and
clump edges, so every clump ends in its own tip and the gaps between clumps are notches. A tier is a closed slab
(outer and inner surface, tapering to nothing at the root, the tip and its open ends). UVs are in FLOW SPACE: u across
the clumps, v from the root (0) to the tip (1), so one painted strand SWATCH (paint_swatch) serves the whole hairstyle and
its clumps line up with the geometry's tips. Standard library and Pillow only.

    body = Body(P, F, bone_of_vertex, head_centre)      # the skin to stay off (arms left out)
    H = build(body, spec)                               # {'P', 'F', 'UV', 'N', 'outer'} in swatch UV (0..1)
    img = paint_swatch(spec, W, H_px, base_rgb)          # the swatch, its outer band above its inner band

The spec (a dict; spec_from_reference in tools/hair_ref.py drafts one from a photo):
  part        'centre' | 'side' | 'back' (no part: swept back from the hairline)
  part_x      the part's offset from the midline, m (side part: + is the character's left)
  hairline    {'front': phi of the front hairline from the crown, deg; 'temple': phi at the temple; 'side': how far
              below the temple the hairline runs down in front of the ear; 'temple_th', 'sideburn': the temple's and
              the sideburn's angle round from the front, deg}
  sides       (part 'back') the share of the columns seeded down each side in front of the ear, combed back over it;
              'front_fall' 0..1 how far the lower of them turn to fall forward in front of the shoulders instead
  length      end heights in HEAD UNITS (0 at the chin, 1 at the crown; below the chin negative), by where the
              line hangs: {'front', 'side', 'back'}; interpolated round the head
  tips        clump columns round the head (each ends in a tip); 'tip' the tip's length and 'notch' the notch's
              rise, head units; 'jitter' 0..1 random spread of both
  volume      standoff off the skin, m: {'top', 'side'}; 'thick' the slab's thickness, m
  comb        how far (m) a line follows its comb direction before gravity takes it; 'lift' (m) a swept front's rise
  flare       outward drift of the hanging part, m per m of fall
  wave        {'amp': m, 'period': m along the strand, 'from': 0..1 of the length where it starts}
  tiers       [{'length': shift of the end, head units (+ shorter), 'standoff': m less than the top tier,
                'shift': 0..1 of a column, 'theta': [from, to] deg round the head (0 the front), 'tips': n or None,
                'locks': -1 | 1 (face-framing locks on the right | left: columns from the temple down the sideburn,
                combed forward to fall in front of the shoulder; give a negative standoff to lie over the rest)}]
  rows        the most rows along a line; 'rows_min' the fewest. Rows go where the lines bend: 'bend' degrees of
              turn per row, and at least one row per 'row_len' head heights of straight run (measured low-poly hair
              meshes turn a median of ~20 degrees per edge). The slab has an inner surface only where it hangs free of the
              skull (over the skull the head is its inside, as in a closed low-poly head), skipping a row where its lines turn less than 'inner_bend' degrees; 'spacing' 0..1 how uneven the
              columns' widths are; 'ridge' (m) how far each clump's centre stands out of its edges; 'clear' (m) the least gap between any
              face's middle and the skull; 'under_band' True to paint the underside from the swatch's own dark band
              (a colour seam where it meets the outer surface); 'shoulder_gap' (m) how far lines hanging below the chin keep in
              front of or behind the body (the slab's centre: its inner face lies half its thickness nearer); below the
              shoulders' top they are draped onto it, not left floating; 'taper' (0..1) how far each part is drawn toward its own middle over its
              lower length; 'front_width' (m) how wide a part in front of the shoulder lies across the collarbone, 'front_x' (m) how far
              from the middle it lies there (it flares out to it from the ear down: the face framed in an A); 'split_below' (m)
              how far below the chin a line must end to be split into a front or back part (shorter hair rests on the
              shoulders: a line that reaches one ends there)
  swatch      painting: 'clumps' across (one per column), 'locks' per clump, 'sheet' (v where the locks start to
              separate: a smooth sheet above), 'contrast', 'strands', 'masses', 'highlight' (v, width, strength), 'root_dark',
              'ends' (v where an end colour starts, its multiplier), 'under' (the inner surface's value)
"""
import math, random

def add(a, b): return tuple(x + y for x, y in zip(a, b))
def sub(a, b): return tuple(x - y for x, y in zip(a, b))
def mul(a, s): return tuple(x * s for x in a)
def dot(a, b): return sum(x * y for x, y in zip(a, b))
def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def norm(a):
    l = math.sqrt(dot(a, a)) or 1.0; return tuple(x / l for x in a)
def lerp(a, b, t): return a + (b - a) * t
def smooth(e0, e1, x):
    if e0 == e1: return 1.0 if x >= e1 else 0.0
    t = min(1.0, max(0.0, (x - e0) / (e1 - e0))); return t * t * (3 - 2 * t)
def interp(tab, t):
    if t <= tab[0][0]: return tab[0][1]
    for (a, va), (b, vb) in zip(tab, tab[1:]):
        if a <= t <= b: return lerp(va, vb, (t - a) / ((b - a) or 1.0))
    return tab[-1][1]

DEFAULT = dict(part='centre', part_x=0.0, sides=0.15, front_fall=0.0, hairline=dict(front=52.0, temple=62.0, side=46.0, temple_th=70.0, sideburn=80.0),
               length=dict(front=0.0, side=-0.2, back=-0.3), tips=16, tip=0.05, notch=0.03, jitter=0.35,
               volume=dict(top=0.012, side=0.009), thick=0.008, comb=0.06, lift=0.0, flare=0.04,
               wave=dict(amp=0.0, period=0.08, start=0.5), tiers=[dict(length=0.0, standoff=0.0, shift=0.0)],
               rows=10, rows_min=3, bend=30.0, row_len=0.6, ridge=0.005, inner_bend=8.0, clear=0.003, under_band=False, shoulder_gap=0.006, taper=0.0, front_width=0.07, front_x=0.11, split_below=0.15, spacing=0.5, seed=7,
               swatch=dict(clumps=6, locks=3, sway=0.16, sheet=0.35, contrast=0.35, strands=0.45, masses=0.15, highlight=(0.18, 0.10, 0.45), root_dark=0.25,
                           ends=(1.0, 1.0), under=0.5, wave_shade=0.18))


def merged(spec):
    out = dict(DEFAULT); out.update(spec or {})
    for k in ('hairline', 'length', 'volume', 'wave', 'swatch'):
        d = dict(DEFAULT[k]); d.update((spec or {}).get(k, {})); out[k] = d
    return out


class Body:
    """The skin to keep the hair off: triangles (no arms), the head's centre, the chin and crown heights.
    P: positions; F: triangles; bone: each vertex's main bone name; C: the head's centre (inside the skull)."""
    def __init__(self, P, F, bone, C, arms=('arm', 'fore', 'hand', 'finger', 'thumb', 'bic', 'flx', 'axl', 'grip'), alts=()):
        self.P, self.C = P, C
        # the body's front and back (arms included) per 1 cm cell of x and y, the widest over the body's morphed shapes
        # (alts: other position lists, such as a muscular build): long hair hangs in front of it or behind it
        self.zf, self.zb = {}, {}
        for Q in (P,) + tuple(alts):
            for f in F:
                a, b, c = Q[f[0]], Q[f[1]], Q[f[2]]
                if max(a[1], b[1], c[1]) < 0.7: continue
                n_ = max(2, int(max(math.dist(a, b), math.dist(b, c), math.dist(a, c)) / 0.006) + 1)
                for i in range(n_ + 1):
                    for j in range(n_ + 1 - i):
                        q = add(add(mul(a, i / n_), mul(b, j / n_)), mul(c, (n_ - i - j) / n_))
                        k_ = (int(math.floor(q[0] * 100)), int(math.floor(q[1] * 100)))
                        if q[2] > self.zf.get(k_, -9): self.zf[k_] = q[2]
                        if q[2] < self.zb.get(k_, 9): self.zb[k_] = q[2]
        keep = [f for f in F if not any(any(bone[i].startswith(a) for a in arms) for i in f)]
        self.head = [f for f in keep if all(bone[i] == 'head' for i in f)]
        self.tris = keep
        ys = [P[i][1] for f in self.head for i in f]
        self.crown = max(ys)
        # the chin: the lowest head vertex in front (z past the centre by 6 cm)
        self.chin = min(P[i][1] for f in self.head for i in f if P[i][2] > C[2] + 0.06)
        self.unit = self.crown - self.chin
        # horizontal rays: triangles bucketed by height (1 cm), with the body's axis (z centre) by height
        self.band = {}
        for f in keep:
            y0 = min(P[i][1] for i in f); y1 = max(P[i][1] for i in f)
            for b in range(int(math.floor(y0 * 100)), int(math.floor(y1 * 100)) + 1): self.band.setdefault(b, []).append(f)
        self.zax = {}
        for b, fs in self.band.items():
            zs = [P[i][2] for f in fs for i in f]; self.zax[b] = (min(zs) + max(zs)) / 2

    def y_of(self, u): return self.chin + u * self.unit            # head units to metres

    def drape(self, q, side, gap, reach=0.06):
        """q kept gap in front of the body (side 1) or behind it (-1). Below the top of the shoulders it is also drawn
        onto the body when within reach (hair lies on the collarbone, the chest and the back, it does not float over
        them), and over the shoulders' top from 2 cm below the chin; behind the nape it only keeps clear (it hangs from
        the head there)"""
        fr, bk = self.depth(q[0], q[1], 0.006, 0.008)
        if fr is None: return q
        t = fr + gap if side > 0 else bk - gap; d = (q[2] - t) * side       # (how far out past the target)
        lies = q[1] < self.chin - 0.05 or (q[1] < self.chin - 0.02 and abs(q[0]) > 0.05)   # (the nape alone hangs free)
        if d < 0 or (lies and d < reach): return (q[0], q[1], t)
        return q

    def depth(self, x, y, reach=0.03, look=0.04):
        """the body's frontmost and backmost z near (x, y): over x +- reach and from y down to y - look (so a line
        moves in front of or behind the shoulder before it reaches it). None where there is no body"""
        fr, bk = None, None
        for i in range(int(math.floor((x - reach) * 100)), int(math.floor((x + reach) * 100)) + 1):
            for j in range(int(math.floor((y - look) * 100)), int(math.floor(y * 100)) + 1):
                if (i, j) in self.zf:
                    fr = self.zf[i, j] if fr is None else max(fr, self.zf[i, j]); bk = self.zb[i, j] if bk is None else min(bk, self.zb[i, j])
        return fr, bk

    def _ray(self, o, d, tris):
        best = None; P = self.P
        for f in tris:
            a, b, c = P[f[0]], P[f[1]], P[f[2]]
            e1, e2 = sub(b, a), sub(c, a); pv = cross(d, e2); det = dot(e1, pv)
            if abs(det) < 1e-12: continue
            tv = sub(o, a); u = dot(tv, pv) / det
            if u < -1e-6 or u > 1 + 1e-6: continue
            qv = cross(tv, e1); v = dot(d, qv) / det
            if v < -1e-6 or u + v > 1 + 1e-6: continue
            t = dot(e2, qv) / det
            if t > 0 and (best is None or t > best): best = t
        return best

    def radial(self, d):                                           # the skull's outermost skin along d from C
        return self._ray(self.C, d, self.head)

    def axis(self, y):
        b = int(math.floor(y * 100)); return (0.0, y, self.zax.get(b, self.C[2]))

    def horizontal(self, p):                                       # the body's outermost skin from its axis toward p
        A = self.axis(p[1]); d = (p[0] - A[0], 0.0, p[2] - A[2]); l = math.hypot(d[0], d[2])
        if l < 1e-6: return None, None
        d = (d[0] / l, 0.0, d[2] / l); b = int(math.floor(p[1] * 100))
        return self._ray(A, d, self.band.get(b, [])), d

    def push(self, p, off):
        """p moved out until it is at least off from the skin: radially from the head's centre over the skull, and
        horizontally from the body's axis (neck, shoulders, back) everywhere"""
        d = norm(sub(p, self.C))
        if p[1] > self.chin - 0.01:
            t = self.radial(d)
            if t is not None and math.dist(p, self.C) < t + off: p = add(self.C, mul(d, t + off))
        t, dh = self.horizontal(p)
        if t is not None:
            A = self.axis(p[1]); r = math.hypot(p[0] - A[0], p[2] - A[2])
            if r < t + off: p = (A[0] + dh[0] * (t + off), p[1], A[2] + dh[2] * (t + off))
        return p

    def normal(self, p):                                           # outward: from C over the skull, from the axis below
        if p[1] >= self.C[1]: return norm(sub(p, self.C))
        A = self.axis(p[1]); h = norm((p[0] - A[0], 0.0, p[2] - A[2]))
        t = smooth(self.C[1], self.C[1] - 0.06, p[1]); r = norm(sub(p, self.C))
        return norm(tuple(lerp(r[k], h[k], t) for k in range(3)))


def _sph(theta, phi):
    th, ph = math.radians(theta), math.radians(phi)
    return (math.sin(ph) * math.sin(th), math.cos(ph), math.sin(ph) * math.cos(th))


def _skin_point(body, d, off):
    t = body.radial(d) or 0.09
    return add(body.C, mul(d, t + off))


def _tangent(v, n):
    return sub(v, mul(n, dot(v, n)))


def seeds(body, S):
    """the strand lines' starts round the head, in order from the front on the right (-x) round the back to the front on
    the left: (position, comb direction, side). Lines alternate edge, centre, edge ... so a run of n columns has 2n + 1"""
    n = S['_n']; part = S['part']; hl = S['hairline']; out = []
    vol = S['volume']['top']
    if S.get('_locks'):
        # face-framing locks (a tier with 'locks': -1 right, 1 left): a few columns from the temple down the sideburn,
        # combed forward and down, so they fall in front of the shoulder over the rest (whatever the part)
        side = S['_locks']; m = n[-1] + n[1]; cols = []
        for k in range(m):
            t = (k + 0.5 + S['spacing'] * (S['_rnd'].random() - 0.5)) / m
            ph = lerp(hl['temple'] - 4.0, hl['temple'] + 26.0, t); th = side * lerp(hl.get('temple_th', 70.0) - 6.0, hl.get('sideburn', 80.0), t)
            d = _sph(th, ph); p = _skin_point(body, d, vol); nrm = norm(sub(p, body.C))
            cols.append((p, norm(_tangent((side * lerp(0.10, 0.70, t), -0.55, lerp(0.85, 0.35, t)), nrm))))   # (fanned: a ribbon, not a string)
        return cols if side < 0 else cols[::-1]
    if part in ('centre', 'side'):
        # the part runs from the front hairline to the crown; the crown's fan turns the lines from sideways to backward
        px = S['part_x']
        th_part = math.degrees(math.atan2(px, 0.09))
        for side in (-1, 1):
            m = n[side]; k_part = max(2, int(round(m * 0.55))); k_fan = m - k_part
            pts = []
            for k in range(k_part):                                # along the part, front to back
                s = (k + 0.5 + S['_shift'] + S['spacing'] * (S['_rnd'].random() - 0.5)) / k_part; ph = lerp(hl['front'], 8.0, s)
                d = _sph(th_part, ph); p = _skin_point(body, d, vol)
                nrm = norm(sub(p, body.C)); along = norm(_tangent(sub(_skin_point(body, _sph(th_part, ph + 2.0), vol), p), nrm))
                comb = norm(cross(nrm, along)); comb = comb if comb[0] * side > 0 else mul(comb, -1.0)
                comb = norm(add(comb, mul(along, lerp(-0.45, 0.30, s))))   # (forward at the front, framing the face; back behind)
                pts.append((p, comb))
            crown = _skin_point(body, _sph(180.0, 12.0), vol)
            for k in range(k_fan):                                 # the fan round the crown, sideways to backward
                a = math.radians(lerp(100.0, 178.0, (k + 0.5 + S['_shift'] + S['spacing'] * (S['_rnd'].random() - 0.5)) / k_fan) if k_fan > 1 else 140.0)
                d = norm((side * math.sin(a), 0.0, math.cos(a)))
                nrm = norm(sub(crown, body.C)); comb = norm(_tangent(d, nrm))
                pts.append((add(crown, mul(comb, 0.008)), comb))
            if side > 0: pts = pts[::-1]                         # (the open ends at the front)
            out.append(pts)
        right, left = out
        cols = right + left                                        # right front ... back ... left front
        return cols
    else:
        # swept back: seeds along the whole hairline the hair leaves, in order round the face: up the right side in front
        # of the ear (sideburn to temple), across the forehead, down the left side. The front ones are combed back and
        # up; the side ones straight back, over the ear (or the temples and the sides above the ears stay bare)
        m = n[-1] + n[1]; k_s = max(2, int(round(m * S['sides'])))   # (k_s of the m columns down each side)
        m_f = max(2, m - 2 * k_s); cols = []
        def jit(k, cnt): return (k + 0.5 + S['_shift'] + S['spacing'] * (S['_rnd'].random() - 0.5)) / cnt
        ph_lo = hl['temple'] + hl.get('side', 46.0)                          # the sideburn's lower end (deg from the crown)
        for side in (-1, 1):
            pts = []
            for k in range(k_s):
                ph = lerp(ph_lo, hl['temple'] + 6.0, jit(k, k_s)); th = side * lerp(hl.get('sideburn', 80.0), hl.get('temple_th', 70.0), (ph_lo - ph) / max(1.0, ph_lo - hl['temple']))
                d = _sph(th, ph); p = _skin_point(body, d, vol); nrm = norm(sub(p, body.C))
                # the side of the sheet: combed back at the temple, falling forward in front of the shoulder lower down
                # (as low-poly long hair is built: one curtain whose sides frame the face, never separate ribbons)
                t_ = jit(k, k_s); w = S['front_fall'] * smooth(0.0, 0.55, 1.0 - t_)
                # (fanned: from the sideburn toward the neck, from the temple out over the shoulder's front, so the
                # part in front of the shoulder is a few clumps wide, not a string)
                comb = add(mul((side * 0.10, -0.05, -1.0), 1.0 - w), mul((side * lerp(-0.12, 0.45, t_), -1.0, 0.12), w))
                pts.append((p, norm(_tangent(comb, nrm))))
            if side > 0: pts = pts[::-1]                           # (left: temple down to the sideburn)
            if side < 0: cols += pts
            else: side_left = pts
        for k in range(m_f):
            th = lerp(-hl.get('temple_th', 70.0) + 4, hl.get('temple_th', 70.0) - 4, jit(k, m_f)); ph = interp([(0, hl['front']), (45, hl['front'] + 4), (hl.get('temple_th', 70.0), hl['temple'])], abs(th))
            d = _sph(th, ph); p = _skin_point(body, d, vol); nrm = norm(sub(p, body.C))
            back = norm(_tangent((math.sin(math.radians(th)) * 0.35, 0.25, -1.0), nrm))
            cols.append((p, back))
        cols += side_left
    return cols


def trace(body, S, p0, comb, end_u, side=0, rest=False):
    """a strand line: it leaves the root along its comb direction and bends toward gravity a little every step (comb:
    the length over which it turns about a right angle), sliding over the skull and hanging below it, kept off the
    skin; cut where it reaches end_u (head units). side 1: kept in front of the body (the shoulders, the chest), -1:
    behind it (the shoulders, the back), 0: neither (with rest, it ends where it meets them). Returns the points, root to tip"""
    step = 0.006; pts = [p0]; p = p0; L = 0.0; d = norm(comb)
    vol_top, vol_side = S['volume']['top'], S['volume']['side']
    end_y = body.y_of(end_u); k = step / max(0.01, S['comb']) * 1.4
    for _ in range(400):
        nrm = body.normal(p)
        want = norm(add(d, (0.0, -k, 0.0)))
        if S['lift'] and L < 0.05: want = norm(add(want, mul(nrm, S['lift'] * (1.0 - L / 0.05) * 8)))
        if p[1] > body.C[1] - 0.02:                              # over the skull: along it
            tw = _tangent(want, nrm)
            if math.sqrt(dot(tw, tw)) > 0.15: want = norm(tw)
        else:                                                    # hanging: drifting out a little (flare)
            want = norm(add(want, mul((nrm[0], 0.0, nrm[2]), S['flare'] * k)))
        q = add(p, mul(want, step))
        off = lerp(vol_side, vol_top, smooth(body.C[1] - 0.02, body.crown - 0.02, q[1]))
        q = body.push(q, off); q_free = q
        if rest and not side and q[1] < body.chin - 0.03:        # hair ending at the shoulders rests on them: it ends there
            fr, bk = body.depth(q[0], q[1], 0.01, 0.0)
            if fr is not None and bk - 0.004 < q[2] < fr + 0.004: break
        if side and q[1] < body.chin:                            # below the chin: in front of the shoulders or behind them
            q = body.drape(q, side, S['shoulder_gap'])
        if q[1] <= end_y:
            t = (p[1] - end_y) / max(1e-9, p[1] - q[1]); q = add(p, mul(sub(q, p), t)); pts.append(q); break
        dq = sub(q_free, p); l = math.sqrt(dot(dq, dq))           # (the heading from the free step: a push round the
        if l > 1e-6: d = mul(dq, 1.0 / l)                          # shoulder moves the line, it does not throw it outward)
        l = math.dist(q, p)
        L += l; pts.append(q); p = q
        if L > 1.2: break
    return pts


def resample(pts, rows, start_dense=0.0):
    """rows + 1 points along the line, evenly by length (with start_dense, more rows near the root)"""
    return resample_at(pts, [lerp(r / rows, (r / rows) ** 2, start_dense) for r in range(rows + 1)])


def resample_at(pts, ss):
    """points at the arc-length fractions ss (0..1) along the line; also its length"""
    cum = [0.0]
    for a, b in zip(pts, pts[1:]): cum.append(cum[-1] + math.dist(a, b))
    T = cum[-1] or 1.0; out = []
    for s in ss:
        t = s * T
        for k in range(1, len(cum)):
            if cum[k] >= t or k == len(cum) - 1:
                f = (t - cum[k - 1]) / max(1e-9, cum[k] - cum[k - 1]); out.append(add(pts[k - 1], mul(sub(pts[k], pts[k - 1]), min(1.0, f)))); break
    return out, T


def row_fractions(lines, bend, max_len, min_rows=2, max_rows=16):
    """where each line's rows go: where it BENDS, few where it runs straight. Along a line the cost of a step is its turn
    / bend (degrees per row) plus its length / max_len; rows go at equal steps of the line's own total, so a line over
    the top of the skull gets its rows there and one hanging straight gets them spread. All a tier's lines have the same
    number of rows (they are joined row to row): the most any line needs, within min_rows..max_rows. Measured low-poly hair
    meshes turn a median of about 20 degrees per edge, with about a fifth of their edges nearly flat.
    Returns one list of arc-length fractions per line"""
    NS = 60; costs = []
    for pts in lines:
        acc = [0.0] * NS
        tot_l = _length(pts)                                     # (the turn measured over 3 cm spans: the trace's small wobbles are not bends)
        q = resample_at(pts, [k / max(1, int(tot_l / 0.03)) for k in range(max(1, int(tot_l / 0.03)) + 1)])[0]
        for _ in range(3):                                       # (and smoothed: only the line's real bends count)
            q = [q[0]] + [mul(add(add(q[k - 1], q[k + 1]), mul(q[k], 2.0)), 0.25) for k in range(1, len(q) - 1)] + [q[-1]]
        cum = [0.0]
        for a, b in zip(q, q[1:]): cum.append(cum[-1] + math.dist(a, b))
        T = cum[-1] or 1.0
        for k in range(1, len(q) - 1):
            d0 = sub(q[k], q[k - 1]); d1 = sub(q[k + 1], q[k])
            l0, l1 = math.sqrt(dot(d0, d0)), math.sqrt(dot(d1, d1))
            if l0 < 1e-9 or l1 < 1e-9: continue
            ang = math.degrees(math.acos(max(-1.0, min(1.0, dot(d0, d1) / (l0 * l1)))))
            acc[min(NS - 1, int(cum[k] / T * NS))] += ang / bend
        for j in range(NS): acc[j] += T / NS / max_len
        costs.append(acc)
    n = max(min_rows, min(max_rows, int(math.ceil(max(sum(a) for a in costs)))))
    out = []
    for acc in costs:
        tot = sum(acc); ss, run, j = [0.0], 0.0, 0
        for r in range(1, n):
            want = tot * r / n
            while j < NS and run + acc[j] < want: run += acc[j]; j += 1
            f = (want - run) / acc[j] if j < NS and acc[j] > 0 else 0.0
            ss.append((j + f) / NS)
        ss.append(1.0); out.append(ss)
    return out


def _length(pts):
    return sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))


def _theta_of(body, p):
    A = body.axis(p[1]); return math.degrees(math.atan2(p[0] - A[0], p[2] - A[2]))


def sides_of(body, P):
    """each point's side of the body below the chin: 1 in front of it, -1 behind it, 0 above the chin or beside it"""
    out = []
    for p in P:
        fr, bk = body.depth(p[0], p[1], 0.01, 0.01) if p[1] < body.chin else (None, None)
        out.append(0 if fr is None else (1 if p[2] > (fr + bk) / 2 else -1))
    return out


def keep_clear(P, F, body, side, gap, passes=8):
    """the hanging faces kept gap in front of or behind the body (side per point, from sides_of): each face sampled
    across (a long flat face over a rounded back or chest sinks between its corners), its corners moved forward or
    back by the deepest sample's shortfall. Changes P in place; returns how many corners moved on the first pass"""
    first = None
    for _ in range(passes):
        moved = {}
        for f in F:
            sd = [side[i] for i in f]
            if not any(sd): continue
            s_ = max(sd, key=abs) if all(x == 0 or x == max(sd, key=abs) for x in sd) else 0
            if not s_: continue
            a, b, c = P[f[0]], P[f[1]], P[f[2]]; G = 4
            for i in range(G + 1):
                for j in range(G + 1 - i):
                    l = (i / G, j / G, (G - i - j) / G); q = add(add(mul(a, l[0]), mul(b, l[1])), mul(c, l[2]))
                    if q[1] >= body.chin: continue
                    fr, bk = body.depth(q[0], q[1], 0.005, 0.005)
                    if fr is None: continue
                    need = (fr + gap - q[2]) if s_ > 0 else (q[2] - (bk - gap))
                    if need <= 1e-4: continue
                    # (each corner moved by its share of the sample: the corner nearest a sunk middle moves most, so a
                    # face over the chest's curve is lifted where it sinks, not held a centimetre off everywhere)
                    for k, vi in enumerate(f):
                        if side[vi]: moved[vi] = max(moved.get(vi, 0.0), need * l[k] / max(l))
        if first is None: first = len(moved)
        if not moved: break
        for i, m in moved.items():
            P[i] = (P[i][0], P[i][1], P[i][2] + side[i] * m)
    return first


def _sheet(body, S, ti, L, K, P, F, UV, SURF, FIN):
    """one piece of hair from its traced lines L (points, is_centre, theta), in order across: rows, ridges, the slab
    and its faces, added to P, F, UV, SURF, FIN"""
    H_OUT = 0.76
    # waves: a sway along the outward normal growing down the strand, on the dense line (before the rows are placed)
    W = S['wave']
    if W['amp'] > 0:
        L2 = []
        for pts, centre, th in L:
            out, sacc = [pts[0]], 0.0
            for q0, q in zip(pts, pts[1:]):
                sacc += math.dist(q0, q); a_ = W['amp'] * smooth(W['start'], W['start'] + 0.15, sacc / max(1e-6, _length(pts)))
                out.append(body.push(add(q, mul(body.normal(q), a_ * math.sin(2 * math.pi * sacc / W['period']))), 0.004))
            L2.append((out, centre, th))
        L = L2
    SS = row_fractions([pts for pts, _, _ in L], S['bend'], S['row_len'] * body.unit, S['rows_min'], S['rows'])
    rows = len(SS[0]) - 1
    samp = [(resample_at(pts, ss_)[0], centre) for (pts, centre, th), ss_ in zip(L, SS)]
    # each clump rounded across: its centre line raised, its edge lines sunk (the same polygons spent on rounding, as
    # low-poly locks are ridges), growing from nothing at the root
    if S['ridge'] > 0:
        for li, (rs, centre) in enumerate(samp):
            if li in (0, len(samp) - 1): continue
            for r in range(1, len(rs)):
                k_ = S['ridge'] * smooth(0.0, 0.25, SS[li][r]) * (1.0 if centre else -0.6)
                rs[r] = add(rs[r], mul(body.normal(rs[r]), k_))
    # the slab: outer and inner surfaces round the centre curve, nothing thick at the root, the tip and the run's ends.
    # The inner surface (seldom seen: from below, inside a curtain) has fewer rows, zipped to the outer at the ends
    t0 = S['thick']; nl = len(samp)
    def turn_at(r):                                            # the lines' mean turn at row r, degrees
        t = []
        for rs, _ in samp:
            d0, d1 = sub(rs[r], rs[r - 1]), sub(rs[r + 1], rs[r]); l0, l1 = math.sqrt(dot(d0, d0)), math.sqrt(dot(d1, d1))
            if l0 > 1e-9 and l1 > 1e-9: t.append(math.degrees(math.acos(max(-1.0, min(1.0, dot(d0, d1) / (l0 * l1))))))
        return sum(t) / max(1, len(t))
    irows, last = {0, rows}, 0                                  # the inner surface skips a row only where the lines run straight
    for r in range(1, rows):                                    # (a chord across a bend would cut out through the outer one)
        if turn_at(r) > S['inner_bend'] or r - last >= 2: irows.add(r); last = r
    idx_o, idx_i = {}, {}
    for li, (rs, centre) in enumerate(samp):
        end_line = li in (0, nl - 1); prev_th = 0.0
        for r, q in enumerate(rs):
            v = SS[li][r]
            free = smooth(body.C[1] - 0.01, body.C[1] - 0.05, q[1])     # off the skull: hanging, its underside seen
            th = 0.0 if end_line or r == 0 else t0 * free * smooth(0.0, 0.10, v) * (1.0 - v) ** 0.7   # (the root and the tip come to an edge)
            nn = body.normal(q)
            anchor = r == 0 and end_line                         # each piece's two root corners sink into the scalp: its
            if anchor:                                           # edges pass through the skin, so it reads as set in,
                dr = norm(sub(q, body.C)); tr = body.radial(dr)  # not loose (a piece's own edge, its thinnest place)
                if tr is not None: q = add(body.C, mul(dr, tr - 0.003))
            idx_o[li, r] = len(P); P.append(add(q, mul(nn, th / 2))); SURF.append((ti, 'anchor' if anchor else 'outer'))
            if th > 0 and (r in irows or prev_th == 0):      # (and always the first row off the skull)
                idx_i[li, r] = len(P); P.append(add(q, mul(nn, -th / 2))); SURF.append((ti, 'inner'))
            elif th == 0 and (r in (0, rows) or end_line): idx_i[li, r] = idx_o[li, r]   # (on the skull: no inner rows
            prev_th = th                                     # between, the zipper closes it under the scalp in a few faces)
    uacc = [li * 0.5 for li in range(nl)]                     # u: half a clump per line step, wrapping every K clumps
    def uv(li, r, inner, uoff):
        u = (uacc[li] - uoff) / K; v = SS[li][r]
        if inner and S['under_band']: return (u, H_OUT + 0.02 + v * (1 - H_OUT - 0.04))
        return (u, v * H_OUT)                                 # (by default the underside shares the outer's texels: no
                                                              # colour seam where the two meet; the light darkens it)
    def face(tri, tuv, inner):
        if len(set(tri)) == 3: F.append(tri); UV.append(tuv); FIN.append(inner)
    for li in range(nl - 1):
        uoff = math.floor(uacc[li] / K) * K                   # this strip's swatch repeat (a seam where it wraps)
        for r in range(rows):
            a_, b_, c_, d_ = idx_o[li, r], idx_o[li + 1, r], idx_o[li + 1, r + 1], idx_o[li, r + 1]
            ua, ub, uc, ud = uv(li, r, False, uoff), uv(li + 1, r, False, uoff), uv(li + 1, r + 1, False, uoff), uv(li, r + 1, False, uoff)
            face((a_, b_, c_), (ua, ub, uc), False); face((a_, c_, d_), (ua, uc, ud), False)
        # the inner surface: a zipper between the two lines' inner vertices, ordered by row; it closes the piece
        A_ = [(r, idx_i[li, r], r) for r in range(rows + 1) if (li, r) in idx_i]
        B_ = [(r, idx_i[li + 1, r], r) for r in range(rows + 1) if (li + 1, r) in idx_i]
        i, j = 0, 0
        while i < len(A_) - 1 or j < len(B_) - 1:
            # (never the outer quad's diagonal, A row r to B row r + 1, between two flat-on-the-skull vertices)
            twin_diag = (i < len(A_) - 1 and B_[j + 1][0] == A_[i][0] + 1 and idx_i[li, A_[i][0]] == idx_o[li, A_[i][0]]
                         and idx_i[li + 1, B_[j + 1][0]] == idx_o[li + 1, B_[j + 1][0]]) if j < len(B_) - 1 else False
            if j >= len(B_) - 1 or twin_diag or (i < len(A_) - 1 and A_[i + 1][0] <= B_[j + 1][0]):
                tri = (A_[i][1], B_[j][1], A_[i + 1][1]); tuv = (uv(li, A_[i][2], True, uoff), uv(li + 1, B_[j][2], True, uoff), uv(li, A_[i + 1][2], True, uoff)); i += 1
            else:
                tri = (A_[i][1], B_[j][1], B_[j + 1][1]); tuv = (uv(li, A_[i][2], True, uoff), uv(li + 1, B_[j][2], True, uoff), uv(li + 1, B_[j + 1][2], True, uoff)); j += 1
            face(tri, tuv, True)                                  # (on a flat-on-the-skull edge column: the outer's twin)


def build(body, spec):
    """the hairstyle's mesh: {'P', 'F', 'UV' (swatch space), 'N', 'tier', 'surface'}"""
    S = merged(spec); rnd = random.Random(S['seed'])
    P, F, UV, SURF, FIN = [], [], [], [], []
    K = S['swatch']['clumps']; rows = S['rows']
    H_OUT = 0.76                                                   # the swatch's outer band (v 0..H_OUT), the inner below
    for ti, T in enumerate(S['tiers']):
        tips = T.get('tips') or S['tips']
        n = {-1: tips // 2, 1: tips - tips // 2}
        S2 = dict(S); S2['_n'] = n; S2['_shift'] = T.get('shift', 0.0); S2['_rnd'] = random.Random(S['seed'] * 31 + ti); S2['_locks'] = T.get('locks')
        S2['volume'] = {k: v - T.get('standoff', 0.0) for k, v in S['volume'].items()}
        starts = seeds(body, S2)
        # columns: the starts are the column CENTRES; edges are midway between neighbours, plus one at each end
        shift = T.get('shift', 0.0)
        def mid(a, b, t=0.5): return (add(a[0], mul(sub(b[0], a[0]), t)), norm(add(mul(a[1], 1 - t), mul(b[1], t))))
        lines = []                                                 # (start, comb, is_centre)
        for k, c in enumerate(starts):
            if k == 0: lines.append((*mid(c, starts[1], -0.5), False))
            lines.append((*c, True))
            e = mid(c, starts[k + 1]) if k + 1 < len(starts) else mid(starts[k - 1], c, 1.5)
            lines.append((*e, False))
        # each line traced to its end; the end by where the line hangs (front, side, back), the tip lower on centres
        traced = []
        for li, (p0, comb, centre) in enumerate(lines):
            first = trace(body, S2, p0, comb, -5.0)              # (traced long once, to see where it hangs)
            th = abs(_theta_of(body, first[min(len(first) - 1, 25)]))
            Lb = S['length']; end = interp([(0.0, Lb['front']), (75.0, Lb['side']), (150.0, Lb['back']), (180.0, Lb['back'])], th) - T.get('length', 0.0)
            j = 1.0 + S['jitter'] * (rnd.random() * 2 - 1)
            end = end - S['tip'] * j if centre else end + S['notch'] * j
            # in front of the shoulders or behind them: where the line, hanging free, passes the shoulders' height
            sd = 0
            if body.y_of(end) < body.chin - S['split_below']:      # (hair hanging well past the shoulders' top)
                q = next((p for p in first if p[1] < body.chin - 0.08), first[-1]); fr, bk = body.depth(q[0], q[1], 0.02, 0.0)
                sd = (1 if q[2] > (fr + bk) / 2 else -1) if fr is not None else 0
            pts = trace(body, S2, p0, comb, end, sd, rest=True)
            if T.get('theta') and not (T['theta'][0] <= th <= T['theta'][1]): pts = None
            traced.append((pts, centre, th, sd, (p0, comb, end)))
        # tiers limited to a range of theta: keep the longest run of lines inside it
        keep = [i for i, t in enumerate(traced) if t[0]]
        if not keep: continue
        runs, cur = [], [keep[0]]
        for i in keep[1:]:
            if i == cur[-1] + 1: cur.append(i)
            else: runs.append(cur); cur = [i]
        runs.append(cur); run = max(runs, key=len)
        if not traced[run[0]][1]: pass
        # long hair in two parts, as it hangs: the locks in front of the shoulders and the curtain behind them, each its
        # own piece (one sheet across the shoulder's top would cut through it), split between two neighbouring lines that
        # go opposite ways. (Not one line shared by both: the two copies would lie on each other down to the chin.) The
        # gap at the root is half a column, over scalp painted the roots' colour
        groups, cur = [], [traced[run[0]]]
        for i0, i1 in zip(run, run[1:]):
            a_, b_ = traced[i0], traced[i1]
            if a_[3] and b_[3] and a_[3] != b_[3]: groups.append(cur); cur = [b_]
            else: cur.append(b_)
        groups.append(cur)
        sides_ = [max((t[3] for t in g), key=abs) if g else 0 for g in groups]
        groups = [([(pts, centre, th) for pts, centre, th, _, _ in g], sd) for g, sd in zip(groups, sides_) if len(g) >= 2]
        for L, sd in groups:
            if sd > 0 and S['front_width'] > 0:
                # a part in front of the shoulder lies across it, front_width wide, its lines (stacked up the sideburn
                # at the root) spread over the collarbone: the lowest root nearest the neck
                xm = sum(pts[-1][0] for pts, _, _ in L) / len(L); sg = 1.0 if xm > 0 else -1.0
                if S['front_x'] > 0: xm = sg * S['front_x']          # (over the collarbone: flaring out from the ear down)
                order = sorted(range(len(L)), key=lambda i: L[i][0][0][1]); slot = {i: k / max(1, len(L) - 1) - 0.5 for k, i in enumerate(order)}
                L2 = []
                for i, (pts, centre, th) in enumerate(L):
                    out = []
                    for q in pts:                                # (widening below the jaw: an A, not two strings)
                        tx = xm + sg * slot[i] * S['front_width'] * (0.7 + 0.6 * smooth(body.chin, body.chin - 0.20, q[1]))
                        w = smooth(body.C[1] - 0.01, body.chin - 0.05, q[1]); q = body.push((lerp(q[0], tx, w), q[1], q[2]), 0.004)
                        if q[1] < body.chin: q = body.drape(q, 1, S['shoulder_gap'])
                        out.append(q)
                    L2.append((out, centre, th))
                L = L2
            # each part tapers: its lines drawn together over their lower length toward the part's own middle, so the
            # hem is narrower than where it leaves the shoulders (a part hanging as wide as the shoulders reads as a cape);
            # the narrowing starts below the shoulders: above them the curtain behind the neck is as wide as the head
            if S['taper'] > 0:
                ends = [pts[-1] for pts, _, _ in L]; xm = sum(p[0] for p in ends) / len(ends)
                L2 = []
                for pts, centre, th in L:
                    tot, acc, out = _length(pts), 0.0, [pts[0]]
                    for q0, q in zip(pts, pts[1:]):
                        acc += math.dist(q0, q); w = S['taper'] * (0.2 if sd > 0 else 1.0) * smooth(0.55, 1.0, acc / max(1e-6, tot)) * smooth(body.chin - 0.10, body.chin - 0.20, q[1])
                        q = (q[0] + (xm - q[0]) * w, q[1], q[2]); q = body.push(q, 0.004)
                        if q[1] < body.chin: q = body.drape(q, 1 if sd > 0 else -1, S['shoulder_gap'])
                        out.append(q)
                    L2.append((out, centre, th))
                L = L2
            _sheet(body, S, ti, L, K, P, F, UV, SURF, FIN)
    # no face's middle inside the skull: a flat face spanning a curve sinks in the middle (and lines with their rows at
    # different places twist their quads); where one does, its corners go out along the skull's radius, a few passes
    for _ in range(4):
        moved = {}
        for f, inn in zip(F, FIN):
            if inn: continue
            a_, b_, c_ = P[f[0]], P[f[1]], P[f[2]]
            if max(a_[1], b_[1], c_[1]) < body.C[1] - 0.03: continue
            deficit = 0.0                                          # (sampled on a barycentric grid: a wide face sinks between its corners)
            G = 4
            for q in [add(add(mul(a_, i / G), mul(b_, j / G)), mul(c_, (G - i - j) / G)) for i in range(G + 1) for j in range(G + 1 - i)]:
                d = norm(sub(q, body.C)); sk = body.radial(d)
                if sk is None: continue
                sk = sk if isinstance(sk, float) else math.dist(sk, body.C)
                deficit = max(deficit, sk + S['clear'] - math.dist(q, body.C))
            if deficit > 0:
                if S.get('_debug') and deficit > 0.01: print('  deep', round(deficit, 3), [tuple(round(x, 3) for x in P[i]) for i in f], [SURF[i] for i in f])
                for i in f:
                    if SURF[i][1] == 'anchor': continue              # (the root corners stay sunk)
                    moved[i] = min(0.012, max(moved.get(i, 0.0), deficit * 1.2))   # (capped: a face deeper than that is a fault of the columns, not a sag)
        if not moved: break
        if S.get('_debug'): print('clear pass', len(moved), 'max', round(max(moved.values()), 4))
        for i, m in moved.items():
            P[i] = add(P[i], mul(norm(sub(P[i], body.C)), m))
    keep_clear(P, F, body, sides_of(body, P), S['shoulder_gap'] * 0.5)   # (the rows' chords off the back and chest too)
    # winding: outer faces away from the head, inner faces toward it
    for k, f in enumerate(F):
        a, b, c = (P[i] for i in f); n = cross(sub(b, a), sub(c, a)); cen = mul(add(add(a, b), c), 1 / 3)
        if (dot(n, body.normal(cen)) < 0) != FIN[k]: F[k] = (f[0], f[2], f[1]); UV[k] = (UV[k][0], UV[k][2], UV[k][1])
    return dict(P=P, F=F, UV=UV, surface=SURF, inner=FIN, spec=S)


def normals(P, F):
    N = [(0.0, 0.0, 0.0)] * len(P)
    for f in F:
        a, b, c = (P[i] for i in f); n = cross(sub(b, a), sub(c, a))
        for i in f: N[i] = add(N[i], n)
    return [norm(n) for n in N]


# ------------------------------------------------------------------ the swatch
def _hash(*a):
    h = 2166136261
    for x in a: h = ((h ^ (int(x) & 0xffffffff)) * 16777619) & 0xffffffff
    return h / 4294967295.0


def _noise1(x, seed):                                              # smooth 1D value noise
    i = math.floor(x); f = x - i; f = f * f * (3 - 2 * f)
    return lerp(_hash(i, seed), _hash(i + 1, seed), f)


def _pnoise(x, cells, seed):                                       # smooth value noise repeating every `cells`
    i = math.floor(x); f = x - i; f = f * f * (3 - 2 * f)
    return lerp(_hash(i % cells, seed), _hash((i + 1) % cells, seed), f)


def paint_swatch(spec, W, H, base):
    """the strand swatch in flow space, W x H texels: the outer band (v 0..0.76 of H), the inner band below it.
    Across, K clumps (one per geometry column); each clump is a few LOCKS of uneven width, their borders drifting down the
    strand, each lock rounded in value with a thin dark gap at its border and ending in its own tapered painted tip (the
    middle lock longest, at the geometry's tip; beside it shorter ones, so the edge reads finer than the mesh). Strands are
    fine light streaks along v; the highlight is a band broken per lock; dark roots; an end colour; waves sway the locks
    and add crest bands. Values are scaled so the outer band's mean is the base colour (the hair colour's reference)"""
    from PIL import Image
    S = merged(spec); Sw = S['swatch']; K = Sw['clumps']; seed = S['seed']
    H_OUT = 0.76; img = Image.new('RGB', (W, H)); px = img.load()
    hv, hw, hs = Sw['highlight']; e0, em = Sw['ends']
    wv = S['wave']; nl = Sw.get('locks', 3); cw = W / K            # texels per clump
    vals = [[0.0] * W for _ in range(H)]
    for y in range(H):
        vb = (y + 0.5) / H; inner = vb > H_OUT
        v = (vb - H_OUT) / (1 - H_OUT) if inner else vb / H_OUT
        for x in range(W):
            u = (x + 0.5) / W * K + 0.5 / nl                       # (shifted half a lock: the swatch's two edges fall in the
            c = math.floor(u) % K                                  # middle of one lock, so the wrap round the head is seamless)
            sway = 0.0
            if wv['amp'] > 0:
                sway = Sw['sway'] * smooth(wv['start'], wv['start'] + 0.1, v) * math.sin(2 * math.pi * v * 4.0 + _hash(c, seed, 3) * 6.28)
            s_ = u - math.floor(u) + sway
            if inner:
                st = _pnoise(u * 10.0 + 0.4 * v, 10 * K, seed + 11)
                vals[y][x] = Sw['under'] * (0.8 + 0.35 * (st - 0.5)) * (0.8 + 0.2 * v); continue
            # the locks: borders at uneven places, drifting with v
            bs = [0.0]
            for j in range(1, nl):
                bs.append(j / nl + 0.10 * (_hash(c, j, seed) - 0.5) + 0.05 * (_noise1(v * 3.0 + j * 7.1 + c * 3.3, seed + 2) - 0.5))
            bs.append(1.0)
            j = max(0, min(nl - 1, sum(1 for b in bs[1:-1] if s_ >= b)))
            a0, a1 = bs[j], bs[j + 1]; t = (s_ - a0) / max(1e-3, a1 - a0)
            # each lock's end: the middle lock at the clump's tip (v 1), the others shorter
            mid = j == nl // 2
            vend = 1.0 if mid else 0.86 + 0.11 * _hash(c, j, seed, 9)
            half = 0.5 * (1.0 - smooth(vend - 0.16, vend, v))     # the lock tapering to its point
            if abs(t - 0.5) > half or v > vend:
                vals[y][x] = lerp(Sw['under'], 1.0, 0.35); continue
            tt = 0.5 + (t - 0.5) / max(1e-3, 2 * half)           # across the lock as it is now (0..1)
            sep = smooth(Sw['sheet'], 0.95, v)                    # how far the locks have separated: none at the roots
            val = 1.0 - (0.03 + 0.17 * sep) * (1.0 - math.sin(math.pi * min(1.0, max(0.0, tt))) ** 0.6)
            val *= 1.0 + 0.10 * (_hash(c, j, seed, 4) - 0.5) * sep   # locks differ a little, once apart
            gap = abs(t - 0.5) - half + 1.0 / max(1.0, cw * (a1 - a0))   # one texel from the lock's border: the gap's line
            if gap > 0: val *= 1.0 - Sw['contrast'] * sep
            # strands: fine light streaks and a few dark ones, along v
            # the strand field, in texels across (1, 2, 4 and 8 wide, soft, tiling across the swatch): the main pattern, as in
            # low-poly hair textures, whose streaks run 4-8 texels apart on a 128 texture
            xt = (x + 0.5 + 1.5 * (v - 0.5) + 0.6 * sway * cw) % W
            f0 = _pnoise(xt, W, seed + 3); f1 = _pnoise(xt / 2.0, W // 2, seed); f2 = _pnoise(xt / 4.0, W // 4, seed + 5); f3 = _pnoise(xt / 8.0, W // 8, seed + 9)
            fld = 0.35 * f0 + 0.33 * f1 + 0.20 * f2 + 0.12 * f3      # (mostly 1-2 texel strands, a little 4-8 texel grouping)
            val *= 1.0 + Sw['strands'] * (fld - 0.5) * 1.8
            # the highlight, broken per lock and carried by the light streaks
            hvc = hv + 0.07 * (_hash(c, j, seed, 7) - 0.5)
            val *= 1.0 + hs * math.exp(-((v - hvc) / max(1e-3, hw)) ** 2) * (0.4 + 1.2 * fld)
            val *= 1.0 + Sw['masses'] * 2.0 * (_pnoise(u + 0.25 * v, K, seed + 21) - 0.5)   # big masses lighter and darker
            val *= 1.0 - Sw['root_dark'] * (1.0 - smooth(0.0, 0.10, v))
            val *= lerp(1.0, em, smooth(e0, min(1.0, e0 + 0.25), v))
            if wv['amp'] > 0:
                val *= 1.0 + Sw['wave_shade'] * smooth(wv['start'], wv['start'] + 0.1, v) * math.sin(2 * math.pi * v * 4.0 + 1.3 + _hash(c, seed, 3) * 6.28)
            val *= 1.0 - Sw['contrast'] * 0.30 * (0.3 + 0.7 * sep) * (1.0 - math.sin(math.pi * min(1.0, max(0.0, s_))))   # the clump's own roundness
            vals[y][x] = val
    # the wrap: where a strip's swatch repeats, a triangle on one side samples the box's last column and one on the
    # other its first; a field 1-2 texels fine jumps between any two columns, so the 3 columns at each edge blend
    # toward their shared mean (the seam reads as one soft streak)
    for y in range(H):
        e = (vals[y][0] + vals[y][1] + vals[y][W - 1] + vals[y][W - 2]) / 4
        for k in range(3):
            w = (3 - k) / 3.0
            vals[y][k] = lerp(vals[y][k], e, w); vals[y][W - 1 - k] = lerp(vals[y][W - 1 - k], e, w)
    nout = int(H * H_OUT)
    mean = sum(vals[y][x] for y in range(nout) for x in range(W)) / (W * nout)
    for y in range(H):
        for x in range(W):
            m = vals[y][x] / mean
            px[x, y] = tuple(max(0, min(255, int(round(base[k] * m)))) for k in range(3))
    return img

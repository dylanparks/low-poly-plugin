"""A hairstyle spec drafted from a reference photo, for lowpoly.hair.

The photo is read with a few landmarks, in the photo's pixels, that a person (or Claude, looking at it) marks:

  {"photo": "ref.jpg", "view": "front" | "three_quarter" | "side" | "back",
   "chin": [x, y], "crown": [x, y],          the bottom of the chin and the top of the SKULL (under the hair's volume)
   "hair": [[x, y], ...],                    the hair's outline, round it (where it covers the face or neck, along that)
   "part": "centre" | "side" | "back",      the part as seen (back: swept back, no part)
   "face": [[x, y], ...]}                   optional: the face and neck's outline, left out of the hair's pixels

From them it measures, in head units (0 the chin, 1 the crown; below the chin negative):
  length    where the hair ends: front (the lowest hair in front of the ear line), side, back (the lowest of all)
  volume    how far the hair stands over the skull on top and at the sides, m (a head is 0.24 m chin to crown)
  tips      the clumps across the hem: dark gaps along a line near the ends, for the whole round of the head
  tip       how deep the hem's teeth are (the outline's sawtooth along its bottom), head units
  wave      the outline's sway down the sides (amplitude, m; period, m) and where it starts
  swatch    the palette: the hair's base colour (its mid-length mean), roots darker or not, ends lighter or not, the
            highlight's place and strength, and the streaks' contrast across the strands (sd / mean, high-passed)

and writes a spec draft (lowpoly.hair's keys) with a 'measured' block of the numbers it came from. What a photo cannot
give (the part's place on a side view, how the back hangs on a front view) is left at the defaults: read the draft
against the photo and set those by eye. Simplify, do not copy: a low-poly head carries 12-20 clumps round the head and
one swatch of streaks; the photo's hundred locks become a few, and its strands become the swatch's streaks.

Usage: python -m lowpoly.tools.hair_ref landmarks.json [out_spec.json]
"""
import json, math, os, sys

from PIL import Image, ImageDraw

HEAD_M = 0.24                      # chin to crown, m: the scale the photo's head units are turned into metres with


def _mask(size, poly, minus=None):
    m = Image.new('L', size, 0); d = ImageDraw.Draw(m); d.polygon([tuple(p) for p in poly], fill=255)
    if minus: d.polygon([tuple(p) for p in minus], fill=0)
    return m


def _lum(c): return 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]


def _mean(cs):
    n = max(1, len(cs)); return [sum(c[k] for c in cs) / n for k in range(3)]


def measure(L, base_dir='.'):
    im = Image.open(os.path.join(base_dir, L['photo'])).convert('RGB'); W, H = im.size; px = im.load()
    (cx, cy), (kx, ky) = L['chin'], L['crown']
    unit = math.hypot(cx - kx, cy - ky)                          # px per head unit (chin to crown)
    up = ((kx - cx) / unit, (ky - cy) / unit)                    # the head's up in the photo (usually (0, -1))
    def hu(p): return ((p[0] - cx) * up[0] + (p[1] - cy) * up[1]) / unit   # a point's height in head units
    def across(p): return ((p[0] - cx) * -up[1] + (p[1] - cy) * up[0]) / unit
    view = L.get('view', 'front'); poly = L['hair']
    m = _mask(im.size, poly, L.get('face')).load()
    pts = [(x, y) for y in range(H) for x in range(W) if m[x, y]]
    if not pts: raise SystemExit('no hair pixels inside the outline')
    hs = [hu(p) for p in pts]; lo, hi = min(hs), max(hs)

    # length: the lowest hair, by where it is round the head as seen
    low_all = min(hu(p) for p in poly)
    if view == 'side':
        face_side = 1 if across(L['chin']) <= sum(across(p) for p in poly) / len(poly) else -1
        front_pts = [p for p in poly if across(p) * -face_side < 0.35]          # (the forward third)
        length = dict(front=round(min(hu(p) for p in front_pts) if front_pts else low_all, 2), side=round(low_all, 2), back=round(low_all - 0.1, 2))
    else:
        beside = [p for p in poly if abs(across(p)) < 0.55]                    # (in front of the ears, beside the face)
        length = dict(front=round(min(hu(p) for p in beside) if beside else low_all, 2), side=round(low_all, 2), back=round(low_all - (0.05 if view == 'back' else 0.15), 2))

    # volume: the outline over the skull's top, and beyond the head's half-width (0.38 head units) at the temples
    top = max(hu(p) for p in poly)
    vol_top = max(0.004, min(0.04, (top - 1.0) * HEAD_M))
    band = [abs(across(p)) for p in poly if 0.55 < hu(p) < 0.85]
    half = 0.38 if view != 'side' else 0.55
    vol_side = max(0.004, min(0.04, ((max(band) if band else half) - half) * HEAD_M))

    # the palette by height down the hair: roots (the top fifth), mid, ends (the bottom fifth)
    def band_cols(a, b): return [px[p] for p, h in zip(pts, hs) if a <= (hi - h) / max(1e-6, hi - lo) < b]
    root, mid, ends = _mean(band_cols(0.0, 0.2)), _mean(band_cols(0.35, 0.65)), _mean(band_cols(0.8, 1.01))
    lm = _lum(mid) or 1.0
    lums = sorted((_lum(px[p]), (hi - h) / max(1e-6, hi - lo)) for p, h in zip(pts, hs))
    top_lum = lums[int(len(lums) * 0.92):]
    hl_v = sum(v for _, v in top_lum) / max(1, len(top_lum)); hl_s = (sum(l for l, _ in top_lum) / max(1, len(top_lum))) / lm - 1.0

    # streak contrast and clumps: luminance across the strands along rows, high-passed (minus a 15 px running mean)
    rows_sd, gaps, gap_rows = [], [], []
    for frac in (0.3, 0.5, 0.6, 0.7, 0.8):
        hrow = hi - frac * (hi - lo)
        y = int(round(cy + hrow * unit * up[1])); xs = [x for x in range(W) if 0 <= y < H and m[x, y]]
        if len(xs) < 20: continue
        prof = [_lum(px[x, y]) for x in xs]
        k = 7; sm = [sum(prof[max(0, i - k):i + k + 1]) / len(prof[max(0, i - k):i + k + 1]) for i in range(len(prof))]
        hp = [a - b for a, b in zip(prof, sm)]
        rows_sd.append((sum(h * h for h in hp) / len(hp)) ** 0.5 / max(1.0, sum(prof) / len(prof)))
        if frac >= 0.6:                                          # toward the ends: dark gaps between clumps
            K = 12; smk = [sum(prof[max(0, i - K):i + K + 1]) / len(prof[max(0, i - K):i + K + 1]) for i in range(len(prof))]
            mins = [i for i in range(2, len(smk) - 2) if smk[i] < smk[i - 2] and smk[i] <= smk[i + 2] and smk[i] < 0.92 * max(smk[max(0, i - 3 * K):i + 3 * K])]
            dedup = [i for j, i in enumerate(mins) if j == 0 or i - mins[j - 1] > K]
            gaps.append(len(dedup) + 1); gap_rows.append(len(xs) / unit)
    contrast = sum(rows_sd) / max(1, len(rows_sd))
    seen = sum(gaps) / max(1, len(gaps)) if gaps else 6
    width_seen = sum(gap_rows) / max(1, len(gap_rows)) if gap_rows else 1.0
    round_w = 2.4                                                # the round of the head at the ends, head units (about)
    tips = int(max(10, min(24, round(seen * round_w / max(0.4, width_seen)))))

    # the hem's teeth: the outline's lowest stretch, its ups and downs
    hem = sorted(poly, key=lambda p: across(p))
    hem = [p for p in hem if hu(p) < low_all + 0.25]
    teeth = [abs(hu(a) - hu(b)) for a, b in zip(hem, hem[1:])]
    tip = round(max(0.03, min(0.14, (sorted(teeth)[len(teeth) // 2] if teeth else 0.06))), 3)

    # the sides' sway: the outline's distance from its own straight line down each side, below the ears
    side_pts = sorted([p for p in poly if hu(p) < 0.4 and abs(across(p)) > 0.3], key=hu)
    amp, start = 0.0, 0.5
    if len(side_pts) > 4:
        dev = []
        for i in range(1, len(side_pts) - 1):
            a, b, c = side_pts[i - 1], side_pts[i], side_pts[i + 1]
            dev.append(abs(across(b) - (across(a) + across(c)) / 2))
        amp = sorted(dev)[len(dev) // 2] * HEAD_M
    wave = dict(amp=round(min(0.012, amp if amp > 0.004 else 0.0), 4), period=0.2, start=start)

    spec = dict(part=L.get('part', 'centre'), length=length, tips=tips, tip=tip, notch=round(tip * 0.6, 3),
                volume=dict(top=round(vol_top, 3), side=round(vol_side, 3)), wave=wave,
                # (a photo's streaks are far finer and sharper than a 128-texel swatch can hold: its contrast is scaled
                # down to what reads at that size, the lock gaps the more so)
                swatch=dict(contrast=round(max(0.1, min(0.45, contrast * 1.2)), 2),
                            strands=round(max(0.6, min(1.4, 0.6 + contrast * 2.0)), 2),
                            highlight=[round(hl_v, 2), 0.1, round(max(0.15, min(0.7, hl_s)), 2)],
                            root_dark=round(max(0.0, min(0.5, 1.0 - _lum(root) / lm)), 2),
                            ends=[0.6, round(max(0.7, min(1.5, _lum(ends) / lm)), 2)]))
    measured = dict(head_px=round(unit, 1), base_rgb=[round(c) for c in mid], root_rgb=[round(c) for c in root],
                    ends_rgb=[round(c) for c in ends], streak_sd=round(contrast, 3), clumps_seen=round(seen, 1),
                    width_seen_hu=round(width_seen, 2), top_hu=round(top, 2), lowest_hu=round(low_all, 2), view=view)
    return spec, measured


def main(argv):
    if len(argv) < 2: print(__doc__); return 2
    L = json.load(open(argv[1], encoding='utf-8'))
    spec, measured = measure(L, os.path.dirname(os.path.abspath(argv[1])))
    spec['measured'] = measured
    spec['reference'] = L.get('reference', L['photo'])
    out = argv[2] if len(argv) > 2 else None
    text = json.dumps(spec, indent=1)
    if out: open(out, 'w', encoding='utf-8').write(text + '\n')
    print(text); return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))

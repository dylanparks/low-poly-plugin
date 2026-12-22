"""An effect in numbers, for the checks and for comparing one effect with another or with a family's range. Needs Pillow.

  measure(effect, seed=0, textures=None, detail=1.0, stop_s=None, size=128, frames=48, picture=True, model=None, clip=None) -> dict (JSON)
  sprite_stats(image or path) -> dict           a sprite's falloff, softness, edge and size
  gather(effect, ...) -> (measures for targets.json's "fx" checks, notes, the measure() dict)      what `lp fx check` judges

What measure() returns
  layers[]   id, kind, primitive, blend, texture, total (instances, None endless), emit_rate (births a second while emitting), burst,
             live_peak, life_s / size_m (at its largest) / size_birth_m / speed_ms (at birth) each [min, median, max] over the instances drawn,
             fade_in_s (birth to 90% of its strongest), born_alpha, first_s and last_s (when any is alive)
  effect     layers, duration_s (last thing gone), total, live_peak, live_peak_s, live_mean, additive_share (of the instances' area x alpha),
             live[] = [[t, n], ...], stages
  picture    drawn over black and over mid grey, alone, from the default camera, on one fixed frame:
             light_peak_m2 (the sum over the frame of luminance x area: what a glow gives, whatever the framing), light_peak_s, attack_s
             (10% to 90% of it), decay_s (the peak back to 10%), luma_peak (the brightest half per cent of the lit area, 0..1),
             coverage_peak and coverage_mean (share of the frame changed by over 4%, over grey, so dark smoke counts), extent_m [w, h] of that at its peak,
             hue_deg and saturation (weighted by luminance), white_share (light in pixels burnt near white), soft_energy (share of the
             light lying where neighbouring pixels differ by under 0.12: 1 = no hard edge anywhere), frame_m, glow_peak (luma_peak by the
             strongest channel, so that a deep red or blue counts), overlap (at the fullest moment: the sprites' bodies, a third of their width in
             radius, over the ground they cover: 1 = they lie apart, 5 = five deep in the mean)
Compare pictures only at the same size and frames: soft_energy depends on the pixels a metre."""
import colorsys, json, math, os, statistics, sys

if __name__ == '__main__' or 'lowpoly' not in sys.modules: sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from PIL import Image, ImageChops, ImageStat  # noqa: E402
from lowpoly import fx, fx_render, fx_textures  # noqa: E402
from lowpoly.fx import INF  # noqa: E402

GREY = 110


def _tri(v): return [round(min(v), 3), round(statistics.median(v), 3), round(max(v), 3)] if v else None
def _r(x, n=3): return None if x is None or x == INF else round(x, n)


def sprite_stats(im):
    """tone: the mean grey under its alpha; r50, r10: the radii (share of the half-width) where the mean ring falls under 50% and 10% of the peak; soft: share of the visible
    pixels (over 2%) that are partly transparent (under 98%); edge: the strongest pixel on the border; rgb_edge: the same of the colour (what
    add_hot draws); grey: no baked colour"""
    if not isinstance(im, Image.Image): im = Image.open(im)
    im = im.convert('RGBA'); w, h = im.size; R, G, B, A = im.split(); px = A.tobytes(); top = max(px) or 1; bins = [[0, 0] for _ in range(32)]
    for y in range(h):
        dy = (2 * y + 1.0) / h - 1
        for x in range(w):
            r = math.hypot((2 * x + 1.0) / w - 1, dy)
            if r < 1: b = bins[int(r * 32)]; b[0] += px[y * w + x]; b[1] += 1
    ring = [b[0] / b[1] / top if b[1] else 0.0 for b in bins]; peak = max(ring) or 1.0
    def under(k):
        for i in range(len(ring) - 1, -1, -1):
            if ring[i] >= k * peak:
                n = ring[i + 1] if i + 1 < len(ring) else 0.0
                return round((i + 0.5 + (ring[i] - k * peak) / max(1e-9, ring[i] - n)) / 32, 3)
        return 0.0
    vis = [p for p in px if p > 5]; edge = lambda c: max(max(c.crop(b).tobytes()) for b in ((0, 0, w, 1), (0, h - 1, w, h), (0, 0, 1, h), (w - 1, 0, w, h))) / 255.0
    lum = im.convert('L').tobytes(); W = float(sum(px) or 1)
    return {'size': [w, h], 'tone': round(sum(p * q for p, q in zip(lum, px)) / W / 255.0, 3), 'r50': under(0.5), 'r10': under(0.1), 'soft': round(sum(1 for p in vis if p < 250) / float(len(vis) or 1), 3), 'edge': round(edge(A), 3),
            'rgb_edge': round(max(edge(c) for c in (R, G, B)), 3), 'grey': all(d.getextrema()[1] <= 6 for d in (ImageChops.difference(R, G), ImageChops.difference(G, B))),
            'rings': [round(sum(ring[i:i + 4]) / 4, 3) for i in range(0, 32, 4)]}


def _layers(sim):
    out = []
    for l in sim.layers:
        d = l.d; em = d['emit']; tot = sim.total()[d['id']]; row = {'id': d['id'], 'kind': d['kind'], 'primitive': d['primitive'], 'blend': d['blend'], 'texture': d['texture'],
               'total': tot, 'burst': em['burst'], 'emit_rate': _r(em['rate'], 1)}
        if em['burst'] and em['stagger_s']: row['emit_rate'] = _r(1 / em['stagger_s'], 1)
        n = int(min(200, tot if tot is not None else 200)); life, big, birth, speed = [], [], [], []
        peak = max(fx.curve(d['size_curve'], k / 50.0) for k in range(51)); c0 = fx.curve(d['size_curve'], 0.0)
        for i in range(n if l.on else 0):
            c, j = (0, i) if l.N == INF else divmod(i, int(l.N) or 1); m, b = l.born(c, j)
            if b >= l.cut or (l.up and l.parent(m, b) is None): continue          # emit.from with no parent alive: never born
            r = l.record(m, j, b); life.append(l.life(m) if not l.hold else l.stage_end + d['fade_s'][1] - b); big.append(r['size'] * peak); birth.append(r['size'] * c0); speed.append(fx._len(r['v0']))
        if d['primitive'] == 'tube':
            tb = d['tube']; big = [max(2 * fx.curve(tb[k], u / 20.0) for k in ('r_bottom', 'r_top') for u in range(21))]; birth = []
        row.update(life_s=_tri([x for x in life if x < INF]), size_m=_tri(big), size_birth_m=_tri(birth), speed_ms=_tri(speed), gravity_ms2=list(fx.span(d['gravity_ms2'])))
        a = [fx.curve(d['alpha_curve'], k / 100.0) for k in range(101)]; top = max(a) or 1.0; L = statistics.median(life) if life else 0.0
        fi = d['fade_s'][0]; row['born_alpha'] = 0.0 if fi else round(a[0] * fx.span(d['alpha'])[1], 3)
        row['fade_in_s'] = _r(max(fi, 0.0 if l.hold or L == INF else L * next(k for k in range(101) if a[k] >= 0.9 * top) / 100.0))
        out.append(row)
    return out


def _spark(sim, end, n=120):
    """live counts over time, and how much of what is drawn adds light"""
    curve_, per, add, tot = [], {}, 0.0, 0.0; ends = {}
    for k in range(n + 1):
        t = end * k / n; live = sim.live(t); curve_.append([round(t, 3), sum(live.values())])
        for i, c in live.items():
            if c: per[i] = max(per.get(i, 0), c); ends[i] = (ends.get(i, (t,))[0], t)
        if k % 6 == 0:
            for it in sim.state(t):
                if it['primitive'] == 'light': continue
                a = max(it['size'], 0.01) ** 2 * it['alpha']; tot += a; add += a if it['blend'] != 'alpha' else 0.0
    return curve_, per, ends, (add / tot if tot else None)


def overlap(sim, end):
    best = []
    for k in range(24):
        its = [i for i in sim.state(end * (k + 0.5) / 24) if i['primitive'] == 'sprite' and i['alpha'] > 0.02]
        if len(its) > len(best): best = its
    if len(best) < 3: return None
    cam = fx_render.Camera(size=(160, 160), width_m=12, look_at=best[0]['pos']); rows = {}; area = 0.0
    for i in best:
        x, y, _, s = cam.project(i['pos']); r = max(0.5, i['size'] * s * 0.33); area += math.pi * r * r
        for b in range(int(y - r), int(y + r) + 1):
            w = r * r - (b - y) ** 2
            if w >= 0: rows.setdefault(b, set()).update(range(int(math.ceil(x - math.sqrt(w))), int(math.floor(x + math.sqrt(w))) + 1))
    return round(area / max(1, sum(len(v) for v in rows.values())), 2)


def _picture(sim, end, size, frames, tex):
    times = [end * (k + 0.5) / frames for k in range(frames)]; probe = times[::max(1, frames // 12)]; cam = fx_render.fit_camera(sim, probe, (size, size))
    m2 = (cam.width / size) ** 2; light, cover, burnt, soft, tot, peaks, top3 = [], [], 0.0, 0.0, 0.0, [], []; hx = hy = sat = hw = 0.0; best = (0, None)
    for t in times:
        b, g = fx_render.render(sim, t, cam, tex, ((0, 0, 0), (GREY, GREY, GREY)), figure=False); L = b.convert('L'); light.append(ImageStat.Stat(L).sum[0] / 255.0 * m2)
        H = L.histogram(); lit = sum(H[6:]); k = max(1, int(lit * 0.005)); v = 255
        while v and sum(H[v:]) < k: v -= 1
        peaks.append(v / 255.0 if lit else 0.0); H = ImageChops.lighter(ImageChops.lighter(*b.split()[:2]), b.split()[2]).histogram(); v = 255
        while v and sum(H[v:]) < k: v -= 1
        top3.append(v / 255.0 if lit else 0.0)
        ch = ImageChops.difference(g, Image.new('RGB', g.size, (GREY,) * 3)); ch = ImageChops.lighter(ImageChops.lighter(*ch.split()[:2]), ch.split()[2]).point([0] * 11 + [255] * 245)
        n = ch.histogram()[255]; cover.append(n / float(size * size)); box = ch.getbbox()
        if n > best[0]: best = (n, box)
        if light[-1] <= 1e-6: continue
        d = ImageChops.lighter(ImageChops.difference(L, ImageChops.offset(L, 1, 0)), ImageChops.difference(L, ImageChops.offset(L, 0, 1)))
        s = ImageStat.Stat(L).sum[0]; soft += ImageStat.Stat(L, d.point([255] * 31 + [0] * 225)).sum[0] if d.getextrema()[0] < 31 else 0.0; tot += s
        w = ImageChops.darker(ImageChops.darker(*b.split()[:2]), b.split()[2]); burnt += ImageStat.Stat(L, w.point([0] * 225 + [255] * 31)).sum[0] if w.getextrema()[1] >= 225 else 0.0
        sm = b.resize((24, 24), Image.BOX).tobytes()
        for i in range(0, len(sm), 3):
            q = sm[i:i + 3]
            if max(q) < 4: continue
            h_, s_, v_ = colorsys.rgb_to_hsv(*(c / 255.0 for c in q)); y = v_ * s_; hx += y * math.cos(2 * math.pi * h_); hy += y * math.sin(2 * math.pi * h_); sat += s_ * v_; hw += v_
    top = max(light); k = light.index(top); at = lambda rng, lv: next((times[i] for i in rng if light[i] <= lv * top), None)
    out = {'frame_m': round(cam.width, 2), 'light_peak_m2': round(top, 3), 'coverage_peak': round(max(cover), 3), 'coverage_mean': round(sum(cover) / len(cover), 3), 'luma_peak': round(max(peaks), 3), 'glow_peak': round(max(top3), 3), 'overlap': overlap(sim, end)}
    if best[1]: x0, y0, x1, y1 = best[1]; out['extent_m'] = [round((x1 - x0) * cam.width / size, 2), round((y1 - y0) * cam.width / size, 2)]
    if top > 1e-4:
        t10 = at(range(k, -1, -1), 0.1); t90 = at(range(k, -1, -1), 0.9); dn = at(range(k, len(times)), 0.1)
        out.update(light_peak_s=round(times[k], 3), attack_s=round(max(0.0, (t90 if t90 is not None else 0.0) - (t10 if t10 is not None else 0.0)), 3), decay_s=_r(dn - times[k] if dn is not None else None),
                   soft_energy=round(soft / tot, 3), white_share=round(burnt / tot, 3), saturation=round(sat / hw, 3) if hw else None,
                   hue_deg=round(math.degrees(math.atan2(hy, hx)) % 360, 1) if math.hypot(hx, hy) > 0.02 * hw else None)
    return out


def measure(effect, seed=0, textures=None, detail=1.0, stop_s=None, size=128, frames=48, picture=True, model=None, clip=None, sim=None):
    sim = sim or fx_render.make_sim(effect, seed, detail, stop_s, model, clip); end = sim.end()
    if end == INF: end = 6.0
    rows = _layers(sim); live, per, ends, share = _spark(sim, end); k = max(range(len(live)), key=lambda i: live[i][1])
    for r in rows: r['live_peak'] = per.get(r['id'], 0); r['first_s'], r['last_s'] = (_r(x) for x in ends.get(r['id'], (None, None)))
    tot = [r['total'] for r in rows]
    out = {'name': sim.e['name'], 'family': sim.e['family'], 'seed': sim.seed,
           'effect': {'layers': len(rows), 'duration_s': _r(sim.end()), 'total': None if None in tot else sum(tot), 'live_peak': live[k][1], 'live_peak_s': live[k][0],
                      'live_mean': round(sum(n for _, n in live) / float(len(live)), 1), 'additive_share': _r(share), 'stages': {n: [_r(s[0]), _r(s[1])] for n, s in sim.stages.items()}, 'live': live}, 'layers': rows}
    if picture: out['picture'] = _picture(sim, end, size, frames, textures if isinstance(textures, fx_render.Textures) else fx_render.Textures(textures))
    return out


# ------------------------------------------------------------------ for lp fx check
STYLE = {   # picture measures judged against the family's ranges (and its school's): what to do when under, when over
    'light_peak_m2': ('too little light: more and larger sprites in the body', 'too much light: lower alpha, or a smaller body'),
    'coverage_peak': ('small in its own frame: spread the body wider, add smoke or haze', 'covers too much'),
    'saturation': ('pale: lower the weakest channel of the colour, give the layer a rim', 'one flat colour: let the core go paler than the rim'),
    'white_share': ('no white anywhere: a brighter core', 'burnt white: lower the weakest channel (not the count), or the alpha'),
    'attack_s': ('starts too suddenly', 'slow to its peak: the strongest moment belongs in the first tenth'),
    'decay_s': ('gone too soon: longer lives, haze and embers that stay', 'lingers'),
    'soft_energy': ('too many hard lines: softer sprites, puffs in place of drawn figures', 'nothing crisp in it: a few points, splinters or strands'),
    'overlap': ('the sprites lie apart: more of them, or nearer', 'heaped on one spot')}
LIT = ('spell', 'projectile', 'impact', 'explosion', 'event')


def _off(v, rng):
    """how far a [lo, .., hi] of values lies outside its range, as a factor: 1 = inside"""
    lo, hi = rng; k = 1.0
    if v[-1] > hi: k = max(k, v[-1] / hi if hi > 0 else 1.0 + v[-1] - hi)
    if v[0] < lo: k = max(k, lo / v[0] if v[0] > 0 and lo > 0 else 1.0 + lo - v[0])
    return k


def gather(effect, textures=None, seed=0, model=None, clip=None):
    """({measure: value} for the fx.* checks of targets.json, notes, the measures). A list-like measure takes its worst layer and names it"""
    E, info = fx.resolve(effect); sim = fx_render.make_sim(effect, seed, 1.0, None, model, clip); m = measure(effect, seed, textures, sim=sim); M, notes = {'fx.errors': 0}, []; tex = fx_render.Textures(textures); er = info['effect']['ranges']
    def worst(key, rows, high=True):
        rows = [r for r in rows if r[0] is not None]
        if not rows: return
        v, who = max(rows) if high else min(rows); M[key] = round(v, 3); blame[key] = who; return who
    blame = m['worst'] = {}
    eff, pic = m['effect'], m['picture']; L = list(zip(E['layers'], m['layers'], [i['ranges'] for i in info['layers']])); kinds = lambda *k: [x for x in L if x[0]['kind'] in k]
    for i, (d, r, rg) in enumerate(L):
        if not d['kind']: notes.append('layer %s has no "kind", so its life, size, speed and counts were judged by nothing but the caps' % d['id'])
        if not m['effect']['live'] or not r['live_peak']: notes.append('layer %s never shows' % d['id'])
    for key, fld in (('fx.life_off', 'life_s'), ('fx.size_off', 'size_m'), ('fx.speed_off', 'speed_ms')):
        rows = []
        for d, r, rg in L:
            if fld == 'life_s' and d['life_s'] == 'hold': continue
            if r[fld] and rg.get(fld): k = _off(r[fld], rg[fld]); rows.append((k, d['id'])); k > 1.0005 and notes.append('%s: %s %s is outside its kind\'s %s' % (d['id'], fld, r[fld], rg[fld]))
        worst(key, rows)
    rows = []
    for d, r, rg in L:
        for v, k in ((d['emit']['burst'], 'burst'), (d['emit']['rate'], 'rate'), (d['ribbon']['trail_s'] if d['primitive'] == 'ribbon' else None, 'trail_s')):
            if v and rg.get(k): f = _off([v], rg[k]); rows.append((f, d['id'])); f > 1.0005 and notes.append('%s: %s %g is outside its kind\'s %s' % (d['id'], k, v, rg[k]))
        if rg.get('gravity_ms2') and _off(r['gravity_ms2'], rg['gravity_ms2']) > 1.0005: rows.append((_off(r['gravity_ms2'], rg['gravity_ms2']), d['id'])); notes.append('%s: gravity %s is outside its kind\'s %s' % (d['id'], r['gravity_ms2'], rg['gravity_ms2']))
    worst('fx.emit_off', rows)
    M['fx.burst_max'] = max([d['emit']['burst'] or 0 for d in E['layers']]); M['fx.rate_max'] = max([d['emit']['rate'] or 0 for d in E['layers']]); M['fx.live_peak'] = eff['live_peak']
    mass = [(r['live_peak'] * (r['size_m'] or [0, 0])[1] ** 2, d['id']) for d, r, _ in L if d['primitive'] == 'sprite' and d['kind'] not in ('flash', 'debris', 'light')]; body = max(mass)[1] if mass else None
    if er.get('live_peak'): M['fx.live_off'] = round(_off([eff['live_peak']], er['live_peak']), 3); M['fx.live_off'] > 1 and notes.append('%d live at once; its family has %s%s' % (eff['live_peak'], er['live_peak'], body and eff['live_peak'] < er['live_peak'][0] and ': raise %s first' % body or ''))
    if er.get('layers'): M['fx.layers_off'] = round(_off([len(L)], er['layers']), 3); M['fx.layers_off'] > 1 and notes.append('%d layers; the %s family has %s' % (len(L), E['family'], er['layers']))
    if E['loop'] == 'once':
        M['fx.overrun_s'] = round((eff['duration_s'] or 0) - E['duration_s'], 3)
        if M['fx.overrun_s'] > 0.02:
            who = max(sim.layers, key=lambda l: l.last()); notes.append('%s lives to %g s, past duration_s %g: a shorter life, an earlier start, or a longer effect' % (who.d['id'], round(who.last(), 3), E['duration_s']))
        if er.get('duration_s'): M['fx.duration_off'] = round(_off([E['duration_s']], er['duration_s']), 3)
        if eff['duration_s'] and eff['duration_s'] < 0.75 * E['duration_s']: notes.append('duration_s says %g s, but the last instance is gone at %g s' % (E['duration_s'], eff['duration_s']))
    ch = [s['duration_s'] for s in E['stages'] if s['name'] == 'charge' and s['duration_s']]
    if ch: M['fx.charge_s'] = ch[0]
    who = worst('fx.born_alpha', [(r['born_alpha'], d['id']) for d, r, _ in L if d['blend'] == 'add' and d['primitive'] == 'sprite' and d['kind'] != 'flash'])
    if who and M['fx.born_alpha'] > 0.06: notes.append('%s pops in at alpha %g: start its alpha_curve at 0, up by a tenth of its life' % (who, M['fx.born_alpha']))
    def tint(d):
        c = [k for q in (d['colour'], d['colour_2']) if q for k in (q if isinstance(q[0], (list, tuple)) else [[0, q]])]; return max(max(v) for _, v in c) * d['intensity']
    who = worst('fx.tint', [(tint(d), d['id']) for d in E['layers'] if d['blend'] != 'alpha'], high=False)
    if who and M['fx.tint'] < 0.8: notes.append('%s adds light with a dim tint (%g): keep one channel near 1 and use alpha for strength' % (who, M['fx.tint']))
    tone = lambda d: tint(d) * max([sprite_stats(tex.image(t))['tone'] for t in fx.sprites(d)] or [1.0])
    who = worst('fx.matter_tint', [(tone(d), d['id']) for d, _, _ in kinds('smoke', 'dust') if d['blend'] == 'alpha'])
    if who and M['fx.matter_tint'] > 0.57: notes.append('%s: smoke and dust are not lit from inside; its brightest channel, times the sprite, is %g' % (who, M['fx.matter_tint']))
    wrong = [d['id'] for d, _, _ in kinds('smoke', 'dust', 'debris') if d['blend'] != 'alpha']; M['fx.matter_adds'] = len(wrong)
    if wrong: notes.append('matter that adds light: %s' % ', '.join(wrong))
    # the sprites
    seen, soft, edge, hot, hard, big = {}, [], [], [], [], []
    for d, t in [(d, t) for d in E['layers'] for t in fx.sprites(d)]:
        if t not in seen: seen[t] = sprite_stats(tex.image(t))
        st, sp = seen[t], fx_textures.SPRITES.get(t, {}); quad = d['primitive'] in ('sprite', 'disc', 'decal'); cls = sp.get('class')
        if quad and d['flipbook'] is None:
            if d['blend'] != 'alpha': edge.append((st['edge'], t))          # dark matter may bleed a little: the measured smoke does (14%)
            if d['blend'] == 'add_hot': hot.append((st['rgb_edge'], t))
            if cls == 'energy': soft.append((st['soft'], t))
            if sp.get('hard'): hard.append((st['soft'], t))
        if quad and not sp.get('big'): big.append((max(st['size']) / float(max(d['flipbook']['cols'], d['flipbook']['rows']) if d['flipbook'] else 1), t))
        if not st['grey'] and sp.get('grey', True): notes.append('texture %s has baked colour: tint a grey one instead, so one sprite serves every colour' % t)
    worst('fx.sprite_soft', soft, high=False); worst('fx.sprite_edge', edge); worst('fx.hot_edge', hot); worst('fx.fleck_soft', hard); worst('fx.sprite_px', big)
    if E['ambient']:
        if len(L) > 2: M['fx.ambient_detail'] = sum(1 for d in E['layers'] if 0.3 <= d['detail_min'] <= 0.85)
        if E['loop'] == 'until_stopped': M['fx.desync_s'] = fx.span(E['desync']['first_delay'])[1]
    else: M['fx.combat_detail'] = sum(1 for d in E['layers'] if d['detail_min'] > 0)
    light = eff['additive_share'] or 0.0                        # an effect that is mostly matter owes no glow
    if E['family'] in LIT and light >= 0.25: M['fx.glow_peak'] = pic['glow_peak']
    rows = []
    for k, (low, high) in STYLE.items():
        v = pic.get(k)
        if v is None or not er.get(k) or (light < 0.25 and k in ('saturation', 'white_share', 'soft_energy')) or (E['loop'] != 'once' and k in ('attack_s', 'decay_s')): continue
        f = _off([v], er[k]); rows.append((f, k)); f > 1.0005 and notes.append('%s %g, its family has %s: %s%s' % (k, v, er[k], low if v < er[k][0] else high, ' (%s is the body)' % body if body else ''))
    worst('fx.style_off', rows); h = pic.get('hue_deg')
    if er.get('hue_deg') and h is not None and not er['hue_deg'][0] <= h <= er['hue_deg'][1]: notes.append('hue %g; its school lies in %s. Only a note: another hue is a choice' % (h, er['hue_deg']))
    if model: _model(E, model, M, notes)
    return M, notes, m


def _model(E, model, M, notes):
    """the effect's sockets and the model's own effect data (animations[].extras.events and .material, references/formats.md)"""
    from lowpoly import gltf_io
    rig = fx_render.ModelRig(model); names = set(); bad = []
    for d in E['layers']: names |= {d['socket'], d['aim'], d['shape']['to'], d['beam']['to'] if d['primitive'] == 'beam' else None, d['ribbon']['to'] if d['primitive'] == 'ribbon' else None, (d['home'] or {}).get('to')}
    for v in E['movers'].values(): names |= {v['from'], v['to'], v['orbit']}
    free = {None, 'origin', 'ground'} | {s for s in fx.SOCKETS if s.startswith('target')} | set(E['movers'])
    for n in sorted(x for x in names if x not in free):
        if n.startswith('bone:'):
            if n[5:] not in rig.A['bones']: bad.append(n)
        elif rig.how.get(n) == 'bone name': notes.append('socket %s was guessed from the bone %s: declare it in extras.lowpoly.sockets' % (n, rig.A['bones'][rig.sockets[n][0]]))
        elif n not in rig.sockets: bad.append(n)
    M['fx.sockets_missing'] = len(bad)
    if bad: notes.append('the model has no socket %s' % ', '.join(bad))
    late = []
    for clip, a in rig.A['anims'].items():
        x = a.get('extras') or {}
        for ev in x.get('events') or []:
            if not isinstance(ev, dict) or not isinstance(ev.get('t'), (int, float)) or not -1e-6 <= ev['t'] <= a['d'] + 1e-6: late.append('%s @ %s' % (clip, ev.get('t') if isinstance(ev, dict) else ev))
    M['fx.events_outside'] = len(late)
    if late: notes.append('events outside their clip: %s' % '; '.join(late))
    doc = gltf_io._load(model)[0]; blend = [m.get('name', '?') for m in doc.get('materials', []) if m.get('alphaMode') == 'BLEND']
    M['fx.body_blend'] = 0 if ((doc.get('extras') or {}).get('lowpoly') or {}).get('spectral') else len(blend)
    if M['fx.body_blend']: notes.append('body materials that blend (%s): only effects are see-through; a ghost says "spectral": true in extras.lowpoly' % ', '.join(blend))

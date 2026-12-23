"""Pictures of a layout: a plan seen from above, and the place itself from the game camera with the real models. Pillow.

  plan(L, width=900) -> image         north up; every thing with its front, doors with their landings, ways, windows, what hangs (dashed), locks (red)
  view(L, ...) -> image               one picture from the camera of the layout, `turn` degrees further round, `zoom` times closer to `at`
  sheet(L, out, name) -> path         the plan, the game camera, turned 90, close on the main piece

A thing is drawn as its model: from the catalogue's folders, or built in memory from what its shopping line would make. Without either it is a box of its size: grey for things, brown for buildings, green for
plants. The near walls are cut low, as a game would do it; what fades in a game (crowns, lamps under the ceiling) is drawn half away."""
import math, os, sys

if __name__ == '__main__' or 'lowpoly' not in sys.modules: sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from PIL import Image, ImageDraw, ImageEnhance, ImageFont  # noqa: E402
from lowpoly import compose as C, fx, scenery, scn_render as R, scn_scene  # noqa: E402
from lowpoly.compose import FLAT, tags  # noqa: E402

BOX = {'objects': (142, 140, 134), 'structures': (138, 122, 102), 'scenery': (92, 104, 70), 'terrain': (96, 108, 112), 'characters': (150, 120, 110)}
PLAN = {'table': (164, 122, 78), 'chair': (196, 158, 108), 'stool': (196, 158, 108), 'bench': (186, 146, 98), 'lounge': (120, 140, 130), 'sofa': (120, 140, 130), 'bed': (150, 150, 170), 'shelf': (134, 100, 70), 'chest': (134, 100, 70)}


def _rot(x, z, t): a = math.radians(t); c, s = math.cos(a), math.sin(a); return x * c + z * s, -x * s + z * c
def corners(b): return [(b[0] + x, b[1] + z) for x, z in (_rot(i * b[2], j * b[3], b[4]) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1)))]
def _of(i): return (i['at'][0], i['at'][2], i['size'][0] / 2, i['size'][1] / 2, i['turn'])


# ------------------------------------------------------------------ the plan
def plan(L, width=900, names=True):
    S = L['space']; W, D = S['size_m']; m = 34; k = min((width - 2 * m) / W, 1400 / D); w, h = int(W * k + 2 * m), int(D * k + 2 * m); ss = 2; im = Image.new('RGB', (w * ss, h * ss), (242, 239, 230)); d = ImageDraw.Draw(im); P = lambda x, z: ((m + x * k) * ss, (m + z * k) * ss); out = L['setting'] == 'outdoor'; K = C.classes()
    d.rectangle((*P(0, 0), *P(W, D)), fill=(206, 208, 180) if out else (226, 218, 200))
    if S['ground']:
        G = S['ground']; q = G['cell_m']; lo, hi = min(map(min, G['height_m'])), max(map(max, G['height_m']))
        for j, row in enumerate(G['height_m']):
            for i, y in enumerate(row): v = int(176 + 46 * (y - lo) / max(.01, hi - lo)); d.rectangle((*P(max(0, (i - .5) * q), max(0, (j - .5) * q)), *P(min(W, (i + .5) * q), min(D, (j + .5) * q))), fill=(150, 162, 178) if G['no_walk'][j][i] else (v, v + 2, v - 26))
    step = 1 if max(W, D) < 14 else 5 if max(W, D) < 50 else 10
    for a in range(0, int(W) + 1, step): d.line((*P(a, 0), *P(a, D)), fill=(212, 206, 188), width=ss)
    for a in range(0, int(D) + 1, step): d.line((*P(0, a), *P(W, a)), fill=(212, 206, 188), width=ss)
    for w_ in L.get('ways', []):
        pts = [P(*p) for p in w_['points']]; t = max(1, int(w_['width_m'] * k * ss)); d.line(pts, fill=(196, 176, 138), width=t, joint='curve'); pts = pts[1:-1]
        for x, y in pts: d.ellipse((x - t / 2, y - t / 2, x + t / 2, y + t / 2), fill=(196, 176, 138))
    for x, z, a, b in S['keep_clear']: d.rectangle((*P(x, z), *P(x + a, z + b)), outline=(196, 160, 110), width=ss)
    for b in S['solid']: x, z, a, e = b['rect']; d.polygon([P(*p) for p in corners((x + a / 2, z + e / 2, a / 2, e / 2, b['turn']))], fill=(120, 112, 104), outline=(70, 66, 62))
    for o in S['doors']: x, z = _rot(0, o['landing_m'] / 2, o['turn']); d.polygon([P(*p) for p in corners((o['at'][0] + x, o['at'][1] + z, o['width_m'] / 2, o['landing_m'] / 2, o['turn']))], fill=(232, 208, 150))
    f = ImageFont.load_default(size=int(11 * ss)); floor = [i for i in L['items'] if i['on'] is None and not i['mount']]; order = sorted(floor, key=lambda i: (not FLAT & tags(i['role']), i['size'][2])) + [i for i in L['items'] if i['on']]; texts = []
    for i in order:
        c = K.get(i['role']) or {}; b = _of(i); flat = bool(FLAT & tags(i['role'])); col = (226, 200, 170) if i['on'] else PLAN.get(c.get('class')) or (196, 110, 70) if 'fire' in tags(i['role']) else PLAN.get(c.get('class')) or ((170, 184, 140) if c.get('owner') == 'scenery' else (178, 166, 148)); col = (216, 190, 178) if flat and c.get('owner') != 'scenery' else col; edge = (200, 40, 40) if i['lock'] else (90, 80, 70)
        if 'round' in tags(i['role']) and not i.get('tip'): x, z = P(b[0], b[1]); r = min(b[2:4]) * k * ss; d.ellipse((x - r, z - r, x + r, z + r), fill=col, outline=edge, width=ss)
        else: d.polygon([P(*p) for p in corners(b)], fill=col, outline=edge, width=ss if not flat else 1)
        if i['on']: continue
        if i.get('tip') or i['state'] in ('burnt', 'broken'): Q = [P(*p) for p in corners(b)]; d.line((*Q[0], *Q[2]), fill=edge, width=ss); d.line((*Q[1], *Q[3]), fill=edge, width=ss)
        elif c.get('home') not in ('edge',) and c.get('owner') != 'scenery' and not flat: x, z = _rot(0, b[3], b[4]); u, v = _rot(0, b[3] * .55, b[4]); d.line((*P(b[0] + u, b[1] + v), *P(b[0] + x, b[1] + z)), fill=(60, 50, 44), width=2 * ss)
        if names and i['id'] == i['group'] and (i['detail'] < .5 or max(i['size'][:2]) * k > 40): texts.append((i['id'].replace('_', ' '), b))
    for i in L['items']:
        if i['mount']:
            Q = [P(*p) for p in corners(_of(i))]
            for a, b in zip(Q, Q[1:] + Q[:1]):
                n = max(2, int(math.dist(a, b) / (4 * ss)))
                for j in range(0, n, 2): d.line((a[0] + (b[0] - a[0]) * j / n, a[1] + (b[1] - a[1]) * j / n, a[0] + (b[0] - a[0]) * (j + 1) / n, a[1] + (b[1] - a[1]) * (j + 1) / n), fill=(60, 90, 160), width=ss)
    d.rectangle((*P(0, 0), *P(W, D)), outline=(70, 60, 52), width=(5 if not out else 2) * ss)
    for o, col in [(o, (250, 244, 224)) for o in S['doors']] + [(o, (140, 190, 220)) for o in S['windows']]:
        if o['wall']: a, b = _rot(-o['width_m'] / 2, 0, o['turn']), _rot(o['width_m'] / 2, 0, o['turn']); d.line((*P(o['at'][0] + a[0], o['at'][1] + a[1]), *P(o['at'][0] + b[0], o['at'][1] + b[1])), fill=col, width=5 * ss)
    seen = []
    for t, b in texts:
        x, y = P(b[0], b[1]); q = d.textbbox((0, 0), t, font=f); a = [x - q[2] / 2, y - q[3] / 2, x + q[2] / 2, y + q[3] / 2]
        for _ in range(6):
            if not any(a[0] < s[2] and s[0] < a[2] and a[1] < s[3] and s[1] < a[3] for s in seen): break
            a[1] += 12 * ss; a[3] += 12 * ss
        else: continue
        seen.append(a); d.text((a[0], a[1]), t, fill=(34, 26, 20), font=f, stroke_width=ss, stroke_fill=(240, 234, 220))
    d.text((m * ss, 6 * ss), '%s   %g x %g m   seed %s%s' % (L['name'], W, D, L['seed'], '   ' + str(L['state'].get('event')) if L['state'].get('event') else ''), fill=(40, 34, 28), font=ImageFont.load_default(size=14 * ss)); return im.resize((w, h), Image.BOX)


# ------------------------------------------------------------------ models
def _moved(m, up): return dict(m, P=[(x, y + up, z) for x, y, z in m['P']])
def _flat(col): return R.Tex(Image.new('RGBA', (8, 8), (*col, 255)), surface='opaque')
def _box(b, y, h, taper=1.0):
    P, N, UV, T = [], [], [], []; lo, hi = corners(b), corners((b[0], b[1], b[2] * taper, b[3] * taper, b[4]))
    for q in [[(lo[i], y), (lo[(i + 1) % 4], y), (hi[(i + 1) % 4], y + h), (hi[i], y + h)] for i in range(4)] + [[(p, y + h) for p in hi]]:
        V = [(p[0], v, p[1]) for p, v in q]; n = fx._norm(fx._cross(fx._sub(V[1], V[0]), fx._sub(V[2], V[0]))); m = (sum(v[0] for v in V) / 4 - b[0], .01, sum(v[2] for v in V) / 4 - b[1]); n = fx._mul(n, -1) if fx._dot(n, m) < 0 else n; o = len(P); P += V; N += [n] * 4; UV += [(.5, .5)] * 4; T += [(o, o + 1, o + 2), (o, o + 2, o + 3)]
    return {'P': P, 'N': N, 'UV': UV, 'C': None, 'T': T}


class Stage:
    """a layout ready to be drawn: meshes once, any number of cameras"""
    def __init__(self, L, cat=None):
        self.L, S = L, L['space']; self.cat = cat or C.catalogue(L); self.items, self.boxes, self.kept, self.count = [], [], {}, 0; K = C.classes(); G = S['ground']; self.low = min(map(min, G['height_m'])) if G else 0.0; up = -self.low; self.crowd = []
        for i in L['items']:
            e = self.cat.look(i['role'], i.get('wish'), i['asset']); T = tags(i['role']); c = K.get(i['role']) or {}; fade = 110 if 'fades' in T and i['size'][2] > 2 else 255
            if e and (e.species or e.path): m, t = self._model(i, e); f = fade
            else:
                b = _of(i); h = max(.02, i['size'][2]); plant = c.get('owner') == 'scenery'; m = _box(b, i['at'][1], h if i['role'] != 'pond' else .02, .55 if plant and h > .3 else .96); t = self._tex(('box', c.get('owner')), lambda: _flat(BOX.get(c.get('owner'), BOX['objects']))); f = 255
                if fade < 255: r_ = h * .22; self.items.append((_moved(_box((b[0], b[1], r_, r_, b[4]), i['at'][1] + h * .35, h * .65, .7), up), t, 110)); m = _box((b[0], b[1], h * .03, h * .03, b[4]), i['at'][1], h * .5); self.boxes.append(i['role'])
            m = dict(m, P=[(p[0], p[1] + up, p[2]) for p in m['P']]); self.items.append((m, t, f)); self.count += len(m['T'])
            if i['mount'] == 'ceiling' and e and e.size:                                               # the chain, up to the ceiling
                y = i['at'][1] + e.size[2]; h = i['at'][1] + i['size'][2] - y
                if h > .03: self.items.append((_box((i['at'][0], i['at'][2], .012, .012, 0), y + up, h), self._tex(('chain',), lambda: _flat((70, 66, 62))), 255))
        W, D = S['size_m']; out = L['setting'] == 'outdoor'; mat = {'motif': 'turf'} if out else {'motif': 'boards'} if self.cat.style == 'larkwood' or L['place'] in ('bedroom', 'inn_room', 'cottage', 'shop', 'tavern', 'library', 'study') else {'motif': 'flagstone'}
        try: m, t = scn_scene.floor({'ground': mat, 'size_m': [W, D]}, '.')
        except Exception: m, t = scn_scene.floor({'ground': None, 'size_m': [W, D]}, '.') or (None, _flat((112, 108, 80) if out else (120, 104, 84))); m = m or _plain(W, D)
        t = R.Tex(ImageEnhance.Contrast(t.mips[0].convert('RGB')).enhance(.5), surface='opaque')                  # the ground is not what is judged here
        m = dict(m, P=[(p[0] + W / 2, p[1], p[2] + D / 2) for p in m['P']]); self.ground = None
        if G: m = dict(m, P=[(p[0], C.height(G, p[0], p[2]) + up, p[2]) for p in m['P']]); self.ground = (m, t, 255)
        self.floor = (m, t); way = self._tex(('way',), lambda: _flat((122, 104, 76)))
        for w in L.get('ways', []):
            r_ = w['width_m'] / 2; Q = []
            for a, b in zip(w['points'], w['points'][1:]):
                l = math.dist(a, b); n = max(1, int(l)); s = ((b[1] - a[1]) / max(l, 1e-6) * r_, -(b[0] - a[0]) / max(l, 1e-6) * r_)
                for j in range(n): u, v = ([a[k] + (b[k] - a[k]) * f / n for k in (0, 1)] for f in (j, j + 1)); Q.append([(u[0] - s[0], u[1] - s[1]), (v[0] - s[0], v[1] - s[1]), (v[0] + s[0], v[1] + s[1]), (u[0] + s[0], u[1] + s[1])])
            Q += [[(p[0] + r_ * math.cos(a * math.pi / 5), p[1] + r_ * math.sin(a * math.pi / 5)) for a in range(10)] for p in w['points'][1:-1]]; m = {'P': [], 'N': [], 'UV': [], 'C': None, 'T': []}
            for q in Q: o = len(m['P']); q = [(min(W, max(0, x)), min(D, max(0, z))) for x, z in q]; m['P'] += [(x, C.height(G, x, z) + up + (.05 if G else .006), z) for x, z in q]; m['N'] += [(0, 1, 0)] * len(q); m['UV'] += [(.5, .5)] * len(q); m['T'] += [(o, o + k, o + k + 1) for k in range(1, len(q) - 1)]
            self.items.append((m, way, 255))
        M = next(d for d in S['doors'] if d['main']); x, z = _rot(0, M['landing_m'] * .6, M['turn']); self.man = (M['at'][0] + x, C.height(G, M['at'][0] + x, M['at'][1] + z) + up, M['at'][1] + z)

    def _tex(self, k, make):
        if k not in self.kept: self.kept[k] = make()
        return self.kept[k]

    def _model(self, i, e):
        k = e.path or e.asset
        if ('sp', k) not in self.kept: self.kept['sp', k] = scenery.Species(e.species or scenery.load(self._source(e.path)))
        sp = self.kept['sp', k]; inst = scenery.assemble(sp, i['variant'] if e.path else 0); st = {}
        if i['state'] in ('open',) and sp.rich: st = {n: 'open' for n in (sp.d.get('nodes') or {})}
        m = inst.mesh((), st) if sp.rich else inst.mesh(); p, q = C.pose(i, e); s = i['scale']; m = dict(m, P=[fx._add(p, fx._mul(fx.qrot(q, v), s)) for v in m['P']], N=[fx.qrot(q, n) for n in m['N']]); tint = i['tint'] if isinstance(i['tint'], dict) else None; burnt = i['state'] == 'burnt'
        def tex():
            t = R.texture(sp, None, os.path.dirname(e.path) if e.path else None, tint)
            if burnt: t = [R.Tex(ImageEnhance.Brightness(ImageEnhance.Color(x.mips[0]).enhance(.25)).enhance(.3), x.cut / 255, x.surface) for x in (t if isinstance(t, list) else [t])]; t = t if sp.rich else t[0]
            return t
        return m, self._tex(('tx', k, str(tint), burnt), tex)

    @staticmethod
    def _source(p): return p[:-9] + '.json' if p.endswith('.scn.json') and os.path.isfile(p[:-9] + '.json') else p

    def walls(self, yaw):
        """the room's walls as this camera would leave them: the far ones whole, the near ones cut low"""
        L, S = self.L, self.L['space']; out = []; t = .12; a = math.radians(yaw); cam = (math.sin(a), math.cos(a)); W, D = S['size_m']; tx = self._tex(('wall',), lambda: _flat((158, 148, 130))); so = self._tex(('solid',), lambda: _flat((132, 124, 114)))
        if L['setting'] == 'indoor':
            for side, turn in C.COMPASS.items():
                f = _rot(0, 1, turn); far = f[0] * cam[0] + f[1] * cam[1] > 0; H = S['height_m'] if far else .25; n = W if side in 'NS' else D; O = sorted((o['at_m'] - o['width_m'] / 2, o['at_m'] + o['width_m'] / 2, o.get('sill_m', 0), o.get('head_m', 2.05)) for o in S['doors'] + S['windows'] if o['wall'] == side); spans = []; u = 0.0
                for a0, a1, lo, hi in O:
                    if a0 > u: spans.append((u, a0, 0, H))
                    if min(lo, H) > 0: spans.append((max(u, a0), a1, 0, min(lo, H)))
                    if H > hi: spans.append((max(u, a0), a1, hi, H - hi))
                    u = max(u, a1)
                if u < n: spans.append((u, n, 0, H))
                for a0, a1, y, h in spans:
                    c, w = (a0 + a1) / 2, (a1 - a0) / 2
                    if w > .001: out.append((_box({'N': (c, -t / 2, w, t / 2, 0), 'S': (c, D + t / 2, w, t / 2, 0), 'W': (-t / 2, c, t / 2, w, 0), 'E': (W + t / 2, c, t / 2, w, 0)}[side], y, h, 1.0), tx, 255))
        for b in S['solid']:
            x, z, w, d = b['rect']; h = b['height_m']; mid = (x + w / 2 - W / 2) * cam[0] + (z + d / 2 - D / 2) * cam[1]; y = C.height(S['ground'], x + w / 2, z + d / 2) - self.low; out.append((_box((x + w / 2, z + d / 2, w / 2, d / 2, b['turn']), y, min(h, 6.0) if mid < 0 else min(h, 1.0), 1.0), so, 255))
        return out

    def view(self, size=(960, 720), turn=0, pitch=None, zoom=1.0, at=None, wide=None, figure=True, yaw=None):
        """at: [x, z] to look at with `wide` metres across; without it the whole place"""
        cam = self.L['camera']; yaw = (cam.get('heading_deg', 0) + 35 + turn) if yaw is None else yaw; pitch = cam.get('pitch_deg', 50) if pitch is None else pitch; W, D = self.L['space']['size_m']; it = self.items + self.walls(yaw); y = max(p[1] for p in self.floor[0]['P'])
        if at: c = R.Camera(yaw, pitch, wide or 3.5, (at[0], .5 + C.height(self.L['space']['ground'], *at) - self.low, at[1]), size, max(14.0, (wide or 3.5) * 1.6))
        else:
            zoom *= 1.2 if self.L['setting'] == 'outdoor' else 1.0; c = R.fit([{'P': [(x, h, z) for x in (0, W) for z in (0, D) for h in (0, max(y, 1.2 if self.L['setting'] == 'indoor' else 2.5))]}], size, yaw, pitch, None, zoom)
        man = self.man if figure else None
        return R.shot(([self.ground] if self.ground else []) + it, c, figure=man, shadow=not self.ground, floor=None if self.ground else self.floor)


def _plain(W, D): return {'P': [(-W / 2, 0, -D / 2), (-W / 2, 0, D / 2), (W / 2, 0, D / 2), (W / 2, 0, -D / 2)], 'N': [(0, 1, 0)] * 4, 'UV': [(.5, .5)] * 4, 'C': None, 'T': [(0, 1, 2), (0, 2, 3)]}


def view(L, **k): return Stage(L).view(**k)


def sheet(L, out, name=None, size=(900, 680), close=None, cat=None):
    """the plan, the game camera, turned 90 degrees, close on an item (default: the first asked for)"""
    s = Stage(L, cat); by = {i['id']: i for i in L['items']}; a = by.get(close) or next((by[p['id']] for p in (L.get('request') or {}).get('pieces', []) if p['id'] in by), next((i for i in L['items'] if i['on'] is None), None)); P = plan(L, size[0]); P.thumbnail(size, Image.LANCZOS); q = Image.new('RGB', size, (242, 239, 230)); q.paste(P, ((size[0] - P.width) // 2, (size[1] - P.height) // 2)); n = len(L['items'])
    cells = [q, R._label(s.view(size), 'game camera, %d things, %d triangles%s' % (n, s.count, ', %d as boxes' % len(s.boxes) if s.boxes else '')), R._label(s.view(size, turn=90), 'turned 90')]
    if a: g = [i for i in L['items'] if i['group'] == a['group'] and i['on'] is None]; w = max(3.0, 1.7 * max(max(i['at'][0] for i in g) - min(i['at'][0] for i in g), max(i['at'][2] for i in g) - min(i['at'][2] for i in g), max(a['size'][:2]))); cells.append(R._label(s.view(size, pitch=38, at=(a['at'][0], a['at'][2]), wide=w), 'close on ' + a['id']))
    os.makedirs(out, exist_ok=True); p = os.path.join(out, (name or C.slug(L['name'])) + '.png'); R._grid(cells, 2).save(p); return p

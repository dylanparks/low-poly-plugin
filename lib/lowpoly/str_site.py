"""Several buildings that belong together, each a species of its own, set out as a scene for lp scn scene: a palace or castle, a camp, a street. Standard library only.

  {"site": "palace", "style": "stone_castle", "size": "m", "seed": 2, "name": "..."}          or with "mix" (str_mix.py) in place of "style"
  site      palace   a walled ground: gate, towers, great hall, court house, kiosk, as far as the style has them          (also "castle")
            camp     a big hut or hall, smaller ones round it that face it, a fence with a way in
            street   houses in two rows along a lane, no two alike; "count" says how many
  parts     {"hall": "ottoman"}: who builds which part, over the usual split. In a mix the lead has walls, towers and gate; hall and court go to whichever of the others has them
  blend     in the mix: {"site": {"viking_hall": 2, "box_frame_hall": 1}}: two houses in three from one

WHY NOT ONE SPECIES. A building may use 8 materials and a few thousand triangles; a castle is a dozen of them. As a scene each part hides its own roof, is judged with the system of the style that built it, and is used again.
In a mix each building is whole and of one style, with the lead's stone and one accent of its own (str_mix.py); time may be mixed too: "ages" {"wall": 0.9, "hall": 0.3}, an old fortress round a younger palace.

  site(request, folder) -> {'scene': {...}, 'species': {file: {...}}, 'report': [lines]}        Raises BuildError when parts don't fit"""
import math, random

from lowpoly import scenery, str_build as B, str_mix as M, str_styles as A

WANT = {'wall': ('curtain',), 'gate': ('gate',), 'tower': ('tower', 'shaft'), 'hall': ('domed', 'nave', 'delve', 'keep', 'tiers', 'pavilion', 'temple', 'pods', 'house'), 'court': ('court',), 'kiosk': ('kiosk', 'pavilion')}
SAYS = {'site', 'style', 'mix', 'parts', 'ages', 'size', 'seed', 'name', 'count', 'wealth', 'climate', 'age', 'palette'}
SITES = {'palace': 'palace', 'castle': 'palace', 'camp': 'camp', 'street': 'street'}


class Site:
    def __init__(self, req, folder):
        self.req, self.folder, self.seed = req, folder, int(req.get('seed', 0)); err = ['%s: not a word of a site; it takes %s' % (k, ', '.join(sorted(SAYS))) for k in sorted(set(req) - SAYS)]
        if req.get('site') not in SITES: err.append('site: one of %s' % ', '.join(SITES))
        if req.get('size', 'm') not in B.SIZES: err.append('size: s, m or l')
        if err: raise B.BuildError('; '.join(err))
        s = req.get('style'); s = A.get(s, folder) if s and not req.get('mix') else None; self.mix = req.get('mix') or (s['mix'] if isinstance(s, dict) else None)
        if not self.mix and s is None: raise B.BuildError('site: "style" or "mix"')
        if self.mix:
            mix = dict(self.mix) if isinstance(self.mix, dict) else dict(zip(('lead', 'support', 'accent'), self.mix), **({'also': self.mix[3:]} if len(self.mix) > 3 else {}))
            pool = (mix.get('blend') or {}).get('site'); mix['blend'] = {k: v for k, v in (mix.get('blend') or {}).items() if k != 'site'}; self.mix = mix; self.whole = M.Mix(mix, folder, self.seed, None, mix['lead']) if mix.get('lead') and mix.get('support') else M.Mix(mix, folder)
            self.styles = self.whole.main; self.pool = [(A.get(k, folder), float(v)) for k, v in pool.items()] if pool else [(x, w) for x, w in zip(self.styles, (3.0, 2.0, 1.0))]
        else: self.styles, self.pool, self.whole = [s], [(s, 1.0)], None
        self.species, self.things, self.boxes, self.area, self.notes = {}, [], [], {}, []; self.R = random.Random('site/%d' % self.seed); self.k = B.SIZES[req.get('size', 'm')]

    def find(self, part):
        """(style, use) for a part, or None: a mix gives the lead its walls, and the great things inside to the others first"""
        L = self.styles if part in ('wall', 'gate', 'tower', 'kiosk') else self.styles[1:] + self.styles[:1]; q = (self.req.get('parts') or {}).get(part)
        if q: L = [A.get(q, self.folder)]
        best = [(WANT[part].index(f), i, s, u) for i, s in enumerate(L) for u, v in s.p('uses', {'house': {}}).items() for f in [v.get('form') or s.p('form', 'house')] if f in WANT[part]]
        if part == 'hall': best = [b for b in best if b[0] < 8 or b[3] in ('hall', 'house', 'chief_hall')] or best
        if part == 'court' and len(self.styles) > 1: best.sort(key=lambda b: (b[0], -b[1]))
        if q and not best: raise B.BuildError('parts.%s: %s has none' % (part, q))
        return min(best, key=lambda b: (b[0], b[1]))[2:] if best and part != 'court' else best[0][2:] if best else None

    def make(self, part, style, use, size=None, seed=0):
        """a species for a part, built once: its file and half extents"""
        key = (part, style.id, use, tuple(size or ()), seed); f = next((f for f, (k, _, _) in self.species.items() if k == key), None)
        if f: return f, self.species[f][2]
        r = {'build': use, 'seed': seed}; r.update({k: self.req[k] for k in ('wealth', 'climate', 'age', 'palette') if k in self.req}); n = part + ('' if not any(k[0] == part for k, _, _ in self.species.values()) else '_%d' % (1 + sum(k[0] == part for k, _, _ in self.species.values())))
        if size: r['size'] = [round(x, 2) for x in size]
        if part in (self.req.get('ages') or {}): r['age'] = self.req['ages'][part]
        r['name'] = '%s, %s' % (self.name(), n.replace('_', ' ')); K = M.build(dict(r, mix=self.mix), self.folder, style.id) if self.mix else B.make(dict(r, style=style.id), {j: style for j in B.JOBS}, self.folder); self.notes += ['%s: %s' % (n, x) for x in K.notes if not x.startswith('mix, ')]
        P = scenery.assemble(scenery.Species(K.d), 0).mesh([], {})['P']; box = (min(p[0] for p in P), min(p[2] for p in P), max(p[0] for p in P), max(p[2] for p in P)); f = n + '.json'; self.species[f] = (key, K.d, box); return f, box

    def name(self): return self.req.get('name') or '%s %s %d' % (' and '.join(s.facts.get('name', s.id).split()[0] for s in self.styles), self.req['site'], self.seed)

    def put(self, part, f, box, x, z, yaw=0, loose=False):
        """stands it there. loose: walls, gates and towers run into each other"""
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)); q = [(a * c + b * s, -a * s + b * c) for a in box[::2] for b in box[1::2]]; w = (x + min(p[0] for p in q), z + min(p[1] for p in q), x + max(p[0] for p in q), z + max(p[1] for p in q))
        for o, l, n in self.boxes:
            if not (l and loose) and w[0] < o[2] and o[0] < w[2] and w[1] < o[3] and o[1] < w[3]: raise B.BuildError('site: %s and %s stand in each other; another size or seed' % (part, n))
        self.boxes.append((w, loose, part)); k = '%s_%d' % (part, 1 + sum(t['id'].rsplit('_', 1)[0] == part for t in self.things)); self.things.append({'id': k, 'species': f, 'at': [round(x, 2), round(z, 2)], 'yaw_deg': yaw}); sid = self.species[f][0][1]; self.area[sid] = self.area.get(sid, 0) + (box[2] - box[0]) * (box[3] - box[1])

    def done(self, W, D, ground):
        t = sum(self.area.values()); L = []
        if self.whole:
            r = self.whole.report; L = ['ground covered: ' + ', '.join('%s %d%%' % (i, round(100 * a / t)) for i, a in sorted(self.area.items(), key=lambda x: -x[1])), 'shared: ' + ('; '.join(r['shared']) or 'nothing')] + ['clash, %s: %s. each building keeps to one style' % (c['axis'], c['say']) for c in r['clash']] + ['one look: %s; one arch: %s' % (r['palette'], r['motif'])] + ['precedent: ' + x for x in r['precedent']] + ['WARNING ' + x for x in r['warnings']]
            if max(self.area, key=self.area.get) != self.styles[0].id: L.append('WARNING %s covers more ground than %s, the lead' % (max(self.area, key=self.area.get), self.styles[0].id))
        L += ['%s: %s, %s' % (f, k[1], k[2]) for f, (k, _, _) in self.species.items()] + sorted(set(self.notes))
        return {'scene': {'scene_version': 1, 'name': self.name(), 'about': 'Set out by lp build from a site request.', 'ground': ground, 'size_m': [round(W, 1), round(D, 1)], 'things': self.things}, 'species': {f: d for f, (_, d, _) in self.species.items()}, 'report': L}


def _palace(S):
    k = S.k; got = {p: S.find(p) for p in WANT}; miss = [p for p, v in got.items() if not v]; S.notes += ['%s: none of the styles has one; left out' % p for p in miss]
    if not got['hall']: raise B.BuildError('site: no style here has a hall')
    hall, hb = S.make('hall', *got['hall']); size = lambda b: (b[2] - b[0], b[3] - b[1]); hw, hd = size(hb); court = S.make('court', *got['court']) if got['court'] else None; cw, cd = size(court[1]) if court else (0, 0); kiosk = S.make('kiosk', *got['kiosk']) if got['kiosk'] and got['kiosk'] != got['hall'] else None; kw, kd = size(kiosk[1]) if kiosk else (0, 0)
    g = 3.5 * k + 1; W = hw + cw + (3 if court else 2) * g + (0 if court else 8 * k); D = max(hd + kd + 2.6 * g, cd + 1.6 * g) + 3 * g; flip = 1 if S.R.random() < .5 else -1; hx = flip * (W / 2 - g - hw / 2); back = -D / 2
    S.put('hall', hall, hb, hx - (hb[0] + hb[2]) / 2, back + g + hd / 2 - (hb[1] + hb[3]) / 2)
    if court: b = court[1]; S.put('court', court[0], b, hx - flip * (hw / 2 + g + cw / 2) - (b[0] + b[2]) / 2, back + g * 1.6 + cd / 2 - (b[1] + b[3]) / 2)
    if kiosk: S.put('kiosk', kiosk[0], kiosk[1], hx, back + 2.2 * g + hd + kd / 2)                                               # it stands in the way from gate to hall: one goes round it
    if got['wall']:
        T = 2.6; r = 0.0; tw = None
        if got['tower']:
            tw = S.make('tower', *got['tower']); r = max(size(tw[1])) / 2 - .5
            for x in (-1, 1):
                for z in (-1, 1): S.put('tower', tw[0], tw[1], x * (W / 2 + 1), z * (D / 2 + 1), 180 if z > 0 else 0, True)         # their doors look into the ground
        gate = S.make('gate', *got['gate']) if got['gate'] else None; gw = size(gate[1])[0] if gate else 5; gx = hx * .55
        def run(x0, z0, x1, z1, yaw): L = math.dist((x0, z0), (x1, z1)); f, b = S.make('wall', *got['wall'], size=[round(L, 1), T]); S.put('wall', f, b, (x0 + x1) / 2, (z0 + z1) / 2, yaw, True)
        X, Z = W / 2 + 1, D / 2 + 1; q = max(0, r - .9); run(-X + q, -Z, X - q, -Z, 180); run(-X, -Z + q, -X, Z - q, 270); run(X, -Z + q, X, Z - q, 90); run(-X + q, Z, gx - gw / 2 + 1.2, Z, 0); run(gx + gw / 2 - 1.2, Z, X - q, Z, 0)
        if gate: S.put('gate', gate[0], gate[1], gx, Z, 0, True)
    return S.done(W + 14, D + 16, A.look(S.styles[0].look('paving')) if A.looks()['materials'][S.styles[0].look('paving').rpartition(':')[2]][0] == 'flagstone' else {'motif': 'soil'})


def _camp(S):
    s = S.styles[0]; uses = s.p('uses', {'house': {}}); big = next((u for u in ('chief_hall', 'hall', 'house') if u in uses), next(iter(uses))); small = next((u for u in ('hut', 'house', 'tent') if u in uses and u != big), big); f, b = S.make('chief', s, big); R0 = max(map(abs, b)); S.put('chief', f, b, 0, 0, 0, True)                       # rings: their spacing is worked out, not tested
    n = int(S.req.get('count', round(5 * S.k))); far = 0
    for i in range(n):
        st = M.ratio(S.pool, range(n), random.Random(S.seed))[i] if len(S.pool) > 1 else s; u = small if st is s else next(iter(st.p('uses', {'house': {}}))); h, hb = S.make('hut', st, u, seed=S.seed + i % 3); r = max(map(abs, hb)); a = 90 + 62 + (360 - 124.0) * i / max(1, n - 1); q = max(R0 + r + 2.2, (r * 2 + 1.2) / (2 * math.sin(math.radians((360 - 124.0) / max(1, n - 1) / 2)))) + S.R.uniform(0, 1.2); x, z = q * math.cos(math.radians(a)), q * math.sin(math.radians(a))
        S.put('hut', h, hb, x, z, round(math.degrees(math.atan2(-x, -z))), True); far = max(far, math.hypot(x, z) + r)
    fence = next(((t, u) for t in S.styles for u, v in t.p('uses', {}).items() if v.get('form') == 'palisade'), None)
    if fence:
        m = 14; q = far + 2.0; L = 2 * q * math.tan(math.pi / m)
        f, b = S.make('fence', fence[0], fence[1], size=[round(L + .15, 1), 2.0])
        for i in range(m):
            a = 90 + 360.0 * i / m
            if i: S.put('fence', f, b, q * math.cos(math.radians(a)), q * math.sin(math.radians(a)), round(90 - a, 2), True)
    return S.done(2 * far + 12, 2 * far + 12, {'motif': 'soil'})


def _street(S):
    n = int(S.req.get('count', round(8 * S.k)))
    if not 2 <= n <= 24: raise B.BuildError('count: 2 to 24')
    who = M.ratio(S.pool, range(n), S.R); lane = 3.4; at = [0.0, 0.0]; deep = 0
    for i in range(n):
        st = who[i]; uses = st.p('uses', {'house': {}}); L = [u for u in uses if u in ('house', 'inn', 'shop', 'tent', 'hut', 'hall')] or list(uses); u = L[0] if i % 4 else L[min(len(L) - 1, 1)]; f, b = S.make('house', st, u, seed=S.seed + sum(who[j] is st for j in range(i)) % 3); s = i % 2; w = b[2] - b[0]; back = S.R.uniform(0, .8); x = at[s] + w / 2; d = lane + back
        S.put('house', f, b, x - (b[0] + b[2]) / 2 * (1 if s else -1), (-d - b[3]) if s else (d + b[3]), 0 if s else 180); at[s] += w + S.R.uniform(.9, 2.4); deep = max(deep, d + b[3] - b[1])
    mid = max(at) / 2
    for t in S.things: t['at'][0] = round(t['at'][0] - mid, 2)
    return S.done(max(at) + 6, 2 * deep + 6, {'motif': 'cobble'})


def site(req, folder='.'): S = Site(req, folder); return {'palace': _palace, 'camp': _camp, 'street': _street}[SITES[req['site']]](S)

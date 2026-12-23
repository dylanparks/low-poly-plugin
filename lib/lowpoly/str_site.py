"""Several buildings that belong together, each a species of its own, set out as a scene for lp scn scene: a palace or castle, a camp, a street. Standard library only.

  {"site": "palace", "style": "stone_castle", "size": "m", "seed": 2, "name": "..."}          or with "mix" (str_mix.py) in place of "style"
  site      palace   a walled ground: gate, towers, great hall, court house, kiosk, as far as the style has them          (also "castle")
            camp     a big hut or hall, smaller ones round it that face it, a fence with a way in
            street   houses in two rows along a lane, no two alike; "count" says how many
  parts     {"hall": "ottoman"}: who builds which part, over the usual split. In a mix the lead has walls, towers and gate; hall and court go to whichever of the others has them
  plan      the ring of a palace or castle: square, cut (a front corner taken off by a slanting wall), long (deeper, a tower in the middle of each side), cut_long. Left out: the seed chooses,
            and where the gate stands with it
  ground    what lies under it all: a material ("flagstone", "soil", "turf", "gravel" ...) or one as in a species, {"motif": ...}; left out: the style's
  thick_m   how thick the walls round it are (2.6; a great castle 3.5 to 6.5); they carry a walk, and two flights of steps lead up to it from inside
  blend     in the mix: {"site": {"viking_hall": 2, "box_frame_hall": 1}}: two houses in three from one

WHY NOT ONE SPECIES. A building may use 8 materials and a few thousand triangles; a castle is a dozen of them. As a scene each part hides its own roof, is judged with the system of the style that built it, and is used again.
In a mix each building is whole and of one style, with the lead's stone and one accent of its own (str_mix.py); time may be mixed too: "ages" {"wall": 0.9, "hall": 0.3}, an old fortress round a younger palace.

THE GROUND. A palace, castle or camp comes with "yard" in its scene: the open ground, its ways in, what stands there, and what each part of it is for: "ways" and named "zones" (stable, smith, store, garden,
wood, well, muster; in a camp fire and animals), str_yard.py. lp compose furnishes them.

  site(request, folder) -> {'scene': {...}, 'species': {file: {...}}, 'report': [lines]}        Raises BuildError when parts don't fit"""
import math, random

from lowpoly import fx, scenery, str_build as B, scn_materials, str_far, str_mix as M, str_styles as A, str_yard

WANT = {'wall': ('curtain',), 'gate': ('gate',), 'tower': ('tower', 'shaft'), 'hall': ('domed', 'nave', 'delve', 'keep', 'tiers', 'pavilion', 'temple', 'pods', 'house'), 'court': ('court',), 'kiosk': ('kiosk', 'pavilion')}
SAYS = {'site', 'style', 'mix', 'parts', 'ages', 'size', 'seed', 'name', 'count', 'wealth', 'climate', 'age', 'palette', 'thick_m', 'detail', 'plan', 'ground'}
PLANS = ('cut_long', 'square', 'square', 'cut', 'long')                  # by the seed
PARTS = {'parts': tuple(WANT), 'ages': tuple(WANT) + ('chief', 'hut', 'fence', 'house')}
SITES = {'palace': 'palace', 'castle': 'palace', 'camp': 'camp', 'street': 'street'}


class Site:
    def __init__(self, req, folder):
        self.req, self.folder, self.seed = req, folder, req.get('seed', 0); err = ['%s: not a word of a site%s; it takes %s' % (k, B.near(k, SAYS), ', '.join(sorted(SAYS))) for k in sorted(set(req) - SAYS)]
        if req.get('site') not in SITES: err.append('site: one of %s' % ', '.join(SITES))
        if req.get('detail', 'full') not in ('full', 'far'): err.append('detail: full or far')
        if not isinstance(req.get('size', 'm'), str) or req.get('size', 'm') not in B.SIZES: err.append('size: s, m or l')
        err += B._faults(dict({k: v for k, v in req.items() if k in B.SAYS and k not in ('size', 'detail', 'style', 'mix')}, style='any'), folder)          # what it says as a single building does
        if not isinstance(req.get('style') or '', str): err.append('style: an id (lp build --styles)')
        if 'count' in req and not (isinstance(req['count'], int) and not isinstance(req['count'], bool) and 2 <= req['count'] <= 24): err.append('count: whole, 2 to 24')
        for k in ('parts', 'ages'):
            if not isinstance(req.get(k) or {}, dict): err.append('%s: {part: %s}, parts: %s' % (k, 'style id' if k == 'parts' else '0 fresh to 1 weathered', ', '.join(PARTS[k]))); continue
            err += ['%s.%s: no such part%s (have: %s)' % (k, p, B.near(p, PARTS[k]), ', '.join(PARTS[k])) for p in req.get(k) or {} if p not in PARTS[k]] + ['%s.%s: %s' % (k, p, 'a style id' if k == 'parts' else '0 fresh to 1 weathered') for p, v in (req.get(k) or {}).items() if not (isinstance(v, str) if k == 'parts' else B._num(v) and 0 <= v <= 1)]
        if req.get('plan') is not None and (req['plan'] not in PLANS or SITES.get(req.get('site')) != 'palace'): err.append('plan: %s, for a palace or castle' % ', '.join(sorted(set(PLANS))))
        self.floor = {'motif': req['ground']} if isinstance(req.get('ground'), str) else req.get('ground')
        if self.floor is not None: err += [e.replace('species.materials.', '') for e in scn_materials.faults({'scn_version': 1, 'name': 'g', 'materials': {'ground': self.floor}})] if isinstance(self.floor, dict) else ['ground: a material\'s name, or {"motif": ...}']
        if not B._num(req.get('thick_m', 2.6)) or not 1.8 <= req.get('thick_m', 2.6) <= 6.5: err.append('thick_m: 1.8 to 6.5')
        if err: raise B.BuildError('; '.join(err))
        s = req.get('style'); s = A.get(s, folder) if s and not req.get('mix') else None; self.mix = req.get('mix') or (s['mix'] if isinstance(s, dict) else None)
        if not self.mix and s is None: raise B.BuildError('site: "style" or "mix"')
        if not isinstance(self.mix or {}, (dict, list)): raise M.MixError('mix: {"lead": id, "support": id, "accent": id} or a list of ids, the lead first')
        if isinstance(self.mix, dict):
            p = self.mix.get('blend') or {}
            if not isinstance(p, dict): raise M.MixError('mix.blend: {job or "site": {style id: how much}}')
            if p.get('site') is not None and not (isinstance(p['site'], dict) and p['site'] and all(B._num(v) and v > 0 for v in p['site'].values())): raise M.MixError('mix.blend.site: {style id: how much, over 0}')
        if self.mix:
            mix = dict(self.mix) if isinstance(self.mix, dict) else dict(zip(('lead', 'support', 'accent'), self.mix), **({'also': self.mix[3:]} if len(self.mix) > 3 else {}))
            pool = (mix.get('blend') or {}).get('site'); mix['blend'] = {k: v for k, v in (mix.get('blend') or {}).items() if k != 'site'}; self.mix = mix; self.whole = M.Mix(mix, folder, self.seed, None, mix['lead']) if mix.get('lead') and mix.get('support') else M.Mix(mix, folder)
            self.styles = self.whole.main; self.pool = [(A.get(k, folder), float(v)) for k, v in pool.items()] if pool else [(x, w) for x, w in zip(self.styles, (3.0, 2.0, 1.0))]
        else: self.styles, self.pool, self.whole = [s], [(s, 1.0)], None
        self.species, self.things, self.boxes, self.area, self.notes = {}, [], [], {}, []; self.high, self.ways, self.yard = {}, {}, None; self.R = random.Random('site/%d' % self.seed); self.k = B.SIZES[req.get('size', 'm')]

    def find(self, part):
        """(style, use) for a part, or None: a mix gives the lead its walls, and the great things inside to the others first"""
        L = self.styles if part in ('wall', 'gate', 'tower', 'kiosk') else self.styles[1:] + self.styles[:1]; q = (self.req.get('parts') or {}).get(part)
        if q: L = [A.get(q, self.folder)]
        best = [(WANT[part].index(f), i, s, u) for i, s in enumerate(L) for u, v in s.p('uses', {'house': {}}).items() for f in [v.get('form') or s.p('form', 'house')] if f in WANT[part]]
        if part == 'hall': best = [b for b in best if b[0] < 8 or b[3] in ('hall', 'house', 'chief_hall')] or best
        if part == 'court' and len(self.styles) > 1: best.sort(key=lambda b: (b[0], -b[1]))
        if q and not best: raise B.BuildError('parts.%s: %s has none' % (part, q))
        return min(best, key=lambda b: (b[0], b[1]))[2:] if best and part != 'court' else best[0][2:] if best else None

    def make(self, part, style, use, size=None, seed=0, stair=None, walk=None):
        """a species for a part, built once: its file and half extents"""
        key = (part, style.id, use, tuple(size or ()), seed, stair, str(walk)); f = next((f for f, (k, _, _) in self.species.items() if k == key), None)
        if f: return f, self.species[f][2]
        r = {'build': use, 'seed': seed}; r.update({k: self.req[k] for k in ('wealth', 'climate', 'age', 'palette') if k in self.req}); n = part + ('' if not any(k[0] == part for k, _, _ in self.species.values()) else '_%d' % (1 + sum(k[0] == part for k, _, _ in self.species.values())))
        if size: r['size'] = [round(x, 2) for x in size]
        if stair is not None: r['stair'] = stair
        if walk: r['walk'] = walk
        if part in (self.req.get('ages') or {}): r['age'] = self.req['ages'][part]
        r['name'] = '%s, %s' % (self.name(), n.replace('_', ' ')); K = M.build(dict(r, mix=self.mix), self.folder, style.id) if self.mix else B.make(dict(r, style=style.id), {j: style for j in B.JOBS}, self.folder); self.notes += ['%s: %s' % (n, x) for x in K.notes if not x.startswith('mix, ')]
        I = scenery.assemble(scenery.Species(K.d), 0); P = I.mesh([], {})['P']; self.high[n + '.json'] = max(p[1] for p in P); way = [(s.pos, fx.qrot(s.q, (0, 0, 1)), s.extras.get('width_m', 1.2)) for s in I.sp.bases[I.base].sockets if s.group == 'door']; low = min([w[0][1] for w in way], default=0); self.ways[n + '.json'] = [w for w in way if w[0][1] < max(1.6, low + .3)]; box = (min(p[0] for p in P), min(p[2] for p in P), max(p[0] for p in P), max(p[2] for p in P)); f = n + '.json'; self.species[f] = (key, K.d, box); return f, box

    def name(self): return self.req.get('name') or '%s %s %d' % (' and '.join(s.facts.get('name', s.id).split()[0] for s in self.styles), self.req['site'], self.seed)

    def put(self, part, f, box, x, z, yaw=0, loose=False):
        """stands it there. loose: walls, gates and towers run into each other"""
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)); q = [(a * c + b * s, -a * s + b * c) for a in box[::2] for b in box[1::2]]; w = (x + min(p[0] for p in q), z + min(p[1] for p in q), x + max(p[0] for p in q), z + max(p[1] for p in q))
        if part == 'tower': m = max(map(abs, box)); w = (x - m, z - m, x + m, z + m)          # round: turned it takes no more room
        for o, l, n in self.boxes:
            if not (l and loose) and w[0] < o[2] and o[0] < w[2] and w[1] < o[3] and o[1] < w[3]: raise B.BuildError('site: %s and %s stand in each other; another size or seed' % (part, n))
        self.boxes.append((w, loose, part)); k = '%s_%d' % (part, 1 + sum(t['id'].rsplit('_', 1)[0] == part for t in self.things)); self.things.append({'id': k, 'species': f, 'at': [round(x, 2), round(z, 2)], 'yaw_deg': yaw}); sid = self.species[f][0][1]; self.area[sid] = self.area.get(sid, 0) + (box[2] - box[0]) * (box[3] - box[1])

    def done(self, W, D, ground):
        t = sum(self.area.values()); L = []
        if self.whole:
            r = self.whole.report; L = ['ground covered: ' + ', '.join('%s %d%%' % (i, round(100 * a / t)) for i, a in sorted(self.area.items(), key=lambda x: -x[1])), 'shared: ' + ('; '.join(r['shared']) or 'nothing')] + ['clash, %s: %s. each building keeps to one style' % (c['axis'], c['say']) for c in r['clash']] + ['one look: %s; one arch: %s' % (r['palette'], r['motif'])] + ['precedent: ' + x for x in r['precedent']] + ['WARNING ' + x for x in r['warnings']]
            if max(self.area, key=self.area.get) != self.styles[0].id: L.append('WARNING %s covers more ground than %s, the lead' % (max(self.area, key=self.area.get), self.styles[0].id))
        L += ['%s: %s, %s' % (f, k[1], k[2]) for f, (k, _, _) in self.species.items()] + sorted(set(self.notes))
        return {'scene': {'scene_version': 1, 'name': self.name(), 'about': 'Set out by lp build from a site request.', 'ground': self.floor or ground, 'size_m': [round(W, 1), round(D, 1)], **({'yard': self.yard} if self.yard else {}), 'things': self.things}, 'species': {f: str_far.thin(d) if self.req.get('detail') == 'far' else d for f, (_, d, _) in self.species.items()}, 'report': L}


def _palace(S):
    k = S.k; got = {p: S.find(p) for p in WANT}; miss = [p for p, v in got.items() if not v]; S.notes += ['%s: none of the styles has one; left out' % p for p in miss]
    if not got['hall']: raise B.BuildError('site: no style here has a hall')
    hall, hb = S.make('hall', *got['hall']); size = lambda b: (b[2] - b[0], b[3] - b[1]); hw, hd = size(hb); court = S.make('court', *got['court']) if got['court'] else None; cw, cd = size(court[1]) if court else (0, 0); kiosk = S.make('kiosk', *got['kiosk']) if got['kiosk'] and got['kiosk'] != got['hall'] else None; kw, kd = size(kiosk[1]) if kiosk else (0, 0)
    g = 3.5 * k + 1; g = max(g, 1.42 * (float(S.req.get('thick_m', 2.6)) / 2 + .95) + .4) if got['tower'] else g; W = hw + cw + (3 if court else 2) * g + (0 if court else 8 * k) + 4 * max(0.0, float(S.req.get('thick_m', 2.6)) - 3.5); D = max(hd + kd + 2.6 * g, cd + 1.6 * g) + 3 * g; form = S.req.get('plan') or PLANS[S.seed % 5]; W, D = W * (1.08 if 'cut' in form else 1), D * (1.18 if 'long' in form else 1); flip = 1 if S.R.random() < .5 else -1; hx = flip * (W / 2 - g - hw / 2); back = -D / 2
    S.put('hall', hall, hb, hx - (hb[0] + hb[2]) / 2, back + g + hd / 2 - (hb[1] + hb[3]) / 2)
    if court: b = court[1]; S.put('court', court[0], b, hx - flip * (hw / 2 + g + cw / 2) - (b[0] + b[2]) / 2, back + g * 1.6 + cd / 2 - (b[1] + b[3]) / 2)
    if kiosk: S.put('kiosk', kiosk[0], kiosk[1], hx, back + 2.2 * g + hd + kd / 2)                                               # it stands in the way from gate to hall: one goes round it
    gx = hx * (-.4 if form == 'long' else .55)                                    # the gate: on the hall's side of the front, or across from it
    if got['wall']:
        T = float(S.req.get('thick_m', 2.6)); r = 0.0; tw = None; high = S.make('wall', *got['wall'], size=[8, T]); high = (S.species.pop(high[0])[1].get('storeys') or {}).get('1', {}).get('floor_m', 6.0)          # how high its walk lies
        if got['tower']:                                     # on the corners, the door across the yard; on the walk's level a door to the wall on either side. Wide enough that the walls leave room for its own door
            u = got['tower'][0].p('uses', {}).get(got['tower'][1], {}).get('plan') or got['tower'][0].p('plan', [6.4, 6.4]); d = round(max(min(u) * k, 2 * 1.42 * (T / 2 + .95)), 1); r = d / 2
        gate = S.make('gate', *got['gate'], walk={'at_m': high}) if got['gate'] else None; gw = size(gate[1])[0] if gate else 5
        def run(x0, z0, x1, z1, yaw, stair=None): L = math.dist((x0, z0), (x1, z1)); f, b = S.make('wall', *got['wall'], size=[round(L, 1), T], stair=stair); S.put('wall', f, b, (x0 + x1) / 2, (z0 + z1) / 2, yaw, True)
        X, Z = W / 2 + 1, D / 2 + 1; q = max(0, r - .9); e = -flip; C = 0.0
        if 'cut' in form: b = max(1.5, T - 1.2); gx = flip * max(0.0, X - r - gw / 2 - b); C = min(.34 * D, X + abs(gx) - gw / 2 - r - b); C = C if C * 1.41 > 2 * r + 2.5 else 0.0          # C: how much of the front corner on side e a slanting wall takes
        def tower(x, z, yaw, doors):
            if got['tower']: f, b = S.make('tower', *got['tower'], size=[2 * r, 2 * r], walk={'at_m': high, 'doors': doors}); S.put('tower', f, b, x, z, yaw, True)
        for x in (-1, 1):
            for z in (-1, 1):
                if not (C and x == e and z == 1): tower(x * X, z * Z, round(math.degrees(math.atan2(-x, -z))) % 360, [45, 135])
        if C: tower(e * X, Z - C, (-e * 112.5) % 360, [22.5, 157.5]); tower(e * (X - C), Z, (-e * 157.5) % 360, [22.5, 157.5])          # each looks inward between its two walls
        run(-X + q, -Z, X - q, -Z, 180)
        for x in (-1, 1):
            a, b = -Z + q, Z - q - (C if x == e else 0); yaw = 270 if x < 0 else 90; m = (a + b) / 2
            if 'long' in form and got['tower'] and b - a > 4 * r + 16: tower(x * X, m, -x * 90 % 360, [0, 180]); run(x * X, a, x * X, m - q, yaw, (a - m + q) / 2 + 1.5); run(x * X, m + q, x * X, b, yaw)
            else: run(x * X, a, x * X, b, yaw, (a - b) / 2 + 1.5)
        l, k = -X + q + (C if e < 0 else 0), X - q - (C if e > 0 else 0); run(l, Z, gx - gw / 2 + 1.2, Z, 0); run(gx + gw / 2 - 1.2, Z, k, Z, 0)
        if C: h = q * math.sqrt(.5); run(e * (X - h), Z - C + h, e * (X - C + h), Z - h, 45 * e % 360)
        if gate: S.put('gate', gate[0], gate[1], gx, Z, 0, True)
        S.yard = _yard(S, X - T / 2, Z - T / 2, gx); S.notes += str_yard.plan(S.yard, S.req['site'])
    else: S.yard = _yard(S, W / 2, D / 2, gx); S.notes += str_yard.plan(S.yard, S.req['site'], walled=False)
    return S.done(W + 14, D + 16, A.look(S.styles[0].look('paving')) if A.looks()['materials'][S.styles[0].look('paving').rpartition(':')[2]][0] == 'flagstone' else {'motif': 'soil'})


def _yard(S, X, Z, gx):
    """the ground inside the walls as lp compose reads it: the way in, the doors of the houses, and what stands there"""
    doors = [{'id': 'gate', 'wall': 'S', 'at_m': round(gx + X, 2), 'width_m': 3.0, 'landing_m': 3.0, 'main': True}]; solid = []; turn = lambda a, y: (a[0] * math.cos(y) + a[2] * math.sin(y), -a[0] * math.sin(y) + a[2] * math.cos(y))
    for t, (w, loose, part) in zip(S.things, S.boxes):
        x0, z0, x1, z1 = max(w[0], -X), max(w[1], -Z), min(w[2], X), min(w[3], Z); y = math.radians(t['yaw_deg'])
        if part == 'wall' and t['yaw_deg'] % 90:             # a wall across a corner: it, and all behind it
            l, h = max(b[2] - b[0] for b in (S.species[t['species']][2],)), S.species[t['species']][2]; n = (math.sin(y), math.cos(y)); far = (abs(n[0]) * X + abs(n[1]) * Z) - (n[0] * t['at'][0] + n[1] * t['at'][1]); a, b = h[1], max(far, h[3]); c = (t['at'][0] + n[0] * (a + b) / 2, t['at'][1] + n[1] * (a + b) / 2); l += 2 * (b - a) * .3
            solid.append({'id': t['id'], 'rect': [round(v, 2) for v in (c[0] + X - l / 2, c[1] + Z - (b - a) / 2, l, b - a)], 'turn': t['yaw_deg'], 'height_m': round(S.high[t['species']], 2)}); continue
        if part == 'tower':                                  # turned to the middle of the yard, and so is its door
            r = (w[2] - w[0]) / 2; solid.append({'id': t['id'], 'rect': [round(v, 2) for v in (t['at'][0] + X - r, t['at'][1] + Z - r, 2 * r, 2 * r)], 'turn': t['yaw_deg'], 'height_m': round(S.high[t['species']], 2)}); q = max(S.ways[t['species']], key=lambda s: (s[1][2], s[2]), default=None)
            if q: p = turn((q[0][0], 0, r), y); doors.append({'id': t['id'], 'wall': None, 'at': [round(t['at'][0] + p[0] + X, 2), round(t['at'][1] + p[1] + Z, 2)], 'turn': t['yaw_deg'], 'width_m': round(max(1.0, min(3.0, q[2])), 2), 'landing_m': 1.5, 'main': False})
            continue
        up = [p for b in S.species[t['species']][1]['bases'].values() for p in b['pieces'] if p['id'] == 'steps']; L = [(t['id'], x0, z0, x1, z1)]
        if up:                                               # a wall with steps on its inner face: the steps, and the piers beside them
            u = up[0]; n = round(u['rise_m'] / u['step_m'][0]); a, b = u['at'][0], u['at'][0] + n * u['step_m'][1] + 1.8; e = u['at'][2]; Q = [turn((x, 0, z), y) for x in (a, b) for z in (e - u['width_m'] / 2, e + u['width_m'] / 2)]; Q = [(q[0] + t['at'][0], q[1] + t['at'][1]) for q in Q]; f = [min(q[0] for q in Q), min(q[1] for q in Q), max(q[0] for q in Q), max(q[1] for q in Q)]
            L = [(t['id'], x0, z0, min(x1, -X + .75) if x0 < 0 else x1, z1) if x0 < 0 else (t['id'], max(x0, X - .75), z0, x1, z1), (t['id'] + '_steps', max(f[0], -X), f[1], min(f[2], X), f[3])]; low = turn((u['at'][0], 0, e), y)[1] + t['at'][1]; first = 'S' if abs(low - f[3]) < abs(low - f[1]) else 'N'
        for i, x0, z0, x1, z1 in L:
            if x1 - x0 > .15 and z1 - z0 > .15 and not (part == 'gate' and z1 - z0 < 3): solid.append({'id': i, 'rect': [round(v, 2) for v in (x0 + X, z0 + Z, x1 - x0, z1 - z0)], 'turn': 0, 'height_m': round(S.high[t['species']], 2), **({'foot': first} if i.endswith('_steps') else {})})
        if loose: continue
        x0, z0, x1, z1 = w; p, n, wide = max(((turn(p, y), turn(n, y), wide) for p, n, wide in S.ways[t['species']]), key=lambda s: (s[1][1], s[2]), default=(None, None, None))
        if p is None: continue
        s = 'E' if n[0] > .7 else 'W' if n[0] < -.7 else 'S' if n[1] > 0 else 'N'; at = {'E': (x1, t['at'][1] + p[1]), 'W': (x0, t['at'][1] + p[1]), 'S': (t['at'][0] + p[0], z1), 'N': (t['at'][0] + p[0], z0)}[s]
        doors.append({'id': t['id'], 'wall': None, 'at': [round(at[0] + X, 2), round(at[1] + Z, 2)], 'turn': {'S': 0, 'E': 90, 'N': 180, 'W': 270}[s], 'width_m': round(max(1.2, min(3.0, wide)), 2), 'landing_m': 1.5, 'main': False})
    return {'rect': [round(-X, 3), round(-Z, 3), round(2 * X, 3), round(2 * Z, 3)], 'doors': doors, 'solid': solid}


def _ring(S, q, gap):
    """the ground of a round camp, q its radius: the way in from the south, each house where it stands and as it is turned, and the four corners that lie outside"""
    doors = [{'id': 'gate', 'wall': 'S', 'at_m': round(q, 2), 'width_m': round(min(4.0, gap), 2), 'landing_m': 2.0, 'main': True}]; solid = []
    for t in S.things:
        b = S.species[t['species']][2]; a = math.radians(t['yaw_deg']); turn = lambda x, z: (t['at'][0] + q + x * math.cos(a) + z * math.sin(a), t['at'][1] + q - x * math.sin(a) + z * math.cos(a)); c = turn((b[0] + b[2]) / 2, (b[1] + b[3]) / 2); w, d = b[2] - b[0], b[3] - b[1]
        solid.append({'id': t['id'], 'rect': [round(v, 2) for v in (c[0] - w / 2, c[1] - d / 2, w, d)], 'turn': t['yaw_deg'] % 360, 'height_m': round(S.high[t['species']], 2)}); s = max(S.ways[t['species']], key=lambda s: (s[1][2], s[2]), default=None)
        if s: p = turn(s[0][0], b[3] if s[1][2] > .7 else s[0][2]); doors.append({'id': t['id'], 'wall': None, 'at': [round(p[0], 2), round(p[1], 2)], 'turn': round((t['yaw_deg'] + math.degrees(math.atan2(s[1][0], s[1][2]))) % 360, 2), 'width_m': round(max(1.0, min(3.0, s[2])), 2), 'landing_m': 1.5, 'main': False})
    for i, (x, z) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))): w, d = 2 * q * .85, q * .42; c = [q + v * (q + d / 2) * math.sqrt(.5) for v in (x, z)]; solid.append({'id': 'outside_%d' % (i + 1), 'rect': [round(v, 2) for v in (c[0] - w / 2, c[1] - d / 2, w, d)], 'turn': 45 if x == z else 135, 'height_m': 2.0})
    return {'rect': [round(-q, 3), round(-q, 3), round(2 * q, 3), round(2 * q, 3)], 'doors': doors, 'solid': solid}


def _camp(S):
    s = S.styles[0]; uses = s.p('uses', {'house': {}}); big = next((u for u in ('chief_hall', 'hall', 'house') if u in uses), next(iter(uses))); small = next((u for u in ('hut', 'house', 'tent') if u in uses and u != big), big); f, b = S.make('chief', s, big); R0 = max(map(abs, b)); S.put('chief', f, b, 0, 0, 0, True)                       # rings: their spacing is worked out, not tested
    n = int(S.req.get('count', round(5 * S.k))); far = 0
    for i in range(n):
        st = M.ratio(S.pool, range(n), random.Random(S.seed))[i] if len(S.pool) > 1 else s; u = small if st is s else next(iter(st.p('uses', {'house': {}}))); h, hb = S.make('hut', st, u, seed=S.seed + i % 3); r = max(map(abs, hb)); a = 90 + 62 + (360 - 124.0) * i / max(1, n - 1); q = max(R0 + r + 2.2, (r * 2 + 1.2) / (2 * math.sin(math.radians((360 - 124.0) / max(1, n - 1) / 2)))) + S.R.uniform(0, 1.2); x, z = q * math.cos(math.radians(a)), q * math.sin(math.radians(a))
        S.put('hut', h, hb, x, z, round(math.degrees(math.atan2(-x, -z))), True); far = max(far, math.hypot(x, z) + r)
    m = 14; q = far + 2.0; S.yard = _ring(S, q, 2 * q * math.tan(math.pi / m) - .3)
    fence = next(((t, u) for t in S.styles for u, v in t.p('uses', {}).items() if v.get('form') == 'palisade'), None)
    if fence:
        L = 2 * q * math.tan(math.pi / m)
        f, b = S.make('fence', fence[0], fence[1], size=[round(L + .15, 1), 2.0])
        for i in range(m):
            a = 90 + 360.0 * i / m
            if i: S.put('fence', f, b, q * math.cos(math.radians(a)), q * math.sin(math.radians(a)), round(90 - a, 2), True)
    S.notes += str_yard.plan(S.yard, 'camp', lambda x, z: math.hypot(x - q, z - q) < q - 1.2, walled=False); return S.done(2 * far + 12, 2 * far + 12, {'motif': 'soil'})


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


def site(req, folder='.'):
    S = Site(req, folder)
    try: out = {'palace': _palace, 'camp': _camp, 'street': _street}[SITES[req['site']]](S)
    except fx.FxError as e: raise B.BuildError('the site cannot be built: %s' % e) from e
    if SITES[req['site']] == 'palace' and not any(t['id'].startswith(('wall_', 'gate_', 'tower_')) for t in S.things): out['report'].append('WARNING a %s without walls, gate or towers: %s has none; "mix" in a style that builds them, or "parts" {"wall": style, "gate": style, "tower": style}' % (req['site'], ' and '.join(s.id for s in S.styles)))
    return out

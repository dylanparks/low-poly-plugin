"""What the ground between the walls of a castle, a palace or a camp is for: ways first, then a named zone for each kind of work, so that whoever furnishes the yard (lp compose) knows where a stable
belongs. str_site.py calls it and writes the result into the scene's "yard". Standard library only.

  plan(yard, kind, inside=None, scale=1.0, walled=True) -> notes      adds to yard ({"rect", "doors", "solid"}, metres from its north-west corner, +z south, as in profiles/places/FORMAT.md):
    "ways"    [{"id": "cart_way", "to": "hall_1", "width_m": 3.0, "points": [[x, z], ...]}]     as a layout's "ways": nothing solid stands within half the width of the line. The cart way runs from the gate to
              the hall; foot ways to the other doors and to the wall stairs
    "zones"   [{"id": "stable", "use": "stable", "rect": [x, z, width, depth], "back": "W", "turn": 90, "roles": ["trough", ...], "near": "gate", "why": "..."}]
              rect    free of solids, doors' landings, ways and other zones, with a lane between them        back    the side with a wall behind it ("N" "E" "S" "W"), null: open all round
              turn    the way its front looks: 0 to +z, 90 to +x, 180 to -z, 270 to -x                        roles   what belongs there, by the names of profiles/places/classes.json, the main thing first
    USES      stable store smith garden wood well muster    (palace: garden is the greater, a guard's muster ground smaller)      camp: fire well animals store smith wood muster
  walled False: an open ground, so what wants a wall at its back gets the edge, and "back" is null. A yard too small for all leaves out the last ones and the notes say which. inside(x, z): False where the ground is not in the yard (a round camp in a square).

WHY THERE. Horses and carts come through the gate: stable and smith near it, the smith away from thatch and garden for its sparks. Store and wood near the hall's kitchen. The garden along the north wall, in
the sun. The well where all pass, beside the way and never on it. What stays free is the muster ground: the largest open rectangle left, for a crowd, a fight or a market."""
import math

CELL = .5
OUT = {'N': 0, 'W': 90, 'S': 180, 'E': 270}                                                 # a zone with its back to the north wall looks south
#          use       along, deep  back   what draws it (+) or drives it off (-)                 roles                                                               why
CASTLE = (('well', 3.2, 3.2, False, {'hall': 1.0, 'way': 2.5}, ('well', 'trough', 'bucket'), 'where all pass, beside the way'),
          ('stable', 9.0, 4.5, True, {'gate': 1.0, 'hall': -.3}, ('trough', 'hay_stack', 'picket_line', 'cart', 'dung_heap', 'fence_run'), 'horses and carts come in by the gate'),
          ('smith', 5.5, 4.5, True, {'gate': .8, 'hall': -.6, 'stable': .4}, ('forge', 'anvil', 'water_tub', 'grindstone', 'coal_bin', 'workbench'), 'near the horses, its sparks away from the hall'),
          ('store', 6.0, 4.0, True, {'hall': 1.0, 'stable': -.2}, ('barrel', 'crate', 'sack', 'handcart', 'cask_rack', 'bale'), 'what the kitchen fetches every day'),
          ('garden', 8.0, 4.5, True, {'hall': .8, 'stable': -.4, 'smith': -.4, 'sun': 3.0}, ('vegetable_bed', 'physic_bed', 'herb_clump', 'beehive', 'garden_bench', 'fruit_tree'), 'the cook\'s beds, against a wall in the sun'),
          ('wood', 4.0, 2.2, True, {'hall': .8, 'store': .5}, ('woodpile', 'chopping_block', 'rack_wood', 'saw_horse'), 'dry against a wall, near the fires'),
          ('muster', 8.0, 8.0, False, {}, ('rack_weapon', 'standard', 'stake_run'), 'kept open: drill, market, fight'))
PALACE = (('garden', 14.0, 9.0, True, {'hall': .8, 'sun': 2.0, 'gate': -.3}, ('flower_bed', 'hedge_run', 'clipped_cone', 'basin', 'garden_bench', 'fruit_tree'), 'the ruler looks on it from the hall'),) + tuple(z for z in CASTLE if z[0] != 'garden')
CAMP = (('fire', 5.0, 5.0, False, {'hall': 1.0, 'mid': .3}, ('campfire', 'fallen_log', 'stump', 'fuel_stack'), 'before the chief\'s door, seen from every hut'),
        ('well', 2.6, 2.6, False, {'way': 1.5, 'mid': .5}, ('well', 'trough', 'bucket'), 'where all pass, beside the way'),
        ('animals', 5.0, 4.0, False, {'gate': 1.0, 'hall': -.3}, ('picket_line', 'fence_run', 'trough', 'hay_stack', 'dung_heap'), 'beasts near the way in'),
        ('store', 4.0, 3.0, False, {'hall': 1.0}, ('barrel', 'crate', 'sack', 'handcart', 'bale'), 'under the chief\'s eye'),
        ('smith', 4.0, 3.5, False, {'gate': .5, 'hall': -.4}, ('forge', 'anvil', 'water_tub', 'grindstone'), 'its sparks away from the huts'),
        ('wood', 3.0, 2.0, False, {'fire': .8}, ('woodpile', 'chopping_block', 'fallen_log'), 'near the fire'),
        ('muster', 5.0, 5.0, False, {}, ('standard', 'rack_weapon'), 'kept open: drill, quarrel, dance'))
WANTS = {'castle': CASTLE, 'palace': PALACE, 'camp': CAMP}


class _Grid:
    """what is taken, in half metres, and how many taken cells any rectangle holds"""
    def __init__(self, w, d, inside=None):
        self.w, self.d = w, d; self.nx, self.nz = int(w / CELL + 1e-6), int(d / CELL + 1e-6); self.on = [[bool(inside) and not inside((i + .5) * CELL, (j + .5) * CELL) for i in range(self.nx)] for j in range(self.nz)]; self.sum = None

    def _span(self, a, b, n): return max(0, int(math.floor(a / CELL + 1e-6))), min(n, int(math.ceil(b / CELL - 1e-6)))

    def take(self, x, z, w, d, grow=0.0):
        i0, i1 = self._span(x - grow, x + w + grow, self.nx); j0, j1 = self._span(z - grow, z + d + grow, self.nz); self.sum = None
        for j in range(j0, j1): self.on[j][i0:i1] = [True] * max(0, i1 - i0)

    def turned(self, r, turn, grow=0.0):
        """a rectangle turned about its middle"""
        if turn % 180 == 0: self.take(*r, grow=grow); return
        x, z, w, d = r; cx, cz = x + w / 2, z + d / 2; a = math.radians(turn); c, s = math.cos(a), math.sin(a); R = math.hypot(w, d) / 2 + grow; self.sum = None
        for j in range(max(0, int((cz - R) / CELL)), min(self.nz, int((cz + R) / CELL) + 1)):
            for i in range(max(0, int((cx - R) / CELL)), min(self.nx, int((cx + R) / CELL) + 1)):
                u, v = (i + .5) * CELL - cx, (j + .5) * CELL - cz
                if abs(u * c - v * s) <= w / 2 + grow + .1 and abs(u * s + v * c) <= d / 2 + grow + .1: self.on[j][i] = True

    def line(self, P, wide):
        n = wide / 2 / CELL; self.sum = None
        for a, b in zip(P, P[1:]):
            L = math.dist(a, b); m = max(1, int(L / .4))
            for k in range(m + 1):
                x, z = a[0] + (b[0] - a[0]) * k / m, a[1] + (b[1] - a[1]) * k / m; ci, cj = x / CELL - .5, z / CELL - .5
                for j in range(max(0, int(cj - n)), min(self.nz, int(cj + n) + 2)):
                    for i in range(max(0, int(ci - n)), min(self.nx, int(ci + n) + 2)):
                        if math.hypot(i - ci, j - cj) <= n: self.on[j][i] = True

    def free(self, i, j, m, n):
        if i < 0 or j < 0 or i + m > self.nx or j + n > self.nz: return False
        if self.sum is None:
            S = [[0] * (self.nx + 1)]
            for row in self.on:
                t = 0; r = [0]
                for k, v in enumerate(row): t += v; r.append(S[-1][k + 1] + t)
                S.append(r)
            self.sum = S
        S = self.sum; return S[j + n][i + m] - S[j][i + m] - S[j + n][i] + S[j][i] == 0


def _route(G, a, b, clear):
    """the shortest way over free ground that keeps `clear` metres from what is solid, as few straight runs; None: there is none"""
    n = max(1, int(round(2 * clear / CELL))); h = n // 2; ok = lambda i, j: G.free(i - h, j - h, n, n); cell = lambda p: (min(G.nx - 1, max(0, int(p[0] / CELL))), min(G.nz - 1, max(0, int(p[1] / CELL))))
    def near(p):
        c = cell(p); return min(((i, j) for i in range(c[0] - 8, c[0] + 9) for j in range(c[1] - 8, c[1] + 9) if ok(i, j)), key=lambda q: (q[0] - c[0]) ** 2 + (q[1] - c[1]) ** 2, default=None)
    s, t = near(a), near(b)
    if s is None or t is None: return None
    import heapq
    D, up, Q = {s: 0.0}, {}, [(0.0, s)]
    while Q:
        f, c = heapq.heappop(Q)
        if c == t: break
        for u in (-1, 0, 1):
            for v in (-1, 0, 1):
                q = (c[0] + u, c[1] + v)
                if (u or v) and ok(*q):
                    g = D[c] + math.hypot(u, v)
                    if g < D.get(q, 1e9) - 1e-9: D[q] = g; up[q] = c; heapq.heappush(Q, (g + math.dist(q, t), q))
    if t not in D: return None
    P = [t]
    while P[-1] != s: P.append(up[P[-1]])
    P = P[::-1]; out = [P[0]]; k = 0
    def sees(p, q): m = int(max(abs(p[0] - q[0]), abs(p[1] - q[1]))) or 1; return all(ok(int(round(p[0] + (q[0] - p[0]) * i / m)), int(round(p[1] + (q[1] - p[1]) * i / m))) for i in range(m + 1))
    while k < len(P) - 1: k = next(i for i in range(len(P) - 1, k, -1) if i == k + 1 or sees(P[k], P[i])); out.append(P[k])
    return ([list(a)] if G.free(*cell(a), 1, 1) else []) + [[(i + .5) * CELL, (j + .5) * CELL] for i, j in out] + ([list(b)] if G.free(*cell(b), 1, 1) else [])


def _before(d, W, D, m=1.2):
    """a point m metres out from a door, on the ground one comes to"""
    if d.get('wall') is None: a = math.radians(d['turn']); return [d['at'][0] + m * math.sin(a), d['at'][1] + m * math.cos(a)]
    return {'N': [d['at_m'], 1.2], 'S': [d['at_m'], D - 1.2], 'W': [1.2, d['at_m']], 'E': [W - 1.2, d['at_m']]}[d['wall']]


def _off(p, P):
    """how far a point is from a broken line"""
    best = 1e9
    for a, b in zip(P, P[1:]):
        l = (b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2; t = max(0.0, min(1.0, ((p[0] - a[0]) * (b[0] - a[0]) + (p[1] - a[1]) * (b[1] - a[1])) / l)) if l else 0.0; best = min(best, math.dist(p, (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]))))
    return best


def plan(yard, kind, inside=None, scale=1.0, walled=True):
    W, D = yard['rect'][2:]; doors = yard['doors']; solid = yard['solid']; gate = next(d for d in doors if d.get('main')); homes = [d for d in doors if d is not gate]; notes = []; G = _Grid(W, D, inside); low = [s for s in solid if s['id'].endswith('_steps')]
    for s in solid: G.turned(s['rect'], s.get('turn', 0))
    ways = []; start = _before(gate, W, D)
    for i, d in enumerate(homes):
        cart = i == 0; w = 3.0 if cart else 1.6; P = _route(G, start, _before(d, W, D), w / 2 + .3) or _route(G, start, _before(d, W, D), .6)
        if P: ways.append({'id': 'cart_way' if cart else 'foot_way%d' % i, 'to': d['id'], 'width_m': w, 'points': [[round(x, 2), round(z, 2)] for x, z in P]})
        else: notes.append('yard: no way from the gate to %s' % d['id'])
    for s in low:                                            # up to the walk: the foot of the wall stairs, from whichever way passes nearest
        x, z, w, d = s['rect']; west = x < W / 2; ends = [[x + w / 2, z - .8], [x + w / 2, z + d + .8]]; foot = [ends[1] if s.get('foot') == 'S' else ends[0]]; b = foot[0]; P = _route(G, start, b, .6)
        if P: ways.append({'id': 'way_%s' % s['id'], 'to': s['id'], 'width_m': 1.2, 'points': [[round(a, 2), round(c, 2)] for a, c in P]})
    for s in solid: G.turned(s['rect'], s.get('turn', 0), .3 if kind != 'camp' else .5)
    for d in doors: p = _before(d, W, D); G.take(p[0] - 1.4, p[1] - 1.4, 2.8, 2.8)
    for w in ways: G.line(w['points'], w['width_m'] + .4)
    zones = []; gp = _before(gate, W, D); hp = _before(homes[0], W, D, 5.0 if kind == 'camp' else 1.2) if homes else [W / 2, D / 2]; main = ways[0]['points'] if ways else [gp, hp]
    for use, a, b, back, pull, roles, why in WANTS[kind]:
        best = None
        for k in (1.15, 1.0, .85, .7, .55) if use != 'muster' else (2.2, 1.9, 1.6, 1.3, 1.0, .8, .6):
            k *= scale if use != 'well' else 1.0
            for side in ('N', 'E', 'S', 'W') if back else (None,):
                w, d = (a * k, b * k) if side in ('N', 'S', None) else (b * k, a * k); m, n = max(2, int(round(w / CELL))), max(2, int(round(d / CELL)))
                for i in range(0, G.nx - m + 1):
                    for j in range(0, G.nz - n + 1):
                        if back:                              # its back against the first free cells inside that wall
                            if side == 'N' and j > 4 or side == 'S' and j + n < G.nz - 4 or side == 'W' and i > 4 or side == 'E' and i + m < G.nx - 4: continue
                        if not G.free(i, j, m, n): continue
                        c = ((i + m / 2.0) * CELL, (j + n / 2.0) * CELL); at = {'gate': math.dist(c, gp), 'hall': math.dist(c, hp), 'way': abs(_off(c, main) - 3.6) if use == 'well' else _off(c, main), 'mid': math.dist(c, (W / 2, D / 2)), 'sun': 0 if side == 'N' else 6 if side in ('E', 'W') else 14}
                        at.update({z['use']: math.dist(c, (z['rect'][0] + z['rect'][2] / 2, z['rect'][1] + z['rect'][3] / 2)) for z in zones}); score = sum(v * at.get(x, 0) for x, v in pull.items()) + (.02 * i if back else 0)
                        if back: score += .8 * (j if side == 'N' else G.nz - j - n if side == 'S' else i if side == 'W' else G.nx - i - m)
                        if best is None or score < best[0]: best = (score, i, j, m, n, side)
            if best: break
        if not best: notes.append('yard: no room for the %s' % use); continue
        _, i, j, m, n, side = best; r = [i * CELL, j * CELL, m * CELL, n * CELL]; c = [r[0] + r[2] / 2, r[1] + r[3] / 2]; to = hp if use != 'well' else min(main, key=lambda p: math.dist(p, c)); turn = OUT[side] if side else (0 if abs(to[1] - c[1]) >= abs(to[0] - c[0]) and to[1] > c[1] else 180 if abs(to[1] - c[1]) >= abs(to[0] - c[0]) else 90 if to[0] > c[0] else 270)
        near = min((('gate', math.dist(c, gp)),) + tuple((h['id'], math.dist(c, _before(h, W, D))) for h in homes), key=lambda x: x[1])[0]; zones.append({'id': use, 'use': use, 'rect': r, 'back': side if walled else None, 'turn': turn, 'roles': list(roles), 'near': near, 'why': why}); G.take(*r, grow=1.0)
    yard['ways'], yard['zones'] = ways, zones; return notes

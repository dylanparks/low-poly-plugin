"""The composer's yards: open ground filled by purpose, corner by corner, with calm between. Standard library only.

A yard is not furnished by the square metre. People gave its corners jobs: horses by the gate, the smith away from the straw, stores against the wall, a tree to sit under. profiles/places/stations.json describes
those jobs ("stations"); a card lists the ones its place may have, the most telling first.

  set_out(space, names, limits, density) -> (zones, [names that found no ground])       zones: [{"name", "rect" [x, z, w, d], "turn"}]; turn: the way out from the wall at their back, None in the open
  pieces(zones, area) -> [piece of a request]            what stands in them; each piece's "zone" is the zone's name, and the solver keeps it there
  weather(items, R, ruin, seed, ...) -> (items, [text])  the same yard after years without people: rotted, fallen, grown over, as far as `ruin` (0 to 1) says

set_out looks at the ground in squares of half a metre: what is free of walls, heaps, door landings, and the straight ways from the gate to the doors. A station against a wall needs the wall at its back and free ground
before it. Stations take a share of the free ground (rules by density, never more), so the middle stays open and a small yard gets few. A site that names its own zones (space.zones) keeps them: a station goes where the
site says."""
import json, math, os

from lowpoly import compose as C

Q = 0.5                                                                  # the grain of the search, m


def data(): return C._data('stations.json')
def base(n): return str(n).lower().rstrip('0123456789').rstrip('_- ')


def station(name):
    """the station a zone's name means, or None"""
    n = base(name); S = data()['stations']
    return n if n in S else next((k for k, s in S.items() if n in s['zone']), None)


class _Ground:
    """what is free, in squares, with sums to ask about rectangles at once"""
    def __init__(self, s, loop=None):
        self.W, self.D = s['size_m']; self.nx, self.nz = int(self.W / Q), int(self.D / Q); nx, nz = self.nx, self.nz; self.s = s; full = [[0] * nx for _ in range(nz)]; keep = [[0] * nx for _ in range(nz)]
        def near(rect, turn, grow, to):
            x, z, w, d = rect; cx, cz = x + w / 2, z + d / 2; a = math.radians(turn); c, n = math.cos(a), math.sin(a); r = math.hypot(w, d) / 2 + grow
            for j in range(max(0, int((cz - r) / Q)), min(nz, int((cz + r) / Q) + 1)):
                for i in range(max(0, int((cx - r) / Q)), min(nx, int((cx + r) / Q) + 1)):
                    u, v = (i + .5) * Q - cx, (j + .5) * Q - cz; u, v = u * c - v * n, u * n + v * c
                    if abs(u) < w / 2 + grow and abs(v) < d / 2 + grow: to[j][i] = 1
        for b in s['solid']: near(b['rect'], b.get('turn', 0), .1, full)
        g = s.get('ground')
        if g:
            for j in range(nz):
                for i in range(nx):
                    if g['no_walk'][min(len(g['no_walk']) - 1, int((j + .5) * Q / g['cell_m'] + .5))][min(len(g['no_walk'][0]) - 1, int((i + .5) * Q / g['cell_m'] + .5))]: full[j][i] = 1
        main = next(d for d in s['doors'] if d['main'])
        for d in s['doors']:
            a = math.radians(d['turn']); l = d['landing_m'] + .8; near([d['at'][0] + math.sin(a) * l / 2 - d['width_m'] / 2 - .4, d['at'][1] + math.cos(a) * l / 2 - l / 2, d['width_m'] + .8, l], d['turn'], 0, keep)
            if d is not main:                                                                            # the straight way there
                p, q = main['at'], [d['at'][0] + math.sin(a) * 1.5, d['at'][1] + math.cos(a) * 1.5]; n = max(1, int(math.dist(p, q) / Q)); r = int(1.3 / Q)
                for k in range(n + 1):
                    i, j = int((p[0] + (q[0] - p[0]) * k / n) / Q), int((p[1] + (q[1] - p[1]) * k / n) / Q)
                    for b in range(max(0, j - r), min(nz, j + r + 1)): keep[b][max(0, i - r):min(nx, i + r + 1)] = [1] * len(keep[b][max(0, i - r):min(nx, i + r + 1)])
        for y in s.get('ways') or []:                                                                    # the site's own ways
            for p, q in zip(y['points'], y['points'][1:]): n = max(.01, math.dist(p, q)); near([(p[0] + q[0]) / 2 - n / 2 - .3, (p[1] + q[1]) / 2 - y['width_m'] / 2, n + .6, y['width_m']], -math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])), 0, keep)
        for x, z, w, d in s.get('keep_clear') or []: near([x, z, w, d], 0, 0, keep)
        self.full, self.keep, self.main = full, keep, main; self.free = sum(not v for r in full for v in r) * Q * Q; self.sums()

    def sums(self):
        def add(at):
            S = [[0] * (self.nx + 1) for _ in range(self.nz + 1)]
            for j in range(self.nz):
                t = 0; up, now = S[j], S[j + 1]
                for i in range(self.nx): t += at(i, j); now[i + 1] = up[i + 1] + t
            return S
        self.A = add(lambda i, j: self.full[j][i]); self.B = add(lambda i, j: self.full[j][i] or self.keep[j][i])

    def count(self, S, i, j, w, d):
        """how many squares are taken in a rectangle; outside the yard is all taken"""
        a, b, c, e = max(0, i), max(0, j), min(self.nx, i + w), min(self.nz, j + d)
        return w * d - max(0, c - a) * max(0, e - b) + (S[e][c] - S[b][c] - S[e][a] + S[b][a] if c > a and e > b else 0)

    def take(self, rect, more):
        x, z, w, d = rect
        for j in range(max(0, int((z - more) / Q)), min(self.nz, int((z + d + more) / Q + .5))):
            for i in range(max(0, int((x - more) / Q)), min(self.nx, int((x + w + more) / Q + .5))): self.keep[j][i] = 1
        self.sums()


def _open(G):
    """squares to the nearest taken one, by a sweep there and back"""
    D = [[0 if G.full[j][i] or G.keep[j][i] else 99 for i in range(G.nx)] for j in range(G.nz)]
    for J, I, s in ((range(G.nz), range(G.nx), -1), (range(G.nz - 1, -1, -1), range(G.nx - 1, -1, -1), 1)):
        for j in J:
            for i in I:
                if D[j][i]:
                    D[j][i] = min(D[j][i], *(1 + (D[j + b][i + a] if 0 <= j + b < G.nz and 0 <= i + a < G.nx else 0) for a, b in ((s, 0), (0, s), (s, s), (-s, s))))
    return D


def set_out(space, names, limits=None, density='normal'):
    S = data()['stations']; loop = (limits or {}).get('loop') or None; own = [dict(z, name=str(z.get('name') or z.get('use') or z.get('id') or '')) for z in space.get('zones') or [] if z.get('rect')]; G = _Ground(space); most = data()['share'][density] * G.free; used = 0.0; out, miss = [], []; W, D = G.W, G.D
    grow = max(.8, min(1.3, math.sqrt(G.free / 700))); door = [d for d in space['doors'] if not d['main']] or [None]; mid = lambda r: (r[0] + r[2] / 2, r[1] + r[3] / 2)
    for name in names:                                                                                   # first what the site has decided
        s = S[station(name)]; z = next((z for z in own if z['name'] == name), None) or next((z for z in own if base(z['name']) in s['zone'] and not any(o.get('from') == z['name'] for o in out)), None)
        if z: out.append({'name': name, 'rect': [round(v, 2) for v in z['rect']], 'turn': z['turn'] if 'turn' in z else _back(G, z['rect']), 'from': z['name']}); used += z['rect'][2] * z['rect'][3]
    rest = [{'name': z['name'], 'rect': z['rect'], 'turn': z.get('turn'), 'from': z['name']} for z in own if not any(o['from'] == z['name'] for o in out)]                 # ground the site keeps for something else, or free
    for z in out + rest: G.take(z['rect'], 1.0)
    for name in names:
        s = S[station(name)]
        if any(z['name'] == name for z in out): continue
        if G.free < s.get('from_m2', 0): miss.append(name); continue
        best = None; far = _open(G) if s['where'] == 'middle' else None
        for k in (grow, grow * .84, grow * .7):
            w, d = (max(3, round(v * k / Q)) for v in s['size_m'])
            if used + w * d * Q * Q > most and out: continue
            if far:
                need = (max(w, d) // 2) + 1
                for j in range(need, G.nz - need):
                    for i in range(need, G.nx - need):
                        if far[j][i] >= need:
                            v = min(far[j][i], need + 6) - .35 * math.hypot(i * Q - W / 2, j * Q - D / 2)
                            if best is None or v > best[0]: best = (v, [i * Q - w * Q / 2, j * Q - d * Q / 2, w * Q, d * Q], None)
            else:
                for t, (a, b) in ((0, (w, d)), (90, (d, w)), (180, (w, d)), (270, (d, w))):
                    for j in range(0, G.nz - b + 1):
                        for i in range(0, G.nx - a + 1):
                            if G.count(G.B, i, j, a, b): continue
                            wall, before = {0: ((i, j - 1, a, 1), (i, j + b, a, 2)), 180: ((i, j + b, a, 1), (i, j - 2, a, 2)), 90: ((i - 1, j, 1, b), (i + a, j, 2, b)), 270: ((i + a, j, 1, b), (i - 2, j, 2, b))}[t]
                            if G.count(G.A, *wall) < .7 * a * b / (b if t % 180 == 0 else a) or G.count(G.A, *before) > .3 * before[2] * before[3]: continue
                            r = [i * Q, j * Q, a * Q, b * Q]; c = mid(r); reach = math.hypot(W, D); dist = lambda n: math.dist(c, G.main['at']) if n == 'gate' else min(math.dist(c, o['at']) for o in door) if n == 'door' and door[0] else next((math.dist(c, mid(o['rect'])) for o in out if station(o['name']) == n), None)
                            v = {0: .16, 90: .1, 270: .1, 180: 0}[t] * (3 if s['where'] == 'sun' else 1)                           # its front to the camera and the sun
                            v -= sum(q / reach for q in map(dist, s['near']) if q is not None) * (2 if s['where'] == 'gate' else 1); v += sum(min(q, 18) / reach for q in map(dist, s['far']) if q is not None)
                            v += .12 * sum(G.count(G.A, *e) > .6 * e[2] * e[3] for e in ((i - 1, j, 1, b), (i + a, j, 1, b), (i, j - 1, a, 1), (i, j + b, a, 1)))        # a corner
                            v += .2 * min([math.dist(c, mid(o['rect'])) for o in out if station(o['name']) == station(name)] or [0]) / reach
                            if best is None or v > best[0] + 1e-9: best = (v, r, t)
            if best: break
        if not best: miss.append(name); continue
        _, r, t = best; used += r[2] * r[3]; out.append({'name': name, 'rect': [round(v, 2) for v in r], 'turn': t}); G.take(r, 1.5 if t is not None or not loop else loop.get('width_m', 3) + .8)
    return sorted((dict(z) for z in out), key=lambda z: names.index(z['name'])) + rest, miss


def _back(G, r):
    """which way a zone looks: away from the wall that is nearest behind it, or None in the open"""
    i, j, a, b = int(r[0] / Q), int(r[1] / Q), max(1, int(r[2] / Q)), max(1, int(r[3] / Q)); best = max((G.count(G.A, *e) / float(e[2] * e[3]), -t, t) for t, e in ((0, (i, j - 3, a, 3)), (180, (i, j + b, a, 3)), (90, (i - 3, j, 3, b)), (270, (i + a, j, 3, b))))
    return best[2] if best[0] > .3 else None


def names(card, area):
    """the stations a card's place of this size may have, in their order; those that repeat come again in a large yard"""
    L = [n for n in card.get('stations') or [] if area >= data()['stations'][station(n)].get('from_m2', 0)]; out = []
    for n in L: k = sum(base(o) == n for o in out); out.append(n + (str(k + 1) if k else ''))
    return out


def pieces(zones, own=None):
    """the things of each zone, by its size against the station's own; own: the stations the card has, so that a pleasure court gets no smithy because its site keeps ground for one"""
    out = []; S = data()['stations']
    for z in zones:
        n = station(z['name'])
        if not n or own is not None and n not in own or z.get('from') and z['from'] == z['name'] and n != base(z['name']): continue
        s = S[n]; k = z['rect'][2] * z['rect'][3] / (s['size_m'][0] * s['size_m'][1])
        for p in s['pieces']:
            a, b, c = p['count']; m = int((a if k <= .55 else a + (b - a) * (k - .55) / .45 if k < 1 else b + (c - b) * min(1, (k - 1) / .5) if k < 1.5 else c * min(3, k / 1.5)) + .5)
            for i in range(m):
                q = {'id': '%s_%s%s' % (p['role'], z['name'], '_%d' % (i + 1) if m > 1 else ''), 'role': p['role'], 'relations': p['relations'], 'with': json.loads(json.dumps(p.get('with', []))), 'strength': p.get('strength', 'like'), 'zone': z['name'], 'why': p['why']}
                if 'home' in p: q['home'] = p['home']
                out.append(q)
    return out


def _share(v, ruin): a, b, k = v; return k * max(0.0, min(1.0, (ruin - a) / (b - a)))


def weather(items, R, ruin, seed, size_of, make, rest, musts=()):
    """items: finished ones, before anything hangs or lies on tops. make(id, role, at, turn, size, group, why, entry, wish) an item; rest(item or None, box, room, solids): may a thing lie there? Locked things stay, and the last of a role in musts"""
    from lowpoly.compose_solve import FLAT, rot, item_box, gap, aabb, depth
    T = data()['time']; r = C.rnd(seed, 'time'); K = C.classes(); gone, fell, new = {}, {}, {}; solid = lambda: [i for i in out if i['on'] is None and not i['mount'] and not FLAT & C.tags(i['role'])]; out = list(items); left = {}
    for i in items: left[i['role']] = left.get(i['role'], 0) + 1
    for i in items:
        t = T.get(i['role'])
        if not isinstance(t, dict) or i['lock'] or i['state']: continue
        if i['id'] == i['group'] and any(o['group'] == i['id'] and o is not i and o in out for o in items) and 'swap' not in t: continue            # a group keeps its head
        if 'gone' in t and r.random() < _share(t['gone'], ruin):
            if left[i['role']] > 1 or ruin > .5 and i['role'] not in musts: out.remove(i); gone[i['role']] = gone.get(i['role'], 0) + 1; left[i['role']] -= 1
            continue
        if 'swap' in t and (left[i['role']] > 1 or i['role'] not in musts) and r.random() < _share(t['swap'][1:], ruin):
            role = t['swap'][0]; sz, e, wish = size_of(role, None if max(K[role]['size_m'][:2]) <= max(i['size'][:2]) + .8 else [min(a, b) for a, b in zip(K[role]['size_m'], i['size'])]); a = (i['turn'] + r.choice((-1, 1)) * r.uniform(4, 28)) % 360 if i['id'] == i['group'] and max(sz[:2]) > 1 else i['turn']
            for a in (a, i['turn']):
                b = (i['at'][0], i['at'][2], sz[0] / 2, sz[1] / 2, round(a, 1))
                if rest(i, b, R, solid()):
                    k = out.index(i); q = make(i['id'], role, [b[0], R.y(b[0], b[1]), b[1]], b[4], sz, i['group'], 'was a %s: %s' % (i['role'].replace('_', ' '), i['why']), e, wish); out[k] = q; new[i['role']] = new.get(i['role'], 0) + 1; left[i['role']] -= 1; break
            continue
        if 'fallen' in t and r.random() < _share(t['fallen'], ruin):
            w, d, h = i['size']
            for _ in range(14):
                side = r.choice(('left', 'right', 'front', 'back')); s = [h, d, w] if side in ('left', 'right') else [w, h, d]; a = r.randrange(0, 360, 5); q = r.uniform(.1, .5 + .9 * ruin); x, z = rot(0, q, r.uniform(0, 360)); b = (round(i['at'][0] + x, 3), round(i['at'][2] + z, 3), s[0] / 2, s[1] / 2, a)
                if rest(i, b, R, solid()): i.update(at=[b[0], R.y(b[0], b[1]), b[1]], size=s, turn=a, state='fallen', tip=side); i.pop('surface_m', None); fell[i['role']] = fell.get(i['role'], 0) + 1; break
    W = data()['weeds']; hosts = [i for i in out if i['on'] is None and not i['mount'] and not FLAT & C.tags(i['role'])]; k = 0          # green comes up where nobody treads: at the foot of things and of walls
    wall = sum(2 * (b['rect'][2] + b['rect'][3]) for b in R.d['solid']) if hosts else 0; many = min(W['most'], int(ruin * (W['at_a_thing'] * len(hosts) + W['at_a_wall_m'] * min(wall, 3 * (R.W + R.D)))))
    for _ in range(many * 6):
        if k >= many: break
        role = r.choices(W['roles'], (5, 3, 2))[0]; sz, e, wish = size_of(role); s = r.uniform(.85, 1.2)
        if R.solids and r.random() < .45: b = r.choice(R.solids)['box']
        elif hosts: b = item_box(r.choice(hosts))
        else: break
        side = r.randrange(4); g = r.uniform(.02, .3); u, v = ((r.uniform(-b[2], b[2]), (1, -1)[side % 2] * (b[3] + g + sz[1] * s / 2)) if side < 2 else ((1, -1)[side % 2] * (b[2] + g + sz[0] * s / 2), r.uniform(-b[3], b[3]))); x, z = rot(u, v, b[4]); q = (round(b[0] + x, 3), round(b[1] + z, 3), sz[0] * s / 2, sz[1] * s / 2, r.randrange(0, 360, 5)); a = aabb(q)
        if not rest(None, q, R, hosts) or any(gap(a, aabb(item_box(o))) < .15 for o in out if o['role'] in W['roles']): continue
        k += 1; i = make('%s_w%d' % (role, k), role, [q[0], R.y(q[0], q[1]), q[1]], q[4], [v * s for v in sz], '%s_w%d' % (role, k), 'comes up where nobody treads', e, wish); i['scale'] = round(s, 2); i['size'] = [round(v * round(s, 2), 3) for v in sz]; i['detail'] = .6; i['variant'] = r.randrange(8); out.append(i)
    say = lambda D: ', '.join('%d %s' % (v, n) for n, v in sorted(D.items())); return out, (['the years took: %s' % say(gone)] if gone else []) + (['the years made something else of: %s' % say(new)] if new else [])

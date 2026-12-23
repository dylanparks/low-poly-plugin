"""The composer's judge: is a layout sound, and what about it is worth a second look. It knows the file format (profiles/places/FORMAT.md) and the data beside it, never the
solver: whatever wrote the layout, a mistake in its geometry can't be repeated here.

  check(layout, request=None, before=None) -> report
  layout    a finished layout (dict). request: what was asked for; default: the copy inside the layout. before: the layout an `again` or `add` started from (locks must not move)
  report    {"ok": no hard fault, "hard": [fault], "soft": [measure], "look": [text], "info": {}}
    fault   {"check", "items": [ids], "value", "limit", "at": [x, z] or None, "text"}      any one refuses the layout
    measure {"measure", "value", "limit": "max 0.02" or "min 0.4", "ok", "items", "text"}  advice. They are never added up: a total would let a fine carpet pay for a blocked door
    look    what no program can see, as questions for whoever opens the picture
  text(report) -> str       RULES {id: (what, how to mend it)}: the hard ones       MEASURES {id: what}       `python compose_checks.py x.layout.json` prints a report, exit 1 on a hard fault

How it measures. Overlaps, rims, landings: exact, on convex outlines. Walking: a grid of 5, 10 or 20 cm (by area) that holds the distance to the nearest obstacle; a body or a lane of width w
gets through where that distance is w / 2, less 0.6 of a cell for the grid, so a lane 7 cm too narrow may pass indoors, 13 cm in a large yard. A body is 0.46 across. The camera of heading h
stands towards the heading h of a piece (0 = south). Walls of the room itself never hide anything: an engine cuts the near one away."""
import heapq, json, math, os, sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, 'profiles', 'places')
BODY, EYE = 0.23, 1.6
RULES = {
 'format': ('the file breaks its own format: a key, an id, a role or a number', 'see profiles/places/FORMAT.md'),
 'overlap': ('two solid things in one place, over 0.012 m2', 'move or drop one of them'),
 'outside': ('outside the place or inside a wall: over 2% of a solid thing, 3% of a flat or soft one', 'move it in, or take the smaller size'),
 'support': ('floats, sinks, or stands on nothing', 'at[1] = host at[1] + its surface or height; on the floor: the ground there'),
 'rim': ('hangs over the edge of what carries it', 'move it in, or put fewer things there'),
 'headroom': ('taller than the room under the next board', 'a lower thing, or the top board'),
 'hung': ('a hung thing with no wall behind it, not at the ceiling, before a door or window, or low enough to hit a head', 'hang it on a free piece of wall; a lamp over a table'),
 'landing': ('something stands on the floor before a door, over 0.02 m2', 'keep the landing empty'),
 'swing': ('the door cannot open: something stands in the way of its leaf', 'move it, hang the door the other way or let it open outwards'),
 'window': ('something taller than a person\'s chest, or a fire, stands before a window', 'a wall without glass; under the sill only what is lower than it'),
 'flue': ('a hearth away from the chimney the building has for it', 'its back on the published place (space.hearths), facing the same way'),
 'keep_clear': ('something solid on floor that must stay clear, or on a way', 'move it off'),
 'door': ('the main door is blocked: nobody gets in', 'clear the way in'),
 'cut_off': ('over 3% of the floor cannot be reached from the main door', 'open the gap or close the pocket with one larger piece'),
 'lane': ('no way of the asked width to a door or a thing', 'take something away; never narrow the lane'),
 'use': ('nobody can stand where the thing is used', 'turn it, or clear the side named'),
 'sit': ('nobody can get to the seat, or it faces a wall at knee distance', 'turn it, move it, or take it away'),
 'seat_faces': ('a seat turned away from its table', 'turn it to the table'),
 'forbidden': ('a role the request or the place rules out', 'leave it out, or ask for it by name in the request'),
 'must': ('something the place is wrong without is missing', 'make room: small things and "like" pieces go first'),
 'left_out': ('asked for, not there, and gave_up does not say so', 'name it in gave_up, with the reason'),
 'budget': ('more things than limits.pieces', 'drop what has the weakest reason'),
 'why': ('a piece without a reason', 'no reason, no piece'),
 'period': ('did not exist in the year of the place', 'another role that does the job (may_stand_in)'),
 'fire': ('open flame too near to what burns: 1.0 m, a candle or wall light 0.3 m', 'move the straw, cloth or books'),
 'scale': ('furniture is never scaled; plants and rocks 0.8 to 1.25', 'another size of the model'),
 'loop': ('no way round an island of the asked size on ground of the asked width', 'clear the ring first, then fit the rest round it'),
 'lock': ('a locked or fixed thing has moved', 'start from its place')}
MEASURES = {
 'free_floor': 'share of the floor with nothing standing on it (the card names the least)',
 'entry': 'free floor straight ahead of the main door, m: one should not walk in onto the end of a table',
 'density': 'things per 10 m2, small ones included (the card\'s own number for a dense place of that size)',
 'use_crowded': 'use sides more than a fifth taken by other things or walls',
 'hidden_ground': 'walkable floor where a person is wholly hidden from the game camera',
 'tall_near': 'things over 1.2 m in the third nearest the camera, away from side walls',
 'window_covered': 'windows with something standing before the glass',
 'lamp_place': 'standing lamps in the middle of the floor: they belong in a corner, or beside or behind a seat',
 'seat_group': 'a sofa and its armchairs that do not make one group: one rug, within 2.6 m, turned to each other, with something to look at',
 'backs_to_camera': 'share of pieces with a front whose front the camera never sees',
 'focus': 'how much the strongest piece outweighs the next of another kind, seen from the main door',
 'calm': 'things in the quietest quarter against the average quarter (no limit where the order is an axis, rows or a grid)',
 'repetition': 'equal loose pieces: same role, model, variant, size and state',
 'pattern': 'share of things out of the grid, row, pair or heading that was asked for',
 'even_plants': 'share of wild plants that share one heading',
 'askew': 'large pieces that stand neither along nor across the walls, for no reason',
 'off_wall': 'wall pieces standing 0.06 to 0.8 m off the wall: looks like a mistake',
 'narrow_gaps': 'gaps of 0.12 to 0.5 m between groups, a trap for a walking figure, per 10 pieces',
 'ownerless': 'one or two small floor things over 0.6 m from any wall or larger thing: litter',
 'seat_view': 'seats that look at nothing: no table, fire, seat, opening or thing within 5 m',
 'seat_gap': 'seats more than 0.45 m from their own table',
 'seat_room': 'chairs and stools with less than 0.3 m behind them, so nobody can pull them out',
 'seats': 'places to sit against the number of people',
 'dressed': 'share of the tables that carry something (a place in use: half to two thirds)',
 'wishes': 'relations of the request that do not hold',
 'companions': 'things that belong to a piece by request and are missing',
 'apart': 'things better kept apart: dung and well 8 m, tent and camp fire 4.6, tree and camp fire 3',
 'soft_in_door': 'soft or flat things lying in a doorway, m2',
 'slope': 'pieces on ground that falls more than 0.15 m under them',
 'odd_size': 'pieces 1.6 times larger or smaller than their role is thought of',
 'weak_reason': 'reasons that say nothing',
 'balance': 'weight centre off the middle, share of half the size',
 'detour': 'longest way from the main door to another, against the straight line'}
# phrases of the cards' must_not that name roles. The others can't be judged from boxes and go to `look`
WORDS = {'bed': 'bed bed_double bed_curtained bunk', 'beds': 'bed bed_double bed_curtained bunk', 'sofa': 'sofa', 'sofas': 'sofa', 'desk': 'desk', 'books': 'bookcase book_case_bay book_stack book_row book_open',
 'bookcases': 'bookcase book_case_bay', 'wall of books': 'bookcase book_case_bay', 'barrels': 'barrel', 'boulders': 'boulder', 'scattered boulders': 'boulder', 'round tables': 'round_table',
 'chandelier': 'ceiling_light', 'candles': 'candle candle_pair candle_stand', 'fences in view': 'fence_run', 'flower beds': 'flower_bed', 'natural pond': 'pond', 'weapon racks': 'rack_weapon',
 'fine benches': 'garden_bench', 'soft chairs': 'armchair sofa', 'soft seats': 'armchair sofa', 'tapestries': 'hanging', 'carpets': 'rug', 'dining set': 'long_table round_table', 'indoor rugs and lamps in the rain': 'rug floor_lamp',
 'trees on the quay': 'tree great_tree fruit_tree', 'tall chairs': 'chair', 'tavern seats': 'stool settle'}
WEAK = {'decoration', 'decor', 'filler', 'fill', 'fills space', 'fills the space', 'looks nice', 'nice', 'test', 'todo', 'tbd', 'because', 'none', 'n/a', 'prop', 'clutter', 'random', 'detail', 'variety'}
FUEL = {'fuel_stack', 'rack_wood', 'woodpile', 'fallen_beam'}
FACING, WAIVED = {'front', 'around', 'long', 'ranks', 'flank'}, {'fallen', 'stacked', 'broken', 'burnt'}
FIXED_OF = lambda role: role.endswith('table') or role in ('desk', 'teacher_place', 'workbench', 'table_tomb')
_cache = {}


def data(name):
    if name not in _cache:
        with open(os.path.join(DATA, name + '.json'), encoding='utf-8') as f: _cache[name] = json.load(f)
    return _cache[name]


def card_of(place):
    ok = isinstance(place, str) and place.replace('_', '').isalnum()
    return next((data(f + place) for f in ('cards/', 'variants/') if ok and os.path.exists(os.path.join(DATA, f, place + '.json'))), None)


# ------------------------------------------------------------------ outlines: convex, counted as (x, z)
def head(t): a = math.radians(t); return math.sin(a), math.cos(a)


def outline(x, z, w, d, turn, round_=False, grow=0.0):
    f = head(turn); r = f[1], -f[0]; w, d = w / 2 + grow, d / 2 + grow
    P = [(w * math.cos(i * math.pi / 10), d * math.sin(i * math.pi / 10)) for i in range(20)] if round_ else [(w, d), (-w, d), (-w, -d), (w, -d)]
    return [(x + u * r[0] + v * f[0], z + u * r[1] + v * f[1]) for u, v in P]


def area(P): return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(P, P[1:] + P[:1]))) / 2


def cut(P, Q):
    """the part of convex P inside convex Q"""
    s = 1 if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(Q, Q[1:] + Q[:1])) > 0 else -1
    for a, b in zip(Q, Q[1:] + Q[:1]):
        if not P: return []
        side = [s * ((b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])) for p in P]; out = []
        for i, p in enumerate(P):
            j = (i + 1) % len(P); q = P[j]
            if side[i] >= 0: out.append(p)
            if (side[i] >= 0) != (side[j] >= 0): t = side[i] / (side[i] - side[j]); out.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
        P = out
    return P


def shared(P, Q): R = cut(P, Q); return area(R) if len(R) > 2 else 0.0


def _to_seg(p, a, b):
    dx, dz = b[0] - a[0], b[1] - a[1]; n = dx * dx + dz * dz; t = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dz) / n)) if n else 0
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dz)


def inside(p, P):
    S = [(b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]) for a, b in zip(P, P[1:] + P[:1])]
    return min(S) >= 0 or max(S) <= 0


def gap(P, Q):
    """clear distance of two convex outlines; Q may be a line of two points or one point"""
    if len(Q) == 1: return 0.0 if inside(Q[0], P) else min(_to_seg(Q[0], a, b) for a, b in zip(P, P[1:] + P[:1]))
    if len(P) > 2 and len(Q) > 2 and shared(P, Q) > 0: return 0.0
    if len(Q) == 2:
        if inside(Q[0], P) or inside(Q[1], P): return 0.0
        n = max(1, int(math.dist(*Q) / 0.1)); return min(gap(P, [(Q[0][0] + (Q[1][0] - Q[0][0]) * i / n, Q[0][1] + (Q[1][1] - Q[0][1]) * i / n)]) for i in range(n + 1))
    E = lambda A: list(zip(A, A[1:] + A[:1]))
    return min(min(_to_seg(p, a, b) for p in P for a, b in E(Q)), min(_to_seg(p, a, b) for p in Q for a, b in E(P)))


# ------------------------------------------------------------------ one thing of a layout
class Thing:
    def __init__(self, p, c):
        self.p, self.c = p, c; self.id, self.role = p['id'], p['role']; self.x, self.y, self.z = map(float, p['at']); self.w, self.d, self.h = map(float, p['size']); self.turn = float(p['turn'])
        self.tags = set(c.get('tags', ())); self.group = p.get('group') or self.id; self.on, self.mount, self.state = p.get('on'), p.get('mount'), p.get('state')
        self.flat, self.soft = 'flat' in self.tags, 'soft' in self.tags; self.floor = not self.on and not self.mount; self.solid = self.floor and not self.flat and not self.soft
        self.round = 'round' in self.tags and self.state != 'fallen'; self.out = outline(self.x, self.z, self.w, self.d, self.turn, self.round); self.r = math.hypot(self.w, self.d) / 2
        self.front = head(self.turn); self.right = self.front[1], -self.front[0]; self.seat = 'seat' in self.tags and self.state not in WAIVED; self.anchor = self.group == self.id
        self.owner = c.get('owner', 'objects'); self.top = self.y + self.h

    def side(self, s, depth, grow=0.0, width=1.0):
        """the floor beside it: front, back, left or right"""
        v, half, w = {'front': (self.front, self.d, self.w), 'back': ((-self.front[0], -self.front[1]), self.d, self.w), 'right': (self.right, self.w, self.d), 'left': ((-self.right[0], -self.right[1]), self.w, self.d)}[s]
        m = half / 2 + depth / 2; f = self.turn if s in ('front', 'back') else self.turn + 90
        return outline(self.x + v[0] * m, self.z + v[1] * m, w * width, depth, f, False, grow)


def _num(v): return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)
def _nums(v, n): return isinstance(v, (list, tuple)) and len(v) == n and all(map(_num, v))


# what kind of value each key holds: {} a table with these keys, [x] a list of x, else a type name. Other keys are left alone
_REL = {'id': 'word', 'role': 'word', 'why': 'text', 'strength': 'word', 'relation': 'word', 'relations': {}}
_OPEN = {'id': 'word', 'width_m': 'number', 'landing_m': 'number', 'sill_m': 'number', 'head_m': 'number', 'swing': 'word', 'hinge': 'word', 'stair': 'word'}
_SHAPE = {'place': 'word', 'setting': 'word', 'limits': {'lane_m': 'number', 'pieces': 'number', 'year': 'number', 'forbid': ['word'], 'lane_to': ['word'], 'loop': {'width_m': 'number', 'island_m2': 'number'}},
          'state': {'use': 'number', 'event': 'word'}, 'camera': {'pitch_deg': 'number', 'heading_deg': 'number'}, 'people': {'number': 'number'}, 'gave_up': ['text'], 'ways': [{'id': 'word', 'to': 'word', 'width_m': 'number', 'points': ['any']}],
          'space': {'height_m': 'number', 'doors': [_OPEN], 'windows': [_OPEN], 'solid': [{'id': 'word', 'turn': 'number', 'height_m': 'number'}], 'storey': 'number', 'above': ['word'], 'low': ['any'], 'keep_clear': ['any'], 'ground': {'cell_m': 'number', 'height_m': [['number']], 'no_walk': [['number']]}},
          'items': [{'id': 'word', 'role': 'word', 'asset': 'word', 'variant': 'number', 'state': 'word', 'group': 'word', 'on': 'word', 'mount': 'word', 'tip': 'word', 'why': 'text'}]}
_REQ = {'pieces': [dict(_REL, **{'with': [_REL]})]}


def _fit(v, shape, name, say):
    """v, with what is of the wrong kind left out and told"""
    if v is None: return None
    if isinstance(shape, dict):
        if not isinstance(v, dict): say(name, 'should be a table'); return None
        v = dict(v)
        for k in shape:
            if k in v: v[k] = _fit(v[k], shape[k], name + '.' + k if name else k, say)
        return v
    if isinstance(shape, list):
        if not isinstance(v, (list, tuple)): say(name, 'should be a list'); return None
        return [w for w in (_fit(w, shape[0], '%s[%d]' % (name, i), say) for i, w in enumerate(v)) if w is not None]
    if shape == 'number' and not _num(v): say(name, 'should be a number'); return None
    if shape in ('word', 'text') and not isinstance(v, str): say(name, 'should be a text'); return None
    return v


class Judge:
    def __init__(self, L, request=None, before=None):
        self.hard, self.soft, self.look, self.info, self.before = [], [], [], {}, before if isinstance(before, dict) else None
        say = lambda name, what: self.fault('format', '%s %s' % (name or 'the layout', what)); L = self.L = _fit(L, _SHAPE, '', say) or {}
        self.req = _fit(request if request is not None else L.get('request'), _REQ, 'request', say) or {}; self.C = data('classes'); self.small = data('sets')['small']

    def fault(self, check, text, items=(), value=None, limit=None, at=None):
        self.hard.append({'check': check, 'items': list(items), 'value': round(value, 3) if isinstance(value, float) else value, 'limit': limit, 'at': [round(v, 2) for v in at] if at else None, 'text': text})

    def measure(self, name, value, limit, items=(), text=None):
        """limit: ('max' | 'min', number) or None"""
        ok = True if limit is None or value is None else value <= limit[1] + 1e-9 if limit[0] == 'max' else value >= limit[1] - 1e-9
        self.soft.append({'measure': name, 'value': round(value, 3) if isinstance(value, float) else value, 'limit': '%s %g' % limit if limit else None, 'ok': ok, 'items': list(items), 'text': text or MEASURES[name]})

    # -------------------------------------------------------------- reading
    def read(self):
        L = self.L; bad = lambda t, *i: self.fault('format', t, i)
        if L.get('layout_version') != 1: bad('layout_version must be 1'); return False
        S = L.get('space')
        if not isinstance(S, dict) or not _nums(S.get('size_m'), 2) or min(S['size_m']) <= 0: bad('space.size_m must be [width, depth]'); return False
        self.W, self.D = map(float, S['size_m']); self.S = S; self.indoor = L.get('setting') != 'outdoor'; lim = self.lim = L.get('limits') or {}
        self.lane = lim['lane_m'] if _num(lim.get('lane_m')) else data('rules')['gaps_m']['lane_indoor' if self.indoor else 'lane_outdoor']
        self.rect = [(0, 0), (self.W, 0), (self.W, self.D), (0, self.D)]; self.card = card_of(L.get('place')); self.solids, self.doors, self.windows = [], [], []
        if L.get('place') and not self.card: self.info['card'] = 'no card "%s": nothing is known of what belongs there' % L['place']
        for s in S.get('solid') or []:
            if not isinstance(s, dict) or not _nums(s.get('rect'), 4): bad('a solid needs "rect": [x, z, width, depth]'); continue
            x, z, w, d = s['rect']; h = s.get('height_m'); self.solids.append((s.get('id', 'solid'), outline(x + w / 2, z + d / 2, w, d, s.get('turn') or 0), h if _num(h) else 3.0, (x + w / 2, z + d / 2, w, d, s.get('turn') or 0)))
        for key, to in (('doors', self.doors), ('windows', self.windows)):
            for o in S.get(key) or []:
                if not isinstance(o, dict) or not _nums(o.get('at'), 2) or not _num(o.get('turn')) or not _num(o.get('width_m')): bad('%s: each needs at [x, z], turn and width_m' % key); continue
                if gap(outline(o['at'][0], o['at'][1], 0.02, 0.02, 0), [(0, 0), (self.W, 0)]) > .05 and min(o['at'][1], self.D - o['at'][1], o['at'][0], self.W - o['at'][0]) > .05 and all(gap(s[1], [tuple(o['at'])]) > .05 for s in self.solids):
                    bad('%s "%s" is in no wall' % (key[:-1], o.get('id')))
                to.append(o)
        main = [d for d in self.doors if d.get('main')]
        if len(main) != 1: bad('exactly one door has "main": true, here %d' % len(main))
        self.main = main[0] if main else self.doors[0] if self.doors else None
        self.T, seen = [], set()
        for n, p in enumerate(L.get('items') or []):
            i = p.get('id') if isinstance(p, dict) else None; name = str(i or 'item %d' % n)
            if not i or not isinstance(i, str): bad('item %d has no id' % n, name); continue
            if i in seen: bad('the id is used twice', name); continue
            seen.add(i); p = dict(p, role=p.get('role') or 'nothing')
            if not _nums(p.get('at'), 3) or not _nums(p.get('size'), 3) or not _num(p.get('turn')) or min(p['size']) <= 0: bad('needs at [x, y, z], size [w, d, h] over 0 and turn, all numbers', name); continue
            c = self.C.get(p.get('role')) if not p.get('on') or p.get('role') in self.C else self.small.get(p.get('role')) and {'tags': [], 'size_m': self.small[p['role']]['size_m'], 'small': True}
            if not isinstance(c, dict): bad('unknown role "%s"' % p.get('role'), name); c = {'tags': [], 'size_m': p['size']}
            if p.get('mount') not in (None, 'wall', 'ceiling'): bad('mount is null, "wall" or "ceiling"', name)
            if p.get('state') == 'fallen' and p.get('tip') is None or p.get('tip') is not None and p.get('tip') not in ('front', 'back', 'left', 'right'): bad('a fallen thing says to which side: "tip"', name)
            self.T.append(Thing(p, c))
        self.by = {t.id: t for t in self.T}
        for t in self.T:
            if t.group not in self.by and not t.on: bad('its group "%s" is not in the layout' % t.group, t.id); t.group, t.anchor = t.id, True
        self.floor = [t for t in self.T if t.floor]; self.hung = [t for t in self.T if t.mount]; self.tops = [t for t in self.T if t.on]; self.sol = [t for t in self.floor if t.solid]
        G = S.get('ground') or None; self.G = G if G and _num(G.get('cell_m')) and G.get('height_m') else None
        return True

    def height(self, x, z):
        if not self.G: return 0.0
        H, c = self.G['height_m'], self.G['cell_m']; i, j = max(0, min(len(H[0]) - 1.001, x / c)), max(0, min(len(H) - 1.001, z / c)); a, b = int(i), int(j); u, v = i - a, j - b
        a2, b2 = min(a + 1, len(H[0]) - 1), min(b + 1, len(H) - 1)
        return (H[b][a] * (1 - u) + H[b][a2] * u) * (1 - v) + (H[b2][a] * (1 - u) + H[b2][a2] * u) * v

    # -------------------------------------------------------------- the rules that need only outlines
    def places(self):
        for t in self.floor + self.tops:                       # outside, or in a wall
            a = area(t.out); part = 1 - shared(t.out, self.rect) / a + sum(shared(t.out, s[1]) for s in self.solids) / a; lim = .02 if t.solid or t.on else .03
            if part > lim: self.fault('outside', '%s: %d%% of it is outside or in a wall' % (t.id, round(100 * part)), [t.id], part, lim, (t.x, t.z))
        B = [t for t in self.T if t.solid or t.on or (t.mount and t.owner != 'scenery')]; up = {}
        for t in B:
            H, q = set(), t
            while q and q.on and q.id not in H: H.add(q.id); q = self.by.get(q.on)
            up[t.id] = H | ({q.id} if q else set())
        B.sort(key=lambda t: t.x - t.r); live = []
        for b in B:
            live = [a for a in live if a.x + a.r > b.x - b.r]
            for a in live:
                if abs(a.z - b.z) > a.r + b.r or min(a.top, b.top) - max(a.y, b.y) < .01 or a.id in up[b.id] or b.id in up[a.id]: continue
                if (a.on or b.on) and min(a.h, b.h) <= .03: continue                 # a cloth under a jug
                lim = min(.012, .15 * min(area(a.out), area(b.out))) if a.on or b.on else .012; n = shared(a.out, b.out)
                if n > lim: self.fault('overlap', '%s and %s share %.3f m2' % (a.id, b.id, n), [a.id, b.id], n, round(lim, 4), ((a.x + b.x) / 2, (a.z + b.z) / 2))
            live.append(b)
        for t in self.floor:                                   # soft things may brush a solid, not vanish in it
            if t.soft:
                n = max([shared(t.out, s.out) / area(t.out) for s in self.sol if s.top > t.top and math.hypot(s.x - t.x, s.z - t.z) < s.r + t.r] or [0])
                if n > .7: self.fault('overlap', '%s is swallowed by a solid thing' % t.id, [t.id], n, .7, (t.x, t.z))

    def support(self):
        for t in self.floor:
            g = self.height(t.x, t.z)
            if abs(t.y - g) > (.03 if self.G else .01): self.fault('support', '%s %s by %.2f m' % (t.id, 'floats' if t.y > g else 'sinks in', abs(t.y - g)), [t.id], t.y - g, .01, (t.x, t.z))
        for t in self.tops:
            h, seen = self.by.get(t.on), {t.id}; q = h
            while q and q.on and q.id not in seen: seen.add(q.id); q = self.by.get(q.on)
            if not h or (q and q.on): self.fault('support', '%s stands on "%s", which %s' % (t.id, t.on, 'stands on it in turn' if h else 'is not there'), [t.id]); continue
            if h.state in ('fallen', 'burnt') and t.state != 'fallen': self.fault('support', '%s stands on %s, which is %s' % (t.id, h.id, h.state), [t.id, h.id])
            F = h.p.get('surface_m'); F = [F] if _num(F) else sorted(f for f in F if _num(f)) if isinstance(F, (list, tuple)) else []; levels = [h.y + f for f in F] or [h.top]; at = min(levels, key=lambda y: abs(y - t.y))
            if abs(t.y - at) > .01: self.fault('support', '%s %s %s by %.2f m' % (t.id, 'floats over' if t.y > at else 'sinks into', h.id, abs(t.y - at)), [t.id, h.id], t.y - at, .01, (t.x, t.z))
            over = 0.0                                         # how far its outline passes the host's
            for x, z in t.out:
                dx, dz = x - h.x, z - h.z; u, v = dx * h.right[0] + dz * h.right[1], dx * h.front[0] + dz * h.front[1]
                over = max(over, (math.hypot(u / (h.w / 2), v / (h.d / 2)) - 1) * min(h.w, h.d) / 2 if h.round else max(abs(u) - h.w / 2, abs(v) - h.d / 2))
            if over > .01: self.fault('rim', '%s passes the edge of %s by %.2f m' % (t.id, h.id, over), [t.id, h.id], over, .01, (t.x, t.z))
            nxt = [y for y in levels if y > at + .02]
            if nxt and t.top > min(nxt): self.fault('headroom', '%s is %.2f m tall, the board above it leaves %.2f' % (t.id, t.h, min(nxt) - at), [t.id, h.id], t.h, round(min(nxt) - at, 2), (t.x, t.z))

    def hanging(self):
        H = self.S.get('height_m')
        for t in self.hung:
            if t.mount == 'ceiling':
                if _num(H) and abs(t.top - H) > .02: self.fault('hung', '%s ends %.2f m from the ceiling' % (t.id, abs(t.top - H)), [t.id], abs(t.top - H), .02, (t.x, t.z))
                under = [s for s in self.sol if s.top < t.top and shared(t.out, s.out) > .5 * min(area(t.out), area(s.out))]; low = t.y - max([s.top for s in under] or [self.height(t.x, t.z)]); lim = .5 if under else 1.9
                if low < lim: self.fault('hung', '%s hangs %.2f m over %s' % (t.id, low, under[0].id if under else 'the floor, where people walk'), [t.id], low, lim, (t.x, t.z))
                continue
            b = [(t.x - t.front[0] * t.d / 2 + k * t.right[0] * t.w * .45, t.z - t.front[1] * t.d / 2 + k * t.right[1] * t.w * .45) for k in (-1, 0, 1)]
            walls = [(p, q) for p, q in zip(self.rect, self.rect[1:] + self.rect[:1])] + [e for s in self.solids if s[2] >= t.y + .5 * t.h for e in zip(s[1], s[1][1:] + s[1][:1])]
            off = min(max(_to_seg(p, *w) for p in b) for w in walls)
            if off > .05: self.fault('hung', '%s: its back is %.2f m from any wall' % (t.id, off), [t.id], off, .05, (t.x, t.z)); continue
            for o, door in [(o, True) for o in self.doors] + [(o, False) for o in self.windows]:
                f = head(o['turn']); dx, dz = t.x - o['at'][0], t.z - o['at'][1]; along = abs(dx * f[1] - dz * f[0]); lo, hi = (0, 2.0) if door else (o.get('sill_m') or 0, o.get('head_m') or (o.get('sill_m') or 0) + 1)
                if abs(dx * f[0] + dz * f[1]) > t.d + .1 or f[0] * t.front[0] + f[1] * t.front[1] < .7: continue
                n = max(0, min(t.w, o['width_m'], (t.w + o['width_m']) / 2 - along)) * max(0, min(t.top, hi) - max(t.y, lo))
                if n > .04 and (door or n > .15 * min(t.w * t.h, o['width_m'] * (hi - lo))): self.fault('hung', '%s hangs before the %s "%s"' % (t.id, 'door' if door else 'window', o.get('id')), [t.id], n, .04, (t.x, t.z))

    def openings(self):
        soft = 0.0; lying = []
        for o in self.doors:
            f, w = head(o['turn']), o['width_m']; x, z = o['at']; deep = o.get('landing_m') if _num(o.get('landing_m')) else 1.0 if self.indoor else 1.6; land = outline(x + f[0] * deep / 2, z + f[1] * deep / 2, w, deep, o['turn']); hit = set()
            for t in self.floor:
                n = shared(t.out, land)
                if t.solid and n > .02: hit.add(t.id); self.fault('landing', '%s stands before the door "%s"' % (t.id, o.get('id')), [t.id], n, .02, (t.x, t.z))
                elif not t.solid and n > .02 and not (t.flat and t.role in ('rug', 'stepping_stones')): soft += n; lying.append(t.id)
            if o.get('swing') != 'in': continue
            ends = {'low': [-1], 'high': [1], 'both': [-1, 1]}.get(o.get('hinge') or 'low', [-1]); R = w / len(ends) if len(ends) == 2 else w; r = abs(f[1]), abs(f[0])          # r: the wall's direction of growing x or z
            for e in ends:                                     # a quarter disc about the hinge
                hx, hz = x + r[0] * e * w / 2, z + r[1] * e * w / 2; leaf = [(hx, hz)] + [(hx - e * r[0] * R * math.cos(a) + f[0] * R * math.sin(a), hz - e * r[1] * R * math.cos(a) + f[1] * R * math.sin(a)) for a in [i * math.pi / 16 for i in range(9)]]
                for t in self.T:
                    if t.id in hit or t.on or t.mount and t.y > 2.0 or t.floor and (t.flat and t.h <= .05 or t.soft): continue
                    n = shared(t.out, leaf)
                    if n > .01: hit.add(t.id); self.fault('swing', 'the door "%s" strikes %s' % (o.get('id'), t.id), [t.id], n, .01, (t.x, t.z))
        self.measure('soft_in_door', soft, ('max', .1), lying)
        for k in self.S.get('keep_clear') or []:
            if not _nums(k, 4): self.fault('format', 'keep_clear holds [x, z, width, depth]'); continue
            P = outline(k[0] + k[2] / 2, k[1] + k[3] / 2, k[2], k[3], 0)
            for t in self.sol:
                n = shared(t.out, P)
                if n > .02: self.fault('keep_clear', '%s stands on floor to be kept clear' % t.id, [t.id], n, .02, (t.x, t.z))
        for w in self.L.get('ways') or []:
            Q = [tuple(p) for p in w.get('points') or [] if _nums(p, 2)]; half = (w.get('width_m') or 1) / 2
            for t in self.sol:
                if t.id == w.get('to') or t.group == w.get('to'): continue
                n = min([gap(t.out, [a, b]) for a, b in zip(Q, Q[1:]) if min(a[0], b[0]) - half - t.r < t.x < max(a[0], b[0]) + half + t.r and min(a[1], b[1]) - half - t.r < t.z < max(a[1], b[1]) + half + t.r] or [9])
                if n < half - .05: self.fault('keep_clear', '%s stands %.2f m into the way "%s"' % (t.id, half - n, w.get('id')), [t.id], half - n, .05, (t.x, t.z))
        if self.main and self.indoor:
            o = self.main; f = head(o['turn']); full = abs(f[0]) * self.W + abs(f[1]) * self.D; way = lambda d: outline(o['at'][0] + f[0] * d / 2, o['at'][1] + f[1] * d / 2, min(.7, o['width_m']), d, o['turn'])
            free = next((.1 * k for k in range(1, int(full * 10)) if any(shared(t.out, way(.1 * k)) > .01 for t in self.sol)), full); self.measure('entry', free, ('min', round(min(1.8, .5 * full), 2)), [t.id for t in self.sol if shared(t.out, way(free)) > .01])
        cov = []
        for o in self.windows:
            f = head(o['turn']); P = outline(o['at'][0] + f[0] * .2, o['at'][1] + f[1] * .2, o['width_m'] * .9, .4, o['turn']); sill = o.get('sill_m') or 0
            cov += [t.id for t in self.sol if t.top > sill + .3 and shared(t.out, P) > .04]
            for t in self.sol:
                n = shared(t.out, outline(o['at'][0] + f[0] * .15, o['at'][1] + f[1] * .15, o['width_m'] * .92, .3, o['turn']))
                if (t.h > 1.2 and t.owner != 'scenery' and 'light' not in t.tags or t.tags & {'fire'}) and t.state is None and t.top > sill + .1 and n > .03: self.fault('window', '%s, %.1f m tall, stands before the window "%s"' % (t.id, t.h, o.get('id')), [t.id], n, .03, (t.x, t.z))
        self.measure('window_covered', len(cov), ('max', 0), cov)
        H = [h for h in self.S.get('hearths') or [] if isinstance(h, dict) and _nums(h.get('at'), 2) and _num(h.get('turn')) and not h.get('drawn')]
        if H:
            for t in self.sol:
                if t.role not in ('hearth', 'great_hearth', 'floor_hearth') or t.state in WAIVED: continue
                k = 0 if t.role == 'floor_hearth' else t.d / 2; b = t.x - t.front[0] * k, t.z - t.front[1] * k; h = min(H, key=lambda h: math.dist(b, h['at'])); n = math.dist(b, h['at'])
                if n > .3 or abs((t.turn - h['turn'] + 180) % 360 - 180) > 5 and t.role != 'floor_hearth': self.fault('flue', '%s stands %.1f m from the chimney%s' % (t.id, n, '' if n > .3 else ', turned another way'), [t.id], n, .3, (t.x, t.z))

    # -------------------------------------------------------------- walking
    def field(self, cap, things=True):
        """distance of each cell's middle to the nearest thing that stops a walker, at most cap. things False: walls and solids alone"""
        a = self.W * self.D; q = self.q = .05 if a <= 150 else .1 if a <= 2500 else .2; nx, nz = self.nx, self.nz = max(1, round(self.W / q)), max(1, round(self.D / q)); F = [cap] * (nx * nz)
        if self.indoor:
            for j in range(nz):
                z = (j + .5) * q; m = min(z, self.D - z); row = j * nx
                for i in range(nx):
                    x = (i + .5) * q; v = min(m, x, self.W - x)
                    if v < cap: F[row + i] = v
        obs = [(t.x, t.z, t.w, t.d, t.turn, t.round) for t in self.T if things and (t.solid or (t.mount == 'wall' and t.y < 1.2 and t.d > .15 and not t.flat))] + [s[3] + (False,) for s in self.solids]
        if self.G and self.G.get('no_walk'):                   # runs of cells become boxes
            c = self.G['cell_m']
            for j, row in enumerate(self.G['no_walk']):
                i = 0
                while i < len(row):
                    if row[i]:
                        k = i
                        while k < len(row) and row[k]: k += 1
                        obs.append((((i + k - 1) / 2) * c, j * c, (k - i) * c, c, 0, False)); i = k
                    i += 1
        hyp = math.hypot
        for x, z, w, d, turn, rnd in obs:
            f = head(turn); fx, fz = f; hw, hd = w / 2, d / 2; ex, ez = abs(fz) * hw + abs(fx) * hd + cap, abs(fx) * hw + abs(fz) * hd + cap
            for j in range(max(0, int((z - ez) / q)), min(nz, int((z + ez) / q) + 1)):
                dz = (j + .5) * q - z; row = j * nx
                for i in range(max(0, int((x - ex) / q)), min(nx, int((x + ex) / q) + 1)):
                    dx = (i + .5) * q - x; u, v = abs(dx * fz - dz * fx), abs(dx * fx + dz * fz)
                    if rnd: k = hyp(u / hw, v / hd); n = 0 if k <= 1 else (1 - 1 / k) * hyp(u, v)
                    else: u -= hw; v -= hd; n = (hyp(u, v) if u > 0 and v > 0 else max(u, v)) if u > 0 or v > 0 else 0
                    if n < F[row + i]: F[row + i] = n
        return F

    def cells(self, P):
        q, nx = self.q, self.nx; X, Z = [p[0] for p in P], [p[1] for p in P]
        for j in range(max(0, int(min(Z) / q)), min(self.nz, int(max(Z) / q) + 1)):
            for i in range(max(0, int(min(X) / q)), min(nx, int(max(X) / q) + 1)):
                if inside(((i + .5) * q, (j + .5) * q), P): yield j * nx + i

    def at(self, c): return (c % self.nx + .5) * self.q, (c // self.nx + .5) * self.q

    def flood(self, start, free):
        nx, n = self.nx, len(free); seen = bytearray(n); S = [c for c in start if free[c]]
        for c in S: seen[c] = 1
        while S:
            c = S.pop(); i = c % nx
            for m in ((c - 1) if i else -1, (c + 1) if i < nx - 1 else -1, c - nx, c + nx):
                if 0 <= m < n and free[m] and not seen[m]: seen[m] = 1; S.append(m)
        return seen

    def parts(self, free):
        left, out = bytearray(free), []
        for c in range(len(left)):
            if left[c]:
                m = self.flood([c], left); L = [k for k in range(len(m)) if m[k]]; out.append(L)
                for k in L: left[k] = 0
        return sorted(out, key=len, reverse=True)

    def landing(self, o, more=0.0):
        f = head(o['turn']); deep = (o.get('landing_m') if _num(o.get('landing_m')) else 1.0 if self.indoor else 1.6) + more
        return outline(o['at'][0] + f[0] * deep / 2, o['at'][1] + f[1] * deep / 2, max(.4, o['width_m']), deep, o['turn'])

    def walk(self):
        loop = self.lim.get('loop') or None; cap = max(BODY, self.lane / 2, (loop or {}).get('width_m', 0) / 2) + .3; F = self.F = self.field(cap); tol = .6 * self.q + .005; a = self.q ** 2
        free = bytearray(v >= BODY - tol for v in F); wide = bytearray(v >= self.lane / 2 - tol for v in F)
        begin = [c for c in self.cells(self.landing(self.main)) if free[c]] if self.main else []
        if begin: R = self.flood(begin, free)
        else:
            if self.main: self.fault('door', 'nobody gets in at the main door "%s"' % self.main.get('id'), [], at=self.main['at'])
            P = self.parts(free); R = bytearray(len(F))
            for c in P[0] if P else (): R[c] = 1
        self.R = R; n = sum(free); lost = bytearray(f and not r for f, r in zip(free, R)); part = sum(lost) / n if n else 1.0
        if begin and part > .03 and self.solids:             # a pocket behind a heap or a stair was there before the first thing: told, and no fault of the layout
            E = self.field(cap, False); e = bytearray(v >= BODY - tol for v in E); g = self.flood([c for c in self.cells(self.landing(self.main)) if e[c]], e); own = sum(1 for k in range(len(E)) if lost[k] and not g[k])
            if own: self.info['shut_off_before_m2'] = round(own * a, 1); lost = bytearray(v and k for v, k in zip(lost, g)); part = sum(lost) / n
        self.info['reached_m2'] = round(sum(R) * a, 1)
        if part > .03:
            P = self.parts(lost)[0] if n else [0]; c = [sum(v) / len(P) for v in zip(*map(self.at, P))]
            self.fault('cut_off', '%d%% of the floor cannot be reached; the largest pocket, %.1f m2, is round x %.1f, z %.1f' % (round(100 * part), len(P) * a, *c), self.about(c), part, .03, c)
        start = [c for c in self.cells(self.landing(self.main)) if wide[c]] if self.main else []
        if not start and begin:                              # beside a stair well the house itself can be narrower than the way: then it starts where the floor widens, and only things are to blame for the rest
            E = self.field(cap, False); C = [c for c in range(len(F)) if wide[c] and R[c]]; m = self.main['at']
            if C and not any(E[c] >= self.lane / 2 - tol for c in self.cells(self.landing(self.main))):
                c = min(C, key=lambda c: math.dist(self.at(c), m)); self.info['narrow_before_things'] = 'the way is under %.2f m at the main door "%s" with nothing in the place' % (self.lane, self.main.get('id')); start = [c] if math.dist(self.at(c), m) < 3 else []
        ways = self.flood(start, wide) if start else bytearray(len(F))
        if not start and self.main and begin: self.fault('lane', 'the way of %.2f m does not even start at the main door' % self.lane, [], at=self.main['at'], limit=self.lane)
        for o in self.doors if start else []:
            if o is not self.main and o.get('stair') and 'narrow_before_things' in self.info and not any(v >= self.lane / 2 - tol for E in [self.field(cap, False)] for v in [E[c] for c in self.cells(self.landing(o, .2))]): continue
            if o is not self.main and not any(ways[c] for c in self.cells(self.landing(o, .2))): self.fault('lane', 'no way %.2f m wide from the main door to the door "%s"' % (self.lane, o.get('id')), [], limit=self.lane, at=o['at'])
        for i in self.lim.get('lane_to') or []:
            G = [self.by[i]] if i in self.by else [t for t in self.T if t.role == i]
            if not G: self.fault('must', 'the way should lead to "%s", which is not there' % i, [i]); continue
            if start and not any(self.touch(t, ways, self.lane / 2 + .45) for t in G): self.fault('lane', 'no way %.2f m wide to %s' % (self.lane, i), [i], limit=self.lane, at=(G[0].x, G[0].z))
        full = sum(v <= 0 for v in F) * a; block = sum(shared(s[1], self.rect) for s in self.solids); self.area = max(.1, self.W * self.D - block); stand = max(0.0, full - block)
        self.measure('free_floor', 1 - stand / self.area, ('min', self.card['free_floor_min'] if self.card else .4))
        if loop: self.ring(loop, tol, a)
        self.detours(R)

    def touch(self, t, S, r): return any(S[c] and gap(t.out, [self.at(c)]) <= r for c in self.cells(outline(t.x, t.z, t.w, t.d, t.turn, False, r)))

    def about(self, p, most=3): return [t.id for t in sorted((t for t in self.sol if gap(t.out, [tuple(p)]) < 1.5), key=lambda t: gap(t.out, [tuple(p)]))[:most]]

    def ring(self, loop, tol, a):
        """The ground a body of the ring's width sweeps as it goes; what it encloses is the island. A thin post in an open field is no island: the sweep closes in on it."""
        w, need = loop.get('width_m', 3), loop.get('island_m2', 4); P = self.parts(bytearray(v >= w / 2 - tol for v in self.F)); best = 0.0
        for part in P[:3]:
            swept = bytearray(len(self.F)); m = bytearray(len(self.F)); k = int((w / 2) / self.q)
            for c in part: m[c] = 1
            disc = [(i, int(math.sqrt(max(0, k * k - i * i)))) for i in range(-k, k + 1)]
            for c in part:                                     # only the edge of the part needs its disc
                if all(0 <= n < len(m) and m[n] for n in (c - 1, c + 1, c - self.nx, c + self.nx)): swept[c] = 1; continue
                x, z = c % self.nx, c // self.nx
                for i, h in disc:
                    if 0 <= z + i < self.nz:
                        lo, hi = max(0, x - h), min(self.nx, x + h + 1); swept[(z + i) * self.nx + lo:(z + i) * self.nx + hi] = b'\1' * (hi - lo)
            for hole in self.parts(bytearray(not s for s in swept)):
                if not any(c % self.nx in (0, self.nx - 1) or c // self.nx in (0, self.nz - 1) for c in hole): best = max(best, len(hole) * a)
        self.info['island_m2'] = round(best, 1)
        if best < need: self.fault('loop', 'the largest thing one can run round on %.1f m of ground is %.1f m2' % (w, best), [], best, need)

    def detours(self, R):
        goals = [(o.get('id'), o['at'], [c for c in self.cells(self.landing(o)) if R[c]]) for o in self.doors if o is not self.main]
        if not self.main or not goals or self.indoor: return
        start = [c for c in self.cells(self.landing(self.main)) if R[c]]
        if not start: return
        s0 = min(start, key=lambda c: math.dist(self.at(c), self.main['at'])); D = {s0: 0.0}; H = [(0.0, s0)]; nx = self.nx; want = {min(g[2], key=lambda c: math.dist(self.at(c), g[1])): g[0] for g in goals if g[2]}; got = {}
        while H and len(got) < len(want):
            d, c = heapq.heappop(H)
            if d > D[c]: continue
            if c in want: got[c] = d
            i = c % nx
            for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
                m = c + di + dj * nx
                if 0 <= i + di < nx and 0 <= m < len(R) and R[m] and d + (1.41421 if di and dj else 1) < D.get(m, 1e9): D[m] = d + (1.41421 if di and dj else 1); heapq.heappush(H, (D[m], m))
        far = []
        for c, d in got.items():                               # straight line in the same grid steps, so that the grid itself adds nothing
            x, z = abs(c % nx - s0 % nx), abs(c // nx - s0 // nx); far.append((d / max(1, max(x, z) + .41421 * min(x, z)), want[c]))
        if far: self.measure('detour', max(far)[0], ('max', 1.25), [max(far)[1]])

    # -------------------------------------------------------------- can it be used
    def usable(self):
        crowd, sides, seats_at = [], 0, {t.group for t in self.sol if t.seat and not t.anchor}
        for t in self.sol:
            if t.state in WAIVED: continue
            use = t.c.get('use_space_m') or {}
            others = [s for s in self.sol if s is not t and s.group != t.group]
            for side, u in use.items():
                S = {'all': ('front', 'back', 'left', 'right'), 'side': ('left', 'right')}.get(side, (side,)); ok = []
                if t.seat or (t.id in seats_at and 'table' in t.role): full = True      # a seat has its own rule; the seat at a table is its use
                else:
                    ok = [any(self.R[c] and self.reach(t, s, self.at(c)) for c in self.cells(t.side(s, u, .05))) for s in S]; full = any(ok) if side in ('all', 'side') else all(ok)
                    if not full: self.fault('use', 'nobody can stand at the %s of %s' % ('side' if side == 'side' else side if side != 'all' else 'sides', t.id), [t.id], limit=u, at=(t.x, t.z))
                if side in ('all', 'side'): continue
                P = t.side(side, u); n = 1 - shared(P, self.rect) / area(P) + sum(shared(P, s[1]) for s in self.solids) / area(P) + sum(shared(P, s.out) for s in others if math.hypot(s.x - t.x, s.z - t.z) < s.r + t.r + u) / area(P); sides += 1
                if n > .2 and full: crowd.append(t.id)
            if t.seat:
                P = t.side('front', .25, width=.8); a = area(P); n = 1 - shared(P, self.rect) / a + sum(shared(P, s[1]) for s in self.solids) / a + sum(shared(P, s.out) for s in others if s.h > .3 and not FIXED_OF(s.role) and math.hypot(s.x - t.x, s.z - t.z) < s.r + t.r + .3) / a
                if not self.touch(t, self.R, .45): self.fault('sit', 'nobody can get to %s' % t.id, [t.id], limit=.45, at=(t.x, t.z))
                elif n > .6: self.fault('sit', '%s has no room for knees' % t.id, [t.id], n, .6, (t.x, t.z))
        self.measure('use_crowded', len(crowd), ('max', 0), crowd, '%s (%d sides looked at)' % (MEASURES['use_crowded'], sides))

    def reach(self, t, side, p):
        """from the spot p straight to that side of t: nothing solid between"""
        v = {'front': t.front, 'back': (-t.front[0], -t.front[1]), 'right': t.right, 'left': (-t.right[0], -t.right[1])}[side]; n = (p[0] - t.x) * v[0] + (p[1] - t.z) * v[1] - (t.d if side in ('front', 'back') else t.w) / 2; k = self.q
        while k < n - .5 * self.q:
            i, j = int((p[0] - v[0] * k) / self.q), int((p[1] - v[1] * k) / self.q)
            if 0 <= i < self.nx and 0 <= j < self.nz and self.F[j * self.nx + i] <= 0: return False
            k += self.q
        return True

    def relation(self, t):
        """how a companion stands to its anchor, by the request, or None"""
        for p in self.wants:
            if p.get('id') == t.group or (p.get('role') == getattr(self.by.get(t.group), 'role', None) and not any(q.get('id') == t.group for q in self.wants)):
                for w in p.get('with') or []:
                    if w.get('role') == t.role: return w.get('relation')
        return None

    def aim(self, t, o):
        """degrees between the front of t and the nearest point of o"""
        P = o.out; best = min(((_to_seg((t.x, t.z), a, b), a, b) for a, b in zip(P, P[1:] + P[:1])), key=lambda v: v[0]); a, b = best[1:]; n = (b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2
        k = max(0, min(1, ((t.x - a[0]) * (b[0] - a[0]) + (t.z - a[1]) * (b[1] - a[1])) / n)) if n else 0; dx, dz = a[0] + k * (b[0] - a[0]) - t.x, a[1] + k * (b[1] - a[1]) - t.z; m = math.hypot(dx, dz)
        if m < 1e-6: dx, dz = o.x - t.x, o.z - t.z; m = math.hypot(dx, dz) or 1
        return math.degrees(math.acos(max(-1, min(1, (dx * t.front[0] + dz * t.front[1]) / m))))

    def seats(self):
        far, blind, tight, places = [], [], [], 0
        for t in self.T:
            if not t.seat or t.on: continue
            a = self.by.get(t.group); places += max(1, int(t.w / .55)) if not t.round else 1
            if t.role in ('stone_table_set',): continue
            rel = self.relation(t) if a is not t else None
            if a is not t and a.state not in WAIVED and (rel in FACING or rel is None and FIXED_OF(a.role)):
                n = self.aim(t, a)
                if n > 60: self.fault('seat_faces', '%s looks %d degrees past %s' % (t.id, round(n), a.id), [t.id, a.id], n, 60, (t.x, t.z)); continue
                if FIXED_OF(a.role) and rel != 'ranks' and gap(t.out, a.out) > .45: far.append(t.id)
                if t.role in ('chair', 'stool') and t.solid:
                    P = t.side('back', .3); n = 1 - shared(P, self.rect) / area(P) + sum(shared(P, s[1]) for s in self.solids) / area(P) + sum(shared(P, s.out) for s in self.sol if s is not t and s is not a) / area(P)
                    if n > .35: tight.append(t.id)
                continue
            eye = lambda o: math.dist((t.x, t.z), o['at']) < 5 and self.aim(t, _Spot(o['at'])) < 60
            if self.indoor and not any(o is not t and o.solid and gap(t.out, o.out) < 5 and self.aim(t, o) < 50 for o in self.T) and not any(map(eye, self.doors + self.windows)): blind.append(t.id)
        self.measure('seat_gap', len(far), ('max', 0), far); self.measure('seat_room', len(tight), ('max', 0), tight); self.measure('seat_view', len(blind), ('max', 0), blind)
        n = (self.L.get('people') or {}).get('number')
        if self.indoor and _num(n) and n > 0 and places: self.measure('seats', places / n, ('min', .8), text='%s (%d for %g)' % (MEASURES['seats'], places, n))

    def lounge(self):
        """standing lamps, and whether a sofa and the soft chairs belong together"""
        S = [t for t in self.sol if t.seat]; W = [(a, b) for a, b in zip(self.rect, self.rect[1:] + self.rect[:1])] + [s[1] for s in self.solids]; loose = []
        for t in self.sol:
            if t.role != 'floor_lamp' or t.state or not self.indoor: continue
            two = sorted(gap(t.out, [a, b]) for a, b in zip(self.rect, self.rect[1:] + self.rect[:1]))[1]; beside = any(gap(t.out, s.out) <= .6 and (t.x - s.x) * s.front[0] + (t.z - s.z) * s.front[1] < s.d / 2 for s in S)
            if two > .6 and not beside and not any(gap(t.out, w) < .6 and gap(t.out, [a, b]) < .6 for w in W[4:] for a, b in W[:4]): loose.append(t.id)
        self.measure('lamp_place', len(loose), ('max', 0), loose); sofas = [t for t in S if t.role == 'sofa']; bad = []
        for s in sofas:
            see = [o for o in self.sol if o is not s and 1.0 <= gap(s.out, o.out) <= 5.5 and self.aim(s, o) < 40 and (o.role not in ('coffee_table', 'floor_lamp'))]
            if not see and not any(self.aim(s, _Spot(w['at'])) < 40 for w in self.windows + [h for h in self.S.get('hearths') or [] if isinstance(h, dict) and _nums(h.get('at'), 2)]) and self.indoor: bad.append(s.id)
        for t in S:
            if t.role != 'armchair' or not sofas: continue
            s = min(sofas, key=lambda s: gap(t.out, s.out)); d = gap(t.out, s.out); mid = [o for o in self.sol if o.group == s.group and 'table' in o.role and o.role != 'side_table'] + [s]; rugs = [o for o in self.floor if o.role == 'rug' and shared(o.out, s.side('front', .6)) > .1]; toe = [(t.x + t.front[0] * t.d * .35, t.z + t.front[1] * t.d * .35)]
            if d > 2.6 or min(self.aim(t, o) for o in mid) > 60 or rugs and not any(gap(r.out, toe) < .05 for r in rugs): bad.append(t.id)
        self.measure('seat_group', len(bad), ('max', 0), bad)

    # -------------------------------------------------------------- what belongs there
    def asked(self):
        req = self.req if isinstance(self.req, dict) else {}; self.wants = [p for p in req.get('pieces') or [] if isinstance(p, dict)]; named = {p.get('role') for p in self.wants} | {w.get('role') for p in self.wants for w in p.get('with') or []}
        lim, card, year = self.lim, self.card, self.lim.get('year'); no = set(lim.get('forbid') or []); rule = {r: k for k in (card or {}).get('must_not', []) for r in WORDS.get(k.lower(), '').split()}
        for t in self.T:
            if not str(t.p.get('why') or '').strip(): self.fault('why', '%s has no reason' % t.id, [t.id])
            hit = no & {t.role, t.p.get('asset'), t.c.get('class')}
            if hit: self.fault('forbidden', '%s: "%s" is forbidden here' % (t.id, sorted(hit)[0]), [t.id])
            elif t.role in rule and t.role not in named: self.fault('forbidden', '%s: the card of this place says no "%s"' % (t.id, rule[t.role]), [t.id])
            if _num(year) and (t.c.get('not_before') or -9999) > year: self.fault('period', '%s: no %s before %d' % (t.id, t.role, t.c['not_before']), [t.id], t.c['not_before'], year)
            if _num(year) and (t.c.get('not_after') or 9999) < year: self.fault('period', '%s: no %s after %d' % (t.id, t.role, t.c['not_after']), [t.id], t.c['not_after'], year)
            s = t.p.get('scale', 1); lo, hi = (.8, 1.25) if t.owner == 'scenery' else (1, 1)
            if not _num(s) or not lo - .001 <= s <= hi + .001: self.fault('scale', '%s has scale %s' % (t.id, s), [t.id], s, '%g to %g' % (lo, hi))
        n = len(self.L.get('items') or [])
        if _num(lim.get('pieces')) and n > lim['pieces']: self.fault('budget', '%d things, %d allowed' % (n, lim['pieces']), [], n, lim['pieces'])
        does = Counter()                                       # each role, and the ones it may stand in for
        for t in self.T:
            if not t.on: does[t.role] += 1
        stand = lambda r: does[r] + sum(does[s] for s in (self.C.get(r) or {}).get('may_stand_in', ()) if s not in named)
        said = ' '.join(map(str, self.L.get('gave_up') or [])).lower(); told = lambda *w: any(str(x).lower() in said or str(x).replace('_', ' ').lower() in said for x in w if x)
        need = Counter(); piece = {}
        for p in self.wants: need[p.get('role')] += p['count'] if isinstance(p.get('count'), int) else 1; piece.setdefault(p.get('role'), []).append(p)
        lost = []
        for r, k in need.items():
            have = stand(r); P = piece[r]; must = any(p.get('strength') == 'must' for p in P)
            if not have and must: self.fault('must', 'no %s: %s' % (r, P[0].get('why') or 'asked for as a must'), [str(P[0].get('id') or r)], 0, k)
            elif have < k and not told(r, *[p.get('id') for p in P]): self.fault('left_out', '%d of %d %s are there and gave_up says nothing' % (have, k, r), [str(P[0].get('id') or r)], have, k)
        for p in self.wants:
            G = [t for t in self.sol if t.anchor and (t.id == p.get('id') or not p.get('id') and t.role == p.get('role'))]
            for g in G:
                for w in p.get('with') or []:
                    k = sum(t.group == g.id and t.role == w.get('role') for t in self.T); c = w.get('count', 1)
                    if isinstance(c, int) and k < c and not told(w.get('role'), g.id): lost.append('%s: %d of %d %s' % (g.id, k, c, w.get('role')))
        self.measure('companions', len(lost), ('max', 0), lost)
        if card and not self.wants:
            big = 0 if self.W * self.D < (card['size_m2'][0] + card['size_m2'][1]) / 2 else 1
            for p in card['pieces']:
                if p['strength'] == 'must' and p['count'][big] and not stand(p['role']): self.fault('must', 'no %s: %s' % (p['role'], p['why']), [p['role']], 0, p['count'][big])
        elif card: self.info['card_musts_missing'] = [p['role'] for p in card['pieces'] if p['strength'] == 'must' and not stand(p['role'])]
        weak = [t.id for t in self.T if str(t.p.get('why') or '').strip().lower().rstrip('.') in WEAK | {t.role, t.role.replace('_', ' ')}]; self.measure('weak_reason', len(weak), ('max', 0), weak)
        if card:
            k = card['size_m2']; A = self.W * self.D; d = card['all_things_dense']; j = min(range(3), key=lambda i: abs(math.log(A / k[i]))); self.measure('density', 10 * n / A, ('max', round(1.15 * 10 * d[j] / k[j], 1)))
            self.look += ['must not be: %s' % x for x in card['must_not'] if x.lower() not in WORDS]

    def fires(self):
        if (self.L.get('state') or {}).get('event') == 'fire': return
        burns = [t for t in self.T if 'burns' in t.tags and t.state != 'burnt']
        for f in self.T:
            if 'fire' not in f.tags or f.state in ('empty', 'broken', 'fallen'): continue
            light = f.role in ('wall_light', 'candle_stand')
            for t in burns:
                if t is f or t.role in FUEL and (light or gap(f.out, t.out) >= .1): continue
                n = gap(f.out, t.out); v = max(0, t.y - f.top, f.y - t.top); d = math.hypot(n, v); lim = .3 if light else 1.0
                if d < lim - .01: self.fault('fire', '%s burns %.2f m from %s' % (f.id, d, t.id), [f.id, t.id], d, lim, (t.x, t.z))
        near = []
        for a, b, m in (('dung_heap', 'well', 8), ('campfire', 'tent', 4.6), ('campfire', 'awning_tent', 4.6), ('campfire', 'tree', 3), ('campfire', 'great_tree', 3), ('campfire', 'fruit_tree', 3)):
            near += ['%s and %s, %.1f m' % (p.id, q.id, gap(p.out, q.out)) for p in self.floor if p.role == a for q in self.floor if q.role == b if gap(p.out, q.out) < m]
        self.measure('apart', len(near), ('max', 0), near)

    def locks(self):
        for p in self.wants:
            if _nums(p.get('at'), 2) or _nums(p.get('at'), 3):
                t = self.by.get(p.get('id')); x, z = p['at'][0], p['at'][-1]
                if t and (math.dist((t.x, t.z), (x, z)) > .01 or _num(p.get('turn')) and abs((t.turn - p['turn'] + 180) % 360 - 180) > .5): self.fault('lock', '%s stands %.2f m from where the request fixed it' % (t.id, math.dist((t.x, t.z), (x, z))), [t.id], math.dist((t.x, t.z), (x, z)), .01, (t.x, t.z))
        for p in (self.before or {}).get('items') or []:
            if not p.get('lock'): continue
            t = self.by.get(p['id'])
            if not t: self.fault('lock', '%s was locked and is gone' % p['id'], [p['id']])
            elif math.dist((t.x, t.y, t.z), p['at']) > .002 or abs((t.turn - p['turn'] + 180) % 360 - 180) > .1: self.fault('lock', '%s was locked and moved %.2f m' % (t.id, math.dist((t.x, t.y, t.z), p['at'])), [t.id], math.dist((t.x, t.y, t.z), p['at']), .002, (t.x, t.z))

    # -------------------------------------------------------------- how it reads
    def camera(self):
        cam = self.L.get('camera') or {}
        if cam.get('free'): return                                                             # it goes everywhere (settings.py): nothing is behind anything for good
        pitch = cam.get('pitch_deg') if _num(cam.get('pitch_deg')) else 50; h = head(cam.get('heading_deg') or 0); tan = math.tan(math.radians(max(5, min(89, pitch)))); q, nx = self.q, self.nx
        tall = [(t.out, t.top - self.height(t.x, t.z), t.id) for t in self.sol if 'fades' not in t.tags and t.h > EYE] + [(s[1], s[2], s[0]) for s in self.solids if s[2] > EYE]; high = {}
        for P, top, i in tall:
            for c in self.cells(P): high[c] = max(high.get(c, (0, '')), (top, str(i)))
        most = max([v[0] for v in high.values()] or [0]); reach = int((most - EYE) / tan / q) + 1 if high else 0; n = hid = 0; by = Counter()
        for c in range(0, len(self.R), 7 if len(self.R) > 4000 else 1):
            if not self.R[c]: continue
            n += 1; x, z = self.at(c)
            for k in range(1, reach + 1):
                i, j = int((x + h[0] * k * q) / q), int((z + h[1] * k * q) / q)
                if not (0 <= i < nx and 0 <= j < self.nz): break
                v = high.get(j * nx + i)
                if v and v[0] > EYE + k * q * tan: hid += 1; by[v[1]] += 1; break
        self.measure('hidden_ground', hid / max(1, n), ('max', .02), [i for i, _ in by.most_common(4)])
        s = abs(h[0]) * self.W + abs(h[1]) * self.D; depth = lambda t: ((t.x - self.W / 2) * h[0] + (t.z - self.D / 2) * h[1]) / s + .5                    # 1 at the camera's wall
        across = lambda t: min(gap(t.out, [a, b]) for a, b in zip(self.rect, self.rect[1:] + self.rect[:1]) if abs((b[0] - a[0]) * h[0] + (b[1] - a[1]) * h[1]) > .7 * math.dist(a, b))
        near = [t.id for t in self.sol if t.h > 1.2 and 'fades' not in t.tags and depth(t) > .67 and across(t) > .3 and t.owner != 'structures'] if self.indoor else []; self.measure('tall_near', len(near), ('max', 0), near)
        F = [t for t in self.sol if (t.c.get('use_space_m') or {}).get('front') and t.owner != 'scenery']; B = [t.id for t in F if t.front[0] * h[0] + t.front[1] * h[1] < -.7]
        if len(F) > 2: self.measure('backs_to_camera', len(B) / len(F), ('max', .34), B)

    def weight(self, t):
        """how much a thing draws the eye: its face and height, more with a fire, a light or people about it"""
        return max(t.w, t.d) * t.h * (1.5 if t.tags & {'fire', 'light'} else 1) * (.5 if t.owner == 'scenery' and t.role != 'great_tree' else 1)

    def picture(self):
        A = [t for t in self.sol if t.anchor and not t.role.startswith(('rubble', 'fence', 'hedge', 'stake'))]
        if len(A) > 2 and self.main:
            wish = {p.get('id') for p in self.wants if (p.get('relations') or {}).get('on_view') or (p.get('relations') or {}).get('on_axis')} ; A.sort(key=lambda t: -self.weight(t) * (1.3 if t.id in wish else 1)); a = A[0]; b = next((t for t in A if t.role != a.role), None)
            eye = tuple(self.main['at']); rise = lambda t: (t.top - EYE) / max(.1, math.dist(eye, (t.x, t.z))); block = [t.id for t in self.sol if t is not a and t.group != a.group and rise(t) > max(0, rise(a)) and 'fades' not in t.tags and gap(t.out, [eye, (a.x, a.z)]) == 0]; k = self.weight(a) / self.weight(b) if b else 9.0
            twins = [t.id for t in A if t.role == a.role and t is not a]
            self.measure('focus', 0.0 if block else min(k, 9.0), ('min', 1.15), [a.id] + ([b.id] if b else []), '%s: %s%s%s' % (MEASURES['focus'], a.id, ', hidden from the door by ' + block[0] if block else ', seen from the door', ', and %d more of its kind' % len(twins) if twins else ''))
        Q = Counter((t.x > self.W / 2, t.z > self.D / 2) for t in self.T); n = len(self.T)
        if n >= 12: self.measure('calm', 4 * min(Q[(a, b)] for a in (0, 1) for b in (0, 1)) / n, None if self.card and any(k in self.card['order'] for k in ('axis', 'axes', 'mirror', 'grid', 'rows', 'bay')) else ('max', .65))
        rule = {p.get('role') for p in self.wants + (self.card or {}).get('pieces', []) if {'grid', 'rows', 'bays', 'one_heading', 'mirror'} & set(p.get('relations') or {})}
        same = Counter((t.role, t.p.get('asset'), t.p.get('variant') or 0, tuple(round(v, 1) for v in t.p['size']), t.state) for t in self.sol if t.anchor and t.owner != 'scenery' and t.role not in rule); top = max(same.values() or [0]); self.measure('repetition', top, ('max', 6), sorted({k[0] for k, v in same.items() if v > 6}))
        wild = [t for t in self.floor if t.owner == 'scenery' and t.role not in rule and not t.role.endswith(('bed', 'run', 'pond', 'tree', 'cone', 'planter')) and t.role != 'pond']
        if len(wild) > 4: k = max(Counter(round(t.turn) % 360 for t in wild).values()); self.measure('even_plants', k / len(wild), ('max', .4))
        S = [(t.w * t.d * t.h, t.x, t.z) for t in self.sol if 'fades' not in t.tags]; m = sum(v[0] for v in S)
        if m: ritual = bool(self.card and 'axis' in self.card['order']); self.measure('balance', 2 * max(abs(sum(v[0] * v[1] for v in S) / m / self.W - .5), 0 if ritual else abs(sum(v[0] * v[2] for v in S) / m / self.D - .5)), ('max', .3 if ritual else .5))
        self.look += ['Say in three seconds what the place is for.', 'Where does the eye go first, and is that the thing that matters?', 'Walk from the main door to each thing people use. What is in the way?', 'Name three faults, even in a layout that passes.']

    def tidy(self):
        E = [(a, b) for a, b in zip(self.rect, self.rect[1:] + self.rect[:1])] if self.indoor else []; walls = [list(e) for e in E] + [s[1] for s in self.solids]; wall = lambda t: min([gap(t.out, w) for w in walls] or [99])
        off = [t.id for t in self.sol if t.c.get('home') == 'wall' and t.anchor and t.state not in WAIVED and 'table' not in t.role and self.indoor and .06 < min([gap(t.side('back', .02), w) for w in walls] or [0]) < .8]; self.measure('off_wall', len(off), ('max', 0), off)
        if self.indoor:
            odd = [t.id for t in self.sol if t.anchor and not t.round and t.owner != 'scenery' and t.state is None and not t.seat and max(t.w, t.d) > .7 and 4 < t.turn % 90 < 86]; self.measure('askew', len(odd), ('max', 0), odd)
        small = [t for t in self.sol if t.anchor and max(t.w, t.d) <= .8 and t.owner == 'objects' and t.c.get('home') in ('corner', 'any', 'wall', 'edge') and not t.tags & {'seat', 'light', 'fire'}]
        rim = lambda t: wall(t) if self.indoor or t.c.get('home') not in ('edge', 'corner') else min(wall(t), t.x, t.z, self.W - t.x, self.D - t.z); own = {t.id: rim(t) <= .6 or any(o not in small and o.w * o.d > 1.5 * t.w * t.d and gap(t.out, o.out) <= .6 for o in self.sol) for t in small}
        lone, left = [], list(small)                           # things that touch are one heap: it needs one owner between them, and three or more own themselves (a stack of goods)
        while left:
            heap = [left.pop()]
            for t in heap:
                more = [o for o in left if gap(t.out, o.out) <= .6]; heap += more; left = [o for o in left if o not in more]
            if len(heap) < 3 and not any(own[t.id] for t in heap): lone += [t.id for t in heap]
        self.measure('ownerless', len(lone), ('max', 0), lone)
        G, S = [], self.sol
        for i, a in enumerate(S):
            for b in S[i + 1:]:
                if a.group != b.group and (a.owner, b.owner) != ('structures', 'structures') and math.hypot(a.x - b.x, a.z - b.z) < a.r + b.r + .5 and 'scenery' not in (a.owner, b.owner) and .12 < gap(a.out, b.out) < .5: G.append('%s and %s' % (a.id, b.id))
            if .12 < wall(a) < .5 and a.owner != 'scenery': G.append('%s and the wall' % a.id)
        if S: self.measure('narrow_gaps', 10 * len(G) / len(S), ('max', 2), G)
        tables = [t for t in self.sol if FIXED_OF(t.role) and t.state not in WAIVED and t.role != 'table_tomb']; used = (self.L.get('state') or {}).get('use')
        if len(tables) > 2: full = [t for t in tables if any(o.on == t.id for o in self.tops)]; self.measure('dressed', len(full) / len(tables), ('max', .75) if not _num(used) or used > 0 else None, [t.id for t in full])
        def odd(t):
            w, h = max(t.c['size_m'][:2]), t.c['size_m'][2]; a = self.by.get(t.group); F = t.p.get('surface_m'); F = F[0] if isinstance(F, (list, tuple)) and len(F) == 1 else F; k = [(max(t.w, t.d), w)]
            if t.seat and a and a is not t and w < t.w <= a.w: k = []                       # a bench as long as its table
            if t.mount != 'ceiling': k.append((F, t.c['surface_m']) if _num(F) and _num(t.c.get('surface_m')) else (t.h, h))              # a lamp's height is mostly chain; a bed's is where one lies, not its head board
            return any(not b / 1.6 <= v <= b * 1.6 for v, b in k if max(v, b) > .1)
        size = [t.id for t in self.T if t.state != 'fallen' and t.owner != 'scenery' and not t.c.get('small') and odd(t)]; self.measure('odd_size', len(size), ('max', 0), size)
        if self.G:
            fall = lambda t: (lambda H: max(H) - min(H))([self.height(*p) for p in t.out]); tilt = [t.id for t in S if t.owner != 'scenery' and fall(t) > .15]; self.measure('slope', len(tilt), ('max', 0), tilt)

    def wishes(self):
        """what the request says about where things stand"""
        miss, bad_pattern, n_pattern = [], [], 0; door = self.main and tuple(self.main['at']); f = head(self.main['turn']) if self.main else (0, -1)
        for p in self.wants:
            rel = p.get('relations') or {}; G = [t for t in self.sol if t.anchor and (t.id == p.get('id') or t.role == p.get('role') and not any(q.get('id') == t.id for q in self.wants if q is not p))]
            if not isinstance(rel, dict): continue
            for t in G:
                no = lambda w: miss.append('%s: %s' % (t.id, w)); O = lambda r: [o for o in self.sol if o is not t and o.role == r]
                for k, v in rel.items():
                    if isinstance(v, dict) and 'role' in v:
                        Q = O(v['role']); g = v.get('gap_m')
                        if not Q: continue
                        d = min(gap(t.out, o.out) for o in Q)
                        if k == 'near' and _nums(g, 2) and not g[0] - .1 <= d <= g[1] + .1: no('%.1f m from the %s, asked %g to %g' % (d, v['role'], *g))
                        if k == 'apart' and _num(g) and d < g - .1: no('%.1f m from the %s, asked %g or more' % (d, v['role'], g))
                        if k == 'faces' and min(self.aim(t, o) for o in Q) > 60: no('does not face the %s' % v['role'])
                    elif v and door:
                        if k == 'sees_door' and self.aim(t, _Spot(door)) > 75: no('does not see the door')
                        if k == 'by_door' and gap(self.landing(self.main), [(t.x, t.z)]) - min(t.w, t.d) / 2 > 2.5: no('is not by the door')
                        if k == 'far_door' and (t.x - door[0]) * f[0] + (t.z - door[1]) * f[1] < .5 * (abs(f[0]) * self.W + abs(f[1]) * self.D): no('is not in the far half')
                        if k == 'by_window' and self.windows and min(gap(t.out, [tuple(o['at'])]) for o in self.windows) > 1.2 + max(o['width_m'] for o in self.windows) / 2: no('is not by a window')
                        if k == 'on_axis' and min(abs(t.x - self.W / 2) if abs(f[1]) > .5 else abs(t.z - self.D / 2), 9) > .15: no('is off the middle line')
            H = [t.turn % 360 for t in G]
            if len(G) > 2 and {'one_heading', 'rows', 'grid'} & set(rel):
                n_pattern += len(G); m = max(H, key=lambda a: sum(abs((a - b + 180) % 360 - 180) < 6 for b in H)); out = {t.id for t in G if abs((t.turn - m + 180) % 360 - 180) >= 6}
                if {'rows', 'grid'} & set(rel):
                    e = head(m); line = lambda t, v: any(o is not t and abs((o.x - t.x) * v[0] + (o.z - t.z) * v[1]) < .2 for o in G)
                    out |= {t.id for t in G if not (line(t, e) or line(t, (e[1], -e[0])))}
                bad_pattern += sorted(out)
            if len(G) > 1 and rel.get('mirror'):
                n_pattern += len(G); flip = (lambda t: (self.W - t.x, t.z)) if abs(f[1]) > .5 else (lambda t: (t.x, self.D - t.z)); bad_pattern += [t.id for t in G if not any(math.dist(flip(t), (o.x, o.z)) < .2 for o in G)]
        self.measure('wishes', len(miss), ('max', 0), miss)
        if n_pattern: self.measure('pattern', len(bad_pattern) / n_pattern, ('max', .1), bad_pattern)

    def run(self):
        if self.read():
            self.asked(); self.places(); self.support(); self.hanging(); self.openings(); self.walk(); self.usable(); self.seats(); self.lounge(); self.fires(); self.locks(); self.camera(); self.picture(); self.tidy(); self.wishes()
            self.info.update(things=len(self.T), to_make=sorted({t.role for t in self.T if not t.p.get('asset')}), cell_m=self.q, gave_up=self.L.get('gave_up') or [])
        return self.report()

    def report(self):
        order = {k: i for i, k in enumerate(RULES)}; self.hard.sort(key=lambda h: order[h['check']])
        return {'ok': not self.hard, 'hard': self.hard, 'soft': self.soft, 'look': self.look, 'info': self.info}


class _Spot:
    """a point that can be aimed at"""
    def __init__(self, at): self.x, self.z = at[0], at[1]; self.out = [(at[0], at[1])] * 2


def check(layout, request=None, before=None):
    J = Judge(layout, request, before)
    try: return J.run()
    except (TypeError, ValueError, KeyError, IndexError, AttributeError, ZeroDivisionError) as e:           # a file so broken that the judge stumbles is refused, not a crash of whoever asked
        t = e.__traceback__
        while t.tb_next: t = t.tb_next
        J.fault('format', 'the judge stumbled over this file (%s: %s, in %s)' % (type(e).__name__, e, t.tb_frame.f_code.co_name)); return J.report()


def text(report):
    H, S = report['hard'], report['soft']; L = ['REFUSED: %d hard fault%s' % (len(H), 's' * (len(H) != 1)) if H else 'sound: no hard fault. That is not yet good: look at the pictures']
    for k in dict.fromkeys(h['check'] for h in H):
        L.append('  %-10s %s. To mend: %s' % (k, RULES[k][0], RULES[k][1])); G = [h for h in H if h['check'] == k]; L += ['     - ' + h['text'] for h in G[:8]] + (['     ... %d more' % (len(G) - 8)] if len(G) > 8 else [])
    L.append('measures (advice, never added up)')
    for s in S:
        if not s['ok']: L.append('  look at %-15s %-6s %-9s %s%s' % (s['measure'], '%g' % s['value'], '(%s)' % s['limit'], s['text'], ' : ' + ', '.join(map(str, s['items'][:6])) if s['items'] else ''))
    L.append('  within limits: ' + ', '.join('%s %g%s' % (s['measure'], s['value'], ' (%s)' % s['limit'] if s['limit'] else '') for s in S if s['ok'] and s['value'] is not None))
    if report['info'].get('gave_up'): L += ['given up: ' + str(g) for g in report['info']['gave_up']]
    if report['info'].get('shut_off_before_m2'): L.append('%s m2 of the ground were shut off by the walls and heaps themselves, before anything stood there' % report['info']['shut_off_before_m2'])
    if report['info'].get('card_musts_missing'): L.append('the card calls these a must, the request left them out: ' + ', '.join(report['info']['card_musts_missing']))
    return '\n'.join(L + ['look at the pictures and answer'] + ['  - ' + t for t in report['look']])


def main(argv):
    if not argv or argv[0] in ('-h', '--help'): print(__doc__); return 0
    with open(argv[0], encoding='utf-8') as f: r = check(json.load(f))
    print(json.dumps(r, indent=1) if '--json' in argv else text(r)); return 0 if r['ok'] else 1


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))

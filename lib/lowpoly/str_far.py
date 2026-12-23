"""A building for far away: the same outline, walls, roofs and colours with about half the triangles (palace 0.59, castle 0.54, a round tower 0.76, a plain modern box 0.94). Standard library only.

  thin(species) -> species       a new species, the given one untouched. "built" gets "detail": "far"
In a request: "detail": "far" (lp build), for a building or a whole site. Swap it in beyond about 45 m, or where a building is under 150 px tall: at that size what it loses is under three pixels wide.

WHAT GOES, dearest first by what a whole palace showed: merlons (as many again as needed: every second one, twice as wide, on straight walls), the sides of domes, drums, round posts and arches, capitals and bases,
corbels, rails, sills and lintels, footings, the floors, joists, posts and stairs inside, which nobody sees under a roof that stays on. WHAT STAYS: every wall, roof, tower and opening, its glass and the dark behind it, its timbers, a painted band, the
merlons of a round tower (twice as wide they no longer fit between its corners, and the crown goes bald).
A far building is only looked at: no way in, no colliders worth having, no fair test of its support. Ruin the full one, never the far one."""
import copy, re

GONE = {'bar', 'frames', 'jambs', 'ring', 'corbel', 'drum_band', 'string', 'cornice', 'foot', 'spout', 'tip', 'rail', 'rail_posts', 'knee', 'king', 'collar', 'plate', 'joists', 'girder', 'inner_posts', 'floor', 'tower_floor', 'ladder', 'rungs', 'stairs',
        'steps', 'step', 'grate', 'grate_bars', 'fountain', 'basin', 'stack_cap', 'landing', 'inner_rail', 'rafter', 'brace_in', 'pendentives', 'hinge',
        'trimmer', 'infill', 'newel', 'hand', 'hand_posts', 'landing_posts', 'well_posts', 'well_rail', 'trapdoor', 'balustrade', 'balustrade_rail', 'hall_posts', 'hall_beam', 'tower_storey', 'gallery', 'gallery_beam', 'west_gallery', 'screen', 'apse_floor'}
REFS = ('of', 'over', 'on', 'under_piece')


def base(i): return re.sub(r'\d+$', '', i)


def thin(species):
    d = copy.deepcopy(species)
    wells = [w for s in (d.get('stairs') or {}).values() for w in [s.get('well')] if w]
    for b in d['bases'].values():
        P = b['pieces']; by = {p['id']: p for p in P}; gone = {p['id'] for p in P if base(p['id']) in GONE}
        while True:                                          # what another still needs, stays
            need = {p[k] for p in P if p['id'] not in gone for k in REFS if isinstance(p.get(k), str)} & gone
            if not need: break
            gone -= need
        def rests(i, seen=()):
            return [i] if i not in gone else [x for r in by[i].get('rests_on') or [by[i].get('over') or by[i].get('of') or 'ground'] if r not in seen for x in (rests(r, seen + (i,)) if r in by else [r])]
        for p in P:
            if p.get('holes'):                               # no stairs, no openings for them
                p['holes'] = [h for h in p['holes'] if h not in wells]
                if not p['holes']: del p['holes']
            if p.get('openings'): p['openings'] = [o for o in p['openings'] if o['id'] != 'triforium']
            if p.get('rests_on'): p['rests_on'] = list(dict.fromkeys(x for r in p['rests_on'] for x in (rests(r) if r in by else [r])))
            c = p.get('crest')
            if c and not (by.get(p.get('over')) or {}).get('round_m') and not p.get('round_m'): w, h = c.get('merlon_m') or [.7, .6]; p['crest'] = dict(c, type=c.get('type', 'square') if c.get('type') == 'coping' else 'square', merlon_m=[w * 2, h], gap_m=c.get('gap_m', .55) * 2)
            for o in p.get('openings') or []:
                if o.get('head') in ('round', 'pointed', 'segmental', 'ogee'): o['arc'] = min(2 if o['size_m'][0] < 1.2 else 4, o.get('arc') or 6)
            if p['shape'] == 'post': p.update(capital='none', base='none', sides=min(p.get('sides', 4), 5)); p.pop('capital_m', None)
            if p['shape'] == 'roof':
                if p.get('sides', 0) > 8: p['sides'] = max(8, p['sides'] // 2)
                if p.get('type') in ('dome', 'onion', 'pointed') or 'dome' in base(p['id']): p['bands'] = min(p.get('bands', 4), 2)
                for k in ('rolls', 'columns'):
                    if p.get(k): p[k] = 1 if k == 'rolls' else max(1, p[k] // 3)
            if p['shape'] == 'wall' and p.get('round_m') and p.get('sides', 12) > 8 and not p.get('openings'): p['sides'] = 8
        b['pieces'] = [p for p in P if p['id'] not in gone]
    used = {str(v).split('/')[0] for b in d['bases'].values() for p in b['pieces'] for v in p.values() if isinstance(v, str)}; d['materials'] = {n: m for n, m in d['materials'].items() if n in used}
    if d.get('support', {}).get('materials'): d['support']['materials'] = {n: m for n, m in d['support']['materials'].items() if n in used}
    for k in ('hearths', 'stairs', 'storeys', 'open', 'no_way_up'): d.pop(k, None)
    if d.get('nodes'):
        used = {p.get('node') for b in d['bases'].values() for p in b['pieces']} | {p.get('node2') for b in d['bases'].values() for p in b['pieces']} | {o.get('over') for b in d['bases'].values() for p in b['pieces'] for o in p.get('openings') or []}; up = lambda n: [n] + (up(d['nodes'][n]['parent']) if d['nodes'][n].get('parent') in d['nodes'] else [])
        keep = {x for n in used if n in d['nodes'] for x in up(n)}; d['nodes'] = {n: v for n, v in d['nodes'].items() if n in keep}
        if not d['nodes']: del d['nodes']
    if isinstance(d.get('built'), dict): d['built']['detail'] = 'far'
    return d

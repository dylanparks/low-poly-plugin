"""Building styles mixed: each style gets a job, one leads, and where two meet a joining piece is named. Standard library only.

  {"build": "hall", "seed": 3, "name": "...", "mix": {"lead": "ottoman", "support": "mughal", "accent": "courtyard_medina",
      "jobs": {"openings": "mughal"},                       who has a job, over the usual split
      "blend": {"ornament": {"mughal": 2, "courtyard_medina": 1}},     two thirds of the parts from one, a third from the other
      "motif": "pointed"}}                                             the arch that every part repeats (left out: chosen)

JOBS       structure (what holds it up, and the massing), roof, openings (doors, windows, arcades), ornament, small (kiosks, chimneys, fountains). The lead has structure and roof, the support openings and
           ornament, the accent the small parts; without an accent the small parts are the support's.
BLEND      parts are whole: a door, a window, an arcade, a crest come from one style each, in the ratio asked for, as near as whole parts allow; the seed says which. Structure and roof are never cut up: a
           pool there means that the seed picks one style. Over the buildings of a site (str_site.py) the ratio holds for buildings.
ONE RULE   The support check judges by the system of the style that has "structure"; a dome is never put on what can't hold it: it gets its pendentives, drum and piers, or the mix is refused.
UNIFIED    the lead's stone, wood and trim everywhere; from each other style one accent (its dome, tile band, roof or door); one tone over all; one storey height and bay (the structure's); one arch; one wear.
           Pictures all lie at the same pixels a metre, as in every species.

  compare([Style]) -> {'shared': [...], 'clash': [{'axis', 'say'}]}        plan(mix, folder, seed) -> Mix: .by {job: Part} .report {...}        build(request, folder) -> Kit
  save(request, name) -> a dict for <name>.arch.json; lp build then takes it as "style": "<name>.arch.json"
Raises MixError with the reason when a mix can't stand, can't keep the weather out, or has no leader."""
import random

from lowpoly import str_build as B, str_styles as A

SHARE = {'structure': .30, 'roof': .25, 'openings': .20, 'ornament': .15, 'small': .10}                    # of what the eye sees
SAYS = {'lead', 'support', 'accent', 'also', 'jobs', 'blend', 'motif'}
GROUPS = {'openings': {'door': ('door', 'door_middle', 'street'), 'window': ('win', 'fill', 'pane'), 'arcade': ('arcade', 'gallery')},
          'ornament': {'crest': ('crest',), 'band': ('band', 'tile_eave'), 'frames': ('frame', 'frame_of', 'frame_m'), 'cornice': ('cornice', 'eave_slab', 'string'), 'portal': ('portal', 'iwan', 'panel'), 'beam ends': ('vigas', 'horns', 'viga_out', 'viga_m'), 'brackets': ('brackets', 'rail')},
          'small': {'kiosks': ('kiosks', 'kiosk', 'weights'), 'chimney': ('chimney', 'chimney_of'), 'fountain': ('fountain',), 'beasts': ('beasts',), 'porch': ('porch',)}}
SWAPS = ('house', 'pavilion', 'court', 'nave', 'tiers')                                                    # forms whose roof may come from another style; elsewhere roof and walls are one thing
ROUND = {'round': 'a round wall', 'pods': 'round rooms', 'shaft': 'a round shaft'}
WETNESS = {'temperate_wet': 3, 'hot_wet': 3, 'cold_wet': 3, 'windy_coast': 3, 'cold_snow': 2, 'mountain_snow': 2, 'mountain_cool': 2, 'any': 1, 'temperate_dry': 1, 'warm_dry': 1, 'cold_dry': 0, 'hot_dry': 0, 'arctic': 0}
COLD = {'cold_snow', 'mountain_snow', 'arctic', 'cold_wet', 'cold_dry'}
PAST = [({'courtyard_medina', 'spanish_mission'}, 'Iberia, 12th to 16th century: Moorish builders under Christian patrons'), ({'courtyard_medina', 'romanesque'}, 'Sicily, 12th century: Norman halls with Arab arcades and ceilings'),
        ({'courtyard_medina', 'ottoman'}, 'Algiers and Tunis, 16th to 18th century: domes of the capital over local courtyards'), ({'mughal', 'iranian_brick'}, 'north India, 16th century: masons from Persia and central Asia'),
        ({'mughal', 'haveli'}, 'Rajasthan, 16th to 18th century: court fashion in local palaces'), ({'ottoman', 'iranian_brick'}, 'Anatolia, 13th to 15th century: Persian brick and tile before the great domes'),
        ({'mughal', 'gothic_revival'}, 'British India, 19th century: revival halls with kiosks and onion domes'), ({'romanesque', 'gothic'}, 'France and England, late 12th century: pointed vaults on round-arched walls'), ({'viking_hall', 'romanesque'}, 'Norway, 12th century: portals of the south carved for timber halls'),
        ({'spanish_mission', 'pueblo'}, 'New Mexico, 17th century: mission plans in adobe with beam ends'), ({'chinese_hall', 'tibetan'}, 'Chengde, 18th century: battered white blocks with tiled halls on top'), ({'chinese_hall', 'shoin_teahouse'}, 'Japan, 7th to 9th century: halls after Tang models'),
        ({'machiya', 'neoclassical'}, 'Japan, 1870s: carpenters copying western fronts'), ({'swahili', 'courtyard_medina'}, 'the Swahili coast, 14th to 19th century: courts and carved doors by the sea routes'), ({'dutch_gable', 'balinese'}, 'Java, 18th century: gables and wide wet-season eaves'),
        ({'roman_house', 'egyptian_house'}, 'Alexandria, 1st century'), ({'roman_monumental', 'etruscan'}, 'Rome, 6th to 1st century BC')]


class MixError(B.BuildError): pass


class Part:
    """a style as one job of a mix sees it: its own table for the job, the mix's looks"""
    def __init__(self, style, recipe, looks): self.id, self.facts, self.grade, self.lacks, self.recipe, self.looks = style.id, style.facts, style.grade, style.lacks, recipe, looks
    def p(self, k, default=None): v = self.recipe.get(k); return default if v is None else v
    def look(self, role): return self.looks[role]


# ------------------------------------------------------------------ what a style is
def holds(s):
    """timber, earth or masonry: what carries the roof"""
    st = s.recipe.get('structure', {}); m = s.look('wall').rpartition(':')[2]; motif = A.looks()['materials'][m][0]
    if s.p('form') == 'pavilion' or st.get('wall') in ('frame', 'mixed') or st.get('props') or motif in ('boards', 'logs', 'wicker'): return 'timber'
    return 'earth' if any(x in s.facts.get('systems', [])[:1] for x in ('earth_wall',)) or motif == 'mud_brick' else 'cloth' if motif in ('plain_weave', 'linen', 'leather') else 'masonry'


def arch(s):
    o = s.recipe.get('openings', {}); L = [o.get(k, {}).get('head') for k in ('arcade', 'win', 'door')]; return next((h for h in L if h and h != 'flat'), 'flat')


def covers(s):
    r = s.recipe.get('roof', {}); t = r.get('type', 'gable'); return 'dome' if r.get('dome') and s.p('form') in ('domed', 'kiosk') else 'flat' if t == 'flat' else 'steep' if r.get('pitch', 45) >= 40 else 'low'


def compare(L):
    """what the styles share and where they part, from their facts"""
    ax = {'climate': lambda s: s.facts.get('climate', 'any'), 'held up by': holds, 'roof': covers, 'arch': arch, 'plan': lambda s: 'court' if s.p('form') == 'court' or 'court' in s.facts.get('axes', {}).get('massing', '') else 'solid', 'line': lambda s: s.facts.get('axes', {}).get('line', 'straight'),
          'ornament': lambda s: 'rich' if s.facts.get('axes', {}).get('ornament', 2) >= 3 else 'plain', 'open': lambda s: 'open' if s.facts.get('axes', {}).get('openness', 1) >= 3 else 'closed', 'crest': lambda s: 'battlements' if s.recipe.get('ornament', {}).get('crest') else 'none', 'band': lambda s: 'bands of pattern' if s.recipe.get('ornament', {}).get('band') else 'none'}
    shared, clash = [], []; mats = [set(m for m in s.facts.get('materials', []) if isinstance(m, str)) for s in L]; both = sorted(set.intersection(*mats)) if mats else []
    for k, f in ax.items():
        V = [f(s) for s in L]
        if len(set(v for v in V if not (k == 'climate' and v == 'any'))) <= 1: shared += ['%s: %s' % (k, next((v for v in V if v != 'any'), 'any'))] if V[0] != 'none' else []
        else: clash.append({'axis': k, 'say': ', '.join('%s %s' % (s.id, v.replace('_', ' ')) for s, v in zip(L, V))})
    if both: shared.append('materials: %s' % ', '.join(both))
    return {'shared': shared, 'clash': clash}


def precedent(L):
    ids = {s.id for s in L}; hit = ['%s: %s' % (' and '.join(sorted(p)), w) for p, w in PAST if p <= ids]; return hit or ['none known to this file: look for one before leaning on chance']


# ------------------------------------------------------------------ who does what
def _read(mix, folder):
    """the styles of a mix in their order, the lead first"""
    if isinstance(mix, list): mix = dict(zip(('lead', 'support', 'accent'), mix), **({'also': mix[3:]} if len(mix) > 3 else {}))
    if not isinstance(mix, dict): raise MixError('mix: {"lead": id, "support": id, "accent": id} or a list of ids, the lead first')
    err = ['mix.%s: not a word of a mix; it takes %s' % (k, ', '.join(sorted(SAYS))) for k in sorted(set(mix) - SAYS)]
    if not mix.get('lead'): err.append('mix.lead: one style has to lead: about half of what the eye sees')
    if not mix.get('support'): err.append('mix.support: a mix needs a second style')
    err += ['mix.%s: a style id' % k for k in ('lead', 'support', 'accent') if mix.get(k) and not isinstance(mix[k], str)] + ['mix.also: a list of style ids' for a in [mix.get('also') or []] if not isinstance(a, list) or not all(isinstance(x, str) for x in a)]
    for k in ('jobs', 'blend'):
        if not isinstance(mix.get(k) or {}, dict): err.append('mix.%s: {job: ...}' % k); continue
        for j, v in (mix.get(k) or {}).items():
            if k == 'jobs' and not isinstance(v, str): err.append('mix.jobs.%s: a style id' % j)
            if j not in B.JOBS: err.append('mix.%s.%s: one of %s' % (k, j, ', '.join(B.JOBS)))
    if err: raise MixError('; '.join(err))
    S = {}
    def get(n):
        s = A.get(n, folder)
        if isinstance(s, dict): raise MixError('mix: %s is a mix itself; mix styles, or build from it' % n)
        if s.grade == 'none': raise MixError('mix: %s is not built yet: %s' % (s.id, s.lacks or 'no shape for it'))
        return S.setdefault(s.id, s)
    main = [get(mix[k]) for k in ('lead', 'support', 'accent') if mix.get(k)] + [get(n) for n in mix.get('also') or []]
    jobs = {j: get(n) for j, n in (mix.get('jobs') or {}).items()}; blend = {}
    for j, pool in (mix.get('blend') or {}).items():
        if not isinstance(pool, dict) or not pool or not all(isinstance(v, (int, float)) and v > 0 for v in pool.values()): raise MixError('mix.blend.%s: {style id: how much, over 0}' % j)
        blend[j] = [(get(n), float(v)) for n, v in pool.items()]
    if len({s.id for s in main}) < len(main): raise MixError('mix: the same style twice')
    return mix, main, jobs, blend, list(S.values())


def ratio(pool, names, R, can=lambda who, name: True):
    """names shared out over a pool [(who, weight)], as near to the weights as whole things allow, each to one that can give it; R breaks ties"""
    t = sum(w for _, w in pool); want = [w * len(names) / t for _, w in pool]; n = [0] * len(pool); out = {}; names = list(names); R.shuffle(names)
    for k in sorted(names, key=lambda k: sum(can(who, k) for who, _ in pool)):
        i = max((i for i in range(len(pool)) if can(pool[i][0], k)), key=lambda i: want[i] - n[i]); out[k] = pool[i][0]; n[i] += 1
    return out


def _accent(s, owns):
    """the one thing of a style that keeps its own material: [roles], what it is"""
    r = s.recipe; dome = r.get('roof', {}).get('dome')
    if dome and ('roof' in owns or 'small' in owns): return ['dome', 'hat'] + (['roof'] if 'roof' in owns and s.look('roof') == s.look('dome') else []), 'domes'
    if r.get('ornament', {}).get('band') and ({'ornament', 'structure'} & owns): return ['band'], 'bands'
    if 'roof' in owns and covers(s) != 'flat': return ['roof', 'hat', 'dome'], 'roof'
    if 'openings' in owns: return (['screen', 'pane'], 'screens') if r.get('openings', {}).get('screens') else (['door'], 'doors')
    return ['trim'] if 'ornament' in owns else ['metal'], 'trim' if 'ornament' in owns else 'metal'


class Mix:
    def __init__(self, mix, folder='.', seed=0, use=None, owner=None):
        """owner: the style that has structure and roof in this building of a site; the lead's stone stays"""
        mix, main, jobs, blend, every = _read(mix, folder); lead = main[0]; self.lead, self.every, self.main = lead, every, main; R = random.Random('mix/%s/%d' % ('/'.join(s.id for s in every), seed)); self.report = q = {'notes': [], 'joins': [], 'warnings': []}
        body = A.get(owner, folder) if owner else lead; second = next((s for s in main[1:] if s.id != body.id), lead) if owner is None else body; third = main[2] if len(main) > 2 and owner is None else second
        who = {'structure': body, 'roof': body, 'openings': second, 'ornament': second, 'small': third}
        who.update({j: s for j, s in jobs.items() if owner is None or j not in ('structure', 'roof')})
        who.update({j: R.choices([s for s, _ in p], [w for _, w in p])[0] for j, p in blend.items() if j in ('structure', 'roof') and owner is None})
        parts = {}                                             # which style gives which part of a job
        tables = {j: dict(who[j].recipe.get(j, {})) for j in B.JOBS}; seen = {j: {who[j].id: 1.0} for j in B.JOBS}
        for j, pool in blend.items():
            if j not in GROUPS or owner is not None: continue
            have = [g for g, ks in GROUPS[j].items() if any(k in s.recipe.get(j, {}) for s, _ in pool for k in ks)]; gives = lambda s, g: any(k in s.recipe.get(j, {}) for k in GROUPS[j][g]); got = ratio(pool, have, R, gives); keys = [k for ks in GROUPS[j].values() for k in ks]; T = {k: v for k, v in who[j].recipe.get(j, {}).items() if k not in keys}; n = {}
            for g in have:
                s = got[g]; T.update({k: s.recipe[j][k] for k in GROUPS[j][g] if k in s.recipe.get(j, {})}); parts.setdefault(j, {})[g] = s.id; n[s.id] = n.get(s.id, 0) + 1
            tables[j] = T; seen[j] = {i: x / float(len(have)) for i, x in n.items()} if have else seen[j]
        share = {}
        for j, d in seen.items():
            for i, x in d.items(): share[i] = share.get(i, 0) + SHARE[j] * x
        self.share = {i: round(x, 2) for i, x in sorted(share.items(), key=lambda x: -x[1])}
        if owner is None:
            if max(share, key=share.get) != lead.id: raise MixError('mix: %s has %d%% of what the eye sees and %s, the lead, %d%%: no style leads. Give the lead another job, or let %s lead' % (max(share, key=share.get), 100 * max(share.values()), lead.id, 100 * share.get(lead.id, 0), max(share, key=share.get)))
            if share[lead.id] < .45: q['warnings'].append('the lead has only %d%% of what the eye sees; about half reads better' % (100 * share[lead.id]))
        if len(main) > 3 or len(share) > 3: q['warnings'].append('%d styles: more than three read as clutter' % max(len(main), len(share)))
        self._stands(who, use)
        # ---------------- one look
        m = mix.get('motif') or next((h for h in [arch(who['openings'])] + [arch(s) for s in main] if h != 'flat'), 'flat') if owner is None else mix.get('motif') or next((h for h in map(arch, main) if h != 'flat'), 'flat'); op = tables['openings'] = dict(tables['openings']); timber = holds(who['structure']) == 'timber'
        for k in ('arcade', 'win', 'door'):
            h = 'pointed' if m == 'multifoil' and k != 'arcade' else m                  # lobes are for the big arches: a window has the plain outline
            if k in op and op[k].get('head', 'flat') not in ('flat', h): op[k] = {a: b for a, b in op[k].items() if a not in ('rise', 'foils')}; op[k]['head'] = h; q['notes'].append('%s: the %s arch of the rest, not its own' % (k, h))
        if timber and op.get('arcade', {}).get('head', 'flat') != 'flat': op['arcade'] = dict(op['arcade'], head='flat'); q['joins'].append('arcade: straight beams on the posts; a frame of timber takes no thrust, so its arches would be boards')
        if who['roof'].id != who['structure'].id and not self.form and who['structure'].p('form') != 'pavilion' and tables['roof'].get('eave', 0) > .95: tables['roof'].update(eave=.95, verge=min(.6, tables['roof'].get('verge', .35))); q['notes'].append('roof: its eave drawn in to 0.95 m, as far as rafters reach from a wall without brackets')
        base = {r: lead.look(r) for r in B.JOB_OF}; q['accents'] = {}
        if owner is not None and who['structure'].p('form') == 'court': base['upper'] = base['wall'] = lead.look('inside')          # paler than the walls round it, so that the bands show
        for s in every:
            owns = {j for j, d in seen.items() if s.id in d}
            if s.id == lead.id or not owns: continue
            roles, what = _accent(s, owns); base.update({r: s.look(r) for r in roles}); q['accents'][s.id] = '%s: %s' % (what, s.look(roles[0]).rpartition(':')[2].replace('_', ' '))
            if 'roof' in owns and covers(s) != 'flat' and 'roof' not in roles: base['roof'] = s.look('roof'); q['notes'].append('roof: its own covering, %s: another one would not keep out rain at its pitch' % s.look('roof').rpartition(':')[2].replace('_', ' '))
        c = tables['ornament'].get('crest')
        if c: c = {'type': c} if isinstance(c, str) else dict(c); a, b = c.get('merlon_m', [.7, .6]); tables['ornament'] = dict(tables['ornament'], crest=dict(c, merlon_m=[max(.7, a), max(.55, b)], gap_m=max(.45, c.get('gap_m', .5))))          # one battlement size in every mix
        prop = who['structure'].recipe.get('ornament', {}).get('buttress')
        if prop: tables['ornament'] = dict(tables['ornament'], buttress=prop)                # it looks like ornament, and holds up the wall
        else: tables['ornament'].pop('buttress', None)
        pave = tables['structure']; tables['structure'] = dict(pave); self.by = {}
        for j in B.JOBS: rec = dict(who['structure'].recipe) if j == 'structure' else {}; rec[j] = tables[j]; self.by[j] = Part(who[j], rec, base)
        if self.form: self.by['structure'].recipe.update(form=self.form, uses={self.use: dict(self.by['structure'].recipe.get('uses', {}).get(self.use, {}), form=self.form, storeys=1, usual=1)}); self.by['structure'].recipe['structure'] = dict(pave, thick=max(.9, pave.get('thick', 0)), height=max(5.2, pave.get('height', 0)))
        wall = lead.look('wall').rpartition(':')[2]; self.palette = [A.looks()['materials'][wall][1], .1]
        q.update(compare(every)); q.update(lead=lead.id, who={j: seen[j] for j in B.JOBS}, share=self.share, parts=parts, motif=m, precedent=precedent(every), palette='%s: stone of %s' % (wall.replace('_', ' '), lead.id)); self._answer(who)

    def _stands(self, who, use):
        """the reasons a mix can't be, and the pieces where two systems meet"""
        b, r, q = who['structure'], who['roof'], self.report; self.form = None; uses = b.p('uses', {'house': {}}); self.use = use or next(iter(uses)); u = uses.get(self.use, {}); f = u.get('form') or b.p('form', 'house'); h = holds(b)
        if b.id == r.id: return
        c = b.facts.get('climate', 'any'); w = B.weather(r, c); top = covers(r); plan = u.get('plan') or b.p('plan', [8, 6]); t = b.recipe.get('structure', {}).get('thick', .3)
        if w: raise MixError('mix: the roof of %s on the walls of %s: %s' % (r.id, b.id, w))
        if top == 'dome':
            if f in ('domed', 'kiosk'): q['joins'].append('dome: on the drum and pendentives of %s' % b.id); return
            if h != 'masonry' or t < .45 and f != 'court': raise MixError('mix: the dome of %s on the %s of %s: it pushes outward with about a fifth of its weight and needs masonry of 0.45 m and more, or four piers. %s has walls of %s, %.2f m. Let %s hold it up ("jobs": {"structure": "%s"}), or take only its openings and ornament' % (r.id, 'posts' if f == 'pavilion' else 'walls', b.id, b.id, h, t, r.id, r.id))
            if f not in ('house', 'keep'): raise MixError('mix: %s builds its %s round %s: a dome there is a building of its own. Make a site (lp build "site"), where each keeps its walls' % (b.id, self.use, {'court': 'an open court', 'nave': 'a long nave', 'temple': 'a ring of columns'}.get(f, 'its own roof')))
            if max(plan) / min(plan) > 1.4: raise MixError('mix: a dome stands over a square, and %s:%s is %.0f x %.0f m; take "size": [%.0f, %.0f], or a site' % (b.id, self.use, plan[0], plan[1], min(plan), min(plan)))
            self.form = 'domed'; q['joins'].append('dome: four piers, pendentives from the square to the ring, and a drum between the walls of %s and the dome of %s; walls 0.9 m and more to take the push' % (b.id, r.id)); return
        if f in ROUND: raise MixError('mix: %s has %s, and a roof of %s lies on straight walls: no joining piece makes one of them. Keep its own roof' % (b.id, ROUND[f], r.id))
        if f not in SWAPS: raise MixError('mix: the %s of %s is roof and wall in one (%s); it takes no roof of another style' % (self.use, b.id, f))
        if covers(b) == 'dome': raise MixError('mix: %s is a hall built to carry a dome; under a roof of %s its piers hold nothing' % (b.id, r.id))
        if h == 'timber' and top == 'flat': raise MixError('mix: the flat roof of %s weighs 300 kg a square metre and more, on a timber frame of %s; let %s hold it up' % (r.id, b.id, r.id))
        if h == 'cloth': raise MixError('mix: %s is a tent: nothing but cloth lies on it' % b.id)
        q['joins'].append('roof: a wall plate and tie beams under the %s roof of %s, on the %s of %s' % (top, r.id, 'posts' if f == 'pavilion' else 'walls', b.id))
        if WETNESS.get(c, 1) >= 2 and top == 'low' and c in ('cold_snow', 'mountain_snow'): q['notes'].append('roof: pitched steeper for snow')

    def _answer(self, who):
        """how each clash is settled"""
        a = {'climate': 'the building is made for the climate of %s' % who['structure'].id, 'held up by': 'one system: %s, %s' % (who['structure'].id, holds(who['structure'])), 'roof': 'one roof: %s' % who['roof'].id, 'arch': 'one arch: %s' % self.report['motif'], 'plan': 'the plan of %s' % who['structure'].id,
             'line': 'the lead wins: %s' % self.lead.id, 'ornament': 'plain outside, rich toward the middle and the top', 'open': 'as open as %s' % who['structure'].id, 'crest': 'one crest: %s' % who['ornament'].id, 'band': 'bands from %s only' % who['ornament'].id}
        for c in self.report['clash']: c['answer'] = a[c['axis']]


def plan(mix, folder='.', seed=0, use=None, owner=None): return Mix(mix, folder, seed, use, owner)


def text(r):
    """a report in lines for a person"""
    out = ['lead %s; seen: %s' % (r['lead'], ', '.join('%s %d%%' % (i, round(100 * x)) for i, x in r['share'].items())), 'jobs: ' + '; '.join('%s %s' % (j, ' and '.join('%s %d%%' % (i, round(100 * x)) if len(d) > 1 else i for i, x in d.items())) for j, d in r['who'].items()), 'shared: ' + ('; '.join(r['shared']) or 'nothing')]
    out += ['clash, %s: %s. %s' % (c['axis'], c['say'], c['answer']) for c in r['clash']] + ['join, ' + x for x in r['joins']] + ['parts of %s: %s' % (j, ', '.join('%s %s' % x for x in d.items())) for j, d in r['parts'].items()]
    out += ['one look: %s; accents %s; arch %s' % (r['palette'], ', '.join('%s %s' % x for x in r['accents'].items()) or 'none', r['motif'])] + ['note, ' + x for x in r['notes']] + ['precedent: ' + x for x in r['precedent']] + ['WARNING ' + x for x in r['warnings']]
    return out


def build(req, folder='.', owner=None):
    """a Kit for a request with "mix": .d the species, .mix the Mix"""
    M = Mix(req['mix'], folder, int(req.get('seed', 0)), req.get('build'), owner); R = dict(req); R.setdefault('palette', M.palette); R.setdefault('name', '%s %s %d' % (' and '.join(s.facts['name'].split()[0] for s in M.main), (req.get('build') or M.use).replace('_', ' '), R.get('seed', 0)))
    if M.form: R.setdefault('size', [min(B.plan_of(M.by['structure'], M.use)) + .5] * 2)
    K = B.make(R, M.by, folder); K.mix = M; K.notes += ['mix, ' + x for x in text(M.report)]; K.d['built'] = {k: v for k, v in req.items() if k != 'texts'}; K.d['built'].setdefault('build', M.use); K.d['built'].update(K.settings.mark()); K.d['built']['who'] = {j: p.id for j, p in M.by.items()}; return K


def save(req, name):
    """a mix as a style of its own: write it to <name>.arch.json and ask for {"style": "<name>.arch.json"}"""
    _read(req['mix'], '.'); return {k: v for k, v in {'arch_version': 1, 'name': name, 'about': 'A mix of styles made by lp build; a request that names this file as its style builds in it.', 'mix': req['mix'], 'palette': req.get('palette'), 'age': req.get('age')}.items() if v is not None}

"""A site, a composed place or one building set down on terrain: lp ter place. Standard library only.

place(what, ground, out, at, yaw) -> (descriptor, [notes])     the ground with everything of the scene on it, written to `out`; the scene and the ground stay as they are

One stand takes the ground: a level plot under all that is built, "<name>_plot". Every thing of the scene gets a stand of its own on it, "takes": false: the plot has levelled the ground already. So lp ter render
--with yes shows them, lp ter export lists them under "stands", and scatter keeps off the plot. A thing that lay on another (a plate on a table) keeps its height over the ground, in lift_m.
The plot needs one level of ground, whole tiles from cliffs and ramps, and no water: lp ter place refuses with the place that is wrong."""
import json, math, os

from lowpoly import fx, scenery, scn_scene, terrain

KEEP = ('seed', 'base', 'set', 'hide', 'state', 'scale', 'tint')                                          # a thing's words that a stand has too


def _box(M, cap=1.2):
    """[x0, z0, x1, z1] of what stands near the ground: eaves and branches take none"""
    P = [p for m, low in M for p in m['P'] if p[1] < low + cap]; return [min(p[0] for p in P), min(p[2] for p in P), max(p[0] for p in P), max(p[2] for p in P)]


def _from(path, folder):
    try: return os.path.relpath(path, folder).replace('\\', '/')
    except ValueError: return os.path.abspath(path).replace('\\', '/')


def moved(d, src, dst):
    """a ground's own files, named from another folder"""
    if os.path.abspath(src) == os.path.abspath(dst): return d
    go = lambda p: p if os.path.isabs(p) else _from(os.path.join(src, p), dst)
    if isinstance(d.get('library'), str): d['library'] = go(d['library'])
    for s in d.get('stands') or []:
        if s.get('species'): s['species'] = go(s['species'])
    for r in (d.get('scatter') or {}).values():
        if r.get('species'): r['species'] = [go(x) if isinstance(x, str) else [go(x[0])] + list(x[1:]) for x in r['species']]
    return d


def read(path):
    """a scene from a scene file, or from one species"""
    d = fx.load(path)
    if isinstance(d, dict) and 'things' in d: return d, os.path.splitext(os.path.basename(path))[0] if os.path.basename(path) != 'scene.json' else scenery.slug(d.get('name') or 'site')
    if isinstance(d, dict) and 'bases' in d: n = os.path.splitext(os.path.basename(path))[0]; return {'scene_version': 1, 'name': d.get('name') or n, 'things': [{'id': n, 'species': os.path.basename(path)}]}, n
    raise terrain.TerError('%s: a scene (lp build, lp compose scene) or a building is wanted' % path)


def room(W, plot, at):
    """the nearest place of the scene's own 0,0 where the plot lies on one level, dry and off the other stands, or None"""
    o = [W._stand(dict(plot, at=[0, 0]), ((i / 6 - 1) * plot['size_m'][0] / 2, (j / 6 - 1) * plot['size_m'][1] / 2)) for i in range(13) for j in range(13)]; off = plot['at'][0] - at[0], plot['at'][1] - at[1]
    C = sorted((math.dist((x, z), at), x, z) for x in range(int(W.x0), int(W.x0 + W.X) + 1, 2) for z in range(int(W.z0), int(W.z0 + W.Z) + 1, 2))
    for _, x, z in C:
        level = set()
        for p in o:
            q = x + off[0] + p[0], z + off[1] + p[1]
            if not W.has(*q) or W.stand_m(*q) <= 0: break
            level.add(W.level(int(q[0] // terrain.T), int(q[1] // terrain.T)))
            if None in level or len(level) > 1 or any(w.d(*q)[0] < 0 for w in W.waters): break
        else: return x, z


def place(what, ground, out, at=None, yaw=0.0, layer=None, margin=1.0):
    d = fx.load(ground)
    if not isinstance(d, dict) or 'ter_version' not in d: raise terrain.TerError('%s: no ground (lp ter schema)' % ground)
    if d.get('kind', 'patch') == 'kit': raise terrain.TerError('%s: a kit of pieces has no place to build on' % ground)
    s, name = read(what); home, there = os.path.dirname(os.path.abspath(what)), os.path.dirname(os.path.abspath(out)); d = moved(d, os.path.dirname(os.path.abspath(ground)), there); S = scn_scene.Scene(s, home)
    if not S.things: raise terrain.TerError('%s: nothing in it' % what)
    x0, z0, x1, z1 = _box([(z.mesh, max(0.0, z.pos[1])) for z in S.things]); r = (s.get('yard') or {}).get('rect')
    if r: x0, z0, x1, z1 = min(x0, r[0]), min(z0, r[1]), max(x1, r[0] + r[2]), max(z1, r[1] + r[3])
    o, size = d.get('origin_m') or [0, 0], d.get('size_m') or [48, 48]; at = list(at) if at else [o[0] + size[0] / 2, o[1] + size[1] / 2]; a = math.radians(yaw); c, n = math.cos(a), math.sin(a)
    go = lambda x, z: [round(at[0] + x * c + z * n, 4), round(at[1] - x * n + z * c, 4)]; ids = {x.get('id') for k in ('levels', 'ramps', 'paths', 'water', 'stands') for x in d.get(k) or []}
    def free(i):
        k = 2; b = i
        while b in ids: b = '%s.%d' % (i, k); k += 1
        ids.add(b); return b
    plot = {'id': free(name + '_plot'), 'at': go((x0 + x1) / 2, (z0 + z1) / 2), 'yaw_deg': round(yaw % 360, 3), 'size_m': [round(x1 - x0 + 2 * margin, 2), round(z1 - z0 + 2 * margin, 2)]}
    if layer: plot['layer'] = layer
    Y = [z.pos[1] for z in S.things]; up = min(Y) if min(Y) > .05 or max(Y) < -.05 else 0.0               # laid out on this very ground (space.ground): its level is in every height already
    L = [plot]; turn = scenery.axis_q((0.0, 1.0, 0.0), yaw)
    for z in S.things:
        t = {'id': free(z.id), 'at': go(z.pos[0], z.pos[2]), 'species': _from(os.path.join(home, z.t['species']), there), 'takes': False}
        if abs(z.pos[1] - up) > 1e-4: t['lift_m'] = round(z.pos[1] - up, 4)
        if z.t['q']: t['q'] = [round(v, 6) for v in fx.qmul(turn, z.q)]
        else: t['yaw_deg'] = round((z.t['yaw_deg'] + yaw) % 360, 3)
        t.update({k: z.t[k] for k in KEEP if z.t[k] != scn_scene.THING[k][1]}); L.append(t)
    d['stands'] = list(d.get('stands') or []) + L; e = terrain.validate(terrain.load_library(d, there))
    if e:
        text = 'it needs %.0f x %.0f m of level ground round [%g, %g], turned %g' % (plot['size_m'][0], plot['size_m'][1], plot['at'][0], plot['at'][1], yaw); d['stands'] = d['stands'][:-len(L)]
        if any('_plot' in x for x in e) and not terrain.validate(terrain.load_library(d, there)): q = room(terrain.World(terrain.resolve(terrain.load_library(d, there))), plot, at); text += '; there is room with --at %g,%g' % q if q else '; this ground has none so big and level: raise "size_m", or widen a level'
        raise terrain.TerError(e + [text])
    notes = ['all of it stood %.2f m up, as laid out on a raised ground: that is taken off, the plot has the height' % up] if up else []; W = terrain.World(terrain.resolve(terrain.load_library(d, there))); q = [W._stand(plot, (i * plot['size_m'][0] / 40, j * plot['size_m'][1] / 40)) for i in range(-20, 21) for j in range(-20, 21)]
    for p, way in W.paths:
        if any(way.near(*v)[0] < p['width_m'] / 2 for v in q): notes.append('path %r runs over the plot: it is drawn under what stands there' % p['id'])
    os.makedirs(there, exist_ok=True)
    with open(out, 'w', encoding='utf-8', newline='\n') as f: f.write(json.dumps(d, indent=1, ensure_ascii=False) + '\n')
    return d, plot, notes

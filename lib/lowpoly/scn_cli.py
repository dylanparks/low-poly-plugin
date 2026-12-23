"""lp scn: scenery (trees, bushes, grass, plants, mushrooms, rocks, crystals, logs, props) as data. Needs Pillow for all but validate and schema.

  lp scn validate <species.json>
      Can it be built? Every fault with its place; exit 1 on any.
  lp scn build <species.json> <out.gltf|.glb> [--seed n] [--lod 0..2] [--set name] [--posed yes] [--base name]
      One instance: one static mesh, one texture. --posed bakes its rolled scale, yaw and lean too (left to the engine otherwise).
  lp scn render <species.json> [--out dir] [--seeds 0,1,2,3,4,5] [--size 300] [--set name] [--yaw deg] [--pitch deg] [--posed yes] [--flip yes]
                [--base name] [--hide node,node] [--state node=value,node=open] [--tint slot=#rrggbb]
      sheet.png: the seeds from the game camera at one scale, then the first one turned round, from above and at eye level, with a 1.8 m figure;
      fade.png when it fades. --flip shades back faces as an engine's plain two-sided material would.
      A species with nodes is also shown without what hides, and with what moves at its far end. --hide leaves nodes out, --state moves them (degrees or metres), --tint
      recolours, all of it in every picture. A species with several bases and materials (a kit) shows each base once; --base keeps to one.
  lp scn grove <species.json[:share]> ... <out dir> [--count 24] [--seed n] [--gap m] [--set name] [--yaw deg] [--pitch deg] [--zoom 1]
      grove.png: many copies with their own yaw, scale and lean on plain ground. Repetition and tiling show here, not on the sheet.
  lp scn scene <scene.json> [--out dir] [--size 640] [--yaw deg] [--pitch deg] [--zoom 1.7] [--figure no] [--at x,z [--wide 8]]
      Several species set down by hand on one floor, things on things (lowpoly/scn_scene.py): scene.png, from the game camera on four sides, closer and at eye level, and
      places.json, where each one stands, for an engine. --at: only close.png, so many metres wide round that place.
  lp scn metrics <species.json | model.gltf> [--out file.json] [--seeds 12] [--set name]
      Budget, cards, size, outline, gaps, texel density, palette, alpha, difference between seeds (lowpoly/scn_metrics.py says what each is).
  lp scn check <species.json | model.gltf> [--out dir] [--seeds 12] [--set name] [--spec spec.json]
      The numbers judged against its kind's, style's and biome's ranges (profiles/scn) and targets.json's scn.* checks, and every part of 40
      seeds tested for floating; report.json and report.md in --out (default <species>_report beside it); exit 1 on a "fail". A model's kind and
      style come from its extras or from --spec {"body_plan": "scenery", "kind": "tree", "style": "rich"}.
  lp scn export <species.json> <folder> [--variants n] [--seeds 3,8,21] [--glb yes]
      For an engine: <name>_v00.gltf ... (merged, unposed), their _lod1 and _lod2 where groups have lod_drop, <name>.png and one picture per texture
      set, <name>.trunk.gltf and <name>.parts.gltf (the authoring form: bases with their sockets as empty nodes, parts), <name>.scn.json (the
      sidecar: every range an assembler needs) and golden.json (known answers to test a port of the contract in lowpoly/scenery.py).
      A species with "materials", "nodes" or "after" comes as one file an instance with named nodes: body, hide.<n>, move.<n> (its pivot on the hinge, closed), node.<n>,
      socket.<group>.NN and what its shapes mark (collide.box.NN, collide.mesh.NN, walk.NN); its pictures once in materials/, shared by every species of one library, with <material>_tint.png for what
      may be recoloured; no trunk, parts or golden.json. One file if nothing is rolled; a kit gives one a base, and so does any species with --bases yes.
  lp scn materials <out> [--of species.json | library.mat.json] [--set name] [--check yes]
      Pictures that repeat: every motif as it comes, or the materials of one file, each as <out>/<name>.png, and materials.png: one and three by three of each, at one scale. --check
      yes measures them against what their motif asks for; exit 1 on a miss.
  lp scn vary <species.json> [--count 12] [--from 0] [--tries 48] [--out dir] [--keep 7,31,44]
      Seeded shapes: numbers that also change the trunk or the rock itself, inside the species' "vary" ranges ("auto" without one). Tries --tries numbers
      from --from on, drops what fails lp scn check or looks like another, and keeps the --count most different: varieties.png with their numbers,
      scenery.html to turn them round, varieties.json. Fewer are kept when the ranges don't hold that many, and it says so. --keep draws just the numbers given,
      writes "varieties" into the species file and stops; lp scn export then bakes those. The same numbers always give the same shapes.
  lp scn view <species.json | export folder | folder | pattern ...> <out dir> [--title text]
      scenery.html: one self-contained page that grows the pieces live, any seed, alone or as a grove, parts on and off, sockets, wind, and the figure
      walking behind while the piece fades (tools/scn_view.py). Buildings, furniture, kits, scenes and ground go to sets.html beside it: hide a roof or a storey, open doors, tint,
      colliders and walk surfaces, the ground as an engine blends it.
  lp scn kit make <stone-interior|timber-house> <kit.json>      lp scn kit layout <kit.json> <layout | layout.json> <out dir> [--picture no] [--storey n]      lp scn kit prove <kit.json>
      Pieces on a 4 m grid that meet exactly, and text plans that become rooms and houses (lowpoly/kit.py has the format). prove: every join, every room walked.
  lp scn bundle <scene.json | ground.ter.json | species.json> <out dir> [--each no]
      Everything of a scene in one folder with a .bundle.json, for an importer (export-files.md has the format, engines/ what is ready).
  lp scn schema
      Every key of the descriptor, its type, default and meaning, as Markdown.
  lp scn-textures <out> [--check]
      Every texture motif as <out>/<id>.png. --check measures the files in <out> (writing only what is missing); exit 1 on a miss."""
import json, math, os, re, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
if sys.path and os.path.abspath(sys.path[0] or '.') == HERE: sys.path[0] = os.path.dirname(HERE)      # run as a script: its folder must not shadow packages
else: sys.path.insert(0, os.path.dirname(HERE))
from lowpoly import fx, gltf_io, scenery, scn_materials, settings  # noqa: E402
from lowpoly.cli import UsageError, judge, to_md  # noqa: E402
from lowpoly.fx_cli import _plain, _write  # noqa: E402

OPTIONS = {'validate': (), 'schema': (), 'build': ('seed', 'lod', 'set', 'posed', 'base'), 'render': ('out', 'seeds', 'size', 'set', 'yaw', 'pitch', 'posed', 'flip', 'base', 'hide', 'state', 'tint'), 'materials': ('of', 'set', 'check'),
           'scene': ('out', 'size', 'yaw', 'pitch', 'zoom', 'figure', 'at', 'wide'), 'grove': ('count', 'seed', 'gap', 'set', 'yaw', 'pitch', 'zoom'), 'metrics': ('out', 'seeds', 'set'), 'check': ('out', 'seeds', 'set', 'spec'), 'export': ('variants', 'seeds', 'glb', 'bases'), 'view': ('title',), 'kit': ('seed', 'name', 'picture', 'storey', 'size', 'yaw', 'pitch', 'zoom'), 'bundle': ('each',), 'vary': ('count', 'from', 'tries', 'out', 'keep')}
ARGS = {'validate': 1, 'schema': 0, 'build': 2, 'render': 1, 'materials': 1, 'grove': 2, 'scene': 1, 'metrics': 1, 'check': 1, 'export': 2, 'view': 2, 'vary': 1, 'bundle': 2, 'kit': 3}
GOLDEN_SEEDS = (0, 1, 7, 2026, 4294967295)


def usage(cmd=None):
    L = __doc__.splitlines(); head = [i for i, l in enumerate(L) if re.match(r' {0,2}lp scn\S* ', l + ' ') and i]
    k = next((i for i in head if cmd and (L[i].strip() + ' ').startswith('lp %s ' % cmd)), None)
    return __doc__ if k is None else '\n'.join(L[k:next((i for i in head if i > k), len(L))])


def material(d, png):
    tx = d['textures']; m = {'name': scenery.slug(d['name']), 'png': png, 'doubleSided': any(r['cut'] for r in tx['regions'].values())}
    if tx['surface'] == 'mask': m.update(alphaMode='MASK', alphaCutoff=tx['cutoff'])
    elif tx['surface'] == 'blend': m['alphaMode'] = 'BLEND'
    return m


def _prim(m): return {'P': m['P'], 'N': m['N'], 'UV': m['UV'], 'C': m.get('C'), 'T': m['T'], 'material': 0}


def scene(inst, png, posed=False):
    """an instance as gltf_io.write_scene takes it. Its extras say what it is, what it does near the camera and in the wind"""
    d = inst.sp.d; m = inst.posed() if posed else inst.mesh(); n = scenery.slug(d['name'])
    e = {'name': d['name'], 'kind': d['kind'], 'style': d['style'], 'seed': inst.seed, 'lod': inst.lod, 'base': inst.base, 'triangles': len(m['T']), 'camera': d['camera'], 'detail_min': d['detail_min'], 'sway': d['sway'], 'flags': d['flags']}
    return {'name': n, 'extras': {'lowpoly': {'scenery': e}}, 'nodes': [{'name': n, 'parent': None, 't': (0, 0, 0), 'r': (0, 0, 0, 1), 's': (1, 1, 1), 'mesh': 0}], 'meshes': [{'name': n, 'prims': [_prim(m)]}], 'materials': [material(d, png)]}


def pictures(sp, folder, src, set=None, used=None):
    """a species with materials: writes its pictures once under materials/ in the folder. {material's name, '' the atlas: as gltf_io takes it}. A picture that a texture set leaves alone keeps its plain name.
    used: only these"""
    d = sp.d; out = {}; lib = d['library'] or {}
    for n in sp.mats if used is None else used:
        if not n: p = _png(sp, folder, src, set if set in d['textures']['sets'] else None); out[n] = dict(material(d, p), uri=os.path.basename(p)); continue
        os.makedirs(os.path.join(folder, 'materials'), exist_ok=True); m, _, shared = scn_materials.material(d, n, set); Q = scn_materials.picture(d, n, set, src); own = ''
        if set:
            P = scn_materials.picture(d, n, None, src); same = lambda a, b: a is b or bool(a and b) and a.tobytes() == b.tobytes()
            if not (same(P.image, Q.image) and same(P.mask, Q.mask) and P.tints == Q.tints): own = '_' + scenery.slug(set)
            elif n in (lib.get('materials') or ()): shared = True
        name = '%s.%s' % (scenery.slug(lib['name'] if shared else d['name']), scenery.slug(n)); files = {}
        for tail, im in (('', Q.image if m['alpha'] != 'opaque' else Q.image.convert('RGB')), ('_tint', Q.mask), ('_height', Q.height)):
            if im is not None: files[tail] = 'materials/%s%s%s.png' % (name, own, tail); im.save(os.path.join(folder, files[tail]), optimize=True)
        k = {'name': name, 'png': os.path.join(folder, files['']), 'uri': files[''], 'doubleSided': m['two_sided'], 'pbrMetallicRoughness': {'metallicFactor': 0, 'roughnessFactor': m['roughness']},
             'extras': {'lowpoly': {'tile_m': m['tile_m'], 'repeat': 'u' if m['bands'] else 'uv', 'tints': {s: dict(t, about=m['tint'].get(s, {}).get('about', '')) for s, t in Q.tints.items()}, 'tint_mask': files.get('_tint'), 'height': files.get('_height')}}}
        if m['alpha'] == 'mask': k.update(alphaMode='MASK', alphaCutoff=m['cutoff'])
        elif m['alpha'] == 'blend': k['alphaMode'] = 'BLEND'
        out[n] = k
    return out


class Pictures(dict):
    """a species' pictures, each written when a file first needs it: of a library's twenty materials only those in use"""
    def __init__(self, sp, folder, src, set=None): self.of = sp, folder, src, set
    def __missing__(self, n): self.update(pictures(*self.of, used=[n])); return self[n]


def node_name(x): return x.name if x.name == 'body' else ('move.' if x.move else 'hide.' if x.hide else 'node.') + x.name


def _nodes(inst):
    return [{'name': x.name, 'node': node_name(x), 'of': x.key, 'parent': None if x.parent is None else inst.nodes[x.parent].name, 'hide': x.hide, 'shown': x.shown, 'move': x.move, 'pivot': x.pivot, 'axis': x.axis if x.move else None,
             'range': [v * (x.reach if x.move == 'slide' else 1) for v in x.range] if x.move else None, 'state': x.state * (x.reach if x.move == 'slide' else 1), 'motion': (inst.sp.d['nodes'].get(x.key) or {}).get('motion') or {}} for x in inst.nodes]


def _marks(inst, own=None):
    """the marks a shape made, and what stops a person where none does (obj_collide.py)"""
    from lowpoly import obj_collide
    if not hasattr(inst, '_stops'): inst._stops = obj_collide.stops(inst)
    return list(inst.marks() if own is None else own) + inst._stops


def scene_rich(inst, pics, posed=False):
    """an instance with materials or nodes (contract 9 of scenery.py) as gltf_io.write_scene takes it: the name > body, hide.*, move.*, node.*, one primitive a material; sockets and marks as
    empty nodes on what carries them. A moving node's origin is its pivot, and it stands at its default state"""
    d = inst.sp.d; m = inst.whole(); n = scenery.slug(d['name']); q, s, drop = inst.matrix() if posed else (scenery.QID, (1, 1, 1), 0.0)
    e = {'name': d['name'], 'kind': d['kind'], 'class': d['bases'][inst.base]['class'] or d['class'], 'style': d['style'], 'seed': inst.seed, 'lod': inst.lod, 'base': inst.base, 'triangles': len(m['T']), 'camera': d['camera'], 'detail_min': d['detail_min'], 'sway': d['sway'], 'flags': d['flags'], **scenery.fields(d)}
    used = sorted(set(m['M'])) or [0]; at = {a: i for i, a in enumerate(used)}; G = {}
    for k, a, x in scenery.groups_of(m): G.setdefault(k, []).append((a, x))
    S = {'name': n, 'extras': {'lowpoly': {'scenery': _plain(e)}}, 'nodes': [{'name': n, 'parent': None, 't': (0, -drop, 0), 'r': q, 's': s, 'mesh': None}], 'meshes': [], 'materials': [pics[inst.sp.mats[a]] for a in used]}; N = _nodes(inst)
    for i, x in enumerate(inst.nodes):
        up = inst.nodes[x.parent].pivot if x.parent is not None else (0.0, 0.0, 0.0); r, t = x.turned(x.state); node = {'name': node_name(x), 'parent': 0 if x.parent is None else 1 + x.parent, 't': fx._add(fx._sub(x.pivot, up), t), 'r': r, 's': (1, 1, 1), 'mesh': None}
        if i: node['extras'] = {k: _plain(v) for k, v in N[i].items() if k not in ('name', 'node', 'parent', 'pivot') and v not in (None, {})}
        if i in G: node['mesh'] = len(S['meshes']); S['meshes'].append({'name': node['name'], 'prims': [dict(_prim(dict(g, P=[fx._sub(p, x.pivot) for p in g['P']])), material=at[a]) for a, g in G[i]]})
        S['nodes'].append(node)
    B = inst.sp.bases[inst.base]; own = lambda key, nodes, host: nodes.get(key, host) if key else host; E = [(s.name, s.pos, s.q, own(s.node, inst._own, 0), dict({'group': s.group, 'index': s.index, 't': s.t, 'scale': s.scale, 'ground': s.ground}, **s.extras)) for s in B.sockets]
    E += [(k['name'], k['at'], k['q'], own(k['node'], inst._own, 0), dict(k['extras'], size=k['size'])) for k in _marks(inst)]; count = {}
    for p in inst.placements:                                    # what a part's shapes mark goes along with each copy
        for k in inst.sp.parts[p.part].marks: f = -1.0 if p.mirror else 1.0; a = k['q']; E.append((k['name'], fx._add(p.pos, fx.qrot(p.q, (k['at'][0] * p.s * f, k['at'][1] * p.s, k['at'][2] * p.s))), fx.qmul(p.q, (a[0], -a[1], -a[2], a[3]) if p.mirror else a), own(k['node'], p.nodes, p.node), dict(k['extras'], size=[v * p.s for v in k['size']])))
    marks = {k['name'] for k in _marks(inst)} | {k['name'] for b in inst.sp.parts.values() for k in b.marks}
    for name, pos, r, k, more in E:
        if name in marks: count[name] = count.get(name, -1) + 1; name = '%s.%02d' % (name, count[name])
        S['nodes'].append({'name': name, 'parent': 1 + k, 't': fx._sub(pos, inst.nodes[k].pivot), 'r': r, 's': (1, 1, 1), 'mesh': None, 'extras': _plain(more)})
    return S


def authoring(sp, built, prefix, png):
    """the bases or the parts as named nodes side by side at the origin, their sockets as empty children"""
    S = {'name': scenery.slug(sp.d['name']), 'extras': {'lowpoly': {'scenery': {'name': sp.d['name'], 'form': prefix}}}, 'nodes': [], 'meshes': [], 'materials': [material(sp.d, png)]}
    for n, b in built.items():
        k = len(S['nodes']); node = {'name': '%s.%s' % (prefix, n), 'parent': None, 't': (0, 0, 0), 'r': (0, 0, 0, 1), 's': (1, 1, 1), 'mesh': None, 'extras': {'cut_v': b.cut_v, 'cut_t': b.cut_t, 'up': b.up}}
        if b.mesh.P: node['mesh'] = len(S['meshes']); S['meshes'].append({'name': node['name'], 'prims': [_prim(dict(P=b.mesh.P, N=b.mesh.N, UV=b.mesh.UV, T=b.mesh.T))]})
        S['nodes'].append(node)
        for s in b.sockets: S['nodes'].append({'name': s.name, 'parent': k, 't': s.pos, 'r': s.q, 's': (1, 1, 1), 'mesh': None, 'extras': {'group': s.group, 'index': s.index, 't': s.t, 'scale': s.scale, 'ground': s.ground}})
    return S


def _socks(b): return [_plain({'name': s.name, 'group': s.group, 'index': s.index, 'pos': s.pos, 'q': s.q, 't': s.t, 'scale': s.scale, 'ground': s.ground, 'radius_m': s.radius}) for s in b.sockets]


def sidecar(sp, files, variants):
    d = sp.d; tx = d['textures']; keep = lambda b: _plain({'cut_v': b.cut_v, 'cut_t': b.cut_t, 'corners': len(b.mesh.P), 'triangles': len(b.mesh.T), 'up': b.up, 'foot_m': b.foot, 'sockets': _socks(b)})
    return {'format': 'lowpoly-scenery', 'version': 1, 'about': 'docstring of lowpoly/scenery.py: the assembly contract these numbers feed. Metres, degrees, right-handed, Y up, quaternions x y z w.',
            'name': d['name'], 'slug': scenery.slug(d['name']), 'kind': d['kind'], 'style': d['style'], 'biome': d['biome'], 'files': files,
            'texture': {'size': tx['size'], 'surface': tx['surface'], 'cutoff': tx['cutoff'], 'two_sided': material(d, None)['doubleSided'], 'keep_normal_on_back_faces': True, 'mipmaps_keep_coverage': tx['surface'] == 'mask', 'wrap': 'repeat'},
            'bases': [dict({'id': n, 'node': 'base.' + n, 'weight': d['bases'][n]['weight']}, **keep(b)) for n, b in sp.bases.items()], 'parts': [dict({'id': n, 'node': 'part.' + n}, **keep(b)) for n, b in sp.parts.items()],
            'groups': [dict({'name': g, 'stream': scenery.stream(g)}, **G) for g, G in sp.groups], 'instance': d['instance'], 'camera': d['camera'], 'detail_min': d['detail_min'], 'sway': d['sway'], 'ground_shade': d['ground_shade'], 'variants': variants}


def sidecar_rich(sp, files, variants, pics):
    """what an engine needs beside the files: materials with their tints, and for each base its nodes, sockets and marks"""
    d = sp.d; bases = []
    for n, b in sp.bases.items():
        i = scenery.assemble(sp, variants[0]['seed'] if variants else 0, base=n); lo, hi = b.mesh.P and i.whole()['P'] and [[f(p[j] for p in i.whole()['P']) for j in range(3)] for f in (min, max)] or ([0] * 3, [0] * 3)
        bases.append({'id': n, 'class': d['bases'][n]['class'] or d['class'], 'weight': d['bases'][n]['weight'], 'box': [lo, hi], 'nodes': _nodes(i), 'sockets': [dict(x, node=s.node, extras=s.extras) for x, s in zip(_socks(b), b.sockets)], 'marks': _marks(i, i.marks())})
    return _plain({'format': 'lowpoly-scenery', 'version': 2, 'about': 'docstrings of lowpoly/scenery.py (contract 9) and lowpoly/scn_materials.py (tints). Metres, degrees, right-handed, Y up, quaternions x y z w. Every variant is a finished file.',
                   'name': d['name'], 'slug': scenery.slug(d['name']), 'kind': d['kind'], 'class': d['class'], 'style': d['style'], 'biome': d['biome'], 'files': files, 'materials': {n or 'atlas': dict({'name': p['name'], 'file': p['uri'], 'alpha': p.get('alphaMode', 'OPAQUE').lower(), 'cutoff': p.get('alphaCutoff'), 'two_sided': p['doubleSided'], 'roughness': (p.get('pbrMetallicRoughness') or {}).get('roughnessFactor', 1)}, **(p.get('extras') or {}).get('lowpoly', {})) for n, p in pics.items()},
                   'tints': scn_materials.slots(d), 'bases': bases, 'instance': d['instance'], 'camera': d['camera'], 'detail_min': d['detail_min'], 'sway': d['sway'], 'variants': variants, **_ways(scenery.fields(d), variants)})


def _ways(f, variants):
    """the fields, their stairs climbable only where no variant has lost them; a ruin's variant tells which in its own broken_ways"""
    gone = {n for v in variants for n in v.get('broken_ways') or ()}; return dict(f, stairs={n: dict(w, climbable=w['climbable'] and n not in gone) for n, w in f['stairs'].items()}) if gone else f


def golden(sp, seeds=GOLDEN_SEEDS):
    out = []
    for s in seeds:
        i = scenery.assemble(sp, s); m = i.mesh(); p = i.posed(mesh=m); box = lambda P: _plain([[min(q[k] for q in P) for k in range(3)], [max(q[k] for q in P) for k in range(3)]])
        out.append({'seed': i.seed, 'base': i.base, 'light_deg': _plain(i.light), 'tint': _plain(i.tint), 'pose': _plain(i.pose), 'corners': len(m['P']), 'triangles': len(m['T']), 'box': box(m['P']), 'posed_box': box(p['P']), 'normal_sum': _plain([sum(n[k] for n in m['N']) for k in range(3)]),
                    'placements': [_plain({'group': q.group, 'k': q.k, 'i': q.i, 'socket': q.socket, 'parent': None if q.parent is None else i.placements.index(q.parent), 'part': q.part, 'pos': q.pos, 'q': q.q, 'scale': q.s, 'mirror': q.mirror}) for q in i.placements]})
    return {'about': 'assemble(species, seed) for each seed, to about 1e-4. A quaternion and its negative are the same turn', 'stream': {g: scenery.stream(g) for g, _ in sp.groups}, 'rnd': [[a, fx.hash32(*a), _plain(fx.rnd(*a))] for a in ((0, 0, 0, 0), (1, 2, 3, 4), (4294967295, 31, 100000, 42))], 'instances': out}


def _png(sp, folder, src, set=None):
    from lowpoly import scn_textures
    os.makedirs(folder, exist_ok=True); p = os.path.join(folder, scenery.slug(sp.d['name']) + ('_' + scenery.slug(set) if set else '') + '.png'); im = scn_textures.atlas(sp.d, set, src)
    if sp.d['textures']['surface'] == 'opaque': im = im.convert('RGB')
    im.save(p, optimize=True); return p


def _export_rich(sp, folder, src, variants, seeds, ext, each):
    from lowpoly import scn_vary
    d = sp.d; n = scenery.slug(d['name']); pics = Pictures(sp, folder, src); made = []; V = []; sets = {}; drops = [g['lod_drop'] for g in d['groups'].values()]; each = d['kind'] == 'kit' if each is None else each; rolled = bool(d['groups']) or any(s['rolls'] for _, s in scenery._steps(d['after'])) or len(sp.bases) > 1 and not each
    kept = d['varieties'] if seeds is None and variants is None else None; S = list(kept or (seeds if seeds is not None else range((1 if each else d['variants']) if variants is None else variants) if rolled else (0,)))
    for b in (sp.bases if each else (None,)):
        seen = set()
        for k, s in enumerate(S):
            own = scenery.Species(scn_vary.variety(sp.src, s)) if kept else sp; row = {'seed': s, 'files': [], 'triangles': []}; stem = n + ('_' + scenery.slug(b) if b else '') + ('_v%02d' % k if len(S) > 1 or rolled and not each else '')
            if kept: row['variety'] = s
            elif seeds is None and variants is None and len(S) > 1:              # a seed that rolls nothing new is no file of its own
                x = scenery.assemble(own, s, 0, b); same = repr((x.base, sorted(x.whole().items(), key=lambda q: q[0]), x.marks()))
                if same in seen: continue
                seen.add(same)
            for lod in range(3):
                if lod and not any(x >= 3 - lod > 0 for x in drops if x): continue
                i = scenery.assemble(own, s, lod, b); t = len(i.whole()['T'])
                if lod and t >= row['triangles'][-1]: continue
                p = os.path.join(folder, stem + ('_lod%d' % lod if lod else '') + ext); gltf_io.write_scene(scene_rich(i, pics), p); made.append(p); row['base'] = i.base; row['files'].append(os.path.basename(p)); row['triangles'].append(t)
            if getattr(i, 'ruin', None) and d.get('stairs'): from lowpoly import ruin; row['broken_ways'] = ruin.broken_ways(i)          # ways up that have fallen in this one
            V.append(row)
    for s in scn_materials.sets(d): sets[s] = {k or 'atlas': p['uri'] for k, p in pictures(sp, folder, src, s, list(pics)).items() if p['uri'] != pics[k]['uri']}
    p = os.path.join(folder, n + '.scn.json'); _write(p, json.dumps(sidecar_rich(sp, {'sets': sets}, V, pics), indent=1)); return made + [os.path.join(folder, *u.split('/')) for u in sorted({x['uri'] for x in pics.values()} | {u for x in sets.values() for u in x.values()})] + [p]


def samples(out, of=None, set=None, judge_it=False):
    """(files, rows of measures, faults): pictures that repeat, each by itself and as a sheet at one scale"""
    from PIL import Image
    from lowpoly import scn_metrics, scn_registry, scn_render, scn_textures
    os.makedirs(out, exist_ok=True); folder = None
    if of:
        x = scenery.load(of); folder = os.path.dirname(os.path.abspath(of))
        if isinstance(x, dict) and 'mat_version' in x: x = scn_materials.load_library({'scn_version': 1, 'name': x.get('name'), 'library': os.path.basename(of)}, folder)
        bad = scn_materials.faults(x) if isinstance(x, dict) else ['not a species or a library']
        if bad: raise scenery.ScnError(bad)
        if not x.get('materials'): raise scenery.ScnError('%s has no materials' % of)
    else: scn_registry.load('materials'); x = {'materials': {n: {'motif': n} for n in scn_registry.MOTIFS}}
    d, _ = scenery.resolve(dict({'scn_version': 1, 'name': 'samples', 'kind': 'building', 'bases': {}}, **{k: x[k] for k in ('library', 'textures', 'style', 'biome') if x.get(k)}, materials=x['materials']), check=False); made, rows, cells = [], [], []
    for n, m in d['materials'].items():
        Q = scn_materials.picture(d, n, set, folder); p = os.path.join(out, scenery.slug(n) + '.png'); Q.image.save(p, optimize=True); made.append(p); m, _, _ = scn_materials.material(d, n, set); M = scn_materials.motif_of(m['motif']) if m['motif'] else None; H = m['tile_m'] * m['size'][1] / m['size'][0]
        if judge_it:
            t = scn_textures.measure(Q.image)
            if t['seam_u'] is None and not (M or {}).get('cut'): t.update({k: v for k, v in scn_textures.measure(Q.image.convert('RGB')).items() if k.startswith('seam')})           # glass one sees through is no cut-out: its border can show too
            for k, (lo, hi) in (dict(M['target']) if M and M['target'] else {'seam_u': (0, 1.3), **({} if m['bands'] else {'seam_v': (0, 1.3)})}).items(): rows.append([n, k, t[k], lo, hi, t[k] is not None and lo <= t[k] <= hi])
        one = Q.image.convert('RGBA'); big = Image.new('RGBA', (one.width * 3, one.height * 3)); [big.paste(one, (a * one.width, b * one.height)) for a in range(3) for b in range(3)]
        for im, what in ((one, '%s: %d x %d px, %g x %g m' % (n[:18], *one.size, m['tile_m'], H)), (big, '3 x 3: %g x %g m' % (3 * m['tile_m'], 3 * H))):
            c = Image.new('RGB', (384, 384), (96, 96, 96)); k = min(384 / im.width, 366 / im.height); im = im.resize((max(1, int(im.width * k)), max(1, int(im.height * k))), Image.BILINEAR if k < 1 else Image.NEAREST); c.paste(im, (0, 18), im); cells.append(scn_render._label(c, what))
    p = os.path.join(out, 'materials.png'); scn_render._grid(cells, 4).save(p); return made + [p], rows, ['%s was left out: %s' % b for b in scn_registry.BROKEN.items()]


def export(path, folder, variants=None, seeds=None, glb=False, each=None):
    """each: a file for every base (default: of a kit)"""
    sp = scenery.Species(scenery.load(path))
    if sp.rich: return _export_rich(sp, folder, os.path.dirname(os.path.abspath(path)), variants, seeds, '.glb' if glb else '.gltf', each)
    if each: raise UsageError('--bases: for a species with materials; lp scn export writes the bases of %s in one .trunk.gltf' % path)
    d = sp.d; src = os.path.dirname(os.path.abspath(path)); n = scenery.slug(d['name']); png = _png(sp, folder, src); made = [png]; V = []; ext = '.glb' if glb else '.gltf'
    sets = {s: os.path.basename(_png(sp, folder, src, s)) for s in d['textures']['sets']}; made += [os.path.join(folder, f) for f in sets.values()]; drops = [g['lod_drop'] for g in d['groups'].values()]
    from lowpoly import scn_vary
    kept = d['varieties'] if seeds is None and variants is None else None                # the varieties somebody picked; asked for by seed or number: the shapes as drawn
    for k, s in enumerate(kept or (seeds if seeds is not None else range(d['variants'] if variants is None else variants))):
        row = {'seed': s, 'files': [], 'triangles': []}; own = scenery.Species(scn_vary.variety(sp.src, s)) if kept else sp
        if kept: row['variety'] = s
        for lod in range(3):
            if lod and not any(x >= 3 - lod > 0 for x in drops if x): continue
            i = scenery.assemble(own, s, lod); S = scene(i, png); t = len(S['meshes'][0]['prims'][0]['T'])
            if lod and t >= row['triangles'][-1]: continue
            p = os.path.join(folder, '%s_v%02d%s%s' % (n, k, '_lod%d' % lod if lod else '', ext)); gltf_io.write_scene(S, p); made.append(p); row['base'] = i.base; row['files'].append(os.path.basename(p)); row['triangles'].append(t)
        V.append(row)
    files = {'texture': os.path.basename(png), 'sets': sets, 'trunk': n + '.trunk.gltf', 'parts': n + '.parts.gltf' if sp.parts else None, 'golden': 'golden.json'}
    for key, built, pre in (('trunk', sp.bases, 'base'), ('parts', sp.parts, 'part')):
        if files[key]: p = os.path.join(folder, files[key]); gltf_io.write_scene(authoring(sp, built, pre, png), p); made.append(p)
    for name, x in ((n + '.scn.json', sidecar(sp, files, V)), ('golden.json', golden(sp))): p = os.path.join(folder, name); _write(p, json.dumps(x, indent=1)); made.append(p)
    return made


def verdict(M):
    """the scn.* measures judged against targets.json: one row a check"""
    targets = fx.load(os.path.join(HERE, 'targets.json')); out = []
    from lowpoly import scn_registry
    rows = [c for c in targets['checks'] if c['stage'] == 'scn']; have = {c['id'] for c in rows}
    for c in rows + [x['row'] for n, x in scn_registry.CHECKS.items() if n not in have]:
        v = M.get(c['measure'])
        if c['measure'] == 'scn.materials' and M.get('scn.kind'): c = dict(c, max=targets['scn_materials']['limits'].get(M['scn.kind'], 1))          # by its kind
        if v is None: out.append(dict(id=c['id'], stage='scn', status='n/a', value=None, note='nothing here to measure', ref=c.get('ref', ''))); continue
        lo, hi, status, why = judge(c, v, targets, {}); out.append(dict(id=c['id'], stage='scn', measure=c['measure'], value=v, min=lo, max=hi, level=c['level'], status=status, note=why or c.get('note', ''), ref=c.get('ref', '')))
    return out


def check(path, out=None, n=12, set=None, spec=None):
    """(report in lp check's form, its folder)"""
    from lowpoly import scn_metrics
    tag = os.path.splitext(os.path.basename(path))[0]; out = out or os.path.join(os.path.dirname(os.path.abspath(path)), tag + '_report'); os.makedirs(out, exist_ok=True); t0 = time.time(); full = {}; sp = None
    if path.lower().endswith(('.gltf', '.glb')): M, notes, full = scn_metrics.gather(path, spec=spec)
    else:
        sp = scenery.load(path); errs = scenery.validate(sp); M, notes = {'scn.errors': len(errs)}, list(errs)
        if not errs: M, notes, full = scn_metrics.gather(path, n, set, folder=os.path.dirname(os.path.abspath(path)))
        elif not isinstance(sp, dict): sp = {}
    results = verdict(M)
    counts = {k: sum(1 for r in results if r['status'] == k) for k in ('pass', 'fail', 'warn', 'skip', 'n/a')}
    r = dict(model=os.path.abspath(path), name=(sp or {}).get('name') or tag, spec={k: full.get(k) or (sp or {}).get(k) for k in ('kind', 'style')}, stages=['scn'], counts=counts, passed=not counts['fail'], seconds=round(time.time() - t0, 1), measures=M, results=results, notes=notes, metrics=full)
    _write(os.path.join(out, 'report.json'), json.dumps(r, indent=1)); _write(os.path.join(out, 'report.md'), to_md(r)); return r, out


def main(argv):
    for f in (sys.stdout, sys.stderr):
        try: f.reconfigure(encoding='utf-8')
        except Exception: pass
    try: return run(argv)
    except (UsageError, fx.FxError) as e:
        for line in getattr(e, 'errors', [str(e)]): sys.stderr.write('lp scn: %s\n' % line)
        return 2


def run(argv):
    if argv[:1] == ['scn-textures']:
        rest = argv[1:]
        if '-h' in rest or '--help' in rest: print(usage('scn-textures')); return 0
        judge_it = '--check' in rest; rest = [a for a in rest if a != '--check']
        if len(rest) != 1 or rest[0].startswith('-'): raise UsageError('lp scn-textures takes one folder, and --check')
        from lowpoly import scn_textures
        for p in scn_textures.write_samples(rest[0], judge_it): print('wrote', p)
        if not judge_it: return 0
        rows = scn_textures.check(rest[0]); print('| motif | measure | target | ours | |\n|---|---|---|---|---|')
        for i, k, x, lo, hi, ok in rows: print('| %s | %s | %s to %s | %s | %s |' % (i, k, lo, hi, x, 'ok' if ok else 'MISS'))
        bad = sum(not r[5] for r in rows); print('\n%d motifs, %d measures, %d missed' % (len(scn_textures.MOTIFS), len(rows), bad)); return 1 if bad else 0
    if not argv or argv[0] in ('-h', '--help', 'help'): print(__doc__); return 0
    cmd, rest = argv[0], argv[1:]
    if cmd not in ARGS: raise UsageError('unknown command %r (%s)' % (cmd, ', '.join(ARGS)))
    if '-h' in rest or '--help' in rest: print(usage('scn ' + cmd)); return 0
    if cmd == 'kit': from lowpoly import kit; return kit.main(rest)
    if cmd == 'bundle': from lowpoly.tools import scn_bundle; return scn_bundle.main(rest)
    o, pos, i = {}, [], 0
    while i < len(rest):
        if rest[i].startswith('--'):
            n, eq, val = rest[i][2:].partition('=')
            if n not in OPTIONS[cmd]: raise UsageError('lp scn %s does not take --%s' % (cmd, n))
            if not eq:
                if i + 1 >= len(rest) or rest[i + 1].startswith('--'): raise UsageError('--%s needs a value' % n)
                i += 1; val = rest[i]
            o[n] = val; i += 1
        else: pos.append(rest[i]); i += 1
    if len(pos) != ARGS[cmd] and not (cmd in ('grove', 'view') and len(pos) > 2): raise UsageError('lp scn %s takes %d argument%s, got %d' % (cmd, ARGS[cmd], '' if ARGS[cmd] == 1 else 's', len(pos)))
    if cmd == 'view':
        from lowpoly.tools import scn_view
        print('wrote', scn_view.build(pos[:-1], pos[-1], o.get('title', 'Scenery'))); return 0
    def num(k, d, cast=float, lo=None, hi=None):
        if k not in o: return d
        try:
            v = cast(o[k])
            if math.isfinite(v) and (lo is None or v >= lo) and (hi is None or v <= hi): return v
        except ValueError: pass
        raise UsageError('--%s takes a %s%s, got %r' % (k, 'whole number' if cast is int else 'number', '' if lo is None else ' from %g%s' % (lo, '' if hi is None else ' to %g' % hi), o[k]))
    def ints(k, d):
        if k not in o: return d
        try: v = [int(x) for x in o[k].split(',')]
        except ValueError: v = []
        if not v or min(v) < 0 or max(v) > scenery.M32: raise UsageError('--%s takes whole numbers, 0,1,2 (to 4294967295)' % k)
        return v
    def flag(k):
        if o.get(k, 'no') not in ('yes', 'no'): raise UsageError('--%s takes yes or no' % k)
        return o.get(k) == 'yes'
    def species(path):
        s = scenery.load(path)
        if 'set' in o and o['set'] not in (scn_materials.sets(s) if isinstance(s, dict) else ()): raise UsageError('--set: %s has no texture set %r' % (path, o['set']))
        return s
    if cmd == 'schema': from lowpoly import scn_scene; print(scenery.schema_md() + '\n' + scn_scene.schema_md()); return 0
    if cmd == 'scene':
        from lowpoly import scn_scene
        S = scn_scene.Scene(scn_scene.load(pos[0]), os.path.dirname(os.path.abspath(pos[0]))); out = o.get('out') or os.path.splitext(pos[0])[0] + '_scene'
        if 'at' in o:
            try: at = [float(x) for x in o['at'].split(',')]
            except ValueError: at = []
            if len(at) != 2: raise UsageError('--at takes x,z in metres')
            print('wrote', scn_scene.close(S, out, at, num('wide', 8.0, float, .5, 200), num('size', 960, int, 160, 1600), num('yaw', 35.0), num('pitch', max(5.0, settings.active().pitch(40.0)), float, 5, 89), 'figure' not in o or flag('figure'))); return 0
        print('wrote', scn_scene.sheet(S, out, num('size', 640, int, 160, 1600), num('yaw', 35.0), num('pitch', min(80.0, max(10.0, settings.active().pitch(40.0))), float, 10, 80), num('zoom', 1.7, float, 1, 10), 'figure' not in o or flag('figure'))); p = os.path.join(out, 'places.json'); _write(p, json.dumps({'name': S.d['name'], 'units': 'metres, +Y up, right-handed; q is x y z w', 'places': S.places()}, indent=1)); print('wrote', p); return 0
    def base(sp):
        if 'base' in o and o['base'] not in sp.bases: raise UsageError('--base: no base %r (have: %s)' % (o['base'], ', '.join(sp.bases)))
        return o.get('base')
    def pairs(k, what):
        q = [x.partition('=') for x in o[k].split(',')] if k in o else []
        if any(not a or not e or not v for a, e, v in q): raise UsageError('--%s takes %s' % (k, what))
        return {a.strip(): v.strip() for a, _, v in q}
    if cmd == 'materials':
        made, rows, lost = samples(pos[0], o.get('of'), o.get('set'), flag('check')); bad = sum(not r[5] for r in rows)
        for p in made: print('wrote', p)
        for x in lost: print(x)
        if flag('check'):
            print('| material | measure | target | ours | |\n|---|---|---|---|---|')
            for i, k, x, lo, hi, ok in rows: print('| %s | %s | %s to %s | %s | %s |' % (i, k, lo, hi, x, 'ok' if ok else 'MISS'))
            print('\n%d measures, %d missed' % (len(rows), bad))
        return 1 if bad or lost else 0
    if cmd == 'validate':
        errs = scenery.validate(scenery.load(pos[0]))
        for e in errs: print(e)
        print('%s: %s' % (pos[0], '%d fault%s' % (len(errs), '' if len(errs) == 1 else 's') if errs else 'valid')); return 1 if errs else 0
    tag = os.path.splitext(pos[0])[0]; src = os.path.dirname(os.path.abspath(pos[0])); model = pos[0].lower().endswith(('.gltf', '.glb'))
    if model and not os.path.isfile(pos[0]): raise UsageError('not found: %s' % pos[0])
    if cmd == 'build':
        if not pos[1].lower().endswith(('.gltf', '.glb')): raise UsageError('lp scn build writes a .gltf or a .glb, got %s' % pos[1])
        sp = scenery.Species(species(pos[0])); I = scenery.assemble(sp, num('seed', 0, int, 0, scenery.M32), num('lod', 0, int, 0, 2), base(sp)); folder = os.path.dirname(os.path.abspath(pos[1])); S = scene_rich(I, Pictures(sp, folder, src, o.get('set')), flag('posed')) if sp.rich else scene(I, _png(sp, folder, src, o.get('set')), flag('posed')); gltf_io.write_scene(S, pos[1])
        print('wrote %s: seed %d, base %s, %d triangles' % (pos[1], I.seed, I.base, S['extras']['lowpoly']['scenery']['triangles'])); return 0
    if cmd == 'render':
        from lowpoly import scn_render
        sp = scenery.Species(species(pos[0])); out = o.get('out') or tag + '_scn'; b = base(sp); hide = [x for x in o.get('hide', '').split(',') if x]; state = {}; tint = pairs('tint', 'slot=#rrggbb, several with commas')
        for k, v in pairs('state', 'node=degrees, metres or open, several with commas').items():
            try: state[k] = v if v == 'open' else float(v)
            except ValueError: raise UsageError('--state %s: a number or open, got %r' % (k, v))
        for k, v in tint.items():
            if k not in scn_materials.slots(sp.d): raise UsageError('--tint: no slot %r (have: %s)' % (k, ', '.join(scn_materials.slots(sp.d)) or 'none'))
            if not fx._iscol(v): raise UsageError('--tint %s: "#rrggbb", got %r' % (k, v))
        r = scn_render.sheet(sp, out, ints('seeds', [0, 1, 2, 3, 4, 5]), num('size', 300, int, 32, 1024), o.get('set'), src, num('yaw', 35.0), num('pitch', settings.active().pitch(40.0), float, 0, 89), flag('posed'), flag('flip'), hide=hide, state=state, tints=tint, base=b)
        print('wrote %s\n%s' % (r['sheet'], json.dumps(r['seeds'])))
        if sp.d['camera']['blocks_camera']: print('wrote', scn_render.fade_sheet(sp, out, ints('seeds', [0])[0], set=o.get('set'), folder=src, base=b, tints=tint)['fade'])
        return 0
    if cmd == 'grove':
        from lowpoly import scn_render
        L, F = [], []
        for p in pos[:-1]:
            m = re.match(r'(.*\.json):([0-9.]+)$', p); f = m.group(1) if m else p
            if m and (m.group(2).count('.') > 1 or not re.search('[1-9]', m.group(2))): raise UsageError('%s: the share is a number over 0' % p)
            L.append((scenery.Species(species(f)), float(m.group(2)) if m else 1.0)); F.append(os.path.dirname(os.path.abspath(f)))
        r = scn_render.grove(L, pos[-1], num('count', 24, int, 1, 400), num('seed', 0, int, 0, scenery.M32), yaw=num('yaw', 35.0), pitch=num('pitch', settings.active().pitch(38.0), float, 0, 89), gap=num('gap', None, float, 0.01), sets={k: o['set'] for k in range(len(L))} if 'set' in o else None, folders=dict(enumerate(F)), zoom=num('zoom', 1.0, float, 0.1, 20))
        print('wrote %s: %d copies, %d triangles' % (r['grove'], r['copies'], r['triangles'])); return 0
    if cmd == 'vary':
        from lowpoly import scn_vary
        if model: raise UsageError('lp scn vary takes a species, not a model')
        sp = species(pos[0]); out = o.get('out') or tag + '_varieties'; errs = scenery.validate(sp)
        if errs: raise scenery.ScnError(errs)
        if 'keep' in o:
            for k in ('count', 'from', 'tries'):
                if k in o: raise UsageError('--keep takes the numbers as they are; leave out --%s' % k)
            N = list(dict.fromkeys(ints('keep', None)))
            if max(N) > scenery.M32: raise UsageError('--keep takes numbers up to 4294967295')
            print('wrote', scn_vary.sheet(sp, N, out, src, name='kept.png')); scn_vary.keep(pos[0], N); print('wrote "varieties" into %s: %s' % (pos[0], ', '.join(map(str, N)))); return 0
        count = num('count', 12, int, 1, 60); first = num('from', 0, int, 0, scenery.M32 - 2000); r = scn_vary.choose(sp, count, first, src, num('tries', max(24, count * 4), int, 1, 2000)); os.makedirs(out, exist_ok=True); p = os.path.join(out, 'varieties.json'); _write(p, json.dumps(r, indent=1)); print('wrote', p)
        print(scn_vary.report(r))
        if not r['kept']: return 1
        from lowpoly.tools import scn_view
        print('wrote', scn_vary.sheet(sp, r['kept'], out, src))
        if any(sp.get(k) for k in ('materials', 'nodes', 'after')): return 0                # the page shows one picture a piece
        print('wrote', scn_view.build([pos[0]], out, 'Varieties of ' + sp['name'], r['kept'])); return 0
    if cmd == 'metrics':
        from lowpoly import scn_metrics
        if not model: species(pos[0])
        m = json.dumps({k: v for k, v in scn_metrics.measure(pos[0], num('seeds', 12, int, 1, 200), o.get('set')).items() if k[:1] != '_'}, indent=1)
        if 'out' in o: os.makedirs(os.path.dirname(os.path.abspath(o['out'])), exist_ok=True); _write(o['out'], m); print('wrote', o['out'])
        else: print(m)
        return 0
    if cmd == 'check':
        if not model: species(pos[0])
        if 'spec' in o and not os.path.isfile(o['spec']): raise UsageError('--spec: not found: %s' % o['spec'])
        spec = fx.load(o['spec']) if 'spec' in o else None
        for k, have in (('kind', scenery.KINDS), ('style', scenery.STYLES)):
            if spec and spec.get(k) is not None and spec[k] not in have: raise UsageError('%s in %s: one of %s, got %r' % (k, o['spec'], ', '.join(have), spec[k]))
        r, out = check(pos[0], o.get('out'), num('seeds', 12, int, 1, 200), o.get('set'), spec); sys.stdout.write(to_md(r)); print('\nreport: %s' % os.path.join(out, 'report.json')); return 0 if r['passed'] else 1
    for p in export(pos[0], pos[1], num('variants', None, int, 0, 64), ints('seeds', None), flag('glb'), flag('bases') if 'bases' in o else None): print('wrote', p)
    return 0


if __name__ == '__main__':
    from lowpoly import scn_metrics
    scn_metrics.JOBS = min(4, max(1, (os.cpu_count() or 2) - 1)); sys.exit(main(sys.argv[1:]))

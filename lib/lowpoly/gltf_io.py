"""glTF 2.0 in and out for the low-poly animal tools. Standard library only.

The measuring tools work on one in-memory model layout (the "viewer" layout, from the project the tools were first written in):
  {'id', 'name', 'tex': [texture names], 'bones': [names], 'parent': [index or None per bone],
   'rest': 7 floats per bone (local rotation x, y, z, w, then local position),
   'inv': 7 floats per bone (the inverse bind transform as rotation and translation),
   'subs': [{'v': base64 of 16 float32 per corner (position 3, normal 3, uv 2, weights 4, bone indices 4),
             'i': base64 of uint16 triangle indices, 'r': [[texture index, first triangle, triangle count]]}],
   'anims': {clip: {'d': seconds, 'k': base64 float32: per bone, rotation key count, position key count, then the rotation
             keys (t, x, y, z, w) and position keys (t, x, y, z), t from 0 to 1}},
   'idle': the default clip}
write_gltf() turns that into a .gltf (JSON) with a .bin and the texture PNG beside it; read_gltf() turns a .gltf or .glb back
into it, so every tool reads glTF without changing its measuring code. Texture UVs follow glTF's convention (0, 0 at the
image's top-left), the same as the layout's.

What the layout has no field for is carried through a read and a write, so a pass that rewrites a model (the spring bake,
the Height bake, the joined preview) does not strip what a build added after the plugin's own write:
  clip['scale']  {bone name: [[t from 0 to 1, x, y, z], ...]}   the clip's scale keys
  clip['extras'] the animation's extras other than 'duration' (e.g. 'events', 'material' curves)
  A['keep'] = {'materials': [per material: its fields other than the name and the base colour texture, every other texture
               as {'png': file path, ...}], 'extras': the root extras other than 'lowpoly', 'lowpoly': the extra keys
               in extras.lowpoly, 'extensionsUsed' / 'extensionsRequired'}

STATIC MODELS (scenery, props) have no skin. Two ways to them:
  read_scene(path) / write_scene(S, path)   the whole file: several nodes and meshes, empty nodes (sockets), node scale, vertex colours,
      more than 65,535 corners. This is what the scenery tools use. S = {'name', 'extras',
        'nodes': [{'name', 'parent': index or None, 't': [x, y, z], 'r': [x, y, z, w], 's': [x, y, z], 'mesh': index or None, 'extras'}],
        'meshes': [{'name', 'extras', 'prims': [{'P', 'N', 'UV': per corner, 'C': rgb or rgba per corner or None, 'T': [(a, b, c)], 'material'}]}],
        'materials': [{'name', 'png': file or None, and any glTF material field: 'alphaMode', 'alphaCutoff', 'doubleSided'...; 'uri': the picture's address
                      from the .gltf, when it is already in its place (a shared folder): referred to, never copied}]}
  read_gltf(path)   the layout above with everything flattened to world space on one bone, 'static': True and 'sockets': [{'name', 't', 'r', 's'}
      in world space], so that the measuring tools open a prop. write_gltf() of such a model writes an unskinned mesh again.
A pass that builds a new model from A with dict(A) / dict(clip, k=...) keeps them; one that builds the dict from scratch drops
them on purpose.
"""
import base64, json, math, os, struct, tempfile


# ---------------------------------------------------------------- small maths
def q_to_mat(q, p):
    x, y, z, w = q
    m = [1 - 2 * (y * y + z * z), 2 * (x * y + z * w), 2 * (x * z - y * w), 0,
         2 * (x * y - z * w), 1 - 2 * (x * x + z * z), 2 * (y * z + x * w), 0,
         2 * (x * z + y * w), 2 * (y * z - x * w), 1 - 2 * (x * x + y * y), 0,
         p[0], p[1], p[2], 1]
    return m                                               # column-major, as glTF stores it


def mat_to_q(m):
    """column-major 4x4 (rotation and translation only) -> (quaternion x, y, z, w), position"""
    r00, r10, r20 = m[0], m[1], m[2]; r01, r11, r21 = m[4], m[5], m[6]; r02, r12, r22 = m[8], m[9], m[10]
    tr = r00 + r11 + r22
    if tr > 0:
        s = math.sqrt(tr + 1.0) * 2; w = 0.25 * s; x = (r21 - r12) / s; y = (r02 - r20) / s; z = (r10 - r01) / s
    elif r00 > r11 and r00 > r22:
        s = math.sqrt(1.0 + r00 - r11 - r22) * 2; w = (r21 - r12) / s; x = 0.25 * s; y = (r01 + r10) / s; z = (r02 + r20) / s
    elif r11 > r22:
        s = math.sqrt(1.0 + r11 - r00 - r22) * 2; w = (r02 - r20) / s; x = (r01 + r10) / s; y = 0.25 * s; z = (r12 + r21) / s
    else:
        s = math.sqrt(1.0 + r22 - r00 - r11) * 2; w = (r10 - r01) / s; x = (r02 + r20) / s; y = (r12 + r21) / s; z = 0.25 * s
    n = math.sqrt(x * x + y * y + z * z + w * w) or 1.0
    return (x / n, y / n, z / n, w / n), (m[12], m[13], m[14])


# ---------------------------------------------------------------- write
def _copy(src, dst):
    """copy a file; the bytes are read before dst is opened, as dst is src when a model is written over itself"""
    with open(src, 'rb') as f: raw = f.read()
    with open(dst, 'wb') as f: f.write(raw)


def _apply_keep(materials, kept, images, textures, base, out_path):
    """the fields a build added (emissive, alpha, double-sided ...) onto the materials being written, their images copied beside the model"""
    for k, mk in enumerate(kept or []):
        if k >= len(materials) or not mk: continue
        m = materials[k]
        for key, val in json.loads(json.dumps(mk)).items():
            if key == 'pbrMetallicRoughness': m['pbrMetallicRoughness'].update(val)   # the base colour texture stays this write's
            else: m[key] = val
        for owner in (m, m['pbrMetallicRoughness']):
            for key, ref in list(owner.items()):
                if not (isinstance(ref, dict) and 'png' in ref): continue
                src_png = ref.pop('png')
                if not (src_png and os.path.exists(src_png)): del owner[key]; continue
                img_name = os.path.basename(base) + '_' + key.replace('Texture', '') + ('' if k == 0 else '_%d' % k) + '.png'
                _copy(src_png, os.path.join(os.path.dirname(out_path) or '.', img_name))
                images.append({'uri': img_name}); textures.append({'source': len(images) - 1, 'sampler': 0})
                owner[key] = dict(ref, index=len(textures) - 1)


def write_gltf(A, out_path, texture_png=None):
    """Write model A (the layout above) to out_path (.gltf), with <name>.bin and the texture PNG beside it."""
    if A.get('static'): return write_scene(_static_scene(A, texture_png), out_path)
    base = os.path.splitext(out_path)[0]; binname = os.path.basename(base) + '.bin'
    buf = bytearray(); views, accs = [], []

    def add(data, target=None):
        while len(buf) % 4: buf.append(0)
        off = len(buf); buf.extend(data)
        v = {'buffer': 0, 'byteOffset': off, 'byteLength': len(data)}
        if target: v['target'] = target
        views.append(v); return len(views) - 1

    def acc(view, ctype, count, typ, mn=None, mx=None):
        a = {'bufferView': view, 'componentType': ctype, 'count': count, 'type': typ}
        if mn is not None: a['min'] = mn; a['max'] = mx
        accs.append(a); return len(accs) - 1

    nb = len(A['bones'])
    nodes = []
    for i, name in enumerate(A['bones']):
        r = A['rest'][i * 7:i * 7 + 7]
        nodes.append({'name': name, 'rotation': list(r[0:4]), 'translation': list(r[4:7])})
    for i, par in enumerate(A['parent']):
        if par is not None and par >= 0 and par != i: nodes[par].setdefault('children', []).append(i)
    roots = [i for i, par in enumerate(A['parent']) if par is None or par < 0 or par == i]
    ibm = []
    for i in range(nb):
        v = A['inv'][i * 7:i * 7 + 7]; ibm += q_to_mat(tuple(v[0:4]), tuple(v[4:7]))
    ibm_acc = acc(add(struct.pack('<%df' % len(ibm), *ibm)), 5126, nb, 'MAT4')

    prims = []
    for s in A['subs']:
        raw = base64.b64decode(s['v']); n = len(raw) // 64
        C = [struct.unpack_from('<16f', raw, k * 64) for k in range(n)]
        pos = [c[0:3] for c in C]; nrm = [c[3:6] for c in C]; uv = [c[6:8] for c in C]
        w = [c[8:12] for c in C]; j = [tuple(int(round(b)) for b in c[12:16]) for c in C]
        pa = acc(add(struct.pack('<%df' % (3 * n), *[x for p in pos for x in p]), 34962), 5126, n, 'VEC3',
                 [min(p[k] for p in pos) for k in range(3)], [max(p[k] for p in pos) for k in range(3)])
        na = acc(add(struct.pack('<%df' % (3 * n), *[x for p in nrm for x in p]), 34962), 5126, n, 'VEC3')
        ua = acc(add(struct.pack('<%df' % (2 * n), *[x for p in uv for x in p]), 34962), 5126, n, 'VEC2')
        wa = acc(add(struct.pack('<%df' % (4 * n), *[x for p in w for x in p]), 34962), 5126, n, 'VEC4')
        ja = acc(add(struct.pack('<%dH' % (4 * n), *[x for p in j for x in p]), 34962), 5123, n, 'VEC4')
        ix = struct.unpack('<%dH' % (len(base64.b64decode(s['i'])) // 2), base64.b64decode(s['i']))
        targets = []
        for mo in s.get('morphs', []):                      # morph targets: a position delta per corner (a body type, a face)
            dl = struct.unpack('<%df' % (3 * n), base64.b64decode(mo['d']))
            dd = [dl[k * 3:k * 3 + 3] for k in range(n)]
            targets.append({'POSITION': acc(add(struct.pack('<%df' % (3 * n), *dl)), 5126, n, 'VEC3',
                                            [min(p[k] for p in dd) for k in range(3)], [max(p[k] for p in dd) for k in range(3)])})
        for tex_index, first, count in s['r']:
            sub = ix[first * 3:(first + count) * 3]
            ia = acc(add(struct.pack('<%dH' % len(sub), *sub), 34963), 5123, len(sub), 'SCALAR')
            prims.append({'attributes': {'POSITION': pa, 'NORMAL': na, 'TEXCOORD_0': ua, 'WEIGHTS_0': wa, 'JOINTS_0': ja},
                          'indices': ia, 'material': tex_index})
            if targets: prims[-1]['targets'] = targets
    mesh_node = len(nodes); nodes.append({'name': A.get('name', 'animal'), 'mesh': 0, 'skin': 0})

    anims = []
    for cname, src in A['anims'].items():
        f = struct.unpack('<%df' % (len(base64.b64decode(src['k'])) // 4), base64.b64decode(src['k'])); p = 0
        dur = src['d'] if src['d'] > 0 else 1.0
        chans, samps = [], []
        for b in range(nb):
            nr, npk = int(f[p]), int(f[p + 1]); p += 2
            rot = [f[p + 5 * k:p + 5 * k + 5] for k in range(nr)]; p += 5 * nr
            pos = [f[p + 4 * k:p + 4 * k + 4] for k in range(npk)]; p += 4 * npk
            for keys, path, width in ((rot, 'rotation', 4), (pos, 'translation', 3)):
                if not keys: continue
                times = [k[0] * dur for k in keys]
                ti = acc(add(struct.pack('<%df' % len(times), *times)), 5126, len(times), 'SCALAR', [min(times)], [max(times)])
                vals = [x for k in keys for x in k[1:1 + width]]
                vi = acc(add(struct.pack('<%df' % len(vals), *vals)), 5126, len(keys), 'VEC4' if width == 4 else 'VEC3')
                samps.append({'input': ti, 'output': vi, 'interpolation': 'LINEAR'})
                chans.append({'sampler': len(samps) - 1, 'target': {'node': b, 'path': path}})
        bix = {n: i for i, n in enumerate(A['bones'])}
        for bname, keys in (src.get('scale') or {}).items():  # scale keys (a dissolve, a squash), by bone name
            if bname not in bix or not keys: continue
            times = [k[0] * dur for k in keys]
            ti = acc(add(struct.pack('<%df' % len(times), *times)), 5126, len(times), 'SCALAR', [min(times)], [max(times)])
            vals = [x for k in keys for x in k[1:4]]
            vi = acc(add(struct.pack('<%df' % len(vals), *vals)), 5126, len(keys), 'VEC3')
            samps.append({'input': ti, 'output': vi, 'interpolation': 'LINEAR'})
            chans.append({'sampler': len(samps) - 1, 'target': {'node': bix[bname], 'path': 'scale'}})
        anims.append({'name': cname, 'channels': chans, 'samplers': samps,
                      'extras': dict(src.get('extras') or {}, duration=src['d'])})

    images, textures, materials = [], [], []
    for k, tname in enumerate(A['tex']):
        materials.append({'name': tname or 'untextured', 'pbrMetallicRoughness': {'metallicFactor': 0.0, 'roughnessFactor': 1.0}})
        if tname and texture_png:
            src_png = texture_png[k] if isinstance(texture_png, (list, tuple)) else texture_png
            if src_png and os.path.exists(src_png):
                img_name = os.path.basename(base) + ('' if k == 0 else '_%d' % k) + '.png'
                _copy(src_png, os.path.join(os.path.dirname(out_path) or '.', img_name))
                images.append({'uri': img_name}); textures.append({'source': len(images) - 1, 'sampler': 0})
                materials[-1]['pbrMetallicRoughness']['baseColorTexture'] = {'index': len(textures) - 1}
    keep = A.get('keep') or {}
    _apply_keep(materials, keep.get('materials'), images, textures, base, out_path)
    doc = {'asset': {'version': '2.0', 'generator': 'lowpoly gltf_io'},
           'scene': 0, 'scenes': [{'nodes': roots + [mesh_node]}], 'nodes': nodes,
           'meshes': [dict({'name': A.get('name', 'animal'), 'primitives': prims},
                           **({'weights': [0.0] * len(A['subs'][0]['morphs']),
                               'extras': {'targetNames': [m['name'] for m in A['subs'][0]['morphs']]}}
                              if A['subs'] and A['subs'][0].get('morphs') else {}))],
           'skins': [{'joints': list(range(nb)), 'inverseBindMatrices': ibm_acc}],
           'animations': anims, 'materials': materials, 'accessors': accs, 'bufferViews': views,
           'buffers': [{'uri': binname, 'byteLength': len(buf)}],
           'extras': {'lowpoly': {'id': A.get('id'), 'name': A.get('name'), 'tex': A['tex'], 'idle': A.get('idle', '')}}}
    for key, val in (keep.get('extras') or {}).items():
        if key != 'lowpoly': doc['extras'][key] = val
    for key, val in (keep.get('lowpoly') or {}).items():
        doc['extras']['lowpoly'].setdefault(key, val)
    for key in ('extensionsUsed', 'extensionsRequired'):
        if keep.get(key): doc[key] = list(keep[key])
    if images: doc['images'] = images; doc['textures'] = textures; doc['samplers'] = [{'magFilter': 9729, 'minFilter': 9729}]
    open(os.path.join(os.path.dirname(out_path) or '.', binname), 'wb').write(bytes(buf))
    open(out_path, 'w', encoding='utf-8').write(json.dumps(doc, indent=1))
    return out_path


# ---------------------------------------------------------------- read
def _load(path):
    """-> (json doc, list of buffer bytes, base dir)"""
    d = os.path.dirname(os.path.abspath(path))
    data = open(path, 'rb').read()
    if data[:4] == b'glTF':                                  # .glb: a JSON chunk, then an optional BIN chunk
        jl, jt = struct.unpack_from('<II', data, 12); doc = json.loads(data[20:20 + jl].decode('utf-8'))
        p = 20 + jl; bins = []
        if p < len(data):
            bl, bt = struct.unpack_from('<II', data, p); bins.append(data[p + 8:p + 8 + bl])
        bufs = []
        for b in doc.get('buffers', []):
            bufs.append(_uri_bytes(b['uri'], d) if 'uri' in b else bins[0])
        return doc, bufs, d
    doc = json.loads(data.decode('utf-8'))
    bufs = [_uri_bytes(b['uri'], d) for b in doc.get('buffers', [])]
    for b, raw in zip(doc.get('buffers', []), bufs):           # a .gltf copied without its own .bin reads another model's data
        if 'byteLength' in b and len(raw) != b['byteLength']:
            raise ValueError('%s: buffer %s is %d bytes but the glTF says %d: the .bin is not the one this file was written with '
                             '(a copied .gltf still pointing at the .bin of another model?)' % (os.path.basename(path), b.get('uri', '')[:60], len(raw), b['byteLength']))
    return doc, bufs, d


def _uri_bytes(uri, d):
    if uri.startswith('data:'): return base64.b64decode(uri.split(',', 1)[1])
    return open(os.path.join(d, uri), 'rb').read()


_FMT = {5126: ('f', 4), 5123: ('H', 2), 5125: ('I', 4), 5121: ('B', 1), 5122: ('h', 2), 5120: ('b', 1)}
_N = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}


def _accessor(doc, bufs, i):
    a = doc['accessors'][i]; v = doc['bufferViews'][a['bufferView']]
    fmt, size = _FMT[a['componentType']]; n = _N[a['type']]
    stride = v.get('byteStride', size * n); off = v.get('byteOffset', 0) + a.get('byteOffset', 0)
    b = bufs[v['buffer']]
    out = [struct.unpack_from('<%d%s' % (n, fmt), b, off + k * stride) for k in range(a['count'])]
    if a.get('normalized') and fmt in ('H', 'B'):
        mx = 65535.0 if fmt == 'H' else 255.0; out = [tuple(x / mx for x in t) for t in out]
    return out


def read_gltf(path):
    """Read a .gltf or .glb with one skinned mesh into the model layout above. Returns (A, texture file path or None)."""
    doc, bufs, d = _load(path)
    if not doc.get('skins') or not any('mesh' in n and 'skin' in n for n in doc.get('nodes', [])): return _static_model(path)
    skin = doc['skins'][0]; joints = skin['joints']; jix = {n: k for k, n in enumerate(joints)}
    nodes = doc['nodes']
    parent_node = {}
    for i, n in enumerate(nodes):
        for c in n.get('children', []): parent_node[c] = i
    bones = [nodes[n].get('name', 'bone%d' % k) for k, n in enumerate(joints)]
    parent = [jix.get(parent_node.get(n)) for n in joints]
    rest = []
    for n in joints:
        nd = nodes[n]
        if 'matrix' in nd: q, p = mat_to_q(nd['matrix'])
        else: q, p = tuple(nd.get('rotation', (0, 0, 0, 1))), tuple(nd.get('translation', (0, 0, 0)))
        rest += list(q) + list(p)
    if 'inverseBindMatrices' in skin:
        inv = [x for m in _accessor(doc, bufs, skin['inverseBindMatrices']) for x in (lambda qp: list(qp[0]) + list(qp[1]))(mat_to_q(m))]
    else: inv = [0, 0, 0, 1, 0, 0, 0] * len(joints)
    mesh_i = next(n['mesh'] for n in nodes if 'mesh' in n and 'skin' in n)
    subs, attr_cache = [], {}
    corners, tris, ranges = [], [], []
    base_of = {}
    for prim in doc['meshes'][mesh_i]['primitives']:
        at = prim['attributes']; key = tuple(sorted(at.items()))
        if key not in base_of:                               # primitives sharing attribute accessors share corners
            P = _accessor(doc, bufs, at['POSITION']); n = len(P)
            N = _accessor(doc, bufs, at['NORMAL']) if 'NORMAL' in at else [(0, 1, 0)] * n
            UV = _accessor(doc, bufs, at['TEXCOORD_0']) if 'TEXCOORD_0' in at else [(0, 0)] * n
            W = _accessor(doc, bufs, at['WEIGHTS_0']) if 'WEIGHTS_0' in at else [(1, 0, 0, 0)] * n
            J = _accessor(doc, bufs, at['JOINTS_0']) if 'JOINTS_0' in at else [(0, 0, 0, 0)] * n
            base_of[key] = len(corners)
            for k in range(n): corners.append(tuple(P[k]) + tuple(N[k]) + tuple(UV[k]) + tuple(W[k]) + tuple(float(x) for x in J[k]))
        b0 = base_of[key]
        ix = [t[0] for t in _accessor(doc, bufs, prim['indices'])] if 'indices' in prim else list(range(len(corners) - b0))
        first = len(tris)
        for k in range(0, len(ix), 3): tris.append((b0 + ix[k], b0 + ix[k + 1], b0 + ix[k + 2]))
        ranges.append([prim.get('material', 0), first, len(tris) - first])
    flat = [x for c in corners for x in c]
    subs.append({'v': base64.b64encode(struct.pack('<%df' % len(flat), *flat)).decode(),
                 'i': base64.b64encode(struct.pack('<%dH' % (3 * len(tris)), *[i for t in tris for i in t])).decode(), 'r': ranges})
    mesh = doc['meshes'][mesh_i]; prim0 = mesh['primitives'][0]
    names_ = (mesh.get('extras') or {}).get('targetNames', [])
    for k, tg in enumerate(prim0.get('targets', [])):         # morph targets (one sub: the corners above, in order)
        dd_ = _accessor(doc, bufs, tg['POSITION']); fl = [x for v in dd_ for x in v]
        subs[0].setdefault('morphs', []).append({'name': names_[k] if k < len(names_) else 'target%d' % k,
                                                 'd': base64.b64encode(struct.pack('<%df' % len(fl), *fl)).decode()})
    anims = {}
    for an in doc.get('animations', []):
        per = {b: {'rotation': [], 'translation': [], 'scale': []} for b in range(len(joints))}
        dur = 0.0
        for ch in an['channels']:
            node = ch['target'].get('node'); path = ch['target']['path']
            if node not in jix or path not in ('rotation', 'translation', 'scale'): continue
            s = an['samplers'][ch['sampler']]
            times = [t[0] for t in _accessor(doc, bufs, s['input'])]; vals = _accessor(doc, bufs, s['output'])
            dur = max(dur, max(times) if times else 0.0)
            per[jix[node]][path] = list(zip(times, vals))
        d_ext = an.get('extras', {}).get('duration')
        D = d_ext if d_ext is not None else dur
        norm = dur if dur > 0 else 1.0
        if d_ext is not None and d_ext > 0: norm = d_ext
        elif d_ext == 0: norm = 1.0
        buf = []
        for b in range(len(joints)):
            r, t = per[b]['rotation'], per[b]['translation']
            buf += [float(len(r)), float(len(t))]
            for tm, q in r: buf += [tm / norm] + list(q)
            for tm, p in t: buf += [tm / norm] + list(p)
        clip = {'d': D, 'k': base64.b64encode(struct.pack('<%df' % len(buf), *buf)).decode()}
        sc = {bones[b]: [[tm / norm] + list(v) for tm, v in per[b]['scale']] for b in range(len(joints)) if per[b]['scale']}
        if sc: clip['scale'] = sc
        ax = {k: v for k, v in (an.get('extras') or {}).items() if k != 'duration'}
        if ax: clip['extras'] = ax
        anims[an.get('name', 'clip%d' % len(anims))] = clip
    ex = doc.get('extras', {}).get('lowpoly', {})
    A = {'id': ex.get('id') or os.path.splitext(os.path.basename(path))[0], 'name': ex.get('name') or os.path.basename(path),
         'tex': ex.get('tex') or [m.get('name', '') for m in doc.get('materials', [])] or [''],
         'bones': bones, 'parent': parent, 'rest': rest, 'inv': inv, 'subs': subs, 'anims': anims, 'idle': ex.get('idle', '')}
    tex_path = None
    imgs = doc.get('images', [])
    if imgs:
        im = imgs[0]
        if 'uri' in im and not im['uri'].startswith('data:'): tex_path = os.path.join(d, im['uri'])
        else:
            data = _uri_bytes(im['uri'], d) if 'uri' in im else (lambda v: bufs[v['buffer']][v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']])(doc['bufferViews'][im['bufferView']])
            tex_path = os.path.join(tempfile.gettempdir(), 'lowpoly_%s.png' % os.path.splitext(os.path.basename(path))[0])
            open(tex_path, 'wb').write(data)
    keep = _keep(doc, bufs, d, path)
    if keep: A['keep'] = keep
    return A, tex_path


_STD_LOWPOLY = ('id', 'name', 'tex', 'idle')
_STD_MATERIAL = {'pbrMetallicRoughness': {'metallicFactor': 0.0, 'roughnessFactor': 1.0}}


def _image_file(doc, bufs, d, ti, path, tag):
    """texture index ti -> a PNG file path (the image beside the glTF, or an embedded one written to the temp folder)"""
    tx = doc.get('textures', [])
    if not isinstance(ti, int) or ti >= len(tx) or 'source' not in tx[ti]: return None
    im = doc.get('images', [])[tx[ti]['source']]
    if 'uri' in im and not im['uri'].startswith('data:'): return os.path.join(d, im['uri'])
    data = _uri_bytes(im['uri'], d) if 'uri' in im else (lambda v: bufs[v['buffer']][v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']])(doc['bufferViews'][im['bufferView']])
    out = os.path.join(tempfile.gettempdir(), 'lowpoly_%s_%s.png' % (os.path.splitext(os.path.basename(path))[0], tag))
    open(out, 'wb').write(data); return out


def _keep(doc, bufs, d, path):
    """what the layout has no field for, to carry through a rewrite (see the module's docstring)"""
    keep, mats = {}, []
    for k, m in enumerate(doc.get('materials', [])):
        mk = {}
        for key, val in m.items():
            if key == 'name': continue
            if key == 'pbrMetallicRoughness':
                pbr = {pk: pv for pk, pv in val.items() if pk != 'baseColorTexture'
                       and _STD_MATERIAL['pbrMetallicRoughness'].get(pk, object()) != pv}
                for pk, pv in list(pbr.items()):
                    if pk.endswith('Texture') and isinstance(pv, dict):
                        f = _image_file(doc, bufs, d, pv.get('index'), path, '%s_%d' % (pk, k))
                        if f: pbr[pk] = dict({x: y for x, y in pv.items() if x != 'index'}, png=f)
                        else: del pbr[pk]
                if pbr: mk[key] = pbr
            elif key.endswith('Texture') and isinstance(val, dict):
                f = _image_file(doc, bufs, d, val.get('index'), path, '%s_%d' % (key, k))
                if f: mk[key] = dict({x: y for x, y in val.items() if x != 'index'}, png=f)
            else: mk[key] = json.loads(json.dumps(val))
        mats.append(mk)
    if any(mats): keep['materials'] = mats
    ex = doc.get('extras') or {}
    rx = {k: v for k, v in ex.items() if k != 'lowpoly'}
    if rx: keep['extras'] = rx
    lx = {k: v for k, v in (ex.get('lowpoly') or {}).items() if k not in _STD_LOWPOLY}
    if lx: keep['lowpoly'] = lx
    for key in ('extensionsUsed', 'extensionsRequired'):
        if doc.get(key): keep[key] = list(doc[key])
    return keep


# ---------------------------------------------------------------- static scenes
def _mul4(a, b):
    """column-major a x b"""
    return [sum(a[k * 4 + r] * b[c * 4 + k] for k in range(4)) for c in range(4) for r in range(4)]


def _trs(t, r, s):
    m = q_to_mat(tuple(r), tuple(t))
    for c in range(3):
        for k in range(3): m[c * 4 + k] *= s[c]
    return m


def _untrs(m):
    """a column-major matrix -> (translation, rotation, scale); a mirrored one gets a negative x scale. Shear is lost"""
    col = [m[0:3], m[4:7], m[8:11]]; s = [math.sqrt(sum(x * x for x in c)) or 1e-12 for c in col]
    a, b, c = col; det = a[0] * (b[1] * c[2] - b[2] * c[1]) - b[0] * (a[1] * c[2] - a[2] * c[1]) + c[0] * (a[1] * b[2] - a[2] * b[1])
    if det < 0: s[0] = -s[0]
    n = [x / s[0] for x in a] + [0] + [x / s[1] for x in b] + [0] + [x / s[2] for x in c] + [0, 0, 0, 0, 1]
    return list(m[12:15]), list(mat_to_q(n)[0]), s


def scene_worlds(S):
    """the world matrix (column-major) of every node of a scene"""
    W = {}
    def w(i):
        if i not in W:
            n = S['nodes'][i]; m = _trs(n.get('t') or (0, 0, 0), n.get('r') or (0, 0, 0, 1), n.get('s') or (1, 1, 1))
            W[i] = m if n.get('parent') is None else _mul4(w(n['parent']), m)
        return W[i]
    return [w(i) for i in range(len(S['nodes']))]


def scene_flat(S, only=None):
    """the scene's meshes in world space as one: {'P', 'N', 'UV', 'C' (None when no mesh has colours), 'T', 'M': material per triangle,
    'node': node index per triangle}. only: a set of node indices. A mirroring node turns its triangles round, so they still face out"""
    out = {'P': [], 'N': [], 'UV': [], 'C': [], 'T': [], 'M': [], 'node': []}; any_c = False
    for i, (n, m) in enumerate(zip(S['nodes'], scene_worlds(S))):
        if n.get('mesh') is None or (only is not None and i not in only): continue
        a, b, c = m[0:3], m[4:7], m[8:11]
        cof = [[b[1] * c[2] - b[2] * c[1], b[2] * c[0] - b[0] * c[2], b[0] * c[1] - b[1] * c[0]], [c[1] * a[2] - c[2] * a[1], c[2] * a[0] - c[0] * a[2], c[0] * a[1] - c[1] * a[0]],
               [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]]      # normals go by the cofactor matrix
        neg = sum(a[k] * cof[0][k] for k in range(3)) < 0; sg = -1.0 if neg else 1.0
        for p in S['meshes'][n['mesh']]['prims']:
            o = len(out['P'])
            for x, y, z in p['P']: out['P'].append(tuple(a[k] * x + b[k] * y + c[k] * z + m[12 + k] for k in range(3)))
            for x, y, z in p['N']:
                v = [sg * (cof[0][k] * x + cof[1][k] * y + cof[2][k] * z) for k in range(3)]; l = math.sqrt(sum(q * q for q in v)) or 1.0; out['N'].append(tuple(q / l for q in v))
            out['UV'] += [tuple(u) for u in p['UV']]
            if p.get('C'): any_c = True
            out['C'] += [tuple(q) for q in p['C']] if p.get('C') else [(1.0, 1.0, 1.0)] * len(p['P'])
            for t in p['T']: out['T'].append((o + t[0], o + t[2], o + t[1]) if neg else (o + t[0], o + t[1], o + t[2]))
            out['M'] += [p.get('material', 0)] * len(p['T']); out['node'] += [i] * len(p['T'])
    if not any_c: out['C'] = None
    return out


def write_scene(S, out_path):
    """Write a static scene (the module's docstring) to a .gltf, with its .bin and its images beside it, or a .glb holding all of it. An image that
    already lies in the output folder is referred to, not copied, so several models can share one texture. Indices are uint16 where they fit"""
    glb = out_path.lower().endswith('.glb'); base = os.path.splitext(out_path)[0]; here = os.path.dirname(os.path.abspath(out_path)); buf = bytearray(); views, accs = [], []

    def add(data, target=None):
        while len(buf) % 4: buf.append(0)
        views.append(dict({'buffer': 0, 'byteOffset': len(buf), 'byteLength': len(data)}, **({'target': target} if target else {}))); buf.extend(data); return len(views) - 1

    def vec(rows, n, bounds=False):
        flat = [float(x) for r in rows for x in r[:n]]; raw = struct.pack('<%df' % len(flat), *flat)
        a = {'bufferView': add(raw, 34962), 'componentType': 5126, 'count': len(rows), 'type': 'VEC%d' % n}
        if bounds:
            f = struct.unpack('<%df' % len(flat), raw); a['min'], a['max'] = [min(f[k::n]) for k in range(n)], [max(f[k::n]) for k in range(n)]
        accs.append(a); return len(accs) - 1

    meshes = []
    for m in S['meshes']:
        prims = []
        for p in m['prims']:
            n = len(p['P']); ix = [i for t in p['T'] for i in t]
            if ix and not 0 <= min(ix) <= max(ix) < n: raise ValueError('mesh %s: a triangle names corner %d of %d' % (m.get('name'), max(ix), n))
            at = {'POSITION': vec(p['P'], 3, True), 'NORMAL': vec(p['N'], 3), 'TEXCOORD_0': vec(p['UV'], 2)}
            if p.get('C'): at['COLOR_0'] = vec(p['C'], len(p['C'][0]))
            wide = n > 65535; raw = struct.pack('<%d%s' % (len(ix), 'I' if wide else 'H'), *ix)
            accs.append({'bufferView': add(raw, 34963), 'componentType': 5125 if wide else 5123, 'count': len(ix), 'type': 'SCALAR'})
            prims.append({'attributes': at, 'indices': len(accs) - 1, 'material': p.get('material', 0)})
        meshes.append(dict({'name': m.get('name', 'mesh'), 'primitives': prims}, **({'extras': m['extras']} if m.get('extras') else {})))
    nodes = []
    for n in S['nodes']:
        d = {'name': n['name']}
        if n.get('t') and any(n['t']): d['translation'] = [float(x) for x in n['t']]
        if n.get('r') and tuple(n['r']) != (0, 0, 0, 1): d['rotation'] = [float(x) for x in n['r']]
        if n.get('s') and tuple(n['s']) != (1, 1, 1): d['scale'] = [float(x) for x in n['s']]
        if n.get('mesh') is not None: d['mesh'] = n['mesh']
        if n.get('extras'): d['extras'] = n['extras']
        nodes.append(d)
    for i, n in enumerate(S['nodes']):
        if n.get('parent') is not None: nodes[n['parent']].setdefault('children', []).append(i)
    images, textures, materials, kept = [], [], [], []
    for k, m in enumerate(S['materials']):
        materials.append({'name': m.get('name') or 'untextured', 'pbrMetallicRoughness': {'metallicFactor': 0.0, 'roughnessFactor': 1.0}}); src = m.get('png')
        if src and os.path.exists(src):
            name = m['uri'] if m.get('uri') else os.path.basename(src) if os.path.dirname(os.path.abspath(src)) == here else os.path.basename(base) + ('' if k == 0 else '_%d' % k) + '.png'
            if not glb and not m.get('uri') and os.path.abspath(src) != os.path.join(here, name): _copy(src, os.path.join(here, name))
            images.append({'uri': name, '_src': src}); textures.append({'source': len(images) - 1, 'sampler': 0}); materials[-1]['pbrMetallicRoughness']['baseColorTexture'] = {'index': len(textures) - 1}
        kept.append({q: v for q, v in m.items() if q not in ('name', 'png', 'uri')})
    _apply_keep(materials, kept, images, textures, base, out_path)
    for im in images:
        src = im.pop('_src', None)
        if glb:
            path = src or os.path.join(here, im['uri'])
            with open(path, 'rb') as fh: im['bufferView'] = add(fh.read())
            im['mimeType'] = 'image/png'; uri = im.pop('uri')
            if not src: os.remove(os.path.join(here, uri))
    doc = {'asset': {'version': '2.0', 'generator': 'lowpoly gltf_io'}, 'scene': 0, 'scenes': [{'name': S.get('name', 'scene'), 'nodes': [i for i, n in enumerate(S['nodes']) if n.get('parent') is None]}],
           'nodes': nodes, 'meshes': meshes, 'materials': materials, 'accessors': accs, 'bufferViews': views, 'buffers': [{'byteLength': 0}]}
    if not meshes: del doc['meshes']
    if S.get('extras'): doc['extras'] = S['extras']
    for key in ('extensionsUsed', 'extensionsRequired'):
        if S.get(key): doc[key] = list(S[key])
    if images: doc.update(images=images, textures=textures, samplers=[{'magFilter': 9729, 'minFilter': 9987, 'wrapS': 10497, 'wrapT': 10497}])      # mipmapped, REPEAT: bark tiles
    while len(buf) % 4: buf.append(0)
    doc['buffers'][0]['byteLength'] = len(buf)
    if not views: del doc['buffers'], doc['bufferViews'], doc['accessors']
    if glb:
        j = json.dumps(doc, separators=(',', ':')).encode('utf-8'); j += b' ' * (-len(j) % 4)
        with open(out_path, 'wb') as fh: fh.write(struct.pack('<4sIIII', b'glTF', 2, 12 + 8 + len(j) + (8 + len(buf) if buf else 0), len(j), 0x4E4F534A) + j + (struct.pack('<II', len(buf), 0x004E4942) + bytes(buf) if buf else b''))
        return out_path
    if views:
        doc['buffers'][0]['uri'] = os.path.basename(base) + '.bin'
        with open(base + '.bin', 'wb') as fh: fh.write(bytes(buf))
    with open(out_path, 'w', encoding='utf-8') as fh: fh.write(json.dumps(doc, indent=1))
    return out_path


def read_scene(path):
    """Read any .gltf or .glb as a static scene (the module's docstring): the node tree with its empty nodes, every mesh at rest. Skins and clips are
    not read (read_gltf does that)."""
    doc, bufs, d = _load(path); parent = {c: i for i, n in enumerate(doc.get('nodes', [])) for c in n.get('children', [])}; nodes, meshes = [], []
    for i, n in enumerate(doc.get('nodes', [])):
        t, r, s = _untrs(n['matrix']) if 'matrix' in n else (list(n.get('translation', (0, 0, 0))), list(n.get('rotation', (0, 0, 0, 1))), list(n.get('scale', (1, 1, 1))))
        nodes.append(dict({'name': n.get('name', 'node%d' % i), 'parent': parent.get(i), 't': t, 'r': r, 's': s, 'mesh': n.get('mesh')}, **({'extras': n['extras']} if n.get('extras') else {})))
    for m in doc.get('meshes', []):
        prims = []
        for p in m['primitives']:
            if p.get('mode', 4) != 4: continue                                  # triangles only
            at = p['attributes']; P = _accessor(doc, bufs, at['POSITION']); n = len(P); ix = [t[0] for t in _accessor(doc, bufs, p['indices'])] if 'indices' in p else list(range(n))
            prims.append({'P': P, 'N': _accessor(doc, bufs, at['NORMAL']) if 'NORMAL' in at else None, 'UV': _accessor(doc, bufs, at['TEXCOORD_0']) if 'TEXCOORD_0' in at else [(0.0, 0.0)] * n,
                          'C': _accessor(doc, bufs, at['COLOR_0']) if 'COLOR_0' in at else None, 'T': [tuple(ix[k:k + 3]) for k in range(0, len(ix) - 2, 3)], 'material': p.get('material', 0)})
            if prims[-1]['N'] is None: prims[-1]['N'] = _flat_normals(prims[-1])
        meshes.append(dict({'name': m.get('name', 'mesh'), 'prims': prims}, **({'extras': m['extras']} if m.get('extras') else {})))
    kept = _keep(doc, bufs, d, path); mats = []
    for k, m in enumerate(doc.get('materials', [])):
        bt = (m.get('pbrMetallicRoughness') or {}).get('baseColorTexture') or {}
        mats.append(dict((kept.get('materials') or [{}] * (k + 1))[k], name=m.get('name', ''), png=_image_file(doc, bufs, d, bt.get('index'), path, 'base_%d' % k)))
    S = {'name': (doc.get('scenes') or [{}])[doc.get('scene', 0)].get('name') or os.path.splitext(os.path.basename(path))[0], 'nodes': nodes, 'meshes': meshes, 'materials': mats or [{'name': '', 'png': None}]}
    if doc.get('extras'): S['extras'] = doc['extras']
    for key in ('extensionsUsed', 'extensionsRequired'):
        if doc.get(key): S[key] = list(doc[key])
    return S


def _flat_normals(p):
    N = [[0.0, 0.0, 0.0] for _ in p['P']]
    for a, b, c in p['T']:
        A, B, C = p['P'][a], p['P'][b], p['P'][c]; u, v = [B[k] - A[k] for k in range(3)], [C[k] - A[k] for k in range(3)]
        n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
        for i in (a, b, c):
            for k in range(3): N[i][k] += n[k]
    return [tuple(x / l for x in n) if l > 1e-12 else (0.0, 1.0, 0.0) for n in N for l in [math.sqrt(sum(x * x for x in n))]]


def _static_model(path):
    """an unskinned glTF in the model layout: world space, one bone named root"""
    S = read_scene(path); F = scene_flat(S)
    if not F['T']: raise ValueError('%s has no triangles' % os.path.basename(path))
    if len(F['P']) > 65535: raise ValueError('%s has %d corners; the model layout holds 65,535: use gltf_io.read_scene' % (os.path.basename(path), len(F['P'])))
    order = sorted(range(len(F['T'])), key=lambda k: F['M'][k]); T = [F['T'][k] for k in order]; r = []
    for q, k in enumerate(order):
        if r and r[-1][0] == F['M'][k]: r[-1][2] += 1
        else: r.append([F['M'][k], q, 1])
    flat = [x for p, n, u in zip(F['P'], F['N'], F['UV']) for x in p + n + tuple(u[:2]) + (1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0)]
    sub = {'v': base64.b64encode(struct.pack('<%df' % len(flat), *flat)).decode(), 'i': base64.b64encode(struct.pack('<%dH' % (3 * len(T)), *[i for t in T for i in t])).decode(), 'r': r}
    if F['C']: sub['c'] = [list(c) for c in F['C']]
    ex = (S.get('extras') or {}).get('lowpoly') or {}; tag = os.path.splitext(os.path.basename(path))[0]; socks = []
    has_child = {n['parent'] for n in S['nodes']}
    for i, (n, m) in enumerate(zip(S['nodes'], scene_worlds(S))):
        if n['mesh'] is None and (i not in has_child or n['name'].startswith('socket.')):
            t, q, s = _untrs(m); socks.append({'name': n['name'], 't': t, 'r': q, 's': s})
    A = {'id': ex.get('id') or tag, 'name': ex.get('name') or tag, 'tex': ex.get('tex') or [m['name'] for m in S['materials']], 'bones': ['root'], 'parent': [None],
         'rest': [0, 0, 0, 1, 0, 0, 0], 'inv': [0, 0, 0, 1, 0, 0, 0], 'subs': [sub], 'anims': {}, 'idle': '', 'static': True, 'sockets': socks}
    keep = {'materials': [{k: v for k, v in m.items() if k not in ('name', 'png')} for m in S['materials']], 'pngs': [m['png'] for m in S['materials']]}
    if S.get('extras'): keep['scene_extras'] = S['extras']
    for key in ('extensionsUsed', 'extensionsRequired'):
        if S.get(key): keep[key] = S[key]
    A['keep'] = keep; return A, S['materials'][0]['png']


def _static_scene(A, texture_png=None):
    keep = A.get('keep') or {}; pngs = list(keep.get('pngs') or [])
    for k, p in enumerate(texture_png if isinstance(texture_png, (list, tuple)) else [texture_png] if texture_png else []): pngs[k:k + 1] = [p]
    km = keep.get('materials') or []; mats = [dict(km[k] if k < len(km) else {}, name=n, png=pngs[k] if k < len(pngs) else None) for k, n in enumerate(A['tex'])]
    prims = []
    for s in A['subs']:
        raw = base64.b64decode(s['v']); V = [struct.unpack_from('<8f', raw, k * 64) for k in range(len(raw) // 64)]; ib = base64.b64decode(s['i']); I = struct.unpack('<%dH' % (len(ib) // 2), ib)
        for mat, first, count in s['r']:
            use = {}; T = [tuple(use.setdefault(i, len(use)) for i in I[k * 3:k * 3 + 3]) for k in range(first, first + count)]; at = list(use)
            prims.append({'P': [V[i][:3] for i in at], 'N': [V[i][3:6] for i in at], 'UV': [V[i][6:8] for i in at], 'C': [s['c'][i] for i in at] if s.get('c') else None, 'T': T, 'material': mat})
    ex = json.loads(json.dumps(keep.get('scene_extras') or {})); ex.setdefault('lowpoly', {}).update(id=A.get('id'), name=A.get('name'), tex=A['tex'])
    S = {'name': A.get('name', 'prop'), 'nodes': [{'name': A.get('name', 'prop'), 'mesh': 0, 'parent': None}] + [dict(q, parent=0) for q in A.get('sockets') or []],
         'meshes': [{'name': A.get('name', 'prop'), 'prims': prims}], 'materials': mats, 'extras': ex}
    for key in ('extensionsUsed', 'extensionsRequired'):
        if keep.get(key): S[key] = keep[key]
    return S


def load_viewer(root, aid):
    """the viewer project's animals.js / custom_animals*.js / monsters.js -> (A, texture path)"""
    import glob
    def load(fn):
        s = open(fn, encoding='utf-8').read()
        i = s.index('[', s.index('concat(') if 'concat(' in s else 0); j = s.rindex(']')
        return json.loads(s[i:j + 1])
    files = [os.path.join(root, 'animals.js')] + sorted(glob.glob(os.path.join(root, 'custom_animals*.js'))) + glob.glob(os.path.join(root, 'monsters.js'))
    A = next(a for f in files if os.path.exists(f) for a in load(f) if a['id'] == aid)
    tp = os.path.join(root, 'textures', A['tex'][0] + '.png') if A['tex'] and A['tex'][0] else None
    return A, tp

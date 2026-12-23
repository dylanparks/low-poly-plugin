"""Layers: outfits and gear as LAYERS over one bare, skinned character. CHARACTER-AGNOSTIC: nothing in here names a
character; it works on any skinned glTF in the lowpoly layout (gltf_io) whose rig uses the plugin's bone naming
(root, spine, chest, neck, head, jaw, clav/arm/fore/hand/fingers/thumb_<s>, thigh/shin/foot/toe_<s>, helpers calf, ham,
bic, flx, axl, grip). The rules behind it (what is paint and what is mesh, conforming fit, hanging flaps, anchors,
body hiding, hair rules, budgets) are in skills/lowpoly-characters/references/outfits-and-layers.md.

INTEGRATION (exact steps; this module edits no other file and writes only where it is told to)
 1. Import it: sys.path gets the plugin's lib/ (or set LOWPOLY_LIB), then `from lowpoly import layers`.
 2. The character's own data module (e.g. <character>_layers.py) imports it and holds only data: its LayerSets, its
    Layers (each a Layer(...) with a paint function and/or a make(G) -> Piece / shell builder) and their palettes.
 3. After the base model is final (proportions applied, e.g. stage1/<name>.gltf with its .character.json and tone
    masks beside it), run every built layer in ONE atlas pass (gear and clothing share the free texels):
        G = layers.load_model(base_gltf); used = layers.atlas_used(G)
        paint layer:  layers.render_paint_layer(G, paint, out_dir, id, select=..., clears=...)
        shell layer:  layers.write_shell_layer(G, id, tris, off, out_dir)  (+ a paint layer with select=tris for 'both')
        piece layer:  layers.write_piece_standalone(...); at = layers.place_in_atlas(used, chart);
                      layers.write_piece_atlas(...)
        body hiding:  combos, _ = layers.write_hiding_variants(G, layers, sets, out_dir, hair_tris=...)
                      (one body variant per hiding layer, set as L['variant']; one per set wearing two or more)
    then opts = layers.viewer_options(layers, sets, rel, G) -> the Outfit option + one 'style' option per slot (all
    defaulting to None: the character loads bare), layers.merge_options(character_json, opts, drop_ids), and the
    combos appended to the character file's "style_models".
 4. Rebuild the viewer: python -I <lib>/lowpoly/tools/character_view.py <base.gltf> <out dir>.
 5. Self-test: python lib/lowpoly/layers.py --selftest <base.gltf> <scratch out dir>   (writes only into the out dir;
    exits 1 when a check in it fails; any skinned lowpoly character with a morph target serves as the base)

THE MODEL (what a layer is)
  SLOTS            head, torso, arms, hands, waist, legs, feet, back, weapon_r, weapon_l: at most one layer per slot in
                   a set; the viewer combines one attachment per style option, so a slot is a style option.
  Layer(id, slot, kind, set, label, ...)   a dict (so json and older code read it as one):
     kind 'paint'  an RGBA overlay in the base's UV layout (<id>_overlay.png) + a mask overlay (<id>_mask_overlay.png,
                   black with the overlay's alpha) laid over each tone mask it `clears`, so a skin/hair recolour never
                   tints the cloth; no mesh of its own (the viewer gets a one-triangle stub model, see STUB)
     kind 'mesh'   its own glTF skinned to the base's skeleton (same bone list: that IS the mount), UVs in free atlas
                   texels (<id>_atlas.gltf) + its texels as an overlay; a game-ready copy with its own texture (<id>.gltf)
     kind 'both'   a mesh (usually a SHELL: base triangles copied and pushed off the skin, sharing the base's UVs) and a
                   paint layer over the same texels (the shell and the skin under it show the same cloth)
     hair          the head-slot hair rule: 'keep' (hair untouched), 'hide' (the hair's triangles hidden: a helmet),
                   'capped' (hidden, and the layer's own mesh carries a short capped hair piece), 'clip' (only the hair
                   triangles the layer's `hair_clip(p)` says are inside it hidden: a hood over a crest)
     hide          body hiding for heavy layers (robes, plate): a list of base triangle indices or a predicate
                   hide(G, fi) -> bool; the hidden triangles leave a BODY VARIANT model the Outfit choice swaps in
     clears        which tone options' masks the overlay removes texels from (default: all, i.e. ('*',))
     bone, make, painter, paint, note   as the layer's builder needs
  LayerSet(id, label, layers, weapon_class, note, built)   an outfit: a scout, a warrior, a shaman

API (all metres in the base's bind pose; G is load_model's dict)
  load_model(path) -> G {A, tex, names, J (joints), V (corners: 16 floats), T (tris), M (morph deltas), path, cfg}
  tone_masks(G) -> [(option id, mask path)]       dominant(G, v), bone_family(name), tri_region(G, fi)
  back_z(G, x, y, morph, w, skip)  ray_hits(G, o, d, skip)  skin_point(G, hit)  nearest_skin(G, p, skip, tris)
  offset_from_skin(G, p, off, skip) -> p pushed out to `off` from the nearest skin (poke-through guard)
  skin_like(G, pc, skip, off)       a free Piece's vertices weighted and morphed as the skin nearest them (and pushed off)
  Piece(name, bone)                 a mesh with chart UVs and paint attributes per corner (v, face, quad, corners)
  raster, interp_attr, paint_piece, bleed, coverage, find_free     texels and atlas space
  find_free_contact, place_in_atlas                                contact-point packing (find_free: lowest first)
  piece_model(G, pc, uv_fn, tex_name, extra_morphs, name_prefix)   the skinned glTF layout of a piece
  atlas_used(G, pad) / place_in_atlas(used, chart)                   free atlas rectangles (bottom rows first)
  write_piece_standalone(G, pc, painter, chart, out_dir, name_prefix) / write_piece_atlas(...)
  render_paint_layer(G, paint, out_dir, id, select, region, mirror, clears)   paint(p, n, region) -> rgb | rgba | None
  shell_model(G, tris, off, name) / write_shell_layer(G, id, tris, off, out_dir)   a skin-following shell
  tone_tris(G, mask, thresh, share) / hidden_tris(G, layer, hair_mask, hair_tris) / write_body_variant(G, hidden, out)
  write_hiding_variants(G, layers, sets, out_dir, hair_tris) -> (style_models entries, report)
  write_stub(out_dir)               the one-degenerate-triangle model a paint-only layer attaches
  slot_options(layers, rel, n_masks, default, labels)   the viewer's per-slot style options
  outfit_option(sets, slot_opts, default)    the Outfit option: its choices move the slot options ('sets')
  viewer_options(layers, sets, rel, G), merge_options(char_json, options, drop_ids), layer_records(layers),
  check_sets(layers, sets), tris_where(G, pred), join_for_preview(G, parts, overlays, out, base_model, morph)
  selftest(base_gltf, out_dir)

FIT (a worn piece copies the skin under it, so it moves WITH the skin and needs no clearance to stay out of it)
  conform(G, pc, ids, off, skip, tris, remap, weights, morphs)   each vertex onto the nearest skin + normal * off(i),
                                    taking that skin point's weights and every morph delta; mirrored pairs stay mirrored
  morph_clear(G, pc, ids, off, tris, morphs)   a conformed piece's morph deltas pushed out where a body morph grows skin
                                    the piece was not conformed to (a muscular trapezius under a hood's nape)
  hang_rigid(G, pc, rows, bone, clear, tris)   a flap hung from a seated root row, every lower row rigid on one bone
                                    (the pelvis), kept `clear` off the bind and morphed skin: a raised thigh passes beside it
  rigid_morph(G, pc, bones, ids)    a rigid piece rides the mean morph shift of the skin on `bones`
  trunk_strap_weights(G, p, wj)     a strap over the trunk: chest above, root at the hip end, linear between, no spine
  merge_wj, mirror_bone, mirror_wj, sym_wj     weight-list helpers (a symmetric piece averages a point and its mirror)

WORN PAINT (paint helpers for primitive, hand-applied pigment)
  worn_pigment(p, d, s, q, form, col, col_dk, ...)   pigment rubbed on by hand: ragged edge, uneven loading, dry-brush
                                    streaks, rubbed-off patches, worn off high points, thinner in creases, cracked where thick
  smudged(dfun, p2, drag, p3)       a stroke's distance smeared back along a drag direction; crack(p); over(base, top)

ANCHORS (the implementation is lowpoly/anchor.py, re-exported here with G-aware wrappers). Anything attached to the body
or to another piece is attached at ALL its base points, by declaration, and a check proves it in every frame:
  anchor(pc, id, base, parent='skin', parent_parts=None, body=None, depth=SEAT_DEPTH, carry='rigid', weights=None,
         parent_tris=None)            declare: part `id` of piece pc touches `parent` at every vertex of `base` (position
                                      indices; a list of lists = several contact groups). parent: 'skin', 'self' (a sub-part
                                      of pc named in parent_parts) or another piece's name
  seat(G, pc, parents=None, ids=None) -> report    run AFTER the parent is final: each base vertex goes onto the parent
                                      surface sunk `depth` (1.5 mm) along its normal and takes the parent's interpolated
                                      weights and every morph delta there; the body follows rigidly (or blended).
                                      parents = {piece name: Piece} for piece parents; the skin is G's
  skin_surface(G, tris=None), piece_surface(pc, parts=None)   the parent surfaces seat uses
  write_piece_atlas writes <piece>_atlas.anchors.json beside the piece (its face parts and anchors, glTF corner
  indices); joined_anchors(info, names, atlas_paths, out_json, held) writes a joined model's sidecar, and
  check_anchors(joined_gltf) runs the anchor check (signed distance <= 0.5 mm at the bind and every frame of every clip)
  and the orphan check (every connected component grounded: linked to the skin, an anchored part or a held part's grip
  by a chain of components each within 2 mm of the next)
  Worked examples (a spike on an arm wrap, a feather in a headdress band): skills/lowpoly-characters/references/
  outfits-and-layers.md, "Anchors".

SUPERSAMPLED PAINT. render_paint_layer and paint_piece paint each texel once at its centre, then again at
AA x AA sub-points (a sheared grid over the texel's footprint on its triangle) wherever a neighbour's centre differs by
more than AA_EDGE in any channel, and average them in linear light (alpha weighted). Every painted line is anti-aliased
without touching the painters; aa=1 turns it off per call.

THE VIEWER (character_view.py + character_page.html, read 2026-12-17; what it can and cannot do)
  - A 'style' choice's 'attach' {model, overlay, mask_overlays} is joined to the mesh; every picked choice's attach is
    joined, so per-slot options combine. 'attach' needs a model: a paint-only layer attaches STUB (one zero-area triangle).
  - A choice's 'sets' {option id: value} moves other options: the Outfit option's choices set every slot option.
    (The page updates the values and the model, but not the slot rows' highlighted card: a viewer gap.)
  - A choice's 'model' replaces the whole mesh, texture and tone masks, but only when it is the ONE non-default choice
    with a model; else a 'style_models' entry must name the exact combination. So a hiding layer's body variant sits
    on its own slot choice, every default is None, and a set wearing two hiding layers gets a style_models entry
    (other mixes of two hiding layers show the plain base: a viewer limit, not a game one).
  - At most two tone masks are used (the first two tone options); mask_overlays are in that order.
  - No mount-to-bone: a mesh layer is a skinned glTF with the same bone list (weights 1.0 to one bone = rigid mount).
  - No per-layer triangle hiding at runtime: hiding is baked into a body variant model.
"""
import base64, json, math, os, shutil, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.environ.get('LOWPOLY_LIB') or os.path.dirname(HERE))
from lowpoly import gltf_io  # noqa: E402
from lowpoly import anchor as _anchor  # noqa: E402  (anchors, seat and their check)
from PIL import Image  # noqa: E402

AA = 4                     # supersampling: AA x AA sub-samples per texel where the paint changes
AA_EDGE = 6                # a texel is supersampled when a neighbour's centre differs by more than this (0-255, any channel)


# ------------------------------------------------------------------ small maths
def add(a, b): return tuple(a[i] + b[i] for i in range(3))
def sub(a, b): return tuple(a[i] - b[i] for i in range(3))
def mul(a, s): return tuple(a[i] * s for i in range(3))
def dot(a, b): return sum(a[i] * b[i] for i in range(3))
def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def norm(a):
    l = math.sqrt(dot(a, a)) or 1.0; return mul(a, 1.0 / l)
def lerp(a, b, t): return tuple(a[i] + (b[i] - a[i]) * t for i in range(len(a)))
def clamp(x, a=0.0, b=1.0): return a if x < a else b if x > b else x
def smooth(e0, e1, x):
    t = clamp((x - e0) / (e1 - e0)); return t * t * (3 - 2 * t)


def h3(ix, iy, iz):
    n = (ix * 374761393 + iy * 668265263 + iz * 2147483647) & 0xFFFFFFFF
    n = (n ^ (n >> 13)) * 1274126177 & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0


def vnoise(p, f):
    """value noise 0..1 at point p (any dimension up to 3), frequency f per metre"""
    q = [c * f for c in p] + [0.0] * (3 - len(p)); i = [math.floor(c) for c in q]; t = [c - k for c, k in zip(q, i)]
    t = [c * c * (3 - 2 * c) for c in t]; out = 0.0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (t[0] if dx else 1 - t[0]) * (t[1] if dy else 1 - t[1]) * (t[2] if dz else 1 - t[2])
                out += w * h3(i[0] + dx, i[1] + dy, i[2] + dz)
    return out


def mix(c0, c1, t): return tuple(c0[k] + (c1[k] - c0[k]) * t for k in range(3))


# ------------------------------------------------------------------ the base model: skeleton, skin, morphs
def load_model(path):
    """any skinned lowpoly glTF: its layout A, texture, bone names, joints J (from the inverse binds), corners V (16
    floats: position, normal, uv, weights, joints), triangles T, morph deltas M, and its .character.json if present"""
    A, tex = gltf_io.read_gltf(path)
    names = A['bones']; J = {n: tuple(-c for c in A['inv'][i * 7 + 4:i * 7 + 7]) for i, n in enumerate(names)}
    s = A['subs'][0]; raw = base64.b64decode(s['v']); V = [struct.unpack_from('<16f', raw, k * 64) for k in range(len(raw) // 64)]
    I = struct.unpack('<%dH' % (len(base64.b64decode(s['i'])) // 2), base64.b64decode(s['i']))
    T = [I[3 * k:3 * k + 3] for k in range(len(I) // 3)]
    M = {}
    for m in s.get('morphs', []):
        d = struct.unpack('<%df' % (3 * len(V)), base64.b64decode(m['d'])); M[m['name']] = [d[3 * k:3 * k + 3] for k in range(len(V))]
    tex = tex if isinstance(tex, str) else (tex[0] if tex else None)
    cj = os.path.splitext(path)[0] + '.character.json'
    cfg = json.load(open(cj, encoding='utf-8')) if os.path.exists(cj) else {'options': []}
    return {'A': A, 'tex': tex, 'names': names, 'J': J, 'V': V, 'T': T, 'M': M, 'path': os.path.abspath(path), 'cfg': cfg}


def tone_masks(G):
    """the tone and color options' (id, mask path) in the character file's order (the viewer uses the first six)"""
    d = os.path.dirname(G['path'])
    return [(o['id'], os.path.join(d, o['mask']) if o.get('mask') else None) for o in G['cfg']['options'] if o.get('type') in ('tone', 'color')]


def dominant(G, v):
    """a corner's heaviest bone's name"""
    k = max(range(4), key=lambda k: v[8 + k]); return G['names'][int(round(v[12 + k]))]


def bone_family(name): return name[:-2] if name.endswith(('_L', '_R')) else name


ARM_BONES = ('arm', 'fore', 'hand', 'fingers', 'fingers2', 'thumb', 'thumb2', 'thumb3', 'bic', 'flx', 'grip')
TORSO_BONES = ('root', 'spine', 'chest', 'clav_L', 'clav_R', 'axl_L', 'axl_R')
LIMB_AND_HEAD_BONES = ARM_BONES + ('head', 'jaw', 'thigh', 'shin', 'foot', 'toe', 'calf', 'ham')
REGION_OF_FAMILY = {'head': 'head', 'jaw': 'head', 'neck': 'body', 'root': 'body', 'spine': 'body', 'chest': 'body',
                    'clav': 'body', 'axl': 'body', 'arm': 'arm', 'fore': 'arm', 'bic': 'arm', 'flx': 'arm',
                    'hand': 'hand', 'fingers': 'hand', 'fingers2': 'hand', 'thumb': 'hand', 'thumb2': 'hand',
                    'thumb3': 'hand', 'grip': 'hand', 'thigh': 'leg', 'shin': 'leg', 'calf': 'leg', 'ham': 'leg',
                    'foot': 'foot', 'toe': 'foot'}


def tri_region(G, fi):
    """a triangle's body region from its corners' heaviest bones (majority): head, body, arm, hand, leg, foot. A build
    that knows its own charts (region_of_tri) can pass a list instead (render_paint_layer's `region`)"""
    rs = [REGION_OF_FAMILY.get(bone_family(dominant(G, G['V'][i])), 'body') for i in G['T'][fi]]
    return max(set(rs), key=lambda r: (rs.count(r), r))


def tri_centroid(G, fi): return mul(add(add(G['V'][G['T'][fi][0]][:3], G['V'][G['T'][fi][1]][:3]), G['V'][G['T'][fi][2]][:3]), 1 / 3)


def back_z(G, x, y, morph=None, w=1.0, skip=ARM_BONES):
    """the skin's back-most surface (smallest z) at (x, y), the `skip` bone families left out; None off the body"""
    best = None
    for f in G['T']:
        if any(dominant(G, G['V'][i]).rsplit('_', 1)[0] in skip for i in f): continue
        P = []
        for i in f:
            p = G['V'][i][:3]
            if morph: d = G['M'][morph][i]; p = (p[0] + w * d[0], p[1] + w * d[1], p[2] + w * d[2])
            P.append(p)
        (x0, y0, z0), (x1, y1, z1), (x2, y2, z2) = P
        den = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        if abs(den) < 1e-12: continue
        a = ((y1 - y2) * (x - x2) + (x2 - x1) * (y - y2)) / den; b = ((y2 - y0) * (x - x2) + (x0 - x2) * (y - y2)) / den; c = 1 - a - b
        if a < -1e-6 or b < -1e-6 or c < -1e-6: continue
        z = a * z0 + b * z1 + c * z2
        if best is None or z < best: best = z
    return best


def ray_hits(G, o, dvec, skip=LIMB_AND_HEAD_BONES):
    """every hit of the ray o + t d (t > 0) on the skin, nearest first: (t, triangle, barycentrics), triangles whose
    corners are mostly on a skipped bone left out"""
    out = []
    for fi, f in enumerate(G['T']):
        if sum(dominant(G, G['V'][i]).rsplit('_', 1)[0] in skip or dominant(G, G['V'][i]) in skip for i in f) >= 2: continue
        a, b, c = (G['V'][i][:3] for i in f)
        e1, e2 = sub(b, a), sub(c, a); pv = cross(dvec, e2); det = dot(e1, pv)
        if abs(det) < 1e-12: continue
        tv = sub(o, a); u = dot(tv, pv) / det
        if u < -1e-6 or u > 1 + 1e-6: continue
        qv = cross(tv, e1); v = dot(dvec, qv) / det
        if v < -1e-6 or u + v > 1 + 1e-6: continue
        t = dot(e2, qv) / det
        if t > 0: out.append((t, fi, (1 - u - v, u, v)))
    return sorted(out)


def skin_point(G, hit):
    """position, normal, weights and morph deltas of the skin at a hit (t, triangle, barycentrics)"""
    _, fi, w = hit; f = G['T'][fi]
    p = tuple(sum(w[k] * G['V'][f[k]][j] for k in range(3)) for j in range(3))
    n = norm(tuple(sum(w[k] * G['V'][f[k]][3 + j] for k in range(3)) for j in range(3)))
    acc = {}
    for k in range(3):
        v = G['V'][f[k]]
        for q in range(4):
            if v[8 + q] > 0: b = G['names'][int(round(v[12 + q]))]; acc[b] = acc.get(b, 0.0) + w[k] * v[8 + q]
    top = sorted(acc.items(), key=lambda x: -x[1])[:4]; tot = sum(x for _, x in top)
    wj = [(b, x / tot) for b, x in top]
    D = {m: tuple(sum(w[k] * G['M'][m][f[k]][j] for k in range(3)) for j in range(3)) for m in G['M']}
    return p, n, wj, D


def closest_on_tri(p, a, b, c):
    """the closest point to p on triangle abc and its barycentrics (Ericson's region test)"""
    ab, ac, ap = sub(b, a), sub(c, a), sub(p, a); d1, d2 = dot(ab, ap), dot(ac, ap)
    if d1 <= 0 and d2 <= 0: return a, (1.0, 0.0, 0.0)
    bp = sub(p, b); d3, d4 = dot(ab, bp), dot(ac, bp)
    if d3 >= 0 and d4 <= d3: return b, (0.0, 1.0, 0.0)
    vc = d1 * d4 - d3 * d2
    if vc <= 0 and d1 >= 0 and d3 <= 0:
        v = d1 / (d1 - d3); return add(a, mul(ab, v)), (1 - v, v, 0.0)
    cp = sub(p, c); d5, d6 = dot(ab, cp), dot(ac, cp)
    if d6 >= 0 and d5 <= d6: return c, (0.0, 0.0, 1.0)
    vb = d5 * d2 - d1 * d6
    if vb <= 0 and d2 >= 0 and d6 <= 0:
        w = d2 / (d2 - d6); return add(a, mul(ac, w)), (1 - w, 0.0, w)
    va = d3 * d6 - d5 * d4
    if va <= 0 and (d4 - d3) >= 0 and (d5 - d6) >= 0:
        w = (d4 - d3) / ((d4 - d3) + (d5 - d6)); return add(b, mul(sub(c, b), w)), (0.0, 1 - w, w)
    den = 1.0 / (va + vb + vc); v, w = vb * den, vc * den
    return add(a, add(mul(ab, v), mul(ac, w))), (1 - v - w, v, w)


def nearest_skin(G, p, skip=(), tris=None):
    """the skin point nearest p: (point, normal, weights, morph deltas, triangle, distance); `skip` bone families and
    `tris` (an index subset) narrow the search (a loincloth never takes a hand's weights)"""
    best = None
    for fi in (tris if tris is not None else range(len(G['T']))):
        f = G['T'][fi]
        if skip and sum(bone_family(dominant(G, G['V'][i])) in skip for i in f) >= 2: continue
        q, w = closest_on_tri(p, *(G['V'][i][:3] for i in f)); d = math.dist(p, q)
        if best is None or d < best[0]: best = (d, fi, w)
    d, fi, w = best
    q, n, wj, D = skin_point(G, (0.0, fi, w))
    return q, n, wj, D, fi, d


def offset_from_skin(G, p, off, skip=(), tris=None):
    """p pushed out along the nearest skin normal until it is at least `off` in front of the skin (poke-through guard);
    returns (p', the push length)"""
    q, n, _, _, _, _ = nearest_skin(G, p, skip, tris); h = dot(sub(p, q), n)
    if h >= off: return tuple(p), 0.0
    return add(p, mul(n, off - h)), off - h


def morph_clear(G, pc, ids, off, tris=None, morphs=None):
    """A conformed piece copies the morph deltas of the skin point nearest it in the BIND
    pose; where a body morph grows a part of the skin the piece was not conformed to (the muscular trapezius under a hood's
    nape, built over the skull's triangles), the morphed skin comes up through it. For every morph (default: all of the
    base's) and every vertex in `ids`: the vertex with its own delta against the MORPHED skin (`tris`, default all), and
    where it stands less than off(i) (metres; a number is taken as constant) in front of the morphed surface (signed along
    the morphed triangle's normal), its delta is pushed out along that normal to off(i). Positions (bind) and weights are
    untouched. Returns {morph: (vertices pushed, largest push m)}"""
    offf = off if callable(off) else (lambda i, _o=off: _o)
    V, T = G['V'], G['T']; tris = list(range(len(T))) if tris is None else list(tris); rep = {}
    for m in (morphs or list(G['M'])):
        Dm = G['M'][m]; Vm = [tuple(V[k][j] + Dm[k][j] for j in range(3)) for k in range(len(V))]
        tn = {}
        for fi in tris:
            a, b_, c = (Vm[k] for k in T[fi]); n = cross(sub(b_, a), sub(c, a)); L = math.sqrt(dot(n, n))
            if L > 1e-12: tn[fi] = mul(n, 1.0 / L)
        pushed, big = 0, 0.0
        for i in ids:
            d0 = pc.D.get(m, {}).get(i, (0.0, 0.0, 0.0)); p = add(pc.P[i], d0); best = None
            for fi in tn:
                q, _ = closest_on_tri(p, *(Vm[k] for k in T[fi])); d = math.dist(p, q)
                if best is None or d < best[0]: best = (d, q, fi)
            if best is None: continue
            h = dot(sub(p, best[1]), tn[best[2]]); o = offf(i)
            if h < o:
                pc.D.setdefault(m, {})[i] = add(d0, mul(tn[best[2]], o - h)); pushed += 1; big = max(big, o - h)
        rep[m] = (pushed, round(big, 4))
    return rep


def skin_like(G, pc, skip=(), off=None, tris=None):
    """a free Piece follows the skin: every vertex without explicit weights takes the weights and morph deltas of the
    skin point nearest it (and, with `off`, is first pushed off the skin). For cloth that should bend with the body (a
    loincloth flap, a hood's rim, a mantle); a rigid piece (a blade) keeps weights 1.0 to its bone instead"""
    pushed = []
    for i in range(len(pc.P)):
        if i in pc.WJ: continue
        if off is not None:
            p2, h = offset_from_skin(G, pc.P[i], off, skip, tris); pc.P[i] = p2; pushed.append(h)
        _, _, wj, D, _, _ = nearest_skin(G, pc.P[i], skip, tris); pc.WJ[i] = wj
        for m in G['M']: pc.D.setdefault(m, {})[i] = D[m]
    return {'pushed': len([h for h in pushed if h > 0]), 'max_push': round(max(pushed or [0.0]), 4)}


# ------------------------------------------------------------------ the fit: a worn piece copies the skin under it
# Clothing pushed off the skin by a clearance (2-5 cm, to stop crossings in motion) splays like fins and stands off the
# neck as a ring. Copying the skin instead (the point, its weights and its morph deltas) makes the piece move WITH the
# skin, so it needs only a small offset: 3-6 mm for cloth, bands, wraps, collars and caps; 6-10 mm for fur and pads.
# What hangs (hem strips, flaps, fetishes, feathers) hangs from a root row that sits flush.
def mirror_bone(b):
    """a bone's mirror name (arm_L <-> arm_R); a midline bone is its own"""
    return (b[:-2] + ('_R' if b.endswith('_L') else '_L')) if b.endswith(('_L', '_R')) else b


def merge_wj(wj, keep=4):
    """a weight list with each bone once, the `keep` heaviest, normalised to 1"""
    out = {}
    for b, w in wj: out[b] = out.get(b, 0.0) + w
    top = sorted(((b, w) for b, w in out.items() if w > 1e-6), key=lambda x: -x[1])[:keep]
    tot = sum(w for _, w in top) or 1.0
    return [(b, w / tot) for b, w in top]


def mirror_wj(wj): return [(mirror_bone(b), w) for b, w in wj]


def sym_wj(wj, wj_mirror_side):
    """the weights at a point averaged with the mirror image of the weights at its mirrored point (a symmetric piece)"""
    return merge_wj([(b, 0.5 * w) for b, w in wj] + [(b, 0.5 * w) for b, w in mirror_wj(wj_mirror_side)])


def conform(G, pc, ids, off, skip=(), tris=None, remap=None, weights=True, morphs=True, iters=3):
    """the FIT. Each vertex in `ids` goes onto the nearest skin (`skip` bone families and `tris` narrow the search) plus
    the skin normal times off(i) (metres; a number is taken as constant), iterated `iters` times so it settles on curved
    skin; with `weights` / `morphs` it takes that skin point's interpolated weights (through remap(bone) -> bone, e.g. jaw
    -> head for a hood) and EVERY morph delta, so the piece follows every clip and body type as the skin does. Mirrored
    pairs (x and -x within 1e-5) stay exact mirrors; a midline vertex stays on x = 0 with both sides' weights averaged.
    Returns {'n', 'move_max', 'move_mean'} (metres)"""
    offf = off if callable(off) else (lambda i, _o=off: _o)
    ids = list(ids); at = {_pos_key(pc.P[i]): i for i in ids}; P0 = {i: pc.P[i] for i in ids}; res = {}; moves = []
    for i in sorted(ids, key=lambda i: -P0[i][0]):                 # +x first, so a -x vertex can copy its twin
        p0 = P0[i]
        if p0[0] < -1e-6:
            j = at.get(_pos_key((-p0[0], p0[1], p0[2])))
            if j is not None and j in res:
                q, wj, D = res[j]
                res[i] = ((-q[0], q[1], q[2]), mirror_wj(wj), {m: (-d[0], d[1], d[2]) for m, d in D.items()}); continue
        p = p0
        for _ in range(iters):
            sq, n, wj, D, _fi, _d = nearest_skin(G, p, skip, tris)
            p = add(sq, mul(n, offf(i)))
        if remap: wj = merge_wj([(remap(b), w) for b, w in wj])
        if abs(p0[0]) <= 1e-6:
            p = (0.0, p[1], p[2]); wj = merge_wj([(b, 0.5 * w) for b, w in wj] + [(b, 0.5 * w) for b, w in mirror_wj(wj)])
            D = {m: (0.0, d[1], d[2]) for m, d in D.items()}
        res[i] = (p, wj, D)
    for i, (p, wj, D) in res.items():
        moves.append(math.dist(P0[i], p)); pc.P[i] = p
        if weights: pc.WJ[i] = list(wj)
        if morphs:
            for m in G['M']: pc.D.setdefault(m, {})[i] = D[m]
    return {'n': len(res), 'move_max': round(max(moves or [0.0]), 4), 'move_mean': round(sum(moves) / max(1, len(moves)), 4)}


def rigid_morph(G, pc, bones, ids=None):
    """a rigid piece (a pad, a plate) rides with the mean morph shift of the skin vertices whose heaviest bone is in
    `bones`, so it moves out with a growing muscle instead of sinking into it"""
    vs = [i for i, v in enumerate(G['V']) if dominant(G, v) in bones]
    for m, d in G['M'].items():
        mv = mul(tuple(sum(d[i][k] for i in vs) for k in range(3)), 1.0 / max(1, len(vs)))
        for i in (range(len(pc.P)) if ids is None else ids): pc.D.setdefault(m, {})[i] = mv


def hang_rigid(G, pc, rows, bone='root', clear=0.014, tris=None, morph=True):
    """a FLAP hung from a flush root row and rigid on one bone below it: a breechcloth or a fur flap at the pelvis, a
    tabard's lower half. rows: lists of position ids, rows[0] the root row (left as it is: conformed or seated in its
    band, with the skin's weights). Every vertex of the lower rows takes {bone: 1.0} and the root row's mean morph deltas,
    and is pushed out along the nearest bind skin's normal until it stands at least `clear` in front of it; with `morph`,
    morph_clear then keeps it `clear` off every morphed skin too. `tris` narrows the skin it clears (the legs and pelvis).
    WHY (measured in the pelvis's frame over a run, a crouch and an attack): the crotch skin within about 2.5 cm of the
    midline barely moves, while a raised thigh sweeps its top 15-25 cm forward of the bind just beside it. A panel that
    spans both thighs below the crotch with its rows shared between the thighs (0.4 thigh_L + 0.4 thigh_R) collapses
    back into the groin when they swing apart, and its upper rows ride up into the belly; slitting it into one tab per
    thigh is worse (a whole thigh share lifts the tab into the belly). Weights cannot fix it; a narrow flap rigid on
    the pelvis, which the thighs pass beside, does: new crossings in the run went 71 -> 14 on a muscular body.
    Returns {'n', 'pushed', 'max_push', 'morph_clear'}"""
    if bone not in G['names']: raise ValueError('hang_rigid: no bone %r in the base' % bone)
    root = list(rows[0]); low = [i for r in rows[1:] for i in r]
    mean_d = {m: mul(tuple(sum(pc.D.get(m, {}).get(i, (0.0, 0.0, 0.0))[k] for i in root) for k in range(3)),
                     1.0 / max(1, len(root))) for m in G['M']}
    pushes = []
    for i in low:
        p2, h = offset_from_skin(G, pc.P[i], clear, tris=tris); pc.P[i] = p2; pushes.append(h)
        pc.WJ[i] = [(bone, 1.0)]
        for m in G['M']: pc.D.setdefault(m, {})[i] = mean_d[m]
    mc = morph_clear(G, pc, low, clear, tris) if morph and G['M'] else {}
    return {'n': len(low), 'pushed': len([h for h in pushes if h > 0]), 'max_push': round(max(pushes or [0.0]), 4),
            'morph_clear': mc}


def trunk_strap_weights(G, p, wj):
    """a strap or baldric over the trunk: CHEST above the lower chest and ROOT at its hip end (the root joint's height),
    blended linearly between the two over the belly, never the spine; a clavicle share the skin has there (over the
    shoulder) is kept, at most 0.5. wj: the skin's weights at p. WHY: skinned as the skin under it, a strap's stations
    across the belly fold took spine weight and cut into the belly and pelvis as the trunk pitched forward (stretch
    1.7-2.1); with this rule 1.2-1.3. A smoothstep over the belt-to-navel band alone put a 0.3 -> 1.0 chest jump on a 4 cm
    edge (2.05x in an attack): keep the blend linear and spread over the belly"""
    J = G['J']; yb = J['root'][1]; yn = J['spine'][1] + 0.6 * (J['chest'][1] - J['spine'][1])
    c = clamp((p[1] - yb) / (yn - yb))
    clav = [(bn, w) for bn, w in wj if bn.startswith('clav_')]; cs = min(0.5, sum(w for _, w in clav))
    out = {}
    for bn, w in clav: out[bn] = out.get(bn, 0.0) + w * cs / max(1e-9, sum(w_ for _, w_ in clav))
    out['chest'] = out.get('chest', 0.0) + (1 - cs) * c
    if c < 1.0: out['root'] = out.get('root', 0.0) + (1 - cs) * (1 - c)
    return [(bn, w) for bn, w in out.items() if w > 1e-6]


# ------------------------------------------------------------------ worn paint: pigment rubbed on by hand
def crack(p, f=420.0):
    """thin cell-edge cracks (0..1) in thick dried pigment; f cells per metre"""
    q = [c * f for c in p]; i = [math.floor(c) for c in q]; d1 = d2 = 9.0
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                c = (i[0] + dx, i[1] + dy, i[2] + dz)
                o = (c[0] + h3(*c), c[1] + h3(c[0] + 31, c[1], c[2]), c[2] + h3(c[0], c[1] + 57, c[2]))
                d = math.dist(q, o)
                if d < d1: d1, d2 = d, d1
                elif d < d2: d2 = d
    return 1.0 - smooth(0.0, 0.09, d2 - d1)


def worn_pigment(p, d, s, q, form, col, col_dk, amax=0.95, rub=0.65, dry=1.0):
    """pigment rubbed on by hand (war paint, ochre, soot), not a clean decal. d: signed distance to the stroke's shape
    (metres, < 0 inside), evaluated at the smudged point (smudged()); (s, q): metres along / across the stroke (dry-brush
    streaks run along it); form: the painted muscle form there (-1 crease .. +1 high point: high points rub off,
    creases take less); rub: how much the rubbed-off patches take; dry: the dry-brush breakup's strength. A ragged,
    fingered edge; uneven loading; darker and cracked where it lies thick. Returns (rgb, alpha) or None"""
    d += 0.0011 * (vnoise(p, 330) - 0.5) + 0.0006 * (vnoise(p, 1100) - 0.5)
    cov = smooth(0.0008, -0.0008, d)
    if cov <= 0.0: return None
    dens = 0.78 + 0.22 * vnoise(p, 90)
    streak = vnoise((s * 45.0, q * 760.0, 3.7), 1.0)
    edge = 1.0 - smooth(-0.0045, -0.0010, d)
    dens *= 1.0 - dry * (0.52 - 0.36 * edge) * smooth(0.34, 0.66, 1.0 - streak)
    dens *= 1.0 - rub * smooth(0.64, 0.80, vnoise(add(p, (7.1, 0, 0)), 38))
    dens *= 1.0 - 0.25 * smooth(0.35, 0.80, form)
    dens *= 1.0 - 0.40 * smooth(-0.40, -0.85, form)
    dens = clamp(dens)
    a = amax * cov * dens
    if a < 0.02: return None
    c = mix(col, col_dk, 0.55 * smooth(0.55, 0.95, dens) + 0.25 * vnoise(p, 520))
    if dens > 0.62:
        k = crack(p) * smooth(0.62, 0.85, dens)
        a *= 1.0 - 0.65 * k; c = mix(c, col_dk, 0.3 * k)
    return c, a


def smudged(dfun, p2, drag, p3):
    """a stroke's distance dfun(p2) at a 2D point, and at the point dragged back along `drag` (2D metres, scaled by
    noise at the 3D point p3): the smear a finger leaves in wet pigment. Returns (d, smear weight)"""
    d0 = dfun(p2)
    k = smooth(0.35, 0.85, vnoise(p3, 60))
    if k <= 0.0: return d0, 0.0
    d1 = dfun((p2[0] - drag[0] * k, p2[1] - drag[1] * k))
    return (d1, 0.45) if d1 < d0 else (d0, 0.0)


def over(base, top):
    """(rgb, a) over (rgb, a) -> (rgb, a), straight alpha; None is empty"""
    if top is None: return base
    if base is None: return top
    (cb, ab), (ct, at) = base, top
    a = at + ab * (1.0 - at)
    if a <= 0: return None
    return tuple((ct[k] * at + cb[k] * ab * (1.0 - at)) / a for k in range(3)), a


# ------------------------------------------------------------------ a piece: faces with smoothing groups and chart UVs
class Piece:
    """a layer's mesh: positions in the base's bind pose, faces with smoothing groups, chart UVs in texels, a paint
    attribute (kind, x, y) per corner. Rigid on `bone` (weight 1.0) unless a vertex has its own weights in WJ"""
    def __init__(self, name, bone):
        self.name, self.bone = name, bone
        self.P = []            # positions (bind)
        self.D = {}            # morph name -> per-position delta
        self.F = []            # (pos indices, group, [chart uv px], [paint attrs], part)
        self.WJ = {}           # position -> [(bone name, weight)]: a skinned part (a strap); default: 1.0 to self.bone

    def v(self, p, wj=None):
        self.P.append(tuple(p))
        if wj: self.WJ[len(self.P) - 1] = wj
        return len(self.P) - 1

    def face(self, ids, group, uvs, attrs, part, inside):
        """a triangle, wound outward: its normal points away from `inside`"""
        a, b, c = (self.P[i] for i in ids)
        n = cross(sub(b, a), sub(c, a)); cen = mul(add(add(a, b), c), 1 / 3)
        if dot(n, sub(cen, inside)) < 0: ids, uvs, attrs = ids[::-1], uvs[::-1], attrs[::-1]
        self.F.append((tuple(ids), group, list(uvs), list(attrs), part))

    def quad(self, ids, group, uvs, attrs, part, inside):
        self.face(ids[:3], group, uvs[:3], attrs[:3], part, inside)
        self.face((ids[0], ids[2], ids[3]), group, (uvs[0], uvs[2], uvs[3]), (attrs[0], attrs[2], attrs[3]), part, inside)

    def corners(self):
        """smooth normals per (position, group); corners deduplicated by position, group and uv"""
        acc = {}
        for ids, g, _, _, _ in self.F:
            a, b, c = (self.P[i] for i in ids); n = cross(sub(b, a), sub(c, a))
            for i in ids: acc[(i, g)] = add(acc.get((i, g), (0, 0, 0)), n)
        C, key, tris = [], {}, []
        for ids, g, uvs, attrs, part in self.F:
            t = []
            for i, uv in zip(ids, uvs):
                k = (i, g, round(uv[0], 4), round(uv[1], 4))
                if k not in key: key[k] = len(C); C.append((i, norm(acc[(i, g)]), uv))
                t.append(key[k])
            tris.append(tuple(t))
        return C, tris


# ------------------------------------------------------------------ texels: rasterize triangles, paint from interpolants
def raster(tri_uv, W, H):
    """texel centres inside a triangle (pixel coords), with barycentrics; a half texel of slack so edges are covered"""
    (x0, y0), (x1, y1), (x2, y2) = tri_uv
    den = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
    if abs(den) < 1e-9: return
    for py in range(max(0, int(min(y0, y1, y2)) - 1), min(H, int(max(y0, y1, y2)) + 2)):
        for px in range(max(0, int(min(x0, x1, x2)) - 1), min(W, int(max(x0, x1, x2)) + 2)):
            x, y = px + 0.5, py + 0.5
            a = ((y1 - y2) * (x - x2) + (x2 - x1) * (y - y2)) / den; b = ((y2 - y0) * (x - x2) + (x0 - x2) * (y - y2)) / den
            c = 1 - a - b
            if min(a, b, c) >= -0.35 / max(1.0, math.sqrt(abs(den))): yield px, py, (a, b, c)


def bary_at(tri_uv, x, y):
    """the barycentrics of the point (x, y) (texel units) on a uv triangle, clamped onto it and renormalised (an edge
    sample reads its own face); None for a degenerate triangle"""
    (x0, y0), (x1, y1), (x2, y2) = tri_uv
    den = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
    if abs(den) < 1e-9: return None
    a = ((y1 - y2) * (x - x2) + (x2 - x1) * (y - y2)) / den; b = ((y2 - y0) * (x - x2) + (x0 - x2) * (y - y2)) / den
    w = [clamp(a, 0, 1), clamp(b, 0, 1), clamp(1 - a - b, 0, 1)]; s = sum(w) or 1.0
    return [c / s for c in w]


_S2L = [((i / 255 + 0.055) / 1.055) ** 2.4 if i / 255 > 0.04045 else i / 255 / 12.92 for i in range(256)]


def _l2s(x):
    x = clamp(x, 0.0, 1.0); return 255 * (1.055 * x ** (1 / 2.4) - 0.055 if x > 0.0031308 else 12.92 * x)


def aa_offsets(n):
    """n x n sub-sample offsets in [0, 1)^2 on a sheared grid: every sample has its own column and row (n-rooks), so a
    near-horizontal or near-vertical edge still gets n*n coverage levels"""
    return [((i + (j + 0.5) / n) / n, (j + (i + 0.5) / n) / n) for j in range(n) for i in range(n)]


def aa_average(samples):
    """the mean of rgba samples (None = uncovered) in linear light, alpha weighted: returns rgba 0-255 or None"""
    acc = [0.0, 0.0, 0.0]; aw = 0.0
    for c in samples:
        if c is None: continue
        a = c[3] / 255.0
        if a <= 0: continue
        for k in range(3): acc[k] += a * _S2L[int(round(clamp(c[k], 0, 255)))]
        aw += a
    if aw <= 0: return None
    alpha = aw / len(samples)
    return tuple(int(round(_l2s(acc[k] / aw))) for k in range(3)) + (int(round(255 * alpha)),)


def aa_edges(cols, thresh):
    """the texels whose colour (rgba, (0, 0, 0, 0) when uncovered) differs from one of their 8 neighbours' by more than
    thresh in any channel: where supersampling changes anything"""
    out = set()
    for (x, y), c in cols.items():
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                if not (dx or dy): continue
                d = cols.get((x + dx, y + dy))
                if d is not None and max(abs(c[k] - d[k]) for k in range(4)) > thresh:
                    out.add((x, y)); out.add((x + dx, y + dy)); break
            else: continue
            break
    return out


def interp_attr(attrs, w):
    """attrs: 3 tuples (kind, x, y); kind from the heaviest corner, numbers blended"""
    kind = attrs[max(range(3), key=lambda i: w[i])][0]
    return (kind, sum(w[i] * attrs[i][1] for i in range(3)), sum(w[i] * attrs[i][2] for i in range(3)))


def paint_piece(pc, painter, size, scale, origin=(0, 0), aa=None):
    """paint a piece's chart: an RGBA image of `size`, the chart's texels at `scale` from `origin` (texels).
    Supersampled: every texel at its centre, then at aa x aa sub-points over its footprint wherever a
    neighbour differs (AA, AA_EDGE), averaged in linear light; aa=1 is the old single sample"""
    aa = AA if aa is None else aa
    W, H = size; img = Image.new('RGBA', (W, H), (0, 0, 0, 0)); px = img.load(); got = set(); own = {}; cols = {}
    for ids, g, uvs, attrs, part in pc.F:
        tuv = [(origin[0] + u * scale, origin[1] + v * scale) for u, v in uvs]
        for x, y, w in raster(tuv, W, H):
            w = [clamp(c, 0, 1) for c in w]; sw = sum(w) or 1.0                  # renormalised: clamped
            a = interp_attr(attrs, [c / sw for c in w]); c = painter(a, None)  # edge texels read their own face
            c = tuple(int(round(clamp(ch, 0, 255))) for ch in c[:3]) + (255,)
            px[x, y] = c; got.add((x, y)); own[(x, y)] = (tuv, attrs); cols[(x, y)] = c
    if aa > 1:
        offs = aa_offsets(aa)
        for (x, y) in aa_edges(cols, AA_EDGE):
            tuv, attrs = own[(x, y)]; smp = []
            for ox, oy in offs:
                w = bary_at(tuv, x + ox, y + oy)
                if w is None: continue
                c = painter(interp_attr(attrs, w), None); smp.append(tuple(clamp(ch, 0, 255) for ch in c[:3]) + (255,))
            m = aa_average(smp)
            if m: px[x, y] = m[:3] + (255,)
    return img, got


def bleed(img, got, region, steps=3):
    """grow the painted texels into the empty ones round them, inside region (x0, y0, x1, y1), so bilinear sampling at a
    chart's edge never mixes in the background"""
    px = img.load(); x0, y0, x1, y1 = region; got = set(got)
    for _ in range(steps):
        new = {}
        for x in range(x0, x1):
            for y in range(y0, y1):
                if (x, y) in got: continue
                nb = [px[x + dx, y + dy] for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
                      if x0 <= x + dx < x1 and y0 <= y + dy < y1 and (x + dx, y + dy) in got]
                if nb: new[(x, y)] = tuple(sum(c[k] for c in nb) // len(nb) for k in range(3)) + (255,)
        for (x, y), c in new.items(): px[x, y] = c; got.add((x, y))
    return got


# ------------------------------------------------------------------ the atlas: where a mesh layer's texels go
def coverage(G, W, H, pad=2):
    """the atlas texels the body's triangles use, grown by pad"""
    used = [[False] * W for _ in range(H)]
    for f in G['T']:
        tuv = [(G['V'][i][6] * W, G['V'][i][7] * H) for i in f]
        for x, y, _ in raster(tuv, W, H):
            for dy in range(-pad, pad + 1):
                for dx in range(-pad, pad + 1):
                    if 0 <= x + dx < W and 0 <= y + dy < H: used[y + dy][x + dx] = True
    return used


def find_free(used, w, h):
    """the lowest free w x h rectangle (bottom rows first, then left to right), via a summed-area table"""
    H = len(used); W = len(used[0])
    S = [[0] * (W + 1) for _ in range(H + 1)]
    for y in range(H):
        row = 0
        for x in range(W):
            row += used[y][x]; S[y + 1][x + 1] = S[y][x + 1] + row
    for y in range(H - h, -1, -1):
        for x in range(0, W - w + 1):
            if S[y + h][x + w] - S[y][x + w] - S[y + h][x] + S[y][x] == 0: return x, y
    return None


def atlas_size(G): return Image.open(G['tex']).size


def atlas_used(G, pad=2, reserve=()):
    """the used-texel grid of the base's atlas (its triangles grown by pad), plus reserved rects (x, y, w, h): pass the
    grid through every place_in_atlas call of one build so gear and clothing never overlap"""
    W, H = atlas_size(G); used = coverage(G, W, H, pad)
    for x0, y0, w, h in reserve:
        for y in range(max(0, y0), min(H, y0 + h)):
            for x in range(max(0, x0), min(W, x0 + w)): used[y][x] = True
    return used


def find_free_contact(used, w, h):
    """the free w x h rectangle whose border touches the most used texels (the grid's edge counts as used): a
    contact-point packer. find_free's lowest-first rule split the free space into holes once several outfits shared one
    atlas (a 99 x 130 helm chart landed mid-sheet and a 112 x 50 hem chart no longer fitted, with 80k texels still free);
    hugging what is already placed keeps the free space in large pieces. Ties go to the lowest, then leftmost, position"""
    H = len(used); W = len(used[0])
    S = [[0] * (W + 1) for _ in range(H + 1)]
    for y in range(H):
        row = 0
        for x in range(W):
            row += used[y][x]; S[y + 1][x + 1] = S[y][x + 1] + row

    def cnt(x0, y0, x1, y1):
        xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
        inside = max(0, xb - xa) * max(0, yb - ya)
        u = S[yb][xb] - S[ya][xb] - S[yb][xa] + S[ya][xa] if inside else 0
        return u + (x1 - x0) * (y1 - y0) - inside
    best = None
    for y in range(H - h, -1, -1):
        for x in range(0, W - w + 1):
            if S[y + h][x + w] - S[y][x + w] - S[y + h][x] + S[y][x]: continue
            c = cnt(x - 1, y, x, y + h) + cnt(x + w, y, x + w + 1, y + h) + cnt(x, y - 1, x + w, y) + cnt(x, y + h, x + w, y + h + 1)
            if best is None or c > best[0]: best = (c, x, y)
    return None if best is None else (best[1], best[2])


def place_in_atlas(used, chart):
    """a free rectangle for a chart (w, h) with a one-texel gutter; marks it used; returns the chart's origin or None.
    Placed by find_free_contact; find_free (lowest first) is kept for other callers"""
    at = find_free_contact(used, chart[0] + 2, chart[1] + 2)
    if at is None: return None
    for y in range(at[1], at[1] + chart[1] + 2):
        for x in range(at[0], at[0] + chart[0] + 2): used[y][x] = True
    return at[0] + 1, at[1] + 1


# ------------------------------------------------------------------ glTF out
def piece_model(G, pc, uv_fn, tex_name, extra_morphs=True, name_prefix='Layer: '):
    """the piece as the layout gltf_io writes: the base's skeleton, one sub, weights (1.0 to its bone unless WJ), no clips"""
    C, tris = pc.corners(); bi = G['names'].index(pc.bone)  # noqa: F841 (checks the bone exists)

    def wj(i):
        w = pc.WJ.get(i, [(pc.bone, 1.0)]) + [(pc.bone, 0.0)] * 4
        return tuple(x for _, x in w[:4]) + tuple(float(G['names'].index(b)) for b, _ in w[:4])
    vb = b''.join(struct.pack('<16f', *(pc.P[i] + n + uv_fn(uv) + wj(i))) for i, n, uv in C)
    ib = struct.pack('<%dH' % (3 * len(tris)), *[i for t in tris for i in t])
    morphs = []
    if extra_morphs:
        for m in G['M']:
            d = [x for i, _, _ in C for x in pc.D.get(m, {}).get(i, (0.0, 0.0, 0.0))]
            morphs.append({'name': m, 'd': base64.b64encode(struct.pack('<%df' % len(d), *d)).decode()})
    A = G['A']
    return {'id': pc.name, 'name': name_prefix + pc.name, 'tex': [tex_name], 'bones': A['bones'], 'parent': A['parent'],
            'rest': A['rest'], 'inv': A['inv'], 'anims': {}, 'idle': '',
            'subs': [{'v': base64.b64encode(vb).decode(), 'i': base64.b64encode(ib).decode(), 'r': [[0, 0, len(tris)]], 'morphs': morphs}]}, len(C), len(tris)


def write_piece_standalone(G, pc, painter, chart, out_dir, name_prefix='Layer: ', scale=2):
    """the game-ready piece: <name>.gltf with its own texture (the chart at `scale`), UVs 0..1. Returns (corners, tris, W, H)"""
    W, H = chart[0] * scale, chart[1] * scale
    img, got = paint_piece(pc, painter, (W, H), float(scale))
    bleed(img, got, (0, 0, W, H), 4)
    tmp = os.path.join(out_dir, '_paint_' + pc.name + '.png'); img.convert('RGB').save(tmp)
    A, nc, nt = piece_model(G, pc, lambda uv: (uv[0] / chart[0], uv[1] / chart[1]), pc.name, name_prefix=name_prefix)
    gltf_io.write_gltf(A, os.path.join(out_dir, pc.name + '.gltf'), tmp)    # (it copies the texture to <name>.png:
    os.remove(tmp)                                                          # never hand it that file itself, it truncates it)
    return nc, nt, W, H


def write_piece_atlas(G, pc, painter, chart, origin, out_dir, atlas_tex_name, name_prefix='Layer: ', n_clear=1):
    """the viewer's copy: <name>_atlas.gltf with UVs in the atlas rect at `origin`, <name>_overlay.png (its texels) and
    <name>_mask_overlay.png (black over the rect and its gutter: the tone masks never recolour it). Returns (corners, tris)"""
    AW, AH = atlas_size(G); ox, oy = origin
    ov, got = paint_piece(pc, painter, (AW, AH), 1.0, (ox, oy))
    bleed(ov, got, (ox - 1, oy - 1, ox + chart[0] + 1, oy + chart[1] + 1), 3)
    mask = Image.new('RGBA', (AW, AH), (0, 0, 0, 0)); mp = mask.load()
    for y in range(oy - 1, oy + chart[1] + 1):
        for x in range(ox - 1, ox + chart[0] + 1): mp[x, y] = (0, 0, 0, 255)
    ov.save(os.path.join(out_dir, pc.name + '_overlay.png')); mask.save(os.path.join(out_dir, pc.name + '_mask_overlay.png'))
    A, nc, nt = piece_model(G, pc, lambda uv, ox=ox, oy=oy: ((ox + uv[0]) / AW, (oy + uv[1]) / AH), atlas_tex_name, name_prefix=name_prefix)
    gltf_io.write_gltf(A, os.path.join(out_dir, pc.name + '_atlas.gltf'), None)
    # the anchors sidecar: the piece's face parts per triangle and its declared anchors (glTF corner indices),
    # read by joined_anchors / check_anchors (an undeclared piece gets one too: the orphan check needs its parts)
    json.dump(_anchor.piece_sidecar(pc), open(os.path.join(out_dir, pc.name + '_atlas.anchors.json'), 'w'))
    return nc, nt


# ------------------------------------------------------------------ anchors: attached at every base point
SEAT_DEPTH, TOUCH_TOL, ORPHAN_GAP = _anchor.SEAT_DEPTH, _anchor.TOUCH_TOL, _anchor.ORPHAN_GAP
Surface, piece_surface, anchor, piece_sidecar = _anchor.Surface, _anchor.piece_surface, _anchor.anchor, _anchor.piece_sidecar


def skin_surface(G, tris=None):
    """the base skin as an anchor parent surface (its corners' positions, normals, weights and every morph delta);
    `tris` narrows it (one limb's skin)"""
    return _anchor.model_surface(G['A'], tris)


def seat(G, pc, parents=None, ids=None, skin_tris=None):
    """seat pc's declared anchors (anchor(...)) in order: each base vertex onto its parent sunk to the anchor's depth,
    taking the parent's weights and morph deltas there; the body carried with it (lowpoly/anchor.py). parents:
    {piece name: Piece} for anchors whose parent is another piece (seat it after that piece is final). Returns the report"""
    surf = dict(parents or {}); surf.setdefault('skin', skin_surface(G, skin_tris))
    return _anchor.seat(pc, surf, ids)


def joined_anchors(info, names, atlas_paths, out_json, held=()):
    """the sidecar of a joined model (join_for_preview's info; names and atlas glTF paths of its parts, in order): the
    skin's and each part's triangle and vertex ranges, with each part's face parts and anchors from its
    <atlas>.anchors.json (none for a shell or a part without one). `held` names the parts a hand holds (weapons): the
    orphan check grounds the component nearest the skin by its grip and reports the grip's gap"""
    tr, vr = info['ranges'], info['vranges']
    parts = []
    for k, (nm, pth) in enumerate(zip(names, atlas_paths)):
        sp = os.path.splitext(pth)[0] + '.anchors.json'
        sc = json.load(open(sp, encoding='utf-8')) if os.path.exists(sp) else {}
        tp = sc.get('tri_part')
        if tp and len(tp) != tr[k + 1][1] - tr[k + 1][0]: tp = None
        parts.append({'name': nm, 'piece': sc.get('piece', nm), 'tris': list(tr[k + 1]), 'verts': list(vr[k + 1]),
                      'tri_part': tp, 'anchors': sc.get('anchors', []), 'held': nm in held})
    out = {'model': os.path.basename(info.get('path', '')), 'skin': {'tris': list(tr[0]), 'verts': list(vr[0])}, 'parts': parts}
    json.dump(out, open(out_json, 'w'), indent=1)
    return out


def check_anchors(joined_gltf, sidecar=None, clips=None, frames=12):
    """the anchor check (every declared base vertex <= TOUCH_TOL off its parent at the bind and in every frame of every
    clip) and the orphan check (every unanchored component within ORPHAN_GAP of the skin or of its own layer at the bind)
    on a joined model with its sidecar: lowpoly/anchor.check_joined"""
    return _anchor.check_joined(joined_gltf, sidecar, clips, frames)


STUB = '_layer_stub.gltf'


def write_stub(G, out_dir):
    """the model a paint-only layer attaches (the viewer's 'attach' needs one): one zero-area triangle on the root"""
    v = struct.pack('<16f', 0, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0) * 3
    A = G['A']
    M = {'id': 'stub', 'name': 'Layer stub (paint only)', 'tex': [''], 'bones': A['bones'], 'parent': A['parent'],
         'rest': A['rest'], 'inv': A['inv'], 'anims': {}, 'idle': '',
         'subs': [{'v': base64.b64encode(v).decode(), 'i': base64.b64encode(struct.pack('<3H', 0, 1, 2)).decode(),
                   'r': [[0, 0, 1]], 'morphs': []}]}
    return gltf_io.write_gltf(M, os.path.join(out_dir, STUB), None)


# ------------------------------------------------------------------ the layer records
SLOTS = ('head', 'torso', 'arms', 'hands', 'waist', 'legs', 'feet', 'back', 'weapon_r', 'weapon_l')
SLOT_LABELS = {'head': 'Head', 'torso': 'Torso', 'arms': 'Arms', 'hands': 'Hands', 'waist': 'Waist', 'legs': 'Legs', 'feet': 'Feet',
               'back': 'Back', 'weapon_r': 'Weapon', 'weapon_l': 'Off hand'}
KINDS = ('paint', 'mesh', 'both')
HAIR_RULES = ('keep', 'hide', 'capped', 'clip')


class Layer(dict):
    """one layer: {id, slot, kind, set, label, bone, make, painter, paint, hair, hide, clears, note, ...}. A dict, so
    json and code that indexes it read it as one; extra keyword arguments are kept (a builder's spec, a chart)"""
    def __init__(self, id, slot, kind, set, label, bone=None, make=None, painter=None, paint=None, hair='keep',
                 hide=None, clears=('*',), note='', **extra):
        assert slot in SLOTS, slot
        assert kind in KINDS, kind
        assert hair in HAIR_RULES, hair
        assert slot == 'head' or hair == 'keep', 'a hair rule belongs to a head-slot layer'
        super().__init__(id=id, slot=slot, kind=kind, set=set, label=label, bone=bone, make=make, painter=painter,
                         paint=paint, hair=hair, hide=hide, clears=tuple(clears), note=note, **extra)


class LayerSet(dict):
    """an outfit: {id, label, layers: [layer ids, at most one per slot], weapon_class, note, built}"""
    def __init__(self, id, label, layers=(), weapon_class='unarmed', note='', built=False, **extra):
        super().__init__(id=id, label=label, layers=list(layers), weapon_class=weapon_class, note=note, built=built, **extra)


def gear_layer(id, slot, set, label, bone, make=None, painter=None, note=''):
    """a gear piece: a mesh layer rigid on one bone (make(G) -> Piece, painter(piece) -> painter(attr, n))"""
    return Layer(id, slot, 'mesh', set, label, bone=bone, make=make, painter=painter, note=note)


def check_sets(layers, sets):
    """every set's layers exist and hold at most one layer per slot; returns problems (empty: sound)"""
    by = {L['id']: L for L in layers}; out = []
    for S in sets:
        slots = {}
        for lid in S['layers']:
            if lid not in by: out.append('%s: no layer %s' % (S['id'], lid)); continue
            sl = by[lid]['slot']
            if sl in slots: out.append('%s: slot %s holds %s and %s' % (S['id'], sl, slots[sl], lid))
            slots[sl] = lid
    return out


def layer_records(layers, keys=('id', 'slot', 'kind', 'set', 'label', 'bone', 'hair', 'clears', 'note')):
    """the json-safe part of each layer (no functions)"""
    return [{k: (list(L[k]) if isinstance(L.get(k), tuple) else L.get(k)) for k in keys if k in L} for L in layers]


# ------------------------------------------------------------------ paint layers
def _rgba(c):
    if c is None: return None
    c = tuple(int(round(clamp(x, 0, 255))) for x in c)
    return c if len(c) == 4 else c + (255,)


def render_paint_layer(G, paint, out_dir, id, select=None, region=None, mirror=True, clears=('*',), bleed_steps=3, aa=None):
    """a PAINT layer in the base's own UV layout: every texel of every (selected) base triangle painted from its own
    bind-pose 3D point and normal by paint(p, n, region) -> (r, g, b) | (r, g, b, a) | None (None or a = 0: not
    covered). Writes <id>_overlay.png (RGBA) and <id>_mask_overlay.png (black with the overlay's alpha: laid over each
    tone mask in `clears`, it takes the covered texels out of the recolour).
      select   None (all), a set/list of triangle indices, or a predicate select(G, fi) -> bool
      region   None (tri_region: by bones), a list (one region name per triangle: the build's own charts), or a
               function region(G, fi) -> name
      mirror   the base's texture is mirrored (both sides share texels, as the plugin's character builds paint them): p and n
               are reflected to the +x side, so paint sees x >= 0 (paint symmetric designs; an asymmetric one, a
               baldric, must be a mesh layer). With mirror=False a texel takes the last triangle drawn over it.
      aa       sub-samples per side where the paint changes (default AA; 1 = one sample at the centre)
    Returns stats: texels covered, the image size, the mask overlay's texel count, the texels supersampled."""
    W, H = atlas_size(G)
    if select is None: tris = range(len(G['T']))
    elif callable(select): tris = [fi for fi in range(len(G['T'])) if select(G, fi)]
    else: tris = sorted(select)
    reg = (lambda fi: tri_region(G, fi)) if region is None else (lambda fi: region[fi]) if isinstance(region, (list, tuple)) \
        else (lambda fi: region(G, fi))
    # the -x triangles first, so a mirrored texel ends with its +x triangle's paint (the same up to rasterization)
    tris = sorted(tris, key=lambda fi: tri_centroid(G, fi)[0] >= 0) if mirror else list(tris)
    aa = AA if aa is None else aa
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0)); px = img.load(); owned = set(); own = {}; cols = {}

    def sample(cs, sg, rg, w):
        p = tuple(sum(w[k] * cs[k][j] for k in range(3)) for j in range(3))
        n = norm(tuple(sum(w[k] * cs[k][3 + j] for k in range(3)) for j in range(3)))
        return _rgba(paint((p[0] * sg, p[1], p[2]), (n[0] * sg, n[1], n[2]), rg))
    for fi in tris:
        f = G['T'][fi]; cs = [G['V'][i] for i in f]; rg = reg(fi)
        sg = 1 if (sum(c[0] for c in cs) >= 0 or not mirror) else -1
        tuv = [(c[6] * W, c[7] * H) for c in cs]
        for x, y, w in raster(tuv, W, H):
            w = [clamp(a, 0, 1) for a in w]; s = sum(w) or 1.0; w = [a / s for a in w]
            c = sample(cs, sg, rg, w); owned.add((x, y))
            px[x, y] = c if c else (0, 0, 0, 0); own[(x, y)] = (cs, sg, rg, tuv); cols[(x, y)] = px[x, y]
    # supersampling: where the paint changes between neighbouring texels (a line's edge, a cover edge), each
    # texel is painted again at aa x aa points across its footprint on its own triangle and averaged in linear light
    if aa > 1:
        offs = aa_offsets(aa); n_ss = 0
        for (x, y) in aa_edges(cols, AA_EDGE):
            cs, sg, rg, tuv = own[(x, y)]; smp = []
            for ox, oy in offs:
                w = bary_at(tuv, x + ox, y + oy)
                if w is not None: smp.append(sample(cs, sg, rg, w))
            if smp: m = aa_average(smp); px[x, y] = m if m else (0, 0, 0, 0); n_ss += 1
    # the gutter: covered texels grow into texels no triangle owns, so bilinear sampling at a chart edge keeps the cloth
    for _ in range(bleed_steps):
        new = {}
        for (x, y) in list(owned):
            if px[x, y][3] == 0: continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                q = (x + dx, y + dy)
                if 0 <= q[0] < W and 0 <= q[1] < H and q not in owned and q not in new: new[q] = px[x, y]
        for q, c in new.items(): px[q] = c; owned.add(q)
    mask = Image.new('RGBA', (W, H), (0, 0, 0, 0)); mp = mask.load(); n_cov = 0
    for y in range(H):
        for x in range(W):
            a = px[x, y][3]
            if a: mp[x, y] = (0, 0, 0, a); n_cov += 1
    os.makedirs(out_dir, exist_ok=True)
    img.save(os.path.join(out_dir, id + '_overlay.png')); mask.save(os.path.join(out_dir, id + '_mask_overlay.png'))
    return {'texels': n_cov, 'size': [W, H], 'triangles': len(tris), 'supersampled': n_ss if aa > 1 else 0}


# ------------------------------------------------------------------ mesh layers: shells (clothing that follows the skin)
def _pos_key(p): return (round(p[0], 5), round(p[1], 5), round(p[2], 5))


def shell_model(G, tris, off, name, name_prefix='Layer: ', grow=None, clear_tris=None):
    """a SHELL: the base's triangles `tris` copied and pushed `off` metres out along the skin's normal (averaged per
    position, so the shell stays closed where the skin is), keeping each corner's UV (the base's atlas texels: pair it
    with a paint layer on the same triangles), weights and morph deltas, so it follows every clip and body type
    exactly as the skin under it. `grow(p, n) -> extra metres` thickens it locally (a hood's brim, a robe's hem).
    `clear_tris` limits the clearance check to the skin that stays shown (leave out what the layer hides).
    The classic layered-clothing method (late-90s RPG robes and armour are this: body-shaped shells, the body under
    them hidden). Returns (model layout, stats with the least clearance from the base skin)"""
    used = sorted({i for fi in tris for i in G['T'][fi]}); remap = {i: k for k, i in enumerate(used)}
    nacc = {}
    for fi in tris:
        a, b, c = (G['V'][i][:3] for i in G['T'][fi]); n = cross(sub(b, a), sub(c, a))
        for i in G['T'][fi]: nacc[_pos_key(G['V'][i][:3])] = add(nacc.get(_pos_key(G['V'][i][:3]), (0, 0, 0)), n)
    out, moved = [], []
    for i in used:
        v = G['V'][i]; n = norm(nacc[_pos_key(v[:3])]); o = off + (grow(v[:3], n) if grow else 0.0)
        p = add(v[:3], mul(n, o)); moved.append(p)
        out.append(struct.pack('<16f', *(p + tuple(v[3:16]))))
    ib = struct.pack('<%dH' % (3 * len(tris)), *[remap[i] for fi in tris for i in G['T'][fi]])
    morphs = []
    for m in G['M']:
        d = [x for i in used for x in G['M'][m][i]]
        morphs.append({'name': m, 'd': base64.b64encode(struct.pack('<%df' % len(d), *d)).decode()})
    A = G['A']
    M = {'id': name, 'name': name_prefix + name, 'tex': [os.path.splitext(os.path.basename(G['tex']))[0] if G['tex'] else ''],
         'bones': A['bones'], 'parent': A['parent'], 'rest': A['rest'], 'inv': A['inv'], 'anims': {}, 'idle': '',
         'subs': [{'v': base64.b64encode(b''.join(out)).decode(), 'i': base64.b64encode(ib).decode(),
                   'r': [[0, 0, len(tris)]], 'morphs': morphs}]}
    # clearance: every shell vertex's distance to the nearest skin outside the shell's own triangles' neighbourhood
    clear = min(nearest_skin(G, p, tris=clear_tris)[5] for p in moved) if moved else 0.0
    return M, {'positions': len(used), 'triangles': len(tris), 'min_clearance': round(clear, 4), 'offset': off}


def write_shell_layer(G, id, tris, off, out_dir, name_prefix='Layer: ', grow=None, clear_tris=None):
    """a shell as the viewer's attach model <id>_atlas.gltf (it already uses the base's atlas; its texels are the paint
    layer's) and the game-ready <id>.gltf (the same, with the base texture beside it)"""
    os.makedirs(out_dir, exist_ok=True)
    M, st = shell_model(G, tris, off, id, name_prefix, grow, clear_tris)
    gltf_io.write_gltf(M, os.path.join(out_dir, id + '_atlas.gltf'), None)
    gltf_io.write_gltf(M, os.path.join(out_dir, id + '.gltf'), G['tex'])
    return st


def tris_where(G, pred):
    """the base triangles whose centroid p and region pass pred(p, region)"""
    return [fi for fi in range(len(G['T'])) if pred(tri_centroid(G, fi), tri_region(G, fi))]


# ------------------------------------------------------------------ body hiding (heavy layers) and the hair rule
def tone_tris(G, mask_path, thresh=128, share=0.9):
    """the base triangles at least `share` of whose texels are on a tone mask's covered texels (>= thresh): with the
    hair mask, the hair's own triangles (a brow painted on a head triangle covers only a few of its texels, so it stays)"""
    if not mask_path or not os.path.exists(mask_path): return []
    m = Image.open(mask_path).convert('L'); W, H = m.size; mp = m.load(); out = []
    for fi, f in enumerate(G['T']):
        tx = [mp[x, y] >= thresh for x, y, _ in raster([(G['V'][i][6] * W, G['V'][i][7] * H) for i in f], W, H)]
        if not tx:
            u = sum(G['V'][i][6] for i in f) / 3; v = sum(G['V'][i][7] for i in f) / 3
            tx = [mp[min(W - 1, int(u * W)), min(H - 1, int(v * H))] >= thresh]
        if sum(tx) >= share * len(tx): out.append(fi)
    return out


def hidden_tris(G, layer, hair_mask=None, hair_tris=None):
    """the base triangles a layer hides: its `hide` (indices or a predicate hide(G, fi)) plus its hair rule's
    ('hide' / 'capped': every hair triangle; 'clip': the hair triangles whose centroid hair_clip(p) says is inside)"""
    out = set()
    h = layer.get('hide')
    if callable(h): out |= {fi for fi in range(len(G['T'])) if h(G, fi)}
    elif h: out |= set(h)
    rule = layer.get('hair', 'keep')
    if rule != 'keep':
        ht = hair_tris if hair_tris is not None else tone_tris(G, hair_mask)
        if rule in ('hide', 'capped'): out |= set(ht)
        elif rule == 'clip':
            clip = layer.get('hair_clip')
            out |= {fi for fi in ht if (clip(tri_centroid(G, fi)) if clip else True)}
    return sorted(out)


def write_body_variant(G, hidden, out_gltf, name=None):
    """the base model without the hidden triangles (every clip, morph and weight kept), its texture and tone masks
    copied beside it (the viewer reads a variant's masks from its own folder): what an Outfit choice's 'model' names"""
    A = dict(G['A']); hid = set(hidden)
    keep = [t for fi, t in enumerate(G['T']) if fi not in hid]
    s = dict(A['subs'][0]); s['i'] = base64.b64encode(struct.pack('<%dH' % (3 * len(keep)), *[i for t in keep for i in t])).decode()
    s['r'] = [[0, 0, len(keep)]]; A['subs'] = [s]
    if name: A['name'] = name
    d = os.path.dirname(os.path.abspath(out_gltf)); os.makedirs(d, exist_ok=True)
    gltf_io.write_gltf(A, out_gltf, G['tex'])
    for _, mp in tone_masks(G):
        if mp and os.path.exists(mp) and os.path.dirname(os.path.abspath(mp)) != d: shutil.copyfile(mp, os.path.join(d, os.path.basename(mp)))
    return {'triangles': len(keep), 'hidden': len(hid)}


# ------------------------------------------------------------------ the viewer's options
def layer_files(L, rel, n_masks, mask_ids=None):
    """the viewer 'attach' entry for a built layer, its files under `rel` (relative to the model): a mesh layer's
    <id>_atlas.gltf, a paint layer's STUB; the overlay; the mask overlay on each tone mask the layer clears.
    A mesh layer with no `clears` of its own gets the gear convention: the first mask only"""
    model = rel + '/' + (STUB if L['kind'] == 'paint' else L['id'] + '_atlas.gltf')
    mo = rel + '/' + L['id'] + '_mask_overlay.png'
    clears = L.get('clears', ('*',)) if 'clears' in L else None
    if clears is None or mask_ids is None: masks = [mo] + [''] * (n_masks - 1)
    else: masks = [mo if ('*' in clears or mid in clears) else '' for mid in mask_ids[:n_masks]] + [''] * (n_masks - len(mask_ids))
    return {'model': model, 'overlay': rel + '/' + L['id'] + '_overlay.png', 'mask_overlays': masks}


def slot_options(layers, rel, n_masks=2, default=1, labels=None, mask_ids=None):
    """the character viewer's 'style' options, one per slot: None plus each built layer in it (an 'attach' choice).
    The viewer joins one attachment per choice, so per-slot options are how layers combine; an Outfit option picks a
    whole set by giving its choice 'sets': {slot option id: choice index}. A layer that hides body triangles carries
    its body variant as the choice's 'model' (L['variant'], a path relative to the base model)."""
    labels = SLOT_LABELS if labels is None else labels
    opts = []
    for slot in SLOTS:
        built = [L for L in layers if L['slot'] == slot and L.get('built')]
        if not built: continue
        ch = [{'label': 'None'}]
        for L in built:
            ch.append({'label': L['label'], 'layer': L['id'], 'set': L['set'], 'attach': layer_files(L, rel, n_masks, mask_ids)})
            if L.get('variant'): ch[-1]['model'] = L['variant']
        opts.append({'id': slot, 'label': labels.get(slot, slot), 'type': 'style', 'default': min(default, len(ch) - 1),
                     'choices': ch})
    return opts


def outfit_option(sets, slot_opts, default=0, id='outfit', label='Outfit', note=None):
    """the Outfit option: None (every slot option to None) and one choice per BUILT set, whose 'sets' moves each slot
    option to that set's layer (or None). Planned sets are not listed (the viewer has no disabled card)."""
    ch = [{'label': 'None', 'sets': {o['id']: 0 for o in slot_opts}}]
    for S in sets:
        if not S.get('built'): continue
        mv = {}
        for o in slot_opts:
            idx = [k for k, c in enumerate(o['choices']) if c.get('layer') in S['layers']]
            mv[o['id']] = idx[0] if idx else 0
        ch.append({'label': S['label'], 'set': S['id'], 'sets': mv})
    o = {'id': id, 'label': label, 'type': 'style', 'default': min(default, len(ch) - 1), 'choices': ch}
    o['note'] = note or 'a whole outfit (a layer set); the slot rows below change one layer at a time'
    return o


def write_hiding_variants(G, layers, sets, out_dir, hair_tris=None, hair_mask=None, prefix='body_'):
    """body variants for the viewer. The viewer shows a style choice's own 'model' only when it is the ONE non-default
    choice carrying a model (character_page.html styleMesh), so:
      - each built layer that hides triangles gets its own variant (L['variant'] is set; slot_options puts it on the
        layer's choice): enough while one hiding layer is worn;
      - each built set that wears two or more hiding layers gets a variant for the union, as a 'style_models' entry
        whose pick is that set's Outfit choice and slot picks (any other mix of two hiding layers falls back to the
        plain base: a viewer limit, the game engine hides per layer at runtime).
    Paths are relative to the base model. Returns (style_models entries, report)."""
    base_dir = os.path.dirname(G['path']); os.makedirs(out_dir, exist_ok=True); rep = {}
    relp = lambda p: os.path.relpath(p, base_dir).replace('\\', '/')
    hid = {}
    for L in layers:
        if not L.get('built'): continue
        h = hidden_tris(G, L, hair_mask, hair_tris)
        if not h: continue
        hid[L['id']] = set(h); path = os.path.join(out_dir, prefix + L['id'] + '.gltf')
        rep[L['id']] = write_body_variant(G, h, path, 'Body under ' + L['label']); L['variant'] = relp(path)
    so = slot_options(layers, '.', 2, 0)
    built_sets = [S for S in sets if S.get('built')]
    combos = []
    for k, S in enumerate(built_sets, start=1):
        worn = [lid for lid in S['layers'] if lid in hid]
        if len(worn) < 2: continue
        path = os.path.join(out_dir, prefix + S['id'] + '.gltf')
        rep[S['id']] = write_body_variant(G, set().union(*(hid[l] for l in worn)), path, 'Body under the ' + S['label'] + ' set')
        pick = {'outfit': k}
        for o in so:
            idx = [j for j, c in enumerate(o['choices']) if c.get('layer') in S['layers']]
            if idx: pick[o['id']] = idx[0]
        combos.append({'pick': pick, 'model': relp(path)})
    return combos, rep


def viewer_options(layers, sets, rel, G=None, labels=None, outfit_id='outfit'):
    """the Outfit option followed by the per-slot options, every default None: the character loads bare (the base IS
    the bare character), and a body variant on a slot choice is only shown when that choice is not the default (see
    write_hiding_variants), so a worn-by-default hiding layer would leave its hidden triangles showing"""
    tm = tone_masks(G) if G else []
    mask_ids = [i for i, _ in tm] or None; n_masks = max(1, min(2, len(tm))) if tm else 2
    so = slot_options(layers, rel, n_masks, 0, labels, mask_ids)
    return [outfit_option(sets, so, 0, outfit_id)] + so


def is_off(option, values):
    """whether a character option is off for these picks {option id: choice index}: another option has a choice its 'off_with' names (a belt
    while the bottom is underwear). An option that is off wears nothing and keeps its pick"""
    return any(values.get(k) in v for k, v in option.get('off_with', {}).items())


def merge_options(char_json, options, drop_ids=()):
    """replace the character file's options with the same ids (and any in drop_ids) by `options`, appended in order"""
    cfg = json.load(open(char_json, encoding='utf-8'))
    ids = {o['id'] for o in options} | set(drop_ids)
    cfg['options'] = [o for o in cfg['options'] if o.get('id') not in ids] + list(options)
    json.dump(cfg, open(char_json, 'w'), indent=1)
    return cfg


def join_for_preview(G, parts, overlays, out_gltf, base_model=None, morph=None, mw=1.0, name='Layers (preview)', clips=None):
    """the base (or a body variant) with attach models appended and overlays composited over its texture, as one glTF
    (what the viewer shows), for `lp preview`. `morph` bakes a body type into the positions; `clips` {name in the file:
    the base's clip} keeps only those clips, renamed (a body type's own clips under the plain names, so a check judges
    the muscular clips on the muscular body and nothing else on it). Returns positions, triangles and 'ranges': the
    triangle index range (start, end) of the base and of each part, in order, and 'vranges' their vertex (corner) ranges"""
    B0 = gltf_io.read_gltf(base_model)[0] if base_model else G['A']
    V, I, off = b'', [], 0; ranges = []; vranges = []
    for P in [B0] + [gltf_io.read_gltf(p)[0] for p in parts]:
        s = P['subs'][0]; raw = base64.b64decode(s['v']); n = len(raw) // 64
        if morph:
            ms = [x for x in s.get('morphs', []) if x['name'] == morph]
            if ms:
                d = struct.unpack('<%df' % (3 * n), base64.b64decode(ms[0]['d']))
                vv = [list(struct.unpack_from('<16f', raw, k * 64)) for k in range(n)]
                for k in range(n):
                    for c in range(3): vv[k][c] += mw * d[3 * k + c]
                raw = b''.join(struct.pack('<16f', *v) for v in vv)
        V += raw; ix = struct.unpack('<%dH' % (len(base64.b64decode(s['i'])) // 2), base64.b64decode(s['i']))
        ranges.append((len(I) // 3, (len(I) + len(ix)) // 3)); vranges.append((off, off + n))
        I += [i + off for i in ix]; off += n
    img = Image.open(G['tex']).convert('RGBA')
    for o in overlays: img.alpha_composite(Image.open(o).convert('RGBA'))
    d = os.path.dirname(os.path.abspath(out_gltf)); os.makedirs(d, exist_ok=True)
    tp = os.path.join(d, '_joined_tex.png'); img.convert('RGB').save(tp)
    B = dict(G['A']); B['name'] = name
    if clips is not None: B['anims'] = {k: G['A']['anims'][v] for k, v in clips.items() if v in G['A'].get('anims', {})}
    B['subs'] = [{'v': base64.b64encode(V).decode(), 'i': base64.b64encode(struct.pack('<%dH' % len(I), *I)).decode(),
                  'r': [[0, 0, len(I) // 3]], 'morphs': []}]
    gltf_io.write_gltf(B, out_gltf, tp); os.remove(tp)
    return {'positions': off, 'triangles': len(I) // 3, 'ranges': ranges, 'vranges': vranges, 'path': os.path.abspath(out_gltf)}


# ------------------------------------------------------------------ the layer motion check
STRETCH_MAX = 1.35         # a mesh layer's edge may grow to this share of its bind length in any frame (cloth, straps)
SQUASH_MIN = 0.35          # (reported, not judged: a fold squashes edges on purpose)
CROSS_NEW_MAX = 0          # crossings a layer may add beyond its bind pose's, in any frame


def layer_motion_check(model, ranges, clips=None, N=24, stretch_max=STRETCH_MAX):
    """GENERIC. Every frame of every clip (and the bind) of a joined model (join_for_preview): per layer (a triangle range)
    its crossings with anything, NOTHING excused (strict) and the ones beyond the bind pose (new), named by the owner bone
    or the other layer; and its edges' length against the bind (the worst stretch and squash, where). A layer passes when
    no frame adds a crossing beyond CROSS_NEW_MAX and no edge passes stretch_max. Uses the plugin's self_cross skinning
    (what lp check uses)"""
    import contextlib, io, math
    sc = os.path.join(HERE, 'tools', 'self_cross.py')
    src = open(sc, encoding='utf-8').read().split('\nfor clip in clips:')[0]
    argv = sys.argv; sys.argv = [sc, os.path.abspath(model), str(N)]
    g = {'__file__': sc, '__name__': 'layer_check'}
    with contextlib.redirect_stdout(io.StringIO()): exec(compile(src, sc, 'exec'), g)
    sys.argv = argv
    T, posed, frame_x, owner, k0 = g['T'], g['posed'], g['frame_x'], g['owner'], g['k0']
    tag = {}
    for nm, (a, b) in ranges.items():
        for k in range(a, b): tag[k] = nm
    P0, _ = posed(None, 0.0)
    edges = {}
    for nm, (a, b) in ranges.items():
        E = set()
        for ti in range(a, b):
            t = T[ti]
            for i in range(3):
                u, v = t[i], t[(i + 1) % 3]
                if k0(u) != k0(v): E.add((min(u, v), max(u, v)))
        edges[nm] = [(u, v, math.dist(P0[u], P0[v])) for u, v in E if math.dist(P0[u], P0[v]) > 1e-4]

    def name_pairs(P):
        cnt = {}
        for i, j in frame_x(P, False):
            ti, tj = tag.get(i), tag.get(j)
            if not ti and not tj: continue
            for a_, b_, oi in ((ti, tj, j), (tj, ti, i)):
                if not a_: continue
                other = (b_ if b_ != a_ else 'self') if b_ else owner(T[oi][0])
                cnt.setdefault(a_, {}).setdefault((i, j), other)
        return cnt
    bind = name_pairs(P0)
    clips = clips or list(g['A'].get('anims', {}))
    res = {nm: {} for nm in ranges}
    for clip in ['bind'] + clips:
        frames = [0.0] if clip == 'bind' else [k / N for k in range(N)]
        worst = {nm: {'strict': (0, 0.0, {}), 'new': (0, 0.0, {}), 'stretch': (0.0, 0.0, None), 'squash': (9.0, 0.0, None)} for nm in ranges}
        for ph in frames:
            P = P0 if clip == 'bind' else posed(clip, ph)[0]
            pairs = name_pairs(P)
            for nm in ranges:
                pp = pairs.get(nm, {})
                for key, sel in (('strict', pp), ('new', {ij: o for ij, o in pp.items() if ij not in bind.get(nm, {})})):
                    c = {}
                    for o in sel.values(): c[o] = c.get(o, 0) + 1
                    if len(sel) > worst[nm][key][0]: worst[nm][key] = (len(sel), ph, c)
                for u, v, l0 in edges[nm]:
                    r = math.dist(P[u], P[v]) / l0
                    if r > worst[nm]['stretch'][0]: worst[nm]['stretch'] = (r, ph, [round(x, 3) for x in P0[u]])
                    if r < worst[nm]['squash'][0]: worst[nm]['squash'] = (r, ph, [round(x, 3) for x in P0[u]])
        for nm in ranges:
            w = worst[nm]
            res[nm][clip] = {'strict': w['strict'][0], 'strict_at': round(w['strict'][1], 3), 'strict_pairs': w['strict'][2],
                             'new': w['new'][0], 'new_at': round(w['new'][1], 3), 'new_pairs': w['new'][2],
                             'stretch': round(w['stretch'][0], 3), 'stretch_at': round(w['stretch'][1], 3), 'stretch_where': w['stretch'][2],
                             'squash': round(w['squash'][0], 3), 'squash_at': round(w['squash'][1], 3), 'squash_where': w['squash'][2]}
    summ = {}
    for nm, d in res.items():
        new = max(v['new'] for c, v in d.items() if c != 'bind'); st = max(v['stretch'] for v in d.values())
        summ[nm] = {'bind_crossings': d['bind']['strict'], 'new_crossings_max': new, 'stretch_max': st,
                    'squash_min': min(v['squash'] for v in d.values()),
                    'pass': new <= CROSS_NEW_MAX and st <= stretch_max}
    return {'model': model, 'stretch_limit': stretch_max, 'summary': summ, 'clips': res}


# ------------------------------------------------------------------ self-test
def selftest(base_gltf, out_dir, clip=None):
    """builds one of each kind of layer on any skinned lowpoly character (the plugin's bone names) and checks them in
    code, writing only into out_dir:
      1. PAINT: striped bracers on the forearms (supersampled: the stripes' edges must be resampled)
      2. SHELL ('both'): a banded vest over the chest, 6 mm off the skin, with its paint, hiding the body under it
      3. a HANGING FLAP: a root row seated 1.5 mm into the skin at the hips (an anchor), the rows below rigid on the
         pelvis (hang_rigid) and clear of the bind and morphed skin
      4. an ANCHORED SPIKE: built 5 mm off the forearm, seated onto it (base sunk 1.5 mm, the tip carried rigidly)
      5. a HEAD shell with hair 'hide' (it hides nothing on a bald base)
      6. body variants, the viewer options, a joined preview, its anchors sidecar and the anchor / orphan check over a
         few frames of one clip (`clip`, default the first)
    Returns the report; report['checks'] maps each check to True / False"""
    os.makedirs(out_dir, exist_ok=True)
    G = load_model(base_gltf); J = G['J']; rep = {}; chk = {}
    lay = os.path.join(out_dir, 'layers'); os.makedirs(lay, exist_ok=True)
    rel = os.path.relpath(lay, os.path.dirname(G['path'])).replace('\\', '/')
    write_stub(G, lay)
    tex_name = os.path.splitext(os.path.basename(G['tex']))[0]
    used = atlas_used(G)
    # 1. paint: bracers on the forearms (region arm/hand, between the elbow and the wrist), alternating bands
    fa, fb = J['fore_L'], J['hand_L']; ax = sub(fb, fa); L2 = dot(ax, ax)

    def bracer(p, n, region):                   # p is on the +x (left) side: the paint is mirrored
        if region not in ('arm', 'hand'): return None
        t = dot(sub(p, fa), ax) / L2            # 0 at the elbow, 1 at the wrist
        if not (0.35 < t < 0.95): return None
        c = (120, 84, 50) if int(t * 12) % 2 else (70, 48, 30)
        return mix(c, (40, 26, 16), 0.2 * vnoise(p, 200)) + (255,)
    rep['paint'] = render_paint_layer(G, bracer, lay, 'test_bracers', clears=('*',))
    chk['paint covers texels'] = rep['paint']['texels'] > 0
    chk['paint supersampled at edges'] = rep['paint']['supersampled'] > 0
    # 2. shell ('both'): a vest over the chest and belly, region body, between the waist and the armpits
    y0, y1 = J['spine'][1], (J['chest'][1] + J['neck'][1]) / 2
    vest = tris_where(G, lambda p, r: r == 'body' and y0 < p[1] < y1)
    rep['shell'] = write_shell_layer(G, 'test_vest', vest, 0.006, lay, clear_tris=[fi for fi in range(len(G['T'])) if fi not in set(vest)])

    def vest_paint(p, n, region):
        band = int((p[1] - y0) / 0.03) % 2
        return mix((60, 90, 60) if band else (90, 60, 40), (20, 20, 20), 0.3 * vnoise(p, 150))
    rep['shell_paint'] = render_paint_layer(G, vest_paint, lay, 'test_vest', select=set(vest))
    chk['shell built'] = rep['shell']['triangles'] == len(vest) > 0
    # 3. a hanging flap: the root row on the front of the hips, seated (anchor); the rows below rigid on the pelvis
    hw = abs(J['thigh_L'][0] - J['thigh_R'][0]) * 0.45; top = J['root'][1]; drop = 1.4 * hw
    pc = Piece('test_flap', 'root'); chart = (24, 32); rows, cols = 4, 3; grid = {}
    zf = max(G['V'][i][2] for f in G['T'] for i in f if abs(G['V'][i][1] - top) < 0.03 and abs(G['V'][i][0]) < hw)
    for r in range(rows + 1):
        for c in range(cols + 1):
            x = -hw + 2 * hw * c / cols; y = top - drop * r / rows
            grid[(r, c)] = pc.v((x, y, zf + 0.002 + 0.01 * r / rows))
    for r in range(rows):
        for c in range(cols):
            ids = (grid[(r, c)], grid[(r, c + 1)], grid[(r + 1, c + 1)], grid[(r + 1, c)])
            uv = [(2 + 20 * cc / cols, 2 + 28 * rr / rows) for rr, cc in ((r, c), (r, c + 1), (r + 1, c + 1), (r + 1, c))]
            at = [('flap', u, v) for u, v in uv]
            cen = mul(add(pc.P[ids[0]], pc.P[ids[2]]), 0.5)
            pc.quad(ids, 'front', uv, at, 'flap', sub(cen, (0, 0, 0.05)))       # the outer face, facing +z
            pc.quad(ids, 'back', uv, at, 'flap', add(cen, (0, 0, 0.05)))        # the inner face
    root_row = [grid[(0, c)] for c in range(cols + 1)]
    anchor(pc, 'flap_root', root_row, parent='skin', carry='none', weights='keep')
    rep['flap_seat'] = seat(G, pc)
    rows_ids = [[grid[(r, c)] for c in range(cols + 1)] for r in range(rows + 1)]
    legs = [fi for fi in range(len(G['T'])) if bone_family(dominant(G, G['V'][G['T'][fi][0]])) in ('root', 'thigh', 'spine', 'ham')]
    rep['flap_hang'] = hang_rigid(G, pc, rows_ids, 'root', 0.010, legs)
    low = [i for r in rows_ids[1:] for i in r]
    chk['flap seated (base <= -1.4 mm)'] = rep['flap_seat']['flap_root']['signed_mm_max'] <= -1.4
    chk['flap rows rigid on root'] = all(pc.WJ[i] == [('root', 1.0)] for i in low)
    chk['flap clear of the bind skin'] = min(nearest_skin(G, pc.P[i], tris=legs)[5] for i in low) >= 0.0099
    flap_paint = lambda a, n: mix((150, 120, 70), (90, 60, 30), smooth(20, 30, a[2]) + 0.3 * vnoise((a[1], a[2], 0.0), 0.3))
    nc, nt, W_, H_ = write_piece_standalone(G, pc, flap_paint, chart, lay)
    at = place_in_atlas(used, chart)
    write_piece_atlas(G, pc, flap_paint, chart, at, lay, tex_name)
    rep['piece'] = {'corners': nc, 'triangles': nt, 'atlas_rect': list(at) + list(chart),
                    'bones_used': sorted({b for w in pc.WJ.values() for b, x in w if x > 0})}
    # 4. a spike built 5 mm off the forearm, then seated: its 3-vertex base ring onto the skin, the tip carried
    mid = lerp(fa, fb, 0.55)
    q, n, _, _, _, _ = nearest_skin(G, add(mid, (0.0, 0.0, 0.0)), tris=[fi for fi in range(len(G['T'])) if dominant(G, G['V'][G['T'][fi][0]]) == 'fore_L'])
    sp = Piece('test_spike', 'fore_L'); base_c = add(q, mul(n, 0.005))
    a1 = norm(cross(n, (0.0, 1.0, 0.0) if abs(n[1]) < 0.9 else (1.0, 0.0, 0.0))); b1 = cross(n, a1)
    ring = [sp.v(add(base_c, add(mul(a1, 0.005 * math.cos(2 * math.pi * k / 3)), mul(b1, 0.005 * math.sin(2 * math.pi * k / 3)))))
            for k in range(3)]
    tip = sp.v(add(base_c, mul(n, 0.022))); inside = add(base_c, mul(n, 0.004))
    for k in range(3):
        sp.face((ring[k], ring[(k + 1) % 3], tip), 'spike', [(1 + 4 * k, 9), (5 + 4 * k, 9), (3 + 4 * k, 1)],
                [('spike', k / 3, 0.0), ('spike', (k + 1) / 3, 0.0), ('spike', k / 3, 1.0)], 'spike', inside)
    sp.face(tuple(ring), 'spike_b', [(1, 9)] * 3, [('spike', 0.0, 0.0)] * 3, 'spike', inside)
    tip0 = math.dist(sp.P[tip], base_c)
    anchor(sp, 'spike_base', ring, parent='skin')
    rep['spike_seat'] = seat(G, sp)
    rb = mul(add(add(sp.P[ring[0]], sp.P[ring[1]]), sp.P[ring[2]]), 1 / 3)
    chk['spike seated (base <= -1.4 mm)'] = rep['spike_seat']['spike_base']['signed_mm_max'] <= -1.4
    chk['spike tip carried rigidly'] = abs(math.dist(sp.P[tip], rb) - tip0) < 0.001
    spike_paint = lambda a, n: mix((220, 210, 180), (90, 80, 60), a[2])
    at2 = place_in_atlas(used, (14, 10))
    write_piece_atlas(G, sp, spike_paint, (14, 10), at2, lay, tex_name)
    # 5. a head shell (a cap) with hair 'hide': the hair's triangles go to a body variant
    hy = J['head'][1]
    hair_mask = dict(tone_masks(G)).get('hair_color') or ([m for _, m in tone_masks(G)][1:2] or [None])[0]
    hair = set(tone_tris(G, hair_mask)); rep['hair_tris'] = len(hair)
    crown = max(G['V'][i][1] for fi in range(len(G['T'])) if fi not in hair for i in G['T'][fi])     # the scalp's top
    cap = [fi for fi in tris_where(G, lambda p, r: r == 'head' and p[1] > hy + 0.6 * (crown - hy)) if fi not in hair]
    rep['cap'] = write_shell_layer(G, 'test_cap', cap, 0.008, lay, clear_tris=[fi for fi in range(len(G['T'])) if fi not in hair])
    rep['cap_paint'] = render_paint_layer(G, lambda p, n, r: (110, 40, 36), lay, 'test_cap', select=set(cap))
    layers = [Layer('test_bracers', 'arms', 'paint', 'test', 'Bracers (paint)', paint=bracer, built=True),
              Layer('test_vest', 'torso', 'both', 'test', 'Vest (shell, body hidden)', hide=vest, built=True),
              Layer('test_flap', 'waist', 'mesh', 'test', 'Flap (piece)', bone='root', built=True),
              Layer('test_spike', 'arms', 'mesh', 'test2', 'Spike (anchored piece)', bone='fore_L', built=True),
              Layer('test_cap', 'head', 'both', 'test', 'Cap (hair hidden)', hair='hide', built=True)]
    sets = [LayerSet('test', 'Test', [L['id'] for L in layers if L['set'] == 'test'], built=True),
            LayerSet('planned', 'Planned', [], built=False)]
    rep['set_problems'] = check_sets(layers, sets)
    combos, rep['variants'] = write_hiding_variants(G, layers, sets, os.path.join(out_dir, 'variant'), hair_tris=sorted(hair))
    rep['style_models'] = combos
    # the set's union variant when it wears two hiding layers (a cap over hair and a vest); on a bald base only the
    # vest hides, so its own variant is the one to join
    vrel = combos[0]['model'] if combos else next((L['variant'] for L in layers if L.get('variant')), None)
    var = os.path.join(os.path.dirname(G['path']), vrel) if vrel else None
    chk['a body variant written'] = bool(var and os.path.exists(var))
    chk['union variant iff two hiding layers'] = bool(combos) == (sum(1 for L in layers if L.get('variant') and L['set'] == 'test') >= 2)
    opts = viewer_options(layers, sets, rel, G)
    json.dump({'options': opts, 'style_models': combos, 'layers': layer_records(layers), 'sets': sets},
              open(os.path.join(lay, 'layer_options.json'), 'w'), indent=1)
    rep['options'] = [(o['id'], [c['label'] for c in o['choices']], o['default']) for o in opts]
    chk['outfit option first, every default None'] = opts[0]['id'] == 'outfit' and all(o['default'] == 0 for o in opts)
    # 6. joined preview (what the viewer shows with the test set on) and the anchor / orphan check on the flap and spike
    parts = [os.path.join(lay, n + '_atlas.gltf') for n in ('test_vest', 'test_flap', 'test_cap')]
    ovs = [os.path.join(lay, n + '_overlay.png') for n in ('test_bracers', 'test_vest', 'test_flap', 'test_cap')]
    rep['joined'] = join_for_preview(G, parts, ovs, os.path.join(out_dir, 'joined', 'layers_test.gltf'), base_model=var)
    clips = list(G['A'].get('anims', {}))
    use = [clip or clips[0]] if clips else []
    names = ['test_flap', 'test_spike']; paths = [os.path.join(lay, n + '_atlas.gltf') for n in names]
    ja = os.path.join(out_dir, 'joined', 'anchored_test.gltf')
    info = join_for_preview(G, paths, [], ja, clips={c: c for c in use})
    joined_anchors(info, names, paths, os.path.splitext(ja)[0] + '.anchors.json')
    ar = check_anchors(ja, clips=use, frames=4)
    rep['anchors'] = {k: ar[k] for k in ('anchors', 'anchors_declared', 'clips', 'pass')}
    rep['anchors']['floating'] = [(x['part'], x['component'], x['nearest_mm']) for x in ar['orphans']['floating']]
    chk['anchor check passes (2 anchors, bind + 4 frames)'] = ar['anchors_declared'] == 2 and ar['pass']
    # every written model shares the base's bones; mask overlays match the overlays' alpha
    for f in sorted(os.listdir(lay)):
        if f.endswith('.gltf'): chk['bones: ' + f] = gltf_io.read_gltf(os.path.join(lay, f))[0]['bones'] == G['A']['bones']
    if var: chk['bones: variant'] = gltf_io.read_gltf(var)[0]['bones'] == G['A']['bones']
    for n in ('test_bracers', 'test_vest', 'test_cap'):
        a = Image.open(os.path.join(lay, n + '_overlay.png')).getchannel('A'); m = Image.open(os.path.join(lay, n + '_mask_overlay.png')).getchannel('A')
        chk[n + ' mask == alpha'] = a.tobytes() == m.tobytes()
    chk['overlay size == atlas'] = Image.open(G['tex']).size == Image.open(os.path.join(lay, 'test_vest_overlay.png')).size
    rep['checks'] = chk
    rep['pass'] = all(chk.values())
    return rep


if __name__ == '__main__':
    if '--selftest' in sys.argv:
        a = [x for x in sys.argv[1:] if not x.startswith('--')]
        if len(a) < 2: sys.exit('usage: python layers.py --selftest <base.gltf> <scratch out dir> [clip]')
        r = selftest(a[0], a[1], a[2] if len(a) > 2 else None)
        print(json.dumps(r, indent=1, default=str))
        print('\nselftest: %s (%d of %d checks)' % ('PASSED' if r['pass'] else 'FAILED', sum(r['checks'].values()), len(r['checks'])))
        sys.exit(0 if r['pass'] else 1)
    else:
        print(__doc__)

"""Scenery: trees, bushes, grass, plants, mushrooms, rocks, crystals, logs, stumps, simple props, buildings, kits, furniture and other things as data. Standard library only.

WHY. The look comes from few triangles placed with intent: a trunk of five sides, a handful of cut-out cards, one small texture. So a species is
DATA (a JSON descriptor): one or more hand-shaped BASES (a trunk with limbs, a stump, a rock, or nothing) with named SOCKETS, a pool of PARTS,
and ranges. A seed picks and poses the parts. Every visible piece is authored; chance only chooses. An engine that has the exported base, parts and
sidecar needs section 1 to 5 below to grow the same tree from the same seed; it never needs the geometry builders.

API
  load(path)                         validate(species) -> [error, ...]        resolve(species) -> (every default written out, info)
  Species(species)                   .d (resolved) .info .bases {id: Built} .parts {id: Built} .groups [(name, group)]
      Built: .mesh (Mesh), .sockets [Socket], .foot (radius of its contact with the ground), .cut_v, .cut_t (first alpha-tested corner and triangle)
  assemble(species, seed, lod=0) -> Instance     .seed .base .placements .pose .mesh() (merged, unposed)  .posed(at=(0, 0, 0), turn=0) (in the world)
  floating(instance) -> [(what, centre, triangles)]          what nothing holds, found on the merged triangles by geometry alone (anchor.find_floating)
  export(species, folder, ...)       see scn_cli (lp scn export): variants, trunk, parts, sidecar, golden values
  schema_md()                        every key, its type, default and meaning
  Files beside this one add shapes, pictures, checks and finishing steps: scn_registry.py says how. Materials: scn_materials.py.
A baked mesh is {'P', 'N', 'UV', 'C' (rgb per corner or None), 'T', 'cut': bool per triangle, 'own': owner per triangle ('base', or 'n:group.NN:part', n the placement's number)}.
With materials, nodes or an "after" (Species.rich) it also has, per triangle, 'M' (index into Species.mats; '' there is the atlas), 'node' (into Instance.nodes, 0 the
body) and 'piece' (into Instance.pieces), and mesh(hide=[names], state={name: value}) leaves nodes out or moves them.

SPACE. Metres, +Y up, right-handed (glTF; a left-handed engine negates x, as for effects). The pivot is the middle of the foot, on the ground at y = 0.
Quaternions are x, y, z, w. A PART grows along its own +Y from its pivot (the attach point) and its +Z is its upper side: a leaf card's face looks
along +Z, a canopy fan's hub is the pivot and its top looks along +Y. A SOCKET is a frame of the same kind: +Y the growth, +Z the upper side.
Texture (0, 0) is the image's top left. In every region the top is the tip and the bottom the root.

=================================================================================================
THE ASSEMBLY CONTRACT (what a port must reproduce; tests/test_scenery.py has known answers, `lp scn export` writes golden.json)

1 Random numbers are fx.py's (its contract 1): hash(seed, layer, i, channel) and rnd = (hash >> 8) / 2^24, all unsigned 32-bit.
    stream(name) = FNV-1a, 32 bits, over the UTF-8 name: h = 2166136261; per byte: h = (h ^ byte) * 16777619.
  layer is 0 for the instance's own draws and stream(group's name) for a group's, so editing one pool never moves another group. channel is one of
  CH below. A RANGE is a number x (always x) or [lo, hi]: lo + (hi - lo) * rnd. Draws have no order: each is addressed by its numbers.
2 The instance, layer 0, i = 0:
    base   the bases in their order; x = rnd(BASE) * (sum of weights); the first whose running sum is over x (the last if none is)
    pose   scale = range(SCALE); width = range(WIDTH); yaw = 360 rnd(YAW) with yaw "free", else that many degrees;
           lean = range(LEAN) degrees when rnd(LEAN_IF) < lean_share, else 0; toward azimuth 360 rnd(LEAN_AZ)
    light  azimuth 360 rnd(LIGHT): the side the crown grew toward (3); phase = rnd(PHASE), for sway and anything else that must not run in step
    tint   k = 1 - tint_value * rnd(TINT_V); w = tint_warm * (2 rnd(TINT_H) - 1); colour = (k (1 + w), k, k (1 - w)) / (1 + |w|)
3 The groups, in the order of "groups", each over the sockets of that group on the chosen base, in index order (k = 0, 1, ...; i = k). Then the
  sockets on the parts just placed: level by level, placement by placement in the order placed, groups in their order. There
    i = hash(parent's i, stream(parent's group), k, CHILD) (the seed argument is the parent's i), and the set number g = the same with k = 65535; on the base g = 0.
    fill   N sockets in the set; f = range(FILL, i = g); n = floor(f N + 0.5), at least "min", at most N. The n sockets with the smallest rnd(RANK, i)
           are filled (equal: the smaller k first), and are visited in index order
    pick   of the pool entries whose t window holds the socket's t and whose "max" (over the whole instance, per group) is not reached: as "base", on PICK. None left: empty
    size   s = range(SIZE) * curve(by_height, t) * socket scale * (1 + light_bias * cos(a - light)), a = atan2(growth.z, growth.x) of the socket on the
           instance; 1 when the growth is within 0.05 of vertical in x and z both. (curve: fx.py's contract 2)
    level  q0 = socket q, brought up in the unposed instance's own space, wherever its parent has carried it: with "level" L, q0 = turn(d, L A) * q0, d = q0 (0, 1, 0)
           its growth; then with "flat" F, q0 = turn(d, F A) * q0, d = q0 (0, 0, 1) its upper side. A is the angle between d and straight up, and turn(d, a) the
           rotation by a about (-d.z, 0, d.x), normalised (that is under 1e-6 long: about (1, 0, 0)): the shortest way up. A fan's face looks along its growth, a card's along its upper side
    turn   pitch, swing, roll = range(PITCH), range(SWING), range(ROLL) + roll_step * k, degrees
           q = q0 * Rz(swing) * Rx(pitch) * Ry(roll)      (pitch lifts the growth toward the upper side, swing turns it sideways, roll spins it)
    shift  position = socket position + socket q * (range(SHIFT_X), 0, range(SHIFT_Z)) metres: ground sockets only, so nothing leaves its parent
    mirror when rnd(MIRROR) < mirror, the part's x is negated first (positions, normals) and its triangles are wound the other way
  A part's vertex v goes to position + q * (s v); a socket on a part goes the same way: part q * socket q, scale times s. On a
  mirrored part the socket's position has x negated and its q is (x, -y, -z, w) first; what it holds has its own mirror draw.
  With lod L > 0, groups whose lod_drop >= 3 - L (and what hangs on them) are left out AFTER every draw.
4 Merging: the base's corners, then each placement's, in order: one mesh, one texture.
    normals   n = q n, then for the part's corners from cut_v on: n = normalise(lerp(n, (0, 1, 0), up)), "up" of the part: canopies are lit like ground
    winding   a triangle from cut_t on whose own normal looks away from the sum of its corners' normals has its last two corners swapped. A foliage
              material draws both sides with the normal AS STORED (it does not flip it for back faces)
    colour    tint * (1 - s (1 - min(1, max(0, y) / h))) with ground_shade [s, h], y in the unposed mesh. All 1: no colours are written
5 The pose is the object's transform, not baked: v -> at + (0, -drop, 0) + Q (scale width x, scale y, scale width z), Q = lean about (sin az, 0, -cos az)
  after yaw about +Y, drop = foot * scale * width * sin(lean), which keeps the raised side of the foot in the ground.
6 Sway (optional, for a shader; nothing is baked): a point at height y of an object H tall moves along the wind by
  amount_m * (y / H)^2 * sin(2 pi (time / period_s + phase)).
7 Fade: an object with camera.blocks_camera, when it stands between the camera and the player, goes from 255 to fade_alpha in fade_time_s and back, as
  a whole, by a 4 x 4 ordered dither (fragment kept while alpha / 255 > (BAYER[y & 3][x & 3] + 0.5) / 16), shadow kept.
8 detail_min: the object is left out where the player's detail (0..1) is lower.
9 Materials and nodes. Only for a species that has "materials", "nodes" or "after"; any other is exactly 1 to 8. The draws are the same. The merged triangles are then grouped
  by node, in the order of Instance.nodes, then by material, in the order the descriptor names them (the atlas first), each group in the order of 4: one glTF node a node, one primitive a material.
    node   a piece names it; without a name it goes with what it grows from: a part goes to the node of the piece its socket is on, or of the part that holds it. A chimney
           on a roof that hides, hides. Pieces of a part that name a node give each placed copy a node of its own (<name>.<placement number>), its parent the node the copy is on
    hide   a node that is hidden takes the nodes under it along
    move   geometry is stored closed (value 0) relative to the pivot. turn, spin: value degrees about axis through pivot, right-handed; slide: value metres along axis.
           A node's motion happens inside its parent's. On a mirrored copy the pivot and a slide's axis have x negated, a turn's axis y and z; a slide's metres scale with the copy
================================================================================================="""
import difflib, json, math, os, sys

if __name__ == '__main__' or 'lowpoly' not in sys.modules: sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lowpoly import anchor, contract, fx, gltf_io, scn_materials, scn_registry as registry  # noqa: E402
from lowpoly.fx import _add, _sub, _mul, _dot, _cross, _norm, _lerp, _len, qrot, qmul, turn, curve, pick, span, rnd, hash32, TAU, QID, M32, _isnum  # noqa: E402

SCN_VERSION = 1
KINDS = ('tree', 'bush', 'grass', 'plant', 'mushroom', 'rock', 'crystal', 'log', 'prop', 'building', 'kit', 'item', 'furniture', 'statue')
STYLES = ('classic', 'rich')
GOLDEN = 137.50776
BAYER = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))
UP = (0.0, 1.0, 0.0)


class CH:
    """the random channels (contract 2 and 3)"""
    BASE, SCALE, WIDTH, YAW, LEAN_IF, LEAN, LEAN_AZ, TINT_V, TINT_H, LIGHT, PHASE = range(11)
    FILL, RANK, PICK, SIZE, PITCH, SWING, ROLL, MIRROR, SHIFT_X, SHIFT_Z, CHILD = range(20, 31)
    SHAPE = 99              # the builders' own draws (authoring: they never depend on the instance's seed)


class ScnError(fx.FxError):
    """a descriptor that can't be built; .errors lists every fault"""


def stream(name):
    h = 2166136261
    for b in name.encode('utf-8'): h = (h ^ b) * 16777619 & M32
    return h


# ------------------------------------------------------------------ the schema: key: (type, default, meaning), as in fx.py
SPECIES = {
    'scn_version': ('int', 1, 'this format'),
    'name': ('str', None, 'the piece\'s own name (required)'),
    'about': ('str', '', 'what it is, for people'),
    'kind': (KINDS, None, 'what it is (required): picks profiles/scn/kind-<kind>.json, its defaults and check ranges'),
    'style': (STYLES, 'rich', 'rich: many small folded cards, nearly level, 256 px, 100 to 270 triangles a tree; classic: a few big canopy fans, 128 px, 40 to 70 triangles. profiles/scn/style-<style>.json'),
    'biome': ('str', None, 'a palette range: profiles/scn/biome-<biome>.json'),
    'profiles': ('strs', [], 'more profile layers'),
    'seed': ('int', 0, 'the AUTHORING seed: another set of lumps and jitters in the shapes themselves, the same for every instance'),
    'textures': ({'file': ('str', None, 'a finished RGBA atlas beside the descriptor; without it scn_textures draws one from the regions'),
                  'size': ('vec2', None, 'pixels, powers of two (default: the profile\'s)'),
                  'cutoff': ('num', 0.5, 'the alpha test'),
                  'surface': (('auto', 'opaque', 'mask', 'blend'), 'auto', 'auto: mask when a region is cut out, else opaque; blend: glassy crystals'),
                  'regions': ('dict', {}, 'named rectangles of the atlas: see Region'),
                  'palette': ('dict', {}, '{name: "#rrggbb"}: the colours the motifs use (scn_textures.PALETTE names them). {"from": "autumn"} takes a whole season or biome (scn_textures.PALETTES), its snow and lost leaves included; colours named beside it win'),
                  'sets': ('dict', {}, 'other textures for the same meshes: {name: {"file" or "palette", "about"}} (snow, autumn, dead)')}, {}, 'one atlas for the whole species'),
    'bases': ('dict', None, '{id: Base}: the trunk, the rock, the clump (required); several are picked by weight'),
    'parts': ('dict', {}, '{id: Part}: what the sockets may hold'),
    'groups': ('dict', {}, '{socket group: Group}: how its sockets are filled, in this order'),
    'instance': ({'scale': ('range', [0.8, 1.2], 'uniform size'), 'width': ('range', [0.95, 1.05], 'x and z times this on top'),
                  'yaw': ('yaw', 'free', '"free" or degrees'), 'lean_deg': ('range', [1, 5], 'how far it leans'), 'lean_share': ('num', 0, 'how many lean at all, 0 to 1'),
                  'tint_value': ('num', 0, 'up to this much darker (baked in the vertex colours; the measured games have none)'),
                  'tint_warm': ('num', 0, 'up to this much warmer or colder')}, {}, 'what every placed copy rolls'),
    'camera': ({'blocks_camera': ('bool', False, 'fades when it hides the player'), 'fade_alpha': ('int', 255, '0 gone, 255 solid'), 'fade_time_s': ('num', 0.3, 'seconds')}, {}, 'near-camera fade'),
    'detail_min': ('num', 0, 'left out under this detail setting (0 to 1)'),
    'sway': ({'period_s': ('num', 3.3, 'seconds a swing'), 'amount_m': ('num', 0.05, 'at the top')}, None, 'moves in the wind'),
    'ground_shade': ('vec2', None, '[strength, metres]: vertices near the ground darker'),
    'fill': ('nums', None, 'its own outline, [lo, hi]: the crown\'s area over its hull\'s from the side, from how the species grows (a birch 0.40 to 0.62, an oak 0.55 to 0.80), in place of the kind\'s range'),
    'flags': ('strs', [], 'why a palette is out of its kind\'s range on purpose: autumn, dead, snow, gem, blossom. open: a crown that is thin by nature (a palm), so scn.outline does not call it bare. dense: a thick evergreen. grown: a full-grown tree at forest scale, 11 to 32 m'),
    'materials': ('dict', {}, '{name: Material}: whole pictures that repeat, laid on in metres; a piece takes one with "material", or a band of it with "name/band"'),
    'library': ('library', None, 'a file of materials that several species share, beside the descriptor: {"mat_version": 1, "name", "materials", "palette", "sets"}'),
    'nodes': ('dict', {}, '{name: Node}: what hides or moves by itself (a roof, a door, a lid); a piece goes to one with "node"'),
    'class': ('str', None, 'what sort of its kind: picks its budget in targets.json "scn_classes" (building: hut, house, hall, tower, bridge ...). A base may say its own'),
    'after': ('dict', {}, '{step: settings}: finishing steps after assembly, from the *_hooks.py files (ruin, wear, growth)'),
    'variants': ('int', 6, 'how many baked copies lp scn export writes'),
    'vary': ('vary', None, 'seeded shapes: "auto", or {"auto": bool, "<where>": {"<key>": [lo, hi]}}: what a number may change about the trunks, rocks and limbs themselves (lowpoly/scn_vary.py). Left out, the shapes are as drawn; lp scn vary then uses "auto"'),
    'varieties': ('ids', None, 'the numbers kept from lp scn vary, 7 for variety 7: what lp scn export bakes, instead of "variants"'),
}
REGION = {
    'rect': ('nums', None, '[u0, v0, u1, v1], 0 to 1, top left first (required). Bark that repeats along a trunk (tile_m) needs v 0 to 1'),
    'motif': ('str', None, 'what scn_textures draws there (required): scn_textures.MOTIFS'),
    'cut': ('bool', None, 'has transparent texels (default: the motif\'s; say it when textures.file has a motif of your own)'),
    'args': ('dict', {}, 'the motif\'s own arguments'),
    'palette': ('dict', {}, 'colours of this region alone, over the species\' and the set\'s: a brown skirt under a green crown'),
    'seed': ('int', None, 'another drawing of the same motif (default: its place in the list)'),
}
BASE = {
    'weight': ('num', 1, 'chance against the other bases'),
    'pieces': ('list', [], 'its geometry: see Piece. Empty: the parts stand on the ground'),
    'sockets': ('dict', {}, '{group: Sockets}'),
    'class': ('str', None, 'its own class, over the species\' (a kit: wall, corner, floor ...)'),
}
NODE = {
    'hide': ('bool', False, 'the engine may hide it (a roof over the player)'), 'shown': ('bool', True, 'false: hidden until something happens (the broken state)'),
    'move': (('turn', 'slide', 'spin'), None, 'turn: a hinge (door, lid); slide: a drawer, a portcullis; spin: a wheel, without end'),
    'pivot': ('vec3', [0, 0, 0], 'a point on the hinge, in the space of the base (or of the part, for a part\'s own pieces)'), 'axis': ('vec3', [0, 1, 0], 'turned about this, right-handed, or moved along it'),
    'range': ('vec2', None, '[from, to] in degrees, or metres for slide, around the closed 0 (default [0, 90], [0, 0.4]; spin [0, 360])'), 'state': ('num', 0, 'where it stands by default; pieces are drawn at 0, closed'),
    'parent': ('str', None, 'the node it is on (default: the body, or what holds the part)'), 'motion': ('dict', {}, 'how it moves, for the engine only: any names and numbers (open_s, overshoot_deg)'), 'about': ('str', '', ''),
}
PART = {
    'pieces': ('list', None, 'its geometry, its pivot the attach point (or write one piece\'s keys straight into the part)'),
    'sockets': ('dict', {}, '{group: Sockets}: parts on this part (a twig that holds leaves); two levels at most'),
    'up': ('num', None, 'how far the normals of its cut-out faces are turned to straight up (default 0.8; 0.25 for caps and shelves, which are solid things): canopies 0.8 to 1, upright blades and reeds 0.7 to 0.8, or half of them turn black'),
    'about': ('str', '', ''),
}
GROUP = {
    'fill': ('range', 1, 'share of the sockets that get a part'), 'min': ('int', 0, 'and at least this many'),
    'pool': ('list', None, '[{"part", "weight": 1, "max": per instance, "t": [from, to]}] (required)'),
    'size': ('range', [0.85, 1.15], 'part scale'), 'by_height': ('curve', 1, 'times this along t (a cone: [[0, 1], [1, 0.4]])'),
    'level': ('num', 0, '0 to 1: the growth turned to straight up, wherever the parent leans: 0.7 to 1 for canopy fans on limbs, which otherwise hang like umbrellas in the wind'),
    'flat': ('num', 0, '0 to 1: the upper side turned to straight up, so the growth goes level: 0.6 to 0.9 for leaf cards (strips) on limbs. pitch, swing and roll come after'),
    'pitch_deg': ('range', 0, 'growth lifted toward the upper side'), 'swing_deg': ('range', 0, 'growth turned sideways'),
    'roll_deg': ('range', 0, 'spun about its growth; [0, 360] for canopy fans'), 'roll_step_deg': ('num', 0, 'and this much more for each next socket'),
    'shift_m': ('range', 0, 'ground sockets: moved this far each way'), 'mirror': ('num', 0, 'share that is mirrored: twice the shapes for no more parts'),
    'light_bias': ('num', 0, 'bigger on one side of the crown, drawn per instance: 0.1 to 0.2'), 'lod_drop': ('int', 0, '2: dropped at LOD 1, 1: at LOD 2, 0: never'),
}
SOCKETS = {
    'layout': (('axis', 'spiral', 'tips', 'ring', 'dome', 'scatter', 'surface', 'points'), None,
               'required. axis: ON the middle line of a tube (canopy tiers); spiral: round a tube\'s side (branches); tips: tube ends; ring: a crown or rosette; '
               'dome: over a hemisphere; scatter: on the ground; surface: on a rock or log; points: given'),
    'on': ('names', None, 'the piece or pieces they sit on (ring: its end; "limb*" takes all that start so). count is for each'),
    'count': ('int', 1, 'how many (axis, spiral: nodes)'), 'per_node': ('int', 1, 'spiral: 1 alternate, 2 opposite pairs, 3 or more a whorl'),
    'from': ('num', 0, 'axis, spiral: first, share of the tube\'s length'), 'to': ('num', 1, 'and last'), 'power': ('num', 1, 'under 1: closer together toward the top'),
    'divergence_deg': ('num', GOLDEN, 'the next one turned by: 137.5 most trees, 180 two rows (elm, grass), 90 with per_node 2 crossed pairs (ash, maple), 144 oak. ring: 0 spaces them evenly'),
    'start_deg': ('num', 0, 'the first one\'s azimuth: 0 = +X, 90 = +Z'), 'jitter_deg': ('num', 4, 'each off its azimuth by up to this (authoring)'),
    'angle_deg': ('curve', 60, 'spiral: growth from the tube\'s own direction, along t: [[0, 80], [1, 40]] is low branches flat, high ones steep'),
    'level': ('num', 0, '0 to 1: growth turned toward straight up (leaf fans on slanting limbs)'),
    'sink': ('num', None, 'spiral: 0 on the bark to 1 on the middle line (default 0.1). tips: 0 the very end, 1 a tenth down (default 0: nothing pokes out over a crown). surface, scatter: metres under the surface (default 0.01)'),
    'radius_m': ('num', 0, 'ring, dome, scatter'), 'height_m': ('num', 0, 'ring, dome: over the pivot'), 'lean_deg': ('range', 0, 'ring: from the axis, inner to outer; scatter: outward at the rim'),
    'elev_deg': ('range', [10, 80], 'dome, surface: from the horizon up'), 'scale': ('curve', 1, 'size along t'),
    'node': ('str', None, 'what they hold goes to this node (default: the node of the piece they are on)'),
    'points': ('list', [], 'points: [{"at": [x, y, z], "growth": [..], "up": [..], "t", "ground": bool}]'),
}
ANY = {
    'id': ('str', None, 'a name (default: shape and index)'), 'shape': ('str', None, 'required: one of the shapes below'), 'region': ('str', None, 'the atlas region (this or a material is required)'),
    'material': ('material', None, 'or one of "materials", "name" or "name/band", laid on in metres'),
    'uv': (('auto', 'plane', 'box', 'grain', 'path', 'fit'), 'auto', 'how a material lies on one of the shapes below: plane: each flat face true to scale; box: from the six sides, joined up over a lumpy form; grain: along the piece, another strip for each face; path: round and along a tube; fit: once over a card. auto: what suits the shape'),
    'node': ('node', None, 'the node it goes to (default: the body, or what its part is on)'),
    'role': (registry.ROLES, None, 'what it does in the whole, for later steps such as ruin: wall, roof, beam, foot ... (default: the shape\'s own)'), 'thick_m': ('num', None, 'its real thickness, where the shape does not know it'),
    'rests_on': ('strs', None, 'the ids of the pieces that carry it, or "ground" (default: found from what touches it below)'),
    'at': ('vec3', [0, 0, 0], 'where its pivot goes'), 'rot_deg': ('vec3', [0, 0, 0], 'turned about x, then y, then z'), 'seed': ('int', 0, 'another draw of its lumps'),
    'on': ('str', None, 'or: grown from an earlier tube of this base or part'), 't': ('num', 0.5, 'on: how far along it'), 'azimuth_deg': ('num', 0, 'on: round it'),
    'angle_deg': ('num', 45, 'on: from its direction'), 'sink': ('num', 1, 'on: 0 at the bark, 1 at the middle line (its whole foot hidden)'),
}
_END = ('none', 'flat', 'broken', 'hollow')
_TIP = (('point', 'square'), 'square', 'square: a card, the picture has the outline; point: a triangle, for blades')
SHAPES = {
    'tube': ('trunk, limb, twig, stem, log', {
        'length_m': ('num', 1, ''), 'radius_m': ('num', 0.1, 'at the foot'), 'tip': ('num', 0, 'end radius, share of the foot\'s; 0 is a point'), 'taper': ('num', 1, 'under 1 thins early, over 1 late'),
        'sides': ('int', 5, 'trunks 4 to 6, twigs 3'), 'rings': ('rings', 0, 'rings between the ends: a count, or shares of the length'), 'bend_deg': ('num', 0, 'curves toward its upper side'), 'bend_az_deg': ('num', 0, 'or toward this side'),
        'wobble_m': ('num', 0, 'rings moved off the line, authoring seed'), 'lumps': ('num', 0, 'radius uneven by this share'), 'flare': ('num', 1, 'foot this much wider'), 'flare_m': ('num', 0.3, 'over this length'),
        'points': ('list', None, 'or the middle line itself: [[x, y, z, radius], ...]'), 'tile_m': ('num', None, 'the region repeats every so many metres along it (default, for bark, planks and stone of the atlas\' whole height: whatever keeps the texels square)'),
        'wraps': ('int', None, 'the region goes this many times round it (default: as many as the style\'s texel density asks for)'),
        'cap': (_END, 'none', 'the end: open or pointed; flat: sawn; broken: torn into tongues, closed inside; hollow: torn, and one looks in'), 'cap_foot': ('end', 'none', 'the foot end, the same four'), 'cap_region': ('str', None, 'flat, broken: a disc (rings); hollow: a strip (hollow)'), 'cap_material': ('material', None, 'with a material: the ends\' own'),
        'splinter_m': ('num', 0.1, 'broken, hollow: how far the tongues stand out, uneven and higher on one side'), 'hollow_m': ('num', None, 'hollow: how deep (default 1.6 radii)')}),
    'roots': ('ridged roots round a tube\'s foot (on: the tube), 4 triangles each', {
        'count': ('int', 4, ''), 'length_m': ('num', 0.6, 'out from the trunk'), 'height_m': ('num', 0.4, 'up the trunk'), 'width': ('num', 1, 'share of the trunk\'s radius'), 'start_deg': ('num', 20, '')}),
    'skirt': ('a low collar round a tube\'s foot (on: the tube) that runs out over the ground; the region a radial picture whose torn edge is the rim: roots, moss, litter, pebbles', {
        'reach': ('num', 2.2, 'its radius, times the foot\'s'), 'height_m': ('num', 0.3, 'up the trunk'), 'sides': ('int', 6, ''), 'ragged': ('num', 0.12, 'rim uneven by this share'), 'lift_m': ('num', 0.015, 'the rim over the ground')}),
    'patch': ('moss or snow lying on an earlier piece (over): its own upward faces once more, a finger\'s breadth out, cut to one picture seen from above, whose torn edge is the border', {
        'over': ('str', None, 'the piece it lies on (required)'), 'size_m': ('num', 1, 'the picture spans this'), 'long_m': ('num', None, 'and this along long_deg (default: the same)'), 'long_deg': ('num', 0, 'azimuth of the long side'),
        'steep_deg': ('num', 65, 'faces steeper than this stay bare'), 'lift_m': ('num', 0.012, 'off the surface')}),
    'fan': ('a canopy umbrella: triangles round a hub, the region a picture seen from above', {
        'radius_m': ('num', 1, ''), 'sides': ('int', 5, '4 shows the whole square, 5 and up a disc, 3 a triangle'), 'slope_deg': ('num', 25, 'rim under the hub; negative is a cup'),
        'ragged': ('num', 0.08, 'rim uneven by this share'), 'squash': ('num', 1, 'z times this')}),
    'strip': ('a leaf, frond, blade or bent card, from its root edge out', {
        'length_m': ('num', 1, ''), 'width_m': ('num', 0.4, ''), 'segments': ('int', 1, 'along it'), 'bend_deg': ('num', 0, 'droops by this much at the tip'), 'fold_deg': ('num', 0, 'the two halves drop from the midrib'),
        'fold': (('rib', 'corner', 'kite'), 'rib', 'rib: along the middle; corner: a 2-triangle quad bent on its diagonal; kite: 2 triangles that meet in a ridge from root to tip, for the motifs that grow from corner to corner (sprig, needles): the cheapest leafy bough'), 'root': ('num', 1, 'root width, share'), 'tip': _TIP}),
    'cross': ('upright cards through one line', {'length_m': ('num', 1, 'height'), 'width_m': ('num', 1, ''), 'planes': ('int', 2, ''), 'segments': ('int', 1, ''), 'bend_deg': ('num', 0, ''), 'fold_deg': ('num', 0, ''), 'tip': _TIP}),
    'tuft': ('a rosette or tussock of strips from one point', {
        'count': ('int', 8, ''), 'length_m': ('range', [0.4, 0.7], ''), 'width_m': ('num', 0.08, ''), 'segments': ('int', 1, ''), 'lean_deg': ('range', [10, 45], 'innermost to outermost'), 'bend_deg': ('num', 20, ''), 'fold_deg': ('num', 0, ''),
        'radius_m': ('num', 0.05, 'the foot'), 'divergence_deg': ('num', GOLDEN, ''), 'root': ('num', 1, ''), 'tip': (('point', 'square'), 'point', _TIP[2])}),
    'cap': ('a mushroom cap; its pivot the top of the stem', {
        'radius_m': ('num', 0.2, ''), 'height_m': ('num', 0.12, ''), 'sides': ('int', 8, ''), 'rings': ('int', 1, 'between rim and top'), 'lip_m': ('num', 0.02, 'the rim hangs under the pivot'), 'round': ('num', 0.6, '0 a cone, 1 a dome'),
        'gills': ('str', None, 'region of the underside (none: open)'), 'squash': ('num', 1, 'z times this'), 'wave': ('num', 0.12, 'the rim dips and rises by this share of the radius, lowest on one side'), 'ragged': ('num', 0.07, 'rim uneven by this share')}),
    'shelf': ('a bracket: half a disc growing out of what it sits on', {'radius_m': ('num', 0.2, ''), 'thick_m': ('num', 0.06, ''), 'sides': ('int', 4, '')}),
    'hull': ('a rock: the hull of scattered points, chipped by planes, its base open in the ground', {
        'size_m': ('vec3', [1, 0.7, 0.9], 'width, height over the ground, depth'), 'points': ('int', 16, 'how many corners it starts from: about 2 triangles each'), 'rough': ('num', 0.2, 'how uneven'), 'chips': ('int', 2, 'flat faces cut off'),
        'sink_m': ('num', 0.08, 'the open base this far down'), 'facet': ('num', 0.6, '0 smooth shading, 1 hard faces'), 'tile_m': ('num', None, 'a region that is the whole image repeats every so many metres')}),
    'shard': ('a crystal: a prism with an off-centre point', {'length_m': ('num', 1, ''), 'radius_m': ('num', 0.15, ''), 'sides': ('int', 5, ''), 'foot': ('num', 0.7, 'foot width, share'), 'shoulder': ('num', 0.7, 'where the point begins'), 'sink_m': ('num', 0.05, '')}),
    'box': ('planks, posts, crates, blocks; its pivot the middle of the bottom', {'size_m': ('vec3', [0.5, 0.5, 0.5], ''), 'top': ('num', 1, 'top size, share'), 'warp': ('num', 0, 'corners off by this share of the smallest side'), 'bottom': ('bool', False, 'closed below'), 'grain': (('y', 'x', 'z'), 'y', 'the side the image\'s height runs along; its width is laid across the widest side square to that, and narrower sides take a strip of it'),
        'tile_m': ('num', None, 'the region repeats every so many metres along the grain (default: once over the length)')}),
    'lathe': ('a turned form (jar, barrel, post, stalk) from a profile', {'profile': ('list', None, '[[radius, height], ...] from the foot up'), 'sides': ('int', 7, ''), 'tile_m': ('num', None, ''), 'cap': ('bool', True, 'closed on top'), 'cap_region': ('str', None, ''), 'cap_material': ('material', None, 'with a material: the top\'s own')}),
}


SOLIDS = ('cap', 'shelf')                                  # cut out at the rim, but lit as what they are


def schema_md():
    out = []
    def table(title, tab):
        out.extend(['## ' + title, '', '| Key | Type | Default | Meaning |', '|---|---|---|---|'])
        for k, (typ, d, why) in tab.items():
            out.append('| %s | %s | %s | %s |' % (k, typ if isinstance(typ, str) else 'object' if isinstance(typ, dict) else ' / '.join(typ), '' if d is None else json.dumps(d), why))
            if isinstance(typ, dict):
                for k2, (t2, d2, w2) in typ.items(): out.append('| &nbsp;&nbsp;%s.%s | %s | %s | %s |' % (k, k2, t2 if isinstance(t2, str) else ' / '.join(t2), '' if d2 is None else json.dumps(d2), w2))
        out.append('')
    for t, tab in (('Species', SPECIES), ('Region (in "textures.regions")', REGION), ('Material (in "materials")', scn_materials.MATERIAL), ('Node (in "nodes")', NODE), ('Base (in "bases")', BASE), ('Part (in "parts")', PART), ('Group (in "groups")', GROUP),
                   ('Sockets (in a base\'s or part\'s "sockets")', SOCKETS), ('Piece (in "pieces"): every shape', ANY)): table(t, tab)
    for s, (why, tab) in SHAPES.items(): table('Shape "%s": %s' % (s, why), tab)
    registry.load('hooks')
    for s, f in registry.FIELDS.items():
        if f['keys']: table('Field "%s"%s: %s' % (s, ', {name: ...}' if f['many'] else '', f['about']), f['keys'])
    for s, a in registry.AFTER.items(): table('After "%s": %s' % (s, a['about']), a['keys'])
    return '\n'.join(out)


# ------------------------------------------------------------------ validation
_name = lambda x: isinstance(x, str) and x != ''
_OWN = {'material': (_name, 'a material, "name" or "name/band"'), 'node': (_name, 'a node\'s name'), 'piece': (_name, 'a piece\'s id'), 'library': (lambda x: isinstance(x, (str, dict)), 'a file\'s path'), 'vary': (lambda x: x == 'auto' or isinstance(x, dict), '"auto" or an object'), 'ids': (lambda x: isinstance(x, list) and all(isinstance(v, int) and not isinstance(v, bool) and 0 <= v <= M32 for v in x) and len(set(x)) == len(x), 'a list of different whole numbers, 0 and up'),
        'end': (lambda x: isinstance(x, bool) or x in _END, 'one of ' + ', '.join(_END)), 'yaw': (lambda x: x == 'free' or _isnum(x), '"free" or degrees'), 'names': (lambda x: isinstance(x, str) or (isinstance(x, list) and x and all(isinstance(v, str) for v in x)), 'a piece\'s id or a list of them'),
        'rings': (lambda x: (isinstance(x, int) and not isinstance(x, bool) and 0 <= x <= 24) or (isinstance(x, list) and all(_isnum(v) and 0 < v < 1 for v in x) and x == sorted(x)), 'a count (0 to 24) or rising shares between 0 and 1')}


def _check(tab, d, where, err):
    """fx.py's table check, with this format's own types"""
    if not isinstance(d, dict): err.append('%s: must be an object' % where); return False
    n = len(err); fx._check({k: v for k, v in tab.items() if not (isinstance(v[0], str) and v[0] in _OWN)}, {k: v for k, v in d.items() if not (k in tab and isinstance(tab[k][0], str) and tab[k][0] in _OWN)}, where, err)
    for k, v in d.items():
        if k in tab and isinstance(tab[k][0], str) and tab[k][0] in _OWN and v is not None and not _OWN[tab[k][0]][0](v): err.append('%s.%s: %s is not %s' % (where, k, json.dumps(v)[:80], _OWN[tab[k][0]][1]))
    return len(err) == n


def _inst_check(sp, err):
    i = sp.get('instance')
    if isinstance(i, dict) and 'yaw' in i and not _OWN['yaw'][0](i['yaw'] if i['yaw'] is not None else 'free'): err.append('species.instance.yaw: %s is not "free" or degrees' % json.dumps(i['yaw'])[:60])
    t = dict(SPECIES); sub = dict(t['instance'][0]); del sub['yaw']; t['instance'] = (sub, {}, ''); s = dict(sp)
    for k in ('vary', 'varieties', 'library'):
        del t[k]; v = s.pop(k, None)
        if v is not None and not _OWN[SPECIES[k][0]][0](v): err.append('species.%s: %s is not %s' % (k, json.dumps(v)[:80], _OWN[SPECIES[k][0]][1]))
    if isinstance(i, dict): s['instance'] = {k: v for k, v in i.items() if k != 'yaw'}
    fx._check(t, s, 'species', err)


def _near(name, have):
    n = difflib.get_close_matches(str(name), [str(h) for h in have], 1); return ' (did you mean %r?)' % n[0] if n else ' (have: %s)' % (', '.join(map(str, have)) or 'none')


def _match(on, ids):
    """the piece ids that "on" names, in the pieces' order"""
    want = [on] if isinstance(on, str) else on or []
    return [i for i in ids if any(w == i or (w.endswith('*') and i.startswith(w[:-1])) for w in want)]


def _pieces(owner):
    """a base's or part's pieces, ids filled in; a part may be one piece written inline"""
    ps = owner.get('pieces')
    if ps is None and 'shape' in owner: ps = [{k: v for k, v in owner.items() if k not in PART}]
    return [dict(p, id=p.get('id') or '%s_%d' % (p.get('shape'), i)) if isinstance(p, dict) else p for i, p in enumerate(ps or [])]


def validate(species):
    """every fault that would stop the species being built, or make it silently not what was meant; [] when sound. Style is lp scn check's job"""
    err = []
    if not isinstance(species, dict): return ['species: must be an object']
    _inst_check(species, err)
    for k in ('name', 'kind', 'bases'):
        if not species.get(k): err.append('species: %r is required' % k)
    if species.get('scn_version', 1) != SCN_VERSION: err.append('species: scn_version %r, this plugin reads %d' % (species['scn_version'], SCN_VERSION))
    if err: return err
    try: sp = _merged(species)[0]
    except fx.FxError as e: return e.errors
    tx = sp.get('textures') or {}; regions = tx.get('regions') or {}; bases, parts, groups = sp['bases'], sp.get('parts') or {}, sp.get('groups') or {}
    if tx.get('size') and any(v != int(v) or int(v) & (int(v) - 1) or not 8 <= v <= 2048 for v in tx['size']): err.append('textures.size: powers of two, 8 to 2048')
    if tx.get('cutoff') is not None and not 0 < tx['cutoff'] < 1: err.append('textures.cutoff: between 0 and 1')
    from lowpoly import scn_textures
    for n, r in regions.items():
        w = 'textures.regions.%s' % n
        if not _check(REGION, r, w, err): continue
        q = r.get('rect')
        if not q or len(q) != 4 or not (0 <= q[0] < q[2] <= 1 and 0 <= q[1] < q[3] <= 1): err.append('%s.rect: [u0, v0, u1, v1] inside 0 to 1, u0 < u1, v0 < v1' % w)
        if not isinstance(r.get('motif'), str) or not r['motif']: err.append('%s: needs a "motif"' % w)
        elif not tx.get('file') and r['motif'] not in scn_textures.MOTIFS: err.append('%s.motif: no motif %r%s' % (w, r['motif'], _near(r['motif'], scn_textures.MOTIFS)))
        elif not tx.get('file') and isinstance(r.get('args'), dict):
            has = scn_textures.MOTIFS[r['motif']]['args']; err += ['%s.args.%s: %s has %s' % (w, k, r['motif'], ', '.join(has) or 'no arguments') for k in r['args'] if k not in has] + ['%s.args.%s: a number' % (w, k) for k, v in r['args'].items() if k in has and (isinstance(v, bool) or not isinstance(v, (int, float)))]
    for n, s in (tx.get('sets') or {}).items():
        if not isinstance(s, dict) or set(s) - {'file', 'palette', 'materials', 'about', 'flags'} or not (s.get('file') or s.get('palette') or s.get('materials')): err.append('textures.sets.%s: {"file" or "palette", "materials", "about", "flags"}' % n)
    for w, pal in [('textures.regions.%s.palette' % n, r['palette']) for n, r in regions.items() if isinstance(r, dict) and isinstance(r.get('palette'), dict)] + [('textures.palette', tx.get('palette') or {})] + [('textures.sets.%s.palette' % n, s['palette']) for n, s in (tx.get('sets') or {}).items() if isinstance(s, dict) and isinstance(s.get('palette'), dict)]:
        for k, v in pal.items():
            if k == 'from':
                if not isinstance(v, str) or v not in scn_textures.PALETTES: err.append('%s.from: no palette %r%s' % (w, v, _near(str(v), scn_textures.PALETTES)))
            elif not (isinstance(v, str) and fx._iscol(v)): err.append('%s.%s: "#rrggbb", got %s' % (w, k, json.dumps(v)[:40]))
    err += scn_materials.faults(sp); mats, nodes = sp.get('materials') or {}, sp.get('nodes') or {}; _node_faults(nodes, err); _field_faults(sp, nodes, mats, err); _after_faults(sp.get('after') or {}, err); made = {g for n, s in _steps(sp.get('after') or {}) if s['sockets'] and not any(e.startswith('after.') for e in err) for g in s['sockets'](_fill(s['keys'], sp['after'][n]))}
    ins = sp.get('instance') or {}
    if ins.get('scale') is not None and min(span(ins['scale'])) <= 0 or ins.get('width') is not None and min(span(ins['width'])) <= 0: err.append('instance: scale and width over 0')
    for k in ('lean_share', 'tint_value', 'tint_warm'):
        if ins.get(k) is not None and not 0 <= ins[k] <= 1: err.append('instance.%s: 0 to 1' % k)
    cam = sp.get('camera') or {}
    if cam.get('fade_alpha') is not None and not 0 <= cam['fade_alpha'] <= 255: err.append('camera.fade_alpha: 0 to 255')
    if sp.get('detail_min') is not None and not 0 <= sp['detail_min'] <= 1: err.append('detail_min: 0 to 1')
    if not 0 <= (sp.get('variants') if sp.get('variants') is not None else 6) <= 64: err.append('variants: 0 to 64')
    sound = {n: r if not any(e.startswith('textures.regions.%s' % n) for e in err) else {} for n, r in regions.items()}      # a faulty region is named once, not by every piece on it
    has, own_groups = {}, set()                                  # group -> where its sockets are; the groups that shapes make by themselves
    for owner, tab, what in [(b, BASE, 'bases.%s' % n) for n, b in bases.items()] + [(p, PART, 'parts.%s' % n) for n, p in parts.items()]:
        if not isinstance(owner, dict): err.append('%s: must be an object' % what); continue
        inline = tab is PART and 'shape' in owner
        if inline and owner.get('pieces') is not None: err.append('%s: either "pieces" or one piece\'s keys, not both' % what); continue
        if not _check(tab, {k: v for k, v in owner.items() if not inline or k in PART}, what, err): continue
        if tab is PART and not _pieces(owner): err.append('%s: needs a "shape" or "pieces"' % what)
        if tab is BASE and not owner.get('pieces') and not owner.get('sockets'): err.append('%s: neither pieces nor sockets' % what)
        if tab is BASE and (owner.get('weight') if owner.get('weight') is not None else 1) <= 0: err.append('%s.weight: over 0' % what)
        ids, tubes = [], []
        for i, p in enumerate(_pieces(owner)):
            w = '%s.pieces[%d]' % (what, i) if not inline else what
            if not isinstance(p, dict): err.append('%s: must be an object' % w); continue
            if not isinstance(p.get('shape'), str) or p['shape'] not in SHAPES: err.append('%s.shape: no shape %r%s' % (w, p.get('shape'), _near(p.get('shape'), SHAPES))); continue
            tab2 = dict(ANY, **SHAPES[p['shape']][1])
            if not _check(tab2, p, '%s (%s)' % (w, p['id']), err): continue
            _piece_faults(p, '%s (%s)' % (w, p['id']), sound, tubes, err, ids, mats, nodes)
            s_ = registry.SHAPES.get(p['shape'])
            if s_ and s_['sockets'] and not err: gives = s_['sockets'](_fill(tab2, p)); [has.setdefault(g, []).append(what) for g in gives]; own_groups |= set(gives)
            if p['id'] in ids: err.append('%s: the id %r is used twice' % (w, p['id']))
            ids.append(p['id'])
            if p['shape'] == 'tube' or p['shape'] == 'lathe' and p.get('material'): tubes.append(p['id'])
        for g, s in (owner.get('sockets') or {}).items():
            w = '%s.sockets.%s' % (what, g); has.setdefault(g, []).append(what)
            if not _check(SOCKETS, s, w, err): continue
            if s.get('node') is not None and s['node'] not in nodes: err.append('%s.node: no node %r%s' % (w, s['node'], _near(s['node'], nodes)))
            lay = s.get('layout'); n = (s.get('count') if s.get('count') is not None else 1) * (s.get('per_node') or 1)
            if not lay: err.append('%s: needs a "layout" (%s)' % (w, ', '.join(SOCKETS['layout'][0]))); continue
            if not 1 <= n <= 400: err.append('%s: 1 to 400 sockets' % w)
            if lay in ('axis', 'spiral', 'tips', 'surface') and not s.get('on'): err.append('%s: "%s" needs "on"' % (w, lay))
            if s.get('on') and not _match(s['on'], tubes if lay != 'surface' else ids): err.append('%s.on: %s names no %s here%s' % (w, json.dumps(s['on']), 'tube' if lay != 'surface' else 'piece', _near(s['on'], tubes if lay != 'surface' else ids)))
            if lay == 'points' and not s.get('points'): err.append('%s: needs "points"' % w)
            for j, q in enumerate(s.get('points') or []):
                if not isinstance(q, dict) or set(q) - {'at', 'growth', 'up', 't', 'ground'} or fx._bad('vec3', q.get('at')) or any(k in q and fx._bad('vec3', q[k]) for k in ('growth', 'up')): err.append('%s.points[%d]: {"at": [x, y, z], "growth", "up", "t", "ground"}' % (w, j))
            f, t = s.get('from') if s.get('from') is not None else 0, s.get('to') if s.get('to') is not None else 1
            if not 0 <= f <= t <= 1: err.append('%s: 0 <= from <= to <= 1' % w)
            if lay == 'scatter' and tab is PART: err.append('%s: "scatter" lies on the ground: only on a base' % w)
            if lay in ('dome', 'scatter') and not s.get('radius_m') and n > 1: err.append('%s: needs a "radius_m"' % w)
    for g, d in groups.items():
        w = 'groups.%s' % g
        if not _check(GROUP, d, w, err): continue
        if d.get('size') is not None and not 0 < span(d['size'])[0] <= span(d['size'])[1] <= 100: err.append('%s.size: over 0, at most 100, low before high' % w)
        if g not in has and g not in made: err.append('%s: no base or part has sockets of this name%s' % (w, _near(g, has)))
        if g in has and g in made: err.append('%s: a finishing step makes sockets of this name, so no base or part may' % w)
        pool = d.get('pool')
        if not pool: err.append('%s: needs a "pool"' % w); continue
        for j, e in enumerate(pool):
            if not isinstance(e, dict) or set(e) - {'part', 'weight', 'max', 't'}: err.append('%s.pool[%d]: {"part", "weight", "max", "t"}' % (w, j)); continue
            if not isinstance(e.get('part'), str) or e['part'] not in parts: err.append('%s.pool[%d]: no part %r%s' % (w, j, e.get('part'), _near(e.get('part'), parts)))
            if not _isnum(e.get('weight', 1)) or e.get('weight', 1) <= 0: err.append('%s.pool[%d].weight: over 0' % (w, j))
            if 'max' in e and (not isinstance(e['max'], int) or e['max'] < 1): err.append('%s.pool[%d].max: a whole number from 1' % (w, j))
            if 't' in e and (fx._bad('vec2', e['t']) or e['t'][0] > e['t'][1]): err.append('%s.pool[%d].t: [from, to]' % (w, j))
        for k in ('level', 'flat'):
            if d.get(k) is not None and not 0 <= d[k] <= 1: err.append('%s.%s: 0 to 1' % (w, k))
        f = d.get('fill')
        if f is not None and not 0 <= span(f)[0] <= span(f)[1] <= 1: err.append('%s.fill: 0 to 1, low then high' % w)
        if d.get('size') is not None and min(span(d['size'])) <= 0: err.append('%s.size: over 0' % w)
        if d.get('shift_m') is not None and max(map(abs, span(d['shift_m']))) > 1e4: err.append('%s.shift_m: over 10 km' % w)
        if d.get('shift_m') is not None and span(d['shift_m']) != (0, 0):
            if any(not o.startswith('bases.') or not isinstance((bases[o[6:]].get('sockets') or {}).get(g), dict) or bases[o[6:]]['sockets'][g].get('layout') not in ('scatter', 'points') for o in has.get(g, [])): err.append('%s.shift_m: only for sockets on the ground (scatter, points); it would lift a part off what holds it' % w)
    for g in has:
        if g not in groups and g not in own_groups: err.append('groups: nothing fills the sockets %r (of %s)' % (g, ', '.join(has[g])))
    if err: return err
    def depth(pid, seen):
        if pid in seen: err.append('parts.%s: it can hold itself' % pid); return 0
        return 1 + max([depth(e['part'], seen + (pid,)) for g in [x for x in has if 'parts.' + pid in has[x] and x in groups] for e in groups[g]['pool']] or [0])
    for b in bases.values():
        for g in b.get('sockets') or {}:
            for e in groups[g]['pool']:
                if not err and depth(e['part'], ()) > 3: err.append('parts.%s: parts on parts go two levels deep at most' % e['part'])
    for n, b in bases.items():                                   # seeds that grow nothing at all would reach the engine as an empty mesh
        if not b.get('pieces') and all(int(span(groups[g].get('fill') if groups[g].get('fill') is not None else 1)[0] * (s.get('count') or len(s.get('points') or []) or 1) * (s.get('per_node') or 1) + 0.5) < 1 and not groups[g].get('min') for g, s in (b.get('sockets') or {}).items()): err.append('bases.%s: no pieces, and every group on it may come out empty: give one a "min" or a higher "fill"' % n)
    if err: return err
    try: Species(species, check=False)
    except ScnError as e: return err + e.errors
    from lowpoly import scn_vary
    return err + scn_vary.faults(species)


def _node_faults(nodes, err):
    for n, d in nodes.items():
        w = 'nodes.%s' % n
        if not n or n == 'body' or '.' in n: err.append('%s: another name: "body" is what does not move, and a "." counts copies' % w)
        if not _check(NODE, d, w, err): continue
        q = d.get('range'); mv = d.get('move')
        if d.get('parent') is not None and d['parent'] not in nodes: err.append('%s.parent: no node %r%s' % (w, d['parent'], _near(d['parent'], nodes)))
        if not mv and (q is not None or d.get('state')): err.append('%s: "range" and "state" need a "move" (turn, slide or spin)' % w)
        if d.get('axis') is not None and _len(d['axis']) < 1e-6: err.append('%s.axis: a direction' % w)
        lo, hi = q or _RANGE.get(mv, (0, 0))
        if lo > hi or not lo <= 0 <= hi: err.append('%s.range: [from, to] around 0, which is closed' % w)
        elif mv != 'spin' and not lo <= (d.get('state') or 0) <= hi: err.append('%s.state: inside its range, %g to %g' % (w, lo, hi))
    for n in nodes:
        seen, x = [], n
        while isinstance(nodes.get(x), dict) and x not in seen: seen.append(x); x = nodes[x].get('parent')
        if x in seen: err.append('nodes.%s: it is its own parent' % n)


_RANGE = {'turn': (0, 90), 'slide': (0, 0.4), 'spin': (0, 360)}


def _field_faults(sp, nodes, mats, err):
    for n, f in registry.FIELDS.items():
        v = sp.get(n); n0 = len(err)
        if v is None: continue
        for w, x in ((('%s.%s' % (n, k), x) for k, x in v.items()) if f['many'] else ((n, v),)) if f['keys'] else ():
            if not _check(f['keys'], x, w, err): continue
            for k, y in x.items():
                t = f['keys'][k][0]
                if t == 'node' and y is not None and y not in nodes: err.append('%s.%s: no node %r%s' % (w, k, y, _near(y, nodes)))
                if t == 'material' and y is not None and scn_materials.ref_fault(y, mats): err.append('%s.%s: %s' % (w, k, scn_materials.ref_fault(y, mats)))
        if len(err) == n0: err += ['%s: %s' % (n, x) for x in f['faults'](sp, v) or []]


def fields(d): """what the species says in registered fields"""; return {n: d[n] for n in registry.FIELDS if d.get(n) is not None}


def _steps(after):
    """[(name, its registration)] in the order they run"""
    if after: registry.load('hooks')
    return sorted(((n, registry.AFTER[n]) for n in after if n in registry.AFTER), key=lambda x: (x[1]['order'], x[0]))


def _after_faults(after, err):
    _steps(after)
    for n, s in after.items():
        if n not in registry.AFTER: err.append('after.%s: no such step%s%s' % (n, _near(n, registry.AFTER), registry.broken()))
        else: _check(registry.AFTER[n]['keys'], s, 'after.%s' % n, err)


def _piece_faults(p, w, regions, tubes, err, have=(), mats={}, nodes={}):
    tab = dict(ANY, **SHAPES[p['shape']][1]); mat = p.get('material'); mine = registry.SHAPES.get(p['shape']); n0 = len(err)
    for k, v in p.items():
        t = tab[k][0]
        if v is None: continue
        if t == 'material' and scn_materials.ref_fault(v, mats): err.append('%s.%s: %s' % (w, k, scn_materials.ref_fault(v, mats)))
        if t == 'node' and v not in nodes: err.append('%s.%s: no node %r%s' % (w, k, v, _near(v, nodes)))
        if t == 'piece' and v not in have: err.append('%s.%s: %r is not an earlier piece%s' % (w, k, v, _near(v, have)))
    if p.get('thick_m') is not None and p['thick_m'] <= 0: err.append('%s.thick_m: over 0' % w)
    for x in p.get('rests_on') or []:
        if x != 'ground' and x not in have: err.append('%s.rests_on: %r is not an earlier piece, or "ground"%s' % (w, x, _near(x, have)))
    if mine:
        if not mat: err.append('%s: needs a "material": the shape %s is mapped in metres' % (w, p['shape']))
        if p.get('region') is not None: err.append('%s.region: the shape %s takes a "material"' % (w, p['shape']))
        f = _fill(tab, p)
        if f['on'] is not None and f['on'] not in tubes: err.append('%s.on: %r is not an earlier tube%s' % (w, f['on'], _near(f['on'], tubes)))
        if mine['faults'] and len(err) == n0: err += ['%s: %s' % (w, x) for x in mine['faults'](f) or []]
        return
    if mat:
        for k in ('region', 'cap_region', 'gills', 'tile_m', 'wraps'):
            if p.get(k) is not None: err.append('%s.%s: goes with an atlas region; this piece has a material%s' % (w, k, ', which has its own tile_m' if k == 'tile_m' else ' (cap_material)' if k == 'cap_region' else ''))
        if len(err) > n0: return
    elif p.get('cap_material') is not None: err.append('%s.cap_material: goes with a "material"; with a region it is cap_region' % w)
    def reg(k, need):
        if not p.get(k):
            if need: err.append('%s: needs a "%s"' % (w, k))
        elif p[k] not in regions: err.append('%s.%s: no region %r%s' % (w, k, p[k], _near(p[k], regions)))
    from lowpoly import scn_textures
    if any(p.get(k) is not None and not isinstance(p[k], str) for k in ('region', 'cap_region', 'gills')): return      # the table check has said so
    reg('region', not mat); reg('cap_region', False); reg('gills', False); f = _fill(dict(ANY, **SHAPES[p['shape']][1]), p); s = p['shape']
    if f['on'] is not None and f['on'] not in tubes: err.append('%s.on: %r is not an earlier tube%s' % (w, f['on'], _near(f['on'], tubes)))
    if s in ('roots', 'skirt') and f['on'] is None: err.append('%s: %s need%s "on", the trunk' % (w, s, '' if s == 'roots' else 's'))
    if s == 'patch' and f['over'] not in have: err.append('%s.over: %r is not an earlier piece%s' % (w, f['over'], _near(f['over'], have)))
    fr = scn_textures.MOTIFS.get((regions.get(p.get('region')) or {}).get('motif'), {}).get('frame') if isinstance(regions.get(p.get('region')), dict) else None
    if fr and (fr == 'corner') != (s == 'strip' and f['fold'] == 'kite'): err.append('%s: %s' % (w, 'the motif %s grows from corner to corner: a strip with "fold": "kite"' % regions[p['region']]['motif'] if fr == 'corner' else 'a kite needs a motif that grows from corner to corner (%s)' % ', '.join(k for k, m in scn_textures.MOTIFS.items() if m['frame'] == 'corner')))
    if not 0 <= f['t'] <= 1: err.append('%s.t: 0 to 1' % w)
    for k in ('length_m', 'radius_m', 'width_m', 'height_m', 'thick_m', 'tile_m', 'hollow_m', 'size_m' if s == 'patch' else 'tile_m', 'long_m', 'reach', 'taper', 'flare_m'):
        if k in f and f[k] is not None and k not in ('points',) and min(span(f[k])) <= 0 and not (s == 'tuft' and k == 'radius_m' and f[k] == 0): err.append('%s.%s: over 0' % (w, k))
    lo = {'tube': 3, 'fan': 3, 'cap': 4, 'shelf': 2, 'shard': 3, 'lathe': 3, 'skirt': 4}
    if 'sides' in f and not lo[s] <= f['sides'] <= 24: err.append('%s.sides: %d to 24' % (w, lo[s]))
    for k in ('segments', 'planes', 'count'):
        if k in f and not 1 <= f[k] <= 64: err.append('%s.%s: 1 to 64' % (w, k))
    if s in ('hull', 'box') and min(f['size_m']) <= 0: err.append('%s.size_m: over 0' % w)
    if s == 'hull' and not 8 <= f['points'] <= 60: err.append('%s.points: 8 to 60' % w)
    if s == 'fan' and not -80 <= f['slope_deg'] <= 85: err.append('%s.slope_deg: -80 to 85' % w)
    if s == 'tube' and f['points'] is not None and (len(f['points']) < 2 or any(not isinstance(q, list) or len(q) != 4 or not all(map(_isnum, q)) or q[3] < 0 for q in f['points'])): err.append('%s.points: two or more [x, y, z, radius]' % w)
    if s == 'lathe' and (not f['profile'] or len(f['profile']) < 2 or any(fx._bad('vec2', q) or q[0] < 0 for q in f['profile'])): err.append('%s.profile: two or more [radius, height]' % w)
    r = regions.get(p.get('region'))
    if f.get('tile_m') and isinstance(r, dict) and r.get('rect') and (r['rect'][1] > 0 or r['rect'][3] < 1): err.append('%s.tile_m: only a region from v 0 to 1 repeats; %r is part of the height' % (w, p['region']))
    if s == 'hull' and f['tile_m'] and isinstance(r, dict) and r.get('rect') != [0, 0, 1, 1]: err.append('%s.tile_m: a rock\'s image repeats only when its region is the whole atlas' % w)


# ------------------------------------------------------------------ resolving
def load(path):
    try: d = fx.load(path); return scn_materials.load_library(d, os.path.dirname(os.path.abspath(path))) if isinstance(d, dict) and d.get('library') else d
    except ScnError: raise
    except fx.FxError as e: raise ScnError([x.replace('effect not found', 'species not found') for x in e.errors])


def _fill(tab, d): return fx._fill(tab, d)


def _merged(species):
    """(the species with its profiles' "set" under its own keys, info)"""
    names = ['scn/kind-' + str(species.get('kind')), 'scn/style-' + str(species.get('style') or SPECIES['style'][1])] + (['scn/biome-' + species['biome']] if species.get('biome') else []) + list(species.get('profiles') or [])
    try: L = contract.layers(names)
    except contract.ContractError as e: raise ScnError(str(e))
    sets, ranges, rules, kind = {}, {}, [], species.get('kind')
    for n, p in L:
        for k, v in (p.get('set') or {}).items():
            if '.' in k:                                         # a style's own default for one kind: "tree.textures"
                a, k = k.split('.', 1)
                if a != kind: continue
            sets[k] = dict(sets[k], **v) if isinstance(v, dict) and isinstance(sets.get(k), dict) else v
        for k, v in (p.get('ranges') or {}).items():
            a, _, b = k.partition('.')
            if a in KINDS:
                if a != kind: continue
                k = b
            ranges[k] = v
        rules += p.get('rules') or []
    out = dict(sets)
    for k, v in species.items():
        if v is not None: out[k] = dict(sets[k], **v) if isinstance(v, dict) and isinstance(sets.get(k), dict) else v
    return out, dict(layers=[n for n, _ in L], ranges=ranges, rules=rules)


def resolve(species, check=True):
    if check:
        errs = validate(species)
        if errs: raise ScnError(errs)
    m, info = _merged(species); d = _fill(SPECIES, m); d['textures']['size'] = [int(x) for x in d['textures']['size'] or (128, 128)]
    from lowpoly import scn_textures
    for n, r in d['textures']['regions'].items():
        r = d['textures']['regions'][n] = _fill(REGION, r)
        if r['cut'] is None: r['cut'] = bool(scn_textures.MOTIFS.get(r['motif'], {}).get('cut'))
    for n, f in registry.FIELDS.items():
        if d.get(n) is not None and f['keys']: d[n] = {k: _fill(f['keys'], x) for k, x in d[n].items()} if f['many'] else _fill(f['keys'], d[n])
    scn_materials.resolve(d); d['nodes'] = {n: _fill(NODE, x) for n, x in d['nodes'].items()}; d['after'] = {n: _fill(s['keys'], d['after'][n]) for n, s in _steps(d['after'])}
    for x in d['nodes'].values(): x['range'] = list(x['range'] or _RANGE.get(x['move'], (0, 0)))
    d['bases'] = {n: _fill(BASE, b) for n, b in d['bases'].items()}; d['parts'] = {n: dict(_fill(PART, {k: v for k, v in p.items() if k in PART}), pieces=_pieces(p)) for n, p in d['parts'].items()}
    for o in list(d['bases'].values()) + list(d['parts'].values()):
        o['pieces'] = [_fill(dict(ANY, **SHAPES[p['shape']][1]), p) for p in _pieces(o)]; o['sockets'] = {g: _fill(SOCKETS, s) for g, s in o['sockets'].items()}
    holes = lambda x: d['materials'][scn_materials.split(x['material'])[0]]['alpha'] == 'mask' if x['material'] else d['textures']['regions'].get(x['region'], {}).get('cut')
    for p in d['parts'].values():
        if p['up'] is None: p['up'] = 0.25 if all(x['shape'] in SOLIDS or not holes(x) for x in p['pieces']) else 0.8
    d['groups'] = {g: _fill(GROUP, x) for g, x in d['groups'].items()}
    for g in d['groups'].values(): g['pool'] = [dict({'weight': 1}, **e) for e in g['pool']]
    if d['textures']['surface'] == 'auto': d['textures']['surface'] = 'mask' if any(r['cut'] for r in d['textures']['regions'].values()) else 'opaque'
    return d, info


# ------------------------------------------------------------------ meshes and frames
class Mesh:
    """corners (P, N, UV) and triangles T; cut: per triangle, alpha-tested; ink: per triangle (material or None: the piece's own, node or None), what pen() last said"""
    def __init__(self): self.P, self.N, self.UV, self.T, self.cut, self.ink, self._pen = [], [], [], [], [], [], (None, None)

    def v(self, p, n, uv): self.P.append(tuple(p)); self.N.append(n); self.UV.append(uv); return len(self.P) - 1

    def tri(self, a, b, c, cut=False): self.T.append((a, b, c)); self.cut.append(cut); self.ink.append(self._pen)

    def pen(self, skin=None, node=None):
        """what the next triangles are of: a Skin (or a material's name) and a node"""
        self._pen = (getattr(skin, 'name', skin), node); return self

    def face(self, ps, skin, uvs=None, n=None):
        """a flat polygon with a material: counter-clockwise from outside, mapped true to scale unless uvs are given. The pen's node stays"""
        n = n or _norm(_cross(_sub(ps[1], ps[0]), _sub(ps[2], ps[0]))); was = self._pen; self._pen = (skin.name, was[1]); self.flat(ps, uvs or [skin.plane(p, n) for p in ps], skin.cut, n); self._pen = was

    def flat(self, ps, uvs, cut=False, n=None):
        """a polygon of its own corners, one normal"""
        n = n or _norm(_cross(_sub(ps[1], ps[0]), _sub(ps[2], ps[0]))); i = [self.v(p, n, u) for p, u in zip(ps, uvs)]
        for k in range(1, len(i) - 1): self.tri(i[0], i[k], i[k + 1], cut)

    def add(self, m, at=(0.0, 0.0, 0.0), q=QID, s=1.0, only=None):
        """only: True the cut triangles, False the solid ones"""
        use = {}
        for t, c, k in zip(m.T, m.cut, m.ink):
            if only is not None and c != only: continue
            self.tri(*[use.setdefault(i, len(self.P) + len(use)) for i in t], c); self.ink[-1] = k
        for i in sorted(use, key=use.get): self.P.append(_add(at, qrot(q, _mul(m.P[i], s)))); self.N.append(qrot(q, m.N[i])); self.UV.append(m.UV[i])
        return self


class Rolls:
    """a builder's own numbers: fixed by the species (its authoring seed, the piece), never by the instance"""
    def __init__(self, seed, name): self.a, self.k = (seed & M32, stream(name)), 0
    def __call__(self, lo=0.0, hi=1.0): self.k += 1; return lo + (hi - lo) * rnd(self.a[0], self.a[1], self.k, CH.SHAPE)


def frame_q(growth, up):
    """the rotation whose +Y is growth and +Z the part of up square to it"""
    y = _norm(growth); z = _sub(up, _mul(y, _dot(up, y)))
    if _len(z) < 1e-5:
        r = (0.0, 0.0, 1.0) if abs(y[2]) < 0.9 else (1.0, 0.0, 0.0); z = _sub(r, _mul(y, _dot(r, y)))
    z = _norm(z); x = _cross(y, z); return gltf_io.mat_to_q([*x, 0, *y, 0, *z, 0, 0, 0, 0, 1])[0]


def axis_q(axis, deg): a = math.radians(deg) / 2; s = math.sin(a); return (axis[0] * s, axis[1] * s, axis[2] * s, math.cos(a))


class Line:
    """a tube's middle line: points, radii, and a frame carried along without twist"""
    def __init__(self, P, R):
        self.P, self.R = P, R; self.L = [0.0]
        for a, b in zip(P, P[1:]): self.L.append(self.L[-1] + math.dist(a, b))
        D = [_norm(_sub(P[min(i + 1, len(P) - 1)], P[max(i - 1, 0)])) for i in range(len(P))]; e1 = fx.basis(D[0])[0]; self.F = []
        for d in D: e1 = _norm(_sub(e1, _mul(d, _dot(e1, d))), fx.basis(d)[0]); self.F.append((e1, d, _cross(e1, d)))

    def at(self, t):
        """(point, direction, e1, e2, radius) at share t of the length"""
        x = max(0.0, min(1.0, t)) * self.L[-1]; i = next((k for k in range(len(self.L) - 2) if x <= self.L[k + 1]), len(self.L) - 2); s = (x - self.L[i]) / max(1e-9, self.L[i + 1] - self.L[i])
        a, b = self.F[i], self.F[i + 1]; d = _norm(_lerp(a[1], b[1], s)); e1 = _norm(_sub(_lerp(a[0], b[0], s), _mul(d, _dot(_lerp(a[0], b[0], s), d))))
        return _lerp(self.P[i], self.P[i + 1], s), d, e1, _cross(e1, d), self.R[i] + (self.R[i + 1] - self.R[i]) * s

    def moved(self, at, q):
        o = Line.__new__(Line); o.P, o.R, o.L = [_add(at, qrot(q, p)) for p in self.P], self.R, self.L; o.F = [tuple(qrot(q, e) for e in f) for f in self.F]; return o


class Rect:
    """an atlas region, held half a texel inside its border so that neighbours never bleed in. At the picture's own edge only a cut-out needs it: the texture
    repeats, so a card's tip would show the opaque root of the row below as a dashed line; bark must reach the edge to tile"""
    def __init__(self, r, size, want=0):
        """want: the pixels a metre the style asks of bark; only a region of the atlas' whole height, with a motif that repeats, can be tiled for it"""
        from lowpoly import scn_textures
        u0, v0, u1, v1 = r['rect']; self.px = ((u1 - u0) * size[0], (v1 - v0) * size[1]); self.want = want if v0 == 0 and v1 == 1 and scn_textures.tiles(r['motif']) else 0
        h, w = 0.5 / size[1], 0.5 / size[0]; self.cut = c = r['cut']
        self.u0, self.u1 = u0 + w * (u0 > 0 or c), u1 - w * (u1 < 1 or c); self.v0, self.v1 = v0 + h * (v0 > 0 or c), v1 - h * (v1 < 1 or c)

    def __call__(self, u, v): return (self.u0 + (self.u1 - self.u0) * u, self.v0 + (self.v1 - self.v0) * v)


# ------------------------------------------------------------------ the shapes. Each: (piece, rolls, region, regions) -> (Mesh, Line or None)
def _bent(L, bend, az, n=24):
    """points along a line of length L that starts up +Y and has turned by bend toward azimuth az (90 = +Z) at its end: share -> point"""
    d = (math.cos(math.radians(az)), 0.0, math.sin(math.radians(az))); pts = [(0.0, 0.0, 0.0)]
    for k in range(n): a = math.radians(bend) * (k + 0.5) / n; pts.append(_add(pts[-1], _mul(_add(_mul(UP, math.cos(a)), _mul(d, math.sin(a))), L / n)))
    return lambda t: _lerp(pts[min(n - 1, int(t * n))], pts[min(n - 1, int(t * n)) + 1], t * n - min(n - 1, int(t * n)))


def _tube(k, R, rg, regs):
    n = k['sides']
    if k['points']: P, rad = [tuple(p[:3]) for p in k['points']], [p[3] for p in k['points']]
    else:
        ts = [0.0] + ([(i + 1.0) / (k['rings'] + 1) for i in range(k['rings'])] if isinstance(k['rings'], int) else list(k['rings'])) + [1.0]; L = k['length_m']; at = _bent(L, k['bend_deg'], 90 + k['bend_az_deg']); P, rad = [], []
        for i, t in enumerate(ts):
            p = at(t); r = k['radius_m'] * (1 - (1 - k['tip']) * t ** k['taper'])
            if k['flare'] != 1: r *= 1 + (k['flare'] - 1) * max(0.0, 1 - t * L / k['flare_m']) ** 2
            if 0 < i < len(ts) - 1:
                if k['wobble_m']: a = R(0, TAU); w = k['wobble_m'] * math.sqrt(R(0.2, 1)); p = _add(p, (w * math.cos(a), 0.0, w * math.sin(a)))
                r *= 1 + R(-1, 1) * k['lumps']
            P.append(p); rad.append(r)
    line = Line(P, rad); m = Mesh(); rows = []; end = len(P) - 1; T, W = k['tile_m'], k.get('wraps'); want = getattr(rg, 'want', 0); girth = TAU * max(1e-6, k['radius_m'] if not k['points'] else sorted(rad)[len(rad) // 2])
    if want:                                                     # square texels, and enough of them: a thick trunk takes the picture more than once round
        need = want * girth / rg.px[0] - 0.25; even = [w for w in range(1, n + 1) if -(-n // w) <= 1.5 * (n // w)]; W = W or next((w for w in even if w >= need), even[-1]); T = T or rg.px[1] / min(2.2 * want, W * rg.px[0] / girth)
    W = max(1, min(n, W or 1)); cuts = [int(n * j / float(W) + 0.5) for j in range(W + 1)]; cols = [(a, (a - x) / float(y - x)) for x, y in zip(cuts, cuts[1:]) for a in range(x, y + 1)]; at0 = {}
    for j, (a, _) in enumerate(cols): at0.setdefault(a, j)
    line.du, line.dv = W / girth, 1.0 / T if T else None
    def torn(i, how):
        """how far each side of an end stands out: tongues, longer on one side"""
        if how not in ('broken', 'hollow'): return [0.0] * n
        f = R(0, TAU); lim = 0.45 * (line.L[1] if i == 0 else line.L[-1] - line.L[-2]); return [max(-lim, k['splinter_m'] * (0.55 * math.cos(TAU * a / n - f) + (0.6 if a % 2 else -0.35) * R(0.5, 1.2))) for a in range(n)]
    hf = {True: 'flat', False: 'none'}.get(k['cap_foot'], k['cap_foot']); out_ = {end: torn(end, k['cap'])}; out_[0] = [-x for x in torn(0, hf)] if hf in ('broken', 'hollow') else [0.0] * n
    vof = lambda x: rg(0, 1)[1] - x / T if T else rg(0, 1 - max(0.0, min(1.0, x / line.L[-1])))[1]
    for i, (p, r, (e1, d, e2)) in enumerate(zip(P, rad, line.F)):
        j = min(i, end - 1); sl = (rad[j] - rad[j + 1]) / max(1e-9, line.L[j + 1] - line.L[j]); row = []
        for x, (a, u) in enumerate(cols):
            c, s = math.cos(TAU * a / n), math.sin(TAU * a / n); o = _add(_mul(e1, c), _mul(e2, s)); q = _add(p, _mul(o, r)); y = 0.0
            if r <= 1e-6: u = (u + cols[x + 1][1]) / 2 if x + 1 < len(cols) and cols[x + 1][0] > a else u
            elif i in out_: y = out_[i][a % n]; q = _add(q, _mul(d, y))
            row.append(m.v(q, _norm(_add(o, _mul(d, sl))), (rg(u, 0)[0], vof(line.L[i] + y))))
        rows.append(row)
    for i, (A, B) in enumerate(zip(rows, rows[1:])):
        for a in range(len(cols) - 1):
            if cols[a + 1][0] == cols[a][0]: continue
            if rad[i] > 1e-6: m.tri(A[a], B[a], A[a + 1], rg.cut)
            if rad[i + 1] > 1e-6: m.tri(A[a + 1], B[a], B[a + 1], rg.cut)
    cr = regs.get(k['cap_region']) or rg; line.side_t, line.cols = len(m.T), cols
    for how, i, sg in ((k['cap'], end, 1), (hf, 0, -1)):
        if how == 'none' or rad[i] <= 1e-6: continue
        ring = [m.P[rows[i][at0[a]]] for a in range(n)]; uv = [cr(0.5 + 0.5 * math.cos(TAU * a / n), 0.5 + 0.5 * math.sin(TAU * a / n)) for a in range(n)]; d = _mul(line.F[i][1], -sg)          # d looks in
        if how == 'broken':                                      # a hollow cone behind the tongues
            c = _add(P[i], _mul(d, 0.6 * k['splinter_m']))
            for a in range(n): b = (a + 1) % n; q = [c, ring[b], ring[a]] if sg > 0 else [c, ring[a], ring[b]]; m.flat(q, [cr(0.5, 0.5), uv[b], uv[a]] if sg > 0 else [cr(0.5, 0.5), uv[a], uv[b]], cr.cut)
        elif how == 'hollow':                                    # an inner wall down into the dark, the strip's foot
            z = min(0.45 * line.L[-1], k.get('hollow_m') or 1.6 * rad[i]); c, _, e1, e2, r = line.at(1 - z / line.L[-1] if sg > 0 else z / line.L[-1]); deep = [_add(c, _mul(_add(_mul(e1, math.cos(TAU * a / n)), _mul(e2, math.sin(TAU * a / n))), r * 0.72)) for a in range(n)]
            for a in range(n):
                b = (a + 1) % n; q, t = [ring[a], ring[b], deep[b], deep[a]], [cr(a / float(n), 0), cr((a + 1.0) / n, 0), cr((a + 1.0) / n, 1), cr(a / float(n), 1)]; m.flat(*((q, t) if sg > 0 else (q[::-1], t[::-1])), cr.cut)
            m.flat(deep[::-1] if sg > 0 else deep, [cr(0.5, 1)] * n, cr.cut)
        else: m.flat(ring[::-1] if sg > 0 else ring, uv[::-1] if sg > 0 else uv, cr.cut)
    return m, line


def _roots(k, R, rg, regs):
    """each a ridge: from a point up the bark over a knee to a toe under the ground, its foot inside the trunk. Textured at the trunk's own scale"""
    m, base = Mesh(), k['_on']; p0, d, e1, e2, r0 = base.at(0); hs = min(0.9, k['height_m'] / base.L[-1]); du, dv = getattr(base, 'du', 1 / (TAU * r0)), getattr(base, 'dv', None); whole = rg.px[1] and dv
    for i in range(k['count']):
        a = math.radians(k['start_deg'] + 360.0 * i / k['count'] + R(-18, 18)); L = k['length_m'] * R(0.7, 1.25); o, s = _add(_mul(e1, math.cos(a)), _mul(e2, math.sin(a))), _sub(_mul(e2, math.cos(a)), _mul(e1, math.sin(a)))
        c, _, _, _, r = base.at(hs * R(0.75, 1.2)); h = c[1] - p0[1]; w = r0 * k['width'] * R(0.42, 0.58); top = _add(c, _mul(o, r * 0.92)); knee = _add(_add(p0, _mul(o, r0 + L * 0.34)), _add((0, h * 0.20, 0), _mul(s, R(-0.07, 0.07) * L))); toe = _add(_add(p0, _mul(o, r0 + L)), _add((0, -0.05, 0), _mul(s, R(-0.22, 0.22) * L)))
        l, q = (_add(_add(p0, _mul(o, r0 * 0.7)), _add(_mul(s, x), (0, -0.05, 0))) for x in (-w, w)); y1 = math.dist(top, knee); y2 = y1 + math.dist(knee, toe); mid = _add(p0, _mul(o, r0 * 0.7)); f = dv if whole else 0.98 / (y2 + 0.01)
        at = lambda x, y: (rg(max(0.0, min(1.0, 0.5 + x * du)), 0)[0], rg(0, 0)[1] + y * f if whole else rg(0, y * f)[1])
        for tri, uv in (((top, knee, l), ((0, 0), (0, y1), (-w - h * 0.5, y1))), ((knee, toe, l), ((0, y1), (0, y2), (-w, y1 * 0.9))), ((top, q, knee), ((0, 0), (w + h * 0.5, y1), (0, y1))), ((knee, q, toe), ((0, y1), (w, y1 * 0.9), (0, y2)))):
            if _dot(_cross(_sub(tri[1], tri[0]), _sub(tri[2], tri[0])), _sub(tri[0], mid)) < 0: tri, uv = (tri[0], tri[2], tri[1]), (uv[0], uv[2], uv[1])
            m.flat(tri, [at(*x) for x in uv], rg.cut)
    return m, None


def _skirt(k, R, rg, regs):
    """three rings: on the bark, a low knee, the rim. The picture seen from above, so its torn edge is the rim"""
    base, n, m = k['_on'], k['sides'], Mesh(); p0, d, e1, e2, r0 = base.at(0); far = r0 * k['reach']; c, _, _, _, r = base.at(min(0.9, k['height_m'] / base.L[-1])); rows = []; q = [1 + R(-1, 1) * k['ragged'] for _ in range(n)]
    for mid, rad, y in ((c, r * 0.97, c[1] - p0[1]), (p0, r0 + (far - r0) * 0.28, k['height_m'] * 0.24), (p0, far, k['lift_m'])):
        row = []
        for a in range(n): f = TAU * (a + 0.5) / n; z = rad * (q[a] if rad == far else 1); x = (z * math.cos(f), z * math.sin(f)); e = math.hypot(*x) / far * 0.5; row.append(m.v((mid[0] + x[0], p0[1] + y, mid[2] + x[1]), UP, rg(0.5 + min(0.5, e) * math.cos(f), 0.5 + min(0.5, e) * math.sin(f))))
        rows.append(row)
    for A, B in zip(rows, rows[1:]):
        for a in range(n): b = (a + 1) % n; m.tri(A[a], A[b], B[a], rg.cut); m.tri(A[b], B[b], B[a], rg.cut)
    _smooth(m); return m, None


def _clip(P, keep, of=None):
    """a polygon [(point, u, v)] cut where a linear measure of its corners goes under 0: keep(u, v), or of(corner)"""
    out = []; of = of or (lambda a: keep(a[1], a[2]))
    for a, b in zip(P, P[1:] + P[:1]):
        x, y = of(a), of(b)
        if x >= 0: out.append(a)
        if (x >= 0) != (y >= 0): t = x / (x - y); out.append((_lerp(a[0], b[0], t), a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t))
    return out


def _patch(k, R, rg, regs):
    """at is the middle of the picture, looked at from above; what the faces under it leave out of its square is cut away, so it never hangs over an edge"""
    src, m, seen = k['_over'], Mesh(), {}; X, Z = k['long_m'] or k['size_m'], k['size_m']; f = math.radians(k['long_deg']); c, s = math.cos(f), math.sin(f); lim = math.cos(math.radians(k['steep_deg'])); ox, _, oz = k['at']; F, N = [], {}
    for t in src.T:
        q = [src.P[i] for i in t]; n = _cross(_sub(q[1], q[0]), _sub(q[2], q[0]))
        if _len(n) > 1e-12 and _norm(n)[1] >= lim: F.append((q, n))
    for q, n in F:
        for p in q: j = tuple(round(x, 4) for x in p); N[j] = _add(N.get(j, (0, 0, 0)), n)
    for q, n in F:
        P = [(_add(p, _mul(_norm(N[tuple(round(x, 4) for x in p)]), k['lift_m'])), 0.5 + ((p[0] - ox) * c + (p[2] - oz) * s) / X, 0.5 + ((p[2] - oz) * c - (p[0] - ox) * s) / Z) for p in q]
        for keep in (lambda u, v: u - 0.03, lambda u, v: 0.97 - u, lambda u, v: v - 0.03, lambda u, v: 0.97 - v):
            if P: P = _clip(P, keep)
        i = [seen.setdefault(tuple(round(x, 5) for x in p), len(seen)) for p, _, _ in P]
        for x, (p, u, v) in zip(i, P):
            if x == len(m.P): m.v(p, _norm(n), rg(u, v))
        for a in range(1, len(i) - 1):
            if len({i[0], i[a], i[a + 1]}) == 3: m.tri(i[0], i[a], i[a + 1], rg.cut)
    if not m.T: raise ScnError('patch %r: nothing of %r lies under it' % (k['id'], k['over']))
    _smooth(m); return m, None


def _fan(k, R, rg, regs):
    n, m = k['sides'], Mesh(); sl = math.tan(math.radians(k['slope_deg'])); hub = m.v((0.0, 0.0, 0.0), UP, rg(0.5, 0.5)); rim = []
    for a in range(n):
        f = TAU * (a + 0.5) / n; r = k['radius_m'] * (1 + R(-1, 1) * k['ragged']); c, s = math.cos(f), math.sin(f); sn = math.sin(math.radians(k['slope_deg']))
        if n == 4: u, v = 0.5 + math.copysign(0.5, c), 0.5 + math.copysign(0.5, s)
        elif n == 3: u, v = ((0.5, 0.0), (0.0, 1.0), (1.0, 1.0))[a]
        else: u, v = 0.5 + 0.5 * c, 0.5 + 0.5 * s
        rim.append(m.v((r * c, -sl * r * (1 + R(-0.5, 0.5) * k['ragged']), r * s * k['squash']), _norm((c * sn, math.cos(math.radians(k['slope_deg'])), s * sn)), rg(u, v)))
    for a in range(n): m.tri(hub, rim[(a + 1) % n], rim[a], rg.cut)
    return m, None


def _strip(k, R, rg, regs, L=None):
    """grows along +Y, face to +Z; bends down (toward -Z); the halves drop from the rib by fold_deg"""
    m, L, W, n = Mesh(), L or k['length_m'], k['width_m'], k['segments']; at = _bent(L, -k.get('bend_deg', 0), 90)
    if k.get('fold') == 'corner' and n == 1:                     # two triangles bent on the diagonal: the two other corners drop, the root edge's middle stays on the pivot
        z = -math.tan(math.radians(k['fold_deg'])) * W * L / math.hypot(W, L); w0 = W / 2 * k['root']; P = [(-w0, 0.0, -z / 2), (w0, 0.0, z / 2), (W / 2, L, -z / 2), (-W / 2, L, z / 2)]; uv = [rg(0, 1), rg(1, 1), rg(1, 0), rg(0, 0)]
        i = [m.v(p, (0.0, 0.0, 1.0), u) for p, u in zip(P, uv)]; m.tri(i[0], i[1], i[2], rg.cut); m.tri(i[0], i[2], i[3], rg.cut); _smooth(m); return m, None
    if k.get('fold') == 'kite':                                   # root and tip at two corners of the picture, the ridge between them
        e = at(1.0); z = -math.tan(math.radians(k['fold_deg'])) * W / 2; h = _mul(e, 0.47); i = [m.v(p, (0.0, 0.0, 1.0), rg(*u)) for p, u in ((((0.0, 0.0, 0.0)), (0, 1)), (_add(h, (W / 2, 0.0, z)), (1, 1)), (e, (1, 0)), (_add(h, (-W / 2, 0.0, z)), (0, 0)))]
        m.tri(i[0], i[1], i[2], rg.cut); m.tri(i[0], i[2], i[3], rg.cut); _smooth(m); return m, None
    rib = k.get('fold_deg', 0) != 0; rows = []; pt = k.get('tip') == 'point'; fd = math.radians(k.get('fold_deg', 0))
    for j in range(n + 1):
        t = j / float(n); p = at(t); b = math.radians(k.get('bend_deg', 0)) * t; w = W / 2 * (k.get('root', 1) + (1 - k.get('root', 1)) * min(1.0, t * 2)) * ((1 - t) ** 0.8 if pt else 1.0)
        nz = (0.0, math.sin(b), math.cos(b)); dn = _mul(nz, -math.sin(fd) * w); cw = math.cos(fd) * w
        if pt and j == n: rows.append([m.v(p, nz, rg(0.5, 0))]); continue
        row = [m.v(_add(_add(p, dn), (-cw, 0, 0)), nz, rg(0, 1 - t))] + ([m.v(p, nz, rg(0.5, 1 - t))] if rib else []) + [m.v(_add(_add(p, dn), (cw, 0, 0)), nz, rg(1, 1 - t))]; rows.append(row)
    for A, B in zip(rows, rows[1:]):
        for c in range(len(A) - 1):
            if len(B) == 1: m.tri(A[c], A[c + 1], B[0], rg.cut)
            else: m.tri(A[c], A[c + 1], B[c + 1], rg.cut); m.tri(A[c], B[c + 1], B[c], rg.cut)
    _smooth(m); return m, None


def _cross_cards(k, R, rg, regs):
    m = Mesh(); s = _strip(dict(k, root=1), R, rg, regs)[0]
    for i in range(k['planes']): m.add(s, (0.0, 0.0, 0.0), axis_q(UP, 180.0 * i / k['planes'] + 20))
    return m, None


def _tuft(k, R, rg, regs):
    m = Mesh(); n = k['count']
    for i in range(n):
        s = (i + 0.5) / n; a = math.radians(k['divergence_deg'] * i + R(-12, 12)); o = (math.cos(a), 0.0, math.sin(a)); lean = math.radians(pick(k['lean_deg'], min(1.0, max(0.0, s + R(-0.12, 0.12)))))
        g = _add(_mul(UP, math.cos(lean)), _mul(o, math.sin(lean))); up = _sub(_mul(UP, math.sin(lean)), _mul(o, math.cos(lean)))         # the face looks in and up, the tip droops out
        m.add(_strip(k, R, rg, regs, pick(k['length_m'], R()))[0], _mul(o, k['radius_m'] * math.sqrt(s)), frame_q(g, up))
    return m, None


def _cap(k, R, rg, regs):
    n, m, q = k['sides'], Mesh(), k['squash']; H, lip, rd = k['height_m'], k['lip_m'], k['round']; prof = [(k['radius_m'], -lip)]; f, g = R(0, TAU), R(0, TAU); D = [1 + R(-1, 1) * k['ragged'] for _ in range(n)]; Y = [-k['wave'] * k['radius_m'] * (0.55 * math.cos(TAU * a / n - f) + 0.45 * math.cos(2 * TAU * a / n - g) + R(-0.25, 0.25)) for a in range(n)]
    for j in range(1, k['rings'] + 1): t = j / (k['rings'] + 1.0); r = 1 - t; prof.append((k['radius_m'] * r, -lip + (H + lip) * ((1 - rd) * t + rd * math.sqrt(1 - r * r))))
    rows = [[m.v((r * (D[a] if not j else 1) * math.cos(TAU * a / n), y + Y[a] * (1 if not j else 0.3 * r / k['radius_m']), r * (D[a] if not j else 1) * q * math.sin(TAU * a / n)), UP, rg(0.5 + 0.5 * r / k['radius_m'] * math.cos(TAU * a / n), 0.5 + 0.5 * r / k['radius_m'] * math.sin(TAU * a / n))) for a in range(n)] for j, (r, y) in enumerate(prof)]; top = m.v((0.0, H, 0.0), UP, rg(0.5, 0.5))
    for A, B in zip(rows, rows[1:]):
        for a in range(n): b = (a + 1) % n; m.tri(A[a], B[a], A[b], rg.cut); m.tri(A[b], B[a], B[b], rg.cut)
    for a in range(n): m.tri(rows[-1][a], top, rows[-1][(a + 1) % n], rg.cut)
    _smooth(m)
    if k['gills']:
        g = regs[k['gills']]; u = Mesh(); c = u.v((0.0, 0.0, 0.0), (0.0, -1.0, 0.0), g(0.5, 0.5)); ring = [u.v(m.P[i], (0.0, -1.0, 0.0), g(0.5 + 0.5 * math.cos(TAU * a / n), 0.5 + 0.5 * math.sin(TAU * a / n))) for a, i in enumerate(rows[0])]
        for a in range(n): u.tri(c, ring[a], ring[(a + 1) % n], g.cut)
        m.add(u)
    return m, None


def _shelf(k, R, rg, regs):
    """a flat half disc: grows along +Y, its top to +Z; the root sits a little inside the wood"""
    n, r, h, m = k['sides'], k['radius_m'], k['thick_m'], Mesh(); rim = []
    for a in range(n + 1): f = math.pi * a / n; e = r * R(0.88, 1.08); rim.append(((e * math.cos(f), e * math.sin(f) - 0.12 * r, 0.0), rg(0.5 + 0.5 * math.cos(f), 0.95 - 0.95 * math.sin(f))))
    for z, sg in ((h * 0.7, 1), (-h * 0.3, -1)):
        c = m.v((0.0, -0.12 * r, z), (0.0, 0.0, float(sg)), rg(0.5, 0.95)); i = [m.v(p, (0.0, 0.0, float(sg)), uv) for p, uv in rim]
        for a in range(n): m.tri(*((c, i[a], i[a + 1]) if sg > 0 else (c, i[a + 1], i[a])), rg.cut)
    _smooth(m); return m, None


def convex_hull(P):
    """the outward triangles of the points' hull"""
    n = len(P); vol = lambda a, b, c, d: _dot(_cross(_sub(P[b], P[a]), _sub(P[c], P[a])), _sub(P[d], P[a]))
    i0 = 0; i1 = max(range(n), key=lambda i: math.dist(P[i], P[0])); i2 = max(range(n), key=lambda i: _len(_cross(_sub(P[i1], P[0]), _sub(P[i], P[0])))); i3 = max(range(n), key=lambda i: abs(vol(i0, i1, i2, i)))
    if abs(vol(i0, i1, i2, i3)) < 1e-12: raise ScnError('a rock with no volume')
    if vol(i0, i1, i2, i3) > 0: i1, i2 = i2, i1
    F = [(i0, i1, i2), (i0, i3, i1), (i1, i3, i2), (i2, i3, i0)]
    for p in range(n):
        if p in (i0, i1, i2, i3): continue
        seen = [f for f in F if vol(*f, p) > 1e-10]
        if not seen: continue
        E = {(f[a], f[(a + 1) % 3]) for f in seen for a in range(3)}; F = [f for f in F if f not in seen] + [(a, b, p) for a, b in sorted(E) if (b, a) not in E]
    return F


def _hull(k, R, rg, regs):
    X, H, Z = k['size_m']; n = k['points']; S = k['sink_m']; P = []
    for i in range(n):                                           # golden-angle directions, uneven, the lower ones pushed out to a foot
        y = 1 - 1.5 * (i + 0.5) / n; r = math.sqrt(max(0.0, 1 - y * y)); a = math.radians(GOLDEN * i) + R(-0.35, 0.35); q = 1 + R(-1, 1) * k['rough']
        P.append([X / 2 * q * r * math.cos(a), y * H * (1 + R(-0.6, 0.6) * k['rough']), Z / 2 * q * r * math.sin(a)])
    for _ in range(k['chips']):                                  # a plane takes a side off: what stands past it is laid onto it
        a, e = R(0, TAU), math.radians(R(10, 65)); d = (math.cos(a) * math.cos(e) / (X / 2), math.sin(e) / H, math.sin(a) * math.cos(e) / (Z / 2)); l2 = _dot(d, d); top = max(_dot(p, d) for p in P); c = top * R(0.72, 0.88)
        for p in P:
            o = _dot(p, d) - c
            if o > 0:
                for j in range(3): p[j] -= d[j] * o / l2
    hi = max(p[1] for p in P); P = [(p[0], p[1] / hi * H if p[1] > 0 else -S, p[2]) for p in P]; F = [f for f in convex_hull(P) if any(P[i][1] > -S + 1e-9 for i in f)]
    fn = [_norm(_cross(_sub(P[b], P[a]), _sub(P[c], P[a]))) for a, b, c in F]; sm = {}
    for f, q in zip(F, fn):
        for i in f: sm[i] = _add(sm.get(i, (0, 0, 0)), q)
    m = Mesh(); lo = [min(p[j] for p in P) for j in range(3)]; ex = max(max(p[j] for p in P) - lo[j] for j in range(3)); T = k['tile_m']
    for f, q in zip(F, fn):                                      # mapped from the side it faces most, all sides at one scale: even texels, no stretching
        d = max(range(3), key=lambda j: abs(q[j])); ax = ((2, 1), (0, 2), (0, 1))[d]; ids = []
        for i in f:
            u, v = P[i][ax[0]] - lo[ax[0]], P[i][ax[1]] - lo[ax[1]]; uv = (u / T, 1 - v / T) if T else rg(u / ex, 1 - v / ex); ids.append(m.v(P[i], _norm(_lerp(_norm(sm[i]), q, k['facet'])), uv))
        m.tri(*ids, rg.cut)
    return m, None


def _shard(k, R, rg, regs):
    n, r, L, s, m = k['sides'], k['radius_m'], k['length_m'], k['sink_m'], Mesh(); tip = (R(-0.5, 0.5) * r, L, R(-0.5, 0.5) * r); q = [R(0.8, 1.15) for _ in range(n)]; y1 = [L * k['shoulder'] * R(0.88, 1.08) for _ in range(n)]
    ring = lambda w, ys: [(r * w * q[a] * math.cos(TAU * a / n), ys[a], r * w * q[a] * math.sin(TAU * a / n)) for a in range(n)]; A, B = ring(k['foot'], [-s] * n), ring(1.0, y1)
    for a in range(n):
        b = (a + 1) % n; u0, u1 = a / float(n), (a + 1.0) / n; vv = lambda y: 1 - (y + s) / (L + s)
        m.flat([A[a], B[a], B[b], A[b]], [rg(u0, 1), rg(u0, vv(y1[a])), rg(u1, vv(y1[b])), rg(u1, 1)], rg.cut); m.flat([B[a], tip, B[b]], [rg(u0, vv(y1[a])), rg((u0 + u1) / 2, 0), rg(u1, vv(y1[b]))], rg.cut)
    return m, None


def _box(k, R, rg, regs):
    X, H, Z = k['size_m']; w = k['warp'] * min(k['size_m']); m = Mesh(); C = {}; g = 'xyz'.index(k['grain']); E = (X, H, Z); wide = max(E[x] for x in range(3) if x != g); T = k['tile_m'] or max(E[g], 1e-6)
    for i in (0, 1):
        for j in (0, 1):
            for l in (0, 1): s = k['top'] if j else 1.0; C[i, j, l] = ((i - 0.5) * X * s + R(-1, 1) * w, j * H + (R(-1, 1) * w if j else 0.0), (l - 0.5) * Z * s + R(-1, 1) * w)
    for d, s in ((0, 0), (0, 1), (2, 0), (2, 1), (1, 1)) + (((1, 0),) if k['bottom'] else ()):
        o = [x for x in range(3) if x != d]; vd = g if g in o else o[1]; ud = o[0] if o[1] == vd else o[1]; q = []
        for a, b in ((0, 0), (0, 1), (1, 1), (1, 0)): c = [0, 0, 0]; c[d] = s; c[ud], c[vd] = a, b; q.append(tuple(c))
        if (_dot(_cross(_sub(C[q[1]], C[q[0]]), _sub(C[q[2]], C[q[0]])), _sub(C[q[0]], (0, H / 2, 0))) < 0): q = q[::-1]
        su, sv = E[ud] / wide, E[vd] / (T if vd == g else wide * rg.px[1] / rg.px[0]); u0, v0 = R() * max(0.0, 1 - su), R() * (max(0.0, 1 - sv) if not k['tile_m'] else 1.0); sv = sv if k['tile_m'] else min(1.0, sv)          # each face another strip of the picture: no two boards show the same knot
        m.flat([C[c] for c in q], [rg(u0 + c[ud] * su, 1 - v0 - c[vd] * sv) for c in q], rg.cut)
    return m, None


def _lathe(k, R, rg, regs):
    pr = k['profile']; P = [(0.0, y, 0.0) for _, y in pr]; m, ln = _tube(dict(k, points=[p + (r,) for p, (r, _) in zip(P, pr)], cap='flat' if k['cap'] else 'none', cap_foot='none', splinter_m=0, radius_m=max(r for r, _ in pr)), R, rg, regs); return m, ln


BUILD = {'tube': _tube, 'roots': _roots, 'skirt': _skirt, 'patch': _patch, 'fan': _fan, 'strip': _strip, 'cross': _cross_cards, 'tuft': _tuft, 'cap': _cap, 'shelf': _shelf, 'hull': _hull, 'shard': _shard, 'box': _box, 'lathe': _lathe}


def _smooth(m):
    """area-weighted normals over shared corners"""
    N = [(0.0, 0.0, 0.0)] * len(m.P)
    for a, b, c in m.T:
        n = _cross(_sub(m.P[b], m.P[a]), _sub(m.P[c], m.P[a]))
        for i in (a, b, c): N[i] = _add(N[i], n)
    m.N = [_norm(n) if _len(n) > 1e-12 else o for n, o in zip(N, m.N)]


# ------------------------------------------------------------------ the shapes above, laid on in metres
class _Once:
    """stands in for an atlas region while an older shape is built: the picture once, 0 to 1"""
    def __init__(self, skin): self.cut, self.px, self.want = skin.cut, tuple(skin.m['size']), 0
    def __call__(self, u, v): return u, v


_LAY = {'tube': 'path', 'lathe': 'path', 'box': 'grain', 'hull': 'box', 'shard': 'plane', 'cap': 'box', 'shelf': 'box', 'roots': 'box'}


def _normal(m, t): a, b, c = (m.P[i] for i in t); return _cross(_sub(b, a), _sub(c, a))


def _faces(m, ks):
    """triangles joined over an edge they share while they stay flat: [([triangle, ...], normal)]"""
    up = {k: k for k in ks}; N = {k: _normal(m, m.T[k]) for k in ks}; edge = {}
    def find(a):
        while up[a] != a: up[a] = up[up[a]]; a = up[a]
        return a
    for k in ks:
        t = m.T[k]
        for i in range(3):
            o = edge.setdefault(tuple(sorted((t[i], t[(i + 1) % 3]))), k)
            if o != k and _len(N[k]) > 1e-12 and _len(N[o]) > 1e-12 and _dot(_norm(N[k]), _norm(N[o])) > 0.97: up[find(k)] = find(o)
    G = {}
    for k in ks: G.setdefault(find(k), []).append(k)
    return [(g, _norm(tuple(sum(N[k][j] for k in g) for j in range(3)), UP)) for g in G.values()]


def _strips(m, ks, skin, R, grain):
    """{(triangle, corner): uv}: each flat face by itself, its length along the grain (a letter, or None: level), another strip of the picture for each"""
    out = {}
    for g, n in _faces(m, ks):
        I = sorted({i for k in g for i in m.T[k]}); a = skin.axes(n)[0]
        if grain:
            j = 'xyz'.index(grain)
            if abs(n[j]) > 0.9: j = max((x for x in range(3) if x != j), key=lambda x: max(m.P[i][x] for i in I) - min(m.P[i][x] for i in I))           # the end of a beam: along its longer side
            e = tuple(float(x == j) for x in range(3)); a = _norm(_sub(e, _mul(n, _dot(e, n))))
        b = _cross(n, a); lo = min(_dot(m.P[i], b) for i in I); hi = max(_dot(m.P[i], b) for i in I); a0, b0 = R(0, skin.tile[0 if skin.grain == 'u' else 1]), skin.slice(R, hi - lo)
        for k in g:
            for i in m.T[k]: out[k, i] = skin.along(a0 + _dot(m.P[i], a), b0 + _dot(m.P[i], b) - lo)
    return out


def _clad(p, R, job, name):
    """a shape of this file with a material: built as ever, then its picture laid on again in metres"""
    k = dict(p); s = p['shape']; skin = job.skin(); how = p['uv'] if p['uv'] != 'auto' else _LAY.get(s, 'fit'); L = Rolls(R.a[0], name + '#lay')
    if p['uv'] == 'auto' and how == 'grain' and not skin.grain: how = 'plane'
    if how == 'path' and s in ('tube', 'lathe'):
        rr = [q[0] for q in k['profile']] if s == 'lathe' else sorted(q[3] for q in k['points']) if k['points'] else [k['radius_m']]; girth = TAU * max(1e-6, max(rr) if s == 'lathe' else rr[len(rr) // 2])
        whole = skin.height if skin.band else skin.tile[1 if skin.grain == 'u' else 0]; W, wide = 1, girth                       # wide: metres of picture in one wrap
        if skin.band: W = max(1, min(k['sides'], int(math.ceil(girth / whole - 1e-6)))); wide = min(whole, girth / W)
        elif girth >= 0.75 * whole: W = max(1, min(k['sides'], int(girth / whole + 0.5))); wide = whole                             # whole times round, so no seam; a thin post takes a part of the picture
        k.update(tile_m=1.0, wraps=W)
    elif how == 'path': how = 'plane'
    m, line = BUILD[s](k, R, _Once(skin), {}); uv, end = {}, job.skin('cap_material') if p.get('cap_material') else skin; ks = list(range(len(m.T))); caps = []
    if how == 'path':
        n, caps = len(line.cols), ks[line.side_t:]; S = [0.0]
        for i in range(len(line.P) - 1): S.append(S[-1] + math.hypot(line.L[i + 1] - line.L[i], line.R[i + 1] - line.R[i]))
        a0 = L(0, skin.tile[0]) if skin.grain else 0.0; b0 = skin.slice(L, wide) if W == 1 and wide < whole - 1e-6 else 0.0; flats = []
        for t in ks[:line.side_t]:
            i = min(c // n for c in m.T[t])
            if abs(line.R[i + 1] - line.R[i]) > 1.5 * (line.L[i + 1] - line.L[i]): flats.append(t); continue                          # a rim or a table's top: from above, not drawn in to a point
            for c in m.T[t]: u, v = m.UV[c]; uv[t, c] = skin.along(a0 + S[c // n] + 1 - v - line.L[c // n], b0 + u * wide)
        ks = flats
    if how == 'fit': uv = {(t, c): skin.fit(*m.UV[c]) for t in ks for c in m.T[t]}
    else:
        for sk, L_, hw in ((skin, ks, 'plane' if how == 'path' else how), (end, caps, 'plane')):
            if not L_: continue
            if hw == 'grain' or sk.band: uv.update(_strips(m, L_, sk, L, k.get('grain', 'y') if hw == 'grain' else None))
            elif hw == 'box': uv.update({(t, c): sk.box(m.P[c], _norm(_normal(m, m.T[t]), UP)) for t in L_ for c in m.T[t]})
            else: uv.update({(t, c): sk.plane(m.P[c], q) for g, q in _faces(m, L_) for t in g for c in m.T[t]})
    out, use = Mesh(), {}; caps = set(caps)
    for t, (T, cut) in enumerate(zip(m.T, m.cut)):
        I = []
        for c in T:
            j = (c, round(uv[t, c][0], 6), round(uv[t, c][1], 6))
            if j not in use: use[j] = out.v(m.P[c], m.N[c], uv[t, c])
            I.append(use[j])
        out.pen(end.name if t in caps else None).tri(*I, end.cut if t in caps else cut)
    return out, line


class Piece:
    """one piece as built, with what it does in the whole. In a Built: in the base's or part's space; in an Instance: in the instance's, before its pose"""
    def __init__(self, id, k, mesh, material=None, node=None, role='', thick_m=None, rests=None, data=None, owner='base', shape=''):
        self.id, self.k, self.mesh, self.material, self.node, self.role, self.thick_m, self.rests, self.data, self.owner, self.shape = id, k, mesh, material, node, role, thick_m, rests, data if data is not None else {}, owner, shape; self.C = None; self.up = 0.0

    @property
    def name(self): return self.id if self.owner == 'base' else '%s/%s' % (self.owner, self.id)

    def box(self): return [min(p[j] for p in self.mesh.P) for j in range(3)], [max(p[j] for p in self.mesh.P) for j in range(3)]


class Job:
    """what a registered shape's builder is given: scn_registry.py, 1"""
    def __init__(self, built, d, p, at, q): self.built, self.d, self.p, self.at, self.q, self.said, self.socks, self.marks = built, d, p, at, q, {}, [], []

    def skin(self, key='material'): ref = self.p.get(key); return scn_materials.Skin(ref, self.d['materials'][scn_materials.split(ref)[0]], self.at, self.q) if ref else None

    def piece(self, id):
        if id not in self.built.pieces: raise ScnError('%s: no earlier piece %r' % (self.p['id'], id))
        return self.built.pieces[id]

    def place(self, p): return _add(self.at, qrot(self.q, p))

    def local(self, p): return qrot((-self.q[0], -self.q[1], -self.q[2], self.q[3]), _sub(p, self.at))

    def solid(self, role=None, thick_m=None, rests_on=None, data=None): self.said.update({k: v for k, v in (('role', role), ('thick_m', thick_m), ('rests', rests_on), ('data', data)) if v is not None})

    def socket(self, group, at, out=(0.0, 0.0, 1.0), up=UP, node=None, t=0.0, scale=1.0, ground=False, **extras): self.socks.append((group, self.place(at), qrot(self.q, _norm(up)), qrot(self.q, _norm(out)), node or self.p['node'], t, scale, ground, extras))

    def mark(self, name, at, q=QID, size=(1.0, 1.0, 1.0), node=None, **extras): self.marks.append({'name': name, 'piece': self.p['id'], 'at': self.place(at), 'q': qmul(self.q, q), 'size': tuple(size), 'node': node or self.p['node'], 'extras': extras})


# ------------------------------------------------------------------ building a base or a part
class Socket:
    """group, index, pos, q (+Y growth, +Z upper side), t (share along its layout), scale, radius of what it sits on, ground"""
    def __init__(self, group, index, pos, growth, up, t=0.0, scale=1.0, radius=0.0, ground=False, q=None):
        self.group, self.index, self.pos, self.t, self.scale, self.radius, self.ground = group, index, tuple(pos), t, scale, radius, ground; self.q = q or frame_q(growth, up); self.node, self.extras = None, {}

    @property
    def name(self): return 'socket.%s.%02d' % (self.group, self.index)


class Built:
    def __init__(self, sp, name, o, regs, base):
        self.name, self.up, self.lines, self.meshes, self.pieces, self.marks = name, o.get('up', 0.0), {}, {}, {}, []; raw = []; full = rich(sp); made = []
        for p in o['pieces']:
            R = Rolls(sp['seed'] * 7919 + p['seed'], '%s/%s' % (name, p['id'])); k = dict(p); at, q = tuple(p['at']), QID
            for ax, d in (((1.0, 0.0, 0.0), p['rot_deg'][0]), (UP, p['rot_deg'][1]), ((0.0, 0.0, 1.0), p['rot_deg'][2])): q = qmul(axis_q(ax, d), q)
            if p['shape'] in ('roots', 'skirt'): k['_on'] = self.lines[p['on']]
            elif p['shape'] == 'patch': k['_over'] = self.meshes[p['over']]; at, q = (0.0, 0.0, 0.0), QID
            elif p['on']:
                c, d, e1, e2, r = self.lines[p['on']].at(p['t']); az, an = math.radians(p['azimuth_deg']), math.radians(p['angle_deg']); o_ = _add(_mul(e1, math.cos(az)), _mul(e2, math.sin(az)))
                g = _add(_mul(d, math.cos(an)), _mul(o_, math.sin(an))); at = _add(at, _add(c, _mul(o_, r * (1 - p['sink'])))); q = qmul(frame_q(g, UP if abs(_norm(g)[1]) < 0.98 else o_), q)
            job = Job(self, sp, p, at, q); mine = registry.SHAPES.get(p['shape'])
            if mine: m = BUILD[p['shape']](k, R, job); m, line = m if isinstance(m, tuple) else (m, None)
            elif p['material']: m, line = _clad(k, R, job, '%s/%s' % (name, p['id']))
            else: m, line = BUILD[p['shape']](k, R, regs[p['region']], regs)
            self.meshes[p['id']] = Mesh().add(m, at, q)
            if line: self.lines[p['id']] = line.moved(at, q)
            raw.append(self.meshes[p['id']])
            if mine:
                lost = {b for _, b in m.ink} | {s[4] for s in job.socks} | {x['node'] for x in job.marks}, {a for a, _ in m.ink}
                for what, names, have in (('node', lost[0], sp['nodes']), ('material', lost[1], sp['materials'])):
                    for x in names - {None}:
                        if x not in have: raise ScnError('%s/%s: the shape %s draws with the %s %r, which the species does not have' % (name, p['id'], p['shape'], what, x))
            if full:                                             # solid faces first here too; a base's own cut-out faces get their light and winding once, a part's after its pose
                w = self.meshes[p['id']]; c = Mesh().add(w, only=False); v, t = len(c.P), len(c.T); c.add(w, only=True); x = job.said; made += job.socks; self.marks += job.marks
                if base: _finish(c.P, c.N, c.T, v, t, 0.25 if p['shape'] in SOLIDS else 0.8)
                z = self.pieces[p['id']] = Piece(p['id'], p, c, scn_materials.split(p['material'])[0] if p['material'] else '', p['node'], p['role'] or x.get('role') or (mine or {}).get('role', ''), p['thick_m'] or x.get('thick_m'), p['rests_on'] or x.get('rests'), x.get('data'), shape=p['shape']); z.cut_v, z.cut_t = v, t
        self.mesh = Mesh()
        for cut in (False, True):                                # solid first, then cut-out: one number says where the canopy begins
            if cut: self.cut_v, self.cut_t = len(self.mesh.P), len(self.mesh.T)
            for m in raw: self.mesh.add(m, only=cut)
        if base:                                                 # a base's own canopy pieces get their up normals and winding here; a part's after its pose
            v, t = self.cut_v, self.cut_t
            for p, m in zip(o['pieces'], raw): nv, nt = v + len({i for x, c in zip(m.T, m.cut) if c for i in x}), t + sum(m.cut); _finish(self.mesh.P, self.mesh.N, self.mesh.T, v, t, 0.25 if p['shape'] in SOLIDS else 0.8, nv, nt); v, t = nv, nt
        P = self.mesh.P; self.foot = max([math.hypot(p[0], p[2]) for p in P if p[1] < 0.02 + 0.01 * max(q[1] for q in P)] or [0.0]) if P else 0.0
        self.sockets = [s for g, d in o['sockets'].items() for s in self._place(sp, g, d)]
        for g, at, up, out, node, t, scale, ground, extras in made: s = Socket(g, sum(x.group == g for x in self.sockets), at, up, out, t, scale, 0.0, ground); s.node, s.extras = node, extras; self.sockets.append(s)

    def _place(self, sp, g, d):
        host = [None]; out, lay, R, n = [], d['layout'], Rolls(sp['seed'], '%s/sockets/%s' % (self.name, g)), d['count']; jit = lambda: math.radians(R(-1, 1) * d['jitter_deg'])
        d = dict(d, sink=d['sink'] if d['sink'] is not None else 0.01 if lay in ('scatter', 'surface') else 0.0 if lay == 'tips' else 0.1)
        def level(v): return _norm(_lerp(_norm(v), UP, d['level'])) if d['level'] else _norm(v)
        def put(pos, growth, up, t, r=0.0, ground=False):
            f = level(growth); out.append(Socket(g, len(out), pos, f, up if abs(_dot(_norm(up), f)) < 0.98 else (f[1], -f[0], 0.0), t, curve(d['scale'], t), r, ground)); out[-1].node = d['node'] or (self.pieces[host[0]].node if host[0] in self.pieces else None)
        div, st = math.radians(d['divergence_deg']), math.radians(d['start_deg'])
        if lay in ('axis', 'spiral', 'tips'):
            for li, pid in enumerate(_match(d['on'], self.lines)):
                host[0] = pid; line = self.lines[pid]; surf = _surface(self.meshes[pid])
                if lay == 'tips': c, t, e1, e2, r = line.at(1 - 0.1 * min(1.0, d['sink'])); put(c, t, UP if abs(t[1]) < 0.9 else e1, 1.0, r); continue
                for k in range(n):
                    u = k / float(n - 1) if n > 1 else 0.0; t = d['from'] + (d['to'] - d['from']) * u ** d['power']; c, tan, e1, e2, r = line.at(t)
                    for w in range(d['per_node']):
                        a = st + div * (k + li) + TAU * w / d['per_node'] + jit(); o = _add(_mul(e1, math.cos(a)), _mul(e2, math.sin(a)))
                        if lay == 'axis': put(c, tan, o, u, r); continue
                        an = math.radians(curve(d['angle_deg'], u)); growth = _add(_mul(tan, math.cos(an)), _mul(o, math.sin(an))); far = _add(c, _mul(o, r * 1.02)); _, _, _, _, bark, _, _ = surf.nearest(far) if r > 1e-6 else (0, 0, 0, 0, c, 0, 0)
                        put(_lerp(bark, c, max(0.05, min(1.0, d['sink']))), growth, UP if abs(_norm(growth)[1]) < 0.98 else o, u, r)
        elif lay == 'ring':
            host[0] = _match(d['on'], self.lines)[0] if d['on'] else None
            c, tan, e1, e2, r = self.lines[_match(d['on'], self.lines)[0]].at(0.97) if d['on'] else ((0.0, 0.0, 0.0), UP, (1.0, 0.0, 0.0), (0.0, 0.0, 1.0), 0.0); c = _add(c, _mul(tan, d['height_m']))
            for k in range(n):
                a = st + (div * k if d['divergence_deg'] != 0 else TAU * k / n) + jit(); s = (k + 0.5) / n; o = _add(_mul(e1, math.cos(a)), _mul(e2, math.sin(a))); l = math.radians(pick(d['lean_deg'], s))
                put(_add(c, _mul(o, d['radius_m'])), _add(_mul(tan, math.cos(l)), _mul(o, math.sin(l))), _sub(_mul(tan, math.sin(l)), _mul(o, math.cos(l))), s, r, ground=not d['on'] and d['height_m'] <= 0)
        elif lay == 'dome':
            for k in range(n):
                a = st + div * k + jit(); s = (k + 0.5) / n; e = math.radians(pick(d['elev_deg'], s)); v = (math.cos(a) * math.cos(e), math.sin(e), math.sin(a) * math.cos(e))
                put(_add((0.0, d['height_m'], 0.0), _mul(v, d['radius_m'])), v, UP, s)
        elif lay == 'scatter':
            for k in range(n):
                a = st + div * k + jit(); s = math.sqrt((k + 0.5) / n) if n > 1 else 0.0; o = (math.cos(a), 0.0, math.sin(a)); l = math.radians(span(d['lean_deg'])[1] * s); r = d['radius_m'] * s * (1 + R(-0.15, 0.15))
                put((o[0] * r, -d['sink'], o[2] * r), _add(_mul(UP, math.cos(l)), _mul(o, math.sin(l))), o if n > 1 else (0.0, 0.0, 1.0), s, ground=True)
        elif lay == 'surface':
            for pid in _match(d['on'], self.meshes):
                host[0] = pid; m = self.meshes[pid]; surf = _surface(m); mid = _mul(tuple(map(sum, zip(*m.P))), 1.0 / len(m.P)); far = 2 * max(math.dist(p, mid) for p in m.P)
                for k in range(n):
                    if pid in self.lines: mid = self.lines[pid].at(0.1 + 0.8 * ((k * 0.754878 + 0.5) % 1.0))[0]          # all along a log, not in a bunch round its middle
                    s = (k + 0.5) / n; a = st + div * k + jit(); e = math.radians(pick(d['elev_deg'], (k * 0.618034 + 0.5) % 1.0)); v = (math.cos(a) * math.cos(e), math.sin(e), math.sin(a) * math.cos(e))
                    hit = _ray(m, mid, _mul(v, far)); q = surf.nearest(hit or _add(mid, _mul(v, far))); p, growth, up = anchor.cluster_frame(surf, q[4], q[5], UP, d['sink'], 0.0); put(p, growth, UP if abs(growth[1]) < 0.95 else (v[0], 0.0, v[2]), s)
        else:
            for k, p in enumerate(d['points']): put(p['at'], p.get('growth', UP), p.get('up', (0.0, 0.0, 1.0) if abs(_norm(tuple(p.get('growth', UP)))[1]) > 0.9 else UP), p.get('t', k / max(1.0, len(d['points']) - 1.0)), ground=p.get('ground', False))
        return out


def _surface(m): return anchor.Surface(m.P, m.N, m.T)


def _ray(m, o, d):
    """the farthest point where the segment from o along d leaves the mesh"""
    best = None
    for a, b, c in m.T:
        if not anchor.seg_tri(o, _add(o, d), m.P[a], m.P[b], m.P[c]): continue
        n = _cross(_sub(m.P[b], m.P[a]), _sub(m.P[c], m.P[a])); t = _dot(_sub(m.P[a], o), n) / _dot(d, n); best = t if best is None else max(best, t)
    return None if best is None else _add(o, _mul(d, best))


def _finish(P, N, T, cut_v, cut_t, up, end_v=None, end_t=None):
    """contract 4, in place: up normals and winding of what is cut out"""
    if up:
        for i in range(cut_v, len(P) if end_v is None else end_v): N[i] = _norm(_lerp(N[i], UP, up), UP)
    for k in range(cut_t, len(T) if end_t is None else end_t):
        a, b, c = T[k]
        if _dot(_cross(_sub(P[b], P[a]), _sub(P[c], P[a])), _add(_add(N[a], N[b]), N[c])) < 0: T[k] = (a, c, b)


def rich(d):
    """has it more than one mesh, one atlas? Then contract 9 holds"""
    return bool(d['materials'] or d['nodes'] or d['after'])


class Species:
    """a resolved descriptor with its geometry built"""
    def __init__(self, species, check=True):
        self.src = species; self.d, self.info = resolve(species, check); d = self.d; self.rich, self.mats = rich(d), scn_materials.names(d); self.varies = bool(d['groups'] or len(d['bases']) > 1 or d['after']); size = d['textures']['size']; regs = {n: Rect(r, size, self.info['ranges'].get('bark_texel', (0, 0))[0]) for n, r in d['textures']['regions'].items()}
        self.bases = {n: Built(d, n, b, regs, True) for n, b in d['bases'].items()}; self.parts = {n: Built(d, n, p, regs, False) for n, p in d['parts'].items()}; self.groups = list(d['groups'].items())
        for n, b in list(self.bases.items()) + list(self.parts.items()):
            if any(not all(abs(c) < 1e4 for c in p) for p in b.mesh.P + [s.pos for s in b.sockets]): raise ScnError('%s: its geometry is not finite, or over 10 km across' % n)


# ------------------------------------------------------------------ the assembler
class Node:
    """one thing that hides or moves, in an instance (contract 9). pivot and axis in the instance's space, closed. reach: a slide's metres times this"""
    def __init__(self, name, key, d=None, parent=None, pivot=(0.0, 0.0, 0.0), axis=UP, reach=1.0):
        d = d or {}; self.name, self.key, self.parent, self.pivot, self.axis, self.reach = name, key, parent, pivot, axis, reach; self.hide, self.shown, self.move, self.range, self.state, self.about = d.get('hide', False), d.get('shown', True), d.get('move'), d.get('range'), d.get('state', 0), d.get('about', '')

    def turned(self, value):
        """(rotation about the pivot, shift) at this value"""
        if self.move == 'slide': return QID, _mul(self.axis, value * self.reach)
        return (axis_q(self.axis, value) if self.move else QID), (0.0, 0.0, 0.0)


class Placement:
    def __init__(self, group, i, k, part, pos, q, s, mirror, parent, socket, drop): self.group, self.i, self.k, self.part, self.pos, self.q, self.s, self.mirror, self.parent, self.socket, self.drop = group, i, k, part, pos, q, s, mirror, parent, socket, drop; self.label = ''; self.on, self.node, self.nodes = None, 0, {}


def _weighted(x, W):
    x *= sum(W); run = 0.0
    for j, w in enumerate(W):
        run += w
        if x < run: return j
    return len(W) - 1


def _raised(q, axis, share):
    """contract 3, level: q turned the shortest way until its axis has gone that share of the way to straight up"""
    if not share: return q
    d = qrot(q, axis); l = math.hypot(d[0], d[2]); a = (-d[2] / l, 0.0, d[0] / l) if l > 1e-6 else (1.0, 0.0, 0.0); return qmul(axis_q(a, share * math.degrees(math.acos(max(-1.0, min(1.0, d[1]))))), q)


class Instance:
    def __init__(self, sp, seed, lod=0, base=None):
        self.sp, self.seed, self.lod = sp, seed & M32, lod; d = sp.d; r = lambda ch: rnd(self.seed, 0, 0, ch); names = list(sp.bases)
        self.base = names[_weighted(r(CH.BASE), [d['bases'][n]['weight'] for n in names])] if base is None else base; I = d['instance']; w = I['tint_warm'] * (2 * r(CH.TINT_H) - 1); k = 1 - I['tint_value'] * r(CH.TINT_V)
        self.light = 360 * r(CH.LIGHT); self.pose = {'scale': pick(I['scale'], r(CH.SCALE)), 'width': pick(I['width'], r(CH.WIDTH)), 'yaw_deg': 360 * r(CH.YAW) if I['yaw'] == 'free' else I['yaw'],
                     'lean_deg': pick(I['lean_deg'], r(CH.LEAN)) if r(CH.LEAN_IF) < I['lean_share'] else 0.0, 'lean_az_deg': 360 * r(CH.LEAN_AZ), 'phase': r(CH.PHASE)}
        self.tint = tuple(x / (1 + abs(w)) for x in (k * (1 + w), k, k * (1 - w))); self.placements = []; self.used = {}; B = sp.bases[self.base]; todo = []
        for g, G in sp.groups: todo += self._group(g, G, [(s.pos, s.q, s.scale, s) for s in B.sockets if s.group == g], 0, None)
        self._grow(todo)
        if lod: self.placements = [p for p in self.placements if not self._dropped(p, 3 - lod)]
        if sp.rich: self._gather()

    def _grow(self, todo):
        sp = self.sp
        while todo:                                              # what the parts just placed can hold
            nxt = []
            for p in todo:
                for g, G in sp.groups:
                    S = []
                    for s in sp.parts[p.part].sockets:
                        if s.group != g: continue
                        a, q = s.pos, s.q
                        if p.mirror: a, q = (-a[0], a[1], a[2]), (q[0], -q[1], -q[2], q[3])
                        S.append((_add(p.pos, qrot(p.q, _mul(a, p.s))), qmul(p.q, q), s.scale * p.s, s))
                    if S: nxt += self._group(g, G, S, hash32(p.i, stream(p.group), 65535, CH.CHILD), p)
            todo = nxt
        n0 = getattr(self, '_count', 0); new = [p for p in self.placements if not p.label]; self._count = n0 + len(new)
        for n, p in enumerate(new, n0): p.label = '%d:%s.%02d:%s' % (n, p.group, p.k, p.part)

    def _dropped(self, p, lim):
        while p is not None:
            if p.drop >= lim > 0: return True
            p = p.parent
        return False

    def _group(self, g, G, S, setno, parent):
        lay = stream(g); r = lambda ch, i: rnd(self.seed, lay, i, ch); N = len(S); out = []
        if not N: return out
        ids = [k if parent is None else hash32(parent.i, stream(parent.group), k, CH.CHILD) for k in range(N)]
        n = min(N, max(G['min'], int(math.floor(pick(G['fill'], r(CH.FILL, setno)) * N + 0.5)))); take = sorted(sorted(range(N), key=lambda k: (r(CH.RANK, ids[k]), k))[:n])
        for k in take:
            pos, q, sc, s = S[k]; i = ids[k]
            pool = [j for j, e in enumerate(G['pool']) if (e.get('max') is None or self.used.get((g, j), 0) < e['max']) and (not e.get('t') or e['t'][0] <= s.t <= e['t'][1])]
            if not pool: continue
            j = pool[_weighted(r(CH.PICK, i), [G['pool'][x]['weight'] for x in pool])]; self.used[g, j] = self.used.get((g, j), 0) + 1
            gr = qrot(q, UP); lb = 1.0 if abs(gr[0]) < 0.05 and abs(gr[2]) < 0.05 else 1 + G['light_bias'] * math.cos(math.atan2(gr[2], gr[0]) - math.radians(self.light))
            size = pick(G['size'], r(CH.SIZE, i)) * curve(G['by_height'], s.t) * sc * lb; sh = (pick(G['shift_m'], r(CH.SHIFT_X, i)), 0.0, pick(G['shift_m'], r(CH.SHIFT_Z, i))) if s.ground else (0.0, 0.0, 0.0)
            q0 = _raised(_raised(q, UP, G['level']), (0.0, 0.0, 1.0), G['flat']); Q = qmul(qmul(qmul(q0, axis_q((0.0, 0.0, 1.0), pick(G['swing_deg'], r(CH.SWING, i)))), axis_q((1.0, 0.0, 0.0), pick(G['pitch_deg'], r(CH.PITCH, i)))), axis_q(UP, pick(G['roll_deg'], r(CH.ROLL, i)) + G['roll_step_deg'] * k))
            out.append(Placement(g, i, k, G['pool'][j]['part'], _add(pos, qrot(q, sh)), Q, size, r(CH.MIRROR, i) < G['mirror'], parent, s.name, G['lod_drop'])); out[-1].on = s
        self.placements += out; return out

    # -------------------------------------------------------------- contract 9
    def _gather(self):
        """the pieces and the nodes of this instance, then the finishing steps"""
        d, B = self.sp.d, self.sp.bases[self.base]; self.nodes, self.pieces, self._own = [Node('body', 'body')], [], {}
        self._join(self._own, self._names(B), lambda key: 0, lambda key: key)
        for z in B.pieces.values(): self._take(z, 'base', self._own, 0)
        for p in self.placements: self._host(p)
        for n, s in _steps(d['after']): s['run'](self, d['after'][n])

    def _names(self, B): return {x for z in B.pieces.values() for x in [z.node] + [i[1] for i in z.mesh.ink] if x} | {s.node for s in B.sockets if s.node} | {m['node'] for m in B.marks if m['node']}

    def _join(self, own, names, host, called, place=None):
        """makes the nodes that these pieces name, in the descriptor's order, parents first"""
        N = self.sp.d['nodes']
        def make(key):
            if key in own: return own[key]
            x = N[key]; up = x['parent']; up = make(up) if up and (place is None or up in names) else self._own.get(up, host(key)) if up else host(key); pv, ax, f = tuple(x['pivot']), _norm(x['axis']), 1.0
            if place:
                pos, q, f, mirror = place
                if mirror: pv = (-pv[0], pv[1], pv[2]); ax = (-ax[0], ax[1], ax[2]) if x['move'] == 'slide' else (ax[0], -ax[1], -ax[2])
                pv, ax = _add(pos, qrot(q, _mul(pv, f))), qrot(q, ax)
            self.nodes.append(Node(called(key), key, x, up, pv, ax, f)); own[key] = len(self.nodes) - 1; return own[key]
        for key in N:
            if key in names: make(key)

    def _host(self, p):
        """a placed part: what node it is on, the nodes of its own, its pieces"""
        s, b = p.on, self.sp.parts[p.part]; up = self._own if p.parent is None else p.parent.nodes; p.node = s.node if isinstance(s.node, int) else up.get(s.node, self._own.get(s.node, 0) if p.parent is None else p.parent.node) if s.node else 0 if p.parent is None else p.parent.node
        names = self._names(b); p.nodes = {n: self._own[n] for n in names if n in self._own}; self._join(p.nodes, names, lambda key: p.node, lambda key: '%s.%02d' % (key, int(p.label.split(':')[0])), (p.pos, p.q, p.s, p.mirror))
        for z in b.pieces.values(): self._take(z, p.label, p.nodes, p.node, p, b.up)

    def _take(self, z, owner, own, host, p=None, up=0.0):
        m, o = z.mesh, Mesh(); f = -1.0 if p and p.mirror else 1.0
        if p:
            o.P = [_add(p.pos, qrot(p.q, (v[0] * p.s * f, v[1] * p.s, v[2] * p.s))) for v in m.P]; o.N = [qrot(p.q, (n[0] * f, n[1], n[2])) for n in m.N]; o.T = [(a, c, b) for a, b, c in m.T] if p.mirror else list(m.T); _finish(o.P, o.N, o.T, z.cut_v, z.cut_t, up)
        else: o.P, o.N, o.T = list(m.P), list(m.N), list(m.T)
        o.UV, o.cut = list(m.UV), list(m.cut); node = own[z.node] if z.node else host; o.ink = [(a, own[b] if b else None) for a, b in m.ink]
        c = Piece(z.id, z.k, o, z.material, node, z.role, z.thick_m and z.thick_m * (p.s if p else 1.0), z.rests, z.data, owner, z.shape); c.place = (p.pos, p.q, p.s, p.mirror) if p else ((0.0, 0.0, 0.0), QID, 1.0, False); self.pieces.append(c)

    def node_index(self, x):
        """a node by its number, its own name (door.03) or its name in the descriptor (the first of them)"""
        if isinstance(x, int): return x
        i = next((i for f in ('name', 'key') for i, n in enumerate(self.nodes) if getattr(n, f) == x), None)
        if i is None: raise ScnError('no node %r%s' % (x, _near(x, [n.name for n in self.nodes])))
        return i

    def rnd(self, name, i=0): return rnd(self.seed, stream(name), i, CH.SHAPE)

    def skin(self, ref):
        bad = scn_materials.ref_fault(ref, self.sp.d['materials'])
        if bad: raise ScnError(bad)
        return scn_materials.Skin(ref, self.sp.d['materials'][scn_materials.split(ref)[0]])

    def add(self, id, mesh, role='loose', material=None, node='body', thick_m=None, data=None):
        """a new piece from a mesh (a part of another piece's, or drawn). All of it goes to the node; with a material all of it is of that, without one it keeps what it was drawn with"""
        m = Mesh(); m.P, m.N, m.UV, m.T, m.cut, m.ink = mesh.P, mesh.N, mesh.UV, mesh.T, mesh.cut, [(None if material else a, None) for a, _ in mesh.ink]
        z = Piece(id, {}, m, scn_materials.split(material)[0] if material else self.sp.mats[0], self.node_index(node), role, thick_m, None, data); z.place = ((0.0, 0.0, 0.0), QID, 1.0, False); self.pieces.append(z); return z

    def drop(self, piece): self.pieces.remove(piece)

    def shade(self, piece, fn):
        N = [tuple(fn(p, n)) for p, n in zip(piece.mesh.P, piece.mesh.N)]; W = piece.C or [(1.0,) * len(N[0])] * len(N); k = max(len(N[0]), len(W[0])) if N else 3; w = lambda c: tuple(c) + (1.0,) * (k - len(c)); piece.C = [tuple(x * y for x, y in zip(w(a), w(b))) for a, b in zip(W, N)]

    def plant(self, group, sockets):
        G = dict(self.sp.groups)[group]; n = len(self.placements); self._grow(self._group(group, G, [(s.pos, s.q, s.scale, s) for s in sockets], 0, None))
        if self.lod: self.placements[n:] = [p for p in self.placements[n:] if not self._dropped(p, 3 - self.lod)]             # what a group leaves out far away, as on a base
        for p in self.placements[n:]: self._host(p)
        return self.placements[n:]

    def marks(self):
        """the base's marks as this instance needs them: of a ruin, a box where a wall still stands, and none for what is gone"""
        M = self.sp.bases[self.base].marks; R = getattr(self, 'ruin', None)
        if not R or not R['parts']['collapse'] or not R['boxes'] and not R['fallen']: return M
        cut, have = {x['piece'] for x in R['boxes']} | {z.id for z in self.pieces if z.owner == 'base' and isinstance(z.data, dict) and z.data.get('broken')}, {z.id for z in self.pieces if z.owner == 'base'}
        return [m for m in M if m['piece'] in have and not (m['name'].startswith('collide') and m['piece'] in cut)] + [{'name': 'collide.box', 'piece': x['piece'], 'at': tuple(x['at']), 'q': axis_q((0.0, 1.0, 0.0), x['yaw_deg']), 'size': tuple(x['size']), 'node': None, 'extras': {}} for x in R['boxes']]

    def rests_on(self, piece, gap=0.05):
        """the names of the pieces that carry this one, and "ground": as declared, else those whose box it stands on or in, within a hand's breadth"""
        if piece.rests is not None: return [x if x == 'ground' or piece.owner == 'base' else '%s/%s' % (piece.owner, x) for x in piece.rests]
        if not piece.mesh.P: return []
        lo, hi = piece.box(); out = ['ground'] if lo[1] <= 0.02 else []
        for z in self.pieces:
            if z is piece or not z.mesh.P: continue
            a, b = z.box()
            if all(a[j] <= hi[j] + 0.02 and b[j] >= lo[j] - 0.02 for j in (0, 2)) and a[1] < lo[1] - 1e-6 and b[1] >= lo[1] - gap: out.append(z.name)
        return out

    def frames(self, state=None):
        """where each node stands: [(rotation, shift)], a corner goes to shift + rotation * corner. state: {name: value, or "open": the far end}, over the nodes' own"""
        want = {}
        for n, v in (state or {}).items():
            hit = [i for i, x in enumerate(self.nodes) if n in (x.name, x.key)]
            if not hit: raise ScnError('no node %r%s' % (n, _near(n, [x.name for x in self.nodes if x.move])))
            for i in hit:
                if not self.nodes[i].move: raise ScnError('the node %r does not move' % n)
                want[i] = max(self.nodes[i].range, key=abs) if v == 'open' else v
        out = {}
        def at(i):
            if i in out: return out[i]
            x = self.nodes[i]; q, t = x.turned(want.get(i, x.state)); t = _add(t, _sub(x.pivot, qrot(q, x.pivot)))
            if x.parent is not None: Q, S = at(x.parent); q, t = qmul(Q, q), _add(S, qrot(Q, t))
            out[i] = (q, t); return out[i]
        return [at(i) for i in range(len(self.nodes))]

    def hidden(self, hide=None):
        """the numbers of the nodes that are not seen: those not shown by default, those named, and all that are on them"""
        for n in hide or ():
            if not any(n in (x.name, x.key) for x in self.nodes): raise ScnError('no node %r%s' % (n, _near(n, [x.name for x in self.nodes])))
        gone = {i for i, x in enumerate(self.nodes) if not x.shown or x.name in (hide or ()) or x.key in (hide or ())}
        while True:
            more = {i for i, x in enumerate(self.nodes) if x.parent in gone} - gone
            if not more: return gone
            gone |= more

    def whole(self):
        """everything closed and nothing left out: what an export takes apart by node"""
        return self._parts(set(), [(QID, (0.0, 0.0, 0.0))] * len(self.nodes))

    def _parts(self, gone, F):
        P, N, UV, T, cut, own, M, W, Z, S = [], [], [], [], [], [], [], [], [], []; num = {n: i for i, n in enumerate(self.sp.mats)}; free = QID, (0.0, 0.0, 0.0)
        wide = max([len(z.C[0]) for z in self.pieces if z.C] or [0])
        for zi, z in enumerate(self.pieces):
            m, use = z.mesh, {}
            for t, c, (mat, node) in zip(m.T, m.cut, m.ink):
                node = z.node if node is None else node if isinstance(node, int) else self.node_index(node)
                if node in gone: continue
                for i in t:
                    if (i, node) in use: continue                # a corner two nodes share is two corners
                    use[i, node] = len(P); q, s = F[node]; still = F[node] == free; P.append(m.P[i] if still else _add(s, qrot(q, m.P[i]))); N.append(m.N[i] if still else qrot(q, m.N[i])); UV.append(m.UV[i]); S.append(tuple(z.C[i]) + (1.0,) * (wide - len(z.C[i])) if z.C else (1.0,) * wide)
                T.append(tuple(use[i, node] for i in t)); cut.append(c); own.append(z.owner); M.append(num[z.material if mat is None else mat]); W.append(node); Z.append(zi)
        return {'P': P, 'N': N, 'UV': UV, 'C': self._colours(P, S if wide else None), 'T': T, 'cut': cut, 'own': own, 'M': M, 'node': W, 'piece': Z}

    def _colours(self, P, S=None):
        gs = self.sp.d['ground_shade']
        if not S and not gs and all(abs(x - 1) <= 1e-9 for x in self.tint): return None
        sh = lambda y: 1 - gs[0] * (1 - min(1.0, max(0.0, y) / gs[1])) if gs else 1.0; C = [_mul(self.tint, sh(p[1])) for p in P]
        return [tuple(a * b for a, b in zip(c + (1.0,), s)) for c, s in zip(C, S)] if S else C

    def mesh(self, hide=None, state=None):
        """contract 4: everything in one, unposed. hide, state: contract 9"""
        if self.sp.rich: return self._parts(self.hidden(hide), self.frames(state))
        if hide or state: raise ScnError('%s has no nodes to hide or move' % self.sp.d['name'])
        B = self.sp.bases[self.base]; P, N, UV, T, cut, own = list(B.mesh.P), list(B.mesh.N), list(B.mesh.UV), list(B.mesh.T), list(B.mesh.cut), ['base'] * len(B.mesh.T)
        for p in self.placements:
            b = self.sp.parts[p.part]; m = b.mesh; f = -1.0 if p.mirror else 1.0; vp = [_add(p.pos, qrot(p.q, (v[0] * p.s * f, v[1] * p.s, v[2] * p.s))) for v in m.P]; vn = [qrot(p.q, (n[0] * f, n[1], n[2])) for n in m.N]
            vt = [(a, c, b_) for a, b_, c in m.T] if p.mirror else list(m.T)
            _finish(vp, vn, vt, b.cut_v, b.cut_t, b.up); o = len(P); P += vp; N += vn; UV += m.UV; T += [(a + o, c + o, d + o) for a, c, d in vt]; cut += m.cut; own += [p.label] * len(m.T)
        gs = self.sp.d['ground_shade']; C = None
        if gs or any(abs(x - 1) > 1e-9 for x in self.tint):
            sh = lambda y: 1 - gs[0] * (1 - min(1.0, max(0.0, y) / gs[1])) if gs else 1.0; C = [_mul(self.tint, sh(p[1])) for p in P]
        return {'P': P, 'N': N, 'UV': UV, 'C': C, 'T': T, 'cut': cut, 'own': own}

    def matrix(self, turn_deg=0.0):
        """contract 5: (quaternion, (sx, sy, sz), drop)"""
        o = self.pose; a = math.radians(o['lean_az_deg']); l = o['lean_deg']; q = qmul(axis_q((math.sin(a), 0.0, -math.cos(a)), l), axis_q(UP, o['yaw_deg'] + turn_deg)); w = o['scale'] * o['width']
        return q, (w, o['scale'], w), self.sp.bases[self.base].foot * w * math.sin(math.radians(l))

    def posed(self, at=(0.0, 0.0, 0.0), turn_deg=0.0, mesh=None):
        m = mesh or self.mesh(); q, s, drop = self.matrix(turn_deg); at = (at[0], at[1] - drop, at[2])
        return dict(m, P=[_add(at, qrot(q, (p[0] * s[0], p[1] * s[1], p[2] * s[2]))) for p in m['P']], N=[_norm(qrot(q, (n[0] / s[0], n[1] / s[1], n[2] / s[2])), UP) for n in m['N']])


def assemble(species, seed=0, lod=0, base=None):
    """base: this one, whatever the seed would pick"""
    sp = species if isinstance(species, Species) else Species(species)
    if base is not None and base not in sp.bases: raise ScnError('no base %r%s' % (base, _near(base, sp.bases)))
    return Instance(sp, seed, lod, base)


def groups_of(m):
    """contract 9: a merged mesh taken apart: [(node, material, {'P', 'N', 'UV', 'C', 'T', 'cut'})], node by node, material by material"""
    G = {}
    for k, w in enumerate(zip(m['node'], m['M'])): G.setdefault(w, []).append(k)
    out = []
    for (n, a), ks in sorted(G.items()):
        use = {}; T = [tuple(use.setdefault(i, len(use)) for i in m['T'][k]) for k in ks]; I = list(use); out.append((n, a, dict({x: [m[x][i] for i in I] for x in ('P', 'N', 'UV')}, C=[m['C'][i] for i in I] if m['C'] else None, T=T, cut=[m['cut'][k] for k in ks])))
    return out


def floating(inst, gap_share=0.01, mesh=None):
    """what nothing holds. The base's own pieces must reach the ground (y = 0) or each other; every part must cross or touch, within 1% of the height, the
    base or a part that is itself held. Where there are ground sockets, or no base, the ground holds too"""
    m = mesh or inst.mesh(); P, T = list(m['P']), list(m['T']); n = len(T); r = 2 * max([1.0] + [max(abs(p[0]), abs(p[2])) for p in P]); o = len(P); P += [(-r, 0.0, -r), (r, 0.0, -r), (r, 0.0, r), (-r, 0.0, r)]; T += [(o, o + 1, o + 2), (o, o + 2, o + 3)]
    gap = max([anchor.size_gap(m['P'], gap_share)] + [1.3 * p['lift_m'] for o in list(inst.sp.d['bases'].values()) + list(inst.sp.d['parts'].values()) for p in o['pieces'] if p['shape'] == 'patch']); own = {}
    for k in range(n): own.setdefault(m['own'][k], []).append(k)
    if inst.sp.rich and mesh is None:                            # a piece that says what it rests on, and is there, is held: a lid open below, wider than its box, touches with nothing
        name, first = {z.name: z for z in inst.pieces}, {}
        for k, i in enumerate(m['piece']): first.setdefault(i, k)
        at = {z.name: first[i] for i, z in enumerate(inst.pieces) if i in first}
        for z in inst.pieces:
            for y in (inst.rests_on(z) if z.rests and z.name in at else ()):
                if y not in at: continue
                (a, b), (c, e) = z.box(), name[y].box()
                if all(a[j] <= e[j] + gap and c[j] <= b[j] + gap for j in range(3)): own[z.owner].append(len(T)); T.append((T[at[z.name]][0], *T[at[y]][:2]))
    base = own.pop('base', []); ground = [n, n + 1]; out = anchor.find_floating(P, T, [('base', base)], ground, gap) if base else []
    on_ground = {p.label for p in inst.placements if p.parent is None and p.on.ground}
    loose = [(a, b) for a, b in own.items() if a not in on_ground]; feet = [(a, b) for a, b in own.items() if a in on_ground]; out += anchor.find_floating(P, T, feet, ground + base, gap)
    return out + anchor.find_floating(P, T, loose, base + [k for _, b in feet for k in b] + (ground if not base and not feet else []), gap)


def slug(name):
    import re
    return re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-') or 'piece'


# ------------------------------------------------------------------ what the other files add (at the end: they use the names above)
registry.bind(SHAPES, BUILD, SPECIES); registry.load('shapes')

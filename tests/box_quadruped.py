"""A box-built quadruped written to glTF for the tests: hips (the root) with a chest and a head ahead of them, and four
legs of three bones (thigh, shin, foot), each bone skinned to its own box. Clips are given as functions of the clip's
phase u (0 to 1) returning {bone: (local rotation, local position)} for the bones that move. Standard library only."""
import base64, math, os, struct, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
from lowpoly import gltf_io  # noqa: E402
from lowpoly.spring_bake import encode_clip  # noqa: E402

BONES = ['hips', 'chest', 'head',
         'thigh_l', 'shin_l', 'foot_l', 'thigh_r', 'shin_r', 'foot_r',
         'arm_l', 'fore_l', 'paw_l', 'arm_r', 'fore_r', 'paw_r']
PARENT = [None, 0, 1, 0, 3, 4, 0, 6, 7, 1, 9, 10, 1, 12, 13]
# world joint positions in the bind pose: x to the left, y up, z forward (metres)
JOINT = {'hips': (0, 0.6, -0.3), 'chest': (0, 0.6, 0.3), 'head': (0, 0.7, 0.6)}
for side, x in (('l', 0.15), ('r', -0.15)):
    JOINT['thigh_' + side] = (x, 0.55, -0.3); JOINT['shin_' + side] = (x, 0.32, -0.3); JOINT['foot_' + side] = (x, 0.1, -0.3)
    JOINT['arm_' + side] = (x, 0.55, 0.3); JOINT['fore_' + side] = (x, 0.32, 0.3); JOINT['paw_' + side] = (x, 0.1, 0.3)
IDENT = (0.0, 0.0, 0.0, 1.0)


def local(i, rig=None):
    bones, parent, joint = (rig or (BONES, PARENT, JOINT))[:3]
    p = parent[i]; j = joint[bones[i]]
    return j if p is None else tuple(a - b for a, b in zip(j, joint[bones[p]]))


def box(lo, hi):
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    v = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    f = [(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4),
         (1, 5, 7), (1, 7, 3)]
    return v, f


def boxes():
    out = [('hips', box((-0.17, 0.5, -0.45), (0.17, 0.72, 0.0))), ('chest', box((-0.17, 0.5, 0.0), (0.17, 0.74, 0.45))),
           ('head', box((-0.08, 0.62, 0.45), (0.08, 0.8, 0.75)))]
    for side in 'lr':
        for top, mid, low in (('thigh', 'shin', 'foot'), ('arm', 'fore', 'paw')):
            x, _, z = JOINT[top + '_' + side]
            out.append((top + '_' + side, box((x - 0.04, 0.32, z - 0.04), (x + 0.04, 0.5, z + 0.04))))
            out.append((mid + '_' + side, box((x - 0.035, 0.1, z - 0.035), (x + 0.035, 0.32, z + 0.035))))
            out.append((low + '_' + side, box((x - 0.04, 0.0, z - 0.03), (x + 0.04, 0.1, z + 0.08))))
    return out


def write(path, clips, dur=1.2, samples=25, rig=None):
    """clips: {name: fn(u) -> {bone name: (rotation or None, position or None)}}; rig: (bones, parents, joints, boxes) for
    another body than the quadruped's"""
    rig = rig or (BONES, PARENT, JOINT, boxes)
    BONES_, PARENT_, JOINT_, boxes_ = rig
    nb = len(BONES_)
    rest = []; inv = []
    for i in range(nb):
        rest += list(IDENT) + list(local(i, rig)); inv += list(IDENT) + [-c for c in JOINT_[BONES_[i]]]
    corners = []; tris = []
    for name, (v, f) in boxes_():
        b = BONES_.index(name); base = len(corners)
        for p in v: corners.append(p + (0.0, 1.0, 0.0, 0.5, 0.5, 1.0, 0.0, 0.0, 0.0, float(b), 0.0, 0.0, 0.0))
        tris += [tuple(base + k for k in t) for t in f]
    vraw = b''.join(struct.pack('<16f', *c) for c in corners)
    iraw = b''.join(struct.pack('<3H', *t) for t in tris)
    anims = {}
    for name, fn in clips.items():
        keys = []
        frames = [fn(k / (samples - 1)) for k in range(samples)]
        for i in range(nb):
            rk, pk = [], []
            for k, fr in enumerate(frames):
                u = k / (samples - 1); r, p = fr.get(BONES_[i], (None, None))
                rk.append((u,) + tuple(r or IDENT)); pk.append((u,) + tuple(p or local(i, rig)))
            keys.append((rk, pk))
        anims[name] = {'d': dur, 'k': encode_clip(keys)}
    A = {'id': 'box', 'name': 'box model', 'tex': [''], 'bones': BONES_, 'parent': [p if p is not None else -1 for p in PARENT_],
         'rest': rest, 'inv': inv, 'anims': anims, 'idle': '',
         'subs': [{'v': base64.b64encode(vraw).decode(), 'i': base64.b64encode(iraw).decode(), 'r': [[0, 0, len(tris)]]}]}
    gltf_io.write_gltf(A, path)
    return path


def qx(a): return (math.sin(a / 2), 0.0, 0.0, math.cos(a / 2))
def qz(a): return (0.0, 0.0, math.sin(a / 2), math.cos(a / 2))
def ramp(u, a, b): return max(0.0, min(1.0, (u - a) / (b - a)))

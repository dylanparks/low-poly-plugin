"""Effects: the descriptor and its simulation (spells, particles, dust, explosions, auras, weather). Standard library only.

WHY. An effect is a few soft sprites and simple shapes moving under simple rules; what makes it read is counts, timing,
size and colour over life. So an effect is DATA (a JSON descriptor) and this module is the one definition of what the data
means. A viewer (JavaScript) and an engine (C#) play the same file, so everything below is written to be ported: every
value is a function of (descriptor, seed, sockets, t), with no hidden state and no frame rate. The same call twice, or
the frames in any order, give the same picture.

API
  load(path) / resolve(effect) -> (effect with every default written out, info)      validate(effect) -> [error, ...]
  Sim(effect, seed=0, sockets=None, detail=1.0, stop_s=None)     .state(t) -> [item, ...]   .live(t)   .end()   .stages
  state(effect, t, seed=0, **kw) -> Sim(...).state(t)            schema_md() -> every key, its type and its default
  rnd(seed, layer, i, channel) -> [0, 1)                         StandRig(...)  the default sockets (a standing figure)

THE DESCRIPTOR (schema_md() lists every key; `lp fx schema` prints it)
  {"fx_version": 1, "name", "family", "loop": "once"|"until_stopped", "duration_s", "stages", "movers", "layers", ...}
  A layer is one primitive (sprite ribbon ring tube beam sphere disc decal mesh light) with emission, a spawn shape,
  velocities and forces, curves over life, a texture and a blend. "kind" (fire, smoke, spark...) names a profile in
  profiles/fx/layer-<kind>.json that fills in the keys the layer leaves out. Players read RESOLVED descriptors
  (`lp fx export`), which need no profiles.

=================================================================================================
THE SIMULATION CONTRACT (what a port must reproduce; tests/test_fx.py holds known answers, and `lp fx export` writes
golden.json, sampled states to test a port against)

Units and space. Metres, seconds, radians, kilograms never. Right-handed, +Y up, +Z the way the figure faces, +X its LEFT
  (glTF's axes; a left-handed engine negates x of every position and direction and reverses angles). Quaternions x,y,z,w.
Numbers. IEEE doubles here; floats are enough for a port (match to 1e-3).

1 Random numbers. All integers are unsigned 32-bit and wrap (JavaScript: Math.imul and >>> 0).
    mix(h):  h ^= h >> 16; h *= 0x85EBCA6B; h ^= h >> 13; h *= 0xC2B2AE35; h ^= h >> 16
    hash(seed, layer, i, channel):  h = mix(seed ^ 0x9E3779B9); for x in (layer, i, channel): h = mix(h ^ ((x + 1) * 0x9E3779B1))
    rnd = (hash >> 8) / 16777216          (24 bits: the same number in a float and a double)
  layer is the layer's index in "layers", i the instance's index n (3), channel one of CH below. A RANGE key is a number x
  (always x) or [lo, hi], drawn once per instance as lo + (hi - lo) * rnd(its channel).
2 Curves. A CURVE key is a number (constant) or [[u, v], ...] with u rising, linear between keys, held outside them; v is a
  number or a colour. Two keys at one u make a step (the later wins from that u on). u is the normalised age, age / life.
3 Time. Stage start = (0 - prewarm_s, or the end of the stage named by "after", or the stop time for "after": "stop")
  + its start_s. Stage length = duration_s, or its mover's travel time (5); with neither, it lasts to the effect's
  duration_s (once), is endless (until_stopped), or is 0 (after "stop"). Being stopped at stop_s ends every stage running then; stages starting later
  never start, except those after "stop".
  A layer starts at S = its stage's start + start_s + the desync delay (range desync.first_delay on CH.DELAY with i = 0, when
  the effect loops until stopped and the layer does not say "desync": false).
  Emission: a window emits N instances. burst: N = burst, spacing = stagger_s (0), jitter 0. rate: N = ceil(rate * T - 1e-6)
  with T = for_s or what is left of the stage (endless: N is endless), spacing = 1 / rate, jitter 1.
  With "repeat", window c = 0, 1, 2... (count of them, 0 = while the stage lasts) starts at S + c * P + (rnd(CH.REPEAT, i = c) - 0.5) * W
  for c > 0 (c = 0 starts at S), every = P or [a, b]: P = (a + b) / 2, W = (b - a) / 2, which keeps every gap in [a, b].
  A window that would start at or after the stage's end does not.
  Instance j of window c has n = c * N + j (N endless: n = j), and is born at window start + (j + jitter * rnd(CH.BIRTH)) * spacing.
  Instances born at or after the stage's end (rate without for_s, repeat) or after a stop are never born.
  life L: range life_s; "hold": lives until its stage ends at E, then fades: it dies at E + fade_s[1], and u is 0.5 throughout.
  Alive while 0 <= t - birth < L.
  "emit.from": "<layer>" makes the layer the child of an earlier one: a thrown lump's own trail. An instance born at b takes the parent's instance
  number floor(rnd(CH.PARENT) * count) of those alive at b (in the order: window, then j; ribbons and the dead by a floor left out); with none
  alive it is never born. Its anchor is where that instance was at b, and "inherit" reads that instance's velocity.
4 Sockets. socket(name, t) -> (position, quaternion), given by the player: the figure's, or a mover (5). A layer's anchor is its
  socket's position at T, where T = t with follow.pos, else the instance's birth: static instances stay in the world,
  which is what leaves a trail. "bone:<name>" asks for a bone by name.
5 Movers are sockets that move. Path: A = from(start), B = to(t), s = clamp((t - start) / travel), travel = travel_s or
  |to(start) - from(start)| / speed_ms; position = A + (B - A) * s^ease + up * arc_m * 4 s (1 - s) + wobble r sin(pi s) *
  (e1 cos w + e2 sin w), w = 2 pi turns s, (e1, B - A, e2) the basis of (6). It waits at A before and stays at B after.
  Rotation: +Z along B - A. Orbit: around(t) + (r cos a, h + rise_ms * dt, r sin a), a = phase + rads * dt, dt = max(0, t - start).
  A mover starts when the stage that names it ("mover") starts, else at its start_s.
6 The layer's frame. axis d = the socket's rotation (at birth, only with follow.rot; otherwise none) applied to "axis", or, with
  "aim", the direction from the anchor to that socket. Basis: r = (0,1,0) unless |d.y| > 0.999, then (0,0,1);
  e1 = normalise(d x r); e2 = e1 x d. Shape coordinates (x, y, z) mean x e1 + y d + z e2. d = +Y gives e1 = +X, e2 = +Z.
7 Spawn shape: p0 = offset_m (turned by the socket's rotation under follow.rot) + the shape's point; o = its out direction.
  a, b, c = rnd on CH.A, CH.B, CH.C; dir(p, q) = (sqrt(1-y^2) cos f, y, sqrt(1-y^2) sin f), y = 2p - 1, f = 2 pi q.
    point     p = 0, o = dir(a, b)
    sphere    o = dir(a, b) (y = |y| with "upper"), p = o * cbrt(r0^3 + (r1^3 - r0^3) c)
    ring      (also "disc", "cylinder": the same) f = 2 pi a, or 2 pi k / K with "even"; o = (cos f, 0, sin f);
              p = o * sqrt(r0^2 + (r1^2 - r0^2) b) + d * (h0 + (h1 - h0) c)
    spiral    s = frac(k / K), f = 2 pi (turns s + (k mod arms) / arms), radius r0 + (r1 - r0) s, height h0 + (h1 - h0) s; o as the ring's
    line      the anchor becomes lerp(socket(T), socket "to"(T), s), s = a or (k + 0.5) / K with "even"; p = dir(b, c) * r1 * cbrt(a'),
              a' = rnd(CH.D); o = dir(b, c)
    box       p = ((a - 0.5) x, (b - 0.5) y, (c - 0.5) z) in world axes; o = dir(CH.D, CH.E)
  "jitter_m": p += dir(CH.JIT, CH.JIT + 1) * jitter_m * cbrt(rnd(CH.JIT + 2)), so that a drawn figure does not look ruled.
  k = j, the index in its window; K = "steps", or the window's N. phase is added to f.
8 Velocity: v0 = o * out + cone(d) * along + tangent * swirl + dir(CH.F, CH.G) * random, each speed a range; tangent = (-o.z, 0, o.x)
  normalised; cone(d) = d, or within cone_deg g of it: cos q = 1 - rnd(CH.H) (1 - cos g), f = 2 pi rnd(CH.I),
  (sin q cos f, cos q, sin q sin f). Plus inherit * the anchor's velocity at birth ((p(birth) - p(birth - 1/120)) * 120).
9 Motion: v' = A - k v. A = (0, gravity_ms2, 0) + every force whose window holds the age (acc, or out along o; times
  2 rnd(CH.FORCE + index) - 1 with "vary"). k = drag.k while the age is in drag.window, else 0. Solved exactly between the window
  ends: k = 0: p += v s + A s^2 / 2, v += A s. k > 0: w = A / k, e = exp(-k s): p += w s + (v - w)(1 - e) / k, v = w + (v - w) e.
  floor (not with follow.pos): when the world height falls below floor.y inside a span, the crossing is found by 24 halvings
  between the apex (or the span's start) and the span's end; there "die" ends the instance; else v.y *= -bounce,
  v.x and v.z *= 1 - friction, and it goes on; a rebound under 0.25 m/s, or the 8th hit, is rest: it stays, and its spin stops.
10 Placement: q = p(age), measured from the anchor; q *= radius_curve(u); q turned about d by orbit_rads * age; q += wander:
  amp_m * (sin 2 pi (hz age + g) - sin 2 pi g) per axis, g = rnd(CH.WANDER + axis), or with "shared" (a flame whose tongues lean as one)
  amp_m * u * sin 2 pi (hz t + g) on x and z only, g = rnd(CH.WANDER + axis, i = 0); with follow.rot q is turned by
  R(t) R(birth)^-1 of the socket. position = anchor(T) + q; with "home", lerp(position, home socket(t), u^power).
  velocity (for align "velocity") = v of (9) turned the same way, plus orbit_rads d x q.
  Mesh: its axis leans from d toward the shape's out direction o by lean_deg (a range, CH.LEAN; o without its part along d); not with follow.rot.
11 Looks: size = size_m (range) * size_curve(u) (sprite: the quad's width, height = width * aspect; sphere, disc, decal, ring: the diameter;
  mesh: the size of its unit box; beam, ribbon: the width) * grow, grow = min(1, age / scale_s[0]) * min(1, (life end - t) / scale_s[1]). alpha = alpha (range) * alpha_curve(u) * fade, where fade = min(1, age / fade_s[0]) *
  min(1, (life end - t) / fade_s[1]). colour = colour(u) * intensity * (1 - colour_jitter * rnd(CH.TINT)),
  where with "colour_2" colour(u) is lerp(colour(u), colour_2(u), rnd(CH.HUE)). rim = rim(u) times the same intensity and jitter (15).
  "textures": the image is number floor(rnd(CH.TEX) * count) of the list. A mesh turns by angle about a random axis when it spins, else about its own.
  pulse: value *= 1 - amount * (0.5 - 0.5 cos(2 pi age / period_s)), of alpha, size or both. flicker: alpha *= 1 - amount * noise, noise linear between
  rnd(CH.FLICKER, i = floor(x)) and the next, x = max(0, t) * hz. angle = angle (range) + spin_rads (range) * age (to rest).
  Flipbook frame = floor(age * fps + start) mod frames, start = floor(frames * rnd(CH.FRAME)) with "random_start"; fps 0: floor(u * frames).
  Frames run left to right, top to bottom. uv offset = uv_scroll * age.
12 Texture space, (0, 0) the image's top left. sprite, disc, decal: the image as seen, disc and decal seen from above with e1 right.
  tube: u round the axis (times uv_repeat[0]), v = 0 (the image's top row) at the BOTTOM rim, 1 at the top. ring: u round, v = 0 at the OUTER
  rim. sphere: u round, v from the top pole. "uv_flip" swaps v. ribbon: u = 1 at the head, 0 at the tail, v across. beam: u from the
  socket to "to" (times length / repeat_m), v across.
13 Ribbons: the path the instance has travelled: points at times from th = min(t, death) back to max(birth, t - trail_s), evenly spaced;
  share = (t - time) / trail_s; width * width_curve(share), alpha * trail_alpha(share). Drawn until death + trail_s. With "to", each point is a
  pair (socket, "to" socket at that time): a blade's edge. Otherwise the strip turns its width to the camera.
14 Beams: from the anchor to socket "to"(T): points m = max(2, 1 + round(length * points_per_m)); inner point i is moved by
  dir * jitter_m * x (dir from CH.A, CH.B, x from CH.C, with i = n * 256 + point and seed ^ mix(floor(age / rejitter_s) + 1)).
15 Blending, in display (gamma) space, channels clamped to 1 after every draw. T = texel, C = colour, a = alpha (clamped to 0..1):
    add      out = dst + T.rgb * C * T.a * a         glows, fire, magic (light)
    alpha    out = lerp(dst, T.rgb * C, T.a * a)      smoke, dust, debris (matter)
    add_hot  out = dst + T.rgb * C * a                flashes and bolts: T.a is ignored, so the sprite's RGB must fall to black
  No texture: T = 1. An energy sprite (RGB = alpha: "class" in the exported textures) under alpha is drawn with T.rgb = 1: its shape, not its shading.
  rim: C is not one colour but C(g) = lerp(rim, colour, smoothstep(0.25, 0.8, g)), g the texel's grey (T.r; T.a for an energy sprite under alpha):
  the thin feather of each sprite takes the rim, its core the colour. So where one sprite lies the rim's hue shows, and only where many overlap does it
  burn pale. A mesh's rim: C = lerp(colour, rim, 1 - |n . view|) per face, before its shading (0.45 + 0.65 max(0, n . sun)).
  Draw order: "order", then the layer's index; inside an alpha layer far to near. Depth test on, depth write off.
  light: a point light of radius size_m / 2 at the position, colour C, strength a.
================================================================================================="""
import difflib, json, math, os, sys

if __name__ == '__main__' or 'lowpoly' not in sys.modules: sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lowpoly import contract  # noqa: E402

FX_VERSION = 1
M32 = 0xFFFFFFFF
TAU = 2 * math.pi
INF = float('inf')
FAMILIES = ('spell', 'projectile', 'impact', 'explosion', 'aura', 'dust', 'smoke', 'fire', 'water', 'weather', 'item', 'event')
PRIMITIVES = ('sprite', 'ribbon', 'ring', 'tube', 'beam', 'sphere', 'disc', 'decal', 'mesh', 'light')
BLENDS = ('add', 'alpha', 'add_hot')
ALIGNS = ('camera', 'velocity', 'axis', 'ground')
SHAPES = ('point', 'sphere', 'ring', 'disc', 'cylinder', 'line', 'spiral', 'box')
SOCKETS = ('origin', 'ground', 'chest', 'front', 'head', 'eye_l', 'eye_r', 'hand_l', 'hand_r', 'weapon_base', 'weapon_tip',
           'foot_l', 'foot_r', 'light', 'target', 'target_ground', 'target_2', 'target_2_ground', 'target_3', 'target_3_ground')


class CH:
    """the random channels: one stream per use, so adding a module never reshuffles the others"""
    BIRTH, LIFE, SIZE, ALPHA, ANGLE, SPIN, A, B, C, D, E, F, G, H, I = range(15)
    OUT, ALONG, SWIRL, RANDOM, ORBIT, GRAVITY, DRAG, FRAME, TINT, SPIN_A, SPIN_B = range(15, 26)
    WANDER = 26          # 26, 27, 28
    FORCE = 32           # 32 + the force's index (at most 8)
    REPEAT, DELAY, FLICKER = 40, 41, 42
    HUE, TEX, PARENT, LEAN = 43, 44, 45, 46
    JIT = 47             # 47, 48, 49


class FxError(Exception):
    """a descriptor that can't be played; .errors lists every fault"""
    def __init__(self, errors):
        self.errors = [errors] if isinstance(errors, str) else list(errors)
        Exception.__init__(self, '; '.join(self.errors))


# ------------------------------------------------------------------ random numbers
def mix(h):
    h ^= h >> 16; h = h * 0x85EBCA6B & M32; h ^= h >> 13; h = h * 0xC2B2AE35 & M32
    return h ^ h >> 16


def hash32(seed, layer, i, channel):
    h = mix((seed & M32) ^ 0x9E3779B9)
    for x in (layer, i, channel): h = mix(h ^ ((x + 1) * 0x9E3779B1 & M32))
    return h


def rnd(seed, layer, i, channel): return (hash32(seed, layer, i, channel) >> 8) / 16777216.0


# ------------------------------------------------------------------ maths
def _add(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
def _sub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def _mul(a, s): return (a[0] * s, a[1] * s, a[2] * s)
def _dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def _cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def _len(a): return math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2])
def _lerp(a, b, s): return (a[0] + (b[0] - a[0]) * s, a[1] + (b[1] - a[1]) * s, a[2] + (b[2] - a[2]) * s)


def _norm(a, other=(0.0, 1.0, 0.0)):
    l = _len(a); return (a[0] / l, a[1] / l, a[2] / l) if l > 1e-9 else other


def qrot(q, v):
    x, y, z, w = q; t = _mul(_cross((x, y, z), v), 2.0)
    return _add(_add(v, _mul(t, w)), _cross((x, y, z), t))


def qmul(a, b):
    ax, ay, az, aw = a; bx, by, bz, bw = b
    return (aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz)


def qconj(q): return (-q[0], -q[1], -q[2], q[3])
QID = (0.0, 0.0, 0.0, 1.0)


def turn(v, axis, a):
    """v turned by angle a about a unit axis (right-handed)"""
    c, s = math.cos(a), math.sin(a)
    return _add(_add(_mul(v, c), _mul(_cross(axis, v), s)), _mul(axis, _dot(axis, v) * (1 - c)))


def basis(d):
    """(e1, d, e2) of contract 6, right-handed"""
    r = (0.0, 0.0, 1.0) if abs(d[1]) > 0.999 else (0.0, 1.0, 0.0)
    e1 = _norm(_cross(d, r)); return e1, d, _cross(e1, d)


def look_q(d):
    """the rotation that takes +Z to d, upright"""
    d = _norm(d, (0.0, 0.0, 1.0)); yaw = math.atan2(d[0], d[2]); pitch = -math.asin(max(-1.0, min(1.0, d[1])))
    return qmul((0.0, math.sin(yaw / 2), 0.0, math.cos(yaw / 2)), (math.sin(pitch / 2), 0.0, 0.0, math.cos(pitch / 2)))


def ball(p, q):
    y = 2 * p - 1; r = math.sqrt(max(0.0, 1 - y * y)); f = TAU * q
    return (r * math.cos(f), y, r * math.sin(f))


def curve(c, u):
    """contract 2; c is a number, a colour or a key list"""
    if not isinstance(c, (list, tuple)) or not isinstance(c[0], (list, tuple)): return c
    if u < c[0][0]: return c[0][1]
    for i in range(len(c) - 1, -1, -1):
        if u >= c[i][0]:
            if i == len(c) - 1: return c[i][1]
            (u0, a), (u1, b) = c[i], c[i + 1]; s = (u - u0) / (u1 - u0)
            return a + (b - a) * s if not isinstance(a, (list, tuple)) else [x + (y - x) * s for x, y in zip(a, b)]


def span(r): return (r[0], r[1]) if isinstance(r, (list, tuple)) else (r, r)
def pick(r, x): return r[0] + (r[1] - r[0]) * x if isinstance(r, (list, tuple)) else r


# ------------------------------------------------------------------ the generated debris meshes (unit box, faceted)
def _mesh(verts, faces): return {'verts': verts, 'faces': faces}
MESHES = {
    # a lump of rock: a cube with its corners pulled about, 12 triangles
    'chunk': _mesh([(-.5, -.38, -.4), (.42, -.5, -.36), (.5, -.3, .38), (-.36, -.44, .5), (-.4, .34, -.5), (.36, .5, -.3), (.3, .32, .46), (-.5, .42, .28)],
                   [(0, 1, 2), (0, 2, 3), (4, 7, 6), (4, 6, 5), (0, 4, 5), (0, 5, 1), (1, 5, 6), (1, 6, 2), (2, 6, 7), (2, 7, 3), (3, 7, 4), (3, 4, 0)]),
    # an ice or glass splinter: a long five-sided double point, 10 triangles
    'shard': _mesh([(0, .5, 0), (0, -.5, 0)] + [(round(.16 * math.cos(TAU * k / 5), 4), round(-.12 + .05 * (k % 2), 4), round(.13 * math.sin(TAU * k / 5), 4)) for k in range(5)],
                   [(0, 2 + (k + 1) % 5, 2 + k) for k in range(5)] + [(1, 2 + k, 2 + (k + 1) % 5) for k in range(5)]),
    # a leaf or a scrap: a folded quad seen from both sides, 4 triangles
    'leaf': _mesh([(-.5, 0, 0), (0, .08, -.3), (.5, 0, 0), (0, .08, .3)], [(0, 2, 1), (0, 3, 2), (0, 1, 2), (0, 2, 3)]),
    # a spike standing on its base (y 0 to 1), for things that burst out of the ground, 6 triangles
    'spike': _mesh([(.05, 1, .03)] + [(round(.17 * math.cos(TAU * k / 6), 4), 0, round(.17 * math.sin(TAU * k / 6), 4)) for k in range(6)],
                   [(0, 1 + (k + 1) % 6, 1 + k) for k in range(6)]),
}

# ------------------------------------------------------------------ the schema
# key: (type, default, meaning). Types: num, int, bool, str, range, curve, colour, vec3, socket, one of a tuple, or a dict (a sub-object)
FADE = [[0, 0], [0.1, 1], [0.7, 1], [1, 0]]
EFFECT = {
    'fx_version': ('int', 1, 'this format'),
    'name': ('str', None, 'the effect\'s own name (required)'),
    'about': ('str', '', 'what it is, for people'),
    'family': (FAMILIES, None, 'what the effect is for (required): picks profiles/fx/effect-<family>.json, whose ranges the checks use'),
    'loop': (('once', 'until_stopped'), 'once', 'plays through, or runs until the player stops it'),
    'ambient': ('bool', False, 'scenery or idle dressing, which needs desync and detail_min; combat effects are not'),
    'duration_s': ('num', None, 'once: when the effect is over, everything gone (required)'),
    'prewarm_s': ('num', 0, 'the effect starts as if it had run this long (a torch that is already burning)'),
    'profiles': ('strs', [], 'more profiles/fx layers under the family\'s'),
    'stages': ('list', None, 'charge, cast, travel, hit...: see Stage. Default: one stage, "main"'),
    'movers': ('dict', {}, 'named moving anchors (a projectile, an orbiting mote): see Mover. Layers use the name as a socket'),
    'desync': ({'first_delay': ('range', 0, 'seconds before a layer first fires, drawn per layer and seed, so a row of torches never pulses in step'),
                'period': ('range', None, 'the default "every" of layers with an empty repeat')}, {}, 'for loops'),
    'shake': ('list', [], 'camera shakes: {"stage", "start_s", "strength_m", "duration_s", "hz"}'),
    'events': ('list', [], 'cues for the engine (sound, damage): {"name", "stage", "at_s"}'),
    'layers': ('list', None, 'the layers, drawn in this order (required)'),
    'textures': ('dict', {}, 'written by lp fx export: {id: {"file", "size", "class", "tiles"}}'),
    'meshes': ('dict', {}, 'written by lp fx export: the debris shapes used, {name: {"verts", "faces"}}'),
    'preview': ('dict', {}, 'how lp fx render shows it: {"target": [x, y, z], "target_2", "target_3", "swing": [t0, t1], "move": [vx, vy, vz], "figure": false or [x, y, z] to stand it aside, "times": [...], "stop_s", "camera": {"yaw", "pitch", "width_m", "look_at"}}'),
}
PREVIEW = {                                             # checked on its own, not written out: a preview says only what it changes
    'target': ('vec3', None, ''), 'target_2': ('vec3', None, ''), 'target_3': ('vec3', None, ''), 'swing': ('vec2', None, ''), 'move': ('vec3', None, ''), 'figure': ('aside', None, ''),
    'times': ('nums', None, ''), 'stop_s': ('num', None, ''),
    'camera': ({'yaw': ('num', None, ''), 'pitch': ('num', None, ''), 'width_m': ('num', None, ''), 'look_at': ('vec3', None, '')}, None, ''),
}
STAGE = {
    'name': ('str', None, 'the name layers use (required)'),
    'after': ('str', None, 'starts when this stage ends; "stop" = when the effect is stopped'),
    'start_s': ('num', 0, 'delay after that'),
    'duration_s': ('num', None, 'its length'),
    'mover': ('str', None, 'its length is this mover\'s travel, which it starts'),
}
MOVER = {
    'from': ('socket', None, 'path: where it leaves'), 'to': ('socket', None, 'path: where it goes (followed if it moves)'),
    'speed_ms': ('num', None, 'path: metres per second (the measured bolts 10-20)'), 'travel_s': ('num', None, 'path: or a fixed time'),
    'ease': ('num', 1, 'path: 1 steady, 2 gathering speed'), 'arc_m': ('num', 0, 'path: height of the lob'),
    'wobble': ({'r_m': ('num', 0.1, 'radius'), 'turns': ('num', 2, 'turns over the flight')}, None, 'path: corkscrew'),
    'orbit': ('socket', None, 'orbit: what it circles'), 'r_m': ('num', 0.5, 'orbit: radius'), 'rads': ('num', 3, 'orbit: rad/s'),
    'phase': ('num', 0, 'orbit: start angle'), 'h_m': ('num', 0, 'orbit: height over the socket'), 'rise_ms': ('num', 0, 'orbit: climb'),
    'start_s': ('num', 0, 'when it starts, if no stage names it'),
}
LAYER = {
    'id': ('str', None, 'a name for reports (default: kind or primitive and index)'),
    'kind': ('str', None, 'what it is made of: fills defaults and check ranges from profiles/fx/layer-<kind>.json'),
    'primitive': (PRIMITIVES, 'sprite', 'what is drawn'),
    'stage': ('str', None, 'the stage it belongs to (default: the first)'),
    'socket': ('socket', 'origin', 'where it is anchored: a socket, a mover or bone:<name>'),
    'offset_m': ('vec3', [0, 0, 0], 'moved from the socket'),
    'follow': ({'pos': ('bool', False, 'moves with the socket; false leaves it in the world (a trail)'),
                'rot': ('bool', False, 'turns with the socket too')}, {}, 'pos defaults to true for ring, tube, beam, sphere, disc and light'),
    'axis': ('vec3', [0, 1, 0], 'the layer\'s up: the ring\'s normal, the tube\'s axis, where "along" points'),
    'aim': ('socket', None, 'or: the axis points at this socket'),
    'start_s': ('num', 0, 'delay inside its stage'),
    'desync': ('bool', True, 'false: not delayed by the effect\'s desync'),
    'emit': ({'burst': ('int', None, 'instances at once'), 'stagger_s': ('num', 0, 'burst: seconds between them'),
              'rate': ('num', None, 'or: instances per second'), 'for_s': ('num', None, 'rate: for this long (default: the stage)'),
              'jitter': ('num', None, 'share of the spacing each birth is moved by (rate 1, burst 0)'),
              'from': ('str', None, 'the id of an earlier layer: born along ITS instances (fire streaming off thrown lumps)')}, {'burst': 1}, 'when instances are born'),
    'repeat': ({'every': ('range', None, 'seconds between windows; [a, b] varies'), 'count': ('int', 0, 'windows, 0 = as long as the stage')}, None, 'emit again and again'),
    'shape': ({'kind': (SHAPES, 'point', 'the spawn volume'), 'r': ('range', 0, 'radius [inner, outer]; one number = on that radius'),
               'h': ('range', 0, 'ring, spiral: height along the axis'), 'even': ('bool', False, 'evenly spaced, not random'),
               'steps': ('int', None, 'even, spiral: how many places (default: the window\'s count)'), 'phase': ('num', 0, 'ring, spiral: start angle'),
               'turns': ('num', 1, 'spiral'), 'arms': ('int', 1, 'spiral'), 'upper': ('bool', False, 'sphere: the upper half'),
               'jitter_m': ('num', 0, 'each point moved by up to this: a ring or spiral that is not ruled'),
               'to': ('socket', None, 'line: its other end'), 'size': ('vec3', None, 'box: metres')}, {}, 'where instances are born'),
    'life_s': ('life', 1.0, 'range of seconds, or "hold": as long as the stage'),
    'velocity': ({'out': ('range', 0, 'm/s away from the shape\'s centre or axis (negative: inward)'), 'along': ('range', 0, 'm/s along the axis'),
                  'cone_deg': ('num', 0, 'half-angle "along" spreads over'), 'swirl': ('range', 0, 'm/s round the axis, let go'),
                  'random': ('range', 0, 'm/s any way')}, {}, 'at birth'),
    'inherit': ('num', 0, 'share of the socket\'s own velocity'),
    'gravity_ms2': ('range', 0, 'up is positive: smoke and fire +0.5 to +2.5, debris -6, drips -9.8, sparks -12'),
    'drag': ({'k': ('range', 0, 'per second, positive (v\' = -k v)'), 'window': ('vec2', None, 'ages it acts between, seconds')}, None, 'slows it'),
    'forces': ('list', [], 'pushes in a window of the age: {"acc": [x, y, z] or "out": m/s2, "window": [s0, s1], "vary": true}; a flame licks sideways and back with two'),
    'floor': ({'y': ('num', 0, 'height'), 'bounce': ('num', 0.2, 'speed kept, upward'), 'friction': ('num', 0.4, 'speed lost, sideways'),
               'die': ('bool', False, 'ends on touching')}, None, 'ground contact (instances left in the world only)'),
    'orbit_rads': ('range', 0, 'carried round the axis, rad/s (auras about 3)'),
    'radius_curve': ('curve', 1, 'distance from the anchor over life: 1 to 0 gathers in'),
    'wander': ({'amp_m': ('num', 0.05, 'how far'), 'hz': ('num', 0.5, 'how often'),
                'shared': ('bool', False, 'the whole layer sways together, foot still: standing flames')}, None, 'drifts about (embers, flies)'),
    'home': ({'to': ('socket', None, 'where'), 'power': ('num', 2, 'over life, u^power')}, None, 'drawn to a socket by the end of its life'),
    'size_m': ('range', 0.3, 'metres (contract 11 says of what)'),
    'size_curve': ('curve', 1, 'times this over life'),
    'scale_s': ('vec2', [0, 0], '[in, out] seconds it grows from and shrinks to nothing, on top (what is held: a portal, a spike)'),
    'aspect': ('num', 1, 'sprite: height over width'),
    'stretch_s': ('num', 0, 'align velocity: length grows by speed times this'),
    'align': (ALIGNS, 'camera', 'sprite: faces the camera; or its height lies along its velocity or the axis; or flat on the ground'),
    'angle': ('range', None, 'start angle (default: any for camera and ground sprites and meshes, else 0)'),
    'spin_rads': ('range', 0, 'turning, rad/s (mesh: about a random axis; ring, tube, sphere: about the axis)'),
    'lean_deg': ('range', 0, 'mesh: tilted away from the shape\'s centre (a crown of spikes)'),
    'alpha': ('range', 1, 'strength'),
    'alpha_curve': ('curve', FADE, 'times this over life: born invisible, in by a tenth, out over the last third'),
    'fade_s': ('vec2', None, '[in, out] seconds, on top (hold: default [0.2, 0.5])'),
    'colour': ('colour', [1, 1, 1], '[r, g, b] or "#rrggbb", or keys over life [[u, colour], ...]'),
    'colour_2': ('colour', None, 'each instance somewhere between colour and this, drawn at birth'),
    'rim': ('colour', None, 'the colour of each sprite\'s feather, "colour" being its core: deeper and further along the hue. What keeps a dense layer coloured'),
    'colour_jitter': ('num', 0, 'each instance up to this much darker'),
    'intensity': ('num', 1, 'colour times this; over 1 burns toward white'),
    'pulse': ({'period_s': ('num', 1, 'seconds'), 'amount': ('num', 0.3, 'depth'), 'of': (('alpha', 'size', 'both'), 'alpha', 'what')}, None, 'breathes'),
    'flicker': ({'hz': ('num', 10, 'how fast'), 'amount': ('num', 0.15, 'depth')}, None, 'uneven light'),
    'texture': ('tex', 'auto', 'a sprite id (fx_textures.SPRITES), or null for a flat colour'),
    'textures': ('list', [], 'several sprite ids, one drawn for each instance (smoke, smoke_2, smoke_3), in place of texture'),
    'flipbook': ({'cols': ('int', 1, ''), 'rows': ('int', 1, ''), 'frames': ('int', None, 'default cols x rows'),
                  'fps': ('num', 10, '0: once over life'), 'random_start': ('bool', False, '')}, None, 'the texture is a sheet of frames'),
    'uv_scroll': ('vec2', [0, 0], 'images per second, (u, v)'),
    'uv_repeat': ('vec2', [1, 1], 'ring, tube, sphere: images round and up'),
    'uv_flip': ('bool', False, 'swaps v'),
    'blend': (BLENDS, 'add', 'light adds, matter is alpha, flashes are add_hot'),
    'order': ('int', 0, 'drawn after lower orders'),
    'detail_min': ('num', 0, 'left out when the player\'s detail (0..1) is lower; combat layers 0'),
    'ring': ({'inner': ('curve', 0.7, 'inner radius, share of the outer'), 'segments': ('int', 20, '')}, {}, 'a flat band'),
    'tube': ({'r_bottom': ('curve', 0.5, 'm'), 'r_top': ('curve', 0.5, 'm'), 'bottom': ('curve', 0, 'm'), 'top': ('curve', 1, 'm'),
              'segments': ('int', 14, '')}, {}, 'an open cone or cylinder; size_m is not used'),
    'beam': ({'to': ('socket', None, 'its far end'), 'points_per_m': ('num', 0, '0: straight'), 'jitter_m': ('num', 0, 'a bolt\'s crookedness'),
              'rejitter_s': ('num', 0.06, 'a new shape this often'), 'repeat_m': ('num', 0, 'image length, 0: stretched once')}, {}, 'a strip between two sockets'),
    'ribbon': ({'trail_s': ('num', 0.25, 'how long a trail'), 'points': ('int', 12, ''), 'to': ('socket', None, 'the blade\'s other end'),
                'width_curve': ('curve', None, 'head to tail; default 1 to 0, or 1 with "to" (a blade keeps its length)'), 'trail_alpha': ('curve', [[0, 1], [1, 0]], 'head to tail')}, {}, 'the path travelled'),
    'mesh': ({'shape': ('str', 'chunk', 'chunk, shard, leaf or spike (fx.MESHES)'), 'file': ('str', None, 'or a glTF beside the descriptor')}, {}, 'debris'),
}
AUTO_TEXTURE = {'sprite': 'glow', 'ribbon': 'trail', 'ring': 'strip', 'tube': 'strip', 'beam': 'band', 'sphere': None, 'disc': 'ring',
                'decal': 'glow', 'mesh': None, 'light': None}
PARTS = ('ribbon', 'beam', 'tube', 'mesh')              # a layer's own keys go on top of its kind's here; every other object replaces the kind's whole
FOLLOWS = ('ring', 'tube', 'beam', 'sphere', 'disc', 'light')


def schema_md():
    """every key as Markdown tables"""
    out = []
    def table(title, tab):
        out.extend(['## ' + title, '', '| Key | Type | Default | Meaning |', '|---|---|---|---|'])
        for k, (typ, d, why) in tab.items():
            t = typ if isinstance(typ, str) else 'object' if isinstance(typ, dict) else ' / '.join(typ)
            out.append('| %s | %s | %s | %s |' % (k, t, '' if d is None else json.dumps(d), why))
            if isinstance(typ, dict):
                for k2, (t2, d2, w2) in typ.items():
                    out.append('| &nbsp;&nbsp;%s.%s | %s | %s | %s |' % (k, k2, t2 if isinstance(t2, str) else ' / '.join(t2), '' if d2 is None else json.dumps(d2), w2))
        out.append('')
    table('Effect', EFFECT); table('Stage (in "stages")', STAGE); table('Mover (in "movers")', MOVER); table('Layer (in "layers")', LAYER)
    return '\n'.join(out)


# ------------------------------------------------------------------ validation
def _isnum(x): return isinstance(x, (int, float)) and not isinstance(x, bool) and -1e30 < x < 1e30      # false for nan, inf and the integers of 40 digits that JSON allows


def _iscol(v):
    if isinstance(v, str):
        try: return len(v) == 7 and v[0] == '#' and int(v[1:], 16) >= 0
        except ValueError: return False
    return isinstance(v, (list, tuple)) and len(v) == 3 and all(_isnum(x) and 0 <= x <= 8 for x in v)


def _iskeys(v, ok):
    return (isinstance(v, (list, tuple)) and len(v) > 0 and all(isinstance(k, (list, tuple)) and len(k) == 2 and _isnum(k[0]) and 0 <= k[0] <= 1 and ok(k[1]) for k in v)
            and all(a[0] <= b[0] for a, b in zip(v, v[1:])))


def _bad(typ, v):
    """None, or what the value should have been"""
    if isinstance(typ, tuple): return None if v in typ else 'one of %s' % ', '.join(typ)
    rng = lambda x: _isnum(x) or (isinstance(x, (list, tuple)) and len(x) == 2 and all(map(_isnum, x)))
    test, want = {
        'num': (_isnum, 'a number'), 'int': (lambda x: isinstance(x, int) and not isinstance(x, bool), 'a whole number'),
        'bool': (lambda x: isinstance(x, bool), 'true or false'), 'str': (lambda x: isinstance(x, str), 'text'),
        'socket': (lambda x: isinstance(x, str) and x != '', 'a socket name'), 'tex': (lambda x: isinstance(x, str), 'a sprite id or null'),
        'list': (lambda x: isinstance(x, list), 'a list'), 'strs': (lambda x: isinstance(x, list) and all(isinstance(v, str) for v in x), 'a list of names'),
        'nums': (lambda x: isinstance(x, list) and all(map(_isnum, x)), 'a list of numbers'), 'aside': (lambda x: isinstance(x, bool) or _bad('vec3', x) is None, 'false or [x, y, z]'), 'dict': (lambda x: isinstance(x, dict), 'an object'),
        'range': (rng, 'a number or [low, high]'), 'life': (lambda x: x == 'hold' or rng(x), 'seconds, [low, high] or "hold"'),
        'vec2': (lambda x: isinstance(x, (list, tuple)) and len(x) == 2 and all(map(_isnum, x)), '[a, b]'),
        'vec3': (lambda x: isinstance(x, (list, tuple)) and len(x) == 3 and all(map(_isnum, x)), '[x, y, z]'),
        'curve': (lambda x: _isnum(x) or _iskeys(x, _isnum), 'a number or keys [[u, value], ...] with u rising from 0 to 1'),
        'colour': (lambda x: _iscol(x) or _iskeys(x, _iscol), '[r, g, b], "#rrggbb" or keys [[u, colour], ...]'),
    }[typ]
    return None if test(v) else want


def _check(tab, d, where, err):
    if not isinstance(d, dict): err.append('%s: must be an object' % where); return
    for k, v in d.items():
        if k not in tab:
            near = difflib.get_close_matches(k, tab, 1)
            err.append('%s: unknown key %r%s' % (where, k, ' (did you mean %r?)' % near[0] if near else '')); continue
        typ = tab[k][0]
        if v is None: continue
        if isinstance(typ, dict): _check(typ, v, '%s.%s' % (where, k), err); continue
        want = _bad(typ, v)
        if want: err.append('%s.%s: %s is not %s' % (where, k, json.dumps(v)[:80], want))


def validate(effect):
    """every fault that would make the effect unplayable or silently not what was meant, as text; [] when sound.
    Style (is the life in its family's range?) is lp fx check's job, not this one's."""
    err = []
    _check(EFFECT, effect, 'effect', err)
    if not isinstance(effect, dict): return err
    for k in ('name', 'family', 'layers'):
        if not effect.get(k): err.append('effect: %r is required' % k)
    if effect.get('fx_version', 1) != FX_VERSION: err.append('effect: fx_version %r, this plugin reads %d' % (effect['fx_version'], FX_VERSION))
    if err: return err
    _check(PREVIEW, effect.get('preview') or {}, 'preview', err)
    cam = (effect.get('preview') or {}).get('camera')
    if isinstance(cam, dict) and _isnum(cam.get('width_m')) and cam['width_m'] <= 0: err.append('preview.camera.width_m: over 0')
    for n, m in (effect.get('movers') or {}).items(): _check(MOVER, m, 'movers.%s' % n, err)
    for i, s in enumerate(effect.get('stages') or []): _check(STAGE, s, 'stages[%d]' % i, err)
    if err: return err                                           # the rest reads these as what they should be
    loop = effect.get('loop', 'once') == 'until_stopped'
    if not loop and not (_isnum(effect.get('duration_s')) and effect['duration_s'] > 0): err.append('effect: "duration_s" is required (over 0) when loop is once')
    movers = effect.get('movers') or {}
    for n, m in movers.items():
        w = 'movers.%s' % n
        if n in SOCKETS: err.append('%s: the name is a socket\'s; choose another' % w)
        if m.get('orbit'): continue
        if not (m.get('from') and m.get('to')): err.append('%s: needs "from" and "to", or "orbit"' % w)
        if bool(m.get('speed_ms')) == bool(m.get('travel_s')): err.append('%s: needs one of "speed_ms" and "travel_s"' % w)
        elif not all(_isnum(m[k]) and m[k] > 0 for k in ('speed_ms', 'travel_s') if m.get(k)): err.append('%s: the speed or time must be over 0' % w)
    def sock(name, where):
        if not isinstance(name, str) or name in SOCKETS or name in movers or name.startswith('bone:') or (name.startswith('weapon_pt') and name[9:].isdigit()): return
        near = difflib.get_close_matches(name, list(SOCKETS) + list(movers), 1)
        err.append('%s: no socket or mover %r%s (sockets: %s, weapon_pt1..n, bone:<name>)' % (where, name, ', did you mean %r?' % near[0] if near else '', ', '.join(SOCKETS)))
    for n, m in movers.items():
        for k in ('from', 'to', 'orbit'):
            if m.get(k): sock(m[k], 'movers.%s.%s' % (n, k))
    def loops(n, seen=()):
        if n in seen: return True
        m = movers.get(n); return m is not None and any(loops(m[k], seen + (n,)) for k in ('from', 'to', 'orbit') if m.get(k))
    for n in movers:
        if loops(n): err.append('movers.%s: it depends on itself' % n)
    names, stages = [], effect.get('stages') or [{'name': 'main'}]
    for i, s in enumerate(stages):
        w = 'stages[%d]' % i
        if not s.get('name'): err.append('%s: needs a "name"' % w)
        if s.get('name') in names or s.get('name') == 'stop': err.append('%s: the name %r is taken' % (w, s['name']))
        if s.get('after') and s['after'] != 'stop' and s['after'] not in names: err.append('%s: "after" %r is not an earlier stage' % (w, s['after']))
        if s.get('after') == 'stop' and not loop: err.append('%s: "after": "stop" needs "loop": "until_stopped"' % w)
        if s.get('mover') and (s['mover'] not in movers or movers[s['mover']].get('orbit')): err.append('%s: mover %r is not a path in "movers"' % (w, s['mover']))
        if s.get('mover') and s.get('duration_s'): err.append('%s: "mover" sets its length; leave out "duration_s"' % w)
        names.append(s.get('name'))
    for key in ('shake', 'events'):
        for i, s in enumerate(effect.get(key) or []):
            if not isinstance(s, dict): err.append('%s[%d]: must be an object' % (key, i)); continue
            if s.get('stage') and (not isinstance(s['stage'], str) or s['stage'] not in names): err.append('%s[%d]: no stage %r' % (key, i, s['stage']))
            for k in (('strength_m', 'duration_s') if key == 'shake' else ('at_s',)):
                if not _isnum(s.get(k, 0)): err.append('%s[%d].%s: must be a number' % (key, i, k))
            if key == 'events' and not s.get('name'): err.append('events[%d]: needs a "name"' % i)
    ids = set()
    for i, l in enumerate(effect['layers']): _check(LAYER, l, 'layers[%d]%s' % (i, ' (%s)' % l['id'] if isinstance(l, dict) and l.get('id') else ''), err)
    if err: return err
    try: layers = resolve(effect, check=False)[0]['layers']
    except FxError as e: return e.errors
    ends = {}                                                    # stages an open rate may fill: those with a length, and an endless loop's
    for s in stages: ends[s.get('name')] = bool(s.get('duration_s') or s.get('mover') or (loop and s.get('after') != 'stop'))
    for i, l in enumerate(layers):
        w = 'layers[%d] (%s)' % (i, l['id'])
        if l['id'] in ids: err.append('%s: the id is used twice' % w)
        ids.add(l['id'])
        prim, em, sh = l['primitive'], l['emit'], l['shape']
        if l['stage'] not in names: err.append('%s: no stage %r (have: %s)' % (w, l['stage'], ', '.join(names)))
        for k in ('socket', 'aim'):
            if l[k]: sock(l[k], '%s.%s' % (w, k))
        if em['from'] is not None:
            if em['from'] not in ids or em['from'] == l['id']: err.append('%s.emit.from: %r is not an earlier layer\'s id' % (w, em['from']))
            if l['follow']['pos'] or sh['kind'] == 'line': err.append('%s.emit.from: such instances are left in the world (follow.pos false, no line)' % w)
        if any(not isinstance(x, str) for x in l['textures']): err.append('%s.textures: a list of sprite ids' % w)
        for a, b in (('shape', 'to'), ('beam', 'to'), ('ribbon', 'to'), ('home', 'to')):
            if l[a] and l[a].get(b): sock(l[a][b], '%s.%s.%s' % (w, a, b))
        if (em.get('burst') is None) == (em.get('rate') is None): err.append('%s.emit: needs one of "burst" and "rate"' % w); continue
        if em['burst'] is not None and em['burst'] < 1: err.append('%s.emit.burst: at least 1' % w)
        if em['rate'] is not None and not 0 < em['rate'] <= 5000: err.append('%s.emit.rate: over 0, at most 5000' % w)
        if em['for_s'] is not None and (em['burst'] is not None or em['for_s'] <= 0): err.append('%s.emit.for_s: over 0, and only with "rate"' % w)
        if l['repeat'] is not None:
            ev = l['repeat']['every']
            if ev is None or span(ev)[0] <= 0 or span(ev)[0] > span(ev)[1]: err.append('%s.repeat.every: needs seconds over 0 (or the effect\'s desync.period)' % w)
            if em['rate'] is not None and em['for_s'] is None: err.append('%s.repeat: a repeated "rate" needs "for_s"' % w)
        elif em['rate'] is not None and em['for_s'] is None and not ends.get(l['stage'], True):
            err.append('%s.emit: "rate" needs "for_s", or its stage %r a "duration_s"' % (w, l['stage']))
        if l['life_s'] != 'hold' and not 0 < span(l['life_s'])[0] <= span(l['life_s'])[1]: err.append('%s.life_s: over 0, low then high' % w)
        if l['life_s'] == 'hold' and em['rate'] is not None: err.append('%s: "life_s": "hold" with a rate never stops piling up; use a burst' % w)
        for k in ('size_m', 'alpha'):
            if span(l[k])[0] < 0: err.append('%s.%s: not below 0' % (w, k))
        if any(v < 0 for v in l['fade_s'] + l['scale_s']): err.append('%s: fade_s and scale_s: not below 0' % w)
        if l['drag'] and span(l['drag']['k'])[0] < 0: err.append('%s.drag.k: positive, per second (it slows the instance)' % w)
        if _len(l['axis']) < 1e-6: err.append('%s.axis: has no direction' % w)
        if len(l['forces']) > 8: err.append('%s.forces: at most 8' % w)
        for k, f in enumerate(l['forces']):
            if not isinstance(f, dict) or not set(f) <= {'acc', 'out', 'window', 'vary'} or ('acc' in f) == ('out' in f) or \
                    ('acc' in f and _bad('vec3', f['acc'])) or ('out' in f and not _isnum(f['out'])) or ('window' in f and _bad('vec2', f['window'])):
                err.append('%s.forces[%d]: {"acc": [x, y, z] or "out": number, "window": [s0, s1], "vary": bool}' % (w, k))
        if l['floor'] and l['follow']['pos']: err.append('%s.floor: only for instances left in the world (follow.pos false)' % w)
        if sh['kind'] == 'line' and not sh['to']: err.append('%s.shape: a line needs "to"' % w)
        if sh['kind'] == 'box' and not sh['size']: err.append('%s.shape: a box needs "size"' % w)
        if sh['steps'] is not None and sh['steps'] < 1: err.append('%s.shape.steps: at least 1' % w)
        if (sh['even'] or sh['kind'] == 'spiral') and not sh['steps'] and em['rate'] is not None and em['for_s'] is None:
            err.append('%s.shape: "%s" with an open-ended rate needs "steps"' % (w, 'spiral' if sh['kind'] == 'spiral' else 'even'))
        if span(sh['r'])[0] < 0: err.append('%s.shape.r: not below 0' % w)
        if prim == 'beam' and not l['beam']['to']: err.append('%s.beam: needs "to"' % w)
        if prim == 'beam' and l['beam']['rejitter_s'] <= 0: err.append('%s.beam.rejitter_s: over 0' % w)
        if prim == 'ribbon' and (l['ribbon']['points'] < 2 or l['ribbon']['trail_s'] <= 0): err.append('%s.ribbon: 2 or more points and a trail_s over 0' % w)
        if prim == 'mesh' and not l['mesh']['file'] and l['mesh']['shape'] not in MESHES: err.append('%s.mesh: no shape %r (%s)' % (w, l['mesh']['shape'], ', '.join(MESHES)))
        for p in ('ring', 'tube'):
            if prim == p and l[p]['segments'] < 3: err.append('%s.%s.segments: at least 3' % (w, p))
        if l['flipbook'] and l['flipbook']['frames'] > l['flipbook']['cols'] * l['flipbook']['rows']: err.append('%s.flipbook: more frames than cols x rows' % w)
        if l['pulse'] and l['pulse']['period_s'] <= 0: err.append('%s.pulse.period_s: over 0' % w)
    return err


# ------------------------------------------------------------------ resolving: profiles and defaults written out
def load(path):
    try:
        with open(path, encoding='utf-8') as fh: return json.load(fh)
    except OSError: raise FxError('effect not found: %s' % path)
    except ValueError as e: raise FxError('%s is not valid JSON: %s' % (path, e))


def _fill(tab, d):
    out = {}
    for k, (typ, dflt, _) in tab.items():
        v = d.get(k, dflt)
        if v is None and typ != 'tex': v = dflt                 # null = the default; only a texture can be null on purpose
        if isinstance(typ, dict) and v is not None: v = _fill(typ, v)
        elif isinstance(v, (list, dict)): v = json.loads(json.dumps(v))
        out[k] = v
    return out


def _hex(c): return [int(c[k:k + 2], 16) / 255.0 for k in (1, 3, 5)] if isinstance(c, str) else [float(x) for x in c]


def _colour(c): return [[k[0], _hex(k[1])] for k in c] if isinstance(c, (list, tuple)) and isinstance(c[0], (list, tuple)) else _hex(c)


def profile(names):
    """(defaults, ranges, layer names) of a list of fx profiles, their extends first"""
    sets, ranges, used, rules = {}, {}, [], []
    try: L = contract.layers(names)
    except contract.ContractError as e: raise FxError(str(e))
    for n, p in L:
        sets.update(p.get('set') or {}); used.append(n); rules += p.get('rules') or []
        for k, v in (p.get('ranges') or {}).items(): ranges[k] = v
    return sets, ranges, used, rules


def resolve(effect, check=True):
    """(the effect with every profile and default written out, {'effect': {ranges, layers, rules}, 'layers': [the same per layer]})"""
    if check:
        errs = validate(effect)
        if errs: raise FxError(errs)
    E = _fill(EFFECT, effect); info = {'layers': []}
    _, r, used, rules = profile(['fx/effect-' + effect['family']] + list(effect.get('profiles') or []))
    info['effect'] = dict(ranges=r, layers=used, rules=rules)
    E['stages'] = [_fill(STAGE, s) for s in (effect.get('stages') or [{'name': 'main'}])]
    E['movers'] = {n: _fill(MOVER, m) for n, m in (effect.get('movers') or {}).items()}
    out = []
    for i, l in enumerate(effect['layers']):
        base, r, used, rules = profile(['fx/layer-' + l['kind']]) if l.get('kind') else ({}, {}, [], [])
        base = {k: v for k, v in base.items() if not (k == 'textures' and l.get('texture') and 'textures' not in l)}
        l = {**base, **{k: {**base[k], **v} if k in PARTS and isinstance(base.get(k), dict) and isinstance(v, dict) else v for k, v in l.items()}}; prim = l.get('primitive', 'sprite')
        f = _fill(LAYER, l)
        f['id'] = f['id'] or '%s_%d' % (l.get('kind') or prim, i)
        f['stage'] = f['stage'] or E['stages'][0]['name']
        if 'pos' not in (l.get('follow') or {}): f['follow']['pos'] = prim in FOLLOWS or (prim == 'ribbon' and f['life_s'] == 'hold')
        em = f['emit']
        if em['jitter'] is None: em['jitter'] = 1 if em['rate'] is not None else 0
        if f['repeat'] and f['repeat']['every'] is None: f['repeat']['every'] = E['desync'].get('period')
        if f['texture'] == 'auto': f['texture'] = AUTO_TEXTURE.get(prim)
        if f['angle'] is None: f['angle'] = [0, TAU] if (prim == 'sprite' and f['align'] in ('camera', 'ground')) or prim == 'mesh' else 0
        if f['fade_s'] is None: f['fade_s'] = [0.2, 0.5] if f['life_s'] == 'hold' and prim != 'ribbon' else [0, 0]
        if f['flipbook'] and f['flipbook']['frames'] is None: f['flipbook']['frames'] = f['flipbook']['cols'] * f['flipbook']['rows']
        for k in ('colour', 'colour_2', 'rim'):
            if f[k] is not None and not _bad('colour', f[k]): f[k] = _colour(f[k])
        if f['textures']: f['texture'] = f['textures'][0]
        if f['ribbon']['width_curve'] is None: f['ribbon']['width_curve'] = 1 if f['ribbon']['to'] else [[0, 1], [1, 0]]
        out.append(f); info['layers'].append(dict(ranges=r, layers=used, rules=rules))
    E['layers'] = out
    return E, info


# ------------------------------------------------------------------ sockets
class StandRig:
    """the default sockets: a figure 1.8 m tall at the origin, facing +Z, with a target in front. swing = (t0, t1) sweeps the
    weapon from behind its right shoulder across to the left; move = a velocity for the whole figure (running dust)"""
    AT = {'origin': (0, 0, 0), 'ground': (0, 0, 0), 'chest': (0, 1.25, 0.12), 'front': (0, 1.1, 0.45), 'head': (0, 1.66, 0.02), 'eye_l': (0.035, 1.68, 0.12),
          'eye_r': (-0.035, 1.68, 0.12), 'hand_l': (0.38, 0.98, 0.32), 'hand_r': (-0.38, 0.98, 0.32), 'foot_l': (0.12, 0.03, 0.05), 'foot_r': (-0.12, 0.03, 0.05),
          'light': (0, 1.5, 0)}
    REACH = 0.95

    def __init__(self, target=(0, 1.1, 5), swing=None, move=(0, 0, 0), target_2=None, target_3=None):
        self.target = tuple(map(float, target)); x, y, z = self.target                     # two more stand beside and behind the first
        self.more = {'target_2': tuple(map(float, target_2 or (x + 2.4, y, z + .8))), 'target_3': tuple(map(float, target_3 or (x - .4, y, z + 2.8)))}; self.swing = swing; self.move = tuple(move)

    def __call__(self, name, t):
        t = max(0.0, t)
        if name == 'target': return self.target, QID
        if name == 'target_ground': return (self.target[0], 0.0, self.target[2]), QID
        if name in self.more: return self.more[name], QID
        if name[:8] in self.more: p = self.more[name[:8]]; return (p[0], 0.0, p[2]), QID
        off = _mul(self.move, t)
        if name.startswith('weapon') or (name == 'hand_r' and self.swing):
            if self.swing:
                a, b = self.swing; s = max(0.0, min(1.0, (t - a) / max(1e-6, b - a))); s = s * s * (3 - 2 * s)
                yaw, pit = math.radians(-120 + 190 * s), math.radians(45 - 65 * s)
                d = (math.sin(yaw) * math.cos(pit), math.sin(pit), math.cos(yaw) * math.cos(pit)); hand = _add((-0.12, 1.3, 0.0), _mul(d, 0.5))
            else: hand = self.AT['hand_r']; d = _norm((-0.15, 0.55, 0.8))
            k = 0.08 if name == 'weapon_base' else 1.0 if name == 'weapon_tip' else 0.0 if name == 'hand_r' else 0.08 + 0.92 * (int(name[9:]) - 1) / 7.0
            return _add(off, _add(hand, _mul(d, k * self.REACH))), look_q(d)
        if name not in self.AT: raise FxError('the stand-in figure has no socket %r' % name)
        return _add(off, self.AT[name]), QID


def rig_for(effect, target=None):
    pv = effect.get('preview') or {}
    return StandRig(target or pv.get('target') or (0, 1.1, 5), pv.get('swing'), pv.get('move') or (0, 0, 0), pv.get('target_2'), pv.get('target_3'))


# ------------------------------------------------------------------ the simulation
class _Layer:
    """one layer's timing and its instances' fixed draws (contract 3, 6, 7, 8), kept so that a frame costs little"""
    def __init__(self, sim, i, d):
        self.sim, self.i, self.d = sim, i, d; self.cache = {}; self.kin = {}
        self.up = next((l for l in sim.layers if l.d['id'] == d['emit']['from']), None) if d['emit']['from'] else None
        st = sim.stages[d['stage']]; em = d['emit']
        self.stage_end = st[1]; self.start = st[0] + d['start_s']; self.on = math.isfinite(st[0]) and sim.detail >= d['detail_min']
        if sim.loop and d['desync'] and sim.e['desync'].get('first_delay'): self.start += pick(sim.e['desync']['first_delay'], rnd(sim.seed, i, 0, CH.DELAY))
        self.hold = d['life_s'] == 'hold'; self.lmax = INF if self.hold else span(d['life_s'])[1]
        self.cut = INF                                       # nothing is born at or after this
        if em['burst'] is not None: self.N = em['burst']; self.gap = em['stagger_s']
        else:
            T = em['for_s']
            if T is None: T = max(0.0, self.stage_end - self.start); self.cut = self.stage_end
            self.N = INF if T == INF else int(math.ceil(em['rate'] * T - 1e-6)); self.gap = 1.0 / em['rate']
        self.jit = em['jitter']; rp = d['repeat']
        self.P = self.W = 0.0; self.count = 1
        if rp:
            a, b = span(rp['every']); self.P, self.W = (a + b) / 2, (b - a) / 2; self.count = rp['count'] or INF; self.cut = min(self.cut, self.stage_end)
        if st[2] != 'stop' and sim.stop < INF: self.cut = min(self.cut, sim.stop)
        self.tail = d['ribbon']['trail_s'] if d['primitive'] == 'ribbon' else 0.0
        cuts = {0.0}
        for w in [f.get('window') for f in d['forces']] + [d['drag'] and d['drag']['window']]:
            if w: cuts |= {max(0.0, float(x)) for x in w}
        self.cuts = sorted(cuts)

    def window(self, c):
        return self.start + c * self.P + ((rnd(self.sim.seed, self.i, c, CH.REPEAT) - 0.5) * self.W if c and self.W else 0.0)

    def born(self, c, j):
        """(instance index, birth)"""
        n = j if self.N == INF else c * self.N + j
        return n, self.window(c) + (j + (self.jit * rnd(self.sim.seed, self.i, n, CH.BIRTH) if self.jit and self.gap else 0.0)) * self.gap

    def alive(self, t):
        """[(n, j, birth)] alive at t, oldest first within a window"""
        if not self.on or t < self.start or self.N == 0: return []
        L = self.lmax + self.tail; out = []
        width = 0.0 if self.N == INF else self.N * self.gap
        c1 = 0 if self.P == 0 else int(min(self.count - 1, math.floor((t - self.start + self.W) / self.P) + 1))
        c0 = 0 if self.P == 0 or L == INF else max(0, int(math.floor((t - self.start - L - width - self.W) / self.P)))
        for c in range(c0, c1 + 1):
            w = self.window(c)
            if w > t or (self.P and w >= min(self.stage_end, self.cut)): continue
            j0, j1 = 0, self.N - 1
            if self.gap > 0:
                if L < INF: j0 = max(0, int(math.floor((t - w - L) / self.gap)) - 1)
                j1 = min(j1, int(math.floor((t - w) / self.gap)) + 1)
            for j in range(j0, int(j1) + 1):
                n, b = self.born(c, j)
                if b <= t and b < self.cut and t < self.death(n, b) + self.tail and (not self.up or self.parent(n, b)): out.append((n, j, b))
        return out

    def parent(self, n, b):
        """contract 3, emit.from: (position, velocity) of the instance it is born on, or None"""
        got = self.kin.get(n, 0)
        if got != 0: return got
        if len(self.kin) > 20000: self.kin.clear()
        P, near = self.up, []
        for m, j, pb in P.alive(b):
            if b < P.death(m, pb): near.append((m, j, pb))
        got = None
        if near:
            m, j, pb = near[int(len(near) * rnd(self.sim.seed, self.i, n, CH.PARENT))]; pos, vel, _, dead, _ = P.place(P.record(m, j, pb), pb, b)
            got = None if dead else (pos, vel)
        self.kin[n] = got
        return got

    def life(self, n):
        return pick(self.d['life_s'], rnd(self.sim.seed, self.i, n, CH.LIFE))

    def death(self, n, b):
        return self.stage_end + self.d['fade_s'][1] if self.hold else b + self.life(n)

    def last(self):
        """when the layer's last instance is gone (its latest possible time; endless loops: infinite)"""
        if not self.on or self.start >= self.cut: return 0.0
        if self.hold: return self.stage_end + self.d['fade_s'][1] + self.tail
        if self.P:
            end = min(self.stage_end, self.cut, self.start + (self.count - 1) * self.P + self.W / 2)
            if self.count == INF and end == INF: return INF
        else: end = self.start
        return min(self.cut, end + (0.0 if self.N == 0 else INF if self.N == INF else (self.N - 1 + self.jit) * self.gap)) + self.lmax + self.tail

    # ---- an instance's fixed values
    def record(self, n, j, b):
        r = self.cache.get(n)
        if r: return r
        if len(self.cache) > 20000: self.cache.clear()
        d, S = self.d, self.sim; R = lambda ch: rnd(S.seed, self.i, n, ch)
        sock, q = S.socket(d['socket'], b) if not self.up else (self.parent(n, b)[0], QID)
        rot = q if d['follow']['rot'] else QID
        if d['aim']: axis = _norm(_sub(S.socket(d['aim'], b)[0], sock))
        else: axis = _norm(qrot(rot, d['axis']))
        E = basis(axis); W = lambda p: _add(_add(_mul(E[0], p[0]), _mul(E[1], p[1])), _mul(E[2], p[2]))
        sh = d['shape']; k = sh['kind']; r0, r1 = span(sh['r']); h0, h1 = span(sh['h']); K = sh['steps'] or (self.N if self.N != INF else 1)
        s_line = 0.0; world = None
        if k in ('ring', 'disc', 'cylinder'):
            f = sh['phase'] + TAU * (j / float(K) if sh['even'] else R(CH.A)); o = (math.cos(f), 0.0, math.sin(f))
            rad = math.sqrt(r0 * r0 + (r1 * r1 - r0 * r0) * R(CH.B)); p = (o[0] * rad, h0 + (h1 - h0) * R(CH.C), o[2] * rad)
        elif k == 'spiral':
            s = (j / float(K)) % 1.0; f = sh['phase'] + TAU * (sh['turns'] * s + (j % sh['arms']) / float(sh['arms'])); o = (math.cos(f), 0.0, math.sin(f))
            rad = r0 + (r1 - r0) * s; p = (o[0] * rad, h0 + (h1 - h0) * s, o[2] * rad)
        elif k == 'sphere':
            o = ball(R(CH.A), R(CH.B))
            if sh['upper']: o = (o[0], abs(o[1]), o[2])
            p = _mul(o, (r0 ** 3 + (r1 ** 3 - r0 ** 3) * R(CH.C)) ** (1 / 3.0))
        elif k == 'line':
            s_line = (j + 0.5) / K % 1.0 if sh['even'] else R(CH.A); o = ball(R(CH.B), R(CH.C)); p = _mul(o, r1 * R(CH.D) ** (1 / 3.0))
        elif k == 'box':
            o = ball(R(CH.D), R(CH.E)); p = (0.0, 0.0, 0.0); world = tuple((R(c) - 0.5) * x for c, x in zip((CH.A, CH.B, CH.C), sh['size']))
        else: o = ball(R(CH.A), R(CH.B)); p = (0.0, 0.0, 0.0)
        if sh['jitter_m']: p = _add(p, _mul(ball(R(CH.JIT), R(CH.JIT + 1)), sh['jitter_m'] * R(CH.JIT + 2) ** (1 / 3.0)))
        v = d['velocity']; g = math.radians(v['cone_deg'])
        if g > 0:
            cq = 1 - R(CH.H) * (1 - math.cos(g)); sq = math.sqrt(max(0.0, 1 - cq * cq)); f = TAU * R(CH.I); cone = (sq * math.cos(f), cq, sq * math.sin(f))
        else: cone = (0.0, 1.0, 0.0)
        hl = math.hypot(o[0], o[2]); tan = (-o[2] / hl, 0.0, o[0] / hl) if hl > 1e-9 else (0.0, 0.0, 0.0)
        v0 = _add(_mul(o, pick(v['out'], R(CH.OUT))), _add(_mul(cone, pick(v['along'], R(CH.ALONG))), _mul(tan, pick(v['swirl'], R(CH.SWIRL)))))
        if v['random'] != 0: v0 = _add(v0, _mul(ball(R(CH.F), R(CH.G)), pick(v['random'], R(CH.RANDOM))))
        v0 = W(v0)
        if d['inherit'] and self.up: v0 = _add(v0, _mul(self.parent(n, b)[1], d['inherit']))
        elif d['inherit']: v0 = _add(v0, _mul(_sub(sock, S.socket(d['socket'], b - 1 / 120.0)[0]), 120.0 * d['inherit']))
        out = W(o); p0 = _add(qrot(rot, d['offset_m']), world or W(p))
        acc = [(0.0, INF, (0.0, pick(d['gravity_ms2'], R(CH.GRAVITY)), 0.0))]
        for fi, f in enumerate(d['forces']):
            m = 2 * R(CH.FORCE + fi) - 1 if f.get('vary') else 1.0; w = f.get('window') or (0.0, INF)
            acc.append((w[0], w[1], _mul(f['acc'], m) if 'acc' in f else _mul(out, f['out'] * m)))
        dr = d['drag']; w = (dr and dr['window']) or (0.0, INF); drag = (w[0], w[1], pick(dr['k'], R(CH.DRAG)) if dr else 0.0)
        anchor = _lerp(sock, S.socket(sh['to'], b)[0], s_line) if k == 'line' else sock
        r = dict(p0=p0, v0=v0, acc=acc, drag=drag, axis=axis, anchor=anchor, q=q, s=s_line, life=INF if self.hold else self.life(n),
                 size=pick(d['size_m'], R(CH.SIZE)), alpha=pick(d['alpha'], R(CH.ALPHA)), angle=pick(d['angle'], R(CH.ANGLE)), spin=pick(d['spin_rads'], R(CH.SPIN)),
                 orbit=pick(d['orbit_rads'], R(CH.ORBIT)), tint=d['intensity'] * (1 - d['colour_jitter'] * R(CH.TINT)),
                 wander=[rnd(S.seed, self.i, 0 if d['wander']['shared'] else n, CH.WANDER + a) for a in range(3)] if d['wander'] else None, hue=R(CH.HUE) if d['colour_2'] else 0.0,
                 tex=d['textures'][int(len(d['textures']) * R(CH.TEX))] if d['textures'] else d['texture'])
        if d['primitive'] == 'mesh' and d['lean_deg'] != 0:
            side = _sub(out, _mul(axis, _dot(out, axis))); a = math.radians(pick(d['lean_deg'], R(CH.LEAN)))
            r['lean'] = _norm(_add(_mul(axis, math.cos(a)), _mul(_norm(side, (0.0, 0.0, 0.0)), math.sin(a))))
        if d['primitive'] == 'mesh': r['spin_axis'] = ball(R(CH.SPIN_A), R(CH.SPIN_B))
        if d['flipbook']: r['frame'] = int(d['flipbook']['frames'] * R(CH.FRAME)) if d['flipbook']['random_start'] else 0
        self.cache[n] = r
        return r

    def fly(self, r, age):
        """contract 9: (offset from the anchor, velocity, age at which it came to rest or None, dead)"""
        p, v = r['p0'], r['v0']; k0, k1, k = r['drag']; fl = self.d['floor']; hits = 0
        y0 = fl['y'] - r['anchor'][1] if fl else 0.0
        if fl and p[1] < y0: p = (p[0], y0, p[2])
        for ci, a in enumerate(self.cuts):
            if a >= age: break
            b = min(age, self.cuts[ci + 1]) if ci + 1 < len(self.cuts) else age
            A = (0.0, 0.0, 0.0)
            for w0, w1, f in r['acc']:
                if w0 <= a < w1: A = _add(A, f)
            kk = k if k0 <= a < k1 else 0.0; left = b - a
            while True:
                q, u = _step(p, v, A, kk, left)
                if not fl or q[1] >= y0: p, v = q, u; break
                lo, hi = 0.0, left
                if v[1] > 0 and A[1] < 0: lo = min(left, -v[1] / A[1] if kk <= 1e-9 else math.log(1 - v[1] * kk / A[1]) / kk)
                for _ in range(24):
                    m = 0.5 * (lo + hi)
                    if _step(p, v, A, kk, m)[0][1] < y0: hi = m
                    else: lo = m
                q, u = _step(p, v, A, kk, hi); q = (q[0], y0, q[2]); hits += 1
                if fl['die']: return q, u, None, True
                p = q; v = (u[0] * (1 - fl['friction']), -u[1] * fl['bounce'], u[2] * (1 - fl['friction'])); left -= hi
                if v[1] < 0.25 or hits >= 8: return p, (0.0, 0.0, 0.0), b - left, False
        return p, v, None, False

    def place(self, r, b, t):
        """contract 10 at time t: (position, velocity, rest age, dead, axis now)"""
        d, S = self.d, self.sim; age = max(0.0, t - b); u = 0.5 if self.hold else min(1.0, age / r['life'])
        p, v, rest, dead = self.fly(r, age)
        rc = curve(d['radius_curve'], u)
        if rc != 1: p = _mul(p, rc)
        axis = r['axis']
        if r['orbit']:
            a = r['orbit'] * age; p = turn(p, axis, a); v = _add(turn(v, axis, a), _mul(_cross(axis, p), r['orbit']))
        if r['wander']:
            w = d['wander']
            if w['shared']: p = _add(p, tuple(w['amp_m'] * u * math.sin(TAU * (w['hz'] * t + g)) if a != 1 else 0.0 for a, g in enumerate(r['wander'])))
            else: p = _add(p, tuple(w['amp_m'] * (math.sin(TAU * (w['hz'] * age + g)) - math.sin(TAU * g)) for g in r['wander']))
        anchor = r['anchor']
        if d['follow']['pos']:
            anchor, q = S.socket(d['socket'], t)
            if d['shape']['kind'] == 'line': anchor = _lerp(anchor, S.socket(d['shape']['to'], t)[0], r['s'])
            if d['follow']['rot']:
                if d['aim']: axis = _norm(_sub(S.socket(d['aim'], t)[0], anchor))
                else:
                    dq = qmul(q, qconj(r['q'])); p, v, axis = qrot(dq, p), qrot(dq, v), qrot(dq, axis)
        pos = _add(anchor, p)
        if d['home']: pos = _lerp(pos, S.socket(d['home']['to'], t)[0], u ** d['home']['power'])
        return pos, v, rest, dead, axis

    def item(self, n, j, b, t):
        d, S = self.d, self.sim; r = self.record(n, j, b); prim = d['primitive']; age = t - b
        end = self.death(n, b); th = min(t, end); head = th - b
        pos, vel, rest, dead, axis = self.place(r, b, th)
        if dead: return None
        u = 0.5 if self.hold else min(1.0, head / r['life'])
        al = r['alpha'] * curve(d['alpha_curve'], u); fi, fo = d['fade_s']
        if fi: al *= min(1.0, head / fi)
        if fo: al *= max(0.0, min(1.0, (end - th) / fo))
        size = r['size'] * curve(d['size_curve'], u); gi, go = d['scale_s']
        if gi: size *= min(1.0, head / gi)
        if go: size *= max(0.0, min(1.0, (end - th) / go))
        if d['pulse']:
            m = 1 - d['pulse']['amount'] * (0.5 - 0.5 * math.cos(TAU * head / d['pulse']['period_s']))
            if d['pulse']['of'] != 'size': al *= m
            if d['pulse']['of'] != 'alpha': size *= m
        if d['flicker']:
            x = max(0.0, t) * d['flicker']['hz']; k = int(x); f = x - k
            al *= 1 - d['flicker']['amount'] * (rnd(S.seed, self.i, k, CH.FLICKER) * (1 - f) + rnd(S.seed, self.i, k + 1, CH.FLICKER) * f)
        col = curve(d['colour'], u)
        if d['colour_2']: col = [a + (c - a) * r['hue'] for a, c in zip(col, curve(d['colour_2'], u))]
        ang = r['angle'] + r['spin'] * (head if rest is None else min(head, rest))
        it = {'layer': self.i, 'id': d['id'], 'primitive': prim, 'n': n, 'age': age, 'u': u, 'pos': pos, 'size': size, 'angle': ang,
              'colour': tuple(c * r['tint'] for c in col), 'alpha': max(0.0, min(1.0, al)), 'blend': d['blend'], 'texture': r['tex'],
              'order': d['order'], 'axis': axis, 'velocity': vel}
        if d['rim']: it['rim'] = tuple(c * r['tint'] for c in curve(d['rim'], u))
        if d['uv_scroll'][0] or d['uv_scroll'][1]: it['uv_offset'] = (d['uv_scroll'][0] * age, d['uv_scroll'][1] * age)
        if d['flipbook']:
            fb = d['flipbook']; it['frame'] = (int(u * fb['frames']) if not fb['fps'] else int(age * fb['fps']) + r['frame']) % fb['frames']; it['sheet'] = (fb['cols'], fb['rows'])
        if prim == 'sprite':
            h = size * d['aspect'] + (_len(vel) * d['stretch_s'] if d['align'] == 'velocity' else 0.0)
            it.update(height=h, align=d['align'])
        elif prim == 'ring': it.update(r_out=size / 2, r_in=size / 2 * curve(d['ring']['inner'], u), segments=d['ring']['segments'])
        elif prim == 'tube':
            tb = d['tube']; it.update({k: curve(tb[k], u) for k in ('r_bottom', 'r_top', 'bottom', 'top')}, segments=tb['segments'])
        elif prim == 'mesh': it.update(shape=d['mesh']['shape'], file=d['mesh']['file'], spin_axis=r['spin_axis'] if d['spin_rads'] != 0 else (0.0, 1.0, 0.0), axis=axis if 'lean' not in r or d['follow']['rot'] else r['lean'])
        elif prim == 'beam': it.update(points=self.bolt(r, n, pos, b, t, age), repeat_m=d['beam']['repeat_m'])
        elif prim == 'ribbon': it.update(self.trail(r, b, t, th))
        if prim in ('ring', 'tube', 'sphere'): it.update(uv_repeat=d['uv_repeat'], uv_flip=d['uv_flip'])
        return it

    def bolt(self, r, n, p, b, t, age):
        """contract 14"""
        d, S = self.d['beam'], self.sim; q = S.socket(d['to'], t if self.d['follow']['pos'] else b)[0]
        m = max(2, 1 + int(math.floor(_len(_sub(q, p)) * d['points_per_m'] + 0.5))); sd = S.seed ^ mix(int(age / d['rejitter_s']) + 1); out = []
        for k in range(m):
            x = _lerp(p, q, k / float(m - 1))
            if 0 < k < m - 1 and d['jitter_m']:
                R = lambda ch: rnd(sd, self.i, n * 256 + k, ch)
                x = _add(x, _mul(ball(R(CH.A), R(CH.B)), d['jitter_m'] * R(CH.C)))
            out.append(x)
        return out

    def trail(self, r, b, t, th):
        """contract 13"""
        d, S = self.d['ribbon'], self.sim; t0 = max(b, t - d['trail_s']); m = d['points']; pts, edge, share = [], [], []
        for k in range(m):
            x = th + (t0 - th) * k / float(m - 1); pts.append(self.place(r, b, x)[0]); share.append(min(1.0, (t - x) / d['trail_s']))
            if d['to']: edge.append(S.socket(d['to'], x)[0])
        out = {'points': pts, 'widths': [curve(d['width_curve'], s) for s in share], 'alphas': [curve(d['trail_alpha'], s) for s in share], 'shares': share}
        if edge: out['edge'] = edge
        return out


def _step(p, v, A, k, s):
    if k <= 1e-9:
        return (p[0] + v[0] * s + A[0] * s * s / 2, p[1] + v[1] * s + A[1] * s * s / 2, p[2] + v[2] * s + A[2] * s * s / 2), (v[0] + A[0] * s, v[1] + A[1] * s, v[2] + A[2] * s)
    e = math.exp(-k * s); g = (1 - e) / k; w = (A[0] / k, A[1] / k, A[2] / k)
    return tuple(p[i] + w[i] * s + (v[i] - w[i]) * g for i in range(3)), tuple(w[i] + (v[i] - w[i]) * e for i in range(3))


class Sim:
    """one playing of an effect. sockets: a function (name, t) -> (position, quaternion); default: a StandRig from the
    effect's "preview". stop_s: when a looping effect is told to stop. detail: 0..1, against each layer's detail_min"""
    def __init__(self, effect, seed=0, sockets=None, detail=1.0, stop_s=None, resolved=False):
        self.e = effect if resolved else resolve(effect)[0]
        self.seed = int(seed) & M32; self.detail = detail; self.loop = self.e['loop'] == 'until_stopped'
        self.stop = INF if stop_s is None or not self.loop else float(stop_s)
        self.rig = sockets or rig_for(self.e); self.memo = {}; self.mstart = {}; self.travel = {}
        self.stages = {}; T0 = -self.e['prewarm_s']
        for m in self.e['movers']: self.mstart[m] = T0 + self.e['movers'][m]['start_s']
        for s in self.e['stages']:                                   # {name: (start, end, 'stop' when it follows the stop)}
            aft = s['after']; release = aft == 'stop' or (aft in self.stages and self.stages[aft][2] == 'stop')
            a = (T0 if not aft else self.stop if aft == 'stop' else self.stages[aft][1]) + s['start_s']
            if s['mover']:
                self.mstart[s['mover']] = a if a < INF else 0.0; self.memo.clear(); self.travel.pop(s['mover'], None); e = a + self.travel_s(s['mover'])
            elif s['duration_s'] is not None: e = a + s['duration_s']
            else: e = a if release else INF if self.loop else max(a, T0 + self.e['duration_s'])
            if not release and self.stop < INF:
                if a >= self.stop: a = e = INF
                else: e = min(e, self.stop)
            self.stages[s['name']] = (a, e, 'stop' if release else '')
        self.layers = []
        for i, d in enumerate(self.e['layers']): self.layers.append(_Layer(self, i, d))       # a child layer finds its parent among the earlier ones

    def travel_s(self, name):
        if name not in self.travel:
            m = self.e['movers'][name]; t0 = self.mstart[name]
            self.travel[name] = m['travel_s'] or max(1e-3, _len(_sub(self.socket(m['to'], t0)[0], self.socket(m['from'], t0)[0])) / m['speed_ms'])
        return self.travel[name]

    def socket(self, name, t):
        """contract 4 and 5: (position, quaternion)"""
        key = (name, t); got = self.memo.get(key)
        if got: return got
        m = self.e['movers'].get(name)
        if not m: got = self.rig(name, t)
        elif m['orbit']:
            dt = max(0.0, t - self.mstart[name]); a = m['phase'] + m['rads'] * dt; c = self.socket(m['orbit'], t)[0]
            got = _add(c, (m['r_m'] * math.cos(a), m['h_m'] + m['rise_ms'] * dt, m['r_m'] * math.sin(a))), QID
        else:
            t0 = self.mstart[name]; s = max(0.0, min(1.0, (t - t0) / self.travel_s(name)))
            A = self.socket(m['from'], min(t, t0))[0]; B = self.socket(m['to'], t)[0]; D = _sub(B, A)
            p = _add(_lerp(A, B, s ** m['ease']), (0.0, m['arc_m'] * 4 * s * (1 - s), 0.0))
            if m['wobble']:
                e1, _, e2 = basis(_norm(D)); w = TAU * m['wobble']['turns'] * s; r = m['wobble']['r_m'] * math.sin(math.pi * s)
                p = _add(p, _add(_mul(e1, r * math.cos(w)), _mul(e2, r * math.sin(w))))
            got = p, look_q(D)
        if len(self.memo) > 50000: self.memo.clear()
        self.memo[key] = got
        return got

    def state(self, t):
        """every live instance at t as a draw item (contract 11-14), in draw order. Items carry pos, size, colour, alpha, blend, texture,
        angle, axis and their primitive's own fields"""
        out = []
        for l in sorted(self.layers, key=lambda l: (l.d['order'], l.i)):
            for n, j, b in l.alive(t):
                it = l.item(n, j, b, t)
                if it: out.append(it)
        return out

    def live(self, t):
        """live instances per layer id at t (floor "die" is not followed here: it needs the flight)"""
        return {l.d['id']: len(l.alive(t)) for l in self.layers}

    def total(self):
        """instances each layer makes in all (None: endless)"""
        out = {}
        for l in self.layers:
            if not l.on: out[l.d['id']] = 0
            elif l.N == INF or (l.P and l.count == INF and min(l.stage_end, l.cut) == INF): out[l.d['id']] = None
            else:
                c, k = 0, 0
                while c < l.count and (not l.P or l.window(c) < min(l.stage_end, l.cut)):
                    k += l.N if l.cut == INF else sum(1 for j in range(int(l.N)) if l.born(c, j)[1] < l.cut); c += 1
                out[l.d['id']] = k
        return out

    def end(self): return max([l.last() for l in self.layers] or [0.0])

    def cues(self):
        """camera shakes and events with their absolute times"""
        at = lambda s, k: self.stages[s.get('stage') or self.e['stages'][0]['name']][0] + s.get(k, 0)
        return sorted([dict(s, type='shake', t=at(s, 'start_s')) for s in self.e['shake']] + [dict(s, type='event', t=at(s, 'at_s')) for s in self.e['events']], key=lambda c: c['t'])


def sprites(layer):
    """the sprite ids a resolved layer draws"""
    return [] if layer['primitive'] in ('mesh', 'light') else [t for t in (layer['textures'] or [layer['texture']]) if t]


def state(effect, t, seed=0, **kw): return Sim(effect, seed, **kw).state(t)

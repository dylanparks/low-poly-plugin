"""What other files add to scenery, structures and objects: shapes, pictures, checks and finishing steps. Standard library only.

WHY. Several sections share one core (scenery.py). A new wall, cushion, brick picture or snap check goes into a file of its own that names itself here;
the core is not touched. Files are found by name in this folder, so a new one needs no list to be edited:
  *_shapes.py, *_fields.py  shape(), field()   loaded with scenery.py
  materials.py, mat_*.py, *_motifs.py    motif()     loaded when a material is first looked up
  *_checks.py               check()     loaded by lp scn check
  *_hooks.py                after()     loaded when a species has an "after"
A file that fails to load is left out and named in BROKEN, and in every message that then misses something, so one unfinished file never stops the rest.
A name taken twice by different files is an error in the second file.

SPACE, everywhere: metres, +Y up, right-handed, triangles counter-clockwise seen from outside. A piece is built round its own pivot; "at" and "rot_deg"
place it in the base (or the part) afterwards, and the core does that. Picture coordinates: u right, v DOWN, 0 to 1, repeating.

1 SHAPES
  @shape('panel', 'an upright slab', {'size_m': ('vec3', [2, 3, 0.2], 'length, height, thickness'), 'rim': ('material', None, 'its edges')},
         role='wall', faults=None, sockets=None)
  def _panel(k, R, job): ... return mesh          (or (mesh, scenery.Line): pieces and sockets can then sit "on" it as on a tube)
  keys     {key: (type, default, meaning)} as in scenery.SHAPES. Types: num int bool str vec2 vec3 nums strs list dict range curve, a tuple of words, and
           material ("name" or "name/band"), node (a name in "nodes"), piece (the id of an EARLIER piece of the same base or part). The last three are checked.
           Every piece also has the keys of scenery.ANY (id, material, node, role, thick_m, rests_on, at, rot_deg, seed, uv ...): don't repeat them
  k        the piece's settings, every default filled in
  R        R(lo=0, hi=1): the piece's own random numbers, fixed by the species' and the piece's seed; never use random
  job      .skin(key='material') -> Skin or None     what the piece's setting `key` names, ready to map (scn_materials.Skin: .uv .plane .box .along .slice .fit)
           .piece(id) -> Piece                       an earlier piece: .k its settings, .data what its builder left, .mesh in the BASE's space, .role
           .local(p) / .place(p)                     a point from the base's space into this piece's, and back
           .solid(role=, thick_m=, rests_on=, data=) what this piece is, for later steps (ruin, support, colliders). thick_m: its thinnest real thickness;
                                                     data: anything the builder knows that a mesh no longer says (the wall's path, its openings)
           .socket(group, at, out=(0, 0, 1), up=(0, 1, 0), node=None, t=0, scale=1, ground=False, **extras)     a place others can fill: a doorway, a hook. The socket's
                                                     growth (+Y) is up, its upper side (+Z) is out. Exported as socket.<group>.NN with the extras
           .mark(name, at, q=(0, 0, 0, 1), size=(1, 1, 1), node=None, **extras)     an empty node for the engine: "collide.box", "collide.mesh" (extras "points", "triangles"), "walk", "snap.wall"; exported as <name>.NN
  mesh     m = scenery.Mesh(); m.face(points, skin, uvs=None, n=None): one flat polygon with corners of its own, mapped by skin.plane when uvs is None.
           Or m.pen(skin, node) once, then m.v(point, normal, uv) and m.tri(a, b, c, cut). What is drawn before any pen has the piece's own material and node.
           scenery._smooth(m) averages normals over shared corners
  role     the default role, one of ROLES           faults(k) -> [text]: what a table can't check           sockets(k) -> [group]: the socket groups it makes
2 PICTURES
  @motif('plain_weave', 'cloth, over and under', {'threads': 48}, size=(256, 256), tile_m=1.0, grain=None, colours={'cloth': '#9a8f7c'}, tint=('fabric',), cls='cloth', target={})
  def _weave(w, h, R, pal, a): ... return image
  w, h     pixels      R: random.Random, seeded      pal: {name: (r, g, b)}, the motif's colours under the species'      a: its params, defaults filled in
  image    Pillow RGB or RGBA, w x h, repeating both ways (a trim sheet along u only); or {'image': it, 'tint': an RGB image whose channels are the masks of the
           slots in `tint`, in that order, 'height': an L image, white is high}
  params   {name: default number}. size, tile_m: what it is drawn for; a material may say otherwise
  grain    'u' or 'v': the way fibres, boards or bands run; None: no direction. Trim sheets (materials with "bands") always run along u
  cls, target      the class of ranges it is judged by, and its own ranges {measure: (lo, hi)}, for the checks of the next phase
3 CHECKS
  @check('scn.wall_thin', max=0, level='warn', note='what is wrong and what helps', ref='')       (or min=)
  def _thin(q): ... return a number, or None where there is nothing to judge
  q        .species (scenery.Species), .kind, .instances (seeds 0 up, assembled), .ranges (the kind's), .note(text): a line for the report
           .mesh(i, hide=None, state=None): instance i as one mesh, cached: P N UV T, per triangle M (index into .materials), node (into instance.nodes),
           piece (into instance.pieces), own
           .materials [names], .pictures [Pillow RGBA]
  A row in targets.json with the same id wins over the numbers given here. Checks run on species, not on a finished glTF. One that raises is reported as a failure of its own
4 FINISHING STEPS, after assembly (ruin, wear, overgrowth). A species asks with "after": {"grime": {"height_m": 0.6}}
  @after('grime', 'dirt at the foot of walls', {'height_m': ('num', 0.6, 'how far up')}, order=50, sockets=None, rolls=False)
  def _grime(inst, s): ...                          s: the settings, defaults filled in. Lower order first: collapse 20, wear 50, growth 80
  inst.pieces      [scenery.Piece]: .name .owner .id .shape .role .thick_m .k .data .material .node .mesh (in the instance's space, before its pose; edit or replace it) .C (a colour a corner, or None)
  inst.rests_on(piece) -> [names, or 'ground']      as declared, else found from what touches it below
  inst.rnd(name, i=0) -> 0..1     inst.drop(piece)     inst.add(id, mesh, role='loose', material=None, node='body', thick_m=None, data=None) -> Piece
                                                    all of it on that node, and of that material if one is given, else as it was drawn
  inst.skin('stone/edge') -> Skin                   inst.shade(piece, fn(point, normal) -> (r, g, b) or (r, g, b, a))      multiplied into the vertex colours; a is free for a mask
  inst.plant(group, sockets)                        fills [scenery.Socket] from the group's pool as on a base (ivy on a new ledge). Name such groups in sockets(s) -> [group]; no
                                                    base may have sockets of the same group
5 FIELDS OF A SPECIES, for data that the core only checks and hands on (how a chest is used, how it breaks, a kit's snaps)
  @field('use', 'how it is used', {'opens': ('node', None, 'what moves'), 'range_m': ('num', 1.5, '')}, many=False)
  def _use(species, value): return [faults]         after the table was found right; value: as written, without the defaults
  many     {name: {keys}} instead of one object; keys None: anything, the function alone judges it. Material and node types are checked. A species that has the field carries it,
           defaults filled in, in species.d['use'] and, under its own name, in the sidecar and the extras of every exported file
"""
import glob, importlib, os, traceback

HERE = os.path.dirname(os.path.abspath(__file__))
ROLES = ('', 'wall', 'roof', 'floor', 'beam', 'post', 'foot', 'stair', 'arch', 'panel', 'trim', 'body', 'cushion', 'leg', 'top', 'loose', 'growth')
FILES = {'shapes': ('*_shapes.py', '*_fields.py'), 'materials': ('materials.py', 'mat_*.py', '*_motifs.py'), 'checks': ('*_checks.py',), 'hooks': ('*_hooks.py',)}
SHAPES, MOTIFS, CHECKS, AFTER, FIELDS, BROKEN = {}, {}, {}, {}, {}, {}
_BOUND, _SPECIES, _LOADED = [], [], set()


def _take(table, name, row, what):
    if name in table and table[name]['file'] != row['file']: raise ValueError('%s %r is already in %s' % (what, name, table[name]['file']))
    table[name] = row


def _file(fn): return fn.__module__.rsplit('.', 1)[-1] + '.py'


def shape(name, why, keys, role='', faults=None, sockets=None):
    def on(fn):
        if role not in ROLES: raise ValueError('shape %r: no role %r' % (name, role))
        for shapes, _ in _BOUND:
            if name in shapes and name not in SHAPES: raise ValueError('shape %r is one of the core\'s' % name)
        _take(SHAPES, name, dict(why=why, keys=keys, role=role, faults=faults, sockets=sockets, build=fn, file=_file(fn)), 'shape'); _bind(name); return fn
    return on


def motif(name, about, params=None, size=(256, 256), tile_m=4.0, grain=None, colours=None, tint=(), cls=None, target=None, cut=False):
    def on(fn): _take(MOTIFS, name, dict(about=about, params=dict(params or {}), size=tuple(size), tile_m=tile_m, grain=grain, colours=dict(colours or {}), tint=tuple(tint), cls=cls, target=dict(target or {}), cut=cut, paint=fn, file=_file(fn)), 'motif'); return fn
    return on


def check(id, max=None, min=None, level='warn', note='', ref=''):
    def on(fn): _take(CHECKS, id, dict(row={'id': id, 'stage': 'scn', 'measure': id, 'min': min, 'max': max, 'level': level, 'note': note, 'ref': ref}, run=fn, file=_file(fn)), 'check'); return fn
    return on


def after(name, about, keys, order=50, sockets=None, rolls=True):
    def on(fn): _take(AFTER, name, dict(about=about, keys=keys, order=order, sockets=sockets, rolls=rolls, run=fn, file=_file(fn)), 'finishing step'); return fn
    return on


def field(name, about, keys, many=False):
    def on(fn):
        for species in _SPECIES:
            if name in species and name not in FIELDS: raise ValueError('field %r is one of the core\'s' % name)
        _take(FIELDS, name, dict(about=about, keys=keys, many=many, faults=fn, file=_file(fn)), 'field')
        for species in _SPECIES: species[name] = ('dict', None, about)
        return fn
    return on


def bind(shapes, build, species):
    """scenery.py hands over its tables; every registered shape and field goes into them, now and later"""
    _BOUND.append((shapes, build)); _SPECIES.append(species)
    for n in SHAPES: _bind(n)
    for n, f in FIELDS.items(): species[n] = ('dict', None, f['about'])


def _bind(name):
    for shapes, build in _BOUND: s = SHAPES[name]; shapes[name] = (s['why'], s['keys']); build[name] = s['build']


def load(what):
    """imports the files of one sort, once"""
    if what in _LOADED: return
    _LOADED.add(what)
    for p in sorted({p for g in FILES[what] for p in glob.glob(os.path.join(glob.escape(HERE), g))}):
        n = os.path.basename(p)[:-3]
        try: importlib.import_module('lowpoly.' + n)
        except Exception as e: BROKEN[n + '.py'] = '%s: %s (line %s)' % (type(e).__name__, e, traceback.extract_tb(e.__traceback__)[-1].lineno)


def broken(): return ''.join('; %s was left out: %s' % x for x in BROKEN.items())

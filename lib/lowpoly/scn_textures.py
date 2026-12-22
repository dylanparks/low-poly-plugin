"""The scenery textures: one RGBA atlas a species, every texel drawn from formulas and seeded noise, none from a picture. Needs Pillow (not to read MOTIFS).

THE INTERFACE (scenery, scn_render, scn_metrics, scn_cli use only this)
  MOTIFS = {id: {"frame": what the geometry does with the picture (below), "cut": has transparent texels, "about", "colours": palette names it uses, "args": {name: default},
                 "size": [w, h] it is judged and sampled at, "class": its row of ranges in CLASSES, "target": {measure: [lo, hi]} where it differs from its class}}
  PALETTE = {name: "#rrggbb"}             the default colours; a species' textures.palette and a set's palette override them by name
  PALETTES = {id: {"about", "colours", "snow", "bare"}}       biomes and seasons. A palette dict takes one by {"from": "autumn"}; colours named beside it win.
                                          snow: how much of the top is white, bare: the share of leaves gone. So a set of a species is {"palette": {"from": "snow"}}
  paint(motif, (w, h), palette=None, args=None, seed=0) -> RGBA image    one region. palette: names it does not hold fall back to PALETTE
  atlas(d, set=None, folder=None) -> RGBA image     d: a RESOLVED species (scenery.resolve). Its file (from folder) if it has one, else every region painted
                                                    into its rect; set: a name in textures.sets. Transparent texels hold a foliage tone (matte), never black
  write_samples(out, keep=False) -> [paths]           `lp scn-textures <out>`: every motif by itself as <id>.png, and palettes.png
  measure(image) -> dict                  a picture in numbers; the same function made the ranges
  check(folder=None) -> [[motif, measure, value, lo, hi, ok], ...]       `lp scn-textures <out> --check`
FRAMES (u right, v down; the top of the picture is the tip, the bottom the root)
  radial   seen from above, hub in the middle. On a fan of 5 sides and more only the disc of radius 0.5 cos(180 / sides) is whole (0.40 of the width for five):
           the leaves should end inside it, or the outline is cut straight. 4 sides show the whole square
  spray    grows from the bottom middle: leaves, fronds, twigs with leaves, blades. The bottom 3% must hold the stem, opaque, or the part looks cut from its branch
  corner   grows from the bottom left corner to the top right one: a strip with fold "kite", 2 triangles that meet in a ridge along the bough and waste no corner of the picture.
           The corner itself must hold the stem, opaque
  strip    wraps a tube: u round (wraps without a seam), v along; repeats in v when the region has the whole height (not stem: its foot is darker)
  solid    no direction, opaque: stone, crystal, soil. The stones repeat both ways
  disc     opaque, radial: log ends, mushroom caps and gills
RULES. A leaf card is a BRANCH: twigs that fork, small separate leaves in two tones, clear picture between them, dark at the stem and light at the tips. Packed into a round medallion
it reads as a cabbage. Bark, stone and wood are never one hue and never smooth: cracks at two or three scales, a slow drift between a warm and a cool tint, light flecks a texel or two wide.
Soft edges: 6 to 16% of the visible texels partly transparent, the rest clear or solid. Olive, dull, dark-to-mid colours. Light painted in from above.

HOW IT IS PAINTED. As a person with few texels would: a layer of near-black leaves first, the twigs over it, then lit leaves from the outside in, the top ones
lightest. A leaf is never one flat shape: a dark rim parts it from the next, one half is lit, its tip is paler than its foot, broad ones have a rib. So the depth
between the leaves is in the picture and the flat card needs no light to show it. Bark, stone and wood are a height first (ridges, cells, strata), then coloured by
it: deep is dark, edges that look up are light. Light is a form and contact shade only, never a strong direction: cards are rolled any way round, and the scene has its own sun.
Leaves never get under some 5 texels, needles and twigs never under one: on a small region there are fewer of them, not finer ones (a thin line vanishes at the cutoff).

CLASSES holds the ranges: the 10th to 90th percentile over a whole class of foliage, bark and stone textures of the measured games (5 to 30 pictures a class, never
one), widened where our regions are parts of an atlas and theirs whole ones. A motif's own "target" replaces a
range its class has too few of its like for (fine blades, needles, big single leaves, small discs): those are set by judgement. pebbles is judged by eye too, between litter and stone. In range is not the same as good: look at the samples too."""
import colorsys, functools, json, math, os, random, sys

if __name__ == '__main__' or 'lowpoly' not in sys.modules: sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TAU, UP = 2 * math.pi, -math.pi / 2
PALETTE = {'leaf': '#5b6142', 'leaf_dark': '#2a2f23', 'leaf_light': '#999d6c', 'leaf_alt': '#767049', 'twig': '#54483a', 'bark': '#645a4b', 'bark_dark': '#2b2723', 'bark_light': '#9d9380', 'wood': '#8a7358',
           'wood_dark': '#453829', 'stone': '#747064', 'stone_dark': '#38362f', 'stone_light': '#aaa592', 'moss': '#5a6236', 'cap': '#865a34', 'cap_light': '#cdb088', 'gill': '#b5a282', 'stem': '#a89a80',
           'crystal': '#36938e', 'crystal_light': '#a4e2da', 'soil': '#4a4031', 'straw': '#968a60', 'petal': '#9a7596', 'eye': '#c2a040', 'seed': '#5e4129', 'snow': '#e4e8ea',
           'warm': '#836850', 'cool': '#606a5c'}               # warm and cool: what bark, stone and wood drift toward
NEEDLES = ('needle', 'needle_dark', 'needle_light', 'needle_alt')                       # what conifers are painted with: the leaf colours greyed by half, unless a palette names them


def _p(about, colours='', snow=0, bare=0): return {'about': about, 'colours': dict(c.split('=') for c in colours.split()), 'snow': snow, 'bare': bare}
PALETTES = {
    'olive': _p('the default: dull yellow-green, woods and meadows'),
    'green': _p('fresher and greener, still dull', 'leaf=#4f603c leaf_dark=#242f21 leaf_light=#879b64 leaf_alt=#666c42'),
    'jungle': _p('brighter and greener', 'leaf=#56703b leaf_dark=#243722 leaf_light=#9bb162 leaf_alt=#6f783e bark=#5a5a40 bark_dark=#28291d bark_light=#8f8f68 moss=#5a7a30'),
    'swamp': _p('grey olive, little contrast', 'leaf=#52543f leaf_dark=#2b2d24 leaf_light=#7f8263 leaf_alt=#625a44 twig=#4b463d bark=#504d44 bark_dark=#292823 bark_light=#7d7a6b moss=#565c38 stone=#5f6055 stone_dark=#33342e stone_light=#898a7a warm=#6c5a44 cool=#4c6054'),
    'desert': _p('dusty: grey-green leaves, straw, warm stone', 'leaf=#7b7650 leaf_dark=#453f2a leaf_light=#b3ab7c leaf_alt=#907a4c twig=#6b5a45 bark=#7a6850 bark_dark=#3f3326 bark_light=#ae9a78 stone=#9a7a5e stone_dark=#543c2c stone_light=#c9a986 '
                 'soil=#6e573e straw=#b39c62 moss=#837a48 warm=#a0633c cool=#7c7668', bare=.15),
    'autumn': _p('yellow, rust and olive', 'leaf=#7e683c leaf_dark=#3c2f20 leaf_light=#b39c5e leaf_alt=#7e5034 straw=#a58a4a', bare=.15),
    'rust': _p('red-brown autumn', 'leaf=#7c4a38 leaf_dark=#3a221c leaf_light=#ae7654 leaf_alt=#8a6c3e straw=#a58a4a', bare=.15),
    'dead': _p('few brown leaves left on grey wood', 'leaf=#6a5a42 leaf_dark=#33291d leaf_light=#968262 leaf_alt=#74563a twig=#6a6052 bark=#6b655a bark_dark=#33302b bark_light=#a09a8b straw=#8f8262 petal=#7d6a58 eye=#6a583c moss=#676244', bare=.75),
    'snow': _p('dark cold leaves under snow', 'leaf=#48564a leaf_dark=#242d29 leaf_light=#7e8c7e leaf_alt=#5a5e4c twig=#4c4640 straw=#8d8a72 moss=#5d6552', snow=.65),
    'frost': _p('a dusting: the colours still show', 'leaf=#525f48 leaf_dark=#283026 leaf_light=#87937a leaf_alt=#6a6a4c', snow=.25),
    'gem_red': _p('for crystals', 'crystal=#93263a crystal_light=#f0a49c'),
    'gem_gold': _p('for crystals', 'crystal=#a8701c crystal_light=#f6dc92'),
    'gem_violet': _p('for crystals', 'crystal=#6c4492 crystal_light=#d8bcec'),
    'gem_ice': _p('for crystals: pale ice', 'crystal=#7fa3b4 crystal_light=#e2f0f4'),
}


def _m(frame, cut, cls, about, colours, size=(128, 128), target=None, **args):
    return {'frame': frame, 'cut': cut, 'class': cls, 'about': about, 'colours': colours.split(), 'size': list(size), 'target': target or {}, 'args': args}
_L, _B, _N = 'leaf leaf_dark leaf_light leaf_alt twig', 'bark bark_dark bark_light moss warm cool', 'needle needle_dark needle_light needle_alt twig'
_S, _T, _K = (64, 128), (64, 128), 'stone stone_dark stone_light moss warm cool'
MOTIFS = {
    # radial: for fans and flat cards
    'cluster': _m('radial', True, 'broadleaf', 'boughs from a hub, small pointed leaves along their twigs', _L, leaves=1, leaf=.070, boughs=7, fruit=0),
    'cluster_round': _m('radial', True, 'broadleaf', 'small round leaves, airy, the twigs showing', _L, leaves=.8, leaf=.060, boughs=8, fruit=0),
    'cluster_lobed': _m('radial', True, 'broadleaf', 'lobed leaves, fewer and heavier', _L, leaves=.9, leaf=.092, boughs=7, fruit=0),
    'cluster_narrow': _m('radial', True, 'broadleaf', 'long narrow leaves that droop outward', _L, leaves=1, leaf=.120, boughs=8, fruit=0),
    'skeleton': _m('radial', True, 'twig', 'bare branches forking from the hub: dead bushes, the inside of a crown', 'twig bark_dark bark_light', boughs=8),
    'whorl': _m('radial', True, 'conifer', 'flat needled boughs round the trunk: spruce, fir', _N, boughs=8),
    'whorl_long': _m('radial', True, 'conifer', 'brushes of long needles at the ends of bare boughs: pine', _N, target={'fringe': [.05, .24]}, boughs=8),
    'tussock': _m('radial', True, 'grass', 'a grass clump from above, the blades falling outward', 'leaf leaf_dark leaf_light leaf_alt straw', target={'lump': [.45, .97]}, blades=64, dry=.25),
    'rosette': _m('radial', True, 'big_leaf', 'broad ground leaves round a dark heart', _L, target={'lump': [.58, .95], 'clear': [.45, .70]}, leaves=11),
    'lily_pad': _m('radial', True, 'broadleaf', 'one floating leaf from above, notched to the middle: lies on water', 'leaf leaf_dark leaf_light leaf_alt', target={'fringe': [.02, .32], 'rim': [.02, .61], 'top': [.35, .9]}, veins=11, notch=.42, turn=.06, spots=7),
    'lily': _m('radial', True, 'flower', 'one water lily blossom from above', 'petal eye', target={'rim': [.05, .57]}, petals=9),
    'flowers': _m('radial', True, 'flower', 'blossoms over small leaves', _L + ' petal eye', blooms=9, petals=6, bloom=.105),
    'ivy': _m('radial', True, 'ivy', 'creeping runners with heart-shaped leaves: for trunks, walls and rock', _L, runners=12, leaf=.10),
    'moss': _m('radial', True, 'ivy', 'a soft cushion with a torn edge: over stone and logs', 'moss leaf_light', target={'fringe': [.05, .40], 'clear': [.40, .75], 'rim': [.02, .60]}),
    'litter': _m('radial', True, 'ivy', 'fallen leaves, twigs and needles on the ground', 'leaf leaf_alt soil twig straw', bits=85),
    'pebbles': _m('radial', True, 'pebbles', 'loose stones lying on the ground', 'stone stone_dark stone_light soil', stones=26),
    'roots': _m('radial', True, 'bark_cut', 'root ridges running out from a trunk, moss and earth between them, torn at the edge: for a skirt', _B + ' soil', ridges=9, moss=.35),
    # corner: for strips folded like a kite, the leafy boughs of rich trees and bushes
    'sprig': _m('corner', True, 'broadleaf', 'a forking twig with small leaves standing clear of one another', _L, leaves=1, leaf=.078, twigs=9, fruit=0),
    'sprig_lobed': _m('corner', True, 'broadleaf', 'the same with lobed leaves: oak, maple', _L, leaves=.72, leaf=.098, twigs=7, fruit=0),
    'sprig_narrow': _m('corner', True, 'broadleaf', 'the same with narrow leaves: willow, ash, olive', _L, leaves=.95, leaf=.115, twigs=8, fruit=0),
    'sprig_bloom': _m('corner', True, 'flower', 'a twig under blossom, few leaves', _L + ' petal eye', target={'clear': [.42, .75], 'contrast': [.26, .70], 'grain': [.05, .21], 'lump': [.42, .96]}, leaves=.45, leaf=.075, twigs=9, fruit=0, blooms=1),
    'sprig_full': _m('corner', True, 'broadleaf', 'a leafy branch end, several twigs deep, its leaves the only edge: full crowns; hang: they droop', _L, target={'clear': [.10, .45], 'rim': [.05, .61]}, leaves=1, leaf=.075, twigs=9, layers=3, hang=0),
    'sprig_full_lobed': _m('corner', True, 'broadleaf', 'the same with lobed leaves: a full oak or maple', _L, target={'clear': [.10, .45], 'rim': [.05, .61]}, leaves=1, leaf=.10, twigs=8, layers=3, hang=0),
    'leaf_pad': _m('radial', True, 'broadleaf', 'a loose round pad of small leaves with ragged edge and holes; light .3 for its underside, .7 for its top', _L, target={'clear': [.10, .70], 'rim': [.05, .61]}, leaves=1, leaf=.10, bunches=8, fringe=17, twigs=5, light=.6),
    'leaf_pad_lobed': _m('radial', True, 'broadleaf', 'the same with lobed leaves: oak, maple', _L, target={'clear': [.10, .70], 'rim': [.05, .61]}, leaves=1, leaf=.11, bunches=8, fringe=17, twigs=5, light=.6),
    'needles': _m('corner', True, 'conifer', 'a needled bough: spruce, fir', _N, twigs=11),
    'needles_dense': _m('corner', True, 'conifer', 'many needled boughs over one another, their torn ends the only edge: thick evergreens', _N, target={'clear': [.10, .34], 'fringe': [.03, .30], 'rim': [.05, .50], 'value': [.14, .45], 'top': [.28, 1]}, boughs=15, fringe=15, twigs=4),
    # spray: for strips, crosses, tufts and folded cards
    'spray': _m('spray', True, 'broadleaf', 'a twig with leaves both sides', _L, _S, leaves=16, leaf=.16),
    'bough': _m('spray', True, 'conifer', 'one needled bough', _N, _S, {'clear': [.30, .72]}),
    'frond': _m('spray', True, 'frond', 'a fern leaf: toothed leaflets, widest below the middle', _L, _S, pairs=24),
    'palm': _m('spray', True, 'frond', 'a palm leaf: many narrow leaflets swept to the tip', _L, _S, {'fringe': [.04, .39]}, pairs=30),
    'leaf': _m('spray', True, 'big_leaf', 'one broad leaf with veins', _L, _S, {'lump': [.58, .95]}, veins=7),
    'blades': _m('spray', True, 'grass', 'grass blades standing across the card, pale at the tips', 'leaf leaf_dark leaf_light leaf_alt straw', (128, 128), blades=38, spread=.8, dry=.25, fine=1.0),
    'reeds': _m('spray', True, 'grass', 'tall stiff blades with brown seed heads', 'leaf leaf_dark leaf_light leaf_alt straw seed', _S, {'lump': [.55, .97], 'grain': [.04, .13]}, blades=9, heads=3),
    'seedgrass': _m('spray', True, 'grass', 'fine meadow grass: low blades, thin stalks with loose plumes of seed', 'leaf leaf_dark leaf_light leaf_alt straw', (128, 128), blades=20, heads=6, dry=.3, fine=1.0),
    'bloom': _m('spray', True, 'flower', 'leafy stalks with a blossom on each', _L + ' petal eye', _S, stalks=3, petals=7),
    'twig': _m('spray', True, 'twig', 'a bare forking branch', 'twig bark_dark bark_light', _S),
    'vine': _m('spray', True, 'ivy', 'a strand of ivy; hang it by its bottom edge', _L, _S, leaf=.26),
    # strip: round trunks and along boards
    'bark': _m('strip', False, 'bark', 'deep furrows that part and meet round long plates: oak, ash', _B, _T, ridges=6, moss=0),
    'bark_plates': _m('strip', False, 'bark', 'thick scales with dark cracks between: pine', _B, _T, plates=5, moss=0),
    'bark_smooth': _m('strip', False, 'bark', 'thin smooth skin with short dark cross-marks: birch, beech', _B, _T, {'contrast': [.15, .50], 'grain': [.03, .14], 'top': [.45, .90], 'drift': [1, 45]}, marks=26, moss=0),
    'bark_fibre': _m('strip', False, 'bark', 'long stringy strips: cedar, redwood, old wood', _B, _T, strands=9, moss=0),
    'palm_trunk': _m('strip', False, 'bark', 'ragged rings of old leaf feet', _B, _T, rings=9, moss=0),
    'plank': _m('strip', False, 'plank', 'weathered boards, the grain along v', 'wood wood_dark warm cool', _T, boards=3),
    'hollow': _m('strip', False, 'plank', 'the inside of a hollow log: rotten wood that runs into the dark', 'wood wood_dark warm cool', (64, 64), {'contrast': [.15, .60], 'value': [.12, .40], 'top': [.25, .80], 'lump': [.45, .95], 'grain': [.02, .19]}),
    'stem': _m('strip', False, 'mushroom', 'a pale stalk, darker at the foot', 'stem soil', (32, 64), {'contrast': [.15, .60], 'lump': [.45, .97]}),
    # disc
    'rings': _m('disc', False, 'plank', 'a sawn end: year rings, drying cracks, a rim of bark', 'wood wood_dark bark_dark bark', (64, 64), {'contrast': [.15, .60], 'drift': [.4, 48]}, rings=7),
    'cap': _m('disc', True, 'mushroom', 'a mushroom cap from above: dark middle, streaked rim, raised spots', 'cap cap_light warm', (64, 64), {'contrast': [.20, .66], 'clear': [.10, .35], 'fringe': [.02, .12], 'lump': [.45, .95]}, spots=14, streaks=30),
    'gills': _m('disc', True, 'mushroom', 'the underside of a cap, cut a little inside its torn rim', 'gill stem soil', (64, 64), {'clear': [.30, .52], 'fringe': [.0, .12], 'contrast': [.25, .66], 'grain': [.05, .20], 'lump': [.40, .92], 'value': [.30, .62]}),
    # solid
    'stone': _m('solid', False, 'stone', 'weathered rock: lumps, pits, a few hairline cracks', _K, moss=.2),
    'stone_cracked': _m('solid', False, 'stone', 'angular blocks parted by dark cracks', _K, blocks=4, moss=0),
    'stone_layered': _m('solid', False, 'stone', 'ledges lying across: light tops, dark undercuts', _K, layers=7, moss=0),
    'masonry': _m('solid', False, 'stone', 'rough courses of fieldstone: dry walls, wells, ruins', _K + ' soil', rows=5, moss=.1),
    'crystal': _m('solid', False, 'gem', 'glassy planes with pale edges, light at the tip; alpha under 1 for surface blend', 'crystal crystal_light', _S, alpha=1),
}
# The ranges of a class. clear, fringe: shares of the picture. contrast: the 10th to the 90th percentile of the brightness of the visible texels. grain: the mean step from one
# texel to the next. lump: how much of the contrast is left when 4 x 4 texels are one (low: all fine detail, near 1: blurred). rim: visible texels on the outline, a leafy edge has many.
# top: the 95th percentile of the brightness, the light flecks. drift: degrees the hue wanders between patches of 8 x 8
_V = {'saturation': (.14, .50), 'value': (.25, .58), 'hue': (40, 115)}
CLASSES = {
    'bark_cut': dict(clear=(.45, .75), fringe=(.04, .20), contrast=(.22, .64), grain=(.03, .18), lump=(.45, .90), rim=(.08, .50), saturation=(.07, .50), value=(.21, .50), hue=(15, 83)),
    'broadleaf': dict(_V, top=(.45, .90), drift=(2, 80), clear=(.34, .80), fringe=(.06, .32), contrast=(.26, .55), grain=(.06, .16), lump=(.42, .80), rim=(.07, .61)),
    'conifer': dict(_V, top=(.38, 1), drift=(1.4, 40), clear=(.38, .72), fringe=(.05, .30), contrast=(.22, .50), grain=(.06, .17), lump=(.42, .80), rim=(.11, .50), value=(.20, .45)),
    'frond': dict(_V, clear=(.19, .72), fringe=(.04, .30), contrast=(.15, .50), grain=(.03, .14), lump=(.45, .93), rim=(.12, .60)),
    'grass': dict(_V, clear=(.35, .85), fringe=(.09, .38), contrast=(.22, .59), grain=(.05, .13), lump=(.60, .97), rim=(.20, .92), value=(.29, .60)),
    'flower': dict(clear=(.48, .75), fringe=(.04, .30), contrast=(.28, .70), grain=(.05, .13), lump=(.60, .96), rim=(.12, .57), saturation=(.20, .60), value=(.32, .60)),
    'twig': dict(clear=(.60, .86), fringe=(.05, .27), contrast=(.24, .50), grain=(.05, .16), lump=(.40, .88), rim=(.17, .80), saturation=(.06, .39), value=(.24, .47), hue=(15, 65)),
    'ivy': dict(clear=(.40, .72), fringe=(.05, .27), contrast=(.22, .50), grain=(.05, .16), lump=(.50, .80), rim=(.11, .64), saturation=(.25, .60), value=(.24, .50), hue=(30, 110)),
    'pebbles': dict(clear=(.50, .85), fringe=(.03, .20), contrast=(.22, .60), grain=(.04, .14), lump=(.45, .90), rim=(.08, .45), saturation=(.07, .38), value=(.27, .60), hue=(19, 100)),
    'big_leaf': dict(_V, clear=(.30, .65), fringe=(.02, .19), contrast=(.18, .52), grain=(.03, .11), lump=(.70, .95), rim=(.03, .30)),
    'mushroom': dict(top=(.60, .88), contrast=(.40, .67), grain=(.03, .12), lump=(.70, .95), saturation=(.18, .62), value=(.33, .66), hue=(10, 45)),
    'stone': dict(top=(.55, .88), drift=(1.4, 45), contrast=(.24, .47), grain=(.04, .12), lump=(.52, .82), saturation=(.07, .38), value=(.27, .56), hue=(19, 102)),
    'gem': dict(top=(.55, .95), contrast=(.10, .45), grain=(.01, .07), lump=(.70, .95), saturation=(.20, .94), value=(.40, .90)),
    'bark': dict(top=(.50, .88), drift=(2.5, 30), contrast=(.30, .64), grain=(.07, .18), lump=(.35, .72), saturation=(.07, .50), value=(.21, .50), hue=(15, 83)),
    'plank': dict(top=(.36, .80), drift=(1.4, 48), contrast=(.22, .63), grain=(.04, .19), lump=(.45, .85), saturation=(.10, .45), value=(.22, .58), hue=(25, 50)),
}


# ------------------------------------------------------------------ colour
def _rgb(h): return tuple(int(h[k:k + 2], 16) for k in (1, 3, 5))
def _mix(a, b, t): return tuple(int(x + (y - x) * t + 0.5) for x, y in zip(a, b))
def _clip(x): return 0.0 if x < 0 else 1.0 if x > 1 else x
def _step(a, b, x): x = _clip((x - a) / (b - a)); return x * x * (3 - 2 * x)


def colours(palette=None):
    """({name: (r, g, b)}, {"snow", "bare"}) of a palette dict, its "from" looked up"""
    p = dict(palette or {}); f = p.pop('from', None)
    if f is not None and f not in PALETTES: raise KeyError('no palette %r (have: %s)' % (f, ', '.join(PALETTES)))
    P = PALETTES[f or 'olive']; C = {k: _rgb(v) for k, v in dict(PALETTE, **dict(P['colours'], **p)).items()}
    for n in NEEDLES:
        if n not in C: c = C[n.replace('needle', 'leaf')]; g = (c[0] * 3 + c[1] * 6 + c[2]) / 10.0; C[n] = _mix(c, (g * .92, g * 1.0, g * .93), .62)
    return C, {'snow': P['snow'], 'bare': P['bare']}


def tiles(motif): return MOTIFS.get(motif, {}).get('frame') in ('strip', 'solid') and motif not in ('crystal', 'stem', 'hollow')


def _ramp(cols):
    """t 0..1 -> a colour along the list"""
    n = len(cols) - 1
    def at(t): t = _clip(t) * n; k = min(n - 1, int(t)); return _mix(cols[k], cols[k + 1], t - k)
    return at


def _tones(pal, name, dark=None, light=None, deep=.45):
    """a material's ramp: near-black, dark, itself, light"""
    d = pal[dark or name + '_dark']; return _ramp([_mix(d, (0, 0, 0), deep), d, pal[name], pal[light or name + '_light']])


def _noise(R, w, h, cu, cv, octaves=3, tile=(True, True), gain=.55):
    from lowpoly import fx_textures
    return fx_textures._noise(R, w, h, max(1, int(cu)), max(1, int(cv)), octaves, gain, tile)


def _level(H, lo=0.0, hi=1.0):
    """spread so that the 4th and 96th percentile land on lo and hi: another seed keeps the contrast"""
    s = sorted(H); a, b = s[int(.04 * (len(s) - 1))], s[int(.96 * (len(s) - 1))]; k = (hi - lo) / max(1e-6, b - a); return [_clip(lo + (x - a) * k) for x in H]


def _lit(w, h, H, k=.5):
    """a height as a tone: high is light, and so is an edge that looks up the picture. Wraps"""
    n = w * h; return [H[i] + k * (H[(i + w) % n] - H[i - w]) for i in range(n)]


def _cells(R, w, h, cu, cv, warp=0, jitter=.85, brick=False):
    """[(gap to the next cell's border, cell number, dx, dy from its middle)], cu x cv cells, wrapping both ways, in units of a cell. warp: how far the borders wander"""
    cu, cv = max(2, int(cu)), max(2, int(cv)); C = [(.5 + jitter * (R.random() - .5) + (.5 * (j % 2) if brick else 0), .5 + jitter * (R.random() - .5) * (.35 if brick else 1)) for j in range(cv) for _ in range(cu)]
    a, b = (_noise(R, w, h, cu * 2, cv * 2, 2), _noise(R, w, h, cu * 2, cv * 2, 2)) if warp else (None, None); out = []
    for y in range(h):
        for x in range(w):
            i = y * w + x; u, v = (x + .5) / w * cu + (warp * (a[i] - .5) if warp else 0), (y + .5) / h * cv + (.5 if brick else 0) + (warp * (b[i] - .5) if warp else 0); iu, iv = math.floor(u), math.floor(v); best = (9, 0, 0, 0); sec = 9
            for q in (-1, 0, 1):
                for p in (-1, 0, 1):
                    n = (iv + q) % cv * cu + (iu + p) % cu; dx, dy = u - iu - p - C[n][0], v - iv - q - C[n][1]; r = max(abs(dx) * 1.05, abs(dy)) if brick else math.hypot(dx, dy)
                    if r < best[0]: sec = best[0]; best = (r, n, dx, dy)
                    elif r < sec: sec = r
            out.append((sec - best[0], best[1], best[2], best[3]))
    return out


def _image(w, h, tone, ramp, over=()):
    """tones to colours; over: [(share list, colour)] laid on top"""
    from PIL import Image
    T = [ramp(i / 255.0) for i in range(256)]; px = [T[int(255 * _clip(t))] for t in tone]
    for s, c in over: px = [p if k <= 0 else _mix(p, c, k) for p, k in zip(px, s)]
    im = Image.new('RGB', (w, h)); im.putdata(px); return im


# ------------------------------------------------------------------ drawing: everything that is cut out, four times larger
PROFILES = {                                                # half the width along a leaf, 1 the widest
    'oval': ((0, .08), (.14, .50), (.32, .92), (.50, 1), (.70, .76), (.87, .38), (1, 0)),
    'round': ((0, .15), (.12, .70), (.32, 1), (.55, 1), (.78, .78), (.93, .40), (1, .05)),
    'lance': ((0, .15), (.18, .70), (.40, 1), (.62, .82), (.82, .48), (1, 0)),
    'lobed': ((0, .06), (.14, .22), (.22, .72), (.31, .78), (.36, .36), (.46, .98), (.58, 1), (.62, .46), (.74, .74), (.82, .66), (.86, .36), (1, .05)),
    'ivy': ((0, .30), (.05, .72), (.17, 1), (.30, .86), (.40, .56), (.56, .58), (.70, .44), (.86, .20), (1, 0)),
    'blade': ((0, .75), (.30, 1), (.60, .75), (.85, .36), (1, 0)),
    'toothed': ((0, .5), (.12, 1), (.20, .62), (.32, .98), (.40, .56), (.52, .84), (.60, .46), (.72, .64), (.80, .34), (.90, .36), (1, 0)),
    'petal': ((0, .25), (.30, .62), (.62, 1), (.85, .86), (1, .30)),
}


class _Art:
    """a picture being drawn: S times larger, positions in texels"""
    S = 4

    def __init__(self, w, h, R, pal, traits):
        from PIL import Image, ImageDraw
        self.w, self.h, self.R, self.pal, self.traits = w, h, R, pal, traits; self.im = Image.new('RGBA', (w * self.S, h * self.S), (0, 0, 0, 0)); self.d = ImageDraw.Draw(self.im)
        self.leaf = _tones(pal, 'leaf', deep=.6); self.wood = _ramp([_mix(pal['twig'], (0, 0, 0), .78), _mix(pal['twig'], (0, 0, 0), .3), _mix(pal['twig'], (255, 250, 235), .06), _mix(pal['twig'], (255, 250, 235), .34)])

    def gone(self): return self.R.random() < self.traits['bare']
    def poly(self, P, col): self.d.polygon([(x * self.S, y * self.S) for x, y in P], fill=tuple(col) + (255,))
    def dot(self, x, y, r, col, squash=1): S = self.S; self.d.ellipse(((x - r) * S, (y - r * squash) * S, (x + r) * S, (y + r * squash) * S), fill=tuple(col) + (255,))

    def line(self, P, w0, w1, col):
        """a tapering line, never thinner than a texel"""
        S, n = self.S, len(P) - 1
        for k in range(n):
            q = max(1.1, w0 + (w1 - w0) * k / n) * S; (a, b), (c, d) = P[k], P[k + 1]; self.d.line((a * S, b * S, c * S, d * S), fill=tuple(col) + (255,), width=int(q + .5))
            if q > 6 and k: self.d.ellipse((a * S - q / 2, b * S - q / 2, a * S + q / 2, b * S + q / 2), fill=tuple(col) + (255,))

    def wooden(self, P, w0, w1, tone=.6):
        """a twig: dark edge, wood, a lit thread on its upper left when there is room"""
        self.line(P, w0 + .9, w1 + .5, self.wood(.08)); self.line(P, w0, w1, self.wood(tone))
        if w0 > 1.5: S = self.S; self.d.line([(v - w0 * .22) * S for q in P[:-1] for v in q], fill=self.wood(tone + .30) + (255,), width=max(2, int(w0 * .42 * S)))

    def path(self, x, y, a, L, bend=0.0, n=6, ts=None):
        """points along a curve that leaves (x, y) toward angle a and has turned by bend at its end; ts: where (0..1)"""
        ts = ts or [k / float(n) for k in range(n + 1)]; out, t0 = [(x, y)], 0.0
        for t in ts[1:]:
            q = a + bend * (t + t0) / 2; x += math.cos(q) * L * (t - t0); y += math.sin(q) * L * (t - t0); out.append((x, y)); t0 = t
        return out

    def blade(self, x, y, a, L, W, tone, shape='oval', bend=0.0, ramp=None, rim=.6, half=.12, slope=.22, rib=None, alt=0.0):
        """one leaf: a dark rim, a lit and a shaded half, paler to the tip, a rib. tone 0..1; rim: texels of dark round it; half: how far the halves part"""
        pr = PROFILES[shape]
        while L * max(b[0] - a[0] for a, b in zip(pr, pr[1:])) > 8: pr = tuple(q for (t, k), (u, m) in zip(pr, pr[1:]) for q in ((t, k), ((t + u) / 2, (k + m) / 2))) + pr[-1:]          # short steps: no bands of tone
        ts = [t for t, _ in pr]; P = self.path(x, y, a, L, bend, ts=ts); ramp = ramp or self.leaf; A, B, m = [], [], len(P)
        for i, (px, py) in enumerate(P):
            q = P[min(m - 1, i + 1)], P[max(0, i - 1)]; t = math.atan2(q[0][1] - q[1][1], q[0][0] - q[1][0]); A.append((-math.sin(t), math.cos(t)))
        def side(sg, more): return [(p[0] + sg * n[0] * (k * W / 2 + more), p[1] + sg * n[1] * (k * W / 2 + more)) for p, n, (_, k) in zip(P, A, pr)]
        if rim: self.poly(side(1, rim) + side(-1, rim)[::-1], ramp(min(.10, tone * .3)))
        up = 1 if A[m // 2][0] * -.45 + A[m // 2][1] * -.9 > 0 else -1; col = (lambda c: _mix(c, self.pal['leaf_alt'], alt)) if alt else (lambda c: c)
        for sg in (-1, 1):
            E = side(sg, 0)
            for i in range(m - 1): self.poly([P[i], P[i + 1], E[i + 1], E[i]], col(ramp(tone + (half if sg == up else -half) + slope * ((ts[i] + ts[i + 1]) / 2 - .5))))
        if rib and W > 3.5: self.line(P[:-1], max(1.05, W * .07), .8, col(ramp(tone + rib)))
        return P

    def kept(self, x, y, t, L, b, lean=UP):
        """(heading, bend) eased back toward lean until the tip stays on the picture: a blade that leaves by the side is cut straight there"""
        for _ in range(9):
            if 1.5 < self.path(x, y, t, L, b)[-1][0] < self.w - 1.5: break
            t, b = lean + (t - lean) * .75, b * .75
        return t, b

    def grown(self, x, y, a, L, wide, depth, fork=.62, spread=.75, wild=.35, tone=.6, out=None):
        """a forking branch, thick parts drawn last; out collects its ends [(x, y, angle, how far out)]"""
        R = self.R; P = self.path(x, y, a, L, R.uniform(-wild, wild), n=4)
        for sg in (R.choice((-1, 1)),) if depth > 1 else ():
            for u in (2, 3): sg = -sg; q = P[u]; self.grown(q[0], q[1], a + sg * R.uniform(.6, 1.2) * spread, L * fork * R.uniform(.75, 1.1), wide * .6, depth - 1, fork, spread, wild, tone, out)
        e = P[-1]; t = math.atan2(e[1] - P[-2][1], e[0] - P[-2][0])
        if depth > 0:
            for sg in (-1, 1): self.grown(e[0], e[1], t + sg * R.uniform(.25, .7) * spread, L * fork * R.uniform(.8, 1.1), wide * .62, depth - 1, fork, spread, wild, tone, out)
        elif out is not None: out.append((e[0], e[1], t))
        self.wooden(P, wide, wide * .62, tone + R.uniform(-.08, .08))

    def finish(self, soft=.8, grain=.30, sharp=110):
        """down to size: a graded fringe, the edges inside crisp again, brush grain, snow on the lit side, the foliage tone under clear texels"""
        from PIL import Image, ImageFilter
        w, h, R = self.w, self.h, self.R; im = self.im.resize((w, h), Image.BOX); A = im.getchannel('A'); B = A.filter(ImageFilter.GaussianBlur(.6)).tobytes(); A = A.tobytes(); C = matte(im).convert('RGB').filter(ImageFilter.UnsharpMask(1.0, sharp, 0)).tobytes()
        g = _noise(R, w, h, w / 1.6, h / 1.6, 1, (False, False)); s = self.traits['snow']; big = _noise(R, w, h, max(2, w / 14), max(2, h / 14), 3, (False, False)) if s else None; white = self.pal['snow']; out = []
        for i in range(w * h):
            a = A[i]; a = int(min(255, a + soft * (B[i] - a) * (1.0 if B[i] > a else .45)))                            # the fringe grows outward more than it eats in: thin needles stay
            if a < 14: out.append((0, 0, 0, 0)); continue
            k = 1 + grain * 2 * (g[i] - .5); c = tuple(min(255, int(C[3 * i + j] * k + .5)) for j in range(3))
            if s: v = (c[0] + c[1] + c[2]) / 765.0; t = _step(.44, .56, v * .9 + .8 * (big[i] - .5) + .62 * (s - .25)) * min(1, .55 + s); c = _mix(c, tuple(int(x * (.80 + .3 * v + .16 * (g[i] - .5))) for x in white), t); c = tuple(min(255, x) for x in c)
            out.append(c + (a if a < 246 else 255,))
        r = Image.new('RGBA', (w, h)); r.putdata(out); return matte(r)


# ------------------------------------------------------------------ the cut-out motifs: f(art, args)
def _hub(A): return A.w / 2.0, A.h / 2.0, .395 * min(A.w, A.h)


def _twigs(A, x, y, t, L, wide, depth, fork, wild, out, u=0.0):
    """the wood of a leafy branch: [(points, foot width, how far out at its foot and end 0..1, depth)], side twigs left and right by turns, longest a third of the way up"""
    R = A.R; n = 6 if depth else 4; P = A.path(x, y, t, L, R.uniform(-wild, wild), n=n); q = 5.0
    while len(P) > 2 and not (q < P[-1][0] < A.w - q and q < P[-1][1] < A.h - q): P.pop()          # ends inside the picture, never cut straight by it
    n = len(P) - 1; u1 = u + (1 - u) * (.92 if depth else .8); out.append((P, wide, u, u1, depth))
    if not depth: return
    sg = R.choice((-1, 1)); m = max(2, int(fork))
    for k in range(m):
        f = .16 + .74 * (k + R.uniform(.1, .9)) / m; q = f * n; i = min(n - 1, int(q)); f1 = q - i; px, py = (P[i][j] + (P[i + 1][j] - P[i][j]) * f1 for j in (0, 1)); h = math.atan2(P[i + 1][1] - P[i][1], P[i + 1][0] - P[i][0]); sg = -sg
        _twigs(A, px, py, h + sg * R.uniform(.55, 1.05), L * R.uniform(.34, .50) * (1.25 - .75 * f), wide * .62, depth - 1, fork * .5, wild, out, u + (u1 - u) * f)


def _leaves(A, W, L, wide, shape, inside, many=1.0, bare=.22, fruit=0.0, blooms=0.0, droop=0.0, tone=(.30, .74)):
    """leaves along the twigs, standing clear of one another: a few dark ones behind, the wood, then the lit ones from the stem out. The nearer the stem the darker, so the depth
    of the branch is in the picture. inside(x, y): where a leaf's tip may be"""
    R = A.R; K = []
    for P, w, u0, u1, depth in W:
        S = [math.dist(a, b) for a, b in zip(P, P[1:])]; run = sum(S); m = max(1, int(run / (L * .66) * many + .5)); sg = R.choice((-1, 1))
        for k in range(m + 1):
            f = (k + R.uniform(.25, .75)) / m if k < m else 1.0; f = min(1.0, f); z = f * run; i = 0
            while i < len(S) - 1 and z > S[i]: z -= S[i]; i += 1
            q = z / max(1e-6, S[i]); x, y = (P[i][j] + (P[i + 1][j] - P[i][j]) * q for j in (0, 1)); h = math.atan2(P[i + 1][1] - P[i][1], P[i + 1][0] - P[i][0]); sg = -sg
            if f < bare and u0 < .1: continue                    # the foot of the bough is bare
            K.append((u0 + (u1 - u0) * f, x, y, h + (0 if k == m else sg * R.uniform(.55, 1.15)), L * R.uniform(.78, 1.18) * (1 if depth or k == m else .92)))
    def fits(x, y, t, l, b):
        for _ in range(4):
            if inside(x + l * math.cos(t + b / 2), y + l * math.sin(t + b / 2)): return l
            l *= .82
        return 0
    G = [(k, A.gone()) for k in K]
    for (u, x, y, t, l), no in G:
        if not no and R.random() < .42: t += R.uniform(-.9, .9); l = fits(x, y, t, l * .95, 0); l and A.blade(x, y, t, l, l * wide, R.uniform(.06, .17), shape, rim=0, half=.03)
    for P, w, u0, u1, depth in sorted(W, key=lambda q: q[4]): A.wooden(P, w, max(1.0, w * .5), .50 + .12 * u0)
    for (u, x, y, t, l), no in sorted(G, key=lambda k: k[0][0] + .25 * R.random()):
        if no: continue
        b = droop * R.uniform(-1, 1); l = fits(x, y, t, l, b)
        if l < 3.2: continue
        if blooms and R.random() < blooms * (.35 + .5 * u): _bloom(A, x, y, max(2.4, l * R.uniform(.42, .60)), 5, R.uniform(.75, 1), tone=.80 + .2 * u); continue
        A.blade(x, y, t, l, max(1.9, l * wide), tone[0] + (tone[1] - tone[0]) * u + R.uniform(-.15, .15), shape, bend=b, rim=.32, rib=.2, half=.16, slope=.26, alt=.6 * R.random() ** 2)
        if fruit and R.random() < fruit: q = max(1.2, L * .17); A.dot(x, y, q + .5, _mix(A.pal['petal'], (0, 0, 0), .6)); A.dot(x, y, q, A.pal['petal']); A.dot(x - q * .3, y - q * .3, q * .4, _mix(A.pal['petal'], (255, 255, 255), .4))


def _cluster(A, a, shape, wide, droop=0.0):
    """boughs of unequal length from the hub, a third of them long: the outline gets its points and gaps from them"""
    R, M = A.R, min(A.w, A.h); cx, cy, r0 = _hub(A); L = max(5.0, a['leaf'] * M); B = max(3, int(a['boughs'])); W = []; t0 = R.random() * TAU
    for k in range(B): _twigs(A, cx, cy, t0 + TAU * (k + R.uniform(-.28, .28)) / B, (r0 - L * .55) * (1.0 if k % 3 == 0 else R.uniform(.62, .90)), max(1.5, M * .017), 1 if M < 56 else 2, 4.6, .5, W)
    for k in range(B // 2): _twigs(A, cx, cy, t0 + 2.4 * k + .4, r0 * R.uniform(.30, .45), 1.2, 0, 0, .5, W)          # short ones over the hub
    _leaves(A, W, L, wide, shape, lambda x, y: math.hypot(x - cx, y - cy) < r0, a['leaves'], .12, a['fruit'], droop=droop); return A.finish()


def _sprig(A, a, shape, wide, droop=0.0):
    """one bough across the picture, its foot in the corner, a little off the diagonal"""
    R, w, h = A.R, A.w, A.h; M = min(w, h); L = max(5.0, a['leaf'] * M); t = math.atan2(-h, w); W = []; D = math.hypot(w, h); g = 2.6; b = R.uniform(-.16, .16); _twigs(A, 0, h, t + b, D * .84, max(2.2, M * .026), 1 if M < 56 else 2, max(3.0, a['twigs']), .22, W); P0 = W[0][0]
    W = W[:1] + [q for q in W[1:] if all(2 < x < w - 2 and 2 < y < h - 2 for x, y in q[0])]
    _leaves(A, W, L, wide, shape, lambda x, y: g < x < w - g and g < y < h - g, a['leaves'] * .80, .22, a['fruit'], a.get('blooms', 0), droop); _corner(A, P0); return A.finish()


def _sprig_full(A, a, shape='oval', wide=.55):
    """twigs fanned out of the corner in layers, the back ones dark, the front ones lit, inside an uneven oval along the diagonal: no straight edge, no cut twig. hang: the leaves droop"""
    R, w, h = A.R, A.w, A.h; M = min(w, h); L = max(5.0, a['leaf'] * M); t = math.atan2(-h, w); D = math.hypot(w, h); n = max(2, int(a['layers'])); Q = [R.uniform(-.10, .10) for _ in range(24)]
    def ok(x, y, less=0.0):
        d, c = (x / w + 1 - y / h) / 2 - .50, (x / w - 1 + y / h) / 2; return (abs(d) / .415) ** 2 + (abs(c) / .385) ** 2 < (1 - less + Q[int((math.atan2(c, d) / TAU + .5) * 23.9)]) and 1.5 < x < w - 1.5 and 1.5 < y < h - 1.5 or d < -.30 and abs(c) < .10
    for i in range(n):
        z = i / float(n - 1); f = 0 if i == n - 1 else (-1 if i % 2 else 1) * R.uniform(.20, .50); W = []; _twigs(A, 0, h, t + f, D * (.88 - .35 * abs(f)), max(2.0, M * .022), 1 if M < 56 else 2, max(3.0, a['twigs']), .18, W); V = []
        for q in W:
            P = q[0]
            while len(P) > 2 and not ok(P[-1][0], P[-1][1], .25): P = P[:-1]
            if q is W[0] or all(ok(x, y, .15) for x, y in P): V.append((P,) + tuple(q[1:]))
        _leaves(A, V, L, wide, shape, ok, a['leaves'], .10, 0, 0, a['hang'], (.08 + .20 * z, .40 + .34 * z))
    _corner(A, A.path(0, h, t, D * .2, n=2)); return A.finish()


def _leaf_pad(A, a, shape='oval', wide=.55):
    """a loose pad of small leaves: bunches side by side in an uneven round, dark leaves behind, lit ones in front, a few holes, and an edge that thins out along small twigs (fringe: how many). light: the whole pad brighter (its top) or darker (its underside)"""
    R, M = A.R, min(A.w, A.h); cx, cy = A.w / 2.0, A.h / 2.0; L = max(4.6, a['leaf'] * M); n = max(4, int(a['bunches'])); B = []; g = a['light']; f = R.random() * TAU
    for k in range(n): t = f + 2.39996 * k; q = M * .20 * math.sqrt((k + .35) / n) * R.uniform(.78, 1.22); B.append((cx + q * math.cos(t), cy + q * math.sin(t) * R.uniform(.86, 1.0), R.uniform(-.09, .09)))
    for x, y, o in B: A.line([(cx, cy), ((cx + x) / 2 + R.uniform(-3, 3), (cy + y) / 2 + R.uniform(-3, 3)), (x, y)], max(1.0, M * .010), .8, A.wood(.32))
    for k in range(int(a['fringe'])):                                                     # the edge: twigs of uneven length past the bunches, their leaves fewer and smaller to the tip
        t = TAU * (k + R.uniform(-.45, .45)) / a['fringe']; far = M * (.27 + .15 * R.random()); x0, y0 = cx + M * .16 * math.cos(t), cy + M * .16 * math.sin(t); P = A.path(x0, y0, t + R.uniform(-.25, .25), far - M * .16, R.uniform(-.5, .5), n=6); A.line(P, max(1.0, M * .009), .7, A.wood(.36)); c = 3 + int((far / M - .20) * 22)
        for i in range(c):
            u = .30 + .70 * i / max(1, c - 1); v = u * (len(P) - 1); g0 = min(len(P) - 2, int(v)); bx = P[g0][0] + (P[g0 + 1][0] - P[g0][0]) * (v - g0); by = P[g0][1] + (P[g0 + 1][1] - P[g0][1]) * (v - g0); h = math.atan2(P[g0 + 1][1] - P[g0][1], P[g0 + 1][0] - P[g0][0]) + (0 if i == c - 1 else (.75 if i % 2 else -.75) + R.uniform(-.25, .25)); l = L * (.92 - .42 * u) * R.uniform(.85, 1.1)
            if math.hypot(bx + l * math.cos(h) - cx, by + l * math.sin(h) - cy) > M * .43: l *= .6
            if math.hypot(bx + l * math.cos(h) - cx, by + l * math.sin(h) - cy) > M * .43: continue
            A.blade(bx, by, h, l, max(1.8, l * wide), min(.95, max(.03, R.uniform(.30, .62) * (.55 + .9 * g))), shape, bend=R.uniform(-.25, .25), rim=.28, rib=.2, half=.16, slope=.26, alt=.6 * R.random() ** 2)
    rb = M * .42 / math.sqrt(n) * .62; m = max(5, int(a['leaves'] * 9))
    for lay, (many, out, lo, hi) in enumerate(((1.1, 1.15, .05, .16), (1.3, 1.0, .24, .42), (.75, .62, .50, .80))):
        if lay == 2:                                                                      # the wood that carries them, seen between the leaves
            for k in range(int(a['twigs'])):
                t = f + TAU * (k + R.uniform(-.3, .3)) / a['twigs']; P = A.path(cx, cy, t, M * R.uniform(.28, .37), R.uniform(-.7, .7), n=6); A.line([(x + 1, y + 1.2) for x, y in P], max(1.8, M * .020), 1.0, A.wood(.12)); A.line(P, max(1.4, M * .016), .8, A.wood(.62))
                for i in (2, 4): x, y = P[i]; e = math.atan2(P[i][1] - P[i - 1][1], P[i][0] - P[i - 1][0]) + (.7 if (i + k) % 4 else -.7); A.line([(x, y), (x + M * .11 * math.cos(e), y + M * .11 * math.sin(e))], max(1.1, M * .010), .7, A.wood(.56))
        for x, y, o in sorted(B, key=lambda q: -math.hypot(q[0] - cx, q[1] - cy)):
            for j in range(max(3, int(m * many))):
                t = R.random() * TAU; q = rb * out * math.sqrt(R.random()); bx, by = x + q * math.cos(t), y + q * math.sin(t); h = math.atan2(by - cy, bx - cx) * 1.0 + R.uniform(-1.0, 1.0) if R.random() < .6 else t + R.uniform(-.7, .7); l = L * R.uniform(.80, 1.2)
                if math.hypot(bx + l * math.cos(h) - cx, by + l * math.sin(h) - cy) > M * (.35 if lay else .31): continue
                A.blade(bx, by, h, l, max(1.9, l * wide), min(.95, max(.03, R.uniform(lo, hi) * (.55 + .9 * g) + o)), shape, bend=R.uniform(-.25, .25), rim=.30 if lay else 0, rib=.2 if lay else 0, half=.16 if lay else .03, slope=.26, alt=.6 * R.random() ** 2)
    return A.finish()


def _corner(A, P, col=None):
    """the opaque foot in the corner"""
    q = max(2.6, min(A.w, A.h) * .035); A.line([(-2, A.h + 2), P[1]], q, max(1.6, q * .6), col or A.wood(.5)); A.poly([(0, A.h), (q * 1.3, A.h), (0, A.h - q * 1.3)], col or A.wood(.42))


def _whorl(A, a):
    """flat boughs in two layers, each a stem with needled side twigs, dark where they meet"""
    R, M = A.R, min(A.w, A.h); cx, cy, r0 = _hub(A); n = max(5, a['boughs'])
    for lay, (size, tone, turn) in enumerate(((1.0, .0, 0), (.62, .10, .5))):
        for k in range(n):
            t = TAU * (k + turn + R.uniform(-.18, .18)) / n; L = r0 * .95 * size * (1 if k % 3 == 0 else R.uniform(.74, .95)); _bough(A, cx, cy, t, L, R.uniform(-.25, .25), max(4, int(L / 4.6)), .36 if lay == 0 else .44, tone)
    A.dot(cx, cy, max(1.6, M * .02), A.wood(.15)); return A.finish(sharp=95, grain=.30)


def _bough(A, x, y, t, L, bend, pairs, wide=.30, lift=0.0, inside=None):
    """a stem hidden under side twigs, each a brush of single needles: near black at the stem, pale at the twigs' ends. The needles' ends are the outline"""
    R = A.R; g = _tones(A.pal, 'needle', deep=.6); P = A.path(x, y, t, L * .95, bend, n=pairs); K = []; ok = inside or (lambda x, y: True)
    for k in range(pairs + 1):
        u = k / float(pairs); q = L * wide * (math.sin(math.pi * (.22 + .70 * u)) ** .8) * (1.2 if k % 4 == 1 else 1)
        for sg in (-1, 1): K.append((P[k], t + bend * u + sg * R.uniform(.62, 1.0) * (1 - .35 * u), max(4.0, q * R.uniform(.60, 1.15)), u))
    K.append((P[-1], t + bend, max(4.0, L * .07), 1.0)); N = max(3.2, L * .045)
    for (px, py), f, q, u in K:                                                            # the shade under it
        if not A.gone() and ok(px + math.cos(f) * q * .8, py + math.sin(f) * q * .8): A.blade(px, py, f, q * .82, N * 1.15, .07, 'lance', rim=0, half=0, slope=0)
    A.line(P, max(1.5, L * .026), 1.0, A.wood(.16))
    for (px, py), f, q, u in K:
        while q > 3 and not ok(px + math.cos(f) * q, py + math.sin(f) * q): q *= .85
        if A.gone(): A.wooden([(px, py), (px + math.cos(f) * q * .8, py + math.sin(f) * q * .8)], 1.2, 1.0, .5); continue
        z = R.uniform(-.08, .08); m = max(3, int(q / 1.15)); A.line([(px, py), (px + math.cos(f) * q * .7, py + math.sin(f) * q * .7)], 1.1, 1.0, A.wood(.22))
        for j in range(m):                                                                 # needles left and right by turns, the last ones straight on
            v = (j + R.random() * .6) / m; bx, by = px + math.cos(f) * q * v, py + math.sin(f) * q * v; s = (1 if j % 2 else -1) * R.uniform(.45, .95) * (1 - .6 * v); n = N * R.uniform(.65, 1.15); e = bx + math.cos(f + s) * n, by + math.sin(f + s) * n
            if ok(*e): A.line([(bx, by), e], 1.25, 1.0, _mix(g(.21 + lift + .42 * v + .28 * u + z + R.uniform(-.13, .13)), A.pal['needle_alt'], .35 * R.random() ** 2))


def _needles(A, a):
    w, h = A.w, A.h; g = 1.2; t = math.atan2(-h, w); D = math.hypot(w, h); b = A.R.uniform(-.16, .16); _bough(A, 0, h, t - b / 2, D * .93, b, max(6, int(a['twigs'] * min(1, D / 100))), .40, .0, lambda x, y: g < x < w - g and g < y < h - g); _corner(A, A.path(0, h, t - b / 2, D * .2, n=2), A.wood(.25)); return A.finish(sharp=95, grain=.30)


def _needles_dense(A, a):
    """boughs laid from the back (dark) to the front (pale), fanned out of the corner; the thick of them stops well inside the picture, and thin sprigs run on past it to uneven lengths, so that no edge is straight or hard"""
    w, h, R = A.w, A.h, A.R; t = math.atan2(-h, w); D = math.hypot(w, h); n = max(5, int(a['boughs'])); Q = [R.uniform(.01, .07) + .13 * R.random() ** 2 for _ in range(64)]
    def ok(x, y, m=0.0):                                                                   # m: how far the thick part keeps off the two outer edges
        k = lambda z, o: Q[int(_clip(z) * 15.9) + o] + (m if o in (16, 32) else 0)
        return w * k(y / h, 0) * _clip(1.6 - 1.6 * y / h) + 1.2 < x < w - w * k(y / h, 16) and h * k(x / w, 32) < y < h - 1.2 - h * k(x / w, 48) * _clip(1.6 * x / w)
    core = lambda x, y: ok(x, y, .13); N = int(a['fringe'])
    for i in range(N):                                                                     # the sprigs: narrow, each its own length
        f = (i + R.uniform(.1, .9)) / N * 1.7 - .85; s = R.uniform(.34, .50) * (1 - .25 * abs(f)); x, y = math.cos(t + f * .75) * D * s, h + math.sin(t + f * .75) * D * s; d = t + f + R.uniform(-.2, .2); L = D * R.uniform(.34, .60)
        while L > D * .1 and not ok(x + math.cos(d) * L, y + math.sin(d) * L): L *= .95
        _bough(A, x, y, d, L, R.uniform(-.2, .2), max(5, int(L / 7)), .17, R.uniform(-.06, .06), ok)
    for i in range(n):
        if i == int(n * .55):                                                              # the wood that carries them, seen between the boughs
            for k in range(int(a['twigs'])):
                e = t + ((k + R.uniform(.2, .8)) / a['twigs'] - .5) * 1.25; P = A.path(0, h, e, D * R.uniform(.48, .64), R.choice((-1, 1)) * R.uniform(.35, .75), n=8); P = [q for q in P if core(*q)] or P[:2]
                if len(P) > 1: A.line([(u + 1, v + 1.2) for u, v in P], max(1.5, D * .010), 1.0, A.wood(.08)); A.line(P, max(1.1, D * .007), .8, A.wood(.48))
        z = i / float(n - 1); f = ((i * .618) % 1 - .5) * 1.9 * (1 - .55 * z); s = R.uniform(0, .42) * (1 - .4 * z); L = D * (.98 - s) / (1 + .55 * abs(f)); x, y = math.cos(t + f * .4) * D * s, h + math.sin(t + f * .4) * D * s
        while L > D * .2 and not core(x + math.cos(t + f) * L * 1.02, y + math.sin(t + f) * L * 1.02): L *= .94
        _bough(A, x, y, t + f, L, R.uniform(-.1, .1), max(6, int(L / 9)), .34, -.16 + .22 * z, core)
    _corner(A, A.path(0, h, t, D * .2, n=2), A.wood(.2)); return A.finish(sharp=95, grain=.30)


def _pine(A, a):
    R, M = A.R, min(A.w, A.h); cx, cy, r0 = _hub(A); n = a['boughs']; ends = []
    for k in range(n): A.grown(cx, cy, TAU * (k + R.uniform(-.25, .25)) / n, r0 * .44, max(1.4, M * .02), 1, .50, .9, .3, .5, ends)
    for k in range(n): t = TAU * (k + R.random()) / n; z = r0 * (.12 if k % 2 else .42); ends.append((cx + z * math.cos(t), cy + z * math.sin(t), t))
    ends.sort(key=lambda e: -math.hypot(e[0] - cx, e[1] - cy)); q = max(8.0, r0 * .34)
    for lay in (0, 1):
        for x, y, t in ends:
            s = math.hypot(x - cx, y - cy) / r0; k = min(1, max(.35, (1.02 - s) * r0 / q + .1))
            for j in range(22):
                if A.gone(): continue
                f = (j / 21.0 - .5) * 4.4; z = q * (1 - .13 * abs(f)) * R.uniform(.8, 1.12) * (k if abs(f) < 1.4 else 1); c = _tones(A.pal, 'needle', deep=.6)((.16 if lay == 0 else .66 - .22 * s) + R.uniform(-.16, .16)); A.line([(x, y), (x + z * math.cos(t + f), y + z * math.sin(t + f))], 1.4 if lay == 0 else 1.1, 1.0, _mix(c, A.pal['needle_alt'], .3 * R.random()))
    return A.finish(soft=.35, sharp=125)


def _skeleton(A, a):
    M = min(A.w, A.h); cx, cy, r0 = _hub(A); n = a['boughs']; R = A.R
    for k in range(n): A.grown(cx, cy, TAU * (k + R.uniform(-.25, .25)) / n, r0 * R.uniform(.40, .50), max(1.9, M * .030), 2, .60, .75, .7, .55)
    A.dot(cx, cy, max(2, M * .025), A.wood(.4)); return A.finish(sharp=70, grain=.2)


def _tussock(A, a):
    R, M = A.R, min(A.w, A.h); cx, cy, r0 = _hub(A); n = a['blades']; g = _tones(A.pal, 'leaf')
    for k in range(n):
        u = k / float(n); t = 2.39996 * k + R.uniform(-.3, .3); L = r0 * (1.02 - .55 * u) * R.uniform(.78, 1.05); s = r0 * .07 * R.random(); dry = R.random() < a['dry']
        A.blade(cx + s * math.cos(t), cy + s * math.sin(t), t, L, max(2.6, M * .031), .37 + .36 * u + R.uniform(-.12, .12), 'blade', bend=R.uniform(-.5, .5), rim=.35, slope=.62, half=.10, ramp=_ramp([g(0), g(.3), _mix(g(.6), A.pal['straw'], .7), A.pal['straw']]) if dry else g, alt=.4 * R.random())
    return A.finish(sharp=0, grain=.12)


def _rosette(A, a):
    M = min(A.w, A.h); cx, cy, r0 = _hub(A); R = A.R; n = a['leaves']
    for lay in (0, 1):
        for k in range(n):
            t = TAU * (k + .5 * lay + R.uniform(-.15, .15)) / n; L = r0 * (1.0 if lay == 0 else .70) * R.uniform(.88, 1.03); W = L * R.uniform(.34, .42); P = A.blade(cx, cy, t, L, W, (.36 if lay == 0 else .56) + R.uniform(-.06, .06), 'oval', bend=R.uniform(-.35, .35), slope=.5, half=.09, rib=.28, alt=.3 * R.random())
            _veins(A, P, W, t, 4, (.36 if lay == 0 else .56) + .12)
    A.dot(cx, cy, r0 * .07, A.leaf(.08)); return A.finish(sharp=60, grain=.18)


def _veins(A, P, W, t, n, tone):
    for k in range(1, n + 1):
        u = k / (n + 1.0) * (len(P) - 1); i = int(u); f = u - i; x, y = (P[i][j] + (P[min(i + 1, len(P) - 1)][j] - P[i][j]) * f for j in (0, 1)); z = W * .40 * math.sin(math.pi * min(.95, .15 + .8 * k / (n + 1.0)))
        if z > 3:
            for sg in (-1, 1): A.line([(x, y), (x + z * math.cos(t + sg * .85), y + z * math.sin(t + sg * .85))], 1.05, .8, A.leaf(tone))


def _bloom(A, x, y, r, petals, squash=1.0, turn=None, tone=1.0):
    """one blossom: petals with a darker foot, a rim, a dotted eye"""
    R = A.R; t0 = R.random() * TAU if turn is None else turn; p = _mix((0, 0, 0), A.pal['petal'], tone); ramp = _ramp([_mix(p, (0, 0, 0), .72), _mix(p, (0, 0, 0), .42), p, _mix(p, (255, 250, 240), .42)])
    for k in sorted(range(petals), key=lambda k: (k % 2, k)):
        t = t0 + TAU * k / petals + R.uniform(-.1, .1); c, s = math.cos(t), math.sin(t) * squash; L = r * math.hypot(c, s) * R.uniform(.92, 1.08); A.blade(x, y, math.atan2(s, c), L, r * 3.6 / petals * (.6 + .4 * squash), .62 + (.08 if s < 0 else -.06) + R.uniform(-.06, .06), 'petal', ramp=ramp, rim=.55, slope=.55, half=.05)
    q = max(1.3, r * .27); A.dot(x, y, q + .5, _mix(A.pal['eye'], (0, 0, 0), .6), squash); A.dot(x, y, q, A.pal['eye'], squash); A.dot(x - q * .25, y - q * .3, q * .45, _mix(A.pal['eye'], (255, 255, 230), .4), squash)


def _flowers(A, a):
    R, M = A.R, min(A.w, A.h); cx, cy, r0 = _hub(A); L = max(7.0, .12 * M); q = max(5.0, a['bloom'] * M); n = max(3, int(a['blooms'] * min(1, a['bloom'] * M / q) ** 2 + .5)); Q = []
    for lay in (0, 1):
        for k in range(46):
            s = math.sqrt((46 - k) / 46.0); t = 2.39996 * k + R.uniform(-.3, .3); r = min(s * r0, r0 - L * .9)
            if not A.gone(): A.blade(cx + r * math.cos(t), cy + r * math.sin(t), t + R.uniform(-1.2, 1.2), L * R.uniform(.8, 1.2), L * .36, (.10 if lay == 0 else .50 - .15 * s) + R.uniform(-.1, .1), 'lance', rim=.5 * lay, alt=.4 * R.random())
    for k in range(n):
        s = math.sqrt((k + .4) / n); t = 2.39996 * k + 1.1 + R.uniform(-.25, .25); r = min(s * r0, r0 - q); Q.append((s, cx + r * math.cos(t), cy + r * math.sin(t)))
    for s, x, y in sorted(Q, reverse=True):
        if not (A.traits['bare'] and R.random() < A.traits['bare'] * .5): z = q * R.uniform(.72, 1.12); A.dot(x + .8, y + 1.0, z * .72, A.leaf(.03)); _bloom(A, x, y, z, a['petals'], R.uniform(.68, 1), tone=1 - .18 * s)
    return A.finish()


def _runner(A, P, L, step, tone, last=True):
    """heart leaves left and right of a runner"""
    R = A.R; A.wooden(P, 1.5, 1.05, .45); n = len(P) - 1
    for lay in (0, 1):
        for k in range(n):
            (x, y), (x1, y1) = P[k], P[k + 1]; t = math.atan2(y1 - y, x1 - x); m = max(1, int(math.hypot(x1 - x, y1 - y) / step + .5))
            for j in range(m):
                if A.gone(): continue
                f = (j + R.random()) / m; sg = 1 if (k * m + j) % 2 else -1; z = L * R.uniform(.7, 1.15); A.blade(x + (x1 - x) * f, y + (y1 - y) * f, t + sg * R.uniform(.7, 1.5) * (1.35 if lay == 0 else 1), z * (1.1 if lay == 0 else 1), z * .92, (R.uniform(.03, .16) if lay == 0 else tone + R.uniform(-.14, .14)), 'ivy', rim=.6 * lay, rib=.24 if lay else None, alt=.45 * R.random() ** 2, half=.10)


def _ivy(A, a):
    R, M = A.R, min(A.w, A.h); cx, cy, r0 = _hub(A); L = max(7.0, a['leaf'] * M); n = max(4, int(a['runners'] * min(1, a['leaf'] * M / L)))
    for k in range(n):
        t = TAU * (k + R.uniform(-.25, .25)) / n; q = r0 * (R.uniform(.90, 1.0) if k % 2 else R.uniform(.62, .95)) - L * .5; P = A.path(cx, cy, t, q, R.uniform(-.8, .8), n=4); _runner(A, P, L, L * .62, .50)
        if k % 2: x, y = P[2]; _runner(A, A.path(x, y, t + R.choice((-1, 1)) * R.uniform(.5, .9), q * .42, R.uniform(-.4, .4), n=2), L * .9, L * .50, .56)
    return A.finish()


def _moss(A, a):
    from PIL import Image
    w, h, R = A.w, A.h, A.R; G = _polar(w, h); n = _noise(R, w, h, 5, 5, 4, (False, False), .6); T, g = _noise(R, w, h, w / 3.2, h / 3.2, 2, (False, False), .7), _noise(R, w, h, w / 1.3, h / 1.3, 1, (False, False)); T = _level([t + .55 * (k - .5) for t, k in zip(_lit(w, h, T, .3), g)], .02, .98)
    m = A.pal['moss']; ramp = _ramp([_mix(m, (0, 0, 0), .80), _mix(m, (0, 0, 0), .42), m, _mix(m, A.pal['leaf_light'], .75)]); s = A.traits['snow']; out = []
    for (x, y, r, t), k, q in zip(G, n, T):
        f = 1.1 * (.62 - r) + .85 * (k - .5) - 2 * max(0, r - .72); al = _step(-.05, .10, f + .20 * (q - .5)); c = ramp(q * .80 + .30 * _clip(f * 2.2) - .10)
        if s: c = _mix(c, A.pal['snow'], _step(.45, .6, q * .6 + .6 * (k - .5) + s * .6))
        out.append(c + ((int(255 * al) if .06 < al < .96 else 255 if al >= .96 else 0),))
    im = Image.new('RGBA', (w, h)); im.putdata(out); return matte(im)


def _litter(A, a):
    R, M = A.R, min(A.w, A.h); cx, cy, r0 = _hub(A); L = max(7.0, .115 * M); n = max(12, int(a['bits'] * min(1, .115 * M / L) ** 2)); brown = [_ramp([_mix(c, (0, 0, 0), .75), _mix(c, (0, 0, 0), .4), c, _mix(c, A.pal['straw'], .7)]) for c in (A.pal['leaf_alt'], _mix(A.pal['leaf_alt'], A.pal['soil'], .6), _mix(A.pal['straw'], A.pal['soil'], .35), A.pal['leaf'])]
    for k in range(n):
        s = math.sqrt(1 - k / float(n)) * R.uniform(.85, 1); t = 2.39996 * k + R.uniform(-.6, .6); r = min(s * r0, r0 - L * .5); x, y, q = cx + r * math.cos(t), cy + r * math.sin(t), R.random() * TAU; z = L * R.uniform(.7, 1.2); x -= z / 2 * math.cos(q); y -= z / 2 * math.sin(q)
        if k % 9 == 4: A.wooden(A.path(x, y, q, z * 1.2, R.uniform(-.5, .5), n=3), 1.6, 1.1, .5)
        elif k % 4 == 1: A.line([(x, y), (x + z * math.cos(q), y + z * math.sin(q))], 1.2, 1.0, brown[2](R.uniform(.3, .8)))
        else: A.blade(x, y, q, z, z * .52, R.uniform(.32, .72), R.choice(('oval', 'oval', 'lobed')), bend=R.uniform(-.7, .7), ramp=R.choice(brown), rim=.5, rib=.10, half=.08)
    return A.finish()


def _stone_shape(A, x, y, r, tone, ramp):
    """a rounded pebble: a dark contact, its body, a paler top set off to the upper left"""
    R = A.R; n = 9; t0 = R.random() * TAU; K = [R.uniform(.80, 1.08) for _ in range(n)]; sq = R.uniform(.70, 1.0); tw = R.random() * math.pi
    def ring(k, dx, dy):
        out = []
        for i in range(n): t = t0 + TAU * i / n; u, v = math.cos(t) * r * K[i] * k, math.sin(t) * r * K[i] * k * sq; out.append((x + dx + u * math.cos(tw) - v * math.sin(tw), y + dy + u * math.sin(tw) + v * math.cos(tw)))
        return out
    A.poly(ring(1.0, .35, .6) if r < 5 else ring(1.05, .6, 1.0), ramp(.05)); A.poly(ring(1.0, 0, 0), ramp(tone - .16)); A.poly(ring(.80, -r * .08, -r * .10), ramp(tone + .02)); A.poly(ring(.50, -r * .16, -r * .20), ramp(tone + .2))


def _pebbles(A, a):
    R, M = A.R, min(A.w, A.h); cx, cy, r0 = _hub(A); ramp = _tones(A.pal, 'stone'); n = a['stones']; Q = []
    for k in range(n):                                                                    # few big, more middling, many small, each clear of the others
        q = max(1.9, M * (.085 if k < n * .12 else .052 if k < n * .4 else .028) * R.uniform(.8, 1.2))
        for _ in range(40):
            s, t = r0 * math.sqrt(R.random()), R.random() * TAU; s = min(s, r0 - q); x, y = cx + s * math.cos(t), cy + s * math.sin(t)
            if all(math.hypot(x - u, y - v) > (q + z) * .92 for u, v, z in Q): Q.append((x, y, q)); break
    for x, y, q in Q: _stone_shape(A, x, y, q, R.uniform(.42, .72), ramp)
    return A.finish()


def _root(A, x=None, w=None, col=None):
    """the opaque foot every spray stands on"""
    x = A.w / 2.0 if x is None else x; A.line([(x, A.h + 2), (x, A.h * .955)], w or max(2.2, A.w * .05), w or max(2.2, A.w * .05), col or A.wood(.5))


def _spray(A, a):
    R, w, h = A.R, A.w, A.h; L = max(5.0, a['leaf'] * h * .85); W = []; _twigs(A, w / 2.0, h, UP + R.uniform(-.06, .06), h * .90, max(1.8, w * .035), 1, a['leaves'] * .7, .25, W); W = [q for q in W if all(0 < x < w and y > 0 for x, y in q[0][:-1])]
    _leaves(A, W, L, .50, 'oval', lambda x, y: 1.5 < x < w - 1.5 and y > 1.5, 1.0); _root(A); return A.finish()


def _bough1(A, a): w = A.w; _bough(A, w / 2.0, A.h * .99, UP, A.h * .95, A.R.uniform(-.10, .10), max(6, int(A.h / 7)), .50 * w / A.h * 1.35, 0, lambda x, y: 1 < x < w - 1 and y > 1); _root(A, col=A.wood(.3)); return A.finish(sharp=95, grain=.30)


def _feather(A, a, shape, lean, fat, top, base, droop):
    """a midrib with thin leaflets in pairs, a texel or two wide and clear between: a shadow line under each, dark at the rib, light at the ends. top, base: how long the leaflets are
    at the tip and at the foot against the longest"""
    R, w, h = A.R, A.w, A.h; n = min(a['pairs'], max(5, int(h / 3.1))); b = R.uniform(-.10, .10); P = A.path(w / 2.0, h, UP - b / 2, h * .955, b, n=n + 2); step = h * .955 / (n + 2); W = max(1.35, step * fat); D = _mix(A.leaf(.05), (0, 0, 0), .1)
    one = R.random()
    for lay in (0, 1):                                                                    # the same leaflets twice: their shade, then themselves
        R.seed(one)
        for k in range(1, n + 2):
            u = k / float(n + 1); s = (base + (1 - base) * _step(0, .32, u)) * (1 - (1 - top) * _step(.35, 1.0, u)); x, y = P[k]; hub = _step(0, .30, u)
            for sg in (-1, 1):
                if A.traits['bare'] and R.random() < A.traits['bare'] * .5: continue
                q = lean[0] + (lean[1] - lean[0]) * u + R.uniform(-.05, .05); L = w * .475 * s / math.sin(q) * R.uniform(.90, 1.04); L = min(L, y / max(.15, math.cos(q)) - 1); v = .34 + .16 * hub + .18 * u + (.06 if sg < 0 else -.05) + R.uniform(-.07, .07); alt = .3 * R.random()
                if lay == 0: E = A.path(x, y + W * .5, UP + sg * q, L * .55, -sg * droop * .5, n=3); A.line(E, W * .9, 1.0, D)
                else: A.blade(x, y, UP + sg * q, L, W, v, shape, bend=-sg * droop, rim=0, half=.03, slope=.50, alt=alt)
    A.line(P[:-1], max(1.7, w * .03) + .6, 1.0, A.leaf(.10)); A.line(P[:-1], max(1.2, w * .02), .9, _mix(A.leaf(.62), A.pal['straw'], .3)); _root(A, col=_mix(A.leaf(.25), A.pal['twig'], .6)); return A.finish(sharp=25, grain=.10, soft=.5)


def _leaf(A, a):
    w, h = A.w, A.h; W = min(w * .90, h * .62); y = h * .88; P = A.blade(w / 2.0, y, UP, y - 1, W, .46, 'round', rim=1.0, half=.08, slope=.34); _veins(A, [(x, y + h * .022) for x, y in P], W * 1.05, UP, a['veins'], .28); _veins(A, P, W * 1.12, UP, a['veins'], .78); A.line(P[:-1], max(1.8, W * .055), 1.0, A.leaf(.86)); _root(A, col=A.leaf(.6)); A.line([(w / 2.0, h + 1), (w / 2.0, y - 2)], max(2.2, w * .05), max(2.2, w * .05), A.leaf(.6)); return A.finish(sharp=50, grain=.18)


def _blades(A, a):
    R, w, h = A.R, A.w, A.h; n = max(4, min(a['blades'], int(w * a['spread'] / 3.0))); W = max(1.5, max(2.4, min(w * .04, h * .032)) * a['fine']); g = _tones(A.pal, 'leaf')
    for k in sorted(range(n), key=lambda k: (k * 7) % 3):
        lay = (k * 7) % 3; x = w / 2.0 + w * a['spread'] * ((k + R.uniform(.1, .9)) / n - .5) * .92; f = (x - w / 2.0) / w; L = h * (.98 - .20 * lay) * R.uniform(.62, 1.0) * (1 - .5 * f * f); dry = R.random() < a['dry']
        t = UP + f * .45 + R.uniform(-.13, .13); b = R.uniform(.1, .75) * (1 if R.random() < .5 + f else -1); t, b = A.kept(x, h, t, L, b); A.blade(x, h + 1, t, L, W * R.uniform(.8, 1.2), .39 + .16 * lay + R.uniform(-.12, .12), 'blade', bend=b, rim=.4, slope=.85, half=.06, ramp=_ramp([g(0), g(.3), _mix(g(.6), A.pal['straw'], .7), _mix(A.pal['straw'], (255, 255, 240), .12)]) if dry else g, alt=.35 * R.random())
    _root(A, w=max(3, w * .06), col=g(.3)); return A.finish(sharp=60, grain=.15)


def _seedgrass(A, a):
    """fine blades low down and thin stalks over them, each ending in a loose nodding plume of seeds"""
    R, w, h = A.R, A.w, A.h; g = _tones(A.pal, 'leaf'); W = max(1.5, max(2.2, min(w * .032, h * .026)) * a['fine']); n = a['blades']; m = a['heads']; sd = _ramp([_mix(A.pal['straw'], (0, 0, 0), .55), A.pal['straw'], _mix(A.pal['straw'], (255, 250, 230), .35)])
    for k in sorted(range(n), key=lambda k: (k * 7) % 3):
        lay = (k * 7) % 3; f = (k + R.uniform(.1, .9)) / n - .5; x = w / 2.0 + w * .64 * f; t, b = A.kept(x, h, UP + f * .7 + R.uniform(-.1, .1), h * R.uniform(.42, .72), f * 1.2); A.blade(x, h + 1, t, h * R.uniform(.42, .72), W, .38 + .16 * lay + R.uniform(-.1, .1), 'blade', bend=b, rim=.35, slope=.8, half=.06, ramp=_ramp([g(0), g(.35), _mix(g(.6), A.pal['straw'], .6), A.pal['straw']]) if R.random() < a['dry'] else g, alt=.3 * R.random())
    for k in range(m):
        f = (k + R.uniform(.25, .75)) / m - .5; x = w / 2.0 + w * .44 * f; L = h * R.uniform(.74, .95); t, b = A.kept(x, h, UP + f * .55, L, f * .9 + R.uniform(-.15, .15)); P = A.path(x, h + 1, t, L, b, n=12); A.line(P, 1.8, 1.3, _mix(g(.2), A.pal['straw'], .25)); A.line(P, 1.1, .8, _mix(g(.7), A.pal['straw'], .5)); q = max(2.8, min(w * .040, h * .042) * (.45 + .55 * a['fine']))
        for j in range(16):
            u = .66 + .34 * j / 15.0; i = min(len(P) - 2, int(u * (len(P) - 1))); v = u * (len(P) - 1) - i; px, py = P[i][0] + (P[i + 1][0] - P[i][0]) * v, P[i][1] + (P[i + 1][1] - P[i][1]) * v; e = math.atan2(P[i + 1][1] - P[i][1], P[i + 1][0] - P[i][0]); z = 1 - .55 * (j / 15.0)
            A.blade(px, py, e + (.80 if j % 2 else -.80) * z + R.uniform(-.25, .25), q * (.9 + z) * .72, max(1.5, q * .30), .35 + .4 * j / 15.0 + R.uniform(-.12, .12), 'oval', rim=.4, half=.14, ramp=sd)
    _root(A, w=max(3, w * .06), col=g(.3)); return A.finish(sharp=40, grain=.10)


def _lily_pad(A, a):
    """a floating leaf from above: round, a notch to the middle, the rim a little raised and lit, veins from the hub"""
    R, M = A.R, min(A.w, A.h); cx, cy = A.w / 2.0, A.h / 2.0; r0 = M * .412; g = A.leaf; t0 = a['turn'] * TAU; w0 = a['notch'] * .5; N = 40; T = [t0 + w0 + (TAU - 2 * w0) * k / N for k in range(N + 1)]; q = [R.uniform(-1, 1) for _ in range(8)]
    e = [1 + .018 * math.sin(3 * t + q[0] * 3) + .012 * math.sin(7 * t + q[1] * 3) for t in T]; ring = lambda f: [(cx + r0 * f * z * math.cos(t), cy + r0 * f * z * math.sin(t)) for t, z in zip(T, e)]; hub = (cx + r0 * .05 * math.cos(t0 + math.pi), cy + r0 * .05 * math.sin(t0 + math.pi))
    for f, v in ((1, .12), (.965, .86), (.90, .60), (.80, .54), (.62, .50), (.42, .44), (.22, .36)): A.poly([hub] + ring(f), g(v))
    for k in range(a['veins'] * 2):                                                       # each field between two veins is a shallow trough: one side in the light, one in shade
        i, j = int(N * k / (a['veins'] * 2.0)), int(math.ceil(N * (k + 1) / (a['veins'] * 2.0)))
        for f, d in ((.92, 0), (.66, -.06), (.40, -.12)): A.poly([hub] + ring(f)[i:j + 1], g(_clip((.63 if k % 2 else .47) + d + .05 * q[k % 8])))
    for k in range(a['veins']):
        t = t0 + w0 + (TAU - 2 * w0) * (k + .5) / a['veins']; L = r0 * .90; P = [(hub[0] + L * u * math.cos(t + .05 * q[k % 8] * u), hub[1] + L * u * math.sin(t + .05 * q[k % 8] * u)) for u in (0, .35, .7, 1)]; A.line([(x + 1, y + 1.2) for x, y in P], 2.0, .9, g(.20)); A.line(P, 1.7, .8, g(.88))
        for s in (-1, 1): x, y = P[2]; A.line([(x, y), (x + r0 * .22 * math.cos(t + s * .42), y + r0 * .22 * math.sin(t + s * .42))], 1.2, .8, g(.62))
    for _ in range(int(a['spots'])): t = R.uniform(t0 + w0 + .2, t0 + TAU - w0 - .2); d = r0 * R.uniform(.45, .88); A.dot(cx + d * math.cos(t), cy + d * math.sin(t), M * R.uniform(.008, .022), _mix(g(.5), A.pal['leaf_alt'], .8))
    return A.finish(sharp=40, grain=.16)


def _lily(A, a):
    """a water lily's blossom from above: rings of pointed petals round a gold heart"""
    R, M = A.R, min(A.w, A.h); cx, cy = A.w / 2.0, A.h / 2.0; r0 = M * .42; c = A.pal['petal']; p = _ramp([_mix(c, (0, 0, 0), .62), _mix(c, (0, 0, 0), .32), c, _mix(c, (255, 255, 255), .45)]); n = a['petals']
    for lay, (z, v) in enumerate(((1, .42), (.84, .58), (.62, .74), (.40, .86))):
        for k in range(n - lay): t = TAU * (k + .5 * (lay % 2) + R.uniform(-.08, .08)) / (n - lay); L = r0 * z * R.uniform(.94, 1.02); A.blade(cx, cy, t, L, L * .40, v + R.uniform(-.05, .05), 'oval', ramp=p, rim=.5, half=.10, slope=.42)
    e = A.pal['eye']; A.dot(cx, cy, M * .07, _mix(e, (0, 0, 0), .45)); A.dot(cx, cy, M * .055, e)
    for k in range(9): t = TAU * k / 9; A.dot(cx + M * .05 * math.cos(t), cy + M * .05 * math.sin(t), M * .014, _mix(e, (255, 255, 230), .4))
    return A.finish(sharp=30, grain=.10)


def _reeds(A, a):
    R, w, h = A.R, A.w, A.h; g = _tones(A.pal, 'leaf'); n = a['blades'] + a['heads']; W = max(2.6, w * .06); H = set(int((j + .5) * n / max(1, a['heads'])) for j in range(a['heads'])); seed = _ramp([_mix(A.pal['seed'], (0, 0, 0), .7), A.pal['seed'], _mix(A.pal['seed'], A.pal['straw'], .6)])
    for k in sorted(range(n), key=lambda k: k in H):
        f = (k + R.uniform(.2, .8)) / n - .5; x = w / 2.0 + f * w * .50; t = UP + f * .32
        if k in H: L = h * R.uniform(.80, .93); P = A.path(x, h + 1, t, L, f * .15, n=8); A.line(P, 1.9, 1.5, g(.15)); A.line(P, 1.3, 1.1, g(.72)); q = max(1.6, w * .032); (x1, y1), (x0, y0) = P[-2], P[-4]; A.line([(x0, y0), (x1, y1)], q * 2 + 1, q * 2 + 1, seed(.05)); A.dot(x0, y0, q + .4, seed(.05)); A.dot(x1, y1, q + .4, seed(.05)); A.line([(x0, y0), (x1, y1)], q * 2, q * 2, seed(.38)); A.dot(x0, y0, q, seed(.34)); A.dot(x1, y1, q, seed(.42)); A.line([(x0 - q * .4, y0), (x1 - q * .4, y1)], q * .6, q * .6, seed(.68))
        else: L = h * R.uniform(.62, .97); t, b = A.kept(x, h, t + R.uniform(-.06, .06), L, f * R.uniform(0, .9)); A.blade(x, h + 1, t, L, W, .60 + R.uniform(-.16, .16), 'blade', bend=b, rim=.4, slope=.8, half=.18, alt=.4 * R.random())
    _root(A, w=max(3, w * .08), col=g(.3)); return A.finish(sharp=0, grain=.06)


def _blooms(A, a):
    R, w, h = A.R, A.w, A.h; n = a['stalks']; q = max(5.0, min(w * .19, h * .13)); g = A.leaf; K = []
    for k in range(n): f = (k + .5) / n - .5; K.append((w / 2.0 + f * w * .12, UP + f * .75 + R.uniform(-.05, .05), (h * (.93 - .30 * abs(f) * 2 - .10 * (k % 2)) - q), f))
    for x, t, L, f in K:
        P = A.path(x, h + 1, t, L, -f * .3, n=6); A.line(P, 2.3, 1.9, g(.12)); A.line(P, 1.5, 1.2, g(.62))
        for j in range(1, 5):
            for sg in (-1, 1):
                if A.gone(): continue
                l = max(7, h * .15) * (1.15 - j * .13); x0, y0 = P[j]; r = UP + sg * R.uniform(.7, 1.1); l = min(l, (w * .49 - abs(x0 - w / 2.0)) / abs(math.cos(r))); A.blade(x0, y0, r, l, l * .36, .28 + .09 * j + R.uniform(-.08, .08), 'lance', bend=sg * .5, rim=.6, rib=.2, alt=.3 * R.random())
    for x, t, L, f in sorted(K, key=lambda z: z[2]): e = A.path(x, h + 1, t, L, -f * .3, n=6)[-1]; x = min(w - q - 1, max(q + 1, e[0])); A.dot(x, e[1] + q * .3, q * .5, g(.3)); _bloom(A, x, e[1], q, a['petals'], .78)
    _root(A, col=g(.35)); return A.finish()


def _twig(A, a):
    w, h = A.w, A.h; R = A.R; W = max(2.4, w * .06); n = 9; f = R.random() * TAU; K = R.uniform(.05, .09); P = [(w / 2.0 + w * K * (math.sin(f + 5.0 * k / n) - math.sin(f)) + R.uniform(-.012, .012) * w * (k > 0), h - h * .84 * k / n) for k in range(n + 1)]; sg = R.choice((-1, 1))
    for k in range(2, n):
        sg = -sg if R.random() < .85 else sg; l = min(w * .32, h * .2) * (1.12 - .06 * k) * R.uniform(.7, 1.1); l = min(l, (w * .48 - abs(P[k][0] - w / 2.0)) / 1.45); A.grown(P[k][0], P[k][1], UP + sg * R.uniform(.55, 1.0), l, W * (.72 - .04 * k), 1 if k > n - 4 or R.random() < .6 else 2, .58, .75, .5)
    A.grown(P[-1][0], P[-1][1], UP, h * .07, W * .5, 1, .7, .8, .4); A.wooden(P, W, W * .45, .55); _root(A, w=max(2.4, w * .06)); return A.finish(sharp=70, grain=.2)


def _vine(A, a):
    w, h = A.w, A.h; R = A.R; L = max(8.0, min(a['leaf'] * w, h * .16)); n = 7; f = R.random() * TAU; P = [(w / 2.0 + w * .11 * math.sin(f + 4.6 * k / n) * min(1, k / 2.0), h - (h - L * .8) * k / n) for k in range(n + 1)]; _runner(A, P, L, L * .42, .58); _root(A); return A.finish()


# ------------------------------------------------------------------ the opaque ones: f(w, h, R, palette, args, traits) -> RGB
def _tinted(c, t, k):
    """c drawn toward the tint's hue, its own lightness kept"""
    y, z = c[0] * .3 + c[1] * .59 + c[2] * .11, max(1.0, t[0] * .3 + t[1] * .59 + t[2] * .11); return tuple(int(min(255, a + (b * y / z - a) * k) + .5) for a, b in zip(c, t))


def _dress(w, h, R, pal, tone, ramp, moss=0.0, snow=0.0, H=None, over=(), grain=.60, fleck=(1.0, 1.0), flecks=.5, drift=.5):
    """the common last coat: colour by tone; a slow drift between the warm and the cool tint, with stray texels of either; light flecks on what stands out; moss and snow where it is
    high or damp, in patches. fleck: their size in texels; flecks, drift: how strong. Grain comes last: alone it only makes noise"""
    n = _noise(R, w, h, max(2, w / 20), max(2, h / 20), 4, gain=.7) if moss or snow else None; H = H or tone; g = _noise(R, w, h, w / 1.4, h / 1.4, 1); T = [t + grain * (k - .5) for t, k in zip(tone, g)]; m = pal['moss']
    out = _image(w, h, T, ramp, list(over)); a, b = _level(_noise(R, w, h, 3, max(2, 3 * h // w), 3, gain=.7)), _level(_noise(R, w, h, 2, max(2, 2 * h // w), 3, gain=.7)); s1 = _noise(R, w, h, w / fleck[0], h / fleck[1], 1); s2 = _noise(R, w, h, w / 1.2, h / 1.6, 1); pale = _mix(ramp(1.0), (250, 246, 232), .50); W, C = pal['warm'], pal['cool']; px = []
    for i, p in enumerate(out.getdata()):
        k = drift * (_step(.45, 1.0, a[i]) - _step(.45, 1.0, b[i])); k = drift if s2[i] > .80 else -drift if s2[i] < .20 else k
        if k: p = _tinted(p, W if k > 0 else C, abs(k))
        f = flecks * _step(.66, .82, s1[i]) * _step(.34, .66, H[i])
        px.append(_mix(p, pale, f) if f > 0 else p)
    if moss:                                                                              # moss keeps the light and dark of what it lies on
        mr = _ramp([_mix(m, (0, 0, 0), .75), _mix(m, (0, 0, 0), .42), _mix(m, (0, 0, 0), .08), _mix(m, (210, 205, 150), .3)]); K = [.88 * _step(1 - moss * .9, 1.14 - moss * .9, q + .30 * (k - .5) + .12) for q, k in zip(n, H)]; px = [p if k <= 0 else _mix(p, mr(.15 + .75 * t), k) for p, k, t in zip(px, K, T)]
    if snow: px = [_mix(p, tuple(min(255, int(x * (.72 + .32 * t))) for x in pal['snow']), _step(.46, .56, q * .75 + .32 * (k - .5) + snow * .20)) for p, q, k, t in zip(px, n, H, T)]
    out.putdata(px); return out


def _split(R, w, h, n, tall, warp, wide, gone=.5):
    """cracks between long plates, broken off here and there: (how deep 0..1, the plates' own numbers)"""
    C = _cells(R, w, h, n, max(3, int(round(n * h / (w * float(tall))))), warp); z = _noise(R, w, h, n, max(2, n * h // w), 2); return [_step(wide, wide * .2, g) * _step(gone - .12, gone + .06, 1 - q) for (g, _, _, _), q in zip(C, z)], [c[1] for c in C]


def _bark(w, h, R, pal, a, tr):
    """long plates in two sizes with broken furrows between them, each its own height, stringy along the trunk"""
    n = max(3, min(a['ridges'], w // 7)); c1, K1 = _split(R, w, h, n, 3.6, .9, .34, .62); c2, K2 = _split(R, w, h, n * 2, 3.0, .8, .30, .48); f = _noise(R, w, h, w / 1.7, h / 6.0, 2, gain=.8); g = _noise(R, w, h, w / 1.2, h / 2.6, 1); Q = [R.uniform(-.5, .5) for _ in range(4096)]
    H = [.62 + .26 * Q[K1[i] % 4096] + .20 * Q[(K2[i] + 900) % 4096] + .46 * (f[i] - .5) + .30 * (g[i] - .5) - .66 * c1[i] - .36 * c2[i] for i in range(w * h)]
    return _dress(w, h, R, pal, _level(_lit(w, h, H, .40), .02, .90), _tones(pal, 'bark'), a['moss'], tr['snow'], H, grain=.30, fleck=(1.0, 2.2))


def _bark_plates(w, h, R, pal, a, tr):
    """scales that lie over one another, flaking: a dark crack below and beside each, ledges of older layers on it"""
    n = max(3, min(a['plates'], w // 8)); C = _cells(R, w, h, n, max(3, int(round(n * h / (w * 2.0)))), .65); c2, K2 = _split(R, w, h, n * 2, 1.7, .8, .26, .50); f = _noise(R, w, h, w / 1.8, h / 3.6, 2, gain=.8); lay = _noise(R, w, h, w / 7.0, h / 6.0, 3); Q = [R.uniform(-.5, .5) for _ in range(4096)]; H = []
    for i, (g, k, dx, dy) in enumerate(C): e = _step(.02, .20, g); H.append((.62 + .24 * Q[k % 4096] + .16 * Q[(K2[i] + 700) % 4096] + .26 * (round(lay[i] * 6) / 6 - .5) - .16 * dy) * (.18 + .82 * e) + .44 * (f[i] - .5) - .30 * c2[i])
    return _dress(w, h, R, pal, _level(_lit(w, h, H, .45), .02, .92), _tones(pal, 'bark'), a['moss'], tr['snow'], H, grain=.32, fleck=(1.4, 1.4))


def _bark_smooth(w, h, R, pal, a, tr):
    from PIL import Image, ImageDraw
    big, f = _noise(R, w, h, 3, max(3, 4 * h // w), 3), _noise(R, w, h, max(3, w / 9.0), h / 2.5, 2); S = 4; im = Image.new('L', (w * S, h * S), 0); d = ImageDraw.Draw(im); n = max(6, int(a['marks'] * w * h / 8192.0))
    for k in range(n):                                                                    # cross-marks, wrapped round and along
        x, y = R.random() * w, h * (k + R.random()) / n; l = w * R.uniform(.06, .20) * (1.7 if k % 6 == 0 else 1); t = max(1.1, (h / 90.0) * R.uniform(.8, 1.3) * (2.6 if k % 6 == 0 else 1))
        for ox in (-w, 0, w):
            for oy in (-h, 0, h): d.ellipse(((x + ox - l / 2) * S, (y + oy - t / 2) * S, (x + ox + l / 2) * S, (y + oy + t / 2) * S), fill=230 if k % 6 else 255)
    M = [v / 255.0 for v in im.resize((w, h), Image.BOX).tobytes()]; tone = [.74 + .34 * (b - .5) + .26 * (g - .5) - .62 * m for b, g, m in zip(big, f, M)]
    tone = [t + .16 * max(0, M[i - w] - M[i]) for i, t in enumerate(tone)]                 # a lit lip under each mark
    return _dress(w, h, R, pal, tone, _tones(pal, 'bark'), a['moss'], tr['snow'], tone, grain=.42, fleck=(1.2, 1.2), flecks=.40, drift=.28)


def _bark_fibre(w, h, R, pal, a, tr):
    """long strips, some lifted, with splits that run along and end"""
    n = max(3, min(a['strands'], w // 5)); c1, K1 = _split(R, w, h, n, 8.0, .8, .30, .66); p = _noise(R, w, h, n, 3, 2); f = _noise(R, w, h, w / 1.3, h / 14.0, 3, gain=.85); g = _noise(R, w, h, w / 1.1, h / 5.0, 1); Q = [R.uniform(-.5, .5) for _ in range(4096)]
    H = [.55 + .34 * Q[K1[i] % 4096] + .20 * (p[i] - .5) + .62 * (f[i] - .5) + .34 * (g[i] - .5) - .58 * c1[i] for i in range(w * h)]
    return _dress(w, h, R, pal, _level(_lit(w, h, H, .20), .02, .92), _tones(pal, 'bark'), a['moss'], tr['snow'], H, grain=.26, fleck=(1.0, 4.0))


def _palm_trunk(w, h, R, pal, a, tr):
    n = max(2, min(a['rings'], h // 9)); m = max(3, w // 11); p = _noise(R, w, h, m, n, 3, gain=.7); f = _noise(R, w, h, w / 1.6, h / 6.0, 2, gain=.8); e = [[R.random() for _ in range(m)] for _ in range(n)]; H = []
    for y in range(h):
        for x in range(w):
            i = y * w + x; u = (x + .5) / w * m; v = (y + .5) / h * n + .5 * (p[i] - .5) + (.12 + .30 * e[0][int(u) % m]) * abs(2 * (u % 1) - 1); k = math.floor(v) % n; t = v % 1; j = int(u + (.5 if k % 2 else 0)) % m; H.append(.85 * (1 - t) ** .7 * _step(0, .14, t) + .22 * (e[k][j] - .5) + .55 * (f[i] - .5) - .2 * _step(.12, 0, min((u + (.5 if k % 2 else 0)) % 1, 1 - (u + (.5 if k % 2 else 0)) % 1)))
    return _dress(w, h, R, pal, _level(H, .03, .88), _tones(pal, 'bark'), a['moss'], tr['snow'], H, grain=.45, fleck=(1.4, 1.0))


def _plank(w, h, R, pal, a, tr):
    """boards side by side: dark joints, each its own tone and grain, a nail or a knot here and there, a split that runs in from nowhere"""
    n = max(1, min(int(a['boards']), w // 6)); f, g = _noise(R, w, h, w / 1.3, h / 22.0, 3, gain=.85), _noise(R, w, h, n * 3, 4, 2); z = _noise(R, w, h, w / 1.1, h / 9.0, 1); K = [(R.uniform(-.17, .17), R.random(), R.uniform(.3, .7), R.random() < .5, R.randrange(h)) for _ in range(n)]; bw = w / float(n); H = []
    for y in range(h):
        for x in range(w):
            u = (x + .5) / bw; k = int(u) % n; t = u % 1; b, kv, ku, knot, dy = K[k]; i = (y + dy) % h * w + x; dv = ((y + .5) / h - kv + .5) % 1 - .5; r = math.hypot((t - ku) * bw, dv * h * .40) / max(2.0, bw * .16) if knot else 9; e = min(t, 1 - t) * bw
            wave = math.sin(TAU * (t * max(1.5, bw / 6) + 1.6 * (g[i] - .5) + (1.0 / (1 + r * r)) * (1 if t > ku else -1))); H.append((.54 + b + .60 * (f[i] - .5) + .26 * (z[i] - .5) + .10 * wave + .10 * _step(3.0, 1.0, e)) * (.10 + .90 * _step(.2, 1.3, e)) - .40 * _step(1.0, .5, r) - .14 * _step(.35, 0, abs(r - 1.35)) - .34 * _step(.70, .78, g[i]) * _step(.5, .62, f[i]))
    return _dress(w, h, R, pal, _level(H, .04, .90), _ramp([_mix(pal['wood_dark'], (0, 0, 0), .6), pal['wood_dark'], pal['wood'], _mix(pal['wood'], (235, 225, 200), .36)]), 0, tr['snow'], H, grain=.22, fleck=(1.0, 5.0), flecks=.42, drift=.5)


def _hollow(w, h, R, pal, a, tr):
    f, g = _noise(R, w, h, w / 1.4, h / 7.0, 3, (True, False), .8), _noise(R, w, h, 5, 3, 2, (True, False)); T = [(.66 + .70 * (f[i] - .5) + .34 * (g[i] - .5)) * _step(1.02, .0, i // w / float(h) + .16 * (g[i] - .5)) for i in range(w * h)]
    return _dress(w, h, R, pal, T, _ramp([_mix(pal['wood_dark'], (0, 0, 0), .84), _mix(pal['wood_dark'], (0, 0, 0), .35), _mix(pal['wood_dark'], pal['wood'], .6), _mix(pal['wood'], (235, 225, 200), .15)]), 0, 0, T, grain=.18, fleck=(1.0, 3.0), flecks=.25, drift=.4)


def _stem(w, h, R, pal, a, tr):
    f, g = _noise(R, w, h, max(3, w / 2.0), max(2, h / 8.0), 3, (True, False), .7), _noise(R, w, h, 4, 4, 2, (True, False)); ramp = _ramp([_mix(pal['soil'], (0, 0, 0), .45), _mix(pal['stem'], pal['soil'], .75), pal['stem'], _mix(pal['stem'], (255, 250, 235), .35)])
    return _image(w, h, [.70 + .74 * (f[i] - .5) + .2 * (g[i] - .5) - .62 * _step(.55, 1.05, i // w / float(h) + .25 * (g[i] - .5)) - .22 * _step(.12, 0, i // w / float(h)) for i in range(w * h)], ramp)


def _polar(w, h):
    from lowpoly import fx_textures
    return fx_textures._grid(w, h)


def _rings(w, h, R, pal, a, tr):
    from lowpoly import fx_textures
    n = max(2, min(a['rings'], min(w, h) // 7)); W = fx_textures._wob(R, (1, 2, 3, 5), .10); ox, oy = R.uniform(-.12, .12), R.uniform(-.12, .12); f = _noise(R, w, h, w / 2.5, h / 2.5, 2, (False, False)); C = [(R.random() * TAU, R.uniform(.45, .95), R.uniform(.02, .045)) for _ in range(5)]; G = _polar(w, h); T, B = [], []
    for i, (x, y, r, t) in enumerate(G):
        q = math.hypot(x - ox * (1 - r), y - oy * (1 - r)) * (1 + W(t)); p = (q / .90 * n) % 1; v = .72 - .30 * _step(.45, .95, p) - .18 * q + .30 * (f[i] - .5) - .25 * _step(.07, .02, q)
        for ct, cl, cw in C:
            d = abs((t - ct + math.pi) % TAU - math.pi) * r
            if r < cl: v -= .45 * _step(cw + .02, cw * .3, d) * _step(0, .2, r)
        T.append(v); B.append(_step(.885, .905, r + .05 * W(t * 1) + .04 * (f[i] - .5)))
    bark = _tones(pal, 'bark', light='bark'); im = _image(w, h, T, _ramp([_mix(pal['wood_dark'], (0, 0, 0), .4), pal['wood_dark'], pal['wood'], _mix(pal['wood'], (240, 225, 190), .35)])); px = [_mix(p, bark(.15 + .7 * f[i]), B[i]) for i, p in enumerate(im.getdata())]; im.putdata(px); return im


def _cap(w, h, R, pal, a, tr):
    """a dark middle, a lighter ring, a stained and torn rim; skin cracked and mottled to the texel; spots raised on it"""
    from PIL import Image
    from lowpoly import fx_textures
    G = _polar(w, h); f, g, z = _noise(R, w, h, w / 1.5, h / 1.5, 1, (False, False)), _noise(R, w, h, 5, 5, 3, (False, False)), _noise(R, w, h, w / 1.1, h / 1.1, 1, (False, False)); n = max(6, min(a['streaks'], int(min(w, h) * .55))); W, E = fx_textures._wob(R, (1, 2, 3), .05), fx_textures._wob(R, (2, 5, 9, 14), .035); K = [R.uniform(.3, 1) for _ in range(n)]; c = _level(_carved(R, w, h, max(3, w // 11), max(3, h // 11), 3, .7))
    tone = [.66 - .30 * _step(.34, .05, r) - .44 * _step(.60, .93, r * (1 + W(t))) + .46 * (g[i] - .5) + .52 * (f[i] - .5) - .30 * _step(.22, .0, c[i]) - .22 * _step(.45, .95, r) * K[int((t / TAU % 1) * n) % n] * (abs(2 * ((t / TAU * n) % 1) - 1)) for i, (x, y, r, t) in enumerate(G)]
    im = _image(w, h, tone, _ramp([_mix(pal['cap'], (0, 0, 0), .74), _mix(pal['cap'], (0, 0, 0), .38), pal['cap'], _mix(pal['cap'], pal['cap_light'], .75)])); px = [_mix(_tinted(p, pal['warm'], .55 * _step(.45, .75, g[i])), pal['cap_light'], .75 * _step(.80, .90, z[i]) * _step(.95, .6, G[i][2])) for i, p in enumerate(im.getdata())]; im.putdata(px); im = im.convert('RGBA')
    if a['spots']:
        A = _Art(w, h, R, pal, {'snow': 0, 'bare': 0}); M = min(w, h); wart = _ramp([_mix(pal['cap'], (0, 0, 0), .7), _mix(pal['cap_light'], pal['cap'], .45), pal['cap_light'], _mix(pal['cap_light'], (255, 255, 245), .3)])
        for k in range(int(a['spots'])):
            s = math.sqrt((k + .4) / a['spots']) * .82; t = 2.39996 * k + R.uniform(-.5, .5); q = max(1.1, M * .062 * (1.12 - .62 * s) * R.uniform(.45, 1.35)); x, y = w / 2.0 + s * w / 2 * math.cos(t), h / 2.0 + s * h / 2 * math.sin(t); _stone_shape(A, x, y, q, .60 - .14 * s, wart)
        top = A.im.resize((w, h), Image.BOX); im.paste(top, (0, 0), top)
    im.putalpha(Image.frombytes('L', (w, h), bytes(int(255 * _step(.920, .870, r + 1.25 * E(t) + .05 * (f[i] - .5))) for i, (x, y, r, t) in enumerate(G)))); return matte(im)


def _roots(A, a):
    """ridges that wander out from the trunk and thin away; moss and earth hold them together near it, nothing further out"""
    from PIL import Image
    w, h, R = A.w, A.h, A.R; pal = A.pal; n = max(4, int(a['ridges'])); G = _polar(w, h); p, q = _noise(R, w, h, 4, 4, 3, (False, False)), _noise(R, w, h, 9, 9, 3, (False, False), .7); f, z = _noise(R, w, h, w / 1.8, h / 1.8, 2, (False, False), .8), _noise(R, w, h, w / 1.2, h / 1.2, 1, (False, False)); L = [R.uniform(.58, .76) * (1.0 if k % 2 else .86) for k in range(n)]; O = [R.uniform(-.25, .25) for _ in range(n)]; bark, m = _tones(pal, 'bark'), pal['moss']; mr = _ramp([_mix(m, (0, 0, 0), .75), _mix(m, (0, 0, 0), .4), m, _mix(m, (210, 205, 150), .3)]); er = _ramp([_mix(pal['soil'], (0, 0, 0), .6), pal['soil'], _mix(pal['soil'], pal['bark_light'], .4)]); s = A.traits['snow']; out = []
    for i, (x, y, r, t) in enumerate(G):
        k = (t / TAU + .10 * (p[i] - .5) * (.4 + r)) % 1 * n; j = int(k) % n; d = abs(k % 1 - .5 - O[j] * .5) * 2; reach = L[j]; ridge = _step(.95, .30, d / max(.12, 1.25 - .95 * r / reach)) * _step(reach + .06, reach - .10, r + .12 * (q[i] - .5)); bed = _step(.68, .54, r + .46 * (q[i] - .5) + .08 * (z[i] - .5)); al = max(ridge, bed) * _step(.86, .76, r); v = .50 * ridge + .85 * (f[i] - .5) + .60 * (z[i] - .5) + .10 - .16 * _step(.55, .90, r) - .20 * _step(.30, .16, r)
        c = _mix(er(v + .16), bark(v), _step(.25, .55, ridge)); k = _step(1.0 - a['moss'], 1.12 - a['moss'], q[i] * .8 + .25 * (1 - ridge) + .25 * (z[i] - .5)); c = _mix(c, mr(v + .2), k * .9) if k else c
        if s: c = _mix(c, pal['snow'], _step(.46, .58, q[i] * .7 + s * .35))
        out.append(c + ((255 if al > .92 else int(255 * al) if al > .08 else 0),))
    im = Image.new('RGBA', (w, h)); im.putdata(out); return matte(im)


def _gills(w, h, R, pal, a, tr):
    from PIL import Image
    G = _polar(w, h); n = max(10, int(math.pi * min(w, h) * .78 / 4.4)); f = _noise(R, w, h, 6, 6, 2, (False, False)); K = [R.uniform(-.14, .14) for _ in range(2 * n)]; T, S = [], []
    for i, (x, y, r, t) in enumerate(G):
        u = t / TAU * n + .5 * (f[i] - .5); a1 = abs(2 * (u % 1) - 1); a2 = abs(2 * ((u + .5) % 1) - 1); g = max(a1, a2 * _step(.42, .60, r)); T.append(.34 + .52 * g * _step(.12, .55, r) + K[int(u * 2) % (2 * n)] - .30 * _step(.36, .20, r) - .26 * _step(.90, 1.02, r) + .2 * (f[i] - .5)); S.append(_step(.215, .175, r))
    im = _image(w, h, T, _ramp([_mix(pal['soil'], (0, 0, 0), .4), _mix(pal['gill'], pal['soil'], .75), _mix(pal['gill'], pal['soil'], .12), _mix(pal['gill'], (255, 250, 235), .3)])); px = [_mix(p, _mix(pal['stem'], (0, 0, 0), .15 + .4 * (.5 - f[i])), S[i]) for i, p in enumerate(im.getdata())]; im.putdata(px); im = im.convert('RGBA')
    im.putalpha(Image.frombytes('L', (w, h), bytes(int(255 * _step(.86, .80, r + .06 * (f[i] - .5))) for i, (x, y, r, t) in enumerate(G)))); return matte(im)


def _cracks(R, w, h, n, wide=.030):
    """hairlines that wander and stop: where a smooth noise passes its middle, broken by another"""
    a, b = _noise(R, w, h, n, n, 3), _noise(R, w, h, n + 1, n + 1, 2); return [_step(wide, wide * .25, abs(x - .5)) * _step(.45, .60, y) for x, y in zip(a, b)]


def _carved(R, w, h, cu, cv, octaves=4, gain=.6, warp=2.2):
    """a relief of sharp crests and hollows running a little slantwise, as weather leaves them: noise folded at its middle, its lines bent by another noise"""
    a, b = _noise(R, w, h, cu, cv, octaves, gain=gain), _noise(R, w, h, cu, cv, 2); n = w * h; k = max(1, w // (cu * 6)); out = []
    for i in range(n): d = int(warp * k * (b[i] - .5) * 2); j = (i // w + d) % h * w + (i + d) % w; out.append(1 - abs(2 * a[j] - 1) ** .8)
    return out


def _slant(w, h, H, k=1):
    """the picture sheared by k whole heights over its width, which still wraps both ways: beds and cracks that run aslant"""
    return [H[(y + k * x * h // w) % h * w + x] for y in range(h) for x in range(w)]


def _stone(w, h, R, pal, a, tr):
    """weathered beds running aslant, a few long cracks across them, hairlines, pits"""
    k = max(2, w // 32); sl = R.choice((-1, 1)); big = _level(_noise(R, w, h, 3, max(2, 3 * h // w), 2)); beds = _slant(w, h, _carved(R, w, h, k, max(3, int(k * 4.5 * h / w)), 4, .7), sl); f = _slant(w, h, _noise(R, w, h, w / 3.0, h / 1.5, 2, gain=.8), sl); c = _slant(w, h, _cracks(R, w, h, k, .045), sl); d = _slant(w, h, _cracks(R, w, h, k * 3, .05), -sl); z = _noise(R, w, h, w / 1.2, h / 1.2, 1)
    H = [.42 * x + .62 * y + .46 * v + .22 * u - .75 * p - .42 * q for x, y, v, u, p, q in zip(big, beds, f, z, c, d)]
    return _dress(w, h, R, pal, _level(_lit(w, h, H, .8), .02, .92), _tones(pal, 'stone'), a['moss'], tr['snow'], big, grain=.20, fleck=(1.3, 1.1))


def _stone_cracked(w, h, R, pal, a, tr):
    """broken rock: flat chips in three sizes, each turned its own way, so that they part by a step of light; only some of the borders are open cracks"""
    n = max(2, int(a['blocks'])); m = max(2, int(round(n * h / float(w)))); K = [(R.uniform(-.5, .5), R.uniform(-1, 1), R.uniform(-.4, 1), R.random()) for _ in range(8192)]; z = _noise(R, w, h, n + 1, m + 1, 2); f = _slant(w, h, _noise(R, w, h, w / 3.2, h / 1.5, 2, gain=.8)); g = _noise(R, w, h, w / 1.2, h / 1.2, 1); H = [.55 + .52 * (x - .5) + .24 * (y - .5) for x, y in zip(f, g)]
    for lay, (k, tilt, step, deep, wide) in enumerate(((1, .55, .34, .62, .075), (2.6, .38, .26, .40, .13), (6, .20, .20, .0, 0))):
        C = _slant(w, h, _cells(R, w, h, int(n * k + .5), int(m * k * 1.5 + .5), .55, 1.0), 1 if lay % 2 else -1)
        for i, (e, c, dx, dy) in enumerate(C): t, sx, sy, o = K[(c + 1500 * lay) % 8192]; H[i] += step * t + tilt * (sx * max(-.6, min(.6, dx)) - sy * max(-.6, min(.6, dy))) * .6 - (deep * _step(wide, wide * .15, e) * _step(.44, .56, z[i] + .18 * (o - .5)) if deep else 0)
    return _dress(w, h, R, pal, _level(_lit(w, h, H, .45), .02, .92), _tones(pal, 'stone'), a['moss'], tr['snow'], H, grain=.18, fleck=(1.3, 1.1))


def _stone_layered(w, h, R, pal, a, tr):
    n = max(2, min(a['layers'], h // 9)); p = _noise(R, w, h, 3, 2, 4, gain=.5); f = _carved(R, w, h, max(3, w // 16), max(3, h // 7), 3, .7); b = _noise(R, w, h, 4, n, 2); C = _cells(R, w, h, max(3, w // 22), n, .5, 1.0); K = [R.uniform(-.12, .12) for _ in range(256)]; H = []
    for y in range(h):
        for x in range(w): i = y * w + x; v = (y + .5) / h * n + 1.5 * (p[i] - .5); t = v % 1; k = int(math.floor(v)) % n; H.append(.66 * (1 - t) ** 1.2 * _step(0, .10, t) + .16 * _step(.0, .10, C[i][0]) + K[k] + .40 * (f[i] - .5) + .30 * (b[i] - .5))
    return _dress(w, h, R, pal, _level(_lit(w, h, H, .35), .04, .93), _tones(pal, 'stone'), a['moss'], tr['snow'], H, grain=.30, fleck=(2.0, 1.0))


def _masonry(w, h, R, pal, a, tr):
    n = max(2, min(a['rows'], h // 10)); C = _cells(R, w, h, max(2, int(round(n * w / (h * 1.7)))), n + n % 2, .45, .55, True); f = _carved(R, w, h, max(3, w // 14), max(3, h // 10), 3, .7); K = [(R.uniform(-.14, .14), R.uniform(.05, .45)) for _ in range(1024)]; H, J = [], []
    for i, (g, k, dx, dy) in enumerate(C): e = _step(.04, .22, g); H.append((.56 + K[k][0] - K[k][1] * dy * .8) * (.12 + .88 * e) + .36 * (f[i] - .5)); J.append(.55 * _step(.08, .02, g))
    return _dress(w, h, R, pal, _level(_lit(w, h, H, .50), .03, .92), _tones(pal, 'stone'), a['moss'], tr['snow'], H, grain=.38, over=[(J, _mix(pal['soil'], (0, 0, 0), .5))])


def _crystal(w, h, R, pal, a, tr):
    """glass: a few long straight-edged planes, each with its own tone and slope, some edges pale; faint veins inside, lighter to the tip"""
    n, k = 3, max(2, int(round(1.3 * h / w))); Q = [((i + .5 + R.uniform(-.40, .40)) / n, (j + .5 + (.5 if i % 2 else 0) + R.uniform(-.35, .35)) / k * h / w * .30, _clip(.40 + R.uniform(-.13, .13) + (-.17, .14, -.02)[(i + j) % 3]), R.uniform(-.5, .5), R.uniform(-.2, .9), R.random() < .5) for j in range(-1, k + 1) for i in range(n)]
    f, g = _noise(R, w, h, 4, max(3, 4 * h // w), 3, (False, False)), _noise(R, w, h, w / 2.0, h / 5.0, 2, (False, False)); T = []
    for y in range(h):
        for x in range(w):
            u, v = (x + .5) / w, (y + .5) / w * .30; i = y * w + x; z = sorted(((u - p[0]) ** 2 + (v - p[1]) ** 2, j) for j, p in enumerate(Q))[:2]; p, q = Q[z[0][1]], Q[z[1][1]]; e = (z[1][0] - z[0][0]) / (2 * math.hypot(p[0] - q[0], p[1] - q[1])) * w; own, oth = (c[2] + .8 * c[3] * (u - c[0]) - c[4] * (v - c[1]) for c in (p, q)); own += (oth - own) * .5 * _step(1.6, 0, e); vein = _step(.035, 0, abs(f[i] - .5))
            T.append(own + (.24 if p[5] or q[5] else .05) * _step(1.2, .2, e) + .10 * vein + .36 * (f[i] - .5) + .16 * (g[i] - .5) + .24 * (.5 - (y + .5) / h))
    c = pal['crystal']; im = _image(w, h, T, _ramp([_mix(c, (0, 0, 20), .60), _mix(c, (0, 0, 20), .22), c, _mix(c, pal['crystal_light'], .6), pal['crystal_light'], _mix(pal['crystal_light'], (255, 255, 255), .6)])).convert('RGBA')
    if a['alpha'] < 1: from PIL import Image; im.putalpha(Image.frombytes('L', (w, h), bytes(int(255 * min(1, a['alpha'] + .5 * (1 - a['alpha']) * _clip(t))) for t in T)))
    return im


_CUT = {
    'cluster': lambda A, a: _cluster(A, a, 'oval', .52), 'cluster_round': lambda A, a: _cluster(A, a, 'round', .78), 'cluster_lobed': lambda A, a: _cluster(A, a, 'lobed', .74),
    'cluster_narrow': lambda A, a: _cluster(A, a, 'lance', .27, .7), 'skeleton': _skeleton, 'whorl': _whorl, 'whorl_long': _pine, 'tussock': _tussock, 'rosette': _rosette, 'flowers': _flowers, 'ivy': _ivy, 'moss': _moss, 'roots': _roots,
    'sprig': lambda A, a: _sprig(A, a, 'oval', .50), 'sprig_lobed': lambda A, a: _sprig(A, a, 'lobed', .72), 'sprig_narrow': lambda A, a: _sprig(A, a, 'lance', .27, .5), 'sprig_bloom': lambda A, a: _sprig(A, a, 'oval', .50), 'needles': _needles, 'needles_dense': _needles_dense, 'leaf_pad': _leaf_pad, 'leaf_pad_lobed': lambda A, a: _leaf_pad(A, a, 'lobed', .72), 'sprig_full': _sprig_full, 'sprig_full_lobed': lambda A, a: _sprig_full(A, a, 'lobed', .72),
    'litter': _litter, 'pebbles': _pebbles, 'spray': _spray, 'bough': _bough1, 'frond': lambda A, a: _feather(A, a, 'lance', (1.40, .85), .62, .10, .55, .25), 'palm': lambda A, a: _feather(A, a, 'lance', (1.05, .45), .46, .34, .45, .30),
    'leaf': _leaf, 'blades': _blades, 'reeds': _reeds, 'seedgrass': _seedgrass, 'lily_pad': _lily_pad, 'lily': _lily, 'bloom': _blooms, 'twig': _twig, 'vine': _vine,
}
_FLAT = {'bark': _bark, 'bark_plates': _bark_plates, 'bark_smooth': _bark_smooth, 'bark_fibre': _bark_fibre, 'palm_trunk': _palm_trunk, 'plank': _plank, 'stem': _stem, 'hollow': _hollow, 'rings': _rings, 'cap': _cap, 'gills': _gills, 'stone': _stone,
         'stone_cracked': _stone_cracked, 'stone_layered': _stone_layered, 'masonry': _masonry, 'crystal': _crystal}


# ------------------------------------------------------------------ the interface
def paint(motif, size, palette=None, args=None, seed=0):
    M = MOTIFS[motif]; bad = set(args or {}) - set(M['args'])
    if bad: raise KeyError('motif %s has no argument %s (has: %s)' % (motif, ', '.join(sorted(bad)), ', '.join(M['args']) or 'none'))
    return _painted(motif, int(size[0]), int(size[1]), json.dumps(palette or {}, sort_keys=True), json.dumps(args or {}, sort_keys=True), seed).copy()


@functools.lru_cache(128)
def _painted(motif, w, h, palette, args, seed):
    M = MOTIFS[motif]; pal, tr = colours(json.loads(palette)); a = dict(M['args'], **json.loads(args)); R = random.Random('%s/%d' % (motif, seed)); W, H = max(8, w), max(8, h)
    im = _CUT[motif](_Art(W, H, R, pal, tr), a) if motif in _CUT else _FLAT[motif](W, H, R, pal, a, tr).convert('RGBA'); return im if (W, H) == (w, h) else im.resize((w, h))


def matte(im):
    """the colour under transparent texels: the visible texels' mean, darkened a little, so that mipmaps and filtering never pull in black. A faint texel leans to it too"""
    from PIL import Image, ImageStat
    al = im.getchannel('A'); solid = al.point([255 if i > 127 else 0 for i in range(256)])
    if not solid.getbbox(): return im
    mean = tuple(int(x * .92) for x in ImageStat.Stat(im.convert('RGB'), solid).mean); out = Image.new('RGBA', im.size)
    out.putdata([p if p[3] > 160 else _mix(mean, p[:3], p[3] / 160.0) + (p[3],) for p in im.getdata()]); return out


def atlas(d, set=None, folder=None):
    from PIL import Image
    tx = d['textures']; st = {}
    if set is not None:
        if set not in tx['sets']: raise KeyError('no texture set %r (have: %s)' % (set, ', '.join(tx['sets']) or 'none'))
        st = tx['sets'][set]
    f = st.get('file') or (tx['file'] if not st.get('palette') else None)
    if f: return Image.open(os.path.join(folder or '.', f)).convert('RGBA')
    W, H = tx['size']; pal = dict(tx['palette'], **(st.get('palette') or {}))
    if (st.get('palette') or {}).get('from'): pal = dict(st['palette'])                   # a set that names a season starts from it, not from the species' own greens
    out = Image.new('RGBA', (W, H), colours(pal)[0]['leaf_dark'] + (0,))
    for k, (n, r) in enumerate(tx['regions'].items()):
        u0, v0, u1, v1 = r['rect']; x0, y0, x1, y1 = int(round(u0 * W)), int(round(v0 * H)), int(round(u1 * W)), int(round(v1 * H))
        im = paint(r['motif'], (max(1, x1 - x0), max(1, y1 - y0)), dict(pal, **(r.get('palette') or {})), r['args'], d['seed'] * 31 + (k if r.get('seed') is None else r['seed'])); out.paste(_gutter(im, MOTIFS[r['motif']]['frame']) if MOTIFS[r['motif']]['cut'] else im, (x0, y0))
    return out


def _gutter(im, frame):
    """a clear border, so that neighbours in the atlas don't run into a card when mipmaps halve the picture: every side but a foot, which the parent hides"""
    w, h = im.size; g = 3 if min(w, h) >= 90 else 2 if min(w, h) >= 40 else 1; al = im.getchannel('A'); q = al.load(); f = max(4, int(.10 * min(w, h)))
    for y in range(h):
        for x in range(w):
            if (x < g and not (frame == 'corner' and y > h - f)) or x >= w - g or y < g or (y >= h - g and frame != 'spray' and not (frame == 'corner' and x < f)): q[x, y] = 0
    im.putalpha(al); return im


def write_samples(out, keep=False):
    """keep: leave the files that are there"""
    os.makedirs(out, exist_ok=True); made = []
    for m, k in MOTIFS.items():
        p = os.path.join(out, m + '.png')
        if not (keep and os.path.isfile(p)): paint(m, k['size']).save(p); made.append(p)
    p = os.path.join(out, 'palettes.png')
    if not (keep and os.path.isfile(p)): palettes_sheet().save(p); made.append(p)
    return made


def palettes_sheet(motifs=('cluster', 'whorl', 'blades', 'bark', 'stone'), size=96):
    """a column a palette (PALETTES' order), a row a motif, on a neutral ground; the gem palettes show the crystal"""
    from PIL import Image
    P = list(PALETTES); S = Image.new('RGB', (len(P) * size, len(motifs) * size), (140, 134, 118))
    for i, p in enumerate(P):
        for j, m in enumerate(motifs if not p.startswith('gem') else ('crystal',)): im = paint(m, (size, size), {'from': p}); S.paste(im, (i * size, j * size), im)
    return S


def measure(im):
    """a picture in numbers (CLASSES says what each is), with seam_u and seam_v (the step across the border against the largest
    from any column, or row, to the next: over about 1.3 it shows; a lower number does not prove there is none), root (how solid the foot is in the bottom 3%, 0 to 1) and reach (how far from the middle anything visible is, 0.5 the border)"""
    from lowpoly import scn_metrics
    im = im.convert('RGBA'); w, h = im.size; b = im.tobytes(); n = w * h; A = b[3::4]; Y = [(b[i] * 299 + b[i + 1] * 587 + b[i + 2] * 114) / 255000.0 for i in range(0, 4 * n, 4)]; see = [a >= 128 for a in A]; k = sum(see); d = scn_metrics.texture(im)
    d.update(dict.fromkeys(('contrast', 'grain', 'lump', 'top', 'drift', 'rim', 'seam_u', 'seam_v', 'root', 'reach')))
    if not k: return d
    ys = sorted(y for y, v in zip(Y, see) if v); m = sum(ys) / k; sd = math.sqrt(sum((y - m) ** 2 for y in ys) / k); g = c = rim = 0; reach = 0.0
    for i in range(n):
        if not see[i]: continue
        x, y = i % w, i // w; reach = max(reach, math.hypot((x + .5) / w - .5, (y + .5) / h - .5))
        if x + 1 < w and see[i + 1]: g += abs(Y[i] - Y[i + 1]); c += 1
        if y + 1 < h and see[i + w]: g += abs(Y[i] - Y[i + w]); c += 1
        rim += (x and not see[i - 1]) or (x + 1 < w and not see[i + 1]) or (y and not see[i - w]) or (y + 1 < h and not see[i + w]) or False
    B = []
    for y in range(0, h - 3, 4):
        for x in range(0, w - 3, 4):
            z = [Y[(y + p) * w + x + q] for p in range(4) for q in range(4) if see[(y + p) * w + x + q]]
            if len(z) >= 8: B.append(sum(z) / len(z))
    Z = []                                                                               # the hue of 8 x 8 texels together: single stray ones don't count
    for y in range(0, h - 7, 8):
        for x in range(0, w - 7, 8):
            q = [i for i in ((y + p) * w + x + o for p in range(8) for o in range(8)) if see[i]]
            if len(q) >= 32: hs = colorsys.rgb_to_hsv(*(sum(b[4 * i + j] for i in q) / 255.0 / len(q) for j in range(3))); Z.append((hs[0] * TAU, hs[1]))
    if len(Z) > 5: u, v = (sum(c * f(t) for t, c in Z) for f in (math.cos, math.sin)); t0 = math.atan2(v, u); d['drift'] = round(math.degrees(math.sqrt(sum(c * ((t - t0 + math.pi) % TAU - math.pi) ** 2 for t, c in Z) / max(1e-6, sum(c for _, c in Z)))), 1)
    d['top'] = round(ys[int(.95 * (k - 1))], 3); bm = sum(B) / max(1, len(B)); r = lambda v, p=3: round(v, p); f = max(1, int(h * .03 + .5)); mid = range(w // 3, w - w // 3)
    d.update(contrast=r(ys[min(k - 1, int(.9 * k))] - ys[int(.1 * k)]), grain=r(g / max(1, c)), rim=r(rim / float(k)), reach=r(reach), corner=r(min(A[(h - 1 - i) * w + i] for i in range(max(1, int(min(w, h) * .03)))) / 255.0), root=r(min(max(A[y * w + x] for x in mid) for y in range(h - f, h)) / 255.0))
    if len(B) > 4 and sd: d['lump'] = r(math.sqrt(sum((v - bm) ** 2 for v in B) / len(B)) / sd)
    if k == n and w > 2 and h > 2:
        U = [sum(abs(Y[y * w + x] - Y[y * w + (x + 1) % w]) for y in range(h)) for x in range(w)]; V = [sum(abs(Y[y * w + x] - Y[(y + 1) % h * w + x]) for x in range(w)) for y in range(h)]; d.update(seam_u=r(U[-1] / max(1e-6, max(U[:-1]))), seam_v=r(V[-1] / max(1e-6, max(V[:-1]))))
    return d


def targets(motif):
    """{measure: (lo, hi)}: its class, its own exceptions, what its frame asks"""
    M = MOTIFS[motif]; t = dict(CLASSES[M['class']], **{k: tuple(v) for k, v in M['target'].items()})
    if M['cut']: t['matte_off'] = (0, 40)
    else: t['clear'] = (0, 0)
    if M['frame'] == 'radial': t['reach'] = (.28, .43)
    if M['frame'] == 'spray': t['root'] = (1, 1)
    if M['frame'] == 'corner': t['corner'] = (1, 1)
    if M['frame'] in ('strip', 'solid') and motif != 'crystal': t['seam_u'] = (0, 1.3)
    if M['frame'] in ('strip', 'solid') and tiles(motif): t['seam_v'] = (0, 1.3)
    return t


def check(folder=None):
    """every motif's measures against its ranges, as sampled (or the files in the folder)"""
    from PIL import Image
    rows = []
    for m, k in MOTIFS.items():
        p = folder and os.path.join(folder, m + '.png'); t = measure(Image.open(p) if p and os.path.isfile(p) else paint(m, k['size']))
        for name, (lo, hi) in targets(m).items(): rows.append([m, name, t[name], lo, hi, t[name] is not None and lo <= t[name] <= hi])
    return rows

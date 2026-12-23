"""The character viewer: a page that shows a character model with its customization panel (the options a character
creator offers, such as a skin tone slider and a muscle slider), skinned and morphed live with its clips.
Usage: python -I character_view.py <model.gltf> [out dir]
Reads <model>.character.json beside the model (lowpoly-characters writes it): {"options": [...]}, each option
  {"id", "label", "type": "tone", "mask": a greyscale PNG of the bare skin's texels, "painted": the skin's painted RGB,
   "ramp": [[r, g, b], ...] palest to darkest, "default": 0..1, optional "sheen" (keeps painted highlights on dark
   tones) and "soften" (0..1: lifts the painted shadows as the tone gets light)}
  {"id", "label", "type": "color", "mask": a greyscale PNG of the cloth's texels, "painted": the RGB they were painted in,
   "choices": [{"label", "color": [r, g, b]}, ...], "default": index, optional "sheen" and "soften" as a tone's}: a row of
   swatches (a garment's dyes) that recolours as a tone does. Kept apart from the style option that picks the garment's
   design: each design's "attach" lays its own share of this mask ("mask_overlays"), so a colour holds from design to design
  {"id", "label", "type": "morph", "min", "max", "default", "below": the morph target used under 0, "above": over 0}
  {"id", "label", "type": "style", "default": index, "choices": [{"label", "thumb": a PNG for the card, "model": a glTF
   with the same skeleton (its mesh, texture and tone masks replace the shown ones; omitted: the main model)}]}: a row of
   picture cards, one per variant of a swappable part (a hairstyle, a helmet), each a whole model sharing the rig. A
   choice's optional "sets": {option id: value} moves other options when it is picked (a face's usual skin tone; an
   Outfit choice moving every slot option, Muscle and Height: the moved options' cards and sliders follow), and its
   optional "clip" (a clip the model has) starts playing from phase 0 (an outfit class's own idle).
   Instead of a whole model, a choice can change parts of it, which combine across options (a face with any hairstyle):
   "morph": a morph target set to 1 on the model and on every attachment that has it (a face's shape),
   "texture" and "masks": the model's texture and tone masks replaced (a face's paint),
   "attach": {"model": a glTF with the same skeleton worn over the model (a hairstyle; its morph targets named as the
   model's follow them), "overlay": an RGBA PNG laid over the texture (what it paints on the skin, and its own texels),
   "mask_overlays": RGBA PNGs over each tone mask, in the order of the tone and color options (six at most)}
  {"id", "label", "type": "skeleton", "min", "max", "default", "below": {bone or base name: [length, girth]} at the min,
   "above": the same at the max, optional "scale": [value at min, at 0, at max] and "unit", "digits" for the readout}: a
   slider that re-proportions the skeleton (a Height option, written by lowpoly/stature.py's height_option from the
   segments' allometry). Each named bone gets a linear map in the bind pose, its length along the bone (toward its main
   child) and its girth across; a bone not named takes its parent's map; the value blends each map from the identity.
   The page applies the maps before skinning, so every clip, morph target and attachment follows; child joints follow
   their parent's map, keyed translations go through it, the root's keyed offsets scale with the hip height, and the
   soles are put back where they were. stature.bake() writes the same into a model.
Optional "shade": {"box": [u0, v0, u1, v1], "range": r, "falloff": [r, g, b]}, with a morph option's own "shade": {"below":
  a greyscale PNG, "above": the same}: baked light that follows the sliders. A morph target moves the skin but not its painted
  shade, so a heavier brow would cast none. Each PNG covers the box of the UVs (small: 128 texels across a head are enough)
  and holds how the skin's light changes with that target full on, as a log: (value - 128) / 128 * range. The page adds the
  moved sliders' maps, each times its value, and multiplies the texture by exp(sum * falloff) before the tones; the falloff
  is how fast each channel darkens (red slowest keeps shade warm).
Optional "style_models": [{"pick": {style option id: choice index, ...}, "model": a glTF}]: when two or more style
  options combine (a face and a hairstyle), the model for each combination; the page shows the one whose picks all match
  (no match: the main model, or the one non-default choice's own model)
Optional "clip_blends": [{"clip", "option", "below", "above"}]: a blend space, the clip mixed toward the variant clip
  "below" (the option under 0) or "above" (over 0) by |value|, bone by bone; the variants are left off the clip list
  (the idle's arms rest further from the body as the muscle grows).
Any option's optional "off_with": {another option's id: [choice indexes]}: the option is off while that one has one of those
  choices (a belt while the bottom is underwear, a dye while there is nothing to dye). Its row is hidden and it wears nothing,
  but it keeps its pick, which is back when the other changes. A game reads the same rule: layers.is_off(option, values).
The morph targets come from the glTF (glTF morph targets, applied before skinning, so every clip works at any value).
Writes <out dir>/character.html (default: <model dir>/character), one self-contained file. Standard library only."""
import sys as _sys  # _usage_guard: too few arguments, or -h / --help, prints the usage above
if __name__ == '__main__' and (len(_sys.argv) < 2 or _sys.argv[1] in ('-h', '--help')):
    print(__doc__); _sys.exit(0 if _sys.argv[1:2] in (['-h'], ['--help']) else 2)
import base64, json, os, sys
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(here)))
from lowpoly import gltf_io, rig_parts, stature  # noqa: E402

model = sys.argv[1]
mdir = os.path.dirname(os.path.abspath(model)); base = os.path.splitext(os.path.basename(model))[0]
out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(mdir, 'character')
A, tex_path = gltf_io.read_gltf(model)
cfg_path = os.path.join(mdir, base + '.character.json')
cfg = json.load(open(cfg_path, encoding='utf-8')) if os.path.exists(cfg_path) else {'options': []}
sub = A['subs'][0]
morphs = sub.get('morphs', [])
if not cfg['options'] and morphs:                          # no character file: one slider per pair of morph targets
    cfg['options'] = [{'id': 'body', 'label': 'Body', 'type': 'morph', 'min': -1, 'max': 1, 'default': 0,
                       'below': morphs[0]['name'], 'above': morphs[-1]['name']}]


def data_url(path):
    if not path or not os.path.exists(path): return ''
    return 'data:image/png;base64,' + base64.b64encode(open(path, 'rb').read()).decode()


masks = []                                                 # one per tone or color option, in order (the page takes the first six)
for o in cfg['options']:
    if o.get('type') in ('tone', 'color'):
        masks.append(data_url(o['mask'] if os.path.isabs(o['mask']) else os.path.join(mdir, o['mask'])) if o.get('mask') else '')
def find_tex(tp, d, b):
    t = tp if isinstance(tp, str) else (tp[0] if tp else None)
    if t and not os.path.isabs(t): t = os.path.join(d, os.path.basename(t))   # beside its own model, not the working folder
    if not t or not os.path.exists(t or ''):
        cand = os.path.join(d, b + '.png'); t = cand if os.path.exists(cand) else None
    return t


tex = find_tex(tex_path, mdir, base)
rel = lambda p_: p_ if os.path.isabs(p_) else os.path.join(mdir, p_)


def embed(path):                                           # a variant model: its mesh, texture and tone masks
    cp_ = rel(path); cd_ = os.path.dirname(cp_); cb_ = os.path.splitext(os.path.basename(cp_))[0]
    A2, tp2 = gltf_io.read_gltf(cp_); s2 = A2['subs'][0]
    if A2['bones'] != A['bones']: raise SystemExit('style variant %s: its skeleton differs from the model' % cp_)
    return {'v': s2['v'], 'idx': s2['i'], 'morphs': s2.get('morphs', []), 'tex': data_url(find_tex(tp2, cd_, cb_)),
            'masks': [data_url(os.path.join(cd_, os.path.basename(t['mask']))) if t.get('mask') else ''
                      for t in cfg['options'] if t.get('type') in ('tone', 'color')]}


def attach(a):                                             # a part worn over the model: its mesh, and its layers
    cp_ = rel(a['model']); A2, _ = gltf_io.read_gltf(cp_); s2 = A2['subs'][0]
    if A2['bones'] != A['bones']: raise SystemExit('attachment %s: its skeleton differs from the model' % cp_)
    return {'v': s2['v'], 'idx': s2['i'], 'morphs': s2.get('morphs', []), 'overlay': data_url(rel(a['overlay'])) if a.get('overlay') else '',
            'mask_overlays': [data_url(rel(m)) if m else '' for m in a.get('mask_overlays', [])]}


for o in cfg['options']:                                   # style choices: each its own mesh, texture and tone masks
    if o.get('type') != 'style': continue
    for ch in o['choices']:
        ch['thumb'] = data_url(rel(ch['thumb'])) if ch.get('thumb') else ''
        if ch.get('model'): ch['mesh'] = embed(ch.pop('model'))
        if ch.get('texture'): ch['texture'] = data_url(rel(ch['texture']))
        if ch.get('masks'): ch['masks'] = [data_url(rel(m)) if m else '' for m in ch['masks']]
        if ch.get('attach'): ch['attach'] = attach(ch['attach'])
for o in cfg['options']:                                   # a slider's change of light, one small map an end
    if o.get('shade'): o['shade'] = {end: data_url(rel(p)) for end, p in o['shade'].items()}
combos = [{'pick': c['pick'], 'mesh': embed(c['model'])} for c in cfg.get('style_models', [])]
for o in cfg['options']:                                   # skeleton options: each end's per-bone maps, row-major 3x3 per bone
    if o.get('type') != 'skeleton': continue
    for end, key in (('below', 'Mb'), ('above', 'Ma')):
        o[key] = [round(x, 6) for m in stature.maps(A, {n: tuple(f) for n, f in o.get(end, {}).items()}) for x in m]
names = A['bones']; J = rig_parts.joints(A)
head_y = J[names.index('head')][1] + 0.08 if 'head' in names else None
data = {'name': A.get('name', base), 'v': sub['v'], 'idx': sub['i'], 'morphs': morphs, 'bones': names, 'parent': A['parent'],
        'rest': A['rest'], 'inv': A['inv'], 'clips': A.get('anims', {}), 'idle': A.get('idle', ''), 'tex': data_url(tex),
        'masks': masks, 'options': cfg['options'], 'head_y': head_y, 'blends': cfg.get('clip_blends', []), 'combos': combos, 'shade': cfg.get('shade')}
page = open(os.path.join(here, 'character_page.html'), encoding='utf-8').read()
def share(d):
    """a picture or mesh that several choices carry (twelve faces on four skins) written once: 'shared' holds it, '@n' stands for it"""
    n, kept = {}, {}
    def walk(x, f): return {k: walk(v, f) for k, v in x.items()} if isinstance(x, dict) else [walk(v, f) for v in x] if isinstance(x, list) else f(x) if isinstance(x, str) and len(x) > 200 else x
    def count(s): n[s] = n.get(s, 0) + 1; return s
    walk(d, count); out = walk(d, lambda s: '@%d' % kept.setdefault(s, len(kept)) if n[s] > 1 else s); return dict(out, shared=list(kept))


data = share(data)
page = page.replace('__TITLE__', data['name'].replace('<', '')).replace('__DATA__', json.dumps(data))
os.makedirs(out, exist_ok=True)
dst = os.path.join(out, 'character.html'); open(dst, 'w', encoding='utf-8').write(page)
print('character viewer: %s (%d options: %s; %d morph targets; clips %s)' % (
    dst, len(cfg['options']), ', '.join(o['label'] for o in cfg['options']), len(morphs), ', '.join(data['clips']) or 'none'))

"""python on_ground.py <scene.json> <ground.ter.json> <out.ter.json> [x z]: every thing of a scene as a stand of a patch, moved by x, z; for lp ter render --with yes and lp scn bundle.
What lies on a top is left out, for a stand has no lift; a tinted thing gets a copy of its species with that colour."""
import json, os, sys

scene, ground, out = sys.argv[1:4]; dx, dz = [float(v) for v in sys.argv[4:6]] or (0, 0)
read = lambda p: json.load(open(p, encoding='utf-8'))
def write(p, d):
    with open(p, 'w', encoding='utf-8') as f: json.dump(d, f, indent=1)
G, left = read(ground), 0
for n, t in enumerate(read(scene)['things']):
    if '/' in t.get('id', '') or t.get('on'): left += 1; continue
    name = t.get('id', 'thing%d' % n).replace('.', '_'); path = os.path.join(os.path.dirname(scene), t['species'])
    if t.get('tint'):
        d = read(path); path = path[:-5] + '.' + name + '.json'
        for m in d['materials'].values(): m.update({'tint': {**m['tint'], **{k: v for k, v in t['tint'].items() if k in m['tint']}}} if m.get('tint') else {})
        write(path, d)
    G.setdefault('stands', []).append({**{k: t[k] for k in ('yaw_deg', 'seed', 'base', 'set', 'hide', 'state') if k in t}, 'id': name, 'at': [round(t['at'][0] + dx, 3), round(t['at'][1] + dz, 3)],
                                      'size_m': [1, 1], 'clear_m': 1.5, 'species': os.path.relpath(path, os.path.dirname(out) or '.').replace(os.sep, '/')})
write(out, G); print('%s: %d stands, %d things on tops left out' % (out, len(G['stands']), left))

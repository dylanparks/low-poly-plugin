"""Can one see from the game camera where a building is entered and where its windows are? The interface is scn_registry.py, 3; the rule with its numbers is in the docstring of str_shapes.py."""
import math

from lowpoly import settings
from lowpoly.fx import _cross, _dot, _mul, _add, _norm, _sub
from lowpoly.scn_registry import check

CAMERA, TURN = 40.0, 35.0                                        # degrees down, and to either side of square
DOOR, WINDOW = .75, .70                                          # shares that must be in sight. A cottage whose door (0.67) and windows (0.62) were hard to find from above set them


def _hit(P, T, o, d):
    for a, b, c in T:
        a, b, c = P[a], P[b], P[c]; e, f = _sub(b, a), _sub(c, a); h = _cross(d, f); k = _dot(e, h)
        if abs(k) < 1e-9: continue
        s = _sub(o, a); u = _dot(s, h) / k
        if not 0 <= u <= 1: continue
        q = _cross(s, e); v = _dot(d, q) / k
        if v >= 0 and u + v <= 1 and _dot(f, q) / k > 1e-4: return True
    return False


def seen(inst, camera=CAMERA, turn=TURN, n=(5, 8)):
    """[(piece, opening id, is it a door, share in sight, what hides it)] for the openings of closed walls: over cameras that look square on it and from `turn` degrees to each side, everything shown. A door behind a porch counts by the porch's front"""
    out = []; boxes = [(z, z.box()) for z in inst.pieces if z.mesh.P]
    for w in inst.pieces:
        if (w.data or {}).get('part') != 'wall' or not w.data.get('closed') or w.owner != 'base': continue
        for o in w.data['openings']:
            if min(o['width_m'], o['height_m']) < .4: continue                               # slits are not meant to be found
            f = _norm((o['out'][0], 0.0, o['out'][2])); r = (f[2], 0.0, -f[0]); got = tot = 0; stand = .09 + max([z.data['depth_m'] + .2 for z in inst.pieces if (z.data or {}).get('part') == 'porch' and z.k.get('of') == w.id and o['id'] in z.data['shelters']] or [0.0]); by = {}; a = math.radians(camera)
            for y in (-turn, 0.0, turn):
                c, s = math.cos(math.radians(y)), math.sin(math.radians(y)); h = _add(_mul(f, c), _mul(r, s)); d = (h[0] * math.cos(a), math.sin(a), h[2] * math.cos(a))
                for i in range(n[0]):
                    for j in range(n[1]):
                        p = _add(o['at'], _add(_mul(r, ((i + .5) / n[0] - .5) * o['width_m'] * .9), (f[0] * stand, (j + .5) / n[1] * o['height_m'], f[2] * stand))); tot += 1; far = _add(p, _mul(d, 60.0))
                        for z, (lo, hi) in boxes:
                            if (z.data or {}).get('part') == 'gloom' or any(max(p[k], far[k]) < lo[k] or min(p[k], far[k]) > hi[k] for k in range(3)): continue
                            if _hit(z.mesh.P, z.mesh.T, p, d): by[z.name] = by.get(z.name, 0) + 1; break
                        else: got += 1
            out.append((w.name, o['id'], o['height_m'] >= 1.5 and o['width_m'] >= .6 and o['sill_m'] < .8, got / float(tot), max(by, key=by.get) if by else None))
    return out


@check('scn.front_seen', min=1.0, level='warn', note='doors and windows as the game camera sees them (40 degrees down, up to 35 to the side), against the share that must be in sight: 0.75 of a door, 0.7 of a window. Under 1 a low eave '
       'hides them: roof "clear": ["door"], a smaller eave_m, a higher wall, or a porch across the eave (docstring of str_shapes.py)')
def _front(q):
    if q.kind != 'building': return None
    worst = None
    for i in q.instances[:1]:
        for w, o, door, share, by in seen(i, *settings.of(i.sp.d).eye()):
            v = share / (DOOR if door else WINDOW); worst = v if worst is None else min(worst, v)
            if v < 1: q.note('%s %s of %s: %.0f%% in sight from the game camera, %s hides the rest' % ('door' if door else 'window', o, w, 100 * share, by))
    return None if worst is None else round(worst, 3)

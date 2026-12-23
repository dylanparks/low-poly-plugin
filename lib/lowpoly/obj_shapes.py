"""Shapes for objects: furniture, containers, loot, sculpture. The interface is scn_registry.py, 1. Standard library only.
So far one small shape, which also shows how the others are written."""
import math

from lowpoly import scenery
from lowpoly.scn_registry import shape


@shape('disc', 'a flat round board: a table top, a lid, a plinth, a coin. Its pivot the middle of the underside', {
    'radius_m': ('num', 0.3, ''), 'thick_m': ('num', 0.03, ''), 'sides': ('int', 10, '6 for a coin, 10 to 14 for a table'), 'edge': ('material', None, 'the rim (default: the same)'), 'bottom': ('bool', True, 'closed below')},
    role='top', faults=lambda k: [] if k['radius_m'] > 0 and (k['thick_m'] or 0) > 0 and 3 <= k['sides'] <= 32 else ['radius_m and thick_m over 0, 3 to 32 sides'])
def _disc(k, R, job):
    n, r, t = k['sides'], k['radius_m'], k['thick_m']; m = scenery.Mesh(); skin = job.skin(); edge = job.skin('edge') or skin; at = lambda a, y: (r * math.cos(a * math.tau / n), y, -r * math.sin(a * math.tau / n)); w = 2 * r * math.sin(math.pi / n); b0 = edge.slice(R, t)
    m.face([at(a, t) for a in range(n)], skin)
    if k['bottom']: m.face([at(-a, 0.0) for a in range(n)], skin)
    for a in range(n): m.face([at(a, 0.0), at(a + 1, 0.0), at(a + 1, t), at(a, t)], edge, [edge.along(x, b0 + y) for x, y in ((a * w, 0), (a * w + w, 0), (a * w + w, t), (a * w, t))])
    job.solid(thick_m=t); return m

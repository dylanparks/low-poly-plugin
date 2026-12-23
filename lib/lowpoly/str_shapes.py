"""Shapes for structures: walls, roofs, floors, stairs, beams. The interface is scn_registry.py, 1. Standard library only.
So far one small shape, which also shows how the others are written."""
from lowpoly import scenery
from lowpoly.scn_registry import shape


@shape('panel', 'an upright slab: a plain wall, a partition, a door leaf. Runs along +X from its pivot, thick toward -Z, its face to +Z', {
    'size_m': ('vec3', [2, 2.6, 0.2], 'length, height, thickness'), 'back': ('material', None, 'the other side (default: the same)'),
    'rim': ('material', None, 'top and ends (default: the same)'), 'bottom': ('bool', False, 'closed below')},
    role='wall', faults=lambda k: ['size_m: over 0'] if min(k['size_m']) <= 0 else [])
def _panel(k, R, job):
    L, H, T = k['size_m']; m = scenery.Mesh(); front = job.skin(); back, rim = job.skin('back') or front, job.skin('rim') or front
    m.face([(0, 0, 0), (L, 0, 0), (L, H, 0), (0, H, 0)], front); m.face([(L, 0, -T), (0, 0, -T), (0, H, -T), (L, H, -T)], back)
    strip = lambda ps, long: m.face(ps, rim, [rim.along(a, b) for a, b in ((0, 0), (long, 0), (long, T), (0, T))])                 # a narrow face: along the trim, from the foot of its band
    strip([(0, H, 0), (L, H, 0), (L, H, -T), (0, H, -T)], L); strip([(L, 0, 0), (L, 0, -T), (L, H, -T), (L, H, 0)][1:] + [(L, 0, 0)], H); strip([(0, H, -T), (0, 0, -T), (0, 0, 0), (0, H, 0)], H)
    if k['bottom']: strip([(0, 0, -T), (L, 0, -T), (L, 0, 0), (0, 0, 0)], L)
    job.solid(thick_m=T, data={'path': [[0, 0], [L, 0]], 'height_m': H}); job.mark('collide.box', (L / 2, H / 2, -T / 2), size=(L, H, T)); return m

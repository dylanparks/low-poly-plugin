"""Finishing steps for structures, after assembly. The interface is scn_registry.py, 4. So far one small step, which also shows how the others are written."""
from lowpoly.scn_registry import after


@after('grime', 'dirt splashed up from the ground: walls, posts and beams darker toward the foot', {'height_m': ('num', 0.6, 'how far up'), 'amount': ('num', 0.35, '0 to 1, at the ground')}, order=50, rolls=False)
def _grime(inst, s):
    for p in inst.pieces:
        if p.role in ('wall', 'post', 'beam', 'foot', 'leg', 'panel'): inst.shade(p, lambda q, n: (1 - s['amount'] * max(0.0, 1 - max(0.0, q[1]) / max(1e-6, s['height_m'])),) * 3)

"""Checks for structures. The interface is scn_registry.py, 3. So far one small check, which also shows how the others are written."""
from lowpoly.scn_registry import check


@check('scn.wall_thin', min=0.18, level='warn', note='metres, the thinnest wall: under 0.18 it reads as a paper edge where it is cut or open. Partitions of planks are role "panel"')
def _wall_thin(q):
    walls = sorted({(p.thick_m, p.id) for i in q.instances for p in i.pieces if p.role == 'wall' and p.thick_m}) if q.species.rich and q.kind in ('building', 'kit') else []
    if walls and walls[0][0] < 0.18: q.note('%s is a wall %.2f m thick' % (walls[0][1], walls[0][0]))
    return walls[0][0] if walls else None

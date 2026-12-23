"""The finishing step that makes a ruin of a building, and an old thing of any other: ruin.py does it, and its dress() writes the setting and brings the materials and plants it needs."""
from lowpoly import ruin
from lowpoly.scn_registry import after

KEYS = {k: v for k, v in ruin.KEYS.items() if k != 'plants'}
KEYS.update({'core': ('str', None, 'written by dress: the material of broken faces and heaps'), 'timber': ('str', None, 'written by dress: the material of bared rafters and fallen beams'), 'green': ('bool', False, 'written by dress: the species has the plant groups')})


@after('ruin', 'collapse, wear and overgrowth from one number: ask ruin.dress(species, 0.5) for it, which also brings the pictures and plants', KEYS, order=20, sockets=lambda s: list(ruin.GROUPS) if s.get('green') else [])
def _ruin(inst, s): ruin.run(inst, s)

"""The field "built" of a species: the request a building was made from. Standard library only."""
from lowpoly.scn_registry import field


@field('built', 'the request a building was made from (str_build.py): change a word and make it again with lp build', None)
def _built(species, value): return [] if isinstance(value, dict) and ('style' in value or 'mix' in value) else ['built: the request it was made from, {"build", "style" or "mix", ...}']

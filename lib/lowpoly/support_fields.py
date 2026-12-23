"""The field "support" of a species: what the support check (str_support.py) cannot see, and what a fantasy build asks to be forgiven. Standard library only."""
from lowpoly.scn_registry import field


@field('support', 'what holds it up, where the shapes do not say it, and why a rule may be broken: for the check scn.support', {
    'system': ('str', None, 'how it is built, one of "systems" in profiles/structure/rules.json (box_frame, truss_roof, cruck, trabeated_stone ...): its spans, and a tie where the system has one'),
    'materials': ('dict', {}, '{material: what it really is}: "limewash": "cob". Names: "materials" in rules.json. Default: from the motif and the name'),
    'parts': ('dict', {}, '{piece, or a pattern as "tie*": {"material", "role", "span", "overhang": a class of rules.json, "mass_kg", "fill": share of its outline that is solid}}'),
    'on': (('ground', 'wall', 'ceiling', 'neighbours'), None, 'what carries the whole of it: a wall shelf, a hanging lamp, a kit piece between others (default: the ground; a kit piece its neighbours)'),
    'because': ('dict', {}, '{"test:piece": why}: excuses the one finding of that name, as the report prints it ("span:lintel", "ground:isle*"). why: words that a player could see the truth of, or {"reason": one of "reasons" in rules.json, "why"}')})
def _support(sp, v):
    from lowpoly import str_support
    return str_support.faults(sp, v)

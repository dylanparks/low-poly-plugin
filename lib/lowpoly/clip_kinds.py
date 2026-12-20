"""What a clip is for, read from its name unless the spec says otherwise. Standard library only.

One reading for every tool, so a clip is judged as the same kind everywhere (motion_quality.py's liveliness checks and the
leg checks in cli.py once read names with two different lists, so a clip could be a gait to one and an action to the other).

  death   death, dying, dead, die (as a word: die, die_drop, wolf_dies): read first, so a death variant named for what the
          body was doing (death_run, death_stand) is still a death
  idle    stand, idle, breathe, rest, sleep, sit, graze, perch, hover, spar, guard, stance, ready
  gait    walk, run, trot, gallop, canter, bound, hop, jog, sprint, fly, flap, glide, swim, crawl, slither, stalk, prowl
  action  anything else (an attack, a hit reaction, a roar, a fall that does not kill)

A spec's "clip_kinds" ({"prowl": "gait", "roar": "action", "collapse": "death"}), "standing_clips" (idle) and "walk_clip"
(gait) override the name; see spec_kinds()."""
import re

KINDS = ('idle', 'gait', 'action', 'death')
DEATH = re.compile(r'death|dying|dead|(?:^|[^a-z])die[sd]?(?:[^a-z]|$)')
IDLE = re.compile(r'stand|idle|breath|rest|sleep|sit|graze|perch|hover|spar|guard|stance|ready')
GAIT = re.compile(r'walk|run|trot|gallop|canter|bound|hop|jog|sprint|fly|flap|glide|swim|crawl|slither|stalk|prowl')


def kind_of(name, overrides=None):
    """the clip's kind: the override for that name if there is one, else read from the name as the module says"""
    if overrides and name in overrides: return overrides[name]
    n = name.lower()
    if DEATH.search(n): return 'death'
    if IDLE.search(n): return 'idle'
    if GAIT.search(n): return 'gait'
    return 'action'


def spec_kinds(spec):
    """the overrides a spec sets: its standing clips are idles, its walk clip a gait, then its "clip_kinds" over both"""
    kinds = {c: 'idle' for c in (spec.get('standing_clips') or [])}
    if spec.get('walk_clip'): kinds[spec['walk_clip']] = 'gait'
    kinds.update(spec.get('clip_kinds') or {})
    return kinds

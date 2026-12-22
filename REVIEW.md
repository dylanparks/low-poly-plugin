# What a review of this repository looks for

The tests already cover: headers that load, links and commands that exist, private paths, known game names, the glTF round trip, the
effects' simulation and sprites. Don't repeat them. Look for what they can't see, most harmful first:

1. **Copied work.** Everything here is original; games were measured for ranges only. Flag a recipe, example or descriptor that
   follows one existing asset part for part, even with other numbers, and any wording that points at a particular game.
2. **Rules that disagree.** A changed number, threshold or rule must agree with every other place that states it: the other skills,
   `lib/lowpoly/targets.json`, `lib/lowpoly/profiles/`, the README and what the code does. Grep for it. Quote both places.
3. **Rules too wide for their subject.** "Any model" or "never" must hold for animals, characters, scenery and effects alike, or name
   the kind it is for. (A tree has no skeleton to reference.)
4. **Quality weakened.** A budget, gate or check loosened or removed without a reason in the pull request.
5. **Code faults:** wrong results, crashes on valid input, output that changes between runs with one seed, a check that passes a bad
   asset or fails a good one.
6. **Reading cost.** A long story in a SKILL.md that a reference file could hold, or a rule explained in two places.

Report only what you have confirmed by reading both sides, with the file, the line and the fix. No praise, no style nits, no
restating the change. At most ten comments. If nothing is wrong, say so in one line.

"""A box-built winged insect bound in a hover, for the tests: its abdomen hangs lowest (its tip on the floor) and its six legs
dangle well above the ground, as a flyer's rig is often bound; the wings are one bone each, spread level. Standard library
only; written with box_quadruped.write(..., rig=RIG)."""
import box_quadruped as bq

BONES = ['root', 'thorax', 'head', 'ab1', 'ab2', 'ab3', 'fw_L', 'fw_R']
PARENT = [None, 0, 1, 1, 3, 4, 1, 1]
JOINT = {'root': (0, 0.8, 0), 'thorax': (0, 0.8, 0.02), 'head': (0, 0.8, 0.12), 'ab1': (0, 0.7, -0.1), 'ab2': (0, 0.45, -0.15),
         'ab3': (0, 0.2, -0.12), 'fw_L': (0.03, 0.9, -0.03), 'fw_R': (-0.03, 0.9, -0.03)}
for n, z in (('1', 0.06), ('2', 0.0), ('3', -0.06)):
    for side, x in (('L', 1), ('R', -1)):
        i = len(BONES)
        BONES += ['leg%s_fem_%s' % (n, side), 'leg%s_tib_%s' % (n, side), 'leg%s_tar_%s' % (n, side)]
        PARENT += [1, i, i + 1]
        JOINT['leg%s_fem_%s' % (n, side)] = (0.06 * x, 0.78, z); JOINT['leg%s_tib_%s' % (n, side)] = (0.16 * x, 0.6, z)
        JOINT['leg%s_tar_%s' % (n, side)] = (0.2 * x, 0.45, z)


def boxes():
    out = [('thorax', bq.box((-0.06, 0.74, -0.06), (0.06, 0.88, 0.08))), ('head', bq.box((-0.05, 0.76, 0.08), (0.05, 0.86, 0.18))),
           ('ab1', bq.box((-0.05, 0.45, -0.18), (0.05, 0.74, -0.06))), ('ab2', bq.box((-0.04, 0.2, -0.2), (0.04, 0.45, -0.1))),
           ('ab3', bq.box((-0.03, 0.0, -0.16), (0.03, 0.2, -0.08)))]
    for side, x in (('L', 1), ('R', -1)):
        out.append(('fw_' + side, bq.box((min(0.04 * x, 0.6 * x), 0.89, -0.1), (max(0.04 * x, 0.6 * x), 0.91, 0.02))))
    for n in '123':
        for side in 'LR':
            for a, b in (('fem', 'tib'), ('tib', 'tar')):
                j0, j1 = JOINT['leg%s_%s_%s' % (n, a, side)], JOINT['leg%s_%s_%s' % (n, b, side)]
                out.append(('leg%s_%s_%s' % (n, a, side), bq.box(tuple(min(p, q) - 0.015 for p, q in zip(j0, j1)),
                                                              tuple(max(p, q) + 0.015 for p, q in zip(j0, j1)))))
            j = JOINT['leg%s_tar_%s' % (n, side)]
            out.append(('leg%s_tar_%s' % (n, side), bq.box((j[0] - 0.015, j[1] - 0.12, j[2] - 0.015), (j[0] + 0.015, j[1], j[2] + 0.015))))
    return out


RIG = (BONES, PARENT, JOINT, boxes)

"""Finite non-thread assembly and whole-shelf rotation probes using original solids."""
import json
import math
import runpy
import sys
from pathlib import Path

source = Path(__file__).resolve().parent
root = source.parent
sys.argv = [str(source / 'build.py'), '--', '--out', '/tmp/roo-review-nonthread-build']
design = runpy.run_path(str(source / 'build.py'), run_name='__main__')
up = design['up']
spin = design['spin']
overlap = design['overlap']
fixed = design['fixed']
mast = design['mast']
foot = design['foot']
seat = design['seat']
hub = design['hub']
core = design['core']
lid = design['lid']
P = design['P']
fd = up(fixed, 13)


def along(points, step):
    for first, second in zip(points, points[1:]):
        length = math.dist(first, second)
        count = max(1, math.ceil(length / step))
        for i in range(count + 1):
            fraction = i / count
            yield tuple(a + (b - a) * fraction for a, b in zip(first, second))


def summary(values, step, basis):
    return {
        'sample_count': len(values),
        'maximum_intersection_mm3': max(values),
        'step_at_most_mm': step,
        'continuous_basis': basis,
    }


# The original build.py specifies this keyhole route for one leg. Six sockets
# are related by a 60-degree rotation, and all are tested in the assembled turn.
foot_points = [(-16, 29), (-16, 12), (-16, 2.1), (-13, 2.1),
               (-8, 2.1), (-3, 2.1), (0, 2.1), (0, 0)]
foot_positions = list(along(foot_points, .25))
foot_hits = []
for x, z in foot_positions:
    leg = spin(foot.translate((x, 0, -z)), 30)
    foot_hits.append(overlap(fd, leg) + overlap(leg, spin(leg, 60)))

# Seat keys enter the upward-open slots vertically. The reference is the
# finished slide mode; the other two levels are exact 220 mm translations.
seat_z = 43.8
seat_hits = []
for bottom in [seat_z + 28 - i * 18 / 72 for i in range(73)]:
    tile = up(seat, bottom)
    seat_hits.append(overlap(up(hub, seat_z), tile) +
                     overlap(tile, spin(tile, 60)))

# Axis guide: the hub enters before its upper post is installed, as specified
# by the assembly order. The start is 40 mm above the final placement.
guide_hits = []
for i in range(161):
    rotor = up(hub, seat_z + 40 - i * .25)
    guide_hits.append(overlap(fd, rotor))

# The thread route is checked elsewhere. This probes the retainer shoulder
# and tile relation once the T80 ring is seated; no vertical pull-force claim.
retainer_hits = []
for degree in range(0, 360, 5):
    tile = up(spin(seat, degree), seat_z + 10)
    ring = up(spin(core, degree), seat_z + 26.2)
    rotor = up(spin(hub, degree), seat_z)
    retainer_hits.append(overlap(tile, ring) + overlap(rotor, ring))

result = {'non_thread_paths': {
    'foot': summary(foot_hits, .25, 'undetermined between finite positions'),
    'seat': summary(seat_hits, .25, 'undetermined between finite positions'),
    'rotor_guide': summary(guide_hits, .25, 'undetermined between finite positions'),
    'retainer': summary(retainer_hits, 0, 'undetermined between finite angles; thread route separate'),
}}
result['non_thread_paths']['foot']['route_x_z_mm'] = foot_points
result['non_thread_paths']['seat']['bottom_z_range_mm'] = [seat_z + 10, seat_z + 28]
result['non_thread_paths']['rotor_guide']['rotor_bottom_z_range_mm'] = [seat_z, seat_z + 40]
result['non_thread_paths']['retainer']['angle_step_deg'] = 5
result['non_thread_paths']['retainer'].pop('step_at_most_mm')

# Each assembled level carries its six tiles and one ring with the hub. These
# probes include the local fixed axis and next post; level copies are genuine
# 220 mm translations and are measured independently.
for levels, count in (('standard_2', 2), ('extended_3', 3)):
    each = {}
    for index in range(count):
        z_shift = index * 220
        axis = up(fd, z_shift)
        post = up(mast, 85 + z_shift)
        cap = up(design['down'](lid, 111), z_shift) if index == count - 1 else None
        maximum = 0.0
        tested = 0
        for degree in range(0, 360, 5):
            rotor = up(spin(hub, degree), seat_z + z_shift)
            ring = up(spin(core, degree), seat_z + 26.2 + z_shift)
            tiles = [up(spin(seat, degree + offset), seat_z + 10 + z_shift)
                     for offset in range(0, 360, 60)]
            moving = [rotor, ring, *tiles]
            surroundings = [axis, post] + ([cap] if cap is not None else [])
            if index == 0:
                surroundings.extend(spin(foot, angle + 30) for angle in range(0, 360, 60))
            for part in moving:
                for static in surroundings:
                    maximum = max(maximum, overlap(part, static))
                    tested += 1
        each[str(index + 1)] = {
            'angle_samples': 72, 'angle_step_deg': 5,
            'pair_checks': tested, 'maximum_intersection_mm3': maximum,
            'continuous_basis': 'not established by finite angles',
        }
    result[levels] = each

(root / 'review_nonthread_partial.json').write_text(json.dumps(result, indent=2) + '\n')
print('NONTHREAD_REVIEW', json.dumps(result, ensure_ascii=False))

"""Finite Manifold penetration probes for every locked threaded body pair."""
import json
import math
import runpy
import sys
from pathlib import Path

source = Path(__file__).resolve().parent
root = source.parent
sys.argv = [str(source / 'build.py'), '--', '--out', '/tmp/roo-review-motion-volume-build']
s = runpy.run_path(str(source / 'build.py'), run_name='__main__')
up, down, overlap = s['up'], s['down'], s['overlap']
fixed, mast, lid, hub, core = (s['solids'][k] for k in ('fixed', 'mast', 'lid', 'hub', 'core'))
pairs = {
    '04_to_06': (up(fixed, 13), mast, 85, 220),
    '06_to_04': (up(mast, 85), fixed, 233, 220),
    '04_to_07': (up(fixed, 13), down(lid, 26), 85, 220),
    '03_to_02': (hub, core, 26.2, 220),
}
result = {}
for name, (lower, upper, shoulder, far_end) in pairs.items():
    def volume(gap=0, offset=0, azimuth=0, tilt=0):
        # Conjugated Y tilt changes its direction without spinning the thread
        # around Z; the relative screw phase stays fixed at every azimuth.
        moving = (upper.rotate((0, 0, -azimuth)).rotate((0, tilt, 0)).rotate((0, 0, azimuth))
                  if tilt else upper)
        moving = moving.translate((offset * math.cos(math.radians(azimuth)),
                                   offset * math.sin(math.radians(azimuth)), shoulder + gap))
        return overlap(lower, moving)
    axial = {str(v): volume(gap=v) for v in (.01, .29, .31, .5)}
    lateral = {}
    for mm in (.1, .2, .29, .31):
        vals = [volume(gap=.01, offset=mm, azimuth=i * 15) for i in range(24)]
        lateral[str(mm)] = {'angles': 24, 'min_intersection_mm3': min(vals),
                            'max_intersection_mm3': max(vals)}
    tilt_samples = {}
    for degree in (.01, .05, .1, .3, .5):
        vals = [volume(gap=.01, tilt=degree, azimuth=i * 15) for i in range(24)]
        tilt_samples[str(degree)] = {
            'angles': 24, 'min_intersection_mm3': min(vals),
            'max_intersection_mm3': max(vals),
            'far_end_geometric_shift_mm': round(far_end * math.sin(math.radians(degree)), 6),
        }
    result[name] = {
        'condition': 'fixed relative Z phase; rigid STL-derived solids; upper shoulder gap 0.01 mm for lateral/tilt',
        'axial': axial, 'lateral_all_azimuths': lateral, 'tilt_coupled': tilt_samples,
        'far_end_distance_mm': far_end,
        'upper_bound_status': 'not established: finite samples and shoulder/guide contact not interval certified',
        'full_shoulder_contact': 'zero tilt for ideal rigid planar shoulders',
        'one_sided_shoulder_contact': 'included in finite tilt probes, no global limit',
        'free_unscrewing': 'excluded: independent helical path permits larger axial travel',
    }
(root / 'review_motion_volume_partial.json').write_text(json.dumps(result, indent=2) + '\n')
print('MOTION_VOLUME', json.dumps(result))

"""Bound the wall around every r06 thread using distributed STL facets.

The radial inequality is a lower bound over an entire axial slab and all
angles.  A separate line through the solid supplies an upper witness; a
finite radial-ray scan is never treated as a continuous minimum.
"""
from pathlib import Path
import json
import math

from mathutils import Vector
from mathutils.bvhtree import BVHTree

from seat_provenance import read_stl, _material_segment, _interior_witness


DOMAINS = (
    ('02', 'core', 'female', 0., 5.2, 38.8, 41., 90.),
    ('03', 'hub', 'male', 26.2, 31., 24.3, 24.7, 35.),
    ('04', 'fixed', 'male', 72., 79.2, 13.8, 14.2, 16.5),
    ('04', 'fixed', 'female', 0., 7.6, 17., 19., 20.),
    ('06', 'mast', 'male', 148., 155.2, 13.8, 14.2, 16.5),
    ('06', 'mast', 'female', 0., 7.6, 17., 19., 20.),
    ('07', 'lid', 'female', 18.4, 26., 17., 19., 30.),
)


def clip_z(polygon, bound, keep_above):
    result = []
    for a, b in zip(polygon, polygon[1:] + polygon[:1]):
        da = a.z - bound if keep_above else bound - a.z
        db = b.z - bound if keep_above else bound - b.z
        if da >= -1e-7:
            result.append(a)
        if (da < 0 < db) or (db < 0 < da):
            t = da / (da - db)
            result.append(a + (b - a) * t)
    return result


def clipped_facets(facets, z0, z1, r0=None, r1=None):
    result = []
    for index, (tri, normal) in enumerate(facets):
        if abs(normal.z) >= .95 or max(p.z for p in tri) < z0 or min(p.z for p in tri) > z1:
            continue
        polygon = clip_z(clip_z(list(tri), z0, True), z1, False)
        if len(polygon) < 3:
            continue
        if ((polygon[1] - polygon[0]).cross(polygon[2] - polygon[0])).length < 1e-8:
            continue
        radii = [p.xy.length for p in polygon]
        if r0 is not None and min(radii) < r0 - .001:
            continue
        if r1 is not None and max(radii) > r1 + .001:
            continue
        for k in range(1, len(polygon) - 1):
            result.append((index, (polygon[0], polygon[k], polygon[k + 1])))
    return result


def radial_min_on_triangle(tri):
    a, b, c = (p.xy for p in tri)
    cross = lambda u, v: u.x * v.y - u.y * v.x
    signs = (cross(b - a, -a), cross(c - b, -b), cross(a - c, -c))
    if abs(cross(b - a, c - a)) > 1e-10 and (min(signs) >= 0 or max(signs) <= 0):
        return 0.
    best = math.inf
    for a, b in zip(tri, (tri[1], tri[2], tri[0])):
        d = b.xy - a.xy
        t = max(0., min(1., -a.xy.dot(d) / d.length_squared)) if d.length_squared else 0.
        best = min(best, (a.xy + d * t).length)
    return best


def _tree(triangles):
    vertices = []
    faces = []
    for tri in triangles:
        i = len(vertices)
        vertices.extend(tri)
        faces.append((i, i + 1, i + 2))
    return BVHTree.FromPolygons(vertices, faces, all_triangles=True)


def measure_domain(root, checks, part, key, side, z0, z1, inner_lo, inner_hi, outer_floor):
    stl = root / 'STL' / (checks['parts'][key]['name'] + '.stl')
    _, facets = read_stl(stl)
    inner = clipped_facets(facets, z0, z1, inner_lo, inner_hi)
    outer = clipped_facets(facets, z0, z1, outer_floor, None)
    if not inner or not outer:
        raise ValueError(f'empty screw-wall face class: {part} {side} {len(inner)} {len(outer)}')
    inner_max = max(p.xy.length for _, tri in inner for p in tri)
    outer_min = min(radial_min_on_triangle(tri) for _, tri in outer)
    lower = outer_min - inner_max
    if lower <= 0:
        raise ValueError(f'nonpositive radial bound: {part} {side} {lower}')
    record = {
        'part': part, 'side': side, 'z_range_mm': [z0, z1],
        'inner_radial_class_mm': [inner_lo, inner_hi], 'outer_radial_floor_mm': outer_floor,
        'inner_facets_after_clipping': len(inner), 'outer_facets_after_clipping': len(outer),
        'inner_max_radius_mm': round(inner_max, 6),
        'outer_min_radius_mm': round(outer_min, 6),
        'radial_lower_bound_mm': round(lower, 6),
        'lower_bound_basis': 'For every inner/outer point pair, Euclidean distance >= outer radius - inner radius >= min outer facet radius - max inner vertex radius; STL triangles are clipped to the complete axial slab.',
    }
    if part in ('04', '06') and side == 'female':
        # These receivers are much thicker than the corresponding male end.
        # A global minimum will be reported from the thinner male slab.
        record['status'] = 'lower_bound_only; thicker than male slab'
        return record
    outer_tri = [tri for _, tri in outer]
    outer_tree = _tree(outer_tri)
    full_tree = _tree([tri for tri, _ in facets])
    candidates = []
    for source_index, tri in inner:
        for p in tri:
            if p.xy.length < inner_max - .05:
                continue
            q, _, outer_index, distance = outer_tree.find_nearest(p)
            if q is not None and distance <= lower + .05:
                candidates.append((distance, p, q, tri, outer_tri[outer_index], source_index, outer[outer_index][0]))
    candidates.sort(key=lambda row: row[0])
    best = None
    for _, p, q, a, b, inner_id, outer_id in candidates:
        if best is not None and best[0] <= lower + .02:
            break
        witness = _interior_witness(full_tree, a, b, p, q)
        if witness is not None and (best is None or witness[0] < best[0]):
            best = (*witness, inner_id, outer_id)
    if best is None or best[0] > lower + .02:
        raise ValueError(f'no interior witness within 0.02 mm: {part} {side} lower={lower} candidates={len(candidates)} best={best}')
    distance, p, q, inner_id, outer_id = best
    record.update({
        'status': 'bounded_by_radial_inequality_and_interior_witness',
        'minimum_mm': round(distance, 6),
        'interior_witness_mm': round(distance, 6),
        'precision_mm': .02,
        'location_mm': [round(float(x), 6) for x in p],
        'opposing_location_mm': [round(float(x), 6) for x in q],
        'direction': [round(float(x), 7) for x in (q - p).normalized()],
        'source_face_ids': [inner_id, outer_id],
        'witness_count': len(candidates),
        'method': 'opposing_triangle_distance',
    })
    return record


def measure_all(root):
    root = Path(root)
    checks = json.loads((root / 'checks_r06.json').read_text())
    result = {}
    for args in DOMAINS:
        part, _, side = args[:3]
        result[f'{part}_{side}'] = measure_domain(root, checks, *args)
    (root / 'review_radial_walls_r06.json').write_text(json.dumps(result, indent=2) + '\n')
    return result

"""Identify r06 seat-slot and opposing hex-rim facets in the exported STL.

The source polygon is passed by build.py.  Labels are separate evidence and
must never affect the mesh or its STL serialization.
"""
from pathlib import Path
import hashlib
import json
import math
import struct

from mathutils import Vector
from mathutils.bvhtree import BVHTree

from cutout_distance import triangle_pair


def read_stl(path):
    data = Path(path).read_bytes()
    count = struct.unpack_from('<I', data, 80)[0]
    if len(data) != 84 + 50 * count:
        raise ValueError('STL facet count does not match file size')
    facets = []
    for index in range(count):
        values = struct.unpack_from('<12fH', data, 84 + 50 * index)
        p = tuple(Vector(values[3 + 3 * j:6 + 3 * j]) for j in range(3))
        normal = (p[1] - p[0]).cross(p[2] - p[0]).normalized()
        if normal.length < .99:
            raise ValueError(f'degenerate STL facet {index}')
        facets.append((p, normal))
    return data, facets


def rotate(point, degrees):
    a = math.radians(degrees)
    return Vector((point[0] * math.cos(a) - point[1] * math.sin(a),
                   point[0] * math.sin(a) + point[1] * math.cos(a), 0))


def classify(facets, outline, inradius):
    if len(outline) != 10 or inradius <= 0:
        raise ValueError('unexpected seat slot source')
    slots = {}
    rims = {}
    ambiguous = []
    for angle in range(0, 360, 60):
        polygon = [rotate(v, angle) for v in outline]
        slot_edges = []
        for a, b in zip(polygon, polygon[1:] + polygon[:1]):
            tangent = (b - a).normalized()
            # The source polygon winds counterclockwise.  After subtraction
            # its wall normal points into the polygon, opposite cutter normal.
            toward_slot = Vector((-tangent.y, tangent.x, 0))
            slot_edges.append((a, tangent, toward_slot))
        rim_normal = rotate((1, 0), angle)
        slots[str(angle)] = {str(i): [] for i in range(len(slot_edges))}
        rims[str(angle)] = []
        for index, (tri, normal) in enumerate(facets):
            z = [v.z for v in tri]
            if min(z) < 9.999 or max(z) > 26.201 or abs(normal.z) > .02:
                continue
            for edge_no, (anchor, tangent, wall_normal) in enumerate(slot_edges):
                if normal.dot(wall_normal) < .98:
                    continue
                plane = max(abs((v - anchor).dot(wall_normal)) for v in tri)
                projection = [(v - anchor).dot(tangent) for v in tri]
                edge_length = (polygon[(edge_no + 1) % len(polygon)] - anchor).length
                if plane <= .001 and min(projection) >= -.001 and max(projection) <= edge_length + .001:
                    slots[str(angle)][str(edge_no)].append(index)
            if normal.dot(rim_normal) > .98 and all(abs(v.dot(rim_normal) - inradius) <= .001 for v in tri):
                rims[str(angle)].append(index)
    slot_ids = [i for edges in slots.values() for ids in edges.values() for i in ids]
    rim_ids = [i for ids in rims.values() for i in ids]
    if len(slot_ids) != len(set(slot_ids)) or len(rim_ids) != len(set(rim_ids)):
        ambiguous.append('facet assigned to more than one source face')
    if set(slot_ids) & set(rim_ids):
        ambiguous.append('slot and rim classes overlap')
    if not slot_ids or not rim_ids or any(not any(edges.values()) for edges in slots.values()) or any(not ids for ids in rims.values()):
        ambiguous.append('empty sector class')
    if ambiguous:
        raise ValueError('; '.join(ambiguous))
    return slots, rims


def write_labels(stl_path, output_path, outline, inradius):
    data, facets = read_stl(stl_path)
    slots, rims = classify(facets, outline, inradius)
    record = {
        'stl_sha256': hashlib.sha256(data).hexdigest(),
        'triangle_count': len(facets),
        'source': 'build.py key(a.fit) polygon subtracted at z=10..28 from hexagon with flat inradius A=100.8',
        'outline_xy_mm': outline,
        'hex_flat_inradius_mm': inradius,
        'matching_plane_tolerance_mm': .001,
        'normal_dot_minimum': .98,
        'slot_triangles_by_sector_and_edge': slots,
        'rim_triangles_by_sector': rims,
    }
    Path(output_path).write_text(json.dumps(record, indent=2) + '\n')
    return record


def _inside(tree, point):
    votes = []
    for direction in ((.381, .591, .711), (.727, -.413, .549), (-.617, .349, .704)):
        ray = Vector(direction).normalized()
        origin = point + ray * .0001
        hits = 0
        for _ in range(100):
            location = tree.ray_cast(origin, ray, 1000)[0]
            if location is None:
                break
            hits += 1
            origin = location + ray * .0001
        votes.append(hits % 2 == 1)
    return all(votes)


def _material_segment(tree, p, q):
    d = q - p
    length = d.length
    if length <= .002:
        return False
    direction = d / length
    if tree.ray_cast(p + direction * .001, direction, length - .002)[0] is not None:
        return False
    for fraction in (.25, .5, .75):
        point = p + d * fraction
        nearest = tree.find_nearest(point)
        if nearest[0] is None or nearest[3] <= .001 or not _inside(tree, point):
            return False
    return True


def _shared_vertex(a, b):
    return any((p - q).length <= .001 for p in a for q in b)


def _interior_witness(tree, a, b, p, q):
    # The unconstrained shortest point pair can lie exactly on a slot edge.
    # Move each endpoint inside its tagged triangle and find a segment that
    # clears the distributed STL.  The reported lower/upper interval, not the
    # finite search alone, certifies the precision of the local result.
    best = None
    steps = (0, .0001, .0003, .001, .003, .01, .03, .1)
    for ep in steps:
        for eq in steps:
            for va in a:
                pp = p + (va - p) * ep
                for vb in b:
                    qq = q + (vb - q) * eq
                    d = (pp - qq).length
                    if best is not None and d >= best[0]:
                        continue
                    if _material_segment(tree, pp, qq):
                        best = d, pp, qq
    return best


def measure(root):
    root = Path(root)
    checks = json.loads((root / 'checks_r06.json').read_text())
    stl = root / 'STL' / (checks['parts']['hub']['name'] + '.stl')
    label = json.loads((root / 'seat_source_faces_r06.json').read_text())
    data, facets = read_stl(stl)
    if hashlib.sha256(data).hexdigest() != label['stl_sha256'] or len(facets) != label['triangle_count']:
        raise ValueError('source labels do not describe the distributed STL')
    slots, rims = classify(facets, label['outline_xy_mm'], label['hex_flat_inradius_mm'])
    if slots != label['slot_triangles_by_sector_and_edge'] or rims != label['rim_triangles_by_sector']:
        raise ValueError('source face labels differ from distributed STL facets')
    vertices = []
    faces = []
    for tri, _ in facets:
        i = len(vertices)
        vertices.extend(tri)
        faces.append((i, i + 1, i + 2))
    tree = BVHTree.FromPolygons(vertices, faces, all_triangles=True)
    best = None
    global_lower = math.inf
    count = 0
    adjacent = 0
    per_sector = {}
    for sector, edges in slots.items():
        left = [i for group in edges.values() for i in group]
        right = rims[sector]
        candidates = []
        for i in left:
            a = facets[i][0]
            for j in right:
                b = facets[j][0]
                if _shared_vertex(a, b):
                    adjacent += 1
                    continue
                p, q = triangle_pair(a, b)
                distance = (q - p).length
                count += 1
                if distance <= .002:
                    raise ValueError('unclassified touching faces without a shared vertex')
                candidates.append((distance, i, j, p, q))
        if not candidates:
            raise ValueError(f'no separate opposing faces in sector {sector}')
        lower = min(row[0] for row in candidates)
        global_lower = min(global_lower, lower)
        witness = None
        for distance, i, j, p, q in candidates:
            if distance > lower + .002:
                continue
            result = _interior_witness(tree, facets[i][0], facets[j][0], p, q)
            if result is not None and (witness is None or result[0] < witness[0]):
                witness = (*result, i, j)
        if witness is None or witness[0] > lower + .002:
            raise ValueError(f'no material-interior witness within precision in sector {sector}')
        per_sector[sector] = {'lower_mm': round(lower, 6), 'interior_witness_mm': round(witness[0], 6)}
        if best is None or witness[0] < best[0]:
            best = witness
    distance, p, q, i, j = best
    if distance - global_lower > .002:
        raise ValueError('global material witness is outside measurement precision')
    clearance = min(tree.find_nearest(p + (q - p) * t)[3] for t in (.25, .5, .75))
    record = {
        'minimum_mm': round(distance, 6),
        'certified_lower_mm': round(global_lower, 6),
        'interior_witness_mm': round(distance, 6),
        'interior_witness_clearance_mm': round(clearance, 6),
        'location_mm': [round(float(x), 6) for x in p],
        'opposing_location_mm': [round(float(x), 6) for x in q],
        'direction': [round(float(x), 7) for x in (q - p).normalized()],
        'sample_count': count,
        'method': 'opposing_triangle_distance',
        'precision_mm': .002,
        'domain': '03 vertical key-slot source facets z10..26.2 versus same-sector hex outer-flat source facets; nonadjacent STL triangle point pairs with open material segment, all six sectors',
        'stl_sha256': label['stl_sha256'],
        'source_face_ids': [i, j],
        'slot_facets': sum(len(ids) for edges in slots.values() for ids in edges.values()),
        'rim_facets': sum(len(ids) for ids in rims.values()),
        'sector_minimum_mm': per_sector,
        'shared_vertex_pairs_excluded': adjacent,
        'limit': 'The reported lower/witness interval applies to nonincident slot/rim STL facet pairs in the stated domain. Shared opening edges and face pairs incident to them are excluded; their zero distance is not a material wall. A boundary shortest pair can have no interior segment, so the nearby material-interior witness is used. This is not a global surface minimum or a strength/print guarantee.',
    }
    (root / 'review_wall_seat_cutout.json').write_text(json.dumps(record, indent=2) + '\n')
    return record

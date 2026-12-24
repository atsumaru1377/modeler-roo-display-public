"""Four Roo thread coupons using the uncorrected core_v02 radial equations, in mm."""
import argparse
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Matrix
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mesh_harness as mh

PITCH = 2.4
DEPTH = 0.8
CREST = 0.4
MALE_HEIGHT = 4.8
SOCKET_DEPTH = 5.2
CLEARANCE = 0.30
STEP = 0.06
SEGMENTS = 256


def samples(start, end, extras=()):
    count = math.ceil((end - start) / STEP)
    return sorted(set([start + (end - start) * i / count for i in range(count + 1)]
                      + [v for v in extras if start <= v <= end]))


def thread(s, theta):
    phase = (s - PITCH * theta / math.tau) % PITCH
    distance = min(phase, PITCH - phase)
    return max(0.0, min(DEPTH, DEPTH + CREST / 2 - distance))


def male_radius(s, theta, root):
    envelope = min(DEPTH, max(0.0, s), max(0.0, MALE_HEIGHT - s - 0.35))
    tip = max(0.0, s - (MALE_HEIGHT - 0.35))
    return root + min(thread(s, theta), envelope) - tip


def female_radius(s, theta, root):
    end_relief = min(DEPTH, max(0.0, SOCKET_DEPTH - s))
    return root + CLEARANCE + max(min(thread(s, theta), end_relief), DEPTH - s)


def objects(diameter):
    crest = diameter / 2
    root = crest - DEPTH
    bore = crest - 5  # Retain the r05 coupon's through hole.
    male_rows = [(0, crest + 3), (3, crest + 3)]
    male_rows += [(3 + s, lambda theta, s=s: male_radius(s, theta, root))
                  for s in samples(0, MALE_HEIGHT, (0.8, 3.65, 4.45))]
    # Keep the baseline's 0.2 mm chamfer on the inside of the male tip.
    male_rows += [(7.8, bore + 0.2), (7.6, bore), (0, bore)]
    female_rows = [(0, crest + 5), (8, crest + 5),
                   (8, root + CLEARANCE), (SOCKET_DEPTH, root + CLEARANCE)]
    female_rows += [(s, lambda theta, s=s: female_radius(s, theta, root))
                    for s in reversed(samples(0, SOCKET_DEPTH, (0.8, 4.4, 4.8)))
                    if s != SOCKET_DEPTH]
    return (mh.revolve(f"roo_t{diameter}_male_r01", male_rows, SEGMENTS),
            mh.revolve(f"roo_t{diameter}_female_r01", female_rows, SEGMENTS))


def tree(obj, matrix=None):
    obj.data.calc_loop_triangles()
    vertices = [v.co if matrix is None else matrix @ v.co for v in obj.data.vertices]
    return BVHTree.FromPolygons(vertices, [tuple(t.vertices) for t in obj.data.loop_triangles], all_triangles=True)


def mesh_radial_measurement(male, female, diameter):
    """Measure radii from generated mesh rings at the aligned seated pose."""
    root = diameter / 2 - DEPTH
    male_count = len(samples(0, MALE_HEIGHT, (0.8, 3.65, 4.45)))
    male_rows = [male.data.vertices[i * SEGMENTS:(i + 1) * SEGMENTS]
                 for i in range(2, 2 + male_count)]
    female_rows = [female.data.vertices[i * SEGMENTS:(i + 1) * SEGMENTS]
                   for i in range(3, len(female.data.vertices) // SEGMENTS)]
    female_rows.sort(key=lambda row: row[0].co.z)
    minimum = float("inf")
    maximum_error = 0.0
    for male_row in male_rows:
        s = male_row[0].co.z - 3
        lower = max(i for i, row in enumerate(female_rows) if row[0].co.z <= s + 1e-5)
        upper = min(lower + 1, len(female_rows) - 1)
        z0, z1 = female_rows[lower][0].co.z, female_rows[upper][0].co.z
        weight = 0 if z1 == z0 else (s - z0) / (z1 - z0)
        for j, vertex in enumerate(male_row):
            theta = math.tau * j / SEGMENTS
            rm = math.hypot(vertex.co.x, vertex.co.y)
            f0, f1 = female_rows[lower][j].co, female_rows[upper][j].co
            rf = (1 - weight) * math.hypot(f0.x, f0.y) + weight * math.hypot(f1.x, f1.y)
            maximum_error = max(maximum_error, abs(rm - male_radius(s, theta, root)),
                                abs(rf - female_radius(s, theta, root)))
            minimum = min(minimum, rf - rm)
    # Piecewise linear rows can deviate by at most half an axial step at a flank.
    tolerance = STEP / 2 + 0.001
    if minimum < CLEARANCE - tolerance or maximum_error > tolerance:
        raise ValueError(f"mesh profile mismatch: gap={minimum}, error={maximum_error}")
    return round(minimum, 5), round(maximum_error, 5)


def motion(male, female, diameter):
    mesh_gap, equation_error = mesh_radial_measurement(male, female, diameter)
    male_tree = tree(male)
    # The female is 3+gap above the bed; positive orientation increases with gap.
    # Tightening from gap=4.8 to zero therefore rotates clockwise by two turns.
    poses = 24
    for i in range(1, poses + 1):
        gap = MALE_HEIGHT * i / poses
        transform = Matrix.Translation((0, 0, 3 + gap)) @ Matrix.Rotation(math.tau * gap / PITCH, 4, "Z")
        if male_tree.overlap(tree(female, transform)):
            raise ValueError(f"mesh intersection at axial gap {gap:g} mm")
    seated = Matrix.Translation((0, 0, 3.01))
    if male_tree.overlap(tree(female, seated)):
        raise ValueError("mesh intersection at 0.01 mm shoulder gap")
    return {"method": "Triangle BVH of actual generated meshes, not strength or printed fit",
            "insertion_clear": True, "seated_clear": True,
            "insertion_pose_count": poses, "seated_probe_gap_mm": 0.01,
            "shoulder_gap_mm": 0, "shoulder_contact": "male z=3 / female lower z=0 at world z=3",
            "axis": "+Z", "female_rotation_from_gap_rad": "2*pi*gap/2.4",
            "tightening": "clockwise from above as gap falls from 4.8 to 0",
            "measured_seated_mesh_radial_gap_mm": mesh_gap,
            "measured_mesh_equation_max_error_mm": equation_error,
            "row_interpolation_tolerance_mm": STEP / 2 + 0.001,
            "circumferential_segments": SEGMENTS, "axial_step_max_mm": STEP}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    root_out = args.out.resolve()
    for folder in ("STL", "checks", "views"):
        (root_out / folder).mkdir(parents=True, exist_ok=True)
    mh.setup_scene()
    for diameter in (36, 80):
        male, female = objects(diameter)
        for obj in (male, female):
            report = {"parameters": {"male_crest_diameter_mm": diameter,
                         "male_root_radius_mm": diameter / 2 - DEPTH,
                         "male_bore_diameter_mm": diameter - 10,
                         "pitch_mm": PITCH, "lead_mm": PITCH,
                         "radial_clearance_mm": CLEARANCE, "female_phase_deg": 0,
                         "male_thread_height_mm": MALE_HEIGHT, "female_thread_depth_mm": SOCKET_DEPTH},
                      "mesh": mh.check_mesh(obj)}
            stl = mh.export_stl(obj, root_out / "STL" / f"{obj.name}.stl")
            report["stl"] = mh.check_export(stl, report["mesh"])
            (root_out / "checks" / f"{obj.name}.json").write_text(json.dumps(report, indent=2) + "\n")
            for other in bpy.data.objects:
                if other.type == "MESH":
                    other.hide_render = other != obj
            mh.render_views(obj, root_out / "views")
        report = {"motion": motion(male, female, diameter)}
        (root_out / "checks" / f"roo_t{diameter}_pair_r01.json").write_text(json.dumps(report, indent=2) + "\n")
        print(f"T{diameter}: checked 2 parts and {report['motion']['insertion_pose_count']} insertion poses", flush=True)


if __name__ == "__main__":
    main()

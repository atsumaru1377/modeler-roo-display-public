"""Render matching front, side and top views of the saved r05/r06 3-level CAD."""
import argparse
from pathlib import Path
import bpy
from mathutils import Vector

p = argparse.ArgumentParser()
p.add_argument('--blend', type=Path, required=True)
p.add_argument('--out', type=Path, required=True)
p.add_argument('--label', required=True)
a = p.parse_args(__import__('sys').argv[__import__('sys').argv.index('--')+1:])
bpy.ops.wm.open_mainfile(filepath=str(a.blend.resolve()))
a.out.mkdir(parents=True, exist_ok=True)
for o in bpy.data.objects:
    n = o.name
    if o.type != 'MESH':
        continue
    if n in ('core.002','hub.002','fixed.002','mast.001','lid.002') or (n.startswith('tile.') and n[5:].isdigit() and 12 <= int(n[5:]) <= 17):
        o.hide_render = False
    if n == 'lid.001':
        o.hide_render = True
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.samples = 12
cam = scene.camera
for name, direction, target, span, width, height in (
    ('front', (0,-1,0), (0,0,270), 850, 1100, 790),
    ('side', (1,0,0), (0,0,270), 850, 1100, 790),
    ('top', (0,0,1), (0,0,270), 675, 1040, 1040),
):
    v = Vector(direction).normalized()
    cam.data.type = 'ORTHO'; cam.data.ortho_scale = span
    cam.location = Vector(target)+v*1600
    cam.rotation_euler = (-v).to_track_quat('-Z','Y').to_euler()
    scene.render.resolution_x=width;scene.render.resolution_y=height
    scene.render.resolution_percentage=100
    scene.render.filepath=str(a.out/f'{a.label}_{name}.png')
    bpy.ops.render.render(write_still=True)

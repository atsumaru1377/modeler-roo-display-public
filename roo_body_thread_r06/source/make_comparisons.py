"""Compose saved old/new CAD renders side by side."""
from pathlib import Path
import bpy
from mathutils import Vector

root=Path(__file__).resolve().parents[1]
repo=root.parent
out=root/'comparisons'
out.mkdir(exist_ok=True)
scenes={
 'standard_front':(repo/'roo_r05/front_r05.png',root/'front_r06.png'),
 'standard_side':(repo/'roo_r05/side_r05.png',root/'side_r06.png'),
 'standard_top':(repo/'roo_r05/top_r05.png',root/'top_r06.png'),
 'extension_front':(out/'old_extension_front.png',out/'new_extension_front.png'),
 'extension_side':(out/'old_extension_side.png',out/'new_extension_side.png'),
 'extension_top':(out/'old_extension_top.png',out/'new_extension_top.png'),
}
for label,(old,new) in scenes.items():
 bpy.ops.wm.read_factory_settings(use_empty=True)
 scene=bpy.context.scene
 scene.render.engine='BLENDER_EEVEE'
 scene.render.resolution_x=1800;scene.render.resolution_y=900
 scene.render.resolution_percentage=100
 scene.render.image_settings.file_format='PNG'
 for index,path in enumerate((old,new)):
  image=bpy.data.images.load(str(path.resolve()))
  w,h=image.size
  scale=min(860/w,840/h)
  material=bpy.data.materials.new(path.stem);material.use_nodes=True
  nodes=material.node_tree.nodes;nodes.clear()
  texture=nodes.new('ShaderNodeTexImage');texture.image=image
  emission=nodes.new('ShaderNodeEmission')
  output=nodes.new('ShaderNodeOutputMaterial')
  material.node_tree.links.new(texture.outputs['Color'],emission.inputs['Color'])
  material.node_tree.links.new(emission.outputs[0],output.inputs['Surface'])
  x=-450 if index==0 else 450
  bpy.ops.mesh.primitive_plane_add(size=2,location=(x,0,0))
  panel=bpy.context.object;panel.name='r05' if index==0 else 'r06'
  panel.dimensions=(w*scale,h*scale,0)
  bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
  panel.data.materials.append(material)
 camera_data=bpy.data.cameras.new('comparison')
 camera_data.type='ORTHO';camera_data.ortho_scale=1800
 camera=bpy.data.objects.new('comparison',camera_data);scene.collection.objects.link(camera)
 camera.location=(0,0,10);camera.rotation_euler=(0,0,0)
 # A camera points toward -Z in its default orientation.
 scene.camera=camera
 scene.render.filepath=str(out/f'{label}.png')
 bpy.ops.render.render(write_still=True)

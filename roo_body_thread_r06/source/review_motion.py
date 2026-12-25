"""Discrete STL motion probes; this does not certify continuous bounds."""
from pathlib import Path
import argparse,json,math,sys
import bpy
from mathutils import Matrix
from mathutils.bvhtree import BVHTree

p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);root=a.root.resolve();checks=json.loads((root/'checks_r06.json').read_text())
def load(key):
    bpy.ops.object.select_all(action='DESELECT')
    bpy.ops.wm.stl_import(filepath=str(root/'STL'/(checks['parts'][key]['name']+'.stl')))
    o=bpy.context.object;o.data.calc_loop_triangles()
    return [v.co.copy() for v in o.data.vertices],[tuple(t.vertices) for t in o.data.loop_triangles]
def tree(m,mat=None):
    v,f=m;return BVHTree.FromPolygons([mat@x if mat else x for x in v],f,all_triangles=True)
T=lambda x=0,y=0,z=0:Matrix.Translation((x,y,z))
R=lambda axis,angle:Matrix.Rotation(angle,4,axis)
models={k:load(k) for k in ('fixed','mast','lid','hub','core','tile','foot')}
fixed={k:tree(v) for k,v in models.items()}
def intersect(lower,upper,mat):return len(fixed[lower].overlap(tree(models[upper],mat)))
pairs={
 '04_to_06':('fixed','mast',72,0),
 '06_to_04':('mast','fixed',148,0),
 '04_to_07':('fixed','lid',72,26),
 '03_to_02':('hub','core',26.2,0),
}
result={}
for name,(low,high,shoulder,flip) in pairs.items():
    pose=lambda gap=0,dx=0,dy=0,tilt=0,az=0: T(dx,dy,shoulder+gap)@R('Z',az)@R('Y',tilt)@R('Z',-az)@(T(z=26)@R('X',math.pi) if flip else Matrix.Identity(4))
    result[name]={
      'condition':'fixed relative Z rotation; parallel axes except tilt probes; 0.01 mm shoulder gap for lateral/tilt',
      'axial_overlap_triangles':{str(v):intersect(low,high,pose(gap=v)) for v in (.01,.29,.31,.5)},
      'lateral_all_azimuths':{},'tilt_coupled':{},'bound_status':'not_established_by_finite_samples'}
    for mm in (.29,.31):
        vals=[intersect(low,high,pose(gap=.01,dx=mm*math.cos(i*math.tau/24),dy=mm*math.sin(i*math.tau/24))) for i in range(24)]
        result[name]['lateral_all_azimuths'][str(mm)]={'sample_count':24,'min_overlap_triangles':min(vals),'max_overlap_triangles':max(vals)}
    for deg in (.1,.3,.5):
        vals=[intersect(low,high,pose(gap=.01,tilt=math.radians(deg),az=i*math.tau/24)) for i in range(24)]
        result[name]['tilt_coupled'][str(deg)]={'sample_count':24,'min_overlap_triangles':min(vals),'max_overlap_triangles':max(vals)}
# The 2- and 3-level builds repeat the same local spindle/rotor section
# at z+220; changing the translation does not alter triangle overlap.
rotation={}
for name,axis,basez in (('standard_2','fixed',13),('extended_3','mast',85)):
    axtree=tree(models[axis],T(z=basez))
    vals=[]
    for degree in range(360):
        moving=tree(models['hub'],T(z=43.8)@R('Z',math.radians(degree)))
        vals.append(len(axtree.overlap(moving)))
    rotation[name]={'sample_count_per_level':360,'maximum_triangle_crossings':max(vals),'first_crossing_deg':next((i for i,v in enumerate(vals) if v),None),'zero_degrees':sum(v==0 for v in vals),
                    'level_translation_mm':220,'continuous_basis':'not established from finite angles'}
result['rotation']=rotation
a.out.write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({k:{'axial':v['axial_overlap_triangles'],'lateral':v['lateral_all_azimuths']} for k,v in result.items() if k in pairs},indent=2))
print('ROTATION',rotation)

"""Review measurements from exported r06 STL triangle surfaces (Blender 5.2)."""
from pathlib import Path
import argparse
import json
import math
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from cutout_distance import measure
from review_radial_walls import measure_all
from seat_provenance import measure as measure_seat

p=argparse.ArgumentParser()
p.add_argument('--root',type=Path,required=True)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
root=a.root.resolve()
checks=json.loads((root/'checks_r06.json').read_text())

def mesh(key):
    path=root/'STL'/(checks['parts'][key]['name']+'.stl')
    bpy.ops.object.select_all(action='DESELECT')
    bpy.ops.wm.stl_import(filepath=str(path))
    obj=bpy.context.object
    obj.data.calc_loop_triangles()
    verts=[v.co.copy() for v in obj.data.vertices]
    faces=[tuple(t.vertices) for t in obj.data.loop_triangles]
    return BVHTree.FromPolygons(verts,faces,all_triangles=True),obj

def rays(tree,z_values,theta_values,window):
    best=None;count=0
    for z in z_values:
        for theta in theta_values:
            direction=Vector((math.cos(theta),math.sin(theta),0))
            start=Vector((0,0,z));hits=[];offset=0.
            for _ in range(20):
                point,normal,face,distance=tree.ray_cast(start+direction*offset,direction,150-offset)
                if point is None:break
                r=point.x*direction.x+point.y*direction.y
                if not hits or r-hits[-1][0]>.002:hits.append((r,point,normal))
                offset=r+.003
            intervals=[]
            for left,right in zip(hits[::2],hits[1::2]):
                if not window(left[0],right[0],z,theta):continue
                # Ignore a grazing ray and mesh-adjacent zero-length crossings.
                if abs(left[2].dot(direction))<.20 or abs(right[2].dot(direction))<.20:continue
                thickness=right[0]-left[0]
                if thickness<=.02:continue
                intervals.append((thickness,left,right))
            for thickness,left,right in intervals:
                count+=1
                if best is None or thickness<best[0]:best=(thickness,left,right,z,theta)
    if best is None:raise ValueError('no opposing triangle pair in domain')
    thickness,left,right,z,theta=best
    return {'minimum_mm':round(thickness,4),
            'location_mm':[round(x,4) for x in left[1]],
            'direction':[round(math.cos(theta),6),round(math.sin(theta),6),0],
            'opposing_location_mm':[round(x,4) for x in right[1]],
            'sample_count':count,'method':'opposing_triangle_distance',
            'precision_mm':.2,'domain':'radial material interval between consecutive opposing STL triangles; axial step 0.2 mm; 64 azimuths'}

angles=[2*math.pi*i/64 for i in range(64)]
spaces=lambda lo,hi:[round(lo+.2*i,5) for i in range(math.floor((hi-lo)/.2)+1)]
base,base_obj=mesh('fixed');mast,mast_obj=mesh('mast');hub,hub_obj=mesh('hub');ring,ring_obj=mesh('core');lid,lid_obj=mesh('lid')
samples={}
samples['02']=rays(ring,spaces(.2,9.8),angles,lambda l,r,z,t: 35<l<45 and r>90)
samples['03']=rays(hub,spaces(26.4,30.8),angles,lambda l,r,z,t: 20<l<30 and 35<r<45)
samples['04']=rays(base,spaces(72.2,79.0),angles,lambda l,r,z,t: 10<l<16 and 16<r<22)
samples['06']=rays(mast,spaces(148.2,155.0),angles,lambda l,r,z,t: 10<l<16 and 16<r<22)
samples['07']=rays(lid,spaces(18.6,25.8),angles,lambda l,r,z,t: 15<l<21 and r>40)
(root/'review_radial_samples_r06.json').write_text(json.dumps(samples,indent=2)+'\n')
bounded=measure_all(root)
wall={}
for part,side in (('02','female'),('03','male'),('04','male'),('06','male'),('07','female')):
    record=bounded[f'{part}_{side}']
    wall[part]={
        'minimum_mm':record['interior_witness_mm'],
        'bounded_minimum_mm':record['interior_witness_mm'],
        'certified_lower_mm':record['radial_lower_bound_mm'],
        'location_mm':record['location_mm'],
        'opposing_location_mm':record['opposing_location_mm'],
        'direction':record['direction'],
        'sample_count':record['inner_facets_after_clipping']+record['outer_facets_after_clipping'],
        'method':'opposing_triangle_distance',
        'precision_mm':record['precision_mm'],
        'domain':f"{part} {side} full STL triangle axial slab {record['z_range_mm']} mm, all angles; inner/outer radial classes {record['inner_radial_class_mm']} / >= {record['outer_radial_floor_mm']} mm; radial lower bound and solid-interior witness",
        'ray_sample_minimum_mm':samples[part]['minimum_mm'],
        'ray_sample_count':samples[part]['sample_count'],
        'measurement_limit':'Bound applies to named screw-side slab and classified opposing faces, not every surface or print strength.',
    }
    if part in ('04','06'):
        wall[part]['female_receiver_lower_bound_mm']=bounded[f'{part}_female']['radial_lower_bound_mm']
def inside(tree,point):
    ray=Vector((.381,.591,.711)).normalized()
    hits=0;origin=point+ray*.0001
    for _ in range(100):
        location,normal,index,distance=tree.ray_cast(origin,ray,1000)
        if location is None:break
        hits+=1;origin=location+ray*.0001
    return hits%2==1

wall['foot_cutout']=measure(
    base_obj,
    lambda c,n: 40<c.xy.length<110 and 1<c.z<7 and abs(n.z)<.2,
    lambda c,n: 111.8<c.xy.length<112.2 and 1<c.z<7 and abs(n.z)<.2,
    lambda p:1<p.z<7 and inside(base,p))
wall['foot_cutout']['domain']='04 foot keyhole wall r40..110, z1..7 versus disk rim r111.8..112.2; all six sectors; no shared edge'
wall['foot_cutout']['ray_sample_minimum_mm']=None
wall['foot_cutout']['measurement_limit']='Minimum is for the classified keyhole/rim triangle faces, not every face of part 04.'
wall['seat_cutout']=measure_seat(root)
wall['seat_cutout']['bounded_minimum_mm']=wall['seat_cutout']['minimum_mm']
wall['seat_cutout']['ray_sample_minimum_mm']=None
for part,record in wall.items():
    (root/f'review_wall_{part}.json').write_text(json.dumps(record,indent=2)+'\n')
(root/'review_walls_r06.json').write_text(json.dumps({'walls':wall,'status':'measured in the stated finite and bounded domains'},indent=2)+'\n')
print(json.dumps({k:v['minimum_mm'] for k,v in wall.items()},indent=2))

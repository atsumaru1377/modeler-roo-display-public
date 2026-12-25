"""Continuous triangle-sweep test for non-thread straight insertion segments.

Each moving STL triangle sweeps the convex hull of its start and end triangles.
Separating-axis checks test that prism against all static STL triangles whose
axis-aligned bounds meet it. Boundary-only contact is reported separately.
"""
from pathlib import Path
import json
import math
import struct
import sys

import numpy as np

root=Path(sys.argv[sys.argv.index('--')+1]).resolve()
checks=json.loads((root/'checks_r06.json').read_text())


def load(part):
    path=root/'STL'/(checks['parts'][part]['name']+'.stl')
    data=path.read_bytes()
    count=struct.unpack_from('<I',data,80)[0]
    dtype=np.dtype([('normal','<f4',(3,)),('points','<f4',(3,3)),('attribute','<u2')])
    faces=np.frombuffer(data,dtype=dtype,count=count,offset=84)
    assert len(data)==84+count*50
    return faces['points'].astype(np.float64)


def spin(points,degree):
    a=math.radians(degree);c=math.cos(a);s=math.sin(a)
    return points @ np.array([[c,s,0],[-s,c,0],[0,0,1]])


def strict_prism_cross(a,b0,b1,precision=1e-7):
    """Separating-axis interior crossing of static triangle and swept prism."""
    v=b1[0]-b0[0]
    ae=[a[1]-a[0],a[2]-a[1],a[0]-a[2]]
    be=[b0[1]-b0[0],b0[2]-b0[1],b0[0]-b0[2]]
    axes=[np.cross(ae[0],ae[1]),np.cross(be[0],be[1])]
    axes += [np.cross(edge,v) for edge in be]
    axes += [np.cross(x,y) for x in ae for y in (*be,v)]
    swept=np.concatenate((b0,b1))
    minimum_slack=float('inf')
    for axis in axes:
        norm=np.linalg.norm(axis)
        if norm<1e-12:continue
        unit=axis/norm
        pa=a@unit;pb=swept@unit
        slack=min(pa.max()-pb.min(),pb.max()-pa.min())
        if slack < -precision:return 'separate',slack
        minimum_slack=min(minimum_slack,slack)
    return ('interior' if minimum_slack>precision else 'boundary'),minimum_slack


def segment(static,moving,start,end):
    smin=static.min(axis=1);smax=static.max(axis=1)
    initial=moving+start;final=moving+end
    delta=end-start
    summary={'moving_triangles':len(moving),'static_triangles':len(static),
             'translation_mm':delta.round(6).tolist(),
             'aabb_candidate_pairs':0,'interior_crossings':0,'boundary_contacts':0,
             'first_interior_pair':None,'minimum_positive_slack_mm':None}
    for i,(b0,b1) in enumerate(zip(initial,final)):
        lo=np.minimum(b0.min(axis=0),b1.min(axis=0))
        hi=np.maximum(b0.max(axis=0),b1.max(axis=0))
        candidates=np.flatnonzero(np.all(smax>=lo-1e-7,axis=1)&np.all(smin<=hi+1e-7,axis=1))
        summary['aabb_candidate_pairs']+=len(candidates)
        for j in candidates:
            kind,slack=strict_prism_cross(static[j],b0,b1)
            if kind=='interior':
                summary['interior_crossings']+=1
                if summary['first_interior_pair'] is None:
                    summary['first_interior_pair']={'moving_triangle':i,'static_triangle':int(j),'slack_mm':round(slack,8)}
                prev=summary['minimum_positive_slack_mm']
                summary['minimum_positive_slack_mm']=round(min(prev if prev is not None else slack,slack),8)
            elif kind=='boundary':summary['boundary_contacts']+=1
    return summary


def synthetic_check():
    a=np.array([[0,0,.5],[1,0,.5],[0,1,.5]],float)
    b=np.array([[0,0,0],[1,0,0],[0,1,0]],float)
    assert strict_prism_cross(a,b,b+[0,0,1])[0]=='interior'
    assert strict_prism_cross(a,b,b+[0,0,.5])[0]=='boundary'
    assert strict_prism_cross(a,b+[0,0,2],b+[0,0,3])[0]=='separate'


synthetic_check()
fixed=load('fixed')+np.array([0,0,13])
foot_local=load('foot')
foot_points=[(-16,29),(-16,12),(-16,2.1),(-13,2.1),(-8,2.1),(-3,2.1),(0,2.1),(0,0)]
result={'method':'all translating STL surface triangles swept to convex prisms; static STL triangles by AABB and separating axes; strict interior versus boundary contact',
        'precision_mm':1e-7,'foot_all_sockets':{},'foot_neighbors':{}}
for angle in range(30,360,60):
    foot=spin(foot_local,angle)
    path=[]
    for first,second in zip(foot_points,foot_points[1:]):
        p=lambda x,z:spin(np.array([x,0,-z]),angle)
        path.append(segment(fixed,foot,p(*first),p(*second)))
        print('FOOT_SEGMENT',angle,first,second,path[-1]['interior_crossings'],flush=True)
    result['foot_all_sockets'][str(angle)]=path
    neighbors={}
    for other in (angle-60,angle+60):
        neighbor=spin(foot_local,other)
        neighbor_path=[]
        for first,second in zip(foot_points,foot_points[1:]):
            p=lambda x,z:spin(np.array([x,0,-z]),angle)
            neighbor_path.append(segment(neighbor,foot,p(*first),p(*second)))
        neighbors[str(other%360)]=neighbor_path
    result['foot_neighbors'][str(angle)]=neighbors

P=2*100.8+2
tile_local=load('tile')+np.array([P,0,0])
rotor=load('hub')+np.array([0,0,43.8])
result['seat_all_slots']={};result['seat_neighbors']={}
for angle in range(0,360,60):
    tile=spin(tile_local,angle)
    result['seat_all_slots'][str(angle)]=segment(rotor,tile,np.array([0,0,71.8]),np.array([0,0,53.8]))
    result['seat_neighbors'][str(angle)]={}
    for other in (angle-60,angle+60):
        neighbor=spin(tile_local,other)+np.array([0,0,53.8])
        result['seat_neighbors'][str(angle)][str(other%360)]=segment(
            neighbor,tile,np.array([0,0,71.8]),np.array([0,0,53.8]))
    print('SEAT_SEGMENT',angle,result['seat_all_slots'][str(angle)]['interior_crossings'],flush=True)

# Continuous envelope for the hub guide. The drilled bore is r>=24.5 at
# every height. During descent the nonaxial fixed features end at z=43.8,
# exactly where the rotor bottom ends; the shaft is r<=24 at shared heights.
result['rotor_guide']={'method':'radial-height enclosure from build.py and STL bounds',
                       'rotor_min_z_mm':43.8,'fixed_nonaxial_max_z_mm':43.8,
                       'rotor_bore_min_radius_mm':24.5,'shaft_max_radius_mm':24.0,
                       'radial_clearance_mm':.5,'continuous_basis':'z disjoint except boundary plane outside shaft; bore excludes shaft at all insertion heights'}
(root/'review_interval_partial.json').write_text(json.dumps(result,indent=2)+'\n')
print('INTERVAL_RESULT',sum(v['interior_crossings'] for path in result['foot_all_sockets'].values() for v in path),
      sum(v['interior_crossings'] for v in result['seat_all_slots'].values()),
      sum(v['interior_crossings'] for x in result['foot_neighbors'].values() for path in x.values() for v in path),
      sum(v['interior_crossings'] for x in result['seat_neighbors'].values() for v in x.values()))

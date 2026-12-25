"""Conservative connected-pose bounds for locked threaded STL body pairs.

The barrier is a necessary-condition proof, not an optimization or a sampled
maximum. It combines planar shoulder nonpenetration, nested screw cores, and
four opposed male-crest surface points on the exported STL.
"""
import hashlib
import json
import math
import struct
from pathlib import Path

root=Path(__file__).resolve().parents[1]
parts=json.loads((root/'checks_r06.json').read_text())['parts']
PITCH=2.4
CRESTS=((2.4,0),(3.0,90),(3.6,180),(1.8,270))
AXIAL_BARRIER=.73
LATERAL_BARRIER=2.
MESH_ENVELOPE=.05
POSE_PROJECTION_ALLOWANCE=.018
COMBINED_ALLOWANCE=.07


def faces(part):
    path=root/'STL'/(parts[part]['name']+'.stl')
    data=path.read_bytes()
    count=struct.unpack_from('<I',data,80)[0]
    assert len(data)==84+50*count
    result=[tuple(tuple(face[i:i+3]) for i in (3,6,9))
            for face in struct.iter_unpack('<12fH',data[84:])]
    return result,hashlib.sha256(data).hexdigest()


def profile(q):
    phase=q%PITCH
    distance=min(phase,PITCH-phase)
    return max(0.,min(.8,1.-distance))


def profile_max(lo,hi):
    points=[lo,hi]+[PITCH*k for k in range(-3,5) if lo<=PITCH*k<=hi]
    return max(profile(q) for q in points)


def female_analytic(point,r,depth,flipped):
    x,y,z=point
    s=26-z if flipped else z
    theta=math.atan2(-y if flipped else y,x)
    phase=(s-PITCH*theta/(2*math.pi))%PITCH
    depth_from_crest=min(phase,PITCH-phase)
    crest=max(0.,min(.8,1.-depth_from_crest))
    return r-.5+max(min(crest,min(.8,max(0.,depth-s))),.8-s)


def angle_span(points,flipped):
    values=[math.atan2(-p[1] if flipped else p[1],p[0]) for p in points]
    base=values[0]
    values=[base+(v-base+math.pi)%(2*math.pi)-math.pi for v in values]
    return max(values)-min(values)


def female_mesh_envelope(part,r,depth,flipped):
    mesh,digest=faces(part)
    maximum_residual=-1e9
    maximum_z_span=0.
    maximum_angle_span=0.
    examined=0
    leaves=0
    for face in mesh:
        radii=[math.hypot(p[0],p[1]) for p in face]
        local_z=[26-p[2] if flipped else p[2] for p in face]
        if max(radii)>r+.4 or min(radii)<r-.6 or min(local_z)>3.6 or max(local_z)<.2:
            continue
        if max(local_z)>depth or min(local_z)<0:continue
        examined+=1
        stack=[face]
        while stack:
            triangle=stack.pop()
            dz=max(p[2] for p in triangle)-min(p[2] for p in triangle)
            da=angle_span(triangle,flipped)
            if dz>.03 or da>2*math.pi/512:
                options=[(i,j,abs(triangle[i][2]-triangle[j][2])/.03+
                          angle_span((triangle[i],triangle[j]),flipped)/(2*math.pi/512))
                         for i,j in ((0,1),(1,2),(2,0))]
                i,j,_=max(options,key=lambda e:e[2]);k=3-i-j
                midpoint=tuple((triangle[i][q]+triangle[j][q])/2 for q in range(3))
                stack.extend(((triangle[i],midpoint,triangle[k]),(midpoint,triangle[j],triangle[k])))
                continue
            leaves+=1
            maximum_z_span=max(maximum_z_span,dz)
            maximum_angle_span=max(maximum_angle_span,da)
            for point in triangle:
                residual=math.hypot(point[0],point[1])-female_analytic(point,r,depth,flipped)
                maximum_residual=max(maximum_residual,residual)
    assert examined>7000,(part,examined)
    # |profile(s,theta)-profile(s',theta')| <= |s-s'|+P|theta-theta'|/(2pi).
    # For barycentric interpolation over one subtriangle, the weighted mean
    # coordinate deviation is at most half its range on each axis. Radial
    # norm is convex, hence the STL facet cannot exceed this bound.
    upper=maximum_residual+maximum_z_span/2+maximum_angle_span*PITCH/(4*math.pi)
    assert upper<MESH_ENVELOPE,(part,upper)
    return {'stl_sha256':digest,'face_count':examined,'subtriangle_count':leaves,
            'max_vertex_residual_mm':round(maximum_residual,7),
            'max_subtriangle_z_span_mm':round(maximum_z_span,7),
            'max_subtriangle_angle_span_rad':round(maximum_angle_span,8),
            'certified_positive_radial_error_mm':round(upper,7)}


def crest_edges(part,r,shoulder):
    mesh,digest=faces(part)
    checks=[]
    for s,degree in CRESTS:
        x=r*math.cos(math.radians(degree))
        y=r*math.sin(math.radians(degree))
        z=shoulder+s
        found=False
        for face in mesh:
            for a,b in ((face[0],face[1]),(face[1],face[2]),(face[2],face[0])):
                if max(abs(a[0]-x),abs(a[1]-y),abs(b[0]-x),abs(b[1]-y))<.001 and min(a[2],b[2])-.0001<=z<=max(a[2],b[2])+.0001:
                    found=True;break
            if found:break
        if not found:
            found=any(math.dist(p,(x,y,z))<.001 for face in mesh for p in face)
        assert found,(part,s,degree)
        checks.append({'s_mm':s,'angle_deg':degree,'STL_surface_point_mm':[round(x,6),round(y,6),round(z,6)]})
    return {'stl_sha256':digest,'crest_points':checks}


def certificate(r,shoulder_radius,mesh_envelopes):
    g=AXIAL_BARRIER
    d=LATERAL_BARRIER
    # At d=2, the common shoulder annulus still contains opposed points at
    # R-2. It cannot interpenetrate, even under one-sided shoulder contact.
    alpha=math.asin(g/(shoulder_radius-d))
    core_radius=(r-.805)*math.cos(alpha)
    hole_radius=r+.3+MESH_ENVELOPE
    core_axis_offset_at_d2=d-3*math.tan(alpha)
    assert core_axis_offset_at_d2>hole_radius-core_radius
    # The local screw phase can shift through tilt, center translation, and
    # frame rotation. The last .014 mm exceeds the second-order bound
    # (r+3.6+2)*alpha^2/2 + .001 for both diameters at this g.
    assert (r+3.6+2)*alpha*alpha/2+.001<.014
    phase_allowance=(PITCH/(2*math.pi)*math.asin((d+3.6*alpha)/(r-d-3.6*alpha))
                     +d*alpha+.014)
    # Facet radius error <= .050; rotating/projecting its crest point adds
    # <= .018 mm for alpha <= this bound. The total .070 is rounded outward.
    assert MESH_ENVELOPE+POSE_PROJECTION_ALLOWANCE<=COMBINED_ALLOWANCE
    assert (r+d)*alpha*alpha/2+.003<POSE_PROJECTION_ALLOWANCE

    def needed(si,qlo,qhi):
        outward=max(profile_max(qlo-phase_allowance,qhi+phase_allowance),
                    .8-si+qhi+phase_allowance)
        return .5-outward-COMBINED_ALLOWANCE

    stack=[(-alpha,alpha,-alpha,alpha,0)]
    nodes=0;maximum_depth=0;minimum_rejection_margin=float('inf')
    while stack:
        x0,x1,y0,y1,depth=stack.pop()
        nodes+=1;maximum_depth=max(maximum_depth,depth)
        if max(0.,x0,-x1)**2+max(0.,y0,-y1)**2>alpha*alpha:continue
        xneed=needed(2.4,g+r*x0,g+r*x1)+needed(3.6,g-r*x1,g-r*x0)
        yneed=needed(3.0,g+r*y0,g+r*y1)+needed(1.8,g-r*y1,g-r*y0)
        xmargin=xneed+1.2*x0
        ymargin=yneed-1.2*y1
        if xmargin>1e-7 or ymargin>1e-7:
            minimum_rejection_margin=min(minimum_rejection_margin,max(xmargin,ymargin))
            continue
        if depth>=20:raise AssertionError(('unresolved pose interval',r,x0,x1,y0,y1))
        if x1-x0>=y1-y0:
            mid=(x0+x1)/2
            stack.extend(((x0,mid,y0,y1,depth+1),(mid,x1,y0,y1,depth+1)))
        else:
            mid=(y0+y1)/2
            stack.extend(((x0,x1,y0,mid,depth+1),(x0,x1,mid,y1,depth+1)))
    lateral=hole_radius-core_radius+3*math.tan(alpha)
    assert lateral<2
    return {'axial':{'numeric_upper_bound_mm':g,
                     'bound_basis':'four opposed STL crest points, shoulder nonpenetration, core nesting, interval rejection of every tilt direction at g=0.73'},
            'lateral_all_azimuths':{'numeric_upper_bound_mm':round(math.ceil(lateral*100)/100,2),
                                    'bound_basis':'male inscribed annular core versus female hole circumscribed radius at s=3; all offset directions'},
            'tilt_coupled':{'numeric_upper_bound_deg':round(math.degrees(alpha),6),
                            'numeric_upper_bound_mm':round(math.ceil(((7.2 if r==18 else 4.8)*math.tan(alpha))*1000)/1000,3),
                            'bound_basis':'shoulder annulus of radius R-2 at g<=0.73; mm value is lateral axis shift across male length'},
            'far_end':{'numeric_upper_bound_mm':round(math.ceil((math.ceil(lateral*100)/100+220*math.tan(alpha))*100)/100,2),
                       'bound_basis':'lateral shoulder bound + H tan(alpha), H=220 mm; per joint, sum joint contributions for multiple levels'},
            'axial_barrier_mm':g,'lateral_barrier_mm':d,'shoulder_overlap_radius_mm':shoulder_radius-d,
            'male_core_radius_mm':round(core_radius,6),'female_cavity_radius_mm':round(hole_radius,6),
            'd2_core_axis_offset_mm':round(core_axis_offset_at_d2,6),
            'phase_uncertainty_mm':round(phase_allowance,7),
            'interval_boxes':nodes,'maximum_interval_depth':maximum_depth,
            'minimum_rejection_margin_mm':round(minimum_rejection_margin,8),
            'mesh_error_inputs':mesh_envelopes,
            'full_shoulder_contact':'ideal rigid planar full contact forces g=0 and tilt=0',
            'one_sided_shoulder_contact':'allowed; annulus inequality used',
            'free_unscrewing':'excluded; relative Z rotation can advance 2.4 mm per turn',
            'connected_component':'only poses reachable continuously from seated, fixed-phase engagement'}


female={
    'fixed':female_mesh_envelope('fixed',18,7.6,False),
    'mast':female_mesh_envelope('mast',18,7.6,False),
    'lid':female_mesh_envelope('lid',18,7.6,True),
    'core':female_mesh_envelope('core',40,5.2,False),
}
male={'fixed':crest_edges('fixed',18,72),
      'mast':crest_edges('mast',18,148),
      'hub':crest_edges('hub',40,26.2)}
result={}
for name,man,woman,r,R in (
    ('04_to_06','fixed','mast',18,24),
    ('06_to_04','mast','fixed',18,24),
    ('04_to_07','fixed','lid',18,24),
    ('03_to_02','hub','core',40,99),
):
    result[name]=certificate(r,R,{'male':male[man],'female':female[woman]})
result['stack']={'standard_2_far_end_upper_mm':round(2*result['04_to_06']['lateral_all_azimuths']['numeric_upper_bound_mm']+
            660*math.tan(math.radians(result['04_to_06']['tilt_coupled']['numeric_upper_bound_deg'])),3),
    'basis':'two T36 joints to 440-mm endpoint: sum of two shoulder lateral bounds plus (440+220)tan(alpha); looser than individual joint'}
(root/'review_locked_bounds_r06.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({k:{'axial':v['axial']['numeric_upper_bound_mm'],
                     'lateral':v['lateral_all_azimuths']['numeric_upper_bound_mm'],
                     'tilt_deg':v['tilt_coupled']['numeric_upper_bound_deg'],
                     'far_end':v['far_end']['numeric_upper_bound_mm'],
                     'interval_boxes':v['interval_boxes']}
                  for k,v in result.items() if k!='stack'},indent=2))

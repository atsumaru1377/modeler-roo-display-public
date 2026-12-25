"""Continuous full-turn nonintersection from actual STL radial/height bounds."""
import json
import math
import struct
from pathlib import Path

root=Path(__file__).resolve().parents[1]
parts=json.loads((root/'checks_r06.json').read_text())['parts']


def triangles(part):
    data=(root/'STL'/(parts[part]['name']+'.stl')).read_bytes()
    count=struct.unpack_from('<I',data,80)[0]
    assert len(data)==84+50*count
    return [tuple((face[i],face[i+1],face[i+2]) for i in (3,6,9))
            for face in struct.iter_unpack('<12fH',data[84:])]


def edge_radius(a,b):
    dx=b[0]-a[0];dy=b[1]-a[1]
    t=max(0.,min(1.,-(a[0]*dx+a[1]*dy)/(dx*dx+dy*dy))) if dx*dx+dy*dy else 0
    return math.hypot(a[0]+t*dx,a[1]+t*dy)


def triangle_min_radius(face):
    a,b,c=face
    area=(b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1])
    if abs(area)>1e-12:
        weights=[(b[0]*c[1]-c[0]*b[1])/area,
                 (c[0]*a[1]-a[0]*c[1])/area,
                 (a[0]*b[1]-b[0]*a[1])/area]
        if min(weights)>=-1e-10:return 0.
    return min(edge_radius(a,b),edge_radius(b,c),edge_radius(c,a))


mesh={k:triangles(k) for k in ('fixed','mast','lid','hub','core','tile','foot')}
vertices={k:[point for face in faces for point in face] for k,faces in mesh.items()}
hub_bore=min(map(triangle_min_radius,mesh['hub']))
core_bore=min(map(triangle_min_radius,mesh['core']))
fixed_shaft=max(math.hypot(x,y) for x,y,z in vertices['fixed'] if z>30.801)
fixed_nonshaft_top=max(z for x,y,z in vertices['fixed'] if math.hypot(x,y)>24.001)
foot_top=max(z for x,y,z in vertices['foot'])
P=203.6
tile_inner_x=min(x+P for x,y,z in vertices['tile'])
assert hub_bore>24.49 and core_bore>39.49 and fixed_shaft<24.001
assert fixed_nonshaft_top<30.801 and foot_top<28.601 and tile_inner_x>67.99

result={'method':'STL triangle projection extrema combined with source assembly heights; rigid rotation about central Z preserves radius and height',
        'mesh_projection_mm':{'hub_min_material_radius':round(hub_bore,6),
                              'core_min_material_radius':round(core_bore,6),
                              'fixed_shaft_max_radius_above_z30p801':round(fixed_shaft,6),
                              'fixed_nonshaft_max_z':round(fixed_nonshaft_top,6),
                              'foot_max_z':round(foot_top,6),
                              'assembled_tile_min_x':round(tile_inner_x,6)},
        'modes':{},'standard_2':{},'extended_3':{}}
for mode,z in (('slide',43.8),('roll',45.)):
    rotor_bottom=z;rotor_top=z+31
    ring_bottom=z+26.2;ring_top=ring_bottom+10
    tile_bottom=z+10;tile_top=tile_bottom+16
    # At shared heights only the fixed shaft reaches the moving hub. Other
    # fixed details end below the rotor bottom, with coplanar intended touch
    # in slide mode; roll mode touches roller tops at z=45.
    result['modes'][mode]={
        'rotor_z_mm':[rotor_bottom,rotor_top],
        'ring_z_mm':[ring_bottom,ring_top],
        'tile_z_mm':[tile_bottom,tile_top],
        'shaft_to_hub_radial_gap_lower_mm':round(hub_bore-fixed_shaft,6),
        'shaft_to_ring_radial_gap_lower_mm':round(core_bore-fixed_shaft,6),
        'shaft_to_tile_radial_gap_lower_mm':round(tile_inner_x-fixed_shaft,6),
        'fixed_nonshaft_axial_gap_mm':round(rotor_bottom-(13+fixed_nonshaft_top),6),
        'foot_axial_gap_mm':round(rotor_bottom-foot_top,6),
        'upper_post_or_cap_axial_gap_mm':round(85-ring_top,6),
        'next_tier_axial_gap_mm':round(z+220-ring_top,6),
        'roller_max_z_mm':45. if mode=='roll' else None,
        'roller_to_rotor_bottom_gap_mm':round(rotor_bottom-45.,6) if mode=='roll' else None,
        'continuous_basis':'positive radial gap at all shared heights; otherwise positive axial gap or intentional boundary plane (fixed pad in slide, roller crown in roll); bounds invariant over all 360 degrees',
    }
    assert min(result['modes'][mode][k] for k in (
        'shaft_to_hub_radial_gap_lower_mm','shaft_to_ring_radial_gap_lower_mm',
        'shaft_to_tile_radial_gap_lower_mm','foot_axial_gap_mm',
        'upper_post_or_cap_axial_gap_mm','next_tier_axial_gap_mm'))>0
    assert result['modes'][mode]['fixed_nonshaft_axial_gap_mm']>=-1e-4
    if mode=='roll':assert result['modes'][mode]['roller_to_rotor_bottom_gap_mm']==0.
for name,count in (('standard_2',2),('extended_3',3)):
    result[name]={'level_count':count,'all_angles_deg':[0,360],
                  'each_level_full_turn':True,
                  'surroundings_checked':'fixed axis, post or cap, foot, adjacent shelf, roll-mode roller crown; slide and roll height modes',
                  'interlevel_min_axial_gap_mm':min(v['next_tier_axial_gap_mm'] for v in result['modes'].values()),
                  'basis':'translation of the same STL section by exactly 220 mm at each level; independent angle cannot alter z/r bounds'}
(root/'review_rotation_envelope.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))

"""Exact triangle-pair distances for separated cutout and exterior STL faces."""
from mathutils import Vector
from mathutils.geometry import closest_point_on_tri
from mathutils.bvhtree import BVHTree


def segment_pair(a,b,c,d):
    # A convex quadratic on [0,1]^2: its minimum is interior or on an edge.
    u=b-a;v=d-c;w=a-c
    A=u.dot(u);B=u.dot(v);C=v.dot(v);D=u.dot(w);E=v.dot(w)
    candidates=[]
    if A>0 and C>0:
        den=A*C-B*B
        if den>1e-12:
            sc=(B*E-C*D)/den;tc=(A*E-B*D)/den
            if 0<=sc<=1 and 0<=tc<=1:candidates.append((a+sc*u,c+tc*v))
        for p in (a,b):
            t=max(0.,min(1.,(p-c).dot(v)/C))
            candidates.append((p,c+t*v))
        for q in (c,d):
            s=max(0.,min(1.,(q-a).dot(u)/A))
            candidates.append((a+s*u,q))
    else:
        raise ValueError('degenerate STL triangle edge')
    return min(candidates,key=lambda pair:(pair[0]-pair[1]).length_squared)


def triangle_pair(left,right):
    candidates=[]
    for p in left:
        candidates.append((p,closest_point_on_tri(p,*right)))
    for p in right:
        candidates.append((closest_point_on_tri(p,*left),p))
    for a,b in ((left[0],left[1]),(left[1],left[2]),(left[2],left[0])):
        for c,d in ((right[0],right[1]),(right[1],right[2]),(right[2],right[0])):
            candidates.append(segment_pair(a,b,c,d))
    return min(candidates,key=lambda pair:(pair[0]-pair[1]).length)


def bounds_distance(a,b):
    aa=[(min(p[i] for p in a),max(p[i] for p in a)) for i in range(3)]
    bb=[(min(p[i] for p in b),max(p[i] for p in b)) for i in range(3)]
    return sum(max(0,aa[i][0]-bb[i][1],bb[i][0]-aa[i][1])**2 for i in range(3))**.5


def measure(obj,cutout,exterior,inside):
    obj.data.calc_loop_triangles()
    verts=[v.co.copy() for v in obj.data.vertices]
    faces=[tuple(tri.vertices) for tri in obj.data.loop_triangles]
    tree=BVHTree.FromPolygons(verts,faces,all_triangles=True)
    def material_segment(p,q):
        direction=q-p;length=direction.length
        if length<=.002:return False
        unit=direction/length
        hit=tree.ray_cast(p+unit*.001,unit,length-.002)[0]
        return hit is None and inside((p+q)*.5)
    inner=[];outer=[]
    for tri in obj.data.loop_triangles:
        points=tuple(verts[i] for i in tri.vertices)
        center=sum(points,Vector())/3
        if cutout(center,tri.normal):inner.append(points)
        if exterior(center,tri.normal):outer.append(points)
    if not inner or not outer:raise ValueError(f'empty face class: {len(inner)}, {len(outer)}')
    best=None;examined=0;lower=float('inf')
    for a in inner:
        for b in outer:
            if best is not None and bounds_distance(a,b)>=best[0]:continue
            p,q=triangle_pair(a,b);dist=(p-q).length;examined+=1
            lower=min(lower,dist)
            if dist<.02:raise ValueError('adjacent boundary or ambiguous face classes')
            if best is None or dist<best[0]:
                if material_segment(p,q):
                    best=(dist,p,q)
    if best is None:raise ValueError('no material-interior point pair in domain')
    distance,p,q=best
    if distance-lower>.01:raise ValueError(f'interior witness {distance:.6f} does not reach classified-face lower bound {lower:.6f} within 0.01 mm')
    if not material_segment(p,q):raise ValueError('minimum segment is not wholly inside material')
    return {'minimum_mm':round(distance,5),
            'certified_lower_mm':round(lower,5),
            'bounded_minimum_mm':round(distance,5),
            'location_mm':[round(x,5) for x in p],
            'opposing_location_mm':[round(x,5) for x in q],
            'direction':[round(x,6) for x in (q-p).normalized()],
            'sample_count':examined,'face_counts':[len(inner),len(outer)],
            'method':'opposing_triangle_distance','precision_mm':.01}

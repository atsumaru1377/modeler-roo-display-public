import json,struct,collections,math,pathlib
root=pathlib.Path(__file__).resolve().parents[1]
records=json.loads((root/'checks_r05.json').read_text())
qa={}
for path in sorted(list((root/'STL').glob('*.stl'))+list((root/'fit_options').glob('*.stl'))):
    edges=collections.Counter()
    vertices=set()
    for face in struct.iter_unpack('<12fH',path.read_bytes()[84:]):
        pts=[tuple(face[j:j+3]) for j in (3,6,9)]
        for a,b in zip(pts,pts[1:]+pts[:1]):
            edges[(a,b)]+=1;vertices.add(a)
    bad=sum(a==b or n!=1 or edges[b,a]!=1 for (a,b),n in edges.items())
    assert bad==0,(path,bad)
    qa[path.name]={'vertices':len(vertices),'defective_edges':bad,'triangles':len(edges)//3}
# Swept profile check for the stacked heights and rotating 150x130 boxes.
assert all(x<.001 for x in records['intersection_mm3'].values())
parts=records['parts']
P=201.6+float(records['inputs']['gap'])
for deg in range(360):
    for i in range(6):
        theta=math.radians(deg+60*i)
        for dx in (-65,65):
            x=P+dx
            for y in (-75,75):
                r=math.hypot(x*math.cos(theta)-y*math.sin(theta),x*math.sin(theta)+y*math.cos(theta))
                assert 120<r<310
                for face in range(6):
                    u=math.radians(60*face)
                    assert dx*math.cos(u)+y*math.sin(u)<100.8-.6
assert len(qa)==33 and sum(p['qty'] for p in parts.values())==26 and sum(p['add_one'] for p in parts.values())==10
assert all(p['bounds_mm'][0]<245 and p['bounds_mm'][1]<245 for p in parts.values())
(root/'stl_edges_r05.json').write_text(json.dumps(qa,indent=2))
print('33 watertight STLs including 10 variants. 26 components for two levels + 10 for third.')
print('Solid volume in cm3:',sum(p['qty']*p['solid_volume_mm3'] for p in parts.values())/1000)

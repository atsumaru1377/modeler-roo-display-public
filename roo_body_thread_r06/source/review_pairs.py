"""Cross-version CAD mesh fit probes; no files are modified outside --out."""
import argparse,json,math,sys
from pathlib import Path
import bpy
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree

parser=argparse.ArgumentParser();parser.add_argument('--root',type=Path,required=True);parser.add_argument('--trial',type=Path,required=True);parser.add_argument('--out',type=Path,required=True)
a=parser.parse_args(sys.argv[sys.argv.index('--')+1:]);root=a.root.resolve();trial=a.trial.resolve()
checks=json.loads((root/'checks_r06.json').read_text())
def load(path):
    bpy.ops.object.select_all(action='DESELECT');bpy.ops.wm.stl_import(filepath=str(path));o=bpy.context.object;o.data.calc_loop_triangles()
    return ([v.co.copy() for v in o.data.vertices],[tuple(t.vertices) for t in o.data.loop_triangles])
def model(key):return load(root/'STL'/(checks['parts'][key]['name']+'.stl'))
def coupon(d,sex):return load(trial/'STL'/f'roo_t{d}_{sex}_r01.stl')
def tree(m,transform=None):
    v,f=m;return BVHTree.FromPolygons([transform@p if transform else p for p in v],f,all_triangles=True)
def overlaps(lower,upper,z,rot=None):
    m=Matrix.Translation((0,0,z))@(rot if rot else Matrix.Identity(4))
    return len(tree(lower).overlap(tree(upper,m)))
upside=Matrix.Rotation(math.pi,4,'X')
models={k:model(k) for k in ('fixed','mast','lid','hub','core')}
trial_models={(d,s):coupon(d,s) for d in (36,80) for s in ('male','female')}
result={}
for d,male_key,female_key,shoulder in ((36,'fixed','mast',72),(36,'mast','fixed',148),(36,'fixed','lid',72),(80,'hub','core',26.2)):
    key=f'{male_key}_to_{female_key}'
    # Cap is printed opening-up; turn it over to put the opening at the shoulder.
    rot=upside if female_key=='lid' else None
    z=shoulder+(.01+(26 if rot else 0))
    result[key]={'seated_0p01_overlap_triangles':overlaps(models[male_key],models[female_key],z,rot)}
compat={}
for d,male_key,shoulder in ((36,'fixed',72),(36,'mast',148),(80,'hub',26.2)):
    name=f'r06_{male_key}_male_to_r01_t{d}_female'
    compat[name]={'seated_0p01_overlap_triangles':overlaps(models[male_key],trial_models[d,'female'],shoulder+.01)}
for d,female_key in ((36,'fixed'),(36,'mast'),(36,'lid'),(80,'core')):
    name=f'r01_t{d}_male_to_r06_{female_key}_female'
    rot=upside if female_key=='lid' else None
    z=3.01+(26 if rot else 0)
    compat[name]={'seated_0p01_overlap_triangles':overlaps(trial_models[d,'male'],models[female_key],z,rot)}
# Published r05 coupons: pitch 4.8 / depth 1.6, so a seated probe
# alone is not a compatibility certificate; it catches concrete clashes.
oldroot=root.parent/'roo_r05/STL'
for d,male_key,shoulder,female_key in ((36,'fixed',72,'fixed'),(80,'hub',26.2,'core')):
    old_f=load(oldroot/f'T{d}_ring_r05_D{d}_P48_c035.stl')
    old_m=load(oldroot/f'T{d}_male_r05_D{d}_P48.stl')
    compat[f'r06_t{d}_male_to_r05_female']={'seated_0p01_overlap_triangles':overlaps(models[male_key],old_f,shoulder+.01)}
    compat[f'r05_t{d}_male_to_r06_female']={'seated_0p01_overlap_triangles':overlaps(old_m,models[female_key],3.01)}
for d,male_key,shoulder in ((36,'fixed',72),(36,'mast',148),(80,'hub',26.2)):
    name=f'r06_{male_key}_male_to_r01_t{d}_female'
    male=models[male_key];female=trial_models[d,'female'];length=7.2 if d==36 else 4.8
    hits=[]
    for i in range(1,25):
        gap=length*i/24
        matrix=Matrix.Translation((0,0,shoulder+gap))@Matrix.Rotation(math.tau*gap/2.4,4,'Z')
        hits.append(len(tree(male).overlap(tree(female,matrix))))
    compat[name]['motion_24_max_overlap_triangles']=max(hits)
for d,female_key in ((36,'fixed'),(36,'mast'),(36,'lid'),(80,'core')):
    name=f'r01_t{d}_male_to_r06_{female_key}_female'
    male=trial_models[d,'male'];female=models[female_key];orient=upside if female_key=='lid' else Matrix.Identity(4)
    base=3+(26 if female_key=='lid' else 0)
    hits=[]
    for i in range(1,25):
        gap=4.8*i/24
        matrix=Matrix.Translation((0,0,base+gap))@Matrix.Rotation(math.tau*gap/2.4,4,'Z')@orient
        hits.append(len(tree(male).overlap(tree(female,matrix))))
    compat[name]['motion_24_max_overlap_triangles']=max(hits)
result['compatibility']=compat
a.out.write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))

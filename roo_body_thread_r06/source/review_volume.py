"""Compare full-turn swept solid intersections using the original Manifold solids."""
import json,runpy,sys
from pathlib import Path
source=Path(__file__).resolve().parent
out=Path('/tmp/roo-review-volume-build')
sys.argv=[str(source/'build.py'),'--','--out',str(out)]
s=runpy.run_path(str(source/'build.py'),run_name='__main__')
up=s['up'];spin=s['spin'];overlap=s['overlap'];fixed=s['solids']['fixed'];hub=s['solids']['hub'];mast=s['solids']['mast']
result={}
for label,axis,z in (('standard_2',fixed,13),('extended_3',mast,85)):
    vals=[overlap(up(axis,z),up(spin(hub,degree),43.8)) for degree in range(360)]
    result[label]={'sample_count':360,'maximum_intersection_mm3':max(vals),'first_positive_degree':next((i for i,v in enumerate(vals) if v>=.001),None)}
Path('roo_body_thread_r06/review_rotation_volume_partial.json').write_text(json.dumps(result,indent=2)+'\n')
print('VOLUME_REVIEW',result)

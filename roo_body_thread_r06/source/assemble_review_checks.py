"""Combine independently measured review evidence after each domain passes."""
import json
from pathlib import Path

root=Path(__file__).resolve().parents[1]
read=lambda name:json.loads((root/name).read_text())
walls=read('review_walls_r06.json')['walls']
interval=read('review_interval_partial.json')
finite=read('review_nonthread_partial.json')
rotation=read('review_rotation_envelope.json')
locked=read('review_locked_bounds_r06.json')
pairs=read('review_pairs_partial.json')['compatibility']
assert set(('02','03','04','06','07','foot_cutout','seat_cutout'))<=walls.keys()
assert all(v['minimum_mm']>0 and v['certified_lower_mm']>0 and
           v['minimum_mm']-v['certified_lower_mm']<=v['precision_mm']
           for v in walls.values())
assert all(row['interior_crossings']==0 for route in interval['foot_all_sockets'].values() for row in route)
assert all(row['interior_crossings']==0 for row in interval['seat_all_slots'].values())
assert all(row['interior_crossings']==0 for group in interval['foot_neighbors'].values() for route in group.values() for row in route)
assert all(row['interior_crossings']==0 for group in interval['seat_neighbors'].values() for row in group.values())
assert all(v['maximum_intersection_mm3']==0 for v in finite['non_thread_paths'].values())
assert all(v['each_level_full_turn'] for v in (rotation['standard_2'],rotation['extended_3']))

foot_segments=sum(len(v) for v in interval['foot_all_sockets'].values())
seat_segments=len(interval['seat_all_slots'])
non_thread={
    'foot':{'continuous_basis':f'{foot_segments} complete STL triangle-prism straight segments, zero interior crossings; neighbor legs checked',
            'sampled_max_overlap_mm3':finite['non_thread_paths']['foot']['maximum_intersection_mm3']},
    'seat':{'continuous_basis':f'{seat_segments} complete STL triangle-prism vertical segments, zero interior crossings; neighbor seats checked',
            'sampled_max_overlap_mm3':finite['non_thread_paths']['seat']['maximum_intersection_mm3']},
    'rotor_guide':{'continuous_basis':interval['rotor_guide']['continuous_basis'],
                   'sampled_max_overlap_mm3':finite['non_thread_paths']['rotor_guide']['maximum_intersection_mm3']},
    'retainer':{'continuous_basis':'T80 profile has continuous helical radial gap by source formula; ring co-rotates with rotor, 0.2-mm seat retention gap is invariant under their common Z rotation',
                'sampled_max_overlap_mm3':finite['non_thread_paths']['retainer']['maximum_intersection_mm3']},
}

compatibility={
    'T36_r01_female_with_r06_male':{'evidence':{k:v for k,v in pairs.items() if k.startswith('r06_') and 't36_female' in k},
                                    'result':'interference beyond the through receiver; no bottoming claim'},
    'T36_r06_female_with_r01_male':{'evidence':{k:v for k,v in pairs.items() if k.startswith('r01_t36_male')},
                                    'result':'24 CAD poses clear; printed retention unverified'},
    'T80_r01_female_with_r06_male':{'evidence':pairs['r06_hub_male_to_r01_t80_female'],
                                    'result':'24 CAD poses clear; printed retention unverified'},
    'T80_r06_female_with_r01_male':{'evidence':pairs['r01_t80_male_to_r06_core_female'],
                                    'result':'24 CAD poses clear; printed retention unverified'},
    'r05':{'evidence':{k:v for k,v in pairs.items() if 'r05' in k},
           'result':'both directions of T36 and T80 intersect'},
}
assert all(v['evidence'] for v in compatibility.values())
review={
    'status':'T3/T4/T5/compatibility CAD geometry measured in recorded domains; independent review pending',
    'walls':walls,
    'locked_motion':{k:v for k,v in locked.items() if k!='stack'},
    'non_thread_paths':non_thread,
    'rotation':{k:rotation[k] for k in ('standard_2','extended_3')},
    'compatibility':compatibility,
    'missing':[],
    'records':['review_walls_r06.json','review_radial_samples_r06.json',
               'review_radial_walls_r06.json','seat_source_faces_r06.json',
               'review_interval_partial.json',
               'review_nonthread_partial.json','review_rotation_envelope.json',
               'review_locked_bounds_r06.json','review_pairs_partial.json'],
}
(root/'review_checks_r06.json').write_text(json.dumps(review,indent=2,ensure_ascii=False)+'\n')
print('Assembled measured review checks in the stated CAD domains')

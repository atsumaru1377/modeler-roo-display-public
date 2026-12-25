"""Verify the STL inventory and record closed-edge results."""
import collections
import json
from pathlib import Path
import struct

root = Path(__file__).resolve().parents[1]
records = json.loads((root / 'checks_r06.json').read_text())
qa = {}
for path in sorted((root / 'STL').glob('*.stl')):
    data = path.read_bytes()
    count = struct.unpack_from('<I', data, 80)[0]
    assert len(data) == 84 + 50 * count, path
    edges = collections.Counter()
    for face in struct.iter_unpack('<12fH', data[84:]):
        pts = [tuple(face[j:j+3]) for j in (3, 6, 9)]
        for a, b in zip(pts, pts[1:] + pts[:1]):
            edges[a, b] += 1
    bad = sum(a == b or n != 1 or edges[b, a] != 1 for (a, b), n in edges.items())
    assert bad == 0, (path, bad)
    qa[path.name] = {'triangles': count, 'defective_edges': bad}
assert set(qa) == {p['name'] + '.stl' for p in records['parts'].values()}, 'stale or missing STL'
for p in records['parts'].values():
    assert (root / 'STL' / (p['name'] + '.stl')).exists(), p['name']
assert sum(p['qty'] for p in records['parts'].values()) == 26
assert sum(p['add_one'] for p in records['parts'].values()) == 10
(root / 'stl_edges_r06.json').write_text(json.dumps(qa, indent=2) + '\n')
print(f'{len(qa)} closed STLs; 26 standard parts + 10 per extension')

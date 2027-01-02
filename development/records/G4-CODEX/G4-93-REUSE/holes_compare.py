import json
from pathlib import Path
root=Path(__file__).resolve().parent
a,b=[json.loads((root.parent/path/'1/layout.json').read_bytes()) for path in ('G4-87-AREA/runs/12','G4-93-REUSE/holes')]
print('Original CAD, holes and gross rings compared across joint modes')
print('Different top-level fields', [k for k in a if a[k]!=b.get(k)])
print('Different request fields', [k for k in a['request'] if a['request'][k]!=b['request'].get(k)])
print('Stone counts',len(a['faces']),len(b['faces']))
print('All gross rings identical',[v['ring'] for v in a['faces']]==[v['ring'] for v in b['faces']])
print('All seam paths identical', a['seams']==b['seams'])

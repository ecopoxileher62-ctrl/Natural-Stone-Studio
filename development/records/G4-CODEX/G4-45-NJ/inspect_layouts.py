from pathlib import Path
import json
from shapely.geometry import Polygon
from collections import Counter
root=Path(__file__).parent
for d in (root/'full').glob('[0-9]*/layout.json'):
 l=json.loads(d.read_bytes())
 areas=Counter()
 for f in l['faces']:
    areas[f['grade']]+=Polygon(f['ring']).area
 if any(abs(areas[g]/sum(areas.values())-v)>1e-6 for g,v in l['grade_distribution']['area_share'].items()):print(d.parent.name,'mismatch')
 print(d.parent.name,l['request']['size'],len(l['faces']),l['grade_distribution']['passed'])

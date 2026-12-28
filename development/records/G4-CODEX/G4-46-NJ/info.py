from full import *
from shapely.geometry import Polygon
import numpy as np
from arc_sites import curved_runs,convex_spans
for i in (3,6,25,4,9,21):
 r=p.inspect(raw)[i-1]
 s=Polygon(r['paths'][0],r['paths'][1:])
 print(i,round(s.area/1e6,2),[round(x.length) for x in curved_runs(s)], [round(x.length) for x in convex_spans(s)],len(s.interiors))
 data=json.loads((root.parent/'G4-45-NJ'/'full'/str(i)/'layout.json').read_bytes())
 print(sorted(round(max(Polygon(x['ring']).minimum_rotated_rectangle.exterior.segmentize(5000).length/2,0)) for x in data['faces'])[:3])

from field import *
import math
g=json.loads((root/'compactness/3/actual/geometry.json').read_bytes())
for e in g['edges']:
    pts=[tuple(round(v+u) for v,u in zip(t,g['origin_mm'])) for t in (e['points'][0],e['points'][-1])]
    if any(math.dist(pt,(85263,-19023))<200 for pt in pts):print(e['nodes'],e['owners'],pts)

from pairs import *
import curve_trial,planar_speed,ezdxf,numpy as np
from shared_seam_runtime import thresholds,_owner_is_valid,redistributed,seam_quality
from shapely.geometry import LineString
from junctions import audit
from collections import defaultdict
scale=json.loads((d/'scale-plan.json').read_bytes())
planar_speed.set_largest_board('A',scale['reference_long_mm'],np.hypot(1800,1200))
r=json.loads((root/'joint/25/actual/geometry.json').read_bytes())
edges=r['edges']
incident=defaultdict(list)
for i,e in enumerate(edges):
 for k in e['owners']:incident[k].append(i)
lines=[LineString(e['points']) for e in edges]
rules=thresholds('A')
for m in r['joint_selection']['shared_seam_unresolved']:
 i=m['edge']
 p=np.array(edges[i]['points'])
 before=seam_quality.seam_metrics(p,rules,'A')
 for alt in redistributed(p,before['straight_run']):
    for w in [.05,.2,.4,.75,1]:
        q=p+(alt['points']-p)*w
        q[[0,-1]]=p[[0,-1]]
        if not seam_quality.seam_metrics(q,rules,'A')['passed']:continue
        trial=lines.copy()
        trial[i]=LineString(q)
        if all(_owner_is_valid(trial,incident,k,{},(1800,1200)) for k in m['owners']) and audit(trial,643)['ok']:
            print(i,w,alt['family'])
            break

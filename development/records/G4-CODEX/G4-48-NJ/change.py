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
 if before["bow"]["bow_ratio"]==0:continue
 t=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
 t/=t[-1]
 for factor in (.025,-.025,.05,-.05,.1,-.1,.2,-.2):
    q=p+factor*(t*(1-t))[:,None]*(p[-1]-p[0])
    if not seam_quality.seam_metrics(q,rules,'A')['passed']:continue
    trial=lines.copy()
    trial[i]=LineString(q)
    if all(_owner_is_valid(trial,incident,k,{},(1800,1200)) for k in m['owners']) and audit(trial,643)['ok']:
        import regions
        for k in m['owners']:
            for ll in (lines,trial):
                r=regions.stone([ll[u] for u in incident[k]]);print(i,k,factor,r['grade'],r['face'].area)
        break

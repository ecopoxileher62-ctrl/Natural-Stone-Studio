from pairs import *
import curve_trial,planar_speed,ezdxf,numpy as np
from ring_balance import rebalance
from shared_seam_runtime import thresholds
from regions import stone
from shapely.geometry import LineString
from collections import Counter
scale=json.loads((d/'scale-plan.json').read_bytes())
planar_speed.set_largest_board('A',scale['reference_long_mm'],np.hypot(1800,1200))
curves=curve_trial.collect(ezdxf.readfile(d/'source.dxf').modelspace())
import sys
hits=Counter()
def trace(frame,event,arg):
 if event=='line' and frame.f_code.co_name=='rebalance':hits[frame.f_lineno]+=1
 return trace if frame.f_code.co_name=='rebalance' else None
sys.settrace(trace)
out,c=rebalance(edges,data['joint_selection']['shared_seam_unresolved'],curves,np.asarray(data['origin_mm']),'A',thresholds('A'),(15307937/37)**.5,(1800,1200),json.loads((d/'limits.json').read_bytes()),scale['target_area_share'])
sys.settrace(None)
print(sorted(hits.items()))
print(len(c),set(x['owner'] for x in c))
areas=Counter()
for k in grades:
 s=stone([LineString(e['points']) for e in out if k in e['owners']])
 areas[s['grade'].value]+=s['face'].area/15307937
print(areas)

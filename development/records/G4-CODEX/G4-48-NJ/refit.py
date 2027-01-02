from pairs import *
import curve_trial,planar_speed,ezdxf,numpy as np
from area_nodes import fit
from shared_seam_runtime import thresholds
from regions import stone
from shapely.geometry import LineString
from collections import Counter
scale=json.loads((d/'scale-plan.json').read_bytes())
planar_speed.set_largest_board('A',scale['reference_long_mm'],np.hypot(1800,1200))
curves=curve_trial.collect(ezdxf.readfile(d/'source.dxf').modelspace())
for run in ('joint','local'):
 data=json.loads((root/run/'25/actual/geometry.json').read_bytes())
 out,c=fit(data['edges'],data['joint_selection']['shared_seam_unresolved'],'A',thresholds('A'),(15307937/37)**.5,(1800,1200),json.loads((d/'limits.json').read_bytes()),scale['target_area_share'],contacts=(curves,np.asarray(data['origin_mm'])))
 print(run,len(c),len(data['joint_selection']['shared_seam_unresolved']))
 areas=Counter()
 for k in grades:
    s=stone([LineString(e['points']) for e in out if k in e['owners']])
    areas[s['grade'].value]+=s['face'].area/15307937
 print(areas)

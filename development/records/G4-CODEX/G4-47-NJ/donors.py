from full import *
import curve_trial,planar_speed
from planar_joint import reuse_adjacent_seam_shapes
from shared_seam_runtime import thresholds
for i in [3,25]:
 d=root/'final'/str(i)
 scale=json.loads((d/'scale-plan.json').read_bytes())
 planar_speed.set_largest_board('A',scale['reference_long_mm'],2163)
 r=json.loads((d/'actual/geometry.json').read_bytes())
 pending=r['joint_selection']['shared_seam_unresolved']
 es,changes=reuse_adjacent_seam_shapes(r['edges'],pending,thresholds('A'),(1800,1200),json.loads((d/'limits.json').read_bytes()),(json.loads((d/'request.json').read_bytes())['area']/r['stones'])**.5,style='A',whole_region=True)
 print(i,len(changes),len(pending),flush=True)

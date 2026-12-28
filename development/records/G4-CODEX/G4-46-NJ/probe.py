from full import *
import curve_trial,planar_speed
from shared_seam_runtime import thresholds
from area_nodes import fit
def probe(i):
 d=root.parent/'G4-45-NJ'/'full'/str(i)
 plan=json.loads((d/'scale-plan.json').read_bytes())
 planar_speed.set_largest_board('A',plan['reference_long_mm'],2163)
 data=json.loads((d/'actual/geometry.json').read_bytes())
 req=json.loads((d/'request.json').read_bytes())
 edges,changes=fit(data['edges'],data['joint_selection']['shared_seam_unresolved'],'A',thresholds('A'),(req['area']/data['stones'])**.5,[1800,1200],json.loads((d/'limits.json').read_bytes()),plan['target_area_share'])
 print(i,len(changes),changes[-1:] ,flush=True)
if __name__=='__main__':
 for i in [4,9,21,3,6,25]:probe(i)

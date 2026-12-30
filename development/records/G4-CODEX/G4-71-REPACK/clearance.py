import json,sys,ezdxf,numpy as np
from pathlib import Path
root=Path(__file__).parent
from stone_limit_worker import LIVE
sys.path.insert(0,str(LIVE))
import curve_trial,regions,planar_speed
from grade_bands import large_band_upper_mm
from shared_seam_runtime import thresholds
from native import collect
from blank_clearance import separate
from shapely.geometry import LineString
raw=root/"Cplus"
scale=json.loads((raw/"scale-plan.json").read_bytes())
g=json.loads((raw/"actual/geometry.json").read_bytes())
net=(1800,1200)
planar_speed.set_largest_board("C",scale["reference_long_mm"],large_band_upper_mm(*net))
edges=g["edges"]
unit=(120000000/143)**.5
report=json.loads((raw/"actual/report.json").read_bytes())
unit=np.linalg.norm(np.subtract(*report["junctions"]["near"][0][:2]))/report["junctions"]["near"][0][2]
print("unit",unit)
curves=collect(list(ezdxf.readfile(raw/"source.dxf").modelspace()))
check=lambda edges:regions.audit([LineString(e["points"]) for e in edges],unit)
print("before",check(edges))
out,moves=separate(edges,curves,np.asarray(g["origin_mm"]),unit,net,thresholds("C"),"C",g["joint_selection"]["shared_seam_unresolved"])
print("after",moves,check(out))
assert check(out)["ok"]

from bridge import *
from stone_limit_worker import LIVE,stone_scale_factor
sys.path.insert(0,str(LIVE))
import curve_trial,regions,planar_speed
from grade_bands import large_band_upper_mm
from stone_limit_generation import polygon_metrics
src=json.loads((root/"bridge-43.json").read_bytes())
f=src["faces"][0]
net=(1200,1200)
planar_speed.set_largest_board("A",src["scale"]["reference_long_mm"],large_band_upper_mm(*net))
planar_speed.set_scale_factor(stone_scale_factor("A",math.sqrt(src["request"]["area"]/111)))
state=regions.stone([LineString(f["ring"])])
check=polygon_metrics(Polygon(f["ring"]),state["measure"],dict(maximum_length_mm=1200,maximum_width_mm=1200),net,regions.exact_stock_fit)
print(state["hard"],state["grade"],state["measure"].effective_edge_count,check)
assert not state["hard"] and state["grade"].value==f["grade"] and not check["violations"]

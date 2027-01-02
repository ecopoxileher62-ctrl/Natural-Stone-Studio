import json,sys
from pathlib import Path
from stone_limit_worker import LIVE
sys.path.insert(0,str(LIVE))
import curve_trial,planar_speed
from grade_bands import large_band_upper_mm
from board_clearance import redistribute
from shared_seam_runtime import _owner_is_valid
from collections import defaultdict
from shapely.geometry import LineString
planar_speed.install()
p=Path(sys.argv[1])
g=json.loads((p/'actual/geometry.json').read_bytes())
s=json.loads((p/'scale-plan.json').read_bytes())
s["unit_mm"]=(json.loads((p/"request.json").read_bytes())["area"]/s["piece_count"])**.5
net=tuple(g['net_mm'])
limits=json.loads((p/'limits.json').read_bytes())
planar_speed.set_largest_board(g['style'],s['reference_long_mm'],large_band_upper_mm(*net))
out,moves=redistribute(g['edges'],net,limits,s['unit_mm'])
print(moves)
for edges in (g['edges'],out):
 inc=defaultdict(list)
 for i,e in enumerate(edges):
  for k in e['owners']:inc[k].append(i)
 lines=[LineString(e['points']) for e in edges]
 print([k for k in inc if not _owner_is_valid(lines,inc,k,limits,net)])
from junctions import audit
print(str(audit(lines,s["unit_mm"]))[:180])

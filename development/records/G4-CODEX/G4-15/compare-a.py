import json
from pathlib import Path
from time import perf_counter
import curve_trial
from planar_speed import install, set_largest_board
from planar_joint import coordinate_shared_nodes, reuse_adjacent_seam_shapes
from grade_bands import large_band_upper_mm
from largest_stone_scale import largest_stone_in_stock
from shared_seam_runtime import thresholds, seam_quality

root = Path(__file__).resolve().parent
older = root.parent/'REVIEW102/matrix-final/A-1200x1200'
newer = root.parent/'G4-14/A-square1200'
before, after = [json.loads(next(p.rglob('geometry.json')).read_bytes()) for p in (older,newer)]
old_failures = {item["edge"] for item in before["joint_selection"]["shared_seam_unresolved"]}
deviations = after["joint_selection"]["shared_seam_unresolved"]
initial = {item["edge"] for item in deviations}
assert all(a["nodes"]==b["nodes"] and a["owners"]==b["owners"]
           for a,b in zip(before["edges"],after["edges"],strict=True))
style = after["style"]
net = tuple(after["net_mm"])
limits = dict(maximum_length_mm=net[0], maximum_width_mm=net[1])
unit = (120e6 / after["stones"])**.5
rules=thresholds(style)
install()
set_largest_board(style,largest_stone_in_stock(style,net)["factor"],large_band_upper_mm(*net))
t=perf_counter()
result, edits=coordinate_shared_nodes(after["edges"],deviations,rules,net,limits,unit,style=style)
result, reuse_edits = reuse_adjacent_seam_shapes(result,deviations,rules,net,limits,unit,style=style)
edits.extend(reuse_edits)
remaining = {item["edge"] for item in deviations}
assert remaining == {i for i,e in enumerate(result) if len(e["owners"])==2
                     and not seam_quality.seam_metrics(e["points"],rules,style)["passed"]}
assert all(a==b for a,b in zip(after["edges"],result,strict=True) if len(a["owners"])==1)
print(json.dumps(dict(old=len(old_failures),initial=len(initial),added=sorted(initial-old_failures),
                      cleared=sorted(old_failures-initial),remaining=len(remaining),
                      recovered=sorted(initial-remaining),
                      recovered_new=sorted((initial-remaining)-old_failures),
                      seconds=perf_counter()-t, edits=edits),indent=2))

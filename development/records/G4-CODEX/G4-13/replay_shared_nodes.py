"""Re-run only shared-node coordination on the archived B field."""
from pathlib import Path
from time import perf_counter
import json
import curve_trial
from planar_joint import coordinate_shared_nodes
from shared_seam_runtime import thresholds, seam_quality
from junctions import audit
from planar_speed import install, set_largest_board
from grade_bands import large_band_upper_mm
from largest_stone_scale import largest_stone_in_stock
install()
from shapely.geometry import LineString

folder = Path(__file__).resolve().parent
source = next((folder.parent / "REVIEW102/g4-12-B1800-final").rglob("geometry.json"))
geometry = json.loads(source.read_bytes())
edges = geometry["edges"]
remaining = geometry["joint_selection"]["shared_seam_unresolved"]
net = (1800., 1200.)
set_largest_board("B", largest_stone_in_stock("B", net)["factor"], large_band_upper_mm(*net))
limits = dict(maximum_length_mm=net[0], maximum_width_mm=net[1])
unit = (120e6 / geometry["stones"])**.5
rules = thresholds("B")
start = perf_counter()
before = len(remaining)
result, changes = coordinate_shared_nodes(edges, remaining, rules, net, limits, unit)
after = [i for i, edge in enumerate(result)
         if len(edge["owners"]) == 2
         and not seam_quality.seam_metrics(edge["points"], rules, "B")["passed"]]
assert after == [item["edge"] for item in remaining]
assert all(a == b for a, b in zip(edges, result) if len(a["owners"]) == 1)
report = audit([LineString(edge["points"]) for edge in result], unit)
assert report["ok"]
print(json.dumps(dict(before=before, after=len(after), elapsed=perf_counter()-start,
                      changes=changes, junctions=report), indent=2))

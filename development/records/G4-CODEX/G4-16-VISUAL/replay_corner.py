"""Audit a real 120 m² field before and after corner repair."""
import json
from pathlib import Path
from time import perf_counter

import numpy as np
from shapely.geometry import LineString
import curve_trial
from grade_bands import large_band_upper_mm
from junctions import audit
from largest_stone_scale import largest_stone_in_stock
from planar_joint import repair_narrow_seams
from planar_speed import install, set_largest_board
from shared_seam_runtime import thresholds, seam_quality

folder = Path(__file__).resolve().parent
path = next((folder.parent / "G4-15/matrix/B-1500x1000").rglob("geometry.json"))
doc = json.loads(path.read_bytes())
edges = doc["edges"]
unresolved = doc["joint_selection"]["shared_seam_unresolved"]
style = doc["style"]
net = tuple(doc["net_mm"])
limits = dict(maximum_length_mm=max(net), maximum_width_mm=min(net))
unit = (120e6 / doc["stones"])**.5
rules = thresholds(style)
install()
set_largest_board(style, largest_stone_in_stock(style, net)["factor"], large_band_upper_mm(*net))

def audit_seams(field):
    return {i: seam_quality.seam_metrics(edge["points"], rules, style)
            for i, edge in enumerate(field) if len(edge["owners"]) == 2}

start = perf_counter()
before = audit_seams(edges)
out, changes = repair_narrow_seams(edges, unresolved, rules, net, limits, unit, style=style)
after = audit_seams(out)
failed = [i for i, m in after.items() if not m["passed"]]
assert set(failed) == {item["edge"] for item in unresolved}
assert not any(before[i]["passed"] for i in failed)
assert all(a == b for a, b in zip(edges, out, strict=True) if len(a["owners"]) == 1)
assert audit([LineString(e["points"]) for e in out], unit)["ok"]
print(json.dumps(dict(
    elapsed=perf_counter()-start, edits=len(changes), before_failed=sum(not m["passed"] for m in before.values()),
    after_failed=len(failed), median_bow_before=float(np.median([m["bow"]["bow_ratio"] for m in before.values()])),
    median_bow_after=float(np.median([m["bow"]["bow_ratio"] for m in after.values()])),
    mean_error_before=float(np.mean([abs(m["bow"]["bow_ratio"]-rules["bow_ratio_p50"])
                                     for m in before.values()])),
    mean_error_after=float(np.mean([abs(m["bow"]["bow_ratio"]-rules["bow_ratio_p50"])
                                    for m in after.values()]))
),indent=2))

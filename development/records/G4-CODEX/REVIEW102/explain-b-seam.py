"""Explain the first unresolved B seam with the registered candidate and owner gates."""
from pathlib import Path
import json
from collections import Counter, defaultdict

import curve_trial
import numpy as np
from shapely.geometry import LineString
from shared_seam_runtime import _owner_violations, seam_quality, shallow_bow, thresholds

root = Path(__file__).resolve().parent
data = json.loads(next((root / "B-repair").rglob("geometry.json")).read_bytes())
edges = data["edges"]
remaining = data["joint_selection"]["shared_seam_unresolved"]
print(Counter(tuple(deviation["failures"]) for deviation in remaining))
index = remaining[0]["edge"]
edge = edges[index]
links = defaultdict(list)
lines = [LineString(record["points"]) for record in edges]
for i, record in enumerate(edges):
    for owner in record["owners"]:
        links[owner].append(i)
limits = {"maximum_length_mm": 1800, "maximum_width_mm": 1200}

def reasons():
    return [_owner_violations(lines, links, owner, limits, (1800, 1200))
            for owner in edge["owners"]]

print("edge", index, "owners", edge["owners"], "original owner violations", reasons())
rules = thresholds("B")
for variant in shallow_bow(edge["points"], rules, "B"):
    points = np.array(variant["points"])
    if seam_quality.seam_metrics(points, rules, "B")["passed"]:
        lines[index] = LineString(points)
        print("first compliant bow owner violations", reasons())
        break

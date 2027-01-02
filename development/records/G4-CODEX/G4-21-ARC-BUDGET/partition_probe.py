import json
from pathlib import Path
import subprocess
from time import monotonic
import numpy as np
from shapely.geometry import Polygon, box
import curve_trial
from field_balance import rings
import reference_partition as current
from shared_seam_runtime import thresholds

ns = {"__file__": current.__file__, "__name__": "prior_partition"}
prior = subprocess.check_output(["git","show","f34f9c3:research/g2_chatgpt/reference_partition.py"])
exec(compile(prior, "prior_partition", "exec"), ns)
profile = json.loads(Path("development/records/G0-FIVE-JUNCTIONS/profiles.json").read_bytes())["B"]
for label, partition in (("prior", ns["partition"]), ("new", current.partition)):
    pts, adj, targets, unit, route = partition(
        box(0,0,12000,10000), 306, 43, profile, monotonic()+90, curve_trial.partition)
    paths = rings(adj,306)
    interior = {frozenset(e) for e, owners in adj.items() if len(owners)==2}
    costs = [current.arc_corner_cost(pts,p,interior,unit,thresholds("B")["bow_ratio_p50"]) for p in paths]
    areas = np.array([Polygon(pts[p]).area for p in paths])
    print(label, route, "pressure", sum(costs), "affected", sum(c>0 for c in costs),
          "area_cv", areas.std()/areas.mean(), "target_total", targets.sum())

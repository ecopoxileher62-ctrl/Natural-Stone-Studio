"""Compute matrix metrics for the repaired B 900x600 run, same method as summarize.py."""
import sys, json
from pathlib import Path
from collections import defaultdict
import numpy as np
from shapely.geometry import Polygon, LineString

WT = Path(r"D:/02Working software/CHATGPT/碎拼开发工作/_g4_work")
for p in [WT / "development/records/AB-VISUAL-RESTORE",
          WT / "development/records/G0-LIVE-REGION",
          WT / "development/records/G0-FIVE-JUNCTIONS",
          WT / "research/g2_chatgpt"]:
    sys.path.insert(0, str(p))

import types
if "cv2" not in sys.modules:  # B style does not use cv2; top-level import only
    sys.modules["cv2"] = types.ModuleType("cv2")
from measure_stock_reference import measure
from planar_speed import batched_fit

RUN = WT / "_replay/B-900x600-seed43-matrix"
geo = json.loads((RUN / "actual/geometry.json").read_text())
scale = json.loads((RUN / "scale-plan.json").read_text())
req = json.loads((RUN / "request.json").read_text())
style = geo["style"]
net = tuple(sorted(geo["net_mm"], reverse=True))

# Rebuild stone rings from edges by owner using polygonize on each owner's lines.
from shapely.ops import polygonize_full
edges = geo["edges"]
own = defaultdict(list)
for e in edges:
    for o in e["owners"]:
        own[o].append(LineString(e["points"]))
areas = []
for o in sorted(own):
    polys, _, _, _ = polygonize_full(own[o])
    if len(polys.geoms) == 1:
        areas.append(polys.geoms[0].area)
areas = np.array(areas)
print("faces:", len(areas), "stones field:", geo.get("stones"))

# largest board zero-tolerance rotation fit remaining
i = int(np.argmax(areas))
big = None
for o in sorted(own):
    polys, _, _, _ = polygonize_full(own[o])
    if len(polys.geoms) == 1 and abs(polys.geoms[0].area - areas[i]) < 1e-6:
        big = polys.geoms[0]
        break
ring = list(big.exterior.coords)[:-1]
fit = batched_fit(ring, net[0], net[1], tolerance=0)
remaining_mm = -fit.best_violation
print("largest_area_mm2:", round(areas[i], 2), "scale peak_area_mm2:", round(scale["peak_area_mm2"], 2))
print("remaining_mm:", round(remaining_mm, 2), "fit angle:", round(fit.best_rotation_degrees, 2))

largest_to_reference = float(areas.max() / scale["peak_area_mm2"])
print("largest_to_reference_area:", round(largest_to_reference, 4))

# remaining-area quantile MAE (same as summarize.py)
profiles = json.loads((WT / "development/records/G0-FIVE-JUNCTIONS/profiles.json").read_text())
prof = profiles[style]
original = prof["area_quantiles"]
cv = measure(style, include_areas=True)["complete_areas_px2"]
orig_wo = np.sort(cv)[:-1]
orig_wo = orig_wo / orig_wo.mean()

remaining = np.sort(areas)[:-1]
q = np.linspace(0, 1, 21)
actual_q = np.quantile(remaining / remaining.mean(), q)
ref_q = np.quantile(orig_wo, q)
mae = float(np.mean(np.abs(actual_q - ref_q)))
print("remaining_area_quantile_mae:", round(mae, 4))
print("remaining_area_10_50_90:", [round(x, 3) for x in actual_q[[2, 10, 18]]])
print("original_remaining_area_10_50_90:", [round(x, 3) for x in ref_q[[2, 10, 18]]])

# deviations count from report
rep = json.loads((RUN / "failed-seeds/43-report.json").read_text()) if (RUN / "failed-seeds/43-report.json").exists() else None
# for a passing run, deviations are in geometry joint_selection shared_seam_unresolved
dev = len(geo["joint_selection"]["shared_seam_unresolved"])
print("deviations:", dev)
print("RESULT_JSON=" + json.dumps(dict(
    largest=dict(remaining_mm=round(remaining_mm, 2), largest_area_mm2=round(areas[i], 2)),
    largest_to_reference_area=round(largest_to_reference, 4),
    remaining_area_quantile_mae=round(mae, 4),
    deviations=dev, faces=len(areas))))

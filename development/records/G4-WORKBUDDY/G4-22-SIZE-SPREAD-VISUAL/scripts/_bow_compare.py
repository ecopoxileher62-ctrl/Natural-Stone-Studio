"""Compare seam bow of the registered original with the bow of a produced layout."""
import json, sys, types
from collections import defaultdict
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage
from shapely.geometry import MultiPoint, LineString

WT = Path(r"D:/02Working software/CHATGPT/碎拼开发工作/_g4_work")
for p in [WT / "development/records/AB-VISUAL-RESTORE",
          WT / "development/records/G0-FIVE-JUNCTIONS",
          WT / "development/records/NSS-NATURAL-SEAM-QUALITY-001",
          WT / "research/g2_chatgpt"]:
    sys.path.insert(0, str(p))
sys.modules.setdefault("cv2", types.ModuleType("cv2"))

import seam_quality as SQ
from shared_seam_runtime import thresholds

style = sys.argv[2] if len(sys.argv) > 2 else "B"
run = Path(sys.argv[1])
rules = thresholds(style)

geo = json.loads((run / "actual/geometry.json").read_text(encoding="utf8"))
edges = geo["edges"]
bows = []
for e in edges:
    if len(e["owners"]) != 2:
        continue
    m = SQ.seam_metrics(e["points"], rules, style)
    bows.append(m["bow"]["bow_mm"] / max(m["bow"]["chord_mm"], 1e-9))
bows = np.array(bows)

# the registered original: bow of every seam of every stone boundary
from fit import source
CASES = {"A": (3750, 1600, 38), "B": (2500, 2400, 26), "C": (2000, 3000, 43),
         "D": (2500, 2400, 30), "E": (4000, 1500, 35)}
w_mm, h_mm, n = CASES[style]
src, digest = source(style)
gray = np.asarray(Image.open(src).convert("L"))
labels, _ = ndimage.label(gray > 140)
labels[np.bincount(labels.ravel())[labels] < gray.size * .0005] = 0
index = ndimage.distance_transform_edt(labels == 0, return_indices=True, return_distances=False)
ids = labels[tuple(index)]
border = set(np.r_[ids[0], ids[-1], ids[:, 0], ids[:, -1]])
areas = np.bincount(ids.ravel())
full = sorted(set(np.flatnonzero(areas)) - border)
unit_mm = np.sqrt(w_mm * h_mm / n)

orig_bows = []
for i in full:
    pts = np.argwhere(ids == i)
    ring = np.asarray(MultiPoint(pts).convex_hull.exterior.coords)[:-1] * unit_mm
    if len(ring) < 3:
        continue
    m = SQ.seam_metrics(ring.tolist(), rules, style)
    orig_bows.append(m["bow"]["bow_mm"] / max(m["bow"]["chord_mm"], 1e-9))
orig_bows = np.array(orig_bows)

def stats(values, name):
    print(f"{name}: n={len(values)} bow/chord mean={values.mean():.4f} "
          f"p10={np.quantile(values,.1):.4f} p50={np.quantile(values,.5):.4f} "
          f"p90={np.quantile(values,.9):.4f}")

stats(orig_bows, "registered original seams (convex hull)")
stats(bows, "produced layout seams")

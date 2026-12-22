"""Effective edge counts of the registered original's stones, measured the same way
the product measures a laid-out stone (corner clusters in a 140 mm window)."""
import sys, types
from collections import Counter
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage
from shapely.geometry import MultiPoint, Polygon

WT = Path(r"D:/02Working software/CHATGPT/碎拼开发工作/_g4_work")
for p in [WT / "development/records/AB-VISUAL-RESTORE",
          WT / "development/records/G0-FIVE-JUNCTIONS",
          WT / "research/g2_chatgpt"]:
    sys.path.insert(0, str(p))
sys.modules.setdefault("cv2", types.ModuleType("cv2"))

from fit import source
from measure_stock_reference import measure
from field_sample import GRADER

style = sys.argv[1] if len(sys.argv) > 1 else "B"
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
unit_mm = np.sqrt(w_mm * h_mm / n)   # millimetres per pixel unit of the original

eff = Counter()
for i in full:
    pts = np.argwhere(ids == i)
    outline = MultiPoint(pts).convex_hull
    hull = np.asarray(outline.exterior.coords)[:-1]
    if len(hull) < 3:
        continue
    # millimetre polygon of the stone
    poly = Polygon(hull * unit_mm)
    if not poly.is_valid:
        poly = poly.buffer(0)
    st = GRADER.classify("original", poly)
    eff[int(st.measure.effective_edge_count)] += 1
print("original", style, "stones", len(full), "effective edge histogram:", dict(sorted(eff.items())))
vals = [k for k, c in eff.items() for _ in range(c)]
print("mean effective edges:", round(float(np.mean(vals)), 2))

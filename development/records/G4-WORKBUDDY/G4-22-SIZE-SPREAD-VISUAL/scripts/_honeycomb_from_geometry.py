"""Measure the honeycomb signature from a geometry.json (any stage)."""
import json, sys, types
from collections import defaultdict, Counter
from pathlib import Path
import numpy as np
from shapely.geometry import LineString
from shapely.ops import polygonize_full

WT = Path(r"D:/02Working software/CHATGPT/碎拼开发工作/_g4_work")
for p in [WT / "development/records/AB-VISUAL-RESTORE",
          WT / "development/records/G0-LIVE-REGION",
          WT / "research/g2_chatgpt"]:
    sys.path.insert(0, str(p))
sys.modules.setdefault("cv2", types.ModuleType("cv2"))

path = Path(sys.argv[1])
style = sys.argv[2] if len(sys.argv) > 2 else "B"
geo = json.loads(path.read_text(encoding="utf8"))
edges = geo["edges"]
own = defaultdict(list)
for i, e in enumerate(edges):
    for o in e["owners"]:
        own[o].append(i)
faces = {}
for owner in sorted(own):
    polys, _, _, _ = polygonize_full([LineString(edges[j]["points"]) for j in own[owner]])
    if len(polys.geoms) == 1:
        faces[owner] = polys.geoms[0]

areas = np.array([f.area for f in faces.values()])
norm = areas / areas.mean()
# The honeycomb shape is counted on the effective corner clusters, not on the
# raw vertices of a curved seam.
import regions
eff_hist = Counter()
for owner, f in faces.items():
    st = regions.stone([LineString(edges[j]["points"]) for j in own[owner]])
    eff_hist[int(st["measure"].effective_edge_count)] += 1
corners = eff_hist
angles = []
for f in faces.values():
    ring = np.asarray(f.exterior.coords)[:-1]
    for k in range(len(ring)):
        a, b, c = ring[k - 1], ring[k], ring[(k + 1) % len(ring)]
        v1, v2 = a - b, c - b
        n1, n2 = np.linalg.norm(v1), np.linalg.norm(v2)
        if n1 > 1e-9 and n2 > 1e-9:
            angles.append(np.degrees(np.arccos(float(np.clip(v1 @ v2 / (n1 * n2), -1, 1)))))
angles = np.array(angles)
neighbours = defaultdict(set)
for e in edges:
    if len(e["owners"]) == 2:
        a, b = e["owners"]
        neighbours[a].add(b)
        neighbours[b].add(a)
degrees = [len(neighbours[o]) for o in faces]
cent = {o: f.centroid for o, f in faces.items()}
nn = np.array([min(np.hypot(cent[o].x - cent[q].x, cent[o].y - cent[q].y)
                   for q in faces if q != o) for o in faces])

from measure_stock_reference import measure
orig = measure(style, include_areas=True)["complete_areas_px2"]
oarr = np.array(orig, dtype=float)
onorm = oarr / oarr.mean()

out = dict(
    source=path.parent.name + "/" + path.name,
    style=style,
    produced=dict(
        stones=len(faces),
        area_cv=round(float(areas.std() / areas.mean()), 4),
        p5=round(float(np.quantile(norm, .05)), 4),
        p95=round(float(np.quantile(norm, .95)), 4),
        q10_50_90=[round(float(np.quantile(norm, q)), 4) for q in (.1, .5, .9)],
        hexagon_share=round(corners.get(6, 0) / len(faces), 4),
        corner_hist=dict(sorted(corners.items())),
        angle_mean=round(float(angles.mean()), 2),
        angle_std=round(float(angles.std()), 2),
        degree_mean=round(float(np.mean(degrees)), 3),
        degree_std=round(float(np.std(degrees)), 3),
        share_six_neighbours=round(sum(1 for d in degrees if d == 6) / len(degrees), 4),
        nn_distance_cv=round(float(nn.std() / nn.mean()), 4),
    ),
    registered_original=dict(
        stones=int(len(oarr)),
        area_cv=round(float(oarr.std() / oarr.mean()), 4),
        p5=round(float(np.quantile(onorm, .05)), 4),
        p95=round(float(np.quantile(onorm, .95)), 4),
        q10_50_90=[round(float(np.quantile(onorm, q)), 4) for q in (.1, .5, .9)],
    ),
)
print(json.dumps(out, ensure_ascii=False, indent=2))

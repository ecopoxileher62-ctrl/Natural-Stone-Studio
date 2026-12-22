"""Build a per-stone schedule (number, area, grade) from a produced layout."""
import json, sys
from collections import defaultdict
from pathlib import Path
import numpy as np
from shapely.geometry import LineString
from shapely.ops import polygonize_full

WT = Path(r"D:/02Working software/CHATGPT/碎拼开发工作/_g4_work")
for p in [WT / "development/records/AB-VISUAL-RESTORE",
          WT / "development/records/G0-LIVE-REGION",
          WT / "research/g2_chatgpt"]:
    sys.path.insert(0, str(p))

run = Path(sys.argv[1])
out_csv = Path(sys.argv[2]) if len(sys.argv) > 2 else None
geo = json.loads((run / "actual/geometry.json").read_text(encoding="utf8"))
scale = json.loads((run / "scale-plan.json").read_text(encoding="utf8"))
style = geo["style"]
edges = geo["edges"]
inc = defaultdict(list)
for i, e in enumerate(edges):
    for o in e["owners"]:
        inc[o].append(i)

from grade_bands import band_edges_mm, classify
largest = scale["reference_long_mm"]
small_edge, medium_edge = band_edges_mm(style, largest)

rows = []
for owner in sorted(inc):
    polys, _, _, _ = polygonize_full([LineString(edges[j]["points"]) for j in inc[owner]])
    if len(polys.geoms) != 1:
        continue
    face = polys.geoms[0]
    xs, ys = face.exterior.xy
    length = max(max(xs) - min(xs), max(ys) - min(ys))
    band = classify(length, style, largest)
    rows.append(dict(number=owner + 1, area_mm2=round(face.area, 1),
                     length_mm=round(length, 1), band=band,
                     vertices=len(face.exterior.coords) - 1))

rows.sort(key=lambda r: -r["area_mm2"])
bands = defaultdict(lambda: [0, 0.0])
for r in rows:
    bands[r["band"]][0] += 1
    bands[r["band"]][1] += r["area_mm2"]
total = sum(r["area_mm2"] for r in rows)
print(f"style={style} stones={len(rows)} area_sum={total:.0f} "
      f"edges=({small_edge:.1f}, {medium_edge:.1f})")
for band in "PMS":
    if band in bands:
        n, a = bands[band]
        print(f"  {band}: {n} stones, {a/total:.1%} of area")
if out_csv:
    with out_csv.open("w", encoding="utf8") as fh:
        fh.write("number,area_mm2,length_mm,band\n")
        for r in rows:
            fh.write(f"{r['number']},{r['area_mm2']},{r['length_mm']},{r['band']}\n")
    print("wrote", out_csv)

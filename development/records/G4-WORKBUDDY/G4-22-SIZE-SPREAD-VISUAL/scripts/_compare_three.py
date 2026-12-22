"""Three-way comparison: registered original, B 900x600 optimised, B 1200x1200."""
import json, sys
from collections import defaultdict
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from shapely.geometry import LineString
from shapely.ops import polygonize_full

WT = Path(r"D:/02Working software/CHATGPT/碎拼开发工作/_g4_work")
for p in [WT / "development/records/AB-VISUAL-RESTORE",
          WT / "development/records/G0-LIVE-REGION",
          WT / "research/g2_chatgpt"]:
    sys.path.insert(0, str(p))

runs = [("B-900x600-seed43-final-b900", "B 900x600  (934 stones)"),
        ("B-1200x1200-seed43-final-b1200", "B 1200x1200  (306 stones)")]
out_png = Path(sys.argv[1])

SIDE = 760
GAP = 26
HEAD = 170
canvas = Image.new("RGB", (SIDE * 3 + GAP * 2, SIDE + HEAD), "white")
draw = ImageDraw.Draw(canvas)

src = Image.open(WT / "references/originals/B/REF-B-original.webp").convert("L")
canvas.paste(src.resize((SIDE, SIDE), Image.LANCZOS).convert("RGB"), (0, HEAD))

for index, (run_name, caption) in enumerate(runs):
    run = WT / "_replay" / run_name
    if not (run / "actual/geometry.json").exists():
        continue
    geo = json.loads((run / "actual/geometry.json").read_text(encoding="utf8"))
    edges = geo["edges"]
    own = defaultdict(list)
    for i, e in enumerate(edges):
        for o in e["owners"]:
            own[o].append(i)
    rings = []
    for owner in sorted(own):
        polys, _, _, _ = polygonize_full([LineString(edges[j]["points"]) for j in own[owner]])
        if len(polys.geoms) == 1:
            rings.append(np.asarray(polys.geoms[0].exterior.coords))
    allx = np.concatenate([r[:, 0] for r in rings])
    ally = np.concatenate([r[:, 1] for r in rings])
    minx, maxx, miny, maxy = allx.min(), allx.max(), ally.min(), ally.max()
    scale = (SIDE - 30) / max(maxx - minx, maxy - miny)
    panel = Image.new("RGB", (SIDE, SIDE), "white")
    pd = ImageDraw.Draw(panel)
    for r in rings:
        pts = [((x - minx) * scale + 15, (maxy - y) * scale + 15) for x, y in r]
        pd.line(pts, fill=(20, 20, 20), width=1)
    x0 = (index + 1) * (SIDE + GAP)
    canvas.paste(panel, (x0, HEAD))
    draw.text((x0 + 16, 24), caption, fill=(0, 0, 0))
    draw.text((x0 + 16, 48), "same registered original, same 120 m2 field", fill=(90, 90, 90))

draw.text((20, 24), "REGISTERED ORIGINAL B  (27 stones)", fill=(0, 0, 0))
draw.text((20, 48), "area CV 0.729   q10 / q50 / q90 = 0.21 / 0.87 / 2.06", fill=(60, 60, 60))
draw.text((20, 68), "one big stone dominates, small ones fill the gaps,", fill=(90, 90, 90))
draw.text((20, 86), "cells are irregular, seams curve softly", fill=(90, 90, 90))
draw.text((20, 112), "The stone size follows from the stock: the stock decides the largest", fill=(110, 110, 110))
draw.text((20, 130), "stone, and every other stone follows that size.", fill=(110, 110, 110))
canvas.save(out_png)
print("wrote", out_png)

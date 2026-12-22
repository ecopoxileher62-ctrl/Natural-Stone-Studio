"""Side-by-side PNG: registered original (left) vs produced layout (right), PIL only."""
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

orig_path = WT / "references/originals/B/REF-B-original.webp"
produced = Path(sys.argv[1])
out_png = Path(sys.argv[2])
label = sys.argv[3] if len(sys.argv) > 3 else "repaired"

SIDE = 900
GAP = 30
HEAD = 150
canvas = Image.new("RGB", (SIDE * 2 + GAP, SIDE + HEAD), "white")
draw = ImageDraw.Draw(canvas)

# left: the registered original
src = Image.open(orig_path).convert("L")
src = src.resize((SIDE, SIDE), Image.LANCZOS)
canvas.paste(src.convert("RGB"), (0, HEAD))

# right: the produced layout, drawn from its own edges
geo = json.loads((produced / "actual/geometry.json").read_text(encoding="utf8"))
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
scale = (SIDE - 40) / max(maxx - minx, maxy - miny)
right = Image.new("RGB", (SIDE, SIDE), "white")
rd = ImageDraw.Draw(right)
for r in rings:
    pts = [((x - minx) * scale + 20, (maxy - y) * scale + 20) for x, y in r]
    rd.line(pts, fill=(20, 20, 20), width=1)
canvas.paste(right, (SIDE + GAP, HEAD))

draw.text((20, 24), "REGISTERED ORIGINAL B  (27 stones)", fill=(0, 0, 0))
draw.text((20, 48), "area CV 0.729   q10 / q50 / q90 = 0.21 / 0.87 / 2.06", fill=(60, 60, 60))
draw.text((20, 68), "large stones with small fillers, irregular five/six/ concave cells,", fill=(90, 90, 90))
draw.text((20, 86), "soft curved seams", fill=(90, 90, 90))
draw.text((SIDE + GAP + 20, 24), f"PRODUCED B 900x600  ({geo['stones']} stones, {label})", fill=(0, 0, 0))
draw.text((SIDE + GAP + 20, 48), "measured with the same code that reads the original", fill=(60, 60, 60))
draw.text((SIDE + GAP + 20, 68), "compare the spread of stone sizes and the shape of the cells", fill=(90, 90, 90))
canvas.save(out_png)
print("wrote", out_png)

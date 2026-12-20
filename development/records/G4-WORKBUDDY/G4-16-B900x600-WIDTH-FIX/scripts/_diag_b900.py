"""Read-only replay of the B 900x600 failed layout: why are 16 stones rejected?"""
import json, sys
from pathlib import Path
from collections import defaultdict

ROOT = Path(r"D:/02Working software/CHATGPT/碎拼开发工作/_g4_work")
sys.path.insert(0, str(ROOT / "development/records/G0-LIVE-REGION"))
sys.path.insert(0, str(ROOT / "research/g2_chatgpt"))

from shapely.geometry import LineString
import regions

JF = ROOT / "development/records/G4-CODEX/G4-15/matrix-extra/B-900x600/runs/1484a878f9e74989b004fa6cc6091ba8/1/actual/joint-first.json"
d = json.loads(JF.read_text(encoding="utf8"))
edges = d["edges"]
net = (900.0, 600.0)

own = defaultdict(list)
for idx, e in enumerate(edges):
    for o in e["owners"]:
        own[o].append(idx)

report = d["report"]
viol_ids = [v["id"] for v in report["violations"]]
print("violation ids:", viol_ids)
print("counts:", [(v["id"], v.get("counts"), v.get("width"), v.get("stock"), v.get("hard")) for v in report["violations"]])
print()

for i in viol_ids:
    lines = [LineString(edges[j]["points"]) for j in own[i]]
    try:
        s = regions.stone(lines)
    except Exception as exc:
        print(f"id={i} RECONSTRUCT FAILED {exc}")
        continue
    m = s["measure"]
    face = s["face"]
    # classify each incident edge by owner count: 1 = region boundary, 2 = shared seam
    nb = sum(1 for j in own[i] if len(edges[j]["owners"]) == 1)
    ns = sum(1 for j in own[i] if len(edges[j]["owners"]) == 2)
    fit = regions.exact_stock_fit(list(face.exterior.coords)[:-1], *net, tolerance=0)
    print(f"id={i:4d} edges={len(lines)} boundary={nb} shared={ns} "
          f"eff_edges={m.effective_edge_count} ring_count={regions.count(face)} "
          f"width={m.effective_width_mm:.2f} aspect={m.aspect_ratio:.3f} "
          f"hard={s['hard']} fit={fit.fits} grade={s['grade']}")

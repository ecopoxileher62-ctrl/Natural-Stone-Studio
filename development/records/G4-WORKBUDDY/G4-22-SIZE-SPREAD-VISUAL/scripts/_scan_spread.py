"""Scan B 900x600 layout parameters against the registered original's size spread.

For each combination: generate with the real engine, then measure the area
spread (CV, quantiles) and the honeycomb shape signature, and compare with the
registered original (area CV 0.7293 for B).
"""
import json, os, subprocess, sys, time
from pathlib import Path

WT = Path(r"D:/02Working software/CHATGPT/碎拼开发工作/_g4_work")
PY = r"D:/02Working software/CHATGPT/碎拼开发工作/_verify_v034/Natural-Stone-Studio/python/python.exe"
RUNNER = WT / "development/records/G4-WORKBUDDY/G4-19-A-SEAM-CORNER-REPAIR/scripts/_run_style.py"
SRC = WT / "development/records/G4-CODEX/G4-15/matrix-extra/B-900x600/runs/1484a878f9e74989b004fa6cc6091ba8/1"
METRIC = WT / "_scan_metric.py"

METRIC.write_text('''
import json, sys, types
from collections import defaultdict, Counter
from pathlib import Path
import numpy as np
from shapely.geometry import LineString
from shapely.ops import polygonize_full
WT = Path(r"%s")
for p in [WT/"development/records/AB-VISUAL-RESTORE", WT/"development/records/G0-LIVE-REGION", WT/"research/g2_chatgpt"]:
    sys.path.insert(0, str(p))
sys.modules.setdefault("cv2", types.ModuleType("cv2"))
import regions
run = Path(sys.argv[1])
geo = json.loads((run/"actual/geometry.json").read_text(encoding="utf8"))
edges = geo["edges"]; own = defaultdict(list)
for i, e in enumerate(edges):
    for o in e["owners"]: own[o].append(i)
areas = []; eff = Counter()
for o in sorted(own):
    polys, _, _, _ = polygonize_full([LineString(edges[j]["points"]) for j in own[o]])
    if len(polys.geoms) != 1: continue
    areas.append(polys.geoms[0].area)
    st = regions.stone([LineString(edges[j]["points"]) for j in own[o]])
    eff[int(st["measure"].effective_edge_count)] += 1
a = np.array(areas); n = a/a.mean()
rep = json.loads((run/"actual/report.json").read_text(encoding="utf8"))
out = dict(cv=round(float(a.std()/a.mean()), 4),
           q10_50_90=[round(float(np.quantile(n, q)), 3) for q in (.1, .5, .9)],
           hexagon_share=round(eff.get(6, 0)/len(a), 4),
           violations=len(rep.get("violations", [])), local_pass=rep.get("local_pass"),
           grade={k.split(".")[-1]: round(v, 4) for k, v in (rep.get("grade_area") or {}).items()})
print("METRICS" + json.dumps(out))
''' % str(WT).replace("\\", "\\\\"), encoding="utf8")

COMBOS = json.loads(sys.argv[1])
results = []
for combo in COMBOS:
    floor = combo.get("floor", 0)
    thin = combo.get("thin", 90)
    aw = combo.get("area_weight", 0)
    aspect = combo.get("aspect", 0)
    sides = combo.get("sides", 0)
    label = f"scan-f{floor}-t{thin}-a{aw}-g{aspect}-s{sides}"
    env = dict(os.environ)
    env.update(NSS_STYLE="B", NSS_STOCK="900,600", NSS_SEED="43", NSS_RUN_LABEL=label,
               NSS_SRC_DIR=str(SRC), NSS_NO_RECOVERY="1",
               NSS_MIN_TARGET_AREA_MM2=str(floor), NSS_B_THIN_WEIGHT=str(thin),
               NSS_B_AREA_WEIGHT=str(aw), NSS_B_ASPECT_GOAL=str(aspect),
               NSS_LAYOUT_PREFERRED_SIDES=str(sides))
    t0 = time.perf_counter()
    try:
        subprocess.run([PY, str(RUNNER)], env=env, capture_output=True, text=True, timeout=1200)
    except subprocess.TimeoutExpired:
        pass
    out_dir = WT / "_replay" / f"B-900x600-seed43-{label}"
    metrics = {}
    if (out_dir / "actual/report.json").exists():
        m = subprocess.run([PY, str(METRIC), str(out_dir)], capture_output=True, text=True)
        for line in m.stdout.splitlines():
            if line.startswith("METRICS"):
                metrics = json.loads(line[7:])
    row = dict(floor=floor, thin=thin, area_weight=aw, aspect=aspect, sides=sides,
               seconds=round(time.perf_counter() - t0, 1), **metrics)
    results.append(row)
    print(json.dumps(row, ensure_ascii=False), flush=True)
    (WT / "_spread_scan.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf8")
METRIC.unlink(missing_ok=True)
print("DONE")

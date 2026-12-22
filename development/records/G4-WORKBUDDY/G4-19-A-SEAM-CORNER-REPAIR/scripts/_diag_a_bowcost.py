"""For the residual A seams: which bow layout passes the seam gate and how many
corner clusters does it add to each owner?"""
import sys, json
from pathlib import Path
from collections import defaultdict, Counter
import numpy as np
from shapely.geometry import LineString

WT = Path(r"D:/02Working software/CHATGPT/碎拼开发工作/_g4_work")
for p in [WT / "development/records/NSS-NATURAL-SEAM-QUALITY-001",
          WT / "development/records/G0-LIVE-REGION",
          WT / "development/records/G0-FIVE-JUNCTIONS",
          WT / "development/records/AB-VISUAL-RESTORE",
          WT / "research/g2_chatgpt"]:
    sys.path.insert(0, str(p))
import regions
import seam_quality as SQ
from ring_edges import count
from shared_seam_runtime import thresholds

RUN = WT / "_replay/A-1200x1200-seed43-jointfix4/actual/geometry.json"
g = json.loads(RUN.read_text(encoding='utf8'))
edges = g['edges']; style = g['style']; rules = thresholds(style)
remaining = [i['edge'] for i in g['joint_selection']['shared_seam_unresolved']]
lines = [LineString(e['points']) for e in edges]
inc = defaultdict(list)
for i, e in enumerate(edges):
    for o in e['owners']:
        inc[o].append(i)

def corners(owner):
    try:
        return count(regions.stone([lines[j] for j in inc[owner]])['face'])
    except Exception:
        return -1

LAYOUTS = {
    3: ([0.0, 0.5, 1.0],),
    4: ([0.0, 0.34, 0.66, 1.0], [0.0, 0.45, 0.55, 1.0]),
    5: ([0.0, 0.25, 0.5, 0.75, 1.0],),
    6: ([0.0, 0.2, 0.4, 0.6, 0.8, 1.0],),
    7: ([0.0, 0.12, 0.3, 0.5, 0.68, 0.85, 1.0],),
}
summary = Counter()
for target in remaining:
    e = edges[target]
    s = np.asarray(e['points'])[0]; en = np.asarray(e['points'])[-1]
    d = en - s; L = float(np.linalg.norm(d))
    nrm = np.array([-d[1], d[0]]) / L
    base = {o: corners(o) for o in e['owners']}
    best = None
    for npts, variants in LAYOUTS.items():
        for ts in variants:
            for mult in (1.05, 1.6, 2.5):
                bow = mult * rules['min_bow_ratio'] * L
                pts = np.array([s + t * d + bow * np.sin(np.pi * t) * nrm for t in ts])
                pts[0] = s; pts[-1] = en
                m = SQ.seam_metrics(pts.tolist(), rules, style)
                if not m['passed']:
                    continue
                saved = lines[target]
                lines[target] = LineString(pts.tolist())
                cs = {o: corners(o) for o in e['owners']}
                lines[target] = saved
                add = max(cs[o] - base[o] for o in e['owners'])
                cand = (add, npts, ts, mult)
                if best is None or cand < best:
                    best = cand
    if best:
        summary[f"add{best[0]}"] += 1
        print(f"edge {target:4d} base={base} best_add={best[0]} via {best[1]}pts {best[2]} x{best[3]}")
    else:
        summary['no_passing_bow'] += 1
        print(f"edge {target:4d} base={base} NO PASSING BOW")
print()
print(dict(summary))

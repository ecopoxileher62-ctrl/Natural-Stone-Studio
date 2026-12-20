"""Can the target seam be curved with only 3 points, adding 0 or 1 corner cluster?"""
import sys, json
from pathlib import Path
from collections import defaultdict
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
from shared_seam_runtime import thresholds, _owner_violations

RES = [114, 171, 410, 420, 421, 454, 457, 493, 660, 663, 666]
G = WT / "development/records/G4-CODEX/G4-15/A-square-repaired/runs/2488e63568fb4fb39bf198d7e8c1b975/1/actual/geometry.json"
g = json.loads(G.read_text(encoding='utf8'))
edges = g['edges']; style = g['style']; rules = thresholds(style)
net = tuple(g['net_mm'])
limits = dict(maximum_length_mm=net[0], maximum_width_mm=net[1])
lines = [LineString(e['points']) for e in edges]
inc = defaultdict(list)
for i, e in enumerate(edges):
    for o in e['owners']:
        inc[o].append(i)

def corners(owner):
    try:
        st = regions.stone([lines[j] for j in inc[owner]])
        return count(st['face']), st
    except Exception:
        return -1, None

min_ratio = rules['min_bow_ratio']
print("min_bow_ratio:", min_ratio)
for target in RES:
    e = edges[target]
    s = np.asarray(e['points'])[0]; en = np.asarray(e['points'])[-1]
    d = en - s; L = float(np.linalg.norm(d))
    nrm = np.array([-d[1], d[0]]) / L
    limit = max(rules['long_straight_min_mm'], rules['max_straight_run_ratio'] * L)
    out = []
    for npts in (3, 4):
        for mult in (1.02, 1.3, 2.0):
            bow = mult * min_ratio * L
            # distribute interior points; for 4 pts put the two interior close together
            if npts == 3:
                ts = [0.0, 0.5, 1.0]
            else:
                ts = [0.0, 0.45, 0.55, 1.0]
            pts = np.array([s + t * d + bow * np.sin(np.pi * t) * nrm for t in ts])
            pts[0] = s; pts[-1] = en
            m = SQ.seam_metrics(pts.tolist(), rules, style)
            saved = lines[target]
            lines[target] = LineString(pts.tolist())
            cs = []
            for o in e['owners']:
                c, _ = corners(o)
                cs.append(c)
            viol = []
            for o in e['owners']:
                viol += _owner_violations(lines, inc, o, limits, net)
            lines[target] = saved
            out.append(f"n{npts}/bow{mult}: seam={m['passed']}{'' if m['passed'] else m['failures']} corners={cs} owner_viol={viol[:2]}")
    print(f"edge {target:4d} L={L:.0f} limit={limit:.0f} | " + " | ".join(out[:3]))

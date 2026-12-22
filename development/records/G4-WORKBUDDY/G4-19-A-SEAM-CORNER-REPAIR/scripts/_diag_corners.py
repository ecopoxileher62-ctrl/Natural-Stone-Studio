"""Which seam contributes which corner cluster to an 8-edge owner stone?"""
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
from shared_seam_runtime import thresholds

G = WT / "development/records/G4-CODEX/G4-15/A-square-repaired/runs/2488e63568fb4fb39bf198d7e8c1b975/1/actual/geometry.json"
g = json.loads(G.read_text(encoding='utf8'))
edges = g['edges']; style = g['style']; rules = thresholds(style)
lines = [LineString(e['points']) for e in edges]
inc = defaultdict(list)
for i, e in enumerate(edges):
    for o in e['owners']:
        inc[o].append(i)

def corners(owner):
    try:
        st = regions.stone([lines[j] for j in inc[owner]])
        return count(st['face'])
    except Exception:
        return -1

for owner, target in [(18, 114), (28, 171), (71, 410)]:
    base = corners(owner)
    print(f"=== owner {owner} (target edge {target}) corners={base} ===")
    for j in inc[owner]:
        saved = lines[j]
        pts = np.asarray(edges[j]['points'])
        # straight it out
        lines[j] = LineString([pts[0], pts[-1]])
        c_straight = corners(owner)
        # bow it into a smooth arc (same vertex count)
        if len(pts) > 2:
            d = pts[-1] - pts[0]
            L = float(np.linalg.norm(d))
            n = np.array([-d[1], d[0]]) / L
            t = np.linspace(0, 1, len(pts))
            arc = pts[0] + np.outer(t, d) + np.outer(0.05 * L * np.sin(np.pi * t), n)
            arc[0] = pts[0]; arc[-1] = pts[-1]
            lines[j] = LineString(arc.tolist())
            c_arc = corners(owner)
        else:
            c_arc = -1
        lines[j] = saved
        tag = 'internal' if len(edges[j]['owners']) == 2 else 'BOUNDARY'
        ok = SQ.seam_metrics(edges[j]['points'], rules, style)['passed'] if tag == 'internal' else None
        print(f"  edge {j:4d} {tag:9s} verts={len(pts):3d} seam_ok={ok} "
              f"corners_if_straight={c_straight} corners_if_arc={c_arc}")

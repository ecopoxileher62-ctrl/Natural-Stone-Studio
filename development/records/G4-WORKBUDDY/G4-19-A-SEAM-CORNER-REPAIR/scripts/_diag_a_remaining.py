"""Why are the remaining unresolved A seams still unresolved after the repair?"""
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

RUN = WT / "_replay/A-1200x1200-seed43-jointfix2/actual/geometry.json"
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

def can_free(owner, target):
    """How many corners can this owner still give up?"""
    freed = 0
    for j in inc[owner]:
        if j == target or len(edges[j]['owners']) != 2:
            continue
        pts = np.asarray(edges[j]['points'])
        if len(pts) < 3:
            continue
        saved = lines[j]
        lines[j] = LineString([pts[0], pts[-1]])
        c = corners(owner)
        lines[j] = saved
        if c >= 0 and c < 8:
            freed += 1
    return freed

reasons = Counter()
for target in remaining:
    e = edges[target]
    m = SQ.seam_metrics(e['points'], rules, style)
    cs = {o: corners(o) for o in e['owners']}
    free = {o: can_free(o, target) for o in e['owners']}
    L = float(np.linalg.norm(np.asarray(e['points'])[-1] - np.asarray(e['points'])[0]))
    # minimum bow vertices to satisfy the run limit: segments must be < limit
    limit = max(rules['long_straight_min_mm'], rules['max_straight_run_ratio'] * L)
    need_segments = max(2, int(np.ceil(L / limit)))
    need_points = need_segments + 1
    print(f"edge {target:4d} fail={m['failures']} L={L:.0f} limit={limit:.0f} "
          f"need>={need_points}pts owner_corners={cs} freeable={free}")
    reasons[tuple(sorted(m['failures']))] += 1
print()
print("failure type counts:", dict(reasons))

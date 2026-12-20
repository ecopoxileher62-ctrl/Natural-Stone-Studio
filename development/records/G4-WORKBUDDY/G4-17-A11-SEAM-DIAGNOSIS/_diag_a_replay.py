"""Replay reuse_adjacent_seam_shapes for each of the 11 residual seams and count
which acceptance check rejects every candidate."""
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
from shared_seam_runtime import thresholds, _owner_is_valid
from junctions import audit
from grade_bands import evaluate_area_share

RES = [114, 171, 410, 420, 421, 454, 457, 493, 660, 663, 666]
G = WT / "development/records/G4-CODEX/G4-15/A-square-repaired/runs/2488e63568fb4fb39bf198d7e8c1b975/1/actual/geometry.json"
g = json.loads(G.read_text(encoding='utf8'))
edges = g['edges']; style = g['style']; net = tuple(g['net_mm'])
rules = thresholds(style)
limits = dict(maximum_length_mm=net[0], maximum_width_mm=net[1])
unit = (120e6 / g['stones'])**.5
unres = {e['edge'] for e in g['joint_selection']['shared_seam_unresolved']}

lines = [LineString(e['points']) for e in edges]
inc = defaultdict(list)
for i, e in enumerate(edges):
    for o in e['owners']:
        inc[o].append(i)

def grade_area(owner):
    st = regions.stone([lines[j] for j in inc[owner]])
    return str(st['grade']), st['face'].area

stone_areas = {o: grade_area(o) for o in inc}
totals = Counter()
for grade, area in stone_areas.values():
    totals[grade] += area
total_area = sum(totals.values())
def passes(shares):
    return evaluate_area_share({k: v/total_area for k, v in shares.items()})['passed']
preserve_area_pass = passes(totals)

originals = {}; midpoints = {}
for i, e in enumerate(edges):
    if i in unres or len(e['owners']) != 2:
        continue
    pts = np.asarray(e['points'])
    start, end = pts[[0, -1]]
    delta = end - start; length = np.linalg.norm(delta)
    if length:
        axis = delta/length; normal = np.array([-axis[1], axis[0]])
        originals[i] = (length, ((pts-start) @ np.array([axis, normal]).T)/length)
        midpoints[i] = (start+end)/2

from scipy.spatial import cKDTree
donor_ids = list(midpoints)
tree = cKDTree([midpoints[i] for i in donor_ids]) if donor_ids else None

for i in RES:
    counter = Counter()
    edge = edges[i]
    start, end = np.asarray(edge['points'])[[0, -1]]
    delta = end - start; length = np.linalg.norm(delta)
    normal = np.array([-delta[1], delta[0]])
    neighbours = {j for o in edge['owners'] for j in inc[o] if j in originals}
    ordered = sorted(neighbours, key=lambda j: (abs(np.log(originals[j][0]/length)), j))
    if tree is not None:
        near = tree.query_ball_point((start+end)/2, 2*unit)
        extra = sorted((donor_ids[k] for k in near if donor_ids[k] not in neighbours),
                       key=lambda j: (abs(np.log(originals[j][0]/length)), j))
        ordered.extend(extra[:6])
    accepted = False
    for j in ordered:
        template = originals[j][1]
        reverse = 1. - template[::-1, 0]
        variants = ((template[:,0], template[:,1]), (template[:,0], -template[:,1]),
                    (reverse, template[::-1,1]), (reverse, -template[::-1,1]))
        for parallel, transverse in variants:
            candidate = start + np.outer(parallel, delta) + np.outer(transverse, normal)
            candidate[[0,-1]] = start, end
            m = SQ.seam_metrics(candidate, rules, style)
            if not m['passed']:
                counter['seam_metrics:'+','.join(m['failures'])[:40]] += 1
                continue
            lines[i] = LineString(candidate)
            if not all(_owner_is_valid(lines, inc, o, limits, net) for o in edge['owners']):
                counter['owner_invalid'] += 1; lines[i] = LineString(edge['points']); continue
            if not audit(lines, unit)['ok']:
                counter['audit_fail'] += 1; lines[i] = LineString(edge['points']); continue
            modified = {o: grade_area(o) for o in edge['owners']}
            nt = totals.copy()
            for o,(gr,ar) in modified.items():
                og,oa = stone_areas[o]; nt[og]-=oa; nt[gr]+=ar
            if preserve_area_pass and not passes(nt):
                counter['area_share_fail'] += 1; lines[i] = LineString(edge['points']); continue
            counter['ACCEPTED'] += 1; accepted = True; break
        if accepted: break
    lines[i] = LineString(edge['points'])
    top = counter.most_common(3)
    print(f"edge={i:4d} accepted={accepted} top={top}")

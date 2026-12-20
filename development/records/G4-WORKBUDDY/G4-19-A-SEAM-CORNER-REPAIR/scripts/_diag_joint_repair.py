"""Joint repair: free one corner cluster on the owner, then curve the target seam.

Strategy per residual seam T:
  1. pick a partner seam S on one owner (internal, currently failing or curveable)
  2. straighten S  -> owner corner count drops by one (S stays a deviation)
  3. curve T with a sparse bow -> owner corner count returns to <= 8
  4. accept only if T passes the seam gate, both owners stay valid stones,
     the partner's other owner stays valid, and the junction audit is ok.
"""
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
from junctions import audit
from shared_seam_runtime import thresholds, _owner_violations

RES = [114, 171, 410, 420, 421, 454, 457, 493, 660, 663, 666]
G = WT / "development/records/G4-CODEX/G4-15/A-square-repaired/runs/2488e63568fb4fb39bf198d7e8c1b975/1/actual/geometry.json"
g = json.loads(G.read_text(encoding='utf8'))
edges = g['edges']; style = g['style']; rules = thresholds(style)
net = tuple(g['net_mm']); limits = dict(maximum_length_mm=net[0], maximum_width_mm=net[1])
unit = (120e6 / g['stones']) ** .5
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

def valid(owner):
    return not _owner_violations(lines, inc, owner, limits, net)

def bow_candidates(target):
    """Sparse bows for the target seam, ordered by fewest added corner clusters."""
    e = edges[target]
    s = np.asarray(e['points'])[0]; en = np.asarray(e['points'])[-1]
    d = en - s; L = float(np.linalg.norm(d))
    nrm = np.array([-d[1], d[0]]) / L
    ratio = rules['min_bow_ratio']
    out = []
    for npts, ts in ((3, [0.0, 0.5, 1.0]), (4, [0.0, 0.45, 0.55, 1.0]),
                     (5, [0.0, 0.25, 0.5, 0.75, 1.0])):
        for mult in (1.05, 1.5, 2.5, 4.0):
            bow = mult * ratio * L
            pts = np.array([s + t * d + bow * np.sin(np.pi * t) * nrm for t in ts])
            pts[0] = s; pts[-1] = en
            out.append((npts, mult, pts))
    return out

results = {}
for target in RES:
    e = edges[target]
    base = {o: corners(o) for o in e['owners']}
    partner = None
    # look for a partner seam on either owner that frees a corner cluster
    for owner in e['owners']:
        for j in inc[owner]:
            if j == target or len(edges[j]['owners']) != 2:
                continue
            saved = lines[j]
            pts = np.asarray(edges[j]['points'])
            if len(pts) < 3:
                continue
            lines[j] = LineString([pts[0], pts[-1]])
            c_after = corners(owner)
            # other owner of the partner must stay valid
            other = [o for o in edges[j]['owners'] if o != owner][0]
            ok_other = valid(other)
            c_other = corners(other)
            lines[j] = saved
            if c_after < base[owner] and ok_other and c_other <= 8:
                partner = (owner, j, c_after)
                break
        if partner:
            break
    if not partner:
        results[target] = "no partner frees a corner cluster"
        print(f"edge {target:4d} NO PARTNER (owners corners {base})")
        continue
    owner, j, c_after = partner
    # free the cluster, then try to curve the target
    pts_j = np.asarray(edges[j]['points'])
    saved_j = lines[j]
    lines[j] = LineString([pts_j[0], pts_j[-1]])
    accepted = None
    for npts, mult, cand in bow_candidates(target):
        saved_t = lines[target]
        lines[target] = LineString(cand.tolist())
        m = SQ.seam_metrics(cand.tolist(), rules, style)
        if m['passed'] and all(valid(o) for o in e['owners']) and audit(lines, unit)['ok']:
            accepted = (npts, mult, m)
            break
        lines[target] = saved_t
    lines[j] = saved_j
    if accepted:
        results[target] = f"OK via partner edge {j} on owner {owner} (bow {accepted[0]}pts x{accepted[1]})"
    else:
        results[target] = "partner found but no bow passed"
    print(f"edge {target:4d} corners {base} partner={j} -> {results[target]}")

print()
print("SUMMARY:", sum(1 for v in results.values() if v.startswith('OK')), "of", len(RES))
for k, v in results.items():
    print(f"  {k}: {v}")

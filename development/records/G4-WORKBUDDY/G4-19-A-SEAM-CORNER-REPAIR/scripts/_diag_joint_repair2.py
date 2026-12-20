"""Full joint repair search for the 11 residual A seams.

For a target seam T with owners O1,O2:
  - free a corner cluster on each owner that needs it, by reshaping one of that
    owner's other internal seams (straightened, or a thin bow that may even pass)
  - then curve T with a sparse bow whose interior point spacing keeps the added
    corner clusters minimal
  - accept only when T passes the seam gate, every touched owner stays a valid
    stone, the junction audit is ok, and no other seam's pass/fail state worsens.
"""
import sys, json, itertools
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
        return count(regions.stone([lines[j] for j in inc[owner]])['face'])
    except Exception:
        return -1

def valid(owner):
    return not _owner_violations(lines, inc, owner, limits, net)

def partner_options(owner):
    """(seam index, new points) options that free a corner cluster on `owner`."""
    out = []
    for j in inc[owner]:
        if len(edges[j]['owners']) != 2:
            continue
        pts = np.asarray(edges[j]['points'])
        if len(pts) < 3:
            continue
        other = [o for o in edges[j]['owners'] if o != owner][0]
        cands = {'straight': np.array([pts[0], pts[-1]])}
        # thin bow: same endpoints, one interior point, small offset
        d = pts[-1] - pts[0]; L = float(np.linalg.norm(d))
        if L > 1e-6:
            nrm = np.array([-d[1], d[0]]) / L
            bow = max(rules['min_bow_ratio'] * L * 1.05, 1.0)
            mid = (pts[0] + pts[-1]) / 2 + bow * nrm
            cands['thin_bow'] = np.array([pts[0], mid, pts[-1]])
        for kind, newpts in cands.items():
            saved = lines[j]
            lines[j] = LineString(newpts.tolist())
            c = corners(owner)
            ok_other = valid(other)
            lines[j] = saved
            if c < 8 and ok_other:
                out.append((j, kind, newpts))
    return out

def bow_candidates(target):
    e = edges[target]
    s = np.asarray(e['points'])[0]; en = np.asarray(e['points'])[-1]
    d = en - s; L = float(np.linalg.norm(d))
    nrm = np.array([-d[1], d[0]]) / L
    ratio = rules['min_bow_ratio']
    sets = {
        3: ([0.0, 0.5, 1.0],),
        4: ([0.0, 0.34, 0.66, 1.0], [0.0, 0.45, 0.55, 1.0]),
        5: ([0.0, 0.25, 0.5, 0.75, 1.0],),
        6: ([0.0, 0.2, 0.4, 0.6, 0.8, 1.0], [0.0, 0.3, 0.5, 0.5, 0.7, 1.0]),
    }
    out = []
    for npts, variants in sets.items():
        for ts in variants:
            for mult in (1.05, 1.6, 2.5):
                bow = mult * ratio * L
                pts = np.array([s + t * d + bow * np.sin(np.pi * t) * nrm for t in ts])
                pts[0] = s; pts[-1] = en
                out.append((npts, ts, mult, pts))
    return out

fixed = {}
for target in RES:
    e = edges[target]
    owners = list(e['owners'])
    # only seams not already handled
    if target in fixed:
        continue
    base_state = {}
    for i, ed in enumerate(edges):
        if len(ed['owners']) == 2:
            base_state[i] = SQ.seam_metrics(ed['points'], rules, style)['passed']
    applied = []
    # choose partners for each owner that needs one
    opts = {o: partner_options(o) for o in owners}
    best = None
    for combo in itertools.product(*[opts[o] for o in owners]):
        used = {c[0] for c in combo}
        if len(used) != len(combo):
            continue
        # apply partner reshapes
        saved = {j: lines[j] for j in used}
        for j, kind, pts in combo:
            lines[j] = LineString(pts.tolist())
        # try target bows
        ok = None
        for npts, ts, mult, cand in bow_candidates(target):
            lines[target] = LineString(cand.tolist())
            m = SQ.seam_metrics(cand.tolist(), rules, style)
            if not m['passed']:
                continue
            if not all(valid(o) for o in owners):
                continue
            if not audit(lines, unit)['ok']:
                continue
            # no other seam may become a new deviation
            worse = []
            for i, ed in enumerate(edges):
                if len(ed['owners']) != 2 or i in used or i == target:
                    continue
                now = SQ.seam_metrics(ed['points'], rules, style)['passed']
                if base_state[i] and not now:
                    worse.append(i)
            if worse:
                continue
            ok = (npts, ts, mult, combo)
            break
        for j, s in saved.items():
            lines[j] = s
        lines[target] = LineString(e['points'])
        if ok:
            best = ok
            break
    if best:
        npts, ts, mult, combo = best
        fixed[target] = dict(bow_pts=npts, bow_ts=ts, bow_mult=mult,
                             partners=[(c[0], c[1]) for c in combo])
        print(f"edge {target:4d} FIXED bow={npts}pts ts={ts} x{mult} partners={[(c[0],c[1]) for c in combo]}")
    else:
        print(f"edge {target:4d} NOT FIXED (partner options: "
              f"{ {o: len(opts[o]) for o in owners} })")

print()
print("SUMMARY fixed:", len(fixed), "of", len(RES), "->", sorted(fixed))
json.dump(fixed, open(WT / "_a_joint_fix_plan.json", "w", encoding="utf8"), indent=2)

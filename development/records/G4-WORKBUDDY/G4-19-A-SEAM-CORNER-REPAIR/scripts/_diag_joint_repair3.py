"""Sequential joint repair for the residual A seams: apply fixes one at a time.

Preference order for a partner seam: one that is already a deviation (so
straightening it does not add one), then one that can become a passing seam.
Every change is validated against the real gates before it is kept.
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
from grade_bands import evaluate_area_share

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

def passes(i):
    return SQ.seam_metrics(edges[i]['points'], rules, style)['passed']

def grade_areas():
    tot = defaultdict(float)
    for o in inc:
        try:
            st = regions.stone([lines[j] for j in inc[o]])
            tot[str(st['grade'])] += st['face'].area
        except Exception:
            return None
    s = sum(tot.values())
    return {k: v / s for k, v in tot.items()}

def partner_options(owner, target):
    out = []
    for j in inc[owner]:
        if j == target or len(edges[j]['owners']) != 2:
            continue
        pts = np.asarray(edges[j]['points'])
        if len(pts) < 3:
            continue
        other = [o for o in edges[j]['owners'] if o != owner][0]
        d = pts[-1] - pts[0]; L = float(np.linalg.norm(d))
        cands = {'straight': np.array([pts[0], pts[-1]])}
        if L > 1e-6:
            nrm = np.array([-d[1], d[0]]) / L
            bow = max(rules['min_bow_ratio'] * L * 1.05, 1.0)
            cands['thin_bow'] = np.array([pts[0], (pts[0] + pts[-1]) / 2 + bow * nrm, pts[-1]])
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
    sets = {3: ([0.0, 0.5, 1.0],), 4: ([0.0, 0.34, 0.66, 1.0], [0.0, 0.45, 0.55, 1.0]),
            5: ([0.0, 0.25, 0.5, 0.75, 1.0],),
            6: ([0.0, 0.2, 0.4, 0.6, 0.8, 1.0], [0.0, 0.3, 0.5, 0.5, 0.7, 1.0])}
    out = []
    for npts, variants in sets.items():
        for ts in variants:
            for mult in (1.05, 1.6, 2.5):
                bow = mult * ratio * L
                pts = np.array([s + t * d + bow * np.sin(np.pi * t) * nrm for t in ts])
                pts[0] = s; pts[-1] = en
                out.append((npts, ts, mult, pts))
    return out

dev_before = sum(1 for i, e in enumerate(edges) if len(e['owners']) == 2 and not passes(i))
print("deviations before:", dev_before)
base_grade = grade_areas()
fixed = []
for target in RES:
    e = edges[target]
    owners = list(e['owners'])
    base_state = {i: passes(i) for i, e2 in enumerate(edges) if len(e2['owners']) == 2}
    opts = {o: partner_options(o, target) for o in owners}
    # prefer partners that are already deviations
    def pref(o):
        return sorted(opts[o], key=lambda c: (base_state[c[0]], c[0]))
    opts = {o: pref(o) for o in owners}
    best = None
    for combo in itertools.product(*[opts[o][:6] for o in owners]):
        used = {c[0] for c in combo}
        if len(used) != len(combo):
            continue
        saved = {j: lines[j] for j in used}
        for j, kind, pts in combo:
            lines[j] = LineString(pts.tolist())
        for npts, ts, mult, cand in bow_candidates(target):
            lines[target] = LineString(cand.tolist())
            m = SQ.seam_metrics(cand.tolist(), rules, style)
            if not m['passed']:
                continue
            if not all(valid(o) for o in owners):
                continue
            if not audit(lines, unit)['ok']:
                continue
            worse = [i for i, s in base_state.items()
                     if s and not passes(i) and i not in used and i != target]
            if worse:
                continue
            ga = grade_areas()
            if ga is None or not evaluate_area_share(ga, style)['passed']:
                continue
            best = (npts, ts, mult, combo)
            break
        for j, s in saved.items():
            lines[j] = s
        lines[target] = LineString(e['points'])
        if best:
            break
    if best:
        npts, ts, mult, combo = best
        for j, kind, pts in combo:
            edges[j] = dict(edges[j], points=pts.tolist())
            lines[j] = LineString(pts.tolist())
        cand_pts = None
        for n2, ts2, m2, c2 in bow_candidates(target):
            if n2 == npts and ts2 == ts and m2 == mult:
                cand_pts = c2
                break
        edges[target] = dict(edges[target], points=cand_pts.tolist())
        lines[target] = LineString(cand_pts.tolist())
        fixed.append(dict(edge=target, bow_pts=npts, bow_ts=ts, bow_mult=mult,
                          partners=[[c[0], c[1]] for c in combo]))
        print(f"edge {target:4d} FIXED partners={[(c[0],c[1]) for c in combo]}")
    else:
        print(f"edge {target:4d} NOT FIXED")

dev_after = sum(1 for i, e in enumerate(edges) if len(e['owners']) == 2 and not passes(i))
ga = grade_areas()
print()
print("deviations after:", dev_after, "(before", dev_before, ")")
print("grade after:", ga, "passed:", evaluate_area_share(ga, style)['passed'])
print("audit ok:", audit(lines, unit)['ok'])
json.dump(fixed, open(WT / "_a_joint_fix_plan.json", "w", encoding="utf8"), indent=2)
print("plan written")

"""Design v2 merge: fix every internal narrow/low-edge stone, choosing best neighbor."""
import sys, json
from pathlib import Path
from collections import defaultdict

WT = Path(r"D:/02Working software/CHATGPT/碎拼开发工作/_g4_work")
for p in [WT / "development/records/AB-VISUAL-RESTORE",
          WT / "development/records/G0-LIVE-REGION",
          WT / "research/g2_chatgpt"]:
    sys.path.insert(0, str(p))
import numpy as np
import narrow_stone_repair as N

jf = WT / "_replay/B-900x600-seed43-baseline/actual/joint-first.json"
d = json.loads(jf.read_text())
edges = d["edges"]
net = (900.0, 600.0)
MIN = 200.0


def measure(owner, el):
    idx = [i for i, e in enumerate(el) if owner in e["owners"]]
    return N._measure(idx, el, net)


def is_violation(m):
    if not m:
        return False
    return m["hard"] or m["width"] < MIN or not m["fits"]


def owner_edges(el):
    own = defaultdict(list)
    for i, e in enumerate(el):
        for o in e["owners"]:
            own[o].append(i)
    return own


working = list(edges)
merges = []
for _ in range(40):
    own = owner_edges(working)
    # find worst violation
    targets = []
    for o in own:
        m = measure(o, working)
        if is_violation(m):
            targets.append((m["width"], o, m))
    if not targets:
        break
    targets.sort()
    width, target, m = targets[0]
    # enumerate neighbors, pick merge with best resulting width that passes
    best = None
    for other in sorted(own):
        if other == target:
            continue
        shared = [j for j in own[target] if set(working[j]["owners"]) == {target, other}]
        if not shared:
            continue
        cand = N._merged_edges(working, own[target], set(shared), target, other)
        mm = measure(other, cand)
        if N._passes(mm):
            score = (mm["width"], -mm["aspect"], -mm["edges"])
            if best is None or score > best[0]:
                best = (score, other, cand, mm)
    if best is None:
        print(f"  NO MERGE for id={target} width={width:.1f} edges={m['edges']} aspect={m['aspect']:.2f}")
        # mark and continue to see if others can be fixed
        working = [dict(e, owners=[o for o in e["owners"] if o != target + 100000])
                   for e in working]  # no-op placeholder
        break
    _, other, cand, mm = best
    working = cand
    merges.append((target, other, mm["width"], mm["edges"], mm["aspect"]))

own = owner_edges(working)
remaining = []
for o in own:
    m = measure(o, working)
    if is_violation(m):
        remaining.append((o, m["width"], m["edges"], m["aspect"]))

print(f"merges applied: {len(merges)}")
for t, o, w, e, a in merges:
    print(f"  merged {t} -> {o}: width={w:.0f} edges={e} aspect={a:.2f}")
print(f"remaining violations: {len(remaining)}")
for o, w, e, a in remaining:
    print(f"  id={o} width={w:.1f} edges={e} aspect={a:.2f}")
print(f"stone count: {len(own)} (was {len(owner_edges(edges))})")
from grade_bands import evaluate_area_share
areas = {}
for o in own:
    m = measure(o, working)
    # grade by area thresholds from scale plan (normalized) - approximate using measure grade
    g = m["grade"]
    areas[g] = areas.get(g, 0) + m["area"]
tot = sum(areas.values())
print("grade areas:", {k: round(v/tot, 4) for k, v in areas.items()})

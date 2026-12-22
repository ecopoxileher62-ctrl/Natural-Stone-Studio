"""Feasibility: can each internal narrow stone be merged into a neighbour and pass the whole gate?"""
import json, sys
from pathlib import Path
from collections import defaultdict

ROOT = Path(r"D:/02Working software/CHATGPT/碎拼开发工作/_g4_work")
AB = ROOT / "development/records/AB-VISUAL-RESTORE"
LIVE = ROOT / "development/records/G0-LIVE-REGION"
sys.path.insert(0, str(AB))
sys.path.insert(0, str(LIVE))
sys.path.insert(0, str(ROOT / "research/g2_chatgpt"))

import narrow_stone_repair as N

JF = ROOT / "development/records/G4-CODEX/G4-15/matrix-extra/B-900x600/runs/1484a878f9e74989b004fa6cc6091ba8/1/actual/joint-first.json"
d = json.loads(JF.read_text(encoding="utf8"))
edges = d["edges"]
net = (900.0, 600.0)
report = d["report"]
viol_ids = [v["id"] for v in report["violations"]]

own = defaultdict(list)
for idx, e in enumerate(edges):
    for o in e["owners"]:
        own[o].append(idx)

def measure_for(owner, edge_list):
    idx = [i for i, e in enumerate(edge_list) if owner in e["owners"]]
    return N._measure(idx, edge_list, net)

# Baseline: measure all violators
print("=== BASELINE violators ===")
for i in viol_ids:
    m = measure_for(i, edges)
    print(f"id={i:4d} width={m['width']:.2f} edges={m['edges']} graded={m['graded']} "
          f"aspect={m['aspect']:.3f} hard={m['hard']} fits={m['fits']} area={m['area']:.0f}")

print()
print("=== MERGE FEASIBILITY ===")
feasible = 0
for i in viol_ids:
    options = []
    for other in sorted(own):
        if other == i:
            continue
        shared = [j for j in own[i] if set(edges[j]["owners"]) == {i, other}]
        if not shared:
            continue
        candidate = N._merged_edges(edges, own[i], set(shared), i, other)
        # measure merged stone (owner 'other' now owns union)
        m = measure_for(other, candidate)
        ok = N._passes(m)
        options.append((other, m, ok))
    passing = [(o, m) for o, m, ok in options if ok]
    if passing:
        feasible += 1
    best = sorted(passing, key=lambda t: -t[1]["width"])[:3]
    summ = ", ".join(f"n={o}:w={m['width']:.0f},a={m['aspect']:.2f},e={m['edges']}/{m['graded']}" for o, m in best)
    print(f"id={i:4d} neighbors={len(options)} passing={len(passing)} | {summ}")

print()
print(f"FEASIBLE {feasible}/{len(viol_ids)} violators can be merged into a neighbour passing the gate")

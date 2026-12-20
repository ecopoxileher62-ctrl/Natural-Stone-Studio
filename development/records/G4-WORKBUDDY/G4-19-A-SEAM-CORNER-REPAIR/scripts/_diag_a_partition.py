"""A 1200x1200 seed 43: partition-stage edge counts for the 11 residual seams' owners."""
import sys, os, json, time
from pathlib import Path
from collections import defaultdict
import numpy as np

WT = Path(r"D:/02Working software/CHATGPT/碎拼开发工作/_g4_work")
for p in [WT / "research/g2_chatgpt",
          WT / "development/records/G0-LIVE-REGION",
          WT / "development/records/G0-FIVE-JUNCTIONS",
          WT / "development/records/AB-VISUAL-RESTORE"]:
    sys.path.insert(0, str(p))

RES = [114, 171, 410, 420, 421, 454, 457, 493, 660, 663, 666]
A_RUN = WT / "development/records/G4-CODEX/G4-15/A-square-repaired/runs/2488e63568fb4fb39bf198d7e8c1b975/1"
src = A_RUN / "source.dxf"
req = json.loads((A_RUN / "request.json").read_text())
print("request:", req)

import ezdxf
from shapely.geometry import Polygon
from curve_trial import collect, outline, translate
import reference_partition as RP

doc = ezdxf.readfile(src)
curves = collect(doc.modelspace())
original, segments = outline(curves)
origin = np.array(original.bounds[:2])
domain = translate(original, *-origin)
w, h = domain.bounds[2:]
profile = json.loads((WT / "development/records/G0-FIVE-JUNCTIONS/profiles.json").read_text())["A"]
n = 292
unit = np.sqrt(domain.area / n)
print("domain area", domain.area, "n", n, "unit", unit, "preferred would be",
      7 if unit > 4 * 140 else 8)

t0 = time.perf_counter()
pts, adj, areas, unit2, route = RP.partition(domain, n, 43, profile, time.monotonic() + 300, None)
print("partition route", route, "unit", unit2, "in", round(time.perf_counter() - t0, 1), "s")

from field_balance import rings
from ring_edges import count
paths = rings(adj, n)
sides = [len(paths[i]) for i in range(n)]
import collections
print("ring side counts:", collections.Counter(sides))
print("stones with 8 sides:", sum(1 for s in sides if s >= 8))
print("stones with 7 sides:", sum(1 for s in sides if s == 7))

# which stones are the owners of the residual seams? Owners come from adj; map by adjacency
inc = defaultdict(list)
for (a, b), owners in adj.items():
    for o in owners:
        inc[o].append((a, b))
print("owner ring side counts for residual seam owners (need edge map):")
# Build edge index by node pair to map adj key order to the geometry.json edge index
geo = json.loads((A_RUN / "actual/geometry.json").read_text())
key_to_idx = {tuple(e['nodes']): i for i, e in enumerate(geo['edges'])}
for target in RES[:6]:
    e = geo['edges'][target]
    key = tuple(e['nodes'])
    if key not in adj:
        # try reversed
        key = tuple(reversed(e['nodes']))
    if key not in adj:
        print(f"  edge {target}: node pair not in partition adjacency (joint stage changed it)")
        continue
    owners = adj[key]
    for o in owners:
        print(f"  edge {target} owner {o}: ring sides={len(paths[o])}")

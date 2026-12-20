"""Analyze the B 900x600 narrow stones: neighbour widths and areas."""
import json, sys
from pathlib import Path
from collections import defaultdict

ROOT = Path(r"D:/02Working software/CHATGPT/碎拼开发工作/_g4_work")
sys.path.insert(0, str(ROOT / "development/records/G0-LIVE-REGION"))
sys.path.insert(0, str(ROOT / "research/g2_chatgpt"))
from shapely.geometry import LineString
import regions

JF = ROOT / "development/records/G4-CODEX/G4-15/matrix-extra/B-900x600/runs/1484a878f9e74989b004fa6cc6091ba8/1/actual/joint-first.json"
d = json.loads(JF.read_text(encoding="utf8"))
edges = d["edges"]
net = (900.0, 600.0)

own = defaultdict(list)
nbr = defaultdict(set)
for idx, e in enumerate(edges):
    o = e["owners"]
    for x in o:
        own[x].append(idx)
    if len(o) == 2:
        nbr[o[0]].add(o[1]); nbr[o[1]].add(o[0])

cache = {}
def measure(i):
    if i in cache: return cache[i]
    lines = [LineString(edges[j]["points"]) for j in own[i]]
    try:
        s = regions.stone(lines)
        m = dict(width=s["measure"].effective_width_mm, area=s["face"].area,
                 aspect=s["measure"].aspect_ratio)
    except Exception:
        m = dict(width=0, area=0, aspect=0)
    cache[i] = m
    return m

viol_ids = [v["id"] for v in d["report"]["violations"]]
for i in viol_ids:
    me = measure(i)
    ns = sorted(nbr[i])
    nw = [(j, round(measure(j)["width"],1), round(measure(j)["area"])) for j in ns]
    print(f"id={i:4d} width={me['width']:.1f} area={me['area']:.0f} nbrs={nw}")

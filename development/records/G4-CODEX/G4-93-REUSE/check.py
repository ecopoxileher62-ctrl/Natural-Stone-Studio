from pathlib import Path
import time,sys,json
import numpy as np
from shapely.geometry import LineString
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parents[1]/"G0-FIVE-JUNCTIONS"))
from junctions import audit
from joint_audit_cache import make_audit
line,fast=make_audit()
samples=root.parent/"G4-92-JOINT"/"final"/"1"
edges=json.loads((samples/"actual/joint-first.json").read_bytes())["edges"]
points=[e["points"] for e in edges]
unit=(74087393.99789204/248)**.5
def compare(batch):
    start=time.perf_counter()
    expected=[audit([LineString(p) for p in group],unit) for group in batch]
    mid=time.perf_counter()
    got=[fast([line(p) for p in group],unit) for group in batch]
    end=time.perf_counter()
    assert got==expected
    print(len(batch), "original",mid-start,"cached",end-mid,"identical")
batch=[points]
for i in range(0,len(points),max(1,len(points)//12)):
    group=points.copy()
    group[i]=[list(p) for p in points[i]]
    group[i][0][0]+=2.5
    batch.append(group)
compare(batch+[points])
compare([[[[0,0],[1,1]],[[0,1],[1,0]]],[[[0,0],[1,1]],[[0,0],[1,1]]],[[[0,0],[0,0]]],[[[0,0],p] for p in [[1,1],[1,-1],[-1,1],[-1,-1]]]])

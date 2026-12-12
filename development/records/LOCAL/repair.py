import json
import time
from pathlib import Path
from itertools import combinations
from shapely import from_wkb
from shapely.ops import unary_union
from shapely.geometry import box
from natural_stone_studio.core.semantic_geometry import semantic_edge_count
from natural_stone_studio.core.global_graph_generator import _stock_dimensions
from natural_stone_studio.core.topology import build_shared_seam_topology, validate_closed_regions
root=Path(__file__).resolve().parents[3]
out=Path(__file__).parent
raw=json.loads((root/'development/records/MEASURE/shared-geometry.json').read_text())
stones={k:from_wkb(bytes.fromhex(v)) for k,v in raw['stones'].items()}
boundary=box(0,0,3000,2000)
def issues(stones):
    rows={}
    for sid,p in stones.items():
        long,short=_stock_dimensions(p)
        width=p.area/max(long,1e-9)
        rows[sid]=dict(edges=semantic_edge_count(p),width=width,aspect=long/max(width,1e-9),bounds=p.bounds)
    return rows

def failures(stones):
    rows=issues(stones)
    return tuple(sum(test(r) for r in rows.values()) for test in (lambda r:r['edges']<5,lambda r:r['width']<200,lambda r:r['aspect']>2.6))
start=time.monotonic();base=failures(stones);attempts=[];best=None
for a,b in combinations(sorted(stones),2):
    if time.monotonic()-start>30: break
    p,q=stones[a],stones[b]
    if p.boundary.intersection(q.boundary).length<1e-6: continue
    merged=p.union(q)
    if merged.geom_type!='Polygon' or not merged.is_valid: continue
    trial={k:v for k,v in stones.items() if k not in (a,b)};trial[a]=merged
    score=failures(trial)
    attempts.append(dict(pair=[a,b],score=score))
    if all(x<=y for x,y in zip(score,base)) and score!=base:
        if best is None or score<best[0]: best=(score,a,b,trial)
result=dict(baseline=base,attempts=attempts,before=issues(stones),elapsed=time.monotonic()-start)
if best:
    score,a,b,trial=best
    union=unary_union(list(trial.values()))
    result.update(selected=[a,b],after=issues(trial),score=score,missing=boundary.difference(union).area,outside=union.difference(boundary).area,overlap=sum(p.area for p in trial.values())-union.area)
    (out/'geometry.json').write_text(json.dumps({k:p.wkb_hex for k,p in trial.items()}))
(out/'result.json').write_text(json.dumps(result,indent=2))
print(json.dumps({k:v for k,v in result.items() if k not in ('before','after','attempts')}))

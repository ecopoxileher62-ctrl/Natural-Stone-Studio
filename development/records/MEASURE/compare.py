import functools
import hashlib
import json
import sys
import time
from pathlib import Path
from shapely.geometry import box
from natural_stone_studio.core.reference_learning import analyze_reference_image
from natural_stone_studio.core import global_graph_generator as generator
from natural_stone_studio.core.global_graph_generator import GlobalGraphConfig
from natural_stone_studio.reference_paving import generate_reference_candidate
root=Path(__file__).resolve().parents[3]
mode=sys.argv[1]
if mode=='shared':
    from shared_measure import apply
    apply(generator)
original=generator._shape_score
calls=0
misses=0
cache={}
def measured(poly,*args,**kwargs):
    global calls,misses
    calls+=1
    key=(poly.wkb,repr(args),repr(sorted(kwargs.items())))
    if mode=='cache' and key in cache:
        return cache[key]
    misses+=1
    value=original(poly,*args,**kwargs)
    if mode=='cache' and len(cache)<20000:
        cache[key]=value
    return value
generator._shape_score=measured
profile=analyze_reference_image(root/'references/originals/A/REF-A-original.webp',style_id='A').profile
start=time.monotonic()
try:
    result=generate_reference_candidate(box(0,0,3000,2000),profile,config=GlobalGraphConfig(random_seed=1022))
    generated,shaped,topology,validated=result
    from dataclasses import asdict
    payload=dict(stones={k:g.wkb_hex for k,g in shaped.stones.items()},topology=asdict(topology),report=asdict(validated))
    (Path(__file__).parent/(mode+'-geometry.json')).write_text(json.dumps(payload,default=lambda x: x.wkb_hex if hasattr(x,'wkb_hex') else str(x)))
    digest=hashlib.sha256(b''.join(p.wkb for _,p in sorted(shaped.stones.items()))).hexdigest()
    data=dict(mode=mode,elapsed=time.monotonic()-start,calls=calls,misses=misses,digest=digest,accepted=validated.accepted)
except Exception as exc:
    data=dict(mode=mode,elapsed=time.monotonic()-start,calls=calls,misses=misses,error=repr(exc))
print(json.dumps(data))

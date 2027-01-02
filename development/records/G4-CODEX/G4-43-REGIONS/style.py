from pathlib import Path
from nss_app.services import planar as p
import json,hashlib
root=Path(__file__).resolve().parent
raw=(root.parents[3]/'application/fixtures/two_small_regions.dxf').read_bytes()
source,digest=p.references()['A']
images={digest:source.read_bytes()}
results=[]
for name,options in [('balance',{}),('close',dict(fidelity='close')),('free',dict(fidelity='free')),('custom',dict(custom_sha=digest))]:
    config=dict(style='A',size=[1200,1200],layout='reference',**options)
    region=p.generate(raw,{'all':config},root/name,43,print,region_id=1,images=images)[0]
    value=hashlib.sha256(json.dumps(region['seams']).encode()).hexdigest()
    print(name,value,len(region['faces']),len(region['deviations']),region['grade_distribution']['passed'],flush=True)
    results.append(value)
assert len(set(results))==4

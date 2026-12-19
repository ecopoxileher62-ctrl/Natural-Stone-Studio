import curve_trial as t, five, numpy as np, json
from shapely.geometry import box, Polygon
from reference_partition import partition,optimize
from stock_scale import plan_scale,audit_scale
from pathlib import Path
for k in 'ABCDE':
 profile=json.loads((t.LOCKED/'profiles.json').read_bytes())[k]
 dom=box(0,0,12000,10000)
 plan=plan_scale(k,profile['sha256'],dom.area,(1800,1200))
 n=plan['piece_count']
 pts,adj,tar,u,r=partition(dom,n,43,profile,9e9,None)
 paths=five.rings(adj,n);print("degrees",min(map(len,paths)),max(map(len,paths)),[i for i,p in enumerate(paths) if len(p)<4])
 new=optimize(pts,adj,12000,10000,n,u,tar/u**2,t.ALIGNED,(1800,1200),dom,style=k)
 a=audit_scale(plan,[dict(number=i,ring=list(Polygon(new[path]).exterior.coords)) for i,path in enumerate(paths)])
 print(k,n,round(a['remaining_mm'],1),np.round(a['envelope_mm'],1),round(a['actual_peak_ratio'],2),a['largest'],tar.argmax(),flush=True)


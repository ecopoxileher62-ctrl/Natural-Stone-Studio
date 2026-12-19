from pathlib import Path
import curve_trial, five, numpy as np, json
from shapely.geometry import Polygon,box
from reference_partition import partition
import field_generator as field, field_balance
from g0_execution_plan import _load_style_cases
from planar_speed import optimize
def check(pts,adj):
 paths=five.rings(adj,n)
 print(sum(not Polygon(pts[path]).is_valid for path in paths),end=' ',flush=True)
orig=field.adjust
def wrapped(pts,adj,*args):
 global ref
 ref=pts.copy()
 check(pts,adj)
 pts=orig(pts,adj,*args)
 check(pts,adj)
 a,b=np.array(list(adj)).T
 print('reversed',sum(((ref[a]-ref[b])*(pts[a]-pts[b])).sum(1)<0),end=' ',flush=True)
 return pts
field.adjust=wrapped
for k in 'EABC':
 print(k,flush=True)
 n=_load_style_cases()[k][2]*20
 domain=box(0,0,12000,10000)
 profile=json.loads((curve_trial.LOCKED/'profiles.json').read_bytes())[k]
 pts,adj,target,unit,_=partition(domain,n,43,profile,0,None)
 check(pts,adj)
 pts=optimize(pts,adj,12000,10000,n,unit,target/unit**2,curve_trial.ALIGNED,(1800,1200),domain)
 check(pts,adj)
 print()

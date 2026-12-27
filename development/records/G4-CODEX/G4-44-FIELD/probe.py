from field import *
import curve_trial as c, numpy as np
from arc_sites import scaffold,curved_runs
for i,n in [(25,54),(3,19),(5,34),(6,25)]:
 f=root/'南京'/str(i)/'source.dxf'
 if not f.exists():continue
 shape,_=c.outline(c.collect(c.ezdxf.readfile(f).modelspace()))
 domain=c.translate(shape,*-np.array(shape.bounds[:2]))
 print(i,len(domain.exterior.coords),[(round(r.length),r.is_ring) for r in curved_runs(domain)],flush=True)
 g=scaffold(domain,n,43)
 print('guided',bool(g),flush=True)
 if g:
    pts,adj,*_=g
    print('walls',sorted(round(np.linalg.norm(pts[a]-pts[b])) for (a,b),owners in adj.items() if len(owners)==1))

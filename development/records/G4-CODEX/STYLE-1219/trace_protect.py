import curve_trial as t,regions,planar_speed as speed,numpy as np, json,ezdxf, five
from shapely.geometry import Polygon
from shapely.affinity import translate
from functools import partial
from reference_partition import partition, optimize
speed.install()
regions.scaffold=partial(speed.scaffold,reference_layout=True)
dom,segments=t.outline(t.collect(ezdxf.readfile('../NSS-test-1219/region9.dxf').modelspace()))
dom=translate(dom,*-np.array(dom.bounds[:2]))
w,h=dom.bounds[2:]
profile=json.loads((t.LOCKED/'profiles.json').read_bytes())['E']
n=round(dom.area*35/6e6)
pts,adj,areas,u,r=partition(dom,n,43,profile,9e9,regions.partition)
paths=five.rings(adj,n)
def show(pts):
 print(r,len(pts),min(map(len,paths)),max(map(len,paths)),[i for i,path in enumerate(paths) if not Polygon(pts[path]).is_valid])
show(pts)
new=optimize(pts,adj,w,h,n,u,areas/u**2,t.ALIGNED,(1800,1200),dom)
show(new)
for j in [138,147]:
 e=list(adj)[j]
 print(e,adj[e],pts[list(e)],new[list(e)])


from field import *
import numpy as np
from shapely.geometry import Polygon,LineString
from shapely.geometry.polygon import orient
raw=p.calculation_view(next(root.glob('南京*碎拼.dxf')).read_bytes(),True)
for i,r in enumerate(p.inspect(raw),1):
 if i not in [3,5,6,25]:continue
 a=orient(Polygon(max(r['paths'],key=lambda t:Polygon(t).area)))
 xy=np.array(a.exterior.coords)
 v=np.diff(xy,axis=0)
 l=np.linalg.norm(v,axis=1)
 theta=np.angle(v[:,0]+v[:,1]*1j)
 angles=np.degrees(np.angle(np.exp(1j*(np.roll(theta,-1)-theta))))
 print(i,round(l[(angles>.005)&(angles<8)].sum()),round(l[(angles<-.005)&(angles>-8)].sum()),len(xy))
 if i==25:
    h=LineString(min(r['paths'],key=lambda t:Polygon(t).area))
    print([round(a.exterior.interpolate(t/35,normalized=True).distance(h)) for t in range(35)])

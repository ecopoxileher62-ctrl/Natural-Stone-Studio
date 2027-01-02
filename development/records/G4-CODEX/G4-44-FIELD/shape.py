from field import *
from shapely.geometry import Polygon
from math import *
for name in ('南京','宁波'):
 raw=p.calculation_view(next(root.glob(name+'*碎拼.dxf')).read_bytes(),True)
 for i,r in enumerate(p.inspect(raw),1):
    a=Polygon(max(r['paths'],key=lambda t:Polygon(t).area))
    print(i,round((r['outer_area_mm2']-r['hole_area_mm2'])/566000),len(a.exterior.coords),round(a.length/560),round(a.area/a.convex_hull.area,2),round(a.length))

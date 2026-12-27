from field import *
from shapely.geometry import Polygon
from arc_sites import curved_runs
import numpy as np
raw=p.calculation_view(next(root.glob('南京*碎拼.dxf')).read_bytes(),True)
for i,r in enumerate(p.inspect(raw),1):
 a=Polygon(max(r['paths'],key=lambda t:Polygon(t).area))
 if len(a.exterior.coords)<50:continue
 print(i,[(round(l.length),len(l.coords)) for l in curved_runs(a)][:14])

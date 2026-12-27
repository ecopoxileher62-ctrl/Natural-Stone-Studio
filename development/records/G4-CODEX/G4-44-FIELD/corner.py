from field import *
from shapely.geometry import Polygon,box
from shapely.affinity import translate,rotate
import curve_trial as c,numpy as np
from natural_stone_studio.core.grading import measure_stone
raw=p.calculation_view(next(root.glob('南京*碎拼.dxf')).read_bytes(),True)
poly=Polygon(p.inspect(raw)[2]['paths'][0])
x,y=min(poly.exterior.coords)
shape=translate(poly,-x,-y)
for angle in (18,25,32,38,42,48,52,60):
 for length in [900,1050]:
    g=shape.intersection(rotate(box(-20,-length,length,20),angle,origin=(0,0)))
    m=measure_stone('tip',g)
    print(angle,length,round(m.aspect_ratio,2),m.effective_edge_count)

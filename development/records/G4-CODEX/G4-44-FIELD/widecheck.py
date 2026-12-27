from field import *
import curve_trial
from shapely.geometry import Polygon,Point,box
from shapely.affinity import translate,rotate
from math import hypot
import numpy as np
from natural_stone_studio.core.grading import _measure_stone_with_canonical_edges as measure
raw=p.calculation_view(next(root.glob('南京*碎拼.dxf')).read_bytes(),True)
poly=Polygon(p.inspect(raw)[13]['paths'][0])
x,y=min(poly.exterior.coords)
shape=translate(poly,-x,-y)
print('tip',x,y)
for L in (1000,1400,1600,2400,2163,2600,3000):
 g=shape.intersection(Point(0,0).buffer(L,quad_segs=256))
 m=measure('tip',g,6)
 print(L,round(g.area),round(m.major_length_mm),round(m.minor_bbox_width_mm),round(m.aspect_ratio,3))

from shapely.geometry import LineString
from shapely.ops import split
from scipy.optimize import differential_evolution
def evaluate(z,detail=False):
 a,b=z
 line=LineString([(a,-3000),(b,3000)])
 piece=min(split(shape,line).geoms,key=lambda p:p.bounds[0])
 m=measure('tip',piece,6)
 if detail:return m
 return m.aspect_ratio+max(0,m.major_length_mm-2400)/80+max(0,m.minor_bbox_width_mm-2100)/80
result=differential_evolution(evaluate,[(800,2800),(800,2800)],seed=43,tol=.001,popsize=6,maxiter=18)
print(result.x,evaluate(result.x,True))
def stock(z,detail=False):
 a,b,theta=z
 piece=shape.intersection(rotate(box(-a,-b,2400-a,2100-b),theta,origin=(0,0)))
 if piece.geom_type!='Polygon':return 10
 m=measure('tip',piece,6)
 if detail:return m
 return m.aspect_ratio
result=differential_evolution(stock,[(0,500),(0,2100),(-90,90)],seed=43,tol=.0001,popsize=8,maxiter=30)
print(result.x,stock(result.x,True))


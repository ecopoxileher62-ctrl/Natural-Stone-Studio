from view import *
from shapely.ops import split
from shapely.geometry import LineString
from regions import exact_stock_fit
for k in [1320,1400,1480,1540]:
 for u,v in [(1750,1100),(1760,1130),(1700,1130)]:
  line=LineString([(k,10),(u,-v),(900,-1160)])
  g=min(split(s,line).geoms,key=lambda p:p.bounds[0])
  m=measure('tip',g,5)
  print(k,u,v,round(m.aspect_ratio,2),round(m.major_length_mm),exact_stock_fit(list(g.exterior.coords)[:-1],1800,1200,tolerance=0).fits)

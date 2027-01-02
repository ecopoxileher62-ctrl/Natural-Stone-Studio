from full import *
from shapely.geometry import Polygon
r=p.inspect(raw)[24]
s=Polygon(r['paths'][0],r['paths'][1:])
print(s.length,s.exterior.length,Polygon(s.exterior).buffer(-850).difference(Polygon(s.interiors[0])).area)

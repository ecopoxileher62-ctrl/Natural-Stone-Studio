from view import *
from shapely.ops import split
from shapely.geometry import LineString
from regions import exact_stock_fit
from scipy.optimize import differential_evolution
def f(z,show=False):
 k,u,v,t=z
 g=min(split(s,LineString([(k,10),(u,-v),(950,-t)])).geoms,key=lambda p:p.bounds[0])
 m=measure('tip',g,5)
 if show: print(z,m)
 return m.aspect_ratio+max(0,((u-k)**2+v*v)**.5-1320)*.01+max(0,420-((u-1040)**2+(v-t)**2)**.5)*.02
r=differential_evolution(f,[(1200,1780),(1400,1780),(450,1170),(850,1170)],seed=43,popsize=6,maxiter=24)
f(r.x,True)

exec((__import__('pathlib').Path(__file__).with_name('tip.py').read_text()).split("print('tip'")[0])
from scipy.optimize import differential_evolution
from shapely.ops import split
from shapely.geometry import LineString
def trial(z,detail=False):
 x,y,a,b=z
 lines=LineString([(x-1300*np.cos(a),y+1300*np.sin(a)),(x,y),(x-1400*np.cos(b),y-1400*np.sin(b))])
 g=min(split(shape,lines).geoms,key=lambda p:p.bounds[0])
 m=measure('test',g,5)
 if detail:print([(round(x),round(y)) for x,y in g.exterior.coords if x>1500 or y>780]);return m
 return m.aspect_ratio+max(0,m.major_length_mm-1770)/80+max(0,m.minor_bbox_width_mm-1170)/80
result=differential_evolution(trial,[(1700,2080),(-150,450),(.45,.9),(.4,1)],seed=43,tol=.0001,popsize=6,maxiter=25)
print(result.x,trial(result.x,True))

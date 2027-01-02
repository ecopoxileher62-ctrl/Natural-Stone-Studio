exec((__import__('pathlib').Path(__file__).with_name('tip.py').read_text()).split("print('tip'")[0])
from scipy.optimize import differential_evolution
def trial(z,detail=False):
 a,b,t,u,L=z
 cut=rotate(box(-a,-b,1800-a,1200-b),t,origin=(0,0))
 limit=rotate(box(-1,-L,L,1),u,origin=(0,0))
 g=shape.intersection(cut.intersection(limit))
 if g.geom_type!='Polygon' or g.area<10000:return 12
 m=measure('test',g,5)
 if detail:return m
 return m.aspect_ratio
result=differential_evolution(trial,[(0,300),(0,1200),(-65,50),(33,58),(1200,1850)],seed=43,tol=.0001,popsize=8,maxiter=35)
print(result.x,trial(result.x,True))

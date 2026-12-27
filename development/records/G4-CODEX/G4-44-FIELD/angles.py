from field import *
import curve_trial as c,numpy as np
from shapely.geometry.polygon import orient
for i in [3,5,6,8,14]:
 a,_=c.outline(c.collect(c.ezdxf.readfile(root/'南京'/str(i)/'source.dxf').modelspace()))
 q=np.array(orient(a).exterior.coords)
 v=np.diff(q,axis=0)
 l=np.linalg.norm(v,axis=1)
 theta=np.angle(v[:,0]+v[:,1]*1j)
 angles=np.degrees(np.angle(np.exp(1j*(theta-np.roll(theta,1)))))
 print(i,' '.join(f'{round(t)}/{round(s)}' for t,s in zip(angles,l)))

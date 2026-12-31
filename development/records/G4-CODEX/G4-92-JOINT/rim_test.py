import sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"G0-FIVE-JUNCTIONS"))
from planar_joint import separate_rim_contacts
from junctions import SHORT
class Span:
    def at(self,t):
        return np.array([t,0.])
xs=[0.,1.,1.01,1.2,1.21,3.]
p=np.array([[x,0.] for x in xs]+[[1.,3.],[1.,-3.]])
refs={(i,i+1):[0,x,y] for i,(x,y) in enumerate(zip(xs,xs[1:]))}
adj={(1,6):[1,2],(3,7):[2,3]}
def run():
    return separate_rim_contacts(p,adj,[Span()],refs,np.zeros(2),1.)
assert run() and p[3,0]-p[1,0]>SHORT
assert p[0,0]==0 and p[5,0]==3 and all(np.diff(p[:6,0])>0)
assert all([p[i,0],p[j,0]]==v[1:] for (i,j),v in refs.items())
assert not run()
print("ordered intervals, fixed corners, no second movement")

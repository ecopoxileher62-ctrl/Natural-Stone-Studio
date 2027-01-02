from full import *
from shapely.geometry import Polygon,LineString
import numpy as np
from collections import Counter
def show(d):
 data=json.loads((d/'actual/geometry.json').read_bytes())
 from shapely.ops import polygonize
 a=data['edges']
 print(d,Counter(str(x['failures']) for x in data['joint_selection']['shared_seam_unresolved']))
 for k in range(data['stones']):
    own=[e for e in a if k in e['owners']]
    poly=next(iter(polygonize([LineString(e['points']) for e in own])))
    sides=np.linalg.norm(np.diff(poly.minimum_rotated_rectangle.exterior.coords,axis=0),axis=1)
    print(k, *map(round,poly.centroid.coords[0]),round(max(sides)),round(min(sides)),len(own),round(sum(LineString(e['points']).length for e in own if len(e['owners'])==1)))
if __name__=='__main__':
 for i,path in [(25,'refined'),(3,'polish')]: show(root.parent/'G4-46-NJ'/path/str(i))

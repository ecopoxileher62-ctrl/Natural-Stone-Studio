import curve_trial,json,numpy as np
from reference_partition import partition
from shapely.geometry import box
from collections import Counter
from pathlib import Path
import field_generator as field
from unittest.mock import patch
orig=field.layout
def trace(*args):
 p,a,t=orig(*args)
 counts=Counter(i for pair in a.values() for i in pair)
 bad=[i for i in counts if counts[i]<4]
 adj={i for pair in a.values() for i in pair if any(j in pair for j in bad)}
 print('triangles',bad,adj)
 for edge,pair in a.items():
  if adj.intersection(pair):print(edge,pair,np.rint(p[list(edge)]).tolist())
 return p,a,t
with patch.object(field,'layout',trace):
 partition(box(0,0,12000,10000),144,43,json.loads(Path('development/records/G0-FIVE-JUNCTIONS/profiles.json').read_bytes())['C'],0,None)

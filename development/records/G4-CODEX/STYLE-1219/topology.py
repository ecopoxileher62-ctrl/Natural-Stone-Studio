import curve_trial as t,numpy as np,json
from reference_partition import partition
from shapely.geometry import box
from collections import Counter
p,a,areas,u,_=partition(box(0,0,12000,10000),520,43,json.loads((t.LOCKED/'profiles.json').read_bytes())['B'],0,None)
for i,n in Counter(i for pair in a.values() for i in pair).items():
 if n<4 or n>8:
  print(i,n,[(e,k) for e,k in a.items() if i in k])

import json
import os
from collections import Counter
from pathlib import Path
from time import monotonic

import numpy as np
from shapely.geometry import box
import curve_trial
from reference_partition import partition

records = Path('development/records')
profile = json.loads((records/'G0-FIVE-JUNCTIONS/profiles.json').read_bytes())['B']
region = box(0, 0, 12000, 10000)
n = 306
for reserve in (False, True):
    if reserve:
        os.environ.pop("NSS_LAYOUT_PREFERRED_SIDES", None)
    else:
        os.environ["NSS_LAYOUT_PREFERRED_SIDES"] = "7"
    pts, adj, _, unit, route = partition(region,n,43,profile,monotonic()+90,curve_trial.partition)
    degree = Counter(owner for owners in adj.values() for owner in owners)
    exposed = {owner for (a,b), owners in adj.items() if len(owners)==2
               and np.linalg.norm(pts[a]-pts[b])>=.85*unit for owner in owners}
    print(reserve,route,dict(sorted(Counter(degree.values()).items())),
          sum(degree[owner]>=7 for owner in exposed))

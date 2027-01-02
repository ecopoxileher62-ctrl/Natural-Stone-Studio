from collections import defaultdict
from pathlib import Path
import json
import numpy as np
from shapely.geometry import LineString
import curve_trial, planar_speed, shared_seam_runtime as runtime
from grade_bands import large_band_upper_mm
from parallel_seams import retain, trial, reserve_random

root = Path(__file__).resolve().parent.parent
edges, style, profile, seed, net, limits = json.loads((root/'G4-32-PERF/baseline/input.json').read_bytes())
plan = json.loads((root/'G4-34-RINGS/repeat/C1800/1/scale-plan.json').read_bytes())
planar_speed.install()
planar_speed.set_largest_board(style, plan['reference_long_mm'], large_band_upper_mm(*net))
rules = runtime.thresholds(style)
rng = np.random.default_rng([seed, 20261214, ord(style)])
incident = defaultdict(dict)
for i, e in enumerate(edges):
    for owner in e['owners']:
        incident[owner][i] = LineString(e['points'])
stats = defaultdict(int)
empty = (None, None, None)
n=0
for i,e in enumerate(edges):
    if len(e['owners']) != 2:
        continue
    m = runtime.seam_quality.seam_metrics(e['points'],rules,style)
    if m['passed']:
        continue
    a,b = e['owners']
    rings = {o:incident[o].copy() for o in (a,b)}
    states = reserve_random(rng,profile,e['points'])
    args = (i,e,rings,m,rules,style,net,limits,profile)
    old,consumed,history = trial(*args,states,empty)
    # Replace a neighbouring ring segment. Compare reused predicates to
    # completely fresh enumeration under both identical and changed RNG.
    j = next(k for k in rings[a] if k!=i)
    x,y = rings[a][j].coords[0],rings[a][j].coords[-1]
    rings[a][j] = LineString([x,((x[0]+y[0])/2+2,(x[1]+y[1])/2+3),y])
    for same in (True,False):
        new = states if same else reserve_random(rng,profile,e['points'])
        replay = [retain(h,{b},stats) if k!=1 or same else None for k,h in enumerate(history)]
        fresh = trial(*args,new,empty)[:2]
        assert fresh==trial(*args,new,replay)[:2]
    n+=1
    if n==8:
        break
assert n==8 and stats['retained_checks']>0
print('16 fresh vs replay comparisons exact',dict(stats))

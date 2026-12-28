"""Replay the actual boundaries; assert immutability and incidence."""
from pathlib import Path
import json
import numpy as np
from shapely.geometry import Polygon
from full import p,raw,root
from arc_sites import boundary_capacity
from check import load
from areas import stats

def test_capacity():
    regions=p.inspect(raw)
    # G4-46 used four inner supports. Preserve that recorded request,
    # then check the current two-support ring independently.
    archived=json.loads((root/'refined/25/request.json').read_bytes())
    assert archived['boundary_min_count']==39
    for i,count in ((3,27),(6,22),(25,37)):
        paths=regions[i-1]['paths']
        assert boundary_capacity(paths,0)==count
        assert boundary_capacity([path[::-1] for path in paths],0)==count
        assert boundary_capacity(paths,100)==100

def test_replay():
    import curve_trial,planar_speed
    from shared_seam_runtime import thresholds
    from area_nodes import fit
    from junctions import audit
    from shapely.geometry import LineString
    for i in (9,21):
        d=root.parent/'G4-45-NJ'/'full'/str(i)
        plan=json.loads((d/'scale-plan.json').read_bytes())
        planar_speed.set_largest_board('A',plan['reference_long_mm'],np.hypot(1800,1200))
        data=json.loads((d/'actual/geometry.json').read_bytes())
        req=json.loads((d/'request.json').read_bytes())
        unit=(req['area']/data['stones'])**.5
        edges=data['edges']
        pending=data['joint_selection']['shared_seam_unresolved']
        old={r['edge']:set(r['failures']) for r in pending}
        snapshot=json.dumps(edges)
        result,changes=fit(edges,pending,'A',thresholds('A'),unit,(1800,1200),
                           json.loads((d/'limits.json').read_bytes()),plan['target_area_share'])
        assert changes and json.dumps(edges)==snapshot
        assert all(set(r['failures'])<=old[r['edge']] for r in pending)
        assert audit([LineString(e['points']) for e in result],unit)['ok']
        for a,b in zip(edges,result,strict=True):
            assert a['nodes']==b['nodes'] and a['owners']==b['owners']
            if len(a['owners'])==1:
                assert a==b

def test_actual_shares():
    assert stats(load())['failed']==[3,25]

from pathlib import Path
import json
from collections import defaultdict,Counter
import curve_trial
from shapely.geometry import LineString
import planar_speed
from grade_bands import large_band_upper_mm
from shared_seam_runtime import _owner_violations, _owner_is_valid

root=Path(__file__).resolve().parent
planar_speed.install()
for case in ('fixed/C1800','leader/two_small_regions'):
    region=root.parent/"G4-31-EXIT"/case/'1'
    def read(f):
        return json.loads((region/f).read_bytes())
    geom=read('actual/geometry.json')
    stock=tuple(geom['net_mm'])
    limits=read('limits.json')
    planar_speed.set_largest_board(geom['style'],read('scale-plan.json')['reference_long_mm'],large_band_upper_mm(*stock))
    incident=defaultdict(list)
    lines=[]
    for i,edge in enumerate(geom['edges']):
        lines.append(LineString(edge['points']))
        for owner in edge['owners']:
            incident[owner].append(i)
    results=Counter()
    def check(i):
        from shared_seam_runtime import _owner_shape
        from ring_edges import count, geometry
        face, corners = _owner_shape(tuple(lines[j] for j in incident[i]))
        if face is not None:
            from ring_edges import geometry
            assert corners == count(face)
            assert planar_speed.both_counts(face)==(geometry.semantic_edge_count(face),corners)
        expected=not _owner_violations(lines,incident,i,limits,stock)
        got=_owner_is_valid(lines,incident,i,limits,stock)
        assert expected==got,(i,expected,got)
        results[got]+=1
    for i in incident:
        check(i)
    for j,e in enumerate(geom['edges']):
        if len(e['owners'])!=2:
            continue
        old=lines[j]
        a,b=e['points'][0],e['points'][-1]
        lines[j]=LineString([a,b])
        for owner in e['owners']:
            check(owner)
        lines[j]=old
    print(case,results)
from shapely.geometry import Polygon
from shared_seam_runtime import _owner_shape, _circular_count
from ring_edges import count, geometry
samples=[
    [(0,0),(400,0),(400,400),(0,400)],
    [(0,0),(100,0),(400,0),(400,400),(200,170),(0,400)],
    [(0,0),(400,0),(400,400),(200,170),(200,170),(0,400)],
    [(0,0),(400,0),(400,400),(260,360),(140,210),(0,400)],
]
n=0
for pts in samples:
    for order in (pts,pts[::-1]):
        for j in range(len(order)):
            p=Polygon(order[j:]+order[:j])
            assert _circular_count(p)==count(p)
            assert planar_speed.both_counts(p)==(geometry.semantic_edge_count(p),count(p))
            n+=1
print('rotations and orientation',n)
square=samples[0]
parts=tuple(LineString([a,b]) for a,b in zip(square,square[1:]+square[:1]))
assert _owner_shape(parts)[1]==4
assert _owner_shape(parts[:-1])==(None,-1)
assert _owner_shape(parts+(LineString([(0,0),(-1,-1)]),))==(None,-1)
assert _owner_shape(parts)[1]==4
print('invalid rings rejected',_owner_shape.cache_info())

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
    region=root/case/'1'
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

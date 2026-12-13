"""One analytic shortening and redistribution based on the side-seam measurements."""

from dataclasses import asdict
import json
from math import hypot
import sys

from shapely.geometry import LineString
from shapely.ops import split, unary_union

from fan import HERE, RESERVE, area_deviation, area_shares, check_full, read_geometry, write


def distance(a,b):
    return hypot(a[0]-b[0],a[1]-b[1])


def slice_at(region, anchor, endpoint, bend):
    dx,dy = endpoint[0]-anchor[0],endpoint[1]-anchor[1]
    length = distance(anchor, endpoint)
    nx,ny = -dy/length,dx/length
    first = (anchor[0]+dx*.33-nx*bend,anchor[1]+dy*.33-ny*bend)
    second = (anchor[0]+dx*.67-nx*bend,anchor[1]+dy*.67-ny*bend)
    start = tuple(a+18*(a-b)/distance(anchor,first) for a,b in zip(anchor,first))
    finish = tuple(a+18*(a-b)/distance(endpoint,second) for a,b in zip(endpoint,second))
    curve = LineString([start,anchor,first,second,endpoint,finish])
    pieces = sorted(split(region,curve).geoms,key=lambda p:p.area)
    return curve,pieces


def run():
    from natural_stone_studio.core.engine import EngineInput, PavingEngine
    from natural_stone_studio.core.grading import GradeClassifier
    from natural_stone_studio.core.topology import build_shared_seam_topology, validate_closed_regions
    from natural_stone_studio.reference_paving import write_preview

    _,boundary,stones = read_geometry(RESERVE / 'B-edge-geometry.json')
    prior = json.loads((HERE / 'side-seam.json').read_text(encoding='utf-8'))
    record = next(row for row in prior['attempts'] if row['side']=='west' and row['level_fraction']==.48 and row['bend_mm']==330)
    anchor, old_end = record['cut_mm'][1],record['cut_mm'][-2]
    long_length, short_length = sorted((grade['measure']['major_length_mm'] for grade in record['grades']),reverse=True)
    region = stones['G004'].union(stones['G005'])
    new_chord = distance(anchor,old_end)-30.0
    short_estimate = short_length-30.0
    cap = 2.6
    lower_area = max(short_estimate**2/cap,short_estimate*200)
    upper_area = region.area-long_length**2/cap
    target = (lower_area+upper_area)/2
    xmin,_,xmax,_ = region.bounds
    low,high = anchor[1]+.15*(old_end[1]-anchor[1]),old_end[1]
    for _ in range(18):
        y = (low+high)/2
        span = region.intersection(LineString([(xmin-10,y),(xmax+10,y)]))
        end = (span.bounds[0],y)
        if distance(anchor,end) < new_chord:
            low = y
        else:
            high = y
    y = (low+high)/2
    end = (region.intersection(LineString([(xmin-10,y),(xmax+10,y)])).bounds[0],y)
    low,high = 110.0,330.0
    for _ in range(18):
        bend = (low+high)/2
        _,pieces = slice_at(region,anchor,end,bend)
        if len(pieces)!=2:
            raise ValueError('Analytic family failed to form exactly two pieces')
        if pieces[0].area < target:
            low = bend
        else:
            high = bend
    bend = (low+high)/2
    curve,pieces = slice_at(region,anchor,end,bend)
    candidate = {**stones,'G004':pieces[1],'G005':pieces[0]}
    classifier = GradeClassifier()
    protected = {key:stone.wkb_hex for key,stone in stones.items() if classifier.classify(key,stone).grade.value=='S'}
    assert all(candidate[key].wkb_hex==value for key,value in protected.items())
    grades = [classifier.classify(key,candidate[key]) for key in ('G004','G005')]
    args = ((PavingEngine,EngineInput), build_shared_seam_topology,validate_closed_regions)
    topology,quality = check_full(boundary,candidate,*args)
    shares = area_shares(candidate,classifier,boundary.area)
    adjacency = {use.stone_id for seam in topology.seams.values()
                 if 'G009' in {use.stone_id for use in seam.uses} for use in seam.uses} - {'G009'}
    passed = (all(grade.valid and grade.grade.value=='M' for grade in grades)
              and quality['engine_accepted'] and not quality['closed_errors'] and not quality['four_way_nodes_mm']
              and not quality['small_cluster_violations'] and area_deviation(shares)<1e-10)
    write(HERE/'calibrated.json',{'prior_seam_length_mm':distance(anchor,old_end),'new_seam_chord_mm':distance(anchor,end),
                                 'prior_major_mm':[long_length,short_length],'area_bounds_mm2':[lower_area,upper_area],
                                 'target_area_mm2':target,'actual_short_area_mm2':pieces[0].area,'bend_mm':bend,
                                 'cut_mm':list(curve.coords),'grades':[asdict(grade) for grade in grades],
                                 'shares':shares,'quality':quality,'g009_neighbors':sorted(adjacency),
                                 'protected_small_ids':sorted(protected),'passed':passed})
    if passed:
        write(HERE/'B-calibrated-geometry.json',{'boundary_wkb':boundary.wkb_hex,
                                                'stones':{key:p.wkb_hex for key,p in candidate.items()},
                                                'topology':asdict(topology)})
        write_preview(boundary,topology,HERE/'B-calibrated-diagnostic.svg')
    print('B calibrated seam pass:',passed)


if __name__=='__main__':
    sys.path.insert(0,sys.argv[1])
    run()

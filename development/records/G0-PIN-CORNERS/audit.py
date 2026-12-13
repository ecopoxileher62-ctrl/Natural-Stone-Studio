"""Reproduce canonical corner groups without changing locked stone geometry."""

from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

from shapely import from_wkb
from shapely.geometry import Point, Polygon
from shapely.geometry.polygon import orient


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BASE = '9e6af95d5dac0fd14f2473e31501ca612927e4bb'
FIXTURE = 'development/records/G0-GROWTH/rim-fan/B-calibrated-geometry.json'
PINS = ('G006', 'G008', 'G009', 'G012', 'RESTORED-S')


def read_git(commit, path):
    return json.loads(subprocess.check_output(['git','show',f'{commit}:{path}'],cwd=ROOT,timeout=10))


def write(name, data):
    (HERE/name).write_text(json.dumps(data, indent=2)+'\n',encoding='utf-8',newline='\n')


def corner_details(stone, key, seams, semantic):
    points = semantic._collapse_collinear(semantic._clean_ring(orient(stone, sign=1).exterior.coords))
    turns, perimeter = semantic._vertex_turns(points)
    groups = semantic._cluster_convex_turns(turns, perimeter, semantic.DEFAULT_MERGE_WINDOW_MM)
    indexed = []
    for group in groups:
        total = sum(turn for _,turn,_ in group)
        if total + 1e-12 < semantic.DEFAULT_MIN_TURN_DEG:
            continue
        _,_,point = max(group,key=lambda row:row[1])
        local_seams = [{'ids': pair, 'boundary': boundary, 'seam_id': sid} for sid,geom,pair,boundary in seams
                       if key in pair and geom.distance(Point(point)) <= 1e-5]
        indexed.append({'point_mm':point,'accumulated_turn_deg':total,'arc_span_mm':group[-1][0]-group[0][0],
                        'constituent_turns':[{'position_mm':at % perimeter,'turn_deg':angle,'point_mm':p}
                                             for at,angle,p in group], 'incident_seams':local_seams})
    assert len(indexed)==semantic.semantic_edge_count(stone)
    ring = list(stone.exterior.coords)[:-1]
    offset = len(ring)//3
    dense = [p for a,b in zip(ring,ring[1:]+ring[:1])
             for p in (a,tuple((u+v)/2 for u,v in zip(a,b)))]
    versions = {'archived':stone,'shifted_start':Polygon(ring[offset:]+ring[:offset]),
                'reverse':Polygon(ring[::-1]),'collinear_midpoints':Polygon(dense)}
    alternative_groups = []
    rev = versions['reverse']
    changed_ring = semantic._collapse_collinear(semantic._clean_ring(orient(rev, sign=1).exterior.coords))
    shifted, shifted_length = semantic._vertex_turns(changed_ring)
    for group in semantic._cluster_convex_turns(shifted,shifted_length,semantic.DEFAULT_MERGE_WINDOW_MM):
        if sum(angle for _,angle,_ in group) >= semantic.DEFAULT_MIN_TURN_DEG-1e-12:
            alternative_groups.append([p for _,_,p in group])
    return {'perimeter_mm':perimeter,'stored_vertices':len(ring),'reverse_symmetric_difference_mm2':stone.symmetric_difference(rev).area,
            'variant_counts':{name:semantic.semantic_edge_count(value) for name,value in versions.items()},
            'original_ring_start_mm':points[0],'reversed_ring_start_mm':changed_ring[0],
            'reversed_corner_members':alternative_groups,
            'counted_turns':indexed}


def run():
    from natural_stone_studio.core import semantic_geometry as semantic

    sample = read_git(BASE,FIXTURE)
    pins = {key:sha256(bytes.fromhex(sample['stones'][key])).hexdigest() for key in PINS}
    lock = {'commit':BASE,'path':FIXTURE,'wkb_sha256':pins}
    lock_path = HERE/'pin-lock.json'
    if lock_path.exists() and json.loads(lock_path.read_text(encoding='utf-8')) != lock:
        raise ValueError('The pinned originals changed')
    write('pin-lock.json',lock)
    seams = [(sid,from_wkb(bytes.fromhex(seam['geometry'])),
              sorted(use['stone_id'] for use in seam['uses']), seam['is_boundary'])
             for sid,seam in sample['topology']['seams'].items()]
    result = {}
    for key in ('G008','G012'):
        polygon = from_wkb(bytes.fromhex(sample['stones'][key]))
        result[key] = corner_details(polygon,key,seams,semantic)
    write('corners.json',result)
    print({key:value['variant_counts'] for key,value in result.items()})


if __name__ == '__main__':
    sys.path.insert(0, sys.argv[1])
    run()

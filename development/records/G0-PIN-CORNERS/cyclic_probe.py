"""Test circular grouping parity without touching the production counter."""

import inspect
import sys

from shapely import from_wkb
from shapely.geometry import Polygon

from audit import BASE, FIXTURE, read_git, write


def isolated_counter(semantic):
    scope = dict(vars(semantic))
    cluster = inspect.getsource(semantic._cluster_convex_turns)
    old = 'if wrap_gap <= window_mm + 1.0e-9 and wrap_span <= window_mm + 1.0e-9:'
    if cluster.count(old) != 1:
        raise ValueError('Circular join must match the verified candidate')
    cluster = cluster.replace(old, '''blocked_wrap = (bisect_right(concave_positions, last[-1][0]) < len(concave_positions)
                        or bisect_left(concave_positions, first[0][0]) > 0)
        if not blocked_wrap and wrap_gap <= window_mm + 1.0e-9 and wrap_span <= window_mm + 1.0e-9:''')
    exec(compile(cluster,'<isolated circular join>','exec'),scope)
    corners = inspect.getsource(semantic.semantic_corners)
    old = '    turns, perimeter = _vertex_turns(points)'
    if corners.count(old) != 1:
        raise ValueError('Corner entry must match the verified candidate')
    corners = corners.replace(old,'''    origin = min(range(len(points)), key=points.__getitem__)
    points = points[origin:] + points[:origin]
    turns, perimeter = _vertex_turns(points)''')
    exec(compile(corners,'<isolated canonical ring order>','exec'),scope)
    return scope


def run():
    from natural_stone_studio.core import semantic_geometry as semantic

    isolated = isolated_counter(semantic)
    cluster = isolated['_cluster_convex_turns']
    convex = [(30,65,(0,0)),(100,20,(0,1)),(190,4,(0,2))]
    barrier = sorted(convex+[(195,-.87,(0,3))])
    fixture = {'before_barrier_case':len(semantic._cluster_convex_turns(barrier,200,40)),
               'after_barrier_case':len(cluster(barrier,200,40)), 'open_join_control':len(cluster(convex,200,40))}
    assert fixture == {'before_barrier_case':2,'after_barrier_case':3,'open_join_control':2}
    data = read_git(BASE,FIXTURE)
    results = {}
    for key in ('G008','G012'):
        shape = from_wkb(bytes.fromhex(data['stones'][key]))
        vertices = list(shape.exterior.coords)[:-1]
        n = len(vertices)//3
        doubled = [p for a,b in zip(vertices,vertices[1:]+vertices[:1])
                   for p in (a,tuple((u+v)/2 for u,v in zip(a,b)))]
        variants = {'original':shape,'shifted':Polygon(vertices[n:]+vertices[:n]),
                    'reverse':Polygon(vertices[::-1]),'midpoint':Polygon(doubled)}
        counts = {label:len(isolated['semantic_corners'](poly)) for label,poly in variants.items()}
        assert len(set(counts.values())) == 1
        results[key] = counts
    write('cyclic-probe.json',{'unchanged_thresholds':{'window_mm':semantic.DEFAULT_MERGE_WINDOW_MM,
                                                     'minimum_turn_deg':semantic.DEFAULT_MIN_TURN_DEG},
                              'barrier_regression':fixture,'counts':results})
    print(results)


if __name__ == '__main__':
    sys.path.insert(0,sys.argv[1])
    run()

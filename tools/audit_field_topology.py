"""Audit archived field networks without importing the candidate generator.

This checks graph identity, face cycles and area conservation only. It does
not certify intersections, effective edges, fabrication or visual acceptance.
"""
import argparse
from collections import defaultdict
import json
import math
from pathlib import Path


def audit(data, area_tolerance_mm2=0.01):
    if not math.isfinite(area_tolerance_mm2) or area_tolerance_mm2 < 0:
        raise ValueError('Invalid area tolerance')
    nodes, pairs, faces = {}, set(), defaultdict(list)
    n = data['stones']
    if type(n) is not int or n <= 0:
        raise ValueError('Invalid stone count')
    for edge_id, edge in enumerate(data['edges']):
        a, b = edge['nodes']
        owners, points = edge['owners'], edge['points']
        if a == b or len(points) < 2:
            raise ValueError('Degenerate seam')
        pair = tuple(sorted((a, b)))
        if pair in pairs:
            raise ValueError('Duplicate seam identity')
        pairs.add(pair)
        if len(owners) not in (1, 2) or len(set(owners)) != len(owners):
            raise ValueError('Invalid seam ownership')
        for point in points:
            if len(point) != 2 or not all(math.isfinite(v) for v in point):
                raise ValueError('Invalid coordinate')
        for node, point in ((a, points[0]), (b, points[-1])):
            point = tuple(point)
            if node in nodes and nodes[node] != point:
                raise ValueError('Node endpoint mismatch')
            nodes[node] = point
        for owner in owners:
            if type(owner) is not int or not 0 <= owner < n:
                raise ValueError('Unknown stone owner')
            faces[owner].append((edge_id, a, b, points))
    if set(faces) != set(range(n)):
        raise ValueError('Missing stone')
    areas, traversal = [], defaultdict(list)
    for owner in range(n):
        incident = faces[owner]
        links = defaultdict(list)
        for edge in incident:
            links[edge[1]].append(edge)
            links[edge[2]].append(edge)
        if any(len(v) != 2 for v in links.values()):
            raise ValueError('Open or branched face')
        first = incident[0][1]
        node, used, ring, directions = first, set(), [], []
        while True:
            choices = [e for e in links[node] if e[0] not in used]
            if not choices:
                break
            edge_id, a, b, points = choices[0]
            forward = node == a
            ring.extend((points if forward else points[::-1])[:-1])
            directions.append((edge_id, 1 if forward else -1))
            used.add(edge_id)
            node = b if forward else a
        if node != first or len(used) != len(incident):
            raise ValueError('Disconnected face cycle')
        signed_area = math.fsum(
            p[0]*q[1]-q[0]*p[1]
            for p, q in zip(ring, ring[1:]+ring[:1])) / 2
        if signed_area == 0:
            raise ValueError('Zero area face')
        orientation = 1 if signed_area > 0 else -1
        for edge_id, direction in directions:
            traversal[edge_id].append(direction*orientation)
        areas.append(abs(signed_area))
    for directions in traversal.values():
        if len(directions) == 2 and sum(directions) != 0:
            raise ValueError('Shared seam traversed on same side')
    expected = data['width']*data['height']
    delta = math.fsum(areas)-expected
    if not math.isfinite(expected) or expected <= 0 or abs(delta) > area_tolerance_mm2:
        raise ValueError('Area conservation failed')
    return dict(faces=n, seams=len(pairs), nodes=len(nodes),
                area_mm2=math.fsum(areas), delta_mm2=delta,
                area_tolerance_mm2=area_tolerance_mm2,
                scope='graph_cycles_area_only', production_released=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('geometry', type=Path, nargs='+')
    args = parser.parse_args()
    for path in args.geometry:
        print(json.dumps(dict(path=str(path), result=audit(json.loads(path.read_bytes())))))

"""Score reference B capacity layouts before the shared arcs are finalized."""
from collections import defaultdict

import numpy as np
from shapely.geometry import Polygon, LineString


def interleave_targets(target, graph, max_degree):
    """Retain all target sizes and small sites, placing larger neighbours beside them."""
    neighbors = [set() for _ in target]
    for owners in graph.values():
        if len(owners) == 2:
            a, b = owners
            neighbors[a].add(b)
            neighbors[b].add(a)
    result = target.copy()
    small = set(np.argsort(target)[:round(.2 * len(target))])
    support = [len(row & small) for row in neighbors]
    middle, large = np.quantile(target, [.50, .80])
    for owner in sorted(range(len(target)), key=lambda i: (-support[i], i)):
        if not support[owner] or not middle <= result[owner] < large:
            continue
        if len(neighbors[owner]) > max_degree:
            continue
        donors = [i for i in sorted(neighbors[owner])
                  if result[i] >= large and support[i] < support[owner]]
        if donors:
            donor = min(donors, key=lambda i: (result[i] - result[owner], i))
            result[owner], result[donor] = result[donor], result[owner]
    return result


def score_layout(points, adjacency, target):
    """Pack compatible real arcs; both owners see earlier arcs in the same ring."""
    from field_balance import rings
    from planar_joint import profile_arcs
    from ring_edges import count
    from natural_stone_studio.core.semantic_geometry import semantic_edge_count
    from shared_seam_runtime import thresholds, seam_quality

    paths = rings(adjacency, len(target))
    rules = thresholds("B")
    straight = rules["long_straight_min_mm"]
    curves = {}
    faces = [Polygon(points[path]) for path in paths]
    if any(not face.is_valid or face.area <= 0 for face in faces):
        return None

    def ring(owner, edited, curve):
        vertices = paths[owner]
        pieces = []
        for a, b in zip(vertices, vertices[1:] + vertices[:1]):
            key = tuple(sorted((a, b)))
            taken = curve if key == edited else curves.get(key)
            if taken is None:
                pieces.append(points[a:a+1])
            else:
                pieces.append((taken if (a, b) == key else taken[::-1])[:-1])
        return Polygon(np.concatenate(pieces))

    seams = {tuple(sorted(edge)): owners for edge, owners in adjacency.items()
             if len(owners) == 2 and np.linalg.norm(points[edge[0]]-points[edge[1]]) > straight}
    rejected = 0
    for edge in sorted(seams, key=lambda e: (-np.linalg.norm(points[e[0]]-points[e[1]]), e)):
        left, right = seams[edge]
        enclosure = faces[left].union(faces[right])
        for item in profile_arcs(points[list(edge)], rules):
            arc = item["points"]
            if not seam_quality.seam_metrics(arc, rules, "B")["passed"]:
                continue
            if not enclosure.covers(LineString(arc)):
                continue
            trial = [ring(owner, edge, arc) for owner in (left, right)]
            if not all(face.is_valid and max(count(face), semantic_edge_count(face)) <= 8
                       for face in trial):
                continue
            curves[edge] = arc
            faces[left], faces[right] = trial
            break
        else:
            rejected += 1

    size_rank = sorted(range(len(target)), key=lambda i: (faces[i].area, i))
    tail = round(.2 * len(target))
    small, large = set(size_rank[:tail]), set(size_rank[-tail:])
    small_large = sum(len(owners) == 2 and bool(small.intersection(owners))
                      and bool(large.intersection(owners)) for owners in adjacency.values())
    small_small = sum(len(owners) == 2 and small.issuperset(owners)
                      for owners in adjacency.values())
    return rejected, small_large, small_small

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


def score_layout(points, adjacency, target, *, trace=None, style="B", measure_room=False):
    """Pack compatible real arcs; both owners see earlier arcs in the same ring."""
    from field_balance import rings
    from planar_joint import profile_arcs
    from ring_edges import count
    from natural_stone_studio.core.semantic_geometry import semantic_edge_count
    from shared_seam_runtime import thresholds, seam_quality

    paths = rings(adjacency, len(target))
    rules = thresholds(style)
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
    rejected_edges = {}
    for edge in sorted(seams, key=lambda e: (-np.linalg.norm(points[e[0]]-points[e[1]]), e)):
        left, right = seams[edge]
        enclosure = faces[left].union(faces[right])
        for item in profile_arcs(points[list(edge)], rules):
            arc = item["points"]
            if not seam_quality.seam_metrics(arc, rules, style)["passed"]:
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
            rejected_edges[edge] = (left, right)

    size_rank = sorted(range(len(target)), key=lambda i: (faces[i].area, i))
    tail = round(.2 * len(target))
    small, large = set(size_rank[:tail]), set(size_rank[-tail:])
    small_large = sum(len(owners) == 2 and bool(small.intersection(owners))
                      and bool(large.intersection(owners)) for owners in adjacency.values())
    small_small = sum(len(owners) == 2 and small.issuperset(owners)
                      for owners in adjacency.values())
    if trace is not None:
        if measure_room:
            trace["room"] = np.array([8-max(count(f), semantic_edge_count(f)) for f in faces])
        trace.update(curves=curves, rejected=rejected_edges, large=large)
    return rejected, small_large, small_small


def relieve_arc_conflicts(points, adj, target, unit, baseline, experiment, *, moves=None):
    """Move only new congested junctions touching large plates."""
    from field_balance import rings
    from planar_joint import profile_arcs
    from ring_edges import count
    from shapely import union_all
    from natural_stone_studio.core.semantic_geometry import semantic_edge_count
    from shared_seam_runtime import thresholds, seam_quality

    fixed = {v for edge, owners in adj.items() if len(owners) == 1 for v in edge}
    paths = rings(adj, len(target))
    baseline_pairs = {tuple(sorted(pair)) for pair in baseline["rejected"].values()}
    conflicts = [(edge, pair) for edge, pair in experiment["rejected"].items()
                 if tuple(sorted(pair)) not in baseline_pairs
                 and experiment["large"].intersection(pair)]
    points = points.copy()
    curves = experiment["curves"].copy()
    rules = thresholds("B")

    def face(owner):
        path = paths[owner]
        parts = []
        for a, b in zip(path, path[1:] + path[:1]):
            edge = tuple(sorted((a,b)))
            curve = curves.get(edge)
            parts.append(points[a:a+1] if curve is None else
                         (curve if a == edge[0] else curve[::-1])[:-1])
        return Polygon(np.concatenate(parts))

    def transform(arc, edge):
        old = arc[-1] - arc[0]
        new = points[edge[1]] - points[edge[0]]
        xy = arc - arc[0]
        normal = np.array([-old[1], old[0]])
        scale = old @ old
        p = points[edge[0]] + (xy @ old)[:,None] * new / scale
        p += (xy @ normal)[:,None] * np.array([-new[1],new[0]]) / scale
        p[0], p[-1] = points[list(edge)]
        return p

    node_owners = defaultdict(set)
    incident = defaultdict(list)
    for edge, pair in adj.items():
        key = tuple(sorted(edge))
        for node in edge:
            node_owners[node].update(pair)
            incident[node].append(key)

    def passes(poly):
        return poly.is_valid and 4 <= min(count(poly), semantic_edge_count(poly)) and max(
            count(poly), semantic_edge_count(poly)) <= 8

    for edge, pair in conflicts:
        if edge in curves:
            continue
        for node in edge:
            if node in fixed or len(incident[node]) != 3:
                continue
            owners = sorted(node_owners[node])
            old = points[node].copy()
            before = {owner: face(owner) for owner in owners}
            original = union_all(list(before.values()))
            saved = {key: curves[key] for key in incident[node] if key in curves}
            accepted = False
            toward = np.array([before[i].centroid.coords[0]
                               for i in owners if i in experiment["large"]]).mean(axis=0) - old
            toward /= max(np.linalg.norm(toward), 1e-9)
            across = np.array([-toward[1], toward[0]])
            for direction in (toward, -toward, across, -across):
                points[node] = old + .035 * unit * direction
                for key, arc in saved.items():
                    curves[key] = transform(arc, key)
                if any(not seam_quality.seam_metrics(curves[key], rules, "B")["passed"]
                       for key in saved):
                    continue
                faces = [face(owner) for owner in pair]
                if not all(f.is_valid for f in faces):
                    continue
                enclosure = union_all(faces)
                for item in profile_arcs(points[list(edge)], rules):
                    arc = item["points"]
                    if (not seam_quality.seam_metrics(arc, rules, "B")["passed"]
                            or not enclosure.covers(LineString(arc))):
                        continue
                    curves[edge] = arc
                    after = [face(owner) for owner in owners]
                    if (all(passes(f) and abs(f.area / before[owner].area - 1) <= .04
                            for owner, f in zip(owners, after))
                            and original.symmetric_difference(union_all(after)).area <= 1e-5
                            and abs(sum(f.area for f in after) - original.area) <= 1e-5):
                        accepted = True
                        if moves is not None:
                            moves.append(dict(edge=edge, owners=pair, node=node,
                                              old=old.tolist(), new=points[node].tolist()))
                        break
                    curves.pop(edge)
                if accepted:
                    break
            if accepted:
                break
            points[node] = old
            curves.update(saved)
    return points

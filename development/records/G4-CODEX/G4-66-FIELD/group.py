"""Move a bounded set of shared junctions before allocating seam candidates."""
from collections import defaultdict
import numpy as np
from shapely.geometry import Polygon


def redistribute(points, adj, target, feedback, style, unit, profile):
    from reference_arc_layout import score_layout
    from field_balance import rings
    room, areas = map(np.asarray, feedback)
    if len(areas) != len(target) or len(room) != len(target):
        return points
    trace = {}
    if score_layout(points, adj, target, style=style, trace=trace, measure_room=True) is None:
        return points
    paths = rings(adj, len(target))
    protected = {int(areas.argmax()), int(np.argmax(target))}
    fixed = set()
    neighbors = defaultdict(set)
    for edge, owners in adj.items():
        if len(owners) == 1:
            fixed.update(edge)
        else:
            i,j = owners
            neighbors[i].add(j)
            neighbors[j].add(i)
    # A saturated ring can move only if its two edge counts stay within
    # budget with all shared arcs present. Refit the same normalized bends.
    from planar_speed import both_counts
    from shared_seam_runtime import thresholds, seam_quality
    rules = thresholds(style)
    def feasible(candidate, group):
        reused = {}
        for owner in group:
            path = paths[owner]
            parts = []
            for a,b in zip(path, path[1:]+path[:1]):
                key = tuple(sorted((a,b)))
                if key not in trace["curves"]:
                    parts.append(candidate[a:a+1])
                    continue
                if key not in reused:
                    arc = trace["curves"][key]
                    start,end = key
                    u = points[end]-points[start]
                    v = candidate[end]-candidate[start]
                    dot = u @ v
                    cross = u[0]*v[1]-u[1]*v[0]
                    matrix = np.array([[dot,cross],[-cross,dot]])/(u@u)
                    bent = (arc-points[start])@matrix+candidate[start]
                    if not seam_quality.seam_metrics(bent, rules, style)["passed"]:
                        return False
                    reused[key] = bent
                bend = reused[key]
                parts.append((bend if a<b else bend[::-1])[:-1])
            face = Polygon(np.concatenate(parts))
            if not face.is_valid or max(both_counts(face)) > 8:
                return False
        return True
    for i in protected:
        fixed.update(paths[i])
    ratio = profile["median_adjacent_ratio"]
    def cost(i, a):
        values = areas[list(neighbors[i])]
        r = np.maximum(a, values)/np.minimum(a, values)
        return np.mean(np.maximum(0., np.log(ratio/r))**2)
    moves = []
    for i, path in enumerate(paths):
        if i in protected or not neighbors[i]:
            continue
        near = [j for j in neighbors[i] if max(areas[i],areas[j]) <= 1.2*min(areas[i],areas[j])]
        if len(near) < 2:
            continue
        movable = [k for k in path if k not in fixed]
        if len(movable) < 2:
            continue
        center = points[path].mean(axis=0)
        delta = points[movable]-center
        # Reduce travel for owners whose final board had no spare turn.
        travel = min(.06, .035 + .01*max(0,room[i]))
        # Test expansion and contraction on the entire incident group.
        group = {i} | neighbors[i]
        baseline = {j:Polygon(points[paths[j]]) for j in group}
        trial = points.copy()
        for sign in (-1,1):
            trial[movable] = points[movable] + sign*travel*delta
            faces = {j:Polygon(trial[paths[j]]) for j in group}
            if any(not f.is_valid or f.exterior.is_ccw != baseline[j].exterior.is_ccw
                   or f.area < .87*baseline[j].area for j,f in faces.items()):
                continue
            gain = sum(cost(j,areas[j])-cost(j,areas[j]+faces[j].area-baseline[j].area)
                       for j in group)
            if gain > 0 and feasible(trial, group):
                moves.append((gain, i, group, movable, trial[movable]))
    result = points.copy()
    used = set()
    for _,i,group,nodes,coords in sorted(moves,key=lambda m:-m[0]):
        if used.isdisjoint(group):
            result[nodes] = coords
            used.update(group)
    print("Initial field owners", len(used), flush=True)
    return result

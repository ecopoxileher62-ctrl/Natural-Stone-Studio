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

def anchored_partition(data, profile, rules):
    """Alternative full partition from the accepted same-seed shared graph."""
    from shapely.geometry import LineString
    from regions import stone
    from shared_seam_runtime import seam_quality
    edges = data["edges"]
    style = data["style"]
    summary = data["joint_selection"]
    locked = {tuple(sorted(row["owners"])) for row in summary["shared_seam_unresolved"]}
    nodes, incident, neighbors = {}, defaultdict(list), defaultdict(set)
    fixed = set()
    for k,e in enumerate(edges):
        a,b = e["nodes"]
        nodes[a],nodes[b] = e["points"][0],e["points"][-1]
        owners = e["owners"]
        if len(owners)==1 or tuple(sorted(owners)) in locked:
            fixed.update((a,b))
        else:
            i,j = owners
            neighbors[i].add(j)
            neighbors[j].add(i)
        for i in owners:
            incident[i].append(k)
    def board(i, changes):
        return stone([LineString(changes.get(k, edges[k]["points"])) for k in incident[i]])
    base = {i:board(i,{}) for i in incident}
    areas = {i:b["face"].area for i,b in base.items()}
    peak = max(areas,key=areas.get)
    for k in incident[peak]:
        fixed.update(edges[k]["nodes"])
    by_node = defaultdict(set)
    for k,e in enumerate(edges):
        for v in e["nodes"]:
            by_node[v].add(k)
    pairs = [tuple(e["owners"]) for e in edges if len(e["owners"])==2]
    target = profile["median_adjacent_ratio"]
    def score(changes):
        r = np.array([changes.get(i,areas[i])/changes.get(j,areas[j]) for i,j in pairs])
        r = np.maximum(r,1/r)
        return (int(np.sum(r<=1.2)), abs(float(np.median(r))-target))
    original = score({})
    choices = []
    for i in sorted(areas):
        if len([j for j in neighbors[i] if max(areas[i],areas[j])<=1.2*min(areas[i],areas[j])]) < 2:
            continue
        movable = {v for k in incident[i] for v in edges[k]["nodes"]} - fixed
        if not movable:
            continue
        affected = sorted({k for v in movable for k in by_node[v]})
        group = {j for k in affected for j in edges[k]["owners"]}
        center = np.array(base[i]["face"].centroid.coords[0])
        for scale in (1.06,.94):
            shifted = {v:center+scale*(np.array(nodes[v])-center) for v in movable}
            changes = {}
            for k in affected:
                edge = edges[k]
                a,b = edge["nodes"]
                x,y = (np.asarray(shifted.get(v,nodes[v])) for v in (a,b))
                pts = np.array(edge["points"])
                u,v = pts[-1]-pts[0],y-x
                dot,cross = u@v, u[0]*v[1]-u[1]*v[0]
                q = (pts-pts[0])@np.array([[dot,cross],[-cross,dot]])/(u@u)+x
                q[0],q[-1] = x,y
                if not seam_quality.seam_metrics(q.tolist(),rules,style)["passed"]:
                    break
                changes[k] = q.tolist()
            else:
                changed = {}
                for j in group:
                    item = board(j,changes)
                    if item["hard"] or item["grade"] != base[j]["grade"] or item["face"].area >= areas[peak]:
                        break
                    changed[j] = item["face"].area
                else:
                    rank = score(changed)
                    if rank < original and rank[1] <= original[1]:
                        choices.append((rank, group, changes, changed))
    used, selected, updates = set(), {}, {}
    from regions import audit
    unit = np.sqrt(sum(areas.values())/len(areas))
    best = original
    for _,group,changes,changed in sorted(choices,key=lambda t:t[0]):
        if used.isdisjoint(group):
            rank = score(updates | changed)
            if rank < best and rank[1] <= best[1]:
                network = selected | changes
                if not audit([LineString(network.get(k,e["points"]))
                              for k,e in enumerate(edges)],unit)["ok"]:
                    continue
                selected.update(changes)
                updates.update(changed)
                used.update(group)
                best = rank
    if not selected:
        return None
    for k,points in selected.items():
        edges[k]["points"] = points
    summary["field_groups"] = dict(owners=sorted(used), before=original, after=best)
    # Restore the accepted source parameters, including contacts that
    # only moved in the competing layout. Never move CAD span corners.
    contacts = defaultdict(dict)
    for edge in edges:
        ref = edge.get("source_interval")
        if ref is not None:
            for node, t in zip(edge["nodes"],ref[1:]):
                contacts[node][ref[0]] = t
    slides = [dict(node=node,span=span,to=t) for node,refs in contacts.items()
              if len(refs)==1 for span,t in refs.items() if 0 < t < 1]
    summary["slides"] = slides
    return dict(edges=edges,slides=slides,summary=summary)

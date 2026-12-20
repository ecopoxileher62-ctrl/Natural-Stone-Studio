"""Additional shared-seam candidates in the desktop worker only."""
import numpy as np


def shoulders(original, rules):
    """Tangent shoulders with a quadratic bend and immutable endpoints."""
    a, b = np.asarray(original, dtype=float)[[0, -1]]
    d = b-a
    length = np.linalg.norm(d)
    if length <= 0:
        return
    normal = np.array([-d[1],d[0]])
    ratio = max(rules["min_bow_ratio"]*1.08, rules["bow_ratio_p50"]*.65)
    t = np.linspace(0,1,25)[:,None]
    # Retain local straight pieces, using the measured style bow.
    for centre, radius in ((.5,.48),(.5,.18),(.32,.18),(.68,.18),(.22,.2),(.78,.2)):
        for sign in (1,-1):
            vertex = a + centre*d + sign*ratio*normal/(1-radius)
            p = vertex + radius*(a-vertex)/centre
            q = vertex + radius*(b-vertex)/(1-centre)
            bend = (1-t)**2*p + 2*t*(1-t)*vertex + t**2*q
            yield dict(points=np.vstack((a,bend,b)), family="tangent_shoulders")

    # End bends share the contact's corner cluster. The middle section
    # stays tangent to both arcs, including at long eight-edge neighbours.
    for run in (.36,.28,.22,min(.46,120/length)):
        for sign in (1,-1):
            p = a + run*d
            q = b - run*d
            delta = sign*ratio*normal/(1-run)
            p, q = p+delta, q-delta
            arm = (q-p)*(.45*run/(1-2*run))
            first = (1-t)**2*a + 2*t*(1-t)*(p-arm) + t**2*p
            last = (1-t)**2*q + 2*t*(1-t)*(q+arm) + t**2*b
            yield dict(points=np.vstack((first,last)), family="opposing_shoulders")


def clean_edges(edges):
    # Remove only exact duplicate consecutive samples, never real vertices.
    result = []
    for e in edges:
        xy = np.asarray(e["points"])
        keep = np.r_[True, np.any(np.diff(xy, axis=0) != 0, axis=1)]
        result.append(e if keep.all() else dict(e, points=xy[keep].tolist()))
    return result


def resolve_local(edges, adj, unit, net, n, style, limits):
    """Before sliding contacts, try to satisfy adjacent owners on their
    current topology. Only accept a replacement after both owners pass.
    Recheck the complete CAD network in the original solver afterwards.
    """
    from collections import defaultdict
    from shapely.geometry import LineString
    from shared_seam_runtime import thresholds, seam_quality, _owner_is_valid
    import joint_select
    report = joint_select.layout_report(edges, adj, unit, net, n)
    if not report["violations"]:
        return edges, report
    incident = defaultdict(list)
    for j, edge in enumerate(edges):
        for i in edge["owners"]:
            incident[i].append(j)
    lines = [LineString(e["points"]) for e in edges]
    rules = thresholds(style)
    result = list(edges)
    for issue in report["violations"]:
        owner = issue["id"]
        if _owner_is_valid(lines,incident,owner,limits,net):
            continue
        for j in sorted(incident[owner], key=lambda t:-lines[t].length):
            e = result[j]
            if len(e["owners"]) != 2:
                continue
            old = lines[j]
            # The profile median controls the amount of transferable area.
            # Additional depth is computed from the measured width deficit.
            deficit = max(0., 200.-issue.get("width",200.))
            envelope = dict(rules)
            if deficit and issue.get("width"):
                area = sum(lines[t].length for t in incident[owner]) * deficit / 2
                envelope["bow_ratio_p50"] = min(.32,max(rules["bow_ratio_p50"],
                                                       3*area/old.length**2))
            for item in shoulders(e["points"], envelope):
                p = item["points"]
                if not seam_quality.seam_metrics(p,rules,style)["passed"]:
                    continue
                lines[j] = LineString(p)
                if all(_owner_is_valid(lines,incident,i,limits,net) for i in e["owners"]):
                    result[j] = dict(e,points=p.tolist())
                    break
                lines[j] = old
            else:
                continue
            break
    return result, None

def contact_plan(edges, curves, failing, original):
    """Include the short arc contacts of failed owners before unrelated walls."""
    from joint_select import arc_of
    plan = original(edges, curves)
    known = {tuple(row["nodes"]) for row in plan}
    interior = {node for e in edges if len(e["owners"]) == 2 for node in e["nodes"]}
    extra = []
    for edge in edges:
        ref = edge.get("source_interval")
        nodes = edge["nodes"]
        if not ref or not failing.intersection(edge["owners"]) or tuple(nodes) in known:
            continue
        movable = [(side, node) for side, node in enumerate(nodes) if node in interior]
        if not movable:
            continue
        span, a, b = ref
        extra.append(dict(nodes=list(nodes), owners=edge["owners"], span=span,
                          interval=[min(a,b), max(a,b)], arc_mm=arc_of(curves[span],a,b),
                          movable=movable))
    return extra + plan


def profile_arcs(original, rules):
    """Single smooth bends with measured style depth and no extra corners."""
    a, b = np.asarray(original, dtype=float)[[0,-1]]
    d = b-a
    normal = np.array([-d[1], d[0]])
    t = np.linspace(0., 1., 49)[:, None]
    for skew in (0., .55, -.55):
        bend = 4*t*(1-t)*(1+skew*(2*t-1))
        bend /= bend.max()
        # Try the measured median first. A long board already at its edge
        # limit can accommodate the shallower bows in its registered range.
        for ratio in (rules["bow_ratio_p50"], rules["min_bow_ratio"] * 1.01,
                      (rules["min_bow_ratio"] + rules["bow_ratio_p50"]) / 2):
            for sign in (1, -1):
                points = a + t*d + sign*ratio*bend*normal
                points[[0,-1]] = a, b
                yield dict(points=points, family="profile_arc")



def separate_interior(points, adj, unit):
    """Clear interior triple points after the native wall contacts are projected."""
    from collections import Counter
    from scipy.spatial import cKDTree
    degree = Counter(k for edge in adj for k in edge)
    walls = {k for edge, owners in adj.items() if len(owners) == 1 for k in edge}
    nodes = sorted(k for k in degree if degree[k] == 3)
    if len(nodes) < 2:
        return
    target = .462 * unit
    for _ in range(8):
        changed = False
        for a, b in sorted(cKDTree(points[nodes]).query_pairs(target)):
            i, j = nodes[a], nodes[b]
            movable = int(i not in walls) + int(j not in walls)
            delta = points[j] - points[i]
            length = np.linalg.norm(delta)
            if not movable or not 0 < length < target - 1e-7:
                continue
            shift = delta * ((target-length)/(length*movable))
            if i not in walls:
                points[i] -= shift
            if j not in walls:
                points[j] += shift
            changed = True
        if not changed:
            break

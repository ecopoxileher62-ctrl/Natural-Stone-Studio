"""Additional shared-seam candidates in the desktop worker only."""
import numpy as np


def compound_bows(points, rules):
    """Join short end bends to a central quadratic with tangent straight runs."""
    a, b = np.asarray(points)[[0, -1]]
    chord = b - a
    length = np.linalg.norm(chord)
    if length <= 0:
        return
    normal = np.array([-chord[1], chord[0]])
    t = np.linspace(0., 1., 25)[:, None]
    def bend(u, v, w):
        return (1-t)**2*u + 2*t*(1-t)*v + t**2*w

    for side in (1, -1):
        for offset in (.0, .08, -.08):
            centre = .5 + offset
            reach = min(.21, 118 / length)
            radius = min(.12, 56 / length)
            for sign in (1, -1):
                peak = a + centre*chord + side * rules["bow_ratio_p50"] * normal
                left = a + reach * chord + sign * .012 * normal
                right = b - reach * chord + sign * .012 * normal
                first = (peak - left) / (centre - reach)
                last = (right - peak) / (1 - reach - centre)
                start = bend(a, left - .5*reach*first, left)
                middle = bend(peak - radius*first, peak, peak + radius*last)
                end = bend(right, right + .5*reach*last, b)
                yield dict(points=np.vstack((start, middle, end)), family="compound_bow")


def shoulders(original, rules):
    """Tangent shoulders with a quadratic bend and immutable endpoints."""
    a, b = np.asarray(original, dtype=float)[[0, -1]]
    d = b-a
    length = np.linalg.norm(d)
    if length <= 0:
        return
    normal = np.array([-d[1],d[0]])
    import os as _os
    _bowk = float(_os.environ.get("NSS_SEAM_BOW_FACTOR", "0"))
    _factor = _bowk if _bowk > 0 else .65
    ratio = max(rules["min_bow_ratio"]*1.08, rules["bow_ratio_p50"]*_factor)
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

def boundary_plan(edges, curves, *, original, failing=None):
    """Only slide contacts interior to one CAD span, never its fixed junctions."""
    from collections import defaultdict
    spans = defaultdict(list)
    for edge in edges:
        ref = edge.get("source_interval")
        if ref:
            for node in edge["nodes"]:
                spans[node].append(ref[0])
    rows = (original(edges, curves) if failing is None else
            contact_plan(edges, curves, failing, original))
    # Keep offender records for diagnostics. Each endpoint parameter must
    # be meaningful on both incident edges during contour reconstruction.
    return [dict(row, movable=[(side, node) for side, node in row["movable"]
                               if spans[node] == [row["span"], row["span"]]])
            for row in rows]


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


def profile_arcs(original, rules, *, skews=(0., .55, -.55)):
    """Single smooth bends with measured style depth and no extra corners."""
    a, b = np.asarray(original, dtype=float)[[0,-1]]
    d = b-a
    normal = np.array([-d[1], d[0]])
    t = np.linspace(0., 1., 49)[:, None]
    baseline = a + t*d
    for skew in skews:
        bend = 4*t*(1-t)*(1+skew*(2*t-1))
        bend /= bend.max()
        # Try the measured median first. A long board already at its edge
        # limit can accommodate the shallower bows in its registered range.
        for ratio in (rules["bow_ratio_p50"], rules["min_bow_ratio"] * 1.01,
                      (rules["min_bow_ratio"] + rules["bow_ratio_p50"]) / 2):
            for sign in (1, -1):
                points = baseline + sign*ratio*bend*normal
                points[[0,-1]] = a, b
                yield dict(points=points, family="profile_arc")



def separate_rim_contacts(points, adj, curves, refs, origin, unit):
    """Slide trapped contacts on one native span, preserving all rim intervals."""
    from collections import defaultdict
    from scipy.spatial import cKDTree
    from junctions import SHORT, ALIGNED
    walls = defaultdict(list)
    for edge in refs:
        for node in edge:
            walls[node].append(edge)
    nodes = sorted({n for edge, owners in adj.items() if len(owners)==2 for n in edge})
    if len(nodes)<2:
        return 0
    junctions = set(nodes)
    pairs = sorted(cKDTree(points[nodes]).query_pairs(SHORT*unit))
    moved = 0
    for index in sorted({i for pair in pairs for i in pair}):
        node = nodes[index]
        if len(walls[node])!=2:
            continue
        others = points[nodes[:index]+nodes[index+1:]]
        limit = SHORT*unit
        if np.linalg.norm(others-points[node],axis=1).min()>limit:
            continue
        span = refs[walls[node][0]][0]
        if any(refs[e][0]!=span for e in walls[node]):
            continue
        chains = []
        for first in walls[node]:
            chain = []
            edge, current = first, node
            while True:
                side = edge.index(current)
                end = edge[1-side]
                chain.append((edge,side))
                if end in junctions or len(walls[end])!=2:
                    break
                following = next(e for e in walls[end] if e!=edge)
                if refs[following][0]!=span or following==first:
                    break
                current,edge = end,following
            chains.append(chain)
        # Periodic curves may wrap from the last parameter back to the
        # first. Never interpolate across that discontinuity.
        if any(refs[a][2-i] != refs[c][1+j] for chain in chains
               for (a,i),(c,j) in zip(chain,chain[1:])):
            continue
        if refs[chains[0][0][0]][1+chains[0][0][1]] != refs[chains[1][0][0]][1+chains[1][0][1]]:
            continue
        if max(map(len,chains))==1:
            continue
        def bound(chain):
            e,k=chain[-1]
            return refs[e][2-k]
        left,right=sorted(map(bound,chains))
        e,k=chains[0][0]
        old=refs[e][1+k]
        if not left<old<right:
            continue
        # Sampling knots are not CAD corners. Move them monotonically only
        # along their own source span, stopping at the next real junction.
        target=(ALIGNED+.012)*unit
        curve=curves[span]
        options=np.linspace(left+.05*(old-left),right-.05*(right-old),101)
        xy=np.asarray([curve.at(t)-origin for t in options])
        gaps=cKDTree(others).query(xy)[0]
        possible=np.flatnonzero(gaps>limit)
        if not len(possible):
            continue
        best=min(possible,key=lambda i:(max(0.,target-gaps[i]),abs(options[i]-old)))
        value=float(options[best])
        for chain in chains:
            stop=bound(chain)
            for edge,side in chain:
                _,a,z=refs[edge]
                def remap(t):
                    if t==stop:
                        return t
                    if t==old:
                        return value
                    return value+(t-old)*(stop-value)/(stop-old)
                refs[edge]=[span,remap(a),remap(z)]
                for k,n in enumerate(edge):
                    if n==node or n not in junctions and refs[edge][1+k]!=stop:
                        points[n]=curve.at(refs[edge][1+k])-origin
        moved+=1
    return moved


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


def coordinate_shared_nodes(edges, unresolved, rules, net, limits, unit, progress=None):
    """Move an interior triple point together with its three shared seams.

    A candidate must repair the target seam without introducing new seam
    failures. The three incident stones and the unchanged whole-network
    junction audit must pass before any of the edited lines are committed.
    """
    from collections import defaultdict
    from itertools import chain
    from shapely.geometry import LineString
    from junctions import audit
    from shared_seam_runtime import _owner_is_valid, seam_quality

    output = list(edges)
    lines = [LineString(edge["points"]) for edge in edges]
    incident = defaultdict(list)
    arms = defaultdict(list)
    for i, edge in enumerate(edges):
        for owner in edge["owners"]:
            incident[owner].append(i)
        for node in edge["nodes"]:
            arms[node].append(i)

    remaining = {item["edge"]: item for item in unresolved}
    changes = []

    def measure(points):
        return seam_quality.seam_metrics(points, rules, "B")

    def at_node(index, node, shift):
        edge = output[index]
        points = np.asarray(edge["points"], dtype=float)
        distance = np.r_[0., np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))]
        weight = distance / distance[-1]
        if edge["nodes"][0] == node:
            weight = 1. - weight
        # Smooth deformation leaves the opposite endpoint exact.
        return points + (weight**2 * (3. - 2. * weight))[:, None] * shift

    def search(index):
        edge = output[index]
        before = measure(edge["points"])
        for node in edge["nodes"]:
            neighbours = arms[node]
            if len(neighbours) != 3 or any(
                len(output[i]["owners"]) != 2 or output[i].get("source_interval") is not None
                for i in neighbours
            ):
                continue
            side = edge["nodes"].index(node)
            a, b = np.asarray(edge["points"])[[0, -1]][[side, 1-side]]
            axis = b - a
            length = np.linalg.norm(axis)
            if not length:
                continue
            axis /= length
            normal = np.array([-axis[1], axis[0]])
            # Test shortening and changing the approach angle of the seam.
            step = min(.07 * unit, .12 * length)
            owners = edge["owners"]
            opposite = sorted({owner for i in neighbours for owner in output[i]["owners"]}
                              .difference(owners))
            originals = {i: lines[i] for i in neighbours}
            for direction in (axis, axis+normal, axis-normal):
                shift = step * direction
                trial = {i: at_node(i, node, shift) for i in neighbours}
                other = {i: measure(points) for i, points in trial.items() if i != index}
                if any(not metrics["passed"] and i not in remaining for i, metrics in other.items()):
                    continue
                for i in other:
                    lines[i] = LineString(trial[i])
                # The third stone does not own the target seam. If its
                # ring fails, none of this shift's target curves can help.
                if not all(_owner_is_valid(lines, incident, owner, limits, net) for owner in opposite):
                    for i in other:
                        lines[i] = originals[i]
                    continue
                points = trial[index]
                candidates = chain((points,), (item["points"] for item in
                                               profile_arcs(points, rules, skews=(0.,))))
                for candidate in candidates:
                    if not measure(candidate)["passed"]:
                        continue
                    lines[index] = LineString(candidate)
                    if not all(_owner_is_valid(lines, incident, owner, limits, net) for owner in owners):
                        continue
                    if audit(lines, unit)["ok"]:
                        trial[index] = candidate
                        return node, trial, other, before
                for i, line in originals.items():
                    lines[i] = line
        return None

    # The node deformation targets a long straight run in an otherwise
    # registered seam. Pure straight and low-bow seams need a compatible
    # layout opening for a new curve, rather than perturbing a valid node.
    candidates = [index for index, item in remaining.items()
                  if item["failures"] == ["LONG_STRAIGHT_RUN"]]
    for count, index in enumerate(candidates):
        if index not in remaining:
            continue
        if progress and count % 16 == 0:
            progress(f"共享节点协调（{count}/{len(candidates)}）")
        found = search(index)
        if found is None:
            continue
        node, trial, other, before = found
        for i, points in trial.items():
            output[i] = dict(output[i], points=points.tolist())
        del remaining[index]
        for i, metrics in other.items():
            if i not in remaining:
                continue
            if metrics["passed"]:
                del remaining[i]
            else:
                remaining[i] = dict(remaining[i], start_mm=output[i]["points"][0],
                                    failures=metrics["failures"],
                                    straight_run_mm=metrics["straight_run"]["length_mm"],
                                    straight_run_limit_mm=metrics["straight_run_limit_mm"],
                                    bow_ratio=metrics["bow"]["bow_ratio"])
        changes.append(dict(edge=index, owners=output[index]["owners"], node=node,
                            start=output[index]["points"][0], before=before["failures"],
                            family="shared_node", neighbours=list(trial)))
    unresolved[:] = list(remaining.values())
    return output, changes


def reuse_adjacent_seam_shapes(edges, unresolved, rules, net, limits, unit, *, style, whole_region=False):
    """Test same-field seam shapes from the immediate owners of a failed seam."""
    from collections import Counter, defaultdict
    import regions
    from grade_bands import evaluate_area_share
    from shapely.geometry import LineString
    from junctions import audit
    from shared_seam_runtime import _owner_is_valid, seam_quality

    output = list(edges)
    lines = [LineString(edge["points"]) for edge in edges]
    incident = defaultdict(list)
    for i, edge in enumerate(edges):
        for owner in edge["owners"]:
            incident[owner].append(i)
    def grade_area(owner):
        state = regions.stone([lines[j] for j in incident[owner]])
        return str(state["grade"]), state["face"].area

    # Preserve area acceptance where the incoming region already passes.
    # Track the two edited owners only once a candidate clears geometry.
    try:
        stone_areas = {owner: grade_area(owner) for owner in incident}
    except (ValueError, AssertionError):
        return output, []
    totals = Counter()
    for grade, area in stone_areas.values():
        totals[grade] += area
    total_area = sum(totals.values())

    def passes(shares):
        return evaluate_area_share({key: area / total_area for key, area in shares.items()})["passed"]

    preserve_area_pass = passes(totals)
    rejected = {item["edge"] for item in unresolved}
    originals = {}
    midpoints = {}
    for i, edge in enumerate(edges):
        if i in rejected or len(edge["owners"]) != 2:
            continue
        points = np.asarray(edge["points"])
        start, end = points[[0, -1]]
        delta = end - start
        length = np.linalg.norm(delta)
        if length:
            axis = delta / length
            normal = np.array([-axis[1], axis[0]])
            originals[i] = (length, ((points - start) @ np.array([axis, normal]).T) / length)
            midpoints[i] = (start + end) / 2

    from scipy.spatial import cKDTree
    donor_ids = list(midpoints)
    tree = cKDTree([midpoints[i] for i in donor_ids]) if donor_ids else None
    changes = []
    for item in unresolved:
        i = item["edge"]
        edge = output[i]
        if edge.get("source_interval") is not None:
            continue
        start, end = np.asarray(edge["points"])[[0, -1]]
        delta = end - start
        length = np.linalg.norm(delta)
        if not length:
            continue
        normal = np.array([-delta[1], delta[0]])
        neighbours = {j for owner in edge["owners"] for j in incident[owner] if j in originals}
        ordered = sorted(neighbours, key=lambda j: (abs(np.log(originals[j][0] / length)), j))
        if tree is not None:
            near = tree.query_ball_point((start + end) / 2, 2 * unit)
            extra = sorted((donor_ids[k] for k in near if donor_ids[k] not in neighbours),
                           key=lambda j: (abs(np.log(originals[j][0] / length)), j))
            ordered.extend(extra[:6])
        if whole_region:
            # The opposite side of a hole may carry the only compatible
            # short curve. Never borrow outside this real generated region.
            seen = set(ordered)
            ordered.extend(sorted((j for j in originals if j not in seen),
                                  key=lambda j: (abs(np.log(originals[j][0]/length)),j)))
        previous = lines[i]
        for j in ordered:
            template = originals[j][1]
            reverse = 1. - template[::-1, 0]
            # Try both directions across the chord, on either side.
            variants = ((template[:, 0], template[:, 1]),
                        (template[:, 0], -template[:, 1]),
                        (reverse, template[::-1, 1]),
                        (reverse, -template[::-1, 1]))
            for parallel, transverse in variants:
                candidate = start + np.outer(parallel, delta) + np.outer(transverse, normal)
                candidate[[0, -1]] = start, end
                if not seam_quality.seam_metrics(candidate, rules, style)["passed"]:
                    continue
                lines[i] = LineString(candidate)
                if not all(_owner_is_valid(lines, incident, owner, limits, net)
                           for owner in edge["owners"]) or not audit(lines, unit)["ok"]:
                    lines[i] = previous
                    continue
                modified = {owner: grade_area(owner) for owner in edge["owners"]}
                next_totals = totals.copy()
                for owner, (grade, area) in modified.items():
                    old_grade, old_area = stone_areas[owner]
                    next_totals[old_grade] -= old_area
                    next_totals[grade] += area
                if preserve_area_pass and not passes(next_totals):
                    lines[i] = previous
                    continue
                totals = next_totals
                stone_areas.update(modified)
                output[i] = dict(edge, points=candidate.tolist())
                rejected.remove(i)
                changes.append(dict(edge=i, owners=edge["owners"], start=start.tolist(),
                                    before=item["failures"], family="adjacent_shape",
                                    donor=j))
                break
            if i not in rejected:
                break
    unresolved[:] = [item for item in unresolved if item["edge"] in rejected]
    return output, changes


def _bow_candidates(edge, rules):
    """Sparse bows for the target seam, cheapest corner cost first."""
    import numpy as np
    start = np.asarray(edge["points"])[0]
    end = np.asarray(edge["points"])[-1]
    delta = end - start
    length = float(np.linalg.norm(delta))
    if length <= 1e-6:
        return []
    normal = np.array([-delta[1], delta[0]]) / length
    ratio = rules["min_bow_ratio"]
    layouts = {3: ([0.0, 0.5, 1.0],),
               4: ([0.0, 0.34, 0.66, 1.0], [0.0, 0.45, 0.55, 1.0],
                   [0.0, 0.2, 0.7, 1.0]),
               5: ([0.0, 0.25, 0.5, 0.75, 1.0],),
               6: ([0.0, 0.2, 0.4, 0.6, 0.8, 1.0],),
               7: ([0.0, 0.12, 0.3, 0.5, 0.68, 0.85, 1.0],
                   [0.0, 0.15, 0.35, 0.55, 0.72, 0.88, 1.0])}
    candidates = []
    for points_count, variants in layouts.items():
        for positions in variants:
            for factor in (1.05, 1.6, 2.5):
                bow = factor * ratio * length
                shape = np.array([
                    start + t * delta + bow * np.sin(np.pi * t) * normal
                    for t in positions])
                shape[0] = start
                shape[-1] = end
                candidates.append((points_count, positions, factor, shape))
    return candidates

def _passing_bows(edge, rules, style):
    from shared_seam_runtime import seam_quality
    bows = []
    for item in _bow_candidates(edge, rules):
        m = seam_quality.seam_metrics(item[3], rules, style)
        if m["passed"]:
            bows.append((*item, abs(m["bow"]["bow_ratio"] - rules["bow_ratio_p50"])))
    return bows


def _partner_options(owner, target, base_state, output, incident, lines, rules, style, limits, net):
    """Reshapes of one owner seam that free a corner cluster.

    A partner is only used when the reshape does not create a new
    deviation: either the seam already failed the curvature rule, or the
    reshaped seam still passes it. The number of clusters the reshape
    frees is recorded so a long seam can ask for more than one.
    """
    import numpy as np
    from shapely.geometry import LineString
    from shared_seam_runtime import _owner_shape, _owner_is_valid, seam_quality

    def corners(o):
        try:
            return _owner_shape(tuple(lines[j] for j in incident[o]))[1]
        except (ValueError, AssertionError, KeyError):
            return -1

    options = []
    base_count = corners(owner)
    for index in incident[owner]:
        if index == target or len(output[index]["owners"]) != 2:
            continue
        points = np.asarray(output[index]["points"])
        if len(points) < 3:
            continue
        other = [o for o in output[index]["owners"] if o != owner][0]
        delta = points[-1] - points[0]
        length = float(np.linalg.norm(delta))
        shapes = {"straight": np.array([points[0], points[-1]])}
        if length > 1e-6:
            normal = np.array([-delta[1], delta[0]]) / length
            bow = max(rules["min_bow_ratio"] * length * 1.05, 1.0)
            shapes["thin_bow"] = np.array(
                [points[0], (points[0] + points[-1]) / 2 + bow * normal, points[-1]])
        previous = base_state[index]
        if previous["passed"]:
            # Keep an already compliant curve's shape. A two-segment
            # substitute can read as a corner even when its bow passes.
            shapes = {f"curve_{candidate}": row["points"]
                      for candidate, row in enumerate(profile_arcs(points, rules, skews=(0.,)))
                      }
        for kind, shape in shapes.items():
            saved = lines[index]
            lines[index] = LineString(shape.tolist())
            count_now = corners(owner)
            if 0 <= count_now < 8 and _owner_is_valid(lines, incident, other, limits, net):
                current = seam_quality.seam_metrics(lines[index].coords, rules, style)
                if not previous["passed"] or (
                    current["passed"] and
                    current["bow"]["bow_ratio"] >= min(previous["bow"]["bow_ratio"],
                                                      rules["bow_ratio_p50"])
                ):
                    options.append((index, kind, shape, base_count - count_now))
            lines[index] = saved
    return options

def _junction_gate(unit):
    """Reuse only facts proved on a previously passing entire layout.

    junctions.audit computes its node directions from endpoint chords.
    With both ordered endpoints unchanged, spacing, valence and alignment
    stay identical. Recheck every changed curve and all pairs touching it.
    """
    from junctions import audit
    from shapely import STRtree
    import numpy as np

    previous = None

    def passes(lines):
        nonlocal previous
        changed = []
        if previous is not None and len(previous) == len(lines):
            for i, (a, b) in enumerate(zip(previous, lines)):
                if a is b or a == b:
                    continue
                if (a.is_empty or b.is_empty or a.coords[0] != b.coords[0]
                        or a.coords[-1] != b.coords[-1]):
                    break
                changed.append(i)
            else:
                tree = STRtree(lines)
                for i in changed:
                    line = lines[i]
                    xy = np.array(line.coords)
                    if (not line.is_simple or not line.length or
                            np.any(np.linalg.norm(np.diff(xy, axis=0), axis=1) == 0)):
                        return False
                    for j in tree.query(line, predicate="intersects"):
                        if i == j:
                            continue
                        a, b = lines[min(i, j)], lines[max(i, j)]
                        hit = a.intersection(b)
                        if (hit.geom_type != "Point" or
                                hit.coords[0] not in (a.coords[0], a.coords[-1]) or
                                hit.coords[0] not in (b.coords[0], b.coords[-1])):
                            return False
                previous = tuple(lines)
                return True
        if not audit(lines, unit)["ok"]:
            return False
        previous = tuple(lines)
        return True

    return passes


def repair_narrow_seams(edges, unresolved, rules, net, limits, unit, *, style, pool=None):
    """Curve a failing seam by first freeing a corner cluster on its owners.

    A seam that still fails the registered curvature rule is often a straight
    run between two stones that already use the full eight effective edges.
    Adding a curve to such a seam pushes its owners to nine or ten edges, so
    the curve is refused even though it is the only thing that can fix the
    seam. The corner budget has to be freed first: one of the owner's other
    internal seams is reshaped into a shape that keeps its own two endpoints
    but no longer adds a corner cluster to that stone. The failing seam is
    then curved with as few interior vertices as the seam rule allows, so the
    corners it adds stay inside the budget that was freed.

    A partner seam is only used when it is already a deviation or when the
    reshaped seam still passes its own rule, so the number of deviations
    never grows. Both owners of every touched seam must stay valid stones and
    the junction audit must stay clean, otherwise nothing is changed.
    """
    from collections import defaultdict
    import numpy as np
    from shapely.geometry import LineString
    from junctions import audit
    from shared_seam_runtime import seam_quality

    junction_ok = _junction_gate(unit)
    output = [dict(edge) for edge in edges]
    lines = [LineString(edge["points"]) for edge in output]
    incident = defaultdict(list)
    for index, edge in enumerate(output):
        for owner in edge["owners"]:
            incident[owner].append(index)

    from functools import lru_cache
    from shared_seam_runtime import _owner_is_valid

    def ring(owner):
        return tuple(lines[j] for j in incident[owner])

    @lru_cache(maxsize=4096)
    def checked(parts):
        return _owner_is_valid(parts, {0: range(len(parts))}, 0, limits, net)

    def valid(owner):
        return checked(ring(owner))

    @lru_cache(maxsize=4096)
    def measure(line):
        return seam_quality.seam_metrics(line.coords, rules, style)

    def metrics(index):
        return measure(lines[index])

    def bow_error(measurement):
        return abs(measurement["bow"]["bow_ratio"] - rules["bow_ratio_p50"])

    def owner_of(index):
        return list(output[index]["owners"])

    # Concurrent measurements depend only on immutable endpoints and
    # registered rules. Owner checks and edits stay in the original order.
    pending = {}
    if pool is not None and len(unresolved) >= 32:
        for entry in unresolved:
            j = entry["edge"]
            pts = output[j]["points"]
            pending[j] = (pts[0], pts[-1], pool.submit(_passing_bows, output[j], rules, style))

    rejected = {item["edge"] for item in unresolved}
    changes = []
    base_state = {i: metrics(i) for i, e in enumerate(output) if len(e["owners"]) == 2}
    # Each partner depends on this owner and the other side of each
    # incident seam. Changes replace entire edge records, never mutate them.
    # Keep the records alive and check identity before using a prediction.
    targets = defaultdict(set)
    for j in rejected:
        for owner in owner_of(j):
            targets[owner].add(j)
    forecasts = {}

    def snapshot(owner, executor=None):
        adjacent = {o for j in incident[owner] for o in owner_of(j)}
        local = {o: incident[o] for o in adjacent}
        records = {j: output[j] for o in adjacent for j in incident[o]}
        skip = next(iter(targets[owner])) if len(targets[owner]) == 1 else None
        args = (owner, skip, {j: base_state[j] for j in incident[owner] if j in base_state},
                records, local, {j: lines[j] for j in records}, rules, style, limits, net)
        if executor is not None:
            return records, executor.submit(_partner_options, *args)
        return records, _partner_options(*args)

    if pool is not None and len(unresolved) >= 32:
        for owner in targets:
            forecasts[owner] = snapshot(owner, pool)

    def partners(owner, target):
        records, options = forecasts.get(owner, ({}, None))
        if options is None or any(output[j] is not record for j, record in records.items()):
            records, options = snapshot(owner)
        elif not isinstance(options, list):
            options = options.result()
        forecasts[owner] = records, options
        return [row for row in options if row[0] != target]

    for item in list(unresolved):
        target = item["edge"]
        if target not in rejected:
            continue
        owners = owner_of(target)
        options = {}
        for owner in owners:
            found = partners(owner, target)
            # A partner that already fails does not add a deviation when it is
            # reshaped, so those come first.
            found.sort(key=lambda item: (base_state[item[0]]["passed"], item[0]))
            options[owner] = found[:6]
        accepted = None
        import itertools
        # Only the bows that satisfy the registered rule can be used, so the
        # search never spends a measurement on a shape that cannot pass.
        task = pending.pop(target, None)
        pts = output[target]["points"]
        if task and np.array_equal(task[:2], [pts[0], pts[-1]]):
            bows = task[2].result()
        else:
            bows = _passing_bows(output[target], rules, style)
        if not bows:
            continue
        # Within the same corner budget, try the most style-typical bow first.
        bows.sort(key=lambda item: (item[0], item[4]))
        # A long seam needs more than one corner cluster freed on an owner.
        # The search tries the cheap case first: one partner per owner, then
        # two, then three, so a field with many failing seams stays affordable.
        pools = []
        for owner in owners:
            found = [item for item in options[owner] if item is not None]
            pools.append([()] + [(item,) for item in found[:3]])
        tried = set()
        for round_index in (1, 2, 3):
            if accepted:
                break
            if round_index == 2:
                pools = []
                for owner in owners:
                    found = [item for item in options[owner] if item is not None]
                    pool = [()] + [(item,) for item in found[:3]]
                    pool += [tuple(pair) for pair in itertools.combinations(found[:3], 2)]
                    pools.append(pool)
            if round_index == 3:
                pools = []
                for owner in owners:
                    found = [item for item in options[owner] if item is not None]
                    pool = [()] + [(item,) for item in found[:3]]
                    pool += [tuple(pair) for pair in itertools.combinations(found[:3], 2)]
                    pool += [tuple(triple) for triple in itertools.combinations(found[:3], 3)]
                    pools.append(pool)
            for combo in itertools.product(*pools):
                combo = tuple(item for group in combo for item in group)
                if not combo:
                    continue
                used = {item[0] for item in combo}
                key = tuple(sorted((index, kind) for index, kind, *_ in combo))
                if len(used) != len(combo) or key in tried:
                    continue
                tried.add(key)
                saved = {index: lines[index] for index in used}
                for index, kind, partner_shape, freed in combo:
                    lines[index] = LineString(partner_shape.tolist())
                # Keep the zone's total bow closer to its registered
                # style even when a previously failing partner is reshaped.
                repair_edges = used | {target}
                expected_error = sum(bow_error(base_state[i]) for i in sorted(repair_edges))
                partner_error = sum(bow_error(metrics(i)) for i in sorted(used))
                for points_count, positions, factor, shape, error in bows:
                    if partner_error + error > expected_error + 1e-12:
                        continue
                    lines[target] = LineString(shape.tolist())
                    affected = {owner for i in used | {target} for owner in output[i]["owners"]}
                    if not all(valid(owner) for owner in sorted(affected)) or not junction_ok(lines):
                        continue
                    accepted = (points_count, positions, factor, combo)
                    break
                for index, line in saved.items():
                    lines[index] = line
                lines[target] = LineString(output[target]["points"])
                if accepted:
                    break
        if not accepted:
            continue
        points_count, positions, factor, combo = accepted
        for index, kind, partner_shape, freed in combo:
            output[index] = dict(output[index], points=partner_shape.tolist())
            lines[index] = LineString(partner_shape.tolist())
        shape = None
        for count_now, positions_now, factor_now, candidate in _bow_candidates(output[target], rules):
            if (count_now, positions_now, factor_now) == (points_count, positions, factor):
                shape = candidate
                break
        if shape is None:
            continue
        output[target] = dict(output[target], points=shape.tolist())
        lines[target] = LineString(shape.tolist())
        for index in {item[0] for item in combo} | {target}:
            base_state[index] = metrics(index)
            if base_state[index]["passed"]:
                rejected.discard(index)
        changes.append(dict(edge=target, owners=owners,
                            family="corner_budget_repair",
                            bow_vertices=points_count, bow_factor=factor,
                            partners=[[item[0], item[1]] for item in combo]))
    # A later partner edit may open a curve that previously failed on
    # one of its owners. Recheck against the completed shared geometry.
    if style == "B":
        from itertools import chain

        for item in unresolved:
            index = item["edge"]
            edge = output[index]
            if index not in rejected or edge.get("source_interval") is not None:
                continue
            previous = lines[index]
            candidates = chain(profile_arcs(edge["points"], rules),
                               shoulders(edge["points"], rules),
                               compound_bows(edge["points"], rules))
            for candidate in candidates:
                points = candidate["points"]
                if not seam_quality.seam_metrics(points, rules, style)["passed"]:
                    continue
                lines[index] = LineString(points)
                if all(valid(owner) for owner in edge["owners"]) and audit(lines, unit)["ok"]:
                    output[index] = dict(edge, points=points.tolist())
                    rejected.remove(index)
                    changes.append(dict(edge=index, owners=edge["owners"],
                                        family=candidate["family"] if candidate["family"] == "compound_bow" else "post_partner_curve"))
                    break
                lines[index] = previous
    for item in unresolved:
        if item["edge"] in rejected:
            current = base_state[item["edge"]]
            item.update(failures=current["failures"], straight_run_mm=current["straight_run"]["length_mm"],
                        straight_run_limit_mm=current["straight_run_limit_mm"],
                        bow_ratio=current["bow"]["bow_ratio"])
    unresolved[:] = [item for item in unresolved if item["edge"] in rejected]
    if changes and not audit(lines, unit)["ok"]:
        raise ValueError("Final corner repair junction audit failed")
    return output, changes

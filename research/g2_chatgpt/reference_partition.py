"""Restore the locked G0 layout inputs in the live CAD worker."""
from unittest.mock import patch

import numpy as np
from shapely.geometry import Polygon


def rectangle_cells(centres, power, size):
    """G0 clip order, with the same conservative distance bound as power_cells."""
    from field_generator import clip
    w, h = size
    planes = ((centres**2).sum(axis=1)-power)/2
    maximum = max(power)
    guard = 1e-7 * max(1., w, h, np.sqrt(abs(maximum)))
    result = []
    for i, (x, y) in enumerate(centres):
        poly = [(0., 0.), (w, 0.), (w, h), (0., h)]
        distances = ((centres-centres[i])**2).sum(axis=1)
        for k, j in enumerate(np.argsort(distances)[1:]):
            if not poly:
                break
            if k and k % 8 == 0:
                r = max(np.hypot(a-x, b-y) for a, b in poly)
                if np.sqrt(distances[j]) > r + np.sqrt(r*r + (maximum-power[i])) + guard:
                    break
            dx, dy = centres[j]-centres[i]
            poly = clip(poly, float(dx), float(dy), float(planes[j]-planes[i]))
        result.append(Polygon(poly))
    return result


def _style_of(profile):
    """The registered style key of a profile, read from the frozen catalogue."""
    import json
    from pathlib import Path
    catalogue = Path(__file__).resolve().parents[2] / "development/records/G0-FIVE-JUNCTIONS/profiles.json"
    try:
        profiles = json.loads(catalogue.read_bytes())
    except (OSError, ValueError):
        return None
    digest = profile.get("sha256") if isinstance(profile, dict) else None
    for key, value in profiles.items():
        if isinstance(value, dict) and value.get("sha256") == digest:
            return key
    return None


def partition(domain, n, seed, profile, deadline, live, *, corner_exchange=False):
    import field_generator as field
    from field_balance import constrain
    x, y, w, h = domain.bounds
    unit = np.sqrt(domain.area/n)
    style = _style_of(profile)
    # Only a four-segment, axis-aligned rectangle can use the G0 side locks.
    # Extra wall vertices have CAD identities even when they are collinear.
    if (x == y == 0 and not domain.interiors and len(domain.exterior.coords) == 5
            and domain.equals(domain.envelope) and min(w, h) > .32*1.105*unit):
        balance = field.balance

        def guarded_balance(centres, power, goal, size, iterations):
            try:
                return balance(centres, power, goal, size, iterations)
            except ValueError as error:
                if str(error) != 'empty region in capacity solve' or not np.any(power):
                    raise
                # Recentring can make yesterday's weights collapse a small
                # B cell. Restart this solve, retaining sites, areas and seed.
                return balance(centres, np.zeros_like(power), goal, size, iterations)

        def solve_initial(max_degree=None):
            from reference_arc_layout import interleave_targets

            distribution = field.distribution

            def allocate(cells, profile, rng):
                goal = distribution(cells, profile, rng)
                if max_degree is not None:
                    _, graph = field.graph(cells)
                    goal = interleave_targets(goal, graph, max_degree)
                return goal

            with patch.object(field, 'cells', rectangle_cells), patch.object(
                    field, 'balance', guarded_balance), patch.object(field, 'distribution', allocate):
                pts, adj, target = field.layout(w, h, n, profile, np.random.default_rng(seed))
            pts, adj = open_corner_triangles(pts, adj, unit, n)
            pts, adj = balance_degrees(pts, adj, unit, n, style)
            fitted = field.adjust(pts.copy(), adj, w, h, unit, profile)
            pts = preserve_rings(pts, fitted, adj, n)
            pts, _ = constrain(pts, adj, w, h, target, unit)
            return pts, adj, target

        pts, adj, target = solve_initial()
        if style == "B" and unit > 4 * 140:
            from reference_arc_layout import score_layout, relieve_arc_conflicts
            baseline_trace = {}
            baseline = score_layout(pts, adj, target, trace=baseline_trace)
            try:
                trial = solve_initial(7)
            except ValueError as error:
                if str(error) != 'empty region in capacity solve':
                    raise
            else:
                trial_trace = {}
                metrics = score_layout(*trial, trace=trial_trace)
                if baseline is not None and metrics is not None:
                    revised = relieve_arc_conflicts(*trial, unit, baseline_trace, trial_trace)
                    final = score_layout(revised, trial[1], trial[2])
                    if (final is not None and final[0] <= baseline[0]
                            and final[1] > baseline[1] and final[2] <= baseline[2]):
                        pts, adj, target = revised, trial[1], trial[2]
        return pts, adj, target*unit**2, unit, 'g0-rectangle'

    from arc_sites import scaffold
    guided = scaffold(domain, n, seed)
    pts, adj, areas, unit, route = guided or live(domain, n, seed, profile, deadline)
    from arc_sites import convex_spans, taper_sites, convex_rim_capacity, curved_runs
    constrained = guided and (domain.interiors or n == convex_rim_capacity(domain, list(curved_runs(domain)))
        or taper_sites(domain,unit) or (2*domain.area <= 3*560*domain.exterior.length and
        sum(r.length for r in convex_spans(domain)) >= .15*domain.exterior.length))
    if corner_exchange:
        pts, adj = open_corner_triangles(pts, adj, unit, n, straight_only=True)
    if not constrained:
        pts, adj = balance_degrees(pts, adj, unit, n, style)
    # A relaxed partition has the right topology but its measured areas
    # are not the requested sizes. Preserve owner rank, recover G0 quantiles.
    target = np.empty(n)
    target[np.argsort(areas, kind='stable')] = field.quantiles(
        profile['area_quantiles'], np.linspace(.065, .955, n))
    target *= domain.area/target.sum()
    # Retain every wall/hole contact exactly for native binding and projection.
    fixed = sorted({v for edge, owners in adj.items() if len(owners) == 1 for v in edge})
    if constrained:
        return pts, adj, target, unit, 'g0-'+route
    adjusted = field.adjust(pts.copy(), adj, w, h, unit, profile)
    adjusted[fixed] = pts[fixed]
    return preserve_rings(pts, adjusted, adj, n), adj, target, unit, 'g0-'+route

def balance_degrees(pts, adj, unit, n, style=None):
    """T1 exchanges on the shared graph, before any curve is sampled.

    Two triple points exchange neighbours. Each exchange strictly reduces
    the number of extra sides or triangular cells rejected by regions.check. Check all four
    resulting rings together and never exchange an edge touching a CAD wall.
    """
    from collections import Counter, defaultdict
    from field_balance import rings
    # At larger scales eight geometric sides leave no room for a
    # curved seam's additional effective corner. Prefer seven where
    # a legal exchange exists, without changing the final gate.
    import os as _os
    _pref = int(_os.environ.get("NSS_LAYOUT_PREFERRED_SIDES", "0"))
    if not _pref and style == "B":
        # B at a small stock carries the smallest stones, and a stone with
        # eight sides reads as a broken cell. Seven keeps the cell shape
        # closer to the registered original and leaves a corner cluster free
        # for the seam curve that the width gate needs.
        _pref = 7
    preferred = _pref if _pref > 0 else (7 if unit > 4*140 else 8)
    # Two tight turns cost more on a long seam. Reserve another side
    # on B stones that already meet the ordinary seven-side preference.
    reserve = style == "B" and unit > 4*140 and not _os.environ.get("NSS_LAYOUT_PREFERRED_SIDES")
    while True:
        degree = Counter(i for pair in adj.values() for i in pair)
        incident = defaultdict(list)
        for edge in adj:
            for v in edge:
                incident[v].append(edge)
        exposed = set()
        if reserve:
            for (a, b), owners in adj.items():
                if len(owners) == 2 and np.linalg.norm(pts[b]-pts[a]) >= .85 * unit:
                    exposed.update(owners)
        choices = []
        for (a, b), pair in adj.items():
            if len(pair) != 2 or min(degree[i] for i in pair) <= 4:
                continue
            arms = [incident[a], incident[b]]
            if any(len(row) != 3 or any(len(adj[e]) != 2 for e in row) for row in arms):
                continue
            ends = [set(i for e in row for i in adj[e]).difference(pair) for row in arms]
            if any(len(s) != 1 for s in ends):
                continue
            new = [s.pop() for s in ends]
            triangles = sum(degree[i] == 3 for i in new)
            limit = 8 if triangles else preferred
            if new[0] == new[1] or max(degree[i] for i in new) >= limit:
                continue
            gain = sum(degree[i] > preferred for i in pair) + 2*triangles
            length = np.linalg.norm(pts[b]-pts[a])
            if gain:
                choices.append((0, -gain, length, a, b, new))
            elif reserve and max(degree[i] for i in new) <= 5 and 0 < length <= .80 * unit:
                relief = sum(degree[i] == 7 and i in exposed for i in pair)
                if relief:
                    choices.append((1, -relief, length, a, b, new))
        if not choices:
            return pts, adj
        original_paths = None
        for reserve_only, _, length, a, b, new in sorted(choices):
            if any(set(new) == set(pair) for pair in adj.values()):
                continue
            left, right = adj[a, b]
            # Attach the left owner's arms to a, and the right owner's to b.
            replacements = {}
            for v, i, dest in ((a, right, b), (b, left, a)):
                edge = next(e for e in incident[v] if e != (a, b) and i in adj[e])
                replacements[edge] = tuple(dest if k == v else k for k in edge)
            trial = {replacements.get(e, e): new if e == (a, b) else pair
                     for e, pair in adj.items()}
            if len({tuple(sorted(e)) for e in trial}) != len(adj):
                continue
            centre = (pts[a]+pts[b])/2
            axis = np.array([pts[a,1]-pts[b,1], pts[b,0]-pts[a,0]])/length
            arm = next(e for e in incident[a] if e != (a,b) and left in adj[e])
            if (pts[sum(arm)-a]-centre) @ axis < 0:
                axis = -axis
            proposed = pts.copy()
            proposed[a], proposed[b] = centre+.14*unit*axis, centre-.14*unit*axis
            paths = rings(trial, n)
            group = [Polygon(proposed[paths[i]]) for i in (left, right, *new)]
            if not all(p.is_valid and p.area > 0 for p in group):
                continue
            from shapely import union_all
            if abs(union_all(group).area-sum(p.area for p in group)) > 1e-5:
                continue
            if reserve_only:
                if original_paths is None:
                    original_paths = rings(adj, n)
                # Preserve the size ordering objective's starting areas.
                # These are proposal bounds, not final geometry tolerances.
                original = [Polygon(pts[original_paths[i]]) for i in (left, right, *new)]
                if any(not old.is_valid or abs(after.area-old.area) > .22 * old.area
                       for old, after in zip(original, group, strict=True)):
                    continue
            pts, adj = proposed, trial
            break
        else:
            return pts, adj


def preserve_rings(base, fitted, adj, n):
    """Keep the orientation of triple points during direction fitting.

    A short seam can flip inside the folded-angle adjustment. Backtrack
    shared vertex displacements together until every ring is simple.
    """
    from field_balance import rings
    paths = rings(adj, n)
    original = [Polygon(base[path]) for path in paths]
    active = set(range(n))
    for _ in range(12):
        bad = set()
        for i in active:
            face = Polygon(fitted[paths[i]])
            if not face.is_valid or face.exterior.is_ccw != original[i].exterior.is_ccw:
                bad.update(paths[i])
        if not bad:
            return fitted
        indices = sorted(bad)
        fitted[indices] = (base[indices]+fitted[indices])/2
        active = {i for i, path in enumerate(paths) if bad.intersection(path)}
    return base.copy()


def distribute_neighbors(target, adj, profile, *, sites=None, arc_style=None, feedback=None):
    """Reassign existing area quantiles locally without moving the stock anchor."""
    pairs = sorted({tuple(sorted(pair)) for pair in adj.values() if len(pair)==2})
    if len(target) < 8 or not pairs or np.min(target) <= 0:
        return target
    left, right = np.asarray(pairs).T
    goal = profile["median_adjacent_ratio"]
    small = np.quantile(target, .2)
    count = round(len(pairs)*profile["small_pair_fraction"])
    peak = int(np.argmax(target))

    if sites is not None:
        # Long chords need room on BOTH owners. Estimate depth from the
        # initial cell centroid, then verify the evolving rings in solve().
        from field_balance import rings as rings_for_sites
        paths = rings_for_sites(adj, len(target))
        centers = np.array([sites[path].mean(axis=0) for path in paths])
        pressure = np.zeros(len(target))
        for (i,j), owners in adj.items():
            if len(owners) != 2:
                continue
            v = sites[j] - sites[i]
            for owner in owners:
                offset = centers[owner]-sites[i]
                depth = abs(v[0]*offset[1]-v[1]*offset[0])
                pressure[owner] = max(pressure[owner], v.dot(v)/max(depth, 1e-8))
        pressure = np.minimum(pressure, 6.)
        degree = np.bincount(np.r_[left,right], minlength=len(target))

    room = None
    if arc_style:
        from reference_arc_layout import score_layout
        trace = {}
        if score_layout(sites, adj, target, style=arc_style, trace=trace, measure_room=True) is None:
            return target
        room = trace["room"]
        conflicts = np.zeros(len(target))
        for owners in trace["rejected"].values():
            conflicts[list(owners)] += 1
        # Protect both sides of an arc whose ring has no turns left.
        if feedback is not None and len(feedback[0]) == len(room):
            # Same count and seed. Keep saturated final rings out of
            # transfers even when the scaffold predicted spare turns.
            room = np.minimum(room, np.asarray(feedback[0]))
            measured = np.asarray(feedback[1])
            near = np.maximum(measured[left],measured[right]) <= 1.2*np.minimum(measured[left],measured[right])
            crowded = np.bincount(np.r_[left[near],right[near]], minlength=len(room))
            protected = (crowded < 2) | (np.arange(len(room)) == measured.argmax())
            room[protected] = 0
        pressure += (1 + conflicts) / np.maximum(1, room + 1)

    def cost(values):
        a, b = values[left], values[right]
        ratios = np.maximum(a,b)/np.minimum(a,b)
        tail = np.count_nonzero(np.maximum(a,b) <= small)
        # Smooth the median rank to avoid moving a pair just across a cut.
        t = np.log(ratios/goal)
        rank = np.mean(t/np.hypot(t,.12))
        score = abs(rank) + abs(tail-count)*2/len(pairs)
        if sites is not None:
            # Penalize clusters of similar neighbors rather than imposing
            # alternating large/small rows. Do not move the largest stone.
            close = 1/(1+((ratios-1)/.22)**2)
            local = np.bincount(np.r_[left,right], weights=np.tile(close,2),
                                minlength=len(values))/np.maximum(1,degree)
            score += np.mean(local**2) + .04*np.mean(pressure/values)
        return score

    values = target.copy()
    score = cost(values)
    moved = {peak}
    # One exchange per owner. Limit transport to neighboring, comparably
    # sized cells so the receiving site still has room to grow.
    for a,b in pairs:
        if a in moved or b in moved or max(values[a],values[b]) > 1.8*min(values[a],values[b]):
            continue
        if room is not None:
            donor = a if values[a] > values[b] else b
            if min(room[a], room[b]) <= 0 or room[donor] <= conflicts[donor]:
                continue
        values[a],values[b] = values[b],values[a]
        trial = cost(values)
        if trial < score - 1e-10:
            moved.update((a,b))
            score = trial
        else:
            values[a],values[b] = values[b],values[a]
    return values


def optimize(pts, adj, w, h, n, unit, target, clearance, net, domain, *, style=None, scale_plan=None):
    """Euclidean clearance alone allows two triple points to pass each other."""
    from field_balance import rings
    from planar_speed import optimize as solve
    # Counter the measured shrinkage between the original distribution
    # and the constrained 120 m² result. Keep mean area and owner order.
    # Only the soft objective changes. Do not rescale a capped target.
    gain = {"A": .12, "C": .06, "D": .14, "E": .06}.get(style, 0.)
    if gain:
        target = target + gain*(target-np.mean(target))
    import os as _os
    # The registered width gate is effective_width = area/major. A S-band
    # stone whose target area is far below that gate cannot reach it however
    # its seam is shaped. The floor lifts only those targets to the smallest
    # area that can pass the gate, so the layout keeps the original size
    # spread instead of being pulled towards one size by a global force.
    floor_mm2 = float(_os.environ.get("NSS_MIN_TARGET_AREA_MM2", "48000"))
    if style == "B" and floor_mm2 > 0:
        floor = floor_mm2 / unit**2
        deficit = np.maximum(0.0, floor - target)
        donors = np.maximum(target - floor, 0.0)
        if deficit.sum() > 0 and donors.sum() > 0:
            target = target + deficit - deficit.sum()*donors/donors.sum()
    if scale_plan and scale_plan.get("placement") == "mixed":
        from paving_controls import mixed_targets
        target = mixed_targets(target, adj)
    if style:
        # Restore the largest complete reference stone. Its target is
        # computed from the stock fit; all other targets keep their ratios.
        largest = int(np.argmax(target))
        if scale_plan is None:
            import json
            from pathlib import Path
            ref = json.loads(Path(__file__).with_name("stock_reference.json").read_bytes())[style]
            peak = ref["peak_area"]
        else:
            peak = scale_plan["peak_area_mm2"] / unit**2
        if n > peak and peak > target[largest]:
            target = target * ((n-peak)/(n-target[largest]))
            target[largest] = peak
    # Reinforce the registered size targets rather than scaling stones
    # independently. B already reaches its reference dispersion.
    settings = dict(area_weight=1.0 if style in ("A","C","D","E") else .25,
                    curve_margin=style == "B" and not domain.equals(domain.envelope))
    # B's original dispersion carries S cells below the frozen minimum width
    # at small stocks. The default thin term is too weak to raise them, so the
    # width gate is enforced with a stronger area-vs-length term. The area is
    # taken from the same cells in the same solve, and the P/M/S area shares
    # and the full frozen gate set are still measured on the produced layout.
    if style == "B":
        # B's original dispersion carries S cells below the frozen minimum width
        # at small stocks. The width gate is met with a floor on the smallest
        # targets plus a moderate layout weight, instead of a strong global
        # pull that would flatten the size spread of the original.
        settings["thin_weight"] = float(_os.environ.get("NSS_B_THIN_WEIGHT", "50"))
        settings["area_weight"] = float(_os.environ.get("NSS_B_AREA_WEIGHT", "0.7"))
        # Preserve the historical default, but honor an explicit objective.
        if "NSS_B_ASPECT_GOAL" in _os.environ:
            settings["aspect_goal"] = float(_os.environ["NSS_B_ASPECT_GOAL"])
        if scale_plan is not None and unit > 4 * 140:
            from shared_seam_runtime import thresholds
            # A stronger per-stone area target preserves the reference
            # ranks while the same solve measures the free space towards each owner.
            settings["area_weight"] *= 2.
            settings["curve_room"] = thresholds(style)["bow_ratio_p50"]
    if scale_plan is not None:
        if style == "B" and scale_plan.get("reserve_stock"):
            settings["reserve_stock"] = True
        if scale_plan.get("fit_free_boards"):
            settings["reserve_stock"] = True
        shares = scale_plan["target_area_share"]
        if scale_plan.get("layout_feedback"):
            delta = scale_plan["layout_feedback"]
            shares = {g: max(.01, q - .4 * delta[g]) for g,q in shares.items()}
        total = sum(shares.values())
        # Narrow the planning transition when relocating large targets so
        # near-threshold small stones contribute to their actual grade.
        transition = .015 if scale_plan.get("placement") == "mixed" else .035
        if scale_plan.get("guided_perimeter") or scale_plan.get("whole_board_targets"):
            settings["discrete_grades"] = True
        if style in ("C", "D") and domain.equals(domain.envelope) and (scale_plan.get("custom_profile") or not settings.get("discrete_grades")):
            # Avoid smearing a full grade transition across small cells.
            transition = .015
        settings["grade_area_plan"] = (
            np.asarray(scale_plan["grade_edges_mm"]) / unit,
            np.asarray([shares["S"], shares["S"] + shares["M"]]) / total,
            transition * scale_plan["reference_long_mm"] / unit,
        )
    if scale_plan and "fidelity" in scale_plan:
        # Soft fit only. Preserve the peak, grade shares and all hard gates.
        settings["area_weight"] *= {"close": 1.6, "free": .65}[scale_plan["fidelity"]]
    if style and scale_plan and not scale_plan.get("custom_profile") and n >= 2*peak:
        import json
        from pathlib import Path
        path = Path(__file__).resolve().parents[2]/"development/records/G0-FIVE-JUNCTIONS/profiles.json"
        profile = json.loads(path.read_bytes())[style]
        if scale_plan.get("reference") == profile["sha256"]:
            settings["neighbor_ratio"] = profile["median_adjacent_ratio"]
            if style == "E" and scale_plan.get("placement") == "reference":
                target = distribute_neighbors(target, adj, profile)
                settings["pair_targets"] = not settings.get("discrete_grades")
                settings["area_weight"] *= 2.
            # B has a minimum target floor and a stronger effective-width
            # objective. Resolve its contrast before fixing grade membership
            # so small owners can still move along with the peak.
            settings["early_contrast"] = style == "B"
            # D has a narrow central area distribution. Avoid pulling its
            # neighbors back to equal sizes while resolving grade bounds.
            if style == "D" and scale_plan.get("placement") == "reference":
                settings["preserve_contrast"] = True
    if style and n >= 2*peak:
        settings["peak"] = largest
    constrained_arc = scale_plan and scale_plan.get("stock_based_count") and scale_plan.get("guided_perimeter")
    if (constrained_arc and not domain.interiors) or (scale_plan and scale_plan.get("compact_owners")):
        # The convex rim sites must carry short spans, so compactness
        # along the corridor matters more than expanding the peak owner.
        settings["corridor"] = True
    if scale_plan and scale_plan.get("shape_refit"):
        settings.update(corridor=True, thin_weight=80., curve_margin=True)
        if scale_plan.get("stock_pressure"):
            settings["reserve_stock"] = True
    local_mix = (style in ("A", "B", "D") and scale_plan and scale_plan.get("field_mix")
                 and scale_plan.get("board_feedback") and "neighbor_ratio" in settings)
    if not local_mix and scale_plan and scale_plan.get("mix_refit") and "neighbor_ratio" in settings:
        if scale_plan.get("field_mix"):
            from shared_seam_runtime import thresholds
            proposal = distribute_neighbors(target, adj, profile, sites=pts,
                                            arc_style=None if style == "C" else style,
                                            feedback=scale_plan.get("board_feedback"))
            target = proposal
            # Keep each registered solver's existing curve forces. For E,
            # whose pair objective already pulls the peak, reinforce its
            # stock contact without pulling the other owners off their arcs.
            if style in ("C", "B"):
                settings.update(curve_room=thresholds(style)["bow_ratio_p50"],
                                stock_anchor=2. if style == "C" else 3.,
                                preserve_contrast=style == "C")
            elif style == "E":
                settings.update(stock_anchor=2., aspect_goal=1.85, preserve_contrast=True)
        elif scale_plan.get("continuous_mix"):
            if style != "E":
                target = distribute_neighbors(target, adj, profile)
            settings.update(pair_targets=True, stock_anchor=1.5)
        else:
            if style != "E":
                target = distribute_neighbors(target, adj, profile)
            settings.update(preserve_contrast=True, stock_anchor=4.)
            settings["area_weight"] *= 1.5
    args = (pts, adj, w, h, n, unit, target, clearance, net, domain)
    result = solve(*args, **settings)
    from arc_sites import taper_sites
    tip = taper_sites(domain,unit) if not domain.interiors else None
    if tip and scale_plan and scale_plan.get("taper"):
        anchor = tip[1][0]
        owners = {o for edge, group in adj.items() if len(group)==1 and
                  any(np.linalg.norm(pts[k]-anchor)<1.e-4 for k in edge) for o in group}
        fixed_tip = sorted({k for edge, group in adj.items() if owners.intersection(group) for k in edge})
        result[fixed_tip] = pts[fixed_tip]
    if constrained_arc:
        # Keep the staggered row inside its original radial corridor.
        result = pts + (.5 if domain.interiors else .9)*(result-pts)
        # Preserve interior triple-point clearance after limiting radial motion.
        fixed = {k for e, owners in adj.items() if len(owners)==1 for k in e}
        nodes = sorted({k for e, owners in adj.items() if len(owners)==2 for k in e})
        from scipy.spatial import cKDTree
        gap = (clearance + .012)*unit
        for _ in range(12):
            pairs = sorted(cKDTree(result[nodes]).query_pairs(gap))
            if not pairs:
                break
            for a,b in pairs:
                i,j = nodes[a],nodes[b]
                movable = int(i not in fixed) + int(j not in fixed)
                delta = result[i]-result[j]
                distance = np.linalg.norm(delta)
                if movable and 0 < distance < gap:
                    step = delta*((gap-distance)/(distance*movable))
                    if i not in fixed:
                        result[i] += step
                    if j not in fixed:
                        result[j] -= step
    paths = rings(adj, n)
    if (constrained_arc and not domain.interiors) or (scale_plan and scale_plan.get("compact_owners")):
        from arc_sites import balance_return_corners
        balance_return_corners(result, adj, paths, unit, clearance)
        # Corner balancing must not displace the tangent end board.
        if tip and scale_plan.get("taper"):
            result[fixed_tip] = pts[fixed_tip]
    def invalid_rings(candidate):
        for path in paths:
            ring = Polygon(candidate[path])
            if not ring.is_valid or (domain.interiors and
                    ring.exterior.is_ccw != Polygon(pts[path]).exterior.is_ccw):
                return True
        return False

    if invalid_rings(result):
        result = solve(*args, protect=True, **settings)
        if domain.interiors and invalid_rings(result):
            result = preserve_rings(pts,result.copy(),adj,n)
        if domain.interiors and settings.get("discrete_grades"):
            for _ in range(16):
                if all(Polygon(result[path]).is_valid and
                       Polygon(result[path]).exterior.is_ccw == Polygon(pts[path]).exterior.is_ccw
                       for path in paths):
                    break
                result = (pts+result)/2
            else:
                raise ValueError("Hole contact order could not be preserved")
        if invalid_rings(result):
            raise ValueError("Folded shared graph after clearance solve")
    if local_mix:
        from field_interleave import redistribute
        result = redistribute(result, adj, target, scale_plan["board_feedback"], style, unit, profile)
    return result


def open_corner_triangles(pts, adj, unit, n, *, straight_only=False):
    """Exchange a short wall span for an interior seam at triangular corners."""
    from collections import Counter
    from field_balance import rings
    from shapely import union_all

    degree = Counter(i for pair in adj.values() for i in pair)
    for owner in sorted(i for i in degree if degree[i] == 3):
        walls = [e for e,pair in adj.items() if pair == [owner]]
        if len(walls) != 2:
            continue
        corner, = set(walls[0]) & set(walls[1])
        u,v = (sum(e)-corner for e in walls)
        opposite = adj.get((u,v),adj.get((v,u),[]))
        if len(opposite)!=2:
            continue
        other = next(i for i in opposite if i != owner)
        if degree[other] <= 4:
            continue
        choices = []
        for a,b in ((u,v),(v,u)):
            for wall,pair in adj.items():
                if a not in wall or pair != [other]:
                    continue
                x = sum(wall)-a
                arms = [e for e,p in adj.items() if x in e and len(p)==2 and other in p]
                if len(arms)!=1:
                    continue
                arm = arms[0]
                donor = next(i for i in adj[arm] if i != other)
                if degree[donor] >= 8:
                    continue
                choices.append((np.linalg.norm(pts[x]-pts[a]),a,b,x,wall,arm,donor))
        for length,a,b,x,wall,arm,donor in sorted(choices):
            if straight_only:
                # A nonrectangular site can only slide on a straight
                # continuation. Never remove or move an original bend.
                line = pts[x]-pts[corner]
                if length <= 0 or np.dot(pts[x]-pts[a],pts[a]-pts[corner]) <= 0:
                    continue
                if abs(np.linalg.det([line,pts[a]-pts[corner]])) > 1.e-8*np.linalg.norm(line):
                    continue
            if length > .6*unit and not straight_only:
                continue
            # The old wall endpoint becomes a triple point. Keep the CAD
            # corner fixed and slide the other endpoint along the wall.
            trial = {}
            for e,pair in adj.items():
                if e == wall:
                    pair = sorted([owner,donor])
                elif e == arm:
                    e = tuple(a if k==x else k for k in e)
                elif e in walls and a in e:
                    e = tuple(x if k==a else k for k in e)
                trial[tuple(sorted(e))] = pair
            if len(trial)!=len(adj):
                continue
            changed = pts.copy()
            if straight_only:
                # Transfer only the local portion of the straight span.
                travel = min(.3*unit, length/2)
                changed[x] = pts[a] + travel*(pts[x]-pts[a])/length
            else:
                changed[x] = (pts[a]+pts[x])/2
            changed[a] = changed[x]+.32*(pts[b]-pts[corner])
            ids = [owner,donor,other]
            before = rings(adj,n)
            after = rings(trial,n)
            old = [Polygon(pts[before[i]]) for i in ids]
            new = [Polygon(changed[after[i]]) for i in ids]
            if any(not p.is_valid or p.area<=0 for p in old+new):
                continue
            cover = union_all(new)
            if (abs(sum(p.area for p in new)-cover.area)>1e-5 or
                    cover.symmetric_difference(union_all(old)).area>1e-5):
                continue
            pts,adj = changed,trial
            degree.update([owner,donor])
            degree[other] -= 1
            break
    return pts,adj

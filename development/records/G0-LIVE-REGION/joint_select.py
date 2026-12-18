"""Bounded joint selection for native-curve boundaries.

Why this exists
---------------
The locked semantic edge counter clusters consecutive convex turns on a stone,
but a cluster is broken once the distance from the first turn of that cluster
exceeds 140 mm. A boundary edge whose own arc length exceeds that window
therefore contributes two corner clusters instead of one, so a stone that owns
such an edge can exceed the 8 edge ceiling without owning more real edges
than it physically has.

On the second-round bulge sample this is exactly what happens: stone 10 owns
two source-bound edges of 222.6 mm and 434.5 mm and counts 9/9 although it
has only 7 real edges.

How it is repaired
-------------------
The boundary contact that carries the offending edge is slid along its own
immutable source curve until the edge shortens enough for the counter to
merge its turns again. A contact shared by two stones is a compromise: the
move that helps one stone can stretch the other. The solver therefore slides
one contact at a time and keeps a move only when the whole layout still
passes every gate.

The source DXF, the locked generator, the grading thresholds and the locked
samples are untouched. Every accepted and rejected candidate is recorded.
"""
from __future__ import annotations

import json
import math
import time
from collections import defaultdict
from pathlib import Path

import numpy as np
from shapely.geometry import LineString

LOCKED = Path(__file__).resolve().parent.parent / "G0-FIVE-JUNCTIONS"

# Merge window of the locked semantic edge counter.
MERGE_WINDOW_MM = 140.0
# A boundary edge shorter than this is reliably merged into one cluster.
# Measured on the bulge sample: 216 mm still merges, 241 mm does not.
EDGE_TARGET_MM = 210.0
# How far a contact may travel inside its own bound interval.
MAX_TRAVEL_MM = 30.0
# Step used to walk a contact along its source curve.
SLIDE_STEP_MM = 2.0
# Single-case budget. The generator caps a case at 90 s.
BUDGET_S = 70.0


def arc_table(span):
    """Sampled parameter list and cumulative arc length of a span."""
    from native import FINE
    ts = span.samples(span.lo, span.hi, FINE)
    pts = np.array([span.at(t) for t in ts])
    seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    return np.asarray(ts), np.concatenate([[0.0], np.cumsum(seg)])


def edge_arc_mm(points):
    pts = np.asarray(points, dtype=float)
    return float(np.linalg.norm(np.diff(pts, axis=0), axis=1).sum())


def arc_of(span, lo, hi, tol=0.01):
    """Arc length of a source span between two parameters."""
    ts = span.samples(lo, hi, tol)
    pts = np.array([span.at(t) for t in ts])
    return float(np.linalg.norm(np.diff(pts, axis=0), axis=1).sum())


def plan_slides(edges, curves):
    """Source-bound edges whose arc exceeds the merge window.

    For each of them the contact that may move and the parameter range it
    may travel in are recorded. A contact qualifies when it is shared with
    another source-bound edge as well: a stone that lies against the
    boundary only still owns several boundary edges in a row, and moving the
    contact between two of them shortens one and lengthens the other. The
    earlier rule only accepted a contact that also carried an interior
    seam, which left such a stone with no candidate at all.
    """
    offenders = []
    by_node = defaultdict(list)
    for e in edges:
        for node in e["nodes"]:
            by_node[node].append(e)
    for e in edges:
        ref = e.get("source_interval")
        if not ref:
            continue
        span_index, a, b = ref
        span = curves[span_index]
        arc_mm = arc_of(span, a, b)
        if arc_mm <= MERGE_WINDOW_MM:
            continue
        movable = []
        for side, node in enumerate(e["nodes"]):
            for other in by_node[node]:
                if other is e:
                    continue
                movable.append((side, node))
                break
        offenders.append({
            "nodes": list(e["nodes"]), "owners": e["owners"],
            "span": span_index, "interval": [min(a, b), max(a, b)],
            "arc_mm": arc_mm, "movable": movable,
        })
    return offenders


def slide_targets(edges, offender, curves):
    """The source span and travel range of every contact that may move.

    A contact between two boundary edges belongs to both of them, and each
    of them may live on a different source span. The contact can travel
    along the span of either edge, so both are offered and the caller tries
    each of them.
    """
    targets = []
    for side, node in offender["movable"]:
        for e in edges:
            ref = e.get("source_interval")
            if not ref or node not in e["nodes"]:
                continue
            span_index, a, b = ref
            idx = e["nodes"].index(node)
            targets.append({
                "node": node,
                "span": span_index,
                "interval": [min(a, b), max(a, b)],
                "current": float(ref[1 + idx]),
                "edge": e,
            })
    return targets


def slide_range(edges, node, curves):
    """The travel range of a contact over every source span it touches.

    A contact that sits between two boundary edges may move along either
    of them. Taking only the interval of the offending edge would forbid
    exactly the move that shortens it: the contact has to leave the edge
    it currently bounds and enter the neighbouring one.
    """
    spans = []
    for e in edges:
        ref = e.get("source_interval")
        if not ref or node not in e["nodes"]:
            continue
        span_index, a, b = ref
        idx = e["nodes"].index(node)
        spans.append((span_index, float(ref[1 + idx]), min(a, b), max(a, b)))
    if not spans:
        return []
    out = []
    for span_index, current, lo, hi in spans:
        out.append({"node": node, "span": span_index,
                    "interval": [lo, hi], "current": current})
    return out


def candidate_params(span, lo, hi, current, travel_mm=MAX_TRAVEL_MM):
    """Contact positions a slide may use inside its bound interval.

    The grid follows the arc length of the source curve so the walk moves
    in equal millimetre steps rather than in equal parameter steps.
    """
    span_mm = arc_of(span, lo, hi)
    if span_mm <= 0:
        return []
    steps = max(1, int(min(travel_mm * 2.0, span_mm) / 1.5))
    values = []
    for k in range(steps + 1):
        frac = k / steps
        param = lo + (hi - lo) * frac
        if abs(param - current) > 1e-12:
            values.append(param)
    return values


def reselect_seams(edges, profile, seed, focus=None, sweeps=3, budget=30.0):
    """Coordinate descent over the generator's own seam variant library.

    The score is ``field_joint.cost``, the function the generator itself
    uses to rank seam shapes. Re-scoring with a different function does not
    reproduce the result, so the generator's own function is used here.
    """
    from field_joint import cost, options

    internal = [i for i, e in enumerate(edges)
                if not e.get("source_interval") and len(e["owners"]) == 2]
    if focus:
        wanted = set(focus)
        internal = [i for i in internal if wanted & set(edges[i]["owners"])]
    rng = np.random.default_rng(seed)
    variants = {}
    for j in internal:
        variants[j] = [np.asarray(v).tolist() for v in options(
            {"points": edges[j]["points"]}, profile, rng,
            rng.random() < profile["both_sides"])]

    chosen = {i: e["points"] for i, e in enumerate(edges)}

    # The coordinate-descent loop scores many alternatives for one seam.
    # Previously every score rebuilt every LineString for each owning stone
    # and rescanned the complete edge list to discover that stone's edges.
    # Geometry objects are immutable here: candidate points are never edited
    # after construction. Reuse the exact same LineString objects and preserve
    # the original owner-edge order and coordinates.
    owner_edges = defaultdict(list)
    for edge_index, edge in enumerate(edges):
        for owner in edge["owners"]:
            owner_edges[owner].append(edge_index)
    chosen_lines = [LineString(chosen[i]) for i in range(len(edges))]
    candidate_lines = {}

    def line_for(edge_index, pts):
        if pts is chosen[edge_index]:
            return chosen_lines[edge_index]
        key = (edge_index, id(pts))
        line = candidate_lines.get(key)
        if line is None:
            line = LineString(pts)
            candidate_lines[key] = line
        return line

    def lines_of(stone_id, override=None):
        indices = owner_edges[stone_id]
        if override is None:
            return [chosen_lines[k] for k in indices]
        j, pts = override
        return [line_for(k, pts) if k == j else chosen_lines[k]
                for k in indices]

    def owner_score(j, pts):
        return sum(cost(lines_of(i, (j, pts))) for i in edges[j]["owners"])

    accepted = []
    start = time.monotonic()
    for sweep in range(sweeps):
        for j in internal:
            if time.monotonic() - start > budget:
                return chosen, accepted, True
            best = owner_score(j, chosen[j])
            best_pts = chosen[j]
            for k, pts in enumerate(variants[j]):
                value = owner_score(j, pts)
                if value < best - 1e-9:
                    best, best_pts = value, pts
            if best_pts is not chosen[j]:
                best_line = line_for(j, best_pts)
                chosen[j] = best_pts
                chosen_lines[j] = best_line
                accepted.append({"sweep": sweep, "seam": j,
                                 "owner_score": round(float(best), 4)})
    return chosen, accepted, False


def apply_move(edges, curves, origin, node, param, span_index,
               incident_indices=None):
    """Return a copy with one contact moved, cloning only incident edges.

    Edge dictionaries and point arrays outside the moved node are immutable
    inputs to this operation. Sharing those unchanged objects is safe and
    avoids a full JSON serialize/parse of the entire layout for every trial.
    """
    if incident_indices is None:
        incident_indices = [i for i, edge in enumerate(edges)
                            if node in edge["nodes"]]
    out = list(edges)
    for i in incident_indices:
        edge = dict(edges[i])
        edge["points"] = [list(point) for point in edge["points"]]
        if edge.get("source_interval"):
            edge["source_interval"] = list(edge["source_interval"])
        out[i] = edge

    span = curves[span_index]
    target = np.asarray(span.at(param)) - origin

    # Step one: give every incident edge the same new endpoint.
    for i in incident_indices:
        e = out[i]
        pts_e = [np.asarray(p) for p in e["points"]]
        for side, node_e in enumerate(e["nodes"]):
            if node_e == node:
                pts_e[0 if side == 0 else -1] = target.copy()
        e["points"] = [p.tolist() for p in pts_e]

    # Step two: re-sample only incident source-bound walls from the immutable
    # source curve. Non-incident edges on this span are exactly unchanged.
    for i in incident_indices:
        e = out[i]
        ref = e.get("source_interval")
        if not ref or ref[0] != span_index:
            continue
        value = list(ref)
        for side, node_e in enumerate(e["nodes"]):
            if node_e == node:
                value[1 + side] = float(param)
        e["source_interval"] = value
        a, b = value[1], value[2]
        ts = span.samples(a, b, 0.01)
        sampled = [np.asarray(span.at(t)) - origin for t in ts]
        sampled[0] = np.asarray(e["points"][0])
        sampled[-1] = np.asarray(e["points"][-1])
        e["points"] = [p.tolist() for p in sampled]

    # Step three: soften the internal seams towards the new contact.
    taper = 6
    for i in incident_indices:
        e = out[i]
        if e.get("source_interval"):
            continue
        pts_e = [np.asarray(p) for p in e["points"]]
        touched = False
        for side, node_e in enumerate(e["nodes"]):
            if node_e != node:
                continue
            touched = True
            endpoint = pts_e[0] if side == 0 else pts_e[-1]
            delta = target - endpoint
            taper = min(taper, len(pts_e) - 1)
            if taper < 1:
                continue
            idx = (list(range(taper)) if side == 0
                   else list(range(len(pts_e) - taper, len(pts_e))))
            for step, k in enumerate(idx):
                weight = ((taper - step) / taper if side == 0
                          else (step + 1) / taper)
                pts_e[k] = pts_e[k] + delta * weight
            pts_e[0 if side == 0 else -1] = target.copy()
        if touched:
            e["points"] = [p.tolist() for p in pts_e]
    return out


def layout_report(edges, adj, unit, net, n):
    """Full gate report of a candidate edge list."""
    from field_limits import stone
    from field_sample import exact_stock_fit
    from ring_edges import count
    from junctions import audit

    own = {}
    for e in edges:
        for o in e["owners"]:
            own.setdefault(o, []).append(LineString(e["points"]))
    violations = []
    for i in range(n):
        try:
            s = stone(own[i])
        except (ValueError, AssertionError):
            # A candidate that cannot even be reconstructed is rejected.
            violations.append({"id": i, "counts": [0, 0], "hard": True,
                               "stock": False, "aspect": 0.0, "width": 0.0,
                               "reconstruct_failed": True})
            continue
        c1 = count(s["face"])
        c2 = s["measure"].effective_edge_count
        fit = exact_stock_fit(list(s["face"].exterior.coords)[:-1],
                              *net, tolerance=0)
        if s["hard"] or not fit.fits or max(c1, c2) > 8:
            violations.append({"id": i, "counts": [c1, c2],
                               "hard": bool(s["hard"]),
                               "stock": bool(fit.fits),
                               "aspect": round(s["measure"].aspect_ratio, 3),
                               "width": round(s["measure"].effective_width_mm, 2)})
    try:
        lines = [LineString(e["points"]) for e in edges]
        junc = audit(lines, unit)
    except (ValueError, AssertionError):
        junc = {"ok": False, "near": [], "four": [], "intersections": []}
    return {"violations": violations, "junctions_ok": bool(junc["ok"]),
            "near": len(junc.get("near", [])), "four": len(junc.get("four", [])),
            "cross": len(junc.get("intersections", []))}


def violating_owners_for(edges, owner_ids, net):
    """Return exact layout-gate violators among selected owners only.

    This is used only to choose which stones receive seam reselection after a
    contact move. The final candidate is still passed through the original
    full-layout report, including the global junction audit. Unchanged owners
    retain their previous violation state, so rescanning the entire field for
    this intermediate focus calculation is unnecessary.
    """
    from field_limits import stone
    from field_sample import exact_stock_fit
    from ring_edges import count

    wanted = set(owner_ids)
    own = {}
    for edge in edges:
        for owner in edge["owners"]:
            if owner in wanted:
                own.setdefault(owner, []).append(LineString(edge["points"]))
    violations = set()
    for owner in wanted:
        try:
            state = stone(own.get(owner, []))
        except (ValueError, AssertionError):
            violations.add(owner)
            continue
        face = state["face"]
        c1 = count(face)
        c2 = state["measure"].effective_edge_count
        fit = exact_stock_fit(list(face.exterior.coords)[:-1],
                              *net, tolerance=0)
        if state["hard"] or not fit.fits or max(c1, c2) > 8:
            violations.add(owner)
    return violations


def quick_counts(edges, affected, net):
    """Edge counts of the affected stones only.

    A contact slide can only change the stones that own the moved contact
    and the stones that share the seams around it. Checking those first
    keeps the search affordable; the full gate set is only run on the
    candidates that survive.
    """
    from field_limits import stone
    from ring_edges import count

    own = {}
    for e in edges:
        for o in e["owners"]:
            if o in affected:
                own.setdefault(o, []).append(LineString(e["points"]))
    out = {}
    for i, lines in own.items():
        try:
            st = stone(lines)
        except (ValueError, AssertionError):
            out[i] = None
            continue
        out[i] = (count(st["face"]), st["measure"].effective_edge_count,
                  bool(st["hard"]))
    return out


def solve_joint(edges, adj, curves, origin, profile, seed, unit, net, n,
                budget=BUDGET_S):
    """Make the layout pass by combining a contact slide and a seam re-selection.

    The two ingredients are complementary on the bulge sample: the slide
    alone leaves the offending stone at 9/9 and the re-selection alone does
    the same, only the combination clears it. The search therefore walks a
    movable contact along its own source curve and, for every candidate,
    re-selects the seam shapes of the affected stones before checking the
    full gate set.
    """
    offenders = plan_slides(edges, curves)
    report = layout_report(edges, adj, unit, net, n)
    # Build the contact-to-edge index once. Candidate slides then clone and
    # update only the edges incident to the moved node.
    node_edges = defaultdict(list)
    for edge_index, edge in enumerate(edges):
        for edge_node in edge["nodes"]:
            node_edges[edge_node].append(edge_index)
    trials = []
    if not report["violations"]:
        return {"edges": edges, "report": report, "trials": trials,
                "offenders": offenders, "accepted": None, "slides": []}

    start = time.monotonic()
    # First: re-select the seam shapes of the failing stones on their own.
    focus = {v["id"] for v in report["violations"]}
    chosen, accepted, _ = reselect_seams(edges, profile, seed, focus=focus)
    if chosen:
        reselected = [dict(e, points=chosen[i]) for i, e in enumerate(edges)]
        cand_report = layout_report(reselected, adj, unit, net, n)
        trials.append({"stage": "reselect_only", "accepted_seams": len(accepted),
                       "violations": len(cand_report["violations"]),
                       "near": cand_report["near"],
                       "ok": (not cand_report["violations"]
                              and cand_report["junctions_ok"])})
        if not cand_report["violations"] and cand_report["junctions_ok"]:
            return {"edges": reselected, "report": cand_report,
                    "trials": trials, "offenders": offenders,
                    "accepted": trials[-1], "slides": []}
        edges = reselected
        # The seam reselection may change stones adjacent to the original
        # failing set. Base all subsequent local checks on this actual state.
        report = cand_report

    # Second: walk a movable contact and re-select again for each candidate.
    # The offenders that belong to a failing stone are tried first, so the
    # budget is spent on the stones that actually block the gate.
    failing = {v["id"] for v in report["violations"]}
    offenders.sort(key=lambda o: 0 if failing & set(o["owners"]) else 1)
    for off in offenders:
        if time.monotonic() - start > budget:
            break
        for side, node in off["movable"]:
            for target in slide_range(edges, node, curves):
                span_index = target["span"]
                lo, hi = target["interval"]
                span = curves[span_index]
                current = target["current"]
                for param in candidate_params(span, lo, hi, current):
                    if time.monotonic() - start > budget:
                        break
                    moved = apply_move(
                        edges, curves, origin, node, param, span_index,
                        incident_indices=node_edges[node])
                    # Only stones incident to the moved contact can change.
                    # Preserve all pre-existing failures for untouched stones,
                    # and recompute the exact original per-stone violation test
                    # for affected owners. The full global gate still runs
                    # after seam reselection below.
                    affected = {owner for edge in moved
                                if node in edge["nodes"]
                                for owner in edge["owners"]}
                    focus = (failing - affected) | violating_owners_for(
                        moved, affected, net)
                    focus |= set(off["owners"]) & failing
                    if not focus:
                        focus = set(off["owners"])
                    chosen, accepted, _ = reselect_seams(moved, profile, seed,
                                                          focus=focus)
                    candidate = [dict(e, points=chosen[i]) for i, e in enumerate(moved)]
                    cand_report = layout_report(candidate, adj, unit, net, n)
                    trials.append({"stage": "slide+reselect", "node": node,
                                   "span": span_index, "from": float(current),
                                   "to": float(param),
                                   "seams_accepted": len(accepted),
                                   "violations": len(cand_report["violations"]),
                                   "near": cand_report["near"],
                                   "ok": (not cand_report["violations"]
                                          and cand_report["junctions_ok"])})
                    if not cand_report["violations"] and cand_report["junctions_ok"]:
                        return {"edges": candidate, "report": cand_report,
                                "trials": trials, "offenders": offenders,
                                "accepted": trials[-1],
                                "slides": [{"node": node, "span": span_index,
                                             "from": float(current),
                                             "to": float(param)}]}
    return {"edges": edges, "report": layout_report(edges, adj, unit, net, n),
            "trials": trials, "offenders": offenders, "accepted": None,
            "slides": []}

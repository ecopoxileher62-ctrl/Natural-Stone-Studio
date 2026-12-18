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

# Optional extra gate, registered by the desktop worker so that the
# requested stone limits are part of the per-owner check as well. It is
# called as ``hook(edges, owners, net)`` and returns a list of violation
# records keyed by owner id.
LIMIT_GATE = None

# Optional progress hook, called with the number of stones that still fail
# the gate after a candidate was checked.
REPORT_HOOK = None


class LimitGateUnavailable(ValueError):
    """The requested-limit gate cannot measure this layout at all.

    A broken stone makes the whole limit measurement impossible, so no
    stone carries a limit verdict. The frozen gate alone then decides.
    """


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


def reselect_signature(edges, focus):
    """A digest of the part of the layout the re-selection depends on.

    The re-selection only replaces the internal seams of the focused
    stones, and it scores a seam through the stones that own it. Its
    result therefore depends on the geometry of those stones and of their
    seam partners, and on nothing else: the walls and the stones outside
    that group never enter the score.

    Two candidates with the same digest therefore get exactly the same
    re-selection, which lets the search reuse the result instead of
    running the descent again. The digest is built from the same focused
    seam list the re-selection itself uses, so it mirrors its filtering.
    """
    import hashlib

    internal = [i for i, e in enumerate(edges)
                if not e.get("source_interval") and len(e["owners"]) == 2]
    if focus:
        wanted = set(focus)
        internal = [i for i in internal if wanted & set(edges[i]["owners"])]
    owners = set()
    for j in internal:
        owners.update(edges[j]["owners"])
    digest = hashlib.sha256()
    digest.update(repr(tuple(sorted(focus))).encode("utf8"))
    for k, e in enumerate(edges):
        if not (owners & set(e["owners"])):
            continue
        pts = np.asarray(e["points"], dtype=float)
        digest.update(b"%d;" % k)
        digest.update(b"%d,%d;" % (pts.shape[0], pts.shape[1]))
        digest.update(np.ascontiguousarray(pts).tobytes())
    return digest.hexdigest()


def reselect_focus_seams(edges, profile, seed, focus):
    """The seam shapes the re-selection chose for the focused seams.

    Only the focused internal seams can be replaced by the re-selection,
    so only the seams it actually changed are returned. Every other edge
    keeps the points it already had, which lets the caller reuse the
    result for a candidate whose focused geometry is unchanged.
    """
    chosen, accepted, truncated = reselect_seams(edges, profile, seed,
                                                  focus=focus)
    wanted = set(focus) if focus else None
    changed = {}
    for i, e in enumerate(edges):
        if e.get("source_interval") or len(e["owners"]) != 2:
            continue
        if wanted is not None and not (wanted & set(e["owners"])):
            continue
        if chosen[i] is not e["points"]:
            changed[i] = chosen[i]
    return changed, accepted, truncated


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

    def lines_of(stone_id, override=None):
        return [LineString(override[1] if override and k == override[0] else chosen[k])
                for k, e in enumerate(edges) if stone_id in e["owners"]]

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
                chosen[j] = best_pts
                accepted.append({"sweep": sweep, "seam": j,
                                 "owner_score": round(float(best), 4)})
    return chosen, accepted, False


def apply_move(edges, curves, origin, node, param, span_index):
    """Return a copy of the edges with one contact moved along its span.

    The order matters. Every edge that touches the moved contact first gets
    the new shared endpoint, so the seam and the wall still meet exactly.
    Only then are the source-bound walls re-sampled from the immutable
    source curve between the new and the unchanged end, and the internal
    seams are softened towards the new contact.

    Only the edges that the move actually touches are copied. Every other
    edge is an immutable input: its points and its source interval cannot
    change, because a contact that is not on one of its ends does not
    alter the curve segment it spans. The unchanged edges are therefore
    shared with the caller instead of being serialized again, which is
    what made every trial in the search cost a full copy of the layout.
    """
    span = curves[span_index]
    target = np.asarray(span.at(param)) - origin

    # Copy only the edges that carry the moved contact.
    out = list(edges)
    incident = []
    for index, edge in enumerate(edges):
        if node not in edge["nodes"]:
            continue
        clone = dict(edge)
        clone["points"] = [list(point) for point in edge["points"]]
        if edge.get("source_interval"):
            clone["source_interval"] = list(edge["source_interval"])
        out[index] = clone
        incident.append(index)

    # Step one: give every incident edge the same new endpoint.
    for index in incident:
        e = out[index]
        pts_e = [np.asarray(p) for p in e["points"]]
        for side, node_e in enumerate(e["nodes"]):
            if node_e == node:
                pts_e[0 if side == 0 else -1] = target.copy()
        e["points"] = [p.tolist() for p in pts_e]

    # Step two: re-sample the source-bound walls from the immutable curve.
    for index in incident:
        e = out[index]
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
    for index in incident:
        e = out[index]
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


def moved_owners(edges, node):
    """The owners whose stones the move of this contact can change.

    A stone is rebuilt from the edges it owns. The move changes the points
    of the edges that carry the moved contact, so only the owners of those
    edges can end up with a different face. Every other stone keeps the
    face it already had.
    """
    owners = set()
    for edge in edges:
        if node in edge["nodes"]:
            owners.update(edge["owners"])
    return owners


def changed_owners(before, changed):
    """The owners whose seams the re-selection replaced.

    ``changed`` maps an edge index to its new points and holds only the
    seams the re-selection actually replaced. Those seams identify the
    affected owners.
    """
    owners = set()
    for index in changed:
        owners.update(before[index]["owners"])
    return owners


def owner_lines(edges, owners):
    """The boundary lines of the given owners, in edge order.

    The owner order follows the edge order of the layout, exactly as the
    full report collects them, so a stone rebuilt from this list is the
    same stone the full report would rebuild.
    """
    wanted = set(owners)
    own = {}
    for e in edges:
        for o in e["owners"]:
            if o in wanted:
                own.setdefault(o, []).append(LineString(e["points"]))
    return own


def stone_shape(edges, owner, net):
    """The measured shape of one stone, or ``None`` if it cannot be built.

    This is the same measurement the gate uses. It is separated out so a
    candidate can be judged before the expensive seam re-selection is run:
    a stone whose edge count cannot satisfy the gate is rejected by the
    re-selection as well, because the re-selection only changes the seam
    shapes of the stone, never its edge count.
    """
    from field_limits import stone
    from field_sample import exact_stock_fit
    from ring_edges import count

    own = owner_lines(edges, [owner])
    if owner not in own:
        return None
    try:
        s = stone(own[owner])
    except (ValueError, AssertionError):
        return None
    c1 = count(s["face"])
    c2 = s["measure"].effective_edge_count
    fit = exact_stock_fit(list(s["face"].exterior.coords)[:-1], *net,
                          tolerance=0)
    return {"id": owner, "counts": [c1, c2], "hard": bool(s["hard"]),
            "stock": bool(fit.fits),
            "aspect": round(s["measure"].aspect_ratio, 3),
            "width": round(s["measure"].effective_width_mm, 2)}


def shape_passes(shape):
    """Whether a measured shape satisfies the frozen edge-count rule.

    The edge count is the part of the gate the re-selection cannot change,
    so a shape outside the count range is hopeless no matter which seam
    shape is chosen. The aspect ratio is deliberately not part of this
    test: the re-selection bends the seam and can lower the aspect ratio,
    so a stone that is too elongated may still be repaired by it.
    """
    if shape is None:
        return False
    return all(5 <= c <= 8 for c in shape["counts"])


def gate_for_owners(edges, owners, net):
    """The per-stone gate of the given owners only.

    This is the exact per-stone test of :func:`layout_report`, applied to a
    subset of stones. A contact slide changes only the edges incident to
    the moved node, so only the owners of those edges can change their
    gate result; every other stone keeps the result it already had. The
    caller combines both sets, so the outcome is identical to the full
    report while the untouched stones are not re-measured.
    """
    from field_limits import stone
    from field_sample import exact_stock_fit
    from ring_edges import count
    from junctions import audit

    own = owner_lines(edges, owners)
    violations = {}
    for i in owners:
        try:
            s = stone(own[i])
        except (ValueError, AssertionError):
            # A candidate that cannot even be reconstructed is rejected.
            violations[i] = {"id": i, "counts": [0, 0], "hard": True,
                             "stock": False, "aspect": 0.0, "width": 0.0,
                             "reconstruct_failed": True}
            continue
        c1 = count(s["face"])
        c2 = s["measure"].effective_edge_count
        fit = exact_stock_fit(list(s["face"].exterior.coords)[:-1],
                              *net, tolerance=0)
        if s["hard"] or not fit.fits or max(c1, c2) > 8:
            violations[i] = {"id": i, "counts": [c1, c2],
                             "hard": bool(s["hard"]),
                             "stock": bool(fit.fits),
                             "aspect": round(s["measure"].aspect_ratio, 3),
                             "width": round(s["measure"].effective_width_mm, 2)}
    return violations


def gate_violations(edges, owners, net):
    """The gate of the given owners, including any registered limit gate.

    The desktop worker registers the requested stone limits here, so the
    full report and the per-owner check apply exactly the same limits.
    An owner that already fails the frozen gate keeps that verdict.
    """
    violations = gate_for_owners(edges, owners, net)
    if LIMIT_GATE is not None:
        try:
            extra = LIMIT_GATE(edges, owners, net)
        except (ValueError, AssertionError) as exc:
            # The limits cannot be measured for this layout, so no stone
            # carries a limit verdict and the frozen gate alone decides.
            if not violations:
                raise LimitGateUnavailable(str(exc)) from exc
            return violations
        for item in extra:
            violations.setdefault(item["id"], item)
    return violations


def local_violations(edges, owners, base, net):
    """The violations of a candidate layout, measured where they can change.

    ``base`` holds the violations of the layout the candidate was derived
    from. The stones in ``owners`` are re-measured; every other stone keeps
    the verdict it already had, because the move did not touch its edges.
    """
    out = {vid: item for vid, item in base.items() if vid not in owners}
    out.update(gate_violations(edges, owners, net))
    return out


def layout_report(edges, adj, unit, net, n):
    """Full gate report of a candidate edge list."""
    from junctions import audit

    violations = list(gate_violations(edges, range(n), net).values())
    try:
        lines = [LineString(e["points"]) for e in edges]
        junc = audit(lines, unit)
    except (ValueError, AssertionError):
        junc = {"ok": False, "near": [], "four": [], "intersections": []}
    return {"violations": violations, "junctions_ok": bool(junc["ok"]),
            "near": len(junc.get("near", [])), "four": len(junc.get("four", [])),
            "cross": len(junc.get("intersections", []))}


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
    from junctions import audit

    offenders = plan_slides(edges, curves)
    report = layout_report(edges, adj, unit, net, n)
    trials = []
    if not report["violations"]:
        return {"edges": edges, "report": report, "trials": trials,
                "offenders": offenders, "accepted": None, "slides": []}

    start = time.monotonic()
    # First: re-select the seam shapes of the failing stones on their own.
    focus = {v["id"] for v in report["violations"]}
    changed, accepted, _ = reselect_focus_seams(edges, profile, seed, focus)
    if changed:
        reselected = [dict(e, points=changed.get(i, e["points"]))
                      for i, e in enumerate(edges)]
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
        # The re-selection replaced the seams of the focused stones, so the
        # violations of those stones are the ones that can have changed.
        base = {v["id"]: v for v in cand_report["violations"]}
    else:
        base = {v["id"]: v for v in report["violations"]}

    # Second: walk a movable contact and re-select again for each candidate.
    # The offenders that belong to a failing stone are tried first, so the
    # budget is spent on the stones that actually block the gate.
    failing = {v["id"] for v in report["violations"]}
    offenders.sort(key=lambda o: 0 if failing & set(o["owners"]) else 1)
    # The re-selection is a pure function of the focused geometry. Most
    # candidates leave that geometry untouched, so its result is reused
    # instead of running the descent again for every candidate.
    reselect_cache = {}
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
                    moved = apply_move(edges, curves, origin, node, param,
                                       span_index)
                    # Only the stones that own an edge carrying the moved
                    # contact can change their verdict. Measuring the rest
                    # again would cost a full field gate per candidate and
                    # was what made this search run out of its budget
                    # before it reached the move that fixes the layout.
                    affected = moved_owners(moved, node)
                    moved_violations = local_violations(moved, affected,
                                                         base, net)
                    focus = set(moved_violations)
                    focus |= set(off["owners"]) & failing
                    if not focus:
                        focus = set(off["owners"])
                    key = reselect_signature(moved, focus)
                    cached = reselect_cache.get(key)
                    if cached is None:
                        changed, accepted, truncated = reselect_focus_seams(
                            moved, profile, seed, focus)
                        if not truncated:
                            # A truncated run stopped on its time budget, so
                            # its result is not a function of the geometry
                            # alone and must not be reused.
                            reselect_cache[key] = (changed, accepted)
                    else:
                        changed, accepted = cached
                    candidate = [dict(e, points=changed.get(i, e["points"]))
                                 for i, e in enumerate(moved)]
                    # The re-selection may have replaced seams of further
                    # stones, so their verdict is measured as well.
                    affected |= changed_owners(moved, changed)
                    cand_violations = local_violations(candidate, affected,
                                                        moved_violations, net)
                    # The junction audit is global and cheap, so it always
                    # runs. The complete gate set is the acceptance rule.
                    cand_report = {"violations": list(cand_violations.values()),
                                   "junctions_ok": True, "near": 0,
                                   "four": 0, "cross": 0}
                    try:
                        lines = [LineString(e["points"]) for e in candidate]
                        junc = audit(lines, unit)
                    except (ValueError, AssertionError):
                        junc = {"ok": False, "near": [], "four": [],
                                "intersections": []}
                    cand_report.update({"junctions_ok": bool(junc["ok"]),
                                        "near": len(junc.get("near", [])),
                                        "four": len(junc.get("four", [])),
                                        "cross": len(junc.get("intersections", []))})
                    trials.append({"stage": "slide+reselect", "node": node,
                                   "span": span_index, "from": float(current),
                                   "to": float(param),
                                   "seams_accepted": len(accepted),
                                   "violations": len(cand_report["violations"]),
                                   "near": cand_report["near"],
                                   "ok": (not cand_report["violations"]
                                          and cand_report["junctions_ok"])})
                    if REPORT_HOOK is not None:
                        REPORT_HOOK(len(cand_report["violations"]))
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

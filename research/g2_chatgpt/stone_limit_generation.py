"""Request-aware G2 diagnostic size control. Frozen geometry sources are read only."""
from __future__ import annotations

import math
from collections import defaultdict
import numpy as np


SUPPORTED = frozenset(("maximum_area_mm2", "maximum_length_mm", "maximum_width_mm",
                       "minimum_effective_width_mm", "maximum_aspect_ratio"))


def apply_limits(plan, requested):
    """Use stock and requested rectangular fit jointly; budget count before layout."""
    limits = {k: float(v) for k, v in requested.items() if v is not None and k in SUPPORTED}
    plan["stone_limits"] = limits
    long, short = map(float, plan["net_stock_mm"])
    long = min(long, limits.get("maximum_length_mm", long))
    short = min(short, long, limits.get("maximum_width_mm", short))
    plan["generation_net_mm"] = [long, short]
    if not limits:
        return
    if not all(math.isfinite(v) and v > 0 for v in limits.values()):
        raise ValueError("Nonpositive or nonfinite stone limit")
    if limits.get("minimum_effective_width_mm", 0) > short:
        raise ValueError("Minimum effective width exceeds usable short dimension")
    if "maximum_area_mm2" in limits or "maximum_length_mm" in limits or "maximum_width_mm" in limits:
        capacity = min(long * short, limits.get("maximum_area_mm2", math.inf))
        # 20% mean headroom lets the source profile retain size variation.
        required = math.ceil(plan["boundary_area_mm2"] / (0.8 * capacity))
        plan["baseline_piece_count"] = plan["piece_count"]
        plan["piece_count"] = max(plan["piece_count"], required, 3)
        if plan["piece_count"] > 2000:
            raise ValueError("Requested limits require >2000 stones in a single bounded diagnostic job")
        plan["piece_count_policy"] = "G2_SIZE_CAPACITY_WITH_STYLE_DENSITY_V1"


def capped_targets(target, total, cap):
    """Preserve relative capacity targets except at saturation; conserve area."""
    target = np.asarray(target, dtype=float)
    if cap * len(target) < total or min(target) <= 0:
        raise ValueError("Insufficient positive target capacity")
    lo, hi = 0.0, total / min(target)
    for _ in range(64):
        mid = (lo + hi) / 2
        if np.minimum(target * mid, cap).sum() < total:
            lo = mid
        else:
            hi = mid
    return np.minimum(target * hi, cap)


def polygon_metrics(face, measure, limits, net, exact_stock_fit):
    """Use G0's exact continuous rotation fit and its existing classifier metrics."""
    area = float(face.area)
    width = float(measure.effective_width_mm)
    aspect = float(measure.aspect_ratio)
    violations = []
    if area > limits.get("maximum_area_mm2", math.inf):
        violations.append("maximum_area_mm2")
    if width < limits.get("minimum_effective_width_mm", 0):
        violations.append("minimum_effective_width_mm")
    if aspect > limits.get("maximum_aspect_ratio", math.inf):
        violations.append("maximum_aspect_ratio")
    fit = exact_stock_fit(list(face.exterior.coords)[:-1], *net, tolerance=0)
    if not fit.fits:
        violations.append("effective_rectangular_fit")
    return {"area_mm2": area, "effective_width_mm": width, "aspect_ratio": aspect,
            "fits_requested_net": bool(fit.fits), "violations": violations}


def evaluate_edges(edges, n, limits, net):
    """Measure actual face loops including reconciled boundary chords."""
    from shapely.geometry import LineString
    import regions
    links = defaultdict(list)
    for edge in edges:
        line = LineString(edge["points"])
        for owner in edge["owners"]:
            links[owner].append(line)
    faces = []
    for i in range(n):
        state = regions.stone(links[i])
        faces.append(dict(face_index=i, **polygon_metrics(state["face"], state["measure"],
                                                          limits, net, regions.exact_stock_fit)))
    return {"faces": faces, "violations": [m for m in faces if m["violations"]],
            "maximum_area_mm2": max(m["area_mm2"] for m in faces),
            "minimum_effective_width_mm": min(m["effective_width_mm"] for m in faces),
            "maximum_aspect_ratio": max(m["aspect_ratio"] for m in faces)}


def evaluate_owners(edges, owners, limits, net, *, filter_first=False):
    """The requested-limit violations of the given owners only.

    This is the same measurement as :func:`evaluate_edges`, restricted to
    the listed owners. A contact slide changes only the edges of the moved
    contact, so only those owners can change their requested-limit
    verdict; the rest keep the result of the previous full measurement.
    """
    from shapely.geometry import LineString
    import regions
    wanted = set(owners)
    links = defaultdict(list)
    for edge in edges:
        if filter_first and wanted.isdisjoint(edge['owners']):
            continue
        line = LineString(edge["points"])
        for owner in edge["owners"]:
            if owner in wanted:
                links[owner].append(line)
    violations = []
    for i in sorted(wanted):
        state = regions.stone(links[i])
        row = polygon_metrics(state["face"], state["measure"], limits, net,
                              regions.exact_stock_fit)
        if row["violations"]:
            violations.append(dict(face_index=i, **row))
    return violations


def candidate_penalty(lines, limits, net, *, grader, stock_fit):
    """Score both owners via the original allocation/reselection call sites."""
    from shapely.ops import polygonize_full
    return polygon_penalty(polygonize_full(lines), limits, net, grader=grader, stock_fit=stock_fit)


def polygon_penalty(result, limits, net, *, grader, stock_fit, measure=None):
    """Apply the original penalty to a complete polygonize_full result."""
    polygons, cuts, dangles, invalid = result
    if len(polygons.geoms) != 1 or not (cuts.is_empty and dangles.is_empty and invalid.is_empty):
        return 1e7
    face = polygons.geoms[0]
    if not face.is_valid or face.interiors:
        return 1e7
    if limits.keys() <= {"maximum_length_mm", "maximum_width_mm"}:
        # A strict axis-aligned fit witnesses zero penalty. All other
        # orientations still go through the continuous solver.
        x, y, u, v = face.bounds
        if max(u-x, v-y) < net[0]-1e-6 and min(u-x, v-y) < net[1]-1e-6:
            return 0.
    m = measure if measure is not None else grader.classify("g2-size-candidate", face).measure
    area_cap = limits.get("maximum_area_mm2", math.inf)
    min_width = limits.get("minimum_effective_width_mm", 0)
    max_aspect = limits.get("maximum_aspect_ratio", math.inf)
    excess = max(0., face.area / area_cap - 1) if math.isfinite(area_cap) else 0.
    narrow = max(0., (min_width - m.effective_width_mm) / max(1., min_width))
    aspect = max(0., m.aspect_ratio / max_aspect - 1) if math.isfinite(max_aspect) else 0.
    # Rectangular constraints are also integrated through the tightened net.
    fit = stock_fit(list(face.exterior.coords)[:-1], *net, tolerance=0)
    stock = max(0., float(fit.best_violation)) / max(1., min(net)) if not fit.fits else 0.
    return 1000. * sum((1. + x) if x > 0 else 0. for x in (excess, narrow, aspect, stock))

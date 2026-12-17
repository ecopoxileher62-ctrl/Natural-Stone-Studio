"""Use the registered curvature rule on shared geometry before native export."""
from collections import defaultdict
from itertools import chain
from pathlib import Path
import sys

import numpy as np
from shapely.geometry import LineString

from stone_limit_generation import polygon_metrics

RECORDS = Path(__file__).resolve().parents[2] / "development/records"
RULE = RECORDS / "NSS-NATURAL-SEAM-QUALITY-001"
if str(RULE) not in sys.path:
    sys.path.insert(0, str(RULE))
import seam_quality


def thresholds(style):
    catalog = seam_quality.load_thresholds(RULE / "thresholds.json")
    if style not in catalog["styles"]:
        raise ValueError("Missing registered seam style")
    return seam_quality.style_thresholds(catalog, style)


def audit_written(path, style, expected):
    """Only the internal OF layer is in scope. An empty readback is not a pass."""
    result = seam_quality.audit_dxf(path, thresholds(style), style)
    return {
        "style": style,
        "passed": bool(expected > 0 and result["internal_seam_entities"] == expected and result["passed"]),
        "measured": result["internal_seam_entities"],
        "duplicate": result["duplicate_seam_entities"],
        "failures": dict(result["failures"]),
        "offending_seams": [r["seam_id"] for r in result["offenders"]],
    }


def redistributed(points, run):
    """Spread the existing bend over arc length with a smooth quadratic.

    Use the measured signed depth, with exact endpoints. No inserted corners.
    """
    xy = np.asarray(points, dtype=float)
    chord = xy[-1] - xy[0]
    length = np.linalg.norm(chord)
    if length <= 1e-6:
        return
    normal = np.array([-chord[1], chord[0]]) / length
    offsets = (xy - xy[0]) @ normal
    i = int(np.argmax(np.abs(offsets)))
    if abs(offsets[i]) <= 1e-6:
        return
    t = np.r_[0., np.cumsum(np.linalg.norm(np.diff(xy, axis=0), axis=1))]
    t = (t / t[-1])[:, None]
    smooth = xy[0] + t * chord + 4 * t * (1 - t) * offsets[i] * normal
    # The least motion first. A final local option leaves all points beyond
    # the offending run fixed and tapers to zero at both ends.
    for weight in (0.25, 0.5, 1.):
        yield {"points": xy + weight * (smooth - xy), "family": "redistribute"}
    if run["end"] <= run["start"]:
        return
    loc = slice(run["start"], run["end"] + 1)
    u = t[loc] - t[loc][0]
    u = u / u[-1]
    for sign in (1, -1):
        local = xy.copy()
        local[loc] += sign * 16 * u**2 * (1 - u)**2 * offsets[i] * 0.15 * normal
        yield {"points": local, "family": "local_taper"}


def coordinate(edges, style, profile, seed, net, limits):
    """Select once per shared edge. Keep both endpoints and all wall spans exact.

    This is called in the isolated native worker. Locked geometry modules
    must already be bootstrapped there. Global/native checks run after export.
    """
    import regions
    import seam_curvature

    rules = thresholds(style)
    rng = np.random.default_rng([seed, 20261214, ord(style)])
    lines = [LineString(e["points"]) for e in edges]
    incident = defaultdict(list)
    for idx, e in enumerate(edges):
        for owner in e["owners"]:
            incident[owner].append(idx)

    def valid_owner(owner):
        try:
            row = regions.stone([lines[j] for j in incident[owner]])
            return not row["hard"] and not polygon_metrics(
                row["face"], row["measure"], limits, net, regions.exact_stock_fit
            )["violations"]
        except (ValueError, AssertionError):
            return False

    output = list(edges)
    changes = []
    for idx, edge in enumerate(edges):
        if len(edge["owners"]) != 2:
            continue
        original = edge["points"]
        before = seam_quality.seam_metrics(original, rules, style)
        if before["passed"]:
            continue
        if edge.get("source_interval") is not None:
            raise ValueError("Cannot modify a native wall as an interior seam")
        def fallback():
            # Defer the full profile search if the existing shape suffices.
            candidates = seam_curvature.candidates_for_seam(original, profile, rng, rules)
            yield from candidates[:20]
            yield from candidates[-6:]

        choices = chain(redistributed(original, before["straight_run"]), fallback())
        rejected = defaultdict(int)
        for attempt, item in enumerate(choices, 1):
            points = np.array(item["points"], dtype=float, copy=True)
            # Some existing candidates round to five decimals, including
            # junctions. Restore exact contacts before evaluating either owner.
            points[0], points[-1] = original[0], original[-1]
            if not seam_quality.seam_metrics(points, rules, style)["passed"]:
                rejected["curvature"] += 1
                continue
            lines[idx] = LineString(points)
            if lines[idx].is_simple and all(valid_owner(o) for o in edge["owners"]):
                output[idx] = dict(edge, points=points.tolist())
                changes.append({"edge": idx, "owners": edge["owners"], "start": original[0],
                                "before": before["failures"], "family": item["family"], "attempt": attempt})
                break
            rejected["owner_or_topology"] += 1
        else:
            raise ValueError(f"Unresolved seam {idx} at {original[0]} mm: {before['failures']}, rejected={dict(rejected)}")
    return output, changes

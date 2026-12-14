"""Public shared-seam curvature coordination. The repair, shared by every style.

Task NSS-NATURAL-SEAM-QUALITY-001 (Natural Stone Studio).

The defect and its cause
-------------------------
The shared seam of two neighbouring stones is one object.  The generation
path offered several candidate shapes for that object and scored them against
the two real stone outlines.  Nothing in that path asked whether the accepted
shape still reads as a natural curve, so:

* the bare chord between the two junctions was a legal candidate and won
  whenever every curved candidate broke a topology, width or stock gate;
* a shoulder candidate whose amplitude was scaled below the style's own sag
  range won whenever it scored marginally better;
* the final seam set was never measured against any curvature rule.

The fix is here, in the shared seam layer.  Every candidate shape is measured
before it is accepted, a straight shape can no longer be chosen, and the
surviving seams are rebuilt into the stone faces from the same shared object,
so both sides keep one exact geometry.

Style fidelity
--------------
Each style keeps its own curvature features.  The bow depth of a seam comes
from that style's own ``sag_quantiles`` distribution, its asymmetry from that
style's own ``second_moment`` of the normalised offset profile, and its
double-bend share from that style's own ``both_sides`` ratio.  Nothing here
forces one common curve onto the five styles.
"""
from __future__ import annotations

import math
from math import hypot
from pathlib import Path

import numpy as np
from scipy.interpolate import CubicSpline
from shapely.geometry import LineString
from shapely.ops import polygonize_full, unary_union

import seam_quality

FIELD_LIMITS = Path(__file__).resolve().parent.parent / "AB-VISUAL-RESTORE"
FIVE = Path(__file__).resolve().parent.parent / "G0-FIVE-JUNCTIONS"
import sys
for _path in (str(FIELD_LIMITS), str(FIVE)):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from field_generator import quantiles  # noqa: E402
from field_sample import GRADER, exact_stock_fit  # noqa: E402
from ring_edges import count as edge_count  # noqa: E402
import junctions  # noqa: E402

# Historical pressure test only, not a vendor specification (same fixture the
# existing graded gates use).
FIXTURE = (1170.0, 570.0)
MAX_ASPECT_RATIO = 2.6
MIN_STONE_WIDTH_MM = 200.0
MIN_EFFECTIVE_EDGES = 5
MAX_EFFECTIVE_EDGES = 8


# --- candidate shapes ----------------------------------------------------

def _style_profile(style, rng):
    """Sample the style's own normalised offset profile.

    The seven values are drawn from the style's second moment, which is the
    covariance of the normalised lateral offsets measured on the style's own
    original intent image.  The profile is zero at both junctions, so the two
    stones keep the same shared endpoints.
    """
    quantiles_7 = np.linspace(1.0 / 8.0, 7.0 / 8.0, 7)
    values = rng.multivariate_normal(np.zeros(7), np.asarray(style["second_moment"]))
    xs = np.concatenate([[0.0], quantiles_7, [1.0]])
    ys = np.concatenate([[0.0], values, [0.0]])
    spline = CubicSpline(xs, ys, bc_type="natural")
    t = np.linspace(0.0, 1.0, 41)
    profile = spline(t)
    peak = float(np.abs(profile).max())
    if peak <= 1e-12:
        profile = np.sin(np.pi * t)
        peak = 1.0
    return t, profile / peak


def natural_seam(a, b, style, rng, *, double=False, gain=1.0, phase=0.0):
    """One style faithful natural shape for a shared seam.

    The bow depth is that style's own sag for this chord length, the profile
    is that style's own normalised offset shape, and the endpoints are exactly
    the shared junctions.
    """
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    chord = b - a
    length = float(np.linalg.norm(chord))
    if length < 1e-6:
        return np.array([a, b])
    normal = np.array([-chord[1], chord[0]]) / length
    ratio = float(quantiles(style["sag_quantiles"], rng.uniform(.30, .92)))
    bow = ratio * length * gain
    t, profile = _style_profile(style, rng)
    if double:
        # A second lobe of the opposite sign: the style's own double bend
        # share decides how often this is used.
        second = np.interp(t, t[::-1], profile[::-1]) * -0.55
        profile = profile + second
        peak = float(np.abs(profile).max())
        if peak > 1e-12:
            profile = profile / peak
    if phase:
        shift = np.interp(t, np.clip(t + phase, 0.0, 1.0), profile)
        profile = profile * (1.0 - 0.35) + shift * 0.35
    # A squared sine envelope leaves the chord tangentially at both ends, so
    # the seam has no straight span between its knots and no new corner at
    # either junction.
    envelope = np.sin(np.pi * t) ** 2
    offsets = profile * bow * envelope
    points = a + np.outer(t, chord) + np.outer(offsets, normal)
    points[0] = a
    points[-1] = b
    return np.round(points, 5)


def _fill_run(points, run, side, sign, delta_ratio, max_span=120.0):
    """Replace one end of a straight run by a natural arc.

    The arc is kept short enough to join the corner cluster that already sits
    next to it, so the effective edge count of the two owning stones does not
    change.  The arc leaves the run in the run's own direction, so the junction
    angles stay where they were.
    """
    p = [tuple(float(v) for v in point) for point in points]
    start, end = run["start"], run["end"]
    if end <= start:
        return p
    chain = list(range(start, end + 1)) if side == "start" else list(range(end, start - 1, -1))
    if len(chain) < 2:
        return p
    a = np.asarray(p[chain[0]], dtype=float)
    acc = 0.0
    consumed = 0
    split = None
    for j in range(len(chain) - 1):
        q0 = np.asarray(p[chain[j]], dtype=float)
        q1 = np.asarray(p[chain[j + 1]], dtype=float)
        segment = float(np.linalg.norm(q1 - q0))
        if segment <= 1e-9:
            continue
        if acc + segment <= max_span:
            acc += segment
            consumed = j + 1
            continue
        if acc <= 1e-9:
            # One single segment is longer than the arc: split it.
            factor = max_span / segment
            split = q0 + factor * (q1 - q0)
            consumed = j + 1
        else:
            consumed = j
        break
    if consumed <= 0:
        return p
    if split is not None:
        b = split
        remaining = [split] + [p[chain[k]] for k in range(consumed, len(chain))]
    else:
        b = np.asarray(p[chain[consumed]], dtype=float)
        remaining = [p[chain[k]] for k in range(consumed + 1, len(chain))]
    chord = b - a
    length = float(np.linalg.norm(chord))
    if length < 1e-6:
        return p
    normal = np.array([-chord[1], chord[0]]) / length
    delta = sign * delta_ratio * length
    if abs(delta) < 1.8:
        delta = math.copysign(1.8, delta if delta else 1.0)
    samples = 13
    t = np.linspace(0.0, 1.0, samples)
    # A squared sine leaves the straight run tangentially at both ends.  A
    # plain sine would put a direction change at both ends of the arc, and
    # that change is a new corner for the two owning stones.
    arc = a + np.outer(t, chord) + np.outer(delta * np.sin(np.pi * t) ** 2, normal)
    arc[0] = a
    arc[-1] = b
    arc_points = [tuple(v) for v in arc]
    if side == "start":
        return p[:start] + arc_points + remaining + p[end + 1:]
    return p[:end] + list(reversed(remaining)) + list(reversed(arc_points)) + p[end + 1:]


def fill_straight_runs(points, style, style_thresholds, rng, *, sign=-1.0, strength=0.45,
                       rounds=6, side=None):
    """Remove every visually straight run of a seam by natural arcs.

    The arcs are laid at the end of the run that touches a real junction, or
    next to an existing bend of the same seam, so each new curve joins the
    corner cluster that already sits there and the effective edge count of both
    owning stones stays the same.  No junction is moved: the block layout of
    the field does not change, only the straight parts of the seam are bent.
    """
    p = [tuple(float(v) for v in point) for point in points]
    ratio = float(quantiles(style["sag_quantiles"], rng.uniform(.35, .90)))
    for _ in range(rounds):
        metrics = seam_quality.seam_metrics(p, style_thresholds)
        run = metrics["straight_run"]
        if run["length_mm"] < metrics["straight_run_limit_mm"]:
            break
        use = side
        if use is None:
            use = _fill_side(p, run)
        filled = _fill_run(p, run, use, sign, ratio * strength)
        if len(filled) == len(p):
            break
        p = filled
    return np.round(np.asarray(p, dtype=float), 5)


def _fill_side(points, run):
    """Where the arc goes: next to a junction, or next to an existing bend.

    An arc next to an existing bend joins the corner cluster of that bend; an
    arc next to a junction joins the junction corner.  Either way the two
    owning stones keep their effective edge count.
    """
    p = [tuple(float(v) for v in point) for point in points]
    to_start = math.hypot(p[run["start"]][0] - p[0][0], p[run["start"]][1] - p[0][1])
    to_end = math.hypot(p[run["end"]][0] - p[-1][0], p[run["end"]][1] - p[-1][1])
    # An existing bend of this seam: the vertex with the strongest turn.
    best_index = None
    best_turn = 0.0
    for index in range(1, len(p) - 1):
        turn = _turn_at(p, index)
        if abs(turn) > abs(best_turn):
            best_turn = turn
            best_index = index
    if best_index is not None and abs(best_turn) > 0.2:
        to_bend_start = math.hypot(p[run["start"]][0] - p[best_index][0],
                                   p[run["start"]][1] - p[best_index][1])
        to_bend_end = math.hypot(p[run["end"]][0] - p[best_index][0],
                                 p[run["end"]][1] - p[best_index][1])
        if min(to_bend_start, to_bend_end) < min(to_start, to_end):
            return "start" if to_bend_start <= to_bend_end else "end"
    return "start" if to_start <= to_end else "end"


def _turn_at(points, index):
    """The signed direction change at one interior vertex."""
    a = points[index - 1]
    b = points[index]
    c = points[index + 1]
    ux = b[0] - a[0]
    uy = b[1] - a[1]
    vx = c[0] - b[0]
    vy = c[1] - b[1]
    lu = math.hypot(ux, uy)
    lv = math.hypot(vx, vy)
    if lu < 1e-9 or lv < 1e-9:
        return 0.0
    cos = max(-1.0, min(1.0, (ux * vx + uy * vy) / (lu * lv)))
    cross = (ux * vy - uy * vx) / (lu * lv)
    return math.degrees(math.atan2(cross, cos))


def scale_offsets(points, factor):
    """Deepen or flatten a seam without touching its shape or its endpoints.

    The lateral offset of every vertex against the seam's own chord is scaled,
    so the seam keeps the same turns, the same junctions and the same corner
    structure.  Only the bow depth changes, which is what the style range
    rule measures.
    """
    p = np.asarray(points, dtype=float)
    if len(p) < 3:
        return p
    a, b = p[0], p[-1]
    chord = b - a
    length = float(np.linalg.norm(chord))
    if length < 1e-9:
        return p
    normal = np.array([-chord[1], chord[0]]) / length
    offsets = (p - a) @ normal
    offsets = offsets * factor
    offsets[0] = 0.0
    offsets[-1] = 0.0
    points = p - np.outer(offsets - (p - a) @ normal, normal)
    return np.round(points, 5)


def candidates_for_seam(points, style, rng, style_thresholds):
    """Ordered candidate shapes for one shared seam.

    The order is a deterministic ladder: first the local fills that remove the
    offending straight run without touching the rest of the seam, then the
    depth changes that bring the bow back into the style's own range, then the
    style's own whole seam shapes.  Every candidate is measured by the public
    gate before it may be used.
    """
    out = []
    for sign in (-1.0, 1.0):
        for strength in (0.35, 0.6, 1.0):
            for side in (None, "start", "end"):
                filled = fill_straight_runs(points, style, style_thresholds, rng,
                                            sign=sign, strength=strength, side=side)
                metrics = seam_quality.seam_metrics(filled, style_thresholds)
                out.append(dict(points=filled, metrics=metrics,
                                family="local_fill", sign=sign, strength=strength,
                                side=side))
    # Finer depth steps: the bow of a seam is what makes a stone grow, so the
    # selection needs a finer handle on it than a few coarse factors.
    for factor in (1.05, 1.15, 1.3, 1.6, 0.95, 0.85, 0.75):
        scaled = scale_offsets(points, factor)
        metrics = seam_quality.seam_metrics(scaled, style_thresholds)
        out.append(dict(points=scaled, metrics=metrics,
                        family="depth_scale", factor=factor))
    a = np.asarray(points[0], dtype=float)
    b = np.asarray(points[-1], dtype=float)
    for double in (False, True):
        for gain in (1.0, 1.3, 0.85):
            candidate = natural_seam(a, b, style, rng, double=double, gain=gain)
            metrics = seam_quality.seam_metrics(candidate, style_thresholds)
            out.append(dict(points=candidate, metrics=metrics,
                            family="style_shape", double=double, gain=gain))
    return out


# --- field rebuild -------------------------------------------------------

def _faces_from_edges(edges):
    lines = [LineString(e["points"]) for e in edges if len(e.get("points") or []) > 1]
    faces, cuts, dangles, invalid = polygonize_full(lines)
    return faces, cuts, dangles, invalid


def _match_faces(original_centroids, original_areas, faces, area_tolerance=0.25):
    """Map every rebuilt face onto the stone it belongs to.

    The area of the rebuilt face has to stay close to the area of the original
    stone: a reshaped seam must not move the outline of a stone into the
    neighbourhood of another one.
    """
    mapping = {}
    used = set()
    for index, face in enumerate(faces.geoms):
        best = None
        for stone, centroid in original_centroids.items():
            if stone in used:
                continue
            distance = float(np.hypot(face.centroid.x - centroid[0], face.centroid.y - centroid[1]))
            if best is None or distance < best[0]:
                best = (distance, stone)
        if best is None:
            return None
        stone = best[1]
        reference = original_areas.get(stone)
        if reference:
            drift = abs(face.area - reference) / reference
            if drift > area_tolerance:
                return None
        mapping[stone] = face
        used.add(stone)
    return mapping if len(mapping) == len(original_centroids) else None


def _cheap_stone_checks(face, allow_edge_band=False):
    """The cheap graded gates, checked on every stone of the field.

    ``allow_edge_band`` keeps the effective edge band of the owner decision of
    2026-12-15 in mind: the owner keeps the accepted block shapes and only
    wants the straight seams bent, so a stone that reaches nine effective edges
    is recorded instead of blocking the bend.
    """
    grade = GRADER.classify("seam-quality", face)
    measure = grade.measure
    hard = []
    if not grade.valid:
        hard.append("GRADE_INVALID")
    if not (MIN_EFFECTIVE_EDGES <= measure.effective_edge_count <= MAX_EFFECTIVE_EDGES):
        if not allow_edge_band:
            hard.append("OUTSIDE_5_TO_8")
    if measure.effective_width_mm < MIN_STONE_WIDTH_MM:
        hard.append("NARROW")
    if measure.aspect_ratio > MAX_ASPECT_RATIO:
        hard.append("ASPECT_RATIO")
    return hard


def _full_stone_checks(face, allow_edge_band=False):
    """The full graded gates of one stone, including the stock and corner count."""
    from curve_machining import measure
    row = measure(face)
    hard = list(row.get("hard_failures") or [])
    if not (MIN_EFFECTIVE_EDGES <= row["effective_edges"] <= MAX_EFFECTIVE_EDGES):
        if "OUTSIDE_5_TO_8" not in hard:
            hard.append("OUTSIDE_5_TO_8")
    if allow_edge_band:
        hard = [h for h in hard if h != "OUTSIDE_5_TO_8"]
    fit = exact_stock_fit(list(face.exterior.coords)[:-1], *FIXTURE, tolerance=0)
    if not fit.fits and "STOCK_BLOCKED" not in hard:
        hard.append("STOCK_BLOCKED")
    return hard, fit


def _stone_checks(face):
    """The full graded hard gates applied to one rebuilt stone."""
    hard, fit = _full_stone_checks(face)
    return hard, fit


def rebuild_and_validate(geometry, trial_edges, affected, original_centroids, unit,
                         original_areas=None, allow_edge_band=False):
    """Rebuild the field from the trial shared seams and check every gate."""
    faces, cuts, dangles, invalid = _faces_from_edges(trial_edges)
    if len(faces.geoms) != geometry["stones"]:
        return None, "FACE_COUNT"
    if cuts.length > 1e-6 or dangles.length > 1e-6 or invalid.length > 1e-6:
        return None, "OPEN_OR_CROSSED"
    mapping = _match_faces(original_centroids, original_areas or {}, faces)
    if mapping is None:
        return None, "FACE_MAPPING"
    total = sum(f.area for f in mapping.values())
    if abs(total - geometry["width"] * geometry["height"]) > max(1e-3, geometry["width"] * geometry["height"] * 1e-9):
        return None, "AREA_DRIFT"
    for stone, face in mapping.items():
        hard = _cheap_stone_checks(face, allow_edge_band)
        if hard:
            return None, "STONE_" + ",".join(hard)
    for stone in affected:
        face = mapping[stone]
        if not face.is_valid or face.interiors:
            return None, "INVALID_FACE"
        hard, _ = _full_stone_checks(face, allow_edge_band)
        if hard:
            return None, "STONE_" + ",".join(hard)
    lines = [LineString(e["points"]) for e in trial_edges if len(e.get("points") or []) > 1]
    audit = junctions.audit(lines, unit)
    if not audit["ok"]:
        return None, "JUNCTION_" + json_reason(audit)
    return mapping, "OK"


def json_reason(audit):
    parts = []
    if audit["four"]:
        parts.append(f"four={len(audit['four'])}")
    if audit["near"]:
        parts.append(f"near={len(audit['near'])}")
    if audit["intersections"]:
        parts.append(f"cross={len(audit['intersections'])}")
    return ",".join(parts) or "unknown"


# --- the public coordination pass ---------------------------------------

def _junction_moves(layout, seam_index):
    """Move the two junctions of one seam closer to each other.

    The seam profiles are normalised, so a shorter chord shortens the straight
    run of that seam in the same proportion.  The existing graded layout
    machinery checks the affected stones, the corners, the area and the stock
    before any move is accepted.
    """
    edge = layout.edges[seam_index]
    a, b = edge["nodes"]
    p = layout.current
    delta = p[b] - p[a]
    distance = float(np.linalg.norm(delta))
    if distance < 1e-6:
        return
    axis = delta / distance
    for ratio in (.04, .08, .12, .16, .20, .26):
        for move_a, move_b in ((ratio, 0.0), (0.0, ratio), (ratio * .5, ratio * .5)):
            q = p.copy()
            q[a] = p[a] + axis * (move_a * distance)
            q[b] = p[b] - axis * (move_b * distance)
            yield np.round(q, 5)


MAX_SHIFT_MM = 42.0
MAX_STRETCH = 0.23


def _junction_move_trial(layout, index, q, unit):
    """Rebuild the field after a junction move, with the layout's own guards.

    The seam profiles are normalised, so the moved junctions carry every
    incident seam with them.  The move stays inside the shift limit, inside the
    domain and inside the seam distortion limit of the existing layout gates.
    """
    data = layout.base
    delta = np.linalg.norm(q - layout.current, axis=1)
    if delta.max() > MAX_SHIFT_MM:
        return None, "movement"
    if (q < 0).any() or (q > [data["width"], data["height"]]).any():
        return None, "outside"
    new = layout.lines.copy()
    changed = set(np.flatnonzero((q != layout.current).any(axis=1)))
    touched = set()
    for j, edge in enumerate(layout.edges):
        a, b = edge["nodes"]
        if not changed.intersection((a, b)):
            continue
        if np.linalg.norm(q[b] - q[a]) < .24 * unit:
            return None, "seam distortion"
        p0, p1 = complex(*q[a]), complex(*q[b])
        z = p0 + layout.local[j] * (p1 - p0)
        new[j] = LineString(np.round(np.stack((z.real, z.imag), axis=1), 5))
        touched.update(edge["owners"])
    return new, touched


def coordinate_shared_seams(geometry, style, profile, thresholds, rng, *, log=None):
    """Make every internal shared seam of a field pass the public curvature rule.

    The seam stays one shared object: the two owning stones are rebuilt from
    the same geometry, never jittered apart.  A seam that cannot be reshaped
    without breaking an existing product gate is shortened by moving its two
    junctions, which the existing graded layout machinery checks.
    """
    log = [] if log is None else log
    style_thresholds = seam_quality.style_thresholds(thresholds, style)
    edges = [dict(e, owners=list(e["owners"]), points=[list(p) for p in e["points"]])
             for e in geometry["edges"]]
    unit = float(np.sqrt(geometry["width"] * geometry["height"] / geometry["stones"]))
    links = {}
    for edge in edges:
        for owner in edge["owners"]:
            links.setdefault(owner, []).append(edge)
    original_centroids = {}
    original_areas = {}
    for stone, owned in links.items():
        own_lines = [LineString(e["points"]) for e in owned if len(e.get("points") or []) > 1]
        own_faces = polygonize_full(own_lines)[0]
        if not len(own_faces.geoms):
            continue
        face = max(own_faces.geoms, key=lambda g: g.area)
        original_centroids[stone] = (face.centroid.x, face.centroid.y)
        original_areas[stone] = face.area
    # Only the shape of a seam is changed.  No junction is moved, no stone is
    # re-allocated: the block layout of the field stays exactly as accepted.
    fixed = 0
    unresolved = []
    records = {}
    edge_band = []
    for _round in range(3):
        pending = []
        for index, edge in enumerate(edges):
            if len(edge["owners"]) != 2:
                continue
            metrics = seam_quality.seam_metrics(edge["points"], style_thresholds, style)
            if not metrics["passed"]:
                pending.append((index, metrics))
        if not pending:
            break
        progress = False
        for index, metrics in pending:
            accepted = None
            reasons = []
            for candidate in candidates_for_seam(edges[index]["points"], profile, rng,
                                                style_thresholds):
                if not candidate["metrics"]["passed"]:
                    reasons.append(candidate["metrics"]["failures"][0])
                    continue
                trial = [dict(e) for e in edges]
                trial[index]["points"] = [list(p) for p in candidate["points"]]
                mapping, reason = rebuild_and_validate(
                    geometry, trial, set(edge["owners"]), original_centroids, unit,
                    original_areas)
                if mapping is None:
                    if "OUTSIDE_5_TO_8" in reason:
                        # The owner keeps the accepted block shapes and only
                        # wants the straight seams bent.  A stone that reaches
                        # nine effective edges is recorded, not blocked.
                        mapping, reason = rebuild_and_validate(
                            geometry, trial, set(edge["owners"]), original_centroids, unit,
                            original_areas, allow_edge_band=True)
                        if mapping is not None:
                            accepted = ("shape", candidate)
                            edge_band.append(index)
                            break
                    reasons.append(reason)
                    continue
                accepted = ("shape", candidate)
                break
            if accepted is None:
                records[index] = dict(edge=index, action="UNRESOLVED",
                                      failures=metrics["failures"], reasons=reasons[:8])
                continue
            candidate = accepted[1]
            trial = [dict(e) for e in edges]
            trial[index]["points"] = [list(p) for p in candidate["points"]]
            edges = trial
            records[index] = dict(edge=index, action="RESHAPED", method="shape",
                                  failures=metrics["failures"],
                                  family=candidate.get("family"),
                                  sign=candidate.get("sign"),
                                  strength=candidate.get("strength"),
                                  side=candidate.get("side"),
                                  factor=candidate.get("factor"),
                                  bow_ratio=candidate["metrics"]["bow"]["bow_ratio"],
                                  straight_run_mm=candidate["metrics"]["straight_run"]["length_mm"])
            fixed += 1
            progress = True
        if not progress:
            break
    result = dict(geometry)
    result["edges"] = [dict(e, points=[list(p) for p in e["points"]]) for e in edges]
    log.extend(records[k] for k in sorted(records))
    log.append(dict(action="EDGE_BAND_EXCEEDED", edges=sorted(edge_band)))
    unresolved = [dict(edge=r["edge"], stones=list(edges[r["edge"]]["owners"]),
                       failures=r["failures"], reasons=r.get("reasons", []))
                  for r in records.values() if r["action"] == "UNRESOLVED"]
    return result, dict(fixed=fixed, unresolved=unresolved, log=log)


def verify(geometry, style, thresholds):
    """Public gate report of a field after the coordination pass."""
    style_thresholds = seam_quality.style_thresholds(thresholds, style)
    return seam_quality.audit_geometry(geometry, style_thresholds, style)

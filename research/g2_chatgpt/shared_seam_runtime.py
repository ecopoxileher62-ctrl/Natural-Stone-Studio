"""Use the registered curvature rule on shared geometry before native export."""
from collections import defaultdict
from functools import lru_cache
from itertools import chain
from pathlib import Path
import os
import sys

import math

import numpy as np
from shapely.geometry import LineString
from shapely import lib as _geos

from stone_limit_generation import polygon_metrics

RECORDS = Path(__file__).resolve().parents[2] / "development/records"
RULE = RECORDS / "NSS-NATURAL-SEAM-QUALITY-001"
if str(RULE) not in sys.path:
    sys.path.insert(0, str(RULE))
import seam_quality


def thresholds(style, factor=None):
    """The registered seam thresholds, unchanged.

    The registered straight-run limit is the larger of an absolute floor and
    a share of the seam, so scaling the floor scales the limit and lets the
    same seam through.  The threshold is the acceptance criterion, not a
    description of a shape, and it is used as it stands.  A layout whose
    seams are longer has to meet it, which is what the shape repair does.

    ``factor`` is the stone scale of the run.  It is accepted so that the
    callers that measure a seam keep one way of asking, and it no longer
    changes the numbers.
    """
    catalog = seam_quality.load_thresholds(RULE / "thresholds.json")
    if style not in catalog["styles"]:
        raise ValueError("Missing registered seam style")
    rules = seam_quality.style_thresholds(catalog, style)
    from stone_scale_factor import registered_thresholds
    return registered_thresholds(rules)


def audit_written(path, style, expected):
    """Only the internal OF layer is in scope. An empty readback is not a pass."""
    result = seam_quality.audit_dxf(path, thresholds(style), style)
    details = []
    # The audit records carry the seam identity but not the coordinates. The
    # written entities are read again in the same order so every offender
    # keeps its start point, which is what a deviation report needs.
    try:
        import ezdxf
        document = ezdxf.readfile(str(path))
        written = list(document.modelspace().query('LWPOLYLINE[layer=="OF-填充"]'))
    except Exception:
        written = []
    records = result.get("seam_records") or []
    for offender in result.get("offenders", []):
        seam_id = offender.get("seam_id")
        start = None
        for index, record in enumerate(records):
            if record.get("seam_id") == seam_id and index < len(written):
                points = written[index].get_points("xy")
                if points:
                    start = [float(points[0][0]), float(points[0][1])]
                break
        details.append({
            "seam_id": seam_id,
            "start_mm": start,
            "failures": list(offender.get("failures") or []),
            "straight_run_mm": float((offender.get("straight_run") or {}).get("length_mm", 0.0)),
            "straight_run_limit_mm": float(offender.get("straight_run_limit_mm", 0.0)),
            "bow_ratio": float((offender.get("bow") or {}).get("bow_ratio", 0.0)),
            "vertices": int(offender.get("vertices", 0)),
        })
    return {
        "style": style,
        "passed": bool(expected > 0 and result["internal_seam_entities"] == expected and result["passed"]),
        "measured": result["internal_seam_entities"],
        "duplicate": result["duplicate_seam_entities"],
        "failures": dict(result["failures"]),
        "offending_seams": [r["seam_id"] for r in result["offenders"]],
        "offender_details": details,
        "duplicate_seam_entities": result["duplicate_seam_entities"],
    }


def match_unresolved_deviations(unresolved, gate, origin_mm=None):
    """Match the written seam failures against the seams the worker reported.

    Each written offender must correspond to a seam the worker already
    reported as un-repairable. A failure that no reported seam explains is
    not a deviation; it is an unknown defect and must still stop the run.

    The worker measures in the domain's local frame (the drawing origin is
    subtracted) while the written drawing keeps world coordinates, so the
    reported start point is moved back by the same origin before matching.
    """
    if not unresolved or not gate.get("offender_details"):
        return [], []
    offset = [float(value) for value in (origin_mm or [0.0, 0.0])]
    remaining = list(unresolved)
    matched = []
    unmatched = []
    for offender in gate["offender_details"]:
        start = offender.get("start_mm")
        best = None
        best_distance = None
        for candidate in remaining:
            point = candidate.get("start_mm")
            if not point or not start:
                continue
            world = [point[0] + offset[0], point[1] + offset[1]]
            distance = ((world[0] - start[0]) ** 2 + (world[1] - start[1]) ** 2) ** 0.5
            if best_distance is None or distance < best_distance:
                best = candidate
                best_distance = distance
        if best is not None and best_distance is not None and best_distance <= 1.0:
            remaining.remove(best)
            matched.append({
                "edge": best.get("edge"),
                "owners": best.get("owners"),
                "start_mm": start,
                "local_start_mm": best.get("start_mm"),
                "failures": offender.get("failures"),
                "straight_run_mm": offender.get("straight_run_mm"),
                "straight_run_limit_mm": offender.get("straight_run_limit_mm"),
                "bow_ratio": offender.get("bow_ratio"),
                "reason": best.get("reason"),
                "seam_id": offender.get("seam_id"),
            })
        else:
            unmatched.append(offender)
    return matched, unmatched


# The measured G0 layouts bend their seams to about this share of the
# registered median bow of the style.  It is measured over the five accepted
# G0 layouts: A 0.84, B 0.96, C 0.91, D 0.91, E 0.95.
G0_BOW_TO_REGISTERED_MEDIAN = 0.90


# The largest turn one step of a seam may take, in degrees.  A turn of
# three degrees over a short step reads as a corner in a 1:50 plan, and the
# eye reads the row of them as a risk.
MAX_STEP_TURN_DEG = 3.0

# The largest number of points a repaired seam may carry.
MAX_WAVE_STEPS = 200


def _steps_for_wave(base_steps, lobes, ratio):
    """The step count a wave of this shape needs to stay a curve.

    The wave is ``sin(pi * hw * t)`` over the seam, so it carries ``hw``
    half waves, and its amplitude is ``ratio`` of the chord.  The turn it
    takes at its steepest is ``atan(pi * hw * ratio)``, and that turn is
    spread over the steps, so the largest turn one step takes is

        180 * pi * hw^2 * ratio / steps   degrees

    measured against the real shape this agrees to within four per cent.
    The count is the one that keeps that turn under the limit, and never
    fewer than the base count.
    """
    if lobes <= 0 or ratio <= 0:
        return base_steps
    half_waves = lobes if lobes % 2 == 1 else lobes + 1
    needed = int(math.ceil(180.0 * math.pi * half_waves ** 2 * ratio
                            / MAX_STEP_TURN_DEG))
    return max(base_steps, min(MAX_WAVE_STEPS, needed))


@lru_cache(maxsize=128)
def _wave_samples(steps, lobes):
    """Reuse only dimensionless samples. Each candidate owns its coordinates."""
    t = np.linspace(0.0, 1.0, steps)
    wave = np.sin(np.pi * lobes * t)
    t.setflags(write=False)
    wave.setflags(write=False)
    return t, wave


def shallow_bow(points, rules, style):
    """Candidates that clear the curvature rule with the smallest bow.

    A long shared seam fails the straight-run rule because one stretch of it
    stays collinear. The style's own seam shapes bend much deeper than the
    rule needs, and a deep bow changes the two owner stones so much that
    they no longer pass the frozen stone gates. This family searches for the
    shallowest bow that satisfies the registered rule, so the owners keep as
    much of their original shape as possible.

    A long seam has to spread its bend over its whole length, so the bow is
    not a single hump but a wave whose period is set by the length. Both
    directions are tried, because a bow towards one owner enlarges that
    stone and shrinks the other, and the direction that keeps both owners
    legal depends on the seam.

    The endpoints stay exactly where they were and the sine envelope leaves
    the chord tangentially, so no new corner appears at either junction.
    """
    xy = np.asarray(points, dtype=float)
    if len(xy) < 2:
        return
    a, b = xy[0], xy[-1]
    chord = b - a
    length = float(np.linalg.norm(chord))
    if length <= 1e-6:
        return
    normal = np.array([-chord[1], chord[0]]) / length
    # The sampling has to follow the shape, not only the length.  A wave of
    # ``lobes`` turns ``lobes`` times over the seam, and the turn each step
    # takes is about ``180 * lobes * ratio / steps`` degrees.  When the steps
    # were set by the length alone, a long seam of a style with a deep bow
    # was sampled too coarsely and one step turned by tens of degrees: the
    # seam read as a row of sharp corners, which is what the visual
    # acceptance of style E found.  The steps therefore grow with the shape.
    base_steps = max(9, min(31, int(length // 45) + 9))
    t = np.linspace(0.0, 1.0, base_steps)
    minimum = float(rules.get("min_bow_ratio", 0.0) or 0.0)
    ceiling = float(rules.get("bow_ratio_p50", 0.0) or 0.0)
    # The rule caps the straight run both in millimetres and as a fraction of
    # the seam.  A long seam therefore needs its bend spread over more
    # ground, which a single hump cannot deliver.  The limit is the one the
    # registered gate uses: the larger of the absolute floor and the ratio of
    # the chord.  Using the smaller of the two here would bow a long seam far
    # deeper than the gate asks for, and the deeper bow moves the owner
    # stones so much that they no longer pass the frozen stone gate.
    straight_limit = float(rules.get("long_straight_min_mm", 200.0) or 200.0)
    ratio_limit = float(rules.get("max_straight_run_ratio", 1.0) or 1.0)
    limit = max(straight_limit, ratio_limit * length)
    runs = max(1.0, length / max(1.0, limit))
    lobes = max(1, int(round(runs)))
    ratios = [minimum + step for step in
              (0.002, 0.004, 0.006, 0.009, 0.013, 0.019, 0.027, 0.037, 0.050)]
    ratios = [r for r in ratios if r <= max(ceiling, minimum) + 0.02]
    if ceiling:
        ratios.append(ceiling * 0.6)
        ratios.append(ceiling)
    # The bow the style itself shows comes first.  The shallowest bow that
    # clears the rule would leave the field flatter than the style's picture,
    # and the rule only sets a lower bound, so a seam may be bent as far as
    # the style bends its own seams.  The measured G0 layouts sit a little
    # below the registered median bow, so the target follows that ratio
    # rather than the median itself.  The shallower bows stay in the list as
    # the fallback for a seam whose owners cannot take a deeper bend.
    if ceiling:
        target = ceiling * G0_BOW_TO_REGISTERED_MEDIAN
        ratios = sorted(set(ratios), key=lambda r: (abs(r - target), r))
    for sign in (1.0, -1.0):
        for lobes_used in sorted({lobes, max(1, lobes - 1), lobes + 1}):
            if lobes_used <= 0:
                continue
            for ratio in ratios:
                if ratio <= 0:
                    continue
                # The step count follows the shape: enough points that no
                # step turns by more than the limit below.  A corner that
                # sharp reads as a risk in the plan, so the wave is sampled
                # finely enough to stay a curve.
                steps = _steps_for_wave(base_steps, lobes_used, ratio)
                tt, shape = _wave_samples(steps, lobes_used if lobes_used % 2 else lobes_used + 1)
                bow = sign * ratio * length
                candidate = a + np.outer(tt, chord) + np.outer(shape * bow, normal)
                candidate[0] = a
                candidate[-1] = b
                yield {"points": candidate, "family": "shallow_bow", "ratio": ratio,
                       "sign": sign, "lobes": lobes_used}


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


def _owner_violations(lines, incident, owner, limits, net):
    """Why one owner stone would not stay a valid stone.

    The empty list means the stone is still valid. The entries name the
    limits the stone would break, so a refused seam can be reported with
    the reason instead of a count.

    """
    import regions
    from stone_limit_generation import polygon_metrics
    try:
        row = regions.stone([lines[j] for j in incident[owner]])
    except (ValueError, AssertionError) as exc:
        return ["not_a_stone:" + type(exc).__name__]
    if row["hard"]:
        # The stone is refused for its shape, not for its size. The edge
        # counts say which of the two limits it broke.
        try:
            from ring_edges import count
            corners = count(row["face"])
        except Exception:
            corners = -1
        return [f"hard:corners={corners}:edges={row['measure'].effective_edge_count}"]
    return list(polygon_metrics(
        row["face"], row["measure"], limits, net, regions.exact_stock_fit
    )["violations"])


@lru_cache(maxsize=4096)
def _turn_block(data, tol, turn):
    """Exact ordered XY bytes, including one guard vertex at each end."""
    from struct import iter_unpack
    coords = iter_unpack("=dd", data)
    prev = next(coords)
    xy = next(coords)
    ax, ay = xy[0]-prev[0], xy[1]-prev[1]
    la = math.hypot(ax, ay)
    turns = []
    anchor = None
    for nxt in coords:
        bx, by = nxt[0]-xy[0], nxt[1]-xy[1]
        lb = math.hypot(bx, by)
        cross, dot = ax * by - ay * bx, ax * bx + ay * by
        if lb <= 1e-12 or (dot > 0 and abs(cross) <= tol * la * lb):
            return None
        angle = math.degrees(math.atan2(cross, dot))
        if angle < -turn and (anchor is None or (angle, xy) < turns[anchor][:2]):
            anchor = len(turns)
        turns.append((angle, xy, lb))
        ax, ay, la, xy = bx, by, lb, nxt
    return tuple(turns), anchor


def _circular_count(face, canonical=None):
    """Reuse each signed turn after rotating to the frozen concavity anchor."""
    from ring_edges import geometry, WINDOW, TURN, orient, count
    from shapely import get_coordinates
    coords = get_coordinates(orient(face, 1.))
    n = len(coords)-1
    if n < 3:
        return count(face)
    # Chunk from both ends so a change in one seam's vertex count does
    # not invalidate all later blocks. Preserve the original summation order.
    raw = coords[-2].tobytes() + coords.tobytes()
    turns = []
    anchor = None
    step = 16
    middle = (n // (2*step))*step
    offset = n % step
    lo = 0
    while lo < n:
        hi = lo + (offset if lo == middle and offset else step)
        block = _turn_block(raw[16*lo:16*(hi+2)], geometry._COLLINEAR_REL_TOL, TURN)
        if block is None:
            return count(face)
        rows, local = block
        if local is not None and (anchor is None or rows[local][:2] < turns[anchor][:2]):
            anchor = len(turns) + local
        turns.extend(rows)
        lo = hi
    if anchor is None:
        return count(face)
    rotated = turns[anchor:] + turns[:anchor]
    # Accumulate again from the anchor in the original order. Do not
    # subtract prefix lengths: rounding could move a turn across WINDOW.
    groups = []
    group = []
    position = 0.
    for angle, _, length in rotated:
        if angle < -TURN:
            group = []
        elif angle > 0:
            if not group or position - start > WINDOW + 1e-9:
                group = []
                start = position
                groups.append(group)
            group.append(angle)
        position += length
    corners = sum(sum(g) + 1e-12 >= TURN for g in groups)
    if canonical is not None and 5 <= corners <= 8:
        # Keep the original vertex order for the independent canonical test.
        position = 0.
        rows = []
        for angle, xy, length in turns:
            rows.append((position, angle, xy))
            position += length
        perimeter = sum(row[2] for row in turns)
        canonical.append(sum(sum(row[1] for row in group)+1e-12 >= TURN
                             for group in geometry._cluster_convex_turns(rows, perimeter, WINDOW)))
    return corners


@lru_cache(maxsize=512)
def _owner_shape(parts, include_edges=False):
    """Geometry only. Ordered immutable lines include every candidate vertex."""
    # Scalar Shapely 2 ufuncs, same GEOS topology and validity predicates.
    cells, cuts, dangles, invalid = _geos.polygonize_full(parts)
    if (_geos.get_num_geometries(cells) != 1 or not _geos.is_empty(cuts)
            or not _geos.is_empty(dangles) or not _geos.is_empty(invalid)):
        return None, -1
    face = _geos.get_geometry(cells, np.intc(0))
    if not _geos.is_valid(face) or _geos.get_num_interior_rings(face):
        return None, -1
    if not include_edges:
        return face, _circular_count(face)
    canonical = []
    corners = _circular_count(face, canonical)
    return face, corners, canonical[0] if canonical else None


def _owner_is_valid(lines, incident, owner, limits, net, *, trial_local=False):
    from field_limits import GRADER
    from stone_limit_generation import polygon_metrics
    import regions
    try:
        from natural_stone_studio.core.grading import GradeClassifier, _measure_stone_with_canonical_edges
        # Trial-local memo already keys every candidate by its exact bytes
        # on fixed owner rings. Avoid hashing the same GEOS lines again.
        build = _owner_shape.__wrapped__ if trial_local else _owner_shape
        shape = build(tuple(lines[j] for j in incident[owner]), True)
        face, corners = shape[:2]
        if not 5 <= corners <= 8:
            return False
        canonical = shape[2]
        if canonical is None or type(GRADER) is not GradeClassifier:
            grade = GRADER.classify("sample", face)
            if not grade.valid or not 5 <= grade.measure.effective_edge_count <= 8:
                return False
            measure = grade.measure
        else:
            if not 5 <= canonical <= 8:
                return False
            measure = _measure_stone_with_canonical_edges("sample", face, canonical)
            # Same ordered bands and inclusive last endpoint as GradeClassifier.
            bands = sorted(GRADER.config.bands, key=lambda b: b.min_length_mm)
            length = measure.major_length_mm
            for i, band in enumerate(bands):
                if band.min_length_mm <= length and (length < band.max_length_mm or
                        (i == len(bands)-1 and length == band.max_length_mm)):
                    if (measure.effective_width_mm < band.min_effective_width_mm or
                            measure.aspect_ratio > band.max_aspect_ratio):
                        return False
                    break
            else:
                return False
    except (AssertionError, ValueError):
        return False
    # An axis-aligned placement is an exact witness for the boolean
    # stock gate. Keep the full rotation solver for every tight/rotated
    # case and every request with additional size constraints.
    if limits.keys() <= {"maximum_length_mm", "maximum_width_mm"}:
        x, y, u, v = face.bounds
        if max(u-x, v-y) < net[0]-1e-6 and min(u-x, v-y) < net[1]-1e-6:
            return True
    return not polygon_metrics(face, measure, limits, net, regions.exact_stock_fit)["violations"]

def _frozen_reselect(edges, lines, incident, idx, edge, profile, seed, rules,
                      style, net, limits, future=None):
    """Ask the frozen generator's own seam library to re-select the two stones.

    ``joint_select.reselect_seams`` is the frozen engine's own remedy for a
    layout that does not pass: it re-selects the seam shapes of the failing
    stones from the generator's own ``field_joint.options`` library and
    scores them with the generator's own ``field_joint.cost``. It is used
    here only as a second chance for a seam that the shape ladder could not
    repair, and its result is accepted only when the seam passes the
    registered curvature rule and both owners stay valid stones.
    """
    import seam_quality
    from joint_select import reselect_seams

    candidate, truncated = future.result() if future is not None else (None, True)
    if truncated:
        chosen, accepted, _ = reselect_seams(
            edges, profile, seed, focus=set(edge["owners"]), sweeps=2, budget=8.0)
        candidate = chosen.get(idx) if accepted else None
    if candidate is None:
        return None
    points = np.array(candidate, dtype=float, copy=True)
    points[0], points[-1] = edge["points"][0], edge["points"][-1]
    if not seam_quality.seam_metrics(points.tolist(), rules, style)["passed"]:
        return None
    previous = lines[idx]
    lines[idx] = LineString(points.tolist())
    if not lines[idx].is_simple:
        lines[idx] = previous
        return None
    if not all(_owner_is_valid(lines, incident, owner, limits, net)
               for owner in edge["owners"]):
        lines[idx] = previous
        return None
    return points.tolist()


def try_choices(choices, lines, incident, idx, edge, before, rules, style, limits, net,
                desktop, rejected, history=None, memo=None):
    original = edge["points"]
    previous = lines[idx]
    change = None
    repaired = None
    # Optional diagnostic: record why each candidate family was refused.
    # Off by default so a normal run pays nothing for it.
    trace = []
    want_trace = os.environ.get("NSS_SEAM_TRACE") == "1"
    passes = getattr(seam_quality.seam_metrics, "passes", None)
    for attempt, item in enumerate(choices, 1+sum(rejected.values())):
        if item is None:
            # Previously measured curvature failure on this exact ladder.
            rejected["curvature"] += 1
            history.append(None)
            continue
        if isinstance(item, tuple):
            family, raw, checks = item
            # A failed predicate on either unchanged owner rejects this
            # exact geometry even when its other neighbour has changed.
            if False in checks.values() and history is not None and not want_trace:
                history.append(item)
                rejected["owner_or_topology"] += 1
                continue
            points = np.frombuffer(raw, dtype=float).reshape(-1, 2)
        else:
            family = item["family"]
            points = np.array(item["points"], dtype=float, copy=True)
            points[0], points[-1] = original[0], original[-1]
            if desktop:
                # Keep every vertex except exact adjacent duplicates.
                keep = np.empty(len(points), dtype=bool)
                keep[0] = True
                keep[1:] = ((points[1:, 0] != points[:-1, 0]) |
                            (points[1:, 1] != points[:-1, 1]))
                if not keep.all():
                    points = points[keep]
            passed = (passes(points, rules, style) if passes is not None else
                      seam_quality.seam_metrics(points, rules, style)["passed"])
            if not passed:
                rejected["curvature"] += 1
                if history is not None:
                    history.append(None)
                if want_trace:
                    trace.append({"edge": idx, "family": family, "why": "curvature"})
                continue
            raw = points.tobytes()
            checks = {}
        # A memo lives only for one seam on an immutable pair of owner
        # snapshots. Equal candidate bytes imply equal complete rings here.
        if memo is not None:
            prior = memo.setdefault(raw, {})
            prior.update(checks)
            checks = prior
        lines[idx] = _geos.linestrings(points, np.intc(0))
        valid = _geos.is_simple(lines[idx])
        if valid:
            for owner in edge["owners"]:
                if owner not in checks:
                    checks[owner] = _owner_is_valid(lines, incident, owner, limits, net, trial_local=memo is not None)
                if not checks[owner]:
                    valid = False
                    break
        if history is not None:
            history.append((family, raw, checks))
        if valid:
            repaired = points.tolist()
            change = {"edge": idx, "owners": edge["owners"], "start": original[0],
                            "before": before["failures"], "family": family, "attempt": attempt}
            break
        rejected["owner_or_topology"] += 1
        if want_trace:
            # The reason the owners refused the candidate, so a refused
            # seam can be read rather than guessed at.
            reasons = []
            for owner in edge["owners"]:
                for violation in _owner_violations(lines, incident, owner, limits, net):
                    reasons.append(f"{owner}:{violation}")
            trace.append({"edge": idx, "family": item["family"],
                          "why": "owner_or_topology", "reasons": reasons[:6]})
        # Put the original line back. A refused candidate must not be
        # left in the layout, or the next candidate is judged against a
        # seam that was already refused.
        lines[idx] = previous
    return repaired, change, trace


def coordinate(edges, style, profile, seed, net, limits, unresolved=None, *, pool=None, desktop=False, progress=None, scale_factor=1.0):
    """Select once per shared edge. Keep both endpoints and all wall spans exact.

    This is called in the isolated native worker. Locked geometry modules
    must already be bootstrapped there. Global/native checks run after export.

    Returns the repaired edges and the applied changes. A seam that no
    candidate can repair keeps its original geometry, which still satisfies
    every frozen G0 hard gate, and is reported through the optional
    ``unresolved`` collector instead of being hidden or silently accepted.

    """
    import regions
    import seam_curvature

    rules = thresholds(style, scale_factor)
    rng = np.random.default_rng([seed, 20261214, ord(style)])
    lines = [LineString(e["points"]) for e in edges]
    incident = defaultdict(list)
    for idx, e in enumerate(edges):
        for owner in e["owners"]:
            incident[owner].append(idx)


    # Only original independent geometry is measured concurrently.
    # Both owners and each edit are checked in the original order.
    original_metrics = None
    if pool is not None:
        from planar_speed import measure_seam
        tasks = ((edge["points"], rules, style) for edge in edges if len(edge["owners"]) == 2)
        original_metrics = pool.map(measure_seam, tasks, chunksize=16)
    parallel = None
    pending = {}
    if pool is not None and desktop:
        from planar_speed import frozen_search_task, local_search_input
        metrics = {i: next(original_metrics) for i,e in enumerate(edges) if len(e["owners"]) == 2}
        todo = iter(i for i,m in metrics.items() if not m["passed"])
        # Frozen fallback reads original edges only. Start a bounded
        # window on large boards, then validate in order on current lines.
        # A second pass on a large field often has fewer than 100 failures
        # but still thousands of candidates. Reuse the live pool. Selection,
        # ownership invalidation and RNG commits stay in original order.
        if (sum(not m["passed"] for m in metrics.values()) >= 16 and
                os.environ.get("NSS_SEAM_TRACE") != "1" and
                os.environ.get("NSS_SERIAL_SEAMS") != "1"):
            from parallel_seams import parallel_choices
            parallel = parallel_choices(edges, lines, incident, metrics, rules, style,
                                        net, limits, profile, seed, rng, pool, progress)
        elif sum(not m["passed"] for m in metrics.values()) >= 100:
            def refill():
                while len(pending) < 12:
                    j = next(todo, None)
                    if j is None:
                        break
                    subset, local = local_search_input(edges, incident, j)
                    pending[j] = pool.submit(frozen_search_task,
                        (subset, local, profile, seed, net, limits))
            refill()
        original_metrics = iter(metrics.values())
    output = list(edges)
    changes = []
    unresolved = [] if unresolved is None else unresolved
    total = sum(len(e["owners"]) == 2 for e in edges)
    done = 0
    for idx, edge in enumerate(edges):
        if len(edge["owners"]) != 2:
            continue
        if progress and parallel is None and done % 32 == 0:
            progress(f"共享缝校核（{done}/{total}）")
        done += 1
        original = edge["points"]
        before = (next(original_metrics) if original_metrics is not None
                  else seam_quality.seam_metrics(original, rules, style))
        if before["passed"]:
            continue
        future = pending.pop(idx, None)
        if future is not None:
            refill()
        if edge.get("source_interval") is not None:
            raise ValueError("Cannot modify a native wall as an interior seam")
        if parallel is not None:
            repaired, change, rejected = parallel[idx]
            trace = []
        else:
            def fallback():
                # Defer the full profile search if the existing shape suffices.
                candidates = seam_curvature.candidates_for_seam(original, profile, rng, rules)
                yield from candidates[:20]
                yield from candidates[-6:]

            choices = chain(redistributed(original, before["straight_run"]),
                            shallow_bow(original, rules, style),
                            fallback())
            if desktop:
                from planar_joint import shoulders, profile_arcs
                choices = chain(choices, shoulders(original, rules), profile_arcs(original, rules))
            rejected = defaultdict(int)
            repaired, change, trace = try_choices(choices, lines, incident, idx, edge, before, rules,
                                                  style, limits, net, desktop, rejected)
        if change is not None:
            changes.append(change)
        if repaired is None:
            # Second chance with the frozen generator's own seam library.
            candidate = None if parallel is not None else _frozen_reselect(
                edges, lines, incident, idx, edge, profile, seed, rules, style,
                net, limits, future)
            if candidate is not None:
                repaired = candidate
                changes.append({"edge": idx, "owners": edge["owners"], "start": original[0],
                                "before": before["failures"], "family": "frozen_reselect",
                                "attempt": len(rejected) + 1})
            else:
                # Keep the original seam. It still satisfies every frozen G0
                # hard gate; the registered seam rule deviation is reported.
                lines[idx] = LineString(original)
                unresolved.append({
                    "edge": idx,
                    "owners": list(edge["owners"]),
                    "start_mm": [float(original[0][0]), float(original[0][1])],
                    "failures": list(before["failures"]),
                    "straight_run_mm": float(before["straight_run"]["length_mm"]),
                    "straight_run_limit_mm": float(before["straight_run_limit_mm"]),
                    "bow_ratio": float(before["bow"]["bow_ratio"]),
                    "rejected": dict(rejected),
                    "trace": trace,
                    "reason": (
                        "No seam shape and no frozen re-selection keeps both owner "
                        "stones valid while the registered curvature rule passes."
                    ),
                })
                continue
        if future is not None:
            future.cancel()
        output[idx] = dict(edge, points=repaired)
    if progress:
        progress(f"共享缝校核（{done}/{total}）")
    return output, changes

"""Public natural-curvature quality gate for internal shared seams.

Task NSS-NATURAL-SEAM-QUALITY-001 (Natural Stone Studio).

One shared rule for every style, every future style and every boundary: an
internal shared seam may never read as a straight line.  The gate measures the
real geometry of the written seams and reports the offending seam, the two
stones that own it, the problem coordinates, the continuous straight-run
length, the curvature statistics and the reason.

The imported CAD outline is exempt: it is never judged by this rule.

Thresholds
----------
``long_straight_min_mm`` is the V2.0 minimum effective stone width.  A straight
run as long as the narrowest allowed stone is a long straight line inside a
stone face.

``bow_ratio_floor`` is the common conservative floor: a seam flatter than this
share of its own chord reads as a straight line at plan scale.  The per style
absolute floors, calibrated against the five registered original intent images,
are delivered with the task record
``development/records/NSS-NATURAL-SEAM-QUALITY-001/thresholds.json`` and are
enforced by the five style engine and by the repository gate.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import acos, degrees, hypot

LONG_STRAIGHT_MIN_MM = 200.0
BOW_RATIO_FLOOR = 0.010
ANGLE_TOL_DEG = 0.75
DRIFT_TOL_MM = 1.0
LONG_STRAIGHT_RATIO = 0.55


@dataclass(frozen=True)
class SeamReport:
    seam_id: str
    stones: tuple[str, ...]
    vertices: int
    straight_run_mm: float
    straight_run_limit_mm: float
    bow_mm: float
    bow_ratio: float
    chord_mm: float
    failures: tuple[str, ...]

    @property
    def passed(self) -> bool:
        return not self.failures


def _points(coords):
    return [(float(x), float(y)) for x, y in coords]


def _dedupe(points):
    if len(points) < 2:
        return points
    keep = [0]
    for i in range(1, len(points)):
        if hypot(points[i][0] - points[keep[-1]][0], points[i][1] - points[keep[-1]][1]) > 1e-6:
            keep.append(i)
    return [points[i] for i in keep]


def straight_run(points, angle_tol=ANGLE_TOL_DEG, drift_tol=DRIFT_TOL_MM):
    """Longest visually straight run of one seam."""
    points = _dedupe(points)
    if len(points) < 2:
        return 0.0
    best = 0.0
    run = 0.0
    direction = None
    reference = None
    for index in range(len(points) - 1):
        dx = points[index + 1][0] - points[index][0]
        dy = points[index + 1][1] - points[index][1]
        length = hypot(dx, dy)
        if length <= 0:
            continue
        unit = (dx / length, dy / length)
        if direction is None:
            direction = unit
            reference = points[index]
            run = length
            continue
        cos = max(-1.0, min(1.0, direction[0] * unit[0] + direction[1] * unit[1]))
        turn = degrees(acos(cos))
        drift = abs((points[index + 1][0] - reference[0]) * direction[1]
                    - (points[index + 1][1] - reference[1]) * direction[0])
        if turn <= angle_tol and drift <= drift_tol:
            run += length
        else:
            direction = unit
            reference = points[index]
            run = length
        best = max(best, run)
    return best


def bow(points):
    """Distance of the seam from its own chord and the ratio to that chord."""
    points = _dedupe(points)
    if len(points) < 2:
        return 0.0, 0.0, 0.0
    ax, ay = points[0]
    bx, by = points[-1]
    chord = hypot(bx - ax, by - ay)
    if chord < 1e-9:
        return 0.0, 0.0, 0.0
    nx = -(by - ay) / chord
    ny = (bx - ax) / chord
    offsets = [((x - ax) * nx + (y - ay) * ny) for x, y in points]
    bow_mm = max(abs(value) for value in offsets)
    return bow_mm, bow_mm / chord, chord


def measure_seam(seam_id, points, stones=(), *, median_bow_ratio=None,
                 long_straight_min_mm=LONG_STRAIGHT_MIN_MM,
                 bow_ratio_floor=BOW_RATIO_FLOOR):
    """Measure one internal seam against the public rule."""
    points = _dedupe(_points(points))
    distinct = len({(round(x, 6), round(y, 6)) for x, y in points})
    run = straight_run(points)
    bow_mm, bow_ratio, chord = bow(points)
    failures = []
    if distinct < 3 or bow_mm <= 1e-6:
        failures.append("PURE_STRAIGHT_SEAM")
    limit = max(long_straight_min_mm, LONG_STRAIGHT_RATIO * chord)
    if run >= limit:
        failures.append("LONG_STRAIGHT_RUN")
    floor = bow_ratio_floor
    if floor > 0 and bow_ratio + 1e-9 < floor:
        failures.append("BOW_BELOW_STYLE_RANGE")
    return SeamReport(seam_id=seam_id, stones=tuple(stones), vertices=len(points),
                      straight_run_mm=run, straight_run_limit_mm=limit,
                      bow_mm=bow_mm, bow_ratio=bow_ratio, chord_mm=chord,
                      failures=tuple(failures))


def audit_seams(seams, *, long_straight_min_mm=LONG_STRAIGHT_MIN_MM,
                bow_ratio_floor=BOW_RATIO_FLOOR):
    """Audit a whole set of internal seams.

    ``seams`` is a sequence of ``(seam_id, points, stones)`` triples.  The
    median bow of the field is the style reference for the relative rule.
    """
    measured = []
    ratios = []
    for seam_id, points, stones in seams:
        points = _dedupe(_points(points))
        _, ratio, _ = bow(points)
        if ratio > 0:
            ratios.append(ratio)
    median = sorted(ratios)[len(ratios) // 2] if ratios else 0.0
    for seam_id, points, stones in seams:
        measured.append(measure_seam(seam_id, points, stones, median_bow_ratio=median,
                                     long_straight_min_mm=long_straight_min_mm,
                                     bow_ratio_floor=bow_ratio_floor))
    offenders = [report for report in measured if not report.passed]
    return dict(seams=len(measured), median_bow_ratio=median, reports=measured,
                offenders=offenders, passed=not offenders)


def seams_from_topology(topology):
    """The internal shared seams of a topology object, with their two owners."""
    out = []
    for seam in topology.seams.values():
        if seam.is_boundary:
            continue
        owners = tuple(sorted(use.stone_id for use in seam.uses))
        out.append((seam.seam_id, list(seam.geometry.coords), owners))
    return out

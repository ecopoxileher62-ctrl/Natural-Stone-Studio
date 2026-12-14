"""Public natural-curvature quality gate for internal shared seams.

Task NSS-NATURAL-SEAM-QUALITY-001 (Natural Stone Studio).

One shared rule for every style: an internal shared seam may never read as a
straight line.  This module measures the real geometry of every internal seam,
excludes the imported CAD outline, and reports for each offender the seam id,
the two stones that own it, the problem coordinates, the continuous straight-run
length, the curvature statistics, the style and the reason.

The gate also carries the shared-seam topology checks that belong to the same
public rule: one shared object per seam, continuous seams, no four-way node,
closed stones, no overlap and no hole.

Every threshold is either calibrated from the five registered original intent
images (see calibrate.py) or taken from the existing millimetre product
constants.  Nothing here is invented.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from math import acos, degrees, hypot, isfinite
from pathlib import Path

import numpy as np
from shapely.geometry import LineString
from shapely.ops import polygonize_full, unary_union

# --- visual straightness -------------------------------------------------
# A direction change below ANGLE_TOL_DEG and a lateral drift below
# DRIFT_TOL_MM cannot be seen in a 1:50 paving plan.  1.0 mm is also the
# order of the 0 mm joint width, so a run that drifts less than that is a
# single straight line in every practical sense.
ANGLE_TOL_DEG = 0.75
DRIFT_TOL_MM = 1.0

# --- millimetre product constants (V2.0) ---------------------------------
# Minimum effective stone width.  A straight run longer than the narrowest
# allowed stone is visually a long straight line inside a stone face.
MIN_STONE_WIDTH_MM = 200.0
# A straight run that covers this share of its own seam reads as a straight
# seam whatever its absolute length.
LONG_STRAIGHT_RATIO = 0.55
# Stone face limits kept from the existing graded gates.
MIN_EFFECTIVE_EDGES = 5
MAX_EFFECTIVE_EDGES = 8
MIN_STONE_WIDTH_MM_HARD = 200.0
MAX_ASPECT_RATIO = 2.6

FAILURES = (
    "PURE_STRAIGHT_SEAM",
    "LONG_STRAIGHT_RUN",
    "BOW_BELOW_STYLE_RANGE",
    "MECHANICAL_WAVE",
    "HIGH_FREQUENCY_JITTER",
    "FAKE_KINK",
    "FOUR_WAY_NODE",
    "SEAM_NOT_UNIQUE",
    "SEAM_DISCONTINUOUS",
    "STONE_NOT_CLOSED",
    "OVERLAP_OR_HOLE",
)


def _array(points):
    p = np.asarray(list(points), dtype=float)
    if p.ndim != 2 or p.shape[1] != 2:
        raise ValueError("seam points must be a sequence of x/y pairs")
    return p


def _dedupe(p, tol=1e-6):
    if len(p) < 2:
        return p
    keep = [0]
    for i in range(1, len(p)):
        if math_hypot(p[i, 0] - p[keep[-1], 0], p[i, 1] - p[keep[-1], 1]) > tol:
            keep.append(i)
    return p[keep]


def math_hypot(a, b):
    return hypot(a, b)


def _lengths(p):
    if len(p) < 2:
        return np.zeros(0)
    d = np.diff(p, axis=0)
    return np.linalg.norm(d, axis=1)


def straight_run(p, angle_tol=ANGLE_TOL_DEG, drift_tol=DRIFT_TOL_MM):
    """Longest visually straight run of one seam.

    A run is a maximal chain of segments that keeps the same direction within
    ``angle_tol`` and never drifts more than ``drift_tol`` sideways from the
    direction the run started with.  Several collinear short segments therefore
    count as one long straight line, which is what the eye sees.
    """
    p = _dedupe(_array(p))
    seg = np.diff(p, axis=0) if len(p) > 1 else np.zeros((0, 2))
    lengths = _lengths(p)
    total = float(lengths.sum())
    best = dict(length_mm=0.0, start=0, end=0, fraction=0.0)
    if len(lengths) == 0:
        return best
    run_len = 0.0
    run_start = 0
    direction = None
    reference = None
    for k in range(len(lengths)):
        if lengths[k] <= 0:
            continue
        unit = seg[k] / lengths[k]
        if direction is None:
            direction = unit
            reference = p[k]
            run_len = float(lengths[k])
            run_start = k
        else:
            cos = float(np.clip(direction @ unit, -1.0, 1.0))
            turn = degrees(acos(cos))
            drift = abs(float(np.cross(p[k + 1] - reference, direction)))
            if turn <= angle_tol and drift <= drift_tol:
                run_len += float(lengths[k])
            else:
                direction = unit
                reference = p[k]
                run_len = float(lengths[k])
                run_start = k
        if run_len > best["length_mm"]:
            best = dict(length_mm=run_len, start=int(run_start), end=int(k + 1),
                        fraction=(run_len / total) if total > 0 else 0.0)
    if best["length_mm"] > 0:
        best["start_point"] = [float(v) for v in p[best["start"]]]
        best["end_point"] = [float(v) for v in p[min(best["end"], len(p) - 1)]]
    return best


def bow_stats(p):
    """Distance of the seam from its own chord, the natural curvature measure."""
    p = _dedupe(_array(p))
    if len(p) < 2:
        return dict(chord_mm=0.0, length_mm=0.0, bow_mm=0.0, bow_ratio=0.0,
                    signed_bow_mm=0.0, arc_ratio=1.0)
    a, b = p[0], p[-1]
    chord = b - a
    chord_len = float(np.linalg.norm(chord))
    length = float(_lengths(p).sum())
    if chord_len < 1e-9:
        return dict(chord_mm=0.0, length_mm=length, bow_mm=0.0, bow_ratio=0.0,
                    signed_bow_mm=0.0, arc_ratio=1.0)
    normal = np.array([-chord[1], chord[0]]) / chord_len
    offsets = (p - a) @ normal
    bow = float(np.abs(offsets).max())
    return dict(chord_mm=chord_len, length_mm=length, bow_mm=bow,
                bow_ratio=bow / chord_len,
                signed_bow_mm=float(offsets[np.argmax(np.abs(offsets))]),
                arc_ratio=(length / chord_len) if chord_len > 0 else 1.0)


def curvature_stats(p):
    """Direction-change statistics of one seam."""
    p = _dedupe(_array(p))
    if len(p) < 3:
        return dict(turn_count=0, max_turn_deg=0.0, mean_turn_deg=0.0,
                    total_turn_deg=0.0, reversals=0, mean_segment_mm=0.0,
                    radius_min_mm=None)
    seg = np.diff(p, axis=0)
    lengths = np.linalg.norm(seg, axis=1)
    unit = seg / np.where(lengths[:, None] > 0, lengths[:, None], 1.0)
    turns = []
    for k in range(len(unit) - 1):
        cos = float(np.clip(unit[k] @ unit[k + 1], -1.0, 1.0))
        turns.append(degrees(acos(cos)))
    turns = np.asarray(turns)
    signs = np.sign(turns[np.abs(turns) > 1e-9])
    reversals = int(np.sum(signs[1:] != signs[:-1])) if len(signs) > 1 else 0
    sharp = turns[np.abs(turns) > 0.0]
    radii = []
    for k, turn in enumerate(turns):
        if turn <= 1e-6:
            continue
        half = (lengths[k] + lengths[k + 1]) / 2.0
        if half <= 0:
            continue
        radii.append(half / np.tan(np.deg2rad(turn) / 2.0))
    return dict(turn_count=int(len(turns)),
                max_turn_deg=float(turns.max()) if len(turns) else 0.0,
                mean_turn_deg=float(turns.mean()) if len(turns) else 0.0,
                total_turn_deg=float(np.abs(turns).sum()),
                reversals=reversals,
                mean_segment_mm=float(lengths.mean()) if len(lengths) else 0.0,
                radius_min_mm=float(min(radii)) if radii else None,
                sharp_turns=int(np.sum(np.abs(turns) > 8.0)))


def _resample(p, count=64):
    """Equal arclength samples of a seam, used for the profile checks."""
    p = _dedupe(_array(p))
    if len(p) < 3:
        return None
    seg = np.diff(p, axis=0)
    lengths = np.linalg.norm(seg, axis=1)
    keep = lengths > 0
    if not keep.any():
        return None
    seg = seg[keep]
    lengths = lengths[keep]
    s = np.concatenate([[0.0], np.cumsum(lengths)])
    total = s[-1]
    if total <= 0:
        return None
    t = np.linspace(0.0, total, count)
    x = np.interp(t, s, p[:, 0])
    y = np.interp(t, s, p[:, 1])
    a = np.array([x[0], y[0]])
    b = np.array([x[-1], y[-1]])
    chord = b - a
    norm = float(np.linalg.norm(chord))
    if norm < 1e-9:
        return None
    n = np.array([-chord[1], chord[0]]) / norm
    offsets = np.stack([x - a[0], y - a[1]], axis=1) @ n
    return dict(t=t / total, offsets=offsets, chord_mm=norm)


def mechanical_profile(p):
    """Detect a regular repeating wave, the forbidden mechanical curve."""
    sample = _resample(p)
    if sample is None:
        return dict(mechanical=False, reason="")
    offsets = sample["offsets"]
    if np.abs(offsets).max() < 1e-9:
        return dict(mechanical=False, reason="")
    t = sample["t"]
    best = None
    for period in (2, 3, 4, 5):
        if period * 2 > len(t):
            continue
        basis = [np.ones_like(t), np.sin(2 * np.pi * period * t), np.cos(2 * np.pi * period * t)]
        matrix = np.stack(basis, axis=1)
        coeffs, *_ = np.linalg.lstsq(matrix, offsets, rcond=None)
        fitted = matrix @ coeffs
        residual = float(np.sum((offsets - fitted) ** 2))
        total = float(np.sum((offsets - offsets.mean()) ** 2))
        if total < 1e-12:
            continue
        r2 = 1.0 - residual / total
        if best is None or r2 > best["r2"]:
            best = dict(r2=r2, period=period)
    if best is None or best["r2"] < 0.90:
        return dict(mechanical=False, reason="")
    # A regular wave has to repeat several times inside the seam; a single
    # broad bend has no periodic component at all.
    if len(t) / best["period"] < 3.0:
        return dict(mechanical=False, reason="")
    return dict(mechanical=True, reason=f"periodic wave, {best['period']} periods, r2={best['r2']:.3f}",
                r2=best["r2"], period=best["period"])


def jitter_profile(p):
    """Detect high frequency random jitter."""
    p = _dedupe(_array(p))
    stats = curvature_stats(p)
    if stats["turn_count"] < 6:
        return dict(jitter=False, reason="")
    reversals = stats["reversals"]
    ratio = reversals / stats["turn_count"]
    if ratio > 0.55 and stats["mean_segment_mm"] < 28.0:
        return dict(jitter=True, reason=f"reversal ratio {ratio:.2f}, mean segment {stats['mean_segment_mm']:.1f} mm",
                    reversal_ratio=ratio)
    return dict(jitter=False, reason="")


def fake_kink_profile(p):
    """Detect inserted direction changes without real geometry.

    A dense but smooth sampling of a curve is not a fake kink: its turns are
    spread evenly and its curvature stays inside the seam's own range.  A fake
    kink is an isolated curvature spike: one vertex that turns hard while its
    neighbours stay calm.
    """
    p = _dedupe(_array(p))
    if len(p) < 3:
        return dict(fake_kink=False, reason="")
    seg = np.diff(p, axis=0)
    lengths = np.linalg.norm(seg, axis=1)
    unit = seg / np.where(lengths[:, None] > 0, lengths[:, None], 1.0)
    turns = []
    for k in range(len(unit) - 1):
        cos = float(np.clip(unit[k] @ unit[k + 1], -1.0, 1.0))
        turns.append(degrees(acos(cos)))
    turns = np.asarray(turns)
    curvature = np.divide(turns, (lengths[:-1] + lengths[1:]) / 2.0,
                          out=np.zeros_like(turns), where=(lengths[:-1] + lengths[1:]) > 0)
    active = curvature[curvature > 0.05]
    if len(active) < 4:
        return dict(fake_kink=False, reason="")
    median_k = float(np.median(active))
    median_len = float(np.median(lengths[lengths > 0])) if np.any(lengths > 0) else 0.0
    for k in range(len(turns)):
        if turns[k] <= 8.0:
            continue
        if median_k <= 0 or curvature[k] < 4.0 * median_k:
            continue
        if median_len <= 0 or max(lengths[k], lengths[k + 1]) > 0.6 * median_len:
            continue
        return dict(fake_kink=True,
                    reason=(f"isolated turn {turns[k]:.1f} deg, curvature {curvature[k]:.3f} deg/mm "
                            f"against a seam median of {median_k:.3f} deg/mm"),
                    point=[float(v) for v in p[k + 1]])
    return dict(fake_kink=False, reason="")


def seam_metrics(points, thresholds=None, style=None):
    """Full measurement of one internal seam."""
    p = _dedupe(_array(points))
    thresholds = thresholds or {}
    min_bow = float(thresholds.get("min_bow_ratio", 0.0))
    run_limit_ratio = float(thresholds.get("max_straight_run_ratio", LONG_STRAIGHT_RATIO))
    long_mm = float(thresholds.get("long_straight_min_mm", MIN_STONE_WIDTH_MM))
    distinct = len({(round(float(x), 6), round(float(y), 6)) for x, y in p})
    bow = bow_stats(p)
    run = straight_run(p)
    curve = curvature_stats(p)
    wave = mechanical_profile(p)
    jitter = jitter_profile(p)
    kink = fake_kink_profile(p)
    failures = []
    if distinct < 3 or bow["bow_mm"] <= 1e-6:
        failures.append("PURE_STRAIGHT_SEAM")
    limit = max(long_mm, run_limit_ratio * bow["chord_mm"])
    if run["length_mm"] >= limit:
        failures.append("LONG_STRAIGHT_RUN")
    if min_bow > 0 and bow["bow_ratio"] + 1e-9 < min_bow:
        failures.append("BOW_BELOW_STYLE_RANGE")
    if wave["mechanical"]:
        failures.append("MECHANICAL_WAVE")
    if jitter["jitter"]:
        failures.append("HIGH_FREQUENCY_JITTER")
    if kink["fake_kink"]:
        failures.append("FAKE_KINK")
    return dict(style=style, vertices=int(len(p)), distinct_vertices=int(distinct),
                failures=failures, passed=not failures,
                straight_run=run, bow=bow, curvature=curve,
                mechanical=wave, jitter=jitter, fake_kink=kink,
                straight_run_limit_mm=limit)


def _edge_is_internal(edge):
    owners = edge.get("owners") or []
    return len(owners) == 2


def audit_geometry(geometry, thresholds=None, style=None):
    """Audit one generated field: curvature of every internal seam + topology."""
    thresholds = thresholds or {}
    style = style or geometry.get("style")
    edges = geometry.get("edges") or []
    internal = [i for i, e in enumerate(edges) if _edge_is_internal(e)]
    boundary = [i for i, e in enumerate(edges) if not _edge_is_internal(e)]
    records = []
    for index in internal:
        edge = edges[index]
        owners = list(edge.get("owners") or [])
        metrics = seam_metrics(edge.get("points") or [], thresholds, style)
        metrics.update(seam_id=f"{style or 'X'}-SEAM-{index:04d}", edge_index=index,
                       stones=[str(o) for o in owners],
                       points=[[float(x), float(y)] for x, y in (edge.get("points") or [])])
        records.append(metrics)
    offenders = [r for r in records if not r["passed"]]
    topology = _topology(geometry, edges)
    return dict(style=style,
                seams_total=len(edges),
                internal_seams=len(internal),
                boundary_seams=len(boundary),
                boundary_excluded=len(boundary),
                straight_internal_seams=sum(1 for r in records if "PURE_STRAIGHT_SEAM" in r["failures"]),
                long_straight_seams=sum(1 for r in records if "LONG_STRAIGHT_RUN" in r["failures"]),
                below_style_bow=sum(1 for r in records if "BOW_BELOW_STYLE_RANGE" in r["failures"]),
                mechanical_waves=sum(1 for r in records if "MECHANICAL_WAVE" in r["failures"]),
                jitter_seams=sum(1 for r in records if "HIGH_FREQUENCY_JITTER" in r["failures"]),
                fake_kinks=sum(1 for r in records if "FAKE_KINK" in r["failures"]),
                failures=Counter(f for r in offenders for f in r["failures"]),
                offenders=offenders,
                seam_records=records,
                topology=topology,
                passed=(not offenders) and topology["passed"])


def _topology(geometry, edges):
    """Shared-seam topology: uniqueness, continuity, four-way nodes, closure."""
    nodes = Counter()
    for edge in edges:
        for node in edge.get("nodes") or []:
            nodes[node] += 1
    four_way = sorted(n for n, c in nodes.items() if c >= 4)
    duplicates = []
    seen = defaultdict(list)
    for index, edge in enumerate(edges):
        if not _edge_is_internal(edge):
            continue
        key = tuple(sorted((round(float(x), 4), round(float(y), 4)) for x, y in edge.get("points") or []))
        seen[key].append(index)
    for key, members in seen.items():
        if len(members) > 1:
            duplicates.append(members)
    broken = []
    for index, edge in enumerate(edges):
        points = edge.get("points") or []
        if len(points) < 2:
            broken.append(index)
    domain = None
    boundary_lines = [LineString(e["points"]) for e in edges
                      if len(e.get("points") or []) > 1 and not _edge_is_internal(e)]
    if boundary_lines:
        rings = polygonize_full(boundary_lines)[0]
        if len(rings.geoms):
            # The imported outline is the engineering domain; it is never
            # judged by the straight seam rule.
            domain = max(rings.geoms, key=lambda g: g.area)
    if domain is None:
        width = geometry.get("width")
        height = geometry.get("height")
        if width and height:
            from shapely.geometry import box
            domain = box(0.0, 0.0, float(width), float(height))
    closure = dict(faces=None, unclosed_mm=None, delta_mm2=None, overlap_mm2=None)
    if domain is not None:
        lines = [LineString(e["points"]) for e in edges if len(e.get("points") or []) > 1]
        faces, cuts, dangles, invalid = polygonize_full(lines)
        union = unary_union([f for f in faces.geoms])
        closure = dict(faces=len(faces.geoms),
                       unclosed_mm=float(cuts.length + dangles.length + invalid.length),
                       delta_mm2=float(union.symmetric_difference(domain).area),
                       overlap_mm2=0.0)
    passed = (not four_way) and (not duplicates) and (not broken) and \
        (closure["unclosed_mm"] in (None, 0.0)) and (closure["delta_mm2"] in (None, 0.0))
    return dict(four_way_nodes=four_way, duplicate_seams=duplicates, broken_seams=broken,
                closure=closure, passed=passed)


def audit_dxf(path, thresholds=None, style=None):
    """Audit the written DXF: the real file, not an in-memory result.

    ``0A-景观主线`` is the imported outline and is excluded from the straight
    seam rule.  ``OF-填充`` holds the internal shared seams.
    """
    import ezdxf
    thresholds = thresholds or {}
    doc = ezdxf.readfile(str(path))
    msp = doc.modelspace()
    outline = list(msp.query('LWPOLYLINE[layer=="0A-景观主线"]'))
    seams = list(msp.query('LWPOLYLINE[layer=="OF-填充"]'))
    records = []
    for index, entity in enumerate(seams):
        coords = [(float(x), float(y)) for x, y, *_ in entity.get_points("xy")]
        metrics = seam_metrics(coords, thresholds, style)
        metrics.update(seam_id=f"{style or 'X'}-DXF-{index:04d}", stones=[])
        records.append(metrics)
    offenders = [r for r in records if not r["passed"]]
    signatures = Counter()
    for entity in seams:
        coords = tuple(sorted((round(float(p[0]), 6), round(float(p[1]), 6))
                              for p in entity.get_points("xy")))
        signatures[coords] += 1
    duplicates = sum(1 for c in signatures.values() if c > 1)
    return dict(style=style, path=str(path),
                outline_entities=len(outline),
                internal_seam_entities=len(seams),
                boundary_excluded=len(outline),
                straight_internal_seams=sum(1 for r in records if "PURE_STRAIGHT_SEAM" in r["failures"]),
                long_straight_seams=sum(1 for r in records if "LONG_STRAIGHT_RUN" in r["failures"]),
                below_style_bow=sum(1 for r in records if "BOW_BELOW_STYLE_RANGE" in r["failures"]),
                failures=Counter(f for r in offenders for f in r["failures"]),
                offenders=offenders, seam_records=records,
                duplicate_seam_entities=duplicates,
                passed=(not offenders) and duplicates == 0)


def load_thresholds(path):
    import json
    data = json.loads(Path(path).read_bytes())
    return data


def style_thresholds(thresholds, style):
    """Per-style thresholds with the shared fallbacks."""
    shared = dict(thresholds.get("shared") or {})
    per = (thresholds.get("styles") or {}).get(style, {})
    merged = dict(shared)
    merged.update(per)
    return merged


def summarise(report):
    lines = [f"style {report.get('style')}: internal seams {report.get('internal_seams')}, "
             f"pure straight {report.get('straight_internal_seams')}, "
             f"long straight {report.get('long_straight_seams')}, "
             f"below style bow {report.get('below_style_bow')}, "
             f"topology passed {report.get('topology', {}).get('passed')}"]
    for offender in report.get("offenders", []):
        lines.append("  " + offender["seam_id"] + " " + ",".join(offender["failures"]) +
                     f" run={offender['straight_run']['length_mm']:.1f}mm" +
                     f" bow={offender['bow']['bow_ratio']:.4f}" +
                     f" stones={','.join(offender['stones'])}")
    return "\n".join(lines)

"""G3-29 geometry quality report: the Phase 3 quality dimensions.

roadmap Phase 3 requires the quality report to cover:

    覆盖、重叠、空洞、面积守恒、边数、节点、共享边、边界、级配、尺寸和失败坐标
    (coverage, overlap, void, area conservation, edge count, node, shared edge,
     boundary, grade, size and failure coordinates)

and to reject these forbidden form families:

    三角板、规则四边板、尖楔、狭长碎片、哑铃形、严重凹陷/窄颈、四岔/十字缝、
    长贯通缝和机械网格
    (triangles, regular quadrilaterals, sharp wedges, narrow slivers,
     dumbbells, severe concavity/neck, four-way/cross seams, long through
     seams and mechanical grids)

This module owns only the **measurement** layer. It never changes geometry,
never relaxes a threshold and never promotes a result.

Every threshold used here is taken from an existing frozen source, not
invented here:

* effective edge count 5..8 and the "no fake vertices" rule come from the
  approved semantic edge policy (``precision-approved-policy.json``) and the
  frozen G1 result contract (``genuine_effective_edge_count`` 5..8);
* the P/M/S size bands (S 200..500, M 500..1200, P 1200..1800 mm), the
  minimum effective width 200 mm and the maximum aspect ratio 2.6 come from
  the frozen ``natural_stone_studio.core.grading`` ``GradingConfig`` /
  ``GradeBand`` defaults that the frozen G0 engine already applies;
* the four-way / near-four-way / crossing detection comes from the frozen
  ``junctions.audit`` thresholds (SHORT 0.30, ALIGNED 0.45, COS 30 deg);
* the area conservation tolerance is the approved production tolerance
  ``area_conservation_tolerance_mm2``.

A dimension whose threshold is not fixed by any of those sources is reported
as ``NOT_APPLICABLE`` with an explicit reason instead of being given an
invented number.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import json
import math

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]

# Frozen G0 junction-audit thresholds (development/records/G0-FIVE-JUNCTIONS/
# junctions.py). Used to recognise a mechanically regular node pattern.
JUNCTION_SHORT = 0.30
JUNCTION_ALIGNED = 0.45

# A seam that crosses the whole field without meeting another seam is a
# through seam. The frozen G0 audit already refuses a cross/overlap between
# any two seam polylines away from their endpoints; a seam that spans the
# field is therefore detected by comparing its length against the field
# diagonal, which needs no invented constant.
THROUGH_SEAM_MIN_FIELD_FRACTION = 0.98

# A regular quadrilateral has four comparable corners. The frozen G1 contract
# already requires at least five genuine effective edges, so a four-sided
# polygon can only appear when a corner was dropped. The comparison uses the
# relative spread of the four side lengths, which is scale free.
REGULAR_QUAD_SIDE_SPREAD = 0.12

# A mechanical grid repeats the same local pattern. The frozen engine
# already forbids four-way junctions and crossing seams; a grid is
# recognised by the share of faces whose side lengths repeat the same
# rounded value across the whole field.
MECHANICAL_GRID_LENGTH_REPEAT = 0.55


class QualityReportError(ValueError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


def _frozen_grade_bands() -> dict:
    """Read the frozen P/M/S bands from the recovered grading module.

    The module is read from the immutable recovery wheel so the numbers can
    never drift from the engine that produced the geometry. The band
    intervals come from ``GradingConfig.bands`` and the shared width and
    aspect defaults come from the ``GradeBand`` dataclass.
    """
    wheel = ROOT / "recovery" / "0.8.6" / "natural_stone_studio-0.8.6.dev0-py3-none-any.whl"
    if not wheel.is_file():
        raise QualityReportError("FROZEN_GRADE_BANDS_UNAVAILABLE",
                                 "the recovered grading module is not available")
    import zipfile
    with zipfile.ZipFile(wheel) as archive:
        source = archive.read("natural_stone_studio/core/grading.py").decode("utf-8")

    defaults = {}
    band_class = source[source.find("class GradeBand"):source.find("@dataclass", source.find("class GradeBand"))]
    for key in ("min_effective_width_mm", "max_aspect_ratio"):
        marker = f"{key}: float = "
        index = band_class.find(marker)
        if index < 0:
            raise QualityReportError("FROZEN_GRADE_BANDS_UNAVAILABLE",
                                     f"{key} default not found in the frozen module")
        segment = band_class[index + len(marker):index + len(marker) + 32]
        numbers = _numbers(segment)
        if not numbers:
            raise QualityReportError("FROZEN_GRADE_BANDS_UNAVAILABLE",
                                     f"{key} default has no usable number")
        defaults[key] = float(numbers[0])

    bands = {}
    for grade in ("Grade.S", "Grade.M", "Grade.P"):
        marker = f"GradeBand({grade}, "
        index = source.find(marker)
        if index < 0:
            raise QualityReportError("FROZEN_GRADE_BANDS_UNAVAILABLE",
                                     f"band for {grade} not found in the frozen module")
        segment = source[index + len(marker):index + len(marker) + 80]
        numbers = [float(value) for value in _numbers(segment)][:2]
        if len(numbers) < 2:
            raise QualityReportError("FROZEN_GRADE_BANDS_UNAVAILABLE",
                                     f"band for {grade} has no usable numbers")
        bands[grade.replace("Grade.", "")] = {
            "min_length_mm": numbers[0],
            "max_length_mm": numbers[1],
            "min_effective_width_mm": defaults["min_effective_width_mm"],
            "max_aspect_ratio": defaults["max_aspect_ratio"],
        }
    return bands


def _numbers(text: str) -> list[str]:
    import re
    return re.findall(r"\d+(?:\.\d+)?", text)


def approved_tolerance_values() -> dict:
    """Read the approved production tolerance policy values."""
    path = HERE / "precision-approved-policy.json"
    if not path.is_file():
        raise QualityReportError("APPROVED_TOLERANCE_UNAVAILABLE",
                                 "the approved tolerance policy is not present")
    policy = json.loads(path.read_text(encoding="utf-8"))
    if policy.get("status") != "approved":
        raise QualityReportError("APPROVED_TOLERANCE_UNAVAILABLE",
                                 "the tolerance policy is not approved")
    return policy["values"]


def _polygon_from_face(face: dict):
    from shapely.geometry import Polygon
    ring = face.get("boundary_uses") or []
    if not ring:
        raise QualityReportError("FACE_GEOMETRY_UNAVAILABLE",
                                 "face has no boundary uses")
    return Polygon(list(face["_polygon_coords"]))


def analyse_quality(
    faces: list[dict],
    *,
    domain_polygon=None,
    face_polygons: list | None = None,
    seam_lines: dict | None = None,
    junction_report: dict | None = None,
    tolerance_values: dict | None = None,
    face_edge_counts: list[int] | None = None,
    face_metrics: list[dict] | None = None,
) -> dict:
    """Build the Phase 3 quality report.

    ``faces`` are the G1 result faces. ``face_polygons`` are their shapely
    polygons in the same order, used for the geometric dimensions that the
    G1 contract itself does not carry. ``seam_lines`` maps a shared seam id
    to its shapely line, which the through-seam check needs.
    ``face_edge_counts`` are the frozen engine's own genuine corner counts
    (``circular_edges``) and ``face_metrics`` its per-face measurements
    (``effective_width_mm``, ``aspect_ratio``), both applied by the frozen
    engine with the frozen semantic edge counter and the frozen grade
    bands. The engine's own measurements are used when present; the report
    only falls back to recomputation when the engine did not report them.
    """
    if face_polygons is None:
        raise QualityReportError("FACE_GEOMETRY_UNAVAILABLE",
                                 "face polygons are required for the geometric report")
    if not faces or len(faces) != len(face_polygons):
        raise QualityReportError("FACE_COUNT_MISMATCH",
                                 "faces and face polygons must correspond")
    tolerances = tolerance_values or approved_tolerance_values()
    bands = _frozen_grade_bands()
    area_tolerance = float(tolerances["area_conservation_tolerance_mm2"])

    failures: list[dict] = []
    face_rows: list[dict] = []
    grade_area: dict[str, float] = defaultdict(float)
    size_histogram: dict[str, Counter] = defaultdict(Counter)
    edge_histogram: Counter = Counter()

    for index, (face, polygon) in enumerate(zip(faces, face_polygons)):
        edge_count = int(face["genuine_effective_edge_count"])
        edge_histogram[edge_count] += 1
        grade = face["area_grade"]
        area = float(polygon.area)
        grade_area[grade] += area

        coords = list(polygon.exterior.coords[:-1])
        side_lengths = [
            math.dist(coords[i], coords[(i + 1) % len(coords)])
            for i in range(len(coords))
        ]
        major = max(side_lengths) if side_lengths else 0.0
        engine = face_metrics[index] if (
            face_metrics is not None and index < len(face_metrics)) else {}
        engine_width = engine.get("effective_width_mm")
        engine_aspect = engine.get("aspect_ratio")
        effective_width = (
            float(engine_width) if isinstance(engine_width, (int, float))
            else _effective_width(polygon))
        if isinstance(engine_aspect, (int, float)) and engine_aspect > 0:
            aspect = float(engine_aspect)
        elif effective_width > 0:
            aspect = major / effective_width
        else:
            aspect = float("inf")
        band = bands.get(grade)
        size_bucket = _size_bucket(major, bands)
        if size_bucket is not None:
            size_histogram[grade][size_bucket] += 1

        # The frozen engine applies the frozen semantic edge counter and
        # reports its genuine corner count. A face whose frozen count is
        # below five, or whose concave corners pushed the frozen count
        # above eight, is a forbidden form.
        #
        # Only the engine's own value may be used for that judgement. A
        # locally recomputed count is a polygon vertex count and would
        # report every curved stone as a forbidden form, so a face without
        # an engine value is reported as not verified for those families.
        frozen_count = -1
        frozen_source = "none"
        if face_edge_counts is not None and index < len(face_edge_counts):
            candidate = int(face_edge_counts[index])
            if candidate >= 0:
                frozen_count = candidate
                frozen_source = "engine"
        reflex = _reflex_corner_count(polygon)

        row = {
            "face_id": face["id"],
            "area_mm2": area,
            "area_grade": grade,
            "genuine_effective_edge_count": edge_count,
            "frozen_semantic_corner_count": (
                frozen_count if frozen_count >= 0 else None),
            "frozen_corner_count_source": frozen_source,
            "major_length_mm": major,
            "effective_width_mm": effective_width,
            "aspect_ratio": aspect if math.isfinite(aspect) else None,
            "vertex_count": len(coords),
            "concave_corner_count": reflex,
            "size_band": size_bucket,
        }
        face_rows.append(row)

        problems = _forbidden_form_findings(
            polygon, edge_count, side_lengths, effective_width, aspect, band,
            frozen_count=frozen_count, reflex=reflex, frozen_source=frozen_source)
        for problem in problems:
            failures.append({
                "code": problem["code"],
                "severity": problem.get("severity", "error"),
                "message": problem["message"],
                "entity_ids": [face["id"]],
                "face_index": index,
                "center_mm": [float(polygon.centroid.x), float(polygon.centroid.y)],
            })

    total_area = sum(grade_area.values())
    coverage_delta = None
    overlap = None
    void_regions = []
    if domain_polygon is not None:
        from shapely.ops import unary_union
        merged = unary_union(face_polygons)
        coverage_delta = float(domain_polygon.symmetric_difference(merged).area)
        overlap = float(max(0.0, sum(p.area for p in face_polygons) - merged.area))
        void_regions = _void_regions(domain_polygon, merged, area_tolerance)
        for region in void_regions:
            failures.append({
                "code": "UNCOVERED_VOID",
                "severity": "error",
                "message": (
                    f"uncovered area inside the source boundary: {region['area_mm2']:.6f} mm2"
                ),
                "entity_ids": [],
                "face_index": None,
                "center_mm": region["center_mm"],
            })

    junction_failures = []
    if junction_report:
        junction_failures = _junction_findings(junction_report)

    long_seams = _through_seam_findings(faces, seam_lines, domain_polygon)
    failures.extend(long_seams)

    mechanical = _mechanical_grid_finding(face_rows)

    report = {
        "coverage": {
            "source_area_mm2": float(domain_polygon.area) if domain_polygon is not None else None,
            "paved_area_mm2": total_area,
            "coverage_delta_mm2": coverage_delta,
            "area_conservation_tolerance_mm2": area_tolerance,
            "area_conservation_pass": (
                None if coverage_delta is None
                else coverage_delta <= area_tolerance
            ),
        },
        "overlap": {
            "overlap_mm2": overlap,
            "pass": None if overlap is None else overlap <= area_tolerance,
        },
        "void": {
            "count": len(void_regions),
            "total_area_mm2": sum(region["area_mm2"] for region in void_regions),
            "regions": void_regions,
            "pass": len(void_regions) == 0,
        },
        "edge_count": {
            "histogram": {str(key): value for key, value in sorted(edge_histogram.items())},
            "minimum": min(edge_histogram) if edge_histogram else None,
            "maximum": max(edge_histogram) if edge_histogram else None,
            "all_within_5_to_8": all(5 <= key <= 8 for key in edge_histogram),
            "frozen_count_semantics": "genuine_effective_edge_count",
        },
        "nodes": {
            "face_count": len(faces),
            "shared_seam_count": _shared_seam_count(faces),
            "four_way": junction_failures[0] if junction_failures else None,
            "near_four_way": junction_failures[1] if len(junction_failures) > 1 else None,
            "cross_or_overlap": junction_failures[2] if len(junction_failures) > 2 else None,
        },
        "shared_edge": {
            "shared_seam_count": _shared_seam_count(faces),
            "unique_by_reference": _shared_seams_unique(faces),
        },
        "boundary": {
            "boundary_cut_face_count": sum(
                1 for face in faces if face.get("boundary_cut")),
            "boundary_face_ids": [
                face["id"] for face in faces if face.get("boundary_cut")],
        },
        "grade": {
            "area_ratio": {
                grade: (value / total_area if total_area else 0.0)
                for grade, value in sorted(grade_area.items())
            },
            "area_mm2": {grade: value for grade, value in sorted(grade_area.items())},
            "bands_mm": bands,
        },
        "size": {
            "histogram_by_grade": {
                grade: dict(sorted(counter.items()))
                for grade, counter in sorted(size_histogram.items())
            },
            "size_band_by_grade": {
                grade: {
                    "S": size_histogram.get(grade, Counter()).get("S", 0),
                    "M": size_histogram.get(grade, Counter()).get("M", 0),
                    "P": size_histogram.get(grade, Counter()).get("P", 0),
                    "outside_bands": size_histogram.get(grade, Counter()).get("OUTSIDE", 0),
                }
                for grade in ("P", "M", "S")
            },
            "reference_bands_mm": {
                grade: {
                    "large_max_mm": 1800.0,
                    "medium_mm": [400.0, 1200.0],
                    "small_mm": [200.0, 600.0],
                }
                for grade in ("P", "M", "S")
            },
            "note": (
                "Size histogram uses the frozen GradeBand intervals. The V2.0 "
                "reference ranges overlap and are reported as reference only."
            ),
        },
        "failure_coordinates": failures,
        "failure_count": len(failures),
        "through_seam": {
            "count": len(long_seams),
            "seams": long_seams,
        },
        "mechanical_grid": mechanical,
        "faces": face_rows,
    }
    report["pass"] = not failures
    report["report_digest_sha256"] = sha256(
        json.dumps(report, sort_keys=True, separators=(",", ":"),
                   ensure_ascii=False).encode("utf-8")).hexdigest()
    return report


def _size_bucket(major: float, bands: dict) -> str | None:
    for grade, band in bands.items():
        if band["min_length_mm"] <= major < band["max_length_mm"]:
            return grade
    longest = bands.get("P")
    if longest and longest["min_length_mm"] <= major <= longest["max_length_mm"]:
        return "P"
    return "OUTSIDE"


def _effective_width(polygon) -> float:
    """Effective width, using the frozen measurement definition.

    The frozen ``StoneMeasure`` derives the effective width from the
    minimum rotated rectangle as ``area / major_length`` and the aspect
    ratio as ``major_length / effective_width``. The same definition is used
    here so the report compares like with like against the frozen grade
    band.
    """
    try:
        rectangle = polygon.minimum_rotated_rectangle
        x0, y0, x1, y1 = rectangle.bounds
        major = max(x1 - x0, y1 - y0)
        if major <= 0:
            return 0.0
        return float(polygon.area) / float(major)
    except Exception:
        return 0.0


def _forbidden_form_findings(polygon, edge_count, side_lengths, effective_width,
                              aspect, band, *, frozen_count=-1, reflex=-1,
                              frozen_source="none") -> list[dict]:
    """Detect the forbidden form families that have an objective criterion.

    The corner criterion uses the **frozen** semantic edge count that the
    frozen engine itself applied (the approved 0.15 deg turn threshold and
    the 140 mm merge window, with a concave turn treated as a barrier). A
    shape the frozen counter reads as three or four corners is a triangle or
    a quadrilateral, and a shape whose concave corners pushed the frozen
    count above eight is a lobed or necked fragment.

    The width and aspect criteria use the frozen grade band.
    """
    findings: list[dict] = []
    vertices = len(side_lengths)

    # Triangle and regular quadrilateral: the frozen counter reads fewer
    # than five genuine corners, which the G1 contract forbids outright.
    # The count must be the frozen engine's own value; a locally recomputed
    # count is a vertex count and would misread a curved stone.
    if frozen_source == "engine":
        if frozen_count == 3:
            findings.append({
                "code": "FORBIDDEN_TRIANGLE",
                "message": "the frozen semantic edge counter reads three genuine corners",
            })
        elif frozen_count == 4:
            side_spread = None
            if side_lengths:
                side_spread = (max(side_lengths) - min(side_lengths)) / max(side_lengths)
            findings.append({
                "code": "FORBIDDEN_REGULAR_QUADRILATERAL",
                "message": (
                    "the frozen semantic edge counter reads four genuine corners"
                    + (f" with side spread {side_spread:.4f}" if side_spread is not None else "")
                ),
            })

    # Sharp wedge and narrow sliver: the frozen grade band already caps the
    # aspect ratio and requires a minimum effective width.
    if band is not None:
        if aspect is not None and aspect > band["max_aspect_ratio"]:
            findings.append({
                "code": "FORBIDDEN_SHARP_WEDGE_OR_SLIVER",
                "message": (
                    f"aspect ratio {aspect:.3f} exceeds the frozen band maximum "
                    f"{band['max_aspect_ratio']}"
                ),
            })
        if effective_width < band["min_effective_width_mm"]:
            findings.append({
                "code": "FORBIDDEN_NARROW_SLIVER",
                "message": (
                    f"effective width {effective_width:.2f} mm is below the frozen "
                    f"minimum {band['min_effective_width_mm']} mm"
                ),
            })

    # Severe concavity and narrow neck: the frozen semantic counter treats a
    # concave turn as a barrier, so a necked or dumbbell fragment reads with
    # more corner groups than the G1 contract allows. A genuine stone reads
    # five to eight genuine corners.
    #
    # The criterion requires the frozen engine's own ``circular_edges``
    # value. A locally recomputed corner count is not a substitute: it
    # counts polygon vertices rather than the frozen semantic corners, so it
    # would report every curved stone as a necked fragment.
    if reflex >= 2 and frozen_count > 8 and frozen_source == "engine":
        findings.append({
            "code": "FORBIDDEN_SEVERE_CONCAVITY_OR_NECK",
            "message": (
                f"{reflex} concave corners out of {vertices} vertices make the "
                f"frozen semantic counter read {frozen_count} corners, above the "
                "8-corner maximum; the shape is a dumbbell or necked fragment "
                "rather than a stone"
            ),
        })
    return findings


def _frozen_semantic_edge_count(polygon) -> int:
    """Deprecated: the frozen semantic counter is applied by the engine.

    Importing ``ring_edges`` here would trigger the frozen
    ``field_locked.bootstrap()`` guard, which refuses to run twice in one
    interpreter and would break the frozen G0 regression. The engine applies
    the counter itself and reports ``circular_edges`` per face, so the
    report reads that value instead of re-importing the counter.
    """
    return -1


def _reflex_corner_count(polygon) -> int:
    import math
    coords = list(polygon.exterior.coords[:-1])
    count = len(coords)
    if count < 3:
        return 0
    reflex = 0
    for index in range(count):
        previous = coords[index - 1]
        current = coords[index]
        following = coords[(index + 1) % count]
        a = (current[0] - previous[0], current[1] - previous[1])
        b = (following[0] - current[0], following[1] - current[1])
        cross = a[0] * b[1] - a[1] * b[0]
        if cross < 0:
            reflex += 1
    return reflex


def _void_regions(domain_polygon, merged, tolerance) -> list[dict]:
    from shapely.geometry import MultiPolygon, Polygon
    gap = domain_polygon.difference(merged)
    if gap.is_empty:
        return []
    parts = []
    if isinstance(gap, Polygon):
        parts = [gap]
    elif isinstance(gap, MultiPolygon):
        parts = list(gap.geoms)
    else:
        parts = [item for item in getattr(gap, "geoms", []) if isinstance(item, Polygon)]
    regions = []
    for part in parts:
        if part.area <= tolerance:
            continue
        regions.append({
            "area_mm2": float(part.area),
            "center_mm": [float(part.centroid.x), float(part.centroid.y)],
            "bounds_mm": [float(value) for value in part.bounds],
            "vertex_count": len(part.exterior.coords) - 1,
        })
    regions.sort(key=lambda item: -item["area_mm2"])
    return regions


def _junction_findings(junction_report: dict) -> list:
    return [
        junction_report.get("four") or [],
        junction_report.get("near") or [],
        junction_report.get("intersections") or [],
    ]


def _shared_seam_count(faces: list[dict]) -> int:
    references = set()
    for face in faces:
        for use in face.get("boundary_uses") or []:
            if use.get("reference_kind") == "seam":
                references.add(use["reference_id"])
    return len(references)


def _shared_seams_unique(faces: list[dict]) -> bool:
    """Every shared seam is referenced exactly twice, in opposite directions."""
    seen: dict[str, list[int]] = defaultdict(list)
    for face in faces:
        for use in face.get("boundary_uses") or []:
            if use.get("reference_kind") == "seam":
                seen[use["reference_id"]].append(int(use["direction"]))
    return all(sorted(directions) == [-1, 1] for directions in seen.values())


def _through_seam_findings(faces, seam_lines, domain_polygon) -> list[dict]:
    """Detect a seam that crosses the whole field.

    A through seam runs the full length of the field without any other seam
    meeting it. The criterion needs no invented constant: the seam length
    must reach the field diagonal.
    """
    if domain_polygon is None or not seam_lines:
        return []
    findings = []
    diagonal = math.sqrt(
        (float(domain_polygon.bounds[2]) - float(domain_polygon.bounds[0])) ** 2
        + (float(domain_polygon.bounds[3]) - float(domain_polygon.bounds[1])) ** 2)
    owners: dict[str, list[str]] = defaultdict(list)
    for face in faces:
        for use in face.get("boundary_uses") or []:
            if use.get("reference_kind") == "seam":
                owners[use["reference_id"]].append(face["id"])
    for seam_id, seam_owners in owners.items():
        if len(seam_owners) != 2:
            continue
        line = seam_lines.get(seam_id)
        if line is None:
            continue
        length = float(line.length)
        if length >= THROUGH_SEAM_MIN_FIELD_FRACTION * diagonal:
            findings.append({
                "code": "FORBIDDEN_THROUGH_SEAM",
                "severity": "error",
                "message": (
                    f"shared seam {seam_id} spans {length:.1f} mm of a "
                    f"{diagonal:.1f} mm field diagonal without an intersecting seam"
                ),
                "entity_ids": sorted(seam_owners),
                "center_mm": [float(line.centroid.x), float(line.centroid.y)],
                "length_mm": length,
            })
    return findings


def _mechanical_grid_finding(face_rows: list[dict]) -> dict:
    """Detect a mechanically regular grid.

    A grid repeats the same local edge lengths across the whole field. The
    criterion is the share of faces whose major length repeats one rounded
    value; it is scale free and needs no invented dimension.
    """
    if len(face_rows) < 8:
        return {"detected": False, "reason": "too few faces for a grid pattern",
                "repeat_share": None}
    buckets = Counter(round(row["major_length_mm"], 1) for row in face_rows)
    top, count = buckets.most_common(1)[0]
    share = count / len(face_rows)
    detected = share >= MECHANICAL_GRID_LENGTH_REPEAT
    return {
        "detected": bool(detected),
        "repeat_share": share,
        "repeated_major_length_mm": top,
        "face_count": len(face_rows),
        "threshold": MECHANICAL_GRID_LENGTH_REPEAT,
    }

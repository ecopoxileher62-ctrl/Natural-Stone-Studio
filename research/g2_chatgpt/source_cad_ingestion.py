"""Generic, fail-closed DXF source boundary ingestion for G1 v1.0.

The builder creates source entity/span/ring/segment mappings from exact DXF
bytes using the frozen G0 native curve reader. The verifier independently
reopens those bytes and re-evaluates every mapped native parameter interval.
It does not invoke the G0 paving generator.
"""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import tempfile
import uuid

import ezdxf
import numpy as np
from jsonschema import Draft202012Validator, FormatChecker
from shapely.geometry import LineString, Point, Polygon
from shapely.geometry.polygon import orient

from g0_generation_runtime import G0, _load_module


ROOT = Path(__file__).resolve().parents[2]
G1_SCHEMA_PATH = ROOT / "architecture" / "G1" / "schemas" / "operation-payloads.schema.json"
UNIT_TO_MM = {"mm": 1.0, "cm": 10.0, "m": 1000.0, "inch": 25.4, "feet": 304.8}
INSUNITS_TO_NAME = {0: "unitless", 1: "inch", 2: "feet", 4: "mm", 5: "cm", 6: "m"}
EPS = 1e-8
NUMERICAL_CHORD_ZERO_FLOOR_MM = 1e-12


class SourceCadIngestionError(ValueError):
    """A source CAD asset cannot be converted or verified as a G1 boundary."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


def _native_module():
    return _load_module("g2_generic_source_cad_native_reader", G0 / "native.py")


def _read_document(source_bytes: bytes):
    if not isinstance(source_bytes, (bytes, bytearray)) or not source_bytes:
        raise SourceCadIngestionError("SOURCE_CAD_BYTES_MISSING", "source CAD original bytes are required")
    path = None
    try:
        with tempfile.NamedTemporaryFile(prefix="nss-source-cad-", suffix=".dxf", delete=False) as stream:
            stream.write(bytes(source_bytes))
            path = Path(stream.name)
        document = ezdxf.readfile(path)
        return document
    except Exception as exc:
        raise SourceCadIngestionError("SOURCE_CAD_PARSE_FAILED", f"original DXF could not be reopened: {type(exc).__name__}") from exc
    finally:
        if path is not None:
            try:
                path.unlink(missing_ok=True)
            except OSError:
                pass


def _select_entities(document, entity_handles: list[str] | None):
    all_entities = list(document.modelspace())
    by_handle = {str(entity.dxf.handle): entity for entity in all_entities}
    if entity_handles is None:
        selected = all_entities
    else:
        if not isinstance(entity_handles, list) or not entity_handles:
            raise SourceCadIngestionError("SOURCE_ENTITY_SELECTION_INVALID", "entity_handles must be a non-empty list when supplied")
        requested = [str(handle) for handle in entity_handles]
        if len(requested) != len(set(requested)):
            raise SourceCadIngestionError("SOURCE_ENTITY_SELECTION_DUPLICATE", "entity_handles contains duplicates")
        missing = sorted(set(requested) - set(by_handle))
        if missing:
            raise SourceCadIngestionError("SOURCE_ENTITY_NOT_FOUND", "selected source entity handle(s) are absent: " + ",".join(missing[:8]))
        wanted = set(requested)
        selected = [entity for entity in all_entities if str(entity.dxf.handle) in wanted]
    if not selected:
        raise SourceCadIngestionError("SOURCE_ENTITY_SELECTION_EMPTY", "no source CAD entities were selected")
    return selected


def _units(document, source_units: str | None, unit_scale_to_mm: float | None):
    try:
        insunits = int(document.header.get("$INSUNITS", 0))
    except (TypeError, ValueError) as exc:
        raise SourceCadIngestionError("SOURCE_UNITS_INVALID", "DXF $INSUNITS is not an integer") from exc
    inferred = INSUNITS_TO_NAME.get(insunits)
    if inferred is None:
        raise SourceCadIngestionError("SOURCE_UNITS_UNSUPPORTED", f"DXF $INSUNITS code {insunits} is unsupported")
    if source_units is None:
        if inferred == "unitless":
            raise SourceCadIngestionError("SOURCE_UNITS_REQUIRED", "unitless DXF requires an explicit source_units and unit_scale_to_mm")
        source_units = inferred
    if source_units not in (*UNIT_TO_MM.keys(), "unitless"):
        raise SourceCadIngestionError("SOURCE_UNITS_UNSUPPORTED", f"unsupported source_units: {source_units}")
    if inferred != "unitless" and inferred != source_units:
        raise SourceCadIngestionError("SOURCE_UNITS_MISMATCH", f"DXF $INSUNITS={inferred} conflicts with source_units={source_units}")
    if source_units == "unitless":
        if not isinstance(unit_scale_to_mm, (int, float)) or isinstance(unit_scale_to_mm, bool) or not math.isfinite(float(unit_scale_to_mm)) or float(unit_scale_to_mm) <= 0:
            raise SourceCadIngestionError("UNIT_SCALE_REQUIRED", "unitless DXF requires a positive explicit unit_scale_to_mm")
        scale = float(unit_scale_to_mm)
    else:
        scale = UNIT_TO_MM[source_units]
        if unit_scale_to_mm is not None and not math.isclose(float(unit_scale_to_mm), scale, rel_tol=0, abs_tol=1e-12):
            raise SourceCadIngestionError("UNIT_SCALE_MISMATCH", "unit_scale_to_mm conflicts with the declared DXF source_units")
    return source_units, scale


def _policy_values(policy: dict):
    if not isinstance(policy, dict) or policy.get("status") not in ("fixture-only", "candidate", "approved"):
        raise SourceCadIngestionError("TOLERANCE_POLICY_INVALID", "a G1 tolerance policy with fixture-only, candidate or approved status is required")
    values = policy.get("values")
    if not isinstance(values, dict):
        raise SourceCadIngestionError("TOLERANCE_POLICY_INVALID", "tolerance_policy.values is required")
    chord = values.get("curve_approximation_chord_error_mm")
    endpoint = values.get("endpoint_join_tolerance_mm")
    if not isinstance(chord, (int, float)) or isinstance(chord, bool) or not math.isfinite(float(chord)) or float(chord) <= 0:
        raise SourceCadIngestionError("TOLERANCE_POLICY_INVALID", "curve_approximation_chord_error_mm must be positive")
    if not isinstance(endpoint, (int, float)) or isinstance(endpoint, bool) or not math.isfinite(float(endpoint)) or float(endpoint) <= 0:
        raise SourceCadIngestionError("TOLERANCE_POLICY_INVALID", "endpoint_join_tolerance_mm must be positive")
    return float(chord), float(endpoint)


def _edge_point_key(point):
    return (round(float(point[0]), 9), round(float(point[1]), 9))


def _edge_key(a, b):
    return tuple(sorted((_edge_point_key(a), _edge_point_key(b))))


def _apply_transform(point, scale: float, origin_mm: tuple[float, float]):
    return np.asarray([float(point[0]) * scale - origin_mm[0], float(point[1]) * scale - origin_mm[1]], dtype=float)


def _chord_error(span, start: float, end: float, transform, p0, p1) -> float:
    line = LineString([tuple(p0), tuple(p1)])
    maximum = 0.0
    for parameter in np.linspace(start, end, 257):
        point = transform(span.at(float(parameter)))
        maximum = max(maximum, float(line.distance(Point(float(point[0]), float(point[1])))))
    if maximum <= NUMERICAL_CHORD_ZERO_FLOOR_MM:
        return 0.0
    return maximum


def _schema_validate(payload: dict):
    document = json.loads(G1_SCHEMA_PATH.read_text(encoding="utf-8"))
    schema = {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$defs": document["$defs"],
        **document["$defs"]["validate_boundaryRequest"],
    }
    errors = sorted(
        Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(payload),
        key=lambda error: (list(map(str, error.absolute_path)), error.message),
    )
    if errors:
        error = errors[0]
        pointer = "/".join(map(str, error.absolute_path)) or "$"
        raise SourceCadIngestionError("G1_SCHEMA_INVALID", f"{pointer}: {error.message}")


def _load_source_context(source_bytes: bytes, entity_handles: list[str] | None = None):
    document = _read_document(source_bytes)
    selected = _select_entities(document, entity_handles)
    native = _native_module()
    try:
        curves = native.collect(selected)
        domain, coarse_segments = native.outline(curves)
    except Exception as exc:
        message = str(exc)
        code = "UNSUPPORTED_SOURCE_ENTITY" if "Unsupported contour entity" in message else "SOURCE_TOPOLOGY_INVALID"
        raise SourceCadIngestionError(code, message) from exc
    entities = [
        {
            "handle": str(item["handle"]),
            "entity_type": str(item["type"]),
            "layer": str(item.get("layer") or "0"),
        }
        for item in native.source_entities(selected)
    ]
    spans = [
        {
            "span_index": index,
            "source_handle": str(span.handle),
            "part_index": int(span.part),
            "curve_kind": str(span.kind),
            "parameter_domain": [float(span.lo), float(span.hi)],
        }
        for index, span in enumerate(curves)
    ]
    return document, native, selected, curves, domain, coarse_segments, entities, spans


def build_source_boundary_payload(
    source_bytes: bytes,
    *,
    project_id: str,
    boundary_revision: int,
    tolerance_policy: dict,
    source_units: str | None = None,
    unit_scale_to_mm: float | None = None,
    origin_mm: list[float] | tuple[float, float] | None = None,
    entity_handles: list[str] | None = None,
) -> dict:
    """Build one G1 v1.0 validate_boundary payload from exact native DXF bytes.

    Supports one simple outer region with zero or more contained holes. Multiple
    disjoint outer regions, unsupported entities, open/branched contours and
    invalid/self-intersecting polygons are rejected rather than guessed.
    """
    try:
        project_id = str(uuid.UUID(str(project_id)))
    except (ValueError, TypeError, AttributeError) as exc:
        raise SourceCadIngestionError("PROJECT_ID_INVALID", "project_id must be a UUID") from exc
    if not isinstance(boundary_revision, int) or isinstance(boundary_revision, bool) or boundary_revision < 0:
        raise SourceCadIngestionError("BOUNDARY_REVISION_INVALID", "boundary_revision must be a non-negative integer")
    chord_limit_mm, endpoint_tolerance_mm = _policy_values(tolerance_policy)
    document, native, selected, curves, domain, coarse_segments, source_entities, source_spans = _load_source_context(
        bytes(source_bytes), entity_handles
    )
    units, scale = _units(document, source_units, unit_scale_to_mm)
    domain = orient(domain, sign=1.0)
    if origin_mm is None:
        min_x, min_y, _, _ = domain.bounds
        origin = (float(min_x) * scale, float(min_y) * scale)
    else:
        if not isinstance(origin_mm, (list, tuple)) or len(origin_mm) != 2:
            raise SourceCadIngestionError("PROJECT_ORIGIN_INVALID", "origin_mm must be an XY pair")
        origin = (float(origin_mm[0]), float(origin_mm[1]))
        if not all(math.isfinite(value) for value in origin):
            raise SourceCadIngestionError("PROJECT_ORIGIN_INVALID", "origin_mm must be finite")
    transform = lambda point: _apply_transform(point, scale, origin)
    coarse_lookup = {}
    for p0, p1, span_index, t0, t1 in coarse_segments:
        coarse_lookup.setdefault(_edge_key(p0, p1), []).append((np.asarray(p0), np.asarray(p1), int(span_index), float(t0), float(t1)))

    def build_ring(role: str, ring_index: int, coordinates):
        ring_xy = [np.asarray(point, dtype=float) for point in list(coordinates)[:-1]]
        if len(ring_xy) < 3:
            raise SourceCadIngestionError("RING_TOO_SMALL", f"{role} ring {ring_index} has fewer than three vertices")
        points_mm = []
        mappings = []
        for edge_index, p0 in enumerate(ring_xy):
            p1 = ring_xy[(edge_index + 1) % len(ring_xy)]
            matches = coarse_lookup.get(_edge_key(p0, p1), [])
            if len(matches) != 1:
                raise SourceCadIngestionError(
                    "SOURCE_SEGMENT_AMBIGUOUS",
                    f"{role} ring {ring_index} edge {edge_index} maps to {len(matches)} native source chords",
                )
            coarse_start, coarse_end, span_index, t0, t1 = matches[0]
            if np.linalg.norm(p0 - coarse_start) <= native.JOIN and np.linalg.norm(p1 - coarse_end) <= native.JOIN:
                parameter_start, parameter_end = t0, t1
            elif np.linalg.norm(p0 - coarse_end) <= native.JOIN and np.linalg.norm(p1 - coarse_start) <= native.JOIN:
                parameter_start, parameter_end = t1, t0
            else:
                raise SourceCadIngestionError("SOURCE_SEGMENT_ENDPOINT_MISMATCH", "ring edge does not match its native source chord")
            span = curves[span_index]
            parameters = span.samples(parameter_start, parameter_end, chord_limit_mm / scale)
            if len(parameters) < 2:
                raise SourceCadIngestionError("SOURCE_SPAN_SUBDIVISION_INVALID", "native span returned fewer than two mapping parameters")
            sampled = [transform(span.at(float(parameter))) for parameter in parameters]
            expected_start = transform(p0)
            expected_end = transform(p1)
            if np.linalg.norm(sampled[0] - expected_start) > endpoint_tolerance_mm or np.linalg.norm(sampled[-1] - expected_end) > endpoint_tolerance_mm:
                raise SourceCadIngestionError("SOURCE_SEGMENT_ENDPOINT_MISMATCH", "native source re-evaluation does not meet the normalized ring edge endpoints")
            if not points_mm:
                points_mm.append(sampled[0].tolist())
            elif np.linalg.norm(np.asarray(points_mm[-1]) - sampled[0]) > endpoint_tolerance_mm:
                raise SourceCadIngestionError("SOURCE_RING_DISCONTINUITY", f"{role} ring {ring_index} has a gap between native spans")
            for local_index, (start_point, end_point) in enumerate(zip(sampled, sampled[1:])):
                start_parameter = float(parameters[local_index])
                end_parameter = float(parameters[local_index + 1])
                error = _chord_error(span, start_parameter, end_parameter, transform, start_point, end_point)
                if error > chord_limit_mm + 1e-9:
                    raise SourceCadIngestionError("SOURCE_CHORD_ERROR_EXCEEDED", f"native curve chord error {error:.9g}mm exceeds {chord_limit_mm:.9g}mm")
                mappings.append({
                    "id": str(uuid.uuid4()),
                    "ring_role": role,
                    "ring_index": ring_index,
                    "segment_index": len(mappings),
                    "source_span_index": span_index,
                    "source_parameter_start": start_parameter,
                    "source_parameter_end": end_parameter,
                    "source_direction": 1 if end_parameter > start_parameter else -1,
                    "curve_approximation_chord_error_mm": error,
                })
                points_mm.append(end_point.tolist())
        if np.linalg.norm(np.asarray(points_mm[-1]) - np.asarray(points_mm[0])) > endpoint_tolerance_mm:
            raise SourceCadIngestionError("SOURCE_RING_NOT_CLOSED", f"{role} ring {ring_index} does not close")
        points_mm.pop()
        if len(points_mm) != len(mappings):
            raise SourceCadIngestionError("SOURCE_RING_MAPPING_COUNT_MISMATCH", f"{role} ring {ring_index} point/mapping count differs")
        return points_mm, mappings

    rings = [("outer", 0, domain.exterior.coords)]
    rings.extend(("hole", index, interior.coords) for index, interior in enumerate(domain.interiors))
    regions = []
    all_mappings = []
    for role, ring_index, coordinates in rings:
        ring_points, ring_mappings = build_ring(role, ring_index, coordinates)
        if role == "outer":
            outer_ring = ring_points
            holes = []
        else:
            holes.append(ring_points)
        all_mappings.extend(ring_mappings)
    polygon = Polygon(outer_ring, holes)
    if not polygon.is_valid or polygon.area <= 0:
        raise SourceCadIngestionError("SOURCE_POLYGON_INVALID", "refined native source rings are not a valid positive-area polygon")
    coverage = {index: [] for index in range(len(curves))}
    for mapping in all_mappings:
        coverage[mapping["source_span_index"]].append((
            min(mapping["source_parameter_start"], mapping["source_parameter_end"]),
            max(mapping["source_parameter_start"], mapping["source_parameter_end"]),
        ))
    for span_index, span in enumerate(curves):
        intervals = sorted(coverage[span_index])
        cursor = float(span.lo)
        for start, end in intervals:
            if abs(start - cursor) > EPS:
                raise SourceCadIngestionError("SOURCE_SPAN_GAP_OR_OVERLAP", f"source span {span_index} has a parameter gap/overlap at {cursor:.12g}")
            cursor = end
        if abs(cursor - float(span.hi)) > EPS:
            raise SourceCadIngestionError("SOURCE_SPAN_INCOMPLETE", f"source span {span_index} is not fully mapped")
    payload = {
        "schema_version": "1.0",
        "project_id": project_id,
        "boundary_revision": boundary_revision,
        "source_asset_sha256": sha256(bytes(source_bytes)).hexdigest(),
        "source_units": units,
        "regions": [{
            "id": str(uuid.uuid4()),
            "outer_ring": outer_ring,
            "holes": holes,
            "source_segment_mappings": [
                mapping
                for mapping in all_mappings
            ],
        }],
        "tolerance_policy": deepcopy(tolerance_policy),
        "source_to_project_transform": {
            "transform_id": "nss-source-to-project-mm-v1",
            "matrix_3x3": [
                [scale, 0.0, -origin[0]],
                [0.0, scale, -origin[1]],
                [0.0, 0.0, 1.0],
            ],
        },
        "source_entities": source_entities,
        "source_spans": source_spans,
    }
    _schema_validate(payload)
    return payload


def _matrix_transform(payload: dict):
    matrix = np.asarray(payload["source_to_project_transform"]["matrix_3x3"], dtype=float)
    if matrix.shape != (3, 3) or not np.isfinite(matrix).all():
        raise SourceCadIngestionError("SOURCE_TRANSFORM_INVALID", "source_to_project_transform must be a finite 3x3 matrix")
    if not np.allclose(matrix[2], [0.0, 0.0, 1.0], rtol=0, atol=1e-12):
        raise SourceCadIngestionError("SOURCE_TRANSFORM_INVALID", "source_to_project_transform must be affine with final row [0,0,1]")
    if not math.isclose(float(matrix[0, 0]), float(matrix[1, 1]), rel_tol=0, abs_tol=1e-12) or abs(float(matrix[0, 1])) > 1e-12 or abs(float(matrix[1, 0])) > 1e-12 or float(matrix[0, 0]) <= 0:
        raise SourceCadIngestionError("SOURCE_TRANSFORM_INVALID", "v1 source transform supports positive uniform scale and translation only")
    return matrix


def verify_source_boundary_payload(source_bytes: bytes, payload: dict) -> dict:
    """Independently reopen original DXF bytes and verify every G1 source mapping."""
    if sha256(bytes(source_bytes)).hexdigest().lower() != str(payload.get("source_asset_sha256", "")).lower():
        raise SourceCadIngestionError("SOURCE_ASSET_HASH_MISMATCH", "reopened original DXF bytes do not match source_asset_sha256")
    handles = [str(item["handle"]) for item in payload["source_entities"]]
    document, native, selected, curves, domain, coarse_segments, source_entities, source_spans = _load_source_context(bytes(source_bytes), handles)
    if source_entities != payload["source_entities"]:
        raise SourceCadIngestionError("SOURCE_ENTITY_REEVALUATION_MISMATCH", "reopened DXF source entity catalogue differs from the G1 request")
    if source_spans != payload["source_spans"]:
        raise SourceCadIngestionError("SOURCE_SPAN_REEVALUATION_MISMATCH", "reopened DXF source span catalogue or parameter domains differ from the G1 request")
    matrix = _matrix_transform(payload)
    scale = float(matrix[0, 0])
    try:
        _, validated_scale = _units(document, payload["source_units"], scale)
    except SourceCadIngestionError as exc:
        raise SourceCadIngestionError(
            "SOURCE_TRANSFORM_UNIT_MISMATCH",
            f"source_units and source_to_project_transform disagree: {exc}",
        ) from exc
    if not math.isclose(validated_scale, scale, rel_tol=0, abs_tol=1e-12):
        raise SourceCadIngestionError("SOURCE_TRANSFORM_UNIT_MISMATCH", "source transform scale differs from the declared source units")
    policy_chord, endpoint_tolerance = _policy_values(payload["tolerance_policy"])
    regions = payload["regions"]
    if len(regions) != 1:
        raise SourceCadIngestionError("MULTI_REGION_UNSUPPORTED", "generic G2 source verifier currently supports one simple region with optional holes")
    region = regions[0]
    polygon = Polygon(region["outer_ring"], region["holes"])
    if not polygon.is_valid or polygon.area <= 0:
        raise SourceCadIngestionError("SOURCE_POLYGON_INVALID", "reopened G1 source boundary rings are not a valid positive-area polygon")
    for ring_role, ring_index, ring_points in (
        [("outer", 0, region["outer_ring"])]
        + [("hole", index, points) for index, points in enumerate(region["holes"])]
    ):
        if len(ring_points) < 3:
            raise SourceCadIngestionError("SOURCE_RING_TOO_SMALL", f"{ring_role} ring {ring_index} has fewer than three points")
        for index, point in enumerate(ring_points):
            next_point = ring_points[(index + 1) % len(ring_points)]
            if math.dist(point, next_point) <= 1e-12:
                raise SourceCadIngestionError("SOURCE_RING_DUPLICATE_VERTEX", f"{ring_role} ring {ring_index} has a zero-length segment")
    ring_defs = [("outer", 0, region["outer_ring"])]
    ring_defs.extend(("hole", index, hole) for index, hole in enumerate(region["holes"]))
    expected_keys = {
        (role, ring_index, segment_index)
        for role, ring_index, points in ring_defs
        for segment_index in range(len(points))
    }
    mappings = region["source_segment_mappings"]
    mapping_keys = [(item["ring_role"], int(item["ring_index"]), int(item["segment_index"])) for item in mappings]
    mapping_ids = [item["id"] for item in mappings]
    if len(mapping_keys) != len(set(mapping_keys)) or set(mapping_keys) != expected_keys:
        raise SourceCadIngestionError("SOURCE_MAPPING_COVERAGE_INVALID", "source mappings do not cover every normalized ring segment exactly once")
    if len(mapping_ids) != len(set(mapping_ids)):
        raise SourceCadIngestionError("SOURCE_MAPPING_ID_DUPLICATE", "source mapping IDs are not unique")
    spans_by_index = {index: span for index, span in enumerate(curves)}
    coverage = {index: [] for index in range(len(curves))}
    max_endpoint_error = 0.0
    max_chord_error = 0.0
    for mapping in mappings:
        role = mapping["ring_role"]
        ring_index = int(mapping["ring_index"])
        segment_index = int(mapping["segment_index"])
        ring = region["outer_ring"] if role == "outer" else region["holes"][ring_index]
        span_index = int(mapping["source_span_index"])
        span = spans_by_index.get(span_index)
        if span is None:
            raise SourceCadIngestionError("SOURCE_MAPPING_SPAN_UNKNOWN", f"mapping references unknown span {span_index}")
        t0 = float(mapping["source_parameter_start"])
        t1 = float(mapping["source_parameter_end"])
        if abs(t1 - t0) <= EPS or min(t0, t1) < span.lo - EPS or max(t0, t1) > span.hi + EPS:
            raise SourceCadIngestionError("SOURCE_MAPPING_PARAMETER_INVALID", f"mapping for span {span_index} has invalid native parameter interval")
        if int(mapping["source_direction"]) != (1 if t1 > t0 else -1):
            raise SourceCadIngestionError("SOURCE_MAPPING_DIRECTION_INVALID", f"mapping for span {span_index} has wrong direction")
        start_source = np.asarray(span.at(t0), dtype=float)
        end_source = np.asarray(span.at(t1), dtype=float)
        start_project = matrix @ np.asarray([start_source[0], start_source[1], 1.0])
        end_project = matrix @ np.asarray([end_source[0], end_source[1], 1.0])
        ring_start = np.asarray(ring[segment_index], dtype=float)
        ring_end = np.asarray(ring[(segment_index + 1) % len(ring)], dtype=float)
        start_error = float(np.linalg.norm(start_project[:2] - ring_start))
        end_error = float(np.linalg.norm(end_project[:2] - ring_end))
        max_endpoint_error = max(max_endpoint_error, start_error, end_error)
        if max(start_error, end_error) > endpoint_tolerance + 1e-9:
            raise SourceCadIngestionError("SOURCE_MAPPING_ENDPOINT_MISMATCH", f"mapping for span {span_index} does not meet its normalized ring edge")
        chord_error = _chord_error(
            span, t0, t1,
            lambda point: (matrix @ np.asarray([float(point[0]), float(point[1]), 1.0]))[:2],
            ring_start, ring_end,
        )
        max_chord_error = max(max_chord_error, chord_error)
        declared = float(mapping["curve_approximation_chord_error_mm"])
        if abs(chord_error - declared) > 1e-6:
            raise SourceCadIngestionError("SOURCE_MAPPING_CHORD_EVIDENCE_MISMATCH", f"mapping chord error {declared:.9g}mm differs from reopened native measurement {chord_error:.9g}mm")
        if chord_error > policy_chord + 1e-9:
            raise SourceCadIngestionError("SOURCE_CHORD_ERROR_EXCEEDED", f"native chord error {chord_error:.9g}mm exceeds candidate policy bound {policy_chord:.9g}mm")
        coverage[span_index].append((min(t0, t1), max(t0, t1)))
    for span_index, span in enumerate(curves):
        intervals = sorted(coverage[span_index])
        cursor = float(span.lo)
        for start, end in intervals:
            if abs(start - cursor) > EPS:
                raise SourceCadIngestionError("SOURCE_SPAN_GAP_OR_OVERLAP", f"reopened source span {span_index} has a gap/overlap at {cursor:.12g}")
            cursor = end
        if abs(cursor - float(span.hi)) > EPS:
            raise SourceCadIngestionError("SOURCE_SPAN_INCOMPLETE", f"reopened source span {span_index} is not fully covered")
    return {
        "source_sha256": sha256(bytes(source_bytes)).hexdigest(),
        "source_entity_count": len(source_entities),
        "source_span_count": len(source_spans),
        "source_mapping_count": len(mappings),
        "max_endpoint_error_mm": max_endpoint_error,
        "max_native_chord_error_mm": max_chord_error,
        "source_span_coverage": "PASS",
        "source_native_re_evaluation": "PASS",
        "production_released": False,
    }


def build_source_boundary_from_asset(
    asset_resolver,
    source_sha256: str,
    *,
    project_id: str,
    boundary_revision: int,
    tolerance_policy: dict,
    source_units: str | None = None,
    unit_scale_to_mm: float | None = None,
    origin_mm: list[float] | tuple[float, float] | None = None,
    entity_handles: list[str] | None = None,
) -> dict:
    """Resolve a managed source_cad asset by exact SHA and build its G1 payload."""
    resolver = getattr(asset_resolver, "resolve_bytes_by_sha256", None)
    if not callable(resolver):
        raise SourceCadIngestionError("SOURCE_ASSET_RESOLVER_INVALID", "asset resolver must expose resolve_bytes_by_sha256")
    try:
        source_bytes = resolver(source_sha256, expected_asset_kind="source_cad")
    except (OSError, ValueError) as exc:
        raise SourceCadIngestionError(
            str(getattr(exc, "code", "SOURCE_ASSET_NOT_FOUND")),
            f"managed source CAD asset resolution failed: {getattr(exc, 'code', type(exc).__name__)}",
        ) from exc
    payload = build_source_boundary_payload(
        source_bytes,
        project_id=project_id,
        boundary_revision=boundary_revision,
        tolerance_policy=tolerance_policy,
        source_units=source_units,
        unit_scale_to_mm=unit_scale_to_mm,
        origin_mm=origin_mm,
        entity_handles=entity_handles,
    )
    if payload["source_asset_sha256"].lower() != source_sha256.lower():
        raise SourceCadIngestionError("SOURCE_ASSET_HASH_MISMATCH", "resolved managed source bytes differ from requested source SHA")
    return payload

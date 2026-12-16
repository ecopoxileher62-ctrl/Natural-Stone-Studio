"""G2-11/G2-12 fixed native-CAD diagnostic execution of the frozen G0 entry.

The G1 transport worker permits only the explicitly hash-pinned ARC/SPLINE/
bulge/hole fixtures, style A, seed 43, frozen preflight counts and diagnostic
net. Each request invokes G0 once; no retry, G0 edit or production promotion.
"""
from __future__ import annotations

from collections import defaultdict
from copy import deepcopy
from hashlib import sha256
from importlib import metadata
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from typing import Any

import ezdxf
import numpy as np
import rfc8785
from jsonschema import Draft202012Validator, FormatChecker
from shapely.geometry import LineString, Point
from shapely.geometry.polygon import orient

from fabrication_binding import make_result_envelope, verify_envelope_pair
from g0_bridge import _uid, build_g1_result, validate_g1_result_semantics
from g0_execution_plan import (
    G0ExecutionPlanError,
    G0,
    G0_FIVE,
    G1,
    plan_g0_execution,
    read_source_asset_bytes,
)
from native_curve_audit import _evaluate, _load_module

ROOT = Path(__file__).resolve().parents[2]
FIXED_FIXTURES = {
    "c70e1f0f650975ea86ce1889e54f1e3fc47b80bfed29128f61f711940ffa8837": {"case": "arc", "piece_count": 38},
    "1bc2532ddcec3a89d3d4721c19a4269d0458fa294f20b0c2f6f70e6e63b1db87": {"case": "spline", "piece_count": 37},
    "b32bcf447b31c89d9712c3dbb7f4492245cae195c39911d91db94163d3067b61": {"case": "bulge", "piece_count": 39},
    "7ed6b68bac0a855be42d5628d6435e1bcd0cdc748848317227728a29d100cd48": {"case": "hole", "piece_count": 39},
}
FIXED_STYLE = "A"
FIXED_SEED = 43
FIXED_NET_MM = (1170.0, 570.0)
GENERATOR_TIMEOUT_SECONDS = 90
NUMERICAL_CHORD_ZERO_FLOOR_MM = 1e-10
SOURCE_CHORD_ERROR_BOUND_MARGIN_MM = 1e-7
GENERATOR = G0 / "curve_trial.py"
OUTPUT_ENV = "NSS_G2_GENERATION_OUTPUT_DIR"
TASK_ENV = "NSS_G2_GENERATION_TASK"


class G0GenerationRuntimeError(RuntimeError):
    def __init__(self, code: str, message: str, details: dict | None = None):
        super().__init__(message)
        self.code = code
        self.details = details or {}


def _read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, value: dict) -> None:
    path.write_text(
        json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )


def _schema_validate(schema_path: Path, value: dict, label: str) -> None:
    schema = _read_json(schema_path)
    errors = sorted(
        Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(value),
        key=lambda error: (list(map(str, error.absolute_path)), error.message),
    )
    if errors:
        first = errors[0]
        pointer = "/".join(map(str, first.absolute_path)) or "$"
        raise G0GenerationRuntimeError(
            "G1_RESULT_SCHEMA_INVALID",
            f"{label} invalid at {pointer}: {first.message}",
            {"schema_path": str(schema_path.relative_to(ROOT))},
        )


def _source_manifest() -> tuple[list[dict], str, dict]:
    paths = [
        "development/records/G0-LIVE-REGION/curve_trial.py",
        "development/records/G0-LIVE-REGION/native.py",
        "development/records/G0-LIVE-REGION/regions.py",
        "development/records/G0-LIVE-REGION/slide.py",
        "development/records/G0-LIVE-REGION/joint_select.py",
        "development/records/G0-FIVE-JUNCTIONS/five.py",
        "development/records/G0-FIVE-JUNCTIONS/fit.py",
        "development/records/G0-FIVE-JUNCTIONS/envelope.py",
        "development/records/G0-FIVE-JUNCTIONS/pair.py",
        "development/records/G0-FIVE-JUNCTIONS/junctions.py",
        "development/records/G0-FIVE-JUNCTIONS/profiles.json",
        "development/records/G0-FIVE-JUNCTIONS/lock.json",
        "development/records/AB-VISUAL-RESTORE/field_locked.py",
        "development/records/AB-VISUAL-RESTORE/field_limits.py",
        "development/records/AB-VISUAL-RESTORE/field_sample.py",
        "development/records/AB-VISUAL-RESTORE/field_balance.py",
        "development/records/AB-VISUAL-RESTORE/field_coupled.py",
        "development/records/AB-VISUAL-RESTORE/field_generator.py",
        "development/records/AB-VISUAL-RESTORE/field_joint.py",
        "development/records/AB-VISUAL-RESTORE/field_style.py",
        "development/records/AB-VISUAL-RESTORE/ring_edges.py",
        "development/records/AB-VISUAL-RESTORE/curve_machining.py",
        "development/records/AB-VISUAL-RESTORE/stock_fit_continuous.py",
        "development/records/AB-VISUAL-RESTORE/a-field/A-1.0.lock.json",
        "development/records/G0-BOUNDARY-PROTOTYPE/prototype.py",
        "recovery/0.8.6/NSS-0.8.6-dev-reference-routing-fix.zip",
        "references/originals/A/REF-A-original.webp",
    ]
    manifest = []
    for relative in paths:
        path = ROOT / relative
        if not path.is_file():
            raise G0GenerationRuntimeError("G0_BUILD_INPUT_MISSING", f"G0 build input is missing: {relative}")
        manifest.append({"path": relative, "sha256": sha256(path.read_bytes()).hexdigest()})
    build_sha = sha256(rfc8785.dumps(manifest)).hexdigest()
    package_names = ("numpy", "scipy", "shapely", "Pillow", "ezdxf", "jsonschema", "rfc8785")
    versions = {name: metadata.version(name) for name in package_names}
    return manifest, build_sha, versions


def build_source_only_g1_boundary(source_bytes: bytes, source_sha: str, template_boundary: dict, chord_error_limit_mm: float | None = None) -> tuple[dict, dict]:
    """Build the immutable G1 input boundary from original CAD only.

    It intentionally does not use archived or fresh G0 face segmentation.
    The source ring is normalized from native entities/spans, initially
    sampled at the frozen native FINE spacing, then adaptively refined so
    every source-only request chord stays below half the requested chord
    tolerance. Generator face contacts cannot change the request boundary.
    """
    import tempfile

    if sha256(source_bytes).hexdigest() != source_sha:
        raise G0GenerationRuntimeError("SOURCE_ASSET_SHA_MISMATCH", "Source-only boundary builder received bytes with a different SHA-256")
    if template_boundary.get("source_asset_sha256", "").lower() != source_sha.lower():
        raise G0GenerationRuntimeError("SOURCE_BOUNDARY_SHA_MISMATCH", "Boundary template is not bound to the requested original CAD SHA-256")
    if template_boundary.get("source_units") != "mm":
        raise G0GenerationRuntimeError("SOURCE_UNITS_UNSUPPORTED", "G2 source-only boundary normalization requires millimetres")

    with tempfile.TemporaryDirectory(prefix="nss-g2-source-boundary-") as tmp:
        source_path = Path(tmp) / "source.dxf"
        source_path.write_bytes(source_bytes)
        document = ezdxf.readfile(source_path)
        if document.units != 4:
            raise G0GenerationRuntimeError("G0_SOURCE_UNITS_INVALID", "Original native CAD source is not declared in millimetres")
        entities = list(document.modelspace())
        native = _load_module("g2_g11_source_boundary_native", G0 / "native.py")
        curves = native.collect(entities)
        domain, coarse_segments = native.outline(curves)
        # Match the frozen G0 native-CAD entry: project-local origin is the
        # lower-left of the original source domain, not a client-supplied transform.
        origin = np.asarray(domain.bounds[:2], dtype=float)
        ox, oy = float(origin[0]), float(origin[1])
        transform = {
            "transform_id": _uid(source_sha, "source-to-project", ox, oy),
            "matrix_3x3": [[1.0, 0.0, -ox], [0.0, 1.0, -oy], [0.0, 0.0, 1.0]],
        }

        def point_key(point):
            return tuple(round(float(value), 7) for value in point)

        # Refine the source-only request polyline more tightly than the
        # unchanged 0.01 mm policy limit. The G0 boundary nodes can occur at
        # arbitrary source parameters inside a request chord; keeping each
        # chord below half the policy limit leaves room for the node-to-chord
        # reconciliation without moving or relaxing the original CAD outline.
        source_mapping_target_chord_error_mm = (
            min(0.005, float(chord_error_limit_mm) * 0.5)
            if chord_error_limit_mm is not None
            else 0.005
        )
        if source_mapping_target_chord_error_mm <= 0:
            raise G0GenerationRuntimeError("NATIVE_SOURCE_CHORD_LIMIT_INVALID", "Source-only mapping chord-error limit must be positive")
        source_mapping_refinement_split_count = 0
        source_mapping_refinement_max_depth = 0

        def refine_source_interval(span, parameter_start, parameter_end, depth=0):
            nonlocal source_mapping_refinement_split_count, source_mapping_refinement_max_depth
            start_point = _evaluate(span, float(parameter_start)) - origin
            end_point = _evaluate(span, float(parameter_end)) - origin
            chord = LineString([start_point, end_point])
            chord_error = 0.0
            for parameter in np.linspace(float(parameter_start), float(parameter_end), 257):
                source_point = _evaluate(span, float(parameter)) - origin
                chord_error = max(chord_error, float(chord.distance(Point(source_point))))
            if chord_error <= source_mapping_target_chord_error_mm + 1e-12:
                return [(float(parameter_start), float(parameter_end), start_point, end_point, chord_error, depth)]
            if depth >= 12:
                raise G0GenerationRuntimeError(
                    "NATIVE_SOURCE_CHORD_REFINEMENT_FAILED",
                    "Could not refine an original native CAD source interval below the half-limit chord-error target.",
                    {
                        "measured_mm": chord_error,
                        "target_mm": source_mapping_target_chord_error_mm,
                        "source_parameter_start": float(parameter_start),
                        "source_parameter_end": float(parameter_end),
                        "maximum_depth": depth,
                    },
                )
            midpoint = (float(parameter_start) + float(parameter_end)) / 2.0
            source_mapping_refinement_split_count += 1
            source_mapping_refinement_max_depth = max(source_mapping_refinement_max_depth, depth + 1)
            return (
                refine_source_interval(span, parameter_start, midpoint, depth + 1)
                + refine_source_interval(span, midpoint, parameter_end, depth + 1)
            )

        segment_lookup: dict[frozenset, list[tuple]] = defaultdict(list)
        for segment_index, (p0, p1, span_index, t0, t1) in enumerate(coarse_segments):
            key = frozenset((point_key(p0), point_key(p1)))
            segment_lookup[key].append((segment_index, p0, p1, int(span_index), float(t0), float(t1)))
        used_coarse_segments = set()
        coverage: list[list[tuple[float, float]]] = [[] for _ in curves]
        mappings = []
        ring_outputs = []
        max_vertex_error = 0.0
        max_chord_error = 0.0
        max_mapping_chord_error_bound = 0.0
        max_mapping_error_bound_margin_used = 0.0

        normalized_domain = orient(domain, sign=1.0)
        rings = [("outer", 0, normalized_domain.exterior.coords)]
        rings.extend(("hole", index, interior.coords) for index, interior in enumerate(normalized_domain.interiors))

        for ring_role, ring_index, ring_coordinates in rings:
            ring_points: list[list[float]] = []
            segment_index = 0
            for ring_start, ring_end in zip(ring_coordinates, ring_coordinates[1:]):
                key = frozenset((point_key(ring_start), point_key(ring_end)))
                candidates = [item for item in segment_lookup.get(key, []) if item[0] not in used_coarse_segments]
                if len(candidates) != 1:
                    raise G0GenerationRuntimeError(
                        "NATIVE_SOURCE_RING_ORDER_INVALID",
                        "Could not uniquely map a normalized native CAD ring segment back to its original source span.",
                        {"ring_role": ring_role, "ring_index": ring_index, "candidate_count": len(candidates)},
                    )
                coarse_index, p0, p1, span_index, t0, t1 = candidates[0]
                used_coarse_segments.add(coarse_index)
                forward = point_key(ring_start) == point_key(p0) and point_key(ring_end) == point_key(p1)
                reverse = point_key(ring_start) == point_key(p1) and point_key(ring_end) == point_key(p0)
                if not forward and not reverse:
                    raise G0GenerationRuntimeError("NATIVE_SOURCE_RING_ORDER_INVALID", "Normalized ring direction does not match its source chord endpoints")
                ta, tb = (t0, t1) if forward else (t1, t0)
                span = curves[span_index]
                parameters = span.samples(ta, tb, native.FINE)
                points = np.asarray([_evaluate(span, parameter) - origin for parameter in parameters], dtype=float)
                expected_start = np.asarray(ring_start, dtype=float) - origin
                expected_end = np.asarray(ring_end, dtype=float) - origin
                start_error = float(np.linalg.norm(points[0] - expected_start))
                end_error = float(np.linalg.norm(points[-1] - expected_end))
                max_vertex_error = max(max_vertex_error, start_error, end_error)
                if start_error > 1e-6 or end_error > 1e-6:
                    raise G0GenerationRuntimeError(
                        "NATIVE_SOURCE_RING_ENDPOINT_MISMATCH",
                        "Native source-only ring endpoint does not match its original CAD span evaluation.",
                        {"ring_role": ring_role, "ring_index": ring_index, "start_error_mm": start_error, "end_error_mm": end_error},
                    )
                if not ring_points:
                    ring_points.append(points[0].tolist())
                elif float(np.linalg.norm(np.asarray(ring_points[-1]) - points[0])) > 1e-6:
                    raise G0GenerationRuntimeError("NATIVE_SOURCE_RING_DISCONTINUITY", "Adjacent source-only ring spans do not join")

                for coarse_parameter_start, coarse_parameter_end in zip(parameters, parameters[1:]):
                    refined_intervals = refine_source_interval(span, coarse_parameter_start, coarse_parameter_end)
                    for parameter_start, parameter_end, chord_start_point, chord_end_point, chord_error, _depth in refined_intervals:
                        max_chord_error = max(max_chord_error, chord_error)
                        # The G1 mapping carries a conservative upper bound for
                        # independent parent/child 257-point sample grids. This
                        # tiny margin is not part of the geometry policy: the
                        # actual measured chord error is still checked against
                        # the unchanged effective limit without padding.
                        mapping_margin = (
                            SOURCE_CHORD_ERROR_BOUND_MARGIN_MM
                            if chord_error > NUMERICAL_CHORD_ZERO_FLOOR_MM
                            else 0.0
                        )
                        if chord_error_limit_mm is not None:
                            mapping_margin = min(
                                mapping_margin,
                                max(0.0, float(chord_error_limit_mm) - chord_error),
                            )
                        mapping_chord_error_bound = chord_error + mapping_margin
                        max_mapping_chord_error_bound = max(max_mapping_chord_error_bound, mapping_chord_error_bound)
                        max_mapping_error_bound_margin_used = max(max_mapping_error_bound_margin_used, mapping_margin)
                        if not ring_points:
                            ring_points.append(chord_start_point.tolist())
                        elif float(np.linalg.norm(np.asarray(ring_points[-1]) - chord_start_point)) > 1e-6:
                            raise G0GenerationRuntimeError("NATIVE_SOURCE_RING_REFINEMENT_DISCONTINUITY", "Refined source chord endpoints do not join the normalized native ring")
                        direction = 1 if float(parameter_end) > float(parameter_start) else -1
                        mapping_id = _uid(source_sha, "source-map-input-chord", ring_role, ring_index, segment_index)
                        mappings.append({
                            "id": mapping_id,
                            "ring_role": ring_role,
                            "ring_index": ring_index,
                            "segment_index": segment_index,
                            "source_span_index": span_index,
                            "source_parameter_start": float(parameter_start),
                            "source_parameter_end": float(parameter_end),
                            "source_direction": direction,
                            "curve_approximation_chord_error_mm": mapping_chord_error_bound,
                        })
                        coverage[span_index].append((min(float(parameter_start), float(parameter_end)), max(float(parameter_start), float(parameter_end))))
                        ring_points.append(chord_end_point.tolist())
                        segment_index += 1

            if len(ring_points) < 4 or float(np.linalg.norm(np.asarray(ring_points[0]) - np.asarray(ring_points[-1]))) > 1e-6:
                raise G0GenerationRuntimeError("NATIVE_SOURCE_RING_NOT_CLOSED", f"Source-only {ring_role} ring is not closed")
            ring_points[-1] = list(ring_points[0])
            ring_outputs.append(ring_points[:-1])

        if len(used_coarse_segments) != len(coarse_segments):
            raise G0GenerationRuntimeError(
                "NATIVE_SOURCE_RING_INCOMPLETE",
                "One or more native source chords were not assigned to the normalized outer/hole rings.",
                {"used_coarse_segments": len(used_coarse_segments), "coarse_segments": len(coarse_segments)},
            )

        for span_index, (span, intervals) in enumerate(zip(curves, coverage)):
            if not intervals:
                raise G0GenerationRuntimeError("G0_SOURCE_SPAN_UNMAPPED", f"Native source span {span_index} is absent from the source-only boundary")
            cursor = span.lo
            for start, end in sorted(intervals):
                if abs(start - cursor) > 1e-9:
                    raise G0GenerationRuntimeError("G0_SOURCE_INTERVAL_GAP_OR_OVERLAP", f"Native source span {span_index} has a gap/overlap at {cursor:.12g}")
                cursor = end
            if abs(cursor - span.hi) > 1e-9:
                raise G0GenerationRuntimeError("G0_SOURCE_INTERVAL_INCOMPLETE", f"Native source span {span_index} is not fully covered")

        source_entities = [
            {"handle": item["handle"], "entity_type": item["type"], "layer": item["layer"]}
            for item in native.source_entities(entities)
        ]
        source_spans = [
            {
                "span_index": index,
                "source_handle": span.handle,
                "part_index": int(span.part),
                "curve_kind": str(span.kind),
                "parameter_domain": [float(span.lo), float(span.hi)],
            }
            for index, span in enumerate(curves)
        ]
        region = {
            "id": _uid(source_sha, "region", 0),
            "outer_ring": ring_outputs[0],
            "holes": ring_outputs[1:],
            "source_segment_mappings": mappings,
        }
        boundary = {
            "revision": int(template_boundary["revision"]),
            "source_asset_sha256": source_sha,
            "regions": [region],
            "preserve_external_boundary": True,
            "source_units": "mm",
            "source_to_project_transform": transform,
            "source_entities": source_entities,
            "source_spans": source_spans,
        }
        if chord_error_limit_mm is not None and max_chord_error > float(chord_error_limit_mm) + 1e-9:
            raise G0GenerationRuntimeError(
                "NATIVE_SOURCE_CHORD_ERROR",
                "Source-only native boundary sampling exceeds the request chord-error tolerance.",
                {"measured_mm": max_chord_error, "limit_mm": float(chord_error_limit_mm)},
            )
        evidence = {
            "source_sha256": source_sha,
            "source_chord_error_limit_mm": chord_error_limit_mm,
            "native_source_reopened": True,
            "native_parameter_intervals_recomputed": True,
            "chord_error_recomputed": True,
            "source_span_coverage": "PASS",
            "source_mapping_count": len(mappings),
            "source_span_count": len(curves),
            "source_ring_coarse_segment_count": len(coarse_segments),
            "max_source_vertex_error_mm": max_vertex_error,
            "max_source_chord_error_mm": max_chord_error,
            "source_mapping_target_chord_error_mm": source_mapping_target_chord_error_mm,
            "source_mapping_refinement_split_count": source_mapping_refinement_split_count,
            "source_mapping_refinement_max_depth": source_mapping_refinement_max_depth,
            "source_mapping_error_bound_margin_limit_mm": SOURCE_CHORD_ERROR_BOUND_MARGIN_MM,
            "source_mapping_error_bound_margin_max_used_mm": max_mapping_error_bound_margin_used,
            "max_source_mapping_chord_error_bound_mm": max_mapping_chord_error_bound,
        }
        return boundary, evidence


def map_generated_boundary_to_request(
    source_path: Path,
    geometry: dict,
    report: dict,
    source_boundary: dict,
    tolerance_policy: dict,
) -> tuple[dict, dict]:
    """Map fresh G0 boundary edges onto source-only G1 request mappings.

    A request mapping may be split across multiple G0 face-boundary contacts.
    Result segments are therefore pieces of request mappings, not a replay of
    archived G0 edge IDs. Every request parameter interval must be covered
    exactly once by the generated result segments.
    """
    native = _load_module("g2_g11_generated_native_reader", G0 / "native.py")
    document = ezdxf.readfile(source_path)
    entities = list(document.modelspace())
    curves = native.collect(entities)
    if native.source_entities(entities) != [
        {"handle": item["handle"], "type": item["entity_type"], "layer": item["layer"]}
        for item in source_boundary["source_entities"]
    ]:
        raise G0GenerationRuntimeError("G0_SOURCE_ENTITY_MISMATCH", "Fresh G0 source entities differ from the G1 source-only request")
    if len(curves) != len(geometry.get("spans", [])) or len(curves) != len(source_boundary["source_spans"]):
        raise G0GenerationRuntimeError("G0_SOURCE_SPAN_MISMATCH", "Fresh G0 source span count differs from the G1 request")
    for index, (span, stored) in enumerate(zip(curves, geometry["spans"])):
        if span.handle != stored["handle"] or span.part != stored["part"] or span.kind != stored["kind"]:
            raise G0GenerationRuntimeError("G0_SOURCE_SPAN_MISMATCH", f"Native source span {index} handle/part/type mismatch")
        if not np.allclose([span.lo, span.hi], stored["interval"], rtol=0, atol=1e-12):
            raise G0GenerationRuntimeError("G0_SOURCE_SPAN_MISMATCH", f"Native source span {index} parameter domain mismatch")

    matrix = source_boundary["source_to_project_transform"]["matrix_3x3"]
    origin = np.asarray([-float(matrix[0][2]), -float(matrix[1][2])], dtype=float)
    stored_origin = np.asarray(geometry.get("origin_mm", []), dtype=float)
    if stored_origin.shape != (2,) or not np.allclose(stored_origin, origin, rtol=0, atol=1e-9):
        raise G0GenerationRuntimeError("G0_PROJECT_ORIGIN_MISMATCH", "Fresh G0 project-local origin differs from the worker-reconstructed original CAD origin")
    region = source_boundary["regions"][0]
    mappings = region["source_segment_mappings"]
    rings = {("outer", 0): region["outer_ring"]}
    rings.update({("hole", index): ring for index, ring in enumerate(region["holes"])})
    mapping_endpoints: dict[str, tuple[np.ndarray, np.ndarray]] = {}
    mappings_by_span: dict[int, list[tuple[int, dict]]] = defaultdict(list)
    for order, mapping in enumerate(mappings):
        role = str(mapping["ring_role"])
        ring_index = int(mapping["ring_index"])
        ring = rings[(role, ring_index)]
        segment_index = int(mapping["segment_index"])
        mapping_endpoints[str(mapping["id"])] = (
            np.asarray(ring[segment_index], dtype=float),
            np.asarray(ring[(segment_index + 1) % len(ring)], dtype=float),
        )
        mappings_by_span[int(mapping["source_span_index"])].append((order, mapping))

    def point_on_request_mapping(mapping: dict, parameter: float) -> np.ndarray:
        start = float(mapping["source_parameter_start"])
        end = float(mapping["source_parameter_end"])
        if abs(end - start) <= 1e-14:
            raise G0GenerationRuntimeError("G1_REQUEST_MAPPING_DEGENERATE", "A request mapping has a zero source interval")
        fraction = (float(parameter) - start) / (end - start)
        if fraction < -1e-9 or fraction > 1.0 + 1e-9:
            raise G0GenerationRuntimeError("G1_RESULT_MAPPING_OUT_OF_RANGE", "Generated boundary parameter is outside its request mapping")
        a, b = mapping_endpoints[str(mapping["id"])]
        if abs(fraction) <= 1e-10:
            return a.copy()
        if abs(fraction - 1.0) <= 1e-10:
            return b.copy()
        return a + min(1.0, max(0.0, fraction)) * (b - a)

    mapping_coverage: dict[str, list[tuple[float, float]]] = defaultdict(list)
    span_coverage: list[list[tuple[float, float]]] = [[] for _ in curves]
    edge_to_segments: dict[int, list[dict]] = {}
    edge_ring_same_as_edge: dict[int, bool] = {}
    max_vertex_error = 0.0
    max_endpoint_error = 0.0
    max_chord_error = 0.0
    boundary_edge_count = 0
    result_segment_count = 0
    report_chord_limit = float(report["chord_limit_mm"])
    request_chord_limit = float(tolerance_policy["values"]["curve_approximation_chord_error_mm"])
    effective_chord_limit = min(report_chord_limit, request_chord_limit)

    for edge_index, edge in enumerate(geometry["edges"]):
        if len(edge["owners"]) != 1:
            continue
        boundary_edge_count += 1
        interval = edge.get("source_interval")
        if not isinstance(interval, list) or len(interval) != 3:
            raise G0GenerationRuntimeError("G0_BOUNDARY_PROVENANCE_MISSING", f"Generated boundary edge {edge_index} has no source interval")
        span_index, t0, t1 = int(interval[0]), float(interval[1]), float(interval[2])
        if span_index < 0 or span_index >= len(curves) or abs(t1 - t0) < 1e-13:
            raise G0GenerationRuntimeError("G0_BOUNDARY_PROVENANCE_INVALID", f"Generated boundary edge {edge_index} has an invalid source interval")
        edge_direction = 1 if t1 > t0 else -1
        if int(edge.get("source_direction", 0)) != edge_direction:
            raise G0GenerationRuntimeError("G0_BOUNDARY_DIRECTION_INVALID", f"Generated boundary edge {edge_index} source direction is inconsistent")
        span = curves[span_index]
        if min(t0, t1) < span.lo - 1e-10 or max(t0, t1) > span.hi + 1e-10:
            raise G0GenerationRuntimeError("G0_BOUNDARY_INTERVAL_OUT_OF_RANGE", f"Generated boundary edge {edge_index} exceeds its native source span")
        span_coverage[span_index].append((min(t0, t1), max(t0, t1)))

        parameters = span.samples(t0, t1, native.FINE)
        stored_points = np.asarray(edge["points"], dtype=float)
        expected_points = np.asarray([_evaluate(span, parameter) - origin for parameter in parameters])
        if expected_points.shape != stored_points.shape:
            raise G0GenerationRuntimeError(
                "G0_BOUNDARY_SAMPLE_MISMATCH",
                f"Generated boundary edge {edge_index} sample count differs from native source re-evaluation",
                {"expected_points": int(len(expected_points)), "stored_points": int(len(stored_points))},
            )
        vertex_errors = np.linalg.norm(expected_points - stored_points, axis=1)
        max_vertex_error = max(max_vertex_error, float(vertex_errors.max(initial=0.0)))
        max_endpoint_error = max(max_endpoint_error, float(max(vertex_errors[0], vertex_errors[-1])))

        segments_for_edge = []
        ring_directions = set()
        for mapping_order, mapping in mappings_by_span.get(span_index, []):
            mapping_id = str(mapping["id"])
            mapping_start = float(mapping["source_parameter_start"])
            mapping_end = float(mapping["source_parameter_end"])
            low = max(min(t0, t1), min(mapping_start, mapping_end))
            high = min(max(t0, t1), max(mapping_start, mapping_end))
            if high - low <= 1e-12:
                continue
            mapping_direction = int(mapping["source_direction"])
            ring_directions.add(mapping_direction)
            segment_start = low if mapping_direction > 0 else high
            segment_end = high if mapping_direction > 0 else low

            mapping_start_point, mapping_end_point = mapping_endpoints[mapping_id]
            segment_start_point = point_on_request_mapping(mapping, segment_start)
            segment_end_point = point_on_request_mapping(mapping, segment_end)
            request_chord = LineString([mapping_start_point, mapping_end_point])
            segment_chord_error = 0.0
            for parameter in np.linspace(segment_start, segment_end, 257):
                source_point = _evaluate(span, float(parameter)) - origin
                segment_chord_error = max(segment_chord_error, float(request_chord.distance(Point(source_point))))
            # Straight source spans should report exactly zero. Shapely/GEOS
            # can return a few picometres of floating-point distance for
            # collinear points; normalize only this numerical representation
            # noise, not any geometric tolerance or candidate policy value.
            if segment_chord_error <= NUMERICAL_CHORD_ZERO_FLOOR_MM:
                segment_chord_error = 0.0
            max_chord_error = max(max_chord_error, segment_chord_error)
            mapping_bound = float(mapping["curve_approximation_chord_error_mm"])
            if segment_chord_error > effective_chord_limit + 1e-9 or segment_chord_error > mapping_bound + 1e-9:
                raise G0GenerationRuntimeError(
                    "G0_NATIVE_CHORD_ERROR",
                    f"Generated result segment for mapping {mapping_id} exceeds its native chord-error bound",
                    {"measured_mm": segment_chord_error, "request_mapping_bound_mm": mapping_bound, "effective_limit_mm": effective_chord_limit},
                )
            segments_for_edge.append({
                "mapping_order": mapping_order,
                "source_mapping_id": mapping_id,
                "source_span_index": span_index,
                "source_parameter_start": segment_start,
                "source_parameter_end": segment_end,
                "source_direction": mapping_direction,
                "curve_approximation_chord_error_mm": segment_chord_error,
                "coordinates": [segment_start_point.tolist(), segment_end_point.tolist()],
            })
            mapping_coverage[mapping_id].append((low, high))
            result_segment_count += 1

        if not segments_for_edge:
            raise G0GenerationRuntimeError("G1_RESULT_BOUNDARY_UNMAPPED", f"Generated boundary edge {edge_index} overlaps no G1 request source mapping")
        if len(ring_directions) != 1:
            raise G0GenerationRuntimeError("G1_RESULT_BOUNDARY_DIRECTION_AMBIGUOUS", f"Generated boundary edge {edge_index} overlaps request mappings with inconsistent ring directions")
        ring_direction = next(iter(ring_directions))
        edge_ring_same_as_edge[edge_index] = ring_direction == edge_direction
        segments_for_edge.sort(key=lambda item: item["mapping_order"])
        edge_to_segments[edge_index] = segments_for_edge

    if max_vertex_error > 1e-6 or max_endpoint_error > 1e-6:
        raise G0GenerationRuntimeError("G0_NATIVE_VERTEX_ERROR", "Generated boundary vertices do not match original native CAD within 1e-6 mm")
    if max_chord_error > effective_chord_limit + 1e-9:
        raise G0GenerationRuntimeError("G0_NATIVE_CHORD_ERROR", "Generated boundary chord error exceeds the request/report limit")

    for span_index, (span, intervals) in enumerate(zip(curves, span_coverage)):
        if not intervals:
            raise G0GenerationRuntimeError("G0_SOURCE_SPAN_UNMAPPED", f"Native source span {span_index} has no generated boundary mapping")
        cursor = span.lo
        for start, end in sorted(intervals):
            if abs(start - cursor) > 1e-9:
                raise G0GenerationRuntimeError("G0_SOURCE_INTERVAL_GAP_OR_OVERLAP", f"Native source span {span_index} has a gap/overlap at {cursor:.12g}")
            cursor = end
        if abs(cursor - span.hi) > 1e-9:
            raise G0GenerationRuntimeError("G0_SOURCE_INTERVAL_INCOMPLETE", f"Native source span {span_index} is not fully covered")

    for mapping in mappings:
        mapping_id = str(mapping["id"])
        intervals = sorted(mapping_coverage.get(mapping_id, []))
        if not intervals:
            raise G0GenerationRuntimeError("G1_REQUEST_MAPPING_UNUSED", f"G1 request mapping {mapping_id} is not represented in the generated result")
        cursor = min(float(mapping["source_parameter_start"]), float(mapping["source_parameter_end"]))
        expected_end = max(float(mapping["source_parameter_start"]), float(mapping["source_parameter_end"]))
        for start, end in intervals:
            if abs(start - cursor) > 1e-9:
                raise G0GenerationRuntimeError("G1_RESULT_MAPPING_GAP_OR_OVERLAP", f"G1 request mapping {mapping_id} has a result gap/overlap at {cursor:.12g}")
            cursor = end
        if abs(cursor - expected_end) > 1e-9:
            raise G0GenerationRuntimeError("G1_RESULT_MAPPING_INCOMPLETE", f"G1 request mapping {mapping_id} is not fully represented in the generated result")

    edge_points: dict[int, list[list[float]]] = {}
    node_updates: dict[int, list[float]] = {}
    for edge_index, edge in enumerate(geometry["edges"]):
        if len(edge["owners"]) != 1:
            continue
        segments = edge_to_segments[edge_index]
        ring_points = []
        for segment in segments:
            coords = [list(map(float, point)) for point in segment["coordinates"]]
            if not ring_points:
                ring_points.extend(coords)
            else:
                if float(np.linalg.norm(np.asarray(ring_points[-1]) - np.asarray(coords[0]))) > 1e-6:
                    raise G0GenerationRuntimeError("G1_REQUEST_RING_EDGE_DISCONTINUITY", f"Request-ring pieces do not join along G0 boundary edge {edge_index}")
                ring_points.extend(coords[1:])
        if len(ring_points) < 2:
            raise G0GenerationRuntimeError("G1_REQUEST_RING_EDGE_COLLAPSED", f"Request-ring reconstruction collapsed G0 boundary edge {edge_index}")
        a, b = map(int, edge["nodes"])
        t0, t1 = float(edge["source_interval"][1]), float(edge["source_interval"][2])
        if abs(t1 - t0) <= 1e-13:
            raise G0GenerationRuntimeError("G0_BOUNDARY_PROVENANCE_INVALID", f"Boundary edge {edge_index} has a zero source interval")
        if not edge_ring_same_as_edge[edge_index]:
            ring_points = list(reversed(ring_points))
        start_point, end_point = ring_points[0], ring_points[-1]
        for node_id, point in ((a, start_point), (b, end_point)):
            if node_id in node_updates and float(np.linalg.norm(np.asarray(node_updates[node_id]) - np.asarray(point))) > 1e-6:
                raise G0GenerationRuntimeError("G1_BOUNDARY_NODE_MAPPING_CONFLICT", f"Adjacent native source spans disagree at G0 boundary node {node_id}")
            node_updates[node_id] = list(map(float, point))
        edge_points[edge_index] = ring_points

    boundary = deepcopy(source_boundary)
    boundary["_diagnostic_edge_to_segments"] = edge_to_segments
    boundary["_diagnostic_edge_ring_same_as_edge"] = edge_ring_same_as_edge
    boundary["_diagnostic_edge_points"] = edge_points
    boundary["_diagnostic_node_updates"] = node_updates
    boundary["_diagnostic_evidence"] = {
        "source_mapping_count": len(mappings),
        "source_span_count": len(curves),
        "chord_error_value_is_upper_bound": False,
        "native_curve_re_evaluation_performed": True,
        "native_chord_mapping_count": len(mappings),
        "result_boundary_segment_count": result_segment_count,
        "request_mapping_coverage": "PASS",
    }
    evidence = {
        "boundary_edge_count": boundary_edge_count,
        "result_boundary_segment_count": result_segment_count,
        "request_mapping_count": len(mappings),
        "native_vertex_error_max_mm": max_vertex_error,
        "native_endpoint_error_max_mm": max_endpoint_error,
        "native_chord_error_max_mm": max_chord_error,
        "native_chord_error_limit_mm": effective_chord_limit,
        "numerical_chord_zero_floor_mm": NUMERICAL_CHORD_ZERO_FLOOR_MM,
        "source_span_coverage": "PASS",
        "request_mapping_coverage": "PASS",
        "native_source_re_evaluation": "PASS",
    }
    return boundary, evidence



def reconcile_geometry_to_request_boundary(geometry: dict, boundary: dict, chord_error_limit_mm: float) -> tuple[dict, dict]:
    """Snap only G0 boundary-contact nodes to the exact G1 source-only ring.

    Every shared internal seam endpoint is updated through the same canonical
    G0 node ID. Boundary edges are rebuilt from the request chord pieces, so
    the G1 face union has exactly the immutable request boundary rather than
    a second, independently sampled approximation of the same native curve.
    """
    adjusted = deepcopy(geometry)
    node_updates = boundary.get("_diagnostic_node_updates", {})
    edge_points = boundary.get("_diagnostic_edge_points", {})
    boundary_edge_indices = {
        index for index, edge in enumerate(geometry["edges"]) if len(edge["owners"]) == 1
    }
    if set(edge_points) != boundary_edge_indices:
        raise G0GenerationRuntimeError("G1_BOUNDARY_RECONCILIATION_INCOMPLETE", "Not every G0 boundary edge has a request-ring reconstruction")
    expected_boundary_nodes = {
        int(node_id)
        for edge in geometry["edges"] if len(edge["owners"]) == 1
        for node_id in edge["nodes"]
    }
    if set(map(int, node_updates)) != expected_boundary_nodes:
        raise G0GenerationRuntimeError("G1_BOUNDARY_NODE_RECONCILIATION_INCOMPLETE", "Boundary node update set does not exactly match G0 boundary topology")
    original_nodes: dict[int, np.ndarray] = {}
    for edge in geometry["edges"]:
        a, b = map(int, edge["nodes"])
        original_nodes.setdefault(a, np.asarray(edge["points"][0], dtype=float))
        original_nodes.setdefault(b, np.asarray(edge["points"][-1], dtype=float))

    max_displacement = 0.0
    for node_id, point in node_updates.items():
        node_id = int(node_id)
        if node_id not in original_nodes:
            raise G0GenerationRuntimeError("G0_BOUNDARY_NODE_UNKNOWN", f"Boundary node {node_id} is not present in G0 topology")
        displacement = float(np.linalg.norm(np.asarray(point, dtype=float) - original_nodes[node_id]))
        max_displacement = max(max_displacement, displacement)
        if displacement > float(chord_error_limit_mm) + 1e-9:
            raise G0GenerationRuntimeError(
                "G1_BOUNDARY_RECONCILIATION_EXCEEDS_CHORD_TOLERANCE",
                f"Boundary node {node_id} would move {displacement:.9g} mm, beyond the {float(chord_error_limit_mm):.9g} mm request chord tolerance.",
                {"node_id": node_id, "displacement_mm": displacement, "limit_mm": float(chord_error_limit_mm)},
            )

    for edge_index, edge in enumerate(adjusted["edges"]):
        a, b = map(int, edge["nodes"])
        points = [list(map(float, point)) for point in edge["points"]]
        if a in node_updates:
            points[0] = list(map(float, node_updates[a]))
        if b in node_updates:
            points[-1] = list(map(float, node_updates[b]))
        if edge_index in edge_points:
            points = [list(map(float, point)) for point in edge_points[edge_index]]
            if a in node_updates and float(np.linalg.norm(np.asarray(points[0]) - np.asarray(node_updates[a]))) > 1e-8:
                raise G0GenerationRuntimeError("G1_BOUNDARY_EDGE_NODE_MISMATCH", f"Reconciled boundary edge {edge_index} start does not match its canonical node")
            if b in node_updates and float(np.linalg.norm(np.asarray(points[-1]) - np.asarray(node_updates[b]))) > 1e-8:
                raise G0GenerationRuntimeError("G1_BOUNDARY_EDGE_NODE_MISMATCH", f"Reconciled boundary edge {edge_index} end does not match its canonical node")
        edge["points"] = points

    shared_seam_endpoint_count = sum(
        1
        for edge in adjusted["edges"] if len(edge["owners"]) == 2
        for node_id in edge["nodes"] if int(node_id) in node_updates
    )
    evidence = {
        "method": "source-only-request-ring-node-reconciliation-v1",
        "adjusted_boundary_node_count": len(node_updates),
        "adjusted_boundary_edge_count": len(edge_points),
        "shared_seam_endpoint_count": shared_seam_endpoint_count,
        "max_boundary_node_displacement_mm": max_displacement,
        "all_shared_seam_endpoints_updated_by_canonical_node_id": True,
        "g1_boundary_matches_request_ring": True,
    }
    return adjusted, evidence


def _derive_face_metrics(geometry: dict, report: dict) -> list[dict]:
    """Use the same G0 stone classifier and convex-turn counter as its own gate."""
    live_region = ROOT / "development" / "records" / "G0-LIVE-REGION"
    if str(live_region) not in sys.path:
        sys.path.insert(0, str(live_region))
    import regions

    stones = []
    grade_area: dict[str, float] = {}
    total_area = 0.0
    for face_index in range(int(geometry["stones"])):
        lines = [
            LineString(edge["points"])
            for edge in geometry["edges"]
            if face_index in edge["owners"]
        ]
        state = regions.stone(lines)
        face = state["face"]
        circular_edges = int(regions.count(face))
        effective_edges = int(state["measure"].effective_edge_count)
        grade = str(state["grade"])
        stones.append({
            "grade": grade,
            "circular_edges": circular_edges,
            "effective_edges": effective_edges,
            "area_mm2": float(face.area),
            "effective_width_mm": float(state["measure"].effective_width_mm),
            "aspect_ratio": float(state["measure"].aspect_ratio),
            "stock_fits": bool(state["stock"].fits),
        })
        grade_area[grade] = grade_area.get(grade, 0.0) + float(face.area)
        total_area += float(face.area)
        if not 5 <= circular_edges <= 8 or not 5 <= effective_edges <= 8:
            raise G0GenerationRuntimeError(
                "G0_FACE_HARD_GATE_FAILED",
                f"Generated face {face_index} does not satisfy the locked 5–8 dual edge counters",
                {"face_index": face_index, "circular_edges": circular_edges, "effective_edges": effective_edges},
            )

    if len(stones) != int(geometry["stones"]):
        raise G0GenerationRuntimeError("G0_FACE_COUNT_MISMATCH", "Per-face metrics do not cover every generated G0 face")
    if report.get("violations") or report.get("local_pass") is not True:
        raise G0GenerationRuntimeError(
            "G0_LOCAL_QUALITY_GATE_FAILED",
            "The fixed G0 diagnostic run did not pass its own local geometry/stock/junction gates",
            {"local_pass": report.get("local_pass"), "violations": report.get("violations", [])},
        )

    reported = report.get("grade_area", {})
    for grade, area in grade_area.items():
        ratio = area / total_area if total_area else 0.0
        if grade not in reported or abs(float(reported[grade]) - ratio) > 1e-8:
            raise G0GenerationRuntimeError(
                "G0_GRADE_METRIC_MISMATCH",
                "Recomputed per-face grades do not reconcile with the G0 report grade-area summary",
                {"grade": grade, "recomputed_ratio": ratio, "reported_ratio": reported.get(grade)},
            )
    return stones


def _engine_identity() -> tuple[dict, list[dict]]:
    manifest, build_sha, versions = _source_manifest()
    return {
        "name": "g0-live-region-native-cad-diagnostic",
        "version": "0.1.0",
        "build_sha": build_sha,
        "dependency_versions": versions,
    }, manifest


def execute_g0_generation(request: dict, job_id: str) -> tuple[dict, dict, Path]:
    """Execute exactly one fixed G0 diagnostic run and return a G1 result payload."""
    try:
        plan = plan_g0_execution(request)
    except G0ExecutionPlanError as exc:
        raise G0GenerationRuntimeError(exc.code, str(exc), {"generator_invoked": False}) from exc

    payload = request["payload"]
    source_sha = str(payload["boundary"]["source_asset_sha256"]).lower()
    fixture = FIXED_FIXTURES.get(source_sha)
    fixture_case = fixture["case"] if fixture else None
    expected_piece_count = int(fixture["piece_count"]) if fixture else None
    task_id = os.environ.get(TASK_ENV, "G2-11")
    task_scope_valid = task_id in ("G2-11", "G2-12") and not (task_id == "G2-11" and fixture_case != "arc")
    if (
        not task_scope_valid
        or fixture is None
        or not payload["parameters"]["diagnostic_only"]
        or plan["style_profile"]["style_key"] != FIXED_STYLE
        or int(plan["seed"]) != FIXED_SEED
        or int(plan["piece_count"]) != expected_piece_count
        or tuple(map(float, plan["net_stock_mm"])) != FIXED_NET_MM
    ):
        raise G0GenerationRuntimeError(
            "G0_GENERATION_SCOPE_REJECTED",
            "The diagnostic worker accepts only hash-pinned ARC/SPLINE/bulge/hole fixtures with style A, seed 43, their frozen preflight counts and the 1170×570 mm diagnostic net; G2-11 remains ARC-only. No alternate run is attempted.",
            {
                "generator_invoked": False,
                "task": task_id,
                "fixture": fixture_case,
                "source_sha256": source_sha,
                "style": plan["style_profile"].get("style_key"),
                "seed": plan["seed"],
                "piece_count": plan["piece_count"],
                "expected_piece_count": expected_piece_count,
                "net_stock_mm": plan["net_stock_mm"],
            },
        )

    source_meta, source_bytes = read_source_asset_bytes(source_sha)
    if sha256(source_bytes).hexdigest() != source_sha:
        raise G0GenerationRuntimeError("SOURCE_ASSET_SHA_MISMATCH", "Resolved original CAD bytes do not match the requested SHA-256")
    try:
        source_boundary, source_check = build_source_only_g1_boundary(
            source_bytes, source_sha, payload["boundary"],
            float(payload["tolerance_policy"]["values"]["curve_approximation_chord_error_mm"]),
        )
        if rfc8785.dumps(source_boundary) != rfc8785.dumps(payload["boundary"]):
            raise G0GenerationRuntimeError(
                "NATIVE_CAD_REQUEST_BOUNDARY_MISMATCH",
                "The submitted G1 request boundary does not match an independent source-only reconstruction from the original CAD.",
            )
    except Exception as exc:
        if isinstance(exc, G0GenerationRuntimeError):
            raise
        raise G0GenerationRuntimeError(
            "NATIVE_CAD_SOURCE_REVALIDATION_FAILED",
            f"Worker-side original CAD source verification failed: {exc}",
            {"generator_invoked": False, "source_sha256": source_sha},
        ) from exc

    output_value = os.environ.get(OUTPUT_ENV)
    if output_value:
        output_root = Path(output_value).resolve()
        output_root.mkdir(parents=True, exist_ok=True)
        if any(output_root.iterdir()):
            raise G0GenerationRuntimeError("OUTPUT_DIRECTORY_NOT_EMPTY", f"{task_id} {fixture_case} evidence output directory must be empty before the one-shot run")
    else:
        output_root = Path(__import__("tempfile").mkdtemp(prefix=f"nss-{task_id.lower()}-{fixture_case}-"))
    source_path = output_root / "input-source.dxf"
    source_path.write_bytes(source_bytes)
    g0_output = output_root / "g0-output"
    g0_output.mkdir()

    command = [
        sys.executable,
        str(GENERATOR),
        str(source_path),
        FIXED_STYLE,
        str(FIXED_SEED),
        str(expected_piece_count),
        str(g0_output),
        "--net",
        str(FIXED_NET_MM[0]),
        str(FIXED_NET_MM[1]),
        "--worker",
    ]
    started = time.perf_counter()
    try:
        completed = subprocess.run(
            command,
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=GENERATOR_TIMEOUT_SECONDS,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        (output_root / "generator-stdout.txt").write_text(str(exc.stdout or ""), encoding="utf-8")
        (output_root / "generator-stderr.txt").write_text(str(exc.stderr or ""), encoding="utf-8")
        raise G0GenerationRuntimeError(
            "G0_GENERATOR_TIMEOUT",
            f"Fixed G0 generator exceeded the {GENERATOR_TIMEOUT_SECONDS}-second single-attempt limit.",
            {"generator_invoked": True, "generator_invocation_count": 1, "seed": FIXED_SEED},
        ) from exc
    elapsed = time.perf_counter() - started
    (output_root / "generator-stdout.txt").write_text(completed.stdout, encoding="utf-8")
    (output_root / "generator-stderr.txt").write_text(completed.stderr, encoding="utf-8")

    required_outputs = ("geometry.json", "report.json", "network.dxf")
    if completed.returncode != 0 or any(not (g0_output / name).is_file() for name in required_outputs):
        failure = {
            "generator_invoked": True,
            "generator_invocation_count": 1,
            "returncode": completed.returncode,
            "seed": FIXED_SEED,
            "stdout_tail": completed.stdout[-4000:],
            "stderr_tail": completed.stderr[-4000:],
            "partial_files": sorted(path.name for path in g0_output.iterdir()),
        }
        _write_json(output_root / "failure.json", failure)
        raise G0GenerationRuntimeError(
            "G0_GENERATOR_FAILED",
            "The one permitted fixed-seed G0 diagnostic invocation did not produce a complete geometry/report/DXF set.",
            failure,
        )

    geometry = _read_json(g0_output / "geometry.json")
    report = _read_json(g0_output / "report.json")
    if (
        geometry.get("input_sha256", "").lower() != source_sha
        or geometry.get("style") != FIXED_STYLE
        or int(geometry.get("seed", -1)) != FIXED_SEED
        or int(geometry.get("stones", -1)) != expected_piece_count
        or report.get("diagnostic_only") is not True
        or report.get("production_released") is not False
        or report.get("local_pass") is not True
    ):
        raise G0GenerationRuntimeError(
            "G0_GENERATION_OUTPUT_BINDING_FAILED",
            "Fresh G0 geometry/report do not match the fixed request or diagnostic release boundary.",
            {"generator_invoked": True, "generator_invocation_count": 1, "geometry_seed": geometry.get("seed"), "geometry_stones": geometry.get("stones"), "report_local_pass": report.get("local_pass")},
        )

    archived_geometry = _read_json(G0 / "solved" / fixture_case / "geometry.json")
    replay_geometry_equal = geometry == archived_geometry

    try:
        boundary, native_curve_evidence = map_generated_boundary_to_request(
            source_path, geometry, report, payload["boundary"], payload["tolerance_policy"]
        )
    except Exception as exc:
        if isinstance(exc, G0GenerationRuntimeError):
            details = dict(exc.details)
            details.update({
                "generator_invoked": True,
                "generator_invocation_count": 1,
                "fixture": fixture_case,
                "source_sha256": source_sha,
                "seed": FIXED_SEED,
                "piece_count": expected_piece_count,
                "output_directory": str(output_root),
            })
            raise G0GenerationRuntimeError(exc.code, str(exc), details) from exc
        raise G0GenerationRuntimeError(
            "G1_NATIVE_BOUNDARY_CONVERSION_FAILED",
            f"Fresh G0 geometry could not be mapped onto the immutable source-only G1 boundary request: {exc}",
            {
                "generator_invoked": True,
                "generator_invocation_count": 1,
                "fixture": fixture_case,
                "source_sha256": source_sha,
                "seed": FIXED_SEED,
                "piece_count": expected_piece_count,
                "output_directory": str(output_root),
            },
        ) from exc

    try:
        geometry_for_g1, boundary_reconciliation = reconcile_geometry_to_request_boundary(
            geometry,
            boundary,
            float(payload["tolerance_policy"]["values"]["curve_approximation_chord_error_mm"]),
        )
        face_metrics = _derive_face_metrics(geometry, report)
        result_report = deepcopy(report)
        result_report["stones"] = face_metrics
        result_example = _read_json(G1 / "examples" / "generation-result.valid.json")
        engine_identity, source_manifest = _engine_identity()
        seed_execution = {
            "requested_seed": FIXED_SEED,
            "effective_seed": FIXED_SEED,
            "recovery_policy_id": f"{task_id.lower()}-fixed-seed-single-attempt-v1",
            "seed_attempts": [{"seed": FIXED_SEED, "returncode": completed.returncode, "pass": True}],
        }
        result_payload = build_g1_result(
            geometry_for_g1,
            result_report,
            boundary,
            payload,
            result_example,
            request_sha256=request["request_sha256"],
            seed_execution=seed_execution,
            engine_identity=engine_identity,
        )
        _schema_validate(G1 / "schemas" / "generation-result.schema.json", result_payload, "G1 generation result")
        topology = validate_g1_result_semantics(result_payload)
    except Exception as exc:
        raise G0GenerationRuntimeError(
            "G1_GENERATION_RESULT_CONVERSION_FAILED",
            f"Fresh G0 geometry/report could not be converted into a valid G1 generation result: {exc}",
            {"generator_invoked": True, "generator_invocation_count": 1},
        ) from exc

    result_envelope = make_result_envelope(request, result_payload)
    result_envelope["job_id"] = job_id
    try:
        envelope_pair = verify_envelope_pair(request, result_envelope)
    except Exception as exc:
        raise G0GenerationRuntimeError(
            "G1_RESULT_ENVELOPE_BINDING_FAILED",
            f"G1 generation result envelope does not match the immutable request: {exc}",
            {"generator_invoked": True, "generator_invocation_count": 1},
        ) from exc
    if result_payload["input_binding"]["request_sha256"] != request["request_sha256"]:
        raise G0GenerationRuntimeError(
            "G1_RESULT_REQUEST_HASH_MISMATCH",
            "G1 generation result input_binding.request_sha256 does not echo the RFC 8785 request-envelope digest.",
            {"generator_invoked": True, "generator_invocation_count": 1},
        )

    _write_json(output_root / "g0-geometry.json", geometry)
    _write_json(output_root / "g1-reconciled-geometry.json", geometry_for_g1)
    _write_json(output_root / "g0-report.json", report)
    (output_root / "g0-network.dxf").write_bytes((g0_output / "network.dxf").read_bytes())
    _write_json(output_root / "g1-generation-request.json", request)
    _write_json(output_root / "g1-generation-result.json", result_payload)
    _write_json(output_root / "g1-result-envelope.json", result_envelope)
    if (g0_output / "sample.png").exists():
        (g0_output / "sample.png").unlink()

    output_hashes = {}
    for name in (
        "input-source.dxf",
        "g0-geometry.json",
        "g1-reconciled-geometry.json",
        "g0-report.json",
        "g0-network.dxf",
        "g1-generation-request.json",
        "g1-generation-result.json",
        "g1-result-envelope.json",
    ):
        path = output_root / name
        output_hashes[name] = {
            "bytes": path.stat().st_size,
            "sha256": sha256(path.read_bytes()).hexdigest(),
        }

    evidence = {
        "task": task_id,
        "fixture": fixture_case,
        "status": "PASS_DIAGNOSTIC_SCOPE",
        "generator_invoked": True,
        "generator_invocation_count": 1,
        "generator_command": command,
        "generator_returncode": completed.returncode,
        "generator_elapsed_seconds": elapsed,
        "source_asset": source_meta,
        "source_sha256": source_sha,
        "source_worker_revalidation": source_check,
        "style": FIXED_STYLE,
        "source_image_sha256": payload["style"]["source_image_sha256"],
        "requested_seed": FIXED_SEED,
        "effective_seed": FIXED_SEED,
        "seed_attempts": [{"seed": FIXED_SEED, "returncode": completed.returncode, "pass": True}],
        "piece_count": expected_piece_count,
        "piece_count_policy": plan["piece_count_policy"],
        "net_stock_mm": list(FIXED_NET_MM),
        "net_stock_source": plan["net_stock_source"],
        "production_ready": False,
        "production_blockers": plan["blockers"],
        "g0_local_pass": report["local_pass"],
        "g0_face_count": geometry["stones"],
        "g0_shared_seam_count": sum(1 for edge in geometry["edges"] if len(edge["owners"]) == 2),
        "g0_boundary_edge_count": sum(1 for edge in geometry["edges"] if len(edge["owners"]) == 1),
        "g0_four_way_junctions": report["junctions"]["four"],
        "g0_near_junctions": report["junctions"]["near"],
        "g0_overlap_mm2": report["overlap_mm2"],
        "g0_area_error_mm2": report["area_error_mm2"],
        "g0_grade_area": report["grade_area"],
        "archived_geometry_exact_replay": replay_geometry_equal,
        "native_curve_evidence": native_curve_evidence,
        "g1_boundary_reconciliation": boundary_reconciliation,
        "g1_topology": topology,
        "g1_boundary_mapping_count": len(payload["boundary"]["regions"][0]["source_segment_mappings"]),
        "g1_result_segment_count": len(result_payload["geometry"]["boundary_segments"]),
        "g1_request_sha256": request["request_sha256"],
        "g1_result_payload_sha256": sha256(rfc8785.dumps(result_payload)).hexdigest(),
        "g1_result_envelope_binding": envelope_pair,
        "g1_design_qa": result_payload["qa"]["design"]["result"],
        "g1_fabrication_qa": result_payload["qa"]["fabrication"]["result"],
        "g1_delivery_qa": result_payload["qa"]["delivery"]["result"],
        "engine": engine_identity,
        "source_code_manifest": source_manifest,
        "output_hashes": output_hashes,
        "output_directory": str(output_root),
        "production_released": False,
    }
    _write_json(output_root / "run-manifest.json", evidence)
    return result_payload, evidence, output_root

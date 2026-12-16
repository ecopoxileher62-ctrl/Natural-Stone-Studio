"""G2-11 one-case diagnostic execution of the archived native-CAD G0 entry.

This module is called by the G1 transport worker for one explicitly bounded
fixture only. It never retries a seed, changes G0 files, or promotes diagnostic
geometry to production.
"""
from __future__ import annotations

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

from fabrication_binding import make_result_envelope, verify_envelope_pair
from g0_bridge import (
    G0BridgeError,
    build_g1_boundary_with_native_chords,
    build_g1_result,
    validate_g1_result_semantics,
)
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
ARC_SOURCE_SHA256 = "c70e1f0f650975ea86ce1889e54f1e3fc47b80bfed29128f61f711940ffa8837"
FIXED_STYLE = "A"
FIXED_SEED = 43
FIXED_PIECE_COUNT = 38
FIXED_NET_MM = (1170.0, 570.0)
GENERATOR_TIMEOUT_SECONDS = 90
GENERATOR = G0 / "curve_trial.py"
OUTPUT_ENV = "NSS_G2_GENERATION_OUTPUT_DIR"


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


def _verify_original_source_payload(payload: dict) -> dict:
    """Use the existing worker trust-boundary check on the nested G1 boundary."""
    from native_boundary_runtime import _verify_native_source_payload

    boundary = payload["boundary"]
    native_payload = {
        "source_asset_sha256": boundary["source_asset_sha256"],
        "source_units": boundary["source_units"],
        "source_to_project_transform": boundary["source_to_project_transform"],
        "source_entities": boundary["source_entities"],
        "source_spans": boundary["source_spans"],
        "regions": boundary["regions"],
    }
    return _verify_native_source_payload(native_payload)


def _native_chord_mappings(source_path: Path, geometry: dict, report: dict) -> tuple[dict, dict]:
    """Re-evaluate the actual generated boundary edges against original CAD spans."""
    native = _load_module("g2_g11_native_reader", G0 / "native.py")
    document = ezdxf.readfile(source_path)
    if document.units != 4:
        raise G0GenerationRuntimeError("G0_SOURCE_UNITS_INVALID", "Original native CAD source is not declared in millimetres")
    entities = list(document.modelspace())
    curves = native.collect(entities)
    source_entities = native.source_entities(entities)
    if source_entities != geometry.get("source_entities"):
        raise G0GenerationRuntimeError("G0_SOURCE_ENTITY_MISMATCH", "Fresh G0 output source entity catalogue differs from the original CAD")
    if len(curves) != len(geometry.get("spans", [])):
        raise G0GenerationRuntimeError("G0_SOURCE_SPAN_MISMATCH", "Fresh G0 output source span count differs from the original CAD")

    for index, (span, stored) in enumerate(zip(curves, geometry["spans"])):
        if span.handle != stored["handle"] or span.part != stored["part"] or span.kind != stored["kind"]:
            raise G0GenerationRuntimeError("G0_SOURCE_SPAN_MISMATCH", f"Native source span {index} handle/part/type mismatch")
        if not np.allclose([span.lo, span.hi], stored["interval"], rtol=0, atol=1e-12):
            raise G0GenerationRuntimeError("G0_SOURCE_SPAN_MISMATCH", f"Native source span {index} parameter domain mismatch")

    origin = np.asarray(geometry["origin_mm"], dtype=float)
    coverage: list[list[tuple[float, float]]] = [[] for _ in curves]
    edge_chord_mappings: dict[int, list[dict]] = {}
    max_vertex_error = 0.0
    max_endpoint_error = 0.0
    max_chord_error = 0.0
    boundary_edge_count = 0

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
        if int(edge.get("source_direction", 0)) != (1 if t1 > t0 else -1):
            raise G0GenerationRuntimeError("G0_BOUNDARY_DIRECTION_INVALID", f"Generated boundary edge {edge_index} source direction is inconsistent")
        span = curves[span_index]
        if min(t0, t1) < span.lo - 1e-10 or max(t0, t1) > span.hi + 1e-10:
            raise G0GenerationRuntimeError("G0_BOUNDARY_INTERVAL_OUT_OF_RANGE", f"Generated boundary edge {edge_index} exceeds its native source span")
        coverage[span_index].append((min(t0, t1), max(t0, t1)))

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

        chord_records = []
        for chord_index, (ta, tb) in enumerate(zip(parameters, parameters[1:])):
            chord = LineString([stored_points[chord_index], stored_points[chord_index + 1]])
            chord_error = 0.0
            for parameter in np.linspace(float(ta), float(tb), 257):
                source_point = _evaluate(span, float(parameter)) - origin
                chord_error = max(chord_error, float(chord.distance(Point(source_point))))
            max_chord_error = max(max_chord_error, chord_error)
            chord_records.append({
                "source_span_index": span_index,
                "source_parameter_start": float(ta),
                "source_parameter_end": float(tb),
                "curve_approximation_chord_error_mm": chord_error,
            })
        edge_chord_mappings[edge_index] = chord_records

    for span_index, (span, intervals) in enumerate(zip(curves, coverage)):
        if not intervals:
            raise G0GenerationRuntimeError("G0_SOURCE_SPAN_UNMAPPED", f"Native source span {span_index} has no generated boundary mapping")
        cursor = span.lo
        for start, end in sorted(intervals):
            if abs(start - cursor) > 1e-9:
                raise G0GenerationRuntimeError("G0_SOURCE_INTERVAL_GAP_OR_OVERLAP", f"Native source span {span_index} has a parameter gap/overlap at {cursor:.12g}")
            cursor = end
        if abs(cursor - span.hi) > 1e-9:
            raise G0GenerationRuntimeError("G0_SOURCE_INTERVAL_INCOMPLETE", f"Native source span {span_index} is not fully covered")

    chord_limit = float(report["chord_limit_mm"])
    if max_vertex_error > 1e-6 or max_endpoint_error > 1e-6:
        raise G0GenerationRuntimeError("G0_NATIVE_VERTEX_ERROR", "Generated boundary vertices do not match the original native CAD source within 1e-6 mm")
    if max_chord_error > chord_limit + 1e-9:
        raise G0GenerationRuntimeError("G0_NATIVE_CHORD_ERROR", "Generated boundary chord error exceeds the archived candidate limit")
    evidence = {
        "boundary_edge_count": boundary_edge_count,
        "native_vertex_error_max_mm": max_vertex_error,
        "native_endpoint_error_max_mm": max_endpoint_error,
        "native_chord_error_max_mm": max_chord_error,
        "native_chord_error_limit_mm": chord_limit,
        "source_span_coverage": "PASS",
        "native_source_re_evaluation": "PASS",
    }
    return edge_chord_mappings, evidence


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
    if (
        not payload["parameters"]["diagnostic_only"]
        or source_sha != ARC_SOURCE_SHA256
        or plan["style_profile"]["style_key"] != FIXED_STYLE
        or int(plan["seed"]) != FIXED_SEED
        or int(plan["piece_count"]) != FIXED_PIECE_COUNT
        or tuple(map(float, plan["net_stock_mm"])) != FIXED_NET_MM
    ):
        raise G0GenerationRuntimeError(
            "G0_GENERATION_SCOPE_REJECTED",
            "This G2-11 worker is limited to the fixed ARC / style A / seed 43 / 38-piece diagnostic case; no alternate run is attempted.",
            {
                "generator_invoked": False,
                "source_sha256": source_sha,
                "style": plan["style_profile"].get("style_key"),
                "seed": plan["seed"],
                "piece_count": plan["piece_count"],
                "net_stock_mm": plan["net_stock_mm"],
            },
        )

    try:
        source_check = _verify_original_source_payload(payload)
    except Exception as exc:
        raise G0GenerationRuntimeError(
            "NATIVE_CAD_SOURCE_REVALIDATION_FAILED",
            f"Worker-side original CAD source verification failed: {exc}",
            {"generator_invoked": False, "source_sha256": source_sha},
        ) from exc

    source_meta, source_bytes = read_source_asset_bytes(source_sha)
    if sha256(source_bytes).hexdigest() != source_sha:
        raise G0GenerationRuntimeError("SOURCE_ASSET_SHA_MISMATCH", "Resolved original CAD bytes do not match the requested SHA-256")

    output_value = os.environ.get(OUTPUT_ENV)
    if output_value:
        output_root = Path(output_value).resolve()
        output_root.mkdir(parents=True, exist_ok=True)
        if any(output_root.iterdir()):
            raise G0GenerationRuntimeError("OUTPUT_DIRECTORY_NOT_EMPTY", "G2-11 evidence output directory must be empty before the one-shot run")
    else:
        output_root = Path(__import__("tempfile").mkdtemp(prefix="nss-g2-11-"))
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
        str(FIXED_PIECE_COUNT),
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
        or int(geometry.get("stones", -1)) != FIXED_PIECE_COUNT
        or report.get("diagnostic_only") is not True
        or report.get("production_released") is not False
        or report.get("local_pass") is not True
    ):
        raise G0GenerationRuntimeError(
            "G0_GENERATION_OUTPUT_BINDING_FAILED",
            "Fresh G0 geometry/report do not match the fixed request or diagnostic release boundary.",
            {"generator_invoked": True, "generator_invocation_count": 1, "geometry_seed": geometry.get("seed"), "geometry_stones": geometry.get("stones"), "report_local_pass": report.get("local_pass")},
        )

    archived_geometry = _read_json(G0 / "solved" / "arc" / "geometry.json")
    replay_geometry_equal = geometry == archived_geometry

    try:
        chord_mappings, native_curve_evidence = _native_chord_mappings(source_path, geometry, report)
        boundary = build_g1_boundary_with_native_chords(geometry, report, chord_mappings)
    except Exception as exc:
        raise G0GenerationRuntimeError(
            "G1_NATIVE_BOUNDARY_CONVERSION_FAILED",
            f"Fresh G0 geometry could not be converted to complete native G1 boundary mappings: {exc}",
            {"generator_invoked": True, "generator_invocation_count": 1},
        ) from exc

    public_boundary = {key: value for key, value in boundary.items() if not key.startswith("_")}
    if rfc8785.dumps(public_boundary) != rfc8785.dumps(payload["boundary"]):
        raise G0GenerationRuntimeError(
            "G1_REQUEST_RESULT_BOUNDARY_MISMATCH",
            "Fresh G0 output boundary/source mappings do not exactly match the immutable G1 request boundary; result conversion is rejected.",
            {"generator_invoked": True, "generator_invocation_count": 1, "fresh_mapping_count": len(public_boundary["regions"][0]["source_segment_mappings"]), "request_mapping_count": len(payload["boundary"]["regions"][0]["source_segment_mappings"])},
        )

    try:
        face_metrics = _derive_face_metrics(geometry, report)
        result_report = deepcopy(report)
        result_report["stones"] = face_metrics
        result_example = _read_json(G1 / "examples" / "generation-result.valid.json")
        engine_identity, source_manifest = _engine_identity()
        seed_execution = {
            "requested_seed": FIXED_SEED,
            "effective_seed": FIXED_SEED,
            "recovery_policy_id": "g2-11-fixed-seed-single-attempt-v1",
            "seed_attempts": [{"seed": FIXED_SEED, "returncode": completed.returncode, "pass": True}],
        }
        result_payload = build_g1_result(
            geometry,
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
        "task": "G2-11",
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
        "piece_count": FIXED_PIECE_COUNT,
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
        "g1_topology": topology,
        "g1_boundary_mapping_count": len(payload["boundary"]["regions"][0]["source_segment_mappings"]),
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

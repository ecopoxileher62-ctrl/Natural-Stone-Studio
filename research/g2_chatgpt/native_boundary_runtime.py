"""G2 local G1 runtime for native CAD boundary validation and fixed G0 diagnostics.

The worker validates hash-pinned original CAD mappings and exposes a deliberately
narrow diagnostic generate operation for the four immutable ARC/SPLINE/bulge/hole
fixtures with style A, seed 43 and frozen per-fixture preflight counts. It does
not claim production readiness or modify the archived G0 generator.
"""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import sys
from uuid import UUID, uuid5

import rfc8785
from jsonschema import Draft202012Validator, FormatChecker
from shapely.geometry import LineString, Polygon

from fabrication_binding import make_request_envelope, make_result_envelope
from g0_bridge import audit_topology, build_diagnostic_request, build_g1_boundary_with_native_chords, load_case
from native_curve_audit import audit_case
from source_cad_ingestion import SourceCadIngestionError, verify_source_boundary_payload


ROOT = Path(__file__).resolve().parents[2]
G0 = ROOT / "development" / "records" / "G0-LIVE-REGION"
G1 = ROOT / "architecture" / "G1"
SCHEMAS = G1 / "schemas"
CANDIDATE_POLICY_PATH = ROOT / "research" / "g2_chatgpt" / "precision-candidate-evidence.json"
NAMESPACE = UUID("fb7a5e3a-0c9c-4c14-a85a-8b7d70c6a02a")
SUPPORTED_OPERATIONS = ("capabilities", "validate_boundary", "generate")
PARAMETER_COVERAGE_EPS = 1e-8


class NativeBoundaryRuntimeError(RuntimeError):
    def __init__(self, code: str, message: str, details: dict | None = None):
        super().__init__(message)
        self.code = code
        self.details = details or {}


def _read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _schema(path: str) -> dict:
    return _read_json(SCHEMAS / path)


def _validate(schema: dict, value: dict, label: str) -> None:
    errors = sorted(
        Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(value),
        key=lambda error: (list(map(str, error.absolute_path)), error.message),
    )
    if errors:
        details = []
        for error in errors[:8]:
            pointer = "/".join(map(str, error.absolute_path)) or "$"
            details.append(f"{pointer}: {error.message}")
        raise ValueError(f"{label} schema invalid: " + "; ".join(details))


def _operation_schema(operation: str, direction: str) -> dict:
    definitions = _schema("operation-payloads.schema.json")["$defs"]
    key = operation + ("Request" if direction == "request" else "Result")
    definition = definitions.get(key)
    if definition is None:
        raise ValueError(f"Missing frozen G1 operation schema: {key}")
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$defs": definitions,
        **definition,
    }


def _issue(code: str, severity: str, message: str, *, rule_version: str | None = None) -> dict:
    return {
        "code": code,
        "severity": severity,
        "message": message,
        "affected_entity_ids": [],
        "rule_version": rule_version,
        "evidence_ref": "NSS-G2-NATIVE-BOUNDARY-RUNTIME",
        "remediation_hint": (
            "Obtain formal production precision approval and run the same check "
            "against a production CAD input before release."
        ) if severity == "warning" else None,
    }


def _candidate_tolerance_policy() -> dict:
    evidence = _read_json(CANDIDATE_POLICY_PATH)
    fields = evidence["fields"]
    values = {name: float(item["candidate"]) for name, item in fields.items()}
    policy = {
        "policy_id": evidence["policy_id"],
        "version": evidence["version"],
        "status": "candidate",
        "values": values,
    }
    return policy


def build_native_case_request(name: str) -> tuple[dict, dict]:
    """Build one request from a real archived CAD source and its G0 result."""
    if name not in ("arc", "spline", "bulge", "hole"):
        raise ValueError(f"Unsupported fixed native CAD case: {name}")

    geometry, report = load_case(
        G0 / f"solved/{name}/geometry.json",
        G0 / f"solved/{name}/report.json",
    )
    if report.get("local_pass") is not True:
        raise ValueError(f"{name}: archived G0 source case is not locally accepted")
    if report.get("diagnostic_only") is not True or report.get("production_released") is not False:
        raise ValueError(f"{name}: archived G0 source case release boundary changed")

    topology = audit_topology(geometry, report)
    native = audit_case(name, include_chord_mappings=True)
    if native["input_sha256"] != geometry.get("input_sha256"):
        raise ValueError(f"{name}: original CAD source hash does not bind to G0 geometry")

    boundary = build_g1_boundary_with_native_chords(geometry, report, native["edge_chord_mappings"])
    candidate = _candidate_tolerance_policy()
    source_sha = geometry["input_sha256"]
    payload = {
        "schema_version": "1.0",
        "project_id": str(uuid5(NAMESPACE, "project|" + source_sha)),
        "boundary_revision": 1,
        "source_asset_sha256": source_sha,
        "source_units": "mm",
        "regions": boundary["regions"],
        "tolerance_policy": candidate,
        "source_to_project_transform": boundary["source_to_project_transform"],
        "source_entities": boundary["source_entities"],
        "source_spans": boundary["source_spans"],
    }
    _validate(_operation_schema("validate_boundary", "request"), payload, f"{name} validate_boundary request")
    request_id = str(uuid5(NAMESPACE, "validate-boundary|" + name + "|" + source_sha))
    request = make_request_envelope("validate_boundary", payload, request_id)
    _validate(_schema("engine-request-envelope.schema.json"), request, f"{name} request envelope")
    evidence = {
        "case": name,
        "source_sha256": source_sha,
        "topology": topology,
        "native_curve_audit": native,
        "source_mapping_count": len(boundary["regions"][0]["source_segment_mappings"]),
        "source_span_count": len(boundary["source_spans"]),
        "hole_count": len(boundary["regions"][0]["holes"]),
        "requested_seed": int(geometry["seed"]),
        "style_id": str(geometry["style"]),
        "production_released": False,
        "g1_boundary": boundary,
    }
    return request, evidence


def build_native_generation_request(name: str) -> tuple[dict, dict, dict]:
    """Build a strict G1 generate request from the same original native CAD evidence.

    This validates the frozen G1 generation-request contract only. It does not
    invoke the G0 generator or claim that a production generate worker exists.
    """
    boundary_request, evidence = build_native_case_request(name)
    geometry, _ = load_case(
        G0 / f"solved/{name}/geometry.json",
        G0 / f"solved/{name}/report.json",
    )
    payload = build_diagnostic_request(
        evidence["g1_boundary"],
        geometry,
        _read_json(G1 / "examples" / "generation-request.valid.json"),
        _schema("generation-request.schema.json"),
    )
    _validate(_schema("generation-request.schema.json"), payload, f"{name} G1 generation payload")
    request_id = str(uuid5(NAMESPACE, "generate|" + name + "|" + evidence["source_sha256"]))
    envelope = make_request_envelope("generate", payload, request_id)
    _validate(_schema("engine-request-envelope.schema.json"), envelope, f"{name} G1 generate request envelope")
    evidence["generation_request_id"] = request_id
    evidence["generation_request_sha256"] = envelope["request_sha256"]
    evidence["generation_profile_id"] = payload["style"]["profile_id"]
    evidence["generation_source_image_sha256"] = payload["style"]["source_image_sha256"]
    evidence["generation_request_schema_valid"] = True
    return boundary_request, envelope, evidence


def _frozen_native_fixture_hashes() -> set[str]:
    members = _read_json(G0 / "curve-members.json")
    return {
        str(digest).lower()
        for key, digest in members.items()
        if key.startswith("curve-inputs/") and key.endswith(".dxf")
    }


def _verify_managed_source_payload(payload: dict, asset_resolver) -> dict:
    if asset_resolver is None:
        raise SourceCadIngestionError(
            "SOURCE_ASSET_RESOLVER_REQUIRED",
            "generic source CAD validation requires the configured managed source_cad asset resolver",
        )
    resolve_bytes = getattr(asset_resolver, "resolve_bytes_by_sha256", None)
    if not callable(resolve_bytes):
        raise SourceCadIngestionError(
            "SOURCE_ASSET_RESOLVER_INVALID",
            "managed asset resolver must expose resolve_bytes_by_sha256(sha256, expected_asset_kind='source_cad')",
        )
    source_bytes = resolve_bytes(
        str(payload["source_asset_sha256"]),
        expected_asset_kind="source_cad",
    )
    return verify_source_boundary_payload(source_bytes, payload)


def _verify_native_source_payload(payload: dict) -> dict:
    """Reopen a hash-pinned archived CAD source and independently rebuild mappings.

    The current resolver is deliberately limited to the four immutable G0-LIVE-REGION
    diagnostic fixtures. It is not a general project asset store. Unknown source
    hashes are rejected rather than trusting client-supplied mapping/chord values.
    """
    members = _read_json(G0 / "curve-members.json")
    source_hash_to_case = {
        digest.lower(): key.rsplit("/", 1)[-1].removesuffix(".dxf")
        for key, digest in members.items()
        if key.startswith("curve-inputs/") and key.endswith(".dxf")
    }
    source_sha = str(payload["source_asset_sha256"]).lower()
    case = source_hash_to_case.get(source_sha)
    if case not in ("arc", "spline", "bulge", "hole"):
        raise ValueError("source_asset_sha256 is not registered in the immutable native CAD fixture catalogue")

    geometry, report = load_case(
        G0 / f"solved/{case}/geometry.json",
        G0 / f"solved/{case}/report.json",
    )
    native = audit_case(case, include_chord_mappings=True)
    if native["input_sha256"].lower() != source_sha or geometry.get("input_sha256", "").lower() != source_sha:
        raise ValueError("reopened native CAD source SHA-256 does not match the registered request")
    expected = build_g1_boundary_with_native_chords(
        geometry, report, native["edge_chord_mappings"]
    )
    fields = (
        "source_asset_sha256",
        "source_units",
        "source_to_project_transform",
        "source_entities",
        "source_spans",
        "regions",
    )
    for field in fields:
        if rfc8785.dumps(payload[field]) != rfc8785.dumps(expected[field]):
            raise ValueError(f"independent native CAD re-evaluation mismatch: {field}")
    return {
        "case": case,
        "source_sha256": source_sha,
        "native_source_reopened": True,
        "native_parameter_intervals_recomputed": True,
        "chord_error_recomputed": True,
        "source_mapping_count": sum(len(r["source_segment_mappings"]) for r in expected["regions"]),
        "production_released": False,
    }


def _finite_ring(points: list) -> list[tuple[float, float]]:
    ring = []
    for point in points:
        if not isinstance(point, (list, tuple)) or len(point) != 2:
            raise ValueError("ring coordinate must be an XY pair")
        xy = (float(point[0]), float(point[1]))
        if not all(math.isfinite(value) for value in xy):
            raise ValueError("ring contains a non-finite coordinate")
        ring.append(xy)
    if len(ring) < 3 or len(set(ring)) < 3:
        raise ValueError("ring requires at least three distinct finite points")
    if ring[0] == ring[-1]:
        raise ValueError("G1 normalized rings must not repeat the closing coordinate")
    return ring


def _mapping_is_complete(payload: dict, region: dict) -> tuple[bool, int, str | None]:
    entities = {item["handle"]: item for item in payload["source_entities"]}
    spans = {int(item["span_index"]): item for item in payload["source_spans"]}
    if len(entities) != len(payload["source_entities"]):
        return False, 0, "duplicate source entity handles"
    if len(spans) != len(payload["source_spans"]):
        return False, 0, "duplicate source span indices"

    rings = [("outer", 0, region["outer_ring"])]
    rings.extend(("hole", index, hole) for index, hole in enumerate(region["holes"]))
    expected_keys = {
        (role, ring_index, segment_index)
        for role, ring_index, points in rings
        for segment_index in range(len(points))
    }
    mappings = region["source_segment_mappings"]
    keys = [
        (item["ring_role"], int(item["ring_index"]), int(item["segment_index"]))
        for item in mappings
    ]
    mapping_ids = [item["id"] for item in mappings]
    if len(keys) != len(set(keys)) or set(keys) != expected_keys:
        return False, len(mappings), "ring/segment mapping keys do not exactly cover normalized ring segments"
    if len(mapping_ids) != len(set(mapping_ids)):
        return False, len(mappings), "duplicate source mapping IDs"

    coverage: dict[int, list[tuple[float, float]]] = defaultdict(list)
    for mapping in mappings:
        span_index = int(mapping["source_span_index"])
        span = spans.get(span_index)
        if span is None:
            return False, len(mappings), f"mapping references unknown source span {span_index}"
        if span["source_handle"] not in entities:
            return False, len(mappings), f"source span {span_index} references an unknown source entity"
        lo, hi = map(float, span["parameter_domain"])
        start = float(mapping["source_parameter_start"])
        end = float(mapping["source_parameter_end"])
        if not all(math.isfinite(v) for v in (lo, hi, start, end)) or hi <= lo:
            return False, len(mappings), f"source span {span_index} has an invalid parameter domain"
        if abs(end - start) <= PARAMETER_COVERAGE_EPS:
            return False, len(mappings), f"source span {span_index} has a zero-length mapped interval"
        direction = 1 if end > start else -1
        if int(mapping["source_direction"]) != direction:
            return False, len(mappings), f"source span {span_index} mapping direction mismatch"
        if min(start, end) < lo - PARAMETER_COVERAGE_EPS or max(start, end) > hi + PARAMETER_COVERAGE_EPS:
            return False, len(mappings), f"source span {span_index} mapped interval exceeds its parameter domain"
        coverage[span_index].append((min(start, end), max(start, end)))

    for span_index, span in spans.items():
        intervals = sorted(coverage.get(span_index, []))
        if not intervals:
            return False, len(mappings), f"source span {span_index} has no boundary mapping"
        cursor = float(span["parameter_domain"][0])
        for start, end in intervals:
            if abs(start - cursor) > PARAMETER_COVERAGE_EPS:
                return False, len(mappings), f"source span {span_index} has a parameter gap/overlap at {cursor:.12g}"
            cursor = end
        if abs(cursor - float(span["parameter_domain"][1])) > PARAMETER_COVERAGE_EPS:
            return False, len(mappings), f"source span {span_index} is not fully covered"
    return True, len(mappings), None

def validate_boundary_payload(payload: dict) -> dict:
    """Execute G1 boundary validation on normalized native-source geometry."""
    _validate(_operation_schema("validate_boundary", "request"), payload, "validate_boundary request")
    policy = payload["tolerance_policy"]
    policy_issue = _issue(
        "TOLERANCE_POLICY_CANDIDATE",
        "warning",
        "Boundary geometry was checked with a candidate tolerance policy; this result requires review and is not a production approval.",
        rule_version=policy["version"],
    )
    region_results = []
    any_invalid = False
    any_review = False

    for region in payload["regions"]:
        issues = []
        try:
            outer = _finite_ring(region["outer_ring"])
            holes = [_finite_ring(hole) for hole in region["holes"]]
            outer_line = LineString(outer + [outer[0]])
            hole_lines = [LineString(hole + [hole[0]]) for hole in holes]
            polygon = Polygon(outer, holes)
            closed = outer_line.is_ring and all(line.is_ring for line in hole_lines)
            self_intersection = not polygon.is_valid or not outer_line.is_simple or any(not line.is_simple for line in hole_lines)

            hole_polygons = [Polygon(hole) for hole in holes]
            holes_valid = all(
                hole.is_valid and polygon.exterior.is_simple and Polygon(outer).contains(hole)
                for hole in hole_polygons
            )
            for i, first in enumerate(hole_polygons):
                for second in hole_polygons[i + 1:]:
                    if first.intersects(second):
                        holes_valid = False

            mapping_complete, mapping_count, mapping_reason = _mapping_is_complete(payload, region)
            segment_keys = []
            for role, ring_index, points in [("outer", 0, outer), *[("hole", i, h) for i, h in enumerate(holes)]]:
                for index, start in enumerate(points):
                    end = points[(index + 1) % len(points)]
                    segment_keys.append(tuple(sorted((start, end))))
            duplicate_segments = len(segment_keys) != len(set(segment_keys))
            duplicate_or_overlap = duplicate_segments or not mapping_complete

            geometry_valid = closed and polygon.is_valid and polygon.area > 0 and not self_intersection and holes_valid
            if not geometry_valid:
                issues.append(_issue(
                    "INVALID_BOUNDARY_GEOMETRY", "error",
                    "Boundary ring closure, simplicity, positive area or hole containment check failed.",
                    rule_version="g2-native-boundary-1",
                ))
            if not mapping_complete:
                issues.append(_issue(
                    "SOURCE_MAPPING_INCOMPLETE", "warning",
                    "One or more normalized boundary segments or native parameter intervals are not completely mapped: " + str(mapping_reason),
                    rule_version="g2-native-boundary-1",
                ))
            if duplicate_or_overlap:
                duplicate_status = "detected"
                issues.append(_issue(
                    "DUPLICATE_OR_OVERLAPPING_BOUNDARY_SEGMENT", "error",
                    "Duplicate normalized boundary segments or duplicate/incomplete source mappings were detected.",
                    rule_version="g2-native-boundary-1",
                ))
            else:
                duplicate_status = "none"

            if not geometry_valid:
                validity = "invalid"
                any_invalid = True
            elif not mapping_complete:
                validity = "needs_review"
                any_review = True
            else:
                validity = "valid"

            region_results.append({
                "region_id": region["id"],
                "validity": validity,
                "closure": "closed" if closed else "open",
                "self_intersection": "detected" if self_intersection else "none",
                "duplicate_or_overlapping_entities": duplicate_status,
                "hole_containment": "valid" if holes_valid else "invalid",
                "exclusion_checks": [
                    {
                        "code": "SOURCE_MAPPING_COVERAGE",
                        "result": "PASS" if mapping_complete else "NOT VERIFIED",
                        "issues": [] if mapping_complete else issues,
                        "metrics": {
                            "mapping_count": mapping_count,
                            "source_span_count": len(payload["source_spans"]),
                            "mapping_issue": mapping_reason,
                        },
                    }
                ],
                "source_mapping": "complete" if mapping_complete else ("partial" if mapping_count else "missing"),
                "tiny_space_warnings": [],
                "issues": issues,
            })
        except (TypeError, ValueError) as exc:
            any_invalid = True
            region_results.append({
                "region_id": region.get("id", str(uuid5(NAMESPACE, "invalid-region"))),
                "validity": "invalid",
                "closure": "uncertain",
                "self_intersection": "not_verified",
                "duplicate_or_overlapping_entities": "not_verified",
                "hole_containment": "not_verified",
                "exclusion_checks": [],
                "source_mapping": "missing",
                "tiny_space_warnings": [],
                "issues": [_issue("BOUNDARY_VALIDATION_ERROR", "error", str(exc), rule_version="g2-native-boundary-1")],
            })

    if any_invalid:
        overall = "invalid"
    elif policy["status"] != "approved" or any_review:
        overall = "needs_review"
    else:
        overall = "valid"

    result = {
        "schema_version": "1.0",
        "project_id": payload["project_id"],
        "boundary_revision": payload["boundary_revision"],
        "source_asset_sha256": payload["source_asset_sha256"],
        "overall_validity": overall,
        "regions": region_results,
        "issues": [policy_issue] if policy["status"] != "approved" else [],
    }
    _validate(_operation_schema("validate_boundary", "result"), result, "validate_boundary result")
    return result


def _request_digest(request: dict) -> str:
    unsigned = {key: value for key, value in request.items() if key != "request_sha256"}
    return sha256(rfc8785.dumps(unsigned)).hexdigest()


def _error_terminal(request: dict, job_id: str, code: str, message: str, details: dict | None = None) -> dict:
    return {
        "protocol_version": request["protocol_version"],
        "request_id": request["request_id"],
        "status": "failed",
        "error": {
            "code": code,
            "severity": "error",
            "message": message,
            "details": details or {},
            "remediation_hint": "Use only the operations advertised by capabilities; no generator fallback is permitted.",
        },
        "request_sha256": request["request_sha256"],
        "operation": request["operation"],
        "job_id": job_id,
    }


def handle_transport_request(request: dict, *, asset_resolver=None) -> list[dict]:
    """Handle one G1 NDJSON request and return accepted/events/terminal messages.

    The optional resolver is the host-configured manifest-pinned managed asset
    store used only for non-fixture source_cad validation. Frozen G0 fixture
    hashes continue to use their immutable archived evidence path.
    """
    _validate(_schema("engine-request-envelope.schema.json"), request, "engine request envelope")
    digest = _request_digest(request)
    if request["request_sha256"].lower() != digest:
        raise ValueError("request_sha256 does not match the RFC 8785 canonical request")

    job_id = str(uuid5(NAMESPACE, request["request_id"] + "|" + digest))
    accepted = {
        "protocol_version": request["protocol_version"],
        "request_id": request["request_id"],
        "accepted": True,
        "job_id": job_id,
        "state": "queued",
        "request_sha256": digest,
        "operation": request["operation"],
    }
    _validate(_schema("engine-job-accepted.schema.json"), accepted, "job accepted")

    operation = request["operation"]
    is_generate = operation == "generate"
    started = {
        "protocol_version": request["protocol_version"],
        "request_id": request["request_id"],
        "job_id": job_id,
        "event": "job.started",
        "timestamp": datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z"),
        "stage": "g2-g0-g1-generation" if is_generate else "g2-native-boundary-validation",
        "fraction": 0.0,
        "message": (
            "Started the one-shot diagnostic G0 generation and G1 result conversion."
            if is_generate else
            "Started the local diagnostic G1 boundary operation."
        ),
        "operation": operation,
        "request_sha256": digest,
    }
    _validate(_schema("engine-job-event.schema.json"), started, "job started event")

    if operation not in SUPPORTED_OPERATIONS:
        terminal = _error_terminal(
            request, job_id, "OPERATION_NOT_SUPPORTED",
            f"The G2 diagnostic worker does not implement {operation}; no mock or G0 generator fallback is used.",
            {"supported_operations": list(SUPPORTED_OPERATIONS), "generator_invoked": False},
        )
        _validate(_schema("engine-error-envelope.schema.json"), terminal, "unsupported operation error")
        return [accepted, started, terminal]

    progress_events = []
    output_root = None
    try:
        if operation == "generate":
            # G1 v1.0 defines generation payloads in their dedicated frozen
            # schemas, not in operation-payloads.schema.json. Preserve a
            # specific transport error when the frozen production conditional
            # rejects a candidate/fixture-only tolerance before G0 preflight.
            try:
                _validate(_schema("generation-request.schema.json"), request["payload"], "generate request")
            except ValueError as exc:
                raise NativeBoundaryRuntimeError(
                    "GENERATION_REQUEST_SCHEMA_INVALID",
                    str(exc),
                    {
                        "validation_stage": "g1-generation-request-schema",
                        "generator_invoked": False,
                        "generator_invocation_count": 0,
                    },
                ) from exc
        else:
            _validate(_operation_schema(operation, "request"), request["payload"], f"{operation} request")
        if operation == "capabilities":
            build_sha = sha256(Path(__file__).read_bytes()).hexdigest()
            payload = {
                "schema_version": "1.0",
                "engine": {"name": "nss-g2-native-cad-diagnostic", "version": "0.2.0", "build_sha": build_sha},
                "supported_protocol_versions": ["1.0"],
                "supported_operations": list(SUPPORTED_OPERATIONS),
                "schema_versions": {"transport": "1.0", "validate_boundary": "1.0", "generate": "1.0"},
                "feature_flags": {
                    "native_source_mapping_validation": True,
                    "native_curve_re_evaluation_in_worker": True,
                    "native_source_resolver": True,
                    "diagnostic_g0_generation": True,
                    "generic_managed_source_diagnostic_generation": True,
                    "candidate_tolerance_policy_only": True,
                    "production_generation": False,
                    "g0_generator_invoked": False,
                },
                "limits": {
                    "generation": "fixed ARC/SPLINE/bulge/hole source hashes / style A / seed 43 / preflight counts 38/37/39/39 / request chords refined to <=0.005 mm / boundary-node movement <=0.01 mm / one diagnostic attempt per request only",
                    "managed_generation": "manifest-pinned source_cad only / one connected region with optional holes / millimetres / one frozen A-E profile / nonnegative seed / style-density and size-capacity piece count >=3 / selected rectangular usable net / optional maximum area, long and short dimensions, minimum effective width and maximum aspect ratio (neck width unsupported) / one invocation / no retries / production disabled",
                    "boundary_validation": "one simple normalized region with optional holes; supported native LINE/ARC/CIRCLE/ELLIPSE/SPLINE and 2D POLYLINE/LWPOLYLINE entities",
                    "native_source_resolver_scope": "immutable_g0_live_region_fixtures_plus_manifest_pinned_managed_source_cad_assets",
                },
            }
        elif operation == "validate_boundary":
            # Incomplete mappings remain needs_review; complete mappings must
            # be independently reproduced from the immutable original CAD.
            region = request["payload"]["regions"][0]
            complete, _, _ = _mapping_is_complete(request["payload"], region)
            native_evidence = None
            if complete:
                source_sha = str(request["payload"]["source_asset_sha256"]).lower()
                if source_sha in _frozen_native_fixture_hashes():
                    native_evidence = _verify_native_source_payload(request["payload"])
                else:
                    native_evidence = _verify_managed_source_payload(request["payload"], asset_resolver)
            payload = validate_boundary_payload(request["payload"])
            if native_evidence is not None:
                payload["issues"].append(_issue(
                    "NATIVE_SOURCE_REOPENED_AND_REVERIFIED",
                    "info",
                    (
                        "The worker reopened the hash-pinned native CAD source and independently reproduced source intervals, transform, mapping and chord-error evidence. "
                        + f"Entities={native_evidence.get('source_entity_count', 'fixture')}; spans={native_evidence.get('source_span_count', 'fixture')}; "
                        + f"mappings={native_evidence.get('source_mapping_count', 'fixture')}."
                    ),
                    rule_version="g2-native-source-runtime-2",
                ))
        else:
            from g0_generation_runtime import execute_g0_generation

            payload, evidence, output_root = execute_g0_generation(request, job_id, asset_resolver=asset_resolver)
            for stage, fraction, message in (
                ("g0-generator-complete", 0.82, "The single permitted G0 diagnostic invocation completed and passed its local gates."),
                ("g1-result-conversion-complete", 0.97, "The actual G0 geometry/report were converted and validated against the G1 generation-result contract."),
            ):
                progress = {
                    "protocol_version": request["protocol_version"],
                    "request_id": request["request_id"],
                    "job_id": job_id,
                    "event": "job.progress",
                    "timestamp": datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z"),
                    "stage": stage,
                    "fraction": fraction,
                    "message": message,
                    "diagnostics": {"generator_invocation_count": 1},
                    "operation": operation,
                    "request_sha256": digest,
                }
                _validate(_schema("engine-job-event.schema.json"), progress, f"{stage} event")
                progress_events.append(progress)

        if operation == "generate":
            _validate(_schema("generation-result.schema.json"), payload, "generate result")
        else:
            _validate(_operation_schema(operation, "result"), payload, f"{operation} result")
        terminal = make_result_envelope(request, payload)
        terminal["job_id"] = job_id
        _validate(_schema("engine-result-envelope.schema.json"), terminal, "engine result envelope")
    except Exception as exc:
        code = getattr(exc, "code", "G0_GENERATION_FAILED" if is_generate else "BOUNDARY_VALIDATION_FAILED")
        details = dict(getattr(exc, "details", {}) or {})
        details.setdefault("generator_invoked", False)
        if is_generate:
            details.setdefault("generator_invocation_count", 0)
            source_sha = str(request.get("payload", {}).get("boundary", {}).get("source_asset_sha256", "")).lower()
            generic_source = bool(source_sha) and source_sha not in _frozen_native_fixture_hashes()
            output_value = os.environ.get("NSS_G2_GENERIC_OUTPUT_DIR") if generic_source else os.environ.get("NSS_G2_GENERATION_OUTPUT_DIR")
            if output_value:
                output_root = Path(output_value).resolve()
                details.setdefault("output_directory", str(output_root))
                output_root.mkdir(parents=True, exist_ok=True)
                failure = {"code": code, "message": str(exc), "details": details}
                (output_root / "failure.json").write_text(
                    json.dumps(failure, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
                    encoding="utf-8",
                )
        terminal = _error_terminal(
            request, job_id, code,
            f"{operation} failed: {exc}",
            details,
        )
        _validate(_schema("engine-error-envelope.schema.json"), terminal, "engine error envelope")

    messages = [accepted, started, *progress_events, terminal]
    if output_root is not None and output_root.exists():
        (output_root / "job-messages.jsonl").write_text(
            "".join(json.dumps(message, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n" for message in messages),
            encoding="utf-8",
        )
        manifest_path = output_root / "run-manifest.json"
        if manifest_path.is_file():
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest["job_id"] = job_id
            manifest["transport_message_count"] = len(messages)
            manifest["transport_terminal_status"] = terminal["status"]
            manifest["transport_log_sha256"] = sha256((output_root / "job-messages.jsonl").read_bytes()).hexdigest()
            manifest_path.write_text(
                json.dumps(manifest, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
                encoding="utf-8",
            )
    return messages


def _configured_asset_resolver():
    root = os.environ.get("NSS_ASSET_ROOT")
    manifest_sha = os.environ.get("NSS_ASSET_MANIFEST_SHA256")
    if not root and not manifest_sha:
        return None
    if not root or not manifest_sha:
        raise RuntimeError("NSS_ASSET_ROOT and NSS_ASSET_MANIFEST_SHA256 must be configured together")
    from vendor_asset_resolver import NSSAssetResolver
    return NSSAssetResolver(root, expected_manifest_sha256=manifest_sha)


def serve() -> None:
    """Serve newline-delimited G1 request envelopes on stdin/stdout.

    The protocol is UTF-8. The console code page of a Chinese Windows
    installation is GBK, not UTF-8, so both directions are read and written
    as explicit UTF-8 bytes instead of the locale encoding. Reading the
    request with the code page produced a worker that could not read its own
    input at all.
    """
    asset_resolver = _configured_asset_resolver()
    stdin = getattr(sys.stdin, "buffer", sys.stdin)
    stdout = getattr(sys.stdout, "buffer", sys.stdout)

    def emit(payload: dict, stream=None) -> None:
        target = stream if stream is not None else stdout
        data = (json.dumps(payload, separators=(",", ":"), ensure_ascii=False,
                           allow_nan=False) + "\n").encode("utf-8")
        target.write(data)
        target.flush()

    for raw in stdin:
        if isinstance(raw, bytes):
            line = raw.decode("utf-8", errors="replace")
        else:
            line = raw
        if not line.strip():
            continue
        try:
            request = json.loads(line)
            messages = handle_transport_request(request, asset_resolver=asset_resolver)
            for message in messages:
                emit(message)
        except Exception as exc:
            emit({"worker_error": str(exc)},
                 getattr(sys.stderr, "buffer", sys.stderr))


if __name__ == "__main__":
    serve()

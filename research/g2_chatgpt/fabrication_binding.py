"""G2-05 fabrication input/result binding and fail-closed completeness checks.

This is a diagnostic contract adapter, not a cutting/nesting engine. It does
not certify any supplier, material, geometry, or production machining result.
"""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
from math import isfinite
import re
from typing import Any

import rfc8785
from jsonschema import Draft202012Validator, FormatChecker


ROOT = Path(__file__).resolve().parents[2]
G1 = ROOT / "architecture" / "G1" / "schemas"
REQUEST_ENVELOPE_SCHEMA = json.loads((G1 / "engine-request-envelope.schema.json").read_text())
RESULT_ENVELOPE_SCHEMA = json.loads((G1 / "engine-result-envelope.schema.json").read_text())
GENERATION_REQUEST_SCHEMA = json.loads((G1 / "generation-request.schema.json").read_text())
GENERATION_RESULT_SCHEMA = json.loads((G1 / "generation-result.schema.json").read_text())
OPERATION_SCHEMA = json.loads((G1 / "operation-payloads.schema.json").read_text())

CORE_STONE_LIMITS = (
    "maximum_area_mm2",
    "maximum_length_mm",
    "maximum_width_mm",
    "minimum_effective_width_mm",
)
HEX64 = re.compile(r"^[a-fA-F0-9]{64}$")


class FabricationBindingError(ValueError):
    """A request/result pair is invalid, inconsistent, or unsafe to promote."""


def _validate(schema: dict, value: dict, label: str) -> None:
    errors = sorted(
        Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(value),
        key=lambda error: (list(map(str, error.absolute_path)), error.message),
    )
    if errors:
        details = []
        for error in errors[:8]:
            path = "/".join(map(str, error.absolute_path)) or "$"
            details.append(f"{path}: {error.message}")
        raise FabricationBindingError(f"{label} schema invalid: " + "; ".join(details))


def jcs_sha256(value: dict) -> str:
    """RFC 8785 digest; Python sorted-json is deliberately not substituted."""
    try:
        canonical = rfc8785.dumps(value)
    except Exception as exc:
        raise FabricationBindingError(f"RFC 8785 canonicalization failed: {exc}") from exc
    return sha256(canonical).hexdigest()


def make_request_envelope(operation: str, payload: dict, request_id: str) -> dict:
    """Test/helper constructor matching G1's request digest definition."""
    envelope = {
        "protocol_version": "1.0",
        "request_id": request_id,
        "operation": operation,
        "payload": payload,
    }
    envelope["request_sha256"] = jcs_sha256(envelope)
    return envelope


def make_result_envelope(request: dict, payload: dict, *, status: str = "completed") -> dict:
    """Test/helper constructor; production engines own their actual responses."""
    return {
        "protocol_version": request["protocol_version"],
        "request_id": request["request_id"],
        "operation": request["operation"],
        "status": status,
        "payload": payload,
        "request_sha256": request["request_sha256"],
    }


def verify_envelope_pair(request: dict, result: dict, *, registered_request_sha256: str | None = None) -> dict:
    _validate(REQUEST_ENVELOPE_SCHEMA, request, "request envelope")
    _validate(RESULT_ENVELOPE_SCHEMA, result, "result envelope")
    if result["status"] != "completed":
        raise FabricationBindingError("Only a completed result can be bound")
    if request["request_id"] != result["request_id"]:
        raise FabricationBindingError("request_id mismatch")
    if request["operation"] != result["operation"]:
        raise FabricationBindingError("operation mismatch")
    if request["request_sha256"].lower() != result["request_sha256"].lower():
        raise FabricationBindingError("request_sha256 echo mismatch")
    unsigned = {key: value for key, value in request.items() if key != "request_sha256"}
    recomputed = jcs_sha256(unsigned)
    if request["request_sha256"].lower() != recomputed:
        raise FabricationBindingError("request_sha256 does not match RFC 8785 request bytes")
    if registered_request_sha256 is not None and recomputed != registered_request_sha256.lower():
        raise FabricationBindingError("request does not match the immutable registered request hash")
    return {
        "request_id": request["request_id"],
        "operation": request["operation"],
        "request_sha256": recomputed,
        "result_payload_sha256": jcs_sha256(result["payload"]),
    }


def _validate_operation_payload(operation: str, direction: str, payload: dict) -> None:
    suffix = "Request" if direction == "request" else "Result"
    key = operation + suffix
    definition = OPERATION_SCHEMA["$defs"].get(key)
    if definition is None:
        raise FabricationBindingError(f"No G1 {direction} payload schema for {operation}")
    # Keep the selector schema's shared $defs at the root so nested #/$defs
    # references (geometryRef, tolerancePolicy, issue, stockSpec, ...) resolve.
    schema = {
        "$schema": OPERATION_SCHEMA["$schema"],
        "$defs": OPERATION_SCHEMA["$defs"],
        **definition,
    }
    _validate(schema, payload, f"{operation} {direction} payload")


def _same_geometry(request_payload: dict, result_payload: dict) -> None:
    if request_payload.get("geometry") != result_payload.get("geometry"):
        raise FabricationBindingError("geometry reference/revision/hash mismatch")


def _unique_stock_map(stock_specs: list[dict], label: str) -> dict[str, dict]:
    result = {}
    for stock in stock_specs:
        stock_id = stock.get("stock_id")
        if not isinstance(stock_id, str) or not stock_id:
            raise FabricationBindingError(f"{label}: empty stock_id")
        if stock_id in result:
            raise FabricationBindingError(f"{label}: duplicate stock_id {stock_id}")
        result[stock_id] = stock
    return result


BOUND_STOCK_FIELDS = (
    "length_mm", "width_mm", "height_mm", "usable_length_mm", "usable_width_mm",
    "usable_height_mm", "quantity_available", "kerf_mm", "allowance_mm",
    "finished_thickness_mm", "process", "cutting_directions", "allow_rotation", "allow_mirror",
)


def _assert_stock_specs_match(
    operation_stock_specs: list[dict],
    fabrication_stock_specs: list[dict],
    label: str,
) -> None:
    operation = _unique_stock_map(operation_stock_specs, f"{label}.operation_stock_specs")
    fabrication = _unique_stock_map(fabrication_stock_specs, f"{label}.fabrication_stock_specs")
    if set(operation) != set(fabrication):
        raise FabricationBindingError(f"{label}: stock IDs differ from the generation fabrication specification")
    for stock_id, stock in operation.items():
        for field in BOUND_STOCK_FIELDS:
            if stock.get(field) != fabrication[stock_id].get(field):
                raise FabricationBindingError(f"{label}/{stock_id}: stock field changed after generation binding: {field}")
        if stock.get("usable_outline") is not None:
            raise FabricationBindingError(
                f"{label}/{stock_id}: usable_outline is not expressible in G1 generation stockSpec v1.0"
            )


def _vendor_evidence_valid(
    stock: dict,
    evidence: dict | None,
    document_bytes: bytes | bytearray | None,
) -> bool:
    """Validate supplier evidence metadata against the exact resolved document bytes.

    A URI and syntactically valid SHA-256 string are not proof that a document
    exists. The caller must resolve the asset through its trusted file store and
    pass the original bytes; this function independently verifies the digest.
    """
    if not isinstance(evidence, dict) or not isinstance(document_bytes, (bytes, bytearray)) or not document_bytes:
        return False
    vendor = stock.get("vendor")
    specification_code = stock.get("specification_code")
    declared_sha = str(evidence.get("source_document_sha256", "")).lower()
    actual_sha = sha256(bytes(document_bytes)).hexdigest()
    return bool(
        isinstance(vendor, str) and vendor.strip()
        and isinstance(specification_code, str) and specification_code.strip()
        and evidence.get("verification_status") == "verified"
        and HEX64.fullmatch(declared_sha)
        and actual_sha == declared_sha
        and str(evidence.get("evidence_uri", "")).startswith("nss-asset://")
        and evidence.get("vendor") == vendor
        and evidence.get("specification_code") == specification_code
        and isinstance(evidence.get("verified_by"), str)
        and bool(evidence["verified_by"].strip())
        and isinstance(evidence.get("verified_at"), str)
        and bool(evidence["verified_at"].strip())
    )


def _stock_completeness(
    stock: dict,
    evidence: dict | None,
    document_bytes: bytes | bytearray | None,
    vendor_resolution_error: str | None = None,
) -> dict:
    missing: list[str] = []
    failures: list[str] = []
    gross = {
        key: stock.get(key)
        for key in ("length_mm", "width_mm", "height_mm")
    }
    for key, value in gross.items():
        if not isinstance(value, (int, float)) or not isfinite(value) or value <= 0:
            failures.append(f"{key}_invalid")

    kerf = stock.get("kerf_mm")
    allowance = stock.get("allowance_mm")
    if kerf is None:
        missing.append("kerf_mm")
    elif not isinstance(kerf, (int, float)) or not isfinite(kerf) or kerf < 0:
        failures.append("kerf_mm_invalid")
    if allowance is None:
        missing.append("allowance_mm")
    elif not isinstance(allowance, (int, float)) or not isfinite(allowance) or allowance < 0:
        failures.append("allowance_mm_invalid")

    usable_length = stock.get("usable_length_mm")
    usable_width = stock.get("usable_width_mm")
    usable_height = stock.get("usable_height_mm")
    usable_source = "vendor_explicit"
    usable_2d = None

    if usable_length is not None and usable_width is not None:
        if (
            not isinstance(usable_length, (int, float)) or not isfinite(usable_length)
            or not isinstance(usable_width, (int, float)) or not isfinite(usable_width)
            or usable_length <= 0 or usable_width <= 0
        ):
            failures.append("usable_dimensions_nonpositive_or_nonfinite")
        else:
            usable_2d = [float(usable_length), float(usable_width)]
            if usable_length > gross["length_mm"] or usable_width > gross["width_mm"]:
                failures.append("usable_dimensions_exceed_gross_stock")
    elif usable_length is None and usable_width is None:
        # Historical 0.8.6 Stock.usable() used per-side (kerf + trim):
        # gross - 2 * (kerf + trim). Keep this only as a labelled candidate;
        # G1 does not define the side semantics or vendor confirmation.
        if kerf is not None and allowance is not None:
            derived = [
                float(gross["length_mm"]) - 2.0 * (float(kerf) + float(allowance)),
                float(gross["width_mm"]) - 2.0 * (float(kerf) + float(allowance)),
            ]
            usable_2d = derived
            usable_source = "legacy_per_side_formula_candidate"
            missing.append("vendor_confirmed_usable_dimensions")
            if min(derived) <= 0:
                failures.append("derived_usable_dimensions_nonpositive")
        else:
            usable_source = "unavailable"
            missing.append("usable_length_mm_and_usable_width_mm")
    else:
        usable_source = "partial"
        missing.append("usable_length_mm_and_usable_width_mm_pair")

    if usable_height is None:
        missing.append("usable_height_mm")
    elif (
        not isinstance(usable_height, (int, float)) or not isfinite(usable_height)
        or usable_height <= 0 or usable_height > gross["height_mm"]
    ):
        failures.append("usable_height_invalid_or_exceeds_gross")
    finished = stock.get("finished_thickness_mm")
    if finished is None:
        missing.append("finished_thickness_mm")
    elif not isinstance(finished, (int, float)) or not isfinite(finished) or finished <= 0:
        failures.append("finished_thickness_invalid")
    elif usable_height is not None and finished > usable_height:
        failures.append("finished_thickness_exceeds_usable_height")

    if stock.get("quantity_available") is None:
        missing.append("quantity_available")
    elif not isinstance(stock["quantity_available"], int) or stock["quantity_available"] < 0:
        failures.append("quantity_available_invalid")
    elif stock["quantity_available"] == 0:
        failures.append("no_stock_available")

    if not isinstance(stock.get("process"), str) or not stock["process"].strip():
        missing.append("process")
    if not stock.get("cutting_directions"):
        missing.append("cutting_directions")
    if "allow_rotation" not in stock:
        missing.append("allow_rotation")
    if "allow_mirror" not in stock:
        missing.append("allow_mirror")
    if not isinstance(stock.get("vendor"), str) or not stock["vendor"].strip():
        missing.append("vendor")
    if not isinstance(stock.get("specification_code"), str) or not stock["specification_code"].strip():
        missing.append("specification_code")

    actual_document_sha256 = (
        sha256(bytes(document_bytes)).hexdigest()
        if isinstance(document_bytes, (bytes, bytearray)) and document_bytes
        else None
    )
    if actual_document_sha256 is None:
        missing.append("vendor_source_document_bytes")
    elif not isinstance(evidence, dict) or str(evidence.get("source_document_sha256", "")).lower() != actual_document_sha256:
        missing.append("vendor_source_document_hash_mismatch")
    if vendor_resolution_error:
        missing.append("vendor_source_asset_resolution_failed")

    vendor_verified = _vendor_evidence_valid(stock, evidence, document_bytes)
    if not vendor_verified:
        missing.append("vendor_source_evidence")

    status = "FAIL" if failures else ("NOT VERIFIED" if missing else "PASS")
    vendor_status = "PASS" if vendor_verified else "NOT VERIFIED"
    return {
        "stock_id": stock["stock_id"],
        "status": status,
        "vendor_data_status": vendor_status,
        "missing_fields": sorted(set(missing)),
        "failures": sorted(set(failures)),
        "gross_dimensions_mm": gross,
        "usable_dimensions_2d_mm": usable_2d,
        "usable_dimensions_source": usable_source,
        "usable_height_mm": usable_height,
        "kerf_mm": kerf,
        "allowance_mm": allowance,
        "finished_thickness_mm": finished,
        "quantity_available": stock.get("quantity_available"),
        "stock_spec_sha256": jcs_sha256(stock),
        "vendor_source_document_sha256": actual_document_sha256,
        "vendor_asset_resolution_error": vendor_resolution_error,
    }


def assess_fabrication_request(
    fabrication: dict,
    *,
    vendor_evidence_by_stock: dict[str, dict] | None = None,
    vendor_document_bytes_by_stock: dict[str, bytes | bytearray] | None = None,
    vendor_asset_resolver: Any | None = None,
) -> dict:
    """Assess whether stock and stone constraints are explicit and traceable.

    Supplier metadata alone cannot PASS: the exact resolved source-document
    bytes must be supplied and must match source_document_sha256. PASS here
    means input completeness only, not supplier authenticity or cut feasibility.
    """
    if not isinstance(fabrication, dict):
        raise FabricationBindingError("fabrication object is required")
    revision = fabrication.get("spec_revision")
    if not isinstance(revision, int) or revision < 0:
        raise FabricationBindingError("fabrication.spec_revision must be nonnegative")
    stocks = fabrication.get("stock_specs")
    if not isinstance(stocks, list) or not stocks:
        return {
            "fabrication_spec_revision": revision,
            "input_completeness_status": "NOT VERIFIED",
            "vendor_data_status": "NOT VERIFIED",
            "stock_assessments": [],
            "stone_limits_status": "NOT VERIFIED",
            "missing_fields": ["stock_specs"],
            "fabrication_sha256": jcs_sha256(fabrication),
        }
    stock_map = _unique_stock_map(stocks, "fabrication.stock_specs")
    evidence = vendor_evidence_by_stock or {}
    document_bytes = dict(vendor_document_bytes_by_stock or {})
    resolution_errors: dict[str, str] = {}
    if vendor_asset_resolver is not None:
        if vendor_document_bytes_by_stock:
            raise FabricationBindingError(
                "Provide either vendor_asset_resolver or vendor_document_bytes_by_stock, not both"
            )
        resolve_bytes = getattr(vendor_asset_resolver, "resolve_bytes", None)
        if not callable(resolve_bytes):
            raise FabricationBindingError("vendor_asset_resolver must expose resolve_bytes(uri, expected_sha256, expected_asset_kind)")
        for stock_id in sorted(stock_map):
            item = evidence.get(stock_id)
            if not isinstance(item, dict):
                continue
            try:
                resolved = resolve_bytes(
                    item.get("evidence_uri"),
                    expected_sha256=item.get("source_document_sha256"),
                    expected_asset_kind="supplier_stock_specification",
                )
                if not isinstance(resolved, (bytes, bytearray)) or not resolved:
                    raise FabricationBindingError("asset resolver returned no original document bytes")
                document_bytes[stock_id] = resolved
            except (OSError, ValueError) as exc:
                resolution_errors[stock_id] = str(getattr(exc, "code", "ASSET_RESOLUTION_FAILED"))

    stock_assessments = [
        _stock_completeness(
            stock_map[stock_id],
            evidence.get(stock_id),
            document_bytes.get(stock_id),
            resolution_errors.get(stock_id),
        )
        for stock_id in sorted(stock_map)
    ]

    limits = fabrication.get("stone_limits") or {}
    missing_limits = []
    limit_failures = []
    for key in CORE_STONE_LIMITS:
        value = limits.get(key)
        if value is None:
            missing_limits.append(key)
        elif not isinstance(value, (int, float)) or not isfinite(value) or value <= 0:
            limit_failures.append(key)
    stone_limits_status = (
        "FAIL" if limit_failures else ("PASS" if not missing_limits else "NOT VERIFIED")
    )
    failures = [
        f"{row['stock_id']}:{item}"
        for row in stock_assessments for item in row["failures"]
    ] + [f"stone_limits:{key}" for key in limit_failures]
    missing = [
        f"{row['stock_id']}:{item}"
        for row in stock_assessments for item in row["missing_fields"]
    ] + missing_limits
    if not isinstance(fabrication.get("process_policy_version"), str) or not fabrication["process_policy_version"].strip():
        missing.append("process_policy_version")
    vendor_status = (
        "PASS" if all(row["vendor_data_status"] == "PASS" for row in stock_assessments)
        else "NOT VERIFIED"
    )
    if failures:
        overall = "FAIL"
    elif missing:
        overall = "NOT VERIFIED"
    else:
        overall = "PASS"

    return {
        "fabrication_spec_revision": revision,
        "input_completeness_status": overall,
        "vendor_data_status": vendor_status,
        "stock_assessments": stock_assessments,
        "stone_limits": {key: limits.get(key) for key in (
            "maximum_area_mm2", "maximum_length_mm", "maximum_width_mm",
            "minimum_effective_width_mm", "minimum_neck_width_mm",
            "maximum_aspect_ratio",
        )},
        "stone_limits_status": stone_limits_status,
        "missing_fields": sorted(set(missing)),
        "failures": sorted(set(failures)),
        "fabrication_sha256": jcs_sha256(fabrication),
        "stone_limits_sha256": jcs_sha256(limits),
        "stock_specs_sha256": {
            stock_id: jcs_sha256(stock_map[stock_id]) for stock_id in sorted(stock_map)
        },
        "vendor_evidence_sha256": (
            jcs_sha256(evidence) if evidence else None
        ),
        "vendor_document_bytes_sha256": {
            stock_id: (
                sha256(bytes(document_bytes[stock_id])).hexdigest()
                if isinstance(document_bytes.get(stock_id), (bytes, bytearray)) and document_bytes[stock_id]
                else None
            )
            for stock_id in sorted(stock_map)
        },
    }


def validate_generation_fabrication_binding(
    request: dict,
    result: dict,
    *,
    vendor_evidence_by_stock: dict[str, dict] | None = None,
    vendor_document_bytes_by_stock: dict[str, bytes | bytearray] | None = None,
    registered_request_sha256: str | None = None,
) -> dict:
    envelope = verify_envelope_pair(
        request, result, registered_request_sha256=registered_request_sha256
    )
    if envelope["operation"] != "generate":
        raise FabricationBindingError("Expected generate request/result pair")
    _validate(GENERATION_REQUEST_SCHEMA, request["payload"], "generation request")
    _validate(GENERATION_RESULT_SCHEMA, result["payload"], "generation result")
    payload = request["payload"]
    output = result["payload"]
    binding = output["input_binding"]
    if binding.get("request_sha256", "").lower() != envelope["request_sha256"]:
        raise FabricationBindingError("generation result does not echo the registered request hash")

    expected = {
        "project_id": payload["project"]["id"],
        "project_revision": payload["project"]["revision"],
        "boundary_revision": payload["boundary"]["revision"],
        "boundary_source_asset_sha256": payload["boundary"]["source_asset_sha256"],
        "source_image_sha256": payload["style"]["source_image_sha256"],
        "style_profile_id": payload["style"]["profile_id"],
        "style_profile_version": payload["style"]["profile_version"],
        "seed": payload["parameters"]["seed"],
        "grade_control_mode": payload["parameters"]["grade_control_mode"],
        "tolerance_policy_id": payload["tolerance_policy"]["policy_id"],
        "tolerance_policy_version": payload["tolerance_policy"]["version"],
        "tolerance_policy_status": payload["tolerance_policy"]["status"],
        "tolerance_values": payload["tolerance_policy"]["values"],
    }
    for key, expected_value in expected.items():
        if binding.get(key) != expected_value:
            raise FabricationBindingError(f"generation input_binding mismatch: {key}")

    assessment = assess_fabrication_request(
        payload["fabrication"],
        vendor_evidence_by_stock=vendor_evidence_by_stock,
        vendor_document_bytes_by_stock=vendor_document_bytes_by_stock,
    )
    diagnostic_only = bool(payload["parameters"].get("diagnostic_only", False))
    approved_tolerance = payload["tolerance_policy"]["status"] == "approved"
    if output["qa"]["fabrication"]["result"] == "PASS":
        if assessment["input_completeness_status"] != "PASS":
            raise FabricationBindingError("fabrication QA PASS with incomplete/unknown stock inputs")
        if diagnostic_only or not approved_tolerance:
            raise FabricationBindingError("fabrication QA PASS is forbidden for diagnostic/candidate tolerance requests")
    return {
        **envelope,
        "fabrication_spec_revision": assessment["fabrication_spec_revision"],
        "fabrication_sha256": assessment["fabrication_sha256"],
        "stock_specs_sha256": assessment.get("stock_specs_sha256", {}),
        "stone_limits_sha256": assessment.get("stone_limits_sha256"),
        "input_completeness_status": assessment["input_completeness_status"],
        "vendor_data_status": assessment["vendor_data_status"],
        "vendor_document_bytes_sha256": assessment.get("vendor_document_bytes_sha256", {}),
        "stone_limits_status": assessment["stone_limits_status"],
        "production_fabrication_status": "NOT VERIFIED",
        "diagnostic_only": diagnostic_only,
        "assessment": assessment,
        "limitations": [
            "No G2-05 production engine evaluated a stone against these inputs.",
            "G1 generation result binds fabrication fields through the RFC 8785 request_sha256 echo; it does not separately echo stock_specs or stone_limits.",
            "G1 generation stockSpec has no usable_outline field; polygonal usable stock faces are only expressible on evaluate_piece_fit/nest_batch operation payloads.",
        ],
    }


def _operation_pair(
    request: dict,
    result: dict,
    operation: str,
    *,
    registered_request_sha256: str | None = None,
) -> tuple[dict, dict, dict]:
    envelope = verify_envelope_pair(
        request, result, registered_request_sha256=registered_request_sha256
    )
    if envelope["operation"] != operation:
        raise FabricationBindingError(f"Expected {operation} request/result pair")
    _validate_operation_payload(operation, "request", request["payload"])
    _validate_operation_payload(operation, "result", result["payload"])
    _same_geometry(request["payload"], result["payload"])
    return envelope, request["payload"], result["payload"]


def validate_piece_fit_binding(
    request: dict,
    result: dict,
    *,
    fabrication_stock_specs: list[dict] | None = None,
    registered_request_sha256: str | None = None,
) -> dict:
    envelope, req, out = _operation_pair(
        request, result, "evaluate_piece_fit",
        registered_request_sha256=registered_request_sha256,
    )
    if fabrication_stock_specs is not None:
        _assert_stock_specs_match(req["stock_specs"], fabrication_stock_specs, "piece_fit")
    if req["face_id"] != out["face_id"]:
        raise FabricationBindingError("piece-fit face_id mismatch")
    stocks = _unique_stock_map(req["stock_specs"], "evaluate_piece_fit.stock_specs")
    evaluations = {}
    for row in out["stock_evaluations"]:
        stock_id = row["stock_id"]
        if stock_id in evaluations:
            raise FabricationBindingError(f"duplicate stock evaluation {stock_id}")
        evaluations[stock_id] = row
    if set(evaluations) != set(stocks):
        raise FabricationBindingError("piece-fit result stock IDs do not exactly match request stock IDs")

    policy = req["cutting_policy"]
    incomplete = {}
    for stock_id, stock in stocks.items():
        missing = []
        for field in ("kerf_mm", "allowance_mm"):
            if stock.get(field) is None:
                missing.append(field)
            elif stock[field] != policy[field]:
                raise FabricationBindingError(f"{stock_id}: {field} conflicts with cutting_policy")
        for field in ("allow_rotation", "allow_mirror"):
            if field not in stock:
                missing.append(field)
            elif stock[field] != policy[field]:
                raise FabricationBindingError(f"{stock_id}: {field} conflicts with cutting_policy")
        has_rectangle = stock.get("usable_length_mm") is not None and stock.get("usable_width_mm") is not None
        has_outline = stock.get("usable_outline") is not None
        if not has_rectangle and not has_outline:
            missing.append("usable_stock_face")
        if policy.get("minimum_neck_width_mm") is not None:
            # G1 result schema has no separate measured neck-width field.
            missing.append("result_schema_has_no_minimum_neck_width_metric")
        evaluation = evaluations[stock_id]
        if policy.get("minimum_effective_width_mm") is not None:
            width = evaluation.get("effective_width_mm")
            if width is None:
                missing.append("effective_width_mm")
            elif width < policy["minimum_effective_width_mm"] and evaluation["status"] == "PASS":
                raise FabricationBindingError(f"{stock_id}: PASS contradicts minimum_effective_width_mm")
        if evaluation["status"] == "PASS":
            if missing:
                raise FabricationBindingError(f"{stock_id}: PASS with incomplete fit inputs/metrics: {missing}")
            if evaluation["fit_method"] != "actual_polygon_containment":
                raise FabricationBindingError(f"{stock_id}: PASS requires actual polygon containment")
            if evaluation.get("placement") is None:
                raise FabricationBindingError(f"{stock_id}: PASS requires a concrete placement")
        incomplete[stock_id] = sorted(set(missing))

    passing = [key for key, row in evaluations.items() if row["status"] == "PASS"]
    if out.get("best_fit_stock_id") is not None and out["best_fit_stock_id"] not in passing:
        raise FabricationBindingError("best_fit_stock_id does not reference a passing stock")
    if out["overall_status"] == "PASS" and not passing:
        raise FabricationBindingError("piece-fit overall PASS without a passing stock")
    if out["overall_status"] == "FAIL" and passing:
        raise FabricationBindingError("piece-fit overall FAIL despite a passing stock")
    return {
        **envelope,
        "face_id": req["face_id"],
        "stock_ids": sorted(stocks),
        "stock_input_gaps": incomplete,
        "piece_fit_status": out["overall_status"],
        "production_fabrication_status": "NOT VERIFIED",
    }


def validate_3d_cut_binding(
    request: dict,
    result: dict,
    *,
    stock_specs: list[dict] | None = None,
    registered_request_sha256: str | None = None,
) -> dict:
    envelope, req, out = _operation_pair(
        request, result, "evaluate_3d_cut",
        registered_request_sha256=registered_request_sha256,
    )
    if req["face_id"] != out["face_id"] or req["stock_id"] != out["stock_id"]:
        raise FabricationBindingError("3D-cut face_id/stock_id mismatch")
    if stock_specs is None:
        stock = None
        missing = ["generation_stock_spec_context"]
    else:
        stock = _unique_stock_map(stock_specs, "fabrication.stock_specs").get(req["stock_id"])
        if stock is None:
            raise FabricationBindingError("3D-cut stock_id is absent from the bound fabrication specification")
        missing = []
    material, process = req["material"], req["process"]
    if process["requested_cutting_direction"] not in process["allowed_cutting_directions"]:
        raise FabricationBindingError("requested cutting direction is not in allowed_cutting_directions")
    if material.get("machining_allowance_mm") is None:
        missing.append("machining_allowance_mm")
    if process.get("kerf_mm") is None:
        missing.append("process.kerf_mm")
    if not req["tolerance_policy"]["status"] == "approved":
        missing.append("approved_tolerance_policy")
    if stock is not None:
        if material["raw_height_mm"] != stock["height_mm"]:
            raise FabricationBindingError("raw_height_mm does not match stock height_mm")
        if stock.get("finished_thickness_mm") is None:
            missing.append("stock.finished_thickness_mm")
        elif material["finished_thickness_mm"] != stock["finished_thickness_mm"]:
            raise FabricationBindingError("finished_thickness_mm conflicts with stock specification")
        if stock.get("usable_height_mm") is None:
            missing.append("stock.usable_height_mm")
        elif material["finished_thickness_mm"] > stock["usable_height_mm"]:
            raise FabricationBindingError("finished thickness exceeds stock usable height")
        if stock.get("kerf_mm") is None:
            missing.append("stock.kerf_mm")
        elif process.get("kerf_mm") != stock["kerf_mm"]:
            raise FabricationBindingError("3D process kerf conflicts with stock kerf")
        if stock.get("process") and process["method"] != stock["process"]:
            raise FabricationBindingError("3D process method conflicts with stock process")
        directions = stock.get("cutting_directions") or []
        if not directions:
            missing.append("stock.cutting_directions")
        elif process["requested_cutting_direction"] not in directions:
            raise FabricationBindingError("requested direction is not permitted by stock specification")
    if out["feasibility"] == "PASS":
        if missing:
            raise FabricationBindingError(f"3D-cut PASS with unverified inputs: {sorted(set(missing))}")
        if not out["checks"] or any(check["result"] != "PASS" for check in out["checks"]):
            raise FabricationBindingError("3D-cut PASS requires every returned check to PASS")
    return {
        **envelope,
        "face_id": req["face_id"],
        "stock_id": req["stock_id"],
        "missing_inputs": sorted(set(missing)),
        "three_d_cut_status": out["feasibility"],
        "production_fabrication_status": "NOT VERIFIED",
        "allowance_semantics": "material.machining_allowance_mm is vertical/thickness allowance; stock allowance_mm remains a separate 2D per-side candidate and is not substituted.",
    }


def validate_nest_batch_binding(
    request: dict,
    result: dict,
    *,
    fabrication_stock_specs: list[dict] | None = None,
    registered_request_sha256: str | None = None,
) -> dict:
    envelope, req, out = _operation_pair(
        request, result, "nest_batch",
        registered_request_sha256=registered_request_sha256,
    )
    inventory = _unique_stock_map(req["stock_inventory"], "nest_batch.stock_inventory")
    if fabrication_stock_specs is not None:
        _assert_stock_specs_match(req["stock_inventory"], fabrication_stock_specs, "nest_batch")
    policy = req["nesting_policy"]
    usage = {}
    for row in out["inventory_usage"]:
        if row["stock_id"] in usage:
            raise FabricationBindingError(f"duplicate inventory usage {row['stock_id']}")
        usage[row["stock_id"]] = row
    if set(usage) != set(inventory):
        raise FabricationBindingError("nesting result inventory IDs do not exactly match request inventory")
    placements_by_stock: dict[str, int] = {key: 0 for key in inventory}
    placed_faces = []
    for placement in out["placements"]:
        if placement["stock_id"] not in inventory:
            raise FabricationBindingError("placement references unknown stock")
        placements_by_stock[placement["stock_id"]] += 1
        placed_faces.append(placement["face_id"])
    requested_faces = [piece["face_id"] for piece in req["pieces"]]
    if len(set(requested_faces)) != len(requested_faces):
        raise FabricationBindingError("duplicate face_id in nesting request")
    unplaced = out["unplaced_face_ids"]
    if len(set(placed_faces)) != len(placed_faces) or len(set(unplaced)) != len(unplaced):
        raise FabricationBindingError("duplicate placed/unplaced face IDs")
    if set(placed_faces) & set(unplaced) or set(placed_faces) | set(unplaced) != set(requested_faces):
        raise FabricationBindingError("nesting result does not partition requested pieces exactly once")
    missing = []
    for stock_id, stock in inventory.items():
        row = usage[stock_id]
        if row["quantity_used"] != placements_by_stock[stock_id]:
            raise FabricationBindingError(f"{stock_id}: quantity_used differs from placements")
        if row["quantity_available"] != stock.get("quantity_available"):
            raise FabricationBindingError(f"{stock_id}: quantity_available echo mismatch")
        available = stock.get("quantity_available")
        if available is None:
            missing.append(f"{stock_id}:quantity_available")
        elif row["quantity_used"] > available:
            raise FabricationBindingError(f"{stock_id}: nesting exceeds available stock quantity")
        if stock.get("kerf_mm") is None:
            missing.append(f"{stock_id}:kerf_mm")
        elif stock["kerf_mm"] != policy["kerf_mm"]:
            raise FabricationBindingError(f"{stock_id}: nesting kerf conflicts with stock specification")
        if stock.get("usable_length_mm") is None or stock.get("usable_width_mm") is None:
            if stock.get("usable_outline") is None:
                missing.append(f"{stock_id}:usable_stock_face")
        if "allow_rotation" not in stock or stock.get("allow_rotation") != policy["allow_rotation"]:
            missing.append(f"{stock_id}:allow_rotation_binding")
        if "allow_mirror" not in stock or stock.get("allow_mirror") != policy["allow_mirror"]:
            missing.append(f"{stock_id}:allow_mirror_binding")

    piece_area = sum(piece["area_mm2"] for piece in req["pieces"])
    summary = out["summary"]
    tol = max(1e-6, abs(piece_area) * 1e-9)
    if abs(summary["total_piece_area_mm2"] - piece_area) > tol:
        raise FabricationBindingError("nesting total_piece_area_mm2 does not match request pieces")
    expected_waste = summary["total_stock_area_mm2"] - summary["total_piece_area_mm2"]
    if abs(summary["waste_area_mm2"] - expected_waste) > max(1e-6, abs(expected_waste) * 1e-9):
        raise FabricationBindingError("nesting waste area summary is inconsistent")
    if summary["total_stock_area_mm2"] <= 0:
        raise FabricationBindingError("nesting total_stock_area_mm2 must be positive")
    expected_utilization = summary["total_piece_area_mm2"] / summary["total_stock_area_mm2"]
    if abs(summary["utilization_ratio"] - expected_utilization) > 1e-6:
        raise FabricationBindingError("nesting utilization_ratio is inconsistent")
    if out["status"] == "PASS" and (unplaced or missing):
        raise FabricationBindingError("nesting PASS with unplaced pieces or incomplete stock inputs")
    return {
        **envelope,
        "requested_piece_count": len(requested_faces),
        "placed_piece_count": len(placed_faces),
        "unplaced_face_ids": list(unplaced),
        "inventory_usage": usage,
        "missing_inputs": sorted(set(missing)),
        "nesting_status": out["status"],
        "production_fabrication_status": "NOT VERIFIED",
    }


def validate_fabrication_gate_binding(
    request: dict,
    result: dict,
    *,
    vendor_data_status: str = "NOT VERIFIED",
    expected_fabrication_spec_revision: int | None = None,
    registered_request_sha256: str | None = None,
) -> dict:
    envelope, req, out = _operation_pair(
        request, result, "validate_fabrication",
        registered_request_sha256=registered_request_sha256,
    )
    if req["fabrication_spec_revision"] != out["fabrication_spec_revision"]:
        raise FabricationBindingError("fabrication_spec_revision mismatch")
    if expected_fabrication_spec_revision is not None and req["fabrication_spec_revision"] != expected_fabrication_spec_revision:
        raise FabricationBindingError("validate_fabrication request is not bound to the registered generation spec revision")
    required = set(req["required_subchecks"])
    gate_map = {
        "piece_fit_2d": ("piece_fit_report_ids", "piece_fit_gate"),
        "thickness_and_3d_cut": ("three_d_cut_report_ids", "three_d_cut_gate"),
        "batch_nesting": ("nesting_report_ids", "batch_nesting_gate"),
        "stock_quantity": ("nesting_report_ids", "batch_nesting_gate"),
    }
    required_gate_results = []
    for subcheck, (report_ids_key, gate_key) in gate_map.items():
        if subcheck not in required:
            continue
        gate_result = out[gate_key]["result"]
        required_gate_results.append(gate_result)
        if not req[report_ids_key] and gate_result == "PASS":
            raise FabricationBindingError(f"{subcheck} PASS without referenced reports")
    if "vendor_data_completeness" in required:
        required_gate_results.append(vendor_data_status)
        if vendor_data_status != "PASS" and out["overall_gate"]["result"] == "PASS":
            raise FabricationBindingError("overall fabrication PASS with unverified vendor data")
    if out["overall_gate"]["result"] == "PASS" and any(x != "PASS" for x in required_gate_results):
        raise FabricationBindingError("overall fabrication PASS while a required subcheck is not PASS")
    return {
        **envelope,
        "fabrication_spec_revision": req["fabrication_spec_revision"],
        "required_subchecks": sorted(required),
        "required_gate_results": required_gate_results,
        "vendor_data_status": vendor_data_status,
        "overall_gate": out["overall_gate"]["result"],
        "production_fabrication_status": (
            out["overall_gate"]["result"]
            if all(value == "PASS" for value in required_gate_results)
            else "NOT VERIFIED"
        ),
        "schema_gap": (
            "G1 validate_fabricationResult has no dedicated vendor_data_completeness_gate; "
            "G2 carries this subcheck in the binding sidecar and blocks overall PASS unless verified."
        ),
    }


def g1_fabrication_schema_gaps() -> dict:
    generation_stock = GENERATION_REQUEST_SCHEMA["$defs"]["stockSpec"]["properties"]
    operation_stock = OPERATION_SCHEMA["$defs"]["stockSpec"]["properties"]
    return {
        "generation_stock_spec_only_fields_missing_from_operation": sorted(
            set(generation_stock) - set(operation_stock)
        ),
        "operation_stock_spec_only_fields_missing_from_generation": sorted(
            set(operation_stock) - set(generation_stock)
        ),
        "generation_result_input_binding_has_fabrication_revision_field": (
            "fabrication_spec_revision"
            in GENERATION_RESULT_SCHEMA["properties"]["input_binding"]["properties"]
        ),
        "validate_fabrication_result_has_vendor_data_gate": (
            "vendor_data_completeness_gate"
            in OPERATION_SCHEMA["$defs"]["validate_fabricationResult"]["properties"]
        ),
    }

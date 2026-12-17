"""G2-10 deterministic preflight plan for the frozen G0 native-CAD generator.

No generator is invoked here. The planner resolves content-addressed CAD source
bytes, maps the G1 style identity to the frozen G0 A-E profile, derives the
piece count from the locked G0 style-density reference, and maps the stock net.
It fails closed when the request is ambiguous or lacks production inputs.
"""
from __future__ import annotations

import ast
from copy import deepcopy
from hashlib import sha256
import json
import math
from pathlib import Path
import uuid
from zipfile import ZipFile
from typing import Any

import rfc8785
from jsonschema import Draft202012Validator, FormatChecker
from shapely.geometry import Polygon

ROOT = Path(__file__).resolve().parents[2]
G0 = ROOT / "development" / "records" / "G0-LIVE-REGION"
G0_FIVE = ROOT / "development" / "records" / "G0-FIVE-JUNCTIONS"
G1 = ROOT / "architecture" / "G1"
DIAGNOSTIC_NET_MM = (1170.0, 570.0)
STYLE_PROFILE_NAMESPACE = uuid.UUID("e81a43ce-9021-4f10-b96b-820e0ecfbf19")
APPROVED_TOLERANCE_POLICIES: dict[tuple[str, str], dict] = {}


class G0ExecutionPlanError(ValueError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


def _read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _validate(schema: dict, value: dict, label: str) -> None:
    errors = sorted(
        Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(value),
        key=lambda error: (list(map(str, error.absolute_path)), error.message),
    )
    if errors:
        first = errors[0]
        path = "/".join(map(str, first.absolute_path)) or "$"
        raise G0ExecutionPlanError("SCHEMA_INVALID", f"{label} invalid at {path}: {first.message}")


def _verify_envelope(envelope: dict) -> None:
    schema = _read_json(G1 / "schemas" / "engine-request-envelope.schema.json")
    _validate(schema, envelope, "G1 engine request envelope")
    if envelope.get("operation") != "generate":
        raise G0ExecutionPlanError("OPERATION_MISMATCH", "G0 execution planner only accepts operation=generate")
    unsigned = {key: value for key, value in envelope.items() if key != "request_sha256"}
    actual = sha256(rfc8785.dumps(unsigned)).hexdigest()
    if actual != envelope.get("request_sha256"):
        raise G0ExecutionPlanError("REQUEST_DIGEST_MISMATCH", "G1 request_sha256 does not match RFC 8785 canonical bytes")
    payload_schema = _read_json(G1 / "schemas" / "generation-request.schema.json")
    _validate(payload_schema, envelope["payload"], "G1 generation request payload")


def _resolve_managed_source_asset(source_sha256: str, asset_resolver: Any):
    resolver = getattr(asset_resolver, "resolve_asset_by_sha256", None)
    if not callable(resolver):
        raise G0ExecutionPlanError(
            "ASSET_RESOLVER_INVALID",
            "source asset resolver must expose resolve_asset_by_sha256(sha256, expected_asset_kind='source_cad')",
        )
    try:
        asset = resolver(source_sha256, expected_asset_kind="source_cad")
    except (OSError, ValueError) as exc:
        resolver_code = getattr(exc, "code", "")
        if resolver_code == "AMBIGUOUS_ASSET_SHA":
            code = "SOURCE_ASSET_AMBIGUOUS"
        elif resolver_code == "ASSET_HASH_MISMATCH":
            code = "SOURCE_ASSET_HASH_MISMATCH"
        else:
            code = "SOURCE_ASSET_NOT_FOUND"
        raise G0ExecutionPlanError(code, f"managed source CAD resolution failed: {resolver_code or type(exc).__name__}") from exc
    actual = getattr(asset, "sha256", None)
    if not isinstance(actual, str) or actual.lower() != source_sha256.lower():
        raise G0ExecutionPlanError("SOURCE_ASSET_HASH_MISMATCH", "managed source CAD resolver returned a different SHA-256")
    if getattr(asset, "asset_kind", None) != "source_cad":
        raise G0ExecutionPlanError("SOURCE_ASSET_KIND_MISMATCH", "managed asset is not registered as source_cad")
    return asset


def _managed_source_asset_reference(asset: Any) -> dict:
    return {
        "source_sha256": asset.sha256,
        "asset_store": "NSS_MANAGED_ASSET_STORE",
        "asset_uri": asset.uri,
        "asset_kind": asset.asset_kind,
        "media_type": asset.media_type,
        "size_bytes": asset.size_bytes,
    }


def resolve_source_asset(source_sha256: str, *, asset_resolver: Any | None = None) -> dict:
    """Resolve exact source bytes from a managed store or the frozen G0 archives.

    When a managed resolver is supplied, it is authoritative: failure does not
    fall back to the frozen fixture archives.
    """
    if not isinstance(source_sha256, str) or len(source_sha256) != 64:
        raise G0ExecutionPlanError("INVALID_SOURCE_SHA", "source_asset_sha256 must be 64 hexadecimal characters")
    try:
        int(source_sha256, 16)
    except ValueError as exc:
        raise G0ExecutionPlanError("INVALID_SOURCE_SHA", "source_asset_sha256 is not hexadecimal") from exc

    if asset_resolver is not None:
        asset = _resolve_managed_source_asset(source_sha256.lower(), asset_resolver)
        return _managed_source_asset_reference(asset)

    manifest = _read_json(G0 / "curve-members.json")
    matching_members = [member for member, digest in manifest.items() if digest.lower() == source_sha256.lower()]
    if not matching_members:
        raise G0ExecutionPlanError("SOURCE_ASSET_NOT_FOUND", "No frozen native-CAD archive member matches source_asset_sha256")

    for archive_name in ("samples.zip", "curves.zip", "initial.zip"):
        archive_path = G0 / archive_name
        if not archive_path.exists():
            continue
        with ZipFile(archive_path) as archive:
            names = set(archive.namelist())
            for member in matching_members:
                if member not in names:
                    continue
                payload = archive.read(member)
                actual = sha256(payload).hexdigest()
                if actual.lower() != source_sha256.lower():
                    raise G0ExecutionPlanError("SOURCE_ASSET_HASH_MISMATCH", f"{archive_name}:{member} hash mismatch")
                return {
                    "source_sha256": actual,
                    "archive": archive_name,
                    "member": member,
                    "size_bytes": len(payload),
                }
    raise G0ExecutionPlanError("SOURCE_ASSET_NOT_FOUND", "Manifest entry exists but no frozen archive contains the matching bytes")


def read_source_asset_bytes(
    source_sha256: str,
    *,
    asset_resolver: Any | None = None,
) -> tuple[dict, bytes]:
    """Return exact verified source bytes from the selected managed or frozen store."""
    if asset_resolver is not None:
        asset = _resolve_managed_source_asset(source_sha256, asset_resolver)
        payload = getattr(asset, "content", None)
        if not isinstance(payload, (bytes, bytearray)) or not payload:
            raise G0ExecutionPlanError("SOURCE_ASSET_BYTES_MISSING", "managed source CAD resolver returned no original bytes")
        actual = sha256(bytes(payload)).hexdigest()
        if actual.lower() != source_sha256.lower():
            raise G0ExecutionPlanError("SOURCE_ASSET_HASH_MISMATCH", "managed source CAD bytes changed after resolution")
        return _managed_source_asset_reference(asset), bytes(payload)

    reference = resolve_source_asset(source_sha256)
    archive_path = G0 / reference["archive"]
    with ZipFile(archive_path) as archive:
        payload = archive.read(reference["member"])
    if sha256(payload).hexdigest().lower() != source_sha256.lower():
        raise G0ExecutionPlanError("SOURCE_ASSET_HASH_MISMATCH", "source asset changed between resolution and byte read")
    return reference, payload


def _load_style_cases() -> dict:
    path = G0_FIVE / "five.py"
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "CASES" for t in node.targets):
            cases = ast.literal_eval(node.value)
            if not isinstance(cases, dict) or set(cases) != set("ABCDE"):
                break
            return cases
    raise G0ExecutionPlanError("G0_STYLE_DENSITY_UNAVAILABLE", "Frozen G0 A-E CASES density table could not be read safely")


def resolve_style_profile(style: dict) -> dict:
    profiles = _read_json(G0_FIVE / "profiles.json")
    image_sha = style.get("source_image_sha256")
    matches = [key for key, profile in profiles.items() if profile.get("sha256", "").lower() == str(image_sha).lower()]
    if len(matches) != 1:
        raise G0ExecutionPlanError("STYLE_PROFILE_NOT_FOUND", "source_image_sha256 does not map to exactly one frozen G0 A-E style")
    style_key = matches[0]
    expected_profile_id = str(uuid.uuid5(STYLE_PROFILE_NAMESPACE, f"g0-style-profile:{image_sha.lower()}"))
    if style.get("profile_id") != expected_profile_id:
        raise G0ExecutionPlanError("STYLE_PROFILE_ID_MISMATCH", "style.profile_id is not the deterministic UUIDv5 bound to source_image_sha256")
    cases = _load_style_cases()
    width, height, pieces = cases[style_key]
    return {
        "style_key": style_key,
        "profile_id": expected_profile_id,
        "source_image_sha256": image_sha,
        "baseline_area_mm2": float(width) * float(height),
        "baseline_piece_count": int(pieces),
        "baseline_dimensions_mm": [float(width), float(height)],
    }


def _boundary_area_mm2(boundary: dict) -> float:
    total = 0.0
    regions = boundary.get("regions", [])
    if not regions:
        raise G0ExecutionPlanError("EMPTY_BOUNDARY", "generation request has no boundary regions")
    for index, region in enumerate(regions):
        try:
            polygon = Polygon(region["outer_ring"], region.get("holes", []))
        except Exception as exc:
            raise G0ExecutionPlanError("INVALID_BOUNDARY", f"region {index} cannot be constructed: {exc}") from exc
        if not polygon.is_valid or polygon.area <= 0:
            raise G0ExecutionPlanError("INVALID_BOUNDARY", f"region {index} is invalid or has zero area")
        total += float(polygon.area)
    return total


def _stock_net(payload: dict) -> tuple[tuple[float, float], str]:
    fabrication = payload.get("fabrication", {})
    stock_specs = fabrication.get("stock_specs", [])
    diagnostic_only = bool(payload.get("parameters", {}).get("diagnostic_only", False))
    if not stock_specs:
        if diagnostic_only:
            return DIAGNOSTIC_NET_MM, "G0_LOCKED_HISTORICAL_DIAGNOSTIC_NET"
        raise G0ExecutionPlanError("MISSING_STOCK_SPEC", "Production generation requires a real stock specification")

    if len(stock_specs) != 1:
        raise G0ExecutionPlanError("MULTIPLE_STOCK_SPECS_UNSUPPORTED", "This G0 adapter requires exactly one explicitly selected stock spec")
    spec = stock_specs[0]
    if not diagnostic_only:
        if not spec.get("vendor") or not spec.get("specification_code"):
            raise G0ExecutionPlanError("VENDOR_SPEC_IDENTITY_MISSING", "Production stock requires vendor and specification_code")
        if spec.get("height_mm") is None or float(spec["height_mm"]) <= 0:
            raise G0ExecutionPlanError("STOCK_HEIGHT_MISSING", "Production stock requires a verified positive height_mm")
        if spec.get("kerf_mm") is None or spec.get("allowance_mm") is None:
            raise G0ExecutionPlanError("STOCK_PROCESS_ALLOWANCES_MISSING", "Production stock requires explicit kerf_mm and allowance_mm")

    usable_length = spec.get("usable_length_mm")
    usable_width = spec.get("usable_width_mm")
    if usable_length is not None and usable_width is not None:
        length, width = float(usable_length), float(usable_width)
    elif spec.get("usable_outline"):
        polygon = Polygon(spec["usable_outline"])
        if not polygon.is_valid or polygon.area <= 0:
            raise G0ExecutionPlanError("INVALID_USABLE_OUTLINE", "stock usable_outline is invalid")
        minx, miny, maxx, maxy = polygon.bounds
        rectangle = Polygon([(minx, miny), (maxx, miny), (maxx, maxy), (minx, maxy)])
        if not rectangle.buffer(1e-7).covers(polygon) or abs(rectangle.area - polygon.area) > 1e-4:
            raise G0ExecutionPlanError("NONRECTANGULAR_USABLE_OUTLINE", "Frozen G0 generator accepts a rectangular net only")
        length, width = maxx - minx, maxy - miny
    else:
        raise G0ExecutionPlanError("USABLE_STOCK_NET_MISSING", "Provide usable_length_mm/usable_width_mm or a rectangular usable_outline")

    if length <= 0 or width <= 0:
        raise G0ExecutionPlanError("INVALID_USABLE_STOCK_NET", "usable stock dimensions must be positive")
    return (max(length, width), min(length, width)), "REQUEST_STOCK_SPEC_USABLE_NET"


def plan_g0_execution(envelope: dict, *, source_asset_resolver: Any | None = None) -> dict:
    _verify_envelope(envelope)
    payload = envelope["payload"]
    diagnostic_only = bool(payload["parameters"]["diagnostic_only"])
    tolerance = payload["tolerance_policy"]
    status = tolerance["status"]
    if not diagnostic_only:
        if status != "approved":
            raise G0ExecutionPlanError("UNAPPROVED_TOLERANCE_POLICY", "Production generation requires an approved tolerance policy")
        key = (str(tolerance["policy_id"]), str(tolerance["version"]))
        if key not in APPROVED_TOLERANCE_POLICIES:
            raise G0ExecutionPlanError("TOLERANCE_POLICY_NOT_REGISTERED", "No approved production tolerance policy is registered for this policy_id/version")

        registered = APPROVED_TOLERANCE_POLICIES[key]
        if (registered.get("status") != "approved" or registered.get("production_approved") is not True
                or registered.get("values") != tolerance["values"]):
            raise G0ExecutionPlanError("TOLERANCE_POLICY_MISMATCH", "Requested precision differs from approved values")

    source = resolve_source_asset(payload["boundary"]["source_asset_sha256"], asset_resolver=source_asset_resolver)
    style = resolve_style_profile(payload["style"])
    area = _boundary_area_mm2(payload["boundary"])
    raw_count = area * style["baseline_piece_count"] / style["baseline_area_mm2"]
    piece_count = max(1, int(math.floor(raw_count + 0.5)))
    net_mm, net_source = _stock_net(payload)

    blockers = []
    if diagnostic_only:
        blockers.extend(["DIAGNOSTIC_ONLY_REQUEST", "NO_PRODUCTION_STOCK_PROOF", "NO_APPROVED_TOLERANCE_POLICY"])
    if not payload["fabrication"].get("stock_specs"):
        blockers.append("G0_HISTORICAL_NET_FIXTURE_USED")
    # The current frozen G1 request schema has no supplier-document digest field;
    # a future production release must supply external vendor evidence as a
    # separately verified connector/file binding.
    blockers.append("SUPPLIER_DOCUMENT_NOT_VERIFIED")

    return {
        "request_id": envelope["request_id"],
        "request_sha256": envelope["request_sha256"],
        "source_asset": source,
        "style_profile": style,
        "boundary_area_mm2": area,
        "piece_count": piece_count,
        "piece_count_policy": "G0_STYLE_BASELINE_AREA_DENSITY_V1",
        "net_stock_mm": [net_mm[0], net_mm[1]],
        "net_stock_source": net_source,
        "seed": int(payload["parameters"]["seed"]),
        "diagnostic_only": diagnostic_only,
        "tolerance_policy_status": status,
        "production_ready": False,
        "blockers": blockers,
        "generator_invoked": False,
    }

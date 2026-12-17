"""User-declared stock/fabrication input adapter (G2 production closeout).

Owner ruling 2026-12-17: vendor stock and processing parameters are entered
by the user at actual software use. They are NOT pre-set by development, are
NOT a prerequisite for general software technical release, and missing
required values are NEVER silently guessed. This adapter binds user-declared
values into the G1 fabrication contract and validates completeness, units,
ranges and 2D net fit by reusing the existing frozen completeness checks.

Trust boundary: user-declared parameters prove input completeness only. They
are not supplier certification and are never represented as vendor-authentic
evidence. Real engineering fabrication acceptance stays with the user.
"""
from __future__ import annotations

from hashlib import sha256
import json
from math import isfinite
from pathlib import Path
from typing import Any

from fabrication_binding import (
    CORE_STONE_LIMITS,
    assess_fabrication_request,
    jcs_sha256,
)

ROOT = Path(__file__).resolve().parents[2]

# Fields the user must supply explicitly. No defaults, no legacy derivation.
REQUIRED_STOCK_FIELDS = (
    "stock_id", "length_mm", "width_mm", "height_mm",
    "kerf_mm", "allowance_mm",
    "usable_length_mm", "usable_width_mm", "usable_height_mm",
    "finished_thickness_mm", "quantity_available",
    "process", "cutting_directions", "allow_rotation", "allow_mirror",
    "vendor", "specification_code",
)


class UserDeclaredInputError(ValueError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


def _check_number(value: Any, label: str, *, positive: bool = True, integer: bool = False) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(value):
        raise UserDeclaredInputError("INVALID_NUMBER", f"{label} must be a finite number")
    if integer and (isinstance(value, float) and not value.is_integer()):
        raise UserDeclaredInputError("INVALID_NUMBER", f"{label} must be an integer")
    if positive and value <= 0:
        raise UserDeclaredInputError("NONPOSITIVE", f"{label} must be positive")
    if not positive and value < 0:
        raise UserDeclaredInputError("NEGATIVE", f"{label} cannot be negative")
    return float(value)


def build_user_declared_fabrication(declaration: dict) -> dict:
    """Validate a user declaration and map it to a G1 fabrication object.

    Missing or malformed required fields are rejected; nothing is filled in.
    usable_* dimensions come only from explicit user input, never from the
    legacy per-side formula. The declaration provenance is recorded.
    """
    if not isinstance(declaration, dict):
        raise UserDeclaredInputError("DECLARATION_REQUIRED", "declaration object is required")
    missing = [k for k in REQUIRED_STOCK_FIELDS if declaration.get(k) is None]
    if missing:
        raise UserDeclaredInputError("MISSING_REQUIRED_INPUT", f"missing user inputs: {sorted(missing)}")

    stock_in = declaration
    if not isinstance(stock_in["stock_id"], str):
        raise UserDeclaredInputError("INVALID_STOCK_ID", "stock_id must be text")
    sid = stock_in["stock_id"].strip()
    if not sid:
        raise UserDeclaredInputError("INVALID_STOCK_ID", "stock_id is empty")

    length = _check_number(stock_in["length_mm"], "length_mm")
    width = _check_number(stock_in["width_mm"], "width_mm")
    height = _check_number(stock_in["height_mm"], "height_mm")
    kerf = _check_number(stock_in["kerf_mm"], "kerf_mm", positive=False)
    allowance = _check_number(stock_in["allowance_mm"], "allowance_mm", positive=False)
    usable_l = _check_number(stock_in["usable_length_mm"], "usable_length_mm")
    usable_w = _check_number(stock_in["usable_width_mm"], "usable_width_mm")
    usable_h = _check_number(stock_in["usable_height_mm"], "usable_height_mm")
    thickness = _check_number(stock_in["finished_thickness_mm"], "finished_thickness_mm")

    # Explicit 2D net fit against the declared gross stock.
    if usable_l > length or usable_w > width:
        raise UserDeclaredInputError(
            "USABLE_EXCEEDS_GROSS", "declared usable net exceeds gross stock length/width")
    if usable_h > height:
        raise UserDeclaredInputError(
            "USABLE_HEIGHT_EXCEEDS_GROSS", "declared usable height exceeds gross stock height")
    if thickness > usable_h:
        raise UserDeclaredInputError(
            "THICKNESS_EXCEEDS_USABLE", "finished thickness exceeds usable height")

    qty = stock_in["quantity_available"]
    if isinstance(qty, bool) or not isinstance(qty, int) or qty <= 0:
        raise UserDeclaredInputError("INVALID_QUANTITY", "quantity_available must be a positive integer")
    directions = stock_in["cutting_directions"]
    if not isinstance(directions, list) or not directions or not all(
        isinstance(d, str) and d.strip() for d in directions
    ):
        raise UserDeclaredInputError("INVALID_DIRECTIONS", "cutting_directions must be a non-empty string list")
    if not isinstance(stock_in["allow_rotation"], bool) or not isinstance(stock_in["allow_mirror"], bool):
        raise UserDeclaredInputError("INVALID_FLAGS", "allow_rotation/allow_mirror must be booleans")
    for key in ("process", "vendor", "specification_code"):
        if not isinstance(stock_in[key], str) or not stock_in[key].strip():
            raise UserDeclaredInputError("INVALID_TEXT", f"{key} must be a non-empty string")

    limits = declaration.get("stone_limits", {})
    allowed = {*CORE_STONE_LIMITS, "minimum_neck_width_mm", "maximum_aspect_ratio"}
    if not isinstance(limits, dict) or set(limits) - allowed:
        raise UserDeclaredInputError("INVALID_STONE_LIMITS", "expected supported G1 stone limits")
    revision = declaration.get("spec_revision", 1)
    if type(revision) is not int or revision < 0:
        raise UserDeclaredInputError("INVALID_REVISION", "expected a nonnegative integer")
    version = declaration.get("process_policy_version", "user-declared-1.0")
    if not isinstance(version, str) or not version.strip():
        raise UserDeclaredInputError("INVALID_VERSION", "missing process policy version")
    missing_limits = [k for k in CORE_STONE_LIMITS if limits.get(k) is None]
    if missing_limits:
        raise UserDeclaredInputError(
            "MISSING_STONE_LIMITS", f"missing stone limits: {sorted(missing_limits)}")
    for k, value in limits.items():
        if value is not None:
            _check_number(value, f"stone_limits.{k}")
    ratio = limits.get("maximum_aspect_ratio")
    if ratio is not None and ratio <= 1:
        raise UserDeclaredInputError("INVALID_ASPECT_RATIO", "maximum_aspect_ratio must exceed one")
    if limits["minimum_effective_width_mm"] > limits["maximum_width_mm"]:
        raise UserDeclaredInputError("INVALID_WIDTH_RANGE", "minimum effective width exceeds maximum width")

    stock = {
        "stock_id": sid,
        "length_mm": length, "width_mm": width, "height_mm": height,
        "kerf_mm": kerf, "allowance_mm": allowance,
        "usable_length_mm": usable_l, "usable_width_mm": usable_w,
        "usable_height_mm": usable_h, "finished_thickness_mm": thickness,
        "quantity_available": qty,
        "process": stock_in["process"].strip(),
        "cutting_directions": [d.strip() for d in directions],
        "allow_rotation": stock_in["allow_rotation"],
        "allow_mirror": stock_in["allow_mirror"],
        "vendor": stock_in["vendor"].strip(),
        "specification_code": stock_in["specification_code"].strip(),
    }
    fabrication = {
        "spec_revision": revision,
        "process_policy_version": version,
        "stock_specs": [stock],
        "stone_limits": dict(limits),
    }
    return fabrication


def _is_vendor_only(field: str) -> bool:
    """Supplier-certification fields are independent of user parameter input."""
    return field.startswith("vendor_") or field.startswith("vendor_source")


def assess_user_declared_input(declaration: dict) -> dict:
    """Build + assess. Returns user-input completeness independent of vendor bytes.

    Owner ruling 2026-12-17: user-entered stock/processing parameters are a
    valid production input and are NOT gated on supplier original documents.
    Therefore user-input completeness is computed after excluding the
    supplier-certification fields. vendor_data_status stays independent and
    is reported as NOT VERIFIED unless the caller supplies supplier bytes.
    """
    fabrication = build_user_declared_fabrication(declaration)
    assessment = assess_fabrication_request(fabrication)

    all_missing = list(assessment["missing_fields"])
    all_failures = list(assessment["failures"])
    user_missing = [f for f in all_missing if not _is_vendor_only(f.split(":", 1)[-1])]
    user_failures = list(all_failures)
    user_completeness = (
        "FAIL" if user_failures else ("NOT VERIFIED" if user_missing else "PASS")
    )
    vendor_missing = [f for f in all_missing if _is_vendor_only(f.split(":", 1)[-1])]

    return {
        "parameter_origin": "user_declared",
        "user_input_completeness_status": user_completeness,
        "user_missing_fields": sorted(user_missing),
        "user_failures": sorted(user_failures),
        "vendor_only_missing_fields": sorted(vendor_missing),
        "stone_limits_status": assessment["stone_limits_status"],
        "vendor_data_status": assessment["vendor_data_status"],
        "fabrication_input_status": assessment["input_completeness_status"],
        "fabrication_sha256": assessment["fabrication_sha256"],
        "user_declaration_sha256": sha256(
            json.dumps(declaration, ensure_ascii=False, sort_keys=True).encode("utf-8")
        ).hexdigest(),
        "fabrication": fabrication,
        "note": (
            "user_input_completeness_status covers user-entered parameters only "
            "and excludes supplier-certification fields. It is not supplier "
            "authenticity, not cut feasibility, not engineering fabrication acceptance."
        ),
    }

def reassess_declared_fabrication(fabrication: dict) -> dict:
    """Verify normalized G1 fields without trusting a process tag or status."""
    try:
        stock, = fabrication["stock_specs"]
        result = assess_user_declared_input({
            **stock, "stone_limits": fabrication["stone_limits"],
            "spec_revision": fabrication["spec_revision"],
            "process_policy_version": fabrication["process_policy_version"],
        })
        if result["fabrication_sha256"] != jcs_sha256(fabrication):
            raise UserDeclaredInputError("DECLARATION_MISMATCH", "fabrication is not a normalized declaration")
        return result
    except (KeyError, TypeError, OverflowError, ValueError) as exc:
        raise UserDeclaredInputError("DECLARATION_INVALID", "invalid user-declared fabrication") from exc

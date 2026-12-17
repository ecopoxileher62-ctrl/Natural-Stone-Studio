"""Approved production precision policy loader and registry binding (G2 closeout).

The approved values are unchanged from the evidence-backed candidates. This
module does not relax any geometry gate; it only makes the previously
candidate policy an approved, versioned production policy after the
2026-12-17 technical adjudication.
"""
from __future__ import annotations

from hashlib import sha256
from math import isfinite
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
POLICY_PATH = ROOT / "research" / "g2_chatgpt" / "precision-approved-policy.json"
REQUIRED_FIELDS = (
    "coordinate_snap_grid_mm",
    "endpoint_join_tolerance_mm",
    "curve_approximation_chord_error_mm",
    "closure_tolerance_mm",
    "intersection_tolerance_mm",
    "area_conservation_tolerance_mm2",
    "semantic_edge_angle_threshold_deg",
    "semantic_edge_merge_window_mm",
    "minimum_seam_length_mm",
)


class PrecisionPolicyError(ValueError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


def load_approved_policy(path: Path | None = None) -> dict:
    """Load and validate the approved policy file. Fails closed on any defect."""
    p = path or POLICY_PATH
    try:
        policy = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise PrecisionPolicyError("POLICY_UNREADABLE", f"cannot read approved policy: {exc}")
    if not isinstance(policy, dict) or not all(
        isinstance(policy.get(k), str) and policy[k].strip() for k in ("policy_id", "version")
    ):
        raise PrecisionPolicyError("POLICY_INVALID", "expected policy identity and version")
    if policy.get("status") != "approved" or policy.get("production_approved") is not True:
        raise PrecisionPolicyError("POLICY_NOT_APPROVED", "policy is not marked approved")
    values = policy.get("values")
    if not isinstance(values, dict) or set(values) != set(REQUIRED_FIELDS):
        raise PrecisionPolicyError("POLICY_FIELDS_INVALID", "approved policy must define exactly nine values")
    for key, value in values.items():
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(value) or value <= 0:
            raise PrecisionPolicyError("POLICY_VALUE_INVALID", f"invalid approved value {key}")
    return policy


def approved_policy_key(policy: dict) -> tuple[str, str]:
    return (str(policy["policy_id"]), str(policy["version"]))


def policy_sha256(policy: dict) -> str:
    return sha256(
        json.dumps(policy, ensure_ascii=False, sort_keys=True).encode("utf-8")
    ).hexdigest()


def register_into(registry: dict[tuple[str, str], dict], policy: dict | None = None) -> dict[tuple[str, str], dict]:
    """Register the approved policy into a runtime registry (explicit opt-in).

    Kept as an explicit call so fail-closed tests that assert an empty
    registry remain valid; production callers opt in when running with the
    approved policy.
    """
    pol = load_approved_policy()
    if policy is not None and policy_sha256(policy) != policy_sha256(pol):
        raise PrecisionPolicyError("POLICY_MISMATCH", "policy differs from the approved record")
    registry[approved_policy_key(pol)] = pol
    return registry

"""G2 formal technical release evaluator (2026-12-17 closeout).

Combines the three independently verified inputs:
  1. approved production precision policy (nine values),
  2. an independently registered, actually executed 120 m2 basemark with
     geometry hard-gate + DXF structural audit results,
  3. user-declared stock/fabrication input completeness.

It FAILS CLOSED. It does not run a generator, does not touch frozen G0/G1,
does not relax any gate, and never marks an unverified result as PASS.
Visual acceptance and construction-use acceptance remain user stages.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from precision_release import load_approved_policy, approved_policy_key, policy_sha256

ROOT = Path(__file__).resolve().parents[2]


class ReleaseEvalError(ValueError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


def _effective_edges(stones: list[dict]) -> dict:
    from collections import Counter
    counts = Counter()
    for s in stones:
        v = s.get("circular_edges", s.get("effective_edges"))
        if v is None:
            raise ReleaseEvalError("EDGE_COUNT_MISSING", "a stone lacks effective/circular edge count")
        counts[int(v)] += 1
    return dict(counts)


def evaluate_geometry_gates(report: dict, dxf_audit: dict | None) -> dict:
    """Evaluate V2.0 §14.1 geometry hard gates on a real basemark report."""
    stones = report.get("stones")
    if not isinstance(stones, list) or not stones:
        raise ReleaseEvalError("NO_STONES", "basemark report has no stones")
    hist = _effective_edges(stones)
    over8 = sum(c for e, c in hist.items() if e > 8)
    under5 = sum(c for e, c in hist.items() if e < 5)

    # Numeric tolerances come from the approved policy, never hard-coded here.
    policy = load_approved_policy()
    area_tol = policy["values"]["area_conservation_tolerance_mm2"]
    snap_tol = policy["values"]["coordinate_snap_grid_mm"]
    checks = {
        "generator_local_pass": bool(report.get("local_pass")),
        "closure_zero": float(report.get("unclosed", float("inf"))) == 0.0,
        "area_conservation": abs(float(report.get("delta_mm2", float("inf")))) <= area_tol,
        "no_duplicate_seam": abs(float(report.get("duplicate_mm", float("inf")))) <= snap_tol,
        "no_four_way_junction": not (report.get("after") or {}).get("four", []),
        "effective_edges_min5": under5 == 0,
        "effective_edges_max8": over8 == 0,
        "dxf_structural_audit": bool(dxf_audit and dxf_audit.get("pass")),
    }

    failed = [k for k, v in checks.items() if not v]
    return {
        "geometry_gates_pass": not failed,
        "checks": checks,
        "failed_gates": failed,
        "faces": report.get("faces", len(stones)),
        "effective_edges_histogram": hist,
        "over_eight_count": over8,
        "under_five_count": under5,
    }


def evaluate_release(
    basemark_summary: dict,
    generator_report: dict,
    user_input_assessment: dict,
    dxf_audit: dict | None = None,
) -> dict:
    """Combine all inputs into a G2 technical release decision (fail-closed)."""
    policy = load_approved_policy()
    geometry = evaluate_geometry_gates(generator_report, dxf_audit or basemark_summary.get("dxf_audit"))

    tolerance_ok = policy["status"] == "approved" and policy["production_approved"] is True
    user_ok = user_input_assessment.get("user_input_completeness_status") == "PASS"
    basemark_ok = bool(basemark_summary.get("not_seed23")) and bool(
        basemark_summary.get("generator_local_pass")) and bool(
        basemark_summary.get("dxf_audit_pass"))
    geometry_ok = geometry["geometry_gates_pass"]

    blockers = []
    if not tolerance_ok:
        blockers.append("PRECISION_POLICY_NOT_APPROVED")
    if not user_ok:
        blockers.append("USER_INPUT_INCOMPLETE")
    if not basemark_ok:
        blockers.append("INDEPENDENT_120M2_BASEMARK_NOT_VERIFIED")
    if not geometry_ok:
        blockers.append("GEOMETRY_HARD_GATE_FAILED")

    g2_pass = not blockers
    return {
        "gate": "G2",
        "decision": "PASS" if g2_pass else "NOT VERIFIED",
        "g2_technical_pass": g2_pass,
        "blockers": blockers,
        "tolerance_policy": {
            "policy_id": policy["policy_id"],
            "version": policy["version"],
            "status": policy["status"],
            "key": list(approved_policy_key(policy)),
            "sha256": policy_sha256(policy),
        },
        "user_input": {
            "parameter_origin": user_input_assessment.get("parameter_origin"),
            "completeness": user_input_assessment.get("user_input_completeness_status"),
            "vendor_data_status": user_input_assessment.get("vendor_data_status"),
        },
        "basemark": {
            "id": basemark_summary.get("basemark_id"),
            "not_seed23": basemark_summary.get("not_seed23"),
            "generator_local_pass": basemark_summary.get("generator_local_pass"),
            "dxf_audit_pass": basemark_summary.get("dxf_audit_pass"),
        },
        "geometry": geometry,
        "not_a_claim": [
            "No visual acceptance (G4) or construction-use acceptance is claimed.",
            "Vendor authenticity and engineering fabrication acceptance stay with the user.",
        ],
    }

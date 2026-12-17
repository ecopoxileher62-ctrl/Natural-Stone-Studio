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
from hashlib import sha256
from math import isfinite

from user_declared_input import reassess_declared_fabrication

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
        v = s.get("circular_edges") if isinstance(s, dict) else None
        if type(v) is not int:
            raise ReleaseEvalError("EDGE_COUNT_MISSING", "a stone lacks effective/circular edge count")
        counts[v] += 1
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
    def within(value, tol=0):
        return type(value) in (int, float) and isfinite(value) and abs(value) <= tol

    after = report.get("after") if isinstance(report.get("after"), dict) else {}
    audit = dxf_audit if isinstance(dxf_audit, dict) else {}
    checks = {
        "generator_local_pass": report.get("local_pass") is True,
        "faces_match": report.get("faces") == len(stones) == audit.get("faces") == audit.get("label_count"),
        "no_hard_failures": report.get("failures") == {} and within(report.get("net_blocked"))
                            and all(stone.get("hard_failures") == [] for stone in stones),
        "closure_zero": within(report.get("unclosed")) and within(audit.get("unclosed_mm")),
        "area_conservation": within(report.get("delta_mm2"), area_tol)
                             and within(audit.get("coverage_delta_mm2"), area_tol),
        "no_overlap": within(audit.get("overlap_mm2")),
        "no_duplicate_seam": within(report.get("duplicate_mm"), snap_tol) and within(audit.get("duplicated_seams")),
        "no_four_way_junction": after.get("four") == [],
        "no_intersections": after.get("intersections") == [] and after.get("ok") is True,
        "effective_edges_min5": under5 == 0,
        "effective_edges_max8": over8 == 0,
        "dxf_structural_audit": within(audit.get("dxf_audit_errors")) and all(
            audit.get(key) is True for key in ("pass", "units_ok", "layer_colours_ok", "boundary_closed",
                                               "seam_all_open", "seam_all_single_part", "labels_unique")),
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


# Trusted, reviewed registrations. A new basemark needs its own manifest.
# The legacy "not_seed23" means separate run, not a different numerical seed.
BASEMARKS = {
    "G2-BASEMARK-A-16766x7153-SEED23": (
        "G2-120M2-BASEMARK-20261217", "e62474226a9de102fd72fe4e37322b4251a20fabbb220a3c073eca562a0d412b"
    )
}


def _registered_run(summary, report, audit):
    key = summary.get("basemark_id")
    if not isinstance(key, str) or key not in BASEMARKS:
        return False
    folder, expected = BASEMARKS[key]
    root = ROOT / "development" / "records" / "G2-WORKBUDDY" / folder
    try:
        manifest = (root / "SHA256SUMS.json").read_bytes().replace(b"\r\n", b"\n")
        if sha256(manifest).hexdigest() != expected:
            return False
        supplied = {"basemark-summary.json": summary, "report.json": report, "dxf-audit.json": audit}
        for name, digest in json.loads(manifest).items():
            raw = (root / name).read_bytes()
            if sha256(raw).hexdigest() != digest:
                # Git normalizes text. Only accept an exact reconstruction
                # of the archived Windows bytes, never normalize binary CAD.
                if not name.endswith((".json", ".dxf", ".md")) or b"\x00" in raw:
                    return False
                lf = raw.replace(b"\r\n", b"\n")
                if all(sha256(b).hexdigest() != digest for b in (lf, lf.replace(b"\n", b"\r\n"))):
                    return False
            if name in supplied:
                value = supplied.pop(name)
                if json.dumps(json.loads(raw), sort_keys=True) != json.dumps(value, sort_keys=True):
                    return False
        return not supplied
    except (OSError, ValueError, TypeError):
        return False


def _complete_user_input(assessment):
    # Rebuild from actual G1 fields. No supplier documents or fixed
    # manufacturer's values are prerequisites for input completeness.
    try:
        rebuilt = reassess_declared_fabrication(assessment["fabrication"])
        return rebuilt["user_input_completeness_status"] == "PASS" and all(
            assessment.get(k) == v for k, v in rebuilt.items() if k not in ("user_declaration_sha256", "note")
        )
    except (KeyError, ValueError, TypeError, OverflowError):
        return False


def evaluate_release(
    basemark_summary: dict,
    generator_report: dict,
    user_input_assessment: dict,
    dxf_audit: dict | None = None,
) -> dict:
    """Combine all inputs into a G2 technical release decision (fail-closed)."""
    policy = load_approved_policy()
    audit = basemark_summary.get("dxf_audit") if dxf_audit is None else dxf_audit
    geometry = evaluate_geometry_gates(generator_report, audit)

    tolerance_ok = policy["status"] == "approved" and policy["production_approved"] is True
    user_ok = _complete_user_input(user_input_assessment)
    basemark_ok = _registered_run(basemark_summary, generator_report, audit)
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

    # #72 established the integration milestone. Its archived construction
    # drawing must also meet #56 before anyone can use it as product evidence.
    curvature = {"passed": False, "reason": "UNREGISTERED_RUN"}
    if basemark_ok:
        from shared_seam_runtime import audit_written
        folder, _ = BASEMARKS[basemark_summary["basemark_id"]]
        cad = ROOT / "development/records/G2-WORKBUDDY" / folder / "construction.dxf"
        curvature = audit_written(cad, generator_report["style"], audit["seam_entities"])
    g2_pass = not blockers
    return {
        "gate": "G2",
        "scope": "technical_integration_only",
        "production_released": False,
        "shared_seam_readback": curvature,
        "product_blockers": [] if curvature["passed"] else ["SHARED_SEAM_QUALITY_NOT_VERIFIED"],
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

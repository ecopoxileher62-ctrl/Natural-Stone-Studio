"""G3-29 real evidence: the Phase 3 quality report on a real G0 output.

The archived 120 m2 A-style G0 output is converted through the real G0 -> G1
path, and the Phase 3 quality report is read back from the G1 result. This
proves the quality dimensions are populated from a real generation, not only
from synthetic fixtures.

Usage:
    python verify_quality_report_on_real_output.py <output_dir>
"""
from __future__ import annotations

from hashlib import sha256
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT / "research" / "g2_chatgpt"))

from g0_bridge import (  # noqa: E402
    attach_synthetic_rectangle_provenance,
    build_diagnostic_request,
    build_g1_boundary,
    build_g1_result,
    validate_g1_result_semantics,
)

G0 = ROOT / "development" / "records"
G1 = ROOT / "architecture" / "G1"


def _write_json(path: Path, payload: dict) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")


def main() -> None:
    output = Path(sys.argv[1] if len(sys.argv) > 1 else HERE / "evidence")
    output.mkdir(parents=True, exist_ok=True)

    from test_g0_bridge import load_case
    geometry, report = load_case(
        G0 / "G0-FIVE-JUNCTIONS/large/A-120m2-seed23-geometry.json",
        G0 / "G0-FIVE-JUNCTIONS/large/A-120m2-seed23-report.json",
    )
    fixture = ROOT / "research/g2_chatgpt/fixtures/A-120m2-synthetic-rectangle-boundary.json"
    mapped_geometry, mapped_report = attach_synthetic_rectangle_provenance(
        geometry, report, fixture)
    boundary = build_g1_boundary(mapped_geometry, mapped_report)
    request_schema = json.loads(
        (G1 / "schemas/generation-request.schema.json").read_text(encoding="utf-8"))
    request_example = json.loads(
        (G1 / "examples/generation-request.valid.json").read_text(encoding="utf-8"))
    profiles = json.loads((G0 / "G0-FIVE-JUNCTIONS/profiles.json").read_text(encoding="utf-8"))
    request = build_diagnostic_request(
        boundary, mapped_geometry, request_example, request_schema,
        style_sha256=profiles["A"]["sha256"])
    result_example = json.loads(
        (G1 / "examples/generation-result.valid.json").read_text(encoding="utf-8"))
    result = build_g1_result(
        mapped_geometry, mapped_report, boundary, request, result_example)

    result_schema = json.loads(
        (G1 / "schemas/generation-result.schema.json").read_text(encoding="utf-8"))
    from jsonschema import Draft202012Validator, FormatChecker
    Draft202012Validator(result_schema, format_checker=FormatChecker()).validate(result)
    semantic = validate_g1_result_semantics(result)

    quality = result["diagnostics"]["metrics"]["quality_report"]
    failures = result["diagnostics"]["failures"]

    evidence = {
        "task": "G3-29-QUALITY-REPORT",
        "source": "archived real 120 m2 A-style G0 output, G0 -> G1 conversion",
        "face_count": semantic["faces"],
        "quality_report_digest_sha256": quality["report_digest_sha256"],
        "dimensions": {
            "coverage": quality["coverage"],
            "overlap": quality["overlap"],
            "void": quality["void"],
            "edge_count": quality["edge_count"],
            "nodes": quality["nodes"],
            "shared_edge": quality["shared_edge"],
            "boundary": {
                "boundary_cut_face_count": quality["boundary"]["boundary_cut_face_count"],
            },
            "grade": quality["grade"]["area_ratio"],
            "size_band_by_grade": quality["size"]["size_band_by_grade"],
        },
        "mechanical_grid": quality["mechanical_grid"],
        "through_seam_count": quality["through_seam"]["count"],
        "failure_count": len(failures),
        "failure_sample": failures[:5],
        "quality_report_pass": quality["pass"],
    }
    _write_json(output / "quality-report-evidence.json", evidence)

    # The full report travels with the result so a reader can audit it.
    _write_json(output / "g1-result-with-quality-report.json", result)

    print(json.dumps({
        "face_count": evidence["face_count"],
        "coverage_delta_mm2": quality["coverage"]["coverage_delta_mm2"],
        "overlap_mm2": quality["overlap"]["overlap_mm2"],
        "void_count": quality["void"]["count"],
        "edge_histogram": quality["edge_count"]["histogram"],
        "grade_area_ratio": quality["grade"]["area_ratio"],
        "mechanical_grid_detected": quality["mechanical_grid"]["detected"],
        "through_seam_count": quality["through_seam"]["count"],
        "failure_count": len(failures),
        "quality_report_pass": quality["pass"],
        "digest": quality["report_digest_sha256"][:16],
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()

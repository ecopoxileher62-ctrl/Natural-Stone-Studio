"""One managed A43 integration check. No retries or substitute seed."""
from pathlib import Path
from uuid import UUID, uuid5
import os
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "research/g2_chatgpt"))
from managed_g0_generation_runtime import execute_managed_g0_generation, NATIVE_VIEW_ENV
from multi_outer_source import build_multi_outer_boundaries, build_region_generate_requests
from native_boundary_runtime import _candidate_tolerance_policy
from test_g2_managed_generation_runtime import _store


def run(out):
    out.mkdir(parents=True, exist_ok=False)
    archive = ROOT / "development/records/G3-WORKBUDDY/G2-27-MULTI-OUTER-DIAGNOSTIC-20261217"
    source = (archive / "source-multi-outer.dxf").read_bytes()
    project = UUID("8c12a791-aac2-43e2-895a-cffa81d05c05")
    multi = build_multi_outer_boundaries(source, project_id=str(project), boundary_revision=1,
                                         tolerance_policy=_candidate_tolerance_policy())
    resolver, _ = _store(out / "assets", source)
    request = build_region_generate_requests(multi, seeds=[43, 44])["requests"][0]["generate_request"]
    os.environ[NATIVE_VIEW_ENV] = str(archive / "native-view-region-001.dxf")
    result, evidence, _ = execute_managed_g0_generation(
        request, str(uuid5(project, "managed-43")), asset_resolver=resolver, output_directory=out / "run")
    print(evidence["status"], len(result["geometry"]["faces"]), evidence["shared_seam_readback"])
    if len(result["geometry"]["faces"]) != 38 or not evidence["shared_seam_readback"]["passed"]:
        raise ValueError("Expected original 38 faces and no seam defects")


if __name__ == "__main__":
    run(Path(sys.argv[1]))

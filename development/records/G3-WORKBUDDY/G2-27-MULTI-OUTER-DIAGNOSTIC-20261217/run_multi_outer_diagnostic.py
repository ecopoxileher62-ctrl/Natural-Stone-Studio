"""G3/G2-27 bounded real diagnostic: one multi-outer source CAD -> two regions.

Usage:
    python run_multi_outer_diagnostic.py preflight
    python run_multi_outer_diagnostic.py run

No retry, no seed sweep, no tolerance change, no frozen G0/G1/APP edit.
"""
from __future__ import annotations

from collections import Counter
from hashlib import sha256
from io import StringIO
from pathlib import Path
import json
import re
import sys
import traceback
from uuid import UUID, uuid5

import ezdxf

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT / "research" / "g2_chatgpt"))

from g2_worker_process_adapter import G2WorkerProcessAdapter  # noqa: E402
from managed_g0_generation_runtime import preflight_managed_g0_generation  # noqa: E402
from multi_outer_source import (  # noqa: E402
    build_multi_outer_boundaries,
    build_region_generate_requests,
    build_region_native_view,
    partition_source_loops,
    verify_region_native_view,
)
from native_boundary_runtime import _candidate_tolerance_policy, build_native_generation_request  # noqa: E402
from project_region_generation import generate_project_regions  # noqa: E402
from vendor_asset_resolver import NSSAssetResolver  # noqa: E402

PROJECT_NS = "4ba6ff39-2b8f-4d1c-9a89-4b0d0adc4e2b"


def _sha(data: bytes) -> str:
    return sha256(data).hexdigest()


def _hash_file(path: Path) -> dict:
    data = path.read_bytes()
    return {"bytes": len(data), "sha256": _sha(data)}


def _write_json(path: Path, payload: dict) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _rect(msp, x0: float, y0: float, x1: float, y1: float) -> None:
    msp.add_line((x0, y0), (x1, y0))
    msp.add_line((x1, y0), (x1, y1))
    msp.add_line((x1, y1), (x0, y1))
    msp.add_line((x0, y1), (x0, y0))


def _source_bytes() -> bytes:
    doc = ezdxf.new("R2018")
    doc.header["$INSUNITS"] = 4
    # Frozen fixture bytes must be reproducible; disable runtime timestamps.
    for key in ("$TDCREATE", "$TDUCREATE", "$TDUPDATE", "$TDUUPDATE"):
        doc.header[key] = 2458532.0
    doc.header["$TDINDWG"] = 0.0
    doc.header["$TDUSRTIMER"] = 0.0
    msp = doc.modelspace()
    _rect(msp, 0, 0, 3000, 2000)
    _rect(msp, 4000, 0, 6400, 1800)
    msp.add_circle((5200, 900), 250)
    stream = StringIO()
    doc.write(stream)
    text = stream.getvalue()
    text = re.sub(r"\{[0-9A-Fa-f-]{36}\}", "{00000000-0000-0000-0000-000000000000}", text)
    text = re.sub(r"1\.4\.5 @ [^\r\n]+", "1.4.5 @ frozen-g3-fixture", text)
    return text.encode("utf-8")


def _manifest_store(root: Path, source: bytes) -> NSSAssetResolver:
    cad_dir = root / "cad"
    cad_dir.mkdir(parents=True, exist_ok=True)
    path = cad_dir / "multi-outer-source.dxf"
    path.write_bytes(source)
    manifest = {
        "schema_version": "1.0",
        "assets": [{
            "uri": "nss-asset://g3-multi-outer/source.dxf",
            "relative_path": "cad/multi-outer-source.dxf",
            "sha256": _sha(source),
            "media_type": "application/dxf",
            "asset_kind": "source_cad",
        }],
    }
    raw = json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode()
    (root / "asset-manifest.json").write_bytes(raw)
    return NSSAssetResolver(root, expected_manifest_sha256=_sha(raw))


def _prepare(root: Path) -> dict:
    source = _source_bytes()
    source_sha = _sha(source)
    (root / "source-multi-outer.dxf").write_bytes(source)
    resolver_root = root / "managed-assets"
    resolver_root.mkdir(parents=True, exist_ok=True)
    resolver = _manifest_store(resolver_root, source)
    policy = _candidate_tolerance_policy()
    project_id = str(uuid5(UUID(PROJECT_NS), f"g3-g2-27|{source_sha}"))
    partition = partition_source_loops(source)
    multi = build_multi_outer_boundaries(
        source,
        project_id=project_id,
        boundary_revision=1,
        tolerance_policy=policy,
    )
    _, template, _ = build_native_generation_request("arc")
    payload = template["payload"]
    requests = build_region_generate_requests(
        multi,
        style=payload["style"],
        fabrication=payload["fabrication"],
        parameters=payload["parameters"],
        constraints=payload["constraints"],
        execution=payload["execution"],
        seeds=[43, 44],
    )
    views: dict[str, str] = {}
    view_evidence = []
    for index, region in enumerate(multi["regions"], start=1):
        view = build_region_native_view(source, region["entity_handles"])
        view_path = root / f"native-view-region-{index:03d}.dxf"
        view_path.write_bytes(view)
        evidence = verify_region_native_view(
            source, view, region["entity_handles"], region["boundary_payload"]
        )
        view_evidence.append({
            "region_index": region["region_index"],
            "region_id": region["region_id"],
            "path": view_path.name,
            "hash": _hash_file(view_path),
            "evidence": evidence,
        })
        views[region["region_id"]] = str(view_path)
    setup = {
        "task": "G3-G2-27-MULTI-OUTER",
        "status": "PREPARED",
        "source_asset_sha256": source_sha,
        "source_file": _hash_file(root / "source-multi-outer.dxf"),
        "managed_manifest_sha256": resolver.manifest_sha256,
        "partition": partition,
        "request_count": requests["region_count"],
        "region_requests": [{
            "region_index": item["region_index"],
            "region_id": item["region_id"],
            "source_asset_sha256": item["source_asset_sha256"],
            "seed": item["seed"],
            "request_sha256": item["generate_request"]["request_sha256"],
        } for item in requests["requests"]],
        "native_views": view_evidence,
    }
    _write_json(root / "prepared.json", setup)
    return {
        "root": root,
        "source": source,
        "source_sha": source_sha,
        "resolver": resolver,
        "multi": multi,
        "requests": requests,
        "views": views,
        "setup": setup,
    }


def _preflight(state: dict) -> None:
    for item in state["requests"]["requests"]:
        env = item["generate_request"]
        # The host selects the exact region view; the worker verifies it.
        import os
        region_id = item["region_id"]
        os.environ["NSS_G3_REGION_NATIVE_VIEW"] = state["views"][region_id]
        try:
            preflight = preflight_managed_g0_generation(env, asset_resolver=state["resolver"])
        finally:
            os.environ.pop("NSS_G3_REGION_NATIVE_VIEW", None)
        if preflight["source_verification"]["source_span_coverage"] != "PASS":
            raise RuntimeError(f"region {region_id}: source span coverage failed")
        if not preflight["native_source_view"]["exact_entity_subset"]:
            raise RuntimeError(f"region {region_id}: native view is not an exact original subset")
    state["setup"]["preflight"] = "PASS"
    _write_json(state["root"] / "preflight.json", state["setup"])


def _finalize(state: dict, batch: dict) -> dict:
    root = state["root"]
    if batch["generator_invocation_count"] != 2:
        raise RuntimeError("expected exactly two frozen G0 invocations")
    if batch["production_released"]:
        raise RuntimeError("production must remain unreleased")
    combined = ezdxf.readfile(root / "batch" / "combined-network.dxf")
    counts = dict(Counter(entity.dxf.layer for entity in combined.modelspace()))
    if counts != batch["layer_counts"] or combined.units != 4:
        raise RuntimeError("combined DXF readback differs from batch manifest")
    region_rows = []
    for index, item in enumerate(state["requests"]["requests"], start=1):
        folder = root / "batch" / f"region-{index:03d}"
        run_manifest = json.loads((folder / "run-manifest.json").read_text(encoding="utf-8"))
        envelope = json.loads((folder / "g1-result-envelope.json").read_text(encoding="utf-8"))
        result = envelope.get("payload", envelope)
        if run_manifest["source_sha256"] != state["source_sha"]:
            raise RuntimeError("original source digest lost in child result")
        view = run_manifest.get("native_source_view") or {}
        if view.get("source_asset_sha256") != state["source_sha"] or not view.get("exact_entity_subset"):
            raise RuntimeError("native view provenance missing in child result")
        if result.get("input_binding", {}).get("request_sha256") != item["generate_request"]["request_sha256"]:
            raise RuntimeError("result/request correlation mismatch")
        if run_manifest.get("production_released") is not False:
            raise RuntimeError("child production release must stay false")
        region_rows.append({
            "region_index": item["region_index"],
            "region_id": item["region_id"],
            "seed": item["seed"],
            "request_sha256": item["generate_request"]["request_sha256"],
            "source_asset_sha256": run_manifest["source_sha256"],
            "native_view_sha256": view["native_view_sha256"],
            "faces": run_manifest["g0_face_count"],
            "seams": run_manifest["g0_shared_seam_count"],
            "g0_local_pass": run_manifest["g0_local_pass"],
            "result": _hash_file(folder / "g1-result-envelope.json"),
        })
    summary = {
        "task": "G3-G2-27-MULTI-OUTER-DIAGNOSTIC",
        "status": "PASS_DIAGNOSTIC_SCOPE",
        "production_released": False,
        "source_asset_sha256": state["source_sha"],
        "managed_manifest_sha256": state["resolver"].manifest_sha256,
        "partition": state["setup"]["partition"],
        "region_count": batch["region_count"] if "region_count" in batch else len(region_rows),
        "regions": region_rows,
        "generator_invocation_count": batch["generator_invocation_count"],
        "combined_dxf": _hash_file(root / "batch" / "combined-network.dxf"),
        "combined_layer_counts": counts,
        "batch_manifest": _hash_file(root / "batch" / "batch-manifest.json"),
        "note": (
            "One original multi-outer DXF produced two independent exact-source region layouts. "
            "Per-region native views are exact selected-entity subsets in original world coordinates. "
            "No source substitution, no retry, no tolerance or frozen G0/G1/APP edit."
        ),
    }
    _write_json(root / "summary.json", summary)
    files = sorted(path for path in root.rglob("*") if path.is_file())
    hashes = {str(path.relative_to(root)).replace("\\", "/"): _hash_file(path) for path in files}
    _write_json(root / "SHA256SUMS.json", {"files": hashes})
    return summary


def _run(state: dict) -> dict:
    root = state["root"]
    requests = [item["generate_request"] for item in state["requests"]["requests"]]
    batch = generate_project_regions(
        requests,
        asset_resolver=state["resolver"],
        output_directory=root / "batch",
        native_source_views=state["views"],
    )
    return _finalize(state, batch)


def main() -> None:
    mode = sys.argv[1] if len(sys.argv) > 1 else "preflight"
    root = HERE
    try:
        state = _prepare(root)
        if mode == "preflight":
            _preflight(state)
            print(json.dumps({"stage": "preflight", "status": "PASS"}, ensure_ascii=False))
        elif mode == "run":
            _preflight(state)
            summary = _run(state)
            print(json.dumps({"stage": "run", "status": summary["status"]}, ensure_ascii=False))
        elif mode == "verify":
            batch = json.loads((root / "batch" / "batch-manifest.json").read_text(encoding="utf-8"))
            summary = _finalize(state, batch)
            print(json.dumps({"stage": "verify", "status": summary["status"]}, ensure_ascii=False))
        else:
            raise ValueError("mode must be preflight or run")
    except Exception as exc:
        failure = {
            "task": "G3-G2-27-MULTI-OUTER-DIAGNOSTIC",
            "status": "FAIL",
            "stage": mode,
            "error_code": getattr(exc, "code", type(exc).__name__),
            "error": str(exc),
            "traceback": traceback.format_exc(),
            "production_released": False,
        }
        _write_json(root / "failure.json", failure)
        print(json.dumps(failure, ensure_ascii=False), file=sys.stderr)
        raise


if __name__ == "__main__":
    main()

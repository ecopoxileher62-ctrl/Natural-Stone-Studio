"""Desktop entry to the existing manifest-pinned G2 diagnostic worker."""
from __future__ import annotations

from copy import deepcopy
import json
from pathlib import Path
import sys
from uuid import uuid4

from . import project_store


def engine_path():
    path = Path(__file__).resolve().parents[3] / "research" / "g2_chatgpt"
    if not path.is_dir():
        raise RuntimeError("缺少 G2 核心源码；请使用完整集成分支。")
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))
    return path


def refine_native_preview(draft, raw):
    """Use the same native chord policy as the real project-to-G1 adapter.

    Multi-outer or unsupported inputs retain their preview-only import status;
    the worker still independently reopens and verifies the original bytes.
    """
    engine_path()
    from native_boundary_runtime import _candidate_tolerance_policy
    from source_cad_ingestion import build_source_boundary_payload, SourceCadIngestionError

    policy = _candidate_tolerance_policy()
    try:
        native = build_source_boundary_payload(
            raw, project_id=str(uuid4()), boundary_revision=0,
            tolerance_policy=policy,
            source_units=draft.source_units, unit_scale_to_mm=draft.scale,
            origin_mm=[0.0, 0.0],
        )
    except SourceCadIngestionError as exc:
        if exc.code != "SOURCE_TOPOLOGY_INVALID":
            return False
        return _refine_multi_outer_preview(draft, raw, policy)
    region = native["regions"][0]
    rings = []
    for role, points in [("outer", region["outer_ring"])] + [
        ("hole", points) for points in region["holes"]
    ]:
        xy = [[p[0] / draft.scale, p[1] / draft.scale] for p in points]
        if xy[0] == xy[-1]:
            xy.pop()
        rings.append({"role": role, "points": xy,
                      "source_handles": [], "source_kinds": [], "layers": []})
    draft.rings = rings
    draft.issues = []
    draft.unsupported_entities = []
    return True


def _refine_multi_outer_preview(draft, raw, policy):
    """Refine a drawing with several outer regions using the frozen partitioner.

    The single-region native reader rejects such a drawing. The frozen
    multi-outer partitioner splits it into independent outer regions, each
    with its own exact native entities, and every region keeps the original
    source digest. The preview rings of every region come from that frozen
    boundary, so the project regions match the original CAD exactly.
    """
    engine_path()
    from multi_outer_source import build_multi_outer_boundaries

    try:
        multi = build_multi_outer_boundaries(
            raw, project_id=str(uuid4()), boundary_revision=0,
            tolerance_policy=policy,
            source_units=draft.source_units, unit_scale_to_mm=draft.scale,
        )
    except Exception:
        return False
    rings = []
    for region in multi["regions"]:
        payload = region["boundary_payload"]
        native_region = payload["regions"][0]
        handles = list(region["entity_handles"])
        for role, points in [("outer", native_region["outer_ring"])] + [
            ("hole", points) for points in native_region["holes"]
        ]:
            xy = [[p[0] / draft.scale, p[1] / draft.scale] for p in points]
            if xy and xy[0] == xy[-1]:
                xy.pop()
            rings.append({"role": role, "points": xy,
                          "source_handles": handles,
                          "source_kinds": [], "layers": []})
    if not rings:
        return False
    draft.rings = rings
    draft.issues = []
    draft.unsupported_entities = []
    return True


def _job_progress(directory) -> list:
    """Read the engine's own job events from the run directory.

    The engine writes ``job-messages.jsonl`` with the real progress
    fractions of the one-shot generation. The application shows those
    numbers; it never invents a percentage.
    """
    events = []
    root = Path(directory)
    for path in root.rglob("job-messages.jsonl"):
        try:
            for line in path.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                record = json.loads(line)
                fraction = record.get("fraction")
                if fraction is None:
                    continue
                events.append({
                    "fraction": float(fraction),
                    "stage": record.get("stage") or record.get("event") or "",
                    "message": record.get("message") or "",
                })
        except (OSError, ValueError):
            continue
    events.sort(key=lambda item: item["fraction"])
    return events


class RealDiagnosticEngine:
    adapter_id = "G2-REAL-DIAGNOSTIC"
    verification = "NOT VERIFIED"

    def state_label(self):
        return f"{self.adapter_id} / {self.verification}"

    def generate(self, project, assets, run_directory, *, seed=44):
        root = Path(run_directory).resolve()
        root.mkdir(parents=True, exist_ok=False)
        try:
            engine_path()
            from nssproj_asset_bundle import NSSProjectAssetBundle
            from project_region_generation import generate_enabled_project_regions
            from ezdxf import readfile
            from ezdxf.path import make_path

            # Persist a complete independent input snapshot, never overwrite the
            # user's project or derive the authoritative domain from a preview.
            snapshot = root / "input.nssproj"
            project_store.save_project(deepcopy(project), snapshot, dict(assets))
            with NSSProjectAssetBundle(snapshot) as bundle:
                manifest = generate_enabled_project_regions(
                    bundle, output_directory=root / "result", seed=seed)
            if manifest.get("status") != "PASS_DIAGNOSTIC_SCOPE" or manifest.get("production_released") is not False:
                raise RuntimeError("诊断结果状态不符合当前授权。")
            cad = root / "result" / "combined-network.dxf"
            document = readfile(cad)
            # Display only actual CAD geometry; the preview sampling does not
            # alter the original native CAD entities or the exported DXF.
            paths = []
            for entity in document.modelspace():
                points = [(float(v.x), float(v.y)) for v in make_path(entity).flattening(0.5)]
                if len(points) >= 2:
                    paths.append((entity.dxf.layer, points))
            if not paths:
                raise RuntimeError("实际 CAD 无可显示几何。")
            return {"manifest": manifest, "cad": str(cad), "paths": paths,
                    "snapshot": str(snapshot), "directory": str(root),
                    "progress": _job_progress(root),
                    "seam_deviations": _seam_deviations(root)}
        except Exception as exc:
            details = dict(getattr(exc, "details", {}) or {})
            (root / "app-failure.json").write_text(json.dumps({
                "status": "FAIL", "error_code": getattr(exc, "code", type(exc).__name__),
                "message": str(exc), "production_released": False,
                "details": details,
            }, ensure_ascii=False, indent=2), encoding="utf-8")
            raise


def _seam_deviations(directory) -> list:
    """Collect the shared-seam rule deviations the engine reported."""
    deviations = []
    root = Path(directory)
    for path in root.rglob("run-manifest.json"):
        try:
            manifest = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        for item in manifest.get("shared_seam_deviations") or []:
            deviations.append(item)
    return deviations

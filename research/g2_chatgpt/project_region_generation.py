"""Project-level multi-region execution; each child retains its frozen G1 binding."""
from __future__ import annotations
from hashlib import sha256
from pathlib import Path
from typing import Mapping
import os
import json

import ezdxf
from shapely.geometry import Polygon
from managed_g0_generation_runtime import (
    NATIVE_VIEW_ENV,
    preflight_managed_g0_generation,
)
from g0_generation_runtime import _write_json, G0GenerationRuntimeError
from g2_worker_process_adapter import G2WorkerProcessAdapter, G2WorkerTransportError

OUTER = "0A-景观主线"
JOINT = "OF-填充"


def _hash(path):
    return {"bytes":path.stat().st_size,"sha256":sha256(path.read_bytes()).hexdigest()}


def _prepare(requests, resolver, native_views=None):
    if not 1 <= len(requests) <= 32:
        raise ValueError("Select 1–32 independent diagnostic regions per batch.")
    seen, polygons, prepared = set(), [], []
    project = requests[0]["payload"]["project"]
    for request in requests:
        payload=request["payload"]
        if payload["project"]!=project:
            raise ValueError("All regions must share the project identity, revision and coordinate frame.")
        regions=payload["boundary"]["regions"]
        if len(regions)!=1:
            raise ValueError("Each child must bind one connected source CAD boundary; split multi-outer source remains unsupported.")
        region=regions[0]
        if region["id"] in seen:
            raise ValueError("Duplicate region ID.")
        seen.add(region["id"])
        polygon=Polygon(region["outer_ring"],region["holes"])
        if not polygon.is_valid or polygon.area<=0:
            raise ValueError("Invalid project region.")
        if any(polygon.intersects(other) for other in polygons):
            raise ValueError("Project regions overlap or touch; no shared cross-region seam is inferred.")
        polygons.append(polygon)
        view = None
        if native_views is not None:
            if region["id"] not in native_views:
                raise ValueError("Missing per-region native source view: " + region["id"])
            view = native_views[region["id"]]
        preflight = preflight_managed_g0_generation(request, asset_resolver=resolver, native_view=view)
        prepared.append((request,region,preflight))
    return prepared


def _combined_dxf(root, children):
    doc=ezdxf.new("R2018")
    doc.units=4
    for layer,color in ((OUTER,4),(JOINT,251)):
        doc.layers.new(layer,dxfattribs={"color":color})
    counts={OUTER:0,JOINT:0}
    from ezdxf.lldxf.tagwriter import TagCollector
    def signature(entity):
        # Compare canonical DXF tags: explicit default elevation/extrusion may
        # be omitted by serialization, without changing any native geometry.
        writer=TagCollector(dxfversion='AC1032',optional=False)
        entity.export_dxf(writer)
        return [(t.code,t.value) for t in writer.tags if t.code not in (5,330)]
    expected_geometry=[]
    for request,folder,result in children:
        source=ezdxf.readfile(folder/"g0-network.dxf")
        matrix=request["payload"]["boundary"]["source_to_project_transform"]["matrix_3x3"]
        dx,dy=matrix[0][2],matrix[1][2]
        for entity in source.modelspace():
            if entity.dxf.layer not in counts:
                raise ValueError("Unexpected entity in native result DXF.")
            # Original native DXF is in source world coordinates, not G0 local.
            moved=entity.copy()
            moved.translate(dx,dy,0)
            expected_geometry.append(signature(moved))
            doc.modelspace().add_foreign_entity(moved,copy=False)
            counts[entity.dxf.layer]+=1
    expected=sum(len(r["geometry"]["seams"]) for _,_,r in children)
    if counts[JOINT]!=expected:
        raise ValueError("Combined DXF shared seam count mismatch.")
    target=root/"combined-network.dxf"
    temporary=root/"combined-network.partial.dxf"
    doc.saveas(temporary)
    read=ezdxf.readfile(temporary)
    actual={layer:sum(e.dxf.layer==layer for e in read.modelspace()) for layer in counts}
    # Preserve every translated native entity and shared seam through serialization.
    if actual!=counts or len(read.modelspace())!=sum(counts.values()) or read.units!=4 or [signature(e) for e in read.modelspace()]!=expected_geometry:
        raise ValueError("Combined DXF serialization failed.")
    temporary.replace(target)
    return counts


def generate_project_regions(requests, *, asset_resolver, output_directory, native_source_views: Mapping[str, Path | str] | None = None):
    """Run independent regions serially; no complete batch without every child.
    
    G1 binds one original asset/style/stock per result. The batch index is
    deliberately not a synthetic G1 envelope. CAD is composed in the common
    project frame; each child's original native output and G1 remain intact.
    """
    root=Path(output_directory).resolve()
    root.mkdir(parents=True,exist_ok=True)
    if any(root.iterdir()):
        raise ValueError("Batch output directory must be empty.")
    requests=list(requests)
    _write_json(root/"batch-requests.json",requests)
    native_views={}
    if native_source_views is not None:
        for region_id,value in native_source_views.items():
            path=Path(value).absolute()
            if path.is_symlink() or not path.is_file():
                raise ValueError("native source view must be a regular non-symlink file")
            payload=path.read_bytes()
            native_views[str(region_id)]={"path":str(path),"bytes":len(payload),"sha256":sha256(payload).hexdigest()}
        _write_json(root/"native-source-views.json",native_views)
    children=[]
    invocation_count=0
    invocation_count_complete=True
    stage="preflight"
    try:
        prepared=_prepare(requests,asset_resolver,native_source_views)
        if native_source_views is not None:
            prepared_ids={region["id"] for _,region,_ in prepared}
            missing=sorted(prepared_ids-set(native_views))
            if missing:
                raise ValueError("Missing per-region native source view: "+",".join(missing))
            extra=sorted(set(native_views)-prepared_ids)
            if extra:
                raise ValueError("Unexpected per-region native source view: "+",".join(extra))
        stage="generate"
        for i,(request,region,_) in enumerate(prepared):
            folder=root/f"region-{i+1:03d}"
            try:
                # G0 report conversion imports a locked classifier that requires
                # a fresh interpreter, as does the native generator itself.
                env=dict(os.environ)
                env["NSS_G2_GENERIC_OUTPUT_DIR"]=str(folder)
                env.pop(NATIVE_VIEW_ENV,None)
                if native_source_views is not None:
                    env[NATIVE_VIEW_ENV]=Path(native_views[region["id"]]["path"]).as_posix()
                # The worker process must outlive the generator attempt that
                # runs inside it, otherwise the parent kills a worker that is
                # still producing real geometry.
                deadline_seconds = int(
                    request.get("payload", {}).get("execution", {}).get("deadline_seconds", 900))
                adapter=G2WorkerProcessAdapter(environment=env,
                    timeout_seconds=float(deadline_seconds) + 120.0,
                    asset_root=asset_resolver.root,asset_manifest_sha256=asset_resolver.manifest_sha256)
                terminal=adapter.generate(request)
                if terminal["status"]!="completed":
                    error=terminal.get("error",{})
                    raise G0GenerationRuntimeError(error.get("code","REGION_WORKER_FAILED"),
                        error.get("message","Region worker failed."),error.get("details",{}))
                result=terminal["payload"]
                evidence=json.loads((folder/"run-manifest.json").read_text(encoding="utf-8"))
            except G0GenerationRuntimeError as exc:
                if "generator_invocation_count" not in exc.details:
                    invocation_count_complete=False
                invocation_count+=int(exc.details.get("generator_invocation_count",0))
                raise
            except (G2WorkerTransportError, OSError, ValueError, KeyError):
                invocation_count_complete=False
                raise
            invocation_count+=evidence["generator_invocation_count"]
            if evidence["production_released"] or any(f["region_id"]!=region["id"] for f in result["geometry"]["faces"]):
                raise ValueError("Unexpected child result region or release status.")
            children.append((request,folder,result))
        stage="compose"
        return _compose_completed_children(root,children,invocation_count)
    except Exception as exc:
        # Do not expose a combined result if any child or composition failed.
        (root/"combined-network.dxf").unlink(missing_ok=True)
        _write_json(root/"batch-failure.json",{"task":"G2-26","status":"FAIL","stage":stage,
            "error_code":getattr(exc,"code",type(exc).__name__),"error":str(exc),
            "completed_children":len(children),"generator_invocation_count":invocation_count,"generator_invocation_count_complete":invocation_count_complete,
            "production_released":False})
        raise


def generate_enabled_project_regions(bundle, *, output_directory, region_ids=None, seed=43):
    """Entry point for a verified .nssproj; default selects all enabled regions."""
    from project_g1_request_adapter import build_project_requests
    if bundle.project is None:
        raise ValueError("Open the verified project bundle first.")
    if region_ids is None:
        region_ids=[r["region_id"] for r in bundle.project["regions"] if r.get("enabled") is True]
    ids=list(region_ids)
    if not ids or len(set(ids))!=len(ids):
        raise ValueError("Select nonempty unique enabled project regions.")
    # A drawing with several disjoint outer regions needs one exact
    # selected-entity native view per region, so the worker reopens only
    # the entities of its own region while the G1 boundary stays bound to
    # the original source digest. The views live beside the batch output,
    # not inside it, because the batch output directory must stay empty.
    views_root=Path(output_directory).resolve().parent/"native-source-views"
    requests=[]
    native_views={}
    for rid in ids:
        built=build_project_requests(bundle,rid,seed=seed,native_view_directory=views_root)
        requests.append(built["generation_request"])
        view=built.get("native_view_path")
        if view:
            native_views[built["native_view_region_id"]]=view
    return generate_project_regions(
        requests, asset_resolver=bundle.asset_resolver(),
        output_directory=output_directory,
        native_source_views=native_views or None)


def _compose_completed_children(root, children, invocation_count):
    """Compose already completed, independently bound children; no generation."""
    for kind in ("nodes","seams","faces","boundary_segments"):
        ids=[row["id"] for _,_,r in children for row in r["geometry"][kind]]
        if len(set(ids))!=len(ids):
            raise ValueError("Cross-region object ID collision: "+kind)
    counts=_combined_dxf(root,children)
    rows=[]
    for request,folder,result in children:
        geom=result["geometry"]
        rows.append({"region_id":request["payload"]["boundary"]["regions"][0]["id"],
            "request_sha256":request["request_sha256"],"source_asset_sha256":request["payload"]["boundary"]["source_asset_sha256"],
            "style_profile_id":request["payload"]["style"]["profile_id"],"seed":request["payload"]["parameters"]["seed"],
            "faces":len(geom["faces"]),"seams":len(geom["seams"]),"area_mm2":sum(f["area_mm2"] for f in geom["faces"]),
            "result_envelope":str((folder/"g1-result-envelope.json").relative_to(root)),
            "manifest":str((folder/"run-manifest.json").relative_to(root)),
            "result_hash":_hash(folder/"g1-result-envelope.json")})
    manifest={"task":"G2-26","status":"PASS_DIAGNOSTIC_SCOPE","production_released":False,"generator_invocation_count":invocation_count,
        "regions":rows,"faces":sum(r["faces"] for r in rows),"seams":sum(r["seams"] for r in rows),
        "area_mm2":sum(r["area_mm2"] for r in rows),"combined_dxf":_hash(root/"combined-network.dxf"),"layer_counts":counts,
        "batch_request_file":_hash(root/"batch-requests.json"),
        "native_source_views":_hash(root/"native-source-views.json") if (root/"native-source-views.json").is_file() else None}
    _write_json(root/"batch-manifest.json",manifest)
    return manifest

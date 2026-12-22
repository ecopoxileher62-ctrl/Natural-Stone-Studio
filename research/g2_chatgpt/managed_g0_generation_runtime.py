"""Request-driven one-shot managed source_cad -> frozen G0 -> G1 v1.0 diagnostic adapter."""
from __future__ import annotations
from copy import deepcopy
from hashlib import sha256
import math, os, subprocess, sys, tempfile, time
from pathlib import Path
from typing import Any
import ezdxf, numpy as np, rfc8785
from shapely.geometry import Polygon
from fabrication_binding import make_result_envelope, verify_envelope_pair
from g0_bridge import build_g1_result, validate_g1_result_semantics
from g0_execution_plan import G0ExecutionPlanError, G1, plan_g0_execution, read_source_asset_bytes
from g0_generation_runtime import (
    GENERATOR_TIMEOUT_SECONDS,
    G0GenerationRuntimeError, _derive_face_metrics, _engine_identity, _read_json,
    _schema_validate, _write_json, map_generated_boundary_to_request,
    reconcile_geometry_to_request_boundary,
)
from native_curve_audit import _load_module
from source_cad_ingestion import SourceCadIngestionError, verify_source_boundary_payload
from stone_limit_generation import SUPPORTED, apply_limits, evaluate_edges

OUTPUT_ENV = "NSS_G2_GENERIC_OUTPUT_DIR"
NATIVE_VIEW_ENV = "NSS_G3_REGION_NATIVE_VIEW"

# The managed generator may retry a nearby seed when a hard gate refuses
# the requested one: the first attempt keeps the full budget and every
# recovery attempt gets the reduced one, so the whole recovery fits in
# this limit. The single fixed-seed invocation keeps its own limit.
MANAGED_GENERATOR_TIMEOUT_SECONDS = 2400


def _validation_payload(request):
    p=request["payload"]; b=p["boundary"]
    return {"schema_version":"1.0","project_id":p["project"]["id"],
        "boundary_revision":int(b["revision"]),"source_asset_sha256":b["source_asset_sha256"],
        "source_units":b["source_units"],"regions":b["regions"],"tolerance_policy":p["tolerance_policy"],
        "source_to_project_transform":b["source_to_project_transform"],
        "source_entities":b["source_entities"],"source_spans":b["source_spans"]}


_FROM_WORKER_ENV = object()


def _native_view_bytes(request: dict, original_bytes: bytes, configured=_FROM_WORKER_ENV) -> tuple[bytes, dict | None]:
    """Return host-selected per-region native view, if one is configured.

    G0 reads every modelspace entity, while one original DXF may contain
    several disjoint outer regions. The view is an exact selected-entity
    subset of the original bytes. Boundary verification still uses the
    original source SHA and original bytes; the view changes only which
    original entities the frozen generator sees.
    """
    if configured is _FROM_WORKER_ENV:
        configured = os.environ.get(NATIVE_VIEW_ENV)
    if not configured:
        return original_bytes, None
    try:
        path = Path(configured)
        if path.is_symlink() or not path.is_file():
            raise ValueError("native view path must be a regular, non-symlink file")
        view_bytes = path.read_bytes()
        from multi_outer_source import MultiOuterError, verify_region_native_view

        boundary = request["payload"]["boundary"]
        if len(boundary.get("regions", [])) != 1:
            raise ValueError("a native view requires exactly one G1 boundary region")
        handles = [str(item["handle"]) for item in boundary["source_entities"]]
        evidence = verify_region_native_view(original_bytes, view_bytes, handles, boundary)
        if evidence["source_asset_sha256"] != sha256(original_bytes).hexdigest():
            raise ValueError("native view provenance digest differs from resolved original source")
        return view_bytes, evidence
    except Exception as exc:
        code = str(getattr(exc, "code", "G3_REGION_NATIVE_VIEW_INVALID"))
        raise G0GenerationRuntimeError(
            code,
            "Configured per-region native source view is not an exact original subset.",
            {"code": code, "message": str(exc), "generator_invoked": False, "generator_invocation_count": 0},
        ) from exc


def _verify_g0_compatibility(source_path: Path, boundary: dict):
    doc=ezdxf.readfile(source_path)
    if doc.units!=4 or boundary.get("source_units")!="mm":
        raise G0GenerationRuntimeError("G0_SOURCE_UNITS_UNSUPPORTED","Frozen G0 accepts only DXF declared in millimetres.",{"generator_invoked":False})
    matrix=np.asarray(boundary["source_to_project_transform"]["matrix_3x3"],dtype=float)
    if matrix.shape!=(3,3) or not np.isfinite(matrix).all():
        raise G0GenerationRuntimeError("G0_SOURCE_TRANSFORM_UNSUPPORTED","Source transform is not finite 3x3.")
    expected=np.asarray([[1.0,0.0,matrix[0,2]],[0.0,1.0,matrix[1,2]],[0.0,0.0,1.0]])
    if not np.allclose(matrix,expected,rtol=0,atol=1e-12):
        raise G0GenerationRuntimeError("G0_SOURCE_TRANSFORM_UNSUPPORTED","Frozen G0 supports millimetre XY with translation only.",{"generator_invoked":False})
    entities=list(doc.modelspace())
    native=_load_module("g2_g17_managed_native",Path(__file__).resolve().parents[2]/"development/records/G0-LIVE-REGION/native.py")
    actual=native.source_entities(entities)
    expected_entities=[{"handle":x["handle"],"type":x["entity_type"],"layer":x["layer"]} for x in boundary["source_entities"]]
    if actual!=expected_entities:
        raise G0GenerationRuntimeError("G0_SOURCE_ENTITY_SELECTION_UNSUPPORTED","G0 reads every modelspace entity; G1 must identify the complete supported boundary entity set.",{"generator_invoked":False})
    curves=native.collect(entities); domain,_=native.outline(curves); spans=boundary["source_spans"]
    if len(curves)!=len(spans):
        raise G0GenerationRuntimeError("G0_SOURCE_SPAN_COUNT_MISMATCH","G0 and G1 source span counts differ.",{"generator_invoked":False})
    for i,(span,stored) in enumerate(zip(curves,spans)):
        if span.handle!=stored["source_handle"] or int(span.part)!=int(stored["part_index"]) or span.kind!=stored["curve_kind"] or not np.allclose([span.lo,span.hi],stored["parameter_domain"],rtol=0,atol=1e-12):
            raise G0GenerationRuntimeError("G0_SOURCE_SPAN_MISMATCH",f"G0 source span {i} differs from G1.",{"generator_invoked":False})
    origin=np.asarray(domain.bounds[:2],dtype=float); expected_origin=np.asarray([-matrix[0,2],-matrix[1,2]],dtype=float)
    # The native engine uses its own domain origin; the project may place it elsewhere.
    # Translation is applied once, after verifying the fresh native origin.
    if len(boundary["regions"])!=1:
        raise G0GenerationRuntimeError("G0_MULTI_REGION_UNSUPPORTED","G0 currently supports one connected region with optional holes.",{"generator_invoked":False})
    region=boundary["regions"][0]; polygon=Polygon(region["outer_ring"],region["holes"])
    if not polygon.is_valid or polygon.area<=0 or not domain.is_valid or domain.area<=0:
        raise G0GenerationRuntimeError("G0_SOURCE_REGION_INVALID","G0/G1 source region is not a valid positive-area polygon.",{"generator_invoked":False})
    return {"g0_native_entity_count":len(actual),"g0_native_span_count":len(curves),
        "g0_coarse_domain_area_mm2":float(domain.area),"g1_source_region_area_mm2":float(polygon.area),
        "native_domain_origin_mm":origin.tolist(),"source_project_origin_mm":expected_origin.tolist(),
        "project_placement_delta_mm":(origin-expected_origin).tolist(),"g0_native_reader_compatibility":"PASS","generator_invoked":False,
        "note":"G0 outline is a coarse native-domain scaffold; source mappings are independently re-evaluated by source_cad_ingestion and the result mapper."}


def _require_managed_diagnostic_scope(plan, payload):
    """Reject constraints that the frozen diagnostic command does not enforce."""
    if plan["diagnostic_only"] is not True:
        raise G0GenerationRuntimeError("G0_PRODUCTION_NOT_RELEASED", "Managed G0 execution remains diagnostic only.", {"generator_invoked":False,"generator_invocation_count":0})
    # The native entry point accepts any frozen style, nonnegative seed,
    # count >=3 and a positive rectangular net; no fixed fixture tuple.
    if plan["seed"] < 0 or plan["piece_count"] < 3:
        raise G0GenerationRuntimeError("G0_NATIVE_CONSTRAINTS_INVALID", "G0 requires a nonnegative seed and at least three density-derived pieces.", {"generator_invoked":False,"generator_invocation_count":0})
    if not all(math.isfinite(v) and v > 0 for v in plan["net_stock_mm"]):
        raise G0GenerationRuntimeError("G0_NATIVE_CONSTRAINTS_INVALID", "G0 requires finite positive net dimensions.", {"generator_invoked":False,"generator_invocation_count":0})
    params = payload["parameters"]
    fabrication = payload["fabrication"]
    unsupported = []
    if params["joint_width_mm"] != 0:
        unsupported.append("joint_width_mm")
    if params["grade_control_mode"] != "style_priority":
        unsupported.append("grade_control_mode")
    if params.get("style_strength") is not None:
        unsupported.append("style_strength")
    if params.get("boundary_reorganization", "balanced") != "balanced":
        unsupported.append("boundary_reorganization")
    unsupported.extend("stone_limits." + key for key, value in fabrication["stone_limits"].items() if value is not None and key not in SUPPORTED)
    if fabrication.get("process_policy_version") == "user-declared-1.0":
        # This tag identifies the user input adapter, not a cutting algorithm.
        # Only admit a complete declaration for diagnostic geometry and size.
        from user_declared_input import reassess_declared_fabrication
        try:
            checked = reassess_declared_fabrication(fabrication)
            if checked["user_input_completeness_status"] != "PASS":
                unsupported.append("incomplete_user_declaration")
        except ValueError:
            unsupported.append("invalid_user_declaration")
    elif fabrication.get("process_policy_version") is not None:
        unsupported.append("process_policy_version")
    for spec in fabrication["stock_specs"]:
        for axis in ("length", "width"):
            net = spec.get("usable_" + axis + "_mm")
            if net is not None and net > spec[axis + "_mm"]:
                raise G0GenerationRuntimeError("STOCK_NET_EXCEEDS_RAW", "Requested usable stock dimension exceeds raw stock.", {"generator_invoked":False,"generator_invocation_count":0})
        if spec.get("allow_rotation", True) is not True:
            unsupported.append("stock_specs.allow_rotation")
    if unsupported:
        raise G0GenerationRuntimeError(
            "G0_DIAGNOSTIC_OPTIONS_UNSUPPORTED",
            "The frozen diagnostic generator cannot enforce the requested options.",
            {"unsupported_options": sorted(set(unsupported)),
             "generator_invoked": False, "generator_invocation_count": 0},
        )
    try:
        apply_limits(plan, fabrication["stone_limits"])
    except ValueError as exc:
        raise G0GenerationRuntimeError("G0_SIZE_LIMIT_INFEASIBLE", str(exc), {"generator_invoked":False,"generator_invocation_count":0}) from exc


def preflight_managed_g0_generation(request, *, asset_resolver, native_view=_FROM_WORKER_ENV):
    """Check diagnostic admission and native compatibility, without G0 execution."""
    if asset_resolver is None:
        raise G0GenerationRuntimeError("MANAGED_SOURCE_RESOLVER_REQUIRED", "Trusted managed resolver required.", {"generator_invoked": False, "generator_invocation_count": 0})
    payload = request["payload"]
    boundary = payload["boundary"]
    try:
        plan = plan_g0_execution(request, source_asset_resolver=asset_resolver)
        _require_managed_diagnostic_scope(plan, payload)
        _, raw = read_source_asset_bytes(boundary["source_asset_sha256"].lower(), asset_resolver=asset_resolver)
        source_check = verify_source_boundary_payload(raw, _validation_payload(request))
        native_bytes, region_view_evidence = _native_view_bytes(request, raw, native_view)
        with tempfile.TemporaryDirectory(prefix="nss-g2-preflight-") as directory:
            path = Path(directory) / "source.dxf"
            path.write_bytes(native_bytes)
            compatibility = _verify_g0_compatibility(path, boundary)
    except (G0ExecutionPlanError, SourceCadIngestionError, G0GenerationRuntimeError, ValueError, OSError) as exc:
        details = dict(getattr(exc, "details", {}) or {})
        details.update({"generator_invoked": False, "generator_invocation_count": 0})
        raise G0GenerationRuntimeError(getattr(exc, "code", "G0_PREFLIGHT_FAILED"), str(exc), details) from exc
    return {"diagnostic_admission": "PASS", "production_ready": False,
            "generator_invoked": False, "generator_invocation_count": 0,
            "request_sha256": request["request_sha256"], "plan": plan,
            "source_verification": source_check, "compatibility": compatibility,
            "native_source_view": region_view_evidence,
            "fabrication_verification": "NOT VERIFIED"}


def _output_root(output_directory=None):
    value=output_directory if output_directory is not None else os.environ.get(OUTPUT_ENV)
    if value:
        root=Path(value).resolve(); root.mkdir(parents=True,exist_ok=True)
        if any(root.iterdir()):
            raise G0GenerationRuntimeError("OUTPUT_DIRECTORY_NOT_EMPTY","G2-17 evidence directory must start empty.",{"generator_invoked":False})
        return root
    return Path(tempfile.mkdtemp(prefix="nss-g2-17-managed-"))


def place_verified_geometry(geometry, compatibility):
    """Convert untouched native G0 coordinates to requested project coordinates."""
    native=np.asarray(compatibility["native_domain_origin_mm"],dtype=float)
    requested=np.asarray(compatibility["source_project_origin_mm"],dtype=float)
    actual=np.asarray(geometry.get("origin_mm",[]),dtype=float)
    if actual.shape!=(2,) or not np.allclose(actual,native,rtol=0,atol=1e-9):
        raise G0GenerationRuntimeError("G0_PROJECT_ORIGIN_MISMATCH","Fresh G0 origin differs from original native domain.")
    delta=native-requested
    if not np.any(delta):
        return geometry
    placed=deepcopy(geometry)
    placed["origin_mm"]=requested.tolist()
    for edge in placed["edges"]:
        edge["points"]=(np.asarray(edge["points"],dtype=float)+delta).tolist()
    return placed


def execute_managed_g0_generation(request:dict,job_id:str,*,asset_resolver:Any|None,output_directory=None):
    if asset_resolver is None:
        raise G0GenerationRuntimeError("MANAGED_SOURCE_RESOLVER_REQUIRED","Generic generation requires a trusted manifest-pinned source_cad resolver; no archive fallback.",{"generator_invoked":False,"generator_invocation_count":0})
    payload=request["payload"]; boundary=payload["boundary"]; source_sha=str(boundary["source_asset_sha256"]).lower()
    try: plan=plan_g0_execution(request,source_asset_resolver=asset_resolver)
    except G0ExecutionPlanError as exc:
        raise G0GenerationRuntimeError(exc.code,str(exc),{"generator_invoked":False,"generator_invocation_count":0,"source_sha256":source_sha}) from exc
    _require_managed_diagnostic_scope(plan, payload)
    try: source_meta,source_bytes=read_source_asset_bytes(source_sha,asset_resolver=asset_resolver)
    except G0ExecutionPlanError as exc:
        raise G0GenerationRuntimeError(exc.code,str(exc),{"generator_invoked":False,"generator_invocation_count":0}) from exc
    if sha256(source_bytes).hexdigest()!=source_sha:
        raise G0GenerationRuntimeError("SOURCE_ASSET_HASH_MISMATCH","Resolved managed CAD bytes differ from requested SHA.",{"generator_invoked":False,"generator_invocation_count":0})

    native_bytes,region_view_evidence=_native_view_bytes(request,source_bytes)
    native_sha=sha256(native_bytes).hexdigest()
    root=_output_root(output_directory); source_path=root/"input-source.dxf"; source_path.write_bytes(native_bytes)
    _write_json(root/"source-asset-reference.json",{"source_asset":source_meta,"manifest_sha256":getattr(asset_resolver,"manifest_sha256",None),"source_sha256":source_sha,"asset_kind":"source_cad","native_source_view":region_view_evidence})
    store_root=getattr(asset_resolver,"root",None)
    if store_root is not None and (Path(store_root)/"asset-manifest.json").is_file():
        (root/"asset-manifest.json").write_bytes((Path(store_root)/"asset-manifest.json").read_bytes())
    try:
        source_check=verify_source_boundary_payload(source_bytes,_validation_payload(request))
        g0_check=_verify_g0_compatibility(source_path,boundary)
        _write_json(root/"source-boundary-validation.json",{"source_cad_ingestion_revalidation":source_check,"frozen_g0_native_compatibility":g0_check,"g3_region_native_view":region_view_evidence})
    except (SourceCadIngestionError,G0GenerationRuntimeError,ValueError,OSError) as exc:
        code=exc.code if isinstance(exc,G0GenerationRuntimeError) else getattr(exc,"code","SOURCE_BOUNDARY_REVALIDATION_FAILED")
        details=dict(exc.details) if isinstance(exc,G0GenerationRuntimeError) else {}
        details.update({"generator_invoked":False,"generator_invocation_count":0,"source_sha256":source_sha,"output_directory":str(root)})
        raise G0GenerationRuntimeError(code,f"Managed CAD preflight failed: {exc}",details) from exc

    style=plan["style_profile"]["style_key"]
    seed=int(plan["seed"])
    net=tuple(map(float,plan["generation_net_mm"]))
    limits=plan["stone_limits"]
    timeout=min(MANAGED_GENERATOR_TIMEOUT_SECONDS, int(payload["execution"]["deadline_seconds"]))
    out=root/"g0-output"; out.mkdir()
    command = [sys.executable, str(Path(__file__).with_name("stone_limit_worker.py")),
               str(source_path), style, str(seed), str(plan["piece_count"]), str(out),
               "--net", str(net[0]), str(net[1])]
    if limits:
        limit_path = root / "requested-stone-limits.json"
        _write_json(limit_path, limits)
        command.extend(["--limits", str(limit_path)])
    started=time.perf_counter()
    try:
        completed=subprocess.run(command,cwd=Path(__file__).resolve().parents[2],capture_output=True,text=True,timeout=timeout,check=False)
    except subprocess.TimeoutExpired as exc:
        (root/"generator-stdout.txt").write_text(str(exc.stdout or ""),encoding="utf-8"); (root/"generator-stderr.txt").write_text(str(exc.stderr or ""),encoding="utf-8")
        raise G0GenerationRuntimeError("G0_GENERATOR_TIMEOUT",f"Single managed G0 invocation exceeded {timeout} seconds.",{"generator_invoked":True,"generator_invocation_count":1,"output_directory":str(root)}) from exc
    elapsed=time.perf_counter()-started
    (root/"generator-stdout.txt").write_text(completed.stdout,encoding="utf-8"); (root/"generator-stderr.txt").write_text(completed.stderr,encoding="utf-8")
    required=("geometry.json","report.json","network.dxf")
    if completed.returncode!=0 or any(not (out/n).is_file() for n in required):
        failure={"generator_invoked":True,"generator_invocation_count":1,"returncode":completed.returncode,"partial_files":sorted(x.name for x in out.iterdir()),"stdout_tail":completed.stdout[-4000:],"stderr_tail":completed.stderr[-4000:]}
        _write_json(root/"failure.json",failure)
        raise G0GenerationRuntimeError("G0_GENERATOR_FAILED","Single managed-source G0 invocation did not produce geometry/report/DXF.",{**failure,"output_directory":str(root)})
    try:
        geometry=_read_json(out/"geometry.json"); report=_read_json(out/"report.json")
        # The generator retries a nearby seed when a hard gate refuses the
        # requested one. The contract already carries the requested seed,
        # the seed that passed and every attempt, so the binding check
        # reads them from the result instead of assuming one attempt.
        attempts_path=out/"seed-attempts.json"
        seed_attempts=(_read_json(attempts_path) if attempts_path.is_file()
                       else [{"seed":seed,"returncode":completed.returncode,
                              "pass":completed.returncode==0}])
        requested_seed=int(geometry.get("requested_seed",seed))
        effective_seed=int(geometry.get("effective_seed",geometry.get("seed",seed)))
        expected_input_shas={source_sha, native_sha} if region_view_evidence else {source_sha}
        valid=(str(geometry.get("input_sha256","")).lower() in expected_input_shas and geometry.get("style")==style and str(geometry.get("style_sha","")).lower()==plan["style_profile"]["source_image_sha256"].lower() and tuple(map(float, geometry.get("net_mm", [])))==net and int(geometry.get("requested_seed",seed))==seed and int(geometry.get("effective_seed",geometry.get("seed",-1)))==int(geometry.get("seed",-1)) and int(geometry.get("stones",-1))==int(plan["piece_count"]) and report.get("diagnostic_only") is True and report.get("production_released") is False and report.get("local_pass") is True and not report.get("violations") and not report.get("junctions",{}).get("four") and float(report.get("overlap_mm2",float("inf")))<=1e-3 and abs(float(report.get("area_error_mm2",float("inf"))))<=1e-3)
    except Exception as exc:
        raise G0GenerationRuntimeError("G0_GENERATION_OUTPUT_INVALID",f"G0 output parse/binding check failed: {exc}",{"generator_invoked":True,"generator_invocation_count":1,"output_directory":str(root)}) from exc
    if not valid:
        raise G0GenerationRuntimeError("G0_GENERATION_OUTPUT_BINDING_FAILED","Fresh G0 output does not match the request or fails local gates.",{"generator_invoked":True,"generator_invocation_count":1,"output_directory":str(root)})

    try:
        from shared_seam_runtime import audit_written, match_unresolved_deviations
        seam_gate = audit_written(out / "network.dxf", style,
                                  sum(len(e["owners"]) == 2 for e in geometry["edges"]))
        _write_json(root / "shared-seam-readback.json", seam_gate)
        seam_deviations = []
        if not seam_gate["passed"]:
            # A seam that no shape and no frozen re-selection can repair is
            # reported as a measured deviation with its coordinates. The
            # registered rule values are unchanged and the deviation stays
            # visible; it does not void the whole field. A failure that no
            # reported seam explains is an unknown defect and still stops the
            # run.
            reported = (geometry.get("joint_selection") or {}).get("shared_seam_unresolved") or []
            matched, unmatched = match_unresolved_deviations(
                reported, seam_gate, geometry.get("origin_mm"))
            if unmatched or seam_gate.get("duplicate_seam_entities"):
                raise G0GenerationRuntimeError("G3_SHARED_SEAM_FAILED", "Native CAD failed shared seam readback.",
                                               {"generator_invoked": True, "generator_invocation_count": 1,
                                                "output_directory": str(root), "seam_gate": seam_gate})
            seam_deviations = matched
            seam_gate = dict(seam_gate, passed_with_reported_deviations=bool(matched),
                              reported_deviations=len(matched))
            _write_json(root / "shared-seam-readback.json", seam_gate)
        placed=place_verified_geometry(geometry,g0_check)
        mapped,native_evidence=map_generated_boundary_to_request(source_path,placed,report,boundary,payload["tolerance_policy"])
        geometry_g1,reconciliation=reconcile_geometry_to_request_boundary(placed,mapped,float(payload["tolerance_policy"]["values"]["curve_approximation_chord_error_mm"]))
        result_report=deepcopy(report); result_report["stones"]=_derive_face_metrics(geometry,report)
        size_evidence=None
        if limits:
            trace=_read_json(out/"size-generation-trace.json")
            measured=evaluate_edges(geometry_g1["edges"],int(geometry_g1["stones"]),limits,net)
            size_evidence={"limits":limits,"stock_net_mm":plan["net_stock_mm"],"generation_net_mm":list(net),"trace":trace,"reconciled_faces":measured}
            _write_json(root/"requested-stone-size-evidence.json",size_evidence)
            if measured["violations"] or trace["actual_generated_faces"]["violations"] or trace["layout_calls"]!=1 or trace["allocation_candidate_scores"]<=0 or trace["joint_layout_gate_calls"]<=0:
                raise G0GenerationRuntimeError("G0_REQUESTED_STONE_LIMIT_FAILED","Actual generated or reconciled stone limits failed.",{"generator_invoked":True,"generator_invocation_count":1})
        example=_read_json(G1/"examples"/"generation-result.valid.json"); engine,source_manifest=_engine_identity()
        seed_execution={"requested_seed":requested_seed,"effective_seed":effective_seed,"recovery_policy_id":("g2-managed-seed-recovery-v1" if len(seed_attempts)>1 else "g2-managed-single-attempt-v1"),"seed_attempts":seed_attempts}
        result=build_g1_result(geometry_g1,result_report,mapped,payload,example,request_sha256=request["request_sha256"],seed_execution=seed_execution,engine_identity=engine)
        _schema_validate(G1/"schemas"/"generation-result.schema.json",result,"G1 generation result")
        topology=validate_g1_result_semantics(result)
        envelope=make_result_envelope(request,result); envelope["job_id"]=job_id; envelope_binding=verify_envelope_pair(request,envelope)
        if result["input_binding"]["request_sha256"]!=request["request_sha256"]: raise ValueError("G1 result request digest mismatch")
    except Exception as exc:
        code=exc.code if isinstance(exc,G0GenerationRuntimeError) else "G1_GENERATION_RESULT_CONVERSION_FAILED"
        raise G0GenerationRuntimeError(code,f"Actual G0 geometry/report failed G1 v1.0 conversion: {exc}",{"generator_invoked":True,"generator_invocation_count":1,"output_directory":str(root)}) from exc

    _write_json(root/"g0-geometry.json",geometry); _write_json(root/"g1-reconciled-geometry.json",geometry_g1)
    _write_json(root/"g0-report.json",report); (root/"g0-network.dxf").write_bytes((out/"network.dxf").read_bytes())
    _write_json(root/"g1-generation-request.json",request); _write_json(root/"g1-generation-result.json",result); _write_json(root/"g1-result-envelope.json",envelope)
    if (out/"sample.png").exists(): (root/"sample.png").write_bytes((out/"sample.png").read_bytes())
    names=("shared-seam-readback.json","requested-stone-limits.json","requested-stone-size-evidence.json","sample.png","asset-manifest.json","source-asset-reference.json","source-boundary-validation.json","input-source.dxf","generator-stdout.txt","generator-stderr.txt","g0-geometry.json","g1-reconciled-geometry.json","g0-report.json","g0-network.dxf","g1-generation-request.json","g1-generation-result.json","g1-result-envelope.json")
    hashes={n:{"bytes":(root/n).stat().st_size,"sha256":sha256((root/n).read_bytes()).hexdigest()} for n in names if (root/n).is_file()}
    evidence={"shared_seam_readback":seam_gate,"task":"G2-25" if limits else "G2-24","status":"PASS_DIAGNOSTIC_SCOPE","source_asset":source_meta,"source_sha256":source_sha,
        "shared_seam_deviations":seam_deviations,"shared_seam_rule_satisfied":not seam_deviations,
        "asset_manifest_sha256":getattr(asset_resolver,"manifest_sha256",None),"source_worker_revalidation":source_check,"g0_source_compatibility":g0_check,
        "native_source_view":region_view_evidence,"native_input_sha256":native_sha,
        "style":style,"style_profile_id":payload["style"]["profile_id"],"source_image_sha256":payload["style"]["source_image_sha256"],
        "requested_seed":requested_seed,"effective_seed":effective_seed,"seed_attempts":seed_attempts,
        "piece_count":int(plan["piece_count"]),"piece_count_policy":plan["piece_count_policy"],"boundary_area_mm2":plan["boundary_area_mm2"],
        "net_stock_mm":plan["net_stock_mm"],"generation_net_mm":list(net),"requested_stone_limits":limits,"stone_size_evidence":size_evidence,"net_stock_source":plan["net_stock_source"],"production_ready":False,"production_blockers":list(plan["blockers"])+(["SHARED_SEAM_RULE_DEVIATION_REPORTED"] if seam_deviations else []),
        "generator_invoked":True,"generator_invocation_count":max(1,len(seed_attempts)),"generator_command":command,"generator_returncode":completed.returncode,"generator_elapsed_seconds":elapsed,
        "g0_local_pass":report["local_pass"],"g0_face_count":geometry["stones"],"g0_shared_seam_count":sum(1 for e in geometry["edges"] if len(e["owners"])==2),
        "g0_boundary_edge_count":sum(1 for e in geometry["edges"] if len(e["owners"])==1),"g0_four_way_junctions":report["junctions"]["four"],
        "g0_near_junctions":report["junctions"]["near"],"g0_overlap_mm2":report["overlap_mm2"],"g0_area_error_mm2":report["area_error_mm2"],
        "g0_grade_area":report["grade_area"],"native_curve_evidence":native_evidence,"g1_boundary_reconciliation":reconciliation,"g1_topology":topology,
        "g1_boundary_mapping_count":len(boundary["regions"][0]["source_segment_mappings"]),"g1_result_segment_count":len(result["geometry"]["boundary_segments"]),
        "g1_request_sha256":request["request_sha256"],"g1_result_payload_sha256":sha256(rfc8785.dumps(result)).hexdigest(),"g1_result_envelope_binding":envelope_binding,
        "g1_design_qa":result["qa"]["design"]["result"],"g1_fabrication_qa":result["qa"]["fabrication"]["result"],"g1_delivery_qa":result["qa"]["delivery"]["result"],
        "engine":engine,"source_code_manifest":source_manifest,"output_hashes":hashes,"output_directory":str(root),"production_released":False}
    _write_json(root/"run-manifest.json",evidence)
    return result,evidence,root

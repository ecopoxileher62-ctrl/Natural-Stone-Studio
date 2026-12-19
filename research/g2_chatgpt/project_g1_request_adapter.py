"""G2-22: verified APP-01 project to G1 diagnostic requests.

Reopens the original CAD rather than deriving native geometry from preview
polylines. Supports one connected outer region and its holes per original DXF.
No production approval, generator invocation or APP-01 source modification.
"""
from copy import deepcopy
import json
import math
from pathlib import Path
from uuid import UUID, uuid4, uuid5

from jsonschema import Draft202012Validator, FormatChecker
from shapely.geometry import Polygon

from fabrication_binding import make_request_envelope
from g2_worker_process_adapter import G2WorkerProcessAdapter
from native_boundary_runtime import _candidate_tolerance_policy
from source_cad_ingestion import build_source_boundary_from_asset, SourceCadIngestionError

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = ROOT / "architecture/G1/schemas/generation-request.schema.json"


class ProjectRequestError(ValueError):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def reject(code, message):
    raise ProjectRequestError(code, message)


def number(value, label, *, positive=False):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        reject("PROJECT_NUMBER_INVALID", label)
    if (positive and value <= 0) or (not positive and value < 0):
        reject("PROJECT_NUMBER_INVALID", label)
    return value


def _stock(spec, thickness):
    result = {"stock_id": spec["spec_id"]}
    for source, target in (
        ("raw_l_mm", "length_mm"), ("raw_w_mm", "width_mm"), ("raw_h_mm", "height_mm"),
        ("usable_l_mm", "usable_length_mm"), ("usable_w_mm", "usable_width_mm"),
        ("usable_h_mm", "usable_height_mm"), ("finished_thickness_mm", "finished_thickness_mm"),
        ("kerf_mm", "kerf_mm"), ("allowance_mm", "allowance_mm"),
    ):
        value = spec.get(source)
        if value is None and source.startswith("raw_"):
            reject("STOCK_DIMENSION_REQUIRED", source)
        result[target] = None if value is None else number(value, source, positive=source not in ("kerf_mm", "allowance_mm"))
    for axis in ("length", "width", "height"):
        net = result["usable_" + axis + "_mm"]
        if net is not None and net > result[axis + "_mm"]:
            reject("STOCK_NET_EXCEEDS_RAW", axis)
    if thickness is not None and result["finished_thickness_mm"] != thickness:
        reject("STOCK_THICKNESS_MISMATCH", "region and stock thickness must agree")
    if result["finished_thickness_mm"] is not None and result["usable_height_mm"] is not None and result["finished_thickness_mm"] > result["usable_height_mm"]:
        reject("STOCK_THICKNESS_EXCEEDS_NET", "finished thickness exceeds usable height")
    result["vendor"] = spec.get("vendor")
    result["specification_code"] = spec.get("code")
    quantity = spec.get("quantity")
    if quantity is not None and (type(quantity) is not int or quantity < 0):
        reject("STOCK_QUANTITY_INVALID", "quantity must be a nonnegative integer")
    result["quantity_available"] = quantity
    direction = spec.get("cutting_direction")
    if direction is not None and not isinstance(direction, str):
        reject("STOCK_DIRECTION_INVALID", "cutting_direction must be text")
    result["cutting_directions"] = [direction] if direction and direction != "unspecified" else []
    # APP-01 has no process or supplier evidence field. Never infer either.
    result["process"] = None
    for key in ("allow_rotation", "allow_mirror"):
        if type(spec.get(key)) is not bool:
            reject("STOCK_FLAG_INVALID", key)
        result[key] = spec[key]
    return result


def _preview_agreement(boundary, native, matrix, tolerance):
    """APP-01 rings contain source-space points, not transformed points.

    A stale/incorrect preview is never silently replaced by a different region.
    The native CAD remains authoritative. Coarse curved previews that exceed
    the diagnostic chord bound require re-import/review.
    """
    rings = boundary.get("rings")
    if not isinstance(rings, list) or not rings:
        reject("PROJECT_RING_MISSING", "boundary preview rings are required")
    outer, holes = [], []
    for ring in rings:
        role = ring.get("role")
        if role not in ("outer", "hole", "obstacle"):
            reject("PROJECT_RING_ROLE_INVALID", str(role))
        points = []
        for p in ring.get("points", []):
            if not isinstance(p, (list, tuple)) or len(p) != 2 or any(isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x) for x in p):
                reject("PROJECT_RING_POINT_INVALID", "expected finite XY")
            points.append([matrix[0][0]*p[0]+matrix[0][2], matrix[1][1]*p[1]+matrix[1][2]])
        if len(points) < 3:
            reject("PROJECT_RING_POINT_INVALID", "ring requires at least three points")
        (outer if role == "outer" else holes).append(points)
    if len(outer) != 1 or len(holes) != len(native["holes"]):
        reject("PROJECT_REGION_TOPOLOGY_MISMATCH", "preview and original CAD ring topology differ")
    preview = Polygon(outer[0], holes)
    original = Polygon(native["outer_ring"], native["holes"])
    if not preview.is_valid or preview.area <= 0:
        reject("PROJECT_PREVIEW_INVALID", "preview is not a valid region")
    drift = preview.boundary.hausdorff_distance(original.boundary)
    if drift > tolerance or preview.symmetric_difference(original).area > tolerance*(preview.length+original.length):
        reject("PROJECT_PREVIEW_SOURCE_MISMATCH", "preview differs from original native CAD; re-import/review required")
    return float(drift)


def _multi_outer_region_handles(
    resolver, ref, boundary, matrix, policy, *, source_units, scale, project_id,
    boundary_revision, origin_mm, tolerance,
):
    """Select the native entities of one project region in a multi-outer source.

    A DXF with several disjoint outer regions is rejected by the single
    region native reader. The frozen multi-outer partitioner (G2-27) splits
    such a drawing into independent outer regions, each with the exact set
    of native entities that belong to it. The region of this project is
    identified by building each candidate region's own G1 boundary and
    checking it against the project's preview rings with the same agreement
    test that is used for a single region source. Exactly one candidate may
    agree; nothing is guessed.
    """
    from multi_outer_source import partition_source_loops
    from source_cad_ingestion import build_source_boundary_payload

    source_bytes = resolver.resolve_bytes_by_sha256(
        ref.sha256, expected_asset_kind="source_cad")
    partition = partition_source_loops(
        source_bytes, source_units=source_units, unit_scale_to_mm=scale)
    if int(partition.get("region_count", 0)) < 2:
        return None
    matched = []
    for region in partition["regions"]:
        handles = list(region["entity_handles"])
        try:
            candidate = build_source_boundary_payload(
                source_bytes,
                project_id=project_id,
                boundary_revision=boundary_revision,
                tolerance_policy=policy,
                source_units=source_units,
                unit_scale_to_mm=scale,
                origin_mm=origin_mm,
                entity_handles=handles,
            )
        except SourceCadIngestionError:
            continue
        try:
            _preview_agreement(boundary, candidate["regions"][0], matrix, tolerance)
        except Exception:
            continue
        matched.append(handles)
    if len(matched) != 1:
        reject(
            "PROJECT_MULTI_OUTER_REGION_UNRESOLVED",
            "the project region does not match exactly one outer region of the source drawing",
        )
    return matched[0]


def build_project_requests(bundle, region_id, *, seed=43, request_id=None,
                            native_view_directory=None):
    """Build boundary + generate envelopes, explicitly diagnostic only.

    Caller keeps the verified bundle open for the entire worker operation.
    Each request has a fresh identity unless the caller supplies a fixed
    generation request ID for reproducibility. Geometry IDs are deterministic.
    """
    project = deepcopy(bundle.project)
    if project is None:
        reject("BUNDLE_NOT_OPEN", "verified bundle required")
    resolver = bundle.asset_resolver()
    matches = [r for r in project["regions"] if r.get("region_id") == region_id]
    if len(matches) != 1:
        reject("PROJECT_REGION_ID_INVALID", "select exactly one unique region")
    region = matches[0]
    if region.get("enabled") is not True:
        reject("PROJECT_REGION_DISABLED", "region must be explicitly enabled")
    boundary_id = region["boundary_id"]
    boundary = project["boundaries"][boundary_id]
    if boundary.get("validation") != "PASS" or any(i.get("severity") == "error" for i in boundary.get("issues", [])):
        reject("PROJECT_BOUNDARY_NOT_VALID", "APP-01 boundary validation must pass")
    if boundary.get("unsupported_entities"):
        reject("PROJECT_UNSUPPORTED_ENTITIES", "original CAD has unsupported entities")
    matrix = boundary["transform"]
    scale = matrix[0][0]
    if scale <= 0 or matrix != [[scale, 0, matrix[0][2]], [0, scale, matrix[1][2]], [0, 0, 1]]:
        reject("PROJECT_TRANSFORM_UNSUPPORTED", "only positive uniform XY scale and translation supported")
    ref = bundle.source_asset_for_boundary(boundary_id)
    # A DXF with several disjoint outer regions is rejected by the native
    # reader. Do not guess handles or omit other source entities.
    policy = _candidate_tolerance_policy()
    origin_mm = [-matrix[0][2], -matrix[1][2]]
    native = None
    entity_handles = None
    try:
        native = build_source_boundary_from_asset(
            resolver, ref.sha256, project_id=bundle.g1_project_id,
            boundary_revision=project["revision"], tolerance_policy=policy,
            source_units=boundary["source_units"], unit_scale_to_mm=scale,
            origin_mm=origin_mm,
        )
    except SourceCadIngestionError as exc:
        if exc.code != "SOURCE_TOPOLOGY_INVALID":
            raise
        # The source drawing holds several disjoint outer regions. The
        # frozen multi-outer partitioner selects this region's own native
        # entities; the original source digest stays the bound original.
        entity_handles = _multi_outer_region_handles(
            resolver, ref, boundary, matrix, policy,
            source_units=boundary["source_units"], scale=scale,
            project_id=bundle.g1_project_id,
            boundary_revision=project["revision"], origin_mm=origin_mm,
            tolerance=policy["values"]["curve_approximation_chord_error_mm"],
        )
        if not entity_handles:
            raise
        native = build_source_boundary_from_asset(
            resolver, ref.sha256, project_id=bundle.g1_project_id,
            boundary_revision=project["revision"], tolerance_policy=policy,
            source_units=boundary["source_units"], unit_scale_to_mm=scale,
            origin_mm=origin_mm, entity_handles=entity_handles,
        )
    if native["source_to_project_transform"]["matrix_3x3"] != matrix:
        reject("PROJECT_TRANSFORM_MISMATCH", "reopened CAD transform differs")
    namespace = UUID(bundle.g1_project_id)
    region_uuid = str(uuid5(namespace, "region:" + region_id))
    native["regions"][0]["id"] = region_uuid
    for mapping in native["regions"][0]["source_segment_mappings"]:
        key = ":".join(str(mapping[k]) for k in ("ring_role", "ring_index", "segment_index"))
        mapping["id"] = str(uuid5(namespace, "mapping:"+boundary_id+":"+ref.sha256+":"+str(project["revision"])+":"+key))
    native["source_to_project_transform"]["transform_id"] = str(uuid5(namespace, "boundary:"+boundary_id))
    drift = _preview_agreement(boundary, native["regions"][0], matrix, policy["values"]["curve_approximation_chord_error_mm"])
    profile = bundle.style_profile_for_entry(region["style_entry_id"])
    params = region.get("params")
    if not isinstance(params, dict) or not {"joint_width_mm", "thickness_mm", "max_area_mm2", "grade_control_mode"} <= set(params):
        reject("PROJECT_PARAMETERS_MISSING", "current APP-01 region parameters required")
    if set(params) - {"joint_width_mm", "thickness_mm", "max_area_mm2", "grade_control_mode"}:
        reject("PROJECT_PARAMETERS_UNSUPPORTED", "unmapped region parameters cannot be silently discarded")
    joint = number(params["joint_width_mm"], "joint_width_mm")
    thickness = params["thickness_mm"]
    if thickness is not None:
        number(thickness, "thickness_mm", positive=True)
    max_area = params["max_area_mm2"]
    if max_area is not None:
        number(max_area, "max_area_mm2", positive=True)
    selected = region["stock_ids"]
    if len(selected) != 1:
        reject("PROJECT_STOCK_SELECTION_UNSUPPORTED", "select exactly one stock spec for this diagnostic bridge")
    spec = next(s for s in project["stock_specs"] if s["spec_id"] == selected[0])
    stock = _stock(spec, thickness)
    if type(seed) is not int:
        reject("PROJECT_SEED_INVALID", "seed must be an integer")
    g1_boundary = {k: deepcopy(native[k]) for k in ("source_asset_sha256", "regions", "source_units", "source_to_project_transform", "source_entities", "source_spans")}
    g1_boundary.update(revision=project["revision"], preserve_external_boundary=True)
    payload = {
        "schema_version":"1.0",
        "project":{"id":bundle.g1_project_id,"revision":project["revision"],"units":"mm","coordinate_frame":"project-local-xy"},
        "boundary":g1_boundary,
        "style":{k:profile[k] for k in ("profile_id","profile_version","source_image_sha256")},
        "fabrication":{"spec_revision":project["revision"],"stock_specs":[stock],"stone_limits":{"maximum_area_mm2":max_area},"process_policy_version":None},
        "parameters":{"joint_width_mm":joint,"grade_area_targets":{"target":{"P":0.35,"M":0.50,"S":0.15},"accepted_ranges":{"P":[0.30,0.40],"M":[0.45,0.55],"S":[0.10,0.20]}},"seed":seed,"diagnostic_only":True,"grade_control_mode":params["grade_control_mode"]},
        "constraints":{"min_genuine_edges":5,"preferred_genuine_edges":[5,7],"max_genuine_edges":8,"forbid_triangles":True,"forbid_regular_quadrilaterals":True,"forbid_four_way_junctions":True,"forbid_long_continuous_seams":True},
        "execution":{"deadline_seconds":2400,"diagnostic_level":"standard","keep_partial_diagnostics":True},
        "tolerance_policy":policy,
    }
    validator = Draft202012Validator(json.loads(SCHEMA.read_text(encoding="utf-8")), format_checker=FormatChecker())
    errors = list(validator.iter_errors(payload))
    if errors:
        reject("PROJECT_GENERATION_SCHEMA_INVALID", errors[0].message)
    native_view = None
    if entity_handles:
        # The worker reopens the original bytes itself. For a multi-outer
        # source it must reopen only this region's own native entities, so
        # the exact selected-entity view is written and handed to it.
        from multi_outer_source import build_region_native_view
        source_bytes = resolver.resolve_bytes_by_sha256(
            ref.sha256, expected_asset_kind="source_cad")
        view_bytes = build_region_native_view(source_bytes, entity_handles)
        if native_view_directory is None:
            reject("PROJECT_NATIVE_VIEW_DIRECTORY_REQUIRED",
                   "a multi-outer source needs a directory for the per-region native view")
        directory = Path(native_view_directory)
        directory.mkdir(parents=True, exist_ok=True)
        native_view = directory / (region_uuid + ".dxf")
        native_view.write_bytes(view_bytes)
    result = {
        "boundary_request":make_request_envelope("validate_boundary", native, str(uuid4())),
        "generation_request":make_request_envelope("generate", payload, request_id or str(uuid4())),
        "evidence":{"preview_source_drift_mm":drift,"source_asset_sha256":ref.sha256,"style_key":profile["style_key"],"supplier_document_verified":False,"production_ready":False,"blockers":["SUPPLIER_DOCUMENT_NOT_VERIFIED","NO_APPROVED_TOLERANCE_POLICY"],"generator_invoked":False},
    }
    if native_view is not None:
        result["native_view_path"] = str(native_view)
        result["native_view_region_id"] = region_uuid
    return result


def validate_project_boundary(bundle, requests):
    """Run the real worker, pinned to the open verified project asset bundle."""
    adapter = G2WorkerProcessAdapter(asset_root=bundle.asset_root, asset_manifest_sha256=bundle.manifest_sha256)
    return adapter.validate_boundary(requests["boundary_request"])


def preflight_project_generation(bundle, requests):
    """Check real G0 compatibility without invoking the paving generator."""
    from managed_g0_generation_runtime import preflight_managed_g0_generation
    return preflight_managed_g0_generation(
        requests["generation_request"], asset_resolver=bundle.asset_resolver()
    )

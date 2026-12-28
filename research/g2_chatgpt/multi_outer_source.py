"""G3 / G2-27: split ONE original multi-outer DXF into independent regions.

The G1 v1.0 contract binds exactly one source digest, transform, style and
seed per request. A single DXF that contains several disjoint closed outer
regions (each optionally with holes) must therefore become several G1
boundary payloads: one per outer region, each selecting only the native
entities that belong to it via `entity_handles`, while all retain the exact
same original source SHA-256.

No silent flattening, no source substitution, no frozen G0/G1 or APP writes.
Unsupported / ambiguous topology fails closed. `build_source_boundary_payload`
and `verify_source_boundary_payload` are reused unchanged per region.
"""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
from io import StringIO
from pathlib import Path
from typing import Any
import json
import uuid
from math import floor

import ezdxf
import numpy as np
from ezdxf.lldxf.tagwriter import TagCollector
from shapely.geometry import Polygon
from jsonschema import Draft202012Validator, FormatChecker

from fabrication_binding import jcs_sha256, make_request_envelope
from precision_release import load_approved_policy
from g0_execution_plan import G0_FIVE, STYLE_PROFILE_NAMESPACE
from source_cad_ingestion import (
    _policy_values,
    _units,
    build_source_boundary_payload,
    verify_source_boundary_payload,
    _read_document,
    _select_entities,
    _native_module,
)

ROOT = Path(__file__).resolve().parents[2]
G1 = ROOT / "architecture" / "G1"


class MultiOuterError(ValueError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


def _entity_signature(entity) -> list[tuple[int, Any]]:
    """Canonical native tags, excluding volatile handle/owner references."""
    collector = TagCollector(dxfversion="AC1032", optional=False)
    entity.export_dxf(collector)
    return [
        (tag.code, tag.value)
        for tag in collector.tags
        if tag.code not in (5, 330)
    ]


def build_region_native_view(source_bytes: bytes, entity_handles: list[str]) -> bytes:
    """Materialize an exact selected-entity native DXF view of the source.

    The view keeps original handles, layers, parameter domains and WORLD
    coordinates. It is not a substitute source: its G1 boundary still binds
    the original source SHA, and every selected entity is tag-compared with
    the original before the view is emitted.
    """
    document = _read_document(bytes(source_bytes))
    handles = [str(handle) for handle in entity_handles]
    if not handles or len(handles) != len(set(handles)):
        raise MultiOuterError("REGION_VIEW_HANDLES_INVALID", "region native view requires unique nonempty handles")
    wanted = set(handles)
    entities = list(document.modelspace())
    by_handle = {str(entity.dxf.handle): entity for entity in entities}
    missing = sorted(wanted - set(by_handle))
    if missing:
        raise MultiOuterError("REGION_VIEW_HANDLE_MISSING", "selected source entity handle(s) absent: " + ",".join(missing[:8]))
    for entity in entities:
        if str(entity.dxf.handle) not in wanted:
            document.modelspace().delete_entity(entity)
    stream = StringIO()
    document.write(stream)
    view = stream.getvalue().encode("utf-8")
    evidence = verify_region_native_view(source_bytes, view, handles)
    if evidence["exact_entity_subset"] is not True:
        raise MultiOuterError("REGION_VIEW_NOT_EXACT", "native view differs from selected original entities")
    return view


def verify_region_native_view(
    source_bytes: bytes,
    view_bytes: bytes,
    entity_handles: list[str],
    boundary_payload: dict | None = None,
) -> dict:
    """Fail closed unless the view is an exact selected original subset."""
    source = _read_document(bytes(source_bytes))
    view = _read_document(bytes(view_bytes))
    source_entities = {str(entity.dxf.handle): entity for entity in source.modelspace()}
    view_entities = {str(entity.dxf.handle): entity for entity in view.modelspace()}
    wanted = set(str(handle) for handle in entity_handles)
    if len(wanted) != len(entity_handles) or not wanted or set(view_entities) != wanted or not wanted.issubset(source_entities):
        raise MultiOuterError(
            "REGION_VIEW_ENTITY_SET_MISMATCH",
            "native view entity handle set differs from the selected original handles",
        )
    for handle in sorted(wanted):
        if _entity_signature(view_entities[handle]) != _entity_signature(source_entities[handle]):
            raise MultiOuterError(
                "REGION_VIEW_ENTITY_TAGS_MISMATCH",
                f"native view entity {handle} differs from the original entity tags",
            )
    if view.units != source.units:
        raise MultiOuterError("REGION_VIEW_UNITS_MISMATCH", "native view units differ from the original source")
    native = _native_module()
    selected = list(view.modelspace())
    entities = native.source_entities(selected)
    curves = native.collect(selected)
    if boundary_payload is not None:
        if boundary_payload.get("source_asset_sha256") != sha256(source_bytes).hexdigest():
            raise MultiOuterError("REGION_VIEW_SOURCE_MISMATCH", "boundary belongs to a different original DXF")
        expected_entities = sorted(
            ((item["handle"], item["entity_type"], item["layer"]) for item in boundary_payload["source_entities"])
        )
        actual_entities = sorted((item["handle"], item["type"], item.get("layer") or "0") for item in entities)
        if actual_entities != expected_entities:
            raise MultiOuterError("REGION_VIEW_SOURCE_ENTITIES_MISMATCH", "native view entities differ from the G1 boundary")
        expected_spans = sorted(
            (
                item["span_index"], str(item["source_handle"]), int(item["part_index"]),
                str(item["curve_kind"]), [float(v) for v in item["parameter_domain"]],
            )
            for item in boundary_payload["source_spans"]
        )
        actual_spans = sorted(
            (
                index, str(curve.handle), int(curve.part), str(curve.kind),
                [float(curve.lo), float(curve.hi)],
            )
            for index, curve in enumerate(curves)
        )
        if actual_spans != expected_spans:
            raise MultiOuterError("REGION_VIEW_SOURCE_SPANS_MISMATCH", "native view source spans differ from the G1 boundary")
    return {
        "native_view_sha256": sha256(bytes(view_bytes)).hexdigest(),
        "source_asset_sha256": sha256(bytes(source_bytes)).hexdigest(),
        "entity_handles": sorted(wanted),
        "entity_count": len(entities),
        "span_count": len(curves),
        "units": view.units,
        "exact_entity_subset": True,
        "exact_source_frame": True,
        "note": (
            "Exact selected original entities, handles, layers, parameter domains "
            "and world coordinates; no geometry or coordinate substitution."
        ),
    }


def partition_source_loops(
    source_bytes: bytes,
    *,
    source_units: str | None = None,
    unit_scale_to_mm: float | None = None,
    entity_handles: list[str] | None = None,
    include_paths: bool = False,
    tolerance_policy: dict | None = None,
) -> dict:
    """Find independent outer-region groups in one original DXF.

    Returns, for each connected closed loop, its vertices and the set of
    native entity handles that participate. Loops are then classified into
    outer regions and their contained holes by strict ring containment. A handle
    shared by two groups is rejected: per-region selection must be exact.
    """
    # Read and select entities directly. _load_source_context calls
    # native.outline, which intentionally rejects multi-outer topology; for
    # partitioning we must bypass that single-region guard and build the
    # adjacency ourselves below.
    document = _read_document(bytes(source_bytes))
    units, scale = _units(document, source_units, unit_scale_to_mm)
    chord, join = _policy_values(load_approved_policy() if tolerance_policy is None else tolerance_policy)
    selected = _select_entities(document, entity_handles)
    native = _native_module()
    try:
        curves = native.collect(selected)
        entities = native.source_entities(selected)
    except Exception as exc:
        raise MultiOuterError("SOURCE_TOPOLOGY_INVALID", str(exc)) from exc
    # Build the same node/segment adjacency as native.outline, but keep all
    # connected components instead of requiring a single region.
    points: list[np.ndarray] = []
    segments: list[tuple[int, int, int, float, float]] = []
    neighbors: dict[int, list[int]] = {}

    # Fine curve sampling must not turn endpoint joining into an O(n²) scan.
    cells = {}

    def node(p: np.ndarray) -> int:
        x, y = floor(p[0] / join), floor(p[1] / join)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for i in cells.get((x + dx, y + dy), ()):
                    if np.linalg.norm(p - points[i]) < join:
                        return i
        cells.setdefault((x, y), []).append(len(points))
        points.append(p)
        return len(points) - 1

    curved = set()
    for i, curve in enumerate(curves):
        if curve.radius is not None or curve.control is not None:
            curved.add(str(curve.handle))
        params = curve.samples(curve.lo, curve.hi, chord / scale)
        if len(params) < 5 and np.linalg.norm(curve.at(curve.lo) - curve.at(curve.hi)) * scale < join:
            params = np.linspace(curve.lo, curve.hi, 9).tolist()
        for a, b in zip(params, params[1:]):
            u, v = node(np.asarray(curve.at(a)) * scale), node(np.asarray(curve.at(b)) * scale)
            if u == v:
                raise MultiOuterError("ZERO_SPAN", f"curve {i} produced a zero-length span")
            k = len(segments)
            segments.append((u, v, i, float(a), float(b)))
            for x in (u, v):
                neighbors.setdefault(x, []).append(k)
    if any(len(v) != 2 for v in neighbors.values()):
        exc = MultiOuterError("OPEN_OR_BRANCHED_CONTOUR", "source has open or branched contours")
        exc.defects = []
        for node_id, edges in neighbors.items():
            if len(edges) == 2:
                continue
            owners = sorted({str(curves[segments[k][2]].handle) for k in edges})
            exc.defects.append((tuple(points[node_id]), len(edges), owners))
        raise exc

    todo = set(range(len(segments)))
    loops: list[dict] = []
    while todo:
        first = min(todo)
        start = segments[first][0]
        x = start
        verts: list[np.ndarray] = []
        handles: set[str] = set()
        while True:
            k = next((k for k in neighbors[x] if k in todo), None)
            if k is None:
                raise MultiOuterError("LOOP_NOT_CLOSED", "a source loop did not close")
            todo.remove(k)
            u, v, span_index, _, _ = segments[k]
            handles.add(str(curves[span_index].handle))
            verts.append(points[x])
            x = v if x == u else u
            if x == start:
                break
        ring = np.asarray(verts)
        if len(ring) < 3:
            raise MultiOuterError("LOOP_TOO_SMALL", "a source loop has fewer than three vertices")
        poly = Polygon(ring)
        if not poly.is_valid or poly.area <= 0:
            from shapely.validation import explain_validity
            exc = MultiOuterError("LOOP_INVALID", "a source loop is not a valid positive-area polygon")
            exc.invalid_ring = (sorted(handles), explain_validity(poly))
            raise exc
        loops.append({"ring": ring, "polygon": poly, "handles": handles, "area": float(poly.area)})

    # An interior point cannot prove the whole ring is inside. Compare entire
    # boundaries, including the possible chord deviation on either curve.
    order = sorted(range(len(loops)), key=lambda i: -loops[i]["area"])
    parent, depth = {}, {}
    for pos, i in enumerate(order):
        a = loops[i]["polygon"]
        parent[i] = None
        for j in order[:pos]:
            b = loops[j]["polygon"]
            uncertainty = sum(chord for k in (i, j) if loops[k]["handles"] & curved)
            if a.boundary.distance(b.boundary) <= uncertainty + join:
                from shapely.ops import nearest_points
                point, _ = nearest_points(a.boundary, b.boundary)
                raise MultiOuterError(
                    "RINGS_INTERSECT_OR_UNRESOLVED",
                    f"loops {i}, {j} cross, touch or fall within chord uncertainty at {point.wkt} mm",
                )
            if b.contains(a):
                parent[i] = j  # descending area, last container is the direct parent
        depth[i] = 0 if parent[i] is None else depth[parent[i]] + 1
    outers = [i for i in order if depth[i] % 2 == 0]

    regions: list[dict] = []
    for oi in sorted(outers):
        outer = loops[oi]
        holes = sorted(hi for hi in order if parent[hi] == oi)
        handles = set(outer["handles"])
        for hi in holes:
            handles |= loops[hi]["handles"]
        regions.append({
            "outer_loop": oi,
            "hole_loops": holes,
            "entity_handles": sorted(handles),
            "outer_area_mm2": outer["area"],
            "hole_area_mm2": sum(loops[hi]["area"] for hi in holes),
        })
        # Only the desktop asks for display rings. Reuse the validated
        # adjacency walk when a loop consists of multiple DXF entities.
        # Keep native handles for generation/export and default payloads.
        if include_paths and any(len(loops[k]["handles"]) > 1 for k in [oi, *holes]):
            regions[-1]["paths"] = [
                list(loops[k]["polygon"].exterior.coords) for k in [oi, *holes]
            ]

    # A handle used by two different groups would make per-region selection
    # ambiguous and could duplicate source mapping. Reject explicitly.
    seen: dict[str, int] = {}
    for index, region in enumerate(regions):
        for handle in region["entity_handles"]:
            if handle in seen and seen[handle] != index:
                raise MultiOuterError(
                    "SHARED_ENTITY_ACROSS_REGIONS",
                    f"native entity {handle} participates in more than one outer region",
                )
            seen[handle] = index

    # One shared origin from the whole drawing keeps every region in the same
    # project coordinate frame, so independently generated regions compose back
    # to their original relative positions without any silent re-placement.
    all_points = np.vstack([loop["ring"] for loop in loops])
    min_x, min_y = float(all_points[:, 0].min()), float(all_points[:, 1].min())
    return {
        "source_asset_sha256": sha256(bytes(source_bytes)).hexdigest(),
        "source_units": units,
        "source_origin_mm": [min_x, min_y],
        "loop_count": len(loops),
        "loop_areas_mm2": [round(loop["area"], 6) for loop in loops],
        "region_count": len(regions),
        "regions": regions,
        "entity_count": len(entities),
        "span_count": len(curves),
    }


def build_multi_outer_boundaries(
    source_bytes: bytes,
    *,
    project_id: str,
    boundary_revision: int,
    tolerance_policy: dict,
    source_units: str | None = None,
    unit_scale_to_mm: float | None = None,
    namespace: str | None = None,
) -> dict:
    """Build one G1 boundary payload per outer region of a single DXF.

    Every region is an independent schema-valid G1 boundary bound to the same
    original source digest, selecting only its own native entities. Each
    payload is independently re-verified against the original bytes.
    """
    partition = partition_source_loops(
        bytes(source_bytes),
        source_units=source_units,
        unit_scale_to_mm=unit_scale_to_mm,
        tolerance_policy=tolerance_policy,
    )
    ns = uuid.UUID(namespace) if namespace else uuid.uuid5(
        uuid.NAMESPACE_URL, "nss://g3/multi-outer-region"
    )
    built = []
    for index, region in enumerate(partition["regions"]):
        payload = build_source_boundary_payload(
            bytes(source_bytes),
            project_id=project_id,
            boundary_revision=boundary_revision,
            tolerance_policy=tolerance_policy,
            source_units=source_units,
            unit_scale_to_mm=unit_scale_to_mm,
            origin_mm=partition["source_origin_mm"],
            entity_handles=region["entity_handles"],
        )
        region_id = str(uuid.uuid5(ns, f"{partition['source_asset_sha256']}:region:{index}"))
        payload["regions"][0]["id"] = region_id
        verification = verify_source_boundary_payload(bytes(source_bytes), payload)
        built.append({
            "region_index": index,
            "region_id": region_id,
            "entity_handles": region["entity_handles"],
            "outer_area_mm2": region["outer_area_mm2"],
            "hole_area_mm2": region["hole_area_mm2"],
            "source_asset_sha256": partition["source_asset_sha256"],
            "boundary_payload": payload,
            "source_verification": verification,
        })
    if len(built) < 1:
        raise MultiOuterError("NO_OUTER_REGION", "no valid outer region found in source DXF")
    return {
        "source_asset_sha256": partition["source_asset_sha256"],
        "source_units": partition["source_units"],
        "region_count": len(built),
        "partition": partition,
        "regions": built,
        "note": (
            "One original DXF, multiple independently bound G1 boundaries. "
            "No geometry flattened or substituted; original digest unchanged."
        ),
    }


def build_region_generate_requests(
    multi_result: dict,
    *,
    style: dict | None = None,
    fabrication: dict | None = None,
    parameters: dict | None = None,
    constraints: dict | None = None,
    execution: dict | None = None,
    seeds: list[int] | None = None,
    project_revision: int = 1,
) -> dict:
    """Build one schema-valid G1 generate envelope per outer region.

    The boundary of every request is taken verbatim from the corresponding
    independently-bound region payload (same original source digest, own
    entity handles, shared project frame). All requests are diagnostic only.
    With no style argument the diagnostic uses registered A. Without a
    fabrication argument there are no declared stocks or limits.
    """
    example = json.loads((G1 / "examples" / "generation-request.valid.json").read_text(encoding="utf-8"))
    req_schema = json.loads((G1 / "schemas" / "generation-request.schema.json").read_text(encoding="utf-8"))
    env_schema = json.loads((G1 / "schemas" / "engine-request-envelope.schema.json").read_text(encoding="utf-8"))
    validator = Draft202012Validator(req_schema, format_checker=FormatChecker())
    env_validator = Draft202012Validator(env_schema, format_checker=FormatChecker())
    regions = multi_result["regions"]
    if not regions or len(regions) != multi_result["region_count"]:
        raise MultiOuterError("REGION_COUNT_MISMATCH", "expected a complete, nonempty region batch")
    seeds = [43] * len(regions) if seeds is None else list(seeds)
    if len(seeds) != len(regions):
        raise MultiOuterError("SEED_COUNT_MISMATCH", "one seed per region is required")
    if any(type(seed) is not int for seed in seeds):
        raise MultiOuterError("INVALID_SEED", "region seeds must be integers")
    default_style = style
    if style is None:
        # The schema example has a synthetic digest that cannot resolve in G0.
        profiles = json.loads((G0_FIVE / "profiles.json").read_text(encoding="utf-8"))
        image_sha = profiles["A"]["sha256"].lower()
        default_style = {
            **example["style"], "source_image_sha256": image_sha,
            "profile_id": str(uuid.uuid5(STYLE_PROFILE_NAMESPACE, f"g0-style-profile:{image_sha}")),
        }
    default_fab = {"spec_revision": 0, "stock_specs": [], "stone_limits": {}} if fabrication is None else fabrication
    default_params = example["parameters"] if parameters is None else parameters
    default_constraints = example["constraints"] if constraints is None else constraints
    default_execution = example["execution"] if execution is None else execution

    requests = []
    first = regions[0]["boundary_payload"]
    seen = set()
    for index, (region, seed) in enumerate(zip(regions, seeds)):
        bp = region["boundary_payload"]
        if (region["region_index"] != index or region["region_id"] in seen
                or len(bp["regions"]) != 1 or bp["regions"][0]["id"] != region["region_id"]
                or bp["source_asset_sha256"] != multi_result["source_asset_sha256"]
                or bp["source_asset_sha256"] != region["source_asset_sha256"]
                or any(bp[k] != first[k] for k in ("project_id", "boundary_revision", "source_units",
                                                   "source_to_project_transform", "tolerance_policy"))):
            raise MultiOuterError("REGION_BINDING_MISMATCH", f"inconsistent region at index {index}")
        seen.add(region["region_id"])
        boundary = {
            "revision": bp["boundary_revision"],
            "source_asset_sha256": bp["source_asset_sha256"],
            "preserve_external_boundary": True,
            "regions": deepcopy(bp["regions"]),
            "source_units": bp["source_units"],
            "source_to_project_transform": deepcopy(bp["source_to_project_transform"]),
            "source_entities": deepcopy(bp["source_entities"]),
            "source_spans": deepcopy(bp["source_spans"]),
        }
        params = deepcopy(default_params)
        params["seed"] = seed
        params["diagnostic_only"] = True
        payload = {
            "schema_version": "1.0",
            "project": {"id": bp["project_id"], "revision": project_revision,
                        "units": "mm", "coordinate_frame": "project-local-xy"},
            "boundary": boundary,
            "style": deepcopy(default_style),
            "fabrication": deepcopy(default_fab),
            "parameters": params,
            "constraints": deepcopy(default_constraints),
            "execution": deepcopy(default_execution),
            "tolerance_policy": deepcopy(bp["tolerance_policy"]),
        }
        errors = sorted(validator.iter_errors(payload), key=lambda e: list(map(str, e.absolute_path)))
        if errors:
            first = errors[0]
            pointer = "/".join(map(str, first.absolute_path)) or "$"
            raise MultiOuterError("GENERATE_REQUEST_INVALID", f"{pointer}: {first.message}")
        request_id = str(uuid.uuid5(
            uuid.UUID("7a1e5c3d-9b02-4f18-a7d6-3e51c0b8f4a2"),
            "multi-outer|" + jcs_sha256(payload),
        ))
        envelope = make_request_envelope("generate", payload, request_id)
        env_errors = list(env_validator.iter_errors(envelope))
        if env_errors:
            raise MultiOuterError("GENERATE_ENVELOPE_INVALID", env_errors[0].message)
        requests.append({
            "region_index": region["region_index"],
            "region_id": region["region_id"],
            "source_asset_sha256": region["source_asset_sha256"],
            "seed": seed,
            "generate_request": envelope,
        })
    return {
        "source_asset_sha256": multi_result["source_asset_sha256"],
        "region_count": len(requests),
        "requests": requests,
        "note": "One G1 generate envelope per outer region, all bound to the same original source digest.",
    }

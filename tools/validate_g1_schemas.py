#!/usr/bin/env python3
"""Validate Natural Stone Studio G1 transport, payload and topology contracts.

Requires jsonschema==4.24.0 (pinned in the governance workflow).
This validates interchange contracts and fixture semantics; it does not run
or visually/fabrication-accept the production geometry engine.
"""
from __future__ import annotations

import copy
import hashlib
import json
import math
from pathlib import Path
from typing import Any, Callable

from jsonschema import Draft202012Validator, FormatChecker
from rfc8785 import dumps as jcs_dumps
from shapely.geometry import Polygon, LineString
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parents[1]
G1 = ROOT / "architecture" / "G1"
SCHEMAS = G1 / "schemas"
EXAMPLES = G1 / "examples"


def load_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as stream:
        return json.load(stream)


def errors_for(schema: dict[str, Any], instance: dict[str, Any]) -> list[str]:
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    return [
        f"{'/'.join(map(str, error.absolute_path)) or '$'}: {error.message}"
        for error in validator.iter_errors(instance)
    ]


def require_valid(schema: dict[str, Any], instance: dict[str, Any], label: str) -> None:
    errors = errors_for(schema, instance)
    if errors:
        raise AssertionError(f"{label} should be valid:\n" + "\n".join(errors))


def require_invalid(schema: dict[str, Any], instance: dict[str, Any], label: str) -> None:
    errors = errors_for(schema, instance)
    if not errors:
        raise AssertionError(f"{label} should be rejected, but validator accepted it")


def require_semantically_invalid(
    check: Callable[[], None], label: str
) -> None:
    try:
        check()
    except AssertionError:
        return
    raise AssertionError(f"{label} should fail semantic validation, but passed")


def canonical_request_sha256(envelope: dict[str, Any]) -> str:
    unsigned={k:v for k,v in envelope.items() if k!="request_sha256"}
    return hashlib.sha256(jcs_dumps(unsigned)).hexdigest()


def check_request_digest(envelope: dict[str, Any]) -> str:
    expected=canonical_request_sha256(envelope)
    if envelope.get("request_sha256")!=expected: raise AssertionError("request digest mismatch")
    return expected


def source_mapping_index(request: dict[str, Any]) -> dict[str, dict[str, Any]]:
    boundary=request["boundary"]
    entities={x["handle"]:x for x in boundary["source_entities"]}
    spans={int(x["span_index"]):x for x in boundary["source_spans"]}
    if len(entities)!=len(boundary["source_entities"]) or len(spans)!=len(boundary["source_spans"]): raise AssertionError("duplicate source IDs")
    if len({(x["source_handle"],int(x["part_index"])) for x in boundary["source_spans"]})!=len(spans): raise AssertionError("duplicate source handle/part")
    m=boundary["source_to_project_transform"]["matrix_3x3"]
    if any(abs(float(v))>1e-12 for v in m[2][:2]) or abs(float(m[2][2])-1)>1e-12: raise AssertionError("non-affine transform")
    if abs(float(m[0][0])*float(m[1][1])-float(m[0][1])*float(m[1][0]))<=1e-15: raise AssertionError("singular transform")
    result={};covered={k:[] for k in spans}
    region_ids=[r["id"] for r in boundary["regions"]]
    if len(region_ids)!=len(set(region_ids)): raise AssertionError("duplicate region ID")
    for region in boundary["regions"]:
        rings=[("outer",0,region["outer_ring"])]+[("hole",i,r) for i,r in enumerate(region["holes"])]
        expected={(role,ri,si) for role,ri,ring in rings for si in range(len(ring))};seen=set()
        for x in region["source_segment_mappings"]:
            key=(x["ring_role"],int(x["ring_index"]),int(x["segment_index"]))
            if key not in expected or key in seen: raise AssertionError("missing/duplicate ring edge mapping")
            seen.add(key);sid=x["id"]
            if sid in result: raise AssertionError("duplicate mapping ID")
            span=spans.get(int(x["source_span_index"]))
            if span is None or span["source_handle"] not in entities: raise AssertionError("unknown source span/entity")
            a,b=float(x["source_parameter_start"]),float(x["source_parameter_end"]);lo,hi=map(float,span["parameter_domain"])
            tol=max(1e-12,max(abs(lo),abs(hi),1)*1e-12)
            if a==b or min(a,b)<lo-tol or max(a,b)>hi+tol: raise AssertionError("source interval out of range")
            if int(x["source_direction"])!=(1 if b>a else -1): raise AssertionError("source direction mismatch")
            if float(x["curve_approximation_chord_error_mm"])>float(request["tolerance_policy"]["values"]["curve_approximation_chord_error_mm"])+1e-12: raise AssertionError("source chord error exceeds policy")
            if not hi>lo: raise AssertionError("source span domain must increase")
            ring=next(r for role,ri,r in rings if (role,ri)==key[:2])
            result[sid]=dict(x,region_id=region["id"],ring_start=ring[key[2]],ring_end=ring[(key[2]+1)%len(ring)],curve_kind=span["curve_kind"],source_handle=span["source_handle"],source_entity_type=entities[span["source_handle"]]["entity_type"],source_layer=entities[span["source_handle"]]["layer"],part_index=span["part_index"])
            covered[int(x["source_span_index"])].append((a,b))
        if seen!=expected: raise AssertionError("ring edge lacks source mapping")
    for idx,span in spans.items():
        intervals=sorted((min(a,b),max(a,b)) for a,b in covered[idx]);lo,hi=map(float,span["parameter_domain"]);cursor=lo;tol=max(1e-12,max(abs(lo),abs(hi),1)*1e-12)
        if not intervals: raise AssertionError("unreferenced source span")
        for a,b in intervals:
            if a>cursor+tol: raise AssertionError("source span interval gap")
            if a<cursor-tol: raise AssertionError("source span interval overlap")
            cursor=max(cursor,b)
        if cursor<hi-tol: raise AssertionError("source span interval incomplete")
    return result


def check_result_source_mapping(result: dict[str, Any], request: dict[str, Any]) -> None:
    maps=source_mapping_index(request);transform=request["boundary"]["source_to_project_transform"]["transform_id"];used={k:[] for k in maps}
    faces={f["id"]:f for f in result["geometry"]["faces"]}
    endpoint_tol=float(request["tolerance_policy"]["values"]["endpoint_join_tolerance_mm"])
    for s in result["geometry"]["boundary_segments"]:
        mid=s["source_mapping_id"];m=maps.get(mid)
        if m is None: raise AssertionError("result references unknown source mapping")
        if int(s["source_span_index"])!=int(m["source_span_index"]) or s["project_transform_id"]!=transform: raise AssertionError("result provenance reference mismatch")
        a,b=float(s["source_parameter_start"]),float(s["source_parameter_end"]);x,y=float(m["source_parameter_start"]),float(m["source_parameter_end"])
        if a==b or min(a,b)<min(x,y)-1e-12 or max(a,b)>max(x,y)+1e-12: raise AssertionError("result source interval outside request mapping")
        if int(s["source_direction"])!=(1 if b>a else -1) or int(s["source_direction"])!=int(m["source_direction"]): raise AssertionError("result source direction mismatch")
        if float(s["curve_approximation_chord_error_mm"])>float(m["curve_approximation_chord_error_mm"])+1e-12: raise AssertionError("result chord error exceeds mapping")
        face=faces.get(s["incident_face_id"])
        if face is None or face["region_id"]!=m["region_id"]: raise AssertionError("boundary source mapping region mismatch")
        # For a native straight span, interpolation within the selected normalized edge is exact.
        # Curved source endpoints are independently evaluated by the runtime CAD adapter.
        if m["curve_kind"]=="LINE":
            def at(t):
                u=(t-x)/(y-x)
                return [p+u*(q-p) for p,q in zip(m["ring_start"],m["ring_end"])]
            if not close_point(s["coordinates"][0],at(a),endpoint_tol) or not close_point(s["coordinates"][-1],at(b),endpoint_tol):
                raise AssertionError("line source parameter endpoint mismatch")
            if LineString(s["coordinates"]).hausdorff_distance(LineString([at(a),at(b)]))>endpoint_tol:
                raise AssertionError("line source geometry mismatch")
        used[mid].append((min(a,b),max(a,b)))
    for mid,m in maps.items():
        intervals=sorted(used[mid]);lo,hi=sorted((float(m["source_parameter_start"]),float(m["source_parameter_end"])));cursor=lo
        if not intervals: raise AssertionError("request mapping absent from result")
        for a,b in intervals:
            if a>cursor+1e-12: raise AssertionError("result source interval gap")
            if a<cursor-1e-12: raise AssertionError("result source interval overlap")
            cursor=max(cursor,b)
        if cursor<hi-1e-12: raise AssertionError("result source interval incomplete")


def check_seed_execution(result, request):
    run=result["seed_execution"]
    attempts=run["seed_attempts"]
    requested=request["parameters"]["seed"]
    if run["requested_seed"]!=requested or attempts[0]["seed"]!=requested:
        raise AssertionError("requested seed not preserved")
    if attempts[-1]["seed"]!=run["effective_seed"] or not attempts[-1]["pass"] or attempts[-1]["returncode"]!=0:
        raise AssertionError("effective seed is not the successful final attempt")
    if any(a["pass"] for a in attempts[:-1]) or len({a["seed"] for a in attempts})!=len(attempts):
        raise AssertionError("seed recovery continued after success or repeated an attempt")
    if len(attempts)>1 and not run.get("recovery_policy_id"):
        raise AssertionError("seed recovery lacks a versioned policy")


def check_result_request_binding(result: dict[str, Any], request: dict[str, Any], envelope: dict[str, Any]) -> None:
    if envelope["payload"]!=request: raise AssertionError("registered payload mismatch")
    check_request_digest(envelope)
    b=result["input_binding"]
    expected={"request_sha256":envelope["request_sha256"],"project_id":request["project"]["id"],"project_revision":request["project"]["revision"],"boundary_revision":request["boundary"]["revision"],"boundary_source_asset_sha256":request["boundary"]["source_asset_sha256"],"project_transform_id":request["boundary"]["source_to_project_transform"]["transform_id"],"style_profile_id":request["style"]["profile_id"],"style_profile_version":request["style"]["profile_version"],"source_image_sha256":request["style"]["source_image_sha256"],"seed":request["parameters"]["seed"],"grade_control_mode":request["parameters"]["grade_control_mode"],"tolerance_policy_id":request["tolerance_policy"]["policy_id"],"tolerance_policy_version":request["tolerance_policy"]["version"],"tolerance_policy_status":request["tolerance_policy"]["status"],"tolerance_values":request["tolerance_policy"]["values"]}
    for k,value in expected.items():
        if b.get(k)!=value: raise AssertionError("result request binding mismatch: "+k)


def check_job_message(request, message, accepted=None, terminal=False):
    digest=check_request_digest(request)
    for key in ("protocol_version","request_id","operation","request_sha256"):
        if message.get(key)!=request[key]: raise AssertionError("transport binding mismatch: "+key)
    if accepted is not None and message.get("job_id")!=accepted["job_id"]:
        raise AssertionError("asynchronous job_id mismatch")
    if accepted is None and terminal and "job_id" in message:
        raise AssertionError("synchronous terminal has unregistered job_id")


def check_job_sequence(request, accepted, events, terminal):
    check_job_message(request,accepted)
    for event in events:
        if event.get("event") not in {"job.started","job.progress","job.warning","job.failed_item"}:
            raise AssertionError("non-progress event")
        check_job_message(request,event,accepted)
    check_job_message(request,terminal,accepted,terminal=True)


def check_polygon_coverage(region, polygons, tolerance):
    target=Polygon(region["outer_ring"],region["holes"])
    if not target.is_valid or target.area<=0: raise AssertionError("invalid request region")
    if any(not p.is_valid or p.area<=0 for p in polygons): raise AssertionError("invalid face polygon")
    union=unary_union(polygons)
    if sum(p.area for p in polygons)-union.area>tolerance: raise AssertionError("face overlap")
    if target.difference(union).area>tolerance: raise AssertionError("uncovered region")
    if union.difference(target).area>tolerance: raise AssertionError("face outside region")


def ring_area(points: list[list[float]]) -> float:
    if len(points) < 3:
        raise AssertionError("ring has fewer than three points")
    total = 0.0
    for index, point in enumerate(points):
        nxt = points[(index + 1) % len(points)]
        total += float(point[0]) * float(nxt[1]) - float(nxt[0]) * float(point[1])
    return abs(total) / 2.0


def close_point(a: list[float], b: list[float], tolerance: float) -> bool:
    return math.hypot(float(a[0]) - float(b[0]), float(a[1]) - float(b[1])) <= tolerance


def check_request_semantics(request: dict[str, Any]) -> None:
    targets = request["parameters"]["grade_area_targets"]["target"]
    total = sum(float(targets[key]) for key in ("P", "M", "S"))
    if not math.isclose(total, 1.0, rel_tol=0.0, abs_tol=1e-9):
        raise AssertionError(f"P/M/S target ratios must sum to 1.0, got {total}")
    ranges = request["parameters"]["grade_area_targets"]["accepted_ranges"]
    for grade in ("P", "M", "S"):
        low, high = ranges[grade]
        if not low <= targets[grade] <= high:
            raise AssertionError(f"{grade} target is outside its accepted range")

    policy = request["tolerance_policy"]
    if not request["parameters"]["diagnostic_only"] and policy["status"] != "approved":
        raise AssertionError("production generation requires an approved tolerance policy")
    values = policy["values"]
    required_values = {
        "coordinate_snap_grid_mm",
        "endpoint_join_tolerance_mm",
        "curve_approximation_chord_error_mm",
        "closure_tolerance_mm",
        "intersection_tolerance_mm",
        "area_conservation_tolerance_mm2",
        "semantic_edge_angle_threshold_deg",
        "semantic_edge_merge_window_mm",
        "minimum_seam_length_mm",
    }
    if set(values) < required_values:
        raise AssertionError("tolerance policy omits one or more effective numeric values")

    source_mapping_index(request)


def check_result_semantics(
    result: dict[str, Any], request: dict[str, Any]
) -> None:
    check_seed_execution(result,request)
    geometry = result["geometry"]
    nodes = {item["id"]: item for item in geometry["nodes"]}
    seams = {item["id"]: item for item in geometry["seams"]}
    boundary_segments = {
        item["id"]: item for item in geometry["boundary_segments"]
    }
    faces = {item["id"]: item for item in geometry["faces"]}

    for label, items in (
        ("node", geometry["nodes"]),
        ("seam", geometry["seams"]),
        ("boundary segment", geometry["boundary_segments"]),
        ("face", geometry["faces"]),
    ):
        ids = [item["id"] for item in items]
        if len(ids) != len(set(ids)):
            raise AssertionError(f"duplicate {label} IDs")

    if geometry["units"] != request["project"]["units"]:
        raise AssertionError("result units do not match the request")
    if geometry["coordinate_frame"] != request["project"]["coordinate_frame"]:
        raise AssertionError("result coordinate frame does not match the request")

    binding = result["input_binding"]
    if binding["project_revision"] != request["project"]["revision"]:
        raise AssertionError("result is bound to a different project revision")
    if binding["boundary_revision"] != request["boundary"]["revision"]:
        raise AssertionError("result is bound to a different boundary revision")
    if binding["source_image_sha256"] != request["style"]["source_image_sha256"]:
        raise AssertionError("result style source hash does not match the request")
    if binding["style_profile_version"] != request["style"]["profile_version"]:
        raise AssertionError("result style profile version does not match the request")
    if binding["seed"] != request["parameters"]["seed"]:
        raise AssertionError("result seed does not match the request")
    if binding["grade_control_mode"] != request["parameters"]["grade_control_mode"]:
        raise AssertionError("result grade-control mode does not match the request")
    policy = request["tolerance_policy"]
    if binding["tolerance_policy_id"] != policy["policy_id"]:
        raise AssertionError("result tolerance policy ID does not match the request")
    if binding["tolerance_policy_version"] != policy["version"]:
        raise AssertionError("result tolerance policy version does not match the request")
    if binding["tolerance_policy_status"] != policy["status"]:
        raise AssertionError("result tolerance policy status does not match the request")
    if binding["tolerance_values"] != policy["values"]:
        raise AssertionError("result does not echo the effective tolerance values")
    endpoint_tol = float(policy["values"]["endpoint_join_tolerance_mm"])
    area_tol = float(policy["values"]["area_conservation_tolerance_mm2"])

    request_regions = {
        region["id"]: region for region in request["boundary"]["regions"]
    }
    if not request_regions:
        raise AssertionError("request contains no regions")

    def check_edge_endpoints(edge: dict[str, Any], label: str) -> None:
        start_id, end_id = edge["start_node_id"], edge["end_node_id"]
        if start_id == end_id:
            raise AssertionError(f"{label} has identical start/end node IDs")
        if start_id not in nodes or end_id not in nodes:
            raise AssertionError(f"{label} references a missing endpoint node")
        coordinates = edge["coordinates"]
        if len(coordinates) < 2:
            raise AssertionError(f"{label} has fewer than two coordinates")
        start = [nodes[start_id]["x_mm"], nodes[start_id]["y_mm"]]
        end = [nodes[end_id]["x_mm"], nodes[end_id]["y_mm"]]
        if not close_point(coordinates[0], start, endpoint_tol):
            raise AssertionError(f"{label} first coordinate does not match its start node")
        if not close_point(coordinates[-1], end, endpoint_tol):
            raise AssertionError(f"{label} last coordinate does not match its end node")

    for seam_id, seam in seams.items():
        adjacent = seam["adjacent_face_ids"]
        if len(adjacent) != 2 or len(set(adjacent)) != 2:
            raise AssertionError(f"seam {seam_id} must have exactly two distinct adjacent faces")
        if any(face_id not in faces for face_id in adjacent):
            raise AssertionError(f"seam {seam_id} references a missing adjacent face")
        if faces[adjacent[0]]["region_id"] != faces[adjacent[1]]["region_id"]:
            raise AssertionError(f"seam {seam_id} crosses independent region boundaries")
        check_edge_endpoints(seam, f"seam {seam_id}")

    check_result_source_mapping(result, request)

    for segment_id, segment in boundary_segments.items():
        if segment["incident_face_id"] not in faces:
            raise AssertionError(f"boundary segment {segment_id} references a missing face")
        check_edge_endpoints(segment, f"boundary segment {segment_id}")

    request_region_ids = set(request_regions)
    seam_use_map: dict[str, list[tuple[str, int]]] = {key: [] for key in seams}
    boundary_use_map: dict[str, list[str]] = {key: [] for key in boundary_segments}
    used_node_ids: set[str] = set()
    face_area_by_grade = {"P": 0.0, "M": 0.0, "S": 0.0}
    face_area_by_region = {key: 0.0 for key in request_regions}
    face_polygons_by_region = {key: [] for key in request_regions}

    for face in faces.values():
        if face["region_id"] not in request_region_ids:
            raise AssertionError(f"face {face['id']} references an unknown region")
        uses = face["boundary_uses"]
        if len(uses) < 3:
            raise AssertionError(f"face {face['id']} has fewer than three boundary uses")
        ref_keys = [(use["reference_kind"], use["reference_id"]) for use in uses]
        if len(ref_keys) != len(set(ref_keys)):
            raise AssertionError(f"face {face['id']} repeats a physical boundary reference")
        if face["genuine_effective_edge_count"] < request["constraints"]["min_genuine_edges"]:
            raise AssertionError(f"face {face['id']} has fewer than the requested genuine effective edges")
        if face["genuine_effective_edge_count"] > request["constraints"]["max_genuine_edges"]:
            raise AssertionError(f"face {face['id']} exceeds the requested maximum genuine effective edges")

        oriented_edges: list[tuple[str, str]] = []
        polygon: list[list[float]] = []
        for use in uses:
            ref_id = use["reference_id"]
            direction = use["direction"]
            if use["reference_kind"] == "seam":
                edge = seams.get(ref_id)
                if edge is None:
                    raise AssertionError(f"face {face['id']} references missing seam {ref_id}")
                if face["id"] not in edge["adjacent_face_ids"]:
                    raise AssertionError(f"seam {ref_id} does not list incident face {face['id']}")
                seam_use_map[ref_id].append((face["id"], direction))
            else:
                edge = boundary_segments.get(ref_id)
                if edge is None:
                    raise AssertionError(f"face {face['id']} references missing boundary segment {ref_id}")
                if edge["incident_face_id"] != face["id"]:
                    raise AssertionError(f"boundary segment {ref_id} has wrong incident face")
                boundary_use_map[ref_id].append(face["id"])

            start_id, end_id = edge["start_node_id"], edge["end_node_id"]
            used_node_ids.update((start_id, end_id))
            oriented_edges.append(
                (start_id, end_id) if direction == 1 else (end_id, start_id)
            )
            coords = [list(point) for point in edge["coordinates"]]
            if direction == -1:
                coords.reverse()
            if polygon:
                if not close_point(polygon[-1], coords[0], endpoint_tol):
                    raise AssertionError(f"face {face['id']} geometry coordinates are discontinuous")
                polygon.extend(coords[1:])
            else:
                polygon.extend(coords)

        for index, (_, end_id) in enumerate(oriented_edges):
            next_start, _ = oriented_edges[(index + 1) % len(oriented_edges)]
            if end_id != next_start:
                raise AssertionError(
                    f"face {face['id']} boundary cycle is open between "
                    f"node {end_id} and node {next_start}"
                )
        if not close_point(polygon[-1], polygon[0], endpoint_tol):
            raise AssertionError(f"face {face['id']} coordinate ring is not closed")

        face_polygons_by_region[face["region_id"]].append(Polygon(polygon))
        computed_area = ring_area(polygon)
        if not math.isclose(
            float(face["area_mm2"]), computed_area, rel_tol=0.0, abs_tol=area_tol
        ):
            raise AssertionError(
                f"face {face['id']} stored area {face['area_mm2']} does not match "
                f"boundary geometry area {computed_area}"
            )
        face_area_by_grade[face["area_grade"]] += float(face["area_mm2"])
        face_area_by_region[face["region_id"]] += float(face["area_mm2"])

    for seam_id, seam in seams.items():
        uses = seam_use_map[seam_id]
        expected = set(seam["adjacent_face_ids"])
        actual = {face_id for face_id, _ in uses}
        directions = [direction for _, direction in uses]
        if len(uses) != 2 or actual != expected:
            raise AssertionError(
                f"seam {seam_id} must be referenced exactly once by each adjacent face"
            )
        if sorted(directions) != [-1, 1]:
            raise AssertionError(f"adjacent faces must traverse seam {seam_id} in opposite directions")

    for segment_id, segment in boundary_segments.items():
        uses = boundary_use_map[segment_id]
        if uses != [segment["incident_face_id"]]:
            raise AssertionError(
                f"boundary segment {segment_id} must be referenced exactly once by its incident face"
            )

    adjacency_by_seam: dict[str, list[tuple[str, str]]] = {}
    for adjacency in geometry["adjacency"]:
        face_a = adjacency["face_a_id"]
        face_b = adjacency["face_b_id"]
        seam_id = adjacency["shared_seam_id"]
        if face_a not in faces or face_b not in faces or seam_id not in seams:
            raise AssertionError("adjacency references an unknown face or seam")
        if face_a == face_b:
            raise AssertionError("adjacency cannot connect a face to itself")
        if set(seams[seam_id]["adjacent_face_ids"]) != {face_a, face_b}:
            raise AssertionError("adjacency face pair does not match the shared seam")
        adjacency_by_seam.setdefault(seam_id, []).append((face_a, face_b))
    if set(adjacency_by_seam) != set(seams):
        raise AssertionError("every shared seam must have exactly one adjacency record")
    if any(len(items) != 1 for items in adjacency_by_seam.values()):
        raise AssertionError("duplicate adjacency records found for a shared seam")

    expected_node_incidence: dict[str, set[str]] = {key: set() for key in nodes}
    for seam_id, seam in seams.items():
        expected_node_incidence[seam["start_node_id"]].add(seam_id)
        expected_node_incidence[seam["end_node_id"]].add(seam_id)
    for node_id, node in nodes.items():
        incident = node["incident_seam_ids"]
        if len(incident) != len(set(incident)):
            raise AssertionError(f"node {node_id} repeats an incident seam ID")
        if set(incident) != expected_node_incidence[node_id]:
            raise AssertionError(
                f"node {node_id} incident_seam_ids do not match the canonical seam graph"
            )
        if node_id not in used_node_ids:
            raise AssertionError(f"orphan node {node_id} is not used by any face boundary")

    for region_id, region in request_regions.items():
        check_polygon_coverage(region,face_polygons_by_region[region_id],area_tol)
        expected_area = ring_area(region["outer_ring"]) - sum(
            ring_area(hole) for hole in region["holes"]
        )
        if expected_area <= 0:
            raise AssertionError(f"request region {region_id} has non-positive net area")
        if not math.isclose(
            face_area_by_region[region_id], expected_area,
            rel_tol=0.0, abs_tol=area_tol
        ):
            raise AssertionError(
                f"region {region_id} face area {face_area_by_region[region_id]} "
                f"does not conserve requested boundary area {expected_area}"
            )

    total_area = sum(face_area_by_grade.values())
    if total_area <= 0:
        raise AssertionError("result contains no positive qualified stone area")
    grade_summary = result["grade_summary"]
    for grade in ("P", "M", "S"):
        metric = grade_summary[grade]
        expected_area = face_area_by_grade[grade]
        expected_ratio = expected_area / total_area
        if not math.isclose(float(metric["area_mm2"]), expected_area, rel_tol=0.0, abs_tol=area_tol):
            raise AssertionError(f"{grade} grade summary area does not match canonical faces")
        if not math.isclose(float(metric["ratio"]), expected_ratio, rel_tol=0.0, abs_tol=1e-9):
            raise AssertionError(f"{grade} grade summary ratio does not match canonical faces")

    if (
        result["qa"]["design"]["result"] == "PASS"
        and request["parameters"]["grade_control_mode"] == "enforce_targets"
    ):
        accepted = request["parameters"]["grade_area_targets"]["accepted_ranges"]
        for grade in ("P", "M", "S"):
            ratio = grade_summary[grade]["ratio"]
            low, high = accepted[grade]
            if not low <= ratio <= high:
                raise AssertionError(f"design gate PASS conflicts with {grade} accepted area range")


def main() -> int:
    request_schema = load_json(SCHEMAS / "generation-request.schema.json")
    result_schema = load_json(SCHEMAS / "generation-result.schema.json")
    operation_payload_schema = load_json(SCHEMAS / "operation-payloads.schema.json")
    envelope_schemas = {
        "request": load_json(SCHEMAS / "engine-request-envelope.schema.json"),
        "accepted": load_json(SCHEMAS / "engine-job-accepted.schema.json"),
        "event": load_json(SCHEMAS / "engine-job-event.schema.json"),
        "result": load_json(SCHEMAS / "engine-result-envelope.schema.json"),
        "error": load_json(SCHEMAS / "engine-error-envelope.schema.json"),
    }
    for schema in [
        request_schema,
        result_schema,
        operation_payload_schema,
        *envelope_schemas.values(),
    ]:
        Draft202012Validator.check_schema(schema)

    valid_request = load_json(EXAMPLES / "generation-request.valid.json")
    invalid_request = load_json(EXAMPLES / "generation-request.invalid-min-edges.json")
    valid_result = load_json(EXAMPLES / "generation-result.valid.json")
    invalid_result = load_json(EXAMPLES / "generation-result.invalid-gate.json")
    invalid_topology = load_json(EXAMPLES / "generation-result.invalid-topology.json")
    invalid_area = load_json(EXAMPLES / "generation-result.invalid-area.json")

    request_envelope = load_json(EXAMPLES / "engine-request-envelope.valid.json")
    accepted = load_json(EXAMPLES / "engine-job-accepted.valid.json")
    event = load_json(EXAMPLES / "engine-job-event.valid.json")
    result_envelope = load_json(EXAMPLES / "engine-result-envelope.valid.json")
    error_envelope = load_json(EXAMPLES / "engine-error-envelope.valid.json")
    valid_operation_cases = load_json(EXAMPLES / "operation-payloads.valid.json")
    invalid_operation_cases = load_json(EXAMPLES / "operation-payloads.invalid.json")

    require_valid(request_schema, valid_request, "valid generation payload")
    require_invalid(request_schema, invalid_request, "invalid generation payload")
    require_valid(result_schema, valid_result, "valid generation result payload")
    require_invalid(result_schema, invalid_result, "invalid generation result payload")

    require_valid(envelope_schemas["request"], request_envelope, "valid request envelope")
    require_valid(envelope_schemas["accepted"], accepted, "valid job acceptance")
    require_valid(envelope_schemas["event"], event, "valid job event")
    require_valid(envelope_schemas["result"], result_envelope, "valid result envelope")
    require_valid(envelope_schemas["error"], error_envelope, "valid error envelope")

    for case in valid_operation_cases:
        key = case["operation"] + ("Request" if case["direction"] == "request" else "Result")
        payload_schema = {
            "$schema": "https://json-schema.org/draft/2020-12/schema",
            "$defs": operation_payload_schema["$defs"],
            "$ref": f"#/$defs/{key}",
        }
        require_valid(
            operation_payload_schema,
            case,
            f"valid {case['operation']} {case['direction']} selector",
        )
        require_valid(
            payload_schema,
            case["payload"],
            f"valid {case['operation']} {case['direction']} payload",
        )
    for case in invalid_operation_cases:
        key = case["operation"] + ("Request" if case["direction"] == "request" else "Result")
        payload_schema = {
            "$schema": "https://json-schema.org/draft/2020-12/schema",
            "$defs": operation_payload_schema["$defs"],
            "$ref": f"#/$defs/{key}",
        }
        require_invalid(
            operation_payload_schema,
            case,
            f"invalid {case['operation']} {case['direction']} selector",
        )
        require_invalid(
            payload_schema,
            case["payload"],
            f"invalid {case['operation']} {case['direction']} payload",
        )
    boundary_case=next(c["payload"] for c in valid_operation_cases if c["operation"]=="validate_boundary" and c["direction"]=="request")
    source_mapping_index({"boundary":boundary_case,"tolerance_policy":boundary_case["tolerance_policy"]})
    expected_operation_cases = {
        (operation, direction)
        for operation in (
            "capabilities",
            "analyze_reference",
            "validate_boundary",
            "edit",
            "validate_design",
            "evaluate_piece_fit",
            "evaluate_3d_cut",
            "nest_batch",
            "validate_fabrication",
            "replay",
            "cancel",
        )
        for direction in ("request", "result")
    }
    if {(case["operation"], case["direction"]) for case in valid_operation_cases} != expected_operation_cases:
        raise AssertionError("valid operation fixture set does not cover every request/result operation")
    if {(case["operation"], case["direction"]) for case in invalid_operation_cases} != expected_operation_cases:
        raise AssertionError("negative operation fixture set does not cover every request/result operation")

    if request_envelope["payload"] != valid_request:
        raise AssertionError("request envelope payload differs from the validated generation payload")
    if result_envelope["payload"] != valid_result:
        raise AssertionError("result envelope payload differs from the validated generation result")
    if not (
        request_envelope["request_id"]
        == accepted["request_id"]
        == event["request_id"]
        == result_envelope["request_id"]
        == error_envelope["request_id"]
    ):
        raise AssertionError("transport fixtures do not preserve request correlation ID")
    if accepted["job_id"] != event["job_id"]:
        raise AssertionError("job event does not correlate to the accepted job")

    check_request_semantics(valid_request)
    digest=check_request_digest(request_envelope)
    for label, envelope in (("accepted",accepted),("event",event),("result",result_envelope),("error",error_envelope)):
        if envelope["request_id"]!=request_envelope["request_id"] or envelope.get("operation")!="generate" or envelope["request_sha256"]!=digest:
            raise AssertionError(f"{label} is not bound to the original request")
    if result_envelope["payload"]["input_binding"]["request_sha256"]!=digest: raise AssertionError("result payload digest mismatch")
    check_result_semantics(valid_result, valid_request)
    check_result_request_binding(valid_result, valid_request, request_envelope)
    check_job_sequence(request_envelope,accepted,[event],result_envelope)
    recovered=copy.deepcopy(valid_result); requested=valid_request["parameters"]["seed"]
    recovered["seed_execution"]={"requested_seed":requested,"effective_seed":requested+1,"recovery_policy_id":"fixture-deterministic-recovery-v1","seed_attempts":[{"seed":requested,"returncode":2,"pass":False},{"seed":requested+1,"returncode":0,"pass":True}]}
    require_valid(result_schema,recovered,"recorded recovery")
    check_seed_execution(recovered,valid_request)
    bad_recovery=copy.deepcopy(recovered);bad_recovery["seed_execution"]["seed_attempts"][0]["pass"]=True
    require_semantically_invalid(lambda:check_seed_execution(bad_recovery,valid_request),"seed retry after a passing attempt")
    wrong_seed=copy.deepcopy(recovered);wrong_seed["seed_execution"]["effective_seed"]=requested+2
    require_semantically_invalid(lambda:check_seed_execution(wrong_seed,valid_request),"unrecorded effective seed")
    check_job_sequence(request_envelope,accepted,[event],error_envelope)
    wrong_job=copy.deepcopy(result_envelope);wrong_job["job_id"]="99999999-9999-4999-8999-999999999999"
    require_semantically_invalid(lambda:check_job_sequence(request_envelope,accepted,[event],wrong_job),"wrong terminal job ID")
    no_job=copy.deepcopy(error_envelope);no_job.pop("job_id")
    require_semantically_invalid(lambda:check_job_sequence(request_envelope,accepted,[event],no_job),"missing asynchronous terminal job ID")
    swapped=copy.deepcopy(valid_result)
    first,second=swapped["geometry"]["boundary_segments"][:2]
    first["source_parameter_start"],first["source_parameter_end"],second["source_parameter_start"],second["source_parameter_end"]=second["source_parameter_start"],second["source_parameter_end"],first["source_parameter_start"],first["source_parameter_end"]
    require_semantically_invalid(lambda:check_result_source_mapping(swapped,valid_request),"swapped intervals despite full coverage")
    rectangle={"outer_ring":[[0,0],[10,0],[10,10],[0,10]],"holes":[]}
    equal_area_but_wrong=[Polygon([(0,0),(5,0),(5,10),(0,10)]),Polygon([(0,0),(5,0),(5,10),(0,10)])]
    require_semantically_invalid(lambda:check_polygon_coverage(rectangle,equal_area_but_wrong,0.01),"equal area with overlap and void")
    check_polygon_coverage(rectangle,[Polygon([(0,0),(5,0),(5,10),(0,10)]),Polygon([(5,0),(10,0),(10,10),(5,10)])],0.01)

    # Owner-directed current visual iteration: style_priority reports grade
    # ratios without enforcing them. The same geometry/grades must fail when
    # the explicit enforce_targets mode is selected.
    style_priority_request = copy.deepcopy(valid_request)
    style_priority_request["parameters"]["grade_control_mode"] = "style_priority"
    ratio_outside_targets = copy.deepcopy(valid_result)
    for face, grade in zip(
        ratio_outside_targets["geometry"]["faces"], ("M", "P", "S")
    ):
        face["area_grade"] = grade
        face["number_class"] = grade
    ratio_outside_targets["grade_summary"] = {
        "P": {"area_mm2": 900000, "ratio": 0.5},
        "M": {"area_mm2": 630000, "ratio": 0.35},
        "S": {"area_mm2": 270000, "ratio": 0.15},
    }
    ratio_outside_targets["qa"]["design"]["result"] = "PASS"
    ratio_outside_targets["input_binding"]["grade_control_mode"] = "style_priority"
    check_result_semantics(ratio_outside_targets, style_priority_request)

    enforce_targets_request = copy.deepcopy(valid_request)
    enforce_targets_request["parameters"]["grade_control_mode"] = "enforce_targets"
    enforce_targets_result = copy.deepcopy(ratio_outside_targets)
    enforce_targets_result["input_binding"]["grade_control_mode"] = "enforce_targets"
    require_semantically_invalid(
        lambda: check_result_semantics(enforce_targets_result, enforce_targets_request),
        "enforced P/M/S ratios outside the accepted ranges",
    )

    missing_map=copy.deepcopy(valid_request);missing_map["boundary"]["regions"][0]["source_segment_mappings"].pop()
    require_semantically_invalid(lambda:source_mapping_index(missing_map),"missing source mapping")
    bad_param=copy.deepcopy(valid_request);bad_param["boundary"]["regions"][0]["source_segment_mappings"][0]["source_parameter_end"]=1.2
    require_semantically_invalid(lambda:source_mapping_index(bad_param),"source parameter out of range")
    dup_map=copy.deepcopy(valid_request);dup_map["boundary"]["regions"][0]["source_segment_mappings"][1]["segment_index"]=0
    require_semantically_invalid(lambda:source_mapping_index(dup_map),"duplicate ring segment mapping")
    wrong_project=copy.deepcopy(valid_result);wrong_project["input_binding"]["project_id"]="99999999-9999-4999-8999-999999999999"
    require_semantically_invalid(lambda:check_result_request_binding(wrong_project,valid_request,request_envelope),"result project mismatch")
    stale=copy.deepcopy(request_envelope);stale["payload"]["parameters"]["seed"]+=1
    require_semantically_invalid(lambda:check_request_digest(stale),"stale digest after request tampering")

    production_with_unapproved_policy = copy.deepcopy(valid_request)
    production_with_unapproved_policy["parameters"]["diagnostic_only"] = False
    require_invalid(
        request_schema,
        production_with_unapproved_policy,
        "production request with a non-approved tolerance policy",
    )

    require_valid(result_schema, invalid_topology, "schema-valid broken-topology fixture")
    require_semantically_invalid(
        lambda: check_result_semantics(invalid_topology, valid_request),
        "result with a missing seam endpoint node",
    )
    require_valid(result_schema, invalid_area, "schema-valid area-mismatch fixture")
    require_semantically_invalid(
        lambda: check_result_semantics(invalid_area, valid_request),
        "result with non-conserved face area",
    )

    print("PASS: Draft 2020-12 meta-schema validation (3 payload + 5 transport schemas)")
    print("PASS: generation payload positive/negative fixtures")
    print("PASS: request/accepted/event/result/error envelope fixtures and correlation")
    print("PASS: RFC 8785 request digest and receiver-side result binding")
    print("PASS: CAD source entity/span/ring-segment mapping and directed result intervals")
    print("PASS: negative missing/duplicate/out-of-range mapping, project mismatch and stale digest cases")
    print("PASS: 11 non-generation operations x request/result schemas and positive/negative fixtures")
    print("PASS: production request cannot use fixture-only/candidate tolerances")
    print("PASS: style_priority reports ratios without forcing them; enforce_targets applies accepted ranges")
    print("PASS: exact project/style/seed/tolerance input binding")
    print("PASS: face boundary cycles, endpoint nodes, unique shared seams and opposite traversal")
    print("PASS: one adjacency record per seam and exact node incidence")
    print("PASS: per-face area, region coverage conservation and P/M/S area summary")
    print("PASS: schema-valid negative topology and area fixtures are rejected semantically")
    print("NOTE: contract fixture validation is not runtime geometry, visual or fabrication acceptance")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Read-only G0 -> G1 boundary/provenance bridge diagnostics.

This module never invokes a G0 generator and never edits G0 artifacts.
It converts only existing G0 geometry records into a diagnostic G1 boundary
payload. Missing source provenance is a hard error, not something to infer.
"""
from __future__ import annotations

from collections import defaultdict, deque
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from uuid import UUID, uuid5
import json
import math

from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union

_NAMESPACE = UUID("e81a43ce-9021-4f10-b96b-820e0ecfbf19")
_JOIN_EPS = 1e-6
_INTERVAL_EPS = 1e-8


class G0BridgeError(ValueError):
    """G0 data cannot be represented faithfully by the G1 boundary contract."""


class MissingProvenanceError(G0BridgeError):
    """The G0 output does not retain the original CAD source mapping."""


def _uid(*parts: object) -> str:
    return str(uuid5(_NAMESPACE, "|".join(map(str, parts))))


def load_case(geometry_path: str | Path, report_path: str | Path) -> tuple[dict, dict]:
    geometry = json.loads(Path(geometry_path).read_text(encoding="utf-8"))
    report = json.loads(Path(report_path).read_text(encoding="utf-8"))
    return geometry, report


def _validate_edges(geometry: dict) -> tuple[dict[int, tuple[float, float]], list[dict], list[dict]]:
    """Canonicalize nodes by exact endpoint coordinate, not legacy node number.

    G0's 120m² JSON contains two reused legacy node IDs after final edge repair.
    The DXF endpoints themselves are exact and the independent readback passes.
    This adapter therefore derives stable local node identities from exact XY
    endpoint tuples; it does not snap or move coordinates.
    """
    edges = geometry.get("edges")
    count = geometry.get("stones")
    if not isinstance(edges, list) or not isinstance(count, int) or count <= 0:
        raise G0BridgeError("Missing or invalid G0 edges/stones")
    nodes: dict[int, tuple[float, float]] = {}
    coordinate_ids: dict[tuple[float, float], int] = {}
    legacy_id_coordinates: dict[int, set[tuple[float, float]]] = defaultdict(set)
    pairs: set[tuple[int, int]] = set()
    normalized_edges = []
    for index, edge in enumerate(edges):
        ids = edge.get("nodes")
        points = edge.get("points")
        owners = edge.get("owners")
        if not isinstance(ids, list) or len(ids) != 2 or ids[0] == ids[1]:
            raise G0BridgeError(f"edge {index}: invalid legacy endpoint node IDs")
        if not isinstance(points, list) or len(points) < 2:
            raise G0BridgeError(f"edge {index}: missing geometry")
        if not isinstance(owners, list) or len(owners) not in (1, 2):
            raise G0BridgeError(f"edge {index}: expected one boundary owner or two seam owners")
        if len(set(owners)) != len(owners) or any(not isinstance(i, int) or i < 0 or i >= count for i in owners):
            raise G0BridgeError(f"edge {index}: invalid face ownership")
        xy = []
        for point in points:
            if not isinstance(point, (list, tuple)) or len(point) != 2:
                raise G0BridgeError(f"edge {index}: expected planar XY coordinates")
            q = (float(point[0]), float(point[1]))
            if not all(math.isfinite(v) for v in q):
                raise G0BridgeError(f"edge {index}: non-finite coordinate")
            xy.append(q)
        canonical = []
        for legacy_id, point in zip(map(int, ids), (xy[0], xy[-1])):
            legacy_id_coordinates[legacy_id].add(point)
            if point not in coordinate_ids:
                node_id = len(coordinate_ids)
                coordinate_ids[point] = node_id
                nodes[node_id] = point
            canonical.append(coordinate_ids[point])
        pair = tuple(sorted(canonical))
        if pair[0] == pair[1]:
            raise G0BridgeError(f"edge {index}: collapsed canonical endpoints")
        if pair in pairs:
            raise G0BridgeError(f"duplicate physical edge between canonical nodes {pair}")
        pairs.add(pair)
        normalized = dict(edge)
        normalized["_g2_index"] = index
        normalized["_g2_nodes"] = canonical
        normalized_edges.append(normalized)
    collisions = [
        {"legacy_id": legacy_id, "distinct_coordinates": len(coordinates)}
        for legacy_id, coordinates in sorted(legacy_id_coordinates.items())
        if len(coordinates) > 1
    ]
    return nodes, normalized_edges, collisions

def _walk_cycle(edge_indices: list[int], edges: list[dict]) -> tuple[list[tuple[float, float]], list[tuple[int, bool]]]:
    if not edge_indices:
        raise G0BridgeError("empty boundary cycle")
    incidence: dict[int, list[int]] = defaultdict(list)
    for index in edge_indices:
        a, b = map(int, edges[index].get("_g2_nodes", edges[index]["nodes"]))
        incidence[a].append(index)
        incidence[b].append(index)
    if any(len(v) != 2 for v in incidence.values()):
        raise G0BridgeError("face/boundary ring is not a simple degree-2 cycle")
    start = min(incidence)
    current = start
    previous = None
    used: set[int] = set()
    uses: list[tuple[int, bool]] = []
    coords: list[tuple[float, float]] = []
    for _ in range(len(edge_indices)):
        candidates = sorted(i for i in incidence[current] if i != previous and i not in used)
        if not candidates:
            raise G0BridgeError("open or prematurely repeated cycle")
        index = candidates[0]
        edge = edges[index]
        a, b = map(int, edge.get("_g2_nodes", edge["nodes"]))
        forward = current == a
        if not forward and current != b:
            raise G0BridgeError("edge endpoint does not match cycle node")
        points = [tuple(map(float, p)) for p in edge["points"]]
        if not forward:
            points.reverse()
        if not coords:
            coords.extend(points)
        else:
            if math.dist(coords[-1], points[0]) > _JOIN_EPS:
                raise G0BridgeError("gap between consecutive edge geometries")
            coords.extend(points[1:])
        uses.append((index, forward))
        used.add(index)
        current = b if forward else a
        previous = index
        if current == start:
            break
    if used != set(edge_indices) or current != start:
        raise G0BridgeError("disconnected or non-closing cycle")
    if math.dist(coords[-1], coords[0]) > _JOIN_EPS:
        raise G0BridgeError("ring endpoint does not close")
    coords[-1] = coords[0]
    return coords, uses


def _coords_for_uses(uses: list[tuple[int, bool]], edges: list[dict]) -> list[tuple[float, float]]:
    coords: list[tuple[float, float]] = []
    for index, forward in uses:
        points = [tuple(map(float, p)) for p in edges[index]["points"]]
        if not forward:
            points.reverse()
        if not coords:
            coords.extend(points)
        else:
            if math.dist(coords[-1], points[0]) > _JOIN_EPS:
                raise G0BridgeError("reversed cycle has a coordinate gap")
            coords.extend(points[1:])
    if math.dist(coords[-1], coords[0]) > _JOIN_EPS:
        raise G0BridgeError("reversed cycle does not close")
    coords[-1] = coords[0]
    return coords


def _reverse_uses(uses: list[tuple[int, bool]]) -> list[tuple[int, bool]]:
    return [(index, not forward) for index, forward in reversed(uses)]


def _components(edge_indices: list[int], edges: list[dict]) -> list[list[int]]:
    incidence: dict[int, list[int]] = defaultdict(list)
    for index in edge_indices:
        a, b = map(int, edges[index].get("_g2_nodes", edges[index]["nodes"]))
        incidence[a].append(index)
        incidence[b].append(index)
    remaining = set(edge_indices)
    result = []
    while remaining:
        first = min(remaining)
        todo = [first]
        component = set()
        while todo:
            index = todo.pop()
            if index in component:
                continue
            component.add(index)
            a, b = map(int, edges[index].get("_g2_nodes", edges[index]["nodes"]))
            for node in (a, b):
                todo.extend(i for i in incidence[node] if i not in component)
        remaining.difference_update(component)
        result.append(sorted(component))
    return result


def _boundary_rings(edges: list[dict]) -> list[dict]:
    boundary_ids = [i for i, e in enumerate(edges) if len(e["owners"]) == 1]
    if not boundary_ids:
        raise G0BridgeError("no imported boundary edges")
    rings = []
    for component in _components(boundary_ids, edges):
        coords, uses = _walk_cycle(component, edges)
        polygon = Polygon(coords)
        if not polygon.is_valid or polygon.area <= 0:
            raise G0BridgeError("invalid boundary ring")
        rings.append({"coords": coords, "uses": uses, "area": polygon.area, "is_ccw": polygon.exterior.is_ccw})
    rings.sort(key=lambda r: -r["area"])
    outer = rings[0]
    if not outer["is_ccw"]:
        outer["uses"] = _reverse_uses(outer["uses"])
        outer["coords"] = _coords_for_uses(outer["uses"], edges)
        outer["is_ccw"] = True
    for ring in rings[1:]:
        if ring["is_ccw"]:
            ring["uses"] = _reverse_uses(ring["uses"])
            ring["coords"] = _coords_for_uses(ring["uses"], edges)
            ring["is_ccw"] = False
        if not Polygon(outer["coords"]).contains(Polygon(ring["coords"])):
            raise G0BridgeError("inner boundary ring is not contained by the outer ring")
    outer["role"], outer["ring_index"] = "outer", 0
    for index, ring in enumerate(rings[1:]):
        ring["role"], ring["ring_index"] = "hole", index
    return rings


def audit_topology(geometry: dict, report: dict | None = None) -> dict:
    """Verify the archived G0 face/seam network without regenerating it."""
    nodes, edges, legacy_collisions = _validate_edges(geometry)
    count = int(geometry["stones"])
    by_face: dict[int, list[int]] = defaultdict(list)
    for index, edge in enumerate(edges):
        for owner in edge["owners"]:
            by_face[owner].append(index)
    face_polygons = {}
    face_uses = {}
    for face_id in range(count):
        if face_id not in by_face:
            raise G0BridgeError(f"face {face_id} has no edges")
        coords, uses = _walk_cycle(by_face[face_id], edges)
        polygon = Polygon(coords)
        if not polygon.is_valid or polygon.area <= 0 or polygon.interiors:
            raise G0BridgeError(f"face {face_id} is not one valid simple stone")
        if not polygon.exterior.is_ccw:
            uses = _reverse_uses(uses)
            coords = _coords_for_uses(uses, edges)
            polygon = Polygon(coords)
        face_polygons[face_id] = polygon
        face_uses[face_id] = uses

    seam_directions: dict[int, list[int]] = defaultdict(list)
    for face_id, uses in face_uses.items():
        for edge_index, forward in uses:
            if len(edges[edge_index]["owners"]) == 2:
                seam_directions[edge_index].append(1 if forward else -1)
    for edge_index, directions in seam_directions.items():
        if len(directions) != 2 or sorted(directions) != [-1, 1]:
            raise G0BridgeError(f"shared seam {edge_index} is not referenced once in opposite directions")

    rings = _boundary_rings(edges)
    domain = Polygon(rings[0]["coords"], [r["coords"] for r in rings[1:]])
    if not domain.is_valid or domain.area <= 0:
        raise G0BridgeError("reconstructed source boundary is invalid")
    faces = [face_polygons[i] for i in range(count)]
    merged = unary_union(faces)
    coverage_delta = domain.symmetric_difference(merged).area
    overlap = sum(face.area for face in faces) - merged.area
    boundary_lines = unary_union([
        LineString(edges[i]["points"])
        for i, edge in enumerate(edges) if len(edge["owners"]) == 1
    ])
    boundary_drift = domain.boundary.hausdorff_distance(boundary_lines)
    degree: dict[int, int] = defaultdict(int)
    for edge in edges:
        for node in edge.get("_g2_nodes", edge["nodes"]):
            degree[int(node)] += 1
    four_way = sorted(node for node, value in degree.items() if value >= 4)
    if four_way:
        raise G0BridgeError(f"four-way or higher junctions found: {four_way[:12]}")

    max_face_area_delta = None
    report_stones = (report or {}).get("stones")
    if isinstance(report_stones, list):
        if len(report_stones) != count:
            raise G0BridgeError("G0 per-face report count differs from geometry")
        deltas = [
            abs(face_polygons[i].area - float(report_stones[i]["area_mm2"]))
            for i in range(count)
        ]
        max_face_area_delta = max(deltas, default=0.0)

    summary = {
        "faces": count,
        "nodes": len(nodes),
        "legacy_node_id_collisions": legacy_collisions,
        "shared_seams": sum(len(e["owners"]) == 2 for e in edges),
        "boundary_segments": sum(len(e["owners"]) == 1 for e in edges),
        "four_way_nodes": four_way,
        "max_node_degree": max(degree.values(), default=0),
        "coverage_delta_mm2": float(coverage_delta),
        "overlap_mm2": float(max(0.0, overlap)),
        "boundary_drift_mm": float(boundary_drift),
        "max_face_area_delta_mm2": max_face_area_delta,
        "source_ring_count": len(rings),
        "source_hole_count": len(rings) - 1,
        "topology_valid": bool(
            coverage_delta <= 1e-3 and abs(overlap) <= 1e-3
            and boundary_drift <= 1e-6 and not four_way
        ),
    }
    if report and report.get("faces") is not None and int(report["faces"]) != count:
        raise G0BridgeError("G0 report face count differs from geometry")
    if max_face_area_delta is not None and max_face_area_delta > 0.1:
        raise G0BridgeError(f"per-face area mismatch exceeds 0.1 mm²: {max_face_area_delta}")
    if not summary["topology_valid"]:
        raise G0BridgeError(f"topology audit failed: {summary}")
    return summary


def build_g1_boundary(geometry: dict, report: dict) -> dict:
    """Build the G1 boundary request object from G0 native provenance.

    A G0 output without source_entities/spans/source_interval is rejected.
    The G0 report's chord_limit_mm is recorded as a conservative upper bound;
    this is not a claim that native CAD re-evaluation has already been run.
    """
    source_sha = geometry.get("input_sha256")
    if not isinstance(source_sha, str) or len(source_sha) != 64:
        raise MissingProvenanceError("G0 output has no original source asset SHA-256")
    try:
        int(source_sha, 16)
    except ValueError as exc:
        raise MissingProvenanceError("G0 source asset SHA-256 is invalid") from exc
    entities = geometry.get("source_entities")
    spans = geometry.get("spans")
    origin = geometry.get("origin_mm")
    chord_bound = report.get("chord_limit_mm")
    if not isinstance(entities, list) or not entities or not isinstance(spans, list) or not spans:
        raise MissingProvenanceError("G0 output has no source_entities/source_spans catalogue")
    if not isinstance(origin, list) or len(origin) != 2:
        raise MissingProvenanceError("G0 output has no source-to-project origin transform")
    if not isinstance(chord_bound, (int, float)) or chord_bound <= 0:
        raise MissingProvenanceError("G0 report has no positive native curve chord-error bound")

    entity_by_handle = {}
    g1_entities = []
    for entity in entities:
        handle = str(entity.get("handle", ""))
        kind = str(entity.get("type", ""))
        if not handle or handle in entity_by_handle:
            raise G0BridgeError("duplicate or empty source entity handle")
        if not kind or not isinstance(entity.get("layer"), str):
            raise G0BridgeError(f"source entity {handle} is incomplete")
        entity_by_handle[handle] = entity
        g1_entities.append({"handle": handle, "entity_type": kind, "layer": entity["layer"]})

    g1_spans = []
    for index, span in enumerate(spans):
        handle = str(span.get("handle", ""))
        interval = span.get("interval")
        if handle not in entity_by_handle or not isinstance(interval, list) or len(interval) != 2:
            raise G0BridgeError(f"source span {index} has no valid source entity/domain")
        lo, hi = map(float, interval)
        if not math.isfinite(lo) or not math.isfinite(hi) or hi <= lo:
            raise G0BridgeError(f"source span {index} has invalid parameter domain")
        g1_spans.append({
            "span_index": index,
            "source_handle": handle,
            "part_index": int(span.get("part", 0)),
            "curve_kind": str(span.get("kind", "")),
            "parameter_domain": [lo, hi],
        })

    _, edges, _ = _validate_edges(geometry)
    rings = _boundary_rings(edges)
    mappings = []
    coverage: dict[int, list[tuple[float, float]]] = defaultdict(list)
    for ring in rings:
        for segment_index, (edge_index, forward) in enumerate(ring["uses"]):
            edge = edges[edge_index]
            interval = edge.get("source_interval")
            if not isinstance(interval, list) or len(interval) != 3:
                raise MissingProvenanceError(f"boundary edge {edge_index} has no source_interval")
            span_index = int(interval[0])
            if span_index < 0 or span_index >= len(g1_spans):
                raise G0BridgeError(f"boundary edge {edge_index} references unknown source span")
            t0, t1 = float(interval[1]), float(interval[2])
            if not math.isfinite(t0) or not math.isfinite(t1) or abs(t1 - t0) <= _INTERVAL_EPS:
                raise G0BridgeError(f"boundary edge {edge_index} has a collapsed source interval")
            stored_direction = 1 if t1 > t0 else -1
            if int(edge.get("source_direction", stored_direction)) != stored_direction:
                raise G0BridgeError(f"boundary edge {edge_index} source direction disagrees with interval")
            domain = g1_spans[span_index]["parameter_domain"]
            if min(t0, t1) < domain[0] - _INTERVAL_EPS or max(t0, t1) > domain[1] + _INTERVAL_EPS:
                raise G0BridgeError(f"boundary edge {edge_index} source interval exceeds its span")
            start, end = (t0, t1) if forward else (t1, t0)
            direction = 1 if end > start else -1
            coverage[span_index].append((min(start, end), max(start, end)))
            mappings.append({
                "id": _uid(source_sha, "source-map", edge_index),
                "ring_role": ring["role"],
                "ring_index": ring["ring_index"],
                "segment_index": segment_index,
                "source_span_index": span_index,
                "source_parameter_start": start,
                "source_parameter_end": end,
                "source_direction": direction,
                "curve_approximation_chord_error_mm": float(chord_bound),
            })

    if len(mappings) != sum(len(r["uses"]) for r in rings):
        raise G0BridgeError("not every imported boundary edge has exactly one source mapping")
    for span_index, span in enumerate(g1_spans):
        intervals = sorted(coverage.get(span_index, []))
        if not intervals:
            raise MissingProvenanceError(f"source span {span_index} is not represented on the boundary")
        cursor = span["parameter_domain"][0]
        for start, end in intervals:
            if abs(start - cursor) > _INTERVAL_EPS:
                raise G0BridgeError(f"source span {span_index} has a parameter gap/overlap at {cursor}")
            cursor = end
        if abs(cursor - span["parameter_domain"][1]) > _INTERVAL_EPS:
            raise G0BridgeError(f"source span {span_index} is not fully mapped")

    ox, oy = map(float, origin)
    transform_id = _uid(source_sha, "source-to-project", ox, oy)
    transform = {
        "transform_id": transform_id,
        "matrix_3x3": [[1.0, 0.0, -ox], [0.0, 1.0, -oy], [0.0, 0.0, 1.0]],
    }
    outer = rings[0]["coords"][:-1]
    holes = [ring["coords"][:-1] for ring in rings[1:]]
    region = {
        "id": _uid(source_sha, "region", 0),
        "outer_ring": [list(p) for p in outer],
        "holes": [[list(p) for p in hole] for hole in holes],
        "source_segment_mappings": mappings,
    }
    return {
        "revision": 1,
        "source_asset_sha256": source_sha,
        "regions": [region],
        "preserve_external_boundary": True,
        "source_units": "mm",
        "source_to_project_transform": transform,
        "source_entities": g1_entities,
        "source_spans": g1_spans,
        "_diagnostic_evidence": {
            "source_mapping_count": len(mappings),
            "source_span_count": len(g1_spans),
            "chord_error_value_is_upper_bound": True,
            "native_curve_re_evaluation_performed": False,
        },
    }


def build_diagnostic_request(boundary: dict, geometry: dict, example: dict, schema: dict) -> dict:
    """Create a schema-valid diagnostic request; never production-approved."""
    from jsonschema import Draft202012Validator

    request = deepcopy(example)
    request["boundary"] = {k: v for k, v in boundary.items() if not k.startswith("_")}
    request["style"]["profile_id"] = str(geometry.get("style", "G0-fixture"))
    request["style"]["source_image_sha256"] = str(geometry.get("style_sha", ""))
    request["parameters"]["seed"] = int(geometry.get("seed", request["parameters"]["seed"]))
    request["parameters"]["diagnostic_only"] = True
    request["fabrication"]["stock_specs"] = []
    request["fabrication"]["stone_limits"] = {
        "maximum_area_mm2": None,
        "maximum_length_mm": None,
        "maximum_width_mm": None,
        "minimum_effective_width_mm": None,
        "minimum_neck_width_mm": None,
        "maximum_aspect_ratio": None,
    }
    request["fabrication"]["process_policy_version"] = None
    Draft202012Validator(schema).validate(request)
    return request

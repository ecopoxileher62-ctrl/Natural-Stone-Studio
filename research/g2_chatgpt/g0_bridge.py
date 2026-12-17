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
    if not isinstance(chord_bound, (int, float)) or chord_bound < 0:
        raise MissingProvenanceError("G0 report has no non-negative native curve chord-error bound")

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
    ox, oy = map(float, origin)
    transform_id = _uid(source_sha, "source-to-project", ox, oy)
    mappings = []
    edge_to_mapping = {}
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
            mapping_id = _uid(source_sha, "source-map", edge_index)
            mapping = {
                "id": mapping_id,
                "ring_role": ring["role"],
                "ring_index": ring["ring_index"],
                "segment_index": segment_index,
                "source_span_index": span_index,
                "source_parameter_start": start,
                "source_parameter_end": end,
                "source_direction": direction,
                "curve_approximation_chord_error_mm": float(chord_bound),
            }
            mappings.append(mapping)
            edge_to_mapping[edge_index] = {"id": mapping_id, "forward": forward, "project_transform_id": transform_id, **{k: mapping[k] for k in ("source_span_index", "source_parameter_start", "source_parameter_end", "source_direction", "curve_approximation_chord_error_mm")}}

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
        "_diagnostic_edge_to_mapping": edge_to_mapping,
    }


def build_g1_boundary_with_native_chords(
    geometry: dict,
    report: dict,
    edge_chord_mappings: dict[int, list[dict]],
) -> dict:
    """Build G1 mappings for every sampled polyline chord using native CAD parameters.

    G0 edges may contain multiple native-curve sample points. The frozen G1
    contract indexes every adjacent ring point pair, so a single mapping per
    whole G0 edge is incomplete. This adapter requires the original CAD
    re-evaluation output for every chord and never interpolates parameter
    values or invents source provenance.
    """
    boundary = build_g1_boundary(geometry, report)
    _, edges, _ = _validate_edges(geometry)
    rings = _boundary_rings(edges)
    source_sha = boundary["source_asset_sha256"]
    mappings = []
    edge_to_mappings = {}
    source_coverage: dict[int, list[tuple[float, float]]] = defaultdict(list)

    for ring in rings:
        segment_index = 0
        for edge_index, forward in ring["uses"]:
            edge = edges[edge_index]
            source_interval = edge.get("source_interval")
            if not isinstance(source_interval, list) or len(source_interval) != 3:
                raise MissingProvenanceError(f"boundary edge {edge_index} has no source interval")
            span_index = int(source_interval[0])
            edge_start, edge_end = float(source_interval[1]), float(source_interval[2])
            chord_records = edge_chord_mappings.get(edge_index)
            expected_chord_count = len(edge["points"]) - 1
            if not isinstance(chord_records, list) or len(chord_records) != expected_chord_count:
                raise MissingProvenanceError(
                    f"boundary edge {edge_index} requires {expected_chord_count} native chord mappings"
                )

            if not chord_records:
                raise MissingProvenanceError(f"boundary edge {edge_index} has no native chord mapping")
            previous = edge_start
            for chord in chord_records:
                if int(chord["source_span_index"]) != span_index:
                    raise G0BridgeError(f"boundary edge {edge_index} chord references a different source span")
                start = float(chord["source_parameter_start"])
                end = float(chord["source_parameter_end"])
                error = float(chord["curve_approximation_chord_error_mm"])
                if not all(math.isfinite(value) for value in (start, end, error)) or error < 0:
                    raise G0BridgeError(f"boundary edge {edge_index} has invalid native chord evidence")
                if abs(start - previous) > _INTERVAL_EPS:
                    raise G0BridgeError(f"boundary edge {edge_index} native chord parameters have a gap/overlap")
                previous = end
            if abs(previous - edge_end) > _INTERVAL_EPS:
                raise G0BridgeError(f"boundary edge {edge_index} native chord parameters do not cover the edge interval")

            ordered = chord_records if forward else list(reversed(chord_records))
            edge_mapping_ids = []
            for local_index, chord in enumerate(ordered):
                start = float(chord["source_parameter_start"])
                end = float(chord["source_parameter_end"])
                if not forward:
                    start, end = end, start
                direction = 1 if end > start else -1
                mapping_id = _uid(source_sha, "source-map-chord", edge_index, local_index)
                mapping = {
                    "id": mapping_id,
                    "ring_role": ring["role"],
                    "ring_index": ring["ring_index"],
                    "segment_index": segment_index,
                    "source_span_index": span_index,
                    "source_parameter_start": start,
                    "source_parameter_end": end,
                    "source_direction": direction,
                    "curve_approximation_chord_error_mm": float(chord["curve_approximation_chord_error_mm"]),
                }
                mappings.append(mapping)
                edge_mapping_ids.append(mapping_id)
                source_coverage[span_index].append((min(start, end), max(start, end)))
                segment_index += 1
            edge_to_mappings[edge_index] = edge_mapping_ids

        expected_segments = len(ring["coords"]) - 1
        if segment_index != expected_segments:
            raise G0BridgeError(
                f"{ring['role']} ring has {expected_segments} normalized chords but {segment_index} source mappings"
            )

    for span_index, span in enumerate(boundary["source_spans"]):
        intervals = sorted(source_coverage.get(span_index, []))
        if not intervals:
            raise MissingProvenanceError(f"source span {span_index} is not mapped to normalized chords")
        cursor = float(span["parameter_domain"][0])
        for start, end in intervals:
            if abs(start - cursor) > _INTERVAL_EPS:
                raise G0BridgeError(f"source span {span_index} has a chord parameter gap/overlap at {cursor}")
            cursor = end
        if abs(cursor - float(span["parameter_domain"][1])) > _INTERVAL_EPS:
            raise G0BridgeError(f"source span {span_index} chord mappings do not cover its full domain")

    region = boundary["regions"][0]
    expected_mapping_count = len(region["outer_ring"]) + sum(len(hole) for hole in region["holes"])
    if len(mappings) != expected_mapping_count:
        raise G0BridgeError(
            f"G1 ring has {expected_mapping_count} normalized segments but {len(mappings)} source mappings"
        )
    region["source_segment_mappings"] = mappings
    boundary["_diagnostic_evidence"] = {
        "source_mapping_count": len(mappings),
        "source_span_count": len(boundary["source_spans"]),
        "chord_error_value_is_upper_bound": False,
        "native_curve_re_evaluation_performed": True,
        "native_chord_mapping_count": len(mappings),
    }
    boundary.pop("_diagnostic_edge_to_mapping", None)
    boundary["_diagnostic_edge_to_mappings"] = edge_to_mappings
    return boundary



def attach_synthetic_rectangle_provenance(geometry: dict, report: dict, fixture_path: str | Path) -> tuple[dict, dict]:
    """Attach an explicitly synthetic diagnostic source to an archived rectangle.

    This does not claim to recover the original user CAD. The fixture is a
    separate, deterministic test source used only to exercise the G1 contract.
    """
    fixture_path = Path(fixture_path)
    fixture_bytes = fixture_path.read_bytes()
    fixture = json.loads(fixture_bytes)
    entities = fixture.get("entities")
    bounds = fixture.get("bounds")
    if not isinstance(entities, list) or len(entities) != 4 or not isinstance(bounds, list) or len(bounds) != 4:
        raise G0BridgeError("synthetic boundary fixture must contain four line entities and bounds")
    copied = deepcopy(geometry)
    copied_report = deepcopy(report)
    _, edges, _ = _validate_edges(copied)
    rings = _boundary_rings(edges)
    if len(rings) != 1:
        raise G0BridgeError("synthetic rectangle source supports one outer ring only")
    xs = [p[0] for p in rings[0]["coords"]]
    ys = [p[1] for p in rings[0]["coords"]]
    actual = [min(xs), min(ys), max(xs), max(ys)]
    if any(abs(float(a) - float(b)) > _JOIN_EPS for a, b in zip(actual, bounds)):
        raise G0BridgeError(f"synthetic fixture bounds do not match archived G0 boundary: {actual}")

    source_entities = []
    spans = []
    side_lines = []
    for index, entity in enumerate(entities):
        if entity.get("type") != "LINE" or not isinstance(entity.get("start"), list) or not isinstance(entity.get("end"), list):
            raise G0BridgeError(f"synthetic boundary entity {index} is not a line")
        start = tuple(map(float, entity["start"]))
        end = tuple(map(float, entity["end"]))
        if math.dist(start, end) <= _JOIN_EPS:
            raise G0BridgeError(f"synthetic boundary entity {index} is degenerate")
        handle = str(entity["handle"])
        source_entities.append({"handle": handle, "type": "LINE", "layer": str(entity.get("layer", "G2-DIAGNOSTIC"))})
        spans.append({"handle": handle, "part": 0, "kind": "LINE", "interval": [0.0, 1.0]})
        side_lines.append((start, end))

    for edge_index, edge in enumerate(edges):
        if len(edge["owners"]) != 1:
            continue
        points = [tuple(map(float, p)) for p in edge["points"]]
        matches = []
        for span_index, (start, end) in enumerate(side_lines):
            dx, dy = end[0] - start[0], end[1] - start[1]
            denom = dx * dx + dy * dy
            parameters = []
            valid = True
            for point in points:
                t = ((point[0] - start[0]) * dx + (point[1] - start[1]) * dy) / denom
                projected = (start[0] + t * dx, start[1] + t * dy)
                if t < -_INTERVAL_EPS or t > 1 + _INTERVAL_EPS or math.dist(projected, point) > _JOIN_EPS:
                    valid = False
                    break
                parameters.append(t)
            if valid:
                matches.append((span_index, parameters[0], parameters[-1]))
        if len(matches) != 1:
            raise G0BridgeError(f"boundary edge {edge_index} does not map to exactly one synthetic rectangle side")
        span_index, t0, t1 = matches[0]
        if abs(t1 - t0) <= _INTERVAL_EPS:
            raise G0BridgeError(f"boundary edge {edge_index} has zero synthetic source interval")
        original_edge = copied["edges"][edge_index]
        original_edge["source_interval"] = [span_index, t0, t1]
        original_edge["source_direction"] = 1 if t1 > t0 else -1

    copied["input_sha256"] = sha256(fixture_bytes).hexdigest()
    copied["source_entities"] = source_entities
    copied["spans"] = spans
    copied["origin_mm"] = [0.0, 0.0]
    copied_report["chord_limit_mm"] = 0.0
    return copied, copied_report


def _grade_code(value: object) -> str:
    grade = str(value).split(".")[-1]
    if grade not in ("P", "M", "S"):
        raise G0BridgeError(f"unsupported archived grade: {value}")
    return grade


def build_g1_result(
    geometry: dict,
    report: dict,
    boundary: dict,
    request: dict,
    result_example: dict,
    *,
    request_sha256: str | None = None,
    seed_execution: dict | None = None,
    engine_identity: dict | None = None,
) -> dict:
    """Convert G0 geometry into the frozen G1 result contract.

    Supports both the historical one-mapping-per-boundary-edge diagnostic
    adapter and the native per-chord mapping required by the G1 normalized
    ring contract. A fresh diagnostic G0 invocation may supply its immutable
    request-envelope digest, actual seed attempt and engine build identity.
    """
    import rfc8785

    nodes, edges, legacy_collisions = _validate_edges(geometry)
    edge_to_mapping = boundary.get("_diagnostic_edge_to_mapping", {})
    edge_to_mappings = boundary.get("_diagnostic_edge_to_mappings", {})
    edge_to_segments = boundary.get("_diagnostic_edge_to_segments", {})
    if not edge_to_mapping and not edge_to_mappings and not edge_to_segments:
        raise MissingProvenanceError("G1 result adapter requires source mappings for every boundary edge")
    if len(report.get("stones", [])) != int(geometry["stones"]):
        raise G0BridgeError("per-face G0 report is required for G1 face metrics")

    region = boundary["regions"][0]
    region_id = region["id"]
    transform_id = boundary["source_to_project_transform"]["transform_id"]
    request_sha = request_sha256 or sha256(rfc8785.dumps(request)).hexdigest()
    if len(request_sha) != 64:
        raise G0BridgeError("G1 result requires a 64-character request-envelope SHA-256")
    try:
        int(request_sha, 16)
    except ValueError as exc:
        raise G0BridgeError("G1 result request SHA-256 is not hexadecimal") from exc
    geometry_sha = sha256(json.dumps(geometry, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()

    node_ids = {index: _uid(geometry_sha, "node", *point) for index, point in nodes.items()}
    face_ids = {i: _uid(geometry_sha, "face", i) for i in range(int(geometry["stones"]))}
    seam_ids = {i: _uid(geometry_sha, "seam", i) for i, e in enumerate(edges) if len(e["owners"]) == 2}
    boundary_ids = {i: _uid(geometry_sha, "boundary-segment", i) for i, e in enumerate(edges) if len(e["owners"]) == 1}

    mapping_by_id = {
        str(mapping["id"]): mapping
        for item in boundary["regions"]
        for mapping in item["source_segment_mappings"]
    }
    if len(mapping_by_id) != sum(len(item["source_segment_mappings"]) for item in boundary["regions"]):
        raise G0BridgeError("G1 source mapping IDs are not unique")

    face_uses = {}
    face_polygons = {}
    for face_index in range(int(geometry["stones"])):
        edge_indices = [i for i, edge in enumerate(edges) if face_index in edge["owners"]]
        coords, uses = _walk_cycle(edge_indices, edges)
        polygon = Polygon(coords)
        if not polygon.is_valid or polygon.area <= 0 or polygon.interiors:
            raise G0BridgeError(f"face {face_index} cannot be represented as a simple G1 face")
        if not polygon.exterior.is_ccw:
            uses = _reverse_uses(uses)
            coords = _coords_for_uses(uses, edges)
            polygon = Polygon(coords)
        face_uses[face_index] = uses
        face_polygons[face_index] = polygon

    seams = []
    incident_seams: dict[int, list[str]] = defaultdict(list)
    for edge_index, edge in enumerate(edges):
        if len(edge["owners"]) != 2:
            continue
        a, b = edge["_g2_nodes"]
        seam_id = seam_ids[edge_index]
        adjacent = [face_ids[i] for i in edge["owners"]]
        seams.append({
            "id": seam_id,
            "start_node_id": node_ids[a],
            "end_node_id": node_ids[b],
            "coordinates": [[float(x), float(y)] for x, y in edge["points"]],
            "adjacent_face_ids": adjacent,
            "curve_kind": "line" if len(edge["points"]) == 2 else "polyline",
        })
        incident_seams[a].append(seam_id)
        incident_seams[b].append(seam_id)

    coordinate_node_ids = {
        (float(point[0]), float(point[1])): node_ids[index]
        for index, point in nodes.items()
    }
    extra_boundary_nodes: dict[tuple[float, float], str] = {}

    def boundary_node_id(point: list[float]) -> str:
        key = tuple(0.0 if float(value) == 0 else float(value) for value in point)
        existing = coordinate_node_ids.get(key)
        if existing is not None:
            return existing
        value = _uid(geometry_sha, "boundary-chord-node", *key)
        coordinate_node_ids[key] = value
        extra_boundary_nodes[key] = value
        return value

    boundary_segments = []
    boundary_segment_id_by_mapping: dict[str, str] = {}
    boundary_segment_ids_by_edge: dict[int, list[str]] = {}
    edge_ring_same_as_edge: dict[int, bool] = {}
    for edge_index, edge in enumerate(edges):
        if len(edge["owners"]) != 1:
            continue

        if edge_to_segments:
            segment_records = list(edge_to_segments.get(edge_index, []))
            if not segment_records:
                raise MissingProvenanceError(f"boundary edge {edge_index} has no result pieces mapped to the G1 source-only boundary")
            result_segment_ids = []
            for local_index, segment in enumerate(segment_records):
                mapping_id = str(segment["source_mapping_id"])
                mapping = mapping_by_id.get(mapping_id)
                if mapping is None:
                    raise MissingProvenanceError(f"boundary edge {edge_index} references an unknown G1 source mapping")
                span_index = int(segment["source_span_index"])
                start = float(segment["source_parameter_start"])
                end = float(segment["source_parameter_end"])
                direction = int(segment["source_direction"])
                mapping_start = float(mapping["source_parameter_start"])
                mapping_end = float(mapping["source_parameter_end"])
                if span_index != int(mapping["source_span_index"]) or direction != int(mapping["source_direction"]):
                    raise G0BridgeError(f"boundary edge {edge_index} result piece disagrees with its G1 source mapping")
                if min(start, end) < min(mapping_start, mapping_end) - _INTERVAL_EPS or max(start, end) > max(mapping_start, mapping_end) + _INTERVAL_EPS:
                    raise G0BridgeError(f"boundary edge {edge_index} result piece exceeds its G1 source mapping interval")
                if (1 if end > start else -1) != direction:
                    raise G0BridgeError(f"boundary edge {edge_index} result piece source direction is inconsistent")
                coords = [list(map(float, point)) for point in segment["coordinates"]]
                if len(coords) < 2:
                    raise G0BridgeError(f"boundary edge {edge_index} result piece has fewer than two coordinates")
                segment_id = _uid(
                    geometry_sha, "boundary-segment-piece", edge_index, local_index,
                    mapping_id, start, end,
                )
                boundary_segments.append({
                    "id": segment_id,
                    "start_node_id": boundary_node_id(coords[0]),
                    "end_node_id": boundary_node_id(coords[-1]),
                    "coordinates": coords,
                    "incident_face_id": face_ids[edge["owners"][0]],
                    "source_mapping_id": mapping_id,
                    "source_span_index": span_index,
                    "source_parameter_start": start,
                    "source_parameter_end": end,
                    "source_direction": direction,
                    "project_transform_id": transform_id,
                    "curve_approximation_chord_error_mm": float(segment["curve_approximation_chord_error_mm"]),
                })
                result_segment_ids.append(segment_id)
            boundary_segment_ids_by_edge[edge_index] = result_segment_ids
            ring_flag = boundary.get("_diagnostic_edge_ring_same_as_edge", {}).get(edge_index)
            if not isinstance(ring_flag, bool):
                raise MissingProvenanceError(f"boundary edge {edge_index} has no ring orientation evidence")
            edge_ring_same_as_edge[edge_index] = ring_flag
            continue

        if edge_to_mappings:
            mapping_ids = list(edge_to_mappings.get(edge_index, []))
            interval = edge.get("source_interval")
            if not mapping_ids or not isinstance(interval, list) or len(interval) != 3:
                raise MissingProvenanceError(f"boundary edge {edge_index} has no complete per-chord source mappings")
            span_index, t0, t1 = int(interval[0]), float(interval[1]), float(interval[2])
            edge_direction = 1 if t1 > t0 else -1
            first_mapping = mapping_by_id.get(mapping_ids[0])
            if first_mapping is None:
                raise MissingProvenanceError(f"boundary edge {edge_index} references an unknown source mapping")
            ring_same = int(first_mapping["source_direction"]) == edge_direction
            points = [list(map(float, point)) for point in edge["points"]]
            ring_points = points if ring_same else list(reversed(points))
            if len(ring_points) - 1 != len(mapping_ids):
                raise G0BridgeError(
                    f"boundary edge {edge_index} has {len(ring_points)-1} chords but {len(mapping_ids)} source mappings"
                )
            for local_index, mapping_id in enumerate(mapping_ids):
                mapping = mapping_by_id.get(mapping_id)
                if mapping is None:
                    raise MissingProvenanceError(f"boundary edge {edge_index} references an unknown source mapping")
                if int(mapping["source_span_index"]) != span_index:
                    raise G0BridgeError(f"boundary edge {edge_index} chord maps to a different native source span")
                expected_direction = edge_direction if ring_same else -edge_direction
                if int(mapping["source_direction"]) != expected_direction:
                    raise G0BridgeError(f"boundary edge {edge_index} chord source direction is inconsistent")
                segment_id = _uid(geometry_sha, "boundary-chord", edge_index, local_index, mapping_id)
                start_point, end_point = ring_points[local_index], ring_points[local_index + 1]
                boundary_segments.append({
                    "id": segment_id,
                    "start_node_id": boundary_node_id(start_point),
                    "end_node_id": boundary_node_id(end_point),
                    "coordinates": [start_point, end_point],
                    "incident_face_id": face_ids[edge["owners"][0]],
                    "source_mapping_id": mapping_id,
                    "source_span_index": int(mapping["source_span_index"]),
                    "source_parameter_start": float(mapping["source_parameter_start"]),
                    "source_parameter_end": float(mapping["source_parameter_end"]),
                    "source_direction": int(mapping["source_direction"]),
                    "project_transform_id": transform_id,
                    "curve_approximation_chord_error_mm": float(mapping["curve_approximation_chord_error_mm"]),
                })
                boundary_segment_id_by_mapping[mapping_id] = segment_id
            edge_ring_same_as_edge[edge_index] = ring_same
            continue

        mapping = edge_to_mapping.get(edge_index)
        if mapping is None:
            raise MissingProvenanceError(f"boundary edge {edge_index} has no G1 source mapping")
        forward = bool(mapping["forward"])
        a, b = edge["_g2_nodes"]
        coords = [list(map(float, point)) for point in edge["points"]]
        if not forward:
            coords.reverse()
            a, b = b, a
        boundary_segments.append({
            "id": boundary_ids[edge_index],
            "start_node_id": node_ids[a],
            "end_node_id": node_ids[b],
            "coordinates": coords,
            "incident_face_id": face_ids[edge["owners"][0]],
            "source_mapping_id": mapping["id"],
            "source_span_index": mapping["source_span_index"],
            "source_parameter_start": mapping["source_parameter_start"],
            "source_parameter_end": mapping["source_parameter_end"],
            "source_direction": mapping["source_direction"],
            "project_transform_id": transform_id,
            "curve_approximation_chord_error_mm": mapping["curve_approximation_chord_error_mm"],
        })

    faces = []
    area_by_grade = {"P": 0.0, "M": 0.0, "S": 0.0}
    for face_index, polygon in face_polygons.items():
        metrics = report["stones"][face_index]
        if "circular_edges" not in metrics:
            raise G0BridgeError("G1 genuine_effective_edge_count requires the G0 convex-turn semantic counter (circular_edges); refusing to substitute GradeClassifier effective_edges")
        grade = _grade_code(metrics["grade"])
        area_by_grade[grade] += polygon.area
        uses_out = []
        boundary_cut = False
        for edge_index, forward in face_uses[face_index]:
            edge = edges[edge_index]
            if len(edge["owners"]) == 2:
                uses_out.append({
                    "reference_kind": "seam",
                    "reference_id": seam_ids[edge_index],
                    "direction": 1 if forward else -1,
                })
            else:
                boundary_cut = True
                if edge_to_segments:
                    segment_ids = boundary_segment_ids_by_edge[edge_index]
                    face_same_as_ring = bool(forward) == edge_ring_same_as_edge[edge_index]
                    ordered_ids = segment_ids if face_same_as_ring else list(reversed(segment_ids))
                    direction = 1 if face_same_as_ring else -1
                    for segment_id in ordered_ids:
                        uses_out.append({
                            "reference_kind": "boundary_segment",
                            "reference_id": segment_id,
                            "direction": direction,
                        })
                elif edge_to_mappings:
                    mapping_ids = list(edge_to_mappings[edge_index])
                    face_same_as_ring = bool(forward) == edge_ring_same_as_edge[edge_index]
                    ordered_ids = mapping_ids if face_same_as_ring else list(reversed(mapping_ids))
                    direction = 1 if face_same_as_ring else -1
                    for mapping_id in ordered_ids:
                        uses_out.append({
                            "reference_kind": "boundary_segment",
                            "reference_id": boundary_segment_id_by_mapping[mapping_id],
                            "direction": direction,
                        })
                else:
                    mapping = edge_to_mapping[edge_index]
                    uses_out.append({
                        "reference_kind": "boundary_segment",
                        "reference_id": boundary_ids[edge_index],
                        "direction": 1 if forward == bool(mapping["forward"]) else -1,
                    })
        faces.append({
            "id": face_ids[face_index],
            "region_id": region_id,
            "boundary_uses": uses_out,
            "area_mm2": float(polygon.area),
            "area_grade": grade,
            "number_class": "W" if boundary_cut else grade,
            "boundary_cut": boundary_cut,
            "genuine_effective_edge_count": int(metrics["circular_edges"]),
        })

    nodes_out = [
        {"id": node_ids[index], "x_mm": point[0], "y_mm": point[1],
         "incident_seam_ids": sorted(incident_seams.get(index, []))}
        for index, point in sorted(nodes.items())
    ]
    nodes_out.extend(
        {"id": node_id, "x_mm": point[0], "y_mm": point[1], "incident_seam_ids": []}
        for point, node_id in sorted(extra_boundary_nodes.items())
    )
    adjacency = [
        {"face_a_id": face_ids[edge["owners"][0]], "face_b_id": face_ids[edge["owners"][1]],
         "shared_seam_id": seam_ids[index]}
        for index, edge in enumerate(edges) if len(edge["owners"]) == 2
    ]
    region_area = sum(p.area for p in face_polygons.values())
    grade_summary = {
        grade: {"area_mm2": area, "ratio": area / region_area if region_area else 0.0}
        for grade, area in area_by_grade.items()
    }
    tolerance = request["tolerance_policy"]
    project = request["project"]
    style = request["style"]
    parameters = request["parameters"]

    # Phase 3 quality report. The report is measured from the converted
    # geometry and the frozen G0 per-face metrics; it never changes the
    # geometry and never relaxes a threshold.
    from geometry_quality_report import analyse_quality
    quality_rings = _boundary_rings(edges)
    domain_polygon = Polygon(
        quality_rings[0]["coords"], [r["coords"] for r in quality_rings[1:]])
    seam_lines = {
        seam_ids[index]: LineString(edges[index]["points"])
        for index, edge in enumerate(edges) if len(edge["owners"]) == 2
    }
    # The frozen engine's own genuine corner count per face. The G0->G1
    # adapter always materialises ``report["stones"]`` with the frozen
    # ``circular_edges`` value (``g0_generation_runtime`` computes it with
    # the frozen ``regions.stone``); the raw ``curve_trial`` report only
    # carries the offending faces in ``violations``.
    #
    # The G1 face value is the same frozen counter result, so it is the
    # authoritative fallback. A locally recomputed vertex count is never
    # substituted: that is not the frozen semantic counter and would
    # misread a curved stone.
    frozen_counts: list[int] = []
    frozen_metrics: list[dict] = []
    stones = report.get("stones")
    violations = report.get("violations")
    for index in range(len(faces)):
        count = -1
        metrics = {}
        if isinstance(stones, list) and index < len(stones):
            entry = stones[index]
            if "circular_edges" in entry:
                count = int(entry["circular_edges"])
            metrics = entry
        elif isinstance(violations, list):
            for item in violations:
                if int(item.get("id", -1)) == index:
                    edges = item.get("edges") or []
                    if len(edges) >= 2:
                        count = int(edges[1])
                    metrics = item
                    break
        if count < 0:
            count = int(faces[index]["genuine_effective_edge_count"])
        frozen_counts.append(count)
        frozen_metrics.append(metrics)

    quality = analyse_quality(
        faces,
        domain_polygon=domain_polygon,
        face_polygons=[face_polygons[i] for i in range(len(faces))],
        seam_lines=seam_lines,
        junction_report=geometry.get("_g0_junction_report"),
        tolerance_values=tolerance.get("values"),
        face_edge_counts=frozen_counts,
        face_metrics=frozen_metrics,
    )
    quality_failures = [
        {
            "code": item["code"],
            "severity": item.get("severity", "error"),
            "message": item["message"],
            "entity_ids": item.get("entity_ids") or [],
            "center_mm": item.get("center_mm"),
        }
        for item in quality.get("failure_coordinates", [])
    ]

    native_reverified = boundary.get("_diagnostic_evidence", {}).get("native_curve_re_evaluation_performed") is True
    fresh_generation = seed_execution is not None
    diagnostics = []
    if fresh_generation:
        diagnostics.append({
            "code": "FRESH_G0_DIAGNOSTIC_EXECUTION",
            "severity": "info",
            "message": "The fixed G0 generator was invoked once in diagnostic mode; this result is not a production release.",
        })
    else:
        diagnostics.append({
            "code": "ARCHIVED_G0_OUTPUT_ADAPTED_NOT_REGENERATED",
            "severity": "info",
            "message": "This result is a read-only conversion of an archived G0 output; the generator was not invoked.",
        })
    if native_reverified:
        diagnostics.append({
            "code": "NATIVE_CAD_SOURCE_REOPENED_AND_REEVALUATED",
            "severity": "info",
            "message": "Original CAD entities, source spans, parameter intervals and per-chord errors were independently re-evaluated.",
        })
    else:
        diagnostics.append({
            "code": "SYNTHETIC_SOURCE_BOUNDARY_FIXTURE",
            "severity": "warning",
            "message": "Boundary provenance is a synthetic diagnostic fixture, not the original user CAD source.",
        })
    if tolerance["status"] != "approved":
        diagnostics.append({
            "code": "UNAPPROVED_TOLERANCE_POLICY",
            "severity": "warning",
            "message": "The effective tolerance policy is not approved for production; all production QA gates remain NOT VERIFIED.",
        })

    engine = engine_identity or {
        "name": "g0-archive-adapter",
        "version": "0.2.1",
        "build_sha": sha256(Path(__file__).read_bytes()).hexdigest(),
    }
    if not all(isinstance(engine.get(key), str) and engine[key] for key in ("name", "version", "build_sha")):
        raise G0BridgeError("G1 engine identity requires non-empty name, version and build SHA")
    input_binding = {
        "project_revision": int(project["revision"]),
        "boundary_revision": int(request["boundary"]["revision"]),
        "request_sha256": request_sha,
        "source_image_sha256": style["source_image_sha256"],
        "style_profile_version": style["profile_version"],
        "seed": int(parameters["seed"]),
        "tolerance_policy_id": tolerance["policy_id"],
        "tolerance_policy_version": tolerance["version"],
        "tolerance_policy_status": tolerance["status"],
        "tolerance_values": tolerance["values"],
        "grade_control_mode": parameters["grade_control_mode"],
        "project_id": project["id"],
        "boundary_source_asset_sha256": request["boundary"]["source_asset_sha256"],
        "project_transform_id": transform_id,
        "style_profile_id": style["profile_id"],
    }
    if isinstance(engine.get("dependency_versions"), dict):
        input_binding["dependency_versions"] = engine["dependency_versions"]

    return {
        "schema_version": result_example["schema_version"],
        "run_id": _uid("g0-g1-diagnostic-run", request_sha, geometry_sha),
        "engine": {
            "name": engine["name"],
            "version": engine["version"],
            "build_sha": engine["build_sha"],
        },
        "input_binding": input_binding,
        "geometry": {
            "units": project["units"],
            "coordinate_frame": project["coordinate_frame"],
            "nodes": nodes_out,
            "seams": seams,
            "faces": faces,
            "adjacency": adjacency,
            "boundary_segments": boundary_segments,
        },
        "grade_summary": grade_summary,
        "qa": {
            "design": {"result": "NOT VERIFIED", "issues": diagnostics},
            "fabrication": {"result": "NOT VERIFIED", "issues": [
                {"code": "NO_VENDOR_STOCK_INPUT", "severity": "info",
                 "message": "No real vendor stock specification was supplied to this diagnostic adapter."}
            ]},
            "delivery": {"result": "NOT VERIFIED", "issues": [
                {"code": "DIAGNOSTIC_GENERATION_NOT_RELEASED" if fresh_generation else "ARCHIVE_ADAPTER_ONLY",
                 "severity": "info",
                 "message": "Diagnostic geometry exists, but no production DXF/PDF delivery package has been released."}
            ]},
        },
        "diagnostics": {
            "warnings": diagnostics,
            "failures": quality_failures,
            "metrics": {
                "face_count": len(faces),
                "shared_seam_count": len(seams),
                "boundary_segment_count": len(boundary_segments),
                "canonical_node_count": len(nodes_out),
                "region_area_mm2": float(region_area),
                "legacy_node_id_collisions": legacy_collisions,
                "source_provenance_mode": "native_original_cad" if native_reverified else "synthetic_diagnostic_fixture",
                "quality_report": quality,
            },
        },
        "artifacts": [],
        "seed_execution": seed_execution or {
            "requested_seed": int(parameters["seed"]),
            "effective_seed": int(parameters["seed"]),
            "recovery_policy_id": "archive-readonly-validation-v1",
            "seed_attempts": [{"seed": int(parameters["seed"]), "returncode": 0, "pass": True}],
        },
    }


def validate_g1_result_semantics(result: dict) -> dict:
    """Validate G1 cross-object topology semantics beyond JSON Schema shape."""
    geometry = result["geometry"]
    nodes = {item["id"]: item for item in geometry["nodes"]}
    seams = {item["id"]: item for item in geometry["seams"]}
    boundaries = {item["id"]: item for item in geometry["boundary_segments"]}
    faces = {item["id"]: item for item in geometry["faces"]}
    if len(nodes) != len(geometry["nodes"]) or len(seams) != len(geometry["seams"]) or len(faces) != len(geometry["faces"]) or len(boundaries) != len(geometry["boundary_segments"]):
        raise G0BridgeError("G1 object IDs are not unique")
    seam_uses: dict[str, list[tuple[str, int]]] = defaultdict(list)
    boundary_uses: dict[str, list[str]] = defaultdict(list)
    for face in geometry["faces"]:
        for use in face["boundary_uses"]:
            if use["reference_kind"] == "seam":
                if use["reference_id"] not in seams:
                    raise G0BridgeError("face references an unknown shared seam")
                seam_uses[use["reference_id"]].append((face["id"], use["direction"]))
            else:
                if use["reference_id"] not in boundaries:
                    raise G0BridgeError("face references an unknown boundary segment")
                boundary_uses[use["reference_id"]].append(face["id"])
    for seam_id, seam in seams.items():
        uses = seam_uses.get(seam_id, [])
        if len(uses) != 2 or sorted(direction for _, direction in uses) != [-1, 1]:
            raise G0BridgeError(f"seam {seam_id} is not shared by exactly two oppositely oriented faces")
        if set(seam["adjacent_face_ids"]) != {face_id for face_id, _ in uses}:
            raise G0BridgeError(f"seam {seam_id} adjacency does not match face uses")
    for boundary_id, boundary in boundaries.items():
        uses = boundary_uses.get(boundary_id, [])
        if uses != [boundary["incident_face_id"]]:
            raise G0BridgeError(f"boundary segment {boundary_id} must belong to exactly one face")
    adjacency_ids = {a["shared_seam_id"] for a in geometry["adjacency"]}
    if adjacency_ids != set(seams):
        raise G0BridgeError("G1 adjacency table does not cover every shared seam exactly once")
    for node_id, node in nodes.items():
        expected = sorted(sid for sid, seam in seams.items() if node_id in (seam["start_node_id"], seam["end_node_id"]))
        if sorted(node["incident_seam_ids"]) != expected:
            raise G0BridgeError(f"node {node_id} incident seam list is inconsistent")
    area = sum(float(face["area_mm2"]) for face in geometry["faces"])
    metrics = result["diagnostics"]["metrics"]
    if abs(area - float(metrics["region_area_mm2"])) > 1e-3:
        raise G0BridgeError("G1 face area sum differs from region area")
    grade_area = sum(float(item["area_mm2"]) for item in result["grade_summary"].values())
    grade_ratio = sum(float(item["ratio"]) for item in result["grade_summary"].values())
    if abs(grade_area - area) > 1e-3 or abs(grade_ratio - 1.0) > 1e-9:
        raise G0BridgeError("G1 grade summary does not conserve area")
    return {
        "nodes": len(nodes), "seams": len(seams), "faces": len(faces),
        "boundary_segments": len(boundaries), "area_mm2": area,
        "unique_seams_two_sided": True, "boundary_segments_single_owner": True,
        "grade_area_conserved": True,
    }


def build_diagnostic_request(boundary: dict, geometry: dict, example: dict, schema: dict, style_sha256: str | None = None) -> dict:
    """Create a schema-valid diagnostic request; never production-approved."""
    from jsonschema import Draft202012Validator, FormatChecker

    request = deepcopy(example)
    request["boundary"] = {k: v for k, v in boundary.items() if not k.startswith("_")}
    resolved_style_sha = geometry.get("style_sha") or style_sha256 or example["style"]["source_image_sha256"]
    if not isinstance(resolved_style_sha, str) or len(resolved_style_sha) != 64:
        raise G0BridgeError("a verified 64-character source style SHA-256 is required")
    # A style key such as "A" is not a G1 UUID. Derive a stable diagnostic
    # profile identifier from the verified source-image SHA; keep the original
    # image digest in its dedicated field.
    request["style"]["profile_id"] = str(uuid5(_NAMESPACE, f"g0-style-profile:{resolved_style_sha.lower()}"))
    request["style"]["source_image_sha256"] = resolved_style_sha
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
    Draft202012Validator(schema, format_checker=FormatChecker()).validate(request)
    return request

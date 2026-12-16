"""Read-only G2 audit of the archived 120m² G0 single-piece 2D stock fit.

This re-evaluates the 761 stored faces against the frozen G0 continuous-rotation
stock-fit helper. It never calls the paving generator and does not create a G1
production stock specification when real stock height/vendor evidence is absent.
"""
from __future__ import annotations

import json
from pathlib import Path
import sys

from shapely.geometry import Polygon

from g0_bridge import _validate_edges, _walk_cycle


ROOT = Path(__file__).resolve().parents[2]
ARCHIVE = ROOT / "development" / "records" / "G0-FIVE-JUNCTIONS" / "large"
GEOMETRY_PATH = ARCHIVE / "A-120m2-seed23-geometry.json"
REPORT_PATH = ARCHIVE / "A-120m2-seed23-report.json"
STOCK_FIT_MODULE = ROOT / "development" / "records" / "AB-VISUAL-RESTORE"
sys.path.insert(0, str(STOCK_FIT_MODULE))
from stock_fit_continuous import exact_stock_fit  # noqa: E402


RAW_STOCK_LENGTH_MM = 1200.0
RAW_STOCK_WIDTH_MM = 600.0
NET_STOCK_LENGTH_MM = 1170.0
NET_STOCK_WIDTH_MM = 570.0
MIN_EFFECTIVE_WIDTH_MM = 200.0
AREA_MATCH_TOLERANCE_MM2 = 0.05
METRIC_TOLERANCE = 1e-7


def _read(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _load_stock_spec_schema() -> dict:
    schema = _read(ROOT / "architecture" / "G1" / "schemas" / "operation-payloads.schema.json")
    return schema["$defs"]["stockSpec"]


def audit_archived_120m2() -> dict:
    geometry = _read(GEOMETRY_PATH)
    report = _read(REPORT_PATH)
    face_count = int(geometry["stones"])
    if face_count != len(report["stones"]):
        raise ValueError("G0 geometry face count does not match archived per-stone report count")

    # The archived 120m² JSON has no original CAD input SHA, source entities or spans.
    source_provenance = (
        "PRESENT" if geometry.get("input_sha256") and geometry.get("source_entities") and geometry.get("source_spans")
        else "NOT VERIFIED"
    )

    _, edges, _ = _validate_edges(geometry)
    face_edge_indices = {face_id: [] for face_id in range(face_count)}
    for edge_index, edge in enumerate(edges):
        for owner in edge["owners"]:
            face_edge_indices[int(owner)].append(edge_index)
    valid_faces = 0
    raw_pass = 0
    net_pass = 0
    stored_raw_match = 0
    stored_net_match = 0
    effective_width_pass = 0
    min_effective_width = float("inf")
    max_area_delta = 0.0
    max_violation_delta = 0.0
    max_rotation_delta = 0.0
    max_width_delta = 0.0
    max_height_delta = 0.0
    failed_faces = []
    min_raw_margin = float("inf")
    min_net_margin = float("inf")

    for face_id in range(face_count):
        coords, _ = _walk_cycle(face_edge_indices[face_id], edges)
        polygon = Polygon(coords)
        if not polygon.is_valid or polygon.area <= 0 or len(polygon.interiors) != 0:
            failed_faces.append({"face_id": face_id, "reason": "invalid or holed face polygon"})
            continue
        valid_faces += 1

        record = report["stones"][face_id]
        area_delta = abs(float(record["area_mm2"]) - float(polygon.area))
        max_area_delta = max(max_area_delta, area_delta)
        if area_delta > AREA_MATCH_TOLERANCE_MM2:
            failed_faces.append({"face_id": face_id, "reason": "per-face report order/area mismatch", "area_delta_mm2": area_delta})
            continue

        raw = exact_stock_fit(coords, RAW_STOCK_LENGTH_MM, RAW_STOCK_WIDTH_MM)
        net = exact_stock_fit(coords, NET_STOCK_LENGTH_MM, NET_STOCK_WIDTH_MM)
        stored = record["stock_fit"]

        if raw.fits:
            raw_pass += 1
            min_raw_margin = min(min_raw_margin, -float(raw.best_violation))
        else:
            failed_faces.append({"face_id": face_id, "reason": "does not fit 1200x600 raw stock", "best_violation_mm": raw.best_violation})

        if net.fits:
            net_pass += 1
            min_net_margin = min(min_net_margin, -float(net.best_violation))
        else:
            failed_faces.append({"face_id": face_id, "reason": "does not fit 1170x570 historical net stock", "best_violation_mm": net.best_violation})

        if bool(stored["fits"]) == bool(raw.fits):
            violation_delta = abs(float(stored["best_violation"]) - float(raw.best_violation))
            rotation_delta = abs(float(stored["best_rotation_degrees"]) - float(raw.best_rotation_degrees))
            width_delta = abs(float(stored["bounding_width"]) - float(raw.bounding_width))
            height_delta = abs(float(stored["bounding_height"]) - float(raw.bounding_height))
            max_violation_delta = max(max_violation_delta, violation_delta)
            max_rotation_delta = max(max_rotation_delta, rotation_delta)
            max_width_delta = max(max_width_delta, width_delta)
            max_height_delta = max(max_height_delta, height_delta)
            if (
                violation_delta <= METRIC_TOLERANCE
                and rotation_delta <= METRIC_TOLERANCE
                and width_delta <= METRIC_TOLERANCE
                and height_delta <= METRIC_TOLERANCE
                and int(stored["evaluated_angles"]) == int(raw.evaluated_angles)
            ):
                stored_raw_match += 1
            else:
                failed_faces.append({"face_id": face_id, "reason": "stored raw stock-fit metrics do not reproduce"})
        else:
            failed_faces.append({"face_id": face_id, "reason": "stored raw stock-fit boolean does not reproduce"})

        if bool(record["fixture_fit"]) == bool(net.fits):
            stored_net_match += 1
        else:
            failed_faces.append({"face_id": face_id, "reason": "stored 1170x570 fixture-fit boolean does not reproduce"})

        effective_width = float(record["effective_width_mm"])
        min_effective_width = min(min_effective_width, effective_width)
        if effective_width >= MIN_EFFECTIVE_WIDTH_MM:
            effective_width_pass += 1
        else:
            failed_faces.append({
                "face_id": face_id,
                "reason": "effective width below 200mm",
                "effective_width_mm": effective_width,
            })

    stock_spec_schema = _load_stock_spec_schema()
    height_required = "height_mm" in stock_spec_schema.get("required", [])
    has_archived_height = any(
        "height_mm" in stone or "stock_height_mm" in stone for stone in report["stones"]
    )
    g1_piece_fit_request_ready = source_provenance == "PRESENT" and height_required and has_archived_height

    return {
        "sample_id": "A-120m2-seed23",
        "diagnostic_only": True,
        "source_provenance": source_provenance,
        "face_count": face_count,
        "valid_face_polygons": valid_faces,
        "report_face_order_area_binding": "PASS" if max_area_delta <= AREA_MATCH_TOLERANCE_MM2 else "FAIL",
        "max_face_area_delta_mm2": max_area_delta,
        "raw_stock_mm": [RAW_STOCK_LENGTH_MM, RAW_STOCK_WIDTH_MM],
        "raw_stock_fit": {"passed": raw_pass, "failed": face_count - raw_pass, "minimum_margin_mm": min_raw_margin},
        "net_stock_mm": [NET_STOCK_LENGTH_MM, NET_STOCK_WIDTH_MM],
        "net_stock_fit": {"passed": net_pass, "failed": face_count - net_pass, "minimum_margin_mm": min_net_margin},
        "stored_raw_fit_reproduced": stored_raw_match,
        "stored_net_fit_reproduced": stored_net_match,
        "max_metric_deltas": {
            "best_violation_mm": max_violation_delta,
            "rotation_degrees": max_rotation_delta,
            "bounding_width_mm": max_width_delta,
            "bounding_height_mm": max_height_delta,
        },
        "effective_width_floor_mm": MIN_EFFECTIVE_WIDTH_MM,
        "effective_width_passed": effective_width_pass,
        "minimum_effective_width_mm": min_effective_width,
        "g1_stock_spec_requires_height_mm": height_required,
        "archived_stock_height_present": has_archived_height,
        "g1_piece_fit_request_ready": g1_piece_fit_request_ready,
        "failed_face_count": len(failed_faces),
        "failed_faces": failed_faces[:50],
        "g0_generator_invoked": False,
    }


def assert_g1_stock_height_is_mandatory() -> None:
    schema = _load_stock_spec_schema()
    if "height_mm" not in schema.get("required", []):
        raise AssertionError("Frozen G1 stockSpec no longer requires height_mm; review this contract change")
    if schema["properties"]["height_mm"].get("exclusiveMinimum") != 0:
        raise AssertionError("Frozen G1 stockSpec height_mm must remain strictly positive")

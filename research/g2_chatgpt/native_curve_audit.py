"""Independent native CAD source re-evaluation for archived G0 curve fixtures.

No G0 paving generator is called. The fixed source DXFs are reconstructed
from the archived fixture factory and must match the recorded SHA-256.
"""
from __future__ import annotations

from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import json
import math
import tempfile
import sys
from zipfile import ZipFile

import ezdxf
import numpy as np
from shapely.geometry import LineString, Point

ROOT = Path(__file__).resolve().parents[2]
G0 = ROOT / "development/records/G0-LIVE-REGION"


def _load_module(name: str, path: Path):
    spec = spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load archived source module: {path}")
    module = module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def _evaluate(span, parameter: float) -> np.ndarray:
    """Evaluate the original ezdxf entity independently of native.Span.at."""
    entity = span.entity
    kind = entity.dxftype()
    if kind == "LINE":
        point = entity.dxf.start.lerp(entity.dxf.end, parameter)
    elif kind == "SPLINE":
        point = entity.construction_tool().point(parameter)
    elif kind == "ELLIPSE":
        point = next(entity.vertices([parameter]))
    else:
        # ezdxf ARC/CIRCLE and virtual bulge-ARC entities take degrees.
        point = next(entity.vertices([math.degrees(parameter)]))
    return np.asarray(tuple(point)[:2], dtype=float)


def audit_case(name: str, *, include_chord_mappings: bool = False) -> dict:
    if name not in ("arc", "spline", "bulge", "hole"):
        raise ValueError(f"Unsupported fixed curve fixture: {name}")
    native = _load_module("g2_native_curve_reader_" + name, G0 / "native.py")
    members = json.loads((G0 / "curve-members.json").read_text(encoding="utf-8"))
    geometry = json.loads((G0 / f"solved/{name}/geometry.json").read_text(encoding="utf-8"))
    report = json.loads((G0 / f"solved/{name}/report.json").read_text(encoding="utf-8"))

    expected_sha = members[f"curve-inputs/{name}.dxf"]
    source_bytes = None
    source_archive = None
    source_member = None
    for archive_name in ("samples.zip", "curves.zip", "initial.zip"):
        archive_path = G0 / archive_name
        if not archive_path.exists():
            continue
        with ZipFile(archive_path) as archive:
            candidates = [p for p in archive.namelist() if p.replace("\\\\", "/").endswith(f"curve-inputs/{name}.dxf")]
            for member in candidates:
                payload = archive.read(member)
                if sha256(payload).hexdigest() == expected_sha:
                    source_bytes, source_archive, source_member = payload, archive_name, member
                    break
        if source_bytes is not None:
            break
    if source_bytes is None:
        raise AssertionError(f"{name}: exact original source DXF not found in archived ZIP members")

    with tempfile.TemporaryDirectory(prefix="nss-g2-native-") as tmp:
        source_path = Path(tmp) / f"{name}.dxf"
        source_path.write_bytes(source_bytes)
        source_sha = sha256(source_bytes).hexdigest()
        if source_sha != expected_sha or source_sha != geometry["input_sha256"]:
            raise AssertionError(f"{name}: reconstructed CAD source hash mismatch")
        doc = ezdxf.readfile(source_path)
        entities = list(doc.modelspace())
        curves = native.collect(entities)
        source_entities = native.source_entities(entities)
        if source_entities != geometry["source_entities"]:
            raise AssertionError(f"{name}: source entity handle/type/layer mapping changed")
        if len(curves) != len(geometry["spans"]):
            raise AssertionError(f"{name}: source span count changed")

        for index, (span, stored) in enumerate(zip(curves, geometry["spans"])):
            if span.handle != stored["handle"] or span.part != stored["part"] or span.kind != stored["kind"]:
                raise AssertionError(f"{name}: source span {index} handle/part/kind mismatch")
            if not np.allclose([span.lo, span.hi], stored["interval"], rtol=0, atol=1e-12):
                raise AssertionError(f"{name}: source span {index} parameter domain mismatch")

        origin = np.asarray(geometry["origin_mm"], dtype=float)
        coverage = [[] for _ in curves]
        max_vertex_error = 0.0
        max_endpoint_error = 0.0
        max_chord_error = 0.0
        boundary_edges = 0
        edge_chord_mappings = {}
        for edge_index, edge in enumerate(geometry["edges"]):
            if len(edge["owners"]) != 1:
                continue
            boundary_edges += 1
            interval = edge.get("source_interval")
            if not isinstance(interval, list) or len(interval) != 3:
                raise AssertionError(f"{name}: boundary edge {edge_index} has no source interval")
            span_index, t0, t1 = int(interval[0]), float(interval[1]), float(interval[2])
            if span_index < 0 or span_index >= len(curves) or abs(t1 - t0) < 1e-13:
                raise AssertionError(f"{name}: boundary edge {edge_index} has invalid source interval")
            if int(edge.get("source_direction", 0)) != (1 if t1 > t0 else -1):
                raise AssertionError(f"{name}: boundary edge {edge_index} source direction mismatch")
            span = curves[span_index]
            if min(t0, t1) < span.lo - 1e-10 or max(t0, t1) > span.hi + 1e-10:
                raise AssertionError(f"{name}: boundary edge {edge_index} exceeds source parameter domain")
            coverage[span_index].append((min(t0, t1), max(t0, t1)))

            params = span.samples(t0, t1, native.FINE)
            expected = np.asarray([_evaluate(span, t) - origin for t in params])
            stored_points = np.asarray(edge["points"], dtype=float)
            if expected.shape != stored_points.shape:
                raise AssertionError(f"{name}: boundary edge {edge_index} sample count differs from native curve")
            vertex_error = np.linalg.norm(expected - stored_points, axis=1)
            max_vertex_error = max(max_vertex_error, float(vertex_error.max(initial=0.0)))
            max_endpoint_error = max(max_endpoint_error, float(max(vertex_error[0], vertex_error[-1])))

            chord = LineString(stored_points)
            for t in np.linspace(t0, t1, 257):
                source_point = _evaluate(span, float(t)) - origin
                max_chord_error = max(max_chord_error, float(chord.distance(Point(source_point))))

            if include_chord_mappings:
                chord_records = []
                for chord_index, (ta, tb) in enumerate(zip(params, params[1:])):
                    chord_line = LineString([stored_points[chord_index], stored_points[chord_index + 1]])
                    chord_error = 0.0
                    for parameter in np.linspace(float(ta), float(tb), 257):
                        source_point = _evaluate(span, float(parameter)) - origin
                        chord_error = max(chord_error, float(chord_line.distance(Point(source_point))))
                    chord_records.append({
                        "source_span_index": span_index,
                        "source_parameter_start": float(ta),
                        "source_parameter_end": float(tb),
                        "curve_approximation_chord_error_mm": chord_error,
                    })
                edge_chord_mappings[edge_index] = chord_records

        for index, (span, intervals) in enumerate(zip(curves, coverage)):
            if not intervals:
                raise AssertionError(f"{name}: source span {index} is not mapped")
            cursor = span.lo
            for start, end in sorted(intervals):
                if abs(start - cursor) > 1e-9:
                    raise AssertionError(f"{name}: source span {index} parameter gap/overlap at {cursor}")
                cursor = end
            if abs(cursor - span.hi) > 1e-9:
                raise AssertionError(f"{name}: source span {index} is not fully covered")

        chord_limit = float(report["chord_limit_mm"])
        if max_vertex_error > 1e-6 or max_endpoint_error > 1e-6:
            raise AssertionError(f"{name}: native source vertex/contact error exceeds 1e-6 mm")
        if max_chord_error > chord_limit + 1e-9:
            raise AssertionError(f"{name}: independently measured chord error exceeds {chord_limit} mm")
        if report.get("local_pass") is not True or report.get("native_unchanged") is not True:
            raise AssertionError(f"{name}: archived G0 curve fixture was not locally accepted")
        if report.get("diagnostic_only") is not True or report.get("production_released") is not False:
            raise AssertionError(f"{name}: G0 fixture release status changed")

        result = {
            "case": name,
            "input_sha256": source_sha,
            "source_archive": source_archive,
            "source_member": source_member,
            "source_entities": len(source_entities),
            "source_spans": len(curves),
            "boundary_edges": boundary_edges,
            "max_native_vertex_error_mm": max_vertex_error,
            "max_source_endpoint_error_mm": max_endpoint_error,
            "independent_257_sample_chord_error_mm": max_chord_error,
            "recorded_chord_limit_mm": chord_limit,
            "source_interval_coverage": "PASS",
            "original_source_sha_match": True,
            "local_pass": True,
            "production_released": False,
        }
        if include_chord_mappings:
            result["edge_chord_mappings"] = edge_chord_mappings
        return result


def audit_all() -> dict:
    results = {name: audit_case(name) for name in ("arc", "spline", "bulge", "hole")}
    return {
        "cases": results,
        "case_count": len(results),
        "all_source_hashes_match": all(x["original_source_sha_match"] for x in results.values()),
        "all_source_intervals_covered": all(x["source_interval_coverage"] == "PASS" for x in results.values()),
        "max_vertex_error_mm": max(x["max_native_vertex_error_mm"] for x in results.values()),
        "max_endpoint_error_mm": max(x["max_source_endpoint_error_mm"] for x in results.values()),
        "max_chord_error_mm": max(x["independent_257_sample_chord_error_mm"] for x in results.values()),
        "production_released": False,
    }

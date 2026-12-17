"""G3 boundary-class regression matrix over the frozen G0 engine.

roadmap Phase 3 requires the formal 120 m2 geometry sample to cover the
boundary classes rectangle / curve / L / U / narrow / multi-concave / tree
hole / multi-region, with multiple deterministic seeds.

This module owns only the non-core parts:

* deterministic construction of the named boundary classes as real DXF
  source CAD (millimetres, one original file per class);
* scheduling of the **frozen** G0 domain-aware engine
  (``development/records/G0-LIVE-REGION/regions.py``) in one fresh
  interpreter per case, with an explicit execution budget;
* collection of the frozen engine's own hard-gate report into one
  structured, machine-readable matrix summary.

It never edits frozen G0/G1 assets, never relaxes a threshold, never
scans seeds and never selects the best-looking run. A class that cannot
be executed keeps its bounded failure evidence.

The frozen ``regions.generate`` entry point hardcodes the small-sample
execution deadlines (38 s partition / 80 s allocate). Those are execution
timeouts, not geometry parameters, so this module calls the same frozen
functions with an explicit larger budget instead of editing the frozen
file. The geometry path, the style profile, the tolerance policy and the
hard gates are unchanged.
"""
from __future__ import annotations

from hashlib import sha256
from io import StringIO
from pathlib import Path
import json
import re
import subprocess
import sys
import traceback

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
G0 = ROOT / "development" / "records" / "G0-LIVE-REGION"
FIVE = ROOT / "development" / "records" / "G0-FIVE-JUNCTIONS"

# 120 m2 formal sample. The area is fixed by the roadmap; the stone count
# follows the frozen A style density of the accepted case, exactly like the
# frozen large-sample route does for the rectangle class.
TARGET_AREA_MM2 = 120_000_000.0
SIDE_MM = 16_766.0

# Frozen A style density from the accepted case table.
CASE_AREA_MM2 = 3_000.0 * 1_900.0
CASE_STONES = 38

DEFAULT_SEEDS = (43, 44, 45)

# Deterministic DXF header values so the fixture bytes are reproducible.
_FIXED_TIMESTAMPS = {
    "$TDCREATE": 2458532.0,
    "$TDUCREATE": 2458532.0,
    "$TDUPDATE": 2458532.0,
    "$TDUUPDATE": 2458532.0,
    "$TDINDWG": 0.0,
    "$TDUSRTIMER": 0.0,
}


class BoundaryClassError(ValueError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


# --------------------------------------------------------------------------
# Boundary class geometry
# --------------------------------------------------------------------------
# Every class is described in a 16766 x 7153 mm frame so that each class
# holds approximately the same 120 m2 area and the same stone scale. The
# classes differ in boundary topology, not in size.


# The slender class is executed at two boundary conditions, because a fixed
# 120 m2 area against a 1170 x 570 mm frozen net forces an extreme aspect
# ratio. Both conditions are real and both are reported:
#   "narrow"        -- 4:1 band, an ordinary slender site;
#   "narrow_extreme"-- the band width set to two net short sides, which at
#                      120 m2 forces a ~92:1 band and exceeds what the frozen
#                      layout can close. The failure is kept as evidence.
NARROW_ASPECT = 4.0
NARROW_EXTREME_BAND_MM = 1140.0

EXTREME_CLASS_ORDER = ("narrow_extreme",)


def _rectangle_ring(x0: float, y0: float, x1: float, y1: float) -> list[tuple[float, float]]:
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def _l_shape_ring(w: float, h: float) -> list[tuple[float, float]]:
    # L: full width foot, one leg removed from the top right.
    return [(0.0, 0.0), (w, 0.0), (w, h * 0.38), (w * 0.46, h * 0.38),
            (w * 0.46, h), (0.0, h)]


def _u_shape_ring(w: float, h: float) -> list[tuple[float, float]]:
    # U: two full legs with a central notch open at the top.
    return [(0.0, 0.0), (w, 0.0), (w, h), (w * 0.68, h),
            (w * 0.68, h * 0.44), (w * 0.32, h * 0.44),
            (w * 0.32, h), (0.0, h)]


def _narrow_ring(w: float, h: float) -> list[tuple[float, float]]:
    # Narrow: a long slender band holding the same 120 m2 as the rectangle
    # class, at a 4:1 aspect. The band width stays a workable site
    # dimension, so the class tests how the frozen layout handles a slender
    # boundary rather than how it handles an impossible one.
    area = w * h
    narrow_h = (area / NARROW_ASPECT) ** 0.5
    narrow_w = area / narrow_h
    return _rectangle_ring(0.0, 0.0, narrow_w, narrow_h)


def _narrow_extreme_ring(w: float, h: float) -> list[tuple[float, float]]:
    # Narrow extreme: the band width is two frozen stock-net short sides.
    # At 120 m2 this forces a band around 92:1, which the frozen layout
    # cannot close; the matrix keeps that failure as evidence instead of
    # hiding it.
    area = w * h
    narrow_h = NARROW_EXTREME_BAND_MM
    narrow_w = area / narrow_h
    return _rectangle_ring(0.0, 0.0, narrow_w, narrow_h)


def _multi_concave_ring(w: float, h: float) -> list[tuple[float, float]]:
    # Multiple concave corners cut into the top edge. The notches are
    # strictly interior, separated and monotonically ordered along x, so
    # the ring stays simple.
    base = h * 0.62
    peak = h
    notch_count = 4
    step = w / (notch_count + 1)
    ring: list[tuple[float, float]] = [(0.0, 0.0), (w, 0.0), (w, base)]
    # Walk from right to left so the ring keeps a consistent orientation.
    for index in range(notch_count, 0, -1):
        centre = step * index
        half = step * 0.22
        ring.append((centre + half, base))
        ring.append((centre, peak))
        ring.append((centre - half, base))
    ring.append((0.0, base))
    return ring


def _curve_ring(w: float, h: float) -> list[tuple[float, float]]:
    # A boundary with a genuine curved top edge, sampled as a polyline.
    # The ring must not repeat a vertex: the frozen native reader rejects
    # a degenerate segment.
    import math
    ring = [(0.0, 0.0), (w, 0.0)]
    steps = 48
    for index in range(steps + 1):
        t = index / steps
        x = w * (1.0 - t)
        y = h * 0.5 + h * 0.42 * math.sin(math.pi * t)
        ring.append((x, y))
    ring.append((0.0, 0.0))
    return ring


CLASS_BUILDERS = {
    "rectangle": lambda w, h: [_rectangle_ring(0.0, 0.0, w, h)],
    "curve": lambda w, h: [_curve_ring(w, h)],
    "l_shape": lambda w, h: [_l_shape_ring(w, h)],
    "u_shape": lambda w, h: [_u_shape_ring(w, h)],
    "narrow": lambda w, h: [_narrow_ring(w, h)],
    "narrow_extreme": lambda w, h: [_narrow_extreme_ring(w, h)],
    "multi_concave": lambda w, h: [_multi_concave_ring(w, h)],
    "tree_hole": lambda w, h: [
        _rectangle_ring(0.0, 0.0, w, h),
        _circle_ring(w * 0.5, h * 0.5, min(w, h) * 0.11),
    ],
    "multi_region": lambda w, h: [
        # Not a boundary-class matrix entry. The frozen native reader accepts
        # one connected region with optional holes, so two disjoint outer
        # rings in one DXF are rejected before generation. Multi-region and
        # multi-outer handling is covered by G2-26 (independent paving
        # regions) and G2-27 (exact-source multi-outer partitioning), both
        # already merged. The builder stays so the fixture can be inspected.
        _rectangle_ring(0.0, 0.0, w * 0.46, h),
        _rectangle_ring(w * 0.54, 0.0, w, h * 0.82),
    ],
}

# The matrix covers the boundary **shape** classes of a single connected
# region. Multi-region composition is not a shape class and is already
# covered by G2-26 and G2-27.
CLASS_ORDER = (
    "rectangle", "curve", "l_shape", "u_shape", "narrow",
    "multi_concave", "tree_hole",
) + EXTREME_CLASS_ORDER

# Tolerance on the 120 m2 area of every boundary class.
AREA_TOLERANCE = 0.02


def _circle_ring(cx: float, cy: float, radius: float, segments: int = 64) -> list[tuple[float, float]]:
    import math
    return [
        (cx + radius * math.cos(2.0 * math.pi * index / segments),
         cy + radius * math.sin(2.0 * math.pi * index / segments))
        for index in range(segments)
    ]


def build_boundary_class_source(class_name: str) -> bytes:
    """Build the reproducible DXF source bytes of one boundary class."""
    if class_name not in CLASS_BUILDERS:
        raise BoundaryClassError("UNKNOWN_BOUNDARY_CLASS", f"unknown class: {class_name}")
    import ezdxf
    doc = ezdxf.new("R2018")
    doc.header["$INSUNITS"] = 4
    for key, value in _FIXED_TIMESTAMPS.items():
        doc.header[key] = value
    msp = doc.modelspace()
    rings = scale_class_to_target_area(
        CLASS_BUILDERS[class_name](SIDE_MM, SIDE_MM * 0.4268))
    for ring in rings:
        msp.add_lwpolyline([(float(x), float(y)) for x, y in ring], close=True)
    stream = StringIO()
    doc.write(stream)
    text = stream.getvalue()
    text = re.sub(r"\{[0-9A-Fa-f-]{36}\}", "{00000000-0000-0000-0000-000000000000}", text)
    text = re.sub(r"1\.4\.5 @ [^\r\n]+", "1.4.5 @ frozen-g3-boundary-class", text)
    return text.encode("utf-8")


def class_stone_count() -> int:
    """Stone count for the 120 m2 formal sample at the frozen A density."""
    scaled = TARGET_AREA_MM2 / CASE_AREA_MM2 * CASE_STONES
    return max(3, int(round(scaled)))


def scale_class_to_target_area(rings: list[list[tuple[float, float]]]) -> list[list[tuple[float, float]]]:
    """Scale every class so the paved area is the same 120 m2.

    The classes differ in boundary topology, not in size: the formal sample
    must compare the same area for every class so that the stone scale and
    the stone count stay comparable.

    The paved area is the outer ring area minus any contained hole. For a
    multi-region class it is the sum of the disjoint outer rings.
    """
    from shapely.affinity import scale as shapely_scale
    from shapely.geometry import Polygon
    outer = Polygon(rings[0])
    if not outer.is_valid or outer.area <= 0:
        raise BoundaryClassError("BOUNDARY_CLASS_INVALID", "outer ring is not a valid polygon")
    if len(rings) == 1:
        paved = outer.area
    elif len(rings) == 2 and outer.contains(Polygon(rings[1])):
        # One outer ring with one contained hole: the hole is not paved.
        paved = outer.area - Polygon(rings[1]).area
    else:
        # Disjoint outer rings: each one is paved on its own.
        paved = sum(Polygon(ring).area for ring in rings)
    factor = (TARGET_AREA_MM2 / paved) ** 0.5
    scaled: list[list[tuple[float, float]]] = []
    for index, ring in enumerate(rings):
        polygon = Polygon(ring)
        if index == 0 or not outer.contains(polygon):
            # An outer ring scales about the origin so the class keeps its
            # position in the shared project frame.
            moved = shapely_scale(polygon, factor, factor, origin=(0.0, 0.0))
        else:
            # A hole scales about its own centre so it stays inside.
            centre = polygon.centroid
            moved = shapely_scale(polygon, factor, factor, origin=(centre.x, centre.y))
        scaled.append([(float(x), float(y)) for x, y in moved.exterior.coords[:-1]])
    return scaled


# --------------------------------------------------------------------------
# Frozen engine execution
# --------------------------------------------------------------------------

_RUNNER = Path(__file__).resolve().parent / "_boundary_class_runner.py"


def run_boundary_class_case(
    class_name: str,
    seed: int,
    *,
    output_directory: Path,
    budget_seconds: float = 900.0,
    stone_count: int | None = None,
    python_executable: str | None = None,
) -> dict:
    """Execute one boundary class with one seed on the frozen G0 engine.

    The frozen engine runs in a fresh interpreter because importing the
    locked style bootstrap twice in one process is not supported. The
    returned record always states the real outcome; a failure is preserved
    rather than replaced by a passing substitute.
    """
    output_directory = Path(output_directory)
    output_directory.mkdir(parents=True, exist_ok=True)
    source = build_boundary_class_source(class_name)
    source_path = output_directory / "source.dxf"
    source_path.write_bytes(source)
    count = stone_count if stone_count is not None else class_stone_count()
    case_out = output_directory / "run"
    command = [
        python_executable or sys.executable,
        str(_RUNNER),
        str(source_path),
        "A",
        str(seed),
        str(count),
        str(case_out),
        "--budget",
        str(budget_seconds),
    ]
    completed = None
    launch_error: Exception | None = None
    try:
        completed = subprocess.run(command, capture_output=True, text=True)
    except Exception as exc:  # launcher failure must stay a recorded failure
        launch_error = exc
    record = {
        "class": class_name,
        "seed": int(seed),
        "stone_count": int(count),
        "source_sha256": sha256(source).hexdigest(),
        "source_bytes": len(source),
        "returncode": completed.returncode if completed is not None else -1,
        "stdout": completed.stdout[-8000:] if completed is not None else "",
        "stderr": (completed.stderr[-8000:] if completed is not None else "") + (
            "\nlauncher error: " + repr(launch_error) if launch_error is not None else ""),
    }
    if launch_error is not None:
        record["failure"] = {
            "error_code": type(launch_error).__name__,
            "error": str(launch_error),
        }
    report_path = case_out / "report.json"
    if report_path.is_file():
        record["report"] = json.loads(report_path.read_text(encoding="utf-8"))
    failure_path = case_out / "failure.json"
    if failure_path.is_file():
        record["failure"] = json.loads(failure_path.read_text(encoding="utf-8"))
    (output_directory / "case-record.json").write_text(
        json.dumps(record, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return record


def summarise_matrix(records: list[dict]) -> dict:
    """Build the structured matrix summary from the per-case records."""
    classes: dict[str, dict] = {}
    for record in records:
        name = record["class"]
        entry = classes.setdefault(name, {
            "class": name,
            "source_sha256": record["source_sha256"],
            "stone_count": record["stone_count"],
            "cases": [],
        })
        report = record.get("report") or {}
        failure = record.get("failure") or {}
        junctions = report.get("junctions") or {}
        four = junctions.get("four")
        near = junctions.get("near")
        case = {
            "seed": record["seed"],
            "executed": bool(report) or record["returncode"] == 0,
            "returncode": record["returncode"],
            "local_pass": report.get("local_pass"),
            "area_error_mm2": report.get("area_error_mm2"),
            "overlap_mm2": report.get("overlap_mm2"),
            "wall_drift_mm": report.get("wall_drift_mm"),
            "four_way_junctions": len(four) if isinstance(four, list) else four,
            "near_four_way_junctions": len(near) if isinstance(near, list) else near,
            "junction_ok": junctions.get("ok"),
            "cad_faces": report.get("cad_faces"),
            "cad_delta_mm2": report.get("cad_delta_mm2"),
            "grade_area": report.get("grade_area"),
            "violation_count": len(report.get("violations") or []),
            "violations": report.get("violations") or [],
            "seconds": report.get("seconds"),
            "failure_code": failure.get("error_code"),
            "failure_message": failure.get("error"),
        }
        entry["cases"].append(case)
    summary = {
        "task": "G3-28-BOUNDARY-CLASS-MATRIX",
        "classes": classes,
        "class_order": list(CLASS_ORDER),
        "note": (
            "One real frozen-G0 execution per boundary class and seed. "
            "No seed scan, no retry, no threshold relaxation, no best-run selection."
        ),
    }
    total = 0
    passed = 0
    for entry in classes.values():
        for case in entry["cases"]:
            total += 1
            if case["local_pass"] is True:
                passed += 1
    summary["case_total"] = total
    summary["case_local_pass"] = passed
    summary["case_failed"] = total - passed
    return summary


def write_matrix_csv(summary: dict, path: Path) -> None:
    """Write the flat CSV view of the matrix summary."""
    import csv
    columns = [
        "class", "seed", "executed", "local_pass", "stone_count",
        "four_way_junctions", "near_four_way_junctions", "junction_ok",
        "area_error_mm2", "overlap_mm2", "wall_drift_mm",
        "cad_faces", "cad_delta_mm2", "violation_count",
        "failure_code", "seconds",
    ]
    with Path(path).open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        for name in summary["class_order"]:
            entry = summary["classes"].get(name)
            if not entry:
                continue
            for case in entry["cases"]:
                row = {key: case.get(key) for key in columns}
                row["class"] = name
                row["stone_count"] = entry["stone_count"]
                writer.writerow(row)

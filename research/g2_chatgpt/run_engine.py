"""Run the frozen engine directly, without the desktop shell.

One process per region is how the desktop runs it; this harness keeps the same
engine, the same thresholds and the same frozen gates, and only removes the
Qt layer so a run can be measured and repeated from a script.

Usage:
  python research/g2_chatgpt/run_engine.py <source.dxf> <style> <length> <width> <out_dir> [seed]
"""
import json
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
# The frozen generator reads these repository paths at run time, exactly as the
# desktop application does. Order matters: the engine directory comes first so
# the current G2 sources win over the frozen copies.
ROOT = HERE.parents[2]
for _frozen in ("development/records/G0-FIVE-JUNCTIONS",
                "development/records/G0-LIVE-REGION",
                "development/records/AB-VISUAL-RESTORE"):
    sys.path.insert(0, str(ROOT / _frozen))

STOCK_REFERENCE = HERE / "stock_reference.json"
REQUEST_SEED = int(os.environ.get("NSS_ENGINE_SEED", "43"))
JOINT_MM = 0


def build_request(style, length, width, area, region):
    ref = json.loads(STOCK_REFERENCE.read_bytes())[style]
    return {
        "version": "planar-v1",
        "joint_mm": JOINT_MM,
        "style": style,
        "size": [length, width],
        "area": area,
        "reference": ref["sha256"],
        "seed": REQUEST_SEED,
        "region": region,
        "layout": "reference",
    }


def main():
    source = Path(sys.argv[1]).resolve()
    style = sys.argv[2]
    length = float(sys.argv[3])
    width = float(sys.argv[4])
    out = Path(sys.argv[5]).resolve()
    region = sys.argv[6] if len(sys.argv) > 6 else "1"

    import planar_worker
    from multi_outer_source import build_region_native_view, partition_source_loops

    out.mkdir(parents=True, exist_ok=True)
    raw = source.read_bytes()
    groups = partition_source_loops(raw)["regions"]
    if not groups:
        raise ValueError("No region found in source DXF")
    index = int(region)
    if not 1 <= index <= len(groups):
        raise ValueError(f"Region {index} is outside the {len(groups)} region(s) of this drawing")
    group = groups[index - 1]
    # The region view keeps the original handles and coordinates, exactly as
    # the desktop does before it hands one region to the worker.
    source_bytes = build_region_native_view(raw, group["entity_handles"])
    source_dxf = out / "source.dxf"
    source_dxf.write_bytes(source_bytes)

    area = float(group["outer_area_mm2"]) - float(group["hole_area_mm2"])
    request = build_request(style, length, width, area, str(index))
    (out / "request.json").write_text(json.dumps(request, indent=2), encoding="utf-8")

    started = time.perf_counter()
    planar_worker.generate(out)
    elapsed = time.perf_counter() - started

    summary = dict(style=style, stock_mm=[length, width], seed=REQUEST_SEED,
                   region=region, seconds=elapsed)
    scale_file = out / "scale-plan.json"
    if scale_file.exists():
        summary["scale"] = json.loads(scale_file.read_bytes())
    for name in ("actual/layout.json", "actual/report.json", "actual/attempts.json"):
        candidate = out / name
        if candidate.exists():
            data = json.loads(candidate.read_bytes())
            if name.endswith("layout.json"):
                faces = data.get("faces", [])
                summary["faces"] = len(faces)
                summary["deviations"] = data.get("deviations")
            elif name.endswith("report.json"):
                summary["local_pass"] = data.get("local_pass")
                summary["report_deviations"] = data.get("deviations")
            else:
                summary["attempts"] = data
    (out / "harness.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


def _boundary_area(source_dxf):
    """Area of the source boundary in mm^2, as the desktop computes it.

    Only closed polylines are boundaries. A drawing may also carry open
    leader lines and text labels; they are not part of the boundary.
    """
    import ezdxf
    from shapely.geometry import Polygon
    doc = ezdxf.readfile(source_dxf)
    polys = []
    for entity in doc.modelspace():
        t = entity.dxftype()
        if t == "LWPOLYLINE":
            if not entity.closed:
                continue
            pts = [(p[0], p[1]) for p in entity.get_points("xy")]
        elif t == "POLYLINE":
            if not entity.is_closed:
                continue
            pts = [(v.dxf.location.x, v.dxf.location.y) for v in entity.vertices]
        else:
            continue
        if len(pts) < 3:
            continue
        poly = Polygon(pts)
        if not poly.is_valid:
            poly = poly.buffer(0)
        if poly.geom_type == "MultiPolygon":
            polys.extend(poly.geoms)
        else:
            polys.append(poly)
    if not polys:
        raise ValueError("No closed boundary found in source DXF")
    return sum(p.area for p in polys)


if __name__ == "__main__":
    main()

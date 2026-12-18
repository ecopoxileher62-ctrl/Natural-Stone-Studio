"""One process per region. Planar v1 has no fabrication stock or thickness."""
from collections import defaultdict
from pathlib import Path
import json
import sys

from g0_execution_plan import _load_style_cases
from stone_limit_generation import apply_limits
from stone_limit_worker import run


def generate(folder):
    from planar_speed import phase
    phase(folder, "读取边界")
    request = json.loads((folder / "request.json").read_bytes())
    style = request["style"]
    if request["joint_mm"] != 0 or request["version"] != "planar-v1":
        raise ValueError("Unsupported planar request")
    length, width = sorted(request["size"], reverse=True)
    x, y, count = _load_style_cases()[style]
    area = request["area"]
    plan = dict(net_stock_mm=[length, width], boundary_area_mm2=area,
                piece_count=round(area * count / (x * y)))
    apply_limits(plan, dict(maximum_length_mm=length, maximum_width_mm=width))
    limits = folder / "limits.json"
    limits.write_text(json.dumps(plan["stone_limits"]))
    out = folder / "actual"
    out.mkdir()
    if not run(folder / "source.dxf", style, request["seed"], plan["piece_count"],
               tuple(plan["generation_net_mm"]), out, limits, desktop=True,
               reference_layout=request.get("layout") == "reference"):
        raise ValueError("Geometry failed")
    from shapely.geometry import LineString
    from regions import stone

    phase(folder, "石材编号")
    data = json.loads((out / "geometry.json").read_bytes())
    report = json.loads((out / "report.json").read_bytes())
    if data["style_sha"] != request["reference"] or not report["local_pass"]:
        raise ValueError("Style or geometry mismatch")
    ox, oy = data["origin_mm"]
    links = defaultdict(list)
    borders = set()
    seams = []
    for edge in data["edges"]:
        line = LineString([(x + ox, y + oy) for x, y in edge["points"]])
        for owner in edge["owners"]:
            links[owner].append(line)
        if len(edge["owners"]) == 1:
            borders.update(edge["owners"])
        else:
            seams.append(list(line.coords))
    faces = []
    # The stone count is the number of owners the layout really has. A
    # merge of two stones leaves one stone fewer, and the file has to
    # agree with the layout it describes.
    for owner in sorted({o for edge in data["edges"] for o in edge["owners"]}):
        result = stone(links[owner])
        polygon = result["face"]
        grade = result["grade"].value
        if result["hard"] or grade not in ("P", "M", "S"):
            raise ValueError("Invalid face")
        prefix = grade + ("w" if owner in borders else "")
        faces.append(dict(id=owner, number=f"R{request['region']}-{prefix}{owner+1:02d}",
                          grade=grade, ring=list(polygon.exterior.coords),
                          center=list(polygon.representative_point().coords[0])))
    deviations = data["joint_selection"].get("shared_seam_unresolved", [])
    (folder / "layout.json").write_text(json.dumps(dict(
        faces=faces, seams=seams, deviations=deviations, request=request,
        origin=data["origin_mm"], wall_spans=[
            (edge["nodes"], edge["source_interval"]) for edge in data["edges"]
            if len(edge["owners"]) == 1],
        production_released=False)), encoding="utf8")


if __name__ == "__main__":
    generate(Path(sys.argv[1]))

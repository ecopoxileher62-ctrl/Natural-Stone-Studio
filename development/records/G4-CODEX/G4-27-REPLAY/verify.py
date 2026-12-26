"""Compare residual owner pairs and validate seam geometry in exported B plans."""
import json
import sys
from pathlib import Path
import ezdxf
from shapely.geometry import LineString
from shapely.ops import polygonize_full, unary_union

folder = Path(__file__).resolve().parent
prev = folder.parent/"G4-26-LOCAL-RING"
pairs = json.loads((prev/"final-conflict-comparison.json").read_bytes())["new"]

def load(path, name):
    return json.loads(next(path.rglob(name)).read_bytes())

def residual(layout):
    return {tuple(sorted(row["owners"])) for row in layout["deviations"]}

old = residual(load(prev,"layout.json"))
for name in sys.argv[1:]:
    path = folder / name
    layout = load(path, "layout.json")
    current = residual(layout)
    report = load(path, "report.json")
    drawing = ezdxf.readfile(path / "plan.dxf")
    lines = []
    for item in drawing.modelspace().query("LWPOLYLINE"):
        coords = list(item.get_points("xy"))
        lines.append(LineString(coords + [coords[0]] if item.closed else coords))
    faces, cuts, dangles, invalid = polygonize_full(unary_union(lines))
    print(name, "deviations", len(layout["deviations"]))
    if name.startswith("B1200"):
        print("resolved",len(old-current),"new",len(current-old),
              "still failing", [pair for pair in pairs if tuple(pair) in current])
    print("units",drawing.units,"faces",len(faces.geoms),"area",faces.area,
          "cuts/dangles/invalid", [len(c.geoms) for c in (cuts, dangles, invalid)])
    print({key:report[key] for key in ("local_pass","area_error_mm2","native_unchanged","grade_area")})

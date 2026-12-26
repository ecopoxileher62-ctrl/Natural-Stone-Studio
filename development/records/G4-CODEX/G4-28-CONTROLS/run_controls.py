from pathlib import Path
import json
import sys
import time
import ezdxf
from nss_app.services import planar

root = Path(__file__).resolve().parent
name = sys.argv[1]
case = root / name
case.mkdir(exist_ok=True)
source = case / "input.dxf"
doc = ezdxf.new(units=4)
doc.modelspace().add_lwpolyline([(0,0),(4000,0),(4000,3000),(0,3000)],close=True)
doc.saveas(source)
raw = source.read_bytes()
settings = dict(style="A", size=[1200,1200], layout="reference")
settings.update(dict(
    small=dict(stone_scale="small",area_mix="more_small",placement="mixed",
               joint_mode="variable",joint_mm=3,joint_max_mm=8),
    large=dict(stone_scale="large",area_mix="more_large",joint_mode="equal",joint_mm=5),
    mixed=dict(placement='mixed'),
    balanced=dict(area_mix='balanced'),
    standard={}
)[name])
start = time.monotonic()
layouts = planar.generate(raw, {"all":settings}, case, 43, print)
out = case / "plan.dxf"
export = planar.export_plan(raw, layouts, out)
layout = layouts[0]
widths = [e.dxf.get("const_width",0) for e in ezdxf.readfile(out).modelspace().query("LWPOLYLINE") if e.dxf.layer == planar.JOINT]
assert widths == layout.get("joint_widths_mm", [0]*len(layout["seams"]))
print(json.dumps(dict(seconds=time.monotonic()-start, faces=len(layout["faces"]),
                      settings=settings, grade=layout["grade_distribution"], peak=layout["scale"]["envelope_mm"],
                      joint_area=layout.get("joint_area_mm2",0), widths=[min(widths),max(widths)],
                      export=export),ensure_ascii=False))

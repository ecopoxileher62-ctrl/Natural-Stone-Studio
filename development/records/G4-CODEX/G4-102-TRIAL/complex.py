import sys,os,ctypes,traceback
from pathlib import Path
root=Path(__file__).resolve().parent
sys.stdout=sys.stderr=open(root/(Path(__file__).stem+".log"),"w",encoding="utf8",buffering=1)
assert not ctypes.windll.shell32.IsUserAnAdmin() and sys.flags.isolated
print("isolated without admin",sys.executable)
import json
from nss_app.services import planar
assert Path(planar.__file__).resolve().is_relative_to(Path(sys.executable).resolve().parents[1])
raw=(root.parent.parent/"G0-CURVE-SUPPORT/work/curve-inputs/concave_hole.dxf").read_bytes()
cfg=json.loads((root.parent/"G4-30-CURVES/final/concave_hole/1/request.json").read_bytes())
rows=planar.generate(raw,{"all":cfg},root/"complex",43,print)
original=rows[0]["seams"]
for mode,w,h in [("variable",3,8),("tight",0,0),("equal",4,4)]:
    if mode!="variable":
        cfg.update(joint_mode=mode,joint_mm=w,joint_max_mm=h)
        rows=planar.generate(raw,{"all":cfg},root/("switch-"+mode),43,print,previous=rows,changed_only=True)
    assert rows[0]["seams"]==original
    report=planar.export_plan(raw,rows,root/(mode+".dxf"))
    assert report["regions"][0]["holes"]==1
    assert all(max(r["coverage_error_mm2"],r["closure_error_mm2"])<1e-12 for r in report["regions"])
    (root/(mode+".json")).write_text(json.dumps(dict(report=report,layout=rows)))
    print(report)
print("PASS")

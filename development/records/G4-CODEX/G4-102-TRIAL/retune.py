import sys,os,ctypes,traceback
from pathlib import Path
root=Path(__file__).resolve().parent
sys.stdout=sys.stderr=open(root/(Path(__file__).stem+".log"),"w",encoding="utf8",buffering=1)
assert not ctypes.windll.shell32.IsUserAnAdmin() and sys.flags.isolated
print("isolated without admin",sys.executable)
from pathlib import Path
import json
from nss_app.services import planar
planar.engine_path()
from paving_controls import audit_joints,joint_segments
root=Path(__file__).resolve().parent
old=root.parent
def read(path):return json.loads((old/path).read_bytes())
def retune(layout,mode,low,high):
    config=dict(layout["request"],joint_mode=mode,joint_mm=low,joint_max_mm=high)
    updated=planar.reapply_joints(layout,config)
    assert updated["seams"]==layout["seams"]
    assert [f["ring"] for f in updated["faces"]]==[f["ring"] for f in layout["faces"]]
    assert updated==json.loads(json.dumps(updated))
    audit_joints(updated)
    return updated
cad=(old/"G4-70-BLANK/bridge.dxf").read_bytes()
layout=read("G4-70-BLANK/bridge-43.json")
for spec in read("G4-78-SHAPE/cuts.json"):
    layout=planar.edit_stone(layout,**spec)
for name,source in [("runs",layout),("parts",read("G4-80-COMPOUND/fixture.json"))]:
    source.pop("locked_stones",None)
    data=source
    for mode,a,b in [("tight",0,0),("equal",5,5),("variable",2,9)]:
        data=retune(data,mode,a,b)
        assert data.get("joint_parts")==source.get("joint_parts")
        if mode=="variable" and name=="runs":
            widths=dict(zip(data["joint_slots"],data["joint_widths_mm"]))
            assert len(data["joint_runs"])==2
            assert all(len({widths[k] for k in run})==1 for run in data["joint_runs"])
        if mode=="variable" and name=="parts":
            assert any(len({v for _,v in group})>1 for group in joint_segments(data))
        key=name+"-"+mode
        report=planar.export_plan(cad,[data],root/(key+".dxf"))
        assert all(r["closure_error_mm2"]==r["coverage_error_mm2"]==0 for r in report["regions"])
        (root/(key+".json")).write_text(json.dumps(dict(report=report,data=data)))
        print(key,report["regions"],flush=True)

print('PASS')

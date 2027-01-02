import sys,json,time
from pathlib import Path
from nss_app.services import planar
base=Path(__file__).resolve().parent.parent/"G4-92-JOINT"
folder=base.parent/"G4-95-QUEUE"/sys.argv[1]
shape=sys.argv[2]
raw=(base/"sample/source.dxf").read_bytes() if shape=="E" else (base.parent/{"C":"G4-29-MATRIX/B43.dxf","holes":"G4-87-AREA/holes.dxf","concave":"G4-87-AREA/concave.dxf"}[shape]).read_bytes()
cfg=dict(style="B" if shape=="concave" else "C",size=[1500,1000] if shape=="concave" else [1800,1200],
         stone_scale="standard" if shape=="C" else "large",joint_mode="equal",joint_mm=5,joint_max_mm=5)
if shape=="E":
    cfg=json.loads((base/"sample/request.json").read_bytes())
start=time.perf_counter()
rows=planar.generate(raw,{"all":cfg},folder,47 if shape=="E" else 43,lambda msg:None)
duration=time.perf_counter()-start
def audit(name,data):
    check=planar.export_plan(raw,data,folder/(name+".dxf"))
    return check["regions"]
print(duration,len(rows[0]["faces"]),rows[0]["grade_distribution"]["passed"],flush=True)
results=dict(seconds=duration,first=audit("first",rows))
second=dict(cfg,joint_mode="variable",joint_mm=3,joint_max_mm=10)
if shape=="E":
    second=dict(cfg,joint_mode="equal",joint_mm=5,joint_max_mm=5)
start=time.perf_counter()
updated=planar.generate(raw,{"all":second},folder/"change",44,lambda msg:None,previous=rows,changed_only=True)
results["change_seconds"]=time.perf_counter()-start
results["second"]=audit("second",updated)
assert rows[0]["seams"]==updated[0]["seams"]
(folder/"result.json").write_text(json.dumps(results,indent=2))
print(results)





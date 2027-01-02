import json,sys
from pathlib import Path
from nss_app.services import planar
root=Path(__file__).parent
samples=list(root.parent.glob("G4-87-AREA/runs/*/1/layout.json"))+list(root.parent.glob("G4-88-BATCH/all/*/layout.json"))
for mode,a,z in [("equal",5,5),("variable",3,10),("equal",10,10),("variable",5,20)]:
    failures=[]
    for p in samples:
        row=json.loads(p.read_bytes())
        try:
            planar.reapply_joints(row,dict(row["request"],joint_mode=mode,joint_mm=a,joint_max_mm=z))
        except Exception as e:
            failures.append((str(p.relative_to(root.parent)),str(e)))
    print(mode,a,z,len(samples),len(failures),failures[:3])

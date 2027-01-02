from pathlib import Path
import json
from board_edit import edit
from paving_controls import apply_joints,audit_joints,joint_segments
from shapely import Point,LineString
root=Path(__file__).resolve().parent
data=json.loads((root.parent/"G4-70-BLANK/bridge-43.json").read_bytes())
op=json.loads((root.parent/"G4-78-SHAPE/cuts.json").read_bytes())[0]
i=data["joint_slots"].index(227)
edge=data["seams"][i]
print(i,len(edge),LineString(edge).project(Point(op["click"]["start"]),normalized=True))
n=(len(edge)-1)//3
data["joint_parts"]={"227":[[n,227],[len(edge)-1-n, max(data["joint_slots"])+1]]}
data.update(apply_joints(data["faces"],data["seams"],data["request"],data["joint_slots"],parts=data["joint_parts"]))
(root/"fixture.json").write_text(json.dumps(data))
data=json.loads((root/"fixture.json").read_bytes())
audit_joints(data)
out=edit(data,**op)
print(out["joint_parts"])
kids=out["last_cut"]["changed"]
print(kids)
spec=dict(number=kids[0],mode="rejoin",amount=1,click=dict(selected=kids,start=[0,0],end=[1,1]))
(root/"join.json").write_text(json.dumps(spec))
restored=edit(out,**spec)
assert restored["seams"]==data["seams"]
assert restored["joint_parts"]==data["joint_parts"]
print("verified")

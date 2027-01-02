from pathlib import Path
import json
from board_edit import edit
from paving_controls import apply_joints
root=Path(__file__).resolve().parent
data=json.loads((root.parent/"G4-66-FIELD/field/A-1-1800-standard/1/layout.json").read_bytes())
data["request"].update(joint_mode="variable",joint_mm=3,joint_max_mm=8)
data.update(apply_joints(data["faces"],data["seams"],data["request"]))
spec=json.loads((root.parent/"G4-78-SHAPE/merges.json").read_bytes())["merge3"]
data["locked_stones"]=[next(f["number"] for f in data["faces"] if f["number"] not in spec["click"]["selected"])]
(root/"variable.json").write_text(json.dumps(data))
out=edit(json.loads((root/"variable.json").read_bytes()),**spec)
print(len(out["faces"]))

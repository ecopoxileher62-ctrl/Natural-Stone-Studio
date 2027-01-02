from pathlib import Path
import json
from board_edit import edit,segment
root=Path(__file__).resolve().parent
old=root.parent/"G4-79-RIM"
data=edit(json.loads((old/"variable.json").read_bytes()),**json.loads((old/"merges.json").read_bytes())["merge3"])
idx=data["joint_slots"].index(349)
edge=data["seams"][idx]
def owners(line):
    return [f for f in data["faces"] if any(segment(a,b)==segment(*line[:2]) for a,b in zip(f["ring"],f["ring"][1:]))]
print([(f["number"],f["center"]) for f in owners(edge)],edge[0],edge[-1])

import json
from pathlib import Path
from board_edit import edit
root=Path(__file__).resolve().parent
base=json.loads((root.parent/"G4-70-BLANK/bridge-43.json").read_bytes())
spec=json.loads((root/"cuts.json").read_bytes())[0]
data=edit(base,**spec)
kids=sorted({f["number"] for f in data["faces"]}-{f["number"] for f in base["faces"]})
if len(kids)==1:kids.append(spec["number"])
print(kids)
out=edit(data,kids[0],"combine",1,dict(selected=kids,start=[0,0],end=[1,1]))
assert all(f in out["faces"] for f in data["faces"] if f["number"] not in kids)
print(len(out["faces"]), "OK")

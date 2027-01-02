from pathlib import Path
import json
from board_edit import edit
root=Path(__file__).resolve().parent
data=json.loads((root.parent/"G4-70-BLANK/bridge-43.json").read_bytes())
cuts=[]
for f in sorted(data["faces"],key=lambda f:not "w" in f["number"]):
    if f["grade"]!="P" or f["number"] in data["locked_stones"]:continue
    try:
        out=edit(data,f["number"],"split",1,f["center"])
        seam=out["seams"][-1]
        names=sorted(set(out["manual_edits"][-1]["affected"])&{k["number"] for k in data["faces"]})
        spec=dict(number=f["number"],mode="cut",amount=1,click=dict(start=seam[0],end=seam[-1],selected=names))
        out=edit(data,**spec)
        print("pass",spec)
        cuts.append(spec)
        data=out
        (root/"cuts.json").write_text(json.dumps(cuts))
        if len(cuts)==2:break
    except ValueError as exc:
        print(f["number"],exc)

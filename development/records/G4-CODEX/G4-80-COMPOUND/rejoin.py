from pathlib import Path
import json
from board_edit import edit
root=Path(__file__).resolve().parent.parent
data=json.loads((root/"G4-70-BLANK/bridge-43.json").read_bytes())
for op in json.loads((root/"G4-78-SHAPE/cuts.json").read_bytes()):
    before=data
    data=edit(before,**op)
    kids=sorted({f["number"] for f in data["faces"]}-{f["number"] for f in before["faces"]})
    if len(kids)==1:kids.append(op["number"])
    kids=data["last_cut"]["changed"]
    try:result=edit(data,kids[0],"rejoin",1,dict(selected=kids,start=[0,0],end=[1,1]))
    except ValueError as error:print(kids,error)
    else:
        assert all(f in result["faces"] for f in data["faces"] if f["number"] not in kids)
        print(kids,"OK",len(result["faces"]))

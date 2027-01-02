import json
from pathlib import Path
from board_edit import edit,segment
from selection_geometry import handles
root=Path(__file__).resolve().parent
data=json.loads((root.parent/"G4-30-CURVES/final/concave_hole/1/layout.json").read_bytes())
names={f["number"] for f in data["faces"]}
for pt,info in handles(data,names,"rim").items():
    if len(info)!=4:continue
    edge=segment(*data["seams"][info[0]][:2])
    pair=[f["number"] for f in data["faces"] if any(segment(a,b)==edge for a,b in zip(f["ring"],f["ring"][1:]))]
    for path in info[3]:
        if len(path)<3:continue
        spec=dict(number=pair[0],mode="rim",amount=1,click=dict(selected=pair,start=pt,end=[.36*x+.64*y for x,y in zip(pt,path[1])]))
        try:out=edit(data,**spec)
        except ValueError as exc:
            print(exc)
            continue
        print(spec)
        (root/"curve-case.json").write_text(json.dumps(spec))
        exit()
raise RuntimeError("no curve")

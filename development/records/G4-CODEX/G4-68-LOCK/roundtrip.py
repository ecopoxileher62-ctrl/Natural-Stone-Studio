import json
from pathlib import Path
from board_edit import edit
from nss_app.services import planar
root=Path(__file__).parent
source=json.loads((root.parent/"G4-66-FIELD/field/C-1-1800-standard/1/layout.json").read_bytes())
import sys
if len(sys.argv)>1:
    source=json.loads((root.parent/f"G4-66-FIELD/field/{sys.argv[1]}-1-1800-standard/1/layout.json").read_bytes())
source["locked_stones"]=[source["faces"][3]["number"]]
raw=planar.calculation_view((root.parent/"G4-29-MATRIX/B43.dxf").read_bytes(), True)
def save(mode,d):
    assert source["faces"][3] in d["faces"]
    result=planar.export_plan(raw,[d],root/(mode+".dxf"))
    (root/(mode+".json")).write_text(json.dumps(result,indent=2),encoding="utf8")
    print(mode,result["faces"],result["seams"],result["regions"][0]["closure_error_mm2"])
    assert result["regions"][0]["closure_error_mm2"]==0
from board_edit import segment
from shapely.geometry import Polygon
from collections import defaultdict,Counter
owners=defaultdict(list)
errors=Counter()
for f in source["faces"]:
    for a,b in zip(f["ring"],f["ring"][1:]):
        owners[segment(a,b)].append(f)
for line in source["seams"]:
    a,b=owners[segment(*line[:2])]
    if {a["id"],b["id"]}!={33,199}:continue
    poly=Polygon(a["ring"]).union(Polygon(b["ring"]))
    if poly.area>1400000: continue
    try:
        d=edit(source,a["number"],"merge",1,line[len(line)//2])
    except ValueError as e:
        errors[str(e)]+=1
        continue
    print(a["number"],b["number"])
    save("merge",d)
    f=d["faces"][-1]
    print(f["number"])
    split=edit(d,f["number"],"split",1,f["center"])
    save("resplit",split)
    break
print(errors)

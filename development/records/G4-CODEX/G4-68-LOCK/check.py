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
for mode in (["split"] if len(sys.argv)>1 else ["free","split"]):
    for f in sorted(source["faces"],key=lambda f:f["number"]!="R1-Pw79"):
        if mode=="split" and f["grade"]!="P":
            continue
        if len(sys.argv)>2 and sys.argv[2]!="wall" and f["number"]!=sys.argv[2]:
            continue
        if len(sys.argv)>2 and "w" not in f["number"]:
            continue
        try:
            d=edit(source,f["number"],mode,1,f["center"])
        except ValueError as e:
            print(mode,f["number"],e)
            continue
        print(mode,f["number"])
        save(mode,d)
        if mode=="split":
            line=d["seams"][-1]
            merged=edit(d,d["faces"][-1]["number"],"merge",1,line[len(line)//2])
            save("merge",merged)
        break
    else:
        raise AssertionError(mode)

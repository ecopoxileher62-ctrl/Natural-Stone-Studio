from pathlib import Path
import json
from collections import Counter
from nss_app.services import planar
from board_edit import edit
from selection_geometry import vertices
root=Path(__file__).parent
src=root.parent/"G4-70-BLANK"
data=json.loads((src/"bridge-43.json").read_bytes())
names={f["number"] for f in data["faces"]}
nodes=vertices(data,names)
print("eligible",len(nodes))
fail=Counter()
for node in nodes:
    selected={f["number"] for f in data["faces"] if list(node) in f["ring"]}
    click=dict(start=node,end=[node[0]+3,node[1]+2],selected=sorted(selected))
    try:
        after=edit(data,min(selected),"node",1,click)
    except ValueError as exc:
        fail[str(exc)]+=1
        continue
    assert all(f in after["faces"] for f in data["faces"] if f["number"] not in selected)
    assert data["locked_stones"]==after["locked_stones"]
    report=planar.export_plan((src/"bridge.dxf").read_bytes(),[after],root/"holes.dxf")
    assert report["regions"][0]["holes"]==2 and report["regions"][0]["closure_error_mm2"]==0
    print("PASS",click,report["regions"])
    (root/"holes.json").write_text(json.dumps(after))
    (root/"holes-report.json").write_text(json.dumps(report))
    break
else:
    print(fail.most_common(4))
    raise AssertionError("no valid node")

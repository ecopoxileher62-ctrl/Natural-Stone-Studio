from pathlib import Path
import json,time
from board_edit import edit
from nss_app.services import planar
root=Path(__file__).parent
d=json.loads((root.parent/"G4-66-FIELD/field/C-1-1800-standard/1/layout.json").read_bytes())
d["locked_stones"]=["R1-M04"]
start=time.time()
v=edit(d,"R1-M04","partition",1,None)
print(time.time()-start,v["moved_nodes"],len(v["manual_edits"][-1]["affected"]))
print(set(f["number"] for f in d["faces"])-set(v["manual_edits"][-1]["affected"]))
assert d["faces"][3]==v["faces"][3]
raw=planar.calculation_view((root.parent/"G4-29-MATRIX/B43.dxf").read_bytes(),True)
print(planar.export_plan(raw,[v],root/"mesh.dxf"))

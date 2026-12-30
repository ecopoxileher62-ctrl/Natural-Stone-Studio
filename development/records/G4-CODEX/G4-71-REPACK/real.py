from pathlib import Path
import sys,json
root=Path(__file__).parent
old=root.parent/"G4-70-BLANK"
sys.path.insert(0,str(old))
from generate import sample
from nss_app.services import planar
from blank_partition import *
name=sys.argv[1]
src=sample(name)
folder=root/("engine-"+name)
result=generate(src,folder)
assert all(f in result["faces"] for f in src["faces"] if f["number"] in src["locked_stones"])
assert graph_signature(src)!=graph_signature(result)
raw=planar.calculation_view((Path("application/fixtures/single_region_with_hole.dxf") if name!="C" else old.parent/"G4-29-MATRIX/B43.dxf").read_bytes(),True)
report=planar.export_plan(raw,[result],folder/"output.dxf")
(folder/"output.json").write_text(json.dumps(result))
print(report)

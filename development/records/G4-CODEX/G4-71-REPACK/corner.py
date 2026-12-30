from pathlib import Path
import sys,json
root=Path(__file__).parent
old=root.parent/"G4-70-BLANK"
sys.path.insert(0,str(old))
from generate import sample
from blank_partition import assemble
from nss_app.services import planar
src=sample("R1-Mw04")
v=json.loads((old/"probe/layout.json").read_bytes())
result=assemble(src,[v],44)
assert src["faces"][3] in result["faces"]
raw=planar.calculation_view(Path("application/fixtures/single_region_with_hole.dxf").read_bytes(),True)
report=planar.export_plan(raw,[result],root/"corner.dxf")
(root/"corner.json").write_text(json.dumps(result))
print(report)

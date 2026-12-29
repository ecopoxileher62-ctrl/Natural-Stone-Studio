from generate import *
from nss_app.services import planar
name=sys.argv[1]
src=sample(name)
folder=root/("probe" if name=="R1-Mw04" else "C-44-0")
if len(sys.argv)>2:folder=root/(name+"-"+sys.argv[2]+"-0")
v=assemble(src,[json.loads((folder/"layout.json").read_bytes())],44)
print(v["grade_distribution"])
raw=planar.calculation_view((Path("application/fixtures/single_region_with_hole.dxf") if name!="C" else root.parent/"G4-29-MATRIX/B43.dxf").read_bytes(),True)
print(planar.export_plan(raw,[v],root/(name+".dxf")))

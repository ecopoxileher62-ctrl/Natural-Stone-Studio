from pathlib import Path
import ezdxf,json
from nss_app.services import planar
root=Path(__file__).resolve().parent
doc=ezdxf.new("R2010",units=4)
part=doc.blocks.new("RIM")
part.add_line((4000,2000),(4000,0))
part.add_arc((2000,2000),2000,0,180)
part.add_line((0,0),(0,2000))
part.add_line((4000,0),(0,0))
outer=doc.blocks.new("PAVING")
outer.add_blockref("RIM",(500,500))
doc.modelspace().add_blockref("PAVING",(5000,2500),dxfattribs={"rotation":30})
path=root/"nested.dxf"
doc.saveas(path)
raw=planar.calculation_view(path.read_bytes())
region,=planar.inspect(raw)
print(len(region["entity_handles"]),region["outer_area_mm2"])
layouts=planar.generate(raw,{"all":dict(style="A",size=[1800,1200],layout="reference")},root/"nested",43,lambda x:None)
report=planar.export_plan(raw,layouts,root/"nested-plan.dxf")
print(report)
assert len(ezdxf.readfile(root/"nested-plan.dxf").modelspace().query("ARC"))==1

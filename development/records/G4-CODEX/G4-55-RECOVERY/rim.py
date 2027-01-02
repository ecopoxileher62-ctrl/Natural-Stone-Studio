from pathlib import Path
import ezdxf,json,os
from nss_app.services import planar
root=Path(__file__).resolve().parent
doc=ezdxf.new("R2010",units=4)
doc.modelspace().add_circle((150,500),1800)
doc.saveas(root/"circle.dxf")
for name,path in [("circle",root/"circle.dxf"),("ellipse",root.parent/"G4-54-CONTOURS/ellipse.dxf")]:
    raw=planar.calculation_view(path.read_bytes())
    try:
        layouts=planar.generate(raw,{"all":dict(style="A",size=[1800,1200],layout="reference")},root/("rim-"+name),43,lambda x:None)
        print(name,planar.export_plan(raw,layouts,root/("rim-"+name+".dxf")))
    except Exception as exc:
        print(name,repr(exc))

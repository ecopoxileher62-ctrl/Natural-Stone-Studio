from pathlib import Path
import ezdxf,json,math
from nss_app.services import planar
root=Path(__file__).resolve().parent
def rect(m,x,y,w,h):
    a,b,c,d=(x,y),(x+w,y),(x+w,y+h),(x,y+h)
    for i,j in [(b,a),(c,d),(b,c),(a,d)]:
        m.add_line(i,j)
for name in ("segments","arc","island","concave","ellipse","bulge","legacy","gap","selfcross"):
    doc=ezdxf.new("R2010",units=4)
    m=doc.modelspace()
    if name=="segments":
        rect(m,-1000,150,4000,3000)
        m.add_text("courtyard")
    elif name=="arc":
        m.add_line((4000,2000),(4000,0))
        m.add_arc((2000,2000),2000,0,180)
        m.add_line((0,0),(0,2000))
        m.add_line((4000,0),(0,0))
    elif name=="island":
        rect(m,0,0,9000,8000)
        m.add_circle((4300,3700),2600)
        rect(m,3500,3000,1600,1300)
        m.add_circle((8000,6500),450)
    elif name=="concave":
        m.add_lwpolyline([(0,0),(5000,0),(5000,3500),(2800,3500),(2800,1800),(0,1800)],close=True)
    elif name=="ellipse":
        m.add_ellipse((0,0),(2000,700),.72)
    elif name=="bulge":
        m.add_lwpolyline([(0,0,0),(4500,0,.33),(4500,2600,0),(0,2600,0)],format="xyb",close=True)
    elif name=="legacy":
        m.add_polyline2d([(0,0),(3500,0),(3200,2400),(0,3100)],close=True)
    elif name=="gap":
        m.add_lwpolyline([(0,0),(3000,0),(3000,3000),(0,3000),(0,.001)])
    else:
        m.add_lwpolyline([(0,0),(3000,3000),(3000,0),(0,3000)],close=True)
    file=root/(name+".dxf")
    doc.saveas(file)
    raw=planar.calculation_view(file.read_bytes())
    try:
        regions=planar.inspect(raw)
        assert name not in ("gap","selfcross")
        assert all(len(r["paths"])==1+len(r["hole_loops"]) for r in regions)
        print(name,[(len(r["paths"]),round(r["outer_area_mm2"])) for r in regions])
    except ValueError as exc:
        print(name,str(exc))
        if name not in ("gap","selfcross"):raise
for name in ("segments","arc"):
    raw=(root/(name+".dxf")).read_bytes()
    try:
        layouts=planar.generate(raw,{"all":dict(style="A",size=[1800,1200],layout="reference")},root/name,43,lambda x:None)
        report=planar.export_plan(raw,layouts,root/(name+"-plan.dxf"))
        print(name,report)
        (root/(name+".json")).write_text(json.dumps(report,indent=2,ensure_ascii=False))
    except Exception:
        import traceback
        traceback.print_exc()

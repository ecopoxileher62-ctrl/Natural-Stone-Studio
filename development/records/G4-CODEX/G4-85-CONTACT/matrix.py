from pathlib import Path
import sys,json,ezdxf
from nss_app.services import planar
root=Path(__file__).resolve().parent
cases={"concave":[[(0,0),(6000,0),(6000,3800),(4200,3800),(4200,1550),(2400,1550),(2400,3000),(0,3000)]],
"holes":[[(0,0),(6200,0),(6200,4000),(0,4000)]]+[[(x,1300),(x+800,1300),(x+800,2500),(x,2500)] for x in (1300,4050)],
"strip":[[(0,0),(8700,0),(8700,1150),(0,1150)]]}
def run(i):
    shape=list(cases)[i%3]
    cad=root.parent/"G4-84-REGIONS"/(shape+".dxf")
    if not cad.exists():
        doc=ezdxf.new()
        doc.units=4
        for points in cases[shape]:doc.modelspace().add_lwpolyline(points,close=True)
        doc.saveas(cad)
    out=root/sys.argv[1]/str(i)
    config=dict(style="ABCDE"[i%5],size=[1800,1200] if i<5 else [1200,900],stone_scale=["standard","small","large"][i%3 if i<5 else (i+1)%3])
    if sys.argv[1]=="alternate":
        config["stone_scale"]=["small","large","standard","large","standard"][i%5]
    print(i,shape,config,flush=True)
    try:
        data=planar.generate(cad.read_bytes(),{"all":config},out,43,lambda m:None)
        audit=planar.export_plan(cad.read_bytes(),data,out/"out.dxf")
        print(i,"DXF",audit["regions"],"distribution",data[0]["grade_distribution"]["passed"],flush=True)
        (out/"audit.json").write_text(json.dumps(audit))
    except Exception as exc:print(i,type(exc).__name__,str(exc)[:220],flush=True)
for i in map(int,sys.argv[2:]):run(i)

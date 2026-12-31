from pathlib import Path
import sys,json,ezdxf
from nss_app.services import planar
root=Path(__file__).resolve().parent
cases={"concave":[[(0,0),(6000,0),(6000,3800),(4200,3800),(4200,1550),(2400,1550),(2400,3000),(0,3000),(0,2100),(850,2100),(850,1100),(0,1100)]],
"holes":[[(0,0),(6200,0),(6200,4000),(0,4000)]]+[[(x,1300),(x+800,1300),(x+800,2500),(x,2500)] for x in (1300,4050)],
"strip":[[(0,0),(8700,0),(8700,1400),(4200,1100),(0,1250)]]}
def run(i):
    shape=list(cases)[(i%5+i//5)%3]
    cad=root/(shape+".dxf")
    if not cad.exists():
        doc=ezdxf.new()
        doc.units=4
        for points in cases[shape]:
            doc.modelspace().add_lwpolyline(points, close=True)
        doc.saveas(cad)
    out=root/"runs"/str(i)
    config=dict(style="ABCDE"[i%5], size=[1800,1200] if i%2==0 else [1500,1000],
                stone_scale=["standard","small","large"][i//5])
    print(i,shape,config,flush=True)
    try:
        data=planar.generate(cad.read_bytes(),{"all":config},out,43,lambda m:None)
        audit=planar.export_plan(cad.read_bytes(),data,out/"out.dxf")
        print(i,"DXF",audit["regions"],"distribution",data[0]["grade_distribution"]["passed"],flush=True)
        (out/"audit.json").write_text(json.dumps(audit))
    except Exception as exc:print(i,type(exc).__name__,str(exc)[:220],flush=True)
if __name__ == "__main__":
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(run, map(int,sys.argv[1:])))

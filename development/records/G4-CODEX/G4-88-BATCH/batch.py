from pathlib import Path
import json
import ezdxf
from nss_app.services import planar

root=Path(__file__).resolve().parent
cad=root/"mixed.dxf"
if not cad.exists():
    doc=ezdxf.new()
    doc.units=4
    def add(x,ring):
        doc.modelspace().add_lwpolyline([(x+a,b,*rest) for a,b,*rest in ring],format="xyb",close=True)
    add(0,[(0,0),(6200,0),(6200,4000),(3500,4000),(3500,3100),(2300,3100),(2300,4000),(0,4000)])
    for x in (1300,4050):
        add(x,[(0,1300),(800,1300),(800,2500),(0,2500)])
    add(8000,[(0,0),(5200,0),(5200,1400),(3200,1400),(3200,3000),(0,3000)])
    add(15000,[(0,0),(8700,0),(8700,1400),(4200,1100),(0,1250)])
    add(26000,[(0,0),(3800,0),(3800,2200,.12),(0,2200)])
    add(32000,[(0,0),(4500,0),(4100,2300),(500,2600)])
    doc.saveas(cad)
raw=cad.read_bytes()
regions=planar.inspect(raw)
assert len(regions)==5
cfg={"all":dict(style="A",size=[1800,1200])}
for i,r in enumerate(regions,1):
    cfg[str(i)]=dict(style="ABCDE"[i-1],size=[1800,1200] if i%2 else [1500,1000],
                     stone_scale=["standard","small","large","standard","large"][i-1])
if __name__=="__main__":
    errors={}
    rows=planar.generate(raw,cfg,root/"all",43,print,failures=errors)
    (root/"batch.json").write_text(json.dumps(dict(errors=errors,layouts=rows)))
    print(errors)
    if len(rows)==5:
        audit=planar.export_plan(raw,rows,root/"all.dxf")
        (root/"audit.json").write_text(json.dumps(audit,indent=2))

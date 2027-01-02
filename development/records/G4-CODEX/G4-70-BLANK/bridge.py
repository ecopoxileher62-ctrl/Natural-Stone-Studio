from generate import *
from nss_app.services import planar
from shapely.affinity import translate
from copy import deepcopy
from paving_controls import apply_joints
import ezdxf

def moved(v):
    b=deepcopy(v)
    for f in b["faces"]:
        for pt in f["ring"]:
            pt[0]+=6800
    for l in b["seams"]:
        for pt in l:
            pt[0]+=6800
    return b

def fixture():
    a=sample("R1-Mw04")
    d,_,_=domains(a)
    ring=[[6000,3510],[6400,3330],[6800,3510],[6800,3810],[6400,3950],[6000,3810],[6000,3510]]
    shape=union_all([d,Polygon(ring),translate(d,6800)])
    pin=dict(id=200,number="R1-Mw201",grade="M",ring=ring,center=[6400,3650])
    v=dict(request=dict(a["request"],area=shape.area),faces=[pin],locked_stones=[pin["number"]],
           origin=[0,0],scale=a["scale"],seams=[ring[2:4],ring[-2:]],
           blank_domain=dict(shell=list(shape.exterior.coords),holes=[list(h.coords) for h in shape.interiors]))
    v.update(apply_joints(v["faces"],v["seams"],v["request"]))
    cad=ezdxf.new(units=4)
    for line in [shape.exterior,*shape.interiors]:
        cad.modelspace().add_lwpolyline(list(line.coords)[:-1],close=True)
    cad.saveas(root/"bridge.dxf")
    return v,a

if __name__=="__main__":
    src,a=fixture()
    raw=planar.calculation_view((root/"bridge.dxf").read_bytes(),True)
    for seed in (43,44,45):
        v=a if seed==43 else json.loads((root/f"room-{seed}/layout.json").read_bytes())
        result=assemble(src,[v,moved(v)],seed)
        assert src["faces"][0]==result["faces"][0]
        print(seed,len(result["faces"]),len(result["seams"]),flush=True)
        report=planar.export_plan(raw,[result],root/f"check-{seed}.dxf")
        print(report["regions"])
        (root/f"bridge-{seed}.json").write_text(json.dumps(result))
        src=json.loads(json.dumps(result))


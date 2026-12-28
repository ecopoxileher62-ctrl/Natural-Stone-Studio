from pathlib import Path
import io,zipfile,ezdxf,json
root=Path(__file__).resolve().parent
z=zipfile.ZipFile(root/"remote.zip")
def entities(doc):
    data=[]
    for e in doc.modelspace():
        k=e.dxftype()
        if k=="LWPOLYLINE":
            shape=(e.closed, list(e.get_points("xyb")))
        elif k=="TEXT":
            shape=(e.dxf.text,tuple(e.dxf.insert),e.dxf.height,e.dxf.rotation,tuple(e.dxf.get("align_point",e.dxf.insert)))
        elif k=="LINE":
            shape=(tuple(e.dxf.start),tuple(e.dxf.end))
        else:
            assert k=="ARC"
            shape=(tuple(e.dxf.center),e.dxf.radius,e.dxf.start_angle,e.dxf.end_angle)
        data.append((k,e.dxf.layer,doc.layers.get(e.dxf.layer).dxf.color,shape))
    return data
a=entities(ezdxf.readfile(root/"verified.dxf"))
b=entities(ezdxf.read(io.StringIO(z.read("verified.dxf").decode("utf8"),newline=None)))
print(len(a),len(b),"different",sum(i!=j for i,j in zip(a,b)))
print("same report",json.loads(z.read("readback.json"))==json.loads((root/"readback.json").read_text(encoding="utf8")))
from math import dist
assert len(a)==len(b)==240
assert json.loads(z.read("readback.json"))==json.loads((root/"readback.json").read_text(encoding="utf8"))
points=[]
labels=[]
for left,right in zip(a,b):
    assert left[:3]==right[:3]
    k=left[0]
    x,y=left[3],right[3]
    if k=="LWPOLYLINE":
        assert x[0]==y[0] and len(x[1])==len(y[1])
        for v,w in zip(x[1],y[1]):
            assert v[2]==w[2]
            points.append(dist(v[:2],w[:2]))
    elif k=="TEXT":
        assert x[0]==y[0]
        labels.append(dist(x[1],y[1]))
    else:
        assert x==y
print("max displacement mm",max(points),"max label shift mm",max(labels))
print("exact match",a==b)

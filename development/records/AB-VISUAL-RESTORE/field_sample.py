"""Produce fabrication diagnostics and a CAD-readback visual sample."""
from pathlib import Path
from time import monotonic
from collections import Counter,defaultdict
from hashlib import sha256
import json
import ezdxf
import numpy as np
from PIL import Image,ImageDraw
from shapely.geometry import LineString,Polygon,box
from shapely.ops import polygonize_full
from shapely import union_all
from field_generator import generate
from curve_machining import measure,GRADER
from stock_fit_continuous import exact_stock_fit

OUT=Path(__file__).resolve().parent/'a-field'
CASES=[(3750,1600,38,43),(3750,1600,38,44),(3000,2000,38,45)]


def save(p,data):
    p.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':'),allow_nan=False)+'\n',encoding='utf8')


def export(folder,data):
    doc=ezdxf.new('R2018')
    doc.units=4
    for name in ['BOUNDARY','JOINT']:doc.layers.new(name)
    for e in data['edges']:
        doc.modelspace().add_lwpolyline(e['points'],dxfattribs={'layer':'JOINT' if len(e['owners'])==2 else 'BOUNDARY'})
    doc.saveas(folder/'network.dxf')


def read(folder,data):
    doc=ezdxf.readfile(folder/'network.dxf')
    assert doc.units==4
    paths=[LineString(e.get_points('xy')) for e in doc.modelspace()]
    assert len(paths)==len(data['edges'])
    for s,e in zip(paths,data['edges']):
        assert np.array_equal(np.array(s.coords),np.array(e['points']))
    return paths


def preview(folder,data,paths):
    width=1500
    scale=(width-4)/data['width']
    height=round(scale*data['height'])+4
    img=Image.new('L',(width*3,height*3),255)
    pen=ImageDraw.Draw(img)
    for s in paths:
        pts=[(round((x*scale+2)*3),round((2+(data['height']-y)*scale)*3)) for x,y in s.coords]
        pen.line(pts,fill=0,width=12,joint='curve')
        for x,y in (pts[0],pts[-1]):pen.ellipse((x-5,y-5,x+5,y+5),fill=0)
    img.resize((width,height),Image.Resampling.LANCZOS).save(folder/'sample.png')


def inspect(data,paths):
    domain=box(0,0,data['width'],data['height'])
    net=union_all(paths)
    polys,cuts,dangles,invalid=polygonize_full(net)
    degree=Counter(q for line in paths for q in (line.coords[0],line.coords[-1]))
    result=dict(faces=len(polys.geoms),degrees=sorted(degree.values()),unclosed=cuts.length+dangles.length+invalid.length,
        duplicate_mm=sum(s.length for s in paths)-net.length,delta_mm2=union_all(polys.geoms).symmetric_difference(domain).area,
        visual_accepted=False,construction_released=False)
    assert len(polys.geoms)==data['stones'] and result['unclosed']==0 and abs(result['duplicate_mm'])<1e-6
    assert result['delta_mm2']<1e-6 and max(degree.values())==3 and min(degree.values())==2
    groups=defaultdict(list)
    for line,e in zip(paths,data['edges']):
        for i in e['owners']:groups[i].append(line)
    faces=[]
    for i in range(data['stones']):
        p,c,d,u=polygonize_full(groups[i])
        assert len(p.geoms)==1 and c.is_empty and d.is_empty and u.is_empty
        f=p.geoms[0]
        assert f.is_valid and not f.interiors
        faces.append(f)
    assert abs(sum(f.area for f in faces)-domain.area)<1e-6
    assert abs(union_all(faces).area-domain.area)<1e-6
    records=[]
    grades=Counter()
    fails=Counter()
    for i,f in enumerate(faces):
        check=measure(f)
        grade=GRADER.classify(str(i),f)
        check['grade']=str(grade.grade)
        grades[check['grade']]+=f.area/domain.area
        check['fixture_fit']=exact_stock_fit(list(f.exterior.coords)[:-1],1170.,570.,tolerance=0).fits
        fails.update(check['hard_failures'])
        records.append(check)
    pairs=[e['owners'] for e in data['edges'] if len(e['owners'])==2]
    small=np.argsort([f.area for f in faces])[:round(.2*len(faces))]
    result.update(stones=records,grades=grades,failures=fails,net_blocked=sum(not m['fixture_fit'] for m in records),
                  small_pairs=sum(i in small and j in small for i,j in pairs),contacts=len(pairs),
                  median_adjacent_ratio=float(np.median([max(faces[i].area,faces[j].area)/min(faces[i].area,faces[j].area) for i,j in pairs])))
    return result


def run(case,version='v1'):
    start=monotonic()
    params=CASES[case]
    folder=OUT/version/str(params[-1])
    folder.mkdir(parents=True,exist_ok=False)
    style=json.loads((OUT/'style.json').read_bytes())
    from field_balance import synthesize
    from field_joint import produce
    data={'v1':generate,'v2':synthesize,'joint':produce}[version](*params,style)
    save(folder/'geometry.json',data)
    export(folder,data)
    paths=read(folder,data)
    preview(folder,data,paths)
    r=inspect(data,paths)
    save(folder/'audit.json',r)
    assert monotonic()-start<60
    print(params[-1],{k:v for k,v in r.items() if k not in ('degrees','stones')})

if __name__=='__main__':
    import sys
    run(int(sys.argv[1]),sys.argv[2])

"""Independent checks against input DXF, without the generator's curve evaluation."""
from pathlib import Path
import math,json,sys
import numpy as np
import ezdxf
from shapely.geometry import Point,LineString
from regions import JOINT

def verify(out):
    doc=ezdxf.readfile(Path('curve-inputs')/(out.name+'.dxf'))
    actual=ezdxf.readfile(out/'network.dxf')
    seams=iter(e for e in actual.modelspace() if e.dxf.layer==JOINT)
    g=json.loads((out/'geometry.json').read_bytes())
    tests={};dev=[];errors=[]
    for edge in g['edges']:
        if not edge['source_interval']:continue
        idx,a,b=edge['source_interval']
        s=g['spans'][idx]
        e=doc.entitydb[s['handle']]
        if e.dxftype() in ('LWPOLYLINE','POLYLINE'):
            e=list(e.virtual_entities())[s['part']]
        def point(t):
            if e.dxftype()=='LINE':q=e.dxf.start.lerp(e.dxf.end,t)
            elif e.dxftype()=='SPLINE':q=e.construction_tool().point(t)
            elif e.dxftype()=='ELLIPSE':q=next(e.vertices([t]))
            else:q=next(e.vertices([math.degrees(t)]))
            return np.array(tuple(q)[:2])
        for k,t in zip(edge['nodes'],[a,b]):tests.setdefault(k,[]).append(point(t))
        chord=LineString(np.array(edge['points'])+g['origin_mm'])
        dev.extend(chord.distance(Point(point(t))) for t in np.linspace(a,b,257))
    for edge in g['edges']:
        if edge['source_interval']:continue
        xy=next(seams).get_points('xy')
        for node,q in zip(edge['nodes'],[xy[0],xy[-1]]):
            if node in tests:errors.append(max(float(np.linalg.norm(q-v)) for v in tests[node]))
    assert next(seams,None) is None
    assert max(errors)<=1e-6 and max(dev)<=.01
    return dict(contacts=len(errors),max_contact_mm=max(errors),sampled_chord_mm=max(dev))

if __name__=='__main__':
    root=Path(sys.argv[1])
    result={d.name:verify(d) for d in sorted(root.iterdir()) if d.is_dir()}
    assert len(result)==4
    print(json.dumps(result,indent=2))

"""Fixed-area compensation trial on A. Each construction runs once."""
import json
from math import hypot
from time import monotonic

import ezdxf
from shapely.geometry import LineString

from curve_machining import (SRC, OUT, LAYER, partition, neighbours, fillet,
                             measure, geometry_metrics, read, check, interpolated)


def trim(a,t,b,reach):
    return list(fillet(a,t,b,reach).coords)[1:-1]


def move_end(line, end):
    pts=list(line.coords)
    dx,dy=end[0]-pts[-1][0],end[1]-pts[-1][1]
    result=[]
    distance=0
    for i,(x,y) in enumerate(pts[:-1]):
        if i:
            distance+=hypot(x-pts[i-1][0],y-pts[i-1][1])
        result.append((x+dx*distance/line.length,y+dy*distance/line.length))
    return LineString([*result,end])


def stagger(lines,base):
    # Offset both T controls on opposite sides of the original axis.
    a,t=base[5].coords
    u,b=base[8].coords
    p=(t[0]-23,t[1]-3)
    q=(u[0]+25,u[1]+3)
    arc1=trim(a,p,q,58)
    arc2=trim(p,q,b,62)
    lines[5]=LineString([a,*arc1[:11]])
    lines[6]=LineString(arc1[10:]+arc2[:11])
    lines[8]=LineString([*arc2[10:],b])
    lines[7]=LineString([arc1[10],base[7].coords[-1]])
    lines[1]=move_end(lines[1],arc2[10])


def diagonal(lines,base):
    # Concentrate the turn by the T and shift it along the original chord
    # towards 06 to share the transferred area with 04.
    a,t=base[12].coords
    b=base[14].coords[-1]
    p=interpolated(a,t,.45)
    q=(t[0]-13,t[1]-31)
    arc1=trim(a,p,q,60)
    arc2=trim(p,q,b,86)
    lines[12]=LineString([a,*arc1,*arc2[:11]])
    lines[14]=LineString([*arc2[10:],b])
    lines[13]=LineString([base[13].coords[0],arc2[10]])


def run():
    target=OUT/'balanced'
    target.mkdir(exist_ok=False)
    filename='A-pair-check.dxf'
    doc=ezdxf.readfile(OUT/'joint'/filename)
    rim,lines,labels=read(doc)
    _,base,_=read(ezdxf.readfile(SRC/filename))
    original=partition(rim,base,labels)
    owners=neighbours(base,original)
    log=[]
    start=monotonic()
    for method in [stagger,diagonal]:
        if monotonic()-start>15:
            raise TimeoutError(method.__name__)
        trial=lines.copy()
        method(trial,base)
        changes={i:s.wkb_hex for i,s in enumerate(trial) if s.wkb!=lines[i].wkb}
        row=dict(name=method.__name__,proposed=changes)
        log.append(row)
        try:
            faces=partition(rim,trial,labels)
            if neighbours(trial,faces)!=owners:
                raise ValueError('owners')
        except (AssertionError,ValueError) as exc:
            row['failure']=str(exc) or 'topology'
            continue
        errors={}
        for k in sorted({k for i in changes for k in owners[i]}):
            p=faces[k]
            failures=measure(p)['hard_failures']
            if abs(p.area/original[k].area-1)>.08:
                failures.append('sample area guard')
            if failures:
                errors[k]=failures
        row.update(errors=errors,metrics=geometry_metrics(trial))
        print(method.__name__,errors,row['metrics'])
        if not errors:
            lines=trial
    for line,entity in zip(lines,[e for e in doc.modelspace() if e.dxf.layer==LAYER],strict=True):
        entity.set_points(line.coords,format='xy')
    doc.saveas(target/filename)
    (target/'A-changes.json').write_text(json.dumps(log,indent=2)+'\n',encoding='utf-8')
    report=check('A',target,internal=True)
    print(report['new'])
    (target/'A-readback.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Run with assertions enabled')
    run()

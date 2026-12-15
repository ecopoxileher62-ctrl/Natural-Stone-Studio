"""Transfer the internal shoulder to the stock-limited span without moving a node."""
from time import monotonic
import json
from math import dist

from shapely import from_wkb
from shapely.geometry import LineString, Point

from p09_curves import (DEST, context, headroom, recover, geometry_metrics, min_angle,
                        interpolated, measure)


def shoulder(line,u,h,v=0,k=0):
    a,b=line.coords[0],line.coords[-1]
    length=dist(a,b)
    def offset(x,y):
        px,py=interpolated(a,b,x/length)
        return px+(a[1]-b[1])*y/length,py+(b[0]-a[0])*y/length
    p=offset(u,h)
    q=offset(length-v,k) if v else b
    s=interpolated(p,q,-u*.5/(length-u-v))
    t=interpolated(q,p,-v*.5/(length-u-v))
    def arc(x,y,z):
        return [interpolated(interpolated(x,y,i/16),interpolated(y,z,i/16),i/16) for i in range(1,16)]
    end=[*arc(q,t,b),b] if v else []
    return LineString([a,*arc(a,s,p),p,q,*end])


def run():
    parent,pts,fixed,rim,prior,p05,amp,bg=context()
    eligible=[row for row in json.loads((DEST/'compatible.json').read_bytes())['readback']
              if not row['errors']]
    row=min(eligible,key=lambda r:(r['stats']['longest_run_mm']['10'],r['stats']['added_length_mm']))
    assert row['path']==[588,49,200,350,497]
    start=monotonic()
    old=list(map(from_wkb,row['seams']))
    anchors=list(map(Point,row['anchors']))
    original=recover(rim,old+fixed,11,anchors)
    lines=old.copy()
    # Retain the outer shoulder direction and taper the other end to zero.
    px,py=lines[1].coords[16]
    a,b=lines[1].coords[0],lines[1].coords[-1]
    length=dist(a,b)
    u=((px-a[0])*(b[0]-a[0])+(py-a[1])*(b[1]-a[1]))/length
    h=((px-a[0])*(a[1]-b[1])+(py-a[1])*(b[0]-a[0]))/length
    lines[1]=shoulder(lines[1],u,h)
    released=recover(rim,lines+fixed,11,anchors)
    u,v=[.88*headroom(released[0],q) for q in lines[0].coords]
    # Move into 05, preserving its support width. Keep the outer entry angle.
    lines[0]=shoulder(lines[0],u,.048*u,v,.136*v)
    local=recover(rim,lines+fixed,11,anchors)
    full=recover(bg,lines+fixed,132,anchors)
    errors=[(mode,i+1,m['hard_failures']) for mode,faces in [('local',local),('full',full)]
            for i,m in enumerate(map(measure,faces)) if m['hard_failures']]
    angle=min_angle(pts,row['path'],lines)
    drift=max(abs(f.area/g.area-1) for f,g in zip(local,original))
    metrics=geometry_metrics(lines)
    if (angle<45 or drift>.08 or metrics['longest_run_mm']['10']>=row['stats']['longest_run_mm']['10']
            or metrics['added_length_mm']>=geometry_metrics(prior[:9])['added_length_mm']):
        errors.append('shape guard')
    assert all(x.coords[0]==y.coords[0] and x.coords[-1]==y.coords[-1] for x,y in zip(lines,old))
    assert all(f.equals(g) for f,g in zip(local[5:],p05.values()))
    if monotonic()-start>15:
        raise TimeoutError('single shoulder transfer')
    result=dict(path=row['path'],anchors=row['anchors'],seams=[s.wkb_hex for s in lines],
                stats=metrics,min_angle=angle,max_area_drift=drift,errors=errors)
    (DEST/'shoulders.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(u,v,angle,drift,metrics,errors)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    run()

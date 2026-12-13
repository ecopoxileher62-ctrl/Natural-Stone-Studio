"""Two bounded passes on added fabrication seams of the two archived pairs."""
import json
from time import monotonic
from math import atan2, degrees, hypot

import ezdxf
from shapely import union_all
from shapely.geometry import LineString, Point

from audit_fixed_rings import OUT, SRC
from check_neighbours import GRADER, EPS, LABEL, LAYER, REFERENCE, closed, digest, measured
from dxf_output_gate import _entity_lines
from ring_edges import count


def interpolated(a,b,t):
    return tuple(x+t*(y-x) for x,y in zip(a,b))


def fillet(a,control,b,reach):
    # Quadratic tangent to the two incident legs at the trim points.
    u = interpolated(control,a,min(.94,reach/hypot(a[0]-control[0],a[1]-control[1])))
    v = interpolated(control,b,min(.94,reach/hypot(b[0]-control[0],b[1]-control[1])))
    result = [a,u]
    for i in range(1,20):
        t = i/20
        result.append(interpolated(interpolated(u,control,t),interpolated(control,v,t),t))
    return LineString([*result,v,b])


def propose(line, sides, faces, phase):
    pts = list(line.coords)
    a,b = pts[0],pts[-1]
    if len(pts)==3:
        # The existing V stays as the control polygon, never touch its two ends.
        return fillet(a,pts[1],b,78 if phase==0 else 50)
    if len(pts)!=2 or line.length<165:
        return None
    length=line.length
    nx,ny=(a[1]-b[1])/length,(b[0]-a[0])/length
    mid=line.interpolate(.5,normalized=True)
    left, = [k for k in sides if faces[k].contains(Point(mid.x+nx,mid.y+ny))]
    right, = [k for k in sides if k!=left]
    l,r=faces[left],faces[right]
    # Put the convex run on the side with edge capacity. Equal counts favour
    # expanding the smaller piece. A positive offset expands the right side.
    sign=1 if (count(r),r.area)<(count(l),l.area) else -1
    if phase==0:
        if min(count(l),count(r))>=8:
            return None
        fraction=.27+.44*l.area/(l.area+r.area)
        x,y=interpolated(a,b,fraction)
        offset=sign*min(34.,length*.075)
        return fillet(a,(x+offset*nx,y+offset*ny),b,min(63,length*.21))
    # Ease the two ends into a local straight. Shorter transitions at short spans.
    reach=min(112,length*.37)
    shift=min(17,length*.043)*sign
    control1=(a[0]+nx*shift,a[1]+ny*shift)
    control2=(b[0]+nx*shift,b[1]+ny*shift)
    # Both quadratic joins have the same tangent as the middle.
    def ramp(p,q,v):
        return [interpolated(interpolated(p,q,i/14),interpolated(q,v,i/14),i/14)
                for i in range(1,14)]
    u=interpolated(control1,control2,reach/length)
    v=interpolated(control1,control2,1-reach/length)
    q=interpolated(control1,control2,reach/(2*length))
    s=interpolated(control1,control2,1-reach/(2*length))
    return LineString([a,*ramp(a,q,u),u,v,*ramp(v,s,b),b])


def read(doc):
    entities=list(doc.modelspace())
    assert doc.units==4 and all(e.dxf.layer in (LABEL,REFERENCE,LAYER) for e in entities)
    paths=[[LineString(_entity_lines(e)) for e in entities if e.dxf.layer==layer]
           for layer in (REFERENCE,LAYER)]
    labels=[(e.dxf.text,Point(e.dxf.align_point.x,e.dxf.align_point.y))
            for e in entities if e.dxf.layer==LABEL]
    assert len(dict(labels))==len(labels)
    return paths[0], paths[1], dict(labels)


def partition(rim,lines,labels):
    graph=union_all([*rim,*lines])
    if abs(graph.length-sum(p.length for p in rim+lines))>=EPS:
        raise ValueError('duplicate paths')
    parts=closed(graph,len(labels))
    named={}
    for key,p in labels.items():
        face,=[f for f in parts if f.contains(p)]
        if face.boundary.distance(p)<50:
            raise ValueError('label clearance')
        named[key]=face
    if len(set(named.values()))!=len(labels):
        raise ValueError('label mismatch')
    return named


def measure(p):
    row=measured(p,GRADER)
    row['circular_edges']=count(p)
    if not 5<=row['circular_edges']<=8:
        row['hard_failures'].append('CIRCULAR_EDGES')
    return row


def neighbours(lines,faces):
    result=[]
    for line in lines:
        keys=[k for k,p in faces.items() if p.boundary.intersection(line).length>=line.length-1e-7]
        if len(keys)!=2:
            raise ValueError('each added seam must have two owners')
        result.append(sorted(keys))
    return result


def plan(style,doc):
    rim,lines,labels=read(doc)
    base=partition(rim,lines,labels)
    owners=neighbours(lines,base)
    faces=base
    start=monotonic()
    log=[]
    changed=set()
    for phase in range(2):
        for i in sorted(range(len(lines)),key=lambda j:-lines[j].length):
            if monotonic()-start>30:
                raise TimeoutError(style)
            if i in changed:
                continue
            line=propose(lines[i],owners[i],faces,phase)
            if line is None:
                continue
            trial=lines.copy()
            trial[i]=line
            row=dict(index=i,phase=phase,owners=owners[i],candidate=line.wkb_hex)
            log.append(row)
            try:
                tested=partition(rim,trial,labels)
            except (AssertionError,ValueError) as exc:
                row['rejected']=str(exc) or 'topology'
                continue
            stats={k:measure(tested[k]) for k in owners[i]}
            row['failures']={k:m['hard_failures'] for k,m in stats.items() if m['hard_failures']}
            if row['failures']:
                continue
            if any(not tested[k].equals(faces[k]) for k in faces if k not in owners[i]):
                row['rejected']='third party change'
                continue
            if any(abs(tested[k].area/base[k].area-1)>.08 for k in owners[i]):
                row['rejected']='layout area drift above 8% sample guard'
                continue
            changed.add(i)
            lines,faces=trial,tested
            row['accepted']=True
    assert neighbours(lines,faces)==owners
    for i,e in enumerate(e for e in doc.modelspace() if e.dxf.layer==LAYER):
        if i in changed:
            e.set_points(lines[i].coords,format='xy')
    return log, sorted(changed)

def turn(a,b,c):
    x,y=b[0]-a[0],b[1]-a[1]
    u,v=c[0]-b[0],c[1]-b[1]
    return abs(degrees(atan2(x*v-y*u,x*u+y*v)))


def geometry_metrics(lines):
    # Include straight continuations through T nodes. Limit cumulative turn,
    # rather than testing every tessellation vertex independently.
    edges={}
    peak=0.
    for path in lines:
        pts=list(path.coords)
        for a,b in zip(pts,pts[1:]):
            edges.setdefault(a,[]).append(b)
            edges.setdefault(b,[]).append(a)
        for a,b,c in zip(pts,pts[1:],pts[2:]):
            peak=max(peak,turn(a,b,c))
    def run(a,b,remaining):
        values=[0.]
        for c in edges[b]:
            angle=turn(a,b,c)
            if angle<=remaining:
                values.append(run(b,c,remaining-angle))
        return hypot(a[0]-b[0],a[1]-b[1])+max(values)
    return dict(added_length_mm=sum(l.length for l in lines),
                max_internal_turn_deg=peak,
                longest_run_mm={str(t):max(run(a,b,t) for a in edges for b in edges[a]) for t in (1,5,10)})


def check(style,folder,internal=False):
    before=SRC/f'{style}-pair-check.dxf'
    after=folder/f'{style}-pair-check.dxf'
    ref,old,labels=read(ezdxf.readfile(before))
    rim,lines,current=read(ezdxf.readfile(after))
    assert labels==current and [l.wkb for l in ref]==[l.wkb for l in rim]
    rim_net=union_all(ref)
    for a,b in zip(old,lines,strict=True):
        for end in (0,-1):
            if not internal or Point(a.coords[end]).distance(rim_net)<EPS:
                assert a.coords[end]==b.coords[end]
        assert a.intersection(rim_net).equals(b.intersection(rim_net))
    original=partition(ref,old,labels)
    changed=partition(rim,lines,current)
    sides=neighbours(old,original)
    assert sides==neighbours(lines,changed)
    footprint=union_all(list(changed.values()))
    assert footprint.symmetric_difference(union_all(list(original.values()))).area<EPS
    assert abs(sum(p.area for p in changed.values())-footprint.area)<EPS
    assert len(closed(union_all(rim),2))==2
    parts={k:dict(**measure(p),wkb=p.wkb_hex,area_delta=p.area/original[k].area-1)
           for k,p in changed.items()}
    assert all(not row['hard_failures'] and abs(row['area_delta'])<=.08 for row in parts.values()), [
        (k,row['hard_failures']) for k,row in parts.items() if row['hard_failures']]
    for parent in set(k.split('-')[0] for k in changed):
        def parent_area(table):
            return union_all([p for name,p in table.items() if name.startswith(parent+'-')])
        assert parent_area(original).symmetric_difference(parent_area(changed)).area<EPS
    def contacts(table):
        return sorted((i,j) for i,p in table.items() for j,q in table.items()
                      if i<j and p.boundary.intersection(q.boundary).length>EPS)
    assert contacts(original)==contacts(changed)
    return dict(style=style,source=digest(before),candidate=digest(after),owners=sides,
                labels=len(labels),old=geometry_metrics(old),new=geometry_metrics(lines),
                parts=parts,approval=False)


def main():
    target=OUT/'paired'
    target.mkdir(parents=True,exist_ok=False)
    for style in 'AB':
        doc=ezdxf.readfile(SRC/f'{style}-pair-check.dxf')
        log,indices=plan(style,doc)
        doc.saveas(target/f'{style}-pair-check.dxf')
        (target/f'{style}-changes.json').write_text(json.dumps(dict(log=log,changed=indices),indent=2)+'\n',
                                                  encoding='utf-8')
        print(style,indices,[(r['index'],r.get('rejected') or r.get('failures')) for r in log
                             if not r.get('accepted')])
        report=check(style,target)
        print(report['old'],report['new'])
        (target/f'{style}-readback.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Run with assertions enabled')
    main()

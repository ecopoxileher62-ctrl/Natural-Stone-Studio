"""Form paired curves on independent P09 partitions, lock every P05 cut."""
import json
from math import dist, hypot, degrees, atan2
from time import monotonic

import ezdxf
from shapely import from_wkb, union_all
from shapely.geometry import LineString, Point
from shapely.ops import substring

from check_neighbours import (SOURCE, DOMAIN, EPS, GRID, closed, load_cases,
                              _entity_lines)
from curve_machining import SRC, geometry_metrics, measure, read, partition, interpolated
from p09_sectors import BASE, DEST, sample, sectors, ring_groups
from ring_edges import WINDOW


def lines_of(row):
    return [from_wkb(s) for s in row['lines']]


def incoming(a,b,c):
    x,y=a[0]-b[0],a[1]-b[1]
    u,v=c[0]-b[0],c[1]-b[1]
    return abs(degrees(atan2(x*v-y*u,x*u+y*v)))


def min_angle(pts,path,lines):
    smallest=180
    for i,j in enumerate(path):
        a=pts[j]
        b=lines[i].coords[1]
        for q in (pts[j-1],pts[(j+1)%len(pts)]):
            smallest=min(smallest,incoming(q,a,b))
    arms={}
    for line in lines:
        for i,j in [(0,1),(-1,-2)]:
            arms.setdefault(line.coords[i],[]).append(line.coords[j])
    for center,ends in arms.items():
        if len(ends)>1:
            assert len(ends)==3
            for x,y in zip(ends,ends[1:]+ends[:1]):
                smallest=min(smallest,incoming(x,center,y))
    return smallest


def arrangement_pool(pts,background):
    original_nodes=[s.coords[i] for s in background for i in (0,-1)]
    clearance={j:min(dist(pts[j],v) for v in original_nodes) for j in range(len(pts))}
    candidates=json.loads((DEST/'search.json').read_bytes())['candidates']
    ranking=[]
    for row in candidates:
        if row['errors']:
            continue
        if min(clearance[j] for j in row['path'])<45:
            continue
        angle=min_angle(pts,row['path'],lines_of(row))
        m=row['stats']
        if angle<45 or m['longest_run_mm']['10']>=740:
            continue
        ranking.append((m['added_length_mm'], -angle, row['path'], row))
    picked=[]
    for *_,row in sorted(ranking):
        # Do not revisit a previous pair of internal branch junctions.
        if any(dist(old['nodes'][1],row['nodes'][1])<12 for old in picked):
            continue
        picked.append(row)
        if len(picked)==5:
            break
    return picked


def headroom(p,q):
    for group in ring_groups(p):
        if any(dist(point,q)<1e-7 for _,_,point in group):
            return max(0,WINDOW-(group[-1][0]-group[0][0]))
    return 0


def fit_branch(line,left,right,amplitude):
    a,b=line.coords
    length=line.length
    nx,ny=(a[1]-b[1])/length,(b[0]-a[0])/length
    def transition(q):
        capacities=[(headroom(p,q),-p.area,sign) for p,sign in [(left,-1),(right,1)]]
        room,_,sign=max(capacities)
        reach=min(room*.84,length*.28)
        if reach<35:
            return 0.,0.
        return reach,sign*min(amplitude,.145*reach)
    u,h=transition(a)
    v,k=transition(b)
    if not u or not v:
        return line
    def offset(fraction,height):
        x,y=interpolated(a,b,fraction)
        return x+height*nx,y+height*ny
    p=offset(u/length,h)
    q=offset(1-v/length,k)
    # Tangent-continuous shoulders with a real straight span between.
    s=interpolated(p,q,-.5*u/(length-u-v))
    t=interpolated(q,p,-.5*v/(length-u-v))
    def quad(x,y,z):
        return [interpolated(interpolated(x,y,f),interpolated(y,z,f),f)
                for f in [i/16 for i in range(1,16)]]
    return LineString([a,*quad(a,s,p),p,q,*quad(q,t,b),b])


def profile(samples):
    # Chord departures on five overlapping portions of the actual P05/P09 interface.
    result=[]
    for i in range(5):
        span=substring(samples,i*.15,i*.15+.4,normalized=True)
        chord=LineString([span.coords[0],span.coords[-1]])
        result.append(max(chord.distance(Point(q)) for q in span.coords))
    return result


def context():
    parent,pts,fixed,forbidden=sample()
    rim,prior,labels=read(ezdxf.readfile(BASE/'A-pair-check.dxf'))
    base=partition(rim,prior,labels)
    p05={k:v for k,v in base.items() if k.startswith('P05')}
    from shapely.ops import linemerge
    common=linemerge(parent.boundary.intersection(union_all(list(p05.values())).boundary))
    assert common.geom_type=='LineString' and abs(common.length-1020.326)<.01
    original=ezdxf.readfile(SOURCE/'A-numbered-diagnostic.dxf')
    seams=[LineString(_entity_lines(e)) for e in original.modelspace().query('LWPOLYLINE[layer=="OF-填充"]')]
    _,legacy,hashes=load_cases('A',SRC)
    background=[DOMAIN.boundary,*seams,*legacy['M26'][0]]
    return parent,pts,fixed,rim,prior,p05,profile(common),background


def recover(background,paths,expected,anchors):
    graph=union_all(background+paths,grid_size=GRID) if expected>20 else union_all(background+paths)
    faces=closed(graph,expected)
    if abs(graph.length-sum(p.length for p in background+paths))>=EPS:
        raise ValueError('duplicate segments')
    result=[]
    for pt in anchors:
        f,=[p for p in faces if p.contains(pt)]
        result.append(f)
    if len(set(result))!=len(result):
        raise ValueError('duplicate assignment')
    return result


def run():
    parent,pts,fixed,rim,prior,p05,amplitudes,background=context()
    cases=arrangement_pool(pts,background)
    assert cases
    start=monotonic()
    results=[]
    for row in cases:
        if monotonic()-start>=60:
            break
        path=row['path']
        faces=sectors(pts,path,row['nodes'])
        base=lines_of(row)
        curves=base.copy()
        rejected=[]
        for i in sorted(range(5),key=lambda j:-base[j].length):
            alt=fit_branch(base[i],faces[i-1],faces[i],amplitudes[i])
            if alt.equals(base[i]):
                continue
            trial=curves.copy()
            trial[i]=alt
            trial_faces=recover(rim,trial+fixed,11,[p.representative_point() for p in faces])
            checks=[measure(trial_faces[j]) for j in (i-1,i)]
            fail=[m['hard_failures'] for m in checks if m['hard_failures']]
            if fail or min_angle(pts,path,trial)<40:
                rejected.append(dict(branch=i,errors=fail or ['angle'],wkb=alt.wkb_hex))
            else:
                curves=trial
        anchors=[p.representative_point() for p in faces+list(p05.values())]
        local=recover(rim,curves+fixed,11,anchors)
        full=recover(background,curves+fixed,132,anchors)
        stats=geometry_metrics(curves)
        local_metrics=[measure(p) for p in local]
        full_metrics=[measure(p) for p in full]
        errors=[(label,i+1,m['hard_failures']) for label,table in [('pair',local_metrics),('overlay',full_metrics)]
                for i,m in enumerate(table) if m['hard_failures']]
        assert all(face.equals(old) for face,old in zip(local[5:],p05.values(),strict=True))
        assert all(a.symmetric_difference(b).area<EPS for a,b in zip(local,full,strict=True))
        assert parent.symmetric_difference(union_all(local[:5])).area<EPS
        report=dict(path=path,seams=[s.wkb_hex for s in curves],stats=stats,
                    min_junction_deg=min_angle(pts,path,curves),
                    accepted=[i for i in range(5) if not curves[i].equals(base[i])],
                    rejected=rejected,local=local_metrics,full=full_metrics,errors=errors,
                    anchors=[list(p.coords[0]) for p in anchors])
        print(path,report['accepted'],errors,stats['longest_run_mm'],stats['added_length_mm'],report['min_junction_deg'])
        results.append(report)
    (DEST/'curves.json').write_text(json.dumps(dict(reference_offsets=amplitudes,cases=results),
                    indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    run()

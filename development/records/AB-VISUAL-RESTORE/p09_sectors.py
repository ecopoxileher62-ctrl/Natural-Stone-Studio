"""Fixed P09 only. Build five-piece alternatives from convex events on the frozen rim."""
from collections import Counter
from math import dist, hypot
import json
from time import monotonic

import ezdxf
from shapely import union_all
from shapely.geometry import Polygon, LineString, Point
from shapely.geometry.polygon import orient
from curve_machining import OUT, GRADER, LAYER, SRC, geometry_metrics, measure, partition, read
from ring_edges import ring_groups, count, corners, geometry
from check_neighbours import ROOT

BASE=OUT/'verified'
DEST=ROOT/'p09-repartition'


def sample():
    rim,lines,labels=read(ezdxf.readfile(BASE/'A-pair-check.dxf'))
    pieces=partition(rim,lines,labels)
    parent=orient(union_all([p for k,p in pieces.items() if k.startswith('P09')]),1)
    vertices=list(parent.exterior.coords)[:-1]
    # Index the new plan by a physical point, independently of DXF traversal.
    start=min(range(len(vertices)),key=lambda i:vertices[i])
    pts=vertices[start:]+vertices[:start]
    fixed=[s for s in lines if not parent.contains(s.interpolate(.5,normalized=True))]
    assert len(fixed)==7 and count(parent)==29
    forbidden=[c for line in fixed+rim for c in (line.coords[0],line.coords[-1])]
    return parent,pts,fixed,forbidden


def sites(parent,pts,forbidden):
    # Only the possible seam endpoints are sampled. Face arcs contain all points.
    keys=sorted(pts.index(q) for q in corners(parent))
    n=len(pts)
    indices=set()
    for a,b in zip(keys,keys[1:]+[keys[0]+n]):
        for i in (a,round((2*a+b)/3),round((a+2*b)/3)):
            j=i%n
            if min(dist(pts[j],q) for q in forbidden)>55:
                indices.add(j)
    return sorted(indices)


def arc(pts,i,j):
    return pts[i:j+1] if i<j else pts[i:]+pts[:j+1]


def rim_costs(pts,indices):
    # Mandatory convex turns at the ends. Leave all internal junctions
    # out of the rim budget. A break at each end prevents a circular join.
    n=len(pts)
    turns,_=geometry._vertex_turns(pts)
    lengths=[dist(pts[i],pts[(i+1)%n]) for i in range(n)]
    costs={}
    for i in indices:
        events=[(0,90,pts[i])]
        s=0
        for d in range(1,n):
            j=(i+d)%n
            s+=lengths[j-1]
            if s>1260:
                break
            if j in indices and s>=400:
                groups=geometry._cluster_convex_turns(events+[(s,90,pts[j])],s+1000,140)
                cost=sum(sum(t for _,t,_ in g)+1e-12>=.15 for g in groups)
                if cost<=7:
                    costs[i,j]=(cost,s)
            events.append((s,turns[j][1],pts[j]))
    return costs


def cycles(costs,n):
    nxt={}
    for i,j in costs:
        nxt.setdefault(i,[]).append(j)
    def extend(path):
        i=path[-1]
        if len(path)==5:
            if (i,path[0]) in costs:
                yield path
            return
        for j in nxt.get(i,[]):
            if j>i:
                yield from extend(path+[j])
    for i in sorted(nxt):
        yield from extend([i])


from curve_machining import interpolated
from check_neighbours import closed, EPS

def arrangements(pts,costs):
    best=[]
    for seq in cycles(costs,len(pts)):
        for i in range(5):
            path=seq[i:]+seq[:i]
            edges=[costs[i,j] for i,j in zip(path,path[1:]+path[:1])]
            if edges[4][0]>6:
                continue
            lengths=[v for c,v in edges]
            # Allocate the two interior convex turns to the arc with <=6 groups.
            penalty=sum((v-780)**2 for v in lengths)
            best.append((penalty,path))
    return [path for _,path in sorted(best)]


def initial_skeleton(parent,pts,path):
    a,b,c,d,e=[pts[i] for i in path]
    center=tuple(parent.centroid.coords[0])
    y=interpolated(center,interpolated(a,e,.5),.13)
    # Approach each side branch from the centre and stagger the two breaks.
    x=interpolated(interpolated(y,b,.46),c,.060)
    z=interpolated(interpolated(y,d,.42),c,.063)
    return x,y,z


def edges(pts,path,nodes):
    a,b,c,d,e=[pts[i] for i in path]
    x,y,z=nodes
    return [LineString(pair) for pair in [(a,x),(b,x),(c,y),(d,z),(e,z),(x,y),(y,z)]]


def sectors(pts,path,nodes):
    x,y,z=nodes
    return [Polygon(arc(pts,i,j)+inner) for i,j,inner in zip(path,path[1:]+path[:1],
                    [[x],[y,x],[z,y],[z],[x,y,z]])]


def skeleton(parent,pts,path):
    a,b,c,d,e=[pts[i] for i in path]
    center=tuple(parent.centroid.coords[0])
    # Move the centre towards the middle of the two side rays, restoring
    # width to the end pieces and reducing the span of the upper sectors.
    y=interpolated(center,interpolated(b,d,.5),.14)
    def junction(q):
        dx,dy=q[0]-y[0],q[1]-y[1]
        length=hypot(dx,dy)
        nx,ny=-dy/length,dx/length
        side=1 if (c[0]-y[0])*nx+(c[1]-y[1])*ny>0 else -1
        # A separate branch and a stagger perpendicular to the side ray.
        reach=max(154,.275*length)
        offset=side*.16*reach
        return y[0]+reach*dx/length+offset*nx,y[1]+reach*dy/length+offset*ny
    return junction(b),y,junction(d)


def dims(f):
    rect=list(f.minimum_rotated_rectangle.exterior.coords)
    length=max(dist(u,v) for u,v in zip(rect,rect[1:]))
    return (f.area/length,length**2/f.area)


def search():
    parent,pts,fixed,forbidden=sample()
    idx=sites(parent,pts,forbidden)
    costs=rim_costs(pts,idx)
    paths=arrangements(pts,costs)
    t=monotonic()
    examined=full=0
    log=Counter()
    good=[]
    near=[]
    for path in paths:
        if full>=88 or examined>=5900 or monotonic()-t>=55:
            break
        nodes=skeleton(parent,pts,path)
        if any(dist(j,k)<145 for j,k in zip(nodes,nodes[1:])):
            continue
        faces=sectors(pts,path,nodes)
        examined+=5
        if not all(f.is_valid for f in faces):
            log['invalid']+=1
            continue
        sizes=list(map(dims,faces))
        violation=max(max(200/w,r/2.6) for w,r in sizes)
        if violation>1:
            log['width_or_ratio']+=1
            near.append((violation,path,sizes))
            continue
        full+=1
        lines=edges(pts,path,nodes)
        m=geometry_metrics(lines)
        measurements=[measure(f) for f in faces]
        failures=[(i,v['hard_failures']) for i,v in enumerate(measurements) if v['hard_failures']]
        info=dict(path=path,nodes=nodes,stats=m,errors=failures,
                  measures=measurements,lines=[s.wkb_hex for s in lines])
        if failures:
            log.update(reason for i,reasons in failures for reason in reasons)
        else:
            log['qualified']+=1
        good.append(info)
    result=dict(indices=len(idx),arcs=len(costs),arrangements=len(paths),local_faces=examined,
                full=full,stops=dict(log),closest_dimensions=sorted(near)[:4],candidates=good)
    DEST.mkdir(exist_ok=False)
    (DEST/'search.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(examined,full,log)
    for row in sorted(good,key=lambda q:(len(q['errors']),q['stats']['added_length_mm']))[:8]:
        print(row['path'],row['errors'],row['stats'])
    print(sorted(near)[:1])


if __name__=='__main__':
    search()

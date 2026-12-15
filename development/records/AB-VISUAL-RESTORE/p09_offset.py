"""Fixed P09. Route an asymmetric broken spine through three staggered junctions."""
from p09_sectors import (sample,sites,rim_costs,arrangements,edges,sectors,interpolated,
                         ROOT,dims,measure,geometry_metrics)
from p09_curves import min_angle,context,recover
from p09_stock_loss import evaluate,FIXTURE
from ring_edges import count
from shapely import minimum_clearance,minimum_bounding_radius
from shapely.geometry import LineString,Point
from math import dist
from collections import Counter
from time import monotonic
import json

OUT=ROOT/'p09-offset'


def layouts(pts,path,center):
    a,b,c,d,e=[pts[i] for i in path]
    mid=interpolated(center,interpolated(b,d,.5),.20)
    for handed in [1,-1]:
        u,v=(b,d) if handed==1 else (d,b)
        # One broad shoulder, a shorter return and a recessed centre.
        for reach,depth in [(.46,.16),(.37,.12),(.42,-.12),(.33,-.15)]:
            x=interpolated(mid,u,reach)
            z=interpolated(mid,v,.29)
            y=interpolated(interpolated(mid,c,depth),u,.08)
            yield (x,y,z) if handed==1 else (z,y,x)


def run():
    start=monotonic()
    p,pts,_,forbidden=sample()
    *_,bg=context()
    protected=[q for s in bg for q in (s.coords[0],s.coords[-1])]
    ids=[i for i in sites(p,pts,forbidden) if min(dist(pts[i],q) for q in protected)>45]
    paths=arrangements(pts,rim_costs(pts,ids))
    hits=[]
    log=Counter()
    for path in paths:
        if monotonic()-start>59 or log['n']+8>6000:
            break
        for nodes in layouts(pts,path,p.centroid.coords[0]):
            log['n']+=1
            x,y,z=nodes
            bend=LineString([x,z]).distance(Point(y))
            if bend<55 or min(dist(x,y),dist(y,z))<118:
                continue
            ls=edges(pts,path,nodes)
            angle=min_angle(pts,path,ls)
            if angle<40:
                continue
            faces=sectors(pts,path,nodes)
            areas=[f.area/1e6 for f in faces]
            ratio=max(areas)/min(areas)
            if ratio<1.57 or not all(f.is_valid for f in faces):
                continue
            if any(w<200 or r>2.6 for w,r in map(dims,faces)):
                log['dims']+=1
                continue
            counts=list(map(count,faces))
            excess=sum(max(n-8,5-n,0) for n in counts)
            log['extra'+str(excess)]+=1
            if excess>1:
                continue
            fits=[evaluate(f,*FIXTURE) for f in faces]
            deficit=max(0,-min(f['slack_mm'] for f in fits))
            score=1000*excess+5*deficit+max(s.length for s in ls)-min(2.6,ratio)*56-angle-bend*.24
            hits.append(dict(score=score,path=path,nodes=nodes,areas=areas,counts=counts,
                             deficit=deficit,bend=bend,angle=angle))
    hits.sort(key=lambda r:r['score'])
    OUT.mkdir(exist_ok=False)
    (OUT/'spine.json').write_text(json.dumps(dict(log=log,rows=hits),indent=2)+'\n')
    print(log,len(hits))
    for h in hits[:4]:
        print(h['path'],h['counts'],round(h['deficit'],2),[round(a,3) for a in h['areas']])

if __name__=='__main__':
    run()

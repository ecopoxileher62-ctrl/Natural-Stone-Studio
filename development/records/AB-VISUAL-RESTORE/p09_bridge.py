"""P09. Two independent seams anchored to the same frozen rim."""
from p09_sectors import arc,Polygon,ROOT,sample,dims,measure,geometry_metrics,sites
from p09_curves import context,min_angle,recover,interpolated
from p09_stock_loss import FIXTURE,evaluate
from ring_edges import count
from shapely.geometry import LineString,Point
from math import dist
from collections import Counter
from time import monotonic
import json

OUT=ROOT/'p09-bridge'


def make(v,path,hubs):
    a,b,c,d,e,f=path
    x,y=hubs
    faces=[Polygon(arc(v,i,j)+[q]) for i,j,q in [(a,b,x),(b,c,x),(d,e,y),(e,f,y)]]
    faces.append(Polygon(arc(v,c,d)+[y]+arc(v,f,a)+[x]))
    return faces,[LineString([v[i],q]) for i,q in zip(path,[x]*3+[y]*3)]


def run():
    t=monotonic()
    p,v,_,avoid=sample()
    *_,bg=context()
    pts=[q for s in bg for q in (s.coords[0],s.coords[-1])]
    ids=[i for i in sites(p,v,avoid) if min(dist(v[i],q) for q in pts)>55]
    old=Polygon(arc(v,301,347)+arc(v,611,24))
    log=Counter()
    pool=[]
    # Put two compact stones along the short side and two on the far side.
    # Each end of the bridge has to contain an actual outer arc.
    def nearest(i):
        return min(ids,key=lambda j:min(abs(j-i%len(v)),len(v)-abs(j-i%len(v))))
    paths=set()
    for i in ids:
        for spans in [(100,125,69,163,154),(125,102,70,148,151),(117,137,65,156,133),
                      (110,108,88,166,145),(115,126,82,133,133),(121,141,56,147,147)]:
            path=[i]
            for length in spans:
                path.append(nearest(path[-1]+length))
            if len(set(path))==6 and sum((b-a)%len(v) for a,b in zip(path,path[1:]+path[:1]))==len(v):
                paths.add(tuple(path))
    for path in sorted(paths):
        if monotonic()-t>=52:break
        a,b,c,d,e,f=path
        ends=Polygon(arc(v,c,d)+arc(v,f,a))
        if not ends.is_valid or not evaluate(ends,*FIXTURE)['continuous_fit']:
            log['outside']+=1
            continue
        for k,l in [(.33,.65),(.52,.30),(.44,.58)]:
            x=interpolated(v[a],v[c],k)
            y=interpolated(v[d],v[f],l)
            for depth in [.0,.09,.18]:
                nodes=[interpolated(x,v[b],depth),interpolated(y,v[e],depth)]
                faces,ls=make(v,path,nodes)
                log['tested']+=1
                if min_angle(v,path,ls)<40 or not all(f.is_valid for f in faces):continue
                log['angles']+=1
                dim=[dims(f) for f in faces]
                if any(w<200 or r>2.6 for w,r in dim):continue
                log['dims']+=1
                cnt=[count(f) for f in faces]
                penalty=sum(max(0,n-8,5-n) for n in cnt)
                score=penalty*100+max(s.length for s in ls)/10
                pool.append(dict(score=score,path=path,nodes=nodes,counts=cnt))
    OUT.mkdir(exist_ok=False)
    data=dict(previous_rim=evaluate(old,*FIXTURE),log=log,shortlist=sorted(pool,key=lambda q:q['score'])[:12])
    (OUT/'bridge.json').write_text(json.dumps(data,indent=2)+'\n')
    print(log,data['shortlist'][:1])

if __name__=='__main__':
    run()

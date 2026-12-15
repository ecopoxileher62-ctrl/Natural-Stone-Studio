"""Second construction. Reserve edge budget at real whole-network breaks."""
from p09_offset import *
from p09_compatible import outer_arcs,layouts as compatible
from p09_inlay import build
from shapely import from_wkb


def run_stagger():
    start=monotonic()
    p,pts,_,avoid=sample()
    _,_,fixed,rim,_,p05,_,bg=context()
    costs,_,_=outer_arcs(p,pts,avoid,bg)
    paths=list(compatible(costs,len(pts)))
    # Allocate short and long arcs in alternation rather than equal shares.
    def error(path):
        lengths=[costs[a,b][1] for a,b in zip(path,path[1:]+path[:1])]
        return sum((a-b)**2 for a,b in zip(lengths,[690,810,990,550,800]))
    log=Counter()
    pool=[]
    for path in sorted(paths,key=error)[:750]:
        if monotonic()-start>39:break
        for nodes in layouts(pts,path,p.centroid.coords[0]):
            log['n']+=1
            x,y,z=nodes
            bend=LineString([x,z]).distance(Point(y))
            if bend<55 or min(dist(x,y),dist(y,z))<125:continue
            lines=edges(pts,path,nodes)
            angle=min_angle(pts,path,lines)
            if angle<48:continue
            faces=sectors(pts,path,nodes)
            areas=[f.area/1e6 for f in faces]
            ratio=max(areas)/min(areas)
            if ratio<1.75 or not all(f.is_valid for f in faces):continue
            if any(w<200 or r>2.6 for w,r in map(dims,faces)):continue
            log['size']+=1
            spread=max(s.length for s in lines)
            priority=spread-48*min(2.8,ratio)-angle-bend*.35
            pool.append(dict(score=priority,path=path,nodes=nodes,bend=bend,areas=areas))
    records=[]
    seen=set()
    for row in sorted(pool,key=lambda t:t['score']):
        if len(records)>=3 or monotonic()-start>55:break
        path=row['path']
        key=(path[0]//40,path[2]//40)
        if key in seen:continue
        faces=sectors(pts,path,row['nodes'])
        if not all(5<=count(f)<=8 for f in faces):continue
        if not all(evaluate(f,*FIXTURE)['continuous_fit'] for f in faces):continue
        seen.add(key)
        r=build(row,pts,rim,fixed,p05)
        fs=recover(bg,[from_wkb(s) for s in r['seams']]+fixed,132,[Point(a) for a in r['anchors'][:5]])
        r['whole']=[measure(f) for f in fs]
        for i,m in enumerate(r['whole']):
            if m['hard_failures']:r['errors'].append(('whole',i,m['hard_failures']))
        records.append(r)
        print(path,r['errors'],r['skipped'],r['metrics'],[round(f.area/1e6,3) for f in fs])
    print(log)
    (OUT/'stagger.json').write_text(json.dumps(dict(log=log,records=records),indent=2)+'\n')

if __name__=='__main__':
    run_stagger()

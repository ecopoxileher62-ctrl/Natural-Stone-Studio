"""Project the broad face into a net stock strip pinned at the outer rim."""
from p09_stagger import *
from p09_sectors import arc
from math import cos,sin,radians

def project():
    start=monotonic()
    p,pts,_,avoid=sample()
    _,_,fixed,rim,_,p05,_,bg=context()
    costs,_,_=outer_arcs(p,pts,avoid,bg)
    orig=json.loads((OUT/'inlay.json').read_bytes())[0]['path']
    path=min(compatible(costs,len(pts)),key=lambda ps:sum(dist(pts[i],pts[k]) for i,k in zip(orig,ps)))
    a,b,c,d,e=path
    outer=arc(pts,e,a)
    def normal(angle):
        return -sin(angle),cos(angle)
    def dot(q,n):
        return q[0]*n[0]+q[1]*n[1]
    lo,hi=radians(36),radians(74)
    for _ in range(40):
        mid=(lo+hi)/2
        n=normal(mid)
        if max(dot(q,n) for q in outer)-dot(pts[e],n)>560:lo=mid
        else:hi=mid
    n=normal(hi)
    limit=dot(pts[e],n)+560
    records=[]
    for x,y,z in list(layouts(pts,path,p.centroid.coords[0]))[-3:]:
        if monotonic()-start>29:break
        delta=max(0,dot(x,n)-limit)
        nodes=[tuple(u-delta*v for u,v in zip(x,n)),y,z]
        row=dict(path=path,nodes=nodes,shift=delta)
        r=build(row,pts,rim,fixed,p05)
        fs=recover(bg,[from_wkb(s) for s in r['seams']]+fixed,132,[Point(a) for a in r['anchors'][:5]])
        r['whole']=[measure(f) for f in fs]
        for i,m in enumerate(r['whole']):
            if m['hard_failures']:r['errors'].append(('whole',i,m['hard_failures']))
            if not evaluate(fs[i],*FIXTURE)['continuous_fit']:r['errors'].append(('stock',i))
        records.append(r)
        print(round(delta),r['errors'],round(r['final_angle']),r['skipped'],round(r['metrics']['longest_run_mm']['5']),[round(f.area/1e6,3) for f in fs])
    (OUT/'projection.json').write_text(json.dumps(records,indent=2)+'\n')

if __name__=='__main__':
    project()

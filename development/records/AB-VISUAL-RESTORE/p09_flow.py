"""Fixed A. One through stone, three staggered T joins, no common radial centre."""
from p09_bridge import (OUT,context,monotonic,json,dist,interpolated,Point,evaluate,
                        FIXTURE,measure,count,dims,geometry_metrics,min_angle,recover)
from p09_sectors import sectors,edges,sample
from p09_compatible import outer_arcs,layouts
from p09_inlay import pieces
from p09_curves import headroom,incoming
from p09_shoulders import shoulder
from shapely.geometry import LineString
from shapely import from_wkb
from itertools import product


def backbone(v,path):
    a,b,c,d,e=[v[i] for i in path]
    # Follow B from the rim, turn inwards at X, return at Y. Separate
    # the three joins in proportion to the height between B and D.
    h=d[1]-b[1]
    x=(b[0]+.066*h,b[1]+.33*h)
    y=(b[0]+.084*h,b[1]+.515*h)
    z=(b[0]+.183*h,b[1]+.692*h)
    return x,y,z


def continuity(ls):
    # Deviation from tangent continuation at the three separated branches.
    x,y,z=(ls[i].coords[-1] for i in (0,2,3))
    return [180-incoming(a,b,c) for a,b,c in [
        (ls[1].coords[-2],x,ls[5].coords[1]),
        (ls[5].coords[-2],y,ls[6].coords[1]),
        (ls[6].coords[-2],z,ls[3].coords[-2])]]


def form(row,pts,rim,fixed,p05,bg):
    path=row['path']
    lines=edges(pts,path,row['nodes'])
    faces=pieces(pts,path,lines)
    anchors=[p.representative_point() for p in faces+list(p05.values())]
    for i in [5,6,1,3,2,4,0]:
        s=lines[i]
        a,b=s.coords
        j,k=[t for t,p in enumerate(faces) if p.boundary.covers(s)]
        ring=list(faces[j].exterior.coords)[:-1]
        right=k if ring[(ring.index(a)+1)%len(ring)]==b else j
        left=j+k-right
        proposals=[]
        for m,n in product([-1,1],repeat=2):
            u=min(.94*headroom(faces[right if m>0 else left],a),s.length*.41)
            v=min(.94*headroom(faces[right if n>0 else left],b),s.length*.41)
            if u<28:u=0
            if v<28:v=0
            if u+v==0:continue
            # Opposed slopes give a shallow S, with a tangent straight between.
            r=.174 if i not in (5,6) else .117
            l=shoulder(s,u,m*u*r,v,n*v*r) if u else LineString(list(
                shoulder(LineString([b,a]),v,-n*v*r).coords)[::-1])
            trial=lines.copy()
            trial[i]=l
            angle=min_angle(pts,path,trial)
            if angle<44:continue
            fg=pieces(pts,path,trial)
            if not all(fg[t].is_valid and 5<=count(fg[t])<=8 for t in (j,k)):continue
            if any(w<200 or ratio>2.6 for w,ratio in (dims(fg[t]) for t in (j,k))):continue
            if not all(evaluate(fg[t],*FIXTURE)['continuous_fit'] for t in (j,k)):continue
            score=u+v+1.8*angle-3*sum(continuity(trial))+.25*abs(m*u-n*v)
            proposals.append((score,trial,fg))
        if proposals:
            _,lines,faces=max(proposals,key=lambda t:t[0])
    pair=recover(rim,lines+fixed,11,anchors)[:5]
    whole=recover(bg,lines+fixed,132,anchors[:5])
    checks=[measure(f) for f in pair+whole]
    fail=[(t,m['hard_failures']) for t,m in enumerate(checks) if m['hard_failures']]
    for j,p in enumerate(whole):
        if not evaluate(p,*FIXTURE)['continuous_fit']:fail.append((j,'net stock'))
    metrics=geometry_metrics(lines)
    ang=min_angle(pts,path,lines)
    skipped=[i for i,s in enumerate(lines) if len(s.coords)==2]
    return dict(**row,anchors=[p.coords[0] for p in anchors],checks=checks,errors=fail,
                seams=[l.wkb_hex for l in lines],angle=ang,metrics=metrics,straight=skipped,
                deviations=continuity(lines))


def run():
    t=monotonic()
    p,v,_,avoid=sample()
    _,_,fixed,rim,_,p05,_,bg=context()
    costs,_,_=outer_arcs(p,v,avoid,bg)
    pool=[]
    tested=0
    for path in layouts(costs,len(v)):
        if not 40<=path[0]<=60:continue
        if monotonic()-t>26:break
        tested+=1
        nodes=backbone(v,path)
        ls=edges(v,path,nodes)
        angle=min_angle(v,path,ls)
        if angle<42:continue
        fs=sectors(v,path,nodes)
        if not all(f.is_valid for f in fs):continue
        if any(w<200 or ratio>2.6 for w,ratio in map(dims,fs)):continue
        if not all(5<=count(f)<=8 for f in fs):continue
        length=max(s.length for s in ls)
        ratio=max(f.area for f in fs)/min(f.area for f in fs)
        pool.append(dict(score=length-angle*2-ratio*80,path=path,nodes=nodes))
    results=[]
    used=set()
    for row in sorted(pool,key=lambda r:r['score']):
        if len(results)>=12 or monotonic()-t>=54:break
        key=tuple(row['path'][i] for i in (0,2,3))
        if key in used:continue
        used.add(key)
        r=form(row,v,rim,fixed,p05,bg)
        results.append(r)
        print(r['path'],r['errors'],r['straight'],round(r['angle']),round(r['metrics']['longest_run_mm']['5']),[round(x) for x in r['deviations']])
    print(tested,len(pool))
    (OUT/'flow.json').write_text(json.dumps(dict(tested=tested,results=results),indent=2)+'\n')

if __name__=='__main__':
    run()

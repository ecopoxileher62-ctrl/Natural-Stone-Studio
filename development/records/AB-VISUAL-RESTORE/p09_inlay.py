"""One tangent shoulder choice per seam on distinct fixed spine layouts."""
from p09_offset import *
from p09_shoulders import shoulder
from p09_curves import headroom
from shapely import union_all
from shapely.ops import polygonize
from itertools import product
from shapely.geometry import Polygon
from p09_sectors import arc


def pieces(pts,path,lines):
    a,b,c,d,e,x,z=[list(s.coords) for s in lines]
    inner=[b+a[::-1],c+x[::-1]+b[::-1],d+z[::-1]+c[::-1],e+d[::-1],a+x+z+e[::-1]]
    return [Polygon(arc(pts,i,j)+[v for k,v in enumerate(chain) if k and v!=chain[k-1]])
            for i,j,chain in zip(path,path[1:]+path[:1],inner)]


def build(row,pts,rim,fixed,p05):
    path=row['path']
    lines=edges(pts,path,row['nodes'])
    faces=pieces(pts,path,lines)
    anchors=[f.representative_point() for f in faces+list(p05.values())]
    skipped=[]
    for i in sorted(range(7),key=lambda k:-lines[k].length):
        line=lines[i]
        a,b=line.coords
        sides=[j for j,f in enumerate(faces) if f.boundary.covers(line)]
        assert len(sides)==2
        options=[]
        for sign,other in product([-1,1],repeat=2):
            # Room on the convex side of each tangent shoulder.
            j,k=sides
            right=j if list(faces[j].exterior.coords).index(a)>list(faces[j].exterior.coords).index(b) else k
            # Determine orientation even across the ring origin.
            ring=list(faces[j].exterior.coords)[:-1]
            right=k if ring[(ring.index(a)+1)%len(ring)]==b else j
            left=j+k-right
            u=min(.92*headroom(faces[right if sign>0 else left],a),line.length*.405)
            v=min(.92*headroom(faces[right if other>0 else left],b),line.length*.405)
            if u<32:u=0
            if v<32:v=0
            if not u and not v:continue
            h=sign*u*.165
            g=other*v*.165
            candidate=shoulder(line,u,h,v,g) if u else LineString(list(shoulder(LineString([b,a]),v,-g).coords)[::-1])
            trial=lines.copy()
            trial[i]=candidate
            if min_angle(pts,path,trial)<43:continue
            test=pieces(pts,path,trial)
            if not all(test[t].is_valid and 5<=count(test[t])<=8 for t in sides):continue
            if any(w<200 or r>2.6 for w,r in [dims(test[t]) for t in sides]):continue
            if not all(evaluate(test[t],*FIXTURE)['continuous_fit'] for t in sides):continue
            options.append((u+v+.35*abs(h-g),trial,test))
        if options:
            _,lines,faces=max(options,key=lambda x:x[0])
        else:skipped.append(i)
    actual=recover(rim,lines+fixed,11,anchors)
    checks=[measure(f) for f in actual[:5]]
    failures=[(i,m['hard_failures']) for i,m in enumerate(checks) if m['hard_failures']]
    return dict(**row,anchors=[q.coords[0] for q in anchors],seams=[s.wkb_hex for s in lines],
                metrics=geometry_metrics(lines),skipped=skipped,errors=failures,checks=checks,
                final_angle=min_angle(pts,path,lines))


def run_inlay():
    start=monotonic()
    _,pts,fixed,rim,_,p05,_,_=context()
    rows=json.loads((OUT/'spine.json').read_bytes())['rows']
    pool=[]
    seen=set()
    for row in rows:
        if len(pool)>=12 or monotonic()-start>=55:break
        if row['deficit'] or row['angle']<43 or row['counts']!=[8]*5:continue
        key=tuple(round(i/40) for i in row['path'])
        if key in seen:continue
        seen.add(key)
        r=build(row,pts,rim,fixed,p05)
        pool.append(r)
        print(len(pool)-1,row['path'],r['skipped'],r['errors'],round(r['final_angle']),round(r['metrics']['longest_run_mm']['5']),round(r['metrics']['added_length_mm']))
    (OUT/'inlay.json').write_text(json.dumps(pool,indent=2)+'\n')

if __name__=='__main__':
    run_inlay()

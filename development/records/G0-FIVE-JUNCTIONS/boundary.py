"""Reuse PR #48 partitions. Frozen rings, sliding contacts, no new seed search."""
from five import *
import zipfile
from shapely.geometry import shape
from shapely.ops import linemerge,polygonize_full
from shapely import union_all
from field_limits import stone
from ring_edges import count

def migrate(z,case,seed):
    start=time.monotonic()
    name='v2-'+case if seed==43 else 'validation-'+case+'-'+str(seed)
    old=json.loads(z.read(name+'/geometry.json'))
    out=HERE/'boundary'/name
    out.mkdir(parents=True,exist_ok=False)
    domain=shape(old['boundary'])
    n=38
    unit=np.sqrt(domain.area/n)
    paths=[LineString(x) for x in old['lines']]
    before=audit(paths,unit)
    # Merge internal degree-two samples only. Keep each source boundary corner.
    wall=[l for l in paths if domain.boundary.covers(l)]
    inner=linemerge([l for l in paths if not domain.boundary.covers(l)])
    merged=wall+list(inner.geoms)
    polys,*_=polygonize_full(merged)
    faces=[p for p in polys.geoms if domain.covers(p.representative_point())]
    if len(faces)!=n:raise ValueError('Missing archived face')
    nodes={};adj={};links=defaultdict(list)
    for j,l in enumerate(merged):
        edge=tuple(nodes.setdefault(x,len(nodes)) for x in (l.coords[0],l.coords[-1]))
        owners=[i for i,p in enumerate(faces) if p.boundary.covers(l)]
        if len(owners)!=(1 if j<len(wall) else 2):raise ValueError('Ownership')
        adj[edge]=owners
        for i in owners:links[i].append(j)
    _,_,w,h=domain.bounds
    target=np.array([p.area/unit**2 for p in faces])
    pts=optimize(np.array(list(nodes)),adj,w,h,n,unit,target,ALIGNED,NET,domain)
    rng=np.random.default_rng(seed)
    style=json.loads((HERE/'profiles.json').read_bytes())['A']
    lines=[];variants={}
    for j,(a,b) in enumerate(adj):
        xy=pts[[a,b]]
        if j>=len(wall):
            xy=bend(*xy,style,rng,unit)
            variants[j]=options({'points':xy},style,rng,rng.random()<style['both_sides'])
        lines.append(LineString(xy))
    owners=list(adj.values())
    for order in (list(variants),list(variants)[::-1]):
        for j in order:
            if time.monotonic()-start>80:raise TimeoutError()
            scores=[]
            for k,xy in enumerate(variants[j]):
                lines[j]=LineString(xy)
                scores.append(sum(score([lines[t] for t in links[i]],NET) for i in owners[j])+[0,.03,.8,1.8,9][k])
            lines[j]=LineString(variants[j][int(np.argmin(scores))])
    data=dict(width=w,height=h,stones=n,seed=seed,boundary=old['boundary'],style='A',style_sha=style['sha256'],
              edges=[dict(nodes=e,owners=adj[e],points=list(l.coords)) for e,l in zip(adj,lines)])
    save(out/'geometry.json',data)
    export(out,data)
    lines=read(out,data)
    preview(out,data,lines)
    after=audit(lines,unit)
    states=[stone([lines[t] for t in links[i]]) for i in range(n)]
    union=union_all([s['face'] for s in states])
    delta=domain.symmetric_difference(union).area
    overlap=sum(s['face'].area for s in states)-union.area
    frozen=domain.boundary.equals(union_all(lines[:len(wall)]))
    problems=[dict(id=i,xy=list(s['face'].centroid.coords[0]),edges=[count(s['face']),s['measure'].effective_edge_count],
                   width=s['measure'].effective_width_mm,aspect=s['measure'].aspect_ratio,stock=bool(s['stock'].fits))
              for i,s in enumerate(states) if s['hard'] or not s['stock'].fits]
    report=dict(before=before,after=after,area_difference=delta,overlap=overlap,original_boundary=frozen,
        problems=problems,diagnostic_only=True,production_released=False,seconds=time.monotonic()-start,
        local_pass=bool(after['ok'] and frozen and delta<1.e-6 and abs(overlap)<1.e-6 and not problems))
    save(out/'report.json',report)
    print(name,len(before['near']),len(after['near']),after['ok'],frozen,delta,overlap,len(problems),flush=True)

if __name__=='__main__':
    with zipfile.ZipFile(HERE.parent/'G0-BOUNDARY-PROTOTYPE/evidence.zip') as z:
        for case in ('L','hole'):
            for seed in (43,44,45):migrate(z,case,seed)

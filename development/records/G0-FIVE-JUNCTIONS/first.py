"""Isolated five-style rectangular candidates. No writes to the locked A engine."""
import sys,json,time,argparse
from collections import Counter,defaultdict
import numpy as np
from scipy.optimize import minimize
from scipy.spatial.distance import pdist
from shapely.geometry import LineString
from fit import HERE,BASE,source
from junctions import audit,SHORT,ALIGNED
sys.path.insert(0,str(BASE))
from field_locked import bootstrap
bootstrap()
from field_generator import layout,adjust
from field_balance import constrain,bend,rings
from field_joint import options,cost
from field_sample import inspect,export,read,preview,save

# Diagnostic fields, mm, n. Equal area but distinct viewing windows.
CASES={'A':(3750,1600,38),'B':(2500,2400,26),'C':(2000,3000,43),
       'D':(2500,2400,30),'E':(4000,1500,35)}

def separate(pts,adj,unit,w,h,n):
    """Simultaneous constrained motion. Perimeter contacts slide along their side."""
    base=pts/unit
    free=(pts>1e-5)&(pts<[w-1e-5,h-1e-5])
    degree=Counter(k for edge in adj for k in edge)
    triples=np.array([i for i,v in degree.items() if v==3])
    if max(degree.values())>3:raise ValueError('four-way scaffold')
    i,j=np.triu_indices(len(triples),1)
    a,b=triples[i],triples[j]
    links=np.asarray(list(adj))
    u,v=links.T
    # Use the stronger clearance for every close pair. It also protects
    # connector endpoints if subsequent bending changes the arm directions.
    goal=ALIGNED+.012
    paths=rings(adj,n)
    prev,mid,nxt=np.array([(r[k-1],x,r[(k+1)%len(r)]) for r in paths for k,x in enumerate(r)]).T
    def loss(flat):
        p=base.copy()
        p[free]=flat
        g=p-base
        val=.5*np.sum(g*g)
        for x,y,limit,weight in ((a,b,goal,140.),(u,v,.235,25.)):
            d=p[x]-p[y]
            length=np.maximum(np.linalg.norm(d,axis=1),1e-9)
            error=np.minimum(0,length-limit)
            val+=weight*error@error
            grad=2*weight*error[:,None]*d/length[:,None]
            np.add.at(g,x,grad);np.add.at(g,y,-grad)
        l=p[prev]-p[mid];r=p[nxt]-p[mid]
        ll=np.maximum(np.linalg.norm(l,axis=1)[:,None],1e-9)
        rr=np.maximum(np.linalg.norm(r,axis=1)[:,None],1e-9)
        L,R=l/ll,r/rr
        dot=np.sum(L*R,axis=1)
        excess=np.maximum(0,dot-.25)
        val+=3*excess@excess
        gl=6*excess[:,None]*(R-dot[:,None]*L)/ll
        gr=6*excess[:,None]*(L-dot[:,None]*R)/rr
        np.add.at(g,prev,gl);np.add.at(g,nxt,gr);np.add.at(g,mid,-gl-gr)
        return val,g[free]
    limits=np.broadcast_to([w/unit,h/unit],pts.shape)[free]
    result=minimize(loss,base[free],jac=True,method='L-BFGS-B',
        bounds=[(.001,t-.001) for t in limits],options={'maxiter':100})
    out=base.copy();out[free]=result.x
    return np.round(out*unit,5)

def generate(key,seed,folder):
    start=time.monotonic()
    w,h,n=CASES[key]
    unit=np.sqrt(w*h/n)
    profile=json.loads((HERE/'profiles.json').read_bytes())[key]
    if profile['sha256']!=source(key)[1]:raise ValueError('Unbound profile')
    rng=np.random.default_rng(seed)
    pts,adj,target=layout(w,h,n,profile,rng)
    pts=adjust(pts,adj,w,h,unit,profile)
    pts,_=constrain(pts,adj,w,h,target,unit)
    raw=[LineString(pts[[a,b]]) for a,b in adj]
    before=audit(raw,unit)
    pts=separate(pts,adj,unit,w,h,n)
    links=defaultdict(list);active=[];edges=[];lines=[]
    for j,((a,b),owners) in enumerate(adj.items()):
        xy=pts[[a,b]]
        for i in owners:links[i].append(j)
        if len(owners)==2:
            active.append(j)
            xy=bend(*xy,profile,rng,unit)
        edges.append(dict(nodes=[a,b],owners=owners,points=xy.tolist()))
        lines.append(LineString(xy))
    length=lambda j:lines[j].length
    rank=sorted(active,key=lambda j:-min(360,length(j))*rng.uniform(.56,1.4))
    two=set(rank[:round(profile['both_sides']*len(rank))])
    variants={}
    for j in rank:
        variants[j]=options(edges[j],profile,rng,j in two)
    def penalty(i):
        return cost([lines[j] for j in links[i]])
    for order in (rank,rank[::-1]):
        for j in order:
            if time.monotonic()-start>82:raise TimeoutError('shape budget')
            a,b=edges[j]['owners']
            scores=[]
            for k,xy in enumerate(variants[j]):
                lines[j]=LineString(xy)
                pref=[0,.03,2.4 if j in two else .8,1.8,7+length(j)/40][k]
                scores.append(penalty(a)+penalty(b)+pref)
            chosen=int(np.argmin(scores))
            lines[j]=LineString(variants[j][chosen])
            edges[j].update(points=list(lines[j].coords),profile=chosen)
    data=dict(width=w,height=h,stones=n,seed=seed,style=key,style_sha=profile['sha256'],edges=edges)
    save(folder/'geometry.json',data)
    export(folder,data)
    paths=read(folder,data)
    after=audit(paths,unit)
    preview(folder,data,paths)
    report=dict(style=key,seed=seed,unit=unit,before=before,after=after,
                diagnostic_only=True,visual_accepted=False,production_released=False)
    try:
        report.update(inspect(data,paths))
        report['local_pass']=bool(after['ok'] and not report['failures'] and not report['net_blocked'])
    except (ValueError,AssertionError) as exc:
        report.update(local_pass=False,error=repr(exc))
    report['seconds']=time.monotonic()-start
    save(folder/'report.json',report)
    print(key,seed,'near',len(before['near']),len(after['near']),'min',round(after['minimum_spacing'],3),
          'bad',len(after['intersections']),report.get('failures'),report.get('net_blocked'),report['local_pass'],round(report['seconds'],2),flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('style',choices=CASES)
    parser.add_argument('seed',type=int)
    parser.add_argument('folder',type=type(HERE))
    args=parser.parse_args()
    args.folder.mkdir(parents=True,exist_ok=False)
    generate(args.style,args.seed,args.folder)

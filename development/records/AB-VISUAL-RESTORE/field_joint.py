"""Allocate joint shapes by scoring both incident stones before committing a seam."""
from time import monotonic
from collections import defaultdict
import numpy as np
from shapely.geometry import LineString
from shapely.ops import polygonize_full
from field_balance import synthesize
from field_generator import quantiles
from ring_edges import count
from check_neighbours import GRADER
from stock_fit_continuous import exact_stock_fit


def shoulder(a,b,knots):
    # Bounded fillets connecting straight runs; store the same vertices
    # for both owners. Avoid a mechanical sinusoid or periodic ripple.
    d=b-a
    length=np.linalg.norm(d)
    offsets=np.array([(0.,0.),*knots,(1.,0.)])
    max_slope=max(abs(np.diff(offsets[:,1])/np.diff(offsets[:,0])))
    offsets[:,1]*=min(1,.46/max(max_slope,1e-7))
    parts=[offsets[0]]
    for i,p in enumerate(offsets[1:-1],1):
        prev=p-offsets[i-1]
        nxt=offsets[i+1]-p
        radius=min(48/length,.46*min(np.linalg.norm(prev),np.linalg.norm(nxt)))
        u=p-prev*radius/np.linalg.norm(prev)
        v=p+nxt*radius/np.linalg.norm(nxt)
        parts.extend((1-t)**2*u+2*t*(1-t)*p+t*t*v for t in np.linspace(0,1,11))
    parts.append(offsets[-1])
    xy=np.array(parts)
    return np.round(a+xy[:,:1]*d+xy[:,1:]*np.array([-d[1],d[0]]),5)


def options(edge,style,rng,across):
    old=np.asarray(edge['points'])
    a,b=old[0],old[-1]
    length=np.linalg.norm(b-a)
    z=rng.multivariate_normal(np.zeros(7),style['second_moment'])
    sign=1 if z.sum()>0 else -1
    t=np.clip(np.average(np.arange(1,8)/8,weights=abs(z)),.26,.74)
    amp=quantiles(style['sag_quantiles'],rng.uniform(.2,.92))*min(1,length/165)
    u,v=.28+(t-.5)*.28,.71+(t-.5)*.39
    ripple=np.clip(abs(z[:3].mean())/(np.max(abs(z))+.0001),.38,.93)
    s=[(u,sign*amp*ripple),(v,-sign*amp)]
    if not across:
        # A shallow asymmetric shoulder and a second, flatter shoulder.
        s=[(u,sign*amp*ripple),(v,sign*amp)]
    return [shoulder(a,b,s),shoulder(a,b,[(x,-h) for x,h in s]),
            shoulder(a,b,[(t,sign*amp)]),old,np.array([a,b])]


def cost(lines):
    fs,c,d,u=polygonize_full(lines)
    if len(fs.geoms)!=1 or c.length+d.length+u.length>0:return 1e7
    f=fs.geoms[0]
    if not f.is_valid or f.interiors:return 1e7
    q=np.array(f.exterior.coords)[:-1]
    t=np.roll(q,-1,axis=0)-q
    t=t/np.linalg.norm(t,axis=1)[:,None]
    sharp=np.max(-np.sum(t*np.roll(t,1,axis=0),axis=1))
    g=GRADER.classify('sample',f).measure
    fail=sum(max(0,5-n,n-8) for n in (count(f),g.effective_edge_count))
    poor=max(0.,200-g.effective_width_mm)+max(0.,g.aspect_ratio-2.6)*50
    fit=exact_stock_fit(q.tolist(),1170,570,tolerance=0)
    return (fail*18+max(0.,sharp-.40)**2*1100+max(0.,sharp-.28)**2*26+
            (45+poor if poor else 0)+(45+fit.best_violation if not fit.fits else 0))


def produce(w,h,n,seed,style):
    start=monotonic()
    data=synthesize(w,h,n,seed,style)
    rng=np.random.default_rng(np.random.SeedSequence([seed,2026]))
    edges=data['edges']
    links=defaultdict(list)
    active=[]
    for j,e in enumerate(edges):
        for i in e['owners']:links[i].append(j)
        if len(e['owners'])==2:active.append(j)
    # Prefer long seams for the two-sided profiles; never force a
    # double bend onto a tiny contact.
    length=lambda j:np.linalg.norm(np.subtract(edges[j]['points'][0],edges[j]['points'][-1]))
    rank=sorted(active,key=lambda j:-min(360,length(j))*rng.uniform(.56,1.4))
    two=set(rank[:round(style['both_sides']*len(active))])
    variants={j:options(edges[j],style,rng,j in two) for j in active}
    lines=[LineString(e['points']) for e in edges]
    choice={j:3 for j in active}
    def penalty(i):
        return cost([lines[k] for k in links[i]])
    scores=[penalty(i) for i in range(n)]
    for order in (rank,rank[::-1]):
        for j in order:
            if monotonic()-start>55:raise TimeoutError('joint budget')
            a,b=edges[j]['owners']
            choices=[]
            for k,xy in enumerate(variants[j]):
                lines[j]=LineString(xy)
                x,y=penalty(a),penalty(b)
                prefs=[0,.08,2.4 if j in two else .8,1.8,7+length(j)/40]
                choices.append((x+y+prefs[k],k,x,y))
            _,chosen,scores[a],scores[b]=min(choices)
            choice[j]=chosen
            lines[j]=LineString(variants[j][chosen])
    for j,k in choice.items():
        edges[j]['points']=variants[j][k].tolist()
        edges[j]['profile']=k
    data['fit']['joint_count']=len(active)
    data['fit']['bidirectional_target']=len(two)
    return data

"""Simultaneous envelope and junction constraints, then one shared curve per edge."""
from collections import defaultdict
from math import sqrt
from time import monotonic
import numpy as np
from scipy.optimize import minimize
from field_generator import layout,adjust,quantiles


def rings(adj,n):
    neighbors=[defaultdict(list) for _ in range(n)]
    for (a,b),owners in adj.items():
        for i in owners:
            neighbors[i][a].append(b)
            neighbors[i][b].append(a)
    result=[]
    for table in neighbors:
        head=next(iter(table))
        seq=[head,table[head][0]]
        while len(seq)<len(table):
            seq.append(next(i for i in table[seq[-1]] if i!=seq[-2]))
        assert head in table[seq[-1]] and len(set(seq))==len(table)
        result.append(seq)
    return result


def constrain(pts,adj,w,h,target,unit):
    # All distances in units of sqrt(mean area). Rectangular corners
    # stay fixed, perimeter contacts can move only along their side.
    base=pts/unit
    movable=(pts>1e-4)&(pts<[w-1e-4,h-1e-4])
    n=len(target)
    paths=rings(adj,n)
    for seq in paths:
        u=base[seq]
        if np.dot(u[:,0],np.roll(u[:,1],-1))<np.dot(u[:,1],np.roll(u[:,0],-1)):
            seq.reverse()
    size=max(map(len,paths))
    index=np.array([s+[s[0]]*(size-len(s)) for s in paths])
    prev,mid,nxt,face=np.array([(p[i-1],v,p[(i+1)%len(p)],j)
                   for j,p in enumerate(paths) for i,v in enumerate(p)]).T
    a,b=np.array(list(adj)).T
    ref=base[b]-base[a]
    normal=np.stack([-ref[:,1],ref[:,0]],axis=1)/np.linalg.norm(ref,axis=1)[:,None]
    theta=np.arange(24)*np.pi/24
    axes=np.stack([np.cos(theta),np.sin(theta)])
    samples=np.arange(n)
    # Small cells must still fit a useful minimum material width.
    goal=np.maximum(target,.51)
    goal=goal*n/goal.sum()

    def objective(flat):
        p=base.copy()
        p[movable]=flat
        diff=p-base
        g=diff.copy()
        score=.5*np.sum(diff**2)
        d=p[b]-p[a]
        le=np.linalg.norm(d,axis=1)
        short=np.minimum(0,le-.26)
        deviation=(normal*d).sum(axis=1)
        score+=np.sum(9*short**2+.38*deviation**2)
        grad=18*short[:,None]*d/le[:,None]+.76*deviation[:,None]*normal
        np.add.at(g,b,grad)
        np.add.at(g,a,-grad)
        # Penalize small included angles at all branches, not just a
        # cell's thinnest corner. Prevent trapezoids closing into tips.
        u=p[prev]-p[mid]
        v=p[nxt]-p[mid]
        lu=np.linalg.norm(u,axis=1)[:,None]
        lv=np.linalg.norm(v,axis=1)[:,None]
        U,V=u/lu,v/lv
        cos=(U*V).sum(axis=1)
        excess=np.maximum(0,cos-.205)
        score+=2.3*np.sum(excess**2)
        gu=4.6*excess[:,None]*(V-cos[:,None]*U)/lu
        gv=4.6*excess[:,None]*(U-cos[:,None]*V)/lv
        np.add.at(g,prev,gu)
        np.add.at(g,nxt,gv)
        np.add.at(g,mid,-gu-gv)
        area=.5*np.bincount(face,p[mid,0]*p[nxt,1]-p[mid,1]*p[nxt,0])
        da=.5*np.stack([v[:,1]-u[:,1],u[:,0]-v[:,0]],axis=1)
        gap=area-goal
        score+=1.35*np.sum(gap**2)
        darea=2.7*gap
        # Approximate support function; final readback uses the original
        # continuous stock test, never these discrete directions.
        support=(p@axes)[index]
        spans=np.ptp(support,axis=1)
        lateral=np.argmin(spans,axis=1)
        along=(lateral+12)%24
        breadth=spans[samples,lateral]
        length=spans[samples,along]
        low=np.minimum(breadth-.63,0)
        high=np.maximum(breadth-1.425,0)
        thin=np.minimum(area-.581*length,0)
        elongated=np.maximum(length**2-2.16*area,0)
        score+=np.sum(10*low**2+9*high**2+17*thin**2+.65*elongated**2)
        darea+=34*thin-2.16*1.3*elongated
        np.add.at(g,mid,darea[face,None]*da)
        for direction,force in [(lateral,20*low+18*high),(along,-.581*34*thin+2.6*length*elongated)]:
            support_rows=support[samples,:,direction]
            left=index[samples,np.argmin(support_rows,axis=1)]
            right=index[samples,np.argmax(support_rows,axis=1)]
            dv=axes[:,direction].T*force[:,None]
            np.add.at(g,right,dv)
            np.add.at(g,left,-dv)
        return score,g[movable]

    result=minimize(objective,base[movable],method='L-BFGS-B',jac=True,options={'maxiter':70,'maxfun':140})
    base[movable]=result.x
    return np.round(base*unit,5),dict(iterations=int(result.nit),objective=float(result.fun))


def bend(a,b,style,rng,unit):
    # Project a sampled offset field onto one or two tangent shoulders.
    # Changes of sign need sustained support on both sides of the seam.
    delta=b-a
    length=np.linalg.norm(delta)
    direction=delta/length
    normal=np.array([-direction[1],direction[0]])
    raw=rng.multivariate_normal(np.zeros(7),style['second_moment'])
    left,right=raw[:3].mean(),raw[-3:].mean()
    amp=quantiles(style['sag_quantiles'],rng.uniform(.075,.88))
    amp*=min(length,.94*unit)*min(1,length/(unit*.40))
    mixed=left*right<0 and length>225 and min(abs(left),abs(right))>.26*max(abs(left),abs(right))
    if mixed:
        controls=[(0.,0.),(.265*length,np.sign(left)*amp),(.73*length,np.sign(right)*amp*.8),(length,0.)]
    else:
        side=np.sign(raw.sum())
        pivot=np.clip(np.average(np.arange(1,8)/8,weights=abs(raw)),.29,.71)
        controls=[(0.,0.),(pivot*length,side*amp),(length,0.)]
    s=np.array(controls)
    slopes=abs(np.diff(s[:,1])/np.diff(s[:,0]))
    s[:,1]*=min(1,.36/max(1e-8,max(slopes)))
    # Round the actual transitions only. Preserve real local straight spans.
    q=[s[0]]
    for i in range(1,len(s)-1):
        u=s[i]-s[i-1]
        v=s[i+1]-s[i]
        reach=min(57.,.47*np.linalg.norm(u),.47*np.linalg.norm(v))
        if not mixed:reach=min(64.,.82*np.linalg.norm(u),.82*np.linalg.norm(v))
        lo=s[i]-u*reach/np.linalg.norm(u)
        hi=s[i]+v*reach/np.linalg.norm(v)
        q.extend([(1-t)**2*lo+2*t*(1-t)*s[i]+t*t*hi for t in np.linspace(0,1,13)])
    q.append(s[-1])
    vals=np.array(q)
    return np.round(a+vals[:,:1]*direction+vals[:,1:]*normal,5)


def synthesize(w,h,n,seed,style):
    start=monotonic()
    unit=sqrt(w*h/n)
    rng=np.random.default_rng(seed)
    pts,adj,target=layout(w,h,n,style,rng)
    pts=adjust(pts,adj,w,h,unit,style)
    pts,fit=constrain(pts,adj,w,h,target,unit)
    edges=[]
    for (a,b),owners in adj.items():
        coords=bend(pts[a],pts[b],style,rng,unit) if len(owners)==2 else pts[[a,b]]
        edges.append(dict(nodes=[a,b],owners=owners,points=coords.tolist()))
    if monotonic()-start>60:raise TimeoutError
    return dict(width=w,height=h,stones=n,seed=seed,style_sha=style['sha256'],
                target_mm2=(target*unit**2).tolist(),fit=fit,edges=edges)

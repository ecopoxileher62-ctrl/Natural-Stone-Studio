"""Constrain capacities, slab envelope and junction clearance on the same vertices."""
import numpy as np
from scipy.optimize import minimize
from field_balance import rings

def optimize(pts,adj,w,h,n,unit,target,clearance,net,domain=None):
    base=pts/unit
    free=(pts>1.e-5)&(pts<[w-1.e-5,h-1.e-5])
    lower=np.full_like(pts,.001)
    upper=np.broadcast_to([w/unit,h/unit],pts.shape).copy()-.001
    if domain is not None:
        free[:]=True
        for boundary in [domain.exterior,*domain.interiors]:
            for x,y in zip(boundary.coords,list(boundary.coords)[1:]):
                if x[0]!=y[0] and x[1]!=y[1]:raise ValueError('Only axis-aligned fixtures')
                axis=int(x[0]==y[0])
                low,high=sorted([x[axis],y[axis]])
                hit=(pts[:,1-axis]==x[1-axis])&(pts[:,axis]>=low)&(pts[:,axis]<=high)
                free[hit,1-axis]=False
                lower[hit,axis]=low/unit+.001
                upper[hit,axis]=high/unit-.001
    paths=rings(adj,n)
    for r in paths:
        q=base[r]
        if np.sum(q[:,0]*np.roll(q[:,1],-1)-q[:,1]*np.roll(q[:,0],-1))<0:r.reverse()
    prev,mid,nxt,face=np.array([(r[k-1],x,r[(k+1)%len(r)],i) for i,r in enumerate(paths) for k,x in enumerate(r)]).T
    size=max(map(len,paths))
    ids=np.array([r+[r[0]]*(size-len(r)) for r in paths])
    a,b=np.triu_indices(len(base),1)
    limits=np.where((np.bincount(mid,minlength=len(base))[a]>=2)&(np.bincount(mid,minlength=len(base))[b]>=2),clearance+.012,.22)
    # Use common node IDs, including perimeter contacts, independent of face order.
    angles=np.arange(72)*np.pi/72
    axes=np.array([np.cos(angles),np.sin(angles)])
    ix=np.arange(n)
    def loss(x):
        p=base.copy();p[free]=x
        g=p-base
        val=.5*np.sum(g*g)
        d=p[a]-p[b]
        le=np.maximum(1e-9,np.linalg.norm(d,axis=1))
        eps=np.minimum(0,le-limits)
        val+=240*eps@eps
        grad=480*eps[:,None]*d/le[:,None]
        np.add.at(g,a,grad);np.add.at(g,b,-grad)
        l=p[prev]-p[mid];r=p[nxt]-p[mid]
        ll=np.maximum(np.linalg.norm(l,axis=1)[:,None],1e-9)
        rr=np.maximum(np.linalg.norm(r,axis=1)[:,None],1e-9)
        L,R=l/ll,r/rr
        dot=np.sum(L*R,axis=1)
        excess=np.maximum(0,dot-.22)
        val+=4*excess@excess
        gl=8*excess[:,None]*(R-dot[:,None]*L)/ll
        gr=8*excess[:,None]*(L-dot[:,None]*R)/rr
        np.add.at(g,prev,gl);np.add.at(g,nxt,gr);np.add.at(g,mid,-gl-gr)
        area=.5*np.bincount(face,p[mid,0]*p[nxt,1]-p[mid,1]*p[nxt,0])
        support=(p@axes)[ids]
        spans=np.ptp(support,axis=1)
        narrow=np.argmin(spans,axis=1)
        across=(narrow+36)%72
        side=np.argmin(spans*np.roll(spans,36,axis=1),axis=1)
        other=(side+36)%72
        major=np.where(spans[ix,side]>spans[ix,other],side,other)
        length=spans[ix,major]
        # Leave real room for shoulder curvature before allocating every seam.
        wide=np.maximum(0,spans[ix,narrow]-(net[1]-30)/unit)
        long=np.maximum(0,spans[ix,across]-(net[0]-35)/unit)
        thin=np.minimum(0,area-length*229/unit)
        aspect=np.maximum(0,length**2-2.22*area)
        gap=area-target
        val+=np.sum(30*wide**2+20*long**2+25*thin**2+2*aspect**2+.25*gap**2)
        da=50*thin-8.88*aspect+.5*gap
        np.add.at(g,mid,.5*np.stack([r[:,1]-l[:,1],l[:,0]-r[:,0]],1)*da[face,None])
        for direction,force in [(narrow,60*wide),(across,40*long),(major,8*aspect*length-50*thin*229/unit)]:
            z=support[ix,:,direction]
            direction_grad=axes[:,direction].T*force[:,None]
            np.add.at(g,ids[ix,z.argmax(1)],direction_grad)
            np.add.at(g,ids[ix,z.argmin(1)],-direction_grad)
        return val,g[free]
    result=minimize(loss,base[free],jac=True,method='L-BFGS-B',
        bounds=list(zip(lower[free],upper[free])),options={'maxiter':110,'maxfun':220})
    out=base.copy();out[free]=result.x
    return np.round(out*unit,5)

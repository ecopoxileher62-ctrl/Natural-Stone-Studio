"""Constrain capacities, slab envelope and junction clearance on the same vertices."""
import numpy as np
from scipy.optimize import minimize
from field_balance import rings

def optimize(pts,adj,w,h,n,unit,target,clearance,net,domain=None):
    base=pts/unit
    # Extend the accepted #49 objective by parameterizing each boundary
    # contact with a distance along its original immutable segment.
    frame=np.tile(np.eye(2),(len(pts),1,1))
    free=np.ones_like(pts,dtype=bool)
    lo=-base
    hi=np.array([w,h])/unit-base
    if domain is None:raise ValueError('Source outline required')
    corners=set()
    contacts=[]
    owner={}
    for ring in [domain.exterior,*domain.interiors]:
        coords=np.array(ring.coords)
        for x,y in zip(coords,coords[1:]):
            delta=y-x
            length=np.linalg.norm(delta)
            axis=delta/length
            t=(pts-x)@axis
            distance=abs((pts-x)@np.array([-axis[1],axis[0]]))
            hit=(distance<2.e-5)&(t>=-2.e-5)&(t<=length+2.e-5)
            found=[]
            for k in np.flatnonzero(hit):
                if min(abs(t[k]),abs(t[k]-length))<2.e-5:
                    free[k]=False
                    corners.add(k)
                elif k not in corners:
                    frame[k,0]=axis
                    free[k,1]=False
                    lo[k,0]=-t[k]/unit
                    hi[k,0]=(length-t[k])/unit
                    owner[int(k)]=id(axis)
                found.append((float(t[k]),int(k)))
            contacts.append((axis,length,found))
    # A boundary contact may only slide inside its own source edge. Two
    # contacts on the same edge must also keep their order and stay apart:
    # without this a contact can slide onto its neighbour, which collapses
    # the boundary edge to zero length and leaves nothing to bind back to
    # the source curve.
    for axis,length,found in contacts:
        if not found:continue
        found.sort()
        for j,(tk,k) in enumerate(found):
            if not free[k,0] or owner.get(k)!=id(axis):continue
            tp=found[j-1][0] if j>0 else 0.
            tn=found[j+1][0] if j+1<len(found) else length
            margin=max(min(.25*(tk-tp),.25*(tn-tk)),1e-3)
            lo[k,0]=max(lo[k,0],(tp+margin-tk)/unit)
            hi[k,0]=min(hi[k,0],(tn-margin-tk)/unit)
    def unpack(x):
        displacement=np.zeros_like(base)
        displacement[free]=x
        return base+np.einsum('ni,nij->nj',displacement,frame)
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
        p=unpack(x)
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
        return val,np.einsum('nj,nij->ni',g,frame)[free]
    result=minimize(loss,np.zeros(free.sum()),jac=True,method='L-BFGS-B',
        bounds=list(zip(lo[free],hi[free])),options={'maxiter':110,'maxfun':220})
    out=unpack(result.x)*unit
    out[~free.any(axis=1)]=pts[~free.any(axis=1)]
    return out

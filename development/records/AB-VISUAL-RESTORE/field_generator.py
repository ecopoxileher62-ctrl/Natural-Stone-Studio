"""Synthesize a non-periodic shared joint network from moments and a rectangle.
No reference image, stored vertices, hand-authored stones or image rendering here.
"""
from collections import defaultdict
from math import sqrt, hypot
from time import monotonic
import numpy as np
from scipy.interpolate import CubicSpline
from shapely.geometry import Polygon, LineString
from shapely.ops import polygonize_full
from shapely import union_all


def quantiles(values,t):
    return np.interp(t,np.linspace(0,1,len(values)),values)


def clip(vertices,x,y,limit):
    out=[]
    a,b=vertices[-1]
    u=a*x+b*y-limit
    for c,d in vertices:
        v=c*x+d*y-limit
        if (u<=0)!=(v<=0):
            t=u/(u-v)
            out.append((a+t*(c-a),b+t*(d-b)))
        if v<=0:out.append((c,d))
        a,b,u=c,d,v
    return out


def cells(centres,power,size):
    w,h=size
    planes=((centres**2).sum(axis=1)-power)/2
    result=[]
    for i,(x,y) in enumerate(centres):
        poly=[(0.,0.),(w,0.),(w,h),(0.,h)]
        for j in np.argsort(((centres-centres[i])**2).sum(axis=1))[1:]:
            if not poly:break
            dx,dy=centres[j]-centres[i]
            poly=clip(poly,float(dx),float(dy),float(planes[j]-planes[i]))
        result.append(Polygon(poly))
    return result


def graph(polys):
    indices={}
    adj=defaultdict(list)
    for i,f in enumerate(polys):
        ring=[]
        for q in list(f.exterior.coords)[:-1]:
            k=tuple(round(c,8) for c in q)
            ring.append(indices.setdefault(k,len(indices)))
        for a,b in zip(ring,ring[1:]+ring[:1]):
            if a!=b:adj[tuple(sorted((a,b)))].append(i)
    assert all(len(v) in (1,2) for v in adj.values())
    return np.array(list(indices)),adj


def distribution(polys,style,rng):
    pts,g=graph(polys)
    n=len(polys)
    neighbors=[set() for _ in polys]
    for pair in g.values():
        if len(pair)==2:
            a,b=pair
            neighbors[a].add(b)
            neighbors[b].add(a)
    # Keep the small tail separated, including in the initial allocation.
    ranks=np.argsort([p.area for p in polys]+rng.normal(0,.39,n))
    first=[]
    for i in ranks:
        if not neighbors[i].intersection(first):first.append(i)
        if len(first)>=round(.2*n):break
    order=first+[i for i in ranks if i not in first]
    target=np.empty(n)
    target[order]=quantiles(style['area_quantiles'],np.linspace(.065,.955,n))
    return n*target/target.sum()


def balance(c,power,target,size,iterations):
    polys=cells(c,power,size)
    for _ in range(iterations):
        area=np.array([p.area for p in polys])
        if np.max(abs(area-target))<.002:break
        pts,adj=graph(polys)
        jac=np.eye(len(c))*.0001
        for (a,b),pair in adj.items():
            if len(pair)!=2:continue
            i,j=pair
            w=np.linalg.norm(pts[a]-pts[b])/(2*np.linalg.norm(c[i]-c[j]))
            jac[i,i]+=w
            jac[j,j]+=w
            jac[i,j]-=w
            jac[j,i]-=w
        step=np.linalg.solve(jac,target-area)
        for damp in (1,.5,.25,.125):
            trial=cells(c,power+damp*step,size)
            if all(p.area>.1 for p in trial):
                power=power+damp*step
                polys=trial
                break
        else: raise ValueError('empty region in capacity solve')
    return polys,power


def layout(w,h,n,style,rng):
    unit=sqrt(w*h/n)
    scale=unit*np.array([1.105,1/1.105])
    size=np.array([w,h])/scale
    c=[rng.uniform(.1,.9,2)*size]
    for _ in range(1,n):
        pool=rng.uniform(.16,size-.16,(16,2))
        r=((pool[:,None,:]-np.array(c))**2).sum(axis=2).min(axis=1)
        c.append(pool[np.argmax(r)])
    c=np.array(c)
    power=np.zeros(n)
    target=distribution(cells(c,power,size),style,rng)
    for i in range(5):
        polys,power=balance(c,power,target,size,6)
        if i<4:
            new=np.array([f.centroid.coords[0] for f in polys])
            c=c+.59*(new-c)
            power*=.72
    pts,adj=graph(polys)
    return pts*scale,adj,target


def adjust(pts,adj,w,h,unit,style):
    # Match folded direction quantiles. Minimum reach keeps adjacent
    # three-way branches separate without deleting a short edge.
    a,b=np.array([e for e,pair in adj.items() if len(pair)==2]).T
    i,j=np.array(list(adj)).T
    locked=(pts<1e-4)|(pts>[w-1e-4,h-1e-4])
    base=pts.copy()
    vec=pts[b]-pts[a]
    theta=np.arctan2(abs(vec[:,1]),abs(vec[:,0]))
    rank=(np.argsort(np.argsort(theta))+.5)/len(theta)
    angle=quantiles(style['direction_quantiles'],rank)
    normal=np.column_stack((-np.sin(angle)*np.sign(vec[:,1]),np.cos(angle)*np.sign(vec[:,0])))
    for _ in range(32):
        vec=pts[b]-pts[a]
        err=(normal*vec).sum(axis=1)
        delta=.039*(base-pts)
        shift=.22*normal*err[:,None]
        np.add.at(delta,a,shift)
        np.add.at(delta,b,-shift)
        d=pts[j]-pts[i]
        length=np.linalg.norm(d,axis=1)
        repel=.36*d*np.maximum(0,.232*unit/length-1)[:,None]
        np.add.at(delta,i,-repel)
        np.add.at(delta,j,repel)
        pts+=np.where(locked,0,delta)
    return np.round(np.clip(pts,[0,0],[w,h]),5)


def curve(a,b,style,rng,unit):
    # Draw from the fitted covariance, condition the depth on chord length.
    d=b-a
    length=np.linalg.norm(d)
    profile=rng.multivariate_normal(np.zeros(7),style['second_moment'])
    amplitude=quantiles(style['sag_quantiles'],rng.uniform(.08,.90))
    profile*=amplitude/max(1e-8,max(abs(profile)))
    profile*=min(1.,length/(unit*.40),unit*.95/length)
    t=np.linspace(0,1,max(13,1+round(length/8)))
    y=CubicSpline(np.linspace(0,1,9),np.r_[0,profile,0],bc_type='natural')(t)
    slope=np.max(np.abs(np.diff(y)/np.diff(t)))
    y*=min(1,.52/max(slope,1e-8))
    return np.round(a+t[:,None]*d+y[:,None]*np.array([-d[1],d[0]]),5)


def generate(w,h,n,seed,style):
    started=monotonic()
    rng=np.random.default_rng(seed)
    unit=sqrt(w*h/n)
    pts,adj,target=layout(w,h,n,style,rng)
    pts=adjust(pts,adj,w,h,unit,style)
    edges=[]
    for (a,b),owners in adj.items():
        coords=curve(pts[a],pts[b],style,rng,unit) if len(owners)==2 else pts[[a,b]]
        edges.append(dict(nodes=[a,b],owners=owners,points=coords.tolist()))
    if monotonic()-started>60:raise TimeoutError
    return dict(width=w,height=h,stones=n,seed=seed,style_sha=style['sha256'],
                target_mm2=(target*unit**2).tolist(),edges=edges)

"""A joint is accepted in context of both adjacent outlines."""
import numpy as np
from shapely.ops import polygonize_full
from field_sample import GRADER
from ring_edges import count
from scipy.interpolate import CubicSpline

def flowing(a,b,profile,rng):
    """Smooth asymmetric lobe field, zero offset at true junctions."""
    z=rng.multivariate_normal(np.zeros(7),profile['second_moment'])
    u=np.linspace(0,1,27)
    y=CubicSpline([0,.25,.5,.75,1],[0,z[:3].mean(),z[2:5].mean(),z[4:].mean(),0],bc_type='natural')(u)
    sag=np.interp(rng.uniform(.28,.88),np.linspace(0,1,21),profile['sag_quantiles'])
    delta=b-a
    y*=sag/max(1e-10,max(abs(y)))*min(1,np.linalg.norm(delta)/185)
    y*=min(1,.58/max(1.e-9,max(abs(np.diff(y)))*26))
    return np.round(a+np.outer(u,delta)+np.outer(y,[-delta[1],delta[0]]),5)

def score(lines,net):
    polys,c,d,u=polygonize_full(lines)
    if len(polys.geoms)!=1 or c.length+d.length+u.length>0:return 1e8
    f=polys.geoms[0]
    if not f.is_valid or f.interiors:return 1e8
    m=GRADER.classify('trial',f).measure
    invalid=sum(max(0,5-k,k-8) for k in (count(f),m.effective_edge_count))
    width=max(0,200-m.effective_width_mm)
    aspect=max(0,m.aspect_ratio-2.6)
    q=np.asarray(f.exterior.coords)[:-1]
    v=np.roll(q,-1,axis=0)-q
    v/=np.linalg.norm(v,axis=1)[:,None]
    sharp=np.max(-np.sum(v*np.roll(v,1,axis=0),axis=1))
    # Convex support directions only for ranking. Final tests use continuous rotation.
    hull=np.array(f.convex_hull.exterior.coords)
    t=np.diff(hull,axis=0)
    t/=np.linalg.norm(t,axis=1)[:,None]
    along=np.ptp(hull@t.T,axis=0)
    across=np.ptp(hull@np.stack([-t[:,1],t[:,0]]),axis=0)
    stock=max(0,min(np.maximum(np.maximum(along,across)-net[0],np.minimum(along,across)-net[1])))
    return (400*invalid+60*(width+aspect+stock>0)+width+80*aspect+stock+
            1500*max(0,sharp-.40)**2+26*max(0,sharp-.28)**2)

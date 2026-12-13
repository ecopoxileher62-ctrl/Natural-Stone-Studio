"""Deterministic continuous-orientation stock fit of polygon outlines.

The convex hull fits the stock rectangle iff the polygon fits. Width/height
are sinusoidal between support-vertex transitions. Evaluate their angular
interval endpoints, individual extrema, and crossings of the two violations.
This gives the global minimum of max(width-L,height-W) up to floating-point
error; no fixed-angle sampling or random search is used.
"""
from dataclasses import dataclass
from math import atan2, cos, hypot, pi, sin, acos
import numpy as np

ANG_TOL = 1e-11

@dataclass(frozen=True)
class FitResult:
    fits: bool
    best_violation: float
    best_rotation_degrees: float
    bounding_width: float
    bounding_height: float
    evaluated_angles: int

def convex_hull_points(points):
    """Monotone-chain CCW hull without its repeated closing point."""
    pts = sorted(set(map(tuple, np.asarray(points, dtype=float))))
    if len(pts) < 3:
        raise ValueError("At least 3 distinct input points required")
    def cross(o, a, b):
        return (a[0]-o[0])*(b[1]-o[1]) - (a[1]-o[1])*(b[0]-o[0])
    lower, upper = [], []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2],lower[-1],p) <= 0:
            lower.pop()
        lower.append(p)
    for p in pts[::-1]:
        while len(upper) >= 2 and cross(upper[-2],upper[-1],p) <= 0:
            upper.pop()
        upper.append(p)
    hull = lower[:-1] + upper[:-1]
    if len(hull) < 3:
        raise ValueError("Degenerate collinear outline")
    return np.asarray(hull, dtype=float)

def _trig_roots(a, b, rhs, start, stop):
    """All roots a*cos(t)+b*sin(t)=rhs in an interval."""
    amp = hypot(a,b)
    if amp < 1e-14 or abs(rhs) > amp + 1e-9:
        return []
    phase = atan2(b,a)
    delta = acos(max(-1.0,min(1.0,rhs/amp)))
    ans=[]
    for base in (phase+delta,phase-delta):
        for n in range(-2,4):
            t=base+2*pi*n
            if start-ANG_TOL<=t<=stop+ANG_TOL:
                ans.append(min(stop,max(start,t)))
    return ans

def exact_stock_fit(points, length=1200.0, width=600.0, tolerance=1e-7):
    """Continuous all-rotation fit; numerically exact, not exact arithmetic.

    Positive best_violation indicates failure; geometry remains unchanged.
    One 90-degree rotation represents the swapped length/width assignment.
    """
    if length<=0 or width<=0:
        raise ValueError("Stock dimensions must be strictly positive")
    hull=convex_hull_points(points)
    edges=np.roll(hull,-1,axis=0)-hull
    breaks=[0.0,pi]
    for dx,dy in edges:
        phi=atan2(dy,dx)
        for offset in (0.0,pi/2):
            t=(phi+offset)%pi
            if 1e-12<t<pi-1e-12:
                breaks.append(t)
    breaks.sort()
    dedup=[breaks[0]]
    for t in breaks[1:]:
        if t-dedup[-1]>ANG_TOL:dedup.append(t)
    if pi-dedup[-1]>ANG_TOL:dedup.append(pi)
    best=(float("inf"),0.0,0.0,0.0)
    total=0
    def evaluate(theta):
        nonlocal best,total
        c,s=cos(theta),sin(theta)
        h=hull@np.array([c,s])
        v=hull@np.array([-s,c])
        w=float(np.max(h)-np.min(h))
        ht=float(np.max(v)-np.min(v))
        err=max(w-length,ht-width)
        total+=1
        if err<best[0]:best=(err,theta,w,ht)
    for start,stop in zip(dedup[:-1],dedup[1:]):
        if stop-start<ANG_TOL:continue
        mid=(start+stop)/2
        c,s=cos(mid),sin(mid)
        h=hull@np.array([c,s]);v=hull@np.array([-s,c])
        dx=hull[int(np.argmax(h))]-hull[int(np.argmin(h))]
        dy=hull[int(np.argmax(v))]-hull[int(np.argmin(v))]
        A,B=map(float,dx)
        C,D=float(dy[1]),float(-dy[0])
        candidates=[start,stop]
        for a,b in ((A,B),(C,D)):
            t=atan2(b,a)
            for k in range(-2,4):
                for extra in (0,pi):
                    x=t+extra+k*2*pi
                    if start-ANG_TOL<=x<=stop+ANG_TOL:
                        candidates.append(min(stop,max(start,x)))
        candidates.extend(_trig_roots(A-C,B-D,length-width,start,stop))
        for t in candidates:evaluate(t)
    violation,theta,w,h=best
    return FitResult(violation<=tolerance,violation,theta*180/pi,w,h,total)

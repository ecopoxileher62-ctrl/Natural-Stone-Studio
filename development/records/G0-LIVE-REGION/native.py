"""Read planar DXF loops. Retain source objects and map every chord to its source span."""
import math
import numpy as np
from scipy.interpolate import BSpline
from shapely.geometry import Polygon
from ezdxf.math import Vec3

JOIN=1e-7
FINE=.01
COARSE=6.

def xy(v):
    if abs(v.z)>JOIN or not np.isfinite(tuple(v)).all():raise ValueError('Non-planar or nonfinite source')
    return np.array([v.x,v.y])

def split(control,t):
    a,b=[],[]
    while len(control):
        a.append(control[0]);b.append(control[-1])
        control=control[:-1]*(1-t)+control[1:]*t
    return np.array(a),np.array(b[::-1])

def bound(control):
    pts=control[:,:2]/control[:,2:]
    a=pts[0];d=pts[-1]-a
    u=np.clip((pts-a)@d/max(1.e-25,d@d),0,1)
    return np.linalg.norm(pts-a-np.outer(u,d),axis=1).max()

class Span:
    def __init__(self,handle,part,func,lo,hi,radius=None,control=None,kind=None,entity=None):
        self.handle,self.part=handle,part
        self.at,self.lo,self.hi=func,float(lo),float(hi)
        self.radius,self.control=radius,control
        # Source provenance: the DXF entity type this span came from and the
        # entity itself, so a span can be traced back to the original CAD
        # object without re-reading the drawing.
        self.kind,self.entity=kind,entity

    def samples(self,a,b,tol):
        if b<a:return self.samples(b,a,tol)[::-1]
        if self.radius is not None:
            # Max displacement from a chord <= max |r''| * dt^2 / 8.
            n=max(1,math.ceil((b-a)*math.sqrt(self.radius/(8*tol))))
            if n>50000:raise ValueError('Excessive subdivision')
            return np.linspace(a,b,n+1).tolist()
        if self.control is None:return [a,b]
        v=(b-self.lo)/(self.hi-self.lo)
        u=(a-self.lo)/(self.hi-self.lo)
        left,_=split(self.control,v)
        _,trim=split(left,u/v if v else 0)
        result=[a]
        def visit(c,x,y,depth):
            if bound(c)<=tol:
                result.append(y);return
            if depth>24 or len(result)>50000:raise ValueError('Bezier subdivision limit')
            first,second=split(c,.5)
            visit(first,x,(x+y)/2,depth+1)
            visit(second,(x+y)/2,y,depth+1)
        visit(trim,a,b,0)
        return result

def spans(entity,handle,part=0):
    kind=entity.dxftype()
    if tuple(entity.dxf.get('extrusion',(0,0,1)))!=(0,0,1):
        raise ValueError('Expected positive XY extrusion')
    if kind in ('LWPOLYLINE','POLYLINE'):
        if kind=='POLYLINE' and not entity.is_2d_polyline:raise ValueError('Only 2D polyline supported')
        if entity.has_width:raise ValueError('Nonzero width')
        for j,piece in enumerate(entity.virtual_entities()):
            yield from spans(piece,handle,j)
    elif kind=='LINE':
        x,y=xy(entity.dxf.start),xy(entity.dxf.end)
        if np.linalg.norm(y-x)<JOIN:raise ValueError('Degenerate line')
        yield Span(handle,part,lambda t:x+t*(y-x),0,1,kind=kind,entity=entity)
    elif kind in ('ARC','CIRCLE','ELLIPSE'):
        center=xy(entity.dxf.center)
        if kind=='ELLIPSE':
            major=xy(entity.dxf.major_axis)
            minor=np.array([-major[1],major[0]])*entity.dxf.ratio
            a,b=entity.dxf.start_param,entity.dxf.end_param
        else:
            radius=entity.dxf.radius
            if radius<=0:raise ValueError('Invalid radius')
            major=np.array([radius,0]);minor=np.array([0,radius])
            a,b=(0,2*math.pi) if kind=='CIRCLE' else (math.radians(entity.dxf.start_angle),math.radians(entity.dxf.end_angle))
        if b<a:b+=2*math.pi
        if b<=a or b-a>2*math.pi+1e-10:raise ValueError('Invalid sweep')
        yield Span(handle,part,lambda t:center+major*math.cos(t)+minor*math.sin(t),a,b,
                   max(np.linalg.norm(major),np.linalg.norm(minor)),
                   kind=kind,entity=entity)
    elif kind=='SPLINE':
        spline=entity.construction_tool()
        knots=np.asarray(spline.knots())
        degree=spline.degree
        pts=np.array([xy(v) for v in spline.control_points])
        weights=np.asarray(spline.weights()) if spline.is_rational else np.ones(len(pts))
        if not np.all(weights>0):raise ValueError('Nonpositive NURBS weights')
        curve=BSpline(knots,np.column_stack((pts*weights[:,None],weights)),degree)
        lo,hi=knots[degree],knots[-degree-1]
        for knot in np.unique(knots[(knots>=lo)&(knots<=hi)]):
            missing=degree-int(np.sum(knots==knot))
            if missing>0:curve=curve.insert_knot(knot,missing)
        def evaluate(t):
            q=curve(t)
            return q[:2]/q[2]
        for j,(a,b) in enumerate(zip(curve.t,curve.t[1:])):
            if lo<=a<b<=hi:
                control=curve.c[j-degree:j+1]
                if not np.allclose(control[-1,:2]/control[-1,2],evaluate(b),rtol=0,atol=JOIN):
                    raise ValueError('Discontinuous spline knot')
                yield Span(handle,part,evaluate,a,b,control=control,
                           kind=kind,entity=entity)
    else:raise ValueError('Unsupported contour entity '+kind)

def collect(entities):
    result=[]
    for e in entities:
        result.extend(spans(e,e.dxf.handle))
    if not result:raise ValueError('Empty drawing')
    return result


def source_entities(entities):
    """Provenance of the drawing: handle, type and layer of every entity.

    The records keep the original CAD objects traceable after the paving
    has been generated, so a stone edge can be tied back to the entity and
    the parameter range it came from.
    """
    records=[]
    for e in entities:
        records.append(dict(handle=e.dxf.handle,type=e.dxftype(),
                            layer=e.dxf.get('layer',None)))
    return records

def outline(curves):
    points=[];segments=[];neighbors={}
    def node(p):
        match=[i for i,q in enumerate(points) if np.linalg.norm(p-q)<JOIN]
        if len(match)>1:raise ValueError('Ambiguous join')
        if match:return match[0]
        points.append(p);return len(points)-1
    for i,c in enumerate(curves):
        t=c.samples(c.lo,c.hi,COARSE)
        if len(t)<5 and np.linalg.norm(c.at(c.lo)-c.at(c.hi))<JOIN:
            t=np.linspace(c.lo,c.hi,9)
        for a,b in zip(t,t[1:]):
            u,v=node(c.at(a)),node(c.at(b))
            if u==v:raise ValueError('Zero span')
            k=len(segments)
            segments.append((u,v,i,a,b))
            for x in [u,v]:neighbors.setdefault(x,[]).append(k)
    if any(len(v)!=2 for v in neighbors.values()):raise ValueError('Open or branched contour')
    todo=set(range(len(segments)));rings=[]
    while todo:
        first=min(todo);start=segments[first][0];x=start;ring=[]
        while True:
            k=next(k for k in neighbors[x] if k in todo)
            todo.remove(k);u,v,*_=segments[k]
            ring.append(points[x]);x=v if x==u else u
            if x==start:break
        rings.append(ring)
    rings.sort(key=lambda r:-Polygon(r).area)
    domain=Polygon(rings[0],rings[1:])
    if not domain.is_valid or not domain.area:raise ValueError('Expected one simple region with optional holes')
    return domain,[(points[u],points[v],i,a,b) for u,v,i,a,b in segments]

"""Generate from a live polygon or closed metric DXF, without archived partitions."""
from collections import defaultdict
from hashlib import sha256
import json
import math
from pathlib import Path
import sys
import time

import ezdxf
import numpy as np
from shapely import union_all
from shapely.geometry import Point,Polygon,LineString,mapping,shape
from shapely.affinity import translate,scale
from shapely.ops import polygonize_full,linemerge

HERE=Path(__file__).resolve().parent
LOCKED=HERE.parent/'G0-FIVE-JUNCTIONS'
sys.path.insert(0,str(LOCKED))
from five import CASES,source,bend,options,flowing,score,save,preview,audit,ALIGNED
from field_limits import stone
from field_sample import exact_stock_fit
from ring_edges import count
from slide import optimize
sys.path.insert(0,str(HERE.parent/'G0-BOUNDARY-PROTOTYPE'))
from prototype import scaffold,network,power_cells

OUTER='0A-景观主线'
JOINT='OF-填充'
EPS=2e-5

def polygon(value):
    if value.get('type')!='Polygon':raise ValueError('One polygon required')
    for r in value['coordinates']:
        if len(r)<4 or r[0]!=r[-1]:raise ValueError('Open ring')
        if not all(len(p)==2 and all(math.isfinite(v) for v in p) for p in r):
            raise ValueError('Expected finite XY coordinates')
        if any(a==b for a,b in zip(r,r[1:])):raise ValueError('Duplicate vertex')
    p=shape(value)
    if not p.is_valid or p.is_empty or not p.area:raise ValueError('Invalid polygon')
    return p

def load_boundary(path):
    if path.suffix.lower()=='.json':
        raw=json.loads(path.read_bytes())
        if raw.get('units')!='mm':raise ValueError('Expected mm')
        return polygon(raw['boundary'])
    if path.suffix.lower()!='.dxf':raise ValueError('Expected .json or .dxf')
    doc=ezdxf.readfile(path)
    if doc.units!=4:raise ValueError('DXF must declare mm')
    loops=[]
    for e in doc.modelspace():
        if (e.dxftype()!='LWPOLYLINE' or not e.closed or e.has_arc or
                e.dxf.elevation!=0 or tuple(e.dxf.extrusion)!=(0,0,1) or e.has_width):
            raise ValueError('Only closed planar linear LWPOLYLINE rings supported')
        coords=[tuple(p) for p in e.get_points('xy')]
        if not coords:raise ValueError('Empty polyline')
        loops.append(coords if coords[0]==coords[-1] else coords+[coords[0]])
    if not loops:raise ValueError('No perimeter')
    loops.sort(key=lambda r: -Polygon(r).area)
    return polygon(dict(type='Polygon',coordinates=loops))

def extract(cells,domain,n):
    paths=network(cells,domain)
    strip=domain.boundary.buffer(EPS)
    walls=[l for l in paths if strip.covers(l)]
    inner=linemerge([l for l in paths if not strip.covers(l)])
    lines=walls+([inner] if inner.geom_type=='LineString' else list(inner.geoms))
    polys,*rest=polygonize_full(lines)
    faces=[p for p in polys.geoms if domain.covers(p.representative_point())]
    if len(faces)!=n or any(not g.is_empty for g in rest):
        raise ValueError('Incomplete partition')
    nodes={};adj={}
    for j,line in enumerate(lines):
        key=tuple(nodes.setdefault(x,len(nodes)) for x in (line.coords[0],line.coords[-1]))
        owners=[i for i,p in enumerate(faces) if p.boundary.covers(line)]
        if len(owners)!=(1 if j<len(walls) else 2) or key in adj or key[::-1] in adj or key[0]==key[1]:
            raise ValueError('Ambiguous scaffold')
        adj[key]=owners
    points=np.array(list(nodes))
    for k,q in enumerate(points):
        for r in [domain.exterior,*domain.interiors]:
            xy=np.array(r.coords)
            index=np.argmin(np.linalg.norm(xy-q,axis=1))
            if np.linalg.norm(xy[index]-q)<EPS:
                points[k]=xy[index]
                break
            x,y=xy[:-1],xy[1:]
            d=y-x
            t=np.clip(np.sum((q-x)*d,axis=1)/np.sum(d*d,axis=1),0,1)
            nearest=x+t[:,None]*d
            pos=np.argmin(np.linalg.norm(nearest-q,axis=1))
            if np.linalg.norm(nearest[pos]-q)<EPS:
                points[k]=nearest[pos]
                break
    return points,adj,np.array([p.area for p in faces])

def allocate(pts,adj,key,seed,style,unit,net,deadline,walls=None):
    rng=np.random.default_rng(seed)
    lines=[];links=defaultdict(list);variants={}
    for j,((a,b),owners) in enumerate(adj.items()):
        for i in owners:links[i].append(j)
        xy=pts[[a,b]]
        if len(owners)==2:
            xy=bend(*xy,style,rng,unit)
            variants[j]=options({'points':xy},style,rng,rng.random()<style['both_sides'])
            variants[j].append(flowing(pts[a],pts[b],style,rng))
            for variant in variants[j]:
                variant[[0,-1]]=pts[[a,b]]
        lines.append(walls[(a,b)] if walls and (a,b) in walls else LineString(xy))
    owners=list(adj.values())
    for order in (list(variants),list(variants)[::-1]):
        for j in order:
            if time.monotonic()>deadline:raise TimeoutError('Shape allocation timeout')
            scores=[]
            for k,xy in enumerate(variants[j]):
                lines[j]=LineString(xy)
                preference=[0,.03,.8,1.8,9,{'A':2.,'B':1.2,'C':.35,'D':-.4,'E':-.2}[key]][k]
                scores.append(sum(score([lines[t] for t in links[i]],net) for i in owners[j])+preference)
            lines[j]=LineString(variants[j][int(np.argmin(scores))])
    return lines

def closed_walls(domain,lines,adj):
    # Reuse the actual floating point endpoint on both the wall and the seam.
    contacts=set()
    for line,owners in zip(lines,adj.values()):
        if len(owners)==1:
            contacts.update((line.coords[0],line.coords[-1]))
    for ring in [domain.exterior,*domain.interiors]:
        points=[p for p in contacts if ring.distance(Point(p))<EPS]
        points.sort(key=lambda p:ring.project(Point(p)))
        if not set(ring.coords).issubset(points):raise ValueError('Missing source corner')
        yield np.array(points)

def readback(decoded,domain,origin,n):
    world=translate(domain,*origin)
    net=union_all(decoded)
    if abs(sum(l.length for l in decoded)-net.length)>1e-6:
        raise ValueError('Overlapping CAD entities')
    faces,*unused=polygonize_full(net)
    if any(not g.is_empty for g in unused):raise ValueError('Dangling or invalid CAD lines')
    stones=[f for f in faces.geoms if world.covers(f.representative_point())]
    if len(stones)!=n or any(not f.is_valid or f.interiors for f in stones):
        raise ValueError('CAD face count or closure')
    delta=world.symmetric_difference(union_all(stones)).area
    if delta>1.e-5:raise ValueError('CAD coverage')
    return dict(cad_faces=len(stones),cad_delta_mm2=delta,cad_fragments=0)

def cad(out,domain,lines,adj,origin):
    """Emit whole closed wall rings, independent internal seams. Check actual entity coordinates."""
    doc=ezdxf.new('R2018')
    doc.units=4
    expected=[]
    for layer,color in [(OUTER,4),(JOINT,251)]:doc.layers.new(layer,dxfattribs={'color':color})
    for xy in closed_walls(domain,lines,adj):
        expected.append((OUTER,xy+origin))
    for line,owners in zip(lines,adj.values()):
        if len(owners)==2:expected.append((JOINT,np.array(line.coords)+origin))
    for layer,xy in expected:
        doc.modelspace().add_lwpolyline(xy,close=layer==OUTER,dxfattribs={'layer':layer})
    doc.saveas(out/'network.dxf')
    read=ezdxf.readfile(out/'network.dxf')
    entities=list(read.modelspace())
    if read.units!=4 or len(entities)!=len(expected) or read.layers.get(OUTER).color!=4 or read.layers.get(JOINT).color!=251:
        raise ValueError('DXF units/layer/count drift')
    decoded=[]
    for e,(layer,coords) in zip(entities,expected):
        xy=np.asarray(e.get_points('xy'))
        if e.dxf.layer!=layer or e.closed!=(layer==OUTER) or not np.array_equal(xy,coords):
            raise ValueError('DXF geometry drift')
        decoded.append(LineString(np.vstack([xy,xy[0]]) if e.closed else xy))
    return decoded

def check(domain,lines,adj,n,net):
    unit=np.sqrt(domain.area/n)
    junctions=audit(lines,unit)
    walls=union_all([l for l,owners in zip(lines,adj.values()) if len(owners)==1])
    drift=domain.boundary.hausdorff_distance(walls)
    failures=[];faces=[];grades=defaultdict(float)
    for i in range(n):
        state=stone([l for l,owners in zip(lines,adj.values()) if i in owners])
        f=state['face'];m=state['measure']
        fit=exact_stock_fit(list(f.exterior.coords)[:-1],*net,tolerance=0)
        faces.append(f)
        grades[str(state['grade'])]+=f.area/domain.area
        if state['hard'] or not fit.fits or sum(i in owners for owners in adj.values())<4:
            failures.append(dict(id=i,center=list(f.centroid.coords[0]),edges=[count(f),m.effective_edge_count],
                width=m.effective_width_mm,aspect=m.aspect_ratio,stock=bool(fit.fits)))
    union=union_all(faces)
    delta=domain.symmetric_difference(union).area
    overlap=abs(sum(f.area for f in faces)-union.area)
    return dict(junctions=junctions,wall_drift_mm=drift,area_error_mm2=delta,overlap_mm2=overlap,
        violations=failures,grade_area=grades,
        local_pass=bool(junctions['ok'] and drift<1e-6 and delta<1e-5 and overlap<1e-5 and not failures))

def relax(domain,n,seed,style,deadline):
    """One alternate scaffold for split cells and isolated corner triangles."""
    u=np.sqrt(domain.area/n)
    region=scale(domain,1/u,1/u,origin=(0,0))
    rng=np.random.default_rng(seed)
    sites=[]
    for _ in range(n):
        pool=rng.uniform([0,0],region.bounds[2:],(256,2))
        pool=np.array([p for p in pool if region.contains(Point(p))])
        if not len(pool):raise ValueError('No interior candidate')
        if sites:
            distance=((pool[:,None,:]-np.asarray(sites))**2).sum(axis=2).min(axis=1)
            sites.append(pool[np.argmax(distance)])
        else:sites.append(pool[0])
    sites=np.array(sites)
    weights=np.zeros(n)
    q=style['area_quantiles']
    goal=np.interp(np.linspace(.065,.955,n),np.linspace(0,1,len(q)),q)
    rng.shuffle(goal)
    goal*=n/goal.sum()
    for _ in range(5):
        if time.monotonic()>deadline:raise TimeoutError('Capacity relaxation')
        cells=power_cells(sites,weights,region)
        for i,cell in enumerate(cells):
            if cell.is_empty:raise ValueError('Lost cell during relaxation')
            main=cell if cell.geom_type=='Polygon' else max(cell.geoms,key=lambda g:g.area)
            proposal=.4*sites[i]+.6*np.array(main.centroid.coords[0])
            if region.contains(Point(proposal)):sites[i]=proposal
        weights+=.15*(goal-np.array([p.area for p in cells]))
    cells=power_cells(sites,weights,region)
    if any(c.is_empty or c.geom_type!='Polygon' or c.interiors for c in cells):
        raise ValueError('Unresolved split cell')
    return [scale(c,u,u,origin=(0,0)) for c in cells],u

def partition(domain,n,seed,profile,deadline):
    try:
        cells,unit=scaffold(domain,n,seed,profile,deadline)
        pts,adj,areas=extract(cells,domain,n)
        if all(sum(i in pair for pair in adj.values())>=4 for i in range(n)):
            return pts,adj,areas,unit,'direct'
    except ValueError as exc:
        if str(exc)!='Disconnected or holed scaffold cell':raise
    cells,unit=relax(domain,n,seed,profile,deadline)
    return *extract(cells,domain,n),unit,'relaxed'

def generate(path,key,seed,n,net,out):
    start=time.monotonic()
    if min(net)<=0 or not all(map(math.isfinite,net)) or net[0]<net[1] or n<3 or seed<0:
        raise ValueError('Invalid parameters')
    original=load_boundary(path)
    origin=np.array(original.bounds[:2])
    domain=translate(original,*-origin)
    w,h=domain.bounds[2:]
    raw=(LOCKED/'profiles.json').read_bytes()
    baseline=json.loads((LOCKED/'lock.json').read_bytes())
    expected=baseline['files']['development/records/G0-FIVE-JUNCTIONS/profiles.json']
    if sha256(raw.replace(b'\r\n',b'\n')).hexdigest()!=expected:raise ValueError('Style profile drift')
    profile=json.loads(raw)[key]
    if profile['sha256']!=source(key)[1]:raise ValueError('Reference drift')
    pts,adj,areas,unit,route=partition(domain,n,seed,profile,start+38)
    pts=optimize(pts,adj,w,h,n,unit,areas/unit**2,ALIGNED,net,domain)
    lines=allocate(pts,adj,key,seed,profile,unit,net,start+80)
    data=dict(style=key,seed=seed,stones=n,width=w,height=h,origin_mm=origin.tolist(),net_mm=net,route=route,
        input_sha256=sha256(path.read_bytes()).hexdigest(),style_sha=profile['sha256'],boundary=mapping(domain),
        edges=[dict(nodes=k,owners=adj[k],points=list(line.coords)) for k,line in zip(adj,lines)])
    return deliver(out,data,start)

def deliver(out,data,start):
    domain=shape(data['boundary'])
    lines=[LineString(e['points']) for e in data['edges']]
    adj={tuple(e['nodes']):e['owners'] for e in data['edges']}
    origin=np.asarray(data['origin_mm'])
    n,net=data['stones'],data['net_mm']
    save(out/'geometry.json',data)
    preview(out,data,lines)
    decoded=cad(out,domain,lines,adj,origin)
    report=check(domain,lines,adj,n,net)
    report.update(readback(decoded,domain,origin,n))
    report.update(seconds=time.monotonic()-start,dxf_entities=len(decoded),diagnostic_only=True,
                  visual_accepted=False,production_released=False)
    save(out/'report.json',report)
    return report
